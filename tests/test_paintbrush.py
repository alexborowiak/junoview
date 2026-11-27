"""The paintbrush: brushes, smoothing, pressure and joining.

Pen, pencil, marker and highlighter kinds, smoothing, pen pressure, an
eraser and joining strokes into one drawing. The pure parts are lifted out
of the deck and run here; the browser half is test_paintbrush_in_a_browser.py.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook import deck_schema

DECK = assets.deck_js()
FNS = ("brushOf", "brushLook", "pressK", "drawStrokes", "penSmooth",
       "penSmoothN", "penPressures", "penJoinGeom", "penSplitGeom")


def run(body):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = ("var BRUSHES={pen:1,pencil:1,marker:1,hl:1};\n"
           + "".join(lift_fn(DECK, n) + "\n" for n in FNS)
           + "console.log(JSON.stringify((function(){" + body + "})()));")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:1500]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_each_brush_has_its_look_and_an_old_drawing_is_the_pen():
    got = run("""return [brushOf({}),brushOf({brush:'hl'}),brushOf({brush:'x'}),
      brushLook('pen'),brushLook('hl').op,brushLook('marker').k,
      brushLook('pencil').grain];""")
    assert got[:3] == ["pen", "hl", "pen"]
    assert got[3] == {"k": 1, "op": 1, "cap": "round"}
    assert got[4] < 0.5 and got[5] > 1 and got[6] == 1


def test_pressure_widens_and_half_way_is_the_pen():
    got = run("return [pressK(0.5),pressK(0),pressK(1),pressK(undefined)];")
    assert got[0] == 1 and got[1] < 0.4 and got[2] > 1.5 and got[3] == 1


def test_smoothing_keeps_the_ends_and_evens_a_zigzag():
    got = run("""var z=[[0,0],[1,1],[2,0],[3,1],[4,0],[5,1],[6,0]];
      var s=penSmooth(z,2);
      return [s[0],s[6],Math.max.apply(null,s.slice(1,6).map(function(q){
        return Math.abs(q[1]-0.5);})),penSmooth(z,0).length,
        penSmoothN([0.1,null,0.9],1)];""")
    assert got[0] == [0, 0] and got[1] == [6, 0]
    assert got[2] < 0.25              # the zigzag's swing, much reduced
    assert got[3] == 7
    assert got[4][0] == 0.1 and got[4][2] == 0.9


def test_only_a_varying_stylus_pressure_is_kept():
    got = run("""return [penPressures([null,null,null]),
      penPressures([0.5,0.51,0.52]),penPressures([0.2,0.6,0.912]),
      penPressures([0.2,null,null,null,0.9])];""")
    assert got[0] is None and got[1] is None and got[3] is None
    assert got[2] == [0.2, 0.6, 0.91]


def test_joining_puts_every_stroke_in_one_box_and_splitting_gives_them_back():
    got = run("""var a={x:10,y:10,w:10,h:10,pts:[[0,0],[1,1]],pw:[0.2,0.8]};
      var b={x:30,y:40,w:20,h:10,pts:[[0,0],[1,0]]};
      var g=penJoinGeom([a,b]);
      var back=penSplitGeom(g);
      return {g:g,strokes:drawStrokes(g).length,back:back};""")
    g = got["g"]
    assert [g["x"], g["y"], g["w"], g["h"]] == [10, 10, 40, 30]
    assert g["pts"] == [[0, 0], [0.25, 0.3333]] and g["pw"] == [0.2, 0.8]
    assert g["more"] == [{"pts": [[0.5, 1], [1, 1]]}]
    assert got["strokes"] == 2
    a2, b2 = got["back"]
    assert [round(a2[k], 2) for k in "xywh"] == [10, 10, 10, 10]
    assert a2["pw"] == [0.2, 0.8]
    assert [round(b2[k], 3) for k in "xy"] == [30, 39.25]   # a flat stroke
    assert round(b2["w"], 3) == 20 and b2["h"] == 1.5      # gets a floor


def test_the_doors_and_the_format():
    html = assets.load("html/deck.html")
    for i in ('id="pen-brush"', 'id="pen-sm"', 'id="pen-join"',
              '<option value="hl">Highlighter</option>',
              '<option value="eraser">Eraser</option>'):
        assert i in html, i
    assert "if(kind==='draw'&&penGet().b==='eraser'){penErase(layer,s,p0);return;}" \
        in DECK
    assert "row('Join into one drawing'" in DECK
    assert "row('Split into strokes'" in DECK
    assert "strokes:dst.map(function(st){return st.pts;})" in DECK
    doc = deck_schema.ANNOT_KINDS["draw"][1]
    assert "`brush`" in doc and "`pw`" in doc and "`more`" in doc
    assert "`more`" in open("DECK-FORMAT.md", encoding="utf-8").read()


def test_the_eraser_reaches_a_stroke_between_its_points():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = lift_fn(DECK, "penNear") + """
console.log(JSON.stringify([penNear([[0,0],[100,0]],50,6,10),
  penNear([[0,0],[100,0]],50,16,10),penNear([[5,5]],8,9,10),
  penNear([[0,0],[100,0]],120,0,10)]));"""
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:1500]
    assert json.loads(r.stdout.strip().splitlines()[-1]) == [
        True, False, True, False]
