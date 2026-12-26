"""A calmer, shorter ribbon.

The tab row holds File, the tabs, Present and the zoom. Find is on Home's
Clipboard group; Full screen and Auto-hide are in a Window group on View
(with Side toolbar, and Compact's own switch). A group's name is out of the
bar's stack and shows under the group while the pointer rests on it or the
keyboard is inside it, so the bar is 67px, not 80. Compact restates the
height tokens (59px bar, 24px buttons, 50px tiles, 30px title row, 26px tab
row), is on wherever the page is not the app, and is remembered once chosen.

Some of these tests run the shipped functions, lifted out of the assembled
editor with what is around them stubbed.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn, lift_var


def _strip(html: str) -> str:
    return html[html.index('<div class="rbn-tabs" id="rbn-tabs"'):
                html.index('<div class="edit-tools ribbon"')]


def test_the_tab_row_holds_present_and_the_zoom():
    html = assets.deck_html()
    strip = _strip(html)
    assert (strip.index('id="dc-file"') < strip.index('class="rbn-tabset"')
            < strip.index('id="dc-play"') < strip.index('id="deck-zoombar"')
            < strip.index('id="rbn-fold"'))
    for gone in ('id="qat-find"', 'id="hm-find"', 'id="vw-full"',
                 'id="rbn-auto"', 'id="vw-compact"'):
        assert gone not in strip, gone
    # one face on the row: the buttons beside the tabs are the tabs' sans
    css = assets.deck_css()
    assert (".rbn-tabs #dc-file,\n.rbn-tabs .qat-playgrp .dbtn{height:22px;"
            "box-sizing:border-box;\n  padding:0 9px;line-height:1;"
            "font-family:var(--sans);font-size:12px;") in css
    assert "line-height:1;font-family:var(--sans);font-size:12px;white-space:nowrap;" \
        in css   # the zoom's
    # nothing is left styling the buttons that went
    assert ".rbn-tabs #qat-find" not in css and ".qat-full" not in css
    assert ".rbn-autobtn" not in css


def test_find_is_the_search_box_and_ctrl_f(out):
    # Home has no Find button: the Search box at the top right finds words,
    # and so does Ctrl+F
    html = assets.deck_html()
    assert 'id="hm-find"' not in html and 'id="qat-find"' not in out
    assert '<span class="rbn-lab">Clipboard</span>' in html
    assert "overlayShow($('#rbn-search-in')||null,pop);" in out
    assert "window.SemDeckFind=open;" in out
    assert "'hm-find'" not in out
    assert ("['#dc-save','#dc-play','#rbn-search-adv','#rbn-guides']"
            in out)
    assert "    ['#dc-undo','#dc-redo'].forEach(function(id){" in out


def test_the_window_group_on_view(out):
    html = assets.deck_html()
    view_end = html.index('<span class="rbn-lab">Panels</span>')
    win_at = html.index('<span class="rbn-grp rbn-window" data-tab="view"')
    assert view_end < win_at, "Window follows View"
    win = html[win_at:html.index('<span class="rbn-lab">Window</span>')]
    ids = [i for i in ("vw-full", "vw-side", "rbn-auto", "vw-compact")
           if f'class="fx-tile view-tile rbn-tall" id="{i}"' in win]
    assert ids == ["vw-full", "vw-side", "rbn-auto", "vw-compact"]
    # words plus icons, every one
    for word, ic in (("Full screen", "expand"), ("Side toolbar", "dockright"),
                     ("Auto-hide", "autohide"), ("Compact", "collapse")):
        assert f'<i data-ic="{ic}"></i> {word}</button>' in win, word
    # the handlers did not move with them: Full screen and Side toolbar are
    # wired by id, Auto-hide by initRibbonAuto, Compact by initRibbonDense
    assert "if(f) f.addEventListener('click',toggleEditFull);" in out
    assert "    var b=$('#rbn-auto');\n    if(b) b.addEventListener('click'," in out
    assert ("    var cp=$('#vw-compact');\n    if(cp) cp.setAttribute("
            "'aria-pressed',") in out
    assert ("    'vw-compact':'compact dense density smaller shorter ribbon "
            "less space',") in out


def test_the_names_show_on_hover_and_cost_the_bar_nothing():
    css = assets.deck_css()
    # in Compact; at full size the name stands under its group
    top = ".deck.rbn-dense:not(.rbn-side) .edit-tools .rbn-grp"
    # at rest a 1px clipped box: read out, and no wider than its group
    # (an invisible box past the group's edge widened the bar's scroll
    # width, which the fit and the never-wraps walk read)
    assert (top + ">.rbn-lab{position:absolute;\n  left:50%;top:calc(100% - 4px);"
            "transform:translateX(-50%);z-index:5;\n"
            "  width:1px;height:1px;padding:0;border:0;overflow:hidden;\n"
            "  clip-path:inset(50%);") in css
    assert "pointer-events:none;" in css[css.index(top + ">.rbn-lab{"):]
    assert (top + ":not(.rbn-folded):hover>.rbn-lab,\n"
            + top + ".rbn-kbd:not(.rbn-folded)>.rbn-lab{\n"
            "  width:auto;height:auto;padding:3px 8px;") in css
    assert "  animation:rbn-lab-in .12s .25s both;}" in css
    assert "@keyframes rbn-lab-in{from{opacity:0;}to{opacity:1;}}" in css
    # the side ribbon keeps the name as its column's heading
    assert ".deck.rbn-side .rbn-lab{order:-1;" in css
    # the keyboard's class moves nothing, so it never costs a fit
    js = assets.deck_js()
    # rbn-lone is written by sizeRibbonGroups before the fit, too
    assert ("'has-val':1,'shelf-open':1,'fmt-open':1,'rbn-kbd':1,"
            "'rbn-grow':1,") in js
    assert "  initRibbonNames();" in js


def test_the_bar_is_in_front_of_the_columns_handle():
    """#film-resize is fixed, 130 and the window's height; the bar was not
    positioned, so the handle lay over the first px of a group where the
    column meets the ribbon (its tooltip showed when hovering there)."""
    css = assets.deck_css()
    assert ".deck.editing>.edit-tools{position:relative;z-index:130;}" in css
    assert ".film-resize{display:none;position:fixed;top:0;bottom:0;width:6px;\n" \
        "  z-index:130;" in css
    html = assets.deck_html()
    # later in the markup, so the tie is the bar's
    assert html.index('id="film-resize"') < html.index('id="edit-tools"')


def test_compact_is_wired_at_boot():
    js = assets.deck_js()
    boot = js[js.index("/* ================= The boot sequence"):]
    assert boot.index("  initRibbonAuto();") < boot.index("  initRibbonDense();")
    assert "var RBNDENSE_KEY='jv-ribbon-density';" in js
    # the gallery's arrows step by Compact's row when it is on
    assert "return deckEl.classList.contains('rbn-dense')?ROW_DENSE:ROW;}" in js


# ---- Run: the default, the switch, the remembered choice ----------------

FNS = ("ribbonDenseWanted", "applyRibbonDense", "setRibbonDense",
       "initRibbonDense", "initRibbonNames")

PRELUDE = """
var store={};
function lsGet(k){return k in store?store[k]:null;}
function lsSet(k,v){store[k]=String(v);}
function cls(){var s={};return {add:function(c){s[c]=1;},
  remove:function(c){delete s[c];},
  contains:function(c){return !!s[c];},toggle:function(c,on){
    if(on===undefined) on=!s[c]; if(on) s[c]=1; else delete s[c]; return on;},
  list:function(){return Object.keys(s).sort();}};}
