"""Words in a shape: what a box says, how its letters are bent, and the shape
going to PowerPoint and coming back.

The letters here are measured by hand (half as wide as they are tall, lines
1.35 apart), so what bends them runs as it ships without a page. The way to
PowerPoint goes the whole distance: the frame and the preset the deck works
out (twpPptx), the file, what the reader says of it and the box the deck makes
of that.
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import tempfile
import zipfile
from itertools import pairwise
from pathlib import Path

import pytest

from helpers_js import build_pptx, js_engine, lift_fn, warps_js
from junoview import assets
from junoview.notebook.pptx_read import read_pptx
from test_pptx_import import _to_pres

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

DECK = assets.deck_js()
WORDS = "Kelp forests of the south"
PAGE = {"title": "t", "widthMm": 338.67, "heightMm": 190.5}

HARNESS = """
var SW_REF_H=720,F0=20;
function pageOf(){return {aw:16,ah:9};}
function pptxBox(a){return {x:a.x,y:a.y,w:a.w,h:a.h||0};}
/* the flat words of a box 400 px wide, measured */
function flat(text,al){
  return {al:al||'left',z:1,l:0,w:400,top:0,bx:0,by:0,edge:0,over:0,W:400,
    words:text,lines:text.split('\\n').map(function(t,i){
      var wd=0,long=t.length*F0/2,
        x=al==='center'?(400-long)/2:al==='right'?400-long:0;
      return {y:F0+i*1.35*F0,t:-F0,b:0.35*F0,
        g:Array.from(t).map(function(c,j){
          if(c===' ') wd++;
          return {t:c,sp:c===' ',x:x+j*F0/2,w:F0/2,f:F0,o:0,wd:wd,r:{}};})};
    })};
}
/* ...bent, as twpMake does */
function bent(text,a){
  var w=twpOf(a),F=flat(text,a.align),G=twpGrow(F,w),out,h=60;
  if(w.k==='arch'){h=twpArchH(G,w.v);out=twpBend(G,w,[F.W,h]);}
  else {
    out=twpBend(G,w);
    twpShift(out,1,-out.x0,-out.y0);h=out.y1-out.y0;
  }
  return {F:F,G:G,out:out,w:w,k:1,h:h};
}
/* the middles of the letters, on their baselines, and how each is turned */
function feet(D){return D.out.lines.map(function(l){return l.g.map(function(q){
  var p=twpSpot(q,q.w/2,0),m=q.m;
  return [p[0],p[1],Math.atan2(m[1],m[0])*180/Math.PI,
    Math.sqrt(Math.abs(m[0]*m[3]-m[1]*m[2]))];});});}
