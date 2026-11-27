# ruff: noqa: F811
"""Words line up, links work by edge, and every link can be shown.

Two boxes linked in X position must look aligned even when one has bigger
text. The X and Y positions have several edge options, grouped in the
menu. "Make all links visible" shows every link, filterable by type
(for example "show only width links").

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    _click,
    open_deck,
)

PIC = {"k": "image", "x": 70, "y": 60, "w": 20, "h": 35.56, "src": SQUARE}


def _text_left(pg, i):
    """Where the words start on screen, not where the box does."""
    return pg.evaluate(
        "(i=>{const t=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"] .an-tx'),r=document.createRange();"
        "r.selectNodeContents(t);return r.getClientRects()[0].left})", i)


def _text_right(pg, i):
    return pg.evaluate(
        "(i=>{const t=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"] .an-tx'),r=document.createRange();"
        "r.selectNodeContents(t);return r.getClientRects()[0].right})", i)


def _pad(pg, i):
    return pg.evaluate(
        "(i=>{const c=getComputedStyle(document.querySelector("
        "'.annot-layer .an-item[data-idx=\"'+i+'\"]'));"
        "return {l:parseFloat(c.paddingLeft),r:parseFloat(c.paddingRight),"
        "t:parseFloat(c.paddingTop),b:parseFloat(c.paddingBottom),"
        "em:parseFloat(c.fontSize)}})", i)


def _line_mid(pg):
    return pg.evaluate(
        "(()=>{const l=document.querySelector('.annot-layer .an-lnk "
        ".lnk-hit'),r=l.getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})()")


def _rect(pg, i):
    return pg.evaluate(
        "(i=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return {l:r.left,r:r.right,t:r.top,b:r.bottom,w:r.width,h:r.height}})",
        i)


# ---- The words line up --------------------------------------------------

TWO = [{"layout": "blank", "sid": "s0", "annots": [
    PIC,
    {"k": "text", "x": 10, "y": 10, "w": 40, "size": 7, "bg": 0,
     "text": "Methods"},
    {"k": "text", "x": 10, "y": 30, "w": 40, "size": 2.6, "bg": 0,
     "text": "Change in variability"}]}]


def test_big_and_small_words_in_level_boxes_start_level(open_deck):
    """Reproduced first: .55em of each box's own type."""
    pg = open_deck(TWO)
    assert _rect(pg, 1)["l"] == _rect(pg, 2)["l"]
    # within a glyph's side bearing: M stands a little off its origin
    assert abs(_text_left(pg, 1) - _text_left(pg, 2)) < 3
    # and a thin inset, not none: the words do not touch the outline
    assert _pad(pg, 1)["l"] == _pad(pg, 2)["l"] > 2


def test_the_padding_adds_up_as_it_did_so_nothing_rewraps(open_deck):
    pg = open_deck(TWO)
    big, small = _pad(pg, 1), _pad(pg, 2)
    # the visible inset is equal in pixels across text sizes; both sides
    # remain equal, and changing type size does not shift an edge
    assert abs(big["l"] - big["r"]) < .1
    assert abs(small["l"] - small["r"]) < .1
    assert abs(big["l"] - small["l"]) < .1


def test_right_aligned_words_line_up_on_the_right(open_deck):
    deck = [{"layout": "blank", "sid": "s0", "annots": [
        PIC,
        {"k": "text", "x": 10, "y": 10, "w": 40, "size": 7, "bg": 0,
         "align": "right", "text": "Methods"},
        {"k": "text", "x": 10, "y": 30, "w": 40, "size": 2.6, "bg": 0,
         "align": "right", "text": "Change"}]}]
    pg = open_deck(deck)
    assert abs(_text_right(pg, 1) - _text_right(pg, 2)) < 3


def test_centred_words_stay_centred(open_deck):
    deck = [{"layout": "blank", "sid": "s0", "annots": [
        PIC,
        {"k": "text", "x": 10, "y": 10, "w": 40, "size": 7, "bg": 0,
         "align": "center", "text": "Methods"}]}]
    pg = open_deck(deck)
    p = _pad(pg, 1)
    assert p["l"] == p["r"]


def test_a_box_with_a_fill_or_a_border_keeps_the_inset_of_its_type(open_deck):
    """Its edge is what you line up by, and tight padding looks wrong."""
    deck = [{"layout": "blank", "sid": "s0", "annots": [
        PIC,
        {"k": "text", "x": 10, "y": 10, "w": 40, "size": 7, "bgc": "#223344",
         "bg": 1, "text": "Filled"},
        {"k": "text", "x": 10, "y": 30, "w": 40, "size": 7, "bg": 0,
         "bdc": "#ff0000", "text": "Bordered"}]}]
    pg = open_deck(deck)
    for i in (1, 2):
        p = _pad(pg, i)
        assert abs(p["l"] - .55 * p["em"]) < .1


