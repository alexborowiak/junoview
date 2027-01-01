"""Every presentation, listed in the Files pane.

The tabs say what is open; the Files pane's Presentations tab says what
exists: the library's folders, a talk's parts under the talk, the open ones
marked and the one on screen lit, beside the slide editor as well as beside
a notebook.

pjModel (what the list shows, in order) is run under the JS engine. The
wiring (the markup, the part, the editor's button and room, the redraws) is
pinned as text.
"""

from __future__ import annotations

import json
import re

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _deck() -> str:
    return assets.deck_js()


def _model(rows, folders=(), open_=(), cur="", q="", shut=None):
    from test_collections import _node
    src = lift_fn(_deck(), "nameCmp") + lift_fn(_deck(), "pjModel")
    args = ",".join(json.dumps(x) for x in (
        rows, list(folders), list(open_), cur, q, shut or {}))
    call = f"pjModel({args})"
    return _node(src + "\nconsole.log(JSON.stringify(" + call + "));\n")


def _r(name, folder="", parts=()):
    return {"name": name, "folder": folder, "parts": list(parts)}


def _seq(items):
    """The list as a string: /folder, name, >part, (name) folded."""
    out = []
    for it in items:
        mark = {"dir": "/", "part": ">", "pres": ""}[it["k"]]
        out.append(mark + it["name"])
    return out


@needs_js
def test_folders_come_first_then_the_rest_by_name():
    items = _model([_r("zeta"), _r("Alpha"), _r("talk", "Talks"),
                    _r("beta", "Archive")], folders=["Empty"])
    assert _seq(items) == ["/Archive", "beta", "/Empty", "/Talks", "talk",
                           "Alpha", "zeta"]
    # a folder says how many it holds, an empty one too
    dirs = {it["name"]: it["n"] for it in items if it["k"] == "dir"}
    assert dirs == {"Archive": 1, "Empty": 0, "Talks": 1}
    # inside a folder is one step in
    depth = {it["name"]: it["depth"] for it in items if it["k"] == "pres"}
    assert depth == {"beta": 1, "talk": 1, "Alpha": 0, "zeta": 0}


@needs_js
def test_talk_2_comes_before_talk_10():
    """Files, folders, notes and styles are listed in the order a person
    reads their names, one comparison for every list (nameCmp)."""
    from test_collections import _node
    names = ["Talk 10", "talk 2", "Émile", "Zoo", "Talk 1", "eel", "Ebb"]
    got = _node(lift_fn(_deck(), "nameCmp") + "\nconsole.log(JSON.stringify("
                + json.dumps(names) + ".sort(nameCmp)));\n")
    assert got == ["Ebb", "eel", "Émile", "Talk 1", "talk 2", "Talk 10",
                   "Zoo"]
    items = _model([_r("Talk 10"), _r("Talk 2"), _r("v10", "Part 10"),
                    _r("v9", "Part 9"), _r("v11", "Part 9")])
    assert _seq(items) == ["/Part 9", "v9", "v11", "/Part 10", "v10",
                           "Talk 2", "Talk 10"]
    # no list of names keeps an order of its own
    deck = _deck()
    for fn in ("projTreeModel", "pjModel", "binderPickRows", "fdpSortRows",
               "fdpTickMoveMenu", "jnSorted", "cutList", "cmpList", "kitAll",
               "partCandidates"):
        body = lift_fn(deck, fn)
        assert "nameCmp" in body and "localeCompare(b.name" not in body, fn


@needs_js
def test_a_talk_shows_its_parts_under_it_and_a_missing_one_says_so():
    items = _model([_r("thesis", parts=["methods", "gone"]), _r("methods")])
    assert _seq(items) == ["methods", "thesis", ">methods", ">gone"]
    parts = [it for it in items if it["k"] == "part"]
    assert [p["of"] for p in parts] == ["thesis", "thesis"]
    assert [p["missing"] for p in parts] == [False, True]
    assert all(p["depth"] == 1 for p in parts)
    talk = [it for it in items if it["name"] == "thesis"][0]
    assert talk["parts"] == 2 and talk["shut"] is False


@needs_js
def test_a_talk_folded_hides_its_parts_and_says_so():
    items = _model([_r("thesis", parts=["methods"]), _r("methods")],
                   shut={"p:thesis": 1})
    assert _seq(items) == ["methods", "thesis"]
    talk = [it for it in items if it["name"] == "thesis"][0]
    assert talk["shut"] is True and talk["parts"] == 1


@needs_js
def test_a_folded_folder_still_shows_the_deck_on_screen():
    rows = [_r("a", "Talks"), _r("b", "Talks")]
    assert _seq(_model(rows, shut={"f:Talks": 1})) == ["/Talks"]
    # the rule for a folded tab group: what you are editing stays shown
    items = _model(rows, cur="b", shut={"f:Talks": 1})
    assert _seq(items) == ["/Talks", "b"]
    assert items[0]["shut"] is True and items[0]["n"] == 2


