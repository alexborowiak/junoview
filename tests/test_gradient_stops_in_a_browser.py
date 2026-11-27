"""The gradient stop editor, driven.

A stops bar at the top of Style > Fill: click the bar to add a stop, drag
a handle to move the stop, Add stop, Remove stop and Position; the colours
under the bar colour the selected stop and the menu stays open while a
gradient is edited; Angle and the radial Centre as sliders; a path shape's
gradient at the angle the screen shows; one paint server id per drawing;
every stop, the angle and the centre through a .pptx and back.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import threading
import zipfile
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState


def _lin(ang, *cols):
    n = len(cols)
    st = [{"o": i / (n - 1), "c": c} for i, c in enumerate(cols)]
    return {"type": "linear", "ang": ang, "stops": st,
            "a": cols[0], "b": cols[-1]}


# the default page is 16:9 (254 x 142.875 mm): a box 33.75 x 20 percent of
# it is three times as wide as it is tall
SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "rect", "shape": "star", "x": 4, "y": 8, "w": 33.75, "h": 20,
         "fill": 1, "grad": _lin(0, "#ff0000", "#0000ff")},
        {"k": "rect", "x": 44, "y": 8, "w": 16, "h": 20, "fill": 1,
         "fillc": "#ffffff"},
        {"k": "rect", "x": 66, "y": 8, "w": 16, "h": 20, "fill": 1,
         "grad": _lin(-90, "#00ff00", "#000000")},
        {"k": "rect", "shape": "lbrace", "x": 6, "y": 60, "w": 8,
         "h": 30}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "rect", "shape": "star", "x": 4, "y": 8, "w": 33.75, "h": 20,
         "fill": 1, "grad": _lin(45, "#ffff00", "#800080")}]}]
STAR, RECT, GRAD, BRACE = 0, 1, 2, 3


@pytest.fixture(scope="module")
def browser():
    if not os.environ.get("JUNOVIEW_BROWSER_TESTS"):
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1")
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    try:
        b = pw.chromium.launch()
        yield b
        b.close()
    finally:
        pw.stop()


_CTX: dict = {}


@pytest.fixture
def pg(browser, tmp_path, request):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": SLIDES}]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    w = getattr(request, "param", 1300)
    ctx = browser.new_context(viewport={"width": w, "height": 900})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    page = ctx.new_page()
    _CTX["ctx"] = ctx
    errs: list = []
    warns: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: warns.append(str(m.text)))
    page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}",
              wait_until="load")
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    page.evaluate("SemApp.deckChoose('talk')")
    page.wait_for_selector(".annot-layer .an-item")
    page.wait_for_timeout(500)
    try:
        yield page
        assert errs == [], errs
        assert not [m for m in warns if "governed by nothing" in m], warns
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


# -- helpers -----------------------------------------------------------------

def _centre(pg, i):
    return pg.evaluate(
        "(i=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", i)


def _select(pg, i, shift=False):
    if shift:
        pg.keyboard.down("Shift")
    pg.mouse.click(*_centre(pg, i))
    if shift:
        pg.keyboard.up("Shift")
    pg.wait_for_timeout(300)


def _tab(pg, name):
    pg.evaluate(f"document.querySelector('.rbn-tab[data-tab={name}]').click()")
    pg.wait_for_timeout(350)


def _shown(pg, sel):
    return pg.evaluate(
        "(s=>{const e=document.querySelector(s);"
        "return !!e&&!!e.getClientRects().length})", sel)


def _fill_menu(pg, i):
    _select(pg, i)
    _tab(pg, "style")
    pg.click("#fmt-fillstyle")
    pg.wait_for_timeout(300)
    assert _shown(pg, "#fmt-fillcol-menu")


def _annots(pg):
    return pg.evaluate("SemApp.deckAnnots()")


def _grad(pg, i):
    return _annots(pg)[i].get("grad")


def _stops(pg, i):
    return _grad(pg, i)["stops"]


def _chip(pg, fk):
    pg.click(f"#fmt-fillcol-menu .fill-chip[data-fk='{fk}']")
    pg.wait_for_timeout(300)


def _radios(pg):
    """the handles in the order they stand"""
    return pg.evaluate(
        "[...document.querySelectorAll('#fmt-grad-block .grad-stop')]"
        ".map(r=>({i:+r.dataset.i,on:r.checked,left:r.style.left,"
        "label:r.getAttribute('aria-label'),"
        "focus:document.activeElement===r}))")


def _bar(pg):
    return pg.evaluate(
        "(()=>{const r=document.querySelector('#fmt-grad-block .grad-bar')"
        ".getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()")


def _click_bar(pg, frac):
    x, y, w, h = _bar(pg)
    pg.mouse.click(x + w * frac, y + h / 2)
    pg.wait_for_timeout(300)


def _handle(pg, data_i):
    return pg.evaluate(
        "(i=>{const r=document.querySelector('#fmt-grad-block .grad-stop"
        "[data-i=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", data_i)


def _undo(pg):
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)


def _focus(pg):
    return pg.evaluate(
        "(()=>{const e=document.activeElement;return e?{id:e.id,"
        "cls:e.className,i:e.dataset?e.dataset.i:null,"
        "fk:e.dataset?e.dataset.fk:null}:null})()")


def _bg(pg, i):
    return pg.evaluate(
        "(i=>document.querySelector('.annot-layer .an-item[data-idx=\"'+i"
        "+'\"]').style.background)", i)


def _row_state(pg):
    return pg.evaluate("""(()=>{const b=document.getElementById('edit-tools');
      return {over:b.scrollWidth>b.clientWidth+1,
        folded:[...b.querySelectorAll('.rbn-grp.rbn-folded')]
          .filter(g=>g.getClientRects().length).length}})()""")


def _three(pg):
    """the green-to-black shape's menu, with a stop added half way"""
    _fill_menu(pg, GRAD)
    _click_bar(pg, 0.5)
    assert len(_stops(pg, GRAD)) == 3


