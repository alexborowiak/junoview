"""Undo in a live share takes back this page's own changes only.

A step is the whole deck as it was. What someone else has changed since it
was taken is not in it, so their changes are written down as they land
(histOther) and put on a step before it is used (histWithOthers,
10-decks.js). These run the editor's own functions on two decks: mine and
what the others send.
"""

from __future__ import annotations

import junoview.assets as assets
from helpers_js import lift_fn, lift_var, run_json

JS = assets.deck_js()
HARNESS = "\n".join([
    """
var HIST_BIG=2048,histBigLast=null,LIVE=null;
var undoStack=[],redoStack=[],histSnap=null,pres=null;
function deep(o){return o===undefined?undefined:JSON.parse(JSON.stringify(o));}
function histJson(o){return JSON.stringify(o);}
function histParse(s){return JSON.parse(s);}
function histState(keys){
  var st={lv:histOthN||undefined,slides:pres.slides,
    sections:secNames(),theme:pres.theme};
  return keys?Object.keys(st):JSON.stringify(st);}
""",
    lift_var(JS, "histOth"), lift_var(JS, "LIVE_OPS_WORDS"),
    *(lift_fn(JS, f) for f in (
        "histLv", "histOther", "histOthersOn", "histSplice",
        "histWithOthers", "histCatch", "histSame", "histLinkBare",
        "secNames", "liveAlike", "liveSpan", "liveSplice",
        "liveIdx", "liveReorder", "liveSetF", "liveCmt", "liveApply",
        "liveHost", "liveIsField", "liveOpKey", "liveWas", "livePutOn",
        "liveOps")),
    """
/* a change of mine: the deck changed, then the step */
function mine(f){f(pres);
  undoStack.push(histSnap);histCatch();histSnap=histState();redoStack=[];}
/* what someone else sends, landing on the deck here */
function theirs(f){
  var d=deep(pres);f(d);
  (liveOps(pres,d)||[]).forEach(function(op){
    var pre=liveWas(pres,op);
    livePutOn(op,pre,undefined,pres);histOther(op,pre);});}
function back(){
  histCatch();redoStack.push(histSnap);
  histSnap=histWithOthers(undoStack.pop());
  pres=Object.assign({},histParse(histSnap));delete pres.lv;}
function again(){
  histCatch();undoStack.push(histSnap);
  histSnap=histWithOthers(redoStack.pop());
  pres=Object.assign({},histParse(histSnap));delete pres.lv;}
function start(){
  pres={theme:'x',slides:[
    {sid:'a',annots:[{oid:'1',text:'one',x:1},{oid:'2',text:'two',x:1}]},
    {sid:'b',annots:[{oid:'3',text:'three',x:1}]}]};
  histOth=[];histOthN=0;undoStack=[];redoStack=[];histSnap=histState();}
function ob(o){var r=null;pres.slides.forEach(function(s){
  s.annots.forEach(function(a){if(a.oid===o) r=a;});});return r;}
function sids(){return pres.slides.map(function(s){return s.sid;}).join('');}
var out={};
"""])


def _run(script: str):
    return run_json(HARNESS + script + "\nconsole.log(JSON.stringify(out));")


def test_my_step_goes_back_and_their_words_stay():
    r = _run("""
    start();
    mine(function(d){d.slides[0].annots[0].x=50;});
    theirs(function(d){d.slides[0].annots[1].text='two by Bo';});
    back();out.back=[ob('1').x,ob('2').text];
    again();out.again=[ob('1').x,ob('2').text];
    /* and a second round trip finds them still */
    back();again();back();out.last=[ob('1').x,ob('2').text];
    """)
    assert r == {"back": [1, "two by Bo"], "again": [50, "two by Bo"],
                 "last": [1, "two by Bo"]}


def test_slides_and_objects_they_added_moved_or_deleted_stay_so():
    r = _run("""
    start();
    mine(function(d){d.slides[0].annots[0].x=50;});
    theirs(function(d){d.slides.unshift({sid:'n',annots:[{oid:'9',text:'new'}]});});
    theirs(function(d){d.slides[1].annots.splice(1,1);});
    theirs(function(d){d.slides.reverse();});
    out.now=[sids(),pres.slides.length];
    back();out.back=[sids(),ob('1').x,!!ob('2'),ob('9').text];
    again();out.again=[sids(),ob('1').x,!!ob('2'),ob('9').text];
    """)
    assert r["now"] == ["ban", 3]
    assert r["back"] == ["ban", 1, False, "new"]
    assert r["again"] == ["ban", 50, False, "new"]


