"""A new deck never edited stays out of the project file.

newBlankPresentation says a new deck only starts saving once you edit it, so
clicking New never litters the project with empty decks. Project writes must
therefore not carry the deck on screen (mergedPresentations) unless it
qualifies, for New presentation > Blank, a template, New poster and New
custom view alike.

A deck the New routes made and nobody has edited or named with Create
(source 'auto', in no saved list) is left out of every write but a
deliberate Save. One the project
already holds still goes in, its first edit saves it as any deck's does, and
projectSaved says nothing about a deck it did not send.

These run the shipped functions, lifted out of the assembled editor, with the
drafts, server and timers stubbed.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn, lift_var

FNS = ("allSaved", "savedByName", "savedRawByName", "savedNameList",
       "deckFresh", "mergedPresentations",
       "deckGenSig", "stillSaved", "projectSaved", "projWriting",
       "saveToProject",
       "markDirty", "deckChanged", "deckMadeNew", "openDeck", "histCapture",
       "histText", "ensureSids", "deckLeaving", "newBlankPresentation",
       "newPoster", "newCustomView", "cpsLeaving",
       "cpsColStored", "cpsColItemsSig", "cpsColPaid", "cpsColSoon",
       "cpsColIdle", "cpsColCopiesSoon", "cpsColWrite", "cpsColsInto",
       "cpsColsSaved", "cpsDeckSig", "consolidateSliced")
VARS = ("projSaving", "projAsked", "cpsColOwed", "cpsColCopies", "sidsOwed")


def test_create_names_a_fresh_file_in_place_and_keeps_it():
    # the name is no rename of a draft; Create is what keeps the file, so
    # a file named and left before it was typed in is not lost
    from test_collections import _node

    if js_engine() is None:
        pytest.skip("no JS engine")
    fn = lift_fn(assets.deck_js(), "askNewFileName")
    body = """
    var pres={name:'presentation'},writes=0,made=0,APP={};
    function askText(o,cb){cb('Renamed');}
    function deckMadeNew(){made++;}
    function savedByName(){return null;}
    function loadDraft(){return null;}
    function draftUnread(){return false;}
    function draftGet(){return null;}
    function deckFresh(){return true;}
    function renamePresByName(){writes++;}
    function status(){}
    function renderPresTabs(){}
    function renderPresRow(){}
    function renderFilm(){}
    function isLogbook(){return false;}
    var deckLeft='',deckLeftAt=0;
    function newKindOf(){return 'deck';}
    var NEW_SAYS={deck:'New presentation'};
    """ + fn + """
    askNewFileName();
    console.log(JSON.stringify({name:pres.name,writes:writes,made:made}));
    """
    assert _node(body) == {"name": "Renamed", "writes": 0, "made": 1}

PRELUDE = """
function askNewFileName(){}
function posterScale(){return {};}
var APP={mode:'app'},calls=[],T=[],I=[],meta={},toasts=[],asked=0,snaps=[];
var projectPres=[],nbPres=[],projectRev=1,embLoaded=true;
var deckGen=1,embDirtyAt={},filmGen=0,autosaveOn=true,editsThisVisit=false;
var pres=null,source='auto',editedDecks={},saveTarget='project';
var saveStamp=null,saveKind='',saveWhere='',cur=0,activePane=0;
var DR={},hold=null;
function draftGet(n){return (n in DR)?DR[n]:null;}
function draftDel(n){delete DR[n];}
function loadDraft(n){var r=draftGet(n);return r==null?null:JSON.parse(r);}
function draftUnread(){return false;}
function flushDraftWrite(){}
function cancelDraftWrite(){}
function scheduleDraftWrite(){if(pres) DR[pres.name]=JSON.stringify(pres);}
function cancelAutosave(){}
function scheduleAutosave(){projAsked++;asked++;}
function fileOwe(){}
function isColPres(p){return !!p&&p.kind==='collection';}
function normPres(p){var c=JSON.parse(JSON.stringify(p));
  if(!c.slides) c.slides=[];return c;}
function deep(o){return JSON.parse(JSON.stringify(o));}
function embNeedsSend(){return false;}
function embEnsure(){return true;}
function embNoteHeld(){}
function shallowDeck(p){return Object.assign({},p);}
function embedAssets(l){return l;}
function flushTextEdits(){}
/* the shipped snapTake's own first step: what it keeps is the store's */
function snapTake(why,captured){snaps.push(why);captured||histCapture();
  return Promise.resolve(true);}
