"""A change let go leaves what was saved, and a file stays its own.

Discard changes and Close without saving go back to the copy in the file,
and that copy is what this browser then holds. A file handed over by its own
page is the file that is written. A step back is an edit like any other: it
is refused where the file is read only, and it is dated, so the file is
known to be behind.

These run the shipped functions, lifted out of the assembled editor, with
the disk and the store stubbed. The person's path is driven in
test_work_stays_where_it_is_kept_in_a_browser.py.
"""

from __future__ import annotations

import json

import pytest

import junoview.assets as assets
from helpers_js import lift_fn
from junoview.notebook.presentations import project_files, project_path
from test_no_save_loses_other_work import _run

STUB = """
var meta={},drafts={},fileOwed={},editedDecks={},fileOurs={},fileHandles={},
  pres=null,source='',saveTarget='file',editsThisVisit=true,stopped=0,
  allowed=true,project={},fileCame=null,deckDir=null,bound=[];
function deckMeta(n){return meta[n]||{};}
function deckMetaSet(n,p){meta[n]=Object.assign(meta[n]||{},p);}
function deckShownName(n){return n;}
function draftSet(n,s){drafts[n]=JSON.parse(s);}
function draftDel(n){delete drafts[n];}
function savedByName(n){return project[n]||null;}
function cancelDraftWrite(){stopped++;}
function cancelAutosave(){stopped++;}
function permReadAsk(){return Promise.resolve(allowed);}
function permReadOK(){return Promise.resolve(allowed);}
function parseDeckText(t){return JSON.parse(t);}
function folderFirstDeck(o){return o&&o.slides?o:null;}
function folderVersionsOf(){return null;}
function projRefsIn(){return {};}
function projRefsSwap(){}
function projBlobGet(){return Promise.resolve(null);}
function filesReady(){return Promise.resolve();}
function loadPresentation(n){pres=drafts[n]||project[n]||null;source='draft';}
function deckNone(){pres={name:'nothing',slides:[]};source='auto';}
function bindFileOf(n,h){bound.push([n,h.name]);fileHandles[n]=h;}
function open(n,said,saved){
  drafts={};fileOwed={};editedDecks={};meta={};project={};toasts=[];
  stopped=0;allowed=true;editsThisVisit=true;source='draft';
  pres=deck(n,said);drafts[n]=pres;editedDecks[n]=1;fileOwed[n]=1;
  fileHandles={};fileHandles[n]=saved==null?null
    :file(JSON.stringify(deck(n,saved)));
}
function later(){return new Promise(function(y){setTimeout(y,5);});}
"""

BACK = ("textSum", "fileNoted", "fileDeckOf", "fileReadBack",
        "closeDropChanges")


@pytest.fixture(scope="module")
def closed():
    return _run(BACK, (), STUB, """
      open('Talk','one two','one');saveTarget='file';
      await closeDropChanges();
      r.file=[words(drafts.Talk),words(pres),source,!!fileOwed.Talk,
        !!editedDecks.Talk,meta.Talk.disk.split(':').length,stopped>0];
      open('Talk','one two','one');allowed=false;
      await closeDropChanges();await later();
      r.refused=[words(drafts.Talk),words(pres),source,!!editedDecks.Talk,
        toasts];
      open('Talk','one two','not a presentation');
      fileHandles.Talk.text='{"rows":[]}';
      await closeDropChanges();await later();
      r.unread=[words(drafts.Talk),toasts.length];
      open('Talk','one two',null);saveTarget='browser';
      await closeDropChanges();
      r.nowhere=['Talk' in drafts,pres.name,source];
      open('Talk','one two',null);project.Talk=deck('Talk','one');
      await closeDropChanges();
      r.project=['Talk' in drafts,words(pres)];
    """)


def test_a_change_let_go_leaves_the_files_own_copy(closed):
    here, shown, source, owed, edited, note, stopped = closed["file"]
    assert (here, shown, source) == ("one", "one", "saved")
    # nothing is left to be written over the file
    assert (owed, edited, stopped) == (False, False, True)
    assert note == 4


def test_a_file_that_cannot_be_read_loses_nothing(closed):
    here, shown, source, edited, said = closed["refused"]
    assert (here, shown, source, edited) == (
        "one two", "one two", "draft", True)
    assert len(said) == 1
    assert "keeps its changes in this browser" in said[0]
    assert closed["unread"] == ["one two", 1]


