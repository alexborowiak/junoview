"""The editor says a thing once, and quietly.

- Layers and Speaker notes each have a tab down the edge of the slide.
  Home's tiles for them are there only where that tab is not on screen.
- Contents is the first door of the bar under the slide. The door over the
  thumbnails stands in for it while the bar is put away: never both.
- Delete (a slide) and Remove all (the animations) are as quiet as the
  buttons beside them until pointed at.
- A slide with nothing on it says how to begin, on the stage of the editor
  only.
- A row of a list of presentations says what happened when: "edited 2 h
  ago", or "opened just now" for one only looked at.

What counts as an empty slide is a function, run here; the rest is driven
in a real browser (JUNOVIEW_BROWSER_TESTS=1).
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
from decks_browser_helpers import INIT, click
from helpers_js import js_engine, lift_fn
from junoview import assets

# the same site and browser as the notes' rows suite (its fixtures, by name)
site = _rows.site
browser = _rows.browser

in_a_browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

HINT = "Paste a picture here, or add a box from Objects or Text"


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


def test_what_an_empty_slide_is():
    deck = assets.deck_js()
    got = _run(
        "var pres={kind:''};\n" + lift_fn(deck, "slideBare") + "\n"
        "var out=[slideBare({layout:'blank',annots:[],panes:[]}),"
        "slideBare({layout:'blank'}),"
        "slideBare({layout:'title',annots:[]}),"
        "slideBare({layout:'blank',annots:[{k:'text'}]}),"
        "slideBare({layout:'two',panes:[{}],annots:[]}),"
        "slideBare({layout:'blank',mast:'m1'}),slideBare(null)];"
        "['logbook','starboard','notes'].forEach(function(k){"
        "pres.kind=k;out.push(slideBare({layout:'blank'}));});"
        "console.log('@'+JSON.stringify(out));")
    # nothing of its own and nothing a master puts there; a title slide has
    # its title, and a logbook, a board and a notes page are never one
    assert got == [True, True, False, False, False, False, False,
                   False, False, False]
    # drawn by the stage's own layer in the editor, never printed
    css = assets.load("css/deck.css")
    rule = css.split(
        ".deck.editing .deck-stage .annot-layer.an-bare::before{")[1]
    rule = rule.split("}")[0]
    assert f'content:"{HINT}";' in rule and "pointer-events:none;" in rule
    assert ("@media print{.annot-layer.an-bare::before{"
            "content:none!important;}}") in css
    assert ("layer.classList.toggle('an-bare',mode==='edit'&&slideBare(s));"
            in lift_fn(deck, "renderAnnots"))


def test_delete_is_quiet_in_the_stylesheet():
    css = assets.load("css/deck.css")
    assert (".edit-tools :is(#hm-delslide,#anim-clear).dbtn-warn"
            ":not(:hover):not(:focus-visible){\n"
            "  color:inherit;border-color:var(--rbn-btn-bd);}") in css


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
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    time.sleep(.4)
    pg.keyboard.press("Enter")
    time.sleep(1.2)
    pg.evaluate("(t=>{if(t) t.hidden=true;})"
                "(document.getElementById('deck-toast'))")


def _tab(pg, name):
    pg.evaluate(f"document.querySelector('.rbn-tab[data-tab={name}]')"
                ".click()")
    time.sleep(.4)


# Home's two tiles and the tabs down the edge, as they are on screen
SHOWN = """() => {const on=e=>!!e&&e.getClientRects().length>0;
  return {layers:on(document.getElementById('hm-layers')),
    notes:on(document.getElementById('hm-notes')),
    tabs:[...document.querySelectorAll('#pane-tabs .pane-tab')].filter(on)
      .map(t=>t.dataset.pane)};}"""


@in_a_browser
def test_layers_and_speaker_notes_are_each_in_one_place(browser, site):
    ctx, pg, errors = _editor(browser, site)
    _new_talk(pg)
    _tab(pg, "home")
    # as it opens: the tabs down the edge, and no tile for them on Home
    got = pg.evaluate(SHOWN)
    assert got["layers"] is False and got["notes"] is False, got
    assert {"selpane", "notespane"} <= set(got["tabs"]), got
    # one tab put away with its x: its tile is on Home, the other's is not
    pg.evaluate("""() => {const t=document.querySelector(
      '#pane-tabs .pane-tab[data-pane=selpane]');
      t.parentElement.querySelector('.pane-tab-close').click();}""")
    time.sleep(.6)
    got = pg.evaluate(SHOWN)
    assert got["layers"] is True and got["notes"] is False, got
    assert "selpane" not in got["tabs"]
    # ...and the tile opens the pane
    click(pg, "#hm-layers")
    assert not pg.evaluate("document.getElementById('selpane').hidden")
    click(pg, "#hm-layers")
    # View > Side tabs: all of them away, and both tiles on Home
    _tab(pg, "view")
    pg.evaluate("document.getElementById('vw-panetabs').click()")
    time.sleep(.5)
    _tab(pg, "home")
    got = pg.evaluate(SHOWN)
    assert got == {"layers": True, "notes": True, "tabs": []}, got
    # and back: the notes' tab is on the edge again, and its tile gone
    _tab(pg, "view")
    pg.evaluate("document.getElementById('vw-panetabs').click()")
    time.sleep(.5)
    _tab(pg, "home")
    got = pg.evaluate(SHOWN)
    assert got["notes"] is False and "notespane" in got["tabs"], got
    assert not errors, errors
    ctx.close()


@in_a_browser
def test_delete_is_quiet_until_it_is_pointed_at(browser, site):
    ctx, pg, errors = _editor(browser, site, w=1600)
    _new_talk(pg)
    _tab(pg, "home")
    cols = """() => {const c=i=>{const s=getComputedStyle(
        document.getElementById(i));return [s.color,s.borderTopColor];};
      return [c('hm-delslide'),c('hm-version')];}"""
    rest = pg.evaluate(cols)
    # at rest it is one of the row: the words and the edge of its neighbour
    assert rest[0] == rest[1], rest
    assert pg.evaluate("document.getElementById('hm-delslide')"
                       ".getClientRects().length") > 0
    pg.hover("#hm-delslide")
    time.sleep(.4)
    over = pg.evaluate(cols)
    # pointed at, it says what it is
    assert over[0] != rest[0], (rest, over)
    assert over[1] == rest[1]
    assert not errors, errors
    ctx.close()


# the stage's layer: whether it is an empty slide's, and what it says
STAGE = """() => {const l=document.querySelector(
    '#deck-stage .slide .annot-layer');
  return {bare:l.classList.contains('an-bare'),
    says:getComputedStyle(l,'::before').content};}"""


@in_a_browser
def test_an_empty_slide_says_how_to_begin(browser, site):
    ctx, pg, errors = _editor(browser, site)
    _new_talk(pg)
    # a new presentation opens on a slide with nothing on it
    got = pg.evaluate(STAGE)
    assert got["bare"] is True and HINT in got["says"], got
    # on the stage alone: no thumbnail of the slide says it
    thumbs = pg.evaluate("""() => [...document.querySelectorAll(
      '.annot-layer')].filter(l=>!l.closest('#deck-stage'))
      .map(l=>getComputedStyle(l,'::before').content)""")
    assert all(HINT not in t for t in thumbs), thumbs
    # it takes no press: a press there is the slide's
    assert pg.evaluate("""() => {const l=document.querySelector(
      '#deck-stage .slide .annot-layer');
      return getComputedStyle(l,'::before').pointerEvents;}""") == "none"
    # a slide added with its layout's boxes on it has something on it
    pg.evaluate("document.getElementById('film-add').click()")
    time.sleep(1.2)
    got = pg.evaluate(STAGE)
    assert got["bare"] is False and HINT not in got["says"], got
    # the first thing put on the empty slide takes the line away
    pg.evaluate("""() => {SemApp.deckPres().slides[0].annots.push(
      {k:'rect',x:10,y:10,w:20,h:20});SemApp.deckGo(0);}""")
    time.sleep(.8)
    got = pg.evaluate(STAGE)
    assert got["bare"] is False and HINT not in got["says"], got
    assert pg.evaluate("SemApp.deckState().slide") == 0
    assert not errors, errors
    ctx.close()


# the doors that say Contents and are on screen
DOORS = """() => [...document.querySelectorAll('#film-contents,#sht-contents')]
  .filter(b=>b.getClientRects().length).map(b=>b.id)"""


@in_a_browser
def test_contents_is_on_screen_once(browser, site):
    """The showcase has presentations in it, so it has a Contents: the
    first door of the bar under the slide, or, with the bar put away, the
    door over the thumbnails."""
    ctx, pg, errors = _editor(browser, site)
    pg.evaluate("SemApp.goHome&&SemApp.goHome()")
    time.sleep(.6)
    pg.evaluate("document.getElementById('welcome-showcase').click()")
    pg.wait_for_function(
        "SemApp.deckState()&&/showcase/i.test(SemApp.deckState().name||'')",
        timeout=90000)
    time.sleep(3)
    assert pg.evaluate(DOORS) == ["sht-contents"]
    # Sections > settings: the bar under the slide put away
    pg.evaluate("""() => {const c=document.getElementById('pz-show-bottom');
      c.checked=false;c.dispatchEvent(new Event('change',{bubbles:true}));}""")
    time.sleep(1.2)
    assert pg.evaluate(DOORS) == ["film-contents"]
    pg.evaluate("""() => {const c=document.getElementById('pz-show-bottom');
      c.checked=true;c.dispatchEvent(new Event('change',{bubbles:true}));}""")
    time.sleep(1.2)
    assert pg.evaluate(DOORS) == ["sht-contents"]
    # Home's row for it, only looked at: opened, not a bare "just now"
    pg.evaluate("SemApp.deckClose()")
    time.sleep(.6)
    pg.evaluate("SemApp.goHomeSide('pres')")
    pg.wait_for_function(
        "[...document.querySelectorAll('.recent-i')].some(r=>"
        "r.getClientRects().length&&/showcase/i.test(r.textContent))",
        timeout=10000)
    row = pg.evaluate("""() => {const r=[...document.querySelectorAll(
      '.recent-i')].find(r=>r.getClientRects().length
        &&/showcase/i.test(r.textContent));
      return r.textContent.replace(/\\s+/g,' ');}""")
    assert "opened just now" in row and "edited" not in row, row
    assert not errors, errors
    ctx.close()


@in_a_browser
def test_a_row_says_edited_once_it_is_changed(browser, site):
    ctx, pg, errors = _editor(browser, site)
    _new_talk(pg)
    pg.evaluate("document.getElementById('film-add').click()")
    time.sleep(1.2)
    pg.evaluate("SemApp.deckClose()")
    time.sleep(.6)
    pg.evaluate("SemApp.goHomeSide('pres')")
    pg.wait_for_function("[...document.querySelectorAll('.recent-i')]"
                         ".some(r=>r.getClientRects().length)",
                         timeout=10000)
    rows = pg.evaluate("""() => [...document.querySelectorAll('.recent-i')]
      .filter(r=>r.getClientRects().length)
      .map(r=>r.textContent.replace(/\\s+/g,' '))""")
    assert any("edited just now" in r for r in rows), rows
    assert not errors, errors
    ctx.close()
