"""Everything kept only in this browser goes to the computer in one press.

A file kept only in the browser goes when its data is cleared. Home shows
one button while there is any such file: into the default folder where the
browser can write to one, beside the notebooks in the app, and as one .zip
anywhere else, which opens again. What is listed, what the button says, the
names in the .zip and what comes out of it are functions, run here; the
folder and the .zip there and back are driven in a real browser
(JUNOVIEW_BROWSER_TESTS=1).
"""

from __future__ import annotations

import json
import os
import re
import zipfile

import pytest

import test_notes_rows_in_a_browser as _rows
from decks_browser_helpers import INIT
from helpers_js import lift_fn, run_json
from junoview import assets

site = _rows.site
browser = _rows.browser

in_a_browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

DECK = assets.deck_js()


def _lift(*names: str) -> str:
    return "\n".join(lift_fn(DECK, n) for n in names) + "\n"


# a library: where each file is kept, and what is in the projects
LIBRARY = """
  var FACTS={
    Here:{},There:{},Waiting:{},Refused:{},Shared:{},
    P:{kind:'binder',own:['P - Talk'],members:['P - Talk','There']},
    'P - Talk':{},
    Q:{kind:'binder',own:['Q - Talk'],members:['Q - Talk']},'Q - Talk':{},
    Practice:{kind:'binder',own:[],members:[]}};
  var AT={There:'file',Waiting:'waiting',Refused:'file'};
  var fileOwed={Refused:'wait',There:1},fileWaits='',pres=null;
  var gdRun={proj:'Practice'};
  function draftNames(){return Object.keys(FACTS);}
  function presFacts(n){return FACTS[n]?Object.assign({name:n},FACTS[n]):null;}
  function folderIsOne(n){return n==='P'||n==='Q';}
  function folderDiskName(n){return n==='Q'?'Q.junoview':'';}
  function deckWhere(n){return {kind:AT[n]||'browser'};}
  function liveCopiesOff(n){return n==='Shared';}
"""


def test_what_is_only_in_this_browser():
    """A project goes with the files in it, one saved already is left out,
    and so are a shared presentation with copies off and a guide's practice
    project. A file whose folder refused the last write is owed still."""
    got = run_json(LIBRARY + _lift("evrList", "evrNot", "evrOwed")
                   + "console.log(JSON.stringify(evrList()));")
    assert got == [{"name": "Here", "proj": False},
                   {"name": "Waiting", "proj": False},
                   {"name": "Refused", "proj": False},
                   {"name": "P", "proj": True}]


def test_the_button_says_where_and_goes_when_there_is_nothing_to_save():
    got = run_json("""
      var evrOn=false,draftsLoaded=true,APP={mode:'web'},canPickDir=true;
      var deckDirName='',list=[1,2],def='browser';
      function evrList(){return list;}
      function defaultSaveTarget(){return def;}
      """ + _lift("evrWay", "evrSays") + """
      var out=[];
      function say(){var s=evrSays();out.push(s&&[s.words,s.tip]);}
      say();
      deckDirName='Talks';say();
      deckDirName='';canPickDir=false;list=[1];say();
      APP.mode='app';say();
      list=[];say();
      list=[1];draftsLoaded=false;say();
      console.log(JSON.stringify(out));""")
    assert got == [
        ["Save everything to a folder", "2 files are kept only in this browser"],
        ["Save everything to Talks", "2 files are kept only in this browser"],
        ["Download everything", "1 file is kept only in this browser"],
        ["Save everything to the notebooks’ folder",
         "1 file is kept only in this browser"],
        None, None]


def test_two_files_of_one_name_are_two_in_the_zip():
    got = run_json(_lift("evrZipName") + """
      var u={};
      console.log(JSON.stringify(['Talk.junoview.html','talk.junoview.html',
        'Talk.junoview.html','Other.junoview.html'].map(function(n){
          return evrZipName(u,n);})));""")
    assert got == ["Talk.junoview.html", "talk 2.junoview.html",
                   "Talk 3.junoview.html", "Other.junoview.html"]


def test_only_what_is_not_here_is_added():
    """References, templates and styles: by their id, and nothing here is
    taken away. Of one brand kit in both, the newer is kept."""
    got = run_json(_lift("xtraNew") + """
      var have=[{id:'a',v:1},{id:'b',v:5}];
      var come=[{id:'a',v:2},{id:'b',v:4},{id:'c',v:1}];
      function ids(l){return l.map(function(x){return x.id;});}
      console.log(JSON.stringify([ids(xtraNew(have,come)),
        ids(xtraNew(have,come,function(a,b){return a.v>b.v;})),
        ids(xtraNew([],null))]));""")
    assert got == [["c"], ["a", "c"], []]


