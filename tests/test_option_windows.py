"""Windows of options: a worded button opens a window of controls.

These pin the shape of the layout: the real controls live inside the
windows in the markup, one owner opens every window, and a ribbon layout
resolves a member to its window. What the windows do when used was checked
in a browser, since a string in the page cannot tell whether a button opens.
"""

from __future__ import annotations

import re

from junoview import assets


def _window(out: str, wrap_id: str) -> str:
    """The markup of one window, from its wrapper to its panel's end."""
    i = out.index(f'id="{wrap_id}"')
    j = out.index("</div>\n              </span>", i)
    return out[i:j]


def test_the_text_group_is_three_doors_not_fifteen_buttons(out):
    """Font holds the typeface, the size and the four emphasis toggles;
    Paragraph holds alignment, the list toggles, the box indent, both
    spacings and the curve; Styles stays as it was. The controls keep
    their ids: there is still exactly one Bold in the application.
    """
    # The everyday text controls (bold, italic, underline, strikethrough,
    # the two lists, the three alignments, typeface and size) sit on the
    # row, so the Font window no longer exists.
    for gone in ('id="fmt-fontwrap"', 'id="fmt-font-btn"',
                 'id="fmt-font-menu"'):
        assert gone not in out, gone
    for cid in ("fmt-font", "fmt-sizecell", "fmt-szwrap", "fmt-size",
                "fmt-smaller", "fmt-bigger", "fmt-strike"):
        assert f'id="{cid}"' in out, cid
    style = out[out.index('id="tx-run-style"'):out.index('id="tx-run-align"')]
    assert 'id="fmt-strike"' in style
    para = _window(out, "fmt-parawrap")
    for cid in ("fmt-para", "fmt-para-menu", "fmt-para-ind",
                "fmt-para-curve"):
        assert f'id="{cid}"' in para, cid
    # list levels are immediate actions on the ribbon, not hidden behind
    # the catch-all Paragraph window
    assert 'id="tx-list-levels"' in out
    for cid in ("fmt-outdent", "fmt-indent"):
        assert f'id="{cid}"' in out and f'id="{cid}"' not in para, cid
    # line spacing has its own button on the row
    assert 'id="fmt-lhwrap"' not in para
    assert 'id="fmt-lh-btn"' in out and 'id="fmt-lh-menu"' in out
    for cid in ("fmt-bullets", "fmt-numbers"):
        assert f'id="{cid}"' not in para, cid
    for cid in ("fmt-al-left", "fmt-al-center", "fmt-al-right"):
        assert f'id="{cid}"' in out, cid
    # the old Spacing and Layout doors are gone; the wrapper stays because
    # showFmt governs spacing by kind (a table's words take it too)
    assert 'id="fmt-lh"' not in out
    assert "wireFloatDropdown('fmt-parawrap'" not in out
    assert "function buildParaPanel(){" in out
    assert "function buildSpacingRows(){" in out
    for cid in ("fmt-bold", "fmt-font", "fmt-bullets", "fmt-smaller"):
        assert out.count(f'id="{cid}"') == 1, cid
    # a window that fills itself when it opens is not empty just because it
    # is closed, or the Paragraph button would vanish for every text box
    assert "if(panel.dataset.built) return;" in out


def test_a_line_s_options_are_six_doors_not_one_window(out):
    """A line's options are six buttons on the row, each a short strip.

    One window would cover the line being changed."""
    assert 'id="fmt-linewrap"' not in out and 'id="fmt-line-menu"' not in out
    for cid in ("fmt-stylewrap", "fmt-swwrap", "fmt-tailwrap", "fmt-headwrap",
                "fmt-hszwrap", "fmt-bendwrap"):
        assert f'<span class="sh-drop" id="{cid}">' in out, cid
    for cid in ("fmt-style-menu", "fmt-sw-menu", "fmt-tail-menu",
                "fmt-head-menu", "fmt-hsz-menu", "fmt-bend-menu"):
        assert f'id="{cid}"' in out, cid
    assert "if(menu.closest&&menu.closest('.opt-panel')) return;" not in out
    # the stacked columns that held them are gone
    assert "rbn-stack rbn-cols" not in out


