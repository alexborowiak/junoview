"""Shadow.

None, soft, hard or lifted, on any shape, picture, figure or box, and a
.pptx outer shadow both ways.
"""
from __future__ import annotations

import io
import zipfile

import pytest

from helpers_js import build_pptx, js_engine, lift_fn
from junoview import assets


def test_the_presets_scale_with_the_page():
    js = assets.load("js/deck/20-notes-and-tables.js")
    assert "var SHADOWS={soft:{x:0,y:3,b:10,a:0.45},hard:{x:4,y:4,b:0," \
        "a:0.55}," in js
    assert "if(k===null) k=pageScale(layer);" in js
    assert "shadowPaint(layer,s);" in js


def test_each_kind_casts_it_where_it_looks_right():
    js = assets.load("js/deck/20-notes-and-tables.js")
    body = lift_fn(js, "shadowPaint")
    # a preset's name or the shadow's own numbers, one lookup, and what
    # goes on with it: a glow, or soft edges
    assert ("var p=shadowOf(a); if(!p&&!olkGlow(a)&&!olkSoft(a)) return;"
            in body)
    assert "olkCast(el,a,p,k);" in body
    cast = lift_fn(assets.load("js/deck/45f-object-looks.js"), "olkCast")
    # a drawn shape from its SVG, else the box
    assert ("if(isShp(a)||a.k==='draw') "
            "node=olkKid(el,'.an-shape-svg')||ink;") in cast
    assert "if(node) cast(node,p); else box(p,g);" in cast
    # a picture from the picture, a cropped one from its box
    assert ("node=ink||(a.crop?null:olkKid(el,'.an-imgwin')"
            "||olkKid(el,'.an-imgel'));") in cast
    assert "if(p) el.style.filter=shadowCss(p,k,false);" in cast
    # a text box with no fill shadows its words
    assert "var own=a.bg!==0&&!!(a.bgc||olkGrad(a))," in cast
    assert "el.querySelectorAll('.an-tx'),function(t){" in cast


def test_the_door_sits_beside_opacity():
    html = assets.load("html/deck.html")
    assert html.index('id="fmt-opcell"') < html.index('id="fmt-shdwrap"')
    assert 'data-ic="shadow"></i> Shadow &#9662;' in html
    js = assets.load("js/deck/40-captions-and-components.js")
    assert "wireFloatDropdown('fmt-shdwrap','fmt-shd','fmt-shd-menu'," in js
    assert "[['none','No shadow'],['soft','Soft'],['hard','Hard'],"  in js
    lay = assets.load("js/deck/07-ribbon-layouts.js")
    assert lay.count("'fmt-opwrap','fmt-shdwrap'") == lay.count(
        "'fmt-opwrap'") >= 8
    from junoview import branding
    assert "shadow" in branding.icons_map()


def test_the_model_documents_it():
    from junoview.notebook.deck_schema import ANNOT_COMMON
    assert "shadow" in ANNOT_COMMON


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_pptx_carries_shadows_both_ways():
    from junoview.notebook.pptx_read import read_pptx
    sh = {"soft": {"dx": 0, "dy": 3 / 720, "blur": 10 / 720, "alpha": 0.45},
          "hard": {"dx": 4 / 720, "dy": 4 / 720, "blur": 0, "alpha": 0.55},
          "lift": {"dx": 0, "dy": 9 / 720, "blur": 20 / 720, "alpha": 0.42}}
    spec = {"title": "t", "widthMm": 254, "heightMm": 190.5, "slides": [
        {"items": [{"t": "rect", "x": 5, "y": 5, "w": 20, "h": 20,
                    "color": "#ff0000", "shadow": sh["soft"]},
                   {"t": "rect", "x": 30, "y": 5, "w": 20, "h": 20,
                    "color": "#ff0000", "shadow": sh["hard"]},
                   {"t": "text", "x": 5, "y": 40, "w": 40, "h": 10,
                    "text": "lifted", "sizePct": 4, "shadow": sh["lift"]},
                   {"t": "rect", "x": 60, "y": 5, "w": 20, "h": 20,
                    "color": "#00ff00"}]}]}
    data, _ = build_pptx(spec)
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    assert xml.count("<a:outerShdw ") == 3
    got = read_pptx(data, "shd.pptx")
    items = got["spec"]["slides"][0]["items"]
    assert [i.get("shadow") for i in items] == ["soft", "hard", "lift", None]
