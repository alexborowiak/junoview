"""A collection as an endless canvas, driven in Chromium against the real
app server.

Opt-in like the other *_in_a_browser files (it needs Playwright's
Chromium): set ``JUNOVIEW_BROWSER_TESTS=1``. The pure halves (the shape
checks, the masonry, the zoom about a point, the edge shift, undo's
snapshot) run in the ordinary suite (test_collections.py).

1. Canvas places every box without overlap, fitted to the view in the
   columns that fill it (Arrange too). A drag moves one box and a
   corner resizes it without drawing the collection again (a mark on
   another box survives). Ctrl+Z undoes the resize and the move and
   Ctrl+Y redoes. The zoom buttons and Fit all work, the filters hide a box
   and leave the others where they are, and Feed and back, a reload and the
   project file keep every box and the zoom.
2. At 1280 x 600, with the outline and without, in both themes: no page
   scroll and the canvas's tool row on one line.
3. A cell collected into a canvas collection is placed in a free slot when
   it is drawn: the one open, and its stored copy while a deck is the one
   open.
4. Interaction: a press is a click until it moves (a folded card's head
   opens it, a double-click on the corner fits the box again). The pressed
   box comes to the front, a run of arrow keys is one undo step, an undo of
   a move is drawn in place and keeps the focus, and a held box follows the
   wheel. A box that grows moves what it would cover, the Filters do not
   stack boxes, a note's editor is on top, Add a cell travels to its box,
   Fit all reaches a far box, the corner and focus ring keep a usable size,
   the window's gutter goes, and a kept Plotly figure is drawn live at its
   box's width and re-fits.
5. The canvas decides from measured heights: Arrange pressed at once after
   Code On, Filters changed while the feed showed, Arrange after a reload
   with pictures still to come. A re-layout lets a held box go, and what is
   fixed to the window's right stays put across a switch.
6. A box never covers another unless the user put it there: Text size on the
   canvas and on the notebook's tab, boxes the Filters bring back beside a
   shrunk box, an undo of Arrange made after a box grew, a pair put there
   kept through a reload, an undo and Arrange's undo, and a short seeded
   fuzz. When presenting a canvas, the bar's toggle keeps its own margin.
7. One pass is the only thing that moves a box the user did not move. A box
   grown while the Filters hid its linked cards is measured, a drop stays
   exactly where it was put (onto a grown box too), a note added covers
   nothing and shows while written under Markdown Hidden, a width alone
   names nothing new, and Text size measures in short tasks. The seeded
   fuzz adds drops onto boxes, narrowing, Its code and notes.
8. Change detection misses no box (the window made taller, a box drawn
   again after its code was hidden) and a moved box stays where it was put:
   a drop just after a growth names nothing and the growth goes round it,
   and a box widened across a higher one stays put. The seeded fuzz adds the
   window, Earlier and Later, a drop at once after Show code, and widening.
9. The head's count shows whole or not at all (at 1366 x 657 with the
   outline open it must not be cut to "3" of "30 items"), and the head's
   tool row unfolds when the window grows back.
"""

from __future__ import annotations

import json
import os
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState

ROOT = Path(__file__).resolve().parent.parent
NB = ROOT / "examples" / "example_climate_analysis.ipynb"


def _need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")


def _project(root: Path, extra=(), nb_json=None) -> None:
    nb = root / NB.name
    if nb_json is None:
        nb.write_bytes(NB.read_bytes())
    else:
        nb = root / "plots.ipynb"
        nb.write_text(json.dumps(nb_json), encoding="utf-8")
    deck = {"name": "talk", "slides": [
        {"layout": "blank", "sid": f"s{i}",
         "annots": [{"k": "text", "x": 6, "y": 5, "w": 80,
                     "text": f"slide {i + 1}"}]} for i in range(3)]}
    (root / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([deck, *extra]),
         "open": [str(nb)], "recent": [str(nb)]}, indent=1) + "\n",
        encoding="utf-8")


@pytest.fixture(scope="module")
def browser():
    _need_browser()
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    try:
        try:
            b = pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"Chromium will not launch here: {e}")
        yield b
        b.close()
    finally:
        pw.stop()


@pytest.fixture
def make_app(browser, tmp_path):
    """an app on a project of one's own (_project's keywords)"""
    servers: list = []

    def make(**kw):
        _project(tmp_path, **kw)
        st = _AppState(tmp_path)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
        return {"b": browser, "root": tmp_path,
                "url": f"http://127.0.0.1:{srv.server_address[1]}/"
                       f"?t={st.token}"}
    yield make
    for srv in servers:
        srv.shutdown()
        srv.server_close()


@pytest.fixture
def app(browser, tmp_path):
    _project(tmp_path)
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    try:
        yield {"b": browser, "url": url, "root": tmp_path}
    finally:
        srv.shutdown()
        srv.server_close()


# plotly.js stood in for by a few lines: a figure is drawn as wide as
# its element is, and re-laid to its new width on a resize -- what the
# canvas asks of the real one
_PLOTLY = """window.Plotly={newPlot:function(gd){
gd.classList.add('js-plotly-plot');gd._fullLayout={};
gd.__jvDrawn=(gd.__jvDrawn||0)+1;
var c=document.createElement('div');c.className='plot-container plotly';
var s=document.createElementNS('http://www.w3.org/2000/svg','svg');
s.setAttribute('class','main-svg');s.setAttribute('width',gd.clientWidth);
s.setAttribute('height',200);c.appendChild(s);gd.appendChild(c);
return Promise.resolve(gd);},Plots:{resize:function(gd){
if(!gd._fullLayout) return;var s=gd.querySelector('.main-svg');
if(s) s.setAttribute('width',gd.clientWidth);}}};"""


def _loaded(pg):
    """the reader up, and the editor with it: collections live in the
    editor's code, which main loads on first use (app.js jvDeck)"""
    pg.wait_for_selector(".nbshell .card", state="attached")
    pg.evaluate("SemApp.deckLoad()")


def _page(app, w=1366, h=657):
    ctx = app["b"].new_context(viewport={"width": w, "height": h})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    ctx.route("https://cdn.plot.ly/**",
              lambda rt: rt.fulfill(status=200, body=_PLOTLY,
                                    content_type="application/javascript"))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(app["url"], wait_until="load")
    _loaded(pg)
    pg.wait_for_timeout(800)
    return ctx, pg, errs


# a control by its whole name: the head row fit (ctFit) gives a control a
# short word beside it, and folds the least used into More. A folded
# control is pressed as More's menu presses it.
_CLICK = ("rx=>{const nm=b=>{const s=b.querySelector(':scope>.ct-short'),"
          "t=b.textContent;return (s?t.slice(0,t.length-s.textContent."
          "length):t).trim()};const b=[...document.querySelectorAll('button,"
          "[role=menuitem]')].find(b=>new RegExp(rx).test(nm(b))&&("
          "b.offsetParent||b.classList.contains('ct-fold')));if(b){b.click();"
          "return true}return false}")
_COL = ".coltab:not([hidden])"


def _click(pg, rx):
    assert pg.evaluate(_CLICK, rx), f"no button {rx}"


def _collection(pg, showing=True):
    """a new collection, of every cell showing or (showing=False) of
    nothing yet; returns its name, open"""
    if showing:
        pg.evaluate("SemCollect.showing(document.querySelector"
                    "('#ab-collect'))")
        pg.wait_for_timeout(300)
        _click(pg, "[Nn]ew collection\u2026$")
        pg.wait_for_timeout(300)
        pg.click("#ask-ok")
    else:
        pg.click("#pr-newcol", force=True) if pg.evaluate(
            "!!(document.querySelector('#pr-newcol')||{}).offsetParent"
        ) else pg.evaluate(
            "document.querySelector('#pr-newcol').click()")
        pg.wait_for_timeout(300)
        pg.click("#ask-ok")
    pg.wait_for_timeout(700)
    nm = pg.evaluate("SemCollect.names()")[0]
    pg.evaluate("n=>SemCollect.open(n)", nm)
    pg.wait_for_timeout(700)
    pg.evaluate("(()=>{const t=document.getElementById('doc-toast');"
                "if(t) t.hidden=true;})()")
    return nm


def _boxes(pg):
    return pg.evaluate(
        "s=>[...document.querySelectorAll(s+' .col-box')].map(b=>({id:"
        "b.dataset.col,x:b.offsetLeft,y:b.offsetTop,w:b.offsetWidth,"
        "h:b.offsetHeight,gone:b.classList.contains('col-gone'),"
        "unplaced:b.classList.contains('col-unplaced'),"
        "sh:b.style.height}))", _COL)


def _placed(pg):
    # a box the Filters hide is placed when it first shows; a canvas laid
    # out for the first time is done once its boxes fill the view
    # (colFillView), when the placing is over
    pg.wait_for_function(
        "s=>{const v=document.querySelector(s+' .col-view');const A=window"
        ".SemApp||{},sh=A.shells&&A.shells[A.active],cv=sh&&sh._cv;"
        "return !!v&&!(cv&&cv.placing)"
        "&&!document.querySelector(s+' .col-box.col-unplaced:not(.col-gone)"
        "')}", arg=_COL, timeout=8000)


def _at_100(pg):
    """the canvas at 100%, scrolled to its top left: where a canvas laid
    out for the first time is fitted to the view, the drags and clicks
    below are measured at 100%"""
    _click(pg, r"^\d+%$")
    pg.evaluate("s=>{const v=document.querySelector(s+' .col-view');"
                "v.scrollTop=0;v.scrollLeft=0}", _COL)
    pg.wait_for_timeout(200)
    assert _zoom(pg)[0] == "100%"


def _overlaps(boxes):
    n = 0
    shown = [b for b in boxes if not b["gone"]]
    for i, a in enumerate(shown):
        for b in shown[i + 1:]:
            if (a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"]
                    and a["y"] < b["y"] + b["h"]
                    and b["y"] < a["y"] + a["h"]):
                n += 1
    return n


def _zoom(pg):
    return pg.evaluate(
        "s=>[document.querySelector(s+' .col-zoom span').textContent,"
        "getComputedStyle(document.querySelector(s+' .col-plane'))"
        ".transform]", _COL)


# the boxes (by id) whose drawn rectangle is not inside the canvas's own
_ALL_IN_VIEW = (
    "s=>{const v=document.querySelector(s+' .col-view')"
    ".getBoundingClientRect();return [...document.querySelectorAll("
    "s+' .col-box:not(.col-gone)')].filter(b=>{const r=b."
    "getBoundingClientRect();return r.left<v.left-1||r.top<v.top-1||"
    "r.right>v.right+1||r.bottom>v.bottom+1}).map(b=>b.dataset.col)}")


def _drag(pg, x, y, dx, dy, steps=12):
    pg.mouse.move(x, y)
    pg.mouse.down()
    for i in range(1, steps + 1):
        pg.mouse.move(x + dx * i / steps, y + dy * i / steps)
        pg.wait_for_timeout(16)
    pg.mouse.up()
    pg.wait_for_timeout(300)


