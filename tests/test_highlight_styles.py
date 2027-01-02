"""The styles a highlight can have: what is kept, what is drawn, and the
nearest thing PowerPoint is given.

A highlight is still a span marked data-hl with its colour behind it, so a
build that knows no styles draws a plain marker. Its style is beside that on
data-hs, as JSON of what is not as the kind comes (HLS_KINDS in
20d-highlights.js). What only a page can do (one span round words that are
bold in the middle, a link that is not cut) is in
test_highlight_styles_in_a_browser.py.
"""
from __future__ import annotations

import io
import json
import re
import zipfile
from xml.etree import ElementTree as ET

import pytest

from helpers_js import build_pptx, js_engine, lift_fn, lift_var, run_fn
from junoview import assets
from junoview.notebook.pptx_read import read_pptx

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

_FNS = ("hlsTiled", "hlsThin", "hlsOf", "hlsAttr", "hlsAll", "hlsBack",
        "hlsN", "hlsPoly", "hlsSpan", "hlsWaveH", "hlsInk", "hlsEnds",
        "hlsOut", "hlsAt", "hlsInkCol", "hlsCss", "hlsOver", "hlsReads",
        "hlsWhole", "hlsSeen", "hlsPlain", "hlsSame", "hlsAgain", "fmhStyle",
        "fmhDress", "fmpNamed", "tfxNum", "parseColor", "toHex", "hex2",
        "clamp255", "contrast", "rgbOf", "relLum")
_VARS = ("HLS_H", "HLS_KINDS", "HLS_LIM", "HLS_DARK", "HLS_UL", "HL_MARKS",
         "TFX_COL", "FMH_LOOKS")
KINDS = ["", "pen", "brush", "fade", "box", "hatch", "dbl", "wave", "dash",
         "dot"]


def _js(body: str):
    src = assets.deck_js()
    pre = ("\n".join(lift_var(src, v) for v in _VARS) + "\n"
           + "\n".join(lift_fn(src, f) for f in _FNS) + "\n"
           + "var hlsCssKept=new Map(),hlsNext={},hlsSeq=0;\n"
           + "function tokRef(v){return /^@/.test(v)?v.slice(1):'';}\n"
           + "function tokVal(v){return v==='@accent'?'#39a9c0':v;}\n")
    return run_fn("function go(){" + pre + body + "}", "go", [[]])[0]


def _attr(*styles):
    return _js("return " + json.dumps(list(styles)) + ".map(hlsAttr);")


def test_only_what_is_not_as_it_comes_is_kept():
    plain, token, pen, half, same = _attr(
        {"c": "#fff176"}, {"c": "@accent"},
        {"k": "pen", "c": "#fff176", "t": 86, "y": 55, "r": 0.12},
        {"c": "#fff176", "t": 45, "y": 76.4, "r": 0.05, "o": 0.6},
        {"k": "wave", "c": "#123456", "n": 40, "s": 12})
    # a plain marker in a colour of its own is the span's own style, as it
    # was before there were styles; a deck colour's name needs saying
    assert plain == ""
    assert json.loads(token) == {"c": "@accent"}
    assert json.loads(pen) == {"k": "pen", "c": "#fff176"}
    assert json.loads(half) == {"c": "#fff176", "o": 0.6, "t": 45, "y": 76,
                                "r": 0.05}
    # a wave has no corners and no slant
    assert json.loads(same) == {"k": "wave", "c": "#123456"}


@pytest.mark.parametrize("bad", [
    "", "no", "[]", "7", '{"k":"constructor","c":"#fff176"}',
    '{"k":"glitter","c":"#fff176"}', '{"k":"pen"}',
    '{"k":"pen","c":"red;position:fixed"}',
    '{"k":"pen","c":"url(https://example.org/x.png)"}',
    '{"k":"pen","c":"#fff\\"><img src=x onerror=alert(1)>"}',
])
def test_a_style_nobody_made_here_is_no_style(bad):
    assert _js("return hlsAttr(" + json.dumps(bad) + ");") == ""


