"""A column of a logbook's table is made wider by dragging its line.

Driven in a real Chromium: dragging the line between two columns, releasing
it, and cancelling with Escape (with and without the caret in the text);
double-click to fit the column to its text; the Table tab's Column width and
Fit to words; a merged cell, which has no line inside it; each change is one
Ctrl+Z step.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os
import re
import time
import zipfile

import pytest

import test_logbook_tables_in_a_browser as _tables
import test_logbook_word_features_in_a_browser as _word
from test_logbook_word_features_in_a_browser import _new_logbook

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

ROWS = [["Run", "Salinity at the surface", "n"],
        ["a1", "34.7 practical units", "12"],
        ["a2", "35.1", "240"]]

WIDTHS = """() => [...document.querySelectorAll('.lb-live .lb-tx p[data-tbl]')]
  .map(p=>[...p.children].map(s=>Math.round(s.getBoundingClientRect().width*10)/10))"""
WORDS = """() => [...document.querySelectorAll('.lb-live .lb-tx p[data-tbl]')]
  .map(p=>[...p.children].map(s=>s.innerText.trim()))"""


def _widths(pg):
    return pg.evaluate(WIDTHS)


def _line(pg, r, c):
    """the line at the right of cell (r, c), in the middle of its row"""
    return pg.evaluate("""([r,c]) => {const p=document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]')[r],b=p.children[c].getBoundingClientRect(),
      q=p.getBoundingClientRect();return [b.right,q.top+q.height/2]}""", [r, c])


def _drag(pg, at, dx, let_go=True):
    pg.mouse.move(at[0] - 12, at[1])
    pg.mouse.move(at[0], at[1], steps=2)
    time.sleep(0.15)
    pg.mouse.down()
    pg.mouse.move(at[0] + dx / 2, at[1] + 3, steps=3)
    pg.mouse.move(at[0] + dx, at[1] + 3, steps=3)
    time.sleep(0.15)
    if let_go:
        pg.mouse.up()
        time.sleep(0.5)


def _near(a, b, by=1.6):
    return all(abs(x - y) <= by for x, y in zip(a, b, strict=True))


def _start(pg):
    _new_logbook(pg)
    _tables._table(pg, ROWS)
    assert pg.evaluate(WORDS) == ROWS


def _colres(pg):
    return pg.evaluate("!!document.querySelector('.lb-body.lb-colres')")


def test_a_line_is_dragged_and_one_undo_puts_the_column_back(page):
    pg, _ctx, _errors = page
    _start(pg)
    was = _widths(pg)
    assert _near(was[0], was[1])
    at = _line(pg, 1, 0)
    pg.mouse.move(at[0], at[1])
    time.sleep(0.2)
    assert _colres(pg)
    assert pg.evaluate("getComputedStyle(document.querySelector("
                       "'.lb-live .lb-tx p[data-tbl] span')).cursor") \
        == "col-resize"
    _drag(pg, at, 50, let_go=False)
    # laid out as it moves, with the line shown, and nothing written yet
    mid = _widths(pg)
    assert _near(mid[0], [was[0][0] + 50, was[0][1] - 50, was[0][2]])
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-colline').length") == 1
    assert pg.evaluate("document.querySelector('.lb-live .lb-tx p[data-tbl]')"
                       ".getAttribute('data-cw')") == "1,1,1"
    pg.mouse.up()
    time.sleep(0.5)
    now = _widths(pg)
    for r in now:
        assert _near(r, [was[0][0] + 50, was[0][1] - 50, was[0][2]]), now
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-colline').length") == 0
    assert pg.evaluate(WORDS) == ROWS
    # what is typed after goes where the caret was
    pg.keyboard.type("0")
    time.sleep(0.2)
    assert pg.evaluate(WORDS)[2][2] == "2400"
    _tables._undo(pg)
    assert pg.evaluate(WORDS)[2][2] == "240"
    assert _near(_widths(pg)[2], now[2])
    _tables._undo(pg)
    assert _near(_widths(pg)[0], was[0])
    assert pg.evaluate(WORDS) == ROWS
    pg.keyboard.press("Control+y")
    time.sleep(0.2)
    assert _near(_widths(pg)[0], now[0])
    # saved
    assert "data-cw" in _tables._html(pg)
    # away from a line there is none
    b = pg.evaluate("(()=>{const r=document.querySelector('.lb-live .lb-tx "
                    "p[data-tbl] span').getBoundingClientRect();"
                    "return [r.left+r.width/2,r.top+6]})()")
    pg.mouse.move(*b)
    time.sleep(0.2)
    assert not _colres(pg)


def test_escape_puts_the_line_back_and_a_press_changes_nothing(page):
    pg, _ctx, _errors = page
    _start(pg)
    was = _widths(pg)
    _drag(pg, _line(pg, 0, 1), -70, let_go=False)
    assert not _near(_widths(pg)[0], was[0])
    pg.keyboard.press("Escape")
    time.sleep(0.2)
    assert _near(_widths(pg)[0], was[0])
    pg.mouse.up()
    time.sleep(0.3)
    assert _near(_widths(pg)[0], was[0])
    assert pg.evaluate("document.querySelector('.lb-live .lb-tx')"
                       ".isContentEditable")
    _drag(pg, _line(pg, 0, 1), 0)
    assert _near(_widths(pg)[0], was[0])
    # no narrower than a letter or two, however far the drag
    _drag(pg, _line(pg, 0, 0), -900)
    now = _widths(pg)[0]
    assert 6 < now[0] < 40
    assert abs(sum(now) - sum(was[0])) < 2


@pytest.mark.parametrize("line", ["column", "row"])
def test_a_thumbnail_drawn_during_a_drag_keeps_nothing_of_it(page, line):
    """The pages in the strip are copies of the page, and one may be made while
    a line is held (a letter is typed here, so that one is). Escape puts the
    line back all the same."""
    pg, _ctx, _errors = page
    _start(pg)

    def look():
        return pg.evaluate("""() => {const p=document.querySelector(
          '.lb-live .lb-tx p[data-tbl]');
          return [p.getBoundingClientRect().height].concat([...p.children]
            .map(s=>s.getBoundingClientRect().width));}""")

    was = look()
    at = _line(pg, 0, 1)
    if line == "row":
        at = pg.evaluate("""() => {const r=document.querySelector(
          '.lb-live .lb-tx p[data-tbl]').getBoundingClientRect();
          return [r.left+r.width*0.2,r.bottom];}""")
    pg.mouse.move(at[0] - 12, at[1] - 8)
    pg.mouse.move(at[0], at[1], steps=2)
    time.sleep(0.15)
    pg.mouse.down()
    pg.mouse.move(at[0] - 70, at[1] + 40, steps=5)
    time.sleep(0.2)
    assert not _near(look(), was)
    pg.keyboard.type("0")
    pg.wait_for_function("[...document.querySelectorAll('.mini-lb .lb-body "
                         ".lb-tx')].some(t=>/2400/.test(t.textContent))",
                         timeout=8000)
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    assert _near(look(), was), (look(), was)
    assert pg.evaluate("document.querySelectorAll('.mini-lb style,.mini-lb "
                       ".lb-colline,.mini-lb .lb-rowline').length") == 0
    pg.mouse.up()
    time.sleep(0.3)
    assert _near(look(), was)


def test_a_line_is_dragged_with_no_caret_in_the_text(page):
    pg, _ctx, _errors = page
    _start(pg)
    was = _widths(pg)
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    assert not pg.evaluate("document.querySelector('.lb-live .lb-tx')"
                           ".isContentEditable")
    _drag(pg, _line(pg, 2, 1), 40)
    now = _widths(pg)
    assert _near(now[0], [was[0][0], was[0][1] + 40, was[0][2] - 40])
    _tables._undo(pg)
    assert _near(_widths(pg)[0], was[0])


def test_a_double_click_fits_the_column_to_its_words(page):
    pg, _ctx, _errors = page
    _start(pg)
    was = _widths(pg)
    at = _line(pg, 0, 0)
    pg.mouse.dblclick(at[0], at[1])
    time.sleep(0.6)
    now = _widths(pg)[0]
    assert now[0] < was[0][0] / 2
    assert abs(sum(now) - sum(was[0])) < 2
    # the words are all on one line still, and the caret is where it was
    assert pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-live .lb-tx p[data-tbl]')].every(p=>{const r=document.createRange();
      r.selectNodeContents(p.children[0]);
      return new Set([...r.getClientRects()].map(x=>Math.round(x.top))).size<=1})""")
    _tables._undo(pg)
    assert _near(_widths(pg)[0], was[0])


