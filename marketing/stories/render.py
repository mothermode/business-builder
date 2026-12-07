"""Launchwell story renderer (1080x1920), one set for both Instagram and TikTok stories.

    python3 render.py day.json out_dir

day.json: {"slug": "lw-0812", "frames": [ {...}, ... ]}

Frame types (key "type", default "text"):
  text    : script (outline pill), hook (list of lines, each in a champagne label box), body, small
  list    : script, hook, items (even count, short)
  proof   : script, hook, body (short), images (one or two names from proof/, e.g. ["market_notes", "market_after"]),
            labels (optional, one per image, e.g. ["Before", "After"])
  poll    : script, hook. Leaves the lower half clear for her poll sticker.
  sticker : script, hook, body, cta. Content sits high, a straight arrow ends about three quarters
            down, and the space under it is clear for her link sticker.

Look: Launchwell's bold label-box style (Montserrat ExtraBold in champagne boxes) on the cobalt
gradient, Launchwell wordmark in Gilda at the top, cream body text. Two colours only: cobalt and champagne.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
PROOF = os.path.join(HERE, "proof")
W, H = 1080, 1920
COBALT = (31, 58, 138)
DARK = (15, 29, 71)
CHAMP = (243, 230, 207)
GOLD = (217, 201, 168)

_f = {}


def font(name, size):
    k = (name, size)
    if k not in _f:
        _f[k] = ImageFont.truetype(os.path.join(FONTS, name + ".ttf"), size)
    return _f[k]


def background():
    # radial cobalt gradient with a soft champagne glow top right
    small = Image.new("RGB", (108, 192))
    px = small.load()
    for y in range(192):
        for x in range(108):
            dx, dy = (x - 54) / 70, (y - 125) / 110
            t = min((dx * dx + dy * dy) ** 0.5, 1)
            c = [int(COBALT[i] * (1 - t) + DARK[i] * t) for i in range(3)]
            gx, gy = (x - 100) / 45, (y - 10) / 45
            g = max(0, 1 - (gx * gx + gy * gy) ** 0.5) * 0.35
            px[x, y] = tuple(int(c[i] * (1 - g) + GOLD[i] * g) for i in range(3))
    return small.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(6)).convert("RGBA")


def wordmark(d):
    d.text((W / 2, 176), "Launchwell", font=font("GildaDisplay-Regular", 52), fill=CHAMP, anchor="mm")


def pill(d, label, y):
    f = font("Montserrat-ExtraBold", 30)
    label = label.upper()
    pw = d.textlength(label, font=f) + 76
    x = (W - pw) / 2
    d.rounded_rectangle((x, y, x + pw, y + 72), radius=36, outline=CHAMP, width=4)
    d.text((W / 2, y + 37), label, font=f, fill=CHAMP, anchor="mm")
    return y + 72


def hook(d, lines, y, start=92, floor=60, maxw=900):
    if not lines:
        return y
    size = start
    while size > floor and max(d.textlength(l, font=font("Montserrat-ExtraBold", size)) for l in lines) > maxw - 56:
        size -= 4
    f = font("Montserrat-ExtraBold", size)
    bh = int(size * 1.32)
    for l in lines:
        tw = d.textlength(l, font=f)
        x = (W - tw) / 2
        d.rounded_rectangle((x - 28, y, x + tw + 28, y + bh), radius=22, fill=CHAMP)
        d.text((W / 2, y + bh / 2 + 2), l, font=f, fill=COBALT, anchor="mm")
        y += bh + 10
    return y


def wrap(d, text, f, maxw):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    if len(out) > 1 and len(out[-1].split()) == 1 and len(out[-2].split()) > 2:
        prev = out[-2].split()
        out[-2] = " ".join(prev[:-1])
        out[-1] = prev[-1] + " " + out[-1]
    return out


def body(d, text, y, size=42, lh=62, maxw=880, fill=CHAMP):
    f = font("Montserrat-SemiBold", size)
    for l in wrap(d, text, f, maxw):
        d.text((W / 2, y), l, font=f, fill=fill, anchor="ma")
        y += lh
    return y


def arrow(d, y0, y1):
    d.line((W / 2, y0, W / 2, y1 - 30), fill=CHAMP, width=7)
    d.polygon([(W / 2 - 28, y1 - 40), (W / 2 + 28, y1 - 40), (W / 2, y1)], fill=CHAMP)


def phone(layer, name, cx, y, w, label=None):
    im = Image.open(os.path.join(PROOF, name + ".jpg")).convert("RGB")
    h = int(im.height * w / im.width)
    im = im.resize((w, h), Image.LANCZOS)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w, h), radius=int(w * 0.11), fill=255)
    # soft shadow
    sh = Image.new("RGBA", (w + 120, h + 120), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((60, 80, w + 60, h + 80), radius=int(w * 0.11), fill=(5, 10, 30, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(30))
    layer.alpha_composite(sh, (int(cx - w / 2 - 60), y - 60))
    layer.paste(im, (int(cx - w / 2), y), m)
    if label:
        d = ImageDraw.Draw(layer)
        f = font("Montserrat-ExtraBold", 30)
        tw = d.textlength(label.upper(), font=f)
        d.rounded_rectangle((cx - tw / 2 - 30, y - 34, cx + tw / 2 + 30, y + 30), radius=32, fill=CHAMP)
        d.text((cx, y - 1), label.upper(), font=f, fill=COBALT, anchor="mm")
    return y + h


def render(frame):
    img = background()
    wordmark(ImageDraw.Draw(img))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    kind = frame.get("type", "text")
    y = 0
    if frame.get("script"):
        y = pill(d, frame["script"], y) + 50
    lines = frame.get("hook", [])
    y = hook(d, lines, y, start=92 if kind != "proof" else 76) + 40
    top = 420
    if kind == "list":
        f, fn = font("Montserrat-SemiBold", 40), font("Montserrat-ExtraBold", 30)
        bw, x0 = 900, 90
        for i, item in enumerate(frame.get("items", []), 1):
            ls = wrap(d, item, f, bw - 170)[:2]
            bh = 118 if len(ls) == 1 else 164
            d.rounded_rectangle((x0, y, x0 + bw, y + bh), radius=26, outline=CHAMP, width=3, fill=(31, 58, 138, 150))
            cx, cy = x0 + 64, y + bh // 2
            d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=CHAMP)
            d.text((cx, cy), str(i), font=fn, fill=COBALT, anchor="mm")
            ty = cy - 26 * len(ls)
            for l in ls:
                d.text((x0 + 120, ty), l, font=f, fill=CHAMP)
                ty += 52
            y += bh + 22
        top = 400 if y > 900 else 470
    elif kind == "proof":
        if frame.get("body"):
            y = body(d, frame["body"], y, size=38, lh=54) + 50
        imgs = frame.get("images", [])
        labels = frame.get("labels", [None] * len(imgs))
        if len(imgs) == 1:
            phone(layer, imgs[0], W / 2, y, 520, labels[0])
        else:
            for i, n in enumerate(imgs[:2]):
                phone(layer, n, W / 2 + (-230 if i == 0 else 230), y, 420, labels[i])
        top = 300
    else:
        if frame.get("body"):
            y = body(d, frame["body"], y)
        if frame.get("small"):
            y = body(d, frame["small"], y + 24, size=34, lh=50, fill=GOLD)
        if kind == "sticker":
            top = 330
            if frame.get("cta"):
                y += 50
                d.text((W / 2, y), frame["cta"], font=font("GildaDisplay-Regular", 76), fill=CHAMP, anchor="ma")
                y += 110
            end = 1440 - top
            arrow(d, max(y, end - 200), end)
        elif kind == "poll":
            top = 330
        else:
            top = 420 if y > 820 else 520
    img.alpha_composite(layer.crop((0, 0, W, H - top)), (0, top))
    return img.convert("RGB")


def main(src, out):
    seq = json.load(open(src))
    os.makedirs(out, exist_ok=True)
    paths = []
    for i, fr in enumerate(seq["frames"], 1):
        p = os.path.join(out, f"{seq['slug']}-{i:02d}.jpg")
        render(fr).save(p, quality=92)
        paths.append(p)
    print("\n".join(paths))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
