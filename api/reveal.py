"""The free reveal: eight answers in, one researched business match out.

The prompt lives on the server, so this endpoint can only ever run the reveal.
Safety switches: pipeline/config.json "reveal_enabled" must be true, answers are
length-capped, and any comparable whose URL the web search did not actually cite
is removed before the result reaches the visitor.
"""
import json
import sys
import time
import urllib.error
from http.server import BaseHTTPRequestHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from api.generate import call_openai, extract, CONFIG, ON_PREVIEW  # noqa: E402

PROMPT = (ROOT / "pipeline" / "reveal_prompt.txt").read_text()

FIELDS = {
    "experience": ("What she does now and has done before", 800),
    "asked_for": ("What people regularly ask her for help with", 800),
    "love": ("Topics she could talk about for hours", 800),
    "who": ("Who she would love to help", 600),
    "time": ("Time each week", 60),
    "tech": ("Tech comfort", 80),
    "camera": ("Camera preference", 60),
    "avoid": ("Anything she wants to avoid", 600),
}
REQUIRED = ["experience", "asked_for", "love", "who", "time", "tech", "camera"]


def norm(u):
    return (u or "").split("#")[0].split("?")[0].rstrip("/").lower().replace("://www.", "://")


def parse_json(text):
    t = (text or "").strip()
    a, b = t.find("{"), t.rfind("}")
    return json.loads(t[a:b + 1])


def clean(result, sources):
    """Keep only comparables whose URL was cited by the search. Returns removed names."""
    cited = {norm(s.get("url")) for s in sources if s.get("url")}
    comps = (result.get("market") or {}).get("comparables") or []
    kept, removed = [], []
    for c in comps:
        (kept if norm(c.get("url")) in cited else removed).append(c)
    result.setdefault("market", {})["comparables"] = kept
    return [c.get("name") for c in removed]


def num(v, lo, hi):
    try:
        return max(lo, min(hi, round(float(str(v).replace("A$", "").replace("$", "").replace(",", "")))))
    except (TypeError, ValueError):
        return None


def tidy_numbers(result):
    """Clamp chart numbers so a bad model value can never break the visuals."""
    fit = result.get("fit") if isinstance(result.get("fit"), dict) else {}
    areas = []
    for a in (fit.get("areas") or [])[:4]:
        if isinstance(a, dict) and num(a.get("score"), 0, 100) is not None:
            areas.append({"label": str(a.get("label", ""))[:40], "score": num(a.get("score"), 0, 100), "note": str(a.get("note", ""))[:240]})
    overall = num(fit.get("overall"), 0, 100)
    if overall is None and areas:
        overall = round(sum(a["score"] for a in areas) / len(areas))
    result["fit"] = {"overall": overall or 0, "areas": areas}
    for c in (result.get("market") or {}).get("comparables") or []:
        c["price_aud"] = num(c.get("price_aud"), 0, 5000) or 0
    price = result.get("price") if isinstance(result.get("price"), dict) else {}
    price["aud"] = num(price.get("aud"), 1, 5000) or 0
    result["price"] = price


def answers_text(body):
    lines = []
    for key, (label, cap) in FIELDS.items():
        val = str(body.get(key, "")).strip()[:cap]
        lines.append(f"{label}: {val or '(not answered)'}")
    return "\n".join(lines)


def run(body):
    if not (CONFIG.get("reveal_enabled") or ON_PREVIEW):
        return 403, {"error": "The reveal is switched off."}
    missing = [k for k in REQUIRED if not str(body.get(k, "")).strip()]
    if missing:
        return 400, {"error": "Missing answers.", "missing": missing}
    model = CONFIG.get("reveal_model", "gpt-6.1-terra")
    if model not in CONFIG["allowed_models"]:
        return 500, {"error": "Reveal model not allowed."}

    payload = {
        "model": model,
        "instructions": PROMPT,
        "input": "HER ANSWERS\n" + answers_text(body),
        "max_output_tokens": 8000,
        "store": False,
        "reasoning": {"effort": "low"},
        "tools": [{"type": "web_search"}],
    }
    t0 = time.time()
    try:
        resp = call_openai(payload)
    except urllib.error.HTTPError as e:
        return 502, {"error": f"OpenAI HTTP {e.code}"}
    except Exception as e:
        return 502, {"error": f"{type(e).__name__}"}

    text, sources, searches = extract(resp)
    try:
        result = parse_json(text)
    except Exception:
        return 502, {"error": "The reveal could not be read. Please try again."}
    removed = clean(result, sources)
    tidy_numbers(result)
    usage = resp.get("usage", {}) or {}
    return 200, {
        "reveal": result,
        "meta": {
            "model": resp.get("model", model),
            "web_searches": searches,
            "removed_uncited": removed,
            "input_tokens": usage.get("input_tokens", 0),
            "output_tokens": usage.get("output_tokens", 0),
            "ms": int((time.time() - t0) * 1000),
        },
    }


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 20_000:
                code, out = 413, {"error": "Too large."}
            else:
                code, out = run(json.loads(self.rfile.read(length)))
        except Exception as e:
            code, out = 500, {"error": f"{type(e).__name__}"}
        data = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)
