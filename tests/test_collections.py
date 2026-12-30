"""Collections.

A collection is a fourth saved kind (kind:'collection') that builds a view
like a notebook from cells and images collected from other notebooks, with
notes of your own. Its items are collected cells (refs, with the deck's kept
copies) or notes. Each may carry `under`, what is linked beneath it, so that
expanding the item shows code and notes linked to it. A note under a figure
can be hidden.
"""
from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook.deck_schema import validate_deck
from junoview.notebook.presentations import as_presentations


def _js():
    return assets.load("js/deck/64-collections.js")


def _tools():
    """the part holding text boxes, shapes and riders (64d)"""
    return assets.load("js/deck/64d-presentation-tools.js")


# what colNormItem asks of its own part, besides colBoxNorm: the kinds'
# least sizes, the shapes, the entrances, the movements, a colour
_ITEM_FNS = ("colBoxMin", "colShapeIds", "colAnimFxs", "colMotionIds",
             "colHex", "colIsFurn")


def test_it_is_a_deck_part():
    parts = assets.DECK_PARTS
    assert "64-collections" in parts
    assert parts.index("62-pptx-import") < parts.index("64-collections") \
        < parts.index("99-boot")
    assert "colBoot();" in assets.load("js/deck/99-boot.js")


def test_the_store_knows_the_kind():
    decks = assets.load("js/deck/10-decks.js")
    norm = decks.split("  function normPres(p,stem,how){")[1]
    assert "if(p&&p.kind==='collection') return colNorm(p,stem,how);" in norm
    # one rule for absorbing embedded copies, a deck's and a collection's
    assert "  function embAbsorb(p,ns,stem,how){" in decks
    assert "    names=embAbsorb(p,ns,stem,how);\n" in norm
    assert "embAbsorb(p,ns,stem,how);" in lift_fn(
        assets.load("js/deck/64-collections.js"), "colNorm")
    # (the summary reads the deck's facts -- presFacts, its item count
    # among them -- rather than the whole deck)
    assert "col:isColPres(p),items:isColPres(p)?p.items:0," in decks
    assert "items:Array.isArray(p.items)?p.items.length:0};" in decks
    save = assets.load("js/deck/60-saving-and-export.js")
    assert "var refs=isColPres(p)?colRefsOf(p):[];" in save


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_items_are_shape_checked_on_the_way_in():
    import subprocess
    import tempfile
    from pathlib import Path
    js = _js()
    src = ("function splitRef(r){var i=String(r).indexOf('::');"
           "return i<0?[null,String(r)]:[String(r).slice(0,i),"
           "String(r).slice(i+2)];}\n"
           "function deep(o){return JSON.parse(JSON.stringify(o));}\n"
           + lift_fn(js, "colId") + "\n" + lift_fn(js, "colFin") + "\n"
           + lift_fn(js, "colBoxNorm") + "\n"
           + "\n".join(lift_fn(js, f) for f in _ITEM_FNS) + "\n"
           + lift_fn(js, "colNormItem") + "\n"
           + "function ns(a){return a.indexOf('::')>=0?a:'nb::'+a;}\n"
           + "var raw=" + json.dumps([
               {"id": "a", "k": "cell", "ref": "fig1", "title": "F",
                "meta": {"cls": "k-figure"}, "fold": 1,
                "under": [{"k": "note", "md": "why"},
                          {"k": "cell", "ref": "x::c2",
                           "under": [{"k": "note", "md": "too deep"}]},
                          {"k": "nonsense"}]},
               {"k": "note", "md": "# Hello"},
               {"k": "cell"},
               "junk"]) + ";\n"
           + "console.log(JSON.stringify(raw.map(function(x){"
             "return colNormItem(x,ns,true);})));\n")
    cmd, env = js_engine()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    out = json.loads([ln for ln in r.stdout.splitlines()
                      if ln.startswith("[")][-1])
    cell, note, nocell, junk = out
    assert cell["ref"] == "nb::fig1" and cell["src"] == "nb"
    assert cell["fold"] == 1 and cell["meta"] == {"cls": "k-figure"}
    # linked items are one level deep; junk among them is dropped
    assert [u["k"] for u in cell["under"]] == ["note", "cell"]
    assert "under" not in cell["under"][1]
    assert note["k"] == "note" and note["md"] == "# Hello" and note["id"]
    assert nocell is None and junk is None


def test_the_project_file_keeps_a_collection():
    deck = {"name": "Blocking", "kind": "collection", "slides": [],
            "folder": "Work",
            "items": [
                {"id": "a", "k": "cell", "ref": "nb::fig", "src": "nb",
                 "title": "Figure", "cap": "<i>c</i>",
                 "meta": {"cls": "k-figure has-fig", "kind": "figure",
                          "bad": {"x": 1}},
                 "under": [{"id": "b", "k": "note", "md": "why"},
                           {"id": "c", "k": "cell", "ref": "nb::code"}],
                 "fold": 1, "at": 5},
                {"id": "d", "k": "note", "md": "summary"},
                {"k": "cell"}, 7],
            "emb": {"nb::fig": {"html": "<div class=\"cardbody\"></div>",
                                "title": "Figure"},
                    "bad": {"html": ""}}}
    out = as_presentations({"presentations": [deck]})
    assert len(out) == 1
    c = out[0]
    assert c["kind"] == "collection" and c["slides"] == []
    assert c["folder"] == "Work"
    assert [i["id"] for i in c["items"]] == ["a", "d"]
    first = c["items"][0]
    assert first["meta"] == {"cls": "k-figure has-fig", "kind": "figure"}
    assert [u["id"] for u in first["under"]] == ["b", "c"]
    assert first["fold"] == 1 and first["cap"] == "<i>c</i>"
    assert list(c["emb"]) == ["nb::fig"]
    # and the validator does not ask a collection for slides
    assert not [p for p in validate_deck(c) if p.level == "error"]


def test_every_door_is_there():
    page = assets.load("html/page.html")
    deck = assets.load("html/deck.html")
    # File > New in the editor, and the side panel's New (not the reader's
    # File, where Collect showing and a cell's Collect are)
    # the reader's File and the rail's New both offer it
    assert page.count('data-for="pr-newcol"') == 2
    assert deck.count('data-for="pr-newcol"') == 1
    assert 'id="pr-newcol"' in page
    # Collect showing on the Filters tab, beside Save as view
    keep = page.split('id="ab-saveview"')[1].split("</span></span>")[0]
    assert 'id="ab-collect"' in keep and "Collect showing" in keep
    # a Collect button on every notebook card (and trace clones)
    app = assets.app_js()
    wire = app.split("  function wireCardBehaviors(shell,stem){")[1]
    assert "b.className='cell-collect';" in wire
    assert "b.innerHTML=bic('collect')+' Collect';" in wire
    assert "window.SemCollect.card(b,colStem,card);" in wire
    js = _js()
    assert "window.SemCollect={" in js
    assert "var nb=$('#pr-newcol');" in js
    assert "var cs=$('#ab-collect');" in js


def test_it_opens_as_its_own_tab():
    rev = assets.load("js/deck/50-review-and-overview.js")
    assert "if(isColPres(pres)){openCollection(nm);return;}" \
        in rev
    # (a binder's mark comes first in the same line)
    assert ("bic(isCol?'newcol':isView?'newview'" in rev)
    assert "if(typeof colSync==='function') colSync();" in rev
    strip = assets.load("js/deck/55-sections-and-strip.js")
    assert "if(isColPres(pres)){openCollection(name);return true;}" in strip
    app = assets.app_js()
    assert "function tabList(){return APP.order.concat(APP.traces,APP.cols);}" \
        in app
    assert "var welcoming=canOpen&&!deckOn&&!colOn&&" in app
    assert ("if(a&&a.collection){setHash('#/pres/'"
            "+encodeURIComponent(a.title));return;}") in app
    # it reads like a notebook: code folded, not a trace's open code
    assert "defBy[k]=newF(!!(sh&&sh.trace&&!sh.collection));" in app


def test_the_feed_keeps_copies_and_links():
    js = _js()
    # a collected cell's picture is a kept copy, taken now
    assert "cloneBody(ref,true)" in lift_fn(js, "colTaken")
    cap = lift_fn(js, "colCapture")
    assert "var e=colTaken(ref); if(!e) return false;" in cap
    assert "embStore(embAt(ref),e);" in cap
    # the card's own facts ride along so the filters read it the same
    item = lift_fn(js, "colItemFromCard")
    for k in ("'kind','role','note','noout','labelled','ck'",
              "return /^(k-|has-|ckmain-)/.test(c);"):
        assert k in item
    # "its code" is what Plot trace finds, minus the figure itself
    code = lift_fn(js, "colCodeCards")
    assert "var g=lineageForItem(it.ns);" in code
    assert "if(s.ns===it.ns||!s.hasCode) return;" in code
    # what is linked folds away, and says what it holds
    render = lift_fn(js, "colRender")
    assert "fb.className='col-fold';" in render
    assert "ub.hidden=!open;" in render
    assert "if(A.wireCardBehaviors) A.wireCardBehaviors(sec,colKey(name));" \
        in render
    # Remove can be undone
    assert "[['Undo',function(){" in lift_fn(js, "colRemove")


def test_the_help_says_how():
    help_ = assets.load("html/help.html")
    assert "<h3>Collections: cells from any notebook, with your " \
        "notes</h3>" in help_
    fmt = open("DECK-FORMAT.md", encoding="utf-8").read()
    assert '"collection" for a collection' in fmt
    assert "| `items` | list | For a collection:" in fmt


# ---------------------------------------------------------------------------
# A collection as an endless canvas. `layout: "canvas"` lays it out in both
# directions; each top-level item may carry `box` {x, y, w, h} (CSS px on the
# plane at 100%, no h: as tall as its content). The feed keeps the boxes and
# ignores them; the order of `items` stays the reading order.
# ---------------------------------------------------------------------------

def _node(src: str):
    """Run a script through the suite's JS engine; its last JSON line."""
    import subprocess
    import tempfile
    from pathlib import Path
    cmd, env = js_engine()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln[:1] in "[{"][-1])


# the same raw boxes go through both normalisers; what comes out must be
# the same box on both sides, or a save and a reload would move it
_RAW_BOXES = [
    {"x": 40, "y": 24, "w": 464},                     # fits its content
    {"x": 10.5, "y": -3.4, "w": 480.6, "h": 300.5},   # rounded
    {"x": -2e7, "y": 2e7, "w": 50, "h": 50},          # clamped
    {"x": 1, "y": 2, "w": 9000, "h": 0},              # h 0: fits
    {"x": 1, "y": 2, "w": 300, "h": -5},              # h below 0: fits
    {"x": "1", "y": 2, "w": 300},                     # a string: no box
    {"x": True, "y": 2, "w": 300},                    # a bool: no box
    {"y": 2, "w": 300},                               # no x: no box
    {"x": 1, "y": 2},                                 # no w: no box
    "box",                                            # not one at all
]


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_box_is_the_same_box_in_both_normalisers():
    from junoview.notebook.presentations import _collection_box
    js = _js()
    got = _node(lift_fn(js, "colFin") + "\n" + lift_fn(js, "colBoxMin")
                + "\n" + lift_fn(js, "colBoxNorm")
                + "\nvar raw=" + json.dumps(_RAW_BOXES) + ";\n"
                + "console.log(JSON.stringify(raw.map(colBoxNorm)));\n")
    py = [_collection_box(b) for b in _RAW_BOXES]
    assert got == py
    assert py[0] == {"x": 40, "y": 24, "w": 464}
    assert py[1] == {"x": 11, "y": -3, "w": 481, "h": 301}
    assert py[2] == {"x": -1000000, "y": 1000000, "w": 200, "h": 80}
    assert py[3] == {"x": 1, "y": 2, "w": 4000}
    assert py[4] == {"x": 1, "y": 2, "w": 300}
    assert py[5:] == [None] * 5
    # NaN and Infinity are no numbers either (json.loads lets them in)
    assert _collection_box({"x": float("nan"), "y": 1, "w": 300}) is None
    assert _collection_box({"x": 1, "y": float("inf"), "w": 300}) is None


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_store_keeps_the_layout_and_the_boxes():
    js = _js()
    src = ("function splitRef(r){var i=String(r).indexOf('::');"
           "return i<0?[null,String(r)]:[String(r).slice(0,i),"
           "String(r).slice(i+2)];}\n"
           "function deep(o){return JSON.parse(JSON.stringify(o));}\n"
           "function nsKey(a,b){return a+'::'+b;}\n"
           "function normRef(a){return a;}\n"
           "function embAbsorb(){}\n"
           # colNorm keeps how a canvas plays, by colPlayNorm
           + "\n".join(lift_fn(js, f) for f in (
               "colId", "colFin", "colBoxNorm", "colPlayFxs", "colPlayDef",
               "colPlayNorm", "colNormItem", "colRideNorm", "colNorm")
                       + _ITEM_FNS)
           + "\nvar p=" + json.dumps({
               "name": "Board", "kind": "collection", "layout": "canvas",
               "items": [
                   {"id": "a", "k": "cell", "ref": "nb::fig",
                    "box": {"x": 24, "y": 24, "w": 464},
                    "under": [{"id": "b", "k": "note", "md": "why",
                               "box": {"x": 1, "y": 1, "w": 300}}]},
                   {"id": "c", "k": "note", "md": "hi",
                    "box": {"x": 512, "y": 24, "w": 464, "h": 240}},
                   {"id": "d", "k": "note", "md": "junk box",
                    "box": {"x": "far", "y": 0, "w": 300}}]}) + ";\n"
           + "var q=JSON.parse(JSON.stringify(p));q.layout='grid';\n"
           + "console.log(JSON.stringify([colNorm(p,'nb'),colNorm(q,'nb')]));\n")
    canvas, other = _node(src)
    assert canvas["layout"] == "canvas"
    assert "layout" not in other           # only "canvas" is a layout
    a, c, d = canvas["items"]
    assert a["box"] == {"x": 24, "y": 24, "w": 464}
    assert c["box"] == {"x": 512, "y": 24, "w": 464, "h": 240}
    assert "box" not in d                  # placed again when drawn
    # what is linked under an item rides in its box: it has none
    assert "box" not in a["under"][0]
    # the order is the reading order, whatever the boxes say
    assert [i["id"] for i in canvas["items"]] == ["a", "c", "d"]


