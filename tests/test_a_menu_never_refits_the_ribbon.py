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

Nor is a menu being open part of the key. <body>'s classes are in the key, so
an open menu puts none there: the first fit under it would be a new one, which
unfolds the groups to measure them, and the first pick in a folded group's menu
would close it. Driven in the same file.
"""

from __future__ import annotations

import re

import pytest

from helpers_js import js_engine, lift_fn, run_fn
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
    pops = lift_fn(_src(), "ribbonFitClosePops")
    assert "if(!m.hidden&&!ribbonPopInUse(m)) overlayHide(m);" in pops


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_pop_up_is_in_use_while_a_menu_of_its_own_is_open():
    in_use = """function inUse(menuAt,btnAt){
      var menu={},btn=btnAt&&{getClientRects:function(){
        return btnAt==='gone'?[]:[{}];}};
      var pop={contains:function(n){return n===pop
        ||(n===menu&&menuAt==='in')||(n===btn&&btnAt!=='out');}};
      var overlayStack=[{btn:{},menu:pop}];
      if(menuAt) overlayStack.push({btn:btn,menu:menu});
      """ + lift_fn(_src(), "ribbonPopInUse") + """
      return ribbonPopInUse(pop);}"""
    # where the menu open over the pop-up is, and the button that opened it
    cases = [
        (None, None, False),        # the pop-up alone
        ("in", "in", True),         # the Shadow menu
        ("in", None, True),
        ("out", "in", True),        # the colour menu, lent to the deck
        ("out", "gone", False),     # the group has left the row
        ("out", "out", False),      # another control's menu
        ("out", None, False),       # a menu at the pointer
    ]
    got = run_fn(in_use, "inUse", [[m, b] for m, b, _ in cases])
    assert got == [used for _, _, used in cases]


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_fit_closes_a_menu_whose_button_has_gone():
    # The buttons are {bar, shows}. `then`: shows as its menu opened. All
    # shapes opens its window from a button that is never on show, and the
    # window stays. `fold`: its group has been folded since, and is on the
    # row or not; `off`: the button itself has gone from the group.
    lost = """function lost(list){
      var bar={contains:function(b){return b.bar;}};
      var overlayStack=[],i=0;
      function overlayCloseOne(){} function overlaySync(){}
      function getComputedStyle(e){
        return {position:'fixed',display:e.off?'none':'flex'};}
      """ + lift_fn(assets.load("js/deck/45-images.js"), "overlayShow") + """
      """ + lift_fn(_src(), "ribbonLostMenus") + """
      """ + lift_fn(_src(), "ribbonFoldedAway") + """
      list.forEach(function(x){
        var now=x.then,menu={n:i++,contains:function(){return true;}};
        var door=x.fold&&{hidden:true,parentNode:{getClientRects:function(){
          return x.fold==='row'?[{}]:[];}}};
        var btn=x.btn===0?null:{bar:x.bar,off:x.off,parentNode:door,
          closest:function(){return door||null;},getClientRects:function(){
          return now?[{}]:[];}};
        overlayShow(btn,menu);now=x.now;});
      return ribbonLostMenus(bar).map(function(m){return m.n;});}"""
    got = run_fn(lost, "lost", [[[
        {"bar": True, "then": True, "now": True},      # still on the row
        {"bar": True, "then": True, "now": False},     # its table deleted
        {"bar": True, "then": False, "now": False},    # All shapes
        {"bar": False, "then": True, "now": False},    # not the ribbon's
        {"btn": 0},                                    # a menu at the pointer
        # an effect picked, and the group with the button folded for it
        {"bar": True, "then": True, "now": False, "fold": "row"},
        # folded, and gone from the row or from the group
        {"bar": True, "then": True, "now": False, "fold": "gone"},
        {"bar": True, "then": True, "now": False, "fold": "row", "off": 1},
    ]]])
    assert got == [[1, 6, 7]]


def test_a_choice_inside_a_dropdown_is_not_a_door_s_readout():
    calc = lift_fn(_src(), "rbnReadoutCalc")
    assert "if(row&&ribbonInMenu(c,row)) return false;" in calc


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_menu_being_open_is_not_part_of_the_key():
    src = _src()
    assert ("ribbonClsLess(document.body.className,ribbonBodyVolatile),"
            in lift_fn(src, "ribbonFitInput"))
    # opening and shutting a menu leaves <body>'s classes alone
    imgs = assets.load("js/deck/45-images.js")
    for name in ("overlaySync", "overlayCloseOne", "overlayClose",
                 "overlayShow", "overlayHide"):
        assert "document.body.class" not in lift_fn(imgs, name), name
    # the editor's own marks on <body> are left out of the key
    in_key = ("function inKey(c){" + lift_fn(src, "ribbonBodyVolatile")
              + lift_fn(src, "ribbonClsLess")
              + "return ribbonClsLess(c,ribbonBodyVolatile);}")
    got = run_fn(in_key, "inKey",
                 [["files-top light slide-editing deck-open"]])
    assert got == ["files-top light"]
