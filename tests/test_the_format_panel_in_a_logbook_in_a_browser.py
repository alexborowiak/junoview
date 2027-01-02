# ruff: noqa: F811
"""The Format panel beside a logbook's writing, in Chromium.

A logbook's words are one long text with an undo of their own, and a field
of the panel takes the focus from them. Here: the words highlighted stay the
ones a change is for, through a number typed, an undo pressed in its field
and a page added; each of those is one step; and a look put on every list or
every highlight of the file comes and goes as one.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import html
import re

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    open_deck,
)
from test_the_format_panel_in_a_browser import (
    PIC,
    _box,
    _drag,
    _keys,
    _mark,
    _open,
    _parts,
    _tile,
    _unfold,
)

COLUMN = ".lb-body.lb-live .lb-tx"
FRAME = {"k": "text", "flow": 1, "x": 10, "y": 8, "w": 80, "h": 84}


def _plain(h):
    return html.unescape(re.sub("<[^>]+>", "", h.replace("</p><p", "</p>\n<p")))


def _flow(h):
    f = {"k": "text", "text": _plain(h), "html": h}
    if re.fullmatch("(<p>[^<]*</p>)*", h):
        del f["html"]
    return f


def _page(*things, **more):
    return {"layout": "blank", "panes": [], "annots": [FRAME, *things], **more}


def _words(pg, para, start, end):
    """These letters of one paragraph highlighted, or a caret at `start`."""
    at = pg.evaluate("""([c,i])=>{const r=document.querySelectorAll(c+'>p')[i]
      .getBoundingClientRect();return [r.x+r.width*0.1,r.y+r.height/2];}""",
                     [COLUMN, para])
    pg.mouse.click(*at)
    pg.wait_for_timeout(250)
    pg.evaluate("""([c,i,a,b])=>{const p=document.querySelectorAll(c+'>p')[i],
        w=document.createTreeWalker(p,NodeFilter.SHOW_TEXT),
        r=document.createRange();let n,at=0,on=0;
      while(n=w.nextNode()){const l=n.length;
        if(!on&&a<=at+l){r.setStart(n,a-at);on=1;}
        if(b<=at+l){r.setEnd(n,b-at);break;}
        at+=l;}
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""",
                [COLUMN, para, start, end])
    pg.wait_for_timeout(250)


def _about(pg):
    """What the panel says its words are."""
    return pg.evaluate("document.querySelector('.fmp-sec[data-sec=words] "
                       ".fmp-note').textContent")


def _field(pg, sec, name):
    """Into a number field of the panel, its number highlighted."""
    at = _unfold(pg, sec)
    xy = pg.evaluate("""([at,name])=>{const f=[...document.querySelectorAll(
      at+' input')].find(e=>e.getAttribute('aria-label')===name);
      f.scrollIntoView({block:'center'});const r=f.getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2];}""", [at, name])
    pg.mouse.click(*xy, click_count=3)
    pg.wait_for_timeout(100)


def _written(pg, key=""):
    """The writing as the file has it, once a pause has put it there."""
    pg.wait_for_timeout(1000)
    f = pg.evaluate("k=>{const p=SemApp.deckPres();"
                    "return k?p.flows[k]:p.flow;}", key)
    return f.get("html") or f["text"]


def test_an_undo_pressed_in_a_field_keeps_the_words(open_deck):
    """A number typed for some words, taken back while still in the field:
    the panel is about the same words, and the next number is theirs."""
    pg = open_deck([_page(PIC)], more={
        "kind": "logbook", "page": "a4p",
        "flow": _flow("<p>Plain words, and some more.</p><p>A second.</p>")})
    _words(pg, 0, 0, 5)
    _open(pg)
    assert _about(pg) == "For “Plain”"
    was = _written(pg)
    _field(pg, "words", "Size of the words, in points")
    pg.keyboard.type("19")
    _keys(pg, "Enter")
    big = _written(pg)
    assert re.search("<span style=\"font-size[^>]*>Plain</span> words", big)
    _keys(pg, "Control+z")
    assert _written(pg) == was
    assert _about(pg) == "For “Plain”"
    assert _parts(pg)[:2] == ["words", "para"] and "fill" not in _parts(pg)
    _keys(pg, "Control+y")
    assert _written(pg) == big
    _keys(pg, "Control+z")
    _tile(pg, "words", "Bold")
    assert "<b>Plain</b> words" in _written(pg)
    _keys(pg, "Control+z")
    assert _written(pg) == was


def test_the_word_the_caret_is_in(open_deck):
    """With a caret alone the panel names the word it is in, and that word
    is the one made bold."""
    pg = open_deck([_page(PIC)], more={
        "kind": "logbook", "page": "a4p",
        "flow": _flow("<p>Plain words, and some more.</p>")})
    _words(pg, 0, 8, 8)
    _open(pg)
    assert _about(pg) == "For “words”"
    _tile(pg, "words", "Bold")
    assert "Plain <b>words</b>, and" in _written(pg)
    assert pg.evaluate("getSelection().isCollapsed")
    _keys(pg, "Control+z")
    assert "<b>" not in _written(pg)


def test_the_points_come_first_in_a_list(open_deck):
    """The panel is about the paragraph the caret is in: its points are first
    in a list, and its words anywhere else."""
    pg = open_deck([_page(PIC)], more={
        "kind": "logbook", "page": "a4p",
        "flow": _flow('<p>Plain words.</p><p data-list="bullet">A point</p>'
                      '<p data-list="bullet">Another</p>')})
    _words(pg, 1, 2, 2)
    _open(pg)
    assert _parts(pg)[:2] == ["list", "words"]
    _words(pg, 0, 2, 2)
    assert _parts(pg)[0] == "words"
    _words(pg, 2, 2, 2)
    assert _parts(pg)[:2] == ["list", "words"]


def test_the_words_are_there_again_for_the_ribbon(open_deck):
    """A slider takes the focus; the ribbon's Bold, pressed next, is for the
    words that were highlighted, and so is the key after Escape."""
    pg = open_deck([_page(PIC)], more={
        "kind": "logbook", "page": "a4p",
        "flow": _flow("<p>Plain words, and some more.</p>")})
    _words(pg, 0, 6, 11)
    _open(pg)
    _drag(pg, "words", "Size of the words", 0.3)
    assert pg.evaluate("document.activeElement.type") == "range"
    pg.click("#fmt-bold")
    assert pg.evaluate("getSelection().toString()") == "words"
    assert "<b>words</b></span>, and" in _written(pg)
    _drag(pg, "words", "Size of the words", 0.1)
    _keys(pg, "Escape")
    assert pg.evaluate("getSelection().toString()") == "words"
    pg.keyboard.type("letters")
    assert _plain(_written(pg)) == "Plain letters, and some more."


def test_a_size_that_needs_another_page(open_deck):
    """Words made so large that the writing takes more pages: the page is
    drawn again under the slider, which goes on with the same words."""
    line = "A paragraph that says nothing in particular. " * 9
    many = "".join(f"<p>{i} {line.strip()}</p>" for i in range(12))
    pg = open_deck([_page(PIC)], more={"kind": "logbook", "page": "a4p",
                                       "flow": _flow(many)})
    pages = "SemApp.deckPres().slides.length"
    had = pg.evaluate(pages)
    _words(pg, 0, 0, 200)
    _open(pg)
    about = _about(pg)
    was = _written(pg)
    _drag(pg, "words", "Size of the words", 0.9)
    pg.wait_for_timeout(700)
    assert pg.evaluate(pages) > had
    assert _about(pg) == about
    assert "font-size" in _written(pg)
    _keys(pg, "Control+z")
    pg.wait_for_timeout(700)
    assert _written(pg) == was
    assert pg.evaluate(pages) == had


STAR = ' data-lc="#d62828" data-lm="★"'
WAVE = "{&quot;k&quot;:&quot;wave&quot;,&quot;c&quot;:&quot;#d62828&quot;}"
PEN = "{&quot;k&quot;:&quot;pen&quot;,&quot;c&quot;:&quot;#ffe066&quot;}"


def _marked(style, words):
    return (f'<span data-hl="1" data-hs="{style}" '
            f'style="background-color:#ffe066">{words}</span>')


def _every():
    """Two sections and a text box, a list and a highlight in each."""
    one = (f'<p data-list="bullet"{STAR}>starred</p><p>Between</p>'
           '<p data-list="bullet">plain</p><p data-list="number">first</p>'
           f"<p>An {_marked(WAVE, 'underlined')} word</p>")
    two = ('<p data-list="bullet">far</p>'
           f"<p>a {_marked(PEN, 'pen')} mark</p>")
    box = ('<p data-list="bullet">boxed</p>'
           f"<p>a {_marked(PEN, 'boxed')} mark</p>")
    return [
        _page(PIC, _box(60, _plain(box), html=box), sec="s1"),
        _page(sec="s2"),
    ], {"kind": "logbook", "page": "a4p",
        "sections": {"s1": {"name": "One"}, "s2": {"name": "Two"}},
        "flows": {"s1": _flow(one), "s2": _flow(two)}}


def _all(pg):
    """Every text of the file in one string, but for the browser's spelling
    of a style."""
    _written(pg, "s1")
    return re.sub(' style="[^"]*"', "", "\n".join(pg.evaluate(
        "(p=>[p.flows.s1.html,p.flows.s2.html].concat(p.slides.map(s=>"
        "s.annots.filter(a=>a.k==='text'&&!a.flow).map(a=>a.html)).flat()))"
        "(SemApp.deckPres())")))


def test_a_look_on_every_list_is_one_step(open_deck):
    """The list the caret is in gives its look to the others of its kind: in
    the writing, in the other section and in a text box. One undo."""
    slides, more = _every()
    pg = open_deck(slides, more=more)
    _words(pg, 0, 2, 2)
    _open(pg)
    was = _all(pg)
    assert was.count("★") == 1
    _tile(pg, "list", "Use on every list")
    now = _all(pg)
    assert now.count("★") == 4
    assert '<p data-list="number">first</p>' in now
    _keys(pg, "Control+z")
    assert _all(pg) == was
    _keys(pg, "Control+y")
    assert _all(pg) == now
    _tile(pg, "list", "Use on every list")
    assert pg.text_content("#deck-toast").startswith(
        "Every list of dots has this look already")


def test_a_style_on_every_highlight_is_one_step(open_deck):
    slides, more = _every()
    pg = open_deck(slides, more=more)
    _words(pg, 4, 6, 6)
    _open(pg)
    was = _all(pg)
    assert was.count("wave") == 1 and was.count("pen&quot;") == 2
    _tile(pg, "highlight", "Use on every highlight")
    now = _all(pg)
    assert now.count("&quot;wave&quot;") == 3
    _keys(pg, "Control+z")
    assert _all(pg) == was


def test_on_a_slide_it_is_one_step_too(open_deck):
    """With a text box open on a slide, its own undo takes the look back from
    the others with it."""
    star = f'<p data-list="bullet"{STAR}>starred</p><p data-list="bullet">b</p>'
    plain = '<p data-list="bullet">plain</p>'
    pg = open_deck([
        {"layout": "blank", "annots": [
            _box(6, _plain(star), html=star), _box(40, "plain", html=plain),
            PIC]},
        {"layout": "blank", "annots": [_box(6, "plain", html=plain)]}])
    _mark(pg, 0, 1, 4)
    _open(pg)
    said = ("SemApp.deckPres().slides.map(s=>s.annots.map(a=>a.html||''))"
            ".flat().join('')")
    was = pg.evaluate(said)
    _tile(pg, "list", "Use on every list")
    assert pg.evaluate(said).count("★") == 4
    assert pg.evaluate("getSelection().toString()") == "tar"
    _keys(pg, "Control+z")
    assert pg.evaluate(said) == was


def _row(*cells, head=False):
    at = ' data-tbl="t1" data-cw="2,1,1"' + (' data-th="1"' if head else "")
    return (f'<p{at} data-ts="rows">'
            + "".join(f'<span data-td="1">{c}</span>' for c in cells) + "</p>")


def _table(open_deck):
    """A table of three columns in the writing, and a page that shows it."""
    return open_deck([_page(PIC)], more={
        "kind": "logbook", "page": "a4p",
        "flow": _flow("<p>Before</p>" + _row("Station", "Depth", "Temp", head=1)
                      + _row("One", "12", "3.4") + _row("Two", "15", "3.1")
                      + "<p>After</p>")})


def _cells(pg, one, last=None):
    """The caret in the cell that says `one`, or the highlight dragged from
    it to the cell that says `last`."""
    a, b = pg.evaluate("""([c,l])=>l.map(w=>{const e=[...document
      .querySelectorAll(c+' span[data-td]')].find(e=>e.textContent===w)
      .getBoundingClientRect();return [e.x+e.width/2,e.y+e.height/2];})""",
                       [COLUMN, [one, last or one]])
    pg.mouse.move(*a)
    pg.mouse.down()
    if last:
        pg.mouse.move(*b, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(300)


def _rows(pg):
    """The table as the file has it: each row's cells."""
    return [re.findall(r'<span data-td="1"([^>]*)>(.*?)</span>(?=<span data-td'
                       r'|$)', r)
            for r in re.findall("<p[^>]*data-tbl[^>]*>(.*?)</p>",
                                _written(pg))]