def test_the_project_file_keeps_a_canvas_exactly():
    deck = {"name": "Board", "kind": "collection", "slides": [],
            "layout": "canvas",
            "items": [
                {"id": "a", "k": "cell", "ref": "nb::fig", "src": "nb",
                 "box": {"x": 24, "y": 24, "w": 464},
                 "under": [{"id": "b", "k": "note", "md": "why",
                            "box": {"x": 1, "y": 1, "w": 300}}]},
                {"id": "c", "k": "note", "md": "hi",
                 "box": {"x": 512, "y": -40, "w": 600, "h": 240}},
                {"id": "d", "k": "note", "md": "junk",
                 "box": {"x": None, "y": 0, "w": 300}},
                {"id": "e", "k": "note", "md": "no box"}]}
    out = as_presentations({"presentations": [deck]})[0]
    assert out["layout"] == "canvas"
    boxes = {i["id"]: i.get("box") for i in out["items"]}
    assert boxes == {"a": {"x": 24, "y": 24, "w": 464},
                     "c": {"x": 512, "y": -40, "w": 600, "h": 240},
                     "d": None, "e": None}
    assert "box" not in out["items"][0]["under"][0]
    # saved and read again: the same document, to the pixel
    again = as_presentations(json.loads(json.dumps(
        {"presentations": [out]})))[0]
    assert again == out
    # a layout that is not "canvas" is not kept; a feed has none
    feed = as_presentations([{**deck, "layout": "grid"}])[0]
    assert "layout" not in feed
    assert feed["items"][0]["box"] == {"x": 24, "y": 24, "w": 464}
    # the validator knows both keys
    assert not [p for p in validate_deck(out) if p.level == "error"]


def test_a_collection_saved_before_the_canvas_opens_as_before():
    old = {"name": "Old", "kind": "collection", "slides": [],
           "items": [{"id": "a", "k": "note", "md": "x"}]}
    out = as_presentations([old])[0]
    assert "layout" not in out and "box" not in out["items"][0]
    js = _js()
    # the feed is what a collection with no layout draws
    assert "var canvas=colIsCanvas(model);" in lift_fn(js, "colRender")
    assert "function colIsCanvas(model){return !!(model&&model.layout"\
        "==='canvas');}" in js


def test_the_schema_and_the_format_say_so():
    from junoview.notebook.deck_schema import DECK_KEYS
    assert DECK_KEYS["layout"][0] is str
    assert "canvas" in DECK_KEYS["layout"][1]
    assert "`box`" in DECK_KEYS["items"][1]
    fmt = open("DECK-FORMAT.md", encoding="utf-8").read()
    assert "| `layout` | str | For a collection: `\"canvas\"`" in fmt
    row = [ln for ln in fmt.splitlines() if ln.startswith("| `items` |")][0]
    assert "`box` {x, y, w, h}" in row and "reading order" in row


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_masonry_places_in_order_without_overlap():
    js = _js()
    src = ("var COL_W=464,COL_GAP=24,COL_M=24,COL_SNAP=8;\n"
           "function colBoxStyle(){}\nfunction colSettle(){}\n"
           + "\n".join(lift_fn(js, f) for f in (
               "colClamp", "colHt", "colCols", "colPlaceStart",
               "colPlaceInto", "colPlace", "colIsFurn"))
           + lift_fn(_tools(), "colFurnSize")
           + r"""
      function cv(vw,z,items,hts){return {vw:vw,z:z,model:{items:items},
        hts:hts,boxes:{}};}
      function mk(n){var a=[];for(var i=0;i<n;i++) a.push({id:'i'+i});return a;}
      var out={};
      // 1366-wide view at 100%: two columns, shortest first, in order
      var it=mk(5),h={i0:300,i1:100,i2:120,i3:50,i4:80};
      var c=cv(1351,1,it,h);colPlace(c,it,false);
      out.two=it.map(function(x){return x.box;});
      out.cols=[colCols(cv(1000,1,[],{})),colCols(cv(1351,1,[],{})),
        colCols(cv(1351,0.5,[],{})),colCols(cv(1351,0.2,[],{})),
        colCols(cv(300,1,[],{}))];
      // a new item goes below everything already placed
      var more=it.concat([{id:'n'}]);var c2=cv(1351,1,more,h);
      colPlace(c2,[more[5]],false);out.next=more[5].box;
      // Arrange: from the top, and a height of its own is kept
      it[1].box.h=400;var c3=cv(1351,1,it,h);colPlace(c3,it,true);
      out.arranged=it.map(function(x){return x.box;});
      console.log(JSON.stringify(out));
    """)
    out = _node(src)
    two = out["two"]
    assert [b["x"] for b in two] == [24, 512, 512, 512, 24]
    # every box on the 8px grid, none on top of another
    def overlap(a, b, ha, hb):
        return (a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"]
                and a["y"] < b["y"] + hb and b["y"] < a["y"] + ha)
    hts = [300, 100, 120, 50, 80]
    for i, a in enumerate(two):
        assert a["y"] % 8 == 0 and a["w"] == 464
        for j in range(i + 1, len(two)):
            assert not overlap(a, two[j], hts[i], hts[j])
    # how many columns the view holds at this zoom, one to four
    assert out["cols"] == [2, 2, 4, 4, 1]
    # below the lowest box, never beside it
    assert out["next"]["y"] >= max(b["y"] + hts[i]
                                   for i, b in enumerate(two))
    arr = out["arranged"]
    assert arr[0]["y"] == 24 and arr[1]["h"] == 400


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_view_and_the_edges_keep_what_is_on_screen():
    js = _js()
    src = ("var COL_W=464,COL_GAP=24,COL_M=24,COL_SNAP=8,COL_ZMIN=0.2,"
           "COL_ZMAX=2;\nvar held=[],scrolled=[];\n"
           "function colHold(el,p){held.push(p.transform);}\n"
           "function colBoxStyle(){}\nfunction colViewSoon(){}\n"
           "function colZoomLabel(){}\n"
           + "\n".join(lift_fn(js, f) for f in (
               "colClamp", "colHt", "colExtent", "colDots", "colScrollTo",
               "colZoomAt", "colNormalise"))
           + r"""
      function el(){return {style:{},scrollTo:function(){},
        set scrollLeft(v){scrolled.push(['l',v]);},
        set scrollTop(v){scrolled.push(['t',v]);}};}
      var items=[{id:'a',box:{x:24,y:24,w:464}},{id:'b',box:{x:512,y:24,w:464,h:300}}];
      var cv={model:{items:items},hts:{a:200},z:1,sx:1000,sy:500,vw:1000,boxes:{},
        vh:400,pw:-1,ph:-1,zW:0,view:el(),space:el(),plane:el()};
      var out={};
      colExtent(cv);
      out.space=[cv.space.style.width,cv.space.style.height];
      out.dots0=cv.space.style.backgroundSize;
      // zoom about a point: the plane point under it stays under it
      var px=300,py=200,ax=cv.sx+px/cv.z,ay=cv.sy+py/cv.z;
      colZoomAt(cv,0.5,px,py);
      out.after=[cv.z,cv.sx+px/cv.z,cv.sy+py/cv.z,ax,ay];
      out.held=held.slice();
      // in a run of steps the spacer only grows and the dots keep their
      // pitch: both are put right when the run stops
      out.inRun=[cv.space.style.width,cv.space.style.backgroundSize,!!cv.dT];
      clearTimeout(cv.dT);colDots(cv);colExtent(cv);
      out.spaceZ=[cv.space.style.width,cv.space.style.backgroundSize];
      colZoomAt(cv,9);out.clamped=cv.z;
      out.grown=cv.space.style.width;clearTimeout(cv.dT);
      // a box dropped past the left and top edges: all shift back, and
      // the scroll moves with them
      cv.z=1;cv.sx=0;cv.sy=0;items[0].box.x=-100;items[0].box.y=-30;
      colNormalise(cv);
      out.norm=items.map(function(i){return [i.box.x,i.box.y];});
      out.scroll=[cv.sx,cv.sy];
      console.log(JSON.stringify(out));
    """)
    out = _node(src)
    # the boxes' extent plus a viewport of room right and below
    assert out["space"] == [f"{976 + 1000}px", f"{324 + 400}px"]
    z, ax2, ay2, ax, ay = out["after"]
    assert z == 0.5 and abs(ax2 - ax) < 1e-6 and abs(ay2 - ay) < 1e-6
    # the zoom is a held transform, never an inline style on the plane
    assert out["held"] == ["scale(0.5)"]
    assert out["dots0"] == "24px 24px"
    assert out["inRun"] == [f"{976 + 1000}px", "24px 24px", True]
    assert out["spaceZ"] == [f"{round((976 + 2000) * 0.5)}px",
                             "12px 12px"]   # the dots stay 12px apart
    assert out["clamped"] == 2
    # zoomed in, the room the scroll needs is there at once
    assert out["grown"] == f"{976 * 2 + 1000}px"
    assert out["norm"] == [[24, 24], [636, 78]]
    assert out["scroll"] == [124, 54]


def test_a_move_does_not_draw_the_collection_again():
    js = _js()
    wire = lift_fn(js, "colCanvasWire")
    # while the pointer is down only held values are written; the one
    # transform is held on the box and on what rides it
    assert "var tr='translate('+(s.nx-s.x0)+'px,'+(s.ny-s.y0)+'px)';" in wire
    assert "colHold(s.box,{transform:tr," in wire
    assert "getBoundingClientRect" not in wire.split(
        "function frame(s,last){")[1].split("function end(")[0]
    # ... and the drop keeps the change without a redraw
    end = wire.split("function end(e,cancel){")[1].split("cv.end=end;")[0]
    assert "colSaveQuiet(cv.model,true);" in end
    assert "colRender" not in end and "colCommit" not in end
    quiet = lift_fn(js, "colSaveQuiet")
    assert "if(model===pres) markDirty(!hist);" in quiet
    assert "sh._colDrawn.sig=colDrawSig(model);" in quiet
    assert "colRender" not in quiet
    # the layout is part of what a drawing was drawn from
    assert "model.layout||''" in lift_fn(js, "colDrawSig")


def test_undo_reaches_a_collection():
    decks = assets.load("js/deck/10-decks.js")
    state = lift_fn(decks, "histState")
    assert "items:isColPres(pres)?colHistItems(pres):undefined," in state
    assert "layout:(isColPres(pres)&&pres.layout)||undefined," in state
    restore = lift_fn(decks, "histRestore")
    assert "if(isColPres(pres)){colHistRestore(d);return;}" in restore
    js = _js()
    assert "colRefresh(pres.name);" in lift_fn(js, "colHistRestore")
    boot = lift_fn(js, "colBoot")
    assert "if(y||e.shiftKey) redo(); else undo();" in boot
    assert "if(A.active!==colKey(pres.name)" in boot
    # the switch is one step, and what it places joins it
    lay = lift_fn(js, "colSetLayout")
    assert lay.index("colSaveQuiet(model,true);") < lay.index(
        "colCanvasSettle(sh);")
    assert "if(total){colAdoptPlaced(cv.model,cv);colSettle(cv);}" in \
        lift_fn(js, "colPlacePending")
    adopt = lift_fn(js, "colAdoptPlaced")
    assert "histSnap=histState();" in adopt


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_fold_is_not_an_undo_step():
    js = _js()
    got = _node(lift_fn(js, "colHistItems") + r"""
      var p={items:[{id:'a',k:'note',md:'x',fold:1,box:{x:1,y:2,w:300}},
        {id:'b',k:'note',md:'y'}]};
      var s=colHistItems(p);
      console.log(JSON.stringify([s,p.items[0].fold]));
    """)
    snap, still = got
    assert "fold" not in snap[0] and snap[0]["box"] == {"x": 1, "y": 2,
                                                         "w": 300}
    assert still == 1      # the collection itself keeps its fold


def test_the_canvas_doors():
    js = _js()
    pair = lift_fn(js, "colLayoutPair")
    assert "'scrollview','Feed'" in pair and "'layouts','Canvas'" in pair
    assert "b.setAttribute('aria-pressed'" in pair
    tools = lift_fn(js, "colCanvasTools")
    for word in ("'Out'", "'100%'", "'In'", "'Fit all'", "'Arrange'"):
        assert word in tools
    # words plus icons, every one of them
    assert tools.count("colBtn(bic(") == 5
    bar = lift_fn(js, "colBar")
    assert "'Earlier'" in bar and "'Later'" in bar
    # the one function that shows an item, for the outline and for playing
    assert "colBringIntoView(name,a.dataset.col);" in lift_fn(js,
                                                             "colRender")
    assert "show:colBringIntoView" in js
    app = assets.app_js()
    assert "if(S&&S.afterFilter) S.afterFilter();" in app
    assert "APP.resizeEmbeds=resizeEmbeds;" in app
    # the kept view is this browser's, not the document's
    assert "'jv-colview:'+SCOPE+':'+name" in js
    assert "localStorage" not in lift_fn(js, "colSaveQuiet")


def test_the_help_says_how_the_canvas_works():
    help_ = assets.load("html/help.html")
    sec = help_.split("<h3>Collections:")[1].split("<h3>")[0]
    for words in ("<b>Feed</b> and <b>Canvas</b>", "<b>Fit all</b>",
                  "<b>Arrange</b>", "<b>Earlier</b>", "<kbd>Alt</kbd>",
                  "<kbd>Ctrl</kbd>+wheel"):
        assert words in sec


# ---------------------------------------------------------------------------
# canvas edge cases
# ---------------------------------------------------------------------------

def test_a_box_too_big_for_a_float_is_no_box_and_no_crash():
    # a 400-digit integer: json.loads reads it as an int that float()
    # cannot hold (OverflowError stopped the project loading); JSON.parse
    # reads it as Infinity, which colBoxNorm drops -- so both drop it
    big = "1" + "0" * 400
    text = ('{"presentations":[{"name":"c","kind":"collection","items":['
            '{"id":"a","k":"note","md":"x","box":{"x":' + big
            + ',"y":0,"w":300}},'
            '{"id":"b","k":"note","md":"y","box":{"x":1,"y":2,"w":300,'
            '"h":' + big + '}}]}]}')
    out = as_presentations(json.loads(text))[0]
    a, b = out["items"]
    assert "box" not in a
    # a height that is no number is no height: the box fits its content
    assert b["box"] == {"x": 1, "y": 2, "w": 300}


# what the growing boxes are worked out with, lifted together
# what the canvas settles with, lifted together (the canvas settles, and a
# box never covers another unless you put it there)
_SETTLE_FNS = ("colItemById", "colHt", "colOnScreen", "colViewCentre",
               "colOwed", "colMeasure", "colMathSet", "colSettleSoon",
               "colSettle", "colCards", "colWarm", "colCool", "colUnwarm",
               "colStaleNext", "colPass", "colPair", "colApart",
               "colKeepApart", "colOver", "colUnder", "colMeet")
