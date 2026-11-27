"""The project save does not freeze the page.

About 20 s after an edit, the self-contained project save used to be one
long task: every owed deck's copies embedded, the whole body stringified,
fetch() encoding the string.

The idle consolidation embeds each owed deck in a task of its own
(consolidateSliced) and turns the body into bytes a piece at a time
(projSendSliced, deckJsonJobs), handing fetch() the finished Blob. Driven
live on a 1.2 MB save: no task over 50 ms, and the file it writes holds the
same copies for every deck.

These run the three, lifted out of the assembled editor: the body is the
same JSON as JSON.stringify gives, and the decks embedded are the ones a
single pass would embed, one per task.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn


def _run(body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("{")][-1])


PRELUDE = """
var I=[],sent=[],projectRev=7;
var requestIdleCallback=function(f){I.push(f);};
var APP={api:function(u,b){sent.push(b);return Promise.resolve({rev:8});}};
function drain(){var n=0;while(I.length&&n<1000){I.shift()();n++;}return n;}
"""


def test_the_body_in_pieces_is_the_json_of_the_whole():
    deck = assets.deck_js()
    out = _run("\n".join([PRELUDE] + [lift_fn(deck, f) for f in (
        "idleSoon", "deckJsonJobs", "projSendSliced")] + [r"""
var big='<img src="data:image/png;base64,'+'A'.repeat(200000)+'">';
var list=[
  {name:'lean',slides:[{layout:'blank',annots:[{k:'text',text:'a "q" \\ é ☃'}]}]},
  {name:'talk',slides:[{layout:'blank'}],page:'a0p',
   emb:{'nb::1':{title:'Fig 1',kind:'figure',html:big,code:'<pre>x</pre>'},
        'nb::2':{title:'',kind:'',html:'<p>two</p>'},
        'nb::gone':undefined},
   media:{'v1':{src:'data:video/mp4;base64,AAAA',type:'video/mp4'}}},
  {name:'empty',slides:[],emb:{}},
  {emb:{'x::1':{html:'<i>only</i>'}}},
  {name:'skip',slides:[],fn:function(){},u:undefined,emb:{'a':{html:'b'}}}
];
(async function(){
  var p=projSendSliced(list);
  var tasks=drain();
  await p;
  var blob=sent[0];
  var text=await blob.text();
  var a=JSON.parse(text);
  var b=JSON.parse(JSON.stringify({presentations:list,rev:projectRev}));
  console.log(JSON.stringify({same:JSON.stringify(a)===JSON.stringify(b)
      ||JSON.stringify(sortKeys(a))===JSON.stringify(sortKeys(b)),
    type:blob.type,bytes:blob.size,tasks:tasks,isBlob:blob instanceof Blob}));
})();
function sortKeys(v){
  if(Array.isArray(v)) return v.map(sortKeys);
  if(v&&typeof v==='object'){var o={};Object.keys(v).sort().forEach(
    function(k){o[k]=sortKeys(v[k]);});return o;}
  return v;
}
"""]))
    assert out["same"] is True
    assert out["isBlob"] is True and out["type"] == "application/json"
    assert out["bytes"] > 200000


def test_each_owed_deck_is_embedded_in_a_task_of_its_own():
    deck = assets.deck_js()
    out = _run("\n".join([PRELUDE] + [lift_fn(deck, f) for f in (
        "idleSoon", "consolidateSliced")] + ["""
var embedded=[],owes={a:1,c:1},refresh=null;
function shallowDeck(p){return Object.assign({},p);}
function embNeedsSend(p){return !!owes[p.name];}
function embedAssets(list){list.forEach(function(p){
  embedded.push(p.name);p.emb={};delete owes[p.name];
  /* embedding one deck can make another owe its copies */
  if(refresh&&p.name===refresh[0]){owes[refresh[1]]=1;refresh=null;}});}
(async function(){
  var r={};
  var merged=[{name:'a'},{name:'b'},{name:'c'}];
  var p=consolidateSliced(merged);
  r.first=embedded.slice();       /* the first, now; the rest at idle */
  var tasks=0;while(I.length){I.shift()();tasks++;}
  var got=await p;
  r.order=embedded.slice();r.tasks=tasks;
  r.body=got.body.map(function(d){return [d.name,'emb' in d];});
  r.whole=got.whole.map(function(d){return d.name;});
  r.mergedUntouched=merged.every(function(d){return !('emb' in d);});
  /* a second pass: embedding a makes b owe; b is embedded too */
  embedded=[];owes={a:1};refresh=['a','b'];
  var q=consolidateSliced([{name:'a'},{name:'b'}]);
  while(I.length) I.shift()();
  var g2=await q;
  r.second=[embedded,g2.whole.map(function(d){return d.name;})];
  /* nothing owed: nothing embedded, nothing to write */
  embedded=[];owes={};
  var z=await consolidateSliced([{name:'a'}]);
  r.none=[embedded,z.whole.length];
  /* a deck that always owes: four passes at most */
  embedded=[];var calls=0;
  embNeedsSend=function(){return true;};
  var w=consolidateSliced([{name:'a'}]);
  while(I.length) I.shift()();
  var g3=await w;
  r.capped=g3.whole.length;
  console.log(JSON.stringify(r));
})();
"""]))
    assert out["first"] == ["a"]
    assert out["order"] == ["a", "c"]
    assert out["tasks"] >= 2
    assert out["body"] == [["a", True], ["b", False], ["c", True]]
    assert out["whole"] == ["a", "c"]
    assert out["mergedUntouched"] is True
    assert out["second"] == [["a", "b"], ["a", "b"]]
    assert out["none"] == [[], 0]
    assert out["capped"] == 1


def test_only_the_idle_consolidation_is_sliced():
    deck = assets.deck_js()
    save = lift_fn(deck, "saveToProject")
    assert "var sliced=!!(silent&&embed&&embEnsure());" in save
    assert "op=consolidateSliced(merged).then(function(b){" in save
    assert "return projSendSliced(body).then(landed).catch(refused);" in save
    # every other save sends as it did, in the same task
    assert ("op=APP.api('/api/save',{presentations:body,rev:projectRev})\n"
            "        .then(landed).catch(refused);") in save
    assert "if(!silent) body=embedAssets(whole=merged.map(shallowDeck)," \
        "{project:1});" in save
    app = assets.load("js/app.js")
    api = lift_fn(app, "api")
    assert "body instanceof Blob)\n          ?body:JSON.stringify(body)" in api
