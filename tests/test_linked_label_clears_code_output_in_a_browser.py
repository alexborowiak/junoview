"""The label under a selected clone never covers what it shows.

The label ("Clone · 1 other · Same look") must not hide what runnable
code printed. Add a clone puts the clone a step up and across, over the
box it copies, and selects it; the clone's bottom is inside the first
box's output row, so its label would land on that output. The clone also
has a stored height, which a code box never draws: once it ran, or gained
a line, its label would sit inside it, over its own output.

Driven in Chromium: the label is under the selected object, at its left,
clear of every other code box that has output; it follows a Run and a new
line; a caption's and a shape's label still sit just under them.

Opt in with JUNOVIEW_BROWSER_TESTS=1 (tests/pwshim stands in for
Playwright where it is not installed).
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


#: runnable code that has run (its output kept, as a Run leaves it), a
#: caption, a shape, and JavaScript that has not run yet
SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "code", "x": 10, "y": 20, "w": 40, "lang": "python", "run": 1,
         "text": "nums = [3, 1, 4, 1, 5, 9]\nprint(sorted(nums))",
         "out": {"ok": True, "t": "[1, 1, 3, 4, 5, 9]\n"}},
        {"k": "text", "x": 60, "y": 10, "w": 30, "text": "Caption one",
         "size": 4},
        {"k": "rect", "x": 60, "y": 55, "w": 20, "h": 12},
        {"k": "code", "x": 10, "y": 62, "w": 40, "lang": "javascript",
         "run": 1, "text": "console.log([3, 1, 4, 1, 5, 9].sort())"}]}]


@pytest.fixture
def app(browser, tmp_path):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": SLIDES}]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    ctx = browser.new_context(viewport={"width": 1920, "height": 1000})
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
    pg.wait_for_selector(".annot-layer .an-code-out")
    pg.wait_for_timeout(500)
    try:
        yield pg
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _item(pg, i):
    xy = pg.evaluate(
        "(i=>{const e=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]');const r=(e.querySelector('.an-code-pre')||e)"
        ".getBoundingClientRect();return [r.x+Math.min(14,r.width/2),"
        "r.y+Math.min(10,r.height/2)]})", i)
    pg.mouse.click(*xy)
    pg.wait_for_timeout(350)


def _clone(pg):
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=object]')"
                ".click()")
    pg.wait_for_timeout(300)
    pg.click("#fmt-cmp-add")
    pg.wait_for_timeout(500)


def _sel(pg):
    return pg.evaluate("[...document.querySelectorAll('.annot-layer "
                       ".an-item.sel')].map(e=>+e.dataset.idx)")


RECTS = ("(()=>{const R=e=>{const r=e.getBoundingClientRect();"
         "return [r.left,r.top,r.right,r.bottom];},"
         "c=document.querySelector('.annot-layer .an-cmpchip'),o={};"
         "document.querySelectorAll('.annot-layer .an-item').forEach(e=>{"
         "const x=e.querySelector(':scope>.an-code-out');"
         "o[e.dataset.idx]={box:R(e),out:x?R(x):null};});"
         "return {chip:c?R(c):null,text:c?c.innerText.trim():'',items:o};})()")


def _meet(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def _check_under(pg):
    """the label under the selected object, at its left, clear of every
    other code box; returns the selected index and the page's rects"""
    sel = _sel(pg)
    assert len(sel) == 1, sel
    r = pg.evaluate(RECTS)
    chip, box = r["chip"], r["items"][str(sel[0])]["box"]
    assert chip, "no linked-to label"
    assert box[3] <= chip[1], (box, chip)
    assert abs(chip[0] - box[0]) < 1.5, (box, chip)
    for i, it in r["items"].items():
        if int(i) != sel[0] and it["out"] is not None:
            assert not _meet(chip, it["box"]), (i, it, chip)
    return sel[0], r


def test_a_new_clones_label_never_covers_the_codes_output(app):
    pg = app
    _item(pg, 0)
    _clone(pg)
    # the clone is selected, beside the first box and over nothing
    i, r = _check_under(pg)
    assert i == 4 and r["text"] == "One clone", (i, r)
    for k, it in r["items"].items():
        assert k == "4" or not _meet(r["items"]["4"]["box"], it["box"]), (k, r)
    out = r["items"]["0"]["out"]
    assert not _meet(r["chip"], out), (r["chip"], out)
    assert pg.evaluate("document.querySelector('.annot-layer .an-item"
                       "[data-idx=\"0\"] .an-code-out').innerText.trim()"
                       ) == "[1, 1, 3, 4, 5, 9]"
    # what is on top at the middle of the output is the output
    assert pg.evaluate(
        "(()=>{const o=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"0\"] .an-code-out'),r=o.getBoundingClientRect(),"
        "h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);"
        "return !!h&&o.contains(h);})()")
    # the first one, chosen from the label's list (Clones > Copies):
    # its label is under its own output, and close
    pg.click(".annot-layer .an-cmpchip")
    pg.wait_for_timeout(300)
    pg.click(".linkpane-tab[data-linktab=copies]")
    pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#linkpane-body .lp-copy:not(.on)')"
                ".click()")
    pg.wait_for_timeout(400)
    i, r = _check_under(pg)
    assert i == 0
    assert r["chip"][1] <= r["items"]["0"]["out"][3] + 14


@pytest.mark.parametrize("idx", [1, 2])
def test_a_caption_and_a_shape_keep_the_label_just_under(app, idx):
    pg = app
    _item(pg, idx)
    _clone(pg)
    i, r = _check_under(pg)
    # just under it, or under the code box its place is over
    under = [b["box"][3] for k, b in r["items"].items()
             if int(k) == i or b["out"] is not None
             and b["box"][0] < r["chip"][2] and b["box"][2] > r["chip"][0]
             and b["box"][3] <= r["chip"][1]]
    assert r["chip"][1] <= max(under) + 14, r


def test_the_label_follows_a_run_and_a_new_line(app):
    pg = app
    _item(pg, 3)
    _clone(pg)
    i, r = _check_under(pg)
    assert i == 4 and r["items"]["4"]["out"] is None
    # Run, down the clone's side: the output arrives in place
    pg.click(".annot-layer .an-item[data-idx='4'] .an-code-side")
    pg.wait_for_function(
        "(()=>{const o=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"4\"] .an-code-out:not(.busy)');"
        "return !!o&&/1, ?1, ?3/.test(o.innerText);})()", timeout=30000)
    pg.wait_for_timeout(300)
    _, r2 = _check_under(pg)
    assert r2["chip"][1] >= r2["items"]["4"]["out"][3], r2
    assert r2["chip"][1] <= r2["items"]["4"]["out"][3] + 14, r2
    # a new line typed makes it taller: the label keeps under it
    xy = pg.evaluate(
        "(()=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"4\"] .an-code-pre').getBoundingClientRect();"
        "return [r.x+20,r.y+r.height/2];})()")
    pg.mouse.dblclick(*xy)
    pg.wait_for_selector(".annot-layer .an-code-ta")
    pg.keyboard.press("Control+End")
    pg.keyboard.press("Enter")
    pg.keyboard.type("x = 2")
    pg.wait_for_timeout(200)
    _, r3 = _check_under(pg)
    assert r3["items"]["4"]["box"][3] > r2["items"]["4"]["box"][3] + 5
    assert r3["chip"][1] <= r3["items"]["4"]["box"][3] + 14, r3
