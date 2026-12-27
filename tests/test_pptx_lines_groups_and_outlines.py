"""Lines, groups and outlines across a .pptx, in and out.

In: an elbow that leaves up or down first, a line turned by its `rot`, a
curved connector, a turned or mirrored group, a picture cropped to a shape, a
filled freeform, a see-through fill and see-through words are where and what
PowerPoint shows. Out and back in: names, corners, a line's link, a pen
stroke's curve and an exit are what they were.
"""

from __future__ import annotations

import io
import zipfile

import pytest

import pptx_fixture as fx
from helpers_js import build_pptx, js_engine
from junoview.notebook.pptx_read import read_pptx
from test_pptx_import import _to_pres

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

E = 12700      # the page is 960 by 540 points
EDGE = ('<a:ln w="25400"><a:solidFill><a:srgbClr val="102030"/></a:solidFill>'
        '</a:ln>')
#: a box with a bulge on its top left, closed
FREE = ('<a:custGeom><a:avLst/><a:pathLst><a:path w="100" h="100">'
        '<a:moveTo><a:pt x="0" y="50"/></a:moveTo>'
        '<a:cubicBezTo><a:pt x="0" y="0"/><a:pt x="50" y="0"/>'
        '<a:pt x="50" y="50"/></a:cubicBezTo>'
        '<a:lnTo><a:pt x="100" y="50"/></a:lnTo>'
        '<a:lnTo><a:pt x="100" y="100"/></a:lnTo>'
        '<a:lnTo><a:pt x="0" y="100"/></a:lnTo><a:close/></a:path>'
        '</a:pathLst></a:custGeom>')
#: two straight pieces, with an arrowhead: a line with a corner
BENT = ('<a:custGeom><a:avLst/><a:pathLst><a:path w="100" h="100" fill="none">'
        '<a:moveTo><a:pt x="0" y="0"/></a:moveTo>'
        '<a:lnTo><a:pt x="100" y="0"/></a:lnTo>'
        '<a:lnTo><a:pt x="100" y="100"/></a:lnTo></a:path>'
        '</a:pathLst></a:custGeom>')


def _xf(x, y, w, h, turn=""):
    return (f'<a:xfrm{turn}><a:off x="{x * E}" y="{y * E}"/>'
            f'<a:ext cx="{w * E}" cy="{h * E}"/></a:xfrm>')


def _sp(name, at, geom="rect", turn="", fill="2F6DB5", alpha="", words="",
        ln=EDGE):
    paint = (f'<a:solidFill><a:srgbClr val="{fill}">{alpha}</a:srgbClr>'
             '</a:solidFill>') if fill else "<a:noFill/>"
    if not geom.startswith("<"):
        geom = f'<a:prstGeom prst="{geom}"><a:avLst/></a:prstGeom>'
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="9" name="{name}"/><p:cNvSpPr/>'
            f'<p:nvPr/></p:nvSpPr><p:spPr>{_xf(*at, turn)}{geom}{paint}{ln}'
            '</p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p>'
            f'{words}</a:p></p:txBody></p:sp>')


def _cxn(name, at, prst, turn=""):
    return (f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="9" name="{name}"/>'
            '<p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr><p:spPr>'
            f'{_xf(*at, turn)}<a:prstGeom prst="{prst}"><a:avLst/>'
            f'</a:prstGeom>{EDGE}</p:spPr></p:cxnSp>')


def _grp(name, at, turn, kids):
    x, y, w, h = (v * E for v in at)
    return (f'<p:grpSp><p:nvGrpSpPr><p:cNvPr id="9" name="{name}"/>'
            f'<p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm{turn}>'
            f'<a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/>'
            f'<a:chOff x="{x}" y="{y}"/><a:chExt cx="{w}" cy="{h}"/></a:xfrm>'
            f'</p:grpSpPr>{kids}</p:grpSp>')


def _pic(name, at, prst):
    return (f'<p:pic><p:nvPicPr><p:cNvPr id="9" name="{name}"/><p:cNvPicPr/>'
            '<p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId2"/>'
            f'<a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr>'
            f'{_xf(*at)}<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>'
            '</p:spPr></p:pic>')


