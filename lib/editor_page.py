"""The buyer's editor (/b/<token>/edit), in her own look.

Everything is edited client-side on a working copy; the live preview and Save both go through
/api/delivery (f=preview, f=save), which reshapes the edits onto the stored build (lib/editor.py).
"""
import html
import json

from engine.interactive import LOOKS, LOOK_BY_ID, palette
from lib.build_page import GF
from lib.editor import CARD_LISTS, LINE_LISTS, LOCKED


def render(token, b, versions=0):
    look = LOOK_BY_ID.get(b.get("look")) or LOOKS["looks"][0]
    c = palette({"look": look["id"], "colors": (b.get("product") or {}).get("colors")})
    fh, fb = LOOKS["fonts"][look["heading"]]["family"], LOOKS["fonts"][look["body"]]["family"]
    fams = "&".join("family=" + GF[f] for f in dict.fromkeys([fh, fb]) if f in GF)
    looks = [{"id": l["id"], "name": l["name"], "mood": l.get("mood", ""), "colors": l.get("colors") or {},
              "fh": LOOKS["fonts"][l["heading"]]["family"], "fb": LOOKS["fonts"][l["body"]]["family"]} for l in LOOKS["looks"]]
    b = {k: v for k, v in b.items() if k != "_meta"}
    data = json.dumps({"token": token, "b": b, "looks": looks, "templates": LOOKS["templates"], "versions": versions,
                       "locked": sorted(LOCKED), "lines": sorted(LINE_LISTS), "cards": {k: list(v) for k, v in CARD_LISTS.items()}},
                      ensure_ascii=False).replace("</", "<\\/")
    css_vars = (f":root{{--p:{c['primary']};--bg:{c['background']};--t:{c['text']};--a:{c['accent']};--s:{c['secondary']};"
                f"--on:{c['on_primary']};--fh:'{fh}',Georgia,serif;--fb:'{fb}',system-ui,sans-serif}}")
    return (TEMPLATE.replace("{{NAME}}", html.escape(b.get("name") or "Your business")).replace("{{FONTS}}", fams)
            .replace("/*VARS*/", css_vars).replace("{{DATA}}", data))


