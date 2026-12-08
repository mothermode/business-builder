"""Launchwell before-and-after reels, v4: shorter (8.6s) and the phones sit right under the words.

Four beats: hook (Notes app) -> sample build (Notes + product) -> what it does -> your turn.
Text changes with a quick lift-and-fade; the phones glide to sit just under whichever text is on screen.
Rendered frame by frame. python3 render.py [keys...]
"""
import asyncio, html, os, re, shutil, subprocess, sys
from playwright.async_api import async_playwright
from data import SAMPLES, REELS

E = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
BEATS = [0.0, 2.3, 4.5, 6.6, 8.6]   # hook, sample, does, end, finish
TOTAL = BEATS[-1]
OUT = os.path.join(HERE, "out")


def hl(text):
    t = E(text)
    return re.sub(r"\[\[(.+?)\]\]", r'<span class="mk">\1</span>', t)


CSS = """
@font-face{font-family:M;font-weight:800;src:url(Montserrat-ExtraBold.ttf)}
@font-face{font-family:M;font-weight:600;src:url(Montserrat-SemiBold.ttf)}
@font-face{font-family:I;src:url(Inter-Medium.ttf)}
@font-face{font-family:G;src:url(GildaDisplay-Regular.ttf)}
*{box-sizing:border-box}
body{margin:0;width:1080px;height:1920px;overflow:hidden;background:#0f1d47;color:#F3E6CF;font-family:I,sans-serif}
.bg{position:absolute;inset:-160px;background:radial-gradient(ellipse 75% 55% at 50% 58%,#3558bf 0%,#1f3a8a 46%,#0d1a42 100%)}
.blob{position:absolute;width:720px;height:720px;right:-260px;top:-200px;border-radius:50%;background:radial-gradient(circle,rgba(217,201,168,.38),transparent 64%);filter:blur(30px)}
.word{position:absolute;left:80px;top:120px;font-family:G,serif;font-size:34px;opacity:.85;z-index:9}
.tb{position:absolute;left:80px;right:80px;top:200px;z-index:8;opacity:0}
.pill{display:inline-block;background:#F3E6CF;color:#1f3a8a;border-radius:999px;padding:10px 24px;font-family:M;font-weight:800;font-size:24px;letter-spacing:.14em;text-transform:uppercase}
.hook{font-family:M;font-weight:800;font-size:92px;line-height:1.13;letter-spacing:-.01em;margin-top:30px}
.mk{background:#F3E6CF;color:#1f3a8a;padding:0 14px;border-radius:14px;box-decoration-break:clone;-webkit-box-decoration-break:clone}
.h{font-family:M;font-weight:800;font-size:84px;line-height:1.1;letter-spacing:-.01em;margin-top:28px}
.h2{font-size:76px}
.sub{font-family:I;font-size:40px;line-height:1.35;opacity:.92;margin-top:22px}
.cta{display:inline-block;margin-top:30px;border:3px solid #F3E6CF;border-radius:999px;padding:14px 34px;font-family:M;font-weight:800;font-size:32px}
.ph{position:absolute;left:0;top:0;width:418px;z-index:4;transform-origin:0 0}
.ph .fr{border-radius:64px;background:#08112e;padding:14px;box-shadow:0 60px 120px rgba(0,0,0,.5),0 0 0 2px rgba(243,230,207,.12);
  -webkit-mask-image:linear-gradient(#000 78%,transparent 100%);mask-image:linear-gradient(#000 78%,transparent 100%)}
.ph img{display:block;width:100%;border-radius:50px}
.k{z-index:5}
.stk{position:absolute;z-index:7;left:0;top:0;background:#F3E6CF;color:#1f3a8a;border-radius:22px;padding:16px 26px 18px;box-shadow:0 24px 50px rgba(5,12,40,.45);opacity:0;white-space:nowrap}
.stk small{display:block;font-family:I;font-size:22px;opacity:.75}
.stk b{display:block;font-family:G,serif;font-weight:400;font-size:38px;margin-top:2px}
"""

