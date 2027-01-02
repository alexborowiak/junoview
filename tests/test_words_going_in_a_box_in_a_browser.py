"""Words going into a box on a slide, in the real app (opt-in).

Set ``JUNOVIEW_BROWSER_TESTS=1`` to run it. What a person types, pastes or
drops in a box reads as it did where it came from, in the slide's own
colours, and one Ctrl+Z takes it back.
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium

CLIP = ["clipboard-read", "clipboard-write"]


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _deck(*boxes):
    return [{"name": "talk", "slides": [
        {"layout": "blank", "sid": "s0", "annots": [
            {"k": "text", "x": 6, "w": 60, "style": "body", "size": 3.9,
             "bg": 0, **b} for b in boxes]}]}]


def _an(pg, i=0):
    return pg.evaluate("i=>JSON.parse(JSON.stringify("
                       "SemApp.deckPres().slides[0].annots[i]))", i)


def _words(pg, i=0):
    a = _an(pg, i)
    return a.get("html") or a["text"]


def _open(pg, i=0):
    pg.mouse.dblclick(*pg.evaluate("""i=>{const r=document.querySelector(
      '.annot-layer .an-item[data-idx="'+i+'"]').getBoundingClientRect();
      return [r.left+30,r.top+14]}""", i))
    pg.wait_for_timeout(200)


def _clip(pg, plain, html=None):
    pg.evaluate("""async ([t,h])=>{
      const d={'text/plain':new Blob([t],{type:'text/plain'})};
      if(h) d['text/html']=new Blob([h],{type:'text/html'});
      await navigator.clipboard.write([new ClipboardItem(d)])}""",
                [plain, html])


WEB = ('<meta charset="utf-8"><span style="color: rgb(32, 33, 36); '
       'font-family: arial; font-size: 40px; background-color: white;">')
DOCS = ('<meta charset="utf-8"><b style="font-weight:normal;" id="docs-'
        'internal-guid-1"><span style="font-size:11pt;color:#000000;'
        'font-weight:700;">')
WORD = """<html xmlns:o="urn:schemas-microsoft-com:office:office">
<body lang=EN-GB><!--StartFragment-->

<p class=MsoNormal><span lang=EN-GB style='color:black'>A sentence that
Word <b>wrapped</b>
at eighty letters<o:p></o:p></span></p>

<p class=MsoNormal><span lang=EN-GB>And the next<o:p></o:p></span></p>

