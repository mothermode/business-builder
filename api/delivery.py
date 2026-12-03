"""Delivers a finished build from its private link (/b/<token>).

/b/<token>            the buyer's build page: blueprint, brand kit, sales copy, setup steps, launch plan
/b/<token>/app/       her interactive product, hosted (installable, works offline)
/b/<token>/app/<f>    the product's manifest, service worker and icons
/b/<token>/download   the product as a zip she can host anywhere (index.html works on its own)
/b/<token>/edition/print|phone   print-ready HTML for the PDF editions (the page sends it to /api/render)
/p/<product_token>/   the quick start link: just the product, nothing else, safe to give customers
POST /api/delivery?t=<token>&f=change   a change request {part, note}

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
from lib.build_page import render  # noqa: E402
from engine.pdf import pdf_html  # noqa: E402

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
    return render(token, b)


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

    def serve_product(self, b, f):
        files = build_interactive(product_doc(b))
        name = "index.html" if f in ("app", "index.html", "") else f
        types = {"index.html": "text/html; charset=utf-8", "manifest.webmanifest": "application/manifest+json", "sw.js": "text/javascript", "icon-192.png": "image/png", "icon-512.png": "image/png"}
        if name not in files:
            return self.send(404, b"Not found", "text/plain")
        self.send(200, files[name], types[name])

    def do_GET(self):
        try:
            q = parse_qs(urlparse(self.path).query)
            token, f = (q.get("t") or [""])[0].lower(), (q.get("f") or [""])[0]
            ptok = (q.get("p") or [""])[0].lower()
            if ptok:
                if not TOKEN.match(ptok):
                    return self.send(404, b"Not found", "text/plain")
                b = rpc("bb_product", {"p_token": ptok})
                if not b:
                    return self.send(404, b"Not found", "text/plain")
                if f == "free" or f.startswith("free_"):
                    lm = b.get("lead_magnet") or {}
                    if not lm.get("product"):
                        return self.send(404, b"Not found", "text/plain")
                    return self.serve_product({**b, "product": lm["product"]}, f[5:] or "app")
                return self.serve_product(b, f)
            if not TOKEN.match(token):
                return self.send(404, b"Not found", "text/plain")
            b = rpc("bb_delivery", {"p_token": token})
            if not b:
                return self.send(404, "This build isn't ready yet, or the link is wrong. Email hello@launchwellco.com.".encode(), "text/plain; charset=utf-8")
            if f == "":
                return self.send(200, page(token, b).encode(), "text/html; charset=utf-8")
            if f in ("print", "phone"):
                return self.send(200, pdf_html(product_doc(b), f).encode(), "text/html; charset=utf-8")
            if f == "download":
                files = build_interactive(product_doc(b))
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                    for n, d in files.items():
                        z.writestr(n, d)
                slug = re.sub(r"[^a-z0-9]+", "-", (b.get("product") or {}).get("title", "product").lower()).strip("-")[:40] or "product"
                return self.send(200, buf.getvalue(), "application/zip", {"Content-Disposition": f'attachment; filename="{slug}.zip"'})
            return self.serve_product(b, f)
        except Exception as e:
            self.send(500, f"Error: {type(e).__name__}".encode(), "text/plain")

    def do_POST(self):
        try:
            q = parse_qs(urlparse(self.path).query)
            token, f = (q.get("t") or [""])[0].lower(), (q.get("f") or [""])[0]
            if f != "change" or not TOKEN.match(token):
                return self.send(404, b'{"ok":false}', "application/json")
            n = min(int(self.headers.get("Content-Length") or 0), 8000)
            body = json.loads(self.rfile.read(n) or b"{}")
            out = rpc("bb_request_change", {"p_token": token, "p_part": str(body.get("part", ""))[:20], "p_note": str(body.get("note", ""))[:1500]})
            self.send(200, json.dumps(out).encode(), "application/json")
        except Exception as e:
            self.send(500, json.dumps({"ok": False, "error": type(e).__name__}).encode(), "application/json")
