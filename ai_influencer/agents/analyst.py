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

PROMPT = """Here are today's top AI stories, numbered:

{stories}

Analyze them and choose the single best story to build today's Instagram post
around — the one with the most scroll-stopping potential. Then give the
content team everything they need.

Refer to the chosen story ONLY by its number. Do NOT copy any URLs into your
answer — they are long and waste space.

Return ONLY valid JSON in exactly this shape:
{{
  "lead_index": 1,
  "why_this_one": "why this beats the others for short-form video",
  "audience_takeaway": "the ONE thing a viewer should remember",
  "bigger_trend": "the larger pattern this fits into",
  "hot_take": "a punchy, slightly contrarian opinion to spark comments",
  "key_facts": ["3-5 concrete facts/numbers to cite for credibility"],
  "honorable_mentions": ["1-2 other strong stories worth a carousel slide"]
}}
"""


def _number_stories(stories: list[dict]) -> str:
    """Render stories as a compact numbered list WITHOUT the long URLs.

    Echoing the giant Google News redirect URLs back through the model
    truncates its JSON, so we keep links out of the prompt entirely and
    resolve them from `lead_index` afterwards.
    """
    lines = []
    for i, s in enumerate(stories, 1):
        lines.append(
            f"{i}. {s.get('headline', '')}\n"
            f"   {s.get('summary', '')}\n"
            f"   why it matters: {s.get('why_it_matters', '')} "
            f"(source: {s.get('source', '')})"
        )
    return "\n".join(lines)


def run(stories: list[dict]) -> dict:
    print("🧠 Analyst: finding the angle…")
    messages = [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": PROMPT.format(stories=_number_stories(stories)),
        },
    ]
    text = openrouter.chat(
        config.MODELS["analyst"], messages, temperature=0.6, max_tokens=3000
    )
    analysis = openrouter.extract_json(text)

    # Resolve the chosen story (and its real link) from the index the model
    # returned, so the rest of the pipeline always has a valid lead_story.
    idx = analysis.get("lead_index")
    chosen = None
    if isinstance(idx, int) and 1 <= idx <= len(stories):
        chosen = stories[idx - 1]
    elif stories:
        chosen = stories[0]  # safe fallback if the model omitted/garbled the index

    if chosen:
        analysis["lead_story"] = {
            "headline": chosen.get("headline", ""),
            "link": chosen.get("link", ""),
        }

    lead = analysis.get("lead_story", {}).get("headline", "?")
    print(f"   lead story: {lead}")
    return analysis


if __name__ == "__main__":
    from ai_influencer.agents import researcher

    res = researcher.run()
    print(json.dumps(run(res["stories"]), indent=2))