# ---- The edges ----------------------------------------------------------

A = {"k": "rect", "x": 10, "y": 10, "w": 40, "h": 20, "lid": "lA"}


def _pair(k):
    return [{"layout": "blank", "sid": "s0", "annots": [
        PIC, dict(A),
        {"k": "rect", "x": 20, "y": 55, "w": 10, "h": 8,
         "lnk": [{"of": "lA", "k": k}]}]}]


def _nudge(pg, i=1):
    _blank(pg)
    _click(pg, i)
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("ArrowDown")
    pg.wait_for_timeout(600)


@pytest.mark.parametrize("k,edge", [
    ("x", "l"), ("xc", "cx"), ("xr", "r"),
    ("y", "t"), ("yc", "cy"), ("yb", "b")])
def test_each_edge_follows_a_move(open_deck, k, edge):
    pg = open_deck(_pair(k))
    _nudge(pg)

    def at(r):
        return {"l": r["l"], "r": r["r"], "t": r["t"], "b": r["b"],
                "cx": (r["l"] + r["r"]) / 2, "cy": (r["t"] + r["b"]) / 2}[edge]

    assert abs(at(_rect(pg, 1)) - at(_rect(pg, 2))) < 1.5


def test_a_move_does_not_drag_the_other_way_along(open_deck):
    """Linked across, the other object keeps its own height on the page."""
    pg = open_deck(_pair("xc"))
    y0 = _rect(pg, 2)["t"]
    _nudge(pg)
    assert abs(_rect(pg, 2)["t"] - y0) < 1


GROW = [{"layout": "blank", "sid": "s0", "annots": [
    PIC,
    {"k": "text", "x": 10, "y": 20, "w": 30, "size": 3, "bg": 0, "lid": "lT",
     "text": "A heading that wraps on to more lines when it grows"},
    {"k": "rect", "x": 50, "y": 60, "w": 12, "h": 8,
     "lnk": [{"of": "lT", "k": "yb"}]}]}]


def test_a_box_that_grows_keeps_its_bottom_edge_linked(open_deck):
    """A+ commits before the slide is drawn: measured then, it was stale."""
    pg = open_deck(GROW)
    _blank(pg)
    _click(pg, 1)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=style]').click()")
    pg.wait_for_timeout(250)
    for _ in range(4):
        pg.click("#fmt-bigger")
        pg.wait_for_timeout(250)
    pg.wait_for_timeout(300)
    assert abs(_rect(pg, 1)["b"] - _rect(pg, 2)["b"]) < 1.5
    # one A+, one Ctrl+Z: the second pass is not a step of its own
    b0 = _rect(pg, 1)["b"]
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(450)
    assert _rect(pg, 1)["b"] < b0
    assert abs(_rect(pg, 1)["b"] - _rect(pg, 2)["b"]) < 1.5
    # and Ctrl+Y brings the aligned state back, not a misaligned one
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(450)
    assert abs(_rect(pg, 1)["b"] - _rect(pg, 2)["b"]) < 1.5


def test_typing_in_a_box_linked_by_its_bottom_does_not_shut_it(open_deck):
    pg = open_deck(GROW)
    _blank(pg)
    _click(pg, 1)
    _click(pg, 1)
    pg.keyboard.press("End")
    pg.keyboard.type(" and on and on and on and on and on and on and on")
    pg.wait_for_timeout(1300)                # past the 900 ms commit
    assert pg.evaluate("document.activeElement.isContentEditable")
    _blank(pg)
    pg.wait_for_timeout(400)
    assert abs(_rect(pg, 1)["b"] - _rect(pg, 2)["b"]) < 1.5


# ---- the Link pop-up ----------------------------------------------------

THREE = [{"layout": "blank", "sid": "s0", "annots": [
    PIC,
    {"k": "rect", "x": 10, "y": 10, "w": 40, "h": 20},
    {"k": "rect", "x": 20, "y": 55, "w": 10, "h": 8}]}]


def _popup(pg):
    _blank(pg)
    _click(pg, 1)
    _click(pg, 2, shift=True)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=object]').click()")
    pg.wait_for_timeout(250)
    pg.click("#fmt-cmp-link")
    pg.wait_for_timeout(300)


