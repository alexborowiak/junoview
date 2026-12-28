"""Runnable code is an object of its own, Run is down its side, and Add a
clone clones on the first click, driven in Chromium against the real app
server.

Runnable code does not replace the code text boxes. Run is always visible,
as a button down the side, and can be turned off in a setting. The first
click on Add a clone clones. Linked objects can be unlinked, and two
different objects can be linked so that, for example, their size always
stays the same.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``. The
code is JavaScript, so no Python has to be downloaded.
"""

from __future__ import annotations

import json
import os
import threading
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState


def _need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")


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


#: slide 1: a caption, a shape, a box of coloured code and code that runs
SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "text", "x": 5, "y": 5, "w": 30, "text": "Caption one",
         "size": 4},
        {"k": "rect", "x": 62, "y": 8, "w": 20, "h": 12},
        {"k": "code", "x": 8, "y": 40, "w": 36, "lang": "javascript",
         "text": "1 + 1"},
        {"k": "code", "x": 54, "y": 55, "w": 36, "lang": "javascript",
         "run": 1, "text": "6 * 7"}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "text", "x": 6, "y": 70, "w": 40, "text": "Slide two"}]}]


@pytest.fixture
def app(browser, tmp_path):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": SLIDES}]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    # wide enough that the Reuse group stands unfolded
    ctx = browser.new_context(viewport={"width": 1920, "height": 1000})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url, wait_until="load")
    pg.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    pg.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_selector(".annot-layer .an-code")
    pg.wait_for_timeout(500)
    try:
        yield {"pg": pg, "tmp": tmp_path}
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _item(pg, i, shift=False):
    xy = pg.evaluate(
        "(i=>{const e=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]');const r=(e.querySelector('.an-code-pre')||e)"
        ".getBoundingClientRect();return [r.x+Math.min(14,r.width/2),"
        "r.y+Math.min(10,r.height/2)]})", i)
    if shift:
        pg.keyboard.down("Shift")
    pg.mouse.click(*xy)
    if shift:
        pg.keyboard.up("Shift")
    pg.wait_for_timeout(350)


def _shown(pg, cid):
    return pg.evaluate(
        f"(e=>!!e&&e.getClientRects().length>0)"
        f"(document.getElementById('{cid}'))")


def _pressed(pg, cid):
    return pg.evaluate(
        f"document.getElementById('{cid}').getAttribute('aria-pressed')")


def _tab(pg, name):
    pg.evaluate(f"document.querySelector('.rbn-tab[data-tab={name}]')"
                ".click()")
    pg.wait_for_timeout(300)


def _toast(pg):
    return pg.evaluate(
        "(document.getElementById('deck-toast')||{}).textContent||''")


def _saved(app):
    pg = app["pg"]
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(1500)
    saved = json.loads((app["tmp"] / _PROJECT_FILE).read_text("utf-8"))
    return [s.get("annots", []) for s in saved["presentations"][0]["slides"]]


SIDES = ("[...document.querySelectorAll('.annot-layer .an-code')].filter(e=>"
         "e.querySelector(':scope>.an-code-side')).map(e=>+e.dataset.idx)")