# a box as the browser has it: drawn in full (col-measuring) it is as tall
# as its content; set aside off screen it is as tall as it was last drawn.
# Measuring one costs `cost` ms of a clock the test keeps, and the tasks
# the canvas asks for wait in a queue the test runs
_SETTLE_STUBS = r"""
      var COL_GAP=24,COL_SNAP=8,COL_VIEWN=4;
      var window={},colMathGone=false;
      var styled=[];function colBoxStyle(cv,g,it){styled.push(it.id);}
      function colExtent(){}
      var adopted=0;function colAdoptPlaced(){adopted++;}
      function colMeasureDone(){}
      function $$(q,g){return g.imgs||[];}
      var clock=0,reads=[],queue=[];
      var performance={now:function(){return clock;}};
      function setTimeout(f){queue.push(f);return queue.length;}
      function clearTimeout(){}
      function run(){var n=0;while(queue.length){queue.shift()();n++;}
        return n;}
      function box(id,truth,cost){
        var cl={};
        return {dataset:{col:id},truth:truth,cost:cost||1,shown:null,
          style:{width:'464px'},
          classList:{add:function(c){cl[c]=1;},remove:function(c){
            delete cl[c];},contains:function(c){return !!cl[c];},
            toggle:function(c,on){if(on) cl[c]=1; else delete cl[c];}},
          get offsetHeight(){reads.push(this.dataset.col);
            clock+=this.cost;
            return cl['col-measuring']?this.truth:this.shown;}};
      }
      /* a canvas of these items, each believed `hts`, really `truth` */
      function canvas(items,hts,truth,cost){
        var cv={model:{items:items},hts:{},real:{},hw:{},boxes:{},
          sh:{el:{hidden:false}},view:{isConnected:true},
          z:1,sx:0,sy:0,vw:1000,vh:600};
        cv.sh._cv=cv;
        items.forEach(function(it){var id=it.id;
          cv.hts[id]=hts[id];cv.real[id]=1;
          cv.boxes[id]=box(id,(truth||{})[id]||hts[id],(cost||{})[id]);
          cv.boxes[id].shown=hts[id];});
        return cv;
      }
      function ys(cv){var o={};cv.model.items.forEach(function(i){
        o[i.id]=i.box.y;});return o;}
      function by(cv,id){return cv.model.items.filter(function(i){
        return i.id===id;})[0];}
      function grid(){return [
          {id:'A',box:{x:24,y:24,w:464}},     // grows
          {id:'B',box:{x:24,y:248,w:464}},    // under it
          {id:'D',box:{x:24,y:372,w:464}},    // under B
          {id:'C',box:{x:512,y:24,w:464}},    // beside it
          {id:'E',box:{x:24,y:150,w:464,over:['A']}}];}   // yours, on it
      var H={A:200,B:100,D:100,C:300,E:40};
"""


#: and what rides what, which the pass and a drop ask (64d)
_RIDE_FNS = ("colIsFurn", "colRideOn", "colRideMap")


def _settle(js, body):
    both = js + "\n" + _tools()
    return _node(_SETTLE_STUBS + "\n".join(lift_fn(both, f)
                                           for f in _SETTLE_FNS + _RIDE_FNS)
                 + body)


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_box_that_grows_moves_what_it_lies_on_and_nothing_springs_back():
    """The pass is the one thing that moves a box the user did not move. A
    box that grows (here: measured taller once the canvas settles) has the
    boxes it now lies on moved down a gap below it, in order down the column.
    One beside it and one the user put on it stay. When it shrinks nothing
    comes back: the gap stays, and Arrange closes it."""
    js = _js()
    out = _settle(js, r"""
      var out={};
      var cv=canvas(grid(),H,{A:400});
      cv.stale={A:1};colSettle(cv);
      out.grown=ys(cv);out.hA=cv.hts.A;out.adopted=adopted;
      out.left=[cv.stale,cv.owe,queue.length];
      // it shrinks: measured, and nothing moves
      cv.boxes.A.truth=200;cv.stale={A:1};adopted=0;styled=[];colSettle(cv);
      out.shrunk=ys(cv);out.after=[adopted,styled.length,cv.hts.A];
      // an undo puts the places from before the growing back while A is
      // tall again: they are kept apart, as part of the undo
      cv.boxes.A.truth=400;cv.stale={A:1};colSettle(cv);
      by(cv,'B').box.y=248;by(cv,'D').box.y=372;adopted=0;
      out.n=colPass(cv);out.undone=ys(cv);out.adopted2=adopted;
      // nothing to do: nothing moves, nothing is kept, nothing is read
      reads=[];adopted=0;styled=[];
      out.idle=[colPass(cv),styled.length,adopted,reads.length];
      console.log(JSON.stringify(out));
    """)
    assert out["grown"] == {"A": 24, "B": 448, "D": 576, "C": 24, "E": 150}
    assert out["hA"] == 400 and out["adopted"] == 1
    assert out["left"] == [None, 0, 0]
    # shrunk: the gap stays (A 24-224, B still at 448)
    assert out["shrunk"] == out["grown"]
    assert out["after"] == [0, 0, 200]
    assert out["n"] == 2 and out["undone"] == out["grown"]
    assert out["adopted2"] == 1
    assert out["idle"] == [0, 0, 0, 0]


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_box_you_drop_stays_exactly_where_you_put_it():
    """verify5: a box dropped onto the lower part of a box that had grown
    was moved off it, 1,752px down -- the room the grown box kept went
    below it. Now a drop names the boxes it lies on -- measured, and only
    those it does lie on -- and the PASS leaves it there."""
    js = _js()
    out = _settle(js, r"""
      var out={};
      var items=grid();
      // A grew to 2,000px: what was under it went down (settled first)
      var cv=canvas(items,H,{A:2000});cv.stale={A:1};colSettle(cv);
      out.pushed=ys(cv);
      // C dropped onto A's lower part, and onto nothing else
      var C=by(cv,'C');C.box.x=88;C.box.y=1600;
      colOver(cv,[C]);adopted=0;styled=[];
      out.over=C.box.over;out.moved=colPass(cv);out.C=[C.box.x,C.box.y];
      // a neighbour believed short but owed a measuring is measured
      // first: it is really under the drop, so it is named
      var it2=[{id:'P',box:{x:24,y:24,w:464}},{id:'Q',box:{x:24,y:400,w:464}},
               {id:'R',box:{x:600,y:24,w:464}}];
      var c2=canvas(it2,{P:100,Q:100,R:100},{P:500});
      c2.stale={P:1};reads=[];
      by(c2,'Q').box.y=440;colOver(c2,[by(c2,'Q')]);
      out.q=[by(c2,'Q').box.over,reads,c2.hts.P,c2.stale];
      // ...and moved off it, a drop onto nothing names nothing
      by(c2,'Q').box.x=1200;colOver(c2,[by(c2,'Q')]);
      out.none=by(c2,'Q').box.over||null;
      // dropped while A's growing is still owed: A is measured, the drop
      // names what it lies on NOW, and what A's growing moves goes round
      // the box you dropped -- never under it, never it off its place
      var c4=canvas(grid(),H,{A:800});c4.stale={A:1};adopted=0;reads=[];
      var X=by(c4,'C');X.box.x=24;X.box.y=600;
      colOver(c4,[X]);
      out.owed=[X.box.over,ys(c4),adopted];
      out.after=[colPass(c4),X.box.y];
      // dropped into clear space just below the foot of a column whose
      // top box has grown, unmeasured (verify6, 0-400 ms after Show
      // code): the column is pushed below the drop, and the drop names
      // nothing
      var c5=canvas([{id:'G',box:{x:24,y:24,w:464}},
                     {id:'X',box:{x:24,y:248,w:464}},
                     {id:'D',box:{x:512,y:24,w:464}}],
                    {G:200,X:100,D:150},{G:300});
      c5.stale={G:1};
      var D5=by(c5,'D');D5.box.x=24;D5.box.y=400;
      colOver(c5,[D5]);
      out.clear=[D5.box.over||null,ys(c5),c5.hold];
      console.log(JSON.stringify(out));
    """)
    # A 24-2024: B, D under it pushed below; E (yours) stays on it
    assert out["pushed"]["B"] == 2048 and out["pushed"]["E"] == 150
    assert out["over"] == ["A"]
    assert out["moved"] == 0 and out["C"] == [88, 1600]
    # P measured (500px, owed): Q at 440 lies on it; R, beside, is not
    # read at all
    assert out["q"] == [["P"], ["P"], 500, None]
    assert out["none"] is None
    # dropped half a second after Code On, at Fit all, a box landed where
    # it was put and was pushed 1,212px down a moment later (verify5's
    # fuzzer, seed 206); then the pass made before naming slid what A's
    # growing pushed under the drop, and named it (verify6). The drop
    # names A -- what it lies on as it lands, A measured -- and B and D,
    # pushed by A, go below it (600 + 300 + 24 -> 928). What that moved
    # is the drop's own change, not kept apart
    over, places, adopted = out["owed"]
    assert over == ["A"]
    assert places == {"A": 24, "B": 928, "D": 1056, "C": 600, "E": 150}
    assert adopted == 0
    assert out["after"] == [0, 600]
    # G 24-324 now: X pushed to 352 would lie on D (400-550), so it goes
    # below D; nothing is named. Nothing is owed any more: nothing held
    over, places, hold = out["clear"]
    assert over is None
    assert places == {"G": 24, "X": 576, "D": 400}
    assert hold is None
    # nothing settles the canvas with the box where it was, before the
    # drop or a run of keys: it would move the box you are moving
    wire = lift_fn(_js(), "colCanvasWire")
    end = wire[wire.index("function end(e,cancel){"):]
    # (put there through colPutAt, which keeps a rider's place on its host
    # in step)
    land = end.index("colPutAt(cv,s.it,s.nx,s.ny);")
    assert "colSettle(" not in end[:land]
    keys = wire.split("view.addEventListener('keydown',")[1]
    assert "colSettle(" not in keys.split("colNudgeSoon(cv,box);")[0]
    # its pairs are named where the boxes are as it lands, then the pass,
    # holding the boxes you moved
    over_fn = lift_fn(_js(), "colOver")
    assert over_fn.index("colMeasure(cv,need);") < over_fn.index(
        "colUnder(") < over_fn.index("colPass(cv,cv.stale,true,fix);")


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_width_alone_names_nothing_new():
    """verify5: narrowed by its corner, width only, a box wrapped from 292
    to 468px onto the one below and named it in `over` -- yours, so it
    could stay under it for good. A width alone names nothing new: what
    the content wraps onto, and what the box is widened across, is the
    PASS's to move; of the pairs it was in, those still on each other
    stay yours."""
    js = _js()
    out = _settle(js, r"""
      var out={};
      var it=[{id:'A',box:{x:24,y:24,w:464}},{id:'B',box:{x:24,y:344,w:464}},
              {id:'C',box:{x:512,y:24,w:464}}];
      var cv=canvas(it,{A:292,B:166,C:200});
      // narrowed: 248 wide, 468 tall now
      it[0].box.w=248;cv.boxes.A.truth=468;
      colOver(cv,[{it:it[0],wo:true}]);
      out.narrow=[it[0].box.over||null,cv.hts.A,colPass(cv),it[1].box.y];
      // widened over C: named nothing, C (beside it, as high) moved below
      var c2=canvas([{id:'A',box:{x:24,y:24,w:464}},
                     {id:'C',box:{x:512,y:24,w:464}}],{A:292,C:200});
      c2.model.items[0].box.w=700;c2.boxes.A.truth=200;
      colOver(c2,[{it:c2.model.items[0],wo:true}]);
      out.wide=[c2.model.items[0].box.over||null,colPass(c2),
        c2.model.items[1].box.y];
      // D dropped onto E and F, then G onto D and E (yours); D narrowed
      // off F and G: those pairs lapse, E's stays; widened again across
      // F and G: nothing new
      var c3=canvas([{id:'D',box:{x:24,y:24,w:700}},
                     {id:'E',box:{x:24,y:100,w:464}},
                     {id:'F',box:{x:600,y:24,w:464}},
                     {id:'G',box:{x:2000,y:24,w:200}}],
                    {D:200,E:200,F:100,G:80});
      var D=c3.model.items[0],G=c3.model.items[3];
      colOver(c3,[D]);G.box.x=440;G.box.y=150;colOver(c3,[G]);
      out.dropped=[D.box.over.slice(),G.box.over.slice()];
      D.box.w=400;c3.boxes.D.truth=220;colOver(c3,[{it:D,wo:true}]);
      out.narrowed=[D.box.over.slice(),G.box.over.slice(),
        c3.hts.D];
      D.box.w=700;c3.boxes.D.truth=200;colOver(c3,[{it:D,wo:true}]);
      out.wider=[D.box.over,G.box.over];
      console.log(JSON.stringify(out));
    """)
    # nothing named; B moved a gap below A's 468 (24+468+24 -> 520), by
    # the pass the narrowing makes (the next has nothing to do)
    assert out["narrow"] == [None, 468, 0, 520]
    assert out["wide"] == [None, 0, 248]
    assert out["dropped"] == [["E", "F"], ["D", "E"]]
    assert out["narrowed"] == [["E"], ["E"], 220]
    assert out["wider"] == [["E"], ["E"]]
    wire = lift_fn(_js(), "colCanvasWire")
    assert "colOver(cv,[s.nh&&s.nh!==s.h0?s.it:{it:s.it,wo:true}]);" in wire
    keys = wire.split("view.addEventListener('keydown',")[1]
    assert "||(cv.nIds[it.id]={it:it,wo:true});" in keys
    # the keys that move it, or give it a height, make its place yours
    assert keys.count("n.wo=false;") == 2


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_box_owed_a_measuring_moves_nothing_until_it_is_measured():
    """A narrowing undone gives a box its width back while it is believed as
    tall as it had been narrow, and the pass must not push the box under it
    down for good. A box owed a measuring is left out of every pass made
    before it is measured (the view's first, one in the task of the user's
    action, the one a drop makes before it names its pairs): what it really
    is decides."""
    js = _js()
    out = _settle(js, r"""
      var out={};
      function two(truthA){
        var it=[{id:'V',box:{x:24,y:24,w:464}},
                {id:'A',box:{x:24,y:700,w:464}},
                {id:'B',box:{x:24,y:1020,w:464}}];
        // A believed 468 (narrow, before the undo), really truthA
        return canvas(it,{V:100,A:468,B:100},{V:150,A:truthA,B:100});
      }
      // one in view owed too: the view's pass comes first
      var cv=two(292);cv.stale={V:1,A:1};colSettle(cv);
      out.view=[ys(cv).B,JSON.stringify(cv.stale)];run();
      out.viewEnd=[ys(cv).B,cv.hts.A];
      // only A owed, settled in the task of what you did
      var c2=two(292);c2.stale={A:1};colSettle(c2);
      out.task=ys(c2).B;run();out.taskEnd=ys(c2).B;
      // it really grew: measured, it moves B
      var c3=two(600);c3.stale={A:1};colSettle(c3);run();
      out.grew=ys(c3).B;
      console.log(JSON.stringify(out));
    """)
    assert out["view"] == [1020, '{"A":1}']
    assert out["viewEnd"] == [1020, 292]
    assert out["task"] == 1020 and out["taskEnd"] == 1020
    assert out["grew"] == 1328          # 700 + 600 + 24, below A


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_canvas_settles_the_view_first_and_the_rest_in_short_tasks():
    """verify5: Text size on a canvas measured six boxes a task off screen
    -- long tasks of 58-71 ms at 4x, 230 ms more per click than before;
    then two in one task still made one of 50-58 ms. The boxes owed a
    measuring in view are measured first, a few a task; the rest nearest
    the view first, one a task; the PASS once all are known (and once the view
    is). Never while a box is held, a run of keys is moving one, or the
    canvas is not on screen."""
    js = _js()
    out = _settle(js, r"""
      var out={},items=[],H2={},T={},C={};
      // four in view (y < 600), eight below it, each 100 believed and
      // really 350 in view, 250 below it; one off screen costs 7 ms to
      // measure
      for(var i=0;i<12;i++){var id='b'+i,on=i<4;
        items.push({id:id,box:{x:24+488*(i%2),y:on?24+300*Math.floor(i/2)
          :900+300*(i-4),w:464}});
        H2[id]=100;T[id]=on?350:250;C[id]=on?1:7;}
      var cv=canvas(items,H2,T,C),st={};
      items.forEach(function(it){st[it.id]=1;});cv.stale=st;
      colSettle(cv);
      out.first=reads.slice();out.passed=styled.slice();
      out.tasks=[];
      while(queue.length){reads=[];queue.shift()();out.tasks.push(reads);}
      out.stale=cv.stale;out.owe=cv.owe;
      // every box apart at its real height, in its column
      var bad=0;items.forEach(function(a){items.forEach(function(b){
        if(a!==b&&a.box.x===b.box.x&&a.box.y<b.box.y
           &&a.box.y+cv.hts[a.id]+24>b.box.y) bad++;});});
      out.hts=items.map(function(it){return cv.hts[it.id];});
      out.bad=bad;
      // zoomed out (Fit all), ten in view: a few a task, the first at
      // once (all 27 in one task were 210-270 ms at 4x)
      var it10=[],h10={},t10={};
      for(var j=0;j<10;j++){var jd='v'+j;
        it10.push({id:jd,box:{x:24,y:24+260*j,w:464}});h10[jd]=100;
        t10[jd]=200;}
      var c10=canvas(it10,h10,t10);c10.z=0.2;c10.stale={};
      it10.forEach(function(x){c10.stale[x.id]=1;});
      reads=[];colSettle(c10);var m10=[reads.length];
      while(queue.length){reads=[];queue.shift()();m10.push(reads.length);}
      out.many=[m10,c10.stale];
      // held, keys running, not on screen: nothing measured, and owed
      var h=canvas([{id:'x',box:{x:24,y:24,w:464}}],{x:100},{x:300});
      h.stale={x:1};reads=[];
      h.g={};colSettle(h);out.held=[reads.length,h.owe];h.g=null;
      h.nT=1;colSettleSoon(h);out.keys=[queue.length,h.owe];h.nT=null;
      h.sh.el.hidden=true;colSettle(h);out.hidden=[reads.length,h.owe];
      // a box whose maths MathJax cannot set yet keeps the height it was
      // measured at, and is measured once MathJax is there: the rest
      // settles meanwhile
      var ready=false,there;
      window.jvMath={settle:function(g){return g.dataset.col!=='m'||ready;},
        ensure:function(){return new Promise(function(r){there=r;});}};
      var mm=canvas([{id:'m',box:{x:24,y:24,w:464}},
                     {id:'n',box:{x:24,y:200,w:464}}],{m:100,n:100},
                    {m:400,n:100});
      mm.stale={m:1,n:1};colSettle(mm);run();
      out.math1=[mm.hts.m,JSON.stringify(mm.stale),!!mm.mw,queue.length];
      ready=true;there();
      setImmediate(function(){
        run();out.math2=[mm.hts.m,mm.stale,mm.model.items[1].box.y];
        // a box drawn from a kept copy has nothing marked waiting: before
        // MathJax is there, text that reads as TeX waits all the same
        var up=false,came;
        window.jvMath={settle:function(){return true;},
          ready:function(){return up;},
          hint:function(t){return t.indexOf('$')>=0;},
          ensure:function(){return new Promise(function(r){came=r;});}};
        var kk=canvas([{id:'k',box:{x:24,y:24,w:464}},
                       {id:'p',box:{x:24,y:200,w:464}}],{k:100,p:100},
                      {k:400,p:100});
        kk.boxes.k.textContent='the index, $B(t)$';
        kk.boxes.p.textContent='a price of $5';
        kk.stale={k:1,p:1};colSettle(kk);run();
        out.math3=[kk.hts.k,kk.hts.p,JSON.stringify(kk.stale),
                   JSON.stringify(kk.mw)];
        up=true;came();
        setImmediate(function(){
          run();out.math4=[kk.hts.k,kk.stale,kk.model.items[1].box.y];
          console.log(JSON.stringify(out));
        });
      });
    """)
    # the view first, in one task -- and the PASS for it at once: b2,
    # under b0 grown to 350, moved
    assert sorted(out["first"]) == ["b0", "b1", "b2", "b3"]
    assert out["passed"] == ["b2", "b3"]
    assert out["hts"] == [350] * 4 + [250] * 8
    # then one a task, nearest the view first
    assert out["tasks"] == [["b4"], ["b5"], ["b6"], ["b7"], ["b8"], ["b9"],
                            ["b10"], ["b11"]]
    assert out["stale"] is None and out["owe"] == 0 and out["bad"] == 0
    assert out["many"] == [[4, 4, 2], None]
    assert out["held"] == [0, 1] and out["keys"] == [0, 1]
    assert out["hidden"] == [0, 1]
    assert out["math1"] == [100, "{\"m\":1}", True, 0]
    assert out["math2"] == [400, None, 448]
    # unmarked TeX before MathJax: both wait (a false yes, the price,
    # only waits), each keeping its height, then measured
    assert out["math3"][:2] == [100, 100]
    assert [json.loads(x) for x in out["math3"][2:]] == [{"k": 1, "p": 1}] * 2
    assert out["math4"] == [400, None, 448]
    js = _js()
    # the moment after the last change, but never more than 600 ms after
    # the first
    soon = lift_fn(js, "colSettleSoon")
    assert "Math.max(0,Math.min(150,cv.sAt+600-t))" in soon


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_big_box_off_screen_is_drawn_a_card_a_task():
    """A box with code linked under it is a thousand elements or more, and
    drawing it in full off screen to measure it is a long task. Its cards
    are drawn one a task, top first, not painted meanwhile, and the last is
    drawn as the box is measured. A held box lets the half-drawn one go, its
    cards set aside again."""
    js = _js()
    out = _settle(js, r"""
      var out={};
      /* box g gets a top card and n-1 linked under it; each card costs
         `cost` ms to draw, the box `cost` ms to read once they are */
      function cards(g,n,cost,hid){
        function card(k){var at={},cl={};if(hid&&hid[k]) cl['is-hidden']=1;
          return {k:k,classList:{contains:function(c){return !!cl[c];}},
            hasAttribute:function(a){return a in at;},
            setAttribute:function(a,v){at[a]=v;},
            removeAttribute:function(a){delete at[a];},
            get offsetHeight(){reads.push(g.dataset.col+k);clock+=cost;
              return 50;}};}
        var top=card(0),ub={hidden:false},cs=[];
        for(var i=1;i<n;i++) cs.push(card(i));
        cs.forEach(function(c,i){c.nextElementSibling=cs[i+1]||null;});
        ub.firstElementChild=cs[0]||null;
        var under={classList:{contains:function(c){return c==='col-under';}},
          lastChild:ub};
        g.firstChild={firstChild:top,lastChild:n>1?under:top};
        g.cards=[top].concat(cs);g.ub=ub;
      }
      function warm(g){return g.cards.filter(function(c){
        return c.hasAttribute('data-warm');}).map(function(c){return c.k;});}
      var items=[{id:'v',box:{x:24,y:24,w:464}},
                 {id:'big',box:{x:24,y:1200,w:464}},
                 {id:'far',box:{x:24,y:2400,w:464}}];
      var cv=canvas(items,{v:100,big:100,far:100},{v:300,big:900,far:200},
                    {v:1,big:20,far:5});
      cards(cv.boxes.big,4,20);
      cv.stale={v:1,big:1,far:1};
      colSettle(cv);out.tasks=[reads.slice()];out.warm=[];
      while(queue.length){reads=[];queue.shift()();out.tasks.push(reads);
        out.warm.push([warm(cv.boxes.big).join(''),
          cv.wg?cv.wg.dataset.col:0]);}
      out.hts=[cv.hts.v,cv.hts.big,cv.hts.far];out.stale=cv.stale;
      // another box comes first (scrolled nearer it): the half-drawn one
      // is let go, its cards set aside again, and still owed; then drawn
      // again from its top
      var c2=canvas([{id:'b2',box:{x:24,y:1200,w:464}},
                     {id:'n2',box:{x:24,y:2400,w:464}}],{b2:100,n2:100},
                    {b2:700,n2:300},{b2:10,n2:5});
      cards(c2.boxes.b2,3,10);c2.stale={b2:1,n2:1};reads=[];
      colSettle(c2,false,true);
      out.first=[warm(c2.boxes.b2).join(''),reads.slice()];
      queue.length=0;c2.sy=2700;reads=[];colSettle(c2,false,true);
      out.moved=[warm(c2.boxes.b2).join(''),c2.wg,reads.slice(),
        JSON.stringify(c2.stale)];
      c2.sy=0;reads=[];colSettle(c2,false,true);run();
      out.again=[reads.slice(),c2.hts.b2,c2.stale];
      // its drawer folded, or its linked cards hidden by the Filters:
      // one card to draw, measured at once
      var c3=canvas([{id:'f',box:{x:24,y:1200,w:464}},
                     {id:'h',box:{x:600,y:1200,w:464}}],{f:100,h:100},
                    {f:300,h:300},{f:3,h:3});
      cards(c3.boxes.f,3,3);c3.boxes.f.ub.hidden=true;
      cards(c3.boxes.h,3,3,{1:1,2:1});
      c3.stale={f:1,h:1};reads=[];colSettle(c3,false,true);
      var t3=[reads.slice()];
      while(queue.length){reads=[];queue.shift()();t3.push(reads);}
      out.folded=t3;
      // settled in the task of what you did (a drop, an undo, a showing)
      // with nothing owed in view: nothing is drawn or read there -- THE
      // PASS runs, and the box off screen is measured in a task of its
      // own (an undo of a resize whose box had scrolled away measured it
      // in the undo's task, 2026-10-18)
      var c4=canvas([{id:'o',box:{x:24,y:1200,w:464}}],{o:100},{o:300},
                    {o:30});
      c4.stale={o:1};reads=[];clock=0;colSettle(c4);
      out.inter=[reads.slice(),clock,queue.length];run();
      out.inter.push(reads.slice(),c4.hts.o,c4.stale);
      console.log(JSON.stringify(out));
    """)
    # the view at once; then the big box a card a task (cards 0, 1, 2),
    # unpainted, and measured with its last; then the far one
    assert out["tasks"] == [["v"], ["big0"], ["big1"], ["big2"], ["big"],
                            ["far"]]
    assert out["warm"][:3] == [["0", "big"], ["01", "big"],
                               ["012", "big"]]
    assert out["warm"][3][1] == 0
    assert out["hts"] == [300, 900, 200] and out["stale"] is None
    assert out["first"] == ["0", ["b20"]]
    assert out["moved"] == ["", None, ["n2"], '{"b2":1}']
    assert out["again"] == [["b20", "b21", "b2"], 700, None]
    assert out["folded"] == [["f"], ["h"]]
    assert out["inter"] == [[], 0, 1, ["o"], 300, None]
    # the attribute is not one what changed watches: drawing a card is no
    # change in its box
    js = _js()
    assert ".col-box .card[data-warm]{content-visibility:visible;}" in \
        assets.load("css/app.css")
    assert "'data-warm'" not in js[js.index("var COL_SIZERS="):][:200]