def test_what_was_only_here_is_no_longer_on_screen(closed):
    # (the editor kept the dropped changes, and its Home row opened them)
    assert closed["nowhere"] == [False, "nothing", "auto"]
    assert closed["project"] == [False, "one"]


def test_a_file_handed_over_is_the_file_written():
    r = _run(("textSum", "fileNoted", "fileDeckOf", "fileCameTake"), (),
             STUB, """
      async function came(inFile,had){
        var h=file(JSON.stringify(deck('Talk',inFile)));h.name='Talk.html';
        bound=[];fileHandles={};allowed=true;
        deckDir=had?null:dir('folder',{'Talk.html':h});
        fileCame={name:'Talk',file:'Talk.html',had:had?h:null,at:5,
          deck:deck('Talk','one')};
        var got=await fileCameTake('Talk');
        return [!!got,bound,!!fileCame];
      }
      r.folder=await came('one',false);
      r.handle=await came('one',true);
      r.other=await came('something else',false);
      fileCame={name:'Talk',file:'Talk.html',had:null,at:5,deck:deck('T','one')};
      r.another=!!await fileCameTake('Else');
      allowed=false;
      fileCame.had=file(JSON.stringify(deck('Talk','one')));bound=[];
      r.closed=[!!await fileCameTake('Talk'),bound.length];
    """)
    assert r["folder"] == [True, [["Talk", "Talk.html"]], False]
    assert r["handle"] == [True, [["Talk", "Talk.html"]], False]
    # a file of that name holding something else is another file
    assert r["other"] == [False, [], True]
    assert r["another"] is False
    # and nothing is asked for, or bound, where reading is not allowed
    assert r["closed"] == [False, 0]


def test_a_step_back_is_an_edit():
    r = _run(("undo", "redo", "histEmbCut"), (), """
      var ro=false,said=0,put=[],undoStack=[],redoStack=[],histSnap='now',
        histHeadMarks=[];
      function histOnFiles(){return false;}
      function roHere(){return ro;}
      function roSay(){said++;}
      function toastAway(){} function updateUndoBtns(){}
      function presentRowsSync(){} function histHeadTo(){}
      function histCatch(){} function histWithOthers(s){return s;}
      function histNoStep(){return false;}
      function histRestore(s){put.push(s);}
      """, """
      undoStack=['before'];ro=true;undo();redo();
      r.held=[put.slice(),undoStack.slice(),said];
      ro=false;undo();redo();
      r.free=[put,undoStack,said];
    """)
    assert r["held"] == [[], ["before"], 2]
    assert r["free"] == [["before", "now"], ["before"], 2]
    # what it changed is dated, which is how a reload knows the file is
    # behind (deckArriving, fileUntouched)
    js = assets.deck_js()
    assert "edited:Date.now()" in lift_fn(js, "histRestore")
    assert "edited:Date.now()" in lift_fn(js, "colHistRestore")


def test_a_copy_ahead_of_its_file_is_written_on_opening():
    r = _run(("textSum", "fileNoted", "fileUntouched", "fileBehind"), (),
             STUB + """
      var asked=[],autoTimer=0;
      function permOK(){return Promise.resolve(allowed);}
      function deckHomeOf(){return 'file';}
      function scheduleAutosave(ms){asked.push(ms);}
      """, """
      async function look(edit,then){
        open('Talk','one','one two');editedDecks={};fileOwed={};asked=[];
        var h=fileHandles.Talk;
        await fileNoted('Talk',h,h.text,50);
        meta.Talk.edited=edit;
        if(then) then(h);
        await fileBehind('Talk',h);
        return asked.length;
      }
      r.behind=await look(60);
      r.level=await look(40);
      r.theirs=await look(60,function(h){h.put('by somebody else');});
      r.refused=await look(60,function(){allowed=false;});
      r.typing=await look(60,function(){editedDecks.Talk=1;});
      r.other=await look(60,function(){pres=deck('Else','x');});
    """)
    assert r == {"behind": 1, "level": 0, "theirs": 0, "refused": 0,
                 "typing": 0, "other": 0}


# ----------------------------------------------------- the browser's own store

