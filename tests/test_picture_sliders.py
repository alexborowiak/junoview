"""Picture corrections as sliders.

Brightness and contrast from -100% to +100% and colour saturation from 0%
to 400%, each a slider with a typed number, in Style > Corrections. The
stored form is a.pfx = {b, c, s, g}; pfxTidy keeps it whole and in range.
The rows are built once and only re-valued, because optPanelsSync re-runs
the window's builder on every showFmt and a quiet preview runs showFmt.

A .pptx: PowerPoint saves its 2010 picture effects (a14:imgEffect) with
the blip already redrawn. The blip becomes a re-rendered PNG and the
a14:imgLayer points at an hdphoto (.wdp) of the original, while
PictureFormat's Brightness/Contrast write a:lum over the untouched
picture. So the import keeps the blip as PowerPoint drew it and reads no
setting from a14, and the writer keeps its "saturation not kept" toast.
Driven in test_picture_sliders_in_a_browser.py.
"""

from __future__ import annotations

import io
import re
import zipfile

import pytest

from helpers_js import build_pptx, js_engine, lift_fn, run_fn
from junoview import assets

NO_JS = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAf"
       "FcSJAAAADUlEQVR42mP4z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg==")
A14 = "http://schemas.microsoft.com/office/drawing/2010/main"


def _src() -> str:
    return assets.deck_js()


# -- the stored form ----------------------------------------------------------

@NO_JS
def test_the_stored_form_is_whole_numbers_in_range_with_no_defaults():
    got = run_fn(_src(), "pfxTidy", [
        [{"b": 120, "c": -3.4, "s": 100, "g": 0}],
        [{"s": 401}],
        [{"b": 0}],
        [{"g": True}],
        [{"b": -250, "c": 100.4, "s": -5}],
        [{"s": "x"}],
        [{"b": 20, "s": 150, "g": 1}]])
    assert got == [{"b": 100, "c": -3}, {"s": 400}, {}, {"g": 1},
                   {"b": -100, "c": 100, "s": 0}, {}, {"b": 20, "s": 150,
                                                      "g": 1}]


@NO_JS
def test_old_decks_draw_as_before_and_400_is_four_times():
    got = run_fn(_src(), "pfxCss", [
        [{"pfx": {"s": 400}}], [{"pfx": {"b": 20}}],
        [{"pfx": {"b": -100, "c": -100}}], [{}]])
    assert got == ["saturate(4.00)", "brightness(1.20)",
                   "brightness(0.00) contrast(0.00)", ""]


def test_apply_tidies_and_a_preview_is_quiet():
    src = _src()
    body = lift_fn(src, "picApply")
    assert body.startswith("function picApply(fn,say,quiet){")
    # the kind filter and a copy per object, as before
    assert "if(a.k!=='image'&&a.k!=='flip'&&a.k!=='cell') return;" in body
    assert "var p=a.pfx?deep(a.pfx):{};" in body
    assert "pfxTidy(p);" in body
    assert "if(Object.keys(p).length) a.pfx=p; else delete a.pfx;" in body
    # a preview is a redraw with no history and no toast
    assert "},quiet);" in body
    assert "if(say&&!quiet) toast(say);" in body


