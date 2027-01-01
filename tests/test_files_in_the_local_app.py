"""The local app's files: what a save writes, what is said when one fails,
and what the server answers. The editor's own functions are run, lifted out
of the assembled script."""

from __future__ import annotations

import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn, lift_var, read_js, store_js
from junoview.server.routes import _in_words, _make_handler
from junoview.server.state import _AppState
from test_collections import _node

js_only = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


@js_only
def test_a_notebooks_own_decks_are_not_copied_into_the_project_file():
    js = assets.deck_js()
    out = _node("\n".join([
        "var APP={mode:'app'},pres={name:'open'};",
        "var projectPres=[{name:'talk'},{name:'open',old:1}];",
        "var nbPres=[{name:'talk',origin:'nb'},{name:'plan',origin:'nb'}];",
        "function deep(o){return JSON.parse(JSON.stringify(o));}",
        "function deckFresh(){return false;}",
        "function cpsColsInto(l){return l;}",
        *(lift_fn(js, f) for f in (
            "savedRawByName", "savedNameList", "nbAdopt",
            "mergedPresentations")),
        """
var r={};
r.written=mergedPresentations();
r.listed=savedNameList();
/* moved or renamed from a list, one is the project's, by the name shown */
nbAdopt('talk (nb)');nbAdopt('plan');nbAdopt('nothing');
r.after=mergedPresentations();
r.left=nbPres.length;
console.log(JSON.stringify(r));
"""]))
    assert out["written"] == [{"name": "talk"}, {"name": "open"}]
    assert out["listed"] == ["talk", "open", "talk (nb)", "plan"]
    assert out["after"] == [{"name": "talk"}, {"name": "talk (nb)"},
                            {"name": "plan"}, {"name": "open"}]
    assert out["left"] == 0


@js_only
def test_a_project_save_that_fails_says_why_and_is_asked_for_again():
    js = assets.deck_js()
    out = _node("\n".join([
        "var said=[],timers=[],drawn=0,again=0;",
        "function toast(m){said.push(m);}",
        "function status(){drawn++;}",
        "setTimeout=function(f,ms){timers.push([f,ms]);return timers.length;};",
        "clearTimeout=function(i){if(i) timers[i-1]=null;};",
        lift_var(js, "projWhy"), "var projAgainT=null;",
        lift_fn(js, "projLanded"), lift_fn(js, "projFailed"),
        """
var r={};
function go(){again++;}
projFailed(new TypeError('Failed to fetch'),true,go);
projFailed(new TypeError('Failed to fetch'),true,go);
r.once=said.slice();r.waits=timers.filter(Boolean).map(function(t){
  return t[1];});
timers.filter(Boolean)[0][0]();r.again=again;
projFailed({status:400,message:'x.json cannot be written: No space'},false,go);
r.asked=said[said.length-1];
projLanded();r.why=projWhy;
var n=timers.length;
projFailed({status:403},true,go);r.restarted=[projWhy,timers.length-n];
console.log(JSON.stringify(r));
"""]))
    assert len(out["once"]) == 1 and "not running" in out["once"][0]
    assert out["waits"] == [15000] and out["again"] == 1
    assert out["asked"] == \
        "Not saved. x.json cannot be written: No space"
    assert out["why"] == ""
    # nothing this page sends will be taken: it does not go on asking
    assert "started again" in out["restarted"][0]
    assert out["restarted"][1] == 0


@js_only
def test_a_presentation_changed_in_two_windows_is_kept_twice():
    js = assets.deck_js()
    out = _node("\n".join([
        store_js(), read_js(), "var projSeen={};pres={name:'talk',notes:'mine'};",
        *(lift_fn(js, f) for f in (
            "deckSaveSig", "savedDeck", "projNew", "projSame", "projClash")),
        """
var theirs={name:'talk',notes:'theirs',emb:{r:{html:'x'}}};
function ask(at,rev,t){
  return projClash({changed:{talk:at},presentations:[{name:'b'},t||theirs]},
    'talk',rev,pres);}
var r=[ask(3,2),ask(2,2),ask(3,2,{name:'talk',notes:'mine'}),
  projClash({presentations:[theirs]},'talk',0,pres)];
projSeen.talk=3;r.push(ask(3,2));projSeen={};
/* the same words round another picture is another version; one this window
   has just updated is not */
function fig(h){return {name:'talk',slides:[{annots:[{k:'cell',ref:'nb::a'}]}],
  emb:{'nb::a':{title:'',kind:'',html:h,code:''}}};}
pres=normPres(fig('<i>ONE</i>'));
r.push(ask(3,2,fig('<i>ONE</i>')),!!ask(3,2,fig('<i>TWO</i>')));
embStore('nb::a',{html:'<i>TWO</i>'});r.push(ask(3,2,fig('<i>ONE</i>')));
console.log(JSON.stringify(r));
"""]))
    # changed by both: kept, with its figures' copies; not when this
    # window had seen the change, or the two say the same
    assert out == [{"name": "talk", "notes": "theirs",
                    "emb": {"r": {"html": "x"}}}, None, None, None, None,
                   None, True, None]


