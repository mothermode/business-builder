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
from lib import custom  # noqa: E402
from lib.custom_editor_page import render as custom_editor_render  # noqa: E402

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


# Bespoke products are one self-contained file. They can't load or send anything except Google Fonts.
CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline' https://fonts.googleapis.com; "
       "font-src https://fonts.gstatic.com data:; img-src data: blob:; media-src data: blob:; connect-src 'none'; "
       "base-uri 'none'; form-action 'none'")
ENDED = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>This product has moved</title><body style="margin:0;font:17px/1.5 system-ui,sans-serif;background:#faf7f2;color:#222;display:grid;min-height:100vh;place-items:center">
<div style="max-width:420px;padding:32px;text-align:center"><h1 style="font-size:26px;margin:0 0 12px">This product has moved</h1>
<p style="margin:0">This link is no longer in use. Contact the seller you bought it from and they'll send you the new link.</p></div></body></html>"""


def soft_rpc(fn, args):
    """An rpc that answers None when the function isn't there yet or the call fails, so older builds keep working."""
    try:
        return rpc(fn, args)
    except Exception:
        return None


XPART = re.compile(r"^x:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def part_of(q, f=""):
    """Which file a request is about: the product, the free tool, or an extra product (x:<extra id>)."""
    raw = (q.get("part") or [""])[0].lower()
    return "free" if raw == "free" or f == "download_free" else raw if XPART.match(raw) else "product"


def title_of(b, part="product"):
    if part == "free":
        return (b.get("lead_magnet") or {}).get("title") or "Your free tool"
    if part.startswith("x:"):
        for e in (b.get("_meta") or {}).get("extras") or []:
            if str(e.get("id")) == part[2:]:
                return ((e.get("build") or {}).get("product") or {}).get("title") or (e.get("brief") or {}).get("name") or "Your product"
    return (b.get("product") or {}).get("title") or b.get("name") or "Your product"


def slug_of(b, part="product"):
    return re.sub(r"[^a-z0-9]+", "-", title_of(b, part).lower()).strip("-")[:40] or "product"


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

    def custom_post(self, token, f, q):
        """The bespoke product's editor: preview and save like-for-like edits to her file, undo, and set where she moved it."""
        J = lambda code, o: self.send(code, json.dumps(o).encode(), "application/json", {"Cache-Control": "no-store"})
        n = int(self.headers.get("Content-Length") or 0)
        if n > 4_400_000:
            return J(413, {"ok": False, "error": "That's too much to save in one go. Try smaller photos."})
        body = json.loads(self.rfile.read(n) or b"{}")
        part = part_of(q)
        if f == "moved":
            url = str(body.get("url") or "").strip()
            if url and "://" not in url:
                url = "https://" + url
            out = rpc("bb_set_moved", {"p_token": token, "p_part": part, "p_url": url})
            if not (out and out.get("ok")):
                out = {"ok": False, "error": "Paste the full address your product now lives at, starting with https://"}
            return J(200, out)
        if f == "cundo":
            return J(200, rpc("bb_undo_file", {"p_token": token, "p_part": part}))
        cf = rpc("bb_file", {"p_token": token, "p_part": part})
        if not cf:
            return J(404, {"ok": False, "error": "This product couldn't be found."})
        try:
            doc = custom.apply(cf["html"], body.get("edits") or {})
        except custom.EditError as e:
            return J(400, {"ok": False, "error": str(e)})
        if f == "cpreview":
            return self.send(200, doc.encode(), "text/html; charset=utf-8", {"Cache-Control": "no-store"})
        out = rpc("bb_save_file", {"p_token": token, "p_part": part, "p_html": doc})
        if not (out and out.get("ok")):
            out = {"ok": False, "error": "That didn't save. Try again in a minute."}
        J(200, out)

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
                part = "free" if (f == "free" or f.startswith("free_")) else "product"
                st = soft_rpc("bb_starter", {"p_token": ptok, "p_part": part})
                if st:
                    if st.get("state") == "moved":
                        return self.send(302, b"", "text/plain", {"Location": st["url"], "Cache-Control": "no-store"})
                    if st.get("state") != "live":
                        return self.send(410, ENDED.encode(), "text/html; charset=utf-8", {"Cache-Control": "no-store"})
                    if f not in ("app", "", "index.html", "free", "free_", "free_index.html"):
                        return self.send(404, b"Not found", "text/plain")
                    return self.send(200, st["html"].encode(), "text/html; charset=utf-8",
                                     {"Content-Security-Policy": CSP, "Cache-Control": "public, max-age=60"})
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
            part = part_of(q, f)
            cf = None if token == SAMPLE else soft_rpc("bb_file", {"p_token": token, "p_part": part})
            if f == "":
                if cf:
                    free = soft_rpc("bb_file", {"p_token": token, "p_part": "free"})
                    b["_meta"]["handover"] = {"starter_until": cf.get("starter_until"), "moved_url": cf.get("moved_url") or "", "free": bool(free)}
                return self.send(200, page(token, b).encode(), "text/html; charset=utf-8", {"Cache-Control": "no-store"} if cf else None)
            if cf:
                if f in ("app", "index.html"):
                    return self.send(200, cf["html"].encode(), "text/html; charset=utf-8", {"Content-Security-Policy": CSP, "Cache-Control": "no-store"})
                if f in ("download", "download_free"):
                    return self.send(200, cf["html"].encode(), "text/html; charset=utf-8",
                                     {"Content-Disposition": 'attachment; filename="index.html"', "Cache-Control": "no-store"})  # hosts serve index.html at the address itself
                if f == "edit" and (q.get("part") or [""])[0] != "build":
                    free = part == "free" or (part == "product" and bool(soft_rpc("bb_file", {"p_token": token, "p_part": "free"})))
                    return self.send(200, custom_editor_render(token, title_of(b, part), part, custom.fields(cf["html"]), int(cf.get("versions") or 0), free).encode(),
                                     "text/html; charset=utf-8", {"Cache-Control": "no-store"})
                if f == "photo":
                    uri = custom.photo(cf["html"], (q.get("id") or [""])[0])
                    m = re.match(r"data:(image/[a-z]+);base64,(.*)$", uri or "", re.S)
                    if not m:
                        return self.send(404, b"Not found", "text/plain")
                    import base64
                    return self.send(200, base64.b64decode(m.group(2)), m.group(1), {"Cache-Control": "no-store"})
                if f in ("print", "phone", "manifest.webmanifest", "sw.js", "icon-192.png", "icon-512.png"):
                    return self.send(404, b"Not found", "text/plain")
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
            if f in ("cpreview", "csave", "cundo", "moved") and TOKEN.match(token):
                return self.custom_post(token, f, q)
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
