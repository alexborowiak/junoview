"""A canvas collection plays its boxes in.

Builds happen on the canvas itself, with an option for the view to follow the
animations (it travels to each box as it arrives). Play is a click or by
itself, as a choice. The whole canvas has one entrance, taken from the
deck's own. Follow glides at the zoom you set. It plays in place, in the
collection's tab.

What it does in a browser is test_canvas_play_in_a_browser.py. Here the step
(which box comes, which goes) and the two normalisers run under the JS
engine, and the wiring the canvas's rules ask of it is pinned.
"""
from __future__ import annotations

import json
import re

import pytest

from helpers_js import effects_js, js_engine, lift_fn
from junoview import assets
from junoview.notebook.deck_schema import DECK_KEYS, validate_deck
from junoview.notebook.presentations import _collection_play, as_presentations
from test_collections import _node


def _play():
    return assets.load("js/deck/64c-canvas-play.js")


def _col():
    return assets.load("js/deck/64-collections.js")


def test_it_is_a_deck_part_after_the_canvas():
    parts = assets.DECK_PARTS
    assert parts.index("64-collections") < parts.index("64b-collection-slides") \
        < parts.index("64c-canvas-play") < parts.index("99-boot")
    # nothing in it runs at load: functions and the one shell it plays
    body = re.sub(r"/\*.*?\*/", "", _play(), flags=re.S)
    tops = [ln for ln in body.splitlines()
            if ln.startswith("  ") and not ln.startswith("   ") and ln.strip()]
    assert all(t.startswith(("  function ", "  var ", "  }")) for t in tops), \
        [t for t in tops if not t.startswith(("  function ", "  var ", "  }"))]


# ---- The step --------------------------------------------------------------

def _step(cases):
    """run colPlayStep over (order, seq, k, id) cases, as the page does"""
    src = (lift_fn(_play(), "colPlayStep") + "\nvar C=" + json.dumps(cases)
           + ";\nconsole.log(JSON.stringify(C.map(function(c){"
           "return colPlayStep(c[0],c[1],c[2],c[3]);})));\n")
    return _node(src)


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_step_brings_boxes_in_and_takes_them_away():
    o = ["a", "b", "c", "d"]
    got = _step([
        [o, [], "next", None],
        [o, ["a", "b", "c"], "next", None],
        [o, ["a", "b", "c", "d"], "next", None],     # the end: nothing
        [o, ["a", "b", "c"], "back", None],
        [o, [], "back", None],                       # the start: nothing
        [o, ["a"], "all", None],
        [o, ["a", "c"], "none", None],
        [o, [], "to", "c"],                          # an outline row
        [o, ["a", "b"], "to", "b"],                  # come already
        [o, ["a"], "", None],                        # where it has got to
    ])
    nxt, nxt4, end, back, back0, al, none, to, toseen, here = got
    assert nxt["arrive"] == "a" and nxt["seq"] == ["a"]
    assert (nxt["n"], nxt["of"]) == (1, 4)
    assert nxt4["arrive"] == "d" and nxt4["n"] == 4
    assert end["arrive"] is None and end["seq"] == o and end["n"] == 4
    assert back["drop"] == ["c"] and back["seq"] == ["a", "b"]
    assert back["arrive"] is None and back["n"] == 2
    assert back0["drop"] == [] and back0["n"] == 0
    assert al["add"] == ["b", "c", "d"] and al["n"] == 4
    assert al["arrive"] is None          # shown at once, no entrance
    assert none["drop"] == ["a", "c"] and none["seq"] == [] and none["n"] == 0
    # every box before it at once, and it plays in
    assert to["add"] == ["a", "b"] and to["arrive"] == "c"
    assert to["seq"] == ["a", "b", "c"] and to["n"] == 3
    assert toseen["arrive"] is None and toseen["add"] == []
    assert here == {"seq": ["a"], "add": [], "drop": [], "arrive": None,
                    "n": 1, "of": 4}


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_box_the_filters_hide_keeps_its_place_in_the_play():
    full = ["a", "b", "c", "d"]
    shown = ["a", "c", "d"]              # b hidden by the Filters
    nxt, back, again, to_hidden = _step([
        [shown, ["a"], "next", None],    # b is skipped: c comes
        [shown, ["a", "b", "c"], "back", None],
        [full, ["a", "b"], "", None],    # b shown again: it had come
        [shown, [], "to", "b"],          # a hidden box's row: nothing
    ])
    assert nxt["arrive"] == "c" and nxt["n"] == 2 and nxt["of"] == 3
    # back takes the last that came of those on show; b keeps its place
    assert back["drop"] == ["c"] and back["seq"] == ["a", "b"]
    assert back["n"] == 1
    assert again["n"] == 2 and again["of"] == 4
    assert to_hidden["arrive"] is None and to_hidden["seq"] == []


