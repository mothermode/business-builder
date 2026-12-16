"""Check a Launchwell build JSON before it is saved to orders.build.

Usage: python3 scripts/validate_build.py build.json
       python3 scripts/validate_build.py --drop drop.json parent_build.json [earlier_drops.json]
       python3 scripts/validate_build.py --extra extra.json parent_build.json
Exits 0 and prints OK when the build is ready to deliver, otherwise prints every problem and exits 1.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine.interactive import build_interactive, WARNINGS, LOOK_BY_ID, TEMPLATE_IDS  # noqa: E402

BANNED = [
    (r"[–—]", "en or em dash"),
    (r"\b(guaranteed income|passive income|six[- ]figure|get rich|financial freedom|quit your job)\b", "income claim"),
    (r"\b(game[- ]?changer|unlock|elevate|seamless|seamlessly|empower|dive in|delve|journey|navigate|landscape|leverage|robust|comprehensive|tailored|effortless|streamline|embark|crucial|transformative|level up|supercharge|holistic)\b", "sounds like AI"),
    (r"\b(peace of mind|take the guesswork out|say goodbye to|whether you're|in today's|look no further|made easy|the result\?|imagine a|it's not just|not just a|designed to help|all in one place|at your fingertips|without the overwhelm|step-by-step guide)\b", "sounds like AI"),
    (r"\bit'?s not (about )?\w+[^.]{0,40}, it'?s\b", "the 'it's not X, it's Y' line"),
    (r"^(here's|here is) (the|what|how|why)\b", "opens with 'Here's'"),
    (r"\b(color|organize|organization|favor|behavior|center|realize)\b", "US spelling"),
    (r"lorem ipsum|TODO|TBC|\[insert", "placeholder"),
    (r"\b(all sales (are )?final|non-refundable|no refunds)\b", "refund wording breaks Australian Consumer Law: say 'no change-of-mind refunds' and that ACL rights still apply"),
    (r"\b(we|us|our)\b", "we/us (write as the buyer or to 'you')"),
    (r"\bI (saved|found|bought|paid off|cut|discovered|tracked|typed|asked the|got pre-?approved|hit my)\b|\bI didn'?t know I had\b|\bmy (savings|deposit|first home)\b", "invented founder result: only use experiences she gave in the quiz. Use 'you', a clearly hypothetical example, or her real background"),
    (r"\b(customers? (say|love)|\d+\+? (happy )?(buyers|customers)|testimonial|rated \d)", "invented social proof"),
]
# Max words per field, so nothing turns into a wall of text.
LIMITS = {"tagline": 9, "product.subtitle": 14, "product.welcome": 40, "blueprint.summary": 30, "blueprint.who.line": 30,
          "blueprint.why_you": 28, "brand.bio": 22, "sales.headline": 9, "sales.subheadline": 16, "sales.intro": 70}


def texts(x, path="build"):
    if isinstance(x, str):
        yield path, x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in ("look", "template", "type", "id", "formula", "format", "value", "goal", "tone", "scores"):
                yield from texts(v, f"{path}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from texts(v, f"{path}[{i}]")


def words(t):
    return len(re.findall(r"\S+", str(t or "")))


def get(b, dotted):
    for k in dotted.split("."):
        b = (b or {}).get(k) if isinstance(b, dict) else None
    return b
OBJ = {"Discovery": (10, 14), "Authority": (4, 8), "Bridging": (4, 8), "Conversion": (2, 5), "Community": (2, 5)}


def check_posts(cp, pillars, name, n):
    """Posts for the 30-day plan, a monthly drop (30) or an extra's launch (10)."""
    errs = []
    need = lambda cond, msg: errs.append(msg) if not cond else None
    need(sorted(int(x.get("day", 0)) for x in cp if str(x.get("day", "")).isdigit()) == list(range(1, n + 1)), f"{name} needs days 1 to {n}, one each")
    for i, x in enumerate(cp):
        os_ = x.get("on_screen") or []
        need(2 <= len(os_) <= 8 and all(words(l) <= 14 for l in os_), f"{name}[{i}].on_screen needs 2 to 8 lines of 14 words or fewer")
        need(os_ and os_[0].strip().lower() == str(x.get("hook", "")).strip().lower(), f"{name}[{i}].on_screen must open with the hook")
        tags = x.get("hashtags") or []
        need(len(tags) == 5 and all(re.fullmatch(r"#[a-z0-9]+", t) for t in tags), f"{name}[{i}].hashtags needs exactly 5 lowercase niche hashtags")
        for k in ("format", "pillar", "hook", "show", "caption"):
            need(x.get(k), f"{name}[{i}].{k} missing")
        need(x.get("format") in ("Reel", "Carousel", "Story", "Pin"), f"{name}[{i}].format must be Reel, Carousel, Story or Pin")
        need(x.get("pillar") in pillars, f"{name}[{i}].pillar must be one of the blueprint pillar titles")
        need(words(x.get("hook")) <= 14, f"{name}[{i}].hook is over 14 words")
        need(words(x.get("show")) <= 28, f"{name}[{i}].show is over 28 words")
        need(words(x.get("caption")) <= 120, f"{name}[{i}].caption is over 120 words")
        need(x.get("objective") in OBJ, f"{name}[{i}].objective must be one of {', '.join(OBJ)}")
        need(x.get("why") and x.get("measure") and isinstance(x.get("minutes"), int), f"{name}[{i}] needs why, measure and minutes")
        if x.get("format") == "Reel":
            need(len(x.get("timings") or []) == len(x.get("on_screen") or []), f"{name}[{i}] reel needs a timing for every on_screen line")
    if n == 30:
        for o, (lo, hi) in OBJ.items():
            k = sum(1 for x in cp if x.get("objective") == o)
            need(lo <= k <= hi, f"{name} has {k} {o} posts; aim for {lo} to {hi}")
    ends = [str(x.get("caption", "")).strip().split("\n")[-1].strip().lower() for x in cp]
    for e in set(ends):
        need(ends.count(e) <= 3, f"the same closing line is used {ends.count(e)} times in {name}: vary the call to action ({e[:50]!r})")
    return errs


