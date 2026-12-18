"""A notes page has no row over its notes, and the boards' rows stay on one.

A notes page's search and views are on its ribbon's Home (Search, View) and
its order on the View tab (Order ▾), so Take a note is at the top of the page
and the ribbon fits them as it fits every group, never on a second row.
File control's Notes keeps its bar over the notes, which must not wrap to two
lines at 1100 px: it steps down as the ribbon does. The take-a-note row and
the selection's bar do not wrap either. The wiring is pinned as text;
tests/test_notes_rows_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets


def _group(html, cls):
    at = html.index(f'class="rbn-grp {cls}')
    return html[at:html.index('<span class="rbn-lab">', at)]


def test_a_notes_page_has_no_bar_over_its_notes():
    deck = assets.deck_js()
    board = lift_fn(deck, "jnBoard")
    # the bar is File control's and the pane's; a page's search and views
    # are the ribbon's own controls
    assert "var bar=jnEl('div','jn-bar');\n    if(!onPage) main.appendChild(bar);" \
        in board
    assert "var qw=null,q=onPage?document.getElementById('jn-q'):null;" in board
    assert "if(onPage) seg=document.getElementById('jn-views');" in board
    assert "if(seg&&!onPage){" in board
    # the ribbon's controls are bound once (a board is drawn again for each
    # page opened) and act on the board on screen
    boot = lift_fn(deck, "jnHomeSearchBoot")
    for ev, fn in (("input", "qInput()"), ("focus", "qFocus()"),
                   ("blur", "qBlur()")):
        assert (f"q.addEventListener('{ev}',function(){{if(jnUp()) "
                f"jnPageB.{fn};}});") in boot, ev
    assert "if(jnUp()) jnPageB.qKey(e);});" in boot
    assert "if(qw){\n      q.addEventListener('input',B.qInput);" in board
    home = lift_fn(deck, "jnHomeBoot")
    assert "acts[b.id]=function(){jnFoldShut(b);jnHomeView(b.dataset.view);};" \
        in home
    assert "'jn-sort':function(b){jnSortMenu(b);}" in home
    assert "jnHomeSearchBoot();" in home
    # a board drawn in the same place retires the one before, which then
    # draws nothing into the ribbon's controls the two share
    assert "jnBoards.forEach(function(b){if(b.host===host) b.gone=true;});" \
        in board
    assert "if(!host.isConnected||B.gone) return;" in board
    # Ctrl+F and / on a notes page: Home's field, with Home brought up (and
    # the tools, if folded away), the note being taken (which puts Home's
    # groups away) kept and closed first
    assert ("if(onPage&&!q.getClientRects().length){\n"
            "          if(ribbonFolded()) setRibbonFold(false);\n"
            "          setTab('home');") in board
    assert "if(onPage&&B.take){B.take.close();setTimeout(go,30);}" in board
    keys = lift_fn(deck, "jnPageKey")
    assert "else if(low==='f') jnPageB.find();" in keys
    assert "else if(k==='/') jnPageB.find();" in keys
    css = assets.deck_css()
    # Take a note at the top, under the ribbon
    assert ".jn-k-page .jn-main{padding-top:18px;}" in css
    assert ".jn-k-page .jn-bar" not in css


def test_search_and_view_are_on_home_and_order_on_view():
    html = assets.deck_html()
    search = _group(html, "rbn-jnsearch")
    # a field two buttons tall, which keeps its row (Ctrl+F types in it)
    assert 'class="rbn-grp rbn-jnsearch rbn-nofold" data-tab="home"' in search
    assert 'data-kinds="notes"' in search
    assert ('<input\n                id="jn-q" type="search" '
            'placeholder="Search notes"') in search
    assert 'aria-label="Search notes"' in search
    view = _group(html, "rbn-jnview")
    assert 'data-tab="home"' in view and 'data-kinds="notes"' in view
    # the views as tiles, icon over word, in the old row's order, the one on
    # now pressed; Gallery, Dates and Table wait for something to show
    words = ["Grid", "List", "Gallery", "Board", "Dates", "Table", "Graph"]
    at = [view.index(f"<span>{w}</span>") for w in words]
    assert at == sorted(at)
    assert view.count('class="fx-tile big-tile"') == 8
    for w in ("gallery", "dates", "table"):
        tile = view[view.index(f'data-view="{w}"'):]
        assert tile.index("hidden") < tile.index(">"), w
    # New first, then Search and View, then Select and Filter
    order = [html.index(f'class="rbn-grp {c}') for c in (
        "rbn-jnnew", "rbn-jnsearch", "rbn-jnview", "rbn-jnpick",
        "rbn-jnfilt")]
    assert order == sorted(order)
    # Order is the View tab's first group: a tile that wears the order on now
    order_g = _group(html, "rbn-jnorder")
    assert 'data-tab="view"' in order_g
    assert html.index('class="rbn-grp rbn-jnorder"') < html.index(
        'class="rbn-grp rbn-jnshow"')
    assert 'class="fx-tile big-tile rbn-tall has-val" id="jn-sort"' in order_g
    assert 'class="rbn-foldval" id="jn-sort-say"' in order_g
    # one control per thing: nothing of the old row is left a second copy
    assert html.count('id="jn-q"') == 1 and html.count('id="jn-sort"') == 1
    css = assets.deck_css()
    # with a note open, Home is its words' Font and Paragraph
    assert (".deck.kind-notes.jn-oncard #edit-tools :is(.rbn-jnnew,"
            ".rbn-jnsearch,.rbn-jnview,.rbn-jnfilt,.rbn-jnpick)") in css
    # the field narrows on the rungs that tighten the row
    for rung in (".deck.erc2 .edit-tools .jn-rq{width:210px;}",
                 ".deck.erc3 .edit-tools .jn-rq{width:180px;}",
                 ".deck.erc-tight .edit-tools .jn-rq{width:160px;}"):
        assert rung in css, rung


def test_the_ribbon_says_what_the_board_shows():
    deck = assets.deck_js()
    board = lift_fn(deck, "jnBoard")
    # pressed and shown as the board is drawn; a tile come or gone, or
    # another order, fits the ribbon again
    # (a notes page's Table is always there)
    assert ("var w=b.dataset.view,off={table:o.kind==='page'\n"
            "            ?/^(bin|tpl)$/.test(B.st.view):!tt,") in board
    assert "if(off!==undefined&&b.hidden!==off){b.hidden=off;moved=true;}" \
        in board
    assert "say.textContent=jnSortWords(jnPref('sort','mine'));moved=true;}" \
        in board
    assert "if(moved&&onPage) scheduleRibbonFit();" in board
    # the same orders in File control's list and View's Order ▾
    assert "var JN_SORTS=[['mine','Custom order'],['edited','Last edited']," \
        in deck
    assert "JN_SORTS.forEach(function(s){" in board
    menu = lift_fn(deck, "jnSortMenu")
    assert "jnFoldShut(b);jnPrefSet('sort',s[0]);jnBoardsDraw();});" in menu
    assert "if(s[0]===cur){r.classList.add('on');" in menu


def test_the_rows_never_wrap():
    css = assets.deck_css()
    assert ".jn-k-control .jn-bar,.jn-selbar{flex-wrap:nowrap;}" in css
    assert ".jn-take:not(.is-on){flex-wrap:nowrap;}" in css
    # the search gives way first; nothing else is squeezed narrower than
    # its words (Grid, List, Table and Graph were once cut off in their box)
    assert ".jn-k-control .jn-q{min-width:120px;}" in css
    assert ".jn-k-control .jn-bar>:not(.jn-q):not(.jn-spring){flex:none;}" \
        in css


def test_the_bar_steps_down_as_the_ribbon_does():
    board = lift_fn(assets.deck_js(), "jnBoard")
    # 1. Order's word goes, 2. a View door, 3. the order in the door too
    assert "bar.classList.toggle('jn-bar-s1',s>=1);" in board
    assert "if(viewDoor){seg.hidden=s>=2;viewDoor.hidden=s<2;}" in board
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
    # comes and goes on File control's bar
    assert "if(!viewDoor||bar.hidden||!bar.isConnected) return;" in board
    assert board.count("barFit(true);") == 3
    assert "if(onPage) scheduleRibbonFit(); else barFit(true);" in board
    assert "barFit();selFit();takeFit();" in board
    assert "ro.observe(list);ro.observe(selbar);ro.observe(takeH);" in board
    assert "if(!onPage) ro.observe(bar);" in board


def test_what_does_not_fit_is_under_more():
    deck = assets.deck_js()
    board = lift_fn(deck, "jnBoard")
    # the selection's bar (File control's and the pane's; a notes page has
    # the ribbon's Selected group): Copy first, then Archive, Type, Labels,
    # Colour, Pin, each at the top of More, opening at More
    assert "if(!onRbn) selFolds.unshift({b:b,ic:ic,lab:lab.replace(' ▾','')," \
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
