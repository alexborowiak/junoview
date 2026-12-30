"""A project's file, opened where the project may already be.

The file holds the project's presentations and, last, its record. When the
project here is no different, the file is that project and nothing is
asked. When they differ the person says which: the file's takes the place
of the one here, or opens beside it with files and pictures of its own.

The functions are run as they are, over a small store of saved files. What
a person sees is in test_a_projects_file_opened_again_in_a_browser.py.
"""

from __future__ import annotations

import json

import pytest

import helpers_js as H
from junoview.assets import deck_js

SRC = deck_js()

pytestmark = pytest.mark.skipif(
    H.js_engine() is None, reason="needs node or VS Code on PATH")

# `here` is what this browser holds, by name; `blobs` its pictures, by id;
# `list` what the opened file holds.
WORLD = """
var here=%s,blobs=%s,list=%s,taken=0,dirty=[],pres=null;
function deep(o){return JSON.parse(JSON.stringify(o));}
function draftGet(n){return here[n]?JSON.stringify(here[n]):null;}
function draftUnread(n){return n==='Not read yet';}
function savedByName(n){return here[n]||null;}
function draftNames(){return Object.keys(here);}
function savedNameList(){return [];}
function isBinderPres(p){return !!p&&p.kind==='binder';}
function folderIsOne(n){return isBinderPres(here[n]);}
function binderRec(n){return folderIsOne(n)?binderNorm(here[n]):null;}
function presFacts(n){
  var d=here[n];
  return d?{kind:d.kind||'',own:(d.members||[]).filter(function(m){
    return m.own;}).map(function(m){return m.deck;})}:null;}
function projNewId(){return 'new'+(++taken);}
function projPathNorm(p){return typeof p==='string'?p:'';}
function projDirsNorm(d){return Array.isArray(d)?d:[];}
function projFilesNorm(f){return Array.isArray(f)?deep(f):[];}
function folderShowsNorm(s){return deep(s);}
function projBlobGet(id){return Promise.resolve(blobs[id]);}
function projBlobPut(id,d){blobs[id]=d;return Promise.resolve();}
function projSrcHandle(){return Promise.resolve(null);}
function projSrcHandlePut(){return Promise.resolve();}
function projDirty(bn,id){dirty.push(bn+' '+id);}
function evrHere(n){return here[n]||null;}
/* what a presentation says is all that tells two of them apart here */
function normPres(p){
  return isBinderPres(p)?binderNorm(p)
    :{name:p.name,slides:deep(p.slides)};}
function sameDeck(h,np){
  if(np.kind==='binder')
    return h.kind==='binder'&&binderSig(h)===binderSig(np);
  return h.kind!=='binder'
    &&JSON.stringify(h.slides)===JSON.stringify(np.slides);}
var PN_TABS_MAX=20;
"""
FUNCTIONS = [
    "binderNorm", "pnNorm", "albNorm", "binderSig", "binderMemberHere",
    "binderFreeName", "binderOwnOf", "projEachImage", "folderNamesAs",
    "folderRecIds", "folderIdClash", "binderInFile", "projDirtyBy",
    "binderFileAs"]


def _run(here: dict, js: str, blobs: dict | None = None,
         file: list | None = None) -> object:
    world = WORLD % tuple(map(json.dumps, (here, blobs or {}, file or [])))
    return H.run_json(
        world + "\n".join(H.lift_fn(SRC, f) for f in FUNCTIONS) + "\n" + js)


def _deck(name: str, says: str, pic: str = "") -> dict:
    items: list = [{"k": "note", "text": says}]
    if pic:
        items.append({"k": "image", "src": "data:image/png;base64,AA",
                      "pf": pic})
    return {"name": name, "slides": [{"items": items}]}


def _project(name: str = "Trip", plan: str = "Plan", **more: object) -> dict:
    """A project of two presentations and one picture, by name."""
    rec = {
        "name": name, "kind": "binder", "slides": [], "at": f"{name} - Plan",
        "members": [{"deck": f"{name} - Plan", "own": 1},
                    {"deck": "Sums", "own": 1}],
        "dirs": ["images"],
        "files": [{"id": "map", "path": "images/map.png", "size": 9}],
        "pnotes": {"f:map": [{"id": "n", "name": "Notes", "text": "Dark"}]},
        "albums": [{"id": "al", "name": "Best", "pics": ["map"]}],
        "shows": [{"name": "Short", "runs": [{"deck": "Sums"}]}]}
    rec.update(more)
    return {f"{name} - Plan": _deck(f"{name} - Plan", plan, "map"),
            "Sums": _deck("Sums", "Sums"), name: rec}


def _file(project: dict) -> list:
    """What the project's file holds: its presentations, then its record,
    with the pictures' bytes."""
    out = json.loads(json.dumps(list(project.values())))
    for f in out[-1]["files"]:
        f["data"] = "data:image/png;base64,AA"
    return out


