# ruff: noqa: F811
"""A logbook's words keep clear of an object as it is drawn, in a browser.

A turned picture takes the room its corners reach, a text or code box the
height its words give it, a line the room of its stroke; in line, beside
them, or above and below. A table meets a picture with words on both sides
and goes on below it. What is typed keeps its caret while pictures move.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_equation_numbers_in_a_browser import open_file  # noqa: F401
from test_logbooks_keep_their_spacing_in_word_in_a_browser import (  # noqa: F401
    LONG,
    PNG,
    _log,
    _para,
    _row,
    pytestmark,
)

PIC = {"k": "image", "src": PNG, "x": 40, "y": 22, "w": 24, "h": 8.5, "oid": "o"}
CASES = {
    "a turned picture": {**PIC, "rot": 30},
    "a picture on its side": {**PIC, "rot": 90},
    "a text box": {"k": "text", "x": 38, "y": 22, "w": 26, "size": 1.4, "oid": "o",
                   "text": "A box of words that turn onto a line more than once, so "
                           "that it is taller than one line and wider than none."},
    "a code box": {"k": "code", "x": 38, "y": 22, "w": 26, "lang": "python",
                   "oid": "o", "text": "import numpy as np\nx = 1\ny = 2\nprint(x)"},
    "a line": {"k": "arrow", "x1": 38, "y1": 22, "x2": 62, "y2": 30, "oid": "o"},
}

# how near the words come to the object as it is drawn, in millimetres (0: they
# are over it), and how many of their lines are level with it
NEAR = """() => {const tx=document.querySelector('.lb-live .lb-tx'),
  sl=tx.closest('.slide').getBoundingClientRect(),mm=sl.width/210,
  a=SemApp.deckPres().slides[0].annots.find(x=>x.oid==='o');
  let cx,cy,hw,hh,t=0;
  if(a.k==='arrow'){
    const q=['x1','y1','x2','y2'].map((k,i)=>sl[i%2?'top':'left']
      +a[k]/100*sl[i%2?'height':'width']);
    cx=(q[0]+q[2])/2;cy=(q[1]+q[3])/2;hh=1;
    hw=Math.hypot(q[2]-q[0],q[3]-q[1])/2;t=Math.atan2(q[3]-q[1],q[2]-q[0]);
  } else {
    const e=[...tx.closest('.slide').querySelectorAll('.an-item')].find(
        x=>!x.querySelector('.lb-tx')&&x.offsetWidth>9),
      b=e.getBoundingClientRect(),m=new DOMMatrix(getComputedStyle(e).transform),
      k=sl.width/e.offsetParent.offsetWidth;
    cx=(b.left+b.right)/2;cy=(b.top+b.bottom)/2;
    hw=e.offsetWidth*k/2;hh=e.offsetHeight*k/2;t=Math.atan2(m.b,m.a);
  }
  const c=Math.cos(t),s=Math.sin(t),
    up=Math.abs(hw*s)+Math.abs(hh*c);
  let near=1e9,level=0;
  const w=document.createTreeWalker(tx,4),r=document.createRange();let n;
  while((n=w.nextNode())){r.selectNodeContents(n);
    for(const q of r.getClientRects()){
      if(q.width<2) continue;
      if((q.top+q.bottom)/2>cy-up&&(q.top+q.bottom)/2<cy+up) level++;
      for(let x=q.left;x<=q.right;x+=3) for(const y of [q.top+2,q.bottom-2]){
        const u=(x-cx)*c+(y-cy)*s,v=(y-cy)*c-(x-cx)*s;
        near=Math.min(near,Math.hypot(Math.max(0,Math.abs(u)-hw),
          Math.max(0,Math.abs(v)-hh)));}}}
  return [near/mm,level];}"""


# the middle, and the top, of the box with these words in it
FIND = """t => {const e=[...document.querySelectorAll('.annot-layer .an-text')].find(
  x=>x.textContent.includes(t)&&!x.querySelector('.lb-tx')),
  b=e.getBoundingClientRect();return [b.left+b.width/2,b.top+b.height/2,b.top]}"""


@pytest.mark.parametrize("what", CASES)
@pytest.mark.parametrize("wrap", ["square", "tb", "inline"])
def test_words_keep_clear_of(open_file, what, wrap):
    if wrap == "inline" and what == "a line":
        pytest.skip("a line is not put in a line of the text")
    o = {**CASES[what], "wrap": wrap}
    html = _para(LONG * 3)
    html += (_para("", obj="o") if wrap == "inline" else "") + _para(LONG * 7)
    pg = open_file(_log(html, [o]))
    near, level = pg.evaluate(NEAR)
    # square: words beside it; the others leave it the whole of the page's width
    assert (level > 1) if wrap == "square" else level == 0, (near, level)
    assert near > (1.2 if wrap != "inline" else 0.3), (near, level)


def test_a_boxs_line_grows_with_its_words(open_file):
    pg = open_file(_log(
        _para(LONG) + _para("", obj="o") + _para("Under the box.") + _para(LONG),
        [{"k": "text", "x": 38, "y": 22, "w": 26, "size": 1.4, "oid": "o",
          "text": "Start", "wrap": "inline"}]))
    high = """() => {const p=document.querySelector('.lb-live .lb-tx p[data-obj]');
      return p.getBoundingClientRect().height}"""
    was = pg.evaluate(high)
    x, y, _ = pg.evaluate(FIND, "Start")
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(300)
    pg.keyboard.press("End")
    pg.keyboard.type(" and more words, so that the box is as tall as three lines "
                     "or more of the page", delay=2)
    # as soon as the typing stops, and after the box is left
    pg.wait_for_function(f"was => ({high})() > was * 2", arg=was, timeout=8000)
    near, level = pg.evaluate(NEAR)
    assert near > 0.3 and level == 0
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    assert pg.evaluate(high) > was * 2 and pg.evaluate(NEAR)[0] > 0.3
    pg.keyboard.press("Control+z")
    pg.wait_for_function(f"was => Math.abs(({high})() - was) < 2", arg=was,
                         timeout=8000)


def test_a_table_goes_on_below_a_picture_with_words_on_both_sides(open_file):
    pg = open_file(_log(
        _para(LONG) + "".join(_row(f"Row {i}", LONG[:60], tbl="t") for i in range(9))
        + _para(LONG * 4), [{**PIC, "y": 24, "wrap": "square"}]))
    rows, pic = pg.evaluate("""() => {const s=document.querySelector(
      '.lb-live .lb-tx').closest('.slide'),q=e=>{const b=e.getBoundingClientRect();
      return [b.top,b.bottom]};
      return [[...s.querySelectorAll('.lb-live .an-p[data-tbl]')].map(q),
        q([...s.querySelectorAll('.an-item')].find(e=>e.querySelector('img')))];}""")
    # each row is whole over the picture or whole under it, and some are each
    over = [r for r in rows if r[1] <= pic[0]]
    under = [r for r in rows if r[0] >= pic[1]]
    assert over and under and len(over) + len(under) == len(rows) == 9
    # only the first of those below has room over it: the rest follow on
    low = rows[len(over):]
    assert all(abs(a[1] - b[0]) < 1.5 for a, b in zip(low, low[1:], strict=False))


def test_a_heading_under_a_picture_keeps_its_own_room(open_file):
    pg = open_file(_log(
        _para("Over") + _para("", obj="o") + _para("Words") + _para("", obj="o2")
        + _para("Heading", st="h1") + _para("Words") + _para("Heading", st="h1"),
        [{**PIC, "wrap": "inline"}, {**PIC, "oid": "o2", "wrap": "inline"}]))
    got = pg.evaluate("""() => [...document.querySelectorAll('.lb-live .lb-tx .an-p')]
      .map(p=>parseFloat(getComputedStyle(p).marginTop)
        /parseFloat(getComputedStyle(p).fontSize))""")
    assert abs(got[2] - 0.3) < 0.02                       # words under a picture
    assert abs(got[4] - 0.7) < 0.02 and abs(got[6] - 0.7) < 0.02


def test_the_caret_stays_in_a_caption_while_pictures_move(open_file):
    look = {"k": "text", "size": 1.2, "i": 1, "color": "@quiet", "bg": 0,
            "style": "caption", "lh": 1.35, "w": 24, "x": 38}
    pics = [{**PIC, "x": 38, "y": 10, "wrap": "inline", "oid": "o", "cap": "c1"},
            {**look, "y": 19, "oid": "k1", "capOf": "c1", "text": "Figure {fig}. One."},
            {**PIC, "x": 38, "y": 26, "wrap": "inline", "oid": "o2", "cap": "c2"},
            {**look, "y": 35, "oid": "k2", "capOf": "c2", "text": "Figure {fig}. Two."}]
    pg = open_file(_log(_para("Over") + _para("", obj="o") + _para("Between")
                        + _para("", obj="o2") + _para(LONG), pics))
    x, y, _ = pg.evaluate(FIND, "One.")
    two = pg.evaluate(FIND, "Two.")[2]
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(300)
    pg.keyboard.press("End")
    typed = " A caption that goes on for long enough to take a second line under it."
    for word in typed.split(" ")[1:]:
        pg.keyboard.type(" " + word, delay=5)
        pg.wait_for_timeout(120)
    # the next picture and its caption move down, and not a letter is lost
    pg.wait_for_function(f"was => ({FIND})('Two.')[2] > was + 8", arg=two,
                         timeout=8000)
    assert pg.evaluate("document.activeElement.isContentEditable")
    pg.keyboard.type(" End.", delay=5)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    said = pg.evaluate("""() => SemApp.deckPres().slides[0].annots.find(
      a=>a.oid==='k1').text""")
    assert said == "Figure {fig}. One." + typed + " End."