# -- the tests ---------------------------------------------------------------

def test_a_direction_makes_a_gradient_and_shows_the_stops(pg):
    _fill_menu(pg, RECT)
    assert not _shown(pg, "#fmt-grad-block")       # a solid: no stops yet
    chip = "#fmt-fillcol-menu .fill-chip[data-fk='dir-90']"
    assert pg.get_attribute(chip, "title") == "Top to bottom"
    _chip(pg, "dir-90")
    assert _shown(pg, "#fmt-fillcol-menu")          # kept open
    assert _focus(pg)["fk"] == "dir-90"             # on the chip, drawn again
    g = _grad(pg, RECT)
    assert g["type"] == "linear" and g["ang"] == 90 and len(g["stops"]) == 2
    assert pg.evaluate(
        "(()=>{const b=document.getElementById('fmt-grad-block'),"
        "h=document.getElementById('fmt-fill-head');return b.parentNode===h"
        ".parentNode&&!!(b.compareDocumentPosition(h)&4)})()")
    rs = _radios(pg)
    assert len(rs) == 2 and rs[0]["on"] and not rs[1]["on"]
    assert rs[0]["label"].startswith("Stop 1 of 2, at 0%, ")
    assert pg.text_content("#fmt-fill-head") == "Colour of gradient stop 1"
    assert pg.text_content("#cp-head") \
        == "Any other colour for gradient stop 1"
    assert pg.evaluate("document.querySelector('#fmt-grad-block .hd-lab')"
                       ".textContent") == "Gradient stops"
    # words and pictures on the two buttons
    for bid, word in (("fmt-grad-add", "Add stop"),
                      ("fmt-grad-del", "Remove stop")):
        assert pg.evaluate(f"document.querySelector('#{bid} span')"
                           ".textContent") == word
        assert pg.evaluate(f"!!document.querySelector('#{bid} svg')")
    assert pg.evaluate("document.getElementById('fmt-grad-del').disabled")
    assert pg.get_attribute("#fmt-grad-del", "title") \
        == "A gradient needs at least two stops"
    # the menu stays floated against the door, not at the page's corner
    geo = pg.evaluate("""(()=>{const m=document.getElementById(
        'fmt-fillcol-menu').getBoundingClientRect(),b=document
        .getElementById('fmt-fillstyle').getBoundingClientRect();
        return [m.left,m.top,b.left,b.bottom]})()""")
    assert abs(geo[0] - max(8, geo[2])) < 40 and geo[1] >= geo[3] - 1, geo
    # 1300 x 750: no sideways scroll in the menu
    pg.set_viewport_size({"width": 1300, "height": 750})
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    pg.click("#fmt-fillstyle")
    pg.wait_for_timeout(300)
    assert pg.evaluate("(()=>{const m=document.getElementById("
                       "'fmt-fillcol-menu');return m.scrollWidth<=m.clientWidth"
                       "})()")


def _in_view(pg, sel):
    return pg.evaluate("""(s=>{const m=document.getElementById(
        'fmt-fillcol-menu').getBoundingClientRect(),e=document
        .querySelector(s).getBoundingClientRect();
        return {top:e.top,bottom:e.bottom,mt:m.top,mb:m.bottom,
          inside:e.top>=m.top-1&&e.bottom<=m.bottom+1}})""", sel)


def test_a_gradient_just_made_shows_its_stops_at_the_owners_size(pg):
    """At 1300 x 750 the direction chips sit low in the
    menu; the stops block comes in at the top, and focusing the chip
    scrolled the block out of sight."""
    pg.set_viewport_size({"width": 1300, "height": 750})
    pg.wait_for_timeout(300)
    _fill_menu(pg, RECT)
    assert _in_view(pg, "#fmt-fillcol-menu .fill-chip[data-fk='dir-90']")[
        "inside"]
    _chip(pg, "dir-90")
    assert _grad(pg, RECT)["ang"] == 90
    got = _in_view(pg, "#fmt-grad-block")
    assert got["inside"], got
    assert _focus(pg)["fk"] == "dir-90"             # the focus is kept