def scan(x, root):
    """Banned phrases and walls of text in any part of a build, drop or extra."""
    errs = []
    for path, t in texts(x, root):
        if words(t) > 60 and not any(k in path for k in (".caption", "emails.", ".description")):
            errs.append(f"wall of text at {path} ({words(t)} words)")
        for rx, why in BANNED:
            if why.startswith("we/us") and any(k in path for k in (".caption", ".say", "content_plan", "posts", "emails.", ".options", ".questions")):
                continue
            m = re.search(rx, t, re.I | re.M)
            if m:
                errs.append(f"{why} at {path}: {m.group(0)!r}")
    return errs


def check_drop(d, parent):
    """A member's monthly drop: opportunity report, product idea and 30 posts."""
    errs = []
    need = lambda cond, msg: errs.append(msg) if not cond else None
    r = d.get("report") or {}
    need(r.get("headline") and words(r.get("headline")) <= 14, "report.headline missing or over 14 words")
    need(r.get("summary") and words(r.get("summary")) <= 60, "report.summary missing or over 60 words")
    need(r.get("checked"), "report.checked (today's date) missing")
    need(2 <= len(r.get("signals") or []) <= 4 and all(str(x.get("url", "")).startswith("https://") and x.get("stat") and x.get("source") for x in r.get("signals") or []),
         "report.signals needs 2 to 4 {stat, signal, source, url} with real https sources")
    need(len(r.get("opportunities") or []) == 3 and all(o.get("title") and o.get("why") and o.get("move") for o in r.get("opportunities") or []), "report.opportunities needs exactly 3 {title, why, move}")
    for i, o in enumerate(r.get("opportunities") or []):
        need(words(o.get("why")) <= 40 and words(o.get("move")) <= 30, f"report.opportunities[{i}] why <=40 words, move <=30")
    need(2 <= len(r.get("dates") or []) <= 6, "report.dates needs 2 to 6 {date, what, idea} for the month ahead")
    i_ = d.get("idea") or {}
    need(all(i_.get(k) for k in ("name", "what", "why_now", "screens")), "idea needs name, what, why_now and screens")
    need(4 <= len(i_.get("screens") or []) <= 8, "idea.screens needs 4 to 8 screen titles")
    need(words(i_.get("what")) <= 40 and words(i_.get("why_now")) <= 35, "idea.what <=40 words, idea.why_now <=35")
    need(isinstance(i_.get("price_aud"), (int, float)), "idea.price_aud must be a number")
    names = {str(x.get("idea", {}).get("name", "")).lower() for x in parent.get("_drops", [])}
    need(str(i_.get("name", "")).lower() not in names, "idea repeats an earlier month's idea")
    pillars = {p.get("title") for p in (parent.get("blueprint") or {}).get("pillars") or [] if isinstance(p, dict)}
    errs += check_posts(d.get("content_plan") or [], pillars, "content_plan", 30)
    old = {str(x.get("hook", "")).strip().lower() for x in parent.get("content_plan") or []}
    for dd in parent.get("_drops", []):
        old |= {str(x.get("hook", "")).strip().lower() for x in dd.get("content_plan") or []}
    rep = [x.get("hook") for x in d.get("content_plan") or [] if str(x.get("hook", "")).strip().lower() in old]
    need(not rep, f"{len(rep)} hooks repeat earlier posts: write new ones ({rep[:2]})")
    st = d.get("content_strategy") or {}
    need(len(st.get("weeks") or []) >= 4 and st.get("mix_note"), "content_strategy needs weeks (4+) and mix_note")
    return errs + scan(d, "drop")


