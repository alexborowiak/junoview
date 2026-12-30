"""A slide put into a file goes under the heading of the slide it follows.

A heading is a run of slides, so a slide that kept its own heading in the
middle of another would take the slides after it out of that one. Pasted,
duplicated, added, put back from History or taken from another branch, the
slide is under the heading it lands under. In a linked presentation that is
edited from here, that heading is the presentation itself: what lost it
would be gone from that presentation the next time it is written.

Run here, lifted out of the deck as it ships. The browser twin does it by
hand.
"""

from __future__ import annotations

import pytest

from helpers_js import js_engine, lift_fn, run_json
from junoview import assets

pytestmark = pytest.mark.skipif(js_engine() is None, reason="needs Node")

#: Slides named by a letter, the heading each is under after a colon; a
#: heading `p` is a linked presentation, edited here while `edit` is set.
STUBS = """
function deep(o){return JSON.parse(JSON.stringify(o));}
var edit=0,pres;
function talk(t){pres={sections:{},slides:t.split(' ').map(function(x){
    var w=x.split(':'),s={sid:w[0],annots:[]};
    if(w[1]) s.sec=w[1]; return s;})};
  pres.slides.forEach(function(s){if(s.sec) pres.sections[s.sec]=
    s.sec==='p'?{link:{deck:'P'}}:{name:s.sec};
    if(s.sec==='p') s.lk='p';});}
function said(){return pres.slides.map(function(s){
  return s.sid+(s.sec?':'+s.sec:'');}).join(' ');}
function partLink(id){return (pres.sections[id]||{}).link||null;}
function partEditable(id){return !!edit&&!!partLink(id);}
function partOfSlide(s){return s&&s.lk&&s.sec===s.lk&&partLink(s.lk)?s.lk:'';}
"""


def _run(script: str, fns, more=""):
    src = assets.deck_js()
    return run_json("\n".join(
        [lift_fn(src, f) for f in fns]
        + [STUBS, more, "var r={};", script,
           "console.log(JSON.stringify(r));"]))


def test_under_the_heading_of_the_slide_it_follows():
    got = _run("""
      function put(t,at,s){talk(t);s=s||{sid:'N',sec:'old'};
        at=partSafeAt(at);slideUnder(s,at);pres.slides.splice(at,0,s);
        return said();}
      r.middle=put('a:one b:one c:two',1);
      r.last=put('a:one b:one c:two',3);
      r.first=put('a:one b:one',0);
      r.edge=put('a:one b:two',1);
      r.bare=put('a b:two',1);
      r.empty=(function(){pres={slides:[],sections:{}};var s={sid:'N',sec:'q'};
        slideUnder(s,0);return s.sec||'';})();
      /* a linked presentation takes in none, and one edited here does */
      r.locked=put('a p1:p p2:p c:two',2);
      edit=1;r.edited=put('a p1:p p2:p c:two',2);""",
               ("slideUnder", "partSafeAt"))
    assert got == {"middle": "a:one N:one b:one c:two",
                   "last": "a:one b:one c:two N:two",
                   "first": "N:one a:one b:one", "edge": "a:one N:one b:two",
                   "bare": "a N b:two", "empty": "",
                   "locked": "a p1:p p2:p N c:two",
                   "edited": "a p1:p N:p p2:p c:two"}


def test_a_slide_of_another_branch_keeps_its_own_heading_where_it_can():
    got = _run("""
      function put(t,at,sec,theirs){talk(t);var s={sid:'N',sec:sec};
        mgUnder({theirs:{sections:theirs||{}}},s,at);
        pres.slides.splice(at,0,s);
        return said()+' | '+Object.keys(pres.sections).join();}
      r.own=put('a:one b:one c:two',3,'two');
      r.before=put('a:one b:two',1,'two');
      r.far=put('a:one b:one c:two',1,'two');
      r.made=put('a:one b:two',1,'new',{new:{name:'New'}});
      r.inside=put('a:one b:one',1,'new',{new:{name:'New'}});
      r.linked=put('a:one b:two',1,'q',{q:{link:{deck:'Q'}}});
      r.none=put('a:one b:two',1,'');""", ("slideUnder", "mgUnder"))
    assert got == {
        "own": "a:one b:one c:two N:two | one,two",
        "before": "a:one N:two b:two | one,two",
        "far": "a:one N:one b:one c:two | one,two",
        # a heading made there comes with its first slide, but never in the
        # middle of one that is here
        "made": "a:one N:new b:two | one,two,new",
        "inside": "a:one N:one b:one | one",
        "linked": "a:one N:one b:two | one,two",
        "none": "a:one N:one b:two | one,two"}


def test_several_go_in_together_with_their_versions():
    """in their order, under the heading there, a slide's versions its
    versions still"""
    got = _run("""
      var ids=0;
      function altId(){return 'g'+(++ids);}
      function slideCopyAt(s,i){var cp=deep(s);delete cp.alt;delete cp.label;
        slideUnder(cp,i+1);pres.slides.splice(i+1,0,cp);return i+1;}
      talk('a:one b:one c:two');
      var list=[{sid:'x',sec:'q',alt:'v'},{sid:'y',sec:'q',alt:'v',label:'B'},
        {sid:'z'}].map(function(s){return {s:s,was:s};});
      var puts=slideCopiesAt(list,0);
      r.said=said();r.puts=puts.map(function(s){return s.sid;}).join('');
      r.alt=puts.map(function(s){return [s.alt||'',s.label||''];});""",
               ("slideUnder", "slideCopiesAt"))
    assert got == {"said": "a:one x:one y:one z:one b:one c:two",
                   "puts": "xyz",
                   "alt": [["g1", ""], ["g1", "B"], ["", ""]]}