def test_the_canvas_moves_sizes_zooms_and_keeps_it(app):
    ctx, pg, errs = _page(app)
    # autosave every 2 s, so the project file can be read back below
    pg.evaluate("r=>localStorage.setItem('semopts:proj:'+r+':autosecs','2')",
                pg.evaluate("(window.SemApp||{}).root||''"))
    pg.reload(wait_until="load")
    _loaded(pg)
    pg.wait_for_timeout(800)
    nm = _collection(pg)
    _click(pg, "^Add a note$")
    pg.wait_for_timeout(400)
    pg.keyboard.type("# A note of mine\nwords")
    pg.keyboard.press("Control+Enter")
    pg.wait_for_timeout(500)
    n_items = pg.evaluate(
        "s=>document.querySelectorAll(s+' .col-group').length", _COL)
    assert n_items > 5
    # ---- the switch: every box placed, none on another
    _click(pg, "^Canvas$")
    _placed(pg)
    pg.wait_for_timeout(400)
    bx = _boxes(pg)
    assert len(bx) == n_items
    assert _overlaps(bx) == 0
    assert pg.evaluate("s=>document.querySelector(s+' .col-seg-b[aria-"
                       "pressed=\"true\"]').textContent.trim()",
                       _COL) == "Canvas"
    # it opens fitted, in columns that fill the view: more than the two
    # the view holds at 100%, every box on screen
    assert int(_zoom(pg)[0].rstrip("%")) < 100
    assert len({b["x"] for b in bx}) > 2
    assert pg.evaluate(_ALL_IN_VIEW, _COL) == []
    # (the drags below are measured at 100%)
    _at_100(pg)
    # ---- a drag by the head moves that box and draws nothing again
    pg.evaluate("s=>{document.querySelectorAll(s+' .col-box')[1].__mark=1}",
                _COL)
    head = pg.evaluate(
        "s=>{const t=document.querySelector(s+' .col-box .cardtitle');"
        "const r=t.getBoundingClientRect();return [r.x+12,r.y+r.height/2]}",
        _COL)
    _drag(pg, head[0], head[1], 203, 97)
    moved = _boxes(pg)[0]
    assert (moved["x"] - bx[0]["x"], moved["y"] - bx[0]["y"]) == (200, 96)
    assert pg.evaluate(
        "s=>!!document.querySelectorAll(s+' .col-box')[1].__mark", _COL)
    # ---- the corner resizes it: wider and, dragged down, a height of
    # its own; still nothing drawn again
    grip = pg.evaluate(
        "s=>{const g=document.querySelectorAll(s+' .col-grip')[2];"
        "g.scrollIntoView({block:'center',inline:'center',"
        "behavior:'instant'});const r=g.getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]}", _COL)
    pg.wait_for_timeout(200)
    before = _boxes(pg)[2]
    _drag(pg, grip[0], grip[1], 81, 60)
    after = _boxes(pg)[2]
    assert after["w"] == before["w"] + 80
    # the corner snaps to the 8px grid: the height it was, 60px further
    assert after["sh"] == f"{int((before['h'] + 60) / 8 + 0.5) * 8}px"
    assert pg.evaluate(
        "s=>!!document.querySelectorAll(s+' .col-box')[1].__mark", _COL)
    # ---- Ctrl+Z: the resize, then the move; Ctrl+Y brings the move back
    pg.evaluate("s=>document.querySelector(s+' .col-view').focus()", _COL)
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    b = _boxes(pg)
    assert (b[2]["w"], b[2]["sh"]) == (before["w"], "")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert (_boxes(pg)[0]["x"], _boxes(pg)[0]["y"]) == (bx[0]["x"],
                                                         bx[0]["y"])
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(400)
    assert (_boxes(pg)[0]["x"], _boxes(pg)[0]["y"]) == (moved["x"],
                                                         moved["y"])
    # ---- the zoom: a held transform, a readout, Fit all
    _click(pg, "^Out$")
    pg.wait_for_timeout(200)
    assert _zoom(pg) == ["80%", "matrix(0.8, 0, 0, 0.8, 0, 0)"]
    _click(pg, "^In$")
    pg.wait_for_timeout(200)
    assert _zoom(pg)[0] == "100%"
    _click(pg, "^Fit all$")
    pg.wait_for_timeout(300)
    pct = int(_zoom(pg)[0].rstrip("%"))
    assert 5 <= pct < 100
    # every box on screen: inside the canvas's own rectangle
    assert pg.evaluate(_ALL_IN_VIEW, _COL) == []
    # ---- the filters: a box whose card they hide goes; the rest stay
    pre = {x["id"]: (x["x"], x["y"]) for x in _boxes(pg)}
    for _ in range(3):
        if pg.evaluate("document.querySelector('#tv-code')"
                       ".getAttribute('data-cs')") == "hidden":
            break
        pg.click("#tv-code")
        pg.wait_for_timeout(300)
    hid = [x for x in _boxes(pg) if x["gone"]]
    assert hid, "Code off hid no box"
    for x in _boxes(pg):
        if not x["gone"]:
            assert (x["x"], x["y"]) == pre[x["id"]]
    for _ in range(3):
        if pg.evaluate("document.querySelector('#tv-code')"
                       ".getAttribute('data-cs')") == "collapsed":
            break
        pg.click("#tv-code")
        pg.wait_for_timeout(300)
    assert not [x for x in _boxes(pg) if x["gone"]]
    # ---- Feed and back: the boxes were kept -- once the canvas has
    # settled (what the Filters grew off screen is measured, and what it
    # covers moved, a little at a time; a drawing again takes that up
    # where it was, so a moment caught half way is no place to compare)
    _settled(pg)
    kept = {x["id"]: (x["x"], x["y"], x["w"]) for x in _boxes(pg)}
    _click(pg, "^Feed$")
    pg.wait_for_timeout(500)
    assert not pg.evaluate("s=>!!document.querySelector(s+' .col-view')",
                           _COL)
    _click(pg, "^Canvas$")
    _placed(pg)
    assert {x["id"]: (x["x"], x["y"], x["w"]) for x in _boxes(pg)} == kept
    zoom = _zoom(pg)[0]
    # ---- the project file has them, exactly
    pg.wait_for_timeout(3500)
    proj = json.loads((app["root"] / _PROJECT_FILE).read_text(
        encoding="utf-8"))
    col = [p for p in proj["presentations"] if p.get("name") == nm][0]
    assert col["layout"] == "canvas"
    on_disk = {i["id"]: (i["box"]["x"], i["box"]["y"], i["box"]["w"])
               for i in col["items"]}
    assert on_disk == kept
    # ---- a reload: the same boxes, the same zoom
    pg.reload(wait_until="load")
    _loaded(pg)
    pg.wait_for_timeout(1200)
    if not pg.evaluate("s=>!!document.querySelector(s)", _COL):
        pg.evaluate("n=>SemCollect.open(n)", nm)
    _placed(pg)
    assert {x["id"]: (x["x"], x["y"], x["w"]) for x in _boxes(pg)} == kept
    assert _zoom(pg)[0] == zoom
    assert errs == [], errs
    ctx.close()


@pytest.mark.parametrize("theme", ["dark", "light"])
def test_at_1280_by_600_the_canvas_has_the_window(app, theme):
    ctx, pg, errs = _page(app, 1280, 600)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    pg.evaluate("t=>document.body.classList.toggle('light',t==='light')",
                theme)
    for outline in (False, True):
        pg.evaluate("o=>document.body.classList.toggle('tocshow',o)",
                    outline)
        pg.wait_for_timeout(300)
        got = pg.evaluate(
            "s=>{const t=document.querySelector(s+' .col-tools');"
            "const tops=[...t.children].filter(c=>c.getClientRects()."
            "length).map(c=>Math.round(c."
            "getBoundingClientRect().top));const v=document.querySelector("
            "s+' .col-view');return {scroll:document.documentElement."
            "scrollHeight-innerHeight,rows:new Set(tops).size,over:"
            "t.scrollWidth-t.clientWidth,view:v.clientHeight}}", _COL)
        assert got["scroll"] <= 0, got
        assert got["rows"] == 1 and got["over"] <= 0, got
        # the head leaves the canvas most of the window under the chrome
        assert got["view"] >= 380, got
    assert errs == [], errs
    ctx.close()


def test_a_cell_collected_into_a_canvas_is_placed_when_drawn(app):
    ctx, pg, errs = _page(app)
    nm = _collection(pg, showing=False)
    _click(pg, "^Add a note$")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+Enter")
    _click(pg, "^Canvas$")
    _placed(pg)
    assert len(_boxes(pg)) == 1

    def collect(i):
        # a notebook card's own Collect, into this collection
        pg.evaluate(
            "i=>{const b=[...document.querySelectorAll('.nbshell:not("
            ".coltab) .cell-collect')][i];b.click();}", i)
        pg.wait_for_timeout(300)
        assert pg.evaluate(
            "n=>{const r=[...document.querySelectorAll('.col-menu "
            ".col-menu-row')].find(r=>r.textContent.trim()===n);"
            "if(r) r.click();return !!r}", nm)
        pg.wait_for_timeout(400)

    # the collection open as the current one: back to its tab, placed
    stem = pg.evaluate("SemApp.order[0]")
    pg.evaluate("st=>SemApp.activate(st)", stem)
    pg.wait_for_timeout(400)
    collect(2)
    pg.evaluate("n=>SemCollect.open(n)", nm)
    _placed(pg)
    bx = _boxes(pg)
    assert len(bx) == 2 and _overlaps(bx) == 0
    # its stored copy, while a deck is the one open
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_timeout(800)
    collect(4)
    pg.evaluate("n=>SemCollect.open(n)", nm)
    _placed(pg)
    bx = _boxes(pg)
    assert len(bx) == 3 and _overlaps(bx) == 0
    assert errs == [], errs
    ctx.close()


# ---- Boxes and the canvas settling --------------------------------

def _still(pg):
    """where the boxes are once they have stopped moving (what grew off
    screen moves what it covers once it is measured)"""
    last = None
    for _ in range(20):
        pg.wait_for_timeout(400)
        now = {b["id"]: (b["x"], b["y"]) for b in _boxes(pg)}
        if now == last:
            return now
        last = now
    return last


def _settled(pg):
    """nothing is owed a measuring, the canvas has settled, and the boxes
    have stopped moving"""
    pg.wait_for_function(
        "()=>{const A=window.SemApp||{},sh=A.shells&&A.shells[A.active],"
        "cv=sh&&sh._cv;return !!cv&&!cv.stale&&!cv.sT&&!cv.owe"
        "&&!cv.placing}", timeout=15000)
    return _still(pg)


