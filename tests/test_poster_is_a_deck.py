"""Every slide has a page, and a poster is a deck (the browser half is
test_poster_is_a_deck_in_a_browser)."""

from __future__ import annotations

import json
import subprocess

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook.presentations import as_presentations


def _run(tmp_path, code):
    engine = js_engine()
    if engine is None:
        pytest.skip("JavaScript engine unavailable")
    cmd, env = engine
    script = tmp_path / "check.js"
    script.write_text(code, encoding="utf-8")
    done = subprocess.run(cmd + [str(script)], env=env, capture_output=True,
                          text=True, encoding="utf-8", timeout=30)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def _pages():
    js = assets.load("js/deck/00-page.js")
    return ("var pres=null,cur=0,PAGE_PRESETS=["
            "{id:'16x9',aw:16,ah:9,mm:[339,191]},"
            "{id:'a1p',aw:594,ah:841,mm:[594,841],poster:1},"
            "{id:'a1l',aw:841,ah:594,mm:[841,594],poster:1},"
            "{id:'a0p',aw:841,ah:1189,mm:[841,1189],poster:1}];\n"
            + "\n".join(lift_fn(js, n) for n in (
                "pageOwn", "pageById", "pageOf", "pageScope", "pageScopeSet",
                "pageSet"))
            + "\nvar pageScopeOf=null,pageScopeIs='';"
            "var PAGE_OWN={},PAGE_OWN_MIN=25,PAGE_OWN_MAX=1422;\n")


def _deck(page, *own):
    return json.dumps({"page": page, "slides": [
        ({"page": p} if p else {}) for p in own]})


def _go(tmp_path, deck, at, scope, size):
    return _run(tmp_path, _pages() + f"""
pres={deck};cur={at};
if({json.dumps(scope)}) pageScopeSet({json.dumps(scope)});
pageSet({json.dumps(size)});
console.log(JSON.stringify({{deck:pres.page||null,
  own:pres.slides.map(function(s){{return s.page||null;}}),
  worn:pres.slides.map(function(s){{return pageOf(s).id;}})}}));""")


def test_a_slide_takes_a_size_of_its_own(tmp_path):
    got = _go(tmp_path, _deck("a0p", None, None, None), 1, "slide", "a1l")
    assert got == {"deck": "a0p", "own": [None, "a1l", None],
                   "worn": ["a0p", "a1l", "a0p"]}


def test_a_size_back_at_the_decks_stores_nothing(tmp_path):
    got = _go(tmp_path, _deck("a0p", None, "a1l", "a1p"), 1, "slide", "a0p")
    assert got == {"deck": "a0p", "own": [None, None, "a1p"],
                   "worn": ["a0p", "a0p", "a1p"]}


def test_a_size_every_slide_has_is_the_decks(tmp_path):
    got = _go(tmp_path, _deck("a0p", "a1l", None), 1, "slide", "a1l")
    assert got == {"deck": "a1l", "own": [None, None], "worn": ["a1l", "a1l"]}


def test_every_slide_clears_what_they_had(tmp_path):
    got = _go(tmp_path, _deck("a0p", "a1l", None, "a1p"), 0, "all", "16x9")
    assert got == {"deck": None, "own": [None, None, None],
                   "worn": ["16x9", "16x9", "16x9"]}


def test_one_slide_is_the_whole_deck(tmp_path):
    got = _go(tmp_path, _deck("a0p", None), 0, "slide", "a1p")
    assert got == {"deck": "a1p", "own": [None], "worn": ["a1p"]}


def test_a_deck_starts_on_every_slide_and_a_poster_on_this_one(tmp_path):
    got = _run(tmp_path, _pages() + """
var out=[];
pres={slides:[{},{}]};out.push(pageScope());
pres={page:'a0p',slides:[{},{}]};out.push(pageScope());
pres={slides:[{},{page:'a0p'}]};out.push(pageScope());
pageScopeSet('all');out.push(pageScope());
pres={page:'a0p',slides:[{}]};out.push(pageScope());
console.log(JSON.stringify(out));""")
    assert got == ["all", "slide", "slide", "all", "slide"]


def test_the_folded_size_button_names_the_size_alone(tmp_path):
    got = _run(tmp_path, lift_fn(assets.load("js/deck/00-page.js"),
                                 "pageShort") + """
console.log(JSON.stringify(['Poster A0 portrait','Slides 16:9','Own size']
  .map(function(l){return pageShort({label:l});})));""")
    assert got == ["A0 portrait", "16:9", "Own size"]


