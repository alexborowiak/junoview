"""Merge shapes: Union, Subtract, Intersect and Exclude.

The polygon clipping behind Object > Arrange > Merge shapes is pure, so it
is lifted out of the deck and run here on shapes whose answers are known:
two overlapping squares, a square with a hole cut in it, squares that only
touch, and a circle.
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets
from junoview.notebook import deck_schema

DECK = assets.deck_js()
FNS = ("shbFlatD", "shbEllipse", "shbSnap", "shbEdges", "shbHit", "shbSplit",
       "shbWind", "shbKeep", "shbBool", "shbChain", "shbTidy", "shbArea",
       "shbMany", "shbBox", "shbRingsD", "shbRingsNorm")


def run(body):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = (lift_var(DECK, "SHB_GRID") + "\n"
           + "".join(lift_fn(DECK, n) + "\n" for n in FNS)
           + "function sq(x,y,s){return [[[x,y],[x+s,y],[x+s,y+s],[x,y+s]]];}\n"
           + "console.log(JSON.stringify((function(){" + body + "})()));")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:1500]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_two_overlapping_squares_by_each_operation():
    got = run("""var A=[sq(0,0,10)],B=[sq(5,5,10)];
      return ['union','intersect','subtract','exclude'].map(function(op){
        var r=shbBool(A,B,op);return [r.length,shbArea(r)];});""")
    assert got[0][0] == 1 and got[0][1] == pytest.approx(175)
    assert got[1][0] == 1 and got[1][1] == pytest.approx(25)
    assert got[2][0] == 1 and got[2][1] == pytest.approx(75)
    # Exclude keeps the two L shapes, which meet at two corners
    assert got[3][1] == pytest.approx(150)


def test_the_union_of_two_squares_is_one_outline_of_eight_corners():
    got = run("var r=shbBool([sq(0,0,10)],[sq(5,5,10)],'union');"
              "return r[0];")
    assert len(got) == 8
    assert sorted(map(tuple, got)) == sorted([
        (0, 0), (10, 0), (10, 5), (15, 5), (15, 15), (5, 15), (5, 10),
        (0, 10)])


def test_a_square_cut_out_of_the_middle_leaves_a_hole():
    got = run("""var r=shbBool([sq(0,0,10)],[sq(3,3,4)],'subtract');
      return [r.length,shbArea(r),r.map(function(x){return shbArea([x]);})
        .sort(function(p,q){return p-q;})];""")
    assert got[0] == 2
    assert got[1] == pytest.approx(84)
    # the outline winds one way and the hole the other
    assert got[2][0] == pytest.approx(-16) and got[2][1] == pytest.approx(100)


def test_shapes_that_only_touch_or_do_not_meet():
    got = run("""return [
      shbArea(shbBool([sq(0,0,10)],[sq(10,0,10)],'union')),
      shbBool([sq(0,0,10)],[sq(10,0,10)],'union').map(function(r){
        return r.length;}),
      shbBool([sq(0,0,10)],[sq(30,0,10)],'union').length,
      shbBool([sq(0,0,10)],[sq(30,0,10)],'intersect').length,
      shbArea(shbBool([sq(0,0,10)],[sq(2,2,3)],'union'))];""")
    # sharing an edge: one rectangle, its corners only
    assert got[0] == pytest.approx(200) and got[1] == [4]
    assert got[2] == 2 and got[3] == 0
    # one inside the other: the outer one
    assert got[4] == pytest.approx(100)


def test_many_shapes_take_the_rest_away_from_the_first():
    got = run("""var A=[sq(0,0,10)],B=[sq(0,0,4)],C=[sq(6,6,4)];
      return [shbArea(shbMany([A,B,C],'subtract')),
        shbArea(shbMany([A,B,C],'union')),
        shbArea(shbMany([A,[sq(2,2,8)],[sq(4,4,8)]],'intersect')),
        shbMany([B,C,A],'intersect').length];""")
    assert got[0] == pytest.approx(68)
    assert got[1] == pytest.approx(100)
    assert got[2] == pytest.approx(36)
    assert got[3] == 0


def test_curves_are_flattened_finely():
    got = run("""var c=[[shbEllipse(0,0,10,10,0.01)]];
      var d=shbFlatD('M0 0 L10 0 L10 10 L0 10 Z M20 0 C20 10 30 10 30 0 Z',1);
      return [shbArea(shbBool(c,[],'union')),d.length,d[0].length,
        d[1].length>6,shbArea(shbBool([[d[0]]],[],'union'))];""")
    # within a hundredth of a millimetre of the curve: a fraction of a
    # per cent of the area of a circle 20 mm across
    assert got[0] == pytest.approx(math.pi * 100, rel=3e-3)
    assert got[1] == 2 and got[2] == 4 and got[3]
    assert abs(got[4]) == pytest.approx(100)


def test_a_merged_shape_keeps_its_rings_in_its_own_box():
    got = run("""var r=shbBool([sq(10,20,10)],[sq(15,25,10)],'union');
      var b=shbBox(r);
      return [b.x,b.y,b.w,b.h,b.rings[0].length,shbRingsD([[[0,0],[1,0],[1,1]]]),
        shbRingsNorm([[[0,0],[2,0],[0.5,1]],[[0,0],'x'],'y']),
        shbRingsNorm('no'),shbRingsNorm([[[0,0],[1,1]]])];""")
    assert got[:4] == [10, 20, 15, 15]
    assert got[4] == 8
    assert got[5] == "M0 0L100 0L100 100Z"
    assert got[6] == [[[0, 0], [1, 0], [0.5, 1]]]
    assert got[7] is None and got[8] is None


def test_a_merged_shape_goes_to_powerpoint_as_its_own_outline():
    import io
    import zipfile

    from helpers_js import build_pptx

    if js_engine() is None:
        pytest.skip("no JS engine")
    ring = [[0, 0], [1, 0], [1, 1], [0, 1]]
    hole = [[0.3, 0.3], [0.3, 0.7], [0.7, 0.7], [0.7, 0.3]]
    data, _ = build_pptx({"title": "t", "widthMm": 254, "heightMm": 143,
                          "slides": [{"bg": "#ffffff", "items": [
                              {"t": "rect", "x": 10, "y": 10, "w": 30,
                               "h": 30, "fill": "#ff0000",
                               "shape": "free", "rings": [ring, hole]}]}]})
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        xml = z.read("ppt/slides/slide1.xml").decode("utf-8")
    assert "<a:custGeom>" in xml and "prstGeom" not in xml
    # one path, two rings, each closed: the hole stays a hole
    assert xml.count("<a:path ") == 1 and xml.count("<a:close/>") == 2
    assert '<a:pt x="30000" y="30000"/>' in xml


def test_the_format_says_what_a_merged_shape_keeps():
    assert "rings" in deck_schema.ANNOT_COMMON
    assert "`free`" in deck_schema.ANNOT_KINDS["rect"][1]
    doc = (Path(__file__).resolve().parent.parent / "DECK-FORMAT.md"
           ).read_text(encoding="utf-8")
    assert "| `rings` |" in doc


def test_the_door_is_on_the_object_tab_beside_same_size():
    html = assets.load("html/deck.html")
    assert 'id="fmt-mergewrap"' in html and 'id="fmt-merge-menu"' in html
    i = html.index('id="fmt-samewrap"')
    assert i < html.index('id="fmt-mergewrap"') < html.index(
        '<span class="rbn-lab">Arrange</span>', i)
    # shown only with two or more shapes picked
    assert "show('#fmt-mergewrap',typeof shbPicked==='function'" \
        "&&shbPicked().length>=2);" in DECK
    assert "shbBoot();" in DECK
