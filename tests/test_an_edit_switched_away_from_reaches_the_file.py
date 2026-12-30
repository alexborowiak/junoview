"""An edit switched away from still reaches the file.

An edit followed, within the autosave's countdown, by opening another
presentation must not stay in this browser's draft only. Leaving a deck
settles what it owes (deckLeaving): an edit its home lacks makes it owed, to
the project file by the ledger kept for collections or to its own file by
fileOwed, and its countdown stops. The readout and the leave guard count
every deck owed (owedElsewhere), and a deck gone back to takes its own
autosave back (deckArriving). An autosave already out when the switch comes
must not mark the new deck "unsaved" or write the old slide into its file.

These run the shipped functions, lifted out of the assembled editor, with
the drafts, the server and a file handle stubbed.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn, lift_var

FNS = ("deckLeaving", "deckArriving", "fileOwe", "fileOwedSoon",
       "fileOwedWrite", "fileDropFresh", "owedElsewhere", "unsavedWhere",
       "deckUnsavedWhere", "textSum", "fileNoted", "fileTheirs",
       "fileAsLeft", "fileDeckOf", "fileElsewhere",
       "stillSaved", "projectSaved", "cpsColStored", "cpsColItemsSig",
       "cpsColPaid", "cpsColSoon", "cpsColIdle", "cpsColCopiesSoon",
       "cpsLeaving", "cpsColOwedName", "cpsColWrite", "cpsColsInto",
       "cpsColsSaved", "cpsDeckSig")
VARS = ("fileOwed", "fileHolds", "fileOurs", "cpsColOwed", "cpsColCopies")

PRELUDE = """
var APP={mode:'app'},calls=[],T=[],I=[],cancelled=0,draftWrites=0,
  armed=[],meta={};
var projectPres=[],projectRev=1,projSaving=null,embLoaded=true;
var deckGen=1,autosaveOn=true,autoSecs=15,editsThisVisit=true;
var pres=null,source='auto',editedDecks={},saveTarget='project';
var saveStamp=null,saveKind='',saveWhere='',fileName='';
var fileHandles={},deckDir=null;
var DR={};
function draftGet(n){return (n in DR)?DR[n]:null;}
function draftDel(n){delete DR[n];}
function loadDraft(n){var r=draftGet(n);return r==null?null:JSON.parse(r);}
function flushDraftWrite(){}
function cancelDraftWrite(){}
function scheduleDraftWrite(){draftWrites++;}
function cancelAutosave(){cancelled++;}
function scheduleAutosave(ms){armed.push(ms);}
function isColPres(p){return !!p&&p.kind==='collection';}
function normPres(p){return JSON.parse(JSON.stringify(p));}
function deep(o){return JSON.parse(JSON.stringify(o));}
function embNeedsSend(){return false;}
function embNoteHeld(){}
function shallowDeck(p){return Object.assign({},p);}
function embedAssets(l){return l;}
function draftsFull(){return false;}
function status(){}
function renderPresRow(){}
function renderPresTabs(){}
function docToastOnce(){}
function toast(){}
function adoptUnknownPresentations(){}
function projCopyOf(){}
function deckEdited(){return !!(pres&&editedDecks[pres.name]);}
function deckMeta(n){return meta[n]||{};}
function deckMetaSet(n,p){meta[n]=Object.assign(meta[n]||{},p);}
function permOK(h){return Promise.resolve(!h.denied);}
function folderFile(){return Promise.resolve(null);}
function hfLoad(){return Promise.resolve(null);}
function junoviewFileHtml(d,fn){
  return 'FILE '+fn+' '+JSON.stringify(d.slides);}
function handle(name){return {name:name,text:null,createWritable:function(){
  var h=this;return Promise.resolve({write:function(t){h.text=t;},
    close:function(){return Promise.resolve();}});}};}
