"""Where a figure came from: dependency chains and every surface that shows
them. Chains are built from declared `#| depends:` plus AST-traced
variables, and markdown notes join a chain when they name a variable in
backticks (but never on a bare prose word). The surfaces: the plot-trace tab
opened from a card, the reusable trace component shared by the docs popup
and the presentation trail, the playback trace partitioned by section id,
and the dependency tree view with its ergonomics (zoom, width presets,
barycenter layout, edge rerouting, dark theme, expand-all opening the code,
and its ribbon tools).
"""

from __future__ import annotations

import json
import sys

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook import chains
from junoview.notebook.chains import _cell_names
from junoview.notebook.model import Document, Item, Section
from junoview.notebook.parser import parse_notebook
from junoview.render.graph import build_graph_svg


def _chains(*sources):
    """Each code cell's chain, by the cells' ids c0, c1, ..."""
    doc = parse_notebook({"cells": [
        {"cell_type": "code", "id": f"c{i}", "source": s, "outputs": []}
        for i, s in enumerate(sources)]})
    return {it.anchor: it.chain for s in doc.sections for it in s.items}


@pytest.mark.parametrize("code, defs, uses", [
    # a function's own names are the function's
    ("def f():\n    x = 1\nf()", {"f"}, set()),
    ("def f(x):\n    return x\nprint(x)", {"f"}, {"print", "x"}),
    ("g = lambda x: x + k\nx", {"g"}, {"k", "x"}),
    ("class A:\n    n = 1\n    def m(self):\n        return n\n",
     {"A"}, {"n"}),
    ("class A:\n    n = n\n", {"A"}, {"n"}),
    ("class A:\n    n = 1\n    class B:\n        m = n\n", {"A"}, {"n"}),
    ("ys = [x for x in xs if x > lo]\nx", {"ys"}, {"xs", "lo", "x"}),
    ("any((hit := x) for x in xs)", {"hit"}, {"any", "xs"}),
    ("def f():\n    import os\n    def g():\n        return os\n"
     "    return g", {"f"}, set()),
    ("try:\n    load()\nexcept OSError as e:\n    print(e)",
     set(), {"load", "OSError", "print"}),
    ("try:\n    load()\nexcept OSError as e:\n    pass\ne",
     set(), {"load", "OSError", "e"}),
    # ...but a `global` one is the notebook's
    ("def f():\n    global x\n    x = 1\nf()\nx", {"f", "x"}, set()),
    ("def f():\n    global x\n    x += 1\n", {"f", "x"}, {"x"}),
    ("def f():\n    n = 0\n    def g():\n        nonlocal n\n"
     "        n += 1\n    return g", {"f"}, set()),
    # an assignment counts for the reads that follow it
    ("if flag:\n    x = 1\n    print(x)\nx = 2", {"x"}, {"flag", "print"}),
    ("x = 1; print(x)", {"x"}, {"print"}),
    ("print(x); x = 1", {"x"}, {"print", "x"}),
    ("x = x + 1", {"x"}, {"x"}),
    ("x += 1", {"x"}, {"x"}),
    ("x: int = x", {"x"}, {"int", "x"}),
    ("y = (x := 1) + x", {"x", "y"}, set()),
    ("for x in x:\n    pass", {"x"}, {"x"}),
    ("if new:\n    d = load()\nelse:\n    d = d.copy()\nd",
     {"d"}, {"new", "load", "d"}),
    ("try:\n    import a\nexcept ImportError:\n    a = None\na",
     {"a"}, {"ImportError"}),
    ("match obj:\n    case {'x': x, **rest}:\n        y = x\n"
     "    case [x, *more] if x > lo:\n        y = rest\ny",
     {"x", "rest", "more", "y"}, {"obj", "lo", "rest"}),
    # a function reads its names when it is called, not where it is written
    ("def f():\n    return k\nk = 1\nf()", {"f", "k"}, set()),
    ("def f():\n    return k\nf()\nk = 1", {"f", "k"}, {"k"}),
    ("def f():\n    return k\nk = 1", {"f", "k"}, set()),
    ("@now\ndef f():\n    return k\nk = 1", {"f", "k"}, {"now", "k"}),
    # a bare annotation binds nothing
    ("x: int\nprint(x)", set(), {"int", "print", "x"}),
])
def test_a_cells_names_are_the_notebooks_own(code, defs, uses):
    assert _cell_names(code) == (defs, uses)


