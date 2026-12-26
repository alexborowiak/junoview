"""Touch and pen input.

Canvas gestures are written against mouse events, which a finger drag
never sends. A finger or pen on the editing canvas is translated into
those mouse events, with the browser's own copies suppressed. Two taps are
a double-click, a held touch opens the menu, and while presenting a
sideways swipe steps the show.
"""
import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets


def _js():
    return assets.load("js/deck/25-selecting.js")


def test_pointer_input_is_bridged_to_the_mouse_handlers():
    js = _js()
    body = js.split("function touchBoot(){")[1].split(
        "/* presenting: a quick sideways swipe")[0]
    # never the mouse itself, and only one finger at a time
    assert "if(e.pointerType==='mouse'||!e.isPrimary) return;" in body
    assert "if(touchId!==null) return;" in body
    # the browser's own copies of the events are stopped
    assert "e.preventDefault();" in body
    assert "touchFire(t,'mousedown',e,1);" in body
    assert "touchFire(tg,'mousemove',ev,1);" in body
    assert "touchFire(document,'mouseup',ev,0);" in body
    # typing places its own caret
    assert "if(t.closest('[contenteditable=\"true\"]')) return;" in body


def test_double_tap_and_hold():
    js = _js()
    assert "touchFire(tg,'dblclick',ev,0);" in js
    assert "tg.dispatchEvent(new MouseEvent('contextmenu'" in js
    assert "},600);" in js


def test_the_click_after_a_hold_does_not_shut_its_menu():
    """a finger lifted after a hold sends a click, which would close the
    menu the hold opened; that one click is dropped, and no later one"""
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    code = r"""
var L=[],T=[],out=[];
function host(){return {
  addEventListener:function(t,f,c){L.push({h:this,t:t,f:f});},
  removeEventListener:function(t,f,c){var h=this;
    L=L.filter(function(l){return !(l.h===h&&l.t===t&&l.f===f);});}};}
var window=host(),document=host();
setTimeout=function(f,ms){T.push(f);};
function fire(h,t){var e={stopped:false,preventDefault:function(){},
    stopImmediatePropagation:function(){this.stopped=true;}};
  L.slice().forEach(function(l){if(l.h===h&&l.t===t) l.f(e);});
  return e.stopped;}
""" + lift_fn(_js(), "touchHeld") + r"""
/* lifted, and the click that follows; then a tap on a row of the menu */
touchHeld();fire(document,'pointerup');
out.push(fire(window,'click'),fire(window,'click'));
T.splice(0).forEach(function(f){f();});out.push(L.length);
/* a browser that sends no such click: the next tap, later, is let by */
touchHeld();fire(document,'pointercancel');
T.splice(0).forEach(function(f){f();});
out.push(fire(window,'click'),L.length);
console.log(JSON.stringify(out));
"""
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(code, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    assert json.loads(r.stdout.strip().splitlines()[-1]) == [
        True, False, 0, False, 0]
    hold = _js().split("holdT=setTimeout(function(){")[1].split("},600);")[0]
    assert "touchHeld();" in hold


def test_presenting_a_swipe_steps():
    js = _js()
    sw = js.split("function touchSwipe(e){")[1].split("\n  }\n")[0]
    assert "if(dx<0) advance(); else backStep();" in sw


def test_the_canvas_keeps_its_fingers():
    css = assets.load("css/deck.css")
    assert ".deck.editing .annot-layer{touch-action:none;}" in css
    boot = assets.load("js/deck/99-boot.js")
    assert "touchBoot();" in boot
