"""Gallery, in the browser.

With no picture among the notes, Gallery is not beside Grid and List; with
three notes with pictures, it is. Pressed: every tile is one height, a note's
first picture is its cover (a second is not shown), a note with none shows
its text; Grid again restores the grid.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import ROOT, launch, serve
from junoview.web import build_web
from test_notes_rows_in_a_browser import PAGE, _files, _page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture()
def browser():
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    b = launch(pw)
    if b is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    yield b
    b.close()
    pw.stop()


GAL = "#deck-notes .fdp-viewb[data-view=gallery]"


def test_the_gallery(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    assert pg.evaluate(f"document.querySelector('{GAL}').hidden")
    pg.evaluate("""p=>{function pic(c,w,h){const cv=document.createElement('canvas');
      cv.width=w;cv.height=h;const x=cv.getContext('2d');x.fillStyle=c;
      x.fillRect(0,0,w,h);return {id:'p'+c.slice(1),src:cv.toDataURL(),w:w,h:h};}
      SemApp.notesDo(p,[
       {k:'put',note:{id:'g1',title:'Ice',text:'',pics:[pic('#123456',400,300)],
         made:1,at:1}},
       {k:'put',note:{id:'g2',title:'Site',text:'',pics:[pic('#345678',300,400),
         pic('#567890',300,300)],made:1,at:1}},
       {k:'put',note:{id:'g3',title:'Board',text:'',pics:[pic('#789012',600,300)],
         made:1,at:1}}]);}""", PAGE)
    time.sleep(.6)
    assert not pg.evaluate(f"document.querySelector('{GAL}').hidden")
    pg.evaluate(f"document.querySelector('{GAL}').click()")
    time.sleep(.8)
    assert pg.evaluate("document.getElementById('deck-notes').classList"
                       ".contains('is-gallery')")
    heights = pg.evaluate("[...new Set([...document.querySelectorAll("
                          "'#deck-notes .jn-card')].map(c=>Math.round("
                          "c.getBoundingClientRect().height)))]")
    assert len(heights) == 1, heights
    shown = pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-card"
                        "[data-id=g2] .jn-pics img')].map(i=>getComputedStyle(i)"
                        ".display!=='none')")
    assert shown == [True, False]
    cover = pg.evaluate("document.querySelector('#deck-notes .jn-card[data-id=g1]"
                        " .jn-pics').getBoundingClientRect().height")
    assert 150 <= cover <= 170
    pg.evaluate("document.querySelector('#deck-notes .fdp-viewb[data-view=grid]')"
                ".click()")
    time.sleep(.5)
    assert not pg.evaluate("document.getElementById('deck-notes').classList"
                           ".contains('is-gallery')")
    assert not errors, errors
    ctx.close()


def test_an_open_note_with_pictures_stays_in_the_window(browser, site, tmp_path):
    """Design pass 32: a note of three pictures opened under the ribbon ran
    past the foot of the window, its Note menu and Close out of sight, and
    its pictures filled the box over its title. The box is no taller than
    the room under the ribbon; three pictures are one row of tiles, and the
    title is in sight under them."""
    ctx, pg, errors = _page(browser, site, tmp_path)
    _files(pg, False)
    src = pg.evaluate("""(()=>{const c=document.createElement('canvas');
      c.width=900;c.height=600;const g=c.getContext('2d');g.fillStyle='#3a6';
      g.fillRect(0,0,900,600);return c.toDataURL('image/png');})()""")
    pics = [{"id": f"q{i}", "src": src, "w": 900, "h": 600} for i in range(3)]
    pg.evaluate("([p,ps])=>SemApp.notesDo(p,[{k:'put',note:{id:'pp',"
                "title:'Field sites',text:'Three sites.',pics:ps,made:1,at:1}}])",
                [PAGE, pics])
    time.sleep(.8)
    pg.evaluate("document.querySelector('#deck-notes .jn-card[data-id=\"pp\"] "
                ".jn-title').click()")
    time.sleep(1)
    got = pg.evaluate("""(()=>{const e=document.querySelector('.jn-modal>.jn-ed'),
      r=e.getBoundingClientRect(),
      t=e.querySelector('.jn-ed-title').getBoundingClientRect(),
      ps=[...e.querySelectorAll('.jn-ed-pic')]
        .map(p=>Math.round(p.getBoundingClientRect().top));
      return [Math.round(r.bottom),innerHeight,Math.round(t.bottom),
        new Set(ps).size];})()""")
    bottom, inner, title, rows = got
    assert bottom <= inner, got
    assert title <= bottom, got
    assert rows == 1, got
    pg.keyboard.press("Escape")
    time.sleep(.4)
    assert not errors, errors
    ctx.close()
