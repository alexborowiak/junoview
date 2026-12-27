# ruff: noqa: F811
"""Point out, in Chromium against the real app: the pop-up that gives a
click its point (48s-point-out.js) and the picking of a part (48s2).

* a tile puts one on, on a click of its own; another tile changes it; one more
  is one more; each is a step to undo;
* the words, the cells, the bar, the symbol or the box that is picked, on the
  slide or while typing, on something turned as well;
* when it comes, how long it stays, its colour, line and side;
* a tile that is only pointed at leaves nothing behind;
* every way into it, the keyboard, and a low window.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_effects_in_a_browser import _look
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    _click,
    open_deck,
)
from test_motion_paths_in_a_browser import (
    _a,
    _deck,
    _next,
    _present,
    _sh,
    _shot,
    _tab,
    _undo,
)

WORDS = "Revenue grew in every region this year"
TEXT = {"k": "text", "oid": "t", "x": 6, "y": 8, "w": 70, "size": 5, "bg": 0,
        "text": WORDS}
TABLE = {"k": "table", "oid": "g", "x": 6, "y": 62, "w": 40, "h": 24,
         "rows": [["Region", "Sales"], ["North", "19"], ["South", "16"]]}
CHART = {"k": "chart", "oid": "c", "x": 54, "y": 48, "w": 40, "h": 44,
         "ct": "bar", "cats": ["Q1", "Q2", "Q3"],
         "series": [{"name": "North", "ys": [3, 5, 4]}]}
SHAPE = _sh(8, 30, 20, 20, oid="s")
T, S, G, C = range(4)

LAYER = "#deck-stage .annot-layer"
#: the pop-up as it reads: what is pointed out, what is lit, what is on it,
#: and its settings as {id: what each says}
POP = """()=>{const p=document.querySelector('#pto-pop');
  if(!p||p.hidden) return null;
  const V=e=>e.getClientRects().length>0,
    say=e=>(e.classList.contains('on')?'*':'')+e.textContent.trim();
  return {
    what:[...p.querySelectorAll('.pto-aim .cfg-chip')].filter(V).map(say),
    lit:[...p.querySelectorAll('.fx-tile.on')].map(b=>b.dataset.pto),
    tiles:[...p.querySelectorAll('.fx-tile')].filter(V).map(b=>b.dataset.pto),
    on:[...p.querySelectorAll('.pto-on .cfg-chip')].filter(V).map(say),
    set:Object.fromEntries([...p.querySelectorAll('.pto-set select,'
      +'.pto-set input')].filter(V).map(e=>[e.id.slice(4),e.selectedOptions
      ?e.selectedOptions[0].textContent:e.value]))};}"""


def _pop(pg):
    return pg.evaluate(POP)


def _slide(*more, **k):
    return _deck(TEXT, SHAPE, TABLE, CHART, *more, **k)


def _open(pg, i):
    _click(pg, i)
    _tab(pg, "animation")
    pg.click("#anim-point")
    pg.wait_for_timeout(250)
    return _pop(pg)


def _tile(pg, name, wait=250):
    """a tile pressed, by its own click: no pointer stays over it"""
    pg.evaluate("n=>document.querySelector('#pto-pop [data-pto=\"'+n+'\"]')"
                ".click()", name)
    pg.wait_for_timeout(wait)
    return _pop(pg)


def _choose(pg, sel, label):
    pg.select_option("#pto-" + sel, label=label)
    pg.wait_for_timeout(200)


def _marks(pg):
    """[kind, what it is on, its part, its click's order or None]"""
    return pg.evaluate("""()=>SemApp.deckPres().slides[0].annots
      .filter(a=>a.mk).map(a=>[a.mk.f,a.mk.on,a.mk.w||a.mk.c||a.mk.r||null,
        a.anim?a.anim.order||0:null])""")


def _orders(pg):
    return pg.evaluate("""()=>SemApp.deckPres().slides[0].annots
      .filter(a=>a.anim).map(a=>[a.oid||a.k,a.anim.order||0])""")


def _saved(pg):
    return pg.evaluate("JSON.stringify(SemApp.deckPres().slides[0].annots)")


def _rects(pg, i, sel):
    """where those elements in item i are on the screen: [x, y, w, h]"""
    return pg.evaluate(
        "([l,i,q])=>[...document.querySelector(l+' .an-item[data-idx=\"'+i+"
        "'\"]').querySelectorAll(q)].map(e=>{const r="
        "e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})",
        [LAYER, i, sel])


def _word(pg, i, w):
    """the middle of those words of text box i, and how wide they are"""
    return pg.evaluate("""([l,i,w])=>{
      const t=document.createTreeWalker(document.querySelector(
        l+' .an-item[data-idx="'+i+'"] .an-tx'),4);
      for(let n;n=t.nextNode();){const k=n.data.indexOf(w);
        if(k<0) continue;
        const r=document.createRange();r.setStart(n,k);r.setEnd(n,k+w.length);
        const b=r.getBoundingClientRect();
        return [b.x+b.width/2,b.y+b.height/2,b.width];}}""", [LAYER, i, w])


def _mark_box(pg):
    """the newest mark on the screen: [left, top, right, bottom]"""
    return pg.evaluate("""l=>{const r=[...document.querySelectorAll(
      l+' .an-mark')].pop().getBoundingClientRect();
      return [r.x,r.y,r.right,r.bottom]}""", LAYER)


def _press(pg, x, y):
    pg.mouse.move(x, y)
    pg.mouse.click(x, y)
    pg.wait_for_timeout(300)


def _drag(pg, a, b):
    pg.mouse.move(*a)
    pg.mouse.down()
    pg.mouse.move((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    pg.mouse.move(*b)
    pg.mouse.up()
    pg.wait_for_timeout(300)


# ---- Putting one on ------------------------------------------------------------

def test_a_tile_puts_one_on_and_another_changes_it(open_deck):
    pg = open_deck(_slide())
    got = _open(pg, S)
    assert got["what"] == ["*The whole shape", "Just a part\u2026"]
    assert got["lit"] == got["on"] == [] and got["set"] == {}
    # everything there is, but nothing a shape cannot have
    assert len(got["tiles"]) == 31 and "fc-run" not in got["tiles"]
    got = _tile(pg, "mk-circle")
    _shot(pg, "point_out")
    assert _marks(pg) == [["circle", "s", None, 0]]
    assert got["lit"] == ["mk-circle"]
    assert got["on"] == ["*Circle, click 1", "Another"]
    assert got["set"] == {"when": "On a click of its own",
                          "stay": "To the end of the slide",
                          "thick": "Medium"}
    # what is selected is still the shape, and the ribbon says what it has
    assert pg.evaluate("document.querySelector('.an-item.sel').dataset.idx"
                       ) == str(S)
    assert pg.text_content("#anim-point-say") == "Circle"
    # another tile in its place, of any of the three kinds, on its click
    assert _tile(pg, "mk-box")["lit"] == ["mk-box"]
    assert _marks(pg) == [["box", "s", None, 0]]
    assert _tile(pg, "fc-glow")["on"] == ["*Glow, click 1", "Another"]
    assert _marks(pg) == [] and _a(pg, S)["focus"] == {"at": 0, "fx": "glow"}
    got = _tile(pg, "mv-wobble", 900)
    assert got["on"] == ["*Wobble, click 1", "Another"]
    assert "focus" not in _a(pg, S)
    assert [p["eg"] for p in _a(pg, S)["paths"]] == ["wobble"]
    # each was one step
    pg.click("#pto-close")
    for want in (["glow"], ["box"], ["circle"], []):
        _undo(pg)
        a = _a(pg, S)
        assert ([a["focus"]["fx"]] if "focus" in a
                else [m[0] for m in _marks(pg)]) == want
        assert "paths" not in a


def test_another_is_one_more_and_remove_takes_one_off(open_deck):
    pg = open_deck(_slide())
    _open(pg, S)
    _tile(pg, "mk-circle")
    pg.click("#pto-another")
    assert _pop(pg)["lit"] == [] and _pop(pg)["set"] == {}
    got = _tile(pg, "fc-zoom")
    assert got["on"] == ["Circle, click 1", "*Zoom in, click 2", "Another"]
    assert got["set"]["stay"] == "Until the next click"
    # look at the first again: its settings are back
    pg.click(".pto-on .cfg-chip >> nth=0")
    pg.wait_for_timeout(200)
    got = _pop(pg)
    assert got["lit"] == ["mk-circle"] and "thick" in got["set"]
    pg.click("#pto-off")
    pg.wait_for_timeout(200)
    got = _pop(pg)
    # the other moves up a click, and nothing is looked at
    assert got["on"] == ["Zoom in, click 1"] and got["lit"] == []
    assert _marks(pg) == [] and _a(pg, S)["focus"]["at"] == 0
    _undo(pg)
    assert _marks(pg) == [["circle", "s", None, 0]]
    # the pop-up has followed
    assert _pop(pg)["on"] == ["Circle, click 1", "Zoom in, click 2"]


def test_it_comes_on_its_click_in_the_show(open_deck):
    pg = open_deck(_slide())
    _open(pg, S)
    _tile(pg, "mk-circle")
    pg.click("#pto-close")
    _present(pg)
    mark = "5"                                  # after the picture
    assert _look(pg)[0][mark] == 0
    _next(pg, wait=900)
    assert _look(pg)[0][mark] == 1
    _next(pg, "ArrowLeft", 300)
    assert _look(pg)[0][mark] == 0


# ---- Just a part of it ---------------------------------------------------------

def test_words_picked_while_typing(open_deck):
    pg = open_deck(_slide())
    _tab(pg, "animation")
    x, y, w = _word(pg, T, "every")
    pg.mouse.click(x, y)
    pg.wait_for_timeout(250)
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(300)
    pg.mouse.dblclick(x, y)                     # the word under the pointer
    pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=animation]')"
                ".click()")
    pg.click("#anim-point")
    pg.wait_for_timeout(300)
    got = _pop(pg)
    assert got["what"] == ["*\u201cevery\u201d", "The whole text box",
                           "Another part\u2026"]
    # it is shown on the slide, and a move is not for some of the words
    tint = pg.evaluate("(()=>{const r=document.querySelector('#deck-stage "
                       ".pto-it>span').getBoundingClientRect();"
                       "return [r.x+r.width/2,r.width]})()")
    x, y, w = _word(pg, T, "every")
    assert abs(tint[0] - x) < 3 and abs(tint[1] - w) < 6
    assert not [t for t in got["tiles"] if t.startswith("mv-")]
    got = _tile(pg, "mk-under", 900)
    assert _marks(pg) == [["under", "t", "every", 0]]
    assert got["on"][0] == "*Underline on \u201cevery\u201d, click 1"
    left, top, right, foot = _mark_box(pg)
    assert abs((left + right) / 2 - x) < 6 and abs(right - left - w) < 20
    assert y < foot < y + 40
    # all of it instead: the same mark goes there
    pg.click(".pto-aim .cfg-chip >> nth=1")
    pg.wait_for_timeout(300)
    assert _marks(pg) == [["under", "t", None, 0]]
    left, _, right, _ = _mark_box(pg)
    assert right - left > 3 * w


def test_the_bar_over_highlighted_words_has_it(open_deck):
    pg = open_deck(_slide())
    x, y, _ = _word(pg, T, "Revenue")
    pg.mouse.click(x, y)
    pg.wait_for_timeout(250)
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(300)
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(700)
    pg.click(".mini-point")
    pg.wait_for_timeout(300)
    assert _pop(pg)["what"][0] == "*\u201cRevenue\u201d"
    # the bar is out of the way, and is back with the pop-up shut
    assert not pg.is_visible(".mini-point")
    pg.click("#pto-close")
    pg.wait_for_timeout(300)
    assert pg.is_visible(".mini-point")


def test_a_word_or_several_picked_on_the_slide(open_deck):
    pg = open_deck(_slide())
    _open(pg, T)
    pg.click("#pto-part")
    pg.wait_for_timeout(250)
    # the pop-up is out of the way, and a line says what to do
    assert _pop(pg) is None
    assert pg.text_content("#pto-what") == (
        "Press a word, or drag over several")
    # Escape and Cancel bring it back as it was
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    assert _pop(pg)["what"] == ["*The whole text box", "Just a part\u2026"]
    assert not pg.is_visible("#ptobar")
    pg.click("#pto-part")
    pg.click("#pto-cancel")
    pg.wait_for_timeout(250)
    assert _pop(pg)["what"][0] == "*The whole text box"
    pg.click("#pto-part")
    x, y, _ = _word(pg, T, "grew")
    _press(pg, x, y)
    assert _pop(pg)["what"][0] == "*\u201cgrew\u201d"
    _tile(pg, "mk-hl")
    # one that is there goes to what is picked next
    pg.click("#pto-part")
    a, b = _word(pg, T, "every"), _word(pg, T, "region")
    _drag(pg, a[:2], b[:2])
    got = _pop(pg)
    assert got["what"][0] == "*\u201cevery region\u201d"
    assert _marks(pg) == [["hl", "t", "every region", 0]]
    assert not pg.is_visible("#ptobar")


def test_cells_picked_in_the_table_or_on_the_slide(open_deck):
    pg = open_deck(_slide())
    _tab(pg, "animation")
    cells = _rects(pg, G, "[data-r]")
    mid = [(x + w / 2, y + h / 2) for x, y, w, h in cells]
    _click(pg, G)
    pg.mouse.click(*mid[3])                     # the cell with 19 in it
    pg.wait_for_timeout(300)
    pg.click("#anim-point")
    pg.wait_for_timeout(300)
    assert _pop(pg)["what"] == ["*The cell \u201c19\u201d", "The whole table",
                                "Another part\u2026"]
    _tile(pg, "mk-circle", 900)
    assert _marks(pg) == [["circle", "g", [1, 1, 1, 1], 0]]
    left, top, right, foot = _mark_box(pg)
    x, y, w, h = cells[3]
    # round its number, not round the cell
    assert left < x + 12 and right < x + w and abs(
        (top + foot) / 2 - (y + h / 2)) < h / 2
    pg.click("#pto-another")
    pg.click("#pto-part")
    _drag(pg, mid[2], mid[5])
    assert _pop(pg)["what"][0] == "*The 4 cells"
    assert _tile(pg, "fc-spot")["on"][1] == (
        "*Blur the rest on cells, click 2")
    assert _a(pg, G)["focus"]["c"] == [1, 0, 2, 1]


def test_a_bar_a_symbol_and_a_box(open_deck):
    eq = {"k": "text", "oid": "q", "x": 40, "y": 28, "w": 40, "size": 5,
          "bg": 0, "text": "$$ a x + b $$", "maths": 1}
    pg = open_deck(_slide(eq))
    _open(pg, C)
    pg.click("#pto-part")
    pg.wait_for_timeout(250)
    assert pg.text_content("#pto-what").startswith("Press a bar")
    x, y, w, h = _rects(pg, C, "g[data-series] rect")[1]
    _press(pg, x + w / 2, y + h / 2)
    assert _pop(pg)["what"][0] == "*The part you picked"
    _tile(pg, "mk-box", 900)
    left, top, right, foot = _mark_box(pg)
    # round that bar, and only that one
    assert x - 20 < left < x and x + w < right < x + w + 20
    assert y - 20 < top < y and y + h < foot + 6
    pg.click("#pto-close")
    # a drag round some of a shape
    _open(pg, S)
    pg.click("#pto-part")
    x, y, w, h = pg.evaluate(
        "l=>{const r=document.querySelector(l+' .an-item[data-idx=\"1\"]')"
        ".getBoundingClientRect();return [r.x,r.y,r.width,r.height]}", LAYER)
    _drag(pg, (x + w / 4, y + h / 4), (x + w * 3 / 4, y + h / 2))
    _tile(pg, "fc-lens")
    assert _a(pg, S)["focus"]["r"] == pytest.approx([0.25, 0.25, 0.5, 0.25],
                                                    abs=0.02)
    # a press on it without a drag picks nothing, and it goes on
    pg.click("#pto-part")
    _press(pg, x + w / 2, y + h / 2)
    assert pg.is_visible("#ptobar")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert _a(pg, S)["focus"]["r"][0] == pytest.approx(0.25, abs=0.02)


def test_a_word_in_a_box_that_is_turned(open_deck):
    turned = {**TEXT, "oid": "u", "x": 30, "y": 34, "w": 40, "rot": 30,
              "text": "Tilted note to read"}
    pg = open_deck(_slide(turned))
    i = 4
    _open(pg, i)
    pg.click("#pto-part")
    pg.wait_for_timeout(250)
    x, y, _ = _word(pg, i, "note")
    pg.mouse.move(x, y)
    pg.wait_for_timeout(100)
    # what would be picked is turned with it
    assert "rotate(30deg)" in pg.evaluate(
        "document.querySelector('.pto-over .pto-it').style.transform")
    _press(pg, x, y)
    assert _pop(pg)["what"][0] == "*\u201cnote\u201d"
    _tile(pg, "mk-circle", 900)
    left, top, right, foot = _mark_box(pg)
    assert abs((left + right) / 2 - x) < 6 and abs((top + foot) / 2 - y) < 6
    m = pg.evaluate("SemApp.deckPres().slides[0].annots.filter(a=>a.mk)[0]")
    assert m["rot"] == 30


# ---- When it comes, and how it looks -------------------------------------------

def test_when_it_comes(open_deck):
    late = {**SHAPE, "anim": {"type": "fade", "order": 0}}
    other = {**CHART, "anim": {"type": "fade", "order": 1}}
    pg = open_deck(_deck(TEXT, late, TABLE, other))
    _open(pg, S)
    _tile(pg, "mk-circle")
    mark = 5                                    # after the picture
    opts = pg.evaluate("[...document.querySelectorAll('#pto-when option')]"
                       ".map(o=>o.textContent)")
    # never before the shape has come, so not from the start
    assert opts[:2] == ["On a click of its own", "After previous"]
    assert opts[2].startswith("When ") and opts[2].endswith(" arrives")
    assert len(opts) == 4
    _choose(pg, "when", opts[2])                # with the shape
    assert _orders(pg)[0] == ["s", 0] and _a(pg, mark)["anim"]["order"] == 0
    assert _pop(pg)["on"][0] == "*Circle, click 1"
    _choose(pg, "when", opts[3])                # with the chart
    assert _a(pg, mark)["anim"]["order"] == 1
    # by itself, after what is before it
    _choose(pg, "when", "After previous")
    assert _pop(pg)["set"]["wait"] == "1"
    a = _a(pg, mark)["anim"]
    assert a["order"] == 2 and a["after"] == 1
    pg.fill("#pto-wait", "2.5")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(200)
    assert _a(pg, mark)["anim"]["after"] == 2.5
    _choose(pg, "when", "On a click of its own")
    assert "after" not in _a(pg, mark)["anim"]


def test_a_mark_that_is_there_from_the_start(open_deck):
    pg = open_deck(_slide())
    _open(pg, S)
    _tile(pg, "mk-box")
    _choose(pg, "when", "There from the start")
    assert _marks(pg) == [["box", "s", None, None]]
    got = _pop(pg)
    assert got["on"] == ["*Box", "Another"]
    # it does not come, so it does not stay for so long either
    assert "stay" not in got["set"]
    # changed into another it is still there
    _tile(pg, "mk-under")
    assert _marks(pg) == [["under", "s", None, None]]
    _choose(pg, "when", "On a click of its own")
    assert _marks(pg) == [["under", "s", None, 0]]


def test_how_long_what_colour_how_thick_and_where(open_deck):
    pg = open_deck(_slide())
    _open(pg, S)
    _tile(pg, "mk-arrow", 900)
    mark = 5
    x0 = _mark_box(pg)
    _choose(pg, "stay", "For 2 clicks")
    assert _a(pg, mark)["mk"]["stay"] == 2
    _choose(pg, "stay", "To the end of the slide")
    assert "stay" not in _a(pg, mark)["mk"]
    _choose(pg, "thick", "Thick")
    assert _a(pg, mark)["sw"] == 6.5
    pg.click(".pto-col .qk-sw >> nth=2")
    pg.wait_for_timeout(200)
    assert _a(pg, mark)["color"] == "@calm"
    for side, k in (("Left", 0), ("Below", 1)):
        _choose(pg, "side", side)
        pg.wait_for_timeout(700)
        box = _mark_box(pg)
        assert box[k] < x0[k] if side == "Left" else box[k] > x0[k]
    # changed into a tick it keeps what a tick can have
    _tile(pg, "mk-tick", 900)
    a = _a(pg, mark)
    assert a["sw"] == 6.5 and a["mk"]["d"] == "b" and a["color"] == "@calm"
    # the next one has the colour and the line of the last of its kind
    pg.click("#pto-close")
    _open(pg, C)
    _tile(pg, "mk-tick", 700)
    assert _a(pg, 6)["sw"] == 6.5 and _a(pg, 6)["color"] == "@calm"


def test_a_colour_from_all_of_them_leaves_it_open(open_deck):
    pg = open_deck(_slide())
    _open(pg, S)
    _tile(pg, "mk-circle")
    pg.click("#pto-colours")
    pg.wait_for_timeout(300)
    assert pg.is_visible("#color-pop") and _pop(pg)
    pg.click("#color-pop .cp-tok[data-c='@quiet']")
    pg.wait_for_timeout(300)
    assert _a(pg, 5)["color"] == "@quiet"
    assert not pg.is_visible("#color-pop")
    assert _pop(pg)["lit"] == ["mk-circle"]
    # the colour is one of the swatches now, and the one that is on
    assert pg.evaluate("document.querySelector('.pto-col .qk-sw.on')"
                       ".dataset.c") == "@quiet"


# ---- Trying one ----------------------------------------------------------------

@pytest.mark.parametrize("tile,tried", [
    ("mk-circle", "document.querySelectorAll('.pto-ghost').length===1"),
    ("fc-spot", "/blur/.test(getComputedStyle(document.querySelector("
                "'.annot-layer .an-item[data-idx=\"0\"]')).filter)"),
    ("mv-shake", "document.querySelector('.annot-layer .an-item[data-idx="
                 "\"1\"]').getAnimations().length>0")])
def test_pointing_at_a_tile_shows_it_and_changes_nothing(open_deck, tile,
                                                         tried):
    pg = open_deck(_slide())
    _open(pg, S)
    was = _saved(pg)
    steps = "document.getElementById('dc-undo').disabled"
    assert pg.evaluate(steps)
    pg.hover(f"#pto-pop [data-pto={tile}]")
    pg.wait_for_function(tried)
    _shot(pg, "point_out_tried")
    pg.mouse.move(5, 5)
    pg.wait_for_timeout(1200)
    assert not pg.evaluate(tried)
    assert _saved(pg) == was and pg.evaluate(steps)
    assert pg.evaluate("l=>getComputedStyle(document.querySelector(l+' "
                       ".an-item[data-idx=\"1\"]')).filter", LAYER) == "none"


def test_the_one_tried_is_the_one_that_is_put_on(open_deck):
    """pressed while it is being tried: the same hand-drawn line"""
    pg = open_deck(_slide())
    _open(pg, S)
    pg.hover("#pto-pop [data-pto=mk-circle]")
    pg.wait_for_timeout(600)
    d = pg.evaluate("document.querySelector('.pto-ghost path').getAttribute("
                    "'d')")
    pg.click("#pto-pop [data-pto=mk-circle]")
    pg.wait_for_timeout(400)
    assert pg.evaluate("l=>document.querySelector(l+' .an-mark "
                       "path:not(.mk-hit)').getAttribute('d')", LAYER) == d
    assert pg.evaluate("document.querySelectorAll('.pto-ghost').length") == 0


# ---- The ways in ---------------------------------------------------------------

def test_from_the_menu_the_panel_and_the_mark_itself(open_deck):
    pg = open_deck(_slide())
    x, y, w, h = pg.evaluate(
        "l=>{const r=document.querySelector(l+' .an-item[data-idx=\"1\"]')"
        ".getBoundingClientRect();return [r.x,r.y,r.width,r.height]}", LAYER)
    pg.mouse.click(x + w / 2, y + h / 2)
    pg.mouse.click(x + w / 2, y + h / 2, button="right")
    pg.wait_for_timeout(300)
    pg.evaluate("[...document.querySelectorAll('button.vw-opt')].filter(b=>"
                "/^Point it out/.test(b.textContent.trim()))[0].click()")
    pg.wait_for_timeout(300)
    assert _pop(pg)["what"][0] == "*The whole shape"
    _tile(pg, "mk-circle", 900)
    pg.click("#pto-close")
    # a double-click on the mark: that one is looked at
    p = pg.evaluate("""l=>{const e=document.querySelector(l+
      ' .an-mark .mk-hit'),L=e.getTotalLength(),q=e.getPointAtLength(L*.3),
      m=e.getScreenCTM();
      return [q.x*m.a+q.y*m.c+m.e,q.x*m.b+q.y*m.d+m.f];}""", LAYER)
    pg.mouse.click(5, 300)
    pg.mouse.dblclick(*p)
    pg.wait_for_timeout(400)
    assert _pop(pg)["on"] == ["*Circle, click 1", "Another"]
    pg.keyboard.press("Escape")
    # the panel lists what there is; a press on one looks at it
    _click(pg, S)
    _tab(pg, "animation")
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_timeout(250)
    pg.evaluate("document.getElementById('animpane-tab-cfg').click()")
    pg.wait_for_timeout(250)
    chips = ("[...document.querySelectorAll('#animpane-cfg .cfg-chip')]"
             ".filter(b=>/^(Circle|Another|Point it out)/.test("
             "b.textContent.trim()))")
    assert pg.evaluate(chips + ".map(b=>b.textContent.trim())") == [
        "Circle, click 1", "Circle", "Another\u2026"] or pg.evaluate(
        chips + ".map(b=>b.textContent.trim())") == [
        "Circle, click 1", "Another\u2026", "Circle"]
    pg.evaluate(chips + "[0].click()")
    pg.wait_for_timeout(300)
    assert _pop(pg)["lit"] == ["mk-circle"]
    # the panel draws itself again as it is used, and its button still
    # shuts it
    _tile(pg, "mk-box")
    assert _pop(pg)["lit"] == ["mk-box"]
    pg.click("#cfg-point")
    pg.wait_for_timeout(250)
    assert _pop(pg) is None


def test_with_several_selected(open_deck):
    pg = open_deck(_slide())
    _click(pg, S)
    x, y, _ = _word(pg, T, "grew")
    pg.keyboard.down("Shift")
    pg.mouse.click(x, y)
    pg.keyboard.up("Shift")
    pg.wait_for_timeout(250)
    _tab(pg, "animation")
    pg.click("#anim-point")
    pg.wait_for_timeout(250)
    # no part of several
    assert pg.evaluate("[...document.querySelectorAll('.pto-aim')]"
                       ".every(e=>e.hidden)")
    got = _tile(pg, "mk-under", 700)
    # a line under each, on one click, looked at and changed as one
    assert sorted(m[1] for m in _marks(pg)) == ["s", "t"]
    assert {m[3] for m in _marks(pg)} == {0}
    assert got["on"] == ["*Underline, click 1", "Another"]
    _tile(pg, "mk-circle", 700)
    m = _marks(pg)                              # one round both
    assert len(m) == 1 and sorted(m[0][1]) == ["s", "t"]


def test_not_on_a_board_or_with_nothing_selected(open_deck):
    pg = open_deck(_slide())
    _tab(pg, "animation")
    assert pg.evaluate("document.getElementById('anim-point').disabled")
    _open(pg, S)
    # another slide's object is not this one's: it shuts with the selection
    pg.click("#pto-close")
    assert _pop(pg) is None
    assert pg.evaluate("document.querySelectorAll('#deck-stage .pto-it')"
                       ".length") == 0


# ---- The keyboard, and a low window --------------------------------------------

def test_the_keys(open_deck):
    pg = open_deck(_slide())
    _click(pg, S)
    _tab(pg, "animation")
    pg.focus("#anim-point")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)

    def on():
        return pg.evaluate("document.activeElement.dataset.pto"
                           "||document.activeElement.id"
                           "||document.activeElement.textContent.trim()")
    assert on() == "mk-circle"
    seen = []
    for k in ("ArrowRight", "ArrowDown", "ArrowDown", "ArrowUp", "ArrowLeft"):
        pg.keyboard.press(k)
        pg.wait_for_timeout(60)
        seen.append(on())
    assert seen == ["mk-under", "mk-wrong", "fc-glow", "mk-wrong", "mk-tick"]
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(400)
    assert _marks(pg)[0][0] == "tick" and on() == "mk-tick"
    # Tab goes on from the tiles to what is on it and its settings
    pg.keyboard.press("Tab")
    assert on() == "Tick, click 1"
    # Escape shuts it, and the keyboard is back where it was opened
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert _pop(pg) is None and on() == "anim-point"


