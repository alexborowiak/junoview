"""Group folding in the ribbon.

When a row is wider than the window and the whole density ladder has been
tried, the rightmost group becomes one worded button over a popover holding
its row, and again until the bar fits. The tests drive this in a browser.
"""

from __future__ import annotations


def test_a_group_that_does_not_fit_folds_into_one_door(out):
    """The last rung of the ladder. Unfold everything before measuring, fold
    from the right until it fits; never fold the fixed groups or a mode's
    exit; a layout unfolds all before it moves anything.
    """
    assert "function rbnFoldGroup(g){" in out
    assert "function rbnUnfoldGroup(g){" in out
    assert "function rbnUnfoldAll(){" in out
    # the ladder is asked of states (ribbonFitClimb): every rung is a state
    # with nothing folded, and bringing the row to a state opens every
    # group it does not fold, before anything is measured
    climb = out.split("  function ribbonFitClimb(ctx){")[1].split("\n  }\n")[0]
    assert "nostatus:k>=5?1:0,tight:0,F:[]});" in climb
    assert "      if(is&&!want) rbnUnfoldGroup(g);\n" in out
    # after every other rung, the rightmost group that may fold, until it
    # fits. "Over" means overflowed or wrapped onto the shelf's line, since
    # a wrapping bar never overflows
    assert "    while(!ctx.stale&&over(st)&&guard++<12){" in climb
    # a group marked rbn-foldfirst folds before the rest (Home's Sections,
    # so This slide and Save version keep their row)
    assert "        return x.classList.contains('rbn-foldfirst')" \
        "&&hasRow(x);});\n" \
        "      var g=ff.length?ff[ff.length-1]\n" \
        "        :(cand.length?cand[cand.length-1]:null);\n" \
        "      if(!g||!hasRow(g)) break;" in climb
    assert "    if(m.cw===W) return m.wrapped||m.sw>W+1;\n" in out
    assert "      else if(Math.abs(r.top-top)>1) wrapped=true;\n" in out
    # ...and the groups the greedy pass folded before the wide one that
    # made the row fit are offered their row back, leftmost first
    assert "    byLeft(st.F.slice()).forEach(function(g){" in climb
    assert "      if(!over(t)) st.F=F;\n" in climb
    # the real row moves into the popover; nothing is copied
    assert "    menu.appendChild(row);\n" in out
    assert "    if(row) g.insertBefore(row,wrap);\n" in out
    # the button is words plus an icon, named for the group: one tall tile,
    # the group's own icon over its name
    assert "btn.innerHTML=bic(g.getAttribute('data-fold-ic')||'menu')" in out
    # the button shows its current choice under the name, with a no-break
    # space before the chevron so it stays with the last word of a name the
    # button wraps
    assert ("+'<span>'+esc(name)+'\\u00a0\\u25be</span><span class=\"rbn-foldval\">"
            "</span>';") in out
    # rightmost on screen, since flex order decides the visual order
    # (read off the groups' rects when the row is measured, ribbonFitMeasure)
    assert "      if(lefts) lefts.push([r.left,i]);\n" in out
    assert "      lefts.sort(function(p,q){return p[0]-q[0];});\n" in out
    # Quick animate is not on the ribbon, so it has no guard here
    never_fold = out.split("  var RBN_NEVER_FOLD=[")[1].split("];")[0]
    for never in ("'rbn-fixed'", "'rbn-cancel'", "'rbn-nofold'",
                  "'rbn-paragrp'"):
        assert never in never_fold, never
    climb = out.split("  function ribbonFitClimb(ctx){")[1].split("\n  }\n")[0]
    assert ("        for(var k=0;k<RBN_NEVER_FOLD.length;k++)\n"
            "          if(g.classList.contains(RBN_NEVER_FOLD[k])) return false;") \
        in climb
    # a layout moves atoms out of rows; nothing may be folded meanwhile
    assert "if(typeof rbnUnfoldAll==='function') rbnUnfoldAll();" in out
    # the popover is never wider than the window
    assert ".sh-menu.rbn-foldmenu{display:block;width:auto;padding:8px 10px;" in out
    assert "  max-width:calc(100vw - 16px);box-sizing:border-box;}" in out


def test_insert_is_tiles_a_named_cell_and_a_drawing_group(out):
    """The kinds of text box are tiles in the row (lit while armed, click
    again to put the tool down); Notebook cell has its name; Chart is not on
    the ribbon; and the armed mode is a group of its own with its name, a
    short hint and Cancel.

    The tile shows the style's name rather than an "Aa" specimen, which
    says the same thing in half the height.
    """
    assert 'id="tx-strip"' in out and "function txStripBoot(){" in out
    assert "  txStripBoot();" in out
    assert "b.className='fx-tile tx-tile';" in out
    assert "t.className='tx-tile-n';t.textContent=r[1];" in out
    assert "ic.textContent='Aa';" not in out
    # the registry tells the strip when a type comes or goes
    assert "if(typeof txStripSync==='function') txStripSync(true);" in out
    # setTool lights the armed tile and shows the Drawing group
    assert "if(typeof txStripSync==='function') txStripSync();" in out
    # (Images by default; setTool moves it to whichever of Images and Text
    # armed the tool)
    assert 'class="rbn-grp rbn-cancel" data-tab="images"' in out
    assert ("if(at==='images'||at==='text'||at==='code') "
            "cg.setAttribute('data-tab',at);") in out
    assert "var drawing='<span><b>Drawing: '+esc(word)+'</b></span>'" in out
    assert "if(stc.innerHTML!==drawing) stc.innerHTML=drawing;" in out
    assert (".deck.erc-tight .et-status>span:not(:first-child){display:none;}"
            in out)
    assert "<span>From notebook</span></button>" in out   # a tile
    assert 'id="ins-chart"' not in out and "var ic2=$('#ins-chart');" not in out
    # ...and the shapes are tiles of their own
    assert 'id="shape-strip"' in out and "function shapeStripBoot(){" in out
    assert 'id="sh-btn"' not in out


def test_the_page_size_is_tiles_and_tokens_have_a_plain_name(out):
    """Eight page-size presets drawn at their own proportion, the one in use
    lit, from the same table the menu used; and Colours & spacing is the
    name for design tokens.
    """
    assert 'id="page-strip"' in out and 'id="page-menu"' not in out
    assert "o.className='fx-tile page-tile';" in out
    assert "var k=Math.min(26/pg.aw,18/pg.ah);" in out
    assert "$$('#page-strip .page-tile').forEach(function(o){" in out
    assert "function closePageMenu(){}" in out
    # ...and it is the Palette, with a tooltip that says what a named colour
    # is
    assert "Theme colours</button>" in out
    assert ".page-ico{display:block;border:1.5px solid currentColor;" in out


def test_a_born_empty_text_box_says_it_is_there(out):
    """The faint box edge remains; generated words do not."""
    assert '.deck.editing .an-item.an-text .an-tx:empty::before{' not in out
    assert ".an-item.an-text:not(.sel):has(>.an-tx:empty){" in out
    # (the gallery is named for what you do with it)
    assert "if(lab) lab.textContent='Add animation';" in out
    assert "if(lab) lab.textContent=st.fig?'Panel sequence':'Text sequence';" in out
