# ruff: noqa: F811
"""A double-click on the bare slide opens the quick menu.

Right-click puts things on the slide; the double-click menu is for getting
somewhere: the objects right-click does not offer, this slide's design, the
panes and view switches, and the show. A double-click on an object still
does what it did (a text box opens for typing).

The browser half is opt-in like every Chromium check
(``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from junoview import assets
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 20, "h": 35.56, "src": SQUARE},
    {"k": "text", "x": 10, "y": 10, "w": 30, "text": "Caption"}]}]
MODEL = "SemApp.deckPres().slides[0].annots"
HEADS = ("[...document.querySelectorAll('#canvas-menu.quick-menu .hd-lab')]"
         ".map(e=>e.textContent.trim().toLowerCase())")


def test_every_row_presses_a_door_that_exists():
    out, html = assets.deck_js(), assets.deck_html()
    body = out.split("  function openQuickMenu(layer,s,ev){")[1]
    body = body.split("\n  }\n")[0]
    import re
    for door in re.findall(r"door\('#([a-z0-9-]+)'\)", body):
        assert f'id="{door}"' in html, door


def _empty_dbl(pg, fx=.5, fy=.6):
    xy = pg.evaluate(f"(()=>{{const r=document.querySelector('.annot-layer')"
                     f".getBoundingClientRect();return [r.x+r.width*{fx},"
                     f"r.y+r.height*{fy}]}})()")
    pg.mouse.dblclick(*xy)
    pg.wait_for_timeout(400)


def test_a_double_click_on_the_bare_slide_opens_the_quick_menu(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _empty_dbl(pg)
    assert pg.evaluate(HEADS) == ["insert", "this slide", "show", "go"]
    # a row does what its button does: Chart puts a chart here
    pg.evaluate("[...document.querySelectorAll('#canvas-menu .vw-opt')]"
                ".find(b=>b.textContent.trim()==='Chart').click()")
    # of the type picked in the gallery
    pg.wait_for_selector("#chart-gallery .ck-tile")
    pg.click("#chart-gallery .ck-tile[data-kind='bar']")
    pg.wait_for_timeout(400)
    assert pg.evaluate(MODEL + ".some(a=>a.k==='chart')")
    assert not pg.evaluate("!!document.getElementById('canvas-menu')")


def test_a_double_click_on_a_text_box_still_opens_it_for_typing(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    xy = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer "
                     ".an-item[data-idx=\"1\"]').getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.dblclick(*xy)
    pg.wait_for_timeout(400)
    assert not pg.evaluate("!!document.querySelector('.quick-menu')")
    assert pg.evaluate("!!document.querySelector('.annot-layer "
                       ".an-item[data-idx=\"1\"].an-editing')")


def test_escape_closes_it(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _empty_dbl(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert not pg.evaluate("!!document.querySelector('.quick-menu')")


def test_opened_low_down_it_moves_up_to_be_read_whole(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _empty_dbl(pg, .35, .9)
    got = pg.evaluate("(()=>{const m=document.getElementById('canvas-menu')"
                      ",r=m.getBoundingClientRect();return {b:r.bottom,"
                      "h:innerHeight,s:m.scrollHeight,c:m.clientHeight}})()")
    assert got["b"] <= got["h"] and got["s"] <= got["c"] + 1, got