def test_the_table_tab_sets_widths_in_numbers_and_by_the_words(page):
    pg, _ctx, _errors = page
    _start(pg)
    was = _widths(pg)
    _tables._cells(pg, 1, 1)
    pg.evaluate("document.getElementById('lb-tbl-width').click()")
    time.sleep(0.4)
    assert pg.evaluate("document.activeElement.id") == "lb-tblw-mm"
    mm = float(pg.evaluate("document.getElementById('lb-tblw-mm').value"))
    assert 40 < mm < 60                        # a third of A4's text, 159.2 mm
    pg.keyboard.type("80")
    pg.keyboard.press("Enter")
    time.sleep(0.5)
    now = _widths(pg)[1]
    assert abs(now[1] / was[1][1] - 80 / mm) < 0.03
    assert abs(now[0] - now[2]) < 1.5          # the others share the rest
    assert abs(sum(now) - sum(was[1])) < 2
    _tables._undo(pg)
    assert _near(_widths(pg)[0], was[0])
    # fit to words: this column, then every column
    _tables._cells(pg, 1, 2)
    _tables._op(pg, "fit")
    fit = _widths(pg)[0]
    assert fit[2] < was[0][2] / 2
    _tables._cells(pg, 1, 1)
    pg.evaluate("document.getElementById('lb-tbl-width').click()")
    time.sleep(0.4)
    pg.evaluate("document.getElementById('lb-tblw-all').click()")
    time.sleep(0.5)
    every = _widths(pg)[0]
    assert every[1] > every[0] and every[1] > every[2]
    assert abs(sum(every) - sum(was[0])) < 2
    # the same again
    _tables._cells(pg, 1, 1)
    pg.evaluate("document.getElementById('lb-tbl-width').click()")
    time.sleep(0.4)
    pg.evaluate("document.getElementById('lb-tblw-even').click()")
    time.sleep(0.5)
    assert _near(_widths(pg)[0], was[0])


