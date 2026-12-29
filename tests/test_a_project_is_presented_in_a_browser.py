"""The project presented, in a real Chromium.

Present on File control shows the project: File control fills the window,
full screen, with no title row and no ribbon over it, and the row under the
page holds File control, the open files and End show. A presentation opened
from the list is a tab in that row and is played; Escape goes back to File
control with the show going on. A logbook is a tab too, and is read. The tab
of a file being played, closed, brings the next one forward. End show, and
Escape on File control, put the ribbon back. F while a file is played puts
the project's show in the window, where it stays from file to file.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import INIT, ROOT, click, dblclick, deck, launch, serve
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _library(path):
    log = deck("Climate - Log", 2)
    log["kind"] = "logbook"
    proj = {"name": "Climate", "kind": "binder", "slides": [],
            "members": [{"deck": "Climate - Intro", "own": 1},
                        {"deck": "Climate - Methods", "own": 1},
                        {"deck": "Climate - Log", "own": 1}],
            "at": "Climate - Intro", "play": "one"}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        deck("Climate - Intro", 3), deck("Climate - Methods", 4), log,
        proj]}), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = _library(tmp_path_factory.mktemp("lib") / "library.junoview")
    yield url, lib
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib = site
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(0.8)
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(lib))
    pg.wait_for_function("SemApp.projOn&&SemApp.projOn()==='Climate'",
                         timeout=30000)
    # a project opens with nothing open, on File control
    pg.wait_for_function("!!document.getElementById('deck-folder')",
                         timeout=10000)
    time.sleep(1.2)
    yield pg
    browser.close()
    pw.stop()
    assert not errors, errors


STATE = """()=>{
  const d=document.getElementById('deck'),
    vis=q=>{const e=document.querySelector(q);
      return !!e&&e.getClientRects().length>0;},
    box=q=>{const e=document.querySelector(q);
      if(!e||!e.getClientRects().length) return null;
      const r=e.getBoundingClientRect();
      return [Math.round(r.left),Math.round(r.top),Math.round(r.right),
        Math.round(r.bottom)];};
  return {show:d.classList.contains('proj-show'),
    editing:d.classList.contains('editing'),
    full:!!document.fullscreenElement,
    folder:box('#deck-folder'),ribbon:vis('#edit-tools'),
    title:vis('#deck-qat'),rtabs:vis('#rbn-tabs'),sheets:vis('#deck-sheets'),
    bar:box('#proj-showbar'),
    fc:document.getElementById('psb-files').getAttribute('aria-pressed'),
    end:vis('#psb-end'),
    tabs:[...document.querySelectorAll('#psb-tabs .sht-tab')].map(b=>
      [b.textContent.trim(),b.classList.contains('on')]),
    slide:box('#deck-stage .slide'),
    name:(SemApp.deckState()||{}).name,at:(SemApp.deckState()||{}).slide,
    open:SemApp.projTabs(SemApp.projOn()),h:innerHeight};}"""


def _st(pg):
    time.sleep(0.6)
    return pg.evaluate(STATE)


def _row(name):
    return f'#deck-folder .fdp-row[data-deck="{name}"] .ct-go'


def test_present_on_file_control_shows_the_project(page):
    s = _st(page)
    assert s["folder"] and s["ribbon"] and s["title"] and not s["show"]
    assert s["bar"] is None

    # Present: File control is what is shown, from the top of the window,
    # with nothing of the editor over it and the show's row under it
    click(page, "#dc-play")
    s = _st(page)
    assert s["show"] and s["full"], s
    assert not (s["ribbon"] or s["title"] or s["rtabs"] or s["sheets"]), s
    assert s["folder"] and s["folder"][1] == 0, s
    assert s["bar"] and s["bar"][3] == s["h"], s
    assert s["folder"][3] <= s["bar"][1], "the list ends at the row"
    assert s["fc"] == "true" and s["end"] and s["tabs"] == [], s

    # a presentation opened from the list is a tab, and is played
    dblclick(page, _row("Climate - Intro"))
    s = _st(page)
    assert s["show"] and s["full"] and not s["folder"] and not s["editing"], s
    assert s["name"] == "Climate - Intro" and s["tabs"] == [["Intro", True]]
    assert not (s["ribbon"] or s["title"] or s["rtabs"]), s
    assert s["fc"] == "false"
    assert s["slide"][3] <= s["bar"][1], "the row is under the slide"
    page.keyboard.press("ArrowRight")
    assert _st(page)["at"] == 1

    # Escape ends the file's show, on File control, the project's going on
    page.keyboard.press("Escape")
    s = _st(page)
    assert s["show"] and s["full"] and s["folder"] and s["fc"] == "true", s
    assert s["tabs"] == [["Intro", False]] and not s["ribbon"], s

    # a logbook is a tab too, and is read: nothing plays it
    dblclick(page, _row("Climate - Log"))
    s = _st(page)
    assert s["name"] == "Climate - Log" and s["editing"] and s["show"], s
    assert s["tabs"] == [["Intro", False], ["Log", True]] and not s["ribbon"]

    # the presentation's tab, pressed from there, plays the presentation
    click(page, "#psb-tabs .sht-tab", 0)
    s = _st(page)
    assert s["name"] == "Climate - Intro" and not s["editing"], s
    assert s["tabs"] == [["Intro", True], ["Log", False]], s

    # ...and its tab closed brings the logbook forward, read as before:
    # the file that was being played does not come back as a tab
    click(page, "#psb-tabs .sht-tab-wrap .sht-close", 0)
    s = _st(page)
    assert s["name"] == "Climate - Log" and s["editing"] and s["show"], s
    assert s["tabs"] == [["Log", True]] and s["open"] == ["d:Climate - Log"]

    # File control, by its own tab
    click(page, "#psb-files")
    s = _st(page)
    assert s["folder"] and s["show"] and s["fc"] == "true", s

    # End show: the ribbon is back over File control, the tab still open
    click(page, "#psb-end")
    s = _st(page)
    assert not s["show"] and not s["full"] and s["bar"] is None, s
    assert s["folder"] and s["ribbon"] and s["title"] and s["rtabs"], s
    assert s["open"] == ["d:Climate - Log"]


def test_escape_and_leaving_full_screen_end_the_projects_show(page):
    click(page, "#dc-play")
    assert _st(page)["show"]
    # Escape on File control ends it
    page.keyboard.press("Escape")
    s = _st(page)
    assert not s["show"] and not s["full"] and s["folder"] and s["ribbon"], s

    # with a file being played, leaving full screen ends both shows, on
    # File control
    click(page, "#dc-play")
    dblclick(page, _row("Climate - Methods"))
    s = _st(page)
    assert s["show"] and s["full"] and not s["editing"], s
    page.evaluate("document.exitFullscreen()")
    s = _st(page)
    assert not s["show"] and not s["full"] and s["editing"], s
    assert s["folder"] and s["ribbon"] and s["bar"] is None, s
    assert s["open"] == ["d:Climate - Methods"]


def test_f_puts_the_projects_show_in_the_window_and_back(page):
    click(page, "#dc-play")
    dblclick(page, _row("Climate - Intro"))
    s = _st(page)
    assert s["show"] and s["full"] and not s["editing"], s

    # F: the file is still played and the project still shown, in the window
    page.keyboard.press("f")
    s = _st(page)
    assert s["show"] and not s["full"] and not s["editing"], s
    assert s["name"] == "Climate - Intro" and not s["ribbon"], s

    # ...and File control and the next file stay there
    page.keyboard.press("Escape")
    s = _st(page)
    assert s["show"] and not s["full"] and s["folder"], s
    assert not (s["ribbon"] or s["title"] or s["rtabs"]), s
    assert s["bar"] and s["bar"][3] == s["h"], s
    dblclick(page, _row("Climate - Methods"))
    s = _st(page)
    assert s["show"] and not s["full"] and not s["editing"], s
    assert s["name"] == "Climate - Methods", s

    # F again fills the screen, for File control as well
    page.keyboard.press("f")
    s = _st(page)
    assert s["show"] and s["full"] and not s["editing"], s
    page.keyboard.press("Escape")
    s = _st(page)
    assert s["show"] and s["full"] and s["folder"], s
    page.keyboard.press("Escape")
    s = _st(page)
    assert not s["show"] and not s["full"] and s["ribbon"], s

    # the window was that show's: the next one fills the screen
    click(page, "#dc-play")
    s = _st(page)
    assert s["show"] and s["full"], s
    click(page, "#psb-end")


def test_in_a_window_on_file_control_shows_the_project_in_the_window(page):
    # (the row is in Present's menu, which a file has; on File control the
    # command search runs it)
    page.evaluate("document.getElementById('pl-window').click()")
    s = _st(page)
    assert s["show"] and not s["full"] and s["folder"], s
    assert not (s["ribbon"] or s["title"] or s["rtabs"]) and s["bar"], s
    dblclick(page, _row("Climate - Intro"))
    s = _st(page)
    assert s["show"] and not s["full"] and not s["editing"], s
    page.keyboard.press("Escape")
    click(page, "#psb-end")
    s = _st(page)
    assert not s["show"] and not s["full"] and s["ribbon"], s


def test_a_full_screen_editor_has_the_screen_again_after_the_show(page):
    # a file's tab, the editor full screen (View), then File control
    page.set_viewport_size({"width": 1900, "height": 900})
    dblclick(page, _row("Climate - Intro"))
    time.sleep(1.0)
    click(page, "#rbn-tab-view")
    time.sleep(0.4)
    click(page, "#vw-full")
    time.sleep(0.6)
    page.evaluate("document.getElementById('pjt-settings').click()")
    page.wait_for_function("!!document.getElementById('deck-folder')",
                           timeout=10000)
    full = ("[!!document.fullscreenElement,"
            "document.getElementById('deck').classList.contains('editfull')]")
    assert page.evaluate(full) == [True, True]

    # the show takes the screen as it is...
    page.keyboard.press("F5")
    s = _st(page)
    assert s["show"] and s["full"] and not s["ribbon"], s
    assert page.evaluate(full) == [True, False]
    # ...and Escape, which ends it, leaves the editor full screen
    page.keyboard.press("Escape")
    s = _st(page)
    assert not s["show"] and s["full"] and s["ribbon"] and s["folder"], s
    assert page.evaluate(full) == [True, True]
    # End show, the same
    page.keyboard.press("F5")
    assert _st(page)["show"]
    click(page, "#psb-end")
    s = _st(page)
    assert not s["show"] and s["full"] and s["ribbon"], s
    assert page.evaluate(full) == [True, True]
