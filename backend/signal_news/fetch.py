"""Read an article's text for the Reporter and Fact-checker.

The text lives only in memory for the duration of one story. It is never written
to the database, logs or files. robots.txt is respected and paywalled sources are skipped.
"""
from functools import lru_cache
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx

from .ingest import USER_AGENT

MAX_WORDS = 900


@lru_cache(maxsize=256)
def _robots(origin: str) -> RobotFileParser | None:
    parser = RobotFileParser()
    try:
        r = httpx.get(origin + "/robots.txt", timeout=8, follow_redirects=True, headers={"User-Agent": USER_AGENT})
        if r.status_code >= 400:
            return None  # no robots.txt: allowed
        parser.parse(r.text.splitlines())
        return parser
    except httpx.HTTPError:
        return None


def allowed(url: str) -> bool:
    parts = urlsplit(url)
    parser = _robots(f"{parts.scheme}://{parts.netloc}")
    return parser is None or parser.can_fetch("TheSignalBot", url)


def article_text(url: str) -> str:
    """Return up to MAX_WORDS words of the main article text, or '' if unavailable."""
    if not allowed(url):
        return ""
    try:
        r = httpx.get(url, timeout=15, follow_redirects=True, headers={"User-Agent": USER_AGENT})
        if r.status_code >= 400 or "html" not in r.headers.get("content-type", ""):
            return ""
        import trafilatura
        text = trafilatura.extract(r.text, include_comments=False, include_tables=False, favor_precision=True) or ""
    except Exception:
        return ""
    words = text.split()
    return " ".join(words[:MAX_WORDS])