def _notes_canvas(n=4, overlap=False):
    """a canvas collection of n notes in a 2-wide grid (or piled up by
    hand: each names the ones under it, or the one-rule pass would take the
    pile apart)"""
    items = [{"id": f"n{i}", "k": "note", "md": f"# Note {i}\nwords",
              "box": ({"x": 24 + 40 * i, "y": 24 + 40 * i, "w": 464,
                       **({"over": [f"n{j}" for j in range(i)]} if i
                          else {})}
                      if overlap else
                      {"x": 24 + 488 * (i % 2), "y": 24 + 200 * (i // 2),
                       "w": 464})} for i in range(n)]
    return {"name": "board", "kind": "collection", "layout": "canvas",
            "items": items}


def _pos(pg, i):
    return pg.evaluate(
        "([s,i])=>{const b=document.querySelector(s+' .col-box[data-col=\"'"
        "+i+'\"]');return [parseInt(b.style.left),parseInt(b.style.top)]}",
        [_COL, i])


def _rect(pg, sel):
    return pg.evaluate(
        "q=>{const r=document.querySelector(q).getBoundingClientRect();"
        "return [r.x,r.y,r.width,r.height]}", sel)


def test_a_press_the_keys_and_undo_on_the_canvas(make_app):
    a = make_app(extra=[_notes_canvas(), _notes_canvas(3, True) | {
        "name": "pile"}])
    ctx, pg, errs = _page(a)
    pg.evaluate("SemCollect.open('pile')")
    _placed(pg)
    pg.wait_for_timeout(300)
    # ---- the box you press comes to the front, wherever you press it:
    # n0's body, beside n1, which lies over the rest of it
    r0 = _rect(pg, _COL + ' .col-box[data-col="n0"]')
    r1 = _rect(pg, _COL + ' .col-box[data-col="n1"]')
    top = ("([x,y])=>{const e=document.elementFromPoint(x,y);"
           "return e&&e.closest('.col-box')&&e.closest('.col-box')"
           ".dataset.col}")
    over = [r1[0] + 30, r1[1] + 20]
    assert pg.evaluate(top, over) == "n1"
    pg.mouse.click(r0[0] + 12, r1[1] + 20)
    pg.wait_for_timeout(200)
    assert pg.evaluate(top, over) == "n0"
    # ---- the four in a grid
    pg.evaluate("SemCollect.open('board')")
    _placed(pg)
    pg.wait_for_timeout(300)
    # ---- a double-click on the corner fits the box to its content again
    pg.evaluate("s=>document.querySelector(s+' .col-box[data-col=\"n0\"]')"
                ".focus()", _COL)
    pg.keyboard.press("Control+ArrowDown")
    pg.keyboard.press("Control+ArrowDown")
    pg.wait_for_timeout(600)
    assert pg.evaluate("s=>document.querySelector(s+' .col-box[data-col="
                       "\"n0\"]').style.height", _COL) != ""
    g = _rect(pg, _COL + ' .col-box[data-col="n0"] .col-grip')
    pg.mouse.dblclick(g[0] + g[2] / 2, g[1] + g[3] / 2)
    pg.wait_for_timeout(300)
    assert pg.evaluate("s=>document.querySelector(s+' .col-box[data-col="
                       "\"n0\"]').style.height", _COL) == ""
    # ---- a run of arrow keys, then a drag at once: two undo steps
    pg.evaluate("s=>document.querySelector(s+' .col-box[data-col=\"n2\"]')"
                ".focus()", _COL)
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("ArrowRight")
    pg.evaluate("s=>document.querySelectorAll(s+' .col-box').forEach("
                "b=>b.__mark=1)", _COL)
    t = _rect(pg, _COL + ' .col-box[data-col="n3"] .cardtitle')
    _drag(pg, t[0] + 10, t[1] + t[3] / 2, 80, 0, steps=6)
    pg.wait_for_timeout(500)
    assert (_pos(pg, "n2"), _pos(pg, "n3")) == ([40, 224], [592, 224])
    pg.evaluate("s=>document.querySelector(s+' .col-box[data-col=\"n3\"]')"
                ".focus()", _COL)
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert (_pos(pg, "n2"), _pos(pg, "n3")) == ([40, 224], [512, 224])
    # ... drawn in place: no box was built again, and the focus stayed
    assert pg.evaluate("s=>[...document.querySelectorAll(s+' .col-box')]"
                       ".every(b=>b.__mark)", _COL)
    assert pg.evaluate("document.activeElement.dataset.col") == "n3"
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    assert _pos(pg, "n2") == [24, 224]
    # ---- a held box follows the pointer while the wheel scrolls
    t = _rect(pg, _COL + ' .col-box[data-col="n0"] .cardtitle')
    pg.mouse.move(t[0] + 10, t[1] + t[3] / 2)
    pg.mouse.down()
    pg.mouse.move(t[0] + 10, t[1] + t[3] / 2 + 40, steps=4)
    pg.mouse.wheel(0, 120)
    pg.wait_for_timeout(200)
    pg.mouse.move(t[0] + 10, t[1] + t[3] / 2 + 48, steps=2)
    pg.wait_for_timeout(100)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    sy = pg.evaluate("s=>document.querySelector(s+' .col-view').scrollTop",
                     _COL)
    assert sy > 0
    assert abs(_pos(pg, "n0")[1] - (24 + 48 + sy)) <= 8
    assert errs == [], errs
    ctx.close()


def test_a_folded_card_opens_and_growing_boxes_move_what_they_cover(app):
    ctx, pg, errs = _page(app)
    _collection(pg)
    # the Filters hide every code cell before the switch: those boxes wait
    for _ in range(4):
        if pg.evaluate("document.querySelector('#tv-code')"
                       ".getAttribute('data-cs')") == "hidden":
            break
        pg.click("#tv-code")
        pg.wait_for_timeout(300)
    _click(pg, "^Canvas$")
    _placed(pg)
    pg.wait_for_timeout(800)
    gone = [b for b in _boxes(pg) if b["gone"]]
    assert gone and all(b["unplaced"] for b in gone)
    for _ in range(4):
        if pg.evaluate("document.querySelector('#tv-code')"
                       ".getAttribute('data-cs')") == "collapsed":
            break
        pg.click("#tv-code")
        pg.wait_for_timeout(300)
    _placed(pg)
    pg.wait_for_timeout(1000)
    # every box drawn in full: none on another
    pg.evaluate("s=>document.querySelector(s+' .col-plane').classList"
                ".add('col-measure')", _COL)
    assert _overlaps(_boxes(pg)) == 0
    pg.evaluate("s=>document.querySelector(s+' .col-plane').classList"
                ".remove('col-measure')", _COL)
    pos0 = {b["id"]: (b["x"], b["y"]) for b in _boxes(pg)}
    # ---- Show code: the boxes under it move out of the way, and stay
    # where they went when it is hidden again (the gap is Arrange's).
    # Arranged first, a gap apart: what grows lies on the next one
    pg.evaluate(_ARRANGE, _COL)
    _settled(pg)
    # the first box with code, with the canvas scrolled to it
    pg.evaluate("s=>{const v=document.querySelector(s+' .col-view');"
                "const b=[...document.querySelectorAll(s+' .col-box "
                ".codetoggle')].filter(x=>x.offsetParent).map(x=>[x,x.closest("
                "'.col-box')]).sort((a,c)=>a[1].offsetTop-c[1].offsetTop)[0];"
                "v.scrollTop=b[1].offsetTop-20;window.__ct=b[0]}", _COL)
    pos0 = _still(pg)
    pg.evaluate("window.__ct.click()")
    pg.wait_for_timeout(1000)
    seen = ("s=>{const v=document.querySelector(s+' .col-view')"
            ".getBoundingClientRect();const bs=[...document.querySelectorAll("
            "s+' .col-box:not(.col-gone)')].map(b=>b.getBoundingClientRect())"
            ".filter(r=>r.bottom>v.top&&r.top<v.bottom);let n=0;for(let i=0;"
            "i<bs.length;i++)for(let j=i+1;j<bs.length;j++){const a=bs[i],"
            "c=bs[j];if(Math.min(a.right,c.right)-Math.max(a.left,c.left)>1"
            "&&Math.min(a.bottom,c.bottom)-Math.max(a.top,c.top)>1)n++}"
            "return n}")
    moved = [k for k, v in pos0.items()
             if {b["id"]: (b["x"], b["y"]) for b in _boxes(pg)}[k] != v]
    assert moved and pg.evaluate(seen, _COL) == 0
    pushed = _still(pg)
    pg.evaluate("window.__ct.click()")
    assert _still(pg) == pushed
    assert pg.evaluate(seen, _COL) == 0
    # ---- a note linked under the first box: its editor is on top
    pg.evaluate("s=>{const b=document.querySelector(s+' .col-box');[...b."
                "querySelectorAll('.col-bar .col-btn')].find(x=>x.textContent"
                ".trim()==='Note').click()}", _COL)
    pg.wait_for_timeout(800)
    assert pg.evaluate(
        "()=>{const t=document.activeElement;const r=t.getBoundingClientRect"
        "();const e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);"
        "return t.tagName==='TEXTAREA'&&e===t}")
    pg.keyboard.type("seen")
    pg.keyboard.press("Control+Enter")
    pg.wait_for_timeout(800)
    # ---- Markdown folded: a folded card opens from its head
    for _ in range(4):
        if pg.evaluate("document.querySelector('#tv-markdown')"
                       ".getAttribute('data-cs')") == "collapsed":
            break
        pg.click("#tv-markdown")
        pg.wait_for_timeout(300)
    pg.wait_for_timeout(600)
    cid = pg.evaluate(
        "s=>{const c=[...document.querySelectorAll(s+' .col-box-in>.card"
        ".collapsed')].find(c=>c.getClientRects().length);c.scrollIntoView("
        "{block:'center'});return c.id}", _COL)
    pg.wait_for_timeout(400)
    t = _rect(pg, f"#{cid} .cardtitle")
    pg.mouse.click(t[0] + 20, t[1] + t[3] / 2)
    pg.wait_for_timeout(300)
    assert pg.evaluate("id=>document.getElementById(id).classList"
                       ".contains('expanded')", cid)
    # ---- Add a cell: placed below the others, and the canvas goes to it
    # (the first box taken out, then added back)
    title = pg.evaluate(
        "s=>{const b=document.querySelector(s+' .col-box');const t=b"
        ".querySelector('.cardtitle').textContent;[...b.querySelectorAll("
        "'.col-bar .col-btn')].find(x=>x.textContent.trim()==='Remove')"
        ".click();return t}", _COL)
    pg.wait_for_timeout(600)
    pg.evaluate("s=>{document.querySelector(s+' .col-view').scrollTop=0}",
                _COL)
    _click(pg, "^Add a cell$")
    pg.wait_for_timeout(300)
    pg.fill(".col-pick-q", title)
    pg.wait_for_timeout(200)
    pg.click(".col-pick-row")
    pg.wait_for_timeout(1500)
    new = pg.evaluate(
        "s=>{const bs=[...document.querySelectorAll(s+' .col-box')];"
        "const b=bs[bs.length-1],v=document.querySelector(s+' .col-view');"
        "const r=b.getBoundingClientRect(),q=v.getBoundingClientRect();"
        "return [r.top<q.bottom&&r.bottom>q.top,b.offsetTop]}", _COL)
    assert new[0] and new[1] > 1000, new
    assert errs == [], errs
    ctx.close()


def test_far_boxes_small_zoom_and_the_window(make_app):
    far = _notes_canvas()
    far["items"][3]["box"] = {"x": 10000, "y": 6000, "w": 464}
    a = make_app(extra=[far])
    ctx, pg, errs = _page(a)
    pg.evaluate("SemCollect.open('board')")
    _placed(pg)
    pg.wait_for_timeout(300)
    # ---- the window's gutter is the canvas's: no empty strip beside it
    assert pg.evaluate("document.documentElement.classList"
                       ".contains('col-canvas-on')")
    assert pg.evaluate("s=>Math.round(document.querySelector(s+' .col-view')"
                       ".getBoundingClientRect().right)", _COL) == 1366
    # the deck over it has no gutter either (html.deck-on; the gutter would
    # be an empty strip down the deck's right)
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_timeout(800)
    assert not pg.evaluate("document.documentElement.classList"
                           ".contains('col-canvas-on')")
    assert pg.evaluate("document.documentElement.classList"
                       ".contains('deck-on')")
    assert pg.evaluate("Math.round(document.getElementById('deck')"
                       ".getBoundingClientRect().right)") == 1366
    pg.evaluate("SemCollect.open('board')")
    pg.wait_for_timeout(600)
    assert pg.evaluate("document.documentElement.classList"
                       ".contains('col-canvas-on')")
    assert not pg.evaluate("document.documentElement.classList"
                           ".contains('deck-on')")
    # ---- Fit all reaches a box far away
    _click(pg, "^Fit all$")
    pg.wait_for_timeout(500)
    assert pg.evaluate(_ALL_IN_VIEW, _COL) == []
    pct = int(_zoom(pg)[0].rstrip("%"))
    assert 5 <= pct < 20
    # ---- zoomed out, the corner and the focus ring keep a size
    pg.evaluate("s=>document.querySelector(s+' .col-box').focus()", _COL)
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(600)
    grip = _rect(pg, _COL + " .col-box .col-grip")
    assert grip[2] >= 4 and grip[3] >= 4, grip
    ring = pg.evaluate("s=>getComputedStyle(document.querySelector(s+' "
                       ".col-box')).outlineWidth", _COL)
    assert ring == "10px"
    _click(pg, r"^\d+%$")      # 100%
    pg.wait_for_timeout(300)
    for _ in range(3):
        _click(pg, "^Out$")
        pg.wait_for_timeout(150)
    grip = _rect(pg, _COL + " .col-box .col-grip")
    assert _zoom(pg)[0] == "50%" and grip[2] >= 13, grip
    # ---- a title takes two lines in a box before it gives up
    assert pg.evaluate("s=>getComputedStyle(document.querySelector(s+' "
                       ".col-box .cardtitle')).webkitLineClamp", _COL) == "2"
    assert errs == [], errs
    ctx.close()


_PLOTS_NB = {
    "cells": [
        {"cell_type": "markdown", "metadata": {}, "source": ["# Plots"]},
        *[{"cell_type": "code", "metadata": {}, "execution_count": i,
           "source": [f"fig{i}.show()"], "outputs": [{
               "output_type": "display_data", "metadata": {},
               "data": {"application/vnd.plotly.v1+json": {
                   "data": [{"type": "scatter", "x": [0, 10, 20, 30, 40],
                             "y": [1, 3, 2, 5, 4]}],
                   "layout": {"title": {"text": f"Plot {i}"},
                              "height": 300}},
                   "text/plain": ["<Figure>"]}}]} for i in (1, 2)]],
    "metadata": {"kernelspec": {"name": "python3",
                                "display_name": "Python 3",
                                "language": "python"}},
    "nbformat": 4, "nbformat_minor": 5}


def test_a_kept_plotly_figure_fits_its_box(make_app):
    a = make_app(nb_json=_PLOTS_NB)
    ctx, pg, errs = _page(a)
    pg.wait_for_function("document.querySelectorAll('.nbshell:not(.coltab) "
                         ".plotly-embed .main-svg').length===2",
                         timeout=10000)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    fit = ("s=>[...document.querySelectorAll(s+' .col-box .plotly-embed')]"
           ".map(d=>{const v=d.querySelector('.main-svg');return [d.__jvDrawn"
           "||0,d.clientWidth,v?+v.getAttribute('width'):0]})")
    pg.wait_for_function(
        "s=>[...document.querySelectorAll(s+' .col-box .plotly-embed')]"
        ".every(d=>d.__jvDrawn)", arg=_COL, timeout=8000)
    # the kept picture, as wide as the notebook drew it, is drawn again
    # live at the box's width ...
    for drawn, w, svg in pg.evaluate(fit, _COL):
        assert drawn == 1 and w < 600 and svg == w
    # ... and re-fits when the box is made wider
    g = pg.evaluate(
        "s=>{const b=[...document.querySelectorAll(s+' .col-box')].find(b=>"
        "b.querySelector('.plotly-embed'));const v=document.querySelector("
        "s+' .col-view');v.scrollTop=b.offsetTop+b.offsetHeight-v"
        ".clientHeight+60;const r=b.querySelector('.col-grip')"
        ".getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2,b.dataset.col]}", _COL)
    pg.wait_for_timeout(300)
    g = pg.evaluate(
        "id=>{const r=document.querySelector('.col-box[data-col=\"'+id+'\"] "
        ".col-grip').getBoundingClientRect();return [r.x+r.width/2,r.y+"
        "r.height/2,id]}", g[2])
    hit = pg.evaluate("([x,y])=>document.elementFromPoint(x,y).className",
                      [g[0], g[1]])
    assert hit == "col-grip", (hit, g)
    _drag(pg, g[0], g[1], 240, 0)
    pg.wait_for_timeout(500)
    w, svg = pg.evaluate(
        "id=>{const d=document.querySelector('.col-box[data-col=\"'+id+'\"] "
        ".plotly-embed');return [d.clientWidth,+d.querySelector('.main-svg')"
        ".getAttribute('width')]}", g[2])
    assert w > 600 and svg == w
    assert errs == [], errs
    ctx.close()


def _code_to(pg, state):
    for _ in range(4):
        if pg.evaluate("document.querySelector('#tv-code')"
                       ".getAttribute('data-cs')") == state:
            return
        pg.click("#tv-code")
        pg.wait_for_timeout(300)
    raise AssertionError(f"the Code filter never reached {state}")


def _true_overlaps(pg):
    """boxes on one another with every box drawn in full"""
    pg.evaluate("s=>document.querySelector(s+' .col-plane').classList"
                ".add('col-measure')", _COL)
    try:
        return _overlaps(_boxes(pg))
    finally:
        pg.evaluate("s=>document.querySelector(s+' .col-plane').classList"
                    ".remove('col-measure')", _COL)


def test_arrange_just_after_the_filters_leaves_no_box_on_another(app):
    """A box may cover another only where it lay over it at rest. Arrange
    pressed just after the Filters changed must not take the heights from
    before the change as the boxes' rest, and the canvas drawn again just
    after they changed (Feed and back) must keep the growth it had seen."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    pg.wait_for_timeout(1500)
    _code_to(pg, "hidden")
    pg.wait_for_timeout(150)
    _click(pg, "^Arrange$")
    pg.wait_for_timeout(1500)
    _code_to(pg, "collapsed")
    _placed(pg)
    _still(pg)
    assert _true_overlaps(pg) == 0
    # ---- the code hidden, then back and at once Feed and Canvas: the
    # canvas drawn again takes up what it had seen growing
    _code_to(pg, "hidden")
    _settled(pg)
    _code_to(pg, "collapsed")
    _click(pg, "^Feed$")
    pg.wait_for_timeout(300)
    _click(pg, "^Canvas$")
    _placed(pg)
    _settled(pg)
    assert _true_overlaps(pg) == 0
    assert errs == [], errs
    ctx.close()


def test_an_undo_after_a_box_grew_leaves_no_box_on_another(app):
    """Ctrl+Z of a step made before Show code pushed boxes down must put
    them back without leaving them under the box still showing its code.
    The places come back, the heights are current: the canvas settles, and
    nothing lies on the grown box."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    pg.wait_for_timeout(1500)
    # the highest box with code, in view
    cid = pg.evaluate(
        "s=>{const v=document.querySelector(s+' .col-view');const b=[..."
        "document.querySelectorAll(s+' .col-box .codetoggle')].filter(x=>x"
        ".offsetParent).map(x=>[x,x.closest('.col-box')]).sort((a,c)=>a[1]"
        ".offsetTop-c[1].offsetTop)[0];v.scrollTop=b[1].offsetTop-20;"
        "window.__ct=b[0];return b[1].dataset.col}", _COL)
    # ---- a step of its own: a run of keys on another box
    other = pg.evaluate(
        "([s,c])=>{const b=[...document.querySelectorAll(s+' .col-box')]"
        ".find(b=>b.dataset.col!==c);b.focus({preventScroll:true});"
        "return b.dataset.col}", [_COL, cid])
    x0 = _pos(pg, other)[0]
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(700)
    assert _pos(pg, other)[0] == x0 + 16
    pos0 = _still(pg)
    assert _true_overlaps(pg) == 0
    # ---- Show code: the boxes under it are moved down
    pg.evaluate("window.__ct.click()")
    pg.wait_for_timeout(1200)
    pushed = _still(pg)
    assert [k for k in pos0 if pushed[k] != pos0[k]], "nothing moved"
    assert _true_overlaps(pg) == 0
    # ---- Ctrl+Z of the step before it, and Ctrl+Y: none on another
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(800)
    assert _pos(pg, other)[0] == x0
    assert _true_overlaps(pg) == 0
    pg.wait_for_timeout(1500)
    assert _true_overlaps(pg) == 0
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(800)
    assert _pos(pg, other)[0] == x0 + 16
    assert _true_overlaps(pg) == 0
    # ---- the code hidden again: what it pushed stays where it went
    before = _still(pg)
    pg.evaluate("window.__ct.click()")
    assert _still(pg) == before
    assert _true_overlaps(pg) == 0
    assert errs == [], errs
    ctx.close()


def test_the_header_stays_put_when_a_canvas_takes_the_window(app):
    """With scrollbars that take room, a canvas gives the window's gutter up
    so it reaches the window's edge, and the header keeps its width: it must
    not be laid out again at the new width on every switch, which moved its
    right-hand buttons 15px further right over a canvas."""
    b2 = app["b"].browser_type.launch(
        ignore_default_args=["--hide-scrollbars"])
    try:
        ctx, pg, errs = _page({"b": b2, "url": app["url"]})
        nm = _collection(pg)
        _click(pg, "^Canvas$")
        _placed(pg)
        _at_100(pg)
        pg.wait_for_timeout(600)
        ids = ["doc-find", "doc-full", "doc-present", "doc-autoslides",
               "filters-toggle"]
        where = (
            "ids=>{const o={};ids.forEach(i=>{const e=document"
            ".getElementById(i);if(e&&e.offsetParent)o[i]=Math.round(e"
            ".getBoundingClientRect().left*10)/10});const t=document"
            ".querySelector('.apptop').getBoundingClientRect();return "
            "{btn:o,top:Math.round(t.right),inner:innerWidth,page:document"
            ".documentElement.scrollWidth,sx:scrollX}}")
        on_canvas = pg.evaluate(where, ids)
        # the notebook's tab, where the window keeps its gutter
        pg.locator("[role=tab]").filter(
            has_text="example_climate").first.click()
        pg.wait_for_timeout(800)
        gutter = pg.evaluate("innerWidth-document.documentElement"
                             ".clientWidth")
        if gutter <= 0:
            pytest.skip("scrollbars here lie over the page")
        on_nb = pg.evaluate(where, ids)
        assert on_nb["btn"] and on_canvas["btn"] == on_nb["btn"]
        # over the canvas the header still reaches the window's edge (no
        # notch of page beside it), the canvas does too, and the page
        # never scrolls sideways
        assert on_canvas["top"] == on_canvas["inner"] == 1366
        pg.evaluate("n=>SemCollect.open(n)", nm)
        pg.wait_for_timeout(800)
        assert pg.evaluate(
            "s=>Math.round(document.querySelector(s+' .col-view')"
            ".getBoundingClientRect().right)", _COL) == 1366
        again = pg.evaluate(where, ids)
        assert again["btn"] == on_nb["btn"]
        assert again["page"] <= 1366 and again["sx"] == 0
        assert errs == [], errs
        ctx.close()
    finally:
        b2.close()


# ---- the canvas decides from heights measured ----

_CODE_ON_ARRANGE = (
    "([s,arrange])=>{const b=document.querySelector('#tv-code');"
    "for(let i=0;i<4&&b.getAttribute('data-cs')!=='visible';i++) b.click();"
    "if(arrange){const a=[...document.querySelectorAll(s+' button')]"
    ".find(x=>x.textContent.trim()==='Arrange');a.click();}"
    "return b.getAttribute('data-cs')}")
_ARRANGE = ("s=>{[...document.querySelectorAll(s+' button')].find(x=>x"
            ".textContent.trim()==='Arrange').click()}")


def test_arrange_at_once_after_code_on_measures_where_the_folds_end(app):
    """verify3: Arrange pressed within half a second of the Code filter
    turning On measured the folds half open -- the boxes off screen
    finished growing unseen -- and the boxes it put under them stayed
    under them (Fold to On: 9 pairs at 0 ms, 7 at 300, 4 at 500, the
    same 12 s later). Measured for real, a fold is measured where it
    ends."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    pg.wait_for_timeout(1500)
    for wait in (0, 300):
        _code_to(pg, "collapsed")
        pg.evaluate(_ARRANGE, _COL)
        _settled(pg)
        assert _true_overlaps(pg) == 0
        # Fold to On, and Arrange in the same moment -- or 300 ms on
        assert pg.evaluate(_CODE_ON_ARRANGE, [_COL, wait == 0]) == "visible"
        if wait:
            pg.wait_for_timeout(wait)
            pg.evaluate(_ARRANGE, _COL)
        pg.wait_for_timeout(600)
        assert _true_overlaps(pg) == 0, wait
        _settled(pg)
        assert _true_overlaps(pg) == 0, wait
    assert errs == [], errs
    ctx.close()


def test_the_filters_changed_on_the_feed_are_measured_on_the_canvas(app):
    """verify3: the Filters changed while the collection showed its feed
    -- nothing watched -- and back on the canvas a box believed 436px
    tall was 668 and covered the next, 9 pairs, saved so (1 still there
    after a reload). The heights go with the Filters they were measured
    under; shown under others, every box is measured, and what grew moves
    what it covers, before the switch is drawn."""
    ctx, pg, errs = _page(app)
    nm = _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    pg.wait_for_timeout(1500)
    _code_to(pg, "hidden")
    _settled(pg)
    pg.evaluate(_ARRANGE, _COL)
    _settled(pg)
    assert _true_overlaps(pg) == 0
    before = {b["id"]: b["y"] for b in _boxes(pg)}
    _click(pg, "^Feed$")
    pg.wait_for_timeout(600)
    _code_to(pg, "visible")
    pg.wait_for_timeout(600)
    _click(pg, "^Canvas$")
    _placed(pg)
    # the switch itself moved what grew onto others: no idle pass waited for
    pg.wait_for_timeout(100)
    assert _true_overlaps(pg) == 0
    after = {b["id"]: b["y"] for b in _boxes(pg)}
    assert [k for k in before if after[k] != before[k]], "nothing moved"
    _settled(pg)
    assert _true_overlaps(pg) == 0
    # ...and kept: the canvas a reload opens has none on another either
    pg.wait_for_timeout(1500)
    pg.reload(wait_until="load")
    _loaded(pg)
    pg.wait_for_timeout(800)
    pg.evaluate("n=>SemCollect.open(n)", nm)
    _placed(pg)
    _code_to(pg, "visible")
    _settled(pg)
    assert _true_overlaps(pg) == 0
    assert errs == [], errs
    ctx.close()


def test_arrange_after_a_reload_waits_for_no_picture(app):
    """After a reload the boxes off screen have their pictures still to come
    (they load lazily), and Arrange must not measure them without. A box
    measured with a picture on its way asks for it now and is measured again
    when it arrives, and what it then covers is moved."""
    ctx, pg, errs = _page(app)
    nm = _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    pg.wait_for_timeout(2500)
    pg.reload(wait_until="load")
    _loaded(pg)
    pg.wait_for_timeout(1000)
    if not pg.evaluate("s=>!!document.querySelector(s+' .col-view')", _COL):
        pg.evaluate("n=>SemCollect.open(n)", nm)
    _placed(pg)
    lazy = pg.evaluate("s=>[...document.querySelectorAll(s+' .col-box img')]"
                       ".filter(i=>!i.complete).length", _COL)
    pg.evaluate(_ARRANGE, _COL)
    pg.wait_for_timeout(1500)
    # the truth: every picture arrived, every box drawn
    pg.evaluate("s=>document.querySelectorAll(s+' .col-box img').forEach("
                "i=>{i.loading='eager'})", _COL)
    pg.wait_for_function("s=>[...document.querySelectorAll(s+' .col-box "
                         "img')].every(i=>i.complete)", arg=_COL,
                         timeout=15000)
    _settled(pg)
    assert _true_overlaps(pg) == 0, lazy
    assert errs == [], errs
    ctx.close()


def _in_view(pg, cid, grip=False):
    """a point on box `cid`'s title (or its corner), the box scrolled to"""
    return pg.evaluate(
        "([s,id,grip])=>{const b=document.querySelector(s+' .col-box"
        "[data-col=\"'+id+'\"]');const v=document.querySelector(s+' "
        ".col-view');v.scrollTop=Math.max(0,b.offsetTop+(grip?b"
        ".offsetHeight-300:-120));v.scrollLeft=Math.max(0,b.offsetLeft+"
        "(grip?b.offsetWidth-500:-120));const t=grip?b.querySelector("
        "'.col-grip'):b.querySelector('.cardtitle');const r=t"
        ".getBoundingClientRect();return grip?[r.x+r.width/2,r.y+r.height"
        "/2]:[r.x+8,r.y+r.height/2]}", [_COL, cid, grip])


def test_arrange_while_a_box_is_held_lets_it_go(app):
    """verify3: Arrange pressed while a box was held (a second pointer,
    a key) scrolled the canvas under it and the drop added that scroll:
    a sideways resize ended a 200 x 80 box with a height of its own, a
    moved box landed on three arranged ones. A re-layout lets the box go
    back where it was, as Esc does, and says so."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    pg.wait_for_timeout(1500)
    ids = [b["id"] for b in _boxes(pg) if not b["gone"]]
    # ---- a box held mid-drag
    x = ids[4]
    p = _in_view(pg, x)
    pg.wait_for_timeout(250)
    pg.mouse.move(*p)
    pg.mouse.down()
    for k in range(1, 7):
        pg.mouse.move(p[0] + 20 * k, p[1] + 25 * k)
        pg.wait_for_timeout(16)
    pg.evaluate(_ARRANGE, _COL)
    toast = pg.evaluate("document.getElementById('doc-toast').textContent")
    for k in range(7, 12):
        pg.mouse.move(p[0] + 20 * k, p[1] + 25 * k)
        pg.wait_for_timeout(16)
    pg.mouse.up()
    pg.wait_for_timeout(800)
    assert not pg.evaluate("SemApp.shells[SemApp.active]._cv.g")
    assert _true_overlaps(pg) == 0
    # ---- a box held mid-resize, sideways only (Arrange fitted the view)
    _at_100(pg)
    pg.wait_for_timeout(400)
    y = ids[6]
    w0 = pg.evaluate("id=>SemApp.shells[SemApp.active]._cv.model.items"
                     ".find(i=>i.id===id).box", y)
    g = _in_view(pg, y, grip=True)
    pg.wait_for_timeout(250)
    pg.mouse.move(*g)
    pg.mouse.down()
    for k in range(1, 7):
        pg.mouse.move(g[0] - 25 * k, g[1])
        pg.wait_for_timeout(16)
    pg.evaluate(_ARRANGE, _COL)
    pg.mouse.move(g[0] - 180, g[1])
    pg.wait_for_timeout(30)
    pg.mouse.up()
    pg.wait_for_timeout(800)
    box = pg.evaluate("id=>SemApp.shells[SemApp.active]._cv.model.items"
                      ".find(i=>i.id===id).box", y)
    # as wide as Arrange makes every box, and still as tall as its content
    assert box["w"] == w0["w"] == 464 and "h" not in box
    assert _true_overlaps(pg) == 0
    # ...and the toast said what became of the box held
    assert "The box you were moving went back first" in toast
    # ---- and the zoom while a box is held: let go, and said
    _at_100(pg)
    pg.wait_for_timeout(400)
    p = _in_view(pg, ids[2])
    pg.wait_for_timeout(250)
    pg.mouse.move(*p)
    pg.mouse.down()
    pg.mouse.move(p[0] + 60, p[1] + 60, steps=4)
    pg.evaluate("s=>[...document.querySelectorAll(s+' button')].find(x=>x"
                ".textContent.trim()==='Out').click()", _COL)
    assert "The box you were moving went back" in pg.evaluate(
        "document.getElementById('doc-toast').textContent")
    pg.mouse.up()
    pg.wait_for_timeout(500)
    assert _true_overlaps(pg) == 0
    assert errs == [], errs
    ctx.close()


def test_what_is_fixed_to_the_right_stays_put_across_a_switch(app):
    """verify3: with scrollbars that take room the page is 15px wider
    over a canvas, which gives the window's gutter up -- and Find and the
    Variables pane, fixed to the window's right, moved 15px on every
    switch. They take the gutter as a margin over a canvas, as the
    header takes it as padding; the toast, centred, half of it."""
    b2 = app["b"].browser_type.launch(
        ignore_default_args=["--hide-scrollbars"])
    try:
        ctx, pg, errs = _page({"b": b2, "url": app["url"]})
        nm = _collection(pg)
        _click(pg, "^Canvas$")
        _placed(pg)
        _at_100(pg)
        pg.wait_for_timeout(600)
        pg.locator("[role=tab]").filter(
            has_text="example_climate").first.click()
        pg.wait_for_timeout(800)
        if pg.evaluate("innerWidth-document.documentElement"
                       ".clientWidth") <= 0:
            pytest.skip("scrollbars here lie over the page")
        pg.keyboard.press("Control+f")
        pg.wait_for_timeout(300)
        pg.keyboard.type("temp")
        ids = ["docfind", "varspane", "doc-toast"]
        show = ("()=>{document.getElementById('varspane').hidden=false;"
                "const t=document.getElementById('doc-toast');t.textContent="
                "'where it sits';t.hidden=false;clearTimeout(t._tm)}")
        where = ("ids=>ids.map(i=>{const r=document.getElementById(i)"
                 ".getBoundingClientRect();return [Math.round(r.left),"
                 "Math.round(r.right)]})")
        pg.evaluate(show)
        on_nb = pg.evaluate(where, ids)
        assert all(r[1] > r[0] for r in on_nb), on_nb
        pg.evaluate("n=>SemCollect.open(n)", nm)
        pg.wait_for_timeout(800)
        pg.evaluate(show)
        assert pg.evaluate("document.documentElement.classList"
                           ".contains('col-canvas-on')")
        assert pg.evaluate(where, ids) == on_nb
        # ---- presenting the canvas (verify4): no tab to switch to and
        # no scrollbar beside it, so the bar's toggle keeps its own 10px
        # from the window's edge -- given the gutter it sat 25px in
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        pg.click("#doc-present")
        pg.wait_for_timeout(900)
        assert pg.evaluate("document.body.classList.contains("
                           "'doc-presenting')")
        right = pg.evaluate(
            "()=>{const r=document.getElementById('present-bar-show')"
            ".getBoundingClientRect();return [Math.round(r.right),"
            "innerWidth,getComputedStyle(document.getElementById("
            "'present-bar-show')).marginRight]}")
        assert right[2] == "0px" and right[1] - right[0] == 10, right
        pg.evaluate("document.getElementById('pb-exit').click()")
        pg.wait_for_timeout(500)
        assert errs == [], errs
        ctx.close()
    finally:
        b2.close()


# ---- A box never covers another unless you put it there. One pass keeps
# it whenever the canvas settles; the pairs that are yours are named in a
# box's `over` ----

# the pairs on one another with every box drawn in full, but those you
# put there (one box's `over` names the other)
_BAD_PAIRS = (
    "s=>{const p=document.querySelector(s+' .col-plane');"
    "p.classList.add('col-measure');const A=window.SemApp,cv=A.shells["
    "A.active]._cv,ok={};cv.model.items.forEach(i=>((i.box&&i.box.over)"
    "||[]).forEach(o=>{ok[[i.id,o].sort().join(' ')]=1}));const b=[..."
    "document.querySelectorAll(s+' .col-box:not(.col-gone):not("
    ".col-unplaced)')].map(e=>({id:e.dataset.col,x:e.offsetLeft,y:e"
    ".offsetTop,w:e.offsetWidth,h:e.offsetHeight}));p.classList.remove("
    "'col-measure');const out=[];for(let i=0;i<b.length;i++)for(let j=i+1;"
    "j<b.length;j++){const a=b[i],c=b[j];if(a.x<c.x+c.w&&c.x<a.x+a.w&&a.y<"
    "c.y+c.h&&c.y<a.y+a.h&&!ok[[a.id,c.id].sort().join(' ')])out.push("
    "[a.id,c.id])}return out}")


def _bad(pg):
    return pg.evaluate(_BAD_PAIRS, _COL)


def _text_size(pg, which, n=1):
    """Text size on the View tab of the ribbon: bigger, smaller, or the
    readout (back to 100%)"""
    sel = {"bigger": "#md-bigger", "smaller": "#md-smaller",
           "reset": "#md-size-val"}[which]
    pg.click("#ab-tab-view")
    pg.wait_for_timeout(200)
    for _ in range(n):
        if not pg.evaluate("q=>!!(document.querySelector(q)||{})"
                           ".offsetParent", sel):
            pg.evaluate("(()=>{const f=document.querySelector("
                        "'#ab-size .ab-foldbtn');if(f) f.click();})()")
            pg.wait_for_timeout(250)
        pg.click(sel)
        pg.wait_for_timeout(150)
    pg.click("#ab-tab-filters")
    pg.wait_for_timeout(150)


def _filter_to(pg, btn, state, gap=60):
    for _ in range(4):
        if pg.evaluate(f"document.querySelector('#{btn}')"
                       ".getAttribute('data-cs')") == state:
            return
        pg.click("#" + btn)
        pg.wait_for_timeout(gap)
    raise AssertionError(f"{btn} never reached {state}")


def _canvas_after(pg):
    """the canvas on screen again (an undo may have made it the feed),
    and settled"""
    if not pg.evaluate("s=>!!document.querySelector(s+' .col-view')", _COL):
        _click(pg, "^Canvas$")
    _placed(pg)
    return _settled(pg)


def test_text_size_leaves_no_box_on_another(app):
    """verify4: Text size is the shell's --mdscale -- no class changes --
    and bigger x3 on the canvas left 12 boxes on others, each believed
    its old height. Set back at 100% and Arranged, the canvas still said
    it had measured at 140%, so 140% set on the notebook's tab was
    missed on the way back: 12 again. Both are measured now, and the
    rule keeps every box clear."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    pg.wait_for_timeout(1500)
    pg.evaluate(_ARRANGE, _COL)
    _settled(pg)
    _text_size(pg, "bigger", 3)
    _settled(pg)
    assert _true_overlaps(pg) == 0
    # ---- 100% on the canvas and Arranged; 140% set on the notebook
    _text_size(pg, "reset")
    pg.evaluate(_ARRANGE, _COL)
    _settled(pg)
    assert _true_overlaps(pg) == 0
    nb = pg.locator("[role=tab]").filter(has_text="example_climate").first
    nb.click()
    pg.wait_for_timeout(600)
    _text_size(pg, "bigger", 3)
    pg.evaluate("n=>SemCollect.open(n)", pg.evaluate(
        "SemCollect.names()")[0])
    _canvas_after(pg)
    assert _true_overlaps(pg) == 0
    # ...and smaller again: no box left on another, none moved for nothing
    _text_size(pg, "reset")
    _settled(pg)
    assert _true_overlaps(pg) == 0
    assert errs == [], errs
    ctx.close()


def test_boxes_the_filters_bring_back_lie_on_no_box(app):
    """verify4: Code On with Markdown Hidden, Arrange; then Code Hidden
    and Markdown Fold together, which brings back the markdown boxes and
    places them -- below the code boxes' shrunk heights, in the room they
    keep for growing back; Code On again, they grew back over them and
    pushed nothing (2 pairs, saved so; 3 through the feed). No box keeps
    a room now: what grows back moves what it would cover (THE PASS)."""
    ctx, pg, errs = _page(app)
    nm = _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    pg.wait_for_timeout(1200)
    for feed in (False, True):
        _filter_to(pg, "tv-code", "visible")
        _filter_to(pg, "tv-markdown", "hidden")
        _settled(pg)
        pg.evaluate(_ARRANGE, _COL)
        _settled(pg)
        if feed:
            _click(pg, "^Feed$")
            pg.wait_for_timeout(400)
        _filter_to(pg, "tv-code", "hidden")
        _filter_to(pg, "tv-markdown", "collapsed")
        if feed:
            _click(pg, "^Canvas$")
        _canvas_after(pg)
        assert _true_overlaps(pg) == 0
        if feed:
            _click(pg, "^Feed$")
            pg.wait_for_timeout(400)
        _filter_to(pg, "tv-code", "visible")
        if feed:
            _click(pg, "^Canvas$")
        _canvas_after(pg)
        assert _true_overlaps(pg) == 0, feed
    # ...and kept so: a reload finds none on another either
    pg.wait_for_timeout(1500)
    pg.reload(wait_until="load")
    _loaded(pg)
    pg.wait_for_timeout(800)
    pg.evaluate("n=>SemCollect.open(n)", nm)
    _canvas_after(pg)
    assert _true_overlaps(pg) == 0
    assert errs == [], errs
    ctx.close()


def test_undoing_an_arrange_made_after_a_box_grew(app):
    """verify4 (the fuzzer's seed 32, minimised): Markdown Fold, Arrange,
    Show code on a box, Arrange, Ctrl+Z -- the places from before the
    second Arrange came back at today's heights and nothing moved: one
    box lay on the next for good. The rule works the places out again,
    as part of the undo (Ctrl+Y redoes the Arrange)."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    pg.wait_for_timeout(1200)
    _filter_to(pg, "tv-markdown", "collapsed")
    _settled(pg)
    pg.evaluate(_ARRANGE, _COL)
    _settled(pg)
    # a real click on Show code of the 15th item's box, well down the
    # canvas (the minimised case)
    sel = pg.evaluate(
        "s=>{const id=SemApp.shells[SemApp.active]._cv.model.items[14].id;"
        "const q=s+' .col-box[data-col=\"'+id+'\"] .codetoggle';document"
        ".querySelector(q).scrollIntoView({block:'center'});return q}", _COL)
    pg.wait_for_timeout(400)
    pt = pg.evaluate("q=>{const r=document.querySelector(q)"
                     ".getBoundingClientRect();return [r.x+r.width/2,"
                     "r.y+r.height/2]}", sel)
    pg.mouse.click(*pt)
    _settled(pg)
    assert _true_overlaps(pg) == 0
    pg.evaluate(_ARRANGE, _COL)
    _settled(pg)
    arranged = _still(pg)
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    _canvas_after(pg)
    assert _true_overlaps(pg) == 0
    pg.wait_for_timeout(2000)
    assert _true_overlaps(pg) == 0
    pg.keyboard.press("Control+y")
    assert _canvas_after(pg) == arranged
    assert _true_overlaps(pg) == 0
    assert errs == [], errs
    ctx.close()


def test_a_box_you_put_on_another_stays_there(make_app):
    """The other half of the rule: a box you drop on another is yours
    there -- through a reload, an undo and its redo -- until you move
    either again or Arrange."""
    a = make_app(extra=[_notes_canvas()])
    ctx, pg, errs = _page(a)
    pg.evaluate("SemCollect.open('board')")
    _placed(pg)
    _settled(pg)
    assert _bad(pg) == [] and _overlaps(_boxes(pg)) == 0
    # ---- n3 dropped half onto n1 (the grid's second column, a row up)
    t = _rect(pg, _COL + ' .col-box[data-col="n3"] .cardtitle')
    _drag(pg, t[0] + 10, t[1] + t[3] / 2, 0, -120, steps=8)
    _settled(pg)
    over = pg.evaluate("s=>SemApp.shells[SemApp.active]._cv.model.items"
                       ".find(i=>i.id==='n3').box.over", _COL)
    assert over == ["n1"]
    on = _pos(pg, "n3")
    assert _overlaps(_boxes(pg)) == 1 and _bad(pg) == []
    # ---- kept through a reload, an undo and its redo
    pg.wait_for_timeout(1500)
    pg.reload(wait_until="load")
    _loaded(pg)
    pg.wait_for_timeout(800)
    pg.evaluate("SemCollect.open('board')")
    _canvas_after(pg)
    assert _pos(pg, "n3") == on and _bad(pg) == []
    # moved again by you (a nudge right, still on n1): yours again
    pg.evaluate("s=>document.querySelector(s+' .col-box[data-col=\"n3\"]')"
                ".focus()", _COL)
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(700)
    _settled(pg)
    assert _pos(pg, "n3") == [on[0] + 8, on[1]] and _bad(pg) == []
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    _canvas_after(pg)
    assert _pos(pg, "n3") == on and _bad(pg) == []
    # ---- Arrange ends every pair; its undo brings them back
    pg.evaluate(_ARRANGE, _COL)
    _settled(pg)
    assert _overlaps(_boxes(pg)) == 0
    assert pg.evaluate("s=>SemApp.shells[SemApp.active]._cv.model.items"
                       ".every(i=>!i.box.over)", _COL)
    pg.keyboard.press("Control+z")
    _canvas_after(pg)
    assert _pos(pg, "n3") == on and _bad(pg) == []
    assert errs == [], errs
    ctx.close()


def test_a_short_fuzz_leaves_no_box_on_another_that_is_not_yours(app):
    """A few seeded runs of what a person does -- the Filters (on the
    canvas and in the feed), Show code, Text size, Arrange, undo and
    redo, the notebook's tab and back, a scroll, a drag to a clear spot
    or onto another box, a box narrowed, Its code, a note under a box and
    one of your own; and (verify6) the window made another size for a
    moment, Earlier or Later on a box (the collection drawn again), a drop
    at once after a Show code, a box widened -- with the canvas settled
    after each: no two boxes on show lie on each other but a pair you put
    there, and a box you drop names exactly the boxes it lies on."""
    import random
    ctx, pg, errs = _page(app)
    nm = _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    pg.wait_for_timeout(1200)
    nb = pg.locator("[role=tab]").filter(has_text="example_climate").first
    filt = ("tv-code", "tv-markdown", "tv-output", "tv-plots")
    states = ("visible", "collapsed", "hidden")

    def toggle(rnd):
        n = pg.evaluate(
            "s=>{const v=document.querySelector(s+' .col-view')"
            ".getBoundingClientRect();window.__ts=[...document"
            ".querySelectorAll(s+' .col-box:not(.col-gone) .codetoggle')]"
            ".filter(x=>{const r=x.getBoundingClientRect();return x"
            ".offsetParent&&r.top>v.top+10&&r.bottom<v.bottom-10});"
            "return window.__ts.length}", _COL)
        if n:
            pg.evaluate("k=>window.__ts[k].click()", rnd.randrange(n))

    def in_view():
        return _cvq(pg, "const v=cv.view.getBoundingClientRect();return cv"
                    ".model.items.map(i=>i.id).filter(i=>{const g=cv.boxes[i]"
                    ";if(!g||g.classList.contains('col-gone')||g.classList"
                    ".contains('col-unplaced')) return false;const t=g"
                    ".querySelector('.cardtitle').getBoundingClientRect();"
                    "return t.top>v.top+10&&t.bottom<v.bottom-10&&t.left>v"
                    ".left&&t.right<v.right-40})") or []

    def drag(rnd):
        # a box on screen to a spot clear of every box, true heights
        spot = pg.evaluate(
            "([s,r])=>{const v=document.querySelector(s+' .col-view'),"
            "p=document.querySelector(s+' .col-plane'),cv=SemApp.shells["
            "SemApp.active]._cv,z=cv.z;p.classList.add('col-measure');"
            "const b=[...document.querySelectorAll(s+' .col-box:not("
            ".col-gone):not(.col-unplaced)')].map(e=>({e:e,x:e.offsetLeft,"
            "y:e.offsetTop,w:e.offsetWidth,h:e.offsetHeight}));p.classList"
            ".remove('col-measure');const vr=v.getBoundingClientRect();"
            "const on=b.filter(q=>{const t=q.e.querySelector('.cardtitle')"
            ".getBoundingClientRect();return t.top>vr.top+10&&t.bottom<vr"
            ".bottom-10&&t.left>vr.left&&t.right<vr.right});if(!on.length) "
            "return null;const me=on[Math.floor(r[0]*on.length)];const sx="
            "v.scrollLeft/z,sy=v.scrollTop/z;for(let k=0;k<40;k++){const x="
            "Math.round((sx+((k*37+r[1]*97)%100)/100*(vr.width/z-me.w))/8)*8,"
            "y=Math.round((sy+((k*53+r[2]*89)%100)/100*(vr.height/z-80))/8)"
            "*8;if(b.every(q=>q===me||!(x-16<q.x+q.w&&q.x<x+me.w+16&&y-16<q.y"
            "+q.h&&q.y<y+me.h+16))){const t=me.e.querySelector('.cardtitle')"
            ".getBoundingClientRect();return [t.x+8,t.y+t.height/2,(x-me.x)*"
            "z,(y-me.y)*z]}}return null}", [_COL, [rnd.random(),
                                                  rnd.random(),
                                                  rnd.random()]])
        if spot:
            _drag(pg, spot[0], spot[1], spot[2], spot[3], steps=6)

    def onto(rnd):
        # a box on screen onto the lower half of another on screen
        on = in_view()
        if len(on) < 2:
            return
        me, it = rnd.sample(on, 2)
        t = _true(pg)
        if me not in t or it not in t:
            return
        tx = t[it]["x"] + rnd.choice((-80, 0, 64))
        ty = (t[it]["y"] + t[it]["h"] // 2) // 8 * 8
        _head_to(pg, me, max(24, tx // 8 * 8), ty)
        # named: exactly what it lies on as it is dropped
        assert sorted(_over(pg, me)) == _covers(_true(pg), me), (me, it)

    def narrow(rnd, dws=(-200, -120, 160)):
        on = in_view()
        if not on:
            return
        i = rnd.choice(on)
        if _cvq(pg, "return !!cv.model.items.find(x=>x.id===a).box.h", i):
            return
        _cvq(pg, "cv.view.scrollTop=Math.max(0,(cv.boxes[a].offsetTop+cv"
             ".boxes[a].offsetHeight)*cv.z-260)", i)
        pg.wait_for_timeout(200)
        g = _cvq(pg, "const r=cv.boxes[a].querySelector('.col-grip')"
                 ".getBoundingClientRect();return [r.x+r.width/2,r.y+r"
                 ".height/2]", i)
        _drag(pg, g[0], g[1], rnd.choice(dws), 2, steps=6)

    def bar(rnd, word):
        on = in_view()
        if on:
            _bar(pg, rnd.choice(on), word)
            pg.wait_for_timeout(300)

    def write():
        pg.wait_for_timeout(300)
        if pg.evaluate("(document.activeElement||{}).tagName==='TEXTAREA'"):
            pg.keyboard.insert_text("a note\n\nof a few\n\nlines")
            pg.keyboard.press("Control+Enter")

    for seed in (1, 2, 3):
        rnd = random.Random(613 + seed)
        for step in range(16):
            op = rnd.choice(("filter", "filter", "toggle", "toggle", "text",
                             "arrange", "undo", "undo", "redo", "tabs",
                             "feed", "scroll", "drag", "onto", "onto",
                             "narrow", "itscode", "under", "note", "window",
                             "order", "growdrop", "widen"))
            if op == "filter":
                _filter_to(pg, rnd.choice(filt), rnd.choice(states),
                           gap=rnd.choice((0, 60)))
            elif op == "toggle":
                toggle(rnd)
            elif op == "text":
                _text_size(pg, rnd.choice(("bigger", "smaller", "reset")),
                           rnd.randint(1, 2))
            elif op == "arrange":
                pg.evaluate(_ARRANGE, _COL)
            elif op in ("undo", "redo"):
                pg.evaluate("document.activeElement&&document"
                            ".activeElement.blur()")
                pg.keyboard.press("Control+z" if op == "undo"
                                  else "Control+y")
            elif op == "tabs":
                nb.click()
                pg.wait_for_timeout(rnd.choice((100, 500)))
                pg.evaluate("n=>SemCollect.open(n)", nm)
            elif op == "feed":
                _click(pg, "^Feed$")
                pg.wait_for_timeout(300)
                _filter_to(pg, rnd.choice(filt), rnd.choice(states))
                _click(pg, "^Canvas$")
            elif op == "scroll":
                pg.evaluate("([s,y])=>{document.querySelector(s+' "
                            ".col-view').scrollTop=y}",
                            [_COL, rnd.randrange(0, 3000)])
            elif op == "drag":
                drag(rnd)
            elif op == "onto":
                onto(rnd)
            elif op == "narrow":
                narrow(rnd)
            elif op == "itscode":
                bar(rnd, "Its code")
                pg.evaluate("(()=>{const p=document.querySelector("
                            "'.col-pick');if(p) p.click();})()")
            elif op == "under":
                bar(rnd, "Note")
                write()
            elif op == "window":
                # devtools opened and closed, say: the outputs capped at
                # 62% of the window's height are another height meanwhile
                pg.set_viewport_size({"width": 1280, "height": 500})
                pg.wait_for_timeout(rnd.choice((300, 1200)))
                pg.set_viewport_size({"width": 1366, "height": 657})
                pg.wait_for_timeout(300)
            elif op == "order":
                bar(rnd, rnd.choice(("Earlier", "Later")))
            elif op == "growdrop":
                toggle(rnd)
                drag(rnd)
            elif op == "widen":
                narrow(rnd, (200, 320))
            else:
                _click(pg, "^Add a note$")
                write()
            pg.wait_for_timeout(rnd.choice((0, 200, 600)))
            _canvas_after(pg)
            assert _bad(pg) == [], (seed, step, op)
    assert errs == [], errs
    ctx.close()


# ---- The pass is the one thing that moves a box you did not move.
# Nothing springs back; a drop is exactly where you put it; a box is
# measured whenever anything in it changes ----

def _cvq(pg, expr, arg=None):
    """evaluate `expr` with cv, a and s bound"""
    return pg.evaluate(
        "([a,s])=>{const sh=SemApp.shells[SemApp.active];const cv=sh&&"
        "sh._cv;return (function(cv,a,s){" + expr + "})(cv,a,s)}",
        [arg, _COL])


def _true(pg):
    """every box on show and placed, drawn in full: {id: x, y, w, h}"""
    out = pg.evaluate(
        "s=>{const p=document.querySelector(s+' .col-plane');p.classList"
        ".add('col-measure');const r={};[...document.querySelectorAll(s+"
        "' .col-box:not(.col-gone):not(.col-unplaced)')].forEach(b=>{r[b"
        ".dataset.col]=[b.offsetLeft,b.offsetTop,b.offsetWidth,b"
        ".offsetHeight]});p.classList.remove('col-measure');return r}", _COL)
    return {k: dict(zip("xywh", v, strict=True)) for k, v in out.items()}


def _covers(t, a):
    """the boxes box `a` lies on, in true boxes t"""
    A = t[a]
    return sorted(k for k, B in t.items() if k != a and A["x"] < B["x"]
                  + B["w"] and B["x"] < A["x"] + A["w"] and A["y"] < B["y"]
                  + B["h"] and B["y"] < A["y"] + A["h"])


def _over(pg, i):
    return _cvq(pg, "const it=cv.model.items.find(x=>x.id===a);"
                "return (it.box&&it.box.over)||[]", i)


def _head_to(pg, i, tx, ty):
    """drag box i by its head so that it lands at (tx, ty) on the plane"""
    _cvq(pg, "const it=cv.model.items.find(x=>x.id===a);cv.view.scrollTop="
         "Math.max(0,it.box.y*cv.z-140);cv.view.scrollLeft=Math.max(0,"
         "it.box.x*cv.z-140)", i)
    pg.wait_for_timeout(250)
    x, y, bx, by_, z = _cvq(
        pg, "const it=cv.model.items.find(x=>x.id===a);const r=cv.boxes[a]"
        ".querySelector('.col-box-in>.col-card>.cardhead .cardtitle')"
        ".getBoundingClientRect();return [r.x+8,r.y+r.height/2,it.box.x,"
        "it.box.y,cv.z]", i)
    _drag(pg, x, y, (tx - bx) * z, (ty - by_) * z, steps=10)


def _bar(pg, i, word):
    return _cvq(pg, "const g=cv.boxes[a[0]];const b=[...g.querySelectorAll("
                "'.col-bar button')].find(x=>x.textContent.trim()===a[1]);"
                "if(!b) return false;b.click();return true", [i, word])


def test_a_box_grown_while_its_linked_cards_are_hidden_is_measured(app):
    """With Code Hidden, a box's Code button linked eight code cells under a
    box -- the Filters hid them, so the box's last linked card was gone,
    and the box counted as off screen for good: it grew from 399 to
    1,597px, believed 399, over 3 boxes. And a note under a box, then
    Markdown Hidden, then Show code on it: 554px believed 334, over 2."""
    ctx, pg, errs = _page(app, 1280, 600)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    _settled(pg)
    _filter_to(pg, "tv-code", "hidden", gap=150)
    _settled(pg)
    ids = _cvq(pg, "return cv.model.items.map(i=>i.id)")
    # a box Plot trace finds code behind (the verifier's: the 16th), in
    # view, Its code pressed
    hit = None
    for i in ids[15:] + ids[:15]:
        if not _cvq(pg, "const g=cv.boxes[a];return !!g&&!g.classList"
                    ".contains('col-gone')", i):
            continue
        _cvq(pg, "const it=cv.model.items.find(x=>x.id===a);cv.view"
             ".scrollTop=Math.max(0,it.box.y*cv.z-110)", i)
        pg.wait_for_timeout(300)
        h0 = _true(pg)[i]["h"]
        if not _bar(pg, i, "Code"):
            continue
        pg.wait_for_timeout(300)
        if "linked under" in pg.evaluate(
                "(document.getElementById('doc-toast')||{}).textContent"
                "||''"):
            hit = i
            break
    assert hit
    _settled(pg)
    t = _true(pg)
    assert t[hit]["h"] > h0 + 100        # the linked code, under it
    assert _cvq(pg, "return cv.hts[a]", hit) == t[hit]["h"]
    assert _bad(pg) == []
    # ---- a note under another box, Markdown Hidden, then Show code
    _filter_to(pg, "tv-code", "collapsed", gap=150)
    _settled(pg)
    # the first box with code, other than the one above, in view
    box = _cvq(pg, "const it=cv.model.items.find(i=>{const g=cv.boxes[i.id];"
               "return i.id!==a&&!!g&&!g.classList.contains('col-gone')&&!!g"
               ".querySelector('.codetoggle')});cv.view.scrollTop=Math.max(0,"
               "it.box.y*cv.z-40);cv.view.scrollLeft=Math.max(0,it.box.x*cv.z"
               "-40);return it.id", hit)
    pg.wait_for_timeout(300)
    assert box and _bar(pg, box, "Note")
    pg.wait_for_timeout(300)
    pg.keyboard.insert_text("a note\n\nunder it\n\nof a few lines")
    pg.keyboard.press("Control+Enter")
    _settled(pg)
    _filter_to(pg, "tv-markdown", "hidden", gap=150)
    _settled(pg)
    _cvq(pg, "cv.boxes[a].querySelector('.codetoggle').click()", box)
    _settled(pg)
    assert _cvq(pg, "return cv.hts[a]", box) == _true(pg)[box]["h"]
    assert _bad(pg) == []
    assert errs == [], errs
    ctx.close()


def test_a_box_you_drop_is_exactly_where_you_put_it(app):
    """verify5: a box dropped onto the lower part of a box that had grown
    went below it -- 1,752px -- because the grown box kept its room; and
    one dragged up onto the box above it, after Text size, swapped places
    with the next. A drop is where you put it, on what it lies on, and the
    boxes it lies on are named -- only those."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    _settled(pg)
    t0 = _true(pg)
    col0 = sorted((v["y"], k) for k, v in t0.items() if v["x"] == 24)
    col1 = sorted((v["y"], k) for k, v in t0.items() if v["x"] == 512)
    g = col0[0][1]
    # ---- G grows a lot: a note of 40 lines linked under it
    assert _bar(pg, g, "Note")
    pg.wait_for_timeout(300)
    pg.keyboard.insert_text("\n".join(f"line {i} of a long note"
                                      for i in range(40)))
    pg.keyboard.press("Control+Enter")
    _settled(pg)
    t1 = _true(pg)
    assert t1[g]["h"] > t0[g]["h"] + 800
    assert _bad(pg) == []
    # ---- D, the top of the other column, onto G's lower part
    d = col1[0][1]
    ty = (t0[g]["y"] + t0[g]["h"] + 40) // 8 * 8
    before = _still(pg)
    _head_to(pg, d, 88, ty)
    after = _settled(pg)
    assert after[d] == (88, ty)
    assert {k for k in after if after[k] != before[k]} == {d}
    t2 = _true(pg)
    assert g in _over(pg, d)
    assert sorted(_over(pg, d)) == _covers(t2, d)
    assert _bad(pg) == []
    # ---- after Text size bigger, a box dragged up onto the bottom of the
    # one above it stays there, and nothing else moves
    _text_size(pg, "bigger", 2)
    _settled(pg)
    t3 = _true(pg)
    col = sorted((v["y"], k) for k, v in t3.items() if v["x"] == 24)
    # (the column's last two: the columns fill the view, so a column holds
    # only a few boxes)
    a_, b_ = col[-2][1], col[-1][1]
    ty = (t3[a_]["y"] + t3[a_]["h"] - 40) // 8 * 8   # on its last 40px
    before = _still(pg)
    _head_to(pg, b_, 24, ty)
    after = _settled(pg)
    assert after[b_] == (24, ty)
    assert {k for k in after if after[k] != before[k]} == {b_}
    assert a_ in _over(pg, b_) and _bad(pg) == []
    assert errs == [], errs
    ctx.close()


def test_a_new_note_covers_nothing_and_shows_whatever_the_filters(app):
    """verify5: Add a note on the canvas went to the middle of the view
    over what was there and named 4 boxes as yours, pushing a column 40px
    down; with Markdown Hidden it opened an editor in a box that was not
    there. It goes where no box is, names nothing, and is shown while it
    is written."""
    ctx, pg, errs = _page(app, 1280, 600)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    _settled(pg)
    _cvq(pg, "cv.view.scrollTop=300*cv.z")
    pg.wait_for_timeout(300)
    before = _still(pg)
    _click(pg, "^Add a note$")
    pg.wait_for_timeout(500)
    nid = _cvq(pg, "return cv.model.items[cv.model.items.length-1].id")
    assert _over(pg, nid) == []
    pg.keyboard.insert_text("A note\n\nwith a few lines\n\nof text in it")
    pg.keyboard.press("Control+Enter")
    after = _settled(pg)
    t = _true(pg)
    assert _covers(t, nid) == [] and _over(pg, nid) == []
    assert all(after[k] == v for k, v in before.items())   # none moved
    assert _bad(pg) == []
    # ---- Markdown Hidden: the editor shows, on top, and takes the keys
    _filter_to(pg, "tv-markdown", "hidden", gap=150)
    _settled(pg)
    _click(pg, "^Add a note$")
    pg.wait_for_timeout(600)
    assert pg.evaluate(
        "()=>{const t=document.activeElement;if(!t||t.tagName!=='TEXTAREA'"
        "||!t.offsetParent) return false;const r=t.getBoundingClientRect();"
        "const e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);"
        "return e===t}")
    pg.keyboard.insert_text("written with Markdown hidden")
    pg.keyboard.press("Control+Enter")
    _settled(pg)
    # kept, it is the Filters' again: hidden, as every note is now
    last = _cvq(pg, "return cv.model.items[cv.model.items.length-1]")
    assert last["md"] == "written with Markdown hidden"
    assert _cvq(pg, "return cv.boxes[a].classList.contains('col-gone')",
                last["id"])
    assert _bad(pg) == []
    assert errs == [], errs
    ctx.close()


def test_a_width_alone_names_nothing_new(app):
    """verify5: a box narrowed by its corner, width only, wrapped onto the
    one below it and named it -- yours, so it could stay under it for
    good. The one below is moved down, and nothing is named; widened
    across the box beside it, it names nothing either: that box is moved
    down out of its way."""
    ctx, pg, errs = _page(app, 1280, 600)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    _settled(pg)
    t0 = _true(pg)
    col = sorted((v["y"], k) for k, v in t0.items() if v["x"] == 24)
    a, b = col[0][1], col[1][1]
    _cvq(pg, "cv.view.scrollTop=Math.max(0,(cv.boxes[a].offsetTop+cv.boxes"
         "[a].offsetHeight)*cv.z-260)", a)
    pg.wait_for_timeout(250)
    gx, gy = _cvq(pg, "const r=cv.boxes[a].querySelector('.col-grip')"
                  ".getBoundingClientRect();return [r.x+r.width/2,r.y+r"
                  ".height/2]", a)
    _drag(pg, gx, gy, -216, 2, steps=8)
    after = _settled(pg)
    t1 = _true(pg)
    assert t1[a]["w"] < t0[a]["w"] and t1[a]["h"] > t0[a]["h"]
    assert _over(pg, a) == [] and _over(pg, b) == []
    assert after[b][1] >= t1[a]["y"] + t1[a]["h"] + 24
    assert _bad(pg) == [] and _overlaps(_boxes(pg)) == 0
    # ---- widened across the top box of the next column
    c = sorted((v["y"], k) for k, v in t0.items() if v["x"] == 512)[0][1]
    _cvq(pg, "cv.view.scrollTop=Math.max(0,(cv.boxes[a].offsetTop+cv.boxes"
         "[a].offsetHeight)*cv.z-260);cv.view.scrollLeft=0", a)
    pg.wait_for_timeout(250)
    gx, gy = _cvq(pg, "const r=cv.boxes[a].querySelector('.col-grip')"
                  ".getBoundingClientRect();return [r.x+r.width/2,r.y+r"
                  ".height/2]", a)
    _drag(pg, gx, gy, 560, 2, steps=8)
    after = _settled(pg)
    t2 = _true(pg)
    assert t2[a]["x"] + t2[a]["w"] > t2[c]["x"]       # it reaches across
    assert _over(pg, a) == [] and _over(pg, c) == []
    assert after[a] == (t0[a]["x"], t0[a]["y"])        # it stays put
    assert after[c][1] >= t2[a]["y"] + t2[a]["h"] + 24
    assert _bad(pg) == [] and _overlaps(_boxes(pg)) == 0
    assert errs == [], errs
    ctx.close()


def test_text_size_on_a_canvas_measures_in_short_tasks(app):
    """verify5: Text size bigger on a canvas cost about 230 ms more of
    long tasks per click at 4x than before -- six boxes measured a task.
    The measuring runs a few boxes a task in view and one a task off
    screen, whatever the machine makes of each: the boxes are counted,
    not the milliseconds."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    _settled(pg)
    pg.click("#ab-tab-view")
    pg.wait_for_timeout(200)
    if not pg.evaluate("!!(document.querySelector('#md-bigger')||{})"
                       ".offsetParent"):
        pg.evaluate("(()=>{const f=document.querySelector('#ab-size "
                    ".ab-foldbtn');if(f) f.click();})()")
        pg.wait_for_timeout(250)
    # the boxes each task began to measure
    pg.evaluate("s=>{window.__ms=[];new MutationObserver(l=>{const n=new Set("
                "l.map(m=>m.target).filter(t=>t.classList.contains("
                "'col-measuring')&&!t.__seen));n.forEach(t=>{t.__seen=1});"
                "if(n.size) window.__ms.push(n.size)}).observe("
                "document.querySelector(s+' .col-view'),{subtree:true,"
                "attributes:true,attributeFilter:['class']})}", _COL)
    pg.click("#md-bigger")
    pg.wait_for_timeout(2500)
    _settled(pg)
    ms = pg.evaluate("window.__ms")
    assert sum(ms) > 10 and max(ms) <= 4, ms        # COL_VIEWN
    assert ms[-5:] == [1] * 5, ms                   # off screen, one a task
    assert _bad(pg) == []
    assert errs == [], errs
    ctx.close()


def test_a_box_shown_again_is_measured_before_arrange_places_it(app):
    """Code Fold, then Hidden (the boxes of code alone go), Arrange (they
    give up their places), then Code On and Arrange at once. A box shown
    again must not be placed at the height it measured under Code Fold, or
    pairs lie on each other for good. What cannot be measured while it is
    gone is not known for real, so Arrange measures it."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    _settled(pg)
    _code_to(pg, "collapsed")
    _settled(pg)
    _code_to(pg, "hidden")
    _settled(pg)
    _click(pg, "^Arrange$")
    _settled(pg)
    gone = _cvq(pg, "return cv.model.items.filter(i=>cv.boxes[i.id]"
                ".classList.contains('col-gone')).map(i=>[i.id,!!i.box,"
                "!!cv.real[i.id]])")
    assert gone, "Code Hidden hid no box"
    # no place, and no height believed from the Filters it was hidden by
    assert all(not placed and not real for _, placed, real in gone), gone
    pg.click("#tv-code")                       # Hidden -> On
    assert pg.evaluate("document.querySelector('#tv-code')"
                       ".getAttribute('data-cs')") == "visible"
    _click(pg, "^Arrange$")                    # at once
    _settled(pg)
    t = _true(pg)
    believed = _cvq(pg, "const o={};cv.model.items.forEach(i=>{if(i.box"
                    "&&!i.box.h) o[i.id]=cv.hts[i.id]});return o")
    assert {k: v["h"] for k, v in t.items() if k in believed} == {
        k: v for k, v in believed.items() if k in t}
    assert _bad(pg) == [] and _overlaps(_boxes(pg)) == 0
    assert errs == [], errs
    ctx.close()


def test_a_box_moved_before_the_canvas_settles_stays_where_you_put_it(app):
    """Code On, and before the canvas has settled a box is dropped. It must
    land where it was put and stay there when the growth above it, off
    screen, is measured later. The drop names what it lies on as it lands,
    measured, and what grew moves what it moves round it. A run of keys
    behaves alike."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    _filter_to(pg, "tv-code", "collapsed", gap=150)
    _settled(pg)
    t0 = _true(pg)
    col = sorted((v["y"], k) for k, v in t0.items() if v["x"] == 24)
    d, e = col[len(col) // 2][1], col[len(col) // 2 + 1][1]
    # D near the top of the view: the boxes above it are off screen
    _cvq(pg, "cv.view.scrollTop=Math.max(0,(cv.boxes[a].offsetTop-60)*cv.z)"
         ";cv.view.scrollLeft=0", d)
    pg.wait_for_timeout(400)
    x, y = _cvq(pg, "const r=cv.boxes[a].querySelector('.col-box-in>"
                ".col-card>.cardhead .cardtitle').getBoundingClientRect();"
                "return [r.x+8,r.y+r.height/2]", d)
    # Code On, and at once a drag of D 48px down: held, nothing settles
    pg.evaluate("()=>{const b=document.querySelector('#tv-code');for(let i="
                "0;i<3&&b.getAttribute('data-cs')!=='visible';i++) b.click()}")
    pg.mouse.move(x, y)
    pg.mouse.down()
    for i in range(1, 9):
        pg.mouse.move(x, y + 48 * i / 8)
        pg.wait_for_timeout(16)
    held = _cvq(pg, "const g=cv.g;return [g.x0,g.y0,g.nx,g.ny,!!cv.stale]")
    pg.mouse.up()
    named = _over(pg, d)
    assert held[4], "the canvas settled before the drop: nothing to test"
    assert (held[2], held[3]) == (held[0], held[1] + 48)
    _settled(pg)
    t1 = _true(pg)
    assert (t1[d]["x"], t1[d]["y"]) == (held[2], held[3])
    # named as it landed (verify6): what it lies on now it lay on then --
    # what grew above it moved round it, below it, never under it
    assert _over(pg, d) == named
    assert set(_covers(t1, d)) <= set(named)
    assert _bad(pg) == []
    # ---- Code back to Fold, and at once a run of keys on E: 3 down
    _cvq(pg, "cv.view.scrollTop=Math.max(0,(cv.boxes[a].offsetTop-60)*cv.z)"
         ";cv.boxes[a].focus({preventScroll:true})", e)
    pg.wait_for_timeout(400)
    e0 = _cvq(pg, "const it=cv.model.items.find(x=>x.id===a);"
              "return [it.box.x,it.box.y]", e)
    pg.evaluate("()=>{const b=document.querySelector('#tv-code');for(let i="
                "0;i<3&&b.getAttribute('data-cs')!=='collapsed';i++) "
                "b.click()}")
    for _ in range(3):
        pg.keyboard.press("ArrowDown")
    _settled(pg)
    t2 = _true(pg)
    assert (t2[e]["x"], t2[e]["y"]) == (e0[0], e0[1] + 24)
    assert set(_covers(t2, e)) <= set(_over(pg, e))
    assert _bad(pg) == []
    assert errs == [], errs
    ctx.close()


def test_a_narrowing_undone_moves_nothing(app):
    """Ctrl+Z of a box narrowed by its corner gives it its width back while
    it is believed as tall as it had been narrow, and the pass must not
    push the box under it down for good. A box owed a measuring moves
    nothing until it is measured: the undo puts every box back where it
    was."""
    ctx, pg, errs = _page(app, 1280, 600)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    before = _settled(pg)
    t0 = _true(pg)
    col = sorted((v["y"], k) for k, v in t0.items() if v["x"] == 24)
    a, b = col[0][1], col[1][1]
    _cvq(pg, "cv.view.scrollTop=Math.max(0,(cv.boxes[a].offsetTop+cv.boxes"
         "[a].offsetHeight)*cv.z-260);cv.view.scrollLeft=0", a)
    pg.wait_for_timeout(250)
    gx, gy = _cvq(pg, "const r=cv.boxes[a].querySelector('.col-grip')"
                  ".getBoundingClientRect();return [r.x+r.width/2,r.y+r"
                  ".height/2]", a)
    _drag(pg, gx, gy, -216, 2, steps=8)
    narrowed = _settled(pg)
    assert narrowed[b][1] > before[b][1]          # B went down out of its way
    _cvq(pg, "cv.view.focus({preventScroll:true})")
    pg.keyboard.press("Control+z")
    undone = _canvas_after(pg)
    assert undone == before
    assert _bad(pg) == [] and _overlaps(_boxes(pg)) == 0
    assert errs == [], errs
    ctx.close()


# ---- Change detection misses no box, and the box you moved stays where
# you put it. The window made taller grows a box off screen; a box drawn
# again is not what was measured; a growth measured at a drop moves what it
# moves round the drop; a box widened across a higher one stays under the
# pointer ----

def _believed(pg):
    """each placed box's height as the canvas believes it (None: sized by
    hand, as tall as its h)"""
    return _cvq(pg, "const o={};cv.model.items.forEach(i=>{if(i.box) o[i.id]"
                "=i.box.h?null:cv.hts[i.id]});return o")


@pytest.mark.parametrize("w,h0,h1", [(1366, 520, 657), (1280, 500, 600)])
def test_a_window_made_taller_is_measured_off_screen_too(app, w, h0, h1):
    """verify6: an output is capped at 62% of the window's height
    (core.css), so on a laptop a box with a long one is as tall as the
    window says. Made taller -- devtools or a download bar closed, F11 --
    a box off screen grew 614 to 699px unseen (it skips its rendering, and
    nothing in the page changed) and covered the next, for good. The
    window another size owes every box a measuring."""
    ctx, pg, errs = _page(app, w, h0)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    pg.evaluate(_ARRANGE, _COL)
    _settled(pg)
    t0 = _true(pg)
    assert _bad(pg) == []
    pg.set_viewport_size({"width": w, "height": h1})
    pg.wait_for_timeout(400)
    _settled(pg)
    t1 = _true(pg)
    grew = [k for k in t0 if t1[k]["h"] > t0[k]["h"]]
    assert grew, "no box is sized by the window here: nothing to test"
    assert _bad(pg) == [] and _overlaps(_boxes(pg)) == 0
    bel = _believed(pg)
    assert {k: bel[k] for k in grew} == {k: t1[k]["h"] for k in grew}
    # ...and back: nothing comes up (the gap stays), nothing covers
    pg.set_viewport_size({"width": w, "height": h0})
    pg.wait_for_timeout(400)
    _settled(pg)
    assert _bad(pg) == []
    assert errs == [], errs
    ctx.close()


@pytest.mark.parametrize("how", ["earlier", "remove", "tabs"])
def test_a_box_changed_since_it_was_drawn_is_measured_when_drawn_again(
        app, how):
    """verify6: Code On, Hide code on one box, Arrange, and scrolled away
    -- then anything that draws the collection again (Earlier on another
    box, Remove and Undo) drew it with its code open, 524px, believed
    166, off screen, over two boxes; and so did the notebook's tab and
    back, which applies the Filters to the canvas again. A box anything
    changed in after it was drawn is owed a measuring when it is drawn
    again, and what the Filters change in a canvas drawn before is a
    change like any other."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    _filter_to(pg, "tv-code", "visible", gap=150)
    _settled(pg)
    a = _cvq(pg, "return cv.model.items.map(i=>i.id).find(i=>!!cv.boxes[i]"
             ".querySelector('.codetoggle[aria-expanded=\"true\"]'))")
    assert a
    _in_view(pg, a)
    h_open = _true(pg)[a]["h"]
    _cvq(pg, "cv.boxes[a].querySelector('.codetoggle').click()", a)
    _settled(pg)
    assert _true(pg)[a]["h"] < h_open - 100
    pg.evaluate(_ARRANGE, _COL)
    _settled(pg)
    # far from A, then the collection drawn again
    far = _cvq(pg, "let f=null;cv.model.items.forEach(i=>{if(i.box&&(!f||i"
               ".box.y>f.box.y)) f=i});cv.view.scrollTop=Math.max(0,f.box.y*"
               "cv.z-200);return f.id")
    pg.wait_for_timeout(500)
    assert not _cvq(pg, "const r=cv.boxes[a].getBoundingClientRect(),v=cv"
                    ".view.getBoundingClientRect();return r.bottom>v.top&&r"
                    ".top<v.bottom", a)
    if how == "earlier":
        assert _bar(pg, far, "Earlier")
    elif how == "remove":
        assert _bar(pg, far, "Remove")
        pg.wait_for_timeout(300)
        _click(pg, "^Undo$")
    else:
        nm = pg.evaluate("SemCollect.names()")[0]
        pg.locator("[role=tab]").filter(
            has_text="example_climate").first.click()
        pg.wait_for_timeout(600)
        pg.evaluate("n=>SemCollect.open(n)", nm)
    pg.wait_for_timeout(300)
    _settled(pg)
    t = _true(pg)
    # (drawn again, a box off screen is 300px of placeholder until it is
    # drawn: what it really is, is what decides)
    assert _bad(pg) == []
    assert _believed(pg)[a] == t[a]["h"]
    assert errs == [], errs
    ctx.close()


