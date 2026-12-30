"""Boxes, clicks, footers and groups across a .pptx, out and back in.

Out: a box's see-through ground and words, the room round its words, its
margins and tab stops, a drawing's link, the slide's own number, a group and
what a cropped picture is cropped from are PowerPoint's own. In: which click
brings each paragraph, how long an entrance takes, the footer and number the
slides share, and a group with its name are the deck's again.
"""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
import zipfile

import pytest

import pptx_fixture as fx
from helpers_js import build_pptx, js_engine, lift_fn, run_fn
from junoview import assets
from junoview.notebook.pptx_read import read_pptx
from test_pptx_import import _to_pres

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

DECK = assets.deck_js()


def _out(*slides, groups=None):
    """The slides written: (the first one's XML, the deck read back)."""
    data, _ = build_pptx({
        "title": "t", "widthMm": 254, "heightMm": 142.875,
        "slides": [{"bg": "#ffffff", "items": list(s),
                    "groups": groups or {}} for s in slides]})
    z = zipfile.ZipFile(io.BytesIO(data))
    for n in z.namelist():
        if n.endswith(".xml"):
            ET.fromstring(z.read(n))
    return (z.read("ppt/slides/slide1.xml").decode("utf-8"),
            _to_pres(read_pptx(data, "t.pptx")["spec"])["pr"])


def _words(*paras, **kw):
    return {"t": "text", "x": 5, "y": 5, "w": 40, "h": 30,
            "text": "\n".join(paras), "sizePct": 4, "color": "#000000",
            "paras": [{"runs": [{"t": p}] if p else []} for p in paras], **kw}


def _rect(x=60, y=60, **kw):
    return {"t": "rect", "x": x, "y": y, "w": 10, "h": 10,
            "fill": "#ff0000", **kw}


# ---- a box as it looks ----

def test_a_see_through_ground_and_see_through_words():
    xml, pr = _out([_words("Draft", bgc="#ff8800", bgop=0.4, txop=0.3)])
    props, body = xml.split("</p:spPr>", 1)
    assert '<a:alpha val="40000"/>' in props
    assert '<a:alpha val="30000"/>' in body
    a = pr["slides"][0]["annots"][0]
    assert (a["bgop"], a["txop"]) == (0.4, 0.3)
    # with the whole object's own opacity, both are fainter still
    xml, _ = _out([_words("Draft", bgc="#ff8800", bgop=0.4, txop=0.3, op=0.5)])
    assert re.findall(r'<a:alpha val="(\d+)"/>', xml) == ["20000", "15000"]


def test_the_room_round_the_words_and_no_wrap():
    xml, pr = _out([_words("Draft", ins=[1, 2, 3, 1], nowrap=1)])
    # a percent of the page's height is 14288 EMU here
    assert ('<a:bodyPr wrap="none" lIns="51435" tIns="102870" rIns="154305" '
            'bIns="51435"') in xml
    a = pr["slides"][0]["annots"][0]
    assert a["nowrap"] == 1
    assert a["ins"] == pytest.approx([1, 2, 3, 1], abs=0.01)
    # a box that says nothing of either is as before
    assert '<a:bodyPr wrap="square" anchor="t">' in _out([_words("a")])[0]


def test_margins_and_tab_stops():
    item = _words("one", "two", tabPct=5)
    for lvl, p in enumerate(item["paras"]):
        p.update(bullet=True, marEm=1.4 * (lvl + 1), hangEm=1.1, lvl=lvl)
    calls = [[{"mar": [6, 12], "mind": [-3, -4]}, item["paras"]]]
    src = ("function go(a,ps){var PARA_LVL_MAX=8;"
           + lift_fn(DECK, "pptxMargins") + "pptxMargins(a,ps);return ps;}")
    item["paras"] = run_fn(src, "go", calls)[0]
    assert [(p["marPct"], p["indPct"]) for p in item["paras"]] == [
        (6, -3), (12, -4)]
    xml, pr = _out([item])
    assert xml.count('defTabSz="257175"') == 2
    a = pr["slides"][0]["annots"][0]
    assert a["tab"] == pytest.approx(5, abs=0.01)
    assert [a["mar"][k] for k in sorted(a["mar"])] == pytest.approx(
        [6, 12], abs=0.01)
    assert [a["mind"][k] for k in sorted(a["mind"])] == pytest.approx(
        [-3, -4], abs=0.01)


