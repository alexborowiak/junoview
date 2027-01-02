"""The version store's shipped functions, run under the suite's JS engine
over stand-ins for the two IndexedDB databases.

``run(body)`` lifts every function of the store and of the history that
goes through it out of the assembled editor and runs ``body`` after them.
What stands in:

* ``vsTx`` -- one transaction over the three stores of 'junoview-versions'
  -- is a copy of three maps, put back whole when the function it runs
  resolves and thrown away when it rejects (``FAIL_PUT`` makes the n-th
  put reject, as a full disk does). ``STAT`` counts what each transaction
  read and wrote.
* the older database ('junoview', store 'handles') is the map ``db``, as
  tests/test_history_travels_with_the_file.py has it; a value is kept as
  its JSON, so nothing read back is the object that was put.

Everything else is the code that ships.
"""

from __future__ import annotations

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

STORE = (
    "vsLong", "vsKey", "vsPicRe", "vsCut", "vsBytes", "vsStr", "vsFlat",
    "vsWeigh", "vsKindOf", "vsNameMake", "vsNameLen", "vsCanHash", "vsHash",
    "vsNameNow", "vsKnownMake", "vsKnownKey", "vsKnownGet", "vsKnownSet",
    "vsKnownStr", "vsKnownDrop", "vsPicsIn", "vsPicsOfStr", "vsNames",
    "vsLearn", "vsPack", "vsPackGone", "vsSame", "vsIs", "vsSeq",
    "vsIndexNorm", "vsIndex", "vsRec", "vsText", "vsNamed", "vsSweep",
    "vsPutOne", "vsAdd", "vsEdit", "vsRemove", "vsDropAll", "vsHold",
    "vsPutBack", "vsRenameAll",
    "vsPics", "vsMoveState", "vsEntCopy", "vsVerify", "vsOldDrop",
    "vsOldLists", "vsFreeId", "vsMoveOne", "vsMoveText", "vsMoveNew",
    "vsLocked", "vsTake", "vsTakenRefresh", "vsBreath", "vsMoveFail", "vsMoveSay",
    "vsOldAll", "vsOldCount", "vsCount", "vsMoveStep", "vsMoveNow",
    "vsMoveStop",
)
HISTORY = (
    "histRun", "histKeepers", "histEvict", "histIndexAt", "histPtrSave", "histSeed",
    "snapTake", "snapWrite", "histKept", "snapRead", "histDrop",
    "histPutBack", "histRename", "hfLean", "hfRaw", "hfNote", "hfSplits", "hfGoneBody",
    "hfGone", "hfGoneRe", "hfStandIn", "hfHas", "hfBuild", "hfFor",
    "hfHistory", "hfExtras", "hfLoad", "hfForget", "hfUnpack", "hfAdopt",
    "histWhere", "histWhereLine", "histSetName", "histLiveIs",
)
OTHER = ("hbShaK", "hbUtf8", "hbSha256")

