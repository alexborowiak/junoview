"""The browser is asked to keep what Junoview keeps in it.

A deck kept "in this browser" has no other copy, yet unasked a browser may
clear a site's storage when space runs short, and Safari clears a site not
visited for a week. The draft store's first write in a page asks
navigator.storage.persist(); the Save button's tip says when the browser
would not agree.

These run the shipped keepStorage under the suite's JS engine.
"""

from __future__ import annotations

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets


def _run(body: str):
    if js_engine() is None:
        pytest.skip("no JS engine")
    from test_collections import _node
    src = assets.deck_js()
    return _node("var storeKept=null,storeAsked=false;\n"
                 + lift_fn(src, "keepStorage") + "\n" + body)


SCENARIO = """
var asked=0,tips=0,got={};
function renderSaveBtn(){tips++;}
/* Node has a navigator of its own, read-only to plain assignment */
function setNav(v){Object.defineProperty(globalThis,'navigator',
  {value:v,configurable:true,writable:true});}
function nav(persisted,answer){
  asked=0;
  setNav({storage:{
    persisted:function(){return Promise.resolve(persisted);},
    persist:function(){asked++;return Promise.resolve(answer);}}});
  storeKept=null;storeAsked=false;
}
(async function(){
  /* not kept yet: asked once, however many writes follow */
  nav(false,true);keepStorage();keepStorage();
  await new Promise(function(r){setTimeout(r,0);});
  got.granted=[asked,storeKept,tips];
  /* already kept: not asked again */
  nav(true,false);keepStorage();
  await new Promise(function(r){setTimeout(r,0);});
  got.already=[asked,storeKept];
  /* the browser says no: the tip is told */
  nav(false,false);tips=0;keepStorage();
  await new Promise(function(r){setTimeout(r,0);});
  got.refused=[asked,storeKept,tips];
  /* no way to ask (an old browser): nothing happens, nothing throws */
  setNav({});storeKept=null;storeAsked=false;keepStorage();
  got.none=storeKept;
  console.log(JSON.stringify(got));
})();
"""


def test_the_first_write_asks_the_browser_to_keep_storage_once():
    got = _run(SCENARIO)
    assert got["granted"] == [1, True, 1]
    assert got["already"] == [0, True]
    assert got["refused"] == [1, False, 1]
    assert got["none"] is None


def test_the_draft_store_asks_and_the_save_tip_says_no():
    src = assets.deck_js()
    put = lift_fn(src, "idbPut")
    assert "if(store==='drafts') keepStorage();" in put
    tip = lift_fn(src, "renderSaveBtn")
    assert "storeKept===false" in tip
    assert "The browser may clear it when it runs out of '" in tip


# ---- A lapsed folder grant is said out loud ------------------------------

PERM = """
var toasts=[],clicked=0;
function toastUndo(msg,label,fn,ms){toasts.push([msg,label,ms]);fn();}
function $(q){return q==='#dc-save'?{click:function(){clicked++;}}:null;}
var fileHandle=null,fileName='',deckDirName='Talks';
permSay();permSay();
var once=toasts.length;
permSaid=false;fileHandle={};fileName='Group talk.junoview.html';permSay();
console.log(JSON.stringify({once:once,toasts:toasts,clicked:clicked}));
"""


def test_a_lapsed_grant_is_said_once_with_an_allow_that_presses_save():
    if js_engine() is None:
        pytest.skip("no JS engine")
    from test_collections import _node
    src = assets.deck_js()
    got = _node("var permSaid=false;\n" + lift_fn(src, "permSay") + PERM)
    assert got["once"] == 1
    assert got["toasts"][0] == [
        "Autosave is waiting: this browser needs your OK before Junoview "
        "writes into Talks again", "Allow", 20000]
    assert "Group talk.junoview.html" in got["toasts"][1][0]
    assert got["clicked"] == 2


def test_only_an_autosave_that_stands_down_says_it():
    save = lift_fn(assets.deck_js(), "saveToFile")
    assert "            if(silent) permSay();" in save
    assert "if(here()&&silent) permSay();" in save
