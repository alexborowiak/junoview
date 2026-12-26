# ruff: noqa: F811
"""Layout ideas tries the layouts on the slide's own content.

The fit rule is checked on its own. In the browser, Layout ideas shows
the layouts that fit this slide, the deck's own first among equals, each
previewed on the slide's things, and a click lays the slide out that way
(one Ctrl+Z).

The browser half is opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, shapes_js
from junoview import assets
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)


def _fit(annots, items):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    deck = assets.deck_js()
    src = (shapes_js() + lift_fn(deck, "capsRiding")
           + lift_fn(deck, "layoutFitCounts")
           + "\nconsole.log(JSON.stringify(layoutFitCounts("
           + json.dumps(annots) + "," + json.dumps(items) + ")));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip())


TITLE = {"k": "text", "text": "Results"}
PIC = {"k": "image"}
TAB = {"k": "table"}


def test_the_fit_counts_what_goes_into_a_slot_of_its_kind():
    # a title and a picture into a title and a picture slot: a whole fit
    assert _fit([TITLE, PIC], [{"k": "text"},
                               {"k": "cell", "want": "picture"}]) == 1
    # a figure panel takes a picture that has no slot of its own
    assert _fit([TITLE, PIC], [{"k": "text"}, {"k": "cell"}]) == 1
    # ...and with no room for it at all: one in, one left over
    assert _fit([TITLE, PIC], [{"k": "text"}]) == 0.5
    # an empty slot counts half against: 2 / (2 + 0.5)
    assert _fit([TITLE, TAB], [{"k": "text"}, {"k": "cell", "want": "table"},
                               {"k": "cell", "want": "chart"}]) == 0.8
    # a footer and a number are the layout's, not room for words
    assert _fit([TITLE], [{"k": "text"}, {"k": "text", "role": "footer"},
                          {"k": "text", "role": "num"}]) == 1
    # nothing that fits is no idea at all
    assert _fit([PIC], [{"k": "text"}]) == 0
    # a shape has no slot: it stays where it was, across the new ones
    assert _fit([TITLE, {"k": "rect"}], [{"k": "text"}]) == 0.5


DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "text", "x": 8, "y": 70, "w": 40, "text": "Results"},
    {"k": "image", "x": 60, "y": 10, "w": 10, "h": 17.78, "src": SQUARE},
    {"k": "table", "x": 5, "y": 5, "w": 30, "h": 20, "grid": 1,
     "rows": [["a", "b"], ["1", "2"]]}]}]

MINE = [
    {"k": "text", "x": 5, "y": 4, "w": 90, "h": 10, "text": "Title",
     "size": 5, "b": 1, "style": "h1"},
    {"k": "cell", "want": "picture", "x": 5, "y": 18, "w": 40, "h": 70},
    {"k": "cell", "want": "table", "x": 50, "y": 18, "w": 45, "h": 40},
]


def test_layout_ideas_offers_the_layouts_and_one_click_lays_it_out(
        open_deck):
    pg = open_deck(DECK)
    pg.evaluate("(it=>{window.SemDeckLayoutSave('','Picture + table',it,'');})",
                MINE)
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('hm-lay-ideas').click()")
    pg.wait_for_selector("#lay-ideas .li-card", state="visible")
    pg.wait_for_timeout(300)
    labels = pg.evaluate("Array.from(document.querySelectorAll("
                         "'#lay-ideas .li-lab')).map(l=>l.textContent)")
    lays = [x for x in labels if x.startswith(("Layout:", "Your layout:"))]
    # the deck's own layout fits all three things: it leads the layouts
    assert lays[0] == "Your layout: Picture + table, 100% fit", labels
    assert any(x.startswith("Layout: ") for x in lays), labels
    # each is a preview of this slide: the card draws its things
    assert pg.evaluate("""(()=>{const c=Array.from(document.querySelectorAll(
      '#lay-ideas .li-card')).find(b=>/Your layout/.test(b.textContent));
      return !!c.querySelector('.mini-diagram,svg,canvas,*');})()""")
    pg.evaluate("""Array.from(document.querySelectorAll('#lay-ideas .li-card'))
      .find(b=>/Your layout/.test(b.textContent)).click()""")
    pg.wait_for_timeout(500)
    a = pg.evaluate("window.SemDeckParse(window.SemDeckFileHtml())"
                    ".presentations[0].slides[0].annots")
    tab = next(x for x in a if x["k"] == "table")
    img = next(x for x in a if x["k"] == "image")
    words = next(x for x in a if x.get("text") == "Results")
    assert (tab["x"], tab["y"], tab["w"], tab["h"]) == (50, 18, 45, 40)
    assert img["y"] == 18 and abs(img["h"] - 70) < 0.1   # as tall as the slot
    assert (words["x"], words["y"]) == (5, 4)
    assert not pg.evaluate("!!document.querySelector('#lay-ideas:not([hidden])')")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    a = pg.evaluate("window.SemDeckParse(window.SemDeckFileHtml())"
                    ".presentations[0].slides[0].annots")
    assert next(x for x in a if x["k"] == "table")["x"] == 5
