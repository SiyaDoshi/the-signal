import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from signal_news import pipeline, workflow
from signal_news.agents import factcheck
from signal_news.clustering import group
from signal_news.config import Settings
from signal_news.ingest import canonical_url, merge_duplicates
from signal_news.mail import personal_work, render_edition, subscriber_token, token_hash
from signal_news.models import (CheckReport, Claim, Cluster, Draft, EditionPass, EditorPlan,
                                Pick, Script, ScoutReport, ScoutTag, Segment, Source, Verdict)
from signal_news.runlog import markdown
from signal_news.scoring import rank, reference_events
from signal_news.workflow import Options, build_edition_graph, build_story_graph, write_story

NOW = datetime.now(timezone.utc)


def src(i, title, publisher="TechCrunch", kind="press", tier=1, excerpt="Details were announced today.", **kw):
    return Source(id=i, title=title, publisher=publisher, url=f"https://{publisher.replace(' ', '').lower()}.com/{i}",
                  date=NOW - timedelta(hours=2), excerpt=excerpt, kind=kind, tier=tier, **kw)


class FakeLLM:
    """Deterministic stand-in for the models. Behaviour is set per test."""

    def __init__(self, check_fails=0, routine=()):
        self.calls, self.check_fails, self.routine, self.checks = [], check_fails, set(routine), 0

    def generate(self, role, task, data, schema, max_tokens=0):
        self.calls.append({"role": role, "model": "fake", "tokens": 10, "seconds": 0})
        if schema is ScoutReport:
            return ScoutReport(tags=[ScoutTag(cluster_id=e["id"], category="AI", interests=["ai-models"],
                                              routine=e["id"] in self.routine) for e in data["events"]])
        if schema is EditorPlan:
            ids = [e["id"] for e in data["events"]]
            picks = [Pick(cluster_id=ids[0], decision="essential", reason="Biggest launch")]
            picks += [Pick(cluster_id=i, decision="work", reason="Developer relevance") for i in ids[1:2]]
            picks += [Pick(cluster_id=i, decision="noticed", reason="Minor") for i in ids[2:3]]
            return EditorPlan(picks=picks)
        if schema is Draft:
            ids = [s["id"] for s in data["sources"]]
            return Draft(headline="Acme releases a faster open model for developers",
                         what_happened="Acme released Model X, which it says runs twice as fast.",
                         why_it_matters="Cheaper inference could lower costs for small teams.",
                         who_it_affects=[{"group": "Developers", "effect": "Can run it on smaller machines."}],
                         background=["Acme released its previous model last year."],
                         claims=[Claim(text="Acme released Model X.", source_ids=ids[:1])], category="AI",
                         interests=["ai-models"])
        if schema is CheckReport:
            self.checks += 1
            if self.checks <= self.check_fails:
                return CheckReport(verdicts=[Verdict(claim="Acme released Model X.", status="unsupported")],
                                   issues=["Attribute the speed claim"])
            return CheckReport(verdicts=[Verdict(claim="Acme released Model X.", status="supported")])
        if schema is EditionPass:
            return EditionPass(day_line="Acme's new model leads a quiet day.", order=[], drop=[])
        if schema is Script:
            return Script(segments=[Segment(text="Good morning.")])
        raise AssertionError(f"unexpected schema {schema}")

    def embed_many(self, texts):
        return None

    def embed(self, text):
        return None

    def usage(self):
        return {"all": {"calls": len(self.calls), "tokens": 10 * len(self.calls), "seconds": 0}}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    monkeypatch.setattr(workflow, "article_text", lambda url: "Acme released Model X today. It runs twice as fast.")


def test_canonical_url_strips_tracking():
    assert canonical_url("https://www.Example.com/post/?utm_source=a&x=2#frag") == "https://example.com/post?x=2"


def test_same_url_from_techmeme_and_outlet_is_one_item():
    a = src("a", "Acme launches Model X")
    b = src("a", "Acme launches Model X", publisher="Techmeme", kind="signal")
    merged = merge_duplicates([b, a])
    assert len(merged) == 1 and merged[0].publisher == "TechCrunch" and merged[0].listed_by == ["Techmeme"]


def test_different_headlines_about_one_event_cluster_together():
    items = [src("a", "Acme unveils Model X, its fastest AI model yet"),
             src("b", "Acme's Model X doubles inference speed", publisher="The Verge"),
             src("c", "Globex raises $200M for chip startup", publisher="Wired")]
    clusters = group(items)
    assert sorted(len(c.sources) for c in clusters) == [1, 2]


def test_wider_coverage_ranks_higher_and_routine_is_penalised():
    wide = Cluster(id="w", sources=[src("a", "A", "TechCrunch"), src("b", "A", "The Verge"), src("c", "A", "Wired")])
    narrow = Cluster(id="n", sources=[src("d", "B", "Some blog", kind="eng")])
    ranked = rank([narrow, wide])
    assert ranked[0].id == "w" and reference_events(ranked)[0].id == "w"
    before = narrow.score
    narrow.tags = {"routine": True}
    assert rank([narrow])[0].score < before


def test_trust_labels_come_from_sources_not_the_model():
    primary = src("p", "Acme announces", "Acme", kind="primary")
    a, b = src("a", "x", "TechCrunch"), src("b", "x", "The Verge")
    assert factcheck.trust_label([primary, a], {"p"}, False)["label"] == "confirmed"
    assert factcheck.trust_label([a, b], {"a"}, False)["text"] == "Reported by 2 outlets"
    assert factcheck.trust_label([a], {"a"}, False)["label"] == "single"
    assert factcheck.trust_label([a, b], {"a"}, True)["label"] == "disputed"


