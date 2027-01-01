"""Binders: separate presentations side by side.

A binder holds linked or copied presentations, not copies of originals, and
on hover it tells you the path it was from. Deep copies can be created and
saved all together.

binderNorm (and Python's _binder_entry, which must keep what it keeps),
binderTabs, pjModel with a binder and binderImported run under the JS
engine. The wiring through the tabs, the strip, the show, the file and the
controls is pinned as text.
"""

from __future__ import annotations

import json
import re

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets, branding
from junoview.notebook.presentations import as_presentations

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

_MESSY = {"name": "Lectures", "kind": "binder", "slides": [],
          "members": [{"deck": "Week 1"}, {"deck": "Lectures - Week 2",
                                           "own": True},
                      {"deck": "Week 1"}, {"deck": ""}, "junk", {"x": 1}],
          "at": "Week 1", "folder": "Teaching",
          "play": "through", "stray": "dropped"}


def _deck() -> str:
    return assets.deck_js()


def _run(fns, body):
    from test_collections import _node
    src = "\n".join(lift_fn(_deck(), f) for f in fns)
    return _node(src + "\n" + body)


@needs_js
def test_a_binder_is_kept_the_same_by_the_page_and_the_project_file():
    js = _run(("binderNorm",), "console.log(JSON.stringify(binderNorm("
              + json.dumps(_MESSY) + ")));\n")
    assert js == {"name": "Lectures", "kind": "binder", "slides": [],
                  "members": [{"deck": "Week 1"},
                              {"deck": "Lectures - Week 2", "own": 1}],
                  "at": "Week 1", "folder": "Teaching"}
    # Python's project file keeps exactly what the page keeps (the schema
    # parity rule, for a kind of its own)
    py = as_presentations({"presentations": [_MESSY]})
    assert py == [js]
    # and the defaults agree
    bare = {"name": "B", "kind": "binder", "slides": []}
    js2 = _run(("binderNorm",), "console.log(JSON.stringify(binderNorm("
               + json.dumps(bare) + ")));\n")
    assert as_presentations([bare]) == [js2]
    assert js2["members"] == []


@needs_js
def test_a_binders_tabs_are_its_presentations():
    b = {"name": "Lectures", "members": [{"deck": "Week 1"},
                                          {"deck": "Lectures - Week 2",
                                           "own": 1},
                                          {"deck": "Gone"}]}
    tabs = _run(("binderTabs", "binderShort"),
                "console.log(JSON.stringify(binderTabs(" + json.dumps(b)
                + ",'Lectures - Week 2',function(d){return d!=='Gone';})));\n")
    assert [t["name"] for t in tabs] == ["Week 1", "Week 2", "Gone"]
    assert [t["key"] for t in tabs] == ["m:Week 1", "m:Lectures - Week 2",
                                        "m:Gone"]
    assert [t["on"] for t in tabs] == [False, True, False]
    assert [t["own"] for t in tabs] == [False, True, False]
    assert [t["missing"] for t in tabs] == [False, False, True]
    assert all(t["member"] for t in tabs)


def _r(name, **kw):
    r = {"name": name, "folder": "", "parts": []}
    r.update(kw)
    return r


@needs_js
def test_the_files_pane_lists_a_binders_presentations_under_it():
    rows = [_r("Lectures", binder=True,
               members=["Week 1", "Lectures - Week 2"],
               own=["Lectures - Week 2"]),
            _r("Week 1"), _r("Lectures - Week 2"), _r("Other")]
    items = _run(("nameCmp", "pjModel"), "console.log(JSON.stringify(pjModel("
                 + json.dumps(rows) + ",[],[],'Week 1','',{})));\n")
    seq = [(it["k"], it["name"]) for it in items]
    # its own copy only under it; a linked one under it and loose too
    assert seq == [("pres", "Lectures"), ("member", "Week 1"),
                   ("member", "Lectures - Week 2"), ("pres", "Other"),
                   ("pres", "Week 1")]
    mem = [it for it in items if it["k"] == "member"]
    assert [m["own"] for m in mem] == [False, True]
    assert all(m["of"] == "Lectures" for m in mem)
    assert items[0]["binder"] and items[0]["parts"] == 2
    # a filter finds an own copy too, flat
    found = _run(("nameCmp", "pjModel"), "console.log(JSON.stringify(pjModel("
                 + json.dumps(rows) + ",[],[],'','week 2',{})));\n")
    assert [it["name"] for it in found] == ["Lectures - Week 2"]


