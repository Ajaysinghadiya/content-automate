"""Minimal OpenRouter chat client with free-model fallback + retries.

Free models on OpenRouter get rate-limited (429) and occasionally 503. This
client walks a list of candidate models and retries each with backoff so the
pipeline keeps running on a ₹0 budget.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from ai_influencer import config


class OpenRouterError(RuntimeError):
    pass


def _post(model: str, messages: list[dict], temperature: float, max_tokens: int) -> str:
    body = json.dumps(
        {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        config.OPENROUTER_BASE_URL,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": config.APP_URL,
            "X-Title": config.APP_TITLE,
        },
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    choices = payload.get("choices") or []
    if not choices:
        raise OpenRouterError(f"No choices returned: {json.dumps(payload)[:300]}")
    content = choices[0]["message"]["content"]
    if not content or not content.strip():
        raise OpenRouterError("Empty completion content")
    return content.strip()


def chat(
    models: list[str] | str,
    messages: list[dict],
    *,
    temperature: float = 0.7,
    max_tokens: int = 2048,
    retries_per_model: int = 2,
) -> str:
    """Run a chat completion, walking through `models` until one succeeds.

    Returns the assistant text. Raises OpenRouterError if every model fails.
    """
    if not config.OPENROUTER_API_KEY:
        raise OpenRouterError(
            "OPENROUTER_API_KEY is not set. Copy .env.example to .env and add your "
            "free key from https://openrouter.ai/keys, then `source .env`."
        )

    candidates = [models] if isinstance(models, str) else list(models)
    last_err: Exception | None = None

    for model in candidates:
        for attempt in range(retries_per_model):
            try:
                return _post(model, messages, temperature, max_tokens)
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf-8", "ignore")[:200]
                last_err = OpenRouterError(f"{model} -> HTTP {e.code}: {detail}")
                # 429 = rate limited, 5xx = transient. Back off then retry/fallback.
                if e.code in (429, 500, 502, 503, 504):
                    time.sleep(2 * (attempt + 1))
                    continue
                break  # 4xx (bad request/auth) won't fix on retry — try next model
            except (urllib.error.URLError, OpenRouterError, KeyError) as e:
                last_err = e
                time.sleep(1.5 * (attempt + 1))
        print(f"   ↳ model unavailable, falling back: {model}")

    raise OpenRouterError(f"All models failed. Last error: {last_err}")


def extract_json(text: str):
    """Pull the first JSON object/array out of an LLM response.

    Free models often wrap JSON in prose or ```json fences. This is tolerant.
    """
    text = text.strip()
    # Reasoning models emit a <think>...</think> block before the answer — drop it.
    if "</think>" in text:
        text = text.split("</think>", 1)[1].strip()
    if text.startswith("```"):
        # strip ```json ... ``` fences
        text = text.split("```", 2)[1]
        if text.lstrip().lower().startswith("json"):
            text = text.lstrip()[4:]
        text = text.rsplit("```", 1)[0]

    # Try a straight parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Otherwise, find the outermost {...} or [...] span.
    # Objects first: every agent prompt asks for a JSON object, and an object
    # may legitimately contain arrays we don't want to grab by mistake.
    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        start = text.find(open_ch)
        end = text.rfind(close_ch)
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                continue
    raise OpenRouterError(f"Could not parse JSON from model output:\n{text[:500]}")
