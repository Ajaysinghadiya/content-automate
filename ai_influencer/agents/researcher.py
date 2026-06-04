"""Agent 1 — Researcher.

Scrapes the day's AI news from free RSS feeds, then uses a free LLM to pick
and summarize the most newsworthy stories into clean structured JSON.
"""

from __future__ import annotations

import json

from ai_influencer import config
from ai_influencer.core import feeds, openrouter

SYSTEM = (
    "You are a sharp AI-news researcher for a popular tech influencer. "
    "You separate signal from noise: you favour concrete launches, model "
    "releases, funding, research breakthroughs, and policy shifts over "
    "vague opinion pieces and rehashed takes."
)

PROMPT = """Below are raw AI news items scraped today from multiple feeds.

Pick the {top_n} MOST newsworthy and distinct stories (no duplicates of the
same event). For each, write a tight factual summary in your own words.

Return ONLY valid JSON, no prose, in exactly this shape:
{{
  "stories": [
    {{
      "headline": "punchy 6-12 word headline",
      "summary": "2-3 sentence factual summary of what actually happened",
      "why_it_matters": "1 sentence on the significance",
      "source": "publication name",
      "link": "url",
      "tags": ["short","topic","tags"]
    }}
  ]
}}

RAW ITEMS:
{items}
"""


def _format_items(items: list[dict]) -> str:
    lines = []
    for i, it in enumerate(items, 1):
        lines.append(
            f"{i}. [{it['source']}] {it['title']}\n"
            f"   {it['summary']}\n"
            f"   link: {it['link']} | published: {it['published']}"
        )
    return "\n".join(lines)


def run(top_n: int | None = None) -> dict:
    top_n = top_n or config.TOP_STORIES

    print("🔎 Researcher: scraping AI news feeds…")
    raw = feeds.fetch_news()
    print(f"   collected {len(raw)} recent on-topic items")

    if not raw:
        raise RuntimeError(
            "No news items found. Feeds may be unreachable or HOURS_LOOKBACK too small."
        )

    print("🔎 Researcher: ranking & summarizing with LLM…")
    messages = [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": PROMPT.format(top_n=top_n, items=_format_items(raw)),
        },
    ]
    text = openrouter.chat(
        config.MODELS["researcher"], messages, temperature=0.4, max_tokens=6000
    )
    data = openrouter.extract_json(text)

    stories = data.get("stories", data if isinstance(data, list) else [])
    print(f"   surfaced {len(stories)} top stories")
    return {"stories": stories, "raw_count": len(raw)}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
