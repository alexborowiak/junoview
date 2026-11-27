"""The notes board's rows stay on one row.

The board's bar (search, Order, Grid/List/Graph) must not wrap to two lines at
1100 px beside a project's files: it fits on one row the way the ribbon does,
never a second row. The bar, the take-a-note row and the selection's bar do
not wrap; each steps down as the board narrows. The wiring is pinned as text;
tests/test_notes_rows_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets


def test_the_rows_never_wrap():
    css = assets.deck_css()
    assert (".jn-k-page .jn-bar,.jn-k-control .jn-bar,.jn-selbar"
            "{flex-wrap:nowrap;}") in css
    assert ".jn-take:not(.is-on){flex-wrap:nowrap;}" in css
    # the search gives way first; nothing else is squeezed narrower than
    # its words (Grid, List, Table and Graph were once cut off in their box)
    assert ".jn-k-page .jn-q,.jn-k-control .jn-q{min-width:120px;}" in css
    assert ".jn-k-page .jn-bar>:not(.jn-q):not(.jn-spring)," in css


def test_the_bar_steps_down_as_the_ribbon_does():
    board = lift_fn(assets.deck_js(), "jnBoard")
    # 1. Order's word goes, 2. a View door, 3. the order in the door too
    assert "bar.classList.toggle('jn-bar-s1',s>=1);" in board
    assert "if(seg){seg.hidden=s>=2;viewDoor.hidden=s<2;}" in board
    assert "bar.classList.toggle('jn-bar-s3',s>=3);" in board
    assert "if(!jnRowOver(bar)&&qw.getBoundingClientRect().width>=150) break;" \
        in board
    assert "if(barStep>=3) [[sortSel,'Order'],[groupSel,'Group']]" in board
    css = assets.deck_css()
    assert ".jn-bar-s1 .jn-sort-t{display:none;}" in css
    assert ".jn-bar-s3 .jn-sort{display:none;}" in css
    # the lists keep their names with the words gone
    assert "sortSel.setAttribute('aria-label','Order');" in board
    # fitted as the board is drawn and as it changes size, and as Calendar ▾
    # comes and goes on a notes page's bar
    assert board.count("barFit(true);") == 3
    assert "barFit();selFit();takeFit();" in board
    assert "ro.observe(bar);ro.observe(selbar);ro.observe(takeH);" in board


def test_what_does_not_fit_is_under_more():
    deck = assets.deck_js()
    board = lift_fn(deck, "jnBoard")
    # the selection's bar: Copy first, then Archive, Type, Labels, Colour,
    # Pin, each at the top of More, opening at More
    assert "selFolds.unshift({b:b,ic:ic,lab:lab.replace(' ▾',''),title:title" \
        in board
    assert "pjtMenuRow(m,f.ic,f.lab,function(){f.fn(b);},f.title);});" in board
    assert "for(var i=0;i<selFolds.length&&jnRowOver(selbar);i++)" in board
    # the take-a-note row: from Today back, its words 110 px at the least
    assert "return !jnRowOver(takeH)&&(!tin||tin.getBoundingClientRect()" \
        ".width>=110);" in board
    # a row's end is inside its padding (the board's margin), which
    # scrollWidth does not see
    over = lift_fn(deck, "jnRowOver")
    assert "end=r.right-(parseFloat(cs.paddingRight)||0)" in over
