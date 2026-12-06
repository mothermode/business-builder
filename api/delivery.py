"""Delivers a finished build from its private link (/b/<token>).

/b/<token>            the buyer's build page: blueprint, brand kit, sales copy, setup steps, launch plan
/b/<token>/app/       her interactive product, hosted (installable, works offline)
/b/<token>/app/<f>    the product's manifest, service worker and icons
/b/<token>/download   the product as a zip she can host anywhere (index.html works on its own)
/b/<token>/edition/print|phone   print-ready HTML for the PDF editions (the page sends it to /api/render)
/p/<product_token>/   the quick start link: just the product, nothing else, safe to give customers
/b/<token>/edit       her editor: change the words, sections, look, logo, price, sales copy, posts and emails herself
POST /api/delivery?t=<token>&f=change   a change request {part, note}
POST /api/delivery?t=<token>&f=preview&part=product|free   the product rendered with unsaved edits (not stored)
POST /api/delivery?t=<token>&f=save     save edits (reshaped onto the build by lib/editor.py; the last ten versions are kept)
POST /api/delivery?t=<token>&f=undo     back to the version before the last save
/s/<product_token>/   her website (the A$49 add-on): a one-page sales site made from the build, buy button to her own checkout
/b/<token>/site-preview   the same site for her to see first, whether or not she has bought it (not public)
/b/<token>/site-download  her website as a zip to host anywhere with her own domain (website owners only)
POST /api/delivery?t=<token>&f=site     {buy_url} her checkout link for the website's buy buttons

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
from lib.stripe_util import base_url, rpc  # noqa: E402
from engine.site import build_site, URL as SITE_URL  # noqa: E402
from lib.build_page import render  # noqa: E402
from engine.pdf import pdf_html  # noqa: E402
from lib import editor  # noqa: E402
from lib.editor_page import render as editor_render  # noqa: E402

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


SITE_README = """Your website

index.html is your whole website. Fonts, colours and styles are inside it, so it works on any host.

Put it on your own domain
1. Make a free account with a static website host (for example Netlify, Cloudflare Pages or GitHub Pages).
2. Upload this folder. Most hosts let you drag and drop it.
3. Buy your domain from any domain provider, if you haven't already. It's yours, and you pay the provider directly.
4. In your host, find the option to add a custom domain, then follow its steps to connect the domain you bought.

