"""A logbook's lines joined, its tracked changes over several lines, and what
one press of undo takes back, in a browser.

Opt-in like the other browser suites: JUNOVIEW_BROWSER_TESTS=1.
"""

from __future__ import annotations

import base64
import re

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_equation_numbers_in_a_browser import _tab, open_file  # noqa: F401

FLOW = {"k": "text", "flow": 1, "x": 10, "y": 8, "w": 80, "h": 84}
PNG = ("data:image/png;base64," + base64.b64encode(base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGA"
    "WjR9awAAAABJRU5ErkJggg==")).decode())


def _words(paras):
    html = "".join(p if p.startswith("<p") else f"<p>{p}</p>" for p in paras)
    text = "\n".join(re.sub(r"<[^>]+>", "", p) for p in paras)
    return {"k": "text", "text": text, "html": html}


def _book(*paras, **more):
    """a logbook of these paragraphs, plain words or a whole <p>"""
    return {"kind": "logbook", "page": "a4p", "slides": [
        {"layout": "blank", "sid": "p1", "annots": [dict(FLOW)]}],
        "flow": _words(paras), **more}


def _sel(pg, i, o, j=None, k=None):
    """the caret, or a highlight, by paragraph and letter"""
    pg.evaluate("""([i,o,j,k]) => {
      const tx=document.querySelector('.lb-body.lb-live .lb-tx');
      if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
      tx.focus();
      const at=(n,o)=>{const p=tx.querySelectorAll('p')[n],
        w=document.createTreeWalker(p,4);let t=w.nextNode(),z=null;
        while(t){if(!t.parentNode.closest('.an-eqat')){z=t;
          if(o<=t.data.length) return [t,o];o-=t.data.length;}
          t=w.nextNode();}
        return z?[z,z.data.length]:[p,0];};
      const r=document.createRange();
      r.setStart(...at(i,o));r.setEnd(...at(j,k));
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""",
                [i, o, i if j is None else j, o if k is None else k])
    pg.wait_for_timeout(250)


def _click(pg, id_):
    pg.evaluate("i=>document.getElementById(i).click()", id_)
    pg.wait_for_timeout(500)


def _key(pg, k, wait=300):
    pg.keyboard.press(k)
    pg.wait_for_timeout(wait)


def _kept(pg):
    """the words the file holds for the first page's section, a paragraph a
    row: its style and its words, without who made a change and when (plain
    words are kept as text; a deletion is kept in pieces round a mark)"""
    pg.wait_for_timeout(1000)
    return pg.evaluate(r"""() => {const t=document.createElement('template'),
      p=SemApp.deckPres(),f=(p.flows||{})[p.slides[0].sec]||p.flow;
      if(!f.html) return f.text.split('\n').map(l=>'|'+l);
      t.innerHTML=f.html;
      return [...t.content.children].map(p=>(p.dataset.st||'')
        +(p.dataset.rc?'['+p.dataset.rc[0]+']':'')+'|'
        +p.innerHTML.replace(/\u200b/g,'')
          .replace(/ data-(t|a|fn|en)="[^"]*"/g,'')
          .replace(/<\/(ins|del)><\1>/g,''));}""")


LINES = ("First words", '<p data-st="h1">Big heading</p>', "After it", "Last")


@pytest.mark.parametrize("at, key, want", [
    ((1, 0), "Backspace", ["|First wordsBig heading", "|After it", "|Last"]),
    ((0, 11), "Delete", ["|First wordsBig heading", "|After it", "|Last"]),
    ((2, 0), "Backspace", ["|First words", "h1|Big headingAfter it", "|Last"]),
    ((0, 5, 1, 4), "Delete", ["|Firstheading", "|After it", "|Last"]),
    ((0, 5, 1, 4), "Control+x", ["|Firstheading", "|After it", "|Last"]),
    ((0, 5, 1, 4), "Q", ["|FirstQheading", "|After it", "|Last"]),
    # whole lines gone: the heading they ran up to is still a heading
    ((0, 0, 1, 0), "Delete", ["h1|Big heading", "|After it", "|Last"]),
    ((0, 0, 1, 4), "Delete", ["h1|heading", "|After it", "|Last"]),
])
def test_joined_lines_are_in_one_look(open_file, at, key, want):  # noqa: F811
    """the browser writes a heading's size on the words it moves into a plain
    line, and a plain line's on those it moves into a heading"""
    pg = open_file(_book(*LINES))
    was = _kept(pg)
    _sel(pg, *at)
    _key(pg, key)
    assert _kept(pg) == want
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-tx p "
                       "span[style]').length") == 0
    _key(pg, "Control+z")
    assert _kept(pg) == was


