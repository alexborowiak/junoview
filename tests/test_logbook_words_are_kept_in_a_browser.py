"""A logbook's words through what changes many of them at once, in a browser:
Find & replace, page versions, tracked pastes, Headings, Join into one file
and a merge from a branch; and the ribbon while a footnote is typed.

Opt-in like the other browser suites: JUNOVIEW_BROWSER_TESTS=1.
"""

from __future__ import annotations

import base64
import io
import json
import re
import zipfile

import pytest

from junoview.server.state import _PROJECT_FILE
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_equation_numbers_in_a_browser import _tab, open_file  # noqa: F401
from test_logbook_joins_and_changes_in_a_browser import (
    _book,
    _click,
    _kept,
    _key,
    _sel,
    _words,
)

ZW = "\u200b"
LIVE = ".lb-body.lb-live .lb-tx"
CELLS = ("[...document.querySelectorAll('" + LIVE + " p[data-tbl]')].map(p=>"
         "[...p.querySelectorAll('span[data-td]')].map(c=>c.innerText))")


def _row(*cells, head=False):
    return ('<p data-tbl="t1" data-cw="1,1,1"' + (' data-th="1"' if head else "")
            + ">" + "".join(f'<span data-td="1">{c}</span>' for c in cells)
            + "</p>")


TABLE = (_row("Site", "Temp", "Depth", head=True), _row("A", "12", "Temp low"))


def _file(pg):
    """the open file as it is kept, what is being typed included"""
    pg.wait_for_timeout(1000)
    return pg.evaluate("JSON.parse(JSON.stringify(SemApp.deckPres()))")


def _html(pg):
    return _file(pg)["flow"]["html"].replace(ZW, "")


def _find(pg, words, by=None):
    if pg.evaluate("document.getElementById('find-pop').hidden"):
        _key(pg, "Control+f")
    pg.fill("#find-q", words)
    if by is not None:
        pg.fill("#find-r", by)
    pg.wait_for_timeout(300)


def _paste(pg, text, html=""):
    pg.evaluate("""([t,h])=>{const d=new DataTransfer();
      d.setData('text/plain',t);if(h) d.setData('text/html',h);
      document.activeElement.dispatchEvent(new ClipboardEvent('paste',
        {clipboardData:d,bubbles:true,cancelable:true}));}""", [text, html])
    pg.wait_for_timeout(500)


def _centre(pg, js):
    x, y = pg.evaluate("(()=>{const r=(" + js + ").getBoundingClientRect();"
                       "return [r.x+r.width/2,r.y+r.height/2]})()")
    return x, y


def _menu_of_page(pg, n, *rows):
    """right-click a thumbnail, then press these rows of its menu in turn"""
    x, y = _centre(pg, "document.querySelectorAll('#film-list .film-row')"
                       f"[{n}]")
    pg.mouse.click(x, y, button="right")
    for words in rows:
        pg.wait_for_timeout(400)
        pg.evaluate("""w=>{const b=[...document.querySelectorAll(
          '#film-menu button')].filter(b=>b.offsetWidth
          &&b.innerText.indexOf(w)>=0).pop();
          if(!b) throw new Error('no row '+w);b.click();}""", words)
    pg.wait_for_timeout(700)


def test_find_and_replace_reaches_every_cell(open_file):  # noqa: F811
    pg = open_file(_book("Before", *TABLE))
    _sel(pg, 0, 0)
    _find(pg, "Temp", "Salinity")
    pg.focus("#find-q")
    _key(pg, "Enter")
    # lit, not highlighted: what is typed next must not go over it
    assert pg.evaluate("[...CSS.highlights.get('jv-find')].map(String)") == [
        "Temp"]
    pg.click("#find-rep")
    pg.wait_for_timeout(600)
    assert pg.evaluate(CELLS) == [["Site", "Salinity", "Depth"],
                                  ["A", "12", "Temp low"]]
    pg.click("#find-repall")
    pg.wait_for_timeout(600)
    assert pg.evaluate(CELLS) == [["Site", "Salinity", "Depth"],
                                  ["A", "12", "Salinity low"]]


def test_a_pattern_does_not_run_over_the_edge_of_a_cell(
        open_file):  # noqa: F811
    pg = open_file(_book("Before it", *TABLE))
    _sel(pg, 0, 0)
    _find(pg, r"\s", "-")
    _click(pg, "find-regex")
    pg.click("#find-repall")
    pg.wait_for_timeout(600)
    assert pg.evaluate(CELLS) == [["Site", "Temp", "Depth"],
                                  ["A", "12", "Temp-low"]]
    assert _kept(pg)[0] == "|Before-it"


