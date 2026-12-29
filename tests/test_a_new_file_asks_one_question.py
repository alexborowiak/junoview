"""A new file asks one question.

New presentation was three: a picker of templates, then "Name this file"
with the same templates under it, then "Save where?". The file is made at
once, blank, and the question over it holds its name, what it starts as
(Blank, the decks that come with Junoview, a poster, yours) and, until
that has been answered once, where files are kept. Create keeps all three;
Cancel makes no file. What is offered is a function over the kind of file,
run here; the question is driven in a real browser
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

import test_notes_rows_in_a_browser as _rows
from decks_browser_helpers import INIT
from helpers_js import js_engine, lift_fn
from junoview import assets

# the same site and browser as the notes' rows suite (its fixtures, by name)
site = _rows.site
browser = _rows.browser

in_a_browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def test_a_presentation_is_offered_a_poster_and_a_poster_only_posters():
    deck = assets.deck_js()
    got = _run(
        "var DECK_TEMPLATES=[{id:'talk'},{id:'lab'},{id:'poster',page:'a0p'}];"
        "function tplList(k){return k==='deck'?[{id:'mine'}]"
        ":k==='poster'?[{id:'wall'}]:k==='starboard'?[{id:'map'}]:[];}\n"
        + lift_fn(deck, "tplBuilt") + "\n" + lift_fn(deck, "tplOffers") + "\n"
        + lift_fn(deck, "tplCount") + "\n"
        "function ids(o){return o.map(function(l){return l.map(function(t){"
        "return t.id;});});}"
        "console.log('@'+JSON.stringify([ids(tplOffers('deck')),"
        "ids(tplOffers('poster')),ids(tplOffers('starboard')),"
        "tplCount(null,{slides:[1]}),tplCount({},{slides:[1,2,3]}),"
        "tplCount({page:'a0p'},{slides:[1]}),"
        "tplCount({kind:'poster'},{slides:[1,2]})]));")
    assert got[0] == [["talk", "lab", "poster"], ["mine", "wall"]]
    assert got[1] == [["poster"], ["wall"]]
    assert got[2] == [[], ["map"]]
    assert got[3:] == ["1 slide", "3 slides", "1 page", "2 pages"]


def test_where_a_file_may_be_kept():
    deck = assets.deck_js()
    fn = lift_fn(deck, "saveWhereOpts")
    out = "console.log('@'+JSON.stringify(saveWhereOpts().map(" \
          "function(o){return o[0];})));"
    assert _run("var APP={mode:'app'},canPickDir=true;" + fn + out) == [
        "project", "folder", "browser"]
    assert _run("var APP={mode:'web'},canPickDir=true;" + fn + out) == [
        "folder", "browser"]
    assert _run("var APP={mode:'web'},canPickDir=false;" + fn + out) == [
        "browser"]


def test_cancel_is_no_answer_to_keep():
    js = assets.deck_js()
    ask = lift_fn(js, "askNewFileName")
    # a file nobody has touched is not made after all; one already kept
    # stays, and a question that took this one's place is no answer
    assert "if(v==null&&why!=='replaced'&&deckFresh()){" in ask
    # back at the slide that was on screen when New was pressed
    assert "newFileDrop(old,back,backAt);return;}" in ask
    drop = lift_fn(js, "newFileDrop")
    # back to the presentation that was on screen, or out of the editor
    assert "if(back&&back!==name&&presFacts(back)){" in drop
    assert "choosePresentation(back);" in drop
    assert "closeDeck();" in drop[drop.index("else {"):]
    assert "forgetRememberedPresentation(name);" in drop
    # nothing asks where a file is kept on its own any more
    assert "askWhereToSave" not in js and "save-ask" not in js


def test_a_box_being_typed_in_is_left_with_its_file():
    """New pressed in a menu leaves the caret in the words being typed.
    Shut as the next file was drawn, their box counted as that file's first
    change, so Cancel kept a file nobody had touched."""
    js = assets.deck_js()
    got = _run(
        "var log=[],deckEl={contains:function(e){return !!e.inDeck;}};"
        "function flushTextEdits(){log.push('flush');}"
        "function box(ce,inDeck){return {isContentEditable:ce,inDeck:inDeck,"
        "blur:function(){log.push('blur');}};}"
        "var document={activeElement:box(true,true)};\n"
        + lift_fn(js, "deckEndTyping") + "\n"
        "deckEndTyping();log.push('|');"
        # a field outside the editor, a button in it, nothing at all
        "document.activeElement=box(true,false);deckEndTyping();log.push('|');"
        "document.activeElement=box(false,true);deckEndTyping();log.push('|');"
        "document.activeElement=null;deckEndTyping();"
        "console.log('@'+JSON.stringify(log));")
    assert got == ["blur", "flush", "|", "flush", "|", "flush", "|", "flush"]
    # ...before the file's draft is written and another takes its place
    leave = lift_fn(js, "deckLeaving")
    assert leave.index("deckEndTyping();") < leave.index("flushDraftWrite();")


# a folder picker a headless browser can answer
PICKER = ("window.showDirectoryPicker=function(){return navigator.storage"
          ".getDirectory().then(function(r){return r.getDirectoryHandle("
          "'Talks',{create:true});});};")
ASK = """() => {const d=document.getElementById('ask-dlg');
  if(!d||d.hidden) return null;
  return {title:document.getElementById('ask-t').textContent,
    name:document.getElementById('ask-in').value,
    ok:document.getElementById('ask-ok').textContent.trim(),
    cards:[...d.querySelectorAll('.tpl-card')].map(c=>c.dataset.tpl
      +(c.getAttribute('aria-pressed')==='true'?'*':'')),
    says:[...d.querySelectorAll('.tpl-card')].map(c=>
      c.querySelector('.nt-n').textContent),
    where:[...d.querySelectorAll('.nf-where input')].map(e=>e.value
      +(e.checked?'*':''))};}"""
# whether the folder the picker gives holds a file of that name
IN_TALKS = """async n => {const r=await navigator.storage.getDirectory();
  try{const d=await r.getDirectoryHandle('Talks');
    return (await (await d.getFileHandle(n)).getFile()).size>0;}
  catch(e){return false;}}"""
PRES = "(()=>{const p=SemApp.deckPres();return [p.name,p.slides.length," \
       "p.page||''];})()"


def _editor(browser, site, w=1300):
    ctx = browser.new_context(viewport={"width": w, "height": 820})
    ctx.add_init_script(INIT + PICKER)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(site)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(1)
    return ctx, pg, errors


def _card(pg, tpl):
    pg.evaluate("t => document.querySelector('#ask-dlg .tpl-card[data-tpl='"
                "+JSON.stringify(t)+']').click()", tpl)
    time.sleep(.8)


@in_a_browser
def test_new_presentation_is_one_question(browser, site):
    ctx, pg, errors = _editor(browser, site)
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    time.sleep(.6)
    assert pg.evaluate("document.getElementById('nt-dlg')") is None
    ask = pg.evaluate(ASK)
    assert ask["title"] == "New presentation" and ask["ok"] == "Create"
    assert ask["name"] == "presentation"
    assert ask["cards"] == ["blank*", "talk", "lab", "defence", "poster"]
    assert ask["says"] == ["1 slide", "7 slides", "6 slides", "14 slides",
                           "1 page"]
    # asked once: a folder, which is marked to begin with, or this browser
    assert ask["where"] == ["folder*", "browser"]
    # the five cards are one row
    tops = pg.evaluate("[...document.querySelectorAll('#ask-dlg .tpl-card')]"
                       ".map(c=>Math.round(c.getBoundingClientRect().top))")
    assert len(set(tops)) == 1, tops
    # a card pressed: the file behind the question becomes it, and a name
    # nobody typed says what it is
    _card(pg, "talk")
    assert pg.evaluate(PRES)[1:] == [7, ""]
    assert pg.evaluate(ASK)["name"] == "talk"
    _card(pg, "poster")
    assert pg.evaluate(PRES)[1:] == [1, "a0p"]
    assert pg.evaluate(ASK)["name"] == "poster"
    _card(pg, "blank")
    assert pg.evaluate(PRES)[1:] == [1, ""]
    assert pg.evaluate(ASK)["name"] == "presentation"
    # a name typed stays as cards are pressed
    pg.fill("#ask-in", "June talk")
    _card(pg, "lab")
    assert pg.evaluate(ASK)["name"] == "June talk"
    pg.evaluate("document.getElementById('ask-ok').click()")
    pg.wait_for_function("document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    time.sleep(.8)
    assert pg.evaluate(PRES) == ["June talk", 6, ""]
    # nothing more is asked, and the file is in the folder chosen
    assert pg.evaluate("document.getElementById('ask-dlg').hidden")
    pg.wait_for_function(IN_TALKS, arg="June talk.junoview.html",
                         timeout=15000)
    # where files are kept is not asked again
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    time.sleep(.5)
    again = pg.evaluate(ASK)
    assert again["where"] == [] and again["cards"][0] == "blank*", again
    pg.keyboard.press("Enter")
    time.sleep(.6)
    assert not errors, errors
    ctx.close()


@in_a_browser
def test_no_folder_chosen_after_all(browser, site):
    """The computer's window shut with no folder picked: the file is made,
    says where it is, and the next new file asks again."""
    ctx, pg, errors = _editor(browser, site)
    pg.evaluate("()=>{window.showDirectoryPicker=()=>Promise.reject("
                "new DOMException('shut','AbortError'));}")
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    time.sleep(.5)
    pg.keyboard.press("Enter")
    pg.wait_for_function("document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    time.sleep(.6)
    assert pg.evaluate("document.getElementById('deck-toast').textContent") \
        == "No folder chosen, so this file is kept in this browser"
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    time.sleep(.5)
    assert pg.evaluate(ASK)["where"] == ["folder*", "browser"]
    assert not errors, errors
    ctx.close()


# each card's first page: the colour it is drawn on, and the words on it
CARDS = """() => [...document.querySelectorAll('#ask-dlg .tpl-card')].map(c=>{
  const m=c.querySelector('.nt-sheet .mini-diagram');
  return [c.dataset.tpl,m?getComputedStyle(m).backgroundColor:'',
    m?m.textContent.replace(/\\s+/g,' ').trim():''];})"""


@in_a_browser
def test_the_kinds_of_talk_are_told_apart_on_their_cards(browser, site):
    ctx, pg, errors = _editor(browser, site)
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    time.sleep(.6)
    by = {r[0]: r for r in pg.evaluate(CARDS)}
    # three kinds of talk on three pages
    assert len({by[k][1] for k in ("talk", "lab", "defence")}) == 3, by
    # and a prompt's words are the sample of its slide
    assert "What I have been working on" in by["lab"][2], by["lab"]
    assert "Thesis title" in by["defence"][2], by["defence"]
    # a lab meeting is made on that page, its prompts still prompts
    _card(pg, "lab")
    got = pg.evaluate("""() => {const p=SemApp.deckPres();
      return [p.tokens.c.page,p.slides.length,
        p.slides[0].annots.filter(a=>a.ph).length,
        getComputedStyle(document.querySelector('#deck-stage .slide'))
          .backgroundColor];}""")
    assert got[0] == "#fbfaf6" and got[1] == 6 and got[2] == 2, got
    assert got[3] == by["lab"][1], (got, by["lab"])
    # Blank puts the page a blank presentation has back
    _card(pg, "blank")
    assert pg.evaluate("""() => {const t=SemApp.deckPres().tokens;
      return !(t&&t.c&&t.c.page);}""")
    assert not errors, errors
    ctx.close()


# the presentations with a tab, and the one on screen in the editor
TABS = """() => ({tabs:[...new Set([...document.querySelectorAll(
    '#top-tabstrip [data-pres]')].map(t=>t.dataset.pres))],
  on:(SemApp.deckState()&&!document.getElementById('deck').hidden)
    ?SemApp.deckState().name:''})"""


@in_a_browser
def test_cancel_makes_no_file(browser, site):
    ctx, pg, errors = _editor(browser, site)
    # one presentation made and kept, to be standing on
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    time.sleep(.5)
    pg.fill("#ask-in", "First")
    pg.keyboard.press("Enter")
    pg.wait_for_function("document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    time.sleep(.8)
    pg.evaluate("document.getElementById('film-add').click()")
    time.sleep(1.0)
    assert pg.evaluate(TABS) == {"tabs": ["First"], "on": "First"}
    # New, a card pressed, a name typed -- and Cancel: there is no new
    # file. Its tab is gone and the presentation that was on screen is back
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    time.sleep(.5)
    assert pg.evaluate(TABS)["on"] == "presentation"
    _card(pg, "lab")
    pg.fill("#ask-in", "Not this one")
    pg.evaluate("document.getElementById('ask-cancel').click()")
    pg.wait_for_function("document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    time.sleep(1.2)
    assert pg.evaluate(TABS) == {"tabs": ["First"], "on": "First"}
    assert pg.evaluate("SemApp.deckPres().slides.length") == 2
    # nothing more is asked, and nothing of it is among the recent ones
    assert not pg.evaluate("[...document.querySelectorAll('.sh-menu')]"
                           ".some(m=>!m.hidden&&m.getClientRects().length)")
    pg.evaluate("SemApp.deckClose()")
    time.sleep(.6)
    pg.evaluate("SemApp.goHomeSide('pres')")
    time.sleep(1.0)
    names = pg.evaluate("[...document.querySelectorAll('.recent-i .recent-nm')]"
                        ".filter(e=>e.getClientRects().length)"
                        ".map(e=>e.textContent)")
    assert names == ["First"], names
    # Escape is Cancel; from Home, with no presentation on screen, the
    # editor is left for where you were
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    time.sleep(.5)
    pg.keyboard.press("Escape")
    pg.wait_for_function("document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    time.sleep(1.0)
    assert pg.evaluate(TABS) == {"tabs": ["First"], "on": ""}
    assert not errors, errors
    ctx.close()


@in_a_browser
def test_a_folder_is_chosen_in_the_question(browser, site):
    ctx, pg, errors = _editor(browser, site)
    # a folder, chosen in the question: the picker opens from Create
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    time.sleep(.5)
    pg.evaluate("document.querySelector('#ask-dlg .nf-where "
                "input[value=folder]').click()")
    pg.evaluate("document.getElementById('ask-ok').click()")
    pg.wait_for_function("document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    time.sleep(1.5)
    # the folder the picker gave is where files are kept, and nothing more
    # is asked
    assert pg.evaluate("Object.keys(localStorage).filter(k=>/:savetarget$/"
                       ".test(k)).map(k=>localStorage.getItem(k))") == ["file"]
    said = pg.evaluate("document.getElementById('deck-toast').textContent")
    assert said == "Presentations now save to Talks", said
    assert not errors, errors
    ctx.close()