def test_the_fill_menu_keeps_its_keys_for_a_solid_shape(pg):
    """The Fill menu's guard was installed only once a
    gradient's rows were built; on a solid shape Delete on a focused chip
    deleted the shape and an arrow moved it."""
    _fill_menu(pg, RECT)
    n0, x0 = len(_annots(pg)), _annots(pg)[RECT]["x"]
    pg.focus("#fmt-fillcol-menu .fill-chip[data-fk='dir-90']")
    pg.keyboard.press("ArrowRight")
    pg.focus("#fmt-fillcol-menu .fill-chip[data-fk='tint']")
    pg.keyboard.press("Delete")
    pg.keyboard.press("Backspace")
    pg.wait_for_timeout(300)
    ann = _annots(pg)
    assert len(ann) == n0 and ann[RECT]["x"] == x0
    assert _shown(pg, "#fmt-fillcol-menu")


def test_click_the_bar_to_add_a_stop(pg):
    _fill_menu(pg, GRAD)
    _click_bar(pg, 0.5)
    st = _stops(pg, GRAD)
    assert [s["o"] for s in st] == [0, 0.5, 1]
    assert st[1]["c"] == "#008000"          # half way, green to black
    rs = _radios(pg)
    assert [r["i"] for r in rs] == [0, 1, 2]
    assert rs[1]["on"] and rs[1]["focus"]
    assert rs[1]["label"].startswith("Stop 2 of 3, at 50%, ")
    assert pg.text_content("#fmt-fill-head") == "Colour of gradient stop 2"
    _undo(pg)                                  # from the handle's focus
    assert len(_stops(pg, GRAD)) == 2
    assert len(_radios(pg)) == 2               # the block followed
    assert _shown(pg, "#fmt-fillcol-menu")


def test_drag_a_stop(pg):
    _three(pg)
    # a swatch's hover preview first: the drag must not lose to it. The
    # preview is on the selected stop's handle as well as on the page
    pg.hover("#fmt-fillcol-menu .swbg[data-c='#f0a848']")
    pg.wait_for_timeout(150)
    assert "240, 168, 72" in pg.evaluate(
        "getComputedStyle(document.querySelector('#fmt-grad-block "
        ".grad-stop:checked')).backgroundColor")
    pg.evaluate("document.querySelector('#fmt-grad-block .grad-stop"
                "[data-i=\"1\"]')._probe=1")
    x, y = _handle(pg, 1)
    bx, by, bw, bh = _bar(pg)
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(bx + bw * 0.7, y, steps=10)
    pg.wait_for_timeout(200)
    assert "70%" in _bg(pg, GRAD)               # mid-drag, on the page
    pg.mouse.up()
    pg.wait_for_timeout(300)
    st = _stops(pg, GRAD)
    assert [s["o"] for s in st] == [0, 0.7, 1]
    assert st[1]["c"] == "#008000"              # the hover put back
    assert pg.evaluate("(()=>{const r=document.querySelector("
                       "'#fmt-grad-block .grad-stop:checked');"
                       "return r._probe===1&&r.dataset.i==='1'})()")
    _undo(pg)
    assert [s["o"] for s in _stops(pg, GRAD)] == [0, 0.5, 1]


def test_drag_past_another_stop(pg):
    _three(pg)
    # the last stop to 80% (Position, typed), so the middle one can pass it
    pg.mouse.click(*_handle(pg, 2))
    pg.wait_for_timeout(200)
    pg.fill("#fmt-grad-pos-n", "80")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert [s["o"] for s in _stops(pg, GRAD)] == [0, 0.5, 0.8]
    pg.evaluate("document.querySelector('#fmt-grad-block .grad-stop"
                "[data-i=\"1\"]')._probe=1")
    x, y = _handle(pg, 1)
    bx, by, bw, bh = _bar(pg)
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(bx + bw * 0.95, y, steps=12)
    pg.wait_for_timeout(200)
    # the dragged handle is still the one under the pointer
    mid = pg.evaluate("(()=>{const r=document.querySelector("
                      "'#fmt-grad-block .grad-stop:checked'),b=r"
                      ".getBoundingClientRect();return {p:r._probe,"
                      "i:r.dataset.i,x:b.x+b.width/2}})()")
    assert mid["p"] == 1 and mid["i"] == "2", mid
    assert abs(mid["x"] - (bx + bw * 0.95)) < 4, mid
    pg.mouse.up()
    pg.wait_for_timeout(300)
    assert [s["o"] for s in _stops(pg, GRAD)] == [0, 0.8, 0.95]
    rs = _radios(pg)
    assert [r["i"] for r in rs] == [0, 1, 2]    # back in offset order
    lefts = [float(r["left"].rstrip("%")) for r in rs]
    assert lefts == sorted(lefts)
    assert rs[2]["on"] and rs[2]["focus"]
    assert rs[2]["label"].startswith("Stop 3 of 3, at 95%, ")
    assert pg.evaluate("document.querySelector('#fmt-grad-block "
                       ".grad-stop:checked')._probe") == 1


