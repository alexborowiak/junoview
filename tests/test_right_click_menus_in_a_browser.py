# ruff: noqa: F811
"""The right-click menus of a slide are lists: one row a line, an icon, a
name, its keys at the right and a tick on what is on.

What is wanted less often stands behind a row that opens its list beside it,
under the mouse or with the arrow keys. No button is stretched, no row has a
heading to itself, and the menu is read whole wherever it was opened. A
right-click and a double-click on the bare page open one menu, things to add
first.

The browser half is opt-in like every Chromium check
(``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import re

import pytest

from decks_browser_helpers import menu_row, menu_rows, menu_ticks
from junoview import assets
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    _click,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 62, "w": 10, "h": 17, "src": SQUARE},
    {"k": "text", "x": 5, "y": 75, "w": 40, "h": 10, "html": "Hello there"},
    {"k": "table", "x": 5, "y": 20, "w": 40,
     "rows": [["Name", "Value"], ["alpha", "1"], ["beta", "2"]]},
    {"k": "rect", "x": 88, "y": 5, "w": 10, "h": 17, "fillc": "#2f7f6f"}]},
    {"layout": "blank", "sid": "s1", "annots": []}]
PICTURE, WORDS, TABLE, SHAPE = range(4)


def _item(i):
    return f'.annot-layer .an-item[data-idx="{i}"]'


def _middle(pg, css):
    return pg.evaluate("c=>{const r=document.querySelector(c)"
                       ".getBoundingClientRect();"
                       "return [r.x+r.width/2,r.y+r.height/2]}", css)


def _page_at(pg, fx, fy):
    return pg.evaluate("([a,b])=>{const r=document.querySelector("
                       "'.annot-layer').getBoundingClientRect();"
                       "return [r.x+r.width*a,r.y+r.height*b]}", [fx, fy])


def _open(pg, i=None, at=(.5, .55)):
    """The menu of object `i`, or of the bare page at a place on it."""
    pg.mouse.click(*(_page_at(pg, *at) if i is None
                     else _middle(pg, _item(i))), button="right")
    pg.wait_for_selector("#canvas-menu")
    pg.wait_for_timeout(200)


#: rows in sight, level by level, with their boxes; headings and lines
SEEN = """()=>{
  const out={menus:[],heads:[],h:innerHeight,
    w:document.documentElement.clientWidth};
  for(const m of document.querySelectorAll('#canvas-menu,.cm-fly')){
    if(m.hidden||!m.getClientRects().length) continue;
    const r=m.getBoundingClientRect();
    out.menus.push({id:m.id||m.getAttribute('aria-label'),
      l:r.left,t:r.top,r:r.right,b:r.bottom,sh:m.scrollHeight,
      ch:m.clientHeight,
      rows:[...m.children].filter(e=>e.classList.contains('vw-opt')).map(b=>{
        const q=b.getBoundingClientRect(),c=getComputedStyle(b);
        return {t:b.querySelector('.cm-w').textContent,y:Math.round(q.top),
          h:q.height,l:Math.round(q.left),r:Math.round(q.right),
          box:parseFloat(c.borderTopWidth)>0
            &&c.borderTopColor!=='rgba(0, 0, 0, 0)',
          cut:b.scrollWidth>b.clientWidth+1};}),
      heads:[...m.children].map((e,i,l)=>{
        if(!e.classList.contains('hd-lab')||e.hasAttribute('data-sel'))
          return null;
        let n=0;
        for(let k=i+1;l[k]&&!l[k].matches('.cm-line,.hd-lab');k++) n++;
        return [e.textContent,n];}).filter(Boolean)});
  }
  return out;}"""


def _flys(pg):
    return pg.evaluate("[...document.querySelectorAll('#canvas-menu>.cm-flyt "
                       ".cm-w')].map(e=>e.textContent)")


def test_every_button_a_row_of_the_page_menu_presses_is_there():
    html = assets.deck_html()
    src = assets.deck_js()
    body = src.split("  function openPageMenu(")[1].split("\n  }\n")[0] \
        + src.split("  function cmPageOwn(")[1].split("\n  }\n")[0]
    doors = re.findall(r"door\('#([a-z0-9-]+)'\)", body) \
        + re.findall(r"lit\('[^']*','[^']*','#([a-z0-9-]+)'", body)
    assert len(doors) > 15
    for door in doors:
        assert f'id="{door}"' in html, door


def test_menus_keep_inside_the_width_you_can_see():
    out = assets.deck_js()
    assert "(document.body&&document.body.clientWidth)||Infinity);" in out
    assert "menu.style.left=Math.max(8,Math.min(r.left,vw-mw-8))+'px';" in out


@pytest.mark.parametrize("what", [PICTURE, WORDS, TABLE, SHAPE, None])
def test_a_menu_is_one_plain_list(open_deck, what):
    pg = open_deck(DECK)
    _blank(pg)
    _open(pg, what)
    for fly in [None, *_flys(pg)]:
        if fly:
            menu_row(pg, fly, press=False)
            pg.wait_for_timeout(300)
        for m in pg.evaluate(SEEN)["menus"]:
            rows = m["rows"]
            # a row a line, all of one height, each the menu's own width
            assert len({r["y"] for r in rows}) == len(rows), m
            assert max(r["h"] for r in rows) < 30, m
            assert len({(r["l"], r["r"]) for r in rows}) == 1, m
            assert not any(r["box"] or r["cut"] for r in rows), m
            # a heading is over several rows or it is not there
            assert all(n > 1 for _, n in m["heads"]), m
            # as wide as its longest row
            assert m["r"] - m["l"] < 380, m


@pytest.mark.parametrize("height", [820, 700])
def test_a_menu_is_read_whole_wherever_it_opens(open_deck, height):
    pg = open_deck(DECK)
    pg.set_viewport_size({"width": 1300, "height": height})
    pg.wait_for_timeout(500)
    for what, at in ((None, (.5, .95)), (None, (.97, .1)), (None, (.3, .5)),
                     (PICTURE, None), (WORDS, None), (TABLE, None),
                     (SHAPE, None)):
        pg.keyboard.press("Escape")
        pg.keyboard.press("Escape")
        _open(pg, what, at)
        for fly in [None, *_flys(pg)]:
            if fly:
                menu_row(pg, fly, press=False)
                pg.wait_for_timeout(300)
            seen = pg.evaluate(SEEN)
            assert len(seen["menus"]) == (2 if fly else 1), (what, fly)
            for m in seen["menus"]:
                assert m["sh"] <= m["ch"] + 1, (what, fly, m)
                assert m["t"] >= 4 and m["b"] <= seen["h"] - 4, (what, fly, m)
                assert m["l"] >= 0 and m["r"] <= seen["w"], (what, fly, m)


def test_an_objects_menu_leads_with_what_is_done_most(open_deck):
    pg = open_deck(DECK)
    _open(pg, PICTURE)
    top = pg.evaluate(SEEN)["menus"][0]
    assert [r["t"] for r in top["rows"]] == [
        "Cut", "Copy", "Paste", "Duplicate", "Copy look", "Delete",
        "Format", "Change the picture", "Add a caption", "Alt text",
        "Make the file smaller", "Add a web link", "New comment", "Animate",
        "Arrange", "Copy to other slides", "Add a clone", "More"]
    # Alt text is a row, with no heading over it, and opens its question
    assert top["heads"] == []
    menu_row(pg, "Alt text")
    assert pg.inner_text("#ask-t") == "Alt text"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    # what is behind a row opens beside it, and does what it says
    _open(pg, PICTURE)
    menu_row(pg, "Send to back", press=False)
    side = pg.evaluate(SEEN)["menus"]
    assert side[1]["l"] >= side[0]["r"] - 6 or side[1]["r"] <= side[0]["l"] + 6
    menu_row(pg, "Lock position")
    assert not pg.evaluate("!!document.getElementById('canvas-menu')")
    assert pg.evaluate("SemApp.deckPres().slides[0].annots[0].lock")
    _open(pg, PICTURE)
    assert "Lock position" in menu_ticks(pg)


def test_only_the_list_pointed_at_is_open(open_deck):
    pg = open_deck(DECK)
    _open(pg, WORDS)
    menu_row(pg, "Animate", press=False)
    menu_row(pg, "Arrange", press=False)
    pg.wait_for_timeout(500)
    opened = "[...document.querySelectorAll('#canvas-menu .cm-fly')]" \
             ".filter(f=>!f.hidden).map(f=>f.getAttribute('aria-label'))"
    assert pg.evaluate(opened) == ["Arrange"]
    menu_row(pg, "Copy", press=False)          # a row with no list of its own
    pg.wait_for_timeout(500)
    assert pg.evaluate(opened) == []


def test_the_arrow_keys_go_through_a_menu_and_its_lists(open_deck):
    pg = open_deck(DECK)
    _open(pg, SHAPE)
    on = ("(()=>{const a=document.activeElement.querySelector('.cm-w');"
          "return a?a.textContent:''})()")
    pg.keyboard.press("ArrowDown")
    first = pg.evaluate(on)
    for _ in range(30):
        if pg.evaluate(on) == "Arrange":
            break
        pg.keyboard.press("ArrowDown")
    assert first == "Cut" and pg.evaluate(on) == "Arrange"
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(150)
    assert pg.evaluate(on) == "Bring to front"
    pg.keyboard.press("ArrowDown")
    assert pg.evaluate(on) == "Bring forward"
    pg.keyboard.press("ArrowLeft")
    assert pg.evaluate(on) == "Arrange"
    # Escape comes out of a list first, then closes the menu
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(150)
    pg.keyboard.press("Escape")
    assert pg.evaluate(on) == "Arrange"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert not pg.evaluate("!!document.getElementById('canvas-menu')")


@pytest.mark.parametrize("on", [SHAPE, None])
def test_a_key_that_acts_on_the_slide_shuts_its_menu(open_deck, on):
    """The menu is about the slide as it was: after Delete it would stay up
    for an object that is gone."""
    pg = open_deck(DECK)
    up = "!!document.getElementById('canvas-menu')"
    left = ("SemDeckParse(SemDeckFileHtml()).presentations[0].slides[0]"
            ".annots.length")
    pg.mouse.click(*(_middle(pg, _item(SHAPE)) if on == SHAPE
                     else _page_at(pg, .5, .55)))
    for key, n in (("Control+c", 4), ("ArrowRight", 4), ("Control+z", 4),
                   ("PageDown", 4), ("Delete", 3)):
        if n == 3 and on is None:
            continue
        _open(pg, on)
        # a modifier by itself is the start of a key, not one
        pg.keyboard.down("Control")
        pg.keyboard.up("Control")
        assert pg.evaluate(up), key
        pg.keyboard.press(key)
        pg.wait_for_timeout(250)
        assert not pg.evaluate(up), key
        assert pg.evaluate(left) == n, key
        if key == "PageDown":
            pg.keyboard.press("PageUp")
            pg.wait_for_timeout(250)
    # a key of the menu's own does not: Down goes into it, Enter presses
    pg.mouse.click(*_page_at(pg, .5, .55))
    _open(pg, WORDS)
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("End")
    assert pg.evaluate(up)
    pg.keyboard.press("Home")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(250)
    assert not pg.evaluate(up)


ADD = ["Paste", "Text box", "Heading", "Image", "Shape", "Icon", "Line",
       "Arrow", "Draw", "Table", "Chart", "More to add"]


def test_the_page_menu_leads_with_things_to_add(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _open(pg)
    rows = [r["t"] for r in pg.evaluate(SEEN)["menus"][0]["rows"]]
    assert rows == ADD + ["This slide", "Guides", "Show", "New comment"]
    for name in ("Heading 1", "Heading 2", "Heading 3", "Equation",
                 "Flip book", "New slide", "Vertical guide here", "Layers",
                 "Slide sorter", "Find and replace"):
        assert name in menu_rows(pg), name
    pg.keyboard.press("Escape")
    # a double-click there opens the same one
    pg.mouse.dblclick(*_page_at(pg, .5, .55))
    pg.wait_for_selector("#canvas-menu")
    assert [r["t"] for r in pg.evaluate(SEEN)["menus"][0]["rows"]] == rows


def test_a_heading_goes_where_the_right_click_was(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _open(pg, at=(.55, .40))
    menu_row(pg, "Heading 1")
    pg.keyboard.type("Findings")
    pg.wait_for_timeout(300)
    box = pg.evaluate("""()=>{const e=[...document.querySelectorAll(
      '.annot-layer .an-item')].find(i=>{const t=i.querySelector('.an-tx');
        return t&&t.textContent.trim()==='Findings';});
      if(!e) return null;
      const l=document.querySelector('.annot-layer').getBoundingClientRect(),
        r=e.getBoundingClientRect();
      return [(r.left-l.left)/l.width,(r.top-l.top)/l.height,
        +getComputedStyle(e.querySelector('.an-tx')).fontWeight];}""")
    assert box, "the typed words are not in a new box"
    assert box[:2] == pytest.approx([.55, .40], abs=.02)
    assert box[2] >= 600                       # Heading 1 is bold


def test_shape_opens_its_gallery_at_the_pointer(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    x, y = _page_at(pg, .55, .4)
    _open(pg, at=(.55, .4))
    menu_row(pg, "Shape")
    r = pg.evaluate("""()=>{const p=document.getElementById(
      'shape-strip-all');if(!p||p.hidden) return null;
      const b=p.getBoundingClientRect();return [b.left,b.top,b.width,
        b.height,p.querySelectorAll('.fx-tile').length,innerWidth,
        innerHeight];}""")
    assert r and r[4] > 5, r
    # at the pointer, or pulled in just enough to fit the window
    assert r[0] == pytest.approx(min(x, r[5] - r[2] - 8), abs=2)
    assert r[1] == pytest.approx(min(y, r[6] - r[3] - 8), abs=2)


def test_line_arms_the_line_tool(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    _open(pg)
    menu_row(pg, "Line")
    assert pg.evaluate("document.querySelector('.annot-layer').classList"
                       ".contains('tool-line')")


def test_a_right_click_on_the_bare_page_lets_go_of_the_selection(open_deck):
    pg = open_deck(DECK)
    _click(pg, WORDS)
    picked = "document.querySelectorAll('.annot-layer .an-item.sel').length"
    assert pg.evaluate(picked) == 1
    _open(pg, at=(.55, .4))
    assert "Text box" in menu_rows(pg) and pg.evaluate(picked) == 0


def test_a_double_click_on_a_text_box_opens_it_for_typing(open_deck):
    pg = open_deck(DECK)
    _blank(pg)
    pg.mouse.dblclick(*_middle(pg, _item(WORDS)))
    pg.wait_for_timeout(400)
    assert not pg.evaluate("!!document.getElementById('canvas-menu')")
    assert pg.evaluate("!!document.querySelector('" + _item(WORDS)
                       + ".an-editing')")