def test_the_source_window_holds_the_provenance_family(out):
    """Source leads the object row and its provenance actions stay visible.

    The old second-click source drawer made the most important path and
    refresh actions needlessly hard to find, so the real buttons now share
    the row with the Source label.
    """
    src = _window(out, "fmt-srcwrap")
    for cid in ("fmt-src", "fmt-src-menu", "fmt-locate", "fmt-prov",
                "fmt-revert", "fmt-lockver", "fmt-replace"):
        assert f'id="{cid}"' in src, cid
    # Refresh from file sits on the row beside the path
    assert 'id="fmt-imgrefresh"' not in src and 'id="fmt-imgrefresh"' in out
    css = assets.deck_css()
    assert ".et-fmt #fmt-path{order:-2;}" in css
    assert ".et-fmt #fmt-srcwrap{order:-1;}" in css
    assert 'class="sh-drop opt-drop src-flat"' in out
    assert 'class="rbn-grp rbn-sources" data-tab="object"' in out
    assert 'id="fmt-srcwrap"\n                data-flat="1"' in out
    assert 'data-flat="1"' in src
    # flat only while shown: the wrapper's [hidden] must win
    assert ("#fmt-srcwrap.src-flat:not([hidden]),\n"
            "#fmt-srcwrap.src-flat:not([hidden]) #fmt-src-menu{\n"
            "  display:contents!important;}" in css)
    assert "#fmt-srcwrap.src-flat[hidden]{display:none!important;}" in css
    assert ('.rbn-fontgrp{order:0;}' in css
            and '.rbn-paragrp{order:1;}' in css)
    assert (".deck.erc-tight .seq-cell:not(.fmt-path)>span:not(:first-child)"
            in css)
    # Caption and Crop stay outside: one creates, one is the common edit
    assert 'id="fmt-caption"' not in src and 'id="fmt-cropwrap"' not in src


def test_one_owner_opens_every_door_from_the_boot_sequence(out):
    """No per-window JS: every .opt-drop is wired by optPanelBoot, from
    the boot sequence, through the one transient-menu owner. A window is
    exclusive, floats clear of the ribbon's clip, and closes on Escape or a
    click away, while a click inside keeps it open.
    """
    assert "function optPanelBoot(){" in out
    assert "  optPanelBoot();" in out
    assert "overlayShow(door,panel);floatMenu(door,panel);" in out
    # Source-style windows close as a row acts, in capture so a row that
    # stops propagation still closes the window it sits in
    assert "if(panel.dataset.close) panel.addEventListener('click'," in out
    # an open window is redrawn for whatever is selected now
    assert "function optPanelsSync(){" in out
    assert "if(typeof optPanelsSync==='function') optPanelsSync();" in out
    # ...and closed when the selection goes away
    assert "if(typeof optPanelsClose==='function') optPanelsClose();" in out


def test_a_door_shows_when_anything_behind_it_would(out):
    """showFmt says so explicitly for each window, and syncOptDoors is
    the safety net: a heading over an empty row goes with the row, and a
    door over an empty window goes too.
    """
    assert "show('#fmt-sizecell',isText||cellText||isTbl);" in out
    assert "show('#fmt-parawrap',isText&&isNum);" in out
    assert "show('#fmt-lh-btn',(isText||isTbl)&&isNum);" in out
    assert "show('#fmt-srcwrap',srcOn);" in out
    assert "function syncOptDoors(){" in out
    assert "    syncOptDoors();\n" in out
    # every new id is governed, so the completeness audit stays quiet
    for cid in ("#fmt-sizecell", "#fmt-lh-btn", "#fmt-para-ind",
                "#fmt-al-left", "#fmt-al-center", "#fmt-al-right",
                "#fmt-srcwrap", "#fmt-src"):
        assert cid in out[out.index("var FMT_MANUAL="):
                          out.index("function fmtAllIds(){")], cid


def test_a_ribbon_layout_places_a_window_where_its_first_member_went(out):
    """A member resolves to its window: Bold lives inside the Font window,
    so Font lands in the Familiar ribbon's Font group and Paragraph in its
    Paragraph group.
    """
    assert "function rbnResolve(cid,atoms){" in out
    assert "var a=rbnResolve(cid,atoms);" in out
    assert "if(!a||used[a.id]) return;" in out
    # the audit does not count two members of one window as a duplicate
    assert "if(r&&r.id!==cid){seen[r.id]=1;return;}" in out


