# ruff: noqa: F811
"""The Story strip builds the slide, in a browser.

The Story strip is an editing surface: add an object at a picked stop, play
from this stop, show After-previous waits. Driven: a stop that comes by
itself names its wait and the count says how many clicks are clicks; with a
click lit, a copy made with Ctrl+D arrives on that click (one undo step);
Arrives here and Leaves here put the selection on the lit click; Play from
here plays the slide over itself with the show's own renderer, from the lit
stop, the next stop on its own time, and a press stops it.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import os

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 75, "y": 10, "w": 12, "h": 20, "src": SQUARE},
        {"k": "text", "x": 8, "y": 10, "w": 50, "text": "Alpha",
         "anim": {"type": "fade", "order": 0}},
        {"k": "text", "x": 8, "y": 35, "w": 50, "text": "Beta",
         "anim": {"type": "fade", "order": 1, "after": 0.5}},
        {"k": "text", "x": 8, "y": 60, "w": 50, "text": "Gamma",
         "anim": {"type": "fade", "order": 2}}]},
]

SLIDES = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides")


def _story(pg):
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=\"animation\"]')"
                "&&document.querySelector('.rbn-tab[data-tab=\"animation\"]')"
                ".click()")
    pg.evaluate("document.getElementById('anim-story').click()")
    pg.wait_for_selector("#story-strip .story-stop[data-stop=\"3\"]")
    pg.wait_for_timeout(300)


def _click(pg, i):
    """An object on the stage -- the Story's pictures hold layers too."""
    xy = pg.evaluate(
        "(i=>{const r=document.querySelector('#deck-stage .annot-layer "
        ".an-item[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", i)
    pg.mouse.click(*xy)
    pg.wait_for_timeout(350)


def _card(pg, k):
    pg.click(f"#story-strip .story-stop[data-stop=\"{k}\"]")
    pg.wait_for_timeout(350)


def test_the_cards_say_which_stops_come_by_themselves(open_deck):
    pg = open_deck(DECK)
    _story(pg)
    assert pg.evaluate("document.querySelector('#story-strip .story-n')"
                       ".textContent") == "2 clicks + 1 by itself"
    titles = pg.evaluate("""Array.from(document.querySelectorAll(
      '#story-strip .story-stop')).map(c=>[c.querySelector('b').textContent,
      c.classList.contains('story-auto')])""")
    assert titles == [["Whole slide", False], ["Start", False],
                      ["Click 1", False], ["2, 0.5 s later", True],
                      ["Click 3", False]]
    # the verbs stand down until a click is lit and something chosen
    assert pg.evaluate("document.getElementById('story-in').disabled")
    assert not pg.evaluate("document.getElementById('story-play').disabled")


def test_a_copy_made_at_a_click_arrives_on_it(open_deck):
    pg = open_deck(DECK)
    _story(pg)
    _card(pg, 1)
    _click(pg, 0)                         # the picture: simply there
    pg.keyboard.press("Control+d")
    pg.wait_for_function(SLIDES + "[0].annots.length===5", timeout=4000)
    a = pg.evaluate(SLIDES + "[0].annots")
    # the copy arrives with Alpha, on click 1; the original stays there
    assert "anim" not in a[0]
    assert a[4]["k"] == "image"
    assert a[4]["anim"]["order"] == a[1]["anim"]["order"]
    assert "Arrives on click 1" in pg.evaluate(
        "Array.from(document.querySelectorAll('.deck-toast'))"
        ".map(t=>t.textContent).join('|')")
    # one undo step takes the copy and its entrance together
    pg.keyboard.press("Control+z")
    pg.wait_for_function(SLIDES + "[0].annots.length===4", timeout=4000)


def test_arrives_here_and_leaves_here(open_deck):
    pg = open_deck(DECK)
    _story(pg)
    _card(pg, 0)                          # Whole slide: everything there
    pg.click("#story-strip .story-whole")
    pg.wait_for_timeout(300)
    _click(pg, 3)                         # Gamma, on click 3
    _card(pg, 1)
    assert not pg.evaluate("document.getElementById('story-in').disabled")
    pg.click("#story-in")
    pg.wait_for_timeout(400)
    a = pg.evaluate(SLIDES + "[0].annots")
    assert a[3]["anim"]["order"] == a[1]["anim"]["order"]
    # now the picture leaves on what is click 2 (Beta's, by itself)
    _click(pg, 0)
    _card(pg, 2)
    pg.click("#story-out")
    pg.wait_for_timeout(400)
    a = pg.evaluate(SLIDES + "[0].annots")
    assert a[0]["out"] == a[2]["anim"]["order"]
    # and the stage at that stop does not have it
    assert pg.evaluate("""getComputedStyle(document.querySelector(
      '#deck-stage .annot-layer .an-item[data-idx="0"]')).display""") == "none"


def test_play_from_here_plays_over_the_slide_and_stops(open_deck):
    pg = open_deck(DECK)
    _story(pg)
    _card(pg, 1)
    pg.click("#story-play")
    pg.wait_for_function("""!!document.querySelector(
      '#story-strip .story-stop.playing[data-stop="1"]')""", timeout=3000)
    # the show's renderer: Alpha arriving with its fade, Beta not yet
    got = pg.evaluate("""(()=>{const o={};document.querySelectorAll(
      '#story-playing .an-text').forEach(e=>{o[e.textContent.trim()]=
      [e.classList.contains('an-prebuild'),
       e.classList.contains('an-anim-fade')];});return o;})()""")
    assert got["Alpha"] == [False, True] and got["Beta"][0] is True
    assert pg.evaluate("document.getElementById('story-play')"
                       ".textContent.trim()") == "Stop"
    shot = os.environ.get("JV_SHOT")
    if shot:
        pg.screenshot(path=shot)
    # Beta comes by itself: 1.1 s for the room is not its time -- 0.5 s
    # after Alpha's click is
    pg.wait_for_function("""!!document.querySelector(
      '#story-strip .story-stop.playing[data-stop="2"]')""", timeout=3000)
    # the stage underneath is untouched, still at click 1
    assert pg.evaluate("document.querySelector('#story-strip .story-stop.on')"
                       ".getAttribute('data-stop')") == "1"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert not pg.evaluate("!!document.getElementById('story-playing')")
    # from Start it runs to the end and puts itself away
    _card(pg, 0)
    pg.click("#story-play")
    pg.wait_for_selector("#story-playing")
    pg.wait_for_function("!document.getElementById('story-playing')",
                         timeout=9000)
    assert pg.evaluate("document.getElementById('story-play')"
                       ".textContent.trim()") == "Play from here"