def test_a_local_name_links_no_cards():
    """`x` in a function is not a definition of the notebook's x, and a
    parameter called x does not hide a read of it."""
    got = _chains("x = 1", "def f():\n    x = 2\nf()",
                  "def g(x):\n    return x\nprint(x)")
    assert got["cell:c2"] == ["cell:c0"]
    # what the cell has already assigned is not an earlier card's
    got = _chains("x = 1", "if 1:\n    x = 2\n    print(x)\nx = 3",
                  "x = 4; print(x)")
    assert got["cell:c1"] == got["cell:c2"] == []


def test_a_cell_that_changes_a_name_is_in_its_trace():
    """`df["b"] = ...`, `inplace=True`, `.fit()` and a line drawn on `ax`
    each make what the next cell reads"""
    got = _chains("df = 1", 'df["b"] = df["a"] * 2', "df['b'].plot()")
    assert got["cell:c2"] == ["cell:c0", "cell:c1"]
    for change in ("df.loc[0, 'a'] = 1", "df.columns = ['a']",
                   "df.dropna(inplace=True)", "del df['a']", "df.fit(x)"):
        got = _chains("df = 1", change, "print(df)")
        assert got["cell:c2"] == ["cell:c0", "cell:c1"], change
    got = _chains("fig, ax = f()", "ax.plot(1)", "ax.legend()")
    assert got["cell:c2"] == ["cell:c0", "cell:c1"]
    # reading a name changes nothing, nor does a function's own
    for read in ("print(df['a'])", "df.head()", "y = df.fit",
                 "def f():\n    df = {}\n    df['a'] = 1"):
        got = _chains("df = 1", read, "print(df)")
        assert got["cell:c2"] == ["cell:c0"], read


def test_a_dependency_cycle_makes_no_card_its_own_ancestor():
    """Each card's trace is what feeds it, not itself."""
    two = _chains("#| id: a\n#| depends: b\n1", "#| id: b\n#| depends: a\n2")
    assert two == {"a": ["b"], "b": ["a"]}
    three = _chains("#| id: a\n#| depends: c\n1",
                    "#| id: b\n#| depends: a\n2",
                    "#| id: c\n#| depends: b\n3")
    assert three == {"a": ["b", "c"], "b": ["a", "c"], "c": ["a", "b"]}


def test_a_chain_longer_than_python_recurses():
    """Traced from the code, and declared (the provenance graph)."""
    n = sys.getrecursionlimit() + 50
    got = _chains("v0 = 1", *(f"v{i} = v{i - 1} + 1" for i in range(1, n)))
    assert got[f"cell:c{n - 1}"] == [f"cell:c{i}" for i in range(n - 1)]
    # ...each card before the one it depends on, the deepest walk there is
    items = [Item(kind="code", title=f"n{i}", node_id=f"n{i}",
                  depends=[f"n{i + 1}"] if i < n - 1 else [])
             for i in range(n)]
    svg = build_graph_svg(Document("t", sections=[Section("s", "s",
                                                          items=items)]))
    assert svg.count('class="provnode"') == n
    assert svg.count('class="provedge"') == n - 1
    # a cycle is still drawn, once each
    items[-1].depends = ["n0"]
    svg = build_graph_svg(Document("t", sections=[Section("s", "s",
                                                          items=items)]))
    assert svg.count('class="provedge"') == n


def test_a_deep_expression_is_read_too():
    """The parser hands over expressions deeper than Python recurses."""
    assert _cell_names("x = " + " + ".join(["y"] * 900)) == ({"x"}, {"y"})
    defs, uses = _cell_names("if a:\n    x = 0\n" + "".join(
        f"elif b{i}:\n    x = {i}\n" for i in range(900)))
    assert defs == {"x"} and len(uses) == 901


