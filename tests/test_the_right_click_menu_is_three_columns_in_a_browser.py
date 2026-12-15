# ruff: noqa: F811
"""The right-click menu is in three compact columns, wholly on screen.

Three columns instead of two keep the same width with less height. A wide
menu opened near the right edge must not lose the end of its last column
under the body's scrollbar gutter; menus keep inside the width you can see.

The browser half is opt-in like every Chromium check
(``JUNOVIEW_BROWSER_TESTS=1``); the CSS is pinned without one.
"""

from __future__ import annotations

from junoview import assets
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    _click,
    open_deck,
)


def test_the_menu_is_three_columns_about_as_wide_as_before():
    css = assets.deck_css()
    assert (".canvas-menu{display:grid;grid-template-columns:repeat(3,"
            "minmax(0,1fr));") in css
    assert "gap:3px 5px;width:540px;" in css
    assert "grid-template-columns:repeat(3,minmax(0,1fr));gap:3px 5px;}" in css


def test_menus_keep_inside_the_width_you_can_see():
    out = assets.deck_js()
    assert "(document.body&&document.body.clientWidth)||Infinity);" in out
    assert "menu.style.left=Math.max(8,Math.min(r.left,vw-mw-8))+'px';" in out


DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 20, "h": 35.56, "src": SQUARE},
    {"k": "text", "x": 10, "y": 10, "w": 30, "text": "Caption"}]}]
BOX = ("(()=>{const m=document.getElementById('canvas-menu'),r=m"
       ".getBoundingClientRect(),n={};[...m.querySelectorAll('button')]"
       ".filter(b=>b.offsetWidth).forEach(b=>{const t=Math.round(b"
       ".getBoundingClientRect().top);n[t]=(n[t]||0)+1;});"
       "return {cols:Math.max(...Object.values(n)),right:r.right,"
       "body:document.body.clientWidth,h:r.height,sh:m.scrollHeight,"
       "ch:m.clientHeight}})()")


def test_a_selected_box_s_menu_fits_without_scrolling(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _click(pg, 1)
    xy = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer "
                     ".an-item[data-idx=\"1\"]').getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*xy, button="right")
    pg.wait_for_timeout(400)
    got = pg.evaluate(BOX)
    assert got["cols"] == 3
    assert got["sh"] <= got["ch"] + 1          # nothing to scroll to
    assert got["right"] <= got["body"]


def test_opened_near_the_right_edge_it_stays_on_screen(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    xy = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer')"
                     ".getBoundingClientRect();return [r.x+r.width*.97,"
                     "r.y+r.height*.1]})()")
    pg.mouse.click(*xy, button="right")
    pg.wait_for_timeout(400)
    got = pg.evaluate(BOX)
    assert got["right"] <= got["body"], got
