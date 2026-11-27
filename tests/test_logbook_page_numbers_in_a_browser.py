"""A logbook's pages are numbered i, ii, iii or from a given number.

Layout > Page number > Number format applies to the section on screen.
Driven in a real Chromium: the footers, thumbnails, contents and page
references read the section's numbers; a section break continues in the
format of the section it split; Ctrl+Z restores the previous format; the
caret stays where it was after the form; the Word file and the standalone
page agree.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import os
import re
import time
import zipfile
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_word_features_in_a_browser import _caret_at, _deck, _new_logbook

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

SHOTS = os.environ.get("JUNOVIEW_SHOTS", "")


def shot(pg, name):
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(Path(SHOTS) / f"{name}.png"))


def _tab(pg, name):
    pg.evaluate(f"document.getElementById('rbn-tab-{name}').click()")
    time.sleep(0.3)


def _feet(pg):
    """Each page's footer, in order (a page is drawn as it comes near)."""
    out = []
    was = pg.evaluate("document.getElementById('deck-stage').scrollTop")
    for i in range(pg.evaluate("SemApp.deckPres().slides.length")):
        pg.evaluate("""i => {const st=document.getElementById('deck-stage');
          const el=document.querySelector('#deck-stage .sv-pic[data-si="'+i+'"]')
            ||document.querySelector('#deck-stage>.slide.sv-live');
          st.scrollTop+=el.getBoundingClientRect().top
            -st.getBoundingClientRect().top-40;}""", i)
        pg.wait_for_function("""i => {const el=document.querySelector(
          '#deck-stage .sv-pic[data-si="'+i+'"]')||document.querySelector(
          '#deck-stage>.slide.sv-live');
          return !!(el&&el.querySelector('.slide-foot'));}""", arg=i,
                             timeout=8000)
        time.sleep(0.6)      # drawn again when it has changed
        out.append(pg.evaluate("""i => {const el=document.querySelector(
          '#deck-stage .sv-pic[data-si="'+i+'"]')||document.querySelector(
          '#deck-stage>.slide.sv-live');
          return el.querySelector('.slide-foot').textContent;}""", i))
    pg.evaluate("y => {document.getElementById('deck-stage').scrollTop=y;}", was)
    time.sleep(0.3)
    return out


def _film(pg):
    return pg.evaluate("[...document.querySelectorAll('.film-row .film-n')]"
                       ".map(e=>e.textContent)")


def _menu(pg, words):
    _tab(pg, "lblayout")
    b = pg.evaluate("""() => {const r=document.getElementById('lb-pnum')
      .getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,r.width];}""")
    assert b[2] > 0
    pg.mouse.click(b[0], b[1])
    time.sleep(0.4)
    r = pg.evaluate("""w => {const b=[...document.querySelectorAll(
      '#lb-pnum-menu .dc-mi')].find(b=>b.textContent.indexOf(w)>=0);
      const r=b.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];}""",
                    words)
    shot(pg, "t1103-menu")
    pg.mouse.click(r[0], r[1])
    time.sleep(0.6)


def _format(pg, fmt, start=None, how=None):
    """Number format: the format picked, the number to start at typed."""
    _menu(pg, "Number format")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.evaluate("""([f,h]) => {const s=[...document.querySelectorAll(
      '#ask-rows select')];s[0].value=f;if(h) s[1].value=h;}""", [fmt, how])
    if start is not None:
        pg.evaluate("document.querySelector('#ask-rows input[type=number]').focus()")
        pg.keyboard.press("Control+a")
        pg.keyboard.type(str(start))
    shot(pg, "t1103-form")
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(0.9)