function histUnchanged(){return false;}
function histSeed(){return Promise.resolve();}
function histReset(){}
function histArrive(){}
function autoArriving(){}
function dropPick(){}
function setUIMode(){}
function routeSync(){}
/* Every open into the editor is a light one */
function deckAfterFrame(f){f();}
var deckEl={hidden:true},deckOpenLight=false;
function histPush(){}
function histAdoptSids(){}
function histIdleTick(){}
function renderSelPane(){}
function refreshThumb(){}
function $(){return null;}
function status(){}
function renderPresRow(){}
function renderPresTabs(){}
function docToastOnce(){}
function projLanded(){}
var projLater={};
function savedDeck(l,n){return l.filter(function(p){return p.name===n;})[0];}
function projFailed(){}
function toast(m){toasts.push(m);}
function adoptUnknownPresentations(){}
function deckEdited(){return !!(pres&&editedDecks[pres.name]);}
function deckMetaSet(n,p){meta[n]=Object.assign(meta[n]||{},p);}
function emptySlide(){return {layout:'blank',annots:[]};}
function openCustomView(){}
/* Save as view asks the name first; the name it offers is taken */
function askText(o,cb){cb(o.value);}
setTimeout=function(f,ms){T.push({f:f,ms:ms});return T.length;};
clearTimeout=function(){};
var requestIdleCallback=function(f){I.push(f);};
var window={requestIdleCallback:requestIdleCallback,
  SemApp:{active:'nb',enterStyling:function(){},
    nbOwn:function(){return true;},
    layoutSnapshot:function(){return {};}}};
/* The consolidation's slices run at once here, and its body
   goes as the object it is (test_the_project_save_in_slices.py
   runs the slicing) */
function idleSoon(f){f();}
function projSendSliced(list){
  return APP.api('/api/save',{presentations:list,rev:projectRev});}
APP.api=function(u,b){calls.push(JSON.parse(JSON.stringify(b)));
  if(hold) return hold;
  return Promise.resolve({rev:projectRev+calls.length});};
"""

SCENARIO = """
function fire(ms){var t=T.filter(function(x){return x.ms===ms;});
  T=T.filter(function(x){return x.ms!==ms;});t.forEach(function(x){x.f();});}
async function settle(){
  for(var k=0;k<3;k++){
    var i=I.splice(0);i.forEach(function(f){f();});
    for(var j=0;j<30;j++) await Promise.resolve();
    if(cpsColBusy) await cpsColBusy;
  }
}
function deck(n,x){return {name:n,slides:[{layout:'blank',annots:[
  {k:'text',x:x,text:n}]}]};}
function names(c){return c.presentations.map(function(p){return p.name;});}
function listed(){return projectPres.map(function(p){return p.name;});}
function xOf(c,n){var p=c.presentations.filter(function(p){
  return p.name===n;})[0];return p?p.slides[0].annots[0].x:null;}
function reset(){
  calls=[];T=[];I=[];DR={};meta={};toasts=[];editedDecks={};snaps=[];
  hold=null;projSaving=null;projSaveNext=null;cpsColBusy=null;
  saveStamp=null;saveKind='';saveWhere='';
  Object.keys(cpsColOwed).forEach(function(k){delete cpsColOwed[k];});
  Object.keys(cpsColTouched).forEach(function(k){delete cpsColTouched[k];});
  projectPres=[deck('talk',6)];
  pres=deep(projectPres[0]);source='saved';
  /* a save asked for by the deck before, not yet landed: the
     consolidation has something to write */
  projAsked=1;projAnswered=0;
}
(async function(){
  var r={};

  /* 1. the live report: edit a deck, New -> Blank, the consolidation the
     edit armed fires 20 s on */
  reset();
  markDirty(true);pres.slides[0].annots[0].x=7;scheduleDraftWrite();
  var a0=asked;
  newBlankPresentation();
  r.blank_new=[pres.name,source,snaps,asked-a0,
    !!editedDecks.presentation,pres.slides[0].sid||null];
  fire(1500);await settle();          /* talk, owed, written */
  r.blank_owed=calls.map(names);
  await saveToProject(true,true);     /* the 20 s consolidation */
  var c=calls[calls.length-1];
  r.blank_consol=[calls.length,names(c),xOf(c,'talk')];
  r.blank_after=[source,saveStamp,saveKind,('presentation' in meta),
    listed()];
  /* ...and the plain autosave says nothing of it either */
  await saveToProject(true);
  r.blank_auto=[names(calls[calls.length-1]),source,saveStamp];

  /* 2. its first edit saves it as any deck's does */
  markDirty(true);
  await saveToProject(true);
  c=calls[calls.length-1];
  r.edited=[names(c),source,saveKind,meta.presentation&&meta.presentation.home,
    listed(),('presentation' in DR)];

  /* 3. the other New doors */
  reset();newPoster();
  await saveToProject(true,true);
  r.poster=[pres.name,source,names(calls[0]),saveStamp];
  reset();newCustomView();
  await saveToProject(true,true);
  r.view=[pres.name,source,names(calls[0]),saveStamp];

  /* 4. a deliberate Save keeps the new deck */
  reset();newBlankPresentation();
  await saveToProject(false);
  r.save=[names(calls[0]),source,saveKind,listed(),
    meta.presentation&&meta.presentation.home,toasts];

  /* 5. a deck the project holds, on screen with source 'auto' (the
     default deck under a saved name): still goes in, as it is */
  reset();pres=deck('talk',9);source='auto';
  await saveToProject(true,true);
  r.held=[names(calls[0]),xOf(calls[0],'talk'),source];

  /* ...and opened, it takes its opening snapshot as any saved deck does
     (and the ids that snapshot mints are an edit, as they always were) */
  reset();pres=deck('talk',9);source='auto';
  openDeck('edit');
  r.held_open=[snaps,source,!!pres.slides[0].sid];

  /* 6. The made deck is edited as far as the saves know */
  reset();pres=deck('made',3);source='auto';deckMadeNew();
  await saveToProject(true);
  r.made=[names(calls[0]),source,listed()];

  /* 7. edited while the write that left it out was out: that write
     stamps nothing, keeps the old list, and its own save follows */
  reset();newBlankPresentation();
  var go;hold=new Promise(function(f){go=f;});
  var op=saveToProject(true,true);
  markDirty(true);
  go({rev:9});await op;hold=null;
  r.mid=[source,saveStamp,listed(),('presentation' in DR)];
  await saveToProject(true);
  r.mid_next=[names(calls[1]),source,listed()];
  console.log(JSON.stringify(r));
})();
"""


def _run():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    src = assets.deck_js()
    body = "\n".join([PRELUDE] + [lift_var(src, v) for v in VARS]
                     + [lift_fn(src, f) for f in FNS] + [SCENARIO])
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("{")][-1])


@pytest.fixture(scope="module")
def got():
    return _run()


def test_new_blank_is_not_written_by_the_consolidation(got):
    """On HEAD the consolidation's body held "presentation", the deck
    on screen was stamped saved, and the readout said "autosaved to
    project" of a deck that had only been clicked into being."""
    assert got["blank_new"][:2] == ["presentation", "auto"]
    # the deck left was owed, and its own write never carried the new one
    assert got["blank_owed"] == [["talk"]]
    n, body, x = got["blank_consol"]
    assert n == 2
    assert body == ["talk"]
    assert x == 7
    src, stamp, kind, in_meta, held = got["blank_after"]
    assert src == "auto"
    assert stamp is None and kind == ""
    assert in_meta is False
    assert held == ["talk"]
    assert got["blank_auto"] == [["talk"], "auto", None]