def test_an_undo_keeps_the_dragged_stop_selected(pg):
    """Ctrl+Z of a drag past another stop put the stops
    back in the old order, and the checked handle, the heading and the
    next colour went to the stop the drag had passed."""
    _three(pg)
    pg.mouse.click(*_handle(pg, 2))
    pg.wait_for_timeout(200)
    pg.fill("#fmt-grad-pos-n", "80")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    x, y = _handle(pg, 1)
    bx, by, bw, bh = _bar(pg)
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(bx + bw * 0.95, y, steps=12)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    assert [s["o"] for s in _stops(pg, GRAD)] == [0, 0.8, 0.95]
    assert [r["on"] for r in _radios(pg)] == [False, False, True]
    _undo(pg)                                   # from the dragged handle
    st = _stops(pg, GRAD)
    assert [s["o"] for s in st] == [0, 0.5, 0.8]
    rs = _radios(pg)
    assert [r["i"] for r in rs] == [0, 1, 2]
    assert rs[1]["on"] and rs[1]["focus"], rs
    assert pg.text_content("#fmt-fill-head") == "Colour of gradient stop 2"
    assert pg.input_value("#fmt-grad-pos") == "50"
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(300)
    rs = _radios(pg)
    assert [s["o"] for s in _stops(pg, GRAD)] == [0, 0.8, 0.95]
    assert rs[2]["on"] and rs[2]["focus"], rs
    assert pg.text_content("#fmt-fill-head") == "Colour of gradient stop 3"
    # and the next colour goes to the stop that was dragged
    pg.click("#fmt-fillcol-menu .swbg[data-c='#e5484d']")
    pg.wait_for_timeout(300)
    st = _stops(pg, GRAD)
    assert st[2]["c"] == "#e5484d" and st[1]["c"] == "#000000", st


def test_a_swatch_colours_the_selected_stop(pg):
    _three(pg)
    pg.mouse.click(*_handle(pg, 1))
    pg.wait_for_timeout(200)
    before = _stops(pg, GRAD)
    pg.evaluate("document.getElementById('fmt-fillcol-menu').scrollTop=40")
    pg.click("#fmt-fillcol-menu .swbg[data-c='#e5484d']")
    pg.wait_for_timeout(300)
    st = _stops(pg, GRAD)
    assert st[1]["c"] == "#e5484d"
    assert st[0] == before[0] and st[2] == before[2]
    assert _shown(pg, "#fmt-fillcol-menu")
    assert _radios(pg)[1]["on"]
    # drawn again where it was scrolled to
    assert pg.evaluate("document.getElementById('fmt-fillcol-menu')"
                       ".scrollTop") == 40
    assert "rgb(229, 72, 77)" in pg.evaluate(
        "getComputedStyle(document.querySelector('#fmt-grad-block "
        ".grad-stop[data-i=\"1\"]')).backgroundColor")
    # a deck colour too, kept as the reference
    pg.click("#fmt-fillcol-menu .sw-tok[data-c='@accent']")
    pg.wait_for_timeout(300)
    assert _stops(pg, GRAD)[1]["c"] == "@accent"
    assert _shown(pg, "#fmt-fillcol-menu")
    # ...and a recent colour, whose chip is made again: the focus goes to
    # the new chip, so the keys stay in the menu (it fell
    # to the page, and the next arrow moved the shape, Delete deleted it)
    pg.click("#fmt-fillcol-menu .sw-rc[data-c='#e5484d']")
    pg.wait_for_timeout(300)
    assert _stops(pg, GRAD)[1]["c"] == "#e5484d"
    assert _shown(pg, "#fmt-fillcol-menu")
    assert pg.evaluate("(()=>{const e=document.activeElement;return !!e&&"
                       "e.matches('#fmt-fillcol-menu .sw-rc')&&"
                       "e.dataset.c==='#e5484d'})()")
    n0, x0 = len(_annots(pg)), _annots(pg)[GRAD]["x"]
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("Delete")
    pg.wait_for_timeout(300)
    ann = _annots(pg)
    assert len(ann) == n0 and ann[GRAD]["x"] == x0
    assert _shown(pg, "#fmt-fillcol-menu")


def test_the_transparent_swatch_clears_the_stop(pg):
    _three(pg)
    pg.mouse.click(*_handle(pg, 1))
    pg.wait_for_timeout(200)
    trans = "#fmt-fillcol-menu .sw.trans"
    assert pg.get_attribute(trans, "title") == "Transparent stop"
    pg.click(trans)
    pg.wait_for_timeout(300)
    g = _grad(pg, GRAD)
    assert g and len(g["stops"]) == 3
    assert re.fullmatch(r"rgba\(0, 128, 0, 0\)", g["stops"][1]["c"]), g
    assert _shown(pg, "#fmt-fillcol-menu")


