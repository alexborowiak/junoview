"""Undo on File control takes back its own step and nothing else.

A step keeps the files as they were before it. Put back whole, they would
take with them a picture added, an album made or a slide written since. So
folderUndoPart takes one step back out of a file as it is now, and
folderUndoPuts does so for every file of a step.
Both run here under the JS engine; the same undos are pressed in Chromium
in test_undo_on_file_control_in_a_browser.py.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _run(fns, body):
    from test_collections import _node
    deck = assets.deck_js()
    return _node("\n".join(lift_fn(deck, f) for f in fns) + "\n" + body)


def _part(was, did, now):
    return _run(("folderUndoPart",), "console.log(JSON.stringify("
                f"folderUndoPart({json.dumps(was)},{json.dumps(did)},"
                f"{json.dumps(now)})));")


PUTS = ("projParent", "projBase", "projExt", "projJoin", "projFreePath",
        "folderRecNames", "folderUndoPart", "folderUndoPuts")


def _puts(snaps, did, now, files=()):
    """what undoing a step writes; `files` are other names in use"""
    given = json.dumps([dict.fromkeys(files, "{}"), now, snaps, did])
    return _run(PUTS, f"var G={given};" + r"""
      var HAVE=G[0],now=G[1],u={snaps:G[2],did:G[3]};
      function folderSnap(n){return HAVE[n]||now[n]||'';}
      function isBinderPres(d){return d.kind==='binder';}
      function txt(o){Object.keys(o).forEach(function(k){
        o[k]=o[k]?JSON.stringify(o[k]):'';});return o;}
      txt(now);txt(u.snaps);txt(u.did);
      console.log(JSON.stringify(folderUndoPuts(u,now)));""")


def _rec(files=(), members=(), **more):
    return dict({"name": "Thesis", "kind": "binder", "slides": [],
                 "members": [{"deck": m, "own": 1} for m in members],
                 "files": [{"id": i, "path": p} for i, p in files]}, **more)


def _talk(name, *slides):
    return {"name": name, "slides": [
        {"sid": s, "annots": [{"oid": s + "1", "text": t}]}
        for s, t in slides]}


def _said(deck):
    return [(s["sid"], s["annots"][0]["text"]) for s in deck["slides"]]


def test_nothing_done_since_puts_the_file_back_as_it_was():
    was = _rec([("a", "ice.png"), ("b", "sea.png")], dirs=["figs"])
    did = _rec([("b", "sea.png")], dirs=["figs"])
    assert _part(was, did, did) == was


def test_what_was_added_after_a_delete_stays():
    was = _rec([("a", "ice.png"), ("b", "sea.png")])
    did = _rec([("b", "sea.png")])
    now = _rec([("b", "sea.png"), ("c", "sun.png")],
               albums=[{"id": "p", "name": "Field", "pics": ["c"]}])
    got = _part(was, did, now)
    assert [f["path"] for f in got["files"]] == \
        ["ice.png", "sea.png", "sun.png"]
    assert got["albums"] == now["albums"]


def test_a_part_changed_by_the_step_and_since_stays_as_it_is():
    was = _rec([("a", "ice.png")])
    did = _rec([("a", "figs/ice.png")], dirs=["figs"])
    now = _rec([("a", "figs/floe.png")], dirs=["figs", "maps"])
    got = _part(was, did, now)
    assert got["files"][0]["path"] == "figs/floe.png"
    assert got["dirs"] == ["maps"]


def test_words_written_since_stay_when_a_move_is_undone():
    was = _rec([("n", "notes.txt")])
    did = _rec([("n", "old/notes.txt")])
    now = _rec([("n", "old/notes.txt")])
    was["files"][0]["text"] = did["files"][0]["text"] = "one"
    now["files"][0]["text"] = "one two"
    got = _part(was, did, now)["files"][0]
    assert (got["path"], got["text"]) == ("notes.txt", "one two")


def test_an_order_goes_back_round_what_was_added_since():
    assert _part(["a", "b", "c"], ["c", "a", "b"], ["c", "a", "new", "b"]) \
        == ["a", "b", "new", "c"]


def test_the_slides_of_a_move_go_back_with_what_was_done_to_them():
    snaps = {"A": _talk("A", ("s1", "one"), ("s2", "two")),
             "B": _talk("B", ("t1", "tee"))}
    did = {"A": _talk("A", ("s1", "one")),
           "B": _talk("B", ("t1", "tee"), ("s2", "two"))}
    now = {"A": _talk("A", ("s1", "one"), ("s9", "new here")),
           "B": _talk("B", ("t1", "tee, longer"), ("s2", "two, longer"))}
    got = _puts(snaps, did, now)
    assert _said(got["A"]) == [("s1", "one"), ("s2", "two, longer"),
                               ("s9", "new here")]
    assert _said(got["B"]) == [("t1", "tee, longer")]


def test_a_copied_slide_worked_on_since_is_not_taken_away():
    snaps = {"B": _talk("B", ("t1", "tee"))}
    did = {"B": _talk("B", ("t1", "tee"), ("c1", "copy"), ("c2", "copy"))}
    now = {"B": _talk("B", ("t1", "tee"), ("c1", "copy"), ("c2", "mine"))}
    assert _said(_puts(snaps, did, now)["B"]) == \
        [("t1", "tee"), ("c2", "mine")]


def test_a_deleted_file_comes_back_beside_a_newer_one_of_its_name():
    old, new = _talk("Thesis - Plan", ("s1", "old")), \
        _talk("Thesis - Plan", ("s2", "new"))
    rec = _rec(members=["Thesis - Plan"], at="Thesis - Plan")
    snaps = {"Thesis": rec, "Thesis - Plan": old}
    did = {"Thesis": _rec(at=""), "Thesis - Plan": ""}
    now = {"Thesis": _rec(members=["Thesis - Plan"], at="Thesis - Plan"),
           "Thesis - Plan": new}
    got = _puts(snaps, did, now, files=["Thesis - Plan 2"])
    assert sorted(got) == ["Thesis", "Thesis - Plan 3"]
    assert _said(got["Thesis - Plan 3"]) == [("s1", "old")]
    assert got["Thesis - Plan 3"]["name"] == "Thesis - Plan 3"
    assert sorted(m["deck"] for m in got["Thesis"]["members"]) == \
        ["Thesis - Plan", "Thesis - Plan 3"]


def test_a_deleted_picture_comes_back_beside_a_newer_one_at_its_path():
    snaps = {"Thesis": _rec([("a", "figs/ice.png")], dirs=["figs"])}
    did = {"Thesis": _rec([], dirs=["figs"])}
    now = {"Thesis": _rec([("b", "figs/ice.png")], dirs=["figs"])}
    got = _puts(snaps, did, now)["Thesis"]["files"]
    assert {f["id"]: f["path"] for f in got} == \
        {"a": "figs/ice 2.png", "b": "figs/ice.png"}


def test_a_file_gone_since_stays_gone():
    snaps = {"A": _talk("A", ("s1", "one"), ("s2", "two")),
             "B": _talk("B", ("t1", "tee"))}
    did = {"A": _talk("A", ("s1", "one")),
           "B": _talk("B", ("t1", "tee"), ("s2", "two"))}
    got = _puts(snaps, did, {"A": did["A"], "B": ""})
    assert list(got) == ["A"]
    assert _said(got["A"]) == [("s1", "one"), ("s2", "two")]


def test_the_local_apps_own_copies_go_back_with_the_files():
    """junoview_project.json has a copy of each file, which a step changes
    too: after an undo no slide is in two files there."""
    a, b = _talk("A", ("s1", "one"), ("s2", "two")), _talk("B", ("t1", "tee"))
    a2, b2 = _talk("A", ("s1", "one")), \
        _talk("B", ("t1", "tee"), ("s2", "two"))
    given = json.dumps([a, b, a2, b2])
    got = _run(PUTS + ("folderUndoPush", "folderUndoKeep", "folderUndoDid",
                       "folderSnap", "folderUndo", "savedDeck",
                       "projectKeepNew"), f"var G={given};" + r"""
      var APP={mode:'app'},pres={name:'C'},DR={},saves=0,
        folderUndos=[],folderRedos=[],folderUndoHold=false,
        deep=function(x){return JSON.parse(JSON.stringify(x));},
        projectPres=[G[0],G[1]];
      function put(l){projectPres=deep(l);
        l.forEach(function(d){DR[d.name]=JSON.stringify(d);});}
      function draftGet(n){return DR[n]||null;}
      function draftSet(n,j){DR[n]=j;return true;}
      function loadDraft(n){return DR[n]?JSON.parse(DR[n]):null;}
      function savedByName(){return null;}
      function normPres(d){return d;}
      function isBinderPres(d){return d.kind==='binder';}
      function binderOwnOf(){return '';}
      function updateUndoBtns(){} function folderSids(){}
      function folderOweDeck(){} function scheduleAutosave(){saves++;}
      put([G[0],G[1]]);
      folderUndoPush('Move',['A','B']);
      put([G[2],G[3]]);
      setTimeout(function(){
        folderUndo();
        console.log(JSON.stringify([projectPres,saves>0]));},0);""")
    assert [_said(d) for d in got[0]] == [_said(a), _said(b)]
    assert got[1] is True


def test_a_rename_is_followed_by_the_steps_kept_before_it():
    """...and a newer file that took a deleted file's name, renamed, is not
    the deleted one."""
    got = _run(("folderRecNames", "folderUndoNames"), r"""
      var J=JSON.stringify,folderRedos=[];
      function folderIsOne(n){return n==='Paper';}
      function rec(n){return J({name:n,members:[{deck:n+' - Plan'}],
        at:n+' - Plan',shows:[{id:'q',runs:[{deck:n+' - Plan'}]}]});}
      var folderUndos=[
        {snaps:{Thesis:rec('Thesis'),'Thesis - Plan':J({name:'Thesis - Plan'})},
         did:{Thesis:rec('Thesis'),'Thesis - Plan':''}},
        {label:'Rename',names:['Thesis - B','Thesis - A']}];
      folderUndoNames('Thesis - Plan','Thesis - Other');
      var a=J(folderUndos[0].snaps);
      folderUndoNames('Thesis','Paper');
      console.log(J([a,folderUndos]));""")
    assert "Other" not in got[0]
    step, ren = got[1]
    assert sorted(step["snaps"]) == ["Paper", "Paper - Plan"]
    rec = json.loads(step["snaps"]["Paper"])
    assert rec["name"] == "Paper" and rec["at"] == "Paper - Plan"
    assert rec["members"] == [{"deck": "Paper - Plan"}]
    assert rec["shows"][0]["runs"] == [{"deck": "Paper - Plan"}]
    assert step["did"]["Paper - Plan"] == ""
    assert ren["names"] == ["Paper - B", "Paper - A"]
