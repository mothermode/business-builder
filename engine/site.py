"""Website engine: a buyer's one-page sales site, made from the build she already has.

Everything on the page comes from the build JSON (name, tagline, look, colours, logo, sales copy, product
screens, free tool), so it needs no extra writing and stays in step with every editor save.

The buy buttons go to her own checkout (`site.buy_url`: her Stan, Payhip, Etsy or Stripe link). Launchwell
never takes payments for her. Until she adds that link, the buttons point at her free tool instead (or hide).

build_site(build, free_url=None, preview=False) -> {"index.html": bytes}
index.html is fully self-contained (fonts and styles inlined), so the same file is hosted at /s/<product_token>/
and downloaded as her own site to put on any host with her own domain.
"""
import datetime
import html
import re

from engine.interactive import font_css, look_for, palette

ICON = {"lesson": "📖", "checklist": "✅", "quiz": "✨", "planner": "🗓️", "tracker": "📈", "calculator": "🧮",
        "reference": "🔎", "spending": "💸"}
URL = re.compile(r"^https://[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(:\d+)?([/?#][^\s<>\"']{0,380})?$")


def esc(s):
    return html.escape(str(s or ""), quote=True)


def buy_url(b):
    u = str(((b.get("site") or {}).get("buy_url")) or "").strip()
    return u if URL.match(u) else ""


def _price(sa):
    p = sa.get("price_aud")
    if p in (None, ""):
        return ""
    try:
        n = float(p)
        return "A$" + (str(int(n)) if n == int(n) else f"{n:.2f}")
    except (TypeError, ValueError):
        return "A$" + esc(p)


