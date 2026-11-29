"""Health check: confirms the OpenAI key is set (never shows it) and that PDF rendering works here."""
import json
import os
from http.server import BaseHTTPRequestHandler


def check_pdf():
    try:
        from weasyprint import HTML
        pdf = HTML(string="<p style='font-family:sans-serif'>Test</p>").write_pdf()
        return {"ok": True, "bytes": len(pdf)}
    except Exception as e:  # report the reason so we can choose a different renderer if needed
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"}


def check_openai():
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key:
        return {"key_present": False}
    import urllib.request
    req = urllib.request.Request("https://api.openai.com/v1/models", headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read())
            ids = sorted(m["id"] for m in data.get("data", []) if m["id"].startswith(("gpt", "o")))
            return {"key_present": True, "api_reachable": r.status == 200, "models": ids}
    except Exception as e:
        return {"key_present": True, "api_reachable": False, "error": f"{type(e).__name__}: {str(e)[:200]}"}


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"openai": check_openai(), "pdf": check_pdf()}, indent=2).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)