<!--EndFragment--></body></html>"""


def test_pasted_words_take_the_slides_colours_and_keep_their_look(
        browser, tmp_path):
    """A few words copied out of a line, and whole paragraphs, alike."""
    with app(browser, tmp_path, _deck({"y": 20, "text": "Start"}),
             permissions=CLIP) as pg:
        _open(pg)
        pg.keyboard.press("Control+End")
        for plain, html, want in (
            # words out of a line of a page: its near-black is the page's
            ("hello", WEB + "hello</span>", "Starthello"),
            # Google Docs says bold in a style
            ("heavy", DOCS + "heavy</span></b>", "<p>Start<b>heavy</b></p>"),
            ("a link", '<a href="https://example.org/a">a link</a>',
             '<p>Start<a href="https://example.org/a">a link</a></p>'),
            # markup wraps its lines where it likes, and draws no line there
            ("A sentence that Word wrapped at eighty letters\nAnd the next",
             WORD, "<p>StartA sentence that Word <b>wrapped</b> at eighty "
             "letters</p><p>And the next</p>"),
            ("one\ntwo", "<div>\n  <p>one</p>\n  <p>two</p>\n</div>",
             "Startone\ntwo"),
            # spaces and a tab that are meant are kept
            ("x  y\tz", '<span style="white-space:pre-wrap">x  y\tz</span>',
             "Startx  y\tz"),
            ("def f():\n    return 1",
             "<pre>def f():\n    return 1</pre>",
             "Startdef f():\n    return 1"),
        ):
            _clip(pg, plain, html)
            pg.keyboard.press("Control+v")
            pg.wait_for_timeout(950)
            assert _words(pg) == want
            pg.keyboard.press("Control+z")
            pg.wait_for_timeout(950)
            assert _words(pg) == "Start", "one Ctrl+Z takes a paste back"


def test_the_other_blocks_of_a_page_are_lines_of_their_own(browser, tmp_path):
    """A table's row, a list of terms and a section, and a list laid out
    over many lines of markup."""
    with app(browser, tmp_path, _deck({"y": 20, "text": "Start"}),
             permissions=CLIP) as pg:
        _open(pg)
        pg.keyboard.press("Control+End")
        for html, want in (
            ("<p>In</p>\n<table>\n<tr><th>a</th>\n<td><p>b</p><p>c</p></td>"
             "</tr>\n<tr><td>d</td><td>e</td></tr></table>",
             "StartIn\na\tb c\nd\te"),
            ("<dl><dt>Term</dt><dd>What it is</dd></dl><hr><section>One"
             "</section><section>Two</section>",
             "StartTerm\nWhat it is\nOne\nTwo"),
            ("<ul>\n  <li>One\n    <ul>\n      <li>Sub</li>\n    </ul>\n"
             "  </li>\n  <li>Two</li>\n</ul>",
             '<p>StartOne</p><p data-lvl="1" data-list="bullet">Sub</p>'
             '<p data-list="bullet">Two</p>'),
        ):
            _clip(pg, "plain\nwords", html)
            pg.keyboard.press("Control+v")
            pg.wait_for_timeout(950)
            assert _words(pg) == want
            pg.keyboard.press("Control+z")
            pg.wait_for_timeout(950)


PAGE = ('<p>Read <a href="https://example.org/a">this page</a> for the '
        '<b>main</b> result</p>\n<ul>\n<li>One</li>\n<li>Two</li>\n</ul>')
PDF = ("The quick brown fox jumps over the lazy dog and then it car-\n"
       "ries on into the next line of the page, which is as long as\n"
       "the others were, until it ends here.\n"
       "A second paragraph starts on a line of its own and it also\n"
       "runs on for a while before it stops.")


@pytest.mark.parametrize("how", ["keys", "button"])
def test_words_pasted_on_the_slide_are_a_box_of_body_words(
        browser, tmp_path, how):
    """With no box open: the look they had, in a box like one typed here."""
    def paste(pg):
        if how == "keys":
            pg.keyboard.press("Control+v")
        else:
            pg.click("#hm-paste")
        pg.wait_for_timeout(600)

    def count(pg):
        return pg.evaluate("SemApp.deckPres().slides[0].annots.length")

    with app(browser, tmp_path, _deck({"y": 6, "text": "Start"}),
             permissions=CLIP) as pg:
        pg.click("#rbn-tab-home")
        _clip(pg, "Read this page for the main result\n\nOne\nTwo", PAGE)
        paste(pg)
        a = _an(pg, 1)
        assert a["html"] == (
            '<p>Read <a href="https://example.org/a">this page</a> for the '
            '<b>main</b> result</p><p data-list="bullet">One</p>'
            '<p data-list="bullet">Two</p>')
        assert (a["style"], a["size"], a["bg"]) == ("body", 3.9, 0)
        # its longest line is on one line
        assert pg.evaluate("""()=>{const r=document.createRange();
          r.selectNodeContents(document.querySelector(
            '.annot-layer .an-item[data-idx="1"] .an-p'));
          return new Set([...r.getClientRects()].map(b=>Math.round(
            b.bottom/10))).size}""") == 1
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(300)
        assert count(pg) == 1
        # a page of a PDF: its paragraphs, with the lines a button away
        pg.click("#rbn-tab-home")
        _clip(pg, PDF)
        paste(pg)
        assert _an(pg, 1)["text"].count("\n") == 1
        assert "then it carries on into" in _an(pg, 1)["text"]
        pg.click("#deck-toast .toast-act")
        pg.wait_for_timeout(300)
        assert _an(pg, 1)["text"] == PDF
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(300)
        assert _an(pg, 1)["text"].count("\n") == 1


def test_the_paste_button_pastes_in_the_open_box_as_the_keys_do(
        browser, tmp_path):
    """Where the caret is, with the look, and the caret comes back with
    Ctrl+Z."""
    with app(browser, tmp_path, _deck({"y": 20, "text": "Start and end"}),
             permissions=CLIP) as pg:
        _open(pg)
        pg.click("#rbn-tab-home")
        pg.keyboard.press("Control+Home")
        for _ in range(5):
            pg.keyboard.press("ArrowRight")
        _clip(pg, "one\ntwo", "<p>one</p><p><b>two</b></p>")
        pg.click("#hm-paste")
        pg.wait_for_timeout(950)
        assert _words(pg) == "<p>Startone</p><p><b>two</b> and end</p>"
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(300)
        pg.keyboard.type("X")
        pg.wait_for_timeout(950)
        assert _words(pg) == "StartX and end"
        pg.keyboard.press("Control+z")
        pg.click("#hm-paste-caret")
        pg.click("#hm-paste-plain")
        pg.wait_for_timeout(950)
        assert _words(pg) == "Startone\ntwo and end"


def _put_caret(pg, word, at, to=None):
    """The caret at a letter of `word` in the open box, or a highlight."""
    pg.evaluate("""([w,a,b])=>{
      const t=document.createTreeWalker(document.activeElement,4);
      let n;while((n=t.nextNode())&&n.data.indexOf(w)<0);
      const k=n.data.indexOf(w);
      getSelection().setBaseAndExtent(n,k+a,n,k+(b==null?a:b))}""",
                [word, at, to])


def test_a_links_words_typed_over_are_still_the_link(browser, tmp_path):
    """All of them, whatever is typed; words typed or pasted beside a link
    are not its."""
    link = '<a href="https://example.org">%s</a>'
    see = "<p>See " + link + "%s for more</p>"
    with app(browser, tmp_path, _deck(
            {"y": 20, "text": "See the paper for more",
             "html": see % ("the paper", "")}), permissions=CLIP) as pg:
        _open(pg)
        _put_caret(pg, "the paper", 0, 9)
        pg.keyboard.type("Smith et al. 2020")
        pg.wait_for_timeout(950)
        assert _words(pg) == see % ("Smith et al. 2020", "")
        pg.keyboard.press("Control+z")
        assert pg.evaluate("String(getSelection())") == "the paper"
        pg.keyboard.press("Control+y")
        # its last letters put right, and the words after it
        pg.keyboard.press("Backspace")
        pg.keyboard.type("1 and two")
        pg.wait_for_timeout(950)
        assert _words(pg) == see % ("Smith et al. 2021", " and two")
        # beside it: typed, then pasted
        _put_caret(pg, "2021", 4)
        pg.keyboard.type("x")
        _clip(pg, "yz")
        _put_caret(pg, "2021", 4)
        pg.keyboard.press("Control+v")
        pg.wait_for_timeout(950)
        assert _words(pg) == see % ("Smith et al. 2021", "yzx and two")


def test_a_slip_put_right_keeps_the_run_it_is_all_of(browser, tmp_path):
    """The first word typed in a marker, a face, a word style or a link."""
    runs = ('<a href="https://example.org">%s</a>',
            '<span data-hl="1" style="background-color: rgb(255, 241, 118);'
            '">%s</span>',
            '<span data-font="serif" style="font-family: var(--serif);">%s'
            '</span>',
            '<span data-cs="term">%s</span>')
    with app(browser, tmp_path, _deck(*(
            {"y": 10 + 20 * i, "text": "See word here",
             "html": "<p>See " + r % "word" + " here</p>"}
            for i, r in enumerate(runs)))) as pg:
        for i, r in enumerate(runs):
            _open(pg, i)
            _put_caret(pg, "word", 0, 4)
            pg.keyboard.type("teh end")
            pg.wait_for_timeout(950)
            assert _words(pg, i) == "<p>See " + r % "the end" + " here</p>"
            pg.keyboard.press("Escape")
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(150)
