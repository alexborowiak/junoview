"""A question gives a logbook its caret back, and so does a letter.

A question asked while words are being typed (the name of a checkpoint)
takes the keys. Answered or cancelled, it gives them back to the running
text, the caret where it was: the next key is a letter. Before, the keys
were left nowhere, and the letters typed next were the editor's own keys
(R rulers, G grid, H guides). A question asked from a panel that is over
the page leaves the keys with the panel.

A letter typed while the keys are nowhere for any other reason (Esc, a
logbook just made) is typed in the words too, where the caret last was or
on the first line.

The decisions are run as functions; the rest is driven in a real browser
(JUNOVIEW_BROWSER_TESTS=1).
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets
from test_logbook_word_features_in_a_browser import _caret_at, _new_logbook

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

TEXT = "document.querySelector('.lb-body.lb-live .lb-tx').innerText"
TOGGLES = """() => ['vw-rulers','vw-grid','vw-guides'].map(
  i=>document.getElementById(i).getAttribute('aria-pressed'))"""
ASKING = "!document.getElementById('ask-dlg').hidden"
IN_TEXT = ("document.activeElement.classList.contains('lb-tx')"
           "&&document.activeElement.isContentEditable")


def test_the_question_hands_the_keys_back_only_when_it_has_closed():
    js = assets.deck_js()
    done = js[js.index("    function done(v,why){"):]
    done = done[:done.index("\n    }\n")]
    # after the answer has been acted on, and not when it asked another
    assert done.index("if(f) f(v,why||'');") < done.index(
        "if(dlg.hidden&&typeof lbCaretBack==='function') lbCaretBack();")


def _press(pg, words):
    """A button of the ribbon, by its words."""
    pg.evaluate("""(w) => {[...document.querySelectorAll('#edit-tools button')]
      .find(b=>b.getClientRects().length&&b.textContent.trim().indexOf(w)===0)
      .click();}""", words)


def _ask(pg):
    pg.wait_for_function(ASKING, timeout=8000)
    time.sleep(0.3)


@browser
def test_a_question_gives_a_logbook_its_caret_back(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Methods", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("We sailed in May.", delay=0)
    time.sleep(0.6)
    before = pg.evaluate(TOGGLES)
    pg.evaluate("document.querySelector('.rbn-tabs [data-tab=lbreview]')"
                ".click()")
    time.sleep(0.4)
    # answered: the words have the keys again, r, g, h and b among them
    _press(pg, "Checkpoint")
    _ask(pg)
    pg.keyboard.type("First draft", delay=0)
    pg.keyboard.press("Enter")
    pg.wait_for_function("!(" + ASKING + ")", timeout=8000)
    time.sleep(0.5)
    assert pg.evaluate(IN_TEXT)
    pg.keyboard.type(" The big ship rolled hard.", delay=0)
    time.sleep(0.4)
    assert pg.evaluate(TEXT).rstrip().endswith(
        "We sailed in May. The big ship rolled hard.")
    assert pg.evaluate(TOGGLES) == before, "no ruler, grid or guide switched"
    # cancelled: the same
    _press(pg, "Checkpoint")
    _ask(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_function("!(" + ASKING + ")", timeout=8000)
    time.sleep(0.5)
    pg.keyboard.type(" Twice.", delay=0)
    time.sleep(0.4)
    assert pg.evaluate(TEXT).rstrip().endswith("rolled hard. Twice.")
    # the caret is where it was, not at the end of the text
    _caret_at(pg, 0, 7)
    time.sleep(0.3)
    _press(pg, "Checkpoint")
    _ask(pg)
    pg.keyboard.type("Second draft", delay=0)
    pg.keyboard.press("Enter")
    pg.wait_for_function("!(" + ASKING + ")", timeout=8000)
    time.sleep(0.5)
    pg.keyboard.type(" used", delay=0)
    time.sleep(0.4)
    assert pg.evaluate(
        "document.querySelector('.lb-body.lb-live .lb-tx p').textContent"
    ) == "Methods used"
    # a question asked from History, which is over the page, leaves the
    # keys with History
    _press(pg, "History")
    pg.wait_for_function("!!document.querySelector('#deck-history .dh-h2t')",
                         timeout=10000)
    time.sleep(0.5)
    pg.evaluate("""() => {[...document.querySelectorAll(
      '#deck-history button')].find(b=>b.textContent.trim()
        .indexOf('Save a checkpoint')===0).click();}""")
    _ask(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_function("!(" + ASKING + ")", timeout=8000)
    time.sleep(0.5)
    assert pg.evaluate("!!document.getElementById('deck-history')")
    assert not pg.evaluate(IN_TEXT)
    assert not errors, errors


# the editor around the functions, as they read it: st is the state
# a case sets, put() what lbCaretPut was asked for
_AROUND = """
var st,puts,tx={isContentEditable:true},stage={contains:function(n){
  return n===stage||n===inStage;}},inStage={},field={closest:function(){
  return null;}},body={};
var document={body:body,querySelector:function(){return st.dialog||null;}};
Object.defineProperty(document,'activeElement',{get:function(){
  return st.active;}});
