"""Captions number by captions, the type is saved and applied from the row,
Box colour holds the border and the opacity, and Match is a split button that
never moves what it matches. Driven in Chromium against the real app server.

The caption number counts captions, not the order images were added, and does
not stop at 29. The first option in the row is the type, as a full box. Box
style has a border colour option. A second caption does not vanish, link
still works, Match does not select a range of unrelated objects, and a
caption can be removed.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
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

PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0k"
       "AAAAFklEQVR4nGP8z8DwnwEIGJkYGBgYAAAeBAIB0n1eJQAAAABJRU5ErkJggg==")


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


def _pic(x, y, cap=None):
    p = {"k": "image", "x": x, "y": y, "w": 16, "h": 16, "src": PNG}
    if cap:
        p["cap"] = cap
    return p


def _cap(x, y, words, of):
    return {"k": "text", "x": x, "y": y, "w": 22, "size": 2.4,
            "style": "caption", "capOf": of, "text": "Figure {fig}. " + words}


#: two pictures with no caption come first, then two captioned ones; the
#: captions must read 1 and 2, and the one on slide two 3
SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        _pic(4, 4), _pic(24, 4),
        _pic(4, 40, "fc"), _cap(4, 60, "First", "fc"),
        _pic(50, 40, "fd"), _cap(50, 60, "Second", "fd"),
        {"k": "text", "x": 56, "y": 4, "w": 34, "size": 4,
         "text": "Plain words here"},
        {"k": "rect", "x": 80, "y": 82, "w": 10, "h": 8}]},
    {"layout": "blank", "sid": "s1", "annots": [
        _pic(10, 30, "fe"), _cap(10, 50, "Third", "fe")]}]
POSTER = [{"layout": "blank", "sid": "p0", "annots": [
    {"k": "text", "x": 10, "y": 10, "w": 40, "size": 1.7,
     "style": "caption", "text": "Tiny caption"}]}]
GHOST = [{"layout": "blank", "sid": "g0", "annots": [
    {"k": "text", "x": 8, "y": 8, "w": 38, "h": 12,
     "style": "h1", "text": "Title", "ph": 1},
    {"k": "text", "x": 8, "y": 30, "w": 38, "h": 12,
     "style": "body", "text": ""}]}]


@pytest.fixture
def pg(browser, tmp_path):
    decks = as_presentations([{"name": "talk", "slides": SLIDES},
                              {"name": "poster", "slides": POSTER,
                               "page": "a1p"},
                              {"name": "ghost", "slides": GHOST}])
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
        "localStorage.setItem('plotline-tour-editor','1');localStorage.setItem('jv-mini-pin','1');}catch(e){}")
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


def _click(pg, i, shift=False):
    xy = pg.evaluate(
        "(i=>{const e=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]');const r=e.getBoundingClientRect();"
        "return [r.x+Math.min(14,r.width/2),r.y+Math.min(10,r.height/2)]})",
        i)
    if shift:
        pg.keyboard.down("Shift")
    pg.mouse.click(*xy)
    if shift:
        pg.keyboard.up("Shift")
    pg.wait_for_timeout(350)


def _tab(pg, name):
    pg.evaluate(f"document.querySelector('.rbn-tab[data-tab={name}]')"
                ".click()")
    pg.wait_for_timeout(300)


def _shown(pg, cid):
    return pg.evaluate(
        f"(e=>!!e&&e.getClientRects().length>0)"
        f"(document.getElementById('{cid}'))")


def _item(pg, i):
    return pg.evaluate(
        "(i=>{const e=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]');if(!e) return null;const cs="
        "getComputedStyle(e);return {txt:e.innerText.trim(),l:e.style.left,"
        "t:e.style.top,fw:cs.fontWeight,bs:cs.borderTopStyle,"
        "bc:cs.borderTopColor,op:cs.opacity}})", i)


def _go(pg, n):
    pg.evaluate(f"SemApp.deckGo({n})")
    pg.wait_for_timeout(400)


def test_captions_number_by_captions_not_by_pictures(pg):
    assert _item(pg, 3)["txt"].startswith("Figure 1. First")
    assert _item(pg, 5)["txt"].startswith("Figure 2. Second")
    _go(pg, 1)
    assert _item(pg, 1)["txt"].startswith("Figure 3. Third")


def test_a_caption_on_an_a1_poster_goes_down_to_the_smallest_step(pg):
    pg.evaluate("SemApp.deckChoose('poster')")
    pg.wait_for_function("document.querySelector('.annot-layer .an-text')"
                         "&&document.querySelector('.annot-layer .an-text')"
                         ".innerText.indexOf('Tiny')>=0")
    pg.wait_for_timeout(400)
    _click(pg, 0)
    _tab(pg, "style")
    pg.fill("#fmt-size", "8")
    pg.evaluate("document.getElementById('fmt-size')"
                ".dispatchEvent(new Event('change',{bubbles:true}))")
    pg.wait_for_timeout(200)
    # a point at a time down to 5, then a half
    for _ in range(4):
        pg.click("#fmt-smaller")
        pg.wait_for_timeout(80)
    assert float(pg.input_value("#fmt-size")) == 4.5


def test_cutting_the_whole_poster_warns_and_undo_restores_it(pg):
    pg.evaluate("SemApp.deckChoose('poster')")
    pg.wait_for_function("document.querySelector('.annot-layer .an-text')"
                         ".innerText.indexOf('Tiny')>=0")
    pg.wait_for_timeout(300)
    _click(pg, 0)
    pg.keyboard.press("Control+x")
    pg.wait_for_selector("#ask-dlg", state="visible")
    assert pg.inner_text("#ask-t") == "Cut everything from this poster?"
    assert "Tiny caption" in pg.inner_text(".annot-layer")
    pg.click("#ask-ok")
    pg.wait_for_function("!document.querySelector('.annot-layer .an-item')")
    assert pg.evaluate("!document.getElementById('dc-undo').disabled")
    pg.click("#dc-undo")
    pg.wait_for_function("document.querySelector('.annot-layer .an-text')"
                         ".innerText.indexOf('Tiny caption')>=0")
    assert "Tiny caption" in pg.inner_text(".annot-layer")

    # Removing the poster page itself crosses the same boundary. Cancel
    # proves that the warning happens before the model is changed.
    pg.click("#film-list .film-row")
    pg.keyboard.press("Delete")
    pg.wait_for_selector("#ask-dlg", state="visible")
    assert pg.inner_text("#ask-t") == "Delete this poster page?"
    pg.click("#ask-cancel")
    assert "Tiny caption" in pg.inner_text(".annot-layer")


def test_empty_text_boxes_have_an_edge_but_no_ghost_words(pg):
    pg.evaluate("SemApp.deckChoose('ghost')")
    pg.wait_for_function("document.querySelectorAll('.annot-layer .an-text')"
                         ".length===2")
    got = pg.evaluate("""() => [...document.querySelectorAll(
      '.annot-layer .an-text')].map(e=>({
        words:e.querySelector('.an-tx').innerText,
        ghost:getComputedStyle(e.querySelector('.an-tx'),'::before').content,
        outline:getComputedStyle(e).outlineStyle}))""")
    assert [x["words"] for x in got] == ["", ""]
    assert all(x["ghost"] in ("none", "normal") for x in got)
    assert all(x["outline"] == "dashed" for x in got)


def test_the_type_box_save_and_apply_to_all_captions(pg):
    _click(pg, 3)
    _tab(pg, "style")
    assert pg.inner_text("#fmt-style-tx .fmt-typename") == "Caption"
    assert " ".join(pg.inner_text("#fmt-stylesave").split()) \
        == "Save style"
    assert " ".join(pg.inner_text("#fmt-styleall").split()) \
        == "Apply style"
    pg.click("#fmt-bold")
    pg.wait_for_timeout(300)
    pg.click("#fmt-styleall-caret")
    pg.wait_for_timeout(300)
    rows = pg.evaluate("[...document.querySelectorAll('#fmt-styleall-menu "
                       "button')].map(b=>b.textContent)")
    assert rows == ["On this slide", "On some slides",
                    "In the whole presentation"]
    assert pg.evaluate("document.querySelector('#fmt-styleall-menu "
                       "button').title").startswith("The 1 other caption on")
    pg.keyboard.press("Escape")
    pg.click("#fmt-styleall")
    pg.wait_for_timeout(500)
    other = _item(pg, 5)
    assert other["fw"] == "700"
    assert (other["l"], other["t"]) == ("50%", "60%")   # never its place
    _go(pg, 1)
    assert _item(pg, 1)["fw"] == "700"


def test_colour_menus_switch_target_without_repeating_the_palette(pg):
    _click(pg, 3)
    _tab(pg, "style")
    assert "Text colour" in pg.inner_text("#fmt-txcol-btn")
    assert "Box colour" in pg.inner_text("#fmt-fillcol-btn")
    assert not _shown(pg, "fmt-opcell")
    pg.click("#fmt-txcol-btn")
    pg.wait_for_timeout(300)
    assert pg.evaluate("[...document.querySelectorAll('#fmt-txcol-menu "
                       ".sw-target')].map(b=>b.textContent)") \
        == ["Text", "Highlight"]
    assert "Text opacity" in pg.inner_text("#fmt-txcol-menu")
    pg.keyboard.press("Escape")
    pg.click("#fmt-fillcol-btn")
    pg.wait_for_timeout(300)
    assert pg.evaluate("[...document.querySelectorAll('#fmt-fillcol-menu "
                       ".sw-target')].map(b=>b.textContent)") \
        == ["Fill", "Border", "Picture or pattern"]
    assert "Text opacity" not in pg.inner_text("#fmt-fillcol-menu")
    pg.click("#fmt-fillcol-menu .sw-target:nth-child(2)")
    pg.click("#fmt-fillcol-menu .swbg[data-c='#e5484d']")
    pg.wait_for_timeout(400)
    seen = _item(pg, 3)
    assert seen["bs"] == "solid" and seen["bc"] == "rgb(229, 72, 77)"
    pg.click("#fmt-fillcol-btn")
    pg.click("#fmt-fillcol-menu .sw-target:first-child")
    pg.locator("#fmt-fillcol-menu .bx-oprow .fmt-opval").last.fill("40")
    pg.wait_for_timeout(400)
    assert abs(float(_item(pg, 3)["op"]) - 0.4) < 0.01
    pg.keyboard.press("Escape")
    _click(pg, 7)                      # a shape keeps it on the row
    _tab(pg, "style")
    assert _shown(pg, "fmt-opcell")


def test_left_centre_and_right_are_on_the_row(pg):
    _click(pg, 6)
    _tab(pg, "style")
    for cid in ("fmt-al-left", "fmt-al-center", "fmt-al-right"):
        assert _shown(pg, cid), cid
    # Justify waits in the Paragraph window
    assert not _shown(pg, "fmt-al-justify")
    assert pg.evaluate("document.getElementById('fmt-al-left')"
                       ".getAttribute('aria-pressed')") == "true"
    pg.click("#fmt-al-center")
    pg.wait_for_timeout(400)
    assert pg.evaluate("getComputedStyle(document.querySelector("
                       "'.annot-layer .an-item[data-idx=\"6\"] .an-tx'))"
                       ".textAlign") == "center"
    assert pg.evaluate("['fmt-al-left','fmt-al-center'].map(i=>document"
                       ".getElementById(i).getAttribute('aria-pressed'))"
                       ) == ["false", "true"]


def test_a_split_button_is_one_control(pg):
    _click(pg, 6)
    _tab(pg, "style")
    look = pg.evaluate(
        "(()=>{const b=getComputedStyle(document.getElementById("
        "'fmt-bullets')),c=getComputedStyle(document.getElementById("
        "'fmt-bullets-caret'));return [b.borderTopRightRadius,"
        "c.borderTopLeftRadius,c.marginLeft]})()")
    assert look == ["0px", "0px", "-1px"]


def test_match_next_object_takes_the_look_and_never_the_place(pg):
    _click(pg, 3)
    _tab(pg, "style")
    pg.click("#fmt-bold")
    pg.wait_for_timeout(300)
    _tab(pg, "object")
    assert _shown(pg, "fmt-match-caret")
    pg.click("#fmt-match")
    pg.wait_for_timeout(300)
    assert pg.get_attribute("#fmt-match", "aria-pressed") == "true"
    assert not _shown(pg, "matchbar")
    # the bar at the foot says what is being matched, and what is matched
    assert _shown(pg, "match-dock")
    said = pg.inner_text("#match-dock")
    assert ("Click the object that should take the look of "
            "“Text: Figure 1. First”") in said, said
    assert "What is matched: Text style, Fill and border" in said
    _click(pg, 5)
    seen = _item(pg, 5)
    assert seen["fw"] == "700"
    assert (seen["l"], seen["t"]) == ("50%", "60%")
    assert pg.get_attribute("#fmt-match", "aria-pressed") == "false"
    assert not _shown(pg, "match-dock")


def test_match_can_start_from_the_object_it_copies(pg):
    """Match pressed, the object it copies clicked, then the other: the
    first click is the model's own and says so, and the bar stays."""
    _click(pg, 3)
    _tab(pg, "style")
    pg.click("#fmt-bold")
    pg.wait_for_timeout(300)
    _tab(pg, "object")
    pg.click("#fmt-match")
    pg.wait_for_timeout(300)
    _click(pg, 3)
    assert _shown(pg, "match-dock")
    _click(pg, 5)
    assert _item(pg, 5)["fw"] == "700"
    assert not _shown(pg, "match-dock")