def test_a_code_box_does_not_run_and_runnable_code_does(app):
    pg = app["pg"]
    # Run is down the side of the code that runs, selected or not
    assert pg.evaluate(SIDES) == [3]
    pg.click(".annot-layer .an-item[data-idx='3'] .an-code-side")
    pg.wait_for_function(
        "(()=>{const o=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"3\"] .an-code-out');return o&&o.innerText==='42'})()",
        timeout=20000)
    # the box of coloured code: the Code tab, with nothing of running this
    # code on it. Runnable code is inserted separately. The presentation's
    # own controls (Run all, Restart, Share variables, the Run button) are
    # on the tab whatever is selected.
    _item(pg, 2)
    assert pg.evaluate("document.querySelector('.rbn-tab[aria-selected=true]')"
                       ".dataset.tab") == "code"
    for cid in ("cb-run", "cb-clear", "cb-runclick"):
        assert not _shown(pg, cid), cid
    for cid in ("cb-langwrap", "cb-fold", "cb-live",
                "cb-runall", "cb-clearall", "cb-restart", "cb-share",
                "cb-btn", "cb-themewrap"):
        assert _shown(pg, cid), cid
    for cid in ("cb-exe",):
        assert not _shown(pg, cid), cid
    # A Text code box has no route to execution.
    assert pg.evaluate(SIDES) == [3]
    pg.click("#rbn-tab-code")
    # the groups say what they hold
    labs = pg.evaluate(
        "[...document.querySelectorAll('.rbn-grp[data-tab=code]')]"
        ".filter(g=>!g.hidden).map(g=>g.querySelector('.rbn-lab')"
        ".textContent)")
    # what is always there on the left (Code cells, Style, Variables,
    # Files, Presenting) and the selected code's on the right. Collapse is
    # Selected code's, and a code box that does not run has no other. Run
    # and Run as animation are a group of their own with the code's
    # Walkthrough; for code that does not run the group holds Walkthrough
    # alone, and is called Animation.
    assert labs == ["Code cells", "Style", "Variables", "Files",
                    "Presenting", "Animation", "Selected code"], labs
    assert pg.evaluate(
        "[...document.querySelectorAll('.rbn-cb-run button')]"
        ".filter(b=>b.getClientRects().length).map(b=>b.id)") == ["cb-walk"]


def test_runnable_code_is_placed_from_the_objects_tab(app):
    pg = app["pg"]
    # JavaScript runs first, so new runnable code is JavaScript
    pg.click(".annot-layer .an-item[data-idx='3'] .an-code-side")
    pg.wait_for_function(
        "(()=>{const o=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"3\"] .an-code-out');return o&&o.innerText==='42'})()",
        timeout=20000)
    assert pg.evaluate("document.getElementById('rbn-tab-images')"
                       ".textContent.trim()") == "Insert"
    _tab(pg, "images")
    pg.click("#et-runcode")
    assert _pressed(pg, "et-runcode") == "true"
    xy = pg.evaluate(
        "(()=>{const r=document.querySelector('.annot-layer')"
        ".getBoundingClientRect();return [r.x+r.width*0.2,"
        "r.y+r.height*0.78]})()")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(500)
    assert pg.evaluate("document.activeElement.className") == "an-code-ta"
    pg.keyboard.type("2 + 3")
    pg.keyboard.press("Shift+Enter")
    pg.wait_for_function(
        "(()=>{const o=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"4\"] .an-code-out');return o&&o.innerText==='5'})()",
        timeout=20000)
    assert pg.evaluate(SIDES) == [3, 4]
    made = _saved(app)[0][4]
    assert made["k"] == "code" and made["run"] == 1
    assert made["lang"] == "javascript"   # the language that ran last


def test_the_run_button_can_be_turned_off_for_the_presentation(app):
    pg = app["pg"]
    _item(pg, 3)
    assert _pressed(pg, "cb-btn") == "true"
    pg.click("#cb-btn")
    pg.wait_for_timeout(400)
    assert pg.evaluate(SIDES) == []
    assert _pressed(pg, "cb-btn") == "false"
    # Run is still on the Code tab
    assert _shown(pg, "cb-run")
    assert _saved(app) and json.loads(
        (app["tmp"] / _PROJECT_FILE).read_text("utf-8"))[
            "presentations"][0].get("cbBtnOff") == 1


