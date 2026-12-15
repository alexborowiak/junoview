"""A logbook table's rows, in a real Chromium.

A row's height set in millimetres (at least or exactly) and by dragging the
line under it, each one Ctrl+Z step; a row taller than a page continuing over
the next without hanging the tab; a cell's paragraphs and lists, typed and
from a Word file; rows and columns inserted and deleted with changes tracked,
accepted and rejected; and the Word file, out and back.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import os
import time
import zipfile

import pytest

import test_logbook_tables_in_a_browser as _tables
import test_logbook_word_features_in_a_browser as _word
from test_logbook_letters_in_a_browser import _import
from test_logbook_word_features_in_a_browser import _new_logbook
from test_word_fonts_links_and_styles_in_a_browser import _docx, _p, _run

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

ROWS = [["Run", "Notes", "n"], ["a1", "first", "12"], ["a2", "35.1", "240"]]
HEIGHTS = """() => [...document.querySelectorAll(
  '.lb-live .lb-tx p[data-tbl]')].map(p=>{
  const k=document.querySelector('.lb-live')._lb.k;
  return [Math.round(p.getBoundingClientRect().height/k*10)/10,
    p.getAttribute('data-rh')]})"""
CELL = """(rc) => document.querySelectorAll('.lb-live .lb-tx p[data-tbl]')[rc[0]]
  .children[rc[1]].innerHTML.replace(/ style="[^"]*"/g,'')"""
MARKS = """() => [...document.querySelectorAll('.lb-live .lb-tx p[data-tbl]')].map(p=>
  [(p.getAttribute('data-rc')||'').charAt(0)].concat([...p.children].map(c=>
    (c.getAttribute('data-cc')||'').charAt(0)+':'+c.innerText.trim())))"""
# a row too tall for a page: where each cell's lines are, and any in the gap
SPLIT = """() => {const d2=document.querySelector('.lb-body.lb-live'),c=d2._lb,
  t=d2.querySelector('.lb-tx'),T=t.getBoundingClientRect().top,gap=[],r=document.createRange();
  for(const cell of t.querySelectorAll('p[data-rsp]>span[data-td]')){
    const w=document.createTreeWalker(cell,4);let n;
    while((n=w.nextNode())) {r.selectNodeContents(n);
    for(const q of r.getClientRects()){
      if(!q.height) continue;
      const a=(q.top-T)/c.k,b=(q.bottom-T)/c.k,pg=Math.floor((a+0.5)/c.pitch);
      if(b-pg*c.pitch>c.bh+1) gap.push([Math.round(a),Math.round(b)]);
    }}
  }
  return {rsp:t.querySelectorAll('p[data-rsp]').length,gap:gap,
    n:SemApp.deckPres().slides.length,
    tops:[...t.querySelectorAll('p[data-rsp]>span[data-td]')].map(e=>
      Math.round(e.getBoundingClientRect().top-T))};}"""


def _tc(inner):
    return f'<w:tc><w:tcPr><w:tcW w:w="3000" w:type="dxa"/></w:tcPr>{inner}</w:tc>'


