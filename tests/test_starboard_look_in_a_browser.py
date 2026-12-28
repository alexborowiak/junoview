"""A starboard's star, background and grid, in a real browser.

A new board shows a star and nothing else. The star drags, takes the
starting point with it, and is put away under an object. Home > Look has
Background, Grid and Star, each kept with the board and each undone by
Ctrl+Z, and the look can be made the one new boards start with.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import INIT, ROOT, launch, serve
from junoview.web import build_web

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
def pg(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1300, "height": 820})
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site)
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckState==='function'",
                           timeout=60000)
    time.sleep(1)
    _new(page, "pr-newstar")
    yield page
    assert not errors, errors
    ctx.close()
    browser.close()
    pw.stop()


def _new(pg, door):
    pg.evaluate(f"document.getElementById('{door}').click()")
    time.sleep(2)
    pg.keyboard.press("Enter")      # the question a new file asks: Create
    time.sleep(0.6)


def _click(pg, sel, text=None):
    c = pg.evaluate("""([sel,text]) => {let els=[...document.querySelectorAll(sel)]
      .filter(e=>e.offsetParent!==null);
      if(text) els=els.filter(e=>e.textContent.indexOf(text)>=0);
      const e=els[0]; if(!e) return null;
      e.scrollIntoView({block:'nearest'});   /* a menu longer than the window */
      const r=e.getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""", [sel, text])
    assert c, (sel, text)
    pg.mouse.move(c[0], c[1], steps=3)
    pg.mouse.click(c[0], c[1])
    time.sleep(0.5)


def _star(pg):
    return pg.evaluate("""() => {const e=document.querySelector('.sb-star');
      if(!e) return null; const r=e.getBoundingClientRect();
      return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,
        shown:getComputedStyle(e).visibility==='visible'};}""")


def _bg(pg):
    return pg.evaluate("document.getElementById('deck-stage').style.background")


def _look(pg):
    return pg.evaluate("SemApp.deckPres().sbl||null")


def _drag(pg, a, b):
    pg.mouse.move(*a)
    pg.mouse.down()
    pg.mouse.move(*b, steps=8)
    pg.mouse.up()
    time.sleep(0.6)


def test_a_new_board_shows_a_star_and_nothing_else(pg):
    st = _star(pg)
    mid = pg.evaluate("""() => {const r=document.getElementById('deck-stage')
      .getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];}""")
    assert st["shown"] and st["w"] == 24
    assert abs(st["x"] - mid[0]) < 3 and abs(st["y"] - mid[1]) < 3
    assert "gradient" not in _bg(pg) and _look(pg) is None
    assert pg.evaluate("""() => [...document.querySelectorAll(
      '#deck-stage .slide>*')].every(e=>getComputedStyle(e).borderStyle
      .indexOf('dashed')<0)""")
    assert pg.evaluate("document.querySelector('.sb-star').textContent") == ""


def test_the_star_moves_the_starting_point(pg):
    a = _star(pg)
    _drag(pg, (a["x"], a["y"]), (a["x"] + 130, a["y"] + 90))
    b = _star(pg)
    assert abs(b["x"] - a["x"] - 130) < 2 and abs(b["y"] - a["y"] - 90) < 2
    assert pg.evaluate("SemApp.deckPres().sbv.w") == 100
    pg.keyboard.press("Control+z")
    time.sleep(0.5)
    assert abs(_star(pg)["x"] - a["x"]) < 2
    pg.keyboard.press("Control+y")
    time.sleep(0.5)
    # Starting point goes to where the star was put
    _click(pg, "#rbn-tab-home")
    _click(pg, "#sb-start-go")
    time.sleep(0.8)
    assert abs(_star(pg)["x"] - a["x"]) < 3


def test_an_object_over_the_star_puts_it_away(pg):
    a = _star(pg)
    _click(pg, "#rbn-tab-text")
    _click(pg, "#tx-strip button")
    pg.mouse.click(a["x"], a["y"])      # a tool in the hand draws
    time.sleep(0.6)
    pg.keyboard.type("Centre idea")
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    assert pg.evaluate("SemApp.deckPres().slides[0].annots.length") == 1
    assert not pg.evaluate("SemApp.deckPres().sbv||null")
    assert not _star(pg)["shown"]
    c = pg.evaluate("""() => {const r=document.querySelector(
      '.annot-layer .an-item').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    _drag(pg, c, (c[0] + 220, c[1] + 160))
    assert _star(pg)["shown"]


def test_grid_background_and_star_are_the_boards_own(pg):
    _click(pg, "#rbn-tab-home")
    _click(pg, "#sb-grid")
    for kind in ("Dots", "Lines", "Graph paper"):
        _click(pg, "#sb-grid-menu .bg-w", kind)
        assert "gradient" in _bg(pg), kind
    assert _look(pg) == {"grid": "graph"}
    _click(pg, "#sb-grid-menu .bg-w", "Wide")
    _click(pg, "#sb-grid-menu .sw[title='Coral']")
    assert _look(pg)["gs"] == 2 and _look(pg)["gc"].lower() == "#ff6b57"
    assert "255, 107, 87" in _bg(pg)
    _click(pg, "#sb-grid-menu .bg-w", "None")
    assert "gradient" not in _bg(pg)
    pg.keyboard.press("Escape")
    # a ground that is a gradient is drawn, and hovering one shows it
    _click(pg, "#sb-bg")
    c = pg.evaluate("""() => {const r=[...document.querySelectorAll(
      '#bg-colour-menu .sw')].find(b=>b.title==='Dawn').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.move(*c)
    time.sleep(0.5)
    assert "linear-gradient" in _bg(pg)
    pg.mouse.move(60, 500)
    time.sleep(0.5)
    assert "linear-gradient" not in _bg(pg)
    pg.mouse.click(*c)
    time.sleep(0.6)
    assert "linear-gradient" in _bg(pg)
    assert "linear-gradient" in pg.evaluate(
        "SemApp.deckPres().tokens.c.page")
    # the star: bigger, another place, off
    _click(pg, "#sb-star")
    _click(pg, "#sb-star-menu .bg-w", "Large")
    assert _star(pg)["w"] == 40
    _click(pg, "#sb-star-menu .bg-w", "At the top left")
    frame = pg.evaluate("""() => {const r=document.querySelector(
      '#deck-stage>.slide').getBoundingClientRect();return [r.left,r.top];}""")
    st = _star(pg)
    assert abs(st["x"] - 20 - frame[0]) < 2 and abs(st["y"] - 20 - frame[1]) < 2
    _click(pg, "#sb-star-menu .sb-tick", "Show the star")
    assert _star(pg) is None
    pg.keyboard.press("Escape")
    # every one of them is a step Ctrl+Z takes back
    pg.keyboard.press("Control+z")
    time.sleep(0.5)
    assert _star(pg)["w"] == 40
    for _ in range(12):
        pg.keyboard.press("Control+z")
        time.sleep(0.25)
    assert _look(pg) is None and "gradient" not in _bg(pg)
    assert not pg.evaluate("((SemApp.deckPres().tokens||{}).c||{}).page||''")


def test_new_boards_can_start_with_this_look(pg):
    _click(pg, "#rbn-tab-home")
    _click(pg, "#sb-grid")
    # "Use for new starboards" is there only while it would change one
    foot = "!!document.querySelector('#sb-grid-menu .sb-foot')"
    assert not pg.evaluate(foot)
    _click(pg, "#sb-grid-menu .bg-w", "Dots")
    assert pg.evaluate(foot)
    _click(pg, "#sb-grid-menu .sb-foot")
    assert not pg.evaluate(foot)
    pg.keyboard.press("Escape")
    _new(pg, "pr-newstar")
    assert _look(pg) == {"grid": "dots"} and "gradient" in _bg(pg)
    # another kind of file has none of it
    _new(pg, "pr-newlog")
    assert pg.evaluate("document.getElementById('deck').dataset.kind") == "logbook"
    assert _bg(pg) == "" and _star(pg) is None


def test_the_show_has_the_grid_and_the_star_you_ask_for(pg):
    _click(pg, "#rbn-tab-home")
    _click(pg, "#sb-grid")
    _click(pg, "#sb-grid-menu .bg-w", "Lines")
    pg.keyboard.press("Escape")
    _click(pg, "#dc-play")
    time.sleep(1.5)
    assert "gradient" in _bg(pg) and _star(pg) is None
    pg.keyboard.press("Escape")
    time.sleep(1)
    _click(pg, "#sb-grid")
    _click(pg, "#sb-grid-menu .sb-tick", "while presenting")
    pg.keyboard.press("Escape")
    _click(pg, "#sb-star")
    _click(pg, "#sb-star-menu .sb-tick", "while presenting")
    pg.keyboard.press("Escape")
    _click(pg, "#dc-play")
    time.sleep(1.5)
    assert "gradient" not in _bg(pg) and _star(pg)["shown"]
    pg.keyboard.press("Escape")
    time.sleep(1)
    assert "gradient" in _bg(pg)


def test_a_bent_lines_corners_are_on_the_board_that_goes_out(pg):
    """A line's corners are [x, y] pairs; the board's extent read them as
    {x, y}, so a bend past everything else was cut off the exported page."""
    w = pg.evaluate("""() => {const p=SemApp.deckPres();
      p.slides[0].annots.push({k:'arrow',oid:'b1',x1:10,y1:10,x2:20,y2:10,
        mid:[[300,200]],color:'#ffffff'});
      SemApp.deckRender&&SemApp.deckRender();return 1;}""")
    assert w
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    html = open(dl.value.path(), encoding="utf-8").read()
    import re
    m = re.findall(r"\.print-page\{width:(\d+)px;height:(\d+)px", html)
    assert m and int(m[-1][0]) > 2500 and int(m[-1][1]) > 1200, m


def test_a_boards_design_tab_is_about_a_board(pg):
    _click(pg, "#rbn-tab-design")
    words = pg.evaluate("""() => [...document.querySelectorAll(
      '#edit-tools button')].filter(e=>e.offsetParent!==null)
      .map(e=>e.textContent.replace(/\\s+/g,' ').trim())""")
    assert "Background ▾" in words and "Theme colours" in words
    for gone in ("Match slide ▾", "Copy layout", "Header", "Footer",
                 "Page numbers", "This slide", "Corners and gaps"):
        assert gone not in words, gone
