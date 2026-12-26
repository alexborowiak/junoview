"""Templates and a quick note, in a browser.

A project of a talk, a logbook and a notes page of forty-odd notes with long
titles, opened from a file. From a template offers the starting templates;
Meeting gives a note titled with today, of the type Meeting, its Date today
and its agenda: closed untouched it is not kept, written in it is. Templates
down the side has none of the page's own and the starting ones to add: Daily
note added is the daily notes' template, and Today begins from it; Person
added is Person's, and a new person starts from it; a template taken there
and named is offered by From a template. A template's date is "The day the
note is made". Templates are not among the notes, have no reminder and are
there after a reload. Over the talk, Alt+Shift+N and the title row's Quick
note write a note into the project's notes page, the talk still on screen.
Seen at 1300, 1200 and 1100 px, dark and light.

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
    notes_show,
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
TITLE = (f"{WDAYS[TODAY.weekday()]} {TODAY.day} {MONTHS[TODAY.month - 1]} "
         f"{TODAY.year}")


def _library(path):
    notes = [{"id": f"n{i}", "title": f"Note {i}: what the reviewers said about "
              f"the September sea ice figure and the baseline we chose",
              "text": "A line of words.", "made": 1000 + i, "at": 1000 + i}
             for i in range(42)]
    page = {"name": "Lab notes", "kind": "notes", "cards": notes,
            "slides": [{"layout": "blank", "panes": []}]}
    talk = deck("talk", 2)
    proj = {"name": "thesis", "kind": "binder", "slides": [], "at": "talk",
            "play": "one", "dirs": [], "files": [],
            "members": [{"deck": d, "own": 1} for d in ("talk", "Lab notes")]}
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


def _page(browser, site, light=False, w=1316):
    ctx = browser.new_context(viewport={"width": w, "height": 820},
                              accept_downloads=True)
    ctx.add_init_script(INIT_LIGHT if light else INIT)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site)
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1)
    return ctx, page, errors


def _open(page, tmp_path, name="Lab notes"):
    path = _library(tmp_path / "thesis.json")
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(path))
    time.sleep(2)
    page.evaluate("n => SemApp.deckChoose(n)", name)
    time.sleep(2)


def _notes(page):
    return page.evaluate("SemApp.notesOf('Lab notes')")


def _texts(page, sel):
    return page.evaluate("q => [...document.querySelectorAll(q)].map("
                         "e => e.textContent.trim())", sel)


def _modal(page, sel):
    return page.evaluate("q => {const e=document.querySelector('#jn-modal '+q);"
                         "return e?(e.value!==undefined&&e.tagName!=='BUTTON'"
                         "?e.value:e.textContent.trim()):null;}", sel)


def _pick(page, words):
    click(page, ".sh-menu .vw-opt", text=words)
    time.sleep(.5)


def _gone_toasts(page):
    """A toast over a card takes no press: the press is the card's."""
    page.add_style_tag(content="#deck-toast,#doc-toast"
                       "{pointer-events:none!important;}")


