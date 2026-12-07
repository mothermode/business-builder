"""Public build status for the site: founding round phase, spots left, open dates."""
import json
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.founding import status, on_preview  # noqa: E402


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            out = status()
            if on_preview():
                out = {**out, "builds_open": True}
        except Exception as e:
            out = {"builds_open": False, "phase": "before", "error": type(e).__name__}
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "public, max-age=30")
        self.end_headers()
        self.wfile.write(data)
