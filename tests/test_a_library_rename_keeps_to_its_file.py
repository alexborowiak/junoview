"""Renaming a deck from the library keeps to that deck's file.

The library renames any deck (renamePresByName), so fileRename must read the
file name and new name from the deck being renamed, not the deck on screen.
Otherwise renaming "talk" with "other" on screen moves talk's file onto
other.junoview.html, over other's own copy, and the two decks then save into
one file.

These run the shipped fileRename (and the folder routine it writes through)
against a fake folder, with the editor around it stubbed.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn

FNS = ("fileRename", "fileStem", "deckFileName", "deviceSafe", "folderFile",
       "deckFileFree", "bindFileOf")

PRELUDE = """
var LS={},meta={},bound=[],saved=0;
var HKEY='h',HKEYD='h::',HNKEY='hn';
function lsGet(k){return k in LS?LS[k]:null;}
function lsSet(k,v){LS[k]=v;return true;}
function lsDel(k){delete LS[k];}
function idbPut(){return Promise.resolve();}
function idbDel(){return Promise.resolve();}
function deckMetaAll(){return meta;}
function deckMetaSet(n,p){meta[n]=Object.assign(meta[n]||{},p);}
function renderTargetBtn(){}
function renderSaveBtn(){}
function status(){}
function toast(){}
function permOK(){return Promise.resolve(true);}
function permAsk(){return Promise.resolve(true);}
function bindFile(n,h){bound.push([n,h?h.name:null]);
  fileFor=n;fileHandles[n]=h;fileHandle=h;fileName=h?h.name:'';}
function saveToFile(){saved++;return Promise.resolve(true);}
var DECKS={};
function presentationByName(n){return DECKS[n]||null;}
function junoviewFileHtml(d,fn){return 'FILE '+d.name;}
function hfLoad(){return Promise.resolve(null);}
/* what another computer has put in a file since: kept, and then written */
var histOps=Promise.resolve(),theirs=null,kept=[],onRead=null;
function fileTheirs(n,h){if(onRead) onRead();return Promise.resolve(theirs);}
function fileElsewhere(n,h){
  if(theirs) kept.push([n,h.name,h.name in h.dir.files]);
  return Promise.resolve(true);}
function fileCameTake(){return Promise.resolve(null);}
function Dir(){this.files={};}
function fh(d,n){return {name:n,dir:d,
  isSameEntry:function(o){return Promise.resolve(!!o&&o.dir===d
    &&o.name===this.name);},
  getFile:function(){return Promise.resolve({size:d.files[this.name].length});},
  createWritable:function(){var h=this;return Promise.resolve({
    write:function(t){d.files[h.name]=t;},
    close:function(){return Promise.resolve();}});},
  move:function(nn){d.files[nn]=d.files[this.name];
    delete d.files[this.name];this.name=nn;return Promise.resolve();}};}
Dir.prototype.getFileHandle=function(n,o){
  if(!n) return Promise.reject(new TypeError('Name is not allowed.'));
  if(!(n in this.files)){
    if(!(o&&o.create)) return Promise.reject(new Error('NotFoundError'));
    this.files[n]='';
  }
  return Promise.resolve(fh(this,n));};
Dir.prototype.removeEntry=function(n){delete this.files[n];
  return Promise.resolve();};
var pres,fileFor,fileHandles,fileHandle,fileName,deckDir,saveTarget,
  fileWaits;