def build_site(b, free_url=None, preview=False):
    p = b.get("product") or {}
    sa = b.get("sales") or {}
    br = b.get("brand") or {}
    lm = b.get("lead_magnet") or {}
    doc = {"look": b.get("look"), "colors": p.get("colors") or {}}
    c = palette(doc)
    look = look_for(doc)
    name = b.get("name") or p.get("title") or "My business"
    price = _price(sa)
    cta = sa.get("cta") or "Get it now"
    buy = buy_url(b)
    free = free_url if (free_url and lm.get("product")) else ""
    screens = [s for s in (p.get("screens") or []) if not s.get("hidden")]
    hidden_secs = set(((b.get("site") or {}).get("hide")) or [])

    def buy_btn(cls="btn", label=None):
        label = label or (f"{esc(cta)} <span class=\"pr\">{price}</span>" if price else esc(cta))
        if buy:
            return f'<a class="{cls}" href="{esc(buy)}" rel="noopener">{label}</a>'
        if free:
            return f'<a class="{cls}" href="{esc(free)}" rel="noopener">{esc(lm.get("title") or "Try it free")}</a>'
        return ""

    logo = p.get("logo") if isinstance(p.get("logo"), str) and p["logo"].startswith("data:image/") else ""
    mark = f'<img src="{esc(logo)}" alt="{esc(name)}">' if logo else f'<span>{esc(name)}</span>'
    demo = sa.get("demo") or {}
    year = datetime.date.today().year

    phone = "".join(
        f'<div class="ps" style="--d:{i * 70}ms"><i>{ICON.get(s.get("type"), "•")}</i><span><b>{esc(s.get("title"))}</b>'
        f'<small>{esc(s.get("summary") or s.get("type"))}</small></span></div>' for i, s in enumerate(screens[:6]))

    tiles = "".join(
        f'<div class="tile rv"><i>{ICON.get(s.get("type"), "•")}</i><b>{esc(s.get("title"))}</b>'
        f'<span>{esc(s.get("summary") or "")}</span></div>' for s in screens)

    secs = []
    if demo.get("result") and "demo" not in hidden_secs:
        secs.append(f'''<section class="demo"><div class="wrap rv"><span class="eyebrow">{esc(demo.get("title") or "An example")}</span>
<p class="big">{esc(demo.get("result"))}</p><p class="det">{esc(demo.get("detail") or "")}</p></div></section>''')
    if sa.get("intro") and "intro" not in hidden_secs:
        secs.append(f'<section class="intro"><div class="wrap narrow rv"><p>{esc(sa["intro"])}</p></div></section>')
    if screens and "inside" not in hidden_secs:
        secs.append(f'''<section class="inside"><div class="wrap"><div class="sh rv"><span class="eyebrow">Inside {esc(p.get("title") or "")}</span>
<h2>{len(screens)} screens, every one something to do</h2></div><div class="tiles">{tiles}</div></div></section>''')
    if (sa.get("bullets") or sa.get("who_for")) and "for" not in hidden_secs:
        ticks = "".join(f"<li>{esc(x)}</li>" for x in sa.get("bullets") or [])
        who = "".join(f"<li>{esc(x)}</li>" for x in sa.get("who_for") or [])
        secs.append(f'''<section class="two"><div class="wrap grid2">
{f'<div class="card rv"><h3>What you get</h3><ul class="ticks">{ticks}</ul></div>' if ticks else ''}
{f'<div class="card dark rv"><h3>Made for you if</h3><ul class="ticks">{who}</ul></div>' if who else ''}</div></section>''')
    if free and "free" not in hidden_secs:
        secs.append(f'''<section class="free"><div class="wrap freebox rv"><div><span class="eyebrow">Free to try</span><h2>{esc(lm.get("title"))}</h2>
<p>{esc(lm.get("promise") or "")}</p></div><a class="btn light" href="{esc(free)}" rel="noopener">Try it free</a></div></section>''')
    if sa.get("faq") and "faq" not in hidden_secs:
        faq = "".join(f'<details><summary>{esc(f.get("q"))}</summary><p>{esc(f.get("a"))}</p></details>' for f in sa["faq"])
        secs.append(f'<section class="faq"><div class="wrap narrow"><div class="sh rv"><span class="eyebrow">Questions</span><h2>Good to know</h2></div><div class="rv">{faq}</div></div></section>')
    end_btn = buy_btn("btn light xl")
    secs.append(f'''<section class="end"><div class="wrap narrow center rv"><h2>{esc(sa.get("headline") or p.get("title"))}</h2>
{f'<p class="pbig">{price}</p>' if price and buy else ''}{end_btn}
{f'<p class="fine">{esc(sa.get("after_purchase"))}</p>' if sa.get("after_purchase") and buy else ''}
{f'<p class="fine">{esc(sa.get("access"))}</p>' if sa.get("access") and buy else ''}</div></section>''')

    note = ""
    if preview and not buy:
        note = ('<div class="pv">Preview: add your checkout link so these buttons take people to your shop.'
                + (' Until then they open your free tool.' if free else '') + '</div>')

    desc = sa.get("subheadline") or b.get("tagline") or ""
    vars_ = (f":root{{--bg:{c['background']};--t:{c['text']};--p:{c['primary']};--on:{c['on_primary']};--h:{c['heading']};"
             f"--a:{c['accent']};--s:{c['secondary']}}}")
    doc_html = f"""<!doctype html>
<html lang="en-AU"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(name)}{' | ' + esc(p.get('title')) if p.get('title') and p.get('title') != name else ''}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(sa.get('headline') or name)}">
<meta property="og:description" content="{esc(desc)}">
<meta name="theme-color" content="{c['primary']}">
<style>{font_css(look)}{vars_}{CSS}</style>
</head><body>
{note}
<header class="nav"><div class="wrap"><a class="mark" href="#top">{mark}</a>{buy_btn("btn sm", esc(cta)) if (buy or free) else ''}</div></header>
<main id="top">
<section class="hero"><div class="glow g1"></div><div class="glow g2"></div><div class="wrap hin">
<div class="hc"><span class="kick">{esc(name)}</span><h1>{esc(sa.get("headline") or p.get("title"))}</h1>
<p class="sub">{esc(sa.get("subheadline") or b.get("tagline") or "")}</p>
<div class="ctas">{buy_btn("btn light xl")}{f'<a class="btn ghost xl" href="{esc(free)}" rel="noopener">Try it free</a>' if free and buy else ''}</div>
{f'<p class="acc">{esc(sa.get("access"))}</p>' if sa.get("access") else ''}</div>
<div class="stage"><div class="phone"><div class="scr"><div class="ph-top"><b>{esc(p.get("title") or name)}</b><small>{esc(p.get("subtitle") or "")}</small></div>{phone}</div></div>
{f'<div class="float"><small>{esc(demo.get("title") or "Example")}</small><b>{esc(demo.get("result"))}</b></div>' if demo.get("result") else ''}</div>
</div></section>
{''.join(secs)}
</main>
<footer class="foot"><div class="wrap"><div><b class="fn">{esc(name)}</b><p>{esc(br.get("bio") or b.get("tagline") or "")}</p></div>
<p class="fine">&copy; {year} {esc(name)}</p></div></footer>
<script>{JS}</script>
</body></html>"""
    return {"index.html": doc_html.encode()}


