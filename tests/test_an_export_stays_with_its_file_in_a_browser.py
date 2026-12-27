# ruff: noqa: F811
"""An export is of the file it was asked for, in a browser.

An export gathers pictures, runs code and draws page after page, and
another file can be opened meanwhile. What is saved is still the first
one: its pages, its name, and the presentation kept inside a web page.
A box whose fill was never chosen keeps the soft ground and the hairline
it is drawn with, in PowerPoint too.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from pathlib import Path

from helpers_films import film
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_exports_have_the_words_being_typed_in_a_browser import (  # noqa: F401
    _sent,
    pg,
)


def _open(pg, name):
    pg.evaluate("n=>SemApp.deckChoose(n)", name)
    pg.wait_for_selector(".annot-layer .an-text")
    pg.wait_for_timeout(700)


def _left(pg, name, to, start):
    """`start` run in `name`, and `to` opened before it has gone on."""
    _open(pg, name)
    got = pg.evaluate("""([js,to])=>{window.__job=(0,eval)(js);
      SemApp.deckChoose(to);return SemApp.deckPres().name;}""", [start, to])
    assert got == to


def _press(door):
    return f"document.getElementById('{door}').click()"


def test_powerpoint_and_word(pg):
    _left(pg, "talk", "lb", _press("mi-pptx"))
    z = _sent(pg, 1)
    assert "Box" in z.read("ppt/slides/slide1.xml").decode()
    assert "<dc:title>talk<" in z.read("docProps/core.xml").decode()
    _left(pg, "lb", "talk", _press("mi-docx"))
    z = _sent(pg, 2)
    assert "Page" in z.read("word/document.xml").decode()
    assert "<dc:title>lb<" in z.read("docProps/core.xml").decode()


def test_an_animated_drawing_keeps_its_files_colours(pg):
    """Its GIF is made late, in the page's colour and the words' own."""
    _open(pg, "talk")
    pg.evaluate("a=>{SemApp.deckPres().slides[0].annots.push(a);}",
                film("function draw(t) { view(-5, 5, -3, 3);"
                     " circle(4 * t, 0, 1); }", dur=1))
    pg.evaluate(_press("mi-pptx"))
    _left(pg, "talk", "lb", _press("mi-pptx"))
    gifs = [[z.read(n) for n in z.namelist() if n.endswith(".gif")]
            for z in (_sent(pg, 1), _sent(pg, 2))]
    assert len(gifs[0]) == 1 and gifs[0] == gifs[1]


def test_a_plain_boxs_ground_goes_to_powerpoint(pg):
    _open(pg, "talk")
    look = pg.evaluate("""()=>{const c=getComputedStyle(
      document.querySelector('.annot-layer .an-text'));
      return [c.backgroundColor,c.borderTopWidth];}""")
    assert "0.85" in look[0] and look[1] == "1px"
    pg.evaluate(_press("mi-pptx"))
    box = _sent(pg, 1).read("ppt/slides/slide1.xml").decode()
    assert ('<a:solidFill><a:srgbClr val="0E1926"><a:alpha val="85000"/>'
            in box.split("<p:spPr>")[1])
    assert '<a:ln w="9525"><a:solidFill><a:srgbClr val="FFFFFF">' in box


def test_a_web_page_and_the_file_inside_it(pg):
    _open(pg, "talk")
    with pg.expect_download() as dl:
        _left(pg, "talk", "lb", _press("mi-html"))
    assert dl.value.suggested_filename == "talk.html"
    page = Path(dl.value.path()).read_text(encoding="utf-8")
    assert "<title>talk</title>" in page
    inside = page.split("</script>")[-2]
    assert '"Box"' in inside and '"Page"' not in inside


def test_a_pdf_file_and_a_picture(pg):
    _left(pg, "talk", "lb", "SemDeckPdfFile({})")
    assert pg.evaluate("window.__job.then(r=>r&&r.name)") == "talk.pdf"
    _open(pg, "talk")
    pg.evaluate(_press("mi-pic"))
    pg.wait_for_selector("#pic-ok")
    with pg.expect_download() as dl:
        pg.evaluate("()=>{document.getElementById('pic-ok').click();"
                    "SemApp.deckChoose('lb');}")
    assert dl.value.suggested_filename == "talk slide 1.png"
