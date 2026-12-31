"""The project presented, in a real Chromium.

Present on File control shows the project: a page made for people fills the
window, full screen, with no title row and no ribbon over it, and the row
under it holds File control, the open files and End show. It has one of three
looks, and a line about the project. A presentation opened from it is a tab
in that row and is played; Escape goes back to File control with the show
going on. A logbook is a tab too, and is read: drawn, with nothing to change.
The tab of a file being played, closed, brings the next one forward. End
show, and Escape on File control, put the ribbon back. F while a file is
played puts the project's show in the window, where it stays from file to
file.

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
    log.update(kind="logbook", page="a4p")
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
    slide:box('#deck-stage .slide'),read:vis('#deck-pfile.pjr'),
    name:(SemApp.deckState()||{}).name,at:(SemApp.deckState()||{}).slide,
    open:SemApp.projTabs(SemApp.projOn()),h:innerHeight};}"""


def _st(pg):
    time.sleep(0.6)
    return pg.evaluate(STATE)


def _row(name):
    return f'#deck-folder .fdp-row[data-deck="{name}"] .ct-go'


def _open(pg, name):
    """A file of the project, by a press on the page people see."""
    click(pg, f'#deck-folder .pjf-item[data-key="d:{name}"]')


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

    # a presentation opened from it is a tab, and is played
    _open(page, "Climate - Intro")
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

    # a logbook is a tab too, and is read: it is never opened in the editor
    _open(page, "Climate - Log")
    s = _st(page)
    assert s["read"] and s["show"] and s["name"] != "Climate - Log", s
    assert s["tabs"] == [["Intro", False], ["Log", True]] and not s["ribbon"]

    # the presentation's tab, pressed from there, plays the presentation
    click(page, "#psb-tabs .sht-tab", 0)
    s = _st(page)
    assert s["name"] == "Climate - Intro" and not s["editing"], s
    assert s["tabs"] == [["Intro", True], ["Log", False]], s
    assert not s["read"], s

    # ...and its tab closed brings the logbook forward, read as before:
    # the file that was being played does not come back as a tab
    click(page, "#psb-tabs .sht-tab-wrap .sht-close", 0)
    s = _st(page)
    assert s["read"] and s["show"], s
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
    _open(page, "Climate - Methods")
    s = _st(page)
    assert s["show"] and s["full"] and not s["editing"], s
    page.evaluate("document.exitFullscreen()")
    s = _st(page)
    assert not s["show"] and not s["full"] and s["editing"], s
    assert s["folder"] and s["ribbon"] and s["bar"] is None, s
    assert s["open"] == ["d:Climate - Methods"]


def test_f_puts_the_projects_show_in_the_window_and_back(page):
    click(page, "#dc-play")
    _open(page, "Climate - Intro")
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
    _open(page, "Climate - Methods")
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
    _open(page, "Climate - Intro")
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


# ---- the page people see -------------------------------------------------

PAGE = """()=>{
  const ov=document.getElementById('deck-folder');
  return {look:ov.dataset.look||'',name:(ov.querySelector('.pjf-name')||{})
      .textContent,about:(ov.querySelector('.pjf-about')||{}).textContent||'',
    items:[...ov.querySelectorAll('.pjf-item')].filter(e=>e.tabIndex>=0)
      .map(e=>e.dataset.key),
    drawn:ov.querySelectorAll('.pjf-pic .slide').length,
    doors:[...ov.querySelectorAll('button,input,select,[draggable="true"],'
      +'[contenteditable="true"],[role="button"]')]
      .filter(e=>!e.classList.contains('pjf-item')).length,
    sel:[...document.querySelectorAll('#pr-look [aria-pressed="true"]')]
      .map(e=>e.textContent.trim())};}"""


def test_file_control_as_people_see_it_has_three_looks(page):
    click(page, "#rbn-tab-present")
    time.sleep(0.4)
    for button, look in (("#pr-look-cards", "cards"),
                         ("#pr-look-list", "list"),
                         ("#pr-look-spot", "spot")):
        if look != "cards":
            click(page, button)
        click(page, "#dc-play")
        time.sleep(1.0)
        p = page.evaluate(PAGE)
        assert p["look"] == look and p["name"] == "Climate", p
        assert p["items"] == ["d:Climate - Intro", "d:Climate - Methods",
                              "d:Climate - Log"], p
        # nothing on it but the files: no menu, no tick, no field, no drag
        assert p["doors"] == 0, p
        assert p["drawn"] == {"cards": 3, "list": 0, "spot": 1}[look], p
        click(page, "#psb-end")
        time.sleep(0.4)
    assert page.evaluate(PAGE)["sel"] == ["Spotlight"]
    # the choice is the project's, and each one is a step to undo
    look = "()=>JSON.parse(SemApp.deckRecord('Climate')).look"
    assert page.evaluate(look) == "spot"
    page.keyboard.press("Control+z")
    time.sleep(0.4)
    assert page.evaluate(look) == "list"
    assert page.evaluate(PAGE)["sel"] == ["Contents"]


