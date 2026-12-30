"""What a page counts from the rest of its file is part of the key of every
picture kept of it: a citation's number, a figure's, what a reference or a
named value reads, a list of sources, a slide number box.

A thumbnail, a page of the scrolling column and a logbook section's layout
are each kept until something they were drawn from changes. These run the
functions that say what that is; the pictures themselves are looked at in
the browser twin of this file.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets
from junoview.notebook.deck_schema import DECK_KEYS

#: The numbering, simplified: citations in the order they are cited,
#: pictures in the order they stand, a label's number from a table.
PRELUDE = r"""
var deckGen=1,labels={'fig:x':3,'eq:1':7},
  pres={name:'d',slides:[]},counted=0;
function citeOrder(){counted++;var m={},n=0;
  pres.slides.forEach(function(s){(JSON.stringify(s).match(/\[@(\w+)\]/g)||[])
    .forEach(function(t){var k=t.slice(2,-1);if(!m[k]) m[k]=++n;});});return m;}
function citeSubst(t,m){return t.replace(/\[@(\w+)\]/g,function(_,k){
    return '['+m[k]+']';}).replace(/\\cite\w*\{(\w+)\}/g,function(_,k){
    return '('+m[k]+')';});}
function figNumbersOf(p,mint){if(mint) throw new Error('a count is a reading');
  var m={},n=0;p.slides.forEach(function(s){(s.annots||[]).forEach(function(a){
    if(a.k==='image') m[a.cap]={n:++n};});});return m;}
function figSubst(t,a,m){
  t=t.replace(/\{\{(\w+)\}\}/g,function(_,n){return 'value of '+n;});
  return t.replace(/\{fig:(\w+)\}/g,function(_,i){return m[i]?m[i].n:'?';});}
function refSubst(t){return t.replace(/\\(\w+)\{([^}]*)\}/g,function(_,c,n){
  return c+' '+labels[n];});}
function refIsEq(a){return !!a.maths;}
function refEqNo(a){return a.lbl?'('+labels[a.lbl]+')':'';}
function refEqNos(){return null;}
function bibBoxText(){return Object.keys(citeOrder()).join();}
function slideNo(i){return i+1;}
function slideCount(){return pres.slides.length;}
function slide(){return {annots:[].slice.call(arguments).map(function(t){
  return typeof t==='string'?{k:'text',text:t}:t;})};}
function nums(i){numsFresh();var s=pres.slides[i];
  return slideNums(s,JSON.stringify(s));}
