from ..models import Curation
def is_research_cluster(cluster):
    return bool(cluster.sources) and all(s.category=="Research" or s.publisher.lower().startswith("arxiv") for s in cluster.sources)

def curate(llm, clusters, limit):
    # Favor usable RSS descriptions and rotate publishers to prevent one busy feed
    # (e.g. research preprints) from crowding out the whole industry.
    buckets={}
    for c in sorted(clusters,key=lambda c:max(len(s.excerpt) for s in c.sources),reverse=True):
        bucket=buckets.setdefault(c.sources[0].publisher,[])
        if not is_research_cluster(c) or len(bucket)<4:bucket.append(c)
    ordered=[]
    while any(buckets.values()) and len(ordered)<24:
        for bucket in buckets.values():
            if bucket and len(ordered)<24:ordered.append(bucket.pop(0))
    result=llm.generate(
        "Select at most the requested number of important distinct technology events. Consider actual impact, relevance, novelty and independent evidence. Do not equate popularity with truth. Select at most two lead features; use standard or brief for others. Prioritize consequential product releases, business and policy changes, security updates, cloud and chips, developer tooling and widely relevant AI developments. This is a broad technology briefing, not an academic-paper digest. Include at most two research candidates as backups and put substantive broad industry developments ahead of specialist papers. Prefer recency and diversity of publishers and categories. Avoid routine feature promotions. A research paper is relevant only if the finding has a clear practical implication. A single original source can support an attributed report of its own announcement; avoid unsupported claims. Skip trivial or poorly supported topics. Use only supplied cluster IDs.",
        {"limit":limit,"clusters":[{"id":c.id,"sources":[{"title":s.title,"publisher":s.publisher,"category":s.category,"date":s.date.date().isoformat(),"excerpt":s.excerpt[:180]} for s in c.sources[:2]]} for c in ordered]}, Curation)
    valid={c.id for c in ordered}
    seen=set()
    choices=[]
    for c in sorted(result.choices,key=lambda x:-x.score):
        if c.cluster_id in valid and c.cluster_id not in seen:
            seen.add(c.cluster_id); choices.append(c)
    return choices[:limit]


def is_research_story(story):
    """Classify using original evidence, not the model's broad story category."""
    sources=story.get("sources") or []
    return (all(s.get("category")=="Research" or s.get("publisher","").lower().startswith("arxiv") for s in sources)
            if sources else story.get("category")=="Research")


def weekly_selection(candidates, choices, limit=5):
    """Preserve the curated ranking while preferring a balanced edition.
    Accept only model-selected known IDs. Hold to one research-only story when
    there are enough industry developments, and permit at most two in a thin week.
    """
    by_id={s["id"]:s for s in candidates}
    ranked=list(dict.fromkeys(c.cluster_id for c in choices if c.cluster_id in by_id))
    selected=set()
    publishers={}
    research=0
    for publisher_cap,research_cap in ((2,1),(limit,1),(limit,2)):
        for id in ranked:
            if len(selected)>=limit:break
            if id in selected:continue
            story=by_id[id]
            paper=is_research_story(story)
            if paper and research>=research_cap:continue
            sources=story.get("sources") or []
            publisher=(sources[0].get("publisher") or "").casefold() if sources else ""
            if publisher and publishers.get(publisher,0)>=publisher_cap:continue
            selected.add(id)
            if paper:research+=1
            if publisher:publishers[publisher]=publishers.get(publisher,0)+1
    return [id for id in ranked if id in selected]
