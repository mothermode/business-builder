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
    (r"\b(guaranteed income|passive income|six[- ]figure|get rich|financial freedom)\b", "income claim"),
    (r"\b(game[- ]changer|unlock|elevate|seamless|empower|dive in|delve|journey)\b", "hype word"),
    (r"\b(color|organize|organization|favor|behavior|center|realize)\b", "US spelling"),
    (r"lorem ipsum|TODO|TBC|\[insert", "placeholder"),
]


def texts(x, path="build"):
    if isinstance(x, str):
        yield path, x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in ("look", "template", "type", "id", "formula", "format"):
                yield from texts(v, f"{path}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from texts(v, f"{path}[{i}]")


def check(b):
    errs = []
    need = lambda cond, msg: errs.append(msg) if not cond else None
    need(isinstance(b.get("name"), str) and b["name"].strip(), "name missing")
    need(b.get("look") in LOOK_BY_ID, "look must be one of " + ", ".join(LOOK_BY_ID))
    need(b.get("template") in TEMPLATE_IDS, "template must be one of " + ", ".join(TEMPLATE_IDS))
    p = b.get("product") or {}
    need(p.get("title"), "product.title missing")
    need(len(p.get("screens") or []) >= 6, "product needs at least 6 screens")
    need(len(b.get("blueprint") or []) >= 5, "blueprint needs at least 5 sections")
    br = b.get("brand") or {}
    need(br.get("voice") and br.get("bio"), "brand.voice and brand.bio needed")
    need(len(br.get("post_ideas") or []) >= 10, "brand.post_ideas needs at least 10")
    s = b.get("sales") or {}
    for k in ("headline", "subheadline", "body", "price_aud"):
        need(s.get(k), f"sales.{k} missing")
    need(len(s.get("bullets") or []) >= 4, "sales.bullets needs at least 4")
    need(len(s.get("faq") or []) >= 4, "sales.faq needs at least 4")
    need(len(b.get("setup") or []) >= 4, "setup needs at least 4 steps")
    days = [d.get("day") for d in b.get("launch_plan") or []]
    need(sorted(int(d) for d in days if str(d).isdigit()) == list(range(1, 15)), "launch_plan needs days 1 to 14, one each")
    for path, t in texts(b):
        for rx, why in BANNED:
            m = re.search(rx, t, re.I)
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