@pytest.mark.parametrize("w,h,delay", [(1366, 657, 0), (1280, 600, 200)])
def test_a_drop_just_after_a_growth_stays_and_names_nothing(app, w, h, delay):
    """verify6: Code at Fold, Fit all, Show code on a box high in the left
    column, and at once a box dropped into EMPTY space just below the foot
    of that column: the growth, measured at the release, pushed the
    column's last box under the dropped one -- and the drop named it, so
    it stayed there. The drop is where you put it and names what it lay
    on as it landed (nothing); what the growth pushes goes below it."""
    ctx, pg, errs = _page(app, w, h)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    _filter_to(pg, "tv-code", "collapsed", gap=150)
    _settled(pg)
    t0 = _true(pg)
    # the first column with a folded box above its last one, and a box of
    # another column to drop at its foot
    xs = sorted({v["x"] for v in t0.values()})
    cols = {cx: sorted((v["y"], k) for k, v in t0.items() if v["x"] == cx)
            for cx in xs}
    tx, g = next((cx, k) for cx in xs for _, k in cols[cx][:-1] if _cvq(
        pg, "const b=cv.boxes[a].querySelector('.codetoggle');return !!(b&&"
        "b.getAttribute('aria-expanded')!=='true')", k))
    x_ = cols[tx][-1][1]
    d = next(cols[cx][1][1] for cx in xs if cx != tx and len(cols[cx]) > 1)
    ty = (t0[x_]["y"] + t0[x_]["h"] + 40 + 7) // 8 * 8
    _click(pg, "^Fit all$")
    pg.wait_for_timeout(800)
    x, y, bx, by_, z = _cvq(
        pg, "const it=cv.model.items.find(x=>x.id===a);const r=cv.boxes[a]"
        ".querySelector('.col-box-in>.col-card>.cardhead .cardtitle')"
        ".getBoundingClientRect();return [r.x+6,r.y+r.height/2,it.box.x,"
        "it.box.y,cv.z]", d)
    gp = _cvq(pg, "const r=cv.boxes[a].querySelector('.codetoggle')"
              ".getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]",
              g)
    pg.mouse.click(gp[0], gp[1])
    if delay:
        pg.wait_for_timeout(delay)
    _drag(pg, x, y, (tx - bx) * z, (ty - by_) * z, steps=10)
    _settled(pg)
    t1 = _true(pg)
    assert t1[g]["h"] > t0[g]["h"]                     # it grew
    assert (t1[d]["x"], t1[d]["y"]) == (tx, ty)        # where you put it
    assert _over(pg, d) == []                          # it lay on nothing
    # the column's last box: above it still, or pushed below it
    assert (t1[x_]["y"] + t1[x_]["h"] <= t1[d]["y"]
            or t1[x_]["y"] >= t1[d]["y"] + t1[d]["h"] + 24)
    assert _bad(pg) == []
    assert errs == [], errs
    ctx.close()


