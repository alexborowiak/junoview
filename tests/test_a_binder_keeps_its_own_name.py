"""Renaming the one on screen renames what its tab names.

A talk showing live copies is itself the presentation its own slides are, so
renaming it renames the talk, and its own slides keep the name they had
(pres.ownName). In a binder, renaming through the lit tab renames the
binder and the member keeps its name.

The pure pieces run under the suite's JS engine; the same things used as a
person would are in test_a_binder_keeps_its_own_name_in_a_browser.py.
"""

from __future__ import annotations

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

FNS = ("nameOnScreen", "renameOnScreen", "partOwnKeep")

# sea-ice, its live copy of work-and-future-organisation at its front:
# runs [part s1 x2][own x3]
_STUBS = """
var did=[],bn='';
var pres={name:'sea-ice',slides:[{sec:'s1',lk:'s1'},{sec:'s1',lk:'s1'},
  {},{},{}],sections:{s1:{name:'w',link:{deck:'work-and-future-organisation'}}}};
function binderOn(){return bn;}
function renamePresByName(a,b){did.push('byname '+a+' > '+b);return true;}
function renamePresentation(v){did.push('rename '+pres.name+' > '+v);return true;}
function askYes(){did.push('asked');}
"""


def _run(body):
    from test_collections import _node
    src = assets.deck_js()
    return _node("\n".join(lift_fn(src, f) for f in FNS) + _STUBS + body)


@needs_js
def test_in_a_binder_the_name_is_the_binders_and_so_is_the_rename():
    out = _run("""
bn='Binder';
var shown=nameOnScreen();
renameOnScreen('Climate lectures');
console.log(JSON.stringify({shown:shown,did:did}));
""")
    assert out["shown"] == "Binder"
    # the binder, by name -- never the member on screen
    assert out["did"] == ["byname Binder > Climate lectures"]


@needs_js
def test_a_talk_of_live_copies_is_renamed_without_a_question():
    out = _run("""
renameOnScreen('Climate lectures');
console.log(JSON.stringify({did:did}));
""")
    # no binder offered: the talk itself, as any presentation
    assert out["did"] == ["rename sea-ice > Climate lectures"]


@needs_js
def test_its_own_slides_keep_the_name_they_had():
    out = _run("""
var r=[];
function keep(p){var y=partOwnKeep(p);r.push([y,p&&p.ownName||null]);}
keep(pres);
keep(pres);
keep({name:'own',ownName:'mine',slides:pres.slides,sections:pres.sections});
keep({name:'plain',slides:[{},{}]});
keep({name:'parts',slides:[{sec:'s1',lk:'s1'}],sections:pres.sections});
keep({name:'embedded',slides:[{sec:'s1',lk:'s1'},{}],sections:{s1:{}}});
keep({name:'',slides:pres.slides,sections:pres.sections});
keep(null);
console.log(JSON.stringify(r));
""")
    assert out == [
        [True, "sea-ice"],     # live copies and slides of its own
        [False, "sea-ice"],    # already named: left alone
        [False, "mine"],       # a name of their own is never overwritten
        [False, None],         # no live copies: nothing to keep apart
        [False, None],         # only live copies: no slides of its own
        [False, None],         # an embedded copy is the talk's own
        [False, None],         # no name to keep
        [False, None]]         # nothing at all


def test_every_rename_of_a_talk_keeps_its_own_slides_name():
    src = assets.deck_js()
    on = lift_fn(src, "renameOnScreen")
    assert "askYes" not in on and "binder" not in on.split("bn")[0]
    assert "function renameTalkToBinder(" not in src
    assert "function renameTalkOrder(" not in src
    # the one on screen: before its draft moves, undone if the move fails
    rp = lift_fn(src, "renamePresentation")
    assert rp.index("var kept=partOwnKeep(pres);") < rp.index(
        "var moved=deep(pres);")
    assert "if(kept) delete pres.ownName;" in rp
    # one that is closed: its draft and its saved records
    rb = lift_fn(src, "renamePresByName")
    assert "if(moved){partOwnKeep(moved);moved.name=nm;" in rb
    assert "if(p.name===old){partOwnKeep(p);p.name=nm;}" in rb
    assert rb.count("partOwnKeep(p)") == 2


def test_every_door_that_renames_the_one_on_screen_goes_through_it():
    src = assets.deck_js()
    qat = lift_fn(src, "startQatRename")
    assert "var was=nameOnScreen();" in qat
    assert "renameOnScreen(v)" in qat and "renamePresentation(" not in qat
    assert "var nm=nameOnScreen();" in lift_fn(src, "syncQatName")
    # the tab's double-click and File > Rename are startQatRename
    assert "e.preventDefault();startQatRename();" in src
    # (in a project File's row renames the file as File control does, and the
    # project has a row of its own)
    row = src[src.index("menuAction('#mi-rename',function(){"):]
    row = row[:row.index("menuAction('#mi-projname'")]
    assert "projRename(bn,'d:'+pres.name);" in row
    assert "else startQatRename();" in row


def test_a_rename_redraws_the_strip_that_heads_the_talk_by_its_name():
    src = assets.deck_js()
    assert "if(!deckEl.hidden) renderFilm();" in lift_fn(src,
                                                          "renamePresentation")
    # and the strip's quick path does not take a renamed talk for the same
    assert "pres.name,pres.ownName||''\n      ].join('|');" in lift_fn(
        src, "filmStampKey")
