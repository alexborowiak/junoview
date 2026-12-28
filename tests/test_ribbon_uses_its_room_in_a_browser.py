"""The ribbon uses the room it has, and Arrange draws what it does.

Covers the Arrange group's distinct icons for closing gaps across and down,
content under Lock position, the Source box first, Duplicate beside Reuse,
two-row buttons to fill the empty room, and Arrange into grid with number of
columns and rows options.
"""

from __future__ import annotations

import base64
import json
import os
import threading
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState

#: a grey pixel: a picture needs bytes, not a good picture
PX = ("data:image/png;base64," + base64.b64encode(bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360606060000000050001a5f645"
    "400000000049454e44ae426082")).decode())

SLIDES = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "text", "x": 5, "y": 5, "w": 30, "text": "Words"},
    {"k": "image", "x": 40, "y": 5, "w": 20, "h": 20, "src": PX},
    {"k": "rect", "x": 5, "y": 40, "w": 10, "h": 10},
    {"k": "rect", "x": 20, "y": 42, "w": 10, "h": 10},
    {"k": "rect", "x": 35, "y": 44, "w": 10, "h": 10},
    {"k": "rect", "x": 50, "y": 46, "w": 10, "h": 10}]}]
TEXT, IMAGE, R0, R1, R2, R3 = 0, 1, 2, 3, 4, 5
SHOTS = os.environ.get("JUNOVIEW_RIBBON_SHOTS", "")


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
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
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
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _select(pg, i, shift=False):
    xy = pg.evaluate(
        "(i=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", i)
    if shift:
        pg.keyboard.down("Shift")
    pg.mouse.click(*xy)
    if shift:
        pg.keyboard.up("Shift")
    pg.wait_for_timeout(300)


def _tab(pg, name):
    pg.evaluate(f"document.querySelector('.rbn-tab[data-tab={name}]').click()")
    pg.wait_for_timeout(350)


def _box(pg, cid):
    return pg.evaluate(
        "(id=>{const e=document.getElementById(id);if(!e)return null;"
        "const r=e.getBoundingClientRect();"
        "return {x:r.x,y:r.y,r:r.right,b:r.bottom,w:r.width,h:r.height}})", cid)


def _row_state(pg):
    return pg.evaluate("""(()=>{const b=document.getElementById('edit-tools');
      return {over:b.scrollWidth>b.clientWidth+1,
        folded:[...b.querySelectorAll('.rbn-grp.rbn-folded')]
          .filter(g=>g.getClientRects().length).length,
        grown:[...b.querySelectorAll('.rbn-grp.rbn-grow')]
          .filter(g=>g.getClientRects().length).length,
        roomy:document.querySelector('.deck').classList.contains('erc-roomy')}
    })()""")


def _shot(pg, name):
    if SHOTS:
        pg.screenshot(path=os.path.join(SHOTS, name + ".png"),
                      clip={"x": 0, "y": 0,
                            "width": pg.viewport_size["width"], "height": 420})


def test_size_and_position_has_no_hole_and_source_comes_first(pg):
    _select(pg, TEXT)
    _tab(pg, "object")
    _shot(pg, "object-text-1300")
    lock, flip, ang = (_box(pg, c) for c in
                       ("fmt-lock", "fmt-rot", "fmt-geom-ang"))
    # a text box has nothing to flip: Lock position stands alone, two rows
    # tall, with the angle beside it
    assert flip["h"] == 0 and lock["h"] >= 48
    assert 0 <= ang["x"] - lock["r"] < 24
    assert pg.evaluate("document.getElementById('fmt-dup')"
                       ".closest('.rbn-grp').classList.contains('rbn-clones')")
    _select(pg, IMAGE)
    _tab(pg, "object")
    _shot(pg, "object-image-1300")
    # the two locks one over the other, then Flip, then the angle
    lock, ar, flip, ang = (_box(pg, c) for c in (
        "fmt-lock", "fmt-lockar", "fmt-rot", "fmt-geom-ang"))
    assert ar["y"] >= lock["b"] - 1 and abs(ar["x"] - lock["x"]) < 2
    assert flip["h"] >= 48 and 0 <= flip["x"] - ar["r"] < 24
    assert 0 <= ang["x"] - flip["r"] < 24
    # Source stands left of every other group on the tab
    assert pg.evaluate("""(()=>{const s=document.querySelector('.rbn-sources')
        .getBoundingClientRect().left;
      return [...document.querySelectorAll('.et-fmt .rbn-grp[data-tab=object]')]
        .filter(g=>g.getClientRects().length)
        .every(g=>g.getBoundingClientRect().left>=s)})()""")
    assert not _row_state(pg)["over"]


