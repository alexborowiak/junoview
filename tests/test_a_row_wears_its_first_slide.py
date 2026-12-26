"""A presentation's row on Home wears its first slide.

Small, where its icon was: among two dozen presentations the right one is
found by how it looks. It is painted from what the list already holds (a
draft's first slide kept beside its facts, a saved deck's read off the
saved list), never by opening the deck, and a picture too heavy for a
thumbnail that size is drawn as its box. A logbook, a board, a notes page
and a project keep their icons.

What a picture is painted from is a function, run here; Home is driven in
a real browser (JUNOVIEW_BROWSER_TESTS=1).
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


def test_what_a_rows_picture_is_painted_from():
    js = assets.deck_js()
    got = _run(
        lift_var(js, "PIC_SRC_MAX") + "\n" + lift_fn(js, "presPicOf") + "\n"
        "var big=new Array(PIC_SRC_MAX+2).join('x'),small='data:,a';"
        "var deck={name:'talk',tokens:{c:{page:'#fff'}},styles:{h1:{}},"
        "slides:[{layout:'blank',annots:[{k:'image',src:small,x:1},"
        "{k:'image',src:big,x:2,w:30},{k:'text',text:'T'}]},"
        "{layout:'blank',annots:[]}]};"
        "var d=presPicOf(deck),s=d.slides[0],o=deck.slides[0];"
        "var out={kinds:['logbook','starboard','notes','binder','view',"
        "'collection'].map(function(k){"
        "return presPicOf({kind:k,slides:[{}]});}),"
        "none:[presPicOf(null),presPicOf({slides:[]}),presPicOf({name:'x'})],"
        "n:d.slides.length,name:d.name,"
        "same:d.tokens===deck.tokens&&d.styles===deck.styles,"
        "kept:s.annots[0]===o.annots[0]&&s.annots[2]===o.annots[2],"
        "heavy:['src' in s.annots[1],s.annots[1].w,s.annots[1].k],"
        "untouched:o.annots[1].src===big&&deck.slides.length===2&&s!==o,"
        "light:presPicOf({slides:[deck.slides[1]]}).slides[0]"
        "===deck.slides[1]};"
        "console.log('@'+JSON.stringify(out));")
    # only what has a page to show: a logbook's first page and a board, but
    # not a notes page, a project, a view or a collection
    assert [k and k["kind"] for k in got["kinds"][:2]] == ["logbook",
                                                         "starboard"]
    assert got["kinds"][2:] == [None] * 4 and got["none"] == [None] * 3
    # the first slide, with what a slide is painted with, nothing copied
    assert got["n"] == 1 and got["name"] == "talk" and got["same"]
    assert got["kept"] and got["light"]
    # a heavy picture is its box: its bytes are not kept, the deck's are
    assert got["heavy"] == [False, 30, "image"] and got["untouched"]
    # a draft's is kept beside its facts, and read from there
    facts = lift_fn(js, "presFacts")
    assert "pic:(d&&typeof presPicOf==='function')?presPicOf(d):null};" \
        in facts
    pic = lift_fn(js, "presPic")
    assert "if(m&&m.f) return m.pic||null;" in pic
    assert "return presPicOf(savedRawByName(name));" in pic


def _editor(browser, site, w=1300, h=900):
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


def _answer(pg):
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    time.sleep(.4)
    pg.keyboard.press("Enter")
    time.sleep(1.2)


# Home's rows on screen: the name, the size of the picture in the icon's
# place (if there is one), how much is drawn in it, and the icon
ROWS = """() => [...document.querySelectorAll('.recent-i')]
  .filter(r=>r.getClientRects().length).map(r=>{
    const m=r.querySelector('.recent-ic .mini-diagram'),
      q=m?m.getBoundingClientRect():null;
    return {name:r.querySelector('.recent-nm').textContent,
      pic:q?[Math.round(q.width),Math.round(q.height)]:null,
      drawn:m?m.querySelectorAll('*').length:0,
      icon:!!r.querySelector('.recent-ic svg.bic'),
      left:Math.round(r.querySelector('.recent-nm')
        .getBoundingClientRect().left)};})"""


def _home(pg, side):
    pg.evaluate("SemApp.deckState()&&SemApp.deckClose()")
    time.sleep(.6)
    pg.evaluate("s => SemApp.goHomeSide(s)", side)
    pg.wait_for_function("[...document.querySelectorAll('.recent-i')]"
                         ".some(r=>r.getClientRects().length)",
                         timeout=10000)
    time.sleep(1.0)
    return {r["name"]: r for r in pg.evaluate(ROWS)}


@in_a_browser
def test_a_presentations_row_wears_its_first_slide(browser, site):
    ctx, pg, errors = _editor(browser, site)
    # a presentation with something on its first slide
    pg.evaluate("SemApp.deckNew()")
    _answer(pg)
    pg.evaluate("""() => {SemApp.deckPres().slides[0].annots.push(
      {k:'rect',x:10,y:10,w:30,h:30,fill:'#d33'});}""")
    pg.evaluate("document.getElementById('film-add').click()")
    time.sleep(1.2)
    rows = _home(pg, "pres")
    row = rows["presentation"]
    # its first slide, small, where the icon was
    assert row["pic"] and row["icon"] is False, row
    assert 20 < row["pic"][0] <= 56 and 10 < row["pic"][1] <= 32, row
    assert row["drawn"] > 0, row
    was = row["drawn"]
    # changed, it is drawn again
    pg.evaluate("SemApp.deckChoose('presentation')")
    pg.wait_for_function("SemApp.deckState()&&SemApp.deckState().name"
                         "==='presentation'", timeout=10000)
    time.sleep(.8)
    pg.evaluate("""() => {const s=SemApp.deckPres().slides[0];
      s.annots.push({k:'rect',x:50,y:50,w:20,h:20},
        {k:'rect',x:70,y:10,w:10,h:10});SemApp.deckGo(1);}""")
    time.sleep(.5)
    pg.evaluate("document.getElementById('film-add').click()")
    time.sleep(1.2)
    rows = _home(pg, "pres")
    assert rows["presentation"]["drawn"] > was, (was, rows["presentation"])
    # a logbook wears its first page, upright, and in the list of
    # everything its name starts where a presentation's does
    pg.evaluate("document.getElementById('pr-newlog').click()")
    _answer(pg)
    pg.keyboard.type("Words", delay=0)
    time.sleep(1.0)
    rows = _home(pg, "all")
    log = [r for n, r in rows.items() if n.startswith("logbook")]
    assert log and log[0]["pic"] and not log[0]["icon"], rows
    assert log[0]["pic"][0] < log[0]["pic"][1], rows
    assert rows["presentation"]["pic"], rows
    assert log[0]["left"] == rows["presentation"]["left"], rows
    assert not errors, errors
    ctx.close()
