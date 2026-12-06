"""The build studio. After paying, the buyer chooses their business name, look, product, template and topics.

GET  ?session_id=...                  her studio context (direction, saved choices, suggestions)
POST {action:"suggest", session_id}   researched suggestions for every step (cached on the order)
POST {action:"preview", ...}          a sample of her product in the chosen look and template
POST {action:"save", session_id, studio, done}   saves her choices; done=true starts the build

The checkout session id is the studio's key: only the buyer has it, and it is checked with Stripe.
"""
import json
import re
import sys
import urllib.error
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from api.generate import call_openai, extract, CONFIG, ON_PREVIEW  # noqa: E402
from api.order import run as record_order  # noqa: E402
from engine.interactive import build_interactive, LOOKS, LOOK_BY_ID, TEMPLATE_IDS  # noqa: E402
from lib.stripe_util import rpc  # noqa: E402

PROMPT = (ROOT / "pipeline" / "studio_prompt.txt").read_text()
SESSION = re.compile(r"^cs_(test|live)_[A-Za-z0-9]{10,200}$")
FORMATS = {"planner", "tracker", "checklist tool", "quiz", "calculator", "guided workbook", "template pack", "reference guide"}
TYPES = {"lesson", "checklist", "quiz", "planner", "tracker", "calculator", "reference"}


def txt(v, n):
    return re.sub(r"\s+", " ", str(v or "")).strip()[:n]


def context(sid):
    ctx = rpc("bb_studio_context", {"p_session_id": sid})
    if ctx is None:
        code, out = record_order(sid)  # first visit straight from Stripe: record the order now
        if code != 200 or not out.get("paid"):
            return None
        ctx = rpc("bb_studio_context", {"p_session_id": sid})
    return ctx


def directions(ctx):
    r = ctx.get("reveal") or {}
    d = r.get("directions") if isinstance(r.get("directions"), list) else [r] if r else []
    return [x for x in d if isinstance(x, dict)][:3]


def public_ctx(ctx):
    ds = directions(ctx)
    slim = []
    for d in ds:
        b = d.get("business") if isinstance(d.get("business"), dict) else {}
        fp = d.get("first_product") if isinstance(d.get("first_product"), dict) else {}
        slim.append({"business": b.get("name_idea", ""), "one_line": b.get("one_line", ""), "niche": b.get("niche", ""),
                     "angle": d.get("angle", ""), "product": fp.get("title", ""), "product_does": fp.get("what_it_does", ""),
                     "price": (d.get("price") or {}).get("aud")})
    return {"first_name": ctx.get("first_name") or "", "direction": ctx.get("direction") or 0, "directions": slim,
            "suggestions": ctx.get("suggestions"), "studio": ctx.get("studio"), "studio_done": ctx.get("studio_done"),
            "looks": LOOKS["looks"], "templates": LOOKS["templates"]}


def clean_suggestions(s):
    names = [{"name": txt(n.get("name"), 40), "line": txt(n.get("line"), 90), "why": txt(n.get("why"), 200)}
             for n in (s.get("names") or []) if isinstance(n, dict) and n.get("name")][:4]
    products = []
    for p in (s.get("products") or [])[:4]:
        if not isinstance(p, dict) or not p.get("title"):
            continue
        outline = [{"title": txt(o.get("title"), 70), "type": o.get("type") if o.get("type") in TYPES else "lesson",
                    "about": txt(o.get("about"), 160)} for o in (p.get("outline") or []) if isinstance(o, dict) and o.get("title")][:10]
        products.append({"title": txt(p.get("title"), 70), "format": p.get("format") if p.get("format") in FORMATS else "guided workbook",
                         "helps": txt(p.get("helps"), 200), "best_for": txt(p.get("best_for"), 160), "outline": outline})
    looks = []
    for l in s.get("looks") or []:
        lid = l.get("id") if isinstance(l, dict) else l
        if lid in LOOK_BY_ID and lid not in [x["id"] for x in looks]:
            looks.append({"id": lid, "why": txt(l.get("why") if isinstance(l, dict) else "", 160)})
    for l in LOOKS["looks"]:  # always offer four
        if len(looks) >= 4:
            break
        if l["id"] not in [x["id"] for x in looks]:
            looks.append({"id": l["id"], "why": l["mood"]})
    tpl = s.get("template") if s.get("template") in TEMPLATE_IDS else "classic"
    if len(names) < 2 or len(products) < 2:
        raise ValueError("suggestions incomplete")
    return {"names": names, "products": products, "looks": looks[:4], "template": tpl, "template_why": txt(s.get("template_why"), 160)}


