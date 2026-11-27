"""Gradient stop editor.

A stops bar at the top of Style > Fill; the colours under the bar colour
the selected stop; Angle and the radial Centre as sliders; a path shape's
gradient along the line CSS draws; one paint server id per drawing; and
every stop, the angle and the centre through a .pptx and back. The pure
parts are run here, lifted out of the deck as it ships, and pptx.js and
the reader are run end to end; the editor itself is driven in
test_gradient_stops_in_a_browser.py.
"""

from __future__ import annotations

import io
import json
import math
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

from helpers_js import (
    build_pptx,
    js_engine,
    lift_fn,
    lift_var,
    shapes_js,
)
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _src() -> str:
    return assets.deck_js()


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script + "\nconsole.log(JSON.stringify(out));\n",
                     encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def _rect(grad, **kw):
    it = {"t": "rect", "x": 10, "y": 10, "w": 30, "h": 20,
          "color": "#000000", "fill": "", "grad": grad, "swPct": 0.2}
    it.update(kw)
    return it


def _deck(*items):
    return {"title": "t", "widthMm": 254, "heightMm": 142.875,
            "slides": [{"bg": "#ffffff", "items": list(items)}]}


def _slide_xml(data: bytes) -> str:
    return zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode()


def _fills(xml: str) -> list[str]:
    return re.findall(r"<a:gradFill.*?</a:gradFill>", xml)


def _rezip(data: bytes, fix) -> bytes:
    zin = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n in zin.namelist():
            b = zin.read(n)
            if n == "ppt/slides/slide1.xml":
                b = fix(b.decode()).encode()
            z.writestr(n, b)
    return out.getvalue()


def _stops(*pairs):
    return [{"o": o, "c": c} for o, c in pairs]


# -- the writer ---------------------------------------------------------------

@needs_js
def test_every_stop_goes_out_in_order_with_its_own_opacity():
    g = {"type": "linear", "ang": 0, "a": "#ff0000", "b": "#0000ff",
         "stops": _stops((0, "#ff0000"), (1, "#0000ff"), (0.4, "#00000080"))}
    data, _ = build_pptx(_deck(_rect(g)))
    gs = re.findall(r'<a:gs pos="(\d+)"><a:srgbClr val="(\w+)">(.*?)'
                    r'</a:srgbClr></a:gs>', _slide_xml(data))
    assert [(p, v) for p, v, _ in gs] == [("0", "FF0000"), ("40000", "000000"),
                                          ("100000", "0000FF")]
    assert [a for _, _, a in gs] == ["", '<a:alpha val="50196"/>', ""]


@needs_js
def test_a_radial_centre_goes_out():
    g = {"type": "radial", "cx": 20, "cy": 70,
         "stops": _stops((0, "#ffffff"), (1, "#000000"))}
    xml = _slide_xml(build_pptx(_deck(_rect(g)))[0])
    assert '<a:path path="circle"><a:fillToRect l="20000" t="70000" ' \
        'r="80000" b="30000"/></a:path>' in xml


@needs_js
def test_two_stops_go_out_byte_for_byte_as_before():
    """What the two-colour writer wrote, from df95d7cb's pptx.js."""
    lin = {"type": "linear", "ang": 45, "a": "#112233", "b": "#44556680",
           "stops": _stops((0, "#112233"), (1, "#44556680"))}
    rad = {"type": "radial", "a": "#abcdef", "b": "rgba(1, 2, 3, 0.25)",
           "stops": _stops((0, "#abcdef"), (1, "rgba(1, 2, 3, 0.25)"))}
    got = _fills(_slide_xml(build_pptx(_deck(_rect(lin), _rect(rad)))[0]))
    assert got == [
        '<a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0"><a:srgbClr '
        'val="112233"></a:srgbClr></a:gs><a:gs pos="100000"><a:srgbClr '
        'val="445566"><a:alpha val="50196"/></a:srgbClr></a:gs></a:gsLst>'
        '<a:lin ang="2700000" scaled="0"/></a:gradFill>',
        '<a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0"><a:srgbClr '
        'val="ABCDEF"></a:srgbClr></a:gs><a:gs pos="100000"><a:srgbClr '
        'val="010203"><a:alpha val="25000"/></a:srgbClr></a:gs></a:gsLst>'
        '<a:path path="circle"><a:fillToRect l="50000" t="50000" '
        'r="50000" b="50000"/></a:path></a:gradFill>']


