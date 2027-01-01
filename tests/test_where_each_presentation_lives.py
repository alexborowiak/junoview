"""Every presentation remembers where it lives, and Recent says so.

Recent and the library used to list names only, and where a deck saved to was
one setting for every deck beside one remembered file handle. Each deck now
keeps a small record (its home, its file's name, when it was last edited,
saved and opened) and its own file handle, and every row that lists decks
prints where each lives and when.

The record, the "where" and the "home" run here against stubs: which home a
deck gets back is a decision, and a substring cannot check a decision.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets


def _run(fns: tuple[str, ...], script: str):
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    src = assets.deck_js()
    pre = "\n".join(lift_fn(src, f) for f in fns) + "\n"
    stub = """
      var store={},DECK_META_KEY='sempres:web:/:deck-meta';
      function lsGet(k){return store.hasOwnProperty(k)?store[k]:null;}
      function lsSet(k,v){store[k]=v;return true;}
    """
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(stub + pre + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


_META = ("deckMetaAll", "deckMeta", "deckMetaSet", "deckMetaMove",
         "deckMetaDrop")


def test_a_record_is_written_merged_moved_and_dropped():
    got = _run(_META, """
      deckMetaSet('talk',{home:'file',file:'talk.junoview.html'});
      deckMetaSet('talk',{edited:5});
      deckMetaSet('talk',{file:null});                /* null deletes */
      var a=deckMeta('talk');
      deckMetaMove('talk','Talk (final)');
      var b=[deckMeta('talk'),deckMeta('Talk (final)')];
      deckMetaDrop('Talk (final)');
      store[DECK_META_KEY]='not json';                /* never throws */
      console.log(JSON.stringify({a:a,b:b,c:deckMetaAll()}));
    """)
    assert got["a"] == {"home": "file", "edited": 5}
    assert got["b"] == [{}, {"home": "file", "edited": 5}]
    assert got["c"] == {}


def test_where_a_deck_lives_is_read_in_the_order_it_is_true():
    """Its own file first; the project, a notebook it rides in; then this
    browser, which is where every other deck's only copy is.

    The default is not read here: a deck's home is on its record, and a deck
    whose home (a file, the project) does not hold it yet is "waiting" and
    says where it is and where it is going."""
    got = _run(_META + ("deckWhere",), """
      var fileHandles={f:{name:'f.junoview.html'}};
      var projectPres=[{name:'p'}],nbPres=[{name:'n',origin:'analysis'}];
      var APP={mode:'web'},deckDirName='';
      function defaultSaveTarget(){throw new Error('read the default');}
      deckMetaSet('m',{file:'moved.junoview.html'});  /* no handle now */
      deckMetaSet('b',{home:'browser'});
      deckMetaSet('w',{home:'file'});
      deckMetaSet('q',{home:'project'});
      var out={};
      ['f','m','p','n','b','x','w','q'].forEach(function(k){
        out[k]=deckWhere(k);});
      deckDirName='Talks';                            /* a folder is set */
      out.x2=deckWhere('x');out.b2=deckWhere('b');out.w2=deckWhere('w');
      APP.mode='app';out.q2=deckWhere('q');
      console.log(JSON.stringify(out));
    """)
    assert got["f"] == {"kind": "file", "text": "f.junoview.html"}
    # a file it was saved to is remembered by name even without a handle
    assert got["m"] == {"kind": "file", "text": "moved.junoview.html"}
    # a project is the file tree; this is the desktop app's file beside the
    # notebooks
    assert got["p"] == {"kind": "project",
                        "text": "in the notebooks\u2019 folder"}
    assert got["n"] == {"kind": "notebook", "text": "in analysis"}
    assert got["b"] == {"kind": "browser", "text": "this browser"}
    assert got["x"] == {"kind": "browser", "text": "this browser"}
    # a folder chosen since changes nothing about a deck kept here
    assert got["x2"] == {"kind": "browser", "text": "this browser"}
    assert got["b2"] == {"kind": "browser", "text": "this browser"}
    # a deck whose home is a file it has not got yet says so, by name
    assert got["w"] == {"kind": "waiting",
                        "text": "this browser, not yet in a file"}
    assert got["w2"] == {"kind": "waiting",
                         "text": "this browser, not yet in Talks"}
    # the project is a home only in the app
    assert got["q"] == {"kind": "browser", "text": "this browser"}
    assert got["q2"] == {
        "kind": "waiting",
        "text": "this browser, not yet in the notebooks\u2019 folder"}


def test_each_deck_saves_where_it_lives():
    """The destination follows the deck: its recorded home, else the file
    it has a handle to, else the home a new deck is given (the default, but
    this browser for a file default with no folder to make files in), each
    only where this page can save there."""
    got = _run(_META + ("deckHomeOf", "deckHomeNew"), """
      var fileHandles={h:{name:'h.junoview.html'}},canPickFile=true;
      var APP={mode:'web'},DEFAULT='browser',deckDirName='Talks';
      function defaultSaveTarget(){return DEFAULT;}
      deckMetaSet('file-deck',{home:'file'});
      deckMetaSet('here',{home:'browser'});
      deckMetaSet('proj',{home:'project'});
      var out={};
      ['file-deck','here','h','proj','new'].forEach(function(k){
        out[k]=deckHomeOf(k);});
      DEFAULT='file';out.new_with_folder=deckHomeOf('new');
      out.here_with_folder=deckHomeOf('here');
      deckDirName='';out.new_file_no_folder=deckHomeOf('new');
      deckDirName='Talks';
      canPickFile=false;out.no_picker=deckHomeOf('file-deck');
      out.no_picker_handle=deckHomeOf('h');
      console.log(JSON.stringify(out));
    """)
    assert got["new_file_no_folder"] == "browser"
    assert got["file-deck"] == "file"
    assert got["here"] == "browser"
    assert got["h"] == "file"                  # a handle is a home
    assert got["proj"] == "browser"            # no project outside the app
    assert got["new"] == "browser"
    assert got["new_with_folder"] == "file"
    assert got["here_with_folder"] == "browser"
    assert got["no_picker"] == "file"          # the default, not the record
    assert got["no_picker_handle"] == "file"


def test_a_row_says_where_when_and_how_long():
    got = _run(("deckRowWords", "histWhen"), """
      var now=Date.now();
      console.log(JSON.stringify([
        deckRowWords({where:'talk.junoview.html',at:now-120000,slides:12}),
        deckRowWords({where:'this browser',at:now,slides:1}),
        deckRowWords({where:'this project',slides:0}),
        deckRowWords(null),
        deckRowWords({where:'this browser',slides:9,at:now,opened:now,
          edited:now-7200000}),
        deckRowWords({where:'this browser',slides:1,at:now,opened:now,
          edited:0})]));
    """)
    assert got[0] == "12 slides, 2 min ago, talk.junoview.html"
    assert got[1] == "1 slide, just now, this browser"
    assert got[2] == "0 slides, this project"
    assert got[3] == ""
    # when says what happened then: changed two hours ago, though it was
    # opened a moment ago; one only ever opened says opened
    assert got[4] == "9 slides, edited 2 h ago, this browser"
    assert got[5] == "1 slide, opened just now, this browser"


def test_a_logbook_never_laid_out_has_no_page_count():
    got = _run(("deckRowWords", "kindCount"), """
      console.log(JSON.stringify([
        deckRowWords({kind:'logbook',slides:0,where:'this browser'}),
        deckRowWords({kind:'logbook',slides:3,where:'this browser'}),
        deckRowWords({kind:'notes',slides:0,where:'this browser'})]));
    """)
    assert got == ["this browser", "3 pages, this browser",
                   "0 notes, this browser"]


def test_a_project_was_used_when_a_file_in_it_was():
    """Home's Recent first puts a project where the work in it puts it, and
    its row says when that was."""
    got = _run(("folderList", "nameCmp", "histWhen"), """
      var now=Date.now(),h=3600000,
        meta={Old:{opened:now-90*h},'Old - Talk':{opened:now-9*h},
          Talk:{opened:now-2*h,edited:now-5*h}},
        facts={Old:{kind:'binder',members:['Old - Talk','Old - Log']},
          New:{kind:'binder',members:['Talk']},Idle:{kind:'binder'},
          Talk:{kind:''}};
      function savedNameList(){return Object.keys(facts);}
      function draftNames(){return ['Old'];}
      function presFacts(n){return facts[n];}
      function pinnedPresentationNames(){return ['Idle'];}
      function folderDiskName(){return '';}
      function deckMetaAll(){return meta;}
      function binderRec(n){return n==='Old'?{files:[1,2]}:{};}
      function deckWhere(){return {kind:'browser'};}
      console.log(JSON.stringify(folderList().map(function(f){
        return [f.name,f.words,f.at?Math.round((now-f.at)/h):0];})));
    """)
    assert got == [
        ["Idle", "0 files, in this browser", 0],
        ["New", "1 file, edited 5 h ago, in this browser", 2],
        ["Old", "4 files, opened 9 h ago, in this browser", 9]]


def test_a_notebooks_row_says_which_folder_and_when():
    """Two notebooks of one name are told apart by where they are."""
    from test_gestures_do_only_what_shows import _run as run
    got = run(assets.app_js(), ["nbRowWords", "svAgo", "ghFromUrl",
                                "localKeyName", "isUrl"],
              "var LOCAL_KEY='local:';", """
