"""The editor for a bespoke product (/b/<token>/edit when the build has its own file).

It lists every piece of wording, every value, every photo and every colour that lib/custom.py found in the file.
Changes are previewed and saved as like-for-like swaps, so nothing she does here can break the product.
"""
import html
import json


def render(token, b, part, fields, versions, has_free):
    name = (b.get("lead_magnet") or {}).get("title") if part == "free" else (b.get("product") or {}).get("title")
    data = json.dumps({"token": token, "part": part, "fields": fields, "versions": versions, "free": has_free},
                      ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.replace("{{NAME}}", html.escape(name or b.get("name") or "Your product")).replace("{{DATA}}", data)


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Edit {{NAME}}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Gilda+Display&family=DM+Sans:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root{--bg:#faf7f2;--card:#fff;--ink:#1d1b18;--soft:#6b665f;--line:#e8e2d8;--p:#2440c8;--ok:#1f7a4d;--bad:#b3261e}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 'DM Sans',system-ui,sans-serif;padding-bottom:96px}
h1,h2{font-family:'Gilda Display',Georgia,serif;font-weight:400;margin:0;line-height:1.15}
header{padding:22px 18px 6px;max-width:720px;margin:0 auto}
header a{color:var(--p);font-weight:700;text-decoration:none;font-size:15px}
h1{font-size:30px;margin-top:10px}header p{color:var(--soft);margin:8px 0 0}
main{max-width:720px;margin:0 auto;padding:0 18px}
.tabs{display:flex;gap:8px;margin:16px 0 0}.tabs a{flex:1;text-align:center;padding:11px;border-radius:999px;background:var(--card);border:1.5px solid var(--line);color:var(--ink);font-size:15px}
.tabs a.on{background:var(--ink);border-color:var(--ink);color:#fff}
#find{width:100%;margin:16px 0 4px;padding:14px 16px;border-radius:14px;border:1.5px solid var(--line);font:inherit;background:var(--card)}
details{background:var(--card);border:1.5px solid var(--line);border-radius:18px;margin-top:12px;overflow:hidden}
summary{list-style:none;cursor:pointer;padding:16px 18px;display:flex;justify-content:space-between;align-items:center;font-weight:700}
summary::-webkit-details-marker{display:none}summary small{color:var(--soft);font-weight:500}
summary:after{content:"+";font-size:22px;color:var(--soft);margin-left:12px}details[open]>summary:after{content:"–"}
.f{padding:12px 18px;border-top:1px solid var(--line)}.f.ch{background:#f3f6ff}
.f label{display:block;font-size:13px;color:var(--soft);margin-bottom:6px}
.f input[type=text],.f input[type=number],.f textarea{width:100%;font:inherit;color:inherit;padding:11px 12px;border-radius:10px;border:1.5px solid var(--line);background:#fff}
.f textarea{min-height:84px;resize:vertical}.f input:focus,.f textarea:focus,#find:focus{outline:2px solid var(--p);outline-offset:1px;border-color:transparent}
.col{display:flex;gap:10px;align-items:center}.col input[type=color]{width:48px;height:44px;border:1.5px solid var(--line);border-radius:10px;padding:2px;background:#fff}
.ph{display:flex;gap:14px;align-items:center}.ph img{width:84px;height:84px;object-fit:cover;border-radius:12px;background:var(--line)}
.ph .pick{display:inline-block;padding:10px 16px;border-radius:999px;border:1.5px solid var(--ink);font-weight:700;font-size:15px;cursor:pointer}.ph input{position:absolute;opacity:0;width:1px;height:1px}
.bar{position:fixed;left:0;right:0;bottom:0;background:rgba(250,247,242,.96);backdrop-filter:blur(8px);border-top:1px solid var(--line);padding:12px 14px calc(12px + env(safe-area-inset-bottom))}
.bar div{max-width:720px;margin:0 auto;display:flex;gap:8px;align-items:center}
button.b{font:inherit;font-weight:700;border-radius:999px;padding:13px 18px;border:1.5px solid var(--ink);background:transparent;color:var(--ink);cursor:pointer}
button.b.go{background:var(--p);border-color:var(--p);color:#fff;flex:1}button.b:disabled{opacity:.4}
#msg{max-width:720px;margin:0 auto 8px;font-size:14px;font-weight:700;display:none}#msg.ok{display:block;color:var(--ok)}#msg.bad{display:block;color:var(--bad)}
#pv{position:fixed;inset:0;background:var(--bg);display:none;flex-direction:column;z-index:5}#pv.on{display:flex}
#pv iframe{flex:1;border:0;width:100%;max-width:430px;margin:0 auto;background:#fff}
#pv .t{display:flex;justify-content:space-between;align-items:center;padding:10px 14px;border-bottom:1px solid var(--line);font-size:14px;color:var(--soft)}
.none{color:var(--soft);padding:26px 4px;display:none}
</style></head><body>
<header><a id="back" href="#">← Back to your build</a><h1>Edit {{NAME}}</h1>
<p>Change any wording, number, photo or colour. Preview it, then Save. Your starter link updates straight away. For bigger changes, download your file from your build page.</p>
<p><a id="rest" href="#">Edit your sales copy, posts and emails →</a></p>
<nav class="tabs" id="tabs" hidden><a id="tp">Your product</a><a id="tf">Your free tool</a></nav></header>
<main><input id="find" type="search" placeholder="Search for a word, a price, a name…" aria-label="Search fields">
<div id="groups"></div><p class="none" id="none">Nothing matches that. Try one word from the line you want to change.</p></main>
<div class="bar"><p id="msg" role="status"></p><div><button class="b" id="undo">Undo</button><button class="b" id="prev">Preview</button><button class="b go" id="save" disabled>Save</button></div></div>
<div id="pv"><div class="t"><span>Preview only. Customers see it once you save.</span><button class="b" id="closep">Back</button></div><iframe title="Preview" sandbox="allow-scripts allow-same-origin"></iframe></div>
<script type="application/json" id="d">{{DATA}}</script>
<script>
const D = JSON.parse(document.getElementById('d').textContent), T = D.token, PART = D.part;
const api = (f, extra) => `/api/delivery?t=${T}&f=${f}&part=${PART}${extra || ''}`;
const $ = (s) => document.querySelector(s), edits = {};
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
$('#back').href = '/b/' + T; $('#rest').href = `/api/delivery?t=${T}&f=edit&part=build`;
if (D.free) { $('#tabs').hidden = false; $('#tp').href = `/api/delivery?t=${T}&f=edit`; $('#tf').href = `/api/delivery?t=${T}&f=edit&part=free`; $(PART === 'free' ? '#tf' : '#tp').className = 'on'; }
const order = [], groups = {};
D.fields.forEach((f) => { if (!groups[f.group]) { groups[f.group] = []; order.push(f.group); } groups[f.group].push(f); });
const last = ['Photos', 'Colours'];
order.sort((a, b) => (last.indexOf(a) - last.indexOf(b)) || 0);
function field(f, i) {
  const id = 'f' + i, lab = f.label ? `<label for="${id}">${esc(f.label)}</label>` : '';
  if (f.kind === 'photo') return `<div class="f" data-id="${esc(f.id)}" data-s="${esc((f.label + ' photo').toLowerCase())}"><label>${esc(f.label || 'Photo')}</label><div class="ph"><img loading="lazy" alt="" src="${api('photo', '&id=' + encodeURIComponent(f.id))}"><label class="pick">Change photo<input type="file" accept="image/*"></label></div></div>`;
  if (f.kind === 'colour') return `<div class="f" data-id="${esc(f.id)}" data-s="${esc((f.label + ' ' + f.value + ' colour').toLowerCase())}">${lab}<div class="col"><input type="color" value="${esc(f.value.length === 7 ? f.value : '#000000')}" aria-label="${esc(f.label)} picker"><input id="${id}" type="text" value="${esc(f.value)}" maxlength="9"></div></div>`;
  const s = esc((f.label + ' ' + f.value).toLowerCase());
  if (f.kind === 'number') return `<div class="f" data-id="${esc(f.id)}" data-s="${s}">${lab}<input id="${id}" type="number" step="any" inputmode="decimal" value="${esc(f.value)}"></div>`;
  if (f.kind === 'long') return `<div class="f" data-id="${esc(f.id)}" data-s="${s}">${lab}<textarea id="${id}" ${f.label ? '' : 'aria-label="Wording"'}>${esc(f.value)}</textarea></div>`;
  return `<div class="f" data-id="${esc(f.id)}" data-s="${s}">${lab}<input id="${id}" type="text" value="${esc(f.value)}" ${f.label ? '' : 'aria-label="Wording"'}></div>`;
}
let n = 0;
$('#groups').innerHTML = order.map((g, gi) => `<details ${gi === 0 ? 'open' : ''}><summary><span>${esc(g)}</span><small>${groups[g].length}</small></summary>${groups[g].map((f) => field(f, n++)).join('')}</details>`).join('');
const orig = Object.fromEntries(D.fields.map((f) => [f.id, f.value]));
function say(t, cls) { const m = $('#msg'); m.textContent = t; m.className = cls || ''; }
function touch(row, v) {
  const id = row.dataset.id;
  if (String(v) === String(orig[id]) && !row.dataset.photo) { delete edits[id]; row.classList.remove('ch'); } else { edits[id] = v; row.classList.add('ch'); }
  const c = Object.keys(edits).length; $('#save').disabled = !c; $('#save').textContent = c ? `Save ${c} change${c > 1 ? 's' : ''}` : 'Save'; say('');
}
$('#groups').addEventListener('input', (e) => {
  const row = e.target.closest('.f'); if (!row || e.target.type === 'file') return;
  if (e.target.type === 'color') { row.querySelector('input[type=text]').value = e.target.value; return touch(row, e.target.value); }
  if (row.querySelector('input[type=color]') && /^#[0-9a-f]{6}$/i.test(e.target.value)) row.querySelector('input[type=color]').value = e.target.value;
  touch(row, e.target.value);
});
$('#groups').addEventListener('change', (e) => {
  if (e.target.type !== 'file' || !e.target.files[0]) return;
  const row = e.target.closest('.f'), img = new Image(), url = URL.createObjectURL(e.target.files[0]);
  img.onload = () => {
    const k = Math.min(1, 900 / img.width), c = document.createElement('canvas'); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
    c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); URL.revokeObjectURL(url);
    const uri = c.toDataURL('image/jpeg', 0.78); row.querySelector('img').src = uri; row.dataset.photo = '1'; touch(row, uri);
  };
  img.onerror = () => say("That photo couldn't be read. Try a JPG or PNG.", 'bad'); img.src = url;
});
$('#find').addEventListener('input', (e) => {
  const q = e.target.value.trim().toLowerCase(); let any = false;
  document.querySelectorAll('details').forEach((d) => { let hit = 0; d.querySelectorAll('.f').forEach((r) => { const on = !q || r.dataset.s.includes(q); r.style.display = on ? '' : 'none'; if (on) hit++; }); d.style.display = hit ? '' : 'none'; if (q && hit) d.open = true; any = any || hit; });
  $('#none').style.display = any ? 'none' : 'block';
});
async function post(f) { return fetch(api(f), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ edits }) }); }
$('#prev').onclick = async () => {
  say('Making your preview…'); const r = await post('cpreview');
  if (!r.ok) { const j = await r.json().catch(() => ({})); return say(j.error || "The preview didn't load. Try again.", 'bad'); }
  $('#pv iframe').srcdoc = await r.text(); $('#pv').classList.add('on'); say('');
};
$('#closep').onclick = () => $('#pv').classList.remove('on');
$('#save').onclick = async () => {
  $('#save').disabled = true; say('Saving…'); const j = await (await post('csave')).json().catch(() => ({}));
  if (!j.ok) { $('#save').disabled = false; return say(j.error || "That didn't save. Try again in a minute.", 'bad'); }
  sessionStorage.setItem('lw-saved', '1'); location.reload();
};
$('#undo').disabled = !D.versions;
$('#undo').onclick = async () => {
  if (Object.keys(edits).length) { location.reload(); return; }
  $('#undo').disabled = true; say('Going back to your last saved version…');
  const j = await (await fetch(api('cundo'), { method: 'POST', body: '{}' })).json().catch(() => ({}));
  if (!j.ok) return say("There's nothing to undo.", 'bad');
  sessionStorage.setItem('lw-saved', 'undo'); location.reload();
};
const was = sessionStorage.getItem('lw-saved'); sessionStorage.removeItem('lw-saved');
if (was) say(was === 'undo' ? 'Back to how it was before your last save.' : 'Saved. Your starter link is updated.', 'ok');
window.addEventListener('beforeunload', (e) => { if (Object.keys(edits).length && !$('#save').disabled) e.preventDefault(); });
</script></body></html>
"""