def test_a_store_that_does_not_answer_writes_no_empty_file():
    """The browser's store failing is not the same as nothing in it."""
    got = run_json("""
      var XTRA_KIND='k',RL_KEY='r',KIT_KEY='k',TPL_KEY='t',LB_TPL_KEY='l';
      var broken=false;
      function idbGet(k){return broken&&k==='t'
        ?Promise.reject(new Error('no'))
        :Promise.resolve(k==='r'?'@article{A,}':k==='k'?'[{"id":"x"}]':null);}
      function libData(){return {styleSets:[],colourThemes:[],layouts:[1]};}
      """ + _lift("xtraObj") + """
      (async function(){
        var a=await xtraObj(),b='wrote';
        broken=true;
        try{await xtraObj();}catch(e){b='refused';}
        console.log(JSON.stringify([a.refs,a.kits.length,a.templates,
          a.layouts,b]));})();""")
    assert got == ["@article{A,}", 1, [], [1], "refused"]


# the .zip as it is read: what is in it, and what is here already
OPEN = """
  var log=[],answer='',pres=null,XTRA_KIND='xk',asked=null;
  var HERE={Same:'1',Old:'1','P - Talk':'1',P:'1'};
  function flushTextEdits(){} function flushDraftWrite(){}
  function filesReady(){return Promise.resolve();}
  function normPres(p){return p;}
  function parseDeckText(t){return JSON.parse(t);}
  function evrHere(n){return HERE[n]||null;}
  function sameDeck(h,p){return h===p.v;}
  function evrDiffer(l){asked=l;return Promise.resolve(l.length?answer:'keep');}
  function evrKeepOld(l,f){
    log.push('kept old: '+l.join()+' before '+f);return Promise.resolve();}
  function evrOwe(n){log.push('owed: '+n);}
  function folderUndoPush(t,l){log.push('undo: '+t+' '+l.join());}
  function toastUndo(){} function fdpUndoThis(){}
  var deckEl={hidden:true};
  function importDeckText(t,s,c,q){log.push('in '+c+' '+q);return 1;}
  function isBinderPres(p){return p.kind==='binder';}
  function binderNorm(p){return p;}
  function folderIsOne(n){return n==='P';}
  function binderRec(){return {name:'P',members:[{deck:'P - Talk'}]};}
  function xtraTake(){log.push('extras');return Promise.resolve(3);}
  function deckHomesBoot(){} function evrHome(){} function renderPresTabs(){}
  var said=null;function toast(t){said=t;}
  var FILES={};
  function dxiUnzip(b){return b==='bad'?Promise.reject(new Error('x'))
    :Promise.resolve(FILES);}
  var D=function(){return {n:Array.prototype.slice.call(arguments)};};
  function one(n,v){return {name:n,v:v,slides:[1]};}
  function txt(){return new TextEncoder().encode(JSON.stringify(
    {presentations:Array.prototype.slice.call(arguments)}));}
  function file(b){return {name:'all.zip',
    arrayBuffer:function(){return Promise.resolve(b||'ok');}};}
"""


def test_a_zip_is_opened_with_one_question_for_all_of_it():
    got = run_json(OPEN + _lift("evrDecksIn", "binderInFile", "evrSwap",
                                "evrOpen") + """
      (async function(){
        var out=[];
        async function go(a,b){answer=a;log=[];asked=null;said=null;
          var n=await evrOpen(file(b));out.push([n,asked,log,said]);}
        await go('','bad');
        await go('');
        FILES={'a/x.png':new Uint8Array(3),'n.json':new TextEncoder()
          .encode('{"hello":1}')};
        await go('');
        /* the same file, a new one, one that differs, and a project whose
           talk differs */
        var P={name:'P',kind:'binder',slides:[],v:'1',
          members:[{deck:'P - Talk',own:1}]};
        FILES={'Same.junoview.html':txt(one('Same','1')),
          'New.junoview.html':txt(one('New','1')),
          'Old.junoview.html':txt(one('Old','2')),
          'P.junoview.html':txt(one('P - Talk','2'),P),
          '__MACOSX/Old.junoview.html':txt(one('Junk','1')),
          'Refs.json':new TextEncoder().encode('{"kind":"xk"}')};
        await go('');await go('replace');await go('keep');
        FILES={'Same.junoview.html':txt(one('Same','1'))};
        await go('');
        console.log(JSON.stringify(out));})();""")
    assert got[0] == [0, None, [], "Could not read all.zip"]
    assert got[1] == [0, None, [], "That .zip holds no Junoview files"]
    assert got[2] == [0, None, [], "That .zip holds no Junoview files"]
    skip, swap, both, same = got[3:]
    # a project is asked about and counted once, as itself
    assert skip[1] == swap[1] == both[1] == ["Old", "P"]
    assert skip[0] == 1 and skip[3] == "Opened 1 file from all.zip"
    assert skip[2] == ["in  true"] * 4 + ["extras"]
    # what is replaced is kept as a version first, and its file is written;
    # a project that is replaced is one step for File control's Undo
    assert swap[2] == (["kept old: Old,P - Talk,P before all.zip",
                        "undo: Opening of “all.zip” Old,P - Talk,P"]
                       + ["in replace true"] * 4
                       + ["owed: Old", "owed: P - Talk", "owed: P", "extras"])
    assert swap[0] == 3 and swap[3] == "Opened 3 files from all.zip"
    assert both[2] == ["in keep true"] * 4 + ["extras"] and both[0] == 3
    assert same == [0, [], ["in keep true"],
                    "Everything in all.zip is here already"]