def _lift_after(src: str, marker: str) -> str:
    """the function literal that starts at `marker`'s `function(`, cut out
    by brace depth (an observer's callback, inside colCanvasBuild)"""
    i = src.index(marker)
    i = src.index("function(", i)
    j = src.index("{", i)
    depth = 0
    for k in range(j, len(src)):
        if src[k] == "{":
            depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0:
                return src[i:k + 1]
    raise AssertionError("unbalanced braces after " + marker)


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_any_change_inside_a_box_owes_it_a_measuring():
    """verify5: a box whose last linked card the Filters hid was never
    measured again -- Its code under it with Code Hidden grew it from 399
    to 1,597px unseen, over 3 boxes. Change is seen by one observer of the
    canvas's content: anything added, taken away or restyled in a way
    that sizes it, inside any box, marks that box owed a measuring -- and
    by a ResizeObserver on every drawn box, which marks it too rather
    than believing the frame it saw."""
    js = _js()
    build = lift_fn(js, "colCanvasBuild")
    mo = _lift_after(build, "cv.mo=new MutationObserver(")
    ro = _lift_after(build, "cv.ro=new ResizeObserver(")
    out = _node(lift_fn(js, "colChanged") + r"""
      var settled=0,seen=0,COL_SIZERS=[];
      function colSettleSoon(){settled++;}
      function colFiltersSeen(){seen++;return true;}
      function colExtent(){}
      function colSbw(){}
      var skipped={};
      function colSkipped(g){return !!skipped[g.dataset.col];}
      function el(boxId,o){o=o||{};return {ownerSVGElement:o.svg||null,
        getAttribute:function(){return o.now===undefined?null:o.now;},
        closest:function(){return boxId?BOX[boxId]:null;}};}
      var BOX={a:{dataset:{col:'a'},classList:{contains:function(){
          return false;}}},
        h:{dataset:{col:'h'},classList:{contains:function(c){
          return c==='col-hset';}}}};
      var sh={el:{}},view={},cv={sh:sh,hts:{a:300,h:200},stale:null};
      sh._cv=cv;
      var onMut=""" + mo + r""";
      var onSize=""" + ro + r""";
      var out={};
      // a card's class inside box a; the box itself; inside a drawing;
      // outside every box
      onMut([{target:el('a')}]);out.inside=[cv.stale,settled,cv.chg];
      cv.stale=null;cv.chg=null;settled=0;
      onMut([{target:BOX.a},{target:el('a',{svg:{}})},{target:el(null)},
             // an attribute written as it was (the Filters applied again
             // write every fold's data-open): no change
             {type:'attributes',attributeName:'data-open',oldValue:'',
              target:el('a',{now:''})}]);
      out.ignored=[cv.stale,settled,cv.chg||null];
      // ...and one that did change (a fold opened again) is one
      onMut([{type:'attributes',attributeName:'data-open',oldValue:null,
              target:el('a',{now:''})}]);
      out.opened=[cv.stale,cv.chg];cv.stale=null;cv.chg=null;settled=0;
      // the shell's own style: Text and Figure size
      onMut([{target:sh.el}]);out.shell=[seen,settled];settled=0;
      // drawn at another height: owed, not believed
      cv.stale=null;
      onSize([{target:BOX.a,borderBoxSize:[{blockSize:420.4}]}]);
      out.drawn=[cv.stale,cv.hts.a,settled];cv.stale=null;settled=0;
      onSize([{target:BOX.a,borderBoxSize:[{blockSize:300.2}]},
              {target:BOX.h,borderBoxSize:[{blockSize:900}]}]);
      out.same=[cv.stale,settled];
      // set aside off screen: what it was last drawn at -- unless it has
      // no height at all yet
      skipped.a=1;onSize([{target:BOX.a,borderBoxSize:[{blockSize:336}]}]);
      out.aside=[cv.stale,cv.hts.a];
      delete cv.hts.a;
      onSize([{target:BOX.a,borderBoxSize:[{blockSize:336}]}]);
      out.none=[cv.stale,cv.hts.a];
      console.log(JSON.stringify(out));
    """)
    # owed a measuring, and changed since it was drawn (a redraw measures
    # it again: what it is drawn as is not what was measured)
    assert out["inside"] == [{"a": 1}, 1, {"a": 1}]
    assert out["ignored"] == [None, 0, None]
    assert out["opened"] == [{"a": 1}, {"a": 1}]
    assert out["shell"] == [1, 1]
    assert out["drawn"] == [{"a": 1}, 300, 1]
    assert out["same"] == [None, 0]
    assert out["aside"] == [None, 300]
    assert out["none"] == [{"a": 1}, 336]
    # what it watches: the plane's whole subtree -- what is added and
    # taken away, and every attribute that can size something -- and the
    # shell's style
    assert ("cv.mo.observe(plane,{subtree:true,childList:true,"
            "attributes:true,\n        attributeOldValue:true,"
            "attributeFilter:COL_SIZERS});") in build
    # what drawing it changed is dropped, only where it was drawn: the
    # Filters applied again to a canvas drawn before the change must not
    # open a fold that was closed, off screen
    show = lift_fn(js, "colShow")
    assert "if(fresh) colRender(sh,pres);" in show
    assert "if(fresh) colStaleDrop(sh);" in show
    assert ("cv.mo.observe(sh.el,{attributes:true,attributeFilter:"
            "['style']});") in build
    for a in ("'class'", "'style'", "'hidden'", "'open'", "'data-open'",
              "'data-math'", "'src'"):
        assert a in js[js.index("var COL_SIZERS=["):][:200]
    # ...so nothing else marks a box for a figure drawn live or maths
    # typeset: they are changes inside a box like any other
    assert "stale" not in lift_fn(js, "colPlotPump")
    assert "colStaleAll" not in lift_fn(js, "colRender")