def test_add_a_clone_clones_on_the_first_click(app):
    pg = app["pg"]
    _item(pg, 0)
    _tab(pg, "object")
    assert _shown(pg, "fmt-cmp-add") and _shown(pg, "fmt-cmp-add-caret")
    assert not _shown(pg, "fmt-cmp-find")
    pg.click("#fmt-cmp-add")
    pg.wait_for_timeout(500)
    texts = ("[...document.querySelectorAll('.annot-layer .an-text')]"
             ".map(e=>e.innerText.trim())")
    assert pg.evaluate(texts) == ["Caption one", "Caption one"]
    assert "Clone added" in _toast(pg)
    # the caret: what the clones share first, then where the clone goes
    pg.click("#fmt-cmp-add-caret")
    pg.wait_for_timeout(300)
    rows = pg.evaluate("[...document.querySelectorAll('#cmp-add-menu "
                       ".hd-lab,#cmp-add-menu .vw-opt')].map(e=>e.textContent"
                       ".trim())")
    # the bundles are quick picks above the full link grid, left of the
    # places a copy can go
    assert rows.index("what stays linked") < rows.index("add a clone") \
        < rows.index("On every slide")
    assert pg.evaluate("[...document.querySelectorAll('#cmp-add-menu "
                       ".cmp-quick-b')].map(e=>e.innerText.trim())[0]"
                       ) == "Same look"
    assert pg.evaluate("document.querySelectorAll('#cmp-add-menu "
                       ".cmp-add-grid .cmp-chk').length") > 5
    assert rows[rows.index("add a clone") + 1] == "On this slide, beside it"
    pg.evaluate("[...document.querySelectorAll('#cmp-add-menu .vw-opt')]"
                ".find(b=>b.innerText.trim()==='On every slide')"
                ".click()")
    pg.wait_for_timeout(500)
    assert "Clone added to 1 slide" in _toast(pg)
    # ...and the button now does that
    pg.click("#fmt-cmp-add")
    pg.wait_for_timeout(400)
    assert _toast(pg) == "Every slide has a clone already"
    # the Clones pane's Copies tab says where each one is; the label
    # under the selected copy opens the pane
    assert not _shown(pg, "fmt-cmp-find")
    pg.click(".annot-layer .an-cmpchip")
    pg.wait_for_timeout(300)
    pg.click(".linkpane-tab[data-linktab=copies]")
    pg.wait_for_timeout(300)
    rows = pg.evaluate("[...document.querySelectorAll('#linkpane-body "
                       ".lp-copy')].map(e=>e.innerText.trim())")
    assert rows[0] == "Slide 1, source", rows
    assert any(r.startswith("Slide 2") for r in rows), rows
    assert pg.evaluate("document.querySelectorAll('#linkpane-body "
                       ".lp-copy.on').length") == 1
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    # Unlink lets the selected one go; the others stay a set
    _item(pg, 0)
    _tab(pg, "object")
    pg.click("#fmt-cmp-unlink")
    pg.wait_for_timeout(400)
    assert not _shown(pg, "fmt-cmp-find")
    s0, s1 = _saved(app)
    assert "cmp" not in s0[0]
    assert s0[4].get("cmp") and s0[4]["cmp"] == s1[1].get("cmp")


