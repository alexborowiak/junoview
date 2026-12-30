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

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets
from versions_store_js import run as run_store

NAMES = ("deep", "mgHas", "mgReach", "mgBaseId", "mgBranches", "mgSame",
         "mgObjSame", "mgLike", "mgPairTwo", "mgPairs", "mgKey", "mgLcs",
         "mgDiff3", "histKeepers", "histEvict", "cmpFineGroupOf", "mgGroupOf",
         "mgUnitSay", "mgReplies", "mgCmts", "mgCmtRow", "mgTied",
         "mgAlike", "mgUnits", "mgBare", "mgKeysSame", "histBare", "mkDef",
         "mkOf", "mkBare", "focusBare")
TABLES = ("CMP_FINE_FIELDS", "MG_PLACE", "MG_ANIM", "MG_LINK", "MG_SET",
          "MG_WORDS", "MG_LOOKS", "MG_OWN", "MG_UNIT_SAY", "MARKS")


def run(body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text("var HIST_KEEP=20;\n" + "\n".join(
            [lift_var(src, n) for n in TABLES]
            + [lift_fn(src, n) for n in NAMES])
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


def test_changes_side_by_side_are_no_conflict():
    """one branch changed a paragraph and the other the next one: each is
    that branch's. A line put in or taken out moves the rest, so there the
    whole stretch is one passage, as it is where both changed one line"""
    got = run(r"""
      function say(o,a,b){return mgDiff3(o,a,b).map(function(c){
        return c.st+' '+a.slice(c.a[0],c.a[1]).join('|')+' / '
          +b.slice(c.b[0],c.b[1]).join('|');});}
      var o=['one','two','three','four'];
      return [
        say(o,['ONE','two','three','four'],['one','TWO','three','four']),
        say(o,['ONE','TWO','three','four'],['one','two','THREE','FOUR']),
        say(o,['ONE','2','three','four'],['one','2','THREE','four']),
        say(o,['ONE','TWO','three','four'],['one','2','three','four']),
        say(o,['ONE','two','three','four'],['two','three','four','five']),
        say(o,['ONE','two','three','four'],['one','new','TWO','three','four']),
        say(['one','two'],['one','TWO'],['two','new']),
        say(null,['ONE','two'],['one','TWO'])];
    """)
    assert got[0] == ["mine ONE / one", "theirs two / TWO",
                      "same three|four / three|four"]
    assert got[1] == ["mine ONE|TWO / one|two",
                      "theirs three|four / THREE|FOUR"]
    assert got[2] == ["mine ONE / one", "same 2 / 2",
                      "theirs three / THREE", "same four / four"]
    assert got[3] == ["both ONE|TWO / one|2", "same three|four / three|four"]
    # taken out there, changed here
    assert got[4][0] == "both ONE / "
    assert got[5][0] == "both ONE|two / one|new|TWO"
    assert got[6] == ["both one|TWO / two|new"]
    assert got[7] == ["diff ONE|two / one|TWO"]


def test_what_a_code_box_printed_goes_with_its_code():
    """and is no conflict: run again on both sides, the result here stays"""
    got = run(r"""
      globalThis.stepOrders=function(){return [];};
      var none={rank:{},pair:{}},names={b:none,m:none,t:none};
      function box(text,out,more){
        return Object.assign({k:'code',text:text,run:1,out:{t:out}},more||{});}
      function by(b,m,t){
        var r={b:b,m:m,t:t,bi:0,mi:0,ti:0},U=mgUnits(r,names),o={};
        Object.keys(U).forEach(function(id){
          if(U[id].st!=='same') o[id]=[U[id].st].concat(U[id].keys);});
        return [o,mgAlike(r,'b','t',names)];
      }
      var was=box('1','one');
      return [by(was,was,box('2','two')),by(was,was,box('1','again')),
        by(was,box('1','mine'),box('1','theirs')),
        by(was,box('3','three'),box('1','again')),
        by(was,box('3','three'),box('2','two')),
        /* made to run there: more than a result */
        by({k:'code',text:'1'},{k:'code',text:'1'},was),
        /* another object's exit is its animation as before */
        by({k:'text',out:1},{k:'text',out:1},{k:'text'}),
        say2('out','code'),say2('out','text')];
      function say2(p,k){return mgUnitSay({u:mgGroupOf(p,k)[1]});}""")
    keys = ["text", "run", "out"]
    assert got[0] == [{"words.words": ["theirs", *keys]}, False]
    # code only run again is the same code
    assert got[1] == [{"words.result": ["theirs", "out"]}, True]
    assert got[2] == [{"words.result": ["mine", "out"]}, True]
    assert got[3] == [{"words.words": ["mine", *keys]}, True]
    assert got[4] == [{"words.words": ["both", *keys]}, False]
    assert got[5] == [{"words.words": ["theirs", *keys]}, False]
    assert got[6] == [{"anim.out": ["theirs", "out"]}, False]
    assert got[7:] == ["what the code printed", "how the object leaves"]


def test_one_key_that_is_two_things_is_told_by_its_object():
    """a chart's type has the name of what a collection gave other objects,
    and a clone's number the name of the item of a collection"""
    got = run(r"""
      globalThis.stepOrders=function(){return [];};
      var none={rank:{},pair:{}},names={b:none,m:none,t:none};
      function by(b,m,t){
        var U=mgUnits({b:b,m:m,t:t,bi:0,mi:0,ti:0},names),o={};
        Object.keys(U).forEach(function(id){
          if(U[id].st!=='same') o[id]=[U[id].st].concat(U[id].keys);});
        return o;
      }
      function chart(ct,n,more){
        return Object.assign({k:'chart',ct:ct,cats:[n]},more||{});}
      var box={k:'text',text:'t'},tied={k:'text',text:'t',ci:'n1',cr:'text',
        cs:'h',ct:'h',cg:'1'},clone={k:'text',text:'t',cmp:'c1',ci:0,
        cinst:'i1'};
      return [by(chart('bar',1),chart('bar',2),chart('area',1,{stack:1})),
        mgUnitSay({u:mgGroupOf('ct','chart')[1]}),
        by(box,box,tied),by(box,box,clone)];""")
    # numbers changed here and the type there are no conflict
    assert got[0] == {"words.words": ["mine", "cats"],
                      "look.type": ["theirs", "ct", "stack"]}
    assert got[1] == "chart type"
    assert got[2] == {"set.made": ["theirs", "ci", "cr", "cs", "ct", "cg"]}
    assert got[3] == {"links.clone": ["theirs", "cmp", "ci", "cinst"]}


def test_a_marks_worked_out_place_is_no_difference():
    """where a mark is follows from what it is on: it is changed when it is
    put on something else, or moved, or made to look different, by hand"""
    got = run(r"""
      globalThis.stepOrders=function(){return [];};
      var none={rank:{},pair:{}},names={b:none,m:none,t:none};
      function mark(mk,more){
        return Object.assign({k:'draw',x:10,y:20,w:8,h:3,pts:[[0,0],[1,1]],
          stroke:'#c00',mk:Object.assign({f:'circle',on:['o1'],t:[4,9],
            w:'every',b:[10,20,8,3]},mk||{})},more||{});}
      var there={x:11,y:20.3,w:8.1,h:3.2,pts:[[0,0],[2,1]]};
      var redrawn=mark({t:[9,14],b:[11,20.3,8.1,3.2]},there);
      function units(t){
        var U=mgUnits({b:mark(),m:mark(),t:t,bi:0,mi:0,ti:0},names);
        return Object.keys(U).filter(function(id){return U[id].st!=='same';})
          .map(function(id){return U[id].st+' '+U[id].keys.join(' ');});}
      return [mgObjSame(mark(),redrawn),units(redrawn),
        [mark({f:'under'}),mark({on:['o2']}),mark({w:'other'}),mark({p:1}),
         mark({},{stroke:'#0c0'})].map(function(t){
           return [mgObjSame(mark(),t),units(t).length];}),
        /* a drawing that is no mark is where it was put */
        mgObjSame({k:'draw',x:1,pts:[[0,0]]},{k:'draw',x:2,pts:[[0,0]]})];
      """)
    assert got[0] is True and got[1] == []
    assert got[2] == [[False, 1]] * 5
    assert got[3] is False


def test_a_property_is_named_and_never_shown_by_its_key():
    got = run(r"""
      function say(p,k){return mgUnitSay({u:mgGroupOf(p,k)[1]});}
      return [say('ncol','text'),say('cgap','text'),say('ins','text'),
        say('eqn','text'),say('lsz','text'),say('rings','rect'),
        say('role','text'),say('cs','text'),say('lkLock','image'),
        mgGroupOf('hoh','image'),say('hoh','image'),
        say('somethingNew','text'),say('somethingNew','arrow')];""")
    assert got == [
        "columns", "columns", "space round the words", "equation number",
        "spacing and lists", "shape", "place in the layout",
        "what it was made from", "lock", ["set", "hoh"],
        "what handouts show", "other settings", "other settings"]


def test_what_became_of_a_comment_there():
    """a comment made, answered, marked done, reworded or deleted on the
    other branch is something to take, and what was done here stays"""
    got = run(r"""
      function C(l){return {comments:l};}
      var B=C([{id:'a',t:1,text:'One'},{id:'b',t:2,text:'Two'},
        {id:'c',t:3,text:'Three',done:1},{id:'d',t:4,text:'Four'},
        {id:'e',t:5,text:'Five'},{id:'f',t:6,text:'Six',
          re:[{t:60,text:'Yes'},{t:60,text:'No'}]}]);
      var T=C([{id:'a',t:1,text:'One',done:1},
        {id:'b',t:2,text:'Two, better',ed:9},{id:'c',t:3,text:'Three'},
        {id:'f',t:6,text:'Six',re:[{t:60,text:'Yes'},{t:60,text:'Never',ed:8},
          {t:70,text:'Why?'}]},{id:'n',t:7,text:'New'}]);
      function rows(l){return l.map(function(w){
        return (w.x||w.m).id+' '+w.how.join('+');});}
      var all=mgCmts(B,T,B);
      /* here since: b reworded later, d answered, the new one's name kept */
      var M=deep(B);
      M.comments[1].text='Two, here';M.comments[1].ed=20;
      M.comments[3].re=[{t:41,text:'Mine'}];
      return [rows(all),mgCmtRow(all,B),rows(mgCmts(M,T,B)),
        mgReplies(B.comments[5],T.comments[3]),
        /* one deleted here since is not brought back */
        rows(mgCmts(C([]),T,B)),
        /* with no version in common: what is there and not here, a comment
           done there, and never one opened again or deleted */
        rows(mgCmts(B,T,null))];""")
    assert got[0] == ["a done", "b ed", "c done", "f re", "n new", "d del",
                      "e del"]
    row = got[1]
    assert row["say"] == ("1 comment, 1 answered, 1 marked done, "
                          "1 opened again, 1 reworded, 2 deleted")
    assert row["a"].split("\n") == ["One", "Two", "Three", "No", "Four",
                                    "Five"]
    assert row["t"].split("\n") == ["One", "Two, better", "Three", "Never",
                                    "Why?", "New"]
    assert got[2] == ["a done", "c done", "f re", "n new", "e del"]
    assert [[r["q"]["text"], (r["old"] or {}).get("text")]
            for r in got[3]] == [["Never", "No"], ["Why?", None]]
    assert got[4] == ["n new"]
    assert got[5] == ["a done", "b ed", "f re", "n new"]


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
