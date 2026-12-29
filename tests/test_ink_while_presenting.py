"""Pen, highlighter and eraser in the show, kept only if you say so.

Ink is not the deck: it is held per slide for one run of the show, drawn
in an overlay in the slide's own percentages, and when the show ends with
ink on any slide the editor asks whether to keep it. Kept, each stroke is
an ordinary freehand drawing on its slide (one undo step); discarded, it
is gone. I / H / X pick the pen, the highlighter and the eraser; E wipes
the slide; Escape puts the tool down.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets


def test_ink_is_held_for_the_run_not_written_into_slides():
    js = assets.deck_js()
    assert "var inkTool='',inkStore=new Map(),inkSvg=null,inkBar=null," in js
    down = lift_fn(js, "inkDown")
    # drawing touches the store and the overlay, never s.annots
    assert "annots" not in down and "markDirty" not in down
    assert "inkStore.get(at).push(st);" in down
    # the ink goes back on after every render of the slide
    assert ("    /* the talk's ink goes back on over the slide it was "
            "drawn on */\n    if(typeof inkMount==='function') inkMount();"
            ) in js


def test_the_show_ending_asks_and_keeping_is_one_undo_step():
    js = assets.deck_js()
    assert ("    if(endingTalk&&typeof inkLeave==='function') inkLeave();"
            in js)
    leave = lift_fn(js, "inkLeave")
    assert "ok:'Keep ink',cancel:'Discard'" in leave
    # the store is emptied whatever the answer, so nothing lingers
    assert "inkStore=new Map();inkCur=null;" in leave
    # one markDirty for every slide's strokes: one undo step
    assert leave.count("markDirty(") == 1


def test_the_keys():
    js = assets.deck_js()
    key = lift_fn(js, "talkToolKey")
    for k, call in (("i", "setInkTool('pen')"), ("h", "setInkTool('hl')"),
                    ("x", "setInkTool('erase')"), ("e", "inkClearHere()")):
        assert f"if(k==='{k}'||k==='{k.upper()}'){{{call};return true;}}" \
            in key, k
    assert "talkTool||talkBlackEl||inkTool" in key


def test_a_kept_stroke_is_the_drawing_the_draw_tool_makes():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    js = assets.deck_js()
    src = ("var INK_HL_OP=0.4;\n" + lift_fn(js, "inkToDraw") + "\n"
           "console.log(JSON.stringify([\n"
           " inkToDraw({t:'pen',c:'#ff3b30',sw:4,pts:[[10,20],[30,20],"
           "[30,60]]}),\n"
           " inkToDraw({t:'hl',c:'#ffd60a',sw:22,pts:[[50,50],[80,50]]}),\n"
           " inkToDraw({t:'pen',c:'#fff',sw:4,pts:[]})]));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.js"
        p.write_text(src, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    pen, hl, none = json.loads(r.stdout.strip().splitlines()[-1])
    assert pen["k"] == "draw" and pen["color"] == "#ff3b30" and pen["sw"] == 4
    assert (pen["x"], pen["y"], pen["w"], pen["h"]) == (10, 20, 20, 40)
    assert pen["pts"] == [[0, 0], [1, 0], [1, 1]]
    assert "op" not in pen and pen["name"] == "Ink"
    # a flat stroke gets the draw tool's floor on its thin axis, centred
    assert hl["h"] == 1.5 and hl["y"] == 49.25
    assert hl["pts"] == [[0, 0.5], [1, 0.5]]
    assert hl["op"] == 0.4 and hl["name"] == "Highlighter ink"
    assert none is None


def test_the_talk_panel_and_the_bar():
    html = assets.deck_html()
    for i in ("talk-pen", "talk-hl", "talk-erase"):
        assert f'id="{i}"' in html, i
    css = assets.deck_css()
    # out of the way: bottom-left, faint until you reach for it
    assert ".jv-inkbar{position:fixed;left:14px;bottom:14px;" in css
    assert ".jv-ink.jv-ink-live{pointer-events:auto;cursor:crosshair;" in css


def test_the_help_says_so():
    h = assets.help_html()
    assert "<b>Ink while you talk.</b>" in h


# ---- Ink and slides -------------------------------------------------------

def test_a_stroke_belongs_to_the_slide_it_began_on():
    down = lift_fn(assets.deck_js(), "inkDown")
    assert "var at=pres.slides[cur];" in down
    # noted for undo just before it lands
    assert ("if(at){if(!inkStore.has(at)) inkStore.set(at,[]);\n"
            "        inkRecord(at,inkStore.get(at));inkStore.get(at).push(st);}"
            ) in down
    assert "inkHere().push(st)" not in down


def test_taking_the_layer_down_drops_a_half_drawn_stroke():
    mount = lift_fn(assets.deck_js(), "inkMount")
    assert ("      if(inkSvg){inkSvg.remove();inkSvg=null;}\n"
            "      inkCur=null;\n      return;") in mount


def test_leaving_the_show_by_any_door_puts_the_pen_down_and_asks():
    close = lift_fn(assets.deck_js(), "closeDeck")
    assert ("if(wasTalk){\n      rehStop();presTimerStop();talkToolsReset();"
            "sldOver();presenterClose();}") in close
    # asked once the deck is hidden, so the question is on the page
    assert close.index("deckEl.hidden=true;") < close.index(
        "if(wasTalk) inkLeave();")


def test_ink_kept_after_a_deck_switch_goes_into_the_deck_it_was_drawn_on():
    """Switching decks mid-show must not lose the ink. `pres` must not be
    replaced before the question is answered, or Keep keeps nothing."""
    js = assets.deck_js()
    assert "var at=pres.slides[cur];inkDeck=pres;" in lift_fn(js, "inkDown")
    leave = lift_fn(js, "inkLeave")
    assert "var deck=inkDeck||pres;" in leave
    # and every other file the show was on, each into its own
    assert "var per=lecDecks(show,store,deck);" in leave
    assert "} else talkKeepInto(d);" in leave
    into = lift_fn(js, "talkKeepInto")
    assert "draftSet(deck.name||'untitled',JSON.stringify(deck),spare);" \
        in into


def test_present_all_keeps_the_ink_of_every_file_it_was_on():
    """Present all goes from file to file, and Keep must look for the ink's
    slides in every file the show was on, not only the one on screen at
    the end. The lecture must not begin again at each file. A file shown
    again in the same show is a new copy: the ink drawn on the old copy is
    on the same slides of the new one."""
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    js = assets.deck_js()
    src = ("var lecShow=null,inkStore=new Map(),mode='view',"
           "deckEl={hidden:false},revealCount=0,cur=0,pres=null;\n"
           + "\n".join(lift_fn(js, f) for f in
                       ("lecTrack", "lecSeeDeck", "lecDecks")) + "\n"
           "function mk(n,ids){return {name:n,slides:ids.map("
           "function(i){return {sid:i};})};}\n"
           "var A=mk('Talk A',['a1','a2']),B=mk('Talk B',['b1','b2']);\n"
           "var st={t:'pen',c:'#f00',sw:4,pts:[[1,1],[2,2]]};\n"
           "pres=A;cur=0;lecTrack();inkStore.set(A.slides[0],[st]);\n"
           "pres=B;cur=1;revealCount=2;lecTrack();"
           "inkStore.set(B.slides[1],[st,st]);\n"
           "var A2=mk('Talk A',['a1','a2']);\n"
           "pres=A2;cur=1;revealCount=0;lecTrack();\n"
           "var per=lecDecks(lecShow,inkStore,B);\n"
           "console.log(JSON.stringify({names:per.map(function(x){"
           "return x.deck.name;}),keep:per.map(function(x){return x.keep.map("
           "function(k){return [k[0].sid,k[1].length];});}),"
           "a2:per[1].deck===A2,old:inkStore.has(A.slides[0]),"
           "decks:lecShow.decks.length,k:lecShow.k.get(B.slides[1])}));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.js"
        p.write_text(src, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    got = json.loads(r.stdout.strip().splitlines()[-1])
    # both files; the one shown again is its new copy, with its ink
    assert got["names"] == ["Talk B", "Talk A"], got
    assert got["keep"] == [[["b2", 2]], [["a1", 1]]], got
    assert got["a2"] is True and got["old"] is False, got
    assert got["decks"] == 2 and got["k"] == 2, got