def test_a_change_is_for_the_cells_chosen(open_deck):
    """Two columns of two rows highlighted: the third column is between them
    in the text and is left as it was."""
    pg = _table(open_deck)
    _cells(pg, "One", "15")
    _open(pg)
    assert _about(pg) == "For the words in the cells chosen"
    was = _written(pg)
    _tile(pg, "words", "Italic")
    _drag(pg, "words", "Size of the words", 0.5)
    _tile(pg, "para", "Right")
    rows = _rows(pg)
    for r in rows[1:]:
        assert all("<i>" in h and "font-size" in h and 'data-ca="r"' in at
                   for at, h in r[:2])
    assert rows[1][2] == ("", "3.4") and rows[2][2] == ("", "3.1")
    assert [h for at, h in rows[0]] == ["Station", "Depth", "Temp"]
    _keys(pg, "Control+z", 3)
    assert _written(pg) == was


def test_a_table_has_its_own_parts(open_deck):
    """The cells and the table, each control one step: a fill, lines round
    the cells and how thick they are, a column's width, the table's look."""
    pg = _table(open_deck)
    _cells(pg, "One", "15")
    _open(pg)
    was = _written(pg)
    parts = _parts(pg)
    assert parts[:3] == ["lbcells", "lbtable", "words"]
    assert pg.text_content('.fmp-sec[data-sec="lbcells"] .fmp-h') == "4 cells"
    _tile(pg, "lbcells", "None")
    _tile(pg, "lbcells", "Around")
    _drag(pg, "lbcells", "Thickness of the lines", 0.5)
    rows = _rows(pg)
    thick = re.search(r"l([\d.]+)", rows[1][0][0]).group(1)
    assert float(thick) > 2
    assert rows[1][0][0].split('"')[1] == f"t{thick} r0 b0 l{thick}"
    assert rows[2][1][0].split('"')[1] == f"t0 r{thick} b{thick} l0"
    # the cell beside them has the same line, as it is one
    assert rows[1][2][0].split('"')[1] == f"l{thick}"
    assert 'data-cw="2,1,1"' in _written(pg)
    _drag(pg, "lbcells", "Height of the row", 0.5)
    assert _written(pg).count("data-rh=") == 2
    _tile(pg, "lbtable", "Three lines")
    _tile(pg, "lbtable", "All the same")
    now = _written(pg)
    assert 'data-ts="lines"' in now and 'data-cw="1,1,1"' in now
    _keys(pg, "Control+z", 6)
    assert _written(pg) == was


def test_bullet_options_in_a_cell(open_deck):
    """The list menu's last row, in a table's cell: the points are made, and
    the panel has their part. Asked for again, they stay."""
    pg = _table(open_deck)
    _cells(pg, "Two")
    for _ in range(2):
        pg.evaluate("document.querySelector('#fmt-bullets-menu .ls-more')"
                    ".click()")
        pg.wait_for_timeout(400)
        assert ('<span data-tp="1" data-list="bullet">Two</span>'
                in _written(pg))
    assert "list" not in _parts(pg)
    _tile(pg, "lbpoints", "✓")
    assert 'data-list="check">Two' in _written(pg)
    _tile(pg, "lbpoints", "None")
    assert "data-list" not in _written(pg)