CSS = """
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--t);font:17px/1.6 var(--fb);-webkit-font-smoothing:antialiased;overflow-x:hidden}
h1,h2,h3{font-family:var(--fh);font-weight:600;line-height:1.08;letter-spacing:-.015em;margin:0;color:var(--h)}
p{margin:0}a{color:inherit}
.wrap{max-width:1120px;margin:0 auto;padding:0 22px}.narrow{max-width:760px}.center{text-align:center}
.eyebrow{display:inline-block;font-size:12px;letter-spacing:.18em;text-transform:uppercase;font-weight:700;color:var(--a);margin-bottom:10px}
.btn{display:inline-flex;align-items:center;gap:10px;background:var(--p);color:var(--on);text-decoration:none;font-weight:700;border-radius:999px;padding:14px 24px;transition:transform .2s,box-shadow .2s;box-shadow:0 10px 24px -12px color-mix(in srgb,var(--p) 80%,#000)}
.btn:hover{transform:translateY(-2px)}.btn.sm{padding:10px 18px;font-size:15px}.btn.xl{padding:18px 30px;font-size:18px}
.btn.light{background:var(--bg);color:var(--p)}.btn.ghost{background:transparent;color:var(--on);box-shadow:inset 0 0 0 2px color-mix(in srgb,var(--on) 60%,transparent)}
.btn .pr{opacity:.8;font-weight:600}
.pv{background:#fff4c7;color:#4a3b00;font-size:14px;text-align:center;padding:10px 16px}
.nav{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(10px);border-bottom:1px solid color-mix(in srgb,var(--t) 10%,transparent)}
.nav .wrap{display:flex;justify-content:space-between;align-items:center;height:66px}
.mark{text-decoration:none;font-family:var(--fh);font-size:22px;color:var(--h);font-weight:600}.mark img{height:40px;display:block}
@keyframes up{from{opacity:0;transform:translateY(22px)}to{opacity:1;transform:none}}
@keyframes drift{0%,100%{transform:translate(0,0)}50%{transform:translate(14px,-10px)}}
@keyframes bob{0%,100%{transform:translateY(0) rotate(-3deg)}50%{transform:translateY(-12px) rotate(-1deg)}}
@keyframes slide{from{opacity:0;transform:translateX(16px)}to{opacity:1;transform:none}}
.hero{position:relative;overflow:hidden;color:var(--on);background:radial-gradient(ellipse 70% 80% at 80% 40%,color-mix(in srgb,var(--p) 72%,#fff) 0%,var(--p) 48%,color-mix(in srgb,var(--p) 72%,#000) 100%);padding:56px 0 64px}
.hero h1{color:var(--on);font-size:clamp(40px,6.4vw,76px);margin:14px 0 16px;animation:up .9s .1s both}
.glow{position:absolute;border-radius:50%;pointer-events:none;animation:drift 9s ease-in-out infinite}
.g1{width:420px;height:420px;right:-140px;top:-140px;background:radial-gradient(circle,color-mix(in srgb,var(--a) 70%,transparent),transparent 65%)}
.g2{width:320px;height:320px;left:-150px;bottom:-80px;background:radial-gradient(circle,color-mix(in srgb,var(--s) 60%,transparent),transparent 65%);animation-delay:-4s}
.hin{position:relative;display:grid;grid-template-columns:1.1fr .9fr;gap:36px;align-items:center}
.kick{font-size:12px;letter-spacing:.2em;text-transform:uppercase;font-weight:700;opacity:.85}
.sub{font-size:clamp(18px,2.1vw,23px);opacity:.92;max-width:32ch;animation:up .9s .2s both}
.ctas{display:flex;gap:12px;flex-wrap:wrap;margin:30px 0 14px;animation:up .9s .3s both}
.acc{font-size:14px;opacity:.75;max-width:44ch}
.stage{position:relative;display:grid;place-items:center;min-height:500px}
.phone{width:270px;height:540px;border-radius:44px;background:#111;padding:11px;box-shadow:0 40px 80px -30px rgba(0,0,0,.6);animation:bob 7s ease-in-out infinite}
.scr{height:100%;border-radius:34px;background:var(--bg);color:var(--t);overflow:hidden;padding:26px 14px 14px;display:flex;flex-direction:column;gap:8px}
.ph-top{padding:4px 6px 10px}.ph-top b{display:block;font-family:var(--fh);font-size:20px;color:var(--h);line-height:1.1}.ph-top small{display:block;font-size:12px;line-height:1.35;opacity:.7;margin-top:4px}
.ps{display:flex;gap:10px;align-items:center;background:#fff;border-radius:16px;padding:10px 12px;box-shadow:0 2px 8px rgba(0,0,0,.06);animation:slide .6s var(--d) both}
.ps i{font-style:normal;width:32px;height:32px;border-radius:10px;display:grid;place-items:center;background:color-mix(in srgb,var(--s) 30%,#fff);flex:none}
.ps b{display:block;font-size:13px;line-height:1.2}.ps small{display:block;font-size:11px;opacity:.65;line-height:1.3}
.float{position:absolute;left:-6px;bottom:52px;background:var(--a);color:#fff;border-radius:18px;padding:14px 18px;max-width:220px;box-shadow:0 20px 40px -18px rgba(0,0,0,.5);animation:up .9s .6s both}
.float small{display:block;font-size:11px;opacity:.85;line-height:1.3}.float b{font-family:var(--fh);font-size:22px;line-height:1.1}
section{padding:72px 0}
.demo{background:var(--a);color:#fff;text-align:center;padding:60px 0}.demo .eyebrow{color:#fff;opacity:.85}
.demo .big{font-family:var(--fh);font-size:clamp(38px,6vw,68px);line-height:1.05;margin:6px 0 12px}.demo .det{max-width:56ch;margin:0 auto;opacity:.92}
.intro p{font-family:var(--fh);font-size:clamp(22px,2.8vw,30px);line-height:1.35;color:var(--h)}
.sh{margin-bottom:28px}.sh h2{font-size:clamp(30px,4.4vw,48px)}
.inside{background:color-mix(in srgb,var(--s) 18%,var(--bg))}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}
.tile{background:#fff;border-radius:22px;padding:22px;display:flex;flex-direction:column;gap:6px;transition:transform .25s,box-shadow .25s;box-shadow:0 2px 10px rgba(0,0,0,.05)}
.tile:hover{transform:translateY(-4px);box-shadow:0 18px 30px -18px rgba(0,0,0,.25)}
.tile i{font-style:normal;font-size:22px;width:46px;height:46px;border-radius:14px;display:grid;place-items:center;background:color-mix(in srgb,var(--a) 18%,#fff);margin-bottom:6px}
.tile b{font-size:18px;color:var(--h)}.tile span{font-size:15px;opacity:.75}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.card{background:#fff;border-radius:26px;padding:30px}.card h3{font-size:28px;margin-bottom:16px}
.card.dark{background:var(--p);color:var(--on)}.card.dark h3{color:var(--on)}
.ticks{list-style:none;padding:0;margin:0;display:grid;gap:12px}
.ticks li{position:relative;padding-left:34px}.ticks li::before{content:"✓";position:absolute;left:0;top:1px;width:22px;height:22px;border-radius:50%;background:var(--a);color:#fff;font-size:13px;display:grid;place-items:center;font-weight:700}
.freebox{background:var(--p);color:var(--on);border-radius:30px;padding:40px;display:flex;justify-content:space-between;align-items:center;gap:24px;flex-wrap:wrap}
.freebox h2{color:var(--on);font-size:clamp(28px,3.6vw,40px);margin-bottom:8px}.freebox .eyebrow{color:var(--on);opacity:.8}.freebox p{opacity:.9;max-width:50ch}
.faq details{background:#fff;border-radius:18px;padding:18px 22px;margin-bottom:10px}
.faq summary{font-weight:700;cursor:pointer;list-style:none;display:flex;justify-content:space-between;gap:12px}.faq summary::after{content:"+";font-size:22px;line-height:1;color:var(--a)}
.faq details[open] summary::after{content:"–"}.faq details p{margin-top:10px;opacity:.85}
.end{background:radial-gradient(ellipse 80% 90% at 50% 0%,color-mix(in srgb,var(--p) 75%,#fff),var(--p) 60%);color:var(--on)}
.end h2{color:var(--on);font-size:clamp(32px,5vw,56px);margin-bottom:12px}.pbig{font-family:var(--fh);font-size:46px;margin-bottom:18px}
.end .fine{opacity:.8;margin-top:16px}
.fine{font-size:14px}
.foot{padding:40px 0;background:color-mix(in srgb,var(--t) 92%,#000);color:#fff}.foot .wrap{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap;align-items:flex-end}
.foot .fn{font-family:var(--fh);font-size:24px}.foot p{opacity:.75;max-width:52ch}
.rv{opacity:0;transform:translateY(22px);transition:opacity .7s cubic-bezier(.2,.7,.2,1),transform .7s cubic-bezier(.2,.7,.2,1)}.rv.in{opacity:1;transform:none}
@media(max-width:860px){.hin{grid-template-columns:1fr}.stage{min-height:auto;padding-top:10px}.phone{width:240px;height:470px}.float{display:none}.grid2{grid-template-columns:1fr}section{padding:56px 0}.freebox{padding:28px}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}.rv{opacity:1;transform:none}}
"""

JS = """(function(){var els=document.querySelectorAll('.rv');if(!('IntersectionObserver' in window)){els.forEach(function(e){e.classList.add('in')});return}
var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{threshold:.12});
els.forEach(function(e,i){e.style.transitionDelay=Math.min(i%6,5)*60+'ms';io.observe(e)})})();"""