def test_a_line_about_the_project_is_under_its_name(page):
    click(page, "#rbn-tab-present")
    time.sleep(0.4)
    click(page, "#pr-about")
    page.wait_for_function("!document.getElementById('ask-dlg').hidden")
    page.fill("#ask-in", "What we measured in 2021")
    page.click("#ask-ok")
    time.sleep(0.4)
    click(page, "#dc-play")
    time.sleep(0.8)
    assert page.evaluate(PAGE)["about"] == "What we measured in 2021"


def test_the_keys_of_the_page_and_its_place(page):
    click(page, "#dc-play")
    time.sleep(0.6)
    at = "document.activeElement.dataset.key||''"
    page.keyboard.press("ArrowRight")
    assert page.evaluate(at) == "d:Climate - Intro"
    page.keyboard.press("ArrowRight")
    assert page.evaluate(at) == "d:Climate - Methods"
    # what File control's keys do there rests
    for k in ("Delete", "F2", "Control+x", "Control+a", "Backspace"):
        page.keyboard.press(k)
    assert _st(page)["show"]
    assert len(page.evaluate(PAGE)["items"]) == 3
    page.keyboard.press("Enter")
    s = _st(page)
    assert s["name"] == "Climate - Methods" and not s["editing"], s
    # back on the page, the keys go on from the file that was open
    page.keyboard.press("Escape")
    _st(page)
    assert page.evaluate(at) == "d:Climate - Methods"


def test_nothing_can_be_changed_while_the_project_is_shown(page):
    """The files, the project and the browser's stores are as they were
    after everything a hand might do to them: typing, keys, a drop, a
    paste."""
    held = """()=>JSON.stringify(['Climate','Climate - Intro','Climate - Log']
      .map(n=>SemApp.deckRecord(n)))"""
    was = page.evaluate(held)
    click(page, "#dc-play")
    time.sleep(0.6)
    send = """(kind)=>{
      const dt=new DataTransfer();
      dt.items.add(new File(['x'],'more.bib',{type:'text/plain'}));
      const at=document.getElementById('deck-folder')
        ||document.getElementById('deck-pfile');
      if(kind==='paste') document.activeElement.dispatchEvent(
        new ClipboardEvent('paste',{bubbles:true,cancelable:true,
          clipboardData:dt}));
      else for(const k of ['dragenter','dragover','drop']) at.dispatchEvent(
        new DragEvent(k,{bubbles:true,cancelable:true,dataTransfer:dt,
          clientX:300,clientY:300}));
      return getComputedStyle(document.getElementById('drophint')).display;}"""
    assert page.evaluate(send, "drop") == "none"
    page.evaluate(send, "paste")
    _open(page, "Climate - Log")
    assert _st(page)["read"]
    page.evaluate(send, "drop")
    page.evaluate(send, "paste")
    box = page.evaluate("""()=>{const r=document.querySelector(
      '#deck-pfile .print-page').getBoundingClientRect();
      return [r.left+r.width/2,r.top+80];}""")
    page.mouse.dblclick(*box)
    page.keyboard.type("mine")
    page.keyboard.press("Delete")
    time.sleep(0.4)
    s = _st(page)
    assert s["read"] and s["show"] and not s["ribbon"], s
    assert page.evaluate("!document.querySelector('#deck-pfile '"
                         "+'[contenteditable=\"true\"],#deck-pfile textarea')")
    click(page, "#psb-end")
    time.sleep(1.0)
    assert page.evaluate(held) == was


def test_a_logbooks_pages_are_the_shape_they_are(page):
    """A page is drawn at its own size and shape, whatever file is open
    under it: a logbook's A4 was drawn as wide as a slide."""
    click(page, "#dc-play")
    time.sleep(0.8)
    shape = """q=>{const r=document.querySelector(q).getBoundingClientRect();
      return Math.round(100*r.width/r.height)/100;}"""
    card = ('#deck-folder .pjf-item[data-key="d:Climate - Log"] '
            '.print-page>.slide')
    assert page.evaluate(shape, card) == 0.71
    _open(page, "Climate - Log")
    time.sleep(0.8)
    assert page.evaluate(shape, "#deck-pfile .print-page>.slide") == 0.71
