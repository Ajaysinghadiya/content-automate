"""Web UI for the AI Influencer pipeline.

A single-page app with one Start button. Hitting Start runs the full
Researcher → Analyst → Content Creator pipeline and streams live progress
back to the browser over Server-Sent Events (SSE), then renders the finished
Reel package.

Run it:
    export OPENROUTER_API_KEY=sk-or-...        # optional — can also paste in the UI
    python -m ai_influencer.web.app

Then open http://127.0.0.1:5000
"""

from __future__ import annotations

import json
import sys
import traceback

from flask import Flask, Response, render_template, request

from ai_influencer import config, main
from ai_influencer.agents import analyst, content_creator, researcher

# Windows consoles default to cp1252 and choke on the emoji the agents print.
# Force UTF-8 so background prints never crash the request thread.
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:  # noqa: BLE001 - best effort; not all streams support it
    pass

app = Flask(__name__)


def _sse(event: str, payload: dict) -> str:
    """Format a single Server-Sent Event frame."""
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


@app.route("/")
def index():
    # Surface whether a key is already present in the environment so the UI
    # can hide the input when it isn't needed.
    return render_template("index.html", has_env_key=bool(config.OPENROUTER_API_KEY))


@app.route("/run")
def run_stream():
    """Run the pipeline, streaming progress as SSE events."""
    # EventSource only issues GET requests, so the key rides in the query string.
    key = (request.args.get("api_key") or "").strip()
    if key:
        config.OPENROUTER_API_KEY = key

    def generate():
        try:
            if not config.OPENROUTER_API_KEY:
                yield _sse("error", {"message": "No OpenRouter API key. Paste one and try again."})
                return

            yield _sse("stage", {"step": "research", "status": "running",
                                  "message": "Scraping AI news feeds…"})
            research = researcher.run()
            stories = research["stories"]
            yield _sse("stage", {"step": "research", "status": "done",
                                  "message": f"Surfaced {len(stories)} top stories "
                                             f"from {research.get('raw_count', 0)} items"})

            yield _sse("stage", {"step": "analyst", "status": "running",
                                  "message": "Finding the sharpest angle…"})
            analysis = analyst.run(stories)
            lead = analysis.get("lead_story", {}).get("headline", "?")
            yield _sse("stage", {"step": "analyst", "status": "done",
                                  "message": f"Lead story: {lead}"})

            yield _sse("stage", {"step": "creator", "status": "running",
                                  "message": "Writing hooks + full script…"})
            package = content_creator.run(analysis)
            yield _sse("stage", {"step": "creator", "status": "done",
                                  "message": f"Wrote {len(package.get('hooks', []))} hooks + script"})

            md_path, json_path = main.save_outputs(stories, analysis, package)

            yield _sse("result", {
                "stories": stories,
                "analysis": analysis,
                "package": package,
                "md_path": md_path,
                "json_path": json_path,
            })
        except Exception as e:  # noqa: BLE001 - report any failure to the UI
            traceback.print_exc()
            yield _sse("error", {"message": str(e)})

    headers = {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",
    }
    return Response(generate(), headers=headers)


def main_cli():
    print("=" * 60)
    print("  🤖 AI INFLUENCER  ·  web UI  ·  http://127.0.0.1:5000")
    print("=" * 60)
    app.run(host="127.0.0.1", port=5000, threaded=True, debug=False)


if __name__ == "__main__":
    main_cli()
