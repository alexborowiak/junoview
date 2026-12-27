"""A picture linked in one size scales instead of growing padding, and the
Link pop-up opens on what the selected objects are linked in, driven in
Chromium against the real app server.

With only width linked, making one object bigger must also make the other
bigger, not add border padding. With two objects selected and already
linked, the Link button brings up the full menu again, showing what is
linked, so links can be added or removed.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import json
import struct
import threading
import zlib
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401


def _png(w: int, h: int) -> str:
    """A plain picture w by h: the suite's PNG is square, and the bug is
    about pictures of different shapes."""
    raw = b"".join(b"\x00" + b"\xc0\x40\x40" * w for _ in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data)))

    head = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return "data:image/png;base64," + base64.b64encode(
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head)
        + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")).decode()


WIDE, SQUARE = _png(200, 100), _png(100, 100)
#: a 16:9 page: 40 by 35.56 is 2:1 on it, 20 by 35.56 is square
TWO = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 8, "y": 6, "w": 40, "h": 35.56, "src": WIDE},
    {"k": "image", "x": 52, "y": 6, "w": 20, "h": 35.56, "src": SQUARE},
    {"k": "image", "x": 76, "y": 6, "w": 10, "h": 17.78, "src": SQUARE}]}]


@pytest.fixture
def open_deck(browser, tmp_path):  # noqa: F811
    made: list = []

    def go(slides, seen=None, cdn=None, more=None):
        decks = as_presentations([{"name": "talk", "slides": slides,
                                   **(more or {})}])
        (tmp_path / _PROJECT_FILE).write_text(json.dumps(
            {"presentations": decks, "open": [], "recent": []}),
            encoding="utf-8")
        st = _AppState(tmp_path)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
        ctx = browser.new_context(viewport={"width": 1320, "height": 800})
        ctx.add_init_script(
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');localStorage.setItem('jv-mini-pin','1');"
            f"localStorage.setItem('jv-clone-last',{json.dumps(seen or '')!r})"
            ";}catch(e){}")
        ctx.route("https://cdn.jsdelivr.net/**",
                  cdn or (lambda rt: rt.fulfill(status=404, body="")))
        page = ctx.new_page()
        errs: list = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        made.append((ctx, srv, errs))
        page.goto(url, wait_until="load")
        page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
        page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
        page.evaluate("SemApp.deckChoose('talk')")
        page.wait_for_selector(".annot-layer .an-image")
        page.wait_for_timeout(600)
        return page

    yield go
    for ctx, srv, errs in made:
        ctx.close()
        srv.shutdown()
        srv.server_close()
        assert errs == [], errs


def _click(pg, i, shift=False):
    xy = pg.evaluate(
        "(i=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", i)
    if shift:
        pg.keyboard.down("Shift")
    pg.mouse.click(*xy)
    if shift:
        pg.keyboard.up("Shift")
    pg.wait_for_timeout(350)


def _blank(pg):
    xy = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer')"
                     ".getBoundingClientRect();"
                     "return [r.x+r.width*.9,r.y+r.height*.9]})()")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(350)


def _select(pg, *idxs):
    """A fresh selection, in the order given, on the Object tab."""
    _blank(pg)
    for n, i in enumerate(idxs):
        _click(pg, i, shift=n > 0)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=object]').click()")
    pg.wait_for_timeout(300)


def _pop(pg):
    pg.click("#fmt-cmp-link")
    pg.wait_for_timeout(400)


def _tick(pg, *words):
    for w in words:
        pg.evaluate("(w=>[...document.querySelectorAll('#cmp-link-menu "
                    ".cmp-chk')].find(b=>b.innerText.split('\\n')[0].trim()"
                    "===w).click())", w)
    pg.wait_for_timeout(100)


def _go(pg):
    pg.click("#cmp-link-menu .cmp-go")
    pg.wait_for_timeout(600)


def _link(pg, words, last, first):
    """Link two objects in exactly these words, matched to `last`."""
    _select(pg, first, last)
    _pop(pg)
    on = _ticks(pg)
    _tick(pg, *[w for w in on if w not in words],
          *[w for w in words if w not in on])
    _go(pg)


def _ticks(pg):
    return pg.evaluate("[...document.querySelectorAll('#cmp-link-menu "
                       ".cmp-chk.on')].map(e=>e.innerText.split('\\n')[0]"
                       ".trim())")


def _box(pg, i):
    return pg.evaluate(
        "(i=>{const e=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]'),r=e.getBoundingClientRect(),"
        "L=document.querySelector('.annot-layer').getBoundingClientRect();"
        "return {x:(r.x-L.x)/L.width*100,y:(r.y-L.y)/L.height*100,"
        "w:r.width/L.width*100,h:r.height/L.height*100,"
        "px:r.width,py:r.height}})", i)


def _padded(pg, i):
    """How far the box is from the shape of the picture in it, as a share
    of the box: 0 is a box that hugs the picture."""
    return pg.evaluate(
        "(i=>{const e=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]'),r=e.getBoundingClientRect(),"
        "m=e.querySelector('.an-imgel');"
        "return Math.abs(r.width/r.height/(m.naturalWidth/m.naturalHeight)-1)"
        "})", i)


def _drag_corner(pg, by_x, by_y):
    xy = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer "
                     ".an-item.sel .an-rs-se').getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.move(*xy)
    pg.mouse.down()
    pg.mouse.move(xy[0] + by_x / 2, xy[1] + by_y / 2, steps=4)
    pg.mouse.move(xy[0] + by_x, xy[1] + by_y, steps=4)
    pg.mouse.up()
    pg.wait_for_timeout(600)


def test_linking_width_alone_scales_the_picture_with_no_padding(open_deck):
    pg = open_deck(TWO)
    was = _box(pg, 1)
    # the square one is selected first, the wide one last: square takes 40
    _link(pg, ["Width"], last=0, first=1)
    big, sq = _box(pg, 0), _box(pg, 1)
    assert abs(sq["w"] - big["w"]) < .3
    assert _padded(pg, 1) < .015 and _padded(pg, 0) < .015
    assert sq["h"] > was["h"] * 1.9              # the picture got bigger
    assert abs(sq["x"] - was["x"]) < .2          # from its top left corner
    assert abs(sq["y"] - was["y"]) < .2


def test_linking_height_alone_scales_the_width(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 8, "y": 6, "w": 40, "h": 35.56, "src": WIDE},
        {"k": "image", "x": 52, "y": 6, "w": 30, "h": 53.33, "src": SQUARE}]}])
    _link(pg, ["Height"], last=1, first=0)
    a, b = _box(pg, 0), _box(pg, 1)
    assert abs(a["h"] - b["h"]) < .3
    assert _padded(pg, 0) < .015 and _padded(pg, 1) < .015
    assert a["w"] > 55


def test_making_one_bigger_makes_the_other_bigger_either_way(open_deck):
    """Making one bigger makes the other bigger, by a drag on either end,
    and one undo takes both back."""
    pg = open_deck(TWO)
    _link(pg, ["Width"], last=1, first=0)
    b0 = _box(pg, 1)
    _select(pg, 1)
    _drag_corner(pg, 120, 120)
    one, two = _box(pg, 1), _box(pg, 0)
    assert one["px"] > b0["px"] + 60
    assert abs(one["w"] - two["w"]) < .3
    assert _padded(pg, 0) < .015 and _padded(pg, 1) < .015
    # the other end of the arrow
    _select(pg, 0)
    _drag_corner(pg, -80, -40)
    one2, two2 = _box(pg, 1), _box(pg, 0)
    assert two2["px"] < two["px"] - 30
    assert abs(one2["w"] - two2["w"]) < .3
    assert _padded(pg, 0) < .015 and _padded(pg, 1) < .015
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(600)
    assert abs(_box(pg, 1)["w"] - one["w"]) < .3
    assert abs(_box(pg, 0)["w"] - two["w"]) < .3


def test_padding_an_old_link_left_goes_at_the_next_change(open_deck):
    """A box that took a width and kept its height, as in older decks. The
    picture stays where it was drawn."""
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 8, "y": 6, "w": 40, "h": 35.56, "src": WIDE,
         "lid": "L1"},
        {"k": "image", "x": 52, "y": 6, "w": 40, "h": 35.56, "src": SQUARE,
         "lnk": [{"of": "L1", "k": "w"}]}]}])
    assert _padded(pg, 1) > .5
    # the picture is drawn 20 wide, in the middle of the 40
    left = 52 + 10
    _select(pg, 0)
    _drag_corner(pg, 40, 20)
    a, b = _box(pg, 0), _box(pg, 1)
    assert abs(a["w"] - b["w"]) < .3
    assert _padded(pg, 1) < .015
    assert abs(b["x"] - left) < .3


def test_a_tied_caption_stays_under_the_picture(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 8, "y": 6, "w": 40, "h": 35.56, "src": WIDE},
        {"k": "image", "x": 52, "y": 6, "w": 20, "h": 35.56, "src": SQUARE,
         "cap": "c1"},
        {"k": "text", "x": 52, "y": 44, "w": 20, "size": 2, "capOf": "c1",
         "text": "The caption"}]}])
    _link(pg, ["Width"], last=0, first=1)
    pic, cap = _box(pg, 1), _box(pg, 2)
    assert abs(pic["w"] - 40) < .3
    assert abs(cap["w"] - pic["w"]) < .3         # its width, as a drag does
    assert cap["y"] >= pic["y"] + pic["h"] - .3  # and the words not covered


def test_a_picture_on_another_slide_keeps_the_shape_of_its_box(open_deck):
    pg = open_deck([
        {"layout": "blank", "sid": "s0", "annots": [
            {"k": "image", "x": 8, "y": 6, "w": 40, "h": 35.56, "src": WIDE,
             "lid": "L1"}]},
        {"layout": "blank", "sid": "s1", "annots": [
            {"k": "image", "x": 8, "y": 6, "w": 20, "h": 35.56, "src": SQUARE,
             "lnk": [{"of": "L1", "k": "w"}]}]}])
    _select(pg, 0)
    _drag_corner(pg, 80, 40)
    w = _box(pg, 0)["w"]
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_selector(".annot-layer .an-image")
    pg.wait_for_timeout(500)
    assert abs(_box(pg, 0)["w"] - w) < .3
    assert _padded(pg, 0) < .015


def test_link_opens_on_what_the_objects_are_linked_in(open_deck):
    """Link opens the full menu, showing what was linked and allowing links
    to be added or removed, not what was chosen last."""
    pg = open_deck(TWO)
    _link(pg, ["Width"], last=0, first=1)
    # the choice to remember is something else entirely
    pg.evaluate("localStorage.setItem('jv-clone-last',JSON.stringify("
                "{link:['text','fill'],from:'last'}))")
    _select(pg, 0, 1)
    _pop(pg)
    assert pg.evaluate("document.querySelector('#cmp-link-menu .cmp-pop-h')"
                       ".textContent") == "2 objects linked"
    assert _ticks(pg) == ["Width"]
    btn = "document.querySelector('#cmp-link-menu .cmp-go')"
    assert pg.evaluate(btn + ".innerText").strip() == "Update links"
    assert pg.evaluate(btn + ".disabled")        # nothing to update yet
    _tick(pg, "Height")
    assert not pg.evaluate(btn + ".disabled")
    _tick(pg, "Height")                          # back as it was
    assert pg.evaluate(btn + ".disabled")
    _tick(pg, "Height", "Width")                 # Height in, Width out
    _go(pg)
    assert "Link removed: Width" in pg.evaluate("document.body.innerText")
    _pop(pg)
    assert _ticks(pg) == ["Height"]
    # untick the last one: the button says so, and it goes
    _tick(pg, "Height")
    assert pg.evaluate(btn + ".innerText").strip() == "Remove links"
    assert not pg.evaluate(btn + ".disabled")
    b0, b1 = _box(pg, 0), _box(pg, 1)
    _go(pg)
    assert abs(_box(pg, 0)["w"] - b0["w"]) < .3  # each keeps its size
    assert abs(_box(pg, 1)["w"] - b1["w"]) < .3
    _pop(pg)
    assert pg.evaluate("document.querySelector('#cmp-link-menu .cmp-pop-h')"
                       ".textContent") == "Link 2 objects"
    # nothing linked, the remembered choice is back, and was not overwritten
    assert _ticks(pg) == ["Text style", "Fill and border"]
    assert pg.evaluate(btn + ".innerText").strip() == "Link"


def test_a_link_removed_here_comes_back_with_one_undo(open_deck):
    pg = open_deck(TWO)
    _link(pg, ["Width"], last=0, first=1)
    w1 = _box(pg, 1)["w"]
    _select(pg, 0, 1)
    _pop(pg)
    _tick(pg, "Width")
    _go(pg)
    _blank(pg)
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    _select(pg, 0, 1)
    _pop(pg)
    assert _ticks(pg) == ["Width"]
    assert abs(_box(pg, 1)["w"] - w1) < .3


def test_some_of_three_says_some_and_a_click_links_them_all(open_deck):
    pg = open_deck(TWO)
    _link(pg, ["Width"], last=0, first=1)
    # Width makes picture 1 cover picture 2, so select the whole slide
    # instead of pretending a physical click can pass through it.
    _blank(pg)
    pg.keyboard.press("Control+a")
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=object]').click()")
    pg.wait_for_timeout(300)
    _pop(pg)
    row = ("[...document.querySelectorAll('#cmp-link-menu .cmp-chk')].find("
           "b=>b.innerText.split('\\n')[0].trim()==='Width')")
    assert pg.evaluate(row + ".classList.contains('part')")
    assert pg.evaluate(row + ".getAttribute('aria-checked')") == "mixed"
    assert _ticks(pg) == []
    assert pg.evaluate("document.querySelector('#cmp-link-menu .cmp-pop-h')"
                       ".textContent") == "2 objects linked"
    assert pg.evaluate("document.querySelector('#cmp-link-menu .cmp-go')"
                       ".disabled")              # left alone, nothing to do
    _tick(pg, "Width")
    assert not pg.evaluate(row + ".classList.contains('part')")
    assert _ticks(pg) == ["Width"]
    _go(pg)
    want = _box(pg, 0)["w"]
    assert abs(_box(pg, 1)["w"] - want) < .3
    assert abs(_box(pg, 2)["w"] - want) < .3
    _select(pg, 0, 1, 2)
    _pop(pg)
    assert _ticks(pg) == ["Width"]
    assert pg.evaluate("document.querySelector('#cmp-link-menu .cmp-pop-h')"
                       ".textContent") == "3 objects linked"


def test_match_to_opens_on_the_object_the_others_matched(open_deck):
    pg = open_deck(TWO)
    # picture 0 is what 1 was matched to
    _link(pg, ["Width"], last=0, first=1)
    wide = _box(pg, 0)["w"]

    def radio():
        return pg.evaluate("[...document.querySelectorAll('#cmp-link-menu "
                           ".cmp-radio.on')].map(e=>e.innerText.split('\\n')[0]"
                           ".trim())")

    # selected the other way round, Match to still says picture 0
    _select(pg, 0, 1)
    _pop(pg)
    assert radio() == ["First selected"]
    btn = "document.querySelector('#cmp-link-menu .cmp-go')"
    assert pg.evaluate(btn + ".disabled")
    # changing it is a change: picture 1 is what is matched from now on
    pg.evaluate("[...document.querySelectorAll('#cmp-link-menu .cmp-radio')]"
                ".find(b=>b.innerText.includes('Last selected')).click()")
    assert not pg.evaluate(btn + ".disabled")
    # the two are one size, so give picture 1 a size of its own first
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    _select(pg, 1)
    _drag_corner(pg, 60, 60)
    both = _box(pg, 1)["w"]
    assert abs(_box(pg, 0)["w"] - both) < .3 and both > wide
    _select(pg, 0, 1)
    _pop(pg)
    pg.evaluate("[...document.querySelectorAll('#cmp-link-menu .cmp-radio')]"
                ".find(b=>b.innerText.includes('Last selected')).click()")
    _go(pg)
    _select(pg, 1, 0)                 # now the arrow points to picture 1
    _pop(pg)
    assert radio() == ["First selected"]
    assert _ticks(pg) == ["Width"]    # and it is one link, not two


def test_the_label_and_the_lines_move_with_a_box_that_grows(open_deck):
    """When a text box grows, the "2 objects linked" label and the arrows
    move with it instead of covering the text."""
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        {"k": "text", "x": 10, "y": 6, "w": 30, "size": 3, "lid": "L1",
         "text": "Grows"},
        {"k": "image", "x": 60, "y": 60, "w": 20, "h": 35.56, "src": SQUARE,
         "lnk": [{"of": "L1", "k": "x"}]}]}])
    _select(pg, 0)
    pg.wait_for_timeout(500)    # the link lines on: on until turned off

    def where():
        return pg.evaluate(
            "(()=>{const e=document.querySelector('.annot-layer .an-item"
            "[data-idx=\"0\"]').getBoundingClientRect(),c=document."
            "querySelector('.annot-layer .an-cmpchip').getBoundingClientRect()"
            ",L=document.querySelector('.annot-layer').getBoundingClientRect()"
            ",v=document.querySelector('svg.an-lnk').viewBox.baseVal,"
            "h=document.querySelector('.an-lnk .lnk-tri').getAttribute('d')"
            ".match(/-?[0-9.]+/g).map(Number);return {foot:e.bottom,"
            "chip:c.top,tip:L.top+h[1]*L.height/v.height}})()")

    was = where()
    assert was["chip"] >= was["foot"] - 1
    _click(pg, 0)                                # a second click types
    pg.keyboard.press("End")
    pg.keyboard.type(" and on and on and on and on and on and on and on and "
                     "on and on and on and on and on and on", delay=5)
    pg.wait_for_timeout(500)
    now = where()
    assert now["foot"] > was["foot"] + 30        # it did grow
    assert now["chip"] >= now["foot"] - 1        # the label is still under it
    assert now["tip"] >= now["foot"] - 1         # and so is the arrow's end
    assert pg.evaluate("document.activeElement.isContentEditable")
    # the words typed went in, the repaints did not take the caret
    pg.keyboard.type("XYZ", delay=20)
    pg.wait_for_timeout(300)
    assert "XYZ" in pg.evaluate("document.querySelector('.annot-layer "
                                ".an-item[data-idx=\"0\"]').innerText")


def test_one_selected_object_waits_for_the_other_one(open_deck):
    pg = open_deck(TWO)
    _link(pg, ["Width"], last=0, first=1)
    _select(pg, 0)
    _pop(pg)
    assert pg.get_attribute("#fmt-cmp-link", "aria-pressed") == "true"
    assert pg.evaluate("document.getElementById('cmp-link-menu')") is None
    _click(pg, 2)
    assert pg.get_attribute("#fmt-cmp-link", "aria-pressed") == "false"
    assert abs(_box(pg, 0)["w"] - _box(pg, 2)["w"]) < .3