def test_a_pptx_fits_a_slide_of_another_size_unstretched(tmp_path):
    src = assets.load("js/pptx.js")
    got = _run(tmp_path, "var EMU_PER_MM=36000;\n" + lift_fn(src, "fitPage")
               + """
var file={wEmu:841*36000,hEmu:1189*36000,hPt:3370};
var f=fitPage(file,[841,594]);
console.log(JSON.stringify({same:fitPage(file,null)===file,w:f.wEmu,h:f.hEmu,
  ox:f.ox,oy:f.oy,hPt:Math.round(f.hPt)}));""")
    assert got == {"same": True, "w": 841 * 36000, "h": 594 * 36000, "ox": 0,
                   "oy": (1189 - 594) * 36000 // 2, "hPt": 1684}


def test_pptx_shapes_land_inside_the_fitted_page():
    src = assets.load("js/pptx.js")
    assert "(page.ox || 0)" in lift_fn(src, "xfrm")
    assert "page.ox || 0" in lift_fn(src, "lineShape")
    assert "(page.ox || 0)" in lift_fn(src, "tableShape")


def test_the_size_survives_the_project_save():
    out = as_presentations([{"name": "n", "page": "a0p", "slides": [
        {"layout": "blank", "page": "a1l", "annots": []},
        {"layout": "blank", "annots": []}]}])
    assert out[0]["page"] == "a0p"
    assert out[0]["slides"][0]["page"] == "a1l"
    assert "page" not in out[0]["slides"][1]


def test_only_the_layouts_know_a_poster_from_a_deck():
    """What is left of poster mode: which layouts a page is offered, the
    print checks, and where the file is listed. Everything else is one
    editor."""
    deck = assets.deck_js()
    for gone in ("New version':'New slide", "showVerpane", "filmToPane",
                 "nextVersionName", "outputNote", "applyPage._poster",
                 "A poster has no clicks", "Posters have no parts"):
        assert gone not in deck, gone
    assert 'id="verpane"' not in assets.deck_html()
    assert ".verpane" not in assets.deck_css()


def test_focus_never_moves_the_view():
    """focus() scrolls what it focuses to the middle of the view: the
    jump on clicking into a box."""
    deck = assets.deck_js()
    for bit in ("el.focus({preventScroll:true});",
                "tx.focus({preventScroll:true});",
                "ed.focus({preventScroll:true});"):
        assert bit in deck, bit


def test_a_repaint_keeps_the_view_and_a_new_slide_starts_at_the_top():
    fn = lift_fn(assets.load("js/deck/15-annotations.js"), "renderSlide")
    assert "var sameSlide=stage._shows===pres&&stage._showsAt===cur;" in fn
    assert ("    if(mode==='edit'&&sameSlide){\n"
            "      stage.scrollTop=svTop;stage.scrollLeft=svLeft;\n"
            "    } else stage.scrollTop=0;") in fn


def test_a_pptx_of_two_sizes_has_one_page_and_both_shapes():
    from io import BytesIO
    from zipfile import ZipFile

    from helpers_js import build_pptx
    rect = {"t": "rect", "x": 0, "y": 0, "w": 100, "h": 100, "color": "#000000"}
    raw, _ = build_pptx({"title": "t", "widthMm": 841, "heightMm": 1189,
                         "slides": [
        {"bg": "#ffffff", "items": [dict(rect)]},
        {"bg": "#ffffff", "pageMm": [841, 594], "items": [dict(rect)]}]})
    z = ZipFile(BytesIO(raw))
    assert f'<p:sldSz cx="{841 * 36000}" cy="{1189 * 36000}"' in z.read(
        "ppt/presentation.xml").decode()
    one = z.read("ppt/slides/slide1.xml").decode()
    two = z.read("ppt/slides/slide2.xml").decode()
    assert f'<a:off x="0" y="0"/><a:ext cx="{841 * 36000}" ' \
           f'cy="{1189 * 36000}"/>' in one
    assert f'<a:off x="0" y="{(1189 - 594) * 18000}"/><a:ext ' \
           f'cx="{841 * 36000}" cy="{594 * 36000}"/>' in two
