"""A logbook used the way a word processor is used, in a real Chromium.

Covers:

* a press in a page's margin, or on the dark area beside the page, puts the
  caret at the nearest place in the text, and a drag from there selects;
* clicking an inline picture leaves its line as tall as the picture;
* deleting that picture removes its line and puts the caret where it was;
* going back to the text from a picture returns the ribbon to the previous
  tab, not the Object tab;
* Ctrl+Z from outside the text undoes the last run of typing only;
* zooming keeps the caret in the text;
* Delete on a page's thumbnail removes nothing: a page goes with its text.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_word_features_in_a_browser import PICTURE, _new_logbook

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PARA = ("The ocean takes up most of the extra heat trapped by greenhouse "
        "gases, and how it moves that heat around decides where the warming "
        "shows. ")

CARET = """() => {const s=getSelection();if(!s.rangeCount) return null;
  const r=s.getRangeAt(0);let p=r.startContainer;
  while(p&&p.nodeName!=='P') p=p.parentNode;
  const tx=document.querySelector('.lb-body.lb-live .lb-tx');
  const ps=[...tx.querySelectorAll('p')];
  return {para:ps.indexOf(p),collapsed:r.collapsed,words:String(s),
    typing:document.activeElement===tx};}"""

RECT = """(i) => {const p=document.querySelectorAll(
  '.lb-body.lb-live .lb-tx p')[i];const r=p.getBoundingClientRect();
  return [r.left,r.top,r.right,r.bottom];}"""

PARAS = """() => [...document.querySelectorAll('.lb-body.lb-live .lb-tx p')]
  .map(p=>p.textContent)"""

TAB = """() => [...document.querySelectorAll('#deck .rbn-tab')].filter(
  e=>e.getAttribute('aria-selected')==='true').map(
  e=>e.textContent.trim()+(e.getClientRects().length?'':' (not in the row)'))"""

PIC_LINE = """() => {const p=document.querySelector(
  '.lb-body.lb-live .lb-tx p[data-obj]');
  return p?Math.round(p.getBoundingClientRect().height):-1;}"""

PIC_XY = """() => {const r=document.querySelector('#deck-stage .sv-live img')
  .closest('.an-item').getBoundingClientRect();
  return [r.left+r.width/2,r.top+r.height/2];}"""


def _three_paragraphs(pg):
    _new_logbook(pg)
    for i in range(3):
        pg.keyboard.type(f"P{i} " + PARA * 2, delay=0)
        pg.keyboard.press("Enter")
    time.sleep(1.0)


def test_a_press_in_the_margin_is_a_press_in_the_words(page):
    pg, _ctx, _errors = page
    _three_paragraphs(pg)
    left, top, right, _bottom = pg.evaluate(RECT, 1)
    # the left margin, beside the second paragraph's first line
    pg.mouse.click(left - 50, top + 8)
    time.sleep(0.3)
    c = pg.evaluate(CARET)
    assert c and c["typing"] and c["para"] == 1 and c["collapsed"], c
    pg.keyboard.type("zz", delay=0)
    time.sleep(0.3)
    assert pg.evaluate(PARAS)[1].startswith("zzP1 "), "typed at the line's start"
    # the right margin: the end of that line
    pg.mouse.click(right + 50, top + 8)
    time.sleep(0.3)
    c = pg.evaluate(CARET)
    assert c["typing"] and c["para"] == 1, c
    # the dark beside the page is the margin's too
    pg.mouse.click(left - 150, top + 8)
    time.sleep(0.3)
    c = pg.evaluate(CARET)
    assert c["typing"] and c["para"] == 1, c
    # a drag begun in the margin highlights to where it is let go
    pg.mouse.move(left - 40, top + 8)
    pg.mouse.down()
    pg.mouse.move(left - 30, top + 30, steps=4)
    pg.mouse.move(left + 200, top + 50, steps=6)
    pg.mouse.up()
    time.sleep(0.5)
    c = pg.evaluate(CARET)
    assert c["typing"] and not c["collapsed"], c
    assert c["words"].startswith("zzP1 The ocean"), c["words"][:40]
    # Shift and a press in the margin: from the caret to there
    pg.mouse.click(left + 60, top + 8)
    time.sleep(0.2)
    pg.keyboard.down("Shift")
    pg.mouse.click(right + 40, top + 30)
    pg.keyboard.up("Shift")
    time.sleep(0.3)
    c = pg.evaluate(CARET)
    assert c["typing"] and not c["collapsed"] and len(c["words"]) > 20, c


def test_a_picture_in_line_keeps_its_line_and_takes_it_when_deleted(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("One one one.", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Two two two.", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Three three.", delay=0)
    pg.keyboard.press("ArrowUp")
    pg.keyboard.press("End")
    time.sleep(0.3)
    assert pg.evaluate(TAB) == ["Home"]
    pg.evaluate(PICTURE)
    time.sleep(2.5)
    tall = pg.evaluate(PIC_LINE)
    assert tall > 100, tall
    # put in while typing: the caret is back in the words, and so is the
    # ribbon -- on the tab it was on, which is in the row
    assert pg.evaluate(TAB) == ["Home"], pg.evaluate(TAB)
    # clicking the picture leaves its line as tall as the picture
    xy = pg.evaluate(PIC_XY)
    pg.mouse.click(xy[0], xy[1])
    time.sleep(1.0)
    assert pg.evaluate(PIC_LINE) == tall, "the words ran up under the picture"
    assert pg.evaluate(TAB) == ["Object"]
    # back in the words: the ribbon leaves Object, which is not in the row
    left, top, _r, _b = pg.evaluate(RECT, 0)
    pg.mouse.click(left + 30, top + 8)
    time.sleep(0.8)
    assert pg.evaluate(PIC_LINE) == tall
    assert pg.evaluate(TAB) == ["Home"], pg.evaluate(TAB)
    # Delete takes the picture and its line, and the caret goes where it was
    xy = pg.evaluate(PIC_XY)
    pg.mouse.click(xy[0], xy[1])
    time.sleep(0.8)
    pg.keyboard.press("Delete")
    time.sleep(1.0)
    assert pg.evaluate("() => SemApp.deckPres().slides.flatMap(s=>s.annots)"
                       ".filter(a=>a.k==='image').length") == 0
    assert "data-obj" not in pg.evaluate(
        "() => SemApp.deckPres().flow.html||''")
    assert pg.evaluate(PIC_LINE) == -1, "no line left for a picture"
    c = pg.evaluate(CARET)
    assert c and c["typing"], c
    pg.keyboard.type("Typed where the picture was. ", delay=0)
    time.sleep(0.5)
    assert any(p.startswith("Typed where the picture was.")
               for p in pg.evaluate(PARAS)), pg.evaluate(PARAS)
    # ...and Ctrl+Z from the words brings the typing back out, then the
    # picture comes back with its line as tall as it was
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    for _ in range(4):
        if pg.evaluate(PIC_LINE) > 0:
            break
        pg.keyboard.press("Control+z")
        time.sleep(0.8)
    assert pg.evaluate(PIC_LINE) == tall


def test_undo_from_outside_the_words_takes_back_one_run_of_typing(page):
    pg, _ctx, _errors = page
    _three_paragraphs(pg)
    pg.keyboard.type("First run of words.", delay=0)
    time.sleep(1.4)                  # a pause in the typing
    pg.keyboard.type(" Second run of words.", delay=0)
    time.sleep(1.4)
    assert pg.evaluate(PARAS)[-1] == "First run of words. Second run of words."
    pg.keyboard.press("Escape")      # out of the text
    time.sleep(0.4)
    assert not pg.evaluate("document.activeElement.isContentEditable")
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    ps = pg.evaluate(PARAS)
    assert ps[-1] == "First run of words.", ps[-1]
    assert len(ps) == 4 and ps[0].startswith("P0 "), "the rest is still there"
    pg.keyboard.press("Control+y")
    time.sleep(0.8)
    assert pg.evaluate(PARAS)[-1] == "First run of words. Second run of words."
    # the text's own Ctrl+Z is the same step: leaving the text and pressing
    # Ctrl+Z again goes further back, it does not bring the words back
    left, top, _r, _b = pg.evaluate(RECT, 3)
    pg.mouse.click(left + 20, top + 8)
    pg.keyboard.press("Control+End")
    time.sleep(0.3)
    pg.keyboard.type(" Third run.", delay=0)
    time.sleep(1.4)
    pg.keyboard.press("Control+z")
    time.sleep(1.4)
    assert pg.evaluate(PARAS)[-1] == "First run of words. Second run of words."
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    assert pg.evaluate(PARAS)[-1] == "First run of words."


def test_zooming_keeps_the_caret_and_a_page_is_not_deleted_alone(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    for i in range(10):
        pg.keyboard.insert_text(f"P{i} " + PARA * 4)
        pg.keyboard.press("Enter")
    time.sleep(1.5)
    pg.keyboard.press("Control+Home")
    pg.keyboard.press("End")
    time.sleep(0.8)
    for sel in ("#zoom-in", "#zoom-out", "#zoom-val"):
        c = pg.evaluate("""(sel) => {const r=document.querySelector(sel)
          .getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];}""",
                        sel)
        pg.mouse.click(c[0], c[1])
        time.sleep(1.2)
        got = pg.evaluate(CARET)
        assert got and got["typing"] and got["para"] == 0, (sel, got)
    pg.keyboard.type("Q", delay=0)
    time.sleep(0.4)
    assert "Q" in pg.evaluate(PARAS)[0], "typed after zooming"
    # a page's thumbnail and Delete: nothing goes, and it says why
    pages = pg.evaluate("SemApp.deckPres().slides.length")
    assert pages >= 2
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    c = pg.evaluate("""() => {const r=document.querySelectorAll(
      '#film-list .film-row')[1].getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(c[0], c[1])
    time.sleep(0.8)
    pg.keyboard.press("Delete")
    time.sleep(1.0)
    assert pg.evaluate("SemApp.deckPres().slides.length") == pages
    assert pg.evaluate("SemApp.deckState().slide") == 1, "still on that page"
    said = pg.evaluate("""() => [...document.querySelectorAll('[class*=toast]')]
      .filter(e=>e.getClientRects().length).map(e=>e.textContent).join(' ')""")
    assert "To delete page 2, delete the words and pictures on it" in said, \
        said
    assert "Slide" not in said


# ---- Page breaks, headers, footnotes, wording ----

IN_VIEW = """() => {const tx=document.querySelector('.lb-body.lb-live .lb-tx');
  const s=getSelection();if(!s.rangeCount||document.activeElement!==tx) return null;
  const r=s.getRangeAt(0);let q=r.getClientRects()[0];
  let p=r.startContainer;while(p&&p.nodeName!=='P') p=p.parentNode;
  if(!q||(!q.height&&!q.top)) q=p.getBoundingClientRect();
  const st=document.querySelector('#deck-stage').getBoundingClientRect();
  const d2=tx.closest('.lb-body'),c=d2._lb;
  const top=(p.getBoundingClientRect().top-tx.getBoundingClientRect().top)/c.k;
  return {seen:q.top>=st.top&&q.bottom<=st.bottom,x:Math.round(q.left),
    col:Math.round(tx.getBoundingClientRect().left),
    page:Math.floor((top+4)/c.pitch),
    inPage:Math.round(top-Math.floor((top+4)/c.pitch)*c.pitch),
    slide:SemApp.deckState().slide};}"""


def test_a_page_break_takes_the_caret_and_the_view_to_the_new_page(page):
    """Ctrl+Enter on an empty line left the caret in the middle of the old
    page (an empty line needs no room, and stayed in the hair's width
    between the break's two halves); and after any page break the words
    typed on the new page were typed out of sight -- the browser's scroll
    anchoring put the view back at the top after every redraw."""
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("Line one.", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Line two.", delay=0)
    pg.keyboard.press("Enter")          # an empty line
    time.sleep(0.6)
    pg.keyboard.press("Control+Enter")
    time.sleep(1.5)
    at = pg.evaluate(IN_VIEW)
    assert at and at["page"] == 1 and at["inPage"] < 6, (
        "the empty line is at the top of page 2", at)
    assert abs(at["x"] - at["col"]) <= 2, "the caret at the left of the line"
    assert at["seen"], ("...and in view", at)
    assert pg.evaluate("SemApp.deckPres().slides.length") == 2
    pg.keyboard.type("Typed on page two.", delay=0)
    time.sleep(1.5)
    at = pg.evaluate(IN_VIEW)
    assert at and at["seen"] and at["slide"] == 1, (
        "what is typed on the new page is typed in sight", at)
    # a break in the middle of a line, and a third page
    pg.keyboard.press("Control+Enter")
    time.sleep(1.2)
    pg.keyboard.type("Page three.", delay=0)
    time.sleep(1.5)
    at = pg.evaluate(IN_VIEW)
    assert at and at["seen"] and at["slide"] == 2, at
    # Backspace at the start takes the break away, and the page with it
    pg.keyboard.press("Home")
    pg.keyboard.press("Backspace")
    time.sleep(1.2)
    assert pg.evaluate("SemApp.deckPres().slides.length") == 2
    assert pg.evaluate(PARAS)[-2:] == ["Typed on page two.", "Page three."]


def test_select_all_delete_undo_leaves_the_picture_in_line(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("Line one.", delay=0)
    pg.keyboard.press("Enter")
    time.sleep(0.4)
    pg.evaluate(PICTURE)
    time.sleep(2.5)
    pg.keyboard.type("After the picture.", delay=0)
    time.sleep(1.2)
    wrap = ("() => SemApp.deckPres().slides.flatMap(s=>s.annots)"
            ".filter(a=>a.k==='image').map(a=>a.wrap)")
    assert pg.evaluate(wrap) == ["inline"]
    tall = pg.evaluate(PIC_LINE)
    pg.keyboard.press("Control+a")
    pg.keyboard.press("Delete")
    time.sleep(1.0)
    assert pg.evaluate(PIC_LINE) == -1
    pg.keyboard.press("Control+z")
    time.sleep(1.5)
    assert pg.evaluate(PIC_LINE) == tall, "its line is back"
    assert pg.evaluate(wrap) == ["inline"], "and the picture is in line on it"


def test_leaving_a_header_or_a_note_is_a_press_in_the_words(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("Line one of the text.", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Line two of the text.", delay=0)
    time.sleep(0.8)
    sl = pg.evaluate("""() => {const r=document.querySelector(
      '#deck-stage>.slide').getBoundingClientRect();return [r.left,r.top];}""")
    left, top, _r, _b = pg.evaluate(RECT, 1)
    # a header typed in the top margin; a press in the text leaves it
    pg.mouse.dblclick(sl[0] + 300, sl[1] + 40)
    time.sleep(0.8)
    assert pg.evaluate("!!document.querySelector('.lb-hf-ed')")
    pg.keyboard.type("Hdr", delay=0)
    time.sleep(0.3)
    pg.mouse.click(left + 100, top + 8)
    time.sleep(0.8)
    assert not pg.evaluate("!!document.querySelector('.lb-hf-ed')")
    assert pg.evaluate("SemApp.deckPres().head.text") == "Hdr"
    c = pg.evaluate(CARET)
    assert c and c["typing"] and c["para"] == 1, c
    pg.keyboard.type("Q", delay=0)
    time.sleep(0.4)
    assert "Q" in pg.evaluate(PARAS)[1], "typed where the press was"
    # ...and so does a press in the margin
    pg.mouse.dblclick(sl[0] + 300, sl[1] + 40)
    time.sleep(0.8)
    pg.keyboard.type(" more", delay=0)
    time.sleep(0.3)
    pg.mouse.click(left - 50, top + 8)
    time.sleep(0.8)
    assert pg.evaluate("SemApp.deckPres().head.text") == "Hdr more"
    c = pg.evaluate(CARET)
    assert c and c["typing"] and c["para"] == 1, c
    # the text not being typed in (Escape): a press in the margin opens it
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    assert not pg.evaluate("document.activeElement.isContentEditable")
    pg.mouse.click(left - 50, top + 8)
    time.sleep(0.5)
    c = pg.evaluate(CARET)
    assert c and c["typing"] and c["para"] == 1, c
    # a footnote in a two-line logbook makes no second page
    pg.keyboard.press("Control+End")
    time.sleep(0.3)
    pg.keyboard.press("Control+Alt+f")
    time.sleep(1.2)
    assert pg.evaluate("!!document.querySelector('.lb-fned')")
    pg.keyboard.type("A note at the foot.", delay=0)
    time.sleep(0.8)
    assert pg.evaluate("SemApp.deckPres().slides.length") == 1, (
        "a note's band is not a page break")
    pg.keyboard.press("Enter")           # closes the note
    time.sleep(1.0)
    assert pg.evaluate("SemApp.deckPres().slides.length") == 1
    assert pg.evaluate("Object.values(SemApp.deckPres().lbfn)[0].t") == (
        "A note at the foot.")


def test_a_logbooks_find_and_comments_speak_of_pages(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.keyboard.type("Some words to find.", delay=0)
    time.sleep(0.6)
    pg.keyboard.press("Control+f")
    time.sleep(0.8)
    opts = pg.evaluate("""() => [...document.querySelector('#find-range')
      .options].filter(o=>!o.hidden).map(o=>o.textContent)""")
    assert opts == ["All pages"], opts
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    pg.evaluate("document.getElementById('lb-cmpane').click()")
    time.sleep(0.8)
    said = pg.evaluate("""() => [...document.querySelectorAll(
      '.cmt-tabs .anim-tab, .cmt-empty')].map(e=>e.textContent.trim())""")
    assert said == ["This page", "All pages", "No comments on this page."], said