@pytest.mark.parametrize("words, n", [
    ("café", 1), ("caf", 0), ("et al.", 1), ("na", 1)])
def test_a_whole_word_may_have_accents_and_a_full_stop(
        open_file, words, n):  # noqa: F811
    pg = open_file(_book("The café is open. Smith et al. wrote naïve na"))
    _sel(pg, 0, 0)
    _find(pg, words)
    _click(pg, "find-word")
    assert pg.evaluate("document.querySelectorAll('#find-list button')"
                       ".length") == n


def test_find_reads_footnotes_and_replaces_in_them(open_file):  # noqa: F811
    pg = open_file(_book(f'A note<sup data-fn="n1">{ZW}</sup> here',
                         lbfn={"n1": {"t": "temprature rises"}}))
    _sel(pg, 0, 0)
    _find(pg, "temprature", "temperature")
    pg.focus("#find-q")
    _key(pg, "Enter", 700)
    pg.click("#find-rep")
    pg.wait_for_timeout(600)
    assert _file(pg)["lbfn"] == {"n1": {"t": "temperature rises"}}


@pytest.mark.parametrize("at, look", [(1, 'data-list="bullet"'),
                                      (2, 'data-st="h2"')])
@pytest.mark.parametrize("how", ["type", "cut"])
def test_a_whole_line_written_over_stays_the_line_it_was(
        open_file, at, look, how):  # noqa: F811
    """a line that ends in a citation: the browser takes the paragraph away
    with it, and the words went in as one more of the line above"""
    ver = {"v1": {"on": 1, "v": [{"name": "Version 1", "html": "<p>One</p>"},
                                 {"name": "Version 2", "html": "<p>Two</p>"}]}}
    pg = open_file(_book(
        '<p data-st="h1" data-ver="v1">Head</p>',
        '<p data-list="bullet" data-ver="v1">item one [@k]</p>',
        '<p data-st="h2" data-ver="v1">Second [@k]</p>', "after",
        lbver=ver, bib={"k": {"title": "T", "author": "A", "year": "2000"}}))
    _sel(pg, at, 0)
    _key(pg, "Shift+End")
    if how == "cut":
        _key(pg, "Control+x")
    pg.keyboard.type("Z")
    line = _html(pg).split("</p>")[at]
    assert look in line and 'data-ver="v1"' in line and line.endswith("Z")


def test_what_is_pasted_in_a_version_belongs_to_it(open_file):  # noqa: F811
    """switching to the other version left out every page after a pasted
    list, whose lines were in no version"""
    one = "".join(f'<p data-ver="v1">{w}</p>' for w in ("Page one", "end one"))
    pg = open_file(_book(
        '<p data-ver="v1">Page one</p>', '<p data-ver="v1">end one</p>',
        '<p data-pb="1">Page two</p>', '<p data-pb="1">Page three</p>',
        lbver={"v1": {"on": 1, "v": [
            {"name": "Version 1", "html": one.replace("end one", "old end")},
            {"name": "Version 2", "html": one}]}}))
    _sel(pg, 1, 0)
    _paste(pg, "apples\npears", "<ul><li>apples</li><li>pears</li></ul>")
    _key(pg, "Escape", 700)
    _menu_of_page(pg, 0, "Switch version", "Version 1")
    got = [ln.split("|")[1] for ln in _kept(pg)]
    assert got == ["Page one", "old end", "Page two", "Page three"]


def test_a_section_break_leaves_a_page_version_whole(open_file):  # noqa: F811
    one = '<p data-ver="v1">One</p><p data-ver="v1">Two</p>'
    pg = open_file(_book('<p data-ver="v1">One</p>', '<p data-ver="v1">Two</p>',
                         "Three", lbver={"v1": {"on": 1, "v": [
                             {"name": "Version 1", "html": one},
                             {"name": "Version 2", "html": one}]}}))
    _sel(pg, 1, 0)
    _click(pg, "lb-secbreak")
    p = _file(pg)
    first, second = (p["flows"][s["sec"]] for s in p["slides"])
    assert 'data-ver="v1"' in first["html"]
    assert "data-ver" not in second.get("html", "")


