"""Membership (A$27 a month) and extras (another product for the same business) for a delivered build.

Everything is keyed by the build's private token (/b/<token>). Stripe is the source of truth for whether
a membership is live; every check asks Stripe and writes the answer back to Supabase.

POST ?f=join     {t}                     start a Stripe subscription checkout
GET  ?f=confirm  &t=&s=<session>         after checkout: record the membership
GET  ?f=check    &t=                     current membership state, refreshed from Stripe
POST ?f=cancel   {t}  /  ?f=resume {t}   stop or keep the renewal (members keep access to the period end)
POST ?f=extra    {t, name, note, period} checkout for an extra product, member price if the membership is live
GET  ?f=extra_confirm &t=&s=<session>    after checkout: record the extra for the build task (also used by the task to verify)
POST ?f=website  {t, agree}              checkout for the A$49 website, for buyers who skipped the order bump
GET  ?f=website_confirm &t=&s=<session>  after checkout: switch the website on (also used by the task to verify)
"""
import json
import re
import sys
import urllib.error
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.stripe_util import WEBSITE_DESC, WEBSITE_NAME, WEBSITE_PRICE_CENTS, base_url, rpc, stripe  # noqa: E402

TOKEN = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
SESSION = re.compile(r"^cs_(test|live)_[A-Za-z0-9]{10,200}$")
MEMBER_CENTS = 2700
EXTRA_CENTS = 7900
EXTRA_MEMBER_CENTS = 4900
LIVE = ("active", "trialing", "past_due")


def iso(ts):
    return datetime.fromtimestamp(int(ts), timezone.utc).isoformat() if ts else None


def period_end(sub):
    end = sub.get("current_period_end")
    if not end:
        items = (sub.get("items") or {}).get("data") or []
        end = items[0].get("current_period_end") if items else None
    return iso(end)


def err_msg(e):
    try:
        return json.loads(e.read()).get("error", {}).get("message", "")[:200]
    except Exception:
        return ""


def delivered(t):
    return bool(TOKEN.match(t or "")) and rpc("bb_delivery", {"p_token": t}) is not None


def state(t):
    """Ask Stripe about this build's latest membership and store the answer."""
    sub_id = rpc("bb_member_sub", {"p_token": t})
    if not sub_id:
        return {"member": False}
    try:
        sub = stripe("GET", f"subscriptions/{sub_id}")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            rpc("bb_member_set", {"p_token": t, "p_sub": sub_id, "p_status": "invalid", "p_period_end": None, "p_cancel": False})
            return {"member": False}
        raise
    status, until, cancelling = sub.get("status", ""), period_end(sub), bool(sub.get("cancel_at_period_end"))
    rpc("bb_member_set", {"p_token": t, "p_sub": sub_id, "p_status": status, "p_period_end": until, "p_cancel": cancelling})
    return {"member": status in LIVE, "status": status, "until": until, "cancelling": cancelling, "_sub": sub_id}


def public(s):
    return {k: v for k, v in s.items() if not k.startswith("_")}


def checkout(params):
    try:
        return 200, {"url": stripe("POST", "checkout/sessions", params)["url"]}
    except urllib.error.HTTPError as e:
        return 502, {"error": "Checkout could not start. Please try again.", "detail": err_msg(e)}


def join(body, host):
    t = str(body.get("t") or "")
    if not delivered(t):
        return 404, {"error": "Build not found."}
    if state(t).get("member"):
        return 409, {"error": "You're already a member."}
    base = base_url(host)
    return checkout({
        "mode": "subscription",
        "line_items[0][quantity]": "1",
        "line_items[0][price_data][currency]": "aud",
        "line_items[0][price_data][unit_amount]": str(MEMBER_CENTS),
        "line_items[0][price_data][recurring][interval]": "month",
        "line_items[0][price_data][product_data][name]": "Launchwell membership",
        "success_url": f"{base}/b/{t}?joined={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{base}/b/{t}#member",
        "custom_text[submit][message]": "A$27 a month. Cancel any time from your build page and keep everything you've already received.",
        "metadata[kind]": "membership", "metadata[token]": t,
        "subscription_data[metadata][kind]": "membership", "subscription_data[metadata][token]": t,
    })


