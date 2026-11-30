"""Runnable R code, driven in Chromium against the real app server, with
the real webR.

An R box runs as a Python one does: webR in the same sandboxed frame, each
top-level expression printed as R's console prints it, an error said and
the run stopped there, a presentation's boxes sharing their variables, a
plot kept as a picture, and a package that library() names installed from
webR's repository first.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``. It
downloads webR from its CDN (skipped when that cannot be reached). The
lines are pinned as text in tests/test_code_run.py.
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


def _box(y, text):
    return {"k": "code", "x": 8, "y": y, "w": 70, "lang": "r", "run": 1,
            "text": text}


@pytest.fixture
def deck(browser, tmp_path):
    """Three R boxes on one slide, top to bottom: the console, the shared
    variable it sets read by the next, and a plot. Each is clear of what
    the one above prints: a box that has been run stands over the next
    where they meet, and a click meant for the next would select it."""
    slides = [{"layout": "blank", "sid": "s0", "annots": [
        _box(6, "x <- c(3, 4)\nsum(x)\nmessage(\"note\")\ninvisible(5)\n"
                "as.integer(\"a\")\nprint(\"hi\")\nstop(\"boom\")\n"
                "print(\"never\")"),
        _box(52, "f <- function(n) n * 2\nf(sum(x))"),
        _box(74, "plot(1:10)")]}]
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": slides}]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    ctx = browser.new_context(viewport={"width": 1366, "height": 900})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url, wait_until="load")
    pg.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    pg.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_selector(".annot-layer .an-code")
    pg.wait_for_timeout(500)
    try:
        yield {"pg": pg, "tmp": tmp_path}
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


OUTS = ("[...document.querySelectorAll('.annot-layer .an-code')].map(e=>{"
        "const o=e.querySelector('.an-code-out');"
        "return o?{t:o.innerText,bad:o.classList.contains('bad'),"
        "img:o.querySelectorAll('img.an-code-fig').length}:null})")
IDLE = ("![...document.querySelectorAll('.annot-layer .an-code-out')]"
        ".some(o=>o.classList.contains('busy'))")


def _select(pg, n=0):
    b = pg.evaluate(
        "(n=>{const r=document.querySelectorAll('.annot-layer .an-code "
        ".an-code-pre')[n].getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})(" + str(n) + ")")
    pg.mouse.click(*b)
    pg.wait_for_timeout(400)


def _wait(pg):
    pg.wait_for_timeout(300)
    pg.wait_for_function(IDLE, timeout=240000)
    pg.wait_for_timeout(500)
    outs = pg.evaluate(OUTS)
    for o in outs:
        if o and ("did not start" in o["t"] or "could not load" in o["t"]):
            pytest.skip("webR could not be downloaded here: " + o["t"])
    return outs


def test_r_runs_as_its_console_and_shares_its_variables(deck):
    pg = deck["pg"]
    _select(pg)
    # R is a language that runs: the tab offers Run, and its language
    assert pg.evaluate(
        "document.getElementById('cb-run').getClientRects().length")
    assert pg.input_value("#cb-lang") == "r"
    pg.click("#cb-runall")
    outs = _wait(pg)
    first = outs[0]
    # visible values printed, invisible() not, message() and a warning
    # said where they happen, and the run stopped at the error
    assert first["t"] == (
        "[1] 7\nnote\nWarning: NAs introduced by coercion\n[1] NA\n"
        "[1] \"hi\"\nError: boom")
    assert first["bad"]
    # Run all stopped there too, as a notebook's does
    assert outs[1] is None and outs[2] is None
    # the next box reads the x the first one set
    _select(pg, 1)
    pg.click("#cb-run")
    outs = _wait(pg)
    assert outs[1]["t"] == "[1] 14" and not outs[1]["bad"]
    # a plot comes back as a picture, kept with the presentation
    _select(pg, 2)
    pg.click("#cb-run")
    outs = _wait(pg)
    assert outs[2]["img"] == 1
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(1500)
    saved = json.loads((deck["tmp"] / _PROJECT_FILE).read_text("utf-8"))
    plot = saved["presentations"][0]["slides"][0]["annots"][2]
    assert plot["out"]["ok"] and len(plot["out"]["img"]) == 1
    # Restart forgets x
    _select(pg, 1)
    pg.click("#cb-restart")
    pg.wait_for_timeout(300)
    pg.click("#cb-run")
    outs = _wait(pg)
    assert outs[1]["bad"]
    assert outs[1]["t"] == "Error: object 'x' not found"
    # an error inside a function names its call, as R's console does
    _select(pg, 1)
    pg.mouse.dblclick(*pg.evaluate(
        "(()=>{const r=document.querySelectorAll('.annot-layer .an-code "
        ".an-code-pre')[1].getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})()"))
    pg.wait_for_selector(".annot-layer .an-code-ta")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("g <- function(v) log(v)\ng(\"a\")")
    pg.keyboard.press("Shift+Enter")
    outs = _wait(pg)
    assert outs[1]["t"] == ("Error in log(v) : non-numeric argument to "
                            "mathematical function")


def test_a_package_library_names_is_installed_first(deck):
    pg = deck["pg"]
    # the first box, retyped to load a package from webR's repository:
    # double-click into it, select all, type, Shift+Enter
    b = pg.evaluate(
        "(()=>{const r=document.querySelector('.annot-layer .an-code "
        ".an-code-pre').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.dblclick(*b)
    pg.wait_for_selector(".annot-layer .an-code-ta")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("library(jsonlite)\ntoJSON(list(a = 1))")
    pg.keyboard.press("Shift+Enter")
    outs = _wait(pg)
    # (jsonlite's own print method ends the line with a space)
    assert outs[0]["t"] == "{\"a\":[1]} ", outs[0]
    assert not outs[0]["bad"]
