"""Picture corrections.

Brightness, contrast, saturation and greyscale, with Reset picture, are
kept as settings (a.pfx) over the untouched original and drawn as a filter
on the picture alone. A .pptx carries brightness, contrast and greyscale
as PowerPoint's own (Brightness 0.7 for +40%, Contrast 0.3 for -40%,
ColorType grayscale). PowerPoint draws the blip's hsl effect as an
absolute colour (0% comes out black), so saturation goes only as "none" =
greyscale and the export says the rest stays here.
"""
from __future__ import annotations

import io
import zipfile

import pytest

from helpers_js import build_pptx, js_engine, lift_fn
from junoview import assets


def test_the_window_and_its_presets():
    """Brightness and contrast are sliders from -100 to 100 and saturation
    from 0 to 400, each with a typed number. They are built once into the
    window, which does not open empty (the rows are shown by the builder,
    not left to syncOptDoors)."""
    html = assets.load("html/deck.html")
    assert 'id="fmt-picwrap"' in html and 'id="fmt-pic-menu"' in html
    js = assets.load("js/deck/30-format-bar.js")
    assert "PIC_STEPS" not in js and "SAT_STEPS" not in js
    assert "if(id==='fmt-pic-menu') return buildPicPanel;" in js
    # Reset picture is at the foot, while there is something to put back
    assert 'id="fmt-pic-reset"' in html
    assert "rs.hidden=rs.disabled=!a.pfx;" in js
    assert "function pfxTidy(p){" in js
    body = js.split("function buildPicPanel(){")[1].split("\n  }\n")[0]
    assert "id:'fmt-pic-bri'" in body and "id:'fmt-pic-con'" in body
    assert "id:'fmt-pic-sat'" in body
    assert body.count("min:-100,max:100") == 2
    assert "min:0,max:400" in body
    assert "optSection(" in body
    sel = assets.load("js/deck/25-selecting.js")
    assert "'#fmt-picwrap':'image cell flip'," in sel


def test_settings_over_the_untouched_picture():
    js = assets.load("js/deck/30-format-bar.js")
    body = js.split("function picApply(fn,say,quiet){")[1].split("\n  }\n")[0]
    # defaults are not stored, so Reset is deleting one key
    assert "if(Object.keys(p).length) a.pfx=p; else delete a.pfx;" in body
    rend = assets.load("js/deck/20-notes-and-tables.js")
    assert "function pfxCss(a){" in rend
    assert "f.push('saturate('+(p.s/100).toFixed(2)+')');" in rend
    # a shadow on the same picture keeps the corrections
    looks = lift_fn(assets.load("js/deck/45f-object-looks.js"), "olkCast")
    assert ("if(node&&node.classList.contains('an-imgel')) "
            "pre=node.style.filter;") in looks
    assert "n.style.filter=(pre?pre+' ':'')+f;};" in looks


def test_the_export_says_a_saturation_stays_here():
    """A saturation between none and double has no PowerPoint equivalent,
    so the writer counts it and the toast must say so. It is not on the
    "Export .pptx?" list, so the toast is the only place it is reported."""
    js = assets.load("js/deck/60-saving-and-export.js")
    # in a function of its own (pptxPicItem), so a notebook figure's
    # picture is counted too
    assert ("if(it.pfx.s!=null&&it.pfx.s!==0&&it.pfx.s!==100) note.sat=(note.sat|0)+1;"
            in js)
    body = js.split("  function pptxSave(spec,note,fitted,pg){")[1] \
        .split("\n  }\n")[0]
    assert ("    if(note.sat) tail.push(note.sat+' picture'\n"
            "      +(note.sat===1?'\\u2019s':'s\\u2019')+' saturation not kept');"
            ) in body
    assert body.index("if(note.sat) tail.push") < body.index(
        "if(tail.length) msg+=") < body.index("pptxDeliver(out.blob,fname,msg);")


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_pptx_carries_what_powerpoint_can_show():
    from junoview.notebook.pptx_read import read_pptx
    png = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAf"
           "FcSJAAAADUlEQVR42mP4z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg==")

    def sl(pfx):
        return {"bg": "#ffffff", "items": [
            {"t": "image", "x": 10, "y": 10, "w": 30, "h": 30, "src": png,
             "pfx": pfx}]}
    spec = {"title": "t", "widthMm": 254, "heightMm": 190.5, "slides": [
        sl({"b": 40, "c": -20}), sl({"g": 1}), sl({"s": 0}),
        sl({"s": 150}), sl({"b": 100, "c": -100})]}
    data, _ = build_pptx(spec)
    z = zipfile.ZipFile(io.BytesIO(data))
    one = z.read("ppt/slides/slide1.xml").decode()
    assert '<a:lum bright="40000" contrast="-20000"/>' in one
    assert "<a:grayscl/>" in z.read("ppt/slides/slide2.xml").decode()
    assert "<a:grayscl/>" in z.read("ppt/slides/slide3.xml").decode()
    four = z.read("ppt/slides/slide4.xml").decode()
    assert "<a:hsl" not in four and "<a:grayscl/>" not in four
    # a slider's ends are PowerPoint's own ends
    five = z.read("ppt/slides/slide5.xml").decode()
    assert '<a:lum bright="100000" contrast="-100000"/>' in five
    got = read_pptx(data, "pfx.pptx")
    items = [s["items"][0] for s in got["spec"]["slides"]]
    assert items[0]["pfx"] == {"b": 40, "c": -20}
    assert items[1]["pfx"] == {"g": 1}
    assert "pfx" not in items[3]
    assert items[4]["pfx"] == {"b": 100, "c": -100}