def _row(pg, group, word):
    return ("[...document.querySelectorAll('.cmp-axis')].find(c=>c."
            "getAttribute('aria-label')==='" + group + "').querySelectorAll"
            "('.cmp-chk')[" + str(word) + "]")


def test_each_position_is_a_group_of_three_side_by_side(open_deck):
    pg = open_deck(THREE)
    _popup(pg)
    got = pg.evaluate(
        "[...document.querySelectorAll('#cmp-link-menu .cmp-axis')].map(c=>"
        "({name:c.querySelector('.cmp-axis-h').innerText.trim(),"
        "x:c.getBoundingClientRect().x,"
        "rows:[...c.querySelectorAll('.cmp-chk')].map(b=>b.innerText.trim()),"
        "ic:c.querySelectorAll('.cmp-chk svg').length}))")
    assert [g["name"] for g in got] == ["X position", "Y position"]
    assert got[0]["rows"] == ["Left edges", "Centres", "Right edges"]
    assert got[1]["rows"] == ["Top edges", "Centres", "Bottom edges"]
    assert got[0]["ic"] == got[1]["ic"] == 3    # each row draws what it does
    assert got[0]["x"] < got[1]["x"]
    # the whole menu fits, with Link in view, at a common laptop window
    m = pg.evaluate("(r=>[r.top,r.bottom])(document.getElementById("
                    "'cmp-link-menu').getBoundingClientRect())")
    assert m[0] >= 0 and m[1] <= 800
    assert pg.evaluate("(g=>{const r=g.getBoundingClientRect(),m=document."
                       "getElementById('cmp-link-menu').getBoundingClientRect"
                       "();return r.bottom<=m.bottom+1})(document.querySelector"
                       "('.cmp-go'))")


def test_a_group_takes_one_row_and_a_second_press_clears_it(open_deck):
    pg = open_deck(THREE)
    _popup(pg)
    on = ("[...document.querySelectorAll('.cmp-axis .cmp-chk.on')]"
          ".map(b=>b.innerText.trim())")
    assert pg.evaluate(on) == []
    pg.evaluate(_row(pg, "X position", 1) + ".click()")
    assert pg.evaluate(on) == ["Centres"]
    pg.evaluate(_row(pg, "X position", 2) + ".click()")
    assert pg.evaluate(on) == ["Right edges"]
    # the other group is its own choice
    pg.evaluate(_row(pg, "Y position", 2) + ".click()")
    assert pg.evaluate(on) == ["Right edges", "Bottom edges"]
    pg.evaluate(_row(pg, "X position", 2) + ".click()")
    assert pg.evaluate(on) == ["Bottom edges"]


def test_linking_by_centres_lines_them_up_and_the_label_says_which(open_deck):
    pg = open_deck(THREE)
    _popup(pg)
    # the default is the two sizes; centres alone for this
    pg.evaluate("[...document.querySelectorAll('#cmp-link-menu .cmp-chk.on')]"
                ".forEach(b=>b.click())")
    pg.evaluate(_row(pg, "X position", 1) + ".click()")
    pg.click("#cmp-link-menu .cmp-go")
    pg.wait_for_timeout(450)
    a, b = _rect(pg, 1), _rect(pg, 2)
    assert abs((a["l"] + a["r"]) / 2 - (b["l"] + b["r"]) / 2) < 1.5
    assert "X position, centres" in pg.evaluate(
        "[...document.querySelectorAll('.toast,.deck-toast,#toast')]"
        ".map(t=>t.textContent).join(' ')")