@needs_js
def test_a_gradient_with_no_stops_goes_out_from_a_and_b():
    g = {"type": "linear", "ang": 90, "a": "#123456", "b": "#654321"}
    gs = re.findall(r'<a:gs pos="(\d+)"><a:srgbClr val="(\w+)">',
                    _slide_xml(build_pptx(_deck(_rect(g)))[0]))
    assert gs == [("0", "123456"), ("100000", "654321")]


# -- the reader ---------------------------------------------------------------

def _read(data: bytes):
    from junoview.notebook.pptx_read import read_pptx
    return read_pptx(data)


def _items(got):
    return got["spec"]["slides"][0]["items"]


@needs_js
def test_the_angle_comes_back_as_it_went():
    """DrawingML's lin ang is the deck's own angle: the reader took 90 off,
    and every linear gradient turned a quarter on each round trip."""
    items = [_rect({"type": "linear", "ang": a,
                    "stops": _stops((0, "#ff0000"), (1, "#0000ff"))})
             for a in (0, 45, 90, 270)]
    got = _items(_read(build_pptx(_deck(*items))[0]))
    assert [it["grad"]["ang"] for it in got] == [0, 45, 90, 270]
    assert all(it["grad"]["type"] == "linear" for it in got)


@needs_js
def test_three_stops_come_back_with_their_opacity():
    g = {"type": "linear", "ang": 30,
         "stops": _stops((0, "#ff0000"), (0.4, "#00000080"), (1, "#0000ff"))}
    got = _items(_read(build_pptx(_deck(_rect(g)))[0]))[0]["grad"]
    assert got["stops"] == _stops((0, "#ff0000"), (0.4, "#00000080"),
                                  (1, "#0000ff"))
    assert got["a"] == "#ff0000" and got["b"] == "#0000ff"
    assert got["ang"] == 30


@needs_js
def test_a_radial_centre_comes_back():
    g = {"type": "radial", "cx": 20, "cy": 70,
         "stops": _stops((0, "#ffffff"), (1, "#000000"))}
    got = _items(_read(build_pptx(_deck(_rect(g)))[0]))[0]["grad"]
    assert got["type"] == "radial"
    assert got["cx"] == 20 and got["cy"] == 70
    # the middle is left out, as the editor stores it
    mid = {"type": "radial", "stops": _stops((0, "#ffffff"), (1, "#000"))}
    got = _items(_read(build_pptx(_deck(_rect(mid)))[0]))[0]["grad"]
    assert "cx" not in got and "cy" not in got


@needs_js
def test_a_rectangular_gradient_arrives_as_a_circle_and_says_so():
    g = {"type": "radial", "stops": _stops((0, "#ffffff"), (1, "#000000"))}
    data = build_pptx(_deck(_rect(g)))[0]
    data = _rezip(data, lambda x: x.replace('path="circle"', 'path="rect"'))
    got = _read(data)
    assert _items(got)[0]["grad"]["type"] == "radial"
    assert "1 rectangular or path gradient (as circles)" in got["lost"]


@needs_js
def test_a_gradient_shape_with_no_outline_is_edged_in_its_first_stop():
    """It arrived with a thin black edge; a solid one gets its fill's."""
    g = {"type": "linear", "ang": 0,
         "stops": _stops((0, "#33aa55cc"), (1, "#0000ff"))}
    data = build_pptx(_deck(_rect(g)))[0]
    data = _rezip(data, lambda x: re.sub(r"<a:ln\b.*?</a:ln>",
                                         "<a:ln><a:noFill/></a:ln>", x))
    it = _items(_read(data))[0]
    assert it["color"] == "#33aa55"
    assert it.get("noline") == 1


_RECT_GRAD = ('<a:gradFill><a:gsLst><a:gs pos="0"><a:srgbClr val="FF0000">'
              '<a:alpha val="50000"/></a:srgbClr></a:gs><a:gs pos="100000">'
              '<a:srgbClr val="0000FF"/></a:gs></a:gsLst><a:path path="rect">'
              '<a:fillToRect l="50000" t="50000" r="50000" b="50000"/></a:path>'
              '</a:gradFill>')