def check_extra(x, parent):
    """An extra product: same brand, its own product, sales copy and 10 launch posts."""
    errs = []
    need = lambda cond, msg: errs.append(msg) if not cond else None
    p = x.get("product") or {}
    need(p.get("title") and len(p.get("screens") or []) >= 4, "product needs a title and at least 4 screens")
    s = x.get("sales") or {}
    need(all(s.get(k) for k in ("headline", "sub", "bullets", "description", "price_aud")), "sales needs headline, sub, bullets, description and price_aud")
    need(words(s.get("headline")) <= 9 and words(s.get("sub")) <= 16 and words(s.get("description")) <= 90, "sales: headline <=9, sub <=16, description <=90 words")
    need(4 <= len(s.get("bullets") or []) <= 6, "sales.bullets needs 4 to 6")
    pillars = {q.get("title") for q in (parent.get("blueprint") or {}).get("pillars") or [] if isinstance(q, dict)}
    errs += check_posts(x.get("posts") or [], pillars, "posts", 10)
    if p.get("screens") and not p.get("bespoke"):
        try:
            files = build_interactive({**p, "look": parent.get("look"), "template": parent.get("template"), "brand": parent.get("name", "")})
            errs += [f"product: {w}" for w in WARNINGS]
            if len(files["index.html"]) > 2_500_000:
                errs.append("product index.html is over 2.5 MB")
        except Exception as e:  # noqa: BLE001
            errs.append(f"product failed to build: {e}")
    return errs + scan(x, "extra")



# ---------- logic checks for interactive screens ----------
import itertools
import math

_FN = {"min": min, "max": max, "round": round, "ceil": math.ceil, "floor": math.floor, "abs": abs}


def _ev(expr, vals):
    py = re.sub(r"[A-Za-z_]\w*", lambda m: m.group(0) if m.group(0) in _FN else f"({float(vals.get(m.group(0), 0))!r})", str(expr))
    try:
        return float(eval(py, {"__builtins__": {}}, _FN))  # noqa: S307 (tokens already limited by check_formula)
    except ZeroDivisionError:
        return math.inf
    except Exception:  # noqa: BLE001
        return math.nan


def check_quiz(sc, where):
    """Simulates every way through the quiz, the same way the product scores it."""
    errs, qs, res = [], sc.get("questions") or [], list((sc.get("results") or {}).keys())
    if not qs or not res:
        return errs
    combos = 1
    for q in qs:
        combos *= max(1, len(q.get("options") or []))
    if combos > 20000:
        return errs
    hit = set()
    for pick in itertools.product(*[range(len(q.get("options") or [])) for q in qs]):
        tally, out = {}, set()
        for q, oi in zip(qs, pick):
            o = (q.get("options") or [])[oi]
            for k, n in (o.get("scores") or {}).items():
                tally[k] = tally.get(k, 0) + n
            out.update(o.get("rule_out") or [])
        ok = [k for k in res if k not in out]
        if not ok:
            labels = " / ".join((q.get("options") or [])[oi].get("label", "") for q, oi in zip(qs, pick))
            errs.append(f"{where}: every result is ruled out for answers {labels!r}; leave at least the first (most cautious) result possible")
            break
        hit.add(sorted(ok, key=lambda k: (-tally.get(k, 0), res.index(k)))[0])
    for k in res:
        if k not in hit:
            errs.append(f"{where}: result {k!r} can never be reached")
    for q in qs:
        for o in q.get("options") or []:
            for k in list((o.get("scores") or {}).keys()) + list(o.get("rule_out") or []):
                if k not in res:
                    errs.append(f"{where}: option {o.get('label')!r} points to unknown result {k!r}")
    return errs


