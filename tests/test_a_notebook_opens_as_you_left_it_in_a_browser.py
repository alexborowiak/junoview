"""A notebook's page keeps its arrangement and your place on it, in Chromium.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).

1. After a reload every open notebook has its hidden cells, pins, folded
   sections, filters, sizes and Raw or Tree again, and a group its filters;
   so has a page saved as a file, each file its own.
2. A view worn by a notebook is taken off it: the notebook has its own
   filters and sizes again, and the view its tab.
3. The cell being read stays where it is through the filters, the sizes and
   Raw, also when the outline took you to it.
4. Collect stands at the end of a card's head, also when it is pointed at.
"""

from __future__ import annotations

import json

from junoview.notebook.parser import parse_notebook
from junoview.render.page import render_html
from test_reader_and_app_keep_what_you_did_in_a_browser import (  # noqa: F401
    BAR,
    TABS,
    _ctx,
    _md,
    _open,
    _tab,
    browser,
    served,
)

PLOT = ('<svg xmlns="http://www.w3.org/2000/svg" width="640" height="480" '
        'viewBox="0 0 640 480"><path d="M0 480L640 0" stroke="#124"/></svg>')


def _cells(name):
    cells = [_md("top", f"# The {name}")]
    for s in ("Data", "Results", "Summary"):
        cells.append(_md(s, f"## {s}"))
        for k in range(2):
            cells += [
                _md(f"{s}{k}", "Some words about it.\n\n" * 3),
                {"cell_type": "code", "id": f"{s}{k}", "metadata": {},
                 "execution_count": 1,
                 "source": f"# {s} figure {k}\nplot({k})\n" + "x = 1\n" * 9,
                 "outputs": [{"output_type": "display_data", "metadata": {},
                              "data": {"image/svg+xml": PLOT}}]},
                {"cell_type": "code", "id": f"{s}{k}p", "metadata": {},
                 "execution_count": 2, "source": "print(word)", "outputs": [
                     {"output_type": "stream", "name": "stdout",
                      "text": "said\n"}]}]
    return {"cells": cells, "metadata": {}, "nbformat": 4,
            "nbformat_minor": 5}


def _files(served, *names):  # noqa: F811
    made = []
    for n in names:
        made.append(served["root"] / f"{n}.ipynb")
        made[-1].write_text(json.dumps(_cells(n)), encoding="utf-8")
    return served["serve"](made)


SHELL = ".nbshell:not([hidden]) "
CARD = SHELL + ".content .card[data-anchor='cell:%s']"
VIEW = ".ab-tab[data-abtab='view']"
FILTERS = ".ab-tab[data-abtab='filters']"

#: how the notebook on screen is arranged
LOOK = """()=>{const sh=document.querySelector('.nbshell:not([hidden])'),
  q=s=>[...sh.querySelectorAll('.content '+s)]
    .map(c=>c.dataset.anchor||c.querySelector('h1,h2,h3').textContent);
  return {hidden:q('.card.cell-off'),pinned:q('.card.is-pinned'),
    folded:q('.section.sec-collapsed'),
    filters:['plots','markdown','code','output'].map(k=>
      document.querySelector('#tv-'+k+' .tvstate').textContent),
    as:['raw','tree'].filter(c=>sh.classList.contains(c)),
    sizes:['--fzall','--mdscale'].map(k=>
      sh.style.getPropertyValue(k)||'1')};}"""


def _press(pg, selector):
    pg.evaluate("s=>document.querySelector(s).click()", selector)
    pg.wait_for_timeout(250)


def _reload(pg):
    pg.wait_for_timeout(1500)          # the arrangement is saved at idle
    pg.reload(wait_until="load")
    pg.wait_for_selector(".nbshell .card", state="attached")
    pg.wait_for_timeout(900)


# ------------------------------------------------------------- 1. a reload


