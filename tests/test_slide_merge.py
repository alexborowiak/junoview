"""Merging one slide between branches: the sums, with no browser.

Which version two branches come from, which object of one slide is which of
another's, how words two branches changed go together, and which versions a
history keeps. The shipped functions, run; the slides made and the sheet are
driven in ``test_slide_merge_in_a_browser.py``.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from versions_store_js import run as run_store

NAMES = ("deep", "mgHas", "mgReach", "mgBaseId", "mgBranches", "mgSame",
         "mgObjSame", "mgLike", "mgPairTwo", "mgPairs", "mgKey", "mgLcs",
         "mgDiff3", "histKeepers", "histEvict")


def run(body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text("var HIST_KEEP=20;\n" + "\n".join(
            lift_fn(src, n) for n in NAMES)
            + "\nconsole.log(JSON.stringify((function(){" + body + "})()));\n",
            encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln[:1] in "[{\""][-1])


def test_the_version_two_branches_come_from():
    got = run(r"""
      var ix=[{id:'a',at:1},{id:'b',at:2,p:'a'},{id:'c',at:3,p:'b'},
        {id:'x',at:4,p:'b',br:'X'},{id:'y',at:5,p:'x',br:'X'},
        {id:'z',at:9}];
      var merged=ix.concat([
        {id:'m',at:6,p:'c',mg:[{v:'x',s:'s1'}]},{id:'n',at:7,p:'m'}]);
      return [mgBaseId(ix,'c','y','s1'),mgBaseId(ix,'c','z','s1'),
        mgBaseId(ix,'c','b','s1'),
        mgBaseId(merged,'n','y','s1'),mgBaseId(merged,'n','y','s2'),
        /* and read from the other branch */
        mgBaseId(merged,'y','n','s1'),
        mgBranches(ix,'').map(function(b){return [b.br,b.tip.id];}),
        /* a history whose parents go round in a ring still answers */
        mgBaseId([{id:'p',at:1,p:'q'},{id:'q',at:2,p:'p'}],'p','q','s')];
    """)
    assert got[0] == "b"                # where they parted
    assert got[1] == ""                 # nothing in common
    assert got[2] == "b"                # an older version of this branch
    # a slide merged once comes from the version it was taken from as well,
    # and only that slide
    assert got[3] == "x" and got[4] == "b" and got[5] == "x"
    assert got[6] == [["", "z"], ["X", "y"]]
    assert got[7] == "q"


def test_the_objects_of_three_slides_are_paired():
    got = run(r"""
      function o(oid,k,t,x){var a={k:k,text:t,x:x||0,y:0};
        if(oid) a.oid=oid;return a;}
      function say(B,M,T){return mgPairs(B,M,T).map(function(r){
        return [r.bi,r.mi,r.ti].join();});}
      var A=o('a','text','A'),B=o('b','text','B'),C=o('c','rect','');
      return [
        /* by name, whatever order they are in */
        say([A,B],[B,A],[A,B,C]),
        /* one deleted here, one there, one new in each */
        say([A,B],[B,o('m','text','M')],[A,o('t','text','T')]),
        /* no names in the version in common, other names in each */
        say([o('','text','One',10),o('','text','Two',40)],
          [o('p','text','Two',40),o('q','text','One',12)],
          [o('r','text','One',10),o('s','text','Two!',40)]),
        /* a new one put here by a merge is that one, not another */
        say([A],[A,o('n','text','N')],[A,o('n','text','N2')]),
        /* two new ones of a kind at one place in the list are two */
        say([A],[A,o('m','text','M')],[A,o('t','text','T')]),
        /* nothing in common: by name, and by likeness where one has none */
        say(null,[A,o('','text','B')],[o('b2','text','B'),A])];
    """)
    # (in this branch's order, the other's own after what it follows there)
    assert got[0] == ["1,0,1", "-1,-1,2", "0,1,0"]
    assert sorted(got[1]) == sorted(
        ["0,-1,0", "-1,-1,1", "1,0,-1", "-1,1,-1"])
    assert sorted(got[2]) == ["0,1,0", "1,0,1"]
    assert got[3] == ["0,0,0", "-1,1,1"]
    assert sorted(got[4]) == sorted(["0,0,0", "-1,-1,1", "-1,1,-1"])
    assert sorted(got[5]) == ["-1,0,1", "-1,1,0"]


def test_words_two_branches_changed_go_together_a_passage_at_a_time():
    got = run(r"""
      function say(o,a,b){return mgDiff3(o,a,b).map(function(c){
        return [c.st,a.slice(c.a[0],c.a[1]).join('|'),
          b.slice(c.b[0],c.b[1]).join('|')];});}
      var o=['one','two','three','four'];
      return [
        say(o,['ONE','two','three','four'],['one','two','three','FOUR']),
        say(o,['one','TWO','three','four'],['one','2','three','four']),
        say(o,['one','two','three','four','five'],
          ['one','two','three','four','cinq']),
        say(o,['one','three','four'],['one','two','three','4']),
        say(o,['a','two','three','four'],['a','two','three','four']),
        say(null,['one','two'],['one','deux']),
        say([],['x'],['y']),say([],[],[]),
        mgLcs(['a','b','c','d'],['x','b','d']),
        mgSame({a:1,b:[1,{c:null}]},{b:[1.01,{}],a:1.001}),
        mgSame({a:1},{a:'1'})];
    """)
    assert got[0] == [["mine", "ONE", "one"], ["same", "two|three", "two|three"],
                      ["theirs", "four", "FOUR"]]
    assert got[1] == [["same", "one", "one"], ["both", "TWO", "2"],
                      ["same", "three|four", "three|four"]]
    assert got[2][-1] == ["both", "five", "cinq"]
    assert got[3] == [["same", "one", "one"], ["mine", "", "two"],
                      ["same", "three", "three"], ["theirs", "four", "4"]]
    assert got[4][0] == ["same", "a|two|three|four", "a|two|three|four"]
    assert got[5] == [["same", "one", "one"], ["diff", "two", "deux"]]
    assert got[6] == [["both", "x", "y"]] and got[7] == []
    assert got[8] == [[1, 1], [3, 2]]
    assert got[9] is True and got[10] is False


def test_a_branch_is_never_dropped_whole():
    """Twenty saves on one branch dropped every version of another, and where
    the two parted."""
    got = run(r"""
      HIST_KEEP=4;
      var l=[{id:'a',at:1},{id:'b',at:2,p:'a'},{id:'x',at:3,p:'b',br:'X'},
        {id:'y',at:4,p:'x',br:'X'},{id:'z',at:5,p:'y',br:'X'}],i,p='b';
      for(i=0;i<8;i++){l.push({id:'m'+i,at:10+i,p:p});p='m'+i;}
      var drop=histEvict(l).map(function(e){return e.id;});
      /* a version a merge took from stays while the merge does */
      var k=[{id:'a',at:1},{id:'x',at:2,p:'a',br:'X'},
        {id:'y',at:3,p:'x',br:'X'},{id:'m',at:4,p:'a',mg:[{v:'x',s:'s1'}]},
        {id:'n',at:5,p:'m'},{id:'o',at:6,p:'n'}];
      var d2=histEvict(k).map(function(e){return e.id;});
      /* one branch: the oldest go, as they always did */
      var one=[];for(i=0;i<6;i++) one.push({id:'q'+i,at:i});
      return [l.map(function(e){return e.id+'<'+(e.p||'');}),drop,
        k.map(function(e){return e.id;}),d2,
        histEvict(one).map(function(e){return e.id;})];
    """)
    assert got[0] == ["b<", "z<b", "m6<b", "m7<m6"]
    assert set(got[1]) >= {"a", "x", "y", "m0"}
    assert "x" in got[2] and "y" in got[2] and "o" in got[2]
    assert got[4] == ["q0", "q1"]


def test_a_file_carries_what_a_merge_took_from():
    got = run_store(r"""
