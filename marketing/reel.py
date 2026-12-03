import asyncio, html, glob, os, subprocess
from playwright.async_api import async_playwright
E = html.escape
S = [("firsthome","The First Home Deposit Planner","first home buyers"),("dinner","The Dinner Decider","busy families"),("wedding","The Wedding Budget Planner","couples"),
     ("teacher","The Term Planner for Teachers","teachers"),("plants","The Happy Houseplant Kit","plant lovers"),("market","The Market Stall Money Tracker","market stallholders")]
CSS = """@font-face{font-family:G;src:url(file:///tmp/bf/gilda-display-latin-400-normal.woff2)}@font-face{font-family:D;src:url(file:///tmp/bf/DMSans-Variable.ttf);font-weight:100 900}
*{box-sizing:border-box}body{margin:0;width:1080px;height:1920px;overflow:hidden;font-family:D,sans-serif;color:#F3E6CF;background:radial-gradient(ellipse 85% 55% at 50% 68%,#3a5cc0 0%,#1f3a8a 50%,#0f1d47 100%)}
.sc{position:absolute;inset:0;opacity:0}
.t{position:absolute;left:80px;right:80px;top:150px;text-align:center}.pill{display:inline-block;border:2px solid #D9C9A8;border-radius:999px;padding:12px 28px;font-size:26px;letter-spacing:.2em}.pill.s{background:#F3E6CF;color:#1f3a8a}
h1{font-family:G,serif;font-weight:400;font-size:84px;line-height:1.08;margin:30px 0 0}.sub{font-size:34px;opacity:.85;margin-top:20px}
.ph{position:absolute;left:250px;top:620px;width:580px;height:1160px;border-radius:70px;background:#0a1433;padding:16px;box-shadow:0 70px 140px rgba(0,0,0,.55)}
.ph .scr{width:100%;height:100%;border-radius:56px;overflow:hidden;position:relative;background:#fff}.ph img{width:100%;display:block}
.word{position:absolute;bottom:70px;left:0;right:0;text-align:center;font-family:G,serif;font-size:44px}
@keyframes show{0%{opacity:0;transform:translateY(30px)}6%{opacity:1;transform:none}94%{opacity:1}100%{opacity:0}}
@keyframes scroll{0%,12%{transform:translateY(0)}88%,100%{transform:translateY(var(--y))}}
"""
def ph(img, extra=""):
    return f'<div class=ph><div class=scr><img src="file:///tmp/bf/{img}" style="{extra}"></div></div>'
def reel(sid, prod, who, scroll_px):
    sc = [
      (0, 2.6, f'<div class=t><span class=pill>BEFORE</span><h1>Your business idea, living in the Notes app</h1></div>' + ph(f"{sid}_notes.png")),
      (2.6, 2.4, f'<div class=t><span class=pill>STILL BEFORE</span><h1>Then a PDF like this</h1><div class=sub>Fine. Forgettable. Hard to charge for.</div></div>' + ph(f"{sid}_pdf.png")),
      (5.0, 4.6, f'<div class=t><span class="pill s">AFTER</span><h1>{E(prod)}</h1><div class=sub>An interactive product for {E(who)}</div></div>' + ph(f"{sid}_homefull.png", f"--y:-{scroll_px}px;animation:scroll 4.6s ease-in-out 5.0s both")),
      (9.6, 2.6, f'<div class=t><span class="pill s">AFTER</span><h1>Interactive, saves as they go, and looks like a real brand</h1></div>' + ph(f"{sid}_key.png")),
      (12.2, 3.0, '<div class=t style="top:560px"><span class=pill>SAMPLE BUILD</span><h1 style="font-size:96px">Yours is made from your answers</h1><div class=sub>Find the business that fits you. Free at launchwellco.com</div></div>'),
    ]
    body = "".join(f'<div class=sc style="animation:show {d}s ease both {s}s">{h}</div>' for s, d, h in sc)
    return f"<!doctype html><html><head><meta charset=utf-8><style>{CSS}</style></head><body>{body}<div class=word>Launchwell</div></body></html>", 15.2

async def main():
    from PIL import Image
    async with async_playwright() as p:
        br = await p.chromium.launch()
        for sid, prod, who in S:
            full = Image.open(f"/tmp/bf/{sid}_homefull.png"); scale = 548 / full.width
            scroll = max(0, int(full.height * scale - 1128))
            h, dur = reel(sid, prod, who, scroll)
            open(f"/tmp/bf/reel_{sid}.html", "w").write(h)
            ctx = await br.new_context(viewport={"width": 1080, "height": 1920}, record_video_dir="/tmp/bf/reels/raw", record_video_size={"width": 1080, "height": 1920})
            pg = await ctx.new_page(); await pg.goto(f"file:///tmp/bf/reel_{sid}.html"); await pg.wait_for_timeout(int(dur * 1000) + 300)
            path = await pg.video.path(); await ctx.close()
            os.replace(path, f"/tmp/bf/reels/{sid}.webm")
        await br.close()
asyncio.run(main())
