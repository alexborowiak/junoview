"""The side pane's list of every presentation, in a real Chromium.

A library of thirty-one presentations opened from one file. The pane is
opened from the slide editor's View > Presentations. A real mouse drag of a
deck onto a folder (the browser's own drag and drop did nothing here, so
the list's drag is the pointer's). The keyboard walks the tree without
losing its place when the list is drawn again. The right-click menu's Move
to. A row's slides show beside the pane when it is pointed at. An autosave
leaves the row under the pointer alone. In narrow windows the pane does not
cover the editor's File button.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import (
    ROOT,
    center,
    click,
    drag,
    focused,
    import_library,
    launch,
    library_file,
    open_page,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview")
    yield url, lib
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    url, lib = site
    with sync.sync_playwright() as pw:
        browser = launch(pw)
        if browser is None:
            pytest.skip("Chromium unavailable")
        ctx, pg, errors = open_page(browser, url)
        import_library(pg, lib)
        click(pg, "#rbn-tab-view")
        click(pg, "#vw-files")
        time.sleep(0.6)
        yield pg
        assert not errors, errors
        browser.close()


def _folder_of(page, name):
    return page.evaluate("(n) => (SemApp.deckNames().find(d=>d.name===n)"
                         "||{}).folder", name)


def test_every_deck_is_listed_in_its_folders_in_the_pane(page):
    rows = page.evaluate("""() => [...document.querySelectorAll(
      '#pj-pres-list .rp-row')].map(r=>r.dataset.key)""")
    assert "f:Teaching" in rows and "f:Conferences" in rows
    assert "p:Scratch" in rows and "p:Week 1 lecture" in rows
    # the pane is the presentations' alone (a repository is a tab of its
    # own), with the count on its title, and the list its height
    view = page.evaluate("""() => ({tab:document.querySelector(
        '#filespane .fs-title').textContent.trim()
        .indexOf('Presentations')===0,
      n:document.getElementById('pj-pres-n').textContent,
      list:Math.round(document.getElementById('pj-pres-list')
        .getBoundingClientRect().height),
      pane:Math.round(document.getElementById('filespane')
        .getBoundingClientRect().height)})""")
    assert view["tab"] is True and view["n"] == "31", view
    assert view["list"] > view["pane"] * 0.6, view
    # the editor stands beside the pane
    assert page.evaluate("""() => Math.round(document.getElementById('deck')
      .getBoundingClientRect().left)""") == page.evaluate(
        "Math.round(document.getElementById('filespane')"
        ".getBoundingClientRect().right)")
    # the how-to is behind the "?", and a row's own tooltip is one line
    assert page.evaluate("""() => !!document.querySelector(
      '#pj-pres-h .jv-q[data-q]')""")
    assert "\n" not in page.evaluate("""() => document.querySelector(
      '#pj-pres-list .pj-row').getAttribute('title')""")


def test_a_real_drag_files_a_deck_and_escape_calls_one_off(page):
    assert not _folder_of(page, "Scratch")
    src = center(page, "#pj-pres-list .pj-row", 0, "Scratch")
    dst = center(page, "#pj-pres-list .pj-dir", 0, "Teaching")
    drag(page, src, dst)
    assert _folder_of(page, "Scratch") == "Teaching"
    # nothing opened by the release
    assert page.evaluate("SemApp.deckState().name") == "Week 1 lecture"
    # a drag called off with Escape files nothing
    src = center(page, "#pj-pres-list .pj-row", 0, "Methods")
    dst = center(page, "#pj-pres-list .pj-dir", 0, "Conferences")
    drag(page, src, dst, release=False)
    assert page.evaluate("document.querySelectorAll('#filespane .dropping')"
                         ".length") == 1
    page.keyboard.press("Escape")
    page.mouse.up()
    time.sleep(0.4)
    assert not _folder_of(page, "Methods")
    assert page.evaluate("document.querySelectorAll('#filespane .dropping')"
                         ".length") == 0


def test_the_keyboard_walks_the_tree_and_keeps_its_place(page):
    click(page, "#pj-pres-list .pj-dir", 0, "Conferences")   # folds it
    assert focused(page) == "f:Conferences"     # not lost to the page
    page.keyboard.press("ArrowRight")           # opens it again
    time.sleep(0.3)
    assert page.evaluate("""() => document.querySelector('[data-key="f:Conferences"]')
      .getAttribute('aria-expanded')""") == "true"
    assert focused(page) == "f:Conferences"
    page.keyboard.press("ArrowDown")
    assert focused(page) == "p:AGU 2026"
    page.keyboard.press("ArrowLeft")            # to its folder
    assert focused(page) == "f:Conferences"
    page.keyboard.press("End")
    last = focused(page)
    page.keyboard.press("Home")
    assert focused(page) != last
    # one Tab stop for the whole tree
    assert page.evaluate("""() => [...document.querySelectorAll(
      '#pj-pres-list .rp-row')].filter(r=>r.tabIndex===0).length""") == 1
    # Enter opens the deck the keyboard is on
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    time.sleep(1.2)
    assert page.evaluate("SemApp.deckState().name") == "AGU 2026"
    # opening it gave the editor the keyboard; back into the list from
    # Find, and Escape there goes back to the slide -- never down the
    # editor's own ladder, out of the editor
    click(page, "#pj-find")
    page.keyboard.press("ArrowDown")
    assert focused(page).startswith(("f:", "p:"))
    page.keyboard.press("Escape")
    time.sleep(0.3)
    assert focused(page) == "deck-stage"
    assert page.evaluate("!!SemApp.deckState()")


def test_the_menu_has_every_verb_and_moves_a_deck(page):
    click(page, "#pj-pres-list .pj-row", 0, "Backup slides", button="right")
    words = page.evaluate("""() => [...document.querySelectorAll(
      '.pj-menu:not([hidden]) .vw-opt')].map(b=>b.textContent.trim())""")
    for w in ("Open", "Open in a tab, and stay here", "Duplicate",
              "Pin to Recent", "Lab meetings", "No folder",
              "A new folder"):
        assert w in words, (w, words)
    assert any(w.startswith("Rename") for w in words)
    assert any(w.startswith("Delete") for w in words)
    click(page, ".pj-menu:not([hidden]) .vw-opt", 0, "Lab meetings")
    assert _folder_of(page, "Backup slides") == "Lab meetings"
    # and the menu key opens it on the row the keyboard is on (from the
    # Find field, the down arrow goes into the list)
    click(page, "#pj-find")
    page.keyboard.press("ArrowDown")
    time.sleep(0.2)
    assert focused(page).startswith(("f:", "p:"))
    page.keyboard.press("Shift+F10")
    time.sleep(0.4)
    assert page.evaluate("!!document.querySelector('.pj-menu:not([hidden])')")
    page.keyboard.press("Escape")


def test_a_row_pointed_at_shows_its_slides(page):
    c = center(page, "#pj-pres-list .pj-row", 0, "Workshop intro")
    page.mouse.move(c[0] - 40, c[1], steps=4)
    time.sleep(0.9)
    pv = page.evaluate("""() => {const p=document.getElementById('pj-pv');
      return p&&!p.hidden?{n:p.querySelectorAll('.pv-slide').length,
        name:(p.querySelector('.pv-name')||{}).textContent,
        left:Math.round(p.getBoundingClientRect().left)}:null;}""")
    pane = page.evaluate("Math.round(document.getElementById('filespane')"
                         ".getBoundingClientRect().right)")
    assert pv and pv["name"] == "Workshop intro" and pv["n"] >= 3
    assert pv["left"] >= pane
    page.mouse.move(700, 400, steps=4)
    time.sleep(0.3)
    assert page.evaluate("document.getElementById('pj-pv').hidden")


def test_an_autosave_leaves_the_row_under_the_pointer_alone(page):
    c = center(page, "#pj-pres-list .pj-row", 0, "Keynote draft")
    page.mouse.move(c[0], c[1], steps=3)
    page.evaluate("""() => {document.querySelector(
      '#pj-pres-list .rp-row[data-key="p:Keynote draft"]')._mark=1;}""")
    # an edit to the deck on screen, and its save: the library is drawn
    # again, the list is not
    page.evaluate("document.getElementById('film-add').click()")
    time.sleep(2.5)
    assert page.evaluate("""() => document.querySelector(
      '#pj-pres-list .rp-row[data-key="p:Keynote draft"]')._mark===1""")


def test_narrow_windows_never_cover_the_editors_bars(page):
    page.set_viewport_size({"width": 940, "height": 700})
    time.sleep(0.8)
    # 900 and wider: the editor steps aside, as it does at 1000
    geo = page.evaluate("""() => ({deck:Math.round(document.getElementById('deck')
      .getBoundingClientRect().left),pane:Math.round(document.getElementById(
      'filespane').getBoundingClientRect().right)})""")
    assert geo["deck"] == geo["pane"]
    # narrower: the pane floats over the editor, under its bars
    page.set_viewport_size({"width": 820, "height": 700})
    time.sleep(0.8)
    hit = page.evaluate("""() => {const b=document.getElementById('dc-file');
      const r=b.getBoundingClientRect();
      const el=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
      return {file:!!(el&&el.closest('#dc-file')),
        paneTop:Math.round(document.getElementById('filespane')
          .getBoundingClientRect().top),
        bars:Math.round(document.getElementById('edit-tools')
          .getBoundingClientRect().bottom)};}""")
    assert hit["file"], hit
    assert hit["paneTop"] >= hit["bars"] - 1, hit