def test_paint_style_is_a_brush_then_target_gesture(pg):
    _click(pg, 3)
    _tab(pg, "style")
    pg.click("#fmt-bold")
    pg.wait_for_timeout(300)
    _tab(pg, "home")
    # Paint style, and what it says of itself with it
    assert pg.inner_text("#hm-copylook").strip() == "Paint style"
    said = ("(b=>b.title||b.getAttribute('data-tip')||'')"
            "(document.getElementById('hm-copylook'))")
    assert pg.evaluate(said) == "Copy this object’s look to another"
    pg.click("#hm-copylook")
    assert pg.get_attribute("#hm-copylook", "aria-pressed") == "true"
    assert "Click the object to change" in pg.evaluate(said)
    before = _item(pg, 5)
    _click(pg, 5)
    after = _item(pg, 5)
    assert after["fw"] == "700"
    assert (after["l"], after["t"]) == (before["l"], before["t"])
    assert pg.get_attribute("#hm-copylook", "aria-pressed") == "false"


def test_match_waits_across_a_slide_change(pg):
    _click(pg, 3)
    _tab(pg, "style")
    pg.click("#fmt-bold")
    pg.wait_for_timeout(300)
    _tab(pg, "object")
    pg.click("#fmt-match")
    pg.wait_for_timeout(300)
    _go(pg, 1)
    assert _shown(pg, "fmt-match")
    assert pg.get_attribute("#fmt-match", "aria-pressed") == "true"
    _click(pg, 1)
    assert _item(pg, 1)["fw"] == "700"
    assert pg.get_attribute("#fmt-match", "aria-pressed") == "false"