# ---- What is saved ----

_RAW_PLAYS = [
    None, "fade", [], [1], {},
    {"fx": "rise", "st": "click", "w": 1.5, "follow": 0},   # all defaults
    {"fx": "fade"}, {"fx": "appear"}, {"fx": "zoom"}, {"fx": "slide"},
    {"fx": "turn"},
    {"fx": "type"}, {"fx": "none"}, {"fx": "wobble"}, {"fx": 3},
    {"st": "after"}, {"st": "with"}, {"st": "click"},
    {"w": 0.25}, {"w": 0.24}, {"w": 3}, {"w": 100}, {"w": 0}, {"w": -4},
    {"w": "2"}, {"w": True}, {"w": None},
    {"follow": 1}, {"follow": True}, {"follow": 1.0}, {"follow": 2},
    {"follow": "1"}, {"follow": 0}, {"follow": False},
    {"fx": "slide", "st": "after", "w": 0.5, "follow": 1, "extra": 9},
]


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_how_it_plays_is_the_same_in_both_normalisers():
    js = _col()
    # functions only: normPres runs this while the script is still being
    # evaluated, so it may read no var further down, or a collection with a
    # `play` would stop the editor loading at the next reload. Lifted alone,
    # a var read throws here
    got = _node("\n".join(lift_fn(js, f) for f in (
        "colFin", "colPlayFxs", "colPlayDef", "colPlayNorm"))
        + "\nvar raw=" + json.dumps(_RAW_PLAYS) + ";\n"
        + "console.log(JSON.stringify(raw.map(colPlayNorm)));\n")
    py = [_collection_play(p) for p in _RAW_PLAYS]
    assert got == py
    want = dict(zip(map(json.dumps, _RAW_PLAYS), py, strict=True))

    def w(p):
        return want[json.dumps(p)]
    assert w(None) is None and w("fade") is None and w([]) is None
    assert w({}) is None
    # a default is never written down: a collection that never chose one
    # carries no `play`, byte for byte as before
    assert w({"fx": "rise", "st": "click", "w": 1.5, "follow": 0}) is None
    for fx in ("fade", "appear", "zoom", "slide", "turn"):
        assert w({"fx": fx}) == {"fx": fx}
    # the deck's own entrances that make sense for a box: Typewriter is
    # for words, None is no arrival, a movement is not an entrance
    for fx in ("type", "none", "wobble", 3):
        assert w({"fx": fx}) is None
    assert w({"st": "after"}) == {"st": "after"}
    assert w({"st": "with"}) is None and w({"st": "click"}) is None
    assert w({"w": 0.25}) == {"w": 0.3}       # a tenth, half up
    assert w({"w": 0.24}) == {"w": 0.2}
    assert w({"w": 3}) == {"w": 3}
    assert w({"w": 100}) == {"w": 20} and w({"w": 0}) == {"w": 0.2}
    assert w({"w": -4}) == {"w": 0.2}
    for bad in ("2", True, None):
        assert w({"w": bad}) is None
    for yes in (1, True, 1.0):
        assert w({"follow": yes}) == {"follow": 1}
    for no in (2, "1", 0, False):
        assert w({"follow": no}) is None
    assert w({"fx": "slide", "st": "after", "w": 0.5, "follow": 1,
              "extra": 9}) == {"fx": "slide", "st": "after", "w": 0.5,
                               "follow": 1}
    # NaN and Infinity are no seconds (json.loads lets them in)
    assert _collection_play({"w": float("nan")}) is None
    assert _collection_play({"w": float("inf")}) is None


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_store_keeps_how_it_plays():
    js = _col()
    p = {"name": "Board", "kind": "collection", "layout": "canvas",
         "play": {"fx": "fade", "st": "after", "w": 2.04, "follow": True},
         "items": [{"id": "a", "k": "note", "md": "hi"}]}
    src = ("function splitRef(r){return [null,String(r)];}\n"
           "function deep(o){return JSON.parse(JSON.stringify(o));}\n"
           "function nsKey(a,b){return a+'::'+b;}\n"
           "function normRef(a){return a;}\nfunction embAbsorb(){}\n"
           + "\n".join(lift_fn(js, f) for f in (
               "colId", "colFin", "colBoxNorm", "colPlayFxs", "colPlayDef",
               "colPlayNorm", "colNormItem", "colNorm",
               # what colNormItem and colNorm ask of their part
               "colBoxMin", "colShapeIds", "colAnimFxs", "colMotionIds",
               "colHex", "colRideNorm", "colIsFurn"))
           + "\nvar p=" + json.dumps(p) + ";\nvar q=deep(p);delete q.play;\n"
           + "console.log(JSON.stringify([colNorm(p,'nb'),colNorm(q,'nb')]));\n")
    js_kept, js_none = _node(src)
    want = {"fx": "fade", "st": "after", "w": 2, "follow": 1}
    assert js_kept["play"] == want
    assert "play" not in js_none
    py = as_presentations([p, {**p, "name": "Plain", "play": None}])
    assert py[0]["play"] == want
    assert "play" not in py[1]
    assert validate_deck(py[0]) == []


