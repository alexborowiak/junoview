"""Marks (48q-marks.js): a circle, a line or a highlighter that is on something
and stays on it. How each is drawn, which words it is on once they have been
typed in, what undo compares, and what is taken along with what, called one by
one.

Seeing them follow needs a page: ``test_marks_in_a_browser.py``.
"""

from __future__ import annotations

import json
import math

import pytest

from helpers_js import lift_fn, lift_var, run_json
from junoview import assets

DECK = assets.deck_js()
W = 160 / 0.9   # a 16:9 page, in hundredths of its height
KINDS = ["circle", "under", "hl", "box", "arrow", "brace", "rays", "tick",
         "wrong", "strike", "cross", "scrib"]
LINE = {"x": 40, "y": 30, "w": 36, "h": 6}       # some words
BOX = {"x": 60, "y": 25, "w": 50, "h": 40}       # an object


def _js(expr: str, *lift: str, pre: str = "") -> object:
    return run_json(pre + "\n" + lift_var(DECK, "MARKS") + "\n"
                    + "\n".join(lift_fn(DECK, n) for n in
                                dict.fromkeys(("mkDef", "mkOf", "mkIds",
                                               *lift)))
                    + f"\nconsole.log(JSON.stringify({expr}));")


def _draw(f: str, boxes: list, **o) -> dict:
    return _js(f"mkDraw({json.dumps(f)},{json.dumps(boxes)},"
               f"{json.dumps({'W': W, 'n': 7, **o})})", "mkDraw")


def _ends(d: dict) -> tuple[float, float, float, float]:
    p = [q for s in d["s"] for q in s["p"]]
    return (min(x for x, _ in p), min(y for _, y in p),
            max(x for x, _ in p), max(y for _, y in p))


# ---- How each is drawn ---------------------------------------------------------

def test_the_twelve_there_are():
    got = _js("MARKS")
    assert [m[0] for m in got] == KINDS
    for m in got:
        name, listed, does, col = m[1:]
        assert name[0].isupper() and listed[0].isupper()
        assert not does.endswith(".") and len(does) > 8
        assert col.startswith(("@", "#"))
    # only these can be told which side to be on
    assert _js("MARKS.map(function(m){return m[0];}).filter(mkSides)",
               "mkSides") == ["arrow", "brace", "tick", "wrong"]


@pytest.mark.parametrize("f", KINDS)
def test_each_is_drawn_on_what_it_is_on(f):
    for boxes, o in (([LINE], {"line": 1}), ([BOX], {})):
        d = _draw(f, boxes, **o)
        q = boxes[0]
        assert d["s"], f
        for s in d["s"]:
            assert len(s["p"]) >= 2
            assert all(math.isfinite(v) for p in s["p"] for v in p)
            if "w" in s:
                assert len(s["w"]) == len(s["p"])
                assert all(-0.3 < v < 1 for v in s["w"])
        x0, y0, x1, y1 = _ends(d)
        # on it or right beside it, and on the page
        assert x0 < q["x"] + q["w"] + 3 and x1 > q["x"] - 3, f
        assert y0 < q["y"] + q["h"] + 3 and y1 > q["y"] - 3, f
        assert x0 >= 0 and y0 >= 0 and x1 <= W and y1 <= 100, f
        # the same every time it is asked for, and another by another hand
        assert _draw(f, boxes, **o) == d
        assert _draw(f, boxes, **{**o, "n": 8}) != d


