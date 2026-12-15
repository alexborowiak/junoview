"""A logbook's tables have merged cells, borders and shading, and can be
sorted.

Driven in a real Chromium through the Table tab and the right-click menu:
cells merged across and down and split again, rows and columns inserted and
removed, each one Ctrl+Z step; a look, shading, borders and alignment as
drawn; sorted rows; a merged cell's rows kept on one page and the header row
repeated on every page; cell contents kept as one cell; and a Word file, out
and back.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import json
import os
import re
import time
import zipfile

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_word_features_in_a_browser import _new_logbook

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

SHAPE = """() => [...document.querySelectorAll('.lb-live .lb-tx p[data-tbl]')]
  .map(p=>[...p.children].map(s=>(s.dataset.cv?'x':s.innerText.trim().replace(/\\n/g,'/'))
   +(s.dataset.gc?'>'+s.dataset.gc:'')+(s.dataset.gr?'v'+s.dataset.gr:'')).join('|'))"""


def _shape(pg):
    return pg.evaluate(SHAPE)


def _table(pg, rows):
    pg.evaluate("document.getElementById('lb-tbl').click()")
    time.sleep(0.3)
    pg.evaluate("document.querySelector('#lb-tbl-menu .lb-tblg-c"
                f"[data-r=\"{len(rows)}\"][data-c=\"{len(rows[0])}\"]').click()")
    time.sleep(0.5)
    for i, r in enumerate(rows):
        for j, t in enumerate(r):
            if t:
                pg.keyboard.type(t, delay=0)
            if (i, j) != (len(rows) - 1, len(r) - 1):
                pg.keyboard.press("Tab")
    time.sleep(0.4)


def _cells(pg, r0, c0, r1=None, c1=None):
    """the caret in a cell, or a highlight from one cell to another"""
    pg.evaluate("""([a,b,c,d]) => {const ps=[...document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]')],A=ps[a].children[b],
      tx=document.querySelector('.lb-live .lb-tx');
      if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();tx.focus();
      const r=document.createRange();
      if(c===null){r.selectNodeContents(A);r.collapse(true);}
      else {const B=ps[c].children[d];r.setStart(A,0);
        r.setEnd(B,B.childNodes.length);}
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""",
                [r0, c0, r1, c1])
    time.sleep(0.25)


def _op(pg, op):
    pg.evaluate(f"document.querySelector('.lb-tbl-tool[data-op=\"{op}\"]').click()")
    time.sleep(0.35)


def _menu(pg, button, pick):
    pg.evaluate(f"document.getElementById('{button}').click()")
    time.sleep(0.35)
    pg.evaluate(f"document.querySelector('{pick}').click()")
    time.sleep(0.35)


def _undo(pg, n=1):
    for _ in range(n):
        pg.keyboard.press("Control+z")
        time.sleep(0.15)


def _html(pg):
    time.sleep(1.2)
    return pg.evaluate("SemApp.deckPres().flow.html")


def _open(pg, tmp_path, name, html):
    f = tmp_path / f"{name}.junoview"
    f.write_text(json.dumps({"junoview": 1, "presentations": [
        {"name": name, "kind": "logbook", "page": "a4p",
         "flow": {"k": "text", "text": "x", "html": html},
         "slides": [{"layout": "blank", "panes": [], "annots": [
             {"k": "text", "flow": 1, "x": 12, "y": 8.55, "w": 76, "h": 0,
              "fh": 82.9, "text": ""}]}]}]}), encoding="utf-8")
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(f))
    pg.wait_for_function(f"SemApp.deckPres()&&SemApp.deckPres().name==='{name}'"
                         "&&!!document.querySelector('.lb-body.lb-live .lb-tx p')",
                         timeout=20000)
    time.sleep(2.5)


BODY = [["Station", "Depth", "Temp", "Notes"], ["B", "10", "4.2", "x"],
        ["A", "2", "11", "y"], ["C", "1,000", "-3", "z"], ["D", "30", "", "w"]]


def test_merged_split_and_taken_back(page):
    pg, _, _ = page
    _new_logbook(pg)
    _table(pg, BODY)
    # the Table tab is there, and is the one a new table opens
    assert pg.evaluate("document.querySelector('#rbn-tabs .rbn-tab"
                       "[aria-selected=true]').textContent") == "Table"
    _cells(pg, 1, 0, 2, 0)
    # the cells picked are shown as whole cells
    assert pg.evaluate("document.querySelectorAll('.lb-cellpick').length") == 2
    _op(pg, "merge")
    _cells(pg, 0, 1, 0, 2)
    _op(pg, "merge")
    _cells(pg, 3, 1, 4, 2)
    _op(pg, "merge")
    full = ["Station|Depth/Temp>2|x|Notes", "B/Av2|10|4.2|x", "x|2|11|y",
            "C|1,000/-3/30>2v2|x|z", "D|x|x|w"]
    assert _shape(pg) == full, _shape(pg)
    # drawn as they are: the cell merged down as tall as its two rows
    box = pg.evaluate("""() => {const ps=[...document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]')],b=e=>e.getBoundingClientRect(),
      a=b(ps[1].children[0]),r1=b(ps[1]),r2=b(ps[2]),w=b(ps[0].children[1]),
      o=b(ps[1].children[1]);
      return [Math.abs(a.top-r1.top)<1.2,Math.abs(a.bottom-r2.bottom)<1.2,
        Math.abs(w.width-2*o.width)<1.5,
        getComputedStyle(ps[2].children[0]).visibility];}""")
    assert box == [True, True, True, "hidden"], box
    # Tab goes by what is drawn
    _cells(pg, 2, 3)
    pg.keyboard.press("Tab")
    pg.keyboard.press("Tab")
    pg.keyboard.type("!")
    assert _shape(pg)[3] in ("C|1,000/-3/30!>2v2|x|z", "C|!1,000/-3/30>2v2|x|z")
    _undo(pg)
    assert _shape(pg) == full
    # rows and columns through the merged cells
    _cells(pg, 1, 0)
    _op(pg, "row-below")
    assert _shape(pg)[3] == "|||" and len(_shape(pg)) == 6
    _undo(pg)
    _cells(pg, 1, 1)
    _op(pg, "row-below")          # between the two rows of the merged cell
    assert _shape(pg)[1:4] == ["B/Av3|10|4.2|x", "x|||", "x|2|11|y"], _shape(pg)
    _op(pg, "row-del")
    assert _shape(pg)[1:3] == ["B/Av2|10|4.2|x", "x|2|11|y"] \
        or _shape(pg)[1:3] == ["B/Av2|10|4.2|x", "x|2|11|y"], _shape(pg)
    _undo(pg, 2)
    assert _shape(pg) == full
    _cells(pg, 1, 1)
    _op(pg, "col-right")          # inside the header's merged pair
    assert _shape(pg)[0] == "Station|Depth/Temp>3|x|x|Notes", _shape(pg)
    _undo(pg)
    _cells(pg, 1, 1)
    _op(pg, "col-del")            # the merged pair begins a column on
    assert _shape(pg)[0] == "Station|Depth/Temp|Notes", _shape(pg)
    assert _shape(pg)[3] == "C|1,000/-3/30v2|z", _shape(pg)
    _undo(pg)
    _cells(pg, 1, 1)
    _op(pg, "row-del")            # the row a merged cell begins in
    assert _shape(pg)[1] == "B/A|2|11|y", _shape(pg)
    _undo(pg)
    assert _shape(pg) == full
    # split: what it was merged from, and in two
    _cells(pg, 3, 1)
    _menu(pg, "lb-tbl-split", '.lb-tblsplit [data-split="un"]')
    assert _shape(pg)[3:] == ["C|1,000/-3/30||z", "D|||w"], _shape(pg)
    _cells(pg, 4, 1)
    _menu(pg, "lb-tbl-split", '.lb-tblsplit [data-split="cols"]')
    assert _shape(pg)[4] == "D||||w" and _shape(pg)[0] \
        == "Station|Depth/Temp>3|x|x|Notes", _shape(pg)
    _undo(pg)
    _cells(pg, 4, 3)
    _menu(pg, "lb-tbl-split", '.lb-tblsplit [data-split="rows"]')
    assert len(_shape(pg)) == 6 and _shape(pg)[4] == "Dv2|v2|v2|w", _shape(pg)
    _undo(pg, 2)
    assert _shape(pg) == full
    # stored, one cell a column, and read back the same
    html = _html(pg)
    assert html.count('data-td="1"') == 20 and 'data-gc="2" data-gr="2"' in html
    assert "style=" not in html, html
    # each step gone back over
    _undo(pg, 3)
    assert _shape(pg)[1] == "B|10|4.2|x" and not [
        s for s in _shape(pg) if "x|" in s and ">" in s], _shape(pg)
    # away from the table, the tab is not there and the last one is back
    pg.evaluate("""() => {const ps=document.querySelectorAll('.lb-live .lb-tx p');
      const r=document.createRange();r.setStart(ps[ps.length-1],0);r.collapse(true);
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""")
    time.sleep(0.4)
    tab = pg.evaluate("""() => [document.getElementById('rbn-tab-lbtable').offsetWidth,
      document.querySelector('#rbn-tabs .rbn-tab[aria-selected=true]').textContent]""")
    assert tab[0] == 0 and tab[1] != "Table", tab


def test_sorted_by_numbers_and_words(page):
    pg, _, _ = page
    _new_logbook(pg)
    _table(pg, BODY)
    _cells(pg, 1, 1)
    _op(pg, "sort-az")
    assert [s.split("|")[1] for s in _shape(pg)] == ["Depth", "2", "10", "30", "1,000"]
    _op(pg, "sort-za")
    assert [s.split("|")[1] for s in _shape(pg)] == ["Depth", "1,000", "30", "10", "2"]
    _undo(pg, 2)
    assert [s.split("|")[1] for s in _shape(pg)] == ["Depth", "10", "2", "1,000", "30"]
    _cells(pg, 1, 0)
    _op(pg, "sort-az")
    assert [s[0] for s in _shape(pg)[1:]] == ["A", "B", "C", "D"]
    _cells(pg, 1, 2)
    _op(pg, "sort-za")           # an empty cell is last either way
    assert [s.split("|")[2] for s in _shape(pg)] == ["Temp", "11", "4.2", "-3", ""]
    # not over a cell merged down, whose rows are one
    _cells(pg, 1, 0, 2, 0)
    _op(pg, "merge")
    was = _shape(pg)
    _cells(pg, 3, 1)
    _op(pg, "sort-az")
    assert _shape(pg) == was


def test_looks_shading_borders_and_alignment_are_drawn(page):
    pg, _, _ = page
    _new_logbook(pg)
    _table(pg, BODY)
    _menu(pg, "lb-tbl-style", '.tbl-card[data-look="head+"]')
    css = """([r,c]) => {const s=document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]')[r].children[c],
        a=getComputedStyle(s,'::after'),b=getComputedStyle(s);
      return {bg:b.backgroundColor,w:[a.borderTopWidth,a.borderRightWidth,
        a.borderBottomWidth,a.borderLeftWidth].map(parseFloat),al:b.textAlign,
        va:b.alignContent,ink:b.color};}"""
    none = "rgba(0, 0, 0, 0)"
    head = pg.evaluate(css, [0, 1])
    assert head["bg"] == "rgb(57, 169, 192)" and head["w"][1] == 0, head
    assert pg.evaluate(css, [1, 1])["bg"] != none
    assert pg.evaluate(css, [2, 1])["bg"] == none
    _cells(pg, 2, 1, 3, 2)
    _menu(pg, "lb-tbl-shade", '.tbl-fill-menu .tbl-sw[data-c="#fff2cc"]')
    _cells(pg, 2, 1, 3, 2)
    assert pg.evaluate(css, [3, 2])["bg"] == "rgb(255, 242, 204)"
    # words over a pale fill are dark, whatever the page is
    assert pg.evaluate(css, [3, 2])["ink"] == "rgb(27, 39, 51)"
    pg.evaluate("document.getElementById('lb-tbl-borders').click()")
    time.sleep(0.3)
    pg.evaluate("[...document.querySelectorAll('.lb-tblwt-b')]"
                ".find(b=>b.textContent==='3 pt').click()")
    pg.evaluate("document.querySelector('.lb-tblbd-b[data-bd=out]').click()")
    time.sleep(0.4)
    pg.keyboard.press("Escape")
    # 3 pt is 4 px on paper; both cells either side of an edge draw it
    assert [round(v) for v in pg.evaluate(css, [2, 1])["w"]] == [4, 0, 1, 4]
    assert round(pg.evaluate(css, [1, 1])["w"][2]) == 4
    assert round(pg.evaluate(css, [2, 3])["w"][3]) == 4
    _cells(pg, 2, 1, 3, 2)
    _op(pg, "al-r")
    _op(pg, "va-m")
    got = pg.evaluate(css, [3, 1])
    assert got["al"] == "right" and got["va"] == "center", got
    assert pg.evaluate("document.querySelector('.lb-tbl-tool[data-op=\"al-r\"]')"
                       ".getAttribute('aria-pressed')") == "true"
    html = _html(pg)
    assert html.count('data-ts="head band"') == 5
    assert html.count('data-sh="#fff2cc"') == 4
    assert 'data-ca="r" data-va="m" data-sh="#fff2cc" data-bd="t3 l3"' in html, html
    # Ctrl+Z: middle, right, borders, shading, the look
    _undo(pg, 5)
    html = _html(pg)
    assert "data-ts" not in html and "data-sh" not in html and "data-bd" not in html
    assert pg.evaluate(css, [0, 1])["w"][1] > 0.5
    # the whole table's borders are the table's, so a row put in has them
    _cells(pg, 1, 1)
    pg.evaluate("document.getElementById('lb-tbl-borders').click()")
    time.sleep(0.3)
    pg.evaluate("document.querySelector('.lb-tblbd-b[data-bd=none]').click()")
    time.sleep(0.3)
    pg.evaluate("document.querySelector('.lb-tblbd-b[data-bd=under]').click()")
    time.sleep(0.3)
    pg.keyboard.press("Escape")
    _op(pg, "row-below")
    assert pg.evaluate(css, [2, 1])["w"] == [0, 0, 0, 0]
    assert pg.evaluate(css, [0, 1])["w"][2] > 2 and pg.evaluate(css, [1, 1])["w"][0] > 2
    assert 'data-tb="t0 r0 b0 l0 h0 v0 u3"' in _html(pg)


def test_what_is_in_a_cell_stays_in_it(page):
    """A word in bold, a line break, an empty cell in the middle of a row:
    each was read back as another number of cells, and the row's words
    moved along. Several cells highlighted are emptied, typed over, set in
    bold, copied and pasted as cells."""
    pg, _, _ = page
    _new_logbook(pg)
    _table(pg, BODY)
    _cells(pg, 1, 0)
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.keyboard.type("more")
    _cells(pg, 2, 0, 2, 0)
    pg.keyboard.press("Control+b")
    time.sleep(0.3)
    # a column, and no cell of any other, in bold -- and in one step
    _cells(pg, 1, 1, 3, 1)
    pg.evaluate("document.getElementById('fmt-bold').click()")
    time.sleep(0.4)
    bold = pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]')].map(p=>[...p.children].map(s=>
        s.querySelector('b,strong')?1:0).join(''))""")
    assert bold == ["0000", "0100", "1100", "0100", "0000"], bold
    html = _html(pg)
    assert html.count('data-td="1"') == 20, html
    assert re.search("B(<br>|\n)more</span>", html) and "<b>A</b></span>" in html, html
    pg.keyboard.press("Control+z")
    time.sleep(0.2)
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-tx td b,"
                       ".lb-live .lb-tx span[data-td] b').length") == 1
    # read back from what is stored: the empty cell is where it was
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    assert _shape(pg)[4] == "D|30||w" and _shape(pg)[1].startswith("B/more|10|")
    # Delete empties the cells highlighted, and typing over them types in
    # the first
    _cells(pg, 1, 1, 2, 2)
    pg.keyboard.press("Delete")
    time.sleep(0.3)
    assert [s.split("|")[1:3] for s in _shape(pg)[1:3]] == [["", ""], ["", ""]]
    _undo(pg)
    _cells(pg, 1, 1, 2, 2)
    pg.keyboard.type("new")
    time.sleep(0.3)
    assert [s.split("|")[1:3] for s in _shape(pg)[1:3]] == [["new", ""], ["", ""]]
    assert len(_shape(pg)) == 5
    _undo(pg, 2)
    # a word pasted in a cell goes in that cell; a block fills cells
    paste = """([t,h]) => {const e=document.querySelector('.lb-live .lb-tx');
      const d=new DataTransfer();d.setData('text/plain',t);
      if(h) d.setData('text/html',h);
      getSelection().anchorNode.parentElement.closest('.lb-tx');
      e.dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,
        cancelable:true}));}"""
    _cells(pg, 3, 0)
    pg.evaluate(paste, ["word", "<p>word</p>"])
    time.sleep(0.3)
    assert _shape(pg)[3] == "wordC|1,000|-3|z", _shape(pg)
    _undo(pg)
    _cells(pg, 4, 2)
    pg.evaluate(paste, ["1\t2\n3\t4\n", ""])
    time.sleep(0.3)
    assert _shape(pg)[4:] == ["D|30|1|2", "||3|4"], _shape(pg)
    _undo(pg)
    assert len(_shape(pg)) == 5
    # a table copied out of Word or a web page, pasted in the text
    pg.evaluate("""() => {const ps=document.querySelectorAll('.lb-live .lb-tx p');
      const r=document.createRange();r.setStart(ps[ps.length-1],0);r.collapse(true);
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""")
    time.sleep(0.2)
    pg.evaluate(paste, ["a b", "<p>Before</p><table><tr><th colspan=2>Wide</th></tr>"
                        "<tr><td rowspan=2>Tall</td><td>1</td></tr><tr><td>2</td></tr>"
                        "</table><p>After</p>"])
    time.sleep(0.5)
    assert _shape(pg)[5:] == ["Wide>2|x", "Tallv2|1", "x|2"], _shape(pg)
    ids = pg.evaluate("""() => new Set([...document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]')].map(p=>p.dataset.tbl)).size""")
    assert ids == 2
    words = pg.evaluate("[...document.querySelectorAll("
                        "'.lb-live .lb-tx>p:not([data-tbl])')]"
                        ".map(p=>p.textContent).filter(Boolean)")
    assert words == ["Before", "After"], words