def test_clicking_a_line_offers_the_groups_and_swaps_within_one(open_deck):
    pg = open_deck(_pair("x"))
    _blank(pg)
    _click(pg, 2)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=object]').click()")
    pg.wait_for_timeout(250)
    # the line is there already: link lines are on until turned off
    pg.mouse.click(*_line_mid(pg))
    pg.wait_for_timeout(400)
    on = ("[...document.querySelectorAll('#lnk-menu .cmp-axis .cmp-chk.on')]"
          ".map(b=>b.innerText.trim())")
    assert pg.evaluate(on) == ["Left edges"]
    assert pg.evaluate("document.querySelectorAll('#lnk-menu .cmp-axis')"
                       ".length") == 2
    pg.evaluate("[...document.querySelectorAll('#lnk-menu .cmp-axis')][0]"
                ".querySelectorAll('.cmp-chk')[2].click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate(on) == ["Right edges"]
    assert abs(_rect(pg, 1)["r"] - _rect(pg, 2)["r"]) < 1.5


# ---- Every link, and which types ----------------------------------------

MANY = [{"layout": "blank", "sid": "s0", "annots": [
    PIC,
    {"k": "rect", "x": 5, "y": 5, "w": 12, "h": 10, "lid": "lA"},
    {"k": "rect", "x": 40, "y": 5, "w": 12, "h": 10,
     "lnk": [{"of": "lA", "k": "w"}]},
    {"k": "rect", "x": 5, "y": 40, "w": 12, "h": 10,
     "lnk": [{"of": "lA", "k": "h"}]},
    {"k": "rect", "x": 40, "y": 40, "w": 12, "h": 10,
     "lnk": [{"of": "lA", "k": "xr"}]}]}]
LINES = "document.querySelectorAll('.annot-layer .an-lnk .lnk-ln').length"


def _view_menu(pg):
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=view]').click()")
    pg.wait_for_timeout(300)
    pg.click("#vw-links")
    pg.wait_for_timeout(300)


def _press(pg, word):
    """Press a Show only row, opening its folded group first (each group
    folds; a row in a shut fold has no text to find)."""
    pg.evaluate("w=>{const b=[...document.querySelectorAll('.lnk-show "
                ".cmp-chk')].find(b=>b.textContent.trim()===w),"
                "f=b.closest('details');if(f&&!f.open)f.open=true;"
                "b.click()}", word)
    pg.wait_for_timeout(300)


def test_show_all_links_needs_nothing_selected(open_deck):
    pg = open_deck(MANY)
    _blank(pg)
    assert pg.evaluate(LINES) == 0
    _view_menu(pg)
    _press(pg, "Entire slide")
    assert pg.evaluate(LINES) == 3
    # and with an unlinked picture selected, they all stay
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    _click(pg, 0)
    assert pg.evaluate(LINES) == 3
    assert pg.get_attribute("#vw-links", "aria-pressed") == "true"


def test_show_only_narrows_to_the_type_and_adds_up(open_deck):
    pg = open_deck(MANY)
    _blank(pg)
    _view_menu(pg)
    _press(pg, "Entire slide")
    _press(pg, "Width")
    assert pg.evaluate(LINES) == 1
    _press(pg, "Height")
    assert pg.evaluate(LINES) == 2
    # the X group is one row here, whichever edge a link uses
    _press(pg, "Height")
    _press(pg, "Width")
    assert pg.evaluate(LINES) == 3             # none ticked: all types
    _press(pg, "X position")
    assert pg.evaluate(LINES) == 1
    _press(pg, "All types")
    assert pg.evaluate(LINES) == 3


def test_show_only_works_on_the_selected_object_s_lines_too(open_deck):
    pg = open_deck(MANY)
    _blank(pg)
    _view_menu(pg)
    # Selected object is ticked already: lines are on until turned off
    assert pg.evaluate(
        "[...document.querySelectorAll('.lnk-show .cmp-chk')].find(b=>"
        "b.textContent.trim()==='Selected object').classList.contains('on')")
    _press(pg, "Width")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    _click(pg, 1)                              # the object all three match
    assert pg.evaluate(LINES) == 1


def test_a_snip_under_show_only_takes_what_you_can_see(open_deck):
    deck = [{"layout": "blank", "sid": "s0", "annots": [
        PIC,
        {"k": "rect", "x": 5, "y": 5, "w": 12, "h": 10, "lid": "lA"},
        {"k": "rect", "x": 40, "y": 5, "w": 12, "h": 10,
         "lnk": [{"of": "lA", "k": "w"}, {"of": "lA", "k": "h"}]}]}]
    pg = open_deck(deck)
    _blank(pg)
    _view_menu(pg)
    _press(pg, "Entire slide")
    _press(pg, "Width")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    pg.mouse.click(*_line_mid(pg))
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.querySelectorAll('#lnk-menu .cmp-chk.on')"
                       ".length") == 2             # the line menu tells all
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    _view_menu(pg)
    _press(pg, "All types")
    assert pg.evaluate(LINES) == 1


def test_entire_slide_survives_a_reload_and_show_only_does_not(open_deck):
    # a Show only kept by the browser must not hide every line
    pg = open_deck(MANY)
    _blank(pg)
    _view_menu(pg)
    _press(pg, "Entire slide")
    _press(pg, "Width")
    assert pg.evaluate("[localStorage.getItem('jv-link-all'),"
                       "localStorage.getItem('jv-link-only')]") == \
        ["1", None]


