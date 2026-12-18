"""Collect recent items from the source registry. Feed text stays in memory only."""
import hashlib
import html
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx

from .models import Source
from .sources import FEEDS, HACKER_NEWS, Feed

TRACKING = {"fbclid", "gclid", "ref", "source", "guccounter", "mc_cid", "mc_eid", "smid", "taid"}
USER_AGENT = "TheSignalBot/1.0 (+https://the-signal-teal.vercel.app/about)"
MAX_FEED_BYTES = 4_000_000


def canonical_url(raw: str) -> str:
    p = urlsplit(raw.strip())
    if p.scheme not in {"https", "http"} or not p.hostname or p.username or p.password:
        raise ValueError("Expected public HTTP(S) URL")
    q = [(k, v) for k, v in parse_qsl(p.query) if not k.lower().startswith("utm_") and k.lower() not in TRACKING]
    host = p.netloc.lower().removeprefix("www.")
    return urlunsplit(("https", host, p.path.rstrip("/") or "/", urlencode(sorted(q)), ""))


def stable_id(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()[:32]


def clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", value or ""))).strip()


def _download(client: httpx.Client, url: str) -> bytes:
    with client.stream("GET", url) as response:
        response.raise_for_status()
        buf = bytearray()
        for chunk in response.iter_bytes():
            buf.extend(chunk)
            if len(buf) > MAX_FEED_BYTES:
                raise ValueError("Feed too large")
    return bytes(buf)


def _techmeme_link(entry) -> str | None:
    """Techmeme items describe someone else's article; point at the original."""
    match = re.search(r'<a href="(https?://(?!www\.techmeme\.com)[^"]+)"', entry.get("summary", ""))
    return match.group(1) if match else None


def read_feed(client: httpx.Client, feed: Feed, cutoff: datetime, max_items: int) -> list[Source]:
    import feedparser
    parsed = feedparser.parse(_download(client, feed.url))
    now = datetime.now(timezone.utc)
    items = []
    for e in parsed.entries[:max_items]:
        try:
            stamp_tuple = e.get("published_parsed") or e.get("updated_parsed")
            if not stamp_tuple:
                continue
            stamp = datetime(*stamp_tuple[:6], tzinfo=timezone.utc)
            if stamp < cutoff or stamp > now + timedelta(hours=6):
                continue
            link = e.link
            if feed.name == "Techmeme":
                link = _techmeme_link(e) or link
            url = canonical_url(link)
            items.append(Source(id=stable_id(url), title=clean(e.title)[:300], publisher=feed.name, url=url, date=stamp,
                                excerpt=clean(e.get("summary", ""))[:1200], kind=feed.kind, tier=feed.tier,
                                paywalled=feed.paywalled))
        except (ValueError, AttributeError):
            continue
    return items


def read_hacker_news(client: httpx.Client, cutoff: datetime) -> list[Source]:
    hits = client.get(HACKER_NEWS).raise_for_status().json().get("hits", [])
    items = []
    for h in hits:
        if not h.get("url") or not h.get("title"):
            continue
        try:
            stamp = datetime.fromtimestamp(h["created_at_i"], tz=timezone.utc)
            if stamp < cutoff:
                continue
            url = canonical_url(h["url"])
            items.append(Source(id=stable_id(url), title=clean(h["title"])[:300], publisher="Hacker News", url=url,
                                date=stamp, kind="signal", tier=2, hn_points=int(h.get("points") or 0)))
        except (ValueError, KeyError):
            continue
    return items


def collect(hours: int = 36, max_per_feed: int = 40, feeds: list[Feed] | None = None) -> tuple[list[Source], dict]:
    """Return de-duplicated recent items and a per-feed status report."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    feeds = FEEDS if feeds is None else feeds
    status: dict[str, str] = {}
    results: list[Source] = []
    with httpx.Client(timeout=20, follow_redirects=True, headers={"User-Agent": USER_AGENT}) as client:
        def run(feed: Feed):
            try:
                items = read_feed(client, feed, cutoff, max_per_feed)
                return feed.name, items, f"ok ({len(items)})"
            except Exception as exc:  # one broken feed never stops the edition
                return feed.name, [], f"failed ({type(exc).__name__})"

        with ThreadPoolExecutor(max_workers=12) as pool:
            for name, items, state in pool.map(run, feeds):
                status[name] = state
                results.extend(items)
        if feeds is FEEDS:
            try:
                hn = read_hacker_news(client, cutoff)
                status["Hacker News"] = f"ok ({len(hn)})"
                results.extend(hn)
            except Exception as exc:
                status["Hacker News"] = f"failed ({type(exc).__name__})"
    return merge_duplicates(results), status


def merge_duplicates(items: list[Source]) -> list[Source]:
    """The same URL from several feeds (e.g. Techmeme and the outlet itself) is one item.
    Keep the outlet's own record and remember which curated signals listed it."""
    by_id: dict[str, Source] = {}
    for s in items:
        current = by_id.get(s.id)
        if current is None:
            by_id[s.id] = s.model_copy(update={"listed_by": [s.publisher] if s.kind == "signal" else []})
            continue
        keep, other = (current, s) if current.kind != "signal" or s.kind == "signal" else (s, current)
        listed = set(current.listed_by) | ({s.publisher} if s.kind == "signal" else set())
        by_id[s.id] = keep.model_copy(update={
            "hn_points": max(current.hn_points, s.hn_points),
            "excerpt": keep.excerpt or other.excerpt,
            "listed_by": sorted(listed),
        })
    return list(by_id.values())
