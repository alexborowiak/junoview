"""A notes page has no row over its notes, and its ribbon is one row, in a
browser.

A notes page of forty-five notes with long titles in a project, opened with
the project's files down the side and without them, at 1300, 1200 and 1100
px, dark and light: nothing stands between the ribbon and Take a note; the
search and the views are the ribbon's Home (Search, View) and the order its
View tab (Order ▾); the ribbon is one row, and at 1300 px every group of Home
is whole, beside the files too; the take-a-note row and the selection's bar
are each one row with nothing past their end. Search notes finds the notes
and Escape clears it; Ctrl+F and / bring Home up and type in it; Grid, List,
Board and Graph change the view and say which is on; a type's Table is among
them, and Board is not in the Bin; Order ▾ changes the order and wears it.
Narrower (a window of 900 px beside the files) Home is still one row with
every group on it. The selection's bar puts its buttons
at the top of More, where they work. Screenshots under the test's own folder.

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
    files_panel,
    launch,
    notes_filter,
    notes_show,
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
              "text": "A line of words.\nAnd another.", "made": 1000 + i,
              "at": 1000 + i} for i in range(45)]
    cards[3]["type"] = "book"
    cards[5]["type"] = "book"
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
    # the calendar is off until Calendar is pressed; the rows here are
    # measured with it on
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
    page.evaluate("n => SemApp.deckChoose(n)", PAGE)
    page.wait_for_function("!!document.querySelector('#deck-notes .jn-take')",
                           timeout=15000)
    time.sleep(1.2)
    return ctx, page, errors


# one row: every child that shows has its middle on one line, nothing is
# past the row's end, and the row is no taller than one line of it
ROW = """(q => {const b=document.querySelector(q);
  if(!b||!b.offsetParent) return null;
  const k=[...b.children].filter(x=>x.offsetParent&&x.getBoundingClientRect().height>0);
  const r=b.getBoundingClientRect(),mids=k.map(x=>{
    const c=x.getBoundingClientRect();return (c.top+c.bottom)/2;});
  // (its end is inside its padding: the bar's padding is the board's
  // margin, and what reaches into it is cut off at the board's edge)
  const end=r.right-parseFloat(getComputedStyle(b).paddingRight)+1;
  return {one:Math.max(...mids)-Math.min(...mids)<4,
    over:b.scrollWidth>b.clientWidth+1,
    inside:k.every(x=>x.getBoundingClientRect().right<=end),
    // (and nothing squeezed narrower than its words)
    whole:k.every(x=>x.scrollWidth<=x.clientWidth+1),
    h:Math.round(r.height),
    words:k.map(x=>x.textContent.trim().slice(0,24))};})"""

# the ribbon: one row, nothing past its end, and which of Home's groups of
# a notes page are folded into a door
RIBBON = """(()=>{const b=document.getElementById('edit-tools');
  const gs=[...b.querySelectorAll('.rbn-grp')].filter(g=>
    g.getBoundingClientRect().width>0);
  const tops=gs.map(g=>Math.round(g.getBoundingClientRect().top));
  return {one:Math.max(...tops)-Math.min(...tops)<2
      &&b.scrollWidth<=b.clientWidth+1,
    folded:gs.filter(g=>g.classList.contains('rbn-folded')).map(g=>
      [...g.classList].find(c=>/^rbn-jn/.test(c))||g.className),
    shown:gs.map(g=>[...g.classList].find(c=>/^rbn-jn/.test(c))||'')
      .filter(Boolean)};})()"""

# what stands over the notes: nothing but Take a note, at the page's top
TOP = """(()=>{const h=document.getElementById('deck-notes'),
  m=h.querySelector('.jn-main'),t=h.querySelector('.jn-take');
  return {bar:!!h.querySelector('.jn-bar'),
    gap:Math.round(t.getBoundingClientRect().top-m.getBoundingClientRect().top),
    first:[...m.children].find(x=>x.offsetParent).className};})()"""


def _row(pg, q):
    return pg.evaluate(ROW, q)


def _one(pg, q):
    r = _row(pg, q)
    assert r and r["one"] and not r["over"] and r["inside"] and r["whole"], (
        q, r)
    return r


def _ribbon(pg):
    r = pg.evaluate(RIBBON)
    assert r["one"], r
    return r


def _search_w(pg):
    return pg.evaluate("document.getElementById('jn-q').closest('.jn-rq')"
                       ".getBoundingClientRect().width")


def _files(pg, on):
    files_panel(pg, on)
    time.sleep(.3)


def _shown(pg):
    return pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-card')]"
                       ".map(c=>c.dataset.id)")


def _pressed(pg):
    return pg.evaluate("[...document.querySelectorAll('#jn-views [data-view]')]"
                       ".filter(b=>b.getAttribute('aria-pressed')==='true')"
                       ".map(b=>b.dataset.view)")


def _tab(pg, t):
    pg.evaluate("t => document.querySelector('#rbn-tabs .rbn-tab[data-tab='+t"
                "+']').click()", t)
    time.sleep(.4)


def _home_on(pg):
    return pg.evaluate("document.querySelector('#rbn-tabs .rbn-tab"
                       "[data-tab=home]').getAttribute('aria-selected')"
                       ) == "true"


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_the_rows_at_the_owners_widths(browser, site, tmp_path, light):
    ctx, pg, errors = _page(browser, site, tmp_path, light=light)
    shots = tmp_path / "shots"
    shots.mkdir()
    for files in (True, False):
        _files(pg, files)
        for w in (1300, 1200, 1100):
            pg.set_viewport_size({"width": w, "height": 820})
            time.sleep(.8)
            top = pg.evaluate(TOP)
            # no bar: Take a note is the first thing on the page
            assert not top["bar"] and top["first"].startswith("jn-take"), top
            assert top["gap"] < 30, top
            rb = _ribbon(pg)
            # Search and View are Home's; at the owner's 1300 px nothing of
            # Home is folded, with the files down the side too
            assert "rbn-jnsearch" in rb["shown"], rb
            assert "rbn-jnview" in rb["shown"], rb
            assert "rbn-jnsearch" not in rb["folded"], rb
            if w == 1300:
                assert not rb["folded"], (files, w, rb)
            assert _search_w(pg) >= 150
            _one(pg, "#deck-notes .jn-take")
            pg.screenshot(path=str(shots / f"board-{w}-{int(files)}.png"))
    # beside the files at 1100 px: two notes selected, the selection's bar
    # one row, and what does not fit at the top of More
    _files(pg, True)
    pg.set_viewport_size({"width": 1100, "height": 820})
    time.sleep(.8)
    for i in (0, 1):
        click(pg, "#deck-notes .jn-card .jn-tick", idx=i)
    time.sleep(.4)
    # the selection's actions are the ribbon's Selected group, the ribbon
    # still one row
    assert pg.evaluate("document.getElementById('jn-sel-lab').textContent"
                       ) == "2 selected"
    words = pg.evaluate("[...document.querySelectorAll('#jn-sel-row .jn-btn')]"
                        ".map(b=>b.textContent.trim())")
    assert "Copy" in words and words[-2:] == ["Delete", "Unselect 2"], words
    _ribbon(pg)
    pg.screenshot(path=str(shots / "selected-1100.png"))
    n0 = len(pg.evaluate("n => SemApp.notesOf(n)", PAGE))
    pg.evaluate("[...document.querySelectorAll('#jn-sel-row .jn-btn')]"
                ".find(b=>b.textContent.trim()==='Copy').click()")
    time.sleep(.6)
    assert len(pg.evaluate("n => SemApp.notesOf(n)", PAGE)) == n0 + 2
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()


def test_search_view_and_order_on_the_ribbon(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    shots = tmp_path / "shots"
    shots.mkdir()
    # Search notes finds the notes, the row under the ribbon says how many,
    # and Escape clears it
    ribbon_click(pg, "#jn-q")
    pg.keyboard.type("Note 44")
    time.sleep(.6)
    assert _shown(pg) == ["k44"]
    assert pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-fchip"
                       ".on,#deck-notes .jn-fsay')].map(e=>e.textContent)"
                       ) == ["“Note 44” ×", "1 note"]
    pg.screenshot(path=str(shots / "search.png"))
    pg.keyboard.press("Escape")
    time.sleep(.5)
    assert len(_shown(pg)) == 45
    pg.keyboard.press("Escape")
    time.sleep(.3)
    # Ctrl+F and / from another tab: Home comes up, the field has the keys
    for key in ("Control+f", "/"):
        _tab(pg, "view")
        assert not _home_on(pg)
        pg.evaluate("document.getElementById('deck-notes').focus()")
        pg.keyboard.press(key)
        time.sleep(.5)
        assert _home_on(pg), key
        assert pg.evaluate("document.activeElement.id") == "jn-q", key
        pg.keyboard.press("Escape")
        time.sleep(.3)
    # the views: pressed one at a time, the board shows each
    assert _pressed(pg) == ["grid"]
    assert pg.evaluate("['gallery','dates'].every(v=>document."
                       "querySelector('#jn-views [data-view='+v+']').hidden)")
    # Table is always there: with no type shown it is one of those in use,
    # or the plain notes'
    assert not pg.evaluate("document.querySelector('#jn-views "
                           "[data-view=table]').hidden")
    ribbon_click(pg, "#jn-vw-list")
    time.sleep(.6)
    assert _pressed(pg) == ["list"]
    assert pg.evaluate("document.getElementById('deck-notes').classList"
                       ".contains('is-list')")
    ribbon_click(pg, "#jn-vw-board")
    time.sleep(.8)
    assert _pressed(pg) == ["board"]
    assert pg.evaluate("!!document.querySelector('#deck-notes .jn-kb-col')")
    ribbon_click(pg, "#jn-vw-graph")
    time.sleep(1)
    assert _pressed(pg) == ["graph"]
    assert pg.evaluate("!!document.querySelector('#deck-notes .jn-graph-cv')")
    pg.screenshot(path=str(shots / "graph.png"))
    ribbon_click(pg, "#jn-vw-grid")
    time.sleep(.7)
    assert _pressed(pg) == ["grid"]
    assert len(_shown(pg)) == 45
    # a type's notes: Table among the views; the Bin: no Board
    notes_filter(pg, "#jn-f-type", "Book")
    time.sleep(.5)
    assert not pg.evaluate("document.getElementById('jn-vw-table').hidden")
    ribbon_click(pg, "#jn-vw-table")
    time.sleep(.7)
    assert pg.evaluate("!!document.querySelector('#deck-notes .jn-tbl-scroll')")
    _ribbon(pg)
    pg.screenshot(path=str(shots / "table.png"))
    ribbon_click(pg, "#jn-vw-grid")
    time.sleep(.5)
    # (the Bin is among the places once something is in it)
    pg.evaluate("p=>{const n=SemApp.notesOf(p)[0];"
                "SemApp.notesDo(p,[{k:'set',ids:[n.id],f:{bin:Date.now()}}]);"
                "}", PAGE)
    time.sleep(.5)
    notes_show(pg, "bin")
    time.sleep(.5)
    assert pg.evaluate("document.getElementById('jn-vw-board').hidden")
    pg.evaluate("p=>{const n=SemApp.notesOf(p).find(n=>n.bin);"
                "SemApp.notesDo(p,[{k:'set',ids:[n.id],f:{bin:null}}]);}", PAGE)
    notes_show(pg, "notes")
    time.sleep(.5)
    assert not pg.evaluate("document.getElementById('jn-vw-board').hidden")
    assert not pg.evaluate("document.getElementById('jn-vw-table').hidden")
    # Order ▾, on View: the orders, the one on now ticked; another chosen is
    # the notes' order, and the tile wears it
    pg.evaluate("p=>SemApp.notesDo(p,[{k:'set',ids:['k5'],"
                "f:{title:'A first one'}}])", PAGE)
    time.sleep(.5)
    ribbon_click(pg, "#jn-sort")
    time.sleep(.5)
    rows = pg.evaluate("[...document.querySelectorAll('.jn-sortmenu .vw-opt')]"
                       ".map(x=>x.textContent.trim())")
    assert rows == ["Custom order", "Last edited", "Newest first",
                    "Title, A to Z", "Reminder, soonest first"], rows
    assert pg.evaluate("document.querySelector('.jn-sortmenu .vw-opt.on')"
                       ".textContent.trim()") == "Custom order"
    pg.screenshot(path=str(shots / "order.png"))
    click(pg, ".jn-sortmenu .vw-opt", text="Title, A to Z")
    time.sleep(.6)
    assert pg.evaluate("localStorage.getItem('junoview:notes-sort')") == "title"
    assert pg.evaluate("document.getElementById('jn-sort-say').textContent"
                       ) == "Title, A to Z"
    # by title, and a number in one by its size: Note 2 before Note 10
    titled = _shown(pg)
    assert titled[0] == "k5" and titled[1:4] == ["k0", "k1", "k2"], titled
    assert titled.index("k2") < titled.index("k10"), titled
    _ribbon(pg)
    ribbon_click(pg, "#jn-sort")
    time.sleep(.5)
    click(pg, ".jn-sortmenu .vw-opt", text="Custom order")
    time.sleep(.5)
    assert pg.evaluate("document.getElementById('jn-sort-say').textContent"
                       ) == "Custom order"
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()


def test_narrower_still_every_group_of_home_works(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path, w=900)
    shots = tmp_path / "shots"
    shots.mkdir()
    _files(pg, True)
    rb = _ribbon(pg)
    # one row, and nothing of it folded away
    assert rb["one"] and rb["folded"] == [], rb
    assert "rbn-jnsearch" in rb["shown"] and "rbn-jnfilt" in rb["shown"], rb
    assert _search_w(pg) >= 150
    take = _one(pg, "#deck-notes .jn-take")
    # a notes page's take-a-note row is its text alone: Checklist, Picture,
    # Drawing and Today are the ribbon's New and Today
    assert take["words"] == ["Take a note"], take
    pg.screenshot(path=str(shots / "folded-900.png"))
    # View's tiles change the view
    ribbon_click(pg, "#jn-vw-list")
    time.sleep(.6)
    assert pg.evaluate("document.getElementById('deck-notes').classList"
                       ".contains('is-list')")
    assert pg.evaluate("[...document.querySelectorAll('.rbn-foldmenu')]"
                       ".every(m=>m.hidden)")
    ribbon_click(pg, "#jn-vw-grid")
    time.sleep(.6)
    assert not pg.evaluate("document.getElementById('deck-notes').classList"
                           ".contains('is-list')")
    # the tile says the view on now
    assert pg.evaluate("document.getElementById('jn-vw-grid')"
                       ".getAttribute('aria-pressed')") == "true"
    # Today on the ribbon's Organise
    ribbon_click(pg, "#jn-today")
    time.sleep(.6)
    assert pg.evaluate("!!document.querySelector('#jn-modal .jn-ed-day')")
    pg.keyboard.press("Escape")
    time.sleep(.5)
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()