def _found(here: dict, file: list) -> object:
    return _run(here, """
      var pj=binderInFile(list);
      if(pj){delete pj.rec;pj.here=!!pj.here;pj.differ.sort();}
      console.log(JSON.stringify(pj));""", file=file)


# -- what of the project here the file has otherwise --------------------------
def test_the_same_project_is_no_question():
    trip = _project()
    assert _found(trip, _file(trip)) == {
        "nm": "Trip", "here": True, "differ": [], "fresh": False}


def test_a_project_that_is_not_here_is_new():
    assert _found({}, _file(_project())) == {
        "nm": "Trip", "here": False, "differ": [], "fresh": True}


def test_one_changed_presentation_is_said_with_its_project():
    got = _found(_project(), _file(_project(plan="Plan, newer")))
    assert got["differ"] == ["Trip", "Trip - Plan"]
    assert got["fresh"] is False


@pytest.mark.parametrize("change", [
    {"dirs": ["images", "data"]},
    {"members": [{"deck": "Trip - Plan", "own": 1}]},
    {"files": [{"id": "map", "path": "images/map.png", "size": 10}]},
    {"pnotes": {"f:map": [{"id": "n", "name": "Notes", "text": "Light"}]}},
    {"albums": [{"id": "al", "name": "Best", "pics": []}]},
    {"shows": []},
], ids=lambda c: next(iter(c)))
def test_a_change_to_the_project_itself(change):
    got = _found(_project(), _file(_project(**change)))
    assert got["differ"] == ["Trip"]


def test_a_file_of_another_name_is_not_the_projects():
    """The file's project holds "Sums" and the one here does not: "Sums"
    here is something else, and is never one of what gives way."""
    here = _project(members=[{"deck": "Trip - Plan", "own": 1}])
    here["Sums"] = _deck("Sums", "Not the project's")
    assert _found(here, _file(_project()))["differ"] == ["Trip"]


def test_a_presentation_of_the_projects_name_is_no_project():
    got = _found({"Trip": _deck("Trip", "A talk")}, _file(_project()))
    assert got["here"] is False and got["differ"] == []


def test_a_file_of_several_projects_is_none_of_them():
    two = _file(_project()) + _file(_project("Tour"))
    assert _found({}, two) is None
    assert _found({}, [_deck("Talk", "One")]) is None
    # a project kept in a project comes with it
    inner = _file(_project("Tour"))
    outer = _file(_project(members=[{"deck": "Trip - Plan", "own": 1},
                                    {"deck": "Tour", "own": 1}]))
    assert _found({}, inner + outer)["nm"] == "Trip"


# -- the names and the pictures it comes in with ------------------------------
def _taken(here: dict, file: list, swap: bool = False,
           blobs: dict | None = None) -> dict:
    """The names given, and the file's record and pictures after it."""
    got = _run(here, f"var swap={json.dumps(swap)};" + """
      var pj=binderInFile(list),names=binderFileAs(pj,list,swap),pics=[];
      list.forEach(function(p){projEachImage(p,function(a){
        pics.push(a.pf);});});
      setTimeout(function(){console.log(JSON.stringify({names:names,
        rec:list[list.length-1],pics:pics,blobs:blobs,dirty:dirty}));},0);
      """, blobs, file)
    assert isinstance(got, dict)
    return got


def test_a_new_project_comes_in_as_it_is():
    got = _taken({}, _file(_project()))
    assert got["names"] == {
        "Trip": "Trip", "Trip - Plan": "Trip - Plan", "Sums": "Sums"}
    assert got["pics"] == ["map"] and got["dirty"] == []


def test_the_same_project_is_the_one_here():
    trip = _project()
    got = _taken(trip, _file(trip))
    assert got["names"] == {
        "Trip": "Trip", "Trip - Plan": "Trip - Plan", "Sums": "Sums"}
    assert got["pics"] == ["map"]


def test_beside_it_everything_is_its_own():
    got = _taken(_project(), _file(_project(plan="Plan, newer")))
    assert got["names"] == {"Trip": "Trip 2", "Trip - Plan": "Trip 2 - Plan",
                            "Sums": "Sums 2"}
    # its picture, with what is written about it and its place in the album
    rec = got["rec"]
    new = rec["files"][0]["id"]
    assert new != "map" and got["pics"] == [new]
    assert list(rec["pnotes"]) == ["f:" + new]
    assert rec["albums"][0]["pics"] == [new]


def test_a_file_the_same_as_a_project_here_has_is_never_shared():
    """"Sums" is as it is here, and is the project's here: two projects with
    one file for their own would lose it together."""
    got = _taken(_project(), _file(_project(plan="Plan, newer")))
    assert got["names"]["Sums"] == "Sums 2"
    # one that no project has is that file
    loose = {"Sums": _deck("Sums", "Sums")}
    assert _taken(loose, _file(_project()))["names"]["Sums"] == "Sums"
    # and one of that name that says something else is left alone
    other = {"Sums": _deck("Sums", "Not the project's")}
    assert _taken(other, _file(_project()))["names"]["Sums"] == "Sums 2"


