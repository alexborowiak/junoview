"""What Ctrl+Z brings back, and what a key leaves alone, in a browser.

The only slide of a presentation cut and undone; a starboard, which has no
slide for a key or the right-click menu to take or add; an object deleted,
back and selected, in a talk with headings as without; a logbook's Contents
and endnote as one step each, and nothing typed coming back past the first
step; a note turned into a checklist and back, with its headings; a flip book
copied with the words on its pages.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium, need_browser
from decks_browser_helpers import menu_rows

TEXT = {"k": "text", "x": 6, "y": 8, "w": 40, "text": "A heading"}
RECT = {"k": "rect", "x": 55, "y": 10, "w": 20, "h": 20}
PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJ"
       "AAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
COUNT = "SemApp.deckPres().slides.map(s=>(s.annots||[]).length)"


@pytest.fixture(scope="module")
def browser():
    need_browser()
    with chromium() as b:
        yield b


def _slide(*annots):
    return {"layout": "blank", "panes": [], "annots": [dict(a) for a in annots]}


def _key(pg, key, wait=700):
    pg.keyboard.press(key)
    pg.wait_for_timeout(wait)


def _press(pg, sel, wait=700):
    pg.locator(sel).first.click()
    pg.wait_for_timeout(wait)


def test_the_only_slide_cut_comes_back(browser, tmp_path):
    rec = [{"name": "talk", "slides": [_slide(TEXT, RECT)]}]
    with app(browser, tmp_path, rec) as pg:
        _key(pg, "Escape", 200)
        _press(pg, "#hm-cut")
        assert pg.evaluate(COUNT) == [0]
        for key, want in (("z", [2]), ("y", [0]), ("z", [2])):
            _key(pg, f"Control+{key}")
            assert pg.evaluate(COUNT) == want


PICKED = """[...document.querySelectorAll('#deck-stage .an-item.sel')]
  .map(e=>+e.dataset.idx)"""


@pytest.mark.parametrize("sections", [None, {"q": {"name": "Part one"}}],
                         ids=["no headings", "headings"])
def test_what_comes_back_is_selected(browser, tmp_path, sections):
    slide = _slide(TEXT, RECT)
    rec = {"name": "talk", "slides": [slide, _slide(TEXT)]}
    if sections:
        rec["sections"] = sections
        for s in rec["slides"]:
            s["sec"] = "q"
    with app(browser, tmp_path, [rec]) as pg:
        at = pg.evaluate("""()=>{const r=document.querySelector(
          '#deck-stage .an-item[data-idx="1"]').getBoundingClientRect();
          return [r.x+r.width/2,r.y+r.height/2];}""")
        pg.mouse.click(*at)
        pg.wait_for_timeout(300)
        assert pg.evaluate(PICKED) == [1]
        _key(pg, "Delete")
        assert pg.evaluate(COUNT) == [1, 1] and pg.evaluate(PICKED) == []
        _key(pg, "Control+z")
        assert pg.evaluate(COUNT) == [2, 1] and pg.evaluate(PICKED) == [1]


def test_a_starboard_has_no_slide_to_take_or_add(browser, tmp_path):
    rec = [{"name": "board", "kind": "starboard",
            "slides": [_slide(TEXT, RECT)]}]
    with app(browser, tmp_path, rec, name="board") as pg:
        for key in ("Control+x", "Control+d", "Control+m"):
            _key(pg, "Escape", 200)
            _key(pg, key)
            assert pg.evaluate(COUNT) == [2], key
        pg.evaluate("""()=>{
          const r=document.querySelectorAll('.annot-layer>.an-item')[1]
            .getBoundingClientRect();window.__at=[r.x+2,r.y+r.height/2];}""")
        pg.mouse.click(*pg.evaluate("__at"), button="right")
        pg.wait_for_timeout(400)
        menu = menu_rows(pg)
        assert "Bring to front" in menu
        assert not [r for r in menu if "slides" in r], menu


FLOW = "SemApp.deckPres().flow.html"


def _logbook():
    html = ('<p data-st="title">Ocean heat</p><p data-st="h1">Methods</p>'
            "<p>The ocean takes up most of the heat.</p>")
    return [{"name": "lb", "kind": "logbook", "page": "a4p", "slides": [],
             "flow": {"html": html,
                      "text": "Ocean heat\nMethods\nThe ocean takes up most "
                              "of the heat."}}]


def test_a_file_that_came_with_no_page_has_nothing_to_undo(browser, tmp_path):
    with app(browser, tmp_path, [*_logbook(), {"name": "talk", "slides": []}],
             name="lb", wait=".lb-live .lb-tx p") as pg:
        pg.wait_for_timeout(600)
        assert pg.is_disabled("#dc-undo")
        was = pg.evaluate(FLOW)
        _press(pg, ".lb-live .lb-tx p:nth-of-type(3)")
        pg.keyboard.type("abc ")
        pg.wait_for_timeout(1300)
        # more undos than there are steps, and all of it still comes forward
        for _ in range(5):
            _key(pg, "Control+z", 200)
        assert "abc" not in pg.evaluate(FLOW)
        for _ in range(5):
            _key(pg, "Control+y", 200)
        assert "abc " in pg.evaluate(FLOW)
        assert len(was) < len(pg.evaluate(FLOW))
        pg.evaluate("SemApp.deckChoose('talk')")
        pg.wait_for_timeout(900)
        assert pg.evaluate("SemApp.deckPres().slides.length") == 1
        assert pg.is_disabled("#dc-undo")
        _key(pg, "Control+m", 400)
        pg.keyboard.press("Escape")
        pg.keyboard.press("Escape")
        for _ in range(3):
            _key(pg, "Control+z", 200)
        assert pg.evaluate("SemApp.deckPres().slides.length") == 1
        _key(pg, "Control+y", 400)
        assert pg.evaluate("SemApp.deckPres().slides.length") == 2


def test_a_logbooks_contents_and_endnote_are_one_step_each(browser, tmp_path):
    with app(browser, tmp_path, _logbook(), name="lb",
             wait=".lb-live .lb-tx p") as pg:
        line = ".lb-live .lb-tx p:nth-of-type(3)"
        _press(pg, line)
        # the app's own spelling of the page, so a step is all that differs
        pg.keyboard.type("x")
        pg.wait_for_timeout(1300)
        _key(pg, "Control+z", 1300)
        was = pg.evaluate(FLOW)
        _press(pg, "#rbn-tab-lbrefs")
        for sel in ("#lb-toc", "#lb-en"):
            _press(pg, line)
            _press(pg, sel, 1300)
            assert pg.evaluate(FLOW) != was, sel
            _key(pg, "Control+z", 1300)
            assert pg.evaluate(FLOW) == was, sel
        # past the first step nothing that was undone is typed again
        _press(pg, line)
        pg.keyboard.type("abc ")
        pg.wait_for_timeout(1300)
        for _ in range(4):
            _key(pg, "Control+z", 1100)
        assert "abc" not in pg.evaluate(FLOW)


CARD = """()=>{const c=SemApp.deckPres().cards[0];
  return [c.html||'',(c.items||[]).map(i=>i.t)]}"""


def test_a_note_made_a_checklist_comes_back_with_its_headings(
        browser, tmp_path):
    html = '<p data-st="h1">Plan</p><p>Books.</p><p>Papers.</p>'
    rec = [{"name": "Notes", "kind": "notes",
            "cards": [{"id": "a", "title": "Plan", "made": 1, "at": 1,
                       "text": "Plan\nBooks.\nPapers.", "html": html}],
            "slides": [{"layout": "blank", "panes": []}]}]
    with app(browser, tmp_path, rec, name="Notes",
             wait="#deck.kind-notes .jn-card") as pg:
        _press(pg, ".jn-card .jn-body")
        _press(pg, ".jn-ed-body p:nth-of-type(3)")
        _press(pg, "#rbn-tab-images")
        items = ["Plan", "Books.", "Papers."]
        _press(pg, "#jn-ins-items")
        assert pg.evaluate(CARD) == ["", items]
        _key(pg, "Control+z")
        assert pg.evaluate(CARD) == [html, []]
        _key(pg, "Control+y")
        assert pg.evaluate(CARD) == ["", items]
        # an item deleted by its × comes back, with no click in between
        row = pg.locator(".jn-ed:not(.jn-ed-take) .jn-it").nth(1)
        row.hover()
        row.locator(".jn-x").click()
        pg.wait_for_timeout(700)
        assert pg.evaluate(CARD) == ["", ["Plan", "Papers."]]
        _key(pg, "Control+z")
        assert pg.evaluate(CARD) == ["", items]
        # untouched, Checkboxes again gives the text as it was
        _press(pg, "#jn-ins-items")
        assert pg.evaluate(CARD) == [html, []]


def test_a_copied_flip_book_has_its_own_words(browser, tmp_path):
    book = {"k": "flip", "x": 10, "y": 30, "w": 30, "h": 30, "fid": "fb",
            "frames": [{"src": PNG}, {"src": PNG}]}
    word = dict(TEXT, x=12, y=66, w=20, fb="fb", ff=1)
    rec = [{"name": "talk", "slides": [_slide(book, word)]}]
    with app(browser, tmp_path, rec) as pg:
        _key(pg, "Control+a", 300)
        _key(pg, "Control+d")
        got = pg.evaluate("""k=>SemApp.deckPres().slides[0].annots
          .map(a=>a[k]).filter(Boolean)""", "fid")
        tied = pg.evaluate("""k=>SemApp.deckPres().slides[0].annots
          .map(a=>a[k]).filter(Boolean)""", "fb")
        assert len(set(got)) == 2 and sorted(tied) == sorted(got)
