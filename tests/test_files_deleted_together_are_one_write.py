"""Files deleted together leave the project's file together, and the copy
of a file kept in a folder follows the file.

The server refuses a write that carries an old revision. A project deleted
with its files, or a file renamed while an autosave is out, must not send
writes that refuse each other: they wait for the one that is out, and what
is asked for meanwhile goes together in the next.

A file made in the app and kept in a folder still has the copy first written
beside the notebooks, which is what another browser shows. It follows each
save, and one that was changed somewhere else is left alone.

This runs the shipped functions, lifted out of the assembled editor, against
a stand-in for the server that refuses an old revision as the real one does.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn

FNS = ("saveProject", "projectWrite", "projWriting", "projectApply", "projBare",
       "projCopyOf", "projAdds", "savedDeck", "textSum", "shallowDeck")
STUBS = """
var APP={mode:'app'},projectRev=1,projSaving=null,projAsks=null,deckGen=1,
  embLoaded=true,failed=0,met=[],META={},window={},carried=[];
function deckMeta(n){return META[n]||{};}
function deckMetaSet(n,p){META[n]=Object.assign(META[n]||{},p);}
function deep(o){return JSON.parse(JSON.stringify(o));}
function normPres(p){return p;}
function embedAssets(l){
  carried.push(l.map(function(p){return p.name;}).join(''));return l;}
function embNoteHeld(){}
function projLanded(){}
function projFailed(){failed++;}
function projMeet(d,l){met.push(l.length);projectPres=l.slice();}
"""
DELETES = """
var FILE={rev:1,names:'abcdef'.split('')},codes=[];
function list(ns){return ns.map(function(n){return {name:n};});}
var projectPres=list(FILE.names);
APP.api=function(u,b){
  var ns=b.presentations.map(function(p){return p.name;}),rev=b.rev;
  return new Promise(function(ok,no){setTimeout(function(){
    if(rev!==FILE.rev){codes.push(409);
      no({status:409,data:{rev:FILE.rev,changed:{},
        presentations:list(FILE.names)}});return;}
    codes.push(200);FILE={rev:FILE.rev+1,names:ns};ok({rev:FILE.rev});},5);});
};
function drop(n){projectPres=projectPres.filter(function(p){
  return p.name!==n;});return saveProject({drop:n});}
async function run(){
  var out={};
  await Promise.all(['a','b','c'].map(drop));
  out.together=[FILE.names.join(''),codes.splice(0),failed];
  /* one is out: the two asked for meanwhile are one write after it */
  var first=drop('d');
  await Promise.resolve();await Promise.resolve();
  projectPres[0].name='E';
  await Promise.all([first,saveProject({from:'e',to:'E'}),drop('f')]);
  out.after=[FILE.names.join(''),codes.splice(0),failed];
  /* another window wrote: its file stays and both changes are made */
  FILE={rev:FILE.rev+1,names:['E','g','h','new']};
  projectPres=list(['E','g','h']);
  await Promise.all([drop('g'),drop('h')]);
  out.other=[FILE.names.join(' '),codes.splice(0),failed,
    projectPres.map(function(p){return p.name;}).join(' '),projSaving];
  console.log(JSON.stringify(out));
}
run();
"""


COPY = """
var FILE={rev:1,pres:[]},codes=[],projectPres=[];
APP.api=function(u,b){
  return new Promise(function(ok,no){setTimeout(function(){
    if(b.rev!==FILE.rev){codes.push(409);
      no({status:409,data:{rev:FILE.rev,changed:{},
        presentations:deep(FILE.pres)}});return;}
    codes.push(200);FILE={rev:FILE.rev+1,pres:deep(b.presentations)};
    ok({rev:FILE.rev});},5);});
};
function deck(n,words){return {name:n,slides:[{text:words}]};}
function said(n){return FILE.pres.filter(function(p){return p.name===n;})[0]
  .slides[0].text;}
function rest(){return new Promise(function(y){setTimeout(y,40);});}
async function save(words){projCopyOf(deck('Talk',words));await rest();
  return [said('Talk'),codes.splice(0).join(' ')];}
async function run(){
  var out={};
  FILE.pres=[deck('Talk',''),deck('Side','side')];
  projectPres=deep(FILE.pres);
  /* the copy made with the file, then each save, words taken out too */
  out.first=await save('One two');
  out.less=await save('One');
  out.same=await save('One');
  out.carried=carried.splice(0);
  /* another window saved another file: nothing of either is lost */
  FILE.pres[1].slides[0].text='side, longer';FILE.rev++;
  out.met=(await save('One more')).concat(said('Side'));
  /* the copy itself changed in another browser: it stays as it is */
  FILE.pres[0].slides[0].text='Theirs';FILE.rev++;
  out.theirs=await save('Mine');
  out.still=await save('Mine again');
  /* a file this list does not have is not put there */
  projCopyOf(deck('Other','x'));await rest();
  out.names=FILE.pres.map(function(p){return p.name;}).join(' ');
  console.log(JSON.stringify(out));
}
run();
"""


def _run(tmp_path: Path, script: str) -> dict:
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    src = assets.deck_js()
    f = tmp_path / "run.js"
    f.write_text("\n".join([STUBS] + [lift_fn(src, n) for n in FNS]
                           + [script]), encoding="utf-8")
    cmd, env = eng
    r = subprocess.run([*cmd, str(f)], capture_output=True, text=True,
                       encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("{")][-1])


def test_a_projects_files_go_in_one_write(tmp_path: Path):
    got = _run(tmp_path, DELETES)
    assert got["together"] == ["def", [200], 0]
    assert got["after"] == ["E", [200, 200], 0]
    assert got["other"] == ["E new", [409, 200], 0, "E new", None]


def test_the_copy_beside_the_notebooks_follows_the_file(tmp_path: Path):
    got = _run(tmp_path, COPY)
    assert got["first"] == ["One two", "200"]
    assert got["less"] == ["One", "200"]
    assert got["same"] == ["One", ""]
    # a write for one file carries that file's figures, and no other's
    assert set(got["carried"]) == {"Talk"}
    assert got["met"] == ["One more", "409 200", "side, longer"]
    assert got["theirs"][0] == "Theirs"
    assert got["still"] == ["Theirs", ""]
    assert got["names"] == "Talk Side"
