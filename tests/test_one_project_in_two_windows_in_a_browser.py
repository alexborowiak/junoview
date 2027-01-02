"""One project open in two windows of one browser, in a real Chromium.

Two pages of one browser context share localStorage and IndexedDB, as two
windows of one browser do. Each window must not keep only the drafts it read
at boot or write whole decks and whole project records, or a tab opened in one
window opens in the other, a folder made in one is wiped by the other's next
change to the tree, a file edited in one opens as it was at boot in the
other, and the same file edited in both keeps only the window that wrote
last.

Checked here: each window keeps its own tabs and file (a reload keeps them);
a change to the tree in one window shows in the other at once and neither
window's change is lost; two windows editing different files keep every
change, and a file opened later is the latest; the same file is changed in one
window at a time: the other shows it read only under a bar with Edit here,
follows every change live, refuses an edit without losing anything, takes the
file over with Edit here, and takes it over by itself when the editing window
goes Home; and the tree's Open in a new window opens a window whose only tab
is that file.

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
    deck,
    files_panel,
    launch,
    open_from_file_control,
    serve,
)
from decks_browser_helpers import (
    pane_click as click,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

INTRO, METHODS = "Climate - Intro", "Climate - Methods"


def _library(path):
    proj = {"name": "Climate", "kind": "binder", "slides": [],
            "members": [{"deck": INTRO, "own": 1},
                        {"deck": METHODS, "own": 1}],
            "at": INTRO, "play": "one", "dirs": ["images"]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        deck(INTRO, 3), deck(METHODS, 4), proj]}), encoding="utf-8")
    return path


# what the store itself holds, read past every window's memory
STORED = """async (nm)=>{
  const PFX='sempres:web:'+location.pathname+':';
  const db=await new Promise((r,j)=>{const q=indexedDB.open('junoview',2);
    q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});
  const v=await new Promise((r,j)=>{const t=db.transaction('drafts',
    'readonly');const q=t.objectStore('drafts').get(PFX+nm);
    q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});
  db.close();
  return v?JSON.parse(v):null;}"""


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = _library(tmp_path_factory.mktemp("lib") / "library.junoview")
    yield url, lib
    stop()


def _boot(ctx, url, errors):
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'"
                         "&&typeof SemApp.winState==='function'",
                         timeout=60000)
    time.sleep(0.8)
    return pg


@pytest.fixture
def two(site):
    """window A with the project open on Intro; window B, a second page
    of the same browser, opened on Methods"""
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib = site
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(INIT)
    errors: list[str] = []
    a = _boot(ctx, url, errors)
    with a.expect_file_chooser() as fc:
        a.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(lib))
    a.wait_for_function("SemApp.projOn&&SemApp.projOn()==='Climate'",
                        timeout=30000)
    time.sleep(1.2)
    # the project opens on File control with nothing open
    open_from_file_control(a)
    b = _boot(ctx, url, errors)
    b.evaluate("n=>SemApp.deckFolderOpen('Climate',n)", METHODS)
    b.wait_for_function("SemApp.projOn()==='Climate'", timeout=10000)
    time.sleep(1.0)
    # File control's list beside the file, in each
    for pg in (a, b):
        pg.bring_to_front()
        files_panel(pg)
    yield ctx, a, b, url
    browser.close()
    pw.stop()
    assert not errors, errors


def _s(pg):
    return pg.evaluate("""()=>({name:(SemApp.deckState()||{}).name,
      tabs:SemApp.projOn()?SemApp.projTabs(SemApp.projOn()):null,
      dirs:SemApp.projDirs(),n:(SemApp.deckPres().slides||[]).length,
      win:SemApp.winState(),
      bar:!!document.getElementById('win-bar')
        &&!document.getElementById('win-bar').hidden,
      top:[...document.querySelectorAll('#top-tabstrip > *')].filter(e=>
        !/tg-(head|repo-close)/.test(e.className)  /* the project's chip */
        &&getComputedStyle(e).display!=='none'&&e.offsetWidth)
        .map(e=>e.textContent.trim()),
      tree:[...document.querySelectorAll('#pjt-list .pjt-row .nm')]
        .map(r=>r.textContent)})""")


def _reload(pg):
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("SemApp.projOn&&SemApp.projOn()==='Climate'"
                         "&&typeof SemApp.winState==='function'",
                         timeout=30000)
    time.sleep(1.2)


def _stored_n(pg, name):
    return len(pg.evaluate(STORED, name)["slides"])


def _wait(pg, js, arg=None, timeout=8000):
    pg.wait_for_function(js, arg=arg, timeout=timeout)


def _new_folder(pg, name):
    pg.bring_to_front()
    click(pg, "#pjt-folder")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.fill("#ask-in", name)
    pg.keyboard.press("Enter")
    time.sleep(0.6)


def _add_slide(pg):
    pg.bring_to_front()
    files_panel(pg, False)              # its button is on the thumbnails
    click(pg, "#film-add")
    time.sleep(0.8)


def test_each_window_keeps_its_own_tabs_and_file(two):
    _, a, b, _ = two
    sa, sb = _s(a), _s(b)
    assert sa["name"] == INTRO and sb["name"] == METHODS
    # B opened Methods: A's tabs are A's own still
    assert sa["tabs"] == ["d:" + INTRO] and sa["top"] == ["Intro"]
    assert "d:" + METHODS in sb["tabs"]
    # ...and stay so: A's strip drawn again, then A reloaded
    a.evaluate("n=>SemApp.projTabShow('d:'+n)", INTRO)
    _reload(a)
    sa = _s(a)
    assert sa["name"] == INTRO and sa["tabs"] == ["d:" + INTRO], sa
    assert _s(b)["name"] == METHODS
    # each window edits the file it shows: neither is read only
    assert sa["win"]["hold"] == INTRO and _s(b)["win"]["hold"] == METHODS
    assert not sa["bar"] and not _s(b)["bar"]


def test_a_change_to_the_tree_shows_in_the_other_window(two):
    _, a, b, _ = two
    _new_folder(a, "figsA")
    _wait(b, "SemApp.projDirs().indexOf('figsA')>=0")
    _wait(b, "[...document.querySelectorAll('#pjt-list .pjt-row .nm')]"
             ".some(r=>r.textContent==='figsA')")
    # B's change to the tree is made to the record as A left it
    _new_folder(b, "notesB")
    _wait(a, "SemApp.projDirs().indexOf('notesB')>=0")
    assert a.evaluate(STORED, "Climate")["dirs"] == ["figsA", "images",
                                                    "notesB"]
    assert _s(a)["dirs"] == _s(b)["dirs"] == ["figsA", "images", "notesB"]


def test_different_files_in_two_windows_keep_every_change(two):
    _, a, b, _ = two
    _add_slide(a)              # Intro: 4
    _add_slide(b)              # Methods: 5
    assert _stored_n(a, INTRO) == 4 and _stored_n(a, METHODS) == 5
    # the project record, written by both, still holds both files
    rec = a.evaluate(STORED, "Climate")
    assert [m["deck"] for m in rec["members"]] == [INTRO, METHODS]
    # B opens Intro later: the Intro A changed, not the one B read at boot
    b.evaluate("n=>SemApp.projTabShow('d:'+n)", INTRO)
    time.sleep(0.8)
    sb = _s(b)
    assert sb["name"] == INTRO and sb["n"] == 4, sb
    # ...read only there, as A edits it; Methods, left by B, is A's to edit
    assert sb["win"]["watch"] == INTRO and sb["bar"]
    a.evaluate("n=>SemApp.projTabShow('d:'+n)", METHODS)
    time.sleep(0.8)
    sa = _s(a)
    assert sa["n"] == 5 and sa["win"]["hold"] == METHODS, sa
    # A left Intro: B takes it over by itself
    _wait(b, "n=>SemApp.winState().hold===n", INTRO)
    assert not _s(b)["bar"]
    _add_slide(b)
    _add_slide(a)
    assert _stored_n(a, INTRO) == 5 and _stored_n(a, METHODS) == 6


def test_the_same_file_is_changed_in_one_window_at_a_time(two):
    _, a, b, _ = two
    # B opens Intro, which A is editing: read only in B, under the bar
    b.evaluate("n=>SemApp.projTabShow('d:'+n)", INTRO)
    time.sleep(0.8)
    sb = _s(b)
    assert sb["win"]["watch"] == INTRO and sb["win"]["hold"] == ""
    assert sb["bar"]
    say = b.inner_text("#win-bar")
    assert "“Intro” is open in another window" in say
    assert "Edit here" in say
    # the editing tabs and Add slide rest; an edit that comes anyway (a
    # key, a script) is refused, and nothing is lost: still A's 3 slides
    assert b.evaluate("getComputedStyle(document.querySelector("
                      "'.film-adds')).pointerEvents") == "none"
    b.evaluate("document.getElementById('film-add').click()")
    time.sleep(0.8)
    assert _s(b)["n"] == 3 and _stored_n(b, INTRO) == 3
    # the slide itself is covered
    assert b.evaluate("!!document.querySelector('#deck-stage .win-shield')")
    # words typed at it press nothing: B stays read only, A keeps the file
    b.bring_to_front()
    b.click("#deck-stage .win-shield")
    b.keyboard.type("Some words")
    b.keyboard.press("Enter")
    time.sleep(0.8)
    assert _s(b)["win"]["watch"] == INTRO and _s(a)["win"]["hold"] == INTRO
    # A's change shows in B as it is made
    _add_slide(a)
    _wait(b, "SemApp.deckPres().slides.length===4")
    # Edit here: B edits, A shows it read only, and keeps what it had
    b.bring_to_front()
    click(b, "#win-bar-take")
    _wait(b, "n=>SemApp.winState().hold===n", INTRO)
    _wait(a, "n=>SemApp.winState().watch===n", INTRO)
    _wait(a, "!document.getElementById('win-bar').hidden")
    assert not _s(b)["bar"]
    _add_slide(b)
    _wait(a, "SemApp.deckPres().slides.length===5")
    assert _stored_n(a, INTRO) == 5
    # A, read only now, refuses its edit; B's slides all stay
    a.evaluate("document.getElementById('film-add').click()")
    time.sleep(0.8)
    assert _s(a)["n"] == 5 and _stored_n(a, INTRO) == 5
    # B goes Home: A takes Intro back by itself
    b.evaluate("SemApp.goHome(true)")
    _wait(a, "n=>SemApp.winState().hold===n", INTRO)
    _wait(a, "document.getElementById('win-bar').hidden")
    _add_slide(a)
    assert _stored_n(a, INTRO) == 6
    # B opens it again, read only; A reloads: one window edits it after,
    # the other shows it read only, and nothing is lost
    b.evaluate("n=>SemApp.deckOpen(n)", INTRO)
    _wait(b, "n=>SemApp.winState().watch===n", INTRO)
    _reload(a)
    time.sleep(1.0)
    wa, wb = _s(a)["win"], _s(b)["win"]
    assert sorted([wa["hold"], wb["hold"]]) == ["", INTRO], (wa, wb)
    assert sorted([wa["watch"], wb["watch"]]) == ["", INTRO], (wa, wb)
    assert _s(a)["n"] == _s(b)["n"] == _stored_n(a, INTRO) == 6


def test_open_in_a_new_window_from_the_tree(two):
    ctx, a, b, _ = two
    b.close()
    a.bring_to_front()
    click(a, "#pjt-list .pjt-row", 0, "Methods", button="right")
    row = a.evaluate("""()=>[...document.querySelectorAll('#pjt-menu .vw-opt')]
      .map(x=>x.textContent.trim())""")
    assert "Open in a new window" in row
    assert a.evaluate("!!document.querySelector('#pjt-menu .pjt-win svg')")
    with ctx.expect_page() as pi:
        click(a, "#pjt-menu .vw-opt", 0, "Open in a new window")
    c = pi.value
    c.wait_for_function("window.SemApp && SemApp.projOn "
                        "&& SemApp.projOn()==='Climate'", timeout=60000)
    time.sleep(1.2)
    sc = _s(c)
    # the new window shows that file alone, and edits it
    assert sc["name"] == METHODS and sc["tabs"] == ["d:" + METHODS], sc
    assert sc["win"]["hold"] == METHODS
    assert "jvwin" not in c.url
    # the window it came from is as it was
    sa = _s(a)
    assert sa["name"] == INTRO and sa["tabs"] == ["d:" + INTRO]
    assert sa["win"]["hold"] == INTRO


def test_a_file_renamed_in_one_window_follows_in_the_other(two):
    _, a, b, _ = two
    a.bring_to_front()
    click(a, "#pjt-list .pjt-row", 0, "Methods", button="right")
    click(a, "#pjt-menu .vw-opt", 0, "Rename")
    a.wait_for_function("!document.getElementById('ask-dlg').hidden")
    a.fill("#ask-in", "Methods v2")
    a.keyboard.press("Enter")
    time.sleep(1.0)
    new = "Climate - Methods v2"
    # B, editing it, has it under its new name: its tab, its tree row
    _wait(b, "n=>(SemApp.deckState()||{}).name===n", new)
    sb = _s(b)
    assert sb["win"]["hold"] == new and "d:" + new in sb["tabs"], sb
    assert "Methods v2" in sb["tree"] and "Methods" not in sb["tree"]
    assert sb["top"][-1] == "Methods v2"
    # ...and its next change is kept under that name, the old one gone
    _add_slide(b)
    assert _stored_n(a, new) == 5
    assert a.evaluate(STORED, METHODS) is None


def test_a_file_deleted_in_one_window_is_said_in_the_other(two):
    """by the name its tab had there, and the window goes on to another of
    the project's files"""
    _, a, b, _ = two
    a.evaluate("n=>{SemApp.deckDelete(n);}", METHODS)
    a.wait_for_selector("#ask-dlg:not([hidden])")
    a.click("#ask-ok")
    _wait(b, "()=>(document.getElementById('deck-toast')||{}).textContent"
             "==='“Methods” was deleted in another window'")
    sb = _s(b)
    assert sb["name"] == INTRO and sb["tabs"] == ["d:" + INTRO], sb
