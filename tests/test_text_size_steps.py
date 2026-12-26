# ruff: noqa: F811
"""A- and A+ step in round points: increments of 1 in the range 5-50,
0.5 between 2 and 5, 0.2 below 2, and 2 above 50. In the small pop-up text
adjuster, A+ and A- are in the same order as on the ribbon. A size box
shows whole and half points (tenths under 5 pt), and a step is taken from
the size on show.

The steps are run, lifted out of the deck as it ships; the buttons are
driven in Chromium when ``JUNOVIEW_BROWSER_TESTS=1`` is set.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    _click,
    open_deck,
)

BROWSER = os.environ.get("JUNOVIEW_BROWSER_TESTS") == "1"


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(lift_fn(src, "ptShow") + "\n" + lift_fn(src, "ptStep")
                     + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def _walk(start: float, direction: int, n: int):
    return _run(f"""
      var v={start},out=[];
      for(var i=0;i<{n};i++){{v=ptStep(v,{direction});out.push(v);}}
      console.log(JSON.stringify(out));""")


def test_up_through_every_range():
    assert _walk(1.4, 1, 3) == [1.6, 1.8, 2]        # 0.2 below 2
    assert _walk(2, 1, 6) == [2.5, 3, 3.5, 4, 4.5, 5]  # 0.5 from 2 to 5
    assert _walk(5, 1, 3) == [6, 7, 8]              # 1 from 5
    assert _walk(48, 1, 2) == [49, 50]              # to 50
    assert _walk(50, 1, 3) == [52, 54, 56]          # 2 above 50


def test_down_through_every_range():
    assert _walk(56, -1, 3) == [54, 52, 50]
    assert _walk(50, -1, 2) == [49, 48]
    assert _walk(6, -1, 3) == [5, 4.5, 4]
    assert _walk(3, -1, 3) == [2.5, 2, 1.8]
    assert _walk(0.8, -1, 2) == [0.6, 0.4]


def test_the_bottom_is_a_step_and_stays_there():
    assert _walk(0.4, -1, 3) == [0.2, 0.2, 0.2]


def test_a_size_between_steps_goes_to_the_next_step():
    assert _walk(13.4, 1, 1) == [14]
    assert _walk(13.4, -1, 1) == [13]
    assert _walk(51, 1, 1) == [52]
    assert _walk(51, -1, 1) == [50]
    assert _walk(4.7, 1, 1) == [5]
    assert _walk(4.7, -1, 1) == [4.5]
    assert _walk(1.9, 1, 1) == [2]
    assert _walk(1.9, -1, 1) == [1.8]


def test_a_stored_size_a_rounding_under_a_step_still_moves():
    # 12 stored as a percent of the page comes back as 11.9999999
    assert _walk(11.9999999, 1, 1) == [13]
    assert _walk(12.0000001, -1, 1) == [11]


def test_a_size_box_shows_whole_and_half_points():
    # a size is kept as a share of the page: 7% of a slide is 37.8 pt
    got = _run("console.log(JSON.stringify([37.8,37.9,14.04,10.5,10.26,"
               "11.9999999,5,4.97,4.5,4.26,0.2].map(ptShow)));")
    assert got == [38, 38, 14, 10.5, 10.5, 12, 5, 5, 4.5, 4.3, 0.2]


def test_a_step_is_taken_from_the_size_on_show():
    # 37.8 reads 38: up is 39 and down is 37, never the 38 already on show
    assert _walk(37.8, 1, 2) == [39, 40]
    assert _walk(37.8, -1, 2) == [37, 36]
    assert _walk(10.5, 1, 1) == [11]
    assert _walk(10.5, -1, 1) == [10]


def test_every_a_plus_and_a_minus_takes_the_same_steps():
    fmt = assets.load("js/deck/30-format-bar.js")
    mini = assets.load("js/deck/32-mini-toolbar.js")
    code = assets.load("js/deck/53b-code-box.js")
    assert "a.size=sizeClamp(ptSize(ptStep(\n      sizePt(" in fmt
    # (each highlighted run steps from its own size: p[1])
    assert "sizeSelection(ptStep(now,p[1]),p[1])" in mini
    assert "ptSize(ptStep(sizePt(cbSize(x)),dir))" in code
    assert "/1.25" not in fmt and "*1.25" not in fmt
    assert "1.25" not in mini and "1.15" not in code


def test_the_size_boxes_take_what_the_steps_reach():
    html = assets.load("html/deck.html")
    for cid in ("fmt-size", "cb-size"):
        box = html.split(f'id="{cid}"')[1][:120]
        assert 'min="0.2"' in box and 'step="any"' in box
    # it would not be a size the words could keep otherwise
    assert "emV>=0.0005" in assets.load("js/deck/15-annotations.js")


def test_the_mini_bar_has_the_ribbon_s_order():
    mini = assets.load("js/deck/32-mini-toolbar.js")
    assert ("    sz.appendChild(inp);sz.appendChild(un);\n"
            "    sz.appendChild(dn);sz.appendChild(up);\n") in mini
    html = assets.load("html/deck.html")
    assert html.index('id="fmt-size"') < html.index('id="fmt-smaller"') \
        < html.index('id="fmt-bigger"')


@pytest.mark.skipif(not BROWSER, reason="set JUNOVIEW_BROWSER_TESTS=1")
def test_the_ribbon_and_the_mini_bar_step_in_a_browser(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 70, "y": 6, "w": 20, "h": 35.56, "src": SQUARE},
        {"k": "text", "x": 10, "y": 10, "w": 40, "size": 3,
         "text": "Plain words here"}]}])
    _click(pg, 1)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=style]').click()")
    pg.wait_for_timeout(300)

    def typed(pt):
        pg.fill("#fmt-size", str(pt))
        pg.evaluate("document.getElementById('fmt-size')"
                    ".dispatchEvent(new Event('change',{bubbles:true}))")
        pg.wait_for_timeout(200)

    def shown():
        return float(pg.input_value("#fmt-size"))

    def press(cid):
        pg.click(cid)
        pg.wait_for_timeout(150)
        return shown()

    typed(12)
    assert press("#fmt-bigger") == 13
    assert press("#fmt-smaller") == 12
    typed(5)
    assert press("#fmt-smaller") == 4.5          # a tenth, on show
    assert press("#fmt-bigger") == 5
    assert press("#fmt-bigger") == 6
    typed(2)
    assert press("#fmt-smaller") == 1.8
    typed(50)
    assert press("#fmt-bigger") == 52
    assert press("#fmt-smaller") == 50
    typed(0.4)
    assert press("#fmt-smaller") == 0.2
    assert press("#fmt-smaller") == 0.2
    # the mini bar, on highlighted words
    typed(20)
    _blank(pg)
    _click(pg, 1)
    _click(pg, 1)                                # a second click types
    pg.keyboard.press("Control+a")
    pg.wait_for_timeout(500)
    got = pg.evaluate(
        "(()=>{const k=[...document.querySelector('#mini-tb .mini-size')"
        ".children].map(e=>e.textContent||e.tagName),"
        "b=[...document.querySelectorAll('#mini-tb .mini-szb')]"
        ".map(e=>e.getBoundingClientRect());"
        "return {k:k,gap:b[1].left-b[0].right}})()")
    assert got["k"] == ["INPUT", "pt", "A−", "A+"]
    assert got["gap"] < 8                        # side by side
    bar = "#mini-tb .mini-szin"
    before = float(pg.input_value(bar))
    assert before == 20
    pg.click("#mini-tb .mini-szb:last-of-type")
    pg.wait_for_timeout(300)
    assert float(pg.input_value(bar)) == 21
    pg.click("#mini-tb .mini-szb:first-of-type")
    pg.wait_for_timeout(300)
    assert float(pg.input_value(bar)) == 20
    # pressed again and again, each press is a step from where they are

    def presses(which, n):
        out = []
        for _ in range(n):
            pg.click(f"#mini-tb .mini-szb:{which}-of-type")
            pg.wait_for_timeout(200)
            out.append(float(pg.input_value(bar)))
        return out
    assert presses("last", 4) == [21, 22, 23, 24]
    assert presses("first", 5) == [23, 22, 21, 20, 19]
    # words of two sizes keep their difference, from the ribbon
    pg.keyboard.press("Control+Home")
    for _ in range(5):
        pg.keyboard.press("Shift+ArrowRight")
    pg.wait_for_timeout(300)
    for _ in range(3):
        pg.click("#fmt-bigger")
        pg.wait_for_timeout(150)
    pg.keyboard.press("Control+a")
    pg.wait_for_timeout(300)
    for _ in range(2):
        pg.click("#fmt-bigger")
        pg.wait_for_timeout(150)
    sizes = pg.evaluate("""()=>{const t=document.querySelector(
      '#deck-stage .an-text .an-tx'),b=parseFloat(getComputedStyle(t).fontSize),
      w=document.createTreeWalker(t,4),o=[];let n;
      while((n=w.nextNode())) if(n.nodeValue.trim()) o.push([n.nodeValue,
        Math.round(parseFloat(getComputedStyle(n.parentNode).fontSize)
          /b*20)]);return o;}""")
    assert sizes == [["Plain", 24], [" words here", 21]]
