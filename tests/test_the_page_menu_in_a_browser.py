"""The right-click menu on the bare page is for putting things on it.

Paste leads; then Body, Heading 1, Heading 2, Heading 3, Image and Flip
book; then Shapes, Icons, Line, Arrow and Draw; the guides and the comment
row after them, everything else behind More. A heading is placed where the
right-click was, with the caret in it; Shapes opens its gallery at the
pointer; Line arms the line tool; and a right-click on the bare page with an
object selected lets go of it, so the menu is the page's.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import (
    ROOT,
    deck,
    import_library,
    launch,
    library_file,
    open_page,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

NAME = "Menu deck"


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[deck(NAME, 3)])
    yield url, lib
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    url, lib = site
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    _ctx, pg, errors = open_page(browser, url)
    import_library(pg, lib)
    pg.evaluate("(n) => SemApp.deckChoose(n)", NAME)
    pg.wait_for_function(
        "document.querySelector('#deck-stage .annot-layer')", timeout=20000)
    time.sleep(0.8)
    yield pg
    assert not errors, errors
    browser.close()
    pw.stop()


def _at(page, x, y):
    """A point on the slide, in page percentages."""
    return page.evaluate("""([x,y]) => {const r=document.querySelector(
      '#deck-stage .annot-layer').getBoundingClientRect();
      return [r.left+r.width*x/100, r.top+r.height*y/100];}""", [x, y])


def _menu(page, x=50, y=80):
    page.mouse.click(*_at(page, x, y), button="right")
    page.wait_for_selector("#canvas-menu")
    time.sleep(0.2)


def _row(page, text):
    c = page.evaluate("""t => {const b=[...document.querySelectorAll(
      '#canvas-menu button')].find(b=>b.textContent.trim().indexOf(t)===0);
      if(!b) return null;const r=b.getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2];}""", text)
    assert c, text
    return c


def test_the_page_menu_leads_with_paste_then_the_things_to_add(page):
    _menu(page)
    rows = page.evaluate("""() => [...document.querySelector('#canvas-menu')
      .children].filter(e=>!e.classList.contains('cm-more'))
      .map(e=>e.classList.contains('hd-lab')?'# '+e.textContent.trim()
        :[...e.childNodes].filter(k=>k.nodeType===3)
          .map(k=>k.textContent).join('').trim())""")
    heads = [r[2:] for r in rows if r.startswith("# ")]
    assert heads == ["paste", "add to this slide", "shapes and lines",
                     "guides", "review"], rows
    body = [r for r in rows if not r.startswith("# ")]
    want = ["Body", "Heading 1", "Heading 2", "Heading 3", "Image",
            "Flip book", "Shapes", "Icons", "Line", "Arrow", "Draw"]
    at = body.index("Body")
    assert body[at:at + len(want)] == want, body
    assert body[0].startswith("Paste"), body
    # the rest is one click away, behind More
    assert page.evaluate(
        "!!document.querySelector('#canvas-menu .cm-moret')")
    assert page.evaluate("""() => [...document.querySelectorAll(
      '#canvas-menu .cm-more .hd-lab')].map(h=>h.textContent.trim())
      .indexOf('slide')>=0""")


def test_a_heading_goes_where_the_right_click_was(page):
    n0 = page.evaluate(
        "document.querySelectorAll('#deck-stage .an-item').length")
    _menu(page, 30, 72)
    page.mouse.click(*_row(page, "Heading 1"))
    time.sleep(0.5)
    assert page.evaluate(
        "document.querySelectorAll('#deck-stage .an-item').length") == n0 + 1
    page.keyboard.type("Findings")
    time.sleep(0.3)
    box = page.evaluate("""() => {const items=[...document.querySelectorAll(
      '#deck-stage .an-item')];const e=items.find(i=>i.querySelector('.an-tx')
      &&i.querySelector('.an-tx').textContent.trim()==='Findings');
      if(!e) return null;
      const l=document.querySelector('#deck-stage .annot-layer')
        .getBoundingClientRect(),r=e.getBoundingClientRect();
      return [(r.left-l.left)/l.width*100,(r.top-l.top)/l.height*100,
        parseFloat(getComputedStyle(e.querySelector('.an-tx')).fontWeight)]}""")
    assert box, "the typed words are not in a new box"
    assert box[0] == pytest.approx(30, abs=2)
    assert box[1] == pytest.approx(72, abs=2)
    assert box[2] >= 600            # Heading 1 is bold


def test_shapes_opens_its_gallery_at_the_pointer(page):
    _menu(page, 60, 78)
    pt = _at(page, 60, 78)
    page.mouse.click(*_row(page, "Shapes"))
    time.sleep(0.5)
    r = page.evaluate("""() => {const p=document.getElementById(
      'shape-strip-all');if(!p||p.hidden) return null;
      const b=p.getBoundingClientRect();
      return [b.left,b.top,b.width,b.height,
        p.querySelectorAll('.fx-tile').length];}""")
    assert r, "the shapes gallery did not open"
    assert r[4] > 5
    # at the pointer, or pulled in just enough to fit the window
    vw, vh = page.evaluate("[innerWidth, innerHeight]")
    assert r[0] == pytest.approx(min(pt[0], vw - r[2] - 8), abs=2)
    assert r[1] == pytest.approx(min(pt[1], vh - r[3] - 8), abs=2)
    page.keyboard.press("Escape")


def test_line_arms_the_line_tool(page):
    _menu(page)
    page.mouse.click(*_row(page, "Line"))
    time.sleep(0.3)
    assert page.evaluate("""document.querySelector('#deck-stage .annot-layer')
      .classList.contains('tool-line')""")
    page.keyboard.press("Escape")


def test_a_right_click_on_the_bare_page_lets_go_of_the_selection(page):
    # pick the title box, then right-click well away from it
    page.mouse.click(*_at(page, 50, 35))
    time.sleep(0.3)
    assert page.evaluate(
        "document.querySelectorAll('#deck-stage .an-item.sel').length") == 1
    _menu(page, 50, 85)
    heads = page.evaluate("""() => [...document.querySelectorAll(
      '#canvas-menu .hd-lab')].map(h=>h.textContent.trim())""")
    assert heads[0] == "paste" and "add to this slide" in heads, heads
    assert page.evaluate(
        "document.querySelectorAll('#deck-stage .an-item.sel').length") == 0
