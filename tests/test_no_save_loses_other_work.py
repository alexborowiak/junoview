"""No save writes over work it has not seen.

A presentation's file and a project's folder can be on a shared drive, or be
open in another browser. What somebody else has put there since is read
before anything is written: it is kept in History, or it joins the project,
and it is never written over or deleted unseen.

These run the shipped functions, lifted out of the assembled editor, with
the disk and the store stubbed.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn, lift_var

COMMON = """
function deep(o){return JSON.parse(JSON.stringify(o));}
function normPres(p){return deep(p);}
function sameDeck(a,b){return JSON.stringify(a.slides)
  ===JSON.stringify(b.slides);}
function deck(n,words){return {name:n,slides:[{annots:[
  {k:'text',text:words}]}]};}
function words(p){return p?p.slides[0].annots[0].text:null;}
var clock=100;
/* a file on disk: `put` is what another computer writes into it */
function file(text){var f={name:'f',text:text,at:++clock,reads:0,
  put:function(t){f.text=t;f.at=++clock;},
  getFile:function(){return Promise.resolve({lastModified:f.at,
    size:f.text.length,text:function(){f.reads++;
      return Promise.resolve(f.text);}});}};return f;}
function gone(){var e=new Error('not there');e.name='NotFoundError';
  return Promise.reject(e);}
/* a folder on disk */
function dir(name,files){return {name:name,files:files||{},dirs:{},
  getFileHandle:function(n){return this.files[n]
    ?Promise.resolve(this.files[n]):gone();},
  getDirectoryHandle:function(n){this.dirs[n]=this.dirs[n]||dir(n);
    return Promise.resolve(this.dirs[n]);},
  isSameEntry:function(o){return Promise.resolve(o===this);}};}
var toasts=[];function toast(t){toasts.push(t);}
"""


def _run(fns, variables, stub, script):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    src = assets.deck_js()
    body = "\n".join(
        [COMMON, stub] + [lift_var(src, v) for v in variables]
        + [lift_fn(src, f) for f in fns]
        + ["(async function(){var r={};", script,
           "console.log(JSON.stringify(r));})();"])
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("{")][-1])


# ------------------------------------------------- one presentation's file

FILE_FNS = ("textSum", "fileNoted", "fileStale", "fileUntouched",
            "fileTheirs", "fileDeckOf", "fileElsewhere", "fileGiveWay")
FILE_STUB = """
var meta={},DR={},pres=null,source='saved',editedDecks={},fileOwed={};
var kept=[],adopted=[];
function deckMeta(n){return meta[n]||{};}
function deckMetaSet(n,p){meta[n]=Object.assign(meta[n]||{},p);}
function deckShownName(n){return n;}
function parseDeckText(t){return JSON.parse(t);}
function folderFirstDeck(o){return o.deck||null;}
function folderVersionsOf(o){return o.hist||null;}
function projRefsIn(){return {};}
function projRefsSwap(){}
function projBlobGet(){return Promise.resolve(null);}
function loadDraft(n){return DR[n]?JSON.parse(DR[n]):null;}
function savedByName(){return null;}
function draftSet(n,j){DR[n]=j;}
function histKeepCopy(n,d,br){kept.push([n,words(d),br]);
  return Promise.resolve('v'+kept.length);}
function histComesFrom(n,id,h){comes.push([n,id,h]);}
function mfCan(){return true;}
function mfGo(n,id){merged.push([n,id]);}
function toastUndo(m,label,fn){toasts.push(m);said.push(label);go=fn;}
var comes=[],merged=[],said=[],go=null;
function hfAdopt(n,h,stay){adopted.push([n,h,!!stay]);}
function onDisk(w,h){return JSON.stringify({deck:deck('Plan',w),
  hist:h||null});}
