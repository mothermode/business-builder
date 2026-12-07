"""Launchwell feed carousel renderer (1080x1350, Instagram 4:5), in the bold label-box look.

    python3 carousel.py posts.json out_dir

posts.json: [{"slug": "lw-f01", "slides": [ {...}, ... ]}, ...]

Slide types (key "type", default "text"):
  text  : script (outline pill), hook (lines in champagne boxes), big (bool, giant hook), body, small
  list  : script, hook, items (even count)
  proof : script, hook, body, images [notes, after] from stories/proof, labels
  cta   : script, hook, body, cta (big Gilda line), small
Content is centred vertically under the wordmark. Two colours only: cobalt and champagne.
"""
import json
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "stories"))
import render as R  # noqa: E402

R.W, R.H = 1080, 1350
W, H = R.W, R.H
TOP, BOTTOM = 190, 1290


def draw_content(slide):
    layer = Image.new("RGBA", (W, 2400), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    kind = slide.get("type", "text")
    y = 0
    if slide.get("script"):
        y = R.pill(d, slide["script"], y) + 44
    if slide.get("hook"):
        start = 118 if slide.get("big") else (86 if kind in ("proof", "list") else 100)
        y = R.hook(d, slide["hook"], y, start=start, floor=56, maxw=960) + 36
    if kind == "list":
        f, fn = R.font("Montserrat-SemiBold", 40), R.font("Montserrat-ExtraBold", 30)
        bw, x0 = 920, 80
        for i, item in enumerate(slide.get("items", []), 1):
            ls = R.wrap(d, item, f, bw - 170)[:2]
            bh = 116 if len(ls) == 1 else 162
            d.rounded_rectangle((x0, y, x0 + bw, y + bh), radius=26, outline=R.CHAMP, width=3, fill=(31, 58, 138, 150))
            cx, cy = x0 + 64, y + bh // 2
            d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=R.CHAMP)
            d.text((cx, cy), str(i), font=fn, fill=R.COBALT, anchor="mm")
            ty = cy - 26 * len(ls)
            for l in ls:
                d.text((x0 + 120, ty), l, font=f, fill=R.CHAMP)
                ty += 52
            y += bh + 20
    elif kind == "proof":
        if slide.get("body"):
            y = R.body(d, slide["body"], y, size=36, lh=50) + 54
        imgs = slide.get("images", [])
        labels = slide.get("labels", ["Before", "After"])
        bottom = y
        for i, n in enumerate(imgs[:2]):
            bottom = max(bottom, R.phone(layer, n, W / 2 + (-205 if i == 0 else 205), y, 340, labels[i] if i < len(labels) else None))
        y = bottom + 10
    else:
        if slide.get("body"):
            y = R.body(d, slide["body"], y, size=42, lh=60, maxw=900)
        if kind == "cta" and slide.get("cta"):
            y += 40
            d.text((W / 2, y), slide["cta"], font=R.font("GildaDisplay-Regular", 84), fill=R.CHAMP, anchor="ma")
            y += 120
        if slide.get("small"):
            y = R.body(d, slide["small"], y + 20, size=34, lh=48, fill=R.GOLD)
    return layer, y


def render(slide, n=None, total=None):
    img = R.background()
    d = ImageDraw.Draw(img)
    d.text((W / 2, 104), "Launchwell", font=R.font("GildaDisplay-Regular", 46), fill=R.CHAMP, anchor="mm")
    layer, h = draw_content(slide)
    room = BOTTOM - TOP
    if h > room:
        raise ValueError(f"slide too tall ({h}px > {room}px): {slide.get('hook')}")
    oy = TOP + (room - h) // 2
    img.alpha_composite(layer.crop((0, 0, W, h)), (0, oy))
    if n is not None and n < total:
        # small swipe cue on all but the last slide
        f = R.font("Montserrat-SemiBold", 26)
        d = ImageDraw.Draw(img)
        d.text((W - 104, H - 52), "Swipe", font=f, fill=R.GOLD, anchor="rm")
        y0, x0 = H - 52, W - 92
        d.line((x0, y0, x0 + 30, y0), fill=R.GOLD, width=3)
        d.polygon([(x0 + 22, y0 - 8), (x0 + 34, y0), (x0 + 22, y0 + 8)], fill=R.GOLD)
    return img.convert("RGB")


def main(src, out):
    posts = json.load(open(src))
    os.makedirs(out, exist_ok=True)
    for p in posts:
        s = p["slides"]
        for i, sl in enumerate(s, 1):
            path = os.path.join(out, f"{p['slug']}-{i:02d}.jpg")
            render(sl, i, len(s)).save(path, quality=92)
            print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
