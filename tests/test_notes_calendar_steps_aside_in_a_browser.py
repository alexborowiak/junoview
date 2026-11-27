"""The calendar steps aside where the notes beside it would be narrow, in a
browser.

A notes page of forty-five notes with long titles in a project, with the
project's files down the side and without them, at 1300, 1200 and 1100 px,
dark and light, Calendar pressed on the ribbon: the calendar is a column where
the notes beside it keep 450 px, and otherwise Calendar ▾ on the bar over the
notes, which opens the month under itself; the notes are two columns of cards
at the least and the bar one row. At 1100 px beside the files: Calendar
pressed opens the month at once; Write a note for this day begins the day's
note and shuts the month; Escape shuts it; widening the window to 1300 px
brings the column back and takes Calendar ▾ away, narrowing it again steps
aside again; Calendar pressed off takes both away. The graph at 1200 px
without the files has the calendar as Calendar ▾ too. Screenshots go under
the test's own folder.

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
    # the calendar is off until Calendar is pressed; these tests are about
    # the calendar, so it is switched on first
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


# what shows: the column, Calendar ▾ on the bar, the month open under it;
# the notes' width, the cards' columns, and the bar on one row
STATE = """(()=>{const h=document.getElementById('deck-notes');
  const m=h.querySelector('.jn-main'),c=h.querySelector('.jn>.jn-cal'),
    b=h.querySelector('.jn-bar .jn-calb'),bar=h.querySelector('.jn-bar');
  const k=[...bar.children].filter(x=>x.offsetParent);
  const mids=k.map(x=>{const r=x.getBoundingClientRect();
    return (r.top+r.bottom)/2;});
  const cards=[...h.querySelectorAll('.jn-list .jn-card')].slice(0,8)
    .map(x=>Math.round(x.getBoundingClientRect().left));
  return {main:m.clientWidth,col:!!(c&&c.offsetWidth),
    calB:!!(b&&!b.hidden&&b.offsetWidth),
    pressed:document.getElementById('jn-cal').getAttribute('aria-pressed'),
    pop:!!document.querySelector('.jn-calmenu:not([hidden]) .jn-cal-pop'),
    one:Math.max(...mids)-Math.min(...mids)<4
      &&bar.scrollWidth<=bar.clientWidth+1,
    cols:new Set(cards).size};})()"""


def _state(pg):
    return pg.evaluate(STATE)


def _files(pg, on):
    pg.evaluate("on => SemApp.filesPaneSet(on)", on)
    time.sleep(.8)


def _ask(pg):
    """Calendar on the ribbon pressed on, if it is not."""
    if _state(pg)["pressed"] != "true":
        ribbon_click(pg, "#jn-cal")
        time.sleep(.8)


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_the_calendar_at_the_owners_widths(browser, site, tmp_path, light):
    ctx, pg, errors = _page(browser, site, tmp_path, light=light)
    shots = tmp_path / "shots"
    shots.mkdir()
    seen = {}
    for files in (True, False):
        _files(pg, files)
        for w in (1300, 1200, 1100):
            pg.set_viewport_size({"width": w, "height": 820})
            time.sleep(.8)
            _ask(pg)
            pg.keyboard.press("Escape")
            time.sleep(.4)
            s = _state(pg)
            seen[(files, w)] = s
            assert s["pressed"] == "true", (files, w, s)
            # a column with 450 px of notes beside it, or Calendar ▾
            assert s["col"] != s["calB"], (files, w, s)
            if s["col"]:
                assert s["main"] >= 450, (files, w, s)
            assert s["cols"] >= 2 and s["one"], (files, w, s)
            pg.screenshot(path=str(shots / f"calendar-{w}-{int(files)}.png"))
    # beside the files the calendar is a column at 1300 px and steps aside
    # at 1200 and 1100 px; without them it is a column at every width
    assert [seen[(True, w)]["col"] for w in (1300, 1200, 1100)] == [
        True, False, False], seen
    assert all(seen[(False, w)]["col"] for w in (1300, 1200, 1100)), seen
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()


def test_calendar_beside_the_files_at_1100(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path, w=1100)
    shots = tmp_path / "shots"
    shots.mkdir()
    s = _state(pg)
    assert s["pressed"] == "false" and not s["col"] and not s["calB"], s
    # pressed for: no room for the column, so the month opens at once under
    # Calendar ▾ on the bar, and the notes keep two columns
    ribbon_click(pg, "#jn-cal")
    time.sleep(.8)
    s = _state(pg)
    assert s["pressed"] == "true" and not s["col"] and s["calB"], s
    assert s["pop"] and s["cols"] >= 2 and s["main"] >= 600, s
    pg.screenshot(path=str(shots / "asked-1100.png"))
    # Write a note for this day begins today's note and shuts the month
    click(pg, ".jn-cal-pop .jn-cal-write")
    time.sleep(.6)
    assert not _state(pg)["pop"]
    assert pg.evaluate("!!document.querySelector('#jn-modal .jn-ed-day')")
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # Calendar ▾ again, and Escape shuts it
    click(pg, "#deck-notes .jn-calb")
    time.sleep(.5)
    assert _state(pg)["pop"]
    pg.keyboard.press("Escape")
    time.sleep(.4)
    assert not _state(pg)["pop"]
    # wider: the column again and no Calendar ▾; narrower: aside again
    pg.set_viewport_size({"width": 1300, "height": 820})
    time.sleep(1)
    s = _state(pg)
    assert s["col"] and not s["calB"] and s["main"] >= 450, s
    pg.set_viewport_size({"width": 1100, "height": 820})
    time.sleep(1)
    s = _state(pg)
    assert not s["col"] and s["calB"] and not s["pop"], s
    # pressed off: neither
    ribbon_click(pg, "#jn-cal")
    time.sleep(.8)
    s = _state(pg)
    assert s["pressed"] == "false" and not s["col"] and not s["calB"], s
    assert not errors, errors
    ctx.close()


def test_the_graph_has_the_calendar_from_its_bar(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path, w=1200)
    _files(pg, False)
    _ask(pg)
    pg.keyboard.press("Escape")
    time.sleep(.3)
    assert _state(pg)["col"]
    # the graph wants the room under 1250 px: Calendar ▾ instead
    click(pg, '#deck-notes .jn-bar [data-view="graph"]')
    time.sleep(1)
    s = _state(pg)
    assert not s["col"] and s["calB"] and s["one"], s
    click(pg, "#deck-notes .jn-calb")
    time.sleep(.5)
    assert _state(pg)["pop"]
    pg.keyboard.press("Escape")
    time.sleep(.3)
    click(pg, '#deck-notes .jn-bar [data-view="grid"]')
    time.sleep(.8)
    s = _state(pg)
    assert s["col"] and not s["calB"], s
    assert not errors, errors
    ctx.close()