def _row(cells, more=""):
    return (f'<p data-tbl="t1" data-cw="2,1,1,3"{more}>'
            + "".join(cells) + "</p>")


def _td(t, more=""):
    return f'<span data-td="1"{more}>{t}</span>'


def test_rows_of_a_merged_cell_stay_together_and_the_header_comes_again(page, tmp_path):
    pg, ctx, _ = page
    html = "".join(f"<p>Paragraph {i}. {'Words of the report. ' * 14}</p>"
                   for i in range(5))
    html += _row([_td("Station"), _td("Depth"), _td("Temp"), _td("What was seen")],
                 ' data-th="1" data-ts="head band"')
    for i in range(70):
        a = [_td(f"S{i}"), _td(str(i)), _td("1"), _td(f"note {i} " * (1 + i % 5))]
        if i % 7 == 2:
            a[0] = _td("Four rows<br>as one", ' data-gr="4" data-va="m"')
        if i % 7 in (3, 4, 5):
            a[0] = _td("", ' data-cv="2"')
        html += _row(a, ' data-ts="head band"')
    html += "<p>After the table.</p>"
    _open(pg, tmp_path, "Long", html)
    got = pg.evaluate("""() => {const d2=document.querySelector('.lb-body.lb-live'),
      c=d2._lb,t=d2.querySelector('.lb-tx'),top=t.getBoundingClientRect().top;
      const rows=[...t.querySelectorAll('p[data-tbl]')].map(p=>{
        const r=p.getBoundingClientRect(),a=(r.top-top)/c.k,b=(r.bottom-top)/c.k,
        pg=Math.floor((a+1)/c.pitch);
        return [pg,a-pg*c.pitch,b-pg*c.pitch,
          p.children[0].dataset.gr?1:p.children[0].dataset.cv?2:0];});
      return {rows,bh:c.bh,pages:SemApp.deckPres().slides.length,
        heads:[...d2.querySelectorAll('.lb-ths')].map(h=>[
          Math.round((h.getBoundingClientRect().top-top)/c.k/c.pitch*1000)/1000,
          h.textContent])};}""")
    rows = got["rows"]
    assert got["pages"] >= 3 and len(rows) == 71
    for r in rows:
        assert r[2] <= got["bh"] + 1.5, r
    # a row under a merged cell is on the page the cell begins on
    for a, b in zip(rows, rows[1:], strict=False):
        if b[3] == 2:
            assert a[0] == b[0], (a, b)
    starts = [b for a, b in zip(rows, rows[1:], strict=False) if b[0] != a[0]]
    assert len(starts) == got["pages"] - 1
    # every page the table runs on to begins with its header, and the row
    # under it starts where the header ends
    assert [h[0] for h in got["heads"]] == [float(s[0]) for s in starts]
    assert all(h[1] == "StationDepthTempWhat was seen" for h in got["heads"])
    assert all(20 < s[1] < 40 for s in starts), starts
    # off, and on again
    pg.evaluate("""() => {const p=document.querySelector('.lb-live .lb-tx p[data-tbl]');
      p.scrollIntoView({block:'center'});}""")
    time.sleep(0.4)
    _cells(pg, 0, 0)
    _op(pg, "repeat")
    time.sleep(0.8)
    # (the page's own: its thumbnails are drawn from copies of it)
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-ths').length") == 0
    _op(pg, "repeat")
    time.sleep(0.8)
    assert (pg.evaluate("document.querySelectorAll('.lb-live .lb-ths').length")
            == len(starts))
    # typing in the header redraws it on every page
    _cells(pg, 0, 1)
    pg.keyboard.type("Big ")
    time.sleep(0.8)
    assert pg.evaluate("[...document.querySelectorAll('.lb-live .lb-ths')]"
                       ".every(h=>h.textContent.startsWith('StationBig Depth'))")
    # printed: each page its own part, the header at its top
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = tmp_path / "Long.html"
    dst.write_bytes(open(dl.value.path(), "rb").read())
    p2 = ctx.new_page()
    p2.goto(dst.as_uri())
    p2.wait_for_function("document.querySelectorAll('.print-page').length>=3",
                         timeout=20000)
    time.sleep(1.5)
    heads = p2.evaluate("""() => [...document.querySelectorAll('.print-page')].map(pp=>{
      const r=pp.getBoundingClientRect();
      return [...pp.querySelectorAll('.lb-ths')].filter(h=>{
        const q=h.getBoundingClientRect();
        return q.top>=r.top&&q.bottom<=r.bottom;}).length;})""")
    # and there too a merged cell is as tall as its rows
    tall = p2.evaluate("""() => [...document.querySelectorAll(
      '.print-page .lb-tx span[data-gr]')].map(e=>e.getBoundingClientRect().height
        /e.parentNode.getBoundingClientRect().height)""")
    p2.close()
    assert heads[0] == 0 and all(h == 1 for h in heads[1:]), heads
    assert tall and min(tall) > 2.5, tall
    # a later page as an SVG has its own words, and no other page's
    svg = pg.evaluate("""async () => {
      const r=await window.SemDeckPicture({as:'svg',i:1});
      return await r.blobs[0].text();}""")
    assert "StationBig" in svg.replace(" ", "") or ">Station<" in svg
    assert "Paragraph 0" not in svg and "Four rows" in svg