"""
NUMS_VARS = ("NUM_TOK", "NUM_ANY", "numsMemo", "REF_CMDS", "REF_LBL", "REF_RE")
NUMS = ("numsFresh", "numsNow", "numsIn", "slideNums", "slideNumsOf",
        "refIsPage")


def _run(script, fns, variables=(), prelude=""):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    src = assets.deck_js()
    body = "\n".join([prelude] + [lift_var(src, v) for v in variables]
                     + [lift_fn(src, f) for f in fns] + [script])
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_slide_says_again_what_it_counts_from_the_others():
    got = _run(r"""
      var r={},pic={k:'image',cap:'fA'};
      pres.slides=[slide('Plain words, $x$ and a % sign'),
        slide('Said [@b]'),slide({k:'image',cap:'fB'},
          {k:'text',capOf:'fB',text:'Figure {fig}. A ship'}),
        slide('As in {fig:fB}, \\ref{fig:x} and {{N}}'),
        slide({k:'text',maths:1,lbl:'eq:1',text:'x=1'}),
        slide({k:'text',bib:1,text:''}),
        slide({k:'text',role:'num',text:'{n} of {N}'}),
        slide('A table \\frac{a}{b}')];
      function all(){return pres.slides.map(function(_,i){return nums(i);});}
      function moved(fn){var a=all();fn();var b=all();
        return a.map(function(x,i){return x===b[i]?'':i;}).join('');}
      var was=all();
      r.none=[was[0]===was[7]?'':was[7],was[0]];
      r.says=was.slice(1,5);
      /* a source cited on the first slide renumbers the slide that cites
         another and the list of sources */
      r.cited=moved(function(){pres.slides[0].annots.push({k:'text',text:'[@a]'});});
      /* a picture put on it: the caption further on, and what refers to it */
      r.pictured=moved(function(){pres.slides[0].annots.push(pic);});
      r.labelled=moved(function(){labels['fig:x']=4;});
      r.equation=moved(function(){labels['eq:1']=8;});
      /* a slide more, and the box that counts them */
      r.added=(function(){var a=all();pres.slides.push(slide('One more'));
        var b=all();return a.map(function(x,i){return x===b[i]?'':i;}).join('');})();
      /* counted once for a pass over the slides */
      numsFresh();counted=0;
      pres.slides.forEach(function(s){s.annots.forEach(function(a){a.bib=0;});
        slideNums(s,JSON.stringify(s));});
      r.counted=counted;
      console.log(JSON.stringify(r));
    """, NUMS, NUMS_VARS, PRELUDE)
    assert got["none"] == ["[]", ""]
    # (a caption's own number comes after its words, with its picture's)
    assert [json.loads(s) for s in got["says"]] == [
        ["[1]"], ["{fig}", 1, 1], ["1", "ref 3", "value of N"], ["(7)"]]
    assert got["cited"] == "015"
    assert got["pictured"] == "23"
    assert got["labelled"] == "3"
    assert got["equation"] == "4"
    assert got["added"] == "6"
    assert got["counted"] == 1


def test_page_numbers_wait_for_the_layout():
    """a section's layout is kept under what its words read, and a page
    number is only known once it is laid out"""
    got = _run(r"""
      var t='<p>See \\pageref{fig:x}, \\ref{fig:x}, \\label{eq:1}</p>';
      console.log(JSON.stringify([numsIn(t),numsIn(t,true)]));
    """, NUMS, NUMS_VARS, PRELUDE)
    assert got == [["pageref 3", "ref 3", "ref 7"], ["ref 3", "ref 7"]]


#: What a page is not drawn from, whatever kind of file it is in.
NOT_DRAWN = {"slides", "notes", "pad", "emb", "media", "animRule"}
#: What the scrolling column leaves out besides: a logbook's words are their
#: section's, and the rest is on the page being edited alone or on none.
NOT_IN_THE_COLUMN = NOT_DRAWN | {"flow", "flows", "guides", "scripts", "lecs",
                                 "kit"}


def test_every_setting_of_the_file_redraws_its_pages():
    """a setting the format gains is in the pages' key from the start: only
    what is named here as drawing nothing is left out"""
    got = _run("var KEYS=" + json.dumps(sorted(DECK_KEYS)) + r""";
      var pres={},r={strip:[],column:[]};
      KEYS.forEach(function(k){pres[k]={a:{b:1}};});
      var s0=presLook(),c0=presLook(SV_NOT);
      KEYS.forEach(function(k){
        pres[k]={a:{b:2}};
        if(presLook()===s0) r.strip.push(k);
        if(presLook(SV_NOT)===c0) r.column.push(k);
        pres[k]={a:{b:1}};
      });
      console.log(JSON.stringify(r));
    """, ("presLook",), ("LOOK_NOT", "SV_NOT"))
    assert set(got["strip"]) == NOT_DRAWN
    assert set(got["column"]) == NOT_IN_THE_COLUMN


def test_the_slide_is_where_the_rows_key_says_it_is():
    """a row whose slide's clicks alone changed is kept by reading the slide
    back out of the row's key, so its place in the key is one number"""
    got = _run(r"""
      var pres={name:'d',page:'16x9',slides:[]},miniHNow=40,mode='edit';
      function activeCut(){return '';}
      function filmRefGens(){return '';}
      function lbPageFollowsApp(){return true;}
      function appPaper(){return {page:'#fff'};}
      var s={annots:[{k:'text',text:'a'}]};
      console.log(filmRowKey(filmKeyBase('pic'),s,'','0,0,,')
        .split('\u0001')[FILM_AT]);
    """, ("presLook", "filmKeyBase", "filmThumbKey", "filmRowKey"),
        ("LOOK_NOT", "FILM_AT"))
    assert got == {"annots": [{"k": "text", "text": "a"}]}