def _thesis(pg):
    """Two pages of front matter, then Chapter one on two pages."""
    _new_logbook(pg)
    pg.keyboard.type("Preface words")
    pg.keyboard.press("Control+Enter")
    time.sleep(0.6)
    pg.keyboard.type("Second page of the front matter")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Chapter one")
    time.sleep(0.4)
    pg.keyboard.press("Home")
    _tab(pg, "lblayout")
    pg.evaluate("document.getElementById('lb-secbreak').click()")
    time.sleep(1.5)
    pg.keyboard.press("End")
    _tab(pg, "home")
    pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
    time.sleep(0.4)
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Its words")
    pg.keyboard.press("Control+Enter")
    time.sleep(0.6)
    pg.keyboard.type("Its second page")
    time.sleep(1)
    _menu(pg, "Bottom of page, centre")
    time.sleep(0.8)


def _go(pg, i):
    pg.evaluate(f"document.querySelector('.film-row[data-idx=\"{i}\"] .film-label')"
                ".click()")
    time.sleep(1)


def test_the_form_the_footers_the_thumbnails_and_undo(page):
    pg, _, _ = page
    _thesis(pg)
    assert _feet(pg) == ["1", "2", "3", "4"], _feet(pg)
    # the second section starts at 1, the caret back in the text after
    _caret_at(pg, 1, 3)
    _format(pg, "1", start=1)
    assert _feet(pg) == ["1", "2", "1", "2"], _feet(pg)
    assert pg.evaluate("document.activeElement.classList.contains('lb-tx')")
    pg.keyboard.type("Q")
    time.sleep(0.3)
    assert pg.evaluate("document.querySelectorAll('.lb-body.lb-live .lb-tx p')[1]"
                       ".textContent") == "ItsQ words"
    pg.keyboard.press("Backspace")
    # the first is i, ii -- and is the only one changed
    _go(pg, 0)
    _format(pg, "i")
    assert _feet(pg) == ["i", "ii", "1", "2"], _feet(pg)
    assert _film(pg) == ["i", "ii", "1", "2"], _film(pg)
    ids = _deck(pg, "p.slides.map(s=>s.sec)")
    assert _deck(pg, "p.lbpn") == {ids[0]: {"f": "i"}, ids[2]: {"s": 1}}
    shot(pg, "t1103-feet")
    # Ctrl+Z takes the format back, Ctrl+Y puts it on again
    pg.keyboard.press("Escape")
    time.sleep(0.2)
    pg.keyboard.press("Control+z")
    time.sleep(1)
    assert _feet(pg) == ["1", "2", "1", "2"], _feet(pg)
    assert _film(pg) == ["1", "2", "1", "2"], _film(pg)
    pg.keyboard.press("Control+y")
    time.sleep(1)
    assert _feet(pg) == ["i", "ii", "1", "2"], _feet(pg)
    # a number typed is a number to start at: the menu need not be changed
    _go(pg, 2)
    _format(pg, "A", start=3)
    assert _feet(pg) == ["i", "ii", "C", "D"], _feet(pg)
    # ...and Continue from the section before takes the start away
    _format(pg, "A", how="on")
    assert _feet(pg) == ["i", "ii", "C", "D"], _feet(pg)
    _go(pg, 0)
    _format(pg, "i", start=7)
    assert _feet(pg) == ["vii", "viii", "I", "J"], _feet(pg)


