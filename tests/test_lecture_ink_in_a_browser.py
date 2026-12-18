# ruff: noqa: F811
"""A lecture's ink, kept and printed, in a browser.

Driven:

* the show's end: Keep for a PDF keeps the ink with the lecture, a board for
  each time the ink was cleared, and leaves the slides alone; Keep ink and
  Discard are as they were; ink only cleared is asked about too; undo in the
  show gives a cleared board back;
* the pages: every slide, the shown, those with ink; a page a board or a page
  a slide; the click the slide was at; a slide changed or deleted since as it
  was; a flip book on the page it was on; handouts and notes pages;
* Present > Lecture ink: what it says, PDF or handouts, Put on the slides,
  Rename, Delete, each a step of Ctrl+Z; kept in the file and across a reload;
* a stroke is as thick on a handout as the page is small.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import os
from pathlib import Path

from junoview.notebook.deck_schema import validate_deck
from junoview.notebook.presentations import as_presentations
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_ink_undo_in_a_browser import stroke
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    WIDE,
    open_deck,
)
from test_text_effects_in_a_browser import _t


def _deck():
    return [
        {"layout": "blank", "sid": "s0", "bg": "#ffffff", "notes": "Say hello",
         "annots": [
             _t("First", 8),
             {"k": "image", "x": 70, "y": 50, "w": 20, "h": 36, "src": SQUARE},
             _t("Arrives", 60, anim={"type": "fade", "order": 1})]},
        {"layout": "blank", "sid": "s1", "bg": "#ffffff",
         "annots": [_t("Second", 8)]},
        {"layout": "blank", "sid": "s2", "bg": "#ffffff",
         "annots": [_t("Third", 8)]},
        {"layout": "blank", "sid": "s3", "bg": "#ffffff",
         "annots": [_t("Fourth", 8)]}]


def _play(pg):
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(900)


def _draw(pg, y, key="i"):
    pg.keyboard.press(key)
    pg.wait_for_timeout(150)
    stroke(pg, y)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)


def _next(pg):
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(700)


def _end(pg, answer="alt"):
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(900)
    said = pg.evaluate("document.getElementById('ask-dlg').innerText")
    if answer:
        pg.evaluate("i=>document.getElementById('ask-'+i).click()", answer)
        pg.wait_for_timeout(500)
    return said


def _pages(pg, kind="slides", **more):
    m = {"which": "all", "each": "board", **more}
    return pg.evaluate("""([k,m])=>{m.lec=SemApp.deckPres().lecs[0].id;
      const r=SemDeckHandout(k,m);
      return [...r.querySelectorAll('.print-page')].map(p=>[
        [...p.querySelectorAll('.an-item.an-text')].filter(e=>getComputedStyle(
          e).visibility!=='hidden'&&getComputedStyle(e).opacity!=='0')
          .map(e=>e.textContent.trim()).join(' '),
        [...p.querySelectorAll('.lec-ink path')].map(q=>q.getAttribute(
          'stroke')).join()]);}""", [kind, m])


def _shot(pg, name):
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        pg.screenshot(path=str(Path(os.environ["JUNOVIEW_SHOT_DIR"]) / name))


def _lecture(pg):
    """slide 1: a stroke, cleared, a click on, a highlighter's; slide 2 shown;
    slide 3: a stroke; slide 4 never reached"""
    _play(pg)
    _draw(pg, 0.3)
    pg.keyboard.press("e")
    pg.wait_for_timeout(200)
    _next(pg)
    _draw(pg, 0.7, "h")
    _next(pg)
    _next(pg)
    _draw(pg, 0.5)
    return _end(pg)


RED, YEL = "#ff3b30", "#ffd60a"


def test_the_lecture_is_kept_and_its_pages(open_deck):
    pg = open_deck(_deck())
    before = pg.evaluate("JSON.stringify(SemApp.deckPres().slides.map(s=>"
                         "(s.annots||[]).length))")
    said = _lecture(pg)
    assert "2 strokes on 2 slides, and 1 page of ink you cleared" in said, said
    assert pg.evaluate("JSON.stringify(SemApp.deckPres().slides.map(s=>"
                       "(s.annots||[]).length))") == before
    lec = pg.evaluate("SemApp.deckPres().lecs")
    assert len(lec) == 1
    assert lec[0]["seen"] == ["s0", "s1", "s2"]
    assert [(b["sid"], b["k"]) for b in lec[0]["b"]] == [
        ("s0", 0), ("s0", 1), ("s2", 0)]
    assert sorted(lec[0]["sl"]) == ["s0", "s2"]
    assert "notes" not in lec[0]["sl"]["s0"]
    # a board at each click: the box that arrives is not on the first
    assert _pages(pg) == [["First", RED], ["First Arrives", YEL],
                          ["Second", ""], ["Third", RED], ["Fourth", ""]]
    assert _pages(pg, which="shown") == [
        ["First", RED], ["First Arrives", YEL], ["Second", ""],
        ["Third", RED]]
    assert _pages(pg, which="ink") == [["First", RED], ["First Arrives", YEL],
                                       ["Third", RED]]
    assert _pages(pg, which="ink", each="slide") == [
        ["First Arrives", YEL], ["Third", RED]]
    # on handouts and notes pages, with the slide's own notes
    assert len(_pages(pg, "ho6")) == 5
    assert pg.evaluate("document.querySelectorAll('#print-root .ho-sheet')"
                       ".length") == 1
    _pages(pg, "notes", which="ink")
    assert pg.evaluate("[...document.querySelectorAll('#print-root .ho-notes')]"
                       ".map(e=>e.textContent.trim())") == [
        "Say hello", "Say hello", ""]
    # a stroke is drawn in the page's own pixels: the page's scale is its own
    got = pg.evaluate("""(()=>{const p=document.querySelector(
      '#print-root .lec-ink path'),b=p.getBoundingClientRect(),
      s=p.closest('.ho-slot').getBoundingClientRect();
      return [p.getAttribute('vector-effect'),+p.getAttribute('stroke-width'),
        b.width/s.width];})()""")
    assert got[0] is None and abs(got[1] - 4) < 0.1
    assert abs(got[2] - 0.25) < 0.02                  # 20% to 45% of the page
    # an ordinary PDF has no ink
    pg.evaluate("SemDeckPrintRoot()")
    assert pg.evaluate("document.querySelectorAll('#print-root .lec-ink')"
                       ".length") == 0
    # what Python reads and writes is what is kept
    deck = pg.evaluate("SemApp.deckPres()")
    assert as_presentations([deck])[0]["lecs"] == lec
    assert not [p for p in validate_deck(as_presentations([deck]))
                if "lecs" in p.path]


def test_a_slide_changed_or_deleted_since_prints_as_it_was(open_deck):
    pg = open_deck(_deck())
    _lecture(pg)
    pg.evaluate("""()=>{const p=SemApp.deckPres();
      p.slides[0].annots[0].text='Changed';p.slides.splice(2,1);}""")
    assert _pages(pg) == [["First", RED], ["First Arrives", YEL],
                          ["Second", ""], ["Third", RED], ["Fourth", ""]]
    # the deck's own pages are the deck's now
    pg.evaluate("SemDeckPrintRoot()")
    words = pg.evaluate("document.getElementById('print-root').textContent")
    assert "Changed" in words and "First" not in words
    assert "Third" not in words


def test_the_menu_and_its_rows(open_deck):
    pg = open_deck(_deck())
    pg.evaluate("document.getElementById('rbn-tab-present').click()")
    pg.wait_for_timeout(300)
    pg.click("#pr-lecink")
    pg.wait_for_timeout(250)
    assert "Keep for a PDF" in pg.evaluate(
        "document.getElementById('lec-menu').textContent")
    pg.keyboard.press("Escape")
    _lecture(pg)
    # the toast's own door, to the one print question
    assert "PDF or handouts" in pg.evaluate(
        "document.getElementById('deck-toast').textContent")
    pg.evaluate("document.querySelector('#deck-toast .toast-act').click()")
    pg.wait_for_timeout(400)
    rows = pg.evaluate(
        "[...document.querySelectorAll('#ask-rows select')].filter("
        "s=>s.offsetParent).map(s=>[s.labels[0].textContent.trim(),"
        "[...s.options].map(o=>o.textContent)])")
    assert [r[0] for r in rows] == ["Each sheet", "Dark slides",
                                    "Lecture ink",
                                    "Which slides", "Ink cleared during the "
                                    "show"]
    assert pg.evaluate("document.getElementById('ask-t').textContent") \
        == "Lecture ink"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    def menu(word=None):
        pg.evaluate("document.getElementById('rbn-tab-present').click()")
        pg.wait_for_timeout(250)
        pg.click("#pr-lecink")
        pg.wait_for_timeout(250)
        text = pg.evaluate("document.getElementById('lec-menu').innerText")
        if word:
            pg.evaluate("w=>[...document.querySelectorAll('#lec-menu .hoh-row')"
                        "].find(b=>b.textContent.trim()===w).click()", word)
            pg.wait_for_timeout(400)
        return text

    text = menu("Rename")
    assert "Ink on 2 slides of the 3 shown, 3 pages of ink" in text, text
    assert "Lecture, " in text
    pg.evaluate("""()=>{const i=document.getElementById('ask-in');
      i.value='Week 3';document.getElementById('ask-ok').click();}""")
    pg.wait_for_timeout(300)
    assert pg.evaluate("SemApp.deckPres().lecs[0].name") == "Week 3"
    _shot_menu = menu()
    assert "Week 3" in _shot_menu
    _shot(pg, "lec-menu.png")
    pg.keyboard.press("Escape")
    # the strokes as drawings: the last ink of each slide
    menu("Put on the slides")
    kinds = pg.evaluate("SemApp.deckPres().slides.map(s=>(s.annots||[]).filter("
                        "a=>a.k==='draw').map(a=>a.color))")
    assert kinds == [[YEL], [], [RED], []], kinds
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert pg.evaluate("SemApp.deckPres().slides.every(s=>!(s.annots||[]).some("
                       "a=>a.k==='draw'))")
    menu("Delete")
    assert pg.evaluate("SemApp.deckPres().lecs===undefined")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert pg.evaluate("SemApp.deckPres().lecs[0].name") == "Week 3"
    # ...and it is there after a reload
    pg.wait_for_timeout(1800)
    pg.reload()
    pg.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    pg.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_timeout(1200)
    lec = pg.evaluate("SemApp.deckPres().lecs")
    assert lec and lec[0]["name"] == "Week 3" and len(lec[0]["b"]) == 3
    assert _pages(pg, which="ink") == [["First", RED], ["First Arrives", YEL],
                                       ["Third", RED]]


def test_the_other_answers_and_ink_only_cleared(open_deck):
    pg = open_deck(_deck())
    # cleared, and taken back by the show's own undo: nothing was cleared
    _play(pg)
    _draw(pg, 0.3)
    pg.keyboard.press("e")
    pg.wait_for_timeout(200)
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(200)
    said = _end(pg, "ok")
    assert "1 stroke on 1 slide" in said and "cleared" not in said, said
    got = pg.evaluate("[SemApp.deckPres().lecs===undefined,SemApp.deckPres()"
                      ".slides[0].annots.filter(a=>a.k==='draw').length]")
    assert got == [True, 1]
    # all of it cleared: asked about, and kept
    _play(pg)
    _draw(pg, 0.4)
    pg.keyboard.press("e")
    pg.wait_for_timeout(200)
    said = _end(pg, "ok")
    assert "Keep the ink you cleared?" in said
    assert pg.evaluate("SemApp.deckPres().lecs[0].b.length") == 1
    # and Discard keeps nothing
    _play(pg)
    _draw(pg, 0.4)
    _end(pg, "cancel")
    assert pg.evaluate("SemApp.deckPres().lecs.length") == 1
    # no ink, nothing asked
    _play(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(800)
    assert pg.evaluate("document.getElementById('ask-dlg').hidden")


def test_a_flip_book_is_on_the_page_it_was_on(open_deck):
    frames = [{"src": SQUARE}, {"src": WIDE}, {"src": SQUARE}]
    pg = open_deck([
        {"layout": "blank", "sid": "s0", "bg": "#ffffff", "annots": [
            {"k": "flip", "x": 20, "y": 20, "w": 40, "h": 50, "fid": "f1",
             "frames": frames},
            {"k": "image", "x": 80, "y": 80, "w": 8, "h": 14, "src": SQUARE}]},
        {"layout": "blank", "sid": "s1", "annots": [_t("End", 8)]}])
    _play(pg)
    _next(pg)                       # the book's second picture
    _draw(pg, 0.5)
    _end(pg)
    got = pg.evaluate("""(()=>{const r=SemDeckHandout('slides',{lec:SemApp
      .deckPres().lecs[0].id,which:'all',each:'board'});
      return [...r.querySelectorAll('.print-page')].map(p=>[
        [...p.querySelectorAll('.an-flip img')].map(i=>i.naturalWidth>
          i.naturalHeight?'wide':'square').join(),
        p.querySelectorAll('.lec-ink path').length]);})()""")
    assert len(got) == 2, got              # one page for the book, its ink
    assert got[0][0].startswith("wide") and got[0][1] == 1, got
