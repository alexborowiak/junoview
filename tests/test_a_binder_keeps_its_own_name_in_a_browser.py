"""A double-click on the lit tab renames what the tab names, in a real
Chromium.

A binder holding "sea-ice" is renamed through its tab, and sea-ice keeps its
name. A talk (sea-ice with a live copy of work-and-future-organisation at its
front) renamed through its tab is renamed with no question asked, and its own
slides keep the name "sea-ice": on screen, after a reload, and when the talk
is renamed while closed. Nothing in the UI makes a binder any more.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import (
    ROOT,
    click,
    contents_up,
    deck,
    import_library,
    launch,
    library_file,
    open_from_file_control,
    open_link_picker,
    open_page,
    peek_files,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

TALK, PART, NEW = "sea-ice", "work-and-future-organisation", "Climate lectures"
BINDER = {"name": "Binder", "kind": "binder", "slides": [],
          "members": [{"deck": TALK}], "at": TALK, "play": "one"}


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[deck(TALK, 7), deck(PART, 14),
                              BINDER])
    yield url, lib
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    url, lib = site
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx, pg, errors = open_page(browser, url)
    import_library(pg, lib)
    pg.evaluate("(n) => SemApp.deckChoose(n)", TALK)
    pg.wait_for_function("(n) => SemApp.deckState().name===n"
                         "&&document.getElementById('deck-sheets')", arg=TALK,
                         timeout=20000)
    time.sleep(0.6)
    yield pg
    assert not errors, errors
    browser.close()
    pw.stop()


def _ask_open(page):
    page.wait_for_function("!document.getElementById('ask-dlg').hidden",
                           timeout=10000)


def _state(page):
    return page.evaluate("""() => ({
      lit:[...document.querySelectorAll('.top-pres-tab.current')]
        .map(t=>t.textContent.trim().replace(/\\u25be$/,'')),
      onScreen:SemApp.deckState().name,
      rows:document.querySelectorAll('#film-list .film-row').length,
      heads:[...document.querySelectorAll('#film-list .film-sec')]
        .map(h=>h.querySelector('.film-sec-t').textContent),
      names:SemApp.deckNames().map(n=>n.name)})""")


def _rename_lit_tab(page, to):
    """Renames through a double-click on the tab you are in."""
    x, y = page.evaluate("""() => {const r=document.querySelector(
      '.top-pres-tab.current').getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2];}""")
    page.mouse.dblclick(x, y)
    page.wait_for_function(
        "!document.getElementById('qat-nameedit').hidden", timeout=5000)
    held = page.evaluate("document.getElementById('qat-nameedit').value")
    page.keyboard.press("Control+a")
    page.keyboard.type(to)
    page.keyboard.press("Enter")
    time.sleep(0.8)
    return held


def _owner_talk(page):
    # the sheet bar's Add makes files in a folder; linking a presentation in
    # as a part is the Combine tab's Link one in
    open_link_picker(page)
    page.wait_for_function("!!document.getElementById('deck-parts')",
                           timeout=5000)
    click(page, "#deck-parts .prt-row", 0, PART)
    _ask_open(page)
    click(page, "#ask-ok")
    contents_up(page)
    page.keyboard.press("Escape")
    page.wait_for_function("!document.getElementById('deck-parts')",
                           timeout=10000)
    time.sleep(0.5)


def test_a_projects_name_renames_the_project_never_its_member(page):
    """In a project its open files are the tabs, so the lit tab is
    "sea-ice"; the project's own name heads its list of files beside the
    editor, and a double-click there renames the project, never sea-ice."""
    page.evaluate("(n) => SemApp.deckChoose(n)", "Binder")
    time.sleep(1.3)
    open_from_file_control(page, TALK)
    s = _state(page)
    assert s["lit"] == [TALK] and s["onScreen"] == TALK
    peek_files(page)
    x, y = page.evaluate("""() => {const r=document.getElementById(
      'fs-title-w').getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2];}""")
    page.mouse.dblclick(x, y)
    page.wait_for_function("!document.getElementById('ask-dlg').hidden",
                           timeout=5000)
    # the box holds the project's name -- never "sea-ice"
    assert page.evaluate(
        "document.getElementById('ask-in').value") == "Binder"
    page.keyboard.press("Control+a")
    page.keyboard.type(NEW)
    page.keyboard.press("Enter")
    time.sleep(1.0)
    s = _state(page)
    assert s["lit"] == [TALK] and s["onScreen"] == TALK
    assert NEW in s["names"] and TALK in s["names"]
    assert "Binder" not in s["names"]
    assert page.evaluate("SemApp.projOn()") == NEW
    assert page.evaluate("document.getElementById('fs-title-w')"
                         ".textContent") == NEW


def _heads(page):
    return page.evaluate("""() => [...document.querySelectorAll(
      '#film-list .film-sec .film-sec-t')].map(h=>h.textContent)""")


def test_the_owners_talk_renamed_keeps_its_own_slides_name(page):
    _owner_talk(page)
    assert _state(page)["heads"] == [PART, TALK]
    assert _rename_lit_tab(page, NEW) == TALK
    time.sleep(0.6)
    # no question: no binder is offered
    assert page.evaluate("document.getElementById('ask-dlg').hidden")
    s = _state(page)
    assert s["lit"] == [NEW] and s["onScreen"] == NEW
    assert NEW in s["names"] and TALK not in s["names"]
    assert "Binder" in s["names"] and len(
        [n for n in s["names"] if n.startswith(NEW)]) == 1
    # the group is renamed; the slides written in it are still sea-ice
    assert s["heads"] == [PART, TALK]
    assert page.evaluate("""() => [...document.querySelectorAll(
      '#sht-tabs .sht-tab')].map(t=>t.textContent.trim())""") == [PART, TALK]
    # ...after a reload too: the name rode the moved draft, and the address
    # has the new name, so the talk opens by itself
    assert page.evaluate("location.hash") == "#/pres/Climate%20lectures/s1"
    time.sleep(1.5)
    page.reload()
    page.wait_for_function("window.SemApp&&SemApp.deckState&&SemApp.deckState()",
                           timeout=30000)
    assert page.evaluate("SemApp.deckState().name") == NEW
    page.wait_for_function("document.querySelector('#film-list .film-sec')",
                           timeout=20000)
    time.sleep(1.0)
    assert _heads(page) == [PART, TALK]


def test_a_closed_talk_renamed_keeps_its_own_slides_name(page):
    _owner_talk(page)
    time.sleep(1.0)
    page.evaluate("(n) => SemApp.deckChoose(n)", PART)
    time.sleep(1.3)
    assert page.evaluate("SemApp.deckState().name") == PART
    assert page.evaluate("(a) => window.SemDeckRename(a[0],a[1])",
                         [TALK, NEW]) is True
    time.sleep(0.8)
    page.evaluate("(n) => SemApp.deckChoose(n)", NEW)
    time.sleep(1.5)
    assert page.evaluate("SemApp.deckState().name") == NEW
    assert _heads(page) == [PART, TALK]


def test_no_door_makes_a_binder(page):
    # File > New and the side panel's New: no Binder row, no hidden button
    assert page.evaluate("""() => [...document.querySelectorAll(
      '[data-for^="pr-new"]')].filter(b=>/binder/i.test(b.textContent))
      .length""") == 0
    assert page.evaluate("!document.getElementById('pr-newbinder')")
    # the Parts tab: nothing that makes a binder, nor links another
    # presentation in
    assert page.evaluate("!document.getElementById('pz-binder')")
    assert page.evaluate("!document.getElementById('pz-add')")
    # a loose file has no Add along its foot; a project's has the kinds of
    # file and Open, and no binder
    bar = "[...document.querySelectorAll('#sht-add')].filter(b=>b.offsetWidth)"
    assert page.evaluate(bar + ".length") == 0
    page.evaluate("t=>window.SemDeckImport(t,false)", json.dumps(
        {"junoview": 1, "presentations": [
            {"name": "Shelf - One", "slides": [{"items": [], "annots": []}]},
            {"name": "Shelf", "kind": "binder", "slides": [],
             "members": [{"deck": "Shelf - One", "own": 1}]}]}))
    open_from_file_control(page, "Shelf - One")
    click(page, "#sht-add")
    rows = page.evaluate("""() => [...document.querySelectorAll(
      '.sht-add-menu .sht-add-tile')].map(b=>b.textContent.trim())""")
    assert rows and not [r for r in rows if "binder" in r.lower()], rows
    page.keyboard.press("Escape")