@needs_js
def test_an_imported_binder_follows_the_decks_the_import_renamed():
    body = """
var rec={name:'L',kind:'binder',slides:[],at:'A',
  members:[{deck:'A',own:1},{deck:'B',own:1},{deck:'C',own:1}]};
var out=null;
function binderEdit(n,fn){var b=binderNorm(rec);
  if(fn(b)!==false) out=b; return true;}
binderImported('L',{A:'A-2',B:'B',C:'C-3'});
console.log(JSON.stringify(out));
"""
    out = _run(("binderNorm", "binderImported"), body)
    assert out["members"] == [{"deck": "A-2", "own": 1},
                              {"deck": "B", "own": 1},
                              {"deck": "C-3", "own": 1}]
    assert out["at"] == "A-2"


def test_opening_one_opens_its_presentation_under_its_tab():
    deck = _deck()
    choose = lift_fn(deck, "choosePresentation")
    assert choose.index("binderOpenIf(nm)") < choose.index("loadPresentation")
    route = deck[deck.index("window.SemApp.deckOpen=function"):]
    route = route[:route.index("openDeck('edit');")]
    # (an address opens a file the way its tabs were left)
    assert "binderOpenIf(name,true)" in route
    # the presentation on screen is under the binder's tab, not one of its
    # own; the binder's tab is lit for it
    names = lift_fn(deck, "presentationTabNames")
    assert "typeof binderOn==='function'&&binderOn()" in names
    item = lift_fn(deck, "presItem")
    # only the binder's tab is lit, not the member's own tab too. In a
    # project its open files are tabs of their own, lit while on screen with
    # no page of the project over them
    assert "var isCur=pb?(nm===pres.name&&!projPageKey&&!projUp())" in item
    assert "bic('folder')" in item   # a binder is a folder
    assert "binderCtx.name" in lift_fn(deck, "presTabsInputs")
    # a binder's tab closed leaves the binder
    assert "binderCtx=null" in lift_fn(deck, "closeOpenPresentation")
    # any deck opened on its own leaves it
    fn = lift_fn(deck, "binderOpenIf")
    assert "binderCtx=null;" in fn
    # and its page goes with it
    assert "if(typeof folderPageFollow==='function') folderPageFollow();" in fn


def test_the_strip_the_sheets_and_the_keys_know_a_binder():
    deck = _deck()
    # the strip is the file on screen alone, with no other file's heading
    # above or below it
    assert "binderFilmNodes" not in deck and "bnd-block" not in deck
    assert "binderFilmKey()" in lift_fn(deck, "filmStampKey")
    sr = lift_fn(deck, "shtRender")
    # each file's headings are tabs of their own (folderTabs)
    assert "var tabs=shtList();" in sr
    assert "folderTabs(binderRec(bn),pres.name,binderMemberHere)" in lift_fn(
        deck, "shtList")
    tab = lift_fn(deck, "shtTab")
    # on hover a tab shows the deck's name, not where it is kept
    assert "b.title=t.missing?'“'+t.deck+'” cannot be found':'“'+t.deck+'”';" in tab
    assert "binderShow(t.deck)" in lift_fn(deck, "shtGo")
    menu = lift_fn(deck, "shtMenu")
    # a file's tab moves, says whether it collapses, and opens the folder's
    # page; linked or copied and taking it out are the page's
    for verb in ("moves();", "shtFoldRows(m,t);", "folderPage();"):
        assert verb in menu, verb
    # one move for every tab, a binder's by binderMoveTo. The bar lists every
    # heading of every file; a tab dropped moves its whole file to before the
    # file of the tab it lands before
    assert "binderMoveTo(bn,t.deck,mi)" in lift_fn(deck, "shtMoveTab")
    assert "function binderMove(" not in deck
    add = lift_fn(deck, "shtAddMenu")
    # one entry point; the picker asks linked or copied at its foot. None
    # makes a new binder ("Put this in a new binder"). Open is that one
    # entry point, with its own choice of link or copy
    assert "binderAddDialog(f,'open');" in add and "newBinder" not in add
    assert "shtMenuRow(m,'Put this in a new binder" not in add
    # a binder's own settings are the Presentations tab's; its Add is on the
    # Combine tab, the rest in its Settings and File
    pz = lift_fn(deck, "pzBoot")
    # Combine's New section and Link a section are this file's sections in a
    # folder too, since they made and added files there; a file of the
    # folder is + Add's and File control's
    assert "binderNewMember" not in pz and "binderAddDialog" not in pz
    # Link a section is gone (no presentation inside another); Copy every
    # presentation in warns first, as File control's does
    assert "openParts(true);" not in pz
    for bit in ("folderCopyIn(bn,", "binderDownload(bn)"):
        assert bit in pz, bit
    # the keys for the next section stay in the file on screen
    for fn in ("partKeysLive", "partJump"):
        assert "binder" not in lift_fn(deck, fn), fn
    assert "partShowAt['m:'+pres.name]=cur;" in lift_fn(deck, "partShowNote")