def test_a_project_is_told_from_another_of_the_same_name():
    got = run_json("""
      function binderNorm(p){return p;}
      """ + _lift("binderSig") + """
      var a={members:[{deck:'P - A',loc:''},{deck:'P - B',loc:'wk1'}],
        dirs:['x','y'],at:'P - A',
        files:[{id:'b',path:'refs.bib',size:3,text:'one'},
          {id:'m',path:'map.png',size:9}],
        pnotes:{'f:m':[{id:'n',name:'Notes',text:'Too dark'}]},
        albums:[{id:'al',name:'Best',pics:['m']}]};
      function but(o){return Object.assign({},a,o);}
      var s=binderSig(a);
      console.log(JSON.stringify([
        /* the order it lists them in, and the file open last */
        binderSig(but({members:a.members.slice().reverse(),at:'P - B',
          dirs:['y','x']}))===s,
        /* its pictures under other ids, and a note opened and left empty */
        binderSig(but({files:[a.files[0],{id:'q',path:'map.png',size:9}],
          pnotes:{'f:q':[{id:'z',name:'Notes',text:'Too dark'},
            {id:'y',name:'More',text:''}],
            's:1a':[{id:'x',name:'Notes',text:''}]},
          albums:[{id:'zz',name:'Best',pics:['q']}]}))===s,
        binderSig(but({members:a.members.slice(0,1)}))===s,
        binderSig(but({files:[a.files[1],
          {id:'b',path:'refs.bib',size:4,text:'four'}]}))===s,
        /* as long as it was, and not the same words */
        binderSig(but({files:[a.files[1],
          {id:'b',path:'refs.bib',size:3,text:'two'}]}))===s,
        binderSig(but({pnotes:{}}))===s,
        binderSig(but({albums:[{id:'al',name:'Best',pics:[]}]}))===s,
        binderSig(but({shows:[{name:'Short'}]}))===s]));""")
    assert got == [True, True] + [False] * 6


def test_every_way_of_opening_a_file_takes_the_zip():
    page = assets.page_template()
    for name in ("fileinput", "deckfile", "openimportfile"):
        tag = re.search(f'<input[^>]*id="{name}"[^>]*>', page)
        assert tag and ".zip" in tag.group(0), name
    app = assets.app_js()
    # a drop, and Open's own list
    assert "files.filter(function(f){return isZipPath(f.name);})" in app
    assert "} else if(isZipPath(f.name)){" in app
    # and the editor's own Open, both kinds of picker
    assert "if(evrIsZip(f.name)) return evrOpen(f);" in DECK
    assert "if(evrIsZip(nm)) return evrOpen(f);" in DECK
    assert "'application/zip':['.zip']" in DECK


# ---- in a browser ----
FOLDER = ("window.showDirectoryPicker=function(){return navigator.storage"
          ".getDirectory().then(function(r){return r.getDirectoryHandle("
          "'Talks',{create:true});});};")
NO_FOLDER = ("window.showDirectoryPicker=undefined;"
             "window.showSaveFilePicker=undefined;")
NAMES = "SemApp.deckNames().map(d=>d.name+':'+d.slides)"
SAID = "document.getElementById('deck-toast').textContent"
BUTTON = """(()=>{const b=document.getElementById('welcome-saveall');
  return b.hidden?null:b.textContent.trim();})()"""
TREE = """async()=>{const r=await navigator.storage.getDirectory(),out=[];
  async function walk(d,p){for await(const h of d.values()){
    if(h.kind==='file') out.push(p+h.name);
    else await walk(h,p+h.name+'/');}}
  await walk(r,'');return out.sort();}"""
A_TALK = {"name": "Talk A", "slides": [{"title": "One"}, {"title": "Two"}]}
A_PROJECT = [
    {"name": "P - Intro", "slides": [{"title": "Hello"}]},
    {"name": "P", "kind": "binder", "slides": [], "one": 1, "dirs": ["pics"],
     "members": [{"deck": "P - Intro", "own": 1}],
     "files": [{"id": "r1", "path": "refs.bib", "type": "text/x-bibtex",
                "text": "@article{A2020,title={T}}", "size": 25}]}]