def test_in_a_low_window_nothing_is_cut_off(open_deck):
    pg = open_deck(_slide())
    pg.set_viewport_size({"width": 1100, "height": 560})
    pg.wait_for_timeout(400)
    _open(pg, S)
    _tile(pg, "mk-tick", 700)
    got = pg.evaluate("""()=>{const p=document.querySelector('#pto-pop'),
      r=p.getBoundingClientRect(),l=p.querySelector('.fxp-list'),
      b=document.querySelector('#pto-off').getBoundingClientRect();
      return {top:r.top,foot:r.bottom,h:innerHeight,off:b.bottom,
        more:l.classList.contains('more-b'),scrolls:l.scrollHeight>
        l.clientHeight+6,tall:l.clientHeight};}""")
    assert got["top"] >= 0 and got["foot"] <= got["h"]
    assert got["off"] <= got["foot"]            # Remove is in reach
    assert got["more"] == got["scrolls"] and got["tall"] > 80
    # and the last tile can be come to
    pg.evaluate("document.querySelector('#pto-pop [data-pto=mv-dim]')"
                ".scrollIntoView({block:'nearest'})")
    pg.wait_for_timeout(150)
    assert pg.evaluate("""()=>{const l=document.querySelector(
      '#pto-pop .fxp-list'),a=l.getBoundingClientRect(),b=document
      .querySelector('#pto-pop [data-pto=mv-dim]').getBoundingClientRect();
      return b.bottom<=a.bottom+1&&!l.classList.contains('more-b');}""")
