"""The build task uploads a bespoke product file here: PUT /api/upload?ticket=<ticket> with the HTML as the body.

A ticket comes from `select business_builder.upload_ticket('<order id>', 'product' | 'free')` (SQL only), lasts 45 minutes
and is tied to one order and one part. The file is checked first (lib/custom.py check): nothing is stored until it passes.
"""
import json
import re
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib import custom  # noqa: E402
from lib.stripe_util import rpc  # noqa: E402

TICKET = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


class handler(BaseHTTPRequestHandler):
    def out(self, code, o):
        data = json.dumps(o).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_PUT(self):
        try:
            ticket = (parse_qs(urlparse(self.path).query).get("ticket") or [""])[0].lower()
            n = int(self.headers.get("Content-Length") or 0)
            if not TICKET.match(ticket) or not 500 <= n <= 4_000_000:
                return self.out(400, {"ok": False, "error": "Needs a ticket and a file between 500 bytes and 4 MB."})
            try:
                doc = self.rfile.read(n).decode("utf-8")
            except UnicodeDecodeError:
                return self.out(400, {"ok": False, "error": "The file must be UTF-8."})
            problems = custom.check(doc)
            if problems:
                return self.out(422, {"ok": False, "problems": problems})
            res = rpc("bb_upload_file", {"p_ticket": ticket, "p_html": doc})
            if not (res and res.get("ok")):
                return self.out(403, {"ok": False, "error": "That ticket has run out or isn't right. Ask for a new one."})
            self.out(200, {**res, "fields": len(custom.fields(doc))})
        except Exception as e:
            self.out(500, {"ok": False, "error": type(e).__name__})

    do_POST = do_PUT