def test_only_a_show_of_the_project_goes_on_into_another_file():
    deck = _deck()
    adv = lift_fn(deck, "advance")
    assert "else if(typeof folderPlayOn==='function'&&folderPlayOn(1)){}" in adv
    # and past its last, a show that runs by itself goes round
    assert adv.index("folderPlayOn(1)") < adv.index("advLoop()")
    back = lift_fn(deck, "backStep")
    assert "folderPlayOn(-1)" in back
    # nothing to go on to unless that show is running
    on = lift_fn(deck, "folderPlayOn")
    assert "if(!folderPlay||mode!=='view') return false;" in on
    # switching presentation in the show keeps the show going, and does what
    # a change of slide does
    assert "if(viewing){goFile(put,back);return;}" in lift_fn(
        deck, "binderShow")
    on = lift_fn(deck, "goFile")
    for bit in ("open();", "refresh();", "presenterSync();", "playFlip();",
                "mediaForget();", "narrSlideChanged();"):
        assert bit in on, bit


def test_one_file_holds_the_binder_and_a_copy_of_each():
    deck = _deck()
    fp = lift_fn(deck, "filePresentations")
    assert "if(Array.isArray(d)) return d.map(" in fp
    html = lift_fn(deck, "junoviewFileHtml")
    assert "var main=Array.isArray(d)?d[d.length-1]:d;" in html
    assert "junoviewFileHtml(list)" in lift_fn(deck, "binderFileText")
    dl = lift_fn(deck, "binderFileList")
    assert "return decks.concat([rec]);" in dl
    assert "{deck:d.name,own:1}" in dl
    imp = lift_fn(deck, "importDeckText")
    assert imp.count("renamed[base]=nm;") == 4
    assert "binders.forEach(function(b){binderImported(b,renamed);" in imp
    assert "projAbsorb(b);});" in imp   # its pictures into the store
    assert imp.index("projOpenOn(binders[binders.length-1]);") \
        < imp.index("if(first.kept){")


def test_a_rename_is_followed_and_the_doors_are_there():
    deck = _deck()
    src = assets.load("js/deck/60-saving-and-export.js")
    assert src.count("binderRenamed(old,nm);") == 2
    assert "binderNorm(p)" in lift_fn(deck, "normPres")
    facts = lift_fn(deck, "presFactsOf")
    assert "p.kind==='binder'" in facts and "f.own.push(m.deck)" in facts
    # a binder is opened, never made: Add a presentation is the one way to
    # group presentations, so there is no New > Binder in either New menu,
    # its hidden button or the loader, and no newBinder
    page = assets.load("html/page.html")
    assert "pr-newbinder" not in page
    html = assets.load("html/deck.html")
    new = html[html.index('<div class="dc-mhead">new</div>'):]
    new = new[:new.index('<div class="dc-mhead">open</div>')]
    assert "binder" not in new.lower()
    app = assets.load("js/app.js")
    doors = re.search(r"var DOORS=((?:'[^']*'\s*\+?\s*)+);", app).group(1)
    assert "#pr-newbinder" not in doors
    assert "function newBinder(" not in deck
    assert "newBinder" not in deck
    # a binder is a folder and wears the folder's mark; there is no ring
    # binder artwork
    assert "binder" not in branding._ICON_PATHS
    assert "binderBoot();" in assets.load("js/deck/99-boot.js")
    i = assets.DECK_PARTS.index
    assert i("57c-sheets") < i("57d-binders") < i("99-boot")