Changed something in your build? Download the website again from your build page and upload the new index.html.
Your buy buttons go to the checkout link you added on your build page. Payments go straight to your own account.
"""


# The public sample build (/sample): a made-up business anyone can look through. Read-only: every change is refused.
SAMPLE = "sample"


def sample_build():
    b = json.loads((ROOT / "tests" / "fixtures" / "build_example.json").read_text())
    b["_meta"] = {"product_token": SAMPLE, "website": True, "sample": True, "changes": [], "changes_left": 0, "drops": [], "extras": []}
    return b


def sample_product(b):
    return {"name": b.get("name"), "look": b.get("look"), "template": b.get("template"), "product": b.get("product"),
            "lead_magnet": b.get("lead_magnet"), "tagline": b.get("tagline"), "sales": b.get("sales"),
            "brand": {"bio": (b.get("brand") or {}).get("bio")}, "site": b.get("site")}


def page(token, b):
    return render(token, b)


class handler(BaseHTTPRequestHandler):
    def edit(self, token, f, body, part):
        b = rpc("bb_delivery", {"p_token": token})
        if not b:
            return self.send(404, json.dumps({"ok": False, "error": "This build couldn't be found."}).encode(), "application/json")
        try:
            nb = editor.apply(b, body)
        except editor.EditError as e:
            return self.send(400, json.dumps({"ok": False, "error": str(e)}).encode(), "application/json")
        if f == "preview":
            doc = editor.product_doc(nb, "free" if part == "free" else None)
            files = build_interactive(doc)
            return self.send(200, files["index.html"], "text/html; charset=utf-8", {"Cache-Control": "no-store"})
        out = rpc("bb_save_build", {"p_token": token, "p_build": nb})
        if out and out.get("ok"):
            out["build"] = nb
        else:
            out = {"ok": False, "error": "That didn't save. Try again in a minute."}
        self.send(200, json.dumps(out).encode(), "application/json", {"Cache-Control": "no-store"})

    def save_site(self, token, body):
        b = rpc("bb_delivery", {"p_token": token})
        if not b:
            return self.send(404, b'{"ok":false}', "application/json")
        url = str(body.get("buy_url") or "").strip()
        if url and ":" not in url.split("/")[0]:
            url = "https://" + url
        if url and not SITE_URL.match(url):
            return self.send(400, json.dumps({"ok": False, "error": "Paste the full link to your checkout, starting with https://"}).encode(), "application/json")
        nb = {k: v for k, v in b.items() if k != "_meta"}
        nb["site"] = {**(nb.get("site") or {}), "buy_url": url}
        out = rpc("bb_save_build", {"p_token": token, "p_build": nb})
        ok = bool(out and out.get("ok"))
        self.send(200, json.dumps({"ok": ok, "buy_url": url} if ok else {"ok": False, "error": "That didn't save. Try again in a minute."}).encode(),
                  "application/json", {"Cache-Control": "no-store"})

    def send(self, code, data, ctype, extra=None):
        extra = dict(extra or {})
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        if "Cache-Control" not in extra:
            self.send_header("Cache-Control", "private, max-age=60")
        self.send_header("X-Robots-Tag", extra.pop("X-Robots-Tag", "noindex"))
        for k, v in extra.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def free_url(self, ptok):
        return base_url(self.headers.get("Host")) + f"/p/{ptok}/free/"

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
                if not (TOKEN.match(ptok) or ptok == SAMPLE):
                    return self.send(404, b"Not found", "text/plain")
                if ptok == SAMPLE:
                    sb = sample_product(sample_build())
                    if f == "site":
                        return self.send(200, build_site(sb, self.free_url(ptok))["index.html"], "text/html; charset=utf-8")
                    if f == "free" or f.startswith("free_"):
                        return self.serve_product({**sb, "product": (sb.get("lead_magnet") or {}).get("product") or sb["product"]}, f[5:] or "app")
                    return self.serve_product(sb, f)
                if f == "site":
                    b = rpc("bb_site", {"p_token": ptok})
                    if not b:
                        return self.send(404, b"Not found", "text/plain")
                    return self.send(200, build_site(b, self.free_url(ptok))["index.html"], "text/html; charset=utf-8",
                                     {"Cache-Control": "public, max-age=60", "X-Robots-Tag": "all"})
                b = rpc("bb_product", {"p_token": ptok})
                if not b:
                    return self.send(404, b"Not found", "text/plain")
                if f == "free" or f.startswith("free_"):
                    lm = b.get("lead_magnet") or {}
                    if not lm.get("product"):
                        return self.send(404, b"Not found", "text/plain")
                    return self.serve_product({**b, "product": lm["product"]}, f[5:] or "app")
                return self.serve_product(b, f)
            if not (TOKEN.match(token) or token == SAMPLE):
                return self.send(404, b"Not found", "text/plain")
            b = sample_build() if token == SAMPLE else rpc("bb_delivery", {"p_token": token})
            if not b:
                return self.send(404, "This build isn't ready yet, or the link is wrong. Email hello@launchwellco.com.".encode(), "text/plain; charset=utf-8")
            if f == "":
                return self.send(200, page(token, b).encode(), "text/html; charset=utf-8")
            if f == "edit":
                try:
                    versions = 0 if token == SAMPLE else int(rpc("bb_versions", {"p_token": token}) or 0)
                except Exception:
                    versions = 0
                return self.send(200, editor_render(token, b, versions).encode(), "text/html; charset=utf-8", {"Cache-Control": "no-store"})
            if f in ("site_preview", "site_download"):
                m = b.get("_meta") or {}
                site = build_site(b, self.free_url(m.get("product_token")), preview=(f == "site_preview"))
                if f == "site_preview":
                    return self.send(200, site["index.html"], "text/html; charset=utf-8", {"Cache-Control": "no-store"})
                if not m.get("website"):
                    return self.send(403, "Add your website on your build page to download it.".encode(), "text/plain; charset=utf-8")
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                    z.writestr("index.html", site["index.html"])
                    z.writestr("README.txt", SITE_README)
                slug = re.sub(r"[^a-z0-9]+", "-", (b.get("name") or "website").lower()).strip("-")[:40] or "website"
                return self.send(200, buf.getvalue(), "application/zip", {"Content-Disposition": f'attachment; filename="{slug}-website.zip"'})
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
            if token == SAMPLE:
                n = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(n) or b"{}") if 0 < n <= 3_000_000 else {}
                if f == "preview":  # the editor's live preview still works on the sample, nothing is saved
                    try:
                        nb = editor.apply(sample_build(), body)
                    except editor.EditError as e:
                        return self.send(400, json.dumps({"ok": False, "error": str(e)}).encode(), "application/json")
                    doc = editor.product_doc(nb, "free" if (q.get("part") or [""])[0] == "free" else None)
                    return self.send(200, build_interactive(doc)["index.html"], "text/html; charset=utf-8", {"Cache-Control": "no-store"})
                return self.send(200, json.dumps({"ok": False, "error": "This is a sample build, so saving and changes are switched off."}).encode(), "application/json")
            if f not in ("change", "preview", "save", "undo", "site") or not TOKEN.match(token):
                return self.send(404, b'{"ok":false}', "application/json")
            n = int(self.headers.get("Content-Length") or 0)
            if n > (8000 if f == "change" else 3_000_000):
                return self.send(413, json.dumps({"ok": False, "error": "That's too much to save in one go. Try a smaller logo."}).encode(), "application/json")
            body = json.loads(self.rfile.read(n) or b"{}")
            if f in ("preview", "save"):
                return self.edit(token, f, body, (q.get("part") or ["product"])[0])
            if f == "site":
                return self.save_site(token, body)
            if f == "undo":
                out = rpc("bb_undo_build", {"p_token": token})
                if out and out.get("ok"):
                    out["build"] = {k: v for k, v in (rpc("bb_delivery", {"p_token": token}) or {}).items() if k != "_meta"}
                return self.send(200, json.dumps(out).encode(), "application/json", {"Cache-Control": "no-store"})
            out = rpc("bb_request_change", {"p_token": token, "p_part": str(body.get("part", ""))[:20], "p_note": str(body.get("note", ""))[:1500]})
            self.send(200, json.dumps(out).encode(), "application/json")
        except Exception as e:
            self.send(500, json.dumps({"ok": False, "error": type(e).__name__}).encode(), "application/json")
