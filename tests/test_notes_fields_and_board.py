"""A note's own fields, a note collapsed to its heading, and the board.

- A note may have fields of its own (`fields`, checked as a type's are)
  besides its type's; a note with a field is not empty; and Python, which
  the project file goes through, keeps the same.
- `fold` keeps a note to its heading on a board.
- Board: the notes in columns by a field with choices, a colour or a type;
  what a note dropped in a column is changed to; what a new note in one
  starts with; rows (swimlanes) by another field. The starting Task type is
  a board's.
- A column's own settings, kept on the page (`nboard`) as Python keeps it:
  its limit, fold, order and the old notes put away; the change that sets
  one; the orders a column offers and what each does.

The pure pieces run under the JS engine; the wiring is pinned as text, and
tests/test_notes_home_and_board_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook.notes_page import note_board, note_cards
from junoview.notebook.presentations import as_presentations

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

PURE = ("jnColors", "jnColor", "jnIdOk", "jnId", "jnDueOk", "jnLabelOf",
        "jnNorm", "jnItemH", "jnAliasesOf",
        "jnLinkAttrs", "jnNormCards", "jnNumber", "jnBoardNorm",
        "jnViewsNorm", "jnViewKinds",
        "jnTblLayNorm", "jnTblNorm", "jnThWords",
        "jnDayMs", "jnPropsNorm", "jnPropDefsNorm", "jnTypeNorm",
        "jnTypesNorm", "jnTypeIcons", "jnPropKinds", "jnTypesStart",
        "jnTypesFrom", "jnEmpty", "jnKbChoices", "jnKbBy", "jnKbCols",
        "jnKbSetOp", "jnKbSeed", "jnKbRowFields", "jnKbRowBy", "jnKbRows",
        "jnName", "jnOp", "jnKbOrders", "jnKbSort", "jnKbOld")


def _run(body: str):
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join(lift_fn(js, f) for f in PURE)
    return _node("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
                 "function jnFind(){return null;}\n"
                 "function jnTypesOf(){return jnTypesFrom(null);}\n"
                 + src + "\n" + body)


FIELDS = [{"id": "mood", "name": " Mood ", "k": "choice",
           "opts": ["Good", "Good", "Bad"]},
          {"id": "mood", "name": "Twice", "k": "text"},
          {"id": "who", "name": "Who", "k": "links"},
          {"id": "bad id!", "name": "No", "k": "text"},
          {"id": "n", "name": "", "k": "odd"}]


@needs_js
def test_a_notes_own_fields_and_fold_are_kept_as_python_keeps_them():
    note = {"id": "a", "title": "", "text": "", "fields": FIELDS,
            "props": {"mood": "Good"}, "fold": True, "made": 5, "at": 5}
    bare = {"id": "b", "title": "", "text": "", "fields": "no", "made": 5,
            "at": 5}
    out = _run("var o={};jnNormCards({cards:" + json.dumps([note, bare])
               + "},o);console.log(JSON.stringify({o:o,"
               "empty:[jnEmpty({fields:[{id:'x',name:'X',k:'text'}]}),"
               "jnEmpty({})]}));")
    a, b = out["o"]["cards"]
    assert a["fields"] == [
        {"id": "mood", "name": "Mood", "k": "choice", "opts": ["Good", "Bad"]},
        {"id": "who", "name": "Who", "k": "link", "many": 1},
        {"id": "n", "name": "Property", "k": "text"}]
    assert a["fold"] == 1 and "fields" not in b and "fold" not in b
    # a note with a field added and nothing else is kept
    assert out["empty"] == [False, True]
    cards, _ = note_cards({"cards": [note, bare]})
    assert cards == out["o"]["cards"]


@needs_js
def test_the_boards_columns():
    notes = [
        {"id": "t1", "type": "task", "props": {"status": "To do"}},
        {"id": "t2", "type": "task", "props": {"status": "Done"}, "pin": 1},
        {"id": "t3", "type": "task", "props": {"status": "Done"}},
        {"id": "t4", "type": "task", "props": {"status": "Old"}},
        {"id": "t5", "type": "task"},
        {"id": "p1", "type": "project", "props": {"status": "Paused"}},
        {"id": "n1", "color": "red"},
        {"id": "n2"},
    ]
    items = json.dumps([{"page": "P", "note": n} for n in notes])
    out = _run(f"""
