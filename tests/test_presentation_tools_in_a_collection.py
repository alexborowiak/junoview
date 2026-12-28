"""Presentation tools in a collection.

Text boxes in colours, shapes and animations from the editor, and the
notebook's filters (plots, code, output, sections) on the collected cells.
A text box or shape is a box like any other: it is in the reading order,
kept clear of the other boxes and plays in with the rest, and one dropped
on a figure stays on it. All of the editor's shapes are available. Make as
presentation puts one onto the slide of what it lies on, and one on its own
is a slide of its own. The Filters' sections are the cells' own notebook
sections.

What it does in a browser is test_presentation_tools_in_a_browser.py. Here
the logic runs under the JS engine (both normalisers over the same raw
items, what rides what, the PASS with a box and its riders as one, a box
dropped onto another, Play's leaving, and the slides made, updated and
made back into a collection) and the wiring the canvas's rules ask of it is
pinned.
"""
from __future__ import annotations

import json
import re

import pytest

from helpers_js import effects_js, js_engine, lift_fn, lift_var, run_json
from junoview import assets
from junoview.notebook.deck_schema import DECK_KEYS, validate_deck
from junoview.notebook.presentations import (
    _COL_ANIM_FX,
    _COL_MOTIONS,
    _COL_SHAPES,
    _collection_box,
    as_presentations,
)
from test_collections import _node

ENGINE = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _col():
    return assets.load("js/deck/64-collections.js")


def _tools():
    return assets.load("js/deck/64d-presentation-tools.js")


def _play():
    return assets.load("js/deck/64c-canvas-play.js")


def test_it_is_a_deck_part_after_play():
    parts = assets.DECK_PARTS
    assert parts.index("64c-canvas-play") < parts.index(
        "64d-presentation-tools") < parts.index("99-boot")
    # nothing in it runs at load: functions and vars only
    body = re.sub(r"/\*.*?\*/", "", _tools(), flags=re.S)
    tops = [ln for ln in body.splitlines()
            if ln.startswith("  ") and not ln.startswith("   ") and ln.strip()]
    assert all(t.startswith(("  function ", "  var ", "  }")) for t in tops), \
        [t for t in tops if not t.startswith(("  function ", "  var ", "  }"))]


# ---- What is saved ----

_RAW = [
    {"id": "c", "k": "cell", "ref": "nb::fig", "src": "nb", "anim": "zoom",
     "motion": "pulse", "out": 1, "box": {"x": 24, "y": 24, "w": 464}},
    {"id": "n", "k": "note", "md": "# Hi", "anim": "type", "motion": "nope",
     "out": 2, "box": {"x": 24, "y": 600, "w": 100, "h": 10}},
    # a text box: its colours checked, upper case brought down
    {"id": "t", "k": "text", "md": "The **ridge**", "bgc": "#F0A848",
     "color": "#16202b", "anim": "type", "out": True,
     "on": {"id": "c", "x": 300.4, "y": 56.5},
     "box": {"x": 0, "y": 0, "w": 50, "h": 10}},
    {"id": "t2", "k": "text", "md": 7, "bgc": "red", "color": "#12345",
     "anim": "wobble", "box": {"x": 1, "y": 2, "w": 4500}},
    # shapes: each of the editor's, a made-up one, colours
    {"id": "s", "k": "shape", "shape": "ellipse", "color": "#e5484d",
     "fillc": "#FFFFFF", "motion": "spin",
     "on": {"id": "c", "x": -20, "y": 1e7},
     "box": {"x": 9, "y": 9, "w": 10, "h": 5}},
    {"id": "s2", "k": "shape", "shape": "blob", "fillc": "none",
     "box": {"x": 9, "y": 9, "w": 30, "h": 30}},
    # what may ride: not a box that is not there, not itself, not a rider
    {"id": "r1", "k": "shape", "shape": "star", "on": {"id": "gone", "x": 1, "y": 1}},
    {"id": "r2", "k": "shape", "shape": "star", "on": {"id": "r2", "x": 1, "y": 1}},
    {"id": "r3", "k": "shape", "shape": "star", "on": {"id": "t", "x": 1, "y": 1}},
    {"id": "r4", "k": "text", "md": "x", "on": {"id": "c", "x": "1", "y": 1}},
    # a cell or a note never rides, and a text box has nothing under it
    {"id": "c2", "k": "cell", "ref": "nb::x", "src": "nb",
     "on": {"id": "c", "x": 1, "y": 1},
     "meta": {"kind": "figure", "sec": "sec-2", "secT": "Data"}},
    {"id": "t3", "k": "text", "md": "u", "under": [{"k": "note", "md": "x"}]},
    # linked under an item, a text box or shape is no item
    {"id": "c3", "k": "cell", "ref": "nb::y", "src": "nb",
     "under": [{"id": "u1", "k": "text", "md": "no"},
               {"id": "u2", "k": "note", "md": "yes", "anim": "fade"}]},
]