@needs_js
def test_an_outline_or_background_gradient_is_its_first_colour():
    """An outline and a slide background take a
    gradient's first colour alone -- as plain hex, as before 62C (a stop's
    opacity rides in 8-digit hex), and with no "as circles" loss line for
    a rectangular gradient, since nothing arrives as a circle."""
    data = build_pptx(_deck(_rect(None, fill="#00ff00")))[0]
    data = _rezip(data, lambda x: re.sub(
        r"<a:ln\b.*?</a:ln>", '<a:ln w="12700">' + _RECT_GRAD + "</a:ln>",
        re.sub(r"<p:bgPr><a:solidFill>.*?</a:solidFill>",
               "<p:bgPr>" + _RECT_GRAD, x)))
    got = _read(data)
    it = _items(got)[0]
    assert it["color"] == "#ff0000", it
    assert got["spec"]["slides"][0]["bg"] == "#ff0000", got["spec"]["slides"][0]
    assert not any("rectangular or path gradient" in w for w in got["lost"]), \
        got["lost"]


# -- the model, run as it ships -----------------------------------------------

_COLOURS = ("clamp255", "hex2", "toHex", "toStr", "parseColor")


def _lift(*names):
    src = _src()
    return shapes_js() + "\n".join(lift_fn(src, n) for n in names) + "\n"


def test_gradset_sorts_in_place_and_keeps_each_stop():
    out = _run(
        "function deep(o){return JSON.parse(JSON.stringify(o));}\n"
        + _lift("gradStops", "gradSet") +
        "var p={o:0.8,c:'#000000'},q={o:0.2,c:'#ffffff'},r={o:1.3,c:'#ff0000'};\n"
        "var g={type:'linear',stops:[p,q,r]},a={k:'rect',fillc:'#123456'};\n"
        "var arr=g.stops;gradSet(a,g);\n"
        "var out={same:a.grad.stops===arr&&arr[0]===q&&arr[1]===p&&arr[2]===r,"
        "o:arr.map(function(s){return s.o;}),a:a.grad.a,b:a.grad.b,"
        "fill:a.fill,fillc:'fillc' in a};\n")
    assert out == {"same": True, "o": [0.2, 0.8, 1], "a": "#ffffff",
                   "b": "#ff0000", "fill": 1, "fillc": False}


def test_a_new_stop_takes_the_colour_between():
    out = _run(
        "function tokVal(v){return v;}\n" + _lift(*_COLOURS, "gradLerp") +
        "var out=[gradLerp('#000000','#ffffff',0.5),"
        "gradLerp('@accent','@accent',0.5),"
        "gradLerp('#ff000000','#ff0000',0.5),"
        "gradLerp('#39a9c0','transparent',0.5)];\n")
    assert out[0] in ("#808080", "rgba(128, 128, 128, 1)")
    assert out[1] == "@accent"                    # a token stays a token
    assert out[2] == "rgba(255, 0, 0, 0.5)"
    assert out[3] == "rgba(57, 169, 192, 0.5)"


def test_a_colour_goes_to_the_selected_stop():
    src = _src()
    out = _run(
        "function deep(o){return JSON.parse(JSON.stringify(o));}\n"
        "function tokVal(v){return v;}\n"
        "function gradSelIdx(a){return 1;}\n"
        "var drawn=true;function gradDrawn(a){return drawn;}\n"
        "var prim={};function gradPrimary(){return prim;}\n"
        + _lift(*_COLOURS, "gradStops", "gradSet") + lift_fn(src, "fillMut") +
        "\nfunction mk(){return {k:'rect',fill:1,grad:{type:'radial',cx:20,"
        "cy:70,stops:[{o:0,c:'#000000'},{o:0.5,c:'#00ff00'},"
        "{o:1,c:'#ffffff'}]}};}\n"
        "var a=mk();fillMut('#ff0000')(a);\n"
        "var b=mk();fillMut('none')(b);\n"
        # a solid primary of several: the swatch is "No fill" (review)
        "prim=null;var e=mk();fillMut('none')(e);\n"
        "var f=mk();fillMut('#ff0000')(f);prim={};\n"
        "drawn=false;var c=mk();fillMut('none')(c);\n"
        "var d=mk();fillMut('#ff0000')(d);\n"
        "var out={a:a.grad,b:b.grad,c:c,d:d,e:e,f:f.grad};\n")
    assert [s["c"] for s in out["a"]["stops"]] \
        == ["#000000", "#ff0000", "#ffffff"]
    assert out["a"]["cx"] == 20 and out["a"]["cy"] == 70
    assert out["a"]["type"] == "radial"
    # the transparent swatch: the stop goes clear, the gradient stays
    assert [s["c"] for s in out["b"]["stops"]] \
        == ["#000000", "rgba(0, 255, 0, 0)", "#ffffff"]
    # a shape that draws no gradient: none is no fill, a colour a fill
    assert out["c"] == {"k": "rect", "fill": 0}
    assert out["d"] == {"k": "rect", "fill": 1, "fillc": "#ff0000"}
    # with a solid shape the primary of several, the swatch titled "No fill"
    # takes a gradient shape's fill away, as before 62C; a colour still
    # colours the stop
    assert out["e"] == {"k": "rect", "fill": 0}
    assert [s["c"] for s in out["f"]["stops"]] \
        == ["#000000", "#ff0000", "#ffffff"]