def _page(browser, site, init):
    ctx = browser.new_context(viewport={"width": 1300, "height": 760},
                              accept_downloads=True)
    ctx.add_init_script(INIT + "try{localStorage.setItem('junoview:intro',"
                        "'1');}catch(e){}" + init)
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda r: r.fulfill(status=404, body=""))
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(site)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    pg.wait_for_timeout(800)
    return ctx, pg, errors


def _library(pg):
    for decks in ([A_TALK], A_PROJECT):
        pg.evaluate("t=>window.SemDeckImport(t,false)",
                    json.dumps({"junoview": 1, "presentations": decks}))
        pg.wait_for_timeout(500)
    pg.evaluate("SemDeckRefs.put('Smith2020',{type:'article',"
                "title:'Sea ice',author:'Smith, A',year:'2020'})")
    pg.evaluate("SemApp.goHome(true)")
    pg.wait_for_function(BUTTON, timeout=8000)


def _open(pg, box, path):
    pg.evaluate("document.getElementById('deck-toast').textContent=''")
    with pg.expect_file_chooser() as fc:
        pg.evaluate("i=>document.getElementById(i).click()", box)
    fc.value.set_files(str(path))
    pg.wait_for_function(SAID + "||!document.getElementById('ask-dlg').hidden",
                         timeout=15000)
    pg.wait_for_timeout(300)


@in_a_browser
def test_everything_goes_into_a_folder(browser, site):
    ctx, pg, errors = _page(browser, site, FOLDER)
    assert pg.evaluate(BUTTON) is None
    _library(pg)
    assert pg.evaluate(BUTTON) == "Save everything to a folder"
    pg.click("#welcome-saveall")
    pg.wait_for_function(SAID + "==='Saved 2 files to Talks'", timeout=20000)
    assert pg.evaluate(TREE) == [
        "Talks/Junoview references, templates and styles.json",
        "Talks/P.junoview/Intro.junoview.html",
        "Talks/P.junoview/group.junoview.html",
        "Talks/P.junoview/refs.bib",
        "Talks/Talk A.junoview.html"]
    # nothing is only here now, so the button is gone, and each says so
    assert pg.evaluate(BUTTON) is None
    rows = pg.evaluate("[...document.querySelectorAll('#welcome-all "
                       ".recent-sub')].map(e=>e.textContent)")
    assert not [r for r in rows if "browser" in r], rows
    # a file changed after that is written to its own file
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    assert pg.evaluate("document.querySelectorAll('.nf-where').length") == 0
    assert not errors, errors
    ctx.close()


@in_a_browser
def test_the_zip_goes_there_and_back(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, NO_FOLDER)
    _library(pg)
    assert pg.evaluate(BUTTON) == "Download everything"
    with pg.expect_download(timeout=20000) as d:
        pg.click("#welcome-saveall")
    assert d.value.suggested_filename == "Junoview files.zip"
    whole = tmp_path / "all.zip"
    d.value.save_as(str(whole))
    with zipfile.ZipFile(whole) as z:
        assert z.testzip() is None
        assert sorted(z.namelist()) == [
            "Junoview references, templates and styles.json",
            "P.junoview.html", "Talk A.junoview.html"]
    # opened where it came from: nothing to add, nothing asked
    _open(pg, "deckfile", whole)
    assert pg.evaluate(SAID) == "Everything in all.zip is here already"
    # one that differs is asked about, and both can stay
    other = tmp_path / "other.zip"
    with zipfile.ZipFile(other, "w") as z:
        z.writestr("Talk A.junoview.html", json.dumps(
            {"junoview": 1, "presentations": [
                dict(A_TALK, slides=[{"title": "New"}] * 3)]}))
    _open(pg, "deckfile", other)
    assert "is already here" in pg.evaluate(
        "document.getElementById('ask-t').textContent")
    pg.click("#ask-alt")
    pg.wait_for_function(SAID + ".indexOf('Opened 1 file')===0",
                         timeout=8000)
    assert pg.evaluate(NAMES) == ["P:0", "P - Intro:1", "Talk A:2",
                                  "Talk A-2:3"]
    assert not errors, errors
    ctx.close()
    # and in a browser that has none of them, all of it is there
    ctx, pg, errors = _page(browser, site, NO_FOLDER)
    pg.evaluate("SemApp.goHome(true)")
    _open(pg, "openimportfile", whole)
    assert pg.evaluate(SAID) == "Opened 2 files from all.zip"
    assert pg.evaluate(NAMES) == ["P:0", "P - Intro:1", "Talk A:2"]
    assert pg.evaluate("Object.keys(SemDeckRefs.entries())") == ["Smith2020"]
    assert not errors, errors
    ctx.close()
