"""Text > Code is a tool, like Table, driven in Chromium against the real
app server.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``. The
lines are pinned as text in tests/test_code_boxes.py.

The tile arms the tool: a click on the slide puts a box of the usual width
there, kept on the page and open to type in; a drag sets its width; Escape,
or pressing the tile again, puts the tool down.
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


@pytest.fixture
def pg(browser, tmp_path):
    slides = [{"layout": "blank", "sid": "s0", "annots": [
        {"k": "text", "x": 6, "y": 5, "w": 80, "text": "A title"}]}]
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": slides}]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    ctx = browser.new_context(viewport={"width": 1366, "height": 768})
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
    page.wait_for_selector(".annot-layer .an-item")
    page.evaluate("[...document.querySelectorAll('.rbn-tab,[role=tab]')]"
                  ".find(t=>/^\\s*Text\\s*$/.test(t.textContent))?.click()")
    page.wait_for_timeout(400)
    try:
        yield page
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _tile(pg):
    return pg.evaluate(
        "(()=>{const r=document.getElementById('dc-code')"
        ".getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")


def _at(pg, fx, fy):
    r = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer')"
                    ".getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()")
    return r[0] + r[2] * fx, r[1] + r[3] * fy


def _arm(pg):
    pg.mouse.click(*_tile(pg))
    pg.wait_for_timeout(300)
    assert pg.evaluate(
        "document.getElementById('dc-code').getAttribute('aria-pressed')") \
        == "true"
    assert "Code box" in pg.evaluate(
        "document.getElementById('et-status').innerText")


def _boxes(pg):
    return pg.evaluate(
        "[...document.querySelectorAll('.annot-layer .an-code')].map(e=>"
        "[parseFloat(e.style.left),parseFloat(e.style.top),"
        "parseFloat(e.style.width),e.classList.contains('an-editing')])")


def test_a_click_puts_a_code_box_there_ready_to_type(pg):
    assert _boxes(pg) == []   # arming alone places nothing
    _arm(pg)
    assert _boxes(pg) == []
    pg.mouse.click(*_at(pg, 0.30, 0.55))
    pg.wait_for_timeout(400)
    [(x, y, w, editing)] = _boxes(pg)
    assert abs(x - 30) < 1 and abs(y - 55) < 1 and w == 30 and editing
    assert pg.evaluate("document.activeElement.className") == "an-code-ta"
    # the tool is put down after one box
    assert pg.evaluate(
        "document.getElementById('dc-code').getAttribute('aria-pressed')") \
        == "false"


def test_a_click_by_the_edge_keeps_the_box_on_the_page(pg):
    _arm(pg)
    pg.mouse.click(*_at(pg, 0.95, 0.40))
    pg.wait_for_timeout(400)
    [(x, _y, w, _e)] = _boxes(pg)
    assert x + w <= 98.01


def test_a_drag_sets_its_width(pg):
    _arm(pg)
    x0, y0 = _at(pg, 0.10, 0.80)
    x1, y1 = _at(pg, 0.70, 0.83)
    pg.mouse.move(x0, y0)
    pg.mouse.down()
    for k in range(1, 11):
        pg.mouse.move(x0 + (x1 - x0) * k / 10, y0 + (y1 - y0) * k / 10)
    pg.mouse.up()
    pg.wait_for_timeout(400)
    [(x, y, w, editing)] = _boxes(pg)
    assert abs(x - 10) < 1 and abs(y - 80) < 1 and abs(w - 60) < 1
    assert editing


def test_escape_or_the_tile_again_puts_the_tool_down(pg):
    _arm(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    pressed = ("document.getElementById('dc-code')"
               ".getAttribute('aria-pressed')")
    assert pg.evaluate(pressed) == "false"
    _arm(pg)
    pg.mouse.click(*_tile(pg))   # the tile moves when the Drawing group shows
    pg.wait_for_timeout(300)
    assert pg.evaluate(pressed) == "false"
    pg.mouse.click(*_at(pg, 0.5, 0.6))
    pg.wait_for_timeout(300)
    assert _boxes(pg) == []


# ---- Text > HTML is the same kind of tool --------------------------

def _html_boxes(pg):
    return pg.evaluate(
        "[...document.querySelectorAll('.annot-layer .an-html')].map(e=>"
        "[parseFloat(e.style.left),parseFloat(e.style.top),"
        "parseFloat(e.style.width),parseFloat(e.style.height),"
        "e.classList.contains('an-editing')])")


def test_an_html_box_goes_where_you_click_or_as_big_as_you_drag(pg):
    tile = pg.evaluate(
        "(()=>{const r=document.getElementById('dc-html')"
        ".getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
    pressed = ("document.getElementById('dc-html')"
               ".getAttribute('aria-pressed')")
    pg.mouse.click(*tile)
    pg.wait_for_timeout(300)
    assert pg.evaluate(pressed) == "true"
    assert "HTML box" in pg.evaluate(
        "document.getElementById('et-status').innerText")
    assert _html_boxes(pg) == []          # arming alone places nothing
    # a click by the right edge: the usual size, kept on the page
    pg.mouse.click(*_at(pg, 0.90, 0.30))
    pg.wait_for_timeout(400)
    [(x, y, w, h, editing)] = _html_boxes(pg)
    assert (w, h) == (50, 45) and x + w <= 98.01 and abs(y - 30) < 1
    assert editing
    assert pg.evaluate("document.activeElement.className") == "an-html-ta"
    assert pg.evaluate(pressed) == "false"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    # a drag sets both its width and its height
    tile = pg.evaluate(
        "(()=>{const r=document.getElementById('dc-html')"
        ".getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*tile)
    pg.wait_for_timeout(300)
    x0, y0 = _at(pg, 0.10, 0.50)
    x1, y1 = _at(pg, 0.40, 0.80)
    pg.mouse.move(x0, y0)
    pg.mouse.down()
    for k in range(1, 11):
        pg.mouse.move(x0 + (x1 - x0) * k / 10, y0 + (y1 - y0) * k / 10)
    pg.mouse.up()
    pg.wait_for_timeout(400)
    boxes = _html_boxes(pg)
    assert len(boxes) == 2
    x, y, w, h, editing = boxes[1]
    assert abs(x - 10) < 1 and abs(y - 50) < 1
    assert abs(w - 30) < 1 and abs(h - 30) < 1 and editing
