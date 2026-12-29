"""Founding round state, worked out from pipeline/config.json and live paid orders.
phase: closed (config "builds_closed", wins over everything), before (not open yet), open (founding spots on sale, no closing date unless closes_at is set), full (sold out), all (open to everyone)."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

_CFG = json.loads((Path(__file__).resolve().parent.parent / "pipeline" / "config.json").read_text())


def _ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def status():
    f = _CFG.get("founding") or {}
    now = datetime.now(timezone.utc)
    if _CFG.get("builds_closed"):
        return {"builds_open": False, "phase": "closed"}
    if _CFG.get("builds_open"):
        return {"builds_open": True, "phase": "all"}
    if not f:
        return {"builds_open": False, "phase": "before"}
    opens, spots = _ts(f["opens_at"]), int(f.get("spots", 10))
    closes = _ts(f["closes_at"]) if f.get("closes_at") else None
    out = {"opens_at": f["opens_at"], "closes_at": f.get("closes_at"), "spots": spots, "open_all_at": f.get("open_all_at")}
    if f.get("open_all_at") and now >= _ts(f["open_all_at"]):
        return {**out, "builds_open": True, "phase": "all"}
    if now < opens:
        return {**out, "builds_open": False, "phase": "before", "spots_left": spots}
    taken = 0
    try:
        from lib.stripe_util import rpc
        taken = int(rpc("bb_founding_taken", {"p_since": f["opens_at"]}) or 0)
    except Exception:
        taken = 0
    left = max(spots - taken, 0)
    if (closes is None or now < closes) and left > 0:
        return {**out, "builds_open": True, "phase": "open", "spots_left": left}
    return {**out, "builds_open": False, "phase": "full", "spots_left": left}


def on_preview():
    return os.environ.get("VERCEL_ENV") == "preview"
