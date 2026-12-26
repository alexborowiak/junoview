# ruff: noqa: F811
"""Zoom, lines, fill and clones, driven with a real mouse and keyboard.

Zooming on a large page size such as A1 keeps the view in place; holding
Ctrl makes a line flat or vertical; lines connect when their ends meet;
zoom steps are 0.1 below 2; a shape's fill has the full colours menu;
cloning has all the same options as matching; and a text box can be taller
than its text.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_poster_is_a_deck_in_a_browser import (  # noqa: F401
    _slide,
    _text,
    _view,
    open_poster,
)


def _layer(pg):
    return pg.evaluate(
        "(()=>{const r=document.querySelector('.annot-layer')"
        ".getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()")


def _at(pg, x, y):
    lx, ly, w, h = _layer(pg)
    return lx + w * x / 100, ly + h * y / 100


def _annots(pg):
    return pg.evaluate("SemApp.deckAnnots()")


def _tool(pg, tool):
    pg.evaluate(
        f"document.querySelector('[data-tool=\"{tool}\"]').click()")
    pg.wait_for_timeout(100)


def _drag(pg, a, b):
    pg.mouse.move(a[0], a[1])
    pg.mouse.down()
    pg.mouse.move((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, steps=3)
    pg.mouse.move(b[0], b[1], steps=3)
    pg.mouse.up()
    pg.wait_for_timeout(250)


def _line(pg, x1, y1, x2, y2, ctrl=False):
    _tool(pg, "line")
    if ctrl:
        pg.keyboard.down("Control")
    _drag(pg, _at(pg, x1, y1), _at(pg, x2, y2))
    if ctrl:
        pg.keyboard.up("Control")
    return _annots(pg)[-1]


def _settle(pg):
    pg.wait_for_timeout(450)


# ---- Zoom ----------------------------------------------------------------

def _spot(pg, x, y):
    """Which point of the slide is under the pointer, in percent."""
    lx, ly, w, h = _layer(pg)
    return (x - lx) / w * 100, (y - ly) / h * 100


@pytest.mark.parametrize("scroll_view", [False, True])
def test_the_wheel_holds_what_is_under_the_pointer(open_poster, scroll_view):
    pg = open_poster([_slide(), _slide()], page="a1p")
    if scroll_view:
        pg.evaluate("document.getElementById('vw-scroll').click()")
        pg.wait_for_timeout(600)
    # wide enough to scroll both ways: a page narrower than the view is
    # centred, and has nowhere to go to hold the point
    for _ in range(6):
        pg.click("#zoom-in")
        _settle(pg)
    pg.evaluate("(()=>{const s=document.querySelector('.deck-stage');"
                "s.scrollTop+=s.querySelector('.slide')"
                ".getBoundingClientRect().height*0.5;})()")
    _settle(pg)
    top = _view(pg)[1]
    assert top > 100
    x, y = 700, 450
    pg.mouse.move(x, y)
    before = _spot(pg, x, y)
    pg.keyboard.down("Control")
    for _ in range(3):
        pg.mouse.wheel(0, -100)
        pg.wait_for_timeout(60)
    pg.keyboard.up("Control")
    _settle(pg)
    after = _spot(pg, x, y)
    assert _view(pg)[1] > top, "the view went back to the top"
    assert after[0] == pytest.approx(before[0], abs=0.4)
    assert after[1] == pytest.approx(before[1], abs=0.4)


def test_a_wheel_click_is_a_gentle_step_in_several_frames(open_poster):
    pg = open_poster([_slide()], page="a1p")
    pg.evaluate(
        "(()=>{window.__w=[];const f=()=>{window.__w.push(document"
        ".querySelector('.deck-stage .slide').getBoundingClientRect().width);"
        "if(window.__w.length<40) requestAnimationFrame(f);};"
        "requestAnimationFrame(f);})()")
    pg.mouse.move(700, 450)
    pg.keyboard.down("Control")
    pg.mouse.wheel(0, -100)
    pg.keyboard.up("Control")
    pg.wait_for_timeout(900)
    w = pg.evaluate("window.__w")
    sizes = sorted(set(round(v, 1) for v in w))
    assert len(sizes) >= 4, "the step landed all at once"
    ratio = max(b / a for a, b in zip(sizes, sizes[1:], strict=False))
    assert ratio < 1.08
    assert sizes[-1] / sizes[0] < 1.2


def test_the_zoom_button_holds_the_middle_of_the_view(open_poster):
    pg = open_poster([_slide()], page="a1p")
    for _ in range(4):
        pg.click("#zoom-in")
        _settle(pg)
    b = pg.evaluate("(()=>{const r=document.querySelector('.deck-stage')"
                    ".getBoundingClientRect();return [r.x+r.width/2,"
                    "r.y+r.height/2]})()")
    pg.evaluate("document.querySelector('.deck-stage').scrollTop+=200")
    _settle(pg)
    before = _spot(pg, b[0], b[1])
    pg.click("#zoom-in")
    _settle(pg)
    after = _spot(pg, b[0], b[1])
    assert after[1] == pytest.approx(before[1], abs=0.4)


# ---- Lines ---------------------------------------------------------------

def test_ctrl_makes_a_line_flat_upright_or_45(open_poster):
    pg = open_poster([{"layout": "blank", "annots": [
        _text(80, 80, "Words")]}], page="16x9")
    a = _line(pg, 20, 20, 60, 23, ctrl=True)
    assert a["y2"] == pytest.approx(a["y1"], abs=0.01)
    a = _line(pg, 30, 30, 32, 70, ctrl=True)
    assert a["x2"] == pytest.approx(a["x1"], abs=0.01)
    a = _line(pg, 40, 40, 50, 58, ctrl=True)
    # 45 degrees in millimetres, on a page wider than it is tall
    assert (a["x2"] - a["x1"]) * 339 == pytest.approx(
        (a["y2"] - a["y1"]) * 191, rel=0.01)
    a = _line(pg, 60, 60, 80, 63)
    assert a["y2"] != pytest.approx(a["y1"], abs=0.5), "no Ctrl, no snap"


def test_ctrl_on_an_end_levels_the_line(open_poster):
    pg = open_poster([{"layout": "blank", "annots": [
        {"k": "arrow", "x1": 20, "y1": 20, "x2": 60, "y2": 26, "nohead": 1},
        _text(80, 80, "Words")]}], page="16x9")
    pg.mouse.click(*_at(pg, 40, 23))
    pg.wait_for_timeout(250)
    pg.keyboard.down("Control")
    _drag(pg, _at(pg, 60, 26), _at(pg, 70, 27))
    pg.keyboard.up("Control")
    a = _annots(pg)[0]
    assert a["y2"] == pytest.approx(a["y1"], abs=0.01)


def test_two_line_ends_join_and_stay_joined(open_poster):
    pg = open_poster([{"layout": "blank", "annots": [
        {"k": "arrow", "x1": 20, "y1": 20, "x2": 50, "y2": 40, "nohead": 1},
        _text(80, 80, "Words")]}], page="16x9")
    # drawn from a point just off the first line's end
    a = _line(pg, 50.4, 40.3, 80, 20)
    assert a["c1"] == {"i": 0, "end": "2"}
    assert a["x1"] == pytest.approx(50, abs=0.01)
    assert a["y1"] == pytest.approx(40, abs=0.01)
    # the first line's end moves and the second comes with it
    pg.mouse.click(*_at(pg, 35, 30))
    pg.wait_for_timeout(250)
    _drag(pg, _at(pg, 50, 40), _at(pg, 60, 60))
    an = _annots(pg)
    assert an[2]["x1"] == pytest.approx(an[0]["x2"], abs=0.01)
    assert an[2]["y1"] == pytest.approx(an[0]["y2"], abs=0.01)
    # dragged away, they part
    pg.mouse.click(*_at(pg, 70, 40))
    pg.wait_for_timeout(250)
    _drag(pg, _at(pg, an[2]["x1"], an[2]["y1"]), _at(pg, 30, 80))
    assert "c1" not in _annots(pg)[2]


def test_the_angle_steps_in_degrees_and_with_alt_in_tenths(open_poster):
    pg = open_poster([{"layout": "blank", "annots": [
        {"k": "arrow", "x1": 20, "y1": 50, "x2": 60, "y2": 50, "nohead": 1},
        _text(80, 80, "Words")]}], page="16x9")
    pg.mouse.click(*_at(pg, 40, 50))
    pg.wait_for_timeout(300)
    pg.evaluate("[...document.querySelectorAll('.rbn-tab,[role=tab]')]"
                ".find(e=>e.textContent.trim()==='Object').click()")
    pg.wait_for_timeout(300)

    def press(key, n=1):
        pg.evaluate("document.getElementById('rb-rot').focus()")
        for _ in range(n):
            pg.keyboard.press(key)
        pg.wait_for_timeout(100)
        return float(pg.evaluate("document.getElementById('rb-rot').value"))

    assert press("ArrowUp") == pytest.approx(1)
    assert press("Alt+ArrowUp") == pytest.approx(1.1)
    assert press("Alt+ArrowUp", 2) == pytest.approx(1.3)
    assert press("ArrowUp") == pytest.approx(2)
    assert press("ArrowDown") == pytest.approx(1)


# ---- A shape's fill ------------------------------------------------------

def test_a_shapes_fill_is_the_same_colour_menu(open_poster):
    pg = open_poster([{"layout": "blank", "annots": [
        {"k": "rect", "x": 30, "y": 30, "w": 30, "h": 30, "fill": 1}]}],
        page="16x9")
    pg.mouse.click(*_at(pg, 45, 45))
    pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=style]').click()")
    pg.wait_for_timeout(250)
    pg.click("#fmt-fillstyle")
    pg.wait_for_timeout(300)
    assert pg.is_visible("#fmt-fillcol-menu")
    assert pg.is_visible("#fmt-fillcol-menu #cp-pad")
    # the picker, its eye dropper, and what only a fill has
    assert pg.evaluate(
        "!!document.querySelector('#fmt-fillcol-menu #cp-pad')")
    assert pg.evaluate("document.querySelectorAll("
                       "'#fmt-fillcol-menu .fill-chip').length") >= 8
    pg.click("#fmt-fillcol-menu .swbg[data-c='#39a9c0']")
    pg.wait_for_timeout(300)
    a = _annots(pg)[0]
    assert a["fillc"] == "#39a9c0" and a["fill"] == 1
    # the menu goes home, for the text box's door
    assert pg.evaluate("document.getElementById('fmt-fillcol-menu')"
                       ".parentNode.id") == "fmt-fillcolwrap"


# ---- Clones --------------------------------------------------------------

def _clone_pair():
    def box(x, y, inst, text):
        return {"k": "rect", "x": x, "y": y, "w": 20, "h": 12, "cmp": "c1",
                "ci": 0, "cinst": inst, "name": text, "fill": 1}
    return [{"layout": "blank", "annots": [box(10, 20, "a", "A"),
                                           box(60, 60, "b", "B")]}]


def test_a_clones_line_is_a_link_and_has_the_links_rows(open_poster):
    pg = open_poster(_clone_pair(), page="16x9")
    pg.evaluate("""(()=>{const p=SemApp.deckPres();
      p.components={c1:{name:'Box',w:20,h:12,links:['fill'],items:[
        {k:'rect',props:{},rel:{x:0,y:0,w:1,h:1}}]}};})()""")
    pg.mouse.click(*_at(pg, 20, 25))
    pg.wait_for_timeout(300)
    pg.evaluate("SemApp.deckShowLinks(true)")
    pg.wait_for_timeout(300)
    # the same arrow as a link, not a grey dashed line
    assert pg.evaluate("document.querySelectorAll('.an-lnk .lnk-tri').length"
                       ) == 1
    pg.evaluate("SemApp.deckCloneMenu()")
    pg.wait_for_timeout(300)
    rows = pg.evaluate("[...document.querySelectorAll('#lnk-menu "
                       ".cmp-chk[data-k]')].map(e=>e.dataset.k)")
    for k in ("w", "h", "x", "xc", "xr", "y", "yc", "yb"):
        assert k in rows, k
    pg.evaluate("document.querySelector('#lnk-menu .cmp-chk[data-k=\"xr\"]')"
                ".click()")
    pg.wait_for_timeout(300)
    a, b = _annots(pg)[:2]
    assert b["x"] + b["w"] == pytest.approx(a["x"] + a["w"], abs=0.05)
    assert b["y"] == 60, "only the row ticked"
    # ...and it holds when the clone moves
    pg.keyboard.press("Escape")
    pg.mouse.click(*_at(pg, 20, 25))
    pg.wait_for_timeout(200)
    _drag(pg, _at(pg, 20, 25), _at(pg, 35, 30))
    a, b = _annots(pg)[:2]
    assert b["x"] + b["w"] == pytest.approx(a["x"] + a["w"], abs=0.05)
    assert b["y"] == 60


# ---- A text box taller than its words ------------------------------------

def _tall(pg):
    return pg.evaluate(
        "document.querySelector('.annot-layer .an-item[data-idx=\"0\"]')"
        ".getBoundingClientRect().height")


def test_a_text_box_can_be_dragged_taller_than_its_words(open_poster):
    pg = open_poster([{"layout": "blank", "annots": [
        _text(20, 20, "Words")]}], page="16x9")
    pg.mouse.click(*_at(pg, 25, 22))
    pg.wait_for_timeout(300)
    h0 = _tall(pg)
    s = pg.evaluate(
        "(()=>{const r=document.querySelector('.an-item .an-rs-s')"
        ".getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
    _drag(pg, s, (s[0], s[1] + 200))
    assert _tall(pg) == pytest.approx(h0 + 200, abs=12)
    assert _annots(pg)[0]["fh"] > 0
    # it stays that tall once the page is drawn again
    pg.keyboard.press("Escape")
    pg.evaluate("document.querySelector('#zoom-in').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#zoom-val').click()")
    pg.wait_for_timeout(300)
    assert _tall(pg) == pytest.approx(h0 + 200, abs=12)


def test_dragged_back_to_its_words_it_grows_again(open_poster):
    pg = open_poster([{"layout": "blank", "annots": [
        _text(20, 20, "Words")]}], page="16x9")
    pg.mouse.click(*_at(pg, 25, 22))
    pg.wait_for_timeout(300)
    s = pg.evaluate(
        "(()=>{const r=document.querySelector('.an-item .an-rs-s')"
        ".getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
    _drag(pg, s, (s[0], s[1] - 30))
    assert "fh" not in _annots(pg)[0]


def test_a_corner_still_only_changes_the_width(open_poster):
    pg = open_poster([{"layout": "blank", "annots": [
        _text(20, 20, "Words")]}], page="16x9")
    pg.mouse.click(*_at(pg, 25, 22))
    pg.wait_for_timeout(300)
    c = pg.evaluate(
        "(()=>{const r=document.querySelector('.an-item .an-rs-se')"
        ".getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
    _drag(pg, c, (c[0] + 60, c[1] + 60))
    assert "fh" not in _annots(pg)[0]
