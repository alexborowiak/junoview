"""A master has seven spots and can carry a second piece.

mastSynth places m.cmp at m.pos and m.cmp2 at m.pos2; top and bottom,
centred, join the corners and the middle. The arithmetic that ships is run
here on two stand-in clone sets.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

JS = assets.load("js/deck/40-captions-and-components.js")

STUBS = r"""
var deep=function(o){return JSON.parse(JSON.stringify(o));};
var STORE={logo:{w:10,h:8,items:[{k:'rect'}]},
  foot:{w:60,h:6,items:[{k:'text'},{k:'rect'}]}};
var cmpStore=function(){return STORE;};
var cmpInstances=function(){return [];};
var cmpPlaceOne=function(a,it,ox,oy,W,H){a.ox=ox;a.oy=oy;};
"""


def synth(masters):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = (STUBS + lift_fn(JS, "mastContent") + "\n"
           + lift_fn(JS, "mastPlace") + "\n" + lift_fn(JS, "mastSynth")
           + "\nconsole.log(JSON.stringify(" + json.dumps(masters)
           + ".map(function(m){var s=mastSynth(m);"
           "return s?s.annots.map(function(a){return [a.k,a.ox,a.oy];}):null;})));")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:1500]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("[")][-1])


def test_bottom_centre_and_top_centre():
    got = synth([{"cmp": "foot", "pos": "bc"}, {"cmp": "logo", "pos": "tc"}])
    # the 60-wide footer centred at the bottom; the 10-wide logo at the top
    assert got[0] == [["text", 20, 91], ["rect", 20, 91]]
    assert got[1] == [["rect", 45, 3]]


def test_a_second_piece_in_a_spot_of_its_own():
    got = synth([{"cmp": "logo", "pos": "tr", "cmp2": "foot", "pos2": "bc"}])
    assert got[0] == [["rect", 87, 3], ["text", 20, 91], ["rect", 20, 91]]


def test_nothing_is_nothing_and_old_masters_draw_as_before():
    got = synth([{}, {"cmp": "logo"}, {"cmp": "logo", "pos": "br"}])
    assert got[0] is None
    assert got[1] == [["rect", 45, 46]]            # the middle, as before
    assert got[2] == [["rect", 87, 89]]


def test_the_panel_offers_them_and_a_kept_part_keeps_its_second_piece():
    assert "['bc','bottom, centred']" in JS and "['tc','top, centred']" in JS
    assert "and a second piece" in JS
    parts = assets.load("js/deck/57-parts.js")
    assert "if(m&&m.cmp2) used[m.cmp2]=1;" in parts
    assert "if(m&&m.cmp2) take(m.cmp2);" in parts