def test_jvr01_holds_in_updSays():
    """JVR-01 run, not read: whatever else Update has to say, a source that
    could not be read is named first, and no figure from it is called a
    match, in the app (nothing compared as last read) and on the web. It is
    its own test, so a machine with no JS engine shows a skip, never a pass
    that ran nothing."""
    import subprocess
    import tempfile
    from pathlib import Path
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine (node or VS Code) on this machine")
    deck = assets.deck_js()
    body = "\n".join(lift_fn(deck, n) for n in (
        "updWhy", "updWhyShort", "updAsReadAll", "updNote", "updSays"))
    cases = [
        # A open but unreadable, B closed
        {"n": 0, "tried": 0, "bad": ["A"], "compared": 1, "cmp": 0,
         "closed": [{"stem": "B", "file": "B.ipynb"}]},
        # A unreadable, C read and in step, a cell of C gone
        {"n": 0, "tried": 0, "bad": ["A"], "compared": 2, "cmp": 3,
         "gone": [{"stem": "C", "n": 1}]},
        # A unreadable and nothing else to say
        {"n": 0, "tried": 0, "bad": ["A"], "compared": 1, "cmp": 0},
        # one figure updated, A unreadable
        {"n": 1, "tried": 1, "bad": ["A"], "compared": 2, "cmp": 1},
        # the web: a file from this computer that could not be read, by its
        # file, with the way to read it again, and the figure taken from its
        # tab's last read said so
        {"n": 1, "tried": 1, "bad": ["sea_ice"], "compared": 1, "cmp": 0,
         "old": 1, "badAt": [{"stem": "sea_ice", "file": "sea_ice.ipynb",
                              "local": True}]},
        {"n": 0, "tried": 0, "bad": ["sea_ice"], "compared": 1, "cmp": 0,
         "badAt": [{"stem": "sea_ice", "file": "sea_ice.ipynb",
                    "local": True}]},
    ]
    src = body + "\nconsole.log('@@'+JSON.stringify(" + json.dumps(cases) \
        + ".map(f=>updSays(f,null,'the presentation'))));\n"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        cmd, env = eng
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    got = json.loads([ln for ln in r.stdout.splitlines()
                      if ln.startswith("@@")][-1][2:])
    assert got[0] == ("Could not read 1 source: A. No figure on the "
                      "presentation was compared with its notebook. The "
                      "notebook B.ipynb is not open: open B.ipynb, then "
                      "Update")
    assert got[1] == ("Could not read 1 source: A. The 3 figures on the "
                      "presentation that were compared already match their "
                      "sources. One figure names a cell the tab C no longer "
                      "has, so that figure keeps its saved copy")
    assert got[2] == ("Could not read 1 source: A. No figure on the "
                      "presentation was compared with its notebook")
    assert got[3] == ("Could not read 1 source: A. 1 figure updated on the "
                      "presentation")
    # the figure from the unread source is worded the same from both doors
    # (the toast and the Check pane), naming the file
    assert got[4] == ("Could not read 1 source: sea_ice.ipynb. 1 figure "
                      "updated on the presentation from sea_ice.ipynb as "
                      "Junoview last read the file. Press Info › Reload in "
                      "the tab sea_ice to read sea_ice.ipynb again, then "
                      "Update")
    assert got[5] == ("Could not read 1 source: sea_ice.ipynb. No figure on "
                      "the presentation was compared with its notebook. "
                      "Press Info › Reload in the tab sea_ice to read "
                      "sea_ice.ipynb again, then Update")
    for s in got:
        assert s.startswith("Could not read 1 source: ")
        assert "Everything" not in s and "Every figure" not in s


def test_a_figure_from_an_unread_source_is_never_from_its_source():
    """With the file unreadable, the review labels the tab's last-read copy
    by the file, not "Source now", and the toast does not say the figure
    was updated "from its source". The figures from such a source are said
    by updSays alone, which both doors use whenever a source was not read;
    resyncMsg, for a run with nothing more to say, does not take them."""
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine (node or VS Code) on this machine")
    import subprocess
    import tempfile
    from pathlib import Path
    deck = assets.deck_js()
    src = "\n".join(lift_fn(deck, n) for n in (
        "resyncMsg", "updWhy", "updWhyShort", "updAsReadAll", "updNote",
        "updSays")) + "\nconsole.log('@@'+JSON.stringify([" \
        "updSays({n:1,tried:1,bad:['s'],compared:1,cmp:0,old:1," \
        "badAt:[{stem:'s',file:'sea_ice.ipynb'}]},null,'the presentation')," \
        "updSays({n:3,tried:3,bad:['a'],compared:2,cmp:2,old:1," \
        "badAt:[{stem:'a',file:'a.ipynb'}]},null,'the presentation')," \
        "resyncMsg(1,[],2,2)]));\n"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        cmd, env = eng
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    got = json.loads([ln for ln in r.stdout.splitlines()
                      if ln.startswith("@@")][-1][2:])
    assert got[0] == ("Could not read 1 source: sea_ice.ipynb. 1 figure "
                      "updated on the presentation from sea_ice.ipynb as "
                      "Junoview last read the file")
    assert got[1] == ("Could not read 1 source: a.ipynb. 3 figures updated "
                      "on the presentation, 1 of the 3 figures from a.ipynb "
                      "as Junoview last read the file")
    for said in got[:2]:
        assert "its source" not in said and "their sources" not in said
    assert got[2] == ("2 figures updated from their sources \u2014 "
                      "position, size and crop unchanged")
    assert "function resyncMsg(read,bad,n,tried){" in deck
    review = lift_fn(deck, "reviewFigureUpdates")
    assert ("var now=stale[tb]?'As Junoview last read '+stale[tb]"
            ":'Source now';") in review
    assert "pair.appendChild(frame(now,chartSvg(r.newer),''));" in review
    assert "' could not be re-read; showing tab '" in review
    assert "its new version" not in review
    assert "reviewFigureUpdates(list,unread)" in lift_fn(
        deck, "resyncAllFigures")


