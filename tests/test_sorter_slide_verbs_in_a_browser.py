# ruff: noqa: F811
"""The slide sorter hides, marks optional, and opens the slide's menu.

Hide and Optional act on every picked slide. A right-click on a tile opens
the strip's slide menu (custom shows, transition, Cut, Copy, Paste) over
the sorter, which is drawn again afterwards.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE}]},
    {"layout": "blank", "sid": "s1", "annots": []},
    {"layout": "blank", "sid": "s2", "annots": []},
]

SLIDES = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides")


def tile(pg, i):
    return pg.evaluate("(i)=>{const r=document.querySelector("
                       "'.ovw-tile[data-i=\"'+i+'\"]').getBoundingClientRect();"
                       "return [r.x+r.width/2,r.y+r.height/2];}", i)


def tool(pg, words):
    pg.evaluate("(w)=>[...document.querySelectorAll('.ovw-tools button')]"
                ".find(b=>b.textContent.trim()===w).click()", words)
    pg.wait_for_timeout(400)


def test_hide_and_optional_for_the_picked_slides(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('vw-sorter').click()")
    pg.wait_for_selector(".ovw-tile")
    p1, p2 = tile(pg, 1), tile(pg, 2)
    pg.mouse.click(*p1)
    pg.keyboard.down("Control")
    pg.mouse.click(*p2)
    pg.keyboard.up("Control")
    pg.wait_for_timeout(200)
    tool(pg, "Hide")
    s = pg.evaluate(SLIDES)
    assert [x.get("hide") for x in s] == [None, 1, 1]
    assert pg.evaluate("document.querySelectorAll('.ovw-tile.hid').length") \
        == 2
    tool(pg, "Hide")                     # all hidden: shows them again
    assert not any(x.get("hide") for x in pg.evaluate(SLIDES))
    tool(pg, "Optional")
    assert [x.get("opt") for x in pg.evaluate(SLIDES)] == [None, 1, 1]


def test_a_right_click_opens_the_slides_menu_over_the_sorter(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('vw-sorter').click()")
    pg.wait_for_selector(".ovw-tile")
    p = tile(pg, 0)
    pg.mouse.click(p[0], p[1], button="right")
    pg.wait_for_timeout(400)
    assert pg.evaluate("getComputedStyle(document.getElementById('film-menu'))"
                       ".zIndex") == "450"
    words = pg.evaluate("[...document.querySelectorAll('#film-menu button')]"
                        ".map(b=>b.textContent.trim())")
    # the slide's two switches are one row each, on while they apply
    for w in ("Cut", "Copy", "Optional", "Hide slide"):
        assert any(x.startswith(w) for x in words), (w, words)
    pg.evaluate("[...document.querySelectorAll('#film-menu button')]"
                ".find(b=>b.textContent.trim()==='Optional').click()")
    pg.wait_for_timeout(500)
    assert pg.evaluate(SLIDES)[0].get("opt") == 1
    assert pg.evaluate("document.querySelector('.ovw-tile[data-i=\"0\"]')"
                       ".classList.contains('opt')")
    assert pg.evaluate("!!document.getElementById('deck-overview')")
