# ruff: noqa: F811
"""Typing, pressing and dropping on a slide, as a hand does them.

* After New slide the next words typed are its title, also when it was made
  from the words of another box (Ctrl+M). Ctrl+Enter goes from box to box, and
  on to a new slide.
* A change of size or colour, and Ctrl+Z, leave the box that is being typed
  in open, with its caret where it was. The size box gives the keys back.
* A box being typed in is moved by its edge.
* In a table, a second click puts the caret where it was pressed, a drag
  highlights and does not move the table, Shift+Enter is a new line, and
  Ctrl+B and Delete are about the cell only while it is the cell's turn.
* Pictures dropped on a slide go where they fell, as one step; Ctrl+D goes on
  as the last copy was moved; an arrow's end takes hold of a box it stops
  just short of.
* The arrow keys move a box as far up as across, and Ctrl while resizing goes
  from the middle.
* Change the picture keeps the place, the width and the animation.
* A double-click on a chart opens its numbers, which have their own undo and
  a new row at Enter on the last; a comment's card goes to its slide.
* Shift+Down picks slides in the thumbnails, and going to another slide ends
  the pick, so Delete takes the slide you are on and no other.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64

import pytest

from decks_browser_helpers import menu_row
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

PICTURE = {"k": "image", "x": 76, "y": 70, "w": 10, "h": 17.78, "src": SQUARE}
TALK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "text", "oid": "w1", "x": 8, "y": 10, "w": 40, "size": 4,
     "text": "Words that are here"},
    {"k": "rect", "oid": "r1", "x": 6, "y": 60, "w": 10, "h": 12, "fill": 1,
     "fillc": "#335577", "color": "#335577"},
    PICTURE]}]
TABLE = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "table", "oid": "t1", "x": 10, "y": 10, "w": 60, "h": 50, "rows": [
        ["Site", "Year"], ["Perth City", "2020"], ["Hobart", "2021"]]},
    PICTURE]}]


def deck(pg):
    return pg.evaluate("window.SemDeckParse(window.SemDeckFileHtml())"
                       ".presentations[0].slides")


def objs(pg, n=0):
    return deck(pg)[n]["annots"]


def rect(pg, css):
    return pg.evaluate(
        "(c=>{const r=document.querySelector(c).getBoundingClientRect();"
        "return [r.x,r.y,r.width,r.height]})", css)


def item(i):
    return f'.annot-layer .an-item[data-idx="{i}"]'


def cell(r, c):
    return f'{item(0)} [data-r="{r}"][data-c="{c}"]'


def press(pg, css, fx=.5, fy=.5):
    x, y, w, h = rect(pg, css)
    pg.mouse.click(x + w * fx, y + h * fy)
    pg.wait_for_timeout(450)


def keys(pg, *ks):
    for k in ks:
        pg.keyboard.press(k)
        pg.wait_for_timeout(250)


def caret(pg):
    """The box or cell being typed in, where the caret is in its words, and
    what is highlighted; None when no words have the keys."""
    return pg.evaluate("""(()=>{const a=document.activeElement,s=getSelection();
      if(!a||!a.isContentEditable||!s.rangeCount) return null;
      const r=document.createRange();r.selectNodeContents(a);
      r.setEnd(s.focusNode,s.focusOffset);
      const c=a.closest('[data-r]');
      return [c?c.dataset.r+','+c.dataset.c
        :+a.closest('.an-item').dataset.idx,r.toString().length,String(s)];
      })()""")


def selected(pg):
    return pg.evaluate("[...document.querySelectorAll('.annot-layer "
                       ".an-item.sel')].map(e=>+e.dataset.idx)")


def typing(pg, i, at):
    """The box open with its caret `at` characters into its words."""
    press(pg, item(i), .1)
    press(pg, item(i), .1)
    keys(pg, "Control+Home")
    for _ in range(at):
        pg.keyboard.press("ArrowRight")
    assert caret(pg) == [i, at, ""]


def test_a_new_slide_takes_the_next_words_as_its_title(open_deck):
    pg = open_deck(TALK)
    pg.click("#film-add")
    pg.wait_for_timeout(500)
    keys(pg, "Space")
    assert len(deck(pg)) == 2, "Space pressed the button again"
    pg.keyboard.type("Results go here")
    # and the next slide from these words, with no Escape between
    keys(pg, "Control+m")
    pg.keyboard.type("What is next")
    keys(pg, "Escape")
    titles = [[a["text"] for a in s["annots"] if a.get("text") and not
               a.get("ph")] for s in deck(pg)[1:]]
    assert titles == [["Results go here"], ["What is next"]]


def test_ctrl_enter_writes_a_talk_from_box_to_box(open_deck):
    pg = open_deck(TALK)
    press(pg, item(2))
    keys(pg, "Control+m")
    pg.wait_for_timeout(400)
    for words in ("First", "What it says", "Second", "And so on"):
        pg.keyboard.type(words)
        keys(pg, "Control+Enter")
        pg.wait_for_timeout(300)
    said = [[a["text"] for a in s["annots"] if a.get("text") and not
             a.get("ph")] for s in deck(pg)]
    assert said == [["Words that are here"], ["First", "What it says"],
                    ["Second", "And so on"], []]
    # with nothing selected it is the first box, its words ready to replace
    press(pg, '#film-list .film-row[data-idx="1"] .film-label')
    keys(pg, "Control+Enter")
    assert pg.evaluate("String(getSelection())") == "First"


def test_the_zoom_buttons_keep_what_is_selected_in_view(open_deck):
    pg = open_deck(TALK)
    press(pg, item(2))
    for _ in range(6):
        pg.click("#zoom-in")
        pg.wait_for_timeout(250)
    x, y, w, h = rect(pg, item(2))
    vx, vy, vw, vh = rect(pg, "#deck-stage")
    assert vx < x + w / 2 < vx + vw and vy < y + h / 2 < vy + vh


def test_a_look_changed_while_typing_leaves_the_caret(open_deck):
    pg = open_deck(TALK)
    typing(pg, 0, 5)
    was = objs(pg)[0]["size"]
    press(pg, "#fmt-bigger")
    assert objs(pg)[0]["size"] > was and caret(pg) == [0, 5, ""]
    pg.keyboard.type("X")
    assert pg.evaluate("document.activeElement.innerText") \
        == "WordsX that are here"
    press(pg, "#fmt-size")
    keys(pg, "Control+a")
    pg.keyboard.type("30")
    keys(pg, "Enter")
    assert caret(pg) == [0, 6, ""]
    # back: the size, then the other size, then the word, in the open box
    keys(pg, "Control+z")
    assert caret(pg) == [0, 6, ""]
    keys(pg, "Control+z", "Control+z")
    assert caret(pg)[0] == 0
    assert objs(pg)[0]["text"] == "Words that are here"
    assert objs(pg)[0]["size"] == was


def test_the_size_box_gives_the_keys_back_to_the_slide(open_deck):
    pg = open_deck(TALK)
    press(pg, item(0), .1)
    press(pg, "#fmt-size")
    keys(pg, "Control+a")
    pg.keyboard.type("30")
    keys(pg, "Enter")
    assert selected(pg) == [0]
    x = objs(pg)[0]["x"]
    keys(pg, "ArrowRight")
    pg.wait_for_timeout(500)
    assert objs(pg)[0]["x"] > x
    keys(pg, "Delete")
    assert [a["k"] for a in objs(pg)] == ["rect", "image"]


def test_a_box_being_typed_in_moves_by_its_edge(open_deck):
    pg = open_deck(TALK)
    typing(pg, 0, 5)
    x, y, w, h = rect(pg, item(0))
    was = objs(pg)[0]
    pg.mouse.move(x + w * .3, y + h + 1)
    pg.mouse.down()
    pg.mouse.move(x + w * .3 + 60, y + h + 61, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    now = objs(pg)[0]
    assert now["x"] > was["x"] + 2 and now["y"] > was["y"] + 4
    assert caret(pg) is None and selected(pg) == [0]
    keys(pg, "Control+z")
    assert (objs(pg)[0]["x"], objs(pg)[0]["y"]) == (was["x"], was["y"])


def test_a_cell_is_typed_in_where_it_is_pressed(open_deck):
    pg = open_deck(TABLE)
    css = cell(1, 0)
    press(pg, css)
    # the first click is the table's
    assert caret(pg) is None and selected(pg) == [0]
    x, y, _w, h = rect(pg, css)
    pg.mouse.click(x + 20, y + 14)
    pg.wait_for_timeout(450)
    at = caret(pg)
    assert at[0] == "1,0" and 0 < at[1] < 6 and at[2] == ""
    press(pg, css, .9)
    assert caret(pg) == ["1,0", 10, ""]
    # a drag over the words is a highlight, and the table stays
    pg.mouse.move(x + 9, y + 14)
    pg.mouse.down()
    pg.mouse.move(x + 48, y + 14, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    assert caret(pg)[2] and "Perth City".startswith(caret(pg)[2])
    assert (objs(pg)[0]["x"], objs(pg)[0]["y"]) == (10, 10)
    # straight on to another cell
    press(pg, cell(2, 0), .9)
    keys(pg, "Shift+Enter")
    pg.keyboard.type("TAS")
    keys(pg, "Enter")
    assert objs(pg)[0]["rows"][2][0] == "Hobart\nTAS"


def test_b_and_delete_know_the_cell_from_the_table(open_deck):
    pg = open_deck(TABLE)
    press(pg, cell(1, 1))
    press(pg, cell(1, 1))
    keys(pg, "Control+b")
    assert objs(pg)[0]["bolds"] == [[None, None], [None, 1], [None, None]]
    assert caret(pg)[0] == "1,1"
    size = objs(pg)[0].get("size")
    keys(pg, "Control+Shift+>")
    assert objs(pg)[0]["size"] != size
    assert caret(pg)[0] == "1,1", "a change of size shut the cell"
    # Escape is back to the table, and Enter in the cell again
    keys(pg, "Escape", "Enter")
    assert caret(pg) == ["1,1", 4, ""]
    keys(pg, "Escape", "Delete")
    assert [a["k"] for a in objs(pg)] == ["image"]


def test_a_cell_opened_twice_answers_a_key_once(open_deck):
    pg = open_deck(TABLE)
    for _ in range(2):
        x, y, w, h = rect(pg, cell(2, 1))
        pg.mouse.dblclick(x + w / 2, y + h / 2)
        pg.wait_for_timeout(300)
        keys(pg, "Escape")
    pg.mouse.dblclick(x + w / 2, y + h / 2)
    pg.wait_for_timeout(300)
    keys(pg, "Tab")
    assert len(objs(pg)[0]["rows"]) == 4 and caret(pg)[0] == "3,0"


def test_rows_and_columns_on_either_side_of_a_cell(open_deck):
    pg = open_deck(TABLE)

    def menu(css, words):
        x, y, w, h = rect(pg, css)
        pg.mouse.click(x + w / 2, y + h / 2, button="right")
        pg.wait_for_timeout(350)
        menu_row(pg, words)
        pg.wait_for_timeout(250)

    menu(cell(1, 0), "Add row above")
    menu(cell(0, 1), "Add column left")
    pg.keyboard.type("New")
    keys(pg, "Escape")
    assert objs(pg)[0]["rows"] == [
        ["Site", "New", "Year"], ["", "", ""], ["Perth City", "", "2020"],
        ["Hobart", "", "2021"]]


DROP = """async ([x,y,names]) => {
  const dt=new DataTransfer();
  for(const n of names){
    const c=document.createElement('canvas');c.width=60;c.height=40;
    c.getContext('2d').fillRect(0,0,60,40);
    const b=await new Promise(r=>c.toBlob(r,'image/png'));
    dt.items.add(new File([b],n,{type:'image/png'}));
  }
  document.elementFromPoint(x,y).dispatchEvent(new DragEvent('drop',
    {bubbles:true,cancelable:true,clientX:x,clientY:y,dataTransfer:dt}));}"""


def test_pictures_land_where_they_are_dropped_as_one_step(open_deck):
    pg = open_deck(TALK)
    x, y, w, h = rect(pg, ".annot-layer")
    pg.evaluate(DROP, [x + w * .4, y + h * .5, ["a.png", "b.png"]])
    pg.wait_for_timeout(900)
    new = objs(pg)[3:]
    assert [round(a["x"] + a["w"] / 2) for a in new] == [40, 43]
    assert [round(a["y"] + a["h"] / 2) for a in new] == [50, 55]
    assert selected(pg) == [3, 4]
    keys(pg, "Control+z")
    assert len(objs(pg)) == 3


def test_a_sound_lands_where_it_is_dropped_with_the_picture(open_deck):
    pg = open_deck(TALK)
    x, y, w, h = rect(pg, ".annot-layer")
    pg.evaluate("""async ([x,y]) => {
      const wav=new Uint8Array(44+800);          // a tenth of a second
      const v=new DataView(wav.buffer),put=(o,s)=>[...s].forEach((c,i)=>
        v.setUint8(o+i,c.charCodeAt(0)));
      put(0,'RIFF');v.setUint32(4,836,true);put(8,'WAVEfmt ');
      v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);
      v.setUint32(24,8000,true);v.setUint32(28,8000,true);
      v.setUint16(32,1,true);v.setUint16(34,8,true);put(36,'data');
      v.setUint32(40,800,true);wav.fill(128,44);
      const cv=document.createElement('canvas');cv.width=cv.height=8;
      const png=await new Promise(r=>cv.toBlob(r,'image/png'));
      const dt=new DataTransfer();
      dt.items.add(new File([wav],'rain.wav',{type:'audio/wav'}));
      dt.items.add(new File([png],'a.png',{type:'image/png'}));
      const to=document.elementFromPoint(x,y);
      to.dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,
        clientX:x,clientY:y,dataTransfer:dt}));}""", [x + w * .4, y + h * .5])
    pg.wait_for_timeout(1500)
    new = objs(pg)[3:]
    assert sorted(a["k"] for a in new) == ["image", "video"]
    for a in new:
        assert 38 <= a["x"] + a["w"] / 2 <= 45
        assert 48 <= a["y"] + a["h"] / 2 <= 57
    assert selected(pg) == [3, 4]
    keys(pg, "Control+z")
    assert len(objs(pg)) == 3


def test_duplicate_goes_on_as_the_last_copy_was_moved(open_deck):
    pg = open_deck(TALK)
    press(pg, item(1))
    keys(pg, "Control+d")
    for _ in range(10):
        pg.keyboard.press("Shift+ArrowRight")
    pg.wait_for_timeout(600)
    keys(pg, "Control+d", "Control+d")
    xs = [a["x"] for a in objs(pg) if a["k"] == "rect"]
    assert len(xs) == 4
    gaps = [b - a for a, b in zip(xs, xs[1:], strict=False)]
    assert gaps[0] > 15 and gaps == pytest.approx([gaps[0]] * 3, abs=.2)


def test_an_arrow_takes_hold_of_a_box_it_stops_short_of(open_deck):
    pg = open_deck(TALK)
    lx, ly, lw, lh = rect(pg, ".annot-layer")
    x, y, w, h = rect(pg, item(1))
    pg.evaluate("document.querySelector('[data-tool=\"arrow\"]').click()")
    pg.mouse.move(lx + lw * .5, ly + lh * .9)
    pg.mouse.down()
    pg.mouse.move(x + w + 5, y + h / 2, steps=6)
    # the box it would be tied to says so while the end is dragged
    assert pg.evaluate("[...document.querySelectorAll('.an-tieto')]"
                       ".map(e=>+e.dataset.idx)") == [1]
    pg.mouse.up()
    pg.wait_for_timeout(300)
    assert objs(pg)[-1]["k"] == "arrow" and objs(pg)[-1]["c2"] == {"i": 1}
    assert not pg.evaluate("document.querySelectorAll('.an-tieto').length")


def test_the_arrow_keys_go_as_far_up_as_across(open_deck):
    pg = open_deck(TALK)
    press(pg, item(1))
    x, y, _, _ = rect(pg, item(1))
    for _ in range(8):
        pg.keyboard.press("ArrowRight")
        pg.keyboard.press("ArrowDown")
    pg.wait_for_timeout(500)
    nx, ny, _, _ = rect(pg, item(1))
    assert nx - x > 10
    assert ny - y == pytest.approx(nx - x, abs=1)


def test_ctrl_while_resizing_goes_from_the_middle(open_deck):
    pg = open_deck(TALK)
    press(pg, item(1))
    x, y, w, h = rect(pg, item(1))
    gx, gy, gw, gh = rect(pg, item(1) + " .an-rs-se")
    pg.mouse.move(gx + gw / 2, gy + gh / 2)
    pg.mouse.down()
    pg.keyboard.down("Control")
    pg.mouse.move(gx + gw / 2 + 36, gy + gh / 2 + 24, steps=5)
    pg.mouse.up()
    pg.keyboard.up("Control")
    pg.wait_for_timeout(300)
    nx, ny, nw, nh = rect(pg, item(1))
    assert nw > w + 50 and nh > h + 30
    assert nx + nw / 2 == pytest.approx(x + w / 2, abs=1)
    assert ny + nh / 2 == pytest.approx(y + h / 2, abs=1)
    keys(pg, "Control+z")
    assert rect(pg, item(1)) == pytest.approx([x, y, w, h], abs=.5)


def test_another_picture_takes_the_place_of_one(open_deck, tmp_path):
    talk = [{"layout": "blank", "sid": "s0", "annots": [
        {"k": "text", "oid": "w1", "x": 8, "y": 10, "w": 30, "text": "Site"},
        {**PICTURE, "oid": "p1", "x": 40, "y": 30, "w": 20, "h": 35.56,
         "alt": "The site", "anim": {"type": "fade", "order": 0}}]}]
    pg = open_deck(talk)
    new = tmp_path / "new.png"
    new.write_bytes(base64.b64decode(SQUARE.split(",")[1]) + b"\0")
    press(pg, item(1))
    x, y, w, h = rect(pg, item(1))
    pg.mouse.click(x + w / 2, y + h / 2, button="right")
    pg.wait_for_timeout(300)
    pg.evaluate("window.showOpenFilePicker=undefined")
    with pg.expect_file_chooser() as fc:
        pg.evaluate("""() => {[...document.querySelectorAll(
          '#canvas-menu button')].find(b=>
          /Change the picture/.test(b.textContent)).click();}""")
    fc.value.set_files(str(new))
    pg.wait_for_timeout(1200)
    a, *more = objs(pg)[1:]
    assert not more, "a second picture, and not the same one changed"
    assert a["src"] != SQUARE
    assert a["anim"] == {"type": "fade", "order": 0} and a["oid"] == "p1"
    assert rect(pg, item(1)) == pytest.approx([x, y, w, h], abs=1)
    keys(pg, "Control+z")
    assert objs(pg)[1]["src"] == SQUARE


GRID = ("[...document.querySelectorAll('#chart-data tr')].map(t=>"
        "[...t.querySelectorAll('input.cd-in')].map(i=>i.value))"
        ".filter(r=>r.length)")


def test_a_charts_numbers_open_on_a_double_click(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        {"k": "chart", "oid": "c1", "x": 15, "y": 15, "w": 60, "h": 60,
         "ctype": "bar", "cats": ["One", "Two"],
         "series": [{"name": "Rain", "vals": [3, 5]}]}, PICTURE]}])
    x, y, w, h = rect(pg, item(0))
    pg.mouse.dblclick(x + w / 2, y + h / 2)
    pg.wait_for_timeout(600)
    assert pg.evaluate("!!document.querySelector('#chart-data')")
    was = pg.evaluate(GRID)
    pg.evaluate("""() => {const i=[...document.querySelectorAll(
      '#chart-data input.cd-in')].pop();i.focus();i.select();}""")
    pg.keyboard.type("42")
    keys(pg, "Enter")
    now = pg.evaluate(GRID)
    assert now[-2][-1] == "42" and len(now) == len(was) + 1
    pg.keyboard.type("Three")
    keys(pg, *["Control+z"] * 3)
    assert pg.evaluate(GRID) == was
    keys(pg, "Control+y")
    assert pg.evaluate(GRID)[-1][-1] == "42"
    # the slide's own undo was not what was pressed
    assert len(objs(pg)) == 2


def test_a_comments_card_goes_to_its_slide(open_deck):
    pg = open_deck([
        {"layout": "blank", "sid": f"s{n}", "annots": [
            {"k": "text", "x": 8, "y": 10, "w": 40, "text": f"Slide {n}"},
            PICTURE]}
        for n in range(4)])
    keys(pg, "Control+Alt+m")
    pg.wait_for_timeout(500)
    pg.keyboard.type("Check this")
    keys(pg, "Control+Enter")
    pg.evaluate("SemApp.deckGo(3)")
    pg.wait_for_timeout(700)
    pg.evaluate("""() => {[...document.querySelectorAll('button')].find(b=>
      /^All slides/.test(b.textContent.trim())&&b.getClientRects().length)
      .click();}""")
    pg.wait_for_timeout(300)
    press(pg, ".cmt-card .cmt-text", .2)
    pg.wait_for_timeout(500)
    assert pg.evaluate("SemApp.deckWhere().slide") == 0


def test_slides_picked_by_key_are_let_go_when_you_move_on(open_deck):
    pg = open_deck([{"layout": "blank", "sid": f"s{i}", "annots": [
        {"k": "text", "oid": f"w{i}", "x": 8, "y": 10, "w": 40, "size": 4,
         "text": f"Slide {i}"}, PICTURE]} for i in range(5)])

    def strip():
        return pg.evaluate("""(()=>{const b=document.getElementById(
            'film-pickbar');return [b.hidden,[...document.querySelectorAll(
            '#film-list .film-row.picked')].map(r=>+r.dataset.idx)]})()""")

    def words():
        return [s["annots"][0]["text"] for s in deck(pg)]

    press(pg, '#film-list .film-row[data-idx="0"] .film-label')
    keys(pg, "Shift+ArrowDown", "Shift+ArrowDown")
    assert strip() == [False, [0, 1, 2]]
    keys(pg, "Shift+ArrowUp")
    assert strip() == [False, [0, 1]]
    # on to the next slide: nothing is picked, and Delete is for that one
    keys(pg, "ArrowDown")
    assert strip() == [True, []]
    keys(pg, "Delete")
    assert words() == ["Slide 0", "Slide 2", "Slide 3", "Slide 4"]
    # with them still picked it is for them all, and one undo back
    keys(pg, "Shift+ArrowDown", "Delete")
    assert words() == ["Slide 0", "Slide 4"]
    keys(pg, "Control+z")
    assert words() == ["Slide 0", "Slide 2", "Slide 3", "Slide 4"]