def test_the_pickers_apply_keeps_the_gradient(pg):
    _three(pg)
    pg.mouse.click(*_handle(pg, 2))
    pg.wait_for_timeout(200)
    assert pg.text_content("#cp-head") \
        == "Any other colour for gradient stop 3"
    pg.fill("#cp-hex", "#123456")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    a = _annots(pg)[GRAD]
    assert a["grad"]["stops"][2]["c"] == "#123456"
    assert a["grad"]["stops"][0]["c"] == "#00ff00"
    assert "fillc" not in a
    assert _shown(pg, "#fmt-fillcol-menu")


def test_remove_stop(pg):
    _three(pg)
    pg.click("#fmt-grad-del")
    pg.wait_for_timeout(300)
    st = _stops(pg, GRAD)
    assert [s["o"] for s in st] == [0, 1]
    assert pg.evaluate("document.getElementById('fmt-grad-del').disabled")
    f = _focus(pg)
    assert "grad-stop" in f["cls"] and f["i"] == "0", f
    # Delete and an arrow on a focused button do nothing to the shape
    x0, n0 = _annots(pg)[GRAD]["x"], len(_annots(pg))
    pg.focus("#fmt-grad-add")
    pg.keyboard.press("Delete")
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("Backspace")
    pg.wait_for_timeout(300)
    ann = _annots(pg)
    assert len(ann) == n0 and ann[GRAD]["x"] == x0
    assert len(ann[GRAD]["grad"]["stops"]) == 2


def test_ten_stops_at_most(pg):
    _fill_menu(pg, GRAD)
    for _ in range(8):
        pg.click("#fmt-grad-add")
        pg.wait_for_timeout(150)
    assert len(_stops(pg, GRAD)) == 10
    assert pg.evaluate("document.getElementById('fmt-grad-add').disabled")
    assert pg.get_attribute("#fmt-grad-add", "title") \
        == "A gradient holds at most ten stops"
    assert pg.evaluate("document.querySelector('#fmt-grad-block .grad-bar')"
                       ".classList.contains('full')")
    _click_bar(pg, 0.33)
    assert len(_stops(pg, GRAD)) == 10
    assert len(_radios(pg)) == 10


def _drag_range(pg, sel, frm, to, top):
    r = pg.evaluate("(s=>{const e=document.querySelector(s);"
                    "e.scrollIntoView({block:'center'});"
                    "const b=e.getBoundingClientRect();return [b.x,b.y,"
                    "b.width,b.height]})", sel)
    pg.wait_for_timeout(100)
    x, y, w, h = r
    pg.mouse.move(x + 8 + (w - 16) * frm / top, y + h / 2)
    pg.mouse.down()
    pg.mouse.move(x + 8 + (w - 16) * to / top, y + h / 2, steps=10)
    pg.wait_for_timeout(150)
    pg.mouse.up()
    pg.wait_for_timeout(300)


def test_angle(pg):
    _fill_menu(pg, GRAD)
    assert pg.input_value("#fmt-grad-ang") == "270"
    _drag_range(pg, "#fmt-grad-ang", 270, 200, 359)
    ang = _grad(pg, GRAD)["ang"]
    assert abs(ang - 200) <= 4, ang
    assert "rgb(0, 255, 0)" in _bg(pg, GRAD) or "#00ff00" in _bg(pg, GRAD)
    _undo(pg)
    assert _grad(pg, GRAD)["ang"] == -90
    # typed: the chip for that direction is pressed, the menu not rebuilt
    pg.evaluate("document.getElementById('fmt-grad-ang-n')._probe=1")
    pg.fill("#fmt-grad-ang-n", "45")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert _grad(pg, GRAD)["ang"] == 45
    chip = "#fmt-fillcol-menu .fill-chip[data-fk='dir-45']"
    assert pg.get_attribute(chip, "aria-pressed") == "true"
    assert pg.get_attribute(chip, "title") == "Top-left to bottom-right"
    assert pg.get_attribute("#fmt-fillcol-menu .fill-chip[data-fk='dir-270']",
                            "aria-pressed") == "false"
    # the field keeps the focus, the same node (Enter
    # blurred it, and the next arrow moved the shape, Delete deleted it)
    assert pg.evaluate("(()=>{const n=document.getElementById("
                       "'fmt-grad-ang-n');return n._probe===1&&n.isConnected"
                       "&&document.activeElement===n})()")
    n0, x0 = len(_annots(pg)), _annots(pg)[GRAD]["x"]
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("Delete")
    pg.wait_for_timeout(300)
    ann = _annots(pg)
    assert len(ann) == n0 and ann[GRAD]["x"] == x0
    assert ann[GRAD]["grad"]["ang"] == 45
    # an undo -- from the field, nothing being typed -- puts the slider,
    # the field and the pressed chip back with the angle
    _undo(pg)
    assert pg.input_value("#fmt-grad-ang-n") == "270"
    assert _grad(pg, GRAD)["ang"] == -90
    assert pg.input_value("#fmt-grad-ang") == "270"
    assert pg.get_attribute("#fmt-fillcol-menu .fill-chip[data-fk='dir-270']",
                            "aria-pressed") == "true"
    assert pg.get_attribute(chip, "aria-pressed") == "false"