def test_a_merged_cell_taller_than_a_page_is_drawn_on_each(page, tmp_path):
    pg, _, _ = page
    html = "<p>Start</p>"
    for i in range(50):
        a = [_td("Whole column", ' data-gr="50" data-sh="#deebf7"') if not i
             else _td("", ' data-cv="2"'), _td(str(i)), _td("1"), _td("words")]
        html += _row(a)
    _open(pg, tmp_path, "Tall", html + "<p>End</p>")
    got = pg.evaluate("""() => {const d2=document.querySelector('.lb-body.lb-live'),
      c=d2._lb,t=d2.querySelector('.lb-tx'),top=t.getBoundingClientRect().top;
      return [...t.querySelectorAll('p[data-tbl]>span:first-child')].filter(e=>
        getComputedStyle(e).visibility==='visible').map(e=>{
        const r=e.getBoundingClientRect(),a=(r.top-top)/c.k,b=(r.bottom-top)/c.k,
        pg=Math.floor((a+1)/c.pitch);
        return [pg,Math.round(a-pg*c.pitch),b-pg*c.pitch<=c.bh+1.5,
          getComputedStyle(e).backgroundColor];});}""")
    assert [g[0] for g in got] == [0, 1], got
    assert all(g[2] and g[3] == "rgb(222, 235, 247)" for g in got), got


