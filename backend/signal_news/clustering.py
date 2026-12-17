"""Conservative title matching. Similar topics are not automatically the same event."""
import re
from .models import Source, Cluster
from .ingest import stable_id
STOP = set("a an the in on for and is are of from to with as at by this how why new its it be".split())

def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{2,}", text.lower())) - STOP

def similarity(a: str, b: str) -> float:
    x,y = tokens(a),tokens(b)
    return len(x&y)/max(1,len(x|y))

def group(sources: list[Source], threshold: float = 0.56) -> list[Cluster]:
    groups: list[Cluster] = []
    seen=set()
    for s in sorted(sources,key=lambda s:s.date,reverse=True):
        if s.id in seen: continue
        seen.add(s.id)
        target=next((g for g in groups if all(similarity(s.title,t.title)>=threshold for t in g.sources)),None)
        if target: target.sources.append(s)
        else: groups.append(Cluster(id=stable_id(s.id), sources=[s]))
    return groups