@pytest.fixture
def read(tmp_path, monkeypatch):
    """The slide's items by name, and the whole of what was read."""
    def go(body):
        monkeypatch.setattr(fx, "SLIDE2", (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld '
            f'{fx.NS}><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/>'
            '<p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>' + body
            + '</p:spTree></p:cSld></p:sld>'))
        got = read_pptx(fx.build(tmp_path / "d.pptx").read_bytes(), "d.pptx")
        slide = got["spec"]["slides"][1]
        return {i["name"]: i for i in slide["items"]}, got
    return go


def _ends(it):
    """A line's two ends, in points on the page."""
    return [round(it[k] * (9.6 if k[0] == "x" else 5.4)) for k in
            ("x1", "y1", "x2", "y2")]


def test_an_elbow_that_goes_down_first_does(read):
    """An organisation chart's lines, as PowerPoint writes them: the sideways
    elbow turned a quarter about its middle."""
    by, _ = read(
        _cxn("left", (135, 75, 110, 140), "bentConnector3", ' rot="5400000"')
        + _cxn("right", (275, 75, 110, 140), "bentConnector3",
               ' rot="16200000" flipH="1"')
        + _cxn("side", (520, 60, 160, 90), "bentConnector3"))
    assert (by["left"]["bend"], _ends(by["left"])) == ("v", [260, 90, 120, 200])
    assert (by["right"]["bend"], _ends(by["right"])) == (
        "v", [260, 90, 400, 200])
    assert (by["side"]["bend"], _ends(by["side"])) == ("h", [520, 60, 680, 150])


def test_a_turned_line_is_turned_and_a_curved_one_is_curved(read):
    by, got = read(
        _cxn("turned", (520, 200, 160, 0), "straightConnector1",
             ' rot="5400000"')
        + _cxn("curve", (720, 60, 160, 90), "curvedConnector3"))
    assert _ends(by["turned"]) == [600, 120, 600, 280]
    mid = by["curve"]["mid"]
    # through the middle of its box, and an S about it
    assert [round(v, 1) for v in mid[2]] == [83.3, 19.4]
    assert mid[0][1] < mid[1][1] < 19.4 < mid[3][1] < mid[4][1]
    assert not by["curve"].get("sharp")
    assert got["lost"] == []


def test_a_group_s_parts_are_where_the_group_puts_them(read):
    """Its turn and its mirror are its parts' too, and they stay a group."""
    def parts(x, one, two):
        return (_sp(one, (x, 80, 100, 60))
                + _sp(two, (x + 140, 180, 100, 60), turn=' rot="1200000"'))
    by, got = read(
        _grp("Kit", (100, 80, 240, 160), ' rot="5400000"', parts(100, "a", "b"))
        + _grp("Group 7", (500, 80, 240, 160), ' flipH="1"',
               parts(500, "c", "d")))
    # a quarter turn about (220,160): a's middle (150,110) goes to (270,90)
    a, b, c, d = (by[k] for k in "abcd")
    assert (round((a["x"] + a["w"] / 2) * 9.6),
            round((a["y"] + a["h"] / 2) * 5.4)) == (270, 90)
    assert (a["rot"], b["rot"]) == (90, 110)
    # mirrored about x=620: c's left edge 500 is its right edge 740
    assert round(c["x"] * 9.6) == 640 and c["flipH"] == 1
    assert d["rot"] == 340                 # turned the other way
    assert a["grp"] == b["grp"] != c["grp"] == d["grp"]
    # a name somebody gave it is kept; "Group 7" is PowerPoint's own
    names = {str(k): v for k, v in got["spec"]["slides"][1]["groups"].items()}
    assert names == {str(a["grp"]): "Kit", str(c["grp"]): ""}