def suggest(sid, body):
    if not (CONFIG.get("studio_enabled") or ON_PREVIEW):
        return 403, {"error": "The studio is not open yet."}
    ctx = context(sid)
    if not ctx:
        return 404, {"error": "Order not found."}
    if ctx.get("studio_done"):
        return 409, {"error": "Your build has already started."}
    di = body.get("direction")
    di = di if di in (0, 1, 2) else (ctx.get("direction") or 0)
    cached = ctx.get("suggestions") or {}
    if cached.get("direction") == di and cached.get("names"):
        return 200, cached
    ds = directions(ctx)
    chosen = ds[di] if di < len(ds) else (ds[0] if ds else {})
    payload = {"model": CONFIG.get("reveal_model", "gpt-6.1-terra"), "instructions": PROMPT,
               "input": "Respond with a single JSON object.\n\nHer reveal answers:\n" + json.dumps(ctx.get("answers") or {}, ensure_ascii=False)
               + "\n\nThe direction they chose:\n" + json.dumps(chosen, ensure_ascii=False)[:12000],
               "max_output_tokens": 9000, "store": False, "text": {"format": {"type": "json_object"}}, "reasoning": {"effort": "low"}}
    try:
        text, _, _ = extract(call_openai(payload))
    except urllib.error.HTTPError as e:
        return 502, {"error": "Suggestions couldn't be made just now. Try again in a minute.", "detail": e.read().decode(errors="replace")[:300]}
    t = text.strip()
    out = clean_suggestions(json.loads(t[t.find("{"): t.rfind("}") + 1]))
    out["direction"] = di
    rpc("bb_save_suggestions", {"p_session_id": sid, "p_suggestions": out})
    return 200, out


def preview(body):
    look = body.get("look") if body.get("look") in LOOK_BY_ID else "sage-clay"
    tpl = body.get("template") if body.get("template") in TEMPLATE_IDS else "classic"
    topics = [t for t in (body.get("topics") or []) if isinstance(t, dict) and t.get("title")][:10] or [
        {"title": "Start here", "type": "lesson", "about": "What this gives you and how to use it."},
        {"title": "Your weekly plan", "type": "planner", "about": "Plan the week in five minutes."},
        {"title": "Quick check", "type": "checklist", "about": "Tick off what is done."}]
    screens = []
    for t in topics:
        typ = t.get("type") if t.get("type") in TYPES else "lesson"
        s = {"type": "lesson" if typ in ("planner", "tracker", "calculator", "quiz") else typ, "title": txt(t.get("title"), 70),
             "summary": txt(t.get("about"), 140), "intro": txt(t.get("about"), 160), "body": "Your full section is written in your build."}
        if s["type"] == "checklist":
            s["groups"] = [{"items": ["First step", "Second step", "Third step"]}]
        if s["type"] == "reference":
            s["items"] = [{"term": "Example", "detail": "Written in your build."}]
        screens.append(s)
    doc = {"title": txt(body.get("title"), 70) or "Your product", "subtitle": txt(body.get("subtitle"), 120),
           "welcome": txt(body.get("welcome"), 300) or "This is a preview of your look and layout. Your real content is written in your build.",
           "look": look, "template": tpl, "screens": screens}
    files = build_interactive(doc)
    return 200, {"html": files["index.html"].decode()}


def save(sid, body):
    st = body.get("studio") if isinstance(body.get("studio"), dict) else {}
    done = body.get("done") is True
    clean = {
        "direction": st.get("direction") if st.get("direction") in (0, 1, 2) else 0,
        "name": txt(st.get("name"), 40), "tagline": txt(st.get("tagline"), 90),
        "look": st.get("look") if st.get("look") in LOOK_BY_ID else None,
        "template": st.get("template") if st.get("template") in TEMPLATE_IDS else None,
        "product": {"title": txt((st.get("product") or {}).get("title"), 70), "format": txt((st.get("product") or {}).get("format"), 30),
                    "helps": txt((st.get("product") or {}).get("helps"), 300), "own": bool((st.get("product") or {}).get("own"))},
        "topics": [{"title": txt(t.get("title"), 70), "type": t.get("type") if t.get("type") in TYPES else "lesson", "about": txt(t.get("about"), 200)}
                   for t in (st.get("topics") or []) if isinstance(t, dict) and txt(t.get("title"), 70)][:12],
        "notes": txt(st.get("notes"), 800),
    }
    if done:
        missing = [k for k in ("name", "look", "template") if not clean[k]]
        if not clean["product"]["title"]:
            missing.append("product")
        if len(clean["topics"]) < 4:
            missing.append("at least four sections")
        if missing:
            return 400, {"error": "Still to choose: " + ", ".join(missing) + "."}
    ok = rpc("bb_save_studio", {"p_session_id": sid, "p_studio": clean, "p_done": done})
    if not ok:
        return 409, {"error": "Your build has already started, so your choices are locked in."}
    return 200, {"saved": True, "done": done}


class handler(BaseHTTPRequestHandler):
    def reply(self, code, out):
        data = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        try:
            sid = (parse_qs(urlparse(self.path).query).get("session_id") or [""])[0]
            if not SESSION.match(sid):
                return self.reply(400, {"error": "Missing order reference."})
            ctx = context(sid)
            self.reply(200, public_ctx(ctx)) if ctx else self.reply(404, {"error": "Order not found."})
        except Exception as e:
            self.reply(500, {"error": type(e).__name__})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 40000:
                return self.reply(413, {"error": "Too large."})
            body = json.loads(self.rfile.read(length) or b"{}")
            action = body.get("action")
            if action == "preview":
                return self.reply(*preview(body))
            sid = str(body.get("session_id") or "")
            if not SESSION.match(sid):
                return self.reply(400, {"error": "Missing order reference."})
            if action == "suggest":
                return self.reply(*suggest(sid, body))
            if action == "save":
                return self.reply(*save(sid, body))
            self.reply(400, {"error": "Unknown action."})
        except urllib.error.HTTPError as e:
            self.reply(502, {"error": "A service didn't respond. Try again in a minute.", "detail": e.read().decode(errors="replace")[:300]})
        except Exception as e:
            self.reply(500, {"error": f"{type(e).__name__}: {str(e)[:200]}"})
