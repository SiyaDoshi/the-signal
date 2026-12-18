"""Transparent importance signals, computed in code before any model sees a story.

The score is a shortlist filter, not the final judgment: the Editor-in-chief decides.
Every signal is kept so the run log can explain why an event ranked where it did.
"""
from datetime import datetime, timedelta, timezone

from .models import Cluster
from .sources import COUNTS_AS_COVERAGE

WEIGHTS = {
    "outlets": 34,  # independent outlets covering it (max at 6)
    "tier1": 10,  # covered by a tier-1 outlet
    "techmeme": 14,  # listed by Techmeme's editors
    "hn": 14,  # Hacker News points (max at 600)
    "primary": 6,  # the company/lab itself announced it
    "momentum": 12,  # new outlets joined in the last 8 hours
    "fresh": 6,  # first seen in the last 12 hours
    "routine": -25,  # Scout: minor release, promo, how-to or opinion
}


def signals(cluster: Cluster, first_seen: dict[str, datetime] | None = None, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    first_seen = first_seen or {}
    outlets = {s.publisher for s in cluster.sources if s.kind in COUNTS_AS_COVERAGE}
    listed = {name for s in cluster.sources for name in s.listed_by} | {s.publisher for s in cluster.sources if s.kind == "signal"}
    seen = [first_seen.get(s.id, s.date) for s in cluster.sources]
    recent = [s for s, t in zip(cluster.sources, seen) if t >= now - timedelta(hours=8) and s.kind in COUNTS_AS_COVERAGE]
    return {
        "outlets": len(outlets),
        "outlet_names": sorted(outlets),
        "tier1": any(s.tier == 1 and s.kind in COUNTS_AS_COVERAGE for s in cluster.sources),
        "techmeme": "Techmeme" in listed,
        "hn_points": max((s.hn_points for s in cluster.sources), default=0),
        "primary": any(s.kind in ("primary", "eng") for s in cluster.sources),
        "new_outlets_8h": len({s.publisher for s in recent}) if len(outlets) > 1 else 0,
        "fresh": min(seen) >= now - timedelta(hours=12) if seen else False,
        "routine": bool(cluster.tags.get("routine")),
    }


def score(sig: dict) -> float:
    total = WEIGHTS["outlets"] * min(sig["outlets"], 6) / 6
    total += WEIGHTS["tier1"] * sig["tier1"]
    total += WEIGHTS["techmeme"] * sig["techmeme"]
    total += WEIGHTS["hn"] * min(sig["hn_points"], 600) / 600
    total += WEIGHTS["primary"] * sig["primary"]
    total += WEIGHTS["momentum"] * min(sig["new_outlets_8h"], 3) / 3
    total += WEIGHTS["fresh"] * sig["fresh"]
    total += WEIGHTS["routine"] * sig["routine"]
    return round(max(0.0, total), 1)


def rank(clusters: list[Cluster], first_seen: dict[str, datetime] | None = None) -> list[Cluster]:
    for c in clusters:
        c.signals = signals(c, first_seen)
        c.score = score(c.signals)
    return sorted(clusters, key=lambda c: c.score, reverse=True)


def reference_events(clusters: list[Cluster], n: int = 8) -> list[Cluster]:
    """Events the outside world clearly treated as important, used as a yardstick in
    evaluation: listed by Techmeme or 200+ HN points, or covered by 3+ outlets."""
    strong = [c for c in clusters if c.signals.get("techmeme") or c.signals.get("hn_points", 0) >= 200
              or c.signals.get("outlets", 0) >= 3]
    return sorted(strong, key=lambda c: (c.signals.get("outlets", 0), c.signals.get("hn_points", 0)), reverse=True)[:n]
