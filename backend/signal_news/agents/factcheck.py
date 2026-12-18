"""Fact-checker: checks every claim against the article text on a different model.

The writer and the checker run on different model families so they don't share blind
spots. Code then confirms citations point at real sources and sets the trust label;
the model never decides the label on its own.
"""
from ..models import CheckReport
from ..sources import COUNTS_AS_COVERAGE

TASK = """You are the fact-checker. For each claim, compare it with the text of the sources it cites.
status: "supported" (the cited text states it), "partly" (overstated, missing attribution or a detail is wrong),
"unsupported" (not in the cited text), "contradicted" (the text says otherwise).
Also read the headline, why_it_matters and who_it_affects: flag anything presented as fact that no source supports,
and any hype. In issues, give precise, actionable corrections. Set disputed=true only if reliable sources
contradict each other about the core facts."""


def check(llm, draft, sources, texts):
    data = {
        "draft": {"headline": draft.headline, "why_it_matters": draft.why_it_matters,
                  "who_it_affects": [a.model_dump() for a in draft.who_it_affects],
                  "claims": [c.model_dump() for c in draft.claims]},
        "sources": [{"id": s.id, "publisher": s.publisher, "text": texts.get(s.id) or s.excerpt or s.title} for s in sources],
    }
    return llm.generate("checker", TASK, data, CheckReport, max_tokens=1600)


def citation_problems(draft, sources) -> list[str]:
    known = {s.id for s in sources}
    problems = []
    if not draft.claims:
        problems.append("List the factual claims with their source IDs.")
    for c in draft.claims:
        if not c.source_ids or not set(c.source_ids) <= known:
            problems.append(f"Claim has missing or unknown source IDs: {c.text[:80]}")
    for label, value, limit in (("headline", draft.headline, 18), ("what_happened", draft.what_happened, 90),
                                ("why_it_matters", draft.why_it_matters, 60)):
        n = len(value.split())
        if n == 0:
            problems.append(f"{label} is empty.")
        elif n > limit:
            problems.append(f"{label} has {n} words; keep it under {limit}.")
    return problems


def failing(report: CheckReport) -> list[str]:
    bad = [v for v in report.verdicts if v.status in ("unsupported", "contradicted")]
    partly = [v for v in report.verdicts if v.status == "partly"]
    notes = [f"{v.status.upper()}: {v.claim[:120]} {v.note}".strip() for v in bad + partly]
    if bad or partly:
        return notes + report.issues
    return []


def trust_label(sources, cited_ids, disputed: bool) -> dict:
    """Deterministic label from who actually stands behind the story."""
    cited = [s for s in sources if s.id in cited_ids]
    outlets = sorted({s.publisher for s in sources if s.kind in COUNTS_AS_COVERAGE})
    primary = next((s for s in cited if s.kind in ("primary", "eng")), None) or \
        next((s for s in sources if s.kind in ("primary", "eng")), None)
    if disputed:
        return {"label": "disputed", "text": "Sources disagree", "outlets": len(outlets)}
    if primary:
        return {"label": "confirmed", "text": f"Confirmed by {primary.publisher}", "outlets": len(outlets)}
    if len(outlets) >= 2:
        return {"label": "reported", "text": f"Reported by {len(outlets)} outlets", "outlets": len(outlets)}
    return {"label": "single", "text": "Single report", "outlets": len(outlets)}
