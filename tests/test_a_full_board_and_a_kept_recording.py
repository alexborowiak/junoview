"""A zoom on a very full page jumps rather than glides, and a narration not
kept yet counts as something to lose."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets


def _run(js: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("JavaScript engine unavailable")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(js, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def _glide(cost: int) -> list[float]:
    """The zooms drawn on the way from 1 to 2, a redraw taking `cost` ms."""
    return _run("\n".join([
        "var clock=0,seen=[],mode='edit',deckEl={hidden:false},deckZoom=1,",
        "  zoomFrame=0,zoomGoal=0,zoomCX=0,zoomCY=0,zoomCost=0,q=[];",
        "globalThis.performance={now:function(){return clock;}};",
        "function requestAnimationFrame(f){q.push(f);return q.length;}",
        "function zoomPin(){}",
        "function zoomAt(z){deckZoom=z;seen.push(z);clock+=" + str(cost)
        + ";}",
        lift_fn(assets.deck_js(), "zoomGlide"),
        "zoomGlide(2,0,0);while(q.length) q.shift()();",
        "console.log(JSON.stringify(seen));"]))


def test_a_slow_page_goes_straight_to_the_zoom_asked_for():
    quick, slow = _glide(5), _glide(400)
    assert quick[-1] == slow[-1] == 2
    assert len(quick) > 5
    assert len(slow) == 2


def test_a_recording_not_kept_yet_is_something_to_lose():
    src = assets.deck_js()
    out = _run("\n".join([
        "var narrRec=null,narrOne=null,narrAsked=null,out=[];",
        lift_fn(src, "narrHolding"),
        "out.push(narrHolding());",
        "narrRec={};out.push(narrHolding());narrRec=null;",
        "narrOne={};out.push(narrHolding());narrOne=null;",
        "narrAsked={};out.push(narrHolding());",
        "console.log(JSON.stringify(out));"]))
    assert out == [False, True, True, True]
    assert "if(!unsavedWhere()&&!narrHolding()) return;" in src