def test_a_drawing_is_a_link():
    draw = {"t": "draw", "x": 10, "y": 10, "w": 20, "h": 20,
            "color": "#000000", "swPct": 0.5,
            "link": {"to": "url", "href": "https://example.org/x"}}
    one = [[0, 0], [1, 0], [1, 1]]
    for pts in ({"pts": one}, {"pts": one, "strokes": [one, [[0, 1], [1, 0]]]}):
        xml, pr = _out([dict(draw, **pts)])
        assert xml.count("<a:hlinkClick ") == 1, pts
        assert pr["slides"][0]["annots"][0]["link"] == draw["link"]


def test_a_cropped_picture_is_cropped_from_what_fills_its_box():
    """The slide fills the box and lets the rest of the picture run over."""
    src = ("function go(w,h,iw,ih){"
           "function pageOf(){return {aw:16,ah:9};}"
           + lift_fn(DECK, "coverWin")
           + "return coverWin({},{w:w,h:h},iw,ih);}")
    same, tall, wide, unknown = run_fn(src, "go", [
        [50, 50, 1600, 900],
        [25, 50, 1600, 900],       # half as wide as the picture's shape
        [50, 25, 1600, 900],       # half as tall
        [25, 50, 0, 0]])
    assert same is None and unknown is None
    assert tall == {"x": 25, "y": 0, "w": 50, "h": 100}
    assert wide == {"x": 0, "y": 25, "w": 100, "h": 50}


# ---- clicks ----

def _anims(*items):
    return [a.get("anim") for a in
            _out(list(items))[1]["slides"][0]["annots"]]


def _bullets(n, steps, **kw):
    return _words(*"abcdefgh"[:n], animStep=min(steps), animType="fade",
                  animBy="para", paraSteps=steps, **kw)


def _pic(step, **kw):
    return _rect(animStep=step, animType="fade", **kw)


def test_objects_that_come_between_the_bullets_stay_between_them():
    box, one, two = _anims(_bullets(3, [0, 2, 4]), _pic(1), _pic(3))
    assert box == {"type": "fade", "order": 0, "by": "para",
                   "parts": [0, 2, 4]}
    assert (one["order"], two["order"]) == (1, 3)


def test_bullets_one_after_another_need_no_list_of_clicks():
    box, pic = _anims(_bullets(3, [0, 1, 2]), _pic(3))
    assert box == {"type": "fade", "order": 0, "by": "para"}
    assert pic["order"] == 3
    # an empty line is not a click
    item = _words("a", "", "c", animStep=0, animType="fade", animBy="para",
                  paraSteps=[0, None, 1])
    box, pic = _anims(item, _pic(2))
    assert "parts" not in box and pic["order"] == 2


def test_paragraphs_that_come_together_are_one_click():
    # sub-bullets that arrive with the bullet above them
    box, pic = _anims(_bullets(4, [0, 0, 1, 1]), _pic(2))
    assert box["parts"] == [0, 0, 1, 1] and pic["order"] == 2
    # the whole box at once is not a bullet build at all
    box, pic = _anims(_bullets(3, [0, 0, 0]), _pic(1))
    assert box == {"type": "fade", "order": 0} and pic["order"] == 1
    # an object that comes with the second bullet
    box, pic = _anims(_bullets(3, [0, 1, 2]), _pic(1))
    assert box["parts"] == [0, 1, 2] and pic["order"] == 1


def test_how_long_an_entrance_takes():
    slow, quick, plain = _anims(
        _words("a", animStep=0, animType="fade", animDur=2),
        _pic(1, animDur=0.25), _pic(2))
    assert (slow["dur"], quick["dur"]) == (2, 0.25)
    assert "dur" not in plain


