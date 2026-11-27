# ruff: noqa: F811
"""A clip with its controls hidden can always be played in the show.

With "Show playback controls" off and "Play when it arrives" off, nothing
could start a sound in the show: a hidden-controls <audio> draws nothing, so
there is nothing to click. A video already plays on a click (pinned below).
A bare sound plays when it arrives, and the Clip options show that box
ticked and fixed.

The browser half is opt-in like every Chromium check
(``JUNOVIEW_BROWSER_TESTS=1``); the rule itself runs without one.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)


def test_a_sound_with_no_controls_plays_when_it_arrives():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = lift_fn(assets.deck_js(), "mediaAutoOf") + """
      console.log(JSON.stringify([
        mediaAutoOf({audio:1,ctrl:0}),       // bare sound: plays itself
        mediaAutoOf({audio:1}),              // controls showing: on click
        mediaAutoOf({ctrl:0}),               // bare video: a click plays it
        mediaAutoOf({auto:1})]));"""
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    assert json.loads(r.stdout.strip()) == [True, False, False, True]


def test_the_clip_options_say_so():
    out = assets.deck_js()
    assert "au.checked=mediaAutoOf(a);au.disabled=forced;" in out
    assert "else if(mediaAutoOf(a)&&!st&&!hidden) v.play()" in out


PIC = {"k": "image", "x": 70, "y": 60, "w": 20, "h": 35.56, "src": SQUARE}
DECK = [{"layout": "blank", "sid": "s0", "annots": [
    PIC, {"k": "video", "x": 10, "y": 10, "w": 40, "h": 30, "ctrl": 0,
          "name": "clip"}]},
    {"layout": "blank", "sid": "s1", "annots": [PIC]}]


def test_a_click_on_a_bare_video_plays_it_and_stays_on_the_slide(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("(()=>{window.__played=0;HTMLMediaElement.prototype.play="
                "function(){window.__played++;return Promise.resolve();}})()")
    pg.keyboard.press("F5")
    pg.wait_for_timeout(900)
    v = "document.querySelector('#deck-stage .an-mediael')"
    assert pg.evaluate(v + ".controls") is False
    xy = pg.evaluate("(r=>[r.x+r.width/2,r.y+r.height/2])(" + v +
                     ".getBoundingClientRect())")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(400)
    assert pg.evaluate("window.__played") == 1
    assert pg.evaluate("!!document.querySelector('#deck-stage "
                       ".an-mediael')")
    pg.keyboard.press("Escape")