def test_two_columns_take_one_width_and_a_merged_cell_has_no_line(page):
    pg, _ctx, _errors = page
    _start(pg)
    was = _widths(pg)
    _tables._cells(pg, 1, 1, 1, 2)
    pg.evaluate("document.getElementById('lb-tbl-width').click()")
    time.sleep(0.4)
    assert "2 columns" in pg.inner_text(".lb-tblwidth")
    pg.evaluate("""(()=>{const i=document.getElementById('lb-tblw-mm');
      i.value='30';i.dispatchEvent(new Event('change',{bubbles:true}))})()""")
    time.sleep(0.5)
    now = _widths(pg)[0]
    assert abs(now[1] - now[2]) < 1.5 and now[0] > was[0][0] * 1.4
    _tables._undo(pg)
    # merged across the first two columns of the first row: no line in it
    _tables._cells(pg, 0, 0, 0, 1)
    _tables._op(pg, "merge")
    at = _line(pg, 1, 0)
    top = pg.evaluate("(()=>{const r=document.querySelector('.lb-live .lb-tx "
                      "p[data-tbl]').getBoundingClientRect();"
                      "return r.top+r.height/2})()")
    pg.mouse.move(at[0], top)
    time.sleep(0.2)
    assert not _colres(pg)
    # in a row under it there is, and the merged cell moves with the column
    _drag(pg, at, 40)
    now = _widths(pg)
    assert _near(now[1], [was[1][0] + 40, was[1][1] - 40, was[1][2]])
    assert abs(now[0][0] - (was[0][0] + was[0][1])) < 2


def test_the_widths_go_to_word(page, tmp_path):
    pg, _ctx, _errors = page
    _start(pg)
    _drag(pg, _line(pg, 1, 0), 60)
    w = _widths(pg)[0]
    with pg.expect_download() as got:
        pg.evaluate("document.getElementById('mi-docx').click()")
    path = tmp_path / "t.docx"
    got.value.save_as(str(path))
    doc = zipfile.ZipFile(path).read("word/document.xml").decode("utf-8")
    grid = [int(x) for x in re.findall(r'<w:gridCol w:w="(\d+)"', doc)]
    assert len(grid) == 3
    assert all(abs(g / sum(grid) - x / sum(w)) < 0.01
               for g, x in zip(grid, w, strict=True))
