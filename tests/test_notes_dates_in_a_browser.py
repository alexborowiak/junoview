"""Dates in the browser: the month and the timeline.

Tasks with a Start and a Due: Dates shows beside Board; the month puts them
on their Start days, a task dragged to another day takes it (one Ctrl+Z), a
double-click on a day begins a task there, and a task with no Start is under
the month, dragged onto a day to get one. The timeline draws a bar from Start
to Due; one dragged moves both, its right end stretches its Due.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import datetime
import os
import time

import pytest

from decks_browser_helpers import ROOT, launch, serve
from junoview.web import build_web
from test_notes_rows_in_a_browser import PAGE, _files, _page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture()
def browser():
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    b = launch(pw)
    if b is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    yield b
    b.close()
    pw.stop()


def _day(n):
    # (the first of next month and on: every day in one month's grid)
    d = datetime.date.today().replace(day=1) + datetime.timedelta(days=40)
    d = d.replace(day=1) + datetime.timedelta(days=n)
    return d.isoformat()


def _props(pg, nid):
    return {n["id"]: n for n in pg.evaluate(f"SemApp.notesOf('{PAGE}')")}[nid] \
        .get("props", {})


def _drag(pg, a, b, steps=10):
    pg.mouse.move(a[0], a[1])
    pg.mouse.down()
    for i in range(1, steps + 1):
        pg.mouse.move(a[0] + (b[0] - a[0]) * i / steps,
                      a[1] + (b[1] - a[1]) * i / steps)
        time.sleep(.03)
    pg.mouse.up()
    time.sleep(.6)


def _sel(pg, cls, v):
    pg.evaluate("([c,v])=>{const s=document.querySelector(c);s.value=v;"
                "s.dispatchEvent(new Event('change'));}", [cls, v])
    time.sleep(.5)


def test_the_month_and_the_timeline(browser, site, tmp_path):
    ctx, pg, errors = _page(browser, site, tmp_path, w=1500)
    _files(pg, False)
    pg.evaluate("""([p,d])=>SemApp.notesDo(p,[
      {k:'put',note:{id:'t0',title:'Draft methods',text:'',type:'task',
        props:{start:d[0],due:d[1]},made:1,at:1}},
      {k:'put',note:{id:'t1',title:'Run model',text:'',type:'task',
        props:{start:d[2],due:d[3]},made:1,at:1}},
      {k:'put',note:{id:'u0',title:'Undated',text:'',type:'task',
        props:{},made:1,at:1}}])""", [PAGE, [_day(2), _day(5), _day(8), _day(14)]])
    time.sleep(.5)
    assert pg.evaluate("!document.querySelector('#deck-notes .fdp-viewb"
                       "[data-view=dates]').hidden")
    pg.evaluate("document.querySelector('#deck-notes .fdp-viewb[data-view=dates]')"
                ".click()")
    time.sleep(.6)
    _sel(pg, ".jn-dt-by", "f:task:start")
    pg.evaluate("m => { localStorage.setItem('junoview:notes-dates-month', m); }",
                _day(0)[:7])
    pg.evaluate("document.querySelector('.jn-dt-today').click()")
    time.sleep(.3)
    # (to the month of the tasks: Today, then the month after as needed)
    for _ in range(3):
        if pg.evaluate("d=>!!document.querySelector('.jn-dt-cell[data-date=\"'+d+'\"]"
                       ":not(.is-out)')", _day(2)):
            break
        pg.evaluate("document.querySelector('.jn-dt-next').click()")
        time.sleep(.4)
    cell = "d=>[...document.querySelectorAll('.jn-dt-cell[data-date=\"'+d+'\"]" \
        " .jn-dt-chip')].map(c=>c.dataset.id)"
    assert pg.evaluate(cell, _day(2)) == ["t0"]
    assert pg.evaluate(cell, _day(8)) == ["t1"]
    # dragged to another day, and Ctrl+Z
    r = pg.evaluate("""d=>{const c=document.querySelector('.jn-dt-chip[data-id=t0]')
      .getBoundingClientRect();const t=document.querySelector(
      '.jn-dt-cell[data-date="'+d+'"]').getBoundingClientRect();
      return [c.left+10,c.top+8,t.left+20,t.bottom-10];}""", _day(4))
    _drag(pg, r[:2], r[2:])
    assert _props(pg, "t0") == {"start": _day(4), "due": _day(5)}
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    time.sleep(.6)
    assert _props(pg, "t0")["start"] == _day(2)
    # the undated one, from under the month onto a day
    r = pg.evaluate("""d=>{const c=document.querySelector('.jn-dt-tray .jn-dt-chip'
      +'[data-id=u0]').getBoundingClientRect();const t=document.querySelector(
      '.jn-dt-cell[data-date="'+d+'"]').getBoundingClientRect();
      return [c.left+10,c.top+8,t.left+20,t.bottom-10];}""", _day(10))
    _drag(pg, r[:2], r[2:])
    assert _props(pg, "u0") == {"start": _day(10)}
    # a double-click on a day: a task begun there
    pg.evaluate("""d=>{const c=document.querySelector('.jn-dt-cell[data-date="'+d+'"]');
      c.dispatchEvent(new MouseEvent('dblclick',{bubbles:true}));}""", _day(12))
    time.sleep(.8)
    pg.keyboard.type("Write it up")
    pg.keyboard.press("Escape")
    time.sleep(1)
    new = [n for n in pg.evaluate(f"SemApp.notesOf('{PAGE}')")
           if "Write it up" in (n.get("text") or "")]
    assert len(new) == 1 and new[0]["type"] == "task"
    assert new[0]["props"] == {"start": _day(12)}
    # the timeline: Start to Due
    pg.evaluate("document.querySelector('.jn-dt-mode[data-mode=timeline]').click()")
    time.sleep(.6)
    _sel(pg, ".jn-dt-zoom", "day")
    assert pg.evaluate("document.querySelector('.jn-dt-to').value") == "due"
    bar = "id=>{const b=document.querySelector('.jn-dt-bar[data-id='+id+']');" \
        "return [b.dataset.a,b.dataset.b];}"
    assert pg.evaluate(bar, "t1") == [_day(8), _day(14)]
    # moved two days (32 px a day)
    r = pg.evaluate("""(()=>{const b=document.querySelector('.jn-dt-bar[data-id=t1]');
      b.scrollIntoView({inline:'center',block:'nearest'});
      const r=b.getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];})()""")
    _drag(pg, r, [r[0] + 64, r[1]])
    assert _props(pg, "t1") == {"start": _day(10), "due": _day(16)}
    # its right end stretched a day
    r = pg.evaluate("""(()=>{const e=document.querySelector('.jn-dt-bar[data-id=t1] '
      +'.jn-dt-end.r');const r=e.getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];})()""")
    # (the timeline stays where it was scrolled to as it is drawn again)
    assert pg.evaluate("([x,y])=>document.elementFromPoint(x,y).classList"
                       ".contains('jn-dt-end')", r)
    _drag(pg, r, [r[0] + 32, r[1]])
    assert _props(pg, "t1") == {"start": _day(10), "due": _day(17)}
    assert not errors, errors
    ctx.close()


def test_dates_by_keys(browser, site, tmp_path):
    """Design pass 7: a day's chip moved by Alt+arrows (a day, a week), a
    bar by Alt+Left and Alt+Right and its end with Shift, Enter opening its
    note."""
    ctx, pg, errors = _page(browser, site, tmp_path, w=1500)
    _files(pg, False)
    pg.evaluate("""([p,d])=>SemApp.notesDo(p,[
      {k:'put',note:{id:'t0',title:'Draft methods',text:'',type:'task',
        props:{start:d[0],due:d[1]},made:1,at:1}}])""", [PAGE, [_day(2), _day(5)]])
    time.sleep(.5)
    pg.evaluate("document.querySelector('#deck-notes .fdp-viewb[data-view=dates]')"
                ".click()")
    time.sleep(.6)
    _sel(pg, ".jn-dt-by", "f:task:start")
    pg.evaluate("m => localStorage.setItem('junoview:notes-dates-month', m)",
                _day(0)[:7])
    pg.evaluate("document.querySelector('.jn-dt-mode[data-mode=month]').click()")
    time.sleep(.5)
    pg.evaluate("document.querySelector('.jn-dt-chip[data-id=t0]').focus()")
    pg.keyboard.press("Alt+ArrowRight")
    time.sleep(.5)
    assert _props(pg, "t0")["start"] == _day(3)
    pg.keyboard.press("Alt+ArrowDown")
    time.sleep(.5)
    assert _props(pg, "t0")["start"] == _day(10)
    assert pg.evaluate("document.activeElement.dataset.id") == "t0"
    pg.evaluate("document.querySelector('.jn-dt-mode[data-mode=timeline]').click()")
    time.sleep(.6)
    pg.evaluate("document.querySelector('.jn-dt-bar[data-id=t0]').focus()")
    pg.keyboard.press("Alt+ArrowLeft")
    time.sleep(.5)
    # (its Due, before its Start after the month's moves, was drawn as the
    # Start's day: both a day earlier now)
    assert _props(pg, "t0") == {"start": _day(9), "due": _day(9)}
    pg.keyboard.press("Alt+Shift+ArrowRight")
    time.sleep(.5)
    assert _props(pg, "t0") == {"start": _day(9), "due": _day(10)}
    pg.keyboard.press("Enter")
    time.sleep(.8)
    assert pg.evaluate("!!document.querySelector('.jn-modal, .jn-pgv-main')")
    assert not errors, errors
    ctx.close()


def test_a_crowded_day(browser, site, tmp_path):
    """Design pass 19: a day of six notes shows three and "3 more", which
    shows the six and "Fewer"."""
    ctx, pg, errors = _page(browser, site, tmp_path, w=1500)
    _files(pg, False)
    pg.evaluate("""([p,d])=>SemApp.notesDo(p,[0,1,2,3,4,5].map(i=>({k:'put',
      note:{id:'c'+i,title:'Task '+i,text:'',type:'task',props:{start:d},
      made:1,at:1}})))""", [PAGE, _day(4)])
    time.sleep(.5)
    pg.evaluate("document.querySelector('#deck-notes .fdp-viewb[data-view=dates]')"
                ".click()")
    time.sleep(.6)
    _sel(pg, ".jn-dt-by", "f:task:start")
    pg.evaluate("m => localStorage.setItem('junoview:notes-dates-month', m)",
                _day(0)[:7])
    pg.evaluate("document.querySelector('.jn-dt-mode[data-mode=month]').click()")
    time.sleep(.6)
    cell = "d=>{const c=document.querySelector('.jn-dt-cell[data-date=\"'+d+'\"]');" \
        "return [c.querySelectorAll('.jn-dt-chip').length," \
        "(c.querySelector('.jn-dt-more')||{}).textContent||'']}"
    assert pg.evaluate(cell, _day(4)) == [3, "3 more"]
    pg.evaluate("d=>document.querySelector('.jn-dt-cell[data-date=\"'+d+'\"] "
                ".jn-dt-more').click()", _day(4))
    time.sleep(.5)
    assert pg.evaluate(cell, _day(4)) == [6, "Fewer"]
    assert not errors, errors
    ctx.close()