def test_one_old_slide_comes_back_whole():
    """One slide put back from an older version: in its place when the file
    still has it, else where it stood; under the heading that is there now,
    and with what it used that has been deleted since (mgCarry, which
    test_what_goes_along_with_a_slide runs)."""
    got = _run("""
      var cur=9,selAnnot=1,selSet=[1],dirty=0,sayings=[],carried=[];
      function mgCarry(c,d,s){carried.push([c.base===c.theirs,s.sid]);}
      function syncCustomTypes(){} function normSections(){}
      function isStarboard(){return false;} function sbKnowAll(){}
      function markDirty(){dirty++;} function refresh(){}
      function toast(t){sayings.push(t);} function slideNo(i){return i+1;}
      var then={slides:[]};
      function back(t,r){talk(t);histRestoreSlide(r,then);
        return said()+' | '+cur;}
      var old={sid:'b',sec:'gone',old:1};
      r.here=back('a:one b:two c:two',{a:old,ai:0,bi:1});
      r.words=pres.slides[1].old;
      r.bare=back('a b c:two',{a:old,ai:0,bi:1});
      r.back=back('a:one c:one d:two',{a:old,ai:1,bi:-1});
      r.end=back('a:one',{a:old,ai:7,bi:-1});
      r.part=back('a p1:p p2:p c:two',{a:old,ai:2,bi:-1});
      r.same=old.sec;r.carried=carried;r.dirty=dirty;r.said=sayings;""",
               ("slideUnder", "partSafeAt", "histRestoreSlide"))
    assert got["here"] == "a:one b:two c:two | 1" and got["words"] == 1
    assert got["bare"] == "a b c:two | 1"
    assert got["back"] == "a:one b:one c:one d:two | 1"
    assert got["end"] == "a:one b:one | 1"
    assert got["part"] == "a p1:p p2:p b c:two | 3"
    assert got["same"] == "gone"        # the version kept is as it was
    assert got["carried"] == [[True, "b"]] * 5 and got["dirty"] == 5
    assert got["said"][0] == "Slide 2 put back to the older version"
    assert got["said"][2] == "Slide 2 is back"


def test_going_back_keeps_the_file_where_it_is_filed():
    got = _run("""
      var histHead='h9',histBranch='',histSnap='',cur=3,activePane=0,
        selAnnot=1,selSet=[1],asked=[],marked=0;
      ['histSettle','histPtrSave','histBrChip','lbZoomPut','syncCustomTypes',
       'refresh','renderFilm','renderPresTabs','renderPresRow','toast',
       'projHydrateHere'].forEach(function(f){globalThis[f]=function(){};});
      function lbZoomHeld(){return 1;}
      function markDirty(){histSnap='x';}
      function histMarkHead(){marked++;}
      function partEditable(id){return id==='mine';}
      function partsRefresh(all){
        asked.push([all('p'),all('mine'),pres.name]);return [];}
      function back(then,now){pres=now;histRestoreDeck(then,'v1','');
        return pres;}
      r.filed=back({name:'Old name',folder:'Then',group:['X'],slides:[1]},
        {name:'Talk',folder:'Now',slides:[2]});
      r.loose=back({name:'Talk',folder:'Then',slides:[1]},
        {name:'Talk',group:['Y'],slides:[2]});
      r.asked=asked.length;
      /* the linked presentations are read again, as when a file is opened:
         one edited here is as its file has it, whatever this version had */
      back({name:'Talk',slides:[1],sections:{p:{link:{deck:'P'}}}},
        {name:'Talk',slides:[2]});
      r.linked=asked;r.head=[histHead,marked];""", ("histRestoreDeck",))
    assert got["filed"] == {"name": "Talk", "folder": "Now", "slides": [1]}
    assert got["loose"] == {"name": "Talk", "group": ["Y"], "slides": [1]}
    assert got["asked"] == 0 and got["linked"] == [[False, True, "Talk"]]
    # the first is the step Ctrl+Z takes back, the head pointer with it
    assert got["head"] == ["v1", 1]


def test_a_layout_of_this_files_own_moves_no_linked_slide():
    """a linked presentation has a my1 of its own: changing this file's my1
    moves the boxes of this file's slides, and none of the linked ones"""
    got = _run("""
      function layoutSlotId(l,j){return l.items[j].id;}
      function layoutSlotNear(a,it){return Math.abs(a.x-it.x)<0.5;}
      function slotWantOf(){return '';}
      function mastSet(){} function layoutMast(){}
      function box(){return [{k:'text',slot:'s1',x:10,y:5,w:50,text:'Mine'}];}
      pres={slides:[{lay:'my1',annots:box()},{lay:'my1',lk:'p',annots:box()},
        {lay:'my2',annots:box()}]};
      layoutFlow({id:'my1',items:[{id:'s1',x:40,y:5,w:20}]},
        [{id:'s1',x:10,y:5,w:50}]);
      r=pres.slides.map(function(s){return [s.annots[0].x,s.annots[0].w];});""",
               ("layoutFlow",))
    assert got == [[40, 20], [10, 50], [10, 50]]
