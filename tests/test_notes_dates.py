"""Dates: the notes on their dates, as a month and as a timeline.

A type's Due (or any date field) is shown as a month, with its notes on
their days and dragged to another day; a timeline of a start and an end date
(two date fields) has bars that can be dragged and stretched. Both sit beside
Board in View.

The pure pieces run under the JS engine: the dates a page offers, a note's
date by each, the change a drop makes and what a new note on a day starts
with, a timeline's To fields; and a saved view keeps Dates as Python keeps
it. tests/test_notes_dates_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook.notes_page import note_views

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

PURE = ("jnColors", "jnColor", "jnIdOk", "jnLabelOf", "jnPad", "jnDueStr",
        "jnDayMs", "jnDayShift", "jnPropDefsNorm", "jnTypeNorm", "jnTypesNorm",
        "jnTypeIcons", "jnPropKinds", "jnTypesStart", "jnTypesFrom",
        "jnDtSources", "jnDtSource", "jnDtOf", "jnDtCan", "jnDtSetOp",
        "jnDtSeed", "jnDtEnd", "jnDtTos", "jnDtAny", "jnDtDays", "jnViewKinds",
        "jnViewsNorm", "jnTblLayNorm", "jnTblNorm")


def _run(body: str):
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join(lift_fn(js, f) for f in PURE)
    return _node("function jnTypesOf(){return jnTypesFrom(null);}\n"
                 + src + "\n" + body)


NOTES = [
    {"id": "a", "type": "task", "props": {"start": "2026-12-01",
                                          "due": "2026-12-05"},
     "due": "2026-11-30T09:00", "made": 1764000000000},
    {"id": "b", "type": "task", "props": {"start": "nonsense"}},
    {"id": "c", "day": "2026-11-26"},
    {"id": "d", "type": "project", "props": {"start": "2026-12-02"}},
]


@needs_js
def test_the_dates_a_note_is_put_on():
    items = json.dumps([{"page": "P", "note": n} for n in NOTES])
    out = _run(f"""
var items={items};
var all=jnDtSources('P',''),task=jnDtSources('P','task');
function src(k){{return all.filter(function(s){{return s.key===k;}})[0];}}
var ts=src('f:task:start'),td=src('f:task:due');
console.log(JSON.stringify({{
  keys:all.map(function(s){{return s.key;}}),
  task:task.map(function(s){{return s.key;}}),
  of:items.map(function(x){{return [jnDtOf(x.note,src('due')),jnDtOf(x.note,ts),
    jnDtOf(x.note,src('day')),jnDtOf(x.note,src('made')).length];}}),
  can:[jnDtCan(items[0].note,ts),jnDtCan(items[3].note,ts),
       jnDtCan(items[2].note,src('due')),jnDtCan(items[2].note,src('day'))],
  set:[jnDtSetOp(items[0].note,src('due'),'2026-12-24'),
       jnDtSetOp(items[0].note,src('due'),''),
       jnDtSetOp(items[0].note,ts,'2026-12-03',td.prop,'2026-12-07'),
       jnDtSetOp(items[0].note,ts,undefined,td.prop,''),
       jnDtSetOp(items[1].note,ts,'')],
  seed:[jnDtSeed(src('due'),'2026-12-24'),jnDtSeed(ts,'2026-12-24')],
  tos:jnDtTos(ts).map(function(p){{return p.id;}}),
  none:jnDtTos(src('due')).length,
  pick:[jnDtSource('P',items,'f:task:due','').key,jnDtSource('P',items,'','').key,
        jnDtSource('P',[items[2]],'','').key,jnDtSource('P',items,'gone','').key],
  any:[jnDtAny('P',items),jnDtAny('P',[{{page:'P',note:{{id:'z',made:5}}}}])],
  days:jnDtDays('2026-12-30','2027-01-02')}}));