def _js_norm(raw):
    js = _col()
    src = ("function splitRef(r){return [String(r).split('::')[0],r];}\n"
           "function deep(o){return JSON.parse(JSON.stringify(o));}\n"
           "function nsKey(a,b){return a+'::'+b;}\n"
           "function normRef(a){return a;}\nfunction embAbsorb(){}\n"
           # functions only: normPres runs these while the script is still
           # being evaluated, so they may read no var
           + "\n".join(lift_fn(js, f) for f in (
               "colId", "colFin", "colBoxMin", "colBoxNorm", "colPlayFxs",
               "colPlayDef", "colPlayNorm", "colShapeIds", "colAnimFxs",
               "colMotionIds", "colHex", "colIsFurn", "colNormItem",
               "colRideNorm", "colNorm"))
           + "\nvar p=" + json.dumps({"name": "B", "kind": "collection",
                                      "layout": "canvas", "items": raw})
           + ";\nconsole.log(JSON.stringify(colNorm(p,'nb')));\n")
    return _node(src)


@ENGINE
def test_text_boxes_shapes_and_animations_are_the_same_in_both_normalisers():
    js = _js_norm(_RAW)["items"]
    py = as_presentations([{"name": "B", "kind": "collection",
                            "layout": "canvas", "items": _RAW}])[0]["items"]
    assert js == py
    by = {it["id"]: it for it in py}
    # a box's own animations, the deck's own names
    assert by["c"]["anim"] == "zoom" and by["c"]["motion"] == "pulse"
    assert by["c"]["out"] == 1
    assert by["n"]["anim"] == "type" and "motion" not in by["n"]
    assert "out" not in by["n"]                       # 2 is no "leaves"
    # a text box: its words, its colours as '#rrggbb' in lower case
    t = by["t"]
    assert t == {"id": "t", "k": "text", "md": "The **ridge**",
                 "bgc": "#f0a848", "color": "#16202b",
                 "on": {"id": "c", "x": 300, "y": 57},
                 "box": {"x": 0, "y": 0, "w": 80, "h": 32},
                 "anim": "type", "out": 1}
    t2 = by["t2"]
    assert t2["md"] == "" and "bgc" not in t2 and "color" not in t2
    assert "anim" not in t2 and t2["box"]["w"] == 4000
    # a shape: the editor's, or a rectangle; a box as small as 24px
    s = by["s"]
    assert s["shape"] == "ellipse" and s["fillc"] == "#ffffff"
    assert s["box"] == {"x": 9, "y": 9, "w": 24, "h": 24}
    assert s["on"] == {"id": "c", "x": -20, "y": 1000000}
    assert s["motion"] == "spin"
    assert by["s2"]["shape"] == "rect" and "fillc" not in by["s2"]
    # what rides: a box that is there, not itself, not a rider itself
    for k in ("r1", "r2", "r3", "r4"):
        assert "on" not in by[k], k
    # a cell never rides; its section is kept, nothing else of meta's
    assert "on" not in by["c2"]
    assert by["c2"]["meta"] == {"kind": "figure", "sec": "sec-2",
                                "secT": "Data"}
    assert "under" not in by["t3"]
    assert [u["id"] for u in by["c3"]["under"]] == ["u2"]
    assert "anim" not in by["c3"]["under"][0]          # top level only
    for d in (py,):
        assert validate_deck({"name": "B", "kind": "collection",
                              "slides": [], "items": d}) == []


