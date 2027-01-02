"""Ribbon and menu layout and wording: group order, the Present tab, Layers
on Home, Full screen beside Present, names such as "Animation" and "Page
numbers", and plain wording for Theme colours and mismatched text.
"""

from __future__ import annotations

import re

import junoview.assets as assets


def _row(html: str, label: str) -> list[str]:
    fmt = html.index('<div class="edit-tools ribbon"')
    lab = html.index('<span class="rbn-lab">' + label + "</span>", fmt)
    row = html.rfind('<span class="rbn-row">', fmt, lab)
    return re.findall(r'\bid="([a-z0-9-]+)"', html[row:lab])


def test_design_and_animation_are_ordered_as_asked(out):
    assert ".rbn-slide{order:0;}" in out
    assert ".rbn-anim{order:1;}" in out
    # the three are sections of the one Timing button
    assert ".rbn-timing{order:2;}" in out
    # both come after the choosers, packed rather than pushed; Build order is
    # at the front, where the Animation panel's button can never be squeezed
    # off the row
    assert ".rbn-build{order:8;}" in out
    assert ".rbn-order{order:0;}" in out
    html = assets.deck_html()
    lay = _row(html, "Layout")
    # Spacing is a group of its own, so this is six buttons in three columns
    assert "hm-lay-tidy" not in lay
    assert "dsg-tidy" in lay
    assert ".rbn-spacing{order:2;}" in out
    assert "dsg-tidy" not in _row(html, "Background")


def test_the_words_the_review_asked_for(out):
    html = assets.deck_html()        # the renderer turns each icon token into svg
    assert '<i data-ic="numbers"></i> Page numbers</button>' in html
    assert '><i data-ic="play"></i> Animation panel</button>' in html
    assert "<span>Animation</span>" in out   # the pane's own name
    assert "Theme colours</button>" in out
    assert "Palette</button>" not in out
    assert "menuHead(m,deckColWord().toLowerCase()).appendChild(qBtn(" in out
    # the note says what the panel is, not how the cascade works: it names
    # the five colours the rows are, over a preview made of exactly those
    # five, and the explanation is the heading's "?"
    assert ("    menuHead(m,deckColWord().toLowerCase()).appendChild("
            "qBtn('The five colours every '") in out
    assert "    var pv=document.createElement('div');pv.className='tok-preview';" \
        in out


def test_the_masters_panel_is_a_panel(out):
    assert (".sh-menu.mast-panel{display:block;position:fixed;left:auto;right:16px;"
            "top:110px;") in out
    assert "width:320px;max-height:70vh;overflow-y:auto;" in out


def test_the_present_tab_and_its_buttons(out):
    assert 'id="rbn-tab-present" role="tab" data-tab="present"' in out
    # Images and Text are separate tabs, and a talk of several presentations
    # has a tab
    assert ("var TABS=['home','images','text','design','folder','animation',"
            "'view',\n    'present','code','object','style'];") in out
    assert "{id:'view',label:'View'},{id:'present',label:'Present'}" in out
    for cid in ("pr-here", "pr-start", "pr-presenter", "pr-talk", "pr-notes",
                "pr-tap", "pr-trace"):
        assert f'id="{cid}"' in out, cid
    assert '<span class="rbn-lab">Play</span>' in out
    assert '<span class="rbn-lab">During the talk</span>' in out
    # every button presses the menu row of the same name
    assert "[['pr-here','pl-here'],['pr-start','pl-start']," in out
    assert "function presentTabSync(){" in out
    # ...and is lit as that row is ticked
    assert "        row.getAttribute('aria-pressed')||'false');" in out
    assert "  presentTabBoot();" in out
    assert 'body.th-colorful .rbn-grp[data-tab="present"]{' in out


def test_full_screen_is_up_top_and_layers_is_on_home(out):
    # Full screen is in View's Window group, a group of its own that folds
    # into its own door
    win = out.split('class="rbn-grp rbn-window" data-tab="view"')[1].split(
        ">Window</span>")[0]
    assert 'class="fx-tile view-tile rbn-tall" id="vw-full"' in win
    assert "['vw-full','Full screen']," not in out          # no longer folds with View
    assert 'class="fx-tile big-tile" id="hm-layers"' in out
    assert '<span class="rbn-lab">Show</span>' in out
    assert ("hl.setAttribute('aria-pressed',"
            "ob.getAttribute('aria-pressed')||'false');") in out


def test_big_screen_text_and_readable_style_system(out):
    assert "@media (min-width:1600px){" in out
    # half a step over the resting 12px: a whole step folded a group on a
    # 1800px monitor
    assert "  .edit-tools .dbtn.rbn-sm,.edit-tools .dbtn.etm{font-size:12.5px;}" in out
    # names are uniform navigation; only the preview wears a style
    # (tall enough for a g: the box clips what does not fit)
    assert (".dg-name{line-height:1.35;min-width:0;overflow:hidden;\n"
            "  text-overflow:ellipsis;white-space:nowrap;font-size:13px;") in out
    assert "    spec.style.background=deckPageBg();" in out
    assert ".dg-sub{margin:0 0 10px;font-size:12.5px;" in out


def test_mismatched_text_in_plain_words(out):
    assert "return 'These boxes match. With the '+d.label" in out
    assert "act.textContent='Give all '+f.band.boxes.length+' the '" in out
    assert "alt.textContent='Just make the boxes match';" in out
    assert "+'longer match the style'," in out
    # what a card is, in the title's "?"
    assert "Finds text and figures that look as if they should match" in out
