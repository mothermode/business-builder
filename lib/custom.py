"""Bespoke products: one self-contained HTML file per product, designed for that business alone.

The file is the product. It is what the buyer downloads and hosts, what the starter link serves, and what the
editor changes. Nothing here knows what any product looks like. The editor finds four kinds of thing in any file:

  wording   every piece of text in the page                                     t:<n>
  data      every value in <script type="application/json" id="lw-content">    d:/path/to/value
  photos    every <img src="data:image/..."> and every photo held in the data   i:<n>  or  d:/path
  colours   every hex colour set as a variable in the first :root { } block    c:--name

An edit only ever swaps one value for another of the same kind, escaped, so the page's structure and scripts
can't be changed from the editor. For anything bigger, the buyer has the file.
"""
import html as _html
import json
import math
import re

MAX_FILE = 4_000_000
MAX_PHOTO = 700_000
TOKEN = re.compile(
    r"<!--.*?-->|<script\b.*?</script\s*>|<style\b.*?</style\s*>|<textarea\b.*?</textarea\s*>"
    r"|<[a-zA-Z/!?][^>\"']*(?:(?:\"[^\"]*\"|'[^']*')[^>\"']*)*>|[^<]+|<",
    re.S | re.I)
DATA_OPEN = re.compile(r"<script\b[^>]*\bid=[\"']lw-content[\"'][^>]*>", re.I)
IMG_SRC = re.compile(r"(\bsrc\s*=\s*)([\"'])(data:image/[^\"']*)\2", re.I)
PHOTO = re.compile(r"^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/]+=*$")
HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
ROOT = re.compile(r":root\s*\{([^}]*)\}")
VAR = re.compile(r"(--[a-zA-Z0-9_-]+)(\s*:\s*)(#[0-9a-fA-F]{3,8})\b")
HAS_WORD = re.compile(r"[^\W_]", re.U)


class EditError(Exception):
    pass


def tokens(doc):
    return TOKEN.findall(doc)


def _is_data(tok):
    return bool(DATA_OPEN.match(tok))


def _data(tok):
    m = DATA_OPEN.match(tok)
    body = tok[m.end():tok.lower().rindex("</script")]
    return json.loads(body)


def _data_token(content):
    body = json.dumps(content, ensure_ascii=False, separators=(",", ":"))
    body = body.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return '<script type="application/json" id="lw-content">' + body + "</script>"


def content(doc):
    for t in tokens(doc):
        if _is_data(t):
            return _data(t)
    return None


def _human(key):
    words = str(key).strip("_").replace("_", " ").replace("-", " ").split()
    return (" ".join(words).capitalize() if words else str(key))


def _item_name(v, i):
    if isinstance(v, dict):
        for k in ("name", "title", "label", "term", "when", "q"):
            if isinstance(v.get(k), str) and v[k].strip() and not v[k].startswith("data:"):
                return v[k].strip()[:40]
    return str(i + 1)


def _leaves(node, path, label):
    """Every editable value in the data. Keys that start with an underscore, and keys called id, are the page's own wiring."""
    if isinstance(node, dict):
        for k, v in node.items():
            if str(k).startswith("_") or k in ("id", "key"):
                continue
            name = v.get('name') if isinstance(v, dict) else None
            yield from _leaves(v, path + [k], label + [name[:40] if isinstance(name, str) and name.strip() else _human(k)])
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _leaves(v, path + [i], label + [_item_name(v, i)])
    elif isinstance(node, bool) or node is None:
        return
    elif isinstance(node, (int, float, str)):
        yield path, label, node


def _pointer(path):
    return "d:" + "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in path)


def _kind(v):
    if isinstance(v, (int, float)):
        return "number"
    if v.startswith("data:image/"):
        return "photo"
    if HEX.match(v):
        return "colour"
    return "long" if len(v) > 70 else "text"


def fields(doc):
    """The editor's list: [{id, kind, group, label, value}] in page order. Photos carry no value (they're fetched by id)."""
    out, n_text, n_img, seen_style, in_title = [], 0, 0, False, False
    for tok in tokens(doc):
        low = tok[:10].lower()
        if _is_data(tok):
            for path, label, v in _leaves(_data(tok), [], []):
                kind = _kind(v)
                out.append({"id": _pointer(path), "kind": kind, "group": label[0] if len(label) > 1 else "Details",
                            "label": " › ".join(label[1:] if len(label) > 1 else label), "value": "" if kind == "photo" else v})
        elif low.startswith("<style"):
            if not seen_style:
                seen_style = True
                m = ROOT.search(tok)
                for name, _, val in VAR.findall(m.group(1) if m else ""):
                    out.append({"id": "c:" + name, "kind": "colour", "group": "Colours", "label": _human(name.strip("-")), "value": val})
        elif low.startswith("<title"):
            in_title = True
        elif low.startswith("</title"):
            in_title = False
        elif low.startswith("<img"):
            if IMG_SRC.search(tok):
                alt = re.search(r"\balt\s*=\s*([\"'])(.*?)\1", tok, re.S)
                out.append({"id": f"i:{n_img}", "kind": "photo", "group": "Photos",
                            "label": _html.unescape(alt.group(2))[:60] if alt and alt.group(2).strip() else f"Photo {n_img + 1}", "value": ""})
                n_img += 1
        elif not tok.startswith("<") or tok == "<":
            if HAS_WORD.search(_html.unescape(tok)):
                text = " ".join(_html.unescape(tok).split())
                out.append({"id": f"t:{n_text}", "kind": "long" if len(text) > 70 else "text", "group": "Wording",
                            "label": "Browser tab name" if in_title else "", "value": text})
                n_text += 1
    return out


