"""Check a Launchwell build JSON before it is saved to orders.build.

Usage: python3 scripts/validate_build.py build.json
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


def check(b):
    errs = []
    need = lambda cond, msg: errs.append(msg) if not cond else None
    need(isinstance(b.get("name"), str) and b["name"].strip(), "name missing")
    need(b.get("look") in LOOK_BY_ID, "look must be one of " + ", ".join(LOOK_BY_ID))
    need(b.get("template") in TEMPLATE_IDS, "template must be one of " + ", ".join(TEMPLATE_IDS))
    p = b.get("product") or {}
    need(p.get("title"), "product.title missing")
    need(len(p.get("screens") or []) >= 6, "product needs at least 6 screens")
    for i, sc in enumerate(p.get("screens") or []):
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
    rs = b.get("research") or {}
    need(rs.get("checked") and rs.get("gap") and rs.get("why_it_can_sell") and rs.get("price_reasoning"), "research needs checked, gap, why_it_can_sell and price_reasoning")
    need(len(rs.get("demand") or []) >= 2 and all(str(d.get("url", "")).startswith("https://") for d in rs.get("demand") or []), "research.demand needs 2+ signals, each with a real https source")
    need(len(rs.get("competitors") or []) >= 3 and all(str(c.get("url", "")).startswith("https://") and c.get("price") and c.get("gap") for c in rs.get("competitors") or []), "research.competitors needs 3+ real competitors with price, gap and https link")
    need(len(rs.get("risks") or []) >= 3, "research.risks needs 3+ {risk, plan}")
    br = b.get("brand") or {}
    for k in ("words", "say", "avoid", "bio"):
        need(br.get(k), f"brand.{k} missing")
    cp = b.get("content_plan") or []
    need(sorted(int(x.get("day", 0)) for x in cp if str(x.get("day", "")).isdigit()) == list(range(1, 31)), "content_plan needs days 1 to 30, one each")
    pillars = {p.get("title") for p in (b.get("blueprint") or {}).get("pillars") or [] if isinstance(p, dict)}
    for i, x in enumerate(cp):
        os_ = x.get("on_screen") or []
        need(2 <= len(os_) <= 8 and all(words(l) <= 14 for l in os_), f"content_plan[{i}].on_screen needs 2 to 8 lines of 14 words or fewer")
        need(os_ and os_[0].strip().lower() == str(x.get("hook", "")).strip().lower(), f"content_plan[{i}].on_screen must open with the hook")
        tags = x.get("hashtags") or []
        need(len(tags) == 5 and all(re.fullmatch(r"#[a-z0-9]+", t) for t in tags), f"content_plan[{i}].hashtags needs exactly 5 lowercase niche hashtags")
        for k in ("format", "pillar", "hook", "show", "caption"):
            need(x.get(k), f"content_plan[{i}].{k} missing")
        need(x.get("format") in ("Reel", "Carousel", "Story", "Pin"), f"content_plan[{i}].format must be Reel, Carousel, Story or Pin")
        need(x.get("pillar") in pillars, f"content_plan[{i}].pillar must be one of the blueprint pillar titles")
        need(words(x.get("hook")) <= 14, f"content_plan[{i}].hook is over 14 words")
        need(words(x.get("show")) <= 28, f"content_plan[{i}].show is over 28 words")
        need(words(x.get("caption")) <= 120, f"content_plan[{i}].caption is over 120 words")
    OBJ = {"Discovery": (10, 14), "Authority": (4, 8), "Bridging": (4, 8), "Conversion": (2, 5), "Community": (2, 5)}
    for o, (lo, hi) in OBJ.items():
        n = sum(1 for x in cp if x.get("objective") == o)
        need(lo <= n <= hi, f"content_plan has {n} {o} posts; aim for {lo} to {hi}")
    for i, x in enumerate(cp):
        need(x.get("objective") in OBJ, f"content_plan[{i}].objective must be one of {', '.join(OBJ)}")
        need(x.get("why") and x.get("measure") and isinstance(x.get("minutes"), int), f"content_plan[{i}] needs why, measure and minutes")
        if x.get("format") in ("Reel", "Story") and x.get("format") == "Reel":
            need(len(x.get("timings") or []) == len(x.get("on_screen") or []), f"content_plan[{i}] reel needs a timing for every on_screen line")
    ends = [str(x.get("caption", "")).strip().split("\n")[-1].strip().lower() for x in cp]
    for e in set(ends):
        need(ends.count(e) <= 3, f"the same closing line is used {ends.count(e)} times: vary the call to action ({e[:50]!r})")
    st = b.get("content_strategy") or {}
    need(len(st.get("weeks") or []) >= 4, "content_strategy.weeks needs a focus for each week")
    need(len(st.get("filming") or []) >= 4 and all(w.get("clips") for w in st.get("filming") or []), "content_strategy.filming needs a batch filming guide for each week")
    em = b.get("emails") or {}
    need(isinstance(em, dict), "emails must be {setup, pre, post}")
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
    for i, x in enumerate(b.get("setup") or []):
        need(words(x.get("body")) <= 40, f"setup[{i}].body is over 40 words")
    need(len(b.get("setup") or []) >= 4, "setup needs at least 4 steps")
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
    if p.get("screens"):
        try:
            files = build_interactive({**p, "look": b.get("look"), "template": b.get("template"), "brand": b.get("name", "")})
            errs += [f"product: {w}" for w in WARNINGS]
            if len(files["index.html"]) > 2_500_000:
                errs.append("product index.html is over 2.5 MB")
        except Exception as e:  # noqa: BLE001
            errs.append(f"product failed to build: {e}")
    return errs


if __name__ == "__main__":
    build = json.loads(Path(sys.argv[1]).read_text())
    problems = check(build)
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("OK")