def test_an_edit_brings_the_other_rows_along():
    """only when one of them reads something else now, and never while a
    show runs"""
    got = _run(r"""
      var S=[{n:1},{n:2},{n:3}],pres={slides:S},cur=0,mode='edit',
        deckEl={hidden:false},drawn=0,near=0,said={1:'a',2:'b',3:''},due=null;
      function clearTimeout(){due=null;}
      function setTimeout(f){due=f;return 1;}
      function numsFresh(){}
      function slideText(s){return String(s.n);}
      function slideNums(s){return said[s.n];}
      function renderFilm(){drawn++;filmNums=now();}
      function svActive(){return true;}
      function svNearSoon(){near++;}
      function svRailOn(){return false;}
      function now(){var m=new Map();S.forEach(function(s){
        if(said[s.n]) m.set(s,said[s.n]);});return m;}
      function edit(){numsFollowSoon();numsFollowSoon();due();}
      var r=[];
      edit();r.push([drawn,near]);              /* no strip drawn yet */
      filmNums=now();edit();r.push([drawn,near]);   /* nothing reads differently */
      said[1]='x';edit();r.push([drawn,near]);  /* the slide edited: its own row */
      said[2]='c';edit();r.push([drawn,near]);  /* another: the strip follows */
      edit();r.push([drawn,near]);              /* once */
      said[2]='d';mode='view';edit();r.push([drawn,near]);
      console.log(JSON.stringify(r));
    """, ("numsFollowSoon", "filmNumsOff"), ("filmNums",))
    assert got == [[0, 1], [0, 2], [0, 3], [1, 4], [1, 5], [1, 5]]


def test_a_logbooks_section_is_laid_out_again_when_it_should_be():
    """its typefaces, its word styles and what its words read are in the key
    of the layout kept for it, and its headings' numbers in its picture's"""
    got = _run(r"""
      var words={a:'<p>One [@k]</p>',b:'<p data-st="h1">Two</p><p>x</p>'},
        cite='1',paras={},notes={a:0,b:2},
        pres={slides:[{annots:[]},{annots:[]}],lbhn:0},lbCache={},LB_STYLE=[];
      function lbRunOf(k){return {at:k==='a'?0:1,n:1};}
      function lbFlowOf(k){return {html:words[k]};}
      function lbSpCols(){return 1;}
      function lbLiveKey(){return 'a';}
      function lbKey(s){return pres.slides.indexOf(s)?'b':'a';}
      function lbLnOn(){return null;}
      function strHashLb(t){return t.length;}
      function numsIn(t){return t.indexOf('[@')>=0?['['+cite+']']:[];}
      function lbFnOffset(k){return notes[k];}
      function lbEnNumbers(){return {};}
      function lbEnIdsOf(){return [];}
      function refIndex(){return {open:{paras:paras}};}
      var r={};
      function same(key,fn,f){
        var x=(f||lbSigOf)(key);fn();return (f||lbSigOf)(key)===x;}
      r.font=same('b',function(){pres.lbfont={t:'mono'};});
      r.style=same('b',function(){pres.tstyles={h1:{size:9}};});
      r.cited=same('a',function(){cite='2';});
      r.elsewhere=same('b',function(){cite='3';});
      function pic(k){return lbPicSig(k);}
      r.live=pic(0);
      paras={'b|0':{sn:'2'},'a|0':{sn:'1'}};
      r.unnumbered=same(1,function(){paras['b|0']={sn:'3'};},pic);
      pres.lbhn=1;
      r.numbered=same(1,function(){paras['b|0']={sn:'4'};},pic);
      r.others=same(1,function(){paras['a|0']={sn:'9'};},pic);
      words.b+='<sup data-fn="n"></sup>';
      r.notes=same(1,function(){notes.b=3;},pic);
      console.log(JSON.stringify(r));
    """, ("lbSigOf", "lbPicSig", "lbNums"))
    assert got == {"font": False, "style": False, "cited": False,
                   "elsewhere": True, "live": "L", "unnumbered": True,
                   "numbered": False, "others": True, "notes": False}

