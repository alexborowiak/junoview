# ruff: noqa: F811
"""The versions go into the file and come back out, in a browser.

Two checkpoints are taken through History's own button, the file text
Save would write is read (SemDeckFileHtml), and that file is opened as
another deck: its History lists the versions the file carried. History
says where the versions are kept, in a line wholly on the screen.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import os
from pathlib import Path

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

PIC = {"k": "image", "x": 70, "y": 60, "w": 20, "h": 35.56, "src": SQUARE}
DECK = [{"layout": "blank", "sid": "s0", "annots": [
    PIC, {"k": "text", "x": 8, "y": 8, "w": 50, "text": "Title"}]}]


def _open_history(pg):
    pg.evaluate("document.querySelector('#hm-history').click()")
    pg.wait_for_selector("#deck-history")
    pg.wait_for_timeout(400)


def _checkpoint(pg, name):
    pg.click("#dh-check")
    pg.wait_for_selector("#ask-dlg:not([hidden])")
    pg.fill("#ask-in", name)
    out = os.environ.get("JUNOVIEW_SHOT_DIR")
    if out:
        pg.screenshot(path=str(Path(out) / f"history-ask-{name}.png"))
    pg.click("#ask-ok")
    pg.wait_for_function(
        "n=>(document.querySelector('#deck-toast')||{}).textContent"
        "&&document.querySelector('#deck-toast').textContent.includes(n)",
        arg=name)
    # the message is said over History, not dimmed underneath it: beside
    # the panel on the page, and ranked above it (a message takes no
    # click, so the point under it does not say which is on top)
    on_top = pg.evaluate("""(()=>{const t=document.querySelector('#deck-toast'),
      h=document.querySelector('#deck-history');
      return t.parentNode===h.parentNode&&t.getClientRects().length>0
        &&+getComputedStyle(t).zIndex>+getComputedStyle(h).zIndex;})()""")
    assert on_top
    pg.wait_for_timeout(300)


def test_the_versions_go_into_the_file_and_open_with_it(open_deck):
    pg = open_deck(DECK)
    _open_history(pg)
    where = pg.evaluate("""(()=>{const w=document.querySelector('#dh-where');
      const r=w.getBoundingClientRect();
      return {t:w.textContent,right:r.right,h:r.height,
        vw:innerWidth};})()""")
    # the app build saves into the project file
    assert "the project file does not carry the versions" in where["t"]
    assert where["right"] <= where["vw"] and 0 < where["h"] < 60
    out = os.environ.get("JUNOVIEW_SHOT_DIR")
    if out:
        pg.screenshot(path=str(Path(out) / "history-where.png"))
    _checkpoint(pg, "first draft")
    _checkpoint(pg, "second draft")
    pg.click("#dh-close")
    pg.wait_for_timeout(600)          # the packed history is refreshed
    got = pg.evaluate("""(()=>{
      const t=window.SemDeckFileHtml();
      const o=window.SemDeckParse(t);
      const h=(o.history||{}).talk;
      window.__file=o;
      return {has:!!h,n:h?h.versions.length:0,
        names:h?h.versions.map(v=>v.e.nm||''):[],
        big:h?Object.keys(h.big).length:-1,head:h?h.head:''};})()""")
    assert got["has"] is True
    assert got["n"] >= 2
    assert "first draft" in got["names"] and "second draft" in got["names"]
    assert got["head"]
    # the same file opened as another deck brings its versions with it
    pg.evaluate("""(()=>{const o=window.__file;
      o.presentations[0].name='moved';
      o.history={moved:o.history.talk};
      window.SemDeckImport(JSON.stringify(o),false);})()""")
    pg.wait_for_timeout(1200)
    _open_history(pg)
    rows = pg.evaluate("""[...document.querySelectorAll('#deck-history .dh-snap')]
      .map(b=>b.textContent+' '+(b.title||''))""")
    head = pg.inner_text("#deck-history .dh-t")
    assert "moved" in head
    assert any("first draft" in r for r in rows), rows
    assert any("second draft" in r for r in rows), rows