def test_lines_and_cells_pasted_in_a_cell_with_changes_tracked(
        open_file):  # noqa: F811
    pg = open_file(_book("Before", *TABLE, "After", lbtrack=1))
    was = pg.evaluate(CELLS)
    _sel(pg, 1, 8)                       # after "Temp"
    _paste(pg, "one\ntwo")
    got = pg.evaluate(CELLS)
    assert len(got) == 2 and [len(r) for r in got] == [3, 3]
    assert got[0][0] == "Site" and got[0][2] == "Depth"
    assert "one" in got[0][1] and "two" in got[0][1]
    _key(pg, "Control+z", 500)
    assert pg.evaluate(CELLS) == was
    _sel(pg, 2, 3)                       # after "12"
    _paste(pg, "a\tb\nc\td", "<table><tr><td>a</td><td>b</td></tr>"
           "<tr><td>c</td><td>d</td></tr></table>")
    _click(pg, "lb-rejall")
    assert pg.evaluate(CELLS) == was


def test_a_picture_is_pasted_with_changes_tracked(open_file):  # noqa: F811
    pg = open_file(_book("Words here", lbtrack=1))
    _sel(pg, 0, 5)
    pg.evaluate("""async()=>{const c=document.createElement('canvas');
      c.width=60;c.height=40;c.getContext('2d').fillRect(0,0,60,40);
      const b=await new Promise(r=>c.toBlob(r,'image/png')),
        d=new DataTransfer();
      d.items.add(new File([b],'a.png',{type:'image/png'}));
      document.activeElement.dispatchEvent(new ClipboardEvent('paste',
        {clipboardData:d,bubbles:true,cancelable:true}));}""")
    pg.wait_for_timeout(1500)
    kinds = [a["k"] for s in _file(pg)["slides"] for a in s["annots"]]
    assert "image" in kinds


def test_a_line_break_is_a_tracked_change(open_file):  # noqa: F811
    pg = open_file(_book("alpha beta", lbtrack=1))
    _sel(pg, 0, 6)
    _key(pg, "Shift+Enter", 500)
    assert "<ins" in _html(pg) and "<br" in _html(pg)
    _click(pg, "lb-rejall")
    assert _kept(pg) == ["|alpha beta"]


def test_reject_of_a_look_keeps_the_words_typed_since(open_file):  # noqa: F811
    pg = open_file(_book('The <span data-fc="f1" data-was="quick &lt;i&gt;'
                         'brown&lt;/i&gt;"><b>quickly <i>brown</i></b></span>'
                         " fox"))
    _sel(pg, 0, 6)
    _click(pg, "lb-reject")
    assert _kept(pg) == ["|The quickly <i>brown</i> fox"]


@pytest.mark.parametrize("off, word", [(6, "beta"), (8, "beta"),
                                       (0, "alpha"), (5, "alpha")])
def test_a_comment_is_on_the_word_the_caret_is_at(
        open_file, off, word):  # noqa: F811
    pg = open_file(_book("alpha beta"))
    _sel(pg, 0, off)
    _click(pg, "lb-cmnew")
    pg.keyboard.type("why")
    _key(pg, "Control+Enter", 600)
    # (Windows takes the space after a word with it)
    assert f">{word}</span>" in _html(pg).replace(f"{word} </span>",
                                                  f"{word}</span>")


PARTS = ('<p data-st="h1">Alpha</p>', "Words A", '<p data-st="h1">Beta</p>',
         'Words B<sup data-en="e1"></sup> [@k]', '<p data-st="enh">Notes</p>',
         '<p data-st="en"><sup data-en="e1"></sup>\u00a0a note</p>',
         '<p data-st="bibh">References</p>', '<p data-st="bib">1. A paper.</p>')
MOVED = ["h1", "", "h1", "", "enh", "en", "bibh", "bib"]
BIB = {"k": {"title": "A paper", "author": "Smith", "year": "2020"}}


def _heads(pg):
    rows = [ln.split("|") for ln in _kept(pg)]
    assert [r[0] for r in rows] == MOVED
    return [r[1] for r in rows[:4:2]]


def test_a_part_moved_stays_above_the_notes_and_references(
        open_file):  # noqa: F811
    pg = open_file(_book(*PARTS, bib=BIB))
    _sel(pg, 0, 0)
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>"
                "b.offsetWidth&&b.innerText.trim()==='Headings').click()")
    pg.wait_for_timeout(600)
    row = ("[...document.querySelectorAll('#lb-nav .lb-nav-i')].find(b=>"
           "b.textContent.indexOf('%s')>=0)")
    pg.evaluate("(" + row % "Beta" + ").focus()")
    _key(pg, "Alt+ArrowUp", 900)
    assert _heads(pg) == ["Beta", "Alpha"]
    # dropped below the last row: the last part, and still above the lists
    pg.wait_for_timeout(800)
    x, y = _centre(pg, row % "Beta")
    x2, y2 = _centre(pg, row % "Alpha")
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x2, y2 + 70, steps=15)
    pg.mouse.up()
    pg.wait_for_timeout(900)
    assert _heads(pg) == ["Alpha", "Beta"]


