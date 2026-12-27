# ruff: noqa: F811
"""The scrolling page plays the show's clicks, in a browser.

The scrolling page plays a simplified version of the builds: no bullets,
focus effects or exits. A box built a sentence at a time arrives a sentence
at a time as its page comes into view, and an object set to leave leaves,
then the page stays as the show leaves it.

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
        {"k": "image", "x": 75, "y": 10, "w": 15, "h": 27, "src": SQUARE},
        {"k": "text", "x": 8, "y": 30, "w": 60,
         "text": "First point here. Second point here.",
         "anim": {"type": "fade", "order": 0, "by": "sent"}},
        {"k": "text", "x": 8, "y": 70, "w": 60, "text": "Leaves", "out": 1}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "text", "x": 8, "y": 30, "w": 60, "text": "Plain slide"}]},
]

SAMPLE = """()=>{
  const pg=document.querySelector('#deck-scroll .print-page');
  const parts=[...pg.querySelectorAll('.slide [data-part]')].map(e=>
    getComputedStyle(e).visibility!=='hidden'
    && !e.closest('.an-prebuild'));
  let leaves=false;
  pg.querySelectorAll('.slide .an-item').forEach(e=>{
    if(e.textContent.trim()==='Leaves')
      leaves=getComputedStyle(e).opacity!=='0';});
  return {parts:parts,leaves:leaves,frames:pg.dataset.frames||''};
}"""


def test_sentences_arrive_one_by_one_and_an_exit_leaves(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('pl-scroll').click()")
    pg.wait_for_selector("#deck-scroll .print-page")
    seen = []
    for _ in range(40):
        seen.append(pg.evaluate(SAMPLE))
        pg.wait_for_timeout(120)
    assert seen[0]["frames"] == "1", seen[0]
    shapes = [tuple(s["parts"]) for s in seen]
    # the first sentence on its own, at some moment, before the second
    assert (True, False) in shapes, shapes
    first_one = shapes.index((True, False))
    assert (True, True) in shapes[first_one:], shapes
    # "Leaves" was there at the start, and gone at the end
    assert seen[0]["leaves"] is True, seen[0]
    assert seen[-1]["leaves"] is False and shapes[-1] == (True, True), seen[-1]
    # the plain slide below is drawn whole, with nothing to play
    plain = pg.evaluate("""()=>{const p=document.querySelectorAll(
      '#deck-scroll .print-page')[1];return [p.dataset.frames||'',
      p.textContent.includes('Plain slide')];}""")
    assert plain == ["", True], plain


def test_a_page_plays_once(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('pl-scroll').click()")
    pg.wait_for_selector("#deck-scroll .print-page")
    pg.wait_for_timeout(4000)
    body = "document.querySelector('#deck-scroll .deck-scroll-body')"
    pg.evaluate(f"{body}.scrollTop=99999")
    pg.wait_for_timeout(500)
    pg.evaluate(f"{body}.scrollTop=0")
    pg.wait_for_timeout(300)
    got = pg.evaluate(SAMPLE)
    assert got["parts"] == [True, True] and got["leaves"] is False, got


def test_a_talk_with_every_slide_hidden_says_so(open_deck):
    pg = open_deck([dict(DECK[0], hide=1)])
    pg.evaluate("document.getElementById('pl-scroll').click()")
    pg.wait_for_timeout(600)
    said = pg.evaluate("""[...document.querySelectorAll(
      '#deck-toast,.doc-toast,.toast,[role=status]')].map(e=>e.innerText)
      .join(' ')""")
    assert "Every slide is hidden" in said
    assert not pg.evaluate("!!document.getElementById('deck-scroll')")
