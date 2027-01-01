"""A clip in the show, and in a presentation saved as an HTML page.

In a page a clip is there once, however many clicks show it, and plays: on
the page, and in the page's own show, where a press on it is the clip's and
not the next click. It keeps its trimmed start and end, starts by itself
where it is set to, goes on over a click, and stops as it leaves.

In the app's show one that starts by itself does so on the click it arrives
on, also with its start trimmed, and one at its trimmed end rests there. A
finger drawn along a clip's controls winds it and is no swipe, and a tap
straight after a swipe is a click.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import wave

import pytest

from app_browser_helpers import app, chromium
from test_exported_page_can_be_presented_in_a_browser import (
    BAR,
    NUM,
    _press,
    _swipe,
)


def _clip(secs: float = 4) -> str:
    """Quiet sound, which a <video> plays as it does a film."""
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(4000)
        w.writeframes(bytes([128, 129]) * int(2000 * secs))
    return "data:audio/wav;base64," + base64.b64encode(out.getvalue()).decode()


CLIP = _clip()
FADE = {"type": "fade", "order": 0}


def _talk(*slides, first=True) -> list:
    """A talk of a slide of words with a click, and then ``slides``."""
    words = [{"layout": "blank", "annots": [
        {"k": "text", "x": 5, "y": 80, "w": 40, "text": "One", "anim": FADE}]}]
    return [{"name": "talk", "media": {
        "med:x": {"src": CLIP, "mime": "audio/wav", "name": "clip.wav"}},
        "slides": (words if first else [])
        + [{"layout": "blank", "annots": list(a)} for a in slides]}]


def _v(**more) -> dict:
    return {"k": "video", "x": 20, "y": 20, "w": 40, "h": 40,
            "vkey": "med:x", "dur": 4, **more}


def _word(text: str, order: int) -> dict:
    return {"k": "text", "x": 5, "y": 80, "w": 40, "text": text,
            "anim": {"type": "fade", "order": order}}


# the clip in the page's show, in the app's, and on the page itself
SHOW = "document.querySelector('#jv-show .an-mediael')"
STAGE = "document.querySelector('#deck-stage .an-mediael')"
PAGE = "document.querySelector('#print-root>.print-page .an-mediael')"


def _at(pg, el: str, x: float = 0.5, y: float = 0.5) -> list:
    return pg.evaluate(f"(r=>[r.x+r.width*{x},r.y+r.height*{y}])("
                       f"{el}.getBoundingClientRect())")


def _play(pg, el: str) -> None:
    """Its play button, at the left of its controls."""
    pg.mouse.click(*pg.evaluate(f"""(v=>{{const r=v.getBoundingClientRect(),
      k=r.height/v.offsetHeight;return [r.left+26*k,r.bottom-26*k];}})({el})"""))


def _is(pg, el: str) -> list:
    """Is it playing, and where."""
    return pg.evaluate(f"[!{el}.paused,{el}.currentTime]")


@pytest.fixture(scope="module")
def chrome():
    with chromium() as b:
        yield b


def _saved(chrome, tmp_path, deck, **kw):
    """The page the app saves ``deck`` as, open by itself: page, its text."""
    out = tmp_path / "talk.html"
    with app(chrome, tmp_path, deck) as pg:
        with pg.expect_download() as dl:
            pg.evaluate("document.getElementById('mi-html').click()")
        dl.value.save_as(str(out))
    ctx = chrome.new_context(**{"viewport": {"width": 1000, "height": 700},
                                **kw})
    page = ctx.new_page()
    page.goto(out.as_uri())
    page.wait_for_timeout(500)
    return page, out.read_text(encoding="utf-8")


def test_a_clip_plays_on_the_page_and_in_its_show(chrome, tmp_path):
    p, html = _saved(chrome, tmp_path, _talk(
        [_v(trim={"s": 1, "e": 2}), _word("After", 0)]))
    # once for the page and all the frames, before the deck's own data
    assert html[:html.index('id="junoview-data-2"')].count(CLIP) == 1
    assert p.evaluate("[...document.querySelectorAll('.an-mediael')]"
                      ".map(v=>v.readyState>0)") == [True] * 3
    # on the page it starts at its trimmed start and stops at its end
    p.evaluate(PAGE + ".scrollIntoView({block:'center',"
                      "behavior:'instant'})")
    _play(p, PAGE)
    p.wait_for_function(f"!{PAGE}.paused&&{PAGE}.currentTime>1.1")
    p.wait_for_function(f"{PAGE}.paused")
    assert _is(p, PAGE) == [False, 2]
    # and the show stops one that is playing on the page
    p.evaluate(f"{PAGE}.play()&&0")
    p.wait_for_timeout(200)
    p.keyboard.press("F5")
    p.wait_for_selector("#jv-show")
    assert _is(p, PAGE)[0] is False
    for _ in range(2):
        p.keyboard.press("ArrowRight")
    p.wait_for_function(NUM + "==='2 / 2, click 0 of 1'")
    p.mouse.click(*_at(p, SHOW))
    p.wait_for_timeout(100)
    _play(p, SHOW)
    p.wait_for_function(f"!{SHOW}.paused&&{SHOW}.currentTime>1.2")
    assert p.evaluate(NUM) == "2 / 2, click 0 of 1"
    # over the next click it plays on from where it was
    p.keyboard.press("ArrowRight")
    p.wait_for_function(NUM + "==='2 / 2, click 1 of 1'")
    p.wait_for_function(f"!{SHOW}.paused&&{SHOW}.currentTime>1.2")
    p.wait_for_function(f"{SHOW}.paused")
    assert _is(p, SHOW) == [False, 2]
    p.context.close()


def test_a_clip_set_to_start_does_as_it_arrives_and_stops_as_it_leaves(
        chrome, tmp_path):
    p, _ = _saved(chrome, tmp_path, _talk(
        [_v(auto=1, mute=1, ctrl=0, loop=1, trim={"s": 1, "e": 1.5},
            anim=FADE, out=1)], first=False))
    assert _is(p, PAGE) == [False, 1]           # nothing plays on the page
    p.keyboard.press("F5")
    p.wait_for_selector("#jv-show")
    p.wait_for_timeout(300)
    # not there yet: not playing, and a press where it will be is a click
    assert _is(p, SHOW)[0] is False
    p.mouse.click(*_at(p, SHOW))
    p.wait_for_function(NUM + ".includes('click 1 of 2')")
    p.wait_for_function(f"!{SHOW}.paused&&{SHOW}.currentTime>1.1")
    assert p.evaluate(SHOW + ".muted")
    p.wait_for_timeout(900)                     # round and round
    on, t = _is(p, SHOW)
    assert on and 0.9 < t < 1.7
    # no controls: a press on it stops it, and another plays it
    p.mouse.click(*_at(p, SHOW))
    p.wait_for_function(f"{SHOW}.paused")
    p.mouse.click(*_at(p, SHOW))
    p.wait_for_function(f"!{SHOW}.paused")
    assert "click 1 of 2" in p.evaluate(NUM)
    p.keyboard.press("ArrowRight")
    p.wait_for_function(NUM + ".includes('click 2 of 2')")
    p.wait_for_timeout(400)
    assert _is(p, SHOW)[0] is False
    p.context.close()


def test_a_finger_on_a_clips_controls_winds_it(chrome, tmp_path):
    big = _v(x=0, y=0, w=100, h=100)
    p, _ = _saved(chrome, tmp_path, _talk([big], [big]),
                  has_touch=True, viewport={"width": 780, "height": 560})
    p.tap("#jv-present")
    p.wait_for_selector("#jv-show")
    # (full screen by then: a touch the change comes in the middle of has no
    # end, and the page is never told that the finger was lifted)
    p.wait_for_function("!!document.fullscreenElement")
    p.wait_for_timeout(400)
    for _ in range(2):
        p.keyboard.press("ArrowRight")
    p.wait_for_function(NUM + "==='2 / 3'")
    # a tap on it is its own, so Next is among the buttons
    p.touchscreen.tap(*_at(p, SHOW, 0.5, 0.4))
    p.wait_for_function(BAR + "==='Back,Next,End show'")
    assert p.evaluate(NUM) == "2 / 3"
    x, y = _at(p, SHOW, 0.5, 0.96)
    _swipe(p, x + 150, x - 150, y - 3)
    p.wait_for_timeout(300)
    assert p.evaluate(NUM) == "2 / 3"
    # over the picture a stroke is a step, and so is Next
    _swipe(p, x + 150, x - 150, 250)
    p.wait_for_function(NUM + "==='3 / 3'")
    p.wait_for_function(BAR + "==='Back,End show'")
    _press(p, "Back")
    p.wait_for_function(NUM + "==='2 / 3'")
    p.context.close()


def test_in_the_apps_show(chrome, tmp_path):
    deck = _talk([_v(auto=1, mute=1, trim={"s": 1, "e": 2}, anim=FADE,
                     out=2), _word("After", 1)], first=False)
    with app(chrome, tmp_path, deck) as pg:
        pg.keyboard.press("F5")
        pg.wait_for_timeout(900)
        assert _is(pg, STAGE)[0] is False
        pg.keyboard.press("ArrowRight")
        pg.wait_for_function(f"!{STAGE}.paused&&{STAGE}.currentTime>1.2")
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(150)
        on, t = _is(pg, STAGE)
        assert on and t > 1.2
        # at its end it rests: it does not go on seeking to where it is
        pg.wait_for_function(f"{STAGE}.paused")
        pg.evaluate(f"window.n=0;{STAGE}.addEventListener('timeupdate',"
                    "()=>n++);0")
        pg.wait_for_timeout(500)
        assert pg.evaluate("n") < 5 and _is(pg, STAGE) == [False, 2]
        # taken back and brought again, it starts again
        for _ in range(2):
            pg.keyboard.press("ArrowLeft")
            pg.wait_for_timeout(300)
        pg.keyboard.press("ArrowRight")
        pg.wait_for_function(f"!{STAGE}.paused&&{STAGE}.currentTime<1.9")
        # and on the click it leaves on it stops
        for _ in range(2):
            pg.keyboard.press("ArrowRight")
            pg.wait_for_timeout(120)
        pg.wait_for_timeout(200)
        assert _is(pg, STAGE)[0] is False


def test_the_keys_move_the_talk_on_after_a_press_on_the_clips_controls(
        chrome, tmp_path):
    """Chrome keeps every key to a control that was pressed."""
    seen = ("getComputedStyle(document.querySelectorAll("
            "'#deck-stage .an-item')[1]).opacity")
    deck = _talk([_v(), _word("After", 0)], first=False)
    with app(chrome, tmp_path, deck) as pg:
        pg.keyboard.press("F5")
        pg.wait_for_timeout(900)
        _play(pg, STAGE)
        pg.wait_for_function(f"!{STAGE}.paused")
        pg.wait_for_timeout(150)
        assert pg.evaluate(seen) == "0"
        pg.keyboard.press("ArrowRight")
        pg.wait_for_function(seen + "==='1'")
        assert _is(pg, STAGE)[0] is True


def test_a_tap_straight_after_a_swipe_is_a_click_in_the_show(
        chrome, tmp_path):
    deck = _talk([{"k": "text", "x": 5, "y": 5, "w": 40, "text": "Here"},
                  *(_word(w, i) for i, w in enumerate("abc"))], first=False)
    seen = ("[...document.querySelectorAll('#deck-stage .an-item')].filter("
            "e=>getComputedStyle(e).opacity!=='0').length")
    # (in full screen this browser takes no stroke past its window's 800x600)
    with app(chrome, tmp_path, deck, has_touch=True) as pg:
        pg.keyboard.press("F5")
        pg.wait_for_timeout(900)
        assert pg.evaluate(seen) == 1
        _swipe(pg, 700, 300, 400)
        pg.touchscreen.tap(300, 500)
        pg.wait_for_function(seen + "===3")
        _swipe(pg, 300, 700, 400)
        pg.touchscreen.tap(300, 500)
        pg.wait_for_timeout(500)
        assert pg.evaluate(seen) == 3
