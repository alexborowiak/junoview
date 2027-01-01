# ruff: noqa: F811
"""Presses on a notebook's page and on Home, in Chromium.

* A heading pressed in the outline lands right under the header, and the
  browser's Back returns to what was being read.
* A box of the graph goes to its cell though a section over the cell is
  folded, and it and the outline say so when the cell is hidden.
* A filter keeps the cell being read where it is, and pressed again ends
  where it began.
* The enlarged figure has the one before and the one after, by button and by
  key, and no key of it scrolls the page behind it.
* Copy on a cell's open code takes the code.
* A notebook that arrives after you went on to another one stays behind it.
* On Home: the preview stays off the buttons and goes with its row, the x
  has Undo, the keys go through the rows, a row is duplicated, a
  double-click opens the file and does nothing in it, and Tab does not go
  into the notebook that Home covers.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from workspace_browser_helpers import (  # noqa: F401
    app,
    browser,
    home,
    middle,
    press,
    show,
    talk,
)

GO = "y=>scrollTo({top:y,behavior:'instant'})"
Y = "Math.round(scrollY)"
# where the page begins, under the header
HEAD = ("const h=document.querySelector('#apptop').getBoundingClientRect()"
        ".bottom;")


def test_a_heading_lands_under_the_header_and_back_returns(app):
    pg = app([], nb=True)
    pg.evaluate(GO, 2600)
    pg.wait_for_timeout(500)
    was = pg.evaluate(Y)
    row = pg.evaluate("""() => {const a=[...document.querySelectorAll(
        '.rail .navitem')].filter(q=>{const r=q.getBoundingClientRect();
        return r.width&&r.top>150&&r.bottom<760;})[3],
      r=a.getBoundingClientRect();
      return [r.x+60,r.y+r.height/2];}""")
    pg.mouse.click(*row)
    pg.wait_for_timeout(1900)
    now = pg.evaluate(Y)
    assert abs(now - was) > 200, "the press went nowhere"
    gap = pg.evaluate("() => {" + HEAD + """
      return Math.min(...[...document.querySelectorAll(
        '.nbshell:not([hidden]) .content :is(.card,.sectionhead,.section)')]
        .map(e=>e.getBoundingClientRect()).filter(r=>r.height)
        .map(r=>Math.abs(r.top-h)));}""")
    assert gap < 32, gap
    pg.evaluate("history.back()")
    pg.wait_for_timeout(1300)
    assert pg.evaluate(Y) == pytest.approx(was, abs=3)
    pg.evaluate("history.forward()")
    pg.wait_for_timeout(1900)
    assert pg.evaluate(Y) == pytest.approx(now, abs=3)


def test_the_graph_goes_to_a_cell_under_a_folded_section(app):
    pg = app([], nb=True)
    # a box whose cell is in a section of a section, and that section
    node, cell, over = pg.evaluate("""() => {
      const S=[...document.querySelectorAll('.nbshell:not([hidden]) .section')],
        N=[...document.querySelectorAll('.nbshell:not([hidden]) .provnode')];
      for(let n=0;n<N.length;n++){
        const c=document.getElementById('card-'+N[n].dataset.target),
          s=c&&c.closest('.section');
        if(!s||+s.dataset.level<3) continue;
        let i=S.indexOf(s);
        while(+S[--i].dataset.level>=+s.dataset.level);
        return [n,c.id,S[i].id];}}""")
    seen = f"!!document.getElementById('{cell}').getClientRects().length"
    go = ("document.querySelectorAll('.nbshell:not([hidden]) .provnode')"
          f"[{node}].dispatchEvent(new MouseEvent('click',{{bubbles:true}}))")
    pg.evaluate(f"document.querySelector('#{over} .sec-chev').click()")
    pg.wait_for_timeout(300)
    assert not pg.evaluate(seen)
    pg.evaluate(go)
    pg.wait_for_timeout(1500)
    assert pg.evaluate(seen)
    top = pg.evaluate(f"document.getElementById('{cell}')"
                      ".getBoundingClientRect().top")
    assert 0 < top < 780, top
    # hidden by hand, there is nowhere to go, and the page says why
    pg.evaluate(f"document.querySelector('#{cell} .cell-eye').click()")
    pg.wait_for_timeout(400)
    assert not pg.evaluate(seen)
    row = f"""document.querySelector(
        '.nbshell:not([hidden]) .rail [href="#{cell}"]').click()"""
    for way in (go, row):
        pg.evaluate("document.querySelector('#doc-toast').hidden=true")
        pg.evaluate(way)
        pg.wait_for_timeout(500)
        assert pg.inner_text("#doc-toast") == (
            "That cell is hidden. Peek at hidden shows it"), way


# the card with the most of the window, and where its top is
CARD = "id => {" + HEAD + """let b=null,most=0;
  document.querySelectorAll('.nbshell:not([hidden]) .content .card')
    .forEach(c=>{const r=c.getBoundingClientRect(),
      px=Math.min(innerHeight,r.bottom)-Math.max(h,r.top);
      if(r.height&&(id?c.id===id:px>most)){most=px;b=c;}});
  return b&&[b.id,Math.round(b.getBoundingClientRect().top)];}"""


def test_a_filter_keeps_the_cell_being_read(app):
    pg = app([], nb=True)
    pg.evaluate(GO, 2600)
    pg.wait_for_timeout(500)
    was = pg.evaluate(CARD, None)
    at = []
    for _ in range(3):              # folded, off, and on again
        press(pg, "#tv-markdown")
        pg.wait_for_timeout(300)
        at.append(pg.evaluate(CARD, was[0]))
    assert at[0][1] == pytest.approx(was[1], abs=40), (was, at)
    assert at[2][1] == pytest.approx(was[1], abs=3), (was, at)


FIG = """() => {const h=document.querySelector('#figmax');
  return [!h.hidden,document.querySelector('#figmax-n').textContent,
    document.querySelector('#figmax-scale').innerHTML.length,
    Math.round(scrollY)];}"""


def test_the_enlarged_figure_steps_through_the_others(app):
    pg = app([], nb=True)
    pg.evaluate("""() => {const c=document.querySelectorAll(
      '.content .card.has-fig')[1];
      c.scrollIntoView({block:'center',behavior:'instant'});}""")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelectorAll('.content .card.has-fig')[1]"
                ".querySelector('.fz-max').click()")
    pg.wait_for_timeout(400)
    up, n, one, y = pg.evaluate(FIG)
    assert up and n.startswith("2 of "), n
    press(pg, "#figmax-next")
    nxt = pg.evaluate(FIG)
    assert nxt[1].startswith("3 of ") and nxt[2] != one
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(250)
    assert pg.evaluate(FIG)[:3] == [True, n, one]
    for key in ("ArrowDown", "PageDown", "End", "Space"):
        pg.keyboard.press(key)
        pg.wait_for_timeout(120)
    assert pg.evaluate(FIG)[3] == y, "a key scrolled the page behind it"
    # the first has none before it
    pg.keyboard.press("ArrowLeft")
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(250)
    assert pg.evaluate(FIG)[1].startswith("1 of ")
    assert pg.evaluate("document.querySelector('#figmax-prev').disabled")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    assert pg.evaluate(FIG)[0] is False


#: The answer to the opening of a notebook called slow takes 1.2 s
SLOW = """()=>{const f=window.fetch;window.fetch=function(u,o){
  const p=f.apply(this,arguments);
  return /api.open/.test(u)&&/slow/.test(o&&o.body||'')
    ?p.then(r=>new Promise(go=>setTimeout(()=>go(r),1200))):p;};}"""


def test_a_notebook_that_arrives_late_stays_behind(app):
    pg = app([], nb=True)
    first = pg.evaluate("SemApp.active")
    here = Path(pg.evaluate("SemApp.shells[SemApp.active].path")).parent
    paths = []
    for name in ("slow", "quick", "slow2"):
        paths.append(str(here / f"{name}.ipynb"))
        Path(paths[-1]).write_text(json.dumps({
            "nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": [
                {"cell_type": "markdown", "id": "a", "metadata": {},
                 "source": f"# The {name} one"}]}), encoding="utf-8")
    slow, quick, slow2 = paths
    pg.evaluate(SLOW)
    ask = "p=>{SemApp.openPath(p);}"
    # another asked for after it, and there first
    pg.evaluate(ask, slow)
    pg.wait_for_timeout(100)
    pg.evaluate(ask, quick)
    pg.wait_for_timeout(700)
    assert pg.evaluate("SemApp.active") == "quick"
    pg.wait_for_timeout(1200)
    assert pg.evaluate("[SemApp.order.includes('slow'),SemApp.active]") == [
        True, "quick"]
    assert "is open in its tab" in pg.evaluate(
        "document.querySelector('#doc-toast').textContent")
    # a tab pressed while it is on its way
    tab = ("n=>[...document.querySelectorAll('.tab')].find(t=>"
           "t.__jvStem===n&&t.getClientRects().length).click()")
    pg.evaluate(ask, slow2)
    pg.wait_for_timeout(100)
    pg.evaluate(tab, first)
    pg.wait_for_timeout(1900)
    assert pg.evaluate("[SemApp.order.includes('slow2'),SemApp.active]") == [
        True, first]
    # one that is open already, asked for like any other
    pg.evaluate("SemApp.closeNotebook('slow2')")
    pg.wait_for_timeout(200)
    pg.evaluate(ask, slow2)
    pg.wait_for_timeout(100)
    pg.evaluate(ask, quick)
    pg.wait_for_timeout(1900)
    assert pg.evaluate("[SemApp.order.includes('slow2'),SemApp.active]") == [
        True, "quick"]
    # and with nothing else asked for it comes up, as it always did
    pg.evaluate("SemApp.closeNotebook('slow2')")
    pg.wait_for_timeout(200)
    pg.evaluate(ask, slow2)
    pg.wait_for_timeout(1900)
    assert pg.evaluate("SemApp.active") == "slow2"
    # a sleeping tab pressed, and left while it is being read again
    pg.evaluate(tab, first)
    pg.wait_for_timeout(200)
    pg.evaluate("SemApp.napShell('slow2')")
    assert pg.evaluate("!!SemApp.shells.slow2.asleep")
    pg.evaluate(tab, "slow2")
    pg.wait_for_timeout(100)
    pg.evaluate(tab, first)
    pg.wait_for_timeout(1900)
    assert pg.evaluate("[!!SemApp.shells.slow2.asleep,SemApp.active]") == [
        False, first]


def test_copy_takes_the_open_code_of_its_cell(app):
    pg = app([], nb=True)
    pg.context.grant_permissions(["clipboard-read", "clipboard-write"])
    pg.evaluate("""() => {const t=document.querySelector(
      '.content .codewrap .codetoggle');
      t.scrollIntoView({block:'center',behavior:'instant'});}""")
    pg.wait_for_timeout(300)
    shown = ("[...document.querySelectorAll('.codecopy')]"
             ".filter(b=>b.getClientRects().length).length")
    assert pg.evaluate(shown) == 0
    at = middle(pg, ".content .codewrap .codetoggle")
    pg.mouse.click(*at)
    pg.wait_for_timeout(600)
    assert pg.evaluate(shown) == 1
    # the toggle is still under the pointer that pressed it
    now = middle(pg, ".content .codewrap .codetoggle")
    assert now[1] == pytest.approx(at[1], abs=3)
    press(pg, ".codecopy")
    got, says, code = pg.evaluate("""async () => {
      const w=[...document.querySelectorAll('.content .codewrap')]
        .find(w=>w.querySelector('.codecopy').getClientRects().length);
      return [await navigator.clipboard.readText(),
        w.querySelector('.codecopy').textContent.trim(),
        w.querySelector('pre').textContent];}""")
    assert says == "Copied"
    assert got.strip() and code.strip()[:60] == got.strip()[:60]


# ------------------------------------------------------------------ Home


ROWS = ("() => [...document.querySelectorAll('#welcome-all .recent-i')]"
        ".map(r=>r.dataset.file||r.textContent.trim().slice(0,12))")
ON = ("document.activeElement.dataset.file"
      "||document.activeElement.textContent.trim().slice(0,12)")


def _home(app):
    pg = app([talk("Alpha", 3), talk("Beta", 4), talk("Gamma", 2),
              *[talk(f"Talk {i}", 1) for i in range(1, 8)]], nb=True)
    home(pg)
    return pg


def test_the_preview_keeps_off_the_buttons_and_goes_with_its_row(app):
    pg = _home(app)
    x, y = middle(pg, "#welcome-all .recent-i[data-file='Beta']")
    pg.mouse.move(x - 200, y)
    pg.wait_for_timeout(1100)
    card = pg.evaluate("""() => {const c=document.querySelector('.pv-card');
      if(!c||c.hidden) return null;
      const b=c.getBoundingClientRect();
      return [...document.querySelectorAll(
        '#welcome-all .recent-i button')].filter(q=>{
          const z=q.getBoundingClientRect();
          return z.width&&z.right>b.left&&z.left<b.right
            &&z.bottom>b.top&&z.top<b.bottom;}).length;}""")
    assert card == 0, "no preview came up" if card is None else card
    x, y = middle(pg, "#welcome-all .recent-i[data-file='Gamma']")
    pg.mouse.move(x - 200, y)
    pg.wait_for_timeout(80)
    assert pg.evaluate("document.querySelector('.pv-card').hidden"), \
        "the preview of the row before is still there"


def test_a_row_taken_off_the_list_comes_back_where_it_was(app):
    pg = _home(app)
    was = pg.evaluate(ROWS)
    row = "#welcome-all .recent-i[data-file='Beta'] "
    pg.mouse.move(*middle(pg, row.strip()))
    pg.wait_for_timeout(100)
    press(pg, row + ".recent-x:not(.recent-bin)")
    assert pg.evaluate(ROWS) == [r for r in was if r != "Beta"]
    says = pg.evaluate("document.querySelector('#doc-toast').textContent")
    assert "Beta" in says and "The file is kept" in says
    press(pg, "#doc-toast .toast-act")
    assert pg.evaluate(ROWS) == was


def test_undo_is_not_under_a_rows_preview(app):
    """The cross leaves the pointer on the next row's: no preview of that one
    comes up for it, and one that is asked for keeps clear of Undo."""
    pg = _home(app)
    pg.set_viewport_size({"width": 1366, "height": 700})
    pg.wait_for_timeout(300)
    x, y = middle(pg, "#welcome-all .recent-i[data-file='Alpha'] "
                      ".recent-x:not(.recent-bin)")
    pg.mouse.move(x, y)
    pg.mouse.click(x, y)
    pg.wait_for_timeout(1000)
    up = "(()=>{const c=document.querySelector('.pv-card');" \
         "return !!c&&!c.hidden;})()"
    assert pg.evaluate("document.querySelectorAll("
                       "'#welcome-all .recent-i .recent-x:hover').length") == 1
    assert not pg.evaluate(up), "a preview for the row that moved up"
    # off the button, and on the same row: the preview is asked for
    pg.mouse.move(x - 500, y)
    pg.wait_for_timeout(1000)
    assert pg.evaluate(up), "no preview of the row pointed at"
    over = pg.evaluate("""() => {
      const c=document.querySelector('.pv-card').getBoundingClientRect(),
        b=document.querySelector('#doc-toast .toast-act')
          .getBoundingClientRect();
      return b.width&&c.right>b.left&&c.left<b.right
        &&c.bottom>b.top&&c.top<b.bottom;}""")
    assert over is False
    press(pg, "#doc-toast .toast-act")
    assert "Alpha" in pg.evaluate(ROWS)


def test_a_notebooks_row_comes_back_too(app):
    pg = app([talk("Alpha")], nb=True)
    home(pg)
    pg.wait_for_timeout(500)
    rows = ("[...document.querySelectorAll('#welcome-all .recent-i')]"
            ".filter(r=>r.getClientRects().length).map(r=>r.textContent)")
    was = pg.evaluate(rows)
    at = [i for i, r in enumerate(was) if ".ipynb" in r][0]
    pg.mouse.move(*middle(pg, "#welcome-all .recent-i", at))
    pg.wait_for_timeout(100)
    pg.evaluate("i=>document.querySelectorAll('#welcome-all .recent-i')[i]"
                ".querySelector('.recent-x').click()", at)
    pg.wait_for_timeout(300)
    assert not [r for r in pg.evaluate(rows) if ".ipynb" in r]
    press(pg, "#doc-toast .toast-act")
    pg.wait_for_timeout(300)
    assert pg.evaluate(rows) == was
    # the app's own list has it again too
    pg.reload(wait_until="load")
    pg.wait_for_timeout(1500)
    home(pg)
    pg.wait_for_timeout(500)
    assert [r for r in pg.evaluate(rows) if ".ipynb" in r]


def test_homes_rows_by_key(app):
    pg = _home(app)
    rows = pg.evaluate(ROWS)
    pg.click("#wj-all-find")
    pg.wait_for_timeout(200)
    seen = []
    for key in ("ArrowDown", "ArrowDown", "End", "ArrowUp", "Home"):
        pg.keyboard.press(key)
        pg.wait_for_timeout(60)
        seen.append(pg.evaluate(ON))
    assert seen == [rows[0], rows[1], rows[-1], rows[-2], rows[0]]


def test_a_double_click_opens_the_file_and_does_nothing_in_it(app):
    pg = _home(app)
    x, y = middle(pg, "#welcome-all .recent-i[data-file='Alpha']")
    pg.mouse.dblclick(x - 150, y, delay=20)
    pg.wait_for_selector(".annot-layer .an-item")
    pg.wait_for_timeout(1000)
    assert pg.evaluate("""() => [SemApp.deckState().name,
      document.querySelectorAll('.annot-layer .an-item.sel').length,
      !!document.querySelector('.an-editing')]""") == ["Alpha", 0, False]


def test_a_row_is_duplicated_from_its_menu(app):
    pg = _home(app)
    x, y = middle(pg, "#welcome-all .recent-i[data-file='Gamma']")
    pg.mouse.click(x - 150, y, button="right")
    pg.wait_for_timeout(300)
    pg.evaluate("""() => {[...document.querySelectorAll('.tm-menu .tm-row')]
      .find(b=>/Duplicate/.test(b.textContent)).click();}""")
    pg.wait_for_timeout(700)
    rows = pg.evaluate(ROWS)
    assert "Gamma copy" in rows and "Gamma" in rows
    show(pg, "Gamma copy")
    assert pg.evaluate("SemApp.deckPres().slides.length") == 2


def test_tab_stays_on_home(app):
    """The notebook under Home is not drawn, so its hundreds of buttons are
    not there to go through."""
    pg = _home(app)
    pg.click("#wj-all-find")
    for _ in range(40):
        pg.keyboard.press("Tab")
    assert pg.evaluate("""() => {const a=document.activeElement;
      return a===document.body||!a.closest('#docs');}""")