def test_templates_daily_and_typed_and_a_quick_note(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site)
    _open(pg, tmp_path)
    _gone_toasts(pg)
    n0 = len(_notes(pg))
    # From a template: the starting ones, Meeting among them, on Organise
    click(pg, "#rbn-tab-jnorg")
    ribbon_click(pg, "#jn-tpl-new")
    time.sleep(.4)
    rows = _texts(pg, ".jn-tplmenu .vw-opt")
    assert any(r.startswith("Meeting") for r in rows)
    assert any(r.startswith("Daily note") for r in rows)
    _pick(pg, "Meeting")
    assert _modal(pg, ".jn-ed-title") == f"Meeting {TITLE}"
    assert _modal(pg, ".jn-type-h") == "Meeting"
    assert pg.evaluate("document.querySelector('#jn-modal input[aria-label="
                       "\"Date\"]').value") == TODAY.isoformat()
    assert "Agenda" in _modal(pg, ".jn-ed-body")
    # asked for, and it holds the template's words: kept as it is closed
    pg.keyboard.press("Escape")
    time.sleep(.5)
    assert len(_notes(pg)) == n0 + 1
    ribbon_click(pg, "#jn-tpl-new")
    time.sleep(.4)
    _pick(pg, "Meeting")
    pg.keyboard.type(" Budget first.")
    pg.keyboard.press("Escape")
    time.sleep(.6)
    meet = [n for n in _notes(pg) if n.get("type") == "meeting"]
    assert [n["title"] for n in meet] == [f"Meeting {TITLE}"] * 2
    assert {n["props"]["date"] for n in meet} == {TODAY.isoformat()}
    assert ["Budget first." in n["text"] for n in meet].count(True) == 1
    assert not any("tpl" in n for n in meet)
    # Templates: none of the page's own yet
    notes_show(pg, "tpl")
    time.sleep(.5)
    assert pg.evaluate("document.querySelectorAll('#deck-notes .jn-card')"
                       ".length") == 0
    starting = _texts(pg, ".jn-tplstart-b")
    assert "Daily note" in starting and "Person" in starting
    # the daily notes' template, added and changed
    click(pg, ".jn-tplstart-b", text="Daily note")
    time.sleep(.6)
    assert pg.evaluate("document.querySelector('#jn-modal .jn-tplrow-name')"
                       ".value") == "Daily note"
    assert pg.evaluate("document.querySelector('#jn-modal .jn-tplrow-day')"
                       ".getAttribute('aria-pressed')") == "true"
    click(pg, "#jn-modal .jn-ed-body")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("Morning\nEvening")
    pg.keyboard.press("Escape")
    time.sleep(.6)
    tpls = [n for n in _notes(pg) if n.get("tpl")]
    assert [(t["tpl"], t.get("tday")) for t in tpls] == [("Daily note", 1)]
    assert _texts(pg, "#deck-notes .jn-card .jn-ctpl") == [
        "Daily note, for daily notes"]
    # ...and Today begins from it
    pg.evaluate("document.getElementById('deck-notes').focus()")
    pg.keyboard.press("t")
    time.sleep(.6)
    assert _modal(pg, ".jn-ed-title") == TITLE
    assert _modal(pg, ".jn-ed-body") == "MorningEvening"
    pg.keyboard.press("End")
    pg.keyboard.type(" late")
    pg.keyboard.press("Escape")
    time.sleep(.6)
    day = [n for n in _notes(pg) if n.get("day")][0]
    assert day["text"] == "Morning\nEvening late" and "tpl" not in day
    # Person's template, and a new person starts from it
    notes_show(pg, "tpl")
    time.sleep(.4)
    click(pg, ".jn-tplstart-b", text="Person")
    time.sleep(.5)
    pg.keyboard.press("Escape")
    time.sleep(.4)
    ribbon_click(pg, "#jn-tpl-new")
    time.sleep(.3)
    _pick(pg, "Person")
    time.sleep(.5)
    assert "How we met" in _modal(pg, ".jn-ed-body")
    pg.keyboard.type("Rosalind Franklin")
    pg.keyboard.press("Escape")
    time.sleep(.6)
    ros = [n for n in _notes(pg) if n.get("title") == "Rosalind Franklin"][0]
    assert ros["type"] == "person" and "How we met" in ros["text"]
    # a template taken under Templates, named, and offered
    notes_show(pg, "tpl")
    time.sleep(.4)
    click(pg, "#deck-notes .jn-take-in")
    time.sleep(.4)
    pg.keyboard.type("Read on {{date}}")
    name = "#deck-notes .jn-ed-take .jn-tplrow-name"
    click(pg, name)
    pg.keyboard.press("Control+a")
    pg.keyboard.type("Reading")
    pg.keyboard.press("Tab")
    time.sleep(.4)
    pg.keyboard.press("Escape")
    time.sleep(.6)
    assert sorted(t["tpl"] for t in _notes(pg) if t.get("tpl")) == [
        "Daily note", "Person", "Reading"]
    ribbon_click(pg, "#jn-tpl-new")
    time.sleep(.4)
    _pick(pg, "Reading")
    assert _modal(pg, ".jn-ed-body") == f"Read on {TITLE}"
    pg.keyboard.press("Escape")
    time.sleep(.4)
    # a template's date is the day a note is made from it
    click(pg, ".jn-tplstart-b", text="Meeting")
    time.sleep(.5)
    assert pg.evaluate("(()=>{const s=document.querySelector('#jn-modal "
                       "select[aria-label=\"Date\"]');return s&&s.options["
                       "s.selectedIndex].text;})()") == "The day the note is made"
    pg.keyboard.press("Escape")
    time.sleep(.4)
    # templates are not among the notes
    notes_show(pg, "notes")
    time.sleep(.4)
    shown = pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-card')]"
                        ".map(c=>c.dataset.id)")
    assert not {t["id"] for t in _notes(pg) if t.get("tpl")} & set(shown)
    # over the talk: Alt+Shift+N, and the title row's Quick note
    pg.evaluate("n => SemApp.deckChoose(n)", "talk")
    time.sleep(1.5)
    _gone_toasts(pg)
    assert pg.evaluate("SemApp.deckState().name") == "talk"
    pg.keyboard.press("Alt+Shift+N")
    time.sleep(.5)
    assert pg.evaluate("!!document.querySelector('.jn-quick .jn-ed')")
    assert _texts(pg, ".jn-quick .jn-quick-to") == ["Kept in “Lab notes”"]
    pg.keyboard.type("Ring the workshop")
    pg.keyboard.press("Escape")
    time.sleep(.6)
    assert pg.evaluate("SemApp.deckState().name") == "talk"
    assert any("Ring the workshop" in n.get("text", "") for n in _notes(pg))
    # a line about to be drawn on the slide does not shut the note over it
    ribbon_click(pg, "#dc-line")
    assert pg.evaluate("document.querySelector('#dc-line')"
                       ".getAttribute('aria-pressed')") == "true"
    click(pg, "#ot-note")
    time.sleep(.5)
    assert not errors, errors[0][:300]
    pg.keyboard.type("Book the room")
    # a press outside keeps it
    pg.mouse.click(30, 700)
    time.sleep(.6)
    assert not pg.evaluate("!!document.querySelector('.jn-quick')")
    assert any("Book the room" in n.get("text", "") for n in _notes(pg))
    assert pg.evaluate("SemApp.deckState().name") == "talk"
    # kept
    time.sleep(1.5)
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1)
    after = _notes(pg)
    assert sorted(t["tpl"] for t in after if t.get("tpl")) == [
        "Daily note", "Meeting", "Person", "Reading"]
    assert any("Book the room" in n.get("text", "") for n in after)
    assert not errors, errors
    ctx.close()


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_templates_at_the_owners_widths(browser, site, tmp_path, light):
    ctx, pg, errors = _page(browser, site, light=light)
    _open(pg, tmp_path)
    _gone_toasts(pg)
    shots = tmp_path / "shots"
    shots.mkdir()
    notes_show(pg, "tpl")
    time.sleep(.4)
    click(pg, ".jn-tplstart-b", text="Meeting")
    time.sleep(.5)
    pg.screenshot(path=str(shots / "meeting-template.png"))
    pg.keyboard.press("Escape")
    time.sleep(.4)
    for w in (1300, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 820})
        time.sleep(.8)
        # the ribbon on one row
        assert pg.evaluate("""(()=>{const r=document.getElementById(
          'edit-tools');const tops=[...r.querySelectorAll('.rbn-grp')]
          .filter(g=>g.offsetParent).map(g=>Math.round(g.getBoundingClientRect()
          .top));return new Set(tops).size;})()""") == 1
        pg.screenshot(path=str(shots / f"templates-{w}.png"))
        ribbon_click(pg, "#jn-tpl-new")
        time.sleep(.4)
        pg.screenshot(path=str(shots / f"menu-{w}.png"))
        pg.keyboard.press("Escape")
        time.sleep(.3)
    pg.evaluate("n => SemApp.deckChoose(n)", "talk")
    time.sleep(1.5)
    _gone_toasts(pg)
    pg.keyboard.press("Alt+Shift+N")
    time.sleep(.5)
    pg.keyboard.type("A quick note over the talk")
    pg.screenshot(path=str(shots / "quick-1100.png"))
    pg.keyboard.press("Escape")
    time.sleep(.4)
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()


