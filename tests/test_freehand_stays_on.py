"""Freehand stays on until Esc, in the pen you chose.

These run the shipped penGet / penStroke under the suite's JS engine and
check the seams; the browser half (test_freehand_stays_on_in_a_browser)
draws with it.
"""

from __future__ import annotations

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets


def test_the_pen_is_read_safely_and_worn_by_each_stroke():
    if js_engine() is None:
        pytest.skip("no JS engine")
    from test_collections import _node
    src = assets.deck_js()
    got = _node("var PEN_KEY='jv-pen',PEN_SW=[3,6,10,18],LS={};"
                "function lsGet(k){return k in LS?LS[k]:null;}"
                "function lsSet(k,v){LS[k]=v;return true;}\n"
                + "\n".join(lift_fn(src, n) for n in
                            ("penGet", "penSet", "penStroke")) + """
var out=[];
out.push(penStroke({k:'draw'}));                       /* nothing chosen */
penSet({c:'#e5484d',sw:10});out.push(penStroke({k:'draw'}));
LS['jv-pen']='{"c":"red;}","sw":999}';out.push(penStroke({k:'draw'}));
LS['jv-pen']='not json';out.push(penStroke({k:'draw'}));
console.log(JSON.stringify(out));
""")
    assert got[0] == {"k": "draw", "sw": 6, "color": "@accent"}
    assert got[1] == {"k": "draw", "sw": 10, "color": "#e5484d"}
    assert got[2] == {"k": "draw", "sw": 6, "color": "@accent"}
    assert got[3] == {"k": "draw", "sw": 6, "color": "@accent"}


def test_freehand_is_not_put_away_after_a_stroke():
    js = assets.deck_js()
    assert "?penStroke({k:'draw',x:p0.x,y:p0.y,w:0,h:0,pts:[[0,0]]})" in js
    assert "var keep=(a.k==='draw');" in js
    assert "if(!keep) setTool('select');" in js
    assert "penSync();" in lift_fn(js, "setTool")
    assert "penBoot();" in assets.load("js/deck/99-boot.js")
    page = assets.load("html/deck.html")
    for door in ('id="pen-col"', 'id="pen-sw"', ">Colour</span>",
                 ">Marker</option>"):
        assert door in page
