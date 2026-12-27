"""What a Word file says in its fonts, fields and styles, in a browser.

A font on some words is written and read; the file's own font, size, line
spacing and the room after a paragraph are the logbook's running text's; what
another style says is its paragraphs' own; and a link made with a field is a
link, a field inside another's result and all.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import io
import os
import zipfile

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_letters_in_a_browser import _import
from test_logbook_page_ends_in_a_browser import BODY as FLOW
from test_logbook_page_ends_in_a_browser import _open

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
STYLES = f"""<?xml version="1.0"?><w:styles {W}>
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Times New Roman"
 w:hAnsi="Times New Roman"/><w:sz w:val="20"/></w:rPr></w:rPrDefault>
<w:pPrDefault/></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name
 w:val="Normal"/><w:pPr><w:spacing w:after="120" w:line="300"
 w:lineRule="auto"/></w:pPr><w:rPr><w:rFonts w:ascii="Georgia"
 w:hAnsi="Georgia"/><w:sz w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Wide"><w:name w:val="Wide"/>
<w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="200" w:line="480"
 w:lineRule="auto"/></w:pPr><w:rPr><w:rFonts w:ascii="Verdana"
 w:hAnsi="Verdana"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name
 w:val="heading 1"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing
 w:line="600" w:lineRule="auto"/></w:pPr><w:rPr><w:rFonts w:ascii="Verdana"
 w:hAnsi="Verdana"/></w:rPr></w:style>
<w:style w:type="character" w:styleId="Code"><w:name w:val="Inline"/>
<w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/></w:rPr></w:style>
</w:styles>"""


def _run(words, font="", style=""):
    pr = (f'<w:rStyle w:val="{style}"/>' if style else "") + (
        f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}"/>' if font else "")
    return (f"<w:r>{f'<w:rPr>{pr}</w:rPr>' if pr else ''}"
            f'<w:t xml:space="preserve">{words}</w:t></w:r>')


def _fld(kind):
    return f'<w:r><w:rPr><w:b/></w:rPr><w:fldChar w:fldCharType="{kind}"/></w:r>'


def _code(words):
    return f'<w:r><w:instrText xml:space="preserve"> {words} </w:instrText></w:r>'


def _p(inner, style=""):
    pr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    return f"<w:p>{pr}{inner}</w:p>"


BODY = "".join([
    _p(_run("Results"), "Heading1"),
    _p(_run("Plain, ") + _run("in Verdana", "Verdana") + _run(", in ")
       + _run("code", style="Code") + _run(", ") + _run("ab", "Symbol")
       + _run(" and ") + _run("Georgia again", "Georgia")),
    _p(_run("A wide paragraph"), "Wide"),
    _p(_run("Read ") + _fld("begin")
       + _code('HYPERLINK "https://example.org/a?b=1&amp;c=2"')
       + _fld("separate") + _run("the paper") + _fld("end") + _run(" first.")),
    _p(_fld("begin") + _code('HYPERLINK \\l "here"') + _fld("separate")
       + _run("Methods ") + _fld("begin") + _code("PAGEREF here") + _fld("separate")
       + _run("4") + _fld("end") + _fld("end") + _run(" after")),
    _p('<w:bookmarkStart w:id="1" w:name="here"/>' + _run("The place")
       + '<w:bookmarkEnd w:id="1"/>'),
    _p('<w:fldSimple w:instr=" HYPERLINK &quot;https://example.org/s&quot; ">'
       + _run("simple") + "</w:fldSimple>" + _run(" then words")),
])


def _docx(body=BODY, styles=STYLES):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("word/document.xml",
                   f'<?xml version="1.0"?><w:document {W}><w:body>{body}'
                   '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr>'
                   "</w:body></w:document>")
        z.writestr("word/styles.xml", styles)
    return b.getvalue()


BOX = """() => {const a=SemApp.deckPres().slides[0].annots[0];
  return [a.font||'',a.size||1.31,a.lh||1.3,a.paft||0]}"""
HTML = "SemApp.deckPres().flow.html"
PARAS = """() => [...document.querySelectorAll('.lb-live .lb-tx>p')].map(p=>({
  t:p.textContent,h:p.innerHTML,lh:p.getAttribute('data-lh'),
  sb:p.getAttribute('data-sb'),st:p.getAttribute('data-st')||'',
  px:parseFloat(getComputedStyle(p).fontSize)}))"""


def test_the_files_own_font_size_and_spacing(page):
    pg, _, errors = page
    _import(pg, _docx())
    font, size, lh, paft = pg.evaluate(BOX)
    assert font == "georgia"                        # Normal's, not the file's
    assert abs(size - 12 / 841.9 * 100) < 0.01      # 12 pt of an A4 page
    assert abs(lh - 300 / 240 * 1.1362) < 0.01      # 1.25 of Georgia's line
    assert abs(paft - 6 / 12) < 0.01
    ps = {p["t"]: p for p in pg.evaluate(PARAS)}
    # another style's, where that is not the ordinary paragraph's
    wide = ps["A wide paragraph"]
    assert wide["lh"] and abs(float(wide["lh"]) - 2) < 0.1
    # (Word has the larger of 6 pt after and 10 before; a page adds them up)
    assert float(wide["sb"]) == 4 and 'data-font="verdana"' in wide["h"]
    # a heading wears the logbook's own
    head = ps["Results"]
    assert head["st"] == "h1" and not head["lh"] and "data-font" not in head["h"]
    assert not ps["The place"]["lh"] and not ps["The place"]["sb"]
    assert not errors, errors


def test_fonts_on_words_there_and_back(page, tmp_path):
    pg, _, errors = page
    _import(pg, _docx())
    p = next(x for x in pg.evaluate(PARAS) if x["t"].startswith("Plain"))
    got = pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-live .lb-tx [data-font]')].map(s=>[s.dataset.font,s.textContent,
      getComputedStyle(s).fontFamily.split(',')[0].replace(/"/g,'')])""")
    words = {t: (f, css) for f, t, css in got}
    assert words["in Verdana"] == ("verdana", "Verdana")
    assert words["code"][0] == "Consolas"
    assert "ab" not in words and "Georgia again" not in words, p["h"]
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    f = tmp_path / "out.docx"
    dl.value.save_as(str(f))
    z = zipfile.ZipFile(f)
    xml = z.read("word/document.xml").decode("utf-8")
    run = xml[:xml.index("in Verdana")].rindex("<w:r>")
    assert 'w:ascii="Verdana"' in xml[run:xml.index("in Verdana")]
    sty = z.read("word/styles.xml").decode("utf-8")
    assert 'w:ascii="Georgia"' in sty and '<w:sz w:val="24"/>' in sty
    was = pg.evaluate(BOX)
    _import(pg, f.read_bytes())
    again = pg.evaluate(BOX)
    assert again[0] == was[0] and all(
        abs(a - b) < 0.02 for a, b in zip(again[1:], was[1:], strict=True))
    assert not errors, errors