TEMPLATE = r"""<!doctype html><html lang="en-AU"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex"><title>Edit {{NAME}} | Launchwell</title>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{{FONTS}}&display=swap">
<style>
/*VARS*/
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--t);font:16px/1.5 var(--fb);-webkit-font-smoothing:antialiased}
h1,h2,h3{font-family:var(--fh);font-weight:600;margin:0;line-height:1.1;letter-spacing:-.01em}
button,input,textarea,select{font:inherit;color:inherit}button{cursor:pointer}
.top{position:sticky;top:0;z-index:30;display:flex;align-items:center;gap:10px;padding:12px 18px;background:var(--p);color:var(--on)}
.top a{color:var(--on);text-decoration:none;font-weight:600;font-size:15px;white-space:nowrap}
.top .st{flex:1;font-size:14px;opacity:.85;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.btn{border:0;border-radius:999px;padding:11px 20px;font-weight:600;background:var(--p);color:var(--on);transition:transform .15s,opacity .15s}
.btn:hover{transform:translateY(-1px)}.btn:disabled{opacity:.45;transform:none;cursor:default}
.btn.gh{background:transparent;color:var(--p);box-shadow:inset 0 0 0 1.5px var(--p)}
.top .btn{background:var(--bg);color:var(--p)}.top .btn.gh{background:transparent;color:var(--on);box-shadow:inset 0 0 0 1.5px color-mix(in srgb,var(--on) 55%,transparent)}
.sm{padding:7px 13px;font-size:14px}
.wrap>div{min-width:0}
.wrap{display:grid;grid-template-columns:minmax(0,1fr) 380px;gap:34px;max-width:1180px;margin:0 auto;padding:26px 20px 120px}
.tabs{display:flex;gap:6px;overflow-x:auto;padding:4px 0 18px;scrollbar-width:none}.tabs::-webkit-scrollbar{display:none}
.tabs button{border:0;background:#fff;white-space:nowrap;padding:10px 16px;border-radius:999px;font-weight:600;font-size:15px}
.tabs button.on{background:var(--p);color:var(--on)}
.intro{margin:0 0 20px;opacity:.8;max-width:60ch}
h2.ph{font-size:clamp(30px,4vw,42px);color:var(--p);margin:4px 0 8px}
.card{background:#fff;border-radius:22px;padding:18px 20px;margin:0 0 14px;box-shadow:0 1px 0 color-mix(in srgb,var(--t) 7%,transparent)}
.card.off{opacity:.55}
.sec-h{display:flex;align-items:center;gap:10px}
.sec-h .ic{flex:none;width:40px;height:40px;border-radius:13px;display:grid;place-items:center;background:color-mix(in srgb,var(--a) 20%,#fff);font-size:18px}
.sec-h .nm{flex:1;min-width:0;border:0;background:none;text-align:left;padding:0}.sec-h .nm b{display:block;font-size:17px;line-height:1.25}.sec-h .nm small{opacity:.65;font-size:13px}
.ctl{display:flex;gap:4px;flex-wrap:wrap;justify-content:flex-end}
.ctl button{border:0;background:color-mix(in srgb,var(--t) 7%,transparent);border-radius:10px;min-width:36px;height:36px;padding:0 10px;font-size:14px;font-weight:600}
.ctl button.on{background:var(--p);color:var(--on)}
.body{margin-top:16px;display:none}.open .body{display:block}
label.f{display:block;margin:0 0 14px}
label.f>span{display:block;font-size:13px;font-weight:700;letter-spacing:.04em;margin-bottom:5px;opacity:.8}
input.i,textarea.i,select.i{width:100%;border:1.5px solid color-mix(in srgb,var(--t) 16%,transparent);border-radius:14px;padding:11px 13px;background:#fff;font-size:16px;line-height:1.45}
textarea.i{resize:vertical;min-height:52px}
input.i:focus,textarea.i:focus{outline:0;border-color:var(--p);box-shadow:0 0 0 3px color-mix(in srgb,var(--p) 18%,transparent)}
.grp{border-left:3px solid color-mix(in srgb,var(--a) 45%,transparent);padding:2px 0 2px 14px;margin:0 0 16px}
.grp>.gt{font-size:13px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--a);margin-bottom:8px;display:flex;justify-content:space-between;align-items:center;gap:8px}
.line{display:flex;gap:6px;margin-bottom:6px}.line input{flex:1}
.x{border:0;background:color-mix(in srgb,var(--t) 7%,transparent);border-radius:10px;width:40px;flex:none;font-size:18px}
.add{border:1.5px dashed color-mix(in srgb,var(--t) 25%,transparent);background:none;border-radius:14px;padding:9px 14px;font-weight:600;font-size:14px;margin:2px 0 6px}
.looks{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:12px}
.lk{border:0;border-radius:18px;padding:14px;text-align:left;background:#fff;box-shadow:inset 0 0 0 1.5px color-mix(in srgb,var(--t) 10%,transparent)}
.lk.on{box-shadow:inset 0 0 0 3px var(--p)}.lk b{display:block;font-size:19px;margin:8px 0 2px;font-weight:600}.lk small{opacity:.7;font-size:12px}
.dots{display:flex;gap:4px}.dots i{width:22px;height:22px;border-radius:50%;box-shadow:inset 0 0 0 1px rgba(0,0,0,.08)}
.cols{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:10px}
.cols label{display:flex;align-items:center;gap:10px;background:#fff;border-radius:14px;padding:10px 12px;font-size:14px;font-weight:600}
.cols input{width:38px;height:38px;border:0;padding:0;background:none;border-radius:50%}
.logo-box{display:flex;align-items:center;gap:16px;flex-wrap:wrap}.logo-box img{max-height:70px;max-width:220px;object-fit:contain;background:var(--bg);border-radius:12px;padding:8px}
.prev{position:sticky;top:82px;align-self:start}
.prev .phone{width:340px;height:680px;margin:0 auto;border-radius:52px;background:#0c0f14;padding:34px 12px 12px;box-shadow:0 40px 90px rgba(0,0,0,.28);position:relative}
.prev .phone::before{content:"";position:absolute;top:12px;left:50%;width:84px;height:16px;margin-left:-42px;border-radius:20px;background:#0c0f14}
.prev iframe{width:100%;height:100%;border:0;border-radius:41px;background:var(--bg)}
.prev .pt{display:flex;gap:6px;justify-content:center;margin-bottom:12px}
.prev .pt button{border:0;background:#fff;border-radius:999px;padding:8px 14px;font-weight:600;font-size:14px}.prev .pt button.on{background:var(--p);color:var(--on)}
.prev p{font-size:13px;opacity:.7;text-align:center;margin:12px 0 0}
.fab{display:none}
.toast{position:fixed;left:50%;bottom:26px;transform:translate(-50%,30px);opacity:0;background:var(--t);color:var(--bg);padding:12px 18px;border-radius:14px;font-weight:600;font-size:15px;transition:all .3s;z-index:60;max-width:90vw;text-align:center}
.toast.on{opacity:1;transform:translate(-50%,0)}
.post-h{display:flex;gap:12px;align-items:center}.post-h .d{flex:none;width:44px;height:44px;border-radius:14px;background:var(--p);color:var(--on);display:grid;place-items:center;font-family:var(--fh);font-size:19px}
.pill{display:inline-block;font-size:11px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;padding:3px 9px;border-radius:999px;background:color-mix(in srgb,var(--a) 18%,#fff);margin-left:6px}
@media(max-width:900px){
 .wrap{grid-template-columns:minmax(0,1fr);padding:18px 14px 120px}
 .prev{display:none;position:fixed;inset:0;z-index:50;background:color-mix(in srgb,var(--bg) 96%,#000);padding:14px;overflow:auto}
 .prev.show{display:block}.prev .phone{width:min(340px,92vw);height:min(680px,78vh)}
 .fab{display:flex;position:fixed;right:16px;bottom:18px;z-index:40;box-shadow:0 14px 30px rgba(0,0,0,.25)}
 .top .st{display:none}.top a{font-size:14px}.top .lg{display:none}.top{gap:6px;padding:10px 12px}.top .sm{padding:7px 11px}
}
.hlp{position:fixed;inset:0;z-index:70;background:rgba(0,0,0,.45);display:none;align-items:flex-start;justify-content:center;padding:4vh 14px;overflow:auto}.hlp.on{display:flex}
.hlp .hin{background:var(--bg);border-radius:26px;padding:26px 24px;max-width:620px;width:100%;box-shadow:0 30px 80px rgba(0,0,0,.3)}
.hlp h2{font-size:32px;color:var(--p);margin-bottom:14px}.hlp ol{padding-left:22px;margin:0 0 16px}.hlp li{margin-bottom:10px}
.hlp .note{background:#fff;border-radius:16px;padding:13px 15px;margin:0 0 10px;font-size:15px}.hlp .btn{margin-top:8px}
.closep{display:none}@media(max-width:900px){.closep{display:block;margin:12px auto 0}}
</style></head><body>
<header class="top"><a id="back">&larr; Your build</a><span class="st" id="st">All changes saved</span>
<button class="btn gh sm" id="help">How to<span class="lg"> edit</span></button><button class="btn gh sm" id="undo" title="Go back to how it was before your last save">Undo<span class="lg"> last save</span></button><button class="btn sm" id="save" disabled>Save</button></header>
<div class="wrap"><div>
<nav class="tabs" id="tabs"></nav><div id="pane"></div></div>
<aside class="prev" id="prev"><div class="pt" id="ptabs"></div><div class="phone"><iframe id="frame" title="Preview"></iframe></div>
<p>Preview only. Customers see the changes once you tap Save.</p><button class="btn gh closep" id="closep">Back to editing</button></aside></div>
<button class="btn fab" id="fab">Preview</button>
<div class="toast" id="toast" role="status"></div>
<div class="hlp" id="hlp" role="dialog" aria-modal="true" aria-labelledby="hlpT"><div class="hin">
<h2 id="hlpT">How to edit your build</h2>
<ol>
<li><b>Pick what to change.</b> Use the tabs at the top: your product, look and logo, name and price, free tool, sales page, posts or emails.</li>
<li><b>Change the words.</b> Tap a section to open it, then type over anything. Put two stars on each side of words to make them <strong>bold</strong>, like **this**.</li>
<li><b>Check it as you go.</b> The phone beside the editor shows your changes as you type. On a phone, tap Preview at the bottom.</li>
<li><b>Move, hide or add sections.</b> Use the arrows to move a section, Hide to take it out for now (Show brings it back), and Add your own section at the bottom for something new.</li>
<li><b>Change the look.</b> In Look and logo, pick a look and layout, choose your own colours or upload your logo. A PNG with a clear background works best.</li>
<li><b>Tap Save.</b> One save updates your product, quick start link, download and PDFs. Customers see the change the next time they open it, and nothing they've already filled in is lost.</li>
<li><b>Changed your mind?</b> Undo last save takes it back one save at a time. Your last ten saves are kept.</li>
</ol>
<div class="note"><b>Hosting it yourself?</b> Your own copy doesn't update by itself. After you save, download the files again from your build page and upload them where you host it, the same way you did the first time.</div>
<div class="note"><b>What stays locked.</b> Calculator maths, quiz scoring and source links can't be changed here, so nothing breaks. For those, or a bigger job like a new business name across everything, use Change something on your build page.</div>
<button class="btn" id="hlpX">Got it</button></div></div>
<script type="application/json" id="data">{{DATA}}</script>
<script>
const X = JSON.parse(document.getElementById('data').textContent), T = X.token, ORIG = X.b;
const LOCKED = new Set(X.locked), LINES = new Set(X.lines), CARDS = X.cards;
const HIDE = new Set(['why', 'measure', 'clip', 'story_prompt', 'minutes', 'timings', 'explain', 'hero', 'repeatable', 'weeks', 'custom', 'hidden', '_src', '_new']);
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (t) => String(t ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const toast = (m, ms) => { const t = $('#toast'); t.textContent = m; t.classList.add('on'); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove('on'), ms || 2600); };
const clone = (o) => JSON.parse(JSON.stringify(o));
$('#back').href = '/b/' + T;

// Working copy: every original card and section remembers where it came from, so the server can match it up.
function tag(o) {
  if (Array.isArray(o)) { o.forEach(tag); return o; }
  if (o && typeof o === 'object') for (const [k, v] of Object.entries(o)) { if (CARDS[k] && Array.isArray(v)) v.forEach((c, i) => { if (c && typeof c === 'object') c._src = i; }); tag(v); }
  return o;
}
function work(b) {
  const w = clone({ name: b.name, tagline: b.tagline, look: b.look, template: b.template, product: b.product || {}, sales: b.sales || {}, content_plan: b.content_plan || [], emails: b.emails || {}, lead_magnet: b.lead_magnet || null });
  tag(w);
  // original sections keep their place number; sections she added herself travel as her own (with their pinned id)
  const mark = (a) => (a || []).map((s, i) => s.custom ? { ...s, _new: true } : { ...s, _src: i });
  w.product.screens = mark(w.product.screens);
  if (w.lead_magnet && w.lead_magnet.product) w.lead_magnet.product.screens = mark(w.lead_magnet.product.screens);
  return w;
}
let W = work(ORIG), dirty = false, versions = X.versions || 0;
function changed() { dirty = true; $('#save').disabled = false; $('#st').textContent = 'Unsaved changes'; schedulePreview(); }
function setUndo() { $('#undo').disabled = !versions; }
setUndo();
window.addEventListener('beforeunload', (e) => { if (dirty) { e.preventDefault(); e.returnValue = ''; } });

// ---------- generic fields ----------
const LABEL = { title: 'Heading', subtitle: 'Subheading', summary: 'Short description', intro: 'Intro', body: 'Text', welcome: 'Welcome message', footer: 'Footer note',
  privacy: 'Privacy note', label: 'Label', hint: 'Helper text', term: 'Term', detail: 'Detail', q: 'Question', a: 'Answer', big: 'Big number or word', note: 'Note',
  result_label: 'Result label', entry_label: 'Name for each entry', items: 'Items', points: 'Points', categories: 'Categories', options: 'Options', unit: 'Unit',
  headline: 'Headline', subheadline: 'Subheadline', cta: 'Button text', bullets: 'Bullet points', who_for: 'Who it\'s for', faq: 'Questions and answers', price_aud: 'Price (A$)',
  hook: 'Hook', on_screen: 'Text on screen', caption: 'Caption', hashtags: 'Hashtags', show: 'What to film or show', subject: 'Subject line', preview: 'Preview text',
  when: 'When it sends', trigger: 'What starts it', from_label: 'From name', from: 'From', next: 'Next step', promise: 'Promise', cards: 'Cards', callouts: 'Tip boxes',
  inputs: 'Inputs', outputs: 'Results', questions: 'Questions', groups: 'Groups', fields: 'Fields', results: 'Results', setup: 'Setting up', pre: 'Before they buy', post: 'After they buy' };
const lab = (k) => LABEL[k] || String(k).replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase());
const LONG = new Set(['body', 'welcome', 'intro', 'caption', 'detail', 'a', 'privacy', 'footer', 'show', 'promise', 'why', 'summary', 'subheadline', 'note']);
const editable = (v, k) => {
  if (LOCKED.has(k) || HIDE.has(k)) return false;
  if (typeof v === 'string') return true;
  if (Array.isArray(v)) return LINES.has(k) && v.every((x) => typeof x === 'string') || !!CARDS[k] || v.some((x) => editable(x, k));
  if (v && typeof v === 'object') return Object.entries(v).some(([kk, vv]) => editable(vv, kk));
  return false;
};
// path is an array into W; get/set by path
const at = (p) => p.reduce((o, k) => o[k], W);
const setAt = (p, v) => { const o = at(p.slice(0, -1)); o[p[p.length - 1]] = v; };
const P = (p) => esc(JSON.stringify(p));

function input(path, v, k) {
  const long = LONG.has(k) || String(v).length > 70;
  return `<label class="f"><span>${esc(lab(k))}</span>${long ? `<textarea class="i" rows="${Math.min(10, Math.max(2, Math.ceil(String(v).length / 60)))}" data-p="${P(path)}">${esc(v)}</textarea>` : `<input class="i" value="${esc(v)}" data-p="${P(path)}">`}</label>`;
}
function fields(obj, path, depth) {
  let h = '';
  for (const [k, v] of Object.entries(obj)) {
    if (!editable(v, k)) continue;
    const p = [...path, k];
    if (typeof v === 'string') h += input(p, v, k);
    else if (Array.isArray(v) && LINES.has(k) && v.every((x) => typeof x === 'string')) {
      h += `<div class="grp"><div class="gt">${esc(lab(k))}</div>${v.map((x, i) => `<div class="line"><input class="i" value="${esc(x)}" data-p="${P([...p, i])}"><button class="x" data-del="${P([...p, i])}" aria-label="Remove">×</button></div>`).join('')}<button class="add" data-addline="${P(p)}">+ Add a line</button></div>`;
    } else if (Array.isArray(v) && CARDS[k]) {
      h += `<div class="grp"><div class="gt">${esc(lab(k))}</div>${v.map((c, i) => `<div class="grp"><div class="gt">${i + 1}<button class="x" data-del="${P([...p, i])}" aria-label="Remove">×</button></div>${CARDS[k].map((ck) => input([...p, i, ck], c[ck] || '', ck)).join('')}</div>`).join('')}<button class="add" data-addcard="${P(p)}">+ Add one</button></div>`;
    } else if (Array.isArray(v)) {
      h += `<div class="grp"><div class="gt">${esc(lab(k))}</div>${v.map((x, i) => typeof x === 'string' ? input([...p, i], x, k) : `<div class="grp"><div class="gt">${i + 1}</div>${fields(x, [...p, i], depth + 1)}</div>`).join('')}</div>`;
    } else if (v && typeof v === 'object') {
      h += depth > 0 || Object.keys(v).length > 1 ? `<div class="grp"><div class="gt">${esc(lab(k))}</div>${fields(v, p, depth + 1)}</div>` : fields(v, p, depth + 1);
    }
  }
  return h;
}

// ---------- panes ----------
const icon = { lesson: '📖', checklist: '✅', quiz: '✨', planner: '🗓️', tracker: '📈', calculator: '🧮', reference: '🔎', spending: '💸' };
const open = new Set();
let tab = 'product', pview = 'product';
const TABS = [['product', 'Your product'], ['look', 'Look and logo'], ['business', 'Name and price'], ['free', 'Free tool'], ['sales', 'Sales page'], ['posts', '30 days of posts'], ['emails', 'Emails']];

function productPane(key) {
  const prod = key === 'free' ? W.lead_magnet.product : W.product, base = key === 'free' ? ['lead_magnet', 'product'] : ['product'];
  const top = {}; ['title', 'subtitle', 'welcome', 'footer', 'privacy'].forEach((k) => { if (typeof prod[k] === 'string') top[k] = prod[k]; });
  let h = key === 'free'
    ? `<h2 class="ph">Your free tool</h2><p class="intro">The free tool people get for joining your email list. Same editor as your product.</p><div class="card">${fields({ title: W.lead_magnet.title, promise: W.lead_magnet.promise }, ['lead_magnet'], 0)}</div>`
    : `<h2 class="ph">Your product</h2><p class="intro">Tap a section to change its words. Use the arrows to move a section, Hide to take one out for now, or add your own section at the bottom. Put two stars on each side of words to make them **bold**.</p>`;
  h += `<div class="card open" data-key="${key}-top"><div class="sec-h"><span class="ic">🏠</span><button class="nm" data-tog="${key}-top"><b>Front page</b><small>Title, welcome and notes</small></button></div><div class="body">${fields(top, base, 0)}</div></div>`;
  h += prod.screens.map((s, i) => {
    const id = key + ':' + (s._src ?? s.sid ?? 'n' + i);
    return `<div class="card ${open.has(id) ? 'open' : ''} ${s.hidden ? 'off' : ''}"><div class="sec-h"><span class="ic">${icon[s.type] || '📄'}</span>
      <button class="nm" data-tog="${esc(id)}"><b>${esc(s.title || 'Untitled')}</b><small>${s.hidden ? 'Hidden' : esc(s.custom || s._new ? 'Your own section' : (s.summary || s.type))}</small></button>
      <div class="ctl"><button data-mv="${i}" data-d="-1" data-k="${key}" aria-label="Move up" ${i ? '' : 'disabled'}>↑</button><button data-mv="${i}" data-d="1" data-k="${key}" aria-label="Move down" ${i < prod.screens.length - 1 ? '' : 'disabled'}>↓</button>
      <button data-hide="${i}" data-k="${key}" aria-label="${s.hidden ? 'Show' : 'Hide'}">${s.hidden ? 'Show' : 'Hide'}</button>${s.custom || s._new ? `<button data-rm="${i}" data-k="${key}" aria-label="Delete">Delete</button>` : ''}</div></div>
      <div class="body">${s._new || s.custom ? customFields(s, [...base, 'screens', i]) : fields(s, [...base, 'screens', i], 0)}</div></div>`;
  }).join('');
  h += `<button class="add" data-newsec="${key}" style="width:100%;padding:16px">+ Add your own section</button>`;
  return h;
}
function customFields(s, p) {
  s.cards = s.cards || [];
  return input([...p, 'title'], s.title || '', 'title') + input([...p, 'summary'], s.summary || '', 'summary') + (typeof s.body === 'string' ? input([...p, 'body'], s.body, 'body') : '')
    + `<div class="grp"><div class="gt">Cards</div>${s.cards.map((c, i) => `<div class="grp"><div class="gt">${i + 1}<button class="x" data-del="${P([...p, 'cards', i])}" aria-label="Remove">×</button></div>${input([...p, 'cards', i, 'title'], c.title || '', 'title')}${input([...p, 'cards', i, 'body'], c.body || '', 'body')}</div>`).join('')}<button class="add" data-addcard="${P([...p, 'cards'])}">+ Add a card</button></div>`;
}
function lookPane() {
  const cur = X.looks.find((l) => l.id === W.look) || X.looks[0];
  const cols = { ...cur.colors, ...(W.product.colors || {}) };
  const names = { primary: 'Main', accent: 'Pop', background: 'Background', text: 'Text', secondary: 'Soft' };
  return `<h2 class="ph">Look and logo</h2><p class="intro">Pick a look, a layout and your own colours. The preview updates as you go.</p>
   <div class="card"><h3 style="margin-bottom:12px">Look</h3><div class="looks">${X.looks.map((l) => `<button class="lk ${l.id === W.look ? 'on' : ''}" data-look="${l.id}"><div class="dots">${['primary', 'accent', 'secondary', 'background'].map((k) => `<i style="background:${esc(l.colors[k] || '#ddd')}"></i>`).join('')}</div><b style="font-family:'${esc(l.fh)}',serif">${esc(l.name)}</b><small>${esc(l.fh)} and ${esc(l.fb)}</small></button>`).join('')}</div></div>
   <div class="card"><h3 style="margin-bottom:12px">Layout</h3><div class="looks">${X.templates.map((t) => `<button class="lk ${t.id === (W.template || 'classic') ? 'on' : ''}" data-tpl="${t.id}"><b>${esc(t.name)}</b><small>${esc(t.about)}</small></button>`).join('')}</div></div>
   <div class="card"><h3 style="margin-bottom:6px">Your own colours</h3><p class="intro" style="margin-bottom:12px">If a colour is too light to read, your product quietly uses a darker one so it stays easy to read.</p>
    <div class="cols">${['primary', 'accent', 'secondary', 'background', 'text'].map((k) => `<label><input type="color" value="${esc(cols[k] || '#000000')}" data-col="${k}">${names[k]}</label>`).join('')}</div>
    ${W.product.colors ? '<button class="btn gh sm" id="rcol" style="margin-top:14px">Use the look\'s own colours</button>' : ''}</div>
   <div class="card"><h3 style="margin-bottom:6px">Logo</h3><p class="intro" style="margin-bottom:12px">Shows at the top of your product and on the PDF cover. Also becomes the icon when someone adds your product to their home screen. A PNG with a clear background works best.</p>
    <div class="logo-box">${W.product.logo ? `<img src="${W.product.logo}" alt="Your logo">` : ''}<label class="btn">${W.product.logo ? 'Change logo' : 'Upload logo'}<input type="file" accept="image/png,image/jpeg,image/webp" id="logo" hidden></label>${W.product.logo ? '<button class="btn gh" id="rlogo">Remove logo</button>' : ''}</div></div>`;
}
function businessPane() {
  return `<h2 class="ph">Name and price</h2><p class="intro">Your business name shows across your build page, product and brand kit.</p>
   <div class="card">${input(['name'], W.name || '', 'Business name').replace('>Business name<', '>Business name<')}${input(['tagline'], W.tagline || '', 'Tagline')}
   <label class="f"><span>Price (A$)</span><input class="i" type="number" min="1" max="5000" step="1" value="${esc(W.sales.price_aud ?? '')}" data-num="price"></label>
   <p class="intro" style="margin:0">The price shows on your sales page copy. Change it in your shop too (Payhip, Stan Store or wherever you sell).</p></div>`;
}
function salesPane() {
  const s = { ...W.sales }; delete s.price_aud;
  return `<h2 class="ph">Sales page</h2><p class="intro">The words for your sales page. Change anything, then copy it across from your build page.</p><div class="card">${fields(s, ['sales'], 0)}</div>`;
}
function postsPane() {
  return `<h2 class="ph">30 days of posts</h2><p class="intro">Tap a day to change its hook, text on screen, caption or hashtags.</p>` + W.content_plan.map((d, i) => {
    const id = 'post:' + i;
    return `<div class="card ${open.has(id) ? 'open' : ''}"><div class="sec-h post-h"><span class="d">${esc(d.day ?? i + 1)}</span><button class="nm" data-tog="${id}"><b>${esc(d.hook || 'Post')}</b><small>${esc(d.format || '')}${d.objective ? `<span class="pill">${esc(d.objective)}</span>` : ''}</small></button></div><div class="body">${fields(d, ['content_plan', i], 0)}</div></div>`;
  }).join('');
}
function emailsPane() {
  const groups = Object.entries(W.emails || {}).filter(([k, v]) => Array.isArray(v));
  return `<h2 class="ph">Emails</h2><p class="intro">Your welcome and sales emails. Tap one to change it.</p>` + groups.map(([g, list]) => `<h3 style="margin:18px 0 10px">${esc(lab(g))}</h3>` + list.map((e, i) => {
    const id = 'em:' + g + i;
    return `<div class="card ${open.has(id) ? 'open' : ''}"><div class="sec-h"><span class="ic">✉️</span><button class="nm" data-tog="${id}"><b>${esc(e.subject || e.title || 'Email ' + (i + 1))}</b><small>${esc(e.when || '')}</small></button></div><div class="body">${fields(e, ['emails', g, i], 0)}</div></div>`;
  }).join('')).join('');
}
function draw() {
  const has = { free: !!(W.lead_magnet && W.lead_magnet.product), posts: W.content_plan.length > 0, emails: Object.keys(W.emails || {}).length > 0, sales: Object.keys(W.sales || {}).length > 0 };
  $('#tabs').innerHTML = TABS.filter(([k]) => has[k] !== false).map(([k, t]) => `<button data-tab="${k}" class="${k === tab ? 'on' : ''}">${t}</button>`).join('');
  const y = scrollY;
  $('#pane').innerHTML = { product: () => productPane('product'), free: () => productPane('free'), look: lookPane, business: businessPane, sales: salesPane, posts: postsPane, emails: emailsPane }[tab]();
  scrollTo(0, y);
  $('#ptabs').innerHTML = has.free ? `<button data-pv="product" class="${pview === 'product' ? 'on' : ''}">Product</button><button data-pv="free" class="${pview === 'free' ? 'on' : ''}">Free tool</button>` : '';
}

// ---------- events ----------
document.addEventListener('input', (e) => {
  const t = e.target;
  if (t.dataset.p) { setAt(JSON.parse(t.dataset.p), t.value); changed(); }
  else if (t.dataset.num === 'price') { const n = Math.round(+t.value); if (n >= 1) { W.sales.price_aud = n; changed(); } }
  else if (t.dataset.col) { W.product.colors = { ...(W.product.colors || {}), [t.dataset.col]: t.value }; changed(); }
});
document.addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return;
  const d = b.dataset, scr = (k) => (k === 'free' ? W.lead_magnet.product : W.product).screens;
  if (d.tab) { tab = d.tab; if (tab === 'free') pview = 'free'; if (tab === 'product') pview = 'product'; draw(); preview(); scrollTo(0, 0); return; }
  if (d.pv) { pview = d.pv; draw(); preview(); return; }
  if (d.tog) { open.has(d.tog) ? open.delete(d.tog) : open.add(d.tog); b.closest('.card').classList.toggle('open'); if (open.has(d.tog) && d.tog.includes(':') && !d.tog.startsWith('post') && !d.tog.startsWith('em')) jump(d.tog); return; }
  if (d.mv) { const a = scr(d.k), i = +d.mv, j = i + +d.d; if (j < 0 || j >= a.length) return; [a[i], a[j]] = [a[j], a[i]]; changed(); draw(); return; }
  if (d.hide) { const s = scr(d.k)[+d.hide]; s.hidden = !s.hidden; if (scr(d.k).every((x) => x.hidden)) { s.hidden = false; return toast('Keep at least one section showing'); } changed(); draw(); return; }
  if (d.rm) { if (!confirmDel(b)) return; scr(d.k).splice(+d.rm, 1); changed(); draw(); return; }
  if (d.newsec) { const a = scr(d.newsec); a.push({ _new: true, type: 'lesson', title: 'New section', summary: '', cards: [{ title: '', body: '' }] }); open.add(d.newsec + ':n' + (a.length - 1)); changed(); draw(); return; }
  if (d.del) { const p = JSON.parse(d.del), arr = at(p.slice(0, -1)); arr.splice(p[p.length - 1], 1); changed(); draw(); return; }
  if (d.addline) { at(JSON.parse(d.addline)).push(''); draw(); const ins = $$(`[data-p^='${CSS.escape(d.addline.slice(0, -1))}']`); ins.length && ins[ins.length - 1].focus(); return; }
  if (d.addcard) { const p = JSON.parse(d.addcard), key = p[p.length - 1]; const c = {}; (CARDS[key] || ['title', 'body']).forEach((k) => c[k] = ''); at(p).push(c); changed(); draw(); return; }
  if (d.look) { W.look = d.look; delete W.product.colors; changed(); draw(); return; }
  if (d.tpl) { W.template = d.tpl; changed(); draw(); return; }
  if (b.id === 'rcol') { W.product.colors = false; changed(); draw(); return; }
  if (b.id === 'rlogo') { W.product.logo = false; changed(); draw(); return; }
});
function confirmDel(b) { if (b.dataset.sure) return true; b.dataset.sure = 1; b.textContent = 'Sure?'; setTimeout(() => { if (b.isConnected) { delete b.dataset.sure; b.textContent = 'Delete'; } }, 3000); return false; }

// logo: resize in the browser, then make square home screen icons on the background colour
document.addEventListener('change', (e) => {
  if (e.target.id !== 'logo') return;
  const f = e.target.files[0]; if (!f) return;
  if (f.size > 8e6) return toast('That image is too big. Try one under 8 MB.');
  const img = new Image(); img.onload = () => {
    const fit = (max) => { const s = Math.min(1, max / Math.max(img.width, img.height)); const c = document.createElement('canvas'); c.width = Math.round(img.width * s); c.height = Math.round(img.height * s); c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); return c; };
    let logo = fit(600).toDataURL('image/png'); if (logo.length > 250000) logo = fit(400).toDataURL('image/png'); if (logo.length > 250000) logo = fit(500).toDataURL('image/webp', .9);
    const cur = X.looks.find((l) => l.id === W.look) || X.looks[0], bg = (W.product.colors || {}).background || cur.colors.background || '#ffffff';
    const sq = (n) => { const c = document.createElement('canvas'); c.width = c.height = n; const x = c.getContext('2d'); x.fillStyle = bg; x.fillRect(0, 0, n, n); const s = Math.min(n * .7 / img.width, n * .7 / img.height); const w = img.width * s, h = img.height * s; x.drawImage(img, (n - w) / 2, (n - h) / 2, w, h); return c.toDataURL('image/png'); };
    if (logo.length > 255000) return toast('That logo is too detailed to use. Try a simpler PNG.');
    W.product.logo = logo; W.product.icon_192 = sq(192); W.product.icon_512 = sq(512); changed(); draw();
  };
  img.onerror = () => toast('That file isn\'t an image we can read. Try a PNG or JPG.');
  img.src = URL.createObjectURL(f);
});

// ---------- preview ----------
const strip = (o) => JSON.parse(JSON.stringify(o));
function edits() { return strip(W); }
let pt = null, pseq = 0, wantJump = null;
function schedulePreview() { clearTimeout(pt); pt = setTimeout(preview, 700); }
async function preview() {
  const n = ++pseq;
  const r = await fetch(`/api/delivery?t=${T}&f=preview&part=${pview}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(edits()) }).catch(() => null);
  if (n !== pseq || !r) return;
  if (!r.ok) { const j = await r.json().catch(() => ({})); return toast(j.error || 'The preview didn\'t load. Your changes are still here.'); }
  const fr = $('#frame'); fr.srcdoc = await r.text();
  fr.onload = () => { if (wantJump) { try { fr.contentWindow.location.hash = wantJump; } catch (x) {} wantJump = null; } };
}
function jump(id) {
  const [k, src] = id.split(':'), a = (k === 'free' ? W.lead_magnet.product : W.product).screens;
  const i = a.findIndex((s, j) => String(s._src ?? s.sid ?? 'n' + j) === src); if (i < 0 || a[i].hidden) return;
  wantJump = a[i].sid || (a[i]._src !== undefined ? 's' + (a[i]._src + 1) : null);
  if (pview !== k) { pview = k; draw(); }
  preview();
}
$('#fab').onclick = () => { $('#prev').classList.add('show'); preview(); };
$('#closep').onclick = () => $('#prev').classList.remove('show');

// ---------- save / undo ----------
$('#save').onclick = async () => {
  const b = $('#save'); b.disabled = true; b.textContent = 'Saving';
  const r = await fetch(`/api/delivery?t=${T}&f=save`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(edits()) }).then((x) => x.json()).catch(() => ({}));
  b.textContent = 'Save';
  if (r.ok) { dirty = false; versions = r.versions || versions + 1; setUndo(); W = work(r.build); $('#st').textContent = 'Saved'; draw(); preview(); toast('Saved. Your product, quick start link, download and PDFs are all updated.', 3600); }
  else { b.disabled = false; toast(r.error || 'That didn\'t save. Check your connection and try again.', 4200); }
};
$('#undo').onclick = async () => {
  if (dirty && !confirm('Undo goes back to how it was before your last save, and drops the changes you haven\'t saved. Go ahead?')) return;
  const r = await fetch(`/api/delivery?t=${T}&f=undo`, { method: 'POST' }).then((x) => x.json()).catch(() => ({}));
  if (r.ok) { dirty = false; versions = r.versions; setUndo(); W = work(r.build); $('#save').disabled = true; $('#st').textContent = 'Back to your last version'; draw(); preview(); toast('Done. It\'s back to how it was before your last save.'); }
  else toast(r.error === 'nothing' ? 'Nothing to undo yet' : 'That didn\'t work. Try again.');
};

const HK = 'lwedhelp';
const help = (on) => $('#hlp').classList.toggle('on', on);
$('#help').onclick = () => help(true);
$('#hlpX').onclick = () => { help(false); try { localStorage.setItem(HK, '1'); } catch (e) {} };
$('#hlp').onclick = (e) => { if (e.target.id === 'hlp') $('#hlpX').click(); };
let seen = false; try { seen = !!localStorage.getItem(HK); } catch (e) {}
if (!seen) help(true);
draw(); preview();
</script></body></html>"""