def test_two_different_objects_linked_by_size(app):
    pg = app["pg"]
    _item(pg, 1)
    _item(pg, 0, shift=True)
    _tab(pg, "object")
    assert _shown(pg, "fmt-cmp-link")
    # Link opens a pop-up with every option: what to match, and which
    # object to match to (the caption, selected last, by default). Every
    # type is offered.
    pg.click("#fmt-cmp-link")
    pg.wait_for_timeout(400)
    rows = pg.evaluate("[...document.querySelectorAll('#cmp-link-menu "
                       ".vw-opt')].map(e=>[e.innerText.trim(),"
                       "e.classList.contains('on')])")
    # the types under their groups, Position's edges last
    names = [r[0] for r in rows]
    assert names[:2] == ["Content", "Animation"], names
    assert names[names.index("Left edges"):names.index("Left edges") + 6] \
        == ["Left edges", "Centres", "Right edges", "Top edges", "Centres",
            "Bottom edges"], names
    assert [r[0] for r in rows if r[1]][:3] == [
        "Width", "Height", "Last selected\nText: Caption one"], rows
    heads = pg.evaluate("[...document.querySelectorAll('#cmp-link-menu "
                        ".hd-lab')].map(e=>e.textContent)")
    # (no heading over the two rows that open the list, nor over the
    # position's two columns, which have their own)
    assert heads == ["Match the objects", "Background and border",
                     "Size and rotation", "Match to"], heads
    pg.click("#cmp-link-menu .cmp-go")
    pg.wait_for_timeout(500)
    assert "1 object now matches “Caption one”: Width, Height" in _toast(pg)
    # each kept its own content: the caption still says its words
    assert pg.evaluate("document.querySelector('.annot-layer .an-text')"
                       ".innerText.trim()") == "Caption one"
    w = pg.evaluate(
        "[0,1].map(i=>document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').style.width)")
    assert w == ["30%", "30%"], w
    # selected alone, each says it is linked
    pg.keyboard.press("Escape")
    _item(pg, 1)
    assert pg.evaluate("document.querySelector('.annot-layer .an-cmpchip')"
                       ".innerText.trim()") == "Linked to one object"
    _item(pg, 0)
    assert pg.evaluate("document.querySelector('.annot-layer .an-cmpchip')"
                       ".innerText.trim()") == "Linked to one object"
    # resize the caption: the shape takes its width
    _tab(pg, "object")
    pg.click("#rb-w")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("300")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    w = pg.evaluate(
        "[0,1].map(i=>document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').style.width)")
    assert w[0] == w[1] != "30%", w
    # the shape kept its own spot
    assert pg.evaluate("document.querySelector('.annot-layer .an-item"
                       "[data-idx=\"1\"]').style.left") == "62%"
    # unlinking takes the link away from both ends
    pg.click("#fmt-cmp-unlink")
    pg.wait_for_timeout(400)
    s0 = _saved(app)[0]
    assert "lnk" not in s0[1] and "lid" not in s0[0]


def test_an_object_already_linked_can_be_linked_again(app):
    # an object can be linked to even when another object is already linked
    # to something
    pg = app["pg"]
    _item(pg, 1)
    _item(pg, 0, shift=True)
    _tab(pg, "object")
    pg.click("#fmt-cmp-link")
    pg.wait_for_timeout(400)
    pg.click("#cmp-link-menu .cmp-go")
    pg.wait_for_timeout(500)
    pg.keyboard.press("Escape")
    _item(pg, 2)
    _item(pg, 0, shift=True)
    _tab(pg, "object")
    assert _shown(pg, "fmt-cmp-link")
    pg.click("#fmt-cmp-link")
    pg.wait_for_timeout(400)
    pg.click("#cmp-link-menu .cmp-go")
    pg.wait_for_timeout(500)
    assert "1 object now matches “Caption one”: Width, Height" in _toast(pg)
    pg.keyboard.press("Escape")
    _item(pg, 0)
    assert pg.evaluate("document.querySelector('.annot-layer .an-cmpchip')"
                       ".innerText.trim()") == "2 objects linked"
    s0 = _saved(app)[0]
    lid = s0[0]["lid"]
    two = [{"of": lid, "k": "w"}, {"of": lid, "k": "h"}]
    assert s0[1]["lnk"] == two and s0[2]["lnk"] == two


def test_linked_objects_can_match_the_one_selected_first(app):
    pg = app["pg"]
    _item(pg, 1)                 # the shape, 20% wide, first
    _item(pg, 0, shift=True)     # then the caption, 30% wide
    _tab(pg, "object")
    pg.click("#fmt-cmp-link")
    pg.wait_for_timeout(400)
    pg.evaluate("[...document.querySelectorAll('#cmp-link-menu .cmp-radio')]"
                ".find(b=>b.innerText.startsWith('First selected'))"
                ".click()")
    pg.click("#cmp-link-menu .cmp-go")
    pg.wait_for_timeout(500)
    w = pg.evaluate(
        "[0,1].map(i=>document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').style.width)")
    assert w == ["20%", "20%"], w
    # and the next Link pop-up remembers the choice
    pg.keyboard.press("Escape")
    _item(pg, 2)
    _item(pg, 3, shift=True)
    _tab(pg, "object")
    pg.click("#fmt-cmp-link")
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.querySelector('#cmp-link-menu .cmp-radio.on')"
                       ".innerText").startswith("First selected")


