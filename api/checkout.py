"""Starts a Stripe Checkout for the A$149 build, plus the A$49 website when the buyer ticks the order bump.
Prices live here on the server, never in the browser."""
import json
import re
import sys
import urllib.error
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.stripe_util import BUILD_NAME, BUILD_PRICE_CENTS, NO_REFUND_LINE, WEBSITE_DESC, WEBSITE_NAME, WEBSITE_PRICE_CENTS, base_url, stripe  # noqa: E402
import os  # noqa: E402

_CFG = json.loads((Path(__file__).resolve().parent.parent / "pipeline" / "config.json").read_text())
from lib.founding import status as build_status  # noqa: E402
# Builds can be bought while the founding round is open, or once builds open to everyone. Previews stay testable.

UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def run(body, host):
    if os.environ.get("VERCEL_ENV") != "preview":
        st = build_status()
        if not st.get("builds_open"):
            msg = "The founding round is full. Builds open to everyone on 1 January." if st.get("phase") == "full" else "Founding builds open Monday 14 December at 9am (AEDT)."
            return 403, {"error": msg}
    if body.get("agree") is not True:
        return 400, {"error": "Please tick the box to confirm you understand there are no change-of-mind refunds."}
    lead = str(body.get("lead") or "").lower()
    lead = lead if UUID.match(lead) else ""
    email = str(body.get("email") or "").strip()[:200]
    base = base_url(host)
    params = {
        "mode": "payment",
        "line_items[0][quantity]": "1",
        "line_items[0][price_data][currency]": "aud",
        "line_items[0][price_data][unit_amount]": str(BUILD_PRICE_CENTS),
        "line_items[0][price_data][product_data][name]": BUILD_NAME,
        "line_items[0][price_data][product_data][description]": "Personalised business blueprint, brand kit, first product, sales copy, setup steps and launch plan.",
        "success_url": base + "/studio?session_id={CHECKOUT_SESSION_ID}",
        "cancel_url": base + "/checkout" + (f"?lead={lead}" if lead else ""),
        "billing_address_collection": "auto",
        "custom_text[submit][message]": NO_REFUND_LINE,
        "metadata[product]": "build",
        "metadata[agreed_no_refunds]": "yes",
        "payment_intent_data[metadata][product]": "build",
    }
    if body.get("website") is True:
        params.update({
            "line_items[1][quantity]": "1",
            "line_items[1][price_data][currency]": "aud",
            "line_items[1][price_data][unit_amount]": str(WEBSITE_PRICE_CENTS),
            "line_items[1][price_data][product_data][name]": WEBSITE_NAME,
            "line_items[1][price_data][product_data][description]": WEBSITE_DESC,
            "metadata[website]": "yes",
        })
    direction = str(body.get("direction") or "")
    if direction in ("0", "1", "2"):
        params["metadata[direction]"] = direction
    if lead:
        params["client_reference_id"] = lead
        params["metadata[lead_id]"] = lead
    if re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        params["customer_email"] = email
    try:
        s = stripe("POST", "checkout/sessions", params)
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get("error", {}).get("message", "")
        except Exception:
            msg = ""
        return 502, {"error": "Checkout could not start. Please try again.", "detail": msg[:200]}
    return 200, {"url": s["url"]}


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            code, out = (413, {"error": "Too large."}) if length > 4000 else run(json.loads(self.rfile.read(length) or b"{}"), self.headers.get("Host"))
        except Exception as e:
            code, out = 500, {"error": type(e).__name__}
        data = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)