def test_a_circle_goes_all_the_way_round():
    for boxes, o in (([LINE], {"line": 1}), ([BOX], {})):
        q = boxes[0]
        x0, y0, x1, y1 = _ends(_draw("circle", boxes, **o))
        assert x0 < q["x"] and x1 > q["x"] + q["w"]
        assert y0 < q["y"] and y1 > q["y"] + q["h"]
        # and comes back past where it began
        p = _draw("circle", boxes, **o)["s"][0]["p"]
        near = min(math.dist(p[0], b) for b in p[len(p) // 2:])
        assert near < 4


def test_a_line_of_words_gets_a_line_each():
    two = [LINE, {"x": 10, "y": 38, "w": 60, "h": 6}]
    for f in ("under", "strike", "hl", "scrib"):
        assert len(_draw(f, two, line=1)["s"]) == 2, f
    # one box round both, one circle round both
    for f in ("box", "circle"):
        d = _draw(f, two, line=1)
        assert len(d["s"]) == 1
        x0, y0, x1, y1 = _ends(d)
        assert x0 < 11 and x1 > 75 and y0 < 31 and y1 > 43


def test_a_highlighter_is_as_thick_as_the_words():
    small = _draw("hl", [LINE], line=1)
    big = _draw("hl", [{**LINE, "h": 12}], line=1)
    assert small["t"] == pytest.approx(6 * 0.84)
    assert big["t"] == pytest.approx(12 * 0.84)
    # over a tall thing it goes there and back
    assert len(_draw("hl", [BOX])["s"]) == round(40 / 9)


def test_the_side_it_is_on():
    for d, axis, sign in (("l", 0, -1), ("r", 0, 1), ("t", 1, -1),
                          ("b", 1, 1)):
        for f in ("arrow", "brace", "tick", "wrong"):
            x0, y0, x1, y1 = _ends(_draw(f, [BOX], d=d))
            mid = ((x0 + x1) / 2, (y0 + y1) / 2)
            at = (BOX["x"] + BOX["w"] / 2, BOX["y"] + BOX["h"] / 2)
            half = (BOX["w"] if axis == 0 else BOX["h"]) / 2
            assert sign * (mid[axis] - at[axis]) > half, (f, d)
    # left to itself: an arrow comes from where there is room for it
    x0, _, x1, _ = _ends(_draw("arrow", [{**BOX, "x": W - 55}]))
    assert x1 < W - 54
    # a tick goes after all of the line, not among the words after it
    # (tests/test_point_out.py has the other places)
    x0, *_ = _ends(_draw("tick", [{**LINE, "n": {
        "l": 30, "r": 44, "t": 1, "b": 1}}], line=1))
    assert x0 > 120


# ---- Where it is ---------------------------------------------------------------

def test_what_is_drawn_becomes_a_drawing_with_a_box():
    """the strokes in shares of the box they are in, as every drawing's"""
    d = _draw("circle", [BOX])
    g = _js(f"mkShape({json.dumps(d)},{W})", "mkShape")
    left, top, w, h = g["b"]
    x0, y0, x1, y1 = _ends(d)
    assert left == pytest.approx(x0 / W * 100, abs=0.01)
    assert top == pytest.approx(y0, abs=0.01)
    assert w == pytest.approx((x1 - x0) / W * 100, abs=0.01)
    assert h == pytest.approx(y1 - y0, abs=0.01)
    pts = g["s"][0]["pts"]
    assert min(p[0] for p in pts) == 0 and max(p[0] for p in pts) == 1
    assert min(p[1] for p in pts) == 0 and max(p[1] for p in pts) == 1
    assert g["sw"] == 0
    # a highlighter's box has its thickness in it
    d = _draw("hl", [LINE], line=1)
    g = _js(f"mkShape({json.dumps(d)},{W})", "mkShape")
    assert g["b"][3] >= 6 * 0.84
    assert g["sw"] == pytest.approx(6 * 0.84 * 7.2 / 3, abs=0.01)


def test_one_on_something_turned_turns_with_it():
    o = {"x": 60, "y": 25, "w": 50, "h": 40}
    b = [40, 20, 10, 5]     # its middle: 45 % across and 22.5 down
    def turned(deg):
        return _js(f"mkTurned({json.dumps(b)},{json.dumps(o)},{deg},{W})",
                   "mkTurned")
    assert turned(0) == b
    left, top, w, h = turned(90)
    assert (w, h) == (10, 5)
    # a quarter turn about the object's middle, which is (85, 45)
    x, y = 45 * W / 100 - 85, 22.5 - 45
    assert (left + 5) * W / 100 == pytest.approx(85 - y)
    assert top + 2.5 == pytest.approx(45 + x)
    # and back again
    back = _js(f"mkTurned(mkTurned({json.dumps(b)},{json.dumps(o)},33,{W}),"
               f"{json.dumps(o)},-33,{W})", "mkTurned")
    assert back == pytest.approx(b)


# ---- The words it is on --------------------------------------------------------

def test_it_stays_on_its_words_as_the_rest_is_typed():
    def moved(was, now, a, b, w):
        i, j = _js(f"mkMoved({json.dumps(was)},{json.dumps(now)},{a},{b},"
                   f"{json.dumps(w)})", "mkMoved")
        return now[i:j]
    was, w = "Revenue grew in every region", "grew"
    for now in ("Revenue grew in every region this year",
                "Total revenue Revenue grew in every region",
                "Revenue grew", "grew in every region",
                "Revenue rose, then grew in every region"):
        assert moved(was, now, 8, 12, w) == "grew", now
    # typed in the middle of them: more of them
    assert moved(was, "Revenue greatly grew in every region".replace(
        "greatly grew", "gXrew"), 8, 12, w) == "gXrew"
    # another word in their place
    assert moved(was, "Revenue fell in every region", 8, 12, w) == "fell"
    # deleted
    assert moved(was, "Revenue in every region", 8, 12, w) == ""


def test_with_nothing_to_compare_it_looks_for_its_words():
    """a slide opened anew, whose words were changed somewhere else: the
    nearest of them"""
    def found(now, a, b, w):
        i, j = _js(f"mkMoved(null,{json.dumps(now)},{a},{b},"
                   f"{json.dumps(w)})", "mkMoved")
        return i, now[i:j]
    assert found("one two three two", 4, 7, "two") == (4, "two")
    assert found("one, two three two", 4, 7, "two") == (5, "two")
    assert found("and one two three two", 14, 17, "two") == (18, "two")
    assert found("nothing of it", 4, 7, "two")[0] == 4


# ---- What undo compares --------------------------------------------------------

def test_what_undo_compares_is_only_what_somebody_chose():
    def bare(a):
        return _js(f"mkBare({json.dumps(a)})", "mkBare")
    mk = {"f": "circle", "on": "t", "t": [4, 9], "w": "words", "n": 3,
          "b": [10, 20, 30, 10], "q": 12}
    a = {"k": "draw", "x": 10, "y": 20, "w": 30, "h": 10, "rot": 12,
         "pts": [[0, 0], [1, 1]], "color": "@warm", "sw": 4, "mk": mk}
    # its words moved, and so did it
    b = {**a, "x": 14, "y": 26, "rot": 30, "pts": [[0, 1], [1, 0]],
         "mk": {**mk, "t": [8, 13], "b": [14, 26, 30, 10], "q": 30, "k": 1}}
    assert bare(a) == bare(b)
    assert bare(a)["x"] == 0 and "pts" not in bare(a)
    # moved by hand, recoloured, made thicker, put on another click
    for c in ({**a, "x": 12}, {**a, "color": "@calm"}, {**a, "sw": 6},
              {**a, "anim": {"type": "draw", "order": 2}},
              {**a, "mk": {**mk, "stay": 1}}):
        assert bare(c) != bare(a)
    # a drawing that is no mark is itself
    plain = {k: v for k, v in a.items() if k != "mk"}
    assert bare(plain) == plain


# ---- What goes with what -------------------------------------------------------

SLIDE = {"annots": [
    {"k": "text", "oid": "a"},
    {"k": "rect", "oid": "b"},
    {"k": "draw", "oid": "m1", "mk": {"f": "circle", "on": "a"}},
    {"k": "draw", "oid": "m2", "mk": {"f": "box", "on": ["a", "b"]}},
    {"k": "draw", "oid": "d"},
    {"k": "draw", "oid": "m3", "mk": {"f": "squiggle", "on": "a"}}]}


def _on(expr: str, *lift: str) -> object:
    return _js(f"(function(s){{return {expr};}})({json.dumps(SLIDE)})",
               "mkHosts", *lift)


def test_marks_go_with_what_they_are_on():
    # what is copied, deleted or hidden takes the marks on nothing else
    assert _on("[mkWith(s,[0]),mkWith(s,[1]),mkWith(s,[0,1])]",
               "mkWith") == [[0, 2], [1], [0, 1, 2, 3]]
    # what is moved together leaves the ones that follow anyway
    assert _on("[mkFree(s,[0,2,4]),mkFree(s,[2]),mkFree(s,[0,1,2,3])]",
               "mkFree") == [[0, 4], [2], [0, 1]]
    # one that is no kind of mark is a drawing
    assert _on("[mkOn(s,s.annots[0]),mkOn(s,s.annots[1])]", "mkOn") == [
        [2, 3], [3]]


def test_copies_of_marks_are_on_the_copies():
    """and one copied without what it was on is a drawing of its own"""
    pre = "var N=0;function mintOid(){return 'new'+(++N);}"
    copies = [{"k": "text", "oid": "a"}, {"k": "draw", "oid": "m1", "mk": {
        "f": "circle", "on": "a", "b": [1, 2, 3, 4]}}, {
        "k": "draw", "oid": "m2", "mk": {"f": "box", "on": ["a", "b"]}},
        {"k": "draw", "oid": "x", "mk": {"f": "box", "on": "b"}}]
    got = _js("(function(c,s){mkCopies(c,s);return c;})"
              f"({json.dumps(copies)},{json.dumps(SLIDE)})", "mkCopies",
              pre=pre)
    assert got[0]["oid"] == "new1"
    assert got[1]["mk"] == {"f": "circle", "on": "new1"}
    assert got[2]["mk"] == {"f": "box", "on": "new1"}
    assert "mk" not in got[3]


# ---- How long it takes ---------------------------------------------------------

def test_a_longer_line_takes_longer_but_not_as_much_longer():
    pre = "function drawStrokes(a){return a.S;}"
    def long(w, h):
        a = {"w": w, "h": h, "S": [{"pts": [[0, 0], [1, 1]]}]}
        return _js(f"mkLong({json.dumps(a)},16/9)", "mkLong", pre=pre)
    short, mid, far = long(3, 1), long(30, 4), long(90, 60)
    assert 0.3 <= short < mid < far <= 2.2
    assert far < mid * 5