def test_a_look_put_on_the_words_stays_on_them_when_lines_join(
        open_file):  # noqa: F811
    pg = open_file(_book("Plain", '<p data-st="h1">Big <span style="color: '
                         'rgb(200, 0, 0);">red</span></p>'))
    _sel(pg, 1, 0)
    _key(pg, "Backspace")
    got = _kept(pg)
    assert len(got) == 1 and "color" in got[0] and "font-size" not in got[0]


def test_an_equations_number_stays_as_lines_are_added(
        open_file):  # noqa: F811
    pg = open_file(_book('<p data-eqn="1">$$E=mc^2$$</p>', "It follows"))
    no = ("getComputedStyle(document.querySelector('.lb-live .lb-tx "
          "p[data-eqn]')).getPropertyValue('--eqno')")
    _sel(pg, 1, 10)
    assert pg.evaluate(no) == '"(1)"'
    _key(pg, "Enter")
    pg.keyboard.type("so")
    pg.wait_for_timeout(500)
    assert pg.evaluate(no) == '"(1)"'


def test_each_press_of_undo_takes_back_a_step_beside_a_picture(
        open_file):  # noqa: F811
    """a redraw put the caret back and joined the pieces of a line with an
    equation: a step that undid nothing, on every second press"""
    book = _book("Words with $a=b$ in", '<p data-obj="pic1">\u200b</p>', "End")
    book["slides"][0]["annots"].append(
        {"k": "image", "x": 30, "y": 20, "w": 40, "h": 14, "src": PNG,
         "wrap": "inline", "oid": "pic1"})
    pg = open_file(book)
    seen = [_kept(pg)]
    _sel(pg, 0, 0)
    for word in ("one", "two", "three"):
        pg.keyboard.type(word)
        pg.wait_for_timeout(1000)
        _key(pg, "Enter", 1000)
        seen.append(_kept(pg))
    now, n = seen[-1], 0
    while now != seen[0] and n < 12:
        _key(pg, "Control+z", 200)
        n += 1
        got = _kept(pg)
        assert got != now, f"press {n} changed nothing"
        now = got
    assert now == seen[0]
    for _ in range(n):
        _key(pg, "Control+y", 200)
    assert _kept(pg) == seen[-1]


def test_a_page_break_is_one_step_with_a_page_on_its_side(
        open_file):  # noqa: F811
    book = _book("One two", "Three", sections={"side": {"name": "Side"}},
                 flows={"side": _words(["Wide"])},
                 lbsp={"side": {"pg": "a4l"}})
    book["slides"].append({"layout": "blank", "sid": "p2", "sec": "side",
                           "page": "a4l", "annots": [dict(FLOW)]})
    pg = open_file(book)
    n = "SemApp.deckPres().slides.map(s=>s.page||'')"
    assert pg.evaluate(n) == ["", "a4l"]
    _sel(pg, 0, 4)
    _key(pg, "Control+Enter", 900)
    assert _kept(pg) == ["|One ", "|two", "|Three"]
    assert pg.evaluate(n) == ["", "", "a4l"]
    _key(pg, "Control+z")
    assert _kept(pg) == ["|One two", "|Three"]
    assert pg.evaluate(n) == ["", "a4l"]


REPORT = ("Alpha beta", '<p data-st="h2">Middle</p>', "with $a=b$ in it",
          '<p data-list="bullet">item</p>', "Gamma delta", "End")


def test_a_deletion_over_several_lines_is_marked_and_settled(
        open_file):  # noqa: F811
    pg = open_file(_book(*REPORT, lbtrack=1))
    was = _kept(pg)
    _tab(pg, "lbreview")
    _sel(pg, 0, 6, 4, 6)
    _key(pg, "Delete")
    marked = _kept(pg)
    assert [r.split("|")[0] for r in marked] == ["", "h2[d]", "[d]", "[d]",
                                                 "[d]", ""]
    assert marked[0] == "|Alpha <del>beta</del>"
    # rejected, every line is as it was; and that is one step
    _click(pg, "lb-rejall")
    assert _kept(pg) == was
    _key(pg, "Control+z")
    assert _kept(pg) == marked
    # accepted, the lines are one, as they are with nothing tracked
    _click(pg, "lb-accall")
    assert _kept(pg) == ["|Alpha delta", "|End"]


def test_whole_lines_deleted_leave_no_empty_line_once_accepted(
        open_file):  # noqa: F811
    pg = open_file(_book(*REPORT, lbtrack=1))
    _tab(pg, "lbreview")
    _sel(pg, 0, 0, 1, 0)
    _key(pg, "Delete")
    _click(pg, "lb-accall")
    assert _kept(pg)[0] == "h2|Middle"