var items={items};
function cols(by){{return jnKbCols(by,'P',items).map(function(c){{
  return [c.v,c.words,c.items.map(function(x){{return x.note.id;}})];}});}}
var task=jnKbBy('f:task:status','P',items,'');
var none=jnKbBy('','P',items,'');
var shown=jnKbBy('','P',items,'project');
var gone=jnKbBy('f:recipe:x','P',items,'');
var empty=jnKbBy('','P',[],'');
var other=jnKbBy('f:task:status','P',items,'project');
console.log(JSON.stringify({{
  choices:jnKbChoices('P').map(function(c){{return c.key;}}),
  task:[task.key,task.type.id,task.prop.id],none:none.key,shown:shown.key,
  gone:gone.key,other:other.key,empty:empty.key,
  bytask:cols(task),bycolor:cols({{key:'color'}}),
  bytype:cols({{key:'type'}}).map(function(c){{return [c[0],c[2]];}}),
  set:[jnKbSetOp(task,items[0].note,'Done'),jnKbSetOp(task,items[0].note,''),
       jnKbSetOp({{key:'color'}},items[6].note,''),
       jnKbSetOp({{key:'type'}},items[7].note,'task')],
  seed:[jnKbSeed(task,'Done'),jnKbSeed(task,''),jnKbSeed({{key:'color'}},'red'),
        jnKbSeed({{key:'type'}},'')]}}));
""")
    # every type's choice fields, in the types' order
    assert out["choices"] == ["f:idea:stage", "f:project:status",
                              "f:task:status", "f:task:priority"]
    assert out["task"] == ["f:task:status", "task", "status"]
    # none chosen: the first choice field of a type a note is of; the type
    # shown, its own; a field that is gone, the same; a field of another
    # type than the one shown, the shown type's
    assert out["none"] == "f:project:status"
    assert out["shown"] == out["other"] == "f:project:status"
    assert out["gone"] == "f:project:status"
    # a page with no notes yet: a task board (design pass 5)
    assert out["empty"] == "f:task:status"
    # a field's columns: the notes with none first (when there are any), then
    # its choices in order, then a value that is no longer a choice; the
    # type's notes only, the pinned first in each
    assert out["bytask"] == [
        ["", "No status", ["t5"]], ["To do", "To do", ["t1"]],
        ["In progress", "In progress", []], ["In review", "In review", []],
        ["Done", "Done", ["t2", "t3"]], ["Old", "Old", ["t4"]]]
    # colours: No colour first, then those in use
    assert [c[0] for c in out["bycolor"]] == ["", "red"]
    assert out["bycolor"][1][2] == ["n1"]
    # types: Note first, then every type
    assert [c[0] for c in out["bytype"]] == ["", "person", "meeting", "book",
                                            "idea", "project", "task"]
    assert out["bytype"][0][1] == ["n1", "n2"]
    assert out["set"] == [
        {"k": "set", "ids": ["t1"], "f": {"props": {"status": "Done"}}},
        {"k": "set", "ids": ["t1"], "f": {"props": None}},
        {"k": "set", "ids": ["n1"], "f": {"color": None}},
        {"k": "set", "ids": ["n2"], "f": {"type": "task"}}]
    assert out["seed"] == [{"type": "task", "props": {"status": "Done"}},
                           {"type": "task"}, {"color": "red"}, {}]


def test_the_doors_are_wired():
    deck = assets.deck_js()
    html = assets.load("html/deck.html")
    # Board beside Grid and List; drawn by 59k; a page's only
    board = lift_fn(deck, "jnBoard")
    assert "['board',bic('kanban'),'Board'," in board
    assert "jnKanban(list,B,kb,ps[0],mine);" in board
    assert "if(v==='board'&&(o.kind!=='page'||" in board
    assert "59k-notes-kanban" in assets.DECK_PARTS
    # a drop is one undo step: the value and the place together
    move = lift_fn(deck, "jnKbMove")
    assert "if(ops.length) jnDo(g.page,ops);" in move
    # Add field: Insert's Field, the note's Add, a card's right-click, and
    # under the fields
    assert 'id="jn-ins-field"' in html
    assert "['jn-ins-field',function(){jnIntoNote('field');}]," in deck
    assert "else if(k==='field'){if(ext.addField) ext.addField(b);}" in deck
    assert "'Add field',function(){" in deck
    assert "jnBtn(bic('plus'),'Add field','Add a field: words, number, '" in deck
    # Collapse: Home, the open note's foot and a card's right-click; a card
    # collapsed draws its heading only
    assert 'id="jn-c-fold"' in html
    assert "else if(k==='fold') field('fold',note.fold?null:1);" in deck
    card = lift_fn(deck, "jnCard")
    assert ("if(fold) words.appendChild(t&&n.th?titleEl()"
            ":jnEl('h3','jn-title',jnName(n)));") in card
    assert "if(chips.firstChild&&!fold) inn.appendChild(chips);" in card


@needs_js
def test_the_boards_rows():
    notes = [
        {"id": "t1", "type": "task", "props": {"status": "To do",
                                               "priority": "High"}},
        {"id": "t2", "type": "task", "props": {"status": "Done",
                                               "who": "p1"}},
        {"id": "t3", "type": "task", "props": {"who": ["p2"]}},
    ]
    items = json.dumps([{"page": "P", "note": n} for n in notes])
    out = _run(f"""