def confirm(t, s):
    if not (TOKEN.match(t) and SESSION.match(s)):
        return 400, {"error": "Missing reference."}
    try:
        cs = stripe("GET", f"checkout/sessions/{s}")
    except urllib.error.HTTPError:
        return 404, {"error": "Checkout not found."}
    meta = cs.get("metadata") or {}
    if cs.get("mode") != "subscription" or meta.get("token") != t or cs.get("status") != "complete" or not cs.get("subscription"):
        return 402, {"member": False}
    sub = stripe("GET", f"subscriptions/{cs['subscription']}")
    email = (cs.get("customer_details") or {}).get("email") or ""
    rpc("bb_member_join", {"p_token": t, "p_session_id": s, "p_sub": sub["id"], "p_customer": sub.get("customer") or "", "p_email": email,
                           "p_status": sub.get("status"), "p_period_end": period_end(sub), "p_cancel": bool(sub.get("cancel_at_period_end")),
                           "p_livemode": bool(cs.get("livemode"))})
    return 200, public(state(t))


def renewal(body, stop):
    t = str(body.get("t") or "")
    if not TOKEN.match(t):
        return 400, {"error": "Missing reference."}
    st = state(t)
    if not st.get("member"):
        return 404, {"error": "No live membership on this build."}
    try:
        stripe("POST", f"subscriptions/{st['_sub']}", {"cancel_at_period_end": "true" if stop else "false"})
    except urllib.error.HTTPError as e:
        return 502, {"error": "That didn't go through. Please try again.", "detail": err_msg(e)}
    return 200, public(state(t))


def extra(body, host):
    t = str(body.get("t") or "")
    if not delivered(t):
        return 404, {"error": "Build not found."}
    name = re.sub(r"\s+", " ", str(body.get("name") or "")).strip()[:120]
    note = str(body.get("note") or "").strip()[:480]
    if len(name) < 3:
        return 400, {"error": "Give the product a name or a few words about it."}
    if body.get("agree") is not True:
        return 400, {"error": "Please tick the box to confirm you understand there are no change-of-mind refunds."}
    member = bool(state(t).get("member"))
    cents = EXTRA_MEMBER_CENTS if member else EXTRA_CENTS
    base = base_url(host)
    return checkout({
        "mode": "payment",
        "line_items[0][quantity]": "1",
        "line_items[0][price_data][currency]": "aud",
        "line_items[0][price_data][unit_amount]": str(cents),
        "line_items[0][price_data][product_data][name]": "Launchwell extra product" + (" (member price)" if member else ""),
        "line_items[0][price_data][product_data][description]": name,
        "success_url": f"{base}/b/{t}?extra={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{base}/b/{t}#member",
        "custom_text[submit][message]": "Every extra is personalised, so there are no change-of-mind refunds. Your rights under Australian Consumer Law still apply.",
        "metadata[kind]": "extra", "metadata[token]": t, "metadata[member]": "yes" if member else "no",
        "metadata[name]": name, "metadata[note]": note, "metadata[period]": str(body.get("period") or "")[:7],
        "metadata[agreed_no_refunds]": "yes",
        "payment_intent_data[metadata][kind]": "extra",
    })


def extra_confirm(t, s):
    if not (TOKEN.match(t) and SESSION.match(s)):
        return 400, {"error": "Missing reference."}
    try:
        cs = stripe("GET", f"checkout/sessions/{s}")
    except urllib.error.HTTPError:
        return 404, {"error": "Checkout not found."}
    meta = cs.get("metadata") or {}
    if meta.get("kind") != "extra" or meta.get("token") != t or cs.get("payment_status") != "paid":
        return 402, {"paid": False}
    brief = {"name": meta.get("name", ""), "note": meta.get("note", ""), "period": meta.get("period", "")}
    rpc("bb_extra_record", {"p_token": t, "p_session_id": s, "p_amount": int(cs.get("amount_total") or 0),
                            "p_member": meta.get("member") == "yes", "p_livemode": bool(cs.get("livemode")), "p_brief": brief})
    return 200, {"paid": True, "amount": int(cs.get("amount_total") or 0), "brief": brief, "test": not cs.get("livemode")}