STORE = """
var DRAFTS={},draftsUnsure={},draftsInLs={},draftsDbFull=false,draftsWait=[],
  draftsLoaded=false,draftsMissed=false,PFX='p:',ls={},order=[],stored={},
  opens=0,meta={},waited=0;
/* the store fails to open `opens` times, then answers */
function idbAll(){
  if(opens-->0) return Promise.reject(new Error(why));
  order.push('read');
  return Promise.resolve(Object.keys(stored).map(function(k){
    return {key:k,value:stored[k]};}));}
function idbPut(k,v){order.push('put '+k);stored[k]=v;
  return Promise.resolve();}
function idbDel(){return Promise.resolve();}
var why='indexeddb timeout';
function deckMetaAll(){return meta;}
function deckHomeKeep(){}
function draftKey(n){return PFX+n;}
function draftKeyName(k){return k.slice(PFX.length);}
function lsDel(k){delete ls[k];}
var real=setTimeout;
setTimeout=function(f,ms){if(ms) waited+=ms;return real(f,0);};
function calm(){return new Promise(function(y){real(y,20);});}
"""


def test_a_slow_store_is_not_an_empty_one():
    r = _run(("draftSet", "draftGet", "draftsLoadDb", "draftIsFile",
              "draftsAnswered", "draftsReady", "draftUnread"), (), STORE, """
      var one=JSON.stringify(deck('Talk','kept')),
        two=JSON.stringify(deck('New','made meanwhile'));
      stored={'p:Talk':one};meta={Talk:{edited:1}};opens=3;
      var boot=draftsLoadDb();
      /* made while the store is still opening */
      r.taken=[draftUnread('Talk'),draftUnread('New')];
      draftSet('New',two);
      r.early=[order.slice(),draftGet('New')===two];
      r.fresh=await boot;await calm();
      r.after=[order,draftGet('Talk')===one,stored['p:New']===two,
        stored['p:Talk']===one,draftUnread('Talk'),draftsMissed,
        toasts.slice()];
      /* it never opens: said, and the name on record is still not free */
      DRAFTS={};order=[];draftsLoaded=false;opens=1e9;waited=0;
      r.none=await draftsLoadDb();await calm();
      r.never=[draftsLoaded,draftsMissed,draftUnread('Talk'),
        draftUnread('Else'),toasts.length,waited<60000];
      /* no store at all, in a browser that never kept a file */
      DRAFTS={};draftsLoaded=draftsMissed=false;meta={};toasts=[];
      why='The operation is insecure';waited=0;
      await draftsLoadDb();await calm();
      r.absent=[draftsLoaded,draftsMissed,toasts,waited];
    """)
    assert r["taken"] == [True, False]
    # nothing is written before what is there has been read
    assert r["early"] == [[], True]
    assert r["fresh"] == ["Talk"]
    assert r["after"] == [["read", "put p:New"], True, True, True, False,
                          False, []]
    assert r["none"] == []
    assert r["never"] == [True, True, True, False, 1, True]
    assert r["absent"] == [True, False, [], 0]


# --------------------------------------------- the files of a project's folder

NAMES = ("folderFileNames", "folderHad", "folderSafe", "binderShortDisk",
         "projPathNorm", "projJoin", "projParent", "projBase", "deviceSafe")


def test_a_file_of_a_project_keeps_the_file_it_has_on_disk():
    """Two names alike once they are made safe for a disk are told apart by a
    number. Taking the first out, or moving the second in front of it, must
    not hand one of them the other's file."""
    r = _run(NAMES, (), "var fileHandles={};", """
      function b(){return {name:'P',members:[].slice.call(arguments).map(
        function(m){return typeof m==='string'?{deck:'P - '+m,own:1}:m;})};}
      function names(rec,before){
        var o=folderFileNames(rec,null,before&&folderHad(rec,before));
        return rec.members.map(function(m){return o[m.deck];});}
      var A='P - a/b',B='P - a-b',X='.junoview.html';
      var on=[{deck:A,file:'a-b'+X},{deck:B,file:'a-b 2'+X}];
      r.first=names(b('a/b','a-b'),[]);
      r.moved=names(b('a-b','a/b'),on);
      r.left=names(b('a-b'),on);
      r.joined=names(b('a-b','a b','a/b'),[on[1]]);
      /* a new name, another folder or another kind: a file of its own */
      r.renamed=names(b('c'),[{deck:'P - c',file:'a-b'+X}]);
      r.placed=names(b({deck:B,own:1,loc:'Week 1'}),on);
      r.linked=names(b({deck:B}),on);
      /* only the capitals changed: the file it has, as that is spelled */
      r.capitals=names(b('A/B'),on);
      fileHandles['P - A/B']={name:'A-B'+X};
      r.respelled=names(b('A/B'),on);
      r.both=names(b('A/B','a/b'),on);
    """)
    x = ".junoview.html"
    assert r["first"] == ["a-b" + x, "a-b 2" + x]
    assert r["moved"] == ["a-b 2" + x, "a-b" + x]
    assert r["left"] == ["a-b 2" + x]
    assert r["joined"] == ["a-b 2" + x, "a b" + x, "a-b" + x]
    assert r["renamed"] == ["c" + x]
    assert r["placed"] == ["Week 1/a-b" + x]
    assert r["linked"] == ["P - a-b.link.json"]
    assert r["capitals"] == ["a-b" + x]
    assert r["respelled"] == ["A-B" + x]
    # (a file that is still here keeps its own)
    assert r["both"] == ["A-B 2" + x, "a-b" + x]