def check_calc(sc, where):
    """Runs every output at the defaults, at zero, at each input's limits and at a very large number."""
    errs, ins, outs = [], sc.get("inputs") or [], sc.get("outputs") or []
    if not ins or not outs:
        return errs
    base = {i["id"]: float(i.get("default") or 0) for i in ins if i.get("id")}

    def lo(i):
        return float(i["min"]) if i.get("min") is not None else (-1e6 if i.get("allow_negative") else 0.0)

    cases = [("the example numbers", base), ("every input at zero", {k: 0.0 for k in base}),
             ("every input at its lowest", {i["id"]: lo(i) for i in ins if i.get("id")})]
    for i in ins:
        if i.get("id"):
            cases.append((f"{i.get('label')!r} at zero or its lowest", {**base, i["id"]: lo(i)}))
            hi = float(i["max"]) * 10 if i.get("max") is not None else 1e9
            cases.append((f"{i.get('label')!r} very large", {**base, i["id"]: hi}))
    seen = set()
    for o in outs:
        for name, vals in cases:
            n = _ev(o.get("formula"), vals)
            fmt = o.get("format")
            bad = None
            if math.isnan(n) or (math.isinf(n) and fmt not in ("weeks", "date_weeks")):
                bad = "gives no answer (divides by zero or breaks)"
            elif fmt in ("currency", "weeks", "date_weeks") and n < -0.005 and not o.get("allow_negative"):
                bad = f"goes negative ({round(n, 2)})"
            if bad and (o.get("label"), bad) not in seen:
                seen.add((o.get("label"), bad))
                errs.append(f"{where}: output {o.get('label')!r} {bad} with {name}. Guard it with max(0, ...) or max(1, ...)")
    return errs

