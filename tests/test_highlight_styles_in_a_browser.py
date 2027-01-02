# ruff: noqa: F811
"""A highlight's style, put on and changed from the Format panel in Chromium.

What only a page can show: one span round words that are bold in the middle,
a link that is not cut in two, a slider that is one step of undo, and words
that can still be read on a dark slide. What is kept and what is drawn is in
test_highlight_styles.py.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    _click,
    open_deck,
)

TX = "document.querySelector('.annot-layer .an-item[data-idx=\"{}\"] .an-tx')"
SEC = ".fmp-sec[data-sec=highlight]"


def _box(y, html, **more):
    return {"k": "text", "x": 8, "y": y, "w": 80, "size": 4, "bg": 0,
            "text": "words", "html": html, **more}


PIC = {"k": "image", "x": 4, "y": 80, "w": 8, "h": 14.2, "src": SQUARE}
DECK = [{"layout": "blank", "sid": "s0", "annots": [
    _box(10, "<p>The <b>bold</b> and plain words</p>"),
    _box(40, "<p>Read <a href=\"https://example.org/\">this page</a> "
             "first</p>"), PIC]}]


def _mark(pg, i, start, end):
    """Into box i, with these of its letters selected."""
    _blank(pg)
    _click(pg, i)
    _click(pg, i)
    pg.evaluate("""([i,a,b])=>{const t=document.querySelector(
      '.annot-layer .an-item[data-idx="'+i+'"] .an-tx');
      const w=document.createTreeWalker(t,NodeFilter.SHOW_TEXT),
        r=document.createRange();let n,at=0;
      while(n=w.nextNode()){const l=n.length;
        if(a>=at&&a<=at+l) r.setStart(n,a-at);
        if(b>=at&&b<=at+l){r.setEnd(n,b-at);break;}
        at+=l;}
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""",
                [i, start, end])
    pg.wait_for_timeout(300)


def _panel(pg):
    if not pg.evaluate("(e=>!!e&&!e.hidden)(document.getElementById"
                       "('fmtpane'))"):
        pg.click('.pane-tab[data-pane="fmtpane"]')
    pg.wait_for_timeout(200)
    if pg.get_attribute(SEC + ">.fmp-h", "aria-expanded") != "true":
        pg.click(SEC + ">.fmp-h")
    pg.wait_for_timeout(200)


def _look(pg, name):
    xy = pg.evaluate("""([sec,name])=>{const b=[...document.querySelectorAll(
      sec+' [aria-label="Highlight style"] button')].find(
        b=>b.querySelector('.fmp-name').textContent===name);
      b.scrollIntoView({block:'center'});const r=b.getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2];}""", [SEC, name])
    pg.mouse.click(*xy)
    pg.wait_for_timeout(250)


def _high(pg, i=0):
    """[words, style, is it drawn, how many bold pieces] of each highlight in
    box i."""
    return pg.evaluate("[..." + TX.format(i) + ".querySelectorAll('[data-hl]')]"
                       ".map(e=>[e.textContent,JSON.parse(e.getAttribute("
                       "'data-hs')||'{}'),e.classList.contains('hl-fx'),"
                       "e.querySelectorAll('b').length])")


def _ink(pg):
    return pg.evaluate("getComputedStyle(" + TX.format(0)
                       + ".querySelector('[data-hl]')).color")




def _undo(pg, n=1):
    for _ in range(n):
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(150)


def test_one_highlight_round_words_that_change_in_the_middle(open_deck):
    pg = open_deck(DECK)
    _mark(pg, 0, 0, 14)
    _panel(pg)
    _look(pg, "Pen")
    got = _high(pg)
    # one span, round the bold, so its ends are the words' own ends
    assert [x[0] for x in got] == ["The bold and p"]
    assert got[0][1]["k"] == "pen" and got[0][2] and got[0][3] == 1
    # still selected, and the panel says what it is
    assert pg.evaluate("String(getSelection())") == "The bold and p"
    assert pg.evaluate("[...document.querySelectorAll('" + SEC +
                       " [aria-label=\"Highlight style\"] "
                       "[aria-pressed=true] .fmp-name')]"
                       ".map(e=>e.textContent)") == ["Pen"]
    # the same when the box has been left, and read again from what is kept
    _blank(pg)
    assert [x[0] for x in _high(pg)] == ["The bold and p"]
    _mark(pg, 0, 0, 14)
    _look(pg, "None")
    assert _high(pg) == []
    assert "<b>bold</b>" in pg.evaluate(TX.format(0) + ".innerHTML")


def test_a_link_is_not_cut_in_two(open_deck):
    pg = open_deck(DECK)
    _mark(pg, 1, 2, 9)          # "ad this", into the link
    _panel(pg)
    _look(pg, "Underline")
    html = pg.evaluate(TX.format(1) + ".innerHTML")
    assert html.count("<a ") == 1
    assert pg.evaluate(TX.format(1) + ".textContent") == "Read this page first"
    assert "".join(x[0] for x in _high(pg, 1)) == "ad this"


def _slider(pg, name):
    return pg.evaluate("""([sec,name])=>{const s=[...document.querySelectorAll(
      sec+' input[type=range]')].find(e=>(e.getAttribute('aria-label')||'')
        .indexOf(name)>=0||(e.closest('.fx-row,.fmp-row,label')||e)
        .textContent.indexOf(name)>=0);
      s.scrollIntoView({block:'center'});const r=s.getBoundingClientRect();
      return [r.x,r.y+r.height/2,r.width];}""", [SEC, name])


def test_a_slider_is_one_step_of_undo_and_new_words_keep_the_style(open_deck):
    pg = open_deck(DECK)
    _mark(pg, 0, 0, 8)
    _panel(pg)
    _look(pg, "Marker")
    was = _high(pg)[0][1]
    x, y, w = _slider(pg, "Thickness")
    pg.mouse.move(x + w * .6, y)
    pg.mouse.down()
    for k in range(5, 1, -1):
        pg.mouse.move(x + w * k / 10, y)
        pg.wait_for_timeout(40)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    thin = _high(pg)[0][1]
    assert thin.get("t", 100) < was.get("t", 100) - 20
    # typed inside it: in the same highlight
    _mark(pg, 0, 7, 7)
    pg.keyboard.type("er")
    pg.wait_for_timeout(200)
    assert [x[0] for x in _high(pg)] == ["The bolerd"]
    _undo(pg, 1)
    assert [x[:2] for x in _high(pg)] == [["The bold", thin]]
    _undo(pg, 1)
    assert [x[:2] for x in _high(pg)] == [["The bold", was]]
    _undo(pg, 1)
    assert _high(pg) == []


def test_words_on_a_dark_slide_can_be_read(open_deck):
    dark = [{**DECK[0], "bg": "#101820"}]
    pg = open_deck(dark)
    _mark(pg, 0, 0, 8)
    _panel(pg)
    _look(pg, "Marker")
    assert _ink(pg) == "rgb(22, 34, 44)"
    # and a line under them leaves them as they were
    _look(pg, "Wavy")
    assert _ink(pg) != "rgb(22, 34, 44)"


def test_a_selected_box_changes_all_of_its_highlights(open_deck):
    m = ("<span data-hl=\"1\" style=\"background-color:#fff176\">{}</span>")
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        _box(10, "<p>" + m.format("One") + " and " + m.format("two")
             + "</p>"), PIC]}])
    _blank(pg)
    _click(pg, 0)
    _panel(pg)
    _look(pg, "Outline")
    got = _high(pg)
    assert [(x[0], x[1]["k"]) for x in got] == [("One", "box"),
                                                ("two", "box")]
    # a click away, and back to the file: it is what was written
    _blank(pg)
    assert [(x[0], x[1]["k"]) for x in _high(pg)] == [("One", "box"),
                                                      ("two", "box")]


@pytest.mark.parametrize("door", ["#fmt-txcol-btn", "#mini-tb"])
def test_the_highlight_menus_lead_to_the_styles(open_deck, door):
    """The way there is in sight when the menu opens, on a laptop too."""
    pg = open_deck(DECK)
    pg.set_viewport_size({"width": 1366, "height": 657})
    pg.wait_for_timeout(300)
    _mark(pg, 0, 0, 8)
    if door == "#mini-tb":
        pg.click("#mini-highlight")
    else:
        pg.click("#rbn-tab-style")
        pg.wait_for_timeout(200)
        pg.click(door)
        pg.wait_for_timeout(200)
        pg.evaluate("[...document.querySelectorAll('#fmt-txcol-menu button')]"
                    ".find(b=>b.textContent.trim()==='Highlight').click()")
    pg.wait_for_timeout(250)
    assert pg.evaluate("(()=>{const r=e=>document.querySelector(e)"
                       ".getBoundingClientRect();return r('.hl-styles').bottom"
                       "<=r('#fmt-txcol-menu').bottom})()")
    pg.click(".hl-styles")
    pg.wait_for_timeout(300)
    assert pg.get_attribute(SEC + ">.fmp-h", "aria-expanded") == "true"
    assert pg.evaluate("String(getSelection())") == "The bold"
    assert json.dumps(_high(pg)) == "[]"


def test_paint_style_takes_the_highlight_and_the_effects(open_deck):
    """The words painted get the highlight, its style and the effects of the
    ones pointed at, and lose their own; one undo takes it all back."""
    glow = json.dumps({"tgl": {"b": 12, "a": 0.9, "c": "#ff4fd8"}},
                      separators=(",", ":")).replace('"', "&quot;")
    pen = json.dumps({"k": "pen", "c": "#ffe066"},
                     separators=(",", ":")).replace('"', "&quot;")
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        _box(8, f'The <span data-hl="1" data-hs="{pen}" style="'
                f'background-color:#ffe066"><span data-tfx="{glow}">first'
                '</span></span> line'),
        _box(40, 'One <span data-hl="1" style="background-color:#aaffaa">'
                 "four</span> five"), PIC]}])
    _mark(pg, 0, 4, 9)
    pg.click("#rbn-tab-home")
    pg.click("#hm-copylook")
    _mark(pg, 1, 4, 8)
    pg.evaluate("document.querySelector('.annot-layer').dispatchEvent("
                "new MouseEvent('mouseup',{bubbles:true}))")
    pg.wait_for_timeout(300)
    (words, style, drawn, _bold), = _high(pg, 1)
    assert (words, style["k"], style["c"], drawn) == (
        "four", "pen", "#ffe066", True)
    assert pg.evaluate("[...document.querySelectorAll('.annot-layer "
                       "[contenteditable=true] [data-tfx]')].map(e=>"
                       "[e.textContent,JSON.parse(e.dataset.tfx).tgl.b])"
                       ) == [["four", 12]]
    _undo(pg)
    assert pg.evaluate("document.querySelectorAll('.annot-layer "
                       "[contenteditable=true] [data-tfx]').length") == 0