@js_only
def test_each_version_kept_from_another_window_has_its_own_name():
    js = assets.deck_js()
    out = _node("\n".join([
        store_js(), read_js(),
        "function loadDraft(n){return DRAFTS[n]||null;}",
        "var DRAFTS={};pres={name:'talk'};",
        *(lift_fn(js, f) for f in (
            "deckSaveSig", "savedDeck", "projSame", "projAdds",
            "projKeep")),
        """
var list=[{name:'talk',s:[]}];
function v(name,t,emb){return {name:name,s:[].concat(t),emb:emb};}
var said=[v('talk','one'),v('talk','two'),v('talk','one',{r:1}),
  /* a change to a kept copy is kept beside it, under the first name */
  v('talk (other window 2)','three'),
  /* two with more words typed, or one thing more */
  v('talk','two and more'),v('talk',['two and more','four']),
  v('talk','two')].map(function(t){return projKeep(list,t);});
/* a name in use here is not taken: a draft, or a file of this window's */
DRAFTS['talk (other window 5)']={};
projectPres=[{name:'talk (other window 6)'}];
said.push(projKeep(list,v('talk','five')));
DRAFTS['talk (other window)']={};
said.push(projKeep(list,v('talk','one more')));
console.log(JSON.stringify([said.map(function(n){
  return n.replace('talk (other window','').replace(')','').trim();}),
  list.map(function(p){return p.s.join('+');})]));
"""]))
    assert out == [["", "2", "", "3", "2", "2", "4", "7", "8"],
                   ["", "one", "two and more+four", "three", "two", "five",
                    "one more"]]


@js_only
def test_what_the_file_has_new_is_shown_or_kept_for_later():
    js = assets.deck_js()
    out = _node("\n".join([
        store_js(), read_js(),
        "function draftDel(n){delete DRAFTS[n];}",
        "function loadDraft(n){return DRAFTS[n]||null;}",
        "function winReload(){shown=savedDeck(projectPres,pres.name).v;}",
        "var DRAFTS={},projSeen={},projLater={},shown;",
        *(lift_fn(js, f) for f in (
            "deckSaveSig", "savedDeck", "projAsKnown", "projNew",
            "projSame", "projMeet")),
        """
function meet(here,draft){
  pres={name:'a',v:here};DRAFTS=draft?{b:{name:'b',v:draft}}:{};
  projLater={};shown='-';
  projectPres=[{name:'a',v:1},{name:'b',v:1},{name:'mine',v:5}];
  projMeet({changed:{a:3,b:3,mine:3}},
    [{name:'a',v:2},{name:'b',v:2},{name:'mine',v:4}],2,{mine:1});
  return [shown,Object.keys(projLater).map(function(n){return projLater[n];}),
    projectPres.map(function(p){return p.name+p.v;}).join(' ')];
}
console.log(JSON.stringify([meet(1),meet(7),meet(2,7)]));
"""]))
    a2, b2 = {"name": "a", "v": 2}, {"name": "b", "v": 2}
    assert out == [[2, [], "a2 b2 mine5"],       # unedited: shown
                   ["-", [a2], "a2 b2 mine5"],   # edited on screen
                   ["-", [b2], "a2 b2 mine5"]]   # edited, not on screen