def test_a_negative_stored_angle(pg):
    _fill_menu(pg, GRAD)
    assert pg.input_value("#fmt-grad-ang") == "270"
    assert pg.input_value("#fmt-grad-ang-n") == "270"
    chip = "#fmt-fillcol-menu .fill-chip[data-fk='dir-270']"
    assert pg.get_attribute(chip, "aria-pressed") == "true"
    assert pg.get_attribute(chip, "title") == "Bottom to top"


def test_a_radial_centre(pg):
    _fill_menu(pg, GRAD)
    _chip(pg, "radial")
    g = _grad(pg, GRAD)
    assert g["type"] == "radial"
    assert [s["c"] for s in g["stops"]] == ["#00ff00", "#000000"]
    assert _shown(pg, "#fmt-grad-cx") and _shown(pg, "#fmt-grad-cy")
    assert not _shown(pg, "#fmt-grad-ang")
    assert _focus(pg)["fk"] == "radial"
    pg.fill("#fmt-grad-cx-n", "20")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert _grad(pg, GRAD)["cx"] == 20 and "cy" not in _grad(pg, GRAD)
    assert "circle at 20% 50%" in _bg(pg, GRAD)
    # the ready-made chips keep the centre and the way it runs
    _chip(pg, "pre-Ocean")
    g = _grad(pg, GRAD)
    assert g["type"] == "radial" and g["cx"] == 20
    assert [s["c"] for s in g["stops"]] == ["#39a9c0", "#1e6f9e", "#123a63"]
    # a direction keeps the stops and the centre
    _chip(pg, "dir-180")
    g = _grad(pg, GRAD)
    assert g["type"] == "linear" and g["ang"] == 180 and g["cx"] == 20
    assert len(g["stops"]) == 3


def test_the_keyboard(pg):
    _three(pg)
    x0 = _annots(pg)[GRAD]["x"]
    assert _focus(pg)["i"] == "1"
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(250)
    rs = _radios(pg)
    assert rs[2]["on"] and rs[2]["focus"]
    assert pg.text_content("#fmt-fill-head") == "Colour of gradient stop 3"
    assert _annots(pg)[GRAD]["x"] == x0
    pg.keyboard.press("ArrowLeft")
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(250)
    assert _radios(pg)[0]["on"]
    assert pg.input_value("#fmt-grad-pos") == "0"
    pg.focus("#fmt-grad-pos")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(400)
    assert _stops(pg, GRAD)[0]["o"] == 0.01
    assert _annots(pg)[GRAD]["x"] == x0
    _undo(pg)                                   # from the slider's focus
    assert _stops(pg, GRAD)[0]["o"] == 0


def test_several_shapes_selected(pg):
    _fill_menu(pg, RECT)
    _chip(pg, "dir-0")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    _select(pg, STAR)
    _select(pg, RECT, shift=True)
    _tab(pg, "style")
    pg.click("#fmt-fillstyle")
    pg.wait_for_timeout(300)
    assert _shown(pg, "#fmt-grad-block .grad-one")
    assert pg.text_content("#fmt-grad-block .grad-one") \
        == "Select a single shape to edit gradient stops"
    assert not pg.evaluate("!!document.querySelector('#fmt-grad-block "
                           ".grad-stop')")
    pg.click("#fmt-fillcol-menu .swbg[data-c='#e5484d']")
    pg.wait_for_timeout(300)
    ann = _annots(pg)
    assert ann[STAR]["grad"]["stops"][0]["c"] == "#e5484d"
    assert ann[RECT]["grad"]["stops"][0]["c"] == "#e5484d"
    assert ann[STAR]["grad"]["stops"][1]["c"] == "#0000ff"


def test_no_fill_with_a_solid_shape_first_takes_the_gradient_away(pg):
    """With a solid shape the primary of several, the
    swatch says "No fill (transparent)" -- and left each gradient shape
    its gradient with a see-through first stop."""
    _select(pg, GRAD)
    _select(pg, RECT, shift=True)
    _tab(pg, "style")
    pg.click("#fmt-fillstyle")
    pg.wait_for_timeout(300)
    trans = "#fmt-fillcol-menu .sw.trans"
    assert pg.get_attribute(trans, "title") == "No fill (transparent)"
    pg.click(trans)
    pg.wait_for_timeout(300)
    ann = _annots(pg)
    assert not ann[RECT].get("fill") and not ann[GRAD].get("fill"), ann
    assert not ann[GRAD].get("grad"), ann[GRAD]


