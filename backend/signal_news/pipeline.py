"""The scheduled jobs.

  python -m signal_news.pipeline observe              every 4 hours: record what's new (code only, for momentum)
  python -m signal_news.pipeline daily [--force]      build and publish today's daily edition
  python -m signal_news.pipeline weekly [--force]     build and publish the weekly edition
  python -m signal_news.pipeline daily --dry-run      run everything without writing to the database
"""
import argparse
import time
from datetime import datetime, timezone

from .agents import editor, producer
from .clustering import group, text_of
from .config import Settings
from .ingest import collect
from .llm import LLM
from .models import Edition
from .runlog import build as build_log, markdown, to_job_summary
from .scoring import rank
from .store import Store
from .workflow import Options, build_edition_graph, choose_sources


def today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def observe(store: Store):
    items, status = collect(hours=12)
    store.observe([s.id for s in items])
    ok = sum(1 for v in status.values() if v.startswith("ok"))
    print(f"Observed {len(items)} items from {ok}/{len(status)} sources")


def prepare(llm, store, items):
    """Cluster, score and attach earlier coverage. Shared by the edition and the evaluation."""
    first_seen = store.observe([s.id for s in items]) if store else {}
    vectors_list = llm.embed_many([text_of(s) for s in items[:500]])
    vectors = dict(zip([s.id for s in items[:500]], vectors_list)) if vectors_list else None
    clusters = rank(group(items, vectors), first_seen)
    recent = store.recent(30) if store else []
    for c in clusters[:60]:
        anchor = vectors.get(c.sources[0].id) if vectors else None
        c.previous = store.related(c.title, anchor, recent) if store else []
    return clusters


def edition_payload(edition: Edition, stories: dict) -> dict:
    """The edition as plain data, for the Producer and the email."""
    def brief(s):
        return {"id": s.id, "headline": s.headline, "what_happened": s.summary, "why_it_matters": s.significance,
                "who_it_affects": s.who_affects, "trust": s.trust.get("text", "")}
    sec = edition.sections
    return {"date": edition.date, "kind": edition.kind, "day_line": edition.day_line,
            "essentials": [brief(stories[i]) for i in sec.get("essentials", []) if i in stories],
            "for_your_work": [brief(stories[i]) for i in sec.get("work", []) if i in stories],
            "also_noticed": [n["title"] for n in sec.get("noticed", [])],
            "trend": sec.get("trend"), "career_signal": edition.career_signal}


def add_audio_script(llm, edition: Edition, stories: dict):
    try:
        script = producer.script(llm, edition_payload(edition, stories))
        edition.sections["audio_script"] = [s.model_dump() for s in script.segments]
    except Exception as exc:
        print("Producer skipped:", type(exc).__name__, flush=True)


