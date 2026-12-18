"""Types and properties, the board by type, a type's table.

A note can be of a type (Note, Person, Meeting, Book, Idea, Project, or one
made here) with its icon and colour and its own properties (text, number,
date, tick, choice, a link to a note or notes); a note of that type shows
them at its top. The board filters and groups by type, and a type's notes
show as a table, its properties as columns, sorted and filtered there.

The pure pieces run under the JS engine: a note's type and properties and a
page's types, checked on the way in (and the same in Python, which the
project file goes through), the starting types and a page's changes to them,
the change that sets a page's types, what a board shows of a type and its
groups, and the table's filters and sorts. The wiring is pinned as text;
tests/test_notes_types_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets, branding
from junoview.notebook.notes_page import PROP_KINDS, TYPE_ICONS, note_cards, note_types
from junoview.notebook.presentations import as_presentations

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

PURE = ("jnColors", "jnColor", "jnIdOk", "jnId", "jnDueOk", "jnLabelOf",
        "jnNorm", "jnItemH",
        "jnAliasesOf", "jnLinkAttrs",
        "jnNormCards", "jnNumber", "jnBoardNorm",
        "jnViewsNorm", "jnViewKinds", "jnWords", "jnName", "jnHasLink", "jnMatch",
        "jnTblLayNorm", "jnTblNorm", "jnThWords",
        "jnPick", "jnSorted", "jnPad", "jnDueStr", "jnOp", "jnDayMs",
        "jnDayTitle", "jnMonthName", "jnPropsNorm", "jnPropDefsNorm", "jnTypeNorm",
        "jnTypesNorm", "jnTypeIcons", "jnPropKinds", "jnTypesStart",
        "jnTypesFrom", "jnPropSay", "jnTypeGroups", "jnTableRows",
        "jnTypeDropOps", "jnChoiceRenameOps", "jnEmpty")


def _run(body: str):
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join(lift_fn(js, f) for f in PURE)
    return _node("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
                 "function jnFind(){return null;}\n" + src + "\n" + body)


PROPS = {"role": "Editor", "year": 1999, "zero": 0, "read": True,
         "no": False, "people": ["a", "a", "b c", "c"], "none": [],
         "empty": "", "bad key!": "x", "obj": {"x": 1}, "nan": None}
TYPES = [
    {"id": "person", "name": "  Person ", "ic": "person", "color": "teal",
     "props": [{"id": "role", "name": "Role", "k": "text"},
               {"id": "role", "name": "Twice", "k": "text"},
               {"id": "kids", "name": "", "k": "links"},
               {"id": "mood", "name": "Mood", "k": "choice",
                "opts": ["Glad", "glad", "Glad", " ", "Sad"]},
               {"id": "odd", "name": "Odd", "k": "weird", "many": 1}]},
    {"id": "person", "name": "Again"},
    {"id": "bad id!", "name": "No"},
    {"id": "fish", "name": "", "ic": "shark", "color": "mauve",
     "props": "no"},
]


@needs_js
def test_a_notes_type_and_properties_are_checked_as_python_checks_them():
    note = {"id": "n", "title": "T", "text": "", "type": "person",
            "props": PROPS, "made": 5, "at": 5}
    bad = {"id": "m", "title": "U", "text": "", "type": "no way!",
           "props": ["x"], "made": 5, "at": 5}
    out = _run("var o={};jnNormCards({cards:" + json.dumps([note, bad])
               + ",ntypes:" + json.dumps(TYPES) + "},o);"
               "console.log(JSON.stringify(o));")
    n, m = out["cards"]
    assert n["type"] == "person"
    # a word, a number (0 too), a tick as 1, the ids of notes once each;
    # nothing empty, nothing of another shape, no key that is not an id
    assert n["props"] == {"role": "Editor", "year": 1999, "zero": 0,
                          "read": 1, "people": ["a", "c"]}
    assert "type" not in m and "props" not in m
    person, fish = out["ntypes"]
    assert person["name"] == "Person" and person["ic"] == "person"
    assert [(p["id"], p["k"], p.get("many")) for p in person["props"]] == [
        ("role", "text", None), ("kids", "link", 1), ("mood", "choice", None),
        ("odd", "text", None)]
    assert person["props"][1]["name"] == "Property"
    assert person["props"][2]["opts"] == ["Glad", "glad", "Sad"]
    # an icon or a colour it may not wear is not kept
    assert fish == {"id": "fish", "name": "Type", "props": []}
    # ...and Python, which the project file goes through, keeps the same
    cards, _ = note_cards({"cards": [note, bad]})
    assert cards == out["cards"]
    assert note_types({"ntypes": TYPES}) == out["ntypes"]
    page = as_presentations([{"name": "N", "kind": "notes",
                              "cards": [note], "ntypes": TYPES,
                              "slides": [{"layout": "blank", "panes": []}]}])[0]
    assert page["ntypes"] == out["ntypes"] and page["cards"][0]["props"]
    other = as_presentations([{"name": "D", "ntypes": TYPES, "slides": []}])[0]
    assert "ntypes" not in other


@needs_js
def test_the_icons_and_kinds_are_the_same_in_both_halves():
    out = _run("console.log(JSON.stringify([jnTypeIcons(),"
               "jnPropKinds().map(function(k){return k[0];}),"
               "jnTypesStart().map(function(t){return [t.id,t.ic];})]))")
    icons, kinds, start = out
    assert tuple(icons) == TYPE_ICONS and tuple(kinds) == PROP_KINDS
    for ic in icons:
        assert ic in branding._ICON_PATHS, ic
    # the five starting types besides Note (a note of no type), and Task for
    # a board of them
    assert [t[0] for t in start] == ["person", "meeting", "book", "idea",
                                     "project", "task"]


@needs_js
def test_a_page_keeps_only_the_types_it_made_or_changed():
    out = _run("""
