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

    # Otherwise, work out the outermost container from the FIRST bracket and
    # only try to grab that one. (If an object is truncated and has no closing
    # brace, we must NOT fall back to grabbing a complete *inner* array.)
    obj_at = text.find("{")
    arr_at = text.find("[")
    if obj_at == -1 and arr_at == -1:
        raise OpenRouterError(f"No JSON found in model output:\n{text[:500]}")
    if arr_at != -1 and (obj_at == -1 or arr_at < obj_at):
        open_ch, close_ch = "[", "]"
    else:
        open_ch, close_ch = "{", "}"

    start = text.find(open_ch)
    end = text.rfind(close_ch)
    if end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            pass

    # Last resort: the response was cut off (hit max_tokens). Salvage it by
    # closing any strings/brackets still open from where it stopped.
    salvaged = _repair_truncated_json(text)
    if salvaged is not None:
        return salvaged

    raise OpenRouterError(f"Could not parse JSON from model output:\n{text[:500]}")


def _repair_truncated_json(text: str):
    """Best-effort recovery of a JSON object/array truncated mid-output.

    Walks the text tracking string state and the bracket stack, drops any
    trailing partial token, then appends the closing brackets needed to make
    it parseable. Returns the parsed value, or None if it still can't parse.
    """
    start = text.find("{")
    arr = text.find("[")
    if arr != -1 and (start == -1 or arr < start):
        start = arr
    if start == -1:
        return None

    stack: list[str] = []
    in_str = False
    escape = False
    last_safe = start  # index just past the last balanced, complete element

    for i in range(start, len(text)):
        ch = text[i]
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]":
            if stack:
                stack.pop()
            if not stack:
                last_safe = i + 1
        elif ch == "," and len(stack) == 1:
            last_safe = i  # a complete top-level element ended here

    candidate = text[start:last_safe].rstrip().rstrip(",")
    # Re-derive what's still open for the trimmed candidate.
    depth_close: list[str] = []
    in_str = False
    escape = False
    for ch in candidate:
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in "{[":
            depth_close.append("}" if ch == "{" else "]")
        elif ch in "}]" and depth_close:
            depth_close.pop()

    repaired = candidate + "".join(reversed(depth_close))
    try:
        return json.loads(repaired)
    except json.JSONDecodeError:
        return None