def check(b):
    errs = []
    need = lambda cond, msg: errs.append(msg) if not cond else None
    need(isinstance(b.get("name"), str) and b["name"].strip(), "name missing")
    need(b.get("look") in LOOK_BY_ID, "look must be one of " + ", ".join(LOOK_BY_ID))
    need(b.get("template") in TEMPLATE_IDS, "template must be one of " + ", ".join(TEMPLATE_IDS))
    p = b.get("product") or {}
    need(p.get("title"), "product.title missing")
    if p.get("bespoke"):
        # A bespoke product is its own file (checked with --file). Here `screens` only describes its parts for the build page and website.
        need(4 <= len(p.get("screens") or []) <= 8, "a bespoke product needs 4 to 8 parts listed in product.screens")
        need(all(sc.get("title") and sc.get("summary") for sc in p.get("screens") or []), "each bespoke part needs a title and a summary (what the customer does there)")
    else:
        need(len(p.get("screens") or []) >= 6, "product needs at least 6 screens")
    for i, sc in enumerate(p.get("screens") or []):
        if sc.get("type") == "quiz":
            errs += check_quiz(sc, f"product.screens[{i}]")
        if sc.get("type") == "calculator":
            errs += check_calc(sc, f"product.screens[{i}]")
        if sc.get("type") == "lesson":
            need(sc.get("cards") or sc.get("steps"), f"product.screens[{i}] lesson needs cards or steps, not just a body")
            need(words(sc.get("body")) <= 80, f"product.screens[{i}].body is over 80 words: use cards")
            for j, c in enumerate(sc.get("cards") or []):
                need(words(c.get("body")) <= 35, f"product.screens[{i}].cards[{j}].body is over 35 words")
        for j, it in enumerate(sc.get("items") or []):
            need(words(it.get("detail")) <= 40, f"product.screens[{i}].items[{j}].detail is over 40 words")
    bp = b.get("blueprint") or {}
    need(isinstance(bp, dict), "blueprint must be an object (see BUILD_TASK.md)")
    if isinstance(bp, dict):
        for k in ("summary", "who", "why_you", "problem", "ladder", "pillars", "where", "month_one", "watch"):
            need(bp.get(k), f"blueprint.{k} missing")
        need(len(bp.get("ladder") or []) == 3, "blueprint.ladder needs exactly 3 rungs")
        need(len(bp.get("pillars") or []) == 3, "blueprint.pillars needs exactly 3")
        need(len(bp.get("watch") or []) == 3, "blueprint.watch needs exactly 3")
        need(bp.get("positioning") and bp.get("why_pay"), "blueprint needs positioning and why_pay")
        fg = bp.get("first_goal") or {}
        need(len(fg.get("steps") or []) == 3 and all(str(x.get("sales", "")).isdigit() for x in fg.get("steps") or []), "blueprint.first_goal needs 3 steps, each a number of sales")
    rs = b.get("research") or {}
    need(rs.get("checked") and rs.get("gap") and rs.get("why_it_can_sell") and rs.get("price_reasoning"), "research needs checked, gap, why_it_can_sell and price_reasoning")
    need(len(rs.get("demand") or []) >= 2 and all(str(d.get("url", "")).startswith("https://") for d in rs.get("demand") or []), "research.demand needs 2+ signals, each with a real https source")
    need(len(rs.get("competitors") or []) >= 3 and all(str(c.get("url", "")).startswith("https://") and c.get("price") and c.get("gap") for c in rs.get("competitors") or []), "research.competitors needs 3+ real competitors with price, gap and https link")
    need(len(rs.get("risks") or []) >= 3, "research.risks needs 3+ {risk, plan}")
    br = b.get("brand") or {}
    for k in ("words", "say", "avoid", "bio"):
        need(br.get(k), f"brand.{k} missing")
    pillars = {p.get("title") for p in (b.get("blueprint") or {}).get("pillars") or [] if isinstance(p, dict)}
    errs += check_posts(b.get("content_plan") or [], pillars, "content_plan", 30)
    st = b.get("content_strategy") or {}
    need(len(st.get("weeks") or []) >= 4, "content_strategy.weeks needs a focus for each week")
    need(len(st.get("filming") or []) >= 4 and all(w.get("clips") for w in st.get("filming") or []), "content_strategy.filming needs a batch filming guide for each week")
    em = b.get("emails") or {}
    need(isinstance(em, dict), "emails must be {setup, pre, post}")
    em = em if isinstance(em, dict) else {}
    if isinstance(em, dict):
        need(len(em.get("setup") or []) >= 3, "emails.setup needs 3+ steps")
        need(4 <= len(em.get("pre") or []) <= 6, "emails.pre needs 4 to 6 emails (lead magnet delivery to offer)")
        need(3 <= len(em.get("post") or []) <= 5, "emails.post needs 3 to 5 emails")
        for k in ("pre", "post"):
            for i, e in enumerate(em.get(k) or []):
                need(all(e.get(x) for x in ("when", "trigger", "subject", "preview", "body", "cta")), f"emails.{k}[{i}] needs when, trigger, subject, preview, body and cta")
                need(words(e.get("body")) <= 150, f"emails.{k}[{i}].body is over 150 words")
        need("{free link}" in str((em.get("pre") or [{}])[0].get("body", "")), "emails.pre[0] must deliver the free lead magnet with {free link}")
    lm = b.get("lead_magnet") or {}
    need(lm.get("title") and lm.get("promise") and lm.get("why") and (lm.get("product") or {}).get("screens"), "lead_magnet needs title, promise, why and a product with 1 to 3 screens")
    if (lm.get("product") or {}).get("screens"):
        need(1 <= len(lm["product"]["screens"]) <= 3, "lead_magnet product should be 1 to 3 screens")
        for i, sc in enumerate(lm["product"]["screens"]):
            if sc.get("type") == "quiz":
                errs += check_quiz(sc, f"lead_magnet.product.screens[{i}]")
            if sc.get("type") == "calculator":
                errs += check_calc(sc, f"lead_magnet.product.screens[{i}]")
        try:
            build_interactive({**lm["product"], "look": b.get("look"), "template": b.get("template"), "brand": b.get("name", "")})
        except Exception as e:  # noqa: BLE001
            errs.append(f"lead magnet failed to build: {e}")
    s = b.get("sales") or {}
    for k in ("headline", "subheadline", "intro", "cta", "price_aud"):
        need(s.get(k), f"sales.{k} missing")
    need(len(s.get("bullets") or []) >= 4, "sales.bullets needs at least 4")
    need(len(s.get("who_for") or []) >= 3, "sales.who_for needs at least 3")
    need(len(s.get("faq") or []) >= 3, "sales.faq needs at least 3")
    need((s.get("demo") or {}).get("result") and s.get("after_purchase") and s.get("access") and s.get("listing"), "sales needs demo {title, result, detail}, after_purchase, access and listing")
    need(len(b.get("costs") or []) >= 4 and b.get("costs_checked"), "costs needs 4+ items and costs_checked")
    early = [c for c in b.get("content_plan") or [] if str(c.get("objective")) == "Conversion" and int(c.get("day") or 99) <= 7]
    need(early, "content_plan needs a Conversion post in days 1 to 7")
    if isinstance(em, dict):
        for i, e in enumerate(em.get("pre") or []):
            need("{product link}" not in str(e.get("body", "")) + str(e.get("cta", "")), f"emails.pre[{i}] uses {{product link}}: before purchase, link the sales page with {{sales link}}")
            need(not re.search(r"after (email|the (previous|last) email)", str(e.get("trigger", "")), re.I), f"emails.pre[{i}].trigger must count from one event (e.g. '2 days after they sign up'), not from another email")
        for i, e in enumerate(em.get("post") or []):
            need(not re.search(r"after (email|the (previous|last) email)", str(e.get("trigger", "")), re.I), f"emails.post[{i}].trigger must count from one event (e.g. '5 days after purchase'), not from another email")
    for i, x in enumerate(b.get("setup") or []):
        need(words(x.get("body")) <= 40, f"setup[{i}].body is over 40 words")
    need(6 <= len(b.get("setup") or []) <= 10, "setup needs 6 to 10 steps (one route, every click spelled out)")
    days = [d.get("day") for d in b.get("launch_plan") or []]
    need(sorted(int(d) for d in days if str(d).isdigit()) == list(range(1, 15)), "launch_plan needs days 1 to 14, one each")
    for i, d in enumerate(b.get("launch_plan") or []):
        need(words(d.get("body")) <= 22, f"launch_plan[{i}].body is over 22 words")
    for k, n in LIMITS.items():
        need(words(get(b, k)) <= n, f"{k} is over {n} words")
    for path, t in texts(b):
        if words(t) > 60 and not any(k in path for k in (".caption", "emails.")):
            errs.append(f"wall of text at {path} ({words(t)} words)")
        for rx, why in BANNED:
            if why.startswith("we/us") and any(k in path for k in (".caption", ".say", "content_plan", "emails.", ".options", ".questions")):
                continue
            m = re.search(rx, t, re.I | re.M)
            if m:
                errs.append(f"{why} at {path}: {m.group(0)!r}")
    if p.get("screens") and not p.get("bespoke"):
        try:
            files = build_interactive({**p, "look": b.get("look"), "template": b.get("template"), "brand": b.get("name", "")})
            errs += [f"product: {w}" for w in WARNINGS]
            if len(files["index.html"]) > 2_500_000:
                errs.append("product index.html is over 2.5 MB")
        except Exception as e:  # noqa: BLE001
            errs.append(f"product failed to build: {e}")
    return errs


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] in ("--drop", "--extra"):
        # --drop drop.json parent_build.json [earlier_drops.json]   /   --extra extra.json parent_build.json
        item, parent = json.loads(Path(args[1]).read_text()), json.loads(Path(args[2]).read_text())
        if len(args) > 3:
            parent["_drops"] = json.loads(Path(args[3]).read_text())
        problems = (check_drop if args[0] == "--drop" else check_extra)(item, parent)
    elif args and args[0] == "--file":
        # --file product.html   a bespoke product file, checked the same way /api/upload checks it
        from lib import custom
        problems = custom.check(Path(args[1]).read_text())
    else:
        problems = check(json.loads(Path(args[0]).read_text()))
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("OK")
