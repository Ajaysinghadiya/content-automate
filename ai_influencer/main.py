"""Orchestrator — runs the 3-agent AI Influencer pipeline end to end.

    Researcher  →  Analyst  →  Content Creator

Outputs a dated Markdown brief + raw JSON into ./output/.

Usage:
    export OPENROUTER_API_KEY=sk-or-...
    python -m ai_influencer.main
"""

import json
import os
from datetime import datetime

from ai_influencer import config
from ai_influencer.agents import analyst, content_creator, researcher


def _render_markdown(stories, analysis, package, date_str) -> str:
    hooks = package.get("hooks", [])
    rec = package.get("recommended_hook", 1)

    md = [f"# 🤖 AI Influencer — Daily Drop · {date_str}\n"]

    # --- The deliverable: the content package ---
    title = package.get("title") or "Today's Reel"
    md.append(f"## 🎬 {title}\n")
    md.append("### 🪝 Hook variations (pick one)\n")
    for i, h in enumerate(hooks, 1):
        star = " ⭐ *recommended*" if i == rec else ""
        md.append(f"{i}. **[{h.get('angle','')}]** {h.get('text','')}{star}")
    md.append("")

    md.append("### 📜 Full script\n")
    md.append(package.get("script", "") + "\n")

    md.append("### 📲 Caption\n")
    md.append(package.get("caption", "") + "\n")

    md.append("### 🏷️ Hashtags\n")
    md.append(" ".join(package.get("hashtags", [])) + "\n")

    md.append("### 🎥 B-roll / visuals\n")
    for b in package.get("broll", []):
        md.append(f"- {b}")
    md.append("")

    if package.get("cta"):
        md.append(f"**CTA:** {package['cta']}\n")

    # --- The reasoning trail ---
    md.append("---\n## 🧠 Analyst brief\n")
    md.append(f"- **Lead story:** {analysis.get('lead_story', {}).get('headline','')}")
    md.append(f"- **Why this one:** {analysis.get('why_this_one','')}")
    md.append(f"- **Audience takeaway:** {analysis.get('audience_takeaway','')}")
    md.append(f"- **Bigger trend:** {analysis.get('bigger_trend','')}")
    md.append(f"- **Hot take:** {analysis.get('hot_take','')}")
    if analysis.get("key_facts"):
        md.append("- **Key facts:**")
        for f in analysis["key_facts"]:
            md.append(f"  - {f}")
    md.append("")

    md.append("## 🔎 Researcher: today's top stories\n")
    for s in stories:
        md.append(f"### {s.get('headline','')}")
        md.append(f"{s.get('summary','')}")
        md.append(f"*Why it matters:* {s.get('why_it_matters','')}")
        link = s.get("link", "")
        md.append(f"*Source:* {s.get('source','')} — {link}\n")

    return "\n".join(md)


def save_outputs(stories, analysis, package):
    """Persist the run as a dated Markdown brief + raw JSON. Returns the paths."""
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M")

    md = _render_markdown(stories, analysis, package, date_str)
    md_path = os.path.join(config.OUTPUT_DIR, f"{stamp}_ai_influencer.md")
    json_path = os.path.join(config.OUTPUT_DIR, f"{stamp}_ai_influencer.json")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(
            {"stories": stories, "analysis": analysis, "package": package},
            f,
            indent=2,
            ensure_ascii=False,
        )
    return md_path, json_path


def run():
    print("=" * 60)
    print("  🤖 AI INFLUENCER  ·  3-agent pipeline  ·  ₹0 / OpenRouter free")
    print("=" * 60)

    # 1) Research
    research = researcher.run()
    stories = research["stories"]

    # 2) Analyze
    analysis = analyst.run(stories)

    # 3) Create
    package = content_creator.run(analysis)

    # --- Persist ---
    md_path, json_path = save_outputs(stories, analysis, package)

    print("\n" + "=" * 60)
    print("  ✅ DONE")
    print(f"  📄 Script:  {md_path}")
    print(f"  🗂  JSON:    {json_path}")
    print("=" * 60)

    # Echo the headline deliverable to the terminal
    print(f"\n🎬 {package.get('title','')}\n")
    print("🪝 Hooks:")
    for i, h in enumerate(package.get("hooks", []), 1):
        print(f"   {i}. [{h.get('angle','')}] {h.get('text','')}")

    return md_path


if __name__ == "__main__":
    run()