def test_a_box_is_as_small_as_its_kind_allows_on_both_sides():
    raw = {"x": 1, "y": 2, "w": 1, "h": 1}
    assert _collection_box(raw) == {"x": 1, "y": 2, "w": 200, "h": 80}
    assert _collection_box(raw, "text") == {"x": 1, "y": 2, "w": 80, "h": 32}
    assert _collection_box(raw, "shape") == {"x": 1, "y": 2, "w": 24, "h": 24}


def test_the_tables_are_the_editors_own():
    deck = assets.deck_js()
    shapes = re.findall(r"\['(\w+)',", re.search(
        r"var SHAPE_LIST=\[(.*?)\];", deck, re.S).group(1))
    ids = re.findall(r"'(\w+)'", lift_fn(_col(), "colShapeIds"))
    assert ids == shapes == list(_COL_SHAPES)
    assert len(ids) == 21                     # All of the editor's shapes
    seq = run_json(effects_js() + "console.log(JSON.stringify("
                   "SEQ_FX.map(function(f){return f[0];})));")
    fx = re.findall(r"'(\w+)'", lift_fn(_col(), "colAnimFxs"))
    assert fx == list(_COL_ANIM_FX) and set(fx) <= set(seq)
    assert "none" not in fx                   # None is no arrival
    mot = re.findall(r"\['(\w+)','", re.search(
        r"var MOTIONS=\[(.*?)\];", deck, re.S).group(1))
    assert re.findall(r"'(\w+)'", lift_fn(_col(), "colMotionIds")) \
        == mot == list(_COL_MOTIONS)
    # the colours on offer are the editor's Standard colours
    html = assets.load("html/deck.html")
    std = re.findall(r'data-c="(#[0-9a-f]{6})"', html.split(
        'id="fmt-txcol-menu"')[1].split("</div>")[0])
    paints = lift_fn(_tools(), "colPaints")
    for c in std:
        assert c in paints, c


def test_the_schema_and_the_format_name_them():
    row = [ln for ln in open("DECK-FORMAT.md", encoding="utf-8")
           .read().splitlines() if ln.startswith("| `items` |")][0]
    for word in ('{k: "text", md, bgc, color}',
                 '{k: "shape", shape, color, fillc}', "`on` {id, x, y}",
                 "rides", "`anim`", "`motion`", "`out`", "`type`",
                 "`sec`", "`secT`"):
        assert word in row, word
    assert "shape" in DECK_KEYS["items"][1] and "`on`" in DECK_KEYS["items"][1]


# ---- What rides what ----

_RIDE = ("var COL_W=464,COL_GAP=24,COL_SNAP=8;\n"
         "function colHt(cv,it){return (it.box&&it.box.h)||cv.hts[it.id]||200;}\n")


def _ride(body):
    both = _col() + "\n" + _tools()
    return _node(_RIDE + "\n".join(lift_fn(both, f) for f in (
        "colIsFurn", "colRideMap", "colRideOn", "colRideSync", "colPutAt",
        "colFurnSize", "colPair", "colApart", "colKeepApart"))
        + "\n" + body)


