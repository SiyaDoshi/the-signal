"""Cloud batch job. Live publication is explicitly gated; no email by default."""
import argparse
from datetime import datetime, timezone
from .config import Settings
from .store import Store
from .llm import LLM
from .ingest import collect, stable_id
from .clustering import group
from .agents.curation import curate
from .workflow import build_graph, process
from .models import Edition, Curation
from .demo import preview

def safe_embed(llm,text):
    try:return llm.embed(text)
    except Exception as e:
        print("Embedding skipped:",type(e).__name__)
        return None

def daily(s,store,llm):
    date=datetime.now(timezone.utc).date().isoformat()
    id="daily-"+date
    if store.select("editions",id="eq."+id,limit=1):
        print("Daily edition already exists."); return
    sources=collect()
    seen=store.seen()
    sources=[a for a in sources if a.id not in seen]
    clusters=group(sources)
    print(f"Collected {len(sources)} new sources in {len(clusters)} clusters",flush=True)
    if not clusters: print("No new sources."); return
    picks=curate(llm,clusters,min(8,s.max_stories*2))
    by_id={c.id:c for c in clusters}
    graph=build_graph(llm)
    approved=[]
    for choice in picks:
        if len(approved)>=s.max_stories:break
        cluster=by_id[choice.cluster_id]
        try:
            q=" ".join(a.title for a in cluster.sources[:3])
            vector=safe_embed(llm,q)
            history=store.context(q,vector)
            story=process(graph,cluster,choice,history)
            if story is None:
                print("Story held for insufficient evidence or editor rejection");continue
            store.save_story(story,safe_embed(llm,story.headline+" "+story.summary))
            approved.append(story.id)
            store.mark_seen([a.id for a in cluster.sources])
        except Exception as e:
            print("Story skipped:",type(e).__name__, getattr(getattr(e,"response",None),"status_code",""))
    if approved:
        store.save_edition(Edition(id=id,kind="daily",date=date,title="The Daily Edition",story_ids=approved))
        print("Published",len(approved),"stories")
    else: raise RuntimeError("No approved stories; no edition published")
    store.cleanup()

def weekly(s,store,llm):
    date=datetime.now(timezone.utc).date().isoformat()
    id="weekly-"+date
    if store.select("editions",id="eq."+id,limit=1):return
    candidates=store.recent(7,100)
    if not candidates:return
    chosen=llm.generate("Independently curate the most impactful stories of the week. Pick up to seven IDs, based on significance and diversity. Do not invent IDs. Avoid repeating the same development.",{"stories":[{"id":r["id"],"headline":r["headline"],"summary":r["summary"],"score":r["score"],"category":r["category"]} for r in candidates]},Curation)
    valid={r["id"] for r in candidates}
    ids=list(dict.fromkeys(c.cluster_id for c in chosen.choices if c.cluster_id in valid))[:7]
    if ids:store.save_edition(Edition(id=id,kind="weekly",date=date,title="The Weekly Edition",story_ids=ids))
    print("Weekly selection:",len(ids))

def main():
    p=argparse.ArgumentParser();p.add_argument("--kind",choices=["daily","weekly"],default="daily");p.add_argument("--live",action="store_true")
    a=p.parse_args();s=Settings()
    if not a.live:
        edition,stories=preview()
        print("Demo edition:",edition.title,len(stories),"fictional stories; no database write");return
    store=Store(s);llm=LLM(s)
    (daily if a.kind=="daily" else weekly)(s,store,llm)

if __name__=="__main__":main()
