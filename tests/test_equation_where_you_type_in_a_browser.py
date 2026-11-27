# ruff: noqa: F811
"""An equation goes in where you are typing, in a browser.

With a caret in a text box, Equation puts the formula into those words at
the caret, inline. With no caret it makes its own box.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)
from test_typeface_for_some_words_in_a_browser import select_text

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE},
    {"k": "text", "x": 10, "y": 10, "w": 60, "text": "alpha beta",
     "html": "alpha beta"}]}]

ANNOTS = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides[0].annots")

CARET = """()=>{const it=[...document.querySelectorAll('.annot-layer .an-item')]
    .find(e=>/alpha/.test(e.textContent));
  const tx=it.querySelector('.an-tx');
  if(tx._beginEdit) tx._beginEdit();
  tx.focus();
  const w=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT);
  let n; while((n=w.nextNode())){const i=n.nodeValue.indexOf('alpha');
    if(i>=0){const r=document.createRange();r.setStart(n,i+5);r.collapse(true);
      const s=getSelection();s.removeAllRanges();s.addRange(r);return true;}}
  return false;}"""

PRESS = """()=>{const b=document.getElementById('dc-maths');
  b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true}));b.click();}"""


def type_tex(pg, tex):
    pg.evaluate("""(t)=>{const s=document.getElementById('eq-src');s.value=t;
      s.dispatchEvent(new Event('input',{bubbles:true}));}""", tex)
    pg.wait_for_timeout(200)


def test_an_equation_goes_into_the_words(open_deck):
    pg = open_deck(DECK)
    select_text(pg)
    assert pg.evaluate(CARET)
    pg.evaluate(PRESS)
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.getElementById('eq-ok').textContent") \
        == "Insert in the words"
    assert pg.evaluate("!document.getElementById('eq-display')||"
                       "!document.getElementById('eq-display').checked")
    type_tex(pg, "x^2")
    pg.evaluate("document.getElementById('eq-ok').click()")
    pg.wait_for_timeout(800)
    a = pg.evaluate(ANNOTS)
    assert len(a) == 2                         # no new box
    t = a[1].get("text", "")
    # an inline equation's dollars touch it
    assert "$x^2$" in t and t.startswith("alpha") and t.endswith("beta"), t


def test_with_no_caret_it_makes_its_own_box(open_deck):
    pg = open_deck(DECK)
    pg.keyboard.press("Escape")
    pg.evaluate(PRESS)
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.getElementById('eq-ok').textContent") \
        == "Insert"
    type_tex(pg, "y")
    pg.evaluate("document.getElementById('eq-ok').click()")
    pg.wait_for_timeout(600)
    a = pg.evaluate(ANNOTS)
    assert len(a) == 3 and a[2].get("maths") == 1
