"""Link lines and the link graph, driven in Chromium against the real app
server.

Link lines are coloured by link type and carry a direction arrow. The
link graph opens a pop-up. A snipping tool cuts links, and clicking a
link line adjusts its type.

Also two text-box behaviours: one click on a selected text box types in
it, and a bullet made in a box of sample text makes the sample text real,
with a pop-up about it.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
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


#: slide 1: a caption two objects match -- the shape in size and text
#: style, slide 2's words in fill -- and a box of sample text
SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "text", "x": 5, "y": 5, "w": 30, "text": "Caption one",
         "size": 4, "lid": "lA"},
        {"k": "rect", "x": 62, "y": 8, "w": 30, "h": 12,
         "lnk": [{"of": "lA", "k": "size"}, {"of": "lA", "k": "text"}]},
        {"k": "text", "x": 8, "y": 55, "w": 50, "ph": 1,
         "text": "Body text"}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "text", "x": 6, "y": 70, "w": 40, "text": "Slide two",
         "lnk": [{"of": "lA", "k": "fill"}]}]}]

#: two objects in a linked set
LOOSE = {"components": {"c1": {"name": "Linked objects", "loose": 1,
                               "links": ["size"], "w": 30, "h": 12,
                               "items": [{"k": "text", "props": {},
                                          "rel": {"x": 0, "y": 0, "w": 1,
                                                  "h": 1}}]}},
         "slides": [{"layout": "blank", "sid": "s0", "annots": [
             {"k": "text", "x": 5, "y": 5, "w": 30, "text": "First",
              "cmp": "c1", "ci": 0, "cinst": "i1"},
             {"k": "rect", "x": 50, "y": 5, "w": 30, "h": 12,
              "cmp": "c1", "ci": 0, "cinst": "i2"}]}]}


def _serve(browser, tmp_path, deck):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([dict(name="talk", **deck)]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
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
    pg.wait_for_selector(".annot-layer .an-item")
    pg.wait_for_timeout(500)
    return {"pg": pg, "tmp": tmp_path, "errs": errs, "ctx": ctx, "srv": srv}


def _close(app):
    try:
        assert app["errs"] == [], app["errs"]
    finally:
        app["ctx"].close()
        app["srv"].shutdown()
        app["srv"].server_close()


@pytest.fixture
def app(browser, tmp_path):
    a = _serve(browser, tmp_path, {"slides": SLIDES})
    try:
        yield a
    finally:
        _close(a)


def _xy(pg, i):
    return pg.evaluate(
        "(i=>{const e=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]');const r=e.getBoundingClientRect();"
        "return [r.x+Math.min(14,r.width/2),r.y+Math.min(10,r.height/2)]})",
        i)


def _item(pg, i, shift=False):
    xy = _xy(pg, i)
    if shift:
        pg.keyboard.down("Shift")
    pg.mouse.click(*xy)
    if shift:
        pg.keyboard.up("Shift")
    pg.wait_for_timeout(450)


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


LINES = ("[...document.querySelectorAll('.annot-layer .an-lnk .lnk-ln')]"
         ".map(g=>[g.querySelector('.lnk-col').getAttribute('stroke'),"
         "g.querySelectorAll('.lnk-tri').length])")
LIT = ("[...document.querySelectorAll('.annot-layer "
       ".an-lnktarget,.annot-layer .an-lnkfollow')]"
       ".map(e=>e.dataset.idx).sort()")


def _line_mid(pg, n):
    return pg.evaluate(
        "(n=>{const h=document.querySelectorAll('.annot-layer .an-lnk "
        ".lnk-hit')[n].getBoundingClientRect();return [h.x+h.width/2,"
        "h.y+h.height/2]})", n)


def _link_row(pg, sel):
    """Link lines, Snip links and the Link graph are rows of Link's
    caret."""
    pg.click("#fmt-cmp-link-caret")
    pg.wait_for_timeout(300)
    pg.click(sel)


def _lines_on(pg):
    """Lines are on until turned off, so this only selects."""
    _item(pg, 1)
    _tab(pg, "object")
    assert pg.evaluate("document.getElementById('fmt-lnk-lines')"
                       ".getAttribute('aria-pressed')") == "true"


def test_link_lines_are_one_line_for_the_selected_object(app):
    """A link line is one line, with a triangle for direction, for the
    selected object only. It may highlight both objects."""
    pg = app["pg"]
    _item(pg, 1)
    _tab(pg, "object")
    # the label under the shape is a count
    assert pg.evaluate("document.querySelector('.annot-layer .an-cmpchip')"
                       ".innerText.trim()") == "Linked to one object"
    # on until this browser turns them off: nothing pressed yet
    assert pg.evaluate("localStorage.getItem('jv-link-lines')") is None
    assert pg.evaluate("document.getElementById('fmt-lnk-lines')"
                       ".getAttribute('aria-pressed')") == "true"
    # one line, however many types join them, a triangle in it, both lit
    assert pg.evaluate(LINES) == [["#e8860c", 1]]
    assert pg.evaluate(LIT) == ["0", "1"]
    # off, and the choice is remembered for the next visit
    _link_row(pg, "#fmt-lnk-lines")
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.getElementById('fmt-lnk-lines')"
                       ".getAttribute('aria-pressed')") == "false"
    assert pg.evaluate("document.querySelector('.annot-layer .an-lnk')") \
        is None
    assert pg.evaluate(LIT) == []
    assert pg.evaluate("localStorage.getItem('jv-link-lines')") == "0"
    _link_row(pg, "#fmt-lnk-lines")
    pg.wait_for_timeout(400)
    assert pg.evaluate(LINES) == [["#e8860c", 1]]
    assert pg.evaluate("localStorage.getItem('jv-link-lines')") == "1"
    # nothing selected, no lines
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate(LINES) == []
    assert pg.evaluate(LIT) == []
    # the caption has two: the shape, and a short label for slide 2
    _item(pg, 0)
    assert pg.evaluate("[...document.querySelectorAll('.annot-layer "
                       ".an-item.sel')].map(e=>e.dataset.idx)") == ["0"]
    assert pg.evaluate("document.querySelector('.annot-layer .an-cmpchip')"
                       ".innerText.trim()") == "2 objects linked"
    assert len(pg.evaluate(LINES)) == 2
    assert pg.evaluate("document.querySelector('.annot-layer .an-lnkstub')"
                       ".textContent") == "Slide 2"


def test_colour_only_names_direction_and_the_pills_name_properties(app):
    pg = app["pg"]
    _item(pg, 1)
    _tab(pg, "object")
    pills = pg.evaluate(
        "[...document.querySelectorAll('.an-linkpill')]"
        ".map(p=>p.textContent)")
    assert pills == ["Text", "Size"]
    # the colour-only view: lines off (they start on), colours on
    _link_row(pg, "#fmt-lnk-lines")
    pg.wait_for_timeout(300)
    _link_row(pg, "#fmt-lnk-colours")
    pg.wait_for_timeout(350)
    assert pg.evaluate("document.querySelector('svg.an-lnk')") is None
    roles = pg.evaluate("(()=>{const L=document.querySelector('.annot-layer');"
                        "return {target:[...L.querySelectorAll('.an-lnktarget')]"
                        ".map(e=>e.dataset.idx),follow:[...L.querySelectorAll("
                        "'.an-lnkfollow')].map(e=>e.dataset.idx),cols:["
                        "getComputedStyle(L.querySelector('.an-lnktarget'))"
                        ".outlineColor,getComputedStyle(L.querySelector("
                        "'.an-lnkfollow')).outlineColor]}})()")
    assert roles["target"] == ["0"] and roles["follow"] == ["1"]
    assert roles["cols"][0] != roles["cols"][1]
    assert pg.evaluate("localStorage.getItem('jv-link-colours')") == "1"


def test_click_a_line_to_change_its_type_or_reverse_it(app):
    pg = app["pg"]
    _lines_on(pg)
    pg.mouse.click(*_line_mid(pg, 0))
    pg.wait_for_timeout(400)
    rows = pg.evaluate("[...document.querySelectorAll('#lnk-menu .cmp-chk')]"
                       ".map(e=>[e.innerText.trim(),e.classList.contains"
                       "('on')])")
    # grouped: the order is the pane's own
    assert {"Content", "All text settings", "Rotation",
            "Width", "Height", "Animation", "Left edges", "Centres",
            "Right edges", "Top edges", "Bottom edges"} <= {r[0] for r in rows}
    # a link saved as Size is Width and Height now
    assert [r[0] for r in rows if r[1]] == ["All text settings", "Width", "Height"]
    assert pg.evaluate("document.querySelector('#lnk-menu .cmp-pop-h')"
                       ".textContent").endswith(" is linked to “Caption one”")
    # a type more
    pg.evaluate("[...document.querySelectorAll('#lnk-menu .cmp-chk')]"
                ".find(b=>b.innerText.trim()==='Rotation').click()")
    pg.wait_for_timeout(400)
    assert len(pg.evaluate(LINES)) == 1
    # and the other way round
    pg.evaluate("[...document.querySelectorAll('#lnk-menu .vw-opt')]"
                ".find(b=>b.innerText.trim()==='Reverse direction').click()")
    pg.wait_for_timeout(500)
    assert "is now linked to" in _toast(pg)
    s0 = _saved(app)[0]
    lid = s0[1]["lid"]
    assert sorted(x["k"] for x in s0[0]["lnk"]) == ["h", "text", "turn", "w"]
    assert all(x["of"] == lid for x in s0[0]["lnk"])
    assert "lnk" not in s0[1]


def test_snip_cuts_the_lines_you_drag_across(app):
    pg = app["pg"]
    _lines_on(pg)
    _link_row(pg, "#fmt-lnk-snip")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.getElementById('fmt-lnk-snip')"
                       ".getAttribute('aria-pressed')") == "true"
    x, y = _line_mid(pg, 0)
    pg.mouse.move(x - 4, y - 40)
    pg.mouse.down()
    pg.mouse.move(x, y, steps=4)
    pg.mouse.move(x + 4, y + 40, steps=4)
    pg.mouse.up()
    pg.wait_for_timeout(500)
    assert _toast(pg) == "Snipped 3 links"
    assert len(pg.evaluate(LINES)) == 0
    # nothing on the slide moved
    assert pg.evaluate("document.querySelector('.annot-layer .an-item"
                       "[data-idx=\"1\"]').style.left") == "62%"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.getElementById('fmt-lnk-snip')"
                       ".getAttribute('aria-pressed')") == "false"
    s0 = _saved(app)[0]
    assert "lnk" not in s0[1]


def test_the_link_graph_shows_the_objects_and_goes_to_one(app):
    pg = app["pg"]
    _item(pg, 0)
    _tab(pg, "object")
    _link_row(pg, "#fmt-lnk-graph")
    pg.wait_for_timeout(500)
    nodes = pg.evaluate("[...document.querySelectorAll('#lnk-graph "
                        ".lnk-g-node')].map(e=>e.innerText.replace(/\\n/g,"
                        "' | '))")
    assert nodes[0] == "Slide 1, selected | Text — Caption one", nodes
    assert len(nodes) == 3, nodes
    assert sorted(n.split(" | ")[0] for n in nodes[1:]) == [
        "Slide 1", "Slide 2"], nodes
    assert "Slide 2 | Text — Slide two" in nodes, nodes
    # four links: text style, width and height to the shape, fill to slide 2
    assert pg.evaluate("document.querySelectorAll('#lnk-graph .lnk-ln')"
                       ".length") == 4
    legend = pg.evaluate("document.querySelector('#lnk-graph "
                         ".lnk-g-legend').innerText")
    for word in ("Text style", "Fill and border", "Width", "Height"):
        assert word in legend, legend
    # a click on slide 2's words goes there, with them selected
    pg.evaluate("[...document.querySelectorAll('#lnk-graph .lnk-g-node')]"
                ".find(e=>e.innerText.includes('Slide two')).click()")
    pg.wait_for_timeout(600)
    assert pg.evaluate("document.getElementById('lnk-graph')") is None
    assert pg.evaluate("document.querySelector('.annot-layer .an-item.sel')"
                       ".innerText.trim()") == "Slide two"


def test_a_t748_linked_set_opens_as_links(browser, tmp_path):
    app = _serve(browser, tmp_path, LOOSE)
    try:
        pg = app["pg"]
        _item(pg, 1)
        assert pg.evaluate("document.querySelector('.annot-layer "
                           ".an-cmpchip').innerText.trim()") \
            == "Linked to one object"
        s0 = _saved(app)[0]
        assert "cmp" not in s0[0] and "cmp" not in s0[1]
        assert s0[1]["lnk"] == [{"of": s0[0]["lid"], "k": "w"},
                                {"of": s0[0]["lid"], "k": "h"}]
    finally:
        _close(app)


def test_one_click_on_a_selected_text_box_types_in_it(app):
    pg = app["pg"]
    _item(pg, 0)
    # the box is selected, not being typed in
    assert not pg.evaluate("document.activeElement&&document.activeElement"
                           ".isContentEditable")
    _item(pg, 0)
    assert pg.evaluate("!!document.activeElement&&document.activeElement"
                       ".isContentEditable&&!!document.activeElement.closest"
                       "('.an-item[data-idx=\"0\"]')")
    pg.keyboard.type("Z")
    pg.wait_for_timeout(200)
    assert "Z" in pg.evaluate("document.activeElement.innerText")


def test_a_bullet_in_sample_text_keeps_the_sample_text_out(app):
    pg = app["pg"]
    pg.mouse.dblclick(*_xy(pg, 2))
    pg.wait_for_timeout(400)
    ed = "document.querySelector('.annot-layer .an-item[data-idx=\"2\"] .an-tx')"
    assert pg.evaluate(ed + ".isContentEditable")
    pg.keyboard.type("- ")
    # past the pause that commits what was typed
    pg.wait_for_timeout(1300)
    assert "Body text" not in pg.evaluate(ed + ".innerText")
    assert pg.evaluate(ed + ".querySelector('[data-list]')") is not None
    # no pop-up says a bullet was made
    assert "Bullet list" not in _toast(pg)
    # what is typed is full strength from the first letter
    pg.keyboard.type("hello")
    pg.wait_for_timeout(200)
    assert pg.evaluate("getComputedStyle(" + ed + ").opacity") == "1"
    s0 = _saved(app)[0]
    box = s0[2]
    assert "ph" not in box and "Body text" not in json.dumps(box), box
    assert "hello" in json.dumps(box)
