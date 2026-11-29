"""A note's text is written as a logbook's is, in a real Chromium.

A note's text takes the ribbon's Font, Styles and Paragraph from a notes
page's Home, as a logbook's does: bold on highlighted text, a list and a
heading on the caret's paragraph, Tab a level in, "- " a bullet; and what is
kept is the note's, after it is closed and opened again. The note open over
the board has one row under it (Note, when, Close), and the ribbon above it
can be pressed. The notes page's ribbon is Home, Insert, Organise and View.
Opened as a page, the note is a sheet with the same ribbon. Home's Notes list
has the notes page kept in a project, saying the project.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import INIT, ROOT, click, deck, launch, ribbon_click, serve
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

LONG = ("As there can be large uncertainty in the base period, a larger "
        "threshold is more robust.\nThresholds of 1 are quite low\n"
        "Changes still at 1 though")
NOTES = [
    {"id": "n1", "title": "Seminar", "text": "Trends are all over the place",
     "made": 1, "at": 3},
    {"id": "n3", "title": "Thresholds", "text": LONG, "color": "brown",
     "made": 1, "at": 1},
]
PAGE = "post-doc - Notes"


def _library(path):
    page = {"name": PAGE, "kind": "notes", "cards": NOTES, "labels": [],
            "slides": [{"layout": "blank", "panes": []}]}
    talk = deck("post-doc - sea-ice", 2)
    proj = {"name": "post-doc", "kind": "binder", "slides": [],
            "at": "post-doc - sea-ice", "play": "one", "dirs": [], "files": [],
            "members": [{"deck": d, "own": 1}
                        for d in ("post-doc - sea-ice", PAGE)]}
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
def pg(site, tmp_path):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1316, "height": 760})
    ctx.add_init_script(INIT)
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
    yield page
    assert not errors, errors
    ctx.close()
    browser.close()
    pw.stop()


def _open_page(pg):
    """The notes page (it is kept in a project; opened from Home's list it
    opens alone, as any file of a project does)."""
    pg.evaluate("n => SemApp.deckChoose(n)", PAGE)
    time.sleep(2)
    assert pg.evaluate("!!document.querySelector('.deck.kind-notes')"
                       "&&!document.querySelector('.deck.fdp-open')")


def _note(pg, nid):
    return [n for n in pg.evaluate("n => SemApp.notesOf(n)", PAGE)
            if n["id"] == nid][0]


def _open_note(pg, nid):
    click(pg, f'.jn-card[data-id="{nid}"] .jn-body')
    time.sleep(.6)


def _caret_in(pg, line, at=0, length=0):
    """The caret (or a highlight of `length`) in the open note's words, on
    paragraph `line`, `at` characters in, as a press there would put it."""
    pg.evaluate("""([line,at,len])=>{
      const BODY_Q='.jn-modal .jn-ed-body,.jn-pgv .jn-ed-body';
      const b=document.querySelector(BODY_Q);
      const r0=b.getBoundingClientRect();
      b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,button:0,
        clientX:r0.left+4,clientY:r0.top+4}));
      b.focus();
      const p=b.querySelectorAll(':scope>p')[line];
      const w=document.createTreeWalker(p,NodeFilter.SHOW_TEXT);
      let n,seen=0,r=document.createRange(),set=false;
      while((n=w.nextNode())){
        const L=n.nodeValue.length;
        if(!set&&seen+L>=at){r.setStart(n,at-seen);set=true;}
        if(set&&seen+L>=at+len){r.setEnd(n,at+len-seen);break;}
        seen+=L;
      }
      const s=getSelection();s.removeAllRanges();s.addRange(r);
      document.dispatchEvent(new Event('selectionchange'));
    }""", [line, at, length])
    time.sleep(.3)


def _shown(pg, sel):
    return pg.evaluate("q => { const e=document.querySelector(q);"
                       " return !!e && !!e.offsetParent }", sel)


def test_the_ribbon_writes_a_notes_words_as_a_logbooks(pg):
    _open_page(pg)
    # the notes page's ribbon is in tabs
    tabs = pg.evaluate("[...document.querySelectorAll('#rbn-tabs .rbn-tab')]"
                       ".filter(b=>b.offsetParent).map(b=>b.textContent.trim())")
    assert tabs[:4] == ["Home", "Insert", "Organise", "View"], tabs
    _open_note(pg, "n3")
    # under the note: Add and This note's buttons, then Close -- no row of
    # B I U
    assert not pg.evaluate("!!document.querySelector('.jn-modal .jn-ed-fmt')")
    row = pg.evaluate("[...document.querySelectorAll('.jn-modal .jn-ed-acts>*')]"
                      ".filter(e=>e.offsetParent).map(e=>e.textContent.trim())")
    assert row[0] == "Add ▾" and row[-1] == "Close", row
    # the shade over the page begins under the ribbon
    assert pg.evaluate("document.querySelector('.jn-modal').getBoundingClientRect()"
                       ".top>=document.getElementById('edit-tools')"
                       ".getBoundingClientRect().bottom-1")
    # the caret in the words: Home has a logbook's Font, Styles, Paragraph
    _caret_in(pg, 0, 16, 5)                      # "large"
    for sel in ("#fmt-bold", "#fmt-bullets", "#fmt-font"):
        assert _shown(pg, sel), sel
    click(pg, "#fmt-bold")
    time.sleep(.3)
    _caret_in(pg, 1, 3)
    click(pg, "#fmt-bullets")
    time.sleep(.3)
    _caret_in(pg, 2, 2)
    pg.evaluate("document.querySelector('.lb-st[data-st=\"h2\"]')"
                ".dispatchEvent(new MouseEvent('click',{bubbles:true}))")
    time.sleep(.3)
    pg.keyboard.press("Escape")
    time.sleep(.6)
    n = _note(pg, "n3")
    assert "<b>large</b>" in n["html"], n["html"]
    assert 'data-list="bullet">Thresholds of 1 are quite low' in n["html"], n["html"]
    assert 'data-st="h2">Changes still at 1 though' in n["html"], n["html"]
    assert n["text"].split("\n") == LONG.split("\n")
    # opened again, as kept: Tab takes the bullet a level in, and "- " at
    # the start of a new line is a bullet, as in a logbook
    _open_note(pg, "n3")
    # (a note with a heading opens as a page: jnLong)
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-body b,"
                       ".jn-pgv .jn-ed-body b').textContent") == "large"
    _caret_in(pg, 1, 0)
    pg.keyboard.press("Tab")
    time.sleep(.2)
    _caret_in(pg, 0, len(LONG.split("\n")[0]))
    pg.keyboard.press("Enter")
    pg.keyboard.type("- a new point")
    time.sleep(.2)
    pg.keyboard.press("Escape")
    time.sleep(.6)
    h = _note(pg, "n3")["html"]
    assert 'data-lvl="1"' in h, h
    assert 'data-list="bullet">a new point' in h, h


def test_insert_organise_and_view_and_a_note_as_a_page(pg):
    _open_page(pg)
    click(pg, "#rbn-tab-images")
    for sel in ("#jn-ins-pic", "#jn-ins-draw", "#jn-ins-items", "#jn-link",
                "#jn-embed", "#jn-tag", "#jn-nq"):
        assert _shown(pg, sel), sel
    click(pg, "#rbn-tab-jnorg")
    for sel in ("#jn-goto", "#jn-today", "#jn-types-edit", "#jn-tpl-new",
                "#jn-labels"):
        assert _shown(pg, sel), sel
    ribbon_click(pg, "#jn-labels")
    time.sleep(.4)
    assert pg.evaluate("!!document.querySelector('.jn-modal .jn-labs-h')")
    pg.keyboard.press("Escape")
    time.sleep(.4)
    click(pg, "#rbn-tab-view")
    assert not pg.evaluate("!!document.querySelector('.jn-cal')"
                           "&&!!document.querySelector('.jn-cal').offsetParent")
    ribbon_click(pg, "#jn-cal")
    time.sleep(.5)
    assert pg.evaluate("!!document.querySelector('.jn-cal')")
    ribbon_click(pg, "#jn-cal")
    time.sleep(.4)
    # Checkboxes on Insert, with a note open: its lines are a checklist
    click(pg, "#rbn-tab-home")
    _open_note(pg, "n1")
    click(pg, "#rbn-tab-images")
    ribbon_click(pg, "#jn-ins-items")
    time.sleep(.4)
    pg.keyboard.press("Escape")
    time.sleep(.5)
    assert [i["t"] for i in _note(pg, "n1")["items"]] == [
        "Trends are all over the place"]
    # a note as a page: a sheet, the same ribbon, no row of B I U on it
    click(pg, "#rbn-tab-home")
    _open_note(pg, "n3")
    click(pg, ".jn-modal .jn-ed-pgbtn")
    time.sleep(1)
    assert pg.evaluate("!!document.querySelector('.jn-pgv .jn-ed-pg')")
    assert not pg.evaluate("!!document.querySelector('.jn-pgv .jn-ed-fmt')")
    pg.evaluate("""()=>{const b=document.querySelector('.jn-pgv .jn-ed-body');
      b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,button:0}));b.focus();
      const p=b.querySelector(':scope>p');const r=document.createRange();
      r.setStart(p.firstChild,0);r.collapse(true);
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""")
    time.sleep(.3)
    assert _shown(pg, "#fmt-bold")
    pg.evaluate("document.querySelector('.lb-st[data-st=\"h1\"]')"
                ".dispatchEvent(new MouseEvent('click',{bubbles:true}))")
    time.sleep(.5)
    assert pg.evaluate("[...document.querySelectorAll('.jn-pgv-out button')]"
                       ".map(b=>b.textContent)")[0].startswith("As there can be")


def test_home_lists_a_notes_page_kept_in_a_project(pg):
    pg.evaluate("SemApp.goHome(true)")
    time.sleep(1)
    click(pg, "#welcome-side-notes")
    time.sleep(.5)
    rows = pg.evaluate("[...document.querySelectorAll('#welcome-pres .recent-i,"
                       "#welcome-pres-pins .recent-i')].map(r=>({n:r.querySelector("
                       "'.recent-nm').textContent,p:(r.querySelector('.recent-fold')"
                       "||{}).textContent||''}))")
    assert {"n": "Notes", "p": " post-doc"} in rows, rows