def test_several_shapes_colour_their_first_stop():
    out = _run(
        "var selSet=[1,2],cur=0,selAnnot=1,gradSel={sig:'0:1',i:2};\n"
        "function gradStops(g){return g.stops;}\n"
        + lift_fn(_src(), "gradSelIdx") +
        "var g={grad:{stops:[{},{},{}]}};var out=[gradSelIdx(g)];\n"
        "selSet=[1];out.push(gradSelIdx(g));\n"
        "gradSel={sig:'0:2',i:2};out.push(gradSelIdx(g));\n"
        "gradSel={sig:'0:1',i:9};out.push(gradSelIdx(g));\n")
    assert out == [0, 2, 0, 2]


def test_an_undo_keeps_the_same_stop_selected():
    """An undo of a drag that took a stop past another
    puts the stops back in the old order, and the index gradSel kept named
    the stop the drag passed. The stop selected when those stops were last
    shown is selected again; a colour put back keeps the index."""
    out = _run(
        "var selSet=[1],cur=0,selAnnot=2,gradSel={sig:'',i:0},"
        "gradDragging=false;\n"
        "function gradStops(g){return g.stops;}\n"
        "function S(){return [].slice.call(arguments).map(function(p){"
        "return {o:p[0],c:p[1]};});}\n"
        + _lift("gradSelIdx", "gradSeenKey", "gradSeenNote", "gradFind")
        + lift_var(_src(), "gradSeen") +
        "\nvar a={grad:{stops:S([0,'g'],[0.5,'m'],[0.8,'k'])}},out=[];\n"
        # stop 2 selected and painted, then dragged past stop 3 (the block
        # follows the stop: index 2 after the sort)
        "gradSel={sig:'0:2',i:1};gradSeenNote(a);\n"
        # (the stops on the way are not kept: no undo lands on them)
        "gradDragging=true;a.grad.stops=S([0,'g'],[0.7,'m'],[0.8,'k']);\n"
        "gradSeenNote(a);gradDragging=false;\n"
        "a.grad.stops=S([0,'g'],[0.8,'k'],[0.95,'m']);gradSel.i=2;\n"
        "out.push(gradFind(a),gradSelIdx(a));gradSeenNote(a);\n"
        # Ctrl+Z: the old order back; the dragged stop is selected again
        "a.grad.stops=S([0,'g'],[0.5,'m'],[0.8,'k']);\n"
        "out.push(gradFind(a),gradSelIdx(a));gradSeenNote(a);\n"
        # Ctrl+Y: and forward again
        "a.grad.stops=S([0,'g'],[0.8,'k'],[0.95,'m']);\n"
        "out.push(gradFind(a),gradSelIdx(a));gradSeenNote(a);\n"
        # a colour put back by an undo stays on the same stop
        "a.grad.stops=S([0,'g'],[0.8,'k'],[0.95,'r']);gradSeenNote(a);\n"
        "a.grad.stops=S([0,'g'],[0.8,'k'],[0.95,'m']);\n"
        "out.push(gradFind(a),gradSelIdx(a),gradSeen.n);\n")
    assert out == [False, 2, True, 1, True, 2, False, 2, 3]


