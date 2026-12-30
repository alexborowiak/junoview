# ruff: noqa: F811
"""The bar stays while the words are selected and comes up for a whole text
box, and pasted words bring no lines with them.

Pasting text into a text box must not pad it with extra lines on either
side. The small text adjuster pop-up (bold, highlight, etc.) stays after
applying a change until text is no longer selected, and appears when the
whole text box is selected as well as when individual text is.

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

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 40, "w": 20, "h": 35.56, "src": SQUARE},
    {"k": "text", "x": 10, "y": 30, "w": 40, "size": 3,
     "text": "Plain words here"}]}]
TX = "document.querySelector('.annot-layer .an-item[data-idx=\"1\"] .an-tx')"


def _bar(pg):
    return pg.evaluate("(e=>!!e&&!e.hidden&&e.getClientRects().length>0)"
                       "(document.getElementById('mini-tb'))")


def _word(pg):
    """Into the box, with its first word highlighted."""
    _blank(pg)
    _click(pg, 1)
    _click(pg, 1)
    pg.evaluate(
        "(t=>{const w=document.createTreeWalker(t,NodeFilter.SHOW_TEXT),"
        "n=w.nextNode(),r=document.createRange();r.setStart(n,0);"
        "r.setEnd(n,5);const s=getSelection();s.removeAllRanges();"
        "s.addRange(r);})(" + TX + ")")
    pg.wait_for_timeout(400)
    assert _bar(pg)


def _still_there(pg):
    assert _bar(pg)
    assert pg.evaluate("String(getSelection())") == "Plain"
    assert pg.evaluate("document.activeElement.isContentEditable")


@pytest.mark.parametrize("cls,tag", [("mini-b", "<b>"), ("mini-i", "<i>"),
                                     ("mini-u", "<u>")])
def test_a_press_leaves_the_bar_and_the_words_selected(open_deck, cls, tag):
    pg = open_deck(DECK)
    _word(pg)
    pg.click(f"#mini-tb .{cls}")
    pg.wait_for_timeout(500)
    _still_there(pg)
    assert tag in pg.evaluate(TX + ".innerHTML")
    # two in a row, which is why it has to stay
    pg.click("#mini-tb .mini-s")
    pg.wait_for_timeout(400)
    _still_there(pg)
    # and what it did is kept when the box is left
    _blank(pg)
    assert tag in pg.evaluate(TX + ".innerHTML")
    assert "<s>" in pg.evaluate(TX + ".innerHTML")
    assert not _bar(pg)


def test_highlight_and_colour_leave_it_there_too(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    pg.click("#mini-highlight")
    pg.click("#fmt-txcol-menu .sw[data-c='#e5484d']")
    pg.wait_for_timeout(500)
    _still_there(pg)
    assert "data-hl" in pg.evaluate(TX + ".innerHTML")
    pg.click("#mini-tb .mini-swb")
    pg.wait_for_timeout(400)
    _still_there(pg)
    pg.click("#mini-tb .mini-szb:last-of-type")
    pg.wait_for_timeout(400)
    assert _bar(pg)
    assert pg.evaluate("document.activeElement.isContentEditable")


def test_a_caret_keeps_it_for_the_box_and_leaving_puts_it_away(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    pg.keyboard.press("End")                     # a caret, and no run
    pg.wait_for_timeout(300)
    assert _bar(pg)
    _blank(pg)
    assert not _bar(pg)


def test_a_box_selected_brings_it_up_for_the_whole_box(open_deck):
    """A text box clicked brings the bar up for all of its words, as
    highlighted words bring it up for theirs."""
    pg = open_deck(DECK)
    _click(pg, 1)
    pg.wait_for_timeout(300)
    assert _bar(pg)
    _blank(pg)
    assert not _bar(pg)
    _word(pg)
    assert _bar(pg)
    _blank(pg)
    assert not _bar(pg)


def test_every_layout_opens_over_the_bar(open_deck):
    """The window with all the layouts opens over the bar of the selected
    text box, and over the foot of the ribbon, as the ribbon's menus do:
    every one can be seen and pressed."""
    pg = open_deck(DECK)
    _click(pg, 1)
    pg.wait_for_timeout(300)
    assert _bar(pg)
    pg.evaluate("document.getElementById('rbn-tab-home').click()")
    pg.wait_for_timeout(300)
    pg.click("#layout-strip-more")
    pg.wait_for_timeout(300)
    got = pg.evaluate("""()=>{
      const all=document.getElementById('layout-strip-all'),
        bar=document.getElementById('mini-tb'),a=all.getBoundingClientRect(),
        b=bar.getBoundingClientRect(),
        own=(x,y)=>all.contains(document.elementFromPoint(x,y)),
        mid=e=>{const r=e.getBoundingClientRect();
          return [r.left+r.width/2,r.top+r.height/2];},
        tiles=[...all.querySelectorAll('.dbtn.lay')].filter(t=>t.offsetWidth);
      return {over:!bar.hidden&&b.left<a.right&&b.right>a.left
          &&b.top<a.bottom&&b.bottom>a.top,
        tiles:tiles.length,hid:tiles.filter(t=>!own(...mid(t))).length,
        edge:own(a.left+a.width/2,a.top+3)};}""")
    assert got["over"] and got["tiles"] > 8
    assert got["hid"] == 0 and got["edge"]
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert not pg.is_visible("#layout-strip-all") and _bar(pg)


def test_it_stays_clear_of_the_story(open_deck):
    """The story lies between the ribbon and the slide, and its buttons are
    for the object that is picked: the bar of a box high on the slide goes
    under the box, not over them."""
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 70, "y": 40, "w": 20, "h": 35.56, "src": SQUARE,
         "anim": {"type": "fade", "order": 1}},
        {"k": "text", "x": 10, "y": 20, "w": 40, "size": 3, "text": "High"}]}])
    pg.evaluate("document.getElementById('rbn-tab-animation').click()")
    pg.wait_for_timeout(200)
    pg.evaluate("[...document.querySelectorAll('#edit-tools button')]"
                ".find(b=>b.textContent.trim()==='Story').click()")
    pg.wait_for_selector(".story-strip")
    # (the story's cards are small copies of the slide)
    pg.click('#deck-stage .annot-layer .an-item[data-idx="1"]')
    pg.wait_for_timeout(400)
    assert _bar(pg)
    got = pg.evaluate("""()=>{
      const r=s=>document.querySelector(s).getBoundingClientRect(),
        s=r('.story-strip'),b=r('#mini-tb'),
        o=r('#deck-stage .annot-layer .an-item.sel');
      return {strip:s.bottom,bar:b.top,box:o.bottom,
        room:o.top-b.height-10,ribbon:r('#edit-tools').bottom};}""")
    # above the box there is room under the ribbon, and none under the story
    assert got["ribbon"] + 4 < got["room"] < got["strip"]
    assert got["bar"] >= got["box"] > got["strip"]


def test_it_stands_aside_for_a_picture_but_not_a_caret(open_deck):
    pg = open_deck(DECK)
    _click(pg, 0)                                # a picture
    pg.wait_for_timeout(300)
    assert not _bar(pg)
    # into the box with a caret: the bar is the whole box's
    _click(pg, 1)
    _click(pg, 1)
    pg.wait_for_timeout(300)
    assert _bar(pg)


def test_presenting_takes_it_away(open_deck):
    pg = open_deck(DECK)
    _word(pg)
    assert _bar(pg)
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(600)
    assert not _bar(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)


def _paste(pg, html, plain):
    """A paste as the box receives one: what it handles it says so, and
    the browser's own insert is what it must not be left to."""
    return pg.evaluate(
        "(([h,p])=>{const dt=new DataTransfer();"
        "if(h) dt.setData('text/html',h);dt.setData('text/plain',p);"
        "const t=" + TX + ",s=getSelection();"
        "s.selectAllChildren(t);s.collapseToEnd();"
        "const e=new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,"
        "cancelable:true});const left=t.dispatchEvent(e);"
        "return {handled:!left,paras:[...t.querySelectorAll('.an-p')]"
        ".map(q=>q.textContent)}})", [html, plain])