def test_code_chains_from_depends_and_traced_variables(out, items):
    """Code chains: declared depends (clim <- load) and AST-traced variables
    (fig2 reads ds, which cell:c-prep assigned)."""
    by_anchor = {it.anchor: it for it in items}
    assert by_anchor["clim"].chain == ["load"]
    assert by_anchor["fig2"].chain == ["cell:c-prep"]
    assert '"chain": ["cell:c-prep"]' in out


def test_plot_trace_opens_a_real_docs_subset_tab(out):
    """docs "view plot trace" opens a new tab: the docs view subset to the
    plot's lineage cells (a real .nbshell, all filters live) + a graph.

    An inactive trace tab must still hide, a placed clone resolves to its
    source notebook, the tab shares the docs per-card wiring (so it is a
    true subset and not a widget), and it nests as a SUB-tab under its
    source notebook tab.
    """
    assert 'class="plot-trace-btn"' in out and "function openTraceTab" in out
    assert "function plotGraph" in out and ".nbshell.tracetab" in out
    assert "window.SemTrace" in out and ".pg-node" in out
    assert "APP.openTraceTab" in out and "APP.traceGoto" in out
    # an inactive trace tab must still hide: the display rule is scoped so
    # it never overrides .nbshell[hidden]{display:none}
    assert ".nbshell.tracetab:not([hidden]){display:grid" in out
    # a placed clone resolves to its source notebook (dataset.src)
    assert "shell.dataset.src=stem" in out
    # the trace tab shares the docs per-card wiring (true subset, not a
    # widget)
    assert ("function wireCardBehaviors" in out
            and "APP.wireCardBehaviors" in out)
    # a trace tab renders as a SUB-tab nested under its source notebook
    # tab
    assert "tab-sub" in out and "function makeTab" in out


def test_notes_ride_the_trace_but_stay_out_of_graph_and_slides(out):
    """A markdown note that NAMES a variable is linked into that
    variable's plot trace: it rides along as a trace CARD
    (``up.kind==='note'``) but is excluded from the dependency graph
    (``s.kind!=='note'``, avoids note<->definer cycles) and never leaks a
    code trail into the presentation (note frames).
    """
    assert "up.kind==='note'" in out
    assert "s.kind!=='note'" in out
    assert "f.it.kind==='note') return" in out


