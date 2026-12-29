"""Each open presentation keeps its slide.

Switching between presentations in tabs must not take you back to the first
slide. choosePresentation is the path every deck tab, Home's Recent row, the
library and the parts chip go through, and it must not set cur=0 on every
switch to another deck.

These run the shipped choosePresentation and the slide memory beside the
open list, lifted out of the assembled editor, with the editor around them
stubbed: storage, loading a deck, and opening the editor (which records the
slide it was asked to show).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn, lift_var

FNS = ("ssGet", "ssSet", "rawOpenNames", "closeOpenPresentation",
       "renameOpenPresentation", "openSlideMap", "noteOpenSlide",
       "openSlideOf", "choosePresentation")

PRELUDE = """
var SCOPE='t';
var store={};
var sessionStorage={getItem:function(k){return k in store?store[k]:null;},
  setItem:function(k,v){store[k]=String(v);}};
var window={SemApp:{}};
var PFX='p:';
function lsSet(){}
var DECKS={};
function deckOf(nm,n){var s=[];for(var i=0;i<n;i++) s.push({layout:'blank'});
  return {name:nm,slides:s};}
DECKS.talk=deckOf('talk',24);DECKS.other=deckOf('other',20);
var pres=DECKS.talk, cur=0, activePane=0, mode='edit';
var deckEl={hidden:false};
function loadPresentation(nm){pres=DECKS[nm];}
function noteSessionOpen(nm){var o=rawOpenNames();
  if(o.indexOf(nm)<0){o.push(nm);ssSet(OPEN_PRES_KEY,JSON.stringify(o));}}
function isViewPres(){return false;}
function isColPres(){return false;}
function dropPick(){}
var shown=[];
function openDeck(m,resume){shown.push([pres.name,cur]);}
"""

SCENARIO = """
var got={};
noteSessionOpen('talk');
cur=7;                                   /* on talk's slide 8 */
choosePresentation('other');
got.otherFirst=shown[shown.length-1];    /* never seen: its first slide */
cur=4;
choosePresentation('talk');
got.talkBack=shown[shown.length-1];
choosePresentation('other');
got.otherBack=shown[shown.length-1];
/* closed with its X: back fresh, as before */
closeOpenPresentation('talk');
choosePresentation('talk');
got.talkReopened=shown[shown.length-1];
/* a deck that lost slides meanwhile lands on its last */
DECKS.other=deckOf('other',3);
choosePresentation('other');
got.otherShrunk=shown[shown.length-1];
/* renamed with the deck */
noteOpenSlide('a',5);
renameOpenPresentation('a','b');
got.renamed=[openSlideOf('b',10),openSlideOf('a',10)];
/* whatever is in storage, a slide number comes back */
store[OPEN_SLIDE_KEY]='[1,2]';
got.junk=[openSlideOf('talk',10)];
store[OPEN_SLIDE_KEY]='not json';
got.junk.push(openSlideOf('talk',10));
store[OPEN_SLIDE_KEY]='{"talk":-3,"other":"x","b":2.7}';
got.junk.push(openSlideOf('talk',10),openSlideOf('other',10),
  openSlideOf('b',10),openSlideOf('constructor',10));
console.log(JSON.stringify(got));
"""


def _run():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    src = assets.deck_js()
    body = "\n".join([PRELUDE, lift_var(src, "OPEN_PRES_KEY"),
                      lift_var(src, "OPEN_SLIDE_KEY")]
                     + [lift_fn(src, f) for f in FNS] + [SCENARIO])
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("{")][-1])


def test_switching_decks_comes_back_to_the_slide_you_left():
    got = _run()
    assert got["otherFirst"] == ["other", 0]
    assert got["talkBack"] == ["talk", 7]
    assert got["otherBack"] == ["other", 4]


def test_a_closed_tab_comes_back_fresh_and_a_short_deck_is_clamped():
    got = _run()
    assert got["talkReopened"] == ["talk", 0]
    assert got["otherShrunk"] == ["other", 2]


def test_the_memory_follows_a_rename_and_survives_junk():
    got = _run()
    assert got["renamed"] == [5, 0]
    assert got["junk"] == [0, 0, 0, 0, 2, 0]


def test_back_and_forward_leave_a_deck_the_same_way():
    """The router's deckOpen switches decks too (browser Back from one
    deck to another); the deck it leaves keeps its slide as a tab's own
    switch would."""
    src = assets.deck_js()
    i = src.index("window.SemApp.deckOpen=function(name,slide,m){")
    body = src[i:src.index("\n  };\n", i)]
    assert "if(pres.name&&pres.name!==name) noteOpenSlide(pres.name,cur);" \
        in body
    assert body.index("noteOpenSlide(") < body.index("loadPresentation(name);")