@ENGINE
def test_what_rides_a_box_and_where_it_lands():
    out = _ride(r"""
      var items=[{id:'F',k:'cell',box:{x:24,y:24,w:464}},
                 {id:'G',k:'cell',box:{x:600,y:24,w:464}},
                 {id:'T',k:'text',box:{x:300,y:80,w:200}},
                 {id:'S',k:'shape',box:{x:900,y:900,w:60,h:60}},
                 {id:'R',k:'shape',on:{id:'F',x:10,y:10},box:{x:0,y:0,w:40,h:40}}];
      var cv={model:{items:items},hts:{F:300,G:300,T:40},gone:{}};
      cv.ride=colRideMap(cv.model);
      var out={map:Object.keys(cv.ride.host),
        riders:cv.ride.riders.F.map(function(x){return x.id;})};
      // T lies over F (188 px) and G (0): it rides F, where it lies
      out.changed=colRideOn(cv,items[2]);out.T=items[2].on;
      // dropped on nothing, it stands on its own
      items[2].box.x=2000;out.free=[colRideOn(cv,items[2]),items[2].on||null];
      // over F and G, more of G: it rides G
      items[2].box={x:450,y:100,w:200};colRideOn(cv,items[2]);out.G=items[2].on;
      // a box riding no box takes no rider; a cell never rides
      out.cell=colRideOn(cv,items[0]);out.cellOn=items[0].on||null;
      // its place follows its host; put by hand, its place on it moves
      items[0].box.x=124;items[0].box.y=124;colRideSync(cv,items[4]);
      out.R=[items[4].box.x,items[4].box.y];
      colPutAt(cv,items[4],140,150);out.R2=[items[4].on.x,items[4].on.y];
      // a rider whose host has no place has none
      delete items[1].box;
      out.noPlace=colRideSync(cv,items[2]);
      console.log(JSON.stringify(out));
    """)
    assert out["map"] == ["R"] and out["riders"] == ["R"]
    assert out["changed"] is True
    assert out["T"] == {"id": "F", "x": 276, "y": 56}
    assert out["free"] == [True, None]
    assert out["G"] == {"id": "G", "x": -150, "y": 76}
    assert out["cell"] is False and out["cellOn"] is None
    assert out["R"] == [134, 134]
    assert out["R2"] == [16, 26]
    assert out["noPlace"] is False


@ENGINE
def test_a_box_and_what_rides_it_are_one_in_the_pass():
    """THE PASS sweeps a box and its riders as the rectangle that holds
    them: what a rider sticks out over is moved below it, and a push moves
    the box with its riders"""
    out = _ride(r"""
      function run(items,hts,pin){
        var cv={model:{items:items},hts:hts,gone:{}};
        cv.ride=colRideMap(cv.model);
        var by={};items.forEach(function(i){by[i.id]=i;});
        // drawn: every rider where its host is (colBoxStyle), then THE PASS
        items.forEach(function(i){colRideSync(cv,i);});
        colKeepApart(cv,by,null,pin);
        items.forEach(function(i){colRideSync(cv,i);});
        var o={};items.forEach(function(i){o[i.id]=[i.box.x,i.box.y];});
        return o;
      }
      var out={};
      // R sticks 60px out of F's foot, over B: B goes below R, not F
      out.sticks=run([{id:'F',k:'cell',box:{x:24,y:24,w:464}},
        {id:'R',k:'text',on:{id:'F',x:100,y:260},box:{x:0,y:0,w:200}},
        {id:'B',k:'cell',box:{x:24,y:352,w:464}}],{F:300,R:100,B:100});
      // A grows over F: F goes down, and R with it
      out.pushed=run([{id:'A',k:'cell',box:{x:24,y:24,w:464}},
        {id:'F',k:'cell',box:{x:24,y:248,w:464}},
        {id:'R',k:'shape',on:{id:'F',x:30,y:40},box:{x:0,y:0,w:60,h:60}}],
        {A:400,F:200});
      // a rider you put down holds its host where it is: what it sticks
      // out over goes below the two of them, from above too
      out.held=run([{id:'F',k:'cell',box:{x:24,y:24,w:464}},
        {id:'B',k:'cell',box:{x:24,y:200,w:464}},
        {id:'R',k:'shape',on:{id:'B',x:0,y:-40},box:{x:0,y:0,w:60,h:60}}],
        {F:150,B:100},{R:2});
      console.log(JSON.stringify(out));
    """)
    s = out["sticks"]
    assert s["F"] == [24, 24] and s["R"] == [124, 284]
    assert s["B"][1] >= 284 + 100 + 24                # below the rider
    p = out["pushed"]
    assert p["F"][1] >= 24 + 400 + 24
    assert p["R"] == [p["F"][0] + 30, p["F"][1] + 40]  # carried
    h = out["held"]
    assert h["B"] == [24, 200] and h["R"] == [24, 160]
    assert h["F"][1] >= 300 + 24              # below B and what rides it


@ENGINE
def test_play_takes_away_a_box_that_leaves_as_the_next_comes():
    got = _node(lift_fn(_play(), "colPlayGoneOf") + r"""
      var o={a:1,c:1};
      console.log(JSON.stringify([
        colPlayGoneOf(['a'],o), colPlayGoneOf(['a','b'],o),
        colPlayGoneOf(['a','b','c'],o), colPlayGoneOf(['a','b','c','d'],o),
        colPlayGoneOf([],o)]));
    """)
    assert got == [[], ["a"], ["a"], ["a", "c"], []]