var items={items};
var by=jnKbBy('f:task:status','P',items,'');
function rows(k){{return jnKbRows(jnKbRowBy(k,by),items,'P').map(function(r){{
  return [r.v,r.words,r.items.map(function(x){{return x.note.id;}})];}});}}
console.log(JSON.stringify({{
  fields:jnKbRowFields(by).map(function(p){{return p.id;}}),
  none:jnKbRowBy('status',by),colour:jnKbRowFields({{key:'color'}}),
  pri:rows('priority'),who:rows('who'),
  set:jnKbSetOp(by,items[0].note,undefined,jnKbRowBy('priority',by),'Low'),
  both:jnKbSetOp(by,items[0].note,'Done',jnKbRowBy('priority',by),''),
  seed:jnKbSeed(by,'Done',jnKbRowBy('priority',by),'High')}}));
""")
    # the type's other choice fields and its link to one note; never the
    # columns' own field, and none with a colour's or a type's columns
    assert out["fields"] == ["priority", "who", "parent"]
    assert out["none"] is None and out["colour"] == []
    # a choice's rows in order, the notes with none last
    assert out["pri"] == [["Low", "Low", []], ["Medium", "Medium", []],
                          ["High", "High", ["t1"]], ["Urgent", "Urgent", []],
                          ["", "No priority", ["t2", "t3"]]]
    # a link's rows: each note it names (a link of many by its first)
    assert [r[0] for r in out["who"]] == ["p1", "p2", ""]
    assert out["who"][2][2] == ["t1"]
    # a row changed leaves the column; both change together
    assert out["set"]["f"] == {"props": {"status": "To do", "priority": "Low"}}
    assert out["both"]["f"] == {"props": {"status": "Done"}}
    assert out["seed"] == {"type": "task",
                           "props": {"status": "Done", "priority": "High"}}


NBOARD = {
    "f:task:status": {
        "In progress": {"max": 4.7, "fold": True, "by": "p:due",
                        "old": 0, "x": 1},
        "Done": {"old": 1, "by": "nonsense", "max": 0},
        "To do": {"max": True},
        "Odd": "no",
        "": {"by": "title"},
    },
    "color": {},
    "": {"Done": {"fold": 1}},
    "type": "no",
}


@needs_js
def test_a_columns_own_are_kept_as_python_keeps_them():
    out = _run("var o={};jnNormCards({cards:[],nboard:" + json.dumps(NBOARD)
               + "},o);var d={cards:[]};var r=["
               "jnOp(d,{k:'board',by:'f:task:status',col:'Done',set:{max:3}}),"
               "jnOp(d,{k:'board',by:'f:task:status',col:'Done',set:{max:3}}),"
               "jnOp(d,{k:'board',by:'f:task:status',col:'Done',set:{fold:1,"
               "by:'made'}})];var one=JSON.parse(JSON.stringify(d.nboard));"
               "r.push(jnOp(d,{k:'board',by:'f:task:status',col:'Done',"
               "set:{max:null,fold:null,by:null}}));"
               "r.push(jnOp(d,{k:'board',by:'',col:'Done',set:{max:2}}));"
               "console.log(JSON.stringify({o:o.nboard,r:r,one:one,"
               "left:d.nboard||null}));")
    # only what a column may keep: a whole limit of 1 or more, fold, old,
    # an order it knows; nothing of a board with no column left
    want = {"f:task:status": {"In progress": {"max": 4, "fold": 1,
                                              "by": "p:due"},
                              "Done": {"old": 1},
                              "": {"by": "title"}}}
    assert out["o"] == want
    assert note_board({"nboard": NBOARD}) == want
    page = as_presentations([{"name": "N", "kind": "notes", "cards": [],
                              "nboard": NBOARD,
                              "slides": [{"layout": "blank", "panes": []}]}])[0]
    assert page["nboard"] == want
    # the change that sets a column's own: changed, the same again not, a
    # second field beside the first, cleared to nothing, and no board
    assert out["r"] == [True, False, True, True, False]
    assert out["one"] == {"f:task:status": {"Done": {"max": 3, "fold": 1,
                                                     "by": "made"}}}
    assert out["left"] is None


@needs_js
def test_a_columns_own_order_and_its_old_notes():
    day = 86400000
    notes = [
        {"id": "a", "title": "Beta", "type": "task", "made": 3, "at": 30,
         "props": {"due": "2026-12-05", "priority": "Low", "points": 2}},
        {"id": "b", "title": "alpha", "type": "task", "made": 1, "at": 10,
         "props": {"due": "2026-12-01", "priority": "Urgent", "points": 8}},
        {"id": "c", "title": "Gamma", "type": "task", "made": 2, "at": 20,
         "props": {}},
        {"id": "d", "title": "Delta", "type": "task", "made": 4, "at": 5,
         "pin": 1, "props": {"priority": "Low"}},
    ]
    items = json.dumps([{"page": "P", "note": n} for n in notes])
    out = _run(f"""
