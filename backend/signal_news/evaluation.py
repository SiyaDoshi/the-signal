"""Single model vs the five-agent newsroom, on the same real day of news.

Runs after the daily edition with the same collected events, so both systems face
identical input. A separate judge model (not used by either system) scores:
  - coverage: share of the day's reference events (Techmeme-listed, 200+ HN points or
    3+ outlets) each system covered
  - importance: share of picks the judge rates as minor
  - accuracy: share of claims the judge finds supported by the cited articles
  - duplicates, model calls, tokens and time
Remove-one-agent results come from the same run: what the Scout filtered out and
what the Fact-checker caught. Judgments are by a model, so treat them as indicators.
"""
import time
from functools import lru_cache

from pydantic import BaseModel, Field

from .clustering import similarity
from .fetch import article_text
from .models import Claim
from .scoring import reference_events

SINGLE_TASK = """You are the entire newsroom of The Signal, a global newsletter for people who work in technology.
From these events, pick today's edition: "essential" stories everyone in tech should know (2-6) and "work" stories
for readers with specific interests (up to 6). Skip routine releases, promotions and opinion. Then write each picked
story: headline (8-14 words), what_happened (35-70 words), why_it_matters (20-45 words), and claims: each factual
statement with the source IDs that support it. Use only facts in the sources."""

JUDGE_TASK = """You are an independent evaluator. For the story below: rate importance for a broad technology-industry
audience ("must_know", "useful" or "minor"), and for each claim decide whether the provided source text supports it."""


class SingleStory(BaseModel):
    cluster_id: str
    decision: str
    headline: str
    what_happened: str
    why_it_matters: str
    claims: list[Claim] = Field(default_factory=list)


class SingleEdition(BaseModel):
    stories: list[SingleStory]


class ClaimCheck(BaseModel):
    claim: str
    supported: bool


class Judgement(BaseModel):
    importance: str
    claims: list[ClaimCheck] = Field(default_factory=list)


@lru_cache(maxsize=128)
def _text(url: str) -> str:
    return article_text(url)


def single_model(llm, clusters):
    events = [{"id": c.id, "sources": [{"id": s.id, "publisher": s.publisher, "title": s.title, "excerpt": s.excerpt[:220]}
                                       for s in c.sources[:2]], "outlets": c.signals.get("outlets", 0)} for c in clusters[:25]]
    before = len(llm.calls)
    started = time.monotonic()
    result = llm.generate("editor", SINGLE_TASK, {"events": events}, SingleEdition, max_tokens=4000)
    calls = llm.calls[before:]
    known = {c.id for c in clusters[:25]}
    picks = [s for s in result.stories if s.cluster_id in known]
    return picks, {"calls": len(calls), "tokens": sum(c["tokens"] for c in calls),
                   "seconds": round(time.monotonic() - started, 1)}


def judge_story(llm, headline, summary, claims, sources_by_id):
    texts = []
    for c in claims:
        for sid in c.get("source_ids", []):
            s = sources_by_id.get(sid)
            if s is not None:
                texts.append({"id": sid, "text": (_text(str(s.url)) or s.excerpt or s.title)[:3500]})
    unique = list({t["id"]: t for t in texts}.values())[:3]
    data = {"headline": headline, "summary": summary, "claims": [c["text"] for c in claims][:8], "sources": unique}
    return llm.generate("judge", JUDGE_TASK, data, Judgement, max_tokens=900)


def score_system(llm, name, picks, clusters, cost):
    """picks: list of dicts {cluster_id, headline, summary, claims}"""
    by_id = {c.id: c for c in clusters}
    reference = reference_events(clusters)
    covered = {p["cluster_id"] for p in picks}
    minor, supported, total = 0, 0, 0
    for p in picks:
        cluster = by_id.get(p["cluster_id"])
        if cluster is None:
            continue
        try:
            j = judge_story(llm, p["headline"], p["summary"], p["claims"], {s.id: s for s in cluster.sources})
        except Exception as exc:
            print("Judge skipped:", type(exc).__name__)
            continue
        minor += j.importance == "minor"
        supported += sum(c.supported for c in j.claims)
        total += len(j.claims)
    dupes = sum(1 for i, a in enumerate(picks) for b in picks[i + 1:] if similarity(a["headline"], b["headline"]) >= 0.5)
    return {
        "system": name,
        "stories": len(picks),
        "reference_covered": f"{len(covered & {c.id for c in reference})}/{len(reference)}",
        "minor_picks": minor,
        "claims_supported": f"{supported}/{total}",
        "supported_rate": round(supported / total, 2) if total else None,
        "duplicates": dupes,
        **cost,
    }


def compare(llm, clusters, written, decisions, caught, multi_cost):
    """written: cluster_id -> (decision, Story). Returns a result dict for the run log."""
    multi_picks = [{"cluster_id": cid, "headline": s.headline, "summary": s.summary, "claims": s.facts}
                   for cid, (_, s) in written.items()]
    single_picks, single_cost = single_model(llm, clusters)
    single = [{"cluster_id": p.cluster_id, "headline": p.headline, "summary": p.what_happened,
               "claims": [c.model_dump() for c in p.claims]} for p in single_picks]
    results = [score_system(llm, "Five agents", multi_picks, clusters, multi_cost),
               score_system(llm, "Single model", single, clusters, single_cost)]
    top30 = sorted(clusters, key=lambda c: c.score, reverse=True)[:30]
    ablation = {
        "scout_removed_from_top30": sum(1 for c in top30 if c.tags.get("routine")),
        "checker_issues_caught": caught,
        "held_by_checks": sum(1 for d in decisions.values() if d.decision in ("essential", "work")) - len(written),
    }
    return {"systems": results, "ablation": ablation,
            "reference_events": [c.title for c in reference_events(clusters)]}


def markdown(result: dict) -> str:
    rows = ["## Single model vs five agents (same events, judged by an independent model)", "",
            "| System | Stories | Reference events covered | Judged minor | Claims supported | Duplicates | Calls | Tokens | Seconds |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in result["systems"]:
        rows.append(f"| {r['system']} | {r['stories']} | {r['reference_covered']} | {r['minor_picks']} | {r['claims_supported']} "
                    f"| {r['duplicates']} | {r['calls']} | {r['tokens']} | {r['seconds']} |")
    a = result["ablation"]
    rows += ["", f"Remove-one-agent view: the Scout removed {a['scout_removed_from_top30']} routine items from the top 30; "
             f"the Fact-checker raised {a['checker_issues_caught']} issues and {a['held_by_checks']} picked stories were held.",
             "", "Reference events: " + "; ".join(result["reference_events"])]
    return "\n".join(rows)
