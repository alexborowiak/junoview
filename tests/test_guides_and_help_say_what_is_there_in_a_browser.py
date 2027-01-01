"""Guides, tours, Search and tips, when things are not as they expect.

tests/test_interactive_guides_in_a_browser.py follows every guide to its
end. Here somebody does something else half-way, starts from a folded
ribbon, or reloads the page; Search is asked for things in everyday words,
from inside a file's words or a table; and a tip is read in a kind of file
it was not written for.

Opt-in like the other browser suites: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os

import pytest

import test_interactive_guides_in_a_browser as gb

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

site = gb.site
chromium = gb.chromium

SLIDES = "()=>SemApp.deckPres().slides.length"
SIGNS = """()=>[...document.querySelectorAll('.gd-note')]
  .filter(e=>e.getClientRects().length).length"""
ROWS = """()=>[...document.querySelectorAll(
  '#rbn-search-list .rbn-search-row')].map(e=>e.innerText
  .replace(/\\s+/g,' ').trim())"""
TOAST = """()=>[...document.querySelectorAll('#deck-toast,#doc-toast')]
  .filter(e=>!e.hidden).map(e=>e.textContent).join(' ')"""
CELLS = """()=>[...document.querySelectorAll(
  '.lb-live .lb-tx p[data-tbl] > *')].map(e=>{
  const r=e.getBoundingClientRect();
  return [r.left+r.width/2,r.top+r.height/2]})"""
#: a row's cells, a merged one with how many columns it takes; the cells
#: under it left out
TABLE = """()=>[...document.querySelectorAll('.lb-live .lb-tx p[data-tbl]')]
  .map(p=>[...p.children].filter(c=>!c.dataset.cv)
    .map(c=>c.innerText.trim()+(c.dataset.gc?'*'+c.dataset.gc:'')))"""


@pytest.fixture
def app(chromium, site):
    ctx, page, errors = gb._open(chromium, site, 1300, 760)
    yield page
    ctx.close()
    assert errors == []


def _press(page, sel: str, nth: int = 0, wait: int = 400, **kw) -> None:
    """a real click in the middle of the nth thing shown that `sel` names"""
    at = page.evaluate(
        "([s,n])=>{const e=[...document.querySelectorAll(s)].filter("
        "e=>e.getClientRects().length)[n];if(!e) return null;"
        "const r=e.getBoundingClientRect();"
        "return [r.left+r.width/2,r.top+r.height/2]}", [sel, nth])
    assert at, sel
    page.mouse.click(at[0], at[1], **kw)
    page.wait_for_timeout(wait)


def _here(page, guide: str) -> None:
    """a guide started in the file that is open"""
    _press(page, "#rbn-guides")
    page.evaluate("g=>document.querySelector('#gd-list "
                  "[data-guide=\"'+g+'\"]').click()", guide)
    gb._wait_drawn(page, guide)


def _search(page, words: str, key: str = "") -> list[str]:
    page.keyboard.press("Alt+q")
    page.wait_for_timeout(300)
    page.keyboard.type(words)
    page.wait_for_timeout(350)
    rows = page.evaluate(ROWS)
    page.keyboard.press(key or "Escape")
    page.wait_for_timeout(700)
    return rows


def _words(page, text: str) -> None:
    """typed into the logbook on screen"""
    at = page.evaluate(
        "()=>{const r=(document.querySelector('.lb-live .lb-tx')"
        "||document.querySelector('.lb-tx')).getBoundingClientRect();"
        "return [r.left+20,r.top+12]}")
    page.mouse.click(at[0], at[1])
    page.keyboard.type(text)
    page.wait_for_timeout(300)


def _table(page) -> None:
    """a logbook with a table of two rows and three columns"""
    gb._new(page, "log")
    _words(page, "one")
    page.keyboard.press("Enter")
    _press(page, "#rbn-tab-images")
    _press(page, "#lb-tbl")
    _press(page, ".lb-tblg-c", 12, 900)
    assert page.evaluate(TABLE) == [["", "", ""], ["", "", ""]]


def _cell(page, i: int, text: str = "") -> None:
    page.mouse.click(*page.evaluate(CELLS)[i])
    page.wait_for_timeout(300)
    page.keyboard.type(text)


def _cells(page, i: int, j: int) -> None:
    """drag from one cell to another"""
    at = page.evaluate(CELLS)
    page.mouse.move(*at[i])
    page.mouse.down()
    page.mouse.move(at[j][0], at[j][1], steps=6)
    page.mouse.up()
    page.wait_for_timeout(500)


# ---- guides ----

@pytest.mark.parametrize("folded", [False, True])
def test_a_guide_starts_from_any_tab_and_a_folded_ribbon(app, folded):
    gb._new(app)
    _press(app, "#rbn-tab-view")
    if folded:
        app.keyboard.press("Control+F1")
        app.wait_for_timeout(500)
    _here(app, "code")
    gb._follow(app)
    assert app.evaluate(gb.STATE)["ended"]
    # the last sign is over this file only
    assert app.evaluate(SIGNS) == 1
    _press(app, "#ot-home", wait=1200)
    assert app.evaluate(SIGNS) == 0


def test_another_slide_gone_to_ends_the_guide_and_keeps_the_words(app):
    gb._new(app)
    _here(app, "code")
    assert app.evaluate(SLIDES) == 2
    _press(app, ".film-row", 0, 900)
    assert app.evaluate(gb.STATE) is None
    assert app.evaluate(SLIDES) == 1
    _press(app, "#rbn-tab-text")
    _press(app, "#tx-strip [data-tool=text]")
    if not app.evaluate("()=>document.activeElement.isContentEditable"):
        app.mouse.click(700, 450)
        app.wait_for_timeout(400)
    app.keyboard.type("My own words")
    app.keyboard.press("Escape")
    app.wait_for_timeout(1500)
    assert app.evaluate("()=>JSON.stringify(SemApp.deckPres())"
                        ".includes('My own words')")


def test_undo_leaves_no_sign_without_its_slide(app):
    gb._new(app)
    _here(app, "code")
    for _ in range(4):
        app.keyboard.press("Control+z")
        app.wait_for_timeout(200)
    app.wait_for_timeout(2200)
    on = app.evaluate(gb.STATE) is not None
    assert app.evaluate(SLIDES) == (2 if on else 1)
    assert app.evaluate(SIGNS) == (1 if on else 0)


def test_the_escape_that_ends_a_show_leaves_the_last_sign(app):
    gb._new(app)
    _here(app, "code")
    gb._follow(app)
    app.keyboard.press("Shift+F5")
    app.wait_for_timeout(1500)
    assert app.evaluate(SIGNS) == 0
    app.keyboard.press("Escape")
    app.wait_for_timeout(1200)
    assert app.evaluate(SIGNS) == 1
    _press(app, "#gd-keep")
    assert app.evaluate(SLIDES) == 2


def test_what_is_written_after_a_reload_is_a_file_like_any_other(app):
    gb._start(app, "proof", "log")
    name = app.evaluate("()=>SemApp.deckState().name")
    _words(app, "Practice. ")
    app.wait_for_timeout(1500)
    app.reload()
    app.wait_for_selector(".lb-live .lb-tx", timeout=30000)
    app.wait_for_timeout(1500)
    assert app.evaluate(gb.STATE) is None
    assert name not in app.evaluate(gb.RECENT)
    _words(app, "Mine now. ")
    _press(app, "#ot-home", wait=1500)
    assert name in app.evaluate(gb.RECENT)


@pytest.mark.parametrize("how", ["reload", "Escape"])
def test_the_practice_project_goes_with_its_guide(app, how):
    gb._start(app, "project", "folder")
    gb._follow(app, until="Click Presentation")
    assert "#/pres/Project/files" in app.url
    if how == "reload":
        app.reload()
        app.wait_for_timeout(4000)
    else:
        app.keyboard.press("Escape")
        app.wait_for_timeout(1200)
    assert app.evaluate(gb.STATE) is None
    assert "put away" in app.evaluate(TOAST)
    gb._side(app, "folder")
    assert not app.evaluate(
        "()=>[...document.querySelectorAll('.recent-row,.recent-item')]"
        ".some(e=>e.getClientRects().length"
        "&&/^Project\\b/.test(e.innerText.trim()))")


def _tour_titles(page) -> list[str]:
    page.evaluate("()=>SemApp.tourStart?SemApp.tourStart():"
                  "document.getElementById('help-tour').click()")
    page.wait_for_timeout(600)
    out: list[str] = []
    for _ in range(12):
        t = page.evaluate(
            "()=>{const t=document.getElementById('tour');"
            "return !t||t.hidden?null:"
            "document.getElementById('tour-title').textContent}")
        if not t:
            break
        out.append(t)
        page.evaluate("()=>document.getElementById('tour-next').click()")
        page.wait_for_timeout(300)
    return out


def test_a_tour_is_about_what_is_on_screen(app):
    """a notes page and a project have no slide to be shown"""
    gb._start(app, "project", "folder")
    gb._follow(app, until="Click Presentation")
    titles = _tour_titles(app)
    assert titles and titles[0] == "A project"
    assert not any("slide" in t.lower() for t in titles)


# ---- Search ----

def test_a_command_acts_on_the_words_that_were_highlighted(app):
    gb._new(app, "log")
    _words(app, "one two three")
    app.keyboard.press("Control+Shift+ArrowLeft")
    _search(app, "italic", "Enter")
    html = app.evaluate("()=>document.querySelector('.lb-live .lb-tx')"
                        ".innerHTML")
    assert "<i>three</i>" in html or "italic" in html.split("three")[0][-60:]
    # Escape goes back to the highlighted words
    _search(app, "bold")
    assert app.evaluate("()=>String(getSelection())") == "three"
    # with the caret in the words, nothing of an object's is offered live
    # (the Duplicate that is there is the file's)
    app.keyboard.press("ArrowRight")
    rows = _search(app, "duplicate")
    assert rows[0].startswith("Duplicate File "), rows
    assert all("Select an object first" in r or r.startswith("Find ")
               for r in rows[1:]), rows


def test_a_logbook_has_no_show_to_find(app):
    gb._new(app, "log")
    rows = _search(app, "present")
    assert not any(r.startswith(("Present ", "Presenter")) for r in rows)
    # a row with a key beside the name is one line high too
    app.keyboard.press("Alt+q")
    app.keyboard.type("bold")
    app.wait_for_timeout(400)
    tall = app.evaluate(
        "()=>[...document.querySelectorAll('#rbn-search-list "
        ".rbn-search-row')].map(e=>e.getBoundingClientRect().height)")
    assert tall and max(tall) < 36


def test_enter_looks_for_words_that_name_no_command(app):
    gb._new(app)
    assert _search(app, "zebra crossing", "Enter")[0].startswith("Find ")
    assert app.evaluate("()=>{const f=document.getElementById('find-pop');"
                        "return !!f&&!f.hidden}")


def test_a_tables_commands_act_on_the_cells_that_were_picked(app):
    _table(app)
    _cell(app, 0, "a")
    _cell(app, 1, "b")
    _cell(app, 3, "d")
    # one cell is not enough, and says so
    assert "Select two or more cells first" in \
        _search(app, "merge cells", "Enter")[0]
    app.keyboard.press("Escape")
    # an empty cell is told from the empty one beside it
    _cell(app, 2)
    _search(app, "delete column", "Enter")
    assert app.evaluate(TABLE) == [["a", "b"], ["d", ""]]
    _cells(app, 2, 3)
    _search(app, "merge cells", "Enter")
    assert app.evaluate(TABLE) == [["a", "b"], ["d*2"]]


def test_highlighted_cells_are_not_dragged_apart(app):
    _table(app)
    _cell(app, 0, "a")
    _cell(app, 1, "b")
    _cells(app, 0, 1)
    _cells(app, 0, 4)
    assert app.evaluate(TABLE) == [["a", "b", ""], ["", "", ""]]
    # a box round each row's part of the cells picked now
    assert app.evaluate("()=>document.querySelectorAll("
                        "'.lb-live .lb-cellpick').length") == 2


# ---- what a control says of itself ----

def test_a_tip_says_page_in_a_logbook_and_board_on_a_starboard(app):
    tip = ("s=>{const e=document.querySelector(s);return SemApp.deckTip("
           "e.getAttribute('title')||e.getAttribute('data-tip'),e)}")
    gb._new(app, "log")
    _press(app, "#rbn-tab-images")
    said = app.evaluate(tip, "#et-web")
    assert "on the page" in said and "slide" not in said
    app.evaluate("()=>{location.hash='#/';}")
    app.wait_for_timeout(1000)
    gb._new(app, "star")
    assert app.evaluate("()=>document.getElementById('deck-stage')"
                        ".getAttribute('aria-label')") == "Starboard"
    _press(app, "#rbn-tab-images")
    said = app.evaluate(tip, "#et-web")
    assert "on the board" in said and "slide" not in said