def test_numbers_are_held_to_what_the_sliders_can_say():
    got = json.loads(_attr({"k": "box", "c": "#000000", "t": 9999, "y": -900,
                            "r": 9, "n": 1e9, "s": "x", "g": "0.4", "w": 400,
                            "o": -3, "zz": "<b>"})[0])
    assert got == {"k": "box", "c": "#000000", "o": 0.05, "t": 160, "y": -40,
                   "r": 1.5, "n": 100, "w": 30}


def test_every_look_is_told_apart_and_is_a_style():
    looks = _js("""return FMH_LOOKS.map(function(k){return [k.id,k.name,
      k.f&&hlsAttr(fmhDress(k.f,null))];});""")
    assert [x[0] for x in looks][:2] == ["none", "mark"]
    assert len({x[2] for x in looks}) == len(looks)
    # None and a plain marker are the only ones with nothing to say
    assert [x[0] for x in looks if not x[2]] == ["none", "mark"]


@pytest.mark.parametrize("kind", KINDS)
def test_each_is_drawn_as_wellformed_svg(kind):
    """At a word's width and at a page's, joined to the next piece or not."""
    got = _js("""var o=[],f=hlsOf({k:""" + json.dumps(kind) + """,c:'#fff176',
        o:0.5});
      [0.4,1,7.3,61].forEach(function(w){[[0,0],[1,0],[1,1]].forEach(
        function(cut){o.push(hlsInk(hlsAll(f),w,hlsInkCol(f),cut));});});
      o.push(hlsAt(f,{x:10,y:20,w:300,h:36},30,null));
      o.push(JSON.stringify(hlsCss(f,[0,0])));
      return o;""")
    for x in got[:-1]:
        ET.fromstring('<svg xmlns="http://www.w3.org/2000/svg">' + x
                      + "</svg>")
        assert "NaN" not in x and "undefined" not in x and "Infinity" not in x
    css = dict(json.loads(got[-1]))
    # a picture of it on the words themselves, which moves none of them
    if kind in ("wave", "dash", "dot", "hatch"):
        assert css["backgroundRepeat"] == "round no-repeat"
        m = [float(v.replace("em", "")) for v in css["margin"].split()]
        p = [float(v.replace("em", "")) for v in css["padding"].split()]
        assert m[0] == m[2] == 0 and m[1] == -p[1] and m[3] == -p[3]
        pic = css["backgroundImage"]
    else:
        assert list(css) == ["borderImage"]
        pic = css["borderImage"]
    assert re.match(r'url\("data:image/svg\+xml,[^"()<>\\]*"?', pic)
    assert pic.count('"') == 2


def test_a_picture_has_it_where_the_words_are():
    """The export draws one line's piece in the slide's units."""
    got = _js("""return hlsAt(hlsOf({c:'#fff176',r:0.5,t:50,y:75}),
      {x:100,y:40,w:200,h:24},20,null);""")
    m = re.match(r'<g transform="translate\(([\d.]+) ([\d.]+)\) '
                 r'scale\(([\d.]+) ([\d.]+)\)"><path fill="#fff176" '
                 r'd="M([\d.]+) ([\d.]+)L([\d.]+) [\d.]+L[\d.]+ ([\d.]+)', got)
    assert m, got
    x, y, sx, sy, left, top, right, bottom = map(float, m.groups())
    # half an em out on each side, over the lower half of the letters
    assert x + left * sx == pytest.approx(90)
    assert x + right * sx == pytest.approx(310)
    assert y + top * sy == pytest.approx(52, abs=0.1)
    assert y + bottom * sy == pytest.approx(64, abs=0.1)