async function start(w){
  meta={};DR={};kept=[];adopted=[];toasts=[];pres=null;fileOwed={};
  editedDecks={};source='saved';fileOurs={};
  DR.Plan=JSON.stringify(deck('Plan',w));
  var f=file(onDisk(w));
  await fileNoted('Plan',f,f.text);
  return f;
}
"""
FILE_SCRIPT = """
  /* as it was left here: written, and not even read */
  var f=await start('mine');
  r.same=[await fileElsewhere('Plan',f),f.reads,kept,toasts];
  /* only its date changed (a synced folder does that) */
  f.put(f.text);
  r.touched=[await fileElsewhere('Plan',f),kept,toasts];

  /* changed there and here: ours is written, theirs is in History */
  f=await start('mine');
  meta.Plan.edited=Date.now()+1000;DR.Plan=JSON.stringify(deck('Plan','mine 2'));
  f.put(onDisk('theirs','their versions'));
  r.both=[await fileElsewhere('Plan',f,true),kept.slice(),adopted.slice(),
    toasts.slice(),words(loadDraft('Plan'))];
  /* its message offers the merge, of the version that was kept */
  go();r.merge=[said.slice(),comes.slice(),merged.slice()];
  /* ...and what this page then writes is not somebody else's */
  f.put(onDisk('mine 2'));await fileNoted('Plan',f,f.text);
  kept=[];toasts=[];
  r.ours=[await fileElsewhere('Plan',f),kept,toasts];

  /* changed there and not here: it gives way, and what was here is kept */
  f=await start('mine');
  f.put(onDisk('theirs'));
  r.yields=[await fileElsewhere('Plan',f,true),words(loadDraft('Plan')),
    kept.slice(),toasts.slice()];
  kept=[];toasts=[];
  r.after=[await fileElsewhere('Plan',f,true),kept,toasts];

  /* a Save of it asks for no giving way: it is written */
  f=await start('mine');
  f.put(onDisk('theirs'));
  r.save=[await fileElsewhere('Plan',f),kept.slice()];

  /* on screen: neither written nor changed under the reader */
  f=await start('mine');
  pres=deck('Plan','mine');f.put(onDisk('theirs'));
  r.screen=[await fileElsewhere('Plan',f,true),words(loadDraft('Plan')),
    kept.slice(),toasts.slice()];

  /* a change made to it while it was closed counts as one of ours */
  f=await start('mine');
  r.before=fileUntouched('Plan',+meta.Plan.disk.split(':')[3]);
  fileStale('Plan');
  meta.Plan.edited=1;
  r.stale=fileUntouched('Plan',+meta.Plan.disk.split(':')[3]);
  f.put(onDisk('theirs'));
  r.closed=[await fileElsewhere('Plan',f,true),kept.slice()];

  /* a file that is no presentation is never read as one */
  f=await start('mine');f.put('{"other":1}');
  r.other=[await fileElsewhere('Plan',f),kept.slice()];
  /* nothing noted: written as it is */
  f=await start('mine');meta={};f.put(onDisk('theirs'));
  r.none=[await fileElsewhere('Plan',f),kept.slice()];
