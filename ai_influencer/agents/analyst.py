"""Agent 2 — Analyst.

Takes the researcher's stories and figures out the angle: which ONE story to
lead with today, why the audience cares, the bigger trend, and the
contrarian/hot take that makes content stop the scroll.
"""

import json

from ai_influencer import config
from ai_influencer.core import openrouter

SYSTEM = (
    "You are a strategic AI analyst and editor for a viral tech content brand. "
    "You think about what a general-but-curious Instagram audience will find "
    "surprising, useful, or worth arguing about. You are opinionated and clear."
)

PROMPT = """Here are today's top AI stories (JSON):

{stories}

Analyze them and choose the single best story to build today's Instagram post
around — the one with the most scroll-stopping potential. Then give the
content team everything they need.

Return ONLY valid JSON in exactly this shape:
{{
  "lead_story": {{
    "headline": "the chosen story headline",
    "link": "url"
  }},
  "why_this_one": "why this beats the others for short-form video",
  "audience_takeaway": "the ONE thing a viewer should remember",
  "bigger_trend": "the larger pattern this fits into",
  "hot_take": "a punchy, slightly contrarian opinion to spark comments",
  "key_facts": ["3-5 concrete facts/numbers to cite for credibility"],
  "honorable_mentions": ["1-2 other strong stories worth a carousel slide"]
}}
"""


def run(stories: list[dict]) -> dict:
    print("🧠 Analyst: finding the angle…")
    messages = [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": PROMPT.format(stories=json.dumps(stories, indent=2)),
        },
    ]
    text = openrouter.chat(
        config.MODELS["analyst"], messages, temperature=0.6, max_tokens=1800
    )
    analysis = openrouter.extract_json(text)
    lead = analysis.get("lead_story", {}).get("headline", "?")
    print(f"   lead story: {lead}")
    return analysis


if __name__ == "__main__":
    from ai_influencer.agents import researcher

    res = researcher.run()
    print(json.dumps(run(res["stories"]), indent=2))
