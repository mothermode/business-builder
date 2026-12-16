"""python3 tests/test_custom.py   checks the bespoke editor library against both reference products."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lib import custom  # noqa: E402

for f in sorted((ROOT / "samples/bespoke").glob("*.html")):
    doc = f.read_text()
    assert custom.check(doc) == [], custom.check(doc)
    fs = custom.fields(doc)
    by = {x["id"]: x for x in fs}
    assert len(by) == len(fs), "field ids must be unique"
    same = custom.apply(doc, {x["id"]: x["value"] for x in fs if x["kind"] != "photo"})
    assert custom.fields(same) == fs, "saving with no changes must change nothing"
    word = next(x for x in fs if x["group"] == "Wording" and x["label"] == "")
    num = next(x for x in fs if x["kind"] == "number")
    col = next(x for x in fs if x["id"].startswith("c:"))
    pic = next(x for x in fs if x["kind"] == "photo")
    out = custom.apply(doc, {word["id"]: '</script><script>alert(1)</script> & "x"', num["id"]: "12.5", col["id"]: "#123456",
                             pic["id"]: "data:image/png;base64,iVBORw0KGgo="})
    got = {x["id"]: x["value"] for x in custom.fields(out)}
    assert got[word["id"]] == '</script><script>alert(1)</script> & "x"' and "<script>alert(1)" not in out
    assert got[num["id"]] == 12.5 and got[col["id"]] == "#123456" and custom.photo(out, pic["id"]).startswith("data:image/png")
    assert len(custom.fields(out)) == len(fs) and custom.check(out) == []
    text = next(x for x in fs if x["id"].startswith("d:") and x["kind"] == "text")
    out = custom.apply(doc, {text["id"]: "</script><img src=x onerror=alert(1)>"})
    assert "</script><img" not in out and custom.content(out) is not None
    for bad in ({"t:99999": "x"}, {num["id"]: "abc"}, {num["id"]: "1e99"}, {col["id"]: "red;}body{display:none"}, {"d:/nope": "1"},
                {pic["id"]: "https://example.com/a.jpg"}, {pic["id"]: "data:image/svg+xml;base64,AAAA"}, {word["id"]: 5}):
        try:
            custom.apply(doc, bad)
        except custom.EditError:
            continue
        raise AssertionError(f"not rejected: {bad}")
    print("ok", f.name, len(fs), "fields")