def test_word_out_and_back(page, tmp_path):
    pg, _, _ = page
    _new_logbook(pg)
    _table(pg, BODY)
    _cells(pg, 1, 0, 2, 0)
    _op(pg, "merge")
    _cells(pg, 0, 1, 0, 2)
    _op(pg, "merge")
    _menu(pg, "lb-tbl-style", '.tbl-card[data-look="head+"]')
    _cells(pg, 3, 1)
    _menu(pg, "lb-tbl-shade", '.tbl-fill-menu .tbl-sw[data-c="#fff2cc"]')
    _cells(pg, 3, 1)
    _op(pg, "al-r")
    _op(pg, "va-b")
    _cells(pg, 3, 2, 4, 3)
    pg.evaluate("document.getElementById('lb-tbl-borders').click()")
    time.sleep(0.3)
    pg.evaluate("[...document.querySelectorAll('.lb-tblwt-b')]"
                ".find(b=>b.textContent==='1.5 pt').click()")
    pg.evaluate("document.querySelector('.lb-tblbd "
                ".tbl-sw[data-c=\"#7f7f7f\"]').click()")
    pg.evaluate("document.querySelector('.lb-tblbd-b[data-bd=out]').click()")
    time.sleep(0.3)
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    html = _html(pg)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    path = tmp_path / "t.docx"
    path.write_bytes(open(dl.value.path(), "rb").read())
    z = zipfile.ZipFile(path)
    doc = z.read("word/document.xml").decode()
    sty = z.read("word/styles.xml").decode()
    assert '<w:tblStyle w:val="JvTableHead"/>' in doc
    assert '<w:gridSpan w:val="2"/>' in doc
    assert '<w:vMerge w:val="restart"/>' in doc and "<w:vMerge/>" in doc
    assert "<w:tblHeader/>" in doc and 'w:noHBand="0"' in doc
    assert 'w:fill="FFF2CC"' in doc and '<w:vAlign w:val="bottom"/>' in doc
    assert '<w:jc w:val="right"/>' in doc
    assert 'w:sz="12" w:space="0" w:color="7F7F7F"' in doc
    assert 'w:styleId="JvTableHead"' in sty and 'w:type="band1Horz"' in sty
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(path.read_bytes()).decode())
    pg.wait_for_function("SemApp.deckPres().name==='roundtrip'", timeout=20000)
    time.sleep(2)
    back = pg.evaluate("SemApp.deckPres().flow.html")
    for bit in ('data-ts="head band"', 'data-th="1"', 'data-gc="2"', 'data-gr="2"',
                'data-cv="1"', 'data-cv="2"', 'data-sh="#fff2cc"', 'data-ca="r"',
                'data-va="b"'):
        assert back.count(bit) == html.count(bit), (bit, back)
    assert "1.5#7f7f7f" in back
    assert _shape(pg) == ["Station|Depth/Temp>2|x|Notes", "B/Av2|10|4.2|x",
                          "x|2|11|y", "C|1,000|-3|z", "D|30||w"], _shape(pg)


