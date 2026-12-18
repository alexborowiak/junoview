"""A notes table's layout kept with the page, and a note's title with a look.

A type's table keeps how it is laid out (`ntbl`: the columns shown and
hidden, their widths, the field its rows are grouped by) with the notes
page, and a saved view keeps it with its order and filters. A note's title
may have a look of its own (`th`: bold, a colour, a size...) beside the
plain `title`, kept only while its words are the title's. A note's code
block says its language, colours and line numbers on its lines (`data-cb`).

The pure pieces run under the JS engine and are checked against Python
(which the project file goes through); the drawing is checked live.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets
from junoview.notebook.notes_page import note_cards, note_tables, note_views
from junoview.notebook.presentations import as_presentations

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

PURE = ("jnColors", "jnColor", "jnIdOk", "jnId", "jnDueOk", "jnLabelOf",
        "jnNorm", "jnItemH", "jnAliasesOf", "jnLinkAttrs", "jnNormCards",
        "jnNumber", "jnDayMs", "jnPropsNorm", "jnPropDefsNorm", "jnTypeNorm",
        "jnTypesNorm", "jnTypeIcons", "jnPropKinds", "jnTypesStart",
        "jnTypesFrom", "jnBoardNorm", "jnViewsNorm", "jnViewKinds", "jnOp",
        "jnTblLayNorm", "jnTblNorm", "jnThWords")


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


NTBL = {
    "task": {"show": {"due": False, "text": 1, "status": True,
                      "bad key!": 0, "prio": "yes"},
             "w": {"title": 30, "due": 180.6, "status": 9999,
                   "text": -4, "x": True},
             "grp": "status", "by": "due"},
    "bad id!": {"grp": "status"},
    "empty": {"show": {}, "w": {"a": "wide"}},
    "book": "no",
}
NTBL_WANT = {"task": {"show": {"due": 0, "text": 1, "status": 1},
                      "w": {"title": 60, "due": 181, "status": 2000},
                      "grp": "status"}}


@needs_js
def test_a_tables_layout_is_checked_as_python_checks_it():
    out = _run("var o={};jnNormCards({cards:[],ntbl:" + json.dumps(NTBL)
               + "},o);var none={};jnNormCards({cards:[],ntbl:{}},none);"
               "console.log(JSON.stringify({o:o.ntbl,"
               "none:'ntbl' in none}));")
    assert out["o"] == NTBL_WANT
    assert out["none"] is False
    assert note_tables({"ntbl": NTBL}) == NTBL_WANT
    assert note_tables({"ntbl": {}}) is None
    page = as_presentations([{"name": "N", "kind": "notes", "cards": [],
                              "ntbl": NTBL,
                              "slides": [{"layout": "blank", "panes": []}]}])[0]
    assert page["ntbl"] == NTBL_WANT


@needs_js
def test_the_change_that_lays_out_a_table():
    out = _run("var d={cards:[]};var r=[];"
               "r.push(jnOp(d,{k:'tbl',type:'task',lay:{show:{due:0},"
               "w:{due:200},grp:'status'}}));var one=deep(d.ntbl);"
               "r.push(jnOp(d,{k:'tbl',type:'task',lay:{show:{due:0},"
               "w:{due:200},grp:'status'}}));"
               "r.push(jnOp(d,{k:'tbl',type:'bad id!',lay:{grp:'x'}}));"
               "r.push(jnOp(d,{k:'tbl',type:'task',lay:{}}));"
               "console.log(JSON.stringify({r:r,one:one,"
               "left:d.ntbl||null}));")
    # changed; the same again is no change; a bad type is refused; an
    # empty layout takes the table's away, and the last one the key
    assert out["r"] == [True, False, False, True]
    assert out["one"] == {"task": {"show": {"due": 0}, "w": {"due": 200},
                                   "grp": "status"}}
    assert out["left"] is None


VIEWS = [{"id": "v1", "name": "Tasks", "view": "table",
          "f": {"ntype": "task"},
          "tbl": {"by": "due", "dir": -1, "by2": "title", "dir2": -1,
                  "show": {"due": 0, "bad!": 1}, "w": {"due": 210.2},
                  "grp": "status"}}]
VIEWS_WANT = [{"id": "v1", "name": "Tasks", "view": "table",
               "f": {"ntype": "task"},
               "tbl": {"by": "due", "dir": -1, "by2": "title", "dir2": -1,
                       "show": {"due": 0}, "w": {"due": 210},
                       "grp": "status"}}]


@needs_js
def test_a_saved_view_keeps_its_tables_layout():
    out = _run("var o={};jnNormCards({cards:[],nviews:" + json.dumps(VIEWS)
               + "},o);console.log(JSON.stringify(o.nviews));")
    assert out == VIEWS_WANT
    assert note_views({"nviews": VIEWS}) == VIEWS_WANT


CARDS = [
    {"id": "a", "title": "Plain  title here",
     "th": "<b>Plain</b> <i>title</i>&nbsp;here"},
    {"id": "b", "title": "Tom & Jerry <3",
     "th": "<span style=\"color: red;\">Tom &amp; Jerry &lt;3</span>"},
    {"id": "c", "title": "Bad", "th": "<b>Other words</b>"},
    {"id": "d", "title": "", "th": "<b>Words</b>"},
    {"id": "e", "title": "Odd", "th": 4},
    {"id": "f", "title": "Long", "th": "<b>Long</b>" + " " * 20000},
]


@needs_js
def test_a_titles_look_is_kept_while_its_words_are_the_titles():
    out = _run("var o={};jnNormCards({cards:" + json.dumps(CARDS)
               + "},o);console.log(JSON.stringify(o.cards.map(function(n){"
               "return [n.id,n.th||null];})));")
    want = [["a", CARDS[0]["th"]], ["b", CARDS[1]["th"]], ["c", None],
            ["d", None], ["e", None], ["f", None]]
    assert out == want
    cards, _ = note_cards({"cards": CARDS})
    assert [[n["id"], n.get("th")] for n in cards] == want
    # the plain title stays the title
    assert [n["title"] for n in cards][:2] == ["Plain  title here",
                                               "Tom & Jerry <3"]


@needs_js
def test_a_code_block_says_its_language_colours_and_line_numbers():
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join([lift_var(js, "PARA_CB")]
                    + [lift_fn(js, f) for f in ("paraCbOk", "jnCbParse",
                                                "jnCbStr")])
    out = _node(src + "\nconsole.log(JSON.stringify({"
                "p:['python,monokai,1','r,,','',',,','Py,x,1','a,b,2',"
                "'x'.repeat(21)+',,1'].map(jnCbParse),"
                "s:[{lang:'r',th:'',ln:true},{lang:'',th:'',ln:false},null]"
                ".map(jnCbStr),"
                "ok:[['python,monokai,1','pre'],['python,monokai,1',''],"
                "[',,','pre'],[',nord,','pre'],['a\"b,,','pre']]"
                ".map(function(x){return paraCbOk(x[0],x[1]);})}));")
    none = {"lang": "", "th": "", "ln": False}
    assert out["p"] == [{"lang": "python", "th": "monokai", "ln": True},
                        {"lang": "r", "th": "", "ln": False},
                        none, none, none, none, none]
    assert out["s"] == ["r,,1", "", ""]
    # only on a code line, never empty, never anything that breaks out of
    # the attribute
    assert out["ok"] == [True, False, False, True, False]
    # the face drawn over the words is never what is written
    layer = lift_fn(js, "jnCodeLayer")
    assert "edOp(body,put)" in layer and "innerHTML=h" in layer
    assert "body.innerHTML" not in layer


def test_the_title_box_is_rich_words_that_go_through_the_sanitiser():
    js = assets.deck_js()
    inline = lift_fn(js, "jnTitleInline")
    # in and out only through sanitizeRich, with what makes lines taken out
    assert "sanitizeRich(String(h||'')).html" in inline
    assert "'p,div,ul,ol,li,blockquote,pre,h1,h2,h3,h4,h5,h6," in inline
    editor = lift_fn(js, "jnEditor")
    assert "var ti=jnEl('div','jn-ed-title an-tx');" in editor
    # the ribbon's Font and Colour groups reach it as they reach the words
    assert "ti.__jvA=jnTitleA(ti);" in editor
    # Bold on a semibold title asks at normal weight
    assert "jnTitleWeigh(el,run)" in lift_fn(js, "richSelectionEdit")