def test_a_picture_cropped_to_a_shape_and_see_through_paint(read):
    by, got = read(
        _pic("round", (520, 320, 120, 120), "ellipse")
        + _pic("soft", (660, 320, 160, 120), "roundRect")
        + _sp("glass", (60, 320, 120, 80), alpha='<a:alpha val="30000"/>')
        + _sp("faint", (60, 420, 120, 80), fill="", ln="", words=(
            '<a:r><a:rPr lang="en-GB"><a:solidFill><a:srgbClr val="102030">'
            '<a:alpha val="40000"/></a:srgbClr></a:solidFill></a:rPr>'
            '<a:t>Draft</a:t></a:r>')))
    assert by["round"]["crop"] == {"shape": "ellipse"}
    assert by["soft"]["crop"]["shape"] == "round"
    # the fill lets the page through; its outline does not
    assert by["glass"]["bgop"] == 0.3 and "op" not in by["glass"]
    assert by["faint"]["txop"] == 0.4
    assert got["lost"] == []


def test_a_freeform_is_its_outline_or_a_line_with_corners(read):
    head = EDGE.replace("</a:ln>", '<a:tailEnd type="triangle"/></a:ln>')
    by, _ = read(_sp("blob", (240, 320, 160, 120), FREE, words=fx._run("In it"))
                 + _sp("route", (100, 100, 200, 100), BENT, fill="", ln=head)
                 + _sp("ghost", (10, 10, 50, 50), BENT, fill="", ln=""))
    blob = by["blob"]
    assert (blob["t"], blob["shape"], blob["text"]) == ("text", "free", "In it")
    ring = blob["rings"][0]
    assert ring[0] == [0, 0.5] and [1, 1] in ring and len(ring) > 8
    route = by["route"]
    assert (route["t"], _ends(route), route["head"]) == (
        "line", [100, 100, 300, 200], "triangle")
    assert [[round(x * 9.6), round(y * 5.4)] for x, y in route["mid"]] == [
        [300, 100]]
    assert route["sharp"] == 1
    assert "ghost" not in by               # no line and no fill: nothing


@needs_js
def test_a_mirrored_drawing_is_mirrored(read):
    """Its own mirror, its group's, both (which is neither), and one that is
    turned as well. A drawing of several strokes is mirrored whole."""
    two = BENT.replace("</a:pathLst>", (
        '<a:path w="100" h="100" fill="none"><a:moveTo><a:pt x="0" y="80"/>'
        '</a:moveTo><a:lnTo><a:pt x="25" y="100"/></a:lnTo></a:path>'
        '</a:pathLst>'))

    def pen(name, turn=""):
        return _sp(name, (100, 80, 200, 100), two, turn=turn, fill="")
    _, got = read(
        pen("plain") + pen("across", ' flipH="1"') + pen("over", ' flipV="1"')
        + pen("turned", ' rot="1800000" flipH="1"')
        + _grp("Kit", (100, 80, 200, 100), ' flipH="1"',
               pen("inside") + pen("twice", ' flipH="1"')))
    by = {a.get("name"): a
          for a in _to_pres(got["spec"])["pr"]["slides"][1]["annots"]}
    plain = ([[0, 0], [1, 0], [1, 1]], [[0, 0.8], [0.25, 1]])
    across = ([[1, 0], [0, 0], [0, 1]], [[1, 0.8], [0.75, 1]])
    over = ([[0, 1], [1, 1], [1, 0]], [[0, 0.2], [0.25, 0]])
    for name, ways in {"plain": plain, "across": across, "over": over,
                       "turned": across, "inside": across,
                       "twice": plain}.items():
        a = by[name]
        assert a["k"] == "draw" and (a["pts"], a["more"][0]["pts"]) == ways, name
        assert "flipH" not in a and "flipV" not in a
    assert by["turned"]["rot"] == 30