# ---- Onto the slides, and back ----

def _cps(body):
    from test_collection_to_slides import _run
    return _run(effects_js() + body)


_MODEL = r"""
  var model={name:'Board',kind:'collection',layout:'canvas',items:[
    cell('a','nb::fig1','Figure one',{box:{x:24,y:24,w:464},anim:'zoom',
      motion:'pulse'}),
    {id:'t',k:'text',md:'The **ridge**',bgc:'#f0a848',
      on:{id:'a',x:232,y:64},box:{x:0,y:0,w:116},anim:'fade',out:1},
    {id:'s',k:'shape',shape:'ellipse',color:'#e5484d',fillc:'#ffffff',
      on:{id:'a',x:0,y:200},box:{x:0,y:0,w:232,h:100},motion:'spin'},
    note('n','# A note\n\nwords'),
    {id:'h',k:'text',md:'# Part 2',bgc:'#0e1926',anim:'slide'},
    {id:'z',k:'shape',shape:'star'}]};
"""


@ENGINE
def test_what_rides_a_box_goes_onto_its_slide_and_alone_is_a_slide():
    out = _cps(_MODEL + r"""
      var d=make(model,['a','n','h','z'],{under:'notes',title:false});
      var s=byCi(d,'a');
      console.log(JSON.stringify({cis:cis(d),
        a:s.annots.map(function(x){return {k:x.k,cr:x.cr,ci:x.ci,x:x.x,
          y:x.y,w:x.w,h:x.h,shape:x.shape||null,bgc:x.bgc||null,
          color:x.color||null,fill:x.fill||0,fillc:x.fillc||null,md:x.md||0,
          text:x.text||null,anim:x.anim||null,out:x.out||null,
          motion:x.motion||null,size:x.size||null,cs:!!x.cs};}),
        trans:s.trans||null,
        h:byCi(d,'h'),z:byCi(d,'z'),known:d.col.known}));
    """)
    # one slide a box -- not one for what rides it
    assert out["cis"] == ["a", "n", "h", "z"]
    rows = {x["cr"]: x for x in out["a"]}
    frame = rows["cell"]
    t, s = rows["tbox"], rows["shape"]
    # placed where it lies on the figure, at one scale: the ring is the
    # picture's left half (on.x 0, 232 of 464 wide), the words start where
    # it ends and are half its width -- and the picture, drawn whole and
    # centred in its frame, is inside the frame
    assert t["ci"] == "t" and t["md"] == 1 and t["text"] == "The **ridge**"
    assert t["bgc"] == "#f0a848" and t["color"] == "#16202b"   # reads on it
    assert s["ci"] == "s" and s["shape"] == "ellipse" and s["k"] == "rect"
    assert s["color"] == "#e5484d" and s["fill"] == 1
    assert s["fillc"] == "#ffffff"
    assert abs(t["x"] - (s["x"] + s["w"])) < 0.05
    assert abs(t["w"] - s["w"] / 2) < 0.05
    pic = abs((frame["x"] + frame["w"] / 2) - (s["x"] + s["w"])) < 0.05
    assert pic                          # centred: the ring's right edge
    assert frame["x"] - 0.05 <= s["x"] and s["x"] + 2 * s["w"] <= \
        frame["x"] + frame["w"] + 0.05
    assert frame["y"] <= t["y"] < frame["y"] + frame["h"] / 2
    assert t["cs"]                     # linked: Update takes its words
    # the box's own way in is its slide's; its movement its frame's
    assert out["trans"] == "zoom" and frame["motion"] == "pulse"
    # a rider with an entrance comes on a click of its own, and leaves on
    # the next; one with only a movement is there from the start, moving
    assert t["anim"] == {"type": "fade", "order": 1} and t["out"] == 2
    assert s["anim"] is None and s["motion"] == "spin"
    # a text box on its own: a slide of its own, its words, its fill
    h = out["h"]
    assert h["trans"] == "push"
    ha = h["annots"][0]
    assert ha["cr"] == "tbox" and ha["bgc"] == "#0e1926"
    assert ha["color"] == "#ffffff" and ha["text"] == "# Part 2"
    z = out["z"]["annots"][0]
    assert z["k"] == "rect" and z["shape"] == "star" and z["cr"] == "shape"
    # every box the deck has taken, riders too: Update calls only others new
    assert set(out["known"]) == {"a", "t", "s", "n", "h", "z"}