def website(body, host):
    t = str(body.get("t") or "")
    b = rpc("bb_delivery", {"p_token": t}) if TOKEN.match(t) else None
    if not b:
        return 404, {"error": "Build not found."}
    if (b.get("_meta") or {}).get("website"):
        return 409, {"error": "Your website is already switched on."}
    if body.get("agree") is not True:
        return 400, {"error": "Please tick the box to confirm you understand there are no change-of-mind refunds."}
    base = base_url(host)
    return checkout({
        "mode": "payment",
        "line_items[0][quantity]": "1",
        "line_items[0][price_data][currency]": "aud",
        "line_items[0][price_data][unit_amount]": str(WEBSITE_PRICE_CENTS),
        "line_items[0][price_data][product_data][name]": WEBSITE_NAME,
        "line_items[0][price_data][product_data][description]": WEBSITE_DESC,
        "success_url": f"{base}/b/{t}?website={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{base}/b/{t}#website",
        "custom_text[submit][message]": "Your website is made from your build, so there are no change-of-mind refunds. Your rights under Australian Consumer Law still apply.",
        "metadata[kind]": "website", "metadata[token]": t, "metadata[agreed_no_refunds]": "yes",
        "payment_intent_data[metadata][kind]": "website",
    })


def website_confirm(t, s):
    if not (TOKEN.match(t) and SESSION.match(s)):
        return 400, {"error": "Missing reference."}
    try:
        cs = stripe("GET", f"checkout/sessions/{s}")
    except urllib.error.HTTPError:
        return 404, {"error": "Checkout not found."}
    meta = cs.get("metadata") or {}
    paid = cs.get("payment_status") == "paid" and int(cs.get("amount_total") or 0) >= WEBSITE_PRICE_CENTS
    # Bought on its own from the build page, or as the order bump on the build checkout.
    own = meta.get("kind") == "website" and meta.get("token") == t
    bump = meta.get("website") == "yes" and meta.get("product") == "build"
    if not (paid and (own or bump)):
        return 402, {"paid": False}
    if own:
        rpc("bb_website_unlock", {"p_token": t, "p_session_id": s})
    return 200, {"paid": True, "test": not cs.get("livemode")}


class handler(BaseHTTPRequestHandler):
    def reply(self, code, out):
        data = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Robots-Tag", "noindex")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        f, t, s = q.get("f", ""), q.get("t", ""), q.get("s", "")
        try:
            if f == "check":
                code, out = (200, public(state(t))) if TOKEN.match(t) else (400, {"error": "Missing reference."})
            elif f == "confirm":
                code, out = confirm(t, s)
            elif f == "extra_confirm":
                code, out = extra_confirm(t, s)
            elif f == "website_confirm":
                code, out = website_confirm(t, s)
            else:
                code, out = 404, {"error": "Unknown."}
        except Exception as e:
            code, out = 500, {"error": type(e).__name__}
        self.reply(code, out)

    def do_POST(self):
        f = (parse_qs(urlparse(self.path).query).get("f") or [""])[0]
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 4000:
                return self.reply(413, {"error": "Too large."})
            body = json.loads(self.rfile.read(length) or b"{}")
            host = self.headers.get("Host")
            code, out = {"join": lambda: join(body, host), "cancel": lambda: renewal(body, True),
                         "resume": lambda: renewal(body, False), "extra": lambda: extra(body, host),
                         "website": lambda: website(body, host)}.get(f, lambda: (404, {"error": "Unknown."}))()
        except Exception as e:
            code, out = 500, {"error": type(e).__name__}
        self.reply(code, out)
