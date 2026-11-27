"""Reuse slides, in a real Chromium.

Home > New slide > Reuse slides opens a dialog: your other presentations
down the side, a search over the words on all their slides, a
presentation's slides as thumbnails picked with a click, and Insert. Kept
formatting brings the source's colours, page and faces; unticked, the
slides take this presentation's look. One Ctrl+Z takes them out again.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    click,
    deck,
    import_library,
    launch,
    library_file,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

SOURCE = deck("Red theme talk", 3)
SOURCE["tokens"] = {"c": {"accent": "#ff2200", "page": "#fdf6e3"}}
for _i, _s in enumerate(SOURCE["slides"]):
    _s["sid"] = "rt" + str(_i)
    _s["annots"][0]["color"] = "@accent"
SOURCE["slides"][1]["annots"][1]["text"] = "Sea ice extent anomaly"
TARGET = deck("Plain target", 2)
for _i, _s in enumerate(TARGET["slides"]):
    _s["sid"] = "pt" + str(_i)


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[SOURCE, TARGET])
    yield url, lib
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib = site
    ctx = browser.new_context(viewport={"width": 1300, "height": 760})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(0.8)
    import_library(pg, lib)
    yield pg
    browser.close()
    pw.stop()
    assert not errors, errors


def _deck_now(pg):
    return json.loads(pg.evaluate("JSON.stringify(SemApp.deckPres())"))


def _open(pg):
    pg.evaluate("SemApp.deckChoose('Plain target')")
    time.sleep(1.2)
    click(pg, "#rbn-tab-home")
    pg.evaluate("document.getElementById('hm-reuse').click()")
    pg.wait_for_function("!document.getElementById('rs-dlg').hidden",
                         timeout=5000)
    time.sleep(0.4)


def _rows(pg):
    return pg.evaluate("""()=>[...document.querySelectorAll('#rs-list .rs-row')]
      .map(r=>[r.querySelector('.rs-nm').textContent,
        r.querySelector('.rs-sub').textContent])""")


def test_find_pick_and_insert_in_this_decks_look(page):
    pg = page
    _open(pg)
    names = [r[0] for r in _rows(pg)]
    assert "Red theme talk" in names and "Plain target" not in names
    # the words on the slides, across every presentation
    pg.fill("#rs-find", "sea ice anomaly")
    pg.wait_for_function("""()=>{const r=[...document.querySelectorAll(
      '#rs-list .rs-row')];return r.length&&r.every(x=>/match/.test(
      x.textContent));}""", timeout=15000)
    rows = _rows(pg)
    assert rows == [["Red theme talk", "1 of 3 slides match"]], rows
    assert pg.evaluate("""()=>[...document.querySelectorAll('#rs-tiles '
      +'.rs-tile')].map(t=>t.classList.contains('hit'))""") \
        == [False, True, False]
    click(pg, "#rs-head .dbtn", text="Pick the 1 that match")
    click(pg, "#rs-tiles .rs-tile", 2)
    if os.environ.get("JUNOVIEW_SHOTS"):
        pg.screenshot(path=os.path.join(os.environ["JUNOVIEW_SHOTS"],
                                        "8-reuse.png"))
    assert pg.evaluate("document.getElementById('rs-insert').textContent"
                       ".trim()") == "Insert 2 slides"
    assert not pg.evaluate("document.getElementById('rs-keep').checked")
    click(pg, "#rs-insert")
    time.sleep(0.8)
    d = _deck_now(pg)
    assert len(d["slides"]) == 4
    put = d["slides"][1:3]
    words = [s["annots"][1]["text"] for s in put]
    assert words == ["Sea ice extent anomaly", "Slide 3 of 3"], words
    # this presentation's look: the colour stays the deck's own, no
    # page of the source's
    assert put[0]["annots"][0]["color"] == "@accent"
    assert "bg" not in put[0]
    assert pg.evaluate("SemApp.deckState().slide") == 1
    # one Ctrl+Z takes them out
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    assert len(_deck_now(pg)["slides"]) == 2


def test_keep_source_formatting(page):
    pg = page
    _open(pg)
    click(pg, "#rs-list .rs-row", text="Red theme talk")
    time.sleep(0.3)
    click(pg, "#rs-tiles .rs-tile", 0)
    click(pg, "#rs-keep")
    click(pg, "#rs-insert")
    time.sleep(0.8)
    put = _deck_now(pg)["slides"][1]
    assert put["annots"][0]["color"] == "#ff2200", put["annots"][0]
    assert put["bg"] == "#fdf6e3", put.get("bg")
    # remembered for next time
    _open(pg)
    assert pg.evaluate("document.getElementById('rs-keep').checked")
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    assert pg.evaluate("document.getElementById('rs-dlg').hidden")


def test_home_keeps_one_row_with_reuse_slides(page):
    pg = page
    pg.evaluate("SemApp.deckChoose('Plain target')")
    time.sleep(1.2)
    click(pg, "#rbn-tab-home")
    for w in (1320, 1280, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 760})
        time.sleep(0.8)
        got = pg.evaluate("""() => {const bar=document.getElementById(
          'edit-tools');const tops=new Set();
          [...bar.querySelectorAll('.rbn-grp')].filter(g=>g.offsetParent)
            .forEach(g=>tops.add(Math.round(g.getBoundingClientRect().top)));
          return {tops:[...tops],sw:bar.scrollWidth,cw:bar.clientWidth};}""")
        assert len(got["tops"]) == 1, (w, got)
        assert got["sw"] <= got["cw"] + 1, (w, got)