@pytest.mark.parametrize("by", ["corner", "keys"])
def test_a_box_widened_across_a_higher_one_stays_where_it_is(app, by):
    """verify6: the second box of the left column, widened 200px into the
    next column, where the top box starts higher, went 240px down from
    under the pointer -- and 24 boxes with it; four Ctrl+Shift+Right did
    the same. Widened, it stays where it is: the box it reaches goes below
    it, and nothing is named."""
    ctx, pg, errs = _page(app)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    _settled(pg)
    t0 = _true(pg)
    col0 = sorted((v["y"], k) for k, v in t0.items() if v["x"] == 24)
    col1 = sorted((v["y"], k) for k, v in t0.items() if v["x"] == 512)
    a = c = None
    for _, k in col0[1:6]:
        for _, j in col1:
            if t0[j]["y"] < t0[k]["y"] < t0[j]["y"] + t0[j]["h"]:
                a, c = k, j
                break
        if a:
            break
    assert a, "no box starts inside a higher one beside it: nothing to test"
    _cvq(pg, "const g=cv.boxes[a];cv.view.scrollTop=Math.max(0,(g.offsetTop"
         "+g.offsetHeight)*cv.z-300);cv.view.scrollLeft=0", a)
    pg.wait_for_timeout(300)
    if by == "corner":
        gx, gy = _cvq(pg, "const r=cv.boxes[a].querySelector('.col-grip')"
                      ".getBoundingClientRect();return [r.x+r.width/2,r.y+r"
                      ".height/2]", a)
        _drag(pg, gx, gy, 200, 1, steps=8)
    else:
        _cvq(pg, "cv.boxes[a].focus({preventScroll:true})", a)
        for _ in range(4):
            pg.keyboard.press("Control+Shift+ArrowRight")
    after = _settled(pg)
    t1 = _true(pg)
    assert t1[a]["w"] > t0[a]["w"]
    assert after[a] == (t0[a]["x"], t0[a]["y"])        # it stays put
    assert t1[a]["x"] + t1[a]["w"] > t1[c]["x"]       # it reaches across
    assert after[c][1] >= t1[a]["y"] + t1[a]["h"] + 24
    assert _over(pg, a) == [] and _over(pg, c) == []
    assert _bad(pg) == [] and _overlaps(_boxes(pg)) == 0
    assert errs == [], errs
    ctx.close()


