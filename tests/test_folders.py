"""Folders: separate files kept together, as a zarr store is a directory.

A folder holds a group file, which opens them all, and one file per
presentation or logbook. A linked file is a file that says it is a link
and gives the path to the real one. Headings split one file that still
reads as one; tabs are separate files. A front page in front of the tabs
has Present all, drag-and-drop order and custom shows of slide ranges
across files.

The pure pieces run under the JS engine: the record's custom shows (kept
the same by Python's _binder_entry), a run's range, the names on disk,
the group file's record, a directory without one, and what comes with a
slide moved to another file. Python's folder_bundle and the server's
listing are called; the wiring is checked as text.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from helpers_js import along_js, js_engine, lift_fn
from junoview import assets, branding
from junoview.notebook.presentations import (
    as_presentations,
    folder_bundle,
    is_deck_folder,
)

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _deck() -> str:
    return assets.deck_js()


def _run(fns, body):
    from test_collections import _node
    src = "\n".join(lift_fn(_deck(), f) for f in fns)
    return _node("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
                 + src + "\n" + body)


_SHOWS = [{"id": "f1", "name": "  Short talk ", "runs": [
              {"deck": "Intro", "a": "s1", "b": "s4"},
              {"deck": "Methods", "a": "m2"},
              {"deck": "", "a": "x"}, {"deck": "A", "a": ""}, "junk"]},
          {"id": "f1", "name": "dup"}, {"name": "no id"},
          {"id": "f2", "runs": "nope"}]
_FOLDER = {"name": "Climate", "kind": "binder", "slides": [],
           "members": [{"deck": "Climate - Intro", "own": 1},
                       {"deck": "Methods"}],
           "at": "", "shows": _SHOWS}


@needs_js
def test_a_folders_shows_are_kept_the_same_by_the_page_and_the_project():
    js = _run(("binderNorm", "folderShowsNorm"),
              "console.log(JSON.stringify(binderNorm("
              + json.dumps(_FOLDER) + ")));\n")
    assert js["shows"] == [
        {"id": "f1", "name": "Short talk", "runs": [
            {"deck": "Intro", "a": "s1", "b": "s4"},
            {"deck": "Methods", "a": "m2", "b": "m2"}]},
        {"id": "f2", "name": "Custom show", "runs": []}]
    # the parity rule: the project file keeps exactly what the page keeps
    assert as_presentations({"presentations": [_FOLDER]}) == [js]
    # a folder with no shows carries none
    bare = dict(_FOLDER, shows=[])
    js2 = _run(("binderNorm", "folderShowsNorm"),
               "console.log(JSON.stringify(binderNorm(" + json.dumps(bare)
               + ")));\n")
    assert "shows" not in js2 and as_presentations([bare]) == [js2]


@needs_js
def test_a_run_means_the_slides_it_was_made_of():
    out = _run(("folderRunRange",), """
      var s=['a','b','c','d','e'];
      console.log(JSON.stringify([
        folderRunRange(s,{a:'b',b:'d'}),
        folderRunRange(s,{a:'d',b:'b'}),          // ends either way round
        folderRunRange(['a','c','d','b','e'],{a:'b',b:'d'}),
        folderRunRange(s,{a:'zz',b:'c'}),         // one end gone
        folderRunRange(s,{a:'zz',b:'yy'})]));     // both gone: said
    """)
    assert out == [[1, 3], [1, 3], [2, 3], [2, 2], None]


@needs_js
def test_a_run_shows_what_a_show_of_its_file_would():
    out = _run(("folderRunRange", "folderRunSpan", "folderSidsOf",
                "folderRunShown", "folderRunCount", "slideIsAltOf",
                "altRunOf", "inCut"), """
      var d={cuts:{k:{name:'Short'}},slides:[{sid:'a',hide:1},{sid:'b'},
        {sid:'c',alt:'v'},{sid:'d',alt:'v'},{sid:'e',cuts:['k']},
        {sid:'f',cuts:['no']},{sid:'g',hide:1}]},all={a:'a',b:'g'};
      console.log(JSON.stringify([
        folderRunShown(d,all),
        folderRunShown(d,{a:'a',b:'g',cut:'k'}),
        folderRunShown(d,{a:'a',b:'a'}),           // only a hidden one
        folderRunShown(d,{a:'a',b:'g',cut:'gone'}),
        folderRunShown(d,{a:'x',b:'y'}),
        folderRunCount(d,all)]));
    """)
    # not the hidden ones, nor the second version of the third slide
    assert out == [[1, 2, 4, 5], [1, 2, 4], [], [], [], 4]


@needs_js
def test_the_folder_on_disk_names_each_file_once():
    b = {"name": "Talks", "members": [
        {"deck": "Talks - Intro", "own": 1}, {"deck": "Intro"},
        {"deck": "Talks - a/b: c?", "own": 1},
        {"deck": "Talks - group", "own": 1},
        {"deck": "Talks - CON", "own": 1, "loc": "aux"},
        {"deck": "Talks - Console", "own": 1}],
        "at": "", "play": "one",
        "shows": [{"id": "f1", "name": "S", "runs": []}]}
    rec = _run(("folderGroupRec", "folderFileNames", "folderSafe",
                "binderShort", "binderShortDisk", "projPathNorm",
                "deviceSafe", "projJoin"),
               "console.log(JSON.stringify(folderGroupRec("
               + json.dumps(b) + ")));\n")
    files = [m.get("file") or m.get("link") for m in rec["members"]]
    # a file kept in it is a .junoview.html; a linked one is its link
    # file; two called Intro are told apart, characters a disk refuses
    # are made safe, nothing may be called group (the group file's), and
    # no name is one Windows keeps for a device
    assert files == ["Intro.junoview.html", "Intro 2.link.json",
                     "a-b- c-.junoview.html", "group 2.junoview.html",
                     "_aux/_CON.junoview.html", "Console.junoview.html"]
    assert rec["members"][0] == {"deck": "Talks - Intro", "own": 1,
                                 "file": "Intro.junoview.html"}
    assert rec["shows"] == b["shows"] and rec["kind"] == "binder"


@needs_js
def test_a_directory_without_a_group_file_is_every_file_in_it():
    out = _run(("folderRecFromFiles",), """
      console.log(JSON.stringify([
        folderRecFromFiles('Week 3.junoview',['b.junoview.html',
          'a.junoview','notes.txt','group.junoview.html'],null),
        folderRecFromFiles('X.junoview',[],{presentations:[{name:'x',
          slides:[]},{name:'Mine',kind:'binder',members:[{deck:'x'}]}]})
      ]));""")
    assert out[0]["name"] == "Week 3"
    assert out[0]["members"] == [
        {"deck": "Week 3 - a", "own": 1, "file": "a.junoview"},
        {"deck": "Week 3 - b", "own": 1, "file": "b.junoview.html"}]
    assert out[1]["name"] == "Mine" and out[1]["members"] == [{"deck": "x"}]


@needs_js
def test_a_slide_moved_takes_what_it_needs_with_it():
    src = {"emb": {"nb::fig1": {"html": "<svg/>"}, "nb::unused": {}},
           "media": {"clip7": {"src": "data:"}},
           "masters": {"m1": {"name": "Dark", "bg": "#000", "cmp": "c9"}},
           "components": {"c1": {"name": "Logo"}, "c9": {"name": "Band"}},
           "layouts": [{"id": "L1", "items": []}],
           "bib": {"smith2020": {"title": "T"}, "other": {}}}
    dst = {"masters": {"m1": {"name": "Light", "bg": "#fff"}},
           "emb": {}}
    slides = [{"mast": "m1", "lay": "L1", "panes": ["nb::fig1"],
               "annots": [{"k": "image", "media": "clip7", "cmp": "c1"},
                          {"k": "text", "text": "see [@smith2020]"}]}]
    out = _run(("folderCarry",), along_js() + "var d=" + json.dumps(dst)
               + ",s=" + json.dumps(slides)
               + ";folderCarry(" + json.dumps(src) + ",d,s);"
               "console.log(JSON.stringify([d,s]));\n")
    d, s = out
    assert d["emb"] == {"nb::fig1": {"html": "<svg/>"}}
    assert d["media"] == {"clip7": {"src": "data:"}}
    # its master clashes by id with another look there: a new id
    assert d["masters"]["m1"]["name"] == "Light"
    assert d["masters"]["m2"]["name"] == "Dark" and s[0]["mast"] == "m2"
    # the master's band and the slide's linked copy both come
    assert set(d["components"]) == {"c1", "c9"}
    assert d["layouts"] == [{"id": "L1", "items": []}]
    assert d["bib"] == {"smith2020": {"title": "T"}}


def _write_deck(p: Path, name: str, n: int) -> None:
    data = {"junoview": 1, "presentations": [
        {"name": name, "slides": [{"sid": f"s{i}"} for i in range(n)]}]}
    p.write_text('<html><script type="application/json" id="junoview-data">'
                 + json.dumps(data) + "</script></html>", encoding="utf-8")


def test_python_reads_a_folder_whole(tmp_path):
    d = tmp_path / "Climate.junoview"
    d.mkdir()
    assert is_deck_folder(d) and not is_deck_folder(tmp_path)
    _write_deck(d / "Intro.junoview.html", "whatever it was called", 2)
    _write_deck(d / "Results.junoview.html", "r", 3)
    (d / "Data.link.json").write_text(json.dumps(
        {"junoview": "link", "name": "Data talk"}), encoding="utf-8")
    rec = {"name": "Climate", "kind": "binder", "slides": [], "at": "",
           "members": [{"deck": "Climate - Intro", "own": 1,
                        "file": "Intro.junoview.html"},
                       {"deck": "Data talk", "link": "Data.link.json"},
                       {"deck": "Climate - Gone", "own": 1,
                        "file": "Gone.junoview.html"},
                       {"deck": "Climate - Evil", "own": 1,
                        "file": "../Results.junoview.html"}],
           "shows": [{"id": "f1", "name": "S", "runs": []}]}
    (d / "group.junoview.html").write_text(
        '<script type="application/json" id="junoview-data">'
        + json.dumps({"junoview": 1, "presentations": [rec]})
        + "</script>", encoding="utf-8")
    b = folder_bundle(d)
    assert b["junoviewFolder"] == 1 and b["folder"] == "Climate.junoview"
    names = [p["name"] for p in b["presentations"]]
    # each file under the name the record gives it; a missing one and
    # one outside the folder are left out; the record last
    assert names == ["Climate - Intro", "Climate"]
    assert len(b["presentations"][0]["slides"]) == 2
    assert b["presentations"][-1]["shows"] == rec["shows"]
    # no group file: every .junoview.html in it, in name order
    (d / "group.junoview.html").unlink()
    b2 = folder_bundle(d)
    assert [p["name"] for p in b2["presentations"]] == [
        "Climate - Intro", "Climate - Results", "Climate"]


def test_the_server_lists_a_folder_with_the_presentations(tmp_path):
    from junoview.server.state import _list_dir
    (tmp_path / "Talks.junoview").mkdir()
    (tmp_path / "plain").mkdir()
    got = _list_dir(str(tmp_path))
    assert [x["name"] for x in got["dirs"]] == ["plain"]
    f = [x for x in got["decks"] if x["name"] == "Talks.junoview"]
    assert f and f[0]["kind"] == "folder"


def test_the_wiring():
    deck = _deck()
    # every door to Contents reaches a folder's page in a folder
    # (but Combine's Link a section asks for the file's own: own===true)
    assert "if(own!==true&&typeof folderPage==='function'&&binderOn()){" \
        "\n      folderPage();return;}" in lift_fn(deck, "openParts")
    assert "if(binderOn()){folderPage();return;}" in lift_fn(deck,
                                                             "pzContents")
    # a custom show's runs are what the show skips to and stops at
    assert "if(typeof folderSkip==='function'&&folderSkip(i)) return true;" \
        in lift_fn(deck, "slideSkipped")
    assert "if(endingTalk&&typeof folderPlayEnd==='function') " \
        "folderPlayEnd();" in lift_fn(deck, "setUIModeRun")
    # a folder's record keeps its shows when it changes, and its group
    # file and page follow
    be = lift_fn(deck, "binderEdit")
    assert "if(b.shows&&b.shows.length) d.shows=b.shows; else delete " \
        "d.shows;" in be
    assert "folderOwe(name)" in be and "folderPageLive()" in be
    # renames follow into the shows' runs
    assert "if(r.deck===old){r.deck=nm;hit=true;}" in lift_fn(
        deck, "binderRenamed")
    # a group opened becomes a folder
    assert "folderFromGroup(nm)" in lift_fn(deck, "binderOpenIf")
    # Parts has no folder controls (Add to a folder, Sections to files); a
    # folder is made with + Add under the slide, and File control holds
    # the folder's own
    pb = lift_fn(deck, "pzBoot")
    assert "pz-group" not in pb and "pz-files" not in pb
    # a button for every kind, and Open, as + Add's tiles
    for bid in ("fc-new-pres", "fc-new-log", "fc-new-star", "fc-open",
                "fc-copyall", "fc-save-folder", "pz-join"):
        boot = lift_fn(deck, "folderBoot")
        assert f"getElementById('{bid}')" in boot or f"'{bid}'" in boot, bid
    # a folder the server read imports as a folder
    assert "if(obj&&obj.junoviewFolder&&typeof folderImportObj==='function')" \
        in lift_fn(deck, "importDeckText")
    # Home's hooks, set at boot
    fb = lift_fn(deck, "folderBoot")
    for h in ("deckFolders", "deckFolderOf", "deckFolderOpen",
              "deckOpenFolderDir", "deckFolderNew"):
        assert f"window.SemApp.{h}=" in fb, h
    assert "folderBoot();" in assets.load("js/deck/99-boot.js")
    assert "folder" in branding._ICON_PATHS


def test_home_has_a_folders_door_first():
    page = assets.load("html/page.html")
    pick = page[page.index('<div class="wk-pick"'):]
    pick = pick[:pick.index("</div>")]
    sides = [s.split('"')[0] for s in pick.split('data-side="')[1:]]
    # All first, then the kinds
    assert sides == ["all", "folder", "pres", "log", "star", "notes", "nb"]
    assert 'id="wj-folder"' in page and 'id="welcome-newfolder"' in page
    assert 'id="welcome-openfolder"' in page
    app = assets.app_js()
    assert "||homeSideNow==='folder'" in lift_fn(app, "homeSide")
    assert "renderWelcomeFolders" in lift_fn(app, "syncHomeSide")
    # a file in a folder carries a badge that opens the folder
    assert "fb.className='recent-fold';" in lift_fn(app, "homeDeckRow")
    assert "APP.deckFolderOpen(folds[0],p.name)" in lift_fn(
        app, "homeDeckRow")


@needs_js
def test_a_run_may_be_a_files_own_custom_show_and_a_copy_read_only():
    f = dict(_FOLDER, members=[{"deck": "A", "own": 1, "ro": 1},
                               {"deck": "B", "ro": 1}],
             shows=[{"id": "f1", "name": "S", "runs": [
                 {"deck": "A", "cut": "k1"}, {"deck": "A", "a": "s1"}]}])
    js = _run(("binderNorm", "folderShowsNorm"),
              "console.log(JSON.stringify(binderNorm(" + json.dumps(f)
              + ")));\n")
    # a copy kept read only keeps `ro`; a linked file is never read only
    # here (it is edited in its own file)
    assert js["members"] == [{"deck": "A", "own": 1, "ro": 1},
                             {"deck": "B"}]
    assert js["shows"][0]["runs"] == [{"deck": "A", "cut": "k1"},
                                      {"deck": "A", "a": "s1", "b": "s1"}]
    assert as_presentations({"presentations": [f]}) == [js]


@needs_js
def test_a_folder_in_a_folder_is_a_directory_in_its_directory():
    b = {"name": "Term", "members": [{"deck": "Term - Week 1", "own": 1},
                                     {"deck": "Labs", "own": 1},
                                     {"deck": "Shared", "ro": 0}],
         "at": "", "play": "one"}
    rec = _run(("folderGroupRec", "folderFileNames", "folderSafe",
                "binderShort", "binderShortDisk", "projPathNorm",
                "deviceSafe", "projJoin"),
               "console.log(JSON.stringify(folderGroupRec(" + json.dumps(b)
               + ",function(n){return n==='Labs'||n==='Shared';})));\n")
    assert rec["members"] == [
        {"deck": "Term - Week 1", "own": 1, "file": "Week 1.junoview.html"},
        {"deck": "Labs", "own": 1, "dir": "Labs.junoview"},
        # a linked folder is a link, as a linked file is
        {"deck": "Shared", "link": "Shared.link.json"}]


def test_python_reads_folders_in_a_folder(tmp_path):
    d = tmp_path / "Term.junoview"
    (d / "Labs.junoview").mkdir(parents=True)
    _write_deck(d / "Week 1.junoview.html", "w", 2)
    _write_deck(d / "Labs.junoview" / "Lab 1.junoview.html", "l", 3)
    inner = {"name": "Labs", "kind": "binder", "slides": [],
             "members": [{"deck": "Labs - Lab 1", "own": 1,
                          "file": "Lab 1.junoview.html"}]}
    outer = {"name": "Term", "kind": "binder", "slides": [],
             "members": [{"deck": "Term - Week 1", "own": 1,
                          "file": "Week 1.junoview.html"},
                         {"deck": "Term - Labs", "own": 1,
                          "dir": "Labs.junoview"}]}
    for p, r in ((d / "Labs.junoview" / "group.junoview.html", inner),
                 (d / "group.junoview.html", outer)):
        p.write_text('<script type="application/json" id="junoview-data">'
                     + json.dumps({"presentations": [r]}) + "</script>",
                     encoding="utf-8")
    b = folder_bundle(d)
    names = [p["name"] for p in b["presentations"]]
    # the folder kept in it comes first, its record under the name the
    # outer folder gives it; the outer record last
    assert names == ["Term - Week 1", "Labs - Lab 1", "Term - Labs", "Term"]
    assert b["presentations"][2]["kind"] == "binder"


def test_the_bars_add_and_the_folders_tabs():
    deck = _deck()
    tabs = lift_fn(deck, "folderTabs")
    # one tab, one file: a file's headings are parts of that one
    # presentation, never tabs of their own
    assert "return binderTabs(b,onScreen,here);" in tabs
    assert "run:true" not in tabs
    go = lift_fn(deck, "shtGo")
    assert "if(t.deck!==pres.name){binderShow(t.deck,t.at);return;}" in go
    # Open: a copy or the file moved in, or a file from this computer
    dlg = lift_fn(deck, "binderAddDialog")
    for bit in ("'Copy into project'", "'Move into project'",
                "'From this computer'"):
        assert bit in dlg, bit
    assert "folderRoShield(slideEl)" in lift_fn(deck, "partShield")
    # Undo across files, on the page
    assert "folderUndoPush(" in lift_fn(deck, "folderMoveSlides")
    # a group file never renames the presentation on screen after itself
    oh = lift_fn(deck, "openDeckHandles")
    assert "if(got&&!fold) landed(n,f,h,txt);" in oh
    # Home's rows: rename and delete, through the editor's questions
    fb = lift_fn(deck, "folderBoot")
    assert "window.SemApp.deckFolderRename=" in fb
    assert "window.SemApp.deckFolderDelete=" in fb


@needs_js
def test_each_presentation_may_say_whether_it_collapses():
    """A presentation's own choice about collapsing comes first, the
    automatic rule after it."""
    out = _run(("partFoldPlan",), """
      var runs=[{id:'a',n:3,bytes:0},{id:'b',n:3,bytes:0,each:'always'},
        {id:'c',n:90,bytes:0,each:'never'},{id:'d',n:90,bytes:0}];
      console.log(JSON.stringify([
        partFoldPlan(runs,'a',{rule:'big',slides:20,mb:5}),
        partFoldPlan(runs,'a',{rule:'never',slides:20,mb:5}),
        partFoldPlan(runs,'b',{rule:'always',slides:20,mb:5})]));""")
    # by the rule d collapses (big); b always; c never; the one on screen
    # always opens, whatever it says for itself
    assert out[0] == {"a": False, "b": True, "d": True}
    assert out[1] == {"a": False, "b": True}
    assert out[2] == {"a": True, "b": False, "d": True}


# ---- A folder holds files, a file is one presentation -------------------

@needs_js
def test_a_files_name_in_the_folder_is_its_own_name():
    # a logbook is listed by its mark and its regular name, not as
    # "post-doc folder - post-doc - logbook"
    out = _run(("binderShort",), """
      var F='post-doc folder';
      console.log(JSON.stringify([
        binderShort(F,{deck:'post-doc folder - post-doc - logbook'}),
        binderShort(F,{deck:'post-doc folder - sea-ice',own:1}),
        binderShort(F,{deck:'post-doc folder - post-doc folder - x',own:1}),
        binderShort(F,{deck:'post-doc folder - Logbook',own:1}),
        binderShort(F,{deck:'Notes - starboard'}),
        binderShort(F,{deck:'era5-verification'})]));
    """)
    assert out == ["post-doc", "sea-ice", "x", "Logbook", "Notes",
                   "era5-verification"]


def test_a_file_of_several_presentations_is_a_file_for_each():
    deck = _deck()
    one = lift_fn(deck, "folderOneEach")
    # a file holding other presentations (linked in) is split; the first
    # time a binder opens on this rule, every heading of every file is a
    # file of its own ("These should all be rows"), and the binder is
    # marked so a heading made after that stays a part of one presentation
    assert "all=!b.one" in one
    assert "if(!plan.linked&&!all) return;" in one
    assert "if(all) binderEdit(nm,function(x){x.one=1;});" in one
    # ...the file they came from set aside (gone), never left loose
    assert "folderSplitApply(nm,m.deck,plan,true)" in one
    assert "binderTwins(nm)" in one
    assert "folderOneBusy=true;" in one
    # every new file kept, or none: never a folder short of slides
    ap = lift_fn(deck, "folderSplitApply")
    assert "kept.forEach(function(n){try{deletePresByName(n);}catch(e){}});" \
        in ap
    # the folder opens split, and File control too
    assert "folderOneEach(nm)" in lift_fn(deck, "binderOpen")
    assert "folderOneEach(nm);" in lift_fn(deck, "folderPage")
    # two headings of one name are two files
    assert "while(taken[nn])" in lift_fn(deck, "folderSplitPlan")


def test_file_control_rows_and_the_one_way_link():
    deck = _deck()
    files = lift_fn(deck, "fdpFiles")
    # no "N presentations in this one file", no presentations under a row
    assert "presentations in this one file" not in deck
    assert "fdpHeads" not in deck and "fdp-many" not in deck
    # Kind in words; Copy into project makes a copy, never back again.
    assert "ctCell('ct-c-kind',fdpKindName(k))" in files
    assert "wc.appendChild(fdpLinkedChip(nm,m));" in files
    assert "function folderHowSet(" not in deck
    assert "Link every file" not in deck
    cp = lift_fn(deck, "folderCopyIn")
    assert "All of the content of '" in cp and "cannot be undone" in cp
    # Outside this binder / In this binder, with no "copy" or "link"; Read
    # only beside where it is
    assert "'Outside this project'" in lift_fn(deck, "fdpLinkedChip")
    assert "fdpEl('span','fdp-copied','In this project')" in files
    assert "wc.appendChild(rl);" in files
    # contents can be slides, pages or a board; storage and actions have
    # separate columns, with edit protection beside storage
    page = lift_fn(deck, "folderPageDraw")
    assert ("['','Kind','Contents','Size','Storage & editing','Actions']"
            in lift_fn(deck, "fdpColsDraw"))
    assert "fdpColsDraw(cols,nm);" in page
    # the custom shows are the Present tab's dialog, not the page's
    assert "fdpShows(" not in page and "Custom shows'" not in page
    assert "folderShowsOpen();" in lift_fn(deck, "folderShowsMenu")
    html = assets.deck_html()
    i = html.index('<div class="aa-dlg" id="fsh-dlg"')
    assert i < html.index('<div class="aa-dlg ask-dlg" id="ask-dlg"')


@needs_js
def test_project_members_use_real_subfolder_paths():
    project = {"name": "Climate", "members": [
        {"deck": "Climate - Notes", "own": 1, "loc": "research/drafts"}],
        "at": "", "play": "one"}
    rec = _run(("folderGroupRec", "folderFileNames", "folderSafe",
                "binderShort", "binderShortDisk", "projPathNorm",
                "deviceSafe", "projJoin"),
               "console.log(JSON.stringify(folderGroupRec("
               + json.dumps(project) + ")));\n")
    assert rec["members"][0]["file"] == "research/drafts/Notes.junoview.html"


def test_folder_bundle_reads_nested_members_without_escaping(tmp_path):
    root = tmp_path / "Climate.junoview"
    (root / "research").mkdir(parents=True)
    _write_deck(root / "research" / "Notes.junoview.html", "Notes", 2)
    _write_deck(tmp_path / "outside.junoview.html", "Outside", 1)
    rec = {"name": "Climate", "kind": "binder", "slides": [], "members": [
        {"deck": "Climate - Notes", "own": 1,
         "file": "research/Notes.junoview.html", "loc": "research"},
        {"deck": "Outside", "own": 1, "file": "../outside.junoview.html"}]}
    (root / "group.junoview.html").write_text(
        '<script type="application/json" id="junoview-data">'
        + json.dumps({"junoview": 1, "presentations": [rec]}) + '</script>',
        encoding="utf-8")
    bundle = folder_bundle(root)
    assert [p["name"] for p in bundle["presentations"]] == [
        "Climate - Notes", "Climate"]
