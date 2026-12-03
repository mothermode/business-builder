"""Before and after reels, version 3: one continuous camera move, no cuts.

Notes app phone floats in, flips edge-on into the plain PDF, a light sweep turns the PDF into the real
product, the product scrolls while feature chips spring in, a second phone slides in beside it, then
the camera pulls back to the end card. Rendered frame by frame (deterministic, no dropped frames).

python3 marketing/reel3.py dinner plants ...   (images come from /tmp/bf, output to /tmp/bf/reels)
"""
import asyncio, html, os, shutil, subprocess, sys
from PIL import Image
from playwright.async_api import async_playwright

E = html.escape
FPS, TOTAL = 30, 16.6
SAMPLES = {
 "firsthome": ("The First Home Deposit Planner", "first home buyers", ["Works out the real target", "Tracks four weeks of spending", "Shows the month they'll get there"]),
 "dinner": ("The Dinner Decider", "busy families", ["Plans the week in ten minutes", "Works out the grocery bill", "Saves as they go"]),
 "wedding": ("The Wedding Budget Planner", "couples planning a wedding", ["Shows what's left to spend", "Cost per guest, worked out", "Every vendor quote in one place"]),
 "teacher": ("The Term Planner for Teachers", "teachers", ["The term on one screen", "Works out the marking load", "Relief plans ready to go"]),
 "plants": ("The Happy Houseplant Kit", "plant lovers", ["Finds the right light", "Tracks the watering", "Pet-safe plant list"]),
 "market": ("The Market Stall Money Tracker", "market stallholders", ["Real profit per market", "Prices handmade items properly", "A log of every market"]),
}

HOOKS = {
 "firsthome": ("Stop scrolling if", "Your business idea is still sitting in your Notes app"),
 "dinner": ("POV", "You've been sitting on the same idea for two years"),
 "wedding": ("Real talk", "Your best idea is buried in your Notes app"),
 "teacher": ("Teachers", "You already have a product idea. It's in your Notes app."),
 "plants": ("Unpopular opinion", "The Notes app is where good ideas go to die"),
 "market": ("POV", "You finally do something with the idea in your Notes app"),
}


def kf(name, points, ease="cubic-bezier(.65,0,.35,1)"):
    """points: [(seconds, css)] -> @keyframes with percentages of TOTAL; each segment eases into the next."""
    out = []
    for t, css in points:
        out.append(f"{t / TOTAL * 100:.4f}%{{{css};animation-timing-function:{ease}}}")
    return f"@keyframes {name}{{{''.join(out)}}}"


def words(text, start, cls="", step=0.055):
    """Headline that writes itself in word by word: rise, unblur, fade in."""
    out = []
    for i, w in enumerate(text.split(" ")):
        d = start + i * step
        out.append(f'<span class="w" style="animation:win .5s cubic-bezier(.3,.7,.4,1) {d:.3f}s both">{E(w)}</span>')
    return f'<span class="{cls}">' + " ".join(out) + "</span>"


def block(start, end, inner, top=150):
    """A text block that enters with its words and leaves by lifting and blurring as one."""
    return (f'<div class="tb" style="top:{top}px;animation:tout .7s cubic-bezier(.4,0,.2,1) {end:.2f}s both">'
            f'{inner}</div>')


