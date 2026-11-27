"""What is inside a control's dropdown never makes the ribbon fit itself
again.

A dropdown (.sh-menu) floats over the page, so nothing in it changes what the
row needs. If it were part of the fit's key, opening the Shadow menu would
make the next showFmt (the first slider move in it) fit the row again, and a
fit folds and unfolds groups to measure them, which would take the open menu
out from under a drag. In a folded door the pop-up would close on the next
fit and take the Shadow menu with it, and a pick would change the door's
words and fit the row again. Driven in test_shadow_options_in_a_browser.py
and test_effect_sliders_in_a_browser.py.

A dropdown laid flat in the row (.opt-drop[data-flat], Source's menu) is the
row, and stays in the key, because its buttons are renamed and shown per
figure. Driven in test_a_menu_never_refits_the_ribbon_in_a_browser.py.
"""

from __future__ import annotations

import re

from helpers_js import lift_fn
from junoview import assets


def _src() -> str:
    return assets.load("js/deck/05-figures-and-ribbon.js")


def test_a_dropdown_is_not_part_of_a_group_s_signature():
    src = _src()
    inm = lift_fn(src, "ribbonInMenu")
    assert "el.closest('.sh-menu')" in inm and "n.contains(m)" in inm
    txt = lift_fn(src, "ribbonSigText")
    assert "if(!n.querySelector('.sh-menu')) return n.textContent;" in txt
    assert "NodeFilter.FILTER_REJECT" in txt
    sig = lift_fn(src, "ribbonGroupSig")
    assert "parts.push(ribbonSigText(n));" in sig
    assert "parts.push(n.textContent);" not in sig
    assert "if(ribbonInMenu(el,n)) continue;" in sig


def test_a_dropdown_laid_flat_in_the_row_is_the_row():
    src = _src()
    fl = lift_fn(src, "ribbonFloats")
    assert "return !(m.closest&&m.closest('.opt-drop[data-flat]'));" in fl
    assert "&&ribbonFloats(m);" in lift_fn(src, "ribbonInMenu")
    assert "&&ribbonFloats(x))" in lift_fn(src, "ribbonSigText")
    # the one flat dropdown, and what lays it in the row
    html = assets.load("html/deck.html")
    assert re.search(r'class="sh-drop opt-drop src-flat" id="fmt-srcwrap"'
                     r'\s+data-flat="1">', html)
    css = assets.load("css/deck.css")
    assert re.search(r"#fmt-srcwrap\.src-flat:not\(\[hidden\]\) "
                     r"#fmt-src-menu\{\s*display:contents!important;\}", css)


def test_a_door_s_pop_up_in_use_stays_open_through_a_fit():
    src = _src()
    pops = lift_fn(src, "ribbonFitClosePops")
    assert "if(!m.hidden&&!ribbonPopInUse(m)) overlayHide(m);" in pops
    use = lift_fn(src, "ribbonPopInUse")
    assert "return o.menu!==m&&m.contains(o.menu);" in use


def test_a_choice_inside_a_dropdown_is_not_a_door_s_readout():
    calc = lift_fn(_src(), "rbnReadoutCalc")
    assert "if(row&&ribbonInMenu(c,row)) return false;" in calc
