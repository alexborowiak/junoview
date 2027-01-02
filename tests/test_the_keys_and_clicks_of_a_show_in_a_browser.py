"""The show's keys and clicks go to the talk, and its controls can be reached.

* a control worked with the mouse gives the keys back, in the show and in the
  presenter window, and the bar it is in folds again;
* a click beside the slide goes on as one on it does, and a click that puts a
  pop-up away does only that;
* a file picked in Open now is shown, and the list can be worked wherever it
  is docked.

Opt-in like every browser suite here (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium, need_browser

OUT = ("document.getElementById('deck').classList.contains('top-peek')")


@pytest.fixture(scope="module")
def browser():
    need_browser()
    with chromium() as b:
        yield b


def _deck(name="talk", **more):
    """Three slides with two clicks each."""
    return {"name": name, **more, "slides": [
        {"layout": "blank", "sid": f"s{n}", "annots": [
            {"k": "text", "x": 8, "y": 8, "w": 60, "text": f"{name} {n}"},
            *({"k": "rect", "x": 10 + 30 * i, "y": 30, "w": 20, "h": 20,
               "anim": {"type": "appear", "order": i}} for i in range(2))]}
        for n in (1, 2, 3)]}


def _at(pg):
    """(the slide's words, how many clicks of it have been made)"""
    return tuple(pg.evaluate("""()=>{
      const l=document.querySelector('#deck-stage .annot-layer');
      return [l.querySelector('.an-tx').innerText.trim(),
        l.querySelectorAll('.an-item:not(.an-prebuild)').length-1];}"""))


def _start(pg):
    pg.keyboard.press("F5")
    pg.wait_for_timeout(700)


def _bar(pg):
    pg.mouse.move(650, 3)
    pg.wait_for_timeout(400)


def _press(pg, key, wait=350):
    pg.keyboard.press(key)
    pg.wait_for_timeout(wait)
    return _at(pg)


def test_a_control_pressed_with_the_mouse_leaves_the_keys_to_the_talk(
        browser, tmp_path):
    talk = _deck()
    talk["slides"][1]["opt"] = 1
    with app(browser, tmp_path, [talk]) as pg:
        _start(pg)
        pg.click("#talkbtn")
        pg.click("#talk-laser")
        assert _press(pg, "Space") == ("talk 1", 1)
        assert pg.get_attribute("#talk-laser", "aria-pressed") == "true"
        # the bar folds once the pointer is away from it
        _bar(pg)
        pg.click("#deck-phone")
        pg.keyboard.press("Escape")
        pg.mouse.move(650, 500)
        pg.wait_for_timeout(800)
        assert pg.evaluate(OUT) is False
        assert _press(pg, "Enter") == ("talk 1", 2)
        assert pg.locator(".prm-pop").count() == 0
        # one reached with Tab keeps them, as anywhere
        pg.evaluate("document.getElementById('talkbtn').focus()")
        was = pg.is_visible("#talkpane")
        assert _press(pg, "Space") == ("talk 1", 2)
        assert pg.is_visible("#talkpane") is not was
        # and in the presenter window
        with pg.context.expect_page() as pi:
            pg.keyboard.press("n")
        w = pi.value
        w.wait_for_timeout(700)
        w.click("#jvp-pause")
        w.keyboard.press("Enter")
        w.wait_for_timeout(400)
        assert w.inner_text("#jvp-pause") == "Resume"
        assert _at(pg) == ("talk 2", 0)


def test_a_file_picked_in_the_talk_panel_has_the_arrows_next(
        browser, tmp_path):
    recs = [{"name": "Course", "kind": "binder", "slides": [],
             "members": [{"deck": "Week 1"}, {"deck": "Week 2"},
                         {"deck": "Week 3"}]},
            _deck("Week 1"), _deck("Week 2"), _deck("Week 3")]
    with app(browser, tmp_path, recs, name="Course") as pg:
        pg.evaluate("document.getElementById('pr-fall').click()")
        pg.wait_for_timeout(700)
        pg.click("#talkbtn")
        pg.click("#talk-part")
        pg.select_option("#talk-part", label="Week 2")
        pg.wait_for_timeout(600)
        assert _press(pg, "ArrowRight") == ("Week 2 1", 1)
        assert _press(pg, "PageDown") == ("Week 2 1", 2)


def test_a_click_beside_the_slide_goes_on(browser, tmp_path):
    with app(browser, tmp_path, [_deck(page="4x3")]) as pg:
        _start(pg)
        left = pg.evaluate("document.querySelector('#deck-stage .slide')"
                           ".getBoundingClientRect().left")
        assert left > 60

        def click(x):
            pg.mouse.click(x, 400)
            pg.wait_for_timeout(350)
            return _at(pg)

        assert click(20) == ("talk 1", 1)
        assert click(650) == ("talk 1", 2)
        # the press that puts a pop-up away is no step
        for x in (650, 20):
            _bar(pg)
            pg.click("#deck-phone")
            assert click(x) == ("talk 1", 2)
            assert pg.locator(".prm-pop").count() == 0
        # with the pen in hand it is the pen's, which has nothing there
        pg.click("#talkbtn")
        pg.click("#talk-pen")
        assert click(20) == ("talk 1", 2)


def _open_now(pg):
    _bar(pg)
    pg.click("#deck-pres-open")
    pg.wait_for_timeout(300)


def _pick(pg, name):
    pg.click(f"#deck-pres-list .deck-pres-row-name:text-is('{name}')")
    pg.wait_for_timeout(700)
    return _at(pg)


def _two(browser, tmp_path):
    """``One`` and ``Two`` open, and ``One`` on screen"""
    return app(browser, tmp_path, [_deck("One"), _deck("Two")], name="Two")


def test_a_file_picked_in_open_now_is_shown(browser, tmp_path):
    with _two(browser, tmp_path) as pg:
        pg.evaluate("SemApp.deckChoose('One')")
        pg.wait_for_timeout(700)
        _start(pg)
        pg.keyboard.press("3")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(500)
        assert _at(pg) == ("One 3", 0)
        _open_now(pg)
        assert _pick(pg, "Two") == ("Two 1", 0)
        assert pg.is_hidden("#deck-pres-drawer")
        assert _press(pg, "ArrowRight") == ("Two 1", 1)
        # and back where this show left it
        _open_now(pg)
        assert _pick(pg, "One") == ("One 3", 0)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(600)
        assert pg.evaluate("document.getElementById('deck')"
                           ".classList.contains('editing')")


ROOM = """()=>{const q=s=>{const e=document.querySelector(s),
    r=e.getBoundingClientRect();return r.width?r:null;};
  const d=q('#deck-pres-drawer'),s=q('#deck-stage .slide'),
    x=q('#deck-pres-close');
  const at=x&&document.elementFromPoint(x.x+x.width/2,x.y+x.height/2);
  return {list:d&&[d.left,d.top,d.right,d.bottom].map(Math.round),
    slide:[s.left,s.top,s.right,s.bottom].map(Math.round),
    shut:!!at&&!!at.closest('#deck-pres-close')};}"""


@pytest.mark.parametrize("dock", ["Left rail", "Top strip"])
def test_open_now_docked_can_be_worked(browser, tmp_path, dock):
    with _two(browser, tmp_path) as pg:
        pg.evaluate("SemApp.deckChoose('One')")
        pg.wait_for_timeout(700)
        _start(pg)
        whole = pg.evaluate(ROOM)["slide"]
        _open_now(pg)
        pg.click("#deck-pres-dock")
        pg.get_by_role("button", name=dock).first.click()
        pg.mouse.move(650, 600)
        pg.wait_for_timeout(800)

        def clear(shut=True):
            """the list, which the slide keeps out of; can it be shut?"""
            now = pg.evaluate(ROOM)
            assert now["shut"] is shut
            at, box = now["list"], now["slide"]
            assert box[0] >= at[2] - 1 or box[1] >= at[3] - 1, now
            return at

        rest = clear()
        # picking a file leaves it there, and a press on the slide too
        assert _pick(pg, "Two") == ("Two 1", 0)
        pg.mouse.click(800, 500)
        pg.wait_for_timeout(300)
        assert _at(pg) == ("Two 1", 1)
        assert clear() == rest
        # kept out, the Controls bar has the row above it
        _bar(pg)
        pg.evaluate("document.getElementById('deck-top-handle').click()")
        pg.mouse.move(800, 600)
        pg.wait_for_timeout(700)
        assert clear()[1] > 40
        # shut from its button it gives its room back, and is there again
        pg.click("#deck-pres-open")
        pg.wait_for_timeout(300)
        now = pg.evaluate(ROOM)
        assert now["list"] is None and now["slide"] == whole
        pg.click("#deck-pres-open")
        pg.wait_for_timeout(300)
        clear()
        pg.click("#deck-pres-close")
        pg.click("#deck-top-fold")
        pg.wait_for_timeout(500)
        now = pg.evaluate(ROOM)
        assert now["list"] is None and now["slide"] == whole
