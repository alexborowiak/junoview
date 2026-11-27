# ruff: noqa: F811
"""Format painter does not overwrite what Match remembers.

Format painter must not arm Match by saving its own choices (text and
fill, one target) as Match's remembered ticks. Size, Position and
Multi-select ticked in Match must survive, and Paste look (Ctrl+Shift+V)
must do what Match was last set to.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    _click,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 20, "h": 35.56, "src": SQUARE},
    {"k": "rect", "x": 10, "y": 10, "w": 30, "h": 20, "fill": 1,
     "fillc": "#e5484d"},
    {"k": "rect", "x": 10, "y": 50, "w": 10, "h": 8, "fill": 1,
     "fillc": "#39a9c0"}]}]
MATCH = {"dir": "to", "multi": True, "what": ["text", "fill", "size"]}
MODEL = "(i=>SemApp.deckPres().slides[0].annots[i])"


def test_painting_keeps_match_s_ticks_and_copies_only_the_look(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("localStorage.setItem('jv-match-last'," +
                json.dumps(json.dumps(MATCH)) + ")")
    _blank(pg)
    _click(pg, 1)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=home]').click()")
    pg.wait_for_timeout(250)
    pg.click("#hm-copylook")
    pg.wait_for_timeout(250)
    _click(pg, 2)
    pg.wait_for_timeout(400)
    b = pg.evaluate(MODEL + "(2)")
    assert b["fillc"] == "#e5484d"                 # the look came across
    assert (b["w"], b["h"]) == (10, 8)              # ...and not the size
    kept = json.loads(pg.evaluate("localStorage.getItem('jv-match-last')"))
    assert kept == MATCH                            # Match's ticks untouched
