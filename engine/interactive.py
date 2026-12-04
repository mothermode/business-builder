"""Interactive product engine: structured product JSON in, a mobile-first web product out.

The language model decides WHAT the product says and which screens it needs.
This engine decides HOW it looks and behaves. One build gives:
- index.html: fully self-contained (fonts, styles, script, content inlined). Works
  opened from a file, uploaded to any host, or served from a link.
- manifest.webmanifest, sw.js, icon-192.png, icon-512.png: added when hosted, so
  buyers can Add to Home Screen and use it offline like an app.

Screen types: lesson, checklist, quiz, planner, tracker, calculator, reference.
Progress and entries are saved in the buyer's browser (localStorage), never sent anywhere.
"""
import base64
import html
import json
import re
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB_FONTS = ROOT / "fonts" / "web"

WARNINGS = []
SCREEN_TYPES = {"lesson", "checklist", "quiz", "planner", "tracker", "calculator", "reference", "spending"}
FORMULA_TOKEN = re.compile(r"\s*(\d+(?:\.\d+)?|[A-Za-z_][A-Za-z0-9_]*|[-+*/(),])")
FORMULA_FUNCS = {"min", "max", "round", "ceil", "floor", "abs"}
DEFAULT_COLORS = {"primary": "#263D32", "secondary": "#819486", "background": "#F5F0E6", "accent": "#B96647", "text": "#292E2B"}