def test_unknown_citation_is_rejected_by_code():
    draft = FakeLLM().generate("reporter", "", {"sources": [{"id": "zzz"}]}, Draft)
    assert factcheck.citation_problems(draft, [src("a", "x")])


def test_story_is_revised_after_fact_check_then_published():
    llm = FakeLLM(check_fails=1)
    cluster = Cluster(id="c", sources=[src("a", "Acme launches Model X"), src("b", "Acme Model X", "Acme", kind="primary")])
    story, held, caught = write_story(build_story_graph(llm), cluster, "essential")
    assert story is not None and held is None and caught
    assert story.trust["label"] == "confirmed" and story.sources[0]["publisher"] == "Acme"
    assert [c["role"] for c in llm.calls].count("reporter") == 2


def test_story_is_held_when_checks_keep_failing():
    llm = FakeLLM(check_fails=5)
    cluster = Cluster(id="c", sources=[src("a", "Acme launches Model X")])
    story, held, _ = write_story(build_story_graph(llm, Options(max_attempts=2)), cluster, "essential")
    assert story is None and "UNSUPPORTED" in held


def test_daily_edition_dry_run(monkeypatch):
    items = [src("a", "Acme unveils Model X, its fastest AI model yet"),
             src("b", "Acme's Model X doubles inference speed", publisher="The Verge"),
             src("c", "Globex raises $200M for new chip startup", publisher="Wired"),
             src("d", "Initech fixes a minor bug in its CLI", publisher="Initech", kind="eng"),
             src("e", "Hooli faces EU antitrust probe over cloud deals", publisher="BBC Technology")]
    monkeypatch.setattr(pipeline, "collect", lambda hours: (items, {"TechCrunch": "ok (1)", "Broken": "failed (X)"}))
    edition, stories, clusters = pipeline.daily(Settings(), None, FakeLLM(), force=True)
    sec = edition.sections
    assert len(sec["essentials"]) == 1 and len(sec["work"]) == 1 and len(sec["noticed"]) == 1
    assert edition.day_line and sec["audio_script"]
    assert edition.log["feeds_failed"] == ["Broken"] and edition.log["published"] == 2
    assert "Acme" in markdown(edition.log, "Test")


def test_scout_routine_items_never_reach_the_editor():
    clusters = rank([Cluster(id="r", sources=[src("a", "Minor CLI update")]),
                     Cluster(id="k", sources=[src("b", "Major acquisition announced", "Wired")])])
    llm = FakeLLM(routine={"r"})
    result = build_edition_graph(llm, Settings()).invoke({"clusters": clusters})
    assert "r" not in result["decisions"]


def test_email_is_personal_and_safe():
    s = SimpleNamespace(public_site="https://signal.example", subscription_secret="secret")
    story = {"id": "s1", "headline": "Head <b>", "summary": "Sum", "significance": "Sig", "category": "AI",
             "interests": ["security"], "sources": [{"url": "javascript:alert(1)", "publisher": "X"}],
             "trust": {"label": "confirmed", "text": "Confirmed by Acme"}, "who_affects": []}
    work = dict(story, id="s2", interests=["cloud"])
    edition = {"id": "daily-2026-12-18", "kind": "daily", "date": "2026-12-18", "title": "The Daily Edition",
               "story_ids": ["s1", "s2"], "sections": {"essentials": ["s1"], "work": ["s2"], "noticed": []}}
    body, text = render_edition(edition, {"s1": story, "s2": work}, s, token="tok", interests=["security"])
    assert "Head &lt;b&gt;" in body and "javascript:" not in body and "unsubscribe?r=tok" in body
    assert "FOR YOUR WORK" not in text  # reader's interests don't match the work story
    assert personal_work([work], ["cloud"]) == [work]


def test_tokens_differ_per_reader():
    s = SimpleNamespace(subscription_secret="secret")
    assert token_hash(subscriber_token(s, "a@example.com")) != token_hash(subscriber_token(s, "b@example.com"))


def test_quota_exhaustion_stops_instead_of_paying():
    from signal_news.llm import QuotaExhausted, quota_exhausted
    assert quota_exhausted(QuotaExhausted("spent"))
    response = SimpleNamespace(status_code=429, headers={"retry-after": "3600"})
    assert quota_exhausted(SimpleNamespace(response=response))


def test_model_chain_falls_through_bad_output_and_spent_quota():
    import httpx
    from pydantic import BaseModel
    from signal_news.llm import LLM, QuotaExhausted

    class Out(BaseModel):
        ok: bool

    seen = []

    def handler(request):
        model = json.loads(request.content)["model"]
        seen.append(model)
        if model == "a":  # spent for the day
            return httpx.Response(429, headers={"retry-after": "3600"}, json={"error": {"code": "rate_limit_exceeded"}})
        if model == "b":  # invalid JSON from the model is not a missing model
            return httpx.Response(400, json={"error": {"code": "json_validate_failed", "message": "model output"}})
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"ok": true}'}}], "usage": {}})

    from dataclasses import replace
    settings = replace(Settings(), groq_key="k", checker_models=["a", "b", "c"])
    llm = LLM(settings, httpx.Client(transport=httpx.MockTransport(handler)))
    assert llm.generate("checker", "t", {}, Out).ok
    assert seen == ["a", "b", "b", "c"] and llm._dead_models == {"a"}

    llm.s = replace(settings, checker_models=["a"])
    try:
        llm.generate("checker", "t", {}, Out)
    except (QuotaExhausted, RuntimeError):
        pass
    else:
        raise AssertionError("expected failure")