setTimeout=function(f,ms){T.push({f:f,ms:ms});return T.length;};
clearTimeout=function(){};
var requestIdleCallback=function(f){I.push(f);};
var window={requestIdleCallback:requestIdleCallback};
APP.api=function(u,b){calls.push(JSON.parse(JSON.stringify(b)));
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
function open(n,src){pres=loadDraft(n)||deck(n,1);source=src||'draft';}
function inFile(c,n){return (c.presentations.filter(function(p){
  return p.name===n;})[0])||null;}
function xOf(p){return p?p.slides[0].annots[0].x:null;}
function reset(){
  calls=[];T=[];I=[];cancelled=0;armed=[];DR={};meta={};
  editedDecks={};fileHandles={};deckDir=null;autosaveOn=true;
  Object.keys(cpsColOwed).forEach(function(k){delete cpsColOwed[k];});
  Object.keys(cpsColTouched).forEach(function(k){delete cpsColTouched[k];});
  Object.keys(fileOwed).forEach(function(k){delete fileOwed[k];});
  projectPres=[deck('talk',6),deck('other',6)];
}
(async function(){
  var r={};

  /* 1. the project file: left mid-countdown, written a moment later */
  reset();saveTarget='project';
  pres=deck('talk',7);source='draft';editedDecks.talk=1;
  DR.talk=JSON.stringify(pres);
  deckLeaving();
  r.p_left=[cancelled,Object.keys(cpsColOwed),T.map(function(x){
    return x.ms;})];
  open('other','saved');
  r.p_owed=[owedElsewhere(),unsavedWhere(),deckUnsavedWhere()];
  fire(1500);await settle();
  r.p_written=[calls.length,xOf(inFile(calls[0],'talk')),
    xOf(inFile(calls[0],'other')),Object.keys(cpsColOwed),('talk' in DR),
    xOf(projectPres.filter(function(p){return p.name==='talk';})[0])];
  r.p_after=[owedElsewhere(),unsavedWhere()];

  /* 2. gone back before the write went out: its own autosave takes it
     back, and the ledger leaves the deck on screen to it */
  reset();saveTarget='project';
  pres=deck('talk',7);source='draft';editedDecks.talk=1;
  DR.talk=JSON.stringify(pres);
  deckLeaving();
  open('talk');deckArriving();
  r.b_arrived=[armed,Object.keys(cpsColOwed),owedElsewhere()];
  fire(1500);await settle();
  r.b_ledger=[calls.length];

  /* 3. its own file: written from its draft, at idle; gone back to, it
     reads saved -- its browser copy is what the file holds */
  reset();saveTarget='file';
  pres=deck('f',7);source='draft';editedDecks.f=1;
  DR.f=JSON.stringify(pres);
  var h=fileHandles.f=handle('f.junoview.html');
  deckLeaving();
  r.f_left=[cancelled,Object.keys(fileOwed),Object.keys(cpsColOwed)];
  open('other','saved');
  r.f_owed=[owedElsewhere(),unsavedWhere()];
  fire(1500);await settle();
  r.f_written=[h.text,Object.keys(fileOwed),meta.f&&meta.f.file,
    owedElsewhere()];
  open('f');deckArriving();
  r.f_back=[source,armed];

  /* ...no file chosen, or the permission lapsed: only its own Save can
     write it, and the readout says so rather than "saving" */
  reset();saveTarget='file';
  pres=deck('g',7);source='draft';editedDecks.g=1;
  DR.g=JSON.stringify(pres);
  deckLeaving();open('other','saved');
  fire(1500);await settle();
  r.f_wait=[fileOwed.g,owedElsewhere()];
  /* ...and with autosave off nothing is written, and it waits too */
  reset();saveTarget='file';autosaveOn=false;
  pres=deck('k',7);source='draft';editedDecks.k=1;
  DR.k=JSON.stringify(pres);fileHandles.k=handle('k.junoview.html');
  deckLeaving();open('other','saved');
  r.f_off=[T.length,owedElsewhere().wait];

  /* 4. kept in this browser: its draft is its home, nothing is owed, but
     the countdown was its and stops */
  reset();saveTarget='browser';
  pres=deck('b',7);source='draft';editedDecks.b=1;
  DR.b=JSON.stringify(pres);
  deckLeaving();
  r.browser=[cancelled,Object.keys(cpsColOwed),Object.keys(fileOwed)];

  /* 5. deleted (its draft with it): nothing to owe */
  reset();saveTarget='project';
  pres=deck('gone',7);source='draft';editedDecks.gone=1;
  deckLeaving();
  r.deleted=[Object.keys(cpsColOwed),T.length];

  /* 6. a save out when the switch came: it must not stamp the deck now
     on screen, and what it paid is in the list the next save reads */
  reset();saveTarget='project';
  var talk=deck('talk',7);pres=talk;source='draft';editedDecks.talk=1;
  var sig={deck:talk,gen:deckGen};
  var sent=[projectPres[1],deep(talk)];
  DR.talk=JSON.stringify(talk);
  deckLeaving();
  open('other','saved');
  projectSaved(sent,true,false,'talk',sig);
  r.race=[source,draftWrites,saveStamp,Object.keys(cpsColOwed),
    ('talk' in DR),
    xOf(projectPres.filter(function(p){return p.name==='talk';})[0])];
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


def test_a_deck_left_for_another_reaches_the_project_file(got):
    # its countdown stops, it is owed, and the write is asked for
    assert got["p_left"] == [1, ["talk"], [1500]]
    owed, where, own = got["p_owed"]
    assert owed == {"name": "talk", "where": "junoview_project.json",
                    "wait": False}
    # leaving the page asks; the deck on screen itself owes nothing
    assert where == "junoview_project.json"
    assert own == ""
    # written from its draft, with the other deck as the file has it; paid
    # (its draft gone) and the list the next save reads holds the edit
    assert got["p_written"] == [1, 7, 6, [], False, 7]
    assert got["p_after"] == [None, ""]


def test_a_deck_gone_back_to_takes_its_own_autosave_back(got):
    # armed again, soon; still owed, but not "elsewhere" -- it is on screen
    assert got["b_arrived"] == [[1500], ["talk"], None]
    # the ledger leaves the edited deck on screen to its own autosave
    assert got["b_ledger"] == [0]


def test_a_deck_left_reaches_its_own_file(got):
    assert got["f_left"] == [1, ["f"], []]
    owed, where = got["f_owed"]
    assert owed == {"name": "f", "where": "f.junoview.html", "wait": False}
    assert where == "f.junoview.html"
    text, still, file, after = got["f_written"]
    assert text.startswith("FILE f.junoview.html ")
    assert '"x":7' in text
    assert still == []
    assert file == "f.junoview.html"
    assert after is None
    # back on it: its browser copy is what the file holds -- saved
    assert got["f_back"] == ["saved", []]


def test_a_file_that_needs_a_click_says_so(got):
    state, owed = got["f_wait"]
    assert state == "wait"
    assert owed["name"] == "g" and owed["wait"] is True
    # autosave off: no write asked for, and it waits for Save
    assert got["f_off"] == [0, True]


def test_a_browser_kept_deck_owes_nothing_but_its_countdown_stops(got):
    assert got["browser"] == [1, [], []]


def test_a_deleted_deck_owes_nothing(got):
    assert got["deleted"] == [[], 0]


def test_a_save_out_at_the_switch_stamps_only_its_own_deck(got):
    """On HEAD the late answer marked the deck now on screen a draft
    (it read "unsaved" for good, and leaving asked), wrote a draft of it,
    and -- keeping the old list -- let the next save write the old slide
    back into the file."""
    src, draft_writes, stamp, owed, has_draft, x = got["race"]
    assert src == "saved"
    assert draft_writes == 0
    assert stamp is None
    assert owed == []
    assert has_draft is False
    assert x == 7


def test_every_door_to_another_deck_settles_the_one_left():
    js = assets.deck_js()
    for fn, to in (("loadPresentation", "name"),
                   ("loadPresentationObj", "np&&np.name")):
        body = lift_fn(js, fn)
        leaving = f"deckLeaving({to});"
        assert leaving in body
        assert "deckArriving();" in body
        # the deck left is settled before the next one replaces it
        assert body.index(leaving) < body.index("pres=")
    for fn in ("newBlankPresentation", "newCustomView", "newPoster"):
        body = lift_fn(js, fn)
        assert body.index("deckLeaving();") < body.index("    pres=")


def test_closing_a_deck_asks_about_that_deck():
    js = assets.deck_js()
    assert "    var w=deckUnsavedWhere();" in lift_fn(js, "closeGuard")
    assert "    if(!unsavedWhere()&&!narrHolding()) return;" in js


def test_a_file_write_out_at_the_switch_keeps_to_its_deck():
    """saveToFile's pick-rename branch re-rendered the text whenever the
    deck's name differed -- after a switch, that was the other deck's
    text going into this deck's file. And the folder's file was named
    from the deck on screen when permission came back."""
    js = assets.deck_js()
    save = lift_fn(js, "saveToFile")
    assert "if(savedSig.deck===pres&&pres.name!==savedName){" in save
    assert "if(here()){fileWaits='perm';status();}" in save
    assert "else if(here()){source='draft';scheduleDraftWrite();}" in save
    ff = lift_fn(js, "folderFile")
    assert "var fn=deckFileName(nm);" in ff
    assert ff.index("var fn=deckFileName(nm);") < ff.index("permOK(")
    assert "bindFileOf(nm,h);" in ff


def test_the_readout_names_the_deck_owed_and_where():
    js = assets.deck_js()
    st = lift_fn(js, "statusSay")
    assert "var owed=(typeof owedElsewhere==='function')?owedElsewhere():null;" \
        in st
    assert "el.title='“'+owed.name+'” is not saved in '+owed.where" \
        in st
    assert "+(owed.wait?'. Open it and press Save'" in st
