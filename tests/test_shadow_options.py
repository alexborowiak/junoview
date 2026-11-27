"""A shadow's blur, distance and angle, presets that keep the menu open and
the colour, and the shadow in .pptx as the page draws it.

The rows, the presets and the pressed state are driven in
test_shadow_options_in_a_browser.py; here the arithmetic is run as it ships
(lifted out of the deck, or through pptx.js and the reader) and the wiring
is pinned as text.
"""

from __future__ import annotations

import io
import json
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

# -- the Python mirror of the presets ---------------------------------------


def test_the_reader_knows_the_presets_the_deck_draws():
    import math

    from junoview.notebook.pptx_read import _SHADOW_PRESETS
    src = assets.deck_js()
    lit = lift_var(src, "SHADOWS")
    found = {m[0]: tuple(float(v) for v in m[1:]) for m in re.findall(
        r"(\w+):\{x:([-\d.]+),y:([-\d.]+),b:([-\d.]+),a:([-\d.]+)\}", lit)}
    assert set(found) == set(_SHADOW_PRESETS) == {"soft", "hard", "lift"}
    for name, (x, y, b, a) in found.items():
        ang = math.degrees(math.atan2(y, x)) % 360
        pa, pd, pb, pal = _SHADOW_PRESETS[name]
        assert abs(ang - pa) < 0.05, name
        assert abs(math.hypot(x, y) - pd) < 0.005, name
        assert abs(b - pb) < 1e-9 and abs(a - pal) < 1e-9, name
    from junoview.notebook.pptx_read import _SHADOW_TOL
    tol = lift_var(src, "SHADOW_TOL")
    ang, d, b, a = (f"{v:g}" for v in _SHADOW_TOL)
    assert tol == f"var SHADOW_TOL={{ang:{ang},d:{d},b:{b},a:{a}}};"


# -- the deck's half, run ---------------------------------------------------

