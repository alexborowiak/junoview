"""A logbook's lines are as tall in Word as they are in the editor.

A line spacing of 1.3 must be written to Word as 1.3 of the font size, not
1.3 of Word's single line (the font's own height: 1.22 of the size for
Calibri, 1.3 for IBM Plex Sans). Driven in a real browser in four fonts: the
written file gives each line the height it has on the page (every style's and
each paragraph's own), reading it back restores each paragraph's number, and
a file made by Word with its menu's own numbers keeps them.

With ``JUNOVIEW_DOCX_DIR`` set, the Word files are left there with each
line's pitch, for measuring in Word.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json
import os
import re
import zipfile
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_letters_in_a_browser import _import
from test_logbook_page_ends_in_a_browser import _open

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

W = "plain words that run on to a second line and then a third of the page " * 4
LHS = [0, 1, 1.08, 1.15, 1.3, 1.5, 2, 2.5, 0.9, 1.63]
#: Word's single line of each, of the size (Word 16, measured)
SINGLE = {"calibri": 1.2207, "georgia": 1.1362, "times": 1.1499, "": 1.3}
HTML = ('<p data-st="title">The title</p><p data-st="h1">Heading one, which is '
        + "long enough to run on to a second line of the page" * 2 + "</p>"
        '<p data-st="h2">Heading two, ' + "which is long enough to run on " * 3
        + "</p>" + "".join(
            f'<p{f" data-lh={chr(34)}{v}{chr(34)}" if v else ""}>{W}</p>'
            for v in LHS)
        + '<p data-st="pre">x = 1</p><p data-st="pre">y = 2</p>'
        + '<p data-st="h1" data-lh="1.5">Wide heading ' + "that runs on " * 12
        + "</p>")

# each paragraph's line pitch here, in points: its lines' tops apart
PITCH = """() => [...document.querySelectorAll('.lb-body.lb-live .lb-tx>p')]
  .map(p=>{const cs=getComputedStyle(p);const c=document.querySelector(
  '.lb-body.lb-live')._lb;return [p.getAttribute('data-st')||'',
  +(p.getAttribute('data-lh')||0),
  +(parseFloat(cs.lineHeight)/parseFloat(cs.fontSize)).toFixed(4)];})"""


@pytest.mark.parametrize("font", list(SINGLE))
def test_the_lines_are_as_tall_and_come_back(page, tmp_path, font):
    pg, _, _ = page
    _open(pg, tmp_path, HTML)
    if font:
        pg.evaluate("""f => {SemApp.deckPres().slides.forEach(s=>s.annots.forEach(
          a=>{if(a.flow) a.font=f;}));}""", font)
        # drawn again: to the end and back to the start of the text
        pg.evaluate("SemApp.deckGo(1);SemApp.deckGo(0)")
        pg.wait_for_timeout(900)
    here = pg.evaluate(PITCH)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    data = Path(dl.value.path()).read_bytes()
    z = zipfile.ZipFile(dl.value.path())
    doc = z.read("word/document.xml").decode()
    sty = z.read("word/styles.xml").decode()
    one = SINGLE[font]

    def style(sid):
        m = re.search(rf'w:styleId="{sid}">.*?</w:style>', sty, re.S)
        return int(re.search(r'w:line="(\d+)"', m[0])[1])

    body = int(re.search(r'<w:pPrDefault>.*?w:line="(\d+)"', sty)[1])
    # a line's height, of the size, in Word: what is written, of the font's
    assert abs(body / 240 * one - 1.3) < 0.003
    for sid, lh in (("Title", 1.15), ("Heading1", 1.2), ("Heading2", 1.25),
                    ("Heading3", 1.3), ("Subtitle", 1.25)):
        assert abs(style(sid) / 240 * one - lh) < 0.003, (sid, style(sid))
    assert abs(style("CodeBlock") / 240 * 1.1709 - 1.45) < 0.003
    assert abs(style("FootnoteText") / 240 * one - 1.3) < 0.003
    ps = re.findall(r"<w:p>(.*?)</w:p>", doc, re.S)
    lines = [re.search(r'w:line="(\d+)"', p.split("<w:r>")[0]) for p in ps]
    own = [int(m[1]) if m else 0 for m in lines]
    assert len(own) == len(here)
    for (st, lh, at), n in zip(here, own, strict=True):
        if not lh:
            assert n == 0
            continue
        assert abs(at - lh * 1.2) < 0.02                # as it is here
        assert abs(n / 240 * one - lh * 1.2) < 0.006, (st, lh, n)
    if os.environ.get("JUNOVIEW_DOCX_DIR"):
        out = Path(os.environ["JUNOVIEW_DOCX_DIR"])
        (out / f"lines-{font or 'plex'}.docx").write_bytes(data)
        (out / f"lines-{font or 'plex'}.json").write_text(json.dumps(here))
    # read back: each has the number it had
    _import(pg, data)
    back = pg.evaluate(PITCH)
    assert [[a, b] for a, b, _ in back] == [[a, b] for a, b, _ in here]


def test_word_s_own_numbers_are_kept(page, tmp_path):
    """A file made in Word: single, 1.15, 1.5 and double are those here (its
    menu's numbers), its own default said again is no spacing, and another
    multiple is the same height here."""
    pg, _, _ = page
    _open(pg, tmp_path, "<p>Words</p>" * 6)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    z = zipfile.ZipFile(dl.value.path())
    parts = {n: z.read(n) for n in z.namelist()}
    body = "".join(
        f'<w:p><w:pPr><w:spacing w:line="{n}" w:lineRule="auto"/></w:pPr><w:r>'
        f"<w:t>{n}</w:t></w:r></w:p>" for n in (240, 276, 360, 480, 259, 324))
    doc = parts["word/document.xml"].decode()
    parts["word/document.xml"] = re.sub(
        r"<w:body>.*?<w:sectPr>", lambda m: "<w:body>" + body + "<w:sectPr>",
        doc, flags=re.S).encode()
    # Word's way of saying Calibri: by the theme
    parts["word/styles.xml"] = re.sub(
        r"<w:rFonts [^>]*/>",
        '<w:rFonts w:asciiTheme="minorHAnsi" w:hAnsiTheme="minorHAnsi"/>',
        parts["word/styles.xml"].decode(), count=1).encode()
    parts["word/theme/theme1.xml"] = (
        b'<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        b'<a:themeElements><a:fontScheme name="x"><a:majorFont><a:latin '
        b'typeface="Cambria"/></a:majorFont><a:minorFont><a:latin typeface='
        b'"Calibri"/></a:minorFont></a:fontScheme></a:themeElements></a:theme>'
    )
    path = tmp_path / "word.docx"
    with zipfile.ZipFile(path, "w") as o:
        for n, b in parts.items():
            o.writestr(n, b)
    _import(pg, path.read_bytes())
    back = [b for _, b, _ in pg.evaluate(PITCH)]
    # 324 / 240 of Calibri's 1.2207 is 1.37 of 1.2
    assert back == [1, 1.15, 1.5, 2, 0, 1.37], back
