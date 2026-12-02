"""Delivers a finished build from its private link (/b/<token>).

/b/<token>            the buyer's build page: blueprint, brand kit, sales copy, setup steps, launch plan
/b/<token>/app/       her interactive product, hosted (installable, works offline)
/b/<token>/app/<f>    the product's manifest, service worker and icons
/b/<token>/download   the product as a zip she can host anywhere (index.html works on its own)

The build JSON is written to the order by the build task; this endpoint only reads it.
"""
import html
import io
import json
import re
import sys
import zipfile
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine.interactive import build_interactive, LOOKS, LOOK_BY_ID, palette  # noqa: E402
from lib.stripe_util import rpc  # noqa: E402

TOKEN = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
GF = {"Fraunces": "Fraunces:wght@600", "Cormorant Garamond": "Cormorant+Garamond:wght@600", "Bricolage Grotesque": "Bricolage+Grotesque:wght@700",
      "DM Serif Display": "DM+Serif+Display", "Libre Baskerville": "Libre+Baskerville:wght@400;700", "Lora": "Lora:wght@600",
      "Manrope": "Manrope:wght@400;700", "Nunito": "Nunito:wght@400;700", "Outfit": "Outfit:wght@400;600", "DM Sans": "DM+Sans:wght@400;600"}


def esc(s):
    return html.escape(str(s or ""), quote=True)


def md(t):
    out = []
    for b in str(t or "").strip().split("\n\n"):
        b = b.strip()
        if not b:
            continue
        inl = lambda x: re.sub(r"\*(.+?)\*", r"<em>\1</em>", re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(x)))
        lines = b.splitlines()
        if b.startswith("### "):
            out.append(f"<h4>{inl(b[4:])}</h4>")
        elif all(l.strip().startswith("- ") for l in lines):
            out.append("<ul>" + "".join(f"<li>{inl(l.strip()[2:])}</li>" for l in lines) + "</ul>")
        elif all(re.match(r"^\d+[.)] ", l.strip()) for l in lines):
            out.append("<ol>" + "".join(f"<li>{inl(re.sub(r'^\d+[.)] ', '', l.strip()))}</li>" for l in lines) + "</ol>")
        else:
            out.append("<p>" + "<br>".join(inl(l) for l in lines) + "</p>")
    return "".join(out)


def product_doc(b):
    return {**(b.get("product") or {}), "look": b.get("look"), "template": b.get("template"), "brand": b.get("name", "")}


def copy_block(text):
    return f'<div class="cp"><pre>{esc(text)}</pre><button class="cpb" type="button">Copy</button></div>'


