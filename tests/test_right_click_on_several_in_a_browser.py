# ruff: noqa: F811
"""A right-click on several things is about all of them.

Objects: the menu is headed with what they are and leads with Group and the
controls they share: text size, colours, borders, lining up, equal sizes.
Each control changes only the objects that have what it is about, and the
menu stays open for the next one. Table cells: the picked cells' own
colours, weight and clipboard. Slides, in the strip and in the sorter: every
row acts on all the picked ones.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

OBJECTS = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "text", "x": 8, "y": 10, "w": 30, "text": "First words", "size": 3},
    {"k": "text", "x": 8, "y": 34, "w": 30, "text": "Second words", "size": 4},
    {"k": "rect", "x": 50, "y": 10, "w": 18, "h": 18, "fill": 1,
     "fillc": "#112233", "color": "#445566"},
    {"k": "image", "x": 76, "y": 70, "w": 10, "h": 17.78, "src": SQUARE}]}]
TABLE = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "table", "x": 10, "y": 10, "w": 50, "h": 50, "rows": [
        ["a", "b", "c"], ["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"]]},
    {"k": "image", "x": 76, "y": 70, "w": 10, "h": 17.78, "src": SQUARE}]}]
SLIDES = [{"layout": "blank", "sid": f"s{n}", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17.78, "src": SQUARE}]}
    for n in range(4)]


def slides(pg):
    return pg.evaluate("window.SemDeckParse(window.SemDeckFileHtml())"
                       ".presentations[0].slides")


def objs(pg):
    return slides(pg)[0]["annots"]


def middle(pg, css):
    return pg.evaluate(
        "(c=>{const r=document.querySelector(c).getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", css)


def item(i):
    return f'.annot-layer .an-item[data-idx="{i}"]'


def pick(pg, first, *more, key="Shift"):
    pg.mouse.click(*middle(pg, first))
    pg.wait_for_timeout(250)
    pg.keyboard.down(key)
    for m in more:
        pg.mouse.click(*middle(pg, m))
    pg.keyboard.up(key)
    pg.wait_for_timeout(250)


def menu_on(pg, css):
    pg.mouse.click(*middle(pg, css), button="right")
    pg.wait_for_timeout(350)


def head(pg):
    return pg.evaluate("(document.querySelector('#canvas-menu>.hd-lab')||{})"
                       ".textContent||''")


def rows(pg, menu="#canvas-menu"):
    return pg.evaluate(
        "(m=>[...document.querySelectorAll(m+' .vw-opt')].filter(b=>"
        "b.offsetHeight).map(b=>[...b.childNodes].filter(n=>n.nodeType===3)"
        ".map(n=>n.data).join('').trim()))", menu)


def control(pg, run, which):
    """The middle of one control of a named run: a button by its words, or
    a swatch by its place (0 is None where there is one)."""
    return pg.evaluate(
        "(([run,w])=>{const h=[...document.querySelectorAll('#canvas-menu "
        ".cm-run')].find(e=>e.getAttribute('aria-label')===run);if(!h) "
        "return null;const c=typeof w==='number'?h.querySelectorAll("
        "'.qk-sw')[w]:[...h.querySelectorAll('button')].find(b=>"
        "b.textContent.trim()===w);const r=c.getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", [run, which])


def press(pg, run, which):
    pg.mouse.click(*control(pg, run, which))
    pg.wait_for_timeout(250)


def row(pg, words, menu="#canvas-menu"):
    xy = pg.evaluate(
        "(([m,w])=>{const b=[...document.querySelectorAll(m+' .vw-opt')]"
        ".find(b=>b.offsetHeight&&[...b.childNodes].filter(n=>n.nodeType"
        "===3).map(n=>n.data).join('').trim()===w);b.scrollIntoView("
        "{block:'nearest'});const r=b.getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", [menu, words])
    pg.mouse.click(*xy)
    pg.wait_for_timeout(400)


def test_the_menu_says_what_is_selected_and_every_row_ends_level(open_deck):
    pg = open_deck(OBJECTS)
    pick(pg, item(0), item(1), item(2))
    menu_on(pg, item(1))
    assert head(pg) == "2 text boxes, 1 shape"
    assert rows(pg)[:3] == ["Group", "Arrange in a row", "Arrange in a grid"]
    runs = pg.evaluate("[...document.querySelectorAll('#canvas-menu .cm-run')]"
                       ".map(e=>e.getAttribute('aria-label'))")
    assert runs == ["Text", "Text colour", "Fill", "Border", "Thickness",
                    "Line style", "Line up", "Equal gaps", "Same size",
                    "Order"]
    ends = pg.evaluate("""() => {const by={};
      for(const e of document.querySelectorAll(
        '#canvas-menu .cm-set>.cm-run:last-child>*,#canvas-menu>.vw-opt')){
        const r=e.getBoundingClientRect();if(!r.height) continue;
        const k=Math.round((r.top+r.bottom)/2);
        by[k]=Math.max(by[k]||0,r.right);}
      return Object.values(by);}""")
    assert max(ends) - min(ends) <= 1, ends


def test_each_control_changes_only_what_has_that_part(open_deck):
    pg = open_deck(OBJECTS)
    pick(pg, item(0), item(1), item(2))
    menu_on(pg, item(1))
    was = objs(pg)
    press(pg, "Text", "A+")
    press(pg, "Text", "B")
    now = objs(pg)
    assert now[0]["size"] > was[0]["size"] and now[1]["size"] > was[1]["size"]
    assert now[0]["b"] == now[1]["b"] == 1
    assert now[2] == was[2]                      # a shape has no words
    press(pg, "Text colour", 1)
    now = objs(pg)
    assert now[0]["color"] == now[1]["color"]
    assert now[2]["color"] == "#445566"          # nor is its border words
    press(pg, "Border", 2)
    assert objs(pg)[2]["color"] != "#445566"
    assert objs(pg)[0]["color"] == now[0]["color"]
    press(pg, "Same size", "Height")
    now = objs(pg)
    assert now[0]["fh"] == now[1]["fh"] == now[2]["h"] == 18
    assert head(pg), "the menu stays open for the next control"
    # one step each
    pg.keyboard.press("Escape")
    for _ in range(5):
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(150)
    back = objs(pg)
    assert [a.get("size") for a in back[:2]] == [3, 4]
    assert back[2]["color"] == "#445566" and "fh" not in back[0]


def test_a_colour_shows_on_all_of_them_until_the_pointer_goes(open_deck):
    pg = open_deck(OBJECTS)
    ink = ("[0,1].map(i=>getComputedStyle(document.querySelector('.annot-layer"
           " .an-item[data-idx=\"'+i+'\"]')).color)")
    pick(pg, item(0), item(1))
    menu_on(pg, item(0))
    was = pg.evaluate(ink)
    pg.mouse.move(*control(pg, "Text colour", 2))
    pg.wait_for_timeout(250)
    seen = pg.evaluate(ink)
    assert seen[0] == seen[1] != was[0]
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate(ink) == was
    assert not head(pg)
    assert pg.evaluate("document.querySelectorAll('.annot-layer .an-item.sel')"
                       ".length") == 2


def test_a_right_click_between_them_is_about_them(open_deck):
    pg = open_deck(OBJECTS)
    pick(pg, item(0), item(1))
    a, b = middle(pg, item(0)), middle(pg, item(1))
    pg.mouse.click(a[0], (a[1] + b[1]) / 2, button="right")
    pg.wait_for_timeout(350)
    assert head(pg) == "2 text boxes"


def test_the_layers_list_has_the_same_menu(open_deck):
    pg = open_deck(OBJECTS)
    pg.evaluate("document.getElementById('vw-objects')"
                "?document.getElementById('vw-objects').click()"
                ":[...document.querySelectorAll('button')].find(b=>"
                "b.textContent.trim()==='Layers').click()")
    pg.wait_for_selector(".sp-row")
    # the list is front to back: the picture, the shape, the two text boxes
    r = ".sp-row:nth-of-type({})"
    n = pg.evaluate("[...document.querySelectorAll('.sp-row')].map((e,i)=>"
                    "{e.dataset.n=i;return e.innerText})")
    words = [i for i, t in enumerate(n) if t.startswith("Text")]
    r = '.sp-row[data-n="{}"]'
    menu_on(pg, r.format(words[0]))
    assert head(pg) == "this object"
    pg.keyboard.press("Escape")
    pg.evaluate("[...document.querySelectorAll('.sp-row')].forEach((e,i)=>"
                "e.dataset.n=i)")
    pg.mouse.click(*middle(pg, r.format(words[0])))
    pg.wait_for_timeout(250)
    pg.evaluate("[...document.querySelectorAll('.sp-row')].forEach((e,i)=>"
                "e.dataset.n=i)")
    pg.keyboard.down("Control")
    pg.mouse.click(*middle(pg, r.format(words[1])))
    pg.keyboard.up("Control")
    pg.wait_for_timeout(250)
    pg.evaluate("[...document.querySelectorAll('.sp-row')].forEach((e,i)=>"
                "e.dataset.n=i)")
    menu_on(pg, r.format(words[0]))
    assert head(pg) == "2 text boxes"


def cell(r, c):
    return f'.annot-layer .an-table [data-r="{r}"][data-c="{c}"]'


def test_picked_cells_have_a_menu_of_their_own(open_deck):
    pg = open_deck(TABLE)
    pick(pg, cell(1, 0), cell(2, 1))
    menu_on(pg, cell(2, 1))
    assert head(pg) == "4 cells"
    press(pg, "Text colour", 1)
    press(pg, "Fill", 2)
    t = objs(pg)[0]
    assert "color" not in t                      # the table's own is as it was
    for k in ("inks", "fills"):
        got = [[bool(v) for v in r] for r in t[k]]
        assert got == [[False] * 3, [True, True, False], [True, True, False],
                       [False] * 3], (k, got)
    row(pg, "Bold")
    assert objs(pg)[0]["bolds"][1] == [1, 1, None]
    pg.keyboard.press("Control+b")               # and off with the key
    pg.wait_for_timeout(300)
    assert "bolds" not in objs(pg)[0]
    menu_on(pg, cell(2, 1))
    row(pg, "Clear the words")
    assert objs(pg)[0]["rows"] == [["a", "b", "c"], ["", "", "3"],
                                   ["", "", "6"], ["7", "8", "9"]]
    menu_on(pg, cell(1, 0))
    row(pg, "Remove 2 rows")
    assert objs(pg)[0]["rows"] == [["a", "b", "c"], ["7", "8", "9"]]


def test_a_right_click_on_another_cell_is_about_that_cell(open_deck):
    pg = open_deck(TABLE)
    pick(pg, cell(1, 0), cell(2, 1))
    menu_on(pg, cell(3, 2))
    assert head(pg) == "this object"
    assert "Remove row" in rows(pg) and "Merge cells" not in rows(pg)
    row(pg, "Add row")
    assert objs(pg)[0]["rows"][3:] == [["7", "8", "9"], ["", "", ""]]
    menu_on(pg, cell(0, 0))
    row(pg, "Remove column")
    assert objs(pg)[0]["rows"][0] == ["b", "c"]


def strip(i):
    return f'#film-list .film-row[data-idx="{i}"]'


def test_several_slides_in_the_strip(open_deck):
    pg = open_deck(SLIDES)
    pick(pg, strip(1), strip(2), key="Control")
    menu_on(pg, strip(2))
    row(pg, "Hide slides", "#film-menu")
    assert [s.get("hide") for s in slides(pg)] == [None, 1, 1, None]
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert not any(s.get("hide") for s in slides(pg))
    pick(pg, strip(1), strip(2), key="Control")
    menu_on(pg, strip(1))
    row(pg, "Slide transition", "#film-menu")
    row(pg, "Fade", "#film-menu")
    assert [s.get("trans") for s in slides(pg)] == [None, "fade", "fade", None]
    # one that is not among them is only itself
    menu_on(pg, strip(3))
    assert "Hide slide" in rows(pg, "#film-menu")


def test_several_slides_in_the_sorter(open_deck):
    pg = open_deck(SLIDES)
    pg.evaluate("document.getElementById('vw-sorter').click()")
    pg.wait_for_selector(".ovw-tile")
    tile = '.ovw-tile[data-i="{}"]'
    pick(pg, tile.format(1), tile.format(3), key="Control")
    menu_on(pg, tile.format(3))
    assert pg.evaluate("getComputedStyle(document.getElementById('film-menu'))"
                       ".zIndex") == "450"
    row(pg, "Hide slides", "#film-menu")
    assert [s.get("hide") for s in slides(pg)] == [None, 1, None, 1]
    assert pg.evaluate("[...document.querySelectorAll('.ovw-tile.hid')]"
                       ".map(t=>t.dataset.i).join()") == "1,3"
    menu_on(pg, tile.format(3))
    pg.keyboard.press("Escape")                  # the menu, not the sorter
    pg.wait_for_timeout(300)
    assert pg.evaluate("[!!document.getElementById('film-menu'),"
                       "!!document.getElementById('deck-overview')]") \
        == [False, True]
