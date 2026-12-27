"""Projects: a project is a file tree.

Projects have a regular file structure with folders, where double-clicking
opens something as a tab. Tabs are for things in the one project or repo.
A project has folders of images that can go into things, a generated table
of every image (size, where used, path, refresh), references (.bib) files
to cite from, and a "move into project" that deletes the original so the
only one left is in the project.

The pure pieces run under the JS engine: the tree as data, paths, a free
name, the record kept the same by the page and the desktop app's save, and
a .bib entry written into its file and read back. Python's folder_bundle
reads a project's files from disk. The wiring is pinned as text;
tests/test_projects_in_a_browser.py drives it with a real mouse.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets, branding
from junoview.notebook.presentations import (
    as_presentations,
    folder_bundle,
    project_path,
)

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")
ASSETS = Path(assets.__file__).parent


def _deck() -> str:
    return assets.deck_js()


def _run(fns, body, pre=""):
    from test_collections import _node
    src = "\n".join(lift_fn(_deck(), f) for f in fns)
    return _node("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
                 + pre + src + "\n" + body)


_TREE_FNS = ("projTreeModel", "projPathNorm", "deviceSafe", "projBase",
             "projParent", "projKindOf", "projExt", "binderShort")
_PROJ = {"name": "Climate", "kind": "binder", "slides": [],
         "members": [{"deck": "Climate - Intro", "own": 1},
                     {"deck": "Climate - Methods", "own": 1,
                      "loc": "chapters"},
                     {"deck": "Outside talk"}],
         "dirs": ["images", "chapters", "empty"],
         "files": [{"id": "f1", "path": "images/map.png",
                    "type": "image/png", "w": 8, "h": 6, "size": 90},
                   {"id": "f2", "path": "references.bib",
                    "type": "text/x-bibtex", "text": "@misc{a,title={A}}"},
                   {"id": "f3", "path": "images/old/ice.JPG",
                    "type": "image/jpeg"}]}


@needs_js
def test_the_tree_is_folders_first_then_files_by_name():
    rows = _run(_TREE_FNS, "console.log(JSON.stringify(projTreeModel("
                + json.dumps(_PROJ) + ",{open:{'f:f1':1},cur:'d:Climate - "
                "Intro',shut:{'images/old':1}})));")
    seen = [(r["k"], r.get("name"), r["depth"]) for r in rows]
    assert seen == [
        # only files: All images and All references are buttons under the
        # tree, not rows of it
        ("dir", "chapters", 0), ("deck", "Methods", 1),
        ("dir", "empty", 0),            # an empty folder is kept
        ("dir", "images", 0),
        ("dir", "old", 1),              # folded: its picture is not listed
        ("file", "map.png", 1),
        # a member's name without the project's; files by name
        ("deck", "Intro", 0), ("deck", "Outside talk", 0),
        ("file", "references.bib", 0)]
    by = {r.get("name"): r for r in rows}
    assert by["map.png"]["open"] and not by["references.bib"]["open"]
    assert by["Intro"]["cur"] and by["map.png"]["kind"] == "image"
    assert by["references.bib"]["kind"] == "bib"
    assert by["Outside talk"]["own"] is False
    assert by["old"]["shut"] and by["images"]["n"] == 2
    # a filter keeps the folders a match is in, and nothing else
    rows = _run(_TREE_FNS, "console.log(JSON.stringify(projTreeModel("
                + json.dumps(_PROJ) + ",{q:'ice'})));")
    assert [(r["k"], r.get("name")) for r in rows] == [
        ("dir", "images"), ("dir", "old"),
        ("file", "ice.JPG")]


@needs_js
def test_a_path_inside_a_project_is_made_the_same_by_page_and_app():
    raw = ["images/map.png", "  a / b /c.txt ", "..\\..\\etc\\passwd",
           "./x//y", 'bad<>:"|?*name.bib', "", "/", "a/" * 20 + "z",
           "x" * 100, 7, None, "CON", "nul.md", "a/Com1.tar.gz/lpt9 .x",
           "com\xb9", "conout$.txt", "console/com10/com0/nul-1/my con",
           "con" + " " * 90 + "x"]
    js = _run(("projPathNorm", "deviceSafe"), "console.log(JSON.stringify("
              + json.dumps(raw) + ".map(projPathNorm)));")
    assert js == [project_path(r) for r in raw]
    assert js[:5] == ["images/map.png", "a/b/c.txt", "etc/passwd", "x/y",
                      "badname.bib"]
    # never climbs out of the project
    assert ".." not in "/".join(js)
    # nor a name Windows keeps for a device, which no file can have
    assert js[11:16] == ["_CON", "_nul.md", "a/_Com1.tar.gz/_lpt9 .x",
                         "_com\xb9", "_conout$.txt"]
    assert js[16] == raw[16]
    assert [project_path(p) for p in js[11:17]] == js[11:17]


@needs_js
def test_a_presentations_file_is_never_a_device():
    """The file a presentation called CON is saved as in a folder
    (deck/60), which the browser would not make."""
    from junoview.server.exports import export_name
    names = ["CON", "nul", "aux.v2", "prn .notes", "Console", "", "a:b"]
    js = _run(("deckFileName", "deviceSafe"), "console.log(JSON.stringify("
              + json.dumps(names) + ".map(deckFileName)));",
              pre="var pres={name:'x'};\n")
    assert js == ["_CON.junoview.html", "_nul.junoview.html",
                  "_aux.v2.junoview.html", "_prn .notes.junoview.html",
                  "Console.junoview.html", "presentation.junoview.html",
                  "a-b.junoview.html"]
    # the same names the app's own exports step round
    assert [export_name(n, "") for n in names[:5]] == [
        j[:-len(".junoview.html")] for j in js[:5]]


@needs_js
def test_a_new_file_never_takes_a_name_in_use():
    js = _run(("projFreePath", "projJoin", "projParent", "projBase",
               "projExt"),
              "var b=" + json.dumps(_PROJ) + ";console.log(JSON.stringify(["
              "projFreePath(b,'images/map.png'),"
              "projFreePath(b,'IMAGES/MAP.png'),"
              "projFreePath(b,'images/map.png','f1'),"
              "projFreePath(b,'images'),"
              "projFreePath(b,'notes.txt')]));")
    assert js == ["images/map 2.png", "IMAGES/MAP 2.png", "images/map.png",
                  "images 2", "notes.txt"]


@needs_js
def test_the_record_is_kept_the_same_by_the_page_and_the_projects_save():
    rec = dict(_PROJ, one=1, gone=["Old copy", "Old copy", ""],
               members=_PROJ["members"] + [
                   {"deck": "Hidden", "own": 1, "hide": 1, "loc": "../x"}],
               files=_PROJ["files"] + [
                   {"id": "bad id!", "path": "x.png"},
                   {"id": "f9", "path": "IMAGES/map.png"},
                   {"id": "f4", "path": "images/new.png", "type": "image/png",
                    "data": "data:image/png;base64,AAAA"}])
    js = _run(("binderNorm", "folderShowsNorm", "projDirsNorm",
               "projFilesNorm", "projFromNorm", "projPathNorm",
               "deviceSafe", "projExt"),
              "var PROJ_TYPES={};console.log(JSON.stringify(binderNorm("
              + json.dumps(rec) + ")));")
    assert as_presentations({"presentations": [rec]}) == [js]
    assert js["dirs"] == ["chapters", "empty", "images"]
    assert [f["id"] for f in js["files"]] == ["f1", "f2", "f3", "f4"]
    # a picture's bytes travel with the record until the page takes them
    assert js["files"][3]["data"].startswith("data:image/png")
    assert [m.get("loc") for m in js["members"]] == [
        None, "chapters", None, "x"]
    assert js["gone"] == ["Old copy"] and js["one"] == 1


# where a file was taken from, kept the same by the page and the desktop
# app's save: bad, long, infinite, 1.0 and astral values alike
_ASTRAL = "\U0001d538"          # two UTF-16 units: JS counts it as 2
_FROMS = [
    {"k": "file", "name": "map.png", "mod": 1731500000123.4, "size": 2048,
     "extra": "dropped"},
    {"k": "file", "name": "map.png", "mod": float("inf"), "size": -3},
    {"k": "file", "name": "x" * 301, "mod": 5},          # no name: dropped
    {"k": "file", "name": _ASTRAL * 150, "size": 1.0},    # 300 units: kept
    {"k": "file", "name": _ASTRAL * 151},                 # 302 units: dropped
    {"k": "nb", "ref": "sea_ice::cell:p4", "page": 1.0, "title": "Extent",
     "nbpath": "a/sea_ice.ipynb", "nbtitle": "Sea ice", "mod": 2.5,
     "sig": "1k2j3h"},
    {"k": "nb", "ref": "sea_ice::fig", "page": 1.5, "sig": "BAD!",
     "title": "t" * 301, "nbtitle": _ASTRAL * 151},
    {"k": "nb", "ref": "sea_ice::fig", "page": 100},
    {"k": "nb", "ref": "no-anchor"},                      # no stem::anchor
    {"k": "nb", "ref": "a::b", "page": True, "mod": True},
    {"k": "link", "name": "x"}, "file", None, [], {"k": "file"},
    {"k": "file", "name": "a.png", "mod": float("nan"), "size": 10 ** 30},
]


@needs_js
def test_where_a_file_came_from_is_kept_the_same_by_page_and_app():
    raw = json.dumps(_FROMS)    # Infinity and NaN, as JS writes them
    js = _run(("projFromNorm",), "console.log(JSON.stringify(" + raw
              + ".map(projFromNorm)));")
    from junoview.notebook.presentations import project_file_from
    py = [project_file_from(r) for r in _FROMS]
    assert js == py
    assert py[0] == {"k": "file", "name": "map.png", "mod": 1731500000123,
                     "size": 2048}
    assert py[1] == {"k": "file", "name": "map.png"}
    assert py[2] is None and py[4] is None
    assert py[3]["name"] == _ASTRAL * 150 and py[3]["size"] == 1
    assert py[5] == {"k": "nb", "ref": "sea_ice::cell:p4", "page": 1,
                     "title": "Extent", "nbpath": "a/sea_ice.ipynb",
                     "nbtitle": "Sea ice", "mod": 3, "sig": "1k2j3h"}
    assert py[6] == {"k": "nb", "ref": "sea_ice::fig"}
    assert py[7] == {"k": "nb", "ref": "sea_ice::fig"}
    assert py[8] is None and py[9] == {"k": "nb", "ref": "a::b"}
    assert py[10:15] == [None] * 5
    assert py[15]["name"] == "a.png" and "mod" not in py[15]
    # an infinite size does not stop the save
    files = [{"id": "f1", "path": "a.png", "size": float("inf"), "w": 2.5,
              "from": _FROMS[0]}]
    from junoview.notebook.presentations import project_files
    got = project_files(files)
    assert got == [{"id": "f1", "path": "a.png", "type":
                    "application/octet-stream", "w": 3,
                    "from": py[0]}]
    js2 = _run(("projFilesNorm", "projFromNorm", "projPathNorm",
                "deviceSafe", "projExt", "projBase"),
               "var PROJ_TYPES={};console.log(JSON.stringify(projFilesNorm("
               + json.dumps(files) + ")));")
    assert js2 == got
    # a picture's label, kept the same by both: names a label can have, the
    # first of each, at most eight
    files = [{"id": "f2", "path": "b.png", "lbl": "fig:b  bad name! fig:b fig:c"},
             {"id": "f3", "path": "c.png", "lbl": "  "},
             {"id": "f4", "path": "d.png", "lbl": 7}]
    got = project_files(files)
    assert [f.get("lbl") for f in got] == ["fig:b bad fig:c", None, None]
    js3 = _run(("projFilesNorm", "projFromNorm", "projPathNorm",
                "deviceSafe", "projExt", "projBase"),
               "var PROJ_TYPES={};console.log(JSON.stringify(projFilesNorm("
               + json.dumps(files) + ")));")
    assert js3 == got


@needs_js
def test_the_source_rides_in_the_group_file_and_a_download():
    rec = dict(_PROJ, files=[dict(_PROJ["files"][0], **{"from": {
        "k": "file", "name": "map.png", "mod": 5, "size": 9}}),
        dict(_PROJ["files"][1], **{"from": {"k": "nb", "ref": "a::b",
                                             "sig": "x1"}})])
    pre = ("function binderShortDisk(bn,m){return m.deck;}\n"
           "function projBlobGet(){return Promise.resolve('data:image/png;"
           "base64,AA');}\n")
    js = _run(("folderGroupRec", "folderFileNames", "folderSafe", "projJoin",
               "projPathNorm", "deviceSafe", "projFilesCarry", "projKindOf", "projExt",
               "projBase"),
              "var b=" + json.dumps(rec) + ";var g=folderGroupRec(b,null);"
              "projFilesCarry(b).then(function(c){console.log(JSON.stringify("
              "{g:g.files,c:c}));});", pre=pre)
    assert js["g"][0]["from"] == {"k": "file", "name": "map.png", "mod": 5,
                                  "size": 9}
    assert js["g"][1]["from"] == {"k": "nb", "ref": "a::b", "sig": "x1"}
    assert js["c"][0]["from"]["name"] == "map.png"
    assert js["c"][0]["data"].startswith("data:image/png")
    assert js["c"][1]["from"]["ref"] == "a::b"


@needs_js
def test_a_figure_hash_and_a_file_name_from_words():
    js = _run(("projSig", "projSlug"),
              "console.log(JSON.stringify([projSig(''),projSig('a'),"
              "projSig('<svg>−</svg>'),projSlug('Extent anomaly (2020)'),"
              "projSlug('Été — Sea−ice!'),projSlug('***'),"
              "projSlug('x'.repeat(60))]));")
    assert all(len(h) <= 16 and h.isalnum() and h == h.lower() for h in js[:3])
    assert js[1] != js[2]
    assert js[3:6] == ["extent-anomaly-2020", "ete-sea-ice", ""]
    assert len(js[6]) == 40


@needs_js
def test_a_reference_is_written_into_its_bib_file_and_read_back():
    fns = ("bibParse", "bibTex", "bibNamesCut", "bibUnbrace", "projBibSpans",
           "projBibEntryText",
           "bibValue")
    text = ("% refs\n\n@article{smith2020,\n  author = {Smith, Jo},\n"
            "  title = {Old {title}}\n}\n\n@book{doe,\n  title={Ice}\n}\n")
    js = _run(fns, "var t=" + json.dumps(text) + ";" + """
      var sp=projBibSpans(t);
      var one=projBibEntryText('smith2020',{type:'article',
        author:'Smith, Jo',title:'New title',year:'2021'});
      var s=sp.filter(function(x){return x.key==='smith2020';})[0];
      var t2=t.slice(0,s.a)+one+t.slice(s.b);
      console.log(JSON.stringify({keys:sp.map(function(x){return x.key;}),
        back:bibParse(t2).entries,head:t2.slice(0,8)}));
    """, pre="var BIB_OPEN='{',BIB_CLOSE='}';\n")
    assert js["keys"] == ["smith2020", "doe"]
    assert js["back"]["smith2020"] == {"type": "article",
                                       "author": "Smith, Jo",
                                       "title": "New title", "year": "2021"}
    assert js["back"]["doe"]["title"] == "Ice"
    assert js["head"] == "% refs\n\n"   # the rest of the file is untouched


_BIB_FNS = ("projBibInto", "projBibPut", "projBibDrop", "projBibWrote",
            "projBibEntries", "projBibFiles", "projBibSpans",
            "projBibEntryText", "bibParse", "bibTex", "bibNamesCut",
            "bibUnbrace", "bibValue",
            "projKindOf", "projExt", "projBase")
_BIB_PRE = """var BIB_OPEN='{',BIB_CLOSE='}';
var projBibMemo=null,projBibTarget='',projPageKey='',projPageNoKeep=false;
var untied=[],drawn=0;
var REC={files:[
  {id:'own',path:'references.bib',type:'text/x-bibtex',
   text:'@misc{a,title={A}}'},
  {id:'up',path:'refs.bib',type:'text/x-bibtex',
   text:'@misc{b,title={B}}\\n\\n@misc{c,title={C}}\\n',
   from:{k:'file',name:'refs.bib'}}]};
