"""The history opens on a difference, not on "no difference".

The panel opens on the newest version and would read it against "now (the
deck you are editing)", which is the same thing. The headline would be
"20:27 -> now: no difference", the three view tabs would have nothing
under them, and the right-hand pane would be empty.

`histAgainst` defaults to '' (the deck you are editing), which suits an
old version ("what have I done since then") but not the newest one, the
only one the panel opens on. For that one the useful question is what it
changed, so it is read against the version before it.

This applies only when nothing has been picked by hand: choosing a
comparison from the dropdown and then clicking around keeps it.
"""

from __future__ import annotations

from junoview import assets


def test_the_default_comparison_cannot_become_sticky():
    """The default comparison cannot become sticky.

    The panel opens on the newest version, so histAutoAgainst writes a
    comparison. If that cannot be told apart from a choice made in the
    dropdown, every later click inherits it, histAgainst is never empty
    again, and the per-slide "Put it back" / "Use the old one" buttons,
    which render only when comparing against the live deck, are gone for
    the rest of the session.

    Three things must hold together: the flag exists, only the dropdown
    sets it, and closing the panel clears both.
    """
    js = assets.deck_js()
    assert "  var histAgainstPicked=false;" in js
    # set in exactly one place: the dropdown
    assert js.count("histAgainstPicked=true") == 1
    assert "      histAgainst=sel.value;histAgainstPicked=true;" in js
    # and the restore buttons still key off the live-deck comparison
    assert "if(r.a&&!histAgainst&&(r.st==='removed'||r.st==='changed')){" in js
    # a comparison belongs to the visit it was chosen in
    close = js.split("  function histPanelClose(){")[1].split("\n  }")[0]
    assert "histAgainst='';histAgainstPicked=false;" in close


def test_the_newest_version_is_read_against_the_one_before_it():
    js = assets.deck_js()
    assert "  function histAutoAgainst(ix,ent){" in js
    fn = js.split("  function histAutoAgainst(ix,ent){")[1].split("\n  }")[0]
    # An explicit choice always wins, and "explicit" is a fact the code
    # stores rather than one it infers. Asking "if(histAgainst)" could not
    # tell a choice from the default this function had just written, so
    # after one open the default would become sticky and the per-slide
    # restore buttons, which need histAgainst empty, would be unreachable
    # for the rest of the session. The answer is a promise (see the test
    # below).
    assert "if(histAgainstPicked) return Promise.resolve(histAgainst);" in fn
    assert "if(histAgainst) return histAgainst;" not in fn
    # only the newest entry is redirected
    assert "if(ent.id!==ix[ix.length-1].id) return Promise.resolve('');" in fn
    assert "return same?ix[ix.length-2].id:'';" in fn
    # ...and a history with one entry has nothing to compare against
    assert "if(!ix||ix.length<2||!ent) return Promise.resolve('');" in fn


def test_but_only_while_the_newest_version_is_the_deck_you_are_editing():
    """The newest version is not assumed to be the deck being edited.

    The moment one edit follows a checkpoint, picking the checkpoint would
    otherwise read it against the version before it ("2 added" for a move
    and a deleted slide) and lose "Put it back" / "Use the old one", which
    only render against the live deck. The newest version's stored text is
    read and compared with the deck as it stands; only when they are the
    same is the comparison redirected."""
    js = assets.deck_js()
    fn = js.split("  function histAutoAgainst(ix,ent){")[1].split("\n  }")[0]
    assert "return histLiveIs(ent.id).then(function(same){" in fn
    live = js.split("  function histLiveIs(id){")[1].split("\n  }")[0]
    # the text a save would write now, against the text the store holds
    assert "try{txt=histText();}catch(e){return Promise.resolve(false);}" in live
    # cut at its pictures and laid against the stored version's pieces and
    # its pictures' names; no stored text is read
    assert "return histOps.then(function(){return vsTake(K);})" in live
    assert ".then(function(pk){return vsIs(K,id,pk,txt);})" in live


def test_it_is_used_where_a_version_becomes_the_selected_one():
    js = assets.deck_js()
    # on open
    # (openHistory(wantId) may open on a named version; the newest is still
    # the default; the answer arrives as a promise, and a click on another
    # row while it is pending wins)
    assert ("        histAutoAgainst(ix,want).then(function(ag){\n"
            "          if(histSel!==want.id) return;\n"
            "          histAgainst=ag;histCompare(ov,want);});}") in js
    assert "      if(!want&&ix.length) want=ix[ix.length-1];" in js
    # ...and when you click back onto that row
    assert ("        histSel=e.id;histRows(ov,ix);\n"
            "        histAutoAgainst(ix,e).then(function(ag){\n"
            "          if(histSel!==e.id) return;   /* a later click won */\n"
            "          histAgainst=ag;histCompare(ov,e);});});") in js


def test_an_empty_answer_says_which_two_it_compared():
    js = assets.deck_js()
    assert "'These two versions are the same.'" in js
    assert "'No changes since. Pick an older version.'" in js
    # the bare sentence that said neither is gone
    assert "Nothing is different between these two." not in js