def test_an_equation_is_a_word_whichever_section_is_open(
        open_file):  # noqa: F811
    d = {"kind": "logbook", "page": "a4p", "flow": _words([""]),
         "sections": {"a": {"name": "A"}, "b": {"name": "B"}},
         "flows": {"a": _words(["First section words here."]),
                   "b": _words(["The sum $a + b = c$ holds"])},
         "slides": [{"layout": "blank", "sid": "p1", "sec": "a", "annots": []},
                    {"layout": "blank", "sid": "p2", "sec": "b", "annots": []}]}
    pg = open_file(d)
    count = ("[...document.querySelectorAll('button')].map(b=>b.innerText)"
             ".find(t=>/^\\s*\\d+ words\\s*$/.test(t)).trim()")
    got = []
    for n in (0, 1):
        x, y = _centre(pg, "document.querySelectorAll('#film-list .film-row')"
                           f"[{n}]")
        pg.mouse.click(x, y)
        pg.wait_for_timeout(1300)
        got.append(pg.evaluate(count))
    assert got == ["8 words", "8 words"]


LOOK = ("['fmt-bold','fmt-ital','fmt-under'].filter(i=>document"
        ".getElementById(i).getAttribute('aria-pressed')==='true')"
        ".concat([document.getElementById('fmt-size').value])")


def test_the_ribbon_says_what_is_typed_next(open_file):  # noqa: F811
    pg = open_file(_book("Plain words"))
    _tab(pg, "home")
    _sel(pg, 0, 5)
    size = pg.evaluate(LOOK)[-1]
    for keys, want in (("Control+b", ["fmt-bold", size]),
                       ("Control+b", [size]),
                       ("Control+i", ["fmt-ital", size]),
                       ("Control+i", [size])):
        _key(pg, keys, 400)
        assert pg.evaluate(LOOK) == want, keys
    _key(pg, "Control+Alt+1", 400)
    assert float(pg.evaluate(LOOK)[-1]) > float(size) + 4


@pytest.mark.parametrize("where", ["footnote", "header"])
def test_the_ribbon_leaves_the_logbooks_size_alone_after_a_note(
        open_file, where):  # noqa: F811
    """a size picked while a footnote or a header was open was every
    page's: nothing was left with the caret"""
    pg = open_file(_book("First words here", "last"))
    was = _file(pg)["slides"][0]["annots"][0]
    _sel(pg, 0, 5)
    if where == "footnote":
        _click(pg, "lb-fn")
    else:
        r = pg.evaluate("(()=>{const r=document.querySelector('" + LIVE
                        + "').getBoundingClientRect();return [r.x+60,r.y-30]"
                        "})()")
        pg.mouse.dblclick(*r)
        pg.wait_for_timeout(700)
    pg.keyboard.type("a note")
    x, y = _centre(pg, "document.querySelector('.rbn-tab[data-tab=home]')")
    pg.mouse.click(x, y)
    pg.wait_for_timeout(500)
    pg.mouse.click(*_centre(pg, "document.getElementById('fmt-size')"))
    _key(pg, "Control+a")
    pg.keyboard.type("16")
    _key(pg, "Enter", 500)
    p = _file(pg)
    assert p["slides"][0]["annots"][0].get("size") == was.get("size")
    assert "a note" in json.dumps([p.get("lbfn"), p.get("head")])


LINES = ("[...document.querySelectorAll('" + LIVE + " > p')].map(p=>["
         "p.getAttribute('data-st')||p.getAttribute('data-list')||'',"
         "p.innerText.replace(/[\\u200b\\u00a0]/g,'').trim()])")


@pytest.mark.parametrize("button,want", [
    ("lb-accall", [["", "One plain"], ["", "New listed words"],
                   ["", "Last line"]]),
    ("lb-rejall", [["", "One plain line of words"],
                   ["bullet", "Two listed words"], ["", "Last line"]])])
def test_enter_over_words_that_run_into_a_list(
        open_file, button, want):  # noqa: F811
    """with changes tracked, the new line is of the first line's kind"""
    pg = open_file(_book("One plain line of words",
                         '<p data-list="bullet">Two listed words</p>',
                         "Last line"))
    _click(pg, "lb-track")
    _sel(pg, 0, 10, 1, 4)
    _key(pg, "Enter")
    pg.keyboard.type("New ")
    _click(pg, button)
    assert pg.evaluate(LINES) == want


