"""Effect sliders: a number on a slider, the picker for any field, and a
shadow's own numbers.

Covers fxRange (one row, one undo step per gesture), fxKeyGuard (a focused
menu button never deletes or nudges), cpOpenFor (#color-pop for any field,
with the deck's colours) and the shadow model (a preset's name, or the
shadow's own numbers). The model is run here, lifted out of the deck as it
ships; the rest is checked as text and driven in
test_effect_sliders_in_a_browser.py.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets


def _src() -> str:
    return assets.deck_js()


def _body(src: str, name: str) -> str:
    return lift_fn(src, name)


# -- the machinery, as text -------------------------------------------------

def test_one_row_for_every_effect_setting():
    src = _src()
    assert "function fxRange(host,o){" in src
    assert "function fxSettle(){" in src
    assert "function fxKeyGuard(el){" in src
    body = _body(src, "fxRange")
    assert "range.type='range';range.className='fx-range';" in body
    # the class is not fmt-range: the ribbon's rung rules would squeeze it
    assert "'fmt-range'" not in body
    # sync never writes under the pointer, the held key or the caret
    assert "if(document.activeElement===range&&(fxDrag||fxKey)) return;" \
        in body
    assert "if(document.activeElement!==num) num.value=t;" in body
    # an emptied field is not 0
    assert "if(num.value===''||!isFinite(read(+num.value))) return;" in body
    # a press anywhere else settles the preview first, in capture
    assert "document.addEventListener('pointerdown',onPress,true);" in body
    # a keyboard change is quiet: the key's own end commits
    assert "if(fxKey) return;" in body
    # a menu's own click handler never sees a slider
    assert "el.addEventListener('click',function(e){e.stopPropagation();});" \
        in body
    # no label span when the heading names the row
    assert "if(o.label){" in body
    # Enter commits and the field keeps the focus, its number selected --
    # never the page, from where Backspace deleted the object (62A and 62C
    # reviews; the merge kept 62C's version); Ctrl+Z there is the deck's
    assert ("if(mine()) fxSettle();\n"
            "        showNow();") in body.replace("\r\n", "\n")
    assert "if(e.key==='y'||e.key==='Y'||e.shiftKey) redo(); else undo();" \
        in body
    assert "if(e.key==='Enter'){e.preventDefault();num.blur();}" not in body


def test_the_key_guard_lets_ctrl_escape_and_tab_through():
    body = _body(_src(), "fxKeyGuard")
    assert "if(e.ctrlKey||e.metaKey||e.altKey) return;" in body
    assert "if(k==='Escape'||k==='Tab') return;" in body
    assert "e.stopPropagation()" in body
    assert "preventDefault" not in body


def test_the_picker_serves_any_field():
    src = _src()
    assert "function cpOpenFor(anchor,o){" in src
    assert "if(target==='for') return cpFor?(tokVal(cpFor.cur()||'')" \
        "||cpFor.fallback||null):null;" in _body(src, "cpCurrentFor")
    # or the field's own preview, such as a page's colour
    assert "if(cpFor){if(cpFor.pv) cpFor.pv(c); else pvShow(cpFor.mut(c));}" \
        in _body(src, "pvColour")
    assert "if(cpWell||(cpTarget==='for'&&cpFor&&cpFor.opaque)) cpRGBA.a=1;" \
        in _body(src, "cpSync")
    ap = _body(src, "cpApply")
    assert "if(cpTarget==='for'){" in ap
    assert ("if(f){if(f.put) f.put(str); else fmtApply(f.mut(str));"
            "pushRecentColor(str);}") in ap
    # clicks stop at the picker, so the menu under it stays open
    assert "if(!cpWell&&cpTarget!=='for') return;" in src
    assert "if(cpWell||cpTarget==='for') e.stopPropagation();" in src
    assert "cp-opaque" in src and "cp-tokrow" in src
    css = assets.deck_css()
    assert ".cp-opaque .cp-arow{display:none;}" in css
    assert ".fx-range{" in css and "#fmt-shd-menu{width:280px;" in css


def test_a_press_off_the_picker_puts_its_preview_back_first():
    """A press off the picker puts its preview back first.

    The canvas selects on pointerdown and a Shadow preset acts on click,
    both before the click closes the picker. So the preview is restored in
    capture, ahead of either, and the page is redrawn once the picker has
    closed."""
    src = _src()
    press = _body(src, "cpForPress")
    assert "if(cpTarget!=='for'||!cpEl||cpEl.hidden||pvSnap==null) return;" \
        in press
    assert "cpEl.contains(t)) return;" in press
    assert "pvEnd(true);cpForRedraw=true;" in press
    assert "pvRender" not in press           # no node swapped under the press
    op = _body(src, "cpOpenFor")
    assert "document.addEventListener('pointerdown',cpForPress,true);" in op
    assert "document.addEventListener('click',cpForPress,true);" in op
    assert "var redraw=cpForRedraw&&pvSnap==null;cpForRedraw=false;" in src
    assert "if(redraw) pvRender();" in src


def test_a_field_s_picker_stands_beside_its_menu():
    body = _body(_src(), "openColorPop")
    assert "var host=target==='for'&&anchor.closest?anchor.closest('.sh-menu')" \
        ":null;" in body
    assert "if(hr.right+8+w<=window.innerWidth-8){left=hr.right+8;top=side;}" \
        in body
    assert "else if(hr.left-8-w>=8){left=hr.left-8-w;top=side;}" in body


def test_a_preview_goes_back_into_the_object_it_came_from():
    """PvEnd restored the snapshot into whatever was
    selected by then, so a press on another object overwrote that object
    with a copy of the previewed one, and a press on the bare page left
    the preview stored. pvShow and pvEnd are run here as they ship."""
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = _src()
    script = (
        "var pvSnap=null,pvObj=null,sel=0,renders=0;\n"
        "var S={annots:[{k:'rect',x:10,shadow:'soft'},{k:'rect',x:50}]};\n"
        "var pres={slides:[S]},cur=0;\n"
        "function pvAnnot(){return sel==null?null:S.annots[sel];}\n"
        "function selIdxs(){return sel==null?[]:[sel];}\n"
        "function pvRender(){renders++;}\n"
        "function pvLiveOff(){}\n"
        "function activeTextEditable(){return null;}\n"
        + "\n".join(lift_fn(src, n) for n in ("pvCopy", "pvShow", "pvEnd"))
        + "\n"
        "function green(a){a.shadow={c:'#00ff00'};}\n"
        "var out={};\n"
        # a press on the other object: the selection moved first
        "pvShow(green);sel=1;pvEnd(false);\n"
        "out.other=JSON.parse(JSON.stringify(S.annots));\n"
        # a press on the bare page: nothing is selected by then
        "sel=0;pvShow(green);sel=null;pvEnd(false);\n"
        "out.page=JSON.parse(JSON.stringify(S.annots));\n"
        # a second preview on another object puts the first one back
        "sel=0;pvShow(green);sel=1;pvShow(green);\n"
        "out.mid=JSON.parse(JSON.stringify(S.annots));pvEnd(true);\n"
        "out.end=JSON.parse(JSON.stringify(S.annots));out.snap=pvSnap;\n"
        "console.log(JSON.stringify(out));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    got = json.loads(r.stdout.strip().splitlines()[-1])
    both = [{"k": "rect", "x": 10, "shadow": "soft"}, {"k": "rect", "x": 50}]
    assert got["other"] == both
    assert got["page"] == both
    assert got["mid"] == [both[0], {"k": "rect", "x": 50,
                                    "shadow": {"c": "#00ff00"}}]
    assert got["end"] == both and got["snap"] is None


def test_ctrl_z_from_a_slider_is_the_deck_s():
    keys = assets.load("js/deck/55-sections-and-strip.js")
    # a tick, a colour well and a list hold no words to undo either
    assert ("e.target.matches('.fx-range,.fmt-range,.grad-stop,select,'\n"
            "         +'[type=checkbox],[type=radio],[type=color],"
            "[type=range]')") in keys
    assert "e.preventDefault();fxSettle();" in keys


def test_show_fmt_re_values_every_slider():
    sel = assets.load("js/deck/25-selecting.js")
    assert "fxSyncAll();" in sel
    assert sel.index("optPanelsSync();") < sel.index("fxSyncAll();")
    assert "shadowOptsSync();" in sel


def test_the_shadow_menu_holds_colour_and_opacity():
    src = assets.load("js/deck/40-captions-and-components.js")
    build = lift_fn(src, "shadowOptsBuild")
    # no heading over the block, and no line about there being no shadow:
    # the options show only while there is one
    assert "hd-lab" not in build and "No shadow yet" not in build
    assert "btn.id='fmt-shd-col'" in build
    assert "cpOpenFor(btn,{head:'Shadow colour'" in build
    assert "fxRange(block,{id:'fmt-shd-op',label:'Opacity'," \
        "aria:'Shadow opacity'," in build
    assert "/* 62B: Blur, Distance and Angle rows go here, in that order */" \
        in build
    # the block is in the menu before its rows look for the menu
    assert build.index("menu.appendChild(block);") < build.index("fxRange(")
    # read aloud, the Colour button says what it sets
    sync = lift_fn(src, "shadowOptsSync")
    assert "cb.setAttribute('aria-label','Shadow colour: '+nm.textContent);" \
        in sync


def test_command_search_finds_what_is_inside_the_doors():
    cs = assets.load("js/deck/58-command-search.js")
    for k in ("'fmt-shd':", "'fmt-pic':", "'fmt-fillstyle':"):
        assert k in cs
    assert "shadow colour shadow angle shadow distance shadow blur " in cs
    assert "brightness contrast colour saturation" in cs
    assert "gradient stops gradient " in cs


# -- the shadow model, run --------------------------------------------------

def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = _src()
    lifted = "\n".join([lift_var(src, "SHADOWS"),
                        lift_var(src, "SHADOW_TOL"),
                        lift_fn(src, "shadowOf"),
                        lift_fn(src, "shadowNums"),
                        lift_fn(src, "shadowMatch"),
                        lift_fn(src, "shadowNorm"),
                        lift_fn(src, "shadowCss")])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text("function tokVal(v){return v;}\n"
                     "function out(v){console.log(JSON.stringify(v));}\n"
                     + lifted + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_preset_is_its_own_entry_and_numbers_draw_the_same():
    got = _run("""
      var s=shadowOf({shadow:'soft'});
      var o=shadowOf({shadow:{ang:90,d:3,b:10,a:0.45}});
      out({s:s,same:s===SHADOWS.soft,ox:o.x,oy:o.y,ob:o.b,oa:o.a});""")
    assert got["s"] == {"x": 0, "y": 3, "b": 10, "a": 0.45}
    assert got["same"] is True
    assert abs(got["ox"]) < 1e-9 and abs(got["oy"] - 3) < 1e-9
    assert got["ob"] == 10 and got["oa"] == 0.45


def test_the_stored_form_is_a_preset_s_name_when_it_can_be():
    got = _run("""
      out({hard:shadowNorm({ang:45,d:5.66,b:0,a:0.55}),
           red:shadowNorm({ang:45,d:5.66,b:0,a:0.55,c:'#ff0000'}),
           clamp:shadowNorm({ang:-10,d:500,b:-1,a:2,c:'#000000'}),
           fresh:shadowNorm({ang:30,d:4,b:2,a:0.5,none:false}),
           soft:shadowNorm('soft'),glow:shadowNorm('glow'),seven:shadowNorm(7),
           zero:shadowNorm({ang:0,d:3,b:1,a:0}),
           zeroDraws:shadowOf({shadow:{ang:0,d:3,b:1,a:0}}),
           bad:shadowNorm({ang:'x',d:3,b:1,a:0.5})});""")
    assert got["hard"] == "hard"
    assert got["red"] == {"ang": 45, "d": 5.66, "b": 0, "a": 0.55,
                          "c": "#ff0000"}
    assert got["clamp"] == {"ang": 350, "d": 100, "b": 0, "a": 1}
    assert list(got["clamp"]) == ["ang", "d", "b", "a"]
    assert sorted(got["fresh"]) == ["a", "ang", "b", "d"]      # no `none`
    assert got["soft"] == "soft"
    assert got["glow"] is None and got["seven"] is None
    assert got["zero"] == {"ang": 0, "d": 3, "b": 1, "a": 0}
    assert got["zeroDraws"] is None
    assert got["bad"] is None


def test_black_is_never_stored():
    got = _run("""
      out(['#000','#000000','BLACK','black',''].map(function(c){
        return shadowNorm({ang:30,d:4,b:2,a:0.5,c:c});}));""")
    assert all(g == {"ang": 30, "d": 4, "b": 2, "a": 0.5} for g in got)


def test_none_reads_as_soft_and_a_preset_matches_itself():
    got = _run("""
      out({none:shadowNums({}),glow:shadowNums({shadow:'glow'}).none,
           hard:shadowNums({shadow:'hard'}),
           part:shadowNums({shadow:{a:0.2,c:'@accent'}}),
           lift:shadowMatch(shadowNums({shadow:'lift'})),
           custom:shadowMatch({ang:44,d:5.66,b:0,a:0.55}),
           near:shadowMatch({ang:90.3,d:3.04,b:10,a:0.45})});""")
    assert got["none"] == {"ang": 90, "d": 3, "b": 10, "a": 0.45, "c": "",
                           "none": True}
    assert got["glow"] is True
    h = got["hard"]
    assert abs(h["ang"] - 45) < 1e-6 and abs(h["d"] - 5.656854) < 1e-5
    assert h["none"] is False and h["c"] == ""
    assert got["part"] == {"ang": 90, "d": 3, "b": 10, "a": 0.2,
                           "c": "@accent", "none": False}
    assert got["lift"] == "lift"
    assert got["custom"] == ""
    assert got["near"] == "soft"


def test_a_preset_s_css_is_byte_identical():
    got = _run("""
      out([shadowCss(SHADOWS.soft,1,false),shadowCss(SHADOWS.soft,1,true),
           shadowCss(SHADOWS.hard,0.5,true)]);""")
    assert got == ["drop-shadow(0.0px 3.0px 5.0px rgba(0,0,0,0.45))",
                   "0.0px 3.0px 10.0px rgba(0,0,0,0.45)",
                   "2.0px 2.0px 0.0px rgba(0,0,0,0.55)"]


def test_a_coloured_shadow_is_drawn_in_its_colour():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = _src()
    lifted = "\n".join([lift_fn(src, "clamp255"), lift_fn(src, "parseColor"),
                        lift_fn(src, "shadowRgba"), lift_fn(src, "shadowCss")])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(
            "var TOK={'@accent':'#39a9c0'};\n"
            "function tokVal(v){return TOK[v]||v;}\n" + lifted + "\n"
            "console.log(JSON.stringify([shadowRgba('#ff0000',0.5),"
            "shadowRgba('@accent',1),shadowRgba('rgba(0,0,255,0.5)',0.5),"
            "shadowRgba('nonsense',0.3),"
            "shadowCss({x:0,y:3,b:10,a:0.45,c:'#ff0000'},1,true)]));\n",
            encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    got = json.loads(r.stdout.strip().splitlines()[-1])
    assert got == ["rgba(255,0,0,0.5)", "rgba(57,169,192,1)",
                   "rgba(0,0,255,0.25)", "rgba(0,0,0,0.3)",
                   "0.0px 3.0px 10.0px rgba(255,0,0,0.45)"]


def test_a_shadow_is_drawn_through_the_model():
    js = assets.load("js/deck/20-notes-and-tables.js")
    assert "var p=shadowOf(a); if(!p) return;" in js
    assert "var c=p.c?shadowRgba(p.c,p.a):'rgba(0,0,0,'+p.a+')';" in js
    # normPres never reads the shadow model (it runs at eval time)
    decks = assets.load("js/deck/10-decks.js")
    norm = lift_fn(decks, "normPres")
    assert "shadowNorm" not in norm and "SHADOWS" not in norm