def test_a_change_of_capitals_deletes_nothing():
    """A Windows or macOS disk gives one file for map.png and Map.png, so
    deleting the old name would delete the file just written under the new
    one. Where the two are told apart, the old one goes."""
    r = _run(("folderSweep", "folderTwo", "folderEntries", "projDirAt",
              "projPathNorm", "projParent", "projBase", "projJoin",
              "deviceSafe"), (), """
      var fileHandles={},HKEYD='';
      function idbDel(){return Promise.resolve();}
      function deckMetaSet(){}
      /* a folder of these paths; `blind`: capitals are taken for the same */
      function tree(blind,paths){
        function at(pre){
          function names(){
            var o={};
            paths.forEach(function(p){
              if(p.indexOf(pre)===0) o[p.slice(pre.length).split('/')[0]]=1;});
            return Object.keys(o);}
          function real(n){
            return names().filter(function(x){return x===n||(blind
              &&x.toLowerCase()===n.toLowerCase());})[0];}
          return {
            values:function(){
              var l=names().map(function(n){return {name:n};})[
                Symbol.iterator]();
              return {next:function(){return Promise.resolve(l.next());}};},
            getDirectoryHandle:function(n){
              return real(n)?Promise.resolve(at(pre+real(n)+'/')):gone();},
            removeEntry:function(n){
              if(!real(n)) return gone();
              var p=pre+real(n);
              if(paths.some(function(q){return q.indexOf(p+'/')===0;}))
                return Promise.reject(new Error('not empty'));
              paths.splice(paths.indexOf(p),1);return Promise.resolve();}};
        }
        return at('');
      }
      """, """
      var X='.junoview.html';
      function before(){
        var l=[{deck:'talk',file:'talk'+X},{deck:'old',file:'old'+X}];
        l.files=[{id:'a',path:'images/map.png'},{id:'b',path:'gone.png'}];
        l.dirs=['images'];return l;}
      var rec={members:[{deck:'Talk',own:1,file:'Talk'+X}],
        files:[{id:'a',path:'Images/Map.png'}],dirs:['Images']};
      var one=['talk'+X,'old'+X,'images/map.png','gone.png'];
      await folderSweep(tree(true,one),before(),rec,{});
      r.one=one;
      var two=['talk'+X,'Talk'+X,'old'+X,'images/map.png','Images/Map.png',
        'gone.png'];
      await folderSweep(tree(false,two),before(),rec,{});
      r.two=two;
    """)
    x = ".junoview.html"
    assert r["one"] == ["talk" + x, "images/map.png"]
    assert r["two"] == ["Talk" + x, "Images/Map.png"]


PROJ = """
var rec={name:'P',kind:'binder',at:'Talk',play:'one',one:1,kit:'kit1',
  members:[{deck:'P - Plan',own:1,ro:1},{deck:'Talk',loc:'Week 1',hide:1}],
  files:[{id:'f1',path:'map.png',type:'image/png',w:2,h:2,lbl:'fig:map'}],
  shows:[{id:'s1',name:'Short',runs:[{deck:'Talk',a:'x',b:'x'},
    {deck:'P - Plan',a:'y',b:'y'}]}]};
function binderRec(){return rec;}
function binderEdit(n,fn){fn(rec);}
function runs(){return rec.shows[0].runs.map(function(r){return r.deck;});}
"""


