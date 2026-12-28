"""A reload keeps the project's file and slide, in a real Chromium.

A project kept as a folder remembers the file that was on screen when the
folder was written. On a reload the page reads that file back before the
browser's store has answered; it must not open it in place of the file the
reader was on, or take the name of the deck shown last, or every reload
goes back to that file. An address naming a file of a project keeps its
slide.

What this browser shows of a project (the file each showed last and its
open tabs) is kept beside the drafts under the same prefix. The boot's
sweep for drafts an older build left in localStorage must leave those keys
alone, or a new tab starts with the project's first file and one tab.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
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
    deck,
    launch,
    open_from_file_control,
    peek_files,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

INTRO, METHODS, RESULTS = (
    "Climate - Intro", "Climate - Methods", "Climate - Results")

STATE = """()=>({name:(SemApp.deckState()||{}).name,
  slide:(SemApp.deckState()||{}).slide,
  tabs:SemApp.projOn()?SemApp.projTabs(SemApp.projOn()):null,
  hash:location.hash})"""

# the names the drafts store holds, read past the page's memory
STORED = """async()=>{
  const PFX='sempres:web:'+location.pathname+':';
  const db=await new Promise((r,j)=>{const q=indexedDB.open('junoview',2);
    q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});
  const ks=await new Promise((r,j)=>{const t=db.transaction('drafts',
    'readonly');const q=t.objectStore('drafts').getAllKeys();
    q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});
  db.close();
  return ks.map(k=>String(k).slice(PFX.length));}"""

KEPT = """()=>{const PFX='sempres:web:'+location.pathname+':';
  return [localStorage.getItem(PFX+'binder-at'),
          localStorage.getItem(PFX+'proj-tabs')];}"""


def _library(path):
    proj = {"name": "Climate", "kind": "binder", "slides": [],
            "members": [{"deck": n, "own": 1}
                        for n in (INTRO, METHODS, RESULTS)],
            "at": INTRO, "play": "one", "dirs": ["images"]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        deck(INTRO, 3), deck(METHODS, 4), deck(RESULTS, 2), proj]}),
        encoding="utf-8")
    return path


def _ready(pg):
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'"
                         "&&SemApp.projOn&&SemApp.projOn()==='Climate'",
                         timeout=30000)
    time.sleep(1.5)


@pytest.fixture
def page(tmp_path):
    sync = pytest.importorskip("playwright.sync_api")
    out = tmp_path / "site"
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(INIT)
    errors: list[str] = []
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(0.8)
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(_library(tmp_path / "library.junoview")))
    pg.wait_for_function("SemApp.projOn&&SemApp.projOn()==='Climate'",
                         timeout=30000)
    time.sleep(1.2)
    open_from_file_control(pg)
    yield ctx, pg, url, errors
    browser.close()
    pw.stop()
    stop()
    assert not errors, errors


def _save_as_folder(pg):
    """the project written into a folder (the origin's private one), with
    the first file on screen: that file is the one the folder remembers"""
    pg.evaluate("window.showDirectoryPicker="
                "()=>navigator.storage.getDirectory()")
    pg.evaluate("document.getElementById('pjt-settings').click()")
    pg.wait_for_function("!!document.getElementById('deck-folder')")
    click(pg, "#fc-save-folder")
    pg.fill("#ask-in", "climate")
    click(pg, "#ask-ok")
    pg.wait_for_function("""async()=>{try{
      let d=await navigator.storage.getDirectory();
      d=await d.getDirectoryHandle('climate.junoview');
      await d.getFileHandle('group.junoview.html');return true;}
      catch(e){return false;}}""", timeout=15000)
    time.sleep(1.5)
    pg.keyboard.press("Escape")
    time.sleep(0.6)


def _open_from_tree(pg, word):
    """The file's row in File control: on its own page while nothing is
    open, and in the list beside the file on screen after that."""
    peek_files(pg)
    xy = pg.evaluate("""(w)=>{const e=[...document.querySelectorAll(
      '#deck-folder .fdp-row .ct-nm,#pjt-list .pjt-row.pjt-deck')].find(
      r=>r.getClientRects().length&&r.textContent.trim()===w);
      if(!e) return null;const b=e.getBoundingClientRect();
      return [b.x+b.width/2,b.y+b.height/2];}""", word)
    assert xy, word
    pg.mouse.dblclick(*xy)
    time.sleep(1.2)


def test_a_reload_keeps_the_file_and_slide_of_a_project_kept_as_a_folder(
        page):
    ctx, pg, url, _ = page
    assert pg.evaluate(STATE)["name"] == INTRO
    _save_as_folder(pg)
    _open_from_tree(pg, "Methods")
    pg.evaluate("SemApp.deckGo(2)")
    time.sleep(0.8)
    was = pg.evaluate(STATE)
    assert was["name"] == METHODS and was["slide"] == 2, was
    assert was["hash"].endswith("/s3"), was
    pg.reload()
    _ready(pg)
    now = pg.evaluate(STATE)
    assert now["name"] == METHODS and now["slide"] == 2, now
    assert now["tabs"] == ["d:" + INTRO, "d:" + METHODS], now
    # what the browser shows of the project stays where it is kept, and
    # nothing of it was taken for a presentation
    at, tabs = pg.evaluate(KEPT)
    assert json.loads(at) == {"Climate": METHODS}
    assert json.loads(tabs) == {"Climate": ["d:" + INTRO, "d:" + METHODS]}
    stored = pg.evaluate(STORED)
    assert "binder-at" not in stored and "proj-tabs" not in stored, stored
    assert METHODS in stored
    # a new tab on the same address: the same file and slide, by itself,
    # and the project's tabs around it once its button is pressed
    p2 = ctx.new_page()
    p2.goto(url + "#/pres/" + METHODS.replace(" ", "%20") + "/s3")
    p2.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    p2.evaluate("SemApp.deckLoad()")
    p2.wait_for_function("SemApp.deckState&&(SemApp.deckState()||{}).name==="
                         "'" + METHODS + "'", timeout=30000)
    time.sleep(1.0)
    assert p2.evaluate("SemApp.projOn()") == ""
    assert p2.evaluate(STATE)["slide"] == 2
    p2.evaluate("document.getElementById('qat-proj').click()")
    _ready(p2)
    s2 = p2.evaluate(STATE)
    assert s2["name"] == METHODS and s2["slide"] == 2, s2
    assert s2["tabs"] == ["d:" + INTRO, "d:" + METHODS], s2
    p2.close()
