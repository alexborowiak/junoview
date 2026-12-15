# ruff: noqa: F811
"""A picture resized with Lock aspect ratio off takes its box's shape, in
a real Chromium.

* Dragged by its bottom handle, a picture drawn in its own shape inside a
  taller box (bands above and below) starts from the picture as seen, so
  the first move does not jump, and from then on fills its box: stretched,
  not banded.
* Lock aspect ratio turned on puts a stretched picture back in its own
  shape, as wide as it is.
* A picture never resized keeps the look it had.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium
from test_file_size_in_a_browser import _noise_png

#: twice as wide as it is tall
PIC = _noise_png(80, 40, 7)
#: a box far taller than the picture: bands above and below it
TALK = {"name": "talk", "slides": [{"layout": "blank", "sid": "s0",
                                    "annots": [
    {"k": "image", "x": 20, "y": 10, "w": 40, "h": 70, "src": PIC},
    {"k": "image", "x": 70, "y": 10, "w": 20, "h": 60, "src": PIC}]}]}
A0 = "SemApp.deckPres().slides[0].annots[0]"
FIT = """i=>getComputedStyle(document.querySelector(
  '.annot-layer [data-idx="'+i+'"] .an-imgel')).objectFit"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _box(pg, i):
    return pg.evaluate("""i=>{const r=document.querySelector(
      '.annot-layer [data-idx="'+i+'"]').getBoundingClientRect();
      return [r.x,r.y,r.width,r.height];}""", i)


def test_a_free_resize_stretches_the_picture(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        pg.wait_for_function("""()=>[...document.querySelectorAll(
          '.annot-layer .an-imgel')].every(i=>i.naturalWidth>0)""")
        x, y, w, h = _box(pg, 0)
        assert pg.evaluate(FIT, 0) == "contain"
        pg.mouse.click(x + w / 2, y + h / 2)
        pg.wait_for_timeout(300)
        # the picture as seen: as wide as the box, half as tall, centred
        seen_top = y + (h - w / 2) / 2
        hx, hy = pg.evaluate("""()=>{const r=document.querySelector(
          '.annot-layer [data-idx="0"] .an-rs-s').getBoundingClientRect();
          return [r.x+r.width/2,r.y+r.height/2];}""")
        pg.mouse.move(hx, hy)
        pg.mouse.down()
        pg.mouse.move(hx, hy + 4, steps=2)
        # the first move: the box is the picture as seen, give or take the
        # four pixels moved
        bx, by, bw, bh = _box(pg, 0)
        assert by == pytest.approx(seen_top, abs=2)
        assert bh == pytest.approx(w / 2 + 4, abs=3)
        pg.mouse.move(hx, hy + 40, steps=6)
        pg.mouse.up()
        pg.wait_for_timeout(400)
        assert pg.evaluate(A0 + ".stretch") == 1
        assert pg.evaluate(FIT, 0) == "fill"
        bx, by, bw, bh = _box(pg, 0)
        # taller than the picture's own shape: stretched, not banded
        assert bh > bw / 2 + 25
        # Lock aspect ratio starts on for a picture: let go, the stretched
        # shape stays; on again, it is back in its own shape, as wide as
        # it is
        pg.evaluate("document.querySelector('.rbn-tab[data-tab=object]')"
                    ".click()")
        pg.wait_for_timeout(400)
        pg.evaluate("document.getElementById('fmt-lockar').click()")
        pg.wait_for_timeout(400)
        assert pg.evaluate(A0 + ".lockar") == 0
        assert pg.evaluate(A0 + ".stretch") == 1
        pg.evaluate("document.getElementById('fmt-lockar').click()")
        pg.wait_for_timeout(400)
        assert pg.evaluate(A0 + ".lockar") == 1
        assert pg.evaluate(A0 + ".stretch") is None
        bx, by, bw2, bh2 = _box(pg, 0)
        assert bw2 == pytest.approx(bw, abs=1)
        assert bh2 == pytest.approx(bw2 / 2, abs=2)
        # the picture never resized keeps the look it had
        assert pg.evaluate(FIT, 1) == "contain"
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(400)
        assert pg.evaluate(A0 + ".stretch") == 1