def test_object_info_has_the_path_the_links_and_history(app):
    pg = app["pg"]
    _item(pg, 0)
    _tab(pg, "object")
    pg.click("#fmt-cmp-add")
    pg.wait_for_timeout(500)
    _item(pg, 0)
    _tab(pg, "object")
    assert _shown(pg, "fmt-info")
    pg.click("#fmt-info")
    pg.wait_for_timeout(400)
    rows = pg.evaluate("[...document.querySelectorAll('#obj-info .oi-k')]"
                       ".map(k=>[k.textContent,k.nextSibling.textContent])")
    got = dict(rows)
    # the name, then what it is and where, then only what is true
    assert pg.inner_text("#obj-info .oi-sub") == "Text box, slide 1 of 2"
    assert got["Size"].endswith(" mm")
    assert "Locked" not in got and "Animation" not in got
    assert pg.inner_text("#obj-info .oi-count").endswith("1 other clone")
    # the other clone is a click away; Object history is a button
    assert pg.evaluate("document.querySelectorAll('#obj-info .oi-go')"
                       ".length") == 1
    pg.evaluate("[...document.querySelectorAll('#obj-info .oi-btns button')]"
                ".find(b=>b.innerText.trim()==='Object history').click()")
    pg.wait_for_timeout(500)
    assert _shown(pg, "objhist")


def _box(pg, sel):
    return pg.evaluate(
        f"(e=>{{const r=e.getBoundingClientRect();return [r.left,r.right,"
        f"r.top]}})(document.querySelector('{sel}'))")


@pytest.mark.parametrize("idx", [0, 1])
def test_size_and_position_line_up_with_rotate_beside_the_angle(app, idx):
    """Four columns of the ribbon's two rows, each at its natural width:
    Lock position over Lock aspect ratio (or alone, a tile), Flip, the
    angle over its two buttons, then W and H over X and Y. A text box has
    no aspect lock and no Flip, which changes nothing of it."""
    pg = app["pg"]
    _item(pg, idx)
    _tab(pg, "object")
    w, x = _box(pg, "#rb-w"), _box(pg, "#rb-x")
    h, y = _box(pg, "#rb-h"), _box(pg, "#rb-y")
    ang = _box(pg, "#fmt-geom-ang")
    lock = _box(pg, "#fmt-lock")
    assert abs(w[0] - x[0]) < 1 and abs(h[0] - y[0]) < 1, (w, x, h, y)
    assert w[2] < x[2] and h[2] < y[2]
    assert lock[1] <= ang[0] + 1, (lock, ang)     # the angle after the lock
    assert ang[1] <= w[0] + 1, (ang, w)           # then the sizes
    shape = idx == 1
    assert _shown(pg, "fmt-lockar") == _shown(pg, "fmt-rot") == shape
    if shape:
        under, rot = _box(pg, "#fmt-lockar"), _box(pg, "#fmt-rot")
        assert abs(under[0] - lock[0]) < 1 and lock[2] < under[2]
        assert under[1] <= rot[0] + 1 and rot[1] <= ang[0] + 1, (rot, ang)
    assert pg.evaluate("document.getElementById('fmt-lock')"
                       ".closest('.rbn-grp').querySelector('.rbn-lab')"
                       ".textContent") == "Size & position"


def test_add_a_clone_and_its_caret_are_one_control(app):
    pg = app["pg"]
    _item(pg, 0)
    _tab(pg, "object")
    tile, caret = _box(pg, "#fmt-cmp-add"), _box(pg, "#fmt-cmp-add-caret")
    assert -1.5 <= caret[0] - tile[1] <= 0.5, (tile, caret)
