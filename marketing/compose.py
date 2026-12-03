import asyncio, html, json
from playwright.async_api import async_playwright
E = html.escape
S = [
 ("firsthome", "First Home, Sorted", "The First Home Deposit Planner", "first home buyers"),
 ("dinner", "Dinner, Decided", "The Dinner Decider", "busy families"),
 ("wedding", "The Aisle Edit", "The Wedding Budget Planner", "couples planning a wedding"),
 ("teacher", "Term Ready", "The Term Planner for Teachers", "teachers"),
 ("plants", "Leaf It To Me", "The Happy Houseplant Kit", "plant lovers"),
 ("market", "Stall Smart", "The Market Stall Money Tracker", "market stallholders"),
]
CSS = """@font-face{font-family:G;src:url(file:///tmp/bf/gilda-display-latin-400-normal.woff2)}@font-face{font-family:D;src:url(file:///tmp/bf/DMSans-Variable.ttf);font-weight:100 900}
*{box-sizing:border-box}body{margin:0;width:1080px;height:1350px;overflow:hidden;font-family:D,sans-serif;color:#F3E6CF;position:relative;
background:radial-gradient(ellipse 85% 60% at 50% 70%,#3a5cc0 0%,#1f3a8a 50%,#0f1d47 100%)}
.g1{position:absolute;width:700px;height:700px;right:-260px;top:-260px;border-radius:50%;background:radial-gradient(circle,rgba(217,201,168,.35),transparent 65%)}
.top{position:absolute;left:80px;right:80px;top:84px;z-index:3}
.pill{display:inline-block;border:1.5px solid #D9C9A8;border-radius:999px;padding:10px 24px;font-size:22px;letter-spacing:.2em;font-weight:500}
.pill.solid{background:#F3E6CF;color:#1f3a8a;border-color:#F3E6CF}
h1{font-family:G,serif;font-weight:400;font-size:76px;line-height:1.08;margin:28px 0 0;letter-spacing:-.01em}
.sub{font-size:30px;opacity:.85;margin-top:18px;line-height:1.35}
.phone{position:absolute;border-radius:58px;background:#0a1433;padding:14px;box-shadow:0 60px 120px rgba(0,0,0,.55),0 0 0 2px rgba(243,230,207,.15)}
.phone img{display:block;width:100%;border-radius:46px}
.fade{position:absolute;left:0;right:0;bottom:0;height:200px;z-index:2;background:linear-gradient(rgba(15,29,71,0),rgba(15,29,71,.95))}
.foot{position:absolute;left:80px;right:80px;bottom:60px;display:flex;justify-content:space-between;align-items:center;font-size:22px;letter-spacing:.14em;opacity:.8;z-index:3}
.word{font-family:G,serif;font-size:34px;letter-spacing:0;opacity:1}
.tag{position:absolute;z-index:4;background:#F3E6CF;color:#1f3a8a;border-radius:20px;padding:16px 22px;font-size:22px;box-shadow:0 20px 40px rgba(0,0,0,.3)}
.tag b{display:block;font-family:G,serif;font-weight:400;font-size:34px}
.x{position:absolute;z-index:4;width:84px;height:84px;border-radius:50%;background:#c0392b;color:#fff;display:grid;place-items:center;font-size:48px;font-weight:700}
"""
def page(body): return f"<!doctype html><html><head><meta charset=utf-8><style>{CSS}</style></head><body><div class=g1></div>{body}</body></html>"
foot = "<div class=fade></div><div class=foot><span class=word>Launchwell</span><span>SAMPLE BUILD</span></div>"
def phone(img, left, top, w, rot=0, op=1, extra=""):
    return f'<div class=phone style="left:{left}px;top:{top}px;width:{w}px;transform:perspective(1400px) rotateY({rot}deg);opacity:{op};{extra}"><img src="file:///tmp/bf/{img}"></div>'

OTHER={'firsthome':('wedding','market'),'dinner':('plants','teacher'),'wedding':('dinner','firsthome'),'teacher':('market','plants'),'plants':('firsthome','dinner'),'market':('teacher','wedding')}
def slides(sid, brand, product, who):
    return [
     page(f'<div class=top><span class=pill>BEFORE</span><h1>Most businesses start as a list in the Notes app</h1></div>' + phone(f"{sid}_notes.png", 300, 440, 480, -6) + foot),
     page(f'<div class=top><span class=pill>STILL BEFORE</span><h1>Then it turns into a PDF like this</h1><div class=sub>Fine. Forgettable. Hard to charge for.</div></div>' + phone(f"{sid}_pdf.png", 300, 470, 480, 6, .95) + foot),
     page(f'<div class=top><span class="pill solid">AFTER</span><h1>{E(product)}</h1><div class=sub>An interactive product for {E(who)}, in its own brand. Made with Launchwell.</div></div>' + phone(f"{sid}_key.png", 290, 500, 500, 0) + foot),
     page(f'<div class=top><span class="pill solid">AFTER</span><h1>It works on their phone, saves as they go, and looks like a real brand</h1></div>' + phone(f"{sid}_home.png", 90, 640, 430, 14, .92) + phone(f"{sid}_key.png", 560, 600, 430, -14) + foot),
     page(f'<div class=top style="top:110px;text-align:center"><span class=pill>YOUR TURN</span><h1 style="font-size:80px">Your idea deserves better than a PDF</h1><div class=sub>Answer a few questions and see three businesses that suit you. Free at launchwellco.com</div></div>' + phone(OTHER[sid][0] + "_key.png", 70, 700, 360, 18, .85) + phone(OTHER[sid][1] + "_key.png", 650, 700, 360, -18, .85) + phone(f"{sid}_home.png", 340, 620, 400, 0) + foot),
    ]

def split(sid, brand, product):
    return page(f'<div class=top style="text-align:center"><h1 style="font-size:70px;margin-top:0">Notes app idea vs the real thing</h1></div>'
      + f'<div style="position:absolute;left:60px;top:300px;font-size:24px;letter-spacing:.2em">BEFORE</div><div style="position:absolute;right:60px;top:300px;font-size:24px;letter-spacing:.2em;color:#F3E6CF">AFTER</div>'
      + phone(f"{sid}_notes.png", 60, 350, 440, 0, .75, "filter:saturate(.6)") + phone(f"{sid}_key.png", 580, 350, 440, 0)
      + f'<div class=tag style="right:70px;bottom:150px">Sample build<b>{E(product)}</b></div>' + foot)

async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(); pg = await br.new_page(viewport={"width": 1080, "height": 1350})
        for sid, brand, product, who in S:
            for i, h in enumerate(slides(sid, brand, product, who), 1):
                open("/tmp/bf/_c.html","w").write(h); await pg.goto("file:///tmp/bf/_c.html"); await pg.wait_for_timeout(400); await pg.screenshot(path=f"/tmp/bf/out/{sid}_carousel_{i}.png")
            open("/tmp/bf/_c.html","w").write(split(sid, brand, product)); await pg.goto("file:///tmp/bf/_c.html"); await pg.wait_for_timeout(400); await pg.screenshot(path=f"/tmp/bf/out/{sid}_split.png")
        await br.close()
asyncio.run(main())