def test_note_links_to_backticked_variables_but_not_plain_words():
    """A note naming `ridge_index` in backticks joins that figure's chain.

    A plain-word variable named in prose (no backticks) must not
    over-link -- otherwise every common English word in a paragraph would
    drag the note into unrelated traces.
    """
    _lnb = parse_notebook({"cells": [
        {"cell_type": "code", "source": "ridge_index = 1", "outputs": []},
        {"cell_type": "markdown",
         "source": "The `ridge_index` and z500 matter."},
        {"cell_type": "code", "source": "z500 = 2", "outputs": []},
        {"cell_type": "code", "source": "fig = ridge_index + z500",
         "outputs": [
            {"output_type": "display_data",
             "data": {"image/png": "iVBORw0KGgo="}}]}]})
    _lnote = [it for s in _lnb.sections for it in s.items if it.is_note][0]
    _lfig = [it for s in _lnb.sections for it in s.items
             if it.kind in ("figure", "diagnostic")][0]
    assert (_lnote.anchor or _lnote.item_id) in _lfig.chain  # note rides along
    assert _lnote.chain                                    # note -> its vars
    # a plain-word variable named in prose (no backticks) must not
    # over-link
    _pnb = parse_notebook({"cells": [
        {"cell_type": "code", "source": "warm = 1", "outputs": []},
        {"cell_type": "markdown", "source": "We study warm events in summer."},
        {"cell_type": "code", "source": "fig = warm + 1", "outputs": [
            {"output_type": "display_data",
             "data": {"image/png": "iVBORw0KGgo="}}]}]})
    _pnote = [it for s in _pnb.sections for it in s.items if it.is_note][0]
    _pfig = [it for s in _pnb.sections for it in s.items
             if it.kind in ("figure", "diagnostic")][0]
    assert (_pnote.anchor or _pnote.item_id) not in _pfig.chain


def test_code_trace_is_one_reusable_component(out):
    """The code trace is one reusable component (presentation + docs
    popup) rather than two copies of the same renderer.
    """
    assert "vo-eye" in out and "function renderTrace" in out
    assert "function traceNode" in out and "function lineageForItem" in out


def test_trace_tab_carries_its_own_view_switcher(out):
    """the trace tab carries its own "Cells | Tree" switcher in its header
    (same lineage as list or expandable dependency columns; the appbar
    Tree button stays in sync via a class MutationObserver)
    """
    assert "trace-viewsw" in out and "function setTraceView" in out
    assert ".dbtn.tvw.on{background:var(--cyan-deep)" in out


def test_playback_trace_partitions_by_section(out):
    """Trace partitions by notebook section; playback frames are clean."""
    assert '"sectitle"' in out and '"subsection"' in out
    assert "vo-sec" in out and ".vpage .an-cellhead{display:none" in out


def test_playback_trace_partitions_by_section_id(out):
    """The playback trace partitions by section ID (same-titled sections
    stay apart) and labels the divider with the outline number."""
    assert "var sec=st.section||st.sectitle||''" in out
    assert '"secnum"' in out


def test_playback_trace_picks_one_thumbnail_and_reuses_the_tree(out):
    """playback code trace: with several plots, the thumbnails PICK whose
    trace shows (one at a time), and a Cells|Tree switch reuses the docs
    dependency tree under the slide (dark in both themes, no Present btn)
    """
    assert "var traceSel=0" in out and "traceView='cells'" in out
    assert "function traceTreeNode" in out and "vo-thumb-btn" in out
    assert "function relayoutTreeHost" in out
    assert ".deck-tracetree .tt-present{display:none" in out
    assert ".deck-tracetree .tree-node{" in out


def test_presentation_trail_has_its_own_filters_and_folds(out):
    """The presentation code-trail has its own Code-types / Output-types
    filters, and its sections collapse + hide (chevron + eye) like the
    docs do."""
    assert ("function traceFilterDropdown" in out
            and ".vo-step.vo-filtered" in out)
    assert "var traceCkHidden" in out and "function applyTraceFilter" in out
    # trail sections collapse + hide (chevron + eye), like the docs
    assert ".vo-sec-chev" in out and ".vo-sec-eye" in out
    assert ".vo-sec-body.vo-sec-fold{display:none" in out
    # the trail toolbar clears the up arrow, and its buttons match the docs
    # the sides are 78px: playback gave up the stage's padding so the slide
    # can fill the screen, and the trail took the reading margin over
    assert "padding:64px 78px 60px" in out
    assert ".vo-xall,.vo-fbtn{font-family:var(--mono);font-size:11px" in out


def test_tree_view_is_a_full_expandable_view(out):
    """Tree view (analysis graph as a full, expandable view) + a full-screen
    "present" mode for either the Narrative document or the Tree -- both are
    baked into every runtime (one _TEMPLATE), built client-side per shell."""
    assert 'id="view-tree"' in out and 'class="treeview"' in out
    assert ".nbshell.tree .content{display:none" in out
    assert ".nbshell.tree .treeview{display:block" in out
    assert "function buildTree" in out and "function treeLayoutEdges" in out
    assert "function renderViewBtns" in out and "window.SemView" in out
    assert ("tree-lane" in out and "tree-node-head" in out
            and "tree-edge" in out)
    # each branch is tinted by the type of the node it feeds
    assert "if(nc) path.style.stroke=nc;" in out
    assert ".tree-edge.lit{stroke:var(--cyan)!important;" in out