@ENGINE
def test_update_puts_a_new_rider_on_its_box_slide_and_takes_its_words():
    out = _cps(_MODEL + r"""
      var d=make(model,['a','n'],{under:'notes',title:false});
      var m2=deep(model);
      m2.items.splice(1,0,{id:'t9',k:'text',md:'New',bgc:'#39a9c0',
        on:{id:'n',x:10,y:10},box:{x:0,y:0,w:120}});
      m2.items.forEach(function(it){if(it.id==='t') it.md='The ridge, moved';});
      var diff=cpsDiff(d,m2);
      var did=cpsApply(d,m2,diff,{},build);
      var sn=byCi(d,'n'),sa=byCi(d,'a');
      console.log(JSON.stringify({ridden:diff.ridden,
        fresh:diff.fresh.map(function(i){return i.id;}),
        did:did,n:sn.annots.map(function(x){return [x.cr,x.ci,x.text||null];}),
        t:sa.annots.filter(function(x){return x.ci==='t';})[0].text}));
    """)
    assert [r["id"] for r in out["ridden"]] == ["t9"]
    assert out["fresh"] == []           # not a slide of its own
    assert out["did"]["ridden"] == 1
    assert ["tbox", "t9", "New"] in out["n"]
    assert out["t"] == "The ridge, moved"


@ENGINE
def test_make_as_collection_brings_shapes_and_filled_text_boxes_back():
    out = _cps(r"""
      var deck={name:'Talk',slides:[{layout:'blank',annots:[
        {k:'text',x:5,y:4,w:90,text:'Blocking',style:'title'},
        {k:'cell',x:10,y:20,w:60,h:60,ref:'nb::fig1'},
        {k:'rect',shape:'ellipse',x:40,y:50,w:15,h:10,color:'#e5484d',
          anim:{type:'zoom',order:1},motion:'pulse'},
        {k:'text',x:20,y:25,w:20,text:'Here',bgc:'#f0a848',
          anim:{type:'fade',order:2},out:3},
        {k:'text',x:75,y:30,w:20,text:'Plain words'},
        {k:'rect',x:80,y:80,w:10,h:10}]}]};
      var built=cpsFromDeck(deck,function(){return {kind:'figure'};});
      console.log(JSON.stringify(built));
    """)
    items = out["items"]
    kinds = [(i["k"], i.get("shape")) for i in items]
    assert kinds == [("cell", None), ("text", None), ("shape", "ellipse"),
                     ("note", None), ("shape", "rect")] or kinds == [
        ("cell", None), ("shape", "ellipse"), ("text", None),
        ("note", None), ("shape", "rect")]
    cell = items[0]
    by = {i["k"] + (i.get("shape") or ""): i for i in items}
    ring, here = by["shapeellipse"], by["text"]
    # each rides the figure it lies on, where it lies on it
    assert ring["on"]["id"] == cell["id"] and here["on"]["id"] == cell["id"]
    assert ring["on"]["x"] == round((40 - 10) / 60 * 464)
    assert ring["box"]["w"] == round(15 / 60 * 464)
    assert ring["color"] == "#e5484d" and ring["anim"] == "zoom"
    assert ring["motion"] == "pulse"
    assert here["bgc"] == "#f0a848" and here["md"] == "Here"
    assert here["anim"] == "fade" and here["out"] == 1
    # a box of words with no fill is a note, as before; a shape on no
    # figure stands on its own, the editor's coral line
    assert by["note"]["md"] == "Plain words"
    free = by["shaperect"]
    assert "on" not in free and free["color"] == "#ff6b57"
    crs = sorted(ln["cr"] for ln in out["links"] if "cr" in ln)
    assert crs.count("shape") == 2 and crs.count("tbox") == 1
    # and both normalisers keep what it made
    py = as_presentations([{"name": "C", "kind": "collection",
                            "items": items}])[0]["items"]
    assert [i["id"] for i in py] == [i["id"] for i in items]
    assert py[[i["id"] for i in py].index(ring["id"])]["on"] == ring["on"]


