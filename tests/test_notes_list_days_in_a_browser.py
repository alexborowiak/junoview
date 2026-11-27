"""A notes list's days are picked from a calendar, and a day that is not one
is reported, in a browser.

On a notes page of forty-five notes with long titles in a project, with daily
notes of 3, 12 and 20 November: Notes list on a note's page asks for From the
day and To the day as days, each with the browser's own calendar (an input of
days, as a note's reminder and a Date property have). A day half typed (the
month only) is reported under From the day and the question stays up, the
field holding the caret; a whole day typed removes the message. To the day
before From the day is reported under To the day. 10 to 30 November shows the
two daily notes in it, and the list gives the days in words. Change opens the
question with the days it was set to. The question's rows are one line each
at 1300, 1200 and 1100 px, dark and light, and the messages are in the danger
colour.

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
    deck,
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
              "text": "A line of words.", "made": 1000 + i, "at": 1000 + i}
             for i in range(45)]
    for i, d in ((3, "03"), (4, "12"), (5, "20")):
        cards[i].update(title=f"Daily note {d} November",
                        day=f"2026-11-{d}", text="Field day.")
    cards[9].update(title="Reading", text="Reading\nBooks this year.",
                    html='<p data-st="h1">Reading</p><p>Books this year.</p>')
    page = {"name": PAGE, "kind": "notes", "cards": cards,
            "slides": [{"layout": "blank", "panes": []}]}
    talk = deck("sea-ice", 2)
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
    ctx = browser.new_context(viewport={"width": w, "height": 860})
    ctx.add_init_script(INIT_LIGHT if light else INIT)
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
    time.sleep(1.5)
    return ctx, page, errors


def _ask_list(pg):
    """Notes list on Reading's page, at the end of its words."""
    pg.evaluate("document.querySelector('#deck-notes .jn-card[data-id=k9]')"
                ".scrollIntoView({block:'center'})")
    time.sleep(.4)
    click(pg, '#deck-notes .jn-card[data-id="k9"] .jn-title')
    time.sleep(1)
    pg.evaluate("""(()=>{const b=document.querySelector('.jn-pgv .jn-ed-body');
      b.focus();const s=getSelection();s.selectAllChildren(b);
      s.collapseToEnd();})()""")
    pg.keyboard.press("Enter")
    # Insert's Notes list; the page has no row of its own
    click(pg, "#rbn-tab-images")
    ribbon_click(pg, "#jn-nq")
    time.sleep(.6)
    assert pg.evaluate("document.getElementById('ask-t').textContent") == \
        "Live list of notes"


def _field(pg, label):
    return pg.evaluate("""l => {const x=[...document.querySelectorAll(
      '#ask-rows .ask-row-lab')].find(e=>e.textContent===l);
      return '#'+x.htmlFor;}""", label)


ROW = """id => {const el=document.querySelector(id),n=el.parentNode.nextElementSibling;
  return {type:el.type,value:el.value,bad:el.getAttribute('aria-invalid'),
    note:n&&n.classList.contains('ask-row-note')&&!n.hidden?n.textContent:'',
    red:n&&n.classList.contains('ask-row-bad')?getComputedStyle(n).color:'',
    focus:document.activeElement===el};}"""


def _show(pg):
    click(pg, "#ask-ok")
    time.sleep(.5)


def test_days_from_a_calendar_and_a_day_that_is_not_one(browser, site,
                                                         tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    _ask_list(pg)
    d1, d2 = _field(pg, "From the day"), _field(pg, "To the day")
    assert pg.evaluate(ROW, d1)["type"] == "date"
    assert pg.evaluate(ROW, d2)["type"] == "date"
    # the month only, typed: not a day
    click(pg, d1)
    pg.keyboard.type("11")
    time.sleep(.2)
    _show(pg)
    assert pg.evaluate("!document.getElementById('ask-dlg').hidden")
    r = pg.evaluate(ROW, d1)
    assert r["note"] == "Not a day: finish the date, or clear it", r
    assert r["bad"] == "true" and r["focus"], r
    # the whole day: the words go
    pg.fill(d1, "2026-11-30")
    time.sleep(.2)
    r = pg.evaluate(ROW, d1)
    assert r["bad"] is None and r["note"] == \
        "A daily note’s day, or the day a note was made", r
    # the days the wrong way round
    pg.fill(d2, "2026-11-10")
    _show(pg)
    r = pg.evaluate(ROW, d2)
    assert r["note"] == "To the day is before From the day", r
    assert pg.evaluate("!document.getElementById('ask-dlg').hidden")
    # 10 to 30 November
    pg.fill(d1, "2026-11-10")
    pg.fill(d2, "2026-11-30")
    _show(pg)
    assert pg.evaluate("document.getElementById('ask-dlg').hidden")
    box = pg.evaluate("""(()=>{const b=document.querySelector('.jn-pgv .jn-nq');
      return {say:b.querySelector('.jn-nq-say').textContent,
        list:[...b.querySelectorAll('.jn-nq-a')].map(a=>a.textContent)};})()""")
    assert box["say"].startswith("Notes, from Tuesday 10 November to "
                                 "Monday 30 November"), box
    assert sorted(box["list"]) == ["Daily note 12 November",
                                   "Daily note 20 November"], box
    # Change asks again with the days it was set to
    click(pg, ".jn-pgv .jn-nq .jn-nq-ch")
    time.sleep(.6)
    assert pg.evaluate(ROW, _field(pg, "From the day"))["value"] == "2026-11-10"
    assert pg.evaluate(ROW, _field(pg, "To the day"))["value"] == "2026-11-30"
    pg.keyboard.press("Escape")
    time.sleep(.3)
    assert not errors, errors
    ctx.close()


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_the_question_at_the_owners_widths(browser, site, tmp_path, light):
    for w in (1300, 1200, 1100):
        ctx, pg, errors = _page(browser, site, tmp_path, light, w)
        _ask_list(pg)
        d1 = _field(pg, "From the day")
        click(pg, d1)
        pg.keyboard.type("11")
        _show(pg)
        got = pg.evaluate("""(()=>{const rows=[...document.querySelectorAll(
          '#ask-rows .ask-row-cell')].filter(c=>!c.hidden);
          const box=document.querySelector('#ask-dlg .ask-box')
            .getBoundingClientRect();
          return {tall:rows.map(c=>Math.round(c.getBoundingClientRect().height)),
            inside:box.bottom<=innerHeight+1&&box.top>=-1};})()""")
        tag = f"{w}-{'light' if light else 'dark'}"
        pg.screenshot(path=str(tmp_path / f"days-{tag}.png"))
        assert max(got["tall"]) < 40, (tag, got)
        assert got["inside"], (tag, got)
        r = pg.evaluate(ROW, d1)
        assert r["note"] and r["red"], (tag, r)
        danger = pg.evaluate("""(()=>{const s=document.createElement('span');
          s.style.color='var(--danger)';document.querySelector('#ask-dlg')
          .appendChild(s);const c=getComputedStyle(s).color;s.remove();
          return c;})()""")
        assert r["red"] == danger, (tag, r, danger)
        pg.keyboard.press("Escape")
        assert not errors, errors
        ctx.close()
