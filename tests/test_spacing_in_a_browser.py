# ruff: noqa: F811
"""Design > Spacing, pressed on real slides.

Tight, Normal and Airy change the gaps and keep the layout: a heading stays
where it is, columns stay columns, a caption stays under its figure, a label
on its picture and an arrow on what it joins. What is on top of each other is
put in order. The rows and columns themselves are run in
tests/test_spacing.py. Opt-in like every Chromium check
(``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import struct
import zlib

import pytest

from app_browser_helpers import app, chromium, need_browser

DECK = "window.SemDeckParse(window.SemDeckFileHtml()).presentations[0]"
TOAST = "document.querySelector('#deck-toast').textContent"
# what shows of each object, in per cent of the page
SEEN = """()=>{const l=document.querySelector('#deck-stage .annot-layer'),
  L=l.getBoundingClientRect(),o={};
  l.querySelectorAll('.an-item[data-idx]').forEach(e=>{
    const r=e.getBoundingClientRect();
    o[e.dataset.idx]=[(r.left-L.left)/L.width*100,(r.top-L.top)/L.height*100,
      (r.right-L.left)/L.width*100,(r.bottom-L.top)/L.height*100];});
  return o;}"""
# a 16:9 page is 339 mm by 191; Tight is a gap of 4 mm, and so on
X, Y = 339 / 100, 191 / 100
GAP = {"tight": 4.07, "normal": 7.63, "airy": 12.72}


@pytest.fixture(scope="module")
def browser():
    need_browser()
    with chromium() as b:
        yield b


def _png(w, h):
    """a flat picture, w by h"""
    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body)))
    raw = b"".join(b"\0" + b"\x40\x80\xa0" * w for _ in range(h))
    data = (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(data).decode()


def _text(words, x, y, w, style=None, **kw):
    size = {"h1": 5.2, "h2": 3.8, "caption": 2.0}.get(style, 2.8)
    a = {"k": "text", "text": words, "x": x, "y": y, "w": w, "size": size,
         **kw}
    if style:
        a["style"] = style
    return a


def _pic(x, y, w, h, **kw):
    return {"k": "image", "x": x, "y": y, "w": w, "h": h,
            "src": _png(int(w * X), int(h * Y)), **kw}


WORDS = ("More than 90 % of the extra heat ends up in the ocean, "
         "and most of it in the top 700 m.")
HEAD = ("The heading", 6, 6, 88, "h1")


def _slides(*slides):
    return [{"name": "talk", "slides": [
        {"layout": "blank", "panes": [], "sid": f"s{i}", "annots": s}
        for i, s in enumerate(slides)]}]


def _press(pg, which):
    pg.evaluate("document.querySelector('#rbn-tab-design').click()")
    pg.evaluate("w=>document.querySelector(`[data-tidy=\"${w}\"]`).click()",
                which)
    pg.wait_for_timeout(350)


def _annots(pg, n=0):
    return pg.evaluate(f"{DECK}.slides[{n}].annots")


def _go(pg, n):
    pg.evaluate("n=>SemApp.deckGo(n)", n)
    pg.wait_for_timeout(300)


def test_a_slide_keeps_its_layout_and_its_gaps_change(browser, tmp_path):
    slide = [_text(*HEAD), _pic(20, 24, 60, 50),
             _text("Figure 1: heat", 20, 80, 60, "caption")]
    with app(browser, tmp_path, _slides(slide)) as pg:
        pg.wait_for_timeout(500)
        before = _annots(pg)
        for which in ("tight", "normal", "airy"):
            _press(pg, which)
            at, g = pg.evaluate(SEEN), GAP[which]
            # the heading has not moved, and the picture is its size
            assert [round(v, 1) for v in at["0"][:3]] == [6, 6, 94]
            assert abs(at["1"][2] - at["1"][0] - 60) < 0.2
            assert abs((at["1"][1] - at["0"][3]) * Y - g) < 0.3
            assert abs((at["2"][1] - at["1"][3]) * Y - g / 2) < 0.3
            assert pg.evaluate(TOAST).startswith("Spaced ")
        after = _annots(pg)
        _press(pg, "airy")
        assert pg.evaluate(TOAST) == "Already spaced like that"
        assert _annots(pg) == after
        # one press, one step
        for _ in range(3):
            pg.keyboard.press("Control+z")
            pg.wait_for_timeout(200)
        assert _annots(pg) == before


def test_two_columns_stay_two_and_nothing_overlaps(browser, tmp_path):
    slide = [_text(*HEAD), _text("After", 54, 22, 40, "h2"),
             _text(WORDS, 54, 34, 40, "body"), _text("Before", 6, 22, 40, "h2"),
             _text(WORDS, 6, 34, 40, "body")]
    with app(browser, tmp_path, _slides(slide)) as pg:
        pg.wait_for_timeout(500)
        for which in ("tight", "airy"):
            _press(pg, which)
            at = pg.evaluate(SEEN)
            assert abs(at["3"][0] - 6) < 0.1 and abs(at["1"][2] - 94) < 0.1
            # Before is on the left, each heading over its own words
            for h, t in (("3", "4"), ("1", "2")):
                assert abs(at[h][0] - at[t][0]) < 0.1
                assert 0 < (at[t][1] - at[h][3]) * Y < GAP[which]
            assert abs((at["1"][0] - at["3"][2]) * X - GAP[which]) < 0.3
            assert abs(at["1"][1] - at["3"][1]) < 0.1


def test_words_beside_a_table_or_a_picture(browser, tmp_path):
    table = {"k": "table", "x": 54, "y": 26, "w": 40, "h": 36, "size": 2.2,
             "rows": [["a", "b"], ["1", "2"], ["3", "4"]]}
    label = [_text(*HEAD), _pic(10, 24, 80, 60),
             _text("Gulf Stream", 20, 34, 16, "caption")]
    with app(browser, tmp_path, _slides(
            [_text(*HEAD), _text(WORDS, 6, 24, 42, "body"), table],
            label)) as pg:
        pg.wait_for_timeout(500)
        _press(pg, "tight")
        a = _annots(pg)
        # the table is as tall as it was, and level with the words
        assert a[2]["h"] == 36 and abs(a[2]["y"] - a[1]["y"]) < 0.1
        _go(pg, 1)
        _press(pg, "tight")
        pic, words = _annots(pg, 1)[1:]
        # the label is where it was on the picture
        assert abs((words["x"] - pic["x"]) - 10) < 0.1
        assert abs((words["y"] - pic["y"]) - 10) < 0.1


def test_arrows_stay_on_what_they_join(browser, tmp_path):
    boxes = [{"k": "rect", "x": 6 + 30 * i, "y": 40, "w": 14, "h": 16}
             for i in range(3)]
    joins = [{"k": "arrow", "x1": 20, "y1": 48, "x2": 36, "y2": 48, "sw": 2,
              "c1": {"i": 1}, "c2": {"i": 2}},
             # a loose one, from beside one box to beside the next
             {"k": "arrow", "x1": 52, "y1": 48, "x2": 64, "y2": 48, "sw": 2}]
    with app(browser, tmp_path,
             _slides([_text(*HEAD), *boxes, *joins])) as pg:
        pg.wait_for_timeout(500)
        _press(pg, "tight")
        a = _annots(pg)
        assert [b["w"] for b in a[1:4]] == [14, 14, 14]
        assert a[4]["c1"] == {"i": 1} and a[4]["c2"] == {"i": 2}
        # there is room for the arrows, and the loose one is between its two
        gap = (a[3]["x"] - a[2]["x"] - 14) * X
        assert 12 < gap < 16
        assert a[2]["x"] + 14 < a[5]["x1"] < a[5]["x2"] < a[3]["x"]
        assert a[5]["y1"] == a[5]["y2"]


def test_what_is_locked_stays_and_a_pile_is_put_in_order(browser, tmp_path):
    with app(browser, tmp_path, _slides(
            [_text(*HEAD, lock=1), _pic(20, 30, 60, 40)],
            [_text(*HEAD), _pic(30, 30, 40, 40), _pic(34, 34, 40, 40),
             _pic(38, 38, 40, 40)],
            [_text(*HEAD)])) as pg:
        pg.wait_for_timeout(500)
        _press(pg, "normal")
        at = pg.evaluate(SEEN)
        assert [round(v, 1) for v in at["0"][:3]] == [6, 6, 94]
        assert abs((at["1"][1] - at["0"][3]) * Y - GAP["normal"]) < 0.3
        _go(pg, 1)
        _press(pg, "normal")
        a = _annots(pg, 1)
        assert a[0]["y"] == 6

        def apart(p, q):
            return (p["x"] + p["w"] <= q["x"] or q["x"] + q["w"] <= p["x"]
                    or p["y"] + p["h"] <= q["y"] or q["y"] + q["h"] <= p["y"])
        assert all(apart(a[i], a[j]) for i, j in ((1, 2), (1, 3), (2, 3)))
        _press(pg, "normal")
        assert pg.evaluate(TOAST) == "Already spaced like that"
        # one thing has no gaps
        _go(pg, 2)
        _press(pg, "normal")
        assert pg.evaluate(TOAST) == "There are no gaps to change on this slide"


def test_layout_ideas_offers_the_spacings_that_change_something(
        browser, tmp_path):
    cards = ("()=>[...document.querySelectorAll('#lay-ideas .li-lab')]"
             ".map(e=>e.textContent)")
    slide = [_text(*HEAD), _text(WORDS, 6, 24, 42, "body"),
             _pic(54, 24, 40, 40)]
    with app(browser, tmp_path, _slides(slide)) as pg:
        pg.wait_for_timeout(500)
        pg.evaluate("document.querySelector('#hm-lay-ideas').click()")
        pg.wait_for_timeout(400)
        assert pg.evaluate(cards)[:3] == [
            "Spacing: Tight", "Spacing: Normal", "Spacing: Airy"]
        pg.evaluate("document.querySelector('#lay-ideas .li-card').click()")
        pg.wait_for_timeout(400)
        by_card = _annots(pg)
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(300)
        _press(pg, "tight")
        assert _annots(pg) == by_card
        pg.evaluate("document.querySelector('#hm-lay-ideas').click()")
        pg.wait_for_timeout(400)
        assert pg.evaluate(cards)[:2] == ["Spacing: Normal", "Spacing: Airy"]