def test_a_card_the_filters_hide_is_gone_not_skipped():
    """Whether a box's cards skip their rendering (off screen) is asked only
    of the cards that show. A card the Filters hide is not drawn at all, and
    would make the box count as off screen for good. A box is set aside only
    when every one of those cards is: one half in view is drawn there, and a
    change there is news."""
    js = _js()
    out = _node(lift_fn(js, "colSkipped") + lift_fn(js, "colCards") + r"""
      // a card: 'shown', 'skipped' (off screen) or 'gone' (the Filters'
      // is-hidden); never asked checkVisibility() without the option,
      // which forces the style of what the browser is skipping
      var plain=0;
      function card(st){var e={checkVisibility:function(o){
          if(!(o&&o.contentVisibilityAuto)) plain++;
          return st==='shown';}};
        return {firstElementChild:e,classList:{contains:function(c){
          return st==='gone'&&c==='is-hidden';}}};}
      function boxOf(top,linked){
        var host={firstChild:card(top)},kids=linked.map(card);
        kids.forEach(function(c,i){c.nextElementSibling=kids[i+1]||null;});
        if(linked.length){
          var ub={hidden:false,firstElementChild:kids[0]};
          host.lastChild={classList:{contains:function(c){
            return c==='col-under';}},lastChild:ub};
        } else host.lastChild=host.firstChild;
        return {firstChild:host};
      }
      console.log(JSON.stringify([
        colSkipped(boxOf('shown',[])),
        colSkipped(boxOf('skipped',[])),
        colSkipped(boxOf('shown',['shown','skipped'])),
        colSkipped(boxOf('shown',['shown','gone'])),
        colSkipped(boxOf('shown',['skipped','gone','gone'])),
        colSkipped(boxOf('shown',['gone','gone'])),
        colSkipped(boxOf('gone',['skipped'])),
        colSkipped(boxOf('gone',['shown'])),
        colSkipped(boxOf('skipped',['skipped','gone'])),
        colSkipped(boxOf('skipped',['shown'])),plain]));
    """)
    assert out == [False, True, False, False, False, False, True, False,
                   True, False, 0]
    # and what is measured is measured drawn in full: no box measured is
    # asked whether it is skipped
    assert "colSkipped" not in lift_fn(js, "colMeasure")


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_box_that_cannot_be_measured_now_is_believed_no_longer():
    """A box the Filters hid loses its place to the first Arrange. Shown
    again, the second must not place it at the height it measured under Code
    Fold as if known for real and owed nothing, or it covers the next. A box
    owed a measuring that cannot be measured now (gone, not placed, sized by
    hand) is not known for real, so what shows, places, arranges or fits it
    again measures it first."""
    js = _js()
    out = _settle(js, r"""
      var COL_W=464,out={};
      var items=[{id:'a',box:{x:24,y:24,w:464}},          // shown
                 {id:'g',box:{x:24,y:300,w:464}},         // the Filters hide it
                 {id:'u'},                                // no place
                 {id:'s',box:{x:512,y:24,w:464,h:300}}];  // sized by hand
      var cv=canvas(items,{a:100,g:186,u:186,s:120},
                    {a:100,g:233,u:233,s:400});
      cv.boxes.g.classList.add('col-gone');
      cv.stale={a:1,g:1,u:1,s:1};
      colSettle(cv);run();
      out.after=[cv.stale,!!cv.real.a,!!cv.real.g,!!cv.real.u,!!cv.real.s];
      // shown again: Arrange measures it, and the one with no place
      cv.boxes.g.classList.remove('col-gone');
      out.owed=colOwed(cv,{all:items.slice(0,3)}).map(function(g){
        return g.dataset.col;});
      console.log(JSON.stringify(out));
    """)
    assert out["after"] == [None, True, False, False, False]
    assert out["owed"] == ["g", "u"]


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_new_note_goes_where_no_box_is():
    """verify5: Add a note on the canvas put the note in the middle of the
    view, over what was there, and named every box under its first 200px
    as yours: it covered 4 boxes and pushed a column 40px down. It goes in
    space no box takes, nearest the middle of the view -- in the view if
    there is room, beside or below it if not -- and names nothing."""
    js = _js()
    out = _node("var COL_W=464,COL_GAP=24,COL_M=24,COL_SNAP=8;\n"
                + "\n".join(lift_fn(js, f) for f in (
                    "colSnap", "colHt", "colViewCentre", "colFreeSpot"))
                + r"""
      function cv(boxes,sx,sy,vw,vh,z){
        var items=boxes.map(function(b,i){return {id:'b'+i,
          box:{x:b[0],y:b[1],w:b[2]}};}),hts={};
        boxes.forEach(function(b,i){hts['b'+i]=b[3];});
        return {model:{items:items},hts:hts,sx:sx,sy:sy,vw:vw,vh:vh,
          z:z||1};}
      function clear(c,s){return c.model.items.every(function(it){
        var b=it.box,h=c.hts[it.id];
        return s.x>=b.x+b.w+24||b.x>=s.x+s.w+24||s.y>=b.y+h+24
          ||b.y>=s.y+280+24;});}
      function inView(c,s){return s.x>=c.sx&&s.x+s.w<=c.sx+c.vw/c.z
        &&s.y>=c.sy&&s.y+280<=c.sy+c.vh/c.z;}
      var out=[];
      // one column on the left: room beside it, in view
      var a=cv([[24,24,464,300],[24,348,464,300],[24,672,464,300]],
               0,300,1300,560);
      var s=colFreeSpot(a,464,280);out.push([s,clear(a,s),inView(a,s)]);
      // two columns and the view no wider: beside them, out of view
      var b=cv([[24,24,464,900],[512,24,464,900]],0,0,1000,560);
      s=colFreeSpot(b,464,280);out.push([s,clear(b,s),inView(b,s)]);
      // a gap in view between two boxes of a column
      var g=cv([[24,24,464,200],[24,700,464,300],[512,24,464,1200]],
               0,0,1000,900);
      s=colFreeSpot(g,464,280);out.push([s,clear(g,s),inView(g,s)]);
      // nothing free within reach: below every box
      var f=cv([[24,24,4000,5000]],0,0,1000,560);
      s=colFreeSpot(f,464,280);out.push([s,clear(f,s)]);
      console.log(JSON.stringify(out));
    """)
    assert out[0][1:] == [True, True] and out[0][0]["x"] >= 512
    assert out[1][1:] == [True, False] and out[1][0]["x"] == 1000
    assert out[2] == [{"x": 24, "y": 312, "w": 464}, True, True]
    assert out[3] == [{"x": 24, "y": 5048, "w": 464}, True]
    note = lift_fn(js, "colAddNote")
    assert "it.box=colFreeSpot(cv,COL_W,COL_NOTE_H);" in note
    assert ".over" not in note and "colUnder" not in note
    assert "colBringIntoView(model.name,it.id,{instant:true,quiet:true});" \
        in note


def test_a_note_being_written_shows_whatever_the_filters():
    """verify5: Add a note with Markdown Hidden focused the editor of a
    note the Filters had hidden -- in a box that was not there. While it
    is written the note shows: kept on show as a pinned cell is, or
    opened if the Filters fold it; drawn again once kept or left, the
    Filters have it as before."""
    js = _js()
    ed = lift_fn(js, "colEditNote")
    assert ("if(card.classList.contains('is-hidden')){\n"
            "      card.classList.add('cell-keep-visible');\n"
            "      if(A.refilter&&sh) A.refilter(sh.el);\n"
            "    } else if(card.classList.contains('collapsed'))\n"
            "      card.classList.add('expanded');") in ed
    assert ed.index("card.classList.add('cell-keep-visible');") \
        < ed.index("ta.focus();")
    # pinned: the Filters do not reach it (app.js)
    app = assets.app_js()
    assert "||c.classList.contains('cell-keep-visible')){" in app


def test_what_decides_from_heights_measures_them_first():
    js = _js()
    keep = lift_fn(js, "colViewKeep")
    # a height owed a measuring is not kept as one believed
    assert "if(cv.real[it.id]&&!(it.id in st)&&colFin(v)&&v>0)" in keep
    # Fit all and placing below measure everything owed first, at once;
    # travelling to a box, that box
    assert "colSettle(cv,true);" in lift_fn(js, "colFitAll")
    assert "colSettle(cv,true);" in lift_fn(js, "colPlaceStart")
    assert "if(colMeasure(cv,colOwed(cv,{only:[top]}))) colSettleSoon(cv);" \
        in lift_fn(js, "colBringIntoView")
    build = lift_fn(js, "colCanvasBuild")
    # the heights this browser kept come back owed a measuring all the
    # same, and so does a placed box never measured
    assert ("if(colFin(v)&&v>0&&v<1e5){hts[id]=v;real[id]=1;\n"
            "            (stale||(stale={}))[id]=1;}});") in build
    assert "if(!real[id]){if(b&&!b.h) (stale||(stale={}))[id]=1;return;}" \
        in build


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_undoing_a_move_puts_the_box_back_in_place():
    js = _js()
    got = _node(lift_fn(js, "colSansBoxes") + r"""
      var a=[{id:'a',k:'note',md:'x',fold:1,box:{x:1,y:2,w:300}}],
          b=[{id:'a',k:'note',md:'x',box:{x:9,y:9,w:400,h:90}}],
          c=[{id:'a',k:'note',md:'changed',box:{x:1,y:2,w:300}}];
      console.log(JSON.stringify([colSansBoxes(a)===colSansBoxes(b),
        colSansBoxes(a)===colSansBoxes(c)]));
    """)
    assert got == [True, False]
    restore = lift_fn(js, "colHistRestore")
    fast = restore.split("colSansBoxes(pres.items)===colSansBoxes(items)")[1]
    fast = fast.split("colPlacePending(cv);\n      return;")[0]
    # in place: the boxes' styles, the extent, the drawing's signature and
    # the figures' fit -- and no drawing again
    for bit in ("colBoxStyle(cv,g,it);", "colExtent(cv);",
                "sh._colDrawn.sig=colDrawSig(pres);", "A.resizeEmbeds("):
        assert bit in fast
    assert "colRefresh" not in fast and "colRender" not in fast
    # drawn again otherwise, the box or the canvas keeps the focus
    assert "back.focus({preventScroll:true});" in restore
    # a box held by the pointer is let go before an undo lands
    assert "if(cv&&cv.letGo) cv.letGo();" in lift_fn(js, "colBoot")


def test_a_press_is_a_click_until_it_moves():
    js = _js()
    wire = lift_fn(js, "colCanvasWire")
    down = wire.split("view.addEventListener('pointerdown',")[1].split(
        "function frame(")[0]
    # the pointer is taken once the press has travelled, never at it --
    # captured at the press, the click on a folded card's head and the
    # double-click on the corner went to the view instead
    assert "setPointerCapture" not in down
    frame = wire.split("function frame(s,last){")[1].split("function end(")[0]
    assert frame.index("s.on=true;") < frame.index(
        "view.setPointerCapture(s.pid)")
    # the box you press comes to the front, wherever you press it
    assert "{colFront(cv,box);return;}" in down
    # a run of arrow-key moves is its own step before anything else
    boot = lift_fn(js, "colBoot")
    assert ("document.addEventListener('pointerdown',function(){\n"
            "      if(colNudgeCv) colNudgeFlushAll();},true);") in boot
    # a held box follows the pointer while the wheel scrolls the canvas
    assert "+(cv.sx-s.sx0)" in frame and "+(cv.sy-s.sy0)" in frame


def test_placing_waits_for_the_filters_and_shows_a_viewful_first():
    js = _js()
    pend = lift_fn(js, "colPending")
    assert "!g.classList.contains('col-gone')" in pend
    # ...placed once the Filters' change is done (applyFilters asks
    # before applyCodeState has set the folds)
    after = lift_fn(js, "colAfterFilter")
    assert "var g=colGoneSync(sh);\n    if(g===2) setTimeout(function(){" \
        in after
    # a box with a place shown again may lie on one placed meanwhile: the
    # canvas settles (THE PASS)
    assert "if(colFiltersSeen(cv)||g) colSettleSoon(cv);" in after
    assert "r=Math.max(r,!gone&&g.classList.contains('col-unplaced')?2:1);" \
        in lift_fn(js, "colGoneSync")
    arr = lift_fn(js, "colArrange")
    assert "delete it.box;" in arr       # hidden: placed when it shows
    place = lift_fn(js, "colPlacePending")
    # two rows of columns at once, then COL_PLACEN boxes a task, so that a
    # task stays short: one box a task
    assert "n=2*P.n" in place
    assert "var list=colPending(cv).slice(0,n);\n      n=COL_PLACEN;" in place
    assert "var COL_PLACEN=1;" in js
    assert "setTimeout(chunk,0);" in place
    css = assets.load("css/app.css")
    assert ".col-box.col-unplaced{display:none;" in css
    # Add a cell on the canvas travels to the box once it is placed
    assert "if(n) colShowWhenPlaced(name,o.id);" in lift_fn(js, "colRender")
    # the editor of a note comes to the front
    # ...and pushes nothing while it is written in (col-editing)
    assert ("if(bx){colFront(sh._cv,bx);bx.classList.add('col-editing');}"
            in lift_fn(js, "colEditNote"))