var none=jnTypesFrom(null);
var mine=jnTypesFrom([{id:'meeting',name:'Call',ic:'comment',props:[]},
  {id:'recipe',name:'Recipe',ic:'star',color:'orange',
   props:[{id:'p1',name:'Serves',k:'num'}]}]);
var d={cards:[{id:'a',title:'A',text:'',type:'recipe',props:{p1:4},made:1,at:1}]};
var r=[jnOp(d,{k:'types',list:[{id:'recipe',name:'Recipe',props:[]}]}),
  jnOp(d,{k:'types',list:[{id:'recipe',name:'Recipe',props:[]}]}),
  jnOp(d,{k:'set',ids:['a'],f:{props:{p1:6}}})];
var dropped=jnTypeDropOps(d.cards,'recipe',['p1']);
var gone=jnTypeDropOps(d.cards,'recipe',null);
r.push(jnOp(d,{k:'types',list:[]}));
console.log(JSON.stringify({none:none.map(function(t){return t.id+':'+t.name;}),
  start:none.every(function(t){return t.start;}),
  mine:mine.map(function(t){return t.id+':'+t.name+':'+t.props.length;}),
  r:r,left:d.ntypes||null,dropped:dropped,gone:gone}));
""")
    assert out["none"] == ["person:Person", "meeting:Meeting", "book:Book",
                           "idea:Idea", "project:Project",
                           "task:Task"] and out["start"]
    # a starting type as the page changed it, in its place; one made here
    # after the starting ones
    assert out["mine"] == ["person:Person:3", "meeting:Call:0", "book:Book:3",
                           "idea:Idea:1", "project:Project:4",
                           "task:Task:7", "recipe:Recipe:1"]
    # the types are one change; the same list again is none
    assert out["r"] == [True, False, True, True] and out["left"] is None
    assert out["dropped"] == [{"k": "set", "ids": ["a"], "f": {"props": None}}]
    assert out["gone"] == [{"k": "set", "ids": ["a"],
                            "f": {"type": None, "props": None}}]


@needs_js
def test_what_a_board_shows_of_a_type_and_its_groups():
    out = _run("""