# ---- The cells' own sections ----

@ENGINE
def test_the_sections_are_the_cells_own_in_reading_order():
    out = _node(r"""
      function cardEl(r){return r==='nb::old'?{dataset:{secid:'s9'},
        closest:function(){return {querySelector:function(){
          return {textContent:' Old one '};}};}}:null;}
    """ + "\n".join(lift_fn(_col() + _tools(), f) for f in (
        "colIsFurn", "colSecOf", "colSecList", "colSecId")) + r"""
      var m={items:[
        {id:'a',k:'cell',ref:'nb::x',src:'nb',meta:{sec:'s1',secT:'Data'}},
        {id:'b',k:'note',md:'hi'},
        {id:'c',k:'cell',ref:'nb::y',src:'nb',meta:{sec:'s2',secT:'Maps'},
          under:[{id:'u',k:'cell',ref:'nb::z',src:'nb',meta:{sec:'s1'}}]},
        {id:'t',k:'text',md:'x'},
        {id:'d',k:'cell',ref:'nb::old',src:'nb'},
        {id:'e',k:'cell',ref:'other::q',src:'other'}]};
      console.log(JSON.stringify({list:colSecList(m),
        ids:m.items.map(colSecId)}));
    """)
    assert out["list"] == [
        {"sid": "nb§s1", "title": "Data, nb"},
        {"sid": "nb§s2", "title": "Maps, nb"},
        {"sid": "nb§s9", "title": "Old one, nb"},
        {"sid": "other§", "title": "Everything, other"},
        {"sid": "col", "title": "Your notes"}]
    assert out["ids"] == ["nb§s1", "col", "nb§s2", "col",
                          "nb§s9", "other§"]


def test_apply_to_reaches_a_collection():
    app = assets.app_js()
    sids = lift_fn(app, "allSids")
    assert "if(sh.secList) sidMemo=sh.secList().map(function(s){return s.sid;});" \
        in sids
    assert "if(sh&&sh.secList) return sh.secList().map(" in lift_fn(app, "scopeTree")
    assert "sc.hidden=isTrace&&!(sh&&sh.secList);" in lift_fn(
        app, "renderFilterExtras")
    # a section gained while every one was picked joins the pick
    assert "if(!kn[id]&&all) secScope[fkey(stem,id)]=1;" in lift_fn(app, "seedScope")
    # the collection's one <section> stays for its text boxes and shapes
    assert "if(allGone&&sec.hasAttribute('data-keep')) allGone=false;" in app
    col = _col()
    render = lift_fn(col, "colRender")
    assert "sh.secList=function(){return colSecList(model);};" in render
    assert "if(A.invalidateSids) A.invalidateSids();" in render
    assert "if(items.some(colIsFurn)) sec.setAttribute('data-keep','');" in render
    assert "c.dataset.col=it.id;c.dataset.secid=colSecId(it);" in lift_fn(
        col, "colCellCard")
    # collected: the section it is in, kept with it
    item = lift_fn(col, "colItemFromCard")
    assert "meta.sec=sec;" in item and "meta.secT=" in item


# ---- The canvas's rules ---------------------------------------------------------

def test_a_text_box_or_shape_is_no_card_the_filters_hide():
    tools = _tools()
    card = lift_fn(tools, "colFurnCard")
    assert "c.className='col-card col-fx '" in card
    assert "'card " not in card and "card in" not in card


def test_the_doors_are_words_and_icons():
    tools = _tools()
    doors = lift_fn(tools, "colFurnDoors")
    assert "colBtn(bic('text'),'Add text'," in doors
    assert "colBtn(bic('shapes'),'Add a shape'," in doors
    on = lift_fn(tools, "colFurnDoorsOn")
    for icon, word in (("pen", "Edit"), ("palette", "Colour"),
                       ("shapes", "Shape")):
        assert f"colBtn(bic('{icon}'),'{word}'," in on, word
    assert "colBtn(bic('appear'),'Animate'," in lift_fn(tools, "colAnimDoor")
    col = _col()
    assert "colFurnDoors(tools,model);" in lift_fn(col, "colRender")
    bar = lift_fn(col, "colBar")
    assert "if(top&&colIsCanvas(model)) colAnimDoor(bar,model,it);" in bar
    help_ = assets.load("html/help.html")
    for w in ('<i data-ic="text"></i> Add text', "Add a shape",
              '<i data-ic="appear"></i> Animate', "rides", "Apply to"):
        assert w in help_, w


