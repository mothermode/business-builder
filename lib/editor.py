"""Buyer self-editing (/b/<token>/edit).

The editor sends back the editable parts of her build. Nothing is trusted: every value is merged onto
the current build by shape, so wording changes freely but ids, formulas, links and the structure the
product engine relies on can't be broken. Sections can be hidden, reordered and added (simple
lesson sections only). The hosted product, quick start link, zip and PDF editions are all rendered
from the build JSON, so one save updates all of them.
"""
import base64
import copy
import re
import uuid

from engine.interactive import LOOK_BY_ID, TEMPLATE_IDS, build_interactive

# Keys the engines or build page depend on. Their values are never taken from the editor.
LOCKED = {"type", "id", "key", "formula", "format", "publish", "url", "tone", "value", "goal", "rule_out",
          "verified", "objective", "pillar", "layout", "day", "scores", "results_key", "source", "sid", "slug"}
# Lists of plain lines she can add to and remove from.
LINE_LISTS = {"items", "points", "bullets", "on_screen", "hashtags", "who_for", "before", "after", "options", "timings"}
# Lists of small text cards she can add to and remove from, with the text keys each card may hold.
CARD_LISTS = {"cards": ("big", "title", "body"), "faq": ("q", "a"), "callouts": ("title", "body")}
EDITABLE = ("product", "sales", "content_plan", "emails", "lead_magnet")
MAX_STR = 4000
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
COLOUR_KEYS = ("primary", "secondary", "background", "accent", "text")


class EditError(ValueError):
    pass


def _s(v, n=MAX_STR):
    if not isinstance(v, str):
        raise EditError("text expected")
    return v.replace("\r\n", "\n").strip()[:n]


def _card(item, keys):
    if not isinstance(item, dict):
        return None
    out = {k: _s(item[k], 1500) for k in keys if isinstance(item.get(k), str) and item[k].strip()}
    return out or None


def merge(old, new, key=None):
    """The new value shaped exactly like the old one. Anything that doesn't fit keeps the old value."""
    if key in LOCKED or new is None:
        return old
    if isinstance(old, str):
        return _s(new) if isinstance(new, str) and new.strip() else old
    if isinstance(old, bool) or isinstance(old, (int, float)):
        return old  # numbers drive calculators and scoring; only the price is editable (handled separately)
    if isinstance(old, dict):
        if not isinstance(new, dict):
            return old
        return {k: merge(v, new.get(k), k) for k, v in old.items()}
    if isinstance(old, list):
        if not isinstance(new, list):
            return old
        if key in LINE_LISTS and all(isinstance(x, str) for x in old):
            lines = [_s(x, 600) for x in new if isinstance(x, str) and x.strip()][:60]
            return lines or old
        if key in CARD_LISTS:
            out = []
            for i, item in enumerate(new[:40]):
                if isinstance(item, dict) and isinstance(item.get("_src"), int) and 0 <= item["_src"] < len(old):
                    out.append(merge(old[item["_src"]], item, None))
                else:
                    c = _card(item, CARD_LISTS[key])
                    if c:
                        out.append(c)
            return out or old
        if len(new) != len(old):
            return old
        return [merge(o, n, key) for o, n in zip(old, new)]
    return old


def _screens(old, new):
    if not isinstance(new, list):
        return old
    out, used = [], set()
    for s in new[:40]:
        if not isinstance(s, dict):
            continue
        src = s.get("_src")
        if isinstance(src, int) and 0 <= src < len(old) and src not in used and not old[src].get("custom"):
            used.add(src)
            m = merge(old[src], {k: v for k, v in s.items() if k not in ("_src", "hidden")})
            m.pop("hidden", None)
            m["sid"] = old[src].get("sid") or f"s{src + 1}"
            if s.get("hidden"):
                m["hidden"] = True
            out.append(m)
        elif s.get("_new"):
            cards = [c for c in (_card(c, ("big", "title", "body")) for c in (s.get("cards") or [])[:20]) if c]
            title = _s(s.get("title") or "", 120)
            if not title or not (cards or (s.get("body") or "").strip()):
                continue
            sid = s.get("sid") if isinstance(s.get("sid"), str) and re.fullmatch(r"c[a-z0-9]{6,12}", s["sid"]) else "c" + uuid.uuid4().hex[:8]
            n = {"type": "lesson", "title": title, "summary": _s(s.get("summary") or "", 200), "custom": True, "sid": sid}
            if cards:
                n["cards"] = cards
            if (s.get("body") or "").strip():
                n["body"] = _s(s["body"])
            if s.get("hidden"):
                n["hidden"] = True
            out.append(n)
    # A screen the editor didn't send back is kept (hidden), never silently lost.
    for i, s in enumerate(old):
        if i not in used and not s.get("custom"):
            out.append({**s, "hidden": True})
    if not any(not s.get("hidden") for s in out):
        raise EditError("Keep at least one section showing.")
    return out