def test_in_its_place_the_names_stay():
    got = _taken(_project(), _file(_project(plan="Plan, newer")), swap=True)
    assert got["names"] == {
        "Trip": "Trip", "Trip - Plan": "Trip - Plan", "Sums": "Sums"}


def test_in_its_place_what_only_the_record_here_says_stays():
    here = _project(folder="Work", members=[
        {"deck": "Trip - Plan", "own": 1, "src": "Plan"}, {"deck": "Sums"}])
    rec = _taken(here, _file(_project(plan="Plan, newer")), swap=True)["rec"]
    assert rec["folder"] == "Work"
    assert rec["members"] == [
        {"deck": "Trip - Plan", "own": 1, "src": "Plan"}, {"deck": "Sums"}]


def test_a_picture_that_is_not_the_one_here_gets_a_new_id():
    """The one here is still there for Undo, and a project kept on disk is
    told to write the new one."""
    newer = _project(files=[{"id": "map", "path": "images/map.png",
                             "size": 10}])
    got = _taken(_project(), _file(newer), swap=True,
                 blobs={"map": "the one here"})
    new = got["rec"]["files"][0]["id"]
    assert new != "map" and got["pics"] == [new]
    assert got["dirty"] == ["Trip " + new]
    assert got["blobs"] == {"map": "the one here"}
    # the very same picture keeps its id
    got = _taken(_project(), _file(_project(plan="Plan, newer")), swap=True)
    assert got["rec"]["files"][0]["id"] == "map" and got["dirty"] == []


def test_in_its_place_another_files_name_is_not_taken():
    here = _project(members=[{"deck": "Trip - Plan", "own": 1}])
    here["Sums"] = _deck("Sums", "Not the project's")
    got = _taken(here, _file(_project()), swap=True)
    assert got["names"]["Sums"] == "Sums 2"


# -- the helpers -------------------------------------------------------------
def test_two_files_never_land_on_one_name():
    got = _run({"Trip 2 - Day": _deck("Trip 2 - Day", "Here first")}, """
      console.log(JSON.stringify([
        folderNamesAs('Trip','Trip 2',
          ['Trip - Plan','Trip 2 - Plan','Notes','Trip - Day']),
        /* one that is the project's here keeps its name, whatever comes
           before it in the list */
        folderNamesAs('Trip','Tour',['Trip - Plan','Tour - Plan'],
          function(n){return n==='Tour - Plan';}),
        /* the project's own name, and one not read yet */
        folderNamesAs('Trip','Tour',['Tour','Not read yet'])]));""")
    assert got == [
        {"Trip - Plan": "Trip 2 - Plan", "Trip 2 - Plan": "Trip 2 - Plan 2",
         "Notes": "Notes", "Trip - Day": "Trip 2 - Day 2"},
        {"Tour - Plan": "Tour - Plan", "Trip - Plan": "Tour - Plan 2"},
        {"Tour": "Tour 2", "Not read yet": "Not read yet 2"}]


def test_new_ids_reach_all_a_record_says_of_a_picture():
    got = _run({}, """
      var rec={files:[{id:'a',path:'a.png'},{id:'b',path:'b.png'}],
        albums:[{id:'al',name:'Best',pics:['b','a']}],
        pnotes:{'f:a':['about a'],'f:b':['about b'],'s:1c':['a figure']}};
      folderRecIds(rec,{a:'z'});
      var bare={};folderRecIds(bare,{a:'z'});
      console.log(JSON.stringify([rec,bare]));""")
    assert got == [
        {"files": [{"id": "z", "path": "a.png"},
                   {"id": "b", "path": "b.png"}],
         "albums": [{"id": "al", "name": "Best", "pics": ["b", "z"]}],
         "pnotes": {"f:z": ["about a"], "f:b": ["about b"],
                    "s:1c": ["a figure"]}},
        {"files": [], "albums": [], "pnotes": {}}]


def test_a_picture_another_project_has_gets_a_new_id():
    """The bytes come from the file when it brings them; else a copy of the
    ones here is made, or the new id would name nothing."""
    got = _run(_project(), """
      var out=folderIdClash('Tour',[{id:'map'},{id:'sky'}]),
        own=folderIdClash('Trip',[{id:'map'}]),
        both=folderIdClash('Tour',[{id:'map',data:'theirs'},{id:'sky'}],
          {sky:1});
      setTimeout(function(){console.log(JSON.stringify(
        [out,own,both,blobs]));},0);""", {"map": "MAP", "sky": "SKY"})
    out, own, both, blobs = got
    assert list(out) == ["map"] and own == {}
    assert sorted(both) == ["map", "sky"]
    assert blobs[out["map"]] == "MAP" and blobs[both["sky"]] == "SKY"
    assert both["map"] not in blobs
