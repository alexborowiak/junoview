"""Left and Right between parts, in a real Chromium.

A talk of three parts made with the sheet bar's Add, with the keys' switch
turned on in Settings by a real click. In the editor, Left and Right go
between parts and Up and Down step slides. While presenting, a part opens
at its start the first time and where the show left it after. The
presenter window's keys do the same. The Talk panel lists the parts to go
to and holds the switch. In a plain deck nothing changes.

The switch has three choices: no keys, Left and Right, or Shift with them.
With the slides across, bare Left and Right move between slides and the
jump is on Shift whichever way was chosen.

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
    make_talk,
    open_page,
    ribbon_click,
    serve,
    stage_click,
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


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    url, lib = site
    with sync.sync_playwright() as pw:
        browser = launch(pw)
        if browser is None:
            pytest.skip("Chromium unavailable")
        ctx, pg, errors = open_page(browser, url)
        import_library(pg, lib)
        make_talk(pg)
        # the switch, clicked in Combine's Settings: one of three ways,
        # Left and Right
        click(pg, "#rbn-tab-view")
        ribbon_click(pg, "#pz-settings")
        click(pg, "#pz-keys-arrows")
        click(pg, "#pz-done")
        assert pg.evaluate("localStorage.getItem('junoview:parts-keys')") \
            == "1"
        yield pg
        assert not errors, errors
        browser.close()


def _slide(page):
    return page.evaluate("SemApp.deckState().slide")


def _press(page, key, wait=0.6):
    page.keyboard.press(key)
    time.sleep(wait)
    return _slide(page)


def _present_from(page, idx):
    page.evaluate("document.getElementById('film-list').scrollTop=0")
    row = f'#film-list .film-row[data-idx="{idx}"]'
    # the talk's own slides head themselves, closed while you stand in a
    # part: their heading opens them
    if not page.evaluate("(s) => !!document.querySelector(s)", row):
        click(page, "#film-list .film-talk .film-sec-t")
    click(page, row + " .film-label")
    stage_click(page)
    page.keyboard.press("F5")
    time.sleep(1.5)
    assert not page.evaluate("document.getElementById('deck').classList"
                             ".contains('editing')")


def test_in_the_editor_left_and_right_go_between_parts(page):
    stage_click(page)
    assert _slide(page) == 15                    # in Discussion
    assert _press(page, "ArrowLeft") == 11       # Results, its start
    assert _press(page, "ArrowDown") == 12       # Down steps a slide
    assert _press(page, "ArrowLeft") == 8        # Methods
    assert _press(page, "ArrowRight") == 12      # Results, where you left it
    assert _press(page, "PageDown") == 13        # the clicker's key: a slide
    # the slide's own buttons say which keys are which now
    assert "Page Down" in page.evaluate(
        "document.getElementById('deck-next').title")


def test_presenting_a_part_opens_at_its_start_then_where_you_left_it(page):
    _present_from(page, 0)
    assert _slide(page) == 0
    assert _press(page, "ArrowRight", 0.8) == 8      # Methods, its start
    assert _press(page, "ArrowDown") == 9
    assert _press(page, "ArrowRight", 0.8) == 11     # Results, its start
    assert _press(page, "ArrowLeft", 0.8) == 9       # the wrong key: back
    assert _press(page, "Space") == 10               # Space: one slide
    page.keyboard.press("Escape")
    time.sleep(1.0)
    # a new show starts every part at its start again
    _present_from(page, 0)
    assert _press(page, "ArrowRight", 0.8) == 8
    page.keyboard.press("Escape")
    time.sleep(1.0)


def test_the_presenter_windows_keys_are_the_shows(page):
    _present_from(page, 0)
    with page.expect_popup(timeout=10000) as pop:
        page.keyboard.press("n")
    pv = pop.value
    time.sleep(2.0)
    pv.keyboard.press("ArrowRight")
    time.sleep(0.8)
    assert _slide(page) == 8
    pv.keyboard.press("ArrowRight")
    time.sleep(0.8)
    assert _slide(page) == 11
    pv.keyboard.press("ArrowLeft")
    time.sleep(0.8)
    assert _slide(page) == 8
    pv.keyboard.press("ArrowDown")
    time.sleep(0.6)
    assert _slide(page) == 9
    page.keyboard.press("Escape")
    time.sleep(1.0)


def test_the_talk_panel_lists_the_parts_and_holds_the_switch(page):
    _present_from(page, 0)
    click(page, "#talkbtn")
    rows = page.evaluate("""() => ({part:!document.getElementById('tk-parts')
        .hidden,keys:!document.getElementById('tk-pkeys').hidden,
      opts:[...document.querySelectorAll('#talk-part option')].map(o=>
        o.textContent+(o.selected?'*':'')),
      state:document.querySelector('#talk-pkeys .tk-state').textContent,
      pressed:document.getElementById('talk-pkeys').getAttribute(
        'aria-pressed')})""")
    assert rows == {"part": True, "keys": True,
                    "opts": ["Thesis defence*", "Methods", "Results",
                             "Discussion"],
                    "state": "← → sections", "pressed": "true"}

    def go_to(name):
        val = page.evaluate("""(n) => [...document.querySelectorAll(
          '#talk-part option')].find(o=>o.textContent===n).value""", name)
        page.select_option("#talk-part", val)
        time.sleep(0.7)
        return _slide(page)

    assert go_to("Results") == 11
    assert _press(page, "ArrowDown") == 12
    assert go_to("Discussion") == 15
    assert go_to("Results") == 12        # where this show left it
    # the list follows the show
    page.keyboard.press("ArrowRight")
    time.sleep(0.7)
    assert page.evaluate("document.getElementById('talk-part')"
                         ".selectedOptions[0].textContent") == "Discussion"
    # the switch, pressed in front of the room: Shift with them, and Right
    # is a slide again
    click(page, "#talk-pkeys")
    assert page.evaluate("""() => [document.getElementById('talk-pkeys')
      .getAttribute('aria-pressed'),document.querySelector(
      '#talk-pkeys .tk-state').textContent,
      localStorage.getItem('junoview:parts-keys')]""") == [
        "true", "Shift+← → sections", "shift"]
    page.evaluate("document.getElementById('deck-stage').focus()")
    s = _slide(page)
    assert _press(page, "ArrowRight") == s + 1
    assert _press(page, "Shift+ArrowLeft", 0.8) == 12    # Results, as left
    # ...and once more: no keys
    click(page, "#talk-pkeys")
    assert page.evaluate("""() => [document.getElementById('talk-pkeys')
      .getAttribute('aria-pressed'),document.querySelector(
      '#talk-pkeys .tk-state').textContent,
      localStorage.getItem('junoview:parts-keys')]""") == [
        "false", "Slide by slide", "0"]
    page.evaluate("document.getElementById('deck-stage').focus()")
    s = _slide(page)
    assert _press(page, "Shift+ArrowRight") == s + 1
    page.keyboard.press("Escape")
    time.sleep(1.0)


def _keys(page, how):
    click(page, "#rbn-tab-view")
    ribbon_click(page, "#pz-settings")
    click(page, f"#pz-keys-{how}")
    click(page, "#pz-done")
    page.evaluate("document.getElementById('deck-stage').focus()")


def test_shift_and_the_slides_across_in_the_editor(page):
    """Shift with Left and Right; and across, a bare arrow is a slide's
    whichever way was chosen."""
    stage_click(page)
    assert _slide(page) == 15                         # in Discussion
    _keys(page, "shift")
    assert page.evaluate("localStorage.getItem('junoview:parts-keys')") \
        == "shift"
    assert _press(page, "ArrowRight") == 15           # a bare arrow: no jump
    assert _press(page, "Shift+ArrowLeft", 0.8) == 11  # Results, its start
    assert _press(page, "ArrowDown") == 12
    # View > Across: from Scroll view off, one click
    page.evaluate("document.getElementById('vw-scroll-dir').click()")
    time.sleep(1.2)
    assert page.evaluate("""() => [document.getElementById('deck-stage')
      .getAttribute('data-dir'),document.getElementById('vw-scroll')
      .getAttribute('aria-pressed')]""") == ["across", "true"]
    page.evaluate("document.getElementById('deck-stage').focus()")
    assert _press(page, "ArrowRight") == 13            # a slide, across
    assert _press(page, "Shift+ArrowRight", 0.8) == 15  # Discussion
    # Left and Right chosen: across they are still the slides'
    _keys(page, "arrows")
    assert _press(page, "ArrowLeft") == 14             # a slide (Results')
    assert _press(page, "Shift+ArrowLeft", 0.8) == 8   # Methods, its start
    # turned on again with Left and Right chosen, it says where they went
    page.evaluate("document.getElementById('vw-scroll-dir').click()")
    time.sleep(0.6)
    page.evaluate("document.getElementById('vw-scroll-dir').click()")
    time.sleep(0.8)
    assert "Hold Shift with ← or →" in page.evaluate(
        "document.getElementById('deck-toast').textContent")
    # down the column again, Left and Right are the parts' as before
    page.evaluate("document.getElementById('vw-scroll-dir').click()")
    time.sleep(1.0)
    page.evaluate("document.getElementById('deck-stage').focus()")
    assert _press(page, "ArrowRight", 0.8) == 14       # Results, as left


def test_a_plain_deck_has_no_parts_rows_and_the_arrows_step(page):
    page.evaluate("(n) => SemApp.deckChoose(n)", "Week 2 lecture")
    time.sleep(1.2)
    _present_from(page, 0)
    assert _press(page, "ArrowRight") == 1       # the setting is on
    click(page, "#talkbtn")
    assert page.evaluate("""() => [document.getElementById('tk-parts')
      .hidden,document.getElementById('tk-pkeys').hidden]""") == [True, True]
    page.keyboard.press("Escape")
    time.sleep(1.0)