def test_the_object_tab_has_the_same_rows_under_link(open_deck):
    pg = open_deck(MANY)
    _blank(pg)
    _click(pg, 1)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=object]').click()")
    pg.wait_for_timeout(250)
    pg.evaluate("document.getElementById('fmt-cmp-link-caret').click()")
    pg.wait_for_timeout(300)
    _press(pg, "Entire slide")
    assert pg.evaluate(LINES) == 3


def test_the_object_link_menu_stays_on_screen_and_groups_its_types(open_deck):
    pg = open_deck(MANY)
    _blank(pg)
    _click(pg, 1)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=object]').click()")
    pg.wait_for_timeout(250)
    pg.click("#fmt-cmp-link-caret")
    pg.wait_for_timeout(300)
    box = pg.evaluate("(()=>{const m=document.getElementById("
                      "'fmt-cmp-link-menu').getBoundingClientRect(),"
                      "t=document.getElementById('rbn-tabs')"
                      ".getBoundingClientRect();return {top:m.top,bottom:m.bottom,"
                      "tabs:t.bottom,height:innerHeight}})()")
    assert box["top"] >= box["tabs"] - 1
    assert box["bottom"] <= box["height"] + 1
    assert pg.evaluate("[...document.querySelectorAll("
                       "'#fmt-cmp-link-menu .lnk-filter>summary')]"
                       ".map(e=>e.textContent.trim())") == [
                           "Content and animation", "Text",
                           "Background and border", "Picture",
                           "Size and rotation", "Position"]
    pg.evaluate("[...document.querySelectorAll("
                "'#fmt-cmp-link-menu .lnk-filter>summary')]"
                ".find(e=>e.textContent==='Text').click()")
    assert pg.evaluate("[...document.querySelectorAll("
                       "'#fmt-cmp-link-menu .lnk-filter[open] .cmp-chk')]"
                       ".some(e=>e.innerText.trim()==='All text settings')")


def test_connected_group_reaches_past_the_selected_objects_links(open_deck):
    pg = open_deck(MANY)
    _blank(pg)
    _click(pg, 2)  # one leaf: Selected object would draw one line
    _view_menu(pg)
    _press(pg, "Connected group")
    assert pg.evaluate(LINES) == 3
    assert pg.evaluate("localStorage.getItem('jv-link-group')") == "1"


def test_consolidate_flashes_then_links_each_property_to_its_source(open_deck):
    chain = [{"layout": "blank", "sid": "s0", "annots": [
        PIC,
        {"k": "text", "x": 5, "y": 5, "w": 20, "text": "A", "lid": "lA"},
        {"k": "text", "x": 40, "y": 5, "w": 20, "text": "B", "lid": "lB",
         "lnk": [{"of": "lA", "k": "text"}, {"of": "lA", "k": "w"}]},
        {"k": "text", "x": 40, "y": 45, "w": 20, "text": "C",
         "lnk": [{"of": "lB", "k": "text"}]},
    ]}]
    pg = open_deck(chain)
    _blank(pg)
    _view_menu(pg)
    pg.click("#lnk-consolidate")
    assert pg.locator("#deck").evaluate(
        "e=>e.classList.contains('lnk-consolidating')")
    assert pg.inner_text("#deck-toast") == "Consolidating links…"
    pg.wait_for_timeout(1500)
    assert not pg.locator("#deck").evaluate(
        "e=>e.classList.contains('lnk-consolidating')")
    roles = pg.evaluate(
        "(()=>({target:[...document.querySelectorAll('.an-lnktarget')]"
        ".map(e=>e.dataset.idx),follow:[...document.querySelectorAll("
        "'.an-lnkfollow')].map(e=>e.dataset.idx)}))()")
    assert roles == {"target": ["1"], "follow": ["2", "3"]}
    assert "1 link connected directly" in pg.inner_text("#deck-toast")


def test_a_right_click_on_the_page_shows_all_links(open_deck):
    pg = open_deck(MANY)
    _blank(pg)
    xy = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer')"
                     ".getBoundingClientRect();"
                     "return [r.x+r.width*.3,r.y+r.height*.85]})()")
    pg.mouse.click(*xy, button="right")
    pg.wait_for_timeout(300)
    assert pg.evaluate("[...document.querySelectorAll('.vw-opt')]"
                       ".some(b=>b.textContent.trim()==='Show all links')")
    pg.evaluate("[...document.querySelectorAll('.vw-opt')]"
                ".find(b=>b.textContent.trim()==='Show all links').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate(LINES) == 3
