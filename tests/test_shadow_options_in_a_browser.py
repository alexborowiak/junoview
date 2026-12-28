"""A shadow's blur, distance and angle, presets that keep the menu open and
the shadow's colour, and the shadow in a .pptx as the page draws it,
driven in a browser.

Covers the rows under Opacity, a preset filling the numbers with the menu
kept, a drag, a typed value that is a preset again, a colour kept by a
preset, a shadow started from none on an unfilled text box, a picture's
corrections kept beside a coloured shadow, a held key, a turned star's
shadow in the .pptx, several objects at once, and the ribbon as it was. The
arithmetic is run in test_shadow_options.py.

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

import pptx_fixture
from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState

PNG = "data:image/png;base64," + base64.b64encode(
    pptx_fixture.png(40, 40, (30, 120, 200))).decode("ascii")
SLIDES = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "rect", "x": 10, "y": 30, "w": 16, "h": 16, "fill": 1,
     "fillc": "#ffffff", "shadow": "soft"},
    {"k": "rect", "shape": "star", "x": 32, "y": 30, "w": 16, "h": 16,
     "fill": 1, "fillc": "#ffcc00", "rot": 30},
    {"k": "text", "x": 10, "y": 70, "w": 30, "text": "Shadowed words",
     "size": 4},
    {"k": "image", "x": 70, "y": 60, "w": 14, "h": 20, "src": PNG,
     "pfx": {"b": 20}}]}]
RECT, STAR, WORDS, PIC = 0, 1, 2, 3
SOFT = {"ang": 90, "d": 3, "b": 10, "a": 0.45}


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


@pytest.fixture
def ctx_pg(browser, tmp_path, request):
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
        yield ctx, page
        assert errs == [], errs
        assert not [m for m in warns if "governed by nothing" in m], warns
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


@pytest.fixture
def pg(ctx_pg):
    return ctx_pg[1]


def _centre(pg, i):
    return pg.evaluate(
        "(i=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", i)


def _select(pg, i, add=False):
    if add:
        pg.keyboard.down("Shift")
    pg.mouse.click(*_centre(pg, i))
    if add:
        pg.keyboard.up("Shift")
    pg.wait_for_timeout(300)


def _tab(pg, name):
    pg.evaluate(f"document.querySelector('.rbn-tab[data-tab={name}]').click()")
    pg.wait_for_timeout(350)


def _open_menu(pg):
    pg.click("#fmt-shd")
    pg.wait_for_timeout(200)
    assert _shown(pg, "#fmt-shd-menu")


def _shadow_menu(pg, i=RECT):
    _select(pg, i)
    _tab(pg, "style")
    _open_menu(pg)


def _shown(pg, sel):
    return pg.evaluate(
        "(s=>{const e=document.querySelector(s);"
        "return !!e&&!!e.getClientRects().length})", sel)


def _ann(pg):
    return pg.evaluate("SemApp.deckAnnots()")


def _shadow(pg, i=RECT):
    return _ann(pg)[i].get("shadow")


def _box_shadow(pg, i=RECT):
    return pg.evaluate(
        "(i=>getComputedStyle(document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]')).boxShadow)", i)


def _pressed(pg):
    return pg.evaluate(
        "[...document.querySelectorAll('#fmt-shd-menu [data-shd]')]"
        ".filter(o=>o.getAttribute('aria-pressed')==='true')"
        ".map(o=>o.getAttribute('data-shd'))")


def _focus(pg):
    return pg.evaluate(
        "(()=>{const e=document.activeElement;return e?(e.id||"
        "e.getAttribute('data-shd')||e.tagName):null})()")


def _undo(pg):
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(250)


PAGE_PT = 191 / 25.4 * 72          # the default 16:9 page is 191 mm tall


def _pt(pg, v):
    """the field's text for v model units on this page, as the page writes
    it (two places, no trailing zero)"""
    return pg.evaluate(f"v=>String(+(v/720*{PAGE_PT!r}).toFixed(2))", v)


def _near(got, want, tol=1e-6):
    assert isinstance(got, dict), got
    assert set(got) == set(want), (got, want)
    for k, v in want.items():
        if isinstance(v, str):
            assert got[k] == v, (k, got, want)
        else:
            assert abs(got[k] - v) <= tol, (k, got, want)


def _row_state(pg):
    return pg.evaluate("""(()=>{const b=document.getElementById('edit-tools');
      return {over:b.scrollWidth>b.clientWidth+1,
        folded:[...b.querySelectorAll('.rbn-grp.rbn-folded')]
          .filter(g=>g.getClientRects().length).length}})()""")


def _drag(pg, sel, frm, to, release=True):
    """press the range `sel` at fraction `frm` of its travel and move to
    `to` in ten steps (the thumb's centre runs 8 px in from each end)"""
    x, y, w, h = pg.evaluate(
        "(s=>{const b=document.querySelector(s).getBoundingClientRect();"
        "return [b.x,b.y,b.width,b.height]})", sel)
    pg.mouse.move(x + 8 + (w - 16) * frm, y + h / 2)
    pg.mouse.down()
    pg.mouse.move(x + 8 + (w - 16) * to, y + h / 2, steps=10)
    pg.wait_for_timeout(150)
    if release:
        pg.mouse.up()
        pg.wait_for_timeout(300)


# -- 1. the rows are there, and the menu holds them ---------------------------

def test_the_rows_follow_opacity_and_the_menu_fits(pg):
    pg.set_viewport_size({"width": 1300, "height": 750})
    pg.wait_for_timeout(300)
    _shadow_menu(pg)
    ids = ["fmt-shd-op", "fmt-shd-blur", "fmt-shd-dist", "fmt-shd-ang"]
    for i in ids:
        assert _shown(pg, "#" + i) and _shown(pg, f"#{i}-n"), i
    order = pg.evaluate(
        "[...document.querySelectorAll('#fmt-shd-menu .fx-range')]"
        ".map(e=>e.id)")
    assert order == ids
    rows = pg.evaluate(
        "[...document.querySelectorAll('#fmt-shd-menu .fx-row')].map(r=>"
        "[(r.querySelector('.fx-lab')||{}).textContent,"
        "(r.querySelector('.fx-unit')||{}).textContent,"
        "r.querySelector('.fx-range')&&r.querySelector('.fx-range')"
        ".getAttribute('aria-label'),"
        "r.querySelector('.fx-num')&&r.querySelector('.fx-num')"
        ".getAttribute('aria-label'),r.title])")
    assert rows[2:] == [
        ["Blur", "pt", "Shadow blur", "Shadow blur, in points",
         "How soft the shadow’s edge is"],
        ["Distance", "pt", "Shadow distance", "Shadow distance, in points",
         "How far the shadow falls from the object"],
        ["Angle", "°", "Shadow angle", "Shadow angle, in degrees",
         "Which way the shadow falls"]]
    # Soft's own numbers, in points on this page
    assert pg.input_value("#fmt-shd-blur-n") == _pt(pg, 10)
    assert pg.input_value("#fmt-shd-dist-n") == _pt(pg, 3)
    assert pg.input_value("#fmt-shd-ang-n") == "90"
    assert pg.evaluate("(()=>{const m=document.getElementById('fmt-shd-menu');"
                       "const r=m.getBoundingClientRect();"
                       "return m.scrollWidth<=m.clientWidth"
                       "&&r.bottom<=innerHeight&&r.right<=innerWidth})()")


# -- 2. a preset fills the numbers and keeps the menu -------------------------

def test_a_preset_fills_the_numbers_and_keeps_the_menu(pg):
    _shadow_menu(pg)
    pg.click("#fmt-shd-menu [data-shd=hard]")
    pg.wait_for_timeout(300)
    assert _shadow(pg) == "hard"
    assert _shown(pg, "#fmt-shd-menu")
    assert pg.input_value("#fmt-shd-ang") == "45"
    assert pg.input_value("#fmt-shd-op") == "55"
    assert pg.input_value("#fmt-shd-dist-n") == _pt(pg, 32 ** 0.5)   # 4.25
    assert pg.input_value("#fmt-shd-blur-n") == "0"
    assert _pressed(pg) == ["hard"]
    assert _focus(pg) == "hard"
    # Enter on a preset applies it and the focus stays on that preset
    pg.focus("#fmt-shd-menu [data-shd=lift]")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert _shadow(pg) == "lift" and _shown(pg, "#fmt-shd-menu")
    assert _focus(pg) == "lift" and _pressed(pg) == ["lift"]
    # No shadow takes everything, and the menu still stays
    pg.click("#fmt-shd-menu [data-shd=none]")
    pg.wait_for_timeout(300)
    assert _shadow(pg) is None and _shown(pg, "#fmt-shd-menu")
    # ...with no numbers left to set
    assert not _shown(pg, ".shd-opts")
    # Escape closes the menu, as ever
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    assert not _shown(pg, "#fmt-shd-menu")


# -- 3. a distance drag -------------------------------------------------------

def test_a_distance_drag_previews_and_is_one_step(pg):
    _shadow_menu(pg)
    pg.click("#fmt-shd-menu [data-shd=hard]")
    pg.wait_for_timeout(300)
    hard_css = _box_shadow(pg)
    pg.evaluate("document.getElementById('fmt-shd-dist')._probe=1")
    _drag(pg, "#fmt-shd-dist", 0.055, 0.8, release=False)
    assert _box_shadow(pg) != hard_css              # mid-drag, on the page
    pg.mouse.up()
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.getElementById('fmt-shd-dist')._probe") == 1
    sh = _shadow(pg)
    assert isinstance(sh, dict) and sh["ang"] == 45 and sh["d"] > 10, sh
    assert sh["b"] == 0 and sh["a"] == 0.55
    assert pg.input_value("#fmt-shd-dist-n") == _pt(pg, sh["d"])
    assert _pressed(pg) == []                       # no preset's numbers
    assert _focus(pg) == "fmt-shd-dist"
    _undo(pg)
    assert _shadow(pg) == "hard"


# -- 4. typed back to a preset's numbers is the preset ------------------------

def test_a_preset_s_distance_typed_back_is_the_preset(pg):
    _shadow_menu(pg)
    pg.click("#fmt-shd-menu [data-shd=hard]")
    pg.wait_for_timeout(300)
    pg.fill("#fmt-shd-dist-n", "12")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert isinstance(_shadow(pg), dict) and _pressed(pg) == []
    shown = _pt(pg, 32 ** 0.5)                          # what Hard showed
    pg.fill("#fmt-shd-dist-n", shown)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert _shadow(pg) == "hard"
    assert _pressed(pg) == ["hard"]


# -- 5. a preset keeps a colour -----------------------------------------------

def test_a_preset_keeps_the_shadow_s_colour(pg):
    _shadow_menu(pg)
    pg.click("#fmt-shd-col")
    pg.wait_for_timeout(200)
    pg.click("#color-pop .cp-tok[data-c='@accent']")
    pg.wait_for_timeout(250)
    _near(_shadow(pg), {**SOFT, "c": "@accent"})
    assert _pressed(pg) == ["soft"]                 # a coloured Soft is Soft
    pg.click("#fmt-shd-menu [data-shd=lift]")
    pg.wait_for_timeout(300)
    assert _shadow(pg) == {"ang": 90, "d": 9, "b": 20, "a": 0.42,
                           "c": "@accent"}
    assert _pressed(pg) == ["lift"]
    assert _shown(pg, "#fmt-shd-menu")
    assert pg.evaluate("document.querySelector('.shd-colname').textContent") \
        == "Accent"
    _undo(pg)
    _near(_shadow(pg), {**SOFT, "c": "@accent"})


# -- 6. the options come with a shadow, on an unfilled text box ---------------

def _give_soft(pg, i):
    """the menu of an object with no shadow: the four presets alone, and
    the options under them once one is picked"""
    _shadow_menu(pg, i)
    assert not _shown(pg, ".shd-opts")
    pg.click("#fmt-shd-menu [data-shd=soft]")
    pg.wait_for_timeout(300)
    assert _shown(pg, ".shd-opts")


def test_the_options_come_with_a_shadow(pg):
    _give_soft(pg, WORDS)
    pg.fill("#fmt-shd-dist-n", "6")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    sh = _shadow(pg, WORDS)
    want = round(6 / PAGE_PT * 720, 2)              # 6 pt on this page
    assert sh == {"ang": 90, "d": want, "b": 10, "a": 0.45}, sh
    filters = pg.evaluate(
        "[...document.querySelectorAll('.annot-layer .an-item"
        "[data-idx=\"2\"] .an-tx')].map(t=>t.style.filter)")
    assert filters and all("drop-shadow(" in f for f in filters), filters


# -- 7. a picture keeps its corrections beside a red shadow -------------------

def test_a_picture_s_red_shadow_keeps_its_corrections(pg):
    _give_soft(pg, PIC)
    pg.click("#fmt-shd-col")
    pg.wait_for_timeout(200)
    pg.fill("#cp-hex", "#ff0000")
    pg.click("#cp-apply")
    pg.wait_for_timeout(300)
    assert _shadow(pg, PIC) == {**SOFT, "c": "#ff0000"}
    f = pg.evaluate("document.querySelector('.annot-layer .an-item"
                    "[data-idx=\"3\"] .an-imgel').style.filter")
    assert re.search(r"brightness\(1\.2", f), f
    assert "drop-shadow(" in f and re.search(r"255,\s*0,\s*0", f), f


# -- 8. a held key ------------------------------------------------------------

def test_a_held_angle_key_is_one_step_and_moves_nothing(pg):
    _shadow_menu(pg)
    x0 = _ann(pg)[RECT]["x"]
    pg.focus("#fmt-shd-ang")
    for _ in range(5):
        pg.keyboard.down("ArrowRight")
    pg.keyboard.up("ArrowRight")
    pg.wait_for_timeout(300)
    _near(_shadow(pg), {**SOFT, "ang": 95})
    assert _ann(pg)[RECT]["x"] == x0
    assert pg.input_value("#fmt-shd-ang-n") == "95"
    _undo(pg)
    assert _shadow(pg) == "soft"
    assert pg.input_value("#fmt-shd-ang") == "90"


# -- 9. the .pptx -------------------------------------------------------------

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


def test_a_turned_star_s_shadow_leaves_as_drawn(ctx_pg):
    from junoview.notebook.pptx_read import read_pptx
    ctx, pg = ctx_pg
    _give_soft(pg, STAR)
    pg.fill("#fmt-shd-ang-n", "60")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    pg.click("#fmt-shd-col")
    pg.wait_for_timeout(200)
    pg.fill("#cp-hex", "#ff0000")
    pg.click("#cp-apply")
    pg.wait_for_timeout(300)
    assert _shadow(pg, STAR) == {**SOFT, "ang": 60, "c": "#ff0000"}
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    data = _pptx(ctx, pg)
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    sps = re.findall(r"<p:sp>.*?</p:sp>", xml, re.S)
    star = [s for s in sps if 'prst="star5"' in s]
    assert len(star) == 1, sps
    sh = re.search(r'<a:outerShdw blurRad="\d+" dist="\d+" dir="(\d+)" '
                   r'algn="tl" rotWithShape="0"><a:srgbClr val="FF0000">'
                   r'<a:alpha val="45000"/></a:srgbClr></a:outerShdw>',
                   star[0])
    assert sh, star[0]
    assert int(sh.group(1)) == (60 + 30) * 60000    # turned with the star
    got = read_pptx(data, "x.pptx")["spec"]["slides"][0]["items"]
    # the five-point star is PowerPoint's star5 by name; "star" is the old
    # name a saved file may still say
    stars = [i for i in got if i.get("shape") == "star5"]
    assert len(stars) == 1 and stars[0]["rot"] == 30
    assert stars[0]["shadow"]["ang"] == 60.0
    assert stars[0]["shadow"]["c"] == "#ff0000"
    # the plain rectangle's preset comes back by its name
    rects = [i for i in got if i.get("t") == "rect" and i.get("shape") ==
             "rect"]
    assert [r.get("shadow") for r in rects] == ["soft"], rects


# -- 10. several selected -----------------------------------------------------

def test_opacity_on_two_objects_keeps_each_one_s_numbers(pg):
    _shadow_menu(pg)
    pg.click("#fmt-shd-menu [data-shd=hard]")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    _select(pg, WORDS, add=True)
    _open_menu(pg)
    _drag(pg, "#fmt-shd-op", 0.55, 0.3)
    v = int(pg.input_value("#fmt-shd-op"))
    assert 22 <= v <= 38, v
    ann = _ann(pg)
    a, b = ann[RECT]["shadow"], ann[WORDS]["shadow"]
    assert a["a"] == b["a"] == v / 100, (a, b)
    assert a["ang"] == 45 and b["ang"] == 90, (a, b)
    assert a["b"] == 0 and b["b"] == 10, (a, b)
    _undo(pg)
    ann = _ann(pg)
    assert ann[RECT]["shadow"] == "hard" and "shadow" not in ann[WORDS]


# -- 11. the ribbon -----------------------------------------------------------

FOLDED = ("(()=>{const g=document.getElementById('fmt-shd')"
          ".closest('.rbn-grp');return g.classList.contains('rbn-folded')})()")


def _open_door_then_menu(pg):
    """the Shadow door, through the Appearance group's own door when the
    ribbon has folded that group"""
    if pg.evaluate(FOLDED):
        pg.click(".rbn-grp.rbn-appearance .rbn-foldbtn")
        pg.wait_for_timeout(250)
    _open_menu(pg)


def _close_all(pg):
    for _ in range(3):
        if not pg.evaluate("[...document.querySelectorAll('.sh-menu')]"
                           ".some(m=>m.getClientRects().length)"):
            return
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)