def daily(settings: Settings, store: Store | None, llm: LLM, force=False, options: Options | None = None, evaluate=False):
    started = time.monotonic()
    date = today()
    edition_id = "daily-" + date
    if store and not force and store.edition(edition_id):
        print("Today's daily edition already exists; use --force to rebuild it.")
        return None
    items, status = collect(hours=36)
    seen = store.seen() if store else set()
    items = [s for s in items if s.id not in seen]
    print(f"Collected {len(items)} new items from {sum(v.startswith('ok') for v in status.values())}/{len(status)} sources")
    clusters = prepare(llm, store, items)
    print(f"{len(clusters)} events after clustering")
    if not clusters:
        raise RuntimeError("No new items collected")

    graph = build_edition_graph(llm, settings, options)
    result = graph.invoke({"clusters": clusters[:120]})
    clusters = result["clusters"]
    decisions = result["decisions"]
    written = result["stories"]  # cluster_id -> (decision, Story)
    stories = {story.id: story for _, story in written.values()}

    essentials = [s.id for d, s in written.values() if d == "essential"]
    passed = result.get("passed")
    if passed:
        ordered = [i for i in passed.order if i in essentials and i not in passed.drop]
        essentials = ordered + [i for i in essentials if i not in ordered and i not in passed.drop]
    work = [s.id for d, s in written.values() if d == "work"]
    by_id = {c.id: c for c in clusters}
    noticed = []
    for cid, d in decisions.items():
        if d.decision == "noticed" and len(noticed) < 5:
            src = choose_sources(by_id[cid])[0]
            noticed.append({"title": by_id[cid].title, "url": str(src.url), "publisher": src.publisher})
    if not essentials and work:
        essentials, work = work[:1], work[1:]
    if not essentials:
        raise RuntimeError("No stories passed the checks; nothing published")

    log = build_log(status, items, clusters, decisions, written, result.get("held", {}), llm.usage(),
                    (time.monotonic() - started) / 60, result.get("stopped", ""), result.get("caught", 0))
    edition = Edition(id=edition_id, kind="daily", date=date, title="The Daily Edition",
                      story_ids=essentials + work, day_line=passed.day_line if passed else "",
                      sections={"essentials": essentials, "work": work, "noticed": noticed}, log=log)
    multi_cost = {"calls": len(llm.calls), "tokens": sum(c["tokens"] for c in llm.calls),
                  "seconds": round(time.monotonic() - started, 1)}
    add_audio_script(llm, edition, stories)
    edition.log["usage"] = llm.usage()
    to_job_summary(markdown(edition.log, f"How the {date} daily edition was made"))
    if evaluate:
        from . import evaluation
        try:
            edition.log["evaluation"] = evaluation.compare(llm, clusters, written, decisions, result.get("caught", 0), multi_cost)
            to_job_summary(evaluation.markdown(edition.log["evaluation"]))
        except Exception as exc:
            print("Evaluation skipped:", type(exc).__name__, exc, flush=True)

    if store:
        for sid in essentials + work:
            story = stories[sid]
            store.save_story(story, llm.embed(story.headline + ". " + story.summary))
        store.save_edition(edition)
        used = [s.id for cid, (_, story) in written.items() if story.id in edition.story_ids for s in by_id[cid].sources]
        store.mark_seen(used)
        store.cleanup()
        print(f"Published {len(edition.story_ids)} stories ({len(essentials)} essential, {len(work)} for your work)")
    return edition, stories, clusters


def weekly(settings: Settings, store: Store, llm: LLM, force=False):
    date = today()
    edition_id = "weekly-" + date
    if not force and store.edition(edition_id):
        print("This week's edition already exists.")
        return None
    candidates = store.published_daily_stories(7)
    if not candidates:
        raise RuntimeError("No daily stories this week")
    plan = editor.weekly(llm, candidates)
    known = {s["id"] for s in candidates}
    ids = [i for i in dict.fromkeys(plan.story_ids) if i in known][:7]
    if not ids:
        raise RuntimeError("Weekly plan selected no known stories")
    edition = Edition(id=edition_id, kind="weekly", date=date, title="The Weekly Edition", story_ids=ids,
                      day_line=plan.day_line, trend=plan.trend, career_signal=plan.career_signal,
                      sections={"essentials": ids, "work": [], "noticed": [],
                                "trend": {"title": plan.trend_title, "text": plan.trend,
                                          "story_ids": [i for i in plan.trend_story_ids if i in known]}})
    from .models import Story
    stories = {s["id"]: Story(**{k: v for k, v in s.items() if k in Story.model_fields}) for s in candidates}
    add_audio_script(llm, edition, stories)
    edition.log = {"usage": llm.usage(), "candidates_considered": len(candidates)}
    store.save_edition(edition)
    print(f"Weekly edition: {len(ids)} stories; trend: {plan.trend_title}")
    return edition


def main():
    p = argparse.ArgumentParser()
    p.add_argument("job", choices=["observe", "daily", "weekly", "backfill"])
    p.add_argument("--force", action="store_true", help="Rebuild an edition that already exists today")
    p.add_argument("--dry-run", action="store_true", help="No database writes")
    p.add_argument("--evaluate", action="store_true", help="Also run the single-model comparison on the same events")
    a = p.parse_args()
    settings = Settings()
    store = None if a.dry_run else Store(settings)
    llm = LLM(settings)
    if a.job == "backfill":
        print(f"{store.backfill() if store else 0} editions moved into the database")
    elif a.job == "observe":
        observe(store)
    elif a.job == "daily":
        daily(settings, store, llm, force=a.force, evaluate=a.evaluate)
    else:
        if store is None:
            raise SystemExit("The weekly job reads published stories and needs the database")
        weekly(settings, store, llm, force=a.force)


if __name__ == "__main__":
    main()
