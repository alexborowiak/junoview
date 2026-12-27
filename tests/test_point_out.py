"""Point out (48s-point-out.js, 48s2-part-pick.js): what a press or a drag
picks as a part of something, where a mark goes among other words, and the
choices the pop-up offers, called one by one.

The pop-up itself needs a page: ``test_point_out_in_a_browser.py``.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import lift_fn, lift_var, run_json
from junoview import assets

DECK = assets.deck_js()


def _js(expr: str, *lift: str, pre: str = "") -> object:
    return run_json(pre + "\n"
                    + "\n".join(lift_fn(DECK, n) for n in lift)
                    + f"\nconsole.log(JSON.stringify({expr}));")


def _box(left, top, right, bottom):
    return {"l": left, "t": top, "r": right, "b": bottom}


# ---- Picking a part ------------------------------------------------------------

def test_a_press_is_the_nearest_word_of_its_own_line():
    # two lines of words, the second one shorter
    words = [_box(0, 0, 40, 20), _box(45, 0, 90, 20), _box(95, 0, 140, 20),
             _box(0, 25, 50, 45)]
    def near(x, y):
        return _js(f"prtNear({json.dumps(words)},{{x:{x},y:{y}}})",
                   "prtFar", "prtNear")
    assert near(60, 10) == 1
    assert near(43, 10) == 1                    # between two: the nearer
    assert near(300, 12) == 2                   # past the end of the line
    # past the end of the short line is still that line, not the word over it
    assert near(70, 38) == 3
    # one that is on two lines is where either is
    two = [{"box": [_box(80, 0, 90, 20), _box(0, 25, 10, 45)]},
           {"box": [_box(20, 25, 60, 45)]}]
    assert _js(f"prtNear({json.dumps(two)},{{x:5,y:30}})",
               "prtFar", "prtNear") == 0


@pytest.mark.parametrize("txt,pick,want", [
    ("grew (in every region), then", (5, 23), "in every region"),
    ("\u201cRevenue\u201d", (0, 9), "Revenue"),
    ("the end.", (4, 8), "end"),
    ("costs 12%", (6, 9), "12%"),               # a sign is part of it
    ("...", (0, 3), "..."),                     # nothing else to be had
])
def test_words_are_picked_without_the_marks_round_them(txt, pick, want):
    a, b = _js(f"prtTrim({json.dumps(txt)},{pick[0]},{pick[1]})", "prtTrim")
    assert txt[a:b] == want


def test_a_box_is_kept_in_shares_of_the_object():
    o = json.dumps(_box(100, 50, 300, 150))
    def of(b, pad=0):
        return _js(f"prtOf({o},{json.dumps(b)},{pad})", "prtOf")
    got = of(_box(150, 75, 200, 125))
    assert got["part"] == {"r": [0.25, 0.25, 0.25, 0.5]}
    assert got["box"] == [_box(150, 75, 200, 125)]
    # what is outside it is not part of it
    assert of(_box(0, 0, 200, 100))["part"]["r"] == [0, 0, 0.5, 0.5]
    # with room round it, no further than the edge
    assert of(_box(110, 60, 290, 140), 20)["part"]["r"] == [0, 0, 1, 1]
    # next to nothing, or none of it in there, is not a part
    assert of(_box(150, 75, 150.5, 125)) is None
    assert of(_box(400, 75, 500, 125)) is None


def test_cells_that_are_merged_are_picked_whole():
    pre = ("function tableMerges(a){return a.m;}")
    a = json.dumps({"m": [{"r": 0, "c": 1, "rs": 2, "cs": 2},
                          {"r": 1, "c": 3, "rs": 2, "cs": 1}]})
    def grow(*c):
        return _js(f"tblGrow({a},{','.join(map(str, c))})", "tblGrow", pre=pre)
    assert grow(0, 0, 0, 0) == [0, 0, 0, 0]
    assert grow(0, 1, 0, 1) == [0, 1, 1, 2]
    # one merged cell brings in the next
    assert grow(0, 2, 1, 3) == [0, 1, 2, 3]


# ---- Where a mark goes among other words ---------------------------------------

LINES = [{"x": 10, "y": 10, "w": 100, "h": 5},
         {"x": 10, "y": 16, "w": 60, "h": 5},
         {"x": 10, "y": 22, "w": 30, "h": 5}]


def _near(q, dot=False):
    return _js(f"mkNear({json.dumps(q)},{json.dumps(LINES)},"
               f"{json.dumps(dot)})", "mkNear")


def test_what_other_words_there_are_round_some():
    # in the middle of the first line: nothing over it
    assert _near({"x": 30, "y": 10, "w": 20, "h": 5}) == {
        "l": 20, "r": 60, "b": 1}
    # the end of the second, under and over other lines
    assert _near({"x": 20, "y": 16, "w": 50, "h": 5}) == {
        "l": 10, "r": 0, "t": 1, "b": 1}
    # the line under it does not come this far
    assert _near({"x": 50, "y": 16, "w": 20, "h": 5}) == {
        "l": 40, "r": 0, "t": 1}
    # the first words of a list's line have its dot before them
    assert _near({"x": 10, "y": 10, "w": 20, "h": 5}, True)["l"] == 6.5
    assert _near({"x": 10, "y": 10, "w": 20, "h": 5})["l"] == 0


W = 160 / 0.9
AT = {"x": 40, "y": 30, "w": 20, "h": 5}
#: where the words are among the others
MID1 = {"l": 20, "r": 60, "b": 1}               # the middle of a first line
FIRST = {"l": 0, "r": 60, "t": 1, "b": 1}
LAST = {"l": 40, "r": 0.4, "t": 1, "b": 1}      # a full stop after them
MID = {"l": 20, "r": 60, "t": 1, "b": 1}
FOOT = {"l": 20, "r": 60, "t": 1}


def _ends(f, near, **o):
    d = _js(f"mkDraw({json.dumps(f)},[{json.dumps({**AT, 'n': near})}],"
            f"{json.dumps({'W': W, 'n': 7, 'line': 1, **o})})", "mkDraw")
    return [(min(p[0] for p in s["p"]), min(p[1] for p in s["p"]),
             max(p[0] for p in s["p"]), max(p[1] for p in s["p"]))
            for s in d["s"]]


@pytest.mark.parametrize("f", ["tick", "wrong"])
def test_a_tick_goes_where_no_other_words_are(f):
    def at(near, **o):
        b = _ends(f, near, **o)
        return (min(q[0] for q in b), min(q[1] for q in b),
                max(q[2] for q in b), max(q[3] for q in b))
    left, right = AT["x"], AT["x"] + AT["w"]
    top, foot = AT["y"], AT["y"] + AT["h"]
    assert right + 0.4 < at(LAST)[0] < right + 4        # after the full stop
    assert left - 12 < at(FIRST)[2] < left              # before them
    x0, _, x1, y1 = at(MID1)
    assert y1 < top and left < x0 and x1 < right        # over them
    assert at(FOOT)[1] > foot                           # under them
    assert at(MID)[0] > right + 60                      # after the whole line
    # one that is told where to go is clear of the line there too
    assert at(MID, d="l")[2] < left - 20


def test_an_arrow_does_not_run_along_the_other_words():
    top, foot = AT["y"], AT["y"] + AT["h"]
    for near, over in ((MID1, True), (FOOT, False)):
        for _, y0, _, y1 in _ends("arrow", near):
            assert y1 < top if over else y0 > foot
    # from the side they are free on, and up from under a longer line
    for x0, y0, _, _ in _ends("arrow", {**LAST, "b": None}):
        assert x0 > AT["x"] + AT["w"] and y0 > top - 2
    # in the middle of them all it crosses lines rather than its own
    for x0, _, x1, _ in _ends("arrow", MID)[1:]:
        assert AT["x"] < x0 and x1 < AT["x"] + AT["w"]


def test_a_bracket_is_over_them_when_a_line_is_under():
    assert _ends("brace", MID1)[0][3] < AT["y"]
    assert _ends("brace", FOOT)[0][1] > AT["y"] + AT["h"]
    assert _ends("brace", {"l": 0, "r": 0})[0][1] > AT["y"] + AT["h"]


def test_no_ray_goes_through_the_next_word():
    def sides(near):
        cx, cy = AT["x"] + AT["w"] / 2, AT["y"] + AT["h"] / 2
        out = {"l": 0, "r": 0, "t": 0, "b": 0}
        for x0, y0, x1, y1 in _ends("rays", near):
            x, y = (x0 + x1) / 2 - cx, (y0 + y1) / 2 - cy
            if abs(y) < AT["h"] / 2:
                out["l" if x < 0 else "r"] += 1
            else:
                out["t" if y < 0 else "b"] += 1
        return out
    free = sides({"l": 0, "r": 0})
    assert all(free.values())
    assert sides(MID1) == {"l": 0, "r": 0, "t": sides(MID1)["t"], "b": 0}
    assert sides(MID1)["t"] >= 4                # and enough of them there
    got = sides(LAST)
    assert got["r"] and not (got["l"] or got["t"] or got["b"])
    # with words on every side there are still some, over and under
    got = sides(MID)
    assert got["t"] and got["b"] and not (got["l"] or got["r"])


# ---- What the pop-up offers ----------------------------------------------------

def test_how_long_it_stays_has_the_value_there_is():
    def says(v):
        return [s for _, s in _js(f"ptoStayList({json.dumps(v)})",
                                  "ptoStayList")]
    assert says("0") == ["Until the next click", "For 2 clicks",
                         "For 3 clicks", "For 4 clicks", "For 5 clicks",
                         "To the end of the slide"]
    assert "For 8 clicks" in says("8") and len(says("8")) == 9


def test_a_value_that_is_none_of_the_choices_is_one_more():
    pre = lift_var(DECK, "PTO_THICK")
    got = _js("[ptoOpts(PTO_THICK,'4','Its own').length,"
              "ptoOpts(PTO_THICK,'5.5','Its own').pop()]", "ptoOpts", pre=pre)
    assert got == [3, ["5.5", "Its own"]]


def test_every_tile_has_its_picture_and_says_what_it_does():
    """each kind is in the lists it is drawn from: 12 marks, the ways to
    light it up, and the moves that stay on the spot, none on the fallback
    icon"""
    body = lift_fn(DECK, "ptoIcon")
    ids = _js("CDM_EG.filter(function(e){return e[2]==='On the spot';})"
              ".map(function(e){return e[0];})",
              pre=lift_var(DECK, "CDM_EG"))
    assert len(ids) == 14
    for i in ids:
        assert f"if(id==='{i}') return bic('" in body, i
    assert "['shine','glow','spot','zoom','lens','run']" in DECK
