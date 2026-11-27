# ruff: noqa: F811
"""A typeface for some words, in a browser.

With words highlighted, the mini toolbar's Typeface list and the ribbon's
Font list both apply the face to just those words; the box's own face
undoes it.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import io
import zipfile

import pytest

from helpers_js import build_pptx, js_engine
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE},
    {"k": "text", "x": 10, "y": 10, "w": 60, "text": "alpha beta gamma",
     "html": "alpha beta gamma"}]}]

ANNOTS = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides[0].annots")

# open the box and highlight one word, as a drag would
HIGHLIGHT = """(w)=>{
  const it=[...document.querySelectorAll('.annot-layer .an-item')]
    .find(e=>/alpha/.test(e.textContent));
  const tx=it.querySelector('.an-tx');
  if(tx._beginEdit) tx._beginEdit();
  tx.focus();
  const walker=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT);
  let n; while((n=walker.nextNode())){
    const i=n.nodeValue.indexOf(w);
    if(i>=0){const r=document.createRange();r.setStart(n,i);
      r.setEnd(n,i+w.length);const s=getSelection();
      s.removeAllRanges();s.addRange(r);
      document.dispatchEvent(new Event('selectionchange'));return true;}}
  return false;}"""

PICK = """([sel,v])=>{const f=document.querySelector(sel);
  f.dispatchEvent(new MouseEvent('mousedown',{bubbles:true}));
  f.value=v;f.dispatchEvent(new Event('change',{bubbles:true}));
  return f.value;}"""


def select_text(pg):
    p = pg.evaluate("(()=>{const e=[...document.querySelectorAll("
                    "'.annot-layer .an-item')].find(e=>/alpha/.test("
                    "e.textContent));const r=e.getBoundingClientRect();"
                    "return [r.x+r.width/2,r.y+r.height/2];})()")
    pg.mouse.click(p[0], p[1])
    pg.wait_for_timeout(300)


def test_the_mini_toolbar_sets_a_typeface_for_the_words(open_deck):
    pg = open_deck(DECK)
    select_text(pg)
    assert pg.evaluate(HIGHLIGHT, "beta")
    pg.wait_for_timeout(500)
    assert pg.evaluate("!document.getElementById('mini-tb').hidden")
    opts = pg.evaluate("[...document.querySelectorAll('.mini-font option')]"
                       ".map(o=>o.value)")
    assert "serif" in opts and "__custom" not in opts
    pg.evaluate(PICK, [".mini-font", "serif"])
    pg.wait_for_timeout(400)
    html = pg.evaluate("document.querySelector('.annot-layer .an-tx')"
                       ".innerHTML")
    assert 'data-font="serif"' in html
    # only the word: alpha and gamma are outside the run
    run = pg.evaluate("document.querySelector('.annot-layer "
                      "[data-font=\"serif\"]').textContent")
    assert run == "beta"
    # it is kept in the deck, and the box's own face is untouched
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    a = pg.evaluate(ANNOTS)[1]
    assert 'data-font="serif"' in a["html"] and "font" not in a


def test_the_ribbon_font_list_takes_the_words_then_gives_them_back(open_deck):
    pg = open_deck(DECK)
    select_text(pg)
    assert pg.evaluate(HIGHLIGHT, "gamma")
    pg.wait_for_timeout(300)
    pg.evaluate(PICK, ["#fmt-font", "mono"])
    pg.wait_for_timeout(400)
    run = pg.evaluate("document.querySelector('.annot-layer "
                      "[data-font=\"mono\"]').textContent")
    assert run == "gamma"
    # the box's own face (Sans) undoes it
    assert pg.evaluate(HIGHLIGHT, "gamma")
    pg.wait_for_timeout(300)
    pg.evaluate(PICK, ["#fmt-font", "sans"])
    pg.wait_for_timeout(400)
    assert pg.evaluate("!document.querySelector('.annot-layer [data-font]')")
    # with nothing highlighted, Font is the whole box's, as before
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    select_text(pg)
    pg.evaluate(PICK, ["#fmt-font", "serif"])
    pg.wait_for_timeout(400)
    assert pg.evaluate(ANNOTS)[1].get("font") == "serif"


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_runs_face_reaches_the_pptx():
    paras = [{"runs": [{"t": "plain "}, {"t": "serif", "font": "Georgia"}]}]
    spec = {"title": "t", "widthMm": 254, "heightMm": 190.5, "slides": [
        {"bg": "#ffffff", "items": [
            {"t": "text", "x": 10, "y": 10, "w": 60, "text": "plain serif",
             "paras": paras, "sizePct": 4}]}]}
    data, _ = build_pptx(spec)
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    assert xml.count('<a:latin typeface="Georgia"/>') == 1
