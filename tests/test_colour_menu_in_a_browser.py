# ruff: noqa: F811
"""The colour menu, on the highlighted words, driven in Chromium.

The menu closes without a hard-to-hit click outside it. A colour chosen
applies to the highlighted words, not the whole box. With a text selection,
hovering a colour previews it on that selection (the highlight hides while
hovering, as the whole-box preview does), and the same holds in the little
pop-up box, where text colour opens the menu beside the box.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import re

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    _click,
    open_deck,
)
from test_the_pop_up_bar_and_paste_in_a_browser import (
    DECK,
    TX,
    _bar,
    _word,
)

RUNS = ("[...(function*(w){let n;while(n=w.nextNode())yield n})(document."
        "createTreeWalker(" + TX + ",NodeFilter.SHOW_TEXT))]"
        ".map(n=>[n.nodeValue,getComputedStyle(n.parentElement).color])")
RED = "rgb(255, 0, 0)"

# The browser's real eye dropper cannot be driven: it is a window of the
# browser's own, and a headless browser has no screen to pick from. So a stub
# stands in for it and these check everything on this side of it.
STUB = """
window.__drops=[];
window.EyeDropper=class{open(){return new Promise((ok,no)=>{
  window.__drops.push({ok,no});});}};
document.getElementById('cp-drop').disabled=false;
"""


def _pick(pg, hexa):
    pg.evaluate("h=>window.__drops.pop().ok({sRGBHex:h})", hexa)
    pg.wait_for_timeout(350)


def _runs(pg):
    return dict(pg.evaluate(RUNS))


def _open(pg):
    return pg.evaluate("!!document.activeElement.isContentEditable")


def _selected(pg):
    return pg.evaluate("String(getSelection())")


def _shown(pg, sel):
    return pg.evaluate("(e=>!!e&&!e.hidden&&e.getClientRects().length>0)"
                       "(document.querySelector(" + repr(sel) + "))")


def _style(pg):
    """A click opens Object; the colours are on Style, and going there keeps
    the words highlighted"""
    pg.click("#rbn-tab-style")
    pg.wait_for_timeout(250)


def _door(pg):
    _style(pg)
    pg.click("#fmt-txcol-btn")
    pg.wait_for_timeout(250)
    assert _shown(pg, "#fmt-txcol-menu")


def _preview(pg):
    """What is standing on the words now, and nothing the deck was told."""
    return pg.evaluate(
        "(t=>({run:t.classList.contains('pv-run-c'),"
        "mark:t.classList.contains('pv-run-b'),"
        "box:t.classList.contains('pv-box'),"
        "col:t.style.getPropertyValue('--pv'),"
        "hc:CSS.highlights.has('jv-pv-c'),hb:CSS.highlights.has('jv-pv-b'),"
        "html:t.innerHTML}))(" + TX + ")")


def _over(pg, sel):
    r = pg.evaluate("(r=>[r.x+r.width/2,r.y+r.height/2])(document."
                    "querySelector(" + repr(sel) + ").getBoundingClientRect())")
    pg.mouse.move(*r)
    pg.wait_for_timeout(120)


# ---- the whole box instead of the words --------------------------------


@pytest.mark.parametrize("field", ["#cp-hex", "#cp-rgb"])
def test_a_typed_colour_goes_on_the_highlighted_words(open_deck, field):
    """Reproduced first: a click in Hex closed the box and Apply fell through
    to the whole box."""
    pg = open_deck(DECK)
    _word(pg)
    _door(pg)
    pg.click(field)
    pg.wait_for_timeout(200)
    pg.fill(field, "#ff0000" if field == "#cp-hex" else "rgba(255, 0, 0, 1)")
    pg.wait_for_timeout(200)
    pg.click("#cp-apply")
    pg.wait_for_timeout(400)
    runs = _runs(pg)
    assert runs["Plain"] == RED
    assert runs[" words here"] != RED
    # ...and the words are still there to go on working with
    assert _open(pg) and _selected(pg) == "Plain"
    assert _bar(pg)
    assert not _shown(pg, "#fmt-txcol-menu")


def test_enter_in_the_hex_box_is_apply(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    _door(pg)
    pg.click("#cp-hex")
    pg.fill("#cp-hex", "#ff0000")
    pg.press("#cp-hex", "Enter")
    pg.wait_for_timeout(400)
    assert _runs(pg)["Plain"] == RED
    assert not _shown(pg, "#fmt-txcol-menu")


def test_a_swatch_after_the_hex_box_still_goes_on_the_words(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    _door(pg)
    pg.click("#cp-hex")                     # the box closes here
    pg.wait_for_timeout(200)
    assert not _open(pg)
    pg.click("#fmt-txcol-menu .sw[data-c='#e5484d']")
    pg.wait_for_timeout(400)
    runs = _runs(pg)
    assert runs["Plain"] == "rgb(229, 72, 77)"
    assert runs[" words here"] != "rgb(229, 72, 77)"


def test_a_highlight_after_the_hex_box_still_goes_on_the_words(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    _door(pg)
    pg.click("#cp-hex")
    pg.wait_for_timeout(200)
    # the highlight is the same palette with its Highlight tab on
    pg.evaluate("[...document.querySelectorAll('#fmt-txcol-menu .sw-target')]"
                ".find(b=>b.textContent==='Highlight').click()")
    pg.wait_for_timeout(200)
    pg.click("#fmt-txcol-menu .sw[data-c='#e5484d']")
    pg.wait_for_timeout(400)
    html = pg.evaluate(TX + ".innerHTML")
    assert "data-hl" in html and "words here" not in html.split("data-hl")[1] \
        .split("</span>")[0]


def test_with_nothing_highlighted_the_whole_box_is_still_what_changes(
        open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _click(pg, 1)
    _door(pg)
    pg.click("#cp-hex")
    pg.fill("#cp-hex", "#ff0000")
    pg.wait_for_timeout(200)
    assert _runs(pg)["Plain words here"] == RED    # previewing
    pg.click("#cp-apply")
    pg.wait_for_timeout(400)
    assert _runs(pg)["Plain words here"] == RED


def test_a_deck_colour_goes_on_the_highlighted_words(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    _door(pg)
    pg.click("#fmt-txcol-menu .sw-tok")
    pg.wait_for_timeout(400)
    runs = _runs(pg)
    assert "Plain" in runs and " words here" in runs
    assert runs["Plain"] != runs[" words here"]


# ---- the picker is the menu's own ---------------------------------------


def test_there_is_no_browser_colour_well_and_a_press_keeps_the_words(
        open_deck):
    pg = open_deck(DECK)
    _word(pg)
    _door(pg)
    assert pg.evaluate("document.querySelectorAll('#color-pop "
                       "input[type=color]').length") == 0
    before = pg.input_value("#cp-hex")
    box = pg.evaluate("(r=>[r.x,r.y,r.width,r.height])(document."
                      "getElementById('cp-pad').getBoundingClientRect())")
    pg.mouse.click(box[0] + box[2] * .9, box[1] + box[3] * .1)
    pg.wait_for_timeout(250)
    assert pg.input_value("#cp-hex") != before
    # nothing took the focus, so the box is open and the words selected
    assert _open(pg) and _selected(pg) == "Plain"
    assert _shown(pg, "#fmt-txcol-menu")
    # the rainbow turns the colour; the Apply button is right there
    hue = pg.evaluate("(r=>[r.x,r.y,r.width,r.height])(document."
                      "getElementById('cp-hue').getBoundingClientRect())")
    was = pg.input_value("#cp-hex")
    pg.mouse.click(hue[0] + hue[2] * .6, hue[1] + hue[3] / 2)
    pg.wait_for_timeout(250)
    assert pg.input_value("#cp-hex") != was
    assert _shown(pg, "#cp-apply")
    pg.click("#cp-apply")
    pg.wait_for_timeout(400)
    runs = _runs(pg)
    assert runs["Plain"] != runs[" words here"]
    assert _open(pg) and _selected(pg) == "Plain"


def test_a_drag_off_the_edge_of_the_menu_does_not_close_it(open_deck):
    """A drag whose release lands on the slide does not close the menu."""
    pg = open_deck(DECK)
    _word(pg)
    _door(pg)
    box = pg.evaluate("(r=>[r.x,r.y,r.width,r.height])(document."
                      "getElementById('cp-pad').getBoundingClientRect())")
    pg.mouse.move(box[0] + 20, box[1] + 20)
    pg.mouse.down()
    pg.mouse.move(box[0] + box[2] + 200, box[1] + box[3] + 120, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    assert _shown(pg, "#fmt-txcol-menu")
    assert _open(pg) and _selected(pg) == "Plain"
    # clamped to the corner it left by: full colour, no brightness
    assert pg.input_value("#cp-hex") == "#000000"


def test_black_keeps_its_hue_through_a_drag(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    _door(pg)
    box = pg.evaluate("(r=>[r.x,r.y,r.width,r.height])(document."
                      "getElementById('cp-pad').getBoundingClientRect())")
    hue = pg.evaluate("(r=>[r.x,r.y,r.width,r.height])(document."
                      "getElementById('cp-hue').getBoundingClientRect())")
    pg.mouse.click(hue[0] + hue[2] * .34, hue[1] + hue[3] / 2)    # a green
    pg.mouse.click(box[0] + box[2] * .5, box[1] + box[3] - 1)     # near black
    pg.wait_for_timeout(200)
    pg.mouse.click(box[0] + box[2] * .98, box[1] + 1)             # back up
    pg.wait_for_timeout(200)
    h = pg.input_value("#cp-hex")
    assert int(h[3:5], 16) > int(h[1:3], 16) + 100                # still green


# ---- the preview on the highlighted words -------------------------------


@pytest.mark.parametrize("open_menu", [True, False])
def test_a_swatch_previews_on_the_words_and_leaves_nothing(open_deck,
                                                           open_menu):
    pg = open_deck(DECK)
    _word(pg)
    html = pg.evaluate(TX + ".innerHTML")
    if open_menu:
        _door(pg)
        _over(pg, "#fmt-txcol-menu .sw[data-c='#e5484d']")
    else:
        _over(pg, "#mini-tb .mini-swb")     # the pop-up box
    p = _preview(pg)
    assert p["run"] and p["hc"] and p["col"]
    if open_menu:
        assert p["col"] == "#e5484d"
    # nothing in the words changed, the selection stands, the box is open
    assert p["html"] == html
    assert _open(pg) and _selected(pg) == "Plain"
    # the selection's blue gives way to the colour
    sel = pg.evaluate("getComputedStyle(" + TX + ".querySelector('p'),"
                      "'::selection').backgroundColor")
    assert sel in ("rgba(0, 0, 0, 0)", "transparent")
    # away, and the words are as they were
    pg.mouse.move(5, 5)
    pg.wait_for_timeout(150)
    p = _preview(pg)
    assert not p["run"] and not p["hc"] and not p["col"]
    assert p["html"] == html
    assert _open(pg) and _selected(pg) == "Plain"


def test_the_row_on_the_ribbon_previews_on_the_words_too(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    pg.evaluate("document.querySelector('#fmt-txquick .qk-sw')"
                ".dispatchEvent(new MouseEvent('mouseenter'))")
    pg.wait_for_timeout(100)
    assert _preview(pg)["run"]


def test_a_highlight_marker_previews_on_the_words(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    pg.click("#mini-highlight")
    _over(pg, "#fmt-txcol-menu .sw[data-c='#e5484d']")
    p = _preview(pg)
    assert p["mark"] and p["hb"]
    assert "data-hl" not in p["html"]
    pg.mouse.move(5, 5)
    pg.wait_for_timeout(150)
    assert not _preview(pg)["mark"]


def test_highlight_opacity_previews_on_the_words(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    pg.click("#mini-highlight")
    pg.evaluate("""() => {
      const a=document.getElementById('cp-alpha');
      a.value='40';a.dispatchEvent(new Event('input',{bubbles:true}));
    }""")
    pg.wait_for_timeout(200)
    assert _preview(pg)["mark"]


def test_a_click_after_a_preview_applies_and_the_preview_goes(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    _over(pg, "#mini-tb .mini-swb")
    pg.mouse.down()
    pg.mouse.up()
    pg.wait_for_timeout(300)
    assert not _preview(pg)["run"]
    runs = _runs(pg)
    assert runs["Plain"] != runs[" words here"]
    assert _bar(pg) and _open(pg) and _selected(pg) == "Plain"


def test_a_colour_being_picked_shows_on_the_words_and_stays_off_the_menu(
        open_deck):
    pg = open_deck(DECK)
    _word(pg)
    _door(pg)
    box = pg.evaluate("(r=>[r.x,r.y,r.width,r.height])(document."
                      "getElementById('cp-pad').getBoundingClientRect())")
    pg.mouse.click(box[0] + box[2] * .9, box[1] + box[3] * .1)
    pg.wait_for_timeout(200)
    assert _preview(pg)["run"]
    # the pointer leaves for the slide, which is where you judge a colour
    pg.mouse.move(5, 5)
    pg.wait_for_timeout(200)
    assert _preview(pg)["run"]
    # closed without Apply it goes, with nothing applied
    html = pg.evaluate(TX + ".innerHTML")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    assert not _preview(pg)["run"]
    assert pg.evaluate(TX + ".innerHTML") == html


def test_typing_a_colour_previews_with_the_box_closed(open_deck):
    """Hex has the focus, so the box is shut and there is no selection left
    to paint: the highlight stands in for it."""
    pg = open_deck(DECK)
    _word(pg)
    _door(pg)
    pg.click("#cp-hex")
    pg.fill("#cp-hex", "#ff0000")
    pg.wait_for_timeout(250)
    assert not _open(pg)
    p = _preview(pg)
    assert p["run"] and p["hc"] and p["col"] == "#ff0000"
    # and the bar stays over the words, not over the closed box
    assert _bar(pg)


def test_a_caret_alone_previews_on_the_box_and_stays_open(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    pg.evaluate("getSelection().collapseToEnd()")
    pg.wait_for_timeout(200)
    _door(pg)
    _over(pg, "#fmt-txcol-menu .sw[data-c='#e5484d']")
    assert _preview(pg)["box"]
    assert _open(pg)
    assert pg.evaluate("getComputedStyle(" + TX + ").color") == \
        "rgb(229, 72, 77)"


def test_box_style_previews_on_a_box_being_typed_in(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    _style(pg)
    pg.click("#fmt-fillcol-btn")
    pg.wait_for_timeout(250)
    _over(pg, "#fmt-fillcol-menu .swbg[data-c='#39a9c0']")
    assert _open(pg) and _selected(pg) == "Plain"
    assert pg.evaluate("getComputedStyle(" + TX + ".closest('.an-item'))"
                       ".backgroundColor") == "rgb(57, 169, 192)"
    pg.mouse.move(5, 5)
    pg.wait_for_timeout(150)
    assert pg.evaluate("getComputedStyle(" + TX + ".closest('.an-item'))"
                       ".backgroundColor") != "rgb(57, 169, 192)"


# ---- the pop-up box -----------------------------------------------------


def _rect(pg, sel):
    return pg.evaluate("(r=>({l:r.left,t:r.top,r:r.right,b:r.bottom}))"
                       "(document.querySelector(" + repr(sel)
                       + ").getBoundingClientRect())")


def test_text_colour_in_the_pop_up_box_opens_the_menu_beside_it(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    pg.click("#mini-txcol")
    pg.wait_for_timeout(300)
    assert _shown(pg, "#fmt-txcol-menu")
    assert _shown(pg, "#cp-pad")
    assert _bar(pg) and _open(pg) and _selected(pg) == "Plain"
    bar, menu = _rect(pg, "#mini-tb"), _rect(pg, "#fmt-txcol-menu")
    # beside the bar, level with it, on neither it nor the screen's edge
    assert menu["l"] >= bar["r"] or menu["r"] <= bar["l"]
    assert abs(menu["t"] - bar["t"]) < 2 or menu["b"] < 800
    assert menu["l"] >= 0 and menu["r"] <= 1320 and menu["b"] <= 800
    # the words are in sight, or a preview would be no preview
    r = pg.evaluate("(r=>({l:r.left,t:r.top,r:r.right,b:r.bottom}))"
                    "(getSelection().getRangeAt(0).getBoundingClientRect())")
    assert menu["l"] >= r["r"] or menu["r"] <= r["l"] \
        or menu["t"] >= r["b"] or menu["b"] <= r["t"]
    # it previews and applies as the ribbon's does
    _over(pg, "#fmt-txcol-menu .sw[data-c='#e5484d']")
    assert _preview(pg)["run"]
    pg.click("#fmt-txcol-menu .sw[data-c='#e5484d']")
    pg.wait_for_timeout(400)
    runs = _runs(pg)
    assert runs["Plain"] == "rgb(229, 72, 77)"
    assert runs[" words here"] != "rgb(229, 72, 77)"
    # and the menu is home in the ribbon, for the door that lives there
    assert pg.evaluate("document.getElementById('fmt-txcol-menu').parentNode"
                       ".id") == "fmt-txcolwrap"


def test_the_pop_up_box_opens_the_menu_from_any_tab(open_deck):
    """The menu lives in the Style tab of the ribbon, which is hidden while
    another tab is showing."""
    pg = open_deck(DECK)
    _word(pg)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=home]').click()")
    pg.wait_for_timeout(300)
    assert _bar(pg) and _open(pg) and _selected(pg) == "Plain"
    assert not _shown(pg, "#fmt-txcol-btn")
    pg.click("#mini-txcol")
    pg.wait_for_timeout(300)
    assert _shown(pg, "#fmt-txcol-menu")
    pg.click("#cp-hex")
    pg.fill("#cp-hex", "#ff0000")
    pg.click("#cp-apply")
    pg.wait_for_timeout(400)
    assert _runs(pg)["Plain"] == RED


def test_escape_closes_the_menu_and_leaves_the_bar_and_the_words(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    pg.click("#mini-txcol")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert not _shown(pg, "#fmt-txcol-menu")
    assert _bar(pg) and _selected(pg) == "Plain"
    # a second press on the door opens it again, and on it closes it
    pg.click("#mini-txcol")
    pg.wait_for_timeout(250)
    assert _shown(pg, "#fmt-txcol-menu")
    pg.click("#mini-txcol")
    pg.wait_for_timeout(250)
    assert not _shown(pg, "#fmt-txcol-menu")


# ---- the picker on its own, for a shape's fill ---------------------------

SHAPE = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 40, "w": 20, "h": 35.56, "src": SQUARE},
    {"k": "rect", "x": 10, "y": 30, "w": 30, "h": 30, "fill": 1,
     "fillc": "#e5484d"}]}]


def test_the_floating_picker_for_a_shape_has_the_same_controls(open_deck):
    pg = open_deck(SHAPE)
    pg.evaluate(STUB)
    _blank(pg)
    _click(pg, 1)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=style]').click()")
    pg.wait_for_timeout(250)
    # a shape's Fill is the colour menu, with the picker in it
    pg.click("#fmt-fillstyle")
    pg.wait_for_timeout(300)
    assert _shown(pg, "#color-pop")
    assert pg.evaluate("document.getElementById('color-pop')"
                       ".classList.contains('cp-inline')")
    for sel in ("#cp-pad", "#cp-hue", "#cp-drop", "#cp-apply"):
        assert _shown(pg, sel)
    assert pg.input_value("#cp-hex") == "#e5484d"
    pg.click("#cp-drop")
    pg.wait_for_timeout(150)
    assert pg.evaluate("getComputedStyle(document.getElementById('color-pop'))"
                       ".visibility") == "hidden"
    _pick(pg, "#123456")
    assert not _shown(pg, "#color-pop")
    assert "rgb(18, 52, 86)" in pg.evaluate(
        "document.querySelector('.annot-layer .an-item[data-idx=\"1\"]')"
        ".outerHTML.replace(/#123456/gi,'rgb(18, 52, 86)')")


# ---- the eye dropper ----------------------------------------------------

def test_the_eye_dropper_is_a_worded_button_with_an_icon(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    _door(pg)
    assert _shown(pg, "#cp-drop")
    assert pg.inner_text("#cp-drop").strip() == "Eye dropper"
    assert pg.evaluate("!!document.querySelector('#cp-drop svg')")


def test_the_eye_dropper_puts_a_colour_on_the_highlighted_words(open_deck):
    pg = open_deck(DECK)
    pg.evaluate(STUB)
    _word(pg)
    _door(pg)
    pg.click("#cp-drop")
    pg.wait_for_timeout(200)
    # out of the way, so what is under them can be picked
    for sel in ("#fmt-txcol-menu", "#mini-tb"):
        assert pg.evaluate("getComputedStyle(document.querySelector("
                           + repr(sel) + ")).visibility") == "hidden"
    assert pg.evaluate("document.body.classList.contains('cp-dropping')")
    _pick(pg, "#123456")
    runs = _runs(pg)
    assert runs["Plain"] == "rgb(18, 52, 86)"
    assert runs[" words here"] != "rgb(18, 52, 86)"
    # straight on, with no Apply, and everything back
    assert not _shown(pg, "#fmt-txcol-menu")
    assert not pg.evaluate("document.body.classList.contains('cp-dropping')")
    assert _bar(pg) and _open(pg) and _selected(pg) == "Plain"
    # and it is a colour you used
    assert pg.evaluate("JSON.parse(localStorage.getItem('plotline-colors'))"
                       "[0]") == "#123456"


def test_the_eye_dropper_survives_the_box_closing_under_it(open_deck):
    """A browser that blurs the page for its tool must lose nothing."""
    pg = open_deck(DECK)
    pg.evaluate(STUB)
    _word(pg)
    _door(pg)
    pg.click("#cp-hex")                       # the box closes
    pg.wait_for_timeout(200)
    pg.click("#cp-drop")
    pg.wait_for_timeout(150)
    _pick(pg, "#123456")
    assert _runs(pg)["Plain"] == "rgb(18, 52, 86)"


def test_escape_from_the_eye_dropper_changes_nothing(open_deck):
    pg = open_deck(DECK)
    pg.evaluate(STUB)
    _word(pg)
    html = pg.evaluate(TX + ".innerHTML")
    _door(pg)
    pg.click("#cp-drop")
    pg.wait_for_timeout(150)
    pg.evaluate("window.__drops.pop().no(new DOMException('','AbortError'))")
    pg.wait_for_timeout(300)
    assert pg.evaluate(TX + ".innerHTML") == html
    assert _shown(pg, "#fmt-txcol-menu")
    assert pg.evaluate("getComputedStyle(document.getElementById("
                       "'fmt-txcol-menu')).visibility") == "visible"
    assert _open(pg) and _selected(pg) == "Plain"


def test_the_eye_dropper_colours_a_whole_box_and_a_box_fill(open_deck):
    pg = open_deck(DECK)
    pg.evaluate(STUB)
    _blank(pg)
    _click(pg, 1)
    _door(pg)
    pg.click("#cp-drop")
    pg.wait_for_timeout(150)
    _pick(pg, "#123456")
    assert _runs(pg)["Plain words here"] == "rgb(18, 52, 86)"
    pg.click("#fmt-fillcol-btn")
    pg.wait_for_timeout(250)
    assert _shown(pg, "#cp-drop")
    pg.click("#cp-drop")
    pg.wait_for_timeout(150)
    _pick(pg, "#654321")
    # a box's fill is painted through color-mix (its background opacity), so
    # Chromium reports color(srgb ...): compare the colour, not the notation
    assert _rgb(pg.evaluate("getComputedStyle(" + TX + ".closest('.an-item'))"
                            ".backgroundColor")) == (101, 67, 33)


def _rgb(css):
    """rgb(r, g, b) or color(srgb r g b) as three 0-255 integers."""
    nums = [float(n) for n in re.findall(r"[\d.]+", css)[:3]]
    if css.startswith("color("):
        nums = [n * 255 for n in nums]
    return tuple(round(n) for n in nums)


def test_with_no_eye_dropper_the_page_samples_itself(open_deck):
    """Firefox and Safari have no window.EyeDropper, so the page samples
    itself: a crosshair over everything, the colour under the pointer in a
    swatch, and a click takes it (a picture by its pixel)."""
    pg = open_deck(DECK)
    pg.evaluate("delete window.EyeDropper;window.EyeDropper=undefined")
    _word(pg)
    _door(pg)
    assert not pg.evaluate("document.getElementById('cp-drop').disabled")
    pg.evaluate("document.getElementById('cp-drop').click()")
    pg.wait_for_selector("#cp-slidedrop")
    # the menu stands aside while a colour is picked
    assert pg.evaluate("getComputedStyle(document.getElementById("
                       "'fmt-txcol-menu')).visibility") == "hidden"
    xy = pg.evaluate("(()=>{const r=document.querySelector('#deck-stage "
                     ".an-item[data-idx=\"0\"]').getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.move(*xy)
    pg.wait_for_timeout(150)
    assert pg.evaluate("document.querySelector('#cp-slidedrop "
                       ".cp-dropchip').textContent") == "#c04040"
    pg.mouse.click(*xy)
    pg.wait_for_timeout(400)
    assert not pg.evaluate("!!document.getElementById('cp-slidedrop')")
    cols = [c for _, c in pg.evaluate(RUNS)]
    assert "rgb(192, 64, 64)" in cols, cols
    # and Escape leaves with nothing changed
    _door(pg)
    pg.evaluate("document.getElementById('cp-drop').click()")
    pg.wait_for_selector("#cp-slidedrop")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert not pg.evaluate("!!document.getElementById('cp-slidedrop')")


def test_ctrl_z_takes_back_a_colour_applied_from_the_hex_box(open_deck):
    """The box was closed and opened again on the way, and that must not
    cost the undo."""
    pg = open_deck(DECK)
    _word(pg)
    _door(pg)
    pg.click("#cp-hex")
    pg.fill("#cp-hex", "#ff0000")
    pg.click("#cp-apply")
    pg.wait_for_timeout(400)
    assert _runs(pg)["Plain"] == RED
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert RED not in _runs(pg).values()
    assert "Plain words here" in pg.evaluate(TX + ".textContent")


# ---- where the menu is --------------------------------------------------


@pytest.mark.parametrize("box, door, menu", [
    (1, "#fmt-fillstyle", "#fmt-fillcol-menu"),
    (2, "#mini-txcol", "#fmt-txcol-menu"),
    (2, "#mini-boxcol", "#fmt-fillcol-menu"),
])
def test_a_tab_of_the_menu_leaves_it_where_it_opened(open_deck, box, door,
                                                     menu):
    """A shape's Fill and the pop-up bar's More open the menu of a ribbon
    button that is not on show. The menu's own tabs then put it under that
    one: in the window's corner, with the tabs behind the file's."""
    pg = open_deck([{"layout": "blank", "annots": [
        {"k": "image", "x": 60, "y": 60, "w": 30, "h": 30, "src": SQUARE},
        {"k": "rect", "x": 60, "y": 12, "w": 20, "h": 20, "stroke": "#c33"},
        {"k": "text", "x": 8, "y": 12, "w": 40, "size": 3, "text": "Words"},
    ]}])
    _click(pg, box)
    _style(pg)
    pg.click(door)
    pg.wait_for_timeout(250)
    at = ("s=>{const r=document.querySelector(s).getBoundingClientRect();"
          "return [r.left,r.top].map(Math.round)}")
    left, top = pg.evaluate(at, menu)
    tabs = pg.evaluate("s=>document.querySelectorAll(s+' .sw-target')"
                       ".length", menu)
    assert tabs > 1
    for n in range(1, tabs + 1):
        pg.click(f"{menu} .sw-target:nth-child({n})")
        pg.wait_for_timeout(200)
        now = pg.evaluate(at, menu)
        # (one beside the pop-up bar goes up where it is taller)
        assert now[0] == left and 90 < now[1] <= top + 250, (n, now)
        assert pg.evaluate(
            "s=>{const b=document.querySelector(s+' .sw-target.on'),"
            "r=b.getBoundingClientRect();return document.elementFromPoint("
            "r.left+r.width/2,r.top+r.height/2)===b}", menu)