def test_a_linked_file_copied_into_the_project_stays_in_its_place():
    r = _run(("binderOwnIt", "binderRunsTo"), (), PROJ + """
      var pres=null;
      function binderCopyOf(nm,d){return nm+' - '+d;}
      function binderAt(){return '';} function binderAtSet(){}
      """, """
      binderOwnIt('P','Talk');
      r.member=rec.members[1];r.at=rec.at;r.runs=runs();
    """)
    # its folder, its tick and its place in a custom show are the file's
    assert r["member"] == {"deck": "P - Talk", "own": 1, "src": "Talk",
                           "loc": "Week 1", "hide": 1}
    assert r["at"] == "P - Talk"
    assert r["runs"] == ["P - Talk", "P - Plan"]


def test_a_project_kept_in_a_folder_or_downloaded_is_the_whole_project():
    """What the record leaves out is gone wherever it is opened next, and
    here too once the folder has been read again."""
    r = _run(NAMES + ("folderGroupRec", "projFilesCarry", "projKindOf",
                      "projExt", "binderDownload", "binderFileText",
                      "binderFileList"), (),
             PROJ + """
      var fileHandles={},pres=null,sent=null;
      function projBlobGet(){return Promise.resolve('data:image/png;base64,A');}
      function loadDraft(n){return {name:n,slides:[]};}
      function savedByName(){return null;}
      function spSafe(n){return n;}
      function hfLoad(){return Promise.resolve();}
      function junoviewFileHtml(l){sent=l[l.length-1];return '';}
      var document={createElement:function(){return {click:function(){}};}};
      URL.createObjectURL=function(){return '';};
      URL.revokeObjectURL=function(){};
      """, """
      r.folder=folderGroupRec(rec,null);
      binderDownload('P');
      await new Promise(function(y){setTimeout(y,20);});
      r.file=sent;
    """)
    for got in (r["folder"], r["file"]):
        assert got["kit"] == "kit1" and got["one"] == 1
        assert [s["name"] for s in got["shows"]] == ["Short"]
        assert len(got["shows"][0]["runs"]) == 2
        assert got["files"][0]["lbl"] == "fig:map"
        assert got["members"][1]["hide"] == 1
        assert got["members"][1]["loc"] == "Week 1"
        assert got["members"][0]["ro"] == 1
    # read back, what the folder does not name is kept from the record here
    adopt = lift_fn(assets.deck_js(), "folderAdopt")
    assert "if(m.hide) mo.hide=1;" in adopt
    assert "if(srcOf[m.deck]) mo.src=srcOf[m.deck];" in adopt
    assert "folder:was&&was.folder,gone:was&&was.gone" in adopt


def test_deleting_a_project_says_what_goes_with_it():
    r = _run(("askDeleteDeck", "binderAskDelete"), ("DEL_UNDO_SAY",),
             PROJ + """
      function deckWhere(n){return n==='P - Plan'
        ?{kind:'file',text:'Plan.junoview.html'}:{kind:'browser'};}
      var asked=null,binderCtx=null,own=[],deckEl={hidden:true},APP={};
      function presFacts(n){return n==='P'?{kind:'binder',own:own}
        :{kind:'logbook'};}
      function deckShownName(n){return n.replace('P - ','');}
      function kindWord(k){return k;}
      function folderDiskName(){return 'P.junoview';}
      function askYes(o){asked=o;}
      """, """
      function ask(n){askDeleteDeck(n,function(){});
        return [asked.title,asked.what,asked.ok,asked.alt||''];}
      r.files=ask('P');
      own=['P - Plan'];r.own=ask('P');
      r.one=ask('P - Plan');
    """)
    title, what, ok, alt = r["files"]
    assert title == "Delete the project “P”?" and "folder" not in title
    assert "“map.png” is deleted too." in what
    assert "Files it only links to are not touched." in what
    assert (ok, alt) == ("Delete project", "")
    assert r["own"][1].startswith("Its file: “Plan”. “map.png” is deleted "
                                  "either way.")
    assert r["own"][2:] == ["Delete with its file", "Delete only the project"]
    assert r["one"][0] == "Delete “Plan”?"
    # a file on the computer is not deleted, and the rest comes back
    assert r["one"][1] == (
        "Its file Plan.junoview.html stays on your computer. "
        "Undo, in the message that follows, brings it back.")
    assert r["files"][1].endswith("brings it back.")