def test_a_kept_plotly_figure_is_drawn_live_on_the_canvas():
    app = assets.app_js()
    redraw = lift_fn(app, "plotRedraw")
    assert "while(div.firstChild) div.removeChild(div.firstChild);" in redraw
    assert "plotDraw(div);" in redraw
    assert "APP.plotRedraw=plotRedraw;" in app
    js = _js()
    live = lift_fn(js, "colLivePlots")
    assert "{root:cv.view,rootMargin:'50%'}" in live
    assert "(window.SemApp||{}).plotRedraw(d," in lift_fn(js, "colPlotPump")


def test_the_canvas_has_the_window_and_targets_stay_a_size():
    css = assets.load("css/app.css")
    assert "html.col-canvas-on{scrollbar-gutter:auto;}" in css
    assert ".col-zs .col-grip{" in css and ".col-zxs .col-grip{" in css
    assert ".col-zxs .col-box:focus-visible{outline-width:10px;" in css
    assert ".col-box .cardtitle{white-space:normal;" in css
    js = _js()
    gut = lift_fn(js, "colGutter")
    assert "var deck=document.body.classList.contains('deck-open');" in gut
    assert "var on=!!(sh&&sh.collection&&sh._cv&&!sh.el.hidden&&!deck);" \
        in gut
    # the deck, which never scrolls the page, has no gutter either (it would
    # be an empty 15 px strip down its right edge), and the header it shares
    # keeps its width as for a canvas
    assert "html.deck-on{scrollbar-gutter:auto;}" in css
    assert "html.deck-on .apptop{padding-right:var(--jv-sbw,0px);}" in css
    assert "if(deck) colSbwMeasure();" in gut
    assert "de.classList.toggle('deck-on',deck);" in gut
    # ...and the header keeps its width: what the gutter gives up is its
    # padding, a scrollbar's width here, measured once before a canvas is
    # first shown and again from the canvas's own when the page's zoom
    # changes it
    assert ("html.col-canvas-on .apptop{padding-right:var(--jv-sbw,0px);}"
            in css)
    assert "t.style.setProperty('--jv-sbw',g+'px');" in lift_fn(js, "colSbw")
    build = lift_fn(js, "colCanvasBuild")
    assert build.index("colSbwMeasure();") < build.index(
        "var view=document.createElement('div');")
    assert "if(vb) colSbw(vb.inlineSize-cv.vw);" in build
    meas = lift_fn(js, "colSbwMeasure")
    assert "if(colSbwV!=null||!document.body) return;" in meas
    assert "colGutter();" in lift_fn(assets.load(
        "js/deck/55-sections-and-strip.js"), "deckIsolate")
    # Fit all goes as far out as it takes, and says when even that fails
    fit = lift_fn(js, "colFitAll")
    assert "colClamp(want,COL_ZFIT,COL_ZMAX)" in fit
    assert "Some boxes are too far apart to show." in fit


# ---------------------------------------------------------------------------
# The canvas decides from heights it has measured. Arrange pressed soon
# after Code On must not measure the folds half open, and Filters changed
# while the feed showed must not leave a stale height on the canvas.
# ---------------------------------------------------------------------------

def test_arrange_measures_where_a_fold_ends():
    css = assets.load("css/app.css")
    # drawn to be measured, a box's fold runs no transition: the end of
    # a fold, not a frame of it
    assert (".col-box.col-measuring .codebody,.col-plane.col-measure "
            ".codebody{\n  transition:none!important;}") in css
    js = _js()
    arr = lift_fn(js, "colArrange")
    assert "colMeasure(cv,colOwed(cv,{all:list}));" in arr
    meas = lift_fn(js, "colMeasure")
    # every write, then every read
    assert meas.index("g.classList.add('col-measuring');") < meas.index(
        "return g.offsetHeight;")
    # the Code filter's On and Fold change a codewrap's data-open alone;
    # an equation typeset sets data-math: both are seen (COL_SIZERS)
    sz = js[js.index("var COL_SIZERS=["):]
    sz = sz[:sz.index("];")]
    for a in ("'class'", "'data-open'", "'data-math'"):
        assert a in sz
    # the canvas settles from heights it has just measured
    settle = lift_fn(js, "colSettle")
    assert settle.index("colMeasure(") < settle.rindex("colPass(cv);")


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_arrange_measures_what_is_owed_a_measuring():
    """Arrange measures the boxes it places that are owed a measuring,
    were never measured, or were measured at another width than a
    column's -- not all of them again (50ms more of long tasks than
    9256f7d at 4x); what changes a height marks the box."""
    out = _node("var COL_W=464;" + lift_fn(_js(), "colOwed") + r"""
      function g(id){return {id:id,classList:{contains:function(){
        return false;}}};}
      var cv={boxes:{},real:{a:1,b:1,c:1,e:1},stale:{b:1},
        hw:{a:'464px',b:'464px',c:'300px',d:'464px',e:'464px'}};
      var its=['a','b','c','d','e'].map(function(id){cv.boxes[id]=g(id);
        return {id:id,box:id==='e'?{x:0,y:0,w:464,h:90}:{x:0,y:0,w:464}};});
      var all=colOwed(cv,{all:its}).map(function(x){return x.id;});
      var only=colOwed(cv,{only:its}).map(function(x){return x.id;});
      console.log(JSON.stringify([all,only]));
    """)
    # b owed one, c measured narrower, d never measured; e has its own h
    assert out == [["b", "c", "d"], ["b"]]


def test_the_fold_is_the_one_transition_that_changes_a_cards_height():
    """A box measured is measured with its code fold's transition
    stopped (stopping every transition restyled every element of every
    box, twice, for an Arrange). That is enough only while the fold is
    the one transition in the reader that changes how tall something in
    a card is: a new one has to be stopped there too, or named here as
    not in a card."""
    import re as _re
    found = set()
    for name in ("css/core.css", "css/app.css", "css/widget.css"):
        css = assets.load(name)
        for m in _re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
            body = m.group(2).replace(" ", "")
            for t in _re.findall(r"transition:([^;}]+)", body):
                if _re.search(r"(^|,)(all|(max-|min-)?height|grid-template-"
                              r"rows|padding[-a-z]*|margin[-a-z]*|font-size|"
                              r"line-height|width|flex[-a-z]*|top|bottom|"
                              r"inset)\b", t):
                    found.add(m.group(1).strip().split("*/")[-1].strip())
    assert found == {
        ".codebody",      # the code fold, inside a card: stopped
        ".railgraph-b",   # the outline's graph, in the rail
        ".tabstrip",      # the tab strip
        ".tour-hole", ".tour-tip",   # the guided tour
        ".hp-ring",
    }, found


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_canvas_shown_under_other_filters_owes_every_box_a_measuring():
    js = _js()
    got = _node("var COL_PFX='col::';function colKey(n){return COL_PFX+n;}\n"
                "var window={SemApp:{filterSig:function(k){return SIG+k;}}};"
                "var SIG='a';\n"
                + lift_fn(js, "colFiltersSeen") + "\n"
                + lift_fn(js, "colStaleAll") + "\n"
                + lift_fn(js, "colItemSig") + r"""
      function cv(f){return {name:'c',fsig:f,real:{p:1,h:1,n:0},
        boxes:{p:{},h:{},n:{},u:{}},
        model:{items:[{id:'p',box:{x:1,y:2,w:464}},
          {id:'h',box:{x:1,y:2,w:464,h:300}},{id:'n',box:{x:1,y:2,w:464}},
          {id:'u'},{id:'x',box:{x:1,y:2,w:464}}]}};}
      var out=[];
      var c=cv('acol::c');out.push(colFiltersSeen(c),c.stale||null);
      SIG='b';out.push(colFiltersSeen(c),c.stale,c.fsig);
      out.push(colFiltersSeen(c));
      // nothing known to differ from: nothing owed
      var d=cv(null);out.push(colFiltersSeen(d),d.stale||null,d.fsig);
      // an item, as far as how tall it is goes: where it sits is not it
      var a={id:'x',k:'note',md:'hi',box:{x:1,y:2,w:464}};
      var s0=colItemSig(a);a.box.x=900;a.box.y=40;var s1=colItemSig(a);
      a.box.w=300;var s2=colItemSig(a);a.box.w=464;a.fold=1;
      var s3=colItemSig(a);delete a.fold;a.md='longer';
      out.push(s0===s1,s0===s2,s0===s3,s0===colItemSig(a));
      console.log(JSON.stringify(out));
    """)
    # the same filters: nothing; others: every box drawn is owed one, once,
    # placed or not, sized by hand or not (one that cannot be measured now is
    # not known for real once the canvas settles:
    # test_a_box_that_cannot_be_measured_now_is_believed_no_longer)
    assert got[:2] == [False, None]
    assert got[2:6] == [True, {"p": 1, "h": 1, "n": 1, "u": 1}, "bcol::c",
                        False]
    assert got[6:9] == [False, None, "bcol::c"]
    # where the box sits, and how wide (the drawn width is kept apart),
    # is not what it holds; a drawer folded and the words are
    assert got[9:] == [True, True, False, False]
    # where the heights came from goes with them: a redraw, the feed and
    # back, and this browser's kept view
    build = lift_fn(js, "colCanvasBuild")
    assert "(it.k==='cell'&&know.vgen!==vgen)" in build
    assert "(know.isig&&know.isig[id]!==s)" in build
    assert "if(typeof kept.f==='string') fsig=kept.f;" in build
    drop = lift_fn(js, "colCanvasDrop")
    assert "fsig:cv.fsig,isig:cv.isig,vgen:cv.vgen,hw:cv.hw,chg:cv.chg||null," \
        in drop
    # ...and what changed in a box after it was drawn: drawn again, it is
    # what its item and the Filters make of it (verify6: a box whose code
    # you hid came back with it open, believed 166px and 524)
    assert "(know.chg&&know.chg[id])" in build
    # ...and the width each was drawn at: a narrower box is a taller one
    assert "(b&&!b.h&&hw[id]&&hw[id]!==b.w+'px')" in build
    assert "cv.hw[id]=g.style.width;" in lift_fn(js, "colMeasure")
    assert "if(cv.fsig!=null) o.f=cv.fsig;" in lift_fn(js, "colViewKeep")
    # its first showing compares the Filters before it settles
    settle = lift_fn(js, "colCanvasSettle")
    assert settle.index("colFiltersSeen(cv);") < settle.index(
        "colSettle(cv);")
    assert "if(colFiltersSeen(cv)||g) colSettleSoon(cv);" in \
        lift_fn(js, "colAfterFilter")
    app = assets.app_js()
    sig = app[app.index("APP.filterSig=function(stem){"):]
    sig = sig[:sig.index("\n  };") + 4]
    assert "FDEFof(k)" in sig and "onlyFor(k)" in sig and "secF" in sig
    # an undo that changes the width of a box owes it a measuring, which
    # its settling does at once
    fast = lift_fn(js, "colHistRestore").split("var moved=[],refit=[];")[1]
    assert "(cv.hw[it.id]!==b.w+'px'||!cv.real[it.id])" in fast
    assert fast.index("cv.hw[it.id]!==b.w+'px'") < fast.index(
        "(cv.stale||(cv.stale={}))[it.id]=1;") < fast.index("colSettle(cv);")
    got = _node(lift_fn(js, "colHt") + lift_fn(js, "colOnScreen") + r'''
      var cv={z:0.5,sx:1000,sy:400,vw:600,vh:300,hts:{a:200}};
      function it(x,y){return {id:'a',box:{x:x,y:y,w:464}};}
      console.log(JSON.stringify([colOnScreen(cv,it(900,300)),
        colOnScreen(cv,it(2300,400)),colOnScreen(cv,it(1000,1000)),
        colOnScreen(cv,it(1000,190)),colOnScreen(cv,{id:'a'})]));
    ''')
    # in view at 50% (the view is plane x 1000-2200, y 400-1000); one
    # just past its right, one below, one just above; one with no place
    assert got == [True, False, False, False, False]


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_relayout_lets_a_held_box_go_and_says_so():
    js = _js()
    got = _node(lift_fn(js, "colLetGo") + r"""
      function cv(s){return {letGo:function(){return s;}};}
      console.log(JSON.stringify([
        colLetGo(cv({on:true,k:'move'})),colLetGo(cv({on:true,k:'size'})),
        colLetGo(cv({on:true,k:'pan'})),colLetGo(cv({on:false,k:'move'})),
        colLetGo(cv(null)),colLetGo({})]));
    """)
    assert got == ["moving", "sizing", "", "", "", ""]
    tools = lift_fn(js, "colCanvasTools")
    now = tools.split("function now(fn){")[1].split("var zg=")[0]
    assert now.index("var held=colLetGo(cv);") < now.index("fn(cv,held);")
    # (the shorter wording; see test_the_canvas_says_less.py)
    assert "+' went back');" in now
    assert "'. The box you were '+held+' went back first'" in lift_fn(
        js, "colArrange")
    wire = lift_fn(js, "colCanvasWire")
    let = wire.split("cv.letGo=function(){")[1].split("};")[0]
    # as Esc: back where it was, and the release is no click
    assert "end({pointerId:s.pid},true);" in let
    assert "eat=true;" in let
    assert "cv.letGo();return;" in wire          # Esc itself
    assert "if(cv.letGo) cv.letGo();" in lift_fn(js, "colCanvasDrop")
    assert ("and so does pressing Arrange, Fit all or a zoom button "
            "meanwhile") in " ".join(assets.load("html/help.html").split())


def test_what_is_fixed_to_the_right_keeps_its_place_over_a_canvas():
    """The page is 15px wider over a canvas (it gives the window's gutter
    up), so Find and the Variables pane must not move 15px on every switch.
    Every rule that fixes something to the window's right edge takes the
    gutter as a margin over a canvas, or says here why it cannot be open
    beside one."""
    import re as _re
    exempt = {
        ".apptop",       # the header: it takes the gutter as padding
        ".welcome",      # Home: never beside a canvas
        # a group's page, the whole window as Home is, its content
        # centred: nothing on it stands at the window's edge
        ".grouppage",
        ".serverpage",
        ".figmax-bar",   # inside the full-window figure viewer
        # the presenting bar's toggle: shown only while presenting, when
        # no tab can be switched to and a canvas has no scrollbar beside
        # it -- given the gutter it sat 25px from the edge (verify4)
        ".pb-toggle",
    }
    owned = {".docfind": "#docfind", ".selpane.varspane": "#varspane"}
    found = set()
    for name in ("css/app.css", "css/core.css"):
        css = assets.load(name)
        for m in _re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
            sel = m.group(1).strip().split("*/")[-1].strip()
            body = m.group(2).replace(" ", "")
            if "position:fixed" not in body:
                continue
            if _re.search(r"(?<![-\w])right:(?!auto)", body):
                found.add(sel)
    assert found == exempt | set(owned), found
    app_css = assets.load("css/app.css")
    js = _js()
    names = _re.search(r"var COL_SBW_ON=\[([^\]]*)\];", js).group(1)
    names = [n.strip().strip("'") for n in names.split(",")]
    for el in owned.values():
        assert el in names
        assert f"html.col-canvas-on {el}" in app_css
    block = app_css[app_css.index("html.col-canvas-on #docfind"):]
    block = block[:block.index("}") + 1]
    assert "{margin-right:var(--jv-sbw,0px);}" in block
    # centred, half the gutter
    assert ("html.col-canvas-on #doc-toast{margin-left:calc(var(--jv-sbw,"
            "0px) / -2);}") in app_css
    assert "#doc-toast" in names and ".apptop" in names
    assert "#present-bar-show" not in names
    assert "#present-bar-show" not in app_css