SCRIPT = r"""
document.fonts.ready.then(() => requestAnimationFrame(() => {
const B = %(beats)s, T = %(total)s * 1000, ms = s => s * 1000;
const tbs = [...document.querySelectorAll('.tb')];
const tops = tbs.map(t => 200 + t.getBoundingClientRect().height);
const off = o => o / T;
// text blocks: in fast, hold, out fast (first block is fully there on frame 0 so the cover reads)
tbs.forEach((t, i) => {
  const a = B[i], b = B[i + 1], last = i === tbs.length - 1;
  const kf = [];
  if (i === 0) kf.push({offset: 0, opacity: 1, transform: 'none', filter: 'blur(0)'});
  else { kf.push({offset: 0, opacity: 0, transform: 'translateY(34px)', filter: 'blur(10px)'});
         kf.push({offset: off(ms(a)), opacity: 0, transform: 'translateY(34px)', filter: 'blur(10px)'});
         kf.push({offset: off(ms(a + .38)), opacity: 1, transform: 'none', filter: 'blur(0)'}); }
  if (!last) { kf.push({offset: off(ms(b - .26)), opacity: 1, transform: 'none', filter: 'blur(0)'});
               kf.push({offset: off(ms(b)), opacity: 0, transform: 'translateY(-30px)', filter: 'blur(12px)'});
               kf.push({offset: 1, opacity: 0, transform: 'translateY(-30px)', filter: 'blur(12px)'}); }
  else kf.push({offset: 1, opacity: 1, transform: 'none', filter: 'blur(0)'});
  t.animate(kf, {duration: T, fill: 'both', easing: 'linear'});
});
const ease = 'cubic-bezier(.45,0,.2,1)';
// phone positions per beat: [x, y, scale, rotateY]
const G = 60;  // gap under the text
const y = i => tops[i] + G;
const N = [ [540 - 418*1.72/2, y(0), 1.72, 0], [10, y(1) + 50, 1.3, 12], [10, y(2) + 50, 1.3, 12], [10, y(3) + 50, 1.3, 12] ];
const K = [ [1180, y(0) + 60, 1.6, -14], [1080 - 418*1.6 - 30, y(1), 1.6, -6], [1080 - 418*1.6 - 40, y(2), 1.6, -3], [1080 - 418*1.6 - 50, y(3), 1.6, -6] ];
function path(el, P, rise) {
  const tf = p => `translate(${p[0]}px,${p[1]}px) perspective(1600px) rotateY(${p[3]}deg) scale(${p[2]})`;
  const kf = [];
  if (rise) kf.push({offset: 0, transform: tf([P[0][0], P[0][1] + 110, P[0][2] * .96, P[0][3]]), opacity: 1, easing: ease});
  for (let i = 0; i < P.length; i++) {
    const a = B[i], start = i === 0 ? (rise ? .55 : 0) : a + .05, hold = B[i + 1] - .05;
    kf.push({offset: off(ms(start)), transform: tf(P[i]), opacity: 1, easing: 'linear'});
    const drift = [P[i][0], P[i][1] - 14, P[i][2] * 1.015, P[i][3]];
    kf.push({offset: off(ms(i === P.length - 1 ? B[i + 1] : hold - .55)), transform: tf(drift), opacity: 1, easing: ease});
  }
  el.animate(kf, {duration: T, fill: 'both'});
}
path(document.querySelector('.n'), N, true);
path(document.querySelector('.k'), K, false);
// sticker rides on the product phone, appears with the sample beat
const st = document.querySelector('.stk');
const sx = i => K[i][0] - 30, sy = i => K[i][1] + 418 * K[i][2] * 1.12;
const skf = [{offset: 0, opacity: 0, transform: `translate(${sx(1)}px,${sy(1) + 40}px) scale(.8)`},
  {offset: off(ms(B[1] + .35)), opacity: 0, transform: `translate(${sx(1)}px,${sy(1) + 40}px) scale(.8)`, easing: 'cubic-bezier(.3,1.4,.5,1)'},
  {offset: off(ms(B[1] + .85)), opacity: 1, transform: `translate(${sx(1)}px,${sy(1)}px) scale(1)`, easing: ease}];
for (let i = 2; i < 4; i++) { skf.push({offset: off(ms(B[i] + .05)), opacity: 1, transform: `translate(${sx(i - 1)}px,${sy(i - 1) - 14}px)`, easing: ease});
  skf.push({offset: off(ms(B[i] + .65)), opacity: 1, transform: `translate(${sx(i)}px,${sy(i)}px)`}); }
skf.push({offset: 1, opacity: 1, transform: `translate(${sx(3)}px,${sy(3) - 14}px)`});
st.animate(skf, {duration: T, fill: 'both'});
document.querySelector('.blob').animate([{transform: 'translate(0,0)'}, {transform: 'translate(-260px,220px)'}], {duration: T, fill: 'both', easing: 'ease-in-out'});
document.querySelector('.bg').animate([{transform: 'scale(1.06)'}, {transform: 'scale(1)'}], {duration: T, fill: 'both'});
window.READY = true;
}));
"""