def test_a_row_taller_than_a_page_goes_on_over_the_next(page, tmp_path):
    pg, ctx, _ = page
    tall = "".join(_p(_run(f"Line {i} of the tall cell")) for i in range(70))
    body = (_p(_run("Before the table."))
            + '<w:tbl><w:tblPr/><w:tblGrid><w:gridCol w:w="3000"/>'
            '<w:gridCol w:w="3000"/><w:gridCol w:w="3000"/></w:tblGrid>'
            + "<w:tr><w:trPr><w:tblHeader/></w:trPr>" + _tc(_p(_run("Head A")))
            + _tc(_p(_run("Head B"))) + _tc(_p(_run("Head C"))) + "</w:tr>"
            + "<w:tr>" + _tc(tall) + _tc(_p(_run("Short words")))
            + _tc("".join(_p(_run(f"c{i}")) for i in range(40))) + "</w:tr>"
            + "<w:tr>" + _tc(_p(_run("After"))) + _tc(_p(_run("row")))
            + _tc(_p(_run("x"))) + "</w:tr></w:tbl>" + _p(_run("After the table.")))
    _import(pg, _docx(body))
    time.sleep(1.5)
    got = pg.evaluate(SPLIT)
    # it came in as paragraphs, it is on two pages and no more, its cells are
    # side by side, and no line of theirs is between two pages
    html = pg.evaluate("SemApp.deckPres().flow.html")
    assert html.count('<span data-tp="1">Line ') == 70
    assert "Line 0 of the tall cell<br>" not in html
    assert got["rsp"] == 1 and got["n"] == 2 and not got["gap"], got
    assert len(set(got["tops"])) == 1, got
    time.sleep(1.5)
    assert pg.evaluate("SemApp.deckPres().slides.length") == 2
    # the header again at the top of the next page
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-ths').length") == 1
    # typing in it keeps its cells beside each other
    pg.evaluate("""() => {
      const c=document.querySelector('.lb-live p[data-rsp]>span');
      const tx=document.querySelector('.lb-live .lb-tx');
      if(!tx.isContentEditable) tx._beginEdit();
      tx.focus();const r=document.createRange();r.selectNodeContents(c);
      r.collapse(true);
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""")
    pg.keyboard.type("More words ")
    time.sleep(1.2)
    got = pg.evaluate(SPLIT)
    assert got["rsp"] == 1 and not got["gap"] and len(set(got["tops"])) == 1, got
    # printed: each page its own part of the row
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = tmp_path / "Tall.html"
    dst.write_bytes(open(dl.value.path(), "rb").read())
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    p2.wait_for_function("document.querySelectorAll('.print-page').length>=2",
                         timeout=20000)
    time.sleep(1.5)
    seen = p2.evaluate("""() => [...document.querySelectorAll('.print-page')].map(pp=>{
      const b=pp.querySelector('.lb-body').getBoundingClientRect(),
        r=document.createRange(),out=[];
      for(const cell of pp.querySelectorAll('p[data-rsp]>span[data-td]:first-child')){
        const w=document.createTreeWalker(cell,4);let n;
        while((n=w.nextNode())){r.selectNodeContents(n);
          for(const q of r.getClientRects())
            if(q.height&&q.bottom>b.top&&q.top<b.bottom)
              out.push(q.bottom<=b.bottom+1);}
      }
      return out;})""")
    p2.close()
    assert len(seen) == 2 and all(seen[0]) and all(seen[1]), seen
    assert len(seen[0]) > 20 and len(seen[1]) > 20, [len(s) for s in seen]


def test_a_rows_height_in_millimetres_and_by_its_line(page):
    pg, _, _ = page
    _new_logbook(pg)
    _tables._table(pg, ROWS)
    was = pg.evaluate(HEIGHTS)
    assert [h[1] for h in was] == [None, None, None]
    # Table > Row height, typed: at least 20 mm
    _tables._cells(pg, 1, 0)
    pg.evaluate("document.getElementById('lb-tbl-height').click()")
    time.sleep(0.4)
    assert pg.evaluate("document.activeElement.id") == "lb-tblh-mm"
    pg.keyboard.press("Control+a")
    pg.keyboard.type("20")
    pg.keyboard.press("Enter")
    time.sleep(0.6)
    got = pg.evaluate(HEIGHTS)
    assert got[1] == [75.6, "a56.7"], got
    # exactly 5 mm: shorter than its words, which are cut off
    _tables._cells(pg, 2, 1)
    pg.keyboard.type("words that go on and on to fill the cell well past one line ")
    pg.evaluate("document.getElementById('lb-tbl-height').click()")
    time.sleep(0.4)
    pg.evaluate("""() => {const s=document.getElementById('lb-tblh-rule');s.value='x';
      document.getElementById('lb-tblh-mm').value='5';
      s.dispatchEvent(new Event('change',{bubbles:true}));}""")
    time.sleep(0.6)
    assert pg.evaluate(HEIGHTS)[2] == [18.9, "x14.2"]
    assert pg.evaluate("getComputedStyle(document.querySelectorAll("
                       "'.lb-live .lb-tx p[data-tbl]')[2].children[1])"
                       ".overflow") == "clip"
    # the line under the first row, dragged down 40 px
    at = pg.evaluate("""() => {const p=document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]')[0],
      b=p.getBoundingClientRect();return [b.left+b.width*0.3,b.bottom];}""")
    pg.mouse.move(at[0], at[1] - 8)
    pg.mouse.move(at[0], at[1], steps=2)
    time.sleep(0.2)
    assert pg.evaluate("getComputedStyle(document.querySelector("
                       "'.lb-live .lb-tx p[data-tbl] span')).cursor") == "row-resize"
    pg.mouse.down()
    pg.mouse.move(at[0] + 2, at[1] + 20, steps=3)
    pg.mouse.move(at[0] + 2, at[1] + 40, steps=3)
    time.sleep(0.2)
    # laid out as it moves, the line shown, nothing written yet
    k = pg.evaluate("document.querySelector('.lb-live')._lb.k")
    mid = pg.evaluate(HEIGHTS)
    assert abs(mid[0][0] - (was[0][0] + 40 / k)) < 1.5 and mid[0][1] is None, mid
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-rowline').length") == 1
    pg.mouse.up()
    time.sleep(0.6)
    now = pg.evaluate(HEIGHTS)
    assert now[0][1].startswith("a"), now
    assert abs(float(now[0][1][1:]) - now[0][0] * 0.75) < 0.2, now
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-rowline').length") == 0
    _tables._undo(pg)
    assert pg.evaluate(HEIGHTS)[0] == was[0]
    pg.keyboard.press("Control+y")
    time.sleep(0.3)
    assert pg.evaluate(HEIGHTS)[0] == now[0]
    # Escape puts the line back
    now_bottom = pg.evaluate("document.querySelectorAll("
                             "'.lb-live .lb-tx p[data-tbl]')[0]"
                             ".getBoundingClientRect().bottom")
    pg.mouse.move(at[0], now_bottom - 8)
    pg.mouse.move(at[0], now_bottom, steps=2)
    time.sleep(0.2)
    pg.mouse.down()
    pg.mouse.move(at[0], now_bottom + 30, steps=3)
    pg.keyboard.press("Escape")
    pg.mouse.up()
    time.sleep(0.4)
    assert pg.evaluate(HEIGHTS)[0] == now[0]
    # a row put in under one is as tall
    _tables._cells(pg, 1, 0)
    _tables._op(pg, "row-below")
    assert pg.evaluate(HEIGHTS)[2] == [75.6, "a56.7"]
    # as tall as its words again
    _tables._cells(pg, 1, 0)
    pg.evaluate("document.getElementById('lb-tbl-height').click()")
    time.sleep(0.3)
    pg.evaluate("document.getElementById('lb-tblh-auto').click()")
    time.sleep(0.4)
    assert pg.evaluate(HEIGHTS)[1][1] is None
    assert 'data-rh="x14.2"' in _tables._html(pg)


