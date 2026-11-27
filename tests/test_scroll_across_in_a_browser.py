"""The slides across, in a real Chromium.

A deck of twenty-four slides in twelve sections. View > Across from Scroll
view off: one click, the pages side by side, each as tall as the view; the
wheel goes along the row and settles on the slide in the middle; Left and
Right step the slides and bring the one you are on to the middle. The
thumbnails along the bottom are up by default, in the layout with the page
fitted above them; with their pin off, they wait out of sight until the
pointer reaches the bottom edge, name each section's run, go to a slide on
a click and go away again after; off, the stage has a scrollbar of its own.
Turned back, the column is the column. The scrolling page runs the same
way, and its Down and Across turn it with the page you are on kept.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import (
    ROOT,
    click,
    import_library,
    launch,
    library_file,
    open_page,
    serve,
    stage_click,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview")
    yield url, lib
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    url, lib = site
    with sync.sync_playwright() as pw:
        browser = launch(pw)
        if browser is None:
            pytest.skip("Chromium unavailable")
        ctx, pg, errors = open_page(browser, url)
        import_library(pg, lib)
        pg.evaluate("(n) => SemApp.deckChoose(n)", "Course overview")
        pg.wait_for_function("SemApp.deckState().name==='Course overview'",
                             timeout=20000)
        time.sleep(1.0)
        yield pg
        assert not errors, errors
        browser.close()


def _slide(page):
    return page.evaluate("SemApp.deckState().slide")


def _press(page, key, wait=0.6):
    page.keyboard.press(key)
    time.sleep(wait)
    return _slide(page)


def _across(page):
    page.evaluate("document.getElementById('vw-scroll-dir').click()")
    time.sleep(1.5)


_ROW = """() => {const st=document.getElementById('deck-stage'),
  live=st.firstElementChild,r=st.getBoundingClientRect(),
  b=live.getBoundingClientRect(),pic=st.querySelector('.sv-pic');
  const p=pic?pic.getBoundingClientRect():null;
  return {dir:st.getAttribute('data-dir'),bar:st.hasAttribute('data-bar'),
    sv:document.getElementById('vw-scroll').getAttribute('aria-pressed'),
    off:Math.round((b.left+b.width/2)-(r.left+r.width/2)),
    liveH:Math.round(b.height),picH:p?Math.round(p.height):0,
    sameRow:p?Math.abs(p.top-b.top)<2:false,
    tall:st.scrollHeight-st.clientHeight,left:st.scrollLeft,
    stageBottom:Math.round(r.bottom)};}"""

_RAIL = """() => {const r=document.getElementById('sv-rail'),
  b=r.getBoundingClientRect(),cs=getComputedStyle(r);
  return {hidden:r.hidden,cls:r.className,vis:cs.visibility,
    top:Math.round(b.top),bottom:Math.round(b.bottom),
    thumbs:r.querySelectorAll('.svr-th').length,
    runs:r.querySelectorAll('.svr-run').length,
    on:(r.querySelector('.svr-th.on')||{dataset:{}}).dataset.at};}"""


def test_across_the_wheel_and_the_arrows(page):
    _across(page)
    row = page.evaluate(_ROW)
    # one click from Scroll view off: both on, the pages side by side,
    # each the live page's height, nothing to scroll up and down
    assert row["dir"] == "across" and row["sv"] == "true"
    assert row["sameRow"] and row["picH"] == row["liveH"]
    assert row["tall"] <= 1
    # the thumbnails are on and up: the stage keeps no scrollbar
    assert row["bar"] is False
    stage_click(page)
    assert _slide(page) == 0
    # the wheel, turned the ordinary way over the page, goes along
    c = page.evaluate("""() => {const r=document.getElementById('deck-stage')
      .getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];}""")
    page.mouse.move(c[0], c[1])
    for _ in range(6):
        page.mouse.wheel(0, 300)
        time.sleep(0.05)
    time.sleep(0.8)
    row = page.evaluate(_ROW)
    assert row["left"] > 1000 and row["tall"] <= 1
    s = _slide(page)
    assert s >= 1                       # the one in the middle is yours
    # Left and Right step the slides, the one you are on to the middle
    stage_click(page)
    s = _slide(page)
    assert _press(page, "ArrowRight") == s + 1
    assert abs(page.evaluate(_ROW)["off"]) <= 2
    assert _press(page, "ArrowLeft") == s
    assert _press(page, "ArrowDown") == s + 1     # Down still does too


def _unpin(page):
    """Their pin off: they wait below the view."""
    assert "kept" in page.evaluate(_RAIL)["cls"]
    click(page, "#sv-rail .svr-pin")
    c = page.evaluate("""() => {const r=document.getElementById('deck-stage')
      .getBoundingClientRect();return [r.left+r.width/2,r.top+80];}""")
    page.mouse.move(c[0], c[1], steps=4)
    time.sleep(1.3)


def test_the_thumbnails_come_up_at_the_bottom_edge(page):
    _across(page)
    _unpin(page)
    rail = page.evaluate(_RAIL)
    assert rail["hidden"] is False and rail["vis"] == "hidden"
    assert rail["thumbs"] == 24 and rail["runs"] == 12  # a name per section
    # the bottom edge: the strip under the row -- toward its left end, as
    # opening the deck leaves a toast over its middle for a while
    hot = page.evaluate("""() => {const r=document.getElementById(
      'sv-rail-hot').getBoundingClientRect();
      return [r.left+90,r.top+r.height/2];}""")
    page.mouse.move(hot[0] + 40, hot[1] - 120)
    page.mouse.move(hot[0], hot[1], steps=4)
    time.sleep(0.5)
    rail = page.evaluate(_RAIL)
    assert rail["vis"] == "visible" and "peek" in rail["cls"]
    # above the sheet tabs, never over them
    tabs = page.evaluate("""() => Math.round(document.getElementById(
      'deck-sheets').getBoundingClientRect().top)""")
    assert rail["bottom"] <= tabs + 1
    # a click on a thumbnail goes there
    click(page, "#sv-rail .svr-th", 9)
    assert _slide(page) == 9
    assert page.evaluate(_RAIL)["on"] == "9"
    assert abs(page.evaluate(_ROW)["off"]) <= 2
    # away from it, it goes
    c = page.evaluate("""() => {const r=document.getElementById('deck-stage')
      .getBoundingClientRect();return [r.left+r.width/2,r.top+80];}""")
    page.mouse.move(c[0], c[1], steps=4)
    time.sleep(1.3)
    assert page.evaluate(_RAIL)["vis"] == "hidden"


def test_pinned_off_and_turned_back(page):
    _across(page)
    kept = page.evaluate(_ROW)["liveH"]
    _unpin(page)
    h0 = page.evaluate(_ROW)["liveH"]
    assert h0 > kept                  # the room the row had, given back
    # the pin: in the layout, the page fitted above it
    page.evaluate("document.getElementById('sv-rail-hot')"
                  ".dispatchEvent(new MouseEvent('mouseenter'))")
    time.sleep(0.4)
    click(page, "#sv-rail .svr-pin")
    time.sleep(0.6)
    row, rail = page.evaluate(_ROW), page.evaluate(_RAIL)
    assert "kept" in rail["cls"] and rail["vis"] == "visible"
    assert row["liveH"] < h0 and row["tall"] <= 1
    assert row["stageBottom"] <= rail["top"] + 1
    # the pictures follow the page's new size
    assert row["picH"] == row["liveH"]
    # View > Thumbnails off: gone, the room given back, a scrollbar instead
    page.evaluate("document.getElementById('vw-scroll-rail').click()")
    time.sleep(0.8)
    row, rail = page.evaluate(_ROW), page.evaluate(_RAIL)
    assert rail["hidden"] is True and row["bar"] is True
    assert row["liveH"] > h0 - 30            # the page has its room again
    page.evaluate("document.getElementById('vw-scroll-rail').click()")
    time.sleep(0.8)
    # Across off: the column, Scroll view still on, no thumbnails
    _across(page)
    row, rail = page.evaluate(_ROW), page.evaluate(_RAIL)
    assert row["dir"] is None and row["sv"] == "true"
    assert rail["hidden"] is True and row["sameRow"] is False
    stage_click(page)
    s = _slide(page)
    assert _press(page, "ArrowRight") == s       # down the column: no step
    assert _press(page, "ArrowDown") == s + 1


def test_the_scrolling_page_runs_across_too(page):
    _across(page)
    page.evaluate("document.getElementById('pl-scroll').click()")
    page.wait_for_function("document.getElementById('deck-scroll')",
                           timeout=20000)
    time.sleep(1.5)
    got = page.evaluate("""() => {const ov=document.getElementById(
      'deck-scroll'),ps=ov.querySelectorAll('.print-page'),
      a=ps[0].getBoundingClientRect(),b=ps[1].getBoundingClientRect(),
      body=ov.querySelector('.deck-scroll-body');
      return {dir:ov.getAttribute('data-dir'),side:Math.abs(a.top-b.top)<2
        &&b.left>=a.right-2,tall:body.scrollHeight-body.clientHeight,
        n:ov.querySelector('.deck-scroll-n').textContent,
        rail:ov.querySelectorAll('.svr-th').length,
        pressed:ov.querySelector('.deck-scroll-dirb[data-dir="across"]')
          .getAttribute('aria-pressed')};}""")
    assert got == {"dir": "across", "side": True, "tall": 0, "n": "1 / 24",
                   "rail": 24, "pressed": "true"}
    page.keyboard.press("ArrowRight")
    time.sleep(1.0)
    page.keyboard.press("ArrowRight")
    time.sleep(1.0)
    n = page.evaluate("document.querySelector('.deck-scroll-n').textContent")
    assert n == "3 / 24"
    # turned down from its own bar: the page you were on is still yours
    click(page, '.deck-scroll-dirb[data-dir="down"]')
    time.sleep(0.6)
    assert page.evaluate("""() => [document.getElementById('deck-scroll')
      .getAttribute('data-dir'),document.querySelector('.deck-scroll-n')
      .textContent,localStorage.getItem('junoview:deck:scrolldir')]""") == [
        "down", "3 / 24", ""]
    page.keyboard.press("Escape")
    time.sleep(0.6)
