"""Templates and a quick note.

Templates for a type (Meeting: date, people, agenda...) and for daily notes;
New from a template; a key anywhere in Junoview (and a button in the title
row) that writes a note into the project's notes page without leaving what is
open.

The pure pieces run under the JS engine: a template checked on the way in
(and the same in Python), where a template shows, what a note made from one
says ({{date}}, {{time}}, a date property's day), and which template a page
uses for its daily notes and for a type. The wiring is pinned as text;
tests/test_notes_templates_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook.notes_page import note_cards

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

PURE = ("jnColors", "jnColor", "jnIdOk", "jnId", "jnDueOk", "jnLabelOf",
        "jnNorm", "jnItemH",
        "jnAliasesOf", "jnLinkAttrs",
        "jnNormCards", "jnNumber", "jnBoardNorm",
        "jnViewsNorm", "jnViewKinds", "jnWords", "jnName", "jnHasLink", "jnMatch",
        "jnTblLayNorm", "jnTblNorm", "jnThWords",
        "jnPick", "jnSorted", "jnPad", "jnDueStr", "jnDayMs", "jnDayTitle",
        "jnMonthName", "jnPropsNorm", "jnPropDefsNorm", "jnTypeNorm", "jnTypesNorm",
        "jnTypeIcons", "jnPropKinds", "jnTplStart", "jnTplWords",
        "jnTplApply", "jnTplAll", "jnTplDayOf", "jnTplTypeOf", "jnTplDaily",
        "jnTplForNew")


def _run(body: str, notes=None):
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join(lift_fn(js, f) for f in PURE)
    return _node("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
                 "var NOTES=" + json.dumps(notes or []) + ";\n"
                 "function jnNotesOf(){return NOTES;}\n" + src + "\n" + body)


def test_a_template_is_checked_as_python_checks_it():
    raw = [{"id": "t", "title": "Meeting {{date}}", "text": "Agenda",
            "tpl": "  Meeting ", "tday": True, "made": 5, "at": 5},
           {"id": "u", "title": "", "text": "x", "tpl": "   ", "tday": 1,
            "made": 5, "at": 5},
           {"id": "v", "title": "", "text": "x", "tpl": 7, "made": 5, "at": 5}]
    if js_engine() is None:
        pytest.skip("no JS engine")
    out = _run("var o={};jnNormCards({cards:" + json.dumps(raw)
               + "},o);console.log(JSON.stringify(o.cards));")
    t, u, v = out
    assert t["tpl"] == "Meeting" and t["tday"] == 1
    # a template has a name; no name, no template (and no daily mark)
    assert "tpl" not in u and "tday" not in u and "tpl" not in v
    cards, _ = note_cards({"cards": raw})
    assert cards == out


@needs_js
def test_a_template_is_under_templates_and_nowhere_else():
    out = _run("""
var L=[{id:'1',title:'A',text:'',made:1,at:1},
 {id:'2',title:'T',text:'',tpl:'Meeting',made:1,at:1},
 {id:'3',title:'D',text:'',tpl:'Day',tday:1,due:'2026-11-30',made:1,at:1}];
function ids(st){return jnPick(L,st).map(function(n){return n.id;});}
console.log(JSON.stringify({notes:ids({view:'notes'}),tpl:ids({view:'tpl'}),
 due:ids({view:'due'}),find:ids({view:'notes',q:'t'})}));
""")
    assert out["notes"] == ["1"] and out["tpl"] == ["2", "3"]
    assert out["due"] == [] and out["find"] == []


@needs_js
def test_a_note_from_a_template_says_what_the_template_says():
    out = _run("""
var now=new Date(2026,10,26,9,5).getTime();
var tpl={tpl:'Meeting',type:'meeting',title:'Meeting {{date}}',color:'blue',
  labels:['Work'],props:{date:'{{date}}',place:'Room {{ time }}',people:['a']},
  text:'Agenda for {{date}}\\nAt {{time}}',tday:1};
var n=jnTplApply(tpl,{id:'x',title:'',text:'',made:1,at:1},'2026-11-26',now);
var list={tpl:'Shop',title:'',items:[{id:'i',t:'Milk on {{date}}',c:1}]};
var m=jnTplApply(list,{id:'y',title:'Kept',text:'',made:1,at:1},'2026-11-27',now);
console.log(JSON.stringify({n:n,m:m}));
""")
    n, m = out["n"], out["m"]
    assert n["title"] == "Meeting Thursday 26 November 2026"
    assert n["text"] == "Agenda for Thursday 26 November 2026\nAt 09:05"
    # a date property's {{date}} is the day, in the date's own form
    assert n["props"] == {"date": "2026-11-26", "place": "Room 09:05",
                          "people": ["a"]}
    assert n["type"] == "meeting" and n["color"] == "blue"
    assert n["labels"] == ["Work"] and n["id"] == "x"
    # what makes a template a template does not come with it
    assert "tpl" not in n and "tday" not in n
    # a checklist's items, new ids, ticks kept; a title the template has
    # none of is the note's own
    assert m["title"] == "Kept" and "text" not in m
    assert m["items"][0]["t"] == "Milk on Friday 27 November 2026"
    assert m["items"][0]["c"] == 1 and m["items"][0]["id"] != "i"


@needs_js
def test_which_template_a_page_uses():
    notes = [{"id": "t1", "title": "", "text": "Met at", "tpl": "Person",
              "type": "person", "made": 1, "at": 1},
             {"id": "t2", "title": "{{date}}", "text": "Plan", "tpl": "Days",
              "tday": 1, "made": 1, "at": 1},
             {"id": "t3", "title": "", "text": "x", "tpl": "Meeting",
              "type": "meeting", "bin": 5, "made": 1, "at": 1}]
    out = _run("""
