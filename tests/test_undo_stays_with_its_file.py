"""Undo stays with its file.

A file that is left for another and come back to, or opened again from File
control or a project's list, keeps its undo steps. A file being left keeps
its steps (``histKeep``), has them back when it returns unchanged
(``histBack``), and the file on screen keeps its own (``histArrive``). A
tab closed discards them (``histForget``), and so does a file changed while
it was away.

The shipped functions are run here, lifted out of the assembled deck
script with the page around them stubbed. The controls are driven in
tests/test_undo_stays_with_its_file_in_a_browser.py.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn, lift_var

FNS = ("histState", "histJson", "histHasBig", "histBigRep", "histParse",
       "histBigForget", "histBigPrune", "histMarksShift", "histReset",
       "histPush", "histAdoptIds", "histNoIds", "histKeep", "histBack",
       "histArrive", "histForget", "histSame", "histLinkBare", "ensureOids",
       "mintOid")
VARS = ("HIST_BIG", "histBigLast", "oidSeq", "UNDO_KEEP")

PRELUDE = """
var undoStack=[],redoStack=[],histSnap=null,histHeadMarks=[];
var histOf=null,undoKept=[],pres=null,store={},facts={};
function isColPres(p){return !!p&&p.kind==='collection';}
function isViewPres(){return false;}
function presFacts(n){return facts[n]||null;}
function secNames(){return null;}
function syncCustomTypes(){}
function updateUndoBtns(){}
/* leaving writes the draft, as deckLeaving's flush does; opening reads it */
function open(n){
  if(pres){store[pres.name]=JSON.stringify(pres);histKeep();}
  pres=JSON.parse(store[n]);histReset();histBack();
}
function edit(w){pres.slides.push({annots:[{k:'text',text:w}]});histPush();}
function at(){return [pres.name,pres.slides.length,undoStack.length,
  redoStack.length];}
function undo(){redoStack.push(histSnap);histSnap=undoStack.pop();
  pres.slides=histParse(histSnap).slides;}
function redo(){undoStack.push(histSnap);histSnap=redoStack.pop();
  pres.slides=histParse(histSnap).slides;}
['a','b','c'].forEach(function(n){
  store[n]=JSON.stringify({name:n,slides:[{annots:[]}]});});