def test_an_endnote_turned_down_leaves_no_line(open_file):  # noqa: F811
    pg = open_file(_book("First words here", "Second words here"))
    _click(pg, "lb-track")
    _sel(pg, 0, 5)
    _click(pg, "lb-en")
    pg.wait_for_timeout(500)
    pg.keyboard.type("A note")
    pg.wait_for_timeout(300)
    was = [["", "First words here"], ["", "Second words here"]]
    noted = was + [["enh", "Notes"], ["en", "A note"]]
    assert pg.evaluate(LINES) == noted
    _click(pg, "lb-rejall")
    assert pg.evaluate(LINES) == was
    _key(pg, "Control+z", 900)
    assert pg.evaluate(LINES) == noted
    _click(pg, "lb-accall")
    assert pg.evaluate(LINES) == noted


def test_lines_typed_into_the_abbreviations_stay(open_file):  # noqa: F811
    """brought up to date, the list drops no line the writer typed, and it
    reads captions and footnotes as well as the text"""
    pg = open_file(_book(
        "We use sea surface temperature (SST) and SST. DNA is known.",
        "The end.", lbfn={"n1": {"t": "Ocean heat content (OHC) is a sum"}}))
    _sel(pg, 1, 8)
    _click(pg, "lb-abbr")
    pg.wait_for_timeout(500)
    made = pg.evaluate(LINES)[2:]
    assert made == [["abbh", "Abbreviations"], ["abb", "OHC Ocean heat content"],
                    ["abb", "SST Sea surface temperature"]]
    _sel(pg, 4, 27)
    typed = ["pH, a measure of acidity", "DNA deoxyribonucleic acid",
             "WMO World Meteorological Organization"]
    for line in typed:
        _key(pg, "Enter")
        pg.keyboard.type(line)
    for _ in range(2):
        _click(pg, "lb-abbr")
        pg.wait_for_timeout(500)
        assert pg.evaluate(LINES)[3:] == [["abb", x] for x in (
            typed[1], "OHC Ocean heat content", typed[0],
            "SST Sea surface temperature", typed[2])]


def test_a_tracked_paragraph_goes_to_word_and_back(open_file):  # noqa: F811
    """put in, or joined to the one before, a paragraph is a change of the
    mark that ends the one before it: Word keeps that in its own w:rPr"""
    t = 1700000000000
    pg = open_file(_book(
        "First line", f'<p data-rc="i{t}:Ann">Put in after</p>',
        '<p data-st="h1">A heading</p>', f'<p data-rc="d{t}:Ann">Joined</p>',
        "Last line"))
    pg.evaluate("document.getElementById('mi-docx').click()")
    pg.wait_for_function("window.__exp.length>0", timeout=20000)
    data = base64.b64decode(pg.evaluate("window.__exp.pop()")["b64"])
    doc = zipfile.ZipFile(io.BytesIO(data)).read(
        "word/document.xml").decode("utf-8")
    paras = [p for p in re.findall(r"<w:p>.*?</w:p>", doc) if "<w:t" in p]
    marks = [re.findall(r'<w:rPr><w:(ins|del) w:id="\d+" w:author="(\w+)" '
                        r'w:date="[^"]+"/></w:rPr></w:pPr>', p) for p in paras]
    assert marks == [[("ins", "Ann")], [], [("del", "Ann")], [], []]
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(data).decode())
    pg.wait_for_function("SemApp.deckPres().name==='roundtrip'", timeout=20000)
    pg.wait_for_timeout(800)
    assert pg.evaluate("[...document.querySelectorAll('" + LIVE + " > p')].map("
                       "p=>p.getAttribute('data-rc'))") == [
        None, f"i{t}:Ann", None, f"d{t}:Ann", None]


def test_no_two_versions_of_a_page_have_one_name(open_file):  # noqa: F811
    pg = open_file(_book("One page of words"))
    _menu_of_page(pg, 0, "Make a version")
    _menu_of_page(pg, 0, "Add a version")
    _menu_of_page(pg, 0, "Switch version", "Version 2")
    _menu_of_page(pg, 0, "Switch version", "Delete this version")
    _menu_of_page(pg, 0, "Add a version")
    (g,) = _file(pg)["lbver"].values()
    assert [v["name"] for v in g["v"]] == ["Version 1", "Version 3",
                                           "Version 4"]