@pytest.mark.parametrize("ctx_pg", [1320, 1280, 1200, 1100], indirect=True)
def test_the_ribbon_is_unchanged(pg):
    """A picture, a shape and a text box on Style at each width: opening
    and closing Shadow (with its new rows) leaves the row as it was. The
    counts printed were the same on an export of df95d7cb."""
    for i in (PIC, STAR, WORDS):
        _close_all(pg)
        _select(pg, i)
        _tab(pg, "style")
        before = _row_state(pg)
        assert not before["over"], (i, before)
        _open_door_then_menu(pg)
        _close_all(pg)
        after = _row_state(pg)
        assert not after["over"] and after["folded"] == before["folded"], \
            (i, before, after)
        print("ribbon", pg.evaluate("innerWidth"), i, before)


def test_in_a_folded_door_the_menu_stays_and_a_drag_is_one_step(pg):
    """With the Appearance group folded into its button, the Shadow menu
    sits in that button's pop-up: a preset keeps both open, and a drag in it
    is not cut off by the ribbon fitting itself again (the pop-up must not
    close on the next fit, taking the Shadow menu with it)."""
    _select(pg, WORDS)
    _tab(pg, "style")
    pg.evaluate("document.getElementById('fmt-shd').closest('.rbn-grp')"
                ".classList.add('rbn-compact');SemDeckRibbonFit.refit()")
    pg.wait_for_timeout(300)
    assert pg.evaluate(FOLDED)
    _open_door_then_menu(pg)
    pg.click("#fmt-shd-menu [data-shd=hard]")
    pg.wait_for_timeout(400)
    assert _shadow(pg, WORDS) == "hard"
    assert _shown(pg, "#fmt-shd-menu") and _pressed(pg) == ["hard"]
    _drag(pg, "#fmt-shd-op", 0.55, 0.3)
    v = int(pg.input_value("#fmt-shd-op"))
    assert 22 <= v <= 38, v
    sh = _shadow(pg, WORDS)
    assert sh == {"ang": 45, "d": 5.66, "b": 0, "a": v / 100}, sh
    assert _shown(pg, "#fmt-shd-menu") and _focus(pg) == "fmt-shd-op"
    _undo(pg)
    assert _shadow(pg, WORDS) == "hard"
    # Escape peels the Shadow menu, then the door's pop-up
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert not _shown(pg, "#fmt-shd-menu")
