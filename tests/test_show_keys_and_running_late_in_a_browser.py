# ruff: noqa: F811
"""Running late in the Talk panel, the show's keys on ?, and Home/End, in a
browser.

Running late is in the Talk panel as well as the folded top bar; the show's
single-letter keys are listed under "?"; Home and End go to the first and
last slide. The presenter window answers the letters too, also after a slide
was found in it, and Escape there ends the show. Skipping the animations (A)
leaves a flip book and a chart where they are, and A again the whole slide.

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


def _clicks(*slides):
    """slides of boxes that come a click at a time"""
    return [{"layout": "blank", "sid": f"s{n}", "annots": [
        {"k": "image", "x": 88, "y": 80, "w": 6, "h": 10, "src": SQUARE},
        *({"k": "text", "x": 5, "y": 10 + 9 * i, "w": 40, "text": w,
           "anim": {"type": "appear", "order": i}} if w[0] != "-" else
          {"k": "text", "x": 5, "y": 10 + 9 * i, "w": 40, "text": w[1:]}
          for i, w in enumerate(words)), *more]}
        for n, (words, more) in enumerate(slides)]


THERE = """()=>[...document.querySelectorAll('#deck-stage .an-text')]
  .filter(e=>{const c=getComputedStyle(e);return c.visibility!=='hidden'
    &&+c.opacity>.5;}).map(e=>e.textContent.trim()).join(' ')"""


def test_the_presenter_window_answers_the_shows_keys(open_deck):
    pg = open_deck(_clicks((["-One", "a1", "a2"], []), (["-Two"], []),
                           (["-Three", "c1", "c2"], [])))
    start(pg)
    with pg.context.expect_page() as pi:
        pg.keyboard.press("n")
    w = pi.value
    w.wait_for_timeout(700)

    def press(*keys):
        for k in keys:
            w.keyboard.press(k)
        w.wait_for_timeout(450)
        return pg.evaluate(THERE)

    # a slide found by its words: the next key is the show's
    w.click("#jvp-find")
    w.keyboard.type("thr")
    assert press("Enter") == "Three"
    assert press("ArrowRight") == "Three c1"
    # / looks again, Escape leaves it, and the show goes on from there
    press("/")
    assert w.evaluate("document.activeElement.id") == "jvp-find"
    press("Escape")
    assert press(" ") == "Three c1 c2"
    press("Home")
    assert press("ArrowRight") == "One a1"
    assert press("a") == "One a1 a2"
    assert press("a") == "One a1"
    # Escape takes the black screen away first, and then ends the show
    press("b")
    assert pg.locator(".jv-black").count() == 1
    press("Escape")
    assert pg.locator(".jv-black").count() == 0 and not w.is_closed()
    w.keyboard.press("Escape")
    pg.wait_for_selector(".deck.editing")


def test_running_late_from_the_presenter_windows_keys(open_deck):
    pg = open_deck(DECK)
    start(pg)
    with pg.context.expect_page() as pi:
        pg.keyboard.press("n")
    w = pi.value
    w.wait_for_timeout(700)
    w.keyboard.press("l")
    w.wait_for_timeout(300)
    assert w.inner_text("#jvp-late") == "Running late: on"
    w.keyboard.press("ArrowRight")
    w.wait_for_timeout(450)
    assert "Three" in pg.evaluate(WORDS)


def test_animations_off_keep_the_page_and_on_again_the_place(open_deck):
    def pages(**more):
        return {"k": "flip", "x": 50, "y": 20, "w": 30, "h": 40, "fid": "f",
                "frames": [{"src": SQUARE}] * 3, **more}
    bars = {"k": "chart", "x": 50, "y": 20, "w": 40, "h": 50, "ct": "bar",
            "cats": ["p", "q"], "series": [{"name": "A", "ys": [1, 2]}],
            "states": [{"cats": ["rr", "ss"]}]}
    points = {"k": "text", "x": 5, "y": 50, "w": 30, "text": "x\ny\nz",
              "anim": {"type": "appear", "order": 0, "by": "para",
                       "sync": "f"}}
    pg = open_deck(_clicks(
        (["-One", "a1", "a2"], [pages(anim={"type": "appear", "order": 1})]),
        (["-Two", "b1"], [bars]), (["-Three"], [pages(), points])))
    page = ("()=>document.querySelector('#deck-stage .an-flipn')"
            ".textContent")

    def press(*keys):
        for k in keys:
            pg.keyboard.press(k)
            pg.wait_for_timeout(500)
        return pg.evaluate(THERE)

    start(pg)
    assert press("ArrowRight", "ArrowRight") == "One a1"
    assert pg.evaluate(page) == "2 / 3"
    assert press("a") == "One a1 a2"
    assert pg.evaluate(page) == "2 / 3"
    assert press("a") == "One a1"
    assert pg.evaluate(page) == "2 / 3"
    # a chart that has turned into its next one stays turned
    cats = ("()=>document.querySelector('#deck-stage .an-chart')"
            ".textContent.includes('rr')")
    press("2", "Enter", "ArrowRight", "ArrowRight")
    assert pg.evaluate(cats) is True
    press("a")
    assert pg.evaluate(cats) is True
    # a book that turns with the bullets is turned by hand
    press("3", "Enter")
    assert pg.evaluate(page) == "1 / 3"
    press("ArrowRight", "ArrowRight")
    assert pg.evaluate(page) == "3 / 3"