def test_nothing_is_written_to_a_file_while_it_is_being_renamed():
    """A write that lands after the old file has gone makes it again, under
    the old name and beside the new one."""
    r = _run(("fileOwedWrite", "saveToFile"), (), """
      var wrote=[],soon=[],done,pres={name:'On screen',slides:[]};
      function file(n){return {name:n,createWritable:function(){
        wrote.push(n);return Promise.reject(new Error('stop'));}};}
      var old=file('old');
      old.__jvMoving=new Promise(function(y){done=y;}).then(function(){
        delete old.__jvMoving;});
      var fileHandles={Talk:old,Side:file('side')},fileHandle=old;
      var fileOwed={Talk:1,Side:1},deckDir=null,fileHolds={};
      function draftGet(){return '{}';}
      function loadDraft(n){return {name:n,slides:[]};}
      function permOK(){return Promise.resolve(true);}
      function hfLoad(){return Promise.resolve();}
      function junoviewFileHtml(){return '';}
      function fileElsewhere(){return Promise.resolve(true);}
      function fileDropFresh(){} function status(){}
      function fileOwedSoon(ms){soon.push(ms);}
      """, """
      await fileOwedWrite();
      saveToFile(false);
      await new Promise(function(y){setTimeout(y,10);});
      r.during=wrote.slice();r.owed=fileOwed.Talk;
      soon=[];saveToFile=function(silent){r.after=silent;};
      done();
      await new Promise(function(y){setTimeout(y,10);});
      r.soon=soon;
    """)
    assert r["during"] == ["side"]
    assert r["owed"] == 1
    # and then both are written, to the file it has by that time
    assert r["soon"] == [1500]
    assert r["after"] is False


def test_save_project_says_saved_only_when_the_file_on_screen_was():
    r = _run(("saveGroup",), (), """
      var says=[],fileOwed={},fileHandles={},deckDir=null,saveOut=null;
      var pres={name:'P - Plan'},proj='P',answer=true,sideFails=false;
      var saveBtn={click:function(){saveOut=Promise.resolve(answer);}};
      var APP={mode:'web'};
      function binderOn(){return proj;}
      function saveGroupNames(){return ['P - Side'];}
      function flushDraftWrite(){}
      function draftGet(){return '{}';}
      function deckHomeOf(){return 'file';}
      function deckShownName(n){return n.replace('P - ','');}
      function permAsk(){return Promise.resolve(true);}
      function fileOwedWrite(){if(!sideFails) delete fileOwed['P - Side'];
        return Promise.resolve();}
      function toast(t){says.push(t);}
      """, """
      async function save(ok,bad,pr){
        says=[];answer=ok;sideFails=bad;proj=pr;saveGroup();
        await new Promise(function(y){setTimeout(y,10);});
        return says.slice();}
      r.good=await save(true,false,'P');
      r.linked=await save(true,false,'');
      r.mine=await save(false,false,'P');
      r.side=await save(true,true,'P');
      r.both=await save(false,true,'P');
    """)
    assert r["good"] == ["Saved the project “P”"]
    assert r["linked"] == ["Saved “Plan” and “Side”"]
    # its own Save has said why: nothing is said over that
    assert r["mine"] == []
    assert r["side"] == ["Saved the project “P”, but not “Side”: its file "
                         "could not be written"]
    assert r["both"] == ["Not saved: “Plan”, “Side”: their files could not "
                         "be written"]


def test_two_files_with_long_names_stay_two_files():
    """Names cut to one path would be one file in the record: the others
    were said to be added and are gone. The ending says what a file is."""
    long = "ocean_heat_content_north_atlantic_ensemble_mean_2020_" + "x" * 40
    names = [long + "1.png", long + "2.png", long + "refs.bib", long,
             long + "3", "images/" + long + "4.png", "a" * 80, "short.png",
             "short.png", "v." + "y" * 90]
    r = _run(("projPathNorm", "deviceSafe", "projFreePath", "projParent",
              "projBase", "projExt", "projJoin", "projFilesNorm",
              "projFromNorm"), (), """
      var PROJ_TYPES={png:'image/png',bib:'text/x-bibtex'};
      var names=""" + json.dumps(names) + """;
      """, """
      var files=[];
      names.forEach(function(n,i){
        files.push({id:'f'+i,
          path:projFreePath({files:files,dirs:[]},projPathNorm(n))});});
      r.norm=names.map(projPathNorm);r.files=files;
      r.kept=projFilesNorm(files);
      /* a name put together from a full one and its ending */
      r.made=projFreePath({files:[],dirs:[]},'images/'+names[6]+'.png');
    """)
    # the Python that reads the file makes the same names
    assert r["norm"] == [project_path(n) for n in names]
    kept = [f["path"] for f in r["kept"]]
    assert kept == [f["path"] for f in r["files"]]
    assert kept == [f["path"] for f in project_files(r["files"])]
    assert len({p.lower() for p in kept}) == len(names)
    assert all(len(x) <= 80 for p in kept for x in p.split("/"))
    assert [p.rsplit(".", 1)[-1] for p in kept[:3]] == ["png", "png", "bib"]
    assert kept[1].endswith(" 2.png")
    assert [f["type"] for f in r["kept"]][:3] == [
        "image/png", "image/png", "text/x-bibtex"]
    assert kept[7:9] == ["short.png", "short 2.png"]
    assert r["made"] == "images/" + "a" * 76 + ".png"


