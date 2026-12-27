# ruff: noqa: F811
"""A press that plays motion plays the motion in full, in a browser.

On a computer that asks for reduced motion: Animation > Preview plays an
entrance and a movement, Play from here plays a slide's clicks with their
entrances, Animate slides plays its preview, and a slide with a movement
on it stays still until it is asked to play.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "text", "x": 8, "y": 8, "w": 40, "text": "Arrives",
     "anim": {"type": "rise", "order": 0, "dur": 3}},
    {"k": "text", "x": 8, "y": 40, "w": 40, "text": "Wobbles",
     "motion": "wobble"},
    {"k": "text", "x": 8, "y": 70, "w": 40, "text": "Typed out, word by word",
     "anim": {"type": "type", "order": 1}},
    {"k": "image", "x": 75, "y": 10, "w": 10, "h": 17, "src": SQUARE}]}]

NAME = ("(i=>getComputedStyle(document.querySelector('.annot-layer "
        ".an-item[data-idx=\"'+i+'\"]')).animationName)")


def _click(pg, i):
    xy = pg.evaluate(
        "(i=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+14,r.y+10]})", i)
    pg.mouse.click(*xy)
    pg.wait_for_timeout(350)


def _tab(pg, name):
    pg.evaluate(f"document.querySelector('.rbn-tab[data-tab={name}]').click()")
    pg.wait_for_timeout(300)


def _ready(open_deck):
    pg = open_deck(DECK)
    pg.emulate_media(reduced_motion="reduce")
    pg.wait_for_timeout(200)
    assert pg.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
    return pg


def test_preview_plays_an_entrance_and_stops(open_deck):
    pg = _ready(open_deck)
    _click(pg, 0)
    _tab(pg, "animation")
    assert pg.evaluate(NAME, 0) == "none"
    pg.evaluate("document.getElementById('anim-preview').click()")
    # over the slide, as the show plays it
    there = """(()=>{const e=document.querySelector(
      '#story-playing .an-item[data-idx="0"]'),a=e&&e.getAnimations()[0];
      return a?[a.animationName,a.playState,a.effect.getTiming().duration]
        :null})()"""
    pg.wait_for_function(there)
    # at its own length, and part of the way there
    assert pg.evaluate(there) == ["anIn-rise", "running", 3000]
    pg.wait_for_function("!document.getElementById('story-playing')",
                         timeout=8000)
    assert pg.evaluate(NAME, 0) == "none"
    assert not pg.evaluate("!!document.querySelector('.an-pv')")


def test_preview_plays_a_movement_and_nothing_moves_unasked(open_deck):
    pg = _ready(open_deck)
    assert pg.evaluate(NAME, 1) == "none"
    _click(pg, 1)
    _tab(pg, "animation")
    pg.evaluate("document.getElementById('anim-preview').click()")
    pg.wait_for_timeout(250)
    assert pg.evaluate(NAME, 1) not in ("none", "")
    pg.wait_for_timeout(2600)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate(NAME, 1) == "none"


def test_play_from_here_plays_the_entrances(open_deck):
    pg = _ready(open_deck)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=animation]').click()")
    pg.wait_for_timeout(200)
    pg.evaluate("(document.getElementById('anim-story')"
                "||document.querySelector('[data-pane=story]')).click()")
    pg.wait_for_timeout(600)
    pg.evaluate("document.getElementById('story-play').click()")
    seen = set()
    for _ in range(14):
        pg.wait_for_timeout(200)
        seen |= set(pg.evaluate(
            "[...document.querySelectorAll('#story-playing .an-item')]"
            ".map(e=>getComputedStyle(e).animationName)"))
    assert "anIn-rise" in seen, seen
    pg.keyboard.press("Escape")


def test_apply_to_slides_plays_its_preview(open_deck):
    pg = _ready(open_deck)
    _tab(pg, "animation")
    pg.evaluate("[...document.querySelectorAll('#edit-tools button')].find("
                r"b=>b.textContent.replace(/\s+/g,' ').trim()"
                "==='Animate slides').click()")
    pg.wait_for_function("!document.getElementById('anr-dlg').hidden")
    pg.wait_for_timeout(500)
    pg.evaluate("document.getElementById('anr-play').click()")
    seen = set()
    for _ in range(8):
        pg.wait_for_timeout(200)
        seen |= set(pg.evaluate(
            "[...document.querySelectorAll('#anr-pv *')]"
            ".map(e=>getComputedStyle(e).animationName)"))
    assert any(x.startswith("anIn-") for x in seen), seen