def test_a_cells_paragraphs_and_lists(page, tmp_path):
    pg, _, _ = page
    _new_logbook(pg)
    _tables._table(pg, ROWS)
    _tables._cells(pg, 1, 1)
    pg.keyboard.press("End")
    pg.evaluate("document.getElementById('fmt-bullets').click()")
    time.sleep(0.4)
    assert pg.evaluate(CELL, [1, 1]) == \
        '<span data-tp="1" data-list="bullet">first</span>'
    assert pg.evaluate("document.getElementById('fmt-bullets')"
                       ".getAttribute('aria-pressed')") == "true"
    pg.keyboard.press("End")
    for w in ("second", "third"):
        pg.keyboard.press("Enter")
        pg.keyboard.type(w)
    # Enter on an empty item ends the list
    pg.keyboard.press("Enter")
    pg.keyboard.press("Enter")
    pg.keyboard.type("after")
    time.sleep(0.3)
    b = '<span data-tp="1" data-list="bullet">'
    assert pg.evaluate(CELL, [1, 1]) == (
        f'{b}first</span>{b}second</span>{b}third</span>'
        '<span data-tp="1">after</span>')
    # Backspace at its start joins it to the item above; one undo
    pg.keyboard.press("Home")
    pg.keyboard.press("Backspace")
    time.sleep(0.2)
    assert pg.evaluate(CELL, [1, 1]).endswith(f"{b}thirdafter</span>")
    _tables._undo(pg)
    assert pg.evaluate(CELL, [1, 1]).endswith('<span data-tp="1">after</span>')
    # ...and at an item's start, its marker goes first
    pg.evaluate("""() => {const t=document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]')[1].children[1].children[1],
      r=document.createRange();r.setStart(t.firstChild,0);
      r.collapse(true);const s=getSelection();s.removeAllRanges();s.addRange(r);}""")
    pg.keyboard.press("Backspace")
    time.sleep(0.2)
    assert '<span data-tp="1">second</span>' in pg.evaluate(CELL, [1, 1])
    _tables._undo(pg)
    # numbering and a level: each level counts on its own, in its own marker
    _tables._cells(pg, 2, 1)
    pg.evaluate("document.getElementById('fmt-numbers').click()")
    time.sleep(0.3)
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.keyboard.type("two")
    pg.keyboard.press("Enter")
    pg.keyboard.type("two a")
    pg.evaluate("document.getElementById('fmt-indent').click()")
    time.sleep(0.3)
    pg.keyboard.press("Enter")
    pg.keyboard.type("two b")
    time.sleep(0.4)
    marks = pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-live p[data-tbl]:nth-of-type(3) span[data-tp][data-list]')].map(e=>
      [getComputedStyle(e).listStyleType,e.style.getPropertyValue('--tpn')])""")
    assert marks == [["decimal", "1"], ["decimal", "2"], ["lower-alpha", "1"],
                     ["lower-alpha", "2"]], marks
    assert pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]')][2].children[1].innerText""").split(
        "\n") == ["35.1", "two", "two a", "two b"]
    html = _tables._html(pg)
    # the Word file has them as paragraphs and lists, and they come back
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    path = tmp_path / "t.docx"
    path.write_bytes(open(dl.value.path(), "rb").read())
    doc = zipfile.ZipFile(path).read("word/document.xml").decode()
    assert doc.count('<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>') == 3
    assert doc.count('<w:numPr><w:ilvl w:val="1"/>') == 2
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(path.read_bytes()).decode())
    pg.wait_for_function("SemApp.deckPres().name==='roundtrip'", timeout=20000)
    time.sleep(2)
    back = pg.evaluate("SemApp.deckPres().flow.html")
    for bit in ('data-tp="1"', 'data-list="bullet"', 'data-list="number"',
                'data-lvl="1"'):
        assert back.count(bit) == html.count(bit), (bit, back)