def test_a_file_taken_out_leaves_one_that_can_be_shown():
    r = _run(("binderRemove",), (), """
      var rec={name:'P',at:'Talk',members:[{deck:'Talk'},{deck:'Gone'},
        {deck:'P - Side',own:1}]};
      var pres={name:'Talk'},deckEl={hidden:false},binderCtx={name:'P'};
      var shown=[],here={Talk:1,'P - Side':1};
      function binderRec(){return rec;}
      function binderEdit(n,fn){fn(rec);}
      function binderMemberHere(d){return !!here[d];}
      function binderShow(d){shown.push(d);}
      function renderPresTabs(){} function renderFilm(){}
      """, """
      binderRemove('P','Talk');
      r.shown=shown;r.at=rec.at;r.left=rec.members.map(function(m){
        return m.deck;});
      pres.name='P - Side';here={};binderRemove('P','P - Side',true);
      r.none=[shown.length,binderCtx];
    """)
    # the linked file that is gone stays listed, and is not opened as an
    # empty one of its name
    assert r["shown"] == ["P - Side"] and r["at"] == "P - Side"
    assert r["left"] == ["Gone", "P - Side"]
    assert r["none"] == [1, None]


def test_after_a_delete_an_open_tab_comes_up_and_nothing_else():
    r = _run(("deckNext",), (), """
      var pres,binderCtx=null,deckEl={hidden:false},did=[],files=false;
      var tabs=[],kinds={Pics:'collection',Mine:'view'};
      function deckNone(){pres={name:'presentation'};}
      function status(){} function renderPresTabs(){did.push('tabs');}
      function histOnFiles(){return files;}
      function refresh(){did.push('files');}
      function openPresentationNames(){return tabs;}
      function presFacts(n){return {kind:kinds[n]||''};}
      function choosePresentation(n){did.push('open '+n);}
      function closeDeck(){did.push('home');}
      """, """
      function gone(o){pres={name:'Zed'};did=[];tabs=o||[];deckNext();
        return did.slice();}
      r.tab=gone(['Beta','Gamma','Pics','Mine']);
      r.none=gone([]);r.other=gone(['Pics']);
      deckEl.hidden=true;r.hidden=gone(['Beta']);deckEl.hidden=false;
      files=true;binderCtx={name:'P',under:'Zed'};
      r.files=gone(['Beta']);r.under=binderCtx.under;
    """)
    assert r["tab"] == ["open Gamma"]
    # no file is opened that nobody had open
    assert r["none"] == ["home"] and r["other"] == ["home"]
    # behind Home, and on a project's File control, the page stays
    assert r["hidden"] == ["tabs"]
    assert r["files"] == ["files"] and r["under"] == "presentation"
    assert "if(nm===pres.name) deckNext();" in lift_fn(
        assets.deck_js(), "deletePresByName")


def test_a_folder_that_refuses_the_file_is_not_said_to_hold_it():
    r = _run(("chooseSaveFolder",), (), """
      var canPickDir=true,saveTarget='browser',fileName='',lands=true;
      var pres={name:'Talk'},deckDirName='Talks',says=[];
      function requireName(){return true;}
      function pickSaveFolder(){return Promise.resolve({name:'Talks'});}
      function bindFile(){} function setTarget(){}
      function saveToFile(){return Promise.resolve(lands);}
      function toast(t){says.push(t);}
      """, """
      await chooseSaveFolder();r.saved=says;
      says=[];lands=false;await chooseSaveFolder();r.refused=says;
    """)
    assert r["saved"] == ["Presentations now save to Talks"]
    # the save has said what went wrong: nothing is said over that
    assert r["refused"] == []


