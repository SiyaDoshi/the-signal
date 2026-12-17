"""LangGraph state machine: research -> verification -> writer -> editor.
Curation is edition-level; a bounded feedback loop avoids endless model calls."""
from typing import TypedDict, Any
from .models import Story
from .agents import research, verification, writer, editor
from .ingest import stable_id

class State(TypedDict, total=False):
    sources: list
    choice: Any
    history: list
    findings: Any
    facts: list
    draft: Any
    approved: bool
    feedback: list[str]
    attempts: int

def valid_facts(facts, sources):
    known={s.id for s in sources}
    return [f for f in facts if f.status!="unverified" and f.source_ids and set(f.source_ids)<=known]

def build_graph(llm):
    from langgraph.graph import StateGraph, START, END
    def research_node(s):
        return {"findings":research.research(llm,s["sources"],s["history"],s["feedback"]),"attempts":s["attempts"]+1}
    def verify_node(s):
        r=verification.verify(llm,s["sources"],s["findings"],s["feedback"])
        facts=valid_facts(r.facts,s["sources"])
        print(f"Verification: {len(facts)} eligible facts",flush=True)
        return {"facts":facts}
    def writer_node(s):
        if not s["facts"]: return {"draft":None}
        return {"draft":writer.write(llm,s["facts"],s["choice"],s["feedback"],s["sources"])}
    def editor_node(s):
        draft=s.get("draft")
        if draft is None: return {"approved":False,"feedback":["No verified evidence"]}
        allowed={i for f in s["facts"] for i in f.source_ids}
        if not draft.citations or not set(draft.citations)<=allowed:
            return {"approved":False,"feedback":["Invalid or missing source IDs"]}
        problems=editor.presentation_feedback(draft,s["sources"])
        if problems:
            return {"approved":False,"feedback":problems}
        checked=editor.edit(llm,draft,s["facts"],s["feedback"])
        print(f"Editorial review: approved={checked.approved}; correction requests={len(checked.feedback)}",flush=True)
        return {"approved":checked.approved,"feedback":checked.feedback}
    def route(s):
        return "done" if s["approved"] or s["attempts"]>=2 or not s.get("facts") else "revise"
    g=StateGraph(State)
    for name,fn in [("research",research_node),("verify",verify_node),("writer",writer_node),("editor",editor_node)]:g.add_node(name,fn)
    g.add_edge(START,"research"); g.add_edge("research","verify");g.add_edge("verify","writer");g.add_edge("writer","editor")
    g.add_conditional_edges("editor",route,{"done":END,"revise":"research"})
    return g.compile()

def process(graph, cluster, choice, history):
    state=graph.invoke({"sources":cluster.sources[:6],"choice":choice,"history":history,"feedback":[],"attempts":0})
    if not state.get("approved"):return None
    draft=state["draft"]
    refs={i for f in state["facts"] for i in f.source_ids}|set(draft.citations)
    sources=[s.model_dump(mode="json",exclude={"excerpt"}) for s in state["sources"] if s.id in refs]
    return Story(id=stable_id("|".join(sorted(s["id"] for s in sources))),headline=draft.headline,summary=draft.summary,
                 significance=draft.significance,detail=draft.detail,category=choice.category,depth=choice.depth,score=choice.score,sources=sources,facts=state["facts"])
