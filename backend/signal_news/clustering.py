"""Group items from different outlets into events.

Different outlets write different headlines for the same event, so matching uses
meaning (embeddings) when available, with a guard on shared names and numbers so two
different stories about the same company aren't merged. Without embeddings it falls
back to word overlap.
"""
import math
import re

from .ingest import stable_id
from .models import Cluster, Source

STOP = set("""a an the in on for and or is are was were of from to with as at by this that these how why what who new
its it be will can has have had not but after over into about than more most says said report reports amid via
your you we our their his her they them up out just now first also may could would should""".split())


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9][a-z0-9.\-]{1,}", text.lower())) - STOP


def names(text: str) -> set[str]:
    """Capitalised words and numbers: a cheap stand-in for named entities."""
    found = re.findall(r"\b(?:[A-Z][a-zA-Z0-9]+(?:[-.][A-Za-z0-9]+)*|\d[\d.,]*[%$BMK]?)\b", text)
    return {f.lower() for f in found if f.lower() not in STOP and len(f) > 1}


def similarity(a: str, b: str) -> float:
    x, y = tokens(a), tokens(b)
    return len(x & y) / max(1, len(x | y))


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def text_of(s: Source) -> str:
    return f"{s.title}. {s.excerpt[:240]}"


def same_event(a: Source, b: Source, va: list[float] | None, vb: list[float] | None, threshold: float) -> bool:
    shared_names = names(a.title) & names(b.title)
    word_overlap = similarity(a.title, b.title)
    if va is not None and vb is not None:
        return cosine(va, vb) >= threshold and (shared_names or word_overlap >= 0.15)
    if word_overlap >= 0.5:
        return True
    return len(shared_names) >= 2 and similarity(text_of(a), text_of(b)) >= 0.22


def group(sources: list[Source], vectors: dict[str, list[float]] | None = None, threshold: float = 0.84) -> list[Cluster]:
    vectors = vectors or {}
    clusters: list[Cluster] = []
    # Better sources first so each cluster is anchored on a solid report.
    ordered = sorted(sources, key=lambda s: (s.kind == "signal", s.tier, -s.date.timestamp()))
    for s in ordered:
        vs = vectors.get(s.id)
        target = None
        for c in clusters:
            anchor = c.sources[0]
            if same_event(s, anchor, vs, vectors.get(anchor.id), threshold):
                target = c
                break
        if target is not None:
            target.sources.append(s)
        else:
            clusters.append(Cluster(id=stable_id("cluster:" + s.id), sources=[s]))
    return clusters
