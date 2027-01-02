"""Binders, used as a person would, in a real Chromium and in the desktop
app.

A binder of three presentations opened from a library file:

* only the binder's tab is lit, and the presentations it shows have no tab
  of their own; moving between them writes nothing into the binder;
* the picker (by folder, with Find, ticked with real clicks and the keys, its
  slides beside it, linked or as copies) ticks what it is clicked on;
* copies kept in the binder live under it, not loose in the library;
* the binder's preview lists its presentations;
* renaming the binder renames its copies, and deleting it asks about them;
* an empty binder opens straight into the picker and leaves nothing behind
  when cancelled (none can be made now, but an older one may exist);
* presenting it, and the Talk panel's list;
* the other presentations' pictures appear in the strip as the strip's own
  rows;
* the Light theme;
* in the desktop app a copy kept in it reaches the project file.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import threading
import time
from http.server import ThreadingHTTPServer

import pytest

from decks_browser_helpers import (
    INIT,
    INIT_LIGHT,
    ROOT,
    center,
    click,
    deck,
    focused,
    import_library,
    kept_versions,
    launch,
    library_file,
    open_from_file_control,
    open_link_picker,
    peek_files,
    project_files,
    serve,
    stage_click,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

BINDER = {"name": "Term 1", "kind": "binder", "slides": [],
          "members": [{"deck": "Week 1 lecture"}, {"deck": "Week 2 lecture"},
                      {"deck": "Week 3 lecture"}],
          "at": "Week 1 lecture", "play": "one"}
# no control makes a binder now; one emptied of its presentations can still
# be there
EMPTY = {"name": "Empty one", "kind": "binder", "slides": [], "members": [],
         "at": "", "play": "one"}

# every IndexedDB write, by key: moving between a binder's presentations
# must not write the binder
PUTS = ("(() => {const put=IDBObjectStore.prototype.put;window.__puts=[];"
        "IDBObjectStore.prototype.put=function(v,k){try{window.__puts.push("
        "String(k));}catch(e){}return put.apply(this,arguments);};})();")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       # the empty one first: an import opens its last
                       # binder, and an empty one opens its picker
                       extra=[EMPTY, BINDER])
    yield url, lib
    stop()


def _start():
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    return pw, browser


def _context(browser, url, light=False):
    ctx = browser.new_context(viewport={"width": 1366, "height": 768},
                              accept_downloads=True)
    ctx.add_init_script((INIT_LIGHT if light else INIT) + PUTS)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(0.8)
    return ctx, pg, errors


def _open(site, light=False):
    url, lib = site
    pw, browser = _start()
    ctx, pg, errors = _context(browser, url, light)
    import_library(pg, lib)
    return pw, browser, pg, errors


@pytest.fixture
def page(site):
    pw, browser, pg, errors = _open(site)
    yield pg
    assert not errors, errors
    browser.close()
    pw.stop()


def _choose(page, name):
    page.evaluate("(n) => SemApp.deckChoose(n)", name)
    time.sleep(1.3)
    # a project opens with nothing open, on File control: the file it used
    # to open on is opened from its row there
    if page.evaluate("SemApp.projPage&&SemApp.projPage()==='empty'"):
        open_from_file_control(page)
    # a binder is a folder, and opens on its front page (in the slide's
    # place, the ribbon greyed, as Contents is): back to the slide
    elif page.evaluate("!!document.getElementById('deck-folder')"):
        click(page, "#deck-folder .fdp-head button", 0, "Back to the slide")


def _sheet(page):
    return page.evaluate("""() => [...document.querySelectorAll(
      '#sht-tabs .sht-tab')].map(t=>t.textContent.trim()
        +(t.classList.contains('on')?' *':''))""")


def _tabs(page):
    return page.evaluate("""() => [...document.querySelectorAll(
      '#top-tabstrip .top-pres-tab')].map(t=>t.dataset.pres
        +(t.classList.contains('current')?' *':''))""")


def _names(page):
    return page.evaluate("SemApp.deckNames().map(d=>d.name)")


def _dbl(page, name):
    peek_files(page)        # the Files pane is tucked away until hovered
    c = center(page, "#pjt-list .pjt-row", 0, name)
    assert c, name
    page.mouse.move(c[0], c[1], steps=3)
    time.sleep(0.1)
    page.mouse.dblclick(c[0], c[1])
    time.sleep(0.7)


def _picker(page):
    # the folder's own Add (Combine's Link one in, in a folder): both ways in
    # at the foot
    open_link_picker(page)
    page.wait_for_function("document.getElementById('bnd-pick')",
                           timeout=5000)
    time.sleep(0.3)


def test_a_projects_tabs_are_its_open_files(page):
    """In a project the tabs along the top are its open files, beside the
    tabs of whatever else is open, its files are listed beside the editor,
    and the bar under the slide is its open files too, never every file at
    once."""
    _choose(page, "Scratch")
    _choose(page, "Term 1")
    # Scratch, open before, keeps its own tab beside the project's
    assert "Scratch" in [t.rstrip(" *") for t in _tabs(page)]

    def mine():
        return [t for t in _tabs(page) if not t.startswith("Scratch")]
    assert mine() == ["Week 1 lecture *"]
    assert project_files(page) == ["Week 1 lecture", "Week 2 lecture",
                           "Week 3 lecture"]
    assert _sheet(page) == ["Week 1 lecture *"]
    page.evaluate("window.__puts=[]")
    _dbl(page, "Week 3 lecture")
    _dbl(page, "Week 2 lecture")
    assert mine() == ["Week 1 lecture", "Week 3 lecture",
                      "Week 2 lecture *"]
    assert _sheet(page) == ["Week 1 lecture", "Week 3 lecture",
                            "Week 2 lecture *"]
    click(page, "#top-tabstrip .top-pres-tab", 0, "Week 1 lecture")
    assert mine()[0] == "Week 1 lecture *"
    assert _sheet(page)[0] == "Week 1 lecture *"
    # ...and from the bar
    click(page, "#sht-tabs .sht-tab:not([hidden])", 0, "Week 3 lecture")
    assert mine()[1] == "Week 3 lecture *"
    # moving between them wrote nothing into the project's record
    assert not [k for k in page.evaluate("window.__puts")
                if k.endswith(":Term 1")]
    # Home: every tab again, the project as one
    page.evaluate("SemApp.goHome(true)")
    time.sleep(0.8)
    assert sorted(t.rstrip(" *") for t in _tabs(page)) == ["Scratch",
                                                          "Term 1"]


def test_the_picker_with_a_real_mouse_and_the_keys(page):
    _choose(page, "Term 1")
    n_slides = page.evaluate("document.querySelectorAll('#film-list "
                             ".film-row').length")
    _picker(page)
    st = page.evaluate("""() => ({rows:document.querySelectorAll(
        '#bp-list .bp-row').length,dirs:[...document.querySelectorAll(
        '#bp-list .bp-dir')].map(d=>d.textContent.trim()),
      focus:document.activeElement.id,
      copy:document.getElementById('bp-copy').disabled})""")
    # the library less the binder's three: by folder, Find to hand, nothing
    # to add until something is ticked. A folder may hold folders, so the
    # library's other folder ("Empty one") is offered too
    assert st == {"rows": 29, "dirs": ["Conferences", "Lab meetings",
                                       "Teaching"],
                  "focus": "bp-find", "copy": True}
    page.keyboard.type("lab")
    time.sleep(0.3)
    shown = page.evaluate("""() => [...document.querySelectorAll(
      '#bp-list .bp-row')].filter(r=>!r.hidden).length""")
    assert shown == 8
    click(page, "#bp-list .bp-row", 0, "Lab meeting 2")
    click(page, "#bp-list .bp-row", 0, "Lab meeting 5")
    time.sleep(0.3)
    # two ways in, each saying what it does and to how many
    assert page.evaluate("""() => [document.getElementById('bp-count')
      .textContent,document.getElementById('bp-copy').textContent.trim(),
      document.getElementById('bp-move').textContent.trim(),
      (document.querySelector('#bp-pv .pv-name')||{}).textContent]""") == [
        "2 ticked", "Copy 2 into project", "Move 2 into project",
        "Lab meeting 5"]
    page.evaluate("[...document.querySelectorAll('#bp-list .bp-row')].find("
                  "r=>r.dataset.name==='Lab meeting 5').focus()")
    # the keys: down a row, Space ticks it and again unticks it
    page.keyboard.press("ArrowDown")
    assert focused(page).startswith("Lab meeting 6")
    page.keyboard.press("Space")
    assert page.evaluate("document.getElementById('bp-count')"
                         ".textContent") == "3 ticked"
    page.keyboard.press("Space")
    # Delete in it: nothing -- the editor's own took the slide on screen
    page.keyboard.press("Delete")
    time.sleep(0.3)
    assert page.evaluate("!!document.getElementById('bnd-pick')")
    assert page.evaluate("document.querySelectorAll('#film-list "
                         ".film-row').length") == n_slides
    page.keyboard.press("Enter")
    time.sleep(1.0)
    assert not page.evaluate("!!document.getElementById('bnd-pick')")
    # in the project's list of files
    assert sorted(project_files(page)) == [
        "Lab meeting 2", "Lab meeting 5", "Week 1 lecture",
        "Week 2 lecture", "Week 3 lecture"]
    # brought in is a copy (the default): the presentation itself is as it
    # was and can be brought in again, the project's own copy is not
    offered = """() => [...document.querySelectorAll(
      '#bp-list .bp-row')].map(r=>r.dataset.name)"""
    _picker(page)
    got = page.evaluate(offered)
    assert "Lab meeting 2" in got and "Term 1 - Lab meeting 2" not in got, got
    # one moved in is in it, and is not offered again (its original is
    # gone); Escape closes it
    click(page, "#bp-list .bp-row", 0, "Lab meeting 3")
    click(page, "#bp-move")
    time.sleep(1.0)
    assert "Lab meeting 3" in project_files(page)
    _picker(page)
    assert "Lab meeting 3" not in page.evaluate(offered)
    page.keyboard.press("Escape")
    time.sleep(0.3)
    assert not page.evaluate("!!document.getElementById('bnd-pick')")
    assert page.evaluate("document.getElementById('deck').classList"
                         ".contains('editing')")


def test_a_presentation_moved_in_keeps_its_versions(page):
    _choose(page, "Lab meeting 4")
    page.evaluate("document.getElementById('hm-check').click()")
    page.wait_for_function("!document.getElementById('ask-dlg').hidden",
                           timeout=5000)
    page.keyboard.type("Sent to the group")
    page.keyboard.press("Enter")
    time.sleep(0.6)
    _choose(page, "Term 1")
    had = kept_versions(page, "Lab meeting 4")
    assert had, "there is no version to move"
    _picker(page)
    click(page, "#bp-list .bp-row", 0, "Lab meeting 4")
    click(page, "#bp-move")
    time.sleep(1.0)
    assert "Lab meeting 4" in project_files(page)
    # (closing its tab keeps one more)
    assert kept_versions(page, "Term 1 - Lab meeting 4")[:len(had)] == had
    assert kept_versions(page, "Lab meeting 4") == []


# The folder's other files are its tabs, not thumbnails. The strip shows
# the file on screen alone.


def test_copies_kept_in_it_live_under_it(page):
    _choose(page, "Term 1")
    # Settings remains in Combine; Zoom has its old lower-bar slot.
    click(page, "#rbn-tab-home")
    # (Home's Sections group folds to its button at 1366 px)
    page.evaluate("document.getElementById('pz-settings').click()")
    click(page, "#pz-bown")
    # copying in is warned about first (all of it is copied, never linked
    # again)
    page.wait_for_function("!document.getElementById('ask-dlg').hidden",
                           timeout=5000)
    click(page, "#ask-ok")
    click(page, "#pz-done")
    time.sleep(1.2)
    assert sorted(n for n in _names(page) if n.startswith("Term 1 - ")) == [
        "Term 1 - Week 1 lecture", "Term 1 - Week 2 lecture",
        "Term 1 - Week 3 lecture"]
    # File control says so of every one, not only the one on screen
    page.evaluate("document.getElementById('sht-contents').click()")
    page.wait_for_function("!!document.getElementById('deck-folder')",
                           timeout=8000)
    time.sleep(0.4)
    assert page.evaluate("""() => [...document.querySelectorAll(
      '#deck-folder .fdp-copied')].map(x=>x.textContent)""") == [
        "In this project"] * 3
    page.keyboard.press("Escape")
    time.sleep(0.3)
    # in the project's list, none marked as kept outside it
    assert project_files(page) == ["Week 1 lecture", "Week 2 lecture",
                           "Week 3 lecture"]
    assert not page.evaluate("!!document.querySelector('#pjt-list .pjt-out')")
    # not loose in the library; the binder's row counts its presentations
    page.evaluate("SemApp.deckHub()")
    time.sleep(0.8)
    rows = page.evaluate("""() => [...document.querySelectorAll(
      '#presentation-hub-all .presentation-hub-row')].map(r=>
        r.querySelector('.presentation-hub-row-name').textContent+' | '
        +r.textContent)""")
    assert not [r for r in rows if r.startswith("Term 1 - ")]
    assert [r for r in rows if r.startswith("Term 1 |")][0].count(
        "3 files") == 1
    page.keyboard.press("Escape")
    time.sleep(0.4)
    # the Files pane: under the binder; pointed at, the binder's preview
    # lists its files. Outside a project
    # that list of every presentation is the pane's, over a presentation of
    # no project
    _choose(page, "Scratch")
    click(page, "#rbn-tab-view")
    # at 1366 the View tab's ladder folds Presentations into its group's
    # menu, where a pointer cannot reach it: the button itself, pressed
    page.evaluate("document.getElementById('vw-files').click()")
    time.sleep(0.6)
    keys = page.evaluate("""() => [...document.querySelectorAll(
      '#pj-pres-list .rp-row')].map(r=>r.dataset.key)""")
    i = keys.index("p:Term 1")
    assert keys[i + 1:i + 4] == [f"m:Term 1\u0001Term 1 - Week {k} lecture"
                                 for k in (1, 2, 3)]
    peek_files(page)        # tucked away until hovered
    c = center(page, '#pj-pres-list .rp-row[data-key="p:Term 1"]')
    page.mouse.move(c[0], c[1], steps=4)
    time.sleep(1.0)
    pv = page.evaluate("""() => {const p=document.getElementById('pj-pv');
      return [p.querySelector('.pv-sub').textContent.split(',')[0],
        [...p.querySelectorAll('.pv-file .pv-file-n')].map(b=>
          b.textContent)];}""")
    assert pv == ["3 files",
                  ["Week 1 lecture", "Week 2 lecture", "Week 3 lecture"]]


def test_renamed_it_renames_its_copies_and_deleted_it_asks(page):
    _choose(page, "Term 1")
    click(page, "#rbn-tab-home")
    # (Home's Sections group folds to its button at 1366 px)
    page.evaluate("document.getElementById('pz-settings').click()")
    click(page, "#pz-bown")
    # copying in is warned about first (all of it is copied, never linked
    # again)
    page.wait_for_function("!document.getElementById('ask-dlg').hidden",
                           timeout=5000)
    click(page, "#ask-ok")
    click(page, "#pz-done")
    time.sleep(1.2)
    # every presentation is the pane's list outside a project
    _choose(page, "Scratch")
    click(page, "#rbn-tab-view")
    # at 1366 the View tab's ladder folds Presentations into its group's
    # menu, where a pointer cannot reach it: the button itself, pressed
    page.evaluate("document.getElementById('vw-files').click()")
    time.sleep(0.6)
    peek_files(page)        # tucked away until hovered
    click(page, '#pj-pres-list .rp-row[data-key="p:Term 1"]', button="right")
    click(page, ".pj-menu .vw-opt", 0, "Rename")
    page.keyboard.press("Control+a")
    page.keyboard.type("Spring term")
    page.keyboard.press("Enter")
    time.sleep(1.2)
    names = _names(page)
    assert not [n for n in names if n.startswith("Term 1")]
    assert sorted(n for n in names if n.startswith("Spring term")) == [
        "Spring term", "Spring term - Week 1 lecture",
        "Spring term - Week 2 lecture", "Spring term - Week 3 lecture"]
    assert "Spring term" in [t.rstrip(" *") for t in _tabs(page)]
    # deleted: asked, three ways
    peek_files(page)        # the question took the pane away
    click(page, '#pj-pres-list .rp-row[data-key="p:Spring term"]',
          button="right")
    click(page, ".pj-menu .vw-opt", 0, "Delete")
    time.sleep(0.4)
    btns = page.evaluate("""() => [...document.querySelectorAll(
      '#ask-dlg button')].filter(b=>b.getClientRects().length&&
        b.textContent.trim()).map(b=>b.textContent.trim())""")
    assert sorted(btns) == sorted(["Delete only the project", "Keep project",
                                   "Delete with its 3 files"])
    click(page, "#ask-dlg button", 0, "Delete with its 3 files")
    time.sleep(1.2)
    names = _names(page)
    assert not [n for n in names if n.startswith("Spring term")]
    # what it only linked to is never touched
    assert {"Week 1 lecture", "Week 2 lecture", "Week 3 lecture"} \
        <= set(names)


def test_an_empty_project_opens_as_itself(page):
    # from Home, nothing on screen
    page.evaluate("SemApp.deckClose()")
    time.sleep(0.8)
    page.evaluate("(n) => SemApp.deckChoose(n)", "Empty one")
    time.sleep(1.2)
    # straight into it, on File control: no picker to fill in first
    assert not page.evaluate("!!document.getElementById('bnd-pick')")
    assert page.evaluate("!!document.getElementById('deck-folder')")
    assert page.evaluate("SemApp.projOn()") == "Empty one"
    # its Open copies a presentation in, and opens it as the project's tab
    _picker(page)
    click(page, "#bp-list .bp-row", 0, "Scratch")
    click(page, "#bp-copy")
    time.sleep(1.2)
    assert project_files(page) == ["Scratch"]
    assert [t for t in _tabs(page) if t.endswith("Scratch *")]
    assert page.evaluate("SemApp.projOn()") == "Empty one"


def test_presenting_it_the_talk_panel_goes_between_them(page):
    _choose(page, "Term 1")
    stage_click(page)
    page.keyboard.press("F5")
    time.sleep(1.5)
    page.keyboard.press("PageDown")              # Week 1, its slide 2
    time.sleep(0.6)
    click(page, "#talkbtn")
    assert page.evaluate("""() => [document.getElementById('tk-lab-parts')
      .textContent,[...document.querySelectorAll('#talk-part option')].map(
        o=>o.textContent+(o.selected?'*':''))]""") == [
        "File", ["Week 1 lecture*", "Week 2 lecture", "Week 3 lecture"]]

    def go_to(name):
        val = page.evaluate("""(n) => [...document.querySelectorAll(
          '#talk-part option')].find(o=>o.textContent===n).value""", name)
        page.select_option("#talk-part", val)
        time.sleep(0.9)
        return page.evaluate("SemApp.deckState()")

    assert go_to("Week 3 lecture") == {"name": "Week 3 lecture", "slide": 0}
    # back: where this show left it
    assert go_to("Week 1 lecture") == {"name": "Week 1 lecture", "slide": 1}
    assert not page.evaluate("document.getElementById('deck').classList"
                             ".contains('editing')")
    page.keyboard.press("Escape")
    time.sleep(1.0)


def test_light(site):
    pw, browser, page, errors = _open(site, light=True)
    try:
        _choose(page, "Term 1")
        _picker(page)
        click(page, "#bp-list .bp-row", 0, "Scratch")
        col = page.evaluate("""() => getComputedStyle(document.querySelector(
          '#bp-list .bp-row[aria-selected="true"] .bp-nm')).color""")
        r, g, b = [int(x) for x in col[col.index("(") + 1:
                                       col.index(")")].split(",")[:3]]
        assert r + g + b < 3 * 120, col     # dark words on the light page
        assert page.evaluate("document.body.classList.contains('light')")
        assert not errors, errors
    finally:
        browser.close()
        pw.stop()


# ---- the desktop app ----------------------------------------------------

def test_the_desktop_app_keeps_a_copy_kept_in_a_binder(tmp_path):
    from junoview.notebook.presentations import as_presentations
    from junoview.server.routes import _make_handler
    from junoview.server.state import _PROJECT_FILE, _AppState
    decks = [deck(f"Week {i} lecture", 3 + i) for i in range(1, 5)]
    decks.append({"name": "Term 1", "kind": "binder", "slides": [],
                  "members": [{"deck": "Week 1 lecture"},
                              {"deck": "Week 2 lecture"}],
                  "at": "Week 1 lecture", "play": "one"})
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations(decks), "open": [],
         "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"

    def on_disk():
        return json.loads((tmp_path / _PROJECT_FILE).read_text(
            encoding="utf-8"))["presentations"]

    pw, browser = _start()
    try:
        ctx, page, errors = _context(browser, url)
        _choose(page, "Term 1")
        _picker(page)
        click(page, "#bp-list .bp-row", 0, "Week 4 lecture")
        # File control's Open: copied into the project
        click(page, "#bp-copy")
        time.sleep(0.8)
        # in the project's list, and on screen as its tab
        assert "Week 4 lecture" in project_files(page)
        # the copy, and the binder naming it, in junoview_project.json
        end = time.time() + 40
        while time.time() < end:
            names = [p["name"] for p in on_disk()]
            if "Term 1 - Week 4 lecture" in names:
                break
            time.sleep(1)
        disk = {p["name"]: p for p in on_disk()}
        assert "Term 1 - Week 4 lecture" in disk
        # and what the copy was copied from, for Linked
        assert disk["Term 1"]["members"][-1] == {
            "deck": "Term 1 - Week 4 lecture", "own": 1,
            "src": "Week 4 lecture"}
        assert disk["Term 1"]["at"] == "Week 1 lecture"   # never rewritten
        assert not errors, errors
        ctx.close()
        # another window, nothing of this one's: the binder as the file has it
        ctx, page, errors = _context(browser, url)
        _choose(page, "Term 1")
        assert project_files(page) == ["Week 1 lecture", "Week 2 lecture",
                               "Week 4 lecture"]
        assert not errors, errors
    finally:
        browser.close()
        pw.stop()
        srv.shutdown()
        srv.server_close()