ONE = ["Plain words herePasted words"]


@pytest.mark.parametrize("html,plain", [
    ("<p>Pasted words</p>", "Pasted words"),
    ("<meta charset='utf-8'><p style='margin:0'><span>Pasted words</span></p>",
     "Pasted words"),
    ("<div>Pasted words</div>", "Pasted words"),
    ("<span>Pasted words</span><br>", "Pasted words\n"),
    ("<br><span>Pasted words</span><br>", "\nPasted words\n"),
    ("<p></p><p>Pasted words</p><p>&nbsp;</p>", "\nPasted words\n\n "),
    ("<p><br></p><p>Pasted words</p><p><br></p>", "\n\nPasted words\n\n"),
    ("<!--StartFragment--><p class=MsoNormal>Pasted words<o:p></o:p></p>"
     "<!--EndFragment-->", "Pasted words"),
    ("", "Pasted words\n"),
    ("", "\n\nPasted words\n\n"),
])
def test_one_paragraph_joins_the_line_with_no_lines_round_it(open_deck, html,
                                                             plain):
    pg = open_deck(DECK)
    _click(pg, 1)
    _click(pg, 1)
    got = _paste(pg, html, plain)
    assert got["handled"]
    assert got["paras"] == ONE


def test_several_paragraphs_lose_their_blank_ends_and_keep_their_gaps(
        open_deck):
    pg = open_deck(DECK)
    _click(pg, 1)
    _click(pg, 1)
    got = _paste(pg, "<p><br></p><p>Line one</p><p><br></p><p>Line two</p>"
                     "<p><br></p>", "\nLine one\n\nLine two\n")
    assert got["paras"] == ["Plain words hereLine one", "", "Line two"]


def test_a_paste_into_an_empty_box_is_the_words_alone(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 70, "y": 40, "w": 20, "h": 35.56, "src": SQUARE},
        {"k": "text", "x": 10, "y": 30, "w": 40, "size": 3, "text": ""}]}])
    _click(pg, 1)
    _click(pg, 1)
    got = _paste(pg, "<p>Pasted words</p><p><br></p>", "Pasted words\n\n")
    assert got["paras"] == ["Pasted words"]


def test_a_single_line_of_plain_text_is_still_the_browser_s(open_deck):
    pg = open_deck(DECK)
    _click(pg, 1)
    _click(pg, 1)
    assert _paste(pg, "", "Pasted words")["handled"] is False