def page(token, b):
    look = LOOK_BY_ID.get(b.get("look")) or LOOKS["looks"][0]
    c = palette({"look": look["id"]})
    fh, fb = LOOKS["fonts"][look["heading"]]["family"], LOOKS["fonts"][look["body"]]["family"]
    fams = "&".join("family=" + GF[f] for f in dict.fromkeys([fh, fb]) if f in GF)
    name, product = b.get("name", "Your business"), b.get("product") or {}
    brand = b.get("brand") or {}
    sales = b.get("sales") or {}
    secs = []
    secs.append(("start", "Start here", f"""
      <p class="lead">Everything for <strong>{esc(name)}</strong> is on this page. Bookmark it: it's yours to keep.</p>
      <div class="cards">
        <a class="card" href="/b/{token}/app/" target="_blank" rel="noopener"><span class="k">Your product</span><b>{esc(product.get('title'))}</b><span>Open it, try it on your phone, then sell it.</span></a>
        <a class="card" href="/b/{token}/download"><span class="k">Download</span><b>Your product files</b><span>A zip you can upload to your own site or shop. index.html works on its own.</span></a>
        <a class="card" href="#launch"><span class="k">Next 14 days</span><b>Your launch plan</b><span>One small job a day.</span></a>
      </div>"""))
    secs.append(("blueprint", "Your business blueprint", "".join(f"<h3>{esc(s.get('title'))}</h3>{md(s.get('body'))}" for s in b.get("blueprint") or [])))
    sw = "".join(f'<div class="sw"><i style="background:{esc(v)}"></i><span>{esc(k.title())}<br><code>{esc(v)}</code></span></div>' for k, v in (look.get("colors") or {}).items())
    posts = "".join(f"<li>{esc(p)}</li>" for p in brand.get("post_ideas") or [])
    secs.append(("brand", "Your brand kit", f"""
      <div class="logo">{esc(name)}</div><p class="tag">{esc(b.get('tagline'))}</p>
      <h3>Colours</h3><div class="sws">{sw}</div>
      <h3>Fonts</h3><p><span style="font-family:var(--fh);font-size:26px">{esc(fh)}</span> for headings, <span style="font-family:var(--fb)">{esc(fb)}</span> for everything else. Both are free on Google Fonts and in Canva.</p>
      {f'<h3>How you sound</h3>{md(brand.get("voice"))}' if brand.get('voice') else ''}
      {f'<h3>Your bio</h3>{copy_block(brand.get("bio"))}' if brand.get('bio') else ''}
      {f'<h3>Your first posts</h3><ol>{posts}</ol>' if posts else ''}"""))
    faq = "".join(f"<h4>{esc(f.get('q'))}</h4>{md(f.get('a'))}" for f in sales.get("faq") or [])
    full = "\n\n".join(x for x in [sales.get("headline"), sales.get("subheadline"), sales.get("body")] if x)
    secs.append(("sales", "Your sales copy", f"""
      {f'<p class="lead">Suggested price: <strong>A${esc(sales.get("price_aud"))}</strong></p>' if sales.get('price_aud') else ''}
      <div class="sales"><h3 class="big">{esc(sales.get('headline'))}</h3><p class="lead">{esc(sales.get('subheadline'))}</p>{md(sales.get('body'))}
      {('<ul>' + ''.join(f'<li>{esc(x)}</li>' for x in sales.get('bullets') or []) + '</ul>') if sales.get('bullets') else ''}{faq}</div>
      <h3>Copy it all</h3>{copy_block(full)}"""))
    secs.append(("setup", "Set it up and start selling", "".join(f"<h3>{n}. {esc(s.get('title'))}</h3>{md(s.get('body'))}" for n, s in enumerate(b.get("setup") or [], 1))))
    secs.append(("launch", "Your 14-day launch plan", "".join(f'<div class="day"><span class="dn">Day {esc(d.get("day"))}</span><div><b>{esc(d.get("title"))}</b>{md(d.get("body"))}</div></div>' for d in b.get("launch_plan") or [])))
    nav = "".join(f'<a href="#{i}">{esc(t)}</a>' for i, t, _ in secs)
    body = "".join(f'<section id="{i}"><h2>{esc(t)}</h2>{h}</section>' for i, t, h in secs)
    return f"""<!doctype html><html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>{esc(name)} | Your Launchwell build</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{fams}&display=swap">
<style>
:root{{--p:{c['primary']};--bg:{c['background']};--t:{c['text']};--a:{c['accent']};--s:{c['secondary']};--on:{c['on_primary']};--fh:'{fh}',Georgia,serif;--fb:'{fb}',system-ui,sans-serif}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--t);font:17px/1.65 var(--fb)}}
header{{background:var(--p);color:var(--on);padding:28px 22px 0}}header .in{{max-width:860px;margin:0 auto}}
header small{{letter-spacing:.16em;text-transform:uppercase;font-size:12px;opacity:.85}}header h1{{font-family:var(--fh);font-weight:600;font-size:clamp(34px,6vw,54px);line-height:1.05;margin:6px 0 4px}}
header p{{margin:0 0 18px;opacity:.9}}nav{{display:flex;gap:6px;overflow-x:auto;padding-bottom:12px}}nav a{{color:var(--on);text-decoration:none;white-space:nowrap;font-size:14px;border:1px solid color-mix(in srgb,var(--on) 40%,transparent);border-radius:999px;padding:6px 14px}}
main{{max-width:860px;margin:0 auto;padding:10px 22px 80px}}section{{padding:34px 0;border-bottom:1px solid color-mix(in srgb,var(--t) 15%,transparent)}}
h2{{font-family:var(--fh);font-weight:600;font-size:34px;line-height:1.1;color:var(--p);margin:0 0 16px}}h3{{font-family:var(--fh);font-weight:600;font-size:22px;margin:26px 0 8px;color:var(--p)}}h3.big{{font-size:30px;margin-top:0}}h4{{margin:18px 0 4px}}
.lead{{font-size:19px}}.cards{{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}}
.card{{display:flex;flex-direction:column;gap:4px;background:#fff;border-radius:18px;padding:18px;text-decoration:none;color:inherit;border:2px solid transparent}}.card:hover{{border-color:var(--p)}}
.card .k{{font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:var(--a)}}.card b{{font-family:var(--fh);font-size:21px;color:var(--p)}}
.logo{{font-family:var(--fh);font-size:clamp(40px,8vw,64px);color:var(--p);line-height:1}}.tag{{font-size:19px;margin:6px 0 0}}
.sws{{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:12px}}.sw{{display:flex;gap:10px;align-items:center}}.sw i{{width:48px;height:48px;border-radius:12px;border:1px solid #0001;flex:none}}code{{font-size:13px}}
.sales{{background:#fff;border-radius:18px;padding:22px}}.cp{{position:relative;background:#fff;border-radius:14px;padding:16px 16px 52px}}.cp pre{{white-space:pre-wrap;font:15px/1.6 var(--fb);margin:0;max-height:260px;overflow:auto}}
.cpb{{position:absolute;right:12px;bottom:12px;background:var(--p);color:var(--on);border:0;border-radius:999px;padding:8px 16px;font:inherit;font-size:14px;cursor:pointer}}
.day{{display:flex;gap:16px;padding:14px 0;border-top:1px solid color-mix(in srgb,var(--t) 12%,transparent)}}.dn{{flex:none;width:64px;font-family:var(--fh);color:var(--a);font-size:18px}}.day p{{margin:4px 0}}
footer{{max-width:860px;margin:0 auto;padding:0 22px 40px;font-size:14px;opacity:.75}}
</style></head><body>
<header><div class="in"><small>Your Launchwell build</small><h1>{esc(name)}</h1><p>{esc(b.get('tagline'))}</p><nav>{nav}</nav></div></header>
<main>{body}</main>
<footer>Built with Launchwell. Your business, brand and product are yours to use, change and sell. Questions: hello@launchwellco.com</footer>
<script>document.querySelectorAll('.cpb').forEach(b=>b.onclick=()=>{{navigator.clipboard.writeText(b.previousElementSibling.textContent).then(()=>{{b.textContent='Copied';setTimeout(()=>b.textContent='Copy',1500)}})}})</script>
</body></html>"""