@needs_js
def test_the_open_ones_and_the_one_on_screen_are_marked():
    items = _model([_r("a"), _r("b", parts=["a"]), _r("c")],
                   open_=["a", "b"], cur="a")
    by = {(it["k"], it["name"]): it for it in items}
    assert by[("pres", "a")]["open"] and by[("pres", "a")]["cur"]
    assert by[("pres", "b")]["open"] and not by[("pres", "b")]["cur"]
    assert not by[("pres", "c")]["open"]
    # the part row of the deck on screen is lit too
    assert by[("part", "a")]["cur"] and by[("part", "a")]["open"]
    # nothing is lit behind a notebook or Home (cur is '' there)
    assert not any(it.get("cur") for it in _model([_r("a")], open_=["a"]))


@needs_js
def test_a_filter_is_one_flat_list_that_says_each_folder():
    items = _model([_r("Methods talk", "Talks", ["x"]), _r("results"),
                    _r("methods notes")], q="method")
    assert _seq(items) == ["methods notes", "Methods talk"]
    assert [it["inFolder"] for it in items] == ["", "Talks"]
    # no folders and no parts in a filtered list
    assert all(it["k"] == "pres" and it["parts"] == 0 for it in items)
    assert _model([_r("a")], q="zz") == []


def test_the_presentations_are_the_panes_alone():
    page = assets.load("html/deck.html")
    pane = page[page.index('id="filespane"'):]
    pane = pane[:pane.index("</aside>")]
    for el in ("pj-pres", "pj-pres-h", "pj-pres-n", "pj-new", "pj-folder",
               "pj-find", "pj-library", "pj-pres-list"):
        assert f'id="{el}"' in pane, el
    # a repository is a tab of its own, so the pane is this list's alone:
    # its title carries the count, and no repository is in it
    head = pane[pane.index('class="selpane-h"'):]
    head = head[:head.index("</div>")]
    assert "Files" in head and 'id="pj-pres-n"' in head
    for gone in ("fs-tab", "fs-repo", "rp-tree", "rp-head", "pj-pres-fold",
                 "pj-repo-fold", "pj-repo-h"):
        assert gone not in pane, gone
    assert 'role="tree"' in pane[pane.index('id="pj-pres-list"') - 60:]


def test_the_list_is_a_part_and_boots_with_the_others():
    assert "57b-project-list" in assets.DECK_PARTS
    i = assets.DECK_PARTS.index
    assert i("57-parts") < i("57b-project-list") < i("99-boot")
    boot = assets.load("js/deck/99-boot.js")
    assert boot.index("partsBoot();") < boot.index("projectListBoot();")
    pb = lift_fn(_deck(), "projectListBoot")
    for door in ("#pj-pres-list", "#pj-new", "#pj-folder", "#pj-library",
                 "#pj-find"):
        assert door in pb, door


def test_a_click_opens_and_ctrl_click_adds_to_the_tabs():
    click = lift_fn(_deck(), "pjClick")
    # a folder's row and a talk's chevron fold; any other row opens
    assert "pjToggleRow(b)" in click and "pjOpen(b,e)" in click
    opener = lift_fn(_deck(), "pjOpen")
    assert "choosePresentation(nm)" in opener
    assert "e.ctrlKey||e.metaKey||e.shiftKey" in opener
    assert opener.index("noteSessionOpen(nm)") < opener.index(
        "choosePresentation(nm)")
    # a part that is not here says so rather than opening nothing
    assert "rp-dim" in opener and "as last copied" in opener


def test_a_drop_files_the_deck_with_the_librarys_own_verb():
    # the drag is the pointer's: a real mouse never started the browser's
    # own drag and drop here
    up = lift_fn(_deck(), "pjUp")
    assert "setPresFolder(nm,f)" in up
    assert "document.addEventListener('click',swallow,true);" in up
    move = lift_fn(_deck(), "pjMove")
    assert "document.elementFromPoint(e.clientX,e.clientY)" in move
    assert "<6) return;" in move
    assert "pjEnd();" in lift_fn(_deck(), "pjDragKey")
    boot = lift_fn(_deck(), "projectListBoot")
    assert "host.addEventListener('pointerdown',pjDown);" in boot
    deck = _deck()
    rows = deck[deck.index("function pjPresRow("):deck.index(
        "function pjRowFor(")]
    assert "dragstart" not in boot and "draggable" not in rows
    drop = lift_fn(deck, "pjDropFolder")
    assert "'.pj-dir'" in drop and "'#pj-pres-h'" in drop