def test_an_endnote_of_a_version_not_on_show_stays(open_file):  # noqa: F811
    def en(id_):
        return f'<sup data-en="{id_}">{ZW}</sup>'
    pg = open_file(_book(
        '<p data-ver="v1">Two here</p>', "Last words",
        '<p data-st="enh">Notes</p>', f'<p data-st="en">{en("e1")} first</p>',
        lbver={"v1": {"on": 1, "v": [
            {"name": "Version 1",
             "html": f'<p data-ver="v1">One{en("e1")} here</p>'},
            {"name": "Version 2",
             "html": '<p data-ver="v1">Two here</p>'}]}}))
    _sel(pg, 1, 4)
    _click(pg, "lb-en")
    pg.wait_for_timeout(500)
    pg.keyboard.type("second")
    pg.wait_for_timeout(500)
    assert [w for st, w in pg.evaluate(LINES) if st == "en"] == [
        "first", "second"]
    _menu_of_page(pg, 0, "Switch version", "Version 1")
    lines = pg.evaluate(LINES)
    assert lines[0] == ["", "One here"]
    assert sorted(w for st, w in lines if st == "en") == ["first", "second"]


def test_a_part_moved_out_of_a_version_is_not_taken_by_a_switch(
        open_file):  # noqa: F811
    was = ('<p data-st="h1" data-ver="v1">Alpha</p>',
           '<p data-ver="v1">Words A</p>',
           '<p data-st="h1" data-ver="v1">Beta</p>',
           '<p data-ver="v1">Words B</p>')
    pg = open_file(_book(
        *was, '<p data-st="h1">Gamma</p>', "Words C",
        lbver={"v1": {"on": 1, "v": [
            {"name": "Version 1", "html": "".join(was[:2])},
            {"name": "Version 2", "html": "".join(was)}]}}))
    _sel(pg, 0, 0)
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>"
                "b.offsetWidth&&b.innerText.trim()==='Headings').click()")
    pg.wait_for_timeout(600)
    pg.evaluate("[...document.querySelectorAll('#lb-nav .lb-nav-i')].find("
                "b=>b.textContent.indexOf('Beta')>=0).focus()")
    _key(pg, "Alt+ArrowDown", 900)
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>"
                "b.offsetWidth&&b.innerText.trim()==='Pages').click()")
    pg.wait_for_timeout(600)
    _menu_of_page(pg, 0, "Switch version", "Version 1")
    assert [w for _st, w in pg.evaluate(LINES)] == [
        "Alpha", "Words A", "Gamma", "Words C", "Beta", "Words B"]


def test_what_a_saved_logbook_says_of_itself_opens_with_it(
        open_file):  # noqa: F811
    """saved files were read while the editor's parts were loading: a value
    had no name yet, and a word count's settings stopped the editor"""
    more = {"vals": [{"n": "n", "v": "11"}], "lblang": "en-GB",
            "lbwc": {"no": ["cite"]}, "lbok": ["rep:the the"]}
    p = _file(open_file(_book("Words {{n}} here", **more)))
    assert {k: p.get(k) for k in more} == more


def _paper(title):
    return {"title": title, "author": "Smith", "year": "2020"}


def test_files_joined_keep_their_own_notes_sources_and_values(
        open_file):  # noqa: F811
    def ver(who):
        return {"v1": {"on": 1, "v": [
            {"name": "Version 1", "html": f'<p data-ver="v1">{who} old</p>'},
            {"name": "Version 2", "html": f'<p data-ver="v1">{who} new</p>'}]}}

    def book(who, n, paper):
        return _book(
            f'<p data-st="h1" data-lbl="sec:intro">Intro {who}</p>',
            f'Words {who}<sup data-fn="n1"></sup> [@smith2020] with '
            "{{n}} samples, \\autoref{sec:intro}",
            f'<p data-ver="v1">{who} new</p>',
            lbfn={"n1": {"t": f"note of {who}"}}, lbver=ver(who),
            vals=[{"n": "n", "v": n}], bib={"smith2020": _paper(paper)})

    two = {"name": "Work - Two", **book("two", "22", "Paper two")}
    two["vals"].append({"n": "site", "v": "Hobart"})
    pg = open_file(book("one", "11", "Paper one"), more=[two, {
        "name": "Work", "kind": "binder", "slides": [], "at": "talk",
        "play": "one", "members": [{"deck": "talk", "own": 1},
                                   {"deck": "Work - Two", "own": 1}]}])
    # a project's file opens by itself: its project, then File control
    _click(pg, "qat-proj")
    pg.wait_for_function("SemApp.projOn()==='Work'")
    pg.wait_for_timeout(500)
    _click(pg, "sht-contents")
    pg.wait_for_timeout(800)
    _click(pg, "pz-join")
    _key(pg, "Enter", 1500)
    p = _file(pg)
    assert p["name"] == "Work - Joined"
    assert sorted(f["t"] for f in p["lbfn"].values()) == [
        "note of one", "note of two"]
    assert {b["title"] for b in p["bib"].values()} == {"Paper one", "Paper two"}
    assert [v["v"] for v in p["vals"]] == ["11", "22", "Hobart"]
    olds = [g["v"][0]["html"] for g in p["lbver"].values()]
    assert ["one old" in olds[0], "two old" in olds[1]] == [True, True]
    # each file's words name its own
    h = p["flows"][p["slides"][-1]["sec"]]["html"]
    names = {v["v"]: v["n"] for v in p["vals"]}
    keys = {b["title"]: k for k, b in p["bib"].items()}
    ids = {f["t"]: k for k, f in p["lbfn"].items()}
    assert "Intro two" in h and "{{" + names["22"] + "}}" in h
    assert f"[@{keys['Paper two']}]" in h
    assert f'data-fn="{ids["note of two"]}"' in h
    lbl = h.split('data-lbl="')[1].split('"')[0]
    assert lbl != "sec:intro" and "\\autoref{" + lbl + "}" in h


