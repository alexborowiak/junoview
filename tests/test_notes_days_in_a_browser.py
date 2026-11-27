"""Daily notes and the calendar, in a browser.

A notes page of forty-odd notes with long titles, one daily note three days
back and a note due in two days, opened from a file. The calendar stands on
the board's right with those days marked. Today (the ribbon's, and T) opens
today's note: closed with nothing written it is not kept, written in it is,
and the calendar marks the day. Previous day walks back through days that are
only looked at (none kept) to the note three days back; Next day keeps what
was written before it moves on. A press on a day with a note opens it; on one
without, the day is chosen and Write a note for this day begins it. The
months move and come back, the Calendar button hides and shows it, Daily
notes lists them newest first, Ctrl+Z takes a day's note back, and the notes
are there after a reload. Seen at 1300, 1200 and 1100 px, dark and light
(screenshots under the test's own folder).

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import time

import pytest

from decks_browser_helpers import (
    INIT,
    INIT_LIGHT,
    ROOT,
    click,
    deck,
    launch,
    ribbon_click,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

TODAY = dt.date.today()
WDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday",
         "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def _iso(d: dt.date) -> str:
    return d.isoformat()


def _title(d: dt.date) -> str:
    return f"{WDAYS[d.weekday()]} {d.day} {MONTHS[d.month - 1]} {d.year}"


BACK3 = TODAY - dt.timedelta(days=3)
DUE = TODAY + dt.timedelta(days=2)


def _library(path):
    notes = [{"id": f"n{i}", "title": f"Note {i}: what the reviewers said about "
              f"the September sea ice figure and the baseline we chose",
              "text": "A line of words.\nAnd another.", "made": 1000 + i,
              "at": 1000 + i} for i in range(42)]
    notes.insert(0, {"id": "due1", "title": "Hand in the abstract",
                     "text": "Before the meeting.", "due": _iso(DUE) + "T09:00",
                     "made": 5, "at": 5})
    notes.insert(0, {"id": "back3", "title": _title(BACK3),
                     "text": "Three days back.", "day": _iso(BACK3),
                     "made": 7, "at": 7})
    page = {"name": "Journal", "kind": "notes", "cards": notes,
            "slides": [{"layout": "blank", "panes": []}]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        page, deck("sea-ice", 2)]}), encoding="utf-8")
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


def _page(browser, site, light=False, w=1316):
    ctx = browser.new_context(viewport={"width": w, "height": 820},
                              accept_downloads=True)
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
    return ctx, page, errors


def _open(page, tmp_path):
    path = _library(tmp_path / "journal.json")
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(path))
    time.sleep(2)
    page.evaluate("n => SemApp.deckChoose(n)", "Journal")
    page.wait_for_function("!!document.querySelector('#deck-notes .jn-cal')",
                           timeout=15000)
    time.sleep(1)


def _notes(page):
    return page.evaluate("SemApp.notesOf('Journal')")


def _days(page):
    return {n["day"]: n for n in _notes(page) if n.get("day")}


def _modal_title(page):
    return page.evaluate("(document.querySelector('#jn-modal .jn-ed-title')"
                         "||{}).value||null")


def _cell(day: dt.date) -> str:
    return f'.jn-cal-d[data-day="{_iso(day)}"]'


def _cls(page, day: dt.date) -> list:
    return page.evaluate("q => [...(document.querySelector(q)||{classList:[]})"
                         ".classList]", _cell(day))


def test_today_the_days_either_side_and_the_calendar(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site)
    _open(pg, tmp_path)
    # the calendar beside the board, this month, its days marked
    assert pg.evaluate("!document.querySelector('.jn-cal').hidden")
    assert pg.evaluate("document.querySelector('.jn-cal-h').textContent") == (
        f"{MONTHS[TODAY.month - 1]} {TODAY.year}")
    assert pg.evaluate("document.getElementById('jn-cal')"
                       ".getAttribute('aria-pressed')") == "true"
    assert "is-today" in _cls(pg, TODAY)
    if BACK3.month == TODAY.month:
        assert "has-note" in _cls(pg, BACK3)
    if DUE.month == TODAY.month:
        assert "has-due" in _cls(pg, DUE)
    # it sits on the board's right and leaves the cards their room
    box = pg.evaluate("""(()=>{const c=document.querySelector('.jn-cal')
      .getBoundingClientRect(),m=document.querySelector('#deck-notes .jn-main')
      .getBoundingClientRect();return [c.left,c.width,m.right,m.width];})()""")
    assert box[0] >= box[2] - 1 and 250 <= box[1] <= 290 and box[3] > 600
    # Today, from the ribbon: today's note, its title the date
    ribbon_click(pg, "#jn-today")
    time.sleep(.5)
    assert _modal_title(pg) == _title(TODAY)
    row = pg.evaluate("[...document.querySelectorAll('#jn-modal .jn-ed-day "
                      ".jn-btn')].map(b=>b.textContent.trim())")
    assert row == ["Previous day", "Next day"]
    # closed with nothing written, there is no note
    pg.keyboard.press("Escape")
    time.sleep(.5)
    assert _iso(TODAY) not in _days(pg)
    assert pg.evaluate("!document.getElementById('jn-modal')")
    # T, and words: kept, and the day marked
    pg.keyboard.press("t")
    time.sleep(.5)
    assert _modal_title(pg) == _title(TODAY)
    pg.keyboard.type("Planning the week")
    pg.keyboard.press("Escape")
    time.sleep(.6)
    today = _days(pg)[_iso(TODAY)]
    assert today["text"] == "Planning the week"
    assert today["title"] == _title(TODAY)
    assert "has-note" in _cls(pg, TODAY)
    # a press on the day opens its note; Previous day walks back through
    # days only looked at (not kept) to the note three days back
    click(pg, _cell(TODAY))
    time.sleep(.5)
    assert _modal_title(pg) == _title(TODAY)
    for k in (1, 2, 3):
        click(pg, "#jn-modal .jn-day-prev")
        time.sleep(.45)
        assert _modal_title(pg) == _title(TODAY - dt.timedelta(days=k))
        # Today comes back once the day is another
        assert pg.evaluate("!!document.querySelector('#jn-modal .jn-day-now')")
    assert pg.evaluate("document.querySelector('#jn-modal .jn-ed-body')"
                       ".textContent") == "Three days back."
    assert set(_days(pg)) == {_iso(TODAY), _iso(BACK3)}
    # Next day keeps what was written before it moves on
    click(pg, "#jn-modal .jn-day-next")
    time.sleep(.45)
    two = TODAY - dt.timedelta(days=2)
    assert _modal_title(pg) == _title(two)
    pg.keyboard.type("Two days back")
    click(pg, "#jn-modal .jn-day-next")
    time.sleep(.6)
    assert _modal_title(pg) == _title(TODAY - dt.timedelta(days=1))
    assert _days(pg)[_iso(two)]["text"] == "Two days back"
    click(pg, "#jn-modal .jn-day-now")
    time.sleep(.45)
    assert _modal_title(pg) == _title(TODAY)
    pg.keyboard.press("Escape")
    time.sleep(.5)
    assert set(_days(pg)) == {_iso(TODAY), _iso(BACK3), _iso(two)}
    # Ctrl+Z takes the last day's note back, Ctrl+Y brings it again
    pg.keyboard.press("Control+z")
    time.sleep(.5)
    assert _iso(two) not in _days(pg)
    pg.keyboard.press("Control+y")
    time.sleep(.5)
    assert _days(pg)[_iso(two)]["text"] == "Two days back"
    # a day with no note is chosen, and its note begun from under the month
    empty = TODAY + dt.timedelta(days=1)
    if empty.month != TODAY.month:
        click(pg, ".jn-cal-next")
        time.sleep(.3)
    click(pg, _cell(empty))
    time.sleep(.4)
    assert pg.evaluate("!document.getElementById('jn-modal')")
    assert "on" in _cls(pg, empty)
    assert pg.evaluate("document.querySelector('.jn-cal-dh').textContent") == (
        _title(empty) if empty.year != TODAY.year else
        _title(empty).rsplit(" ", 1)[0])
    click(pg, ".jn-cal-write")
    time.sleep(.5)
    assert _modal_title(pg) == _title(empty)
    pg.keyboard.press("Escape")
    time.sleep(.4)
    # the due note is listed under its day, and opens
    click(pg, ".jn-cal-now")
    time.sleep(.3)
    if DUE.month != TODAY.month:
        click(pg, ".jn-cal-next")
        time.sleep(.3)
    click(pg, _cell(DUE))
    time.sleep(.4)
    assert pg.evaluate("[...document.querySelectorAll('.jn-cal-day .jn-cal-rn')]"
                       ".map(e=>e.textContent)") == ["Hand in the abstract"]
    click(pg, ".jn-cal-day .jn-cal-row", text="Hand in the abstract")
    time.sleep(.4)
    assert _modal_title(pg) == "Hand in the abstract"
    pg.keyboard.press("Escape")
    time.sleep(.4)
    # the months move, and This month comes back
    click(pg, ".jn-cal-now")
    time.sleep(.3)
    nxt = MONTHS[TODAY.month % 12]
    click(pg, ".jn-cal-next")
    time.sleep(.3)
    assert pg.evaluate("document.querySelector('.jn-cal-h').textContent"
                       ).startswith(nxt)
    click(pg, ".jn-cal-now")
    time.sleep(.3)
    assert pg.evaluate("document.querySelector('.jn-cal-h').textContent"
                       ).startswith(MONTHS[TODAY.month - 1])
    # the arrow keys walk the days
    pg.evaluate("document.querySelector('.jn-cal-d.on').focus()")
    pg.keyboard.press("ArrowLeft")
    time.sleep(.3)
    assert pg.evaluate("document.activeElement.dataset.day") == _iso(
        TODAY - dt.timedelta(days=1))
    # Daily notes: newest first
    click(pg, ".jn-nav", text="Daily notes")
    time.sleep(.5)
    assert pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-card')]"
                       ".map(c=>c.dataset.id)") == [
        _days(pg)[d]["id"] for d in sorted(_days(pg), reverse=True)]
    # the Calendar button hides it, and shows it again
    ribbon_click(pg, "#jn-cal")
    time.sleep(.3)
    assert pg.evaluate("document.querySelector('.jn-cal').hidden")
    assert pg.evaluate("document.getElementById('jn-cal')"
                       ".getAttribute('aria-pressed')") == "false"
    ribbon_click(pg, "#jn-cal")
    time.sleep(.3)
    assert pg.evaluate("!document.querySelector('.jn-cal').hidden")
    # kept
    time.sleep(1.5)
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1)
    assert set(_days(pg)) == {_iso(TODAY), _iso(BACK3), _iso(two)}
    assert not errors, errors
    ctx.close()


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_the_calendar_at_the_owners_widths(browser, site, tmp_path, light):
    ctx, pg, errors = _page(browser, site, light=light)
    _open(pg, tmp_path)
    shots = tmp_path / "shots"
    shots.mkdir()
    for w in (1300, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 820})
        time.sleep(.8)
        # the ribbon is on one row, with Today and Calendar as two small
        # buttons, Today over Calendar, inside the group
        assert pg.evaluate("""(()=>{const g=document.querySelector(
          '.rbn-jndays');if(!g||!g.offsetParent) return 'folded';
          const t=document.getElementById('jn-today').getBoundingClientRect(),
          c=document.getElementById('jn-cal').getBoundingClientRect(),
          r=g.getBoundingClientRect();
          return Math.abs(t.left-c.left)<2&&t.bottom<=c.top+1&&t.width>40
            &&t.top>=r.top-1&&c.bottom<=r.bottom+1?'row':'wrapped';})()""") in (
            "row", "folded")
        # under 1150 px the board keeps its room: Calendar shows it
        if pg.evaluate("document.querySelector('.jn-cal').hidden"):
            assert w < 1150 and pg.evaluate(
                "document.getElementById('jn-cal').getAttribute('aria-pressed')"
            ) == "false"
            ribbon_click(pg, "#jn-cal")
            time.sleep(.4)
            assert pg.evaluate("!document.querySelector('.jn-cal').hidden")
        cal = pg.evaluate("""(()=>{const c=document.querySelector('.jn-cal');
          const r=c.getBoundingClientRect(),m=document.querySelector(
          '#deck-notes .jn-main').getBoundingClientRect();
          const cells=[...c.querySelectorAll('.jn-cal-d')]
            .map(b=>b.getBoundingClientRect());
          return {w:r.width,main:m.width,cell:Math.min(...cells.map(x=>x.width)),
            over:c.scrollWidth>c.clientWidth+1};})()""")
        assert cal["cell"] >= 28 and not cal["over"], cal
        # two columns of cards at the least (the calendar pressed for at
        # 1100 px leaves fewer)
        assert cal["main"] >= (440 if w < 1150 else 520), cal
        pg.screenshot(path=str(shots / f"calendar-{w}.png"))
        ribbon_click(pg, "#jn-today")
        time.sleep(.5)
        pg.keyboard.type("A long first line for the note of today, to see "
                         "how the words wrap")
        time.sleep(.3)
        pg.screenshot(path=str(shots / f"today-{w}.png"))
        pg.keyboard.press("Escape")
        time.sleep(.4)
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()
