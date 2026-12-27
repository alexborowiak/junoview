"""A folded group is a tall tile, the Timing row is full, and a layout
tile chooses while New slide adds.

Selecting a slide type highlights it; clicking it only marks it to be
added when New slide is clicked.
"""

from __future__ import annotations

import re

import junoview.assets as assets


def test_a_folded_group_is_the_one_tile_with_its_own_icon(out):
    assert "wrap.className='sh-drop rbn-foldwrap rbn-tall';" in out
    assert "btn.type='button';btn.className='fx-tile big-tile rbn-foldbtn';" in out
    assert "btn.innerHTML=bic(g.getAttribute('data-fold-ic')||'menu')" in out
    # 82 is the button's floor, not its width: a name wider than that
    # widens the button rather than being cut
    assert (".rbn-foldwrap .fx-tile.rbn-foldbtn{height:var(--rbn-tile-h);"
            "min-width:82px;}") in out
    html = assets.deck_html()
    groups = re.findall(
        r'<span class="rbn-grp[^"]*"(?: id="[a-z-]+")? data-tab="[a-z]+"[^>]*>', html)
    bare = [g for g in groups if 'data-fold-ic="' not in g]
    assert groups and not bare, bare


def test_the_delay_belongs_to_start_not_text_sequence():
    """Delay is conditional detail for After previous, so it stays in the
    Start row and precedes the independently foldable Text sequence
    group, separate from which text unit is animated.
    """
    html = assets.deck_html()
    start_group = html.index('id="anim-start-group"')
    start = html.index('id="anim-start"')
    cell = html.index('id="anim-delaycell"')
    sequence_group = html.index('id="anim-sequence-group"')
    by = html.index('id="anim-by"')
    assert start_group < start < cell < sequence_group < by
    delaywrap = html.index('id="anim-delaywrap"')
    assert cell < delaywrap
    # "Wait", as Configure and the effects' own pop-up have it
    assert '<span class="cell-lab">Wait</span>' in html[delaywrap:]
    js = assets.deck_js()
    assert "      if(dc) dc.hidden=!(st.on&&st.mode==='after');" in js


def test_a_layout_tile_chooses_and_new_slide_adds(out):
    # the strip's click remembers and highlights; it does not make a slide
    assert ("          if(sel==='#layout-strip'){\n"
            "            lsSet(newLayKey(),layout.id);\n"
            "            syncNewSlideMarks();\n"
            "            return;\n") in out
    assert "function syncNewSlideMarks(){" in out
    # by the arrangement's id, not its index
    assert "?(('arr:'+b.dataset.arrId)===key):(b.dataset.lay===key);" in out
    # a saved layout is chosen the same way, and New slide honours it
    assert "lsSet(newLayKey(),'arr:'+b.dataset.arrId);" in out
    assert "var hit=arrById(key.slice(4));" in out
    assert ("lay=lay||layoutById(/^arr:/.test(key)?newLayDefault():key)\n"
            "        ||layoutById(newLayDefault());") in out
    # the slide's own sweep leaves the strip alone
    assert ("var lays=['#layout-row','#layout-menu-grid'].map(" in out
            and "    lays[0].concat(lays[1])\n      .forEach(function(b){" in out)
    assert "newVersion(null,arr);" not in out
    assert ('aria-label="Layout for the next new slide: '
            'click one to choose it"') in out