def test_link_is_there_for_one_object_and_its_lines_once_linked(pg):
    _click(pg, 6)
    _tab(pg, "object")
    # nothing in the file is linked, so there are no link lines to show
    assert _shown(pg, "fmt-cmp-link")
    assert not _shown(pg, "fmt-cmp-link-caret")
    _click(pg, 3, shift=True)
    pg.click("#fmt-cmp-link")
    pg.wait_for_timeout(300)
    pg.click("#cmp-link-menu .cmp-go")
    pg.wait_for_timeout(400)
    pg.click("#fmt-cmp-link-caret")
    pg.wait_for_timeout(300)
    assert _shown(pg, "fmt-lnk-lines") and _shown(pg, "fmt-lnk-snip")


def test_shift_click_selects_objects_not_the_words_between(pg):
    _click(pg, 6)
    _click(pg, 3, shift=True)
    assert pg.evaluate("String(window.getSelection())") == ""
    assert pg.evaluate("document.querySelectorAll('.annot-layer "
                       ".an-item.sel').length") == 2


def test_a_caption_is_removed_from_its_figure(pg):
    _click(pg, 2)
    _tab(pg, "object")
    assert "Remove caption" in pg.evaluate(
        "document.getElementById('fmt-caption').textContent")
    pg.evaluate("document.getElementById('fmt-caption').click()")
    pg.wait_for_timeout(400)
    texts = pg.evaluate("[...document.querySelectorAll('.annot-layer "
                        ".an-text')].map(e=>e.innerText)")
    assert not any("First" in t for t in texts)
    # the other caption renumbers
    assert any(t.startswith("Figure 1. Second") for t in texts)


