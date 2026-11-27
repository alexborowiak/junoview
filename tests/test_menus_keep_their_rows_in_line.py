"""Two menus keep their contents inside their boxes.

Rotate's angle row must not sit in the first of the menu's three grid cells,
or "° clockwise" runs past the menu's edge and its seventh tile sits on a row
alone. Present's custom-show rows are built as .dbtn, a centring flex box, so
they must not sit under rows written left-aligned in the markup.
"""

from __future__ import annotations

from junoview import assets


def test_the_angle_row_spans_the_rotate_menu():
    css = assets.load("css/deck.css")
    assert "#fmt-rot-menu{width:auto;min-width:190px;}" in css


def test_the_flip_menu_is_the_two_flips_and_straighten():
    js = assets.load("js/deck/40-captions-and-components.js")
    rot = js.split("wireFloatDropdown('fmt-rotwrap','fmt-rot','fmt-rot-menu',"
                   )[1].split("],'rot',")[0]
    order = [p.split("'")[0] for p in rot.split("['")[1:]]
    assert order == ["f:h", "f:v"]
    boot = js.split("  function rotDegBoot(){")[1].split("\n  }\n")[0]
    assert "st.innerHTML=bic('reset')+' Straighten';" in boot


def test_the_custom_show_rows_line_up_with_the_others():
    css = assets.load("css/deck.css")
    assert "#play-menu .dbtn.dc-mi{justify-content:flex-start;}" in css
    js = assets.load("js/deck/55-sections-and-strip.js")
    # the rows the rule is for: built as .dbtn .dc-mi in the play menu
    assert "        b.className='dbtn dc-mi';" in js
    assert "      nb.className='dbtn dc-mi';" in js
