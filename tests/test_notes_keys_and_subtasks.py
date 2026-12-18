"""A note's key, its sub-tasks and their progress.

A task is numbered as Jira's are (TASK-12, by page), with its checklist's
progress on its card ("3 of 5"), sub-tasks as linked task notes listed under
it with their status, and a parent field.

The pure pieces run under the JS engine: the numbering (and Python's, which
the project file goes through), a note being written keeping its number, the
key, a type's Parent and Status, a note's sub-tasks and which are done.
tests/test_notes_keys_and_subtasks_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook.notes_page import note_cards

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

PURE = ("jnColors", "jnColor", "jnIdOk", "jnId", "jnDueOk", "jnLabelOf",
        "jnNorm", "jnItemH", "jnAliasesOf", "jnLinkAttrs", "jnNormCards",
        "jnNumber", "jnBoardNorm", "jnViewsNorm", "jnViewKinds", "jnDayMs",
        "jnTblLayNorm", "jnTblNorm", "jnThWords",
        "jnPropsNorm", "jnPropDefsNorm", "jnTypeNorm", "jnTypesNorm",
        "jnTypeIcons", "jnPropKinds", "jnTypesStart", "jnTypesFrom", "jnOp",
        "jnKeyOf", "jnParentField", "jnStatusField", "jnSubsOf", "jnSubDone",
        "jnWords", "jnName", "jnHasLink", "jnMatch")


def _run(body: str):
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join(lift_fn(js, f) for f in PURE)
    return _node("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
                 "function jnFind(){return null;}\n"
                 "function jnTypesOf(){return jnTypesFrom(null);}\n"
                 "function jnTypeOf(p,id){return jnTypesOf(p).filter("
                 "function(t){return t.id===id;})[0]||null;}\n"
                 + src + "\n" + body)


CARDS = [
    {"id": "a", "title": "A", "type": "task", "num": 3},
    {"id": "b", "title": "B", "type": "task"},
    {"id": "c", "title": "C", "type": "task", "num": 3},       # a copy
    {"id": "d", "title": "D", "num": 7},                        # no type
    {"id": "e", "title": "E", "type": "meeting", "num": 2.6},
    {"id": "f", "title": "F", "type": "task", "num": True},
    {"id": "g", "title": "G", "type": "meeting"},
]


@needs_js
def test_notes_are_numbered_by_type_as_python_numbers_them():
    out = _run("var o={};jnNormCards({cards:" + json.dumps(CARDS) + "},o);"
               "console.log(JSON.stringify(o.cards.map(function(n){"
               "return [n.id,n.num||null];})));")
    # a number kept; the next free for none, for a copy's twin and for a
    # number that is not one; none for a note of no type; by type
    assert out == [["a", 3], ["b", 4], ["c", 5], ["d", None], ["e", 2],
                   ["f", 6], ["g", 3]]
    cards, _ = note_cards({"cards": CARDS})
    assert [[n["id"], n.get("num")] for n in cards] == out


@needs_js
def test_a_note_keeps_its_number_and_has_a_key():
    out = _run("""
var d={cards:[{id:'a',title:'A',type:'task',num:1,made:1,at:1}]};
var r=[jnOp(d,{k:'put',note:{id:'b',title:'B',type:'task',made:1,at:1}})];
var b1=d.cards.filter(function(n){return n.id==='b';})[0].num;
/* the note being written comes back without its number: it keeps it */
r.push(jnOp(d,{k:'put',note:{id:'b',title:'B2',type:'task',made:1,at:1}}));
var b2=d.cards.filter(function(n){return n.id==='b';})[0].num;
/* its type taken off: no number; given again: the next */
r.push(jnOp(d,{k:'set',ids:['b'],f:{type:null}}));
var b3=d.cards.filter(function(n){return n.id==='b';})[0].num||null;
r.push(jnOp(d,{k:'set',ids:['b'],f:{type:'task'}}));
var b4=d.cards.filter(function(n){return n.id==='b';})[0].num;
var t=jnTypeOf('P','task');
var subs=[{id:'s1',type:'task',props:{parent:'a',status:'Done'}},
  {id:'s2',type:'task',props:{parent:'a',status:'To do'}},
  {id:'s3',type:'task',props:{parent:'a'},bin:5},
  {id:'s4',type:'meeting',props:{parent:'a'}},
  {id:'a',type:'task',num:12}];
