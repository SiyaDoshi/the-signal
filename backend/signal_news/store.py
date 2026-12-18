"""Supabase access (REST + Storage). The secret key stays on the server.

Stored: compact story records, edition membership, logs, subscriber preferences.
Never stored: article text, raw feed dumps, images.
"""
import json
import re
from datetime import datetime, timedelta, timezone

import httpx

from .clustering import similarity
from .models import Edition, Story

STORY_FIELDS = ("id,headline,summary,significance,detail,category,depth,score,sources,facts,published_at,demo,"
                "who_affects,trust,interests,event_id")
LEGACY_STORY = {"id", "headline", "summary", "significance", "detail", "category", "depth", "score", "sources",
                "facts", "published_at", "demo"}
LEGACY_EDITION = {"id", "kind", "date", "title", "story_ids", "trend", "demo"}
LEGACY_CATEGORIES = {"AI", "Engineering", "Big Tech", "Startups", "Security", "Research", "Business"}


class Store:
    def __init__(self, settings, client: httpx.Client | None = None):
        if not settings.supabase_url or not settings.service_key:
            raise RuntimeError("Configure SUPABASE_URL and SUPABASE_SECRET_KEY")
        self.base = settings.supabase_url
        self.url = self.base + "/rest/v1/"
        self.headers = {"apikey": settings.service_key}
        if not settings.service_key.startswith("sb_secret_"):
            self.headers["Authorization"] = "Bearer " + settings.service_key
        self.client = client or httpx.Client(timeout=30)
        self.legacy = False  # True when the new columns aren't migrated yet
        self._full_stories: dict[str, dict] = {}

    # ---- REST basics --------------------------------------------------------------
    def call(self, method, path, params=None, data=None, prefer=None):
        headers = dict(self.headers)
        if prefer:
            headers["Prefer"] = prefer
        r = self.client.request(method, self.url + path, headers=headers, params=params, json=data)
        r.raise_for_status()
        return r.json() if r.content else None

    def select(self, table, **params):
        return self.call("GET", table, params=params) or []

    def upsert(self, table, data, conflict=None, ignore=False):
        return self.call("POST", table, params={"on_conflict": conflict} if conflict else None, data=data,
                         prefer="resolution=" + ("ignore-duplicates" if ignore else "merge-duplicates") + ",return=minimal")

    def _upsert_compatible(self, table, data, legacy_keys, conflict, ignore):
        try:
            return self.upsert(table, data, conflict, ignore)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != 400 or "column" not in exc.response.text.lower():
                raise
            print(f"{table}: new columns not migrated yet; saving the compatible subset", flush=True)
            self.legacy = True
            return self.upsert(table, {k: v for k, v in data.items() if k in legacy_keys}, conflict, ignore)

    # ---- stories and editions ---------------------------------------------------------
    def save_story(self, story: Story, vector=None):
        data = story.model_dump(mode="json")
        if vector is not None:
            data["embedding"] = vector
        if self.legacy and data["category"] not in LEGACY_CATEGORIES:
            data["category"] = "Business"
        self._full_stories[story.id] = story.model_dump(mode="json")
        self._upsert_compatible("stories", data, LEGACY_STORY | {"embedding"}, "id", ignore=False)

    def save_edition(self, edition: Edition):
        data = edition.model_dump(mode="json")
        self._upsert_compatible("editions", data, LEGACY_EDITION, "id", ignore=False)
        if self.legacy:
            # Until the migration runs, keep the fields the old table can't hold in a small JSON
            # file beside the edition, so the site, audio and email still get the full edition.
            stories = {i: self._full_stories[i] for i in edition.story_ids if i in self._full_stories}
            self.save_sidecar({**data, "stories": stories})

    # ---- sidecar for an unmigrated database ---------------------------------------------
    def save_sidecar(self, data: dict):
        self.ensure_bucket()
        self.upload(f"editions/{data['id']}.json", json.dumps(data, default=str).encode(), "application/json",
                    cache="no-cache")

    def sidecar(self, id: str) -> dict | None:
        r = self.client.get(f"{self.base}/storage/v1/object/public-assets/editions/{id}.json", headers=self.headers)
        return r.json() if r.status_code == 200 else None

    def _with_sidecar(self, row):
        if row is None or row.get("sections"):
            return row
        extra = self.sidecar(row["id"]) or {}
        self._full_stories.update(extra.pop("stories", {}) or {})
        return {**extra, **{k: v for k, v in row.items() if v is not None}, "sections": extra.get("sections") or {}}

    def backfill(self) -> int:
        """Copy editions kept in Storage (before the migration) into the new columns."""
        try:
            rows = self.select("editions", select="id,sections", demo="eq.false", order="date.desc", limit=60)
        except httpx.HTTPStatusError:
            return 0  # not migrated yet
        rows = [r for r in rows if not r.get("sections")]
        moved = 0
        for row in rows:
            data = self.sidecar(row["id"])
            if not data:
                continue
            stories = data.pop("stories", {}) or {}
            for sid, story in stories.items():
                self.call("PATCH", "stories", params={"id": "eq." + sid},
                          data={k: v for k, v in story.items() if k != "id"})
            self.call("PATCH", "editions", params={"id": "eq." + row["id"]},
                      data={k: v for k, v in data.items() if k != "id"})
            moved += 1
            print(f"Backfilled {row['id']} ({len(stories)} stories)", flush=True)
        return moved

    def update_sections(self, edition: dict, sections: dict):
        """Write edition.sections, to the column or (before the migration) to the sidecar."""
        try:
            self.call("PATCH", "editions", params={"id": "eq." + edition["id"]}, data={"sections": sections})
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != 400:
                raise
            data = self.sidecar(edition["id"]) or {k: v for k, v in edition.items()}
            data["sections"] = sections
            data.setdefault("stories", {i: self._full_stories[i] for i in edition["story_ids"] if i in self._full_stories})
            self.save_sidecar(data)

    def _story_select(self):
        return STORY_FIELDS if not self.legacy else ",".join(sorted(LEGACY_STORY))

    def stories(self, ids):
        valid = [i for i in ids if re.fullmatch(r"[a-z0-9-]{1,64}", i)]
        if not valid:
            return []
        try:
            rows = self.select("stories", select=self._story_select(), id="in.(" + ",".join(valid) + ")", limit=len(valid))
        except httpx.HTTPStatusError:
            self.legacy = True
            rows = self.select("stories", select=self._story_select(), id="in.(" + ",".join(valid) + ")", limit=len(valid))
        indexed = {r["id"]: {**r, **self._full_stories.get(r["id"], {})} for r in rows}
        return [indexed[i] for i in valid if i in indexed]

    def recent(self, days=30, limit=200):
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        try:
            return self.select("stories", select=self._story_select(), published_at="gte." + cutoff,
                               order="published_at.desc", limit=limit, demo="eq.false")
        except httpx.HTTPStatusError:
            self.legacy = True
            return self.select("stories", select=self._story_select(), published_at="gte." + cutoff,
                               order="published_at.desc", limit=limit, demo="eq.false")

    def edition(self, id):
        return self._with_sidecar(next(iter(self.select("editions", id="eq." + id, limit=1)), None))

    def latest(self, kind):
        return self._with_sidecar(next(iter(self.select("editions", kind="eq." + kind, demo="eq.false",
                                                        order="date.desc", limit=1)), None))

    def published_daily_stories(self, days=7):
        start = (datetime.now(timezone.utc).date() - timedelta(days=days - 1)).isoformat()
        editions = self.select("editions", select="story_ids", kind="eq.daily", demo="eq.false", date="gte." + start,
                               order="date.desc", limit=days)
        ids = list(dict.fromkeys(i for e in editions for i in e["story_ids"]))
        return self.stories(ids)

    def related(self, text: str, vector=None, recent=None, threshold: float = 0.86) -> list[dict]:
        """Earlier stories about the same event (for timelines and 'what changed')."""
        if vector is not None:
            try:
                rows = self.call("POST", "rpc/match_stories", data={"query_embedding": vector, "match_count": 3})
                return [r for r in rows if r.get("similarity", 0) >= threshold]
            except httpx.HTTPError:
                pass
        rows = recent if recent is not None else self.recent(30)
        scored = [(similarity(text, r["headline"]), r) for r in rows]
        return [r for s, r in sorted(scored, key=lambda x: x[0], reverse=True)[:3] if s >= 0.45]

    # ---- dedup and momentum ----------------------------------------------------------
    def seen(self) -> set[str]:
        return {r["source_id"] for r in self.select("seen_sources", select="source_id", limit=10000)}

    def mark_seen(self, ids):
        if ids:
            self.upsert("seen_sources", [{"source_id": i} for i in sorted(set(ids))], "source_id", ignore=True)

    def observe(self, ids) -> dict[str, datetime]:
        """Record when each item was first seen; return first-seen times. Optional table."""
        ids = sorted(set(ids))
        if not ids:
            return {}
        try:
            self.upsert("observed_items", [{"id": i} for i in ids], "id", ignore=True)
            found = {}
            for start in range(0, len(ids), 150):
                chunk = ids[start:start + 150]
                for r in self.select("observed_items", select="id,first_seen", id="in.(" + ",".join(chunk) + ")"):
                    found[r["id"]] = datetime.fromisoformat(r["first_seen"].replace("Z", "+00:00"))
            return found
        except httpx.HTTPStatusError:
            return {}

    def cleanup(self):
        now = datetime.now(timezone.utc)
        self.call("DELETE", "seen_sources", params={"seen_at": "lt." + (now - timedelta(days=45)).isoformat()})
        try:
            self.call("DELETE", "observed_items", params={"first_seen": "lt." + (now - timedelta(days=4)).isoformat()})
        except httpx.HTTPStatusError:
            pass

    # ---- storage (audio and email previews) ---------------------------------------------
    def ensure_bucket(self, name="public-assets"):
        r = self.client.post(self.base + "/storage/v1/bucket", headers=self.headers,
                             json={"id": name, "name": name, "public": True})
        if r.status_code not in (200, 201, 400, 409):
            r.raise_for_status()

    def upload(self, path: str, content: bytes, content_type: str, bucket="public-assets", cache="max-age=86400") -> str:
        r = self.client.post(f"{self.base}/storage/v1/object/{bucket}/{path}", content=content,
                             headers={**self.headers, "Content-Type": content_type, "x-upsert": "true",
                                      "Cache-Control": cache})
        r.raise_for_status()
        return f"{self.base}/storage/v1/object/public/{bucket}/{path}"

    def prune_audio(self, keep_days=30, bucket="public-assets"):
        r = self.client.post(f"{self.base}/storage/v1/object/list/{bucket}", headers=self.headers,
                             json={"prefix": "audio", "limit": 1000})
        if r.status_code >= 400:
            return
        cutoff = datetime.now(timezone.utc) - timedelta(days=keep_days)
        old = [f"audio/{o['name']}" for o in r.json()
               if o.get("created_at") and datetime.fromisoformat(o["created_at"].replace("Z", "+00:00")) < cutoff]
        if old:
            self.client.request("DELETE", f"{self.base}/storage/v1/object/{bucket}", headers=self.headers,
                                json={"prefixes": old})