def test_tree_view_ergonomics_and_edge_rerouting(out):
    """tree ergonomics: zoom -/100%/+ (edge layout divides by the canvas
    zoom), Width S/M/L presets (default M), per-cell corner resize, a
    barycenter pass aligning children under parents, and type-tinted
    nodes with the kind label in the type colour
    """
    assert "function treeZoomSet" in out and "tt-zoomval" in out
    # edges re-route on any node size change (expand / MathJax / image
    # decode / resize): ResizeObserver on every node plus a timer pass that
    # survives rAF throttling
    # (on the map's mount: a repository's tree holds several)
    assert "new ResizeObserver" in out and "mount._ro=ro" in out
    # (one frame pass and one late pass a host)
    assert ("host.__jvRlT=setTimeout(function(){\n"
            "      host.__jvRlT=0;treeLayoutEdges(host);},120);") in out
    assert "'tree-canvas tw-m'" in out
    assert ".tree-canvas.tw-l .tree-node{width:340px" in out
    assert "tn-resize" in out and "barycenter" in out
    assert "color-mix(in srgb,var(--nc)" in out
    assert ".navitem .dot{width:9px" in out


def test_tree_view_follows_dark_theme_and_unhide_all(out):
    """The tree view follows the DARK theme (nodes/canvas/toolbar were
    light-only), and "Reset" became "Unhide all" -- shown only while
    cells are eye-hidden.

    The rename matters: "Reset" read as though it would discard the whole
    arrangement, so people did not press it.
    """
    assert "body:not(.light) .tree-node{" in out
    assert "color-mix(in srgb,var(--nc) 12%,var(--chrome-3,#101c28))" in out
    assert "body:not(.light) .tree-scroll{border-color" in out
    assert "'Unhide all'" in out and "toolBtn('Reset'" not in out


def test_tree_tools_live_on_the_ribbon_and_expand_opens_code(out):
    """Expand all opens the CODE too, not just the node."""
    assert "APP.syncTreeTools=syncTreeTools;" in out
    assert "cw.setAttribute('data-open','1');" in out
    # ...and the floating toolbar it replaced is gone
    assert ".tree-toolbar{display:none;" in out
    assert "document.body.classList.toggle('tree-mode',isTree);" in out


def test_a_flip_book_has_provenance_like_any_other_figure(out):
    """isFigure counts a flip book as a figure, the save path treats its
    frames as refs exactly like a placed cell, and the figures are
    numbered. provOf must agree: it must not return null for anything that
    is not k==='cell', or six notebook figures in one object have no
    provenance, no staleness answer and no way to be re-synced.
    """
    assert "function provRef(a){" in out
    assert "if(a.k==='cell') return a.ref||'';" in out
    assert "var fr=flipFrames(a),sel=fr[a.at||0]||fr[0];" in out
    # provOf now asks provRef rather than testing the kind itself
    assert "var ref=provRef(a);\n    if(!ref) return null;" in out


def test_the_lineage_jump_leaves_the_deck_it_is_hidden_behind(out):
    """`.deck` is an opaque full-window overlay, so scrolling a card into
    view behind it has no visible effect. The lineage buttons and "Open the
    plot trace" must leave the deck first.
    """
    assert "function provJumpOut(fn){" in out
    assert "if(typeof closeDeck==='function') closeDeck();" in out
    # every jump goes through it, or the next one added forgets: the
    # cell's, the plot trace's, and a repository file's, which opens the
    # plot trace that shows its code
    assert out.count("provJumpOut(function(){") == 3
    assert "b.title='Open this cell in its notebook (leaves the editor)';" \
        in out


