# ruff: noqa: F811
"""The paintbrush in a browser.

With Freehand on, picking the Highlighter makes a stroke a highlighter. A
stylus's pressure makes a stroke whose width follows it. Three strokes are
joined with Join strokes, and the joined drawing splits back from the
right-click menu. The Eraser rubs out the stroke it is dragged over, as one
undo step.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_freehand_stays_on_in_a_browser import ANNOTS, DECK, _arm, _stroke
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    open_deck,
)


def _draws(pg):
    return [a for a in pg.evaluate(ANNOTS) if a["k"] == "draw"]


def _pen_stroke(pg, y):
    """a stroke from a stylus, pressed lightly then hard: the pointer
    events carry the pressure, the mouse events draw"""
    pg.evaluate("""(y)=>{
      const l=document.querySelector('#deck-stage .annot-layer');
      const r=l.getBoundingClientRect();
      const at=i=>({clientX:r.x+r.width*(0.2+i*0.03),clientY:r.y+r.height*y,
        bubbles:true});
      const pe=(t,i,p)=>document.dispatchEvent(new PointerEvent(t,
        Object.assign({pointerType:'pen',pressure:p},at(i))));
      pe('pointerdown',0,0.1);
      l.dispatchEvent(new MouseEvent('mousedown',Object.assign({button:0},at(0))));
      for(let i=1;i<12;i++){pe('pointermove',i,0.1+i*0.07);
        document.dispatchEvent(new MouseEvent('mousemove',at(i)));}
      document.dispatchEvent(new MouseEvent('mouseup',at(11)));
    }""", y)
    pg.wait_for_timeout(300)


def test_brush_pressure_join_split_and_erase(open_deck):
    pg = open_deck(DECK)
    _arm(pg)
    pg.select_option("#pen-sm", "0")
    pg.select_option("#pen-brush", "hl")
    _stroke(pg, 0.25)
    d = _draws(pg)
    assert len(d) == 1 and d[0]["brush"] == "hl", d
    # drawn see-through, a highlighter's width
    look = pg.evaluate("""(()=>{const g=document.querySelector(
      '#deck-stage .an-draw svg g');return [g.getAttribute('opacity'),
      g.querySelector('path').getAttribute('stroke-linecap')]})()""")
    assert look == ["0.38", "butt"], look
    # a stylus: the pressure is kept, and the stroke drawn piece by piece
    pg.select_option("#pen-brush", "pen")
    _pen_stroke(pg, 0.45)
    d = _draws(pg)
    assert "brush" not in d[1] and len(d[1]["pw"]) == len(d[1]["pts"]), d[1]
    assert d[1]["pw"][0] < 0.3 and d[1]["pw"][-1] > 0.8, d[1]["pw"]
    widths = pg.evaluate("""(()=>{const s=document.querySelectorAll(
      '#deck-stage .an-draw')[1];return [...s.querySelectorAll('path')]
      .map(p=>+p.getAttribute('stroke-width'))})()""")
    assert len(widths) > 5 and widths[-1] > widths[0] * 2, widths
    # a third stroke, then Join strokes: one drawing of the three
    _stroke(pg, 0.65)
    pg.click("#pen-join")
    pg.wait_for_timeout(300)
    d = _draws(pg)
    assert len(d) == 1 and len(d[0]["more"]) == 2, d
    assert d[0]["brush"] == "hl" and len(d[0]["more"][0]["pw"]) > 5
    # Esc, select it, right-click: Split into strokes
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    box = pg.evaluate("""(()=>{const r=document.querySelector(
      '#deck-stage .an-draw').getBoundingClientRect();
      return [r.x+r.width*0.05,r.y+r.height*0.02]})()""")
    pg.evaluate("""(()=>{const l=document.querySelector('#deck-stage .annot-layer');
      const i=[...l.querySelectorAll('.an-item')].findIndex(e=>
        e.classList.contains('an-draw'));
      const el=l.querySelector('.an-draw');
      el.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,button:0}));
      document.dispatchEvent(new MouseEvent('mouseup',{bubbles:true}));})()""")
    pg.wait_for_timeout(300)
    pg.mouse.click(box[0], box[1], button="right")
    pg.wait_for_timeout(300)
    split = pg.locator("#canvas-menu button", has_text="Split into strokes")
    assert split.count() == 1
    split.click()
    pg.wait_for_timeout(300)
    assert len(_draws(pg)) == 3
    # the eraser: the middle stroke goes, and one undo brings it back
    _arm(pg)
    pg.select_option("#pen-brush", "eraser")
    assert pg.evaluate("document.getElementById('deck').classList"
                       ".contains('pen-erasing')")
    _stroke(pg, 0.45)
    d = _draws(pg)
    assert len(d) == 2 and not any("pw" in a for a in d), d
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert len(_draws(pg)) == 3
    pg.evaluate("localStorage.removeItem('jv-pen')")