var now=Date.now();
console.log(JSON.stringify([
  nbRowWords('/home/me/climate/analysis.ipynb',now-7200000),
  nbRowWords('C:\\\\work\\\\rain\\\\analysis.ipynb',now),
  nbRowWords('analysis.ipynb',0),
  nbRowWords('https://github.com/me/repo/blob/main/a/b.ipynb',0),
  nbRowWords('https://raw.githubusercontent.com/me/repo/main/b.ipynb',0),
  nbRowWords('https://example.org/x/b.ipynb',now-300000),
  nbRowWords('local:b.ipynb',0)]));
""")
    assert got == ["opened 2 h ago, in climate", "opened just now, in rain",
                   "", "in me/repo", "in me/repo",
                   "opened 5 min ago, from example.org",
                   "from this computer"]


# ------------------------------------------------------------ the wiring


def test_nothing_kept_beside_the_drafts_is_mistaken_for_one(out):
    """draftsLoadLocal reads every PFX key in localStorage as an old
    draft unless draftMeta names it, moves it into the store and deletes
    it: the record would come back as a presentation called "deck-meta",
    and the file each project showed last would be forgotten at every
    load. So every key the code keeps under PFX must be named there."""
    import re
    src = assets.deck_js()
    meta = re.search(r"var DRAFT_META=\{(.*?)\};", src, re.S)
    assert meta
    named = set(re.findall(r"'([a-z0-9-]+)':1", meta.group(1)))
    fn = src.split("  function draftMeta(nm){")[1].split("\n  }")[0]
    prefixes = re.findall(r"nm\.indexOf\('([a-z0-9:-]+)'\)===0", fn)
    kept = set(re.findall(r"PFX\+'([a-z0-9:-]+)'", src))
    assert {"last", "deck-meta", "binder-at", "proj-tabs"} <= kept
    for k in kept:
        assert k in named or any(k.startswith(p) for p in prefixes), k
    # ...and one an older build moved into the store is dropped from it,
    # unless it is a file of that name
    db = src.split("  function draftsLoadDb(n){")[1].split("\n  }")[0]
    assert ("        if(!nm){\n"
            "          idbDel(r.key,'drafts').catch(function(){});\n"
            "          if(!draftIsFile(r.value)||DRAFTS[raw]!=null) return;"
            ) in db


def test_every_deck_keeps_its_own_handle(out):
    bind = out.split("  function bindFile(name,h){")[1].split("\n  }\n")[0]
    assert "        idbPut(HKEYD+fileFor,h).catch(function(){});" in bind
    assert "        idbDel(HKEYD+fileFor).catch(function(){});" in bind
    assert "  var HKEYD=HKEY+'::';" in out
    boot = out.split("  function fileHandlesBoot(){")[1].split("\n  }\n")[0]
    assert "r.key.indexOf(HKEYD)!==0" in boot
    assert "    fileHandlesBoot();" in out
    # a rename moves it and a delete drops it
    assert "    if(h) idbPut(HKEYD+nm,h).catch(function(){});" in out
    dele = out.split("  function deletePresByName(nm,shown){")[1].split(
        "\n  }\n")[0]
    assert "    idbDel(HKEYD+nm).catch(function(){});" in dele


def test_the_destination_follows_the_deck(out):
    sync = out.split("  function fileSync(){")[1].split("\n  }\n")[0]
    assert "    var home=deckHomeOf(nm);" in sync
    assert "      saveTarget=home;" in sync
    tgt = out.split("  function setTarget(t,own){")[1].split("\n  }\n")[0]
    assert "    if(pres&&pres.name) deckMetaSet(pres.name,{home:t});" in tgt


def test_every_save_and_open_is_stamped(out):
    # only a deck the save carried
    assert ("    if(sent) deckMetaSet(savedName,{saved:Date.now(),"
            "home:'project'});") in out
    assert ("            deckMetaSet(savedName,{saved:Date.now(),home:'file',"
            in out)
    assert "    deckMetaSet(name,{opened:Date.now()});" in out
    assert "    deckMetaSet(pres.name||'untitled',{edited:Date.now()," in out


def test_the_rows_print_it(out):
    lib = out.split("  function presentationLibraryRow(p,click){")[1] \
        .split("\n  }\n")[0]
    assert "    sub.textContent=deckRowWords(p)" in lib
    js = assets.app_js()
    assert "      var words=APP.deckRowWords?APP.deckRowWords(p):'';" in js
    assert "    window.SemApp.deckRowWords=deckRowWords;" in out