def test_contents_and_page_references_say_the_pages_number(page):
    pg, _, _ = page
    _thesis(pg)
    _go(pg, 2)
    _caret_at(pg, 1, 9)
    pg.keyboard.type(" here")
    _format(pg, "1", start=1)
    _go(pg, 0)
    _format(pg, "i")
    # a heading on the second page of the front matter
    _caret_at(pg, 1, 0)
    _tab(pg, "home")
    pg.evaluate("document.querySelector('.lb-st[data-st=h2]').click()")
    time.sleep(0.5)
    _caret_at(pg, 0, 0)
    _tab(pg, "lbrefs")
    pg.evaluate("document.getElementById('lb-toc').click()")
    time.sleep(1.5)
    toc = pg.evaluate("[...document.querySelectorAll('.lb-body.lb-live .lb-tx "
                      "p[data-st^=toc]')].map(p=>p.textContent)")
    assert toc == ["Contents", "Second page of the front matterii",
                   "Chapter one1"], toc
    shot(pg, "t1103-contents")
    # a label on the chapter, and the page it is on, from the preface
    _go(pg, 2)
    _caret_at(pg, 0, 11)
    pg.keyboard.type("\\label{sec:one}")
    time.sleep(0.8)
    _go(pg, 0)
    n = pg.evaluate("document.querySelectorAll('.lb-body.lb-live .lb-tx p').length")
    _caret_at(pg, n - 1, 0)
    pg.keyboard.press("End")
    pg.keyboard.type(" see \\cpageref{sec:one}")
    time.sleep(1.2)
    assert pg.evaluate("[...document.querySelectorAll('.lb-body.lb-live .lb-ref')]"
                       ".map(e=>e.dataset.show)") == ["page 1"]
    _go(pg, 2)
    _format(pg, "a", start=2)
    _go(pg, 0)
    assert pg.evaluate("[...document.querySelectorAll('.lb-body.lb-live .lb-ref')]"
                       ".map(e=>e.dataset.show)") == ["page b"]


def test_a_section_split_goes_on_in_its_format(page):
    pg, _, _ = page
    _thesis(pg)
    _go(pg, 0)
    _format(pg, "i")
    assert _feet(pg) == ["i", "ii", "3", "4"], _feet(pg)
    _caret_at(pg, 1, 0)
    _tab(pg, "lblayout")
    pg.evaluate("document.getElementById('lb-secbreak').click()")
    time.sleep(1.6)
    feet = _feet(pg)
    assert feet[:2] == ["i", "ii"] and len(feet) == 4, feet
    ids = _deck(pg, "p.slides.map(s=>s.sec)")
    assert len(set(ids)) == 3
    assert _deck(pg, "p.lbpn") == {ids[0]: {"f": "i"}, ids[1]: {"f": "i"}}
    # one step of Ctrl+Z, the page that came and the page that went with it
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    pg.keyboard.press("Control+z")
    time.sleep(1.2)
    assert len(set(_deck(pg, "p.slides.map(s=>s.sec)"))) == 2
    assert list(_deck(pg, "p.lbpn").values()) == [{"f": "i"}]


def test_word_out_and_back_and_the_page_on_its_own(page, tmp_path):
    pg, ctx, _ = page
    _thesis(pg)
    _format(pg, "1", start=1)
    _go(pg, 0)
    _format(pg, "i")
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = tmp_path / "numbers.html"
    dst.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    time.sleep(2)
    assert p2.evaluate("[...document.querySelectorAll('.print-page .slide-foot')]"
                       ".map(e=>e.textContent)") == ["i", "ii", "1", "2"]
    p2.close()
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    data = open(dl.value.path(), "rb").read()
    path = Path(SHOTS or tmp_path) / "numbers.docx"
    path.write_bytes(data)
    doc = zipfile.ZipFile(path).read("word/document.xml").decode()
    sects = re.findall(r"<w:sectPr>.*?</w:sectPr>", doc)
    assert len(sects) == 2
    assert '<w:pgNumType w:fmt="lowerRoman"/>' in sects[0]
    assert '<w:pgNumType w:start="1"/>' in sects[1]
    assert all(s.index("<w:pgMar") < s.index("<w:pgNumType") for s in sects)
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(data).decode())
    pg.wait_for_function("SemApp.deckPres().name==='roundtrip'", timeout=20000)
    time.sleep(3)
    ids = _deck(pg, "p.slides.map(s=>s.sec)")
    assert _deck(pg, "p.lbpn") == {ids[0]: {"f": "i"}, ids[-1]: {"s": 1}}
    assert _feet(pg) == ["i", "ii", "1", "2"], _feet(pg)
