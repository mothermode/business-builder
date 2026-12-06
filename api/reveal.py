"""The free reveal: eight answers in, three researched business directions out.

The prompt lives on the server, so this endpoint can only ever run the reveal.
Safety switches: pipeline/config.json "reveal_enabled" must be true, answers are
length-capped, and any comparable whose URL the web search did not actually cite
is removed before the result reaches the visitor.
"""
import json
import re
import sys
import time
import urllib.error
from http.server import BaseHTTPRequestHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from api.generate import call_openai, extract, CONFIG, ON_PREVIEW  # noqa: E402
from lib.stripe_util import rpc  # noqa: E402
import hashlib  # noqa: E402
import os  # noqa: E402

# Cost cap: every reveal is a paid AI call with web search, so the gate (supabase/011_reveal_gate.sql) is asked first.
# Visitors are a salted hash of their IP, never the IP itself.
GATE_MSG = {
    "done": "You've already had your free reveal, and your copy is in your inbox (check spam too). Reply to that email if you'd like it redone.",
    "visitor": "You've done a few reveals already. Try again in an hour.",
    "busy": "Lots of people are doing their reveal right now. Try again in an hour.",
    "invalid": "Your reveal couldn't start. Refresh the page and try again.",
}


def gate(ip, email=""):
    salt = os.environ.get("REVEAL_SALT", "launchwell-reveal")
    visitor = hashlib.sha256((salt + "|" + (ip or "unknown")).encode()).hexdigest()[:40]
    try:
        out = rpc("bb_reveal_gate", {"p_visitor": visitor, "p_email": str(email or "")[:200]}) or {}
    except Exception:
        return ""  # if the gate itself is down, let the reveal run (OpenAI's own spending limit is the backstop)
    return "" if out.get("ok") else GATE_MSG.get(out.get("reason"), GATE_MSG["busy"])

PROMPT = (ROOT / "pipeline" / "reveal_prompt.txt").read_text()

FIELDS = {
    "experience": ("What they do now and have done before", 800),
    "asked_for": ("What people regularly ask them for help with", 800),
    "love": ("Topics they could talk about for hours", 800),
    "who": ("Who they would love to help", 600),
    "time": ("Time each week", 60),
    "tech": ("Tech comfort", 80),
    "camera": ("Camera preference", 60),
    "avoid": ("Anything they want to avoid", 600),
}
REQUIRED = ["experience", "asked_for", "love", "who", "time", "tech", "camera"]


def norm(u):
    return (u or "").split("#")[0].split("?")[0].rstrip("/").lower().replace("://www.", "://")


def parse_json(text):
    t = (text or "").strip()
    a, b = t.find("{"), t.rfind("}")
    return json.loads(t[a:b + 1])


CITE = re.compile(r"\s*\(\[[^\]]*\]\(https?://[^)]+\)\)")
MDLINK = re.compile(r"\[([^\]]+)\]\(https?://[^)]+\)")
BARE = re.compile(r"\(?https?://\S+\)?")


def strip_links(text):
    """Links belong only in comparable URLs: drop citation links, keep a link's words."""
    if not isinstance(text, str):
        return text
    out = BARE.sub("", MDLINK.sub(r"\1", CITE.sub("", text)))
    return re.sub(r"\s{2,}", " ", out).replace(" .", ".").strip()


def directions(result):
    d = result.get("directions")
    if isinstance(d, list) and d:
        return [x for x in d if isinstance(x, dict)][:3]
    return [result]  # older single-direction shape


def clean(result, sources):
    """Keep only comparables whose URL was cited by the search. Returns removed names."""
    cited = {norm(s.get("url")) for s in sources if s.get("url")}
    removed = []
    for d in directions(result):
        kept = []
        for c in (d.get("market") or {}).get("comparables") or []:
            (kept if norm(c.get("url")) in cited else removed).append(c)
        d.setdefault("market", {})["comparables"] = kept
    return [c.get("name") for c in removed]


def scrub(obj):
    """Remove stray links from every text field except comparable URLs."""
    if isinstance(obj, dict):
        return {k: (v if k == "url" else scrub(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub(v) for v in obj]
    return strip_links(obj)


def num(v, lo, hi):
    try:
        return max(lo, min(hi, round(float(str(v).replace("A$", "").replace("$", "").replace(",", "")))))
    except (TypeError, ValueError):
        return None


def tidy_one(result):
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


def tidy_numbers(result):
    """Clamp chart numbers so a bad model value can never break the visuals."""
    for d in directions(result):
        tidy_one(d)


def answers_text(body):
    lines = []
    for key, (label, cap) in FIELDS.items():
        val = str(body.get(key, "")).strip()[:cap]
        lines.append(f"{label}: {val or '(not answered)'}")
    return "\n".join(lines)


def run(body, ip=""):
    if not (CONFIG.get("reveal_enabled") or ON_PREVIEW):
        return 403, {"error": "The reveal is switched off."}
    missing = [k for k in REQUIRED if not str(body.get(k, "")).strip()]
    if missing:
        return 400, {"error": "Missing answers.", "missing": missing}
    blocked = gate(ip, body.get("email"))
    if blocked:
        return 429, {"error": blocked}
    model = CONFIG.get("reveal_model", "gpt-6.1-terra")
    if model not in CONFIG["allowed_models"]:
        return 500, {"error": "Reveal model not allowed."}

    payload = {
        "model": model,
        "instructions": PROMPT,
        "input": "THEIR ANSWERS\n" + answers_text(body),
        "max_output_tokens": 16000,
        "store": False,
        "reasoning": {"effort": "low"},
        "tools": [{"type": "web_search"}],
        # Return the pages each search actually consulted, so comparables can be checked against them
        # (a JSON-only answer rarely carries inline url_citation annotations).
        "include": ["web_search_call.action.sources"],
    }
    t0 = time.time()
    try:
        resp = call_openai(payload)
    except urllib.error.HTTPError as e:
        return 502, {"error": f"OpenAI HTTP {e.code}"}
    except Exception as e:
        return 502, {"error": f"{type(e).__name__}"}

    text, sources, searches = extract(resp)
    for item in resp.get("output", []) or []:
        if item.get("type") == "web_search_call":
            for src in ((item.get("action") or {}).get("sources") or []):
                if isinstance(src, dict) and src.get("url"):
                    sources.append({"title": src.get("title"), "url": src["url"]})
    try:
        result = parse_json(text)
    except Exception:
        return 502, {"error": "The reveal could not be read. Please try again."}
    removed = clean(result, sources)
    result = scrub(result)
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
                ip = (self.headers.get("x-real-ip") or (self.headers.get("x-forwarded-for") or "").split(",")[0]).strip()
                code, out = run(json.loads(self.rfile.read(length)), ip)
        except Exception as e:
            code, out = 500, {"error": f"{type(e).__name__}"}
        data = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)