def test_a_link_made_with_a_field(page):
    pg, _, errors = page
    _import(pg, _docx())
    html = pg.evaluate(HTML)
    links = pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-live .lb-tx a')].map(a=>[a.textContent,a.getAttribute('href')||'',
      a.getAttribute('data-to')||''])""")
    by = {t: (h, to) for t, h, to in links}
    assert by["the paper"][0] == "https://example.org/a?b=1&c=2", html
    assert by["simple"][0] == "https://example.org/s"
    # a place in the file, with a page number's own field inside its words
    assert by["Methods 4"][1], html
    ps = [p["t"] for p in pg.evaluate(PARAS)]
    assert "Read the paper first." in ps and "Methods 4 after" in ps
    assert "HYPERLINK" not in html and "PAGEREF" not in html
    assert not errors, errors


@pytest.mark.parametrize("own", [{"lh": 1.3, "paft": 0.55}, {}],
                         ids=["as one starts", "with no spacing of its own"])
def test_a_logbook_comes_back_as_it_was(page, tmp_path, own):
    """one made here, in the fonts, sizes and spacing it starts with"""
    pg, _, errors = page
    _open(pg, tmp_path, "<p>Words in the text.</p><p data-st=\"h1\">Heading</p>"
          "<p>More of the words.</p>", extra={"slides": [
              {"layout": "blank", "panes": [], "annots": [{**FLOW, **own}]}]})
    was = pg.evaluate(BOX)
    assert was[3] == own.get("paft", 0)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    f = tmp_path / "own.docx"
    dl.value.save_as(str(f))
    _import(pg, f.read_bytes())
    assert pg.evaluate(BOX) == was
    assert all(not p["lh"] and "data-font" not in p["h"]
               for p in pg.evaluate(PARAS))
    assert not errors, errors