def test_a_reload_brings_every_notebook_back_as_it_was(served):  # noqa: F811
    ctx, errors = _ctx(served), []
    pg = _open(ctx, _files(served, "first", "second"), errors)
    _tab(pg, "first")
    _press(pg, CARD % "Data0" + " .cell-eye")
    _press(pg, CARD % "Data1" + " .cell-pin")
    _press(pg, SHELL + ".content .section:nth-of-type(3) .sec-chev")
    _press(pg, "#tv-output")
    first = pg.evaluate(LOOK)
    assert first["hidden"] == ["cell:Data0"]
    assert first["pinned"] == ["cell:Data1"] and len(first["folded"]) == 1
    _tab(pg, "second")
    _press(pg, "#tv-plots")
    _press(pg, "#fig-smaller")
    _press(pg, "#md-bigger")
    _press(pg, "#view-tree")
    second = pg.evaluate(LOOK)
    assert second["as"] == ["tree"] and second["hidden"] == []
    assert first["filters"] != second["filters"]
    first["sizes"] = second["sizes"]   # one pair for what is open
    assert "1" not in second["sizes"]
    # the second is not looked at until the page has loaded twice: what is
    # kept for it is not written over meanwhile
    for _ in range(2):
        _reload(pg)
        _tab(pg, "first")
        assert pg.evaluate(LOOK) == first
    _tab(pg, "second")
    assert pg.evaluate(LOOK) == second
    # the tree is fitted to its frame, as when it was first opened
    assert pg.evaluate("""()=>{const s=document.querySelector(
      '.nbshell:not([hidden]) .tree-scroll');
      return s.scrollWidth-s.clientWidth}""") <= 1
    ctx.close()
    assert not errors, errors


def test_a_groups_filters_are_its_notebooks_after_a_reload(served):  # noqa: F811
    def menu(name, item):
        pg.locator(".tab:visible").filter(has_text=name).first.click(
            button="right")
        pg.locator("[role=menuitem]:visible").filter(
            has_text=item).first.click()
        pg.wait_for_timeout(400)

    def states():
        out = []
        for name in ("first", "second", "third"):
            _tab(pg, name)
            out.append(pg.evaluate(LOOK)["filters"][1])
        return out

    ctx, errors = _ctx(served), []
    pg = _open(ctx, _files(served, "first", "second", "third"), errors)
    menu("second", "Add to new group")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(400)
    menu("third", "Add to “")
    _tab(pg, "second")
    _press(pg, "#tv-markdown")
    was = states()
    assert was[1] == was[2] != was[0]
    _reload(pg)
    assert states() == was
    ctx.close()
    assert not errors, errors


def test_a_page_saved_as_a_file_opens_as_you_left_it(browser, tmp_path):  # noqa: F811
    """Two saved pages of one name share the browser's store, as every file
    opened from a disk does, and each is arranged by itself."""
    pages = []
    for d in ("a", "b"):
        (tmp_path / d).mkdir()
        pages.append(tmp_path / d / "report.html")
        pages[-1].write_text(render_html(parse_notebook(_cells(d))),
                             encoding="utf-8")
    ctx, errors = _ctx({"b": browser}), []

    def look(f, *presses):
        pg = _open(ctx, f.as_uri(), errors)
        for p in presses:
            _press(pg, p)
        pg.wait_for_timeout(1500 if presses else 0)
        got = pg.evaluate(LOOK)
        pg.close()
        return got

    bare = look(pages[1])
    mine = look(pages[0], CARD % "Data0" + " .cell-eye",
                CARD % "Data1" + " .cell-pin", "#tv-markdown", "#md-bigger")
    assert mine["hidden"] == ["cell:Data0"]
    assert mine["pinned"] == ["cell:Data1"]
    assert look(pages[0]) == mine and look(pages[1]) == bare
    ctx.close()
    assert not errors, errors


# --------------------------------------------- 2. a view of the notebook