def test_deselecting_hides_only_the_outermost_governed_control(out):
    """Deselecting hides only the outermost governed control.

    If every governed id is hidden one by one, a button inside a governed
    wrapper is never shown again (only its wrapper is), so the Colour group,
    Arrange, Styles, Spacing, Layout, the size field and the opacity slider
    all disappear after the first deselection, which happens at boot.
    """
    assert "var gov=fmtGovernedSet();" in out
    assert "if(!inner) el.hidden=true;" in out
    assert "function fmtGovernedSet(){" in out
    # and the colour wrappers copy their button's state after it is set,
    # not before -- read first, Colour was one selection behind
    i = out.index("show('#fmt-fillcol-btn',showBg&&kind!=='rect');")
    j = out.index("if(cb&&cw) cw.hidden=cb.hidden;")
    assert i < j


def test_escape_closes_the_window_and_nothing_else(out):
    """An open menu is the innermost state. Escape closes it in capture and
    stops the key there, so the ladder (drop the tool, drop the selection,
    leave the editor) does not also fire.
    """
    # the overlay owner keeps a stack; Escape peels the innermost
    i = out.index("if(e.key!=='Escape'||!overlayStack.length) return;")
    block = out[i:i + 900]
    assert "e.preventDefault();e.stopPropagation();" in block
    # in a logbook the caret goes back to the words, not to the button
    assert block.index("overlayClose();") < block.index(
        "if(typeof lbCaretBack==='function'&&lbCaretBack()) return;")
    assert "},true);" in block
    assert "if(typeof overlayNow!=='undefined'&&overlayNow) return;" in out


def test_the_windows_are_styled_as_rooms(out):
    """Tall windows scroll, hidden means hidden whatever display a row
    asked for, and the ribbon's cell-sizing and density rungs do not
    reach inside.
    """
    assert re.search(r"\.sh-menu\.opt-panel\{[^}]*max-height:min\(72vh,560px\);"
                     r"overflow-y:auto", out)
    assert ".opt-panel [hidden]{display:none!important;}" in out
    assert ".opt-panel .dbtn.etm,.opt-panel .dbtn.rbn-sm{height:auto!important;" in out


def test_the_decks_type_is_one_window_under_design(out):
    """The deck's type is one window under Design.

    The whole-deck commands are real buttons at the foot of the Text styles
    window. The style manager builds its rows into a list container so a
    rebuild leaves them standing. Design tokens and Standardise stay beside
    it because neither is type.
    """
    i = out.index('id="dsg-style-menu"')
    j = out.index("</div>\n              </span>", i)
    win = out[i:j]
    for cid in ("dsg-style-list", "dsg-scale-down", "dsg-scale-up",
                "dsg-restyle"):
        assert f'id="{cid}"' in win, cid
    # the Style system screen is not one of them: it has one button, which
    # carries the handler itself
    assert 'id="dsg-design"' not in out
    assert 'id="dsg-design-btn"' in out
    assert "    var b=$('#dsg-design-btn');" in out
    assert 'id="dsg-tokens"' not in win and 'id="dsg-std"' not in win
    assert 'id="dsg-tokens"' in out and 'id="dsg-std"' in out
    assert "var list=$('#dsg-style-list')||menu;" in out
    assert "list.innerHTML='';" in out
    # the button goes through the one owner, like every other window
    assert "overlayShow(btn,menu);floatMenu(btn,menu);" in out


def test_insert_is_three_groups_that_say_what_a_tool_is_for(out):
    """Place a thing of a known kind, write in one of three notations, draw
    with an armed tool. The buttons keep their ids.
    """
    for lab in ("Pictures", "Media", "Notebooks and notes", "Write",
                "Draw"):
        assert f">{lab}</span>" in out, lab
    # the Objects tab places pictures, media, then notebooks and notes,
    # then has Shapes, Draw and Drawing (shown only while a tool is
    # armed); Text has Write to itself
    assert out.count('data-tab="images" data-fold-ic=') == 6
    # Text is only its compact write gallery; presentation-wide styles live
    # on Home because they also govern colours and non-text objects.
    # Links is Link's own group, beside Write
    assert out.count('data-tab="text" data-fold-ic=') == 2
    assert 'data-tab="text" data-fold-ic="link"' in out
    assert 'data-tab="insert"' not in out
    # the whole-deck scale and re-apply redraw the open window's list,
    # now that they sit inside it
    assert "if(styleMgrSync) styleMgrSync();" in out
    # no Insert tab: the one Insert is a flip book's, on its Object tab
    assert out.count(">Insert</span>") == 1
    assert 'rbn-flipins" data-tab="object"' in out
    assert ".rbn-write{order:6;}" in out and ".rbn-draw{order:6;}" in out
