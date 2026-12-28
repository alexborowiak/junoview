"""The Object tab by what gets used, in Chromium against the real app server.

Covers a line's options on the row with the line in view, moving a line, a
readable Object info, a colour menu that reads, and Font staying open. Object
history and Object info come first.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer

import pytest

from decks_browser_helpers import menu_rows
from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import PNG, browser  # noqa: F401

LNK = [{"of": "L1", "k": "text"}, {"of": "L1", "k": "size"}]
SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        # h: what a link carrying Size leaves on a box that grows with its
        # text, far taller than the box is drawn
        {"k": "text", "x": 30, "y": 8, "w": 22, "h": 30, "size": 3,
         "lid": "L1", "text": "Leader"},
        {"k": "text", "x": 30, "y": 40, "w": 22, "size": 3, "lnk": LNK,
         "text": "Follower"},
        {"k": "image", "x": 66, "y": 10, "w": 26, "h": 26, "src": PNG},
        {"k": "arrow", "x1": 8, "y1": 70, "x2": 24, "y2": 54},
        {"k": "text", "x": 4, "y": 8, "w": 20, "size": 3, "style": "h1",
         "text": "Plain heading"}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "text", "x": 10, "y": 10, "w": 30, "size": 3, "lnk": LNK,
         "text": "Elsewhere"}]}]


@pytest.fixture
def pg(browser, tmp_path):  # noqa: F811
    decks = as_presentations([{"name": "talk", "slides": SLIDES}])
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": decks, "open": [], "recent": []}),
        encoding="utf-8")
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
    page = ctx.new_page()
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(url, wait_until="load")
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    page.evaluate("SemApp.deckChoose('talk')")
    page.wait_for_selector(".annot-layer .an-text")
    page.wait_for_timeout(500)
    try:
        yield page
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _click(pg, i):
    xy = pg.evaluate(
        "(i=>{const e=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]');const r=e.getBoundingClientRect();"
        "return [r.x+Math.min(14,r.width/2),r.y+Math.min(10,r.height/2)]})",
        i)
    pg.mouse.click(*xy)
    pg.wait_for_timeout(350)


def _arrow_xy(pg):
    return pg.evaluate("(()=>{const r=document.querySelector("
                       "'.annot-layer .an-arrow-hit').getBoundingClientRect()"
                       ";return [r.x+r.width/2,r.y+r.height/2]})()")


def _arrow(pg):
    pg.mouse.click(*_arrow_xy(pg))
    pg.wait_for_timeout(400)


def _tab(pg, name):
    pg.evaluate(f"document.querySelector('.rbn-tab[data-tab={name}]')"
                ".click()")
    pg.wait_for_timeout(300)


def _shown(pg, cid):
    return pg.evaluate(
        f"(e=>!!e&&e.getClientRects().length>0)"
        f"(document.getElementById('{cid}'))")


def _left(pg, cid):
    return pg.evaluate(f"document.getElementById('{cid}')"
                       ".getBoundingClientRect().left")


def _d(pg):
    return pg.evaluate("document.querySelector('.annot-layer .an-arrow-hit')"
                       ".getAttribute('d')")


def test_the_object_tab_leads_with_info_then_match_and_link(pg):
    _click(pg, 2)
    _tab(pg, "object")
    assert not _shown(pg, "fmt-hist")
    assert _left(pg, "fmt-info") < _left(pg, "fmt-match") \
        < _left(pg, "fmt-cmp-link") \
        < _left(pg, "rb-w") \
        < _left(pg, "fmt-align-btn")
    assert _shown(pg, "fmt-cmp-add")
    # nothing of the picture's own treatment is left here
    for cid in ("fmt-crop", "fmt-pic", "fmt-zoomcall", "fmt-linkzoom"):
        assert not _shown(pg, cid), cid
    assert _shown(pg, "fmt-caption") and _shown(pg, "fmt-alt")
    _tab(pg, "style")
    for cid in ("fmt-crop", "fmt-pic", "fmt-zoomcall", "fmt-linkzoom"):
        assert _shown(pg, cid), cid


def test_the_caption_group_is_called_what_is_selected(pg):
    said = {}
    for i, name in ((2, "picture"), (1, "words")):
        _click(pg, i)
        _tab(pg, "object")
        said[name] = pg.evaluate(
            "[...document.querySelectorAll('.rbn-picture .rbn-lab')]"
            ".map(e=>e.textContent)")
    assert said == {"picture": ["Picture"], "words": ["Captions"]}


def test_compact_style_keeps_recent_colours(pg):
    _click(pg, 4)
    _tab(pg, "style")
    pg.evaluate("document.querySelector('.deck').classList.add('erc3')")
    visible = pg.evaluate("[...document.querySelectorAll("
                          "'#fmt-txquick,#fmt-bgquick')].map(h=>"
                          "[...h.querySelectorAll('.qk-sw')].filter(b=>"
                          "b.getClientRects().length).length)")
    assert visible == [4, 4]


def test_object_context_menu_has_all_four_stacking_moves(pg):
    _click(pg, 2)
    xy = pg.evaluate("(()=>{const r=document.querySelector("
                     "'.annot-layer .an-item[data-idx=\"2\"]')"
                     ".getBoundingClientRect();return [r.x+12,r.y+12]})()")
    pg.mouse.click(*xy, button="right")
    pg.wait_for_selector("#canvas-menu")
    # behind Arrange, in one list that fits the window
    rows = menu_rows(pg)
    at = rows.index("Arrange")
    assert {"Bring to front", "Bring forward", "Send backward",
            "Send to back"} <= set(rows[at + 1:]), rows
    size = pg.evaluate("(()=>{const r=document.getElementById('canvas-menu')"
                       ".getBoundingClientRect();return [r.width,r.height]})()")
    assert size[0] < 400 and size[1] < 780


def test_link_picks_the_other_object_after_it_is_pressed(pg):
    # with nothing selected the Object tab is not in the strip: it has no
    # button waiting for a selection
    shown = ("(t=>!!t&&t.getClientRects().length>0)(document.querySelector("
             "'.rbn-tab[data-tab=object]'))")
    assert not pg.evaluate(shown)
    assert not _shown(pg, "fmt-cmp-link")
    # one object selected: Link waits for the other one
    _click(pg, 2)
    assert pg.evaluate(shown)
    _tab(pg, "object")
    assert _shown(pg, "fmt-cmp-link")
    pg.click("#fmt-cmp-link")
    assert pg.get_attribute("#fmt-cmp-link", "aria-pressed") == "true"
    _click(pg, 4)
    assert pg.get_attribute("#fmt-cmp-link", "aria-pressed") == "false"
    assert pg.evaluate("document.getElementById('cmp-link-menu')") is None
    picked = pg.evaluate("[...document.querySelectorAll('.annot-layer "
                         ".an-item.sel')].map(e=>+e.dataset.idx).sort()")
    assert picked == [2, 4]
    widths = pg.evaluate("[2,4].map(i=>document.querySelector('.annot-layer "
                         ".an-item[data-idx=\"'+i+'\"]').getBoundingClientRect()"
                         ".width)")
    assert abs(widths[0] - widths[1]) < .5


def test_the_angle_has_two_buttons_you_can_hit(pg):
    _click(pg, 2)
    _tab(pg, "object")
    assert not pg.evaluate("/Rotate/.test(document.getElementById('fmt-rot')"
                           ".textContent)")
    assert "Flip" in pg.inner_text("#fmt-rot")
    box = pg.evaluate("(()=>{const r=document.getElementById('rb-rot-up')"
                      ".getBoundingClientRect();return [r.width,r.height]})()")
    assert box[0] >= 24 and box[1] >= 24
    pg.click("#rb-rot-up")
    pg.wait_for_timeout(200)
    assert pg.input_value("#rb-rot") == "1"
    pg.keyboard.down("Shift")
    pg.click("#rb-rot-up")
    pg.keyboard.up("Shift")
    pg.wait_for_timeout(200)
    assert pg.input_value("#rb-rot") == "16"
    pg.click("#rb-rot-dn")
    pg.wait_for_timeout(200)
    assert pg.input_value("#rb-rot") == "15"
    assert "rotate(15deg)" in pg.evaluate(
        "document.querySelector('.annot-layer .an-item[data-idx=\"2\"]')"
        ".style.transform")


def test_a_line_s_options_are_on_the_row_and_preview_in_view(pg):
    _arrow(pg)
    _tab(pg, "style")
    for cid in ("fmt-style", "fmt-sw", "fmt-tail", "fmt-head", "fmt-hsz",
                "fmt-bend", "fmt-bendpts"):
        assert _shown(pg, cid), cid
    for door, menu in (("fmt-style", "fmt-style-menu"),
                       ("fmt-sw", "fmt-sw-menu"),
                       ("fmt-tail", "fmt-tail-menu"),
                       ("fmt-head", "fmt-head-menu"),
                       ("fmt-hsz", "fmt-hsz-menu"),
                       ("fmt-bend", "fmt-bend-menu")):
        pg.click("#" + door)
        pg.wait_for_timeout(250)
        h = pg.evaluate(f"document.getElementById('{menu}')"
                        ".getBoundingClientRect().height")
        assert 0 < h < 220, (menu, h)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(150)
    # pointing at a head tries it on the line; leaving puts it back
    end = ("document.getElementById(document.querySelector('.annot-layer "
           ".an-arrow-line').getAttribute('marker-end').slice(5,-1))"
           ".innerHTML")
    before = pg.evaluate(end)
    pg.click("#fmt-head")
    pg.wait_for_timeout(250)
    pg.hover("#fmt-head-menu .sh-opt[data-opt-key='e:diamond']")
    pg.wait_for_timeout(300)
    assert pg.evaluate(end) != before
    pg.mouse.move(900, 700)
    pg.wait_for_timeout(300)
    assert pg.evaluate(end) == before


def test_the_weight_steps_by_half_a_point_on_big_buttons(pg):
    _arrow(pg)
    _tab(pg, "style")
    pg.click("#fmt-sw")
    pg.wait_for_timeout(250)
    pg.fill("#fmt-sw-pt", "4")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    if not _shown(pg, "fmt-sw-pt"):
        pg.click("#fmt-sw")
        pg.wait_for_timeout(250)
    plus = "#fmt-sw-menu .sw-step:last-of-type"
    assert pg.evaluate(f"document.querySelector('{plus}')"
                       ".getBoundingClientRect().width") >= 28
    pg.click(plus)
    pg.wait_for_timeout(250)
    assert pg.input_value("#fmt-sw-pt") == "4.5"
    pg.click(plus)
    pg.wait_for_timeout(250)
    assert pg.input_value("#fmt-sw-pt") == "5"
    pg.click("#fmt-sw-menu .sw-step:first-of-type")
    pg.wait_for_timeout(250)
    assert pg.input_value("#fmt-sw-pt") == "4.5"
    assert pg.get_attribute("#fmt-sw-pt", "title") is None


def test_dragging_a_line_moves_it_and_bending_is_asked_for(pg):
    _arrow(pg)
    assert not pg.evaluate("!!document.querySelector('.annot-layer "
                           ".an-addpt,.annot-layer .an-mid')")
    x, y = _arrow_xy(pg)
    before = _d(pg)
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x + 60, y + 40, steps=4)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    after = _d(pg)
    assert after != before
    assert after.count("L") == before.count("L")      # no corner was added
    # Bend line shows the points; the same press hides them
    _tab(pg, "style")
    pg.click("#fmt-bendpts")
    pg.wait_for_timeout(300)
    assert pg.get_attribute("#fmt-bendpts", "aria-pressed") == "true"
    assert pg.evaluate("document.querySelectorAll('.annot-layer .an-addpt')"
                       ".length") == 1
    pg.click("#fmt-bendpts")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.querySelectorAll('.annot-layer .an-addpt')"
                       ".length") == 0
    # ...and a double-click on the line does the same
    pg.mouse.dblclick(*_arrow_xy(pg))
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.querySelectorAll('.annot-layer .an-addpt')"
                       ".length") == 1


def test_a_guide_is_not_the_colour_of_a_new_arrow(pg):
    assert pg.evaluate("""(()=>{const e=document.createElement('div');
      e.className='snapline snap-v';
      document.querySelector('.annot-layer').appendChild(e);
      const c=getComputedStyle(e).borderLeftColor;e.remove();return c})()"""
                       ) == "rgb(230, 43, 255)"


def test_a_line_s_door_lines_up_with_its_colours(pg):
    _arrow(pg)
    _tab(pg, "style")
    a, b = pg.evaluate("""['fmt-txcolwrap','fmt-txquick'].map(i=>{
      const r=document.getElementById(i).getBoundingClientRect();
      return [Math.round(r.left),Math.round(r.right),Math.round(r.top)]})""")
    assert a[0] == b[0] and abs(a[1] - b[1]) <= 6  # one visual column
    assert b[2] > a[2]                      # the door over its colours


TARGETS = ("[...document.querySelectorAll('#fmt-txcol-menu .sw-target')]"
           ".filter(e=>e.getClientRects().length).map(e=>e.textContent)")


def test_the_colour_menu_reads_and_highlight_is_for_words(pg):
    _arrow(pg)
    _tab(pg, "style")
    pg.click("#fmt-txcol-btn")
    pg.wait_for_timeout(300)
    labs = pg.evaluate("[...document.querySelectorAll('#fmt-txcol-menu "
                       ".fmt-lab,#fmt-txcol-menu .cp-head')].filter(e=>"
                       "e.getClientRects().length).map(e=>e.textContent)")
    assert labs[-3:] == ["Theme colours", "Standard colours",
                         "Any other colour"]
    # a colour menu's target is picked at its top, and a line has no text to
    # highlight: one target is no choice, so no tab row, and the heading
    # names what it colours
    assert pg.evaluate(TARGETS) == []
    assert pg.evaluate("document.getElementById('fmt-txcol-head')"
                       ".textContent") == "Line colour"
    tops = pg.evaluate("[...new Set([...document.querySelectorAll("
                       "'#fmt-txcol-menu .sw-tokrow .sw')].map(s=>"
                       "Math.round(s.getBoundingClientRect().top)))]")
    assert len(tops) == 1                   # no orphan on a second line
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    _click(pg, 0)
    _tab(pg, "style")
    pg.click("#fmt-txcol-btn")
    pg.wait_for_timeout(300)
    assert pg.evaluate(TARGETS) == ["Text", "Highlight"]


def test_object_info_says_it_plainly(pg):
    _click(pg, 0)
    _tab(pg, "object")
    assert pg.evaluate("document.querySelector('.annot-layer .an-cmpchip')"
                       ".innerText.trim()") == "2 objects linked"
    pg.click("#fmt-info")
    pg.wait_for_timeout(300)
    text = pg.inner_text("#obj-info")
    assert "Leader" in text and "2 objects linked" in text
    for gone in ("Matches", "Matched by", "Locked", "Animation", "Kind"):
        assert gone not in text, gone
    assert "Slide 1" in text and "Slide 2" in text
    # the lines are on until turned off, so the button hides them
    assert pg.evaluate("document.querySelectorAll('.annot-layer .lnk-tri')"
                       ".length") == 2
    assert pg.evaluate("document.querySelector('.annot-layer .an-lnkstub')"
                       ".textContent") == "Slide 2"
    assert pg.inner_text("#obj-info .oi-lines").strip() == "Hide link lines"
    pg.click("#obj-info .oi-lines")
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.querySelectorAll('.annot-layer .lnk-tri')"
                       ".length") == 0


def test_a_link_line_runs_from_edge_to_edge_of_what_is_drawn(pg):
    """A link line runs from edge to edge of what is drawn, with borders on
    both."""
    _click(pg, 1)
    assert pg.evaluate("document.querySelector('.annot-layer .an-cmpchip')"
                       ".innerText.trim()") == "Linked to one object"
    # link lines are on until turned off, so the label is not pressed
    pg.wait_for_timeout(500)
    got = pg.evaluate("""(()=>{
      const L=document.querySelector('.annot-layer'),q=L.getBoundingClientRect();
      const box=i=>{const r=L.querySelector('.an-item[data-idx="'+i+'"]')
        .getBoundingClientRect();return {t:r.top-q.top,b:r.bottom-q.top}};
      const n=document.querySelector('.an-lnk .lnk-col').getAttribute('d')
        .match(/-?[0-9.]+/g).map(Number);
      const v=document.querySelector('svg.an-lnk').viewBox.baseVal;
      return {from:box(0),to:box(1),y1:n[1]*q.height/v.height,
        y2:n[3]*q.height/v.height,
        lit:[...L.querySelectorAll('.an-lnktarget,.an-lnkfollow')]
          .map(e=>e.dataset.idx).sort(),
        out:getComputedStyle(L.querySelector('.an-item[data-idx="0"]'))
          .outlineStyle}})()""")
    # from the selected box to the box it is linked to, 5px past each
    # drawn edge: just outside the outline
    assert abs(got["y1"] - (got["to"]["t"] - 5)) < 2, got
    assert abs(got["y2"] - (got["from"]["b"] + 5)) < 2, got
    assert got["lit"] == ["0", "1"] and got["out"] == "solid"
    # the arrowhead is on the edge of what it is linked to
    tip = pg.evaluate("document.querySelector('.an-lnk .lnk-tri')"
                      ".getAttribute('d').match(/-?[0-9.]+/g).slice(0,2)"
                      ".map(Number)")
    end = pg.evaluate("document.querySelector('.an-lnk .lnk-col')"
                      ".getAttribute('d').match(/-?[0-9.]+/g).slice(2,4)"
                      ".map(Number)")
    assert abs(tip[0] - end[0]) < 1 and abs(tip[1] - end[1]) < 1


def test_a_link_to_another_slide_is_a_short_arrow_to_a_label(pg):
    """The object on slide 2 is linked to Leader on slide 1, so its arrow
    points out to the label; Leader's points in from slide 2's."""
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    _click(pg, 0)
    # link lines are on until turned off, so the label is not pressed
    pg.wait_for_timeout(500)
    box = pg.evaluate("document.querySelector('.annot-layer .an-item"
                      "[data-idx=\"0\"]').getBoundingClientRect().right")
    lab = pg.evaluate("document.querySelector('.annot-layer .an-lnkstub')"
                      ".getBoundingClientRect().left")
    assert pg.inner_text(".annot-layer .an-lnkstub") == "Slide 1"
    assert 0 < lab - box < 50                  # beside the box, not across
    q = ("(()=>{const L=document.querySelector('.annot-layer')"
         ".getBoundingClientRect(),n=[...document.querySelectorAll('.an-lnk "
         ".lnk-tri')].pop().getAttribute('d').match(/-?[0-9.]+/g)"
         ".map(Number),"
         "v=document.querySelector('svg.an-lnk').viewBox.baseVal;"
         "return L.left+n[0]*L.width/v.width})()")
    assert abs(pg.evaluate(q) - lab) < 3       # the head is at the label
    pg.evaluate("SemApp.deckGo(0)")
    pg.wait_for_timeout(400)
    _click(pg, 0)
    pg.wait_for_timeout(400)
    box = pg.evaluate("document.querySelector('.annot-layer .an-item"
                      "[data-idx=\"0\"]').getBoundingClientRect().right")
    assert abs(pg.evaluate(q) - box) < 8       # the head is at the box


def _weight(pg, i):
    return pg.evaluate(
        "(i=>parseInt(getComputedStyle(document.querySelector("
        "'.annot-layer .an-item[data-idx=\"'+i+'\"]')).fontWeight))", i)


def _box(pg, i):
    return pg.evaluate(
        "(i=>{const e=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]'),r=e.getBoundingClientRect();"
        "return {x:r.x,y:r.y,w:r.width,h:r.height}})", i)


def test_a_change_to_either_end_of_a_link_reaches_the_other(pg):
    """A change to either end of a link reaches the other, and the arrow is
    about the central link."""
    assert _weight(pg, 0) < 600
    _click(pg, 1)                                # the object that follows
    pg.evaluate("document.getElementById('fmt-bold').click()")
    pg.wait_for_timeout(400)
    assert _weight(pg, 1) >= 600
    assert _weight(pg, 0) >= 600                 # what it is linked to
    pg.evaluate("SemApp.deckGo(1)")              # and on, to slide 2
    pg.wait_for_selector(".annot-layer .an-text")
    pg.wait_for_timeout(400)
    assert _weight(pg, 0) >= 600
    pg.evaluate("SemApp.deckGo(0)")
    pg.wait_for_timeout(400)
    # the arrow has not turned round: its head is still on Leader
    _click(pg, 1)
    # link lines are on until turned off, so the label is not pressed
    pg.wait_for_timeout(500)
    tip = pg.evaluate(
        "(()=>{const L=document.querySelector('.annot-layer')"
        ".getBoundingClientRect(),n=document.querySelector('.an-lnk "
        ".lnk-tri').getAttribute('d').match(/-?[0-9.]+/g).map(Number),"
        "v=document.querySelector('svg.an-lnk').viewBox.baseVal;"
        "return L.top+n[1]*L.height/v.height})()")
    lead = _box(pg, 0)
    assert abs(tip - (lead["y"] + lead["h"])) < 9
    # one undo takes the whole change back, on both ends
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert _weight(pg, 1) < 600 and _weight(pg, 0) < 600


def test_the_label_under_an_object_does_not_hide_the_arrowhead(pg):
    # Leader selected: the arrow from Follower comes up to its bottom edge,
    # where the label "2 objects linked" sits. At this width the label reaches
    # past the middle of the box
    pg.set_viewport_size({"width": 1320, "height": 760})
    pg.wait_for_timeout(600)
    _click(pg, 0)
    # link lines are on until turned off, so the label is not pressed
    pg.wait_for_timeout(500)
    got = pg.evaluate(
        "(()=>{const L=document.querySelector('.annot-layer')"
        ".getBoundingClientRect(),n=document.querySelector('.an-lnk "
        ".lnk-tri').getAttribute('d').match(/-?[0-9.]+/g).map(Number),"
        "v=document.querySelector('svg.an-lnk').viewBox.baseVal,"
        "c=document.querySelector('.annot-layer .an-cmpchip')"
        ".getBoundingClientRect();"
        "return {x:L.left+n[0]*L.width/v.width,l:c.left,r:c.right,"
        "tip:L.top+n[1]*L.height/v.height,chip:c.bottom}})()")
    assert got["l"] <= got["x"] <= got["r"]    # the line comes at the label
    assert got["tip"] >= got["chip"]           # and the point stops below it


def test_typing_in_a_linked_text_box_is_not_interrupted(pg):
    _click(pg, 1)
    _click(pg, 1)                                # a second click types
    pg.keyboard.press("End")
    pg.keyboard.type("abc", delay=60)
    pg.wait_for_timeout(300)
    pg.keyboard.type("def", delay=60)
    pg.wait_for_timeout(300)
    pg.mouse.click(5, 500)
    pg.wait_for_timeout(500)
    assert "abcdef" in pg.evaluate(
        "document.querySelector('.annot-layer .an-item[data-idx=\"1\"]')"
        ".innerText")


def test_the_link_pop_up_has_width_height_x_and_y(pg):
    """The link pop-up has width, height, x position and y position."""
    _click(pg, 2)                                # the picture, at x 66
    xy = pg.evaluate(
        "(()=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"4\"]').getBoundingClientRect();"
        "return [r.x+8,r.y+8]})()")
    pg.keyboard.down("Shift")
    pg.mouse.click(*xy)
    pg.keyboard.up("Shift")
    pg.wait_for_timeout(350)
    _tab(pg, "object")
    pg.click("#fmt-cmp-link")
    pg.wait_for_timeout(400)
    rows = pg.evaluate(
        "[...document.querySelectorAll('#cmp-link-menu .cmp-chk')].map(e=>"
        "[e.innerText.trim(),e.classList.contains('on'),"
        "e.getBoundingClientRect().top])")
    names = [r[0] for r in rows]
    # the order is the pop-up's own
    assert {"Content", "Fill and border", "Object opacity", "Shadow",
            "Rotation", "Width", "Height", "Animation", "Left edges",
            "Centres", "Right edges", "Top edges",
            "Bottom edges"} <= set(names)
    # the two position groups still read as parallel columns
    at = {r[0]: r[2] for r in rows}
    assert at["Left edges"] == at["Top edges"]
    # the default is the two sizes
    assert [r[0] for r in rows if r[1]] == ["Width", "Height"]
    # Y position alone: to the heading, selected last
    for word in ("Width", "Height", "Top edges"):
        pg.evaluate("(w=>[...document.querySelectorAll('#cmp-link-menu "
                    ".cmp-chk')].find(b=>b.innerText.trim()===w).click())",
                    word)
    pic0 = _box(pg, 2)
    head = _box(pg, 4)
    pg.click("#cmp-link-menu .cmp-go")
    pg.wait_for_timeout(500)
    pic = _box(pg, 2)
    assert abs(pic["y"] - head["y"]) < 2         # it took the heading's top
    assert abs(pic["x"] - pic0["x"]) < 1         # and nothing else
    assert abs(pic["w"] - pic0["w"]) < 1 and abs(pic["h"] - pic0["h"]) < 1
    # the picture moved down: the heading's Y follows it, its X does not
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    _click(pg, 2)
    for _ in range(5):
        pg.keyboard.press("ArrowDown")
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(500)
    pic1, head1 = _box(pg, 2), _box(pg, 4)
    assert pic1["y"] > pic["y"] + 2 and abs(head1["y"] - pic1["y"]) < 2
    assert pic1["x"] < pic["x"]
    assert abs(head1["x"] - head["x"]) < 1


def test_a_line_s_menu_ticks_the_four_two_to_a_row(pg):
    _click(pg, 0)
    # link lines are on until turned off, so the label is not pressed
    pg.wait_for_timeout(500)
    mid = pg.evaluate(
        "(()=>{const L=document.querySelector('.annot-layer')"
        ".getBoundingClientRect(),h=document.querySelector('.an-lnk "
        ".lnk-hit').getAttribute('d').match(/-?[0-9.]+/g).map(Number),"
        "v=document.querySelector('svg.an-lnk').viewBox.baseVal;"
        "return [L.left+(h[0]+h[2])/2*L.width/v.width,"
        "L.top+(h[1]+h[3])/2*L.height/v.height]})()")
    pg.mouse.click(*mid)
    pg.wait_for_timeout(400)
    rows = pg.evaluate(
        "[...document.querySelectorAll('#lnk-menu .cmp-chk')].map(e=>"
        "[e.innerText.trim(),e.classList.contains('on'),"
        "e.getBoundingClientRect().top])")
    assert [r[0] for r in rows if r[1]] == ["All text settings", "Width", "Height"]
    at = {r[0]: r[2] for r in rows}
    assert at["Left edges"] == at["Top edges"]
    assert pg.evaluate("document.querySelector('#lnk-menu .cmp-pop-h')"
                       ".textContent") == "“Follower” is linked to “Leader”"
    box = pg.evaluate("(()=>{const r=document.getElementById('lnk-menu')"
                      ".getBoundingClientRect();return r.bottom})()")
    assert box <= pg.evaluate("innerHeight")


def test_the_link_button_is_in_view_on_a_small_window(pg):
    pg.set_viewport_size({"width": 1366, "height": 600})
    pg.wait_for_timeout(600)
    _click(pg, 0)
    pg.keyboard.down("Shift")
    _click(pg, 4)
    pg.keyboard.up("Shift")
    _tab(pg, "object")
    pg.click("#fmt-cmp-link")
    pg.wait_for_timeout(400)
    r = pg.evaluate("(()=>{const r=document.querySelector('#cmp-link-menu "
                    ".cmp-go').getBoundingClientRect();return [r.top,r.bottom,"
                    "innerHeight]})()")
    # the types scroll above it since they have icons and groups
    assert r[0] > 0 and r[1] <= r[2], r


def test_font_stays_open_on_a_1300px_window(pg):
    _click(pg, 4)
    _tab(pg, "style")
    for w in (1320, 1280, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 800})
        pg.wait_for_timeout(600)
        assert _shown(pg, "fmt-bold"), w
        if w < 1280:
            continue
        assert not pg.evaluate("[...document.querySelectorAll('#edit-tools "
                               ".rbn-grp.rbn-folded:not(.rbn-foldfirst)')]"
                               ".filter(g=>"
                               "g.getClientRects().length).length"), w
