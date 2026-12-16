"""Runs the delivery and upload routes locally with a stand-in for the database, to test bespoke products.

python3 tests/local_server.py [port]   then open http://localhost:8799/b/<TOKEN>
Nothing here touches Supabase. The stand-in follows supabase/012_bespoke_products.sql.
"""
import datetime as dt
import json
import re
import sys
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lib import stripe_util  # noqa: E402

TOKEN, PTOKEN, TICKET = "11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222", "33333333-3333-4333-8333-333333333333"
BUILD = json.loads((ROOT / "tests/fixtures/build_example.json").read_text())
BUILD["product"]["title"] = "Dinner Sorted"
S = {"files": {"product": (ROOT / "samples/bespoke/dinner-sorted.html").read_text()}, "versions": {"product": [], "free": []},
     "until": dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=60), "moved": {}}


def rpc(fn, a):
    part = a.get("p_part", "product")
    tok = a.get("p_token")
    if fn == "bb_delivery":
        return {**BUILD, "_meta": {"product_token": PTOKEN, "changes": [], "changes_left": 3, "drops": [], "extras": [], "website": False}} if tok == TOKEN else None
    if fn == "bb_versions":
        return 0
    if fn == "bb_product":
        return {k: BUILD.get(k) for k in ("name", "look", "template", "product", "lead_magnet")} if tok == PTOKEN else None
    if fn == "bb_file":
        if tok != TOKEN or part not in S["files"]:
            return None
        return {"html": S["files"][part], "starter_until": S["until"].isoformat(), "moved_url": S["moved"].get("product"), "product_token": PTOKEN, "versions": len(S["versions"][part])}
    if fn == "bb_starter":
        if tok != PTOKEN or part not in S["files"]:
            return None
        if S["moved"].get(part):
            return {"state": "moved", "url": S["moved"][part]}
        if dt.datetime.now(dt.timezone.utc) > S["until"]:
            return {"state": "ended"}
        return {"state": "live", "html": S["files"][part]}
    if fn == "bb_save_file":
        S["versions"][part] = (S["versions"][part] + [S["files"][part]])[-5:]
        S["files"][part] = a["p_html"]
        return {"ok": True, "versions": len(S["versions"][part])}
    if fn == "bb_undo_file":
        if not S["versions"][part]:
            return {"ok": False, "error": "nothing"}
        S["files"][part] = S["versions"][part].pop()
        return {"ok": True, "versions": len(S["versions"][part])}
    if fn == "bb_set_moved":
        url = a.get("p_url") or ""
        if url and (not re.match(r"^https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/\S*)?$", url) or "launchwellco.com" in url):
            return {"ok": False, "error": "url"}
        S["moved"][part] = url
        return {"ok": True, "url": url}
    if fn == "bb_upload_file":
        if a.get("p_ticket") != TICKET:
            return {"ok": False, "error": "ticket"}
        S["files"]["free"] = a["p_html"]
        return {"ok": True, "part": "free", "bytes": len(a["p_html"])}
    raise RuntimeError("no stand-in for " + fn)


stripe_util.rpc = rpc
import importlib.util  # noqa: E402


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "api" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


delivery, upload = load("delivery"), load("upload")
REWRITES = [(re.compile("^" + re.sub(r":(\w+)", r"(?P<\1>[^/]+)", r["source"]) + "$"), r["destination"])
            for r in json.loads((ROOT / "vercel.json").read_text())["rewrites"]]


class H(delivery.handler):
    def route(self, method):
        u = urlparse(self.path)
        if u.path == "/_test":  # test controls: /_test?until=-1 (days from now)
            S["until"] = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=float(u.query.split("=")[1]))
            return self.send(200, b"ok", "text/plain")
        if u.path.startswith("/api/upload"):
            return getattr(upload.handler, "do_PUT")(self)
        for rx, dest in REWRITES:
            m = rx.match(u.path)
            if m:
                for k, v in m.groupdict().items():
                    dest = dest.replace(":" + k, v)
                self.path = dest + ("&" + u.query if u.query else "")
                break
        getattr(delivery.handler, "do_" + method)(self)

    out = upload.handler.out

    def do_GET(self):
        self.route("GET")

    def do_POST(self):
        self.route("POST")

    def do_PUT(self):
        self.route("PUT")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8799
    print(f"http://localhost:{port}/b/{TOKEN}")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