def build(key, sid, label, hook):
    prod, who, does = SAMPLES[sid]
    blocks = [
        f'<div class=tb><span class=pill>{E(label)}</span><div class=hook>{hl(hook)}</div></div>',
        f'<div class=tb><span class=pill>Sample build</span><div class=h>{E(prod)}</div><div class=sub>A digital product for {E(who)}, made from a few lines in a Notes app.</div></div>',
        f'<div class=tb><span class=pill>What it does</span><div class="h h2">{E(does)}</div></div>',
        '<div class=tb><span class=pill>Your turn</span><div class="h h2">What could <span class=mk>your business idea</span> become?</div>'
        '<div class=sub>The free reveal at launchwellco.com shows three business directions that suit you.</div><span class=cta>Link in bio</span></div>',
    ]
    body = (f'<div class=bg></div><div class=blob></div><div class=word>Launchwell</div>{"".join(blocks)}'
            f'<div class="ph n"><div class=fr><img src="scr/{sid}_notes.png"></div></div>'
            f'<div class="ph k"><div class=fr><img src="scr/{sid}_key.png"></div></div>'
            f'<div class=stk><small>Sample build</small><b>{E(prod)}</b></div>')
    js = SCRIPT % {"beats": BEATS, "total": TOTAL}
    return f"<!doctype html><html><head><meta charset=utf-8><style>{CSS}</style></head><body>{body}<script>{js}</script></body></html>"


async def render(br, key, sid, label, hook):
    page_path = os.path.join(HERE, f"_{key}.html")
    open(page_path, "w").write(build(key, sid, label, hook))
    d = os.path.join(OUT, f"fr_{key}")
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    pg = await br.new_page(viewport={"width": 1080, "height": 1920})
    await pg.goto("file://" + page_path)
    await pg.evaluate("document.fonts.ready")
    await pg.wait_for_function("window.READY === true")
    await pg.wait_for_timeout(300)
    await pg.evaluate("document.getAnimations().forEach(a=>a.pause())")
    for i in range(int(round(TOTAL * FPS))):
        await pg.evaluate(f"document.getAnimations().forEach(a=>a.currentTime={i * 1000 / FPS})")
        await pg.screenshot(path=f"{d}/{i:04d}.jpg", type="jpeg", quality=92)
    await pg.close()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{d}/%04d.jpg",
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-movflags", "+faststart", f"{OUT}/lw-{key}.mp4"], check=True)
    shutil.rmtree(d); os.remove(page_path)


async def main(keys):
    os.makedirs(OUT, exist_ok=True)
    todo = [r for r in REELS if not keys or r[0] in keys]
    async with async_playwright() as p:
        br = await p.chromium.launch()
        for r in todo:
            await render(br, *r)
            print("done", r[0], flush=True)
        await br.close()

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
