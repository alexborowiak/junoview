# ruff: noqa: F811
"""Insert > Image is a small pop-up of four, in a browser.

The four are From computer, From notebook, From web and From files. From
files lists every picture already added, the pictures inside
presentations among them, found by name and narrowed to one file, in a
list a dialog's size. All images has the same search and file filter.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``). Set
``JUNOVIEW_SHOTS`` to a folder to keep a screenshot of each step.
"""

from __future__ import annotations

import os
import time

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)
from test_project_picture_sources_in_a_browser import (  # noqa: F401
    B64,
    _show,
    page,
    site,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 60, "y": 50, "w": 20, "h": 30, "src": SQUARE,
     "fname": "square.png"}]}]

TILES = ("[...document.querySelectorAll('#pic-pick .pjt-tile')]"
         ".map(t=>[t.querySelector('.pjt-tile-nm').textContent,"
         "t.querySelector('.pjt-tile-in').textContent])")


def shot(pg, name):
    where = os.environ.get("JUNOVIEW_SHOTS")
    if where:
        pg.screenshot(path=os.path.join(where, f"{name}.png"))


def test_image_is_a_small_pop_up_of_four(open_deck):
    pg = open_deck(DECK)
    pg.evaluate("document.getElementById('rbn-tab-images').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('et-image').click()")
    pg.wait_for_selector("#pic-src:not([hidden])")
    rows = pg.evaluate("[...document.querySelectorAll('#pic-src .pic-src-t')]"
                       ".map(t=>t.textContent)")
    assert rows == ["From computer", "From notebook", "From web", "From a PDF",
                    "From files"]
    # under the button, and small: never the whole screen
    box = pg.evaluate("""(()=>{const m=document.getElementById('pic-src')
      .getBoundingClientRect(),b=document.getElementById('et-image')
      .getBoundingClientRect();return {gap:m.top-b.bottom,w:m.width,
      h:m.height};})()""")
    assert 0 <= box["gap"] <= 12 and box["w"] < 400 and box["h"] < 360, box
    shot(pg, "p1-pop-up")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert pg.evaluate("document.getElementById('pic-src').hidden")

    # From web: a web address asked for
    pg.evaluate("document.getElementById('et-image').click()")
    pg.wait_for_selector("#pic-src:not([hidden])")
    pg.evaluate("document.querySelector('#pic-src [data-src=web]').click()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    assert "A picture from the web" in pg.inner_text("#ask-dlg")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    # From files: the picture already in this presentation
    pg.evaluate("document.getElementById('et-image').click()")
    pg.wait_for_selector("#pic-src:not([hidden])")
    pg.evaluate("document.querySelector('#pic-src [data-src=files]').click()")
    pg.wait_for_selector("#pic-pick:not([hidden])")
    assert pg.evaluate(TILES) == [["square.png", "In this file"]]
    # it opens wide, and as tall as the pictures there are, to see the
    # pictures large
    big = pg.evaluate("(()=>{const r=document.getElementById('pic-pick')"
                      ".getBoundingClientRect();return [r.width/innerWidth,"
                      "r.height/innerHeight]})()")
    assert big[0] > 0.75 and 0.3 < big[1] < 0.6, big
    shot(pg, "p2-from-files")
    pg.fill("#pic-pick-q", "nothing like it")
    pg.wait_for_timeout(200)
    assert pg.evaluate(TILES) == []
    assert "No picture matches" in pg.inner_text("#pic-pick-grid")
    pg.fill("#pic-pick-q", "squ")
    pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('#pic-pick .pjt-tile').click()")
    pg.wait_for_timeout(600)
    assert pg.evaluate("document.getElementById('pic-pick').hidden")
    srcs = pg.evaluate("SemApp.deckAnnots().filter(a=>a.k==='image')"
                       ".map(a=>a.src.length)")
    assert len(srcs) == 2 and srcs[0] == srcs[1], srcs
    # the list has the one picture, used twice
    pg.evaluate("SemApp.picFiles()")
    pg.wait_for_selector("#pic-pick:not([hidden])")
    pg.fill("#pic-pick-q", "")
    pg.wait_for_timeout(200)
    assert pg.evaluate(TILES) == [["square.png", "In this file"]]


def test_from_files_in_a_project_lists_pictures_inside_its_files(page):
    pg = page
    _show(pg, "d:Climate - Intro")
    pg.wait_for_function("SemApp.deckState().name==='Climate - Intro'")
    # a picture inside the presentation, as an imported .pptx has them
    pg.evaluate("""(b)=>{const p=SemApp.deckPres();
      p.slides[0].annots=(p.slides[0].annots||[]).concat([{k:'image',x:5,
        y:5,w:20,h:20,src:'data:image/png;base64,'+b,fname:'slide-pic.png'}]);
      SemApp.deckGo(1);SemApp.deckGo(0);}""", B64["wide"])
    time.sleep(0.6)
    pg.evaluate("document.getElementById('et-pimage').click()")
    pg.wait_for_selector("#pic-pick:not([hidden])")
    got = dict(pg.evaluate(TILES))
    assert got["slide-pic.png"] == "In this file", got
    assert "map.png" in got
    # this file's first
    assert pg.evaluate(TILES)[0][1] == "In this file"
    shot(pg, "p3-from-files-project")
    # narrowed to this file
    pg.select_option("#pic-pick-in", "d:Climate - Intro")
    pg.wait_for_timeout(200)
    assert all(w == "In this file" for _, w in pg.evaluate(TILES))
    pg.select_option("#pic-pick-in", "")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    # All images: found by name, narrowed to one file
    _show(pg, "g:images")
    pg.wait_for_selector("#pfp-img-find")
    def shown():
        return pg.evaluate("[...document.querySelectorAll('#pfp-images "
                           ".pfp-img-row, #pfp-images .pfp-tile')]"
                           ".filter(e=>!e.hidden).length")
    n = shown()
    assert n >= 2
    pg.fill("#pfp-img-find", "slide-pic")
    pg.wait_for_timeout(200)
    assert shown() == 1
    pg.fill("#pfp-img-find", "")
    pg.wait_for_timeout(200)
    # a collection of the pictures in use: no "not used" choice
    assert "unused" not in pg.evaluate(
        "[...document.querySelectorAll('#pfp-img-in option')].map(o=>o.value)")
    assert pg.evaluate("document.getElementById('pfp-img-every').hidden")
    pg.select_option("#pfp-img-in", "d:Climate - Methods")
    pg.wait_for_timeout(200)
    assert shown() < n
    # narrowed, Every file is the way back to the whole project
    pg.click("#pfp-img-every")
    pg.wait_for_timeout(200)
    assert shown() == n
    assert pg.evaluate("document.getElementById('pfp-img-in').value") == ""
    shot(pg, "p4-all-images")
