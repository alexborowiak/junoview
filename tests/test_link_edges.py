"""Link edges and show-all, checked in the page every run builds. The
behaviour is driven in test_link_edges_and_show_all_in_a_browser.py, which
is opt-in; this keeps the seams from being undone unnoticed."""

from __future__ import annotations

from junoview import assets


def test_words_with_nothing_round_them_get_one_inset(out):
    css = assets.deck_css()
    assert ".an-text.an-inset{padding:var(--in-y)" in css
    # the visible gap is equal on both sides of an unboxed text box
    assert "max(0px,calc(.7em - var(--in-y))) var(--in-x);" in css
    assert "calc(1.1em - var(--in-x))" not in css
    assert "calc(.7em - var(--in-y))" in css
    assert "if(a.bg===0&&(!a.bdc||a.bdc==='none')){" in out


def test_x_and_y_are_groups_and_saved_links_keep_their_meaning(out):
    assert "var LNK_AXES={x:'X position',y:'Y position'};" in out
    for row in ("['x',  'Left edges',", "['xc', 'Centres',",
                "['xr', 'Right edges',", "['y',  'Top edges',",
                "['yc', 'Centres',", "['yb', 'Bottom edges',"):
        assert row in out
    assert "lnkAxesLay(grid,axisRows);" in out
    # two objects line up one way across and one way down, from every door
    add = out[out.index("  function lnkAdd(sc,L,F,k){"):]
    assert add.index("lnkDrop(sc,L,F,r[0]);lnkDrop(sc,F,L,r[0]);") < 400


def test_what_hangs_on_the_drawing_is_carried_again_after_it(out):
    assert "var LNK_DRAWN=['xc','xr','yc','yb']" in out
    assert "lnkAlignSoon(starts);" in out
    assert "histSnap=histState();" in out
    # and never under the caret: a repaint shuts the box being typed in
    assert ("lnkPushFrom(sc,starts,\n"
            "        activeTextEditable()?lnkStored():null);") in out


def test_all_links_needs_no_selection_and_has_doors_that_do_not(out):
    html = assets.deck_html()
    assert 'id="vw-links"' in html and 'id="vw-links-menu"' in html
    assert "if(lnkGroupOn&&sel.length&&!lnkAllOn){" in out
    assert "'Connected group'" in out and "'Entire '+pageWord()" in out
    assert "function lnkConsolidatePlan(sc){" in out
    # a row that is on or off, on the page's menu where there is a link
    assert ("if(lnkAnyInDeck()) cmOn(row('Every link on the '+pageWord(),'',"
            "function(){\n      lnkAllSet(!lnkAllOn);},null,'route'),"
            "lnkAllOn);") in out
    assert "'vw-links':'show all links" in out


def test_a_snip_under_show_only_takes_what_can_be_seen(out):
    assert "(h.k||!p.only?[h.k]:p.only).forEach(function(k){" in out