var mode,tool,cur=0,pres,selAnnot,overlayNow,lbLastCaret,slidePicked;
var lbCaretWas={},entered=[],held=0;
// (a key given to the words a moment later is not this harness's)
function setTimeout(){}
function lbEnterSection(k){entered.push(k);return true;}
function isLogbook(){return st.logbook;}
function selIdxs(){return st.sel||[];}
function askOver(){return st.panel||null;}
function lbTx(){return st.dead?{__lbDead:1}:tx;}
function lbLiveKey(){return 'k1';}
function lbCaretPut(c){puts.push(c);if(!st.deaf) st.active=tx;return true;}
function set(o){
  st={logbook:true,active:body};puts=[];
  mode='edit';tool='select';selAnnot=null;overlayNow=null;slidePicked=false;
  pres={name:'A',slides:[{annots:[{k:'text',flow:1},{k:'image'}]}]};
  lbCaretWas={};entered=[];held=0;
  lbLastCaret={pres:pres,key:'k1',i:2,c:{a:2,ao:5,b:2,bo:5}};
  for(var k in o) st[k]=o[k];
}
function key(k,o){var e={key:k,target:body,
  preventDefault:function(){held++;}};for(var n in (o||{})) e[n]=o[n];
  return e;}
"""


def _decide(body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    js = assets.load("js/deck/57o-logbook-inline.js")
    code = (_AROUND + lift_var(js, "LB_KEY_HOLDERS") + "\n"
            + lift_var(js, "LB_WORD_KEYS") + "\n"
            + lift_var(js, "LB_BAR_BUTTONS") + "\n"
            + "\n".join(lift_fn(js, n) for n in (
                "lbCaretKept", "lbCaretLast", "lbKeysNowhere", "lbCaretBack",
                "lbTypeBack")) + "\n" + body)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(code, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_letter_with_the_keys_nowhere_is_the_words_next_letter():
    """After Esc in a logbook the next letters were the editor's own keys:
    L locked the guides, R switched the rulers. And a logbook whose
    question was answered at once had no caret at all."""
    got = _decide("""
var out=[];
// where the caret last was, and the words have the keys
set();out.push([lbTypeBack(key('r')),puts[0]]);
// no caret kept (a logbook just made): the first line
set();lbLastCaret=null;out.push([lbTypeBack(key('L')),puts[0]]);
// another file's caret is not this one's
set();lbLastCaret.pres={};out.push(puts.length+':'+lbTypeBack(key('g')));
// typed at the page itself, as after a click on its margin
set({active:stage});out.push(lbTypeBack(key('h',{target:{closest:function(q){
  return q==='#deck-stage'?stage:null;}}})));
// the keys that edit and move in words are the words' too, Shift with them
out.push(['Backspace','Delete','Enter','ArrowLeft','ArrowRight','ArrowUp',
  'ArrowDown','Home','End'].map(function(k){set();
  // the browser's own Enter and Backspace give way to the ones handed on
  return lbTypeBack(key(k))&&puts.length===1
    &&held===(k==='Enter'||k==='Backspace'?1:0);}).join());
set();out.push(lbTypeBack(key('ArrowLeft',{shiftKey:true})));
console.log(JSON.stringify(out));
""")
    assert got == [[True, {"a": 2, "ao": 5, "b": 2, "bo": 5}],
                   [True, {"a": 0, "ao": 0, "b": 0, "bo": 0}], "0:true", True,
                   ",".join(["true"] * 9), True]


def test_the_keys_stay_where_they_are_wanted():
    """A picture selected, a dialog, a panel over the page, a field, a
    chord, another tool, a presentation: none of these is the keys being
    nowhere, and the letter is whatever it was."""
    got = _decide("""
var out=[];
function no(o,k,e,then){set(o);if(then) then();
  out.push(lbTypeBack(key(k||'r',e))+':'+puts.length);}
no({logbook:false});
no({},'r',null,function(){mode='view';});
no({},'r',null,function(){selAnnot=1;});          // a picture is selected
no({sel:[0,1]},'r',null,function(){selAnnot=0;});  // several objects
no({active:field});                                // a field has the keys
no({dialog:{}});no({panel:{}});
no({},'r',null,function(){overlayNow={};});
no({},'r',{ctrlKey:true});no({},'Tab');no({},'F5');
// a page chosen in the thumbnails is what Delete and the arrows are for
no({},'Delete',null,function(){slidePicked=true;});
no({},'ArrowDown',null,function(){slidePicked=true;});
no({},'Backspace',{ctrlKey:true});no({},'PageDown');no({},'Escape');
no({},'r',null,function(){tool='draw';});
no({},'r',{target:{closest:function(){return null;}}});   // typed elsewhere
// a button on the page has the keys: Space presses it
no({active:inStage},' ',{target:{closest:function(q){
  return q==='#deck-stage'?stage:q.indexOf('button')===0?{}:null;}}});
