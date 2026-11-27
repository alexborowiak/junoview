"""One project in two windows: the pieces, without a browser.

Each window keeps its own tabs, its own file shown last and the file each
project showed last: lsGet reads those three from the window's
sessionStorage first, lsSet writes both, and every other key is shared. Every
draft written or dropped is told to the other windows, a file another window
is editing is never written from here, and the tree's right-click opens a
file in a new window. The behaviour itself is driven in
tests/test_one_project_in_two_windows_in_a_browser.py.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets, branding

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")
ASSETS = Path(assets.__file__).parent


def _deck() -> str:
    return assets.deck_js()


def _run(body):
    from test_collections import _node
    src = "\n".join(lift_fn(_deck(), f)
                    for f in ("lsWin", "lsGet", "lsSet", "ssGet", "ssSet"))
    pre = """
function store(){var m={};return {getItem:function(k){return k in m?m[k]:null;},
  setItem:function(k,v){m[k]=String(v);},removeItem:function(k){delete m[k];},
  _m:m};}
var localStorage=store(),sessionStorage=store();
var PFX='sempres:web:/x:',lsFull=false;
"""
    return _node(pre + src + "\n" + body)


@needs_js
def test_a_windows_own_keys_are_read_from_the_window_first():
    out = _run("""
// another window's list, seeding this one
localStorage.setItem(PFX+'proj-tabs','{"P":["d:a"]}');
var seeded=lsGet(PFX+'proj-tabs');
// this window's own, from now on: the other window's later list is not it
lsSet(PFX+'proj-tabs','{"P":["d:a","d:b"]}',true);
localStorage.setItem(PFX+'proj-tabs','{"P":["d:c"]}');
var own=lsGet(PFX+'proj-tabs');
lsSet(PFX+'last','b',true);
localStorage.setItem(PFX+'last','c');
lsSet(PFX+'binder-at','{"P":"b"}',true);
// a shared key stays shared
lsSet(PFX+'deck-meta','{}',true);
localStorage.setItem(PFX+'deck-meta','{"x":1}');
console.log(JSON.stringify([seeded,own,lsGet(PFX+'last'),
  sessionStorage.getItem(PFX+'binder-at'),lsGet(PFX+'deck-meta'),
  sessionStorage.getItem(PFX+'deck-meta')]));
""")
    seeded, own, last, at, meta, meta_ss = out
    assert seeded == '{"P":["d:a"]}'
    assert own == '{"P":["d:a","d:b"]}'
    assert last == "b" and at == '{"P":"b"}'
    assert meta == '{"x":1}' and meta_ss is None


def test_the_wiring():
    deck = _deck()
    names = list(assets.DECK_PARTS)
    assert names.index("57x-windows") == names.index("57w-projects") + 1
    boot = (ASSETS / "js" / "deck" / "99-boot.js").read_text(encoding="utf-8")
    # the seed is read before the first file is, the channel after the tree
    assert boot.index("winSeedBoot();") < boot.index("initFirstPresentation();")
    assert boot.index("projectsBoot();") < boot.index("winBoot();")
    # every draft written or dropped reaches the other windows
    assert "winPost({t:'draft',name:name,json:json});" in deck
    assert "winPost({t:'del',name:name});" in deck
    assert "winPost({t:'renamed',old:old,nm:nm});" in deck
    assert "winPost({t:'blob',id:id});" in deck
    # a file another window edits is never written, saved or changed here
    assert "if(typeof winReadOnly==='function'&&winReadOnly(pres.name)) return;" in deck
    assert "if(typeof winRefuse==='function'&&winRefuse(quiet)) return;" in deck
    assert ("if(typeof winRefuse==='function'&&winRefuse()) "
            "return Promise.resolve(false);") in deck
    assert "if(typeof winShield==='function'&&winShield(slideEl)) return;" in deck
    # who edits what is asked as a file arrives and as the tabs are drawn
    assert deck.count("if(typeof winSync==='function') winSync();") == 2
    # the tree's right-click: Open in a new window, words and an icon
    assert "pjtMenuRow(m,bic('window'),'Open in a new window'" in deck
    assert deck.count("pjtWinRow(m,bn,key,") == 4   # 3 rows + its own
    assert "window" in branding._ICON_PATHS
    assert "window.open(u,'_blank','noopener')" in deck
    help_ = (ASSETS / "html" / "help.html").read_text(encoding="utf-8")
    assert "<b>Open in a new window</b>" in help_
    assert "<b>Edit here</b>" in help_


def test_the_bar_names_the_file_and_says_what_to_do():
    """The thing is named, never "it" or "this one", and the button is words
    with an icon."""
    deck = _deck()
    assert ("'“'+nm+'” is being changed in another window of this browser, "
            "so it '\n        +'is read only here.") in deck
    assert "b.innerHTML=bic('pen')+' <span>Edit here</span>';" in deck
    css = (ASSETS / "css" / "deck.css").read_text(encoding="utf-8")
    assert ".deck.win-ro .film-adds{" in css
