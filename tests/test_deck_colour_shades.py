# ruff: noqa: F811
"""Shades of the deck colours that follow the theme.

A reference may carry a shade: '@accent~l40' is the accent 40% of the way
to white, '@accent~d25' a quarter of the way to black. It is resolved by the
one resolver, so it follows the deck colour, and tokRef still names the
colour. The colour menus show a column of shades under each deck colour.

The browser half is opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)


def _js(expr: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    script = ("var PAL={accent:'#39a9c0',ink:'#ffffff'};"
              "var TOKENS_DEFAULT={c:{accent:'#39a9c0'}},pres=null,cur=0,"
              "paintSlide=null;function tokens(){return {c:PAL};}\n"
              + lift_var(src, "TOK_SHADES") + "\n"
              + "\n".join(lift_fn(src, f) for f in (
                  "rgbOf", "tokRef", "tokShadeOf", "tokShade",
                  "tokShadeSay", "tokVal", "tokValIn"))
              + "\nconsole.log(JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_shade_resolves_and_follows_its_colour():
    got = _js("""[tokVal('@accent'),tokVal('@accent~l40'),
      tokVal('@accent~d50'),tokRef('@accent~l40'),tokShadeSay('l40'),
      tokVal('@accent~x9'),tokVal('#123456'),
      (PAL.accent='#ff0000',tokVal('@accent~l50')),
      tokValIn('@ink~d50',{ink:'#ffffff'})]""")
    assert got[0] == "#39a9c0"
    assert got[1] == "#88cbd9"          # 40% of the way to white
    assert got[2] == "#1d5560"          # halfway to black
    assert got[3] == "accent" and got[4] == "lighter 40%"
    assert got[5] == "#39a9c0"          # a shade it does not know: the colour
    assert got[6] == "#123456"
    assert got[7] == "#ff8080"          # the accent changed: so did its shade
    assert got[8] == "#808080"


def test_the_menus_offer_the_shades_and_uses_count_them():
    src = assets.deck_js()
    assert "var TOK_SHADES=['l80','l60','l40','d25','d50'];" in src
    assert "grid.className='sw-tokshades';" in src
    assert "return v===ref||v.indexOf(ref+'~')===0;" in src


DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 80, "y": 70, "w": 10, "h": 17.78, "src": SQUARE},
    {"k": "text", "x": 8, "y": 10, "w": 60, "text": "Shaded words"}]}]


def test_a_shade_from_the_menu(open_deck):
    pg = open_deck(DECK)
    xy = pg.evaluate("(()=>{const r=document.querySelector('#deck-stage "
                     ".annot-layer .an-item[data-idx=\"1\"]')"
                     ".getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(300)
    pg.evaluate("(()=>{const b=document.getElementById('fmt-txcol-btn');"
                "b.hidden=false;b.click();})()")
    pg.wait_for_selector("#fmt-txcol-menu .sw-shade", state="visible")
    n = pg.evaluate("document.querySelectorAll('#fmt-txcol-menu "
                    ".sw-shade').length")
    cols = pg.evaluate("document.querySelectorAll('#fmt-txcol-menu "
                       ".sw-tokrow .sw-tok').length")
    assert n == 5 * cols
    pg.click("#fmt-txcol-menu .sw-shade[data-c=\"@accent~l40\"]")
    pg.wait_for_timeout(400)
    a = pg.evaluate("window.SemDeckParse(window.SemDeckFileHtml())"
                    ".presentations[0].slides[0].annots[1]")
    assert a.get("color") == "@accent~l40" or "@accent~l40" in json.dumps(a)


SHAPES = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 80, "y": 70, "w": 10, "h": 17.78, "src": SQUARE},
    {"k": "text", "x": 8, "y": 10, "w": 40, "text": "Pick for me"},
    {"k": "rect", "x": 40, "y": 40, "w": 20, "h": 20, "fill": 1,
     "fillc": "#00aa55"},
    {"k": "rect", "x": 40, "y": 70, "w": 20, "h": 20, "fill": 1}]}]


def test_the_pages_own_eye_dropper_reads_a_shape_by_its_fill(open_deck):
    """Where the browser has no EyeDropper, a shape under the pointer is
    read by its fill (the editor gives its outline no pointer events, so the
    sampler looks inside the object)."""
    pg = open_deck(SHAPES)
    pg.evaluate("delete window.EyeDropper;window.EyeDropper=undefined")
    xy = pg.evaluate("(()=>{const r=document.querySelector('#deck-stage "
                     ".annot-layer .an-item[data-idx=\"1\"]')"
                     ".getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(300)
    pg.evaluate("(()=>{const b=document.getElementById('fmt-txcol-btn');"
                "b.hidden=false;b.click();})()")
    pg.wait_for_selector("#cp-drop", state="visible")
    pg.evaluate("document.getElementById('cp-drop').click()")
    pg.wait_for_selector("#cp-slidedrop")
    xy = pg.evaluate("(()=>{const r=document.querySelector('#deck-stage "
                     ".an-item[data-idx=\"2\"]').getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.move(*xy)
    pg.wait_for_timeout(150)
    assert pg.evaluate("document.querySelector('#cp-slidedrop "
                       ".cp-dropchip').textContent") == "#00aa55"
    # a see-through fill reads as the eye sees it: blended with the page
    xy = pg.evaluate("(()=>{const r=document.querySelector('#deck-stage "
                     ".an-item[data-idx=\"3\"]').getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.move(*xy)
    pg.wait_for_timeout(150)
    seen = pg.evaluate("document.querySelector('#cp-slidedrop "
                       ".cp-dropchip').textContent")
    want = pg.evaluate(r"""(()=>{const e=document.querySelector(
      '#deck-stage .an-item[data-idx="3"]'),c=getComputedStyle(e).backgroundColor
      .match(/[\d.]+/g).map(Number),p=getComputedStyle(e.closest('.slide'))
      .backgroundColor.match(/[\d.]+/g).map(Number),a=c[3]==null?1:c[3];
      return '#'+[0,1,2].map(i=>('0'+Math.round(c[i]*a+p[i]*(1-a))
      .toString(16)).slice(-2)).join('');})()""")
    assert seen == want, (seen, want)
    pg.keyboard.press("Escape")
