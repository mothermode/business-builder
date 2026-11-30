"""Structured interactive product in, hosted bundle (zip, base64) out. index.html inside is also the self-host file."""
import base64
import io
import json
import sys
import zipfile
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine.interactive import build_interactive, WARNINGS  # noqa: E402


def bundle(doc):
    files = build_interactive(doc)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return {"zip": base64.b64encode(buf.getvalue()).decode(), "index_html": files["index.html"].decode(), "warnings": list(WARNINGS)}


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            out, code = bundle(body["doc"]), 200
        except Exception as e:
            out, code = {"error": f"{type(e).__name__}: {e}"}, 500
        data = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)