def test_the_rows_carry_the_librarys_verbs():
    deck = _deck()
    row = lift_fn(deck, "pjPresRow")
    for verb in ("togglePinPresentation(it.name)",
                 "duplicatePresentation(it.name)",
                 "pjRenameDeck(it.name)", "pjDeleteDeck(it.name)"):
        assert verb in row, verb
    assert "renamePresByName(nm,v.trim())" in lift_fn(deck, "pjRenameDeck")
    dd = lift_fn(deck, "pjDeleteDeck")
    assert "askDeleteDeck(nm" in dd and "deletePresByName(nm)" in dd
    folder = lift_fn(deck, "pjDirRow")
    assert "pjRenameFolder(it.name)" in folder
    assert "renameFolder(f,v)" in lift_fn(deck, "pjRenameFolder")
    assert "deleteFolder(it.name)" in folder
    # and all of them, Move to a folder among them, in its menu
    menu = lift_fn(deck, "pjMenu")
    for bit in ("setPresFolder(nm,x)", "setPresFolder(nm,'')",
                "newFolder(v.trim())", "pjRenameDeck(nm)",
                "pjDeleteDeck(nm)", "duplicatePresentation(nm)",
                "togglePinPresentation(nm)", "deleteFolder(f)"):
        assert bit in menu, bit


def test_the_keyboard_walks_the_tree():
    key = lift_fn(_deck(), "pjKey")
    for k in ("'ArrowDown'", "'ArrowUp'", "'Home'", "'End'",
              "'ArrowRight'", "'ArrowLeft'", "'ContextMenu'", "'F10'",
              "'F2'", "'Delete'", "'Escape'"):
        assert k in key, k
    # handled keys stop here, before the editor's own ladder
    assert "if(done){e.preventDefault();e.stopPropagation();}" in key
    # one Tab stop, and the row you were on survives a redraw
    assert "r.tabIndex=(r===row)?0:-1;" in lift_fn(_deck(), "pjTabStop")
    render = lift_fn(_deck(), "pjRender")
    assert "var back=had?pjRowFor(host,had):null;" in render
    # rows are kept by what they show, not rebuilt wholesale
    assert "el._sig!==sigs[i]" in render and "innerHTML=''" not in render
    # the deck on screen is scrolled to when it changes, not every time
    assert "if(cur!==pjCurWas){" in render


def test_every_change_the_library_sees_redraws_the_list():
    deck = _deck()
    for fn in ("renderPresTabs", "renderPresentationHub"):
        assert "if(typeof pjRender==='function') pjRender();" in \
            lift_fn(deck, fn), fn
    # the hub draws the list before it stands down for a shut dialog
    hub = lift_fn(deck, "renderPresentationHub")
    assert hub.index("pjRender();") < hub.index("if(root.hidden) return;")
    # a deck's summary says what it is made of
    facts = lift_fn(deck, "presFactsOf")
    assert "f.parts=(typeof partLinksOf==='function')?partLinksOf(p):[];" \
        in facts
    assert "parts:p.parts||[]" in lift_fn(deck, "presentationSummary")


def test_the_editor_has_its_door():
    deck_html = assets.load("html/deck.html")
    # a panel, first of View's Panels, so it stays on the row at a laptop's
    # ~1300px where Window is a button
    win = deck_html[deck_html.index('class="rbn-grp rbn-vpanels"'):]
    win = win[:win.index('<span class="rbn-lab">Panels</span>')]
    assert 'id="vw-files"' in win and 'data-ic="folder"' in win
    assert win.index('id="vw-files"') < win.index('id="objects-btn"')
    # words plus an icon, never icon-only, and the word says what the pane
    # holds
    assert "> File control</button>" in win
    app_css = assets.load("css/app.css")
    assert "body{--deck-left:var(--presrail-w);}" in app_css
    deck_css = assets.load("css/deck.css")
    assert ".deck.editing{left:var(--deck-left,var(--presrail-w));" \
        in deck_css
    assert ".deck.editing .dc-resize{" in deck_css
    film = deck_css[deck_css.index("\n.film-resize{"):]
    assert "var(--deck-left,var(--presrail-w))" in film[:300]


def test_the_panel_is_one_of_the_docks():
    """The docks (05b) show the list, hide it and light its button on View,
    as they do for every panel."""
    docks = assets.load("js/deck/05b-docks.js")
    assert "PANE_IDS.concat(['filespane','openpane'])" in docks
    assert "[['#vw-files','filespane']" in docks
    css = assets.load("css/app.css")
    assert ".fs-view{display:flex;flex-direction:column;flex:1 1 auto;" \
        "min-height:0;}" in css
    assert ".pj-list{flex:1 1 auto;min-height:0;overflow-y:auto;" in css


def test_a_rows_verbs_show_by_opacity_never_by_display():
    css = assets.load("css/app.css")
    rule = re.search(r"\.pj-acts\{([^}]*)\}", css).group(1)
    assert "opacity:0" in rule and "display:none" not in rule
    assert "position:absolute" in rule
