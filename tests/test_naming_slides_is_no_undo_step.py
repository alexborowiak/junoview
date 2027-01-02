"""Naming a deck's slides adds no undo step.

A slide is named (``sid``) by ``ensureSids`` the first time something needs
the name: a Save, the version taken when a deck opens or after a pause, a
rehearsal, a link to a slide, a live share. The naming must not go through
``markDirty()``, whose ``histPush`` would make it an undo step of its own:
Ctrl+Z would then take the names away with nothing changing on screen, the
next Save would name the slides again as a new step and empty Redo, and a
deck opened from a file whose slides had no names would have Undo lit before
anything was done to it.

A stored file that is only looked at is not changed by it either: its slides
get names made from what is on them, the same at every opening, and they are
written with its first change or when something asks to keep them.

Objects are named (``oid``) in every snapshot too, by histState itself, so
that the step Ctrl+Z goes back to holds them named. So is where a title
slide's two texts stand, which drawing the slide writes down as well, and the
box of a flip book, fitted to its pictures once they are read
(histAdoptBox): neither may be found in a later step.

The shipped history functions are run here (histState, histPush, undo, redo,
markDirty, ensureSids, histAdoptSids, ensureOids), lifted out of the
assembled deck script, with the page around them stubbed; the buttons are
driven in a browser by
tests/test_naming_slides_is_no_undo_step_in_a_browser.py.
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
       "histPush", "histMarksShift", "histBigPrune", "undo", "redo",
       "histLv", "histCatch", "histWithOthers", "histNoStep",
       "markDirty", "deckChanged", "deckEdited", "ensureSids", "sidLooked",
       "chcHash", "histAdoptSids",
       "histAdoptIds", "histNoIds", "histLinkBare", "ensureOids", "mintOid",
       "titleProps",
       "histAdoptBox")
VARS = ("HIST_BIG", "histBigLast", "oidSeq", "sidsOwed", "histOth")

PRELUDE = """
var undoStack=[],redoStack=[],histSnap=null,histHeadMarks=[];
var pres=null,cur=0,filmGen=0,deckGen=0,embDirtyAt={},source='auto';
var editsThisVisit=false,editedDecks={},saveKind='',autosaves=0,edits=0;
function isColPres(){return false;}
function secNames(){return null;}
function updateUndoBtns(){}
function histOnFiles(){return false;}
function toastAway(){}
function presentRowsSync(){}
function histHeadTo(){}
function histEmbPut(){}function histEmbCut(){}
function histIdleTick(){}
function scheduleDraftWrite(){}
function scheduleAutosave(){autosaves++;}
function autoEditCount(){edits++;}
function status(){}
function renderSelPane(){}
var window={};
function refreshThumb(){}
function $(){return null;}
/* the model comes back; the drawing is the page's */
function histRestore(s){pres.slides=histParse(s).slides||[];}
function reset(p){pres=p;histSnap=histState();undoStack=[];redoStack=[];
  autosaves=0;edits=0;}
function sids(){return pres.slides.map(function(s){return s.sid||null;});}
function depth(){return [undoStack.length,redoStack.length];}
"""


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine (node or VS Code) on this machine")
    cmd, env = eng
    js = assets.deck_js()
    body = "\n".join([lift_var(js, v) for v in VARS]
                     + [lift_fn(js, f) for f in FNS])
    src = (PRELUDE + body + "\nvar out={};\n" + script
           + "\nconsole.log('@@'+JSON.stringify(out));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    line = [ln for ln in r.stdout.splitlines() if ln.startswith("@@")][-1]
    return json.loads(line[2:])


def test_a_blank_decks_first_save_names_its_slides_without_a_step():
    got = _run("""
reset({name:'presentation',slides:[{layout:'blank',panes:[],annots:[]}]});
/* one edit: a slide added */
pres.slides.push({layout:'blank',panes:[],annots:[{k:'text',text:'B'}]});
markDirty();
out.edit=depth();
/* the Save: histCapture -> histText -> ensureSids */
var gen=deckGen;
ensureSids();
out.save=depth();out.named=sids();out.changed=deckGen>gen;
out.dirty=!!editedDecks.presentation;out.edits=edits;
out.baseline=histSnap===histState();
/* the first Ctrl+Z takes the added slide back */
undo();
out.undo1=[pres.slides.length].concat(depth());
/* ...and a Save after it keeps Redo */
ensureSids();
out.save2=depth();
redo();
out.redo=[pres.slides.length].concat(depth());out.renamed=sids();
""")
    assert got["edit"] == [1, 0]
    # the names are minted, and the deck is marked changed so the save
    # writes them -- but there is still the one step, the edit
    assert got["save"] == [1, 0]
    assert all(got["named"]) and len(set(got["named"])) == 2
    assert got["changed"] and got["dirty"]
    # one edit counted toward "save after every n edits", not two
    assert got["edits"] == 1
    assert got["baseline"]
    assert got["undo1"] == [1, 0, 1]
    assert got["save2"] == [0, 1]
    assert got["redo"] == [2, 1, 0]
    # the slide that came back wears the name the Save gave it
    assert got["renamed"][1] == got["named"][1]


def test_a_deck_without_names_opens_with_nothing_to_undo():
    got = _run("""
