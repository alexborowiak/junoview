# ruff: noqa: F811
"""Running late says what it saves, and Just enough, in a browser.

A talk with per-slide targets and three optional slides; the show started
and its clock moved on 200 seconds (Date.now in the page), so the first
slide is 2:20 behind its 1:00 target. The Talk panel says what Running late
would save and how far behind, and offers to skip just the two slides that
catch up; pressed, the show skips those two and keeps the third. The
presenter view says the same.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import re

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)


def _slide(sid, words, goal, opt=False):
    s = {"layout": "blank", "sid": sid, "goal": goal, "annots": [
        {"k": "text", "x": 10, "y": 10, "w": 40, "html": words}]}
    if opt:
        s["opt"] = 1
    return s


DECK = [
    {**_slide("s0", "One", 1), "annots": [
        {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE},
        {"k": "text", "x": 10, "y": 10, "w": 40, "html": "One"}]},
    _slide("s1", "Two", 2, opt=True),
    _slide("s2", "Three", 1),
    _slide("s3", "Four", 0.5, opt=True),
    _slide("s4", "Five", 1.5, opt=True),
    _slide("s5", "Six", 1),
]

WORDS = ("[...document.querySelectorAll('#deck-stage .an-item')]"
         ".map(e=>e.textContent.trim()).filter(Boolean).join(' ')")


def test_the_talk_panel_says_what_it_saves_and_skips_just_enough(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(900)
    pg.evaluate("(()=>{const r=Date.now;Date.now=()=>r()+200000;})()")
    pg.keyboard.press("t")
    pg.wait_for_timeout(1300)
    note = pg.evaluate("document.getElementById('talk-late-note').textContent")
    assert "3 optional slides ahead" in note and "saves 4:00" in note
    assert re.search(r"you’re 2:(1[89]|2[0-2]) behind", note), note
    btn = pg.evaluate("""(()=>{const b=document.getElementById(
      'talk-late-enough');return [b.hidden,b.textContent.trim(),
      !!b.querySelector('svg')];})()""")
    assert btn[0] is False
    assert btn[1] == "Skip just slides 2 and 5, saves 3:30"
    assert btn[2]                       # words and an icon
    # the room's own button says it too
    assert "saves 4:00" in pg.evaluate(
        "document.getElementById('deck-late').title")
    pg.evaluate("document.getElementById('talk-late-enough').click()")
    pg.wait_for_timeout(300)
    assert "Skipping slides 2 and 5" in pg.evaluate(
        "document.getElementById('deck-toast').textContent")
    assert pg.evaluate(
        "document.querySelector('#talk-late .tk-state').textContent") == \
        "On — skipping 2 optional slides"
    assert pg.evaluate("document.getElementById('talk-late-enough').hidden")
    pg.evaluate("document.getElementById('talkbtn').click()")
    seen = []
    for _ in range(4):
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(450)
        seen.append(pg.evaluate(WORDS))
    # Two and Five are skipped; Four, optional but not named, stays
    assert seen == ["Three", "Four", "Six", "Six"]
