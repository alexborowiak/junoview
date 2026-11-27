# ruff: noqa: F811
"""What a paste brings.

Pasting a selection of text brings only that selection with its own
colours, not the whole text box. The default paste is without links, and a
separate Paste with links appears on the right-click menu.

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
from test_the_pop_up_bar_and_paste_in_a_browser import DECK, TX, _word

PIC = {"k": "image", "x": 70, "y": 40, "w": 20, "h": 35.56, "src": SQUARE}
ALL = ("[...document.querySelectorAll('.annot-layer .an-item .an-tx')]"
       ".map(t=>t.textContent)")
LABEL = "document.querySelector('.an-lnk-chip,.cmp-chip,.an-cmpchip')"


def _boxes(pg):
    return pg.evaluate(ALL)


def _copy(pg):
    """The box's own copy, as Ctrl+C reaches it."""
    return pg.evaluate(
        "(()=>{const dt=new DataTransfer();const t=document.activeElement;"
        "t.dispatchEvent(new ClipboardEvent('copy',{clipboardData:dt,"
        "bubbles:true,cancelable:true}));"
        "return [dt.getData('text/plain'),dt.getData('text/html')]})()")


def _paste(pg, plain, html=""):
    """A paste onto the page, with no box open."""
    pg.evaluate(
        "(([p,h])=>{const dt=new DataTransfer();dt.setData('text/plain',p);"
        "if(h) dt.setData('text/html',h);"
        "document.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,"
        "bubbles:true,cancelable:true}));})", [plain, html])
    pg.wait_for_timeout(350)


def _rows(pg):
    return pg.evaluate("[...document.querySelectorAll('.canvas-menu .vw-opt,"
                       ".ctx-menu .vw-opt,.deck-ctx .vw-opt')].map(b=>"
                       "[b.textContent.trim(),b.disabled])")


def _right_click_page(pg):
    xy = pg.evaluate("(()=>{const r=document.querySelector('.annot-layer')"
                     ".getBoundingClientRect();"
                     "return [r.x+r.width*.5,r.y+r.height*.85]})()")
    pg.mouse.click(*xy, button="right")
    pg.wait_for_timeout(300)


def _press_row(pg, label):
    pg.evaluate("l=>[...document.querySelectorAll('.vw-opt')]"
                ".find(b=>b.textContent.trim().startsWith(l)).click()", label)
    pg.wait_for_timeout(450)


# ---- the words, not the box ---------------------------------------------


def test_words_copied_after_an_object_are_what_a_paste_brings(open_deck):
    """Reproduced first: a box copied earlier outranked the words copied
    after it, and Ctrl+V brought the whole box back."""
    pg = open_deck(DECK)
    _blank(pg)
    _click(pg, 1)
    pg.keyboard.press("Control+c")          # the box, as an object
    pg.wait_for_timeout(200)
    _word(pg)
    plain, html = _copy(pg)
    assert plain == "Plain"
    _blank(pg)
    _paste(pg, plain, html)
    assert sorted(_boxes(pg)) == ["Plain", "Plain words here"]