def _gestures(script: str) -> object:
    """run picApply as it ships (pfxTidy, deep; fmtApply on one object)"""
    import json as _json
    import subprocess as _sp
    import tempfile as _tf
    from pathlib import Path as _P

    src = _src()
    cmd, env = js_engine()
    js = "\n".join([
        lift_fn(src, "pfxTidy"), lift_fn(src, "picApply"),
        "function deep(o){return JSON.parse(JSON.stringify(o));}",
        "function toast(){}", "var A=null;",
        "function fmtApply(fn,quiet){fn(A);}",
        "function set(k,v,q){picApply(function(p){p[k]=v;},null,q);}",
        "console.log(JSON.stringify((function(){" + script + "})()));"])
    with _tf.TemporaryDirectory() as d:
        p = _P(d) / "run.js"
        p.write_text(js, encoding="utf-8")
        r = _sp.run(cmd + [str(p)], capture_output=True, text=True,
                    encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return _json.loads(r.stdout.strip().splitlines()[-1])


@NO_JS
def test_a_gesture_that_ends_where_it_began_changes_nothing():
    # the undo stack compares the deck's JSON, key order and all: a key
    # left out at the default mid-gesture and put back came back last,
    # and a gesture that ended where it began was a step
    got = _gestures(
        "var out=[];"
        # brightness 10 -> 0 -> 10 among other corrections
        "A={k:'image',x:1,pfx:{b:10,c:20,s:150},y:2};"
        "var a0=JSON.stringify(A);"
        "for(var v=9;v>=0;v--) set('b',v,true);"
        "out.push(JSON.stringify(A.pfx));"
        "for(v=1;v<=10;v++) set('b',v,true);"
        "set('b',10,false);out.push(JSON.stringify(A)===a0);"
        # the only correction, to its default and back: pfx keeps its place
        "A={k:'image',pfx:{s:150},x:1};a0=JSON.stringify(A);"
        "set('s',100,true);set('s',150,true);set('s',150,false);"
        "out.push(JSON.stringify(A)===a0);"
        # none at all, a preview, and back to none: no pfx is left
        "A={k:'flip',x:1};a0=JSON.stringify(A);"
        "set('c',30,true);set('c',0,true);set('c',0,false);"
        "out.push(JSON.stringify(A)===a0);"
        # a real change still lands in the stored form
        "A={k:'cell',pfx:{b:10}};set('b',0,true);set('b',-250,true);"
        "set('b',-250,false);out.push(A.pfx);"
        "A={k:'image',pfx:{b:10}};set('b',0,true);set('b',0,false);"
        "out.push(A.pfx===undefined);"
        "return out;")
    assert got == ['{"b":0,"c":20,"s":150}', True, True, True,
                   {"b": -100}, True]


# -- the window -----------------------------------------------------------------

def test_the_rows_are_built_once_and_revalued():
    body = lift_fn(_src(), "buildPicPanel")
    # built once (a row rebuilt under the pointer dies mid-drag)...
    assert "!hosts.b.querySelector('.fx-row')" in body
    assert body.count("fxRange(") == 3
    assert "picRows=[" in body
    # ...and re-valued on every builder call
    assert "if(picRows) picRows.forEach(function(r){r.sync();});" in body
    # the heading names each row, so no label span
    assert body.count("label:''") == 3
    for aria in ("aria:'Brightness'", "aria:'Contrast'",
                 "aria:'Colour saturation'"):
        assert aria in body, aria
    assert body.count("unit:'%',words:'percent'") == 3
    # one put per setting, quiet until the gesture ends
    for k in "bcs":
        assert f"picApply(function(q){{q.{k}=v;}},null,!commit);" in body
    # the window opened empty: the rows are shown by the builder
    assert ("[hosts.b,hosts.c,hosts.s,hosts.g].forEach(function(h)"
            "{optSection(h,true);});") in body
    # Greyscale and Reset picture are still rebuilt each time
    assert "hosts.g.innerHTML='';" in body
    assert "hosts.b.innerHTML" not in body
    assert "var picRows=null;" in _src()


def test_the_words_name_the_thing():
    body = lift_fn(_src(), "buildPicPanel")
    flat = re.sub(r"'\s*\+\s*'", "", body)
    for tip in (
            "Brightness: below 0 is darker and above 0 lighter; 0 is the "
            "picture as taken",
            "Contrast: below 0 is flatter (\\u2212100% is plain grey) and "
            "above 0 stronger; 0 is the picture as taken",
            "Colour saturation: 0% is grey, 100% is the picture as taken, "
            "400% is four times the colour",
            "Colour saturation does nothing while Greyscale is on"):
        assert tip in flat, tip
    # greyscale disables saturation, the slider and the field
    assert "var grey=!!(a.pfx&&a.pfx.g);" in body
    assert "sat.range.disabled=grey;sat.num.disabled=grey;" in body
    html = assets.load("html/deck.html")
    i = html.index('id="fmt-pic"')
    door = " ".join(html[i:i + 400].split())
    assert ('title="Brightness, contrast, saturation, blur, sharpen, recolour, '
            'a see-through colour: kept over the untouched picture, so Reset '
            'picture puts the picture back"') in door
    help_ = " ".join(assets.load("html/help.html").split())
    assert ("a slider and a typed number each for brightness and contrast "
            "(&minus;100% to +100%) and colour saturation (0% to 400%, "
            "where 100% is the picture as taken), and greyscale.") in help_
    assert ("letting go is one step for Ctrl+Z") in help_
    css = assets.load("css/deck.css")
    tail = css[css.index("/* ---- Picture sliders ---- */"):
               css.index("/* ---- Shadow numbers ---- */")]
    assert ".pic-panel .opt-row>.fx-row{flex:1 1 auto;}" in tail


def test_the_thumbnail_wears_the_corrections():
    src = _src()
    body = lift_fn(src, "miniBox")
    # a picture and a flip book on the box (only a picture is inside)...
    assert ("if(a.k==='image'||a.k==='flip'){var pfm=pfxCss(a);"
            "if(pfm) b.style.filter=pfm;}") in body
    # ...and a cell on its pictures alone, as picPaint draws the page: a
    # note's words are not corrected (review of 62A; the spec's box line
    # also caught a cell, and greyed a note in the strip alone)
    assert "a.k==='cell'" not in body
    cell = lift_fn(src, "miniCell")
    assert ("if(pfc) $$('img',box).forEach(function(m){m.style.filter=pfc;});"
            in cell)
    # a notebook figure is drawn by paneThumb, not miniCell
    i = src.index("var w2=paneThumb(a.ref);")
    assert ("if(pf2) $$('img',w2).forEach(function(m){m.style.filter=pf2;});"
            in src[i:i + 400])


def test_the_export_sends_the_stored_form():
    js = assets.load("js/deck/60-saving-and-export.js")
    pic = js[js.index("function pptxPicItem(a,it,note){"):]
    pic = pic[:pic.index("\n  }\n")]
    assert "it.pfx=pfxTidy(deep(a.pfx));" in pic
    # branch R: the toast for a saturation PowerPoint cannot show stays
    assert ("if(a.pfx.s!=null&&a.pfx.s!==0&&a.pfx.s!==100) "
            "note.sat=(note.sat|0)+1;") in pic


# -- a .pptx PowerPoint saved -------------------------------------------------------

def _with_blip(data: bytes, inner: str, extra: dict[str, bytes] | None = None,
               rels: str = "", types: str = "") -> bytes:
    """The .pptx with slide 1's picture blip holding `inner` (after what
    the writer put there), plus parts, relationships and content types."""
    src = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for info in src.infolist():
            body = src.read(info.filename)
            if info.filename == "ppt/slides/slide1.xml":
                s = body.decode("utf-8")
                assert s.count("</a:blip>") == 1
                s = s.replace("</a:blip>", inner + "</a:blip>")
                body = s.encode("utf-8")
            elif info.filename == "ppt/slides/_rels/slide1.xml.rels" and rels:
                body = body.decode("utf-8").replace(
                    "</Relationships>", rels + "</Relationships>").encode()
            elif info.filename == "[Content_Types].xml" and types:
                body = body.decode("utf-8").replace(
                    "</Types>", types + "</Types>").encode()
            z.writestr(info.filename, body)
        for name, b in (extra or {}).items():
            z.writestr(name, b)
    return out.getvalue()


def _one_picture(pfx: dict | None = None) -> bytes:
    it: dict = {"t": "image", "x": 10, "y": 10, "w": 30, "h": 30, "src": PNG}
    if pfx:
        it["pfx"] = pfx
    data, _ = build_pptx({"title": "t", "widthMm": 254, "heightMm": 190.5,
                          "slides": [{"bg": "#ffffff", "items": [it]}]})
    return data


def _read(data: bytes):
    from junoview.notebook.pptx_read import read_pptx
    got = read_pptx(data, "fx.pptx")
    items = got["spec"]["slides"][0]["items"]
    pics = [i for i in items if i.get("t") == "image"]
    assert len(pics) == 1, items
    return pics[0], got["lost"]


@NO_JS
def test_a_picture_powerpoint_corrected_arrives_as_powerpoint_drew_it():
    """The structure of a PowerPoint file with a corrected picture: the
    blip is the redrawn picture, and a14:imgLayer names the untouched
    original (an hdphoto) with the effects that made the blip. Reading the
    effect as a setting too would apply it twice."""
    inner = (
        '<a:extLst><a:ext uri="{BEBA8EAE-BF5A-486C-A8C5-ECC9F3942E4B}">'
        f'<a14:imgProps xmlns:a14="{A14}"><a14:imgLayer r:embed="rIdWdp1">'
        '<a14:imgEffect><a14:saturation sat="250000"/></a14:imgEffect>'
        '<a14:imgEffect><a14:colorTemperature colorTemp="8000"/>'
        '</a14:imgEffect>'
        '</a14:imgLayer></a14:imgProps></a:ext>'
        '<a:ext uri="{28A0092B-C50C-407E-A947-70E740481C1C}">'
        f'<a14:useLocalDpi xmlns:a14="{A14}" val="0"/></a:ext></a:extLst>')
    rel = ('<Relationship Id="rIdWdp1" Type="http://schemas.microsoft.com/'
           'office/2007/relationships/hdphoto" Target="../media/'
           'hdphoto1.wdp"/>')
    data = _with_blip(
        _one_picture(), inner,
        {"ppt/media/hdphoto1.wdp": b"II\xbc\x01" + b"\0" * 32}, rel,
        '<Default Extension="wdp" ContentType="image/vnd.ms-photo"/>')
    pic, lost = _read(data)
    assert pic["src"].startswith("data:image/png")
    assert "pfx" not in pic
    assert not [ln for ln in lost if "picture effect" in ln], lost


@NO_JS
def test_a_recolour_the_deck_cannot_draw_is_named():
    # a recolour and a transparent colour are the deck's own
    data = _with_blip(_one_picture(), '<a:duotone><a:prstClr val="black"/>'
                      '<a:srgbClr val="C00000"/></a:duotone>')
    pic, lost = _read(data)
    assert not [x for x in lost if "picture effect" in x]
    assert pic["pfx"] == {"du": ["#000000", "#c00000"]}
    data = _with_blip(_one_picture({"g": 1}),
                      '<a:biLevel thresh="50000"/>'
                      '<a:clrChange><a:clrFrom><a:srgbClr val="FFFFFF"/>'
                      '</a:clrFrom><a:clrTo><a:srgbClr val="FFFFFF">'
                      '<a:alpha val="0"/></a:srgbClr></a:clrTo></a:clrChange>')
    pic, lost = _read(data)
    assert "1 picture effect: black and white (left out)" in lost
    assert pic["pfx"] == {"g": 1, "tc": "#ffffff"}
    # ...and one that is not, a colour made another, is still named
    data = _with_blip(_one_picture(), '<a:duotone><a:prstClr val="black"/>'
                      '</a:duotone>'
                      '<a:clrChange><a:clrFrom><a:srgbClr val="FFFFFF"/>'
                      '</a:clrFrom><a:clrTo><a:srgbClr val="FF0000"/>'
                      '</a:clrTo></a:clrChange>')
    pic, lost = _read(data)
    assert ("2 picture effects: recolour, transparent colour "
            "(left out)") in lost
    assert "pfx" not in pic


@NO_JS
def test_a_brightness_past_the_end_is_the_end():
    from junoview.notebook.pptx_read import _EFFECT_WORDS
    assert set(_EFFECT_WORDS) == {"duotone", "clrChange", "biLevel",
                                  "alphaBiLevel", "clrRepl", "hsl"}
    data = _one_picture()
    raw = zipfile.ZipFile(io.BytesIO(data))
    assert "<a:lum" not in raw.read("ppt/slides/slide1.xml").decode()
    pic, _ = _read(_with_blip(data, '<a:lum bright="150000"/>'))
    assert pic["pfx"] == {"b": 100}
    pic, _ = _read(_with_blip(data, '<a:lum bright="-20000" '
                              'contrast="-180000"/>'))
    assert pic["pfx"] == {"b": -20, "c": -100}