def _run(script: str, extra: tuple[str, ...] = ()):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    lifted = shapes_js() + "\n".join(
        [lift_var(src, "SHADOWS"), lift_var(src, "SHADOWABLE"),
         lift_var(src, "SHADOW_TOL"), "var SW_REF_H=720;"]
        + [lift_fn(src, f) for f in ("shadowOf", "shadowNums", "shadowMatch",
                                      "shadowNorm", "shadowMirrors")
           + extra])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text("var TOK={'@accent':'#39a9c0'};\n"
                     "function tokVal(v){return TOK[v]||v;}\n"
                     "function out(v){console.log(JSON.stringify(v));}\n"
                     + lifted + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_what_the_canvas_mirrors():
    got = _run("""out([{k:'image'},{k:'image',crop:{l:1}},{k:'rect'},
      {k:'rect',shape:'rect'},{k:'rect',shape:'ellipse'},
      {k:'rect',shape:'star'},{k:'text'},{k:'cell'},{k:'video'},
      {k:'flip'},null].map(shadowMirrors));""")
    assert got == [True, False, False, False, False, True, False, False,
                   False, False, False]


def _items(cases: str):
    return _run("out((" + cases + ").map(function(c){var it={t:c[1]};"
                "pptxShadowItem(c[0],it);return it.shadow||null;}));",
                ("pptxShadowItem",))


def test_the_export_writes_the_direction_the_page_draws():
    got = _items("""[
      [{k:'rect',shadow:'hard'},'rect'],
      [{k:'rect',shadow:'hard',rot:90},'rect'],
      [{k:'image',shadow:'hard',flipH:1},'image'],
      [{k:'rect',shadow:'hard',flipH:1},'rect'],
      [{k:'rect',shape:'star',shadow:'hard',flipV:1},'rect'],
      [{k:'image',shadow:'hard',flipH:1,crop:{l:5}},'image'],
      [{k:'rect',shape:'star',shadow:'hard',flipH:1,rot:90},'rect'],
      [{k:'rect',shadow:{ang:30,d:4,b:2,a:0.5,c:'@accent'}},'rect'],
      [{k:'video',shadow:'soft'},'video'],
      [{k:'cell',shadow:'soft'},'table'],
      [{k:'arrow',shadow:'soft'},'rect'],
      [{k:'rect',shadow:{ang:30,d:4,b:2,a:0}},'rect'],
      [{k:'rect'},'rect']]""")
    u = 4 / 720
    hard, rot90, pic, css, star, crop, both, tok, clip, tbl, arrow, zero, \
        none = got

    def near(s, dx, dy):
        assert abs(s["dx"] - dx) < 1e-12 and abs(s["dy"] - dy) < 1e-12, s

    # an unrotated preset leaves exactly as it always did, black
    assert hard == {"dx": u, "dy": u, "blur": 0, "alpha": 0.55,
                    "color": "#000000"}
    near(rot90, -u, u)                        # turned with the object
    near(pic, -u, u)                          # a picture's own mirror
    near(css, u, u)                           # a box-shadow is not mirrored
    near(star, u, -u)                         # a drawn shape's is
    near(crop, u, u)                          # a cropped picture's is not
    near(both, -u, -u)                        # mirrored, then turned
    import math
    r = math.radians(30)
    near(tok, 4 * math.cos(r) / 720, 4 * math.sin(r) / 720)
    assert tok["color"] == "#39a9c0"          # the deck colour, resolved
    assert tok["blur"] == 2 / 720 and tok["alpha"] == 0.5
    assert clip == {"dx": 0, "dy": 3 / 720, "blur": 10 / 720, "alpha": 0.45,
                    "color": "#000000"}       # a clip's shadow leaves too
    assert tbl is None and arrow is None and zero is None and none is None


def _import(items: list[dict]) -> list[dict]:
    """pptAnnot as it ships, lifted the way test_pptx_import._to_pres
    lifts it, with the shadow model beside it (critique #1)."""
    from test_pptx_import import _FNS, _STUBS, _VARS
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    pre = (_STUBS + shapes_js() + "\n".join(lift_var(src, v) for v in _VARS
                              + ("SHADOWS", "SHADOWABLE", "SHADOW_TOL"))
           + "\n" + "\n".join(lift_fn(src, f) for f in _FNS + (
               "shadowNorm", "shadowNums", "shadowMatch")) + "\n")
    script = pre + ("const its=" + json.dumps(items) + ";\n"
                    "console.log(JSON.stringify(its.map(function(it){"
                    "return pptAnnot(it,[]);})));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_import_keeps_a_preset_and_a_shadow_s_own_numbers():
    box = {"t": "rect", "x": 5, "y": 5, "w": 20, "h": 20,
           "color": "#ff0000", "swPct": 0.2}
    own = {"ang": 45, "d": 5.66, "b": 2, "a": 0.5, "c": "#ff0000"}
    got = _import([{**box, "shadow": "soft"}, {**box, "shadow": own},
                   {**box, "shadow": "glow"},
                   {**box, "shadow": {"ang": 45, "d": 5.66, "b": 0,
                                      "a": 0.55}},
                   {"t": "line", "x1": 1, "y1": 1, "x2": 9, "y2": 9,
                    "shadow": "soft"}])
    assert got[0]["shadow"] == "soft"
    assert got[1]["shadow"] == own
    assert "shadow" not in got[2]
    assert got[3]["shadow"] == "hard"            # numbers of a preset
    assert "shadow" not in got[4]                # an arrow casts none


# -- the .pptx both ways ----------------------------------------------------

def _slide(data: bytes, n: int = 1) -> str:
    return zipfile.ZipFile(io.BytesIO(data)).read(
        f"ppt/slides/slide{n}.xml").decode("utf-8")


def _rezip(data: bytes, edit) -> bytes:
    src = zipfile.ZipFile(io.BytesIO(data))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for info in src.infolist():
            z.writestr(info.filename, edit(info.filename,
                                           src.read(info.filename)))
    return buf.getvalue()


def _png_uri() -> str:
    import base64

    import pptx_fixture
    return "data:image/png;base64," + base64.b64encode(
        pptx_fixture.png()).decode("ascii")


def _rect(**kw):
    return {"t": "rect", "x": 5, "y": 5, "w": 20, "h": 20,
            "color": "#ff0000", **kw}


def _need_js():
    if js_engine() is None:
        pytest.skip("no JS engine")


def test_a_coloured_shadow_goes_round_the_trip():
    _need_js()
    from junoview.notebook.pptx_read import read_pptx
    sh = {"dx": 4 / 720, "dy": 4 / 720, "blur": 2 / 720, "alpha": 0.5,
          "color": "#ff0000"}
    half = {**sh, "color": "#00ff0080"}
    # A4 landscape: written at its own size (a 16:9 page is written at
    # PowerPoint's 190.5 mm while the writer scales by the deck's 191 mm,
    # so there every size, words included, comes back 0.26% larger)
    spec = {"title": "t", "widthMm": 297, "heightMm": 210, "slides": [
        {"items": [_rect(shadow=sh), _rect(x=40, shadow=half),
                   _rect(x=70, shadow={**sh, "color": "#000000",
                                       "dx": 0, "dy": 3 / 720,
                                       "blur": 10 / 720,
                                       "alpha": 0.45})]}]}
    data, _ = build_pptx(spec)
    xml = _slide(data)
    assert xml.count("<a:outerShdw ") == 3
    assert '<a:srgbClr val="FF0000"><a:alpha val="50000"/>' in xml
    assert xml.count('rotWithShape="0"') == 3
    # a colour's own opacity multiplies the shadow's: 0.5 x 128/255
    assert '<a:srgbClr val="00FF00"><a:alpha val="25098"/>' in xml
    # black is written exactly as it always was
    assert '<a:srgbClr val="000000"><a:alpha val="45000"/>' in xml
    items = read_pptx(data, "c.pptx")["spec"]["slides"][0]["items"]
    assert items[0]["shadow"] == {"ang": 45.0, "d": 5.66, "b": 2.0,
                                  "a": 0.5, "c": "#ff0000"}
    assert items[1]["shadow"]["c"] == "#00ff00"
    assert items[1]["shadow"]["a"] == 0.25
    assert items[2]["shadow"] == "soft"
    # on a 16:9 page, within that 0.26%, and a preset is still a preset
    spec.update(widthMm=339, heightMm=191)
    items = read_pptx(build_pptx(spec)[0], "w.pptx")["spec"]["slides"][0][
        "items"]
    got = items[0]["shadow"]
    assert got["ang"] == 45.0 and got["c"] == "#ff0000" and got["a"] == 0.5
    assert abs(got["d"] - 5.66) <= 0.02 and abs(got["b"] - 2.0) <= 0.02
    assert items[2]["shadow"] == "soft"


def test_the_presets_keep_their_names_on_a_poster():
    """The poster trap: the old reader judged by points while the writer
    scales by the page, so soft read back as lifted on an A0 poster."""
    _need_js()
    from junoview.notebook.pptx_read import read_pptx
    sh = {"soft": {"dx": 0, "dy": 3 / 720, "blur": 10 / 720, "alpha": 0.45},
          "hard": {"dx": 4 / 720, "dy": 4 / 720, "blur": 0, "alpha": 0.55},
          "lift": {"dx": 0, "dy": 9 / 720, "blur": 20 / 720, "alpha": 0.42}}
    spec = {"title": "t", "widthMm": 841, "heightMm": 1189, "slides": [
        {"items": [_rect(shadow=sh["soft"]), _rect(x=30, shadow=sh["hard"]),
                   _rect(x=60, shadow=sh["lift"])]}]}
    data, _ = build_pptx(spec)
    items = read_pptx(data, "a0.pptx")["spec"]["slides"][0]["items"]
    assert [i.get("shadow") for i in items] == ["soft", "hard", "lift"]


@pytest.mark.parametrize("mm", [(339, 191), (254, 190), (338, 190),
                                (254, 190.5), (297, 210)])
def test_the_presets_keep_their_names_on_the_editor_s_own_pages(mm):
    """Review of 62B: pptx.js writes the editor's 16:9 (339x191 mm) and
    4:3 (254x190 mm) pages at PowerPoint's 190.5 mm but scales a shadow by
    the deck's own height, so Lifted's blur of 20 came back 20.05 -- a
    hair outside SHADOW_TOL -- and Lifted arrived as numbers with no
    preset pressed. The reader allows a millimetre's share on that page;
    the import keeps the name it is given."""
    _need_js()
    from junoview.notebook.pptx_read import read_pptx
    sh = {"soft": {"dx": 0, "dy": 3 / 720, "blur": 10 / 720, "alpha": 0.45},
          "hard": {"dx": 4 / 720, "dy": 4 / 720, "blur": 0, "alpha": 0.55},
          "lift": {"dx": 0, "dy": 9 / 720, "blur": 20 / 720, "alpha": 0.42}}
    spec = {"title": "t", "widthMm": mm[0], "heightMm": mm[1], "slides": [
        {"items": [_rect(shadow=sh["soft"]), _rect(x=30, shadow=sh["hard"]),
                   _rect(x=60, shadow=sh["lift"])]}]}
    items = read_pptx(build_pptx(spec)[0], "p.pptx")["spec"]["slides"][0][
        "items"]
    assert [i.get("shadow") for i in items] == ["soft", "hard", "lift"]
    assert [a.get("shadow") for a in _import(items)] == [
        "soft", "hard", "lift"]


def test_only_powerpoint_s_page_height_allows_the_millimetre():
    """The allowance is for the page pptx.js snaps to; elsewhere a
    preset's numbers are matched within SHADOW_TOL, as the deck does."""
    from junoview.notebook.pptx_read import ET, _Ctx, _shadow_of

    class _T:
        colors: dict = {}

    def read(hpt, blur_pt, dist_pt):
        ctx = _Ctx.__new__(_Ctx)
        ctx.hpt = hpt
        ctx.clrmap = {}
        ctx.theme = _T()
        sh = ET.fromstring(
            '<a:outerShdw xmlns:a="http://schemas.openxmlformats.org/'
            f'drawingml/2006/main" blurRad="{round(blur_pt * 12700)}" '
            f'dist="{round(dist_pt * 12700)}" dir="5400000" algn="tl" '
            'rotWithShape="0"><a:srgbClr val="000000"><a:alpha '
            'val="42000"/></a:srgbClr></a:outerShdw>')
        return _shadow_of(ctx, sh, {"t": "rect", "shape": "rect"})
    # Lifted as the writer puts it on the editor's 191 mm page: 20.05, 9.02
    k = 191 / 190.5
    assert read(540.0, 20 * 0.75 * k, 9 * 0.75 * k) == "lift"
    # 0.4% over: still Lifted on PowerPoint's page (a page 191.5 mm tall
    # is written there too), a custom shadow on an A4 page, which is
    # written at its own height, so nothing drifts there
    k = 1.004
    assert read(540.0, 20 * 0.75 * k, 9 * 0.75 * k) == "lift"
    hpt = 297 * 72 / 25.4
    got = read(hpt, 20 * k * hpt / 720, 9 * k * hpt / 720)
    assert got == {"ang": 90.0, "d": 9.04, "b": 20.08, "a": 0.42}
    # exactly at SHADOW_TOL is still the preset (20.05 - 20 in floats)
    assert read(hpt, 20.05 * hpt / 720, 9 * hpt / 720) == "lift"


def test_a_picture_is_cropped_for_the_shadow_as_the_import_crops_it():
    """Review of 62B: the reader keeps any non-zero srcRect, negatives
    (a picture placed out past its frame) included, but pptAnnot crops
    only by a side that cuts in. A flipped picture with only negative
    values is uncropped on the canvas, which mirrors its shadow, so the
    reader must undo that mirror too."""
    _need_js()
    from junoview.notebook.pptx_read import (
        ET,
        _Ctx,
        _shadow_crops,
        _shadow_mirrors,
        _shadow_of,
    )
    crops = [None, {"l": 5, "t": 0, "r": 0, "b": 0},
             {"l": -5, "t": 0, "r": -5, "b": 0},
             {"l": -3, "t": 2, "r": 0, "b": 0},
             {"l": 60, "t": 0, "r": 50, "b": 0},
             {"l": 0, "t": 0, "r": 0, "b": 0}]
    pics = [{"t": "image", "x": 10, "y": 10, "w": 20, "h": 20,
             "src": _png_uri(), **({"crop": c} if c else {})} for c in crops]
    annots = _import(pics)
    assert [_shadow_crops(p) for p in pics] == [
        "crop" in a for a in annots] == [False, True, False, True, False,
                                         False]
    assert [_shadow_mirrors(p) for p in pics] == [
        True, False, True, False, True, True]

    class _T:
        colors: dict = {}
    ctx = _Ctx.__new__(_Ctx)
    ctx.hpt = 540.0
    ctx.clrmap = {}
    ctx.theme = _T()
    sh = ET.fromstring(
        '<a:outerShdw xmlns:a="http://schemas.openxmlformats.org/'
        'drawingml/2006/main" blurRad="25400" dist="50800" dir="8100000" '
        'algn="tl" rotWithShape="0"><a:srgbClr val="FF0000"><a:alpha '
        'val="50000"/></a:srgbClr></a:outerShdw>')
    out = {"t": "image", "flipH": 1, "crop": crops[2]}
    assert _shadow_of(ctx, sh, out)["ang"] == 45.0      # 180 - 135
    cut = {"t": "image", "flipH": 1, "crop": crops[1]}
    assert _shadow_of(ctx, sh, cut)["ang"] == 135.0     # drawn on the box


def test_a_clip_s_shadow_leaves():
    _need_js()
    png = _png_uri()
    clip = "data:video/mp4;base64,AAAAIGZ0eXBpc29tAAACAGlzb21pc28y"
    spec = {"title": "t", "widthMm": 339, "heightMm": 191, "slides": [
        {"items": [{"t": "video", "x": 10, "y": 10, "w": 30, "h": 20,
                    "src": clip, "poster": png, "mime": "video/mp4",
                    "shadow": {"dx": 0, "dy": 3 / 720, "blur": 10 / 720,
                               "alpha": 0.45}},
                   {"t": "video", "x": 50, "y": 10, "w": 30, "h": 20,
                    "src": clip, "poster": png, "mime": "video/mp4"}]}]}
    data, out = build_pptx(spec)
    xml = _slide(data)
    pics = re.findall(r"<p:pic>.*?</p:pic>", xml, re.S)
    assert len(pics) == 2 and out.get("skipped", 0) == 0
    assert pics[0].count("<a:outerShdw ") == 1
    # in spPr, after the geometry, where the schema wants the effects
    assert re.search(r'</a:prstGeom><a:effectLst><a:outerShdw [^>]*>'
                     r'.*?</a:effectLst></p:spPr>', pics[0], re.S)
    assert "outerShdw" not in pics[1]


def test_a_direction_in_the_slide_s_frame_is_undone_on_the_way_in():
    """Hand-made: PowerPoint (or anyone) writes rotWithShape="0" with the
    direction as seen on the slide; the reader takes off the object's turn,
    then the mirror the canvas would add."""
    _need_js()
    from junoview.notebook.pptx_read import read_pptx
    own = {"dx": 4 / 720, "dy": 4 / 720, "blur": 2 / 720, "alpha": 0.5,
           "color": "#ff0000"}
    spec = {"title": "t", "widthMm": 339, "heightMm": 191, "slides": [
        {"items": [_rect(shape="star", rot=30, shadow=own),
                   {"t": "image", "x": 40, "y": 10, "w": 20, "h": 20,
                    "src": _png_uri(), "flipH": 1, "shadow": own},
                   _rect(x=70, rot=30, shadow=own)]}]}
    data, _ = build_pptx(spec)
    dirs = iter(["4500000", "8100000", "4500000"])

    def edit(name, body):
        if name != "ppt/slides/slide1.xml":
            return body
        s = body.decode("utf-8")
        s = re.sub(r'dir="\d+"', lambda m: f'dir="{next(dirs)}"', s)
        # the last one says the shadow turns with the shape
        i = s.rindex('rotWithShape="0"')
        s = s[:i] + 'rotWithShape="1"' + s[i + len('rotWithShape="0"'):]
        return s.encode("utf-8")
    items = read_pptx(_rezip(data, edit), "h.pptx")["spec"]["slides"][0][
        "items"]
    star, pic, turned = items
    assert star["rot"] == 30 and star["shape"] == "star5"
    assert star["shadow"]["ang"] == 45.0          # 75 - 30
    assert pic["flipH"] == 1 and pic["shadow"]["ang"] == 45.0   # 180 - 135
    assert turned["shadow"]["ang"] == 75.0        # turns with the shape


def test_a_rotated_flipped_shadow_comes_back_as_it_went():
    """What the deck writes for a turned, mirrored star reads back as the
    star's own numbers (the writer and the reader are one pair)."""
    _need_js()
    from junoview.notebook.pptx_read import read_pptx
    shs = _items("""[
      [{k:'rect',shape:'star',shadow:{ang:20,d:6,b:3,a:0.6,c:'#123456'},
        flipH:1,flipV:1,rot:30},'rect'],
      [{k:'image',shadow:{ang:200,d:6,b:3,a:0.6},flipH:1,rot:-75},'image'],
      [{k:'rect',shadow:{ang:110,d:6,b:3,a:0.6},flipV:1,rot:15},'rect']]""")
    spec = {"title": "t", "widthMm": 297, "heightMm": 210, "slides": [
        {"items": [_rect(shape="star", flipH=1, flipV=1, rot=30,
                         shadow=shs[0]),
                   {"t": "image", "x": 40, "y": 10, "w": 20, "h": 20,
                    "src": _png_uri(), "flipH": 1, "rot": -75,
                    "shadow": shs[1]},
                   _rect(x=70, flipV=1, rot=15, shadow=shs[2])]}]}
    data, _ = build_pptx(spec)
    items = read_pptx(data, "r.pptx")["spec"]["slides"][0]["items"]
    assert items[0]["shadow"] == {"ang": 20.0, "d": 6.0, "b": 3.0, "a": 0.6,
                                  "c": "#123456"}
    assert items[1]["shadow"] == {"ang": 200.0, "d": 6.0, "b": 3.0,
                                  "a": 0.6}
    assert items[2]["shadow"] == {"ang": 110.0, "d": 6.0, "b": 3.0,
                                  "a": 0.6}


def test_an_offset_bottom_right_shadow_keeps_its_look():
    """PowerPoint's "Offset: Bottom Right" (4 pt blur, 3 pt away at 45
    degrees, black at 40%) is no preset: it arrives as its own numbers,
    not as "soft"."""
    from junoview.notebook.pptx_read import ET, _Ctx, _shadow_of

    class _T:
        colors: dict = {}
    ctx = _Ctx.__new__(_Ctx)
    ctx.hpt = 540.0
    ctx.clrmap = {}
    ctx.theme = _T()
    sh = ET.fromstring(
        '<a:outerShdw xmlns:a="http://schemas.openxmlformats.org/'
        'drawingml/2006/main" blurRad="50800" dist="38100" dir="2700000" '
        'algn="tl" rotWithShape="0"><a:prstClr val="black"><a:alpha '
        'val="40000"/></a:prstClr></a:outerShdw>')
    got = _shadow_of(ctx, sh, {"t": "rect", "shape": "rect"})
    assert got == {"ang": 45.0, "d": 4.0, "b": 5.33, "a": 0.4}


# -- the wiring, as text ----------------------------------------------------

def test_a_preset_keeps_the_menu_open_and_the_colour():
    img = assets.load("js/deck/45-images.js")
    assert "function wireFloatDropdown(wrapId,btnId,menuId,opts,attr," \
        "onPick,iconFn,keep){" in img
    wf = lift_fn(img, "wireFloatDropdown")
    assert "if(keep){" in wf
    assert "overlayHide(menu);   /* through the overlay owner */" in wf
    cap = assets.load("js/deck/40-captions-and-components.js")
    call = cap[cap.index("wireFloatDropdown('fmt-shdwrap','fmt-shd',"):]
    call = call[:call.index("function shadowOptsBuild(menu){")]
    assert "if(v==='none'){delete a.shadow;return;}" in call
    assert "var c=shadowNums(a).c;" in call
    assert "if(c){var o=shadowNums({shadow:v});o.c=c;" \
        "a.shadow=shadowNorm(o);}" in call
    assert "},true);" in call
    # no other menu keeps itself open
    assert cap.count("},true);\n  /* ---- Shadow options ----") \
        == 1


def test_the_pressed_row_follows_the_numbers():
    sel = assets.load("js/deck/25-selecting.js")
    assert "var shNow=!shV?'none':typeof shV==='string'?shV" in sel
    assert ":(shadowMatch(shadowNums({shadow:shV}))||'custom');" in sel


def test_the_rows_follow_opacity_in_order():
    build = lift_fn(assets.load("js/deck/40-captions-and-components.js"),
                    "shadowOptsBuild")
    at = [build.index(f"fxRange(block,{{id:'fmt-shd-{k}',")
          for k in ("op", "blur", "dist", "ang")]
    assert at == sorted(at)
    for line in ("label:'Blur',aria:'Shadow blur',",
                 "label:'Distance',aria:'Shadow distance',",
                 "label:'Angle',aria:'Shadow angle',",
                 "min:0,max:100,step:0.5,unit:'pt',words:'points',digits:2,",
                 "min:0,max:359,step:1,unit:'\\u00b0',words:'degrees',",
                 "shadowSet('b',v,commit);", "shadowSet('d',v,commit);",
                 "shadowSet('ang',v,commit);",
                 "return pagePt(pageOf(pres.slides[cur]))/SW_REF_H;"):
        assert line in build, line
    # the words, exactly (Appendix A)
    for tip in ("How soft the shadow\\u2019s edge is, in points on this "
                "page: 0 is '\n        +'a hard edge",
                "How far the shadow falls from the object, in points on "
                "this page",
                "The direction the shadow falls: 0\\u00b0 to the right, "
                "90\\u00b0 '\n        +'straight down"):
        assert tip in build, tip


def test_the_door_and_the_help_say_what_is_inside():
    html = assets.load("html/deck.html")
    i = html.index('id="fmt-shd"')
    door = html[i:html.index("</button>", i)]
    assert re.sub(r"\s+", " ", door).count(
        "A shadow under what is selected: none, soft, hard or lifted, and "
        "the shadow&rsquo;s colour, opacity, blur, distance and angle") == 1
    help_ = assets.load("html/help.html")
    item = help_[help_.index("<li><b>Shadow.</b>"):]
    item = re.sub(r"\s+", " ", item[:item.index("</li>")])
    assert "<b>Shadow options</b> set the shadow's colour" in item
    assert "blur and distance are in points on this page" in item
    assert "picking soft, hard or lifted keeps the shadow's colour" in item
    assert "colour and angle included" in item
    for word in (" it ", " its ", " them ", " here"):
        assert word not in item, word


def test_the_pptx_writer_and_reader_carry_the_slide_s_frame():
    js = assets.load("js/deck/60-saving-and-export.js")
    sh = lift_fn(js, "pptxShadowItem")
    assert "if(shadowMirrors(a)){if(a.flipH) x=-x; if(a.flipV) y=-y;}" in sh
    assert "color:shp.c?(tokVal(shp.c)||'#000000'):'#000000'" in sh
    px = assets.load("js/pptx.js")
    # a text run's shadow is written by the same functions
    sx = lift_fn(px, "shadowXml") + lift_fn(px, "outerShdw")
    assert "hex(s.color, '000000')" in sx
    assert "Math.round(s.alpha * alphaOf(s.color) * 100000)" in sx
    assert "' rotWithShape=\"0\">" in sx
    assert "shadowXml(item, page)" in lift_fn(px, "mediaShape")
    imp = assets.load("js/deck/62-pptx-import.js")
    assert "if(it.shadow&&SHADOWABLE[a.k]){var sv=shadowNorm(it.shadow);" \
        "if(sv) a.shadow=sv;}" in imp
    from junoview.notebook import pptx_read
    assert not hasattr(pptx_read, "_shadow_preset")