def test_opening_a_new_deck_is_not_an_edit(got):
    """Found by the live drive: on HEAD openDeck's opening snapshot
    minted the new slide's id (histCapture -> ensureSids), which is a
    markDirty -- the deck read "unsaved -- saving..." the moment it
    opened, and the autosave that edit armed wrote it into the file."""
    name, src, snaps, asked, edited, sid = got["blank_new"]
    assert snaps == []
    assert asked == 0
    assert edited is False
    assert sid is None
    # a deck the project holds takes its opening snapshot as before
    assert got["held_open"] == [["opened"], "draft", True]


def test_its_first_edit_saves_it(got):
    body, src, kind, home, held, draft = got["edited"]
    assert body == ["talk", "presentation"]
    assert src == "saved" and kind == "auto"
    assert home == "project"
    assert held == ["talk", "presentation"]
    assert draft is False


def test_every_new_door_waits_for_an_edit(got):
    assert got["poster"] == ["poster", "auto", ["talk"], None]
    assert got["view"] == ["custom view", "auto", ["talk"], None]


def test_a_deliberate_save_keeps_a_new_deck(got):
    body, src, kind, held, home, toasts = got["save"]
    assert body == ["talk", "presentation"]
    assert src == "saved" and kind == "manual"
    assert held == ["talk", "presentation"]
    assert home == "project"
    assert toasts == ["Saved"]


def test_an_auto_deck_the_project_holds_still_goes_in(got):
    assert got["held"] == [["talk"], 9, "saved"]


def test_a_made_deck_is_still_written(got):
    assert got["made"] == [["talk", "made"], "saved", ["talk", "made"]]


def test_an_edit_while_the_write_was_out_is_its_own_to_save(got):
    src, stamp, held, draft = got["mid"]
    assert src == "draft"
    assert stamp is None
    assert held == ["talk"]
    assert draft is True
    assert got["mid_next"] == [["talk", "presentation"], "saved",
                               ["talk", "presentation"]]


def test_the_page_drawn_on_the_stand_in_is_no_edit():
    """With no file left (the last one deleted, an address naming one that
    is gone) a stand-in is shown. Drawing its blank page must not be an
    edit, or Home would list a file nobody made. Nor is it one in a file
    that came with no slide, where nothing has been done yet."""
    draw = lift_fn(assets.deck_js(), "renderSlide")
    assert "if(deckFresh()||!(undoStack.length||redoStack.length)){" in draw
    assert "histReset();\n      } else markDirty();" in draw