console.log(JSON.stringify({r:r,nums:[b1,b2,b3,b4],
  key:[jnKeyOf({type:'task',num:12},'P'),jnKeyOf({type:'task'},'P'),
       jnKeyOf({num:3},'P'),jnKeyOf({type:'gone',num:2},'P')],
  parent:jnParentField(t).id,status:jnStatusField(t).id,
  none:[jnParentField(jnTypeOf('P','book')),jnStatusField(jnTypeOf('P','book'))],
  subs:jnSubsOf(subs[4],'P',subs).map(function(n){return n.id;}),
  done:subs.slice(0,2).map(function(n){return jnSubDone(n,t);}),
  found:[jnMatch({title:'x',type:'task',num:12},'TASK-12'),
         jnMatch({title:'x',type:'task',num:12},'task-13')]}));
""")
    assert out["r"] == [True, True, True, True]
    assert out["nums"] == [2, 2, None, 2]
    assert out["key"] == ["TASK-12", "", "", "GONE-2"]
    assert out["parent"] == "parent" and out["status"] == "status"
    assert out["none"] == [None, None]
    # a task's sub-tasks: its type's notes whose Parent it is, not binned
    assert out["subs"] == ["s1", "s2"]
    assert out["done"] == [True, False]
    assert out["found"] == [True, False]


def test_keys_and_subtasks_are_wired():
    deck = assets.deck_js()
    card = lift_fn(deck, "jnCard")
    assert "jnCardKey(chips,page,n);" in card
    types = lift_fn(deck, "jnEdTypes")
    assert "if(t) jnEdSubs(box,x,t,n,draw);" in types
    assert "var kept=jnFind(n.id,page),key=jnKeyOf(kept?kept.note:n,page);" in types
    op = lift_fn(deck, "jnOp")
    assert "jnNumber(d.cards);" in op
    assert ("if(i<d.cards.length&&!n.num&&d.cards[i].num&&d.cards[i].type===n.type)"
            in op)


@needs_js
def test_a_saved_note_says_its_type_key_and_fields():
    """Design pass 21: Text and Markdown say what a card says -- the type and
    key, a daily note's day, the fields that say something."""
    from test_collections import _node
    js = assets.deck_js()
    fns = PURE + ("jnFieldWords", "jnTxt", "jnPropSay", "jnDayMs", "jnDayTitle",
                  "jnMonthName", "jnDueStr", "jnPad")
    src = "\n".join(lift_fn(js, f) for f in fns)
    out = _node("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
                "function jnFind(){return null;}\n"
                "function jnTypesOf(){return jnTypesFrom(null);}\n"
                "function jnTypeOf(p,id){return jnTypesOf(p).filter("
                "function(t){return t.id===id;})[0]||null;}\n"
                "function jnWords(n){return n.text||'';}\n" + src + """
var task={id:'a',title:'Draft methods',text:'Words.',type:'task',num:2,
  props:{status:'In progress',priority:'High'}};
var day={id:'d',title:'',text:'Wrote it.',day:'2026-11-27'};
var own={id:'o',title:'Mood',text:'',fields:[{id:'m',name:'Mood',k:'text'}],
  props:{m:'Good'}};
console.log(JSON.stringify([jnFieldWords(task,'P'),jnTxt(task,'P'),
  jnFieldWords(day,'P')[0],jnTxt(own,'P'),jnFieldWords({id:'x',text:'a'},'P')]));""")
    assert out[0] == ["Task TASK-2", [["Status", "In progress"],
                                      ["Priority", "High"]]]
    assert out[1] == ("Draft methods\nTask TASK-2\nStatus: In progress\n"
                      "Priority: High\nWords.")
    assert out[2] == "Friday 27 November 2026"
    assert out[3] == "Mood\nMood: Good\n"
    assert out[4] == ["", []]