def test_one_that_goes_on_has_no_end_there():
    """The words of a link are a piece of their own: what is before them is
    cut where they begin, and only the last piece of one that fades does."""
    first, last, alone, on, out = _js("""
      var f=hlsOf({c:'#fff176',k:'box'}),b={x:100,y:40,w:200,h:24};
      var g=hlsAll(hlsOf({c:'#fff176',k:'fade'})),c={c:'#fff176',a:1};
      return [hlsAt(f,b,20,[0,1]),hlsAt(f,b,20,[1,0]),hlsAt(f,b,20,null),
        hlsInk(g,10,c,[0,1]),hlsInk(g,10,c,[1,0])];""")
    assert "clip" not in alone
    for x, cut in ((first, "right"), (last, "left")):
        m = re.search(r'<clipPath id="(\w+)"><rect x="([-\d.]+)" y="-1" '
                      r'width="([\d.]+)"', x)
        assert f'clip-path="url(#{m.group(1)})"' in x
        # ten em of words, and what it reaches past them on its own side
        end = float(m.group(2)) + float(m.group(3))
        if cut == "right":
            assert end == pytest.approx(10.12) and float(m.group(2)) < 0
        else:
            assert float(m.group(2)) == 0 and end > 10.12
    assert first.split('"')[1] != last.split('"')[1]
    assert "linearGradient" not in on and "linearGradient" in out


def test_words_that_could_not_be_read_on_it_get_a_colour_that_can():
    got = _js("""var dark={ink:'#ffffff',page:'#0b141d'},
        light={ink:'#22272e',page:'#ffffff'};
      function s(f,g){return hlsSeen(hlsOf(f),g);}
      return [s({c:'#fff176'},dark),s({c:'#fff176'},light),
        s({c:'#1b2a6b'},light),s({c:'#1b2a6b'},dark),
        s({c:'#fff176',o:0.3},dark),s({c:'#1b2a6b',i:HLS_DARK},dark),
        s({c:'#fff176',i:'#aa0000'},dark),s({c:'#fff176',i:'own'},dark),
        s({k:'wave',c:'#fff176'},dark),s({c:'#fff176',t:45,y:76},dark),
        s({c:'#fff176',t:45,y:76,o:1},dark)];""")
    assert [x.get("i") for x in got[:6]] == [
        "#16222c", None, "#ffffff", None, None, None]
    # a colour chosen for them, or none on purpose, is left alone
    assert [x.get("i") for x in got[6:8]] == ["#aa0000", "own"]
    # a line is not behind them, and behind half of them is let through
    assert got[8] == {"k": "wave", "c": "#fff176"}
    assert "i" not in got[9] and got[9]["o"] < 1
    assert got[10]["o"] == 1


def test_a_look_put_on_keeps_the_colour_where_it_can_be_seen():
    got = _js("""return [[{k:'pen'},{c:'#aef0b4'}],[{k:'wave'},{c:'#aef0b4'}],
      [{k:'wave'},{c:'#aa0000'}],[{},{k:'wave',c:'@accent'}],
      [{},{k:'wave',c:'#aa0000'}],[{k:'dot'},null],[{n:45,r:0.12},null]]
      .map(function(x){return fmhDress(x[0],x[1]).c;});""")
    assert got == ["#aef0b4", "@accent", "#aa0000", "#fff176", "#aa0000",
                   "@accent", "#fff176"]


def test_an_older_build_shows_a_marker_the_words_can_be_read_on():
    got = _js("""return [{c:'#fff176'},{k:'pen',c:'#fff176',o:0.5},
      {k:'wave',c:'#aa0000'},{t:9,y:101,c:'#aa0000'},{k:'hatch',c:'@accent'}]
      .map(function(f){return hlsBack(hlsOf(f));});""")
    assert got == ["rgb(255, 241, 118)", "rgba(255, 241, 118, 0.5)",
                   "rgba(170, 0, 0, 0.35)", "rgba(170, 0, 0, 0.35)",
                   "rgba(57, 169, 192, 0.35)"]