def test_a_transparent_stop_prefills_as_its_neighbour_at_no_opacity():
    """The old 'transparent' does not parse, and the
    picker started from opaque cyan; it starts from the stop beside it at
    no opacity, as the browser draws it."""
    out = _run(
        "var cur=0,selAnnot=0,cpNext=null,cpFor=null,sel=1;\n"
        "function tokVal(v){return v;}\n"
        "function gradSelIdx(a){return sel;}\n"
        "var A={k:'rect',fill:1,grad:{type:'linear',a:'#ff0000',"
        "b:'transparent'}};\n"
        "var pres={slides:[{annots:[A]}]};\n"
        "function annotByIdx(s,i){return s.annots[i];}\n"
        + _lift(*_COLOURS, "gradStops", "gradLerp", "cpCurrentFor") +
        "var out=[cpCurrentFor('fill')];sel=0;out.push(cpCurrentFor('fill'));\n"
        "A.grad={type:'linear',stops:[{o:0,c:'transparent'},"
        "{o:1,c:'#0000ff'}]};out.push(cpCurrentFor('fill'));\n")
    assert out == ["rgba(255, 0, 0, 0)", "#ff0000", "rgba(0, 0, 255, 0)"]


_CASES = [(a, ar) for a in (0, 30, 45, 60, 90, 135, 200, 300)
          for ar in (3, 1, 0.5, 1.7)]


def test_the_line_is_the_one_css_draws():
    """The colour as SVG draws it, on the screen: in the viewBox's units a
    gradient's colour is t = (P - P1).d / |d|^2, d = P2 - P1, and the
    viewBox (0..100 both ways) is stretched over a box ar wide and 1 high.
    So on the screen t climbs along (d.x / ar, d.y) -- which must be the
    angle -- and the box's corners must be t = 0 and 1, as CSS draws it.
    (the endpoints were at the angle, which leans the
    colour on a box that is not square: a 3:1 star's 30 came out at 79.)"""
    out = _run(_lift("gradLine") + "var out=" + json.dumps(_CASES)
               + ".map(function(p){return gradLine(p[0],p[1]);});\n")
    for (want, ar), g in zip(_CASES, out, strict=True):
        dx, dy = g["x2"] - g["x1"], g["y2"] - g["y1"]
        ang = math.degrees(math.atan2(dy, dx / ar)) % 360
        assert min(abs(ang - want), 360 - abs(ang - want)) < 1e-6, \
            (want, ar, ang, g)
        dd = dx * dx + dy * dy
        ts = [((cx - g["x1"]) * dx + (cy - g["y1"]) * dy) / dd
              for cx in (0, 100) for cy in (0, 100)]
        assert abs(min(ts)) < 1e-9 and abs(max(ts) - 1) < 1e-9, (want, ar, ts)
    # the square and the level cases are the plain lines they always were
    out = _run(_lift("gradLine") +
               "var out=[gradLine(45,1),gradLine(0,2),gradLine(90,0.5)];\n")
    for got, want in ((out[0], (0, 0, 100, 100)), (out[1], (0, 50, 100, 50)),
                      (out[2], (50, 0, 50, 100))):
        for k, v in zip(("x1", "y1", "x2", "y2"), want, strict=True):
            assert abs(got[k] - v) < 1e-9, (got, want)


def test_a_gradient_is_drawn_where_the_shape_draws_one():
    out = _run(
        lift_var(_src(), "SHAPE_OPEN") + "\n" + lift_var(_src(), "SHAPE_GLYPH")
        + "\nfunction lineIcon(s){return /^ic-/.test(String(s||''))?[1]:null;}\n"
        + _lift("gradDrawn") +
        "var out=['rect','star',undefined,'lbrace','exclaim','ic-pencil']"
        ".map(function(s){return gradDrawn({k:'rect',shape:s});});\n"
        "out.push(gradDrawn({k:'text'}));\n")
    assert out == [True, True, True, False, False, False, False]


# -- the editor, as text --------------------------------------------------------

