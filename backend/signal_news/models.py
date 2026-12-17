from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field, HttpUrl, field_validator

Category = Literal["AI", "Engineering", "Big Tech", "Startups", "Security", "Research", "Business"]
CATEGORIES = ["AI", "Engineering", "Big Tech", "Startups", "Security", "Research", "Business"]

class Source(BaseModel):
    id: str
    title: str
    publisher: str
    url: HttpUrl
    date: datetime
    excerpt: str = ""  # transient; never persisted
    category: Category = "Engineering"

class Cluster(BaseModel):
    id: str
    sources: list[Source]

class Choice(BaseModel):
    cluster_id: str
    title: str
    category: Category
    score: int = Field(ge=0, le=100)
    depth: Literal["lead", "standard", "brief"]
    reason: str

class Curation(BaseModel):
    choices: list[Choice]

class Fact(BaseModel):
    claim: str
    source_ids: list[str]
    status: Literal["supported", "reported", "disputed", "unverified"]

class Research(BaseModel):
    overview: str
    facts: list[Fact]
    gaps: list[str] = []

class Review(BaseModel):
    facts: list[Fact]
    concerns: list[str] = []

class Draft(BaseModel):
    headline: str
    summary: str
    significance: str
    detail: list[str] = []
    citations: list[str]
    category: Category

class Editorial(BaseModel):
    approved: bool
    feedback: list[str]

class Story(BaseModel):
    id: str
    headline: str
    summary: str
    significance: str
    detail: list[str]
    category: Category
    depth: Literal["lead", "standard", "brief"]
    score: int
    sources: list[dict]
    facts: list[Fact] = []
    published_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    demo: bool = False

class Edition(BaseModel):
    id: str
    kind: Literal["daily", "weekly"]
    date: str
    title: str
    story_ids: list[str]
    trend: str = ""
    demo: bool = False