# ---------------------------------------------------------------------------
# A box never covers another unless the user put it there. One pass keeps
# the rule whenever the canvas settles: every height measured, the boxes
# swept from the top down, and a box lying over one above it moves down a
# gap below it, unless the user dropped or nudged one onto the other (the
# boxes it was put over are named in its box: `over`).
# ---------------------------------------------------------------------------

# boxes put over by hand go through both normalisers alike
_RAW_OVER = [
    {"x": 1, "y": 2, "w": 300, "over": ["a", "b"]},
    {"x": 1, "y": 2, "w": 300, "over": ["a", "a", "", 3, None, "b", "a"]},
    {"x": 1, "y": 2, "w": 300, "over": []},
    {"x": 1, "y": 2, "w": 300, "over": "a"},
    {"x": 1, "y": 2, "w": 300, "h": 90, "over": [f"i{n}" for n in range(250)]},
]


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_boxes_a_box_was_put_over_are_kept_alike_on_both_sides():
    from junoview.notebook.presentations import _collection_box
    js = _js()
    got = _node(lift_fn(js, "colFin") + "\n" + lift_fn(js, "colBoxMin")
                + "\n" + lift_fn(js, "colBoxNorm")
                + "\nvar raw=" + json.dumps(_RAW_OVER) + ";\n"
                + "console.log(JSON.stringify(raw.map(colBoxNorm)));\n")
    py = [_collection_box(b) for b in _RAW_OVER]
    assert got == py
    assert py[0]["over"] == ["a", "b"]
    assert py[1]["over"] == ["a", "b"]          # ids, each once
    assert "over" not in py[2] and "over" not in py[3]
    assert py[4]["over"] == [f"i{n}" for n in range(200)]   # at most 200
    # the format says so
    fmt = (ROOT / "DECK-FORMAT.md").read_text(encoding="utf-8")
    assert "`over`" in fmt
    from junoview.notebook.deck_schema import DECK_KEYS
    assert "over" in DECK_KEYS["items"][1]


ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent

# the sweep, lifted alone: boxes in, the y each one moved to out
_APART = ("var COL_GAP=24,COL_SNAP=8;\n")


def _apart(js, cases):
    return _node(_APART + lift_fn(js, "colPair") + "\n"
                 + lift_fn(js, "colApart") + "\nvar cases="
                 + json.dumps(cases) + r""";
      console.log(JSON.stringify(cases.map(function(c){
        var ok={};(c.ok||[]).forEach(function(p){ok[colPair(p[0],p[1])]=1;});
        return colApart(c.rs,function(a,b){return !!ok[colPair(a,b)];},
          c.pin);
      })));""")


