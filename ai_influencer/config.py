"""Central configuration for the AI Influencer pipeline.

Everything here runs on OpenRouter FREE models — a ₹0 stack.
Each agent has a primary model plus fallbacks, because free models are
frequently rate-limited (HTTP 429). The OpenRouter client walks the list
until one succeeds.
"""

import os

# --- OpenRouter -------------------------------------------------------------
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1/chat/completions"

# Optional attribution headers (used by OpenRouter for ranking; harmless if blank)
APP_URL = os.getenv("APP_URL", "https://github.com/your/ai-influencer")
APP_TITLE = os.getenv("APP_TITLE", "AI Influencer")

# --- Models per agent -------------------------------------------------------
# The first entry is the primary; the rest are fallbacks tried in order.
# All are :free on OpenRouter. Swap freely from `python -m ai_influencer.models`.
MODELS = {
    # Instruction-following (non-reasoning) models first — they emit clean JSON.
    # Reasoning models burn the token budget on chain-of-thought.
    "researcher": [
        "qwen/qwen3-next-80b-a3b-instruct:free",
        "meta-llama/llama-3.3-70b-instruct:free",
        "z-ai/glm-4.5-air:free",
        "moonshotai/kimi-k2.6:free",
    ],
    "analyst": [
        "meta-llama/llama-3.3-70b-instruct:free",
        "qwen/qwen3-next-80b-a3b-instruct:free",
        "z-ai/glm-4.5-air:free",
        "deepseek/deepseek-v4-flash:free",
    ],
    "content_creator": [
        "meta-llama/llama-3.3-70b-instruct:free",
        "moonshotai/kimi-k2.6:free",
        "qwen/qwen3-next-80b-a3b-instruct:free",
        "z-ai/glm-4.5-air:free",
    ],
}

# --- News sources (free public RSS feeds — no API keys needed) ---------------
RSS_FEEDS = [
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://venturebeat.com/category/ai/feed/",
    "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
    "https://www.technologyreview.com/topic/artificial-intelligence/feed",
    "https://www.wired.com/feed/tag/ai/latest/rss",
    "https://feeds.arstechnica.com/arstechnica/index",
    # Google News query feed — broad net for anything labelled "AI"
    "https://news.google.com/rss/search?q=artificial+intelligence+when:1d&hl=en-US&gl=US&ceid=US:en",
    # Hacker News front page (filtered for AI keywords downstream)
    "https://hnrss.org/frontpage",
]

# --- Pipeline tuning --------------------------------------------------------
HOURS_LOOKBACK = int(os.getenv("HOURS_LOOKBACK", "36"))   # how recent a story must be
MAX_RAW_ITEMS = int(os.getenv("MAX_RAW_ITEMS", "60"))     # cap items fed to researcher LLM
TOP_STORIES = int(os.getenv("TOP_STORIES", "6"))          # stories researcher surfaces
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output")

# Keywords used to keep generic feeds (HN, Google News) on-topic
AI_KEYWORDS = [
    "ai", "artificial intelligence", "machine learning", "ml ", "llm",
    "gpt", "openai", "anthropic", "claude", "gemini", "deepmind", "llama",
    "mistral", "nvidia", "neural", "model", "agent", "chatbot", "diffusion",
    "transformer", "hugging face", "deepseek", "qwen", "grok", "copilot",
]