# ---- Binders ----

_LS = """
var LS={};
function lsGet(k){return Object.prototype.hasOwnProperty.call(LS,k)?LS[k]:null;}
function lsSet(k,v){LS[k]=v;return true;}
var PFX='p:';
"""


@needs_js
def test_the_member_shown_last_is_remembered_here_not_written_in():
    out = _run(("binderAtAll", "binderAt", "binderAtSet"), _LS + """
var BINDER_AT_KEY=PFX+'binder-at';
binderAtSet('Term','W2');binderAtSet('Spring','W9');
var a=binderAt('Term'),b=binderAt('Nope');
binderAtSet('Spring','');
console.log(JSON.stringify({a:a,b:b,ls:JSON.parse(LS['p:binder-at'])}));
""")
    assert out == {"a": "W2", "b": "", "ls": {"Term": "W2"}}
    deck = _deck()
    show = lift_fn(deck, "binderShow")
    # every switch, in the show too, made the binder a changed file
    assert "binderEdit(" not in show
    assert "if(binderAt(nm)!==deck) binderAtSet(nm,deck);" in show
    op = lift_fn(deck, "binderOpen")
    assert "inIt(last)?last:inIt(b.at)?b.at:" in op


@needs_js
def test_an_empty_project_opens_as_itself():
    out = _run(("binderOpen",), """
var calls=[],binderCtx=null,REC={name:'E',members:[],at:''};
function binderRec(){return REC;}
function binderMemberHere(){return true;}
function binderAt(){return '';}
function toast(){}
function binderAddDialog(nm){calls.push('pick:'+nm);}
function projEmptyHand(nm){calls.push('empty:'+nm);}
function noteSessionOpen(n){calls.push('open:'+n);}
function binderShow(d){calls.push('show:'+d);}
binderOpen('E');
var empty=[calls.slice(),binderCtx];calls=[];
REC.members=[{deck:'W1'}];binderOpen('E');
console.log(JSON.stringify({empty:empty,full:[calls,binderCtx]}));
""")
    # an empty project is opened on File control, never a picker to fill in
    assert out == {"empty": [["empty:E"], None],
                   "full": [["open:E", "show:W1"], {"name": "E"}]}


@needs_js
def test_a_binder_renamed_renames_the_copies_kept_in_it():
    out = _run(("binderRenamed", "binderAtAll"), _LS + """
var BINDER_AT_KEY=PFX+'binder-at',binderCtx={name:'Term'},calls=[];
LS['p:binder-at']=JSON.stringify({Term:'Term - W1'});
function allSaved(){return [];}
function draftNames(){return [];}
function presFacts(){return null;}
function savedByName(){return null;}
function draftGet(){return null;}
function binderEdit(){return false;}
function binderRec(n){return n==='Spring'?{name:'Spring',members:[
  {deck:'Term - W1',own:1},{deck:'W2'},{deck:'Mine',own:1}]}:null;}
function renamePresByName(a,b){calls.push([a,b]);}
binderRenamed('Term','Spring');
console.log(JSON.stringify({calls:calls,ctx:binderCtx,
  at:JSON.parse(LS['p:binder-at'])}));
""")
    # its own copies named for it follow; a linked one, or a copy renamed
    # by hand, is left as it is
    assert out == {"calls": [["Term - W1", "Spring - W1"]],
                   "ctx": {"name": "Spring"}, "at": {"Spring": "Term - W1"}}


@needs_js
def test_in_the_desktop_app_a_new_binder_or_copy_joins_the_project():
    out = _run(("projectKeepNew",), """
var APP={mode:'app'},projectPres=[{name:'A'}],saved=0;
function normPres(p){return p;}
function deep(o){return JSON.parse(JSON.stringify(o));}
function scheduleAutosave(){saved++;}
projectKeepNew({name:'B',kind:'binder',members:[],origin:'x'});
projectKeepNew({name:'A',slides:[1]});
APP.mode='web';projectKeepNew({name:'C'});
console.log(JSON.stringify({p:projectPres,saved:saved}));
""")
    assert out == {"p": [{"name": "A", "slides": [1]},
                         {"name": "B", "kind": "binder", "members": []}],
                   "saved": 2}
    deck = _deck()
    for fn in ("binderCopyOf", "projNewMake"):
        assert "projectKeepNew(" in lift_fn(deck, fn), fn
    assert "projectKeepNew(cp)" in lift_fn(deck, "partsUnlinkedCopy")


