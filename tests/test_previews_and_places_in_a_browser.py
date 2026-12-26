# ruff: noqa: F811
"""Previews show the slide as it is, and a notebook is left where it is
read, in a real Chromium.

The presenter window draws a 4:3 slide 4:3, with none of the editor's
outline round what is selected and no empty boxes. A notebook left for
Home, and Home itself, come back as they were, after a refresh too.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _click,
    open_deck,
)
from test_presenter_clicks_and_tools_in_a_browser import open_presenter
from test_projects_in_a_browser import click, page, site  # noqa: F401

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

DECK = [
    {"layout": "blank", "sid": "s0", "page": "4x3", "annots": [
        {"k": "image", "x": 10, "y": 20, "w": 10, "h": 17, "src": SQUARE},
        {"k": "text", "x": 40, "y": 40, "w": 30, "html": "Words"}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "cell", "x": 10, "y": 10, "w": 40, "h": 40}]},
]

SHAPE = """(id)=>{const r=document.querySelector('#'+id+' .slide')
  .getBoundingClientRect();return r.width/r.height;}"""


def test_the_presenter_draws_the_slides_own_page(open_deck):
    pg = open_deck(DECK)
    _click(pg, 1)
    pg.wait_for_timeout(300)
    w = open_presenter(pg)
    assert abs(w.evaluate(SHAPE, "jvp-now") - 4 / 3) < 0.02
    assert abs(w.evaluate(SHAPE, "jvp-next") - 16 / 9) < 0.02
    assert w.evaluate("document.querySelectorAll('#jvp-now .sel').length") == 0
    assert pg.evaluate("document.querySelectorAll('.annot-layer .sel')"
                       ".length") > 0
    # an unfilled box is the editor's, not the room's
    assert w.evaluate(
        "[...document.querySelectorAll('#jvp-next .an-cell.empty')]"
        ".every(e=>getComputedStyle(e).display==='none')")


def _tab(pg):
    click(pg, "#top-tabstrip .tab", 0, "example_climate")
    time.sleep(1.5)


def test_a_notebook_and_home_are_where_they_were_left(page):
    pg = page
    pg.click("#ot-home")
    click(pg, "#welcome button", 0, "Jupyter notebooks")
    time.sleep(0.4)
    pg.click("#welcome-demo")
    pg.wait_for_selector(".nbshell .card", timeout=60000)
    time.sleep(1.5)
    pg.evaluate("window.scrollTo({top:2000,behavior:'instant'})")
    time.sleep(0.8)
    was = pg.evaluate("scrollY")
    assert was > 1500
    pg.click("#ot-home")
    time.sleep(0.6)
    _tab(pg)
    assert abs(pg.evaluate("scrollY") - was) < 5
    pg.click("#ot-home")
    time.sleep(0.6)
    pg.reload()
    pg.wait_for_selector(".nbshell .card", state="attached", timeout=60000)
    time.sleep(1.5)
    assert pg.evaluate("location.hash") == "#/home"
    assert not pg.evaluate("document.getElementById('welcome').hidden")
    _tab(pg)
    time.sleep(1)
    assert pg.evaluate("scrollY") > 1000