var L=[{id:'1',title:'Ada',text:'',type:'person',props:{role:'Chair'},made:1,at:1},
 {id:'2',title:'Plan',text:'',type:'project',made:1,at:1},
 {id:'3',title:'Old',text:'',type:'person',arch:1,made:1,at:1},
 {id:'4',title:'Plain',text:'',made:1,at:1},
 {id:'5',title:'Gone',text:'',type:'person',bin:3,made:1,at:1}];
function ids(st){return jnPick(L,st).map(function(n){return n.id;});}
var g=jnTypeGroups(L.slice(0,4).map(function(n){return {page:'P',note:n};}),
  jnTypesFrom(null));
console.log(JSON.stringify({view:ids({view:'type',ntype:'person'}),
 chip:ids({view:'notes',ntype:'person'}),plain:ids({view:'notes',ntype:'note'}),
 find:ids({view:'notes',q:'chair'}),
 groups:g.map(function(x){return [x.id,x.items.map(function(i){
   return i.note.id;})];})}));
""")
    # a type's notes, the archived with them (as a label's); never the bin
    assert out["view"] == ["1", "3"] and out["chip"] == ["1", "3"]
    assert out["plain"] == ["4"]
    # search reads a note's properties
    assert out["find"] == ["1"]
    # in the page's order of types, the notes of no type last
    assert out["groups"] == [["person", ["1", "3"]], ["project", ["2"]],
                             ["note", ["4"]]]


@needs_js
def test_the_table_filters_and_sorts():
    out = _run("""
var T={id:'book',name:'Book',props:[{id:'author',name:'Author',k:'text'},
  {id:'year',name:'Year',k:'num'},{id:'read',name:'Read',k:'tick'},
  {id:'shelf',name:'Shelf',k:'choice',opts:['Home','Work']},
  {id:'pri',name:'Priority',k:'choice',opts:['Low','High','Urgent']}]};
function x(id,t,p){return {page:'P',note:{id:id,title:t,text:'',type:'book',
  props:p,made:1,at:+id}};}
var L=[x('1','Dune',{author:'Herbert',year:1965,read:1,shelf:'Home',
   pri:'Urgent'}),
 x('2','Emma',{author:'Austen',year:1815,pri:'Low'}),
 x('3','Beloved',{author:'Morrison',year:1987,read:1,shelf:'Work',
   pri:'High'}),
 x('4','Atlas',{})];
function ids(st){return jnTableRows(L,T,st).map(function(r){return r.note.id;});}
console.log(JSON.stringify({
 all:ids({}),title:ids({by:'title',dir:1}),down:ids({by:'title',dir:-1}),
 year:ids({by:'year',dir:1}),yearDown:ids({by:'year',dir:-1}),
 read:ids({f:{read:'yes'}}),unread:ids({f:{read:'no'}}),
 home:ids({f:{shelf:'home'}}),nochoice:ids({f:{shelf:'-'}}),
 words:ids({f:{author:'ON'}}),after:ids({f:{year:'>1900'}}),
 upto:ids({f:{year:'<=1815'}}),exact:ids({f:{year:'1987'}}),
 two:ids({f:{read:'yes',year:'<1970'}}),pri:ids({by:'pri',dir:1}),
 priDown:ids({by:'pri',dir:-1}),
 then:ids({by:'read',dir:-1,by2:'pri',dir2:1})}));
""")
    # a second order within the rows the first ties: read first, and of
    # those High before Urgent
    assert out["then"] == ["3", "1", "2", "4"]
    # a choice sorts in the order its choices are listed, not A to Z
    assert out["pri"] == ["2", "3", "1", "4"]
    assert out["priDown"] == ["1", "3", "2", "4"]
    assert out["all"] == ["1", "2", "3", "4"]
    assert out["title"] == ["4", "3", "1", "2"]
    assert out["down"] == ["2", "1", "3", "4"]
    # the empty ones last, whichever way
    assert out["year"] == ["2", "1", "3", "4"]
    assert out["yearDown"] == ["3", "1", "2", "4"]
    assert out["read"] == ["1", "3"] and out["unread"] == ["2", "4"]
    assert out["home"] == ["1"] and out["nochoice"] == ["2", "4"]
    assert out["words"] == ["3"]          # Morrison: "on", any case
    assert out["after"] == ["1", "3"] and out["upto"] == ["2"]
    assert out["exact"] == ["3"] and out["two"] == ["1"]


@needs_js
def test_a_renamed_choice_follows_on_the_notes():
    out = _run("""