""")
    # the note's own Date, each type's date fields (a task's and a project's
    # Start and Due, a meeting's Date), then the two that are only shown
    assert out["keys"] == ["due", "f:meeting:date", "f:project:start",
                           "f:project:due", "f:task:start", "f:task:due",
                           "day", "made"]
    assert out["task"] == ["due", "f:task:start", "f:task:due", "day", "made"]
    # a date that is not one is none; a field only on its type's notes
    assert out["of"] == [["2026-11-30", "2026-12-01", "", 10],
                         ["", "", "", 0], ["", "", "2026-11-26", 0],
                         ["", "", "", 0]]
    assert out["can"] == [True, False, True, False]
    assert out["set"] == [
        {"k": "set", "ids": ["a"], "f": {"due": "2026-12-24T09:00", "told": None}},
        {"k": "set", "ids": ["a"], "f": {"due": None, "told": None}},
        {"k": "set", "ids": ["a"], "f": {"props": {"start": "2026-12-03",
                                                   "due": "2026-12-07"}}},
        {"k": "set", "ids": ["a"], "f": {"props": {"start": "2026-12-01"}}},
        {"k": "set", "ids": ["b"], "f": {"props": None}}]
    assert out["seed"] == [{"due": "2026-12-24"},
                           {"type": "task", "props": {"start": "2026-12-24"}}]
    assert out["tos"] == ["due"] and out["none"] == 0
    # the one asked for; else the first a shown note has; else Date
    assert out["pick"] == ["f:task:due", "due", "due", "due"]
    # Dates' door: a note with a date to show (not only when it was made)
    assert out["any"] == [True, False]
    assert out["days"] == 3


VIEWS = [{"id": "v", "name": "Roadmap", "view": "dates",
          "dt": {"mode": "timeline", "by": "f:task:start", "to": "due",
                 "zoom": "month", "x": 1}},
         {"id": "w", "name": "Month", "view": "dates",
          "dt": {"mode": "year", "by": "f:task", "to": "bad id!",
                 "zoom": "week"}},
         {"id": "x", "name": "Same day", "view": "dates", "dt": {"to": "-"}}]


@needs_js
def test_a_saved_view_keeps_dates_as_python_does():
    out = _run("console.log(JSON.stringify(jnViewsNorm(" + json.dumps(VIEWS)
               + ")));")
    want = [{"id": "v", "name": "Roadmap", "view": "dates",
             "dt": {"mode": "timeline", "by": "f:task:start", "to": "due",
                    "zoom": "month"}},
            {"id": "w", "name": "Month", "view": "dates"},
            {"id": "x", "name": "Same day", "view": "dates", "dt": {"to": "-"}}]
    assert out == want
    assert note_views({"nviews": VIEWS}) == want


@needs_js
def test_a_note_with_no_end_has_none():
    """What moving a bar writes as the end: nothing, where there was none."""
    out = _run("var to={id:'due'};console.log(JSON.stringify(["
               "jnDtEnd({props:{due:'2026-12-05'}},to),jnDtEnd({props:{}},to),"
               "jnDtEnd({},to),jnDtEnd({props:{due:'2026-12-05'}},null)]));")
    assert out == ["2026-12-05", "", "", ""]


def test_dates_is_wired():
    deck = assets.deck_js()
    assert "59m-notes-dates" in assets.DECK_PARTS
    board = lift_fn(deck, "jnBoard")
    assert "jnDates(list,B,dt,ps[0]);" in board
    # shown while a note has a date to show: on a notes page's Home, a tile
    assert "dates:!dtAny,gallery:!galAny," in board
    assert 'id="jn-vw-dates" type="button"\n                  data-view="dates"' \
        in assets.deck_html()
    # a drop is one jnDo: a day's chip, a bar moved or stretched
    assert "jnDo(g.page,[jnDtSetOp(g.note,src,to.d)]);" in lift_fn(deck, "jnDtDrag")
    line = lift_fn(deck, "jnDtLineDrag")
    assert "jnDo(g.page,[jnDtSetOp(g.note,src,a,to,to?b:undefined)]);" in line
    # the month's arrows say the months; a double-click begins a note there
    month = lift_fn(deck, "jnDtMonth")
    assert "jnBtn(bic('prev'),jnMonthName((m+11)%12)," in month
    assert "B.takeOpen('text',jnDtSeed(src,d));" in month