def test_the_same_words_changed_by_both_keep_theirs():
    """I wrote at the end of a line, they wrote at its start: my undo takes
    away the end only."""
    r = _run("""
    start();
    mine(function(d){d.slides[0].annots[0].text='one and mine';});
    theirs(function(d){d.slides[0].annots[0].text='Bo: one and mine';});
    back();out.back=ob('1').text;
    again();out.again=ob('1').text;
    """)
    assert r == {"back": "Bo: one", "again": "Bo: one and mine"}


def test_what_they_set_last_stays_as_they_set_it():
    """My colour, then theirs over it: taking mine back leaves theirs. Mine
    over theirs: taking mine back shows theirs."""
    r = _run("""
    start();
    mine(function(d){d.theme='mine';});
    theirs(function(d){d.theme='theirs';});
    back();out.over=pres.theme;
    start();
    theirs(function(d){d.theme='theirs';});
    mine(function(d){d.theme='mine';});
    back();out.under=pres.theme;
    start();
    mine(function(d){d.slides[0].annots[0].x=50;d.slides[0].annots[0].y=5;});
    theirs(function(d){d.slides[0].annots[0].y=9;});
    back();out.each=[ob('1').x,ob('1').y];
    """)
    assert r == {"over": "theirs", "under": "theirs", "each": [1, 9]}


def test_words_written_into_each_others_words():
    r = _run("""
    /* what the step has, what was there before them, what they made of it */
    function w(was,pre,theirs){return histSplice(pre,theirs,was);}
    out.after=w('one','one mine','one mine, theirs');
    out.before=w('one','one mine','theirs one mine');
    /* a slip they put right in my sentence goes with the sentence */
    out.inside=w('one','one tow three','one two three');
    /* they wrote over all of it: theirs stays */
    out.over=w('one','one mine','something else');
    /* an old word I had changed comes back, beside their change */
    out.word=w('the dog sat','the cat sat','the cat sat down');
    out.none=[w('a','a','ab'),w('a','b','b'),w('ab','a','ab')];
    """)
    assert r["after"] == "one, theirs"
    assert r["before"] == "theirs one"
    assert r["inside"] == "one"
    assert r["over"] == "something else"
    assert r["word"] == "the dog sat down"
    assert r["none"] == ["ab", "a", "ab"]


def test_a_setting_no_step_holds_is_in_no_step():
    """...but a guide that puts the file back as it was still gets it."""
    r = _run("""
    start();
    var was=JSON.stringify(pres);
    theirs(function(d){d.somewhere='else';d.theme='z';});
    histCatch();out.same=histSnap===histState();
    out.step='somewhere' in histParse(histSnap);
    out.guide=histOthersOn(JSON.parse(was),0);
    """)
    assert r["same"] is True and r["step"] is False
    assert r["guide"]["somewhere"] == "else" and r["guide"]["theme"] == "z"


def test_a_run_of_typing_is_written_down_once():
    r = _run("""
    start();
    mine(function(d){d.slides[0].annots[0].x=50;});
    'Hello'.split('').forEach(function(c){
      theirs(function(d){d.slides[0].annots[1].text+=c;});});
    out.runs=histOth.length;
    mine(function(d){d.slides[1].annots[0].x=9;});
    /* a step holds the start of the run now: what follows is another */
    theirs(function(d){d.slides[0].annots[1].text+='!';});
    out.then=histOth.length;
    back();out.one=[ob('2').text,ob('3').x,ob('1').x];
    back();out.two=[ob('2').text,ob('3').x,ob('1').x];
    """)
    assert r["runs"] == 1
    assert r["then"] == 2
    assert r["one"] == ["twoHello!", 1, 50]
    assert r["two"] == ["twoHello!", 1, 1]


def test_alone_in_a_file_a_step_is_what_it_was():
    """Nothing written down: the steps are the same strings as ever, and
    say nothing of other people."""
    r = _run("""
    start();
    var first=histSnap;
    mine(function(d){d.slides[0].annots[0].x=50;});
    out.same=histWithOthers(undoStack[0])===undoStack[0];
    out.lv=first.indexOf('lv');
    back();out.back=histSnap===first;
    """)
    assert r == {"same": True, "lv": -1, "back": True}


def test_what_every_step_holds_is_forgotten():
    r = _run("""
    start();
    for(var k=0;k<450;k++) (function(k){
      theirs(function(d){d.slides[k%2].annots[0].x=k+2;});
      mine(function(d){d.slides[0].annots[1].x=k+2;});
    })(k);
    undoStack=undoStack.slice(-20);
    theirs(function(d){d.theme='z';});
    out.kept=histOth.length;
    for(k=0;k<20;k++) back();
    out.back=[ob('2').x,ob('1').x,ob('3').x,pres.theme];
    """)
    assert r["kept"] < 60
    assert r["back"] == [431, 450, 451, "z"]
