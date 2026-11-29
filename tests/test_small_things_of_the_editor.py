"""Small things of the editor, put right.

- Under a thumbnail a slide is named by its heading, not by its first
  figure's title.
- A message stands over the bar under the slide, not on its tabs and its
  + Add.
- File has Save, which presses the one Save button.
- The Object tab is in the strip while something is selected (or Link
  waits for its other object), not for a Link button waiting for a
  selection.
- From notebook with no notebook open opens the way to one; it is never a
  greyed button.

What a caption says is a function over the slide, run here; the rest is
driven in a real browser (JUNOVIEW_BROWSER_TESTS=1).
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
from helpers_js import js_engine, lift_fn, lift_var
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


def test_a_thumbnail_is_named_by_the_slides_heading():
    """Under a thumbnail the first figure's title named the slide, though
    it had a heading."""
    deck = assets.deck_js()
    got = _run(
        "var mode='thumb';function isLogbook(){return false;}"
        "function filmMode(){return mode;}"
        "function slideHeading(s){return s.h||'';}"
        "function slideTitle(s){return s.label||s.fig||'';}\n"
        + lift_fn(deck, "filmText") + "\n"
        "var a={h:'What Junoview can do',fig:'Composite Z500 anomaly'},"
        "b={fig:'A figure alone'},c={label:'v2',h:'Heading'},out=[];"
        "out.push(filmText(a),filmText(b),filmText(c));mode='head';"
        "out.push(filmText(a),filmText(b));"
        "console.log('@'+JSON.stringify(out));")
    # (a version keeps the name it was given)
    assert got == ["What Junoview can do", "A figure alone", "v2",
                   "What Junoview can do", "A figure alone"]


# a bar or a message as the two functions below read one
_BOXES = """
var window={innerHeight:768},bars={},els={};
var deckEl={querySelector:function(q){return bars[q]||null;}};
var document={getElementById:function(id){return els[id]||null;}};
function box(top,bottom,shown){return {hidden:shown===false,style:{bottom:''},
  getClientRects:function(){return shown===false?[]:[1];},
  getBoundingClientRect:function(){
    return {top:top,bottom:bottom,height:bottom-top};}};}
"""


def test_a_message_stands_over_the_bars_at_the_foot():
    """Over the bar under the slide, and over the bar of the slides picked
    on File control's page where a message would stand on that."""
    deck = assets.deck_js()
    got = _run(
        _BOXES + lift_var(deck, "TOAST_BARS") + "\n"
        + lift_fn(deck, "toastFloor") + "\n" + lift_fn(deck, "toastClearOf")
        + "\nvar out=[toastFloor()];"
        "bars['.deck-sheets']=box(726,768);out.push(toastFloor());"
        # the picked slides' bar with room under it for a message
        "bars['.fdp-pick']=box(609,656);out.push(toastFloor());"
        # ...and where a message over the first bar would stand on it
        "bars['.fdp-pick']=box(670,717);out.push(toastFloor());"
        "bars['.deck-sheets']=box(726,768,false);out.push(toastFloor());"
        "bars['.fdp-pick']=box(300,347);out.push(toastFloor());"
        # a bar that is not at the window's foot is not counted
        "bars['.deck-sheets']=box(400,442);out.push(toastFloor());"
        # a bar drawn under messages already up: the one standing on it
        # goes over it, the other and a hidden one are left
        "els['deck-toast']=box(678,716);els['doc-toast']=box(628,669);"
        "toastClearOf(box(609,656));"
        "out.push([els['deck-toast'].style.bottom,"
        "els['doc-toast'].style.bottom]);"
        "els['doc-toast']=box(628,669,false);toastClearOf(box(609,656));"
        "toastClearOf(box(609,656,false));"
        "out.push(els['doc-toast'].style.bottom);"
        "console.log('@'+JSON.stringify(out));")
    assert got == [0, 42, 42, 98, 98, 0, 0, ["", "169px"], ""]
    # File control draws that bar, and the page's own message looks for it
    assert "if(pk) toastClearOf(pk);" in deck
    assert "'#deck:not([hidden]) .fdp-pick'" in assets.app_js()


def _editor(browser, site, w=1300, h=820):
    ctx = browser.new_context(viewport={"width": w, "height": h})
    ctx.add_init_script(INIT)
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


