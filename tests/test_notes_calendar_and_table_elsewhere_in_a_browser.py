"""The calendar in File control's Notes, and a type's table in the Notes
pane, in a browser.

A project of a talk and a notes page of forty-five notes with long titles,
today's daily note among them and two notes of the type Book. In File
control's Notes, Calendar opens the month under itself: today is ringed and
marked as having its note; a press on it opens the note and shuts the
calendar; on another day, Write a note for this day begins that day's note;
Escape and a second press on Calendar shut it. In the Notes pane beside a
slide, the Book chip shows Table, which puts the type's notes in a table that
scrolls sideways inside its own box, its filter narrowing it; Table again is
the cards. Calendar opens there too. At 1300, 1200 and 1100 px, dark and
light, File control's bar is one row.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import time

import pytest

from decks_browser_helpers import INIT, INIT_LIGHT, ROOT, click, launch, serve
from junoview.web import build_web
from test_notes_rows_in_a_browser import ROW

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PAGE = "post-doc - Notes"
TODAY = dt.date.today()
WDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday",
         "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def _title(d: dt.date) -> str:
    return f"{WDAYS[d.weekday()]} {d.day} {MONTHS[d.month - 1]} {d.year}"


def _library(path):
    cards = [{"id": f"k{i}", "title": f"Note {i}: what the reviewers said "
              f"about the September sea ice figure and the baseline we chose",
              "text": "A line of words.", "made": 1000 + i, "at": 1000 + i}
             for i in range(45)]
    cards[3].update(type="book", title="Dune", props={})
    cards[5].update(type="book", title="Foundation")
    cards.insert(0, {"id": "day0", "title": _title(TODAY),
                     "text": "Planning the week", "day": TODAY.isoformat(),
                     "made": 5, "at": 5})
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
    page.evaluate("n => SemApp.deckChoose(n)", "sea-ice")
    time.sleep(1.5)
    return ctx, page, errors


def _file_control(pg):
    pg.evaluate("SemApp.deckFolderOpen('post-doc')")
    time.sleep(1.5)
    pg.evaluate("document.querySelector('.fdp-notes-set').open=true;"
                "document.querySelector('.fdp-notes .jn-bar')"
                ".scrollIntoView({block:'start'})")
    time.sleep(.6)


def _pop(pg):
    return pg.evaluate("""(()=>{const m=document.querySelector('.jn-calmenu');
      if(!m||m.hidden) return null;const r=m.getBoundingClientRect();
      return {days:m.querySelectorAll('.jn-cal-d').length,
        inside:r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight+1,
        wide:m.querySelector('.jn-cal').scrollWidth<=m.clientWidth};})()""")


def _cls(pg, d):
    return pg.evaluate("q => [...(document.querySelector(q)||{classList:[]})"
                       ".classList]", f'.jn-calmenu .jn-cal-d[data-day="{d}"]')


def test_the_calendar_in_file_controls_notes(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    _file_control(pg)
    click(pg, ".fdp-notes .jn-calb")
    time.sleep(.6)
    p = _pop(pg)
    assert p and p["days"] == 42 and p["inside"] and p["wide"], p
    assert pg.evaluate("document.querySelector('.fdp-notes .jn-calb')"
                       ".getAttribute('aria-expanded')") == "true"
    today = TODAY.isoformat()
    assert {"is-today", "has-note"} <= set(_cls(pg, today))
    # today's note opens, and the calendar goes
    click(pg, f'.jn-calmenu .jn-cal-d[data-day="{today}"]')
    time.sleep(.6)
    assert pg.evaluate("document.querySelector('#jn-modal .jn-ed-title')"
                       ".value") == _title(TODAY)
    assert _pop(pg) is None
    pg.keyboard.press("Escape")
    time.sleep(.5)
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    # another day: chosen, and its note begun from under the month
    click(pg, ".fdp-notes .jn-calb")
    time.sleep(.6)
    other = TODAY + dt.timedelta(days=1)
    if other.month != TODAY.month:
        click(pg, ".jn-calmenu .jn-cal-next")
        time.sleep(.3)
    click(pg, f'.jn-calmenu .jn-cal-d[data-day="{other.isoformat()}"]')
    time.sleep(.4)
    assert _pop(pg) and "on" in _cls(pg, other.isoformat())
    click(pg, ".jn-calmenu .jn-cal-write")
    time.sleep(.6)
    assert pg.evaluate("document.querySelector('#jn-modal .jn-ed-title')"
                       ".value") == _title(other)
    assert _pop(pg) is None
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # (a day only looked at is not kept)
    assert not any(n.get("day") == other.isoformat()
                   for n in pg.evaluate("n => SemApp.notesOf(n)", PAGE))
    # Escape shuts it, and so does a second press on Calendar
    click(pg, ".fdp-notes .jn-calb")
    time.sleep(.5)
    assert _pop(pg)
    pg.keyboard.press("Escape")
    time.sleep(.4)
    assert _pop(pg) is None
    click(pg, ".fdp-notes .jn-calb")
    time.sleep(.5)
    assert _pop(pg)
    click(pg, ".fdp-notes .jn-calb")
    time.sleep(.5)
    assert _pop(pg) is None
    assert pg.evaluate("document.querySelector('.fdp-notes .jn-calb')"
                       ".getAttribute('aria-expanded')") == "false"
    # and a press on another of the board's buttons shuts it too
    click(pg, ".fdp-notes .jn-calb")
    time.sleep(.5)
    click(pg, '.fdp-notes .fdp-viewb[data-view="list"]')
    time.sleep(.5)
    assert _pop(pg) is None
    click(pg, '.fdp-notes .fdp-viewb[data-view="grid"]')
    time.sleep(.4)
    assert not errors, errors
    ctx.close()


def test_a_types_table_in_the_notes_pane(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    shots = tmp_path / "shots"
    shots.mkdir()
    pg.evaluate("document.querySelector('#rbn-tabs .rbn-tab[data-tab=images]')"
                ".click()")
    time.sleep(.4)
    click(pg, "#et-notes")
    time.sleep(.8)
    assert pg.evaluate("document.querySelector('#jnpane .jn-tblb').hidden")
    # the Book chip: Table shows; pressed, the type's notes as a table
    click(pg, "#jnpane .jn-q input")
    time.sleep(.3)
    click(pg, "#jnpane .jn-fchip", text="Book")
    time.sleep(.5)
    assert not pg.evaluate("document.querySelector('#jnpane .jn-tblb').hidden")
    click(pg, "#jnpane .jn-tblb")
    time.sleep(.6)
    geo = pg.evaluate("""(()=>{const s=document.querySelector(
      '#jnpane .jn-tbl-scroll'),p=document.getElementById('jnpane');
      const r=s.getBoundingClientRect(),q=p.getBoundingClientRect();
      return {rows:[...s.querySelectorAll('tbody .jn-tbl-open')].map(b=>
        b.textContent),sideways:s.scrollWidth>s.clientWidth,
        inside:r.left>=q.left&&r.right<=q.right+1,
        pressed:document.querySelector('#jnpane .jn-tblb')
          .getAttribute('aria-pressed')};})()""")
    assert sorted(geo["rows"]) == ["Dune", "Foundation"], geo
    assert geo["sideways"] and geo["inside"] and geo["pressed"] == "true", geo
    pg.screenshot(path=str(shots / "pane-table.png"))
    # it scrolls sideways in its own box, and the pane does not
    pg.evaluate("document.querySelector('#jnpane .jn-tbl-scroll').scrollLeft=400")
    time.sleep(.2)
    assert pg.evaluate("document.querySelector('#jnpane .jn-tbl-scroll')"
                       ".scrollLeft") > 0
    assert pg.evaluate("document.getElementById('jnpane-body').scrollLeft") == 0
    pg.evaluate("document.querySelector('#jnpane .jn-tbl-scroll').scrollLeft=0")
    # the title's filter narrows it, and a key there stays there
    sel = pg.evaluate("SemApp.deckState().name")
    click(pg, '#jnpane .jn-tbl-fi[data-col="f:title"]')
    pg.keyboard.type("Dune")
    time.sleep(.4)
    assert pg.evaluate("[...document.querySelectorAll('#jnpane tbody "
                       ".jn-tbl-open')].map(b=>b.textContent)") == ["Dune"]
    assert pg.evaluate("SemApp.deckState().name") == sel
    pg.keyboard.press("Escape")
    time.sleep(.3)
    # Table again: the cards
    click(pg, "#jnpane .jn-tblb")
    time.sleep(.5)
    assert not pg.evaluate("!!document.querySelector('#jnpane .jn-tbl-scroll')")
    assert len(pg.evaluate("[...document.querySelectorAll('#jnpane .jn-card')]"
                           ".map(c=>c.dataset.id)")) == 2
    # Calendar in the pane opens the month too
    click(pg, "#jnpane .jn-calb")
    time.sleep(.6)
    p = _pop(pg)
    assert p and p["inside"] and p["wide"], p
    pg.screenshot(path=str(shots / "pane-calendar.png"))
    pg.keyboard.press("Escape")
    time.sleep(.3)
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_file_controls_bar_at_the_owners_widths(browser, site, tmp_path, light):
    ctx, pg, errors = _page(browser, site, tmp_path, light=light)
    shots = tmp_path / "shots"
    shots.mkdir()
    _file_control(pg)
    for w in (1300, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 820})
        time.sleep(.7)
        r = pg.evaluate(ROW, ".fdp-notes .jn-bar")
        assert r and r["one"] and r["inside"] and r["whole"], (w, r)
        assert "Calendar ▾" in r["words"], r
        click(pg, ".fdp-notes .jn-calb")
        time.sleep(.5)
        p = _pop(pg)
        assert p and p["inside"] and p["wide"], (w, p)
        pg.screenshot(path=str(shots / f"control-calendar-{w}.png"))
        pg.keyboard.press("Escape")
        time.sleep(.3)
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()