"""

SCENARIO = """
async function setup(otherHasFile){
  deckDir=new Dir();LS={};meta={};bound=[];saved=0;
  deckDir.files['talk.junoview.html']='FILE talk';
  var ht=await deckDir.getFileHandle('talk.junoview.html');
  fileHandles={talk:ht};
  pres={name:'other',slides:[]};saveTarget='file';fileWaits='';
  fileFor='other';fileHandle=null;fileName='';
  if(otherHasFile){
    deckDir.files['other.junoview.html']='FILE other';
    fileHandle=fileHandles.other=
      await deckDir.getFileHandle('other.junoview.html');
    fileName='other.junoview.html';
  }
  LS[HNKEY]=otherHasFile?'other':'talk';
  DECKS={'talk two':{name:'talk two',slides:[]}};
}
(async function(){
  var r={};
  /* 1. both in the folder, other on screen: talk's file is renamed,
     other's is not touched */
  await setup(true);
  r.both=[await fileRename('talk','talk two'),deckDir.files,
    fileHandles['talk two']&&fileHandles['talk two'].name,
    fileFor,fileName,fileHandle&&fileHandle.name,LS[HNKEY],fileWaits,
    meta['talk two']&&meta['talk two'].file,bound,saved];
  /* 2. other not saved yet: talk's file is still talk's */
  await setup(false);
  r.alone=[await fileRename('talk','talk two'),deckDir.files,
    fileName,LS[HNKEY]];
  /* 3. a file picked elsewhere (no folder): moved to its own new name */
  await setup(true);deckDir=null;
  var dir=fileHandles.talk.dir;
  r.picked=[await fileRename('talk','talk two'),dir.files,fileName,
    meta['talk two']&&meta['talk two'].file];
  /* 4. ...where the browser cannot move it: let go, and the deck on
     screen keeps its own file, its readout and the binding the next
     visit reopens */
  await setup(true);deckDir=null;fileHandles.talk.move=undefined;
  r.letgo=[await fileRename('talk','talk two'),fileHandles['talk two'],
    fileHandle&&fileHandle.name,fileName,fileWaits,LS[HNKEY]];
  /* 5. the deck on screen renamed: its own path, as before -- the new
     file written by its own save, the old one dropped */
  await setup(true);
  pres={name:'talk two',slides:[]};fileFor='talk';
  fileHandle=fileHandles.talk;fileName='talk.junoview.html';
  LS[HNKEY]='talk';
  r.mine=[await fileRename('talk','talk two'),bound,saved,
    ('talk.junoview.html' in deckDir.files),LS[HNKEY]];
  /* 6. a name that makes another deck's file name, and one whose file is
     in the folder already though no deck here wrote it */
  await setup(true);
  deckDir.files['notes.junoview.html']='SOMETHING ELSE';
  r.free=[];
  for(var n of ['Talk','other?','notes','new','talk'])
    r.free.push(await deckFileFree(deckDir,n,deckFileName(n)));
  /* 7. a rename that makes the same file name leaves the file be */
  await setup(true);
  r.same=[await fileRename('talk','Talk'),deckDir.files,
    fileHandles.Talk.name];
  /* 8. the old file was changed elsewhere: that copy is kept while the
     file is still there, of a file on screen and of one that is not */
  theirs={d:1};
  await setup(true);await fileRename('talk','talk two');
  await setup(true);
  pres={name:'talk two',slides:[]};fileFor='talk';
  fileHandle=fileHandles.talk;fileName='talk.junoview.html';
  await fileRename('talk','talk two');
  r.theirs=[kept,'talk.junoview.html' in deckDir.files];
  /* 9. another file is opened while the old one is being read: the
     renamed one is written by its name, not by a save of the one on
     screen, which keeps its own file */
  kept=[];
  await setup(true);
  pres={name:'talk two',slides:[]};fileFor='talk';
  fileHandle=fileHandles.talk;fileName='talk.junoview.html';
  var was=fileHandles.talk,held=[];
  onRead=function(){
    held.push(!!was.__jvMoving);
    pres={name:'other',slides:[]};fileFor='other';
    fileHandle=fileHandles.other;fileName='other.junoview.html';};
  var ok=await fileRename('talk','talk two');onRead=null;
  await Promise.resolve();held.push(!!was.__jvMoving);
  r.left=[ok,deckDir.files,saved,[fileFor,fileName,fileHandle.name],
    fileHandles['talk two'].name,kept.length,held];
  console.log(JSON.stringify(r));
})().catch(function(e){console.log(JSON.stringify({err:String(e)}));});
"""


@pytest.fixture(scope="module")
def got():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    src = assets.deck_js()
    body = "\n".join([PRELUDE] + [lift_fn(src, f) for f in FNS]
                     + [SCENARIO])
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    out = json.loads([ln for ln in r.stdout.splitlines()
                      if ln.startswith("{")][-1])
    assert "err" not in out, out
    return out


def test_a_deck_renamed_off_screen_keeps_its_own_file(got):
    ok, files, handle, ffor, fname, fhandle, last, waits, meta, bound, \
        saved = got["both"]
    assert ok is True
    # its own new file, from itself; other's file as it was
    assert files == {"other.junoview.html": "FILE other",
                     "talk two.junoview.html": "FILE talk two"}
    assert handle == "talk two.junoview.html"
    assert meta == "talk two.junoview.html"
    # the deck on screen's file state is its own still
    assert [ffor, fname, fhandle, last, waits] == [
        "other", "other.junoview.html", "other.junoview.html", "other", ""]
    # ...and nothing bound or saved the deck on screen in its place
    assert bound == [] and saved == 0


def test_the_on_screen_deck_with_no_file_takes_none_of_it(got):
    ok, files, fname, last = got["alone"]
    assert ok is True
    assert files == {"talk two.junoview.html": "FILE talk two"}
    assert fname == ""
    # the binding the next visit reopens was talk's: it follows the name
    assert last == "talk two"


def test_a_picked_file_moves_to_its_own_new_name(got):
    ok, files, fname, meta = got["picked"]
    assert ok is True
    assert "talk two.junoview.html" in files
    assert "talk.junoview.html" not in files
    assert files["other.junoview.html"] == "FILE other"
    assert fname == "other.junoview.html"
    assert meta == "talk two.junoview.html"


def test_a_file_let_go_lets_go_of_that_deck_only(got):
    ok, handle, fhandle, fname, waits, last = got["letgo"]
    assert ok is False
    assert handle is None
    assert [fhandle, fname, waits, last] == [
        "other.junoview.html", "other.junoview.html", "", "other"]


def test_the_deck_on_screen_renames_as_before(got):
    ok, bound, saved, old_there, last = got["mine"]
    assert ok is True
    assert bound == [["talk two", None]]
    assert saved == 1
    assert old_there is False
    assert last == "talk two"


def test_two_names_never_share_one_file(got):
    # ("other?" makes "other-", a file of its own)
    assert got["free"] == [
        "Talk 2.junoview.html", "other-.junoview.html",
        "notes 2.junoview.html", "new.junoview.html",
        "talk.junoview.html"]


def test_what_another_computer_wrote_is_kept_before_the_old_file_goes(got):
    kept, old_there = got["theirs"]
    # both times while the old file was still in the folder
    assert kept == [["talk two", "talk.junoview.html", True]] * 2
    assert old_there is False


def test_a_rename_to_the_same_file_name_keeps_the_file(got):
    done, files, name = got["same"]
    assert done is False
    assert files["talk.junoview.html"] == "FILE talk"
    assert name == "talk.junoview.html"


def test_a_file_opened_during_a_rename_does_not_stand_in_for_it(got):
    ok, files, saved, on_screen, now, kept, held = got["left"]
    assert ok is True
    # the words are in the new file before the old one goes
    assert files == {"other.junoview.html": "FILE other",
                     "talk two.junoview.html": "FILE talk two"}
    assert saved == 0
    assert on_screen == ["other"] + ["other.junoview.html"] * 2
    assert now == "talk two.junoview.html"
    assert kept == 1
    # other saves wait while it lasts, and only then
    assert held == [True, False]