def test_rows_and_columns_with_changes_tracked(page, tmp_path):
    pg, _, _ = page
    _new_logbook(pg)
    _tables._table(pg, ROWS)
    pg.evaluate("document.getElementById('lb-track').click()")
    time.sleep(0.3)
    _tables._cells(pg, 1, 0)
    _tables._op(pg, "row-below")
    pg.keyboard.type("new")
    _tables._cells(pg, 3, 0)
    _tables._op(pg, "row-del")
    _tables._cells(pg, 0, 1)
    _tables._op(pg, "col-right")
    _tables._cells(pg, 0, 0)
    _tables._op(pg, "col-del")
    time.sleep(0.3)
    marked = [["", "d:Run", ":Notes", "i:", ":n"], ["", "d:a1", ":first", "i:", ":12"],
              ["i", "d:new", ":", "i:", ":"], ["d", "d:a2", ":35.1", "i:", ":240"]]
    assert pg.evaluate(MARKS) == marked
    # a row of one's own still marked as put in simply goes; one undo
    _tables._cells(pg, 2, 1)
    _tables._op(pg, "row-del")
    assert len(pg.evaluate(MARKS)) == 3
    _tables._undo(pg)
    assert pg.evaluate(MARKS) == marked
    # drawn as changes, the cells' lines in their own colour
    look = pg.evaluate("""() => {const ps=document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]'),
      a=getComputedStyle(ps[2].children[1]),b=getComputedStyle(ps[3].children[1]);
      return [a.webkitTextFillColor,b.webkitTextFillColor,b.textDecorationLine,
        a.color===getComputedStyle(ps[0].children[1]).color];}""")
    assert look == ["rgb(26, 127, 55)", "rgb(179, 38, 30)", "line-through", True], look
    html = _tables._html(pg)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    path = tmp_path / "t.docx"
    path.write_bytes(open(dl.value.path(), "rb").read())
    doc = zipfile.ZipFile(path).read("word/document.xml").decode()
    assert doc.count("<w:trPr><w:cantSplit/><w:ins ") == 1
    assert doc.count("<w:trPr><w:cantSplit/><w:del ") == 1
    assert doc.count("<w:cellIns ") == 4 and doc.count("<w:cellDel ") == 4
    # Accept on the column put in, then Reject all
    _tables._cells(pg, 0, 2)
    pg.evaluate("document.getElementById('lb-accept').click()")
    time.sleep(0.4)
    assert [r[3] for r in pg.evaluate(MARKS)] == [":", ":", ":", ":"]
    pg.evaluate("document.getElementById('lb-rejall').click()")
    time.sleep(0.5)
    assert pg.evaluate(MARKS) == [["", ":Run", ":Notes", ":", ":n"],
                                  ["", ":a1", ":first", ":", ":12"],
                                  ["", ":a2", ":35.1", ":", ":240"]]
    # the Word file's marks come back as they went
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(path.read_bytes()).decode())
    pg.wait_for_function("SemApp.deckPres().name==='roundtrip'", timeout=20000)
    time.sleep(2)
    assert pg.evaluate(MARKS) == marked
    back = pg.evaluate("SemApp.deckPres().flow.html")
    for bit in ('data-rc="i', 'data-rc="d', 'data-cc="i', 'data-cc="d'):
        assert back.count(bit) == html.count(bit), bit
