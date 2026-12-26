"""The chart parts of the deck editor, run in Node with no page: what a
chart's steps say (47c), how one drawing becomes another (47d) and the steps
that code writes (47e)."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

JS = assets.deck_js()
PARTS = "".join(assets.load(f"js/deck/{p}.js") for p in (
    "47-charts", "47b-chart-types", "47c-chart-steps", "47d-chart-morph",
    "47e-chart-code", "48e-motion-path", "48g-code-motion"))
# what the parts are given by the rest of the editor, for a deck with no
# theme of its own
HEAD = """var window=globalThis,printAll=0,mode='edit',AN_NS='x';
var pres={slides:[]},cur=0,stage=null,revealCount=0;
function deep(x){return JSON.parse(JSON.stringify(x));}
function tokOwn(){return '';}
function tokVal(v){return v;}
function tokens(){return {c:{}};}
function flipPlan(s){return {base:s.base};}
function stepBase(s,a){return s.base[s.annots.indexOf(a)];}
""" + lift_fn(JS, "animAfterSec") + lift_fn(JS, "animAfterSay") + "\n"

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
    r = node(HEAD + PARTS + code)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def say(expr, **names):
    """an expression's value, with `names` to use in it"""
    given = "".join(f"var {k}={json.dumps(v)};" for k, v in names.items())
    return run(f"{given}console.log(JSON.stringify({expr}));")
