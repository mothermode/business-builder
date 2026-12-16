"""Makes one photo for a bespoke build: POST /api/photo?ticket=<ticket> with {"prompt": "...", "aspect": "4:3"}.

Answers with the image itself (save it straight to a file). The ticket is an upload ticket from
`select business_builder.upload_ticket('<order id>', 'product')`; each ticket makes at most 16 photos.
The Kie key lives in Vercel as KIE_API_KEY and never leaves the server. KIE_IMAGE_MODEL picks the model.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.stripe_util import rpc  # noqa: E402

TICKET = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
ASPECTS = ("1:1", "4:3", "3:4", "3:2", "2:3", "16:9", "9:16", "4:5", "5:4")
KIE = "https://api.kie.ai/api/v1/jobs/"
RULES = " Photograph, natural light, realistic. No text, lettering, logos, watermarks or brand names. No recognisable real people."


def kie(path, key, body=None):
    req = urllib.request.Request(KIE + path, data=json.dumps(body).encode() if body is not None else None,
                                 method="POST" if body is not None else "GET",
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def urls(data):
    """The result links, wherever this model puts them."""
    rj = data.get("resultJson")
    if isinstance(rj, str):
        try:
            rj = json.loads(rj)
        except ValueError:
            rj = {}
    found = (rj or {}).get("resultUrls") or data.get("resultUrls") or []
    return [u for u in found if isinstance(u, str) and u.startswith("https://")]


class handler(BaseHTTPRequestHandler):
    def out(self, code, o):
        data = json.dumps(o).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        try:
            ticket = (parse_qs(urlparse(self.path).query).get("ticket") or [""])[0].lower()
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}") if 0 < n <= 8000 else {}
            prompt = " ".join(str(body.get("prompt") or "").split())[:1500]
            aspect = body.get("aspect") if body.get("aspect") in ASPECTS else "4:3"
            if not TICKET.match(ticket) or len(prompt) < 20:
                return self.out(400, {"ok": False, "error": "Needs a ticket and a prompt that describes the photo."})
            key = os.environ.get("KIE_API_KEY")
            if not key:
                return self.out(503, {"ok": False, "error": "no_key"})
            t = rpc("bb_photo_ticket", {"p_ticket": ticket})
            if not (t and t.get("ok")):
                return self.out(403, {"ok": False, "error": "That ticket has run out, isn't right, or has made its 16 photos."})
            made = kie("createTask", key, {"model": os.environ.get("KIE_IMAGE_MODEL") or "nano-banana-2",
                                           "input": {"prompt": prompt + RULES, "aspect_ratio": aspect, "resolution": "1K", "output_format": "jpg"}})
            task = (made.get("data") or {}).get("taskId")
            if not task:
                return self.out(502, {"ok": False, "error": "kie_create", "detail": str(made.get("msg") or made.get("code"))[:200]})
            deadline = time.time() + 120
            while time.time() < deadline:
                time.sleep(3)
                d = (kie("recordInfo?taskId=" + task, key).get("data") or {})
                state = str(d.get("state") or "").lower()
                if state in ("fail", "failed", "error"):
                    return self.out(502, {"ok": False, "error": "kie_failed", "detail": str(d.get("failMsg") or "")[:200]})
                got = urls(d)
                if got:
                    with urllib.request.urlopen(urllib.request.Request(got[0], headers={"User-Agent": "launchwell"}), timeout=30) as r:
                        img = r.read()
                    if len(img) < 2000 or len(img) > 9_000_000:
                        return self.out(502, {"ok": False, "error": "kie_image"})
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png" if img[:4] == b"\x89PNG" else "image/jpeg")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("X-Photo-Number", str(t.get("n")))
                    self.end_headers()
                    return self.wfile.write(img)
            self.out(504, {"ok": False, "error": "kie_slow"})
        except urllib.error.HTTPError as e:
            self.out(502, {"ok": False, "error": "kie_http", "detail": str(e.code)})
        except Exception as e:
            self.out(500, {"ok": False, "error": type(e).__name__})
