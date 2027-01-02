"""The animation surface: tabs, panel and names.

These pin the shape of the Animation tab and its panel. What it does was
driven in a browser.

The animation options are in the Animation tab, adding an appear animation
takes few clicks, there is no pop-up in the Animation tab, and the "Click
things in order" options sit after a divider on the ribbon. The reading
order is named plainly.
"""

from __future__ import annotations

import re

import pytest

from helpers_js import js_engine, lift_fn, lift_var, run_fn
from junoview import assets

DECK = assets.deck_js()


def test_an_entrance_is_the_animation_tabs_job(out):
    """The Object tab has no copy of the effect buttons or the by-bullet
    trio: a selection is animated from the Animation tab. The Object tab is
    the more crowded of the two, and a second copy would crowd it further,
    for example hiding the text size."""
    assert 'class="rbn-grp rbn-fx" data-tab="object"' not in out
    for cid in ("none", "appear", "fade", "rise", "zoom"):
        assert f'id="fmt-fx-{cid}"' not in out, cid
    for gone in ("var OBJ_FX=", "var OBJ_BY=", "#fmt-fx-none #fmt-fx-appear",
                 'id="tx-run-by"', 'id="fmt-by-all"'):
        assert gone not in out, gone
    # what animRibbonSync is left holding is the Animation tab's own
    assert ("      if(typeof galSync==='function'&&$('#anim-strip')) galSync();") in out
    # the gallery and the timing group are untouched
    assert 'id="anim-strip"' in out and 'id="anim-by-all"' in out
    # Source and Picture stay on Object. Typography is a focused Style tab.
    # Clones share while a clone is selected
    assert len(re.findall(
        r'class="rbn-grp[^\"]*" data-tab="object"', out
    )) == 11  # includes Shape, and a selected flip book's Insert and
    # Flip book sections
    assert 'class="rbn-grp rbn-fontgrp" data-tab="style"' in out
    assert 'class="rbn-grp rbn-paragrp" data-tab="style"' in out


def test_setting_the_order_happens_in_the_panel(out):
    """The pointing mode's controls are not on a bar across the top of the
    window or on the ribbon. Arming the mode opens the Animation panel, and
    cfgSeq draws the count, the chooser and the three verbs there, where
    there is room for all of them."""
    assert 'id="seqbar"' not in out
    assert 'class="rbn-grp rbn-seq"' not in out
    for gone in ("seq-what", "seq-fx", "seq-btns"):
        assert f'id="{gone}"' not in out, gone
    assert "    if(on&&typeof animPaneOpen==='function') animPaneOpen();" in out
    assert "    if(typeof animCfgSync==='function') animCfgSync();" in out
    assert "if(typeof syncRibbonGroups==='function') syncRibbonGroups();" in out
    # arming lands you on the tab the door is on
    assert "if(typeof setTab==='function') setTab('animation');" in out
    # the same three verbs, the same keys on the same chooser
    assert "  function cfgSeq(host){" in out
    assert "    u.addEventListener('click',function(){seqUndoOne();});" in out
    assert "    d.addEventListener('click',function(){seqEnd(true);});" in out
    assert "    c.addEventListener('click',function(){seqEnd(false);});" in out
    # a plain name for the button: a verb, not a sentence
    # ...then "Quick animate" for the pointing mode
    assert re.search(r"Quick\s+animate</button>", out)
    assert "Set order</button>" not in out
    assert "things in order</button>" not in out


def test_the_order_you_point_is_the_order_of_the_slide(out):
    """Builds and the reading order are one order. Finish writes the clicked
    sequence as `rord` too, so figure numbers, One by one and the outline
    follow the same order, and with None it writes only the order, which is
    how you number things without animating them. The panel keeps its
    arrows for a nudge and says what it is."""
    assert "var hitList=seqArm.hits.slice();" in out
    assert "if(ro.length) s.rord=ro;" in out
    # the ribbon door for the panel is gone; the pane and the
    # right-click keep theirs, under a name that says what it is
    assert 'id="anim-order"' not in out
    assert ("menuHead(p,board?'order on the board':'order on this slide');"
            ) in out
    assert ("note.textContent='Things are numbered and read out in this "
            "order.'\n") in out
    assert "?'Set by you. Anything added later comes last'" in out


def test_the_timeline_has_a_door_on_the_animation_tab(out):
    """The Layers pane is the timeline, and the Animation tab has a button
    for it. Two buttons, one pane: this one drives Home's."""
    assert 'id="anim-layers"' in out
    assert "var ob=$('#objects-btn'); if(ob) ob.click();});" in out


def test_the_names_say_what_the_buttons_do(out):
    """The names say what the buttons do. One per click and All on one click
    say what happens to the whole slide; Animation order names the pane that
    lists the sequence; Quick animate names the pointing mode; the Effect
    label says when it is waiting."""
    assert "One per click</button>" in out
    # the other two are short and the group is named for whose builds they
    # are
    assert "All together</button>" in out
    assert "Remove all</button>" in out
    assert "Animation panel</button>" in out
    assert '<div class="selpane-h"><span>Animation</span>' in out
    assert ">Whole slide</span>" in out
    for gone in ("One by one</button>", "All at once</button>",
                 "Set order</button>", "Animations</button>"):
        assert gone not in out, gone


