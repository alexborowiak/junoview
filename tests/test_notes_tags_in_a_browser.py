"""Tags in the text, in a real Chromium.

#word typed in a note's text is a label of the note, made if it is new, and
coloured as it is typed; # opens a list of the labels there are; on a card a
tag is drawn as one, and a press on it shows the notes with it;
#project/alpha is listed under #project down the side, and pressing #project
shows both. A tag taken out of the text takes its label off; one given with
Labels stays. Tag on the ribbon and the note's Tag button start one.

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
    notes_filter,
    ribbon_click,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _library(path):
    cards = [{"id": f"k{i}", "title": f"Note {i} with a long title",
              "text": f"Words {i}.", "made": 1000 + i, "at": 1000 + i}
             for i in range(45)]
    cards[3].update(text="Field work #project/alpha and #ideas",
                    labels=["project/alpha", "ideas"])
    cards[4].update(text="Plan #project", labels=["project"])
    cards[5].update(labels=["Paper"])
    page = {"name": "Notes", "kind": "notes", "cards": cards,
            "labels": ["Paper", "project", "project/alpha", "ideas"],
            "slides": [{"layout": "blank", "panes": []}]}
    # (a second file: a .junoview of one file is opened as the file's name)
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


def _open(pg, nid):
    pg.evaluate("i => document.querySelector(`.jn-card[data-id=${i}] "
                ".jn-words`).click()", nid)
    time.sleep(.6)
    pg.evaluate("""() => {const b=document.querySelector('.jn-modal .jn-ed-body');
        b.focus();const s=getSelection();s.selectAllChildren(b);
        s.collapseToEnd();}""")


def _rows(pg):
    return pg.evaluate("[...document.querySelectorAll('.jn-ac .jn-ac-row')]"
                       ".map(b=>b.querySelector('.jn-ac-t').textContent)")


def test_a_tag_typed_is_a_label(pg):
    _open(pg, "k10")
    pg.keyboard.type(" for the #fieldwork trip and #pro")
    time.sleep(.9)
    # the labels there are, narrowed as you type
    assert _rows(pg) == ["#project", "#project/alpha"]
    # kept in the pause, the tag being typed is not a label yet
    assert "pro" not in pg.evaluate("SemApp.notesLabels('Notes')")
    assert "fieldwork" in pg.evaluate("SemApp.notesLabels('Notes')")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    time.sleep(.3)
    # coloured as typed: the page's own highlight, nothing in the words
    assert pg.evaluate("CSS.highlights.get('jn-tag').size") >= 2
    assert "<span" not in pg.evaluate(
        "document.querySelector('.jn-modal .jn-ed-body').innerHTML")
    pg.keyboard.press("Escape")
    time.sleep(.6)
    n = _note(pg, "k10")
    assert n["labels"] == ["fieldwork", "project/alpha"]
    assert "fieldwork" in pg.evaluate("SemApp.notesLabels('Notes')")
    # a tag taken out takes its label off; one given with Labels stays
    pg.evaluate("SemApp.notesDo('Notes',[{k:'set',ids:['k10'],"
                "f:{labels:['fieldwork','project/alpha','Paper']}}])")
    time.sleep(.3)
    _open(pg, "k10")
    pg.evaluate("""() => {const b=document.querySelector('.jn-modal .jn-ed-body');
      const w=document.createTreeWalker(b,NodeFilter.SHOW_TEXT);let t;
      while((t=w.nextNode()))
        t.nodeValue=t.nodeValue.replace('#project/alpha','');
      b.dispatchEvent(new Event('input',{bubbles:true}));}""")
    time.sleep(.2)
    pg.keyboard.press("Escape")
    time.sleep(.6)
    assert _note(pg, "k10")["labels"] == ["fieldwork", "Paper"]
    # #2026 is a number, not a tag
    _open(pg, "k11")
    pg.keyboard.type(" in #2026 and page#anchor")
    pg.keyboard.press("Escape")
    time.sleep(.6)
    assert "labels" not in _note(pg, "k11")


def test_a_tag_on_a_card_shows_its_notes(pg):
    tag = ".jn-card[data-id=k3] .jn-tag"
    assert pg.evaluate(f"[...document.querySelectorAll('{tag}')]"
                       ".map(t=>t.textContent)") == ["#project/alpha", "#ideas"]
    click(pg, tag, text="#project/alpha")
    time.sleep(.5)
    assert pg.evaluate("[...document.querySelectorAll('.jn-card')]"
                       ".map(c=>c.dataset.id)") == ["k3"]
    # Home's Label: #project/alpha set in under #project; #project shows both
    ribbon_click(pg, "#jn-f-clear")
    ribbon_click(pg, "#jn-f-lab")
    time.sleep(.4)
    rows = pg.evaluate("""() => [...document.querySelectorAll(
        '.jn-filtmenu .vw-opt')].map(b=>[b.textContent.trim(),
          parseFloat(getComputedStyle(b).paddingLeft)])""")
    at = {r[0]: r[1] for r in rows}
    assert list(at)[-4:] == ["Paper", "project", "alpha", "ideas"], rows
    assert at["alpha"] > at["project"]
    pg.keyboard.press("Escape")
    time.sleep(.3)
    notes_filter(pg, "#jn-f-lab", "project")
    assert sorted(pg.evaluate("[...document.querySelectorAll('.jn-card')]"
                              ".map(c=>c.dataset.id)")) == ["k3", "k4"]


def test_tag_on_the_ribbon_and_in_the_note(pg):
    click(pg, ".jn-take-in")
    time.sleep(.4)
    pg.keyboard.type("Remember ")
    ribbon_click(pg, "#jn-tag")
    time.sleep(.4)
    assert pg.evaluate("!!document.querySelector('.jn-take .jn-ed')")
    assert "#ideas" in _rows(pg)
    pg.keyboard.type("ide")
    pg.keyboard.press("Enter")
    time.sleep(.2)
    pg.keyboard.press("Escape")
    time.sleep(.6)
    n = pg.evaluate("SemApp.notesOf('Notes')")[0]
    assert n["text"].startswith("Remember #ideas")
    assert n["labels"] == ["ideas"]
    _open(pg, "k12")
    click(pg, "#rbn-tab-images")         # Insert's Tag
    ribbon_click(pg, "#jn-tag")
    time.sleep(.3)
    assert len(_rows(pg)) == 4
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    time.sleep(.4)