def test_the_schema_and_the_format_name_it():
    assert DECK_KEYS["play"][0] is dict
    fmt = open("DECK-FORMAT.md", encoding="utf-8").read()
    row = [ln for ln in fmt.splitlines() if ln.startswith("| `play` |")]
    assert len(row) == 1
    for word in ("`fx`", "`st`", "`after`", "`w`", "`follow`",
                 "`appear`", "`fade`", "`rise`", "`zoom`", "`slide`",
                 "`turn`", "reading order"):
        assert word in row[0], word


def test_undo_reaches_how_it_plays():
    decks = assets.load("js/deck/10-decks.js")
    state = lift_fn(decks, "histState")
    # in the snapshot, or a change of it pushes no step and Ctrl+Z takes back
    # the one before
    assert "play:(isColPres(pres)&&pres.play)||undefined," in state
    restore = lift_fn(_col(), "colHistRestore")
    assert ("var pl=colPlayNorm(d.play); if(pl) pres.play=pl; "
            "else delete pres.play;") in restore
    # undone in place, the row's Follow and an open menu say so
    assert "colPlaySync(sh);" in restore
    # a choice is one undo step, kept quietly: nothing is drawn again
    assert "colSaveQuiet(model,true);" in lift_fn(_play(), "colPlaySet")


# ---- The deck's own vocabulary -----------------------------------------------

def test_the_entrances_are_the_decks_own():
    js = assets.deck_js()
    fxs = re.search(r"function colPlayFxs\(\)\{return \[([^\]]*)\];\}", js)
    fxs = re.findall(r"'(\w+)'", fxs.group(1))
    assert fxs == ["appear", "fade", "rise", "zoom", "slide", "turn"]
    css = assets.deck_css()
    names = _node(effects_js() + f"""
      console.log(JSON.stringify({json.dumps(fxs)}.map(function(t){{
        var f=fxDef(t);
        return [f.a,f.s,fxCss({{t:t,d:'',s:f.s,out:0}})];}})));""")
    for fx, (name, secs, how) in zip(fxs, names, strict=True):
        assert name, fx                          # the gallery's own name
        if fx == "appear":
            assert secs == 0 and how == ""       # there at once
            continue
        assert how.startswith(f"anIn-{fx} {secs}s "), (fx, how)
        assert f"@keyframes anIn-{fx}{{" in css, fx
    play = _play()
    # the box has the deck's entrance, for the length the deck plays it
    fx = lift_fn(play, "colPlayFx")
    assert "fxDress(g,null,x);" in fx
    assert "g.style.animation=fxCss(x);" in fx
    assert "fxShed(g);" in lift_fn(play, "colPlayUnfx")
    # named and drawn as the effect gallery names and draws them
    assert "row(fxIcon(fx),fxName(fx),'menuitemradio'," in play


def test_reduced_motion_is_the_decks_answer():
    play = _play()
    arrive = lift_fn(play, "colPlayArrive")
    assert "calm=!motionOK()" in arrive
    # no entrance, and the view jumps instead of gliding; the box's own
    # entrance, when it has one
    assert "var sec=fx&&!calm?colPlayFx(g,colPlayFxOf(cv,it),it):0;" \
        in arrive
    assert "colBringIntoView(cv.name,id,{quiet:true,instant:calm});" in arrive
    # and Play options says so rather than offering what does nothing
    menu = lift_fn(play, "colPlayMenu")
    assert "if(!motionOK()){" in menu and "col-pm-calm" in menu


