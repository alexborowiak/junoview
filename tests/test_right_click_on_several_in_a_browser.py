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

from decks_browser_helpers import menu_row, menu_rows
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


def test_the_menu_says_what_is_selected_and_leads_with_what_they_share(
        open_deck):
    pg = open_deck(OBJECTS)
    pick(pg, item(0), item(1), item(2))
    menu_on(pg, item(1))
    assert head(pg) == "2 text boxes, 1 shape"
    runs = pg.evaluate("[...document.querySelectorAll('#canvas-menu .cm-run')]"
                       ".map(e=>e.getAttribute('aria-label'))")
    assert runs == ["Text", "Align words", "Text colour", "Fill", "Border",
                    "Thickness", "Line style"]
    rows = menu_rows(pg)
    assert rows[:2] == ["Group", "Line up"]
    at = [rows.index(w) for w in ("Line up", "Same size", "Order")]
    assert at == sorted(at), rows
    # the controls are names in one column and what they set in another
    starts = pg.evaluate("""() => {
      const m=document.getElementById('canvas-menu'),x=new Set();
      for(const r of m.querySelectorAll('.cm-run'))
        x.add(Math.round(r.children[0].getBoundingClientRect().left));
      return [...x];}""")
    assert len(starts) == 1, starts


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
    assert head(pg), "the menu stays open for the next control"
    menu_row(pg, "Height", fly="Same size")
    now = objs(pg)
    assert now[0]["fh"] == now[1]["fh"] == now[2]["h"] == 18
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
    assert head(pg) == "" and "Duplicate" in menu_rows(pg)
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
    menu_row(pg, "Bold")
    assert objs(pg)[0]["bolds"][1] == [1, 1, None]
    pg.keyboard.press("Control+b")               # and off with the key
    pg.wait_for_timeout(300)
    assert "bolds" not in objs(pg)[0]
    menu_on(pg, cell(2, 1))
    menu_row(pg, "Clear the words")
    assert objs(pg)[0]["rows"] == [["a", "b", "c"], ["", "", "3"],
                                   ["", "", "6"], ["7", "8", "9"]]
    menu_on(pg, cell(1, 0))
    menu_row(pg, "Remove 2 rows")
    assert objs(pg)[0]["rows"] == [["a", "b", "c"], ["7", "8", "9"]]


def test_a_right_click_on_another_cell_is_about_that_cell(open_deck):
    pg = open_deck(TABLE)
    pick(pg, cell(1, 0), cell(2, 1))
    menu_on(pg, cell(3, 2))
    rows = menu_rows(pg)
    assert head(pg) == ""
    assert "Remove row" in rows and "Merge cells" not in rows
    menu_row(pg, "Add row below")
    assert objs(pg)[0]["rows"][3:] == [["7", "8", "9"], ["", "", ""]]
    menu_on(pg, cell(0, 0))
    menu_row(pg, "Remove column")
    assert objs(pg)[0]["rows"][0] == ["b", "c"]


def strip(i):
    return f'#film-list .film-row[data-idx="{i}"]'


def test_several_slides_in_the_strip(open_deck):
    pg = open_deck(SLIDES)
    pick(pg, strip(1), strip(2), key="Control")
    menu_on(pg, strip(2))
    menu_row(pg, "Hide slides", "#film-menu")
    assert [s.get("hide") for s in slides(pg)] == [None, 1, 1, None]
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert not any(s.get("hide") for s in slides(pg))
    pick(pg, strip(1), strip(2), key="Control")
    menu_on(pg, strip(1))
    menu_row(pg, "Fade", "#film-menu", fly="Slide transition")
    assert [s.get("trans") for s in slides(pg)] == [None, "fade", "fade", None]
    # one that is not among them is only itself (the bar that says how many
    # are picked stands over the foot of the strip, so they are let go
    # first, once the fade has finished playing on the slide)
    pg.wait_for_function("!document.getElementById('trans-pv')", timeout=9000)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    menu_on(pg, strip(3))
    assert "Hide slide" in menu_rows(pg, "#film-menu")


def test_several_slides_in_the_sorter(open_deck):
    pg = open_deck(SLIDES)
    pg.evaluate("document.getElementById('vw-sorter').click()")
    pg.wait_for_selector(".ovw-tile")
    tile = '.ovw-tile[data-i="{}"]'
    pick(pg, tile.format(1), tile.format(3), key="Control")
    menu_on(pg, tile.format(3))
    assert pg.evaluate("getComputedStyle(document.getElementById('film-menu'))"
                       ".zIndex") == "450"
    menu_row(pg, "Hide slides", "#film-menu")
    assert [s.get("hide") for s in slides(pg)] == [None, 1, None, 1]
    assert pg.evaluate("[...document.querySelectorAll('.ovw-tile.hid')]"
                       ".map(t=>t.dataset.i).join()") == "1,3"
    menu_on(pg, tile.format(3))
    pg.keyboard.press("Escape")                  # the menu, not the sorter
    pg.wait_for_timeout(300)
    assert pg.evaluate("[!!document.getElementById('film-menu'),"
                       "!!document.getElementById('deck-overview')]") \
        == [False, True]
