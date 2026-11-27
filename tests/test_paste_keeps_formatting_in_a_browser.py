# ruff: noqa: F811
"""Words copied with their formatting paste with it, in a browser.

Formatting carries across between storyboards, and between a logbook and a
presentation in either direction.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

RICH = ('alpha <span style="color: rgb(255, 0, 255);">beta</span> '
        '<b>gamma</b> <span style="font-size: 1.5em;">delta</span>')
DECK = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE},
        {"k": "text", "x": 10, "y": 10, "w": 60,
         "text": "alpha beta gamma delta", "html": RICH}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE},
        {"k": "text", "x": 10, "y": 10, "w": 60, "text": "into here",
         "html": "into here"}]}]

EDIT_AND_SELECT = """([from,to]) => {
  const it=[...document.querySelectorAll('.annot-layer .an-item')]
    .find(e=>e.querySelector('.an-tx'));
  const tx=it.querySelector('.an-tx');
  if(tx._beginEdit) tx._beginEdit();
  tx.focus();
  const w=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT);
  let n,pos=0,r=document.createRange(),s0=false;
  while((n=w.nextNode())){const L=n.nodeValue.length;
    if(!s0&&from<=pos+L){r.setStart(n,from-pos);s0=true;}
    if(s0&&to<=pos+L){r.setEnd(n,to-pos);break;}
    pos+=L;}
  const s=getSelection();s.removeAllRanges();s.addRange(r);
  return r.toString();}"""

CARET_END = """() => {
  const it=[...document.querySelectorAll('.annot-layer .an-item')]
    .find(e=>e.querySelector('.an-tx'));
  const tx=it.querySelector('.an-tx');
  if(tx._beginEdit) tx._beginEdit();
  tx.focus();
  const r=document.createRange();r.selectNodeContents(tx);r.collapse(false);
  const s=getSelection();s.removeAllRanges();s.addRange(r);}"""

PASTED = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides[1].annots[1].html||''")


def _copy(pg):
    assert pg.evaluate(EDIT_AND_SELECT, [6, 22]) == "beta gamma delta"
    pg.keyboard.press("Control+c")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)


def _paste(pg):
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(500)
    pg.evaluate(CARET_END)
    pg.wait_for_timeout(200)
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(400)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    return pg.evaluate(PASTED)


def _kept(html):
    h = html.replace(" ", "").lower()
    return {"colour": "255,0,255" in h or "#ff00ff" in h,
            "bold": "<b>gamma" in h or "<strong>gamma" in h,
            "size": "1.5em" in h}


def test_pasted_in_the_same_page_keeps_its_formatting(open_deck):
    pg = open_deck(DECK)
    _copy(pg)
    html = _paste(pg)
    assert all(_kept(html).values()), (html, _kept(html))


def test_pasted_in_another_page_keeps_its_formatting(open_deck):
    """Another window, or the page opened again: nothing of the copy is
    remembered there, so the clipboard itself has to carry it."""
    pg = open_deck(DECK)
    _copy(pg)
    pg2 = open_deck(DECK)
    html = _paste(pg2)
    assert all(_kept(html).values()), (html, _kept(html))
