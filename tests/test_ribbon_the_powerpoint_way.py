"""The ribbon follows PowerPoint's model: controls of one kind look alike,
menus nest, and objects have x-y position, width and height controls.
"""

from __future__ import annotations


def test_menus_nest_instead_of_closing_their_parent(out):
    """The overlay owner keeps a stack: a menu opened from inside an open
    popover or window keeps its parent; an outside click closes,
    innermost first, only what it was outside of; Escape peels one."""
    assert "var overlayStack=[];" in out
    assert "var inside=o.menu.contains(menu)||(btn&&o.menu.contains(btn));" in out
    assert "if(inside) keep.push(o); else overlayCloseOne(o);" in out
    assert "overlayStack.splice(at).reverse().forEach(overlayCloseOne);" in out
    # the menus a press is outside of are weighed by one function,
    # overlayOutsideOf, for a press that reaches the document and for one
    # that stops its click
    assert "if(o.menu.contains(t)) break;" in out
    assert "overlayShut(overlayOutsideOf(e.target));" in out
    assert "function overlayCloseAll(){" in out
    # overlayNow is still the innermost, for the guards that ask
    assert ("overlayNow=overlayStack.length?"
            "overlayStack[overlayStack.length-1]:null;") in out


def test_the_grid_is_column_major_and_the_buttons_share_one_surface(out):
    assert ".rbn-row{display:grid;grid-auto-flow:column;" in out
    assert "grid-template-columns:repeat(var(--rbn-cols" not in out
    # these have one surface at rest, not flat floating text with icons.
    # The one rule covers every kind of ribbon control.
    assert (".edit-tools .dbtn.rbn-sm,.edit-tools .dbtn.etm,.edit-tools .fx-tile,\n"
            ".edit-tools .dbtn.lay,.edit-tools .rbn-cell .dbtn,"
            ".edit-tools .rbn-foldbtn{\n"
            "  background:var(--rbn-btn);border:1px solid var(--rbn-btn-bd);\n"
            "  border-radius:6px;box-shadow:none;}") in out
    assert ("border-color:transparent;background:transparent;box-shadow:none;}"
            not in out)
    assert ('body.th-colorful .edit-tools .dbtn:not([aria-pressed="true"])'
            ':not(:hover),') in out


def test_the_kinds_of_text_box_are_tiles_again(out):
    """The kinds of text box are one tile per named kind, in a frame with
    the same arrows every other gallery has. The Text tab has the width for
    them, since Insert is split into Images and Text."""
    assert 'class="rbn-tall strip-frame" id="tx-strip-frame"' in out
    assert 'class="fx-strip tx-strip" id="tx-strip"' in out
    assert "var rows=[['','Text box',null]];" in out
    assert "rows.push([id,styleDef(id).label,styleDef(id)]);" in out


def test_x_y_width_and_height_sit_on_the_object_tab(out):
    for cid in ("fmt-geom-xy", "fmt-geom-wh", "rb-x", "rb-y", "rb-w", "rb-h"):
        assert f'id="{cid}"' in out, cid
    # (an object in line with a logbook's words has no place of its own)
    assert "show('#fmt-geom-xy',hasBox&&!inLine);show('#fmt-geom-wh',hasBox);" \
        in out
    # (the ribbon's alone: the pane they were mirrored in is gone, and its
    # angle is #rb-rot beside them)
    assert "var GEO_HOSTS=['#rb-'];" in out
    for cid in ("fmt-geom-ang", "rb-rot", "rb-len"):
        assert f'id="{cid}"' in out, cid
    assert ("geoEach(k,function(el){geoSet(el,'value','');"
            "geoSet(el,'disabled',true);});") in out
    assert "if(e.key==='Enter') el.blur();" in out
    # governed, so the completeness audit stays quiet
    assert "var FMT_MANUAL=('#fmt-geom-xy #fmt-geom-wh #fmt-lhwrap '" in out
    assert ".rbn-geom input{width:54px;height:24px;" in out


def test_a_tooltip_is_a_bubble_not_a_button(out):
    # above every window and sheet: the tip is about what the pointer is on
    assert (".apptip{position:fixed;z-index:2147483600;"
            "background:var(--tooltip-bg);" in out)
    tip = out.split(".apptip{")[1][:400]
    assert ("border:1px solid color-mix(in srgb,var(--accent) 33%,transparent);"
            not in tip)
    assert "    },520);" in out
