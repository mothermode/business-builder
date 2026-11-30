"""Structured product content in, print-ready HTML out."""
import json
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine.build import build, WARNINGS  # noqa: E402


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            html = build(body["doc"], body.get("style", "earthy"), body.get("edition", "a4"))
            out = {"html": html, "warnings": list(WARNINGS)}
            code = 200
        except Exception as e:
            out, code = {"error": f"{type(e).__name__}: {e}"}, 500
        data = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)
