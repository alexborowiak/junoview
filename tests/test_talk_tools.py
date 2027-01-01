"""A laser, a magnifier and a black screen for the talk itself.

Driven in Chromium: M puts a round lens over the slide showing the words
under the pointer at twice the size; P a red dot; B a black screen; Esc
takes all of it down and leaves the body's class list empty.
"""

from __future__ import annotations

from junoview import assets


def test_the_tools_are_one_fragment_booted_from_the_boot_sequence(out):
    assert "51-talk-tools" in assets.DECK_PARTS
    assert "  talkToolsBoot();" in out
    # nothing runs at load: every entry point is a function
    part = assets.load("js/deck/51-talk-tools.js")
    assert "})();" not in part      # no executing sub-IIFE
    for fn in ("setTalkTool", "talkBlack", "talkToolsReset", "talkToolKey",
               "talkToolsBoot", "lensRebuild", "lensPlace"):
        assert f"function {fn}(" in part, fn


def test_each_tool_is_a_key_in_the_show_and_a_button_on_the_panel(out):
    for cid in ("talk-laser", "talk-lens", "talk-black"):
        assert f'id="{cid}"' in out, cid
    assert "    if(k==='p'||k==='P'){setTalkTool('laser');return true;}" in out
    assert "    if(k==='m'||k==='M'){setTalkTool('lens');return true;}" in out
    assert "    if(k==='b'||k==='B'||k==='.'){talkBlack();return true;}" in out
    assert ("    if(k==='w'||k==='W'||k===','){talkBlack(null,true);"
            "return true;}") in out
    # the show's key map asks first, and Escape puts everything down
    assert "      if(typeof talkToolKey==='function'&&talkToolKey(e)){" in out
    # and the ink tool with them
    assert ("    if(k==='Escape'&&(talkTool||talkBlackEl||inkTool)){\n"
            "      talkToolsReset();return true;}") in out
    # view mode only, and leaving the show puts the tools down
    assert "    if(mode!=='view'||deckEl.hidden) t='';" in out
    assert ("    if(m!=='view'&&typeof talkToolsReset==='function') "
            "talkToolsReset();") in out


def test_the_magnifier_is_a_picture_that_cannot_take_a_click(out):
    # a clone with no ids twice in one document and no editing chrome
    assert "    clone.removeAttribute('id');" in out
    assert "    $$('[id]',clone).forEach(function(n){n.removeAttribute('id');});" in out
    # the point under the pointer lands in the middle of the lens
    assert ("    clone.style.transform='translate('+(R-px*LENS_Z)+'px,'"
            "+(R-py*LENS_Z)") in out
    # refreshed when the slide changes, only while the lens is up
    assert "        lensObs=new MutationObserver(lensSyncSoon);" in out
    assert "      if(lensObs){lensObs.disconnect();lensObs=null;}" in out
    # none of the three take the pointer: a click still advances
    assert (".jv-lensbox{position:fixed;z-index:420;border-radius:50%;"
            "overflow:hidden;\n  pointer-events:none;") in out
    # the body flag (jv-lens, jv-laser) and the element must not share a
    # name: `.jv-lens{pointer-events:none}` would match body.jv-lens and
    # kill every click in the show while the magnifier was up
    import re
    css = assets.deck_css()
    flags = set(re.findall(r"classList\.toggle\('(jv-[a-z]+)'", out))
    assert {"jv-lens", "jv-laser"} <= flags, flags
    for flag in flags:
        bare = re.findall(r"(?<![\w.-])\." + re.escape(flag) + r"(?![\w-])\s*[{,]", css)
        assert not bare, f".{flag} is a body flag AND a bare element selector: {bare}"
    assert "lensEl.className='jv-lensbox';" in out
    assert (".jv-laserdot{position:fixed;z-index:420;width:16px;height:16px;\n"
            "  margin:-8px 0 0 -8px;border-radius:50%;pointer-events:none;") in out
    # black is black: over the messages too (.deck-toast is at 430)
    assert (".jv-black{position:fixed;inset:0;z-index:435;background:#000;"
            "cursor:pointer;}") in out


# ------------------------------------- what the functions do, run


_SCREEN = """
var mode='view',deckEl={hidden:false},talkBlackEl=null,shown=[];
function El(){this.cls={};var c=this.cls;this.classList={
  contains:function(k){return !!c[k];},
  toggle:function(k,on){if(on) c[k]=1; else delete c[k];}};}
El.prototype.addEventListener=function(){};
El.prototype.remove=function(){};
var document={createElement:function(){return new El();},
  body:{appendChild:function(){}}};
function talkToolsSync(){}
function talkBlackSync(){}
function advHold(){}
function press(on,white){
  talkBlack(on,white);
  shown.push(!talkBlackEl?'slide':talkBlackEl.cls.white?'white':'black');}
"""


def test_b_and_w_turn_into_each_other_and_back_to_the_slide():
    """B over a white screen is a black one, not the slide: each key is its
    own screen, and the same key twice brings the slide back."""
    from test_gestures_do_only_what_shows import _deck, _run
    got = _run(_deck(), ["talkBlack"], _SCREEN, """
press();press();                       /* B, B */
press(null,true);press(null,true);     /* W, W */
press();press(null,true);press();      /* B, W, B */
press(false);press(true);press(false);
mode='edit';press();                   /* only in the show */
console.log(JSON.stringify(shown));
""")
    assert got == ["black", "slide", "white", "slide", "black", "white",
                   "black", "slide", "black", "slide", "slide"]


_POINTER = """
var mode='view',PTR_REST=2500,ptrT=0,ptrRest=false,said=[],due=null;
function setTimeout(f,ms){due=f;return 1;}
function clearTimeout(){due=null;}
function ptrSay(){said.push(ptrRest);}
function move(x,y,type){
  ptrMoved({type:type||'mousemove',movementX:x,movementY:y});}
"""


def test_the_pointer_goes_while_it_rests():
    """...and comes back at the first move of the hand. A slide that comes
    up under a still pointer sends a move of no distance, which is none."""
    from test_gestures_do_only_what_shows import _deck, _run
    got = _run(_deck(), ["ptrMoved"], _POINTER, """
move(3,0);var o=[!!due];due();
o.push(ptrRest);
move(0,0);o.push(ptrRest);
move(0,2);o.push(ptrRest,!!due);
move(1,1,'mouseleave');o.push(!!due);
mode='edit';move(5,5);o.push(!!due);
console.log(JSON.stringify([o,said]));
""")
    assert got == [[True, True, True, False, True, False, False],
                   [True, False]]