var all=jnTplAll('P').map(function(x){return [x.tpl.tpl,!!x.note];});
var day=jnTplDaily({id:'d',title:'Thursday 26 November 2026',text:'',
  day:'2026-11-26',made:1,at:1},'P');
console.log(JSON.stringify({all:all,
 person:(jnTplTypeOf('P','person')||{}).tpl||null,
 meeting:jnTplTypeOf('P','meeting'),day:day,
 none:jnTplForNew('P',{id:'n',title:'',text:'',type:'book'})}));
""", notes)
    # the page's own first, then the starting ones it has none of the name
    # of (its binned Meeting is not one)
    assert out["all"][:2] == [["Person", True], ["Days", True]]
    assert ["Person", False] not in out["all"]
    assert ["Meeting", False] in out["all"]
    assert ["Daily note", False] in out["all"]
    # a page's own templates are its daily notes' and its types'; a
    # starting one only when chosen
    assert out["person"] == "Person" and out["meeting"] is None
    assert out["day"]["title"] == "Thursday 26 November 2026"
    assert out["day"]["text"] == "Plan" and out["day"]["day"] == "2026-11-26"
    assert out["none"]["text"] == ""


@needs_js
def test_the_starting_templates_say_what_the_task_said():
    out = _run("console.log(JSON.stringify(jnTplStart()))")
    by = {t["tpl"]: t for t in out}
    meet = by["Meeting"]
    assert meet["type"] == "meeting" and meet["props"]["date"] == "{{date}}"
    assert "Agenda" in meet["text"]
    assert by["Daily note"]["tday"] == 1
    # (design pass 37: Task, a starting type, has a starting template)
    assert by["Task"]["type"] == "task" and by["Task"]["props"]["status"] == "To do"


# ---- the wiring ------------------------------------------------------------

def test_from_a_template_and_a_quick_note_have_their_doors():
    html, page = assets.deck_html(), assets.page_template()
    # with the types (a type's template among them)
    at = html.index('class="rbn-grp rbn-jntypes"')
    grp = html[at:html.index('<span class="rbn-lab">', at)]
    assert 'data-kinds="notes"' in grp
    b = grp[grp.index('id="jn-tpl-new"'):]
    # a tile beside Edit types, on Organise
    assert 'data-tab="jnorg"' in grp
    assert "</i><span>From a template &#9662;</span></button>" in \
        b[:b.index("</button>") + 9]
    # File > New, in the reader and in the editor alike; not among the tabs
    for doc in (page, html):
        at = doc.index('class="dc-mi jv-quick-note"')
        assert doc.rindex('<div class="dc-mhead">', 0, at) == doc.rindex(
            '<div class="dc-mhead">new</div>', 0, at)
        assert ">Quick note</button>" in doc[at:doc.index("</button>", at) + 9]
    assert "ot-note" not in page
    app = assets.app_js()
    assert "closest('.jv-quick-note')" in lift_fn(app, "quickNoteRowBoot")
    assert "jvDeck.then(function(){if(APP.notesQuick) APP.notesQuick();});" in app
    deck = assets.deck_js()
    boot = lift_fn(deck, "jnQuickBoot")
    assert "if(!e.altKey||!e.shiftKey||e.ctrlKey||e.metaKey) return;" in boot
    assert "window.SemApp.notesQuick=jnQuick;" in boot
    for fn in ("jnTplBoot();", "jnQuickBoot();"):
        assert fn in lift_fn(deck, "jnBoot")
    # what is being written in a quick note is kept as the window goes
    assert "if(jnQuickNow) jnQuickNow.commit(true);" in lift_fn(deck, "jnFlush")
    # a key on a button of the note being taken is the note's, not the
    # page's (Esc went back to Notes and left the note open)
    assert "if(t.closest('.jn-ed')||(" in lift_fn(deck, "jnPageKey")
    # a door's pop-up shuts once what a press in it opened is open
    assert "jnFoldShut(t);" in lift_fn(deck, "jnDaysBoot")
    assert "jnFoldShut(b);" in lift_fn(deck, "jnTypesBoot")
    # a template has no reminder and is not counted among the notes
    assert "if(!n.due||n.bin||n.tpl) return;" in lift_fn(deck, "jnDueTick")
    assert "!n.arch&&!n.bin&&!n.tpl" in deck
    board = lift_fn(deck, "jnBoard")
    assert 'data-place="tpl"' in assets.deck_html()
    assert "jnTplStrip(list,ps[0]);" in board
    # a daily note begins from the page's daily template; a type's new note
    # from the type's; an empty note given a type takes the type's
    assert "jnTplDaily(" in lift_fn(deck, "jnDayFresh")
    assert "jnTplForNew(page," in lift_fn(deck, "jnTypeNew")
    assert "x.load(jnTplApply(t,c));" in lift_fn(deck, "jnEdTypes")