def build(sid):
    prod, who, feats = SAMPLES[sid]
    full = Image.open(f"/tmp/bf/{sid}_homefull.png")
    scroll = max(0, int(full.height * (548 / full.width) - 1128))

    css = f"""
@font-face{{font-family:G;src:url(file:///tmp/bf/gilda-display-latin-400-normal.woff2)}}
@font-face{{font-family:M;font-weight:800;src:url(file:///tmp/bf/montserrat-latin-800-normal.woff2)}}
@font-face{{font-family:M;font-weight:600;src:url(file:///tmp/bf/montserrat-latin-600-normal.woff2)}}
@font-face{{font-family:D;src:url(file:///tmp/bf/DMSans-Variable.ttf);font-weight:100 900}}
*{{box-sizing:border-box}}
body{{margin:0;width:1080px;height:1920px;overflow:hidden;font-family:D,sans-serif;color:#F3E6CF;background:#0f1d47}}
.bg{{position:absolute;inset:-200px;background:radial-gradient(ellipse 70% 50% at 50% 62%,#3d60c4 0%,#1f3a8a 48%,#0d1a42 100%);animation:bgz {TOTAL}s linear both}}
.blob{{position:absolute;border-radius:50%;filter:blur(40px);opacity:.55}}
.b1{{width:760px;height:760px;left:-260px;top:1100px;background:radial-gradient(circle,#5b7fe0,transparent 65%);animation:b1 {TOTAL}s ease-in-out both}}
.b2{{width:680px;height:680px;right:-240px;top:-120px;background:radial-gradient(circle,#D9C9A8,transparent 62%);opacity:.32;animation:b2 {TOTAL}s ease-in-out both}}
.tb{{position:absolute;left:70px;right:70px;text-align:center;z-index:5}}
.w{{display:inline-block;will-change:transform,filter,opacity}}
.pill{{display:inline-block;border:3px solid #F3E6CF;border-radius:999px;padding:12px 30px;font-family:M;font-weight:800;font-size:28px;letter-spacing:.14em}}
.pill.s{{background:#F3E6CF;color:#1f3a8a;border-color:#F3E6CF}}
.h{{display:block;font-family:M;font-weight:800;font-size:74px;line-height:1.12;letter-spacing:-.01em;margin-top:30px}}
.hk{{display:inline;font-family:M;font-weight:800;font-size:100px;line-height:1.45;letter-spacing:-.01em;background:#F3E6CF;color:#1f3a8a;padding:4px 24px;border-radius:24px;box-decoration-break:clone;-webkit-box-decoration-break:clone}}
.hk2{{font-size:80px}}
.hs{{font-size:72px;margin-top:36px}}
.big{{font-size:90px;line-height:1.08}}
.bs{{font-size:44px}}
.sub{{display:block;font-family:M;font-weight:600;font-size:38px;opacity:.9;margin-top:24px;line-height:1.3}}
.stage{{position:absolute;inset:0;perspective:2200px;z-index:3}}
.phone{{position:absolute;left:250px;top:640px;width:580px;height:1160px;border-radius:72px;background:#08112e;padding:16px;backface-visibility:hidden;
  box-shadow:0 80px 160px rgba(0,0,0,.55),0 0 0 2px rgba(243,230,207,.12)}}
.p1{{animation:p1 {TOTAL}s both}}
.p2{{animation:p2 {TOTAL}s both}}
.scr{{position:absolute;inset:16px;border-radius:58px;overflow:hidden;background:#fff}}
.scr img{{position:absolute;left:0;top:0;width:100%;display:block}}
.l-notes{{animation:lnotes {TOTAL}s linear both}}
.l-pdf{{animation:lpdf {TOTAL}s linear both}}
.l-prod{{animation:lprod {TOTAL}s both}}
.l-prod img{{animation:scr {TOTAL}s both}}
.sweep{{position:absolute;top:-20%;bottom:-20%;width:46%;left:-60%;z-index:4;pointer-events:none;
  background:linear-gradient(100deg,transparent 0%,rgba(255,248,230,.0) 20%,rgba(255,248,230,.85) 50%,rgba(255,248,230,0) 80%,transparent 100%);
  filter:blur(6px);transform:skewX(-12deg);animation:sweep {TOTAL}s both}}
.halo{{position:absolute;inset:-40px;border-radius:110px;z-index:-1;background:radial-gradient(ellipse at center,rgba(243,230,207,.45),transparent 70%);opacity:0;animation:halo {TOTAL}s both}}
.chip{{position:absolute;z-index:6;background:#F3E6CF;color:#1f3a8a;border-radius:26px;padding:20px 28px;font-family:M;font-size:30px;font-weight:800;
  box-shadow:0 30px 60px rgba(5,12,40,.45);white-space:nowrap}}
.chip i{{display:inline-block;width:14px;height:14px;border-radius:50%;background:#1f3a8a;margin-right:14px;vertical-align:middle}}
.word{{position:absolute;left:0;right:0;bottom:64px;text-align:center;font-family:G,serif;font-size:46px;z-index:6}}
.tag{{position:absolute;right:70px;bottom:72px;font-size:22px;letter-spacing:.2em;opacity:.7;z-index:6}}
@keyframes win{{0%{{opacity:0;transform:translateY(30px) scale(.55)}}55%{{opacity:1;transform:translateY(-6px) scale(1.08)}}100%{{opacity:1;transform:none}}}}
@keyframes tout{{from{{opacity:1;transform:none;filter:blur(0)}}to{{opacity:0;transform:translateY(-40px) scale(.98);filter:blur(16px)}}}}
@keyframes chipin{{0%{{opacity:0;transform:translateY(40px) scale(.7) rotate(var(--r))}}60%{{opacity:1;transform:translateY(-6px) scale(1.04) rotate(var(--r))}}100%{{opacity:1;transform:translateY(0) scale(1) rotate(var(--r))}}}}
@keyframes chipfloat{{0%,100%{{translate:0 0}}50%{{translate:0 -14px}}}}
@keyframes chipout{{to{{opacity:0;transform:scale(.8);filter:blur(10px)}}}}
"""
    # The phone's whole journey, as one continuous move.
    css += kf("p1", [
        (0.0, "transform:translate3d(0,520px,0) rotateX(26deg) rotateY(-18deg) scale(.86);opacity:0"),
        (0.25, "opacity:1"),
        (1.6, "transform:translate3d(0,0,0) rotateX(6deg) rotateY(-9deg) scale(1)"),
        (2.75, "transform:translate3d(0,-10px,0) rotateX(4deg) rotateY(-5deg) scale(1)"),
        (3.12, "transform:translate3d(0,0,0) rotateX(2deg) rotateY(90deg) scale(.97)"),
        (3.121, "transform:translate3d(0,0,0) rotateX(2deg) rotateY(-90deg) scale(.97)"),
        (3.6, "transform:translate3d(0,0,0) rotateX(4deg) rotateY(7deg) scale(1)"),
        (5.4, "transform:translate3d(0,-12px,0) rotateX(3deg) rotateY(3deg) scale(1)"),
        (6.4, "transform:translate3d(0,-30px,0) rotateX(0deg) rotateY(0deg) scale(1.05)"),
        (8.6, "transform:translate3d(0,-24px,0) rotateX(2deg) rotateY(-7deg) scale(1.05)"),
        (10.6, "transform:translate3d(0,-30px,0) rotateX(1deg) rotateY(6deg) scale(1.05)"),
        (11.6, "transform:translate3d(-245px,40px,0) rotateX(4deg) rotateY(10deg) scale(.76)"),
        (13.4, "transform:translate3d(-250px,30px,0) rotateX(4deg) rotateY(8deg) scale(.76)"),
        (14.6, "transform:translate3d(-250px,-100px,0) rotateX(6deg) rotateY(8deg) scale(.76)"),
        (TOTAL, "transform:translate3d(-248px,-94px,0) rotateX(6deg) rotateY(7deg) scale(.76)"),
    ])
    css += kf("p2", [
        (0.0, "transform:translate3d(900px,60px,0) rotateY(-40deg) scale(.88);opacity:0"),
        (10.75, "transform:translate3d(900px,60px,0) rotateY(-40deg) scale(.88);opacity:0"),
        (10.9, "opacity:1"),
        (11.8, "transform:translate3d(245px,20px,0) rotateX(4deg) rotateY(-10deg) scale(.76);opacity:1"),
        (13.4, "transform:translate3d(250px,10px,0) rotateX(4deg) rotateY(-8deg) scale(.76);opacity:1"),
        (14.6, "transform:translate3d(250px,-110px,0) rotateX(6deg) rotateY(-8deg) scale(.76);opacity:1"),
        (TOTAL, "transform:translate3d(248px,-104px,0) rotateX(6deg) rotateY(-7deg) scale(.76);opacity:1"),
    ])
    # Screen layers: Notes, swapped to the PDF while the phone is edge-on, then the sweep reveals the product.
    css += kf("lnotes", [(0, "opacity:1"), (3.12, "opacity:1"), (3.121, "opacity:0"), (TOTAL, "opacity:0")], "linear")
    css += kf("lpdf", [(0, "opacity:0;filter:none"), (3.12, "opacity:0"), (3.121, "opacity:1;filter:saturate(1)"), (5.0, "opacity:1;filter:saturate(.25) brightness(.96)"),
                       (TOTAL, "opacity:1;filter:saturate(.25) brightness(.96)")], "linear")
    css += kf("lprod", [(0, "clip-path:inset(0 0 0 100%)"), (5.55, "clip-path:inset(0 0 0 100%)"), (6.45, "clip-path:inset(0 0 0 0%)"), (TOTAL, "clip-path:inset(0 0 0 0%)")],
              "cubic-bezier(.7,0,.25,1)")
    css += kf("scr", [(0, "transform:translateY(0)"), (6.9, "transform:translateY(0)"), (10.5, f"transform:translateY(-{scroll}px)"), (TOTAL, f"transform:translateY(-{scroll}px)")],
              "cubic-bezier(.45,0,.2,1)")
    css += kf("sweep", [(0, "left:110%"), (5.45, "left:110%"), (6.5, "left:-70%"), (TOTAL, "left:-70%")], "cubic-bezier(.7,0,.25,1)")
    css += kf("halo", [(0, "opacity:0"), (5.6, "opacity:0"), (6.4, "opacity:1"), (10.6, "opacity:.7"), (11.6, "opacity:0"), (TOTAL, "opacity:0")], "ease-in-out")
    css += kf("bgz", [(0, "transform:scale(1.08)"), (TOTAL, "transform:scale(1)")], "linear")
    css += kf("b1", [(0, "transform:translate(0,0)"), (8, "transform:translate(260px,-420px)"), (TOTAL, "transform:translate(520px,-200px)")], "ease-in-out")
    css += kf("b2", [(0, "transform:translate(0,0)"), (8, "transform:translate(-200px,260px)"), (TOTAL, "transform:translate(-420px,120px)")], "ease-in-out")

    label, hook = HOOKS[sid]
    texts = (
        block(2.7, 2.7, words(label, 0, "hk" + (" hk2" if len(label) > 14 else ""), .06) + words(hook[0].lower() + hook[1:] if label.endswith(" if") else hook, .25, "h hs", .045), top=130)
        + block(5.35, 5.35, f'<span class="pill" style="animation:win .8s ease 3.25s both">THE USUAL NEXT STEP</span>' + words("A PDF that looks like every other one", 3.35, "h") + words("Easy to make. Hard to sell.", 3.9, "sub", .05))
        + block(10.55, 10.55, f'<span class="pill s" style="animation:win .8s ease 5.9s both">WITH LAUNCHWELL</span>' + words(prod, 6.0, "h") + words(f"A real interactive product for {who}", 6.6, "sub", .04))
        + block(13.35, 13.35, words("Launchwell builds the whole business from your answers", 10.85, "h", .045) + words("The product, brand, sales page, emails and 30 days of posts", 11.5, "sub", .04))
        + f'<div class="tb" style="top:170px">' + f'<span class="pill" style="animation:win .8s ease 13.6s both">SAMPLE BUILD</span>'
        + words("Take the free quiz at\u00a0launchwellco.com", 13.7, "h big") + words("It finds the product that fits you, then builds it for A$149", 14.3, "sub bs", .035) + "</div>"
    )
    chip_pos = [(60, 900, "-3deg"), (430, 1120, "2deg"), (90, 1420, "-2deg")]
    chips = "".join(
        f'<div class="chip" style="left:{x}px;top:{y}px;--r:{r};animation:chipin .8s cubic-bezier(.3,1.5,.5,1) {7.1 + i * .75:.2f}s both,chipfloat 3s ease-in-out {8 + i * .4:.2f}s infinite,chipout .5s ease 10.6s forwards"><i></i>{E(f)}</div>'
        for i, ((x, y, r), f) in enumerate(zip(chip_pos, feats)))
    body = f"""<div class=bg></div><div class="blob b1"></div><div class="blob b2"></div>{texts}
<div class=stage>
 <div class="phone p1"><div class=halo></div><div class=scr>
   <div class="l-notes" style="position:absolute;inset:0"><img src="file:///tmp/bf/{sid}_notes.png"></div>
   <div class="l-pdf" style="position:absolute;inset:0;background:#525659"><img src="file:///tmp/bf/{sid}_pdf.png"></div>
   <div class="l-prod" style="position:absolute;inset:0;background:#fff"><img src="file:///tmp/bf/{sid}_homefull.png"></div>
   <div class=sweep></div></div></div>
 <div class="phone p2"><div class=scr><img src="file:///tmp/bf/{sid}_key.png"></div></div>
</div>{chips}<div class=word style="animation:win 1s ease .6s both,chipout .6s ease 14.1s forwards">Launchwell</div>"""
    return f"<!doctype html><html><head><meta charset=utf-8><style>{css}</style></head><body>{body}</body></html>"


async def render(br, sid):
    open(f"/tmp/bf/reel3_{sid}.html", "w").write(build(sid))
    d = f"/tmp/bf/reels/fr3_{sid}"
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    pg = await br.new_page(viewport={"width": 1080, "height": 1920})
    await pg.goto(f"file:///tmp/bf/reel3_{sid}.html"); await pg.wait_for_timeout(1200)
    await pg.evaluate("document.getAnimations().forEach(a=>a.pause())")
    for i in range(int(TOTAL * FPS)):
        await pg.evaluate(f"document.getAnimations().forEach(a=>a.currentTime={i * 1000 / FPS})")
        await pg.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        await pg.screenshot(path=f"{d}/{i:04d}.jpg", type="jpeg", quality=90)
    await pg.close()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{d}/%04d.jpg", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", f"/tmp/bf/reels/{sid}.mp4"], check=True)
    shutil.rmtree(d)


async def main(ids):
    async with async_playwright() as p:
        br = await p.chromium.launch(args=["--disable-gpu-vsync"])
        for sid in ids:
            await render(br, sid)
        await br.close()

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] or list(SAMPLES)))
