"""Rotate by a typed angle, or from a corner.

How far a corner drag turns the item runs: by as much as the pointer has
turned about the item's centre since the press, from the angle it had.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets
from test_one_talk_made_of_parts import _run


def test_a_corner_turns_it_from_where_you_took_hold():
    got = _run("""
      var a={rot:30},box={left:0,top:0,width:100,height:100};
      var el={getBoundingClientRect:function(){return box;}};
      var layer={querySelector:function(){return el;}};
      var H={};
      function annotByIdx(){return a;}
      function renderAnnots(){} function paintSel(){} function markDirty(){}
      function capHold(){return null;} function capsFollow(){}
      function dragHold(mm,mu){H.mousemove=mm;H.mouseup=mu;}
      var ev=function(x,y,sh){return {clientX:x,clientY:y,shiftKey:!!sh,
        preventDefault:function(){},stopPropagation:function(){}};};
      /* from the right of the centre to below it: a quarter turn on */
      startRotate(layer,{},0,ev(100,50),true);
      H.mousemove(ev(50,100));
      var quarter=a.rot;
      /* the grip above: the item points at the pointer */
      a.rot=0;startRotate(layer,{},0,ev(50,0),false);
      H.mousemove(ev(100,50));
      console.log(JSON.stringify({quarter:quarter,grip:a.rot}));
    """, ("startRotate",))
    assert got["quarter"] == 120
    assert got["grip"] == 90


def test_the_zones_and_the_typed_angles_are_wired():
    out = assets.deck_js()
    mk = lift_fn(out, "mkRotate")
    assert "['nw','ne','se','sw'].forEach(function(c){" in mk
    assert "z.className='an-rotz an-rotz-'+c;" in mk
    assert ("startRotate(layer,s,idxRo,ev,t.classList.contains('an-rotz'));"
            in out)
    # stripped wherever the editing handles are (print, thumbnails, show)
    assert out.count("'.an-rotate','.an-rotz'") == 2
    boot = assets.load("js/deck/99-boot.js")
    assert "rotDegBoot();" in boot
    rd = lift_fn(out, "rotDegBoot")
    # the Angle box's own - and +: a click is a step, Shift is 15, held they
    # keep going, and the press is one undo step
    assert ("inp.value=String(rotStep(parseFloat(inp.value)||0,p[1],big,"
            "fine));") in rd
    assert "fmtApply(function(){});   /* the press is one undo entry */" in rd
    # a line takes the angle by its points; it has no a.rot for drawArrow
    # to read
    assert "setLineAngle(a,v,lineHold(s,a));any=true;" in out
    # the angle is on the Object tab's row, beside X Y W H, not in a Size &
    # position pane
    html = assets.deck_html()
    assert 'id="sz-rot"' not in html
    assert 'id="rb-rot"' in html
    css = assets.load("css/deck.css")
    assert ".an-item.sel .an-rotz{display:block;}" in css
    assert "cursor:url(\"data:image/svg+xml;utf8," in css