def test_the_mini_toolbar_has_named_rows_and_a_size(pg):
    xy = pg.evaluate(
        "(()=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"6\"] .an-tx').getBoundingClientRect();"
        "return [r.x+20,r.y+r.height/2]})()")
    pg.mouse.dblclick(*xy)
    pg.wait_for_timeout(400)
    pg.evaluate(
        "(()=>{const t=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"6\"] .an-tx');const w=document.createTreeWalker(t,"
        "NodeFilter.SHOW_TEXT);const n=w.nextNode();const r="
        "document.createRange();r.setStart(n,0);r.setEnd(n,5);"
        "const s=getSelection();s.removeAllRanges();s.addRange(r);})()")
    pg.wait_for_timeout(400)
    assert _shown(pg, "mini-tb")
    # the font and size, the letters, the paragraph, then the three
    # colours, a row each (a logbook adds its paragraph styles; the word
    # styles are on the ribbon)
    rows = pg.evaluate("""()=>{const m=document.getElementById('mini-tb'),
      box=m.getBoundingClientRect();
      return [...m.querySelectorAll('.mini-row')].filter(r=>!r.hidden).map(
        r=>{const k=[...r.children].filter(e=>e.offsetWidth).map(
          e=>e.getBoundingClientRect());return {
          lab:(r.querySelector('.mini-lab')||{}).textContent||'',
          left:Math.round(k[0].left-box.left),
          right:Math.round(box.right-k[k.length-1].right),
          line:Math.max(...k.map(b=>b.top+b.height/2))
            -Math.min(...k.map(b=>b.top+b.height/2))};});}""")
    assert [r["lab"] for r in rows] \
        == ["", "", "", "Text colour", "Highlight", "Box colour"], rows
    # the bar is as wide as its widest row, each row starts at its left
    # edge and is one line
    assert min(r["right"] for r in rows) <= 10, rows
    assert len({r["left"] for r in rows}) == 1, rows
    assert max(r["line"] for r in rows) < 2, rows
    before = float(pg.input_value("#mini-tb .mini-szin"))
    pg.click("#mini-tb .mini-szb:last-of-type")
    pg.wait_for_timeout(400)
    after = float(pg.input_value("#mini-tb .mini-szin"))
    assert after > before
    sizes = pg.evaluate(
        "(()=>{const t=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"6\"] .an-tx');const sp=t.querySelector("
        "'span[style*=font-size]');return sp?[sp.textContent,"
        "parseFloat(getComputedStyle(sp).fontSize),"
        "parseFloat(getComputedStyle(t).fontSize)]:null})()")
    assert sizes and sizes[0] == "Plain" and sizes[1] > sizes[2]