def test_there_is_a_deck_wide_figure_update_and_not_only_a_per_figure_one(out):
    """provState must be able to answer for the whole deck, not only one
    annotation (renderProvPane was its only caller), so "has anything on
    this deck moved on?" can be asked, as the parallel feature for pictures
    allows.
    """
    # both take an optional slide index, and resyncAllFigures a `quiet`
    # flag: the merged verb owns the one #deck-toast
    assert "function staleFigures(only){" in out
    assert "function resyncAllFigures(only,quiet){" in out
    # the same button the picture half has, in the same menu, on Home only
    assert 'id="hm-update"' in out
    assert "  function updateFromSources(slideOnly){" \
        in out
    # saying nothing is stale is an answer too, and it says "source",
    # because a .tex or a .csv is as refreshable as a notebook
    assert "Every figure in this file already matches its source" in out
    # ...and the click re-reads each referenced tab from DISK first, so
    # "update" means the file, not whatever the open tab happened to hold
    assert "function refSourceStems(only){" in out
    assert "return (APP.reloadTab?APP.reloadTab(st,sourcePaths[st])" in out
    assert ":Promise.resolve({stem:st,ok:false,reason:'notapp'}));" in out
    assert "window.SemDeckStaleFigures=staleFigures;" in out


def test_a_failed_source_read_is_never_reported_as_up_to_date(out):
    """`APP.reloadTab` must not turn every /api/open rejection into the same
    `false` it returns for a deliberately-declined URL tab, and
    `resyncAllFigures` must not count truthiness. Otherwise a run whose
    every disk read threw would compare the saved snapshots against the
    same cached cards they were taken from, find nothing stale, and toast
    "Every figure in this file already matches its source". A false
    "matches its source" is worse than a visible refresh failure, because
    the user stops looking.
    """
    # the catch does not erase the error into a bare false. Scoped to
    # reloadTab: the same shape is legitimate elsewhere (image history,
    # save), where false means "did not happen", not "disk says fine".
    fn = out[out.index("APP.reloadTab=function(stem,pathHint){"):]
    fn = fn[:fn.index(chr(10) + "  };")]
    assert ".catch(function(){return false;});" not in fn
    assert "return {stem:stem,ok:false,reason:'failed'," in out
    # (an unchanged file is still a successful re-read -- it says so)
    assert "return {stem:stem,ok:true,reason:'reread',msg:''," in out
    # the three honest declines stay apart from the one real failure. A web
    # tab opened from this computer is read again, or says why not
    # ('nohandle', 'noperm'), and the app is unchanged
    assert "if(APP.mode!=='app'&&!lf) return decline('notapp');" in out
    assert "if(lf&&!lf.handle) return decline('nohandle');" in out
    assert "if(!lf&&!path) return decline('closed');" in out
    assert "if(/^https?:/i.test(path)) return decline('url');" in out
    # the deck counts reasons, never truthiness
    assert "var reread=0,bad=[];" in out
    assert "if(r.reason==='failed') bad.push(r.stem);" in out
    assert "res.filter(Boolean).length" not in out
    # one message builder, true in all four outcomes
    assert "function resyncMsg(read,bad,n,tried){" in out
    assert "var fail=bad.length?('Could not read '+bad.length+' source'" in out
    assert "+' that could be read already match')" in out
    assert ":'Nothing was checked against disk';" in out
    # the all-current claim is reachable only with nothing failed: it is
    # the tail of the else branch that `if(fail)` has already taken
    body = out[out.index("function resyncMsg(read,bad,n,tried){"):]
    body = body[:body.index("function resyncAllFigures(only,quiet){")]
    assert body.index("else if(fail) rest=read") < \
        body.index("Every figure in this file already matches its source")
    # both toasts route through it, and a failure outlasts the default.
    # Both sit behind `if(!quiet)`: the merged Update verb runs this half
    # silently and writes one sentence covering both halves, because there
    # is one #deck-toast and the two would race for it.
    assert "else if(!quiet) toast(resyncMsg(reread,bad,0,0),0);" in out
    # with more to say (a notebook not open, a cell gone, another tab used,
    # a file compared as last read) the run that found nothing out of date
    # says what Home › Update says, through updSays: the failure first, by
    # name, and no "match" claimed for what was not read.
    # A failed read is always said through updSays, so the Check pane and
    # Home › Update give one sentence.
    assert ("if(!quiet&&(said||bad.length))\n"
            "          toast(updSays(r0,null,'the presentation'),9000);\n"
            "        else if(!quiet) toast(resyncMsg(reread,bad,0,0),0);") \
        in out
    # the run that changed something says the same sentence through
    # toastUndo, which ends it in a way back, because the deck-wide button
    # can change a lot. The run that changed nothing has nothing to offer
    # and stays a plain toast. Both are behind `if(!quiet)`, and both are
    # built by resyncMsg when there is nothing more to say; with a source
    # not read, or more to say, by updSays, the sentence Home › Update
    # gives.
    assert ("      var said1=(bad.length||tail)?updSays(r1,null,'the "
            "presentation')\n        :resyncMsg(reread,badNames,n,"
            "list.length);") in out
    assert "          toastUndo(said1," in out
    assert "        else toast(said1,(bad.length||tail)?7000:0);" in out
    assert "      if(!quiet){\n        if(touched.length)" in out


