# ruff: noqa: F811
"""Export and Import sit inside both the style-set and layouts dialogs.

The style-set dialog's footer and the layouts dialog's library column each
have two buttons. At a ~1300 CSS px window (and a narrower one) every
button is wholly inside its dialog, on one row, and the footer's Close is
still there. Export downloads the file.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

PIC = {"k": "image", "x": 70, "y": 60, "w": 20, "h": 35.56, "src": SQUARE}
DECK = [{"layout": "blank", "sid": "s0", "annots": [
    PIC, {"k": "text", "x": 8, "y": 8, "w": 50, "text": "Title",
          "style": "title"},
    # unstyled, so the footer's tick for boxes with no style shows too
    {"k": "text", "x": 8, "y": 30, "w": 50, "text": "Words"}]}]

INSIDE = """(([dlg,ids])=>{
  const d=document.querySelector(dlg).getBoundingClientRect();
  return ids.map(id=>{
    const b=document.getElementById(id).getBoundingClientRect();
    return {id:id,w:b.width,h:b.height,top:Math.round(b.top),
      inside:b.left>=d.left-0.5&&b.right<=d.right+0.5
        &&b.top>=d.top-0.5&&b.bottom<=d.bottom+0.5};
  });
})"""


# one saved style, in the app build's store for this project (10-decks.js
# SCOPE)
SAVE_ONE = """localStorage.setItem('jv-deck-sets:proj:'
  +(window.SemApp.root||''),JSON.stringify([{id:'a',label:'Mine',
    styles:{}}]))"""


@pytest.mark.parametrize("width", [1320, 1100])
def test_export_and_import_sit_inside_both_dialogs(open_deck, width):
    pg = open_deck(DECK)
    pg.evaluate(SAVE_ONE)
    pg.set_viewport_size({"width": width, "height": 800})
    pg.wait_for_timeout(300)
    pg.evaluate("window.SemDeckStyleSets()")
    pg.wait_for_selector("#ss-dlg:not([hidden])")
    pg.wait_for_timeout(300)
    foot = pg.evaluate(INSIDE + "(['#ss-dlg .aa-box,#ss-dlg>div',"
                       "['ss-autowrap','ss-export','ss-import','ss-csave',"
                       "'ss-save']])")
    out = os.environ.get("JUNOVIEW_SHOT_DIR")
    if out:
        pg.screenshot(path=str(Path(out) / f"ss-{width}.png"))
    for b in foot:
        assert b["inside"], b
        assert b["w"] > 0 and b["h"] < 48, b      # one line, not wrapped
    assert len({b["top"] for b in foot[1:]}) == 1  # the buttons, one row
    assert foot[0]["w"] > 0                         # the tick box shows
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    pg.evaluate("window.SemDeckArrange()")
    pg.wait_for_selector("#ar-dlg:not([hidden])")
    pg.wait_for_timeout(300)
    lay = pg.evaluate(INSIDE + "(['#ar-dlg .aa-box,#ar-dlg>div',"
                      "['ar-save','ar-export','ar-import']])")
    if out:
        pg.screenshot(path=str(Path(out) / f"ar-{width}.png"))
    for b in lay:
        assert b["inside"], b
    assert lay[1]["top"] == lay[2]["top"] > lay[0]["top"]


def test_export_downloads_the_saved_looks(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("""(()=>{window.__dl=[];
      HTMLAnchorElement.prototype.click=function(){
        window.__dl.push(this.download);};})()""")
    pg.evaluate("window.SemDeckStyleSets()")
    pg.wait_for_selector("#ss-dlg:not([hidden])")
    # nothing saved yet, so there is no Export, in either dialog
    assert not pg.is_visible("#ss-export") and pg.is_visible("#ss-import")
    pg.keyboard.press("Escape")
    pg.evaluate("window.SemDeckArrange()")
    pg.wait_for_selector("#ar-dlg:not([hidden])")
    assert not pg.is_visible("#ar-export") and pg.is_visible("#ar-import")
    pg.keyboard.press("Escape")
    pg.evaluate(SAVE_ONE)
    pg.evaluate("window.SemDeckStyleSets()")
    pg.click("#ss-export")
    pg.wait_for_timeout(200)
    assert pg.evaluate("window.__dl") == ["Junoview styles and layouts.json"]