def test_the_right_click_menu_and_the_row_fits(page):
    pg, _, _ = page
    _new_logbook(pg)
    _table(pg, BODY)
    xy = pg.evaluate("""() => {const r=document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]')[2].children[1].getBoundingClientRect();
      return [r.left+8,r.top+9];}""")
    # Shift+right-click: a plain right-click on words is the browser's
    pg.keyboard.down("Shift")
    pg.mouse.click(xy[0], xy[1], button="right")
    pg.keyboard.up("Shift")
    time.sleep(0.4)
    words = pg.evaluate("[...document.querySelectorAll('#lb-menu .lb-ctx-b')]"
                        ".map(b=>b.textContent.trim())")
    for w in ("Row above", "Column right", "Delete row", "Merge cells", "Split cells",
              "Shading", "Borders", "Table style", "Sort A to Z"):
        assert w in words, words
    pg.evaluate("[...document.querySelectorAll('#lb-menu .lb-ctx-b')]"
                ".find(b=>b.textContent.trim()==='Shading').click()")
    time.sleep(0.4)
    assert pg.evaluate("!!document.querySelector('.tbl-fill-menu')")
    pg.evaluate("document.querySelector('.tbl-fill-menu "
                ".tbl-sw[data-c=\"#deebf7\"]').click()")
    time.sleep(0.4)
    assert 'data-sh="#deebf7"' in _html(pg)
    for w in (1300, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 860})
        time.sleep(0.9)
        _cells(pg, 1, 1)
        pg.evaluate("document.getElementById('rbn-tab-lbtable').click()")
        time.sleep(0.6)
        fit = pg.evaluate("""() => {const b=document.getElementById('edit-tools');
          const gs=[...b.querySelectorAll('.rbn-grp')].filter(g=>g.offsetWidth);
          const right=Math.max(...gs.map(g=>g.getBoundingClientRect().right));
          return [right<=b.getBoundingClientRect().right+1,gs.length,
            Math.max(...gs.map(g=>g.getBoundingClientRect().height))];}""")
        assert fit[0] and fit[1] == 5 and fit[2] < 80, (w, fit)