def _divided(*secs, **more):
    """a logbook as a branch has it: [(id, [paragraphs])], '' the one piece"""
    if len(secs) == 1 and not secs[0][0]:
        return {**_book(*secs[0][1]), "name": "talk", **more}
    return {"name": "talk", "kind": "logbook", "page": "a4p",
            "flow": _words([""]),
            "sections": {i: {"name": "Part " + i} for i, _ in secs},
            "flows": {i: _words(ps) for i, ps in secs},
            "slides": [{"layout": "blank", "sid": f"p{n + 1}", "sec": i,
                        "annots": []} for n, (i, _) in enumerate(secs)],
            **more}


L4 = ["One", "Two", "Three", "Four"]
WHOLE = _divided(("", L4))
CUT = _divided(("x1", L4[:2]), ("x2", L4[2:]))
ABC = [("a", ["A1", "A2"]), ("b", ["B1", "B2"]), ("c", ["C1", "C2"])]


@pytest.mark.parametrize("base, here, there, want", [
    # divided on the branch, changed here: no word twice, no change lost
    (WHOLE, _divided(("", ["One here", *L4[1:]])), CUT,
     [["One here", "Two"], ["Three", "Four"]]),
    # divided here, changed there right beside the break: no conflict
    (WHOLE, CUT, _divided(("", ["One", "Two there", "Three", "Four there"])),
     [["One", "Two there"], ["Three", "Four there"]]),
    # divided on both, at two places and at one
    (WHOLE, _divided(("x1", L4[:1]), ("x2", L4[1:])),
     _divided(("y1", L4[:3]), ("y2", L4[3:])),
     [["One"], ["Two", "Three"], ["Four"]]),
    (WHOLE, CUT, _divided(("y1", L4[:2]), ("y2", L4[2:])),
     [["One", "Two"], ["Three", "Four"]]),
    # a section deleted there, another changed here
    (_divided(*ABC), _divided(*ABC[:2], ("c", ["C1", "C2 here"])),
     _divided(ABC[0], ABC[2]), [["A1", "A2"], ["C1", "C2 here"]]),
    # one added there
    (_divided(*ABC[:2]), _divided(ABC[0], ("b", ["B1 here", "B2"])),
     _divided(*ABC), [["A1", "A2"], ["B1 here", "B2"], ["C1", "C2"]]),
    # what was changed here and deleted there is a change to settle
    (_divided(*ABC), _divided(("a", ["A1 here", "A2"]), *ABC[1:]),
     _divided(*ABC[1:]),
     [["-A1 here", "-A2"], ["B1", "B2"], ["C1", "C2"]]),
])
def test_a_branch_with_other_sections_merges(
        open_file, base, here, there, want):  # noqa: F811
    pg = open_file(here)
    was = _file(pg)
    pg.evaluate("""([b,t])=>{const api=SemApp.api;SemApp.api=(u,d)=>
      u==='/api/gitbranches'?Promise.resolve({repo:true,branches:['draft']})
      :u==='/api/gitmerge'?Promise.resolve({branch:'draft',base:b,theirs:t})
      :api(u,d);}""", [base, there])
    _click(pg, "lb-merge")
    _key(pg, "Enter", 1200)
    p = _file(pg)
    got = pg.evaluate("""p=>{const secs=[];p.slides.forEach(s=>{
      if(secs.indexOf(s.sec||'')<0) secs.push(s.sec||'');});
      return secs.map(k=>{const f=k?p.flows[k]:p.flow,
        t=document.createElement('template');
        t.innerHTML=f.html||f.text.split('\\n').map(l=>'<p>'+l+'</p>')
          .join('');
        return [...t.content.children].map(e=>(e.dataset.rc
          ?(e.dataset.rc[0]==='d'?'-':'+'):'')+e.textContent);});}""", p)
    assert got == want
    names = p.get("sections") or {}
    assert all(names.get(s["sec"]) for s in p["slides"] if s.get("sec"))
    _sel(pg, 0, 0)
    _key(pg, "Control+z", 900)
    now = _file(pg)
    assert [s.get("sec") for s in now["slides"]] == [
        s.get("sec") for s in was["slides"]]
    assert now["flow"]["text"] == was["flow"]["text"]