def test_a_window_is_told_which_file_another_one_chose():
    """A window reads the files it knows as it loads. Not told of a change
    since, it would write a presentation it takes over into the file that
    held it before, or into a new one."""
    r = _run(("bindFile", "bindFileOf", "fileForget", "fileSync",
              "deckHomeOf", "winFileIn", "winRenamedIn"), (), """
      var LS={},meta={},HKEY='h',HKEYD='h::',HNKEY='hn',PFX='p',
        BINDER_AT_KEY='b',APP={mode:'web'},canPickFile=true;
      var fileOwed={},binderCtx=null,winHold='',winWatch='',winTaking='',
        winOthers={},deckEl={hidden:true};
      function lsGet(k){return k in LS?LS[k]:null;}
      function lsSet(k,v){LS[k]=v;} function lsDel(k){delete LS[k];}
      function idbPut(){return Promise.resolve();}
      function idbDel(){return Promise.resolve();}
      function deckMeta(n){return meta[n]||{};}
      function deckMetaSet(n,p){meta[n]=Object.assign(meta[n]||{},p);}
      function deckHomeNew(){return 'browser';}
      function renderTargetBtn(){} function renderSaveBtn(){}
      function status(){} function winTell(){} function winBar(){}
      function binderAtAll(){return {};} function winRedrawSoon(){}
      var fileHandles,fileHandle,fileName,fileFor,pres,deckDir,deckDirName,
        saveTarget,fileWaits='',fileReopen=null,msgs,projectPres=[];
      function winPost(m){msgs.push(m);}
      /* a window with `on` on screen, kept in the file `h` */
      function win(on,h){
        fileHandles={};if(h) fileHandles[on]=h;
        pres={name:on};fileFor=on;fileHandle=h||null;
        fileName=h?h.name:'';saveTarget=h?'file':'browser';
        deckDir=null;deckDirName='';msgs=[];}
      var was={name:'Talk'},now={name:'Moved'};
      """, """
      win('Talk',was);bindFile('Talk',now);
      var sent=msgs;
      win('Talk',was);sent.forEach(winFileIn);
      r.moved=[fileHandle.name,fileName,saveTarget,msgs.length];
      /* kept in this browser until the other window chose a file */
      win('Talk',null);sent.forEach(winFileIn);
      r.first=[fileHandle&&fileHandle.name,saveTarget];
      win('Side',was);sent.forEach(winFileIn);
      r.side=[fileHandle.name,fileHandles.Talk.name];
      /* a rename, whichever message comes first */
      r.renamed=[0,1].map(function(k){
        win('Talk',was);
        if(k) winFileIn({name:'Zebra',h:now});
        winRenamedIn('Talk','Zebra');
        if(!k) winFileIn({name:'Zebra',h:now});
        return [pres.name,fileHandle.name,Object.keys(fileHandles)];});
      /* what it knows of the local app's project file goes by the new name,
         once, whether or not the new one has come */
      r.known=[[{name:'Talk'}],[{name:'Zebra',n:2},{name:'Talk'}]].map(
        function(had){
          win('Side',null);projectPres=had;winRenamedIn('Talk','Zebra');
          return projectPres;});
      win('Talk',was);fileForget('Talk');sent=msgs;
      win('Side',null);fileHandles.Talk=was;sent.forEach(winFileIn);
      r.gone=Object.keys(fileHandles);
      winFileIn({dir:{name:'Talks'}});r.folder=[deckDir.name,deckDirName];
    """)
    # the same file in both, and nothing is sent back
    assert r["moved"] == ["Moved", "Moved", "file", 0]
    assert r["first"] == ["Moved", "file"]
    # the one on screen keeps its own when the message is about another
    assert r["side"] == ["Talk", "Moved"]
    assert r["renamed"] == [["Zebra", "Moved", ["Zebra"]]] * 2
    assert r["known"] == [[{"name": "Zebra"}], [{"name": "Zebra", "n": 2}]]
    # let go in one window: a new one of that name has no file yet
    assert r["gone"] == []
    assert r["folder"] == ["Talks", "Talks"]
    deck = assets.deck_js()
    gone = lift_fn(deck, "deletePresByName")
    assert "winPost({t:'file',name:nm,h:null});" in gone
    assert "winPost({t:'gone',name:nm});" in gone
    assert "winPost({t:'file',dir:d});" in lift_fn(deck, "pickSaveFolder")
    assert "else if(m.t==='file') winFileIn(m);" in lift_fn(
        deck, "winMessage")
