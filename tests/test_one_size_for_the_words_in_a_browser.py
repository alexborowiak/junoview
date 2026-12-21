# ruff: noqa: F811
"""The ribbon's size box and the pop-up's say the same size, in a browser.

With words highlighted both show, and set, the words' size; with a caret
alone both show the box's, the smallest with a plus where its words are of
several sizes. A style applied to a box takes every word to
its size, words sized by hand included. A caret in a text box brings up
the pop-up bar for the whole box.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)
from test_typeface_for_some_words_in_a_browser import (
    ANNOTS,
    HIGHLIGHT,
    select_text,
)

# "beta" is at 1.5 times the box's size (the picture is what open_deck
# waits for)
DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE},
    {"k": "text", "x": 10, "y": 10, "w": 60, "size": 2.6, "style": "body",
     "text": "alpha beta gamma",
     "html": 'alpha <span style="font-size: 1.5em">beta</span> gamma'}]}]

SIZES = """()=>[document.getElementById('fmt-size'),
  document.querySelector('#mini-tb .mini-szin')]
  .map(e=>e.value||e.placeholder)"""

CARET = """()=>{const tx=[...document.querySelectorAll('.annot-layer .an-tx')].pop();
  const w=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT);
  const n=w.nextNode();const r=document.createRange();
  r.setStart(n,1);r.collapse(true);const s=getSelection();
  s.removeAllRanges();s.addRange(r);
  document.dispatchEvent(new Event('selectionchange'));}"""


def test_both_size_boxes_say_the_words_size_then_the_boxs(open_deck):
    pg = open_deck(DECK)
    select_text(pg)
    assert pg.evaluate(HIGHLIGHT, "beta")
    pg.wait_for_timeout(500)
    rb, mini = pg.evaluate(SIZES)
    assert rb == mini and float(rb) > 0
    pg.evaluate(CARET)
    pg.wait_for_timeout(500)
    rb2, mini2 = pg.evaluate(SIZES)
    assert rb2 == mini2 and rb2.endswith("+")
    # the words are half as big again as the box
    assert abs(float(rb) / float(rb2[:-1]) - 1.5) < 0.05


def test_the_ribbons_size_box_sizes_the_highlighted_words(open_deck):
    pg = open_deck(DECK)
    select_text(pg)
    assert pg.evaluate(HIGHLIGHT, "gamma")
    pg.wait_for_timeout(400)
    box = pg.evaluate("document.getElementById('fmt-size').value")
    pg.evaluate("""(v)=>{const f=document.getElementById('fmt-size');
      f.dispatchEvent(new MouseEvent('mousedown',{bubbles:true}));
      f.focus();f.value=v;
      f.dispatchEvent(new Event('change',{bubbles:true}));}""",
                str(float(box) * 2))
    pg.wait_for_timeout(400)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    a = pg.evaluate(ANNOTS)[1]
    # the words took it, the box kept its own
    assert a["size"] == 2.6
    assert a["html"].count("font-size") == 2


def test_a_style_takes_every_word_to_its_size(open_deck):
    pg = open_deck(DECK)
    select_text(pg)                              # the box, selected
    pg.evaluate("document.getElementById('fmt-style-tx').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate("""()=>{const b=[...document.querySelectorAll(
      '#fmt-style-menu-tx .jv-styleopt')].find(b=>b.querySelector(
      '.jv-stylename').textContent.trim()==='Heading 1');
      if(!b) return false; b.click(); return true;}""")
    pg.wait_for_timeout(400)
    a = pg.evaluate(ANNOTS)[1]
    assert a.get("style") == "h1", a
    assert "font-size" not in a.get("html", "")
    assert "beta" in a["text"]


def test_a_caret_in_a_box_brings_up_the_pop_up(open_deck):
    pg = open_deck(DECK)
    select_text(pg)
    pg.evaluate(CARET)
    pg.wait_for_timeout(500)
    up = pg.evaluate("""()=>{const m=document.getElementById('mini-tb'),
      b=document.getElementById('mini-bubble');
      return !!((m&&!m.hidden)||(b&&!b.hidden));}""")
    assert up