function projMine(){return 'P';}
function projOn(){return 'P';}
function projRec(bn){return bn==='P'?REC:null;}
function projTextSet(bn,id,text){
  REC.files.forEach(function(f){if(f.id===id){f.text=text;}});
  projBibMemo=null;}
function projSrcUntie(bn,id,typed){
  untied.push([bn,id,!!typed]);
  REC.files.forEach(function(f){if(f.id===id) delete f.from;});
  projBibMemo=null;}
function projPageDraw(){drawn++;}
function projSrcWhat(f){return 'refs.bib on your computer';}
function $(s){return null;}
function toast(){}
function tie(){REC.files[1].from={k:'file',name:'refs.bib'};projBibMemo=null;}
function textOf(id){return REC.files.filter(function(f){return f.id===id;})[0].text;}
function keys(id){return Object.keys(bibParse(textOf(id)).entries).sort();}
"""


@needs_js
def test_a_reference_added_on_a_tied_bib_page_lands_in_that_file():
    """Every upload is kept in step with a file on your computer. On such a
    .bib's page, Add by hand / by DOI / a .bib must write into that file
    (not another .bib or the deck), an Edit from the Citations pane must
    do the same, and Remove must work. A change made with the buttons lands
    in the file and unties it, as typing on the page does."""
    deck = _deck()
    js = _run(tuple(f for f in _BIB_FNS if f"function {f}(" in deck), """
      var out={};
      // the page's Add by hand: projBibTarget is the page's file
      projBibTarget='up';
      out.put=projBibPut('n1',{type:'misc',title:'N1'});
      out.added={up:keys('up'),own:keys('own'),untied:untied.slice()};
      // Edit of an entry already in the tied file: changed in that file
      tie();untied=[];projBibTarget='';
      projBibPut('b',{type:'misc',title:'B2'});
      out.edit={title:bibParse(textOf('up')).entries.b.title,
        own:keys('own'),untied:untied.slice()};
      // Remove of an entry of the tied file
      tie();untied=[];
      out.drop=projBibDrop('c');
      out.dropped={up:keys('up'),untied:untied.slice()};
      // nothing asked: a new key goes into the file not kept in step
      untied=[];projBibTarget='';
      projBibPut('z',{type:'misc',title:'Z'});
      out.plain={own:keys('own'),untied:untied.slice()};
      console.log(JSON.stringify(out));
    """, pre=_BIB_PRE)
    assert js["put"] is True
    assert js["added"] == {"up": ["b", "c", "n1"], "own": ["a"],
                           "untied": [["P", "up", True]]}
    assert js["edit"] == {"title": "B2", "own": ["a"],
                          "untied": [["P", "up", True]]}
    assert js["drop"] is True
    assert js["dropped"] == {"up": ["b", "n1"], "untied": [["P", "up", True]]}
    assert js["plain"] == {"own": ["a", "z"], "untied": []}


_CHECK_PRE = """var reads=0,projSrcSt={},PROJ_CHECK_MS=15000;
var REC={files:[{id:'t1',path:'notes.txt',type:'text/plain'}]};
for(var i=0;i<40;i++) REC.files.push({id:'f'+i,path:'images/p'+i+'.png',
  type:'image/png',from:{k:'file',name:'p'+i+'.png',mod:5,size:9}});
