"""Changing the style of words on a slide, in the real app (opt-in).

Set ``JUNOVIEW_BROWSER_TESTS=1`` to run it. A style picked from the Style
menu changes the words and nothing else the box has: no panel behind them,
no edge a shape did not have, no side a style before it chose. It does so
with the caret in the box too, where the words on screen must not be written
back over what the command did; and the menu can be used where the window
folds its group into one button.
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium

RUNS = ('<p>First line with <b><span style="font-size: 1.5em;">some</span>'
        '</b> words</p><p data-list="bullet">second <i>line</i></p>')
PLAIN = "First line with some words\nsecond line"


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _box(**kw):
    return {"k": "text", "x": 6, "y": 30, "w": 50, "text": PLAIN,
            "style": "body", "size": 3.9, "bg": 0, **kw}


def _deck(*annots):
    return [{"name": "talk", "slides": [
        {"layout": "blank", "sid": "s0", "annots": list(annots)}]}]


def _an(pg, i=0):
    return pg.evaluate("i=>JSON.parse(JSON.stringify("
                       "SemApp.deckPres().slides[0].annots[i]))", i)


def _mid(pg, i=0):
    return pg.evaluate("""i=>{const r=document.querySelector(
      '.annot-layer .an-item[data-idx="'+i+'"]').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2]}""", i)


def _select(pg, i=0):
    pg.mouse.click(*_mid(pg, i))
    pg.wait_for_timeout(150)
    pg.click("#rbn-tab-style")
    pg.wait_for_timeout(250)


def _type_in(pg, i=0):
    pg.mouse.dblclick(*_mid(pg, i))
    pg.wait_for_timeout(200)
    pg.keyboard.press("Control+End")
    pg.click("#rbn-tab-style")
    pg.wait_for_timeout(250)


def _point_at(pg, name):
    """The pointer on a row of the Style menu, reached through the button its
    group is folded into where the window is narrow. Where it is."""
    if not pg.is_visible("#fmt-style-tx"):
        pg.click(".rbn-txstyle .rbn-foldbtn")
        pg.wait_for_timeout(150)
    pg.click("#fmt-style-tx")
    pg.wait_for_timeout(200)
    at = pg.evaluate("""n=>{const b=[...document.querySelectorAll(
      '#fmt-style-menu-tx .jv-styleopt')].find(b=>b.textContent.trim()
      .startsWith(n));const r=b.getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2]}""", name)
    pg.mouse.move(at[0] - 30, at[1])
    pg.wait_for_timeout(200)
    pg.mouse.move(*at, steps=3)
    pg.wait_for_timeout(200)
    return at


def _style(pg, name):
    at = _point_at(pg, name)
    assert pg.is_visible("#fmt-style-menu-tx"), "pointing shut the menu"
    pg.mouse.click(*at)
    pg.wait_for_timeout(300)


def test_a_style_leaves_the_box_as_it_is(browser, tmp_path):
    with app(browser, tmp_path, _deck(
            _box(), _box(y=60, text="Left by hand", align="right"),
            {"k": "rect", "x": 62, "y": 30, "w": 25, "h": 20, "fill": 1,
             "fillc": "#1f6feb", "color": "#ffcc00", "sw": 2}),
             width=1440) as pg:
        _select(pg)
        _style(pg, "Title")
        a = _an(pg)
        assert (a["style"], a["size"], a["align"]) == ("title", 7.2, "center")
        assert a["bg"] == 0, "a style with no fill of its own gives none"
        shown = pg.evaluate("""()=>{const c=getComputedStyle(document
          .querySelector('.annot-layer .an-item[data-idx="0"]'));
          return [c.backgroundColor,c.borderTopWidth]}""")
        assert shown == ["rgba(0, 0, 0, 0)", "0px"]
        # the centre was the Title's, and goes with it
        _style(pg, "Body")
        assert "align" not in _an(pg)
        # a side chosen by hand is the box's
        _select(pg, 1)
        _style(pg, "Heading 1")
        _style(pg, "Body")
        assert _an(pg, 1)["align"] == "right"
        # a shape's edge and its centred words are the shape's
        pg.mouse.dblclick(*_mid(pg, 2))
        pg.keyboard.type("In a shape")
        pg.keyboard.press("Escape")
        pg.click("#rbn-tab-style")
        was = _an(pg, 2)
        _style(pg, "Heading 1")
        now = _an(pg, 2)
        assert (now["style"], now["size"]) == ("h1", 5)
        for k in ("bdc", "bw", "bg", "fillc", "align"):
            assert now[k] == was[k], k
        _style(pg, "Body")
        assert _an(pg, 2)["align"] == "center"


def test_a_command_with_the_caret_in_the_box_changes_its_words(
        browser, tmp_path):
    with app(browser, tmp_path, _deck(_box(html=RUNS)), width=1440) as pg:
        _type_in(pg)
        pg.keyboard.type(" typed")
        _style(pg, "Heading 2")
        a = _an(pg)
        assert a["style"] == "h2" and "font-size" not in a["html"]
        assert a["text"].endswith("second line typed")
        # the box is still being typed in, and the style is one undo step
        pg.keyboard.type("!")
        assert pg.evaluate("document.activeElement.textContent"
                           ).endswith("typed!")
        for _ in range(2):
            pg.keyboard.press("Control+z")
            pg.wait_for_timeout(200)
        a = _an(pg)
        assert a["style"] == "body" and "font-size" in a["html"]
        assert a["text"].endswith("second line typed")
        # Clear formatting, which says it has cleared, has
        pg.click("#fmt-clear")
        pg.wait_for_timeout(250)
        a = _an(pg)
        assert a["html"] == ('<p>First line with some words</p>'
                             '<p data-list="bullet">second line typed</p>')
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        assert _an(pg)["html"] == a["html"]


def test_the_style_menu_in_a_narrow_window(browser, tmp_path):
    with app(browser, tmp_path, _deck(_box()), width=1280, height=720) as pg:
        _select(pg)
        assert not pg.is_visible("#fmt-style-tx"), \
            "the group is folded at this width (or this proves nothing)"
        _style(pg, "Heading 2")
        assert _an(pg)["style"] == "h2"
        # shut with a key, the pointer still on a style: nothing was picked
        size = "parseFloat(getComputedStyle(document.querySelector("\
            "'.an-tx')).fontSize)"
        was = pg.evaluate(size)
        _point_at(pg, "Title")
        assert pg.evaluate(size) > was
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        assert pg.evaluate(size) == was
        assert pg.evaluate("document.querySelector('#fmt-style-tx "
                           ".fmt-typename').textContent") == "Heading 2"
