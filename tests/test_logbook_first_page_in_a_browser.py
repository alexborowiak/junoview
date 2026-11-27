"""A logbook's first page has its own header and footer, and a Word file's
sections are read by Word's rules.

Driven in a real browser:

* Different first page, ticked on the first page, opens the first-page
  header, which only that page wears; each press is one Ctrl+Z step, and
  turning it off keeps the text;
* the first-page header goes out to Word and comes back (a footer with no
  first-page version keeps its ordinary one in Word, whose switch covers
  both), and the standalone page has it;
* a file made by Word has its first-page header read, and a continuous
  section takes its type from the section after it. Opening a file while a
  logbook is on screen must not replace the file's first section with that
  logbook's text.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os
import re
import time
import zipfile
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_letters_in_a_browser import _import
from test_logbook_odd_and_even_headers_in_a_browser import _bar, _open, _pages, _wears
from test_logbook_page_numbers_in_a_browser import _go, _menu, shot
from test_logbook_word_features_in_a_browser import _deck

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _tick(pg):
    """Different first page, in the bar."""
    r = pg.evaluate("""() => {const r=[...document.querySelectorAll(
      '.lb-hf-bar .lb-hf-first')].find(e=>e.textContent.trim()===
      'Different first page').querySelector('input').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(r[0], r[1])
    time.sleep(0.8)


def _type(pg, words):
    pg.keyboard.press("Control+a")
    pg.keyboard.type(words, delay=0)


def _close(pg):
    pg.keyboard.press("Escape")
    time.sleep(0.6)


def _docx(pg):
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    return Path(dl.value.path()).read_bytes(), zipfile.ZipFile(dl.value.path())


def test_the_first_page_has_its_own(page):
    pg, _, _ = page
    _pages(pg, 3)
    _open(pg)
    assert _bar(pg) == "Header"
    _type(pg, "Cruise report")
    # ticked on the first page: what was typed is kept, and the first page's
    # (empty, as Word's begins) is the one that is open
    _tick(pg)
    assert _bar(pg) == "First page header"
    assert pg.evaluate("document.querySelector('.lb-hf-ed').textContent") == ""
    shot(pg, "t1117-first")
    assert _deck(pg, "p.head") == {"text": "Cruise report", "size": 1.15,
                                   "skipFirst": 1}
    assert pg.evaluate("[...document.querySelectorAll('.lb-hf-bar .lb-hf-first "
                       "input')].map(e=>e.checked)") == [True, False]
    _close(pg)
    # closed with no words: the first page wears none, the others the header
    assert _wears(pg, ".slide-head") == [
        None, ("Cruise report", "l"), ("Cruise report", "l")]
    _go(pg, 0)
    _open(pg)
    assert _bar(pg) == "First page header"
    _type(pg, "Draft 2")
    pg.evaluate("[...document.querySelectorAll('.lb-hf-bar .lb-hf-al')]"
                ".find(b=>b.dataset.al==='right').click()")
    _close(pg)
    assert _wears(pg, ".slide-head") == [
        ("Draft 2", "r"), ("Cruise report", "l"), ("Cruise report", "l")]
    assert _deck(pg, "p.head.first") == {"text": "Draft 2", "align": "right"}
    # on another page the header is the ordinary one
    _go(pg, 1)
    _open(pg)
    assert _bar(pg) == "Header"
    assert pg.evaluate("document.querySelector('.lb-hf-ed').textContent"
                       ) == "Cruise report"
    # unticked: one for every page, and the first page's words are kept
    _tick(pg)
    _close(pg)
    assert [w[0] for w in _wears(pg, ".slide-head")] == ["Cruise report"] * 3
    assert _deck(pg, "p.head.first.text") == "Draft 2"
    pg.keyboard.press("Control+z")
    time.sleep(0.9)
    assert [w[0] for w in _wears(pg, ".slide-head")] == [
        "Draft 2", "Cruise report", "Cruise report"]
    pg.keyboard.press("Control+z")                 # its words
    time.sleep(0.9)
    assert _wears(pg, ".slide-head")[0] is None
    # the tick, and the words typed before it
    pg.keyboard.press("Control+z")
    time.sleep(0.9)
    assert _wears(pg, ".slide-head") == [None] * 3
    for _ in range(2):
        pg.keyboard.press("Control+y")
        time.sleep(0.9)
    assert _wears(pg, ".slide-head")[0] == ("Draft 2", "r")
    # with even pages of their own, the first page is still its own
    _go(pg, 1)
    _open(pg)
    r = pg.evaluate("""() => {const r=document.querySelector(
      '.lb-hf-bar .lb-hf-eo input').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(r[0], r[1])
    time.sleep(0.8)
    assert _bar(pg) == "Even page header"
    _close(pg)
    assert [w[0] for w in _wears(pg, ".slide-head")] == [
        "Draft 2", "Cruise report", "Cruise report"]
    _go(pg, 0)
    _open(pg)
    assert _bar(pg) == "First page header"
    _close(pg)


def test_out_to_word_and_back_and_the_page_on_its_own(page, tmp_path):
    pg, ctx, _ = page
    _pages(pg, 3)
    _menu(pg, "Bottom of page, centre")       # a footer on every page
    _open(pg)
    _type(pg, "Running words")
    _tick(pg)
    _type(pg, "First words")
    _close(pg)
    want = [("First words", "l"), ("Running words", "l"), ("Running words", "l")]
    assert _wears(pg, ".slide-head") == want
    was = _deck(pg, "[p.head,p.foot]")
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = tmp_path / "first.html"
    dst.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    time.sleep(2)
    assert p2.evaluate("[...document.querySelectorAll('.print-page .slide-head')]"
                       ".map(e=>e.textContent)") == [w[0] for w in want]
    p2.close()
    data, z = _docx(pg)
    if os.environ.get("JUNOVIEW_DOCX_DIR"):
        (Path(os.environ["JUNOVIEW_DOCX_DIR"]) / "first.docx").write_bytes(data)
    doc = z.read("word/document.xml").decode()
    assert doc.count("<w:titlePg/>") == 1
    for k in ("header", "footer"):
        assert doc.count(f'{k}Reference w:type="first"') == 1
    assert "First words" in z.read("word/header3.xml").decode()
    # the page number is on the first page too, where Word's switch is for both
    assert "PAGE" in z.read("word/footer3.xml").decode()
    _import(pg, data)
    time.sleep(1.5)
    got = _deck(pg, "[p.head,p.foot]")
    assert got[0]["first"] == {"text": "First words"}
    assert got[0]["skipFirst"] == 1 and got[0]["text"] == "Running words"
    assert got[1]["text"] == was[1]["text"] and "skipFirst" not in got[1]
    assert _wears(pg, ".slide-head") == want
    assert [w[0] for w in _wears(pg, ".slide-foot")] == ["1", "2", "3"]


W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def test_a_file_made_in_word(page, tmp_path):
    """Two columns in the middle of a page: three sections, the second and
    the third saying they are continuous. One section here, whose first
    page's header is the first section's; and a fourth on a new page."""
    pg, _, _ = page
    _pages(pg, 1)
    _, z = _docx(pg)
    parts = {n: z.read(n) for n in z.namelist()}

    def sect(ty, extra=""):
        return ("<w:sectPr>" + extra + (f'<w:type w:val="{ty}"/>' if ty else "")
                + '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" '
                'w:right="1440" w:bottom="1440" w:left="1440" w:header="708" '
                'w:footer="708" w:gutter="0"/>')

    def para(words, s=""):
        return ("<w:p><w:pPr>" + s + "</w:pPr><w:r><w:t>" + words
                + "</w:t></w:r></w:p>")

    ref = ('<w:headerReference w:type="first" r:id="rIdHF"/>'
           '<w:headerReference w:type="default" r:id="rIdH"/>')
    body = (para("One")
            + para("Last of the first", sect("", ref)
                   + '<w:pgNumType w:fmt="lowerRoman"/><w:titlePg/></w:sectPr>')
            + para("Columns", sect("continuous")
                   + '<w:cols w:num="2"/></w:sectPr>')
            + para("After the columns", sect("continuous") + "</w:sectPr>")
            + para("A new page") + sect("nextPage") + "</w:sectPr>")
    doc = parts["word/document.xml"].decode()
    parts["word/document.xml"] = re.sub(
        r"<w:body>.*</w:body>", lambda m: "<w:body>" + body + "</w:body>",
        doc, flags=re.S).encode()
    for n, words in (("header1", "Running"), ("header3", "On page one")):
        parts[f"word/{n}.xml"] = (
            f'<w:hdr {W}><w:p><w:pPr><w:jc w:val="right"/></w:pPr><w:r><w:t>'
            f"{words}</w:t></w:r></w:p></w:hdr>").encode()
    path = tmp_path / "word.docx"
    with zipfile.ZipFile(path, "w") as o:
        for n, b in parts.items():
            o.writestr(n, b)
    _import(pg, path.read_bytes())
    time.sleep(1)
    # one section for the three on one page, and one on a page of its own
    # (its own words: the logbook on screen before it wrote its into them)
    assert _deck(pg, "p.slides.map(s=>(s.sec?p.flows[s.sec]:p.flow).text)") == [
        "One\nLast of the first\nColumns\nAfter the columns", "A new page"]
    assert _deck(pg, "p.head") == {
        "text": "Running", "size": 1.15, "align": "right", "skipFirst": 1,
        "first": {"text": "On page one", "align": "right"}}
    # the page's numbers are those of the section it starts with
    assert list(_deck(pg, "p.lbpn||{}").values())[0] == {"f": "i"}
    assert _wears(pg, ".slide-head") == [("On page one", "r"), ("Running", "r")]