function projRec(bn){reads++;return JSON.parse(JSON.stringify(REC));}
function projFile(bn,id){return (projRec(bn).files||[]).filter(function(f){
  return f.id===id;})[0]||null;}
function projSrcHandle(id){return Promise.resolve(null);}
function permReadOK(){return Promise.resolve(true);}
function projSrcRedrawSoon(){}
function projNbCheckOne(){return 'same';}
"""


@needs_js
def test_the_source_check_reads_the_record_once_not_once_per_file():
    """Each file's source check reads and normalises the record once, not
    once per file before its 15 s throttle. Otherwise every draw of File
    control or All images reads the record once per file (200 pictures:
    some 400 reads, a visible stall on every draw)."""
    js = _run(("projSrcCheck", "projSrcCheckAll", "projSrcSet",
               "projSrcState"), """
      projSrcCheckAll('P',true).then(function(s1){
        var first=reads;reads=0;
        return projSrcCheckAll('P').then(function(s2){
          var again=reads;reads=0;
          return projSrcCheck('P','f3').then(function(s3){
            var one=reads;reads=0;
            return projSrcCheck('P','f3',true).then(function(s4){
              console.log(JSON.stringify({first:first,again:again,one:one,
                now:reads,n:s1.length,s:s1[0],s2:s2[0],s3:s3,s4:s4}));
            });
          });
        });
      });
    """, pre=_CHECK_PRE)
    assert js["n"] == 40 and js["s"] == js["s2"] == js["s3"] == "none"
    assert js["first"] == 1      # one read of the record for 40 files
    assert js["again"] == 1      # throttled: the cached state, no more reads
    assert js["one"] == 0        # a throttled single check reads nothing
    assert js["now"] == 1 and js["s4"] == "none"


@needs_js
def test_all_images_reads_each_presentation_once():
    """All images reads every presentation of the project (and the record)
    once, not again for each picture file. The rows, and each file's uses in
    order, are as expected. projUsesOf is lifted and projFile counts as a
    read of the record, so a return to per-file reads fails on the counts
    (rec 1+2N, decks 2+2N), not on a missing function."""
    deck = _deck()
    js = _run(tuple(f for f in ("projImageRows", "projEachImage", "projUsesOf",
                                "projKindOf", "projExt", "projBase")
                    if f"function {f}(" in deck), """
      var recReads=0,deckReads=0;
      function projFile(bn,id){return (projRec(bn).files||[]).filter(
        function(f){return f.id===id;})[0]||null;}
      var REC={members:[{deck:'A'},{deck:'B'}],files:[
        {id:'p1',path:'images/one.png',type:'image/png'},
        {id:'p2',path:'images/two.png',type:'image/png'},
        {id:'t1',path:'refs.bib',type:'text/x-bibtex'}]};
      var DECKS={A:{slides:[{annots:[{k:'image',src:'d1',pf:'p1'},
          {k:'image',src:'inside',fname:'x.png'}]},
        {annots:[{k:'group',items:[{k:'image',src:'d2',pf:'p2'}]}]}]},
        B:{slides:[{annots:[{k:'image',src:'d1',pf:'p1'},
          {k:'image',src:'tied',pf:'t1'},{k:'image',src:'inside',fkey:'k'}]}]}};
      function projRec(bn){recReads++;return REC;}
      function projDeckOf(n){deckReads++;return DECKS[n]||null;}
      var rows=projImageRows('P');
      console.log(JSON.stringify({rec:recReads,decks:deckReads,
        rows:rows.map(function(r){return [r.k,r.f?r.f.id:r.src,
          r.uses.map(function(u){return u.deck+u.slide;}),!!r.linked];})}));
    """)
    assert js["rec"] == 1 and js["decks"] == 2
    assert js["rows"] == [["file", "p1", ["A0", "B0"], False],
                          ["file", "p2", ["A1"], False],
                          ["inside", "inside", ["A0", "B0"], True]]


def test_a_draw_never_reads_the_record_for_each_row():
    """File control's rows and the tree's changed mark must not each read
    the whole record again (projFile per row)."""
    deck = _deck()
    assert "projFile(" not in lift_fn(deck, "pjtRow")
    page = lift_fn(deck, "folderPageDraw")
    assert "projFile(" not in page and "fileById[item.id]" in page
    assert "src:(f.from&&f.from.k)||''" in lift_fn(deck, "projTreeModel")
    assert "it.src==='nb'" in lift_fn(deck, "pjtRow")


def test_the_picture_source_words_name_the_thing():
    """The picture source words name the thing: no it / them / these /
    their / this one standing in for the file, the picture or the notebook
    (no 'Add them' button), and a source's state reads on its own after
    "From map.png"."""
    deck = _deck()
    for gone in ("ok:'Add them'", "These need you to allow reading them",
                 "Their notebooks are not open", "open it, then Refresh",
                 "every place it is used takes it", "every use takes it",
                 "in this one’s place", "Keep it as it is",
                 "chosen beside this", "since it was taken'",
                 "this one was saved as", "Replace to choose it again",
                 "no longer where it was", "asks to read it'",
                 "chooses it again'", "Reading it again…",
                 "Click to read it '", "to pick its figures",
                 "'Refresh them'", "folder inside this one",
                 "'A copy in the project, beside this one'",
                 "'A copy in the same folder, beside this one'",
                 "it can be changed here now",
                 "changed:'changed since',",
                 "every place it is used", "this file’s place",
                 "the ones that need you", "where it can be without",
                 "a file outside the project:"):
        assert gone not in deck, gone
    words = lift_fn(deck, "projSrcRefreshAll")
    assert "'Files that need permission to be read — '" in words
    assert "'Pictures whose notebooks are not open: '" in words
    assert "changed:'changed since taken'" in deck
    assert "ok:'Add the files'" in lift_fn(deck, "projUploadSorted")
    menu = lift_fn(deck, "pjtMenu")
    assert "'Another file from your computer in place of '+projBase(f.path)" in menu
    assert "'Keep '+projBase(f.path)+' unchanged, no '" in menu
    # one Replace button, one wording, on the picture's own page too
    assert ("+'from your computer in place of '+projBase(f.path)+'; the new "
            "file '" in lift_fn(deck, "projImagePage"))
    assert "wherever no permission is '" in lift_fn(deck, "projImagesTop")


def test_a_projects_folder_on_disk_carries_its_pictures_and_text(tmp_path):
    proj = tmp_path / "Climate.junoview"
    (proj / "images").mkdir(parents=True)
    png = b"\x89PNG\r\n\x1a\nfake"
    (proj / "images" / "map.png").write_bytes(png)
    (proj / "references.bib").write_text("@misc{a,title={A}}",
                                         encoding="utf-8")
    (tmp_path / "secret.txt").write_text("not the project's",
                                         encoding="utf-8")
    rec = {"name": "Climate", "kind": "binder", "slides": [], "members": [],
           "files": [{"id": "f1", "path": "images/map.png",
                      "type": "image/png"},
                     {"id": "f2", "path": "references.bib",
                      "type": "text/x-bibtex"},
                     {"id": "f3", "path": "../secret.txt",
                      "type": "text/plain"}]}
    (proj / "group.junoview.html").write_text(
        '<script type="application/json" id="junoview-data">'
        + json.dumps({"junoview": 1, "presentations": [rec]})
        + "</script>", encoding="utf-8")
    out = folder_bundle(proj)
    got = out["presentations"][-1]["files"]
    assert got[0]["data"] == ("data:image/png;base64,"
                              + base64.b64encode(png).decode())
    assert got[1]["text"] == "@misc{a,title={A}}"
    # a path that climbs out of the project is never read
    assert "text" not in got[2] and "data" not in got[2]


def test_the_wiring():
    deck = _deck()
    names = list(assets.DECK_PARTS)
    at = names.index("57v-folders")
    assert names[at:at + 3] == ["57v-folders", "57v2-file-preview",
                                "57w-projects"]
    boot = (ASSETS / "js" / "deck" / "99-boot.js").read_text(encoding="utf-8")
    assert "projectsBoot();" in boot
    # the tabs are the project's open files, its pictures and references
    # beside them; the bar under the slide is the file's own parts
    assert "var mine=projTabDecks(pb);" in deck
    # ...and every other project and file left open keeps its tab
    assert "return n!==pb&&mine.indexOf(n)<0&&!binderHas(pb,n);}));" in deck
    assert "projAssetTabs(top,true)" in deck and "projAssetTabs(side,false)" in deck
    assert "function shtProjFiles(){" in deck
    # a project opens with nothing open, on File control
    # (tests/test_a_project_opens_on_file_control.py)
    assert "projOpenBare(nm);" in deck
    # pictures from the project, tied to their file
    assert "if(link&&link.pf) img.pf=link.pf;" in deck
    # citations read the project's .bib files; new ones are written there
    assert "return (typeof bibAll==='function')?bibAll():bibOf();" in deck
    assert "t.put.forEach(function(p){citeKeep(p[0],p[1]);});" in deck
    # Move into project, beside Copy into project
    assert "partBtn('folder','Move into project'" in deck
    assert "projMoveIn(nm,x[0],x[1])" in deck
    page = (ASSETS / "html" / "page.html").read_text(encoding="utf-8")
    for i in ("pjt-new", "pjt-folder", "pjt-upload", "pjt-add", "pjt-home",
              "pjt-settings", "pjt-find", "pjt-list", "pjt-file"):
        assert f'id="{i}"' in page
    html = (ASSETS / "html" / "deck.html").read_text(encoding="utf-8")
    assert 'id="et-pimage"' in html and "Project image" in html
    for k in ("upload", "download", "trash", "quote"):
        assert k in branding._ICON_PATHS


def test_the_word_is_project():
    """No sentence on screen says binder; it says project. The record's
    kind stays 'binder' so every saved file still opens."""
    import re
    lit = re.compile(r"'(?:[^'\\\n]|\\.)*'")
    js = "\n".join(p.read_text(encoding="utf-8")
                   for p in (ASSETS / "js").rglob("*.js"))
    js = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    said = [m for m in lit.findall(js)
            if re.search(r"\bbinders?\b", m, re.I) and " " in m]
    assert not said, said[:5]
    for name in ("page.html", "deck.html", "help.html"):
        text = (ASSETS / "html" / name).read_text(encoding="utf-8")
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        text = re.sub(r'(?:id|class|data-[a-z-]+|for|aria-controls)="[^"]*"',
                      "", text)
        assert not re.search(r"\bbinders?\b", text, re.I), name
    assert "kind:'binder'" in _deck()