def test_the_layers_pane_has_a_small_organising_strip(out):
    """Every tool is words and an icon. The common Layers verbs are there
    only while the selection can use them; More contains only the less
    frequent reuse and inspection actions. A handle down the left
    edge resizes the pane, because a docked pane grows to the left and the
    native corner grip is invisible."""
    assert "function openSpActions(btn,acts){" in out
    assert "quickTool('frame','New folder'" in out
    assert "quickTool('copy','Duplicate'" in out
    assert "act(bic('swap')+' Match \u25be'" in out
    assert "tool(bic('menu')+' More ▾'" in out
    assert "if(on) tool(bic(ic)+' '+label,title,true,fn);" in out
    assert "sp-quick" not in out
    assert "tool3(" not in out and "var dp2=" not in out
    assert "grip.className='selpane-grip'" in out
    assert ".selpane-grip{position:absolute;left:0;top:0;bottom:0;width:7px;" in out
    assert ".deck{--pane-w:272px;}" in out


def test_the_order_panel_opens_on_the_right(out):
    """.sh-menu's left:0 must not win the over-constrained box, which would
    open the panel on the left over the slide. Pop-ups belong on the right,
    over nothing."""
    assert (".sh-menu.rd-order{display:block;position:fixed;left:auto;"
            "right:16px;top:110px;") in out


def _click_in_order(body):
    return ("function deep(o){return JSON.parse(JSON.stringify(o));}"
            "function repaintAnimation(){} function seqSync(){}"
            "function seqApplyBy(){} function seqInField(){return false;}"
            + "var mopAt={};"
            + "".join(lift_var(DECK, v) for v in (
                "FX_IN", "FX", "SEQ_FX", "SEQ_BY"))
            + "".join(lift_fn(DECK, f) for f in (
                "fxDef", "fxChange", "animGoes", "ensureOids", "seqOf",
                "seqHit", "seqUndoOne", "seqKeyDown"))
            + "var seqType='fade',seqBy='',seqDigit=0,"
            "seqArm={slide:0,base:3,n:0,hits:[]};" + body)


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_undo_the_last_one_gives_back_the_animation_there_was():
    src = "function go(had){" + _click_in_order(
        "var pres={slides:[{annots:[{oid:'a',anim:had},{oid:'b'}]}]},"
        "as=pres.slides[0].annots;seqHit(0);seqHit(1);var on=deep(as);"
        "seqUndoOne();seqUndoOne();return [on,as,seqArm.n];}")
    had = {"type": "zoom", "order": 0, "dur": 2, "parts": [0, 2]}
    on, after, n = run_fn(src, "go", [[had]])[0]
    assert on == [
        {"oid": "a", "anim": {"type": "fade", "order": 3, "dur": 2}},
        {"oid": "b", "anim": {"type": "fade", "order": 4}}]
    assert after == [{"oid": "a", "anim": had}, {"oid": "b"}] and n == 0


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_undo_the_last_one_is_of_the_object_pressed():
    """Something deleted from Layers meanwhile moves the others up the
    list; the press taken back is still that object's."""
    src = "function go(gone){" + _click_in_order(
        "var as=['a','b','c','d'].map(function(o){return {oid:o};}),"
        "pres={slides:[{annots:as}]};seqHit(1);seqHit(2);seqHit(3);"
        "as.splice(gone,1);seqUndoOne();"
        "return as.filter(function(a){return a.anim;}).map(function(a){"
        "return a.oid;});}")
    assert run_fn(src, "go", [[0], [1], [3]]) == [
        ["b", "c"], ["c"], ["b", "c"]]


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_undo_the_last_one_gives_back_a_move_that_went_with_its_entrance():
    """With the effect set to None an object loses the move that brings it
    in; the other one it has stays, and both are back after Undo."""
    src = "function go(was){" + _click_in_order(
        "var pres={slides:[{annots:[was]}]},as=pres.slides[0].annots;"
        "seqType='none';seqHit(0);var on=deep(as);"
        "seqUndoOne();return [on,as];}")
    went, stays = {"k": "code", "at": 0, "in": 1}, {"k": "line", "at": 2}
    was = {"oid": "a", "anim": {"type": "appear", "order": 0},
           "paths": [went, stays]}
    on, after = run_fn(src, "go", [[was]])[0]
    assert on == [{"oid": "a", "paths": [stays]}] and after == [was]


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_click_in_order_takes_a_letter_and_leaves_ctrl_and_a_letter():
    src = "function go(key,how){" + _click_in_order(
        "var took=0,e={key:key,preventDefault:function(){took=1;},"
        "stopImmediatePropagation:function(){}};if(how) e[how]=true;"
        "seqKeyDown(e);return [took,seqType,seqBy];}")
    assert run_fn(src, "go", [
        ["g", ""], ["s", ""], ["s", "ctrlKey"], ["s", "metaKey"],
        ["f", "altKey"]]) == [
        [1, "zoom", ""], [1, "fade", "sent"], [0, "fade", ""],
        [0, "fade", ""], [0, "fade", ""]]