def test_what_a_branchs_file_carries_comes_in(open_file, tmp_path):  # noqa: F811
    """the figures and clips on its pages, and what its words and code use"""
    fig = {"k": "cell", "oid": "f1", "x": 12, "y": 60, "w": 30, "h": 20,
           "ref": "nb::cell:p9", "wrap": "square"}
    clip = {"k": "video", "oid": "v1", "x": 50, "y": 60, "w": 30, "h": 20,
            "vkey": "med:clip1"}
    val = [{"n": "N", "v": "12"}, {"n": "site", "v": "Hobart"}]

    def book(words, vals, *more, **keys):
        d = _book(*words, name="talk", vals=vals, **keys)
        d["slides"][0]["annots"] += more
        return d

    # changed here since: the first words, one value and a script
    pg = open_file(book(["One here", "Two"], [{"n": "N", "v": "13"}, val[1]],
                        scripts=[{"id": "mine", "name": "mine", "t": "a=1"}]))
    base = book(["One", "Two"], val)
    theirs = book(
        ["One", "Two there {{site}}"], [val[0], {"n": "site", "v": "Perth"}],
        fig, clip, scripts=[{"id": "theirs", "name": "theirs", "t": "b=2"}],
        notes="Ask about the site",
        emb={"nb::cell:p9": {"title": "Fig", "kind": "figure", "html":
             '<div class="cardbody"><p class="kept">A FIGURE</p></div>'}},
        media={"med:clip1": {"src": "data:video/mp4;base64,AAAA",
                             "mime": "video/mp4", "name": "clip.mp4"}})
    pg.evaluate("""([b,t])=>{const api=SemApp.api;SemApp.api=(u,d)=>
      u==='/api/gitbranches'?Promise.resolve({repo:true,branches:['draft']})
      :u==='/api/gitmerge'?Promise.resolve({branch:'draft',base:b,theirs:t})
      :api(u,d);}""", [base, theirs])
    _click(pg, "lb-merge")
    _key(pg, "Enter", 1500)
    p = _file(pg)
    assert p["flow"]["text"] == "One here\nTwo there {{site}}"
    assert [(v["n"], v["v"]) for v in p["vals"]] == [
        ("N", "13"), ("site", "Perth")]
    assert sorted(s["id"] for s in p["scripts"]) == ["mine", "theirs"]
    assert p["notes"] == "Ask about the site"
    # the words read the value, and the page shows the figure
    assert pg.evaluate("q=>[...document.querySelectorAll(q)].map(e=>"
                       "e.dataset.show)", LIVE + " [data-show]") == ["Perth"]
    assert "A FIGURE" in pg.evaluate(
        "()=>document.querySelector('#deck .annot-layer').textContent")
    # and the file that is saved carries both
    pg.evaluate("()=>{window.SemDeckConsolidate();}")
    kept: dict = {}
    for _ in range(60):
        kept = json.loads((tmp_path / _PROJECT_FILE).read_text("utf-8"))[
            "presentations"][0]
        if "emb" in kept:
            break
        pg.wait_for_timeout(150)
    assert "A FIGURE" in json.dumps(kept["emb"])
    assert kept["media"]["med:clip1"]["name"] == "clip.mp4"


def test_a_sections_own_page_comes_with_a_merge(open_file):  # noqa: F811
    pg = open_file(_divided(*ABC[:2]))
    pg.evaluate("""([b,t])=>{const api=SemApp.api;SemApp.api=(u,d)=>
      u==='/api/gitbranches'?Promise.resolve({repo:true,branches:['draft']})
      :u==='/api/gitmerge'?Promise.resolve({branch:'draft',base:b,theirs:t})
      :api(u,d);}""", [_divided(*ABC[:2]),
                       _divided(*ABC[:2], lbsp={"b": {"cols": 2}})])
    _click(pg, "lb-merge")
    _key(pg, "Enter", 1200)
    assert _file(pg)["lbsp"] == {"b": {"cols": 2}}
