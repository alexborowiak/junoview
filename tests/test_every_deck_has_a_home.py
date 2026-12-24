"""Every presentation has a home from the moment it is kept.

A deck's record carries where it is kept, written when the deck is first
kept. Without it the place is read from the current default, so changing
the default (choosing a folder for one deck, or remembering the folder at
the next visit) would turn every deck kept in this browser into "not
saved yet". A deck made under a folder default after a reload, when the
folder's grant has lapsed, would be written nowhere.

Decks stored without a home are given one at boot, and a deck whose home
does not hold it yet goes there wherever nobody has to be asked. The
decisions run here against stubs;
tests/test_every_deck_has_a_home_in_a_browser.py drives the same story in
Chromium.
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
      var DRAFT_META={'last':1,'deck-meta':1};
      function lsGet(k){return store.hasOwnProperty(k)?store[k]:null;}
      function lsSet(k,v){store[k]=v;return true;}
      var fileHandles={},projectPres=[],nbPres=[];
      var APP={mode:'web'},deckDirName='',DEFAULT='browser';
      function defaultSaveTarget(){return DEFAULT;}
    """
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(stub + pre + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


_HOME = ("deckMetaAll", "deckMeta", "deckMetaSet", "deckWhere",
         "deckHomeNew", "deckHomeKeep")


def test_a_default_changed_later_moves_no_deck():
    """A deck kept while this browser was the default stays "this browser"
    after a folder is chosen for another deck, and is not "not saved yet".
    A deck kept after the folder was chosen is given the folder."""
    got = _run(_HOME, """
      var out={};
      out.first=deckHomeKeep('kept here');
      DEFAULT='file';deckDirName='Talks';      /* a folder for another */
      out.where_old=deckWhere('kept here');
      out.again=deckHomeKeep('kept here');     /* a home is given once */
      out.new_one=deckHomeKeep('made after');
      out.where_new=deckWhere('made after');
      out.homes=[deckMeta('kept here').home,deckMeta('made after').home];
      /* a deck with a file, or in the project's list, has its home */
      deckMetaSet('in a file',{file:'x.junoview.html'});
      fileHandles['by handle']={name:'h.junoview.html'};
      projectPres=[{name:'in the project'}];
      out.others=['in a file','by handle','in the project'].map(
        function(n){return deckHomeKeep(n);});
      out.other_homes=['in a file','by handle','in the project'].map(
        function(n){return deckMeta(n).home||null;});
      console.log(JSON.stringify(out));
    """)
    assert got["first"] is True
    assert got["where_old"] == {"kind": "browser", "text": "this browser"}
    assert got["again"] is False
    assert got["new_one"] is True
    # made after the folder: going there, and its row says so in words
    assert got["where_new"] == {"kind": "waiting",
                                "text": "this browser, not yet in Talks"}
    assert got["homes"] == ["browser", "file"]
    assert got["others"] == [False, False, False]
    assert got["other_homes"] == [None, None, None]


def test_the_home_a_new_deck_is_given():
    """The default -- but a file default with no folder to make files in
    cannot place a deck without a dialog, which an autosave never opens,
    so that deck is kept in this browser and says so."""
    got = _run(_HOME, """
      var out={};
      out.browser=deckHomeNew();
      DEFAULT='file';out.file_no_folder=deckHomeNew();
      deckDirName='Talks';out.file_folder=deckHomeNew();
      DEFAULT='project';out.project=deckHomeNew();
      console.log(JSON.stringify(out));
    """)
    assert got == {"browser": "browser", "file_no_folder": "browser",
                   "file_folder": "file", "project": "project"}


def test_a_remembered_folder_is_the_default_only_until_you_say_otherwise():
    """A remembered folder makes local the default only until "This
    browser" is chosen explicitly.

    It is read from the folder's name, so the answer is the same before
    the handle comes back as after, and an explicit "This browser" stands.
    """
    got = _run(("defaultSaveTarget",), """
      /* the lifted defaultSaveTarget comes after the stub's, so it wins */
      var TGKEY='semopts:web:/:savetarget',canPickFile=true;
      var out={};
      out.nothing=defaultSaveTarget();
      deckDirName='Talks';out.folder=defaultSaveTarget();
      store[TGKEY]='browser';out.chose_browser=defaultSaveTarget();
      delete store[TGKEY];APP.mode='app';out.app=defaultSaveTarget();
      console.log(JSON.stringify(out));
    """)
    assert got == {"nothing": "browser", "folder": "file",
                   "chose_browser": "browser", "app": "project"}


def test_the_boot_gives_every_kept_deck_a_home():
    """Decks stored without a home on record are given one once the store
    has answered, by the same rule as a new deck, and those waiting are
    sent on (deckHomesOwe)."""
    got = _run(_HOME + ("deckHomesBoot",), """
      var DRAFTS={'a':'{}','b':'{}'},owed=0;
      deckMetaSet('b',{home:'browser'});
      DEFAULT='file';deckDirName='Talks';
      function deckHomesOwe(){owed++;}
      var any=deckHomesBoot(),again=deckHomesBoot();
      console.log(JSON.stringify({any:any,again:again,owed:owed,
        a:deckMeta('a').home,b:deckMeta('b').home}));
    """)
    assert got == {"any": True, "again": False, "owed": 2,
                   "a": "file", "b": "browser"}


def test_a_deck_waiting_for_its_home_goes_there():
    """A deck waiting for its home goes there.

    The project goes at once. The folder is written only when the browser
    allows it now, or every waiting deck would ask "leave site?" on every
    visit until a Save. The deck on screen goes through its own autosave,
    which writes it or says what it waits on.
    """
    got = _run(_HOME + ("deckHomesOwe",), """
      var draftsLoaded=false,pres={name:'on screen'},autoTimer=null;
      var cpsColOwed={},deckDir={name:'Talks'},GRANT=false;
      /* left for another while the folder refused it ('wait') */
      var fileOwed={'left':'wait'};
      var log=[];
      function draftNames(){
        return ['for project','for folder','on screen','kept here','left',
          'Proj'];}
      /* a project's record still kept here: the file has not had it */
      var projectPres=[{name:'Proj',kind:'binder'}];
      function savedDeck(l,n){
        return l.filter(function(p){return p.name===n;})[0];}
      function isBinderPres(p){return !!p&&p.kind==='binder';}
      function loadDraft(n){return n==='Proj'?projectPres[0]:null;}
      function cpsColKept(n){log.push('project:'+n);cpsColOwed[n]=1;}
      function fileOwe(n){log.push('folder:'+n);fileOwed[n]=1;}
      function scheduleAutosave(ms){log.push('autosave:'+ms);}
      function permOK(){return Promise.resolve(GRANT);}
      deckDirName='Talks';
      deckMetaSet('for project',{home:'project'});
      deckMetaSet('for folder',{home:'file'});
      deckMetaSet('on screen',{home:'file'});
      deckMetaSet('kept here',{home:'browser'});
      deckMetaSet('left',{home:'file'});
      var out={};
      deckHomesOwe();out.before_drafts=log.slice();   /* not yet */
      draftsLoaded=true;APP.mode='app';
      deckHomesOwe();
      setTimeout(function(){
        out.refused=log.slice();log.length=0;
        cpsColOwed={};GRANT=true;autoTimer=1;   /* a countdown running */
        deckHomesOwe();
        setTimeout(function(){
          out.granted=log.slice();
          console.log(JSON.stringify(out));
        },0);
      },0);
    """)
    assert got["before_drafts"] == []
    assert got["refused"] == ["project:for project", "autosave:1500",
                              "project:Proj"]
    # granted: the folder's decks are owed -- the one stuck at 'wait' too;
    # the deck on screen already has its countdown, so it is not asked
    # twice
    assert got["granted"] == ["project:for project", "project:Proj",
                              "folder:for folder", "folder:left"]


# ------------------------------------------------------------ the wiring


def test_the_store_gives_a_home_to_every_deck_it_keeps(out):
    fn = out.split("  function draftSet(name,json,quiet){")[1] \
        .split("\n  }\n")[0]
    assert ("    if(typeof draftsLoaded!=='undefined'&&draftsLoaded\n"
            "       &&typeof deckHomeKeep==='function') deckHomeKeep(name);"
            ) in fn
    boot = out.split("  function initFirstPresentation(){")[1] \
        .split("\n  }\n")[0]
    assert "      var homed=deckHomesBoot();" in boot
    # Home is repainted even when the store brought nothing new, since it
    # showed Loading... while the store was read
    assert ("      if(!fresh.length&&!homed){\n"
            "        if(APP.homeLists) APP.homeLists();\n"
            "        return;") in boot
    # a deck's own save target falls back on the same rule
    assert "    return m||deckHomeNew();" in out


def test_the_decks_waiting_are_sent_when_the_folder_can_take_them(out):
    boot = out.split("    idbGet(DKEY).then(function(d){")[1] \
        .split("    }).catch(function(){});")[0]
    assert "      deckHomesOwe();" in boot
    save = out.split("  function saveToFile(silent){")[1].split("\n  }\n")[0]
    assert "            if(!silent) deckHomesOwe();" in save
    arrive = out.split("  function deckArriving(){")[1].split("\n  }\n")[0]
    assert ("    if(!editedDecks[nm]&&!fileOwed[nm]&&deckHomeOf(nm)==='file'\n"
            "       &&deckWhere(nm).kind==='waiting'){") in arrive


def test_nothing_says_not_saved_yet(out):
    # (the comment recording why is allowed to quote it)
    assert "'not saved yet'" not in out
    assert "kind:'none'" not in out


def test_home_tags_only_changes_a_home_has_not_had():
    js = assets.app_js()
    # homeDeckRow is a function of its own
    assert "    if(p.draft&&p.whereKind!=='waiting'){" in js
    assert "(unsaved draft)" not in js
