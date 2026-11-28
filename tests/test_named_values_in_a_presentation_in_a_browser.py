# ruff: noqa: F811
"""Named values in a presentation: the same pane, opened from References.
A value is made, the places its words are written become it, and what it
says changes on every slide at once; a text box being typed in takes Put
here.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    open_deck,
)

NAME = "{" * 2 + "n_ships" + "}" * 2
DECK = [{"layout": "blank", "sid": "s0", "annots": [
            {"k": "text", "x": 8, "y": 10, "w": 60, "size": 3,
             "text": "We sampled 42 ships in 2019."},
            # (the fixture waits for a picture to be on the slide)
            {"k": "image", "x": 76, "y": 66, "w": 10, "h": 17.78,
             "src": SQUARE}]},
        {"layout": "blank", "sid": "s1", "annots": [
            {"k": "text", "x": 8, "y": 10, "w": 60, "size": 3,
             "text": "All 42 came back, of 142 that sailed."}]}]

TEXTS = """() => SemApp.deckPres().slides.map(s=>s.annots[0].text)"""
DRAWN = """() => [...document.querySelectorAll(
  '.annot-layer .an-item.an-text .an-tx')].map(e=>e.textContent)[0]"""
CARDS = """() => [...document.querySelectorAll('#valpane-body .val-card')]
  .map(c=>[c.querySelector('.val-name').textContent,
    c.querySelector('.val-say').value,
    c.querySelector('.val-uses').textContent])"""


def _open_values(pg):
    pg.evaluate("document.querySelector('.rbn-tabs [data-tab=lbrefs]').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('lb-vals').click()")
    pg.wait_for_function("!document.getElementById('valpane').hidden",
                         timeout=5000)
    pg.wait_for_timeout(300)


def test_a_value_is_made_used_and_changed_on_every_slide(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _open_values(pg)
    pg.fill(".val-new-n", "n ships")
    pg.fill(".val-new-v", "42")
    pg.click(".val-add")
    pg.wait_for_timeout(600)
    assert pg.evaluate(CARDS) == [["n_ships", "42", "not used yet"]]
    # the two places 42 is written as a number of its own are offered
    toast = "document.getElementById('deck-toast')"
    assert pg.evaluate(toast + ".firstChild.nodeValue.trim()") \
        == "“42” is written in 2 other places"
    pg.click("#deck-toast button")
    pg.wait_for_timeout(800)
    assert pg.evaluate(TEXTS) == [
        "We sampled " + NAME + " ships in 2019.",
        "All " + NAME + " came back, of 142 that sailed."]
    assert pg.evaluate(CARDS) == [["n_ships", "42", "2 places"]]
    # the slide says what the value says, and says the new words at once
    assert pg.evaluate(DRAWN) == "We sampled 42 ships in 2019."
    pg.fill(".val-say", "57")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(800)
    assert pg.evaluate(DRAWN) == "We sampled 57 ships in 2019."
    assert pg.evaluate(TEXTS)[0] == "We sampled " + NAME + " ships in 2019."
    # the second slide too, when it is the one on screen
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(600)
    assert pg.evaluate(DRAWN) == "All 57 came back, of 142 that sailed."
    # Remove leaves the words on both slides
    pg.click(".val-rm")
    pg.wait_for_timeout(800)
    assert pg.evaluate(TEXTS) == ["We sampled 57 ships in 2019.",
                                  "All 57 came back, of 142 that sailed."]
    assert pg.evaluate(CARDS) == []


def test_put_here_goes_into_the_text_box_being_typed_in(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _open_values(pg)
    pg.fill(".val-new-n", "site")
    pg.fill(".val-new-v", "Leeds")
    pg.click(".val-add")
    pg.wait_for_timeout(500)
    # with no box being typed in, Put here says what to do
    pg.click(".val-put")
    pg.wait_for_timeout(300)
    assert "text box first" in pg.evaluate(
        "document.getElementById('deck-toast').textContent")
    # a box opened for typing, the caret at its end
    xy = pg.evaluate("""() => {const r=document.querySelector(
      '.annot-layer .an-item.an-text').getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2];}""")
    pg.mouse.dblclick(*xy)
    pg.wait_for_timeout(500)
    pg.keyboard.press("Control+End")
    pg.keyboard.type(" At ", delay=0)
    pg.click(".val-put")
    pg.wait_for_timeout(300)
    pg.keyboard.type(".", delay=0)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(700)
    site = "{" * 2 + "site" + "}" * 2
    assert pg.evaluate(TEXTS)[0] == "We sampled 42 ships in 2019. At " + site \
        + "."
    assert pg.evaluate(DRAWN) == "We sampled 42 ships in 2019. At Leeds."
