"""The View tab in a real Chromium: its five groups at laptop sizes, the
group names under them at full size, Overlay options choosing which slides
and what, and Slides across showing its row of thumbnails.

The deck has twenty-four slides in twelve sections ("Course overview", from
decks_browser_helpers.library_file); each slide holds two text boxes.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import (
    ROOT,
    click,
    import_library,
    launch,
    library_file,
    open_page,
    ribbon_click,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview")
    yield url, lib
    stop()


@pytest.fixture(scope="module")
def browser():
    sync = pytest.importorskip("playwright.sync_api")
    with sync.sync_playwright() as pw:
        b = launch(pw)
        if b is None:
            pytest.skip("Chromium unavailable")
        yield b
        b.close()


def _open(browser, site, w=1366, h=768, light=False):
    url, lib = site
    ctx, pg, errors = open_page(browser, url, light=light, w=w, h=h)
    import_library(pg, lib)
    pg.evaluate("(n) => SemApp.deckChoose(n)", "Course overview")
    pg.wait_for_function("SemApp.deckState().name==='Course overview'",
                         timeout=20000)
    time.sleep(1.0)
    click(pg, "#rbn-tab-view")
    time.sleep(0.5)
    return ctx, pg, errors


def _dense(pg, on):
    if pg.evaluate("document.querySelector('.deck').classList"
                   ".contains('rbn-dense')") != on:
        # (Compact is in Window, which a laptop's width folds)
        ribbon_click(pg, "#vw-compact")
        time.sleep(1.2)


_TAB = """() => {const bar=document.getElementById('edit-tools'),
  br=bar.getBoundingClientRect(),
  gs=[...bar.querySelectorAll('.rbn-grp')].filter(g=>g.getClientRects().length);
  return {names:gs.map(g=>g.querySelector('.rbn-lab').textContent.trim()),
    folded:gs.filter(g=>g.classList.contains('rbn-folded')
      &&!g.classList.contains('rbn-compact')).length,
    viewFold:!document.getElementById('vw-morewrap').hidden,
    over:bar.scrollWidth-bar.clientWidth,
    labs:gs.map(g=>{const r=g.querySelector('.rbn-lab').getBoundingClientRect();
      return [Math.round(r.height),r.bottom<=br.bottom+0.5,r.top>=br.top]}),
    barH:Math.round(br.height)};}"""

GROUPS = ["Views", "Sections", "Guides", "Links", "Other slides", "Check",
          "Panels", "Window"]

_FOLDED = """() => [...document.querySelectorAll('#edit-tools .rbn-grp')]
  .filter(g=>g.getClientRects().length&&g.classList.contains('rbn-folded')
    &&!g.classList.contains('rbn-compact'))
  .map(g=>g.querySelector('.rbn-lab').textContent.trim())"""


@pytest.mark.parametrize("w,h", [(1366, 768), (1280, 720)])
def test_view_fits_a_laptop_in_its_named_groups(browser, site, w, h):
    """Every group on the row is named. Window holds the settings set once
    (Side tabs, Look at tabs, Move thumbnails ...) and has seven tiles, so
    at a laptop's width it is the one group the ribbon folds, into its own
    button, with nothing wrapping or spilling."""
    ctx, pg, errors = _open(browser, site, w, h)
    try:
        for dense in (True, False):
            _dense(pg, dense)
            click(pg, "#rbn-tab-view")
            time.sleep(0.6)
            got = pg.evaluate(_TAB)
            assert got["names"] == GROUPS, got
            # Sections folds first (rbn-foldfirst), then Window
            assert pg.evaluate(_FOLDED) in ([], ["Window"], ["Sections"],
                                            ["Sections", "Window"]), (dense, got)
            assert not got["viewFold"], (dense, got)
            assert got["over"] <= 1, (dense, got)
            if dense:
                # Compact: the name is a 1px clipped box until hovered
                assert all(lab[0] <= 1 for lab in got["labs"]), got
                assert got["barH"] == 59
            else:
                # full size: every name stands under its group, in the bar
                assert all(lab[0] >= 9 and lab[1] and lab[2]
                           for lab in got["labs"]), got
                assert got["barH"] == 80
        assert not errors, errors
    finally:
        ctx.close()


_GHOSTS = """() => {const l=document.querySelector('.deck-ghost-layer');
  return l?[...l.children].map(g=>+g.dataset.slide.replace('Slide ','')
    +(g.classList.contains('is-content')?0.5:0)):null;}"""


def _row(pg, value):
    click(pg, f'#vw-other-panel input[value="{value}"]')
    time.sleep(0.4)


def test_overlay_options_choose_the_slides_and_what(browser, site):
    ctx, pg, errors = _open(browser, site)
    try:
        # the overlay in words, on: every other slide
        click(pg, "#vw-other-slides")
        assert pg.evaluate("document.getElementById('vw-other-slides')"
                           ".getAttribute('aria-pressed')") == "true"
        assert len(pg.evaluate(_GHOSTS)) == 23
        click(pg, "#vw-other-opts")
        assert pg.evaluate("!document.getElementById('vw-other-panel').hidden")
        # nothing is drawn on the slide to say which slides these are; the
        # options say it, once, in the strip's numbers
        assert pg.evaluate("""[...document.querySelectorAll(
          '.deck-ghost-slide')].every(g=>getComputedStyle(g,'::before')
          .content==='none')""")
        now = "document.querySelector('#vw-other-panel .ovl-now').textContent"
        assert pg.evaluate(now) == "Drawn over slide 1: slides 2 to 24."
        # the slides either side of slide 1: slide 2
        _row(pg, "near")
        assert pg.evaluate(_GHOSTS) == [2]
        assert pg.evaluate(now) == "Drawn over slide 1: slide 2."
        # a range, typed: from 5 to 7
        click(pg, "#vw-other-panel .ovl-num", 0)
        pg.keyboard.press("Control+a")
        pg.keyboard.type("5")
        click(pg, "#vw-other-panel .ovl-num", 1)
        pg.keyboard.press("Control+a")
        pg.keyboard.type("7")
        time.sleep(0.4)
        assert pg.evaluate("document.querySelector('#vw-other-panel "
                           "input[value=range]').checked")
        assert pg.evaluate(_GHOSTS) == [5, 6, 7]
        assert pg.evaluate(now) == "Drawn over slide 1: slides 5 to 7."
        # a section: Topic 3 is slides 5 and 6
        pg.select_option("#vw-other-panel .ovl-sec", label="Topic 3: Currents")
        time.sleep(0.4)
        assert pg.evaluate(_GHOSTS) == [5, 6]
        # faint copies, kept by this browser
        _row(pg, "copies")
        assert pg.evaluate(_GHOSTS) == [5.5, 6.5]
        # nothing of a kind the slides do not have... and nothing at all
        # once their one kind is unticked
        _row(pg, "text")
        assert pg.evaluate(_GHOSTS) == []
        _row(pg, "text")
        # Escape closes the panel and nothing else
        pg.keyboard.press("Escape")
        time.sleep(0.4)
        assert pg.evaluate("document.getElementById('vw-other-panel').hidden")
        assert pg.evaluate("document.body.classList.contains('slide-editing')")
        assert pg.evaluate(_GHOSTS) == [5.5, 6.5]
        assert pg.evaluate("JSON.parse(localStorage.getItem("
                           "'junoview:deck:overlay'))") == {"off": [],
                                                            "as": "copies"}
        assert not errors, errors
    finally:
        ctx.close()


def test_overlay_options_in_light_and_off_again(browser, site):
    ctx, pg, errors = _open(browser, site, light=True)
    try:
        # a pressed toggle looks pressed in Light
        click(pg, "#vw-other-slides")
        bg = pg.evaluate("""() => [getComputedStyle(document.getElementById(
          'vw-other-slides')).backgroundColor,getComputedStyle(
          document.getElementById('vw-rulers')).backgroundColor]""")
        assert bg[0] != bg[1], bg
        click(pg, "#vw-other-slides")
        assert pg.evaluate(_GHOSTS) is None
        # choosing in the panel turns it on
        click(pg, "#vw-other-opts")
        _row(pg, "near")
        assert pg.evaluate(_GHOSTS) == [2]
        assert pg.evaluate("document.getElementById('vw-other-slides')"
                           ".getAttribute('aria-pressed')") == "true"
        assert not errors, errors
    finally:
        ctx.close()


def test_slides_across_shows_its_row_of_thumbnails(browser, site):
    ctx, pg, errors = _open(browser, site)
    try:
        click(pg, "#vw-scroll-dir")
        time.sleep(1.5)
        got = pg.evaluate("""() => {const r=document.getElementById('sv-rail'),
          b=r.getBoundingClientRect(),st=document.getElementById('deck-stage')
          .getBoundingClientRect();
          return {hidden:r.hidden,kept:r.classList.contains('kept'),
            vis:getComputedStyle(r).visibility,h:Math.round(b.height),
            above:st.bottom<=b.top+1,
            btn:document.getElementById('vw-scroll-rail').getAttribute(
              'aria-pressed')};}""")
        # on means you see it: kept up, in the layout, the page above it
        assert got == {"hidden": False, "kept": True, "vis": "visible",
                       "h": got["h"], "above": True, "btn": "true"}, got
        assert got["h"] > 40
        # Thumbnail row off: gone
        click(pg, "#vw-scroll-rail")
        time.sleep(0.8)
        assert pg.evaluate("document.getElementById('sv-rail').hidden")
        assert not errors, errors
    finally:
        ctx.close()