@pytest.mark.parametrize("w,h", [(1366, 657), (1280, 600), (1920, 1080)])
def test_the_heads_count_is_whole_or_not_drawn(app, w, h):
    """With the outline and without, the count is drawn whole or not at all,
    never a digit or two of it, and what it is from, when the count fits, is
    cut by an ellipsis, not the count"""
    ctx, pg, errs = _page(app, w, h)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    for outline in (False, True, False):
        pg.evaluate("o=>document.body.classList.toggle('tocshow',o)",
                    outline)
        pg.wait_for_timeout(400)
        got = pg.evaluate(
            "s=>{const u=document.querySelector(s+' .col-head .tracetab-sub')"
            ",r=u.getBoundingClientRect(),n=u.querySelector('.col-n')"
            ".getBoundingClientRect();return {text:u.textContent,"
            "whole:n.top>=r.top-0.5&&n.bottom<=r.bottom+0.5&&n.right<=r.right"
            "+0.5,gone:n.top>=r.bottom-0.5,w:r.width}}", _COL)
        assert got["text"].split(" from ")[0].endswith(" items"), got
        assert got["whole"] or got["gone"], (outline, got)
    assert errs == [], errs
    ctx.close()


def test_the_heads_row_unfolds_when_the_window_grows_back(app):
    """Narrowed, the canvas head's row folds controls into More; widened
    back they come out again. The row, as wide as its controls, must not
    take its room from its own folded width."""
    ctx, pg, errs = _page(app, 1366, 657)
    _collection(pg)
    _click(pg, "^Canvas$")
    _placed(pg)
    _at_100(pg)
    row = ("s=>{const t=document.querySelector(s+' .col-tools');return {"
           "fold:t.querySelectorAll('.ct-fold').length,more:!!t.querySelector("
           "'.ct-more:not([hidden])'),over:t.scrollWidth-t.clientWidth}}")
    wide = pg.evaluate(row, _COL)
    for w in (760, 1366, 1024, 1366):
        pg.set_viewport_size({"width": w, "height": 657})
        pg.wait_for_timeout(700)
        got = pg.evaluate(row, _COL)
        assert got["over"] <= 0, (w, got)
        if w == 760:
            assert got["fold"] > wide["fold"] and got["more"], got
        if w == 1366:
            assert got == wide, (got, wide)
    assert errs == [], errs
    ctx.close()