def _ov(a, b):
    return (a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"]
            and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"])


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_one_rule_on_boxes_you_can_count():
    js = _js()

    def r(i, x, y, h, w=464):
        return {"id": i, "x": x, "y": y, "w": w, "h": h}
    got = _apart(js, [
        # one on another in a column: the lower one moves a gap below
        {"rs": [r("A", 24, 24, 400), r("B", 24, 248, 100)]},
        # ...unless you put it there
        {"rs": [r("A", 24, 24, 400), r("B", 24, 248, 100)],
         "ok": [["B", "A"]]},
        # beside it, touching it, or below it: nothing moves
        {"rs": [r("A", 24, 24, 400), r("C", 488, 100, 100),
                r("D", 24, 424, 100), r("E", 24, 600, 100)]},
        # the same top: the first in the list stays
        {"rs": [r("A", 24, 24, 100), r("B", 24, 24, 50)]},
        # moved, it moves what it now lies over -- down the column, in
        # order, through boxes that span two columns
        {"rs": [r("A", 24, 24, 400), r("B", 24, 248, 100),
                r("C", 24, 372, 100), r("W", 24, 500, 100, 952),
                r("R", 512, 624, 100), r("S", 512, 704, 100)]},
        # a pair of yours among them: B over A stays, C under B moves
        {"rs": [r("A", 24, 24, 200), r("B", 24, 100, 200),
                r("C", 24, 260, 100)], "ok": [["A", "B"]]},
    ])
    assert got[0] == {"B": 448}
    assert got[1] == {}
    assert got[2] == {}
    assert got[3] == {"B": 152}
    # A 24-424; B 448-548; C 576-676; W (both columns) 704-804; R, in
    # the next column, now under W: 832; and S under R
    assert got[4] == {"B": 448, "C": 576, "W": 704, "R": 832, "S": 960}
    assert got[5] == {"C": 328}


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_one_rule_leaves_no_box_on_another_that_is_not_yours():
    """Any boxes at all -- piled, spanning columns, some pairs yours --
    swept once: no two lie on each other but a pair of yours, a box only
    ever moves down, and the same boxes give the same canvas."""
    import random
    js = _js()
    rnd = random.Random(613)
    cases = []
    for n in (2, 5, 12, 27, 60, 200):
        for _ in range(6):
            rs = [{"id": f"b{i}", "x": rnd.choice((24, 512, 1000, 1488))
                   + rnd.choice((0, 0, 0, 40, -16)),
                   "y": rnd.randrange(0, 60 * n, 8),
                   "w": rnd.choice((464, 464, 464, 952, 300, 1200)),
                   "h": rnd.choice((80, 150, 300, 466, 700, 1200))}
                  for i in range(n)]
            ok = []
            for a in rs:
                for b in rs:
                    if a["id"] < b["id"] and _ov(a, b) and rnd.random() < .2:
                        ok.append([a["id"], b["id"]])
            cases.append({"rs": rs, "ok": ok})
    got = _apart(js, cases)
    again = _apart(js, cases)
    assert got == again
    moved_any = 0
    for c, mv in zip(cases, got, strict=True):
        ok = {tuple(sorted(p)) for p in c["ok"]}
        out = []
        for b in c["rs"]:
            y = mv.get(b["id"], b["y"])
            assert y >= b["y"]
            out.append(dict(b, y=y))
        moved_any += len(mv)
        for i, a in enumerate(out):
            for b in out[i + 1:]:
                if _ov(a, b):
                    assert tuple(sorted((a["id"], b["id"]))) in ok, (a, b)
    assert moved_any > 100


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_boxes_you_moved_stay_where_you_put_them():
    """Widened by its corner into the next column, whose top box starts
    higher, a box must not go down from under the pointer with the rest of
    its column, and a drop into clear space below a column whose top box
    just grew must not have the column pushed under it. The pass after a
    drop, a run of keys or a resize holds the boxes the user moved (pin 2):
    whatever else lies on one goes below it, from above it too. Until the
    canvas has settled (pin 1), a box pushed onto one the user moved goes
    below it, while one that grows into it moves it as any box."""
    js = _js()

    def r(i, x, y, h, w=464):
        return {"id": i, "x": x, "y": y, "w": w, "h": h}
    got = _apart(js, [
        # widened (664 wide) across C, which starts higher: C goes below
        # it, and the column under C below C
        {"rs": [r("A", 24, 344, 166, 664), r("C", 512, 24, 533),
                r("C2", 512, 581, 100)], "pin": {"A": 2}},
        # ...the same without the hold: the box you widened went down
        {"rs": [r("A", 24, 344, 166, 664), r("C", 512, 24, 533),
                r("C2", 512, 581, 100)]},
        # G grew to 400: X, pushed to 448, would lie on D (dropped at 500
        # while the canvas had not settled): it goes below D instead
        {"rs": [r("G", 24, 24, 400), r("X", 24, 248, 100),
                r("D", 24, 500, 150)], "pin": {"D": 1}},
        {"rs": [r("G", 24, 24, 400), r("X", 24, 248, 100),
                r("D", 24, 500, 150)]},
        # G grows into the held box: it is moved as any box would be
        {"rs": [r("G", 24, 24, 600), r("D", 24, 500, 150)],
         "pin": {"D": 1}},
        # two you moved, one on the other (not yours): the lower goes
        {"rs": [r("P", 24, 24, 200), r("Q", 24, 100, 200)],
         "pin": {"P": 2, "Q": 2}},
        # held, and yours with what it lies on: nothing moves
        {"rs": [r("A", 24, 24, 400), r("B", 24, 248, 100)],
         "ok": [["B", "A"]], "pin": {"B": 2}},
    ])
    assert got[0] == {"C": 536, "C2": 1096}
    assert got[1] == {"A": 584, "C2": 776}
    assert got[2] == {"X": 680}
    assert got[3] == {"X": 448, "D": 576}
    assert got[4] == {"D": 648}
    assert got[5] == {"Q": 248}
    assert got[6] == {}


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_one_rule_holds_with_boxes_held_where_you_put_them():
    """Any boxes, one or two of them held where you put them: no two lie
    on each other but a pair of yours, a box only ever moves down, and a
    box held alone (pin 2) does not move at all."""
    import random
    js = _js()
    rnd = random.Random(6132)
    cases = []
    for n in (3, 8, 27, 80):
        for _ in range(10):
            rs = [{"id": f"b{i}", "x": rnd.choice((24, 512, 1000))
                   + rnd.choice((0, 0, 40, -16)),
                   "y": rnd.randrange(0, 80 * n, 8),
                   "w": rnd.choice((464, 464, 952, 300, 664)),
                   "h": rnd.choice((80, 150, 300, 466, 900))}
                  for i in range(n)]
            ok = []
            for a in rs:
                for b in rs:
                    if a["id"] < b["id"] and _ov(a, b) and rnd.random() < .2:
                        ok.append([a["id"], b["id"]])
            pin = {rnd.choice(rs)["id"]: 2}
            for b in rnd.sample(rs, min(2, n)):
                pin.setdefault(b["id"], 1)
            cases.append({"rs": rs, "ok": ok, "pin": pin})
    got = _apart(js, cases)
    for c, mv in zip(cases, got, strict=True):
        ok = {tuple(sorted(p)) for p in c["ok"]}
        out = []
        for b in c["rs"]:
            y = mv.get(b["id"], b["y"])
            assert y >= b["y"]
            if c["pin"].get(b["id"]) == 2:
                assert y == b["y"], (b, c["pin"])
            out.append(dict(b, y=y))
        for i, a in enumerate(out):
            for b in out[i + 1:]:
                if _ov(a, b):
                    assert tuple(sorted((a["id"], b["id"]))) in ok, (a, b)


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_one_rule_is_one_sort_and_one_sweep():
    """2000 boxes in four columns, and the top box of each grown 500px
    over the rest: every box under it moves down, in order, and the pass
    meets each box only against the few in its way -- not every pair --
    and takes next to no time. Nothing moved: nothing met at all."""
    js = _js()
    got = _node(_APART + lift_fn(js, "colPair") + "\n"
                + lift_fn(js, "colApart") + r"""
      function col(grown){var rs=[];
        for(var i=0;i<2000;i++) rs.push({id:'b'+i,x:24+488*(i%4),
          y:24+Math.floor(i/4)*224,w:464,h:i<4&&grown?700:200});
        return rs;}
      var met=0,t0=Date.now();
      var mv=colApart(col(true),function(){met++;return false;});
      var ms=Date.now()-t0,ys=[];
      for(var i=0;i<2000;i+=4) ys.push(mv['b'+i]||24);
      var inOrder=ys.every(function(y,k){return !k||y>ys[k-1];});
      var met0=0;var mv0=colApart(col(false),function(){met0++;return false;});
      console.log(JSON.stringify([Object.keys(mv).length,met,ms,inOrder,
        Object.keys(mv0).length,met0]));""")
    moved, met, ms, in_order, moved0, met0 = got
    assert moved == 1996 and in_order     # all under the grown ones
    assert met < 4 * 2000                 # a few per box, not n*n/2
    assert ms < 1000
    assert moved0 == 0 and met0 == 0


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_what_you_put_over_is_yours_until_you_move_it():
    js = _js()
    src = ("function colMeasure(){return 0;}\n"
           + "function colPass(){return 0;}\n"
           + "\n".join(lift_fn(js, f) for f in (
               "colHt", "colOver", "colUnder", "colMeet", "colPair",
               "colApart",
               "colKeepApart"))
           + "\n".join(lift_fn(js + _tools(), f) for f in _RIDE_FNS)
           + "var COL_GAP=24,COL_SNAP=8;\n" + r"""
      var items=[{id:'A',box:{x:24,y:24,w:464}},
                 {id:'B',box:{x:24,y:300,w:464}},
                 {id:'C',box:{x:512,y:24,w:464}},
                 {id:'G',box:{x:24,y:100,w:464}}];   // hidden by the Filters
      var cv={model:{items:items},hts:{A:200,B:100,C:100,G:100},
        real:{A:1,B:1,C:1,G:1},boxes:{},gone:{G:1}};
      function by(){var o={};items.forEach(function(i){o[i.id]=i;});return o;}
      var out={};
      // B dropped onto A: the pair is yours, and the rule leaves it
      items[1].box.y=150;colOver(cv,[items[1]]);
      out.dropped=items[1].box.over.slice();
      colKeepApart(cv,by());out.kept=items[1].box.y;
      // A dropped onto C, then moved again: A's own pairs are new, and
      // B's naming of A lapses (moved by you, the pair is yours no more)
      items[0].box.x=600;colOver(cv,[items[0]]);
      out.aOver=items[0].box.over.slice();out.bOver=items[1].box.over||null;
      // ...so B, still on A, is no longer yours there: it moves
      items[0].box.x=24;colOver(cv,[items[0]]);
      out.aOver2=items[0].box.over||null;out.bOver2=items[1].box.over||null;
      // a box the Filters hide is no pair, and lies on nothing
      out.noGone=(items[0].box.over||[]).indexOf('G')<0;
      console.log(JSON.stringify(out));
    """)
    out = _node(src)
    assert out["dropped"] == ["A"]          # G is hidden: not named
    assert out["kept"] == 150
    assert out["aOver"] == ["C"] and out["bOver"] is None
    # back over B by your hand: now A names B
    assert out["aOver2"] == ["B"] and out["bOver2"] is None
    assert out["noGone"]
    # the moments a pair becomes yours, and when it stops being
    wire = lift_fn(js, "colCanvasWire")
    assert wire.count("colOver(cv,[s.it]);") == 1    # a drop
    assert ("colOver(cv,[s.nh&&s.nh!==s.h0?s.it:{it:s.it,wo:true}]);"
            in wire)                                       # a resize
    assert "var n=(cv.nIds||(cv.nIds={}))[it.id]" in wire          # the keys
    assert "colOver(cv,Object.keys(ids)" in lift_fn(js, "colNudgeFlush")
    # a note you add is not put over anything (it goes where no box is)
    assert "colUnder" not in lift_fn(js, "colAddNote")
    # Arrange gives every box a new box: none names another any more
    place = lift_fn(js, "colPlaceInto")
    # (a text box or a shape keeps its own width, a column's at most)
    assert ("var b={x:COL_M+k*(COL_W+COL_GAP),y:y,w:fz?Math.min(COL_W,fz.w)"
            ":COL_W};") in place
    assert "over" not in place


def test_text_size_and_what_draws_content_anew_owe_a_measuring():
    """verify4: Text size bigger x3 left 12 boxes on others -- it is the
    shell's --mdscale, no class changes, and nothing marked a box; and
    after an Arrange at 100% the canvas still believed it was measured at
    140%, so 140% set on the notebook tab was missed on the way back."""
    js = _js()
    build = lift_fn(js, "colCanvasBuild")
    assert "cv.mo.observe(sh.el,{attributes:true,attributeFilter:['style']});" \
        in build
    assert "if(colChanged(cv,rs)) colSettleSoon(cv);" in build
    assert "if(sh._cv===cv&&colFiltersSeen(cv)) ch=true;" in lift_fn(
        js, "colChanged")
    # the Filters' signature carries both sizes (app.js)
    app = assets.app_js()
    sig = app[app.index("APP.filterSig=function(stem){"):]
    assert "f:figAll,m:mdAll" in sig[:sig.index("\n  };")]
    assert "el.style.setProperty('--mdscale',mdAll);" in app
    # Arrange measures every box under the sizes now, and says so
    arr = lift_fn(js, "colArrange")
    assert "if(A.filterSig) cv.fsig=A.filterSig(colKey(cv.name));" in arr
    # a font arriving, the page's zoom: nothing in the page changes, so
    # they are listened for (maths set late and a live figure change what
    # is in a box, and the one observer sees them)
    boot = lift_fn(js, "colBoot")
    assert "document.fonts.addEventListener('loadingdone',colRedrawn);" in boot
    # the window another size (or the page's zoom): an output is capped at
    # 62% of the window's height, so a box with a long one is as tall as
    # the window says (verify6). Not a resize event the page sends itself
    assert "var w=colWinSize(); if(w===wsz) return;" in boot
    assert "wsz=w;colRedrawn({resized:true});" in boot
    assert "max-height:min(440px,62vh)" in assets.core_css()
    red = lift_fn(js, "colRedrawn")
    # a canvas not on screen owes every box; one on screen the boxes out of
    # view -- those in view are drawn, and the ResizeObserver sees them;
    # MathJax's own fonts only the boxes with maths in them; the window
    # another size, every box (one half in view is drawn only there); a
    # canvas not drawn (its feed shows) every height it knew, when drawn
    got = _node("function colOnScreen(cv,it){return it.id==='A';}\n"
                "var n=0;function colSettleSoon(){n++;}\n" + red + r"""
      function box(m){return {querySelector:function(q){
        return m&&q==='mjx-container'?{}:null;}};}
      function canvas(hid){
        return {el:{hidden:hid},_cv:{model:{items:[{id:'A'},{id:'B'},
          {id:'C'},{id:'D'}]},boxes:{A:box(1),B:box(1),C:box(0)},
          stale:null}};}
      var out=[];
      [[false,null],[true,null],[false,'MJXTEX-S1'],[true,'MJXTEX-S2'],
       [false,'Inter'],[false,'resized']].forEach(function(c){
        var sh=canvas(c[0]);
        window.SemApp={cols:['k'],shells:{k:sh}};
        colRedrawn(c[1]==='resized'?{resized:true}
          :c[1]?{fontfaces:[{family:c[1]}]}:undefined);
        out.push(Object.keys(sh._cv.stale||{}).sort().join(''));
      });
      out.push(n);
      var kn={hts:{A:1,B:2},real:{A:1,B:1},stale:null};
      window.SemApp={cols:['k'],shells:{k:{el:{hidden:false},_cv:null,
        _colKnow:kn}}};
      colRedrawn({resized:true});
      out.push(Object.keys(kn.stale||{}).sort().join(''));
      console.log(JSON.stringify(out));
    """.replace("window.SemApp", "globalThis.window.SemApp")
                .replace("var out=[];", "globalThis.window={};var out=[];"))
    assert got == ["BC", "ABC", "B", "AB", "BC", "ABC", 6, "AB"], got


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_no_run_of_changes_leaves_a_box_on_another_that_is_not_yours():
    """The property, on the model: boxes grow and shrink, are dropped
    (some onto others) and narrowed, put back by an undo, hidden and shown,
    arranged -- in any order -- and once the canvas has settled no two
    boxes on show lie on each other unless one names the other; and a box
    you drop is exactly where you dropped it."""
    js = _js()
    out = _settle(js, r"""
      var seed=613;function rnd(){seed=(seed*1103515245+12345)%2147483648;
        return seed/2147483648;}
      function pick(a){return a[Math.floor(rnd()*a.length)];}
      var bad=[],shifted=[],settles=0,moved=0;
      for(var run1=0;run1<40;run1++){
        var items=[],H0={},n=8+Math.floor(rnd()*20);
        for(var i=0;i<n;i++){
          items.push({id:'i'+i,box:{x:24+488*(i%3),y:24+Math.floor(i/3)*260,
            w:464}});
          H0['i'+i]=pick([80,120,200,236]);
        }
        var cv=canvas(items,H0);cv.gone={};
        /* how tall each one's content is at 464px; narrower is taller */
        var CH={};items.forEach(function(x){CH[x.id]=H0[x.id];});
        function sync(x){var g=cv.boxes[x.id],
            t=Math.round(CH[x.id]*464/x.box.w);
          if(g.truth!==t){g.truth=t;(cv.stale||(cv.stale={}))[x.id]=1;}}
        var past=[];
        for(var k=0;k<60;k++){
          var it=pick(items),r=rnd(),drop=null;
          if(r<0.3){                        // grows or shrinks
            CH[it.id]=pick([60,100,200,350,600,900]);sync(it);
          } else if(r<0.5){                 // dropped by you
            past.push(JSON.stringify(items.map(function(x){return x.box;})));
            it.box.x=pick([24,512,1000,300]);it.box.y=8*Math.floor(rnd()*300);
            colOver(cv,[it]);drop=[it,it.box.x,it.box.y];
          } else if(r<0.6){                 // narrowed or widened by you
            past.push(JSON.stringify(items.map(function(x){return x.box;})));
            it.box.w=pick([248,464,700]);sync(it);
            colOver(cv,[{it:it,wo:true}]);
          } else if(r<0.7&&past.length){    // an undo puts places back
            var bs=JSON.parse(past.pop());
            items.forEach(function(x,j){x.box=bs[j];sync(x);});
          } else if(r<0.8){                 // the Filters hide or show it
            if(cv.gone[it.id]){delete cv.gone[it.id];
              (cv.stale||(cv.stale={}))[it.id]=1;}
            else cv.gone[it.id]=1;
          } else if(r<0.85){                // Arrange: places anew
            items.forEach(function(x,j){x.box={x:24+488*(j%3),
              y:x.box.y,w:464};sync(x);});
          }
          colSettle(cv);run();settles++;
          moved+=styled.length;styled=[];
          if(drop&&(drop[0].box.x!==drop[1]||drop[0].box.y!==drop[2]))
            shifted.push([run1,k,drop[0].id]);
          var on=items.filter(function(x){return !cv.gone[x.id];});
          for(var a=0;a<on.length;a++) for(var b=a+1;b<on.length;b++){
            var A=on[a],B=on[b],p=A.box,q=B.box;
            if(p.x<q.x+q.w&&q.x<p.x+p.w&&p.y<q.y+cv.hts[B.id]
               &&q.y<p.y+cv.hts[A.id]
               &&(p.over||[]).indexOf(B.id)<0&&(q.over||[]).indexOf(A.id)<0)
              bad.push([run1,k,A.id,B.id]);
          }
        }
      }
      console.log(JSON.stringify([bad.slice(0,5),bad.length,shifted,
        settles,moved]));
    """)
    bad, n_bad, shifted, settles, moved = out
    assert n_bad == 0, bad
    assert shifted == []
    assert settles == 2400 and moved > 200


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_what_the_pass_moved_stays_where_it_went():
    """The pass's moves are not given back like a push's. A file with four
    notes piled up (none naming another) opens taken apart into a column; a
    run of keys on the third must not give the fourth back to its old place,
    for the pass to take it apart again ahead of the third and swap the two.
    Nothing is given back."""
    js = _js()
    out = _settle(js, r"""
      var items=[0,1,2,3].map(function(i){return {id:'n'+i,
        box:{x:24+120*i,y:24+60*i,w:464}};});
      var cv=canvas(items,{n0:250,n1:250,n2:250,n3:250});
      function ys2(){return items.map(function(i){return i.box.y;});}
      var out={};
      out.n=colPass(cv);out.opened=ys2();
      // a run of keys on n2: 16px right
      items[2].box.x+=16;colOver(cv,[items[2]]);
      colSettle(cv);run();out.nudged=ys2();
      console.log(JSON.stringify(out));
    """)
    assert out["n"] == 3
    a = out["opened"]
    assert a[0] < a[1] < a[2] < a[3]          # a column, in order
    assert out["nudged"] == a                 # nothing else moved


def test_the_pass_runs_whenever_the_canvas_settles():
    js = _js()
    settle = lift_fn(js, "colSettle")
    # every box owed a measuring measured before the PASS, and the pass
    # only once none is left (or once the view is)
    assert settle.index("var nx=colStaleNext(cv,all)") \
        < settle.index("colPass(cv);")
    assert ("if(n&&!nx.off) colPass(cv,cv.stale);   /* the view first */"
            in settle)
    # not while held, mid-keys or off screen: what ends those settles it
    assert ("if(sh.el.hidden||!cv.view.isConnected||cv.g||cv.nT) return;"
            in settle)
    pas = lift_fn(js, "colPass")
    assert "colKeepApart(cv,by,skip,pin);" in pas
    assert ("if(cv.g||cv.nT||sh._cv!==cv||sh.el.hidden||!cv.view"
            ".isConnected){") in pas
    for fn, call in (
            ("colCanvasSettle", "colSettle(cv);"),       # a showing, a draw
            ("colNudgeFlush", "colSettle(cv);"),         # the keys' end
            ("colFitAll", "colSettle(cv,true);"),
            ("colArrange", "colPass(cv);"),
            ("colPlaceStart", "colSettle(cv,true);"),
            ("colPlacePending", "colSettle(cv);"),       # placing done
            ("colAfterFilter", "if(colFiltersSeen(cv)||g) colSettleSoon(cv);"),
            ("colRedrawn", "if(cv.stale) colSettleSoon(cv);")):
        assert call in lift_fn(js, fn), fn
    fast = lift_fn(js, "colHistRestore").split(
        "colSansBoxes(pres.items)===colSansBoxes(items)")[1]
    assert "colSettle(cv);" in fast                    # an undo or redo
    # a box an undo gives another width is owed a measuring, in view too
    # (from the height it had at the other width the PASS moved what was
    # under it, for good: a narrowing undone pushed 14 boxes down)
    assert ("if(b&&!b.h&&(cv.hw[it.id]!==b.w+'px'||!cv.real[it.id]))\n"
            "          (cv.stale||(cv.stale={}))[it.id]=1;") in fast
    wire = lift_fn(js, "colCanvasWire")
    end = wire.split("function end(e,cancel){")[1].split("cv.end=end;")[0]
    assert "if(cv.owe||(s.on&&!cancel&&s.k!=='pan')) colSettle(cv);" in end
    dbl = wire.split("view.addEventListener('dblclick',")[1].split(
        "view.addEventListener('keydown',")[0]
    assert "(cv.stale||(cv.stale={}))[it.id]=1;colSettle(cv);" in dbl
    # never while the pointer moves
    for part in ("function onMove(e){", "function frame(s,last){"):
        body = wire.split(part)[1].split("\n    }\n")[0]
        assert "colSettle" not in body and "colPass" not in body
    # the pass reads nothing on the page: heights are measured ones
    for fn in ("colApart", "colKeepApart", "colPass"):
        body = lift_fn(js, fn)
        for read in ("offsetHeight", "getBoundingClientRect", "clientHeight"):
            assert read not in body, (fn, read)
    # what the Filters hide is known in the model's terms, so the pass
    # needs no look at the page for it; shown again, it is measured
    gone = lift_fn(js, "colGoneSync")
    assert "if(gone) (cv.gone||(cv.gone={}))[id]=1;" in gone
    assert "(cv.stale||(cv.stale={}))[id]=1;" in gone
    assert "if(!b||(gn&&gn[it.id])) return;" in lift_fn(js, "colKeepApart")
    # there is no spring-back: nothing records where a box rested, what a
    # box pushed or the room it kept
    for gone_name in ("colMakeRoom", "colGiveBack", "colPushFor",
                      "colTakeGrowth", "colLaidOut", "colReflow", "colGrew",
                      "cv.rest", "cv.room", "cv.gw"):
        assert gone_name not in js, gone_name
    # and the help says the rule
    help_ = " ".join(assets.load("html/help.html").split()).replace(
        "&rsquo;", "'")
    assert "Boxes never cover each other unless you put one there" in help_
    assert "they stay down until you press <b>Arrange</b>" in help_
    assert "Changing only a box's width never puts it on another" in help_
    # ...and that a box you moved lands where you put it, what else would
    # land on it goes below it, and a later growth moves it as any box
    # (verify6)
    assert "A box you drop, nudge or resize lands exactly where you put" \
        in help_
    assert "anything else that would land on it as it lands goes below it" \
        in help_
    assert "later, a box that grows above it moves it down like any other" \
        in help_
    assert "The box stays where it is, and what it then reaches is moved" \
        in help_


def test_a_collection_is_drawn_from_the_copy_that_is_open():
    """After a reload, the deck code opens the saved copy of a collection,
    draws its tab, and then puts the newer draft in its place as `pres`. The
    tab must be drawn again from the draft, or what the canvas does goes to
    a copy no longer open: a removed box comes back, and the Remove's Undo
    puts it in twice (two boxes of one id, one on another). An Undo never
    puts back an item that is there."""
    decks = assets.load("js/deck/10-decks.js")
    boot = lift_fn(decks, "initFirstPresentation")
    swap = boot[boot.index("loadPresentation(want);"):]
    swap = swap[:swap.index("APP.tryRoute")]
    assert "else if(isColPres(pres)) colRefresh(pres.name);" in swap
    rm = lift_fn(_js(), "colRemove")
    assert rm.index("if(colWhere(m2,gone.id)) return;") < rm.index(
        "list.splice(Math.min(w.i,list.length),0,gone);")
