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
SCREEN_TYPES = {"lesson", "checklist", "quiz", "planner", "tracker", "calculator", "reference"}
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
    t = s.get("type")
    if t not in SCREEN_TYPES:
        if s.get("body"):
            WARNINGS.append(f"screen {n}: unknown type {t!r} shown as a lesson")
            s = {**s, "type": "lesson"}
        else:
            WARNINGS.append(f"screen {n}: unknown type {t!r} skipped")
            return None
    s = dict(s)
    s["id"] = f"s{n}"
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
    slug = re.sub(r"[^a-z0-9]+", "-", (doc.get("title") or "product").lower()).strip("-")[:40] or "product"
    return {
        "brand": doc.get("brand", ""),
        "title": doc.get("title", "Your product"),
        "subtitle": doc.get("subtitle", ""),
        "welcome": doc.get("welcome", ""),
        "footer": doc.get("footer", ""),
        "slug": slug,
        "screens": screens,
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
body.has-tip .app{padding-bottom:140px}body{margin:0;background:var(--bg);color:var(--text);font:17px/1.6 var(--fb);min-height:100vh}
.app{max-width:640px;margin:0 auto;padding:0 20px 64px}
header.bar{position:sticky;top:0;z-index:5;background:var(--bg);display:flex;align-items:center;gap:12px;padding:14px 0;border-bottom:1px solid var(--line)}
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
@media print{header.bar,.tip,.btn,.back,.row{display:none!important}body{background:#fff}.app{max-width:none}}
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

function isDone(s) {
  const v = S[s.id] || {};
  if (s.type === 'checklist') { const n = (s.groups || []).reduce((a, g) => a + (g.items || []).length, 0); return n > 0 && Object.values(v.c || {}).filter(Boolean).length >= n; }
  if (s.type === 'quiz') return !!v.result;
  if (s.type === 'planner') return (v.entries || []).some((e) => Object.values(e).some((x) => String(x).trim()));
  return !!v.seen;
}

function home() {
  $('#back').classList.remove('on');
  $('#bt').textContent = D.brand || D.title;
  const items = D.screens.map((s, i) => `<li><button data-go="${s.id}"><span class="num ${isDone(s) ? 'done' : ''}">${isDone(s) ? '✓' : i + 1}</span><span><span class="li-t">${esc(s.title)}</span>${s.summary ? `<span class="li-s">${esc(s.summary)}</span>` : ''}</span></button></li>`).join('');
  $('#view').innerHTML = `<div class="hero"><h1>${esc(D.title)}</h1>${D.subtitle ? `<p class="muted">${esc(D.subtitle)}</p>` : ''}</div>
    ${D.welcome ? `<div class="welcome">${md(D.welcome)}</div>` : ''}<ul class="list">${items}</ul>
    <div class="row"><button class="btn ghost" id="copy">Copy my answers</button><button class="btn ghost" onclick="print()">Print</button></div>
    ${D.footer ? `<footer class="f">${md(D.footer)}</footer>` : ''}`;
  $('#copy').onclick = copyAll;
}

function screen(id) {
  const s = D.screens.find((x) => x.id === id);
  if (!s) return home();
  $('#back').classList.add('on');
  $('#bt').textContent = D.title;
  const head = `<div class="kicker">${esc(s.kicker || 'Step ' + (D.screens.indexOf(s) + 1))}</div><h2>${esc(s.title)}</h2>${s.intro ? md(s.intro) : ''}`;
  const v = $('#view');
  const R = { lesson, checklist, quiz, planner, tracker, calculator, reference }[s.type];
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

function lesson(s, el) { el.innerHTML = md(s.body) + callouts(s.callouts); }
function reference(s, el) { el.innerHTML = `<dl class="ref">${(s.items || []).map((i) => `<dt>${esc(i.term)}</dt><dd>${md(i.detail)}</dd>`).join('')}</dl>` + callouts(s.callouts); }

function checklist(s, el) {
  const v = st(s.id); v.c = v.c || {};
  const total = (s.groups || []).reduce((a, g) => a + (g.items || []).length, 0);
  const paint = () => { const d = Object.values(v.c).filter(Boolean).length; el.querySelector('.bar-p i').style.width = (total ? (d / total) * 100 : 0) + '%'; el.querySelector('.cnt').textContent = `${d} of ${total} done`; };
  el.innerHTML = `<div class="muted cnt"></div><div class="bar-p"><i></i></div>` + (s.groups || []).map((g, gi) =>
    `${g.title ? `<h3 style="margin-top:22px">${esc(g.title)}</h3>` : ''}` + (g.items || []).map((it, ii) => { const k = gi + '.' + ii; return `<label class="check ${v.c[k] ? 'on' : ''}"><input type="checkbox" data-k="${k}" ${v.c[k] ? 'checked' : ''}><span>${esc(it)}</span></label>`; }).join('')).join('') + callouts(s.callouts);
  el.querySelectorAll('input[type=checkbox]').forEach((cb) => cb.onchange = () => { v.c[cb.dataset.k] = cb.checked; cb.parentElement.classList.toggle('on', cb.checked); save(); paint(); });
  paint();
}

function quiz(s, el) {
  const v = st(s.id);
  const showResult = () => {
    const r = s.results[v.result] || {};
    el.innerHTML = `<div class="result"><div class="kicker" style="margin-top:0">Your result</div><h3>${esc(r.title)}</h3>${md(r.body)}</div><button class="btn ghost" id="again">Take it again</button>`;
    el.querySelector('#again').onclick = () => { delete v.result; v.a = []; save(); ask(0); };
  };
  const ask = (q) => {
    const Q = s.questions[q];
    el.innerHTML = `<p class="muted">Question ${q + 1} of ${s.questions.length}</p><div class="bar-p"><i style="width:${(q / s.questions.length) * 100}%"></i></div><h3>${esc(Q.q)}</h3>` +
      Q.options.map((o, oi) => `<button class="opt" data-o="${oi}">${esc(o.label)}</button>`).join('');
    el.querySelectorAll('.opt').forEach((b) => b.onclick = () => {
      v.a = v.a || []; v.a[q] = +b.dataset.o;
      if (q + 1 < s.questions.length) return ask(q + 1);
      const tally = {};
      s.questions.forEach((QQ, qi) => { const o = QQ.options[v.a[qi]]; for (const [k, n] of Object.entries((o && o.scores) || {})) tally[k] = (tally[k] || 0) + n; });
      v.result = Object.keys(s.results).sort((a, b) => (tally[b] || 0) - (tally[a] || 0))[0];
      save(); showResult();
    });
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
    v.entries.forEach((e, ei) => (s.fields || []).forEach((f, fi) => { const n = el.querySelector(`#f${ei}_${fi}`); n.oninput = n.onchange = () => { e[f.label] = n.value; save(); }; }));
    const add = el.querySelector('#add'); if (add) add.onclick = () => { v.entries.push({}); save(); paint(); };
  };
  paint();
}

function tracker(s, el) {
  const v = st(s.id); v.g = v.g || {};
  const cols = Math.max(1, Math.min(31, s.periods || 7)), lab = s.period_label || 'Day';
  el.innerHTML = (cols > 5 ? `<p class="muted" style="font-size:14px">Swipe sideways to see every ${esc(lab.toLowerCase())}.</p>` : '') + `<div class="grid-t"><table><thead><tr><th></th>${Array.from({ length: cols }, (_, i) => `<th>${esc(lab[0])}${i + 1}</th>`).join('')}</tr></thead><tbody>` +
    (s.rows || []).map((r, ri) => `<tr><td>${esc(r)}</td>${Array.from({ length: cols }, (_, ci) => `<td><input type="checkbox" aria-label="${esc(r)}, ${esc(lab)} ${ci + 1}" data-k="${ri}.${ci}" ${v.g[ri + '.' + ci] ? 'checked' : ''}></td>`).join('')}</tr>`).join('') + '</tbody></table></div>' + callouts(s.callouts);
  el.querySelectorAll('input').forEach((cb) => cb.onchange = () => { v.g[cb.dataset.k] = cb.checked; save(); });
}

function calculator(s, el) {
  const v = st(s.id); v.i = v.i || {};
  const fmt = (n, f) => !isFinite(n) ? '–' : f === 'currency' ? '$' + n.toLocaleString('en-AU', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : f === 'percent' ? (Math.round(n * 10) / 10) + '%' : (Math.round(n * 100) / 100).toLocaleString('en-AU');
  const ev = (expr, vals) => {
    const js = expr.replace(/[A-Za-z_]\w*/g, (t) => ['min', 'max', 'round', 'ceil', 'floor', 'abs'].includes(t) ? 'Math.' + t : '(' + (Number(vals[t]) || 0) + ')');
    try { return Function('"use strict";return (' + js + ')')(); } catch (e) { return NaN; }
  };
  el.innerHTML = (s.inputs || []).map((i) => `<label class="f" for="c_${i.id}">${esc(i.label)}${i.unit ? ` (${esc(i.unit)})` : ''}</label>${i.hint ? `<div class="hint">${esc(i.hint)}</div>` : ''}<input type="number" inputmode="decimal" id="c_${i.id}" value="${esc(v.i[i.id] ?? i.default ?? '')}">`).join('') +
    `<div class="result" id="outs"></div>` + callouts(s.callouts);
  const paint = () => {
    const vals = {}; (s.inputs || []).forEach((i) => vals[i.id] = el.querySelector('#c_' + i.id).value);
    el.querySelector('#outs').innerHTML = (s.outputs || []).map((o) => `<div class="out"><span>${esc(o.label)}</span><b>${fmt(ev(o.formula, vals), o.format)}${o.unit ? ' ' + esc(o.unit) : ''}</b></div>`).join('') + (s.note ? `<p class="muted" style="margin:12px 0 0;font-size:14px">${esc(s.note)}</p>` : '');
  };
  (s.inputs || []).forEach((i) => el.querySelector('#c_' + i.id).oninput = (e) => { v.i[i.id] = e.target.value; save(); paint(); });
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
if (!standalone && /iPhone|iPad|Android/i.test(navigator.userAgent) && !S._tip) {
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
    data = json.dumps(p, ensure_ascii=False).replace("</", "<\\/")
    title = html.escape(p["title"])
    icon = base64.b64encode(png_icon(180, c["primary"], c["background"])).decode()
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


def build_interactive(doc):
    """Returns {filename: bytes} for the hosted bundle. index.html alone is the self-host file."""
    WARNINGS.clear()
    p = normalise(doc)
    c = palette(doc)
    template = doc.get("template") if doc.get("template") in TEMPLATE_IDS else "classic"
    index = page_html(p, c, look_for(doc), template)
    manifest = {
        "name": p["title"], "short_name": p["title"][:24], "start_url": ".", "scope": ".",
        "display": "standalone", "background_color": c["background"], "theme_color": c["primary"],
        "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}],
    }
    sw = ("const C='" + p["slug"] + "-v1';const F=['./','index.html','manifest.webmanifest','icon-192.png','icon-512.png'];"
          "self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));"
          "self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x))))));"
          "self.addEventListener('fetch',e=>e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request))));")
    return {
        "index.html": index.encode(),
        "manifest.webmanifest": json.dumps(manifest, indent=1).encode(),
        "sw.js": sw.encode(),
        "icon-192.png": png_icon(192, c["primary"], c["background"]),
        "icon-512.png": png_icon(512, c["primary"], c["background"]),
    }