def test_ctrl_c_on_highlighted_words_copies_no_object(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    pg.keyboard.press("Control+c")
    pg.wait_for_timeout(250)
    assert "copied" not in pg.evaluate(
        "[...document.querySelectorAll('.toast,.deck-toast,#toast')]"
        ".map(t=>t.textContent).join(' ')")


def test_after_apply_ctrl_c_still_means_the_words(open_deck):
    """After Apply the box stays open, so Ctrl+C still copies the words and
    not the object."""
    pg = open_deck(DECK)
    _word(pg)
    pg.click("#rbn-tab-style")
    pg.wait_for_timeout(250)
    pg.click("#fmt-txcol-btn")
    pg.wait_for_timeout(250)
    pg.click("#cp-hex")
    pg.fill("#cp-hex", "#ff0000")
    pg.click("#cp-apply")
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.activeElement.isContentEditable")
    assert _copy(pg)[0] == "Plain"


def test_a_word_copied_from_a_run_keeps_the_run_s_colour(open_deck):
    """"The paste came out purple": a word inked over a box that held purple
    pasted in the purple."""
    deck = [{"layout": "blank", "sid": "s0", "annots": [
        PIC,
        {"k": "text", "x": 10, "y": 30, "w": 40, "size": 3,
         "color": "#a586e8", "text": "Plain words here",
         "html": '<span style="color:#16202b">Plain words here</span>'}]}]
    pg = open_deck(deck)
    _word(pg)
    plain, html = _copy(pg)
    assert "color" in html                  # the clipboard's copy too
    _blank(pg)
    _paste(pg, plain, html)
    got = pg.evaluate(
        "(()=>{const t=[...document.querySelectorAll('.annot-layer .an-item "
        ".an-tx')].find(t=>t.textContent==='Plain');"
        "const n=document.createTreeWalker(t,NodeFilter.SHOW_TEXT).nextNode();"
        "return getComputedStyle(n.parentElement).color})()")
    assert got == "rgb(22, 32, 43)"


def test_words_pasted_into_a_box_keep_the_colours_put_on_them(open_deck):
    deck = [{"layout": "blank", "sid": "s0", "annots": [
        PIC,
        {"k": "text", "x": 10, "y": 30, "w": 40, "size": 3,
         "text": "Plain words here",
         "html": '<span style="color:#ff0000">Plain</span> words here'}]}]
    pg = open_deck(deck)
    _word(pg)
    plain, html = _copy(pg)
    assert plain == "Plain"
    # the caret at the end of the same box
    pg.evaluate("(t=>{const s=getSelection();s.selectAllChildren(t);"
                "s.collapseToEnd();})(" + TX + ")")
    pg.evaluate(
        "(([p,h])=>{const dt=new DataTransfer();dt.setData('text/plain',p);"
        "dt.setData('text/html',h);" + TX + ".dispatchEvent(new ClipboardEvent"
        "('paste',{clipboardData:dt,bubbles:true,cancelable:true}));})",
        [plain, html])
    pg.wait_for_timeout(300)
    assert pg.evaluate(
        "[..." + TX + ".querySelectorAll('span')].filter(s=>s.textContent"
        "==='Plain').length") == 2


def test_right_click_pastes_words_copied_from_a_box(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    _copy(pg)
    _blank(pg)
    _right_click_page(pg)
    _press_row(pg, "Paste")
    assert sorted(_boxes(pg)) == ["Plain", "Plain words here"]


# ---- links --------------------------------------------------------------

LINKED = [{"layout": "blank", "sid": "s0", "annots": [
    PIC,
    {"k": "text", "x": 5, "y": 10, "w": 30, "size": 3, "lid": "lA",
     "text": "Leader"},
    {"k": "text", "x": 5, "y": 40, "w": 30, "size": 3, "text": "Follower",
     "lnk": [{"of": "lA", "k": "text"}]},
    {"k": "text", "x": 5, "y": 70, "w": 30, "size": 3, "text": "Alone"}]}]


def _copy_box(pg, i):
    _blank(pg)
    _click(pg, i)
    pg.keyboard.press("Control+c")
    pg.wait_for_timeout(250)


def _sizes(pg):
    return pg.evaluate(
        "[...document.querySelectorAll('.annot-layer .an-item .an-tx')]"
        ".map(t=>[t.textContent,parseFloat(getComputedStyle(t).fontSize)])")


def _bigger(pg):
    pg.click("#rbn-tab-style")
    pg.wait_for_timeout(250)
    pg.click("#fmt-bigger")
    pg.wait_for_timeout(350)


def test_a_plain_paste_is_not_linked_to_anything(open_deck):
    """The copy's size changes alone, and nothing changes the copy."""
    pg = open_deck(LINKED)
    _copy_box(pg, 2)
    _blank(pg)
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(450)
    assert _boxes(pg).count("Follower") == 2
    before = _sizes(pg)
    # the copy is what is selected after a paste
    _bigger(pg)
    after = _sizes(pg)
    changed = [a[0] for a, b in zip(after, before, strict=True) if a[1] != b[1]]
    assert changed == ["Follower"]          # one Follower: the copy


def test_a_right_click_offers_paste_with_links_and_it_keeps_them(open_deck):
    pg = open_deck(LINKED)
    _copy_box(pg, 2)
    _blank(pg)
    _right_click_page(pg)
    rows = dict(_rows(pg)) or {}
    assert "Paste with links" in " ".join(rows) or pg.evaluate(
        "[...document.querySelectorAll('.vw-opt')]"
        ".some(b=>b.textContent.trim()==='Paste with links'&&!b.disabled)")
    _press_row(pg, "Paste with links")
    assert _boxes(pg).count("Follower") == 2
    _bigger(pg)
    names = [n for n, _ in _sizes(pg)]
    after = dict(enumerate(s for _, s in _sizes(pg)))
    # the copy, its original and the leader move together; Alone does not
    assert len({after[i] for i, n in enumerate(names) if n != "Alone"}) == 1
    alone = [s for n, s in _sizes(pg) if n == "Alone"][0]
    assert alone != after[names.index("Leader")]


def test_paste_with_links_works_for_the_object_the_others_match(open_deck):
    """A copy of the matched object has a new name no link points at, so it
    would have arrived linked to nothing."""
    pg = open_deck(LINKED)
    _copy_box(pg, 1)
    _blank(pg)
    _right_click_page(pg)
    _press_row(pg, "Paste with links")
    assert _boxes(pg).count("Leader") == 2
    _bigger(pg)
    sizes = _sizes(pg)
    alone = [s for n, s in sizes if n == "Alone"][0]
    follower = [s for n, s in sizes if n == "Follower"][0]
    assert follower != alone


def test_paste_with_links_is_greyed_when_nothing_copied_has_links(open_deck):
    pg = open_deck(LINKED)
    _copy_box(pg, 3)
    _blank(pg)
    _right_click_page(pg)
    assert pg.evaluate(
        "[...document.querySelectorAll('.vw-opt')]"
        ".find(b=>b.textContent.trim()==='Paste with links').disabled")


def test_a_cut_object_pasted_with_links_is_the_same_object(open_deck):
    pg = open_deck(LINKED)
    _blank(pg)
    _click(pg, 1)
    pg.keyboard.press("Control+x")
    pg.wait_for_timeout(300)
    assert "Leader" not in _boxes(pg)
    _blank(pg)
    _right_click_page(pg)
    _press_row(pg, "Paste with links")
    assert "Leader" in _boxes(pg)
    _bigger(pg)
    sizes = _sizes(pg)
    assert [s for n, s in sizes if n == "Follower"][0] \
        != [s for n, s in sizes if n == "Alone"][0]


@pytest.mark.parametrize("slot", ["place"])
def test_paste_in_place_is_without_links_too(open_deck, slot):
    pg = open_deck(LINKED)
    _copy_box(pg, 2)
    _blank(pg)
    _right_click_page(pg)
    _press_row(pg, "Paste in place")
    before = _sizes(pg)
    _bigger(pg)
    changed = [a[0] for a, b in zip(_sizes(pg), before, strict=True) if a[1] != b[1]]
    assert changed == ["Follower"]


def test_paste_with_links_is_there_on_a_right_click_on_an_object(open_deck):
    pg = open_deck(LINKED)
    _copy_box(pg, 2)
    _blank(pg)
    _click(pg, 3)
    xy = pg.evaluate("(r=>[r.x+r.width/2,r.y+r.height/2])(document."
                     "querySelector('.annot-layer .an-item[data-idx=\"3\"]')"
                     ".getBoundingClientRect())")
    pg.mouse.click(*xy, button="right")
    pg.wait_for_timeout(300)
    assert pg.evaluate(
        "[...document.querySelectorAll('.vw-opt')]"
        ".some(b=>b.textContent.trim()==='Paste with links'&&!b.disabled)")
