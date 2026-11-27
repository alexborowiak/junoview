"""A saved style holds everything Apply style hands round.

Apply style (STYLE_LOOK) copies underline, strike, the space after a
paragraph, the indent, opacity and shadow onto every box of a kind, so a
saved style must hold them too. Otherwise giving every caption a shadow
leaves the next new caption without one. The rules are run here, lifted out
of the deck as it ships.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    lifted = "\n".join([lift_var(src, "STYLE_MORE"),
                        lift_var(src, "STYLE_BAKED"),
                        lift_fn(src, "deep"),
                        lift_fn(src, "styleFromBox"),
                        lift_fn(src, "variantDeltaFrom"),
                        lift_fn(src, "applyStyleTo"),
                        lift_fn(src, "styleOwnFields"),
                        lift_fn(src, "restampStyle")])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text("var DEFS={};function styleDef(id){return DEFS[id];}\n"
                     "function out(v){console.log(JSON.stringify(v));}\n"
                     + lifted + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_two_lists_agree():
    out = assets.deck_js()
    look = out.split("  var STYLE_LOOK=[")[1].split("];")[0]
    for k in ("'u'", "'strike'", "'paft'", "'ind'", "'op'", "'shadow'"):
        assert k in look                       # Apply style copies it...
    more = out.split("  var STYLE_MORE=[")[1].split("];")[0]
    for k in ("'u'", "'strike'", "'paft'", "'ind'", "'op'", "'shadow'"):
        assert k in more                       # ...and a style holds it


def test_a_style_saved_from_a_shadowed_caption_gives_new_ones_the_shadow():
    got = _run("""
      var cap={k:'text',size:2,shadow:'soft',u:1,op:0.8,paft:0.6};
      DEFS.caption=styleFromBox(cap);DEFS.caption.size=2;
      var fresh={k:'text',text:'Figure 2'};
      applyStyleTo(fresh,'caption');
      out(fresh);""")
    assert got["shadow"] == "soft" and got["u"] == 1
    assert got["op"] == 0.8 and got["paft"] == 0.6


def test_a_style_without_them_takes_them_off_as_bold_is():
    got = _run("""
      DEFS.body={size:2};
      var box={k:'text',shadow:'hard',strike:1,b:1};
      applyStyleTo(box,'body');
      out(box);""")
    assert "shadow" not in got and "strike" not in got and "b" not in got


def test_a_box_s_own_shadow_survives_its_style_being_restamped():
    """What a box says for itself over its style is kept through a theme
    or a paste (STYLE_BAKED); the new fields are among them."""
    got = _run("""
      DEFS.body={size:2};
      var box={k:'text',text:'Words'};
      applyStyleTo(box,'body');box.style='body';
      box.shadow='lift';box.u=1;                 // given by hand
      var own=styleOwnFields(box);
      restampStyle(box,own);
      out(box);""")
    assert got["shadow"] == "lift" and got["u"] == 1


def test_a_shadow_s_own_numbers_are_held_by_value():
    """A shadow can be an object. A style made from a box, and
    the boxes the style is applied to, each hold their own copy -- moving
    one box's shadow must not move another's or the style's."""
    got = _run("""
      var box={k:'text',shadow:{ang:30,d:4,b:2,a:0.5}};
      DEFS.cap=styleFromBox(box);DEFS.cap.size=2;
      var f1={k:'text'},f2={k:'text'};
      applyStyleTo(f1,'cap');applyStyleTo(f2,'cap');
      f1.shadow.d=9;box.shadow.b=7;
      out({f2:f2.shadow.d,style:DEFS.cap.shadow.d,styleB:DEFS.cap.shadow.b});""")
    assert got == {"f2": 4, "style": 4, "styleB": 2}


def test_an_equal_shadow_is_no_change_from_the_parent_style():
    """Update style from box compares by value: an equal object is not a
    difference."""
    got = _run("""
      DEFS.h1={size:6,shadow:{ang:30,d:4,b:2,a:0.5}};
      var box={k:'text',size:6,shadow:{ang:30,d:4,b:2,a:0.5}};
      var same=variantDeltaFrom(box,'h1',null);
      box.shadow={ang:30,d:5,b:2,a:0.5};
      var other=variantDeltaFrom(box,'h1',null);
      other.shadow.d=99;
      out({same:'shadow' in same,other:other.shadow,box:box.shadow.d});""")
    assert got["same"] is False
    assert got["other"]["d"] == 99 and got["box"] == 5
