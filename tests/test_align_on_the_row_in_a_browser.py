# ruff: noqa: F811
"""Align and equal gaps on the Object tab's row, in a browser.

The Object tab has an Align group: Left, Centre, Right over Top, Middle,
Bottom, and from three objects the two equal gaps, with Alt+Shift keys. One
object lines up with the page, and the group's name says so. Where the row
has no room the group stands down (Arrange still holds every row), and it
never costs another group its place.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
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

A = {"k": "text", "x": 10, "y": 20, "w": 20, "h": 10, "text": "One"}
B = {"k": "text", "x": 40, "y": 50, "w": 25, "h": 12, "text": "Two"}
C = {"k": "text", "x": 58, "y": 30, "w": 10, "h": 8, "text": "Three"}
PIC = {"k": "image", "x": 80, "y": 70, "w": 10, "h": 17, "src": SQUARE}
DECK = [{"layout": "blank", "sid": "s0", "annots": [A, B, C, PIC]}]

ANNOTS = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides[0].annots")


def _click(pg, i, shift=False):
    xy = pg.evaluate(
        "(i=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", i)
    if shift:
        pg.keyboard.down("Shift")
    pg.mouse.click(*xy)
    if shift:
        pg.keyboard.up("Shift")
    pg.wait_for_timeout(300)


def _select(pg, *idxs):
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(150)
    for n, i in enumerate(idxs):
        _click(pg, i, shift=n > 0)
    pg.evaluate("document.getElementById('rbn-tab-object').click()")
    pg.wait_for_timeout(500)


def _rects(pg, n):
    """The boxes as drawn: the verbs measure what you can see"""
    return pg.evaluate("""n=>[...Array(n).keys()].map(i=>{const r=document
      .querySelector('.annot-layer .an-item[data-idx="'+i+'"]')
      .getBoundingClientRect();return {l:r.left,t:r.top,r:r.right,b:r.bottom};})""", n)


def _shown(pg):
    return pg.evaluate("""[...document.querySelectorAll('#al-grp .al-sm')]
      .filter(b=>!b.hidden&&b.getClientRects().length).map(b=>b.id)""")


def test_two_objects_line_up_from_the_row_and_by_key(open_deck):
    pg = open_deck(DECK)
    _select(pg, 0, 1)
    assert _shown(pg) == ["al-left", "al-top", "al-hcenter", "al-vmiddle",
                          "al-right", "al-bottom"]
    assert pg.evaluate("document.getElementById('al-lab').textContent") \
        == "Align"
    pg.click("#al-left")
    pg.wait_for_timeout(300)
    a, b = pg.evaluate(ANNOTS)[:2]
    assert abs(a["x"] - b["x"]) < 0.01, (a, b)
    # Alt+Shift+B: the bottom edges, without going near the ribbon
    pg.keyboard.press("Alt+Shift+B")
    pg.wait_for_timeout(300)
    a, b = _rects(pg, 2)
    assert abs(a["b"] - b["b"]) < 1.5, (a, b)
    # the key is said on the button
    assert "Alt+Shift+B" in pg.evaluate(
        "document.getElementById('al-bottom').title")


def test_one_object_lines_up_with_the_page(open_deck):
    pg = open_deck(DECK)
    _select(pg, 1)
    assert pg.evaluate("document.getElementById('al-lab').textContent") \
        == "Align to the page"
    assert "page" in pg.evaluate("document.getElementById('al-hcenter').title")
    assert "al-gaps-h" not in _shown(pg)
    pg.click("#al-hcenter")
    pg.wait_for_timeout(300)
    b = pg.evaluate(ANNOTS)[1]
    assert abs(b["x"] + b["w"] / 2 - 50) < 0.6, b


def test_three_objects_get_equal_gaps(open_deck):
    pg = open_deck(DECK)
    _select(pg, 0, 1, 2)
    shown = _shown(pg)
    if "al-gaps-h" in shown:
        pg.click("#al-gaps-v")
    else:
        # no room on this row: the key still does it
        pg.keyboard.press("Alt+Shift+V")
    pg.wait_for_timeout(300)
    got = sorted(_rects(pg, 3), key=lambda r: r["t"])
    g1 = got[1]["t"] - got[0]["b"]
    g2 = got[2]["t"] - got[1]["b"]
    assert abs(g1 - g2) < 1.5, got


def test_typing_in_a_box_keeps_the_keys(open_deck):
    pg = open_deck(DECK)
    _select(pg, 0, 1)
    before = pg.evaluate(ANNOTS)[:2]
    pg.keyboard.press("Escape")
    pg.dblclick(".annot-layer .an-item[data-idx=\"0\"]")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Alt+Shift+L")
    pg.wait_for_timeout(300)
    after = pg.evaluate(ANNOTS)[:2]
    assert [a["x"] for a in after] == [a["x"] for a in before]


ROW = """(()=>{
  const tools=document.getElementById('edit-tools');
  const grps=[...tools.querySelectorAll('.rbn-grp')]
    .filter(g=>g.getClientRects().length&&g.getBoundingClientRect().width>0);
  const arr=document.getElementById('fmt-alignwrap').closest('.rbn-grp');
  return {tops:new Set(grps.map(g=>Math.round(g.getBoundingClientRect().top))).size,
    over:tools.scrollWidth>tools.clientWidth+1,
    align:grps.some(g=>g.id==='al-grp'&&!g.classList.contains('rbn-folded')),
    arrange:!arr.classList.contains('rbn-folded'),
    status:!document.querySelector('.deck').classList.contains('erc-nostatus')};
})()"""


@pytest.mark.parametrize("width", [1320, 1100])
def test_the_align_group_keeps_the_row_one_row(open_deck, width):
    pg = open_deck(DECK)
    pg.set_viewport_size({"width": width, "height": 800})
    _select(pg, 0, 1)
    got = pg.evaluate(ROW)
    out = os.environ.get("JUNOVIEW_SHOT_DIR")
    if out:
        pg.screenshot(path=str(Path(out) / f"align-{width}.png"),
                      clip={"x": 0, "y": 0, "width": width, "height": 160})
    assert got["tops"] == 1 and not got["over"], got
    # two text boxes: the window has room for it, and the save readout is
    # never given up for it
    assert got["arrange"] and got["status"], got
    if width == 1320:
        assert got["align"], got
    # a picture with the row already full: Align stands down, Arrange
    # (which holds every one of its rows) stays open
    _select(pg, 3)
    got = pg.evaluate(ROW)
    assert got["tops"] == 1 and not got["over"], got
    if width == 1320:
        assert got["arrange"], got