var N=[{id:'a',type:'task',props:{pri:'Urgent',est:2}},
  {id:'b',type:'task',props:{pri:'Low'}},
  {id:'c',type:'book',props:{pri:'Urgent'}}];
var was=['Low','High','Urgent'];
console.log(JSON.stringify([
  jnChoiceRenameOps(N,'task','pri',was,['Low','High','Very high']),
  jnChoiceRenameOps(N,'task','pri',was,['Low','High']),
  jnChoiceRenameOps(N,'task','pri',was,['Urgent','High','Low'])]));
""")
    # in its place: the task that chose it says the new word, its other
    # fields kept; a book's field of the same id is not touched
    assert out[0] == [{"k": "set", "ids": ["a"],
                       "f": {"props": {"pri": "Very high", "est": 2}}}]
    # a choice taken away, or the choices put in another order: no change
    assert out[1] == [] and out[2] == []


@needs_js
def test_a_note_with_only_properties_is_kept():
    """A person's note with an Email and no words is a note: an empty one
    is never made, and one emptied is taken away (jnEditor)."""
    out = _run("console.log(JSON.stringify([jnEmpty({title:'',text:'',"
               "type:'person',props:{email:'ada'}}),jnEmpty({title:'',"
               "text:'',type:'person'})]))")
    assert out == [False, True]


# ---- the wiring ------------------------------------------------------------

def test_types_are_on_the_notes_ribbon_and_carried_everywhere():
    html = assets.deck_html()
    # the ribbon is in tabs: Edit types (and From a template) on Organise;
    # Group by type and a type's Table on View, how the notes are shown
    at = html.index('class="rbn-grp rbn-jntypes"')
    grp = html[at:html.index('<span class="rbn-lab">', at)]
    assert 'data-kinds="notes"' in grp and 'data-tab="jnorg"' in grp
    b = grp[grp.index('id="jn-types-edit"'):]
    assert "</i><span>Edit types</span>" in b[:b.index("</button>")]
    at = html.index('class="rbn-grp rbn-jnshow"')
    grp = html[at:html.index('<span class="rbn-lab">', at)]
    assert 'data-tab="view"' in grp
    for door, words in (('id="jn-types-table"', "</i> Table &#9662;"),
                        ('id="jn-types-group"', "</i> Group by type")):
        b = grp[grp.index(door):]
        assert words in b[:b.index("</button>")], door
    assert "59h-notes-types" in assets.DECK_PARTS
    deck = assets.deck_js()
    assert "jnTypesBoot();" in lift_fn(deck, "jnBoot")
    # undo, and its reader
    assert "ntypes:(pres.kind==='notes'&&pres.ntypes)||undefined," in deck
    assert "if(d.ntypes) pres.ntypes=d.ntypes; else delete pres.ntypes;" in deck
    # a page's types change as a note does: by an op, so a closed page and
    # another window's get the same change
    assert "op.k==='types'" in lift_fn(deck, "jnOp")
    assert "d.ntypes||null" in lift_fn(deck, "jnOp")
    # at the top of a typed note, on its card, in its menus
    assert "jnCardProps(words,page,n);" in lift_fn(deck, "jnCard")
    assert "soon:soon" in lift_fn(deck, "jnEditor")
    assert "var more=jnEdTypes(root,scroll,x);" in lift_fn(deck, "jnEdExtra")
    assert "jnTypeMenu(" in lift_fn(deck, "jnNoteMenu")
    board = lift_fn(deck, "jnBoard")
    assert "jnTypeNav(side,nav,count,B,p);" in board
    assert "jnTable(list,B,tt,rows,ps[0],tf);" in board
    assert "['','None'],['type','By type']" in board
    assert "jnTypeGroups(pins.concat(others),jnTypesOf(ps[0]))" in board
