# ruff: noqa: F811
"""Words and letters flow in on one click, in a browser.

Driven: a box set to Word by word arrives on its click a word at a time,
by itself, each word with its own delay and the box's own effect; Letter by
letter does the same with letters; the next build After previous waits for
the last word; reduced motion keeps the words coming one at a time and only
drops the movement; the ribbon's Words flow in tiles set it and the Gap
field changes it.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import os
import time

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _click,
    open_deck,
)

DECK = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 80, "y": 70, "w": 10, "h": 17, "src": SQUARE},
        {"k": "text", "x": 8, "y": 10, "w": 70,
         "text": "One two three four five",
         "anim": {"type": "rise", "order": 0, "casc": "word", "gap": 0.2}},
        {"k": "text", "x": 8, "y": 40, "w": 70, "text": "Then this",
         "anim": {"type": "fade", "order": 1, "after": 0.3}},
        {"k": "text", "x": 8, "y": 60, "w": 60, "text": "Plain box"}]},
]

SLIDES = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides")

# the opacity of each flowing word on the show's stage, in order
WORDS = """(()=>Array.from(document.querySelectorAll(
  '#deck .deck-stage .an-fl')).map(e=>+getComputedStyle(e).opacity))()"""
THEN = """(()=>{const e=Array.from(document.querySelectorAll(
  '#deck .deck-stage .an-text')).find(x=>/Then this/.test(x.textContent));
  return !!e&&!e.classList.contains('an-prebuild');})()"""


def _show(pg):
    pg.evaluate("SemApp.deckGo(0)")
    pg.keyboard.press("F5")
    pg.wait_for_function("!!document.querySelector('#deck .deck-stage "
                         ".annot-layer')", timeout=8000)
    pg.wait_for_timeout(400)


def test_a_box_flows_in_word_by_word_on_one_click(open_deck):
    pg = open_deck(DECK)
    _show(pg)
    assert pg.evaluate(WORDS) == []          # nothing flows before the click
    t0 = time.monotonic()
    pg.keyboard.press("ArrowRight")
    pg.wait_for_function("document.querySelectorAll('#deck .deck-stage "
                         ".an-fl-w').length===5", timeout=4000)
    # five words, each its own delay, each the box's own Float up
    got = pg.evaluate("""Array.from(document.querySelectorAll(
      '#deck .deck-stage .an-fl-w')).map(e=>[e.textContent,
      e.style.animationDelay,e.classList.contains('an-fl-rise')])""")
    assert [g[0] for g in got] == ["One", "two", "three", "four", "five"]
    assert [g[1] for g in got] == ["0s", "0.2s", "0.4s", "0.6s", "0.8s"]
    assert all(g[2] for g in got)
    # a moment in, the first word is up and the last is not yet
    pg.wait_for_timeout(150)
    early = pg.evaluate(WORDS)
    assert early[-1] == 0 and early[0] > 0
    # the box itself carries no entrance of its own -- its words do
    assert pg.evaluate("""(()=>{const e=Array.from(document.querySelectorAll(
      '#deck .deck-stage .an-text')).find(x=>/One two/.test(x.textContent));
      return [e.classList.contains('an-anim-rise'),
              e.classList.contains('an-flowing')];})()""") == [False, True]
    # After previous counts from the last word: 0.8 s of flow + 0.3 s
    pg.wait_for_function(THEN, timeout=5000)
    took = time.monotonic() - t0
    assert took > 0.95, took
    pg.wait_for_timeout(700)
    assert all(o == 1 for o in pg.evaluate(WORDS))
    # the plain box was never cut into words
    assert pg.evaluate("""Array.from(document.querySelectorAll(
      '#deck .deck-stage .an-text')).find(x=>/Plain box/.test(x.textContent))
      .querySelectorAll('.an-fl').length""") == 0


def test_letters_flow_and_reduced_motion_keeps_the_timing(open_deck):
    deck = [dict(DECK[0])]
    deck[0]["annots"] = [dict(a) for a in DECK[0]["annots"]]
    deck[0]["annots"][1]["anim"] = {"type": "rise", "order": 0,
                                    "casc": "letter", "gap": 0.05}
    pg = open_deck(deck)
    pg.emulate_media(reduced_motion="reduce")
    assert pg.evaluate(
        "matchMedia('(prefers-reduced-motion: reduce)').matches")
    _show(pg)
    pg.keyboard.press("ArrowRight")
    pg.wait_for_function("document.querySelectorAll('#deck .deck-stage "
                         ".an-fl-l').length>0", timeout=4000)
    n = pg.evaluate("document.querySelectorAll('#deck .deck-stage "
                    ".an-fl-l').length")
    assert n == len("Onetwothreefourfive")   # letters, never the spaces
    # a letter is a box, so that it can turn and grow, inside a word that
    # never breaks; under reduced motion each one fades -- the movement
    # goes, the one-at-a-time stays
    info = pg.evaluate("""(()=>{const l=Array.from(document.querySelectorAll(
      '#deck .deck-stage .an-fl-l'));const c=getComputedStyle(l[3]);
      return [c.display+' '+getComputedStyle(l[3].parentNode).whiteSpace,
        c.animationName,l[18].style.animationDelay];})()""")
    assert info[0] == "inline-block nowrap"
    assert info[1] == "anIn-fade"
    assert info[2] == "0.9s"
    pg.wait_for_timeout(120)
    ops = pg.evaluate(WORDS)
    assert ops[0] > 0 and ops[-1] == 0


def test_the_ribbon_sets_it_and_the_gap(open_deck):
    pg = open_deck(DECK)
    # the formatting bar kept open would lie over the box above
    pg.evaluate("localStorage.removeItem('jv-mini-pin')")
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=\"animation\"]')"
                "&&document.querySelector('.rbn-tab[data-tab=\"animation\"]')"
                ".click()")
    _click(pg, 3)                          # the plain box, no entrance
    assert pg.evaluate("document.getElementById('anim-casc-group').hidden")
    _click(pg, 2)                          # Then this: a fade
    assert not pg.evaluate(
        "document.getElementById('anim-casc-group').hidden")
    assert pg.evaluate("document.getElementById('anim-casc-none')"
                       ".getAttribute('aria-pressed')") == "true"
    assert pg.evaluate("document.getElementById('anim-gapcell').hidden")
    pg.evaluate("document.getElementById('anim-casc-letter').click()")
    pg.wait_for_timeout(300)
    a = pg.evaluate(SLIDES + "[0].annots[2].anim")
    assert a["casc"] == "letter" and "gap" not in a
    assert not pg.evaluate("document.getElementById('anim-gapcell').hidden")
    assert pg.evaluate("document.getElementById('anim-gap').value") == "0.04"
    assert pg.evaluate("document.getElementById('anim-gapsay')"
                       ".textContent") == "8 letters, 0.3 s"
    pg.evaluate("""(()=>{const g=document.getElementById('anim-gap');
      g.value='0.1';g.dispatchEvent(new Event('change'));})()""")
    pg.wait_for_timeout(300)
    assert pg.evaluate(SLIDES + "[0].annots[2].anim.gap") == 0.1
    pg.evaluate("document.getElementById('anim-casc-word').click()")
    pg.wait_for_timeout(300)
    a = pg.evaluate(SLIDES + "[0].annots[2].anim")
    assert a["casc"] == "word" and "gap" not in a   # a word's own gap
    pg.evaluate("document.getElementById('anim-casc-none').click()")
    pg.wait_for_timeout(300)
    assert "casc" not in pg.evaluate(SLIDES + "[0].annots[2].anim")
    # a box with no entrance yet is given one: the flow is how it arrives
    _click(pg, 3)
    pg.evaluate("document.querySelector('[data-effect=\"fade\"]').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('anim-casc-word').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate(SLIDES + "[0].annots[3].anim.casc") == "word"
    shot = os.environ.get("JV_SHOT")
    if shot:
        pg.evaluate("document.getElementById('anim-timing-group')"
                    ".querySelector('.rbn-fold-btn,.rbn-door,button')"
                    "?.click()")
        pg.wait_for_timeout(400)
        pg.screenshot(path=shot)


def test_each_bullet_flows_in_on_its_own_click(open_deck):
    deck = [{"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 80, "y": 70, "w": 10, "h": 17, "src": SQUARE},
        {"k": "text", "x": 8, "y": 10, "w": 70,
         "text": "Alpha beta\nGamma delta epsilon",
         "anim": {"type": "fade", "order": 0, "by": "para",
                  "casc": "word"}}]}]
    pg = open_deck(deck)
    _show(pg)
    pg.keyboard.press("ArrowRight")
    pg.wait_for_function("document.querySelectorAll('#deck .deck-stage "
                         ".an-fl-w').length===2", timeout=4000)
    assert pg.evaluate("""Array.from(document.querySelectorAll(
      '#deck .deck-stage .an-fl-w')).map(e=>e.textContent)""") == [
        "Alpha", "beta"]
    pg.wait_for_timeout(700)
    pg.keyboard.press("ArrowRight")
    # the second bullet's three words flow, from a delay of their own
    pg.wait_for_function("""Array.from(document.querySelectorAll(
      '#deck .deck-stage .an-fl-w')).map(e=>e.textContent).join(' ')
      ==='Gamma delta epsilon'""", timeout=4000)
    assert pg.evaluate("""Array.from(document.querySelectorAll(
      '#deck .deck-stage .an-fl-w')).map(e=>e.style.animationDelay)""") == [
        "0s", "0.12s", "0.24s"]