def _new_talk(pg):
    """A new blank presentation, its one question answered as offered."""
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    time.sleep(.5)
    pg.keyboard.press("Enter")
    pg.wait_for_function("document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    time.sleep(.8)


# is a message clear of the bar under the slide?
CLEAR = """(id) => {const t=document.getElementById(id),
  s=document.querySelector('#deck .deck-sheets');
  if(!t||t.hidden||!s.getClientRects().length) return null;
  return {says:t.textContent,gap:Math.round(s.getBoundingClientRect().top
    -t.getBoundingClientRect().bottom)};}"""


@in_a_browser
def test_a_message_stands_over_the_bar_under_the_slide(browser, site):
    ctx, pg, errors = _editor(browser, site)
    _new_talk(pg)
    # the editor's own message (where the file is kept, said as it is made)
    got = pg.evaluate(CLEAR, "deck-toast")
    assert got and got["says"] == "Kept in this browser, not in a file", got
    assert got["gap"] >= 4, got
    # + Add, in the middle of the bar, is not under it
    assert pg.evaluate("""() => {const b=document.getElementById('sht-add'),
      r=b.getBoundingClientRect();
      return document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)
        .closest('#sht-add')===b;}""")
    # the page's own message (the notebook side's), in the editor
    pg.evaluate("""() => {const t=document.getElementById('deck-toast');
      t.hidden=true;}""")
    pg.evaluate("SemApp.docToast&&SemApp.docToast('Ready to use offline')")
    time.sleep(.3)
    got = pg.evaluate(CLEAR, "doc-toast")
    if got:                              # (where the page says it this way)
        assert got["gap"] >= 4, got
    # a click on a message's words goes to what the message stands over
    pg.evaluate("document.getElementById('deck-toast').hidden=false")
    assert pg.evaluate("""() => ['deck-toast','doc-toast'].map(id=>{
      const t=document.getElementById(id); if(t.hidden) return null;
      const r=t.getBoundingClientRect(),
        e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
      return !!e&&!t.contains(e);}).filter(x=>x!==null)""") in (
        [True], [True, True])
    assert not errors, errors
    ctx.close()


def test_a_message_takes_no_click_but_on_its_link_and_replies():
    """"Ready to use offline", stood over a row of a dialog, took the click
    meant for the row."""
    deck, app = assets.load("css/deck.css"), assets.load("css/app.css")
    for css, sel in ((deck, ".deck-toast{"), (app, ".doc-toast{")):
        assert "pointer-events:none;" in css.split(sel)[1].split("}")[0], sel
    for css, sel in ((deck, ".toast-act{"), (app, ".doc-toast a{")):
        assert "pointer-events:auto;" in css.split(sel)[1].split("}")[0], sel


def test_file_has_save_and_link_waits_for_a_selection():
    html = assets.load("html/deck.html")
    this = html.split('id="mi-this"')[1]
    # Save first, pressing the one real button, with its key said
    assert this.index('id="mi-savenow"') < this.index('id="mi-rename"')
    row = this.split('id="mi-savenow"')[1].split("</button>")[0]
    assert 'data-for="dc-save"' in row and 'data-kbd="Ctrl+S"' in row
    assert row.rstrip().endswith(">Save")
    deck = assets.deck_js()
    sync = lift_fn(deck, "lnkPickSync")
    assert "var bare=!lnkPickArm&&!cmpSelIdxs().length,was=b.hidden;" in sync
    # the Align buttons of the row stand down with the selection too
    assert "alignRowSync(0);" in lift_fn(deck, "showFmt")


TABS = """() => [...document.querySelectorAll('#rbn-tabs .rbn-tab')]
  .filter(b=>b.getClientRects().length).map(b=>b.textContent.trim())"""


@in_a_browser
def test_save_in_file_the_object_tab_and_from_notebook(browser, site):
    ctx, pg, errors = _editor(browser, site)
    _new_talk(pg)
    pg.evaluate("document.getElementById('deck-toast').hidden=true")
    # nothing selected: no Object tab, no Link
    assert "Object" not in pg.evaluate(TABS)
    # File > Save is the Save button's press
    pg.evaluate("window.__saves=0;document.getElementById('dc-save')"
                ".addEventListener('click',()=>{window.__saves++;})")
    pg.click("#dc-file")
    time.sleep(.4)
    row = pg.evaluate("""() => {const b=document.getElementById('mi-savenow');
      return {shown:b.getClientRects().length>0,says:b.textContent.trim(),
        first:b.previousElementSibling.id};}""")
    assert row == {"shown": True, "says": "Save", "first": "mi-this"}, row
    pg.click("#mi-savenow")
    time.sleep(.6)
    assert pg.evaluate("window.__saves") == 1
    assert pg.evaluate("document.getElementById('dc-menu').hidden")
    # From notebook, with no notebook open: not greyed, and a press opens
    # the way to one
    if pg.evaluate("!(SemApp.order&&SemApp.order.length)"):
        pg.evaluate("document.querySelector('.rbn-tab[data-tab=images]')"
                    ".click()")
        time.sleep(.4)
        assert not pg.evaluate("document.getElementById('et-cell').disabled")
        pg.click("#et-cell")
        time.sleep(.6)
        assert "Open a notebook first" in pg.evaluate(
            "document.getElementById('deck-toast').textContent")
        assert not pg.evaluate("document.getElementById('open-pop').hidden")
        assert pg.evaluate("document.getElementById('et-cell')"
                           ".getAttribute('aria-pressed')") == "false"
        pg.keyboard.press("Escape")
        time.sleep(.4)
    assert not errors, errors
    ctx.close()