def test_a_page_of_a_flip_book_holds_only_its_own_clicks():
    """Clicks 2 and 3 are this page's: what came before is there, what left
    before is gone, and what comes after is not there yet."""
    src = ("function go(its){" + lift_fn(DECK, "pptxPageClicks")
           + "return pptxPageClicks(its,2,4);}")

    def one(stop, **kw):
        return {"n": stop, "animStep": stop, "animStop": stop,
                "animType": "fade", "after": 1, **kw}
    got = run_fn(src, "go", [[[
        {"n": "plain"}, one(1), one(2), one(4),
        {"n": "left", "exitStep": 1, "exitStop": 1},
        {"n": "leaves", "exitStep": 3, "exitStop": 3},
        {"n": "stays", "exitStep": 5, "exitStop": 5}]]])[0]
    assert [i["n"] for i in got] == ["plain", 1, 2, "leaves", "stays"]
    assert got[1] == {"n": 1} and got[2] == one(2)
    assert got[3]["exitStep"] == 3 and got[4]["exitStep"] is None
    # what an object is in turn (a chart's steps), each leaving on the click
    # that brings the next: the one that is up when the page comes is simply
    # there, though it came on a click, and the last of the page stays
    got = run_fn(src, "go", [[[
        one(0, n="first", cwOut=1), {"n": "up", "animStep": 0, "animStop": 0,
                                     "animType": "fade", "cwIn": 1,
                                     "cwAfter": 2, "cwOut": 3},
        {"n": "next", "animStep": 0, "animStop": 0, "animType": "fade",
         "cwIn": 3, "cwAfter": 2, "cwOut": 4},
        {"n": "later", "cwIn": 4}]]])[0]
    assert got == [{"n": "up", "cwIn": None, "cwAfter": None, "cwOut": 3},
                   {"n": "next", "cwIn": 3, "cwAfter": 2, "cwOut": None}]
    # bullets: the first two are there, the next comes on a click, and the
    # last keeps its line
    paras = [{"bullet": True, "runs": [{"t": t}]} for t in "abcd"]
    steps = [0, 1, 3, 4]
    box = run_fn(src, "go", [[[one(0, animBy="para", paras=paras,
                                   paraSteps=steps, paraStops=steps)]]])[0][0]
    assert box["paraSteps"] == [None, None, 3, None] and "after" not in box
    assert [len(p["runs"]) for p in box["paras"]] == [1, 1, 1, 0]
    # all of them later: no box yet; all of them earlier: just the words
    for steps, left in (([4, 5, 6, 7], 0), ([0, 0, 1, 1], 1)):
        got = run_fn(src, "go", [[[one(
            steps[0], animBy="para", paras=paras, paraSteps=steps,
            paraStops=steps)]]])[0]
        assert len(got) == left
        assert not left or got[0] == {"n": 0, "paras": paras}


def test_a_move_from_before_the_page_leaves_its_mark_on_the_object():
    """Twice as large about its middle, words and all, turned and faint; a
    line is moved by both of its ends."""
    src = ("function go(it,l){" + lift_fn(DECK, "pptxLeft")
           + "pptxLeft(it,l);return it;}")
    left = {"x": 10, "y": 5, "turn": 30, "sx": 2, "sy": 2, "op": 0.5}
    assert run_fn(src, "go", [[
        {"x": 20, "y": 20, "w": 10, "h": 8, "sizePct": 3, "rot": 15}, left],
        [{"x1": 0, "y1": 0, "x2": 40, "y2": 40, "op": 0.5}, left]]) == [
        {"x": 25, "y": 21, "w": 20, "h": 16, "sizePct": 6, "rot": 45,
         "op": 0.5},
        {"x1": 10, "y1": 5, "x2": 50, "y2": 45, "op": 0.25}]


# ---- the footer and the slide's number ----

def _holder(kind, words, fld=""):
    run = (f'<a:fld id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="{fld}">'
           f'<a:rPr lang="en-US"/><a:t>{words}</a:t></a:fld>' if fld else
           f'<a:r><a:rPr lang="en-US" sz="1200"/><a:t>{words}</a:t></a:r>')
    num = {"ftr": 21, "sldNum": 22, "dt": 23}[kind]
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{num}" name="{kind}"/><p:cNvSpPr/>'
            f'<p:nvPr><p:ph type="{kind}" sz="quarter" idx="{num}"/></p:nvPr>'
            '</p:nvSpPr><p:spPr><a:xfrm><a:off x="4000000" y="6356350"/>'
            '<a:ext cx="4114800" cy="365125"/></a:xfrm></p:spPr><p:txBody>'
            f'<a:bodyPr/><a:lstStyle/><a:p>{run}</a:p></p:txBody></p:sp>')


