"""Align and equal gaps on the Object tab's row, with keys.

These pin the seams; the browser half (test_align_on_the_row_in_a_browser)
clicks and types.
"""

from __future__ import annotations

import re

from helpers_js import lift_fn
from junoview import assets


def _page():
    return assets.load("html/deck.html")


def test_the_six_aligns_pair_down_the_grid_and_the_gaps_stand_apart():
    page = _page()
    grp = page[page.index('id="al-grp"'):page.index('id="al-gaps-grp"')]
    # column-major: Left over Top, Centre over Middle, Right over Bottom
    assert re.findall(r'id="(al-[a-z]+)"', grp) == [
        "al-grp", "al-left", "al-top", "al-hcenter", "al-vmiddle", "al-right",
        "al-bottom", "al-lab"]
    gaps = page[page.index('id="al-gaps-grp"'):]
    gaps = gaps[:gaps.index("</span>\n          </span>")]
    assert 'id="al-gaps-h"' in gaps and 'id="al-gaps-v"' in gaps
    assert "> Left to right</button>" in gaps
    assert ">Equal gaps</span>" in page
    # the gaps stand down before the aligns do
    assert 'id="al-grp" data-tab="object"\n            data-fold-ic="align" ' \
        'data-spare="1"' in page
    assert 'data-fold-ic="align" data-spare="2"' in page


def test_every_key_on_a_button_is_a_key_that_works():
    page = _page()
    js = assets.deck_js()
    said = dict(re.findall(
        r'data-al-do="([a-z:]+)"\s+hidden aria-keyshortcuts="Alt\+Shift\+([A-Z])"',
        page))
    assert len(said) == 8, said
    m = re.search(r"var ALIGN_KEYS=\{(.*?)\};", js, re.S)
    keys = {v: k[-1] for k, v in re.findall(r"(Key[A-Z]):'([a-z:]+)'",
                                            m.group(1))}
    assert keys == said
    # every button says its key in its tooltip as well
    for do, k in said.items():
        assert f'(Alt+Shift+{k})"' in page, do


def test_the_keys_and_buttons_do_the_menus_verbs():
    js = assets.deck_js()
    assert "if(e.altKey&&e.shiftKey&&!ctrl&&any&&ALIGN_KEYS[e.code]){" in js
    do = lift_fn(js, "alignDo")
    assert "distributeSel(v.slice(2))" in do and "alignSel(v)" in do
    assert "b.addEventListener('click',function(){alignDo(v);});" in js
    assert "alignRowBoot();" in assets.load("js/deck/99-boot.js")
    assert "alignRowSync(n);" in lift_fn(js, "arrangeMenuSync")


def test_one_object_is_said_to_line_up_with_the_page():
    sync = lift_fn(assets.deck_js(), "alignRowSync")
    assert "var hide=n<(gaps?3:1);" in sync
    assert "'Align to the '+to" in sync


def test_the_fitter_lets_the_shortcut_groups_go_before_the_readout():
    climb = lift_fn(assets.deck_js(), "ribbonFitClimb")
    assert "g.classList.contains('rbn-alignrow')" in climb
    assert ("L.splice(5+k,0,{nohint:1,erc:3,nostatus:0,tight:0,"
            "F:spare.slice(0,k+1)});") in climb
    css = assets.load("css/deck.css")
    assert ".deck .edit-tools .rbn-grp.rbn-alignrow.rbn-folded{display:none;}" \
        in css


def test_every_layout_keeps_them_beside_arrange():
    lay = assets.load("js/deck/07-ribbon-layouts.js")
    n = lay.count("'fmt-alignwrap',")
    assert n == 8
    assert lay.count("'fmt-alignwrap',\n         'al-left','al-top',"
                     "'al-hcenter','al-vmiddle','al-right','al-bottom',\n"
                     "         'al-gaps-h','al-gaps-v',") == n
