# ruff: noqa: F811
"""Freehand stays on until Esc, in the pen you chose, in a browser.

Objects > Draw arms it, the ribbon's Drawing group shows the pen (a
colour and a thickness), two strokes are drawn one after the other
without going back to the ribbon, both in the chosen colour and
thickness, Escape puts it away, and the pen is remembered for next time.
The Objects row stays one row while the pen shows, at common window
widths.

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

PIC = {"k": "image", "x": 80, "y": 70, "w": 10, "h": 17, "src": SQUARE}
DECK = [{"layout": "blank", "sid": "s0", "annots": [PIC]}]

ANNOTS = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides[0].annots")


def _arm(pg):
    pg.evaluate("document.getElementById('rbn-tab-images').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('dc-draw').click()")
    pg.wait_for_timeout(400)


def _stroke(pg, y):
    r = pg.evaluate("""(()=>{const r=document.querySelector('#deck-stage .annot-layer')
      .getBoundingClientRect();return [r.x,r.y,r.width,r.height];})()""")
    x0, y0 = r[0] + r[2] * 0.15, r[1] + r[3] * y
    pg.mouse.move(x0, y0)
    pg.mouse.down()
    for i in range(1, 12):
        pg.mouse.move(x0 + i * r[2] * 0.03, y0 + (8 if i % 2 else -8))
    pg.mouse.up()
    pg.wait_for_timeout(300)


def test_freehand_draws_stroke_after_stroke_in_the_chosen_pen(open_deck):
    pg = open_deck(DECK)
    _arm(pg)
    assert pg.evaluate("!document.getElementById('pen-ctl').hidden")
    pg.select_option("#pen-sw", "10")
    pg.evaluate("""(()=>{const c=document.getElementById('pen-col');
      c.value='#e5484d';c.dispatchEvent(new Event('change',{bubbles:true}));
      })()""")
    pg.keyboard.press("Escape") if pg.evaluate(
        "!!document.querySelector('#color-pop:not([hidden])')") else None
    n0 = len(pg.evaluate(ANNOTS))
    _stroke(pg, 0.3)
    # still on: the second stroke needs no trip to the ribbon
    assert pg.evaluate(
        "document.getElementById('dc-draw').getAttribute('aria-pressed')") \
        == "true"
    _stroke(pg, 0.55)
    got = pg.evaluate(ANNOTS)[n0:]
    assert [a["k"] for a in got] == ["draw", "draw"]
    assert all(a["sw"] == 10 and a["color"] == "#e5484d" for a in got), got
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate(
        "document.getElementById('dc-draw').getAttribute('aria-pressed')") \
        == "false"
    assert pg.evaluate("document.getElementById('pen-ctl').hidden")
    # remembered: armed again, the pen is as it was left
    _arm(pg)
    assert pg.evaluate("document.getElementById('pen-sw').value") == "10"
    assert pg.evaluate("document.getElementById('pen-col').value") == "#e5484d"


def test_an_unchosen_pen_is_the_themes_accent_at_medium(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("localStorage.removeItem('jv-pen')")
    _arm(pg)
    n0 = len(pg.evaluate(ANNOTS))
    _stroke(pg, 0.4)
    a = pg.evaluate(ANNOTS)[n0]
    assert a["color"] == "@accent" and a["sw"] == 6


@pytest.mark.parametrize("width", [1320, 1100])
def test_the_pen_keeps_the_objects_row_one_row(open_deck, width):
    pg = open_deck(DECK)
    pg.set_viewport_size({"width": width, "height": 800})
    _arm(pg)
    pg.wait_for_timeout(400)
    got = pg.evaluate("""(()=>{
      const grps=[...document.querySelectorAll('#edit-tools .rbn-grp')]
        .filter(g=>g.getClientRects().length&&g.getBoundingClientRect().height>0);
      const tools=document.getElementById('edit-tools').getBoundingClientRect();
      const inside=id=>{const r=document.getElementById(id).getBoundingClientRect();
        return r.width>0&&r.right<=tools.right+1&&r.bottom<=tools.bottom+1;};
      const c=document.querySelector('.pen-col').getBoundingClientRect();
      const w=document.getElementById('pen-sw').getBoundingClientRect();
      return {tops:new Set(grps.map(g=>Math.round(g.getBoundingClientRect().top))).size,
        pen:inside('pen-sw')&&c.width>0&&c.right<=tools.right+1,
        stacked:Math.abs(c.left-w.left)<2&&c.bottom<=w.top+1,
        cancel:document.getElementById('et-cancel').getClientRects().length>0};
    })()""")
    out = os.environ.get("JUNOVIEW_SHOT_DIR")
    if out:
        pg.screenshot(path=str(Path(out) / f"pen-{width}.png"),
                      clip={"x": 0, "y": 0, "width": width, "height": 160})
    assert got["tops"] == 1, got
    assert got["pen"] and got["cancel"] and got["stacked"], got
