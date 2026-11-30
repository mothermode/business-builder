"""Design engine: structured page content (JSON) in, print-ready HTML out (Chromium turns it into the PDF).

The language model decides WHAT each page says and which elements it needs.
This engine decides HOW those elements look. Production metadata
(purpose, notes) is never rendered.
"""
import html
import json
import re
import sys
from pathlib import Path


HERE = Path(__file__).parent
STYLES = HERE / "styles"


def esc(s):
    return html.escape(s or "", quote=True)


def inline(s):
    """Tiny inline markup: **bold**, *italic*, [text](url)."""
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", s)
    s = re.sub(r"\[(.+?)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', s)
    return s


def paras(body):
    out = []
    for block in (body or "").strip().split("\n\n"):
        block = block.strip()
        if not block:
            continue
        if block.startswith("### "):
            out.append(f"<h3>{inline(block[4:])}</h3>")
        elif all(l.strip().startswith("- ") for l in block.splitlines()):
            items = "".join(f"<li>{inline(l.strip()[2:])}</li>" for l in block.splitlines())
            out.append(f"<ul class='bullets'>{items}</ul>")
        else:
            out.append(f"<p>{inline(block)}</p>")
    return "".join(out)


# ---------- illustrations: fine-line field guide motifs ----------
MOTIFS = {
    "sprig": """<svg viewBox="0 0 120 160" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
<path d="M60 155 C60 120 58 80 62 10"/>
<path d="M61 40 C45 32 32 34 24 44 C36 50 50 48 61 40Z"/>
<path d="M62 30 C76 20 90 20 98 28 C88 38 74 38 62 30Z"/>
<path d="M60 75 C42 68 28 72 20 84 C34 90 48 86 60 75Z"/>
<path d="M61 62 C78 52 94 54 102 64 C90 74 74 72 61 62Z"/>
<path d="M60 110 C44 104 30 108 24 120 C38 124 50 120 60 110Z"/>
<path d="M60 98 C76 90 90 92 98 102 C86 110 72 108 60 98Z"/>
<path d="M30 44 L52 43 M92 28 L70 30 M26 84 L50 79 M96 64 L72 63 M30 119 L52 113 M92 102 L70 100" stroke-width="0.8"/>
</svg>""",
    "bowl": """<svg viewBox="0 0 160 90" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
<ellipse cx="80" cy="30" rx="62" ry="12"/>
<ellipse cx="80" cy="30" rx="46" ry="7"/>
<path d="M18 30 C24 62 40 76 80 76 C120 76 136 62 142 30"/>
<path d="M30 70 C50 84 110 84 130 70"/>
<path d="M58 26 C66 22 76 21 86 23" stroke-width="0.8"/>
</svg>""",
    "lead": """<svg viewBox="0 0 170 120" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
<path d="M22 30 C10 46 14 70 34 74 C50 77 58 62 50 48 C44 38 32 34 22 30Z"/>
<path d="M44 66 C70 96 110 104 136 86 C152 75 156 58 148 46"/>
<rect x="140" y="30" width="16" height="18" rx="3"/>
<path d="M148 30 L148 22 M143 22 L153 22"/>
<circle cx="148" cy="14" r="7"/>
<path d="M38 70 L46 64" stroke-width="2.4"/>
</svg>""",
    "bed": """<svg viewBox="0 0 180 100" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
<path d="M14 62 C14 40 30 30 90 30 C150 30 166 40 166 62 C166 80 150 86 90 86 C30 86 14 80 14 62Z"/>
<path d="M34 62 C34 50 50 46 90 46 C130 46 146 50 146 62 C146 72 130 74 90 74 C50 74 34 72 34 62Z"/>
<path d="M60 58 C70 54 80 56 86 60" stroke-width="0.8"/>
<path d="M100 54 C112 52 122 55 128 60" stroke-width="0.8"/>
<path d="M24 90 L156 90" stroke-width="0.8"/>
</svg>""",
}


def illustration(el, color="#819486"):
    motif = MOTIFS.get(el.get("motif", "sprig"), MOTIFS["sprig"]).replace("currentColor", color)
    size = el.get("size", "md")
    align = el.get("align", "right")
    cap = f"<figcaption>{inline(el['caption'])}</figcaption>" if el.get("caption") else ""
    return f"<figure class='illo illo-{size} illo-{align}'>{motif}{cap}</figure>"


# ---------- elements ----------
def el_text(el):
    head = f"<h3>{inline(el['title'])}</h3>" if el.get("title") else ""
    return f"<div class='text'>{head}{paras(el.get('body'))}</div>"


def el_callout(el):
    tone = el.get("tone", "calm")
    title = f"<div class='co-title'>{inline(el['title'])}</div>" if el.get("title") else ""
    return f"<div class='callout callout-{tone}'>{title}{paras(el.get('body'))}</div>"


def el_checklist(el):
    title = f"<div class='list-title'>{inline(el['title'])}</div>" if el.get("title") else ""
    cols = el.get("columns", 1)
    items = "".join(
        f"<li><span class='box'></span><span class='ci'>{inline(i)}</span></li>" for i in el["items"]
    )
    return f"<div class='checklist cols-{cols}'>{title}<ul>{items}</ul></div>"


def el_write_in(el):
    n = el.get("lines", 3)
    label = f"<div class='wi-label'>{inline(el['label'])}</div>" if el.get("label") else ""
    hint = f"<div class='wi-hint'>{inline(el['hint'])}</div>" if el.get("hint") else ""
    lines = "<div class='line'></div>" * n
    return f"<div class='write-in'>{label}{hint}{lines}</div>"


def el_fields(el):
    rows = "".join(
        f"<div class='field'><span class='f-label'>{inline(f)}</span><span class='f-line'></span></div>"
        for f in el["items"]
    )
    return f"<div class='fields cols-{el.get('columns', 1)}'>{rows}</div>"


def cell(c):
    lines = [l for l in (c or "").split("\n")]
    if len(lines) > 1 and all(l.strip().startswith("- ") for l in lines if l.strip()):
        return "<ul class='cell-list'>" + "".join(f"<li>{inline(l.strip()[2:])}</li>" for l in lines if l.strip()) + "</ul>"
    return "<br>".join(inline(l) for l in lines)


def el_table(el):
    cols = el["columns"]
    widths = el.get("widths")
    colgroup = ""
    if widths:
        colgroup = "<colgroup>" + "".join(f"<col style='width:{w}'>" for w in widths) + "</colgroup>"
    head = "<tr>" + "".join(f"<th>{inline(c)}</th>" for c in cols) + "</tr>" if any(cols) else ""
    body = ""
    rh = el.get("row_height")
    row_style = f" style='height:{rh}'" if rh else ""
    for r in el.get("rows", []):
        cells = ""
        for i, c in enumerate(r):
            if i == 0 and el.get("row_labels"):
                cells += f"<th scope='row'>{cell(c)}</th>"
            else:
                cells += f"<td>{cell(c)}</td>"
        body += f"<tr{row_style}>{cells}</tr>"
    h = el.get("blank_height", "13mm")
    for _ in range(el.get("blank_rows", 0)):
        body += "<tr class='blank'>" + "".join(f"<td style='height:{h}'></td>" for _ in cols) + "</tr>"
    cap = f"<div class='t-caption'>{inline(el['caption'])}</div>" if el.get("caption") else ""
    cls = "table blank-table" if el.get("blank_rows") and not el.get("rows") else "table"
    return f"<div class='{cls}'><table>{colgroup}<thead>{head}</thead><tbody>{body}</tbody></table>{cap}</div>"


def el_scenario(el):
    parts = [
        ("The situation", el.get("situation")),
        ("What might be going on", el.get("meaning")),
        ("What could help", el.get("response")),
    ]
    inner = "".join(
        f"<div class='sc-part'><div class='sc-label'>{lab}</div>{paras(txt)}</div>" for lab, txt in parts if txt
    )
    title = inline(el.get("title", "Scenario"))
    return f"<div class='scenario'><div class='sc-head'><span class='sc-tag'>Scenario</span>{title}</div>{inner}</div>"


def el_decision_path(el):
    steps = ""
    for i, s in enumerate(el["steps"]):
        arrow = "<div class='dp-arrow'></div>" if i < len(el["steps"]) - 1 else ""
        steps += (
            f"<div class='dp-step'><div class='dp-if'><span class='dp-k'>If</span>{inline(s['if'])}</div>"
            f"<div class='dp-then'><span class='dp-k'>Then</span>{inline(s['then'])}</div></div>{arrow}"
        )
    title = f"<div class='list-title'>{inline(el['title'])}</div>" if el.get("title") else ""
    return f"<div class='decision'>{title}{steps}</div>"


def el_reference_card(el):
    items = el.get("items", [])
    lis = "".join(f"<li>{inline(i)}</li>" for i in items)
    body = f"<ul>{lis}</ul>" if items else ""
    note = f"<div class='rc-note'>{inline(el['note'])}</div>" if el.get("note") else ""
    extra = "".join(render_el(c) for c in el.get("children", []))
    return (
        f"<div class='refcard refcard-{el.get('tone', 'forest')}'><div class='rc-title'>{inline(el.get('title', ''))}</div>"
        f"{paras(el.get('body'))}{body}{extra}{note}</div>"
    )


def el_divider(el):
    return "<div class='divider'><span></span></div>"


def el_row(el):
    ratio = el.get("ratio", "1fr 1fr")
    cols = "".join(
        f"<div class='col'>{''.join(render_el(c) for c in col)}</div>" for col in el["children"]
    )
    return f"<div class='row' style='grid-template-columns:{ratio}'>{cols}</div>"


def el_swatches(el):
    sw = "".join(
        f"<div class='sw'><div class='sw-chip' style='background:{esc(h)}'></div><div class='sw-name'>{esc(n)}</div>"
        f"<div class='sw-hex'>{esc(h)}</div><div class='sw-role'>{esc(r)}</div></div>"
        for n, h, r in el["items"])
    return f"<div class='swatches'>{sw}</div>"


def el_list_title(el):
    return f"<div class='list-title'>{inline(el['text'])}</div>"


def el_spacer(el):
    return f"<div style='height:{el.get('h', '4mm')}'></div>"


RENDERERS = {
    "text": el_text,
    "callout": el_callout,
    "checklist": el_checklist,
    "write_in": el_write_in,
    "fields": el_fields,
    "table": el_table,
    "scenario": el_scenario,
    "decision_path": el_decision_path,
    "reference_card": el_reference_card,
    "divider": el_divider,
    "illustration": illustration,
    "row": el_row,
    "spacer": el_spacer,
    "list_title": el_list_title,
    "swatches": el_swatches,
}


WARNINGS = []


def render_el(el):
    """Generated content can be imperfect. Never crash the build: skip what can't
    be drawn and record a warning for the review log."""
    fn = RENDERERS.get(el.get("type"))
    if not fn:
        if el.get("body"):
            WARNINGS.append(f"unknown element type {el.get('type')!r} rendered as text")
            return el_text(el)
        WARNINGS.append(f"unknown element type {el.get('type')!r} skipped")
        return ""
    try:
        return fn(el)
    except Exception as e:
        WARNINGS.append(f"{el.get('type')} element skipped: {type(e).__name__}: {e}")
        return ""


def render_page(page, doc):
    layout = page.get("layout", "standard")
    if layout == "cover":
        return render_cover(page, doc)
    kicker = f"<div class='kicker'>{inline(page['kicker'])}</div>" if page.get("kicker") else ""
    intro = f"<p class='intro'>{inline(page['intro'])}</p>" if page.get("intro") else ""
    body = "".join(render_el(e) for e in page.get("elements", []))
    header = (
        f"<div class='run-head'><span>{esc(doc['brand'])}</span><span>{esc(doc['title'])}</span></div>"
    )
    footer = f"<div class='run-foot'><span class='pn'>{page['n']:02d}</span></div>"
    return (
        f"<section class='page layout-{layout}' id='p{page['n']}'>{header}"
        f"<div class='content'>{kicker}<h1>{inline(page['title'])}</h1>{intro}{body}</div>{footer}</section>"
    )


def render_cover(page, doc):
    c = page.get("cover", {})
    return f"""<section class='page layout-cover' id='p{page['n']}'>
<div class='cover-top'><span class='cv-brand'>{esc(doc['brand'])}</span><span class='cv-edition'>{esc(c.get('edition', ''))}</span></div>
<div class='cover-illo'>{MOTIFS['sprig'].replace('currentColor', '#819486')}</div>
<div class='cover-main'>
<div class='cv-kicker'>{esc(c.get('kicker', ''))}</div>
<div class='cv-title'>{inline(doc['title'])}</div>
<div class='cv-sub'>{inline(doc.get('subtitle', ''))}</div>
<div class='cv-rule'></div>
<div class='cv-line'>{inline(c.get('line', ''))}</div>
</div>
<div class='cover-foot'>{inline(c.get('foot', ''))}</div>
</section>"""


def brand_css(doc):
    c = doc.get("colors") or {}
    names = {"primary": "--forest", "secondary": "--euc", "background": "--oat", "accent": "--terra", "text": "--ink"}
    rules = "".join(f"{names[k]}:{v};" for k, v in c.items() if k in names and re.fullmatch(r"#[0-9A-Fa-f]{6}", str(v)))
    return f":root{{{rules}}}" if rules else ""


EDITIONS = {"a4", "phone"}


def build(doc, style="earthy", edition="a4"):
    """edition "a4" is the print version; "phone" flows the same content onto tall phone-sized pages."""
    WARNINGS.clear()
    if edition not in EDITIONS:
        raise ValueError(f"unknown edition: {edition}")
    css = (STYLES / f"{style}.css").read_text() + brand_css(doc)
    if edition == "phone":
        css += (STYLES / "phone.css").read_text()
    pages = "".join(render_page(p, doc) for p in doc["pages"])
    return (f"<!doctype html><html lang='en-AU'><head><meta charset='utf-8'><title>{esc(doc['title'])}</title>"
            f"<style>{css}</style></head><body class='edition-{edition}'>{pages}</body></html>")
