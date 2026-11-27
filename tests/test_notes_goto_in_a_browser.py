"""Go to a note by its name, in a browser.

Ctrl+O and a Go to note button on the notes ribbon open one box: every note
in the project (all its notes pages) by name, with its type's icon, its page
and its labels; typing narrows (words in any order); Enter opens the note,
Ctrl+Enter opens it as a page, and a name with no note offers Make the note.
Recent notes come first when the box is empty.

A project with two notes pages, forty-five notes with long titles on one:
Ctrl+O on the notes page opens the box, its text ready to be typed (and the
browser's own Ctrl+O never sees the key); "argo" and "floats argo" find Argo
floats, its page and labels beside it; Enter opens it; Ctrl+O in the note
being written opens the box again, and the note opened from there has Back to
Argo floats; with nothing typed the notes opened last come first; Ctrl+Enter
opens a note as a page; a name no note has makes the note; Escape shuts the
box; Go to note on the ribbon opens it; a note of the other notes page is
found and opened. On a slide Ctrl+O is not Go to note (it opens a notebook),
and Alt+Shift+O is: the note opens over the slide. In File control's Notes,
Ctrl+O with a card focused opens it. Screenshots at 1300, 1200 and 1100 px,
dark and light.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import (
    INIT,
    INIT_LIGHT,
    ROOT,
    click,
    launch,
    ribbon_click,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PAGE = "post-doc - Notes"
OTHER = "post-doc - Reading"


def _library(path):
    cards = [{"id": f"k{i}", "title": f"Note {i}: what the reviewers said "
              f"about the September sea ice figure and the baseline we chose",
              "text": "A line of words.", "made": 1000 + i, "at": 1000 + i}
             for i in range(45)]
    cards[7].update(title="Data sources", text="Where the data comes from.",
                    labels=["Paper"])
    cards[9].update(title="Argo floats", text="Profiles to 2000 m.",
                    labels=["Fieldwork", "Paper"])
    cards[11].update(title="Mooring recovery", type="meeting", text="In May.")
    page = {"name": PAGE, "kind": "notes", "cards": cards,
            "labels": ["Paper", "Fieldwork"],
            "slides": [{"layout": "blank", "panes": []}]}
    reading = {"name": OTHER, "kind": "notes", "cards": [
        {"id": "r1", "title": "Ocean heat budget paper", "text": "Read it.",
         "made": 7, "at": 7}],
        "slides": [{"layout": "blank", "panes": []}]}
    talk = {"name": "sea-ice", "slides": [{"layout": "blank", "panes": []}]}
    proj = {"name": "post-doc", "kind": "binder", "slides": [],
            "at": "sea-ice", "play": "one", "dirs": [], "files": [],
            "members": [{"deck": d, "own": 1} for d in ("sea-ice", PAGE,
                                                         OTHER)]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        page, reading, talk, proj]}), encoding="utf-8")
    return path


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


def _page(browser, site, tmp_path, light=False, w=1300):
    ctx = browser.new_context(viewport={"width": w, "height": 820})
    ctx.add_init_script(INIT_LIGHT if light else INIT)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site)
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1)
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(_library(tmp_path / "lib.json")))
    time.sleep(2)
    page.evaluate("n => SemApp.deckChoose(n)", PAGE)
    page.wait_for_function("!!document.querySelector('#deck-notes .jn-card')",
                           timeout=15000)
    time.sleep(1)
    # every Ctrl+O: was the browser's own (open a file) stopped?
    page.evaluate("""window.__o=[];window.addEventListener('keydown',e=>{
      if((e.ctrlKey||e.metaKey)&&e.code==='KeyO')
        setTimeout(()=>window.__o.push(e.defaultPrevented),0);},true)""")
    return ctx, page, errors


BOX = """(()=>{const b=document.querySelector('.jn-goto');if(!b) return null;
  return {focus:document.activeElement===b.querySelector('input'),
    rows:[...b.querySelectorAll('.jn-goto-row')].map(r=>({
      n:(r.querySelector('.jn-goto-n')||r.querySelector('.jn-goto-w'))
        .textContent,
      l:(r.querySelector('.jn-goto-l')||{}).textContent||'',
      p:(r.querySelector('.jn-goto-p')||{}).textContent||'',
      on:r.classList.contains('on'),ic:r.dataset.ic||''})),
    head:(b.querySelector('.jn-goto-h')||{}).textContent||''};})()"""


def _box(pg):
    return pg.evaluate(BOX)


def _names(pg):
    b = _box(pg)
    return [r["n"] for r in b["rows"]] if b else None


def _title(pg):
    return pg.evaluate("(document.querySelector('.jn-modal:not(.jn-goto) "
                       ".jn-ed-title')||{}).value")


def _ctrl_o(pg):
    pg.keyboard.press("Control+o")
    time.sleep(.5)


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_the_box_at_the_owners_widths(browser, site, tmp_path, light):
    ctx, pg, errors = _page(browser, site, tmp_path, light=light)
    shots = tmp_path / "shots"
    shots.mkdir()
    for files in (True, False):
        pg.evaluate("on => SemApp.filesPaneSet(on)", files)
        time.sleep(.6)
        for w in (1300, 1200, 1100):
            pg.set_viewport_size({"width": w, "height": 820})
            time.sleep(.6)
            pg.evaluate("document.querySelector('#deck-notes .jn-card')"
                        ".focus()")
            _ctrl_o(pg)
            pg.keyboard.type("paper")
            time.sleep(.3)
            box = pg.evaluate("""(()=>{const b=document.querySelector(
              '.jn-goto-box').getBoundingClientRect();return {l:b.left,
              r:b.right,w:b.width,rows:[...document.querySelectorAll(
              '.jn-goto-row')].every(r=>r.scrollWidth<=r.clientWidth+1)};})()""")
            assert box["l"] >= 0 and box["r"] <= w and box["w"] >= 560, box
            assert box["rows"], box
            pg.screenshot(path=str(shots / f"goto-{w}-{int(files)}.png"))
            pg.keyboard.press("Escape")
            time.sleep(.3)
            assert _box(pg) is None
    o = pg.evaluate("window.__o")
    assert o and all(o), "the browser's own Ctrl+O ran"
    assert not errors, errors
    print("screenshots in", shots)
    ctx.close()


def test_go_to_a_note_on_its_notes_page(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    pg.evaluate("document.querySelector('#deck-notes .jn-card').focus()")
    _ctrl_o(pg)
    b = _box(pg)
    assert b and b["focus"] and b["head"] == "Every note", b
    # every note of the project: this page's first, then the other page's
    names = _names(pg)
    assert "Ocean heat budget paper" in names and len(names) >= 46
    assert names.index("Ocean heat budget paper") > names.index("Argo floats")
    # typing narrows, words in any order; its labels and page beside it
    pg.keyboard.type("argo")
    time.sleep(.3)
    b = _box(pg)
    assert b["rows"][0] == {"n": "Argo floats", "l": "Fieldwork, Paper",
                            "p": "Notes", "on": True, "ic": "notes"}, b
    assert b["rows"][-1]["n"] == "Make the note “argo”"
    pg.keyboard.press("Control+a")
    pg.keyboard.type("floats argo")
    time.sleep(.3)
    assert _names(pg)[0] == "Argo floats"
    pg.keyboard.press("Enter")
    time.sleep(.8)
    assert _box(pg) is None and _title(pg) == "Argo floats"
    # in the note being written: the box again, and Back to Argo floats
    pg.evaluate("""(()=>{const b=document.querySelector('.jn-modal .jn-ed-body');
      b.focus();const s=getSelection();s.selectAllChildren(b);
      s.collapseToEnd();})()""")
    _ctrl_o(pg)
    assert _box(pg)["focus"]
    pg.keyboard.type("data sources")
    pg.keyboard.press("Enter")
    time.sleep(.8)
    assert _title(pg) == "Data sources"
    assert pg.evaluate("document.querySelector('.jn-ed-back .jn-btn')"
                       ".textContent") == "Back to “Argo floats”"
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # nothing typed: the notes opened last come first
    _ctrl_o(pg)
    b = _box(pg)
    assert b["head"] == "Opened last, then the rest"
    assert _names(pg)[:2] == ["Data sources", "Argo floats"]
    # the other notes page's note, found and opened
    pg.keyboard.type("heat budget")
    time.sleep(.3)
    assert _names(pg)[0] == "Ocean heat budget paper"
    assert _box(pg)["rows"][0]["p"] == "Reading"
    pg.keyboard.press("Enter")
    time.sleep(.8)
    assert _title(pg) == "Ocean heat budget paper"
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # Ctrl+Enter: as a page
    pg.evaluate("document.querySelector('#deck-notes .jn-card').focus()")
    _ctrl_o(pg)
    pg.keyboard.type("mooring")
    time.sleep(.3)
    # (a Meeting: the type's own icon)
    assert _box(pg)["rows"][0]["ic"] == pg.evaluate(
        "(SemApp.notesTypes('post-doc - Notes').filter(t=>t.id==='meeting')[0]"
        "||{}).ic||'notes'")
    pg.keyboard.press("Control+Enter")
    time.sleep(1)
    assert pg.evaluate("!!document.querySelector('#deck-notes .jn-pgv')")
    assert pg.evaluate("document.querySelector('.jn-pgv .jn-ed-title')"
                       ".value") == "Mooring recovery"
    pg.keyboard.press("Escape")
    time.sleep(.6)
    # a name no note has: Make the note
    pg.evaluate("document.querySelector('#deck-notes .jn-card').focus()")
    _ctrl_o(pg)
    pg.keyboard.type("Questions for the float team")
    time.sleep(.3)
    assert _names(pg) == ["Make the note “Questions for the float team”"]
    pg.keyboard.press("Enter")
    time.sleep(.8)
    assert _title(pg) == "Questions for the float team"
    assert any(n["title"] == "Questions for the float team"
               for n in pg.evaluate("p => SemApp.notesOf(p)", PAGE))
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # Escape shuts the box; Go to note on the ribbon opens it
    _ctrl_o(pg)
    pg.keyboard.press("Escape")
    time.sleep(.3)
    assert _box(pg) is None
    click(pg, "#rbn-tab-jnorg")          # on Organise
    ribbon_click(pg, "#jn-goto")
    time.sleep(.5)
    assert _box(pg)["focus"]
    pg.keyboard.press("Escape")
    time.sleep(.3)
    o = pg.evaluate("window.__o")
    assert o and all(o), "the browser's own Ctrl+O ran"
    assert not errors, errors
    ctx.close()


def test_go_to_a_note_from_a_slide_and_file_control(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path)
    pg.evaluate("n => SemApp.deckChoose(n)", "sea-ice")
    time.sleep(1.5)
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    # Ctrl+O on a slide is not Go to note (it opens a notebook)
    _ctrl_o(pg)
    assert _box(pg) is None
    pg.keyboard.press("Escape")
    time.sleep(.4)
    # Alt+Shift+O is, and the note opens over the slide
    pg.keyboard.press("Alt+Shift+O")
    time.sleep(.5)
    assert _box(pg)["focus"]
    pg.keyboard.type("argo")
    pg.keyboard.press("Enter")
    time.sleep(.8)
    assert _title(pg) == "Argo floats"
    assert pg.evaluate("SemApp.deckName&&SemApp.deckName()||''") in (
        "sea-ice", "")
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # File control's Notes: a card focused there, Ctrl+O
    pg.evaluate("SemApp.deckFolderOpen('post-doc')")
    time.sleep(1.5)
    pg.evaluate("document.querySelector('.fdp-notes-set').open=true;"
                "document.querySelector('.fdp-notes .jn-card').focus()")
    time.sleep(.4)
    _ctrl_o(pg)
    assert _box(pg)["focus"]
    pg.keyboard.type("mooring")
    pg.keyboard.press("Enter")
    time.sleep(.8)
    assert _title(pg) == "Mooring recovery"
    pg.keyboard.press("Escape")
    time.sleep(.4)
    assert not errors, errors
    ctx.close()
