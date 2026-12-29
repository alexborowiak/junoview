# ruff: noqa: F811
"""Present's menu leads with the ways to play, the zoom reads as the text
size does, and Auto-hide sits beside the fold.

The play options come first, then the custom ones, with headings easier to
distinguish and shorter text. The zoom level, then - and +, matches the
order of the text size adjuster. To the left of it is an auto-hide ribbon
on/off toggle.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    TWO,
    _select,
    open_deck,
)


def _left(pg, cid):
    return pg.evaluate(f"document.getElementById('{cid}')"
                       ".getBoundingClientRect().left")


def _right(pg, cid):
    return pg.evaluate(f"document.getElementById('{cid}')"
                       ".getBoundingClientRect().right")


def _rows(pg):
    pg.click("#dc-playmore")
    pg.wait_for_timeout(300)
    return pg.evaluate(
        "[...document.getElementById('play-menu').children]"
        ".filter(e=>e.getClientRects().length).map(e=>{"
        "const h=e.classList.contains('dc-mhead'),"
        "i=e.querySelector&&e.querySelector('svg'),r=(i||e)"
        ".getBoundingClientRect();"
        "return {h:h,t:e.innerText.split('\\n')[0].trim(),"
        "icon:!!i,x:r.left}})")


def test_the_ways_to_play_come_first_under_no_heading(open_deck):
    pg = open_deck(TWO)
    rows = _rows(pg)
    words = [r["t"] for r in rows]
    assert words[:5] == ["This slide", "From start", "Scrolling page",
                         "Presenter view", "In a window"]
    assert not any(r["h"] for r in rows[:5])
    assert "Play" not in words
    # then the custom shows, then what the talk is set to, each headed
    assert [r["t"] for r in rows if r["h"]] == ["Custom shows",
                                                "During the talk"]
    assert words.index("Custom shows") == 5
    assert words.index("Every slide") == 6
    assert words.index("New custom show") < words.index("During the talk")
    assert words[words.index("During the talk") + 1:] == [
        "Speaker notes", "Talk settings", "Enlarge on click",
        "Code trail", "Run by itself"]


def test_every_row_has_an_icon_and_the_icons_are_in_a_column(open_deck):
    pg = open_deck(TWO)
    rows = [r for r in _rows(pg) if not r["h"]]
    assert all(r["icon"] for r in rows), [r["t"] for r in rows if not r["icon"]]
    assert max(r["x"] for r in rows) - min(r["x"] for r in rows) < 1


def test_a_heading_cannot_be_taken_for_a_row(open_deck):
    pg = open_deck(TWO)
    pg.click("#dc-playmore")
    pg.wait_for_timeout(300)
    got = pg.evaluate(
        "(()=>{const h=[...document.querySelectorAll('#play-menu .dc-mhead')]"
        "[0],r=document.getElementById('pl-here'),a=getComputedStyle(h),"
        "b=getComputedStyle(r);return {cw:a.color,rw:b.color,fw:a.fontWeight,"
        "top:a.borderTopWidth}})()")
    assert got["cw"] != got["rw"]                # its own colour
    assert int(got["fw"]) >= 600 and got["top"] != "0px"


def test_a_setting_that_is_on_is_ticked_as_the_show_is(open_deck):
    pg = open_deck(TWO)
    pg.click("#dc-playmore")
    pg.wait_for_timeout(300)
    ticked = ("[...document.querySelectorAll('#play-menu button')].filter("
              "b=>getComputedStyle(b,'::after').content.includes('✓'))"
              ".map(b=>b.innerText.trim())")
    assert pg.evaluate(ticked) == ["Every slide", "Code trail"]
    pg.click("#pl-tap")
    pg.wait_for_timeout(300)
    row = [r for r in _rows(pg) if r["t"] == "Enlarge on click"][0]
    assert row["icon"]
    assert pg.evaluate(ticked) == ["Every slide", "Enlarge on click",
                                   "Code trail"]


def test_the_present_tab_is_lit_as_the_menu_is_ticked(open_deck):
    pg = open_deck(TWO)
    lit = ("['pr-tap','pr-trace','pr-loop'].map(id=>document"
           ".getElementById(id).getAttribute('aria-pressed'))")
    assert pg.evaluate(lit) == ["false", "true", "false"]
    pg.click("#dc-playmore")
    pg.wait_for_timeout(300)
    pg.click("#pl-tap")
    pg.wait_for_timeout(300)
    assert pg.evaluate(lit) == ["true", "true", "false"]
    pg.evaluate("document.getElementById('pr-trace').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate(lit) == ["true", "false", "false"]


def test_a_press_still_does_what_it_says(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 8, "y": 6, "w": 20, "h": 35.56, "src": SQUARE}]},
        {"layout": "blank", "sid": "s1", "annots": [
            {"k": "image", "x": 8, "y": 6, "w": 20, "h": 35.56,
             "src": SQUARE}]}])
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    pg.click("#dc-playmore")
    pg.wait_for_timeout(300)
    pg.click("#pl-start")
    pg.wait_for_timeout(600)
    assert pg.evaluate("document.querySelector('.deck').classList"
                       ".contains('editing')") is False
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)


def test_search_still_finds_the_words_they_had(open_deck):
    pg = open_deck(TWO)
    assert pg.evaluate("document.getElementById('pl-here').textContent"
                       ".trim()") == "This slide"
    assert pg.evaluate("document.getElementById('pr-start').textContent"
                       ".trim()") == "From start"


def test_the_zoom_is_the_level_then_minus_then_plus(open_deck):
    pg = open_deck(TWO)
    assert _left(pg, "zoom-val") < _left(pg, "zoom-out") < _left(pg, "zoom-in")
    assert _left(pg, "zoom-in") - _right(pg, "zoom-out") < 6
    assert _left(pg, "zoom-out") - _right(pg, "zoom-val") < 6
    before = pg.evaluate("document.getElementById('zoom-val').textContent")
    pg.click("#zoom-in")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.getElementById('zoom-val').textContent") \
        != before


def test_auto_hide_is_right_beside_the_fold_and_one_switch(open_deck):
    pg = open_deck(TWO)
    assert 0 <= _left(pg, "rbn-fold") - _right(pg, "rbn-auto-top") < 8
    top = "document.getElementById('rbn-auto-top')"
    tile = "document.getElementById('rbn-auto')"
    assert pg.evaluate(top + ".innerText").strip() == "Auto-hide"
    assert pg.evaluate(top + ".querySelector('svg')") is not None
    assert pg.evaluate(top + ".getAttribute('aria-pressed')") == "false"
    deck = "document.querySelector('.deck').classList.contains('rbn-auto')"
    assert pg.evaluate(deck) is False
    pg.click("#rbn-auto-top")
    pg.wait_for_timeout(300)
    assert pg.evaluate(deck) is True
    assert pg.evaluate(top + ".getAttribute('aria-pressed')") == "true"
    assert pg.evaluate(tile + ".getAttribute('aria-pressed')") == "true"
    # on while the tools are folded: one state, not two to undo
    pg.click("#rbn-auto-top")
    pg.wait_for_timeout(300)
    pg.click("#rbn-fold")
    pg.wait_for_timeout(300)
    pg.click("#rbn-auto-top")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.querySelector('.deck').classList"
                       ".contains('rbn-fold')") is False
    pg.click("#rbn-auto-top")
    pg.wait_for_timeout(300)
    assert pg.evaluate(deck) is False


@pytest.mark.parametrize("width", [1320, 1280, 1200, 1100])
def test_the_tab_row_keeps_every_word_at_the_owners_widths(open_deck, width):
    """(owners-window: about 1300 CSS px.) With a picture selected Style
    and Object add two tabs, the fullest this row gets."""
    pg = open_deck(TWO)
    pg.set_viewport_size({"width": width, "height": 760})
    pg.wait_for_timeout(600)
    _select(pg, 0)
    pg.wait_for_timeout(500)
    got = pg.evaluate(
        "(()=>{const s=document.getElementById('rbn-tabs'),"
        "b=document.getElementById('rbn-fold').getBoundingClientRect();"
        "return {scroll:s.classList.contains('rt-scroll'),"
        "over:s.scrollWidth-s.clientWidth,foldRight:b.right,"
        "w:s.getBoundingClientRect().right}})()")
    assert not got["scroll"], got
    assert got["foldRight"] <= got["w"] + 1, got
    # at 1300 CSS px the word is whole, with the row at its fullest
    if width >= 1280:
        assert pg.evaluate("document.getElementById('rbn-auto-top')"
                           ".innerText").strip() == "Auto-hide"
