"""LangGraph orchestration.

Edition graph:  scout -> editor plan -> write stories -> final pass
Story graph:    gather -> report -> check -> (revise once | publish | hold)

Collection, clustering, scoring, citation checks and trust labels are ordinary code.
The flags in Options switch agents off for the remove-one-agent evaluation.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, TypedDict

from .agents import editor, factcheck, reporter, scout
from .fetch import article_text
from .ingest import stable_id
from .llm import quota_exhausted
from .models import Cluster, Story


@dataclass
class Options:
    use_scout: bool = True
    use_checker: bool = True
    max_attempts: int = 2


# ---- Story graph ------------------------------------------------------------------
class StoryState(TypedDict, total=False):
    cluster: Cluster
    decision: str
    sources: list
    texts: dict
    draft: Any
    feedback: list[str]
    attempts: int
    approved: bool
    disputed: bool
    held: str
    caught: list[str]


def choose_sources(cluster: Cluster, limit: int = 5) -> list:
    """Primary source first, then the strongest independent reports."""
    def rank(s):
        order = {"primary": 0, "eng": 1, "press": 2, "security": 2, "regional": 3, "signal": 4}[s.kind]
        return (order, s.tier, s.paywalled, -len(s.excerpt))
    chosen, seen = [], set()
    for s in sorted(cluster.sources, key=rank):
        if s.publisher in seen:
            continue
        seen.add(s.publisher)
        chosen.append(s)
    return chosen[:limit]


def build_story_graph(llm, options: Options | None = None):
    from langgraph.graph import END, START, StateGraph
    options = options or Options()

    def gather(state: StoryState):
        sources = choose_sources(state["cluster"])
        fetchable = [s for s in sources if not s.paywalled][:3]
        with ThreadPoolExecutor(max_workers=3) as pool:
            texts = dict(zip([s.id for s in fetchable], pool.map(lambda s: article_text(str(s.url)), fetchable)))
        return {"sources": sources, "texts": {k: v for k, v in texts.items() if v}, "feedback": [], "attempts": 0,
                "caught": []}

    def write(state: StoryState):
        draft = reporter.report(llm, state["sources"], state["texts"], state["cluster"].previous, state["feedback"])
        return {"draft": draft, "attempts": state["attempts"] + 1}

    def check(state: StoryState):
        draft = state["draft"]
        problems = factcheck.citation_problems(draft, state["sources"])
        disputed = False
        if not problems and options.use_checker:
            result = factcheck.check(llm, draft, state["sources"], state["texts"])
            problems = factcheck.failing(result)
            disputed = result.disputed
        print(f"Fact-check: {'approved' if not problems else str(len(problems)) + ' issues'}", flush=True)
        return {"approved": not problems, "feedback": problems, "disputed": disputed,
                "caught": state["caught"] + problems}

    def route(state: StoryState):
        if state["approved"]:
            return "done"
        if state["attempts"] >= options.max_attempts:
            return "hold"
        return "revise"

    def hold(state: StoryState):
        return {"held": "; ".join(state["feedback"])[:300] or "Failed checks"}

    g = StateGraph(StoryState)
    g.add_node("gather", gather)
    g.add_node("report", write)
    g.add_node("check", check)
    g.add_node("hold", hold)
    g.add_edge(START, "gather")
    g.add_edge("gather", "report")
    g.add_edge("report", "check")
    g.add_conditional_edges("check", route, {"done": END, "revise": "report", "hold": "hold"})
    g.add_edge("hold", END)
    return g.compile()


def to_story(state: StoryState, decision: str) -> Story:
    draft = state["draft"]
    cluster: Cluster = state["cluster"]
    cited = {i for c in draft.claims for i in c.source_ids}
    trust = factcheck.trust_label(cluster.sources, cited, state.get("disputed", False))
    links = [s for s in state["sources"] if s.id in cited or s.kind in ("primary", "eng")]
    links = links or state["sources"][:2]
    sources = [{"id": s.id, "title": s.title, "publisher": s.publisher, "url": str(s.url),
                "date": s.date.isoformat(), "kind": s.kind} for s in links[:4]]
    story_id = stable_id("story:" + cluster.sources[0].id)
    event_id = cluster.previous[0].get("event_id") if cluster.previous and cluster.previous[0].get("event_id") else story_id
    return Story(
        id=story_id, headline=draft.headline.strip(), summary=draft.what_happened.strip(),
        significance=draft.why_it_matters.strip(), detail=[p.strip() for p in draft.background if p.strip()],
        who_affects=[a.model_dump() for a in draft.who_it_affects], trust=trust,
        category=cluster.tags.get("category") or draft.category,
        interests=sorted(set(draft.interests) | set(cluster.tags.get("interests", []))),
        depth="lead" if decision == "essential" else "standard", score=int(min(100, cluster.score)),
        sources=sources, facts=[c.model_dump() for c in draft.claims], event_id=event_id,
    )


def write_story(graph, cluster: Cluster, decision: str):
    """Return (story, None) or (None, reason held)."""
    state = graph.invoke({"cluster": cluster, "decision": decision})
    if not state.get("approved"):
        return None, state.get("held") or "Failed checks", state.get("caught", [])
    return to_story(state, decision), None, state.get("caught", [])


# ---- Edition graph -------------------------------------------------------------------
class EditionState(TypedDict, total=False):
    clusters: list
    plan: Any
    stories: dict
    decisions: dict
    held: dict
    caught: int
    passed: Any
    stopped: str


def build_edition_graph(llm, settings, options: Options | None = None):
    from langgraph.graph import END, START, StateGraph
    options = options or Options()
    story_graph = build_story_graph(llm, options)

    def scout_node(state: EditionState):
        if options.use_scout:
            scout.scout(llm, state["clusters"])
        from .scoring import score
        # Re-score now that routine items are known.
        for c in state["clusters"]:
            c.signals["routine"] = bool(c.tags.get("routine"))
            c.score = score(c.signals)
        return {"clusters": sorted(state["clusters"], key=lambda c: c.score, reverse=True)}

    def plan_node(state: EditionState):
        shortlist = [c for c in state["clusters"] if not c.tags.get("routine")][:30]
        result = editor.plan(llm, shortlist, settings)
        known = {c.id for c in shortlist}
        decisions = {p.cluster_id: p for p in result.picks if p.cluster_id in known}
        return {"plan": result, "decisions": decisions}

    def write_node(state: EditionState):
        by_id = {c.id: c for c in state["clusters"]}
        stories, held, caught, stopped = {}, {}, 0, ""
        order = [d for d in state["decisions"].values() if d.decision == "essential"][:settings.max_essentials] + \
                [d for d in state["decisions"].values() if d.decision == "work"][:settings.max_for_work]
        for pick in order:
            try:
                story, reason, issues = write_story(story_graph, by_id[pick.cluster_id], pick.decision)
            except Exception as exc:
                if quota_exhausted(exc):
                    stopped = "Free model quota reached; remaining stories were not written."
                    print(stopped, flush=True)
                    break
                story, reason, issues = None, f"Error: {type(exc).__name__}", []
            caught += len(issues)
            if story is None:
                held[pick.cluster_id] = reason
                print("Held:", by_id[pick.cluster_id].title[:90], "-", reason[:120], flush=True)
            else:
                stories[pick.cluster_id] = (pick.decision, story)
                print("Approved:", story.headline, flush=True)
        return {"stories": stories, "held": held, "caught": caught, "stopped": stopped}

    def pass_node(state: EditionState):
        essentials = [s for d, s in state["stories"].values() if d == "essential"]
        if not essentials:
            return {"passed": None}
        try:
            return {"passed": editor.final_pass(llm, essentials)}
        except Exception as exc:
            print("Final pass skipped:", type(exc).__name__, flush=True)
            return {"passed": None}

    g = StateGraph(EditionState)
    g.add_node("scout", scout_node)
    g.add_node("plan", plan_node)
    g.add_node("write", write_node)
    g.add_node("final_pass", pass_node)
    g.add_edge(START, "scout")
    g.add_edge("scout", "plan")
    g.add_edge("plan", "write")
    g.add_edge("write", "final_pass")
    g.add_edge("final_pass", END)
    return g.compile()
