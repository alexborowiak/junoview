"""The parts of the deck editor that have steps, run in Node with no page:
what a chart's say (47c) and an equation's or a shape's (47f), how one drawing
becomes another (47d, 47g), the steps that code writes (47e, 47i) and the ways
there are to pick from (47j to 47l), with their sliders (48k)."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets

JS = assets.deck_js()
PARTS = "".join(assets.load(f"js/deck/{p}.js") for p in (
    "47-charts", "47b-chart-types", "47c-chart-steps", "47d-chart-morph",
    "47e-chart-code", "47f-item-steps", "47g-item-morph", "47i-item-code",
    "47j-ways", "47k-ways-chart", "47l-ways-item", "48e-motion-path",
    "48g-code-motion", "48k-knobs"))
# what the parts are given by the rest of the editor, for a deck with no
# theme of its own
HEAD = """var window=globalThis,printAll=0,mode='edit',AN_NS='x';
var pres={slides:[]},cur=0,stage=null,revealCount=0;
function deep(x){return JSON.parse(JSON.stringify(x));}
function tokOwn(){return '';}
function tokVal(v){return v;}
function tokens(){return {c:{}};}
/* a slide on which each thing's own clicks begin at `base` */
function flipPlan(s){return {base:s.base,turns:(s.annots||[]).map(
  function(a,i){return a&&a.states&&s.base&&s.base[i]!=null
    ?chsGroups(a).map(function(_,k){return s.base[i]+chsLead(a)+k;})
    :null;})};}
function stepBase(s,a){return s.base[s.annots.indexOf(a)];}
""" + lift_fn(JS, "animAfterSec") + lift_fn(JS, "animAfterSay") + "\n"
# what makes a thing a shape or an equation, the shapes there are and what
# they are called, the ribbon's own way with points, and LaTeX as words
REAL = assets.load("js/deck/13-shapes.js") + "".join(
    lift_fn(JS, f) for f in (
        "isShapeText", "isShp", "shpTakesWords", "shpWords", "shpBare",
        "shpNameOf", "swOf", "swMm", "swPt", "swShow", "ptToSw", "lineStyle",
        "texIsh", "texInline", "texEnd", "texFrom", "texFind", "isMaths",
        "eqWrap", "eqUnwrap", "pagePt", "sizePt", "ptSize", "sizeMin",
        "sizeMax", "sizeClamp")) + ";" + "".join(
    lift_var(JS, v) + ";" for v in (
        "SHP_WORDKEYS", "SHAPE_LIST", "SHAPE_GLYPH", "SW_REF_H", "SW_DEFAULT",
        "PT_MM", "TEX_CHAR", "TEX_SUP", "TEX_SUB")) + JS[
    JS.index("  function texGroup(src){"):
    JS.index("  /* Which dollars are maths.")] + """
function lineIcon(id){return id==='ic-bulb'?['bulb','Bulb']:null;}
function fpOf(a){return a.fill&&a.fp||null;}
function defaultLine(){return '#ff6b57';}
function pageOf(){return {mm:[338.67,190.5]};}
"""

QUARTERS = ["Q1", "Q2", "Q3", "Q4"]


def chart(**k):
    """a bar chart of two series over the quarters"""
    return {"k": "chart", "oid": "o1", "ct": "bar", "cats": QUARTERS,
            "series": [{"name": "North", "ys": [12, 18, 25, 21]},
                       {"name": "South", "ys": [9, 14, 11, 16]}],
            "title": "Sales", **k}


def node(code):
    """run it on its own, as (what it printed, its errors)"""
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(code, encoding="utf-8")
        return subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                              encoding="utf-8", env=env, timeout=60)


def run(code):
    """run it with the chart parts; the last line it logged, read as JSON"""
    r = node(HEAD + PARTS + REAL + code)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def say(expr, pre="", **names):
    """an expression's value, with `names` to use in it"""
    given = "".join(f"var {k}={json.dumps(v)};" for k, v in names.items())
    return run(f"{pre}{given}console.log(JSON.stringify({expr}));")


def code_out(lang, src, a, pre=""):
    """what the runner would hand back for the code of `a`'s steps: whether
    it ran, and the output with an error's words. The JavaScript runs in
    Node and the Python in this one."""
    prog = say("chcProgram(lang,src,chcKind(a).give(a),chcKind(a))", pre,
               lang=lang, src=src, a=a)
    if lang == "javascript":
        r = node(prog)
        return r.returncode == 0, r.stdout + r.stderr
    buf, ok = io.StringIO(), True
    with contextlib.redirect_stdout(buf):
        try:
            exec(compile(prog, "<code box>", "exec"), {})
        except Exception as e:  # noqa: BLE001
            print(f"{type(e).__name__}: {e}")
            ok = False
    return ok, buf.getvalue()


def code_take(lang, src, a, pre=""):
    """the object, once its code has run; or the words of what went wrong"""
    ok, out = code_out(lang, src, a, pre)
    return say("""(function(){
      var got=cdmSaid(out,CHC_MARK,999);
      if(!ok) return {bad:got.said};
      try{chcPut(a,chcRead(got.ans,a,chcKind(a).give(a)));}
      catch(e){return {bad:e.message};}
      return {a:a,all:chsAll(a),clicks:chsGroups(a),said:got.said};
    })()""", pre, ok=ok, out=out, a=a)


def same(a, b, at=""):
    """the same but for the last digits of a number"""
    if isinstance(a, dict):
        assert a.keys() == b.keys(), at
        for k in a:
            same(a[k], b[k], f"{at}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), at
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            same(x, y, f"{at}[{i}]")
    elif isinstance(a, (int, float)):
        assert a == pytest.approx(b, abs=1e-6), at
    else:
        assert a == b, at