def photo(doc, fid):
    """The data URI behind a photo field, for the editor to show."""
    n_img = 0
    for tok in tokens(doc):
        if _is_data(tok) and fid.startswith("d:"):
            try:
                v = _get(_data(tok), _path(fid))
            except (KeyError, IndexError, ValueError, TypeError):
                return None
            return v if isinstance(v, str) and v.startswith("data:image/") else None
        if tok[:4].lower() == "<img":
            m = IMG_SRC.search(tok)
            if m:
                if fid == f"i:{n_img}":
                    return m.group(3)
                n_img += 1
    return None


def _path(fid):
    return [p.replace("~1", "/").replace("~0", "~") for p in fid[2:].split("/")[1:]]


def _get(node, path):
    for p in path:
        node = node[int(p)] if isinstance(node, list) else node[p]
    return node


def _set(node, path, value):
    for p in path[:-1]:
        node = node[int(p)] if isinstance(node, list) else node[p]
    last = path[-1]
    if isinstance(node, list):
        node[int(last)] = value
    else:
        node[last] = value


def _clean_text(v, limit=4000):
    if not isinstance(v, str):
        raise EditError("That wording didn't come through as text.")
    v = "".join(c for c in v if c == "\n" or ord(c) >= 32).strip()
    if len(v) > limit:
        raise EditError("That's too long for one piece of wording. Shorten it and save again.")
    return v


def _clean_photo(v):
    if not isinstance(v, str) or len(v) > MAX_PHOTO or not PHOTO.match(v):
        raise EditError("That photo couldn't be used. Choose a JPG or PNG and try again.")
    return v


def _clean_colour(v):
    if not isinstance(v, str) or not HEX.match(v.strip()):
        raise EditError("Colours need to be a hex code, like #2F5D50.")
    return v.strip()


def _clean_number(v, was):
    try:
        n = float(v)
    except (TypeError, ValueError):
        raise EditError("One of the numbers isn't a number.")
    if not math.isfinite(n) or abs(n) > 1e9:
        raise EditError("One of the numbers is out of range.")
    return int(n) if isinstance(was, int) and n == int(n) else n


def apply(doc, edits):
    """Return the file with each {field id: new value} applied. Raises EditError on anything that isn't a like-for-like swap."""
    if not isinstance(edits, dict) or len(edits) > 3000:
        raise EditError("Those changes didn't come through. Refresh the page and try again.")
    left = dict(edits)
    out, n_text, n_img, seen_style = [], 0, 0, False
    for tok in tokens(doc):
        low = tok[:10].lower()
        if _is_data(tok):
            mine = {k: left.pop(k) for k in [k for k in left if k.startswith("d:")]}
            if mine:
                data = _data(tok)
                ok = {_pointer(p): v for p, _, v in _leaves(data, [], [])}
                for fid, new in mine.items():
                    if fid not in ok:
                        raise EditError("One of those fields isn't in this product any more. Refresh the page and try again.")
                    was = ok[fid]
                    kind = _kind(was)
                    new = (_clean_number(new, was) if kind == "number" else _clean_photo(new) if kind == "photo"
                           else _clean_colour(new) if kind == "colour" else _clean_text(new))
                    _set(data, _path(fid), new)
                tok = _data_token(data)
        elif low.startswith("<style") and not seen_style:
            seen_style = True
            m = ROOT.search(tok)
            if m:
                def swap(v):
                    fid = "c:" + v.group(1)
                    return v.group(1) + v.group(2) + _clean_colour(left.pop(fid)) if fid in left else v.group(0)
                tok = tok[:m.start(1)] + VAR.sub(swap, m.group(1)) + tok[m.end(1):]
        elif low.startswith("<img") and IMG_SRC.search(tok):
            fid = f"i:{n_img}"
            if fid in left:
                new = _clean_photo(left.pop(fid))
                tok = IMG_SRC.sub(lambda m: m.group(1) + '"' + new + '"', tok, count=1)
            n_img += 1
        elif (not tok.startswith("<") or tok == "<") and HAS_WORD.search(_html.unescape(tok)):
            fid = f"t:{n_text}"
            if fid in left:
                new = " ".join(_clean_text(left.pop(fid), 2000).split())
                lead, tail = tok[:len(tok) - len(tok.lstrip())], tok[len(tok.rstrip()):]
                tok = lead + _html.escape(new, quote=False) + tail
            n_text += 1
        out.append(tok)
    if left:
        raise EditError("One of those fields isn't in this product any more. Refresh the page and try again.")
    doc = "".join(out)
    if len(doc.encode()) > MAX_FILE:
        raise EditError("The product is too big to save with those photos. Use smaller photos and try again.")
    return doc