"""


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine (node or VS Code) on this machine")
    cmd, env = eng
    js = assets.deck_js()
    body = (PRELUDE + "\n".join(lift_var(js, v) for v in VARS) + "\n"
            + "\n".join(lift_fn(js, f) for f in FNS)
            + "\nvar out=[];" + script
            + "\nconsole.log(JSON.stringify(out));")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run([*cmd, str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_file_left_and_come_back_to_keeps_its_steps():
    out = _run("""
    open('a');edit('one');edit('two');
    open('b');out.push(at());edit('its own');
    open('a');out.push(at());undo();out.push(at());
    open('b');out.push(at());
    open('a');out.push(at());redo();out.push(at());
    """)
    assert out == [["b", 1, 0, 0], ["a", 3, 2, 0], ["a", 2, 1, 1],
                   ["b", 2, 1, 0], ["a", 2, 1, 1], ["a", 3, 2, 0]]


def test_words_still_to_be_a_step_are_one_when_the_file_is_left():
    out = _run("""
    open('a');edit('one');
    pres.slides[0].annots.push({k:'text',text:'typed'});   /* no histPush */
    open('b');open('a');out.push(at());
    undo();out.push(pres.slides[0].annots.length);
    """)
    assert out == [["a", 2, 2, 0], 0]


def test_the_file_on_screen_opened_again_keeps_its_steps():
    out = _run("""
    open('a');histArrive();edit('one');
    histArrive();out.push(at());
    /* an untouched file begins as it always did, and so does another */
    open('b');histArrive();out.push(at());
    pres={name:'new',slides:[{annots:[]}]};histArrive();
    out.push(at(),histOf===pres);
    """)
    assert out == [["a", 2, 1, 0], ["b", 1, 0, 0], ["new", 1, 0, 0], True]


def test_a_file_changed_while_it_was_away_begins_afresh():
    out = _run("""
    open('a');edit('one');open('b');
    var d=JSON.parse(store.a);d.slides.push({annots:[]});
    store.a=JSON.stringify(d);
    open('a');out.push(at());
    /* for good: nothing is held for a later visit */
    open('b');open('a');out.push(at(),undoKept.length);
    """)
    assert out == [["a", 3, 0, 0], ["a", 3, 0, 0], 0]


def test_the_same_content_is_the_same_file():
    """Read back, a file's keys are in another order, what is empty has
    gone, and a drawing names its objects afresh."""
    out = _run("""
    function same(a,b){return histSame(JSON.stringify(a),JSON.stringify(b));}
    out.push(
      same({slides:[{a:1,b:2}],cut:null},{slides:[{b:2,a:1}]}),
      same({s:[{oid:'x',t:1,g:[],h:{},n:''}]},{s:[{oid:'y',t:1}]}),
      same({s:[{t:1}]},{s:[{t:2}]}),
      same({s:[{t:1},{t:2}]},{s:[{t:2},{t:1}]}),
      same({s:[{t:1}]},{s:[{t:1},{}]}));
    """)
    assert out == [True, True, False, False, False]


def test_a_tab_closed_lets_the_steps_go():
    out = _run("""
    open('a');edit('one');open('b');edit('two');
    histForget('a');
    open('a');out.push(at());              /* closed while it was away */
    open('b');out.push(at());
    histForget('b');histArrive();out.push(at());   /* closed on screen */
    /* a project's tab closed lets its files' steps go */
    facts.p={kind:'binder',members:['a','b']};
    open('a');edit('three');open('b');edit('four');open('c');edit('five');
    histForget('p');
    open('a');out.push(at());open('b');out.push(at());open('c');out.push(at());
    """)
    assert out == [["a", 2, 0, 0], ["b", 2, 1, 0], ["b", 2, 0, 0],
                   ["a", 3, 0, 0], ["b", 3, 0, 0], ["c", 2, 1, 0]]


def test_what_is_kept_is_bounded_and_the_oldest_goes_first():
    out = _run("""
    var w=new Array(901).join('x');
    function kept(){return undoKept.map(function(k){return k.name;});}
    open('a');edit(w);open('b');
    UNDO_KEEP=undoKept[0].n*2.5;          /* room for two like it */
    edit(w);open('c');out.push(kept());
    edit(w);open('a');out.push(kept(),at());
    """)
    assert out == [["a", "b"], ["b", "c"], ["a", 2, 0, 0]]


def test_a_picture_comes_back_with_the_step_that_took_it_away():
    """A picture is named in a snapshot, not copied (HIST_BIG): the names go
    with the steps, so a step of a file come back to still knows it."""
    out = _run("""
    var pic='data:image/png;base64,'+new Array(9000).join('A');
    open('a');
    pres.slides[0].annots.push({k:'image',src:pic});histPush();
    pres.slides[0].annots=[];histPush();
    open('b');
    pres.slides[0].annots.push({k:'image',src:pic+'b'});histPush();
    open('a');undo();out.push(pres.slides[0].annots[0].src===pic);
    """)
    assert out == [True]


def test_every_door_is_wired():
    js = assets.deck_js()
    load = lift_fn(js, "loadPresentation")
    assert load.index("deckLeaving(name);") < load.index("histReset();") \
        < load.index("histBack();") < load.index("deckArriving();")
    assert "partsOnLoad()) histReset();" in load[:load.index("histBack();")]
    assert "histKeep();" in lift_fn(js, "deckLeaving")
    assert "      histArrive();" in lift_fn(js, "openDeck")
    assert "histForget(name);" in lift_fn(js, "closeOpenPresentation")
    close = lift_fn(js, "projTabClose")
    assert close.index("projTabShow(bn,next);") < close.index("histForget(")
    # half of a move between two files is neither's to undo
    move = lift_fn(js, "folderMoveSlides")
    assert "if(!copy&&pres&&(pres.name===to||pres.name===from)) histReset();" \
        in move
