"""The show and the web page made of it, taken through by the same keys.

* Back takes back the last click with what came by itself after it
  (After previous), and a page left alone there stays as it is.
* With the screen black or white a step brings the slide back, as it was; a
  slide's number goes there, and shows it.
* Down and Up step while the slide is zoomed to one thing, End is the last
  slide as it starts, and a slide's number is its number in the file.

Opt-in like every browser suite here (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import contextlib

import pytest

from app_browser_helpers import app, chromium, need_browser

# what can be seen of each, by name: the slide's objects that are there
SEEN = """root=>[...document.querySelectorAll(root+' .an-item')].filter(e=>{
    const c=getComputedStyle(e);
    return c.visibility!=='hidden'&&+c.opacity>.5&&e.getClientRects().length;
  }).map(e=>e.textContent.trim()).filter(Boolean).sort().join(' ')"""
SHOW, PAGE = "#deck-stage .annot-layer", "#jv-show"


@pytest.fixture(scope="module")
def browser():
    need_browser()
    with chromium() as b:
        yield b


def _word(text, x, y=30, **more):
    return {"k": "text", "x": x, "y": y, "w": 14, "text": text, "oid": text,
            **more}


def _in(order, **more):
    return {"type": "appear", "order": order, **more}


def _deck(*slides):
    return [{"name": "talk", "slides": [
        {"layout": "blank", "sid": f"s{i}", **more, "annots": annots}
        for i, (annots, more) in enumerate(slides)]}]


@contextlib.contextmanager
def _both(browser, tmp_path, deck):
    """The show, and the web page of it on its own, each at its start: two
    ``press(key) -> what is there then``."""
    with app(browser, tmp_path, deck) as pg:
        with pg.expect_download(timeout=60000) as dl:
            pg.evaluate("document.getElementById('mi-html').click()")
        f = tmp_path / "talk.html"
        dl.value.save_as(f)
        pg.keyboard.press("F5")
        pg.wait_for_timeout(700)
        ctx = browser.new_context(viewport={"width": 960, "height": 600})
        ctx.route(lambda u: not u.startswith(("file:", "data:", "blob:")),
                  lambda r: r.abort())
        ep = ctx.new_page()
        errs: list = []
        ep.on("pageerror", lambda e: errs.append(str(e)))
        ep.goto(f.as_uri())
        ep.wait_for_selector("#jv-present")
        ep.keyboard.press("F5")
        ep.wait_for_selector("#jv-show .an-item")

        def by(page, root):
            def press(key, wait=350):
                page.keyboard.press(key)
                page.wait_for_timeout(wait)
                return page.evaluate(SEEN, root)
            press.page = page
            return press
        try:
            yield by(pg, SHOW), by(ep, PAGE)
            assert errs == [], errs
        finally:
            ctx.close()


def test_back_takes_back_a_click_with_what_came_after_it(browser, tmp_path):
    deck = _deck(
        ([_word("Start", 5)], {}),
        # B and C come by themselves after A; D waits for a click
        ([_word("A", 5, anim=_in(0)),
          _word("B", 25, anim=_in(1, after=0.3)),
          _word("C", 45, anim=_in(2, after=0.3)),
          _word("D", 65, anim=_in(3))], {}),
        # nothing here waits for a click
        ([_word("E", 5), _word("F", 25, anim=_in(0, after=0.3))], {}))
    with _both(browser, tmp_path, deck) as steps:
        for press in steps:
            assert press("ArrowRight") == ""
            assert press("ArrowRight", 1500) == "A B C"
            assert press("ArrowRight") == "A B C D"
            assert press("ArrowRight", 1000) == "E F"
            # the slide before, as it ended; then a click at a time, and
            # nothing that was taken back comes again by itself
            assert press("ArrowLeft", 900) == "A B C D"
            assert press("ArrowLeft", 900) == "A B C"
            assert press("ArrowLeft", 900) == ""
            assert press("ArrowLeft", 900) == "Start"
            assert press("ArrowLeft") == "Start"
            # and on again
            assert press("ArrowRight") == ""
            assert press("ArrowRight", 1500) == "A B C"


def test_a_step_brings_back_a_black_screen(browser, tmp_path):
    deck = _deck(([_word("Zero", 5), _word("A", 25, anim=_in(0)),
                   _word("B", 45, anim=_in(1)), _word("C", 65, anim=_in(2))],
                  {}), ([_word("End", 5)], {}))
    with _both(browser, tmp_path, deck) as steps:
        for press, cover in zip(steps, (".jv-black", ".jv-cover"),
                                strict=True):
            there = "q=>document.querySelectorAll(q).length"
            assert press("ArrowRight") == "A Zero"
            for black, step in (("b", "ArrowRight"), ("w", "ArrowLeft"),
                                ("b", " ")):
                press(black)
                assert press.page.evaluate(there, cover) == 1
                assert press(step) == "A Zero"
                assert press.page.evaluate(there, cover) == 0
            assert press("ArrowRight") == "A B Zero"
            press("b")
            press("2")
            assert press("Enter") == "End"
            assert press.page.evaluate(there, cover) == 0


def test_down_end_and_a_number_go_to_the_same_place(browser, tmp_path):
    deck = _deck(
        ([_word("Zero", 5, focus={"at": 0, "fx": "zoom", "dur": 0.2}),
          _word("A", 45, anim=_in(1))], {}),
        ([_word("Hidden", 5)], {"hide": 1}),
        ([_word("Three", 5)], {}),
        ([_word("Four", 5), _word("B", 25, anim=_in(0))], {}))
    with _both(browser, tmp_path, deck) as steps:
        for press in steps:
            assert press("ArrowDown", 600) == "Zero"
            assert press("ArrowDown", 600) == "A Zero"
            assert press("ArrowUp", 600) == "Zero"
            assert press("End") == "Four"
            assert press("ArrowRight") == "B Four"
            press("3")
            assert press("Enter") == "Three"
            press("4")
            assert press("Enter") == "Four"
