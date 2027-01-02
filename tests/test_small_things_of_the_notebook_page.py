"""Small things of the notebook page and Home, put right.

- The outline does not list a section twice: a note titled by the heading
  it stands under has no row of its own, as it has no title on the page.
- An xarray repr on a dark page wears the page's colours; it was a white
  box in it.
- The pin and the x of a Home row are the colour of the line under the
  row's name, not a third as strong.
- "A newer Junoview is available" stands under the links across the top,
  not on them. A script of the page that did not arrive is said there too.

The outline is rendered here; the rest is driven in a real browser
(JUNOVIEW_BROWSER_TESTS=1).
"""

from __future__ import annotations

import os
import re
import time

import pytest

import test_notes_rows_in_a_browser as _rows
from decks_browser_helpers import INIT, INIT_LIGHT
from junoview import assets
from junoview.notebook import parse_notebook
from junoview.render.items import render_nav

# the same site and browser as the notes' rows suite (its fixtures, by name)
site = _rows.site
browser = _rows.browser

in_a_browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _md(src: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": src}


def _code(src: str) -> dict:
    return {"cell_type": "code", "metadata": {}, "source": src,
            "outputs": [], "execution_count": 1}


def test_the_outline_lists_a_section_once():
    doc = parse_notebook({"metadata": {}, "nbformat": 4, "nbformat_minor": 5,
                          "cells": [
        _md("## Dataset\n\nFifteen years of daily fields."),
        _code("x = 1"),
        _md("A note with no heading of its own."),
        _md("## Transforms\n\nThe seasonal cycle is removed."),
        _code("y = x + 1"),
    ]})
    nav = render_nav(doc)
    rows = re.findall(r'<a class="navitem ([^"]*)"[^>]*>.*?'
                      r'<span class="navitem-t">([^<]*)</span>', nav)
    dup = [t for c, t in rows if "navitem-dup" in c.split()]
    # the two notes that are their sections' own headings, and no other
    assert dup == ["Dataset", "Transforms"], rows
    assert len(rows) >= 4
    css = assets.load("css/core.css")
    # no row of its own, unless it has something to say there
    assert (".navitem.navitem-dup:not(.is-pinned):not([class*=\" mk-\"])"
            ":not(.cell-off):not(.cell-keep-visible){\n  display:none;}") in css


def test_the_pin_the_x_the_repr_and_the_bar():
    app = assets.load("css/app.css")
    pin = app.split(".recent-pin{")[1].split("}")[0]
    x = app.split(".recent-x{")[1].split("}")[0]
    # the colour of the line under the name, at full strength
    for rule in (pin, x):
        assert "color:var(--ink-3);" in rule and "opacity" not in rule
    # a table keeps its light island; the repr is the page's
    assert "body:not(.light) .rich{\n  background:var(--output-paper);" in app
    xr = app.split(
        ":is(body:not(.light),.slide,.mini-it) .jv-xr{")[1].split("}")[0]
    assert "background:var(--paper-2);color:var(--ink);" in xr
    for var in ("--xr-font-color0:var(--ink);",
                "--xr-background-color:var(--paper-2);",
                "--xr-border-color:var(--line);"):
        assert var in xr
    rt = assets.load("js/web-runtime.js")
    bar = rt.split("window.__jvUpdateBar=function(says){")[1].split(
        "window.addEventListener('beforeinstallprompt'")[0]
    assert "['.welcome-links','#apptop','#deck .rbn-tabs','#deck #edit-tools']" \
        in bar
    assert "bar.style.top=Math.round(b+10)+'px';" in bar


def _site_page(browser, site, light=False, w=1300):
    ctx = browser.new_context(viewport={"width": w, "height": 820})
    ctx.add_init_script(INIT_LIGHT if light else INIT)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(site)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    time.sleep(1)
    return ctx, pg, errors


@in_a_browser
def test_a_part_that_did_not_arrive_is_said_with_a_reload(browser, site):
    ctx = browser.new_context(viewport={"width": 1300, "height": 820})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    lost = [True]
    pg.route("**/deck.*.js", lambda r: r.abort() if lost[0] else r.continue_())
    # the visit counter is no part of the page
    pg.route("**/beacon.min.js*", lambda r: r.abort())
    pg.goto(site)
    pg.wait_for_selector("#jv-newbuild", timeout=30000)
    assert pg.evaluate("document.getElementById('jv-newbuild').innerText") \
        .split() == ["Part", "of", "Junoview", "did", "not", "load.",
                     "Reload", "Later"]
    assert pg.evaluate("typeof SemApp.deckState") == "undefined"
    lost[0] = False
    pg.evaluate("[...document.querySelectorAll('#jv-newbuild button')][0]"
                ".click()")
    time.sleep(1)
    pg.wait_for_function("window.SemApp&&typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(1)
    assert pg.evaluate("document.getElementById('jv-newbuild')") is None
    ctx.close()


# the bar, and whatever of the top of the window it lies on
BAR = """() => {window.__jvUpdateBar();
  const b=document.getElementById('jv-newbuild'),r=b.getBoundingClientRect();
  const on=[...document.querySelectorAll('.welcome-links a,'
    +'.welcome-links button,#apptop button,#apptop a')]
    .filter(e=>e.getClientRects().length).filter(e=>{
      const q=e.getBoundingClientRect();return q.left<r.right&&q.right>r.left
        &&q.top<r.bottom&&q.bottom>r.top;}).map(e=>e.textContent.trim());
  b.remove();return {top:Math.round(r.top),on:on};}"""


@in_a_browser
@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_the_notebook_page_and_home(browser, site, light):
    ctx, pg, errors = _site_page(browser, site, light=light)
    # Home: the bar under the links across the top
    bar = pg.evaluate(BAR)
    assert bar["on"] == [] and bar["top"] > 40, bar
    # the example notebook
    pg.evaluate("document.getElementById('welcome-demo').click()")
    pg.wait_for_function("SemApp.order&&SemApp.order.length>0", timeout=90000)
    pg.wait_for_selector(".jv-xr", timeout=30000)
    time.sleep(1.5)
    # ...where it is under the notebook's own bars
    bar = pg.evaluate(BAR)
    assert bar["on"] == [], bar
    # the repr is the page's on a dark page, and paper on a light one
    xr = pg.evaluate("""() => {const x=document.querySelector('.jv-xr'),
      cs=getComputedStyle(x),lum=c=>{const m=c.match(/[0-9.]+/g).map(Number);
        return /srgb/.test(c)?(m[0]+m[1]+m[2])/3*255:(m[0]+m[1]+m[2])/3;};
      return {bg:lum(cs.backgroundColor),ink:lum(cs.color),
        page:lum(getComputedStyle(document.body).backgroundColor)};}""")
    if light:
        assert xr["bg"] > 230 and xr["ink"] < 80, xr
    else:
        assert xr["bg"] < 60 and xr["ink"] > 180, xr
        assert abs(xr["bg"] - xr["page"]) < 40, xr
    # the outline (shown as the page opens, in a window this wide): a
    # section's own note has no row under its heading
    assert pg.evaluate("document.body.classList.contains('tocshow')")
    nav = pg.evaluate("""() => {const all=[...document.querySelectorAll(
      '.nav .navitem')],on=e=>e.getClientRects().length>0;
      return {shown:all.filter(on).length,
        dups:all.filter(a=>a.classList.contains('navitem-dup')).length,
        dupShown:all.filter(a=>a.classList.contains('navitem-dup')&&on(a))
          .length,
        heads:[...document.querySelectorAll('.nav .navsec-t')].filter(on)
          .map(e=>e.textContent)};}""")
    assert nav["dups"] >= 4 and nav["dupShown"] == 0, nav
    assert nav["shown"] > 0 and "Dataset" in nav["heads"], nav
    # Home's row for a presentation made and changed: its pin and its x at
    # the strength of the line under its name
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(.8)
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    time.sleep(.4)
    pg.keyboard.press("Enter")
    time.sleep(.8)
    pg.evaluate("document.getElementById('film-add').click()")
    time.sleep(1.2)
    pg.evaluate("SemApp.deckClose()")
    time.sleep(.6)
    pg.evaluate("SemApp.goHomeSide('pres')")
    pg.wait_for_function("[...document.querySelectorAll('.recent-i "
                         ".recent-pin')].some(e=>e.getClientRects().length)",
                         timeout=10000)
    row = pg.evaluate("""() => {const r=[...document.querySelectorAll(
      '.recent-i')].find(r=>r.getClientRects().length
        &&r.querySelector('.recent-pin'));
      if(!r) return null;
      const c=e=>e?[getComputedStyle(e).color,getComputedStyle(e).opacity]:null;
      return {pin:c(r.querySelector('.recent-pin')),
        x:c(r.querySelector('.recent-x')),
        sub:c(r.querySelector('.recent-sub'))};}""")
    assert row and row["pin"][1] == "1", row
    if row["x"]:
        assert row["x"][1] == "1", row
    if row["sub"] and "on" not in pg.evaluate(
            "document.querySelector('.recent-i .recent-pin').className"):
        assert row["pin"][0] == row["sub"][0], row
    assert not errors, errors
    ctx.close()
