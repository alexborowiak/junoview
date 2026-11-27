"""A press that stops its click still closes a menu open elsewhere, driven
in a real browser.

Menus close on a press outside them, which listens on the document as the
click comes back up, and many buttons and surfaces stop their click before
it gets there.

In a project of a notes page and a talk, at 1100 px beside the project's
files: a folded group of the notes page's Home is a button, and with its
pop-up open a press on a card's tick (a button that stops its click) closes
it. A note's own Note menu closes on a press in the words of the note (open
over the board, which stops its clicks). In the talk: with the strip's
right-click menu open, a press on a folded ribbon group's button closes the
menu and the button's pop-up stays open (a menu a press opens is never
closed by that press), and a press inside the pop-up on its own label leaves
it open. Every press is the mouse's own.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import ROOT, center, click, launch, serve
from junoview.web import build_web
from test_notes_rows_in_a_browser import _files, _page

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


def _shown(pg, sel):
    return pg.evaluate("""q=>{const m=document.querySelector(q);
      return !!(m&&!m.hidden&&m.getClientRects().length);}""", sel)


# a folded group of the notes page's Home (Links, on Insert, has its row at
# every width)
FOLDED = """[...document.querySelectorAll('#edit-tools .rbn-grp.rbn-folded '
  +'.rbn-foldbtn')].filter(b=>b.getClientRects().length).map(b=>'.'+[...b
  .closest('.rbn-grp').classList].find(c=>/^rbn-(?!grp|folded|foldfirst)/
  .test(c)))"""


def test_a_press_that_stops_its_click_closes_the_notes_ribbons_pop_up(
        browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path, w=1100)
    _files(pg, True)
    time.sleep(.6)
    # a note being taken, so Home has its Font, Styles and Paragraph too,
    # and a folded group's door at 1100 px beside the files
    pg.evaluate("document.getElementById('jn-new-note').click()")
    time.sleep(.6)
    doors = pg.evaluate(FOLDED)
    assert doors, "no folded group on Home at 1100 px beside the files"
    door, pop = f"{doors[0]} .rbn-foldbtn", f"{doors[0]} .rbn-foldmenu"
    pg.keyboard.press("Escape")
    time.sleep(.5)
    doors = pg.evaluate(FOLDED)
    if doors:
        door, pop = f"{doors[0]} .rbn-foldbtn", f"{doors[0]} .rbn-foldmenu"
    else:
        pg.evaluate("document.getElementById('jn-new-note').click()")
        time.sleep(.6)
    # a press on a card's tick, a button that stops its click (and opens no
    # menu of its own, which would close the pop-up anyway)
    click(pg, door)
    assert _shown(pg, pop)
    pg.evaluate("document.querySelector('#deck-notes .jn-card[data-id=\"k5\"]')"
                ".scrollIntoView({block:'center'})")
    time.sleep(.3)
    pg.hover('#deck-notes .jn-card[data-id="k5"]')
    time.sleep(.2)
    click(pg, '#deck-notes .jn-card[data-id="k5"] .jn-tick')
    assert not _shown(pg, pop), "the pop-up stayed open over the board"
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # a press in the words of a note open over the board (which stops its
    # clicks): the note's own Note menu closes
    click(pg, '#deck-notes .jn-card[data-id="k3"] .jn-title')
    pg.wait_for_function("!!document.querySelector('.jn-modal .jn-ed-body')",
                         timeout=5000)
    click(pg, ".jn-modal .jn-ed-menu")
    menus = ("[...document.querySelectorAll('.jn-menu')].filter(m=>"
             "!m.hidden&&m.getClientRects().length).length")
    assert pg.evaluate(menus) == 1
    click(pg, ".jn-modal .jn-ed-body")
    assert pg.evaluate(menus) == 0, "the note's menu stayed open"
    pg.keyboard.press("Escape")
    time.sleep(.5)
    assert not errors, errors
    ctx.close()


def test_a_right_click_menu_closes_on_a_door_that_opens_its_own(
        browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path, w=1100)
    pg.evaluate("n => SemApp.deckChoose(n)", "sea-ice")
    time.sleep(1.5)
    doors = pg.evaluate("""[...document.querySelectorAll(
      '#edit-tools .rbn-grp.rbn-folded .rbn-foldbtn')].filter(b=>
      b.getClientRects().length).map(b=>'.'+[...b.closest('.rbn-grp')
      .classList].find(c=>/^rbn-(?!grp|folded|foldfirst)/.test(c)))""")
    assert doors, "no folded group at 1100 px"
    door = f"{doors[0]} .rbn-foldbtn"
    pop = f"{doors[0]} .rbn-foldmenu"
    row = center(pg, "#film-list .film-row")
    pg.mouse.click(row[0], row[1], button="right")
    time.sleep(.5)
    assert _shown(pg, "#film-menu")
    click(pg, door)
    assert not pg.evaluate("!!document.getElementById('film-menu')"), \
        "the strip's menu stayed open"
    # the door's own pop-up, opened by the same press, is open
    assert _shown(pg, pop)
    # a press inside it, on nothing that acts, leaves it open
    box = pg.evaluate(f"""(()=>{{const r=document.querySelector('{pop}')
      .getBoundingClientRect();return [r.left+3,r.top+3];}})()""")
    pg.mouse.click(box[0], box[1])
    time.sleep(.4)
    assert _shown(pg, pop)
    pg.keyboard.press("Escape")
    assert not errors, errors
    ctx.close()
