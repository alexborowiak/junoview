"""The notebook page uses its room.

- The outline is shown as the page opens where the window is wide enough
  for it beside the page, and follows the window, until it is shown or put
  away with its button; that choice is kept.
- A code cell that drew and printed nothing is one line while its code is
  folded: the toggle stands at the end of the title's row, and stays there
  when the code is open.

What counts as a choice is a function, run here; the rest is driven in a
real browser (JUNOVIEW_BROWSER_TESTS=1).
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


def test_the_outline_is_as_chosen_or_as_the_window_has_room():
    js = assets.app_js()
    got = _run(
        "var store={},window={innerWidth:1300};"
        "var APP={active:'nb',shells:{nb:{},col:{collection:true}}};"
        "var localStorage={getItem:function(k){"
        "return k in store?store[k]:null;}};\n"
        + lift_var(js, "TOC_KEY") + "\n" + lift_fn(js, "tocChosen") + "\n"
        + lift_fn(js, "tocRoom") + "\n"
        "var out=[tocChosen(),tocRoom()];"
        "window.innerWidth=1199;out.push(tocRoom());"
        "window.innerWidth=1200;out.push(tocRoom());"
        # the key the choice was once kept under: 'hidden' was written by
        # every page that opened, 'open' only by a press
        "store['plotline-toc']='hidden';out.push(tocChosen());"
        "store['plotline-toc']='open';out.push(tocChosen());"
        "store['junoview:outline']='hidden';out.push(tocChosen());"
        "store['junoview:outline']='open';out.push(tocChosen());"
        "store['junoview:outline']='yes';delete store['plotline-toc'];"
        "out.push(tocChosen());"
        # a collection's head and canvas want the width
        "window.innerWidth=1600;APP.active='col';out.push(tocRoom());"
        "APP.active='nb';out.push(tocRoom());"
        "console.log('@'+JSON.stringify(out));")
    assert got == ["", True, False, True, "", "open", "hidden", "open", "",
                   False, True]
    # shown or put away by the window is never kept; by the button it is
    assert "applyToc(tocChosen()?tocChosen()==='open':tocRoom());" in js
    # ...and it follows the window and the tab on screen until then
    assert "window.addEventListener('resize',tocFollow);" in js
    assert "document.addEventListener('sem:activate',tocFollow);" in js
    assert ("applyToc(!document.body.classList.contains('tocshow'),true);"
            in js)
    assert "if(chosen) try{localStorage.setItem(TOC_KEY," in js


def test_a_card_that_is_its_code_is_laid_out_on_one_row():
    css = assets.load("css/core.css")
    # of no weight, so every rule that hides a card still hides this one
    assert (':where(.section>.card[data-noout="1"]:not([hidden]))'
            "{display:grid;}") in css
    # the toggle at the end of the title's row, Copy before it while the
    # code is open, the code under all three
    assert ('.section>.card[data-noout="1"]>.codewrap>.codetoggle{\n'
            "  grid-column:3;grid-row:1;white-space:nowrap;}") in css
    assert ('.section>.card[data-noout="1"]>.codewrap>.codecopy{\n'
            "  grid-column:2;grid-row:1;}") in css
    assert ('.section>.card[data-noout="1"]>.codewrap>.codebody'
            "{grid-column:1/-1;}") in css
    # Code: Off still takes the code away
    assert ('.section>.card[data-noout="1"]>.codewrap:not(.code-off)'
            "{display:contents;}") in css
    assert ".codewrap.code-off{display:none;}" in css


def _open_example(browser, site, w=1300, h=820, store=None):
    ctx = browser.new_context(viewport={"width": w, "height": h})
    ctx.add_init_script(INIT)
    if store:
        ctx.add_init_script(
            "try{" + "".join(f"localStorage.setItem({json.dumps(k)},"
                             f"{json.dumps(v)});" for k, v in store.items())
            + "}catch(e){}")
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(site)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    time.sleep(1)
    pg.evaluate("document.getElementById('welcome-demo').click()")
    pg.wait_for_function("SemApp.order&&SemApp.order.length>0", timeout=90000)
    pg.wait_for_selector(".nbshell .card", timeout=30000)
    time.sleep(1.5)
    return ctx, pg, errors


# whether the outline is shown, what its button says, and what is kept
OUTLINE = """() => ({shown:document.body.classList.contains('tocshow'),
  pressed:document.getElementById('menubtn').getAttribute('aria-pressed'),
  wide:(()=>{const n=document.querySelector('.nbshell:not([hidden]) .nav');
    return !!n&&n.getBoundingClientRect().width>120;})(),
  kept:localStorage.getItem('junoview:outline')})"""


@in_a_browser
def test_the_outline_is_shown_where_there_is_room(browser, site):
    ctx, pg, errors = _open_example(browser, site, w=1300)
    # a wide window: shown, and nothing kept, for nothing was chosen
    got = pg.evaluate(OUTLINE)
    assert got == {"shown": True, "pressed": "true", "wide": True,
                   "kept": None}, got
    # it follows the window while nothing is chosen
    pg.set_viewport_size({"width": 1100, "height": 820})
    time.sleep(.6)
    got = pg.evaluate(OUTLINE)
    assert got["shown"] is False and got["kept"] is None, got
    pg.set_viewport_size({"width": 1300, "height": 820})
    time.sleep(.6)
    assert pg.evaluate(OUTLINE)["shown"] is True
    # put away with its button: that is a choice, and is kept
    pg.evaluate("document.getElementById('menubtn').click()")
    time.sleep(.5)
    got = pg.evaluate(OUTLINE)
    assert got["shown"] is False and got["kept"] == "hidden", got
    # ...which a wider window does not undo
    pg.set_viewport_size({"width": 1500, "height": 820})
    time.sleep(.6)
    assert pg.evaluate(OUTLINE)["shown"] is False
    assert not errors, errors
    ctx.close()


@in_a_browser
def test_a_narrow_window_opens_without_the_outline(browser, site):
    ctx, pg, errors = _open_example(browser, site, w=1100)
    got = pg.evaluate(OUTLINE)
    assert got["shown"] is False and got["pressed"] == "false", got
    # shown with its button there, it stays shown when the page opens again
    pg.evaluate("document.getElementById('menubtn').click()")
    time.sleep(.5)
    got = pg.evaluate(OUTLINE)
    assert got["shown"] is True and got["kept"] == "open", got
    assert not errors, errors
    ctx.close()
    ctx, pg, errors = _open_example(browser, site, w=1100,
                                    store={"junoview:outline": "open"})
    assert pg.evaluate(OUTLINE)["shown"] is True
    assert not errors, errors
    ctx.close()


# the first card on the page that is its code: its height, and where its
# toggle stands against its title's row and its own right edge
CARD = """() => {const c=[...document.querySelectorAll(
    '.nbshell:not([hidden]) .section>.card[data-noout="1"]')]
    .filter(c=>c.getClientRects().length
      &&!c.querySelector(':scope>.caption,:scope>.prov'))[0];
  if(!c) return null;
  const r=c.getBoundingClientRect(),t=c.querySelector('.codetoggle'),
    h=c.querySelector('.cardhead'),b=c.querySelector('.codebody');
  const tr=t.getBoundingClientRect(),hr=h.getBoundingClientRect(),
    br=b.getBoundingClientRect();
  return {h:Math.round(r.height),
    row:Math.abs((tr.top+tr.bottom)/2-(hr.top+hr.bottom)/2)<4,
    end:Math.round(r.right-tr.right),after:tr.left>=hr.right-1,
    top:Math.round(tr.top-r.top),says:t.innerText.replace(/\\s+/g,' ').trim(),
    open:t.getAttribute('aria-expanded'),
    code:Math.round(br.height),codeW:Math.round(br.width/r.width*100),
    codeUnder:br.top>=hr.bottom-1};}"""


@in_a_browser
def test_a_card_that_is_its_code_is_one_line(browser, site):
    ctx, pg, errors = _open_example(browser, site)
    was = pg.evaluate(CARD)
    assert was, "the example has cells that drew and printed nothing"
    # folded: one row, the toggle at the end of it and after the title's
    # own buttons
    assert was["h"] < 64 and was["row"] and was["after"], was
    assert was["end"] < 40 and was["open"] == "false", was
    assert "Show code" in was["says"] and was["code"] == 0, was
    # opened by its toggle: the code is under the row, the card's width,
    # and the toggle has not moved from under the pointer
    pg.evaluate("""() => {const c=[...document.querySelectorAll(
      '.nbshell:not([hidden]) .section>.card[data-noout="1"]')]
      .filter(c=>c.getClientRects().length
        &&!c.querySelector(':scope>.caption,:scope>.prov'))[0];
      c.querySelector('.codetoggle').click();}""")
    time.sleep(.8)
    now = pg.evaluate(CARD)
    assert now["open"] == "true" and "Hide code" in now["says"], now
    assert now["code"] > 30 and now["codeUnder"] and now["codeW"] > 85, now
    assert now["row"] and now["top"] == was["top"], (was, now)
    assert abs(now["end"] - was["end"]) <= 1, (was, now)
    # Code: Off takes these cards away whole (the next press of the Code
    # filter from Fold), and On opens them
    shown = """() => [...document.querySelectorAll(
      '.nbshell:not([hidden]) .section>.card[data-noout="1"]')]
      .filter(c=>c.getClientRects().length).length"""
    n = pg.evaluate(shown)
    assert n >= 3
    pg.evaluate("document.getElementById('tv-code').click()")
    time.sleep(.6)
    assert pg.evaluate(shown) == 0
    pg.evaluate("document.getElementById('tv-code').click()")
    time.sleep(.6)
    assert pg.evaluate(shown) == n
    assert pg.evaluate(CARD)["open"] == "true"
    assert not errors, errors
    ctx.close()
