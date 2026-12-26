"""Writing and reviewing in a logbook, in a real browser: lists pasted from
Word, a superscript typed at the caret, the End key, Contents pressed again,
Find & replace after typing, the reference list following its sources, the
zoom across an undone page size, and a Word file read back.

Opt-in like the other browser suites: JUNOVIEW_BROWSER_TESTS=1.
"""

from __future__ import annotations

import io
import os
import re
import time
import zipfile

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_line_numbers_in_a_browser import _open
from test_logbook_word_features_in_a_browser import _deck, _new_logbook
from test_word_fonts_links_and_styles_in_a_browser import _import

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PARAS = """() => [...document.querySelectorAll('.lb-live .lb-tx > *')]
  .map(p => p.textContent.replace(/\\u200b/g, ''))"""
LISTS = """() => [...document.querySelectorAll('.lb-live .lb-tx > *')]
  .map(p => [p.dataset.list || '', p.dataset.lvl || '0', p.textContent])"""
PASTE = """h => {const d = new DataTransfer();
  d.setData('text/html', h); d.setData('text/plain', 'x');
  const n = getSelection().anchorNode;
  (n.nodeType === 1 ? n : n.parentElement).dispatchEvent(
    new ClipboardEvent('paste',
      {bubbles: true, cancelable: true, clipboardData: d}));}"""
BIB = """@article{smith2020, author={Smith, Jane and Lee, Bo},
  title={River levels}, journal={J. Hydrol.}, year={2020}, volume={12}}
@book{brown2018, author={Brown, Al}, title={Gauging}, publisher={Water},
  year={2018}}"""


def _press(pg, id_, wait=0.6):
    pg.evaluate("i => document.getElementById(i).click()", id_)
    time.sleep(wait)


def _type(pg, *lines):
    for k, line in enumerate(lines):
        if k:
            pg.keyboard.press("Enter")
        pg.keyboard.type(line, delay=0)
    time.sleep(0.4)


def _click_in(pg, k):
    """The caret at the end of paragraph k."""
    x, y = pg.evaluate("""k => {const p = document
      .querySelectorAll('.lb-live .lb-tx > *')[k];
      p.scrollIntoView({block: 'center'});
      const r = p.getBoundingClientRect();
      return [r.left + 5, r.top + r.height / 2];}""", k)
    pg.mouse.click(x, y)
    time.sleep(0.2)
    pg.keyboard.press("End")


def _word_item(mark, level, words):
    return (f'<p class=MsoListParagraph style="mso-list:l0 level{level} lfo1">'
            '<![if !supportLists]><span style="mso-list:Ignore">'
            f'{mark}<span>&nbsp;&nbsp; </span></span><![endif]>{words}</p>')


