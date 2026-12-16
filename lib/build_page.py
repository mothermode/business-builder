"""The buyer's build page (/b/<token>), rendered in her own look.

Python only injects the look and the build JSON; the page renders and handles
all interaction client-side (tabs, ticks saved on her device, copy buttons).
"""
import html
import json

from engine.interactive import LOOKS, LOOK_BY_ID, palette

GF = {"Fraunces": "Fraunces:opsz,wght@9..144,400;9..144,600", "Cormorant Garamond": "Cormorant+Garamond:wght@500;600", "Bricolage Grotesque": "Bricolage+Grotesque:wght@500;700",
      "DM Serif Display": "DM+Serif+Display", "Libre Baskerville": "Libre+Baskerville:wght@400;700", "Lora": "Lora:wght@500;600",
      "Manrope": "Manrope:wght@400;600;700", "Nunito": "Nunito:wght@400;700", "Outfit": "Outfit:wght@400;600", "DM Sans": "DM+Sans:wght@400;500;700"}


def render(token, b):
    look = LOOK_BY_ID.get(b.get("look")) or LOOKS["looks"][0]
    own = (b.get("product") or {}).get("colors") or {}
    c = palette({"look": look["id"], "colors": own})
    fh, fb = LOOKS["fonts"][look["heading"]]["family"], LOOKS["fonts"][look["body"]]["family"]
    fams = "&".join("family=" + GF[f] for f in dict.fromkeys([fh, fb]) if f in GF)
    data = json.dumps({"token": token, "b": b, "colors": {**(look.get("colors") or {}), **own}, "fh": fh, "fb": fb},
                      ensure_ascii=False).replace("</", "<\\/")
    name = html.escape(b.get("name") or "Your business")
    css_vars = (f":root{{--p:{c['primary']};--bg:{c['background']};--t:{c['text']};--a:{c['accent']};--s:{c['secondary']};"
                f"--on:{c['on_primary']};--fh:'{fh}',Georgia,serif;--fb:'{fb}',system-ui,sans-serif}}")
    return (TEMPLATE.replace("{{NAME}}", name).replace("{{FONTS}}", fams)
            .replace("/*VARS*/", css_vars).replace("{{DATA}}", data))


