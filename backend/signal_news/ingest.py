"""Fetch only approved public RSS feeds; feed text is transient."""
import hashlib
import html
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
from email.utils import parsedate_to_datetime
import httpx
from .models import Source

# Conservative starter list: verify feed access/terms and enable explicitly for publication.
FEEDS = [
    ("Google AI", "https://blog.google/innovation-and-ai/feed/", "AI"),
    ("GitHub Blog", "https://github.blog/feed/", "Engineering"),
    ("Hacker News", "https://news.ycombinator.com/rss", "Engineering"),
    ("Mozilla Blog", "https://blog.mozilla.org/en/feed/", "Big Tech"),
    ("arXiv CS AI", "https://rss.arxiv.org/rss/cs.AI", "Research"),
    ("CISA", "https://www.cisa.gov/cybersecurity-advisories/all.xml", "Security"),
]
TRACKING = {"fbclid", "gclid", "ref", "source"}

def canonical_url(raw: str) -> str:
    p = urlsplit(raw.strip())
    if p.scheme not in {"https", "http"} or not p.hostname or p.username or p.password:
        raise ValueError("Expected public HTTP(S) URL")
    q = [(k,v) for k,v in parse_qsl(p.query) if not k.lower().startswith("utm_") and k.lower() not in TRACKING]
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path or "/", urlencode(sorted(q)), ""))

def stable_id(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()[:32]

def clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", value))).strip()

def collect(max_per_feed: int = 20, days: int = 3) -> list[Source]:
    import feedparser
    result: dict[str, Source] = {}
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    with httpx.Client(timeout=15, follow_redirects=True, headers={"User-Agent":"TheSignal/0.1 (RSS research prototype)"}) as client:
        for publisher, url, category in FEEDS:
            try:
                with client.stream("GET", url) as response:
                    response.raise_for_status()
                    buf = bytearray()
                    for chunk in response.iter_bytes():
                        buf.extend(chunk)
                        if len(buf) > 3_000_000:
                            raise ValueError("Feed too large")
                feed = feedparser.parse(bytes(buf))
                for e in feed.entries[:max_per_feed]:
                    try:
                        link = canonical_url(e.link)
                        parsed = e.get("published_parsed") or e.get("updated_parsed")
                        if not parsed:
                            continue
                        stamp = datetime(*parsed[:6], tzinfo=timezone.utc)
                        if stamp < cutoff or stamp > datetime.now(timezone.utc) + timedelta(days=1):
                            continue
                        source = Source(id=stable_id(link), title=clean(e.title)[:300], publisher=publisher, url=link, date=stamp,
                                        excerpt=clean(e.get("summary",""))[:1500], category=category)
                        result[source.id] = source
                    except (ValueError, AttributeError):
                        continue
            except Exception as exc:
                print(f"Feed skipped: {publisher} ({type(exc).__name__})")
    return list(result.values())