reset({name:'from-file',slides:[
  {layout:'blank',annots:[{k:'text',text:'one'}]},
  {layout:'blank',annots:[{k:'text',text:'two'}]}]});
/* openDeck's 'opened' version: histCapture -> ensureSids */
ensureSids();
out.open=depth();out.named=sids();out.baseline=histSnap===histState();
/* an edit and its undo keep the names the opening gave */
pres.slides[0].annots[0].text='ONE';markDirty();
undo();
out.after=[pres.slides[0].annots[0].text].concat(depth());
out.kept=sids();
""")
    assert got["open"] == [0, 0]
    assert all(got["named"])
    assert got["baseline"]
    assert got["after"] == ["one", 0, 1]
    assert got["kept"] == got["named"]


def test_a_deck_with_a_picture_keeps_the_pictures_short_name():
    """A picture is named in the snapshot, not copied (histBigRep): the
    baseline written again after the names go in is still the text the
    next snapshot of the same deck is, so nothing reads as changed."""
    got = _run("""
var pic='data:image/png;base64,'+new Array(20001).join('A');
reset({name:'p',slides:[{layout:'blank',annots:[{k:'image',src:pic}]},
  {layout:'blank',annots:[]}]});
out.named=histSnap.indexOf('jvpic')>=0;
ensureSids();
out.d=depth();out.baseline=histSnap===histState();
out.short=histSnap.length<5000;
pres.slides[1].annots.push({k:'text',text:'x'});markDirty();
undo();
out.back=[histParse(histSnap).slides[0].annots[0].src===pic,
  pres.slides[1].annots.length].concat(depth());
""")
    assert got["named"]
    assert got["d"] == [0, 0]
    assert got["baseline"] and got["short"]
    assert got["back"] == [True, 0, 0, 1]


def test_a_duplicated_name_is_renamed_without_a_step():
    got = _run("""
reset({name:'d',slides:[{layout:'blank',annots:[],sid:'sAAAAAA'},
  {layout:'blank',annots:[],sid:'sAAAAAA'}]});
ensureSids();
out.d=depth();out.s=sids();out.baseline=histSnap===histState();
""")
    assert got["d"] == [0, 0]
    assert got["s"][0] == "sAAAAAA" and got["s"][1] != "sAAAAAA"
    assert got["baseline"]


def test_what_is_being_typed_stays_its_own_step():
    """A word typed and not yet committed (a quiet markDirty) when the
    names are minted is not taken into the baseline with them: it is
    still a step of its own, and undoing it keeps the names."""
    got = _run("""
reset({name:'t',slides:[{layout:'blank',annots:[{k:'text',text:'a'}]}]});
pres.slides[0].annots[0].text='ab';markDirty(true);
ensureSids();
out.mint=depth();out.pending=histSnap!==histState();
var nm=sids()[0];
histPush();   /* the typing commits */
out.commit=depth();
undo();
out.undo=[pres.slides[0].annots[0].text,sids()[0]===nm].concat(depth());
""")
    assert got["mint"] == [0, 0]
    assert got["pending"]
    assert got["commit"] == [1, 0]
    assert got["undo"] == ["a", True, 0, 1]


def test_a_link_to_a_slide_is_not_a_slide_name():
    """Only a slide's own sid is written into the baseline: a link's
    target ({to:'slide', sid}) inside a box is content, and changing it
    is still a step."""
    got = _run("""
reset({name:'l',slides:[{layout:'blank',annots:[{k:'text',text:'go',
  link:{to:'slide',sid:'sTARGET'}}]},{layout:'blank',annots:[],
  sid:'sTARGET'}]});
ensureSids();
out.open=depth();
out.link=pres.slides[0].annots[0].link.sid;
pres.slides[0].annots[0].link.sid=pres.slides[0].sid;markDirty();
out.relink=depth();
""")
    assert got["open"] == [0, 0]
    assert got["link"] == "sTARGET"
    assert got["relink"] == [1, 0]


def test_a_new_slides_objects_keep_their_names_across_an_undo():
    """New slide marks the deck changed before the slide is first drawn, and
    the render is what names its objects. The step Ctrl+Z goes back to must
    hold them named, so that undoing the next change (a layout put on the new
    slide) gives them back under the same names, and the selection undo finds
    by name survives."""
    got = _run("""
reset({name:'n',slides:[{layout:'blank',annots:[{k:'text',text:'one'}]}]});
out.opened=pres.slides[0].annots[0].oid||null;
/* New slide: made, marked changed, then drawn (paintAnnots) */
pres.slides.push({layout:'blank',annots:[{k:'text',text:'Title',ph:1},
  {k:'text',text:'Text',ph:1}]});