var items={items};
var by=jnKbBy('f:task:status','P',items,'');
function ids(o){{return jnKbSort(items,o,by.type).map(function(x){{
  return x.note.id;}});}}
var now=100*{day};
console.log(JSON.stringify({{
  orders:jnKbOrders(by),colour:jnKbOrders({{key:'color'}}).map(function(o){{
    return o[0];}}),
  mine:ids(''),edited:ids('edited'),made:ids('made'),title:ids('title'),
  due:ids('p:due'),pri:ids('p:priority'),pts:ids('p:points'),gone:ids('p:x'),
  old:[jnKbOld({{at:now-15*{day}}},now),jnKbOld({{at:now-13*{day}}},now),
       jnKbOld({{at:1,pin:1}},now),jnKbOld({{made:1}},now)]}}));
""")
    # the orders a Status column offers: the usual four, then the type's
    # dates, numbers and choices (not Status itself), each saying which
    # end comes first
    assert out["orders"] == [
        ["", "Custom order"], ["edited", "Last edited"], ["made", "Newest first"],
        ["title", "Title, A to Z"], ["p:priority", "Priority, Urgent first"],
        ["p:start", "Start, soonest first"], ["p:due", "Due, soonest first"],
        ["p:points", "Estimate, largest first"]]
    assert out["colour"] == ["", "edited", "made", "title"]
    # the pinned first, whatever the order; a note with nothing to go by
    # last; an order that is gone is My order
    assert out["mine"] == ["d", "a", "b", "c"]
    assert out["edited"] == ["d", "a", "c", "b"]
    assert out["made"] == ["d", "a", "c", "b"]
    assert out["title"] == ["d", "b", "a", "c"]
    assert out["due"] == ["d", "b", "a", "c"]
    assert out["pri"] == ["d", "b", "a", "c"]
    assert out["pts"] == ["d", "b", "a", "c"]
    assert out["gone"] == out["mine"]
    # put away: not changed for two weeks, and never a pinned one
    assert out["old"] == [True, False, False, True]


def test_a_columns_head_is_wired():
    deck = assets.deck_js()
    menu = lift_fn(deck, "jnKbHeadMenu")
    for words in ("'New note here'", "'Set a limit'", "'No limit'",
                  "'Collapse the column'", "menuHead(m,'Order');",
                  "'Put away notes not changed for two weeks'"):
        assert words in menu, words
    kb = lift_fn(deck, "jnKanban")
    assert "jnDo(page,[{k:'board',by:by.key,col:c.v,set:f}]);" in kb
    assert "o.max?n+' of '+o.max:String(n)" in kb
    assert "if(o.fold){set(c,{fold:null});return;}" in kb
    # a drop in a column of its own order keeps no place of its own
    assert "if(mine&&!to.dataset.own){" in lift_fn(deck, "jnKbMove")
    # an undo step has them
    assert "nboard:(pres.kind==='notes'&&pres.nboard)||undefined," in deck