# The star's own svg (viewBox, preserveAspectRatio, the paint server as
# drawn), its shapes swapped for one rect over the whole viewBox, drawn at
# its size on the screen; then a least-squares plane through blue minus
# red: the colour's direction on the screen, from the pixels (item 62C
# review: the endpoints were at the angle, and the colour was not).
_FIT = r"""async (idx)=>{
  const NS='http://www.w3.org/2000/svg';
  const it=document.querySelector('.annot-layer .an-item[data-idx="'+idx+'"]');
  const sv=it.querySelector('svg.an-shape-svg'),g=sv.querySelector('linearGradient');
  const bb=sv.getBoundingClientRect(),W=Math.round(bb.width),H=Math.round(bb.height);
  const c=sv.cloneNode(true);
  c.setAttribute('xmlns',NS);c.setAttribute('width',W);c.setAttribute('height',H);
  c.removeAttribute('style');c.removeAttribute('class');
  [...c.childNodes].forEach(n=>{
    if((n.tagName||'').toLowerCase()!=='defs') n.remove();});
  const r=document.createElementNS(NS,'rect');
  [['x',0],['y',0],['width',100],['height',100]].forEach(p=>r.setAttribute(p[0],p[1]));
  r.setAttribute('fill','url(#'+g.id+')');c.appendChild(r);
  const img=new Image();
  await new Promise((ok,no)=>{img.onload=ok;img.onerror=no;
    img.src='data:image/svg+xml;charset=utf-8,'
      +encodeURIComponent(new XMLSerializer().serializeToString(c));});
  const cv=document.createElement('canvas');cv.width=W;cv.height=H;
  const x=cv.getContext('2d');x.drawImage(img,0,0,W,H);
  const d=x.getImageData(0,0,W,H).data;
  let n=0,mx=0,my=0,ms=0;
  const pts=[];
  for(let yy=2;yy<H-2;yy++) for(let xx=2;xx<W-2;xx++){
    const k=(yy*W+xx)*4; if(d[k+3]<250) continue;
    const s=d[k+2]-d[k];pts.push([xx,yy,s]);mx+=xx;my+=yy;ms+=s;n++;}
  mx/=n;my/=n;ms/=n;
  let sxx=0,syy=0,sxy=0,sxs=0,sys=0;
  pts.forEach(p=>{const a=p[0]-mx,b=p[1]-my,s=p[2]-ms;
    sxx+=a*a;syy+=b*b;sxy+=a*b;sxs+=a*s;sys+=b*s;});
  const det=sxx*syy-sxy*sxy;
  const gx=(sxs*syy-sys*sxy)/det,gy=(sys*sxx-sxs*sxy)/det;
  return {u:g.getAttribute('gradientUnits'),w:W,h:H,n:n,
    ang:Math.atan2(gy,gx)*180/Math.PI};
}"""


@pytest.mark.parametrize("want", [30, 45, 120])
def test_the_stars_angle_is_the_screens(pg, want):
    _fill_menu(pg, STAR)
    pg.fill("#fmt-grad-ang-n", str(want))
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert _grad(pg, STAR)["ang"] == want
    got = pg.evaluate(_FIT, STAR)
    assert got["u"] == "userSpaceOnUse"
    assert abs(got["w"] / got["h"] - 3) < 0.05, got
    assert got["n"] > 1000, got
    assert abs(got["ang"] - want) <= 1, got
    # the chip for a direction, in its own square units, runs at its angle
    chip = pg.evaluate("""(()=>{const g=document.querySelector(
      "#fmt-fillcol-menu .fill-chip[data-fk='dir-45'] linearGradient");
      const n=k=>parseFloat(g.getAttribute(k));
      return Math.atan2(n('y2')-n('y1'),n('x2')-n('x1'))*180/Math.PI;})()""")
    assert abs(chip - 45) < 0.01, chip


def test_every_drawing_has_its_own_paint_server(pg):
    got = pg.evaluate("""(()=>{
      const root=SemDeckStepsRoot();
      const ids=[...root.querySelectorAll('linearGradient,radialGradient')]
        .map(g=>g.id);
      const refs=[...root.querySelectorAll('[fill^="url(#"]')].map(p=>{
        const id=p.getAttribute('fill').slice(5,-1);
        const g=[...root.querySelectorAll('linearGradient,radialGradient')]
          .find(x=>x.id===id);
        return {same:!!g&&g.closest('svg')===p.closest('svg'),
          first:g?g.querySelector('stop').getAttribute('stop-color'):null};
      });
      return {ids:ids,refs:refs};})()""")
    assert len(got["ids"]) >= 2, got
    assert len(set(got["ids"])) == len(got["ids"]), got["ids"]
    assert got["refs"] and all(r["same"] for r in got["refs"]), got
    firsts = {r["first"] for r in got["refs"]}
    assert "#ff0000" in firsts and "#ffff00" in firsts, firsts