markDirty();
ensureOids(pres.slides[1]);
out.named=pres.slides[1].annots.map(function(a){return a.oid||null;});
/* a layout on it, then Ctrl+Z */
pres.slides[1].annots=[{k:'text',text:'Title',ph:1}];
markDirty();
undo();
out.back=pres.slides[1].annots.map(function(a){return a.oid||null;});
out.d=depth();
""")
    # a deck opened is named in its first baseline, with no step
    assert got["opened"]
    assert all(got["named"]) and len(set(got["named"])) == 2
    assert got["back"] == got["named"]
    assert got["d"] == [1, 1]


def test_a_new_title_slides_places_are_in_its_first_step():
    got = _run("""
reset({name:'t',slides:[{layout:'blank',annots:[{k:'text',text:'one'}]}]});
pres.slides.push({layout:'title',title:'Part two',sub:''});markDirty();
out.places=[pres.slides[1].tprops,pres.slides[1].sprops];
/* drawn: the places are read, and nothing is new */
titleProps(pres.slides[1],'t');titleProps(pres.slides[1],'s');
out.baseline=histSnap===histState();
histPush();out.d=depth();
/* one with places of its own keeps them */
pres.slides.push({layout:'title',title:'x',tprops:{x:20,y:30,size:4}});
markDirty();
out.own=pres.slides[2].tprops;
""")
    assert got["places"] == [{"x": 50, "y": 42, "size": 6},
                             {"x": 50, "y": 58, "size": 2.6,
                              "color": "@quiet"}]
    assert got["baseline"]
    assert got["d"] == [1, 0]
    assert got["own"] == {"x": 20, "y": 30, "size": 4}


def test_a_box_fitted_to_its_pictures_is_no_change_of_a_later_step():
    """The step after it holds the box as fitted. A resize still to be a
    step is not taken into the baseline with it, and an object that is not in
    the snapshot yet leaves the snapshot alone."""
    got = _run("""
function fit(a){var was=[a.x,a.y,a.w,a.h];a.x+=5;a.w-=10;histAdoptBox(a,was);}
function box(a){return [a.x,a.y,a.w,a.h];}
reset({name:'f',slides:[{layout:'blank',annots:[
  {k:'flip',x:10,y:10,w:60,h:30}]},{layout:'blank',annots:[
  {k:'text',text:'a'}]}]});
var book=function(){return pres.slides[0].annots[0];};
fit(book());
out.same=histSnap===histState();
pres.slides[1].annots[0].text='b';markDirty();
undo();
out.undone=[box(book()),pres.slides[1].annots[0].text];
/* resized, and fitted before the resize is a step */
book().w=80;fit(book());markDirty();
out.resized=box(book());
undo();out.back=box(book());
/* an object not in the snapshot */
var snap=histSnap;
fit({k:'flip',oid:'new',x:1,y:1,w:20,h:20});
fit({k:'flip',x:1,y:1,w:20,h:20});
out.left=histSnap===snap;
""")
    assert got["same"]
    assert got["undone"] == [[15, 10, 50, 30], "a"]
    assert got["resized"] == [20, 10, 70, 30]
    assert got["back"] == [15, 10, 50, 30]
    assert got["left"]


def test_a_stored_file_only_looked_at_is_named_but_not_changed():
    got = _run("""
var FILE=JSON.stringify({name:'t',slides:[
  {sid:'sone',layout:'blank',panes:[],annots:[{k:'text',text:'A'}]},
  {layout:'blank',panes:[],annots:[{k:'text',text:'B'}]},
  {layout:'blank',panes:[],annots:[]},
  {layout:'blank',panes:[],annots:[]}]});
function look(){reset(JSON.parse(FILE));source='saved';editedDecks={};
  ensureSids(true);return sids();}
out.one=look();out.two=look();
out.after=[source,deckEdited(),autosaves,edits].concat(depth());
/* a rehearsal, a link or a folder's show keeps them: written now, once */
ensureSids();
out.kept=[source,deckEdited(),autosaves,edits].concat(depth());
out.names=sids();
ensureSids();out.again=autosaves;
/* the next change writes them */
look();pres.slides[1].annots[0].text='C';markDirty();
out.edited=sids();out.step=depth();
ensureSids();out.saves=autosaves;
/* one with changes of its own is no longer only looked at, nor is one
   that is not stored */
look();editedDecks.t=1;delete pres.slides[1].sid;ensureSids(true);
out.own=[sids()[1]!==out.one[1],autosaves];
look();source='auto';editedDecks={};delete pres.slides[1].sid;ensureSids(true);
out.fresh=[sids()[1]!==out.one[1],autosaves];
""")
    assert got["one"] == got["two"]
    assert got["one"][0] == "sone"
    # two slides alike have names of their own
    assert all(got["one"]) and len(set(got["one"])) == 4
    assert got["after"] == ["saved", False, 0, 0, 0, 0]
    assert got["kept"] == ["draft", True, 1, 0, 0, 0]
    assert got["names"] == got["one"] and got["again"] == 1
    assert got["edited"] == got["one"] and got["step"] == [1, 0]
    # (the save of that change is the only one)
    assert got["saves"] == 1
    assert got["own"] == [True, 1]
    assert got["fresh"] == [True, 1]
