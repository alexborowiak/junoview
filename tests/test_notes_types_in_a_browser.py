"""Types and properties, in a browser.

A notes page of forty-odd notes with long titles, two people, three books and
a meeting among them, opened from a file. Down the side, Types lists the types
its notes are of. A plain note is made a Person from its Type button and its
Role written at its top; the card says so. A meeting's People links a person
found by typing, and the link opens her note. Book shows the books; Table
shows them as a table, sorted by Year both ways, filtered by Read and by
words, a year and a tick written in its cells, and New book makes one. Group
by type puts the notes in a section a type. Edit types makes Recipe with
Serves, a number; a note is made a Recipe and given 4; Serves made text takes
the 4 off; Recipe deleted leaves its note plain; Ctrl+Z brings both back; and
it is all there after a reload. Seen at 1300, 1200 and 1100 px, dark and
light.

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
    notes_filter,
    ribbon_click,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _library(path):
    notes = [{"id": f"n{i}", "title": f"Note {i}: what the reviewers said about "
              f"the September sea ice figure and the baseline we chose",
              "text": "A line of words.", "made": 1000 + i, "at": 1000 + i}
             for i in range(38)]
    notes[:0] = [
        {"id": "ada", "title": "Ada Lovelace", "text": "Chairs the panel.",
         "type": "person", "props": {"role": "Chair"}, "made": 9, "at": 9},
        {"id": "grace", "title": "Grace Hopper", "text": "", "type": "person",
         "made": 9, "at": 9},
        {"id": "dune", "title": "Dune", "text": "", "type": "book",
         "props": {"author": "Frank Herbert", "year": 1965, "read": 1},
         "made": 9, "at": 9},
        {"id": "emma", "title": "Emma", "text": "", "type": "book",
         "props": {"author": "Jane Austen", "year": 1815}, "made": 9, "at": 9},
        {"id": "beloved", "title": "Beloved", "text": "", "type": "book",
         "props": {"author": "Toni Morrison", "year": 1987, "read": 1},
         "made": 9, "at": 9},
        {"id": "kick", "title": "Project kick-off", "text": "Agenda first.",
         "type": "meeting", "props": {"date": "2026-11-20"}, "made": 9,
         "at": 9},
    ]
    page = {"name": "Field notes", "kind": "notes", "cards": notes,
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
    path = _library(tmp_path / "field.json")
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(path))
    time.sleep(2)
    page.evaluate("n => SemApp.deckChoose(n)", "Field notes")
    page.wait_for_function("!!document.querySelector('#deck-notes .jn-main')",
                           timeout=15000)
    time.sleep(1)


def _notes(page):
    return {n["id"]: n for n in page.evaluate("SemApp.notesOf('Field notes')")}


def _types(page):
    return page.evaluate("SemApp.notesTypes('Field notes')")


def _texts(page, sel):
    return page.evaluate("q => [...document.querySelectorAll(q)].map("
                         "e => e.textContent.trim())", sel)


def _rows(page):
    return page.evaluate("[...document.querySelectorAll('.jn-tbl tbody "
                         "tr[data-id]')].map(r=>r.dataset.id)")


def _menu_pick(page, words):
    click(page, ".sh-menu .vw-opt", text=words)
    time.sleep(.4)


def test_types_properties_the_table_and_edit_types(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site)
    _open(pg, tmp_path)
    # Home's Type lists the types the notes are of
    ribbon_click(pg, "#jn-f-type")
    time.sleep(.4)
    assert _texts(pg, ".jn-filtmenu .vw-opt") == [
        "Any type", "Note, of no type", "Person", "Meeting", "Book"]
    pg.keyboard.press("Escape")
    time.sleep(.3)
    # a plain note made a Person, its Role written at its top
    click(pg, '.jn-card[data-id="n0"] .jn-title')
    time.sleep(.5)
    # Type is a button along the note's foot
    click(pg, "#jn-modal .jn-o-type")
    time.sleep(.3)
    _menu_pick(pg, "Person")
    assert _texts(pg, "#jn-modal .jn-prop-n") == ["Role", "Organisation",
                                                  "Email"]
    click(pg, "#jn-modal .jn-prop-in")
    pg.keyboard.type("Reviewer")
    time.sleep(.8)
    pg.keyboard.press("Escape")
    time.sleep(.5)
    n0 = _notes(pg)["n0"]
    assert n0["type"] == "person" and n0["props"] == {"role": "Reviewer"}
    # (design pass 1: the type an icon before the title)
    assert pg.evaluate("document.querySelector('.jn-card[data-id=\"n0\"] "
                       ".jn-title-ic').getAttribute('aria-label')") == "Person"
    assert _texts(pg, '.jn-card[data-id="n0"] .jn-cprop') == ["RoleReviewer"]
    # a meeting's People: a person found by typing, and the link opens her
    click(pg, '.jn-card[data-id="kick"] .jn-title')
    time.sleep(.5)
    click(pg, "#jn-modal .jn-prop-add")
    time.sleep(.4)
    pg.keyboard.type("ada")
    time.sleep(.2)
    assert _texts(pg, ".jn-linkpick .vw-opt") == ["Ada Lovelace"]
    pg.keyboard.press("Enter")
    time.sleep(.5)
    assert _notes(pg)["kick"]["props"]["people"] == ["ada"]
    click(pg, "#jn-modal .jn-prop-lk", text="Ada Lovelace")
    time.sleep(.5)
    assert pg.evaluate("document.querySelector('#jn-modal .jn-ed-title').value"
                       ) == "Ada Lovelace"
    pg.keyboard.press("Escape")
    time.sleep(.4)
    # Book, and its table
    notes_filter(pg, "#jn-f-type", "Book")
    time.sleep(.5)
    assert sorted(pg.evaluate("[...document.querySelectorAll('#deck-notes "
                              ".jn-card')].map(c=>c.dataset.id)")) == [
        "beloved", "dune", "emma"]
    ribbon_click(pg, '#jn-views [data-view="table"]')
    time.sleep(.5)
    assert _texts(pg, ".jn-tbl thead .jn-tbl-sort") == [
        "Title", "Author", "Year", "Read", "Edited"]
    click(pg, ".jn-tbl-sort", text="Year")
    assert _rows(pg) == ["emma", "dune", "beloved"]
    click(pg, ".jn-tbl-sort", text="Year")
    assert _rows(pg) == ["beloved", "dune", "emma"]
    pg.select_option('.jn-tbl-f select[aria-label="Filter by Read"]', "yes")
    time.sleep(.3)
    assert _rows(pg) == ["beloved", "dune"]
    pg.select_option('.jn-tbl-f select[aria-label="Filter by Read"]', "")
    click(pg, '.jn-tbl-f input[aria-label="Filter by Author"]')
    pg.keyboard.type("aust")
    time.sleep(.3)
    assert _rows(pg) == ["emma"]
    assert _texts(pg, ".jn-tbl-top .jn-sec-n") == ["1 of 3"]
    pg.keyboard.press("Escape")
    time.sleep(.3)
    assert len(_rows(pg)) == 3
    # written in where it stands: a year, a tick
    year = '.jn-tbl tr[data-id="emma"] input[aria-label="Year"]'
    click(pg, year)
    pg.keyboard.press("Control+a")
    pg.keyboard.type("1816")
    pg.keyboard.press("Tab")
    time.sleep(.6)
    assert _notes(pg)["emma"]["props"]["year"] == 1816
    # the keyboard is where it was, after the table is drawn again
    assert pg.evaluate("document.activeElement.getAttribute('aria-label')"
                       ) == "Read"
    pg.keyboard.press("Space")
    time.sleep(.6)
    assert _notes(pg)["emma"]["props"]["read"] == 1
    # New book: a note of the type, kept once written in
    click(pg, ".jn-tbl-new")
    time.sleep(.5)
    assert _texts(pg, "#jn-modal .jn-type-h") == ["Book"]
    pg.keyboard.type("Atlas")
    pg.keyboard.press("Escape")
    time.sleep(.5)
    books = [n for n in _notes(pg).values() if n.get("type") == "book"]
    assert sorted(n["title"] for n in books) == ["Atlas", "Beloved", "Dune",
                                                 "Emma"]
    assert len(_rows(pg)) == 4
    # Group by type, from the ribbon
    ribbon_click(pg, "#jn-f-clear")
    time.sleep(.3)
    ribbon_click(pg, "#jn-vw-grid")
    time.sleep(.3)
    ribbon_click(pg, "#jn-types-group")
    time.sleep(.5)
    assert pg.evaluate("document.getElementById('jn-types-group')"
                       ".getAttribute('aria-pressed')") == "true"
    assert _texts(pg, "#deck-notes .jn-sec-t") == ["Person", "Meeting", "Book",
                                                   "Note"]
    ribbon_click(pg, "#jn-types-group")
    time.sleep(.4)
    # Edit types: Recipe, with Serves, a number
    ribbon_click(pg, "#jn-types-edit")
    time.sleep(.5)
    click(pg, ".jn-types-new")
    time.sleep(.4)
    pg.keyboard.type("Recipe")
    pg.keyboard.press("Tab")
    time.sleep(.4)
    pn = '.jn-types .jn-type-pn'
    click(pg, pn)
    pg.keyboard.press("Control+a")
    pg.keyboard.type("Serves")
    pg.keyboard.press("Tab")
    time.sleep(.3)
    pg.select_option(".jn-types .jn-type-pk", "num")
    time.sleep(.3)
    click(pg, ".jn-types-done")
    time.sleep(.4)
    rec = [t for t in _types(pg) if t["name"] == "Recipe"][0]
    assert [(p["name"], p["k"]) for p in rec["props"]] == [("Serves", "num")]
    click(pg, '.jn-card[data-id="n1"] .jn-title')
    time.sleep(.5)
    click(pg, "#jn-modal .jn-o-type")       # the note's Type
    time.sleep(.3)
    _menu_pick(pg, "Recipe")
    click(pg, '#jn-modal input[aria-label="Serves"]')
    pg.keyboard.type("4")
    pg.keyboard.press("Tab")
    time.sleep(.4)
    pg.keyboard.press("Escape")
    time.sleep(.5)
    assert _notes(pg)["n1"]["props"] == {rec["props"][0]["id"]: 4}
    # Serves made words: the number is taken off, once that is agreed to
    ribbon_click(pg, "#jn-types-edit")    # on Organise
    time.sleep(.5)
    click(pg, ".jn-types-list .jn-nav", text="Recipe")
    time.sleep(.3)
    pg.select_option(".jn-types .jn-type-pk", "text")
    time.sleep(.4)
    assert "props" in _notes(pg)["n1"]
    click(pg, "#ask-ok")
    time.sleep(.4)
    assert "props" not in _notes(pg)["n1"]
    # deleted: the note stays, plain
    click(pg, ".jn-type-del")
    time.sleep(.4)
    click(pg, "#ask-ok")
    time.sleep(.5)
    click(pg, ".jn-types-done")
    time.sleep(.4)
    assert "type" not in _notes(pg)["n1"]
    assert not [t for t in _types(pg) if t["name"] == "Recipe"]
    # Ctrl+Z brings the type and the note's type back
    pg.evaluate("document.getElementById('deck-notes').focus()")
    pg.keyboard.press("Control+z")
    time.sleep(.5)
    assert [t for t in _types(pg) if t["name"] == "Recipe"]
    assert _notes(pg)["n1"]["type"] == rec["id"]
    # kept
    time.sleep(1.5)
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1)
    after = _notes(pg)
    assert after["n0"]["props"] == {"role": "Reviewer"}
    assert after["emma"]["props"]["year"] == 1816
    assert after["kick"]["props"]["people"] == ["ada"]
    assert [t for t in _types(pg) if t["name"] == "Recipe"]
    assert not errors, errors
    ctx.close()


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_types_at_the_owners_widths(browser, site, tmp_path, light):
    ctx, pg, errors = _page(browser, site, light=light)
    _open(pg, tmp_path)
    shots = tmp_path / "shots"
    shots.mkdir()
    notes_filter(pg, "#jn-f-type", "Book")
    time.sleep(.4)
    ribbon_click(pg, '#jn-views [data-view="table"]')
    time.sleep(.4)
    for w in (1300, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 820})
        time.sleep(.8)
        # the ribbon (Table among Home's views) on one row, the table
        # inside its column
        geo = pg.evaluate("""(()=>{const b=document.getElementById('edit-tools'),
          m=document.querySelector('#deck-notes .jn-main');
          const t=document.querySelector('.jn-tbl-scroll').getBoundingClientRect();
          return {one:b.scrollWidth<=b.clientWidth+1,
            inside:t.right<=m.getBoundingClientRect().right+1};})()""")
        assert geo["one"] and geo["inside"], geo
        pg.screenshot(path=str(shots / f"table-{w}.png"))
        click(pg, '.jn-tbl tr[data-id="dune"] .jn-tbl-open')
        time.sleep(.5)
        pg.screenshot(path=str(shots / f"book-{w}.png"))
        pg.keyboard.press("Escape")
        time.sleep(.4)
    ribbon_click(pg, "#jn-types-edit")
    time.sleep(.5)
    pg.screenshot(path=str(shots / "edit-types-1100.png"))
    click(pg, ".jn-types-done")
    time.sleep(.3)
    ribbon_click(pg, "#jn-f-clear")
    time.sleep(.3)
    ribbon_click(pg, "#jn-types-group")
    time.sleep(.5)
    pg.screenshot(path=str(shots / "grouped-1100.png"))
    ribbon_click(pg, "#jn-types-group")
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()
