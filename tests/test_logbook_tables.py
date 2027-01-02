"""A logbook's tables, the parts that need no browser: what a cell and a table
may say, the grid merged cells make, each edge of it, a number read out of a
cell, and the paragraph attributes everywhere they are read and written.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets

FNS = ("paraTs", "paraBd", "paraSh", "lbTblGrid", "lbTblSpanOf", "lbTblBd",
       "lbTblBdStr", "lbTblEdges", "lbTblNum", "tdBare")

# cells as lbTblGrid reads them: "gc.gr" spans, "x" covered
LIB = """
function cell(s){
  var a={};
  if(s==='x') a['data-cv']='1';
  else {var m=/^(\\d+)\\.(\\d+)$/.exec(s);if(m){a['data-gc']=m[1];a['data-gr']=m[2];}}
  return {hasAttribute:function(k){return k in a;},
    getAttribute:function(k){return k in a?a[k]:null;}};
}
function lbTblCells(p){return p.cells;}
function grid(rows){
  return lbTblGrid(rows.map(function(r){return {cells:r.map(cell)};}));
}
function at(rows){
  return grid(rows).at.map(function(r){return r.map(function(q){
    return q.r+','+q.c+(q.rs*q.cs>1?':'+q.rs+'x'+q.cs:'');});});
}
var L={t:[1],r:[2],b:[3],l:[4],h:[5],v:[6],u:[7]};
function edges(rows,r,c,heads,own){
  var G=grid(rows),q=G.at[r][c];
  var e=lbTblEdges(G,L,heads,q,function(x){return own[x.r+','+x.c]||{};});
  return [e.t,e.r,e.b,e.l].map(function(x){return x[0];});
}
"""


def _run(expr: str):
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    script = ("\n".join(lift_fn(src, f) for f in FNS) + LIB
              + "\nconsole.log('@'+JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def test_what_a_table_may_say():
    given = ["", "head", "band head", "head band once first", "rows rows plain",
             "nonsense band", "once", "<b>", None]
    assert _run("[" + ",".join(json.dumps(g) for g in given) + "].map(paraTs)") \
        == ["", "head", "head band", "head band first once", "rows", "band",
            "once", "", ""]
    given = ["t1.5 b1.5", "t0", "t1.5#FF0000 l0.5@accent", "t9", "q1", "t1 t2",
             "u0.75 h0#ff0000", "t1;b1", "t1.555", "t1#f00"]
    assert _run("[" + ",".join(json.dumps(g) for g in given) + "].map(paraBd)") \
        == ["t1.5 b1.5", "t0", "t1.5#ff0000 l0.5@accent", "", "", "t1",
            "u0.75 h0", "", "", ""]
    assert _run("['#FFF2CC','@accent','red','#fff','url(x)',''].map(paraSh)") \
        == ["#fff2cc", "@accent", "", "", "", ""]
    # said, and read back the same
    assert _run("lbTblBdStr(lbTblBd('r0.5 t1.5@warm u3'))") == "t1.5@warm r0.5 u3"


def test_the_grid_merged_cells_make():
    assert _run("at([['','',''],['','','']])") == [
        ["0,0", "0,1", "0,2"], ["1,0", "1,1", "1,2"]]
    assert _run("at([['2.1','x',''],['','','']])")[0] == [
        "0,0:1x2", "0,0:1x2", "0,2"]
    assert _run("at([['1.2','',''],['x','2.1','x']])") == [
        ["0,0:2x1", "0,1", "0,2"], ["0,0:2x1", "1,1:1x2", "1,1:1x2"]]
    # past the table, and over another: as far as there is room
    assert _run("at([['9.9','','']])")[0][0] == "0,0:1x3"
    assert _run("at([['','1.2',''],['2.1','x','']])") == [
        ["0,0", "0,1:2x1", "0,2"], ["1,0", "0,1:2x1", "1,2"]]
    # a row short of a cell is a row with a gap
    assert len(_run("at([['','',''],['','']])")[1]) == 3


def test_each_edge_is_what_meets_on_it():
    plain = "[['',''],['',''],['','']]"
    # the table's: round it, between rows and columns, under the header
    assert _run(f"edges({plain},0,0,1,{{}})") == [1, 6, 7, 4]
    assert _run(f"edges({plain},1,1,1,{{}})") == [7, 2, 5, 6]
    assert _run(f"edges({plain},2,0,1,{{}})") == [5, 6, 3, 4]
    assert _run(f"edges({plain},1,0,0,{{}})") == [5, 6, 5, 4]
    # a cell's own wins, whichever side of the edge says it; the heavier of
    # two
    own = "{'1,0':{r:[9],t:[0]},'0,0':{b:[8]}}"
    assert _run(f"edges({plain},1,0,1,{own})") == [8, 9, 5, 4]
    assert _run(f"edges({plain},1,1,1,{own})")[3] == 9
    assert _run(f"edges({plain},1,0,1,{{'1,0':{{t:[0]}}}})")[0] == 0
    # a merged cell's are the edges of all it lies over
    assert _run("edges([['2.2','x',''],['x','x',''],['','','']],0,0,0,{})") == [
        1, 6, 5, 4]


def test_a_number_out_of_a_cell():
    given = ["10", "1,000", "-3.5", "−3.5", "£4.50", "12%", "10 m", "1e3", ".5",
             "Station 10", "2024-03-01", "5 ± 2", "", "n/a", "A1", "+7", "1 000"]
    assert _run("[" + ",".join(json.dumps(g) for g in given) + "].map(lbTblNum)") \
        == [10, 1000, -3.5, -3.5, 4.5, 12, 10, 1000, 0.5, None, None, None, None,
            None, None, 7, 1000]


def test_what_is_drawn_on_a_cell_is_not_what_it_says():
    assert _run("tdBare('<span data-td=\"1\" data-gc=\"2\" style=\"--tdw: 1pt\">a"
                "<b style=\"color: red\">b</b></span>')") \
        == '<span data-td="1" data-gc="2">a<b style="color: red">b</b></span>'


def test_the_attributes_go_everywhere_the_table_does():
    src = assets.load("js/deck/20-notes-and-tables.js")
    for bit in ("put('data-ts',tb?paraTs(p.ts):'');",
                "put('data-tb',tb?paraBd(p.tb):'');",
                "s+=' data-ts=\"'+paraTs(p.ts)+'\"'",
                "p.ts||'',p.tb||'',p.ph||'',p.eqn?1:0,p.rh||'',p.rc||'',p.pf||'',",
                "if(paraTs(at.ts)) p.ts=paraTs(at.ts);"):
        assert bit in src, bit
    ann = assets.load("js/deck/15-annotations.js")
    assert "if(tdAt) for(k in tdAt) n.setAttribute(k,tdAt[k]);" in ann
    # a cell is one whatever is in it (a bold word made it two), and so is a
    # highlight
    assert ("if(cx.soft&&tg==='SPAN'&&(c.getAttribute('data-td')==='1'" in src)


def test_the_header_again_has_room_and_is_no_page_break():
    brk = assets.load("js/deck/57h2-logbook-breaks.js")
    assert "var hw=lbThWant(M,T,s,c.bh),H=hw?hw.h:0,hd=heads[p];" in brk
    assert "c.forced.push({p:p,th:heads[p].h,id:heads[p].id});" in brk
    lb = assets.load("js/deck/57h-logbook.js")
    assert "forced.forEach(function(fb){if(!fb.fn&&fb.th==null) lastBreak=fb;});" in lb
    assert "ex.push({t:f.p*c.pitch,b:f.p*c.pitch+f.th,s:'F'});" in lb