def test_a_view_gives_the_notebook_its_own_look_back(served):  # noqa: F811
    ctx, errors = _ctx(served), []
    pg = _open(ctx, _files(served, "first"), errors)
    _press(pg, "#tv-markdown")
    _press(pg, CARD % "Data0" + " .cell-eye")
    own = pg.evaluate(LOOK)
    pg.click("#ab-newview")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=15000)
    pg.keyboard.type("Talk")
    pg.keyboard.press("Enter")
    pg.wait_for_function(BAR, timeout=15000)
    _press(pg, "#tv-plots")
    _press(pg, "#md-bigger")
    _press(pg, CARD % "Data1" + " .cell-eye")
    worn = pg.evaluate(LOOK)
    assert all(worn[k] != own[k] for k in ("filters", "sizes", "hidden"))
    pg.wait_for_timeout(1500)
    # Done puts it away: the notebook is itself again, the tab stays
    pg.click("#sb-done")
    pg.wait_for_timeout(600)
    assert not pg.evaluate(BAR) and "Talk" in pg.evaluate(TABS)
    assert pg.evaluate(LOOK) == own
    # ...and opens it again; so does leaving by the notebook's own tab
    _tab(pg, "Talk")
    assert pg.evaluate(BAR) and pg.evaluate(LOOK) == worn
    _tab(pg, "first")
    assert not pg.evaluate(BAR) and pg.evaluate(LOOK) == own
    # what is kept for the notebook is its own look, view open or not
    _tab(pg, "Talk")
    _reload(pg)
    assert pg.evaluate(LOOK) == own
    ctx.close()
    assert not errors, errors


# ------------------------------------------------- 3. the cell being read


#: where a cell stands in the feed, or in Raw
TOP = """([cell,raw])=>Math.round(document.querySelector(
  '.nbshell:not([hidden]) '+(raw?'.rawview .rawcell':'.content .card')
  +'[data-anchor="cell:'+cell+'"]').getBoundingClientRect().top)"""


def test_the_cell_being_read_stays_where_it_is(served):  # noqa: F811
    ctx, errors = _ctx(served), []
    pg = _open(ctx, _files(served, "first"), errors)

    def at(cell, raw=False):
        pg.wait_for_timeout(1300)      # the place is held for a second
        return pg.evaluate(TOP, [cell, raw])

    def held(button, cell, was, raw=False):
        pg.click(button)
        top = at(cell, raw)
        assert abs(top - was) <= 3, (button, was, top)

    # a filter pressed at one place, then the outline to another
    pg.mouse.move(800, 400)
    pg.mouse.wheel(0, 700)
    pg.wait_for_timeout(600)
    pg.click("#tv-code")
    pg.click(SHELL + ".nav .navitem[href='#"
             + pg.get_attribute(CARD % "Results1", "id") + "']")
    was = at("Results1")
    assert 0 < was < 400
    held("#tv-code", "Results1", was)
    held("#tv-markdown", "Results1", was)
    pg.click(VIEW)
    for b in ("#fig-smaller", "#fig-smaller", "#md-bigger", "#md-size-val",
              "#fig-size-val"):
        held(b, "Results1", was)
    # Raw opens at it and shuts at it, or where it was read on to
    held("#view-raw", "Results1", was, raw=True)
    held("#view-raw", "Results1", was)
    pg.click("#view-raw")
    pg.wait_for_timeout(1300)
    pg.mouse.move(800, 400)
    pg.evaluate("""()=>document.querySelector(
      '.rawview .rawcell[data-anchor="cell:Summary1"]').scrollIntoView(
      {block:'center',behavior:'instant'})""")
    pg.mouse.wheel(0, 1)
    was = at("Summary1", raw=True)
    held("#view-raw", "Summary1", was)
    ctx.close()
    assert not errors, errors


# ----------------------------------------------------------- 4. Collect


def test_collect_stands_still_at_the_end_of_a_cards_head(served):  # noqa: F811
    ctx, errors = _ctx(served), []
    pg = _open(ctx, _files(served, "first"), errors)
    right = """c=>{const r=document.querySelector(c+' .cell-collect')
      .getBoundingClientRect();return [r.left,r.right].map(Math.round)}"""
    titled, bare = CARD % "Data0", CARD % "Data0p"
    title = "c=>document.querySelector(c+' .cardtitle').getClientRects().length"
    assert pg.evaluate(title, titled) and not pg.evaluate(title, bare)
    pg.locator(bare).scroll_into_view_if_needed()
    was = pg.evaluate(right, bare)
    assert was == pg.evaluate(right, titled)
    pg.hover(bare + " .cell-collect")
    pg.wait_for_timeout(400)
    assert pg.evaluate(right, bare) == was
    ctx.close()
    assert not errors, errors