def test_the_ids_and_the_doors_as_text():
    src = _src()
    assert "var gid='an-grad-'+(idx==null?'x':idx)+'-'+(gradIdSeq++);" in src
    assert "gel.setAttribute('gradientUnits','userSpaceOnUse');" \
        in lift_fn(src, "drawShapeSvg")
    # a shape with words in it has a shape's fill
    assert "if(mode==='fill'&&isShp(a)){ gradStopsBlock(menu); " \
        "shapeFillBlock(menu); }" in src
    assert "function gradDrawn(a){" in src
    assert "var GRAD_MAX=10;" in src
    assert "function gradStopsBlock(menu){" in src
    assert "function cpRefill(target){" in src
    # the menu stays open while a gradient's stop is being coloured
    i = src.index("var cpDoors={};")
    doors = src[i:src.index("$$('#et-fmt .sw:not(.swbg)", i)]
    assert "if(mode==='fill'&&gradPrimary())\n          cpDoors.fill.redraw(" \
        "rc?'.sw-rc[data-c=\"'+CSS.escape(rc.dataset.c)+'\"]':null);" in doors
    assert "cpDoors[target]={menu:menu,open:open,redraw:redraw};" in doors
    # the Fill menu's keys stop at the menu whatever is selected (review)
    assert "if(target==='fill') fxKeyGuard(menu);" in doors
    assert "cpDoors.fill.redraw();" in lift_fn(src, "cpApply")
    # every stop control stops its click before the menu's preview
    block = lift_fn(src, "gradStopsBlock")
    assert block.count("e.stopPropagation();") >= 4
    assert "fxKeyGuard(menu);" in block
    assert "fxOnSync(block," in block
    assert "pvEnd(false);cpArmed=false;" in block
    # the Position row is built in the menu, so it finds the menu
    assert block.index("menu.insertBefore(block,") \
        < block.index("fxRange(block,")
    assert "id:'fmt-grad-pos',label:'Position',stack:true," in block
    # chips keep the menu (data-fk) and Angle/Centre are sliders
    rows = lift_fn(src, "gradRows")
    assert "id:'fmt-grad-ang',label:'Angle',stack:true," in rows
    assert "'fmt-grad-cx'" in rows and "'fmt-grad-cy'" in rows
    assert "true,'dir-'+d[0]);" in rows and "true,'radial');" in rows
    assert "true,'pre-'+pr[0]));" in rows


def test_the_words_are_the_owners():
    src = _src()
    block = lift_fn(src, "gradStopsBlock")
    for w in ("'Gradient stops'", "'Select a single shape to edit gradient "
              "stops'", "'Add stop'", "'Remove stop'",
              "'A gradient holds at most ten stops'",
              "'A gradient needs at least two stops'",
              "'Remove the selected stop'",
              "'Add a stop halfway between the selected stop and '"
              "\n        +'the next stop (the stop before, when the selected "
              "stop is the last)'",
              "'Stop '+(ord.indexOf(i)+1)+' of '+n"):
        assert w in block, w
    assert "'Colour of gradient stop '" in src
    assert "'Any other colour for gradient stop '" in src
    assert "'Transparent stop'" in src
    deg = "\N{DEGREE SIGN}"
    assert (f"tip:'The direction the gradient runs: 0{deg} is left to "
            f"right, '\n          +'90{deg} top to bottom',") \
        in lift_fn(src, "gradRows")
    html = assets.deck_html()
    assert ('title="Fill: every colour, or none, a tint or a gradient, and '
            "a gradient's stops and angle\"") in html
    helptext = " ".join(assets.load("html/help.html").split())
    for w in ("<i>Style &rsaquo; Fill &#9662;</i> offers none",
              "A gradient's stops sit on a bar at the top of the menu: click "
              "the bar to add a stop, drag a stop to move the stop, and the "
              "colours under the bar colour the selected stop.",
              "A gradient holds up to ten stops, and a .pptx keeps every "
              "stop, the angle and the centre."):
        assert w in helptext, w


def test_the_writer_and_reader_as_text():
    pj = assets.load("js/pptx.js")
    body = lift_fn(pj, "gradFill")
    assert "'<a:path path=\"circle\"><a:fillToRect l=\"'" in body
    assert "'<a:lin ang=\"'" in pj
    from junoview.notebook import pptx_read
    rd = Path(pptx_read.__file__).read_text(encoding="utf-8")
    assert 'ctx.tally.add("gradpath")' in rd
    assert "round(ang - 90, 1)" not in rd
    assert 'or (grad["stops"][0]["c"][:7] if grad else "")' in rd


def test_the_css_is_under_its_banner():
    css = assets.deck_css()
    i = css.index("/* ---- Gradient stops ---- */")
    tail = css[i:]
    for rule in (".grad-bar{", ".grad-stop{", ".grad-stop:checked{",
                 ".grad-one{", ".sw-menu>.bx-block{min-width:0;}"):
        assert rule in tail, rule