@pytest.fixture
def two_slides(monkeypatch, tmp_path):
    def go(first, second):
        for name, body in (("SLIDE1", first), ("SLIDE2", second)):
            monkeypatch.setattr(fx, name, (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                f'<p:sld {fx.NS}><p:cSld><p:spTree><p:nvGrpSpPr>'
                '<p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/>'
                f'</p:nvGrpSpPr><p:grpSpPr/>{body}</p:spTree></p:cSld>'
                '</p:sld>'))
        data = fx.build(tmp_path / "d.pptx").read_bytes()
        pr = _to_pres(read_pptx(data, "d.pptx")["spec"])["pr"]
        return pr, [[a.get("text") for a in s["annots"]]
                    for s in pr["slides"]]
    return go


def test_a_footer_the_slides_share_is_the_decks(two_slides):
    pr, words = two_slides(_holder("ftr", "Seminar 4"),
                           _holder("ftr", "Seminar 4"))
    assert pr["foot"]["text"] == "Seminar 4" and words == [[], []]
    assert not pr["foot"].get("skipFirst")
    # "Don't show on title slide", with the numbers and today's date
    pr, words = two_slides("", _holder("ftr", "Seminar 4")
                           + _holder("sldNum", "2", "slidenum")
                           + _holder("dt", "1/2/2026", "datetime1"))
    assert pr["foot"]["text"] == "Seminar 4" and pr["foot"]["skipFirst"]
    assert pr["showNums"] and words == [[], []]


def test_footers_that_differ_stay_on_their_slides(two_slides):
    pr, words = two_slides(
        _holder("ftr", "Seminar 4"),
        _holder("ftr", "Seminar 5") + _holder("dt", "3 March"))
    assert not pr.get("foot")
    assert words == [["Seminar 4"], ["Seminar 5", "3 March"]]
    # nor is one slide's footer every slide's
    pr, words = two_slides(_holder("ftr", "Seminar 4"), "")
    assert not pr.get("foot") and words == [["Seminar 4"], []]


def test_the_number_is_powerpoints_own_and_both_come_back():
    def edge(name, text, **kw):
        return {"t": "text", "x": 4, "y": 94, "w": 88, "h": 3, "text": text,
                "sizePct": 2, "color": "#888888", "name": name, **kw}
    slides = [[edge("Footer", "Lab talk"),
               edge("Slide number", str(n), num=1)] for n in (1, 2, 3)]
    xml, pr = _out(*slides)
    assert re.search(r'<a:fld id="\{[0-9A-F-]{36}\}" type="slidenum">.*?'
                     r'<a:t>1</a:t></a:fld>', xml)
    assert pr["foot"]["text"] == "Lab talk" and pr["showNums"]
    assert [s["annots"] for s in pr["slides"]] == [[], [], []]


# ---- groups ----

LINE = {"t": "line", "x1": 60, "y1": 10, "x2": 30, "y2": 40,
        "color": "#000000", "swPct": 0.3}


def test_a_group_goes_out_and_comes_back():
    xml, pr = _out([_rect(1, 1), _rect(10, 10, grp=3, rot=30),
                    dict(LINE, grp=3), _words("In it", grp=3),
                    _rect(80, 80)], groups={"3": "Set & up"})
    assert xml.count("<p:grpSp>") == 1 and 'name="Set &amp; up"' in xml
    ids = re.findall(r'<p:cNvPr id="(\d+)"', xml)
    assert len(ids) == len(set(ids))
    s = pr["slides"][0]
    mine = [a.get("grp") for a in s["annots"]]
    assert mine[0] is None and mine[4] is None
    assert mine[1] and mine[1:4] == [mine[1]] * 3
    assert s["grpmeta"][str(mine[1])]["name"] == "Set & up"
    # each where it was, and turned as it was
    turned = s["annots"][1]
    assert turned["rot"] == 30
    assert (turned["x"], turned["y"]) == pytest.approx((10, 10), abs=0.05)
    line = s["annots"][2]
    assert [line[k] for k in ("x1", "y1", "x2", "y2")] == pytest.approx(
        [60, 10, 30, 40], abs=0.05)


def test_a_group_powerpoint_cannot_hold_is_left_loose():
    grouped = [_rect(1, 1, grp=1), _rect(20, 20, grp=1)]
    assert "<p:grpSp>" in _out(grouped)[0]
    # one of them comes on a click, something lies between, or it is alone
    for items in ([dict(grouped[0], animStep=0, animType="fade"), grouped[1]],
                  [grouped[0], _rect(50, 50), grouped[1]],
                  [grouped[0], _rect(20, 20, grp=2)]):
        assert "<p:grpSp>" not in _out(items)[0], items