no({dead:true});
// the words could not take the keys: said so, and the key stays a key
set({deaf:true});out.push(lbTypeBack(key('r'))+':'+puts.length);
// the running text selected as a box is still the words
set();selAnnot=0;out.push(lbTypeBack(key('r'))+':'+puts.length);
// ...and a question's way back asks the same, with a caret kept only
set({active:field});lbCaretBack();out.push('back:'+puts.length);
set();lbCaretBack();out.push('back:'+puts.length);
set();lbLastCaret=null;lbCaretBack();out.push('back:'+puts.length);
console.log(JSON.stringify(out));
""")
    assert got == ["false:0"] * 20 + ["false:1", "true:1", "back:0",
                                      "back:1", "back:0"]
    # asked first of the editing keys: before Delete says nothing is
    # selected, and before the plain keys
    keys = assets.load("js/deck/55-sections-and-strip.js")
    edit = keys[keys.index("    else if(mode==='edit'){\n"):]
    assert edit.index(
        "if(typeof lbTypeBack==='function'&&lbTypeBack(e)) return;"
    ) < edit.index(
        "if(e.key==='Delete'||e.key==='Backspace'){"
    ) < edit.index("else if(typeIntoSelected(e)){}") < edit.index(
        "else if(!e.ctrlKey&&!e.metaKey&&(e.key==='r'||e.key==='R')){")


def test_the_caret_is_kept_by_paragraph_and_by_file():
    """One place keeps the caret: every door goes back to it. A letter typed
    at a button of the ribbon is the words' next letter, a field that has
    gone holds no keys, and a file come back to has its own caret."""
    got = _decide("""
var out=[],btn={closest:function(q){return q===LB_BAR_BUTTONS?btn:null;}};
// a letter at a ribbon button; Space and Enter are the button's
set({active:btn});out.push([lbTypeBack(key('a',{target:btn})),puts[0]]);
set({active:btn});out.push(lbTypeBack(key(' ',{target:btn}))+':'+puts.length);
set({active:btn});out.push(lbTypeBack(key('Enter',{target:btn}))+':'+puts.length);
// a pop-up's field that is no longer drawn
var gone={closest:function(){return null;},getClientRects:function(){return [];}};
set({active:gone});out.push([lbCaretBack(),puts[0]]);
// the same file read again: another object of the same name
set();lbCaretWas.A={pres:{},key:'k1',i:3,c:{a:3,ao:1,b:3,bo:1}};lbLastCaret=null;
out.push([lbCaretLast(),puts[0]]);
// a caret in another section is gone to only when asked
set();lbLastCaret.key='k2';out.push([lbCaretLast(),lbCaretLast(true),entered]);
// a picture put in keeps its paragraph alone
set();lbLastCaret.c=null;lbCaretLast();out.push(puts[0]);
console.log(JSON.stringify(out));
""")
    at = {"a": 2, "ao": 5, "b": 2, "bo": 5}
    assert got == [[True, at], "false:0", "false:0", [True, at],
                   [True, {"a": 3, "ao": 1, "b": 3, "bo": 1}],
                   [False, True, ["k2"]], {"a": 2, "ao": 0, "b": 2, "bo": 0}]


@browser
def test_letters_after_escape_go_on_in_the_words(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Methods", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("We sailed in May.", delay=0)
    time.sleep(0.5)
    before = pg.evaluate(TOGGLES)
    zoom = pg.evaluate("document.getElementById('zoom-val').textContent")
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    assert not pg.evaluate(IN_TEXT)
    # r, g, h, l, b and the zoom's own keys: letters of the next sentence
    pg.keyboard.type(" Rough going, hull +0- b.", delay=0)
    time.sleep(0.5)
    assert pg.evaluate(IN_TEXT)
    assert pg.evaluate(TEXT).rstrip().endswith(
        "We sailed in May. Rough going, hull +0- b.")
    assert pg.evaluate(TOGGLES) == before, "no ruler, grid or guide switched"
    assert pg.evaluate(
        "document.getElementById('zoom-val').textContent") == zoom
    # where the caret was, not at the end
    _caret_at(pg, 0, 7)
    time.sleep(0.3)
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    pg.keyboard.type(" used", delay=0)
    time.sleep(0.4)
    first = "document.querySelector('.lb-body.lb-live .lb-tx p').textContent"
    assert pg.evaluate(first) == "Methods used"
    # the keys that edit and move in words are the words' as well:
    # Backspace deleted nothing and said to click in the text
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    pg.keyboard.press("Backspace")
    time.sleep(0.3)
    assert pg.evaluate(first) == "Methods use"
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    pg.keyboard.press("ArrowLeft")
    pg.keyboard.type("X", delay=0)
    time.sleep(0.3)
    assert pg.evaluate(first) == "Methods usXe"
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    pg.keyboard.press("Enter")
    time.sleep(0.4)
    assert pg.evaluate(
        "[...document.querySelectorAll('.lb-body.lb-live .lb-tx p')]"
        ".slice(0,2).map(p=>p.textContent)") == ["Methods usX", "e"]
    assert pg.evaluate(TOGGLES) == before
    assert not errors, errors