@needs_js
def test_a_binders_row_counts_its_presentations():
    out = _run(("deckRowWords",), """
console.log(JSON.stringify([deckRowWords({binder:true,members:[1,2,3],
  slides:0,where:'this browser'}),deckRowWords({binder:true,members:[1],
  slides:0}),deckRowWords({slides:4})]));
""")
    assert out == ["3 files, this browser", "1 file",
                   "4 slides"]


def test_the_picker():
    deck = _deck()
    add = lift_fn(deck, "binderAddDialog")
    for bit in ("list.setAttribute('role','listbox');",
                "list.setAttribute('aria-multiselectable','true');",
                "find.type='search'",
                # two plain ways in: a copy, or the file itself moved
                "partBtn('copy','Copy into project'",
                "partBtn('folder','Move into project'",
                # the keys stop at its edge: the editor's Delete took the
                # slide on screen
                "binderPickKey(e);e.stopPropagation();",
                "document.addEventListener('keydown',binderPickDocKey,true);"):
        assert bit in add, bit
    key = lift_fn(deck, "binderPickKey")
    for bit in ("k==='Escape'", "k===' '",
                "binderPickAdd(!(how==='link'||how.indexOf('relink:')===0));",
                "k==='ArrowDown'", "k==='Home'", "k==='End'"):
        assert bit in key, bit
    rows = lift_fn(deck, "binderPickRows")
    assert "b.setAttribute('role','option');" in rows
    assert "deckRowWords(r)" in rows and "presentationIcon(r)" in rows
    doc = lift_fn(deck, "binderPickDocKey")
    assert "if(ov.contains(e.target)) return;" in doc
    # another binder's own copy is that binder's, not offered here
    assert "!kept[r.name]" in lift_fn(deck, "binderCandidates")
    css = assets.load("css/deck.css")
    assert '.bp-row[aria-selected="true"] .bp-box::after{' in css
    # and the Parts view: a key from the page under it is its own
    pk = lift_fn(deck, "partsKey")
    assert "else if(!ov.contains(e.target)&&!fileKey(e)){" in pk
    # undo and redo still reach the editor from it
    op = lift_fn(deck, "openParts")
    assert ("ov.addEventListener('keydown',function(e){\n"
            "      keysHeld(e,true);") in op
    assert "if(k==='y'||e.shiftKey) redo(); else undo();" in op


def test_deleting_asks_about_its_copies_and_the_rest_follow_it():
    deck = _deck()
    ask = lift_fn(deck, "askDeleteDeck")
    assert "binderAskDelete(nm,bf.own,go);return;" in ask
    bd = lift_fn(deck, "binderAskDelete")
    # a group of files is called a project
    assert "alt:n?'Delete only the project':null" in bd
    assert "if(y===true) own.forEach(function(d){" in bd
    # a presentation a binder shows is noted as the binder, not a tab of
    # its own beside it
    assert "notePresentationOpen((typeof binderOn==='function'&&binderOn())" \
        in lift_fn(deck, "openDeck")
    # the strip follows a change to the binder on screen
    assert "if(!deckEl.hidden&&binderOn()===name) renderFilm();" \
        in lift_fn(deck, "binderEdit")
    # the copies kept in a binder are not loose in the library
    hub = lift_fn(deck, "renderPresentationHub")
    assert "binderOwnNames()" in hub and "!kept[p.name]" in hub
    # a binder's preview lists its files
    assert "return binderPreviewInto(host,d);" in lift_fn(
        deck, "renderDeckPreview")
    # Home: a binder's own mark and word
    app = assets.load("js/app.js")
    # a binder is shown as a folder, with a folder's mark
    assert "var kind=p.binder?'folder':" in app
    assert "ic.innerHTML=p.binder?bic('folder'):" in app
