# 🤖 AI Influencer — Daily Reel Generator

A fully autonomous, **completely free** 3-agent pipeline that wakes up, reads
today's AI news, and hands you a ready-to-film Instagram Reel — script, hooks,
caption, hashtags, and B-roll ideas included.

```
  🔎 Researcher  ──▶  🧠 Analyst  ──▶  ✍️ Content Creator
   scrapes & ranks      finds the best      writes the full
   today's AI news      story + hot-take    Reel package
```

> **Cost to run: ₹0 / $0.**
> News comes from free RSS feeds. LLMs run on [OpenRouter](https://openrouter.ai)'s free tier.
> The only requirement is a free OpenRouter API key.

---

## Table of Contents

- [How it works](#how-it-works)
- [Setup](#setup)
- [Running the web app (one-click)](#running-the-web-app-one-click)
- [Running the pipeline (CLI)](#running-the-pipeline-cli)
- [Expected output](#expected-output)
- [Running agents individually](#running-agents-individually)
- [Configuration](#configuration)
- [Project structure](#project-structure)
- [Scheduling daily runs](#scheduling-daily-runs)

---

## How it works

The pipeline is three agents running in sequence, each doing one job well:

| Agent | Role | What it produces |
|---|---|---|
| **🔎 Researcher** | Scrapes 8 public RSS feeds (TechCrunch, The Verge, VentureBeat, MIT Tech Review, Wired, Ars Technica, Google News, Hacker News), filters for AI content, and uses an LLM to surface the top stories with tight summaries | A ranked list of today's top AI stories |
| **🧠 Analyst** | Reads those stories and decides which ONE has the most scroll-stopping potential, identifies the bigger trend, and crafts a contrarian hot-take | An editorial brief with a lead story, audience takeaway, key facts, and hot-take |
| **✍️ Content Creator** | Turns the brief into a complete Instagram Reel package with 5 hook variations, a full ~40s spoken script, a caption, hashtags, and B-roll suggestions | A production-ready content package |

Every model in the stack has multiple free fallbacks — if one is rate-limited,
the next one is tried automatically.

---

## Setup

**Prerequisites:** Python 3.9+

### 1 — Clone and install the dependency

```bash
git clone <your-repo-url>
cd "AI Influencer"
pip install -r requirements.txt
```

There is exactly one third-party dependency: `feedparser`. Everything else is
Python standard library.

### 2 — Get a free OpenRouter API key

1. Go to [openrouter.ai/keys](https://openrouter.ai/keys)
2. Sign up (free) and create a key
3. Copy the key — it starts with `sk-or-v1-...`

### 3 — Configure your environment

```bash
cp .env.example .env
```

Open `.env` and paste your key:

```dotenv
OPENROUTER_API_KEY=sk-or-v1-your-key-here
```

Then export it into your shell session:

```bash
# macOS / Linux — one-liner that reads the file
set -a; source .env; set +a
```

Or simply export the variable directly:

```bash
export OPENROUTER_API_KEY=sk-or-v1-your-key-here
```

---

## Running the web app (one-click)

The easiest way to run the whole pipeline is the built-in web UI — a single
page with one **Start** button. It streams live progress for each agent and
renders the finished Reel (hooks, script, caption, hashtags, B-roll) right in
the browser.

```bash
python -m ai_influencer.web.app
```

Then open **http://127.0.0.1:5000** and click **▶ Start pipeline**.

- If `OPENROUTER_API_KEY` is set in your environment, the run starts immediately.
- If not, a password field appears in the UI — paste your key there and hit Start.
- Each run still writes the dated `.md` + `.json` files to `output/`.

> On Windows, set `PYTHONIOENCODING=utf-8` before launching so the emoji in the
> agents' console logs don't trip the default `cp1252` encoding.

![AI Influencer web UI — one Start button runs the full pipeline](docs/screenshot.png)

---

## Running the pipeline (CLI)

```bash
python -m ai_influencer.main
```

You'll see the three agents log their progress in real time:

```
============================================================
  🤖 AI INFLUENCER  ·  3-agent pipeline  ·  ₹0 / OpenRouter free
============================================================
🔎 Researcher: scraping AI news feeds…
   collected 47 recent on-topic items
🔎 Researcher: ranking & summarizing with LLM…
   surfaced 6 top stories
🧠 Analyst: finding the angle…
   lead story: Uber's CFO: AI Job Impact Worse Than Expected
✍️  Content Creator: writing the script + hooks…
   wrote 5 hooks + full script

============================================================
  ✅ DONE
  📄 Script:  output/2026-06-04_0900_ai_influencer.md
  🗂  JSON:    output/2026-06-04_0900_ai_influencer.json
============================================================

🎬 Uber CFO Admits AI Job Bloodbath

🪝 Hooks:
   1. [shock-stat]   Uber's CFO just admitted the quiet part out loud...
   2. [bold-claim]   The 'AI creates more jobs' promise is officially dead.
   3. [question]     Remember when tech CEOs promised AI would only augment your job?
   4. [story]        You were sold a productivity tool. Turns out it's a pink slip machine.
   5. [contrarian]   Silicon Valley keeps promising jobs. Uber's CFO just confessed the opposite.
```

The whole run takes roughly **30–90 seconds** depending on model response times.

---

## Expected output

Two files are written to the `output/` folder, named with a timestamp:

```
output/
  2026-06-04_0900_ai_influencer.md     ← the deliverable  (open this)
  2026-06-04_0900_ai_influencer.json   ← structured data  (for integrations)
```

### The Markdown file (`…_ai_influencer.md`)

This is the file you actually use. It contains everything in order:

```
🎬 [Reel working title]

🪝 Hook variations (pick one)
   Five hooks across different angles — shock-stat, bold-claim, question,
   story/relatable, contrarian. One is starred as recommended.

📜 Full script
   The complete ~40-second spoken script, ready to film.
   Written for the ear — fast, concrete, no filler.

📲 Caption
   The post caption with line breaks and emojis, ready to copy-paste.

🏷️ Hashtags
   8–12 hashtags covering the topic, trend, and reach.

🎥 B-roll / visuals
   Shot-by-shot visual suggestions, timestamped to the script.

CTA
   The closing call-to-action line.

---

🧠 Analyst brief
   Why this story was chosen, audience takeaway, bigger trend, hot take,
   and key facts with numbers to cite.

🔎 Researcher: today's top stories
   All surfaced stories with summaries, significance, and source links.
```

### The JSON file (`…_ai_influencer.json`)

Machine-readable version of the same data — useful if you want to pipe the
output into a Notion database, a scheduling tool, or your own frontend:

```json
{
  "stories": [ { "headline": "...", "summary": "...", "link": "..." } ],
  "analysis": { "lead_story": {}, "hot_take": "...", "key_facts": [] },
  "package": { "title": "...", "hooks": [], "script": "...", "caption": "...", "hashtags": [] }
}
```

---

## Running agents individually

You can run any single agent in isolation for debugging or exploration:

```bash
# Run only the Researcher — scrape feeds and rank stories
python -m ai_influencer.agents.researcher

# Run Researcher → Analyst (see which story is chosen and why)
python -m ai_influencer.agents.analyst

# Run the full chain through Content Creator (same as main, prints JSON)
python -m ai_influencer.agents.content_creator

# List all available free models on OpenRouter to swap into config.py
python -m ai_influencer.models
```

---

## Configuration

All knobs live in `ai_influencer/config.py` and can also be set via environment
variables (which take precedence):

| Setting | env var | Default | What it does |
|---|---|---|---|
| `HOURS_LOOKBACK` | `HOURS_LOOKBACK` | `36` | Only include stories published within this many hours |
| `MAX_RAW_ITEMS` | `MAX_RAW_ITEMS` | `60` | Cap on raw RSS items sent to the Researcher LLM |
| `TOP_STORIES` | `TOP_STORIES` | `6` | Number of stories the Researcher surfaces |
| `MODELS` | — | See `config.py` | Primary + fallback models per agent |
| `RSS_FEEDS` | — | 8 feeds in `config.py` | Add or remove news sources |

To swap models, edit the `MODELS` dict in `config.py`. Run
`python -m ai_influencer.models` to see what's currently free on OpenRouter.

---

## Project structure

```
AI Influencer/
├── ai_influencer/
│   ├── main.py              # Orchestrator — run this
│   ├── config.py            # Models, RSS feeds, pipeline tuning
│   ├── models.py            # Lists all free OpenRouter models
│   ├── core/
│   │   ├── feeds.py         # RSS scraping + recency/topic filtering
│   │   └── openrouter.py    # Free-model client with fallback + JSON extraction
│   ├── agents/
│   │   ├── researcher.py    # Agent 1 — news scraper & ranker
│   │   ├── analyst.py       # Agent 2 — story picker & strategist
│   │   └── content_creator.py  # Agent 3 — scriptwriter
│   └── web/
│       ├── app.py           # Flask web UI — one-click pipeline w/ live SSE
│       └── templates/
│           └── index.html   # Single-page UI: Start button + rendered Reel
├── output/                  # Generated files land here (git-ignored)
├── .env.example             # Copy to .env and add your key
├── requirements.txt         # feedparser + flask
└── README.md
```

---

## Scheduling daily runs

The pipeline is a single command — schedule it however you like.

**cron (macOS / Linux):**

```cron
# Every day at 9 AM — writes a fresh brief to output/
0 9 * * *  cd /path/to/AI\ Influencer && OPENROUTER_API_KEY=sk-or-... python3 -m ai_influencer.main
```

**macOS launchd, GitHub Actions, or any scheduler** work equally well — it's
just a Python command with no server, database, or external state.

---

Built to run for **₹0**. Swap the models, feeds, and prompts to make it yours.
