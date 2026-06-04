"""Utility: list every FREE model currently on OpenRouter.

    python -m ai_influencer.models

Use it to pick replacements for any model in config.MODELS.
"""

import json
import urllib.request


def list_free():
    with urllib.request.urlopen("https://openrouter.ai/api/v1/models", timeout=30) as r:
        data = json.load(r)

    free = []
    for m in data.get("data", []):
        mid = m.get("id", "")
        pr = m.get("pricing", {})
        if mid.endswith(":free") or (pr.get("prompt") in ("0", "0.0") and pr.get("completion") in ("0", "0.0")):
            free.append((mid, m.get("context_length")))

    free.sort()
    print(f"{len(free)} free models on OpenRouter:\n")
    for mid, ctx in free:
        ctx_k = f"{ctx // 1000}K" if ctx else "?"
        print(f"  {mid:<55} {ctx_k:>6} ctx")


if __name__ == "__main__":
    list_free()
