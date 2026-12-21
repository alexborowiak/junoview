"""A new logbook starts as Blank, Report, Lab notebook, Thesis chapter,
Meeting notes or Letter.

Driven in a real Chromium: the question that names a new logbook offers
them and a blank logbook takes no extra presses; each template's text,
prompts, numbers and tables; a prompt goes on the first key and is in no
export; a logbook saved as a template is offered in this browser and can be
removed; a project's New offers them too.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os
import time
import zipfile

import pytest

import test_logbook_word_features_in_a_browser as _word
from decks_browser_helpers import click, in_a_project

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _new(pg, door="pr-newlog"):
    pg.evaluate(f"document.getElementById('{door}').click()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden"
                         "&&document.querySelectorAll('.lb-tplcard').length>=6",
                         timeout=15000)
    time.sleep(0.6)


def _pick(pg, tid):
    pg.evaluate(f"document.querySelector('.lb-tplcard[data-tpl=\"{tid}\"]').click()")
    time.sleep(0.8)


def _done(pg):
    """named and made; nothing more is asked"""
    pg.keyboard.press("Enter")
    time.sleep(1.5)


def _html(pg):
    time.sleep(1.2)
    return pg.evaluate("SemApp.deckPres().flow.html||SemApp.deckPres().flow.text")


def _p(pg, js):
    return pg.evaluate("() => {const p=SemApp.deckPres();return (" + js + ");}")


def test_a_blank_one_takes_no_longer_than_it_did(page):
    pg, _, _ = page
    _new(pg)
    cards = pg.evaluate("""() => [...document.querySelectorAll('.lb-tplcard')].map(b=>
      [b.querySelector('.nt-name').textContent,b.getAttribute('aria-pressed'),
       b.querySelector('.lb-tplpage').getBoundingClientRect().height>100])""")
    assert [c[0] for c in cards] == ["Blank", "Report", "Lab notebook",
                                     "Thesis chapter", "Meeting notes", "Letter"]
    assert [c[1] for c in cards] == ["true"] + ["false"] * 5
    assert all(c[2] for c in cards)
    # a card is its first page: the words are on it, dark on white
    seen = pg.evaluate("""() => {const p=document.querySelector(
      '.lb-tplcard[data-tpl=report] .lb-tx p[data-st=h1]'),r=p.getBoundingClientRect(),
      b=p.closest('.lb-tplpage').getBoundingClientRect();
      return [p.textContent,r.top>b.top&&r.bottom<b.bottom,
        getComputedStyle(p).color];}""")
    assert seen == ["Introduction", True, "rgb(31, 35, 40)"], seen
    # the name has the caret, and Enter is all a blank one needs
    assert pg.evaluate("document.activeElement.id") == "ask-in"
    _done(pg)
    # (nothing of the question stays in the page)
    assert pg.evaluate("document.querySelectorAll('.lb-tplcard,.ask-more .lb-tx')"
                       ".length") == 0
    assert _p(pg, "p.kind") == "logbook" and not _p(pg, "p.flow.html||p.flow.text")
    assert _p(pg, "JSON.stringify([p.foot.text,p.head||null,p.lbhn||0])") \
        == '["{n}",null,0]'
    pg.keyboard.type("Straight in")
    assert "Straight in" in _html(pg)


def test_one_press_and_it_is_the_logbook(page, tmp_path):
    pg, ctx, _ = page
    _new(pg)
    _pick(pg, "letter")
    _pick(pg, "report")
    # a name nobody has typed says what it is, and is still there to type over
    assert pg.evaluate("[document.getElementById('ask-in').value,"
                       "document.activeElement.id]") == ["report", "ask-in"]
    _done(pg)
    assert _p(pg, "p.name") == "report" and _p(pg, "p.lbhn") == 1
    assert _p(pg, "p.foot.text") == "Page {n} of {N}"
    assert _p(pg, "p.head.skipFirst") == 1
    # its headings are numbered, its prompts drawn faint and no words of it
    look = pg.evaluate("""() => {
      const ps=[...document.querySelectorAll('.lb-live .lb-tx p')];
      const ph=ps.filter(p=>p.dataset.ph),a=getComputedStyle(ph[0],'::before');
      return [ps.filter(p=>p.dataset.hno).map(p=>p.dataset.hno+p.textContent),
        ph.length,a.content,+a.opacity<0.6,ph.map(p=>p.textContent).join('')];}""")
    assert look[0] == ["1Introduction", "2Methods", "3Results", "4Discussion",
                       "5Conclusions"], look
    assert look[1] > 6 and look[2] == '"Title of the report"' and look[3]
    assert look[4] == ""
    # the caret is in the title: the first key takes its prompt, Ctrl+Z gives
    # it back
    pg.keyboard.type("Sea ice")
    time.sleep(0.4)
    first = "document.querySelector('.lb-live .lb-tx p').outerHTML"
    got = pg.evaluate(first)
    assert "Sea ice" in got and "data-ph" not in got, got
    pg.keyboard.press("Control+z")
    time.sleep(0.4)
    assert 'data-ph="Title of the report"' in pg.evaluate(first)
    pg.keyboard.type("Sea ice")
    pg.keyboard.press("Enter")
    time.sleep(0.3)
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-tx p')[1]"
                       ".hasAttribute('data-ph')") is False
    pg.keyboard.press("Control+z")
    time.sleep(0.4)
    html = _html(pg)
    assert html.startswith('<p data-st="title">Sea ice</p>'), html[:200]
    assert 'data-ph="What was found"' in html
    # in no export: the page, and the Word file
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = tmp_path / "r.html"
    dst.write_bytes(open(dl.value.path(), "rb").read())
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    time.sleep(1.2)
    shown = p2.evaluate("""() => [...document.querySelectorAll(
      '.print-page p[data-ph]')]
      .map(p=>getComputedStyle(p,'::before').content)""")
    p2.close()
    assert shown and set(shown) == {"none"}, shown
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    path = tmp_path / "r.docx"
    path.write_bytes(open(dl.value.path(), "rb").read())
    doc = zipfile.ZipFile(path).read("word/document.xml").decode()
    assert "Sea ice" in doc and "Introduction" in doc and "What was found" not in doc


def test_each_of_the_others(page):
    pg, _, _ = page
    for tid, checks in (
        ("lab", ["p.foot.align==='right'", "/data-tbl=/.test(p.flow.html)",
                 "/data-st=\"h2\">[^<]*\\d\\d:\\d\\d</.test(p.flow.html)",
                 "/\\u2610/.test(p.flow.text)"]),
        ("thesis", ["p.lbhn===1", "p.lbm.l===38", "p.slides[0].annots[0].lh===1.8",
                    "p.slides[0].annots[0].font==='serif'"]),
        ("meeting", ["/data-ts=\"rows first\"/.test(p.flow.html)",
                     "/data-list=\"number\" data-ph=/.test(p.flow.html)",
                     "/data-ts=\"soft\"/.test(p.flow.html)"]),
        ("letter", ["p.foot.skipFirst===1", "/data-al=\"r\"/.test(p.flow.html)",
                    "!p.head"])):
        _new(pg)
        _pick(pg, tid)
        _done(pg)
        for c in checks:
            assert _p(pg, c) is True, (tid, c, _p(pg, "p.flow.html"))
        # a page that is one page, with its words inside its margins
        assert _p(pg, "p.slides.length") == 1, tid
        pg.keyboard.type("Mine")
        assert "Mine" in _html(pg)


def test_your_own_is_kept_offered_and_taken_off(page):
    pg, _, _ = page
    _new(pg)
    _done(pg)
    pg.keyboard.type("Protocol for the coring team")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Step one")
    pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
    time.sleep(1.2)
    pg.evaluate("document.getElementById('mi-lbtpl').click()")
    time.sleep(0.5)
    pg.evaluate("document.getElementById('ask-in').value='Coring protocol'")
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(0.8)
    # offered, in a page loaded again
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'", timeout=60000)
    time.sleep(1)
    _new(pg)
    time.sleep(0.8)
    names = pg.evaluate("[...document.querySelectorAll('.lb-tplcard .nt-name')]"
                        ".map(b=>b.textContent)")
    assert names[-1] == "Coring protocol", names
    pg.evaluate("[...document.querySelectorAll('.lb-tplcard')].pop().click()")
    time.sleep(0.8)
    assert pg.evaluate("document.getElementById('ask-in').value") == "Coring protocol"
    _done(pg)
    html = _html(pg)
    assert "Protocol for the coring team" in html and 'data-st="h1">Step one' in html
    # its own file: a change to it is not the template's
    pg.keyboard.type("Changed ")
    time.sleep(1.2)
    # taken off, on a second press
    _new(pg)
    time.sleep(0.6)
    for _ in range(2):
        pg.evaluate("[...document.querySelectorAll('.lb-tplx')]"
                    ".find(b=>/Remove/.test(b.textContent)).click()")
        time.sleep(0.3)
    assert pg.evaluate("document.querySelectorAll('.lb-tplown').length") == 0
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    _new(pg)
    time.sleep(0.6)
    assert pg.evaluate("document.querySelectorAll('.lb-tplcard').length") == 6


def test_a_card_has_what_is_placed_on_the_page(page):
    """A picture between the words, and a box over them"""
    pg, _, errors = page
    _new(pg)
    _done(pg)
    pg.keyboard.type("Cruise report")
    pg.evaluate("document.querySelector('.lb-st[data-st=title]').click()")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    time.sleep(0.4)
    pg.evaluate(_word.PICTURE)
    time.sleep(2.5)
    was = pg.evaluate("""() => {const a=SemApp.deckPres().slides[0].annots
      .find(o=>o.k==='image');return [a.x,a.y,a.w];}""")
    pg.evaluate("document.getElementById('mi-lbtpl').click()")
    time.sleep(0.5)
    pg.evaluate("document.getElementById('ask-in').value='Cruise'")
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(0.8)
    _new(pg)
    time.sleep(0.8)
    got = pg.evaluate("""() => {const c=[...document.querySelectorAll(
      '.lb-tplcard')].pop(),p=c.querySelector('.lb-tplpage'),
      i=p.querySelector('.an-item img'),b=p.getBoundingClientRect(),
      r=i?i.closest('.an-item').getBoundingClientRect():null;
      return {name:c.querySelector('.nt-name').textContent,pics:!!i,
        x:r&&(r.left-b.left)/b.width*100,y:r&&(r.top-b.top)/b.height*100,
        w:r&&r.width/b.width*100,drawn:i&&i.naturalWidth>0,
        words:p.querySelector('.lb-tx').textContent.trim(),
        place:getComputedStyle(p).position,
        live:p.querySelectorAll('.lb-live,[contenteditable=true],.an-handle')
          .length,left:document.querySelectorAll('body>.lb-tplpage').length}}""")
    assert got["name"] == "Cruise" and got["pics"] and got["drawn"], got
    assert abs(got["x"] - was[0]) < 1.5 and abs(got["w"] - was[2]) < 1.5, got
    assert abs(got["y"] - was[1]) < 2, got
    assert got["words"] == "Cruise report" and got["place"] == "relative"
    assert got["live"] == 0 and got["left"] == 0
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        pg.screenshot(path=os.path.join(os.environ["JUNOVIEW_SHOT_DIR"],
                                        "lb-template-card.png"))
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    # Cancel makes no logbook: the one that was on screen is back, drawn
    # as a page to write on
    assert "Cruise report" in _html(pg)
    assert pg.evaluate("!!document.querySelector('.lb-body.lb-live .lb-tx')")
    assert not errors, errors


def test_a_projects_new_has_them(page):
    pg, _, _ = page
    pg.evaluate("SemApp.deckNew()")
    time.sleep(1.5)
    pg.keyboard.press("Enter")          # a blank presentation
    time.sleep(1)
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    in_a_project(pg, "Station project")
    click(pg, "#sht-add")
    time.sleep(0.5)
    click(pg, "#sht-new-log")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden"
                         "&&document.getElementById('ask-t').textContent"
                         ".startsWith('New logbook')"
                         "&&document.querySelectorAll('.lb-tplcard').length>=6",
                         timeout=15000)
    time.sleep(0.5)
    _pick(pg, "meeting")
    assert pg.evaluate("document.getElementById('ask-in').value") == "Meeting notes"
    pg.keyboard.press("Enter")
    # made, not opened: File control picks its row, and it opens from there
    pg.wait_for_function("!!document.querySelector("
                         "'#deck-folder .fdp-row.is-sel .ct-go')", timeout=8000)
    pg.evaluate("document.querySelector("
                "'#deck-folder .fdp-row.is-sel .ct-go').click()")
    time.sleep(2)
    assert _p(pg, "p.name").endswith("Meeting notes") and "Agenda" in _html(pg)
    assert _p(pg, "p.kind") == "logbook"