"""


@pytest.fixture(scope="module")
def one():
    return _run(FILE_FNS, ("fileOurs",), FILE_STUB, FILE_SCRIPT)


def test_a_file_as_it_was_left_is_simply_written(one):
    assert one["same"] == [True, 0, [], []]
    assert one["touched"] == [True, [], []]
    assert one["ours"] == [True, [], []]
    assert one["none"] == [True, []]
    assert one["other"] == [True, []]


def test_work_done_on_both_sides_is_kept_on_both(one):
    assert one["both"] == [
        "kept", [["Plan", "theirs", "Changed elsewhere"]],
        [["Plan", "their versions", True]],
        ["\u201cPlan\u201d was changed elsewhere too. "
         "That copy is in History"], "mine 2"]
    assert one["merge"] == [["Merge"], [["Plan", "v1", "their versions"]],
                            [["Plan", "v1"]]]
    # a Save of the file on screen writes it, whatever else is true
    assert one["save"] == ["kept", [["Plan", "theirs", "Changed elsewhere"]]]


def test_saving_leaves_that_message_up():
    """Save says "Saved to ..." when it is done, and would take the place of
    the message that has the Merge button"""
    js = assets.deck_js()
    assert "said=x==='kept';" in js
    assert "if(!silent&&!said) toast('Saved to '" in js


def test_an_older_copy_gives_way_to_the_newer_file(one):
    assert one["yields"] == [
        False, "theirs", [["Plan", "mine", ""]],
        ["\u201cPlan\u201d was changed elsewhere and is loaded again"]]
    assert one["after"] == [True, [], []]
    # the one on screen is left to fileLook, which draws it again
    assert one["screen"] == [False, "mine", [], []]


def test_a_change_to_a_closed_presentation_is_not_given_away(one):
    assert one["before"] is True
    assert one["stale"] is False
    assert one["closed"] == ["kept",
                             [["Plan", "theirs", "Changed elsewhere"]]]


def test_a_copy_kept_as_a_version_leaves_the_presentation_where_it_is():
    got = _run(("histKeepCopy",), (), """
      var pres=null,rec,added=[];
      function vsKey(n){return 'K:'+n;}
      function vsTake(){return Promise.resolve();}
      function vsPack(t){return Promise.resolve(t);}
      function vsIndex(){return Promise.resolve(rec);}
      function vsIs(K,id,pk){return Promise.resolve(id==='v2'
        &&words(JSON.parse(pk))==='saved');}
      function vsAdd(K,list){added.push([K,list[0].e.p,list[0].e.br||'',
        words(JSON.parse(list[0].pk)),JSON.parse(list[0].pk).name]);}
      function hfLoad(){}
    """, """
      rec={ix:[{id:'v1'},{id:'v2'}],ptr:{h:'v2'}};
      await histKeepCopy('Plan',deck('x','theirs'),'Changed elsewhere');
      await histKeepCopy('Plan',deck('x','new'),'');
      await histKeepCopy('Plan',deck('x','saved'),'');
      rec={ix:[{id:'v1'},{id:'v2'}],ptr:{h:'v2',br:'Short talk'}};
      await histKeepCopy('Plan',deck('x','new'),'');
      rec={ix:[],ptr:null};
      await histKeepCopy('Plan',deck('x','first'),'');
      r.added=added;
    """)
    assert got["added"] == [
        # another side's copy: a branch of its own, off where this one is
        ["K:Plan", "v2", "Changed elsewhere", "theirs", "Plan"],
        # this side's: where it is, and once
        ["K:Plan", "v2", "", "new", "Plan"],
        ["K:Plan", "v2", "Short talk", "new", "Plan"],
        ["K:Plan", None, "", "first", "Plan"]]


# ------------------------------------------------------ a project's folder

STAMPS = """
var stamps={},FOLDER_STAMP_KEY='st',homes={};
function folderStampsAll(){return stamps;}
function folderStampsSet(n,s){if(s) stamps[n]=s; else delete stamps[n];}
function folderDirOf(n){return Promise.resolve(homes[n]||null);}
"""


def test_a_project_is_never_written_into_another_ones_folder():
    got = _run(
        ("folderStampOf", "folderFreeFor", "folderHomeDir"), (),
        STAMPS + """
      var deckDir=dir('Work');
      function folderSafe(n){return n;}
    """, """
      async function stampOf(f){return folderStampOf(await f.getFile());}
      r.empty=(await folderHomeDir('Thesis')).name;
      /* another project is in the folder of that name */
      var G='group.junoview.html',g=file('one');
      deckDir.dirs['Thesis.junoview'].files[G]=g;
      r.taken=[await folderFreeFor('Thesis',deckDir.dirs['Thesis.junoview']),
        (await folderHomeDir('Thesis')).name];
      /* this one is: its folder as it is kept, or moved */
      homes.Thesis=deckDir.dirs['Thesis.junoview'];
      r.home=(await folderHomeDir('Thesis')).name;
      homes={};stamps.Thesis={};stamps.Thesis[G]=await stampOf(g);
      r.moved=(await folderHomeDir('Thesis')).name;
      /* a folder that cannot be read is not taken for an empty one */
      var bad={getFileHandle:function(){
        return Promise.reject(new Error('busy'));}};
      r.busy=await folderFreeFor('Thesis',bad).then(function(){
        return 'free';},function(e){return e.message;});
    """)
    assert got["empty"] == "Thesis.junoview"
    assert got["taken"] == [False, "Thesis 2.junoview"]
    assert got["home"] == "Thesis.junoview"
    assert got["moved"] == "Thesis.junoview"
    assert got["busy"] == "busy"


def test_what_somebody_else_put_in_the_folder_joins_the_project():
    """The project file is written from the record here and folderSweep
    deletes what the file on disk named and the new one does not. So what is
    named there and was never known here has to be in the record first, and
    what was taken out here must not come back."""
    got = _run(("folderStampOf", "folderTakeIn"), (), STAMPS + """
      var rec,onDisk,read=0,folderMemberFh={},DR={},bound=[],adopted=[];
      function binderRec(){return rec;}
      function folderReadDir(){read++;return Promise.resolve(onDisk);}
      function folderDeck(n){return DR[n]?JSON.parse(DR[n]):null;}
      function binderFreeName(n){return n+' 2';}
      function folderIdClash(){return {};}
      function binderEdit(n,fn){fn(rec);}
      function projEachImage(){}
      function draftSet(n,j){DR[n]=j;}
      function projectKeepNew(){}
      function hfAdopt(n,h){adopted.push([n,h]);}
      function bindFileOf(n){bound.push(n);}
      function fileNoted(){}
      function lsSet(){}
      function folderImagesSoon(){return Promise.resolve();}
      function projHydrate(){}
      function projNamesSay(l){return l.join(', ');}
      function binderShort(n,m){return m.deck.replace(n+' - ','');}
      function own(d,f){return {deck:'Thesis - '+d,own:1,
        file:f||d+'.junoview.html'};}
      function names(){return rec.members.map(function(m){return m.deck;});}
    """, """
      var G='group.junoview.html',g=file('left here'),d=dir('T');
      d.files[G]=g;
      stamps.Thesis={'Plan.junoview.html':'1:5','Old.junoview.html':'1:5',
        'data.csv':'1:5'};
      stamps.Thesis[G]=folderStampOf(await g.getFile());
      DR['Thesis - Plan']=JSON.stringify(deck('Thesis - Plan','plan'));
      rec={name:'Thesis',members:[{deck:'Thesis - Plan',own:1}],files:[]};
      r.left=[await folderTakeIn('Thesis',d),read];

      /* two files added there; Old and data.csv were taken out here */
      g.put('written there');
      onDisk={rec:{name:'Thesis',members:[own('Plan'),own('Old'),
          own('Chapter two'),own('Plan','More/Plan.junoview.html')],
          files:[{id:'a',path:'data.csv'},{id:'b',path:'map.png'}],
          dirs:['More']},
        decks:{'Thesis - Plan':deck('Thesis - Plan','another plan'),
          'Thesis - Old':deck('Thesis - Old','old'),
          'Thesis - Chapter two':deck('Thesis - Chapter two','two')},
        bind:{'Thesis - Chapter two':{}},subs:[],
        hist:{'Thesis - Chapter two':'its versions'}};
      r.joined=await folderTakeIn('Thesis',d);
      r.names=names();r.files=rec.files.map(function(f){return f.path;});
      r.decks=[words(folderDeck('Thesis - Plan')),
        words(folderDeck('Thesis - Plan 2')),
        words(folderDeck('Thesis - Chapter two')),
        folderDeck('Thesis - Old')];
      r.versions=adopted;r.bound=bound;r.toasts=toasts;
      r.known=['Chapter two.junoview.html','map.png'].map(function(p){
        return stamps.Thesis[p];});
      /* known now: read once, joined once */
      read=0;
      r.again=[await folderTakeIn('Thesis',d),read,names().length];

      /* a folder with no project in it: nothing in it is known */
      r.bare=[await folderTakeIn('Thesis',dir('E')),
        'Thesis' in stamps];
    """)
    assert got["left"] == [0, 0]
    assert got["joined"] == 3
    assert got["names"] == ["Thesis - Plan", "Thesis - Chapter two",
                            "Thesis - Plan 2"]
    assert got["files"] == ["map.png"]
    assert got["decks"] == ["plan", "another plan", "two", None]
    assert got["versions"] == [["Thesis - Chapter two", "its versions"]]
    assert got["bound"] == ["Thesis - Chapter two"]
    assert got["known"] == ["?", "?"]
    assert len(got["toasts"]) == 1
    assert got["toasts"][0].startswith("Added 3 files found in the project")
    assert got["again"] == [0, 0, 3]
    assert got["bare"] == [0, False]


def test_a_second_project_of_one_name_opens_beside_the_first():
    got = _run(("folderRecNames", "folderRecAs"), (), """
      var here={'Thesis 2 - Plan':1};
      function binderMemberHere(n){return !!here[n];}
      function binderFreeName(n){return n+' (2)';}
    """, """
      var x={rec:{name:'Thesis',at:'Thesis - Plan',members:[
          {deck:'Thesis - Plan',own:1},{deck:'Thesis - Notes',own:1},
          {deck:'Shared talk'}],
          shows:[{id:'s',runs:[{deck:'Thesis - Plan'},
            {deck:'Shared talk'}]}]},
        decks:{'Thesis - Plan':1,'Thesis - Notes':2},
        bind:{'Thesis - Plan':3},hist:{'Thesis - Notes':4},
        subs:[{rec:{name:'Thesis - Notes'}}]};
      folderRecAs(x,'Thesis 2');
      r.x=x;
    """)["x"]
    assert got["rec"]["name"] == "Thesis 2"
    assert [m["deck"] for m in got["rec"]["members"]] == [
        "Thesis 2 - Plan (2)", "Thesis 2 - Notes", "Shared talk"]
    assert got["rec"]["at"] == "Thesis 2 - Plan (2)"
    assert [q["deck"] for q in got["rec"]["shows"][0]["runs"]] == [
        "Thesis 2 - Plan (2)", "Shared talk"]
    assert got["decks"] == {"Thesis 2 - Plan (2)": 1, "Thesis 2 - Notes": 2}
    assert got["bind"] == {"Thesis 2 - Plan (2)": 3}
    assert got["hist"] == {"Thesis 2 - Notes": 4}
    assert got["subs"][0]["rec"]["name"] == "Thesis 2 - Notes"


def test_the_folder_of_a_project_that_moved_is_not_another_project():
    got = _run(("folderStampOf", "folderMovedTo"), (), STAMPS + """
      function permReadOK(d){return Promise.resolve(!d.shut);}
    """, """
      var G='group.junoview.html',old=dir('old'),now=dir('now');
      now.files[G]=file('it');
      r.none=await folderMovedTo('T',now);        /* kept in no folder */
      homes.T=now;
      r.same=await folderMovedTo('T',now);        /* changed where it is */
      homes.T=old;
      r.emptied=await folderMovedTo('T',now);     /* the old place empty */
      old.files[G]=file('another');
      r.other=await folderMovedTo('T',now);
      old.shut=1;
      r.shut=await folderMovedTo('T',now);        /* cannot be looked at */
      stamps.T={};stamps.T[G]=folderStampOf(await now.files[G].getFile());
      r.stamp=await folderMovedTo('T',now);
    """)
    assert got == {"none": False, "same": True, "emptied": True,
                   "other": False, "shut": False, "stamp": True}


# --------------------------------------------------------- the draft store


def test_a_file_named_like_an_internal_key_is_kept_like_any_other():
    got = _run(
        ("draftMeta", "draftKey", "draftKeyName", "draftIsFile",
         "draftsLoadDb", "draftsAnswered", "draftsReady"),
        ("DRAFT_META", "draftsWait"), """
      var PFX='p:',DRAFTS={},draftsLoaded=false,rows=[],puts=[],dels=[];
      function idbAll(){return Promise.resolve(rows);}
      function idbPut(k,v){puts.push(k);return Promise.resolve();}
      function idbDel(k){dels.push(k);return Promise.resolve();}
    """, """
      r.keys=['Talk','last','win-seed:1',' x'].map(function(n){
        return [draftKey(n)===PFX+n,draftKeyName(draftKey(n))===n];});
      r.internal=['last','deck-meta','win-seed:1'].map(function(n){
        return draftKeyName(PFX+n);});
      var order=[];
      draftsReady().then(function(){order.push('ready '+
        Object.keys(DRAFTS).length);});
      rows=[{key:'p:Talk',value:JSON.stringify(deck('Talk','t'))},
        {key:'p:last',value:JSON.stringify(deck('last','kept'))},
        {key:'p:deck-meta',value:'{"Talk":{}}'}];
      await new Promise(function(f){setTimeout(f,5);});
      order.push('asked');
      r.fresh=await draftsLoadDb();
      await new Promise(function(f){setTimeout(f,5);});
      r.order=order;
      r.drafts=Object.keys(DRAFTS);r.last=words(JSON.parse(DRAFTS.last));
      r.moved=puts.map(draftKeyName);r.dels=dels;
    """)
    assert got["keys"] == [[True, True], [False, True], [False, True],
                           [True, True]]
    assert got["internal"] == ["", "", ""]
    # nothing is told the drafts are here before they are
    assert got["order"] == ["asked", "ready 2"]
    assert got["fresh"] == got["drafts"] == ["Talk", "last"]
    assert got["last"] == "kept"
    assert got["moved"] == ["last"]
    assert got["dels"] == ["p:last", "p:deck-meta"]


# --------------------------------------------------------- what changed


def test_a_change_beside_the_words_is_a_difference():
    """Two versions with other speaker notes are not "no difference": going
    back to the older one takes the notes with it."""
    got = _run(
        ("chSig", "chOther", "chSameOrder", "chRest", "annotChanges",
         "chPair", "chPaper", "deckChanges", "chSentence", "chSummary"),
        ("CH_SLIDE", "CH_FILE", "CH_FIELDS"), """
      function presKind(){return '';}
      function pageById(v){return {label:v,mm:[1,1]};}
      function secName(k){return k;}
      function slideNoOf(p,i){return i+1;}
      function slideTitle(){return '';}
      function chRole(a){return a.k;}
      function chVal(k,v){return v;}
      function chText(a){return a.text||'';}
      function deckDiff(a,b){return {rows:a.slides.map(function(s,i){
        return {st:'changed',a:s,b:b.slides[i],ai:i,bi:i};})};}
      function says(fn){
        var a={slides:[{annots:[{oid:'1',k:'text',text:'t',x:1},
          {oid:'2',k:'shape',x:2}],notes:'Say hello'}]},b=deep(a);
        fn(b,b.slides[0]);
        var l=deckChanges(a,b);
        return [l.map(chSentence).join('; '),chSummary(l)];}
    """, """
      r.none=says(function(){});
      r.kept=says(function(d,s){s.oid='x';d.at=5;s.annots[0].sig='z';});
      r.notes=says(function(d,s){s.notes='Say goodbye';});
      r.page=says(function(d,s){s.bg='#fff';});
      r.hidden=says(function(d,s){s.hide=1;});
      r.order=says(function(d,s){s.annots.reverse();});
      r.border=says(function(d,s){s.annots[1].dash=1;});
      r.theme=says(function(d){d.tokens={a:1};});
      r.moved=says(function(d,s){s.annots[1].x=9;});
    """)
    assert got["none"] == got["kept"] == ["", "no difference"]
    assert got["notes"][0] == "speaker notes changed"
    assert got["page"][0] == "page colour changed"
    assert got["hidden"][0] == "slide hidden"
    assert got["order"][0] == "layer order changed"
    assert got["border"][0] == "shape changed"
    assert got["theme"][0] == "theme changed"
    assert got["moved"][0] == "shape moved"
    for k, v in got.items():
        assert (v[1] == "no difference") == (k in ("none", "kept")), k


# ------------------------------------------------- a save that did not work


def test_a_save_that_failed_is_said_and_tried_again(out):
    save = out.split("  function saveToFile(silent){")[1].split("\n  }\n")[0]
    assert "fileWaits='fail';fileWhy=String((e&&e.message)||e||'');" in save
    assert "if(silent) scheduleAutosave();" in save
    # its reason is the tooltip, set after the one every readout gets
    say = lift_fn(out, "statusSay")
    tail = say[say.index("'unsaved. Click Save to try again'"):]
    assert tail.index("markSaveClickable(el);") < tail.index("el.title=")
    assert "' could not be written'" in tail
