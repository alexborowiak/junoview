# ruff: noqa: F811
"""A layout's slots for a picture, a table, a chart, a caption, a logo, a
background, a footer and the slide number, in a browser.

The builder offers twelve kinds, and a slot dragged near the page's
middle snaps to it with a line. A layout with picture, table and chart
slots laid onto a slide puts the slide's own picture (keeping its shape)
and table into their slots and leaves an empty chart slot that says what
goes in it; a click makes a chart there. The slide number box shows the
slide's number. A background slot puts its picture behind everything.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import os

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "text", "x": 8, "y": 8, "w": 50, "text": "Results"},
        {"k": "image", "x": 60, "y": 50, "w": 10, "h": 17.78, "src": SQUARE},
        {"k": "table", "x": 10, "y": 60, "w": 30, "h": 20, "grid": 1,
         "rows": [["a", "b"], ["1", "2"]]}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17.78,
         "src": SQUARE}]},
]

LAYOUT = [
    {"k": "text", "x": 5, "y": 4, "w": 90, "h": 10, "text": "Title",
     "size": 5, "b": 1, "style": "h1"},
    {"k": "cell", "want": "picture", "x": 5, "y": 18, "w": 40, "h": 40},
    {"k": "cell", "want": "table", "x": 50, "y": 18, "w": 45, "h": 30},
    {"k": "cell", "want": "chart", "x": 50, "y": 52, "w": 45, "h": 36},
    {"k": "text", "role": "footer", "x": 6, "y": 92, "w": 60, "h": 5,
     "text": "Footer", "size": 1.8, "style": "small"},
    {"k": "text", "role": "num", "x": 86, "y": 92, "w": 8, "h": 5,
     "text": "{n}", "size": 1.8, "style": "small", "align": "right"},
]

SLIDES = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides")


def _apply(pg, layout_id):
    pg.evaluate("""(id=>{const b=document.querySelector(
      '#layout-menu-grid .lay[data-lay="'+id+'"]');b.click();})""",
                layout_id)
    pg.wait_for_timeout(500)


def test_a_layout_puts_the_slides_things_into_their_slots(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("""(it=>{window.SemDeckLayoutSave('','Results',it,'');})""",
                LAYOUT)
    pg.wait_for_timeout(300)
    lay = pg.evaluate("window.SemDeckParse(window.SemDeckFileHtml())"
                      ".presentations[0].layouts.slice(-1)[0].id")
    _apply(pg, lay)
    a = pg.evaluate(SLIDES + "[0].annots")
    img = next(x for x in a if x["k"] == "image")
    tab = next(x for x in a if x["k"] == "table")
    # the square picture keeps its shape, as large as fits, centred
    assert abs(img["w"] - 22.5) < 0.1 and abs(img["h"] - 40) < 0.1
    assert abs(img["x"] - (5 + (40 - 22.5) / 2)) < 0.1 and img["y"] == 18
    assert (tab["x"], tab["y"], tab["w"], tab["h"]) == (50, 18, 45, 30)
    assert tab["rows"] == [["a", "b"], ["1", "2"]]
    chart = next(x for x in a if x["k"] == "cell")
    assert chart["want"] == "chart" and chart.get("ref") is None
    num = next(x for x in a if x.get("role") == "num")
    assert num["text"] == "{n}" and "ph" not in num
    foot = next(x for x in a if x.get("role") == "footer")
    assert foot["ph"] == 1
    # typed words went to the title slot
    title = next(x for x in a if x.get("text") == "Results")
    assert (title["x"], title["y"], title["w"]) == (5, 4, 90)
    # the empty chart slot says what goes in it, and the number is drawn
    said = pg.evaluate("Array.from(document.querySelectorAll('#deck-stage "
                       ".an-cellpick')).map(b=>b.textContent)")
    assert said == ["Click to add a chart"]
    assert pg.evaluate("""Array.from(document.querySelectorAll(
      '#deck-stage .an-text .an-tx')).map(e=>e.textContent.trim())
      .indexOf('1')>=0""")
    shot = os.environ.get("JV_SHOT")
    if shot:
        pg.screenshot(path=shot)
    # a click on it makes a chart in its place
    pg.click("#deck-stage .an-cellpick")
    pg.wait_for_timeout(500)
    a = pg.evaluate(SLIDES + "[0].annots")
    ch = next(x for x in a if x["k"] == "chart")
    assert (ch["x"], ch["y"], ch["w"], ch["h"]) == (50, 52, 45, 36)
    assert ch.get("slot")
    # one Ctrl+Z puts the slot back
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert any(x["k"] == "cell" and x.get("want") == "chart"
               for x in pg.evaluate(SLIDES + "[0].annots"))


def test_a_background_slot_puts_its_picture_behind(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("""(it=>{window.SemDeckLayoutSave('','Backdrop',it,'');})""",
                [{"k": "cell", "want": "bg", "x": 0, "y": 0, "w": 100,
                  "h": 100},
                 {"k": "text", "x": 5, "y": 4, "w": 90, "h": 10,
                  "text": "Title", "size": 5, "b": 1, "style": "h1"}])
    pg.wait_for_timeout(300)
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    lay = pg.evaluate("window.SemDeckParse(window.SemDeckFileHtml())"
                      ".presentations[0].layouts.slice(-1)[0].id")
    _apply(pg, lay)
    a = pg.evaluate(SLIDES + "[1].annots")
    # first in the list is drawn first: behind everything
    assert a[0]["k"] == "image"
    assert (a[0]["x"], a[0]["y"], a[0]["w"], a[0]["h"]) == (0, 0, 100, 100)
    # a square on a 16:9 page fills it, showing its middle
    assert a[0]["win"]["w"] == 100 and abs(a[0]["win"]["h"] - 56.25) < 0.1


def test_the_builder_offers_the_kinds_and_snaps(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('hm-lay-new').click()")
    pg.wait_for_selector("#lay-make .lb-board", state="visible")
    names = pg.evaluate("Array.from(document.querySelectorAll('#lay-make "
                        ".lb-bar .dg-b')).map(b=>b.textContent.trim())")
    for n in ("Title", "Heading", "Body text", "Caption", "Figure panel",
              "Picture", "Table", "Chart", "Logo", "Background", "Footer",
              "Slide number"):
        assert n in names, (n, names)
    pg.evaluate("""Array.from(document.querySelectorAll(
      '#lay-make .lb-bar .dg-b')).find(b=>b.textContent.trim()==='Picture')
      .click()""")
    pg.wait_for_timeout(200)
    labels = pg.evaluate("Array.from(document.querySelectorAll('#lay-make "
                         ".lb-slot .lb-lab')).map(l=>l.textContent)")
    assert labels == ["Title", "Picture"]
    # drag the picture so its middle comes within a whisker of the page's
    xy = pg.evaluate("""(()=>{const s=document.querySelectorAll(
      '#lay-make .lb-slot')[1],b=document.querySelector('#lay-make .lb-board')
      .getBoundingClientRect(),r=s.getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2,b.width];})()""")
    # the slot is 44% wide at x 6: its middle at 28%; to 49.4% is +21.4%
    dx = xy[2] * 0.214
    pg.mouse.move(xy[0], xy[1])
    pg.mouse.down()
    pg.mouse.move(xy[0] + dx / 2, xy[1], steps=3)
    pg.mouse.move(xy[0] + dx, xy[1], steps=3)
    guides = pg.evaluate("document.querySelectorAll('#lay-make "
                         ".lb-guide.lb-gx').length")
    pg.mouse.up()
    pg.wait_for_timeout(200)
    assert guides == 1
    x = pg.evaluate("parseFloat(document.querySelectorAll('#lay-make "
                    ".lb-slot')[1].style.left)")
    assert x == 28                       # 50 - 44/2: its middle on the page's
    assert pg.evaluate("document.querySelectorAll('#lay-make "
                       ".lb-guide').length") == 0
