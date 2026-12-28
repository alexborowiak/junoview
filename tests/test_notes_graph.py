"""The graph of the notes: its dots, lines and places, as data.

The graph is worked out to rest before it is drawn, so the same notes give
the same picture, and a graph kept does not move when it is drawn again:
nothing jiggles for a user who asks for no motion.
tests/test_notes_graph_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

import json
import math

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _run(body: str):
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join(lift_fn(js, f) for f in (
        "jnLinkRe", "jnLinkHtmlOf", "jnLinksOf", "jnGraphOf", "jnGraphPlaces",
        "jnGraphR"))
    return _node(src + "\n" + body)


def _notes(n: int, links: dict[int, list[int]]) -> list[dict]:
    out = []
    for i in range(n):
        html = "".join(f'<a data-jn="k{j}">x</a>' for j in links.get(i, []))
        out.append({"page": "P", "note": {"id": f"k{i}", "title": str(i),
                                          "html": f"<p>{html}</p>"}})
    return out


@needs_js
def test_a_dot_for_each_note_and_a_line_for_each_link():
    list_ = _notes(6, {0: [1, 2, 2, 9], 1: [0], 3: [3]})
    out = _run("var G=jnGraphOf(" + json.dumps(list_) + ");"
               "console.log(JSON.stringify({ids:G.nodes.map(n=>n.id),"
               "deg:G.nodes.map(n=>n.deg),edges:G.edges,"
               "r:G.nodes.map(jnGraphR)}));")
    assert out["ids"] == [f"k{i}" for i in range(6)]
    # one line between two notes whichever way they link, none to itself
    # or to a note not shown
    assert out["edges"] == [[0, 1], [0, 2]]
    assert out["deg"] == [2, 1, 1, 0, 0, 0]
    # as big as its links make it
    assert out["r"][0] > out["r"][1] > out["r"][3] == 5


@needs_js
def test_a_link_in_a_field_is_a_line_too():
    list_ = _notes(4, {})
    list_[0]["note"]["props"] = {"who": ["k1", "k2"], "size": 3, "done": True}
    list_[3]["note"]["props"] = {"parent": "k0"}
    out = _run(lift_fn(assets.deck_js(), "jnFieldsTo")
               + "\nvar L=" + json.dumps(list_) + ";"
               "console.log(JSON.stringify({edges:jnGraphOf(L).edges,"
               "to:[jnFieldsTo(L[0].note,'k2'),jnFieldsTo(L[3].note,'k0'),"
               "jnFieldsTo(L[1].note,'k0'),jnFieldsTo(null,'k0')]}));")
    assert sorted(sorted(e) for e in out["edges"]) == [[0, 1], [0, 2], [0, 3]]
    assert out["to"] == [["who"], ["parent"], [], []]


@needs_js
def test_the_places_rest_before_anything_is_drawn():
    links = {i: [0] for i in range(1, 9)}
    links.update({9: [10], 10: [11]})
    list_ = _notes(30, links)
    out = _run("var G=jnGraphOf(" + json.dumps(list_) + "),"
               "a=jnGraphPlaces(G,{}),b=jnGraphPlaces(G,{}),"
               "c=jnGraphPlaces(G,a);"
               "console.log(JSON.stringify({a:a,same:JSON.stringify(a)===JSON."
               "stringify(b),kept:JSON.stringify(a)===JSON.stringify(c)}));")
    # the same notes, the same picture; a graph kept is not moved again
    assert out["same"] and out["kept"]
    p = out["a"]
    assert all(math.isfinite(v) for xy in p.values() for v in xy)

    def d(i, j):
        return math.dist(p[f"k{i}"], p[f"k{j}"])
    # linked notes are near each other, and no two dots on top of each other
    near = sum(d(i, 0) for i in range(1, 9)) / 8
    far = sum(d(i, 0) for i in range(12, 30)) / 18
    assert near < far
    pts = list(p.values())
    assert min(math.dist(a, b) for i, a in enumerate(pts)
               for b in pts[i + 1:]) > 8


@needs_js
def test_a_note_added_moves_the_others_a_little():
    list_ = _notes(20, {i: [0] for i in range(1, 6)})
    more = list_ + _notes(21, {20: [3]})[20:]
    out = _run("var a=jnGraphPlaces(jnGraphOf(" + json.dumps(list_) + "),{}),"
               "b=jnGraphPlaces(jnGraphOf(" + json.dumps(more) + "),a);"
               "console.log(JSON.stringify({a:a,b:b}));")
    a, b = out["a"], out["b"]
    moved = [math.dist(a[k], b[k]) for k in a]
    spread = max(math.dist(a["k0"], v) for v in a.values())
    assert max(moved) < spread / 3
    # the new one starts by the note it links to
    assert math.dist(b["k20"], b["k3"]) < spread


def test_the_doors():
    deck, html = assets.deck_js(), assets.deck_html()
    assert assets.DECK_PARTS.index("59f-notes-graph") == \
        assets.DECK_PARTS.index("59e-notes-links") + 1
    # Graph is beside Grid and List, once: on a notes page that is Home's
    # View on the ribbon, and there is no second Graph
    assert 'id="jn-graph"' not in html and "jnRibbonGraph" not in deck
    views = html[html.index('id="jn-views"'):html.index('id="jn-calpop"')]
    assert html.count('data-view="graph"') == 1
    assert views.index('data-view="list"') < views.index('data-view="graph"')
    seg = lift_fn(deck, "jnGraphSeg")
    assert ("if(B.o.kind==='page'){B.graphB=document.getElementById("
            "'jn-vw-graph');return;}") in seg
    # pressed on Home: a switch over the cards' view, which a view of the
    # cards pressed turns off
    view = lift_fn(deck, "jnHomeView")
    assert "if(v==='graph'){jnGraphSet(B,!jnGraphOnFor(B));return;}" in view
    assert "if(jnGraphOnFor(B)) jnGraphSet(B,false);" in view
    # beside Grid and List, in the cards' place, in all three boards
    board = lift_fn(deck, "jnBoard")
    assert "if(typeof jnGraphSeg==='function') jnGraphSeg(B,seg,doors);" in board
    assert ("if(typeof jnGraphBoard==='function'&&jnGraphBoard(B,list)){"
            in board)
    # it does not move by itself: no frame loop, no timer in the view
    view = lift_fn(deck, "jnGraphView")
    assert "requestAnimationFrame" not in view and "setInterval" not in view
    # a note's own graph, beside its backlinks
    assert "jnRefsSide(R,n,page);" in lift_fn(deck, "jnRefsMount")
    from junoview import branding
    assert "graph" in branding._ICON_PATHS
    assert "'jn-vw-graph':'graph view" in deck