# ---- checks the build task runs before a bespoke product is uploaded -------------------------------------------------

ALLOWED_REMOTE = ("https://fonts.googleapis.com", "https://fonts.gstatic.com")
REMOTE = re.compile(r"""(?:src|href|action|poster|data)\s*=\s*["']\s*((?:https?:)?//[^"']+)|url\(\s*["']?((?:https?:)?//[^"')]+)""", re.I)
LOCAL = re.compile(r"""(?:src|poster)\s*=\s*["']\s*(?!data:|#|blob:|about:)([^"'\s>]+)""", re.I)
CALLS_OUT = re.compile(r"\b(fetch\s*\(|XMLHttpRequest|sendBeacon|WebSocket\s*\(|EventSource\s*\(|importScripts|document\.cookie)")
BANNED = re.compile(r"launchwell|\bclaude\b|chatgpt|anthropic|openai", re.I)


def check(doc):
    """Problems that stop a bespoke product being uploaded. An empty list means it can go."""
    p = []
    size = len(doc.encode())
    if not doc.lstrip().lower().startswith("<!doctype html"):
        p.append("The file must start with <!doctype html>.")
    if size > 3_000_000:
        p.append(f"The file is {size // 1000} KB. Keep it under 3,000 KB (resize photos to 900px wide, JPEG quality about 74).")
    if "name=\"viewport\"" not in doc and "name='viewport'" not in doc:
        p.append("Add the viewport meta tag so it fits a phone.")
    if not re.search(r"<title>[^<]{3,}</title>", doc, re.I):
        p.append("Give the page a <title>.")
    toks = tokens(doc)
    if "".join(toks) != doc:
        p.append("The file couldn't be read cleanly (check for a stray < or an unclosed tag).")
    blocks = [t for t in toks if _is_data(t)]
    data = None
    if len(blocks) != 1:
        p.append('Put the product\'s content in exactly one <script type="application/json" id="lw-content"> block.')
    else:
        try:
            data = _data(blocks[0])
            if not isinstance(data, dict) or not data:
                p.append("lw-content must be a JSON object with the product's content in it.")
        except ValueError as e:
            p.append(f"lw-content isn't valid JSON: {e}")
    code = "".join(t for t in toks if t[:7].lower() == "<script" and not _is_data(t))
    if re.search(r"<script\b[^>]*\bsrc\s*=", doc, re.I):
        p.append("No external scripts. All JavaScript goes inside the file.")
    for m in REMOTE.finditer(doc):
        url = m.group(1) or m.group(2)
        url = "https:" + url if url.startswith("//") else url
        if not re.match(r"https://fonts\.(googleapis|gstatic)\.com(/|$)", url) and not re.search(r"<a\b[^>]*$", doc[max(0, m.start() - 400):m.start()], re.I | re.S):
            p.append(f"Remote file not allowed: {url[:80]}. Photos are built in as data URIs; only Google Fonts may load from outside.")
    for m in LOCAL.finditer(doc):
        if not m.group(1).startswith(("http", "//", "${", "'", '"', "+")):
            p.append(f"File reference won't work in a single file: {m.group(1)[:60]}. Build photos in as data URIs.")
    if CALLS_OUT.search(code):
        p.append("The product must not send or fetch anything (no fetch, XMLHttpRequest, sendBeacon, WebSocket, cookies). It runs entirely on the customer's phone.")
    if "lw-content" not in code:
        p.append("The page's script must read its content from the lw-content block, so the editor's changes show up.")
    if "localStorage" not in code:
        p.append("Save the customer's progress with localStorage (wrapped in try/catch) so it's there when they come back.")
    fs = fields(doc) if data is not None else []
    words = [f for f in fs if f["group"] == "Wording"]
    values = [f for f in fs if f["id"].startswith("d:")]
    if not any(f["id"].startswith("c:") for f in fs):
        p.append("Set the colours as hex variables in a :root { } block in the first <style>, so the buyer can change them.")
    if data is not None and len(values) < 12:
        p.append("Almost nothing is in lw-content. Names, prices, amounts, steps and every line the script writes belong there, not in the JavaScript.")
    for f in words + values:
        v = f["value"]
        if isinstance(v, str):
            if "\u2014" in v or "\u2013" in v:
                p.append(f"No en or em dashes: “{v[:50]}”")
            if BANNED.search(v):
                p.append(f"Don't mention the tools that made it: “{v[:50]}”")
    quoted = re.findall(r"""(?:textContent|innerHTML|innerText)\s*\+?=\s*(["'`])((?:(?!\1).){25,})\1""", code)
    for _, s in quoted[:5]:
        if "${" not in s and "<" not in s:
            p.append(f"This line is written by the script, so the buyer can't edit it. Move it into lw-content: “{s[:50]}”")
    return p
