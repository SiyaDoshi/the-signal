"""Typed data shared by the pipeline, agents and storage."""
from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field, HttpUrl

Category = Literal["AI", "Engineering", "Big Tech", "Startups", "Security", "Research", "Business", "Policy", "Hardware"]
CATEGORIES = ["AI", "Engineering", "Big Tech", "Startups", "Security", "Research", "Business", "Policy", "Hardware"]


class Source(BaseModel):
    id: str
    title: str
    publisher: str
    url: HttpUrl
    date: datetime
    excerpt: str = ""  # transient; never persisted
    kind: str = "press"
    tier: int = 2
    paywalled: bool = False
    hn_points: int = 0
    listed_by: list[str] = Field(default_factory=list)  # Techmeme, Hacker News, ...


class Cluster(BaseModel):
    """Items from different outlets about the same event."""
    id: str
    sources: list[Source]
    score: float = 0
    signals: dict = Field(default_factory=dict)
    tags: dict = Field(default_factory=dict)
    previous: list[dict] = Field(default_factory=list)  # earlier stories about this event

    @property
    def title(self) -> str:
        primary = [s for s in self.sources if s.kind in ("primary", "eng")]
        press = sorted((s for s in self.sources if s.kind not in ("signal",)), key=lambda s: s.tier)
        best = (press or primary or self.sources)[0]
        return best.title


# ---- Scout -------------------------------------------------------------------
class ScoutTag(BaseModel):
    cluster_id: str
    category: Category
    interests: list[str] = Field(default_factory=list, max_length=4)
    event_type: Literal["launch", "funding", "acquisition", "policy", "security", "research", "people", "earnings",
                        "outage", "legal", "layoffs", "partnership", "analysis", "other"] = "other"
    routine: bool = False  # minor version bump, routine feature promo, how-to, opinion, listicle


class ScoutReport(BaseModel):
    tags: list[ScoutTag]


# ---- Editor-in-chief ------------------------------------------------------------
class Pick(BaseModel):
    cluster_id: str
    decision: Literal["essential", "work", "noticed", "skip"]
    reason: str = Field(max_length=240)


class EditorPlan(BaseModel):
    picks: list[Pick]


class EditionPass(BaseModel):
    day_line: str = Field(description="One sentence that sums up the day for a busy reader")
    order: list[str] = Field(description="Essential story ids, most important first")
    drop: list[str] = Field(default_factory=list, description="Story ids that duplicate another story")


class WeeklyPlan(BaseModel):
    story_ids: list[str]
    day_line: str
    trend_title: str
    trend: str
    career_signal: str
    trend_story_ids: list[str] = Field(default_factory=list)


# ---- Reporter and Fact-checker ----------------------------------------------------
class Claim(BaseModel):
    text: str
    source_ids: list[str]


class Affected(BaseModel):
    group: str = Field(max_length=40)
    effect: str = Field(max_length=220)


class Draft(BaseModel):
    headline: str
    what_happened: str
    why_it_matters: str
    who_it_affects: list[Affected] = Field(default_factory=list, max_length=4)
    background: list[str] = Field(default_factory=list, max_length=2)
    claims: list[Claim]
    category: Category
    interests: list[str] = Field(default_factory=list, max_length=4)


class Verdict(BaseModel):
    claim: str
    status: Literal["supported", "partly", "unsupported", "contradicted"]
    note: str = ""


class CheckReport(BaseModel):
    verdicts: list[Verdict]
    issues: list[str] = Field(default_factory=list, description="Precise corrections for the writer")
    disputed: bool = False


# ---- Producer --------------------------------------------------------------------
class Segment(BaseModel):
    story_id: str | None = None
    text: str


class Script(BaseModel):
    segments: list[Segment]


# ---- Stored records ---------------------------------------------------------------
class Story(BaseModel):
    id: str
    headline: str
    summary: str  # what happened
    significance: str  # why it matters
    detail: list[str] = Field(default_factory=list)  # background
    who_affects: list[dict] = Field(default_factory=list)
    trust: dict = Field(default_factory=dict)
    category: Category
    interests: list[str] = Field(default_factory=list)
    depth: Literal["lead", "standard", "brief"] = "standard"
    score: int = 0
    sources: list[dict]
    facts: list[dict] = Field(default_factory=list)
    event_id: str = ""
    published_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    demo: bool = False


class Edition(BaseModel):
    id: str
    kind: Literal["daily", "weekly"]
    date: str
    title: str
    story_ids: list[str]
    sections: dict = Field(default_factory=dict)
    day_line: str = ""
    trend: str = ""
    career_signal: str = ""
    log: dict = Field(default_factory=dict)
    demo: bool = False
