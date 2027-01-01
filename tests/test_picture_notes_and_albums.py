"""Notes on a project's pictures, and photo albums.

Each picture of a project has notes in named tabs, shown in All images'
Notes view, in a picture's details and in a photo album: a kind of folder
that holds pictures only and opens as a small All images. A picture in an
album stays where it is and may be in several albums. A tab's words become
the picture's caption; "Save to folder or photo album" is on a picture's
right-click wherever it is shown.

The pure pieces run under the JS engine: the record's two fields kept the
same by the page and by Python (a save from the desktop app), the identity
of a picture held only inside a presentation, and the tree with an album
among the folders. The wiring is pinned as text.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets, branding
from junoview.notebook.presentations import (
    as_presentations,
    picture_notes,
    project_albums,
)

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _deck() -> str:
    return assets.deck_js()


def _run(fns, body):
    from test_collections import _node
    deck = _deck()
    src = "\n".join(lift_fn(deck, f) for f in fns)
    return _node("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
                 + lift_var(deck, "PN_TABS_MAX") + "\n" + src + "\n" + body)


_ASTRAL = "\U0001d538"          # two UTF-16 units: JS counts it as 2
_FILES = [{"id": "f1", "path": "images/map.png"},
          {"id": "f2", "path": "images/ice.png"},
          {"id": "constructor", "path": "images/odd.png"}]
_NOTES = {
    "f1": [{"id": "t1", "name": "Notes", "text": "redo with a larger font"}],
    "f:f1": [{"id": "t1", "name": "Notes", "text": "redo with a larger font"},
             {"id": "t2", "name": "Caption", "text": "Sea ice, September."},
             {"id": "t2", "name": "Twice", "text": "same id: dropped"},
             {"id": "bad id!", "name": "x", "text": "bad id: dropped"},
             {"id": "t3", "name": "", "text": 7},
             {"id": "t4", "name": _ASTRAL * 30, "text": "60 units: kept"},
             {"id": "t5", "name": _ASTRAL * 31, "text": "62 units: Notes"},
             "not a tab", ["nor this"]],
    "f:gone": [{"id": "t1", "name": "Notes", "text": "a file deleted"}],
    "s:1k2j3h": [{"id": "t1", "name": "Caption", "text": "inside a talk"}],
    "s:BAD": [{"id": "t1", "name": "Notes", "text": "not a hash"}],
    "f:f2": [],
    "f:constructor": [{"id": "constructor", "name": "Notes", "text": "x"}],
}
_ALBUMS = [
    {"id": "a1", "name": "Figures for the journal", "loc": "papers/ice",
     "pics": ["f2", "f1", "f2", "gone", 7, "constructor"]},
    {"id": "a1", "name": "Same id: dropped", "pics": []},
    {"id": "a2", "name": "", "loc": "../..", "pics": "not a list"},
    {"id": "a3", "name": "x" * 81},
    {"id": "bad id!", "name": "dropped"},
    {"name": "no id"}, "not an album", None,
]


@needs_js
def test_notes_and_albums_are_kept_the_same_by_page_and_app():
    for files in (_FILES, None):
        arg = "null" if files is None else json.dumps(files)
        js = _run(("pnNorm", "albNorm", "projPathNorm", "deviceSafe"),
                  "console.log(JSON.stringify([pnNorm(" + json.dumps(_NOTES)
                  + "," + arg + "),albNorm(" + json.dumps(_ALBUMS) + ","
                  + arg + ")]));")
        ids = None if files is None else {f["id"] for f in files}
        assert js == [picture_notes(_NOTES, ids), project_albums(_ALBUMS, ids)]


def test_a_pictures_notes_keep_their_tabs_and_names():
    got = picture_notes(_NOTES, {f["id"] for f in _FILES})
    # keyed by a file of the project or a picture's hash, nothing else; a
    # file no longer in the project takes its notes with it
    assert sorted(got) == ["f:constructor", "f:f1", "s:1k2j3h"]
    tabs = got["f:f1"]
    assert [t["id"] for t in tabs] == ["t1", "t2", "t3", "t4", "t5"]
    assert [t["name"] for t in tabs] == [
        "Notes", "Caption", "Notes", _ASTRAL * 30, "Notes"]
    assert tabs[2]["text"] == "" and tabs[1]["text"] == "Sea ice, September."
    # at most twelve tabs a picture
    many = picture_notes({"s:a": [{"id": f"t{i}", "name": f"Tab {i}",
                                   "text": ""} for i in range(20)]})
    assert len(many["s:a"]) == 12
    assert picture_notes("not a dict") == {} and picture_notes(None) == {}


def test_an_album_holds_only_the_projects_files_once_each():
    got = project_albums(_ALBUMS, {f["id"] for f in _FILES})
    assert [a["id"] for a in got] == ["a1", "a2", "a3"]
    first = got[0]
    assert first == {"id": "a1", "name": "Figures for the journal",
                     "loc": "papers/ice", "pics": ["f2", "f1", "constructor"]}
    # a folder that would climb out of the project is the top: no loc
    assert "loc" not in got[1] and got[1]["name"] == "Photo album"
    assert got[1]["pics"] == [] and got[2]["name"] == "Photo album"
    # without the files, any id is kept, each once
    assert project_albums(_ALBUMS)[0]["pics"] == ["f2", "f1", "gone",
                                                  "constructor"]


@needs_js
def test_the_record_keeps_notes_and_albums_on_a_save():
    # the files as the app makes them: the odd id stays out of this one
    rec = {"name": "Climate", "kind": "binder", "slides": [],
           "members": [{"deck": "Climate - Talk", "own": 1}],
           "dirs": ["images", "papers"], "files": _FILES[:2],
           "pnotes": _NOTES, "albums": _ALBUMS}
    js = _run(("binderNorm", "folderShowsNorm", "projDirsNorm",
               "projFilesNorm", "projFromNorm", "projPathNorm", "deviceSafe",
               "projExt", "projBase", "pnNorm", "albNorm"),
              "var PROJ_TYPES={};console.log(JSON.stringify(binderNorm("
              + json.dumps(rec) + ")));")
    py = as_presentations({"presentations": [rec]})
    assert py == [js]
    # notes and album places of a file not in the record are dropped
    assert sorted(js["pnotes"]) == ["f:f1", "s:1k2j3h"]
    assert js["albums"][0]["pics"] == ["f2", "f1"]
    # a record with neither keeps neither
    bare = dict(rec, pnotes={}, albums=[])
    assert "pnotes" not in as_presentations([bare])[0]
    assert "albums" not in as_presentations([bare])[0]


@needs_js
def test_a_picture_inside_a_presentation_is_known_by_its_bytes():
    end = "Z" * 100
    srcs = ["data:image/png;base64," + "A" * 400 + end,
            "data:image/png;base64," + "B" * 400 + end,     # same end, length
            "data:image/png;base64," + "A" * 401 + end,     # one longer
            "data:image/png;base64," + "A" * 400 + end[1:] + "Y",  # other end
            ""]
    sig = _run(("picSig",), "console.log(JSON.stringify("
               + json.dumps(srcs) + ".map(picSig)));")
    # the length and the last 64 characters, as All images lists a row
    assert sig[0] == sig[1]
    assert len(set(sig[:1] + sig[2:])) == 4
    for s in sig:
        assert picture_notes({"s:" + s: [{"id": "t1", "name": "Notes",
                                          "text": "x"}]}), s


@needs_js
def test_notes_with_nothing_in_them_are_not_kept():
    got = _run(("pnBlank", "pnMoveKey", "pnNewId"), """
      var r={pnotes:{'s:abc':[{id:'t1',name:'Caption',text:'x'}],
                     'f:f9':[{id:'t1',name:'Notes',text:'mine'}]}};
      pnMoveKey(r,'s:abc','f:f1');
      var r2={pnotes:{'s:abc':[{id:'t1',name:'Notes',text:'old'}],
                      'f:f1':[{id:'t1',name:'Notes',text:'kept'}]}};
      pnMoveKey(r2,'s:abc','f:f1');
      console.log(JSON.stringify([
        pnBlank([]), pnBlank([{id:'t1',name:'Notes',text:''}]),
        pnBlank([{id:'t1',name:'Caption',text:''}]),
        pnBlank([{id:'t1',name:'Notes',text:'a'}]),
        pnBlank([{id:'t1',name:'Notes',text:''},{id:'t2',name:'B',text:''}]),
        r.pnotes, r2.pnotes,
        pnNewId([{id:'t1'},{id:'t3'}]), pnNewId([])]));""")
    assert got[:5] == [True, True, False, False, False]
    # a picture's notes follow it when it becomes a file, and never over
    # notes the file already has
    assert got[5] == {"f:f1": [{"id": "t1", "name": "Caption", "text": "x"}],
                      "f:f9": [{"id": "t1", "name": "Notes", "text": "mine"}]}
    assert got[6] == {"f:f1": [{"id": "t1", "name": "Notes", "text": "kept"}]}
    # a new tab's id is one no tab of the picture has
    assert got[7] == "t4" and got[8] == "t1"


_TREE_FNS = ("nameCmp", "projTreeModel", "projPathNorm", "deviceSafe",
             "projBase", "projParent", "projKindOf", "projExt", "binderShort")
_PROJ = {"name": "Climate", "kind": "binder", "slides": [],
         "members": [{"deck": "Climate - Talk", "own": 1}],
         "dirs": ["images", "papers"],
         "files": [{"id": "f1", "path": "images/map.png",
                    "type": "image/png"},
                   {"id": "f2", "path": "papers/draft.txt",
                    "type": "text/plain", "text": ""}],
         "albums": [{"id": "a2", "name": "Talk figures", "pics": ["f1"]},
                    {"id": "a1", "name": "Figures for the journal",
                     "loc": "papers", "pics": ["f1"]},
                    {"id": "a3", "name": "Posters", "loc": "papers/old",
                     "pics": []}]}


@needs_js
def test_the_tree_lists_an_album_among_the_folders():
    rows = _run(_TREE_FNS, "console.log(JSON.stringify(projTreeModel("
                + json.dumps(_PROJ) + ",{open:{'a:a1':1},"
                "cur:'a:a2'})));")
    seen = [(r["k"], r.get("name"), r["depth"]) for r in rows]
    assert seen == [
        ("dir", "images", 0), ("file", "map.png", 1),
        ("dir", "papers", 0),
        ("dir", "old", 1),                  # an album's folder is made
        ("album", "Posters", 2),
        # in a folder: after its folders, before its files
        ("album", "Figures for the journal", 1), ("file", "draft.txt", 1),
        # at the top: after the folders, before the files
        ("album", "Talk figures", 0), ("deck", "Talk", 0)]
    by = {r.get("name"): r for r in rows}
    assert by["Figures for the journal"]["key"] == "a:a1"
    assert by["Figures for the journal"]["open"]
    assert by["Talk figures"]["cur"] and by["Talk figures"]["n"] == 1
    assert by["papers"]["n"] == 3 and by["old"]["n"] == 1
    # a filter finds an album by name, with the folders it is in
    found = _run(_TREE_FNS, "console.log(JSON.stringify(projTreeModel("
                 + json.dumps(_PROJ) + ",{q:'journal',albOpen:{a1:1}})));")
    assert [(r["k"], r.get("name")) for r in found] == [
        ("dir", "papers"), ("album", "Figures for the journal")]
    # only the tree folds an album (albOpen); File control's rows do not
    assert not [r for r in rows if "fold" in r]


@needs_js
def test_an_open_album_lists_its_pictures_in_the_tree():
    rows = _run(_TREE_FNS, "console.log(JSON.stringify(projTreeModel("
                + json.dumps(_PROJ) + ",{albOpen:{a1:1},open:{'f:f1':1}})));")
    at = [r.get("key") for r in rows]
    i = at.index("a:a1")
    assert rows[i]["fold"] is True
    # a second row of the picture, keyed by the album and the file
    kid = rows[i + 1]
    assert (kid["k"], kid["key"], kid["path"], kid["depth"], kid["open"]) == (
        "file", "a:a1/f1", "images/map.png", rows[i]["depth"] + 1, True)
    by = {r.get("key"): r for r in rows}
    assert by["a:a2"]["fold"] is False
    assert "a:a2/f1" not in by
    # an album with no pictures has no fold
    assert "fold" not in by["a:a3"]
    keys = _run(("albIdOf", "pjtFileKey"), "console.log(JSON.stringify("
                "['a:a1','a:a1/f1','f:f1','p:a/b','d:A/B','',null].map("
                "function(k){return [albIdOf(k),pjtFileKey(k)];})));")
    assert keys == [["a1", "a:a1"], ["a1", "f:f1"], ["", "f:f1"],
                    ["", "p:a/b"], ["", "d:A/B"], ["", ""], ["", None]]


@needs_js
def test_the_folder_on_disk_holds_the_notes_and_the_albums():
    """The project's record in its folder: left out of it, notes and albums
    would be gone the next time the folder is read."""
    rec = dict(_PROJ, pnotes={"f:f1": _NOTES["f:f1"][:2]})
    got = _run(("folderGroupRec", "folderFileNames", "folderSafe", "projJoin",
                "projPathNorm", "deviceSafe"),
               "function binderShortDisk(bn,m){return m.deck;}"
               "console.log(JSON.stringify(folderGroupRec("
               + json.dumps(rec) + ",null)));")
    assert got["albums"] == _PROJ["albums"]
    assert got["pnotes"] == rec["pnotes"]
    deck = _deck()
    adopt = lift_fn(deck, "folderAdopt")
    assert "pnotes:rec.pnotes,albums:rec.albums" in adopt
    one = lift_fn(deck, "binderFileList")
    assert "rec.pnotes=deep(b.pnotes)" in one
    assert "rec.albums=deep(b.albums)" in one


def test_an_album_is_a_door_of_the_tree_and_its_page():
    deck = _deck()
    assert "57y2-picture-albums" in assets.DECK_PARTS
    assert "album" in branding.icons_map()
    # New, a folder's menu, an album's own rows, a picture file's Save to
    assert "id='pjt-new-album'" in lift_fn(deck, "pjtNewMenu")
    menu = lift_fn(deck, "pjtMenu")
    assert "'New photo album here'" in menu and "albMenuRows(m,bn,al)" in menu
    assert "id='pjt-keep'" in menu
    # File control lists an album, and its ribbon makes one
    assert "'Photo album'" in lift_fn(deck, "folderPageDraw")
    # (as a tile, its first picture over its name)
    assert "albGet(nm,it.id).pics[0]" in lift_fn(deck, "fdpIconTile")
    assert "['fc-new-album'" in lift_fn(deck, "folderBoot")
    # an album opens as a tab: All images for its pictures
    assert "projImagesPage(col,bn,key.slice(2))" in lift_fn(deck, "projPageDraw")
    assert "k.indexOf('a:')===0" in lift_fn(deck, "projTabKeyOk")
    assert "albRows(bn,alb,rows)" in lift_fn(deck, "projImagesPage")
    # a picture dropped on an album goes in and stays where it is
    assert ("albDropOn(bn,pjtFileKey(key),dir.slice(2))"
            in lift_fn(deck, "projMoveDo"))
    assert "album:d.slice(2)" in lift_fn(deck, "projDropDirAt")


def test_the_notes_view_and_the_doors_to_save_a_picture():
    deck = _deck()
    body = lift_fn(deck, "projImagesBody")
    # a third view beside List and Pictures
    assert "choice('View','Notes','view','notes','notes')" in body
    assert "pnBoard(col,bn,rows,{alb:albId},pairs)" in body
    assert "['grid','notes'].indexOf(o.view)>=0" in lift_fn(deck, "projImgPrefs")
    # a picture's details hold its notes and Save to
    pop = lift_fn(deck, "projImgPop")
    assert "pnEditor(bn,r,{rows:6,close:close})" in pop
    assert "id='pfp-pop-keep'" in pop
    # the slide's right-click asks 57y2 for its rows
    assert ("if(typeof picKeepRows==='function') picKeepRows(c.sec,c.row);"
            in lift_fn(deck, "cmPictureRows"))
    rows = lift_fn(deck, "picKeepRows")
    assert "'Save to folder or photo album'" in rows
    assert "'Caption from the notes: '+t.name" in rows
    # Insert > Image > From files: a tab of the notes as the caption
    assert "cs.id='pic-pick-cap'" in lift_fn(deck, "picFilesDraw")
    assert "pnCaptionNew(cap)" in lift_fn(deck, "picPut")
    # an empty box of notes is empty
    assert "placeholder" not in lift_fn(deck, "pnEditor")
    # the record's one writer keeps both fields; a picture made a file
    # keeps its notes
    edit = lift_fn(deck, "binderEdit")
    assert "d.pnotes=pn" in edit and "d.albums=al" in edit
    assert ("pnMoveKey(x,'s:'+picSig(r.src),'f:'+id)"
            in lift_fn(deck, "projInsideToFile"))
    # the words being typed survive a redraw of the page
    assert "pnKeep" in lift_fn(deck, "projPageDraw")