def _product(old, new):
    if not isinstance(old, dict):
        return old
    if not isinstance(new, dict):
        return old
    p = merge({k: v for k, v in old.items() if k not in ("screens", "colors", "logo", "icon_192", "icon_512", "slug")}, new)
    # Pin the storage name to the original title, so renaming never wipes what customers have saved.
    p["slug"] = old.get("slug") or (re.sub(r"[^a-z0-9]+", "-", (old.get("title") or "product").lower()).strip("-")[:40] or "product")
    p["screens"] = _screens(old.get("screens") or [], new.get("screens"))
    # Colours: her own picks on top of the look, or back to the look's own colours.
    cols = new.get("colors", old.get("colors"))
    if isinstance(cols, dict):
        cols = {k: cols[k] for k in COLOUR_KEYS if isinstance(cols.get(k), str) and HEX.match(cols[k])}
        if cols:
            p["colors"] = cols
    for k, limit in (("logo", 260_000), ("icon_192", 120_000), ("icon_512", 400_000)):
        v = new.get(k, old.get(k))
        if isinstance(v, str) and _image(v, limit, png_only=k != "logo"):
            p[k] = v
    return p


def _image(v, limit, png_only=False):
    m = re.match(r"^data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/=]+)$", v)
    if not m or len(v) > limit or (png_only and m.group(1) != "png"):
        return False
    try:
        base64.b64decode(m.group(2), validate=True)
    except Exception:
        return False
    return True


def apply(build, edits):
    """Returns the new build. Raises EditError with a plain-language message if it can't be saved."""
    if not isinstance(edits, dict):
        raise EditError("Nothing to save.")
    b = copy.deepcopy(build)
    b.pop("_meta", None)
    for k, n in (("name", 60), ("tagline", 140)):
        v = edits.get(k)
        if isinstance(v, str) and v.strip():
            b[k] = _s(v, n)
    if edits.get("look") in LOOK_BY_ID:
        b["look"] = edits["look"]
    if edits.get("template") in TEMPLATE_IDS:
        b["template"] = edits["template"]
    if "product" in edits:
        b["product"] = _product(b.get("product") or {}, edits["product"])
        if edits["product"].get("colors") is False:
            b["product"].pop("colors", None)
        if edits["product"].get("logo") is False:
            for k in ("logo", "icon_192", "icon_512"):
                b["product"].pop(k, None)
    lm = edits.get("lead_magnet")
    if isinstance(lm, dict) and isinstance(b.get("lead_magnet"), dict):
        old = b["lead_magnet"]
        nl = merge({k: v for k, v in old.items() if k != "product"}, lm)
        if isinstance(old.get("product"), dict):
            nl["product"] = _product(old["product"], lm.get("product") or {})
        b["lead_magnet"] = nl
    for k in ("sales", "content_plan", "emails"):
        if k in edits and k in b:
            b[k] = merge(b[k], edits[k], k)
    price = (edits.get("sales") or {}).get("price_aud") if isinstance(edits.get("sales"), dict) else None
    if isinstance(price, (int, float)) and 1 <= price <= 5000 and isinstance(b.get("sales"), dict):
        b["sales"]["price_aud"] = int(round(price))
    check(b)
    return b


def product_doc(b, part=None):
    src = (b.get("lead_magnet") or {}).get("product") if part == "free" else b.get("product")
    return {**(src or {}), "look": b.get("look"), "template": b.get("template"), "brand": b.get("name", "")}


def check(b):
    """The product (and the free tool) must still render before anything is saved."""
    try:
        build_interactive(product_doc(b))
        if (b.get("lead_magnet") or {}).get("product"):
            build_interactive(product_doc(b, "free"))
    except Exception as e:
        raise EditError("That change would break your product, so it wasn't saved. Undo the last change and try again.") from e
