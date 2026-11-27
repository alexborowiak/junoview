"""The notes board's rows stay on one row, in a browser.

A notes page of forty-five notes with long titles in a project, opened with
the project's files down the side and without them, at 1300, 1200 and 1100
px, dark and light: the bar, the take-a-note row and the selection's bar are
each one row with nothing past their end, and the search keeps room to type.
Narrower still (a window of 900 px beside the files, where Calendar ▾ is on
the bar) the bar steps down as the ribbon does: the word Order goes, then
Grid, List and Graph fold into a View button, then the order goes into it
too; its menu changes the view and the order. The take-a-note row puts what
does not fit under More, and the selection's bar its buttons at the top of
More, where they work. A type's Table is on the row (or in the View button)
at 1100 px. Screenshots under the test's own folder.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import (
    INIT,
    INIT_LIGHT,
    ROOT,
    click,
    launch,
    ribbon_click,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PAGE = "post-doc - Notes"


def _library(path):
    cards = [{"id": f"k{i}", "title": f"Note {i}: what the reviewers said "
              f"about the September sea ice figure and the baseline we chose",
              "text": "A line of words.\nAnd another.", "made": 1000 + i,
              "at": 1000 + i} for i in range(45)]
    cards[3]["type"] = "book"
    cards[5]["type"] = "book"
    page = {"name": PAGE, "kind": "notes", "cards": cards,
            "slides": [{"layout": "blank", "panes": []}]}
    talk = {"name": "sea-ice", "slides": [{"layout": "blank", "panes": []}]}
    proj = {"name": "post-doc", "kind": "binder", "slides": [],
            "at": "sea-ice", "play": "one", "dirs": [], "files": [],
            "members": [{"deck": d, "own": 1} for d in ("sea-ice", PAGE)]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        page, talk, proj]}), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture()
def browser():
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    b = launch(pw)
    if b is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    yield b
    b.close()
    pw.stop()


def _page(browser, site, tmp_path, light=False, w=1300):
    ctx = browser.new_context(viewport={"width": w, "height": 820})
    ctx.add_init_script(INIT_LIGHT if light else INIT)
    # the calendar is off until Calendar is pressed; the rows here are
    # measured with it on
    ctx.add_init_script("try{localStorage.setItem('junoview:notes-cal',"
                        "'on')}catch(e){}")
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site)
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1)
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(_library(tmp_path / "lib.json")))
    time.sleep(2)
    page.evaluate("n => SemApp.deckChoose(n)", PAGE)
    page.wait_for_function("!!document.querySelector('#deck-notes .jn-bar')",
                           timeout=15000)
    time.sleep(1.2)
    return ctx, page, errors


# one row: every child that shows has its middle on one line, nothing is
# past the row's end, and the row is no taller than one line of it
ROW = """(q => {const b=document.querySelector(q);
  if(!b||!b.offsetParent) return null;
  const k=[...b.children].filter(x=>x.offsetParent&&x.getBoundingClientRect().height>0);
  const r=b.getBoundingClientRect(),mids=k.map(x=>{
    const c=x.getBoundingClientRect();return (c.top+c.bottom)/2;});
  // (its end is inside its padding: the bar's padding is the board's
  // margin, and what reaches into it is cut off at the board's edge)
  const end=r.right-parseFloat(getComputedStyle(b).paddingRight)+1;
  return {one:Math.max(...mids)-Math.min(...mids)<4,
    over:b.scrollWidth>b.clientWidth+1,
    inside:k.every(x=>x.getBoundingClientRect().right<=end),
    // (and nothing squeezed narrower than its words: Grid, List, Table
    // and Graph were once cut off inside their own box)
    whole:k.every(x=>x.scrollWidth<=x.clientWidth+1),
    h:Math.round(r.height),
    words:k.map(x=>x.textContent.trim().slice(0,24))};})"""


def _row(pg, q):
    return pg.evaluate(ROW, q)


def _one(pg, q):
    r = _row(pg, q)
    assert r and r["one"] and not r["over"] and r["inside"] and r["whole"], (
        q, r)
    return r


def _search_w(pg):
    return pg.evaluate("document.querySelector('#deck-notes .jn-q')"
                       ".getBoundingClientRect().width")


def _files(pg, on):
    pg.evaluate("on => SemApp.filesPaneSet(on)", on)
    time.sleep(.8)


def _cal_pressed(pg):
    return pg.evaluate("document.getElementById('jn-cal')"
                       ".getAttribute('aria-pressed')") == "true"


def _cal_shows(pg):
    return pg.evaluate("!document.querySelector('#deck-notes .jn-cal').hidden")


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_the_rows_at_the_owners_widths(browser, site, tmp_path, light):
    ctx, pg, errors = _page(browser, site, tmp_path, light=light)
    shots = tmp_path / "shots"
    shots.mkdir()
    assert pg.evaluate("!document.getElementById('filespane').hidden")
    for files in (True, False):
        _files(pg, files)
        for w in (1300, 1200, 1100):
            pg.set_viewport_size({"width": w, "height": 820})
            time.sleep(.8)
            bar = _one(pg, "#deck-notes .jn-bar")
            assert bar["h"] < 60, bar
            assert _search_w(pg) >= 150
            _one(pg, "#deck-notes .jn-take")
            # the bar never needs its last step at the usual widths
            assert pg.evaluate("!document.querySelector('#deck-notes .jn-bar')"
                               ".classList.contains('jn-bar-s3')")
            pg.screenshot(path=str(shots / f"board-{w}-{int(files)}.png"))
    # beside the files at 1100 px: two notes selected, the selection's bar
    # one row, and what does not fit at the top of More
    _files(pg, True)
    pg.set_viewport_size({"width": 1100, "height": 820})
    time.sleep(.8)
    for i in (0, 1):
        click(pg, "#deck-notes .jn-card .jn-tick", idx=i)
    time.sleep(.4)
    sel = _one(pg, "#deck-notes .jn-selbar")
    assert sel["words"][0] == "2 selected" and sel["words"][-1] == "Delete"
    pg.screenshot(path=str(shots / "selected-1100.png"))
    n0 = len(pg.evaluate("n => SemApp.notesOf(n)", PAGE))
    if "Copy" not in sel["words"]:
        click(pg, "#deck-notes .jn-selbar .jn-btn", text="More ▾")
        time.sleep(.4)
        rows = pg.evaluate("[...document.querySelectorAll('.sh-menu .vw-opt')]"
                           ".filter(x=>x.offsetParent).map(x=>x.textContent"
                           ".trim())")
        assert rows[:2] != ["Copy the words", "Move to another notes page"]
        assert "Copy" in rows, rows
        click(pg, ".sh-menu .vw-opt", text="Copy")
    else:
        click(pg, "#deck-notes .jn-selbar .jn-btn", text="Copy")
    time.sleep(.6)
    assert len(pg.evaluate("n => SemApp.notesOf(n)", PAGE)) == n0 + 2
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()


def test_narrower_still_the_bar_steps_down(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path, w=1100)
    shots = tmp_path / "shots"
    shots.mkdir()
    # beside the files at 1100 px the calendar waits to be pressed for;
    # pressed, the board is narrow and the bar folds into a View door
    assert not _cal_shows(pg)
    ribbon_click(pg, "#jn-cal")
    time.sleep(.8)
    # the notes beside the column would be 339 px, so the calendar steps
    # aside: Calendar ▾ on the bar, the month open under it
    assert not _cal_shows(pg) and _cal_pressed(pg)
    assert pg.evaluate("!!document.querySelector('.jn-calmenu:not([hidden]) "
                       ".jn-cal-pop')")
    pg.keyboard.press("Escape")
    time.sleep(.4)
    bar = _one(pg, "#deck-notes .jn-bar")
    assert "Calendar ▾" in bar["words"], bar
    # the notes are 607 px there, and the take-a-note row is whole; a
    # window of 900 px beside the files (the notes 407 px) is nearly as
    # narrow as the calendar's column made them before
    pg.set_viewport_size({"width": 900, "height": 820})
    time.sleep(.8)
    bar = _one(pg, "#deck-notes .jn-bar")
    assert bar["h"] < 60
    assert pg.evaluate("document.querySelector('#deck-notes .jn-seg').hidden")
    assert bar["words"][-1] == "Grid ▾", bar
    assert _search_w(pg) >= 150
    take = _one(pg, "#deck-notes .jn-take")
    # a notes page's take-a-note row is its text alone: Checklist, Picture,
    # Drawing and Today are the ribbon's New and Today
    assert take["words"] == ["Take a note"], take
    pg.screenshot(path=str(shots / "folded-1100.png"))
    # the View door: the views, and the order with them
    click(pg, "#deck-notes .jn-viewdoor")
    time.sleep(.4)
    menu = pg.evaluate("[...document.querySelectorAll('.jn-viewmenu .vw-opt,"
                       ".jn-viewmenu .hd-lab')].map(x=>x.textContent.trim())")
    # Board is beside them
    assert menu[:5] == ["View", "Grid", "List", "Board", "Graph"], menu
    assert "Order" in menu and "Title, A to Z" in menu, menu
    assert pg.evaluate("document.querySelector('.jn-viewmenu .vw-opt.on')"
                       ".textContent.trim()") == "Grid"
    pg.screenshot(path=str(shots / "view-door-1100.png"))
    click(pg, ".jn-viewmenu .vw-opt", text="List")
    time.sleep(.5)
    assert pg.evaluate("document.querySelector('#deck-notes')"
                       ".classList.contains('is-list')")
    click(pg, "#deck-notes .jn-viewdoor")
    time.sleep(.4)
    click(pg, ".jn-viewmenu .vw-opt", text="Title, A to Z")
    time.sleep(.5)
    assert pg.evaluate("localStorage.getItem('junoview:notes-sort')") == "title"
    click(pg, "#deck-notes .jn-viewdoor")
    time.sleep(.4)
    click(pg, ".jn-viewmenu .vw-opt", text="Custom order")
    time.sleep(.4)
    click(pg, "#deck-notes .jn-viewdoor")
    time.sleep(.4)
    click(pg, ".jn-viewmenu .vw-opt", text="Grid")
    time.sleep(.5)
    assert not pg.evaluate("document.querySelector('#deck-notes')"
                           ".classList.contains('is-list')")
    # Today on the ribbon's Organise; the take-a-note row of a notes page has
    # no More of its own
    ribbon_click(pg, "#jn-today")
    time.sleep(.6)
    assert pg.evaluate("!!document.querySelector('#jn-modal .jn-ed-day')")
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # wider again, the bar is whole again
    pg.set_viewport_size({"width": 1100, "height": 820})
    time.sleep(.8)
    ribbon_click(pg, "#jn-cal")
    time.sleep(.8)
    assert not _cal_shows(pg)
    _one(pg, "#deck-notes .jn-bar")
    assert pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-seg "
                       ".fdp-viewb')].filter(x=>x.offsetParent).map(x=>"
                       "x.textContent.trim())") == ["Grid", "List", "Board",
                                                    "Graph"]
    # a type's table beside the files at 1100 px: Table on the row
    click(pg, "#deck-notes .jn-nav-type", text="Book")
    time.sleep(.4)
    click(pg, '#deck-notes .fdp-viewb[data-view="table"]')
    time.sleep(.6)
    assert pg.evaluate("!!document.querySelector('#deck-notes .jn-tbl-scroll')")
    _one(pg, "#deck-notes .jn-bar")
    assert _search_w(pg) >= 150
    pg.screenshot(path=str(shots / "table-1100.png"))
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()
