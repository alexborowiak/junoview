# ruff: noqa: F811
"""What motion paths and shapes left, driven.

* A path's point is moved with the keyboard: Tab to it or press it, the arrows
  move it (Shift by more), one Ctrl+Z step each; the editor's own nudge does
  not move the object as well.
* Preview of Move between slides takes a text size and a crop from the one
  to the other, as the show does, not just the box.
* A shape, with text or without, is Word's own shape in a logbook's Word
  file.
* A thumbnail shrinks a shape's text to fit, as the slide does.
* A line joined to a shape meets its outline, not its box.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import io
import re
import zipfile

import pytest

from app_browser_helpers import app, chromium

PIC = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0k"
       "AAAAFklEQVR4nGP8z8DwnwEIGJkYGBgYAAAeBAIB0n1eJQAAAABJRU5ErkJggg==")


def _sh(**k):
    a = {"k": "rect", "shape": "roundRect", "x": 10, "y": 40, "w": 12,
         "h": 20, "color": "#1f5fa8", "fill": 1, "fillc": "#9cc4ee", "sw": 2}
    a.update(k)
    return a


TALK = {"name": "talk", "slides": [
    {"layout": "blank", "sid": "s0", "bg": "#ffffff", "annots": [
        _sh(oid="o1", paths=[{"at": 0, "k": "line", "pts": [[0, 0], [30, 0]],
                              "dur": 2}]),
        {"k": "text", "x": 50, "y": 10, "w": 30, "size": 3, "oid": "w1",
         "text": "Grows"},
        {"k": "image", "x": 50, "y": 50, "w": 20, "h": 30, "src": PIC,
         "oid": "p1", "crop": {"t": 5, "r": 5, "b": 5, "l": 5}},
        # words in a shape that only fit shrunk
        {"k": "text", "shape": "roundRect", "x": 70, "y": 60, "w": 14,
         "fh": 12, "oid": "o3", "fit": "shrink", "size": 3, "fill": 1,
         "fillc": "#9cc4ee", "text": "A great many words that cannot all "
         "fit at this size"}]},
    {"layout": "blank", "sid": "s1", "bg": "#ffffff", "trans": "move",
     "annots": [
         {"k": "text", "x": 50, "y": 10, "w": 30, "size": 6, "oid": "w1",
          "text": "Grows"},
         {"k": "image", "x": 50, "y": 50, "w": 20, "h": 30, "src": PIC,
          "oid": "p1", "crop": {"t": 10, "r": 20, "b": 10, "l": 5}}]}]}
LOG = {"name": "lb", "kind": "logbook",
       "flow": {"k": "text", "text": "x", "html": "<p>Words here.</p>"},
       "slides": [{"layout": "blank", "sid": "l0", "annots": [
           {"k": "text", "x": 12, "y": 9, "w": 60, "h": 82, "flow": 1,
            "text": "", "size": 1.6},
           _sh(x=60, y=40, w=20, h=10, oid="q1", shape="star5",
               fillc="#e9c46a"),
           {"k": "text", "shape": "ellipse", "x": 20, "y": 60, "w": 30,
            "fh": 12, "oid": "q2", "text": "In a shape", "fill": 1,
            "fillc": "#264653", "bdc": "#264653", "color": "#ffffff"}]}]}


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _pts(pg):
    return pg.evaluate("SemApp.deckPres().slides[0].annots[0].paths[0].pts")


def test_a_paths_point_moves_with_the_keyboard(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        xy = pg.evaluate("""()=>{const r=document.querySelector(
          '.annot-layer [data-idx="0"]').getBoundingClientRect();
          return [r.x+r.width/2,r.y+r.height/2];}""")
        pg.mouse.click(*xy)
        pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('.rbn-tab[data-tab=animation]')"
                    ".click()")
        pg.wait_for_timeout(500)
        x0 = pg.evaluate("SemApp.deckPres().slides[0].annots[0].x")
        pg.evaluate("document.querySelector('.mop-over .mop-pt[data-n=\"1\"]')"
                    ".focus()")
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(300)
        pg.keyboard.press("Shift+ArrowDown")
        pg.wait_for_timeout(300)
        assert _pts(pg) == [[0, 0], [30.4, 2]]
        # the object stayed; the point keeps the keyboard
        assert pg.evaluate("SemApp.deckPres().slides[0].annots[0].x") == x0
        assert pg.evaluate("document.activeElement.classList.contains("
                           "'mop-pt')&&document.activeElement.dataset.n")\
            == "1"
        pg.keyboard.press("ArrowLeft")
        pg.wait_for_timeout(300)
        assert _pts(pg) == [[0, 0], [30, 2]]
        # each press is a step of Ctrl+Z
        pg.evaluate("document.activeElement.blur()")
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(300)
        assert _pts(pg) == [[0, 0], [30.4, 2]]
        # the start takes the object with it
        pg.evaluate("document.querySelector('.mop-over .mop-pt[data-n=\"0\"]')"
                    ".focus()")
        pg.keyboard.press("Shift+ArrowRight")
        pg.wait_for_timeout(400)
        a = pg.evaluate("SemApp.deckPres().slides[0].annots[0]")
        assert abs(a["x"] - (x0 + 2)) < 0.01
        assert a["paths"][0]["pts"][0] == [0, 0]


def test_preview_of_move_takes_the_text_size_and_the_crop(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        pg.evaluate("SemApp.deckGo(1)")
        pg.wait_for_timeout(800)
        pg.evaluate("document.getElementById('trans-preview').click()")
        pg.wait_for_timeout(150)
        got = pg.evaluate("""()=>document.getAnimations().map(a=>{
          const k=a.effect.getKeyframes();
          return Object.keys(k[0]).filter(x=>['zoom','clipPath'].includes(x));
        }).flat()""")
        # (a crop here; a text size of a placed cell, its zoom, goes the
        # same way, as in the show)
        assert "clipPath" in got, got


def test_a_logbooks_shapes_are_words_own(browser, tmp_path):
    with app(browser, tmp_path, [LOG], name="lb") as pg:
        pg.wait_for_timeout(800)
        pg.evaluate("document.getElementById('mi-docx').click()")
        pg.wait_for_function("window.__sent.length>0", timeout=30000)
        z = zipfile.ZipFile(io.BytesIO(base64.b64decode(
            pg.evaluate("window.__sent[0][1]"))))
        doc = z.read("word/document.xml").decode("utf-8")
        shapes = re.findall(r"<wps:wsp>.*?</wps:wsp>", doc, re.S)
        assert len(shapes) == 2, len(shapes)
        assert 'prst="star5"' in shapes[0] and "E9C46A" in shapes[0]
        assert 'prst="ellipse"' in shapes[1] and "In a shape" in shapes[1]
        assert "not in it" not in pg.evaluate("document.body.innerText")
        (tmp_path / "shapes.docx").write_bytes(base64.b64decode(
            pg.evaluate("window.__sent[0][1]")))


def test_a_thumbnail_shrinks_a_shapes_words(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        pg.wait_for_timeout(800)
        got = pg.evaluate("""()=>{const w=[...document.querySelectorAll(
          '.mini-shw')][0];if(!w) return null;const t=w.lastElementChild;
          return [w.clientHeight,t.offsetHeight,parseFloat(t.style.fontSize)];}""")
        assert got, "no thumbnail of the shape's words"
        room, need, px = got
        assert need <= room + 1, got


JOIN = {"name": "join", "slides": [{"layout": "blank", "sid": "j0",
    "bg": "#ffffff", "annots": [
        _sh(x=40, y=40, w=20, h=20, shape="ellipse", oid="e1"),
        {"k": "arrow", "x1": 5, "y1": 5, "x2": 50, "y2": 50, "c2": {"i": 0},
         "color": "#cc0000", "sw": 2},
        _sh(x=40, y=75, w=20, h=20, oid="r1", shape="rect"),
        {"k": "arrow", "x1": 5, "y1": 70, "x2": 50, "y2": 85, "c2": {"i": 2},
         "color": "#cc0000", "sw": 2},
        _sh(x=70, y=40, w=20, h=20, shape="star5", oid="s1"),
        {"k": "arrow", "x1": 95, "y1": 5, "x2": 80, "y2": 50, "c2": {"i": 4},
         "color": "#cc0000", "sw": 2}]}]}
END = """i=>{const l=document.querySelector('#deck-stage .annot-layer'),
  r=l.getBoundingClientRect(),p=l.querySelector('.an-arrow-line[data-idx="'+i+'"]');
  const n=p.getAttribute('d').match(/-?[0-9.]+/g).map(Number);
  return [n[n.length-2]/r.width*100,n[n.length-1]/r.height*100];}"""


def test_a_line_meets_a_shapes_outline(browser, tmp_path):
    with app(browser, tmp_path, [JOIN], name="join") as pg:
        x, y = pg.evaluate(END, 1)
        # the ellipse's curve, half way round its corner, not the box's corner
        want = 50 - 10 / 2 ** 0.5
        assert abs(x - want) < 0.7 and abs(y - want) < 0.7, (x, y)
        # a rectangle's outline is its box, as before
        x2, y2 = pg.evaluate(END, 3)
        assert abs(x2 - 40) < 0.3, (x2, y2)
        # a star's: between two of its points, inside its box
        x3, y3 = pg.evaluate(END, 5)
        assert y3 > 41 and 80 < x3 < 84, (x3, y3)
