"""Free AI-news scraping via public RSS feeds. No API keys, no cost.

Uses `feedparser` to read each feed, filters to recent + on-topic items,
de-duplicates by title, and returns clean dicts for the researcher agent.
"""

from __future__ import annotations

import re
import time
from datetime import datetime, timedelta, timezone

import feedparser

from ai_influencer import config

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def _clean(text: str | None) -> str:
    if not text:
        return ""
    text = _TAG_RE.sub(" ", text)          # strip HTML
    text = _WS_RE.sub(" ", text)           # collapse whitespace
    return text.strip()


def _published_dt(entry) -> datetime | None:
    for key in ("published_parsed", "updated_parsed"):
        tm = entry.get(key)
        if tm:
            return datetime.fromtimestamp(time.mktime(tm), tz=timezone.utc)
    return None


def _is_on_topic(title: str, summary: str) -> bool:
    blob = f"{title} {summary}".lower()
    return any(kw in blob for kw in config.AI_KEYWORDS)


def fetch_news(
    feeds: list[str] | None = None,
    hours: int | None = None,
    max_items: int | None = None,
) -> list[dict]:
    """Return a de-duplicated list of recent AI-news items.

    Each item: {title, summary, link, source, published}
    """
    feeds = feeds or config.RSS_FEEDS
    hours = hours or config.HOURS_LOOKBACK
    max_items = max_items or config.MAX_RAW_ITEMS

    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    seen_titles: set[str] = set()
    items: list[dict] = []

    for url in feeds:
        try:
            parsed = feedparser.parse(url)
        except Exception as e:  # noqa: BLE001 - one bad feed shouldn't kill the run
            print(f"   ⚠ feed failed: {url} ({e})")
            continue

        source = _clean(parsed.feed.get("title")) or url.split("/")[2]
        generic_feed = ("news.google.com" in url) or ("hnrss.org" in url)

        for entry in parsed.entries:
            title = _clean(entry.get("title"))
            if not title:
                continue
            key = title.lower()[:80]
            if key in seen_titles:
                continue

            summary = _clean(entry.get("summary") or entry.get("description"))
            published = _published_dt(entry)

            # Recency filter (keep items with no date — some feeds omit it)
            if published and published < cutoff:
                continue
            # Generic feeds must mention AI to count
            if generic_feed and not _is_on_topic(title, summary):
                continue

            seen_titles.add(key)
            items.append(
                {
                    "title": title,
                    "summary": summary[:600],
                    "link": entry.get("link", ""),
                    "source": source,
                    "published": published.isoformat() if published else "unknown",
                }
            )

    # Sort newest-first; undated items sink to the bottom
    items.sort(key=lambda x: x["published"], reverse=True)
    return items[:max_items]
