from ..models import Curation
def curate(llm, clusters, limit):
    result=llm.generate(
        "Select at most the requested number of important distinct technology events. Consider actual impact, relevance, novelty and independent evidence. Do not equate popularity with truth. Select at most two lead features; use standard or brief for others. Skip trivial or poorly supported topics. Use only supplied cluster IDs.",
        {"limit":limit,"clusters":[{"id":c.id,"sources":[{"title":s.title,"publisher":s.publisher,"excerpt":s.excerpt[:400]} for s in c.sources[:5]]} for c in clusters[:60]]}, Curation)
    valid={c.id for c in clusters}
    seen=set()
    choices=[]
    for c in sorted(result.choices,key=lambda x:-x.score):
        if c.cluster_id in valid and c.cluster_id not in seen:
            seen.add(c.cluster_id); choices.append(c)
    return choices[:limit]
