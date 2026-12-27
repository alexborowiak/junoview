# ruff: noqa: F811
"""The right-click menu is read whole in a short window, in a browser.

At 820 and 700 pixels high, whatever was right-clicked and wherever: the
menu is on screen, it is whole whenever the window has the height for it,
and with More open it uses the window's height before it scrolls. A menu
opened low must not be clamped to the room below the click, which would
leave a 468px menu read through a 282px scrolling strip in a 700px window,
with More's fold opening inside that strip.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 70, "w": 10, "h": 17, "src": SQUARE},
    {"k": "text", "x": 5, "y": 75, "w": 40, "h": 10, "html": "Hello there"},
    {"k": "table", "x": 5, "y": 20, "w": 40,
     "rows": [["Name", "Value"], ["alpha", "1"], ["beta", "2"]]}]}]

MEAS = """(()=>{const m=document.getElementById('canvas-menu');
 if(!m) return null; const r=m.getBoundingClientRect();
 return {top:r.top,bottom:r.bottom,sh:m.scrollHeight,ch:m.clientHeight,
   vh:innerHeight};})()"""

ITEM = ("[...document.querySelectorAll('.annot-layer .an-item')]"
        ".find(e=>{})")
WHAT = {
    "bare-low": ("null", 0.95),
    "bare-mid": ("null", 0.5),
    "picture": (ITEM.format("e.querySelector('img')"), 0),
    "text": (ITEM.format("/Hello/.test(e.textContent)"), 0),
    "table": (ITEM.format("e.querySelector('table')"), 0),
}


def right_click(pg, sel, fy):
    pg.evaluate("""(()=>{const l=document.querySelector('.annot-layer');
  const t=SEL;
  const r=(t||l).getBoundingClientRect();
  const x=r.x+r.width/2, y=t?r.y+r.height/2:r.y+r.height*FY;
  if(t) for(const k of ['mousedown','mouseup','click'])
    t.dispatchEvent(new MouseEvent(k,{bubbles:true,clientX:x,clientY:y}));
  (t||l).dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,
    cancelable:true,clientX:x,clientY:y,button:2}));})()"""
                .replace("SEL", sel).replace("FY", str(fy)))
    pg.wait_for_timeout(300)


def whole_and_on_screen(m):
    assert m["top"] >= 7.5 and m["bottom"] <= m["vh"] - 7.5, m
    if m["sh"] <= m["vh"] - 16:
        assert m["sh"] <= m["ch"] + 1, m        # read whole, no strip
    else:
        assert m["bottom"] - m["top"] >= m["vh"] - 18, m  # the whole height


@pytest.mark.parametrize("height", [820, 700])
def test_the_menu_is_whole_and_on_screen(open_deck, height):
    pg = open_deck(DECK)
    pg.set_viewport_size({"width": 1300, "height": height})
    pg.wait_for_timeout(500)
    for name, (sel, fy) in WHAT.items():
        pg.evaluate("(()=>{const m=document.getElementById('canvas-menu');"
                    "if(m)m.remove();})()")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(150)
        right_click(pg, sel, fy)
        m = pg.evaluate(MEAS)
        assert m, name
        whole_and_on_screen(m)
        opened = pg.evaluate("(()=>{const b=document.querySelector("
                             "'#canvas-menu .cm-moret');"
                             "if(b)b.click();return !!b;})()")
        if opened:
            pg.wait_for_timeout(300)
            whole_and_on_screen(pg.evaluate(MEAS))


ENDS = """(()=>{const out=[];
 for(const g of document.querySelectorAll('#canvas-menu,#canvas-menu .cm-more')){
  const rows=new Map(), edge=g.getBoundingClientRect().left+g.clientLeft
    +g.clientWidth-parseFloat(getComputedStyle(g).paddingRight);
  for(const k of g.children){
   if(k.matches('.hd-lab,.cm-more')||!k.offsetHeight) continue;
   const r=k.getBoundingClientRect(), t=Math.round(r.top);
   if(!rows.has(t)||rows.get(t).right<r.right)
    rows.set(t,{right:r.right,words:k.textContent.trim()});
   if(k.scrollWidth>k.clientWidth+1) out.push(['cut',k.textContent.trim()]);
  }
  for(const q of rows.values())
   if(Math.abs(q.right-edge)>1.5) out.push([q.words,q.right-edge]);
 }
 return out;})()"""


@pytest.mark.parametrize("width", [1300, 390])
def test_every_row_ends_level_behind_more_too(open_deck, width):
    pg = open_deck(DECK)
    pg.set_viewport_size({"width": width, "height": 820})
    pg.wait_for_timeout(500)
    for name, (sel, fy) in WHAT.items():
        pg.evaluate("(()=>{const m=document.getElementById('canvas-menu');"
                    "if(m)m.remove();})()")
        right_click(pg, sel, fy)
        assert pg.evaluate("(()=>{const b=document.querySelector("
                           "'#canvas-menu .cm-moret');"
                           "if(b)b.click();return !!b;})()"), name
        pg.wait_for_timeout(200)
        assert pg.evaluate(ENDS) == [], name
