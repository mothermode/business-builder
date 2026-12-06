"""Small Stripe and Supabase helpers shared by /api/checkout and /api/order (no SDKs)."""
import json
import os
import urllib.parse
import urllib.request

BUILD_PRICE_CENTS = 14900  # A$149, the one-off build
BUILD_NAME = "Launchwell: The Complete Business Launch System"
WEBSITE_PRICE_CENTS = 4900  # A$49, the website add-on (order bump at checkout, or later from the build page)
WEBSITE_NAME = "Your business website"
WEBSITE_DESC = "A one-page sales site in your branding, live on a free link, with a buy button to your own checkout. Your own domain is optional and paid separately."
NO_REFUND_LINE = "Every build is personalised, so there are no change-of-mind refunds. Your rights under Australian Consumer Law still apply."

SB_URL = "https://goijnhetzacyypvgsrko.supabase.co"
SB_KEY = "sb_publishable_q_YxfZAOS_Ut8ESRNiABfg_z-yzLQ1x"  # publishable key, safe to ship

ALLOWED_HOSTS = ("launchwellco.com", "www.launchwellco.com")


def base_url(host):
    """Only send buyers back to Launchwell's own domain or this project's Vercel previews."""
    host = (host or "").split(":")[0].lower()
    if host in ALLOWED_HOSTS or host == "business-builder-topaz.vercel.app" or (host.startswith("business-builder-") and host.endswith("-mothermodes-projects.vercel.app")):
        return "https://" + host
    return "https://launchwellco.com"


def stripe(method, path, params=None):
    # Previews use the test key when it exists, so no real money moves while testing.
    key = os.environ["STRIPE_SECRET_KEY"]
    if os.environ.get("VERCEL_ENV") != "production" and os.environ.get("STRIPE_SECRET_KEY_TEST"):
        key = os.environ["STRIPE_SECRET_KEY_TEST"]
    data = urllib.parse.urlencode(params or {}).encode() if method == "POST" else None
    url = "https://api.stripe.com/v1/" + path
    if method == "GET" and params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + key,
        "Content-Type": "application/x-www-form-urlencoded",
    })
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read())


def rpc(fn, args):
    req = urllib.request.Request(f"{SB_URL}/rest/v1/rpc/{fn}", data=json.dumps(args).encode(), method="POST", headers={
        "Content-Type": "application/json", "apikey": SB_KEY, "Authorization": "Bearer " + SB_KEY,
    })
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read() or b"null")