function item(text,a){
  return {t:'text',x:a.x,y:a.y,w:a.w,h:a.h||0,text:text.replace(/\\n/g,' '),
    sizePct:F0/7.2,rot:a.rot,align:a.align||'',fx:null,
    bgc:a.bgc||'',color:'#123456',
    paras:[{runs:[{t:text.replace(/\\n/g,' ')}]}]};
}
function sent(text,a){
  var D=bent(text,a),ti=item(text,a);
  twpPptx(ti,a,{},{_twpOut:D});
  return ti;
}
"""


def _js(expr: str, given=None):
    """What `expr` is, with `given` in it as A."""
    cmd, env = js_engine()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(
            lift_fn(DECK, "pptIns") + "\n" + warps_js() + HARNESS
            + "var A=" + json.dumps(given) + ",WORDS=" + json.dumps(WORDS)
            + ";\nconsole.log(JSON.stringify(" + expr + "));\n",
            encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def near(a, b, by=0.02):
    return a == pytest.approx(b, abs=by)


# ---- a highlight's drawing, bent with the words ----------------------------

def _bent(d, width, line=False, spot="[x,y]"):
    """A path's data once every point is put where `spot` says: each of its
    pieces as points, and whether it closes."""
    got = _js("twpBent(A.d,function(x,y){return " + spot + ";},A.w,A.l)",
              {"d": d, "w": width, "l": line})
    return [[[float(v) for v in p.split()] for p in
             re.split("[ML]", piece.rstrip("Z"))[1:]]
            for piece in re.findall(r"M[^M]*", got)], got.endswith("Z")


def test_a_band_follows_the_words_in_short_steps():
    (band,), shut = _bent("M0 0L10 0L10 1L0 1Z", 10, spot="[x,y+x*x/100]")
    assert shut and len(band) > 160
    for x, y in band:
        # its top and its foot, and straight down at each end
        over = y - x * x / 100
        assert near(over, 0) or near(over, 1) or x in (0, 10), (x, y)
    assert {(x, y) for x, y in band} >= {(0, 0), (10, 1), (10, 2), (0, 1)}


def test_curves_that_carry_on_from_the_last_one():
    def at(points, x):
        return min(points, key=lambda p: abs(p[0] - x))[1]
    (wave,), _ = _bent("M0 0Q1 2 2 0T4 0", 4, line=True)
    # as far under as it was over
    assert near(at(wave, 1), 1) and near(at(wave, 3), -1)
    assert wave[-1] == [4, 0]
    (s,), _ = _bent("M0 0C0 1 1 1 1 0S2 -1 2 0", 2, line=True)
    assert near(at(s, 0.5), 0.75) and near(at(s, 1.5), -0.75)


def test_what_goes_on_into_the_next_piece_is_cut_where_that_begins():
    (band,), shut = _bent("M-2 0L12 0L12 1L-2 1Z", 10)
    assert shut
    assert min(x for x, _ in band) == 0 and max(x for x, _ in band) == 10
    # a box's line is left open there: no end is drawn across the words
    pieces, shut = _bent("M-2 0L12 0L12 1L-2 1Z", 10, line=True)
    assert not shut and len(pieces) == 2
    top, foot = pieces
    assert {y for _, y in top} == {0} and {y for _, y in foot} == {1}
    assert near(min(x for x, _ in top), 0) and near(max(x for x, _ in top), 10)
    assert near(min(x for x, _ in foot), 0)


# ---- what a box says -------------------------------------------------------

def test_what_a_box_says_is_checked():
    got = _js("""[
      {arc:30},{arc:0},{arc:'x'},{},{warp:{k:'nope',v:40}},
      {warp:{k:'wave',v:40,n:2,p:-90}},{warp:{k:'wave',v:400,n:1,p:0}},
      {warp:{k:'circle',v:50,p:0}},{warp:{k:'circle',v:50}},
      {warp:{k:'rise',v:0}},{warp:{k:'',gr:120,ga:45}},
      {warp:{k:'peak',v:50,up:1,n:3}},{warp:{k:'rise',v:20,up:1,sp:0.1}},
      {warp:{k:'',sp:0.5}}].map(twpOf)""")
    assert got == [
        {"k": "arch", "v": 30}, None, None, None, None,
        # the other way round the page's own way of counting
        {"k": "wave", "v": 40, "n": 2, "p": 270}, {"k": "wave", "v": 100},
        # the top is a place to start a circle, and not the same as none
        {"k": "circle", "v": 50, "p": 0}, {"k": "circle", "v": 50},
        None, {"k": "", "gr": 120, "ga": 45},
        # only what does something for the shape
        {"k": "peak", "v": 50}, {"k": "rise", "v": 20, "up": 1, "sp": 0.1},
        None]


def test_a_plain_arch_stays_what_an_older_build_draws():
    got = _js("""[{k:'arch',v:30},{k:'arch',v:30,up:1},{k:'arch',v:30,sp:0.1},
      {k:'wave',v:30},null].map(function(w){
        var a={k:'text',arc:5,warp:{k:'rise',v:9}};twpPut(a,w);return a;})""")
    assert got[0] == {"k": "text", "arc": 30}
    assert got[1] == {"k": "text", "warp": {"k": "arch", "v": 30, "up": 1}}
    assert got[2] == {"k": "text", "warp": {"k": "arch", "v": 30, "sp": 0.1}}
    assert got[3] == {"k": "text", "warp": {"k": "wave", "v": 30}}
    assert got[4] == {"k": "text"}


def test_a_list_has_no_shape():
    assert _js("""[{k:'text',arc:30},{k:'text',arc:30,list:'bullet'},
      {k:'rect',arc:30},{k:'text'}].map(twpOn)""") == [
        True, False, False, False]


# ---- how the letters are bent ----------------------------------------------

def test_an_arch_is_the_same_on_both_sides():
    for v in (45, -45):
        row = _js("feet(bent('Kelp forests here',{arc:A}))", v)[0]
        n = len(row)
        xs, ys = [p[0] for p in row], [p[1] for p in row]
        assert xs == sorted(xs)
        for i in range(n):
            assert near(xs[i] + xs[n - 1 - i], xs[0] + xs[-1], 0.2)
            assert near(ys[i], ys[n - 1 - i], 0.2)
            assert near(row[i][2], -row[n - 1 - i][2], 0.2)
        mid = ys[n // 2]
        assert (mid < ys[0]) if v > 0 else (mid > ys[0])
        assert all(near(p[3], 1, 1e-6) for p in row)       # all one size


def test_a_circle_goes_as_far_round_as_it_says():
    """Half of the way round: the last letter is opposite the first, every
    letter is as far from the middle, and turned to face away from it."""
    top, foot, all_round = _js("""[50,-50,100].map(function(v){
      var D=bent('Kelp forests of the south',{warp:{k:'circle',v:v}});
      return [feet(D)[0],D.out.dx,D.out.dy];})""")
    for (row, x, y), up in ((top, 1), (foot, -1), (all_round, 1)):
        far = [((p[0] - x) ** 2 + (p[1] - y) ** 2) ** 0.5 for p in row]
        assert max(far) - min(far) < 0.3
        mid = row[len(row) // 2]
        assert near(mid[0], x, 1) and (mid[1] < y) == (up > 0)
        assert near(mid[2], 0, 1)                      # upright in the middle
    row, x, y = top
    assert near(row[0][1], row[-1][1], 0.5) and abs(row[0][1] - y) < 12
    # all the way round, its ends do not touch
    row, x, y = all_round
    assert abs(row[0][0] - row[-1][0]) > 10


def test_where_a_circle_starts():
    row = _js("""(function(){var D=bent('Kelp',{warp:{k:'circle',v:20,p:90}}),
      r=feet(D)[0];return [r[0][0]-D.out.dx,r[0][1]-D.out.dy];})()""")
    # a quarter of the way round from the top is the right
    assert row[0] > 15 and abs(row[1]) < 8


def test_a_slope_is_straight_and_keeps_its_letters_standing():
    row = _js("feet(bent('Kelp forests',{warp:{k:'rise',v:50}}))")[0]
    step = [row[i][1] - row[i + 1][1] for i in range(len(row) - 1)]
    assert step[0] > 2 and max(step) - min(step) < 1e-6
    assert all(near(row[i + 1][0] - row[i][0], 10) for i in range(11))


def test_waves_go_as_many_times_and_from_where_they_say():
    one, two, turned = _js("""[{k:'flag',v:50},{k:'flag',v:50,n:2},
      {k:'flag',v:50,p:180}].map(function(w){
        return feet(bent('abcdefghijklmnopqrstuvwxyz',{warp:w}))[0].map(
          function(p){return p[1];});})""")

    def turns(ys):
        d = [b - a for a, b in pairwise(ys)]
        return sum(1 for a, b in pairwise(d) if a * b < 0)
    assert turns(one) == 2 and turns(two) == 4
    assert one[6] < one[0] and turned[6] > turned[0]


def test_a_stair_is_a_word():
    row = _js("feet(bent('one two three',{warp:{k:'stairs',v:60}}))")[0]
    ys = [round(p[1], 3) for p in row]
    assert ys[0] == ys[1] == ys[2] and ys[4] == ys[5] == ys[6]
    assert ys[0] > ys[4] > ys[8] and all(near(p[2], 0) for p in row)


def test_a_bulge_keeps_the_width_the_words_have():
    flat, big, pinch = _js("""[0,60,-60].map(function(v){
      var a={warp:v?{k:'bulge',v:v}:{k:'rise',v:0.1}};
      var r=feet(bent('Kelp forests here',a))[0];
      return [r[0],r[8],r[16]];})""")
    assert big[1][3] > 1.5 * big[0][3] and near(big[0][3], big[2][3], 0.02)
    assert pinch[0][3] > 1.5 * pinch[1][3]
    assert big[2][0] - big[0][0] == pytest.approx(
        flat[2][0] - flat[0][0], rel=0.06)


def test_letters_grow_by_as_much_as_they_say():
    """The last letter is as much bigger than the first as `gr` says (between
    their middles a little less), each by the same share of the one before,
    and the lines still begin together."""
    D = _js("""(function(){var D=bent('Kelp forests here\\nand there too',
      {warp:{k:'',gr:100}});return [feet(D),D.G.lines.map(function(l){
        return l.lo;})];})()""")
    sizes = [p[3] for p in D[0][0]]
    share = [b / a for a, b in pairwise(sizes)]
    assert sizes[-1] / sizes[0] == pytest.approx(2 ** (16 / 17), rel=1e-3)
    assert max(share) - min(share) < 1e-6
    assert near(D[1][0], D[1][1])
    # ...down the page it is the lines that grow
    down = _js("feet(bent('abc\\ndef\\nghi',{warp:{k:'',gr:100,ga:90}}))")
    assert down[0][1][3] < down[1][1][3] < down[2][1][3]
    # ...and across it, both
    both = _js("feet(bent('abc\\ndef',{warp:{k:'',gr:100,ga:45}}))")
    assert both[0][0][3] < both[0][2][3] < both[1][2][3]
    assert both[0][0][3] < both[1][0][3]


def test_letters_that_stay_upright():
    row = _js("""feet(bent('Kelp forests here',
      {warp:{k:'wave',v:80,up:1}}))""")[0]
    assert all(near(p[2], 0) for p in row)
    assert max(p[1] for p in row) - min(p[1] for p in row) > 20


# ---- PowerPoint's presets --------------------------------------------------

@pytest.mark.parametrize("warp, prst", [
    ({"k": "arch", "v": 30}, "ArchUp"), ({"k": "arch", "v": -30}, "ArchDown"),
    ({"k": "circle", "v": 80}, "ArchUp"),
    ({"k": "circle", "v": -80}, "ArchDown"),
    ({"k": "rise", "v": 30}, "SlantUp"), ({"k": "rise", "v": -30}, "SlantDown"),
    ({"k": "stairs", "v": 30}, "SlantUp"),
    ({"k": "peak", "v": 30}, "Chevron"),
    ({"k": "peak", "v": -30}, "ChevronInverted"),
    ({"k": "flag", "v": 30}, "Wave1"), ({"k": "flag", "v": -30}, "Wave2"),
    ({"k": "flag", "v": 30, "p": 180}, "Wave2"),
    ({"k": "wave", "v": 30, "n": 2}, "DoubleWave1"),
    ({"k": "wave", "v": -30, "n": 3}, "Wave4"),
    ({"k": "flag", "v": 30, "n": 0.5}, "CanUp"),
    ({"k": "flag", "v": -30, "n": 0.5}, "CanDown"),
    ({"k": "bulge", "v": 30}, "Inflate"), ({"k": "bulge", "v": -30}, "Deflate"),
    ({"k": "fan", "v": 60}, "FadeDown"), ({"k": "fan", "v": -60}, "FadeUp"),
    ({"k": "persp", "v": 60}, "FadeUp"), ({"k": "persp", "v": -60}, "FadeDown"),
    ({"k": "", "gr": 120}, "FadeLeft"), ({"k": "", "gr": -60}, "FadeRight"),
    ({"k": "", "gr": 120, "ga": 90}, "FadeUp"),
])
def test_each_shape_has_its_preset(warp, prst):
    got = _js("sent(WORDS,{x:10,y:10,w:50,warp:A}).warp", warp)
    assert got["prst"] == "text" + prst
    (name, v), = got["adj"].items()
    assert name == ("adj1" if "Wave" in prst else "adj")
    assert v == int(v) and 0 <= v <= 21600000
    assert got["look"]["w"] == warp


def test_a_slope_climbs_as_far_in_the_frame():
    """The letters keep what is left of the frame's height once the slope has
    taken its own, whatever the lines' lengths are."""
    for text, lines in ((WORDS, 1), ("Kelp forests of\nthe", 2)):
        got = _js("twpPreset(bent(A,{warp:{k:'rise',v:40}}))", text)
        letters = (0.72 + 0.21 + 1.35 * (lines - 1)) * 20
        if lines == 2:
            letters -= 0.21 * 20            # nothing hangs under "the"
        assert got["h"] * (1 - got["adj"]["adj"] / 1e5) == pytest.approx(
            letters, abs=0.5)
        # the tangent of 40 percent of 45 degrees, over the whole width
        long = max(len(t) for t in text.split("\n")) * 10
        assert got["h"] * got["adj"]["adj"] / 1e5 == pytest.approx(
            0.32492 * long, rel=0.02)
        assert near(got["w"], long, 1)


