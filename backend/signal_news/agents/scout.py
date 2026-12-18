"""Scout: reads every candidate event and tags it.

Why a separate agent: a busy day has 150+ events. Sorting them needs language
understanding, but not the big model. A small, fast model does it in batches so the
large model's daily quota is kept for judgment and writing.
"""
from ..models import ScoutReport
from ..sources import INTERESTS

TASK = (
    "For each technology news event, return: category; up to 3 reader interests from the allowed list; event_type; "
    "and routine=true if it is NOT industry news a working technologist needs: minor version bumps, small feature "
    "promotions, tutorials or how-tos, opinion pieces, product deals and reviews, listicles, event recaps, or "
    "marketing posts. Real launches, funding, acquisitions, layoffs, outages, breaches, lawsuits, regulation, earnings "
    "and major research results are NOT routine. Allowed interests: " + ", ".join(INTERESTS) + ". "
    "Return one tag per event id; use only the ids given."
)


def scout(llm, clusters, batch_size: int = 35):
    """Fill cluster.tags in place. Clusters the model skips get neutral tags."""
    for start in range(0, len(clusters), batch_size):
        batch = clusters[start:start + batch_size]
        data = {"events": [{"id": c.id, "headline": c.title,
                            "excerpt": next((s.excerpt[:160] for s in c.sources if s.excerpt), ""),
                            "outlets": sorted({s.publisher for s in c.sources})[:5]} for c in batch]}
        try:
            report = llm.generate("scout", TASK, data, ScoutReport, max_tokens=2400)
        except Exception as exc:
            print("Scout batch skipped:", type(exc).__name__, flush=True)
            continue
        by_id = {c.id: c for c in batch}
        for tag in report.tags:
            cluster = by_id.get(tag.cluster_id)
            if cluster is not None:
                cluster.tags = {"category": tag.category, "interests": [i for i in tag.interests if i in INTERESTS],
                                "event_type": tag.event_type, "routine": tag.routine}
    return clusters
