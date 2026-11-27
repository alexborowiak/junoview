"""Pin a cell past the filters, and mark the ones you want back.

Driven on the example notebook: pinning a card and then setting Output to
Off for the whole notebook leaves the pinned card's output showing while
its unpinned peer's output part goes `part-off`. The label button offers
reactions and categories, which can be combined on one cell, and the
symbols stay on the cell's existing sidebar row across a reload.
"""

from __future__ import annotations

from junoview import assets


def test_a_card_carries_a_pin_and_a_mark():
    import inspect

    from junoview.render import items
    code = inspect.getsource(items)
    assert 'class="cell-pin"' in code
    assert 'class="cell-mark" type="button" data-mark=""' in code
    # marks are not listed anywhere: they are drawn on the cell's own
    # outline row
    assert "navmarks" not in code


def test_pinned_means_the_filters_do_not_reach_it():
    """Every branch below decides what to fold and hide; a pinned cell
    wants none of it, so it is cleared and skipped rather than threaded
    through as one more exception."""
    app = assets.app_js()
    assert "        if(c.classList.contains('is-pinned')" in app
    assert "||c.classList.contains('cell-keep-visible')){" in app
    # the blanket strip must not include 'cell-off'. A pin is about the
    # filters; the cell's own eye is a deliberate press, and clearing it
    # here would make the eye on a pinned card look live and do nothing,
    # because the class goes straight back on at the next pass.
    assert "          var poff=c.classList.contains('cell-off');" in app
    assert "          c.classList.remove('collapsed','expanded');" in app
    assert "          c.classList.toggle('is-hidden',poff);" in app
    assert "          $$('.ot-stub',c).forEach(function(n){n.remove();});" in app
    assert "          if(pnav){pnav.classList.remove('nav-hidden');" in app
    assert "            pnav.classList.toggle('cell-off',poff);" in app
    # it is a skip, not a flag read further down
    i = app.index("        if(c.classList.contains('is-pinned')")
    j = app.index("        var off=c.classList.contains('cell-off');", i)
    assert "return;" in app[i:j]


def test_pinning_beats_hiding_by_hand(out):
    """The two say opposite things about one cell; the newer press is the
    one you meant."""
    app = assets.app_js()
    assert "        if(!st.p) setCellOff(id,false);" in app


def test_labels_are_multi_select_and_are_kept():
    app = assets.app_js()
    assert "  var MARK_GROUPS=[" in app
    assert "{k:'smile',ic:'smile',lab:'Smile'" in app
    assert "{k:'main',ic:'star',lab:'Main'" in app
    for tier in ("tier-1", "tier-2", "tier-3", "supplementary"):
        assert f"{{k:'{tier}',ic:'tag'" in app
    assert "function markTags(st){" in app
    # The former one-value `f` store remains readable so existing labels
    # do not disappear when the multi-label picker lands.
    assert "Array.isArray(st.tags)?st.tags:(st&&st.f?[st.f]:[])" in app
    assert "m[id]={p:next.p?1:0,tags:tags};" in app
    assert "function customTag(label){" in app
    # per notebook, so the pins on an analysis are there tomorrow
    assert "  var MARKKEY='semmarks:'+location.pathname;" in app
    assert "  function writeMarks(stem,m){" in app
    assert "    keyedPut(all,stem,m,Object.keys(m).length>0);" in app


def test_the_mark_rides_the_row_the_cell_already_has():
    """The mark rides the row the cell already has: paintMark puts the
    symbol on the cell's existing outline row, and nothing is copied into
    a separate list or moves."""
    app = assets.app_js()
    assert "  function renderMarks(shell,stem){" in app
    assert "h.textContent='pinned & marked';" not in app
    assert "shell.querySelector('.navmarks')" not in app
    assert "navmark-ic" not in app
    # the symbol, on the row, next to the eye
    assert "      var mk=nav.querySelector('.navitem-mk');" in app
    assert ("          nav.insertBefore(mk,nav.querySelector"
            "('.navitem-eye'));") in app
    # all facts show when a cell is pinned and has several labels
    assert "        if(st.p) mk.appendChild(glyph('pin','mk-i-pin'));" in app
    nav_tags = "tags.forEach(function(k){mk.appendChild(glyph(k,'mk-i-'+k));});"
    assert nav_tags in app
    css = assets.load("css/core.css")
    assert ".navitem-mk{flex:none;display:flex;align-items:center;" in css
    assert ".mk-i-pin{color:var(--cyan);}" in css
    assert ".mk-i-star{color:var(--amber,#f0a848);}" in css
    assert ".mk-i-smile{color:#8fbc68;}" in css
    assert ".mk-i-cat{font:600 8px/1 var(--mono);" in css
    assert ".card.is-pinned{border-color:var(--cyan-deep);}" in css