def test_the_provenance_pane_has_a_ribbon_door_and_wears_icons(out):
    """Its only door was a canvas right-click row, while its three
    nearest neighbours -- Locate in notebook, Previous figure and the
    version lock -- all sit on the format bar and are all
    notebook-provenance commands for the selected frame.

    And every button the pane built was words-only, against the
    icon-plus-words convention every other pane follows.
    """
    assert 'id="fmt-prov"' in out
    assert "show('#fmt-prov',isNum&&!!provRef(a)" in out
    assert "if(pb) pb.addEventListener('click',showProvPane);" in out
    # beside Source it is not shown twice: Source opens the same pane
    assert "&&!(provB&&provB.closest&&provB.closest('#fmt-srcwrap')));" \
        in out
    assert "#fmt-srcwrap.src-flat>#fmt-src" in out
    # icons on the three kinds of button the pane builds
    assert "b.innerHTML=bic('locate')+' ';" in out
    assert "jump.innerHTML=bic('route')+' Open the plot trace';" in out
    assert "up.innerHTML=bic('reload')" in out


def test_update_figures_re_reads_the_disk_first(out):
    """Update figures from their sources re-reads the disk first.

    If paper.tex's caption is edited on disk behind the app's back, one
    click of File > "Update figures from their sources" re-reads the tab in
    place and updates the placed frame (toast "1 figure updated from its
    source") with the deck never closing. Update must not compare against
    whatever the open tabs happen to hold.

    APP.reloadTab is the app-side half: /api/open with `stem` loads into
    the existing tab (refs keep resolving, the rail grows no twin),
    quietly, returning completion so the deck can sequence the comparison
    after the re-read. URL-backed tabs return false, since a URL is not the
    disk. Web mode skips the reload half: a dropped file left no handle to
    re-read.
    """
    assert "APP.reloadTab=function(stem,pathHint){" in out
    # /api/open with `stem`, through openShell: the tab's version rides
    # along, and an unchanged file is not remounted (server/shells.py).
    # In the web build, a notebook from this computer is read again
    # through its file handle (localRead)
    assert ("return (lf?localRead(stem):openShell({path:path,stem:stem},"
            "sh?stem:''))\n      .then(function(j){") in out
    assert ("else mountShellHTML(j.shell,j.path||path,true,false,"
            "j.local||null);") in out
    assert ("var path=lf?'':((sh&&sh.el&&sh.el.dataset.path)"
            "||String(pathHint||''));") in out
    assert "if(!lf&&!path) return decline('closed');" in out
    assert "if(/^https?:/i.test(path)) return decline('url');" in out
    # the deck side sequences: reload every referenced stem, then compare.
    # Each is read in the newest tab of its notebook, each tab once, after
    # each tab's file's time is read for the ranking (APP.nbDiskTimes)
    assert "var stems=refSourceStems(only),used=[],asRead=[],tabs=[];" in out
    assert "var st=updFrom[s0]||s0;" in out
    assert "return Promise.all(tabs.map(function(st){" in out
    assert "function refSourcePaths(only){" in out
    assert "}).then(function(res){" in out
    # the label says what the button does. The button is Home's tile; the
    # File menu has no copy. The tile is "Update", with a caret, because it
    # asks where first.
    assert "<span>Update &#9662;</span></button>" in out


def test_the_names_a_note_says_are_looked_up_not_searched_for_one_by_one(
        monkeypatch):
    """Every note is asked about every name in the notebook: a search for
    each made a notebook of three thousand cells take most of a minute."""
    names = {f"df{i}" for i in range(50)} | {"warm", "a_b", "x1", "größe_2"}
    note = Item("note", "About df7 and df70",
                caption="warm days: a_b, größe_2, xa_b, x1, `warm`, df3.")
    monkeypatch.setattr(chains.re, "search", None)
    assert chains._mentioned_names(note, names) == {
        "df7", "df3", "a_b", "größe_2", "warm"}