TEMPLATE = r"""<!doctype html><html lang="en-AU"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex"><title>{{NAME}} | Your Launchwell build</title>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{{FONTS}}&display=swap">
<style>
/*VARS*/
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--t);font:16px/1.55 var(--fb);-webkit-font-smoothing:antialiased;overflow-x:hidden}
h1,h2,h3,h4{font-family:var(--fh);font-weight:600;margin:0;line-height:1.08;letter-spacing:-.015em}
p{margin:0}button{font:inherit;color:inherit;cursor:pointer}
.mix-s{background:color-mix(in srgb,var(--s) 22%,var(--bg))}
@keyframes up{from{opacity:0;transform:translateY(22px)}to{opacity:1;transform:none}}
@keyframes float{0%,100%{transform:translateY(0) rotateY(-14deg) rotateX(6deg)}50%{transform:translateY(-12px) rotateY(-10deg) rotateX(4deg)}}
@keyframes drift{0%,100%{transform:translate(0,0)}50%{transform:translate(14px,-10px)}}
@keyframes pop{0%{transform:scale(.7);opacity:0}70%{transform:scale(1.06)}100%{transform:scale(1);opacity:1}}
@keyframes fall{to{transform:translate3d(var(--dx),110vh,0) rotate(720deg)}}
.rv{opacity:0;transform:translateY(22px);transition:opacity .7s cubic-bezier(.2,.7,.2,1),transform .7s cubic-bezier(.2,.7,.2,1)}.rv.in{opacity:1;transform:none}

/* hero */
.hero{position:relative;overflow:hidden;color:var(--t);background:var(--bg);padding:28px 22px 0;border-bottom:1px solid color-mix(in srgb,var(--t) 10%,transparent)}.hero .glow{display:none}.hero h1{color:var(--p)}
.glow{position:absolute;border-radius:50%;filter:blur(10px);pointer-events:none;animation:drift 9s ease-in-out infinite}
.g1{width:380px;height:380px;right:-120px;top:-120px;background:radial-gradient(circle,color-mix(in srgb,var(--a) 70%,transparent),transparent 65%)}
.g2{width:300px;height:300px;left:-140px;bottom:-60px;background:radial-gradient(circle,color-mix(in srgb,var(--s) 60%,transparent),transparent 65%);animation-delay:-4s}
.hin{position:relative;max-width:1120px;margin:0 auto;display:grid;grid-template-columns:1.05fr .95fr;gap:30px;align-items:center;min-height:560px}
.kick{font-size:12px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;opacity:.85;display:inline-flex;gap:10px;align-items:center}
.kick::before{content:"";width:26px;height:1px;background:currentColor}
.hero h1{font-size:clamp(46px,7.4vw,92px);margin:18px 0 14px;animation:up .9s .1s both}
.hero .tag{font-size:clamp(18px,2vw,22px);opacity:.9;max-width:30ch;animation:up .9s .2s both}
.cta{display:flex;gap:12px;flex-wrap:wrap;margin:30px 0 10px;animation:up .9s .3s both}
.b1,.b2{display:inline-flex;align-items:center;gap:8px;border-radius:999px;padding:15px 24px;font-weight:600;text-decoration:none;border:0;transition:transform .2s,box-shadow .2s}
.b1{background:var(--p);color:var(--on)}.b2{background:transparent;color:var(--t);border:1.5px solid color-mix(in srgb,var(--t) 28%,transparent)}
.b1:hover,.b2:hover{transform:translateY(-2px)}
.facts{display:flex;gap:10px;flex-wrap:wrap;margin-top:18px;animation:up .9s .4s both}
.facts span{font-size:13px;padding:7px 13px;border-radius:999px;background:color-mix(in srgb,var(--p) 10%,transparent)}
.stage{position:relative;height:600px;align-self:end}
.start{list-style:none;margin:26px 0 6px;padding:0;display:grid;gap:12px;max-width:520px}
.start li{background:#fff;border-radius:20px;padding:16px 18px;display:grid;grid-template-columns:34px 1fr;gap:4px 12px;align-items:start;box-shadow:0 1px 0 color-mix(in srgb,var(--t) 8%,transparent)}
.start .n{grid-row:1/4;width:34px;height:34px;border-radius:50%;background:var(--p);color:var(--on);display:grid;place-items:center;font-weight:700}
.start b{font-size:18px}.start p{margin:0;opacity:.75;font-size:15px}.start .row{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
.start .b1,.start .b2{padding:12px 18px;font-size:15px;cursor:pointer;font-family:inherit}.start-after{max-width:520px;opacity:.75;font-size:15px;margin:14px 0 0}
.phone{position:absolute;left:50%;bottom:-40px;margin-left:-160px;width:320px;height:640px;border-radius:52px;background:#0c0f14;padding:12px;box-shadow:0 30px 60px rgba(0,0,0,.18)}
.phone{padding-top:34px}.phone::before{content:"";position:absolute;top:12px;left:50%;width:84px;height:16px;margin-left:-42px;border-radius:20px;background:#0c0f14;z-index:2}
.phone iframe{width:100%;height:100%;border:0;border-radius:41px;background:var(--bg)}
.chip-f{display:none;position:absolute;z-index:3;background:var(--bg);color:var(--t);border-radius:18px;padding:12px 16px;box-shadow:0 18px 40px rgba(0,0,0,.25);font-size:13px;animation:pop .7s both}
.chip-f b{display:block;font-family:var(--fh);font-size:22px;color:var(--p)}
.cf1{left:-3%;top:380px;animation-delay:.6s}.cf2{right:-3%;top:110px;animation-delay:.8s}.cf3{right:-1%;bottom:100px;animation-delay:1s}

/* tabs */
.tabs{position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(14px);border-bottom:1px solid color-mix(in srgb,var(--t) 10%,transparent)}
.tabs .in{max-width:1120px;margin:0 auto;display:flex;gap:6px;overflow-x:auto;padding:12px 22px;scrollbar-width:none}.tabs .in::-webkit-scrollbar{display:none}
.tabs button{border:0;background:transparent;white-space:nowrap;padding:10px 16px;border-radius:999px;font-weight:600;font-size:15px;color:color-mix(in srgb,var(--t) 70%,transparent);transition:all .25s}
.tabs button.on{background:var(--p);color:var(--on);box-shadow:0 8px 18px color-mix(in srgb,var(--p) 35%,transparent)}
.tabs{display:none}
main{max-width:1120px;margin:0 auto;padding:26px 16px 60px;display:grid;gap:12px}
.panel{background:color-mix(in srgb,var(--bg) 60%,#fff);border:1px solid color-mix(in srgb,var(--t) 10%,transparent);border-radius:24px;scroll-margin-top:12px;min-width:0}
.ph{width:100%;display:flex;align-items:center;gap:14px;text-align:left;background:transparent;border:0;padding:18px 20px;font:inherit;color:inherit;cursor:pointer}
.ph .num{flex:none;width:32px;height:32px;border-radius:50%;display:grid;place-items:center;font-weight:700;font-size:14px;background:color-mix(in srgb,var(--p) 12%,transparent);color:var(--p)}
.ph b{display:block;font-family:var(--fh);font-size:21px;line-height:1.15}.ph small{display:block;opacity:.7;font-size:14px;margin-top:3px}
.ph .tw{flex:1;min-width:0}.ph .chev{flex:none;width:12px;height:12px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(45deg);transition:transform .2s;opacity:.55;margin-right:4px}
.panel.on .ph .chev{transform:rotate(-135deg)}.panel.on .ph .num{background:var(--p);color:var(--on)}
.pb{display:none;padding:6px 20px 26px;min-width:0}.panel.on .pb{display:block;animation:up .35s both}
.toc{padding:4px 4px 10px;scroll-margin-top:12px}.toc>b{display:block;font-family:var(--fh);font-size:22px;margin:0 4px 10px}.toc div{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.toc button{display:flex;gap:10px;align-items:center;text-align:left;background:color-mix(in srgb,var(--bg) 60%,#fff);border:1px solid color-mix(in srgb,var(--t) 10%,transparent);border-radius:16px;padding:11px 12px;font:inherit;font-size:15px;font-weight:600;color:inherit;cursor:pointer;line-height:1.2}
.toc button span{flex:none;width:26px;height:26px;border-radius:50%;display:grid;place-items:center;font-size:12px;font-weight:700;background:color-mix(in srgb,var(--p) 12%,transparent);color:var(--p)}
.totop{display:block;margin:22px auto 0;background:transparent;border:0;font:inherit;font-weight:600;color:var(--p);cursor:pointer;padding:10px}
@media(min-width:900px){.toc div{grid-template-columns:repeat(5,1fr)}}
.jsheet{position:fixed;inset:0;z-index:40;background:rgba(0,0,0,.35);display:none;align-items:flex-end}.jsheet.on{display:flex}
.jsheet div{background:var(--bg);width:100%;max-width:520px;margin:0 auto;border-radius:24px 24px 0 0;padding:18px 16px calc(18px + env(safe-area-inset-bottom));max-height:80vh;overflow:auto}
.jsheet h3{margin:4px 6px 10px;font-size:22px}.jsheet button{display:flex;gap:12px;align-items:center;width:100%;text-align:left;background:transparent;border:0;border-top:1px solid color-mix(in srgb,var(--t) 10%,transparent);padding:14px 6px;font:inherit;font-size:17px;color:inherit;cursor:pointer}
.jsheet button span{flex:none;width:28px;height:28px;border-radius:50%;display:grid;place-items:center;font-size:13px;font-weight:700;background:color-mix(in srgb,var(--p) 12%,transparent);color:var(--p)}
.resume{display:inline-flex;gap:8px;align-items:center;margin-top:14px;border:0;border-radius:999px;padding:11px 16px;font:inherit;font-weight:600;background:color-mix(in srgb,var(--p) 12%,transparent);color:var(--p);cursor:pointer}
@media(max-width:720px){.pb{padding:4px 14px 22px}.ph{padding:16px 14px}.pb .sh h2{font-size:26px}}
.sh{display:flex;justify-content:space-between;align-items:end;gap:20px;margin:0 0 26px;flex-wrap:wrap}
.sh h2{font-size:clamp(36px,5vw,56px);color:var(--p)}.sh p{max-width:46ch;opacity:.8}
.eyebrow{font-size:12px;letter-spacing:.18em;text-transform:uppercase;font-weight:700;color:var(--a);margin-bottom:10px;display:block}

/* bento */
.bento{display:grid;grid-template-columns:repeat(6,1fr);gap:16px}
.bx{background:#fff;border-radius:28px;padding:26px;position:relative;overflow:hidden;box-shadow:0 2px 0 color-mix(in srgb,var(--t) 6%,transparent)}
.bx h3{font-size:26px;margin-bottom:12px}
.bx.dark{background:var(--p);color:var(--on)}.bx.dark h3{color:var(--on)}.bx.acc{background:color-mix(in srgb,var(--a) 18%,#fff)}.bx.soft{background:color-mix(in srgb,var(--s) 26%,#fff)}
.c2{grid-column:span 2}.c3{grid-column:span 3}.c4{grid-column:span 4}.c6{grid-column:span 6}
.who{font-family:var(--fh);font-size:clamp(26px,3vw,36px);line-height:1.15}
.ticks{list-style:none;padding:0;margin:14px 0 0;display:grid;gap:8px}.ticks li{display:flex;gap:10px}.ticks li::before{content:"";flex:none;width:20px;height:20px;margin-top:2px;border-radius:50%;background:var(--a) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20'%3E%3Cpath d='M5 10.5l3 3 7-7' fill='none' stroke='white' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/16px no-repeat}
.ba{display:grid;grid-template-columns:1fr 1fr;gap:14px}.ba>div{border-radius:20px;padding:18px}.ba .bef{background:color-mix(in srgb,var(--t) 6%,transparent)}.ba .aft{background:var(--p);color:var(--on)}
.ba small{display:block;font-size:11px;letter-spacing:.16em;text-transform:uppercase;font-weight:700;margin-bottom:10px;opacity:.75}.ba ul{margin:0;padding-left:18px}.ba li{margin-bottom:6px}
.ladder{display:flex;align-items:end;gap:12px;height:250px;margin-top:8px}
.rung{flex:1;border-radius:18px 18px 8px 8px;padding:14px;display:flex;flex-direction:column;justify-content:flex-end;color:var(--on);background:var(--p);transform-origin:bottom;transform:scaleY(.2);opacity:0;transition:transform .9s cubic-bezier(.2,.7,.2,1),opacity .6s}
.in .rung{transform:none;opacity:1}.rung:nth-child(1){height:46%;background:color-mix(in srgb,var(--p) 55%,var(--s))}.rung:nth-child(2){height:70%;transition-delay:.12s;background:color-mix(in srgb,var(--p) 80%,var(--a))}.rung:nth-child(3){height:100%;transition-delay:.24s}
.rung b{font-family:var(--fh);font-size:28px;line-height:1}.rung span{font-size:13px;opacity:.85}.rung em{font-style:normal;font-size:11px;letter-spacing:.12em;text-transform:uppercase;opacity:.75}
.chips{display:flex;flex-wrap:wrap;gap:8px}.chips span{padding:9px 14px;border-radius:999px;background:var(--bg);font-weight:600;font-size:14px}
.bx.dark .chips span{background:color-mix(in srgb,var(--on) 14%,transparent)}
.pillar{border-radius:22px;padding:22px;background:var(--bg);display:flex;flex-direction:column;gap:8px}.pillar .n{font-family:var(--fh);font-size:46px;line-height:1;color:var(--a)}.pillar small{opacity:.7;font-size:14px}
.quote{font-family:var(--fh);font-size:clamp(22px,2.6vw,30px);line-height:1.25}
.metric{display:flex;flex-direction:column;gap:4px;padding:16px;border-radius:18px;background:color-mix(in srgb,var(--on) 10%,transparent)}.metric b{font-family:var(--fh);font-size:21px}.metric span{font-size:14px;opacity:.8}

/* product */
.prod{display:grid;grid-template-columns:380px 1fr;gap:40px;align-items:start}.prod>*{min-width:0}
.prod .phone{position:relative;left:auto;bottom:auto;margin:0 auto;animation:none;transform:none}
.scr{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px;margin:22px 0}
.scr div{background:#fff;border-radius:20px;padding:16px 18px;display:flex;gap:14px;align-items:center}
.ic{flex:none;width:42px;height:42px;border-radius:14px;display:grid;place-items:center;background:color-mix(in srgb,var(--a) 20%,#fff);font-size:19px}
.scr b{display:block;line-height:1.2}.scr small{opacity:.65;font-size:13px;text-transform:capitalize}
.note{border-radius:20px;padding:18px 20px;background:color-mix(in srgb,var(--s) 25%,#fff);font-size:15px;margin-top:14px}

/* brand */
.logos{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.lg{border-radius:28px;min-height:240px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;text-align:center;padding:26px}
.lg b{font-family:var(--fh);font-size:clamp(34px,4.6vw,56px);font-weight:600;line-height:1}.lg span{font-size:15px;opacity:.8}
.lg.a{background:var(--p);color:var(--on)}.lg.b{background:#fff;color:var(--p)}
.sws{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}
.sw{border:0;border-radius:22px;height:150px;padding:14px;display:flex;flex-direction:column;justify-content:flex-end;text-align:left;box-shadow:inset 0 0 0 1px rgba(0,0,0,.06);transition:transform .2s}
.sw:hover{transform:translateY(-4px)}.sw b{font-size:14px}.sw code{font-size:12px;opacity:.85}
.spec{display:grid;grid-template-columns:auto 1fr;gap:26px;align-items:center}.spec .aa{font-family:var(--fh);font-size:120px;line-height:.9;color:var(--p)}
.words{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:18px}.words span{font-family:var(--fh);font-size:28px;padding:8px 20px;border-radius:999px;background:var(--bg)}
.sa{display:grid;grid-template-columns:1fr 1fr;gap:14px}.sa div{border-radius:20px;padding:16px 18px}.sa .y{background:color-mix(in srgb,var(--s) 30%,#fff)}.sa .n{background:color-mix(in srgb,var(--t) 6%,transparent)}
.sa small{display:block;font-weight:700;font-size:12px;letter-spacing:.14em;text-transform:uppercase;margin-bottom:8px}.sa p{margin:0 0 8px;font-size:15px}.sa .n p{text-decoration:line-through;text-decoration-color:color-mix(in srgb,var(--t) 40%,transparent);opacity:.75}
.ig{background:#fff;border-radius:28px;padding:22px;color:#111;font-family:system-ui,sans-serif}
.ig .top{display:flex;gap:16px;align-items:center}.av{width:76px;height:76px;border-radius:50%;padding:3px;background:conic-gradient(var(--a),var(--p),var(--s),var(--a))}.av i{display:grid;place-items:center;width:100%;height:100%;border-radius:50%;background:var(--p);color:var(--on);font-family:var(--fh);font-style:normal;font-size:26px;border:3px solid #fff}
.ig .st{display:flex;gap:18px;font-size:13px}.ig .st b{display:block;font-size:16px}
.ig .bio{margin:14px 0 6px;font-size:14px;line-height:1.45}.ig .lnk{color:#00376b;font-size:14px;font-weight:600}
.posts{display:flex;gap:14px;overflow-x:auto;scroll-snap-type:x mandatory;padding:6px 2px 18px;scrollbar-width:none}.posts::-webkit-scrollbar{display:none}
.post{flex:0 0 250px;aspect-ratio:4/5;scroll-snap-align:start;border:0;border-radius:24px;padding:22px;display:flex;flex-direction:column;justify-content:space-between;text-align:left;position:relative;overflow:hidden;transition:transform .25s}
.post:hover{transform:translateY(-5px) rotate(-.6deg)}
.post b{font-family:var(--fh);font-size:25px;line-height:1.12;font-weight:600;position:relative}.post small{font-size:11px;letter-spacing:.16em;text-transform:uppercase;font-weight:700;position:relative;opacity:.8}
.post::after{content:"";position:absolute;width:180px;height:180px;border-radius:50%;right:-60px;bottom:-60px;background:currentColor;opacity:.08}
.post.p0{background:var(--p);color:var(--on)}.post.p1{background:color-mix(in srgb,var(--a) 22%,#fff);color:var(--t)}.post.p2{background:#fff;color:var(--p)}.post.p3{background:color-mix(in srgb,var(--s) 35%,#fff);color:var(--t)}
.post .go{position:relative;font-size:13px;font-weight:600}

/* sales mock */
.browser{border-radius:22px;overflow:hidden;box-shadow:0 40px 90px rgba(0,0,0,.16);background:#fff}
.bbar{display:flex;align-items:center;gap:7px;padding:12px 16px;background:#f2f2f3}.bbar i{width:11px;height:11px;border-radius:50%;background:#ddd}.bbar i:nth-child(1){background:#ff5f57}.bbar i:nth-child(2){background:#febc2e}.bbar i:nth-child(3){background:#28c840}
.bbar span{flex:1;margin-left:12px;background:#fff;border-radius:8px;padding:5px 12px;font-size:12px;color:#777}
.sp{background:var(--bg);color:var(--t)}
.sp-h{padding:70px 40px 60px;text-align:center;position:relative;overflow:hidden}
.sp-h::before{content:"";position:absolute;inset:auto -10% -60% -10%;height:120%;background:radial-gradient(ellipse at center,color-mix(in srgb,var(--a) 25%,transparent),transparent 60%)}
.sp-h>*{position:relative}.sp-h h3{font-size:clamp(34px,5vw,60px);color:var(--p);max-width:16ch;margin:0 auto 16px}.sp-h p{font-size:19px;max-width:40ch;margin:0 auto 26px;opacity:.85}
.price{display:inline-flex;align-items:center;gap:14px;background:var(--p);color:var(--on);border-radius:999px;padding:8px 8px 8px 22px;font-weight:600}.price b{background:var(--bg);color:var(--p);border-radius:999px;padding:10px 18px}
.sp-b{padding:10px 40px 50px;display:grid;grid-template-columns:1fr 1fr;gap:20px}
.sp-card{background:#fff;border-radius:22px;padding:24px}.sp-card h4{font-size:22px;color:var(--p);margin-bottom:12px}
.faq details{border-top:1px solid color-mix(in srgb,var(--t) 12%,transparent);padding:14px 0}.faq summary{font-weight:600;cursor:pointer;list-style:none;display:flex;justify-content:space-between}.faq summary::after{content:"+";color:var(--a);font-size:20px;transition:transform .2s}.faq details[open] summary::after{transform:rotate(45deg)}.faq p{margin-top:8px;opacity:.8}
.cpy{position:absolute;top:12px;right:12px;border:0;border-radius:999px;background:color-mix(in srgb,var(--p) 12%,transparent);color:var(--p);font-size:12px;font-weight:700;padding:6px 12px;opacity:0;transition:opacity .2s}
.cb{position:relative}.cb:hover .cpy,.cb:focus-within .cpy{opacity:1}@media(hover:none){.cpy{opacity:1}}

/* steps + days */
.prow{display:flex;align-items:center;gap:18px;background:#fff;border-radius:24px;padding:18px 22px;margin-bottom:20px}
.ring{width:72px;height:72px;flex:none;position:relative;display:grid;place-items:center}.ring svg{position:absolute;inset:0;transform:rotate(-90deg)}.ring circle{fill:none;stroke-width:7}.ring .bgc{stroke:color-mix(in srgb,var(--t) 10%,transparent)}.ring .fg{stroke:var(--a);stroke-linecap:round;transition:stroke-dashoffset .8s cubic-bezier(.2,.7,.2,1)}.ring b{font-family:var(--fh);font-size:18px}
.prow h3{font-size:24px}.prow p{opacity:.7;font-size:15px}
.steps{display:grid;gap:12px}
.step{display:flex;gap:16px;align-items:flex-start;background:#fff;border-radius:22px;padding:20px 22px;border:0;text-align:left;width:100%;transition:transform .2s,background .3s}
.step:hover{transform:translateX(4px)}.box{flex:none;width:30px;height:30px;border-radius:10px;border:2px solid color-mix(in srgb,var(--t) 25%,transparent);display:grid;place-items:center;transition:all .25s}
.step.done .box{background:var(--a);border-color:var(--a)}.step.done .box::after{content:"";width:12px;height:7px;border-left:2.5px solid #fff;border-bottom:2.5px solid #fff;transform:rotate(-45deg) translate(1px,-1px)}
.step.done{background:color-mix(in srgb,var(--s) 18%,#fff)}.step.done b{text-decoration:line-through;text-decoration-color:color-mix(in srgb,var(--t) 35%,transparent)}
.step b{display:block;font-size:18px;margin-bottom:3px}.step span{opacity:.78;font-size:15px}.step .n{font-family:var(--fh);font-size:30px;line-height:1;color:var(--a);min-width:34px}
.days{display:grid;grid-template-columns:repeat(7,1fr);gap:12px}
.day{border:0;border-radius:22px;background:#fff;padding:16px;min-height:170px;display:flex;flex-direction:column;gap:6px;text-align:left;position:relative;transition:transform .2s,background .3s,color .3s}
.day:hover{transform:translateY(-4px)}.day small{font-size:11px;letter-spacing:.14em;text-transform:uppercase;font-weight:700;color:var(--a)}
.day b{font-family:var(--fh);font-size:19px;line-height:1.15}.day span{font-size:13px;opacity:.75}
.day.today{box-shadow:0 0 0 3px var(--a),0 18px 34px color-mix(in srgb,var(--a) 30%,transparent)}
.day.done{background:var(--p);color:var(--on)}.day.done small{color:var(--on);opacity:.8}.day.done::after{content:"✓";position:absolute;right:14px;top:12px;font-size:18px}
.toast{position:fixed;left:50%;bottom:24px;transform:translate(-50%,30px);opacity:0;background:var(--t);color:var(--bg);padding:12px 20px;border-radius:999px;font-size:14px;font-weight:600;transition:all .3s;z-index:50}.toast.on{transform:translate(-50%,0);opacity:1}
/* membership */
.mhero{background:var(--p);color:var(--on);border-radius:32px;padding:34px;display:grid;grid-template-columns:1.1fr 1fr;gap:28px;position:relative;overflow:hidden}
.mhero::after{content:"";position:absolute;width:380px;height:380px;right:-120px;top:-140px;border-radius:50%;background:radial-gradient(circle,color-mix(in srgb,var(--a) 50%,transparent),transparent 65%);pointer-events:none}
.mhero h2{font-size:clamp(34px,4.4vw,52px);color:var(--on);margin-bottom:12px}.mhero p{opacity:.9;max-width:460px}
.mprice{display:flex;align-items:baseline;gap:10px;margin:22px 0 16px}.mprice b{font-family:var(--fh);font-size:54px;line-height:1}.mprice span{opacity:.8;font-size:15px}
.btn.mjoin{background:var(--bg);color:var(--p);box-shadow:0 14px 30px rgba(0,0,0,.25)}
.mperks{display:grid;grid-template-columns:1fr 1fr;gap:12px;position:relative;z-index:1}
.mperks div{background:color-mix(in srgb,var(--on) 10%,transparent);border:1px solid color-mix(in srgb,var(--on) 18%,transparent);border-radius:22px;padding:18px;display:flex;flex-direction:column;gap:6px}
.mperks i{font-style:normal;font-size:26px}.mperks b{font-size:17px}.mperks span{font-size:14px;opacity:.85;line-height:1.45}
.mstat{background:var(--p);color:var(--on);border-radius:28px;padding:26px 28px;display:flex;justify-content:space-between;align-items:center;gap:18px;flex-wrap:wrap}
.mstat h3{font-size:30px;color:var(--on);margin-bottom:6px}.mstat .btn.gh{color:var(--on);border-color:color-mix(in srgb,var(--on) 40%,transparent)}.mstat .btn:not(.gh){background:var(--bg);color:var(--p)}
.mtabs{display:flex;gap:8px;overflow-x:auto;margin-top:22px;scrollbar-width:none}.mtabs button{border:0;border-radius:999px;padding:10px 16px;background:#fff;font-weight:600;white-space:nowrap}.mtabs button.on{background:var(--p);color:var(--on)}
.move{margin-top:12px;font-size:15px;background:color-mix(in srgb,var(--bg) 70%,#fff);border-radius:14px;padding:12px 14px}
.mdates{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}.mdates div{border-left:3px solid var(--a);padding:4px 0 4px 14px;display:flex;flex-direction:column;gap:4px}
.mdates em{font-style:normal;font-size:12px;letter-spacing:.12em;text-transform:uppercase;font-weight:700;color:var(--a)}.mdates span{font-size:14px;opacity:.8}
.midea{display:grid;grid-template-columns:1fr auto;gap:24px;align-items:center;background:color-mix(in srgb,var(--a) 16%,#fff)}
.mbuild{display:flex;flex-direction:column;align-items:center;gap:6px;text-align:center;background:#fff;border-radius:24px;padding:20px 22px}.mbuild small{opacity:.65}.mbuild b{font-family:var(--fh);font-size:40px;color:var(--p);line-height:1;margin-bottom:8px}
.xrow{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;background:#fff;border-radius:24px;padding:18px 22px;margin-bottom:12px}.xrow b{display:block;font-size:20px}.xrow span:not(.eyebrow){opacity:.75;font-size:15px}.xrow.wait{border:2px dashed color-mix(in srgb,var(--p) 30%,transparent);background:transparent}
.site-frame{width:100%;height:640px;border:0;display:block;background:#fff}
.wsteps{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:18px}.wsteps .bx{display:flex;flex-direction:column;gap:10px}
.wsteps .n{width:34px;height:34px;border-radius:50%;background:var(--a);color:#fff;display:grid;place-items:center;font-weight:700}
.wsteps h3{font-size:22px}.wsteps p{opacity:.8;font-size:15px}
.wsteps input{font:inherit;border:1px solid color-mix(in srgb,var(--t) 20%,transparent);border-radius:14px;padding:12px 14px;background:var(--bg);width:100%}
.wroute{border-top:1px solid color-mix(in srgb,var(--t) 12%,transparent);padding-top:10px;font-size:15px}.wroute b{display:block}
.wup{display:grid;grid-template-columns:1.1fr .9fr;gap:24px;align-items:center}
.wup .mprice{margin:16px 0}
@media(max-width:900px){.wsteps,.wup{grid-template-columns:1fr}.site-frame{height:520px}}
.samplebar{background:#fff4c7;color:#3d3200;font-size:15px;text-align:center;padding:12px 18px;line-height:1.5}.samplebar a{color:inherit;font-weight:700}
.xform{display:grid;gap:14px;max-width:720px}.xform label{display:grid;gap:6px;font-weight:600}.xform small{font-weight:400;opacity:.6}
.xform input:not([type]),.xform textarea{font:inherit;font-weight:400;border:1px solid color-mix(in srgb,var(--t) 20%,transparent);border-radius:14px;padding:12px 14px;background:var(--bg)}
.xform .xagree{display:flex;gap:10px;align-items:flex-start;font-weight:400;font-size:14px;opacity:.85}.xform .xagree input{margin-top:3px;width:18px;height:18px;accent-color:var(--p)}.xform .btn{justify-self:start}
@media(max-width:900px){#p-member .rs-stats{grid-template-columns:1fr 1fr!important}.mhero{grid-template-columns:1fr;padding:26px}.midea{grid-template-columns:1fr}.mperks{grid-template-columns:1fr 1fr}}
.sheet{position:fixed;inset:0;z-index:40;background:rgba(0,0,0,.45);display:none;align-items:flex-end;justify-content:center}.sheet.on{display:flex}
.sheet .in{background:var(--bg);width:min(560px,100%);border-radius:28px 28px 0 0;padding:26px 24px 30px;animation:up .35s both;max-height:85vh;overflow:auto}
.sheet h3{font-size:28px;color:var(--p);margin:6px 0 14px}.sheet pre{white-space:pre-wrap;font:15px/1.6 var(--fb);background:#fff;border-radius:16px;padding:16px;margin:0 0 14px}
.btn{display:inline-flex;align-items:center;justify-content:center;border:0;border-radius:999px;background:var(--p);color:var(--on);padding:13px 22px;font-weight:600;text-decoration:none}
.btn.gh{background:transparent;color:var(--t);border:1px solid color-mix(in srgb,var(--t) 25%,transparent)}
.confetti{position:fixed;inset:0;pointer-events:none;z-index:60;overflow:hidden}.confetti i{position:absolute;top:-20px;width:9px;height:14px;border-radius:2px;animation:fall 1.9s cubic-bezier(.3,.5,.4,1) forwards}
.filt{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 18px}.filt button{border:0;border-radius:999px;padding:9px 15px;font-weight:600;font-size:14px;background:#fff;transition:all .2s}.filt button.on{background:var(--t);color:var(--bg)}
.cal{display:grid;grid-template-columns:repeat(7,1fr);gap:10px}
.cal .wk{grid-column:1/-1;font-size:12px;letter-spacing:.16em;text-transform:uppercase;font-weight:700;opacity:.55;margin:10px 0 -2px}
.cd{border:0;border-radius:20px;background:#fff;padding:12px 12px 14px;min-height:150px;display:flex;flex-direction:column;gap:8px;text-align:left;position:relative;transition:transform .2s,box-shadow .2s,opacity .3s}
.cd:hover{transform:translateY(-4px);box-shadow:0 16px 30px rgba(0,0,0,.08)}
.cd .dn{font-family:var(--fh);font-size:26px;line-height:1;color:var(--p)}.cd b{font-size:14px;line-height:1.3}
.fm{align-self:flex-start;font-size:10px;letter-spacing:.12em;text-transform:uppercase;font-weight:700;padding:4px 8px;border-radius:999px}
.f-Reel{background:var(--p);color:var(--on)}.f-Carousel{background:color-mix(in srgb,var(--a) 25%,#fff);color:var(--t)}.f-Story{background:color-mix(in srgb,var(--s) 40%,#fff);color:var(--t)}.f-Pin{background:var(--t);color:var(--bg)}
.cd .pl{margin-top:auto;font-size:11px;opacity:.6;display:flex;gap:6px;align-items:center}.cd .pl i{width:8px;height:8px;border-radius:50%;flex:none}
.cd.done{opacity:.55}.cd.done::after{content:"Posted";position:absolute;right:10px;top:12px;font-size:10px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--a)}
.cd.today{box-shadow:0 0 0 3px var(--a),0 16px 30px color-mix(in srgb,var(--a) 28%,transparent)}
.cd.hide{display:none}
.sheet .lbl{font-size:11px;letter-spacing:.16em;text-transform:uppercase;font-weight:700;opacity:.6;margin:16px 0 6px;display:block}
.sheet .showbox{background:color-mix(in srgb,var(--s) 25%,#fff);border-radius:16px;padding:14px 16px}
.mail{background:#fff;border-radius:22px;overflow:hidden}.mail+.mail{margin-top:12px}
.mail summary{list-style:none;cursor:pointer;display:flex;gap:14px;align-items:center;padding:16px 20px}.mail summary::-webkit-details-marker{display:none}
.mail .av2{flex:none;width:42px;height:42px;border-radius:50%;background:var(--p);color:var(--on);display:grid;place-items:center;font-family:var(--fh)}
.mail .ms{flex:1;min-width:0}.mail .ms b{display:block}.mail .ms span{display:block;font-size:14px;opacity:.65;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mail .mb{padding:4px 20px 20px 76px;position:relative}.mail pre{white-space:pre-wrap;font:15px/1.65 var(--fb);margin:0 0 12px}
@media(max-width:900px){.cal{grid-template-columns:1fr 1fr}.cal .wk{margin-top:6px}.mail .mb{padding-left:20px}}
.sheet .in.wide{width:min(920px,100%)}
.pv{display:grid;grid-template-columns:300px 1fr;gap:26px;align-items:start}
.frame{position:relative;border-radius:26px;overflow:hidden;background:var(--p);color:var(--on);box-shadow:0 24px 50px rgba(0,0,0,.25)}
.frame.r{aspect-ratio:9/16}.frame.c{aspect-ratio:4/5}.frame.pn{aspect-ratio:2/3}
.frame::before{content:"";position:absolute;width:260px;height:260px;right:-90px;top:-90px;border-radius:50%;background:radial-gradient(circle,color-mix(in srgb,var(--a) 70%,transparent),transparent 65%)}
.frame::after{content:"";position:absolute;width:220px;height:220px;left:-80px;bottom:-80px;border-radius:50%;background:radial-gradient(circle,color-mix(in srgb,var(--s) 55%,transparent),transparent 65%)}
.beat{position:absolute;inset:0;z-index:1;display:flex;align-items:center;justify-content:center;text-align:center;padding:28px;font-family:var(--fh);font-size:27px;line-height:1.15;opacity:0;transform:translateY(14px) scale(.98);transition:opacity .45s,transform .45s}
.beat.on{opacity:1;transform:none}.beat.h{font-size:32px}
.frame .tag2{position:absolute;z-index:2;left:16px;top:14px;font-size:10px;letter-spacing:.16em;text-transform:uppercase;font-weight:700;opacity:.8}
.frame .bars{position:absolute;z-index:2;left:12px;right:12px;top:8px;display:flex;gap:4px}.frame .bars i{flex:1;height:3px;border-radius:3px;background:color-mix(in srgb,var(--on) 30%,transparent);overflow:hidden}.frame .bars i b{display:block;height:100%;width:0;background:var(--on)}
.frame .bars i.done b{width:100%}.frame .bars i.now b{animation:grow 1.8s linear forwards}@keyframes grow{to{width:100%}}
.slides{position:absolute;inset:0;z-index:1;display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none}.slides::-webkit-scrollbar{display:none}
.slide{flex:0 0 100%;scroll-snap-align:start;display:flex;flex-direction:column;justify-content:center;padding:30px 26px;font-family:var(--fh);font-size:25px;line-height:1.2;position:relative}
.slide:nth-child(even){background:var(--bg);color:var(--p)}.slide .sn{position:absolute;right:16px;bottom:14px;font-family:var(--fb);font-size:11px;opacity:.6}
.slide:first-child{font-size:31px}.frame .dots2{position:absolute;z-index:2;bottom:12px;left:0;right:0;display:flex;gap:5px;justify-content:center}.frame .dots2 i{width:6px;height:6px;border-radius:6px;background:currentColor;opacity:.35}.frame .dots2 i.on{opacity:1;width:16px}
.tags{display:flex;flex-wrap:wrap;gap:6px}.tags span{font-size:13px;font-weight:600;padding:5px 10px;border-radius:999px;background:color-mix(in srgb,var(--p) 10%,#fff);color:var(--p)}
.osl{display:grid;gap:6px}.osl div{display:flex;gap:12px;align-items:baseline;background:#fff;border-radius:12px;padding:9px 12px}.osl i{font-style:normal;font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--a);flex:none;width:56px}
.cd .os{font-size:12px;opacity:.6;line-height:1.35}
@media(max-width:760px){.pv{grid-template-columns:1fr}.frame{max-width:280px;margin:0 auto}}
.rs-stats{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.rs-stat{background:var(--p);color:var(--on);border-radius:24px;padding:22px;display:flex;flex-direction:column;gap:8px;text-decoration:none;position:relative;overflow:hidden}
.rs-stat::after{content:"";position:absolute;width:160px;height:160px;right:-50px;top:-50px;border-radius:50%;background:radial-gradient(circle,color-mix(in srgb,var(--a) 55%,transparent),transparent 65%)}
.rs-stat b{font-family:var(--fh);font-size:44px;line-height:1;position:relative}.rs-stat span{font-size:14px;opacity:.88;position:relative}.rs-stat small{font-size:12px;opacity:.65;margin-top:auto;position:relative}
.comp{display:grid;gap:10px}.comp a{display:grid;grid-template-columns:1.2fr 90px 1.6fr;gap:16px;align-items:center;background:#fff;border-radius:18px;padding:14px 18px;text-decoration:none;color:inherit;transition:transform .2s}.comp a:hover{transform:translateX(4px)}
.comp b{display:block}.comp .pr{font-family:var(--fh);font-size:18px;color:var(--p)}.comp .gp{font-size:14px;opacity:.8}.comp .ty{font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--a)}
.gapbox{background:color-mix(in srgb,var(--a) 16%,#fff);border-radius:24px;padding:24px}.gapbox p{font-family:var(--fh);font-size:clamp(20px,2.4vw,27px);line-height:1.25}
.risk{display:grid;grid-template-columns:1fr 1fr;gap:10px}.risk div{background:#fff;border-radius:18px;padding:14px 16px}.risk b{display:block;margin-bottom:4px}.risk span{font-size:14px;opacity:.8}
@media(max-width:900px){.rs-stats,.risk{grid-template-columns:1fr}.comp a{grid-template-columns:1fr;gap:4px}}
.ob{font-size:10px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;padding:3px 8px;border-radius:999px;border:1px solid currentColor;align-self:flex-start}
.o-Discovery{color:#2f6f5e}.o-Authority{color:#7a4fa0}.o-Bridging{color:#b26a1f}.o-Conversion{color:#b3263a}.o-Community{color:#2f5fa0}
.wkf{grid-column:1/-1;display:flex;gap:12px;align-items:baseline;margin:16px 0 0}.wkf b{font-size:12px;letter-spacing:.16em;text-transform:uppercase;opacity:.55}.wkf span{font-family:var(--fh);font-size:20px;color:var(--p)}
.film{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:0 0 22px}.film>div{background:#fff;border-radius:22px;padding:18px}.film h4{font-size:19px;margin-bottom:4px}.film .mn{font-size:13px;opacity:.6;margin-bottom:10px}
.clip{display:flex;gap:10px;padding:8px 0;border-top:1px solid color-mix(in srgb,var(--t) 10%,transparent);font-size:14px}.clip i{flex:none;width:26px;height:26px;border-radius:8px;background:var(--p);color:var(--on);font-style:normal;font-weight:700;display:grid;place-items:center;font-size:13px}.clip small{display:block;opacity:.6}.clip b{display:block}
.mixbar{display:flex;height:12px;border-radius:12px;overflow:hidden;margin:10px 0 6px}.mixbar i{display:block}.mixleg{display:flex;flex-wrap:wrap;gap:12px;font-size:13px}.mixleg span{display:inline-flex;gap:6px;align-items:center}.mixleg i{width:10px;height:10px;border-radius:3px;display:inline-block}
.why{background:#fff;border-radius:14px;padding:12px 14px;font-size:14px}.meta3{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0 0}.meta3 span{font-size:12px;font-weight:600;background:#fff;border-radius:999px;padding:5px 10px}
.prompt{background:color-mix(in srgb,var(--a) 22%,#fff);border-radius:14px;padding:12px 14px;font-size:14px;margin-top:10px}
.osl i.tm{width:auto;min-width:44px}
@media(max-width:900px){.film{grid-template-columns:1fr}}
.qs{background:#fff;border-radius:22px;padding:20px 22px;margin-top:14px}.qs b{display:block;font-size:18px;margin-bottom:4px}.qs p{opacity:.8;font-size:15px;margin-bottom:12px}
.qsrow{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.qsrow code{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;background:color-mix(in srgb,var(--s) 22%,#fff);padding:12px 14px;border-radius:12px;font-size:13px}
.chg{position:fixed;right:18px;bottom:18px;z-index:30;border:0;border-radius:999px;background:var(--t);color:var(--bg);padding:13px 18px;font-weight:600;box-shadow:0 14px 30px rgba(0,0,0,.25)}
.sheet select,.sheet textarea{width:100%;font:inherit;border:1px solid color-mix(in srgb,var(--t) 20%,transparent);border-radius:14px;padding:12px 14px;background:#fff;margin-bottom:12px}
.chlist{display:grid;gap:8px;margin-top:16px}.chlist div{background:#fff;border-radius:12px;padding:10px 12px;font-size:14px}.chlist small{display:block;opacity:.6}
.funnel{display:flex;align-items:stretch;gap:8px;overflow-x:auto;padding:4px 2px 10px}.funnel>div{flex:1;min-width:120px;background:#fff;border-radius:18px;padding:14px}.funnel>div:nth-child(9),.funnel>div:nth-child(11){background:var(--p);color:var(--on)}
.funnel span{font-family:var(--fh);font-size:24px;color:var(--a);display:block}.funnel b{display:block}.funnel small{opacity:.7;font-size:13px}.funnel i{align-self:center;font-style:normal;opacity:.4;font-size:20px}
.mail .when{flex:none;font-size:12px;font-weight:700;padding:5px 10px;border-radius:999px;background:color-mix(in srgb,var(--a) 18%,#fff)}.trig{font-size:13px;opacity:.65;margin-bottom:8px}
.dl{display:flex;gap:18px;align-items:center;justify-content:space-between;flex-wrap:wrap;background:#fff;border-radius:24px;padding:20px 22px;margin-top:16px}.dl b{display:block;font-size:19px}.dl span{opacity:.75;font-size:15px}.dlb{display:flex;gap:8px;flex-wrap:wrap}.dlb .btn{padding:11px 16px;font-size:14px}
footer{max-width:1120px;margin:0 auto;padding:0 22px 40px;font-size:13px;opacity:.6}

@media(max-width:900px){
 .hin{grid-template-columns:1fr;min-height:0;padding:10px 0 26px}.stage{display:none}.hero h1{font-size:44px}
 .phone{width:250px;height:500px;margin-left:-125px;border-radius:42px;bottom:-60px}.phone iframe{border-radius:32px}
 .cf1,.cf3{display:none}.cf2{right:0;top:120px}
 .bento{grid-template-columns:1fr 1fr}.c2,.c3,.c4,.c6{grid-column:span 2}
 .prod{grid-template-columns:1fr}.sws{grid-template-columns:repeat(3,1fr)}.sp-b{grid-template-columns:1fr;padding:10px 18px 30px}.sp-h{padding:46px 20px 40px}
 .days{grid-template-columns:repeat(2,1fr)}.logos,.sa,.ba{grid-template-columns:1fr}.spec{grid-template-columns:1fr}.spec .aa{font-size:90px}
}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}.rv{opacity:1;transform:none}}
</style></head><body>
<section class="hero"><div class="glow g1"></div><div class="glow g2"></div>
 <div class="hin">
  <div><span class="kick">Your Launchwell build</span><h1 id="hName"></h1><p class="tag" id="hTag"></p>
   <div class="cta"><a class="b1" id="openApp" target="_blank" rel="noopener">Open your product <span aria-hidden="true">↗</span></a><a class="b2" id="edit">Edit your build</a><a class="b2" id="dl">Download the files</a></div>
   <div class="facts" id="facts"></div></div>
  <div class="stage"><div class="phone"><iframe id="ph" title="Your product" loading="lazy"></iframe></div><div id="floaters"></div></div>
 </div></section>
<nav class="tabs" aria-label="Sections"><div class="in" id="tabs"></div></nav>
<main id="main"></main>
<button class="btn" id="chg" hidden>Ask for a change</button>
<footer>Built with Launchwell. The business, brand and product are yours to use, change and sell. Questions: hello@launchwellco.com</footer>
<div class="sheet" id="sheet" role="dialog" aria-modal="true"><div class="in" id="sheetIn"></div></div>
<div class="toast" id="toast" role="status"></div>
<script type="application/json" id="data">{{DATA}}</script>
<script>
const X = JSON.parse(document.getElementById('data').textContent), B = X.b, T = X.token;
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (t) => String(t ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const inl = (t) => esc(t).replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
const KEY = 'lwb:' + T; let S = {}; try { S = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) {}
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} };
const toast = (m) => { const t = $('#toast'); t.textContent = m; t.classList.add('on'); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove('on'), 1800); };
const copy = (txt, msg) => (navigator.clipboard ? navigator.clipboard.writeText(txt) : Promise.reject()).then(() => toast(msg || 'Copied'), () => toast('Copy blocked. Select and copy instead.'));
const ring = (pc) => { const r = 30, C = 2 * Math.PI * r; return `<div class="ring"><svg viewBox="0 0 72 72"><circle class="bgc" cx="36" cy="36" r="${r}"/><circle class="fg" cx="36" cy="36" r="${r}" stroke-dasharray="${C}" stroke-dashoffset="${C * (1 - pc / 100)}"/></svg><b>${Math.round(pc)}%</b></div>`; };
function confetti() { const box = document.createElement('div'); box.className = 'confetti'; const cs = getComputedStyle(document.body); const cols = ['--p', '--a', '--s'].map((v) => cs.getPropertyValue(v));
  for (let i = 0; i < 70; i++) { const p = document.createElement('i'); p.style.left = Math.random() * 100 + '%'; p.style.background = cols[i % 3]; p.style.setProperty('--dx', (Math.random() * 200 - 100) + 'px'); p.style.animationDelay = Math.random() * .5 + 's'; box.appendChild(p); }
  document.body.appendChild(box); setTimeout(() => box.remove(), 2800); }
const M = B._meta || {}, P = B.product || {}, BP = B.blueprint || {}, BR = B.brand || {}, SA = B.sales || {}, CP = B.content_plan || [], app = '/b/' + T + '/app/';
const PIL = (BP.pillars || []).map((p) => p.title), pcol = (t) => ['var(--p)', 'var(--a)', 'var(--s)'][Math.max(0, PIL.indexOf(t)) % 3];
const POSTS = CP.length ? CP : (BR.post_ideas || []);
const MB = M.member || null, DR = M.drops || [], EX = M.extras || [];
const isMember = () => !!(MB && ['active', 'trialing', 'past_due'].includes(MB.status));
const fmtD = (d) => d ? new Date(d).toLocaleDateString('en-AU', { day: 'numeric', month: 'long', year: 'numeric' }) : '';
const monthName = (p) => { const [y, m] = String(p).split('-'); return new Date(+y, +m - 1, 1).toLocaleDateString('en-AU', { month: 'long', year: 'numeric' }); };
S.m = S.m || {};
const OBC = { Discovery: '#2f6f5e', Authority: '#7a4fa0', Bridging: '#b26a1f', Conversion: '#b3263a', Community: '#2f5fa0' };
const OBD = { Discovery: 'Reach new people', Authority: 'Build trust', Bridging: 'Give a reason to visit your shop', Conversion: 'Ask for the sale', Community: 'Get people talking' };
const initials = (n) => String(n || '').split(/[\s,]+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join('').toUpperCase();
const icon = { lesson: '📖', checklist: '✅', quiz: '✨', planner: '🗓️', tracker: '📈', calculator: '🧮', reference: '🔎' };

// hero
if (M.sample) {
  $('.kick').textContent = 'A sample Launchwell build';
  const sb = document.createElement('div'); sb.className = 'samplebar';
  sb.innerHTML = '<b>Sample build.</b> ' + esc(B.name) + ' is a made-up business, built the same way as every paid build. Look through every tab. Saving and changes are switched off. <a href="/reveal">Find your own business, free</a>';
  document.body.prepend(sb); $('#chg').style.display = 'none';
}
$('#hName').textContent = B.name; $('#hTag').textContent = B.tagline || ''; $('#openApp').href = app; $('#dl').href = '/b/' + T + '/download'; $('#edit').href = '/b/' + T + '/edit';
$('#ph').src = app;
const nScr = (P.screens || []).length;
if (M.handover) {
  const H = M.handover, link = location.origin + '/p/' + M.product_token + '/', days = Math.ceil((new Date(H.starter_until) - Date.now()) / 864e5);
  const sell = H.moved_url ? `<p>Your product lives at your own address now. Your starter link forwards there.</p><div class="row"><button class="b1" data-copy="${esc(H.moved_url)}">Copy your link</button></div>`
    : days > 0 ? `<p>Give this link to your customers. It's live for ${days} more day${days === 1 ? '' : 's'}.</p><div class="row"><button class="b1" data-copy="${esc(link)}">Copy your starter link</button></div>`
    : `<p>Your starter link has ended. Put your file on your own address to keep selling.</p><div class="row"><a class="b1" href="#product">Show me how</a></div>`;
  $('.hero .cta').outerHTML = `<ol class="start">
   <li><span class="n">1</span><b>Look at your product</b><p>This is what your customers get.</p><div class="row"><a class="b1" href="${app}" target="_blank" rel="noopener">Open your product ↗</a></div></li>
   <li><span class="n">2</span><b>Start selling it</b>${sell}</li>
   <li><span class="n">3</span><b>Make it yours</b><p>Change any wording, price, photo or colour. The file is yours to download and keep.</p><div class="row"><a class="b2" href="/b/${T}/edit">Edit it</a><a class="b2" href="/b/${T}/download">Download the file</a></div></li>
  </ol><p class="start-after">Your sales copy, posts, emails and set up steps are in the sections below.</p>`;
}
$('#facts').innerHTML = [M.handover ? 'One file, yours to keep' : nScr + ' screens', 'Works on any phone', SA.price_aud ? 'Sells for $' + SA.price_aud : ''].filter(Boolean).map((f) => `<span>${esc(f)}</span>`).join('');
$('#floaters').innerHTML = `<div class="chip-f cf1">Your product<b>${esc(P.title || '')}</b></div>${SA.price_aud ? `<div class="chip-f cf2">Price<b>A$${esc(SA.price_aud)}</b></div>` : ''}<div class="chip-f cf3">Your launch<b>14 days</b></div>`;

// sections: one page, in the order a buyer needs them. Each opens and closes; the jump menu goes straight to any of them.
const SEC = [
 ['product', 'Your product', 'See it, sell it, download it, move it to your own address', productHtml],
 ['setup', 'Set up your shop', 'Your shop, payments and emails, one step at a time', setupHtml],
 ['launch', 'Your 14 day launch', 'One small job a day', launchHtml],
 ['posts', '30 days of posts', 'Hooks, on-screen text, captions and hashtags', postsHtml],
 ['sales', 'Sales page copy', 'Ready to paste into your shop', salesHtml],
 ['emails', 'Emails and your free tool', 'What to send before and after someone buys', emailsHtml],
 ['brand', 'Brand kit', 'Colours, fonts, logo and your voice', brandHtml],
 ['plan', 'Your business plan', 'Who it is for, the research and your pricing', planHtml],
 ['website', 'Website', 'A one-page site for your product', websiteHtml],
 ['member', 'Membership and extras', 'Monthly drops and more products', memberHtml]];
const OPENKEY = 'lw-open-' + T, LASTKEY = 'lw-last-' + T;
const store = { get: (k) => { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } }, set: (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} } };
$('#main').innerHTML = SEC.map(([id, t, hint, f], i) => `<section class="panel" id="p-${id}"><button class="ph" data-t="${id}" aria-expanded="false" aria-controls="pb-${id}"><span class="num">${i + 1}</span><span class="tw"><b>${t}</b><small>${hint}</small></span><span class="chev" aria-hidden="true"></span></button><div class="pb" id="pb-${id}">${f()}</div></section>`).join('');
$('#main').insertAdjacentHTML('afterbegin', `<nav class="toc" id="toc" aria-label="What's on this page"><b>What's on this page</b><div>${SEC.map(([id, t], i) => `<button data-j="${id}"><span>${i + 1}</span>${t}</button>`).join('')}</div></nav>`);
$$('.pb').forEach((pb) => pb.insertAdjacentHTML('beforeend', '<button class="totop" type="button">Back to the list ↑</button>'));
function setOpen(id, on) {
  const p = $('#p-' + id); if (!p) return;
  p.classList.toggle('on', on); $('.ph', p).setAttribute('aria-expanded', on ? 'true' : 'false');
  if (on) { $$('iframe[data-src]', p).forEach((f) => { if (!f.src) f.src = f.dataset.src; }); reveal(); }
  store.set(OPENKEY, $$('.panel.on').map((x) => x.id.slice(2)));
}
function show(id, scroll) {
  if (!SEC.some((s) => s[0] === id)) return;
  setOpen(id, true); store.set(LASTKEY, id);
  if (scroll) requestAnimationFrame(() => $('#p-' + id).scrollIntoView({ behavior: 'smooth', block: 'start' }));
}
$$('.ph').forEach((b) => b.onclick = () => { const id = b.dataset.t, on = !$('#p-' + id).classList.contains('on'); setOpen(id, on); if (on) { store.set(LASTKEY, id); history.replaceState(null, '', '#' + id); } });
$('#toc').onclick = (e) => { const b = e.target.closest('[data-j]'); if (b) { history.replaceState(null, '', '#' + b.dataset.j); show(b.dataset.j, true); } };
$('#main').addEventListener('click', (e) => { if (e.target.closest('.totop')) $('#toc').scrollIntoView({ behavior: 'smooth', block: 'start' }); });
// asking for a change lives with the product, not floating over the page
{ const c = $('#chg'), left = M.changes_left; c.hidden = false;
  $('#pb-product .totop').insertAdjacentHTML('beforebegin', `<div class="qs" id="chgbox"><span class="eyebrow">Changes</span><b>Want something changed for you?</b><p>Say what to change and it's done for you${left != null ? `. You have ${left} free change${left === 1 ? '' : 's'} left` : ''}.</p></div>`);
  $('#chgbox').append(c); }
const io = 'IntersectionObserver' in window ? new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { threshold: .15 }) : null;
function reveal() { $$('.panel.on .rv:not(.in)').forEach((el, i) => { el.style.transitionDelay = Math.min(i, 6) * 60 + 'ms'; io ? io.observe(el) : el.classList.add('in'); }); }

function planHtml() {
  const L = BP.ladder || [], W = BP.who || {}, PR = BP.problem || {};
  const G = BP.first_goal || null;
  return `<div class="bx dark rv" style="border-radius:28px;margin-bottom:26px"><span class="eyebrow" style="color:inherit;opacity:.8">Start here</span><h2 style="color:inherit;margin:6px 0 14px">Your business is built. Do these three things, in order.</h2>
   <div class="bento" style="grid-template-columns:repeat(3,1fr);gap:12px">${[['1', 'Try your product', 'Open it and use every screen the way a customer would.', 'product'], ['2', 'Get ready to sell', 'Set up your shop, payments and emails, then test a purchase.', 'setup'], ['3', 'Launch', 'Follow the 14 days, one small job a day.', 'launch']].map((x) => `<button class="metric" data-goto="${x[3]}" style="text-align:left;cursor:pointer;border:0;font:inherit;color:inherit"><b>${x[0]}. ${x[1]}</b><span>${x[2]}</span></button>`).join('')}</div></div>
  <div class="sh"><div><span class="eyebrow">The business on one page</span><h2>Here's the plan</h2></div><p>${esc(BP.summary || '')}</p></div>
  ${BP.positioning || BP.why_pay || G ? `<div class="bento" style="margin-bottom:16px">${BP.positioning ? `<div class="bx c3 rv"><span class="eyebrow">Your positioning</span><p style="font-size:18px">${esc(BP.positioning)}</p></div>` : ''}${BP.why_pay ? `<div class="bx acc c3 rv"><span class="eyebrow">Why someone would pay you</span><p style="font-size:18px">${esc(BP.why_pay)}</p></div>` : ''}${G ? `<div class="bx soft c6 rv"><span class="eyebrow">Your first sales goals</span><div class="bento" style="grid-template-columns:repeat(${(G.steps || []).length || 1},1fr);gap:12px">${(G.steps || []).map((g) => `<div class="metric"><b>${esc(g.sales)} sales</b><span>${esc(g.label || '')}</span></div>`).join('')}</div><p style="font-size:13px;opacity:.7;margin-top:10px">${esc(G.note || 'Goals to aim for, not a forecast. Before fees and costs.')}</p></div>` : ''}</div>` : ''}
  <div class="bento">
   <div class="bx dark c4 rv"><span class="eyebrow" style="color:inherit;opacity:.75">Who it's for</span><p class="who">${esc(W.line)}</p><ul class="ticks">${(W.details || []).map((d) => `<li>${esc(d)}</li>`).join('')}</ul></div>
   <div class="bx acc c2 rv"><span class="eyebrow">Why you</span><p class="quote">${esc(BP.why_you)}</p></div>
   <div class="bx c3 rv"><h3>What changes for them</h3><div class="ba"><div class="bef"><small>Before</small><ul>${(PR.before || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div><div class="aft"><small>After</small><ul>${(PR.after || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div></div></div>
   <div class="bx soft c3 rv"><h3>How it grows</h3><div class="ladder">${L.slice(0, 3).map((r) => `<div class="rung"><em>${esc(r.when)}</em><b>${esc(r.price)}</b><span><strong>${esc(r.name)}</strong><br>${esc(r.what)}</span></div>`).join('')}</div></div>
   <div class="bx c6 rv"><h3>What you'll post about</h3><div class="bento" style="grid-template-columns:repeat(3,1fr)">${(BP.pillars || []).map((p, i) => `<div class="pillar"><span class="n">0${i + 1}</span><b style="font-size:19px">${esc(p.title)}</b><span>${esc(p.line)}</span><small>e.g. ${esc(p.example)}</small></div>`).join('')}</div></div>
   <div class="bx c2 rv"><h3>Where they hang out</h3><div class="chips">${(BP.where || []).map((w) => `<span>${esc(w)}</span>`).join('')}</div></div>
   <div class="bx c4 rv"><h3>Your first month</h3><ul class="ticks" style="grid-template-columns:1fr 1fr">${(BP.month_one || []).map((m) => `<li>${esc(m)}</li>`).join('')}</ul></div>
   ${researchHtml()}
   <div class="bx dark c6 rv"><h3>Keep an eye on</h3><div class="bento" style="grid-template-columns:repeat(3,1fr);gap:12px">${(BP.watch || []).map((w) => `<div class="metric"><b>${esc(w.metric)}</b><span>${esc(w.why)}</span></div>`).join('')}</div></div>
  </div>`;
}
function researchHtml() {
  const R = B.research; if (!R) return '';
  return `<div class="bx c6 rv" style="background:transparent;padding:0"><div class="sh" style="margin:12px 0 16px"><div><span class="eyebrow">The research</span><h2 style="font-size:clamp(28px,3.6vw,40px)">Why this can sell</h2></div><p>Checked ${esc(R.checked)}. Tap anything to see the source.</p></div>
   <div class="rs-stats">${(R.demand || []).map((d) => `<a class="rs-stat" href="${esc(d.url)}" target="_blank" rel="noopener"><b>${esc(d.stat)}</b><span>${esc(d.signal)}</span><small>${esc(d.source)} ↗</small></a>`).join('')}</div></div>
   <div class="bx c6 rv"><h3>What's already out there</h3><div class="comp">${(R.competitors || []).map((c) => `<a href="${esc(c.url)}" target="_blank" rel="noopener"><span><span class="ty">${esc(c.type)}</span><b>${esc(c.name)}</b><span class="gp">${esc(c.what)}</span></span><span class="pr">${esc(c.price)}</span><span class="gp"><strong>The gap:</strong> ${esc(c.gap)}</span></a>`).join('')}</div></div>
   <div class="bx c3 rv gapbox"><span class="eyebrow">The opening</span><p>${esc(R.gap)}</p><p style="font-family:var(--fb);font-size:16px;margin-top:14px">${esc(R.why_it_can_sell)}</p></div>
   <div class="bx soft c3 rv"><span class="eyebrow">Price</span><p class="quote" style="font-size:22px">${esc(R.price_reasoning)}</p></div>
   <div class="bx c6 rv"><h3>Risks, and what to do about them</h3><div class="risk">${(R.risks || []).map((r) => `<div><b>${esc(r.risk)}</b><span>${esc(r.plan)}</span></div>`).join('')}</div></div>`;
}
// Bespoke builds: the product is one file that's hers to keep. The starter link sells it from day one, for 60 days.
function handoverHtml() {
  const H = M.handover, link = location.origin + '/p/' + M.product_token + '/';
  const days = Math.ceil((new Date(H.starter_until) - Date.now()) / 864e5);
  const until = new Date(H.starter_until).toLocaleDateString('en-AU', { day: 'numeric', month: 'long', year: 'numeric' });
  const state = H.moved_url ? `<b>Your starter link now forwards to your own address</b><p>Anyone who opens the old link lands on <span style="word-break:break-all">${esc(H.moved_url)}</span>. That forwarding stays on.</p>`
    : days > 0 ? `<b>Your starter link is live for ${days} more day${days === 1 ? '' : 's'}</b><p>Sell with it today. It opens just your product. It switches off on ${esc(until)}, so move your product to your own address before then (steps below).</p>`
    : `<b>Your starter link has ended</b><p>Download your file, put it online with the steps below, then paste your new address here and the old link will forward to it.</p>`;
  return `<div class="sh"><div><span class="eyebrow">Your product</span><h2>${esc(P.title)}</h2></div><p>${esc(P.subtitle || '')}</p></div>
  <div class="prod"><div class="phone rv"><iframe data-src="${app}" title="Your product, live"></iframe></div>
   <div><p style="font-size:18px">This is your product, live. Tap around, fill it in, break it. Everything saves on the phone it's used on.</p>
    <div class="scr">${(P.screens || []).map((s) => `<div class="rv"><span class="ic">•</span><span><b>${esc(s.title)}</b><small>${esc(s.summary || '')}</small></span></div>`).join('')}</div>
    <div style="display:flex;gap:10px;flex-wrap:wrap"><a class="btn" href="/b/${T}/download">Download your product file</a><a class="btn gh" href="/b/${T}/edit">Edit it</a><a class="btn gh" href="${app}" target="_blank" rel="noopener">Open full screen ↗</a></div>
    <div class="note"><b>It's one file, and it's yours.</b> The design, the photos and everything it does are inside it. Keep a copy somewhere safe.${H.free ? ` Your free tool is a file too: <a href="/b/${T}/download-free" style="color:var(--p);font-weight:700">download it</a>.` : ''}</div>
    <div class="qs rv"><span class="eyebrow">Starter link</span>${state}${H.moved_url ? '' : `<div class="qsrow"><code>${esc(link)}</code><button class="btn" data-copy="${esc(link)}">Copy</button></div>`}</div>
    <div class="qs rv"><span class="eyebrow">Make it permanent</span><b>Put your product on your own address</b>
     <p>It takes about five minutes on your phone, and it's free. These steps use Netlify, a free website host. Any host that takes an HTML file works too.</p>
     <ol style="margin:10px 0 0;padding-left:20px;display:grid;gap:8px"><li><b style="display:inline;font-size:inherit">Download your file.</b> Tap Download your product file above. It saves as index.html. Keep that name.</li><li><b style="display:inline;font-size:inherit">Open app.netlify.com/drop</b> in your browser and tap Upload your project.</li><li><b style="display:inline;font-size:inherit">Choose your file.</b> Pick index.html from your downloads. In a few seconds it says Your project is live.</li><li><b style="display:inline;font-size:inherit">Tap Claim this site and sign up.</b> It's free. Do this within the hour or Netlify removes it. Until you claim it, the page asks visitors for a password.</li><li><b style="display:inline;font-size:inherit">Copy your new address.</b> It ends in netlify.app. Open it to check your product is there.</li><li><b style="display:inline;font-size:inherit">Paste it below and save.</b> Your starter link forwards there from now on. Then swap the new address into your shop's delivery email.</li></ol>
     <p style="margin-top:10px">Changed something in the editor later? Download the file again and drag it onto the same project in Netlify. Your address stays the same.${H.free ? ' Your free tool is a second file, so it gets its own Netlify project the same way.' : ''}</p>
     <form id="movedF" class="qsrow" style="margin-top:12px"><input id="movedU" type="text" inputmode="url" autocapitalize="off" autocomplete="off" placeholder="https://your-new-address" value="${esc(H.moved_url)}" aria-label="Your product's new address" style="flex:1;min-width:0;padding:11px 12px;border-radius:12px;border:1.5px solid color-mix(in srgb,var(--t) 22%,transparent);font:inherit"><button class="btn">Save</button></form>
     <p id="movedM" style="margin:8px 0 0;font-weight:700" role="status"></p></div></div></div>`;
}
document.addEventListener('submit', async (e) => {
  if (e.target.id !== 'movedF') return;
  e.preventDefault(); const m = $('#movedM'); m.textContent = 'Saving…';
  const j = await (await fetch(`/api/delivery?t=${T}&f=moved`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ url: $('#movedU').value }) })).json().catch(() => ({}));
  if (!j.ok) { m.textContent = j.error || "That didn't save. Try again in a minute."; return; }
  m.textContent = j.url ? 'Saved. Your starter link now forwards there.' : 'Cleared. Your starter link shows your product again.';
  setTimeout(() => location.reload(), 900);
});
function productHtml() {
  if (M.handover) return handoverHtml();
  return `<div class="sh"><div><span class="eyebrow">Your product</span><h2>${esc(P.title)}</h2></div><p>${esc(P.subtitle || '')}</p></div>
  <div class="prod"><div class="phone rv"><iframe data-src="${app}" title="Your product, live"></iframe></div>
   <div><p style="font-size:18px">It's live on the left. Tap around, fill it in, break it. Everything saves on the phone it's used on.</p>
    <div class="scr">${(P.screens || []).map((s) => `<div class="rv"><span class="ic">${icon[s.type] || '•'}</span><span><b>${esc(s.title)}</b><small>${esc(s.type)}</small></span></div>`).join('')}</div>
    <div style="display:flex;gap:10px;flex-wrap:wrap"><a class="btn" href="${app}" target="_blank" rel="noopener">Open full screen ↗</a><a class="btn gh" href="/b/${T}/download">Download the files</a></div>
    ${M.product_token ? `<div class="qs rv"><span class="eyebrow">Quick start link</span><b>Give this link to your customers</b><p>It opens just your product, nothing else from this page. Use it in your shop's delivery email, or host the files yourself any time and swap the link.</p><div class="qsrow"><code>${esc(location.origin + '/p/' + M.product_token + '/')}</code><button class="btn" data-copy="${esc(location.origin + '/p/' + M.product_token + '/')}">Copy</button></div></div>` : ''}
    <div class="qs rv"><span class="eyebrow">PDF editions</span><b>Print and phone versions</b><p>The same product as fill-in PDFs, for buyers who like paper or want it saved in their files. Sell them as a bonus or a cheaper option.</p><div style="display:flex;gap:10px;flex-wrap:wrap"><button class="btn gh pdfb" data-ed="print">Print PDF (A4)</button><button class="btn gh pdfb" data-ed="phone">Phone PDF</button></div></div>
    <div class="note"><b>On your phone:</b> open it, then Share → Add to Home Screen. It sits there like an app and works offline.</div></div></div>`;
}
function brandHtml() {
  const cols = X.colors || {}, names = { primary: 'Main', secondary: 'Soft', accent: 'Pop', background: 'Base', text: 'Ink' };
  const light = (h) => { const n = parseInt(String(h).slice(1), 16); return ((n >> 16) * 299 + ((n >> 8) & 255) * 587 + (n & 255) * 114) / 1000 > 150; };
  return `<div class="sh"><div><span class="eyebrow">Brand kit</span><h2>How ${esc(B.name)} looks and sounds</h2></div><p>Tap a colour to copy it. Tap a post for the caption.</p></div>
  <div class="logos"><div class="lg a rv"><b>${esc(B.name)}</b><span>${esc(B.tagline)}</span></div><div class="lg b rv"><b>${esc(B.name)}</b><span>${esc(B.tagline)}</span></div></div>
  <div class="dl rv"><div><b>Download your brand files</b><span>Logos as PNGs with see-through backgrounds, a profile picture, a story background and a one-page brand guide. Ready for Canva, your shop and your socials.</span></div>
   <div class="dlb"><button class="btn" data-asset="logo-dark">Logo (main colour)</button><button class="btn gh" data-asset="logo-light">Logo (for dark backgrounds)</button><button class="btn gh" data-asset="avatar">Profile picture</button><button class="btn gh" data-asset="story">Story background</button><button class="btn gh" id="guide">Brand guide PDF</button></div></div>
  <div class="sws" style="margin:16px 0">${Object.entries(cols).map(([k, v]) => `<button class="sw rv" data-hex="${esc(v)}" style="background:${esc(v)};color:${light(v) ? '#1d1d1d' : '#fff'}"><b>${names[k] || esc(k)}</b><code>${esc(v)}</code></button>`).join('')}</div>
  <div class="bento">
   <div class="bx c3 rv"><div class="spec"><span class="aa">Aa</span><div><b style="font-family:var(--fh);font-size:24px">${esc(X.fh)}</b><p style="opacity:.7;margin-bottom:12px">Headings</p><b>${esc(X.fb)}</b><p style="opacity:.7">Everything else. Both free in Canva and Google Fonts.</p></div></div></div>
   <div class="bx soft c3 rv"><span class="eyebrow">Your voice</span><div class="words">${(BR.words || []).map((w) => `<span>${esc(w)}</span>`).join('')}</div>
    <div class="sa"><div class="y"><small>Sounds like</small>${(BR.say || []).map((x) => `<p>“${esc(x)}”</p>`).join('')}</div><div class="n"><small>Never</small>${(BR.avoid || []).map((x) => `<p>${esc(x)}</p>`).join('')}</div></div></div>
   <div class="bx c2 rv" style="background:transparent;padding:0"><div class="ig cb"><button class="cpy" data-copy="${esc(BR.bio)}">Copy bio</button><div class="top"><div class="av"><i>${esc(initials(B.name))}</i></div><div class="st"><span><b>0</b>posts</span><span><b>0</b>followers</span><span><b>1</b>product</span></div></div>
    <div class="bio"><b>${esc(B.name)}</b><br>${esc(BR.bio)}</div><div class="lnk">🔗 your shop link</div></div></div>
   <div class="bx c4 rv"><h3>Your first posts</h3><div class="posts">${POSTS.slice(0, 10).map((p, i) => `<button class="post p${i % 4}" data-post="${i}"><small>${esc(p.format || 'Post')}</small><b>${esc(p.hook)}</b><span class="go">Caption →</span></button>`).join('')}</div>${CP.length ? `<button class="btn gh" style="margin-top:6px" onclick="show('posts',true);history.replaceState(null,'','#posts')">See all 30 days →</button>` : ''}</div>
  </div>`;
}
function salesHtml() {
  const full = [SA.headline, SA.subheadline, SA.demo ? SA.demo.result + ': ' + (SA.demo.detail || '') : '', SA.intro, (SA.bullets || []).map((b) => '• ' + b).join('\n'), SA.who_for && SA.who_for.length ? 'Made for:\n' + SA.who_for.map((b) => '• ' + b).join('\n') : '', (SA.faq || []).map((f) => f.q + '\n' + f.a).join('\n\n'), SA.after_purchase || '', SA.access || '', (SA.cta || 'Get it now') + ' A$' + SA.price_aud].filter(Boolean).join('\n\n');
  window.__full = full;
  return `<div class="sh"><div><span class="eyebrow">Sales page</span><h2>Ready to paste</h2></div><button class="btn" id="cpAll">Copy the whole page</button></div>
  <div class="browser rv"><div class="bbar"><i></i><i></i><i></i><span>yourshop.com/${esc((P.title || '').toLowerCase().replace(/[^a-z0-9]+/g, '-'))}</span></div>
   <div class="sp"><div class="sp-h cb"><button class="cpy" data-copy="${esc(SA.headline + '\n' + SA.subheadline)}">Copy</button><h3>${esc(SA.headline)}</h3><p>${esc(SA.subheadline)}</p><span class="price">${esc(SA.cta || 'Get it now')} <b>A$${esc(SA.price_aud)}</b></span></div>
    <div class="sp-b"><div class="sp-card cb" style="grid-column:1/-1"><button class="cpy" data-copy="${esc(SA.intro)}">Copy</button><p style="font-size:18px">${inl(SA.intro)}</p></div>
     <div class="sp-card cb"><button class="cpy" data-copy="${esc((SA.bullets || []).join('\n'))}">Copy</button><h4>What's inside</h4><ul class="ticks">${(SA.bullets || []).map((b) => `<li>${esc(b)}</li>`).join('')}</ul></div>
     <div class="sp-card cb"><button class="cpy" data-copy="${esc((SA.who_for || []).join('\n'))}">Copy</button><h4>Made for you if</h4><ul class="ticks">${(SA.who_for || []).map((b) => `<li>${esc(b)}</li>`).join('')}</ul></div>
     <div class="sp-card faq" style="grid-column:1/-1"><h4>Questions</h4>${(SA.faq || []).map((f) => `<details><summary>${esc(f.q)}</summary><p>${esc(f.a)}</p></details>`).join('')}</div>
     ${SA.after_purchase || SA.access ? `<div class="sp-card cb"><button class="cpy" data-copy="${esc([SA.after_purchase, SA.access].filter(Boolean).join('\n\n'))}">Copy</button><h4>What happens after you buy</h4>${SA.after_purchase ? `<p>${esc(SA.after_purchase)}</p>` : ''}${SA.access ? `<p style="opacity:.75;font-size:14px">${esc(SA.access)}</p>` : ''}</div>` : ''}
     <div class="sp-card" style="grid-column:1/-1;text-align:center"><span class="price">${esc(SA.cta || 'Get it now')} <b>A$${esc(SA.price_aud)}</b></span></div></div></div></div>
  ${SA.demo ? `<div class="bx acc rv" style="border-radius:24px;margin-top:18px"><span class="eyebrow">Show it working</span><h3 style="margin:6px 0">${esc(SA.demo.title || 'An example result')}</h3><p style="font-size:30px;font-family:var(--fh);color:var(--p);margin:6px 0">${esc(SA.demo.result || '')}</p><p>${esc(SA.demo.detail || '')}</p><p style="font-size:13px;opacity:.7">Put a screenshot or screen recording of this on your sales page, right under the headline.</p></div>` : ''}
  ${SA.listing ? `<div class="bx rv cb" style="border-radius:24px;margin-top:18px;position:relative"><button class="cpy" data-copy="${esc(SA.listing)}">Copy</button><span class="eyebrow">Short listing description</span><p>${esc(SA.listing)}</p><p style="font-size:13px;opacity:.7">For shops with a short description box, like Stan Store, Etsy or Payhip.</p></div>` : ''}
`;
}
function mailList(xs) {
  return xs.map((e, i) => `<details class="mail rv"><summary><span class="av2">${esc(initials(B.name))}</span><span class="ms"><b>${esc(e.subject)}</b><span>${esc(e.preview)}</span></span><span class="when">${esc(e.when)}</span></summary><div class="mb"><p class="trig">Sends: ${esc(e.trigger)}</p><pre>${esc(e.body)}</pre><div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center"><button class="btn" data-copy="${esc('Subject: ' + e.subject + '\n\n' + e.body)}">Copy email</button><span style="font-size:13px;opacity:.7">Button: ${esc(e.cta)}</span></div></div></details>`).join('');
}
function emailsHtml() {
  const E = Array.isArray(B.emails) ? { post: B.emails.map((e, i) => ({ ...e, when: 'Day ' + [0, 2, 5][i], trigger: 'After purchase', cta: 'Open' })) } : (B.emails || {});
  const LM = B.lead_magnet, free = M.product_token ? '/p/' + M.product_token + '/free/' : '';
  const steps = [['Post', 'A Bridging post gives a reason to click'], ['Free tool', LM ? LM.title : 'Your free taster'], ['Sign up', 'Name and email'], [(E.pre || []).length + ' emails', 'Trust, then the offer'], ['Buy', P.title || 'Your product'], [(E.post || []).length + ' emails', 'Use it, then feedback']];
  return `<div class="sh"><div><span class="eyebrow">Emails</span><h2>From follower to buyer</h2></div><p>A free tool brings people onto your list. The emails do the selling while you get on with your day.</p></div>
  <div class="funnel rv">${steps.map((x, i) => `<div><span>${i + 1}</span><b>${esc(x[0])}</b><small>${esc(x[1])}</small></div>`).join('<i>→</i>')}</div>
  ${LM ? `<div class="prod" style="margin:30px 0"><div class="phone rv" style="height:560px"><iframe data-src="${free}" title="Your free tool"></iframe></div><div><span class="eyebrow">Your free tool</span><h3 style="font-size:32px;color:var(--p);margin-bottom:10px">${esc(LM.title)}</h3><p style="font-size:18px;margin-bottom:10px">${esc(LM.promise)}</p><p style="opacity:.75;margin-bottom:16px">${esc(LM.why)}</p>
   ${free ? `<div class="qsrow"><code>${esc(location.origin + free)}</code><button class="btn" data-copy="${esc(location.origin + free)}">Copy link</button></div>` : ''}</div></div>` : ''}
  ${(E.setup || []).length ? `<h3 style="font-size:26px;color:var(--p);margin:10px 0 12px">Set it up once</h3><div class="steps" style="margin-bottom:30px">${E.setup.map((x, i) => `<div class="step" style="cursor:default"><span class="n">${i + 1}</span><span><b>${esc(x.title)}</b><span>${inl(x.body)}</span></span></div>`).join('')}</div>` : ''}
  ${(E.pre || []).length ? `<h3 style="font-size:26px;color:var(--p);margin:0 0 12px">Before they buy</h3>${mailList(E.pre)}` : ''}
  ${(E.post || []).length ? `<h3 style="font-size:26px;color:var(--p);margin:30px 0 12px">After they buy</h3>${mailList(E.post)}` : ''}`;
}
function postsHtml() {
  if (!CP.length) return '<p>Your content plan is on its way.</p>';
  const ST = B.content_strategy || {}, WK = ST.weeks || [], FL = ST.filming || [];
  const fm = [...new Set(CP.map((c) => c.format))], obs = Object.keys(OBC).filter((o) => CP.some((c) => c.objective === o));
  const cnt = (o) => CP.filter((c) => c.objective === o).length;
  const wkMin = (w) => CP.filter((c) => Math.ceil(c.day / 7) === w).reduce((a, c) => a + (c.minutes || 0), 0) + ((FL.find((f) => f.week === w) || {}).minutes || 0);
  let cells = ''; CP.slice().sort((a, b) => a.day - b.day).forEach((c, i) => { if (i % 7 === 0) { const w = i / 7 + 1, f = WK.find((x) => x.week === w); cells += `<div class="wkf"><b>Week ${w}</b><span>${esc(f ? f.focus : '')}</span><b style="margin-left:auto;letter-spacing:.04em;text-transform:none;font-size:13px">About ${Math.round(wkMin(w) / 5) * 5} min</b></div>`; }
    cells += `<button class="cd rv" data-cp="${CP.indexOf(c)}" data-f="${esc(c.format)}" data-o="${esc(c.objective || '')}" data-p="${esc(c.pillar)}"><span class="dn">${esc(c.day)}</span><span class="fm f-${esc(c.format)}">${esc(c.format)}</span><b>${esc(c.hook)}</b>${c.objective ? `<span class="ob o-${esc(c.objective)}">${esc(c.objective)}</span>` : ''}</button>`; });
  return `<div class="sh"><div><span class="eyebrow">Content plan</span><h2>30 days of posts</h2></div><p>A month planned as one campaign. Every post has its text on screen, caption, hashtags and what to film. You film and post; the thinking's done.</p></div>
  <div class="prow" id="cprog"></div>
  <div class="bx" style="border-radius:24px;margin-bottom:16px"><b>The mix</b> <span style="opacity:.7;font-size:14px">${esc(ST.mix_note || '')}</span>
   <div class="mixbar">${obs.map((o) => `<i style="width:${cnt(o) / CP.length * 100}%;background:${OBC[o]}"></i>`).join('')}</div>
   <div class="mixleg">${obs.map((o) => `<span><i style="background:${OBC[o]}"></i>${cnt(o)} ${o}: ${OBD[o]}</span>`).join('')}</div></div>
  ${FL.length ? `<h3 style="font-size:26px;color:var(--p);margin:26px 0 12px">Film once a week</h3><div class="film">${FL.map((f) => `<div class="rv"><h4>Week ${f.week}</h4><div class="mn">About ${f.minutes} minutes</div>${(f.clips || []).map((k) => `<div class="clip"><i>${esc(k.id)}</i><span><b>${esc(k.name)}</b>${esc(k.film)}<small>Used on day ${(k.days || []).join(' and ')}</small></span></div>`).join('')}</div>`).join('')}</div>` : ''}
  <div class="filt"><button class="on" data-fl="">All</button>${obs.map((o) => `<button data-fl="o:${o}">${o}</button>`).join('')}${fm.map((f) => `<button data-fl="f:${esc(f)}">${esc(f === 'Story' ? 'Stories' : f + 's')}</button>`).join('')}</div>
  <div class="cal">${cells}</div>`;
}
function setupHtml() {
  return `<div class="sh"><div><span class="eyebrow">Set it up</span><h2>Selling in an afternoon</h2></div><p>Tick each one off. It remembers on this device.</p></div><div class="prow" id="sprog"></div>
  <div class="steps">${(B.setup || []).map((s, i) => `<button class="step rv" data-step="${i}"><span class="box"></span><span class="n">${i + 1}</span><span><b>${esc(s.title)}</b><span>${inl(s.body)}</span></span></button>`).join('')}</div>
  ${(B.costs || []).length ? `<h3 style="font-size:26px;color:var(--p);margin:30px 0 12px">What it costs to run</h3><div class="bx rv" style="border-radius:24px"><table style="width:100%;border-collapse:collapse;font-size:15px">${B.costs.map((c) => `<tr style="border-top:1px solid rgba(0,0,0,.08)"><td style="padding:10px 8px"><b>${esc(c.item)}</b>${c.note ? `<br><span style="opacity:.7;font-size:13px">${esc(c.note)}</span>` : ''}</td><td style="padding:10px 8px;white-space:nowrap;text-align:right">${esc(c.cost)}</td></tr>`).join('')}</table><p style="font-size:13px;opacity:.7;margin-top:10px">${esc(B.costs_checked ? 'Prices checked ' + B.costs_checked + '. Platforms change their prices, so check before you sign up.' : 'Platforms change their prices, so check before you sign up.')}</p></div>` : ''}
  <div class="bx soft rv" style="border-radius:24px;margin-top:18px"><span class="eyebrow">Good to know</span><p>Your product is a web link. Anyone who has the link can open it, so a buyer could share it. Most small digital products work this way. If that matters for your product, sell the PDF editions through a shop that sends each buyer their own download, and keep the link for buyers only.</p></div>`;
}
function launchHtml() {
  return `<div class="sh"><div><span class="eyebrow">Your launch</span><h2>14 days, one small job a day</h2></div><p>Tap a day when it's done.</p></div><div class="prow" id="lprog"></div>
  <div class="days">${(B.launch_plan || []).map((d, i) => `<button class="day rv" data-day="${i}"><small>Day ${esc(d.day)}</small><b>${esc(d.title)}</b><span>${inl(d.body)}</span></button>`).join('')}</div>`;
}

// interactions
$$('.sw').forEach((b) => b.onclick = () => copy(b.dataset.hex, b.dataset.hex + ' copied'));
$$('[data-copy]').forEach((b) => b.onclick = (e) => { e.stopPropagation(); copy(b.dataset.copy); });
$$('[data-goto]').forEach((b) => b.onclick = () => { history.replaceState(null, '', '#' + b.dataset.goto); show(b.dataset.goto, true); });
const cpAll = $('#cpAll'); if (cpAll) cpAll.onclick = () => copy(window.__full, 'Whole page copied');
$$('.post').forEach((b) => b.onclick = () => { if (CP.length) { const t = $(`.cd[data-cp="${b.dataset.post}"]`); if (t) return t.click(); } const p = POSTS[+b.dataset.post]; $('#sheetIn').classList.remove('wide'); $('#sheetIn').innerHTML = `<span class="eyebrow">${esc(p.format || 'Post')}</span><h3>${esc(p.hook)}</h3><pre>${esc(p.caption || '')}</pre><div style="display:flex;gap:10px"><button class="btn" id="cpc">Copy caption</button><button class="btn gh" id="cls">Close</button></div>`; $('#sheet').classList.add('on'); $('#cpc').onclick = () => copy(p.hook + '\n\n' + (p.caption || ''), 'Caption copied'); $('#cls').onclick = () => $('#sheet').classList.remove('on'); });
$('#sheet').onclick = (e) => { if (e.target.id === 'sheet') { e.currentTarget.classList.remove('on'); clearTimeout(beatT); } };
S.s = S.s || {}; S.d = S.d || {};
function paintSteps(cheer) { const n = (B.setup || []).length, d = Object.values(S.s).filter(Boolean).length; $$('.step').forEach((b) => b.classList.toggle('done', !!S.s[b.dataset.step]));
  $('#sprog').innerHTML = ring(n ? d / n * 100 : 0) + `<div><h3>${d === n ? "You're open for business" : d + ' of ' + n + ' done'}</h3><p>${d === n ? 'Go and make your first sale.' : 'Next: ' + esc((B.setup.find((_, i) => !S.s[i]) || {}).title)}</p></div>`; if (cheer && d === n) confetti(); }
function paintDays(cheer) { const n = (B.launch_plan || []).length, d = Object.values(S.d).filter(Boolean).length, first = B.launch_plan.findIndex((_, i) => !S.d[i]);
  $$('.day').forEach((b) => { b.classList.toggle('done', !!S.d[b.dataset.day]); b.classList.toggle('today', +b.dataset.day === first); });
  $('#lprog').innerHTML = ring(n ? d / n * 100 : 0) + `<div><h3>${d === n ? 'Launched' : d ? 'Day ' + (first + 1) + ' is up next' : 'Start with day 1'}</h3><p>${d === n ? 'Fourteen days, done.' : esc((B.launch_plan[first] || {}).title)}</p></div>`; if (cheer && d === n) confetti(); }
$$('.step').forEach((b) => b.onclick = () => { S.s[b.dataset.step] = !S.s[b.dataset.step]; save(); paintSteps(S.s[b.dataset.step]); });
$$('.day').forEach((b) => b.onclick = () => { S.d[b.dataset.day] = !S.d[b.dataset.day]; save(); paintDays(S.d[b.dataset.day]); });
S.c = S.c || {};
function paintPosts(cheer) { if (!CP.length) return; const n = CP.length, d = Object.values(S.c).filter(Boolean).length; const order = CP.map((c, i) => [c.day, i]).sort((a, b) => a[0] - b[0]).map((x) => x[1]); const first = order.find((i) => !S.c[i]);
  $$('.cd[data-cp]').forEach((b) => { b.classList.toggle('done', !!S.c[b.dataset.cp]); b.classList.toggle('today', +b.dataset.cp === first); });
  $('#cprog').innerHTML = ring(n ? d / n * 100 : 0) + `<div><h3>${d === n ? 'Thirty posts. Done.' : d ? d + ' posted' : 'Day 1 is ready to go'}</h3><p>${first != null ? 'Up next: ' + esc(CP[first].hook) : 'Time to look at what worked.'}</p></div>`; if (cheer && d === n) confetti(); }
let beatT = null;
function preview(c) {
  const lines = c.on_screen && c.on_screen.length ? c.on_screen : [c.hook];
  if (c.format === 'Carousel') return `<div class="frame c"><div class="slides">${lines.map((l, i) => `<div class="slide">${esc(l)}<span class="sn">${i + 1}/${lines.length}</span></div>`).join('')}</div><div class="dots2">${lines.map((_, i) => `<i class="${i ? '' : 'on'}"></i>`).join('')}</div></div><p style="text-align:center;font-size:13px;opacity:.6;margin-top:8px">Swipe the slides</p>`;
  const cls = c.format === 'Pin' ? 'pn' : 'r';
  return `<div class="frame ${cls}"><div class="bars">${lines.map(() => '<i><b></b></i>').join('')}</div><span class="tag2" style="top:22px">${esc(c.format)}</span>${lines.map((l, i) => `<div class="beat ${i ? '' : 'h'}">${esc(l)}</div>`).join('')}</div><p style="text-align:center;font-size:13px;opacity:.6;margin-top:8px">Text on screen, beat by beat</p>`;
}
function playBeats() {
  clearTimeout(beatT); const bs = $$('#sheetIn .beat'), bars = $$('#sheetIn .bars i'); if (!bs.length) return; let k = 0;
  const step = () => { bs.forEach((b, j) => b.classList.toggle('on', j === k)); bars.forEach((b, j) => { b.className = j < k ? 'done' : j === k ? 'now' : ''; }); k = (k + 1) % bs.length; beatT = setTimeout(step, k === 0 ? 2600 : 1800); };
  step();
}
function openPost(c, mark) { const tags = (c.hashtags || []).join(' ');
  $('#sheetIn').classList.add('wide');
  $('#sheetIn').innerHTML = `<div class="pv"><div>${preview(c)}</div><div><span class="fm f-${esc(c.format)}">${esc(c.format)}</span> <span style="font-size:13px;opacity:.7;margin-left:6px">Day ${esc(c.day)} · ${esc(c.pillar)}</span><h3>${esc(c.hook)}</h3>
   ${c.objective ? `<div class="meta3"><span style="color:${OBC[c.objective]}">${esc(c.objective)}: ${OBD[c.objective]}</span>${c.minutes ? `<span>About ${c.minutes} min</span>` : ''}${c.measure ? `<span>Watch: ${esc(c.measure)}</span>` : ''}</div>` : ''}
   ${c.why ? `<span class="lbl">Why this works</span><div class="why">${esc(c.why)}</div>` : ''}
   ${c.story_prompt ? `<div class="prompt"><b>Before you post:</b> ${esc(c.story_prompt)}</div>` : ''}
   <span class="lbl">Text on screen</span><div class="osl">${(c.on_screen || []).map((l, k) => `<div><i class="tm">${c.timings ? esc(c.timings[k]) : (c.format === 'Carousel' ? 'Slide ' : 'Beat ') + (k + 1)}</i>${esc(l)}</div>`).join('')}</div>
   <span class="lbl">What to film or show${c.clip ? ' · clip ' + esc(c.clip) : ''}</span><div class="showbox">${esc(c.show)}</div>
   <span class="lbl">Caption</span><pre>${esc(c.caption)}</pre>
   <span class="lbl">Hashtags</span><div class="tags">${(c.hashtags || []).map((t) => `<span>${esc(t)}</span>`).join('')}</div>
   <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:18px"><button class="btn" id="cpc">Copy caption and hashtags</button><button class="btn gh" id="cpt">Copy text on screen</button><button class="btn gh" id="mk">${mark.get() ? 'Mark as not posted' : 'Mark as posted'}</button><button class="btn gh" id="cls">Close</button></div></div></div>`;
  $('#sheet').classList.add('on'); $('#sheetIn').scrollTop = 0; playBeats();
  const sl = $('#sheetIn .slides'); if (sl) sl.onscroll = () => { const k = Math.round(sl.scrollLeft / sl.clientWidth); $$('#sheetIn .dots2 i').forEach((d, j) => d.classList.toggle('on', j === k)); };
  const close = () => { $('#sheet').classList.remove('on'); clearTimeout(beatT); };
  $('#cpc').onclick = () => copy(c.caption + '\n\n' + tags, 'Caption and hashtags copied'); $('#cpt').onclick = () => copy((c.on_screen || []).join('\n'), 'Text on screen copied'); $('#cls').onclick = close;
  $('#mk').onclick = () => { const v = !mark.get(); mark.set(v); save(); close(); toast(v ? 'Nice. Day ' + c.day + ' posted.' : 'Unmarked'); }; }
$$('.cd[data-cp]').forEach((b) => b.onclick = () => { const i = +b.dataset.cp; openPost(CP[i], { get: () => !!S.c[i], set: (v) => { S.c[i] = v; paintPosts(v); } }); });
$$('#p-posts .filt button').forEach((b) => b.onclick = () => { $$('#p-posts .filt button').forEach((x) => x.classList.toggle('on', x === b)); const [k, v] = (b.dataset.fl || ':').split(/:(.*)/s);
  $$('#p-posts .cd').forEach((c) => c.classList.toggle('hide', !!b.dataset.fl && (k === 'f' ? c.dataset.f !== v : k === 'o' ? c.dataset.o !== v : c.dataset.p !== v))); $$('#p-posts .cal .wkf').forEach((w) => w.style.display = b.dataset.fl ? 'none' : ''); });
paintSteps(); paintDays(); paintPosts();
// Website (A$49 add-on): a one-page sales site made from this build
function siteLink() { return location.origin + '/s/' + M.product_token + '/'; }
function websiteHtml() {
  const frame = `<div class="browser rv"><div class="bbar"><i></i><i></i><i></i><span>${esc(M.website ? siteLink().replace(/^https?:\/\//, '') : 'your-website')}</span></div><iframe class="site-frame" data-src="/b/${T}/site-preview" title="Your website"></iframe></div>`;
  if (!M.website) return `<div class="sh"><div><span class="eyebrow">Add-on</span><h2>Your own business website</h2></div><p>This is yours, made from your build. Have a look.</p></div>
   <div class="wup"><div>${frame}</div><div class="bx rv xform"><h3>A home base to share</h3>
    <p>A one-page sales site in your branding with your sales copy, your product's screens, your free tool and a buy button that goes to your own checkout. Every save in your editor updates it too.</p>
    <ul class="ticks"><li>Live on a free link straight away</li><li>Use your own domain if you want one (bought separately, step-by-step guide included)</li><li>Payments go straight to your own Stripe, PayPal or Etsy account</li><li>Download it and host it anywhere</li></ul>
    <div class="mprice"><b>A$49</b><span>one-off</span></div>
    <label class="xagree"><input type="checkbox" id="wAgree"> Your website is made from your build, so there are no change-of-mind refunds. Your rights under Australian Consumer Law still apply.</label>
    <button class="btn" id="wGo">Add my website for A$49</button></div></div>`;
  return `<div class="sh"><div><span class="eyebrow">Your website</span><h2>Your website is live</h2></div><p>Every save in your editor updates it too.</p></div>
   ${frame}
   <div class="wsteps">
    <div class="bx rv"><span class="n">1</span><h3>Add your checkout link</h3><p>Paste the link to your product's checkout in Stan, Payhip or Etsy, or a Stripe payment link. Your buy buttons go there, and payments go straight to your own account. Launchwell never handles your money.</p>
     <input id="wBuy" type="url" inputmode="url" placeholder="https://" value="${esc((B.site || {}).buy_url || '')}"><button class="btn" id="wSave">Save link</button></div>
    <div class="bx rv"><span class="n">2</span><h3>Share your free link</h3><p>It works now, no domain needed. Put it in your bio, your emails and your posts.</p>
     <div class="qsrow"><code>${esc(siteLink())}</code></div><div style="display:flex;gap:10px;flex-wrap:wrap"><button class="btn" data-copy="${esc(siteLink())}">Copy</button><a class="btn gh" href="${esc(siteLink())}" target="_blank" rel="noopener">Open ↗</a></div></div>
    <div class="bx rv"><span class="n">3</span><h3>Your own domain (optional)</h3><p>Buy it from any domain provider. It's yours, and you pay the provider directly, usually around A$15 to A$30 a year for a .com.</p>
     <div class="wroute"><b>Quickest</b>In your domain provider, find the option to forward your domain, and forward it to your free link.</div>
     <div class="wroute"><b>Fully yours</b>Download your website, upload it to a free static host (like Netlify or Cloudflare Pages), then connect your domain there. The guide is in the download.</div>
     <a class="btn gh" href="/b/${T}/site-download">Download my website</a></div>
   </div>`;
}
function bindWebsite() {
  const P = $('#p-website'); if (!P) return;
  if ($('#wGo')) $('#wGo').onclick = async (e) => { if (!$('#wAgree').checked) return toast('Tick the box first'); e.target.disabled = true;
    const r = await mPost('website', { agree: true }); if (r.url) location.href = r.url; else { e.target.disabled = false; toast(r.error || 'That didn\'t work. Try again.'); } };
  if ($('#wSave')) $('#wSave').onclick = async (e) => { e.target.disabled = true;
    const r = await fetch(`/api/delivery?t=${T}&f=site`, { method: 'POST', body: JSON.stringify({ buy_url: $('#wBuy').value.trim() }) }).then((x) => x.json()).catch(() => ({}));
    e.target.disabled = false; if (!r.ok) return toast(r.error || 'That didn\'t save. Try again.');
    B.site = { ...(B.site || {}), buy_url: r.buy_url }; $('#wBuy').value = r.buy_url; const f = $('.site-frame', P); if (f) f.src = f.dataset.src + '?v=' + Date.now(); toast(r.buy_url ? 'Saved. Your buy buttons are live.' : 'Link removed'); };
  $$('[data-copy]', P).forEach((b) => b.onclick = (e) => { e.stopPropagation(); copy(b.dataset.copy, 'Link copied'); });
}

// Membership and extras
function memberHtml() {
  if (M.sample) return `<div class="sh"><div><span class="eyebrow">Every month</span><h2>Membership</h2></div><p>Optional, once a build is ready.</p></div><div class="bx rv"><p style="font-size:18px">Members get a monthly opportunity report for their niche, a new digital product idea and 30 new posts, all on this page, for A$27 a month. Extra digital products for the same business are A$79, or A$49 for members.</p><a class="btn" href="/reveal" style="margin-top:16px">Find your own business, free</a></div>`;
  const perks = [['📈', 'An opportunity report', 'What\'s moving in your niche this month, with sources, and what to do about it.'],
    ['💡', 'A new product idea', 'One idea for your next product, worked out for your audience and ready to build.'],
    ['🗓️', '30 fresh posts', 'A new month of posts with hooks, text on screen, captions and hashtags.'],
    ['🏷️', 'Extras for A$49', 'Another product for your business for A$49 instead of A$79.']];
  const head = isMember()
    ? `<div class="mstat rv"><div><span class="eyebrow" style="color:inherit;opacity:.75">Membership</span><h3>You're a member</h3><p>${MB.cancelling ? 'Your membership ends on ' + fmtD(MB.until) + '. Everything you\'ve received stays here.' : 'Renews on ' + fmtD(MB.until) + ' for A$27.'}</p></div>
       <div class="mact">${MB.cancelling ? '<button class="btn" id="mResume">Keep my membership</button>' : '<button class="btn gh" id="mCancel">Cancel membership</button>'}</div></div>`
    : `<div class="mhero rv"><div><span class="eyebrow" style="color:inherit;opacity:.8">Membership</span><h2>Keep it growing</h2><p>Your build gets you launched. The membership keeps the ideas, research and posts coming every month.</p>
       <div class="mprice"><b>A$27</b><span>a month · cancel any time from this page</span></div><button class="btn mjoin" id="mJoin">Join for A$27 a month</button>
       ${MB && MB.status ? `<p style="font-size:14px;opacity:.75;margin-top:12px">Your last membership ended${MB.until ? ' on ' + fmtD(MB.until) : ''}. Your past months are still below.</p>` : ''}</div>
       <div class="mperks">${perks.map(([i, t, d]) => `<div><i>${i}</i><b>${t}</b><span>${d}</span></div>`).join('')}</div></div>`;
  const months = DR.length ? `<div class="mtabs">${DR.map((d, k) => `<button data-mi="${k}" class="${k ? '' : 'on'}">${esc(monthName(d.period))}</button>`).join('')}</div><div id="mdrop">${dropHtml(DR[0], 0)}</div>`
    : isMember() ? `<div class="bx rv" style="margin-top:18px"><h3>Your first month is on its way</h3><p>Your opportunity report, product idea and 30 new posts are being put together for ${esc(B.name || 'your business')}. They're usually here within 48 hours, and you'll get an email.</p></div>` : '';
  return `<div class="sh"><div><span class="eyebrow">Every month</span><h2>Membership</h2></div><p>${isMember() ? 'Each month lands here, newest first.' : 'Optional. Your build is yours either way.'}</p></div>${head}${months}${extrasHtml()}`;
}
function dropHtml(d, k) {
  const D = d.drop || {}, R = D.report || {}, I = D.idea || {}, PS = D.content_plan || [];
  return `<div class="bento" style="margin-top:18px">
   <div class="bx dark c6 rv"><span class="eyebrow" style="color:inherit;opacity:.75">${esc(monthName(d.period))} · opportunity report</span><h3 style="font-size:clamp(26px,3.4vw,38px)">${esc(R.headline)}</h3><p style="max-width:720px;opacity:.9">${esc(R.summary)}</p></div>
   ${(R.signals || []).length ? `<div class="c6 rv"><div class="rs-stats" style="grid-template-columns:repeat(${Math.min(R.signals.length, 4)},1fr)">${R.signals.map((x) => `<a class="rs-stat" href="${esc(x.url)}" target="_blank" rel="noopener"><b>${esc(x.stat)}</b><span>${esc(x.signal)}</span><small>${esc(x.source)} ↗</small></a>`).join('')}</div></div>` : ''}
   ${(R.opportunities || []).map((o, j) => `<div class="bx ${j % 3 === 1 ? 'acc' : j % 3 === 2 ? 'soft' : ''} c2 rv"><span class="eyebrow">Opportunity ${j + 1}</span><h3 style="font-size:22px">${esc(o.title)}</h3><p style="font-size:15px;opacity:.85">${esc(o.why)}</p><p class="move"><b>This month:</b> ${esc(o.move)}</p></div>`).join('')}
   ${(R.dates || []).length ? `<div class="bx c6 rv"><h3>Dates worth planning around</h3><div class="mdates">${R.dates.map((x) => `<div><em>${esc(x.date)}</em><b>${esc(x.what)}</b><span>${esc(x.idea)}</span></div>`).join('')}</div></div>` : ''}
   <div class="bx c6 rv midea"><div><span class="eyebrow">Your next product</span><h3 style="font-size:clamp(26px,3.4vw,36px)">${esc(I.name)}</h3><p>${esc(I.what)}</p><p style="opacity:.75;font-size:15px;margin-top:8px"><b>Why now:</b> ${esc(I.why_now)}</p>
     <div class="chips" style="margin-top:14px">${(I.screens || []).map((x) => `<span>${esc(x)}</span>`).join('')}</div></div>
     <div class="mbuild">${I.price_aud ? `<small>Could sell for</small><b>A$${esc(I.price_aud)}</b>` : ''}<button class="btn" data-xname="${esc(I.name)}" data-xnote="${esc(I.what)}" data-xperiod="${esc(d.period)}">Build this for ${isMember() ? 'A$49' : 'A$79'}</button></div></div>
  </div>
  ${PS.length ? `<h3 style="font-size:26px;color:var(--p);margin:28px 0 6px">30 new posts</h3><p style="opacity:.7;margin-bottom:14px">${esc((D.content_strategy || {}).mix_note || 'Tap a day for the hook, text on screen, caption and hashtags.')}</p>
   <div class="cal">${PS.slice().sort((a, b) => a.day - b.day).map((c) => `<button class="cd rv${S.m[d.period + ':' + PS.indexOf(c)] ? ' done' : ''}" data-dp="${k}:${PS.indexOf(c)}"><span class="dn">${esc(c.day)}</span><span class="fm f-${esc(c.format)}">${esc(c.format)}</span><b>${esc(c.hook)}</b>${c.objective ? `<span class="ob o-${esc(c.objective)}">${esc(c.objective)}</span>` : ''}</button>`).join('')}</div>` : ''}`;
}
function extrasHtml() {
  const list = EX.map((e) => { const xb = e.build || {}, xp = xb.product || {};
    return e.status === 'delivered'
      ? `<div class="xrow rv"><div><span class="eyebrow">Extra product</span><b>${esc(xp.title || e.brief.name)}</b><span>${esc(xp.subtitle || e.brief.note || '')}</span></div><div class="dlb"><a class="btn" href="/p/${esc(e.product_token)}/" target="_blank" rel="noopener">Open ↗</a><button class="btn gh" data-xcopy="${esc(e.product_token)}">Copy link</button>${xp.bespoke ? `<a class="btn gh" href="/api/delivery?t=${T}&f=download&part=x:${esc(e.id)}">Download file</a><a class="btn gh" href="/api/delivery?t=${T}&f=edit&part=x:${esc(e.id)}">Edit</a>` : ''}${xb.sales ? `<button class="btn gh" data-xsales="${esc(e.id)}">Sales copy</button>` : ''}${(xb.posts || []).length ? `<button class="btn gh" data-xposts="${esc(e.id)}">Launch posts</button>` : ''}</div></div>`
      : e.status === 'unpaid' ? '' : e.status === 'declined' ? `<div class="xrow rv wait"><div><span class="eyebrow">Extra product</span><b>${esc(e.brief.name)}</b><span>This one couldn't be made. Check your email for why.</span></div></div>`
      : `<div class="xrow rv wait"><div><span class="eyebrow">Extra product · being made</span><b>${esc(e.brief.name)}</b><span>Usually ready within 48 hours. You'll get an email.</span></div></div>`; }).join('');
  return `<div class="sh" style="margin-top:44px"><div><span class="eyebrow">Extras</span><h2 style="font-size:clamp(28px,3.6vw,40px)">Add another product</h2></div><p>Same brand, its own quick start link, plus sales copy and ten launch posts. ${isMember() ? 'A$49 for members.' : 'A$79, or A$49 for members.'}</p></div>
   ${list}<div class="bx rv xform"><label>What's the product?<input id="xName" maxlength="120" placeholder="e.g. A wedding day timeline planner"></label>
   <label>Anything it must include? <small>(optional)</small><textarea id="xNote" rows="3" maxlength="480" placeholder="Screens, topics, who it's for"></textarea></label>
   <label class="xagree"><input type="checkbox" id="xAgree"> Every extra is personalised, so there are no change-of-mind refunds. Your rights under Australian Consumer Law still apply.</label>
   <button class="btn" id="xGo">Order for ${isMember() ? 'A$49' : 'A$79'}</button></div>`;
}
async function mPost(f, body) { return fetch('/api/member?f=' + f, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ t: T, ...body }) }).then((r) => r.json()).catch(() => ({ error: 'Network' })); }
function bindMember() {
  const P = $('#p-member'); if (!P) return;
  const go = async (btn, f, body) => { btn.disabled = true; const r = await mPost(f, body); if (r.url) location.href = r.url; else { btn.disabled = false; toast(r.error || 'That didn\'t work. Try again.'); } return r; };
  if ($('#mJoin')) $('#mJoin').onclick = (e) => go(e.target, 'join');
  if ($('#mCancel')) $('#mCancel').onclick = () => { $('#sheetIn').classList.remove('wide');
    $('#sheetIn').innerHTML = `<span class="eyebrow">Membership</span><h3>Cancel your membership?</h3><p style="opacity:.8;margin-bottom:16px">It stays on until ${fmtD(MB.until)}, then stops. You won't be charged again, and every month you've received stays on this page.</p><div style="display:flex;gap:10px;flex-wrap:wrap"><button class="btn" id="mYes">Cancel membership</button><button class="btn gh" id="cls">Keep it</button></div>`;
    $('#sheet').classList.add('on'); $('#cls').onclick = () => $('#sheet').classList.remove('on');
    $('#mYes').onclick = async (e) => { e.target.disabled = true; const r = await mPost('cancel'); if (r.status) { Object.assign(MB, { status: r.status, until: r.until, cancelling: r.cancelling }); $('#sheet').classList.remove('on'); repaintMember(); toast('Cancelled. It runs until ' + fmtD(r.until) + '.'); } else { e.target.disabled = false; toast(r.error || 'That didn\'t work.'); } }; };
  if ($('#mResume')) $('#mResume').onclick = async (e) => { e.target.disabled = true; const r = await mPost('resume'); if (r.status) { Object.assign(MB, { status: r.status, until: r.until, cancelling: r.cancelling }); repaintMember(); toast('Your membership will keep going.'); } else { e.target.disabled = false; toast(r.error || 'That didn\'t work.'); } };
  $$('.mtabs button', P).forEach((b) => b.onclick = () => { $$('.mtabs button', P).forEach((x) => x.classList.toggle('on', x === b)); const k = +b.dataset.mi; $('#mdrop').innerHTML = dropHtml(DR[k], k); bindDrop(); reveal(); });
  bindDrop();
  if ($('#xGo')) $('#xGo').onclick = (e) => { const name = $('#xName').value.trim(); if (name.length < 3) return toast('Give the product a name or a few words about it'); if (!$('#xAgree').checked) return toast('Tick the box first');
    go(e.target, 'extra', { name, note: $('#xNote').value.trim(), agree: true, period: P.dataset.period || '' }); };
  $$('[data-xcopy]', P).forEach((b) => b.onclick = () => copy(location.origin + '/p/' + b.dataset.xcopy + '/', 'Link copied'));
  $$('[data-xsales]', P).forEach((b) => b.onclick = () => { const e = EX.find((x) => x.id === b.dataset.xsales), sa = e.build.sales || {}; $('#sheetIn').classList.remove('wide');
    const txt = [sa.headline, sa.sub, (sa.bullets || []).map((x) => '• ' + x).join('\n'), sa.description].filter(Boolean).join('\n\n');
    $('#sheetIn').innerHTML = `<span class="eyebrow">Sales copy</span><h3>${esc(sa.headline || '')}</h3><pre>${esc(txt)}</pre><div style="display:flex;gap:10px"><button class="btn" id="xc">Copy</button><button class="btn gh" id="cls">Close</button></div>`;
    $('#sheet').classList.add('on'); $('#xc').onclick = () => copy(txt, 'Sales copy copied'); $('#cls').onclick = () => $('#sheet').classList.remove('on'); });
  $$('[data-xposts]', P).forEach((b) => b.onclick = () => { const e = EX.find((x) => x.id === b.dataset.xposts), ps = e.build.posts || []; $('#sheetIn').classList.add('wide');
    $('#sheetIn').innerHTML = `<span class="eyebrow">Launch posts</span><h3>${esc((e.build.product || {}).title || e.brief.name)}</h3><div class="cal" style="grid-template-columns:repeat(auto-fill,minmax(150px,1fr))">${ps.map((c, j) => `<button class="cd" data-xp="${j}"><span class="dn">${esc(c.day || j + 1)}</span><span class="fm f-${esc(c.format)}">${esc(c.format)}</span><b>${esc(c.hook)}</b></button>`).join('')}</div><button class="btn gh" id="cls" style="margin-top:16px">Close</button>`;
    $('#sheet').classList.add('on'); $('#cls').onclick = () => $('#sheet').classList.remove('on');
    $$('#sheetIn [data-xp]').forEach((x) => x.onclick = () => { const j = +x.dataset.xp, key = 'x:' + e.id + ':' + j; openPost(ps[j], { get: () => !!S.m[key], set: (v) => { S.m[key] = v; } }); }); });
}
function bindDrop() {
  const P = $('#p-member');
  $$('[data-dp]', P).forEach((b) => b.onclick = () => { const [k, j] = b.dataset.dp.split(':').map(Number), d = DR[k], c = (d.drop.content_plan || [])[j], key = d.period + ':' + j;
    openPost(c, { get: () => !!S.m[key], set: (v) => { S.m[key] = v; b.classList.toggle('done', v); } }); });
  $$('[data-xname]', P).forEach((b) => b.onclick = () => { $('#xName').value = b.dataset.xname; $('#xNote').value = b.dataset.xnote; P.dataset.period = b.dataset.xperiod; $('.xform').scrollIntoView({ behavior: 'smooth', block: 'center' }); $('#xName').focus({ preventScroll: true }); });
}
function repaintMember() { $('#p-member').innerHTML = memberHtml(); bindMember(); reveal(); }
bindMember();
bindWebsite();
(async () => {
  const q = new URLSearchParams(location.search), j = q.get('joined'), x = q.get('extra'), w = q.get('website');
  if (w) {
    history.replaceState(null, '', location.pathname + '#website'); show('website', false);
    const r = await fetch(`/api/member?f=website_confirm&t=${T}&s=${encodeURIComponent(w)}`).then((r) => r.json()).catch(() => ({}));
    if (r.paid) { location.replace(location.pathname + '?site=1#website'); return; }
    toast('Still confirming your payment. Refresh in a minute.'); return;
  }
  if (q.get('site')) { history.replaceState(null, '', location.pathname + '#website'); confetti(); toast('Your website is live'); }
  if (j || x) {
    history.replaceState(null, '', location.pathname + '#member'); show('member', false);
    const r = await fetch(`/api/member?f=${j ? 'confirm' : 'extra_confirm'}&t=${T}&s=${encodeURIComponent(j || x)}`).then((r) => r.json()).catch(() => ({}));
    if (j && r.member) { location.replace(location.pathname + '?welcome=1#member'); return; }
    if (x && r.paid) { EX.unshift({ id: 'new', status: 'waiting', brief: r.brief }); repaintMember(); confetti(); toast('Ordered. Your extra is being made.'); return; }
    toast('Still confirming your payment. Refresh in a minute.');
  }
  if (q.get('welcome')) { history.replaceState(null, '', location.pathname + '#member'); confetti(); toast('Welcome to the membership'); }
  if (MB) { const r = await fetch(`/api/member?f=check&t=${T}`).then((r) => r.json()).catch(() => null);
    if (r && r.status && (r.status !== MB.status || r.cancelling !== MB.cancelling || r.until !== MB.until)) { Object.assign(MB, { status: r.status, until: r.until, cancelling: r.cancelling }); repaintMember(); } }
})();
// PDF editions: the server gives print-ready HTML, the renderer turns it into a PDF.
$$('.pdfb').forEach((b) => b.onclick = async () => {
  const ed = b.dataset.ed, lab = b.textContent; b.disabled = true; b.textContent = 'Making your PDF…';
  try {
    const html = await (await fetch(`/b/${T}/edition/${ed}`)).text();
    const r = await (await fetch('/api/render', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ html }) })).json();
    if (!r.pdf) throw new Error(r.error || 'no pdf');
    const bin = Uint8Array.from(atob(r.pdf), (c) => c.charCodeAt(0)), a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([bin], { type: 'application/pdf' })); a.download = (P.title || 'product').replace(/[^a-z0-9]+/gi, '-').toLowerCase() + '-' + ed + '.pdf'; a.click(); toast('PDF downloaded');
  } catch (e) { toast('That didn\'t work. Try again in a minute.'); }
  b.disabled = false; b.textContent = lab;
});
const lightC = (h) => { const n = parseInt(String(h).slice(1), 16); return ((n >> 16) * 299 + ((n >> 8) & 255) * 587 + (n & 255) * 114) / 1000 > 150; };
// Brand files, drawn in the browser with her own fonts so nothing needs a server.
const CV = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; };
const saveImg = (c, name) => c.toBlob((b) => { const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = name; a.click(); toast('Downloaded'); });
const fitText = (ctx, text, font, max, start) => { let s = start; do { ctx.font = `600 ${s}px ${font}`; s -= 4; } while (ctx.measureText(text).width > max && s > 20); return s + 4; };
const slugN = (B.name || 'brand').toLowerCase().replace(/[^a-z0-9]+/g, '-');
async function asset(kind) {
  const css = getComputedStyle(document.body), col = (v) => css.getPropertyValue(v).trim(), FH = `'${X.fh}', Georgia, serif`, FB = `'${X.fb}', system-ui, sans-serif`;
  await Promise.all([document.fonts.load(`600 80px '${X.fh}'`), document.fonts.load(`400 30px '${X.fb}'`)]).catch(() => {});
  if (kind === 'logo-dark' || kind === 'logo-light') {
    const [c, x] = CV(2400, 700), fg = kind === 'logo-dark' ? col('--p') : '#ffffff';
    const s = fitText(x, B.name, FH, 2200, 300); x.fillStyle = fg; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(B.name, 1200, B.tagline ? 300 : 350);
    if (B.tagline) { x.font = `400 ${Math.round(s * .26)}px ${FB}`; x.globalAlpha = .8; x.fillText(B.tagline, 1200, 300 + s * .62); }
    return saveImg(c, `${slugN}-logo-${kind === 'logo-dark' ? 'main' : 'light'}.png`);
  }
  if (kind === 'avatar') {
    const [c, x] = CV(1080, 1080); x.fillStyle = col('--p'); x.fillRect(0, 0, 1080, 1080);
    const g = x.createRadialGradient(820, 240, 0, 820, 240, 520); g.addColorStop(0, col('--a') + 'aa'); g.addColorStop(1, col('--p') + '00'); x.fillStyle = g; x.fillRect(0, 0, 1080, 1080);
    x.fillStyle = col('--on'); x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `600 420px ${FH}`; x.fillText(initials(B.name), 540, 560);
    return saveImg(c, `${slugN}-profile-picture.png`);
  }
  if (kind === 'story') {
    const [c, x] = CV(1080, 1920), g = x.createLinearGradient(0, 0, 0, 1920); g.addColorStop(0, col('--p')); g.addColorStop(1, col('--t')); x.fillStyle = g; x.fillRect(0, 0, 1080, 1920);
    const r = x.createRadialGradient(880, 300, 0, 880, 300, 700); r.addColorStop(0, col('--a') + '99'); r.addColorStop(1, col('--a') + '00'); x.fillStyle = r; x.fillRect(0, 0, 1080, 1920);
    x.fillStyle = col('--on'); x.globalAlpha = .9; x.textAlign = 'center'; x.font = `600 54px ${FH}`; x.fillText(B.name, 540, 1800);
    return saveImg(c, `${slugN}-story-background.png`);
  }
}
$$('[data-asset]').forEach((b) => b.onclick = () => asset(b.dataset.asset));
$('#guide') && ($('#guide').onclick = async () => {
  const b = $('#guide'), lab = b.textContent; b.disabled = true; b.textContent = 'Making your guide…';
  const cols = X.colors || {}, names = { primary: 'Main', secondary: 'Soft', accent: 'Pop', background: 'Base', text: 'Ink' };
  const gf = 'https://fonts.googleapis.com/css2?family=' + encodeURIComponent(X.fh) + ':wght@400;600&family=' + encodeURIComponent(X.fb) + ':wght@400;600&display=swap';
  const html = `<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="${gf}"><style>@page{size:A4;margin:0}body{margin:0;font-family:'${X.fb}',sans-serif;color:${cols.text};background:${cols.background};-webkit-print-color-adjust:exact;print-color-adjust:exact}
  .pg{padding:18mm;height:297mm;box-sizing:border-box;break-after:page}.hero{background:${cols.primary};color:#fff;border-radius:6mm;padding:16mm;margin-bottom:10mm}.hero h1{font-family:'${X.fh}',serif;font-size:40pt;margin:0}h2{font-family:'${X.fh}',serif;color:${cols.primary};font-size:18pt;margin:8mm 0 3mm}
  .sw{display:flex;gap:4mm}.sw div{flex:1;height:30mm;border-radius:4mm;padding:3mm;display:flex;flex-direction:column;justify-content:flex-end;font-size:9pt;border:1px solid rgba(0,0,0,.08)}.f1{font-family:'${X.fh}',serif;font-size:28pt}.f2{font-size:12pt}
  .two{display:grid;grid-template-columns:1fr 1fr;gap:6mm}.box{background:#fff;border-radius:4mm;padding:5mm;font-size:10.5pt}.box p{margin:0 0 2mm}</style></head><body>
  <div class="pg"><div class="hero"><div style="font-size:9pt;letter-spacing:2pt;opacity:.8">BRAND GUIDE</div><h1>${esc(B.name)}</h1><p style="margin:3mm 0 0;opacity:.9">${esc(B.tagline)}</p></div>
  <h2>Colours</h2><div class="sw">${Object.entries(cols).map(([k, v]) => `<div style="background:${v};color:${lightC(v) ? '#1d1d1d' : '#fff'}"><b>${names[k] || k}</b>${v}</div>`).join('')}</div>
  <p style="font-size:9.5pt;opacity:.8">Use Main for headings and buttons, Base for backgrounds, Ink for text, Soft for panels, and Pop sparingly for highlights.</p>
  <h2>Fonts</h2><div class="two"><div class="box"><div class="f1">${esc(X.fh)}</div><p>Headings and hooks. Keep them short.</p></div><div class="box"><div class="f2"><b>${esc(X.fb)}</b></div><p>Everything else: captions, body text, buttons. Both are free in Canva and Google Fonts.</p></div></div>
  <h2>Voice</h2><div class="two"><div class="box"><b>${(BR.words || []).map(esc).join(' · ')}</b>${(BR.say || []).map((x) => `<p>“${esc(x)}”</p>`).join('')}</div><div class="box"><b>Never</b>${(BR.avoid || []).map((x) => `<p>${esc(x)}</p>`).join('')}</div></div>
  <h2>Bio</h2><div class="box"><p>${esc(BR.bio)}</p></div>
  <h2>On social posts</h2><div class="box"><p>Hook in the heading font, big, in the top third. One idea per slide. Main or Base backgrounds, Pop for one highlight. Keep your logo small, bottom centre.</p></div></div></body></html>`;
  try {
    const r = await (await fetch('/api/render', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ html }) })).json();
    const bin = Uint8Array.from(atob(r.pdf), (ch) => ch.charCodeAt(0)), a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([bin], { type: 'application/pdf' })); a.download = slugN + '-brand-guide.pdf'; a.click(); toast('Brand guide downloaded');
  } catch (e) { toast("That didn't work. Try again in a minute."); }
  b.disabled = false; b.textContent = lab;
});
// Change requests: three in the first 30 days, applied by the build task with everything connected updated.
const PARTS = { name: 'Business name', price: 'Price', look: 'Colours and fonts', product: 'Something in the product', audience: 'Who it\'s for', content: 'Posts or emails', other: 'Something else' };
$('#chg').onclick = () => {
  const until = M.changes_until ? new Date(M.changes_until) : null, open = until && until > new Date() && (M.changes_left ?? 0) > 0;
  $('#sheetIn').classList.remove('wide');
  $('#sheetIn').innerHTML = `<span class="eyebrow">Change something</span><h3>${open ? 'What would you like changed?' : 'Changes'}</h3>
    <p style="margin-bottom:14px">Words, sections, colours, logo or price? <a href="/b/${T}/edit" style="color:var(--p);font-weight:700">Edit it yourself</a> and it updates straight away. Use a change request below for bigger jobs, like a new business name across everything.</p>
    ${open ? `<p style="opacity:.8;margin-bottom:14px">You have ${M.changes_left} change${M.changes_left === 1 ? '' : 's'} left until ${until.toLocaleDateString('en-AU', { day: 'numeric', month: 'long' })}. Anything connected gets updated too, so a new price also changes your sales page and posts. Usually ready within a day.</p>
    <select id="cpart">${Object.entries(PARTS).map(([k, v]) => `<option value="${k}">${v}</option>`).join('')}</select>
    <textarea id="cnote" rows="4" placeholder="Describe the change you'd like"></textarea>
    <div style="display:flex;gap:10px"><button class="btn" id="csend">Send</button><button class="btn gh" id="cls">Close</button></div>`
    : `<p style="opacity:.8">${until && until <= new Date() ? 'The free change window has closed.' : 'You\'ve used your three free changes.'} Email hello@launchwellco.com if something isn't right.</p><button class="btn gh" id="cls">Close</button>`}
    ${(M.changes || []).length ? `<div class="chlist">${M.changes.map((c) => `<div><b>${esc(PARTS[c.part] || c.part)}</b> · ${esc(c.status === 'done' ? 'Done' : 'In progress')}<small>${esc(c.note)}</small></div>`).join('')}</div>` : ''}`;
  $('#sheet').classList.add('on'); $('#cls').onclick = () => $('#sheet').classList.remove('on');
  const send = $('#csend');
  if (send) send.onclick = async () => {
    const note = $('#cnote').value.trim(); if (note.length < 3) return toast('Add a few words about the change');
    send.disabled = true;
    const r = await fetch(`/api/delivery?t=${T}&f=change`, { method: 'POST', body: JSON.stringify({ part: $('#cpart').value, note }) }).then((x) => x.json()).catch(() => ({}));
    if (r.ok) { M.changes = [...(M.changes || []), { part: $('#cpart').value, note, status: 'waiting' }]; M.changes_left = r.left; $('#sheet').classList.remove('on'); toast('Got it. You\'ll get an email when it\'s done.'); }
    else { send.disabled = false; toast(r.error === 'used' ? 'No free changes left' : r.error === 'expired' ? 'The change window has closed' : 'That didn\'t send. Try again.'); }
  };
};
// open what they had open last time (first visit: the first two), then go to the section in the link if there is one
(store.get(OPENKEY) || ['product', 'setup']).forEach((id) => setOpen(id, true));
const lastSec = store.get(LASTKEY), lastT = lastSec && (SEC.find((x) => x[0] === lastSec) || [])[1];
if (lastT && $('.start-after')) { $('.start-after').insertAdjacentHTML('afterend', `<button class="resume" id="resume">Pick up where you left off: ${lastT} ↓</button>`); $('#resume').onclick = () => show(lastSec, true); }
if (location.hash.length > 1) show(location.hash.slice(1), true);
window.addEventListener('hashchange', () => show(location.hash.slice(1), true));
if (['#product', '#emails', '#website'].includes(location.hash)) $$('.panel.on iframe[data-src]').forEach((f) => f.src = f.dataset.src);
</script></body></html>"""
