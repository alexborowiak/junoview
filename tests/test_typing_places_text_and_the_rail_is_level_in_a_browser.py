"""Three things of the editor, in a real Chromium.

A word typed with a text tool in hand starts the box and is its first
word. A pause in the typing does not cost the box its undo step. In the
side toolbar every button is as wide as its words, and none runs past the
column.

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
    import_library,
    launch,
    library_file,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

NAME = "Plain target"


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    sync = pytest.importorskip("playwright.sync_api")
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[deck(NAME, 2)])
    url, stop = serve(out)
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1300, "height": 860})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(0.8)
    import_library(pg, lib)
    pg.evaluate("n=>SemApp.deckChoose(n)", NAME)
    time.sleep(1.2)
    yield pg
    browser.close()
    pw.stop()
    stop()
    assert not errors, errors


def _texts(pg):
    d = json.loads(pg.evaluate("JSON.stringify(SemApp.deckPres())"))
    return [a.get("text") for a in d["slides"][0]["annots"]]


def test_typing_with_a_text_tool_starts_the_box(page):
    before = _texts(page)
    click(page, "#rbn-tab-text")
    time.sleep(0.4)
    click(page, "#tx-strip .fx-tile", text="Heading 1")
    time.sleep(0.3)
    page.keyboard.type("Sea ice", delay=20)
    page.keyboard.press("Escape")
    time.sleep(0.4)
    after = _texts(page)
    assert len(after) == len(before) + 1, after
    assert after[-1] == "Sea ice", after


def test_a_pause_in_the_typing_keeps_the_undo_step(page):
    """The words are stored at a pause; leaving the box is still the step,
    and Redo brings the last words back."""
    words = _texts(page)[-1]
    box = page.evaluate("""()=>{const all=document.querySelectorAll(
      '.annot-layer .an-item'),r=all[all.length-1].getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2]}""")
    page.mouse.dblclick(*box)
    page.keyboard.press("End")
    page.keyboard.type(" extent")
    time.sleep(1.3)
    page.keyboard.press("Escape")
    page.keyboard.press("Escape")
    time.sleep(0.4)
    assert _texts(page)[-1] == words + " extent"
    page.keyboard.press("Control+z")
    time.sleep(0.4)
    assert _texts(page)[-1] == words
    page.keyboard.press("Control+y")
    time.sleep(0.4)
    assert _texts(page)[-1] == words + " extent"


# Each control in each group of the side toolbar: how far it runs past the
# column, and how much wider a button is than the words and marks in it. A
# strip scrolls inside its own frame.
_ODD = """()=>{const out=[];
for(const g of document.querySelectorAll('#edit-tools .rbn-grp')){
  const G=g.getBoundingClientRect(); if(!G.height) continue;
  for(const e of g.querySelectorAll('button,select,.rbn-cell,.strip-frame')){
    if(e.closest('.dc-menu,[role=menu],.fx-strip')) continue;
    const r=e.getBoundingClientRect();
    if(r.width<4||r.height<4||getComputedStyle(e).visibility==='hidden')
      continue;
    const n=(e.innerText||e.id||'').trim();
    const past=Math.round(Math.max(r.right-G.right,G.left-r.left));
    if(past>1) out.push([n,'past the column by',past]);
    if(e.tagName!=='BUTTON') continue;
    const k=document.createRange(); k.selectNodeContents(e);
    const w=k.getBoundingClientRect().width;
    if(w&&r.width-w>44) out.push([n,'wider than its words by',
      Math.round(r.width-w)]);}}
return out;}"""


def test_f5_in_the_notes_box_starts_the_show(page):
    page.evaluate("document.getElementById('hm-notes').click()")
    time.sleep(0.6)
    page.keyboard.type("Say this first", delay=0)
    page.keyboard.press("F5")
    page.wait_for_function("!document.querySelector('.deck.editing')",
                           timeout=8000)
    assert page.evaluate("SemApp.deckPres().slides[0].notes") \
        == "Say this first"
    page.keyboard.press("Escape")
    page.wait_for_function("!!document.querySelector('.deck.editing')",
                           timeout=8000)
    page.evaluate("document.getElementById('notespane-close').click()")
    time.sleep(0.4)


def test_the_side_toolbars_buttons_are_as_wide_as_their_words(page):
    click(page, "#rbn-tab-view")
    time.sleep(0.4)
    page.evaluate("document.getElementById('vw-side').click()")
    time.sleep(0.6)
    odd = {}
    for tab in ("home", "images", "text", "design", "animation", "view",
                "present"):
        click(page, "#rbn-tab-" + tab)
        time.sleep(0.4)
        bad = page.evaluate(_ODD)
        if bad:
            odd[tab] = bad
    assert not odd, odd