def test_style_for_a_picture_stands_two_rows_tall_on_a_laptop(pg):
    _select(pg, IMAGE)
    _tab(pg, "style")
    _shot(pg, "style-image-1300")
    assert _row_state(pg)["grown"] >= 2
    for cid in ("fmt-crop", "fmt-pic", "fmt-zoomcall", "fmt-shd"):
        assert _box(pg, cid)["h"] >= 48, cid
    assert _box(pg, "fmt-opcell")["h"] >= 48
    assert not _row_state(pg)["over"]


@pytest.mark.parametrize("pg", [1920, 2400], indirect=True)
def test_a_large_window_uses_the_width_and_never_folds(pg):
    for i, name in ((TEXT, "text"), (IMAGE, "image"), (R0, "shape")):
        _select(pg, i)
        for tab in ("object", "style"):
            _tab(pg, tab)
            _shot(pg, f"{tab}-{name}-{pg.viewport_size['width']}")
            st = _row_state(pg)
            assert not st["over"] and not st["folded"], (name, tab, st)
    _select(pg, IMAGE)
    _tab(pg, "object")
    st = _row_state(pg)
    # the room goes to buttons before it goes to larger type. At 1920 the
    # Align group (one object: "Align to the page") takes the width the
    # roomy rung used to; at 2400 there is room for both.
    align = pg.evaluate("(()=>{const g=document.getElementById('al-grp');"
                        "return !!g.getClientRects().length"
                        "&&!g.classList.contains('rbn-folded');})()")
    assert align, st
    assert st["grown"] >= 1, st
    if pg.viewport_size["width"] >= 2400:
        assert st["roomy"], st
    if st["roomy"]:
        assert pg.evaluate("parseFloat(getComputedStyle(document.getElementById"
                           "('fmt-lock')).fontSize)") > 13


def test_every_arrange_row_draws_its_own_symbol_in_words_you_can_read(pg):
    _select(pg, R0)
    _select(pg, R1, shift=True)
    _select(pg, R2, shift=True)
    _tab(pg, "object")
    pg.evaluate("document.getElementById('fmt-align-btn').click()")
    pg.wait_for_timeout(300)
    _shot(pg, "arrange-menu")
    rows = pg.evaluate("""[...document.querySelectorAll(
      '#fmt-align-menu [data-al]')].filter(b=>!b.hidden).map(b=>({
      k:b.getAttribute('data-al'),
      svg:b.querySelector('svg').innerHTML,
      px:parseFloat(getComputedStyle(b.querySelector('.sh-opt-t')).fontSize)}))""")
    assert len(rows) == 17
    assert len({r["svg"] for r in rows}) == len(rows)
    assert all(r["px"] >= 13 for r in rows)
    menu = _box(pg, "fmt-align-menu")
    assert menu["r"] <= pg.viewport_size["width"]


def test_arrange_in_a_grid_takes_columns_and_rows(pg):
    for i, k in enumerate((R0, R1, R2, R3)):
        _select(pg, k, shift=i > 0)
    _tab(pg, "object")
    pg.evaluate("document.getElementById('fmt-align-btn').click()")
    pg.wait_for_timeout(300)
    assert pg.input_value("#ar-cols") == "2"
    assert pg.input_value("#ar-rows") == "2"
    pg.click("#ar-cols")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("4")
    pg.wait_for_timeout(100)
    assert pg.input_value("#ar-cols") == "4"
    assert pg.input_value("#ar-rows") == "1"
    pg.click("#ar-rows")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("4")
    pg.wait_for_timeout(100)
    assert pg.input_value("#ar-cols") == "1"
    pg.click("#ar-cols")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("4")
    pg.wait_for_timeout(100)
    pg.click('[data-al="o:grid"]')
    pg.wait_for_timeout(400)
    tops = pg.evaluate("""[2,3,4,5].map(i=>Math.round(document.querySelector(
      '.annot-layer .an-item[data-idx="'+i+'"]').getBoundingClientRect().top))""")
    assert max(tops) - min(tops) <= 2, tops   # four columns, one row
