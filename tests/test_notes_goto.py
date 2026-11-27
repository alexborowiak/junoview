"""Go to a note by its name, as Obsidian's quick switcher does.

Ctrl+O and a Go to note button on the notes ribbon open one box of every note
in the project by name; typing narrows (words in any order); Enter opens the
note, Ctrl+Enter opens it as a page; a name with no note offers Make the
note; the notes opened last come first when nothing is typed.

Ctrl+O opens a notebook in the reader and the editor, so it is Go to note
only where the notes have the keys (a notes page, File control's Notes, the
Notes pane, a note open over anything). Alt+Shift+O is Go to note anywhere,
as Alt+Shift+N is a quick note. The order is pure and runs under the JS
engine; the wiring is pinned as text; tests/test_notes_goto_in_a_browser.py
exercises it in a browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _rank(list_, q, recent=(), here=""):
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join(lift_fn(js, f) for f in ("jnName", "jnGotoRank"))
    return _node(src + "\nconsole.log(JSON.stringify(jnGotoRank("
                 + json.dumps(list_) + "," + json.dumps(q) + ","
                 + json.dumps(list(recent)) + "," + json.dumps(here)
                 + ").map(function(h){return [h.note.id,h.as];})));")


def _g(page, nid, title, at, **kw):
    return {"page": page, "note": dict(id=nid, title=title, at=at, **kw)}


LIST = [_g("A", "n1", "Argo floats", 5),
        _g("A", "n2", "Floats and gliders", 9),
        _g("B", "n3", "Argo", 2),
        _g("A", "n4", "Reading list", 7, aliases=["Books to read"]),
        _g("B", "n5", "Data sources for the argo floats", 8),
        _g("A", "n6", "", 1, text="Untitled first line\nmore")]


@needs_js
def test_the_order_for_what_is_typed():
    # the name itself, then names that start so, then every word anywhere
    assert _rank(LIST, "argo") == [["n3", ""], ["n1", ""], ["n5", ""]]
    # words in any order
    assert _rank(LIST, "floats argo") == [["n1", ""], ["n5", ""]]
    assert _rank(LIST, "  FLOATS ") == [["n2", ""], ["n1", ""], ["n5", ""]]
    # another name of the note finds it, and says which
    assert _rank(LIST, "books") == [["n4", "Books to read"]]
    # a note with no title by its first line, as it is called everywhere
    assert _rank(LIST, "untitled") == [["n6", ""]]
    assert _rank(LIST, "nothing like it") == []


@needs_js
def test_nothing_typed_the_notes_opened_last_first():
    # opened last first, then the page on screen's, then the last edited
    assert [x[0] for x in _rank(LIST, "", recent=["n4", "n3"], here="A")] == [
        "n4", "n3", "n2", "n1", "n6", "n5"]
    # with what is typed, the opened last first among the equally good
    assert _rank(LIST, "floats", recent=["n5"]) == [
        ["n2", ""], ["n5", ""], ["n1", ""]]


def test_the_wiring():
    deck, html = assets.deck_js(), assets.deck_html()
    assert assets.DECK_PARTS.index("59i-notes-goto") == \
        assets.DECK_PARTS.index("59h-notes-types") + 1
    # the button is first on Organise, with Today beside it
    at = html.index('class="rbn-grp rbn-jnfind"')
    grp = html[at:html.index('<span class="rbn-lab">Go to</span>', at)]
    assert 'data-tab="jnorg"' in grp
    assert grp.index('id="jn-goto"') < grp.index('id="jn-today"')
    assert '<i data-ic="find"></i><span>Go to note</span></button>' in grp
    assert "jnGotoBoot();" in lift_fn(deck, "jnBoot")
    boot = lift_fn(deck, "jnGotoBoot")
    # capture: before a note being written stops its keys
    assert "},true);" in boot
    assert "if(!alt&&!(ctrl&&!e.altKey&&!e.shiftKey&&jnGotoHere(e))) return;" \
        in boot
    assert "e.preventDefault();e.stopPropagation();" in boot
    here = lift_fn(deck, "jnGotoHere")
    assert "t.closest('.jn-modal,.jn')" in here
    assert "return !!(pres&&!deckEl.hidden&&isNotesPage()&&jnPageB);" in here
    # elsewhere Ctrl+O opens a notebook
    app = assets.load("js/app.js")
    assert "if(!openBtn||openBtn.hidden) return;" in app
    # Alt+Shift+O before the editor has come
    assert ("    if(!e.altKey||!e.shiftKey||e.ctrlKey||e.metaKey||e.code!=='KeyO'\n"
            "       ||!jvDeck.pending()) return;") in app
    assert "jvDeck.then(function(){if(APP.notesGoto) APP.notesGoto();});" in app
    # the notes opened last: every note opened, and a note as a page
    assert "if(!o.fresh&&typeof jnRecentAdd==='function') jnRecentAdd(got.note.id);" \
        in lift_fn(deck, "jnOpen")
    assert "jnRecentAdd(id);" in lift_fn(deck, "jnPageView")
    go = lift_fn(deck, "jnGoto")
    assert "if(asPage&&!h.note.items){jnPageOpen(h.page,h.note.id);return;}" \
        in go
    assert "jnOpenFrom(h.page,h.note.id,from&&from.id!==h.note.id?[from]:[]);" \
        in go
    assert "var id=jnLinkNew(page,v);" in go
    assert "'jn-goto':'go to note" in deck