def test_quick_note_options_add_on_to_a_note(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site)
    _open(pg, tmp_path)
    pg.evaluate("n => SemApp.deckChoose(n)", "talk")
    time.sleep(1.5)
    _gone_toasts(pg)
    # the caret beside Quick note: the notes page, then the note
    click(pg, "#ot-note-caret")
    time.sleep(.5)
    menu = "#jn-quick-menu"
    assert pg.evaluate(f"!!document.querySelector('{menu}')")
    sels = pg.evaluate(f"""[...document.querySelectorAll('{menu} select')]
      .map(s=>[s.getAttribute('aria-label'),s.options[s.selectedIndex].text])""")
    assert sels == [["Keep in", "Lab notes"], ["Add to", "A new note"]], sels
    # how the words go in is offered only for a note already written
    assert _texts(pg, f"{menu} .vw-opt:not([hidden])") == [
        "Write the quick note"]
    pg.select_option(f"{menu} select[aria-label='Add to']", "n3")
    time.sleep(.3)
    assert _texts(pg, f"{menu} .vw-opt:not([hidden])") == [
        "As a new line", "As a dot point", "To the end of the last line",
        "Write the quick note"]
    pg.screenshot(path=str(tmp_path / "quick-menu.png"))
    click(pg, f"{menu} .vw-opt", text="As a dot point")
    time.sleep(.4)
    assert not pg.evaluate(f"!!document.querySelector('{menu}')")
    assert "As a dot point".lower() in pg.evaluate(
        "document.getElementById('ot-note-caret').title")
    # Quick note now opens that note, the caret on a new dot point
    click(pg, "#ot-note")
    time.sleep(.6)
    assert pg.evaluate("""document.querySelector('.jn-quick .jn-ed-title')
      .value""").startswith("Note 3")
    assert "A line of words." in pg.evaluate("""document.querySelector(
      '.jn-quick .jn-ed-body').textContent""")
    pg.screenshot(path=str(tmp_path / "quick-opens-the-note.png"))
    pg.keyboard.type("Ring the workshop")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Book the room")
    pg.keyboard.press("Escape")
    time.sleep(.6)
    n3 = [n for n in _notes(pg) if n["id"] == "n3"][0]
    assert n3["text"] == "A line of words.\nRing the workshop\nBook the room"
    assert n3["html"].count("bullet") == 2, n3["html"]
    assert len(_notes(pg)) == 42
    # opened and left at once, the note is as it was: the dot point that
    # waited for words is not kept
    was = n3
    click(pg, "#ot-note")
    time.sleep(.5)
    pg.keyboard.press("Escape")
    time.sleep(.6)
    n3 = [n for n in _notes(pg) if n["id"] == "n3"][0]
    assert n3 == was, n3
    # to the end of the last line, a space from it
    click(pg, "#ot-note-caret")
    time.sleep(.4)
    click(pg, f"{menu} .vw-opt", text="To the end of the last line")
    time.sleep(.3)
    click(pg, "#ot-note")
    time.sleep(.5)
    pg.keyboard.type("and the projector")
    pg.mouse.click(30, 700)
    time.sleep(.6)
    n3 = [n for n in _notes(pg) if n["id"] == "n3"][0]
    assert n3["text"].endswith("Book the room and the projector"), n3["text"]
    # as a new line: a line of its own, not a dot point
    click(pg, "#ot-note-caret")
    time.sleep(.4)
    click(pg, f"{menu} .vw-opt", text="As a new line")
    time.sleep(.3)
    click(pg, "#ot-note")
    time.sleep(.5)
    pg.keyboard.type("Projector booked")
    pg.keyboard.press("Escape")
    time.sleep(.6)
    n3 = [n for n in _notes(pg) if n["id"] == "n3"][0]
    assert n3["text"].endswith("the projector\nProjector booked"), n3["text"]
    assert n3["html"].count("bullet") == 2, n3["html"]
    # back to a new note
    click(pg, "#ot-note-caret")
    time.sleep(.4)
    pg.select_option(f"{menu} select[aria-label='Add to']", "")
    pg.keyboard.press("Escape")
    time.sleep(.3)
    click(pg, "#ot-note")
    time.sleep(.5)
    assert pg.evaluate("!!document.querySelector('.jn-quick .jn-ed')")
    pg.keyboard.press("Escape")
    assert not errors, errors
    ctx.close()