def test_past_what_a_preset_can_do_the_letters_keep_their_size():
    """PowerPoint's waves go up and down by a fifth of their frame at most, so
    a deeper one is written as deep as that with its letters as tall."""
    small, big = _js("""[8,90].map(function(v){
      return twpPreset(bent(WORDS,{warp:{k:'flag',v:v}}));})""")
    assert small["adj"]["adj1"] < 20000 and big["adj"]["adj1"] == 20000
    for q in (small, big):
        assert q["h"] * (1 - 2 * 0.962 * q["adj"]["adj1"] / 1e5) == \
            pytest.approx(0.93 * 20, abs=0.6)
    for k, prst, most in (("peak", "textChevron", 50000),
                          ("bulge", "textInflate", 20000)):
        q = _js("twpPreset(bent(WORDS,{warp:{k:A,v:100}}))", k)
        assert q["prst"] == prst and q["adj"]["adj"] == most


def test_an_arch_sits_inside_an_ellipse():
    """The tops of the letters in the middle touch the top of the frame, the
    ends are on the ellipse that fills it, and the words are in the middle of
    the half PowerPoint starts with."""
    up, down = _js("""[45,-45].map(function(v){
      var D=bent('Kelp forests here',{arc:v});
      return [twpPreset(D),feet(D)[0]];})""")
    assert up[0]["adj"] == {"adj": 180 * 60000} and down[0]["adj"] == {"adj": 0}
    for (q, row), edge in ((up, -0.85), (down, 0.21)):
        assert q["al"] == "center"
        mid = row[len(row) // 2]
        top = q["y"] if edge < 0 else q["y"] + q["h"]
        assert near(mid[1] + edge * 20, top, 0.6)
        assert near(q["x"] + q["w"] / 2, 200, 0.5)
        x = (row[0][0] - 200) / (q["w"] / 2)
        y = (row[0][1] - q["y"] - q["h"] / 2) / (q["h"] / 2)
        r = (x * x + y * y) ** 0.5
        # (its baseline is inside by about the letters' own height)
        assert 0.6 < r < 1.02


def test_a_circle_is_turned_to_where_it_starts():
    half, full, start, foot = _js("""[{v:50},{v:100},{v:50,p:270},
      {v:-50,p:270}].map(function(w){w.k='circle';
        return twpPreset(bent(WORDS,{warp:w}));})""")
    assert half["w"] == half["h"] and half["rot"] == 0
    assert half["adj"]["adj"] <= 180 * 60000 and half["al"] == "center"
    # all the way round, as far as the preset goes
    assert 91 * 60000 <= full["adj"]["adj"] < 110 * 60000
    # from the left, over the top: the path starts at its lower left
    assert start["al"] == "left"
    assert (start["adj"]["adj"] / 60000 + start["rot"] + 90) % 360 == \
        pytest.approx(270, abs=0.1)
    # along the foot it starts at 180 less its number, the other way round
    assert (180 - foot["adj"]["adj"] / 60000 + foot["rot"] + 90) % 360 == \
        pytest.approx(270, abs=0.1)


def test_each_line_ends_where_the_slide_broke_it():
    """With as many spaces as there were, a break of the words' own left
    alone, and nothing at a paragraph's end."""
    got = _js("""(function(){
      function go(runs,lines){
        var ps=runs.map(function(r){return {runs:r};});
        twpBreaks(ps,flat(lines));
        return ps.map(function(p){return p.runs.map(function(r){
          return r.br?(r.soft==null?'br':r.soft):r.t;});});
      }
      return [
        go([[{t:'one two three'}]],'one two\\nthree'),
        go([[{t:'one two  '},{t:'three',b:1}]],'one two\\nthree'),
        go([[{t:'one'},{br:1},{t:'two'}],[{t:'six'}]],'one\\ntwo\\nsix'),
        go([[{t:'one '},{br:1},{t:'two'}]],'one\\ntwo'),
        go([[{t:'averylongword'}]],'avery\\nlongword'),
        go([[{t:'not the words'}]],'drawn')];})()""")
    assert got == [
        [["one two", 1, "three"]], [["one two", 2, "three"]],
        [["one", "br", "two"], ["six"]], [["one", "br", "two"]],
        [["avery", 0, "longword"]], [["not the words"]]]


# ---- there and back --------------------------------------------------------

BOXES = {
    "arch": {"arc": 45}, "valley": {"arc": -30},
    "two lines": {"arc": 30, "align": "right"},
    "spaced": {"warp": {"k": "arch", "v": 30, "sp": 0.2}},
    "wave": {"warp": {"k": "wave", "v": 60, "n": 1.5, "p": 45}, "rot": 20},
    "stairs": {"warp": {"k": "stairs", "v": -40}},
    "upright": {"warp": {"k": "rise", "v": 30, "up": 1}},
    "circle": {"warp": {"k": "circle", "v": -70, "p": 200}, "rot": 45},
    "grow": {"warp": {"k": "", "gr": 120, "ga": 315}},
    "grow and bend": {"warp": {"k": "flag", "v": 20, "gr": 50}},
    "a ground": {"warp": {"k": "persp", "v": 60}, "bgc": "#ffeeaa"},
}


def _items(boxes: dict) -> list[dict]:
    """Each box as the writer gets it, in two lines if it says so."""
    return _js("A.map(function(q){return sent(q[0],q[1]);})", [
        ["Kelp forests\nof the south" if "two" in n else WORDS,
         {"k": "text", "x": 20, "y": 30, "w": 40, **a}]
        for n, a in boxes.items()])


def _file(items: list[dict]) -> bytes:
    data, _ = build_pptx({**PAGE, "slides": [
        {"bg": "#ffffff", "items": items}]})
    return data


def _slide(data: bytes) -> str:
    return zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")


def _swap(data: bytes, was: str, now) -> bytes:
    """The same file with something else in its slide."""
    out = io.BytesIO()
    src = zipfile.ZipFile(io.BytesIO(data))
    with zipfile.ZipFile(out, "w") as z:
        for n in src.namelist():
            b = src.read(n)
            if n == "ppt/slides/slide1.xml":
                b = re.sub(was, now, b.decode("utf-8")).encode("utf-8")
            z.writestr(n, b)
    return out.getvalue()


def _back(data: bytes) -> list[dict]:
    return _to_pres(read_pptx(data, "x.pptx")["spec"])["pr"]["slides"][0][
        "annots"]


def test_every_shape_comes_back_as_it_was():
    got = _back(_file(_items(BOXES)))
    for (name, was), a in zip(BOXES.items(), got, strict=True):
        for k in ("arc", "warp", "align"):
            assert a.get(k) == was.get(k), (name, k)
        assert near(a["x"], 20) and near(a["y"], 30), name
        assert near(a["w"], 40), name
        assert near(a.get("rot", 0), was.get("rot", 0)), name
        # nothing of the frame PowerPoint needs is left on the box
        for k in ("fh", "va", "fit", "nowrap", "chs", "lh"):
            assert k not in a, (name, k)
        # the words wrap by themselves again
        assert a["text"] == WORDS, name


def test_the_words_go_out_bent_and_alone_in_their_frame():
    xml = _slide(_file(_items({"wave": {"warp": {"k": "flag", "v": 20}}})))
    body = re.search(r"<a:bodyPr.*?</a:bodyPr>", xml).group(0)
    assert body.startswith('<a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" '
                           'bIns="0"')
    # the preset is the first thing in it, and nothing else sizes the words
    assert re.search(r'anchor="t"><a:prstTxWarp prst="textWave1"><a:avLst>'
                     r'<a:gd name="adj1" fmla="val \d+"/></a:avLst>'
                     r'</a:prstTxWarp><a:noAutofit/></a:bodyPr>', body)


def test_room_between_the_letters_is_the_words_own_there():
    it, = _items({"spaced": {"warp": {"k": "arch", "v": 30, "sp": 0.2}}})
    assert it["fx"]["chs"] == 0.2
    it, = _js("""[(function(){var a={k:'text',x:1,y:1,w:40,chs:0.1,
        warp:{k:'circle',v:50,sp:0.2}},D=bent('a b',a),ti=item('a b',a);
      ti.fx={chs:0.1};ti.paras[0].runs=[{t:'a ',fx:null},{t:'b',fx:{chs:0.5}}];
      twpPptx(ti,a,{},{_twpOut:D});return ti;})()]""")
    assert near(it["fx"]["chs"], 0.3, 1e-9)
    assert near(it["paras"][0]["runs"][1]["fx"]["chs"], 0.7, 1e-9)


def test_a_box_with_a_ground_keeps_its_place():
    """Its frame is the room round its words, and a circle's turn is the
    words' alone."""
    ground, circle = _items({
        "ground": {"warp": {"k": "flag", "v": 30}, "bgc": "#ffeeaa", "h": 30},
        "circle": {"warp": {"k": "circle", "v": 50, "p": 270},
                   "bgc": "#ffeeaa", "h": 30}})
    assert [ground[k] for k in ("x", "y", "w")] == [20, 30, 40]
    assert len(ground["ins"]) == 4 and ground["warp"]["rot"] == 0
    assert circle["warp"]["rot"] != 0 and not circle.get("rot")
    xml = _slide(_file([circle]))
    assert re.search(r'<a:bodyPr rot="\d+" wrap="none"', xml)
    assert "<a:xfrm rot=" not in xml


def test_what_powerpoint_changed_since_is_powerpoints():
    """Another preset, another number or another size: the deck's own shape is
    of the old one. Its lines stay where they were broken."""
    data = _file(_items({"two lines": {"warp": {"k": "flag", "v": 20}}}))
    same, = read_pptx(data, "x.pptx")["spec"]["slides"][0]["items"]
    assert same["warp"]["look"]["w"] == {"k": "flag", "v": 20}
    assert same["text"] == WORDS
    for was, now in ((r'prst="textWave1"', 'prst="textWave2"'),
                     (r'fmla="val \d+"', 'fmla="val 900"'),
                     (r'<a:ext cx="\d+"', '<a:ext cx="5000000"')):
        it, = read_pptx(_swap(data, was, now), "x.pptx")["spec"]["slides"][
            0]["items"]
        assert "look" not in it["warp"], was
        assert it["text"] == "Kelp forests\nof the south"
        a, = _to_pres({**PAGE, "slides": [{"items": [it]}]})["pr"]["slides"][
            0]["annots"]
        assert a["warp"]["k"] == "flag", was


@pytest.mark.parametrize("look", [
    '{"w":{"k":"nope","v":9},"b":[10,10]}', '{"w":7}', "[]", "7", "{",
    '{"w":{"k":"flag","v":1e99},"b":["x",-4]}',
    '{"w":{"k":"flag","v":20},"b":[40,10],"al":"up","ins":"x","fh":-3,'
    '"va":"z","fit":"y","ind":"q"}'])
def test_a_look_that_makes_no_sense_does_no_harm(look):
    data = _file(_items({"wave": {"warp": {"k": "flag", "v": 20}}}))
    a, = _back(_swap(
        data, r'(<jv:warp [^>]*?d=")[^"]*"',
        lambda m: m.group(1) + look.replace('"', "&quot;") + '"'))
    assert a["text"] == WORDS
    for k in ("align", "ins", "va", "fit", "ind", "fh", "w", "x", "size"):
        v = a.get(k)
        assert v is None or k in ("align", "va", "fit") and v in (
            "center", "m") or k == "ins" and len(v) == 4 \
            or isinstance(v, (int, float)) and 0 <= v <= 100, (k, v)


# ---- PowerPoint's own WordArt ----------------------------------------------

PRESETS = """ArchUp ArchDown Circle Button ArchUpPour ArchDownPour CirclePour
ButtonPour CurveUp CurveDown CanUp CanDown Wave1 Wave2 DoubleWave1 Wave4 Inflate
Deflate InflateBottom DeflateBottom InflateTop DeflateTop DeflateInflate
DeflateInflateDeflate FadeRight FadeLeft FadeUp FadeDown SlantUp SlantDown
CascadeUp CascadeDown Stop Triangle TriangleInverted Chevron ChevronInverted
RingInside RingOutside Plain""".split()


def _art(prst: str, adj: dict | None = None, **k) -> dict:
    return {"t": "text", "x": 10, "y": 20, "w": 30, "h": 20, "text": WORDS,
            "sizePct": 5, "nowrap": True, "ins": [0, 0, 0, 0],
            "warp": {"prst": "text" + prst, "adj": adj or {}, "ar": 1.7778},
            **k}


def _open(items: list[dict]) -> list[dict]:
    return _to_pres({**PAGE, "slides": [{"items": items}]})["pr"]["slides"][
        0]["annots"]


def test_every_preset_of_powerpoints_is_read_as_something_near():
    by = dict(zip(PRESETS, _open([_art(p) for p in PRESETS]), strict=True))
    for p, a in by.items():
        assert 0.5 < a["size"] < 20, p
        # words stretched over the frame are as wide as it, near enough
        flat = p in ("Plain", "DeflateInflate", "DeflateInflateDeflate",
                     "RingInside", "RingOutside")
        assert (not a.get("warp") and not a.get("arc")) == flat, p
    assert by["Wave1"]["warp"]["v"] > 0 > by["Wave2"]["warp"]["v"]
    assert by["DoubleWave1"]["warp"]["n"] == 2
    assert by["SlantUp"]["warp"]["v"] == -by["SlantDown"]["warp"]["v"] > 0
    assert by["FadeUp"]["warp"]["k"] == "fan"
    assert by["FadeLeft"]["warp"] == {"k": "", "gr": 200}
    assert by["ArchUp"]["arc"] > 0 and by["Circle"]["warp"]["k"] == "circle"


def test_its_numbers_are_kept_to_what_powerpoint_allows():
    wild, = _open([_art("SlantUp", {"adj": 99999999})])
    most, = _open([_art("SlantUp", {"adj": 95000})])
    assert wild["warp"] == most["warp"]
    assert _open([_art("FadeUp", {"adj": -5})])[0].get("warp") is None


def test_an_arch_in_a_flat_frame_is_an_arch():
    """Half of the ellipse is empty, so the box is as tall as the arch: at the
    frame's top, or at its foot for a valley. One that shows its box keeps
    it."""
    up, down, box = _open([_art("ArchUp", w=60), _art("ArchDown", w=60),
                           _art("ArchUp", w=60, bgc="#ffeeaa")])
    assert up["arc"] > 0 > down["arc"] and up["y"] == 20
    assert up["fh"] < 18 and near(down["y"] + down["h"], 40, 1e-6)
    assert box["fh"] == 20 and box["arc"] > 0


def test_where_words_round_a_circle_start():
    left, mid, from_, poured = _open([
        _art("Circle", w=15, h=26), _art("Circle", w=15, h=26, align="center"),
        _art("Circle", {"adj": 270 * 60000}, w=15, h=26),
        _art("CirclePour", w=15, h=26)])
    assert left["warp"]["p"] == 270                # from the left, over the top
    assert from_["warp"]["p"] == 0                 # from the top
    # centred, as far over the middle of the way as under it
    w = mid["warp"]
    assert (w["p"] + w["v"] * 1.8) % 360 == pytest.approx(90, abs=0.3)
    assert poured["warp"]["v"] > 97                # all of it


def test_words_that_fold_at_their_box_still_do():
    long = " ".join([WORDS] * 4)
    fold, line = _open([_art("Wave1", text=long, nowrap=False),
                        _art("Wave1", text=long)])
    assert "nowrap" not in fold and line["nowrap"] == 1
    assert fold["size"] > 1.5 * line["size"]


# ---- said before it goes ---------------------------------------------------

def test_which_shapes_powerpoint_only_has_something_near():
    got = _js("""[
      {},{arc:30},{arc:30,text:'a\\nb'},{arc:30,text:'a\\nb',align:'center'},
      {warp:{k:'circle',v:40,p:90}},{warp:{k:'circle',v:40,up:1}},
      {warp:{k:'rise',v:40}},{warp:{k:'rise',v:40,gr:20}},
      {warp:{k:'flag',v:15}},{warp:{k:'flag',v:15,n:3}},
      {warp:{k:'flag',v:60}},{warp:{k:'wave',v:15}},
      {warp:{k:'stairs',v:15}},{warp:{k:'',gr:40}},
      {warp:{k:'stairs',v:15},list:'bullet'}].map(function(a){
        a.k='text';a.text=a.text||'a b';return twpSame(a)?1:0;})""")
    assert got == [1, 1, 0, 1, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 1]