def test_a_rider_follows_its_box_everywhere_the_box_goes():
    col = _col()
    # one place every box is drawn from: what rides it is drawn there too
    style = lift_fn(col, "colBoxStyle")
    assert "var placed=colRideSync(cv,it);" in style
    assert "colRideBoxes(cv,it.id).forEach(function(x){colBoxStyle(cv,x[0],x[1]);});" \
        in style
    wire = lift_fn(col, "colCanvasWire")
    # held with its box while dragged, put there by colPutAt
    assert "rs:colRideBoxes(cv,it.id)" in wire
    assert "colHold(x[0],{transform:tr,zIndex:s.rz[i]});" in wire
    assert "colPutAt(cv,s.it,s.nx,s.ny);" in wire
    # moved by its face, as a card by its head
    assert wire.count("'.cardhead,.col-face'") == 2
    # The PASS takes a box and its riders as one; a drop rides
    assert "if(R.host[it.id]&&R.host[it.id].box) return;" in lift_fn(
        col, "colKeepApart")
    assert "if(!o.wo&&colRideOn(cv,it)){" in lift_fn(col, "colOver")
    # Arrange arranges the boxes, and what rides them comes along
    assert "&&!rides(it)" in lift_fn(col, "colArrange")
    # and is placed with its box, never by the masonry
    assert "&&!(R&&R.host[it.id]);" in lift_fn(col, "colPending")


def test_play_reads_a_boxs_own_animations():
    play = _play()
    assert "function colPlayFxOf(cv,it){return colAnimOf(cv,it);}" in play
    fx = lift_fn(play, "colPlayFx")
    assert "if(fx==='type'){" in fx and "colPlayType(g,face,it)" in fx
    assert "fx='fade';" in fx                # Typewriter on a figure
    typ = lift_fn(play, "colPlayType")
    # nothing moves while its words are typed: its height held
    assert "colHold(g,{minHeight:g.offsetHeight+'px'});" in typ
    assert "fxer().play(face,{t:x.t,s:x.s,key:g})" in typ
    mv = lift_fn(play, "colPlayMove")
    assert "g.classList.add('an-move-'+it.motion);" in mv
    assert "colPlayLeave(cv,r.seq);" in lift_fn(play, "colPlayGo")
    css = assets.app_css()
    assert ".col-view.col-playing .col-box.col-left{" in css
    assert "animation:anIn-fade .3s ease reverse forwards;" in css
    assert "@keyframes anIn-fade{" in assets.deck_css()
    assert ".col-box.col-rider{z-index:5;}" in css
    assert ".col-box:hover>.col-fbar,.col-box:focus-within>.col-fbar{" in css


def test_undo_reaches_what_rides_what():
    col = _col()
    restore = lift_fn(col, "colHistRestore")
    assert "if(no) it.on=no; else delete it.on;" in restore
    assert "cv.ride=colRideMap(pres);" in restore
    assert "(k==='box'||k==='fold'||k==='on')" in lift_fn(col, "colSansBoxes")
    # Remove lets what rode it stand, and its Undo puts it back on
    rm = lift_fn(col, "colRemove")
    assert "if(x.on&&x.on.id===id){rode.push([x.id,x.on]);delete x.on;}" in rm
    assert "if(x&&!x.on) x.on=r[1];" in rm


def test_no_table_a_normaliser_reads_is_a_var():
    """normPres runs while the script is still being evaluated, so what
    colNormItem and colNorm read must be hoisted functions"""
    for f in ("colNormItem", "colRideNorm", "colBoxNorm"):
        body = lift_fn(_col(), f)
        for v in re.findall(r"\b(COL_[A-Z_]+)\b", body):
            pytest.fail(f"{f} reads the var {v}")
    assert lift_var