def test_what_powerpoint_and_word_are_given():
    got = _js("""return [{c:'#fff176',n:45},{k:'pen',c:'#fff176',o:0.5},
      {t:9,y:101,c:'#aa0000'},{t:5,y:101,c:'#aa0000'},{t:7,y:60,c:'#aa0000'},
      {k:'dbl',c:'#aa0000'},{k:'wave',c:'#aa0000'},{k:'wave',t:12,c:'#aa0000'},
      {k:'dash',c:'#aa0000'},{k:'dot',c:'#aa0000'},{k:'box',c:'#aa0000'},
      {c:'#fff176',i:'#16222c'}].map(function(f){
        return hlsPlain(hlsOf(f),'#ffffff');});""")
    assert got == [
        {"hl": "#fff176"}, {"hl": "#fff8bb"},
        {"ul": "heavy", "lc": "#aa0000"}, {"ul": "sng", "lc": "#aa0000"},
        {"st": 1}, {"ul": "dbl", "lc": "#aa0000"},
        {"ul": "wavy", "lc": "#aa0000"}, {"ul": "wavyHeavy", "lc": "#aa0000"},
        {"ul": "dashHeavy", "lc": "#aa0000"},
        {"ul": "dottedHeavy", "lc": "#aa0000"}, {"hl": "#e1a6a6"},
        {"ink": "#16222c", "hl": "#fff176"}]


def test_which_highlights_look_different_in_powerpoint():
    """The window before a .pptx is saved counts the boxes with one that is
    drawn: a plain band or a line under the words is the same there."""
    got = _js("""return [{c:'#fff176'},{c:'#fff176',o:0.5},{k:'wave',c:'#a00'},
      {t:7,y:101,c:'#a00'},{k:'pen',c:'#fff176'},{k:'box',c:'#a00'},
      {k:'hatch',c:'#a00'},{c:'#fff176',r:0.3},{c:'#fff176',t:45,y:76}]
      .map(function(f){return hlsSame(hlsOf(f));});""")
    assert got == [True] * 4 + [False] * 5


def _pptx(run):
    data, _ = build_pptx({"title": "t", "widthMm": 254, "heightMm": 190.5,
                          "slides": [{"items": [
                              {"t": "text", "x": 10, "y": 10, "w": 60,
                               "h": 10, "text": "mark this", "sizePct": 4,
                               "paras": [{"runs": [dict(run, t="mark"),
                                                   {"t": " this"}]}]}]}]})
    return data


def _runs(data):
    return read_pptx(data, "h.pptx")["spec"]["slides"][0]["items"][0][
        "paras"][0]["runs"]


def _recoloured(data, was, now):
    """The same file with a colour changed in PowerPoint."""
    out = io.BytesIO()
    src = zipfile.ZipFile(io.BytesIO(data))
    with zipfile.ZipFile(out, "w") as z:
        for n in src.namelist():
            b = src.read(n)
            if n == "ppt/slides/slide1.xml":
                assert was in b.decode("utf-8")
                b = b.decode("utf-8").replace(was, now).encode("utf-8")
            z.writestr(n, b)
    return out.getvalue()


def test_a_style_comes_back_from_powerpoint():
    hs = '{"k":"pen","c":"#fff176","i":"#16222c"}'
    data = _pptx({"hl": "#fff176", "hs": hs, "color": "#16222c"})
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    ET.fromstring(xml)
    # the highlight after the fill, the line before the typeface, and the
    # extension last, where the schema puts them
    assert '<a:highlight><a:srgbClr val="FFF176"/></a:highlight>' in xml
    mark, rest = _runs(data)
    assert mark["hs"] == hs and "hl" not in mark and "hs" not in rest
    # the dark words were the highlight's, not their own
    assert mark["color"] == ""


def test_a_line_under_the_words_comes_back_as_the_highlight_it_was():
    hs = '{"k":"wave","c":"#aa0000"}'
    data = _pptx({"ul": {"k": "wavy", "c": "#aa0000"}, "hs": hs})
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    assert ' u="wavy"' in xml and "<a:uFill><a:solidFill>" in xml
    mark = _runs(data)[0]
    assert mark["hs"] == hs and mark["u"] is False


def test_a_highlight_recoloured_in_powerpoint_is_powerpoints():
    data = _pptx({"hl": "#fff176", "hs": '{"k":"pen","c":"#fff176"}'})
    mark = _runs(_recoloured(
        data, '<a:highlight><a:srgbClr val="FFF176"/>',
        '<a:highlight><a:srgbClr val="00FF00"/>'))[0]
    assert "hs" not in mark and mark["hl"].lower() == "#00ff00"