def test_enter_over_highlighted_words_keeps_them_struck_through(
        open_file):  # noqa: F811
    pg = open_file(_book(*REPORT, lbtrack=1))
    _tab(pg, "lbreview")
    was = _kept(pg)
    _sel(pg, 0, 0, 0, 6)
    _key(pg, "Enter")
    assert _kept(pg)[:2] == ["|<del>Alpha </del>", "[i]|beta"]
    _click(pg, "lb-rejall")
    assert _kept(pg) == was


def test_a_footnotes_mark_can_be_deleted_with_changes_tracked(
        open_file):  # noqa: F811
    pg = open_file(_book('Alpha<sup data-fn="n1">\u200b</sup> beta', lbtrack=1,
                         lbfn={"n1": {"t": "A note"}}))
    was = _kept(pg)
    _tab(pg, "lbreview")
    _sel(pg, 0, 7)
    _key(pg, "Backspace")        # the space
    _key(pg, "Backspace")        # the mark
    assert _kept(pg) == ["|Alpha<del><sup></sup> </del>beta"]
    _click(pg, "lb-rejall")
    assert _kept(pg) == was
    _key(pg, "Control+z")
    _click(pg, "lb-accall")
    assert _kept(pg) == ["|Alphabeta"]


@pytest.mark.parametrize("door", ["lb-fn", "lb-en"])
def test_a_note_put_in_is_a_change(open_file, door):  # noqa: F811
    pg = open_file(_book("Alpha beta", lbtrack=1))
    _tab(pg, "lbrefs")
    _sel(pg, 0, 5)
    _click(pg, door)
    _key(pg, "Escape")
    assert _kept(pg)[0] == "|Alpha<ins><sup></sup></ins> beta"


def test_a_source_added_leaves_the_caret_in_the_words(
        open_file):  # noqa: F811
    pg = open_file(_book("Alpha"))
    _tab(pg, "lbrefs")
    _sel(pg, 0, 5)
    pg.keyboard.type(" beta")
    pg.wait_for_timeout(1000)
    _click(pg, "ref-add")
    pg.fill("#src-title", "Sea ice")
    pg.fill("#src-author", "Smith, Jane")
    pg.fill("#src-year", "2020")
    _click(pg, "src-ok")
    assert pg.evaluate("document.getElementById('src-dlg').hidden")
    assert pg.evaluate("Object.keys(SemApp.deckPres().bib||{}).length") == 1
    pg.keyboard.type(" gamma")
    assert _kept(pg) == ["|Alpha beta gamma"]


def test_the_first_click_puts_the_caret_on_the_line_pressed(
        open_file):  # noqa: F811
    """an equation above is not set again yet as the words open"""
    pg = open_file(_book("$$E=mc^2$$", "Line one", "Line two", "Line three",
                         "Line four"))
    pg.add_style_tag(content='mjx-container[display="true"]{height:90px}')
    pg.wait_for_timeout(600)
    x, y = pg.evaluate("""() => {const r=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p')[2].getBoundingClientRect();
      return [r.left+20,r.top+r.height/2];}""")
    pg.mouse.click(x, y)
    pg.wait_for_timeout(500)
    assert pg.evaluate("getSelection().anchorNode.textContent") == "Line two"


DRAG = """() => {const w=document.createTreeWalker(
    document.querySelector('.lb-live .lb-tx'),4);let t;
  while((t=w.nextNode())&&!t.data.includes('Dragged'));
  const at=o=>{const r=document.createRange();r.setStart(t,o);r.collapse(true);
    const b=r.getBoundingClientRect();return [b.left+1,b.top+b.height/2];};
  return [...at(0),...at(12)];}"""


def test_a_drag_over_words_not_being_typed_in_highlights_them(
        open_file):  # noqa: F811
    """a picture was clicked, or Escape let go of the words: the next drag
    over them is a highlight, with no click needed first"""
    book = _book("Dragged over here", "Last words")
    book["slides"][0]["annots"].append(
        {"k": "image", "src": PNG, "x": 40, "y": 40, "w": 20, "h": 10,
         "wrap": "square"})
    pg = open_file(book)
    pic = pg.locator('.annot-layer .an-item[data-idx="1"]').bounding_box()
    pg.mouse.click(pic["x"] + pic["width"] / 2, pic["y"] + pic["height"] / 2)
    pg.wait_for_timeout(400)
    assert not pg.evaluate("document.querySelector('.lb-live .lb-tx')"
                           ".isContentEditable")
    x0, y0, x1, y1 = pg.evaluate(DRAG)
    pg.mouse.move(x0, y0)
    pg.mouse.down()
    pg.mouse.move(x1, y1, steps=10)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    assert pg.evaluate("String(getSelection())") == "Dragged over"
    pg.keyboard.type("Typed")
    assert _kept(pg) == ["|Typed here", "|Last words"]