PRELUDE = r"""
var SCOPE='t',HIST_KEEP=20,histOps=Promise.resolve();
var HF_BIG=8192,HF_NUL=String.fromCharCode(0);
var hfParts={},hfFiles={},hfWaiting={},hfGoneB64='';
var HB_SHA_K=null;
var VS_DB='junoview-versions',VS_OLD='dhist:';
var vsEncoder=null,vsDecoder=null;
var vsKnownTab=null,vsKnownNames=null,vsKnownT=null;
var vsMoveSt={},vsTaking={},histGone={};
var vsMove={on:false,stop:false,err:'',moved:0,manual:false,bad:{},
  list:null,note:null};
var vsMoveT=null;
function vsMoveSoon(){}
function vsKnownIdle(){}
var pres={name:'talk',slides:[]},seeded=0,deckGen=0,histHead=null,
  histBranch='',histClean=null,saveTarget='file',HIST='lean';
function fszHist(){return HIST;}
function histNoteWrite(){}
function ensureSids(){}
function normPres(p){return p;}
function histText(){return JSON.stringify(pres);}
/* ---- 'junoview-versions': three maps, one transaction at a time ---- */
var VDB={index:new Map(),versions:new Map(),pictures:new Map()};
var STAT={tx:0,read:0,wrote:0,puts:[],gets:[]},FAIL_PUT=0;
function vsSize(v){
  if(v instanceof Uint8Array) return v.length;
  return JSON.stringify(v===undefined?null:v).length;
}
function vsCopy(v){
  if(v===undefined) return undefined;
  if(v instanceof Uint8Array) return new Uint8Array(v);
  return JSON.parse(JSON.stringify(v));
}
function vsTx(mode,fn){
  var work={index:new Map(VDB.index),versions:new Map(VDB.versions),
    pictures:new Map(VDB.pictures)};
  STAT.tx++;
  function kk(k){return JSON.stringify(k);}
  function sorted(n){return Array.from(work[n].keys()).sort();}
  function rw(){if(mode!=='readwrite') throw new Error('read only');}
  var s={
    get:function(n,k){var v=work[n].get(kk(k));
      if(v!==undefined){STAT.read+=vsSize(v);STAT.gets.push(n);}
      return Promise.resolve(vsCopy(v));},
    has:function(n,k){return Promise.resolve(work[n].has(kk(k)));},
    put:function(n,k,v){
      try{rw();}catch(e){return Promise.reject(e);}
      if(FAIL_PUT&&--FAIL_PUT===0){
        var q=new Error('the disk is full');q.name='QuotaExceededError';
        return Promise.reject(q);
      }
      STAT.wrote+=vsSize(v);STAT.puts.push(n);
      work[n].set(kk(k),vsCopy(v));return Promise.resolve();},
    del:function(n,k){
      try{rw();}catch(e){return Promise.reject(e);}
      work[n].delete(kk(k));return Promise.resolve();},
    keys:function(n,K){
      var out=[];
      sorted(n).forEach(function(k){
        var a=JSON.parse(k);
        if(K===undefined) out.push(a);
        else if(a[0]===K) out.push(a[1]);
      });
      return Promise.resolve(out);},
    all:function(n){
      return Promise.resolve(sorted(n).map(function(k){
        return vsCopy(work[n].get(k));}));},
    wipe:function(n,K){
      try{rw();}catch(e){return Promise.reject(e);}
      sorted(n).forEach(function(k){
        if(JSON.parse(k)[0]===K) work[n].delete(k);});
      return Promise.resolve();}
  };
  var p;
  try{p=Promise.resolve(fn(s));}catch(e){p=Promise.reject(e);}
  return p.then(function(v){if(mode==='readwrite') VDB=work;return v;});
}
/* ---- 'junoview', store 'handles': the older form ---- */
var db=new Map();
function idbGet(k){return Promise.resolve(db.has(k)?JSON.parse(db.get(k)):undefined);}
function idbPut(k,v){db.set(k,JSON.stringify(v));return Promise.resolve();}
function idbDel(k){db.delete(k);return Promise.resolve();}
function vsOldKeys(){
  return Promise.resolve(Array.from(db.keys()).filter(function(k){
    return k.indexOf('dhist:')===0;}).sort());
}
function vsOldEnd(K,done){
  var ox=db.has('dhist:'+K)?JSON.parse(db.get('dhist:'+K)):null;
  if(Array.isArray(ox)&&ox.some(function(e){
    return e&&typeof e.id==='string'&&!done[e.id];}))
    return Promise.resolve(false);
  db.delete('dhist:'+K+':head');db.delete('dhist:'+K);
  return Promise.resolve(true);
}
/* a list and its versions as older builds stored them */
function oldStore(name,list,ptr){
  var K=vsKey(name);
  db.set('dhist:'+K,JSON.stringify(list.map(function(v){return v.e;})));
  list.forEach(function(v){
    db.set('dhist:'+K+':'+v.e.id,JSON.stringify(v.txt));});
  if(ptr) db.set('dhist:'+K+':head',JSON.stringify(ptr));
}
/* pictures that do not repeat: n base64 characters from a seed */
function b64(n,seed){
  var al='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  var out=[],x=seed>>>0||1,i;
  for(i=0;i<Math.min(n,4096);i++){
    x=(Math.imul(x,1103515245)+12345)>>>0;out.push(al.charAt(x>>>26));}
  var c=out.join(''),s='';
  while(s.length<n) s+=c;
  return s.slice(0,n);
}
function pic(n,seed,mime){
  var head='data:'+(mime||'image/png')+';base64,';
  return head+b64(n-head.length,seed);
}
function deck(titles,pics){
  return JSON.stringify({name:'talk',theme:'dark',slides:titles.map(
    function(t,i){var s={sid:'s'+i,layout:'blank',annots:[
      {k:'text',text:t}]};
      if(pics&&pics[i]) s.annots.push({k:'image',src:pics[i],x:10,y:20,
        w:30,h:40,crop:{l:1}});
      return s;}),pad:''});
}
function names(map){return Array.from(map.keys()).sort();}
var tick=function(){return new Promise(function(r){setTimeout(r,0);});};
function done(out){console.log(JSON.stringify(out));}
"""


def source() -> str:
    src = assets.deck_js()
    return PRELUDE + "\n".join(
        lift_fn(src, n) for n in STORE + HISTORY + OTHER)


def run(body: str, timeout: int = 180):
    """Run ``body`` after the store; its last JSON line, as an object."""
    if js_engine() is None:
        pytest.skip("no JS engine")
    import json
    import subprocess
    import tempfile
    from pathlib import Path
    cmd, env = js_engine()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(source() + "\n(async function(){\n" + body
                     + "\n})().catch(function(e){console.error("
                     "String(e&&e.stack||e));process.exit(1);});\n",
                     encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=timeout)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln[:1] in "[{"][-1])
