"""Print (A4) and phone PDF editions of an interactive product, as HTML for api/render.js.

Every screen becomes a fill-in page: lessons as readable cards, calculators as worksheets with a
worked example, trackers and spending logs as grids, planners as ruled fields, checklists with
boxes, quizzes with a scoring key, and reference lists with their sources.
"""
import ast
import html
import operator
import re

from engine.interactive import normalise, palette, look_for, font_css

E = lambda s: html.escape(str(s if s is not None else ""), quote=True)


def md(t):
    out = []
    for b in str(t or "").strip().split("\n\n"):
        b = b.strip()
        if not b:
            continue
        inl = lambda x: re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'\1 (\2)', re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", E(x)))
        lines = b.split("\n")
        if all(re.match(r"^\s*[-*] ", l) for l in lines):
            out.append("<ul>" + "".join(f"<li>{inl(re.sub(r'^\s*[-*] ', '', l))}</li>" for l in lines) + "</ul>")
        elif all(re.match(r"^\s*\d+\. ", l) for l in lines):
            out.append("<ol>" + "".join(f"<li>{inl(re.sub(r'^\s*\d+\. ', '', l))}</li>" for l in lines) + "</ol>")
        elif b.startswith("### "):
            out.append(f"<h4>{inl(b[4:])}</h4>")
        else:
            out.append(f"<p>{inl(b).replace(chr(10), '<br>')}</p>")
    return "".join(out)


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: lambda a, b: a / b if b else 0}
FN = {"min": min, "max": max, "round": round, "abs": abs, "ceil": lambda x: -(-x // 1), "floor": lambda x: x // 1}


def ev(expr, vals):
    def go(n):
        if isinstance(n, ast.Expression):
            return go(n.body)
        if isinstance(n, ast.Constant):
            return float(n.value)
        if isinstance(n, ast.Name):
            return float(vals.get(n.id, 0) or 0)
        if isinstance(n, ast.BinOp):
            return OPS[type(n.op)](go(n.left), go(n.right))
        if isinstance(n, ast.UnaryOp):
            return -go(n.operand)
        if isinstance(n, ast.Call):
            return FN[n.func.id](*[go(a) for a in n.args])
        raise ValueError("bad formula")
    try:
        return go(ast.parse(expr, mode="eval"))
    except Exception:
        return None


def fmt(n, f):
    if n is None:
        return "–"
    if f == "currency":
        return "$" + f"{round(n):,}"
    if f == "percent":
        return f"{round(n, 1)}%"
    if f in ("weeks", "date_weeks"):
        return f"{-(-n // 1):.0f} weeks"
    return f"{round(n, 2):,}"


def words_formula(expr, labels):
    s = re.sub(r"[A-Za-z_]\w*", lambda m: m.group(0) if m.group(0) in FN else labels.get(m.group(0), m.group(0)).lower(), expr)
    return s.replace("*", "×").replace("/", "÷")


def screen_html(s, edition):
    t = s["type"]
    intro = s.get("print_intro") or ("" if t in ("calculator", "spending") else s.get("intro"))
    h = f'<div class="scr"><span class="kick">{E(s.get("summary"))}</span><h2>{E(s["title"])}</h2>{md(intro)}'
    if t == "lesson":
        for i, c in enumerate(s.get("cards") or []):
            h += f'<div class="card {"dark" if c.get("tone") == "dark" else ""}">{f"<b class=big>{E(c.get("big"))}</b>" if c.get("big") else ""}<h3>{E(c.get("title"))}</h3>{md(c.get("body"))}'
            if c.get("points"):
                h += "<ul>" + "".join(f"<li>{E(p)}</li>" for p in c["points"]) + "</ul>"
            h += "</div>"
        h += md(s.get("body"))
        for i, st in enumerate(s.get("steps") or []):
            h += f'<div class="step"><b>{i + 1}</b><div><h3>{E(st.get("title"))}</h3>{md(st.get("body"))}</div></div>'
    elif t == "calculator":
        ins = s.get("inputs") or []
        labels = {i["id"]: i["label"] for i in ins}
        vals = {i["id"]: i.get("default", 0) for i in ins}
        h += '<table class="ws"><thead><tr><th></th><th>Example</th><th>Yours</th></tr></thead><tbody>'
        for i in ins:
            unit = f' ({E(i.get("unit"))})' if i.get("unit") else ""
            h += f'<tr><td><b>{E(i["label"])}</b>{unit}{f"<small>{E(i.get("hint"))}</small>" if i.get("hint") else ""}</td><td>{E(f"{i.get('default'):,}" if isinstance(i.get("default"), (int, float)) else i.get("default", ""))}</td><td class="blank"></td></tr>'
        h += "</tbody></table><h3>Work it out</h3><table class='ws'><tbody>"
        for o in s.get("outputs") or []:
            how = o.get("explain") or (words_formula(o["formula"], labels) if len(o["formula"]) < 50 else "")
            h += f'<tr><td><b>{E(o["label"])}</b>{f"<small>{E(how)}</small>" if how else ""}</td><td>{fmt(ev(o["formula"], vals), o.get("format"))}</td><td class="blank"></td></tr>'
        h += "</tbody></table><p class='note'>The example column uses the starting numbers. Fill in yours, or use the interactive version to have it worked out for you.</p>"
    elif t == "spending":
        cats, weeks = s.get("categories") or [], int(s.get("weeks") or 4)
        h += md(s.get("print_intro") or "Each week, add up what you spent in each category. After four weeks, fill in the average and what you could cut each one to.")
        h += '<table class="grid"><thead><tr><th>Category</th>' + "".join(f"<th>Wk {w + 1}</th>" for w in range(weeks)) + "<th>Average</th><th>Cut to</th></tr></thead><tbody>"
        h += "".join(f"<tr><td>{E(c)}</td>" + "<td></td>" * (weeks + 2) + "</tr>" for c in cats)
        h += '</tbody></table><p class="note">Add up each column of "Average" minus "Cut to". That\'s what you could save each week.</p>'
    elif t == "tracker":
        n = int(s.get("periods") or 7)
        chunk = 7 if edition == "phone" else 14
        for start in range(0, n, chunk):
            cols = range(start, min(n, start + chunk))
            h += '<table class="grid"><thead><tr><th></th>' + "".join(f"<th>{E(s.get('period_label') or 'Day')} {c + 1}</th>" for c in cols) + "</tr></thead><tbody>"
            h += "".join(f"<tr><td>{E(r)}</td>" + "<td class='box'></td>" * len(cols) + "</tr>" for r in s.get("rows") or [])
            h += "</tbody></table>"
    elif t == "planner":
        copies = 3 if s.get("repeatable") else 1
        if copies > 1:
            h += f"<p class='note'>Reusable: print this section again whenever you need more {E((s.get('entry_label') or 'entry').lower())} pages.</p>"
        for k in range(copies):
            h += "<div class='keep'>"
            if copies > 1:
                h += f"<h3>{E(s.get('entry_label') or 'Entry')} {k + 1}</h3>"
            for f in s.get("fields") or []:
                lines = 3 if f.get("type") == "textarea" else 1
                opts = f' <small>({" / ".join(E(o) for o in f.get("options") or [])})</small>' if f.get("options") else ""
                h += f'<div class="field"><b>{E(f["label"])}</b>{opts}{f"<small>{E(f.get("hint"))}</small>" if f.get("hint") else ""}' + "<i></i>" * lines + "</div>"
            h += "</div>"
    elif t == "checklist":
        for g in s.get("groups") or []:
            h += f"<h3>{E(g.get('title'))}</h3><ul class='chk'>" + "".join(f"<li>{E(i)}</li>" for i in g.get("items") or []) + "</ul>"
    elif t == "quiz":
        for qi, q in enumerate(s.get("questions") or []):
            h += f"<div class='q'><b>{qi + 1}. {E(q['q'])}</b><ul class='chk'>" + "".join(f"<li>{E(o['label'])}</li>" for o in q.get("options") or []) + "</ul></div>"
        first = E((list((s.get("results") or {}).values()) or [{}])[0].get("title", ""))
        has_out = any(o.get("rule_out") for q in s.get("questions") or [] for o in q.get("options") or [])
        h += "<div class='keep'><h3>Scoring</h3><p class='note'>Give each answer the points shown." + (" If an answer says <b>not yet</b> for a result, cross that result out, whatever its points." if has_out else "") + f" Your result is the one left with the most points. If two are level, take the one listed first ({first}).</p><table class='ws'><tbody>"
        for qi, q in enumerate(s.get("questions") or []):
            for o in q.get("options") or []:
                sc = ", ".join(f"{E(s['results'].get(k, {}).get('title', k))} +{v}" for k, v in (o.get("scores") or {}).items())
                no = ", ".join(E(s['results'].get(k, {}).get('title', k)) for k in (o.get("rule_out") or []))
                h += f"<tr><td>Q{qi + 1}: {E(o['label'])}</td><td>{sc}{'<br><b>Not yet:</b> ' + no if no else ''}</td></tr>"
        h += "</tbody></table></div>"
        for k, r in (s.get("results") or {}).items():
            h += f"<div class='card'><h3>{E(r.get('title'))}</h3>{md(r.get('body'))}{md('**Next:** ' + r['next']) if r.get('next') else ''}</div>"
    elif t == "reference":
        if s.get("verified"):
            h += f"<p class='note'>Checked {E(s['verified'])}. Rules change, so check the source before you rely on it.</p>"
        for it in s.get("items") or []:
            src = it.get("source") or {}
            h += f"<div class='ref'><b>{E(it.get('term'))}</b>{md(it.get('detail'))}{'<small>Source: ' + E(src.get('label')) + ' (' + E(src.get('url')) + ')</small>' if src.get('url') else ''}</div>"
    for c in s.get("callouts") or []:
        h += f"<div class='callout'><b>{E(c.get('title'))}</b>{md(c.get('body'))}</div>"
    return h + "</div>"


def pdf_html(doc, edition="print"):
    """edition: 'print' (A4) or 'phone' (narrow pages that read well on a phone)."""
    p = normalise(doc)
    c = palette(doc)
    look = look_for(doc)
    phone = edition == "phone"
    size = "100mm 180mm" if phone else "A4"
    pad = "9mm 8mm" if phone else "18mm 18mm"
    base = 11.5 if phone else 11
    css = f"""{font_css(look if look.get('heading') else None)}
@page{{size:{size};margin:{pad}}}@page cover{{margin:0}}
*{{box-sizing:border-box}}body{{margin:0;font-family:var(--fb);font-size:{base}pt;line-height:1.5;color:{c['text']};background:{c['background']};-webkit-print-color-adjust:exact;print-color-adjust:exact}}
h1,h2,h3,h4{{font-family:var(--fh);color:{c['heading']};line-height:1.15;margin:0 0 6pt}}h2{{font-size:{20 if phone else 24}pt}}h3{{font-size:{13 if phone else 14}pt;margin-top:10pt}}
p{{margin:0 0 7pt}}ul,ol{{margin:0 0 8pt;padding-left:16pt}}small{{display:block;font-size:8.5pt;opacity:.75;font-weight:400}}
.cover{{page:cover;background:{c['primary']};color:{c['on_primary']};padding:{pad};min-height:{'180mm' if phone else '297mm'};display:flex;flex-direction:column;justify-content:center;break-after:page}}
.cover h1{{color:{c['on_primary']};font-size:{30 if phone else 44}pt}}.cover .by{{opacity:.85;margin-top:6pt}}
.toc{{break-after:page}}.toc li{{margin-bottom:4pt}}
.scr{{break-before:page}}.keep{{break-inside:avoid}}h2,h3,.kick{{break-after:avoid}}
.kick{{display:block;font-size:8pt;letter-spacing:.14em;text-transform:uppercase;font-weight:700;color:{c['accent']};margin-bottom:4pt}}
.card{{background:#fff;border-radius:10pt;padding:10pt 12pt;margin:0 0 8pt;break-inside:avoid;border:1px solid rgba(0,0,0,.06)}}.card.dark{{background:{c['primary']};color:{c['on_primary']}}}.card.dark h3{{color:{c['on_primary']}}}
.big{{display:block;font-family:var(--fh);font-size:26pt;color:{c['primary']};line-height:1}}
.step{{display:flex;gap:10pt;margin:0 0 8pt;break-inside:avoid}}.step>b{{flex:none;width:20pt;height:20pt;border-radius:50%;background:{c['primary']};color:{c['on_primary']};display:flex;align-items:center;justify-content:center;font-size:9pt}}
table{{width:100%;border-collapse:collapse;margin:0 0 10pt;font-size:{9 if phone else 9.5}pt;break-inside:auto}}th,td{{border:1px solid rgba(0,0,0,.18);padding:5pt;text-align:left;vertical-align:top}}th{{background:{c['secondary']}55;font-weight:700}}
.ws td:nth-child(2){{width:22%}}.ws td.blank{{width:28%;background:#fff}}.grid td{{height:{16 if phone else 18}pt;background:#fff}}.grid td:first-child{{background:transparent;width:{'34%' if phone else '24%'}}}
.field{{margin:0 0 9pt;break-inside:avoid}}.field i{{display:block;border-bottom:1px solid rgba(0,0,0,.35);height:16pt}}
.chk{{list-style:none;padding:0}}.chk li{{padding-left:18pt;position:relative;margin-bottom:5pt}}.chk li::before{{content:"";position:absolute;left:0;top:2pt;width:10pt;height:10pt;border:1.3px solid {c['primary']};border-radius:2.5pt;background:#fff}}
.q{{margin:0 0 8pt;break-inside:avoid}}.ref{{margin:0 0 8pt;padding-bottom:6pt;border-bottom:1px solid rgba(0,0,0,.1);break-inside:avoid}}
.callout{{background:{c['secondary']}40;border-left:3pt solid {c['accent']};padding:8pt 10pt;margin:8pt 0;break-inside:avoid;border-radius:4pt}}
.note{{font-size:9pt;opacity:.8}}.foot{{font-size:8.5pt;opacity:.75}}"""
    logo = (f"<img src='{p['logo']}' alt='' style='max-height:{18 if phone else 26}mm;max-width:60%;object-fit:contain;"
            "align-self:flex-start;margin-bottom:10mm'>") if p.get("logo") else ""
    body = (f"<div class='cover'>{logo}<span class='kick' style='color:inherit;opacity:.8'>{E(p.get('brand'))}</span><h1>{E(p['title'])}</h1>"
            f"<p class='by'>{E(p.get('subtitle'))}</p></div>")
    body += "<div class='toc'><h2>Inside</h2><ol>" + "".join(f"<li>{E(s['title'])}</li>" for s in p["screens"]) + "</ol>" + md(p.get("welcome")) + "</div>"
    body += "".join(screen_html(s, edition) for s in p["screens"])
    if p.get("footer"):
        body += f"<div class='foot'>{E(p['footer'])}</div>"
    return (f"<!doctype html><html lang='en-AU'><head><meta charset='utf-8'><title>{E(p['title'])}</title><style>{css}</style></head>"
            f"<body class='edition-{'phone' if phone else 'print'}'>{body}</body></html>")