function el(){var a={},L={};return {classList:cls(),attrs:a,
  setAttribute:function(k,v){a[k]=String(v);},
  addEventListener:function(t,f){L[t]=f;},fire:function(t,e){L[t](e);}};}
var deckEl=el(),btn=el(),bar=el();
bar.contains=function(n){return !!(n&&n.inBar);};
function $(s){return s==='#vw-compact'?btn:s==='#edit-tools'?bar:null;}
var calls=[];
function fitQat(){calls.push('fitQat');}
function fitEditRibbon(){calls.push('fitEditRibbon');}
function applyZoom(){calls.push('applyZoom');}
var APP={};
"""

SCENARIO = """
var got={};
function fresh(mode){store={};APP.mode=mode;deckEl=el();btn=el();calls=[];}
['app','web','static'].forEach(function(m){
  fresh(m);initRibbonDense();
  got[m]=[deckEl.classList.contains('rbn-dense'),btn.attrs['aria-pressed']];});
/* the switch, in the browser: off, remembered, and refitted */
fresh('web');initRibbonDense();btn.fire('click');
got.click=[deckEl.classList.contains('rbn-dense'),btn.attrs['aria-pressed'],
  store['jv-ribbon-density'],calls.join(',')];
/* ...and a reload keeps it */
deckEl=el();initRibbonDense();
got.kept=deckEl.classList.contains('rbn-dense');
/* chosen in the app, it wins over the app's default */
fresh('app');store['jv-ribbon-density']='compact';initRibbonDense();
got.appChosen=deckEl.classList.contains('rbn-dense');
/* junk in storage falls back to the default */
fresh('web');store['jv-ribbon-density']='huge';initRibbonDense();
got.junk=deckEl.classList.contains('rbn-dense');
/* the keyboard's group: shown for a keyboard focus, not for a click's */
bar=el();bar.contains=function(n){return !!(n&&n.inBar);};
initRibbonNames();
var g1=el(),g2=el();
function ctl(g,kb){return {inBar:true,closest:function(){return g;},
  matches:function(){return kb;}};}
bar.fire('focusin',{target:ctl(g1,true)});
got.kb=[g1.classList.contains('rbn-kbd'),g2.classList.contains('rbn-kbd')];
bar.fire('focusin',{target:ctl(g2,true)});
got.moved=[g1.classList.contains('rbn-kbd'),g2.classList.contains('rbn-kbd')];
bar.fire('focusin',{target:ctl(g1,false)});
got.click=got.click;got.mouse=[g1.classList.contains('rbn-kbd'),g2.classList.contains('rbn-kbd')];
bar.fire('focusin',{target:ctl(g2,true)});
bar.fire('focusout',{relatedTarget:{inBar:false}});
got.left=g2.classList.contains('rbn-kbd');
console.log(JSON.stringify(got));
"""


def _run():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    src = assets.deck_js()
    body = "\n".join([PRELUDE, lift_var(src, "RBNDENSE_KEY")]
                     + [lift_fn(src, f) for f in FNS] + [SCENARIO])
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("{")][-1])


def test_compact_is_on_in_a_browser_and_off_in_the_app():
    got = _run()
    assert got["app"] == [False, "false"]
    assert got["web"] == [True, "true"]
    assert got["static"] == [True, "true"]
    assert got["junk"] is True


def test_the_switch_is_remembered_and_refits():
    got = _run()
    assert got["click"] == [False, "false", "comfortable",
                            "fitQat,fitEditRibbon,applyZoom"]
    assert got["kept"] is False
    assert got["appChosen"] is True


def test_the_keyboard_shows_a_groups_name_and_a_click_does_not():
    got = _run()
    assert got["kb"] == [True, False]
    assert got["moved"] == [False, True]
    assert got["mouse"] == [False, False]
    assert got["left"] is False
