"""A press on another object closes the box being typed in, driven in
Chromium against the real app server.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``. The line is pinned as text in
tests/test_the_editor_holds_the_keyboard.py.

The canvas's press handler calls preventDefault on every mousedown, which
also stops the browser moving focus, and it returns the keys to the page
only from something outside the slide. A box being typed in must keep the
keys only for a press on itself. Otherwise, after typing in code box B, a
click on code box A selects A while B's textarea stays open with the keys,
and Enter (open the selected box) types a newline into B.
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
def app(browser, tmp_path):
    slides = [{"layout": "blank", "sid": "s0", "annots": [
        {"k": "code", "x": 5, "y": 8, "w": 40, "lang": "python",
         "text": "a = 1"},
        {"k": "code", "x": 55, "y": 8, "w": 40, "lang": "javascript",
         "text": "b = 2"},
        {"k": "text", "x": 5, "y": 60, "w": 40, "text": "words"},
        # an HTML box, whose source is typed in a textarea of the same kind,
        # is closed by the same rule
        {"k": "html", "x": 55, "y": 55, "w": 40, "h": 30,
         "html": "<p>hello</p>"},
    ]}]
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
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url, wait_until="load")
    pg.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    pg.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_selector(".an-code[data-idx='1']")
    pg.wait_for_timeout(600)
    try:
        yield pg, errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _centre(pg, sel):
    return pg.evaluate(
        "(s)=>{const r=document.querySelector(s).getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]}", sel)


def _typing_in(pg):
    """the item whose editor has the keys, and what it holds"""
    return pg.evaluate(
        "(()=>{const a=document.activeElement,"
        "i=a&&a.closest&&a.closest('.an-item');"
        "return i?[i.dataset.idx,a.value!==undefined?a.value"
        ":a.textContent]:null})()")


def _type_into_code(pg, i, text):
    x, y = _centre(pg, f".an-code[data-idx='{i}'] .an-code-pre")
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(250)
    pg.keyboard.press("Control+a")
    pg.keyboard.insert_text(text)
    pg.wait_for_timeout(200)
    assert _typing_in(pg) == [str(i), text]


def test_enter_opens_the_code_box_you_clicked(app):
    pg, errs = app
    _type_into_code(pg, 1, "b = 3")
    pg.mouse.click(*_centre(pg, ".an-code[data-idx='0']"))
    pg.wait_for_timeout(300)
    # the box left is closed, its words kept
    assert pg.evaluate("document.querySelectorAll('.an-code-ta').length") == 0
    assert "b = 3" in pg.evaluate(
        "document.querySelector(\".an-code[data-idx='1'] code\").textContent")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert _typing_in(pg) == ["0", "a = 1"]
    assert not errs


def test_a_text_box_clicked_from_a_code_box_takes_the_selection(app):
    pg, errs = app
    _type_into_code(pg, 0, "a = 5")
    pg.mouse.click(*_centre(pg, ".an-item[data-idx='2']"))
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.querySelectorAll('.an-code-ta').length") == 0
    assert pg.evaluate(
        "document.querySelector(\".an-item[data-idx='2']\")"
        ".classList.contains('sel')")
    # and Enter opens the text box, not the code box left behind
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    got = _typing_in(pg)
    assert got and got[0] == "2", got
    assert not errs


# ---- An HTML box's source is closed by the same rule ----

def _type_into_html(pg, text):
    pg.mouse.dblclick(*_centre(pg, ".an-html[data-idx='3']"))
    pg.wait_for_timeout(250)
    assert pg.evaluate("document.activeElement.className") == "an-html-ta"
    pg.keyboard.press("Control+a")
    pg.keyboard.insert_text(text)
    pg.wait_for_timeout(200)
    assert _typing_in(pg) == ["3", text]


def test_an_html_box_left_for_a_code_box_closes(app):
    pg, errs = app
    _type_into_html(pg, "<p>changed</p>")
    pg.mouse.click(*_centre(pg, ".an-code[data-idx='0']"))
    pg.wait_for_timeout(400)
    # the source is closed, its HTML kept and drawn
    assert pg.evaluate("document.querySelectorAll('.an-html-ta').length") == 0
    assert "changed" in pg.evaluate(
        "document.querySelector(\".an-html[data-idx='3'] iframe\")"
        ".getAttribute('srcdoc')")
    # and Enter opens the code box pressed, not the HTML box left behind
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert _typing_in(pg) == ["0", "a = 1"]
    assert not errs


def test_a_press_on_the_bare_page_closes_an_html_box(app):
    pg, errs = app
    _type_into_html(pg, "<p>bare</p>")
    r = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer')"
                    ".getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()")
    pg.mouse.click(r[0] + r[2] * 0.30, r[1] + r[3] * 0.40)   # nothing there
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.querySelectorAll('.an-html-ta').length") == 0
    assert pg.evaluate("document.activeElement.tagName") != "TEXTAREA"
    assert "bare" in pg.evaluate(
        "document.querySelector(\".an-html[data-idx='3'] iframe\")"
        ".getAttribute('srcdoc')")
    assert not errs
