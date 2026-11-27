""""Order on this slide" moves the reveal as well as the numbers.

The panel sets "the order things are numbered and revealed in", and Quick
animate writes both orders, so the panel's arrows must write the reveal
order as well as the reading order (`rord`). The slide's build steps are
dealt back out in the new reading order. Run here, lifted out of the deck
as it ships.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    lifted = lift_fn(assets.deck_js(), "rdAnimFollow")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text("function out(v){console.log(JSON.stringify(v));}\n"
                     + lifted + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_build_steps_follow_the_new_reading_order():
    got = _run("""
      var s={annots:[{anim:{order:1}},{k:'text'},{anim:{order:2}},
                     {anim:{order:3}}]};
      rdAnimFollow(s,[3,0,1,2]);           // the last one now reads first
      out(s.annots.map(function(a){return a.anim?a.anim.order:0;}));""")
    assert got == [2, 0, 3, 1]


def test_a_shared_step_stays_shared_and_unanimated_things_stay_put():
    got = _run("""
      var s={annots:[{anim:{order:1}},{anim:{order:1}},{k:'rect'},
                     {anim:{order:2}}]};
      rdAnimFollow(s,[0,2,3,1]);
      out(s.annots.map(function(a){return a.anim?a.anim.order:'-';}));""")
    assert got == [1, 2, "-", 1]          # steps 1,1,2 dealt in reading order


def test_the_panel_calls_it_on_every_nudge():
    out = assets.deck_js()
    assert ("      s2.rord=ord.map(function(i){return s2.annots[i].oid;});\n"
            "      rdAnimFollow(s2,ord);") in out
