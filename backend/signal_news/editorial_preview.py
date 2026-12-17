"""Small live editorial preview: two candidates, no DB or email access."""
from .agents.curation import curate, is_research_cluster
from .agents.editor import words
from .clustering import group
from .config import Settings
from .ingest import collect
from .llm import LLM, quota_exhausted
from .workflow import build_graph, process

def main():
    llm=LLM(Settings())
    clusters=group(collect(max_per_feed=12))
    by_id={c.id:c for c in clusters}
    picks=curate(llm,clusters,8)
    # Sample both kinds when the curation output supports them. Never publish.
    industry=next((p for p in picks if not is_research_cluster(by_id[p.cluster_id])),None)
    research=next((p for p in picks if is_research_cluster(by_id[p.cluster_id])),None)
    sample=[p for p in (industry,research) if p is not None]
    if len(sample)<2:
        sample.extend(p for p in picks if p not in sample)
    sample=sample[:2]
    if not sample:raise RuntimeError("No eligible preview candidates")
    graph=build_graph(llm)
    approved=0
    for pick in sample:
        try:
            story=process(graph,by_id[pick.cluster_id],pick,[])
        except Exception as exc:
            print("Preview error:",type(exc).__name__,getattr(getattr(exc,"response",None),"status_code",""))
            if quota_exhausted(exc):break
            continue
        if story is None:
            print("Preview held: editorial gate")
            continue
        approved+=1
        print("Preview approved:",story.headline)
        print("Summary:",story.summary)
        print("Why it matters:",story.significance)
        print("Word counts:",len(words(story.headline)),len(words(story.summary)),len(words(story.significance)))
    print(f"Editorial preview: {approved}/{len(sample)} approved; no database writes or email")
    if not approved:raise RuntimeError("No preview stories approved")

if __name__=="__main__":main()
