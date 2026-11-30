"""Where one presentation ends and the next begins, in a real Chromium.

A talk of four presentations is shown with only the bottom tabs. Hiding the
ribbon (Ctrl+F1) leaves the bottom tabs up. With the thumbnail headings
off, Divider lines draws a line with each next presentation's name in the
strip, and a band with it in Scroll view. Show one presentation at a time
keeps the strip, Scroll view and the arrow keys inside the presentation on
screen, with the bottom tabs going to another. The presentation's name goes
in a corner of every slide (the Design ribbon's button and the dialog's
box), and page numbers start at 1 in each presentation, in the strip too.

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
    deck,
    import_library,
    launch,
    library_file,
    open_page,
    ribbon_click,
    serve,
    stage_click,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

# a talk whose other presentations are saved in it, as New presentation
# makes them: its own slides 0-7, Methods 8-10, Results 11-14,
# Discussion 15-19
TALK = "Thesis talk"
RUNS = {TALK: (0, 8), "Methods": (8, 3), "Results": (11, 4),
        "Discussion": (15, 5)}


def _talk() -> dict:
    d = deck(TALK, 20)
    d["sections"] = {}
    for k, (name, (at, n)) in enumerate(RUNS.items()):
        if not k:
            continue
        d["sections"][f"p{k}"] = {"name": name}
        for s in d["slides"][at:at + n]:
            s["sec"] = f"p{k}"
    return d


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[_talk()])
    yield url, lib
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    url, lib = site
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    _ctx, pg, errors = open_page(browser, url)
    import_library(pg, lib)
    pg.evaluate("(n) => SemApp.deckChoose(n)", TALK)
    pg.wait_for_function("document.querySelector('#sht-tabs .sht-tab.on')",
                         timeout=20000)
    time.sleep(0.8)
    yield pg
    assert not errors, errors
    browser.close()
    pw.stop()


def _settings(page):
    click(page, "#rbn-tab-home")
    # Sections is the one door on Home at 1366 (rbn-foldfirst)
    ribbon_click(page, "#pz-settings")
    page.wait_for_function("!document.getElementById('pz-dlg').hidden",
                           timeout=10000)


def _tick(page, id_, on=True):
    if page.evaluate(f"document.getElementById('{id_}').checked") != on:
        click(page, f"#{id_}")
    assert page.evaluate(f"document.getElementById('{id_}').checked") == on


def _done(page):
    click(page, "#pz-done")
    page.wait_for_function("document.getElementById('pz-dlg').hidden",
                           timeout=10000)


def _rows(page):
    return page.evaluate("""() => [...document.querySelectorAll(
      '#film-list .film-row')].map(r=>+r.dataset.idx)""")


def _slide(page):
    return page.evaluate("SemApp.deckState().slide")


def _go_tab(page, name):
    click(page, "#sht-tabs .sht-tab", 0, name)
    page.wait_for_function(
        "(n) => (document.querySelector('#sht-tabs .sht-tab.on')||{})"
        ".textContent.indexOf(n)>=0", arg=name, timeout=10000)
    time.sleep(0.3)


def test_hiding_the_ribbon_keeps_the_bottom_tabs(page):
    bar = "document.getElementById('deck-sheets').getBoundingClientRect()"
    assert page.evaluate(f"{bar}.height") > 10
    stage_click(page)
    page.keyboard.press("Control+F1")
    time.sleep(0.6)
    assert page.evaluate(
        "document.getElementById('deck').classList.contains('rbn-fold')")
    assert page.evaluate(f"{bar}.height") > 10
    # and it still works: a tab goes to its presentation
    _go_tab(page, "Results")
    assert _slide(page) == RUNS["Results"][0]
    # the page fits above it: the stage's foot is the bar's top
    gap = page.evaluate(f"""() => {bar}.top - document.getElementById(
      'deck-stage').getBoundingClientRect().bottom""")
    assert -1 <= gap <= 40, gap


def test_divider_lines_with_the_headings_off(page):
    _settings(page)
    _tick(page, "pz-show-thumbs", False)
    _tick(page, "pz-lines")
    _done(page)
    time.sleep(0.4)
    lines = page.evaluate("""() => [...document.querySelectorAll(
      '#film-list .film-pzline')].map(e=>e.textContent)""")
    assert lines == ["Methods", "Results", "Discussion"]
    assert page.evaluate(
        "document.querySelectorAll('#film-list .film-sec').length") == 0
    # each line stands just before its presentation's first slide
    after = page.evaluate("""() => [...document.querySelectorAll(
      '#film-list .film-pzline')].map(e=>{let n=e.nextElementSibling;
      while(n&&!n.classList.contains('film-row')) n=n.nextElementSibling;
      return n?+n.dataset.idx:-1;})""")
    assert after == [8, 11, 15]
    # Scroll view: a band with the name where each next one begins
    click(page, "#rbn-tabs .rbn-tab[data-tab='view']")
    click(page, "#vw-scroll")
    time.sleep(1.0)
    bands = page.evaluate("""() => [...document.querySelectorAll(
      '#deck-stage .sv-sep.pz')].map(e=>[e.dataset.name,
      Math.round(e.getBoundingClientRect().height)])""")
    assert [b[0] for b in bands] == ["Methods", "Results", "Discussion"]
    assert all(b[1] >= 30 for b in bands), bands
    # off again, no lines
    _settings(page)
    _tick(page, "pz-lines", False)
    _done(page)
    time.sleep(0.6)
    assert page.evaluate(
        "document.querySelectorAll('#film-list .film-pzline').length") == 0
    assert page.evaluate(
        "document.querySelectorAll('#deck-stage .sv-sep.pz').length") == 0


def test_one_presentation_at_a_time(page):
    _settings(page)
    # the thumbnails' own rule would collapse the others to a heading
    _tick(page, "pz-fold-never")
    _tick(page, "pz-apart")
    _done(page)
    _go_tab(page, "Results")
    at, n = RUNS["Results"]
    assert _rows(page) == list(range(at, at + n))
    # the arrow keys stop at its last slide, and at its first
    stage_click(page)
    for _ in range(n + 2):
        page.keyboard.press("ArrowDown")
        time.sleep(0.12)
    assert _slide(page) == at + n - 1
    for _ in range(n + 2):
        page.keyboard.press("ArrowUp")
        time.sleep(0.12)
    assert _slide(page) == at
    # the bottom tabs go to another
    _go_tab(page, "Discussion")
    at, n = RUNS["Discussion"]
    assert _rows(page) == list(range(at, at + n))
    # Scroll view holds that presentation's pages only
    click(page, "#rbn-tabs .rbn-tab[data-tab='view']")
    click(page, "#vw-scroll")
    time.sleep(1.0)
    pics = page.evaluate("""() => [...document.querySelectorAll(
      '#deck-stage>.sv-pic')].filter(e=>e.isConnected)
      .map(e=>+e.dataset.si).sort((a,b)=>a-b)""")
    assert set(pics) <= set(range(at, at + n)) and len(pics) == n - 1, pics
    # off: every slide again, and every page in Scroll view
    _settings(page)
    _tick(page, "pz-apart", False)
    _done(page)
    time.sleep(0.8)
    assert _rows(page) == list(range(20))
    assert page.evaluate("""() => document.querySelectorAll(
      '#deck-stage>.sv-pic').length""") == 19


def test_the_presentations_name_and_its_numbers_on_the_slides(page):
    _go_tab(page, "Results")
    click(page, "#rbn-tabs .rbn-tab[data-tab='design']")
    # Header & footer is one door on Design at 1366 (rbn-folded)
    ribbon_click(page, "#dc-pzlabel")
    assert page.evaluate(
        "document.getElementById('dc-pzlabel').getAttribute('aria-pressed')"
    ) == "true"
    lab = page.evaluate("""() => {const e=document.querySelector(
      '#deck-stage .slide-pzlabel');return e?[e.textContent,e.className]:null}""")
    assert lab == ["Results", "slide-pzlabel at-bl"]
    # the corner, from the dialog
    _settings(page)
    assert page.evaluate("document.getElementById('pz-label').checked")
    page.select_option("#pz-label-at", "tr")
    time.sleep(0.4)
    assert page.evaluate(
        "document.querySelector('#deck-stage .slide-pzlabel').className"
    ) == "slide-pzlabel at-tr"
    # numbers from 1 in each: turned on with it
    _tick(page, "pz-fold-never")
    _tick(page, "pz-renum")
    _done(page)
    page.evaluate("SemApp.deckGo && SemApp.deckGo(12)")
    time.sleep(0.4)
    if _slide(page) != 12:
        click(page, "#film-list .film-row[data-idx='12']")
    assert _slide(page) == 12
    assert page.evaluate(
        "document.querySelector('#deck-stage .slide-pageno').textContent"
    ) == "2"
    nums = page.evaluate("""() => Object.fromEntries([...document
      .querySelectorAll('#film-list .film-row')].map(r=>[r.dataset.idx,
      r.querySelector('.film-n').textContent]))""")
    assert nums["0"] == "1" and nums["8"] == "1" and nums["11"] == "1" \
        and nums["12"] == "2" and nums["15"] == "1", nums
    # undo takes the numbers back
    stage_click(page)
    page.keyboard.press("Control+z")
    time.sleep(0.6)
    assert page.evaluate("""(document.querySelector('#deck-stage .slide-pageno')
      ||{}).textContent""") in (None, "13")


def test_slide_number_scales_with_zoom(page):
    page.evaluate("document.getElementById('dc-nums').click()")
    size = """() => parseFloat(getComputedStyle(
      document.querySelector('#deck-stage .slide-pageno')).fontSize)"""
    before = page.evaluate(size)
    page.evaluate("document.getElementById('zoom-out').click()")
    time.sleep(0.5)
    assert page.evaluate(size) < before
