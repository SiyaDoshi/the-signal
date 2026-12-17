"""Cloud batch job. Live publication is explicitly gated; no email by default."""
import argparse
from datetime import datetime, timezone
from .config import Settings
from .store import Store
from .llm import LLM, quota_exhausted
from .ingest import collect, stable_id
from .clustering import group
from .agents.curation import curate, is_research_cluster, is_research_story, weekly_selection
from .workflow import build_graph, process
from .models import Edition, Curation
from .demo import preview

def safe_embed(llm,text):
    try:return llm.embed(text)
    except Exception as e:
        print("Embedding skipped:",type(e).__name__)
        return None

def daily(s,store,llm,complete=False):
    date=datetime.now(timezone.utc).date().isoformat()
    id="daily-"+date
    existing=store.select("editions",id="eq."+id,limit=1)
    approved=list(existing[0]["story_ids"]) if existing else []
    if existing and (not complete or len(approved)>=s.max_stories):
        print("Daily edition already exists."); return
    initial_count=len(approved)
    sources=collect()
    seen=store.seen()
    sources=[a for a in sources if a.id not in seen]
    clusters=group(sources)
    print(f"Collected {len(sources)} new sources in {len(clusters)} clusters",flush=True)
    if not clusters:
        print("No new sources."); return
    picks=curate(llm,clusters,min(8,s.max_stories*2))
    by_id={c.id:c for c in clusters}
    graph=build_graph(llm)
    research_count=sum(is_research_story(story) for story in store.stories(approved)) if approved else 0
    for choice in picks:
        if len(approved)>=s.max_stories:break
        cluster=by_id[choice.cluster_id]
        research_only=is_research_cluster(cluster)
        if research_only and research_count>=1:
            print("Research-only candidate deferred for editorial diversity");continue
        try:
            q=" ".join(a.title for a in cluster.sources[:3])
            vector=safe_embed(llm,q)
            history=store.context(q,vector)
            story=process(graph,cluster,choice,history)
            if story is None:
                print("Story held for insufficient evidence or editor rejection");continue
            if story.id in approved:continue
            store.save_story(story,safe_embed(llm,story.headline+" "+story.summary))
            approved.append(story.id)
            if research_only:research_count+=1
            store.mark_seen([a.id for a in cluster.sources])
        except Exception as e:
            print("Story skipped:",type(e).__name__, getattr(getattr(e,"response",None),"status_code",""))
            if quota_exhausted(e):
                print("Free provider quota exhausted; stop this batch");break
    if len(approved)>initial_count:
        store.save_edition(Edition(id=id,kind="daily",date=date,title="The Daily Edition",story_ids=approved),replace=bool(existing))
        print("Published",len(approved),"stories")
    elif approved:
        print("Kept existing",len(approved),"stories; no additional approvals")
    else: raise RuntimeError("No approved stories; no edition published")
    store.cleanup()

def weekly(s,store,llm,preview_only=False):
    date=datetime.now(timezone.utc).date().isoformat()
    id="weekly-"+date
    if not preview_only and store.select("editions",id="eq."+id,limit=1):return
    candidates=store.published_daily_stories(7)
    if not candidates:raise RuntimeError("No eligible stories for weekly selection")
    chosen=llm.generate(
        "Independently rank up to ten important published stories (five primary picks and up to five backups). "
        "This is a broad industry briefing, not an academic-paper digest. Prioritize major technology releases, "
        "industry/business and policy developments, security, infrastructure and useful engineering changes. "
        "Research-only candidates should have a concrete practical implication. Prefer publisher and subject diversity. "
        "Use only supplied IDs and avoid duplicate developments. Do not pad with minor stories.",
        {"stories":[{"id":r["id"],"headline":r["headline"],"summary":r["summary"],"score":r["score"],
                     "category":r["category"],"publishers":[s.get("publisher") for s in r.get("sources",[])],
                     "research_only":is_research_story(r)} for r in candidates]},Curation)
    ids=weekly_selection(candidates,chosen.choices)
    if not ids:raise RuntimeError("No approved weekly selections")
    if not preview_only:store.save_edition(Edition(id=id,kind="weekly",date=date,title="The Weekly Edition",story_ids=ids,trend="Selected from daily editions published over the last seven calendar days."))
    print("Weekly selection:",len(ids))

def main():
    p=argparse.ArgumentParser();p.add_argument("--kind",choices=["daily","weekly"],default="daily");p.add_argument("--live",action="store_true")
    p.add_argument("--complete-daily",action="store_true",help="Explicitly complete an incomplete daily edition; never alters existing stories")
    p.add_argument("--preview-weekly",action="store_true",help="Select real stories without publishing a weekly edition")
    a=p.parse_args();s=Settings()
    if a.complete_daily and (not a.live or a.kind!="daily"):p.error("--complete-daily requires --live --kind daily")
    if a.preview_weekly and (not a.live or a.kind!="weekly"):p.error("--preview-weekly requires --live --kind weekly")
    if not a.live:
        edition,stories=preview()
        print("Demo edition:",edition.title,len(stories),"fictional stories; no database write");return
    store=Store(s);llm=LLM(s)
    if a.kind=="daily":daily(s,store,llm,complete=a.complete_daily)
    else:weekly(s,store,llm,preview_only=a.preview_weekly)

if __name__=="__main__":main()
