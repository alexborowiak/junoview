"""The strip frame, and an empty text box that stays.

The layout strip has an edge, a frame around it and an arrow below that
shows all options. A text box with no text stays when its object is
clicked.
"""

from __future__ import annotations

STRIPS = ("page-strip", "anim-strip", "shape-strip", "layout-strip")


def test_every_tile_strip_sits_in_a_frame_with_a_door(out):
    """Five strips, each in a frame that is the tall cell, each with a
    chevron at its end that names what it shows."""
    for sid in STRIPS:
        assert f'class="rbn-tall strip-frame" id="{sid}-frame"' in out, sid
        assert f'id="{sid}"\n' in out, sid
        assert f'<button class="strip-more" type="button" id="{sid}-more"' in out, sid
    # the strip itself is not the tall cell (the Keep up to date tiles are
    # three, never scroll, and keep their own tall cell)
    for cls in ("fx-strip page-strip", "fx-strip tx-strip", "fx-strip shape-strip",
                "fx-strip lay-strip"):
        assert f'class="rbn-tall {cls}"' not in out, cls
    assert 'class="rbn-tall fx-strip" id="anim-strip"' not in out
    # the door's words
    assert 'aria-label="Show every layout"' in out
    assert 'aria-label="Show every effect"' in out


def test_the_frame_has_an_edge_and_arrows_instead_of_a_scrollbar(out):
    """The gallery works the PowerPoint way: one row of whole tiles in
    sight, the rest wrapped beneath, an up/down/more column at the right,
    and no scrollbar."""
    assert (".strip-frame{display:flex;align-items:stretch;"
            "height:var(--rbn-band);") in out
    assert "::-webkit-scrollbar" not in out.split(".strip-frame{")[1][:1200]
    # 2px of padding, not 4: the frame is --rbn-band and the tile inside
    # it is --rbn-tile-h, so a row still starts at an exact multiple of
    # --rbn-tile-h + --rbn-tile-gap and the arrows' ROW step (60, in
    # 55-sections-and-strip.js) still lands on a whole tile.
    assert (".strip-frame>.fx-strip{height:calc(var(--rbn-band) - 2px);\n"
            "  padding:2px 4px 0;box-sizing:border-box;") in out
    assert "flex-wrap:wrap;align-content:flex-start;overflow:hidden;" in out
    assert ("width:calc(4 * var(--rbn-tile-w) + 3 * var(--rbn-tile-gap)"
            " + 8px);}") in out
    assert (".strip-frame>.fx-strip.page-strip,\n"
            ".strip-frame>.fx-strip.trans-strip{\n"
            "  width:calc(3 * var(--rbn-tile-w) + 2 * var(--rbn-tile-gap)"
            " + 8px);}") in out
    assert ".strip-nav{flex:none;width:18px;display:flex;flex-direction:column;" in out
    for sid in STRIPS:
        assert f'<button class="strip-prev" type="button" id="{sid}-prev"' in out, sid
        assert f'<button class="strip-next" type="button" id="{sid}-next"' in out, sid
    assert "var ROW=60;" in out
    assert "prev.setAttribute('aria-disabled',top<=1?'true':'false');" in out
    # the first time the strip has a height, the lit tile is scrolled into
    # view; every later resize only re-reads the ends
    assert "          if(!shownH&&strip.clientHeight) reveal();" in out
    assert "          shownH=strip.clientHeight;\n          ends();" in out
    start = out.index('.strip-more[aria-expanded="true"]')
    rule = out[start:out.index("}", start)]
    assert "var(--accent-deep,var(--cyan-deep))" in rule


def test_show_all_moves_the_strip_into_a_window_and_back(out):
    """The strip element itself goes into the window, so every tile keeps
    the wiring its builder gave it; the overlay owner hides the window,
    and the observer puts the strip home."""
    assert "function stripMoreBoot(){" in out
    assert "  stripMoreBoot();" in out
    assert "panel.className='sh-menu strip-all';" in out
    assert "panel.id=strip.id+'-all';" in out
    assert "panel.appendChild(strip);" in out
    assert "frame.insertBefore(strip,nav||more);" in out
    assert "}).observe(panel,{attributes:true,attributeFilter:['hidden']});" in out
    assert "setTimeout(function(){overlayHide(panel);},0);" in out
    assert ".sh-menu.strip-all .fx-strip{display:flex;flex-wrap:wrap;" in out
    # the ribbon layouts move the frame, strip and button together (and a
    # segmented run: B I U travel as one)
    assert "el.closest('.opt-drop,.strip-frame,.rbn-cell')" in out


def test_an_empty_text_box_stays_visible(out):
    # the edge, without permanent generated "Type…" copy
    assert ".deck.editing .an-item.an-text .an-tx:empty::before{" not in out
    # the text is the box's own child, so the selector uses `>`
    assert ".deck.editing .an-item.an-text:not(.sel):has(>.an-tx:empty){" in out