# ---------- colour helpers ----------
def _hex(c, fallback):
    return c if isinstance(c, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", c) else fallback


def _lum(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a, b):
    x, y = sorted((_lum(a), _lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def palette(doc):
    base = {**DEFAULT_COLORS, **(look_for(doc).get("colors") or {})}
    c = {k: _hex((doc.get("colors") or {}).get(k), v) for k, v in base.items()}
    # Text must read on the background; fall back to near-black if the brand pair is too weak.
    if contrast(c["text"], c["background"]) < 4.5:
        WARNINGS.append("text colour too light on background; using a darker text colour")
        c["text"] = "#1F1F1F"
    # Button label: white or the text colour, whichever reads better on primary.
    c["on_primary"] = "#FFFFFF" if contrast("#FFFFFF", c["primary"]) >= contrast(c["text"], c["primary"]) else c["text"]
    if contrast(c["on_primary"], c["primary"]) < 4.5:
        WARNINGS.append("primary colour gives weak button contrast; buttons use the text colour instead")
        c["primary"], c["on_primary"] = c["text"], c["background"]
    # Headings use primary only if it reads on the background.
    c["heading"] = c["primary"] if contrast(c["primary"], c["background"]) >= 3 else c["text"]
    return c


# ---------- validation ----------
def check_formula(expr, ids):
    pos, out = 0, []
    expr = str(expr or "")
    while pos < len(expr):
        m = FORMULA_TOKEN.match(expr, pos)
        if not m:
            raise ValueError(f"bad character in formula: {expr[pos:pos + 10]!r}")
        tok = m.group(1)
        if re.fullmatch(r"[A-Za-z_]\w*", tok) and tok not in ids and tok not in FORMULA_FUNCS:
            raise ValueError(f"unknown name in formula: {tok}")
        out.append(tok)
        pos = m.end()
    if not out:
        raise ValueError("empty formula")
    return "".join(out)


def clean_screen(s, n):
    if s.get("hidden"):
        return None  # hidden by the buyer in the editor
    t = s.get("type")
    if t not in SCREEN_TYPES:
        if s.get("body"):
            WARNINGS.append(f"screen {n}: unknown type {t!r} shown as a lesson")
            s = {**s, "type": "lesson"}
        else:
            WARNINGS.append(f"screen {n}: unknown type {t!r} skipped")
            return None
    s = dict(s)
    # A pinned id (set by the editor) keeps customers' saved entries with the right section after reordering.
    s["id"] = s["sid"] if re.fullmatch(r"[a-z][a-z0-9]{1,15}", str(s.get("sid") or "")) else f"s{n}"
    if s["type"] == "calculator":
        ids = {i.get("id") for i in s.get("inputs", []) if re.fullmatch(r"[A-Za-z_]\w*", str(i.get("id", "")))}
        outs = []
        for o in s.get("outputs", []):
            try:
                o = {**o, "formula": check_formula(o.get("formula"), ids)}
                outs.append(o)
            except ValueError as e:
                WARNINGS.append(f"screen {n}: calculator output {o.get('label')!r} removed ({e})")
        s["inputs"] = [i for i in s.get("inputs", []) if i.get("id") in ids]
        s["outputs"] = outs
        if s.get("progress"):
            try:
                s["progress"] = {**s["progress"], "value": check_formula(s["progress"].get("value"), ids), "goal": check_formula(s["progress"].get("goal"), ids)}
            except ValueError as e:
                WARNINGS.append(f"screen {n}: progress removed ({e})")
                s.pop("progress")
        if not outs:
            WARNINGS.append(f"screen {n}: calculator has no valid outputs; skipped")
            return None
    if s["type"] == "quiz":
        keys = set((s.get("results") or {}).keys())
        if not keys or not s.get("questions"):
            WARNINGS.append(f"screen {n}: quiz needs questions and results; skipped")
            return None
    return s


def normalise(doc):
    screens = []
    for n, s in enumerate(doc.get("screens", []), start=1):
        c = clean_screen(s, n)
        if c:
            screens.append(c)
    if not screens:
        raise ValueError("product has no usable screens")
    # A saved slug keeps customers' saved progress (stored under it) when the buyer renames her product.
    slug = doc.get("slug") if re.fullmatch(r"[a-z0-9-]{1,40}", str(doc.get("slug") or "")) else (
        re.sub(r"[^a-z0-9]+", "-", (doc.get("title") or "product").lower()).strip("-")[:40] or "product")
    return {
        "brand": doc.get("brand", ""),
        "title": doc.get("title", "Your product"),
        "subtitle": doc.get("subtitle", ""),
        "welcome": doc.get("welcome", ""),
        "footer": doc.get("footer", ""),
        "slug": slug,
        "screens": screens,
        "dashboard": [d for d in (doc.get("dashboard") or []) if isinstance(d, dict) and d.get("key")][:4],
        "privacy": doc.get("privacy", ""),
        "logo": doc.get("logo") if str(doc.get("logo") or "").startswith("data:image/") else "",
    }


# ---------- icons (pure Python PNG, no imaging library needed) ----------
def png_icon(size, bg, fg):
    def rgb(h):
        return bytes(int(h[i:i + 2], 16) for i in (1, 3, 5))
    b, f = rgb(bg), rgb(fg)
    cx = cy = (size - 1) / 2
    r_out, r_in = size * 0.30, size * 0.18
    rows = []
    for y in range(size):
        row = bytearray(b"\x00")
        for x in range(size):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            row += f if r_in <= d <= r_out else b
        rows.append(bytes(row))
    raw = zlib.compress(b"".join(rows), 9)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) + chunk(b"IDAT", raw) + chunk(b"IEND", b"")


# ---------- page ----------
LOOKS = json.loads((ROOT / "pipeline" / "looks.json").read_text())
LOOK_BY_ID = {l["id"]: l for l in LOOKS["looks"]}
TEMPLATE_IDS = {t["id"] for t in LOOKS["templates"]}


def look_for(doc):
    """The buyer's chosen look (from the build studio), or the default editorial pairing."""
    return LOOK_BY_ID.get(doc.get("look")) or {"heading": "lora", "body": "dmsans", "colors": {}}


def font_css(look=None):
    look = look or {"heading": "lora", "body": "dmsans"}
    out = []
    for key in dict.fromkeys([look["heading"], look["body"]]):
        f = LOOKS["fonts"][key]
        for file, weight in f["files"]:
            pth = WEB_FONTS / file
            if not pth.exists():
                WARNINGS.append(f"font file missing: {file}")
                continue
            fmt = "woff2" if file.endswith("woff2") else "woff"
            b64 = base64.b64encode(pth.read_bytes()).decode()
            out.append(f"@font-face{{font-family:'{f['family']}';src:url(data:font/{fmt};base64,{b64}) format('{fmt}');font-weight:{weight};font-style:normal;font-display:swap}}")
    fh, fb = LOOKS["fonts"][look["heading"]], LOOKS["fonts"][look["body"]]
    out.append(f":root{{--fh:'{fh['family']}',{fh['fallback']};--fb:'{fb['family']}',{fb['fallback']}}}")
    return "".join(out)


CSS = """
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body.has-tip .app{padding-bottom:140px}html,body{overflow-x:clip}body{margin:0;background:var(--bg);color:var(--text);font:17px/1.6 var(--fb);min-height:100vh}
.app{max-width:640px;margin:0 auto;padding:0 20px 64px}
header.bar{position:sticky;top:0;z-index:5;background:var(--bg);display:flex;align-items:center;gap:12px;padding:14px 0;border-bottom:1px solid var(--line)}
header.bar .t .lg{display:block;height:28px;width:auto;max-width:160px;object-fit:contain}
header.bar .t{font-size:13px;letter-spacing:.14em;text-transform:uppercase;font-weight:600;flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.back{background:none;border:0;color:var(--text);font:inherit;font-size:15px;padding:8px 4px;cursor:pointer;display:none}
.back.on{display:inline-block}
h1,h2,h3{font-family:var(--fh);font-weight:600;color:var(--heading);line-height:1.18;margin:0 0 12px}
h1{font-size:34px}h2{font-size:28px}h3{font-size:20px}
p{margin:0 0 14px}.muted{color:var(--muted)}
.kicker{font-size:12px;letter-spacing:.16em;text-transform:uppercase;font-weight:600;color:var(--accent-text);margin:24px 0 8px}
.hero{padding:28px 0 8px}
.welcome{background:var(--soft);border-radius:16px;padding:18px 20px;margin:18px 0}
.list{list-style:none;padding:0;margin:20px 0;display:grid;gap:12px}
.list button{width:100%;text-align:left;font:inherit;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px 18px;cursor:pointer;display:flex;gap:14px;align-items:center}
.list button:hover{border-color:var(--primary)}
.num{flex:none;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:var(--soft);font-weight:600;font-size:14px;color:var(--heading)}
.num.done{background:var(--primary);color:var(--on-primary)}
.li-t{font-weight:600;display:block}.li-s{font-size:14px;color:var(--muted);display:block}
.btn{display:inline-block;font:inherit;font-weight:600;font-size:16px;background:var(--primary);color:var(--on-primary);border:0;border-radius:999px;padding:14px 26px;cursor:pointer;text-decoration:none}
.btn.ghost{background:transparent;color:var(--text);border:1px solid var(--line-strong)}
.btn.block{width:100%;text-align:center}
.row{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0}
.callout{background:var(--soft);border-left:3px solid var(--primary);border-radius:4px 12px 12px 4px;padding:14px 16px;margin:16px 0}
.callout.accent{border-left-color:var(--accent)}
.callout b{display:block;margin-bottom:4px}
ul.bul{padding-left:20px}ul.bul li{margin-bottom:6px}
.check{display:flex;gap:12px;align-items:flex-start;padding:12px 0;border-bottom:1px solid var(--line);cursor:pointer}
.check input{width:22px;height:22px;flex:none;margin-top:2px;accent-color:var(--primary)}
.check.on span{color:var(--muted)}
.bar-p{height:8px;background:var(--soft);border-radius:8px;overflow:hidden;margin:8px 0 18px}.bar-p i{display:block;height:100%;background:var(--primary);width:0;transition:width .3s}
.opt{display:block;width:100%;text-align:left;font:inherit;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:0 0 10px;cursor:pointer}
.opt:hover{border-color:var(--primary)}
.result{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px;margin:16px 0}
label.f{display:block;font-weight:600;margin:16px 0 6px}.hint{font-size:14px;color:var(--muted);margin:-2px 0 8px}
input[type=text],input[type=number],input[type=date],textarea,select{width:100%;font:inherit;color:var(--text);background:var(--card);border:1px solid var(--line-strong);border-radius:10px;padding:12px 14px}
textarea{min-height:96px;resize:vertical}
input:focus,textarea:focus,select:focus,button:focus-visible{outline:2px solid var(--primary);outline-offset:2px}
.entry{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:6px 18px 18px;margin:14px 0}
.grid-t{overflow-x:auto;margin:16px 0}.grid-t table{border-collapse:collapse;font-size:14px;min-width:100%}
.grid-t th,.grid-t td{border-bottom:1px solid var(--line);padding:8px 6px;text-align:center}.grid-t th:first-child,.grid-t td:first-child{text-align:left;min-width:104px;position:sticky;left:0;background:var(--bg);z-index:1}.grid-t td,.grid-t th{padding:8px 4px}
.grid-t input{width:22px;height:22px;accent-color:var(--primary)}
.out{display:flex;justify-content:space-between;gap:12px;padding:14px 0;border-bottom:1px solid var(--line)}.out b{font-family:var(--fh);font-size:22px;color:var(--heading)}
dl.ref dt{font-weight:600;margin-top:14px}dl.ref dd{margin:2px 0 0;color:var(--muted)}
.tip{position:fixed;left:12px;right:12px;bottom:12px;z-index:9;background:var(--text);color:var(--bg);border-radius:14px;padding:14px 16px;font-size:15px;display:flex;gap:12px;align-items:flex-start;max-width:616px;margin:0 auto}
.tip button{background:none;border:0;color:inherit;font:inherit;font-weight:600;cursor:pointer;padding:0 4px}
footer.f{margin-top:40px;padding-top:16px;border-top:1px solid var(--line);font-size:13px;color:var(--muted)}
a{color:var(--heading)}
@keyframes up{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
@keyframes pop{0%{transform:scale(.6);opacity:0}70%{transform:scale(1.08)}100%{transform:scale(1);opacity:1}}
@keyframes fall{0%{transform:translate3d(0,-20px,0) rotate(0);opacity:1}100%{transform:translate3d(var(--dx),110vh,0) rotate(720deg);opacity:.9}}
#view>*{animation:up .5s cubic-bezier(.2,.7,.2,1) both}
#view>*:nth-child(2){animation-delay:.05s}#view>*:nth-child(3){animation-delay:.1s}#view>*:nth-child(4){animation-delay:.15s}#view>*:nth-child(5){animation-delay:.2s}
.list li{animation:up .5s cubic-bezier(.2,.7,.2,1) both;animation-delay:calc(var(--i,0)*45ms + .15s)}
.list button,.opt,.btn,details.rt,.card-s{transition:transform .2s ease,box-shadow .2s ease,background .2s,border-color .2s}
.list button:hover{transform:translateY(-3px);box-shadow:0 14px 30px rgba(0,0,0,.09)}
.list button:active,.opt:active,.btn:active{transform:scale(.97)}
.btn{box-shadow:0 8px 20px color-mix(in srgb,var(--primary) 30%,transparent)}.btn.ghost{box-shadow:none}
.hero{position:relative;isolation:isolate}
.hero::after{content:"";position:absolute;z-index:-1;width:280px;height:280px;right:-90px;top:-70px;border-radius:50%;background:radial-gradient(circle,color-mix(in srgb,var(--accent) 45%,transparent),transparent 68%);pointer-events:none}
.prog{display:flex;align-items:center;gap:16px;background:var(--card);border-radius:22px;padding:16px 18px;margin:18px 0;box-shadow:0 12px 32px rgba(0,0,0,.07)}
.prog .pt{flex:1;min-width:0}.prog .pt b{display:block;font-family:var(--fh);font-size:19px;color:var(--heading);line-height:1.2}.prog .pt span{font-size:14px;color:var(--muted)}
.prog .btn{padding:11px 18px;font-size:15px;white-space:nowrap}
.ring{width:66px;height:66px;flex:none;position:relative;display:grid;place-items:center}
.ring svg{position:absolute;inset:0;transform:rotate(-90deg)}.ring circle{fill:none;stroke-width:7}.ring .bg{stroke:var(--soft)}.ring .fg{stroke:var(--accent);stroke-linecap:round;transition:stroke-dashoffset 1s cubic-bezier(.2,.7,.2,1)}
.ring b{font-family:var(--fh);font-size:17px;color:var(--heading)}
.ring.lg{width:120px;height:120px}.ring.lg b{font-size:30px}
.deck{display:flex;gap:14px;overflow-x:auto;scroll-snap-type:x mandatory;margin:10px -20px 0;padding:8px 20px 22px;scrollbar-width:none;-webkit-overflow-scrolling:touch}
.deck::-webkit-scrollbar{display:none}
.card-s{flex:0 0 84%;scroll-snap-align:center;background:var(--card);border-radius:26px;padding:24px 22px;box-shadow:0 16px 36px rgba(0,0,0,.09);min-height:320px;display:flex;flex-direction:column;gap:6px;position:relative;overflow:hidden}
.card-s::after{content:"";position:absolute;width:160px;height:160px;right:-60px;bottom:-60px;border-radius:50%;background:color-mix(in srgb,var(--secondary) 22%,transparent)}
.card-s>*{position:relative;z-index:1}
.card-s .n{font-size:12px;letter-spacing:.16em;text-transform:uppercase;font-weight:600;color:var(--accent-text);margin-bottom:6px}
.card-s .big{font-family:var(--fh);font-size:58px;line-height:1;color:var(--primary);margin:4px 0 8px;letter-spacing:-.02em}
.card-s h3{font-size:23px;margin-bottom:6px}.card-s p{margin:0 0 8px}
.card-s.alt{background:var(--primary);color:var(--on-primary)}.card-s.alt h3,.card-s.alt .big,.card-s.alt .n{color:var(--on-primary)}
.card-s.alt::after{background:color-mix(in srgb,var(--accent) 40%,transparent)}
.card-s.acc{background:color-mix(in srgb,var(--accent) 16%,var(--card))}
.dots{display:flex;gap:6px;justify-content:center;margin:0 0 6px}.dots i{width:7px;height:7px;border-radius:9px;background:var(--line-strong);transition:all .3s}.dots i.on{width:24px;background:var(--primary)}
.swipe{text-align:center;font-size:13px;color:var(--muted);margin:0 0 18px}
.steps{list-style:none;padding:0;margin:18px 0;position:relative}
.steps li{position:relative;padding:0 0 18px 48px}
.steps li::before{content:attr(data-n);position:absolute;left:0;top:0;width:32px;height:32px;border-radius:50%;background:var(--primary);color:var(--on-primary);display:grid;place-items:center;font-weight:700;font-size:14px}
.steps li::after{content:"";position:absolute;left:15px;top:36px;bottom:4px;width:2px;background:var(--line)}
.steps li:last-child::after{display:none}.steps b{display:block}
.slider{display:flex;align-items:center;gap:12px}.slider input[type=range]{flex:1;accent-color:var(--primary);height:28px}
.slider input[type=number]{width:132px;flex:none}
.hero-out{position:sticky;top:62px;z-index:3;background:var(--primary);color:var(--on-primary);border-radius:24px;padding:22px;margin:6px 0 8px;text-align:center;overflow:hidden;box-shadow:0 18px 40px color-mix(in srgb,var(--primary) 35%,transparent)}
.hero-out::after{content:"";position:absolute;width:220px;height:220px;left:-70px;top:-90px;border-radius:50%;background:color-mix(in srgb,var(--accent) 40%,transparent)}
.hero-out>*{position:relative;z-index:1}.hero-out span{font-size:13px;letter-spacing:.14em;text-transform:uppercase;opacity:.85}
.hero-out b{display:block;font-family:var(--fh);font-size:46px;line-height:1.05;margin-top:6px;letter-spacing:-.02em}
.tiles{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:10px 0}
.tile{background:var(--card);border-radius:18px;padding:14px 16px;box-shadow:0 6px 18px rgba(0,0,0,.05)}.tile span{font-size:13px;color:var(--muted);display:block}.tile b{font-family:var(--fh);font-size:22px;color:var(--heading)}
.hero-out #pg{text-align:left;margin-top:10px}.hero-out #pg span{font-size:12px}.hero-out .gauge{background:color-mix(in srgb,var(--on-primary) 22%,transparent)}.gauge{height:12px;background:var(--soft);border-radius:12px;overflow:hidden;margin:8px 0 2px}.gauge i{display:block;height:100%;background:linear-gradient(90deg,var(--primary),var(--accent));border-radius:12px;transition:width .8s cubic-bezier(.2,.7,.2,1)}
.refg{display:grid;gap:10px;margin:12px 0}
details.rt{background:var(--card);border-radius:18px;padding:15px 18px;box-shadow:0 6px 18px rgba(0,0,0,.05)}
details.rt summary{font-weight:600;cursor:pointer;list-style:none;display:flex;justify-content:space-between;gap:12px;align-items:center}
details.rt summary::-webkit-details-marker{display:none}
details.rt summary::after{content:"+";font-size:24px;line-height:1;color:var(--accent);transition:transform .25s}
details.rt[open]{box-shadow:0 12px 30px rgba(0,0,0,.09)}details.rt[open] summary::after{transform:rotate(45deg)}
details.rt div{margin-top:8px;color:var(--muted)}
.search{margin:6px 0 4px}
.opt.pick{background:var(--primary);color:var(--on-primary);border-color:var(--primary);transform:scale(.98)}
.qdots{display:flex;gap:6px;margin:6px 0 18px}.qdots i{flex:1;height:6px;border-radius:6px;background:var(--soft)}.qdots i.on{background:var(--primary)}
.result.win{background:var(--primary);color:var(--on-primary);border:0;text-align:center;padding:28px 22px;animation:pop .6s cubic-bezier(.2,.7,.2,1) both}
.result.win h3{color:var(--on-primary);font-size:30px}.result.win .kicker{color:var(--on-primary);opacity:.8}
.chk-head{display:flex;align-items:center;gap:16px;margin:8px 0 10px}
.chip{display:inline-block;font-size:12px;font-weight:600;padding:3px 9px;border-radius:999px;background:var(--soft);color:var(--heading)}
.confetti{position:fixed;inset:0;pointer-events:none;z-index:20;overflow:hidden}.confetti i{position:absolute;top:0;width:9px;height:14px;border-radius:2px;animation:fall 1.8s cubic-bezier(.3,.5,.4,1) forwards}
.dash{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:16px 0}
.dash .tile{position:relative;overflow:hidden}.dash .tile.big{grid-column:1/-1;background:var(--primary);color:var(--on-primary)}.dash .tile.big span{color:var(--on-primary);opacity:.8}.dash .tile.big b{color:var(--on-primary);font-size:34px}
.dash .tile small{display:block;font-size:12px;color:var(--muted);margin-top:2px}.dash .tile.big small{color:var(--on-primary);opacity:.75}
.linked{display:inline-flex;gap:6px;align-items:center;font-size:12px;font-weight:600;color:var(--accent-text);background:var(--soft);border-radius:999px;padding:3px 10px;margin:0 0 6px;border:0;cursor:pointer;font-family:inherit}
.wk-tabs{display:flex;gap:6px;margin:8px 0 14px;overflow-x:auto}.wk-tabs button{flex:none;border:1px solid var(--line-strong);background:var(--card);border-radius:999px;padding:8px 14px;font:inherit;font-size:14px;font-weight:600;cursor:pointer;color:var(--text)}.wk-tabs button.on{background:var(--primary);color:var(--on-primary);border-color:var(--primary)}
.sp-row{display:grid;grid-template-columns:1fr 110px;gap:10px;align-items:center;padding:8px 0;border-bottom:1px solid var(--line)}.sp-row label{font-weight:600;font-size:15px}
.sp-tbl{width:100%;border-collapse:collapse;font-size:14px;margin:8px 0}.sp-tbl th,.sp-tbl td{padding:8px 6px;border-bottom:1px solid var(--line);text-align:right}.sp-tbl th:first-child,.sp-tbl td:first-child{text-align:left}.sp-tbl input{width:84px;padding:8px}
.found{color:var(--accent-text);font-weight:700}
.src{display:inline-block;margin-top:6px;font-size:13px;font-weight:600}
.verified{display:inline-flex;gap:6px;align-items:center;font-size:12px;font-weight:600;background:var(--soft);border-radius:999px;padding:4px 10px;margin:0 0 10px}
.privacy{font-size:13px;color:var(--muted);background:var(--soft);border-radius:14px;padding:12px 14px;margin:14px 0}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
@media print{header.bar,.deck .dots,.swipe,.tip,.btn,.back,.row,.confetti{display:none!important}.deck{display:block}.card-s{box-shadow:none;border:1px solid #ddd;margin:8px 0;min-height:0}body{background:#fff}.app{max-width:none}}
"""

TEMPLATE_CSS = {
    "classic": "",
    "bold": """
body.t-bold header.bar{background:var(--primary);color:var(--on-primary);border:0;margin:0 -20px;padding:14px 20px}
body.t-bold header.bar .back{color:var(--on-primary)}
body.t-bold .hero{background:var(--primary);color:var(--on-primary);margin:0 -20px;padding:36px 20px 40px;border-radius:0 0 28px 28px}
body.t-bold .hero h1{color:var(--on-primary);font-size:40px;line-height:1.05;letter-spacing:-.02em}
body.t-bold .hero .muted{color:var(--on-primary);opacity:.85}
body.t-bold h2{font-size:32px;letter-spacing:-.02em}
body.t-bold .list{grid-template-columns:1fr 1fr;gap:12px}
body.t-bold .list button{flex-direction:column;align-items:flex-start;gap:10px;min-height:150px;border:0;border-radius:18px;background:var(--soft);padding:18px}
body.t-bold .num{width:auto;height:auto;background:none;font-family:var(--fh);font-size:34px;line-height:1;color:var(--primary)}
body.t-bold .num.done{background:none;color:var(--accent)}
body.t-bold .btn{border-radius:12px}
body.t-bold .kicker{color:var(--accent);font-size:13px}
body.t-bold .welcome{border-radius:18px;background:var(--card);border:2px solid var(--primary)}
body.t-bold .callout{border-left:0;border-radius:16px;border-top:6px solid var(--primary)}
@media(max-width:380px){body.t-bold .list{grid-template-columns:1fr}}
""",
    "soft": """
body.t-soft .app{max-width:600px}
body.t-soft header.bar{justify-content:center;border:0;text-align:center}
body.t-soft .hero{text-align:center;padding:40px 8px 12px}
body.t-soft .hero h1{font-size:36px}
body.t-soft .hero::before{content:"";display:block;width:84px;height:84px;margin:0 auto 18px;border-radius:50%;background:radial-gradient(circle at 35% 35%,var(--secondary),var(--accent))}
body.t-soft .welcome{border-radius:28px;text-align:center;padding:22px 24px}
body.t-soft .list button{border:0;border-radius:28px;background:var(--card);box-shadow:0 6px 24px rgba(0,0,0,.06);padding:18px 20px}
body.t-soft .num{background:var(--secondary);color:var(--text)}
body.t-soft .num.done{background:var(--accent);color:#fff}
body.t-soft .btn{border-radius:999px;padding:15px 30px}
body.t-soft .callout{border-left:0;border-radius:24px;background:var(--soft)}
body.t-soft .opt,body.t-soft .result,body.t-soft .entry{border-radius:24px}
body.t-soft h2{text-align:center}body.t-soft .kicker{text-align:center}
""",
    "editorial": """
body.t-editorial header.bar{border-bottom:2px solid var(--text)}
body.t-editorial .hero{padding:44px 0 12px;border-bottom:1px solid var(--line-strong)}
body.t-editorial .hero h1{font-size:46px;line-height:1.02;letter-spacing:-.02em;font-weight:400}
body.t-editorial .welcome{background:none;border-radius:0;padding:0 0 0 18px;border-left:2px solid var(--accent);font-size:18px}
body.t-editorial .list{gap:0}
body.t-editorial .list button{background:none;border:0;border-bottom:1px solid var(--line-strong);border-radius:0;padding:18px 0;gap:18px}
body.t-editorial .num{background:none;width:52px;height:auto;font-family:var(--fh);font-size:32px;color:var(--accent);justify-content:start}
body.t-editorial .num.done{background:none;color:var(--muted)}
body.t-editorial .li-t{font-family:var(--fh);font-size:20px;font-weight:400}
body.t-editorial .kicker{border-top:1px solid var(--text);padding-top:10px;display:inline-block}
body.t-editorial h2{font-size:34px;font-weight:400;letter-spacing:-.01em}
body.t-editorial .btn{border-radius:0;letter-spacing:.06em;text-transform:uppercase;font-size:14px}
body.t-editorial .callout{background:none;border-left:0;border-top:1px solid var(--line-strong);border-bottom:1px solid var(--line-strong);border-radius:0;padding:14px 0}
body.t-editorial .opt,body.t-editorial .result,body.t-editorial .entry{border-radius:0;background:none}
body.t-editorial #view>p:first-of-type::first-letter{font-family:var(--fh);float:left;font-size:58px;line-height:.9;padding:6px 8px 0 0;color:var(--accent)}
""",
}

JS = r"""
const D = JSON.parse(document.getElementById('data').textContent);
const KEY = 'ip:' + D.slug;
let S = {};
try { S = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { S = {}; }
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} };
const $ = (s) => document.querySelector(s);
const esc = (t) => String(t ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
function md(t) {
  return String(t || '').trim().split(/\n\s*\n/).map((b) => {
    b = b.trim();
    const inl = (x) => esc(x).replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/\*(.+?)\*/g, '<em>$1</em>')
      .replace(/\[(.+?)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
    if (b.startsWith('### ')) return '<h3>' + inl(b.slice(4)) + '</h3>';
    const ls = b.split('\n');
    if (ls.every((l) => l.trim().startsWith('- '))) return '<ul class="bul">' + ls.map((l) => '<li>' + inl(l.trim().slice(2)) + '</li>').join('') + '</ul>';
    return '<p>' + inl(b) + '</p>';
  }).join('');
}
const callouts = (cs) => (cs || []).map((c) => `<div class="callout ${c.tone === 'accent' ? 'accent' : ''}">${c.title ? '<b>' + esc(c.title) + '</b>' : ''}${md(c.body)}</div>`).join('');
const st = (id) => (S[id] = S[id] || {});
// Shared values: one screen publishes a number, others pick it up (connected product).
S._v = S._v || {};
const pub = (k, val) => { if (!k || !isFinite(val)) return; const o = S._v[k]; if (!o || o.val !== val) { S._v[k] = { val, t: Date.now() }; save(); } };
const getv = (k) => (S._v[k] || {}).val;
const FMT = (n, f) => !isFinite(n) ? '–' : f === 'currency' ? '$' + Math.round(n).toLocaleString('en-AU') : f === 'percent' ? (Math.round(n * 10) / 10) + '%' : f === 'date_weeks' ? (n <= 0 ? 'Now' : n > 2600 ? 'Over 50 years' : (() => { const d = new Date(); d.setDate(d.getDate() + Math.ceil(n) * 7); return d.toLocaleDateString('en-AU', { month: 'short', year: 'numeric' }); })()) : f === 'weeks' ? Math.ceil(n) + ' weeks' : (Math.round(n * 100) / 100).toLocaleString('en-AU');
const ring = (pct, cls = '') => { const r = 28, C = 2 * Math.PI * r; return `<div class="ring ${cls}"><svg viewBox="0 0 66 66"><circle class="bg" cx="33" cy="33" r="${r}"/><circle class="fg" cx="33" cy="33" r="${r}" stroke-dasharray="${C}" stroke-dashoffset="${C}" data-off="${C * (1 - pct / 100)}"/></svg><b>${Math.round(pct)}%</b></div>`; };
const animRings = (el) => requestAnimationFrame(() => requestAnimationFrame(() => el.querySelectorAll('.ring .fg').forEach((c) => c.style.strokeDashoffset = c.dataset.off)));
function confetti() {
  const box = document.createElement('div'); box.className = 'confetti';
  const cols = [getComputedStyle(document.body).getPropertyValue('--primary'), getComputedStyle(document.body).getPropertyValue('--accent'), getComputedStyle(document.body).getPropertyValue('--secondary')];
  for (let i = 0; i < 60; i++) { const p = document.createElement('i'); p.style.left = Math.random() * 100 + '%'; p.style.background = cols[i % 3]; p.style.setProperty('--dx', (Math.random() * 160 - 80) + 'px'); p.style.animationDelay = Math.random() * .4 + 's'; box.appendChild(p); }
  document.body.appendChild(box); setTimeout(() => box.remove(), 2600);
}
const stepsHtml = (xs) => xs && xs.length ? '<ol class="steps">' + xs.map((x, i) => `<li data-n="${i + 1}"><b>${esc(x.title)}</b>${md(x.body)}</li>`).join('') + '</ol>' : '';

function isDone(s) {
  const v = S[s.id] || {};
  if (s.type === 'checklist') { const n = (s.groups || []).reduce((a, g) => a + (g.items || []).length, 0); return n > 0 && Object.values(v.c || {}).filter(Boolean).length >= n; }
  if (s.type === 'quiz') return !!v.result;
  if (s.type === 'spending') return Object.keys(v.w || {}).length >= (s.weeks || 4);
  if (s.type === 'planner') return (v.entries || []).some((e) => Object.values(e).some((x) => String(x).trim()));
  return !!v.seen;
}

function home() {
  $('#back').classList.remove('on');
  $('#bt').innerHTML = D.logo ? `<img class="lg" src="${D.logo}" alt="${esc(D.brand || D.title)}">` : esc(D.brand || D.title);
  const done = D.screens.filter(isDone).length, pct = D.screens.length ? done / D.screens.length * 100 : 0;
  const nxt = D.screens.find((x) => !isDone(x));
  const prog = `<div class="prog">${ring(pct)}<div class="pt"><b>${done === 0 ? 'Ready when you are' : nxt ? done + ' of ' + D.screens.length + ' done' : 'All done'}</b><span>${nxt ? 'Next: ' + esc(nxt.title) : 'Come back any time'}</span></div>${nxt ? `<button class="btn" data-go="${nxt.id}">${done ? 'Keep going' : 'Start'}</button>` : ''}</div>`;
  const items = D.screens.map((s, i) => `<li style="--i:${i}"><button data-go="${s.id}"><span class="num ${isDone(s) ? 'done' : ''}">${isDone(s) ? '✓' : i + 1}</span><span><span class="li-t">${esc(s.title)}</span>${s.summary ? `<span class="li-s">${esc(s.summary)}</span>` : ''}</span></button></li>`).join('');
  $('#view').innerHTML = `<div class="hero"><h1>${esc(D.title)}</h1>${D.subtitle ? `<p class="muted">${esc(D.subtitle)}</p>` : ''}</div>
    ${D.welcome ? `<div class="welcome">${md(D.welcome)}</div>` : ''}${(D.dashboard || []).length ? `<div class="dash">${D.dashboard.map((d, i) => { const v = getv(d.key); return `<div class="tile ${i === 0 ? 'big' : ''}"><span>${esc(d.label)}</span><b>${v == null ? '–' : FMT(v, d.format)}</b>${d.note ? `<small>${esc(d.note)}</small>` : ''}</div>`; }).join('')}</div>` : ''}${prog}<ul class="list">${items}</ul>
    <div class="row"><button class="btn ghost" id="copy">Copy my answers</button><button class="btn ghost" id="bk">Back up</button><button class="btn ghost" id="rs">Restore</button><button class="btn ghost" onclick="print()">Print</button><input type="file" id="rsf" accept="application/json,.json" hidden></div>
    <p class="privacy">${esc(D.privacy || 'Everything you type is saved only in this browser on this device. Nothing is sent anywhere. Clearing your browser data or switching phones wipes it, so tap Back up now and then.')}</p>
    ${D.footer ? `<footer class="f">${md(D.footer)}</footer>` : ''}`;
  $('#copy').onclick = copyAll;
  $('#bk').onclick = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(S)], { type: 'application/json' })); a.download = D.slug + '-backup.json'; a.click(); alertTip('Backup saved to your downloads.'); };
  $('#rs').onclick = () => $('#rsf').click();
  $('#rsf').onchange = (e) => { const f = e.target.files[0]; if (!f) return; f.text().then((t) => { try { S = JSON.parse(t); save(); home(); alertTip('Restored.'); } catch (x) { alertTip('That file is not a backup from this product.'); } }); };
  $('#view').querySelectorAll('[data-go]').forEach((b) => b.onclick = () => go(b.dataset.go));
  animRings($('#view'));
}

function screen(id) {
  const s = D.screens.find((x) => x.id === id);
  if (!s) return home();
  $('#back').classList.add('on');
  $('#bt').textContent = D.title;
  const head = `<div class="kicker">${esc(s.kicker || 'Step ' + (D.screens.indexOf(s) + 1))}</div><h2>${esc(s.title)}</h2>${s.intro ? md(s.intro) : ''}`;
  const v = $('#view');
  const R = { lesson, checklist, quiz, planner, tracker, calculator, reference, spending }[s.type];
  v.innerHTML = head + '<div id="body"></div>' + nextBtn(s);
  R(s, $('#body'));
  if (['lesson', 'reference', 'calculator', 'tracker'].includes(s.type)) { st(s.id).seen = true; save(); }
  const nb = $('#next'); if (nb) nb.onclick = () => go(nb.dataset.go);
  window.scrollTo(0, 0);
}
function nextBtn(s) {
  const i = D.screens.indexOf(s), n = D.screens[i + 1];
  return `<div class="row" style="margin-top:28px">${n ? `<button class="btn block" id="next" data-go="${n.id}">Next: ${esc(n.title)}</button>` : `<button class="btn block" id="next" data-go="">Back to the start</button>`}</div>`;
}

function lesson(s, el) {
  const cs = s.cards || [];
  const deck = cs.length ? `<div class="deck">${cs.map((c, i) => `<div class="card-s ${c.tone === 'dark' || (!c.tone && i % 3 === 1) ? 'alt' : c.tone === 'accent' ? 'acc' : ''}"><span class="n">${i + 1} / ${cs.length}</span>${c.big ? `<div class="big">${esc(c.big)}</div>` : ''}<h3>${esc(c.title)}</h3>${md(c.body)}${c.points ? '<ul class="bul">' + c.points.map((p) => '<li>' + esc(p) + '</li>').join('') + '</ul>' : ''}</div>`).join('')}</div><div class="dots">${cs.map((_, i) => `<i class="${i ? '' : 'on'}"></i>`).join('')}</div><p class="swipe">Swipe →</p>` : '';
  el.innerHTML = deck + md(s.body) + stepsHtml(s.steps) + callouts(s.callouts);
  const d = el.querySelector('.deck');
  if (d) d.onscroll = () => { const w = d.firstElementChild.offsetWidth + 14, i = Math.round(d.scrollLeft / w); el.querySelectorAll('.dots i').forEach((x, j) => x.classList.toggle('on', j === i)); };
}
function reference(s, el) {
  const its = s.items || [];
  el.innerHTML = (s.verified ? `<span class="verified">✓ Checked ${esc(s.verified)}</span>` : '') + (its.length > 6 ? `<input type="text" class="search" placeholder="Search" aria-label="Search">` : '') + `<div class="refg">${its.map((i) => `<details class="rt"><summary>${esc(i.term)}</summary><div>${md(i.detail)}${i.source && /^https:\/\//.test(i.source.url || '') ? `<a class="src" href="${esc(i.source.url)}" target="_blank" rel="noopener">${esc(i.source.label || 'Official source')} ↗</a>` : ''}</div></details>`).join('')}</div>` + callouts(s.callouts);
  const q = el.querySelector('.search');
  if (q) q.oninput = () => { const t = q.value.toLowerCase(); el.querySelectorAll('details.rt').forEach((d) => d.style.display = d.textContent.toLowerCase().includes(t) ? '' : 'none'); };
}

function checklist(s, el) {
  const v = st(s.id); v.c = v.c || {};
  const total = (s.groups || []).reduce((a, g) => a + (g.items || []).length, 0);
  const paint = (cheer) => { const d = Object.values(v.c).filter(Boolean).length, pc = total ? d / total * 100 : 0; const h = el.querySelector('.chk-head'); h.innerHTML = ring(pc) + `<div><b class="cnt">${d} of ${total} done</b><div class="muted" style="font-size:14px">${d === total ? 'Every box ticked.' : 'Tap each one as you go.'}</div></div>`; animRings(h); if (cheer && d === total) confetti(); };
  el.innerHTML = `<div class="chk-head"></div>` + (s.groups || []).map((g, gi) =>
    `${g.title ? `<h3 style="margin-top:22px">${esc(g.title)}</h3>` : ''}` + (g.items || []).map((it, ii) => { const k = gi + '.' + ii; return `<label class="check ${v.c[k] ? 'on' : ''}"><input type="checkbox" data-k="${k}" ${v.c[k] ? 'checked' : ''}><span>${esc(it)}</span></label>`; }).join('')).join('') + callouts(s.callouts);
  el.querySelectorAll('input[type=checkbox]').forEach((cb) => cb.onchange = () => { v.c[cb.dataset.k] = cb.checked; cb.parentElement.classList.toggle('on', cb.checked); save(); paint(cb.checked); });
  paint();
}

function quiz(s, el) {
  const v = st(s.id);
  const showResult = () => {
    const r = s.results[v.result] || {};
    el.innerHTML = `<div class="result win"><div class="kicker" style="margin-top:0">Your result</div><h3>${esc(r.title)}</h3>${md(r.body)}</div>${r.next ? `<div class="callout accent"><b>Do this next</b>${md(r.next)}</div>` : ''}<button class="btn ghost" id="again">Take it again</button>`;
    el.querySelector('#again').onclick = () => { delete v.result; v.a = []; save(); ask(0); };
  };
  const ask = (q) => {
    const Q = s.questions[q];
    el.innerHTML = `<p class="muted" style="margin:0">Question ${q + 1} of ${s.questions.length}</p><div class="qdots">${s.questions.map((_, i) => `<i class="${i <= q ? 'on' : ''}"></i>`).join('')}</div><h3>${esc(Q.q)}</h3>` +
      Q.options.map((o, oi) => `<button class="opt" data-o="${oi}">${esc(o.label)}</button>`).join('');
    el.querySelectorAll('.opt').forEach((b) => b.onclick = () => { b.classList.add('pick'); setTimeout(() => pickAns(b), 260); });
    const pickAns = (b) => {
      v.a = v.a || []; v.a[q] = +b.dataset.o;
      if (q + 1 < s.questions.length) return ask(q + 1);
      const tally = {}, out = new Set();
      s.questions.forEach((QQ, qi) => { const o = QQ.options[v.a[qi]]; for (const [k, n] of Object.entries((o && o.scores) || {})) tally[k] = (tally[k] || 0) + n; ((o && o.rule_out) || []).forEach((k) => out.add(k)); });
      const keys = Object.keys(s.results), ok = keys.filter((k) => !out.has(k));
      // Ties go to the result listed first (results are listed most cautious first). If every result is ruled out, the first (most cautious) one is shown.
      v.result = ok.length ? ok.slice().sort((a, b) => ((tally[b] || 0) - (tally[a] || 0)) || (keys.indexOf(a) - keys.indexOf(b)))[0] : keys[0];
      save(); showResult(); confetti();
    };
  };
  v.result ? showResult() : ask(0);
}

function planner(s, el) {
  const v = st(s.id); v.entries = v.entries || [{}];
  const field = (f, e, ei, fi) => {
    const id = `f${ei}_${fi}`, val = esc(e[f.label] || '');
    const inp = f.type === 'textarea' ? `<textarea id="${id}">${val}</textarea>`
      : f.type === 'select' ? `<select id="${id}"><option value=""></option>${(f.options || []).map((o) => `<option ${e[f.label] === o ? 'selected' : ''}>${esc(o)}</option>`).join('')}</select>`
      : `<input type="${f.type === 'date' ? 'date' : f.type === 'number' ? 'number' : 'text'}" id="${id}" value="${val}">`;
    return `<label class="f" for="${id}">${esc(f.label)}</label>${f.hint ? `<div class="hint">${esc(f.hint)}</div>` : ''}${inp}`;
  };
  const paint = () => {
    el.innerHTML = v.entries.map((e, ei) => `<div class="entry">${v.entries.length > 1 || s.repeatable ? `<div class="kicker">${esc(s.entry_label || 'Entry')} ${ei + 1}</div>` : ''}${(s.fields || []).map((f, fi) => field(f, e, ei, fi)).join('')}</div>`).join('')
      + (s.repeatable ? `<button class="btn ghost" id="add">Add another ${esc((s.entry_label || 'entry').toLowerCase())}</button>` : '') + callouts(s.callouts) + '<p class="muted" style="margin-top:14px;font-size:14px">Saved automatically on this device.</p>';
    v.entries.forEach((e, ei) => (s.fields || []).forEach((f, fi) => { const n = el.querySelector(`#f${ei}_${fi}`); n.oninput = n.onchange = () => { e[f.label] = n.value; if (f.key && ei === v.entries.length - 1 && n.value !== '') pub(f.key, Number(n.value)); save(); }; }));
    const add = el.querySelector('#add'); if (add) add.onclick = () => { v.entries.push({}); save(); paint(); };
  };
  paint();
}

function tracker(s, el) {
  const v = st(s.id); v.g = v.g || {};
  const cols = Math.max(1, Math.min(31, s.periods || 7)), lab = s.period_label || 'Day';
  const tot = cols * (s.rows || []).length, hd = () => { const d = Object.values(v.g).filter(Boolean).length; const h = el.querySelector('.chk-head'); h.innerHTML = ring(tot ? d / tot * 100 : 0) + `<div><b>${d} ticks so far</b><div class="muted" style="font-size:14px">${(s.rows || []).map((r, ri) => { let n = 0; for (let c = 0; c < cols; c++) if (v.g[ri + '.' + c]) n++; return `<span class="chip">${esc(r)}: ${n}</span>`; }).slice(0, 4).join(' ')}</div></div>`; animRings(h); };
  el.innerHTML = '<div class="chk-head"></div>' + (cols > 5 ? `<p class="muted" style="font-size:14px">Swipe sideways to see every ${esc(lab.toLowerCase())}.</p>` : '') + `<div class="grid-t"><table><thead><tr><th></th>${Array.from({ length: cols }, (_, i) => `<th>${esc(lab[0])}${i + 1}</th>`).join('')}</tr></thead><tbody>` +
    (s.rows || []).map((r, ri) => `<tr><td>${esc(r)}</td>${Array.from({ length: cols }, (_, ci) => `<td><input type="checkbox" aria-label="${esc(r)}, ${esc(lab)} ${ci + 1}" data-k="${ri}.${ci}" ${v.g[ri + '.' + ci] ? 'checked' : ''}></td>`).join('')}</tr>`).join('') + '</tbody></table></div>' + callouts(s.callouts);
  el.querySelectorAll('.grid-t input').forEach((cb) => cb.onchange = () => { v.g[cb.dataset.k] = cb.checked; save(); hd(); });
  hd();
}

function calculator(s, el) {
  const v = st(s.id); v.i = v.i || {};
  const mon = (w) => { const d = new Date(); d.setDate(d.getDate() + Math.ceil(w) * 7); return d.toLocaleDateString('en-AU', { month: 'long', year: 'numeric' }); };
  const fmt = (n, f) => !isFinite(n) ? '–' : f === 'currency' ? '$' + Math.round(n).toLocaleString('en-AU') : f === 'percent' ? (Math.round(n * 10) / 10) + '%' : f === 'date_weeks' ? (n <= 0 ? 'Now' : n > 2600 ? 'Over 50 years' : mon(n)) : f === 'weeks' ? Math.ceil(n) + ' weeks' : (Math.round(n * 100) / 100).toLocaleString('en-AU');
  const ev = (expr, vals) => {
    const js = expr.replace(/[A-Za-z_]\w*/g, (t) => ['min', 'max', 'round', 'ceil', 'floor', 'abs'].includes(t) ? 'Math.' + t : '(' + (Number(vals[t]) || 0) + ')');
    try { return Function('"use strict";return (' + js + ')')(); } catch (e) { return NaN; }
  };
  const outs = s.outputs || [], hero = outs.find((o) => o.hero) || null, rest = outs.filter((o) => o !== hero);
  // pull linked values (e.g. weekly amount found by the tracker) unless she has typed over them since
  v.t = v.t || {};
  const linkedNote = {};
  (s.inputs || []).forEach((i) => { if (!i.from) return; const sv = S._v[i.from]; if (sv && (!v.t[i.id] || sv.t > v.t[i.id])) { v.i[i.id] = sv.val; v.t[i.id] = sv.t; linkedNote[i.id] = true; } });
  el.innerHTML = (hero ? `<div class="hero-out" aria-live="polite"><span>${esc(hero.label)}</span><b id="hv">–</b>${s.progress ? '<div id="pg"></div>' : ''}</div>` : (s.progress ? '<div id="pg"></div>' : '')) + (s.inputs || []).map((i) => { const val = esc(v.i[i.id] ?? i.default ?? ''); const lab = `<label class="f" for="c_${i.id}">${esc(i.label)}${i.unit ? ` (${esc(i.unit)})` : ''}</label>${i.hint ? `<div class="hint">${esc(i.hint)}</div>` : ''}`;
      return lab + (linkedNote[i.id] ? `<div class="linked">↻ ${esc(i.from_label || 'Filled in from another step')}</div>` : '') + (i.max != null ? `<div class="slider"><input type="range" min="${i.min ?? 0}" max="${i.max}" step="${i.step ?? 1}" value="${val}" data-r="${i.id}" aria-label="${esc(i.label)}"><input type="number" inputmode="decimal" id="c_${i.id}" value="${val}"></div>` : `<input type="number" inputmode="decimal" id="c_${i.id}" value="${val}">`); }).join('') +
    `<div class="tiles" id="outs" style="margin-top:22px"></div>` + (s.note ? `<p class="muted" style="font-size:14px">${esc(s.note)}</p>` : '') + callouts(s.callouts);
  // Typed values are kept inside the input's range (and never below zero unless the input allows it), so a stray minus or an extra zero can't break the maths.
  const clampV = (i, raw) => { let n = Number(raw); if (!isFinite(n)) n = 0; const lo = i.min != null ? Number(i.min) : (i.allow_negative ? -Infinity : 0); if (n < lo) n = lo; if (i.max != null && i.cap !== false && n > Number(i.max) * 10) n = Number(i.max) * 10; return n; };
  const vals = () => { const o = {}; (s.inputs || []).forEach((i) => o[i.id] = clampV(i, el.querySelector('#c_' + i.id).value)); return o; };
  let last = null;
  const paint = () => {
    const x = vals();
    outs.forEach((o) => { if (o.key) pub(o.key, ev(o.formula, x)); });
    (s.inputs || []).forEach((i) => { if (i.key) pub(i.key, Number(x[i.id])); });
    el.querySelector('#outs').innerHTML = rest.map((o) => `<div class="tile"><span>${esc(o.label)}</span><b>${fmt(ev(o.formula, x), o.format)}</b></div>`).join('');
    if (hero) { const n = ev(hero.formula, x), hv = el.querySelector('#hv');
      if (['currency', 'number'].includes(hero.format) && isFinite(n) && last != null && isFinite(last)) { const a = last, t0 = performance.now(); const step = (t) => { const k = Math.min(1, (t - t0) / 450); hv.textContent = fmt(a + (n - a) * (1 - Math.pow(1 - k, 3)), hero.format); if (k < 1) requestAnimationFrame(step); }; requestAnimationFrame(step); }
      else hv.textContent = fmt(n, hero.format);
      last = n; }
    if (s.progress) { const cur = ev(s.progress.value, x), goal = ev(s.progress.goal, x), pc = goal > 0 ? Math.max(0, Math.min(100, cur / goal * 100)) : 0;
      el.querySelector('#pg').innerHTML = `<div style="display:flex;justify-content:space-between;font-size:14px;margin-top:14px"><span>${esc(s.progress.label || 'Progress')}</span><strong>${Math.round(pc)}%</strong></div><div class="gauge"><i style="width:${pc}%"></i></div>`; }
  };
  (s.inputs || []).forEach((i) => { const n = el.querySelector('#c_' + i.id), r = el.querySelector(`[data-r="${i.id}"]`);
    n.oninput = (e) => { v.i[i.id] = e.target.value; v.t[i.id] = Date.now(); if (r) r.value = e.target.value; save(); paint(); };
    if (r) r.oninput = (e) => { v.i[i.id] = e.target.value; v.t[i.id] = Date.now(); n.value = e.target.value; save(); paint(); }; });
  paint();
}

function spending(s, el) {
  // Money tracker: what she actually spends per category each week, then what she could cut each one to.
  const v = st(s.id); v.w = v.w || {}; v.cap = v.cap || {}; v.cur = v.cur || 0;
  const cats = s.categories || [], weeks = Math.max(1, Math.min(8, s.weeks || 4));
  const num = (x) => Number(x) || 0;
  const avg = (ci) => { let t = 0, n = 0; for (let w = 0; w < weeks; w++) { const x = (v.w[w] || {})[ci]; if (x !== undefined && x !== '') { t += num(x); n++; } } return n ? t / n : null; };
  const paint = () => {
    const filled = Array.from({ length: weeks }, (_, w) => Object.values(v.w[w] || {}).some((x) => x !== '')).filter(Boolean).length;
    let found = 0; cats.forEach((c, ci) => { const a = avg(ci), cap = v.cap[ci]; if (a != null && cap !== undefined && cap !== '') found += Math.max(0, a - num(cap)); });
    if (filled) pub(s.publish || 'weekly_found', Math.round(found));
    el.innerHTML = `<div class="hero-out" style="position:relative;top:auto"><span>${esc(s.result_label || 'You could save each week')}</span><b>$${Math.round(found).toLocaleString('en-AU')}</b><span style="display:block;margin-top:8px;text-transform:none;letter-spacing:0;font-size:13px">${filled} of ${weeks} weeks logged${filled < weeks ? '. Keep going for a truer number.' : '.'}</span></div>
      <div class="wk-tabs">${Array.from({ length: weeks }, (_, w) => `<button data-w="${w}" class="${w === v.cur ? 'on' : ''}">Week ${w + 1}</button>`).join('')}<button data-w="sum" class="${v.cur === 'sum' ? 'on' : ''}">Your averages</button></div>
      <div id="wk"></div>` + callouts(s.callouts);
    const wk = el.querySelector('#wk');
    if (v.cur === 'sum') {
      wk.innerHTML = `<p class="muted" style="font-size:14px">Your average week, and what you could realistically cut each one to.</p><table class="sp-tbl"><thead><tr><th>Category</th><th>Average</th><th>Cut to</th></tr></thead><tbody>${cats.map((c, ci) => { const a = avg(ci); return `<tr><td>${esc(c)}</td><td>${a == null ? '–' : '$' + Math.round(a)}</td><td><input type="number" inputmode="decimal" data-cap="${ci}" value="${esc(v.cap[ci] ?? '')}" aria-label="Cut ${esc(c)} to"></td></tr>`; }).join('')}</tbody></table>`;
      wk.querySelectorAll('[data-cap]').forEach((n) => n.onchange = () => { v.cap[n.dataset.cap] = n.value; save(); paint(); });
    } else {
      const w = v.cur; v.w[w] = v.w[w] || {};
      wk.innerHTML = `<p class="muted" style="font-size:14px">Add up each category from your bank app for week ${w + 1}.</p>` + cats.map((c, ci) => `<div class="sp-row"><label for="sp${ci}">${esc(c)}</label><input type="number" inputmode="decimal" id="sp${ci}" data-c="${ci}" value="${esc(v.w[w][ci] ?? '')}" placeholder="$"></div>`).join('');
      wk.querySelectorAll('[data-c]').forEach((n) => n.onchange = () => { v.w[w][n.dataset.c] = n.value; save(); paint(); });
    }
    el.querySelectorAll('[data-w]').forEach((b) => b.onclick = () => { v.cur = b.dataset.w === 'sum' ? 'sum' : +b.dataset.w; save(); paint(); });
  };
  paint();
}

function copyAll() {
  const lines = [D.title, ''];
  D.screens.forEach((s) => {
    const v = S[s.id] || {};
    if (s.type === 'planner') (v.entries || []).forEach((e, i) => { lines.push(s.title + (v.entries.length > 1 ? ' ' + (i + 1) : '')); for (const [k, x] of Object.entries(e)) if (String(x).trim()) lines.push(k + ': ' + x); lines.push(''); });
    if (s.type === 'quiz' && v.result) lines.push(s.title + ': ' + (s.results[v.result] || {}).title, '');
    if (s.type === 'checklist') { const d = Object.values(v.c || {}).filter(Boolean).length; if (d) lines.push(s.title + ': ' + d + ' items done', ''); }
  });
  const t = lines.join('\n');
  (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(() => alertTip('Copied. Paste your answers anywhere.'), () => alertTip('Copy was blocked by this browser. Try Print instead.'));
}
function alertTip(msg) { const d = document.createElement('div'); d.className = 'tip'; d.setAttribute('role', 'status'); d.innerHTML = `<span style="flex:1">${esc(msg)}</span><button aria-label="Close">OK</button>`; d.querySelector('button').onclick = () => d.remove(); document.body.appendChild(d); setTimeout(() => d.remove(), 4000); }

function go(id) { location.hash = id ? '#' + id : '#'; }
function route() { const id = location.hash.slice(1); id ? screen(id) : home(); }
$('#back').onclick = () => go('');
window.addEventListener('hashchange', route);
route();

// Add to Home Screen tip on phones, shown once.
const standalone = matchMedia('(display-mode: standalone)').matches || navigator.standalone;
if (!standalone && window.self === window.top && /iPhone|iPad|Android/i.test(navigator.userAgent) && !S._tip) {
  const ios = /iPhone|iPad/i.test(navigator.userAgent);
  const d = document.createElement('div'); d.className = 'tip';
  d.innerHTML = `<span style="flex:1">Keep this handy: ${ios ? 'tap Share, then <b>Add to Home Screen</b>' : 'open the menu, then <b>Add to Home screen</b>'}.</span><button aria-label="Dismiss">OK</button>`;
  d.querySelector('button').onclick = () => { d.remove(); document.body.classList.remove('has-tip'); S._tip = 1; save(); };
  document.body.appendChild(d); document.body.classList.add('has-tip');
}
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js').catch(() => {});
"""


def page_html(p, c, look=None, template="classic"):
    soft = c["secondary"] + "26"
    data = json.dumps({k: v for k, v in p.items() if k != "_icon"}, ensure_ascii=False).replace("</", "<\\/")
    title = html.escape(p["title"])
    icon = p.get("_icon") or base64.b64encode(png_icon(180, c["primary"], c["background"])).decode()
    vars_ = (f":root{{--bg:{c['background']};--text:{c['text']};--primary:{c['primary']};--on-primary:{c['on_primary']};"
             f"--heading:{c['heading']};--accent:{c['accent']};--accent-text:{c['heading']};--soft:{soft};--secondary:{c['secondary']};--card:#ffffff;"
             f"--line:{c['text']}1f;--line-strong:{c['text']}40;--muted:{c['text']}b3}}")
    return f"""<!doctype html>
<html lang="en-AU"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title>
<meta name="theme-color" content="{c['primary']}">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="{html.escape(p['title'][:24])}">
<link rel="apple-touch-icon" href="data:image/png;base64,{icon}">
<link rel="manifest" href="manifest.webmanifest">
<style>{font_css(look)}{vars_}{CSS}{TEMPLATE_CSS.get(template, '')}</style>
</head><body class="t-{template}">
<div class="app"><header class="bar"><button class="back" id="back" aria-label="Back to the start">&larr; All steps</button><span class="t" id="bt"></span></header>
<main id="view"></main></div>
<script type="application/json" id="data">{data}</script>
<script>{JS}</script>
</body></html>"""


def _data_png(v):
    """The buyer's own home screen icon (a PNG data URL made by the editor), or None."""
    if isinstance(v, str) and v.startswith("data:image/png;base64,"):
        try:
            return base64.b64decode(v.split(",", 1)[1], validate=True)
        except Exception:
            return None
    return None


def build_interactive(doc):
    """Returns {filename: bytes} for the hosted bundle. index.html alone is the self-host file."""
    WARNINGS.clear()
    p = normalise(doc)
    c = palette(doc)
    template = doc.get("template") if doc.get("template") in TEMPLATE_IDS else "classic"
    own = {n: _data_png(doc.get(k)) for n, k in (("icon-192.png", "icon_192"), ("icon-512.png", "icon_512"))}
    if own["icon-192.png"]:
        p = {**p, "_icon": base64.b64encode(own["icon-192.png"]).decode()}
    index = page_html(p, c, look_for(doc), template)
    manifest = {
        "name": p["title"], "short_name": p["title"][:24], "start_url": ".", "scope": ".",
        "display": "standalone", "background_color": c["background"], "theme_color": c["primary"],
        "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}],
    }
    ver = zlib.crc32(index.encode()) & 0xFFFFFFFF
    sw = ("const C='" + p["slug"] + "-" + format(ver, "x") + "';const F=['./','index.html','manifest.webmanifest','icon-192.png','icon-512.png'];"
          "self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));"
          "self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));"
          "self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;e.respondWith(fetch(e.request).then(r=>{const c=r.clone();caches.open(C).then(x=>x.put(e.request,c));return r}).catch(()=>caches.match(e.request).then(r=>r||caches.match('index.html'))))});")
    return {
        "index.html": index.encode(),
        "manifest.webmanifest": json.dumps(manifest, indent=1).encode(),
        "sw.js": sw.encode(),
        "icon-192.png": own["icon-192.png"] or png_icon(192, c["primary"], c["background"]),
        "icon-512.png": own["icon-512.png"] or png_icon(512, c["primary"], c["background"]),
    }
