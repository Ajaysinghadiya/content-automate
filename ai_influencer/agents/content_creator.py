"""Agent 3 — Content Creator.

Turns the analyst's brief into a complete, ready-to-film Instagram Reel
script PLUS 5 hook variations to A/B pick from.
"""

import json

from ai_influencer import config
from ai_influencer.core import openrouter

SYSTEM = (
    "You are a top-tier short-form scriptwriter for an AI/tech Instagram "
    "creator with millions of views. You write punchy, spoken-word scripts for "
    "30-45 second Reels: fast, concrete, no fluff, conversational, with a clear "
    "payoff and a comment-baiting CTA. You write for the EAR, not the page."
)

PROMPT = """Today's editorial brief (JSON):

{analysis}

Write a complete Instagram Reel package about the lead story.

Requirements:
- 5 DISTINCT hook variations (the first 1-2 spoken lines). Use different
  angles: shock-stat, bold-claim, question, story/relatable, contrarian.
- A full ~30-45s spoken script (≈90-130 words) with the body, the key facts
  woven in, and a strong close.
- An on-screen caption (with line breaks) and 8-12 hashtags.
- B-roll / visual suggestions timed to the script.

Return ONLY valid JSON in exactly this shape:
{{
  "title": "internal working title",
  "hooks": [
    {{"angle": "shock-stat", "text": "the spoken hook line"}},
    {{"angle": "bold-claim", "text": "..."}},
    {{"angle": "question", "text": "..."}},
    {{"angle": "story", "text": "..."}},
    {{"angle": "contrarian", "text": "..."}}
  ],
  "recommended_hook": 1,
  "script": "the full spoken script, starting AFTER the hook",
  "caption": "the on-screen / post caption with \\n line breaks",
  "hashtags": ["#ai", "..."],
  "broll": ["timestamped visual suggestion", "..."],
  "cta": "the closing call-to-action line"
}}
"""


def run(analysis: dict) -> dict:
    print("✍️  Content Creator: writing the script + hooks…")
    messages = [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": PROMPT.format(analysis=json.dumps(analysis, indent=2)),
        },
    ]
    text = openrouter.chat(
        config.MODELS["content_creator"],
        messages,
        temperature=0.9,
        max_tokens=2500,
    )
    package = openrouter.extract_json(text)
    print(f"   wrote {len(package.get('hooks', []))} hooks + full script")
    return package


if __name__ == "__main__":
    from ai_influencer.agents import analyst, researcher

    res = researcher.run()
    ana = analyst.run(res["stories"])
    print(json.dumps(run(ana), indent=2))
