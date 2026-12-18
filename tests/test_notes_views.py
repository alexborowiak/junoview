"""Saved views of a notes page.

A board, table, list or grid as it is set (its type, columns, rows, filters
and order) is kept by a name, listed down the side under Types, opened with
one press, renamed and deleted. Kept on the page.

The pure pieces run under the JS engine: a page's views checked on the way
in, as Python (which the project file goes through) checks them; the change
that sets them; a view's suggested name. The wiring is pinned as text, and
tests/test_notes_views_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook.notes_page import note_views
from junoview.notebook.presentations import as_presentations

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

PURE = ("jnColors", "jnColor", "jnIdOk", "jnId", "jnDueOk", "jnLabelOf",
        "jnNorm", "jnItemH", "jnAliasesOf", "jnLinkAttrs", "jnNormCards", "jnNumber",
        "jnDayMs", "jnPropsNorm", "jnPropDefsNorm", "jnTypeNorm",
        "jnTypesNorm", "jnTypeIcons", "jnPropKinds", "jnTypesStart",
        "jnTypesFrom", "jnBoardNorm", "jnViewsNorm", "jnViewKinds", "jnOp",
        "jnViewName", "jnTblLayNorm", "jnTblNorm", "jnThWords")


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


VIEWS = [
    {"id": "v1", "name": "  Task   board ", "view": "board", "sort": "title",
     "group": "type", "board": "f:task:status", "rows": "priority",
     "f": {"ntype": "task", "tag": " Work ", "type": "list", "color": "red",
           "q": "  draft ", "view": "type", "label": 3, "x": 1},
     "tbl": {"by": "due", "dir": -1, "f": {"due": " >3 ", "bad key!": "x",
                                          "title": "", "n": 4}}},
    {"id": "v1", "name": "Twice"},
    {"id": "bad id!", "name": "No"},
    {"id": "v2", "name": "", "view": "kanban", "sort": "mine", "group": "x",
     "board": "f:task", "rows": "no way!", "f": {"color": "mauve",
                                                 "view": "notes"},
     "tbl": {"dir": 1}},
    {"id": "v3", "name": "None", "f": {"color": "none"}, "tbl": "no"},
    "no",
]


@needs_js
def test_a_pages_views_are_checked_as_python_checks_them():
    out = _run("var o={};jnNormCards({cards:[],nviews:" + json.dumps(VIEWS)
               + "},o);var d={cards:[]};var r=["
               "jnOp(d,{k:'views',list:[{id:'a',name:'A',view:'table'}]}),"
               "jnOp(d,{k:'views',list:[{id:'a',name:'A',view:'table'}]})];"
               "var one=d.nviews;r.push(jnOp(d,{k:'views',list:[]}));"
               "console.log(JSON.stringify({o:o.nviews,r:r,one:one,"
               "left:d.nviews||null}));")
    want = [
        {"id": "v1", "name": "Task board", "view": "board", "sort": "title",
         "group": "type", "board": "f:task:status", "rows": "priority",
         "f": {"view": "type", "tag": "Work", "ntype": "task", "type": "list",
               "color": "red", "q": "  draft "},
         "tbl": {"by": "due", "dir": -1, "f": {"due": " >3 "}}},
        {"id": "v2", "name": "View", "view": "grid"},
        {"id": "v3", "name": "None", "view": "grid", "f": {"color": "none"}},
    ]
    assert out["o"] == want
    assert note_views({"nviews": VIEWS}) == want
    page = as_presentations([{"name": "N", "kind": "notes", "cards": [],
                              "nviews": VIEWS,
                              "slides": [{"layout": "blank", "panes": []}]}])[0]
    assert page["nviews"] == want
    # the change that sets them: changed, the same again not, none left
    assert out["r"] == [True, False, True]
    assert out["one"] == [{"id": "a", "name": "A", "view": "table"}]
    assert out["left"] is None


@needs_js
def test_a_views_name_says_what_it_shows():
    out = _run("""console.log(JSON.stringify([
      jnViewName({view:'board',f:{ntype:'task'}},'P'),
      jnViewName({view:'table',f:{view:'type',ntype:'book'}},'P'),
      jnViewName({view:'grid',f:{tag:'Work',color:'red'}},'P'),
      jnViewName({view:'list',f:{view:'arch',q:'sea ice'}},'P'),
      jnViewName({view:'graph'},'P'),
      jnViewName({view:'grid',f:{color:'none',view:'due'}},'P')]));""")
    assert out == ["Task board", "Book table", "Notes, Work, red",
                   "List, archived, “sea ice”", "Graph",
                   "Notes, reminders, no colour"]


def test_the_doors_are_wired():
    deck = assets.deck_js()
    html = assets.load("html/deck.html")
    assert "59l-notes-views" in assets.DECK_PARTS
    # Home > Filter > Save view; View > Saved views
    for door in ('id="jn-f-save"', 'id="jn-view-save"', 'id="jn-view-edit"'):
        assert door in html, door
    assert ("'jn-f-save':function(){if(jnPageB) jnViewSave(jnPageB,"
            "pres.name);},") in deck
    assert ("'jn-view-edit':function(){if(jnPageB) jnEditViews(jnPageB,"
            "pres.name);}") in deck
    # down the side under Types; a right-click its own menu
    side = lift_fn(deck, "jnBoard")
    assert "if(typeof jnViewNav==='function') jnViewNav(side,nav,count,B,p);" in side
    nav = lift_fn(deck, "jnViewNav")
    assert "jnViewMenu(b,B,page,v,e);" in nav
    menu = lift_fn(deck, "jnViewMenu")
    for words in ("'Open'", "'Rename'", "'Update to what is shown'", "'Delete'"):
        assert words in menu, words
    # a change is one step of Ctrl+Z, and an undo step has them
    put = lift_fn(deck, "jnViewsPut")
    assert "return jnDo(page,[{k:'views',list:list}]);" in put
    assert "nviews:(pres.kind==='notes'&&pres.nviews)||undefined," in deck


@needs_js
def test_a_view_may_be_a_gallery():
    """Gallery is a view a saved view keeps, in both halves."""
    v = [{"id": "g", "name": "Pictures", "view": "gallery"}]
    out = _run("console.log(JSON.stringify(jnViewsNorm(" + json.dumps(v) + ")));")
    assert out == v and note_views({"nviews": v}) == v
    deck = assets.deck_js()
    board = lift_fn(deck, "jnBoard")
    assert "['gallery',bic('image'),'Gallery'," in board
    # shown while a note has a picture: on a notes page's Home, a tile
    assert "dates:!dtAny,gallery:!galAny}[w];" in board
    assert 'data-view="gallery" aria-pressed="false" hidden' in assets.deck_html()
    assert "host.classList.contains('is-gallery')?250:224" in board