def test_a_list_pasted_from_word_is_a_list(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    _type(pg, "Start", "")
    pg.evaluate(PASTE, "<p class=MsoNormal>Plain</p>"
                + _word_item("&middot;", 1, "one") + _word_item("o", 2, "two")
                + _word_item("1.", 1, "three") + _word_item("a)", 2, "four"))
    time.sleep(0.6)
    assert pg.evaluate(LISTS) == [
        ["", "0", "Start"], ["", "0", "Plain"], ["bullet", "0", "one"],
        ["circle", "1", "two"], ["number", "0", "three"],
        ["alpha", "1", "four"]]


def test_a_superscript_pressed_at_the_caret_is_for_what_is_typed_next(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    _type(pg, "x")
    _press(pg, "fmt-sup", 0.3)
    assert pg.get_attribute("#fmt-sup", "aria-pressed") == "true"
    _type(pg, "2")
    _press(pg, "fmt-sup", 0.3)
    _type(pg, " done")
    time.sleep(1.2)
    html = _deck(pg, "p.flow.html")
    assert re.search(r"x<sup[^>]*>2</sup> done", html), html


def test_end_stays_on_its_line_and_the_next_key_is_never_pulled_back(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    _type(pg, "First words", "Second")
    _click_in(pg, 0)
    _press(pg, "lb-en")
    _click_in(pg, 0)
    _type(pg, " more")
    got = pg.evaluate(PARAS)
    assert got[0] == "First words more" and got[1] == "Second"
    # End and Enter in the same breath
    pg.keyboard.press("Home")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    _type(pg, "New line")
    got = pg.evaluate(PARAS)
    assert got[:3] == ["First words more", "New line", "Second"]


def test_contents_pressed_again_keeps_what_was_written_in_it(page, tmp_path):
    pg, _ctx, _errors = page
    _open(pg, tmp_path, "Toc", (
        '<p data-st="toch">Contents</p><p data-st="toc1">One\t1</p>'
        '<p>My own words</p><p data-st="toc1">Old\t1</p>'
        '<p data-st="h1">One</p><p>Words of one</p>'
        '<p data-st="h1">Two</p><p>Words of two</p>'))
    _click_in(pg, 5)
    _press(pg, "lb-toc", 1)
    got = pg.evaluate(PARAS)
    assert [g for g in got if g.startswith("Old")] == []
    assert [g for g in got if g in (
        "Contents", "My own words", "One", "Words of one", "Two",
        "Words of two")] == ["Contents", "My own words", "One",
                             "Words of one", "Two", "Words of two"]
    assert any(g.startswith("Two") and g != "Two" for g in got)


def _replace(pg, id_):
    # pressed with the mouse, which takes the keys out of the text first
    pg.click("#" + id_)
    time.sleep(0.6)


def test_replace_finds_the_words_again_after_typing_and_undo(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    _type(pg, "The river rose. The river fell.")
    pg.keyboard.press("Control+h")
    time.sleep(0.5)
    pg.fill("#find-q", "river")
    pg.fill("#find-r", "stream")
    time.sleep(0.3)
    _click_in(pg, 0)
    pg.keyboard.press("Home")
    _type(pg, "Today ")
    _replace(pg, "find-rep")
    assert pg.evaluate(PARAS) == ["Today The stream rose. The river fell."]
    _replace(pg, "find-repall")
    assert pg.evaluate(PARAS) == ["Today The stream rose. The stream fell."]
    _press(pg, "dc-undo", 0.8)
    assert pg.evaluate("document.getElementById('find-count').textContent") \
        == "1 of 1"
    _replace(pg, "find-rep")
    assert pg.evaluate(PARAS) == ["Today The stream rose. The stream fell."]


def _click_words(pg, words):
    """A press on the last thing on screen that says just these words."""
    x, y = pg.evaluate("""w => {const e = [...document.querySelectorAll('*')]
      .filter(n => n.textContent.trim() === w && n.offsetParent).pop();
      const r = e.getBoundingClientRect();
      return [r.left + r.width / 2, r.top + r.height / 2];}""", words)
    pg.mouse.click(x, y)
    time.sleep(0.9)


def _bib_lines(pg):
    return pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-live .lb-tx > p[data-st="bib"]')].map(p => p.textContent)""")


def test_the_reference_list_follows_its_style_and_its_sources(page, tmp_path):
    pg, _ctx, _errors = page
    bib = tmp_path / "refs.bib"
    bib.write_text(BIB, encoding="utf-8")
    _new_logbook(pg)
    # a label in the text too: it is drawn, so opening the text reads the
    # stored words again
    _type(pg, "# Aims", "See \\autoref{sec:aims}, [@smith2020] and "
              "[@brown2018] here.", "End")
    pg.click("#rbn-tab-lbrefs")
    time.sleep(0.4)
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('ref-import').click()")
    fc.value.set_files(str(bib))
    time.sleep(1.2)
    pg.keyboard.press("Escape")
    _click_in(pg, 2)
    _press(pg, "lb-bib", 1)
    lines = _bib_lines(pg)
    assert len(lines) == 2 and lines[0].startswith("1. Smith"), lines
    _click_in(pg, 1)
    pg.focus("#lb-cite-style")
    pg.select_option("#lb-cite-style", "ieee")
    time.sleep(1)
    lines = _bib_lines(pg)
    assert lines[0].startswith("[1] J. Smith"), lines
    assert "[1] J. Smith" in _deck(pg, "p.flow.text")
    _press(pg, "dc-undo", 0.8)
    assert _bib_lines(pg)[0].startswith("1. Smith")
    # a source edited, in the References pane
    _press(pg, "lb-refs-tab", 0.8)
    _click_words(pg, "Smith & Lee 2020")
    _click_words(pg, "Edit")
    pg.evaluate("""() => {const i = [...document.querySelectorAll('input')]
      .find(x => x.offsetParent && x.value === 'River levels');
      i.value = 'River levels in spring';
      i.dispatchEvent(new Event('input', {bubbles: true}));}""")
    _click_words(pg, "Save")
    assert "River levels in spring" in _bib_lines(pg)[0]
    assert "River levels in spring" in _deck(pg, "p.flow.text")
    _press(pg, "dc-undo", 0.8)
    assert "in spring" not in _bib_lines(pg)[0]


CNS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/'
       'main"')


def _wp(words, style="", extra=""):
    pr = f'<w:pStyle w:val="{style}"/>' if style else ""
    return (f"<w:p><w:pPr>{pr}</w:pPr><w:r><w:t>{words}</w:t></w:r>"
            f"{extra}</w:p>")


def _word_file():
    size = '<w:pgSz w:w="11906" w:h="16838"/>'
    wide = ('<w:pgSz w:w="16838" w:h="11906" w:orient="landscape"/>'
            '<w:cols w:num="2"/>')
    note = '<w:r><w:endnoteReference w:id="2"/></w:r>'
    field = ('<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText>'
             ' SEQ Table </w:instrText></w:r><w:r><w:fldChar '
             'w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r>'
             '<w:fldChar w:fldCharType="end"/></w:r><w:r><w:t>: Counts</w:t>'
             "</w:r>")
    lit = ('<w:p><w:r><w:rPr><w:shd w:val="clear" w:fill="F0A848"/></w:rPr>'
           "<w:t>Lit</w:t></w:r></w:p>")
    cell = "<w:tc><w:p><w:r><w:t>a</w:t></w:r></w:p></w:tc>"
    body = (_wp("Noted", extra=note) + lit
            + _wp("Table ", "Caption", field)
            + f"<w:tbl><w:tr>{cell}{cell}</w:tr></w:tbl>"
            + f"<w:p><w:pPr><w:sectPr>{size}</w:sectPr></w:pPr></w:p>"
            + _wp("Wide words"))
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("word/document.xml", f'<?xml version="1.0"?><w:document '
                   f"{CNS}><w:body>{body}<w:sectPr>{wide}</w:sectPr></w:body>"
                   "</w:document>")
        z.writestr("word/styles.xml", f'<?xml version="1.0"?><w:styles {CNS}>'
                   '<w:style w:type="paragraph" w:styleId="Caption"><w:name '
                   'w:val="caption"/></w:style></w:styles>')
        z.writestr("word/endnotes.xml", f'<?xml version="1.0"?><w:endnotes '
                   f'{CNS}><w:endnote w:id="2"><w:p><w:r><w:t>The note</w:t>'
                   "</w:r></w:p></w:endnote></w:endnotes>")
    return b.getvalue()


def test_a_word_files_notes_captions_highlight_and_sections_come_in(page):
    pg, _ctx, _errors = page
    _import(pg, _word_file())
    flows = _deck(pg, "p.flows")
    ids = _deck(pg, "[...new Set(p.slides.map(s => s.sec || ''))]")
    first, second = flows[ids[0]]["html"], flows[ids[1]]["html"]
    assert re.search(r"Noted<sup[^>]*data-en=", first), first
    assert re.search(r'data-hl="1"[^>]*>Lit<', first), first
    assert re.search(r'<p[^>]*data-st="tcap"[^>]*>Counts</p>', first), first
    assert "Wide words" in second
    assert "The note" in second and 'data-st="enh"' in second
    # the second section's own page and its columns
    own = _deck(pg, "p.lbsp")[ids[1]]
    assert _deck(pg, "p.page") in ("a4p", "a4l")
    pages = {i: _deck(pg, f"(p.lbsp[{i!r}] || {{}}).pg || p.page")
             for i in ids}
    assert pages == {ids[0]: "a4p", ids[1]: "a4l"}
    assert own["cols"] == 2


def test_an_undone_page_size_keeps_the_zoom(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    _type(pg, "Words")
    zoom = "document.getElementById('zoom-val').textContent"
    was = pg.evaluate(zoom)
    pg.click("#rbn-tab-lblayout")
    _press(pg, "lb-landscape", 1)
    _press(pg, "dc-undo", 1)
    assert _deck(pg, "p.page") == "a4p"
    assert pg.evaluate(zoom) == was


def test_copied_words_bring_what_their_marks_point_at(page, tmp_path):
    """Into another logbook go the sources, values and notes the words
    name, and one Ctrl+Z takes the sources and values out again."""
    pg, _ctx, _errors = page
    bib = tmp_path / "lib.bib"
    bib.write_text(BIB, encoding="utf-8")
    _new_logbook(pg)
    _type(pg, "Ships [@smith2020] sail")
    pg.click("#rbn-tab-lbrefs")
    time.sleep(0.4)
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('ref-import').click()")
    fc.value.set_files(str(bib))
    time.sleep(1.5)
    pg.keyboard.press("Escape")
    _click_in(pg, 0)
    pg.keyboard.press("End")
    pg.keyboard.press("Control+Alt+f")
    time.sleep(0.6)
    _type(pg, "My foot")
    pg.keyboard.press("Escape")
    _click_in(pg, 0)
    for k in ("End", "Shift+Home", "Control+c"):
        pg.keyboard.press(k)
        time.sleep(0.3)
    _new_logbook(pg)
    assert not _deck(pg, "p.bib || {}")
    pg.keyboard.press("Control+v")
    time.sleep(1)
    assert list(_deck(pg, "p.bib")) == ["smith2020"]
    assert [f["t"] for f in _deck(pg, "p.lbfn").values()] == ["My foot"]
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    assert not _deck(pg, "p.bib || {}")
    pg.keyboard.press("Control+y")
    time.sleep(0.8)
    assert list(_deck(pg, "p.bib")) == ["smith2020"]
    # and from the clipboard's own markup, as another window reads it
    html = pg.evaluate("""() => {
      const d = new DataTransfer(), t = document.querySelector('.lb-live .lb-tx');
      getSelection().selectAllChildren(t);
      t.dispatchEvent(new ClipboardEvent('copy', {clipboardData: d,
        bubbles: true, cancelable: true}));
      return d.getData('text/html');}""")
    need = pg.evaluate("""h => {
      const t = document.createElement('template'); t.innerHTML = h;
      return JSON.parse(t.content.firstChild.dataset.jvNeed);}""", html)
    assert need["bib"]["smith2020"]["year"] == "2020"
    assert list(need["fn"].values()) == ["My foot"]


CMT = "() => [...document.querySelectorAll('.cmt-link')].map(e => e.textContent)"


def _select(pg, k):
    _click_in(pg, k)
    pg.keyboard.press("Home")
    pg.keyboard.press("Shift+End")
    time.sleep(0.2)


def _word_out(pg, tmp_path):
    with pg.expect_download() as dl:
        _press(pg, "mi-docx")
    to = tmp_path / "out.docx"
    dl.value.save_as(str(to))
    return to


def test_a_comment_whose_words_went_says_so_and_reaches_word(page, tmp_path):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    _type(pg, "First words", "Second words")
    _select(pg, 1)
    pg.keyboard.press("Control+Alt+m")
    time.sleep(0.6)
    pg.keyboard.type("Why this?")
    pg.keyboard.press("Control+Enter")
    time.sleep(0.6)
    assert "on \u201cSecond words\u201d" in pg.evaluate(CMT)
    _select(pg, 1)
    pg.keyboard.press("Delete")
    time.sleep(1)
    gone = "on \u201cSecond words\u201d, since removed"
    assert gone in pg.evaluate(CMT)
    out = _word_out(pg, tmp_path)
    with zipfile.ZipFile(out) as z:
        notes = z.read("word/comments.xml").decode()
        assert gone + ": Why this?" in notes
        assert "commentReference" in z.read("word/document.xml").decode()
    _click_in(pg, 0)
    pg.keyboard.press("Control+z")
    time.sleep(1)
    assert "on \u201cSecond words\u201d" in pg.evaluate(CMT)
    _import(pg, out.read_bytes())
    got = _deck(pg, "p.slides[0].comments")
    assert [(c["q"], c["text"]) for c in got] == [("Second words", "Why this?")]


def _history(pg):
    _press(pg, "hm-history", 1.2)
    got = pg.evaluate("document.querySelector('#deck-history .dh-h2t')"
                      ".textContent")
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    return got


def test_history_names_a_turned_page_and_a_new_look(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    _type(pg, "Some words here")
    for name in ("One", "Two"):
        if name == "Two":
            pg.evaluate("""() => [...document.querySelectorAll('button')]
              .find(b => b.textContent.trim() === 'Landscape').click()""")
            time.sleep(0.8)
        _press(pg, "hm-check")
        pg.keyboard.type(name)
        pg.keyboard.press("Enter")
        time.sleep(0.8)
    say = _history(pg)
    assert "1 page size change" in say, say
    assert "moved" not in say and "resized" not in say
    assert "text size" not in say
    _select(pg, 0)
    pg.keyboard.press("Control+b")
    assert "the look of 1 paragraph changed" in _history(pg)


def test_ctrl_home_and_end_after_escape(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    _type(pg, *[f"Line {k}" for k in range(60)])
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    at = "document.getElementById('deck-stage').scrollTop"
    pg.keyboard.press("Control+Home")
    time.sleep(0.6)
    top = pg.evaluate(at)
    assert top < 200
    pg.keyboard.press("Control+End")
    time.sleep(0.6)
    assert pg.evaluate(at) > top + 300
    pg.keyboard.press("Control+Home")
    time.sleep(0.6)
    assert pg.evaluate(at) < 200


def test_a_link_to_a_heading_since_removed_is_asked_for_again(page, tmp_path):
    pg, _ctx, _errors = page
    _open(pg, tmp_path, "Gone", (
        '<p data-st="h1">One</p>'
        '<p><a data-to="h:sec:lost">Linked words</a></p>'))
    _select(pg, 1)
    pg.keyboard.press("Control+k")
    time.sleep(0.6)
    assert "no longer here" in pg.inner_text("#ask-dlg")
    # not the first heading of the list, as if the link went there
    assert pg.evaluate("document.getElementById('ask-r0').value") == "url"
    pg.keyboard.press("Escape")


def test_a_saved_pages_links_can_be_pressed(page, tmp_path):
    pg, ctx, _errors = page
    _open(pg, tmp_path, "Web", (
        '<p><a data-to="h:sec:end">To the end</a></p>'
        '<p><a href="https://example.org/a">Out</a></p>'
        + '<p>Words</p>' * 70
        + '<p data-st="h1" data-lbl="sec:end">The end</p>'))
    with pg.expect_download() as dl:
        _press(pg, "mi-html")
    to = tmp_path / "web.html"
    dl.value.save_as(str(to))
    out = ctx.new_page()
    try:
        out.goto(to.as_uri())
        time.sleep(1.5)
        spot = """w => {const a = [...document.querySelectorAll(w)]
          .find(a => a.textContent === 'To the end'),
          r = a.getBoundingClientRect();
          return [r.left + r.width / 2, r.top + r.height / 2];}"""
        out.mouse.click(*out.evaluate(spot, "#print-root a"))
        time.sleep(0.6)
        assert out.evaluate("scrollY") > 500
        assert out.evaluate("""[...document.querySelectorAll('#print-root a')]
          .find(a => a.textContent === 'Out').target""") == "_blank"
        # and in its show the link turns to the page
        out.evaluate("scrollTo(0, 0)")
        time.sleep(0.4)
        out.evaluate("document.getElementById('jv-present').click()")
        time.sleep(0.8)
        num = "document.querySelector('#jv-show .jv-num').textContent"
        first = out.evaluate(num)
        out.mouse.click(*out.evaluate(spot, "#jv-show a"))
        time.sleep(0.6)
        assert first.startswith("1 /") and not out.evaluate(num) \
            .startswith("1 /")
    finally:
        out.close()


def test_word_contents_lines_without_a_link_find_their_headings(page):
    pg, _ctx, _errors = page
    tab = "<w:r><w:tab/></w:r><w:r><w:t>1</w:t></w:r>"
    names = (("TOC1", "toc 1"), ("Heading1", "heading 1"))
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("word/document.xml", '<?xml version="1.0"?><w:document '
                   f"{CNS}><w:body>" + _wp("Intro", "TOC1", tab)
                   + _wp("Lost part", "TOC1", tab) + _wp("Intro", "Heading1")
                   + _wp("Words") + "</w:body></w:document>")
        z.writestr("word/styles.xml", f'<?xml version="1.0"?><w:styles {CNS}>'
                   + "".join(f'<w:style w:type="paragraph" w:styleId="{i}">'
                             f'<w:name w:val="{n}"/></w:style>'
                             for i, n in names) + "</w:styles>")
    _import(pg, b.getvalue())
    html = _deck(pg, "p.flow.html")
    lines = re.findall(r'<p data-st="toc1">(.*?)</p>', html)
    assert len(lines) == 2, html
    to = re.search(r'data-to="h:([^"]+)"', lines[0]).group(1)
    assert re.search(r'<p data-st="h1"[^>]*data-lbl="[^"]*' + re.escape(to),
                     html), html
    # one whose heading is not in the file keeps the look of a line
    assert "data-to=" in lines[1]


def test_a_sorted_table_keeps_the_caret_in_its_words(page):
    pg, _ctx, _errors = page
    _new_logbook(pg)
    pg.evaluate(PASTE, "<table><tr><th>Town</th></tr><tr><td>Rome</td></tr>"
                       "<tr><td>Oslo</td></tr></table>")
    time.sleep(0.8)
    x, y = pg.evaluate("""() => {const e = [...document.querySelectorAll(
        '.lb-live .lb-tx span')].find(e => e.textContent === 'Oslo'),
      r = document.createRange();
      r.selectNodeContents(e);
      const b = r.getBoundingClientRect();
      return [b.left + 1, b.top + b.height / 2];}""")
    pg.mouse.click(x, y)
    time.sleep(0.3)
    pg.evaluate("""() => [...document.querySelectorAll('button')]
      .find(b => /^Sort A/.test(b.textContent.trim())).click()""")
    time.sleep(0.6)
    pg.keyboard.type("X")
    time.sleep(0.4)
    assert [t for t in pg.evaluate(PARAS) if t] == ["Town", "XOslo", "Rome"]


def test_deleting_an_emptied_heading_leaves_the_text_after_it_as_text(
        page, tmp_path):
    pg, _ctx, _errors = page
    words = ('<p data-st="h1" data-lbl="sec:one">One</p>'
             '<p>Words of one</p><p>More</p>')
    _open(pg, tmp_path, "Head", words)
    for keys in (["Delete"], ["ArrowDown", "Home", "Backspace"]):
        _select(pg, 0)
        for k in ["Delete"] + keys:
            pg.keyboard.press(k)
            time.sleep(0.2)
        time.sleep(1.2)
        assert _deck(pg, "p.flow.html || p.flow.text") in (
            "<p>Words of one</p><p>More</p>", "Words of one\nMore")
        pg.keyboard.type("X")
        time.sleep(0.3)
        assert pg.evaluate(PARAS) == ["XWords of one", "More"]
        for _k in range(3):
            pg.keyboard.press("Control+z")
            time.sleep(0.3)
        time.sleep(1)
        assert _deck(pg, "p.flow.html") == words