@needs_js
def test_the_deck_gets_each_of_them(read):
    _, got = read(
        _cxn("elbow", (135, 75, 110, 140), "bentConnector3", ' rot="5400000"')
        + _cxn("curve", (720, 60, 160, 90), "curvedConnector3")
        + _pic("round", (520, 320, 120, 120), "ellipse")
        + _sp("glass", (60, 320, 120, 80), alpha='<a:alpha val="30000"/>')
        + _sp("blob", (240, 320, 160, 120), FREE)
        + _grp("Kit", (100, 80, 240, 160), "", _sp("a", (100, 80, 100, 60))
               + _sp("b", (240, 180, 100, 60))))
    slide = _to_pres(got["spec"])["pr"]["slides"][1]
    by = {a.get("name"): a for a in slide["annots"]}
    assert by["elbow"]["bend"] == "v"
    assert len(by["curve"]["mid"]) == 5 and "sharp" not in by["curve"]
    assert by["round"]["crop"]["shape"] == "ellipse"
    assert by["glass"]["bgop"] == 0.3
    assert by["blob"]["shape"] == "free" and by["blob"]["rings"]
    g = by["a"]["grp"]
    assert g and by["b"]["grp"] == g
    assert slide["grpmeta"][str(g)]["name"] == "Kit"


def _written(*items):
    data, _ = build_pptx({"title": "t", "widthMm": 338.667, "heightMm": 190.5,
                          "slides": [{"bg": "#ffffff", "items": list(items)}]})
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    return xml, read_pptx(data, "t.pptx")["spec"]["slides"][0]["items"]


@needs_js
@pytest.mark.parametrize("ends", [(10, 10, 40, 60), (40, 10, 10, 60),
                                  (10, 60, 40, 10), (40, 60, 10, 10)])
def test_an_elbow_goes_out_the_way_it_is_drawn(ends):
    line = dict(zip(("x1", "y1", "x2", "y2"), ends, strict=True),
                t="line", color="#c00000", bend="v", name="Reports to")
    xml, (back,) = _written(line)
    assert 'prst="bentConnector3"' in xml
    assert (back["bend"], back["name"]) == ("v", "Reports to")
    assert [round(back[k], 1) for k in ("x1", "y1", "x2", "y2")] == list(ends)


@needs_js
def test_a_line_keeps_its_corners_its_arrow_and_its_link():
    line = {"t": "line", "x1": 10, "y1": 10, "x2": 60, "y2": 50,
            "mid": [[60, 10], [60, 30]], "sharp": 1, "color": "#c00000",
            "head": "triangle", "name": "Route",
            "link": {"to": "url", "href": "https://example.org/"}}
    xml, (back,) = _written(line)
    assert "hlinkClick" in xml.split('name="Route"')[1].split("</p:sp>")[0]
    assert back["t"] == "line" and back["name"] == "Route"
    assert back["mid"] == [[60, 10], [60, 30]] and back["sharp"] == 1
    assert back["head"] == "triangle" and back["link"]


@needs_js
def test_a_pen_stroke_leaves_as_its_curve_and_comes_back_as_its_points():
    pts = [[0, 0.5], [0.25, 0], [0.6, 1], [1, 0.25]]
    draw = {"t": "draw", "x": 10, "y": 10, "w": 40, "h": 30, "pts": pts,
            "color": "#c00000", "smooth": True, "name": "Loop"}
    xml, (back,) = _written(draw)
    assert xml.count("<a:cubicBezTo>") == 3
    assert [[round(v, 3) for v in p] for p in back["pts"]] == pts
    assert back["name"] == "Loop" and not back.get("sharp")
    # ...and one with corners as straight pieces
    xml, (back,) = _written(dict(draw, smooth=False))
    assert "<a:cubicBezTo>" not in xml and back["sharp"] == 1


@needs_js
def test_every_kind_leaves_with_the_name_it_was_given():
    xml, _ = _written(
        {"t": "line", "x1": 1, "y1": 1, "x2": 9, "y2": 9, "name": "Edge & co"},
        {"t": "table", "x": 5, "y": 20, "w": 40, "h": 15, "grid": 1,
         "rows": [["a", "b"]], "name": "Totals"},
        {"t": "chart", "x": 55, "y": 40, "w": 40, "h": 30, "ct": "bar",
         "cats": ["Jan"], "numeric": False, "ink": "#111111",
         "series": [{"name": "One", "ys": [3], "color": "#4fb3d9"}],
         "name": "Rain"},
        {"t": "line", "x1": 1, "y1": 90, "x2": 9, "y2": 90})
    for name in ("Edge &amp; co", "Totals", "Rain", "Line 5"):
        assert f'name="{name}"' in xml, name
