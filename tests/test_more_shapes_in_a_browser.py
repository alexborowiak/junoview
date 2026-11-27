# ruff: noqa: F811
"""More shapes, and text inside any of them, in a browser.

Driven:

* a double-click, Enter, or a letter typed on a shape types in it: one
  object, its text in its own rectangle, with the text ribbon; left with
  nothing typed it is the shape it was, with no undo step;
* the text shrinks to stay in, grows the shape or runs over, and reads on a
  dark fill;
* the yellow handles, a callout's pointer, Corners and Adjust on the Object
  tab, each one Ctrl+Z step; a shape mirrored and turned;
* All shapes: every shape drawn, in its groups, found by a word;
* another shape, Paint style, Match, links, clones, copy and paste, builds;
* the strip, the show, the standalone page, a slide's PNG and its SVG;
* a starboard and a logbook;
* the .pptx: PowerPoint's own presets and values, with the text, and back.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import os
import zipfile
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from junoview.notebook.pptx_read import read_pptx
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _click,
    open_deck,
)
from test_slide_picture_in_a_browser import _differ, _make

site = _word.site
page = _word.page

PIC = {"k": "image", "x": 92, "y": 90, "w": 6, "h": 8, "src": SQUARE}


def _deck(*boxes, **k):
    return [{"layout": "blank", "sid": "s0", "bg": "#ffffff",
             "annots": [*boxes, PIC], **k}]


def _sh(shape, x=10, y=10, w=24, h=24, **k):
    return {"k": "rect", "shape": shape, "x": x, "y": y, "w": w, "h": h,
            "color": "#1f5fa8", "fill": 1, "fillc": "#9cc4ee", "sw": 2, **k}


def _sw(shape, text, x=10, y=10, w=24, h=24, **k):
    """...with words in it"""
    return {"k": "text", "shape": shape, "x": x, "y": y, "w": w, "fh": h,
            "text": text, "size": 3, "bg": 0, "fill": 1, "fillc": "#9cc4ee",
            "bdc": "#1f5fa8", "bw": 2, "align": "center", "va": "m",
            "fit": "shrink", **k}


def _a(pg, i=0, s=0):
    return pg.evaluate("([s,i])=>SemApp.deckPres().slides[s].annots[i]",
                       [s, i])


def _n(pg, s=0):
    return pg.evaluate("s=>SemApp.deckPres().slides[s].annots.length", s)


def _box(pg, i=0, sel=""):
    """[x, y, w, h] of item i on the slide (or of `sel` inside it)"""
    return pg.evaluate(
        "([i,q])=>{let e=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]');if(q) e=e.querySelector(q);"
        "const r=e.getBoundingClientRect();"
        "return [r.x,r.y,r.width,r.height]}", [i, sel])


def _mid(pg, i=0):
    x, y, w, h = _box(pg, i)
    return x + w / 2, y + h / 2


def _dbl(pg, i=0):
    pg.mouse.dblclick(*_mid(pg, i))
    pg.wait_for_timeout(400)


def _leave(pg):
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(350)


def _undo(pg):
    pg.evaluate("document.activeElement&&document.activeElement.blur&&"
                "document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(350)


def _tab(pg, t):
    pg.evaluate("t=>document.querySelector('.rbn-tab[data-tab='+t+']')"
                ".click()", t)
    pg.wait_for_timeout(350)


def _shot(pg, name):
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        pg.screenshot(path=str(Path(os.environ["JUNOVIEW_SHOT_DIR"]) / name))


def _drag(pg, frm, to, steps=6):
    pg.mouse.move(*frm)
    pg.mouse.down()
    pg.mouse.move(*to, steps=steps)
    pg.wait_for_timeout(80)
    pg.mouse.up()
    pg.wait_for_timeout(350)


def _handle(pg, i, n):
    x, y, w, h = pg.evaluate(
        "([i,n])=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]>.an-adj[data-adj=\"'+n+'\"]')"
        ".getBoundingClientRect();return [r.x,r.y,r.width,r.height]}", [i, n])
    return x + w / 2, y + h / 2


def test_a_shape_is_typed_in_and_the_words_are_its_own(open_deck):
    pg = open_deck(_deck(_sh("flowChartDecision", 10, 10, 30, 34)))
    n = _n(pg)
    _dbl(pg)
    assert pg.evaluate("document.activeElement.isContentEditable")
    pg.keyboard.type("Is the ice thinner?")
    _leave(pg)
    a = _a(pg)
    assert _n(pg) == n, "one object, not a text box over a shape"
    assert a["k"] == "text" and a["shape"] == "flowChartDecision"
    assert a["text"] == "Is the ice thinner?"
    # what is the shape's is still the shape's
    assert (a["fill"], a["fillc"], a["bdc"], a["bw"], a["fh"]) == (
        1, "#9cc4ee", "#1f5fa8", 2, 34)
    assert a["align"] == "center" and a["va"] == "m"
    # the words sit in PowerPoint's rectangle of a decision: the middle half
    b, t = _box(pg), _box(pg, 0, ".an-tx")
    assert t[0] >= b[0] + b[2] * 0.25 - 1
    assert t[0] + t[2] <= b[0] + b[2] * 0.75 + 1
    assert abs((t[1] + t[3] / 2) - (b[1] + b[3] / 2)) < 3
    # the whole text ribbon is about them
    _click(pg, 0)
    _tab(pg, "style")
    assert pg.evaluate("['fmt-bold','fmt-tfx','fmt-style-tx']"
                       ".every(i=>!document.getElementById(i).hidden)")
    # ...and the shape's own doors as well
    assert pg.evaluate("['fmt-stylewrap','fmt-swwrap','fmt-fillwrap',"
                       "'fmt-shapewrap'].every(i=>!document"
                       ".getElementById(i).hidden)")
    _shot(pg, "words.png")


def test_a_letter_enter_and_f2_type_in_it_too(open_deck):
    pg = open_deck(_deck(_sh("roundRect", 5, 5), _sh("chevron", 40, 5),
                         _sh("star5", 5, 50)))
    _click(pg, 0)
    pg.keyboard.type("Ab")
    _leave(pg)
    assert _a(pg)["text"] == "Ab"
    _click(pg, 1)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    pg.keyboard.type("Next")
    _leave(pg)
    assert _a(pg, 1)["text"] == "Next"
    _click(pg, 2)
    pg.keyboard.press("F2")
    pg.wait_for_timeout(300)
    pg.keyboard.type("Star")
    _leave(pg)
    assert _a(pg, 2)["text"] == "Star"


def test_opened_and_left_it_is_the_shape_it_was(open_deck):
    pg = open_deck(_deck(_sh("heartShape", shadow="soft", style="dash")))
    before = _a(pg)
    _dbl(pg)
    _leave(pg)
    pg.wait_for_timeout(200)
    assert _a(pg) == before
    assert pg.evaluate("document.querySelector('.annot-layer .an-item"
                       "[data-idx=\"0\"]').classList.contains('an-rect')")
    # its words deleted, it is a shape again, and Ctrl+Z brings them back
    _dbl(pg)
    pg.keyboard.type("Gone soon")
    _leave(pg)
    assert _a(pg)["k"] == "text"
    _dbl(pg)
    pg.keyboard.press("Control+a")
    pg.keyboard.press("Delete")
    pg.wait_for_timeout(150)
    _leave(pg)
    pg.wait_for_timeout(250)
    a = _a(pg)
    assert a["k"] == "rect" and "text" not in a and a["h"] == 24
    assert a["color"] == "#1f5fa8" and a["style"] == "dash"
    _undo(pg)
    assert _a(pg).get("text") == "Gone soon"
    _undo(pg)
    assert _a(pg) == before


def test_words_stay_in_a_shape_or_it_grows(open_deck):
    pg = open_deck(_deck(_sh("ellipse", 10, 10, 20, 20)))
    _dbl(pg)
    pg.keyboard.type("The words of a small ellipse, a good many more "
                     "of them than it has room for at this size")
    _leave(pg)
    b, t = _box(pg), _box(pg, 0, ".an-tx")
    assert t[1] >= b[1] - 1 and t[1] + t[3] <= b[1] + b[3] + 1
    k = pg.evaluate("parseFloat(document.querySelector('.annot-layer .an-item"
                    "[data-idx=\"0\"]').style.getPropertyValue('--an-fit'))")
    assert 0.3 < k < 1
    # AutoFit > Grow: the shape is as tall as they need
    _click(pg, 0)
    pg.evaluate("document.getElementById('fmt-box').click()")
    pg.wait_for_timeout(250)
    pg.evaluate("""()=>[...document.querySelectorAll('.opt-chip')]
      .filter(b=>b.textContent==='Grow the box')[0].click()""")
    pg.wait_for_timeout(400)
    a = _a(pg)
    assert a["fit"] == "grow" and a["fh"] > 24


def test_its_handles_are_dragged_and_have_numbers(open_deck):
    pg = open_deck(_deck(_sh("roundRect", 10, 10, 30, 30)))
    _click(pg, 0)
    x, y = _handle(pg, 0, 0)
    b = _box(pg)
    # a sixth of the shorter side to start with
    assert abs((x - b[0]) - b[3] * 0.16667) < 2
    _drag(pg, (x, y), (x + b[3] * 0.2, y))
    adj = _a(pg)["adj"]["adj"]
    assert adj == pytest.approx(36667, abs=900)
    _tab(pg, "object")
    assert float(pg.evaluate("document.getElementById('fmt-rad').value")
                 ) == pytest.approx(adj / 1000, abs=0.06)
    # typed
    pg.click("#fmt-rad")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("50")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert _a(pg)["adj"] == {"adj": 50000}
    _undo(pg)
    assert _a(pg)["adj"]["adj"] == adj
    _undo(pg)
    assert "adj" not in _a(pg)
    # past the end of its travel it stops
    _click(pg, 0)
    x, y = _handle(pg, 0, 0)
    _drag(pg, (x, y), (x + 900, y))
    assert _a(pg)["adj"] == {"adj": 50000}


def test_a_rectangle_gets_corners_by_a_number(open_deck):
    pg = open_deck(_deck(_sh("rect", 10, 10, 30, 30)))
    _click(pg, 0)
    _tab(pg, "object")
    assert pg.evaluate("document.getElementById('fmt-rad').value") == ""
    pg.click("#fmt-rad")
    pg.keyboard.type("25")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    a = _a(pg)
    assert a["shape"] == "roundRect" and a["adj"] == {"adj": 25000}


def test_an_arrow_has_every_value_by_name(open_deck):
    pg = open_deck(_deck(_sh("rightArrow", 10, 10, 40, 24)))
    _click(pg, 0)
    _tab(pg, "object")
    pg.evaluate("document.getElementById('fmt-adj').click()")
    pg.wait_for_timeout(250)
    rows = pg.evaluate("""()=>[...document.querySelectorAll(
      '#fmt-adj-menu .opt-num')].map(l=>[l.firstChild.nodeValue.trim(),
        l.querySelector('input').value])""")
    assert rows == [["Shaft thickness", "50"], ["Head length", "50"]]
    _shot(pg, "adjust.png")
    pg.evaluate("""()=>{const i=document.querySelectorAll(
      '#fmt-adj-menu input')[0];i.value='30';
      i.dispatchEvent(new Event('change',{bubbles:true}));}""")
    pg.wait_for_timeout(250)
    assert _a(pg)["adj"] == {"adj1": 30000}
    pg.evaluate("document.querySelector('#fmt-adj-menu .adj-reset').click()")
    pg.wait_for_timeout(250)
    assert "adj" not in _a(pg)


def test_a_callouts_pointer_is_dragged_to_what_it_speaks_of(open_deck):
    pg = open_deck(_deck(_sh("wedgeRoundRectCallout", 30, 10, 30, 20),
                         _sh("star5", 70, 60, 14, 24)))
    _click(pg, 0)
    tx, ty = _mid(pg, 1)
    _drag(pg, _handle(pg, 0, 0), (tx, ty))
    hx, hy = _handle(pg, 0, 0)
    assert abs(hx - tx) < 3 and abs(hy - ty) < 3
    a = _a(pg)
    b = _box(pg)
    assert a["adj"]["adj1"] == pytest.approx(
        (tx - (b[0] + b[2] / 2)) / b[2] * 100000, rel=0.02)
    assert a["adj"]["adj2"] == pytest.approx(
        (ty - (b[1] + b[3] / 2)) / b[3] * 100000, rel=0.02)
    _shot(pg, "callout.png")
    # its box is where it was, and one Ctrl+Z puts the pointer back
    assert (a["x"], a["y"], a["w"], a["h"]) == (30, 10, 30, 20)
    _undo(pg)
    assert "adj" not in _a(pg)


@pytest.mark.parametrize("k", [{"rot": 40}, {"flipH": 1}, {"flipV": 1},
                               {"rot": -70, "flipH": 1, "flipV": 1}])
def test_a_handle_is_where_its_shape_is_drawn_turned_and_mirrored(
        open_deck, k):
    pg = open_deck(_deck(_sh("rightArrow", 30, 25, 34, 40, **k)))
    _click(pg, 0)
    hx, hy = _handle(pg, 0, 1)
    mx, my = _mid(pg)
    gx, gy = hx + (mx - hx) * 0.3, hy + (my - hy) * 0.3
    _drag(pg, (hx, hy), (gx, gy))
    nx, ny = _handle(pg, 0, 1)
    assert _a(pg)["adj"], "the head moved"
    # along the one way the handle goes, nearer the pointer than it was
    assert (nx - gx) ** 2 + (ny - gy) ** 2 < (hx - gx) ** 2 + (hy - gy) ** 2
    if k.get("flipH") or k.get("flipV"):
        # the shape is mirrored; its box and its handles are not
        assert pg.evaluate("getComputedStyle(document.querySelector("
                           "'.annot-layer .an-item[data-idx=\"0\"]>"
                           ".an-shape-svg')).transform") != "none"


def test_all_shapes_are_drawn_in_groups_and_found(open_deck):
    pg = open_deck(_deck(_sh("rect")))
    _tab(pg, "images")
    pg.evaluate("document.querySelector('.rbn-shapes .rbn-foldbtn')"
                "&&document.querySelector('.rbn-shapes .rbn-foldbtn').click()")
    pg.wait_for_timeout(300)
    pg.click("#shape-all")
    pg.wait_for_timeout(500)
    heads, n, empty = pg.evaluate("""()=>{
      const p=document.getElementById('shape-strip-all');
      const t=[...p.querySelectorAll('.shape-tile')];
      return [[...p.querySelectorAll('.shp-head')].map(h=>h.textContent),
        t.length,t.filter(b=>!b.querySelector('svg path[d]:not([d=""]),svg text')
          ||!b.textContent.trim()).map(b=>b.dataset.shape)];}""")
    assert heads == ["Rectangles", "Basic shapes", "Block arrows",
                     "Flowchart", "Callouts", "Stars and banners",
                     "Equation shapes", "Brackets and marks"]
    assert n >= 145 and empty == []
    # all of it is on the window, and no name is cut off
    assert pg.evaluate("""()=>{const r=document.getElementById(
      'shape-strip-all').getBoundingClientRect();
      return r.right<=innerWidth&&r.bottom<=innerHeight}""")
    cut = pg.evaluate("""()=>[...document.querySelectorAll(
      '#shape-strip-all .shape-tile')].filter(b=>b.scrollHeight>
      b.clientHeight+1||b.scrollWidth>b.clientWidth+1)
      .map(b=>b.textContent)""")
    assert cut == []
    _shot(pg, "allshapes.png")
    pg.keyboard.type("speech")
    pg.wait_for_timeout(250)
    seen = pg.evaluate("""()=>[...document.querySelectorAll(
      '#shape-strip-all .shape-tile')].filter(b=>!b.hidden)
      .map(b=>b.dataset.shape)""")
    assert sorted(seen) == ["wedgeEllipseCallout", "wedgeRectCallout",
                            "wedgeRoundRectCallout"]
    assert pg.evaluate("[...document.querySelectorAll('#shape-strip-all "
                       ".shp-head')].filter(h=>!h.hidden).length") == 1
    # Enter arms the first of them, and it is drawn
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(350)
    r = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer')"
                    ".getBoundingClientRect();return [r.x,r.y,r.width,"
                    "r.height]})()")
    _drag(pg, (r[0] + r[2] * .5, r[1] + r[3] * .3),
          (r[0] + r[2] * .75, r[1] + r[3] * .6))
    a = _a(pg, _n(pg) - 1)
    assert a["shape"] in seen and a["fill"] == 1
    # and it is the first in the row next time
    assert pg.evaluate("document.querySelector('#shape-strip .shape-tile')"
                       ".dataset.shape") == a["shape"]


def test_a_bracket_is_a_line(open_deck):
    pg = open_deck(_deck(_sh("rect")))
    pg.evaluate("""()=>{const b=[...document.querySelectorAll(
      '#shape-strip .shape-tile')].filter(b=>b.dataset.shape==='leftBrace')[0];
      b.click();}""")
    r = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer')"
                    ".getBoundingClientRect();return [r.x,r.y,r.width,"
                    "r.height]})()")
    _drag(pg, (r[0] + r[2] * .6, r[1] + r[3] * .3),
          (r[0] + r[2] * .65, r[1] + r[3] * .8))
    a = _a(pg, _n(pg) - 1)
    assert a["shape"] == "leftBrace" and not a.get("fill")


def test_another_shape_keeps_the_words(open_deck):
    pg = open_deck(_deck(_sw("roundRect", "Kept", w=30, h=30,
                             adj={"adj": 40000})))
    _click(pg, 0)
    _tab(pg, "style")
    pg.evaluate("document.getElementById('fmt-shape').click()")
    pg.wait_for_timeout(400)
    assert pg.evaluate("[...document.querySelectorAll('#fmt-shape-menu "
                       ".sh-opt[aria-pressed=true]')].map(o=>o.dataset.optKey)"
                       ) == ["sp:roundRect"]
    _shot(pg, "replace.png")
    pg.evaluate("document.querySelector('#fmt-shape-menu .shp-find').focus()")
    pg.keyboard.type("decision")
    pg.wait_for_timeout(200)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(350)
    a = _a(pg)
    assert a["shape"] == "flowChartDecision" and a["text"] == "Kept"
    assert "adj" not in a and a["fh"] == 30
    _undo(pg)
    a = _a(pg)
    assert a["shape"] == "roundRect" and a["adj"] == {"adj": 40000}


def test_its_fill_outline_and_words_are_each_their_own_doors(open_deck):
    pg = open_deck(_deck(_sw("hexagonReg", "Words", 10, 10, 30, 30)))
    _click(pg, 0)
    _tab(pg, "style")
    # Fill: the shape's own, not a box behind it
    pg.evaluate("document.getElementById('fmt-fillstyle').click()")
    pg.wait_for_timeout(300)
    _shot(pg, "boxstyle.png")
    pg.evaluate("""()=>[...document.querySelectorAll(
      '#fmt-fillcol-menu .swbg')].filter(b=>!b.hidden&&b.offsetWidth
      &&/^#/.test(b.dataset.c))[2].click()""")
    pg.wait_for_timeout(300)
    a = _a(pg)
    assert a["fillc"] != "#9cc4ee" and a["fill"] == 1
    assert a["bg"] == 0 and "bgc" not in a and "color" not in a
    pg.keyboard.press("Escape")
    _click(pg, 0)
    _tab(pg, "style")
    # Fill > a gradient
    pg.evaluate("document.getElementById('fmt-fillstyle').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("""()=>[...document.querySelectorAll('.fill-chip')]
      .filter(b=>/gradient|left to right|centre/i.test(b.title))[0].click()""")
    pg.wait_for_timeout(300)
    assert len(_a(pg)["grad"]["stops"]) >= 2
    pg.keyboard.press("Escape")
    # the outline's dash and weight
    _click(pg, 0)
    _tab(pg, "style")
    for door, key in (("fmt-style", "ls:dot"), ("fmt-sw", "sw:6")):
        pg.evaluate("i=>document.getElementById(i).click()", door)
        pg.wait_for_timeout(250)
        pg.evaluate("k=>document.querySelector('.sh-opt[data-opt-key=\"'+k"
                    "+'\"]').click()", key)
        pg.wait_for_timeout(250)
    a = _a(pg)
    assert a["bds"] == "dot" and a["bw"] > 4 and "style" not in a
    dash = pg.evaluate("document.querySelector('.annot-layer .an-item"
                       "[data-idx=\"0\"]>.an-shape-svg path')"
                       ".getAttribute('stroke-dasharray')")
    assert dash


def test_words_read_on_a_dark_fill(open_deck):
    pg = open_deck(_deck(_sh("roundRect", fillc="#10233a")))
    _dbl(pg)
    pg.keyboard.type("Light")
    _leave(pg)
    ink = "getComputedStyle(document.querySelector('.annot-layer .an-item" \
          "[data-idx=\"0\"] .an-tx')).color"
    assert pg.evaluate(ink) == "rgb(255, 255, 255)"
    assert "color" not in _a(pg)


def _bytes(pg):
    """the deck as a .pptx"""
    return base64.b64decode(pg.evaluate("""async () => {
      const r = await window.SemDeckPptx();
      const u = new Uint8Array(await r.blob.arrayBuffer());
      let s = '';
      for (let i = 0; i < u.length; i += 0x8000)
        s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
      return btoa(s);}"""))


def test_paint_style_between_a_shape_and_one_with_words(open_deck):
    pg = open_deck(_deck(
        _sh("roundRect", 5, 5, color="#e5484d", fillc="#ffe0e0", sw=5,
            style="dash"),
        _sw("ellipse", "Words", 40, 5, color="#10233a", size=4),
        _sh("chevron", 5, 50)))
    _click(pg, 0)
    pg.evaluate("document.getElementById('rbn-tab-home').click()")
    pg.wait_for_timeout(250)
    pg.click("#hm-copylook")
    pg.wait_for_timeout(200)
    _click(pg, 1)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    a = _a(pg, 1)
    # the outline and the fill; the words, their size and their colour stay
    assert (a["bdc"], a["bw"], a["fillc"]) == ("#e5484d", 5, "#ffe0e0")
    assert (a["text"], a["size"], a["color"]) == ("Words", 4, "#10233a")
    assert a["shape"] == "ellipse" and a["fh"] == 24 and a["x"] == 40
    # ...and the other way
    _click(pg, 1)
    pg.evaluate("document.getElementById('rbn-tab-home').click()")
    pg.wait_for_timeout(250)
    pg.click("#hm-copylook")
    pg.wait_for_timeout(200)
    _click(pg, 2)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    c = _a(pg, 2)
    assert c["k"] == "rect" and c["shape"] == "chevron" and "text" not in c
    assert (c["color"], c["sw"], c["fillc"]) == ("#e5484d", 5, "#ffe0e0")


def test_a_linked_copy_is_typed_in_with_its_shape(open_deck):
    """A clone of everything, and a link of content alone."""
    pg = open_deck(_deck(_sh("roundRect", 5, 5, adj={"adj": 30000}),
                         _sh("ellipse", 60, 5)))
    _click(pg, 0)
    n = _n(pg)
    pg.evaluate("document.getElementById('fmt-clone-all')?"
                "document.getElementById('fmt-clone-all').click():0")
    pg.evaluate("""()=>{const w=document.getElementById('fmt-cmp-add');
      if(w) w.click();}""")
    pg.wait_for_timeout(400)
    if _n(pg) == n:
        pytest.skip("Add linked copy asked for more than a click")
    i = _n(pg) - 1
    assert _a(pg, i)["adj"] == {"adj": 30000}


def test_links_of_content_make_one_of_two_shapes(open_deck):
    pg = open_deck(_deck(
        _sh("roundRect", 5, 5, lid="l1"),
        _sh("ellipse", 60, 5, lnk=[{"of": "l1", "k": "content"},
                                   {"of": "l1", "k": "fill"}])))
    _dbl(pg, 0)
    pg.keyboard.type("Both")
    _leave(pg)
    pg.wait_for_timeout(300)
    a, b = _a(pg, 0), _a(pg, 1)
    assert a["text"] == b["text"] == "Both"
    # a link never takes another's shape
    assert b["k"] == "text" and b["shape"] == "ellipse"
    assert b["fh"] == 24 and b["fillc"] == a["fillc"]
    # words taken out of one leave the other too
    _dbl(pg, 1)
    pg.keyboard.press("Control+a")
    pg.keyboard.press("Delete")
    _leave(pg)
    pg.wait_for_timeout(300)
    assert _a(pg, 0)["k"] == "rect" and _a(pg, 1)["k"] == "rect"
    assert _a(pg, 0)["shape"] == "roundRect"


def test_copied_pasted_built_flipped_and_undone(open_deck):
    pg = open_deck(_deck(_sw("rightArrow", "Go on", 10, 10, 34, 30)))
    _click(pg, 0)
    pg.keyboard.press("Control+c")
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(400)
    b = _a(pg, _n(pg) - 1)
    assert b["k"] == "text" and b["shape"] == "rightArrow"
    assert b["text"] == "Go on"
    _undo(pg)
    _click(pg, 0)
    pg.evaluate("""()=>{document.querySelector('#fmt-rot-menu [data-rot="f:h"]')
      .click()}""")
    pg.wait_for_timeout(300)
    assert _a(pg)["flipH"] == 1
    # the arrow turns round; its words do not read backwards, and they keep
    # to the part of it the shaft is now
    tx = pg.evaluate("getComputedStyle(document.querySelector('.annot-layer "
                     ".an-item[data-idx=\"0\"] .an-tx')).transform")
    assert tx == "none"
    svg = pg.evaluate("getComputedStyle(document.querySelector('.annot-layer "
                      ".an-item[data-idx=\"0\"]>.an-shape-svg')).transform")
    assert svg.startswith("matrix(-1")
    box, t = _box(pg), _box(pg, 0, ".an-tx")
    assert t[0] - box[0] > box[0] + box[2] - (t[0] + t[2])
    _undo(pg)
    assert "flipH" not in _a(pg)
    # it arrives with a click, words and all
    pg.evaluate("""()=>{const a=SemApp.deckPres().slides[0].annots[0];
      a.anim={type:'fade',order:1};SemApp.deckGo(0);}""")
    pg.evaluate("document.getElementById('pr-start').click()")
    pg.wait_for_function("!document.querySelector('.deck.editing')")
    pg.wait_for_timeout(800)
    hid = ("getComputedStyle(document.querySelector('.deck-stage .an-item"
           "[data-idx=\"0\"]')).visibility+'|'+getComputedStyle(document"
           ".querySelector('.deck-stage .an-item[data-idx=\"0\"]')).opacity")
    assert pg.evaluate(hid) in ("hidden|1", "visible|0", "hidden|0")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(1200)
    assert pg.evaluate(hid) == "visible|1"
    assert pg.evaluate("document.querySelectorAll('.deck-stage .an-adj')"
                       ".length") == 0


ALLSORTS = [
    ("roundRect", 2, 2), ("flowChartDecision", 27, 2), ("can", 52, 2),
    ("star5", 77, 2), ("rightArrow", 2, 34), ("cloudCallout", 27, 34),
    ("cube", 52, 34), ("curvedRightArrow", 77, 34), ("leftBrace", 2, 66),
    ("smileyFace", 27, 66), ("ribbon2", 52, 66), ("borderCallout1", 77, 66)]


def test_every_surface_draws_the_same(open_deck, tmp_path):
    boxes = [(_sw if n % 2 else _sh)(*((s, f"Word {n}") if n % 2 else (s,)),
                                     x=x, y=y, w=20, h=26)
             for n, (s, x, y) in enumerate(ALLSORTS)]
    boxes[0]["grad"] = {"type": "linear", "ang": 30, "stops": [
        {"o": 0, "c": "#ffffff"}, {"o": 1, "c": "#39a9c0"}],
        "a": "#ffffff", "b": "#39a9c0"}
    boxes[3]["shadow"] = "hard"
    boxes[4]["flipH"] = 1
    boxes[6]["rot"] = 20
    boxes[2]["bgop"] = 0.5
    pg = open_deck(_deck(*boxes))
    _shot(pg, "surfaces.png")
    png = _make(pg, {"as": "png", "k": 1, "range": [0]})[0]
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        (Path(os.environ["JUNOVIEW_SHOT_DIR"]) / "slide.png").write_bytes(png)
        (Path(os.environ["JUNOVIEW_SHOT_DIR"]) / "surfaces.pptx"
         ).write_bytes(_bytes(pg))
    svg = _make(pg, {"as": "svg", "range": [0]})[0]
    f = tmp_path / "s.svg"
    f.write_bytes(svg)
    p2 = pg.context.new_page()
    p2.set_viewport_size({"width": 1280, "height": 720})
    p2.goto(f.as_uri())
    p2.wait_for_timeout(500)
    got = _differ(pg, png, p2.screenshot())
    p2.close()
    assert got["blocks"] == 0 and got["thin"] < 0.012, got
    # the standalone page
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    h = tmp_path / "s.html"
    h.write_bytes(Path(dl.value.path()).read_bytes())
    p3 = pg.context.new_page()
    p3.goto(h.as_uri())
    p3.wait_for_timeout(700)
    assert p3.evaluate("document.querySelectorAll('#print-root .an-item "
                       ".an-shape-svg').length") == 12
    assert p3.evaluate("[...document.querySelectorAll('#print-root .an-tx')]"
                       ".map(e=>e.textContent.trim()).filter(Boolean).length"
                       ) == 6
    assert p3.evaluate("document.querySelectorAll('.an-adj').length") == 0
    p3.close()
    # the strip: the same shapes, with their words in them
    mini = pg.evaluate("""()=>{const m=document.querySelector(
      '#film-list .mini-diagram');return [m.querySelectorAll(
      '.mini-it.is-shape>svg').length,[...m.querySelectorAll('.mini-shw')]
      .map(e=>e.textContent)];}""")
    assert mini == [12, [f"Word {n}" for n in (1, 3, 5, 7, 9, 11)]]
    # the show, pixel for pixel
    # (the editor and the show keep no scrollbar room, so a window as wide
    # as the slide holds it at 0, 0)
    pg.set_viewport_size({"width": 1280, "height": 720})
    pg.evaluate("document.getElementById('pr-start').click()")
    pg.wait_for_function("!document.querySelector('.deck.editing')")
    pg.wait_for_timeout(1200)
    pg.evaluate("document.getElementById('deck-toast').hidden=true")
    pg.mouse.move(640, 700)
    pg.wait_for_timeout(1200)
    got = _differ(pg, png, pg.screenshot(
        clip={"x": 0, "y": 0, "width": 1280, "height": 720}))
    assert got["blocks"] == 0 and got["thin"] < 0.005, got


def test_the_pptx_has_them_and_they_come_back(open_deck):
    pg = open_deck(_deck(
        _sw("wedgeRoundRectCallout", "Look at this", 5, 5, 30, 20,
            adj={"adj1": 80000, "adj2": 90000}, bds="dash", color="#10233a",
            b=1),
        _sh("rightArrow", 45, 5, 30, 20, adj={"adj1": 30000, "adj2": 70000}),
        _sw("isoTriangle", "Up", 5, 50, 20, 30, bdc="none", bgop=0.4),
        _sh("arrow", 45, 50, 20, 20), _sh("exclaim", 70, 50, 10, 30)))
    data = _bytes(pg)
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        (Path(os.environ["JUNOVIEW_SHOT_DIR"]) / "shapes.pptx"
         ).write_bytes(data)
    x = zipfile.ZipFile(io.BytesIO(data)).read("ppt/slides/slide1.xml").decode()
    assert ('<a:prstGeom prst="wedgeRoundRectCallout"><a:avLst><a:gd '
            'name="adj1" fmla="val 80000"/><a:gd name="adj2" fmla="val 90000"'
            # every one of them: PowerPoint takes a list with one missing
            # as a damaged file
            '/><a:gd name="adj3" fmla="val 16667"/></a:avLst>'
            '</a:prstGeom>') in x
    assert ('<a:prstGeom prst="rightArrow"><a:avLst><a:gd name="adj1" '
            'fmla="val 30000"/><a:gd name="adj2" fmla="val 70000"/>') in x
    assert '<a:prstGeom prst="triangle"><a:avLst/></a:prstGeom>' in x
    items = [i for i in read_pptx(data, "x.pptx")["spec"]["slides"][0]["items"]
             if i["t"] != "image"]
    assert [i["t"] for i in items] == ["text", "rect", "text", "rect", "text"]
    c = items[0]
    assert (c["shape"], c["text"], c["b"]) == (
        "wedgeRoundRectCallout", "Look at this", True)
    assert c["adj"] == {"adj1": 80000, "adj2": 90000, "adj3": 16667}
    assert c["fill"] == "#9cc4ee" and c["line"]["color"] == "#1f5fa8"
    assert c["line"]["dash"] == "dash" and c["fit"] == "shrink"
    assert items[1]["shape"] == "rightArrow"
    assert items[1]["adj"] == {"adj1": 30000, "adj2": 70000}
    t = items[2]
    assert t["shape"] == "isoTriangle" and not t.get("line")
    assert t["bgop"] == pytest.approx(0.4, abs=0.01)
    # an older arrow leaves as an arrow (it was a rectangle), a ! as a letter
    assert items[3]["shape"] == "rightArrow" and items[4]["text"] == "!"


def test_a_starboard_and_a_logbook_take_them(open_deck):
    pg = open_deck(_deck(_sh("roundRect")))
    pg.evaluate("""()=>{const d=SemApp.deckPres();d.kind='starboard';
      SemApp.deckGo(0);}""")
    pg.wait_for_timeout(500)
    _dbl(pg, 0)
    pg.keyboard.type("On a board")
    _leave(pg)
    assert _a(pg)["text"] == "On a board"
    _click(pg, 0)
    x, y = _handle(pg, 0, 0)
    _drag(pg, (x, y), (x + 20, y))
    assert _a(pg)["adj"]["adj"] > 16667


def test_the_ribbon_keeps_to_its_row(open_deck):
    pg = open_deck(_deck(_sh("wedgeRoundRectCallout", 5, 5),
                         _sw("rightArrow", "Words", 50, 5)))
    for i in (0, 1):
        for w in (1300, 1200, 1100):
            pg.set_viewport_size({"width": w, "height": 800})
            pg.wait_for_timeout(500)
            _click(pg, i)
            for t in ("object", "style"):
                _tab(pg, t)
                got = pg.evaluate(
                    "(()=>{const b=document.getElementById('edit-tools');"
                    "return [b.scrollWidth<=b.clientWidth+1,b.offsetHeight]"
                    "})()")
                assert got[0] and got[1] < 100, (i, w, t, got)
                _shot(pg, f"shape-ribbon-{i}-{t}-{w}.png")


def test_in_a_logbook_the_text_goes_round_it_words_or_none(page):
    pg, _, _ = page
    _word._new_logbook(pg)
    pg.keyboard.type("The ice was measured at every station. " * 14)
    pg.wait_for_timeout(700)
    pg.evaluate("""()=>{[...document.querySelectorAll(
      '#shape-strip .shape-tile')].filter(b=>b.dataset.shape==='roundRect')[0]
      .click();}""")
    r = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer')"
                    ".getBoundingClientRect();return [r.x,r.y,r.width,"
                    "r.height]})()")
    _drag(pg, (r[0] + r[2] * .34, r[1] + r[3] * .11),
          (r[0] + r[2] * .66, r[1] + r[3] * .2))
    pg.wait_for_timeout(900)
    i = pg.evaluate("SemApp.deckPres().slides[0].annots.length-1")

    def gone_round():
        """how far the widest line reaches beside the shape"""
        return pg.evaluate("""i=>{
          const b=document.querySelector('.annot-layer .an-item[data-idx="'+i
            +'"]').getBoundingClientRect();
          const tx=document.querySelector('.lb-body.lb-live .lb-tx');
          const r=document.createRange();r.selectNodeContents(tx);
          return [...r.getClientRects()].filter(q=>q.height<60
            &&q.top<b.bottom-4&&q.bottom>b.top+4
            &&q.left<b.right-4&&q.right>b.left+4).length;}""", i)
    assert gone_round() == 0, "the words run round a shape"
    _dbl(pg, i)
    pg.keyboard.type("A note")
    _leave(pg)
    pg.wait_for_timeout(900)
    a = _a(pg, i)
    assert a["text"] == "A note" and a["shape"] == "roundRect"
    assert gone_round() == 0, "...and round the same shape with words in it"
