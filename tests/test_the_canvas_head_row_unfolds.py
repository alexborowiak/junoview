"""The canvas head's tool row unfolds when there is room again.

On the canvas the row is a flex item of its head, as wide as its doors (it
goes under the name rather than fold), so a fit changes its size. The room
is the head's content box (ctRoom; in the feed it is the row's own width),
and the head is watched as well as the row, from the row's first fit (it is
built before it is in its head). Otherwise a window narrowed and widened
again leaves the doors folded into More.

Checked: 1366 -> 760 -> 1366 -> 1024 -> 1366 on the canvas, light and dark:
three doors in More at 760, none at 1366 or 1024 again, the doors measured
once. tests/test_collection_canvas_in_a_browser.py drives the same in
Chromium (opt-in).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets

PART = "js/deck/64b-collection-slides.js"
WORDS = ["Add a note", "Add a cell", "Update from notebooks", "Rename",
         "Make as presentation", "Open as slides"]


def _run(body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    js = assets.load(PART)
    src = "\n".join([
        "function getComputedStyle(e){return e._cs||{};}",
        lift_var(js, "CT_WORDS"), lift_fn(js, "ctRoom"),
        lift_fn(js, "ctDecide"), body])
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_folded_canvas_row_has_its_heads_room():
    out = _run(r"""
      var head={clientWidth:1366,_cs:{paddingLeft:'14px',paddingRight:'14px'}};
      // the canvas: the row as wide as its doors, folded at 760
      var canvas={clientWidth:400,parentElement:head};
      // the feed: the row its head's width (no padding on that side)
      var feed={clientWidth:1338,parentElement:{clientWidth:1352,
        _cs:{paddingLeft:'14px',paddingRight:'0px'}}};
      var loose={clientWidth:500,parentElement:null};
      var hidden={clientWidth:0,parentElement:{clientWidth:0,
        _cs:{paddingLeft:'14px',paddingRight:'14px'}}};
      // the six doors' widths as measured (long, short), and More
      var M={L:[96,92,170,80,170,128],S:[62,58,78,80,110,100],M:66,gap:4};
      var W=__WORDS__;
      var doors=W.map(function(w){return {tagName:'BUTTON',
        _ct:{rank:CT_WORDS[w][1]}};});
      function folds(x){var s=ctDecide(M,doors,x);
        return W.filter(function(w,i){return s.fold[i];});}
      console.log(JSON.stringify({canvas:ctRoom(canvas),feed:ctRoom(feed),
        loose:ctRoom(loose),hidden:ctRoom(hidden),
        old:folds(canvas.clientWidth),now:folds(ctRoom(canvas))}));
    """.replace("__WORDS__", json.dumps(WORDS)))
    assert out["canvas"] == 1338       # the head's content box
    assert out["feed"] == 1338         # its own width, as before
    assert out["loose"] == 500 and out["hidden"] == 0
    # from its own (folded) width the row stayed folded; from its head's
    # room it unfolds
    assert out["old"] and out["now"] == []


def test_the_head_is_watched_once_the_row_is_in_it():
    js = assets.load(PART)
    fit = lift_fn(js, "ctFit")
    assert "var W=ctRoom(row);" in fit
    assert ("if(ctRO&&p&&row._ctP!==p){row._ctP=p;p._ctRow=row;"
            "ctRO.observe(p);}") in fit
    watch = lift_fn(js, "ctWatch")
    # a head's change fits its row, once a batch
    assert "var r=e.target._ctRow||e.target;" in watch
    assert "if(r._ctP) ctRO.unobserve(r._ctP);" in watch
