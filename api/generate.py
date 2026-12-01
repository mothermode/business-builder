"""One generation stage: instructions + input in, model output + measured usage out.

Safety switches (all server-side):
- pipeline/config.json "enabled" must be true. It is switched on only for test runs.
- Only allow-listed models.
- Hard ceilings on output tokens and input size per call.
- No retries here. The caller decides, and the caller enforces the run budget.
The OpenAI project's own US$10 hard limit is the final backstop.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "pipeline" / "config.json").read_text())
# Previews (behind Vercel login) can run with "preview_enabled"; production follows the main switches.
ON_PREVIEW = os.environ.get("VERCEL_ENV") == "preview" and bool(CONFIG.get("preview_enabled"))

MAX_OUTPUT_TOKENS = 32000
MAX_INPUT_CHARS = 400_000


def call_openai(payload):
    key = os.environ["OPENAI_API_KEY"]
    req = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=280) as r:
        return json.loads(r.read())


def extract(resp):
    text, sources = [], []
    for item in resp.get("output", []):
        if item.get("type") == "message":
            for c in item.get("content", []):
                if c.get("type") == "output_text":
                    text.append(c.get("text", ""))
                    for a in c.get("annotations", []) or []:
                        if a.get("type") == "url_citation":
                            sources.append({"title": a.get("title"), "url": a.get("url")})
    searches = sum(1 for item in resp.get("output", []) if item.get("type") == "web_search_call")
    return "".join(text), sources, searches


def run(body):
    if not (CONFIG.get("enabled") or ON_PREVIEW):
        return 403, {"error": "Generation is switched off."}
    model = body.get("model")
    if model not in CONFIG["allowed_models"]:
        return 400, {"error": f"Model not allowed: {model}"}
    instructions = body.get("instructions", "")
    user_input = body.get("input", "")
    if len(instructions) + len(user_input) > MAX_INPUT_CHARS:
        return 400, {"error": "Input too large."}
    max_out = min(int(body.get("max_output_tokens", 8000)), MAX_OUTPUT_TOKENS)

    payload = {
        "model": model,
        "instructions": instructions,
        "input": user_input,
        "max_output_tokens": max_out,
        "store": False,
    }
    if body.get("reasoning"):
        payload["reasoning"] = {"effort": body["reasoning"]}
    if body.get("web_search"):
        payload["tools"] = [{"type": "web_search"}]
    if body.get("json") and not body.get("web_search"):
        payload["text"] = {"format": {"type": "json_object"}}
        payload["input"] = "Respond with a single JSON object.\n\n" + user_input  # API requires the word JSON in the input

    t0 = time.time()
    try:
        resp = call_openai(payload)
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:600]
        return 502, {"error": f"OpenAI HTTP {e.code}", "detail": detail, "ms": int((time.time() - t0) * 1000)}
    except Exception as e:
        return 502, {"error": f"{type(e).__name__}: {e}", "ms": int((time.time() - t0) * 1000)}

    text, sources, searches = extract(resp)
    usage = resp.get("usage", {}) or {}
    return 200, {
        "stage": body.get("stage"),
        "model": resp.get("model", model),
        "status": resp.get("status"),
        "incomplete": resp.get("incomplete_details"),
        "text": text,
        "sources": sources,
        "web_searches": searches,
        "usage": {
            "input_tokens": usage.get("input_tokens", 0),
            "cached_tokens": (usage.get("input_tokens_details") or {}).get("cached_tokens", 0),
            "output_tokens": usage.get("output_tokens", 0),
            "reasoning_tokens": (usage.get("output_tokens_details") or {}).get("reasoning_tokens", 0),
        },
        "ms": int((time.time() - t0) * 1000),
    }


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            code, out = run(body)
        except Exception as e:
            code, out = 500, {"error": f"{type(e).__name__}: {e}"}
        data = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)