class handler(BaseHTTPRequestHandler):
    def send(self, code, data, ctype, extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "private, max-age=60")
        self.send_header("X-Robots-Tag", "noindex")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        try:
            q = parse_qs(urlparse(self.path).query)
            token, f = (q.get("t") or [""])[0].lower(), (q.get("f") or [""])[0]
            if not TOKEN.match(token):
                return self.send(404, b"Not found", "text/plain")
            b = rpc("bb_delivery", {"p_token": token})
            if not b:
                return self.send(404, "This build isn't ready yet, or the link is wrong. Email hello@launchwellco.com.".encode(), "text/plain; charset=utf-8")
            if f == "":
                return self.send(200, page(token, b).encode(), "text/html; charset=utf-8")
            files = build_interactive(product_doc(b))
            if f == "download":
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                    for n, d in files.items():
                        z.writestr(n, d)
                slug = re.sub(r"[^a-z0-9]+", "-", (b.get("product") or {}).get("title", "product").lower()).strip("-")[:40] or "product"
                return self.send(200, buf.getvalue(), "application/zip", {"Content-Disposition": f'attachment; filename="{slug}.zip"'})
            name = "index.html" if f in ("app", "index.html") else f
            types = {"index.html": "text/html; charset=utf-8", "manifest.webmanifest": "application/manifest+json", "sw.js": "text/javascript", "icon-192.png": "image/png", "icon-512.png": "image/png"}
            if name not in files:
                return self.send(404, b"Not found", "text/plain")
            self.send(200, files[name], types[name])
        except Exception as e:
            self.send(500, f"Error: {type(e).__name__}".encode(), "text/plain")
