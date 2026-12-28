"""A note as a page, embeds and blocks, in a real Chromium.

A long note opens as a page of its own in the board's place, with an Outline
of its headings beside it; headings, quotes and code are set from the page's
own row or with "## ", "> " and "```" at the start of a line; a formula is
set where the caret is not and keeps its dollars; ![[note]] shows another
note inside this one, kept up to date, on its card and on its page; All notes
goes back. Open as page in a note's More and over an open note opens any note
so; Embed on the ribbon works in the note on its page. A note opened as a
page is a tab in the bar under the page, lit while it is up.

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

LONG = ('<p data-st="h1">Field season plan</p><p>We go in May.</p>'
        '<p data-st="h2">Kit</p><p>Bring the CTD.</p>'
        '<p data-st="h2">People</p><p>Jan and Ola.</p>')


def _library(path):
    cards = [{"id": f"k{i}", "title": f"Note {i} with a long title",
              "text": f"Words {i}.", "made": 1000 + i, "at": 1000 + i}
             for i in range(45)]
    cards[1].update(title="Field season", html=LONG,
                    text="Field season plan\nWe go in May.\nKit\nBring the "
                         "CTD.\nPeople\nJan and Ola.")
    cards[9].update(title="Argo floats", text="Profiles to 2000 m.")
    page = {"name": "Notes", "kind": "notes", "cards": cards,
            "slides": [{"layout": "blank", "panes": []}]}
    talk = {"name": "sea-ice", "slides": [{"layout": "blank", "panes": [],
                                           "annots": []}]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [page, talk]}),
                    encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture()
def pg(site, tmp_path):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1300, "height": 820})
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site)
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.notesOf==='function'",
                           timeout=60000)
    time.sleep(1)
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(_library(tmp_path / "lib.json")))
    time.sleep(2)
    page.evaluate("SemApp.deckChoose('Notes')")
    time.sleep(2)
    yield page
    assert not errors, errors
    ctx.close()
    browser.close()
    pw.stop()


def _note(pg, nid):
    return [n for n in pg.evaluate("SemApp.notesOf('Notes')")
            if n["id"] == nid][0]


BODY = "#deck-notes .jn-pgv .jn-ed-body"


def _end(pg):
    pg.evaluate(f"""() => {{const b=document.querySelector('{BODY}');b.focus();
        const s=getSelection();s.selectAllChildren(b);s.collapseToEnd();}}""")


def _outline(pg):
    return pg.evaluate("[...document.querySelectorAll('.jn-pgv-out li')]"
                       ".map(l=>[l.className,l.textContent])")


def test_a_long_note_opens_as_a_page_with_its_outline(pg):
    pg.evaluate("document.querySelector('.jn-card[data-id=k1] .jn-words')"
                ".click()")
    time.sleep(1)
    assert pg.evaluate("!!document.querySelector('#deck-notes .jn-pgv')")
    assert not pg.evaluate("!!document.querySelector('.jn-modal')")
    assert not pg.evaluate("document.querySelector('#deck-notes .jn-main')"
                           ".offsetWidth")
    assert _outline(pg) == [["jn-pgv-o1", "Field season plan"],
                            ["jn-pgv-o2", "Kit"], ["jn-pgv-o2", "People"]]
    # the headings as written: from the row, or a mark at the line's start
    _end(pg)
    pg.keyboard.press("Enter")
    pg.keyboard.type("## Money")
    time.sleep(.2)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Ask for it")
    pg.keyboard.press("Enter")
    pg.keyboard.type("> as Jan says")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Enter")          # an empty quote line leaves it
    pg.keyboard.type("```")
    pg.keyboard.press("Enter")
    pg.keyboard.type("x = 1")
    time.sleep(.4)
    assert _outline(pg)[-1] == ["jn-pgv-o2", "Money"]
    sts = pg.evaluate(f"[...document.querySelector('{BODY}').children]"
                      ".map(e=>[e.dataset.st||'',e.textContent])")
    # (the second Enter left the quote; "```" made that line code)
    assert sts[-4:] == [["h2", "Money"], ["", "Ask for it"],
                        ["quote", "as Jan says"], ["pre", "x = 1"]]
    # Heading 3 from Home's Styles sets the caret's line, and Normal sets it
    # back, as in a logbook
    ribbon_click(pg, "#lb-stmore")
    click(pg, '.lb-stm[data-st="h3"]')
    time.sleep(.2)
    assert pg.evaluate(f"document.querySelector('{BODY}').lastElementChild"
                       ".dataset.st") == "h3"
    ribbon_click(pg, "#lb-stmore")
    click(pg, '.lb-stm[data-st=""]')
    time.sleep(.2)
    assert not pg.evaluate(f"document.querySelector('{BODY}')"
                           ".lastElementChild.dataset.st")
    # kept as the note's own paragraph styles
    click(pg, ".jn-pgv-top .jn-btn", text="Back to notes")
    time.sleep(.8)
    assert not pg.evaluate("!!document.querySelector('#deck-notes .jn-pgv')")
    h = _note(pg, "k1")["html"]
    assert '<p data-st="h2">Money</p>' in h
    assert '<p data-st="quote">as Jan says</p>' in h


def test_maths_is_set_where_the_caret_is_not(pg):
    pg.evaluate("document.querySelector('.jn-card[data-id=k1] .jn-words')"
                ".click()")
    time.sleep(1)
    _end(pg)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Energy $E=mc^2$ here")
    pg.keyboard.press("Enter")
    pg.keyboard.type("next")
    time.sleep(.8)
    m = pg.evaluate(f"[...document.querySelectorAll('{BODY} .jn-math')]"
                    ".map(e=>e.dataset.tex)")
    assert m == ["$E=mc^2$"]
    # the dollars are what is kept
    pg.keyboard.press("Escape")
    time.sleep(.7)
    assert "Energy $E=mc^2$ here" in _note(pg, "k1")["text"]


def test_an_embed_shows_another_note_kept_up_to_date(pg):
    pg.evaluate("document.querySelector('.jn-card[data-id=k1] .jn-words')"
                ".click()")
    time.sleep(1)
    _end(pg)
    pg.keyboard.press("Enter")
    pg.keyboard.type("![[argo")
    time.sleep(.4)
    assert pg.evaluate("document.querySelector('.jn-ac .jn-ac-h')"
                       ".textContent").startswith("Show a note in this note")
    pg.keyboard.press("Enter")
    time.sleep(.5)
    box = f"{BODY} .jn-emb[data-jn=k9]"
    assert "Profiles to 2000 m." in pg.evaluate(
        f"document.querySelector('{box}').textContent")
    pg.keyboard.type("After it")
    time.sleep(.8)
    h = _note(pg, "k1")["html"]
    assert '<a data-jn="k9" data-em="1">Argo floats</a>' in h
    # the note shown changes: so does the box, here and on the card
    pg.evaluate("SemApp.notesDo('Notes',[{k:'set',ids:['k9'],"
                "f:{text:'Profiles to 1000 m.',at:Date.now()}}])")
    time.sleep(.8)
    assert "Profiles to 1000 m." in pg.evaluate(
        f"document.querySelector('{box}').textContent")
    pg.keyboard.press("Escape")
    time.sleep(.8)
    assert "Profiles to 1000 m." in pg.evaluate(
        "document.querySelector('.jn-card[data-id=k1] .jn-emb').textContent")
    # in a slide, an embed is a link to its note
    pg.evaluate("SemApp.deckChoose('sea-ice')")
    time.sleep(1.5)
    pg.evaluate("SemApp.notesPutIn(['k1'],false)")
    time.sleep(.8)
    html = [a.get("html", "") for a in pg.evaluate("SemApp.deckAnnots()")]
    assert any('data-jn="k9"' in x for x in html)


def test_open_as_page_from_more_and_an_open_note(pg):
    # the ribbon's Embed, in the note on its page
    pg.evaluate("document.querySelector('.jn-card[data-id=k1] .jn-words')"
                ".click()")
    time.sleep(1)
    _end(pg)
    pg.keyboard.press("Enter")
    ribbon_click(pg, "#jn-embed")
    time.sleep(.4)
    assert pg.evaluate("document.querySelector('.jn-ac .jn-ac-h')"
                       ".textContent").startswith("Show a note in this note")
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    time.sleep(.6)
    assert not pg.evaluate("!!document.querySelector('#deck-notes .jn-pgv')")
    # over an open note
    pg.evaluate("document.querySelector('.jn-card[data-id=k4] .jn-words')"
                ".click()")
    time.sleep(.7)
    click(pg, ".jn-modal .jn-ed-pgbtn")
    time.sleep(.8)
    assert not pg.evaluate("!!document.querySelector('.jn-modal')")
    assert pg.evaluate("document.querySelector('.jn-pgv .jn-ed-title')"
                       ".value") == "Note 4 with a long title"
    # Back to notes goes back to the notes
    click(pg, ".jn-pgv-top .jn-btn", text="Back to notes")
    time.sleep(.6)
    assert not pg.evaluate("!!document.querySelector('#deck-notes .jn-pgv')")
    # More on a card
    pg.evaluate("document.querySelector('.jn-card[data-id=k5]')"
                ".dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,"
                "clientX:600,clientY:300}))")
    time.sleep(.5)
    click(pg, ".jn-menu .vw-opt", text="Open as page")
    time.sleep(.8)
    assert pg.evaluate("document.querySelector('.jn-pgv .jn-ed-title')"
                       ".value") == "Note 5 with a long title"


def _tabs(pg):
    return pg.evaluate("""[...document.querySelectorAll('#sht-tabs .sht-tab')]
      .map(b=>[b.textContent.trim(),b.classList.contains('on')])""")


def test_a_note_opened_as_a_page_is_a_tab(pg):
    pg.evaluate("document.querySelector('.jn-card[data-id=k1] .jn-words')"
                ".click()")
    time.sleep(1)
    # its tab, lit, after the notes page's own
    tabs = _tabs(pg)
    assert tabs[-1] == ["Field season", True], tabs
    assert tabs[0] == ["Notes", False], tabs
    # back to the board: the tab stays, no longer lit, and opens it again
    click(pg, ".jn-pgv-top .jn-btn", text="Back to notes")
    time.sleep(.8)
    assert _tabs(pg)[-1] == ["Field season", False]
    assert _tabs(pg)[0] == ["Notes", True]
    click(pg, "#sht-tabs .sht-tab", text="Field season")
    time.sleep(1)
    assert pg.evaluate("document.querySelector('.jn-pgv .jn-ed-title')"
                       ".value") == "Field season"
    # the page's own tab goes back to the board
    click(pg, "#sht-tabs .sht-tab", text="Notes")
    time.sleep(.8)
    assert not pg.evaluate("!!document.querySelector('#deck-notes .jn-pgv')")
    # its x closes the tab
    pg.evaluate("""[...document.querySelectorAll('#sht-tabs .sht-tab-wrap')]
      .filter(w=>w.textContent.includes('Field season'))[0]
      .querySelector('.sht-close').click()""")
    time.sleep(.5)
    # (and a file with no page open is by itself: no tab of its own)
    assert _tabs(pg) == []