var e={id:'vm',at:3,n:1,p:'vb',mg:[{v:'vx',s:'s1'},{v:'../no',s:'s1'},
  {v:'vx',s:'<b>'},null]};
var pk={v:1,head:'vm',br:'',pool:[{slides:0},{sid:'s1'}],big:{},
  versions:[{e:e,d:0,s:[1]},{e:{id:'vn',at:4,mg:'no'},d:0,s:[1]}]};
var back=hfUnpack(pk);
done([back[0].e.mg,'mg' in back[1].e]);
""")
    assert got == [[{"v": "vx", "s": "s1"}], False]


def test_a_merge_is_written_down_and_drawn():
    js = assets.deck_js()
    assert "if(cap.mg) ent.mg=cap.mg;" in lift_fn(js, "snapWrite")
    # ...even where every choice was to keep what is here
    assert "if(cap.mg) return write();" in lift_fn(js, "snapTake")
    assert "stroke-dasharray=\"3 3\"" in lift_fn(js, "histGraphSvg")
    go, every = lift_fn(js, "mgGo"), lift_fn(js, "mgGoAll")
    done = lift_fn(js, "mgPutDone")
    # a version before, one step of undo, a version after that says where from
    assert go.index("snapTake('before merging '+no)") \
        < go.index("mgPutDone(from,step);") \
        < go.index("cap.mg=[{v:e.id,s:sid}];")
    assert every.index("snapTake('before merging every '+w)") \
        < every.index("mgPutDone(from,step);") \
        < every.index("cap.mg=done.map(")
    assert done.index("markDirty();") \
        < done.index("histMarkHead(from,{h:histHead,br:histBranch});")
    # not into what is read only
    assert "winRefuse()" in go and "partGuardMove(st.c.mi)" in go
    assert "winRefuse()" in every and "partEditable(" in every


def test_the_doors():
    js = assets.deck_js()
    # a slide's menu: among its versions
    menu = js.split("  function openFilmMenu(i,ev,run){")[1] \
        .split("\n  function ")[0]
    assert "sec('merge');mgMenuRow(row,i);" in menu
    assert "+' Merge '\n          +(isStarboard()?'the board':'slides')" \
        "+' from here';" in js
    assert "mb.innerHTML=bic('merge')+' Merge this '+mgWord();" in js
    for part in ("46c-slide-merge", "46c2-merge-rows", "46c3-merge-make",
                 "46d-merge-screen", "46d2-merge-list"):
        assert part in assets.DECK_PARTS
    # a slide is drawn in its file's page shape, or in one asked for
    assert "var wh=arguments[3]||[Math.round(540*pg.aw/pg.ah)||960,540];" in js
