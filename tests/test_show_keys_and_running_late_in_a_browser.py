# ruff: noqa: F811
"""Running late in the Talk panel, the show's keys on ?, and Home/End, in a
browser.

Running late is in the Talk panel as well as the folded top bar; the show's
single-letter keys are listed under "?"; Home and End go to the first and
last slide.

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
        {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE},
        {"k": "text", "x": 10, "y": 10, "w": 40, "html": "One"}]},
    {"layout": "blank", "sid": "s1", "opt": 1, "annots": [
        {"k": "text", "x": 10, "y": 10, "w": 40, "html": "Two"}]},
    {"layout": "blank", "sid": "s2", "annots": [
        {"k": "text", "x": 10, "y": 10, "w": 40, "html": "Three"}]},
]

WORDS = ("[...document.querySelectorAll('#deck-stage .an-item')]"
         ".map(e=>e.textContent.trim()).filter(Boolean).join(' ')")


def start(pg):
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(900)


def test_home_end_and_the_keys_list(open_deck):
    pg = open_deck(DECK)
    start(pg)
    pg.keyboard.press("End")
    pg.wait_for_timeout(500)
    assert "Three" in pg.evaluate(WORDS)
    pg.keyboard.press("Home")
    pg.wait_for_timeout(500)
    assert "One" in pg.evaluate(WORDS)
    pg.keyboard.press("?")
    pg.wait_for_timeout(300)
    rows = pg.evaluate("document.querySelectorAll('.jv-keysbox .jv-keys-k')"
                       ".length")
    assert rows >= 18
    text = pg.evaluate("document.querySelector('.jv-keysbox').textContent")
    for w in ("Running late", "Laser pointer", "Black screen", "Home"):
        assert w in text
    # Escape puts the list away and the show stays up
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!document.querySelector('.jv-keysbox')")
    assert not pg.evaluate("document.querySelector('.deck')"
                           ".classList.contains('editing')")


def test_running_late_in_the_talk_panel(open_deck):
    pg = open_deck(DECK)
    start(pg)
    pg.keyboard.press("t")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!document.getElementById('talkpane').hidden")
    st = "document.querySelector('#talk-late .tk-state').textContent"
    assert pg.evaluate(st) == "Off"
    pg.evaluate("document.getElementById('talk-late').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate(st).startswith("On")
    assert pg.evaluate("document.getElementById('deck-late')"
                       ".getAttribute('aria-pressed')") == "true"
    # the optional slide is skipped: next from One is Three
    pg.evaluate("document.getElementById('talkpane').hidden||"
                "document.getElementById('talkbtn').click()")
    pg.wait_for_timeout(200)
    assert not pg.evaluate("document.querySelector('.deck')"
                           ".classList.contains('editing')")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(500)
    assert "Three" in pg.evaluate(WORDS)
    # the panel's Keys opens the same list
    pg.keyboard.press("t")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('talk-keys').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!!document.querySelector('.jv-keysbox')")