@js_only
def test_a_project_is_not_the_page_opened_on_nor_written_over_at_boot():
    """The file lists a project before its files, which the browser's store
    alone may hold: opened as the page's presentation, its record as the
    file had it was written over the newer one before the store answered."""
    js = assets.deck_js()
    out = _node("\n".join([
        "var PFX='',APP={},deckEl={hidden:true},draftT=null,wrote=[];",
        "var pres,source,cur,activePane,draftsDbFull,draftsLoaded,DRAFTS;",
        "var saveTarget='browser';",
        "function lsGet(){return last;}function lsSet(){}",
        "function draftsLoadLocal(){}function syncCustomTypes(){}",
        "function deckHomesBoot(){return 0;}function deckMetaSet(){}",
        "function deckWhere(){return {};}function isColPres(){}",
        "function defaultPres(){return {name:'presentation'};}",
        "function allSaved(){return saved;}",
        "function savedByName(n){return saved.filter(function(p){"
        "return p.name===n;})[0];}",
        "function savedNameList(){return saved.map(function(p){"
        "return p.name;});}",
        "var savedRawByName=savedByName;",
        "function loadDraft(n){return DRAFTS[n];}",
        "function draftSet(n){wrote.push(n);}",
        "function loadPresentation(n){flushDraftWrite();"
        "source=DRAFTS[n]?'draft':'saved';pres=DRAFTS[n]||savedByName(n);}",
        "function draftsLoadDb(){return {then:function(f){draftsLoaded=true;"
        "for(var k in store) DRAFTS[k]=store[k];f(Object.keys(store));}};}",
        *(lift_fn(js, f) for f in (
            "initFirstPresentation", "writeDraftNow", "scheduleDraftWrite",
            "flushDraftWrite", "cancelDraftWrite", "isBinderPres")),
        """
var saved,store,last,real=draftsLoadDb;
function boot(sv,st,la){
  saved=sv;store=st;last=la;DRAFTS={};wrote=[];draftsLoaded=false;
  draftsLoadDb=function(){
    /* something at boot marks the page's file changed; its write comes
       due before the store has answered, then after */
    if(source==='saved'){
      scheduleDraftWrite();clearTimeout(draftT);writeDraftNow();}
    return real();};
  initFirstPresentation();
  cancelDraftWrite();
  return [pres.name,pres.v||0,source,wrote.join()];
}
var P={name:'Proj',kind:'binder'};
console.log(JSON.stringify([
  boot([P],{Proj:P,'Proj - Talk':{name:'Proj - Talk',v:2}},'Proj - Talk'),
  boot([P],{Proj:P},'Proj'),
  boot([P,{name:'A',v:1}],{A:{name:'A',v:2}},''),
  boot([{name:'A',v:1}],{},'A')]));
"""]))
    assert out == [["Proj - Talk", 2, "draft", ""],
                   ["presentation", 0, "auto", ""],
                   ["A", 2, "draft", ""],
                   ["A", 1, "saved", ""]]


@js_only
def test_a_projects_change_and_its_undo_are_owed_to_the_file():
    js = assets.deck_js()
    out = _node("\n".join([
        "var APP={mode:'app'},pres={name:'Talk'},DRAFTS={},owed=[];",
        "var projectPres=[{name:'Proj',kind:'binder',members:[]},{name:'B'}];",
        "var deckEl={hidden:true},shtWas='';",
        "function draftGet(n){return DRAFTS[n]||null;}",
        "function draftSet(n,v){DRAFTS[n]=v;}",
        "function savedByName(n){return savedDeck(projectPres,n);}",
        "function loadDraft(n){return JSON.parse(draftGet(n));}",
        "function closedDeckEdit(n,fn){return fn(savedByName(n));}",
        "function binderNorm(d){return {members:d.members.slice(),at:''};}",
        "function deckMeta(n){return {home:n==='B'?'file':'project'};}",
        "function fileOwe(n){owed.push('file '+n);}",
        "function cpsColKept(n){owed.push(n+' '+DRAFTS[n]);}",
        "function scheduleAutosave(){}function renderPresentationHub(){}",
        *(lift_fn(js, f) for f in (
            "savedDeck", "isBinderPres", "binderEdit", "folderOweDeck")),
        """
binderEdit('Proj',function(b){b.members.push({deck:'x'});});
folderOweDeck('Proj');folderOweDeck('B');folderOweDeck('Talk');
console.log(JSON.stringify(owed));
"""]))
    rec = ('Proj {"name":"Proj","kind":"binder","members":[{"deck":"x"}],'
           '"at":""}')
    assert out == [rec, rec, "file B"]


@js_only
def test_a_download_is_named_as_a_computer_can_have_it():
    js = assets.deck_js()
    out = _node("\n".join([
        *(lift_fn(js, f) for f in ("deviceSafe", "spSafe")),
        "console.log(JSON.stringify(['Q3: a/b?','con',' .hidden','...',"
        "'Plain talk',''].map(spSafe)));"]))
    assert out == ["Q3- a-b-", "_con", "_hidden", "_..", "Plain talk",
                   "presentation"]


def test_a_request_that_failed_is_answered_in_words():
    assert _in_words(ValueError("say this")) == "say this"
    assert _in_words(PermissionError(13, "Permission denied", "a/b.ipynb")) \
        == "b.ipynb: it is read-only, or open in another program"
    assert _in_words(KeyError("cells")) == "KeyError: 'cells'"


def test_an_older_version_has_the_files_own_name_and_pictures(tmp_path):
    f = tmp_path / "plain notes.md"
    (tmp_path / "pic.svg").write_text("<svg xmlns='http://www.w3.org/"
                                      "2000/svg'/>", encoding="utf-8")
    f.write_text("words\n\n![p](pic.svg)\n", encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def post(what, **body):
        req = urllib.request.Request(
            f"http://127.0.0.1:{srv.server_address[1]}/api/{what}"
            f"?t={st.token}", data=json.dumps(body).encode(), method="POST")
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)

    try:
        now = post("open", path=str(f))["shell"]
        [kept] = post("versions", path=str(f))["versions"]
        old = post("openversion", path=str(f), id=kept["id"])["shell"]
    finally:
        srv.shutdown()
        srv.server_close()
    assert "data:image/svg+xml" in now and "data:image/svg+xml" in old
    assert kept["id"][:-3] not in old
