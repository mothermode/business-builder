"""Confirms a finished checkout with Stripe and records the paid order. Called by /welcome."""
import json
import re
import sys
import urllib.error
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.stripe_util import BUILD_PRICE_CENTS, WEBSITE_PRICE_CENTS, rpc, stripe  # noqa: E402

SESSION = re.compile(r"^cs_(test|live)_[A-Za-z0-9]{10,200}$")


def run(session_id):
    if not SESSION.match(session_id or ""):
        return 400, {"error": "Missing order reference."}
    try:
        s = stripe("GET", f"checkout/sessions/{session_id}")
    except urllib.error.HTTPError:
        return 404, {"error": "Order not found."}
    if s.get("payment_status") != "paid":
        return 402, {"paid": False}
    meta = s.get("metadata") or {}
    details = s.get("customer_details") or {}
    email = details.get("email") or s.get("customer_email") or ""
    name = details.get("name") or ""
    # The website bump counts only if Stripe charged for both the build and the website.
    website = meta.get("website") == "yes" and int(s.get("amount_total") or 0) >= BUILD_PRICE_CENTS + WEBSITE_PRICE_CENTS
    args = {
        "p_session_id": session_id, "p_livemode": bool(s.get("livemode")), "p_product": meta.get("product", "build"),
        "p_amount": int(s.get("amount_total") or 0), "p_email": email, "p_name": name,
        "p_lead_id": meta.get("lead_id") or None, "p_agreed": meta.get("agreed_no_refunds") == "yes",
        "p_direction": int(meta["direction"]) if meta.get("direction") in ("0", "1", "2") else None,
    }
    if website:
        args["p_website"] = True
    try:
        rpc("bb_record_order", args)
        saved = True
    except Exception:
        saved = False  # Stripe still holds the order; it can be recorded again on refresh
    return 200, {"paid": True, "email": email, "first_name": (name.split(" ")[0] if name else ""), "test": not s.get("livemode"), "saved": saved, "website": website}


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            sid = (parse_qs(urlparse(self.path).query).get("session_id") or [""])[0]
            code, out = run(sid)
        except Exception as e:
            code, out = 500, {"error": type(e).__name__}
        data = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)