def test_follow_goes_through_the_one_door():
    """colBringIntoView (SemCollect.show) is the one way anything shows you
    an item: the play travels through it and nothing else"""
    play = _play()
    code = re.sub(r"/\*.*?\*/", "", play, flags=re.S)
    assert "colBringIntoView(" in code
    for other in ("scrollIntoView", ".scrollTo(", "scrollTop=", "scrollLeft="):
        assert other not in code, other
    assert "play:colPlayDo" in _col()


# ---- The canvas's rules ------------------------------------------------------

def test_nothing_moves_while_it_plays():
    css = assets.app_css()
    # a box yet to come is only not drawn: its place and height stay, and
    # paper prints the whole feed
    assert ("@media screen{\n  .col-view.col-playing "
            ".col-box:not(.col-got){visibility:hidden;}\n}") in css
    col = _col()
    wire = lift_fn(col, "colCanvasWire")
    # no press, drag, size, nudge or corner while it plays
    assert wire.count("colPlaying(cv.sh)") == 3
    assert "box=null;t=view;" in wire          # a head pans instead
    # a class on the box itself, or on the view, is no change the canvas
    # measures for (WHAT CHANGED)
    assert "if(b&&b!==t){" in lift_fn(col, "colChanged")
    # the play's own writes to a box are those two classes and the deck's
    # entrance: no other style of a box (`g`), and no box of the model
    play = re.sub(r"/\*.*?\*/", "", _play(), flags=re.S)
    assert re.findall(r"g\.style\.(\w+)", play) == ["animation"]
    assert "].style" not in play
    assert "it.box" not in play.replace("it&&it.box", "")


def test_the_doors_are_words_and_icons():
    play = _play()
    doors = lift_fn(play, "colPlayDoors")
    assert "colBtn(bic('play'),'Play'," in doors
    assert "colBtn(bic('appear'),'Play options'," in doors
    assert "setAttribute('data-short','Options')" in doors
    bar = lift_fn(play, "colPlayBar")
    for icon, word in (("prev", "Back"), ("next", "Next"), ("route", "Follow"),
                       ("eye", "Show all"), ("stop", "Stop")):
        assert f"colBtn(bic('{icon}'),'{word}'," in bar, word
    # only the zoom and Fit all stay on the row while it plays
    tools = lift_fn(_col(), "colCanvasTools")
    assert tools.count("dataset.play='keep'") == 2
    assert "colPlayDoors(tools,sh,now);" in tools
    assert "<b><i data-ic=\"play\"></i> Play</b>" in assets.load(
        "html/help.html")


def test_it_ends_when_the_tab_does():
    play = _play()
    assert "document[f]('sem:activate',colPlayLeft);" in play
    assert "if(!colPlayOnScreen(sh)){colPlayStop(sh);return;}" in \
        lift_fn(play, "colPlayKey")
    drawn = lift_fn(play, "colPlayDrawn")
    assert "if(!cv){colPlayStop(sh);return;}" in drawn
    assert "colPlayDrawn(sh,cv);" in lift_fn(_col(), "colRender")


def test_a_box_keeps_its_speaker_notes_and_nothing_else_does():
    """`say` on a top-level box survives the Python normaliser and the JS
    one; blank notes, and notes on what is linked under a box, go"""
    from junoview.notebook.presentations import _collection_item
    top = _collection_item({"id": "a", "ref": "nb::c1", "say": "Hello\nthere",
                            "under": [{"id": "b", "ref": "nb::c2",
                                       "say": "no"}]}, True)
    assert top["say"] == "Hello\nthere" and "say" not in top["under"][0]
    assert "say" not in _collection_item({"id": "c", "k": "note", "md": "x",
                                          "say": "  "}, True)
    assert len(_collection_item({"id": "d", "k": "note", "md": "",
                                 "say": "x" * 5000}, True)["say"]) == 4000
    cols = assets.load("js/deck/64-collections.js")
    assert (r"if(typeof it.say==='string'&&/\S/.test(it.say)) "
            "o.say=it.say.slice(0,4000);") in cols
    assert "if(top&&colIsCanvas(model)) colSayDoor(bar,model,it);" in cols