def _pptx(ctx, pg):
    ctx.route("**/api/export", lambda r: r.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"ok": True, "path": "/nonexistent/x.pptx",
                         "name": "x.pptx", "folder": "Downloads"})))
    b64 = pg.evaluate(r"""async ()=>{
      const pr=window.SemDeckPptx();
      for(let k=0;k<40;k++){
        await new Promise(r=>setTimeout(r,250));
        const b=[...document.querySelectorAll('button')].find(b=>
          /^Export \.pptx$/.test(b.textContent.trim())&&b.offsetParent);
        if(b){b.click();break;}
      }
      const r=await pr; if(!r||!r.blob) return null;
      const buf=new Uint8Array(await r.blob.arrayBuffer());
      let s='';for(let i=0;i<buf.length;i+=0x8000)
        s+=String.fromCharCode.apply(null,buf.subarray(i,i+0x8000));
      return btoa(s);}""")
    assert b64, "the .pptx was not produced"
    return base64.b64decode(b64)


def test_the_pptx_keeps_every_stop_and_the_angle(pg):
    from junoview.notebook.pptx_read import read_pptx
    _three(pg)
    pg.fill("#fmt-grad-ang-n", "30")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    data = _pptx(_CTX["ctx"], pg)
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode()
    lists = re.findall(r"<a:gsLst>(.*?)</a:gsLst>", xml)
    assert sorted(x.count("<a:gs ") for x in lists) == [2, 3], lists
    assert '<a:lin ang="1800000" scaled="0"/>' in xml
    got = read_pptx(data)["spec"]["slides"][0]["items"]
    grads = [it["grad"] for it in got if it.get("grad")]
    three = [g for g in grads if len(g["stops"]) == 3]
    assert len(three) == 1, grads
    assert three[0]["type"] == "linear" and three[0]["ang"] == 30
    assert [s["o"] for s in three[0]["stops"]] == [0, 0.5, 1]
    assert [s["c"] for s in three[0]["stops"]] \
        == ["#00ff00", "#008000", "#000000"]


def test_not_offered_for_a_bracket(pg):
    _fill_menu(pg, BRACE)
    heads = pg.evaluate("[...document.querySelectorAll('#fmt-fillcol-menu "
                        ".hd-lab')].map(h=>h.textContent)")
    assert "Fill style" in heads
    for gone in ("Gradient direction", "Ready-made gradients",
                 "Gradient stops"):
        assert gone not in heads, heads
    for sel in ("#fmt-grad-ang", "#fmt-grad-cx", "#fmt-grad-block",
                ".fill-chip[data-fk^='dir-']"):
        assert not pg.evaluate(f"!!document.querySelector(\"{sel}\")"), sel


def _contrast(fg, bg):
    def lum(rgb):
        out = []
        for c in rgb:
            c = c / 255
            out.append(c / 12.92 if c <= 0.03928
                       else ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]
    a, b = lum(fg), lum(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


@pytest.mark.parametrize("light", [False, True])
def test_the_bar_reads_in_light_and_dark(pg, light):
    if light:
        pg.evaluate("document.body.classList.add('light')")
        pg.wait_for_timeout(200)
    _fill_menu(pg, GRAD)
    got = pg.evaluate("""(()=>{
      const rgba=s=>{const m=s.match(/[\\d.]+/g).map(Number);
        return [m[0],m[1],m[2],m.length>3?m[3]:1];};
      let e=document.getElementById('fmt-fillcol-menu'),bg=null;
      while(e){const c=rgba(getComputedStyle(e).backgroundColor);
        if(c[3]>0.95){bg=c;break;} e=e.parentElement;}
      const cs=s=>getComputedStyle(document.querySelector(s));
      return {bg:bg,head:rgba(cs('#fmt-grad-block .hd-lab').color),
        edge:rgba(cs('#fmt-grad-block .grad-stop:not(:checked)')
          .borderTopColor),
        on:rgba(cs('#fmt-grad-block .grad-stop:checked').borderTopColor),
        word:rgba(cs('#fmt-grad-add span').color)};})()""")
    bg = got["bg"]
    assert bg, got
    assert _contrast(got["head"][:3], bg[:3]) >= 4.5, got
    assert _contrast(got["word"][:3], bg[:3]) >= 4.5, got
    # a handle's edge is a control's edge: 3:1
    assert _contrast(got["edge"][:3], bg[:3]) >= 3, got
    assert _contrast(got["on"][:3], bg[:3]) >= 3, got


def test_the_ribbon_is_unchanged(pg):
    _select(pg, GRAD)
    _tab(pg, "style")
    before = _row_state(pg)
    assert not before["over"]
    pg.click("#fmt-fillstyle")
    pg.wait_for_timeout(300)
    pg.click("#fmt-grad-add")
    pg.wait_for_timeout(200)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    after = _row_state(pg)
    assert not after["over"]
    assert after["folded"] == before["folded"]
