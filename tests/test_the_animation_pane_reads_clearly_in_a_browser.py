"""The Animation pane opens on Order, names each code box by its first line,
and the slide numbers every click an object has. Driven in Chromium against
the real app server.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json
import os
import threading
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState


def _need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")


@pytest.fixture(scope="module")
def browser():
    _need_browser()
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    try:
        try:
            b = pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"Chromium will not launch here: {e}")
        yield b
        b.close()
    finally:
        pw.stop()


#: a slide of code boxes that run on clicks, one that also fades in first,
#: one that is simply there, and a caption that leaves
SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "code", "x": 8, "y": 10, "w": 36, "lang": "javascript",
         "run": 1, "text": "function test(a){\n  return a + 3;\n}",
         "anim": {"type": "fade", "order": 0},
         "focus": {"at": 1, "fx": "run"}},
        {"k": "code", "x": 54, "y": 30, "w": 36, "lang": "javascript",
         "run": 1, "text": "6 * 7", "focus": {"at": 2, "fx": "run"}},
        {"k": "code", "x": 8, "y": 60, "w": 36, "lang": "javascript",
         "run": 1, "text": "1 + 1"},
        {"k": "text", "x": 54, "y": 75, "w": 30, "text": "Caption one",
         "size": 4, "out": 3}]}]


@pytest.fixture
def pg(browser, tmp_path):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": SLIDES}]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    ctx = browser.new_context(viewport={"width": 1600, "height": 950})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    page = ctx.new_page()
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(url, wait_until="load")
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    page.evaluate("SemApp.deckChoose('talk')")
    page.wait_for_selector(".annot-layer .an-code")
    page.wait_for_timeout(500)
    try:
        yield page
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _open_pane(pg):
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_timeout(400)


def _tab(pg):
    return pg.evaluate(
        "['ord','cfg'].filter(t=>document.getElementById('animpane-tab-'+t)"
        ".getAttribute('aria-selected')==='true')[0]")


def _rows(pg):
    return pg.evaluate(
        "[...document.querySelectorAll('#animpane-body .anim-step')].map(r=>"
        "[r.querySelector('.anim-num').textContent,"
        "r.querySelector('.anim-name').textContent,"
        "(r.querySelector('.anim-tag')||{}).textContent||'',"
        "[...r.querySelectorAll('.anim-mini')].map(b=>b.textContent)])")


def _badges(pg):
    return pg.evaluate(
        "[...document.querySelectorAll('.annot-layer .an-item[data-idx]')]"
        ".map(e=>{const b=e.querySelector(':scope>.an-buildno');"
        "return [e.dataset.idx,b?b.textContent:null,"
        "b?getComputedStyle(b).display:null]})")


def test_the_pane_opens_on_order_with_named_rows(pg):
    _open_pane(pg)
    assert _tab(pg) == "ord"
    assert pg.evaluate("document.getElementById('animpane-body').hidden") \
        is False
    rows = _rows(pg)
    names = [r[1] for r in rows]
    assert "item" not in " ".join(names)
    assert names == ["Code: function test(a){",
                     "Code: function test(a){",
                     "Code: 6 * 7",
                     "Caption one"]
    assert [r[0] for r in rows] == ["1", "2", "3", "4"]
    assert [r[2] for r in rows][1:] == ["Run the code", "Run the code",
                                        "Leaves: Fade"]
    # every row's last button is Remove
    assert all(r[3][-1] == "✕ Remove" for r in rows), rows
    assert pg.evaluate(
        "document.querySelector('#animpane-body .anim-key').textContent") \
        == "Press a row to change it, or drag it to move it."
    # switch to Configure, close, reopen: back on Order
    pg.evaluate("document.getElementById('animpane-tab-cfg').click()")
    assert _tab(pg) == "cfg"
    _open_pane(pg)
    _open_pane(pg)
    assert _tab(pg) == "ord"


def test_the_slide_numbers_every_click(pg):
    _open_pane(pg)
    b = {i: (t, d) for i, t, d in _badges(pg)}
    assert b["0"] == ("1 ▸2", "flex")
    assert b["1"] == ("▸3", "flex")
    assert b["2"] == (None, None)
    assert b["3"] == ("✕4", "flex")
    # shut, the badges go
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_timeout(300)
    assert {d for _, _, d in _badges(pg) if d} == {"none"}


def test_pointing_at_a_row_lights_its_object(pg):
    _open_pane(pg)
    pg.hover("#animpane-body .anim-step:nth-child(3) .anim-name")
    pg.wait_for_timeout(150)
    lit = pg.evaluate(
        "[...document.querySelectorAll('.annot-layer .an-rowhot')]"
        ".map(e=>e.dataset.idx)")
    assert lit == ["1"]
    pg.mouse.move(5, 5)
    pg.wait_for_timeout(150)
    assert pg.evaluate(
        "document.querySelectorAll('.annot-layer .an-rowhot').length") == 0


def test_configure_says_where_the_object_is_in_the_order(pg):
    _open_pane(pg)
    pg.click("#animpane-body .anim-step:nth-child(1) .anim-name")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('animpane-tab-cfg').click()")
    pg.wait_for_timeout(200)
    cfg = pg.evaluate(
        "({who:document.querySelector('#animpane-cfg .cfg-who').textContent,"
        "clicks:document.querySelector('#animpane-cfg .cfg-clicks')"
        ".textContent,heads:[...document.querySelectorAll("
        "'#animpane-cfg .anim-h')].map(h=>h.textContent),"
        "chips:[...document.querySelectorAll('#animpane-cfg .cfg-chip')]"
        ".map(c=>c.textContent.trim())})")
    assert "Code: function test(a){" in cfg["who"]
    assert cfg["clicks"] == ("Click 1 arrives (Fade), "
                             "Click 2 the code runs")
    assert "point it out, on a click" in cfg["heads"]
    assert "the whole slide" in cfg["heads"]
    assert "Run the code, click 2" in cfg["chips"]
    # a caption has no code to run, so it is not offered
    pg.evaluate("document.getElementById('animpane-tab-ord').click()")
    pg.click("#animpane-body .anim-step:nth-child(4) .anim-name")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('animpane-tab-cfg').click()")
    pg.wait_for_timeout(200)
    chips = pg.evaluate(
        "[...document.querySelectorAll('#animpane-cfg .cfg-chip')]"
        ".map(c=>c.textContent.trim())")
    assert "Run the code" not in chips
    assert pg.evaluate(
        "document.querySelector('#animpane-cfg .cfg-clicks').textContent"
        ) == "Click 4 leaves (Fade)"


def _cfg_chips(pg, words, under="#animpane-cfg"):
    return pg.evaluate(
        "(w=>[...document.querySelectorAll('" + under + " .cfg-chip')]"
        ".filter(c=>w.includes(c.textContent.trim()))"
        ".map(c=>[c.textContent.trim(),c.disabled,c.classList.contains('on')]))",
        words)


START = ["On click", "With previous", "After previous"]


def test_configure_follows_the_selection_not_the_last_one(pg):
    """A selection must sync the ribbon before the pane, because the start
    and leave chips copy the ribbon's buttons. Otherwise they show the
    previous selection: all three start chips greyed, none pressed."""
    _open_pane(pg)
    pg.evaluate("document.getElementById('animpane-tab-cfg').click()")
    # picked from the Order list
    pg.evaluate("document.getElementById('animpane-tab-ord').click()")
    pg.click("#animpane-body .anim-step:nth-child(1) .anim-name")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('animpane-tab-cfg').click()")
    pg.wait_for_timeout(200)
    assert _cfg_chips(pg, START) == [["On click", False, True],
                                     ["With previous", True, False],
                                     ["After previous", False, False]]
    assert "first click" in pg.evaluate(
        "[...document.querySelectorAll('#animpane-cfg .cfg-chip')]"
        ".find(c=>c.textContent.trim()==='With previous').title")
    # ...and clicked on the slide: the caption that leaves on click 4
    xy = pg.evaluate(
        "(()=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"3\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.keyboard.press("Escape")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(400)
    ways = ".cfg-fx:has(#cfg-fx-out)"
    assert _cfg_chips(pg, ["Stays", "Fade", "Disappear"], ways) == [
        ["Stays", False, False], ["Fade", False, True]]
    # let stay, it has the one word that sends it away, and that brings the
    # ways to go back
    pg.evaluate("(c=>c.click())([...document.querySelectorAll('" + ways
                + " .cfg-chip')].find(c=>c.textContent.trim()==='Stays'))")
    pg.wait_for_timeout(200)
    assert _cfg_chips(pg, ["Stays", "Disappear"]) == [
        ["Stays", False, True], ["Disappear", False, False]]
    pg.evaluate("(c=>c.click())([...document.querySelectorAll("
                "'#animpane-cfg .cfg-chip')]"
                ".find(c=>c.textContent.trim()==='Disappear'))")
    pg.wait_for_timeout(200)
    assert _cfg_chips(pg, ["Stays", "Fade"], ways) == [
        ["Stays", False, False], ["Fade", False, True]]
