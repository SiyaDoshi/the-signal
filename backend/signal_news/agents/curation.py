from ..models import Curation
def is_research_cluster(cluster):
    return all(s.category=="Research" for s in cluster.sources)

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
    valid={c.id for c in clusters}
    seen=set()
    choices=[]
    for c in sorted(result.choices,key=lambda x:-x.score):
        if c.cluster_id in valid and c.cluster_id not in seen:
            seen.add(c.cluster_id); choices.append(c)
    return choices[:limit]
