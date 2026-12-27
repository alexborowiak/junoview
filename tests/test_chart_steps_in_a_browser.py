# ruff: noqa: F811
"""A chart that turns into other charts on its clicks, driven in Chromium
against the real app: the strip in the Chart pane, the steps written as code,
the show, the presenter's window, the Story, the scrolling page, a saved page,
a PDF's pages and a .pptx. JavaScript only, so no Python is downloaded; the
Python side is run in test_chart_code.py.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import re
import zipfile

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    _blank,
    _click,
    open_deck,
)
from test_motion_paths_in_a_browser import (
    _a,
    _deck,
    _next,
    _present,
    _sh,
    _shot,
    _tab,
    _undo,
)

QUARTERS = ["Q1", "Q2", "Q3", "Q4"]
NORTH, SOUTH = [12, 18, 25, 21], [9, 14, 11, 16]
# a line, and then a pie and bars on their side, one after the other
STEPS = [{"ct": "line"}, {"ct": "pie", "title": "As a pie"},
         {"on": 1, "ct": "hbar", "title": "On its side"}]
# what a chart is drawn as: its title, its kind of marks, and whether it is on
# its way to that
SEEN = """area=>{const e=document.querySelector(area+' .an-chart');
  if(!e) return null;
  const s=e.querySelector('.an-chartsvg:not([data-morph])');
  const n=q=>s.querySelectorAll(q).length;
  return [s.querySelector('text').textContent,
    n('polyline')?'line':n('path')?'pie':n('rect')>4?'bars':'?',
    !!e.querySelector('[data-morph]')];}"""


def _chart(x=8, **k):
    return {"k": "chart", "ct": "bar", "cats": QUARTERS, "title": "Sales",
            "series": [{"name": "North", "ys": NORTH},
                       {"name": "South", "ys": SOUTH}],
            "x": x, "y": 10, "w": 45, "h": 60, **k}


def _seen(pg, area="#deck-stage"):
    return pg.evaluate(SEEN, area)


def _ends(pg, n, area="#deck-stage"):
    """Of each object on the slide shown in `area`, how many dots are another
    colour in the first moment of its change than at rest before it, and in
    the last than at rest after it. `n` of them change, each on a click of
    its own and for four seconds."""
    def shot():
        return base64.b64encode(pg.screenshot()).decode()

    def differ(a, b):
        return pg.evaluate("""async ([a,b,area])=>{
          const got=await Promise.all([a,b].map(async s=>{
            const i=new Image();i.src='data:image/png;base64,'+s;
            await i.decode();
            const c=Object.assign(document.createElement('canvas'),
              {width:i.width,height:i.height}).getContext('2d');
            c.drawImage(i,0,0);return c;}));
          return [...document.querySelectorAll(
            area+' .an-item[data-idx]')].map(e=>{
            const r=e.getBoundingClientRect(),q=[Math.floor(r.x-6),
              Math.floor(r.y-6),Math.ceil(r.width+12),Math.ceil(r.height+12)];
            const [u,v]=got.map(c=>c.getImageData(...q).data);let n=0;
            for(let i=0;i<u.length;i+=4) if(Math.abs(u[i]-v[i])
              +Math.abs(u[i+1]-v[i+1])+Math.abs(u[i+2]-v[i+2])>40) n++;
            return n;});}""", [a, b, area])

    def at(ms, changing):
        pg.evaluate("ms=>{window.late=ms}", ms)
        pg.wait_for_timeout(200)
        assert pg.locator(f"{area} [data-morph]").count() == changing
        return shot()
    rest = shot()
    pg.evaluate("""()=>{const t=performance.now();window.late=0;
      performance.now=()=>t+window.late;}""")
    for _ in range(n):
        _next(pg, wait=60)
    first, last, after = at(0, n), at(3999.99, n), at(4100, 0)
    return list(zip(differ(rest, first), differ(last, after), strict=True))


def _press(pg, key, pane="chartpane"):
    pg.click(f"#{pane} [data-ck='{key}']")
    pg.wait_for_timeout(300)


def _tile(pg):
    """the Chart pane, by its tile on the Animation tab"""
    _click(pg, 0)
    _tab(pg, "animation")
    pg.click("#anim-steps")
    pg.wait_for_timeout(300)


def _kind(pg, name):
    pg.click(f"#chartpane button:has-text('{name}') >> nth=0")
    pg.wait_for_timeout(300)


def _keys(pg):
    return pg.evaluate("[...document.querySelectorAll('#chartpane .chs-row "
                       "[data-ck]')].map(e=>e.textContent)")


# --------------------------------------------------------------------------
# by hand


def test_a_step_is_made_and_changed_and_undone(open_deck):
    pg = open_deck(_deck(_chart(), _sh(x=70, y=60)))
    # there for a chart, and not for what has no steps
    _click(pg, 2)
    _tab(pg, "animation")
    assert pg.evaluate("document.getElementById('anim-steps').hidden")
    _tile(pg)
    assert _keys(pg) == ["Add a step", "Write them as code"]
    assert "states" not in _a(pg)
    _press(pg, "chs-add")
    # one that is no different says so
    assert _a(pg)["states"] == [{}]
    assert "still the same as step 1" in pg.inner_text("#chartpane")
    _kind(pg, "Line")
    assert _a(pg)["states"] == [{"ct": "line"}] and _a(pg)["ct"] == "bar"
    assert "Everything below is step 2 of 2" in pg.inner_text("#chartpane")
    assert _seen(pg)[1] == "line"
    _shot(pg, "chart-steps-pane")
    # a title typed is this step's alone
    box = "#chartpane input.cp-text >> nth=0"
    pg.fill(box, "Later")
    pg.press(box, "Enter")
    pg.wait_for_timeout(300)
    assert _a(pg)["states"] == [{"ct": "line", "title": "Later"}]
    assert _a(pg)["title"] == "Sales"
    # the first is the chart as it was; a small picture has that one
    _press(pg, "chs-0")
    assert _seen(pg)[:2] == ["Sales", "bars"]
    small = "document.querySelectorAll('#film-list .an-chartsvg %s').length"
    assert pg.evaluate(small % "rect") and not pg.evaluate(small % "polyline")
    # going on to the next plays it
    pg.click("#chartpane [data-ck='chs-1']")
    pg.wait_for_timeout(200)
    assert _seen(pg) == ["Later", "line", True]
    pg.wait_for_timeout(1100)
    assert _seen(pg) == ["Later", "line", False]
    _undo(pg)
    assert _a(pg)["states"] == [{"ct": "line"}]
    _undo(pg)
    assert _a(pg)["states"] == [{}]


def test_how_a_step_comes_and_in_what_order(open_deck):
    pg = open_deck(_deck(_chart(states=STEPS[:2])))
    _tile(pg)
    assert _keys(pg)[:4] == ["1", "2", "3", "Play"]
    _press(pg, "chs-2")
    _press(pg, "chs-b")
    assert _a(pg)["states"][1]["after"] == 1
    # a box has the longest there is, which is what is played
    for what, key, most in (("Waits", "after", 60), ("Takes", "dur", 30)):
        box = f"#chartpane [aria-label='{what}, in seconds']"
        for v, want in (("99", most), ("2.5", 2.5), ("", {"after": 1}.get(key))):
            pg.fill(box, v)
            pg.press(box, "Enter")
            pg.wait_for_timeout(150)
            assert _a(pg)["states"][1].get(key) == want
    _press(pg, "chs-o")
    assert _a(pg)["states"][1] == {"ct": "pie", "title": "As a pie", "on": 1}
    # its place changed, it is still itself
    _press(pg, "chs-up")
    assert _a(pg)["states"] == [{"ct": "pie", "title": "As a pie"},
                                {"ct": "line", "title": "Sales"}]
    _press(pg, "chs-dn")
    assert _a(pg)["states"] == [{"ct": "line"},
                                {"ct": "pie", "title": "As a pie"}]
    _press(pg, "chs-1")
    _press(pg, "chs-del")
    assert _a(pg)["states"] == [{"ct": "pie", "title": "As a pie"}]
    # the first out: the chart is what the second was
    _press(pg, "chs-0")
    _press(pg, "chs-del")
    a = _a(pg)
    assert a["ct"] == "pie" and "states" not in a
    # all of it is one Ctrl+Z each
    _undo(pg)
    assert _a(pg)["ct"] == "bar" and len(_a(pg)["states"]) == 1


def test_play_goes_through_them(open_deck):
    pg = open_deck(_deck(_chart(states=STEPS)))
    _tile(pg)
    pg.click("#chartpane [data-ck='chs-play']")
    seen = []
    for _ in range(26):
        pg.wait_for_timeout(200)
        now = _seen(pg)[0]
        if not seen or seen[-1] != now:
            seen.append(now)
    assert seen == ["Sales", "On its side"]
    assert _keys(pg)[4] == "Play"            # and stops at the end
    # stopped, it stays where it is
    _press(pg, "chs-play")
    _press(pg, "chs-play")
    was = _seen(pg)[0]
    pg.wait_for_timeout(1500)
    assert _seen(pg)[0] == was


def test_the_right_click_menu_and_the_numbers_are_the_steps_own(open_deck):
    pg = open_deck(_deck(_chart()))
    xy = pg.evaluate("(()=>{const r=document.querySelector('.an-chart')"
                     ".getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*xy, button="right")
    pg.wait_for_timeout(300)
    pg.click("text=Turn into another chart on a click")
    pg.wait_for_timeout(300)
    assert _a(pg)["states"] == [{}]
    # a number typed in the grid is step 2's
    pg.evaluate("window.SemDeckChart.dataDlg(0)")
    pg.wait_for_timeout(300)
    _shot(pg, "chart-steps-numbers")
    cell = pg.locator("#chart-data input").filter(visible=True)
    at = [i for i in range(cell.count()) if cell.nth(i).input_value() == "25"]
    cell.nth(at[0]).fill("40")
    pg.wait_for_timeout(200)
    pg.click("#chart-data button:has-text('Apply')")
    pg.wait_for_timeout(300)
    a = _a(pg)
    assert a["series"][0]["ys"] == NORTH
    assert a["states"][0]["series"][0]["ys"] == [12, 18, 40, 21]
    assert "ys" not in a["states"][0]["series"][1]


def _grid(pg):
    """the numbers pop-up of the first chart"""
    pg.evaluate("window.SemDeckChart.dataDlg(0)")
    pg.wait_for_timeout(300)


def _put(pg, was, now):
    """the cell that says `was`, typed over"""
    cell = pg.locator("#chart-data input").filter(visible=True)
    at = [i for i in range(cell.count()) if cell.nth(i).input_value() == was]
    cell.nth(at[0]).fill(now)
    pg.wait_for_timeout(350)


def _apply(pg):
    pg.click("#chart-data button:has-text('Apply')")
    pg.wait_for_timeout(300)


def _line_of(pg):
    return pg.evaluate("document.querySelector('#deck-stage .an-chartsvg"
                       ":not([data-morph]) polyline').getAttribute('points')")


def _undo_now(pg):
    """by its button: Ctrl+Z in a cell is the cell's own"""
    pg.evaluate("document.getElementById('dc-undo').click()")
    pg.wait_for_timeout(400)


def test_numbers_typed_for_a_step_are_kept_once_applied(open_deck):
    st = [{"ct": "line"}, {"ct": "bar", "title": "End"}]
    pg = open_deck(_deck(_chart(states=st)))
    _tile(pg)
    _press(pg, "chs-1")
    pg.wait_for_timeout(1200)
    drawn = _line_of(pg)
    _grid(pg)
    _put(pg, "25", "40")
    # on the slide, and not in the presentation: a save would not have them
    assert _line_of(pg) != drawn and _a(pg)["states"] == st
    pg.click("#chart-data-cancel")
    pg.wait_for_timeout(300)
    assert _line_of(pg) == drawn and _a(pg)["states"] == st
    # a series renamed there is the same one in the steps after it
    _grid(pg)
    _put(pg, "25", "40")
    _put(pg, "South", "Coast")
    _apply(pg)
    a = _a(pg)
    assert [x["name"] for x in a["series"]] == ["North", "South"]
    assert a["series"][0]["ys"] == NORTH
    assert [x["ys"] for x in a["states"][0]["series"]] == [
        [12, 18, 40, 21], SOUTH]
    assert a["states"][1] == st[1]
    _press(pg, "chs-2")
    pg.wait_for_timeout(1200)
    said = pg.evaluate("document.querySelector('#deck-stage .an-chart')"
                       ".textContent")
    assert "End" in said and "Coast" in said and "South" not in said


def test_an_undo_while_the_numbers_are_open(open_deck):
    pg = open_deck(_deck(_chart(states=[{"ct": "line"}])))
    _tile(pg)
    _press(pg, "chs-1")
    pg.wait_for_timeout(1200)
    box = "#chartpane input.cp-text >> nth=0"
    pg.fill(box, "Later")
    pg.press(box, "Enter")
    pg.wait_for_timeout(300)
    # every object is made anew by it: the numbers go to the chart it is now
    _grid(pg)
    _put(pg, "25", "40")
    _undo_now(pg)
    _apply(pg)
    st = _a(pg)["states"]
    assert "title" not in st[0] and st[0]["ct"] == "line"
    assert st[0]["series"][0]["ys"] == [12, 18, 40, 21]
    assert _a(pg)["series"][0]["ys"] == NORTH
    # the step they are of undone, they have nowhere to go
    _press(pg, "chs-add")
    assert len(_a(pg)["states"]) == 2
    _grid(pg)
    _put(pg, "40", "3")
    _undo_now(pg)
    if pg.locator("#chart-data").count():
        _apply(pg)
    assert _a(pg)["states"] == st and _a(pg)["series"][0]["ys"] == NORTH


def test_a_change_to_two_charts_is_to_the_step_each_shows(open_deck):
    pg = open_deck(_deck(_chart(states=[{"ct": "line"}]),
                         _chart(x=54, w=40, states=[{"ct": "area"}])))
    _tile(pg)
    _press(pg, "chs-1")
    pg.wait_for_timeout(1200)
    _click(pg, 1)
    _click(pg, 0, shift=True)
    assert "2 charts selected. Steps, title" in pg.inner_text("#chartpane")
    pg.click("#chartpane label:has-text('Data labels')")
    pg.wait_for_timeout(300)
    one, two = _a(pg, 0), _a(pg, 1)
    assert one["states"] == [{"ct": "line", "labels": 1}]
    assert "labels" not in one
    # the other stands on its first, and that is what changed
    assert two["labels"] == 1 and two["states"] == [{"ct": "area"}]


def test_a_board_has_no_clicks_and_no_steps(open_deck):
    pg = open_deck(_deck(_chart(states=STEPS)))
    pg.evaluate("SemApp.deckPres().kind='starboard'")
    pg.evaluate("SemApp.deckGo(0)")
    pg.wait_for_timeout(500)
    # it is the chart it arrives as
    assert _seen(pg)[:2] == ["Sales", "bars"]
    pg.evaluate("window.SemDeckChart.pane(true)")
    _click(pg, 0)
    assert "Add a step" not in pg.inner_text("#chartpane")


# --------------------------------------------------------------------------
# as code


def _open(pg):
    _tile(pg)
    pg.click("#chartpane [data-ck='chs-code']")
    pg.wait_for_timeout(300)


def _done(pg):
    pg.wait_for_function(
        "(()=>{const o=document.querySelector('#cdmpane .scr-out');"
        "return o&&!o.hidden&&!o.classList.contains('busy');})()")
    pg.wait_for_timeout(150)


def _type(pg, code):
    pg.fill("#cdmpane .scr-ta", code)
    pg.press("#cdmpane .scr-ta", "Shift+Enter")
    _done(pg)


def _said(pg):
    return pg.inner_text("#cdmpane .scr-out")


def test_an_example_runs_and_its_steps_are_kept(open_deck):
    pg = open_deck(_deck(_chart()))
    _open(pg)
    assert "Steps as code" in pg.inner_text("#cdmpane")
    pg.click("#cdmpane .cdm-eg button:has-text('Change type')")
    _done(pg)
    a = _a(pg)
    assert a["states"] == [{"ct": "line"}, {
        "ct": "hbar", "title": "The same numbers, on their side"}]
    assert a["gen"]["lang"] == "javascript" and "steps" in a["gen"]["src"]
    # what it made plays at once, and the show plays it with no code
    pg.wait_for_timeout(300)
    _present(pg)
    pg.evaluate("document.querySelectorAll('iframe').forEach(f=>f.remove())")
    assert _seen(pg) == ["Sales", "bars", False]
    _next(pg, wait=300)
    assert _seen(pg) == ["Sales", "line", True]
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(700)
    # one Ctrl+Z takes a run back
    _undo(pg)
    assert "states" not in _a(pg)


def test_code_of_your_own_and_a_slip_in_it(open_deck):
    pg = open_deck(_deck(_chart()))
    _open(pg)
    pg.click("#cdmpane .cdm-eg button:has-text('Build up')")
    _done(pg)
    a = _a(pg)
    assert a["states"][0]["first"] == 1 and a["states"][0]["cats"] == ["Q1"]
    assert [s.get("on") for s in a["states"]] == [None, None, 1, 1]
    assert a["cats"] == QUARTERS and a["series"][0]["ys"] == NORTH
    _type(pg, "function steps(chart) {\n  console.log(chart.type);\n"
              "  return [chart, [{ title: 'A' }, { title: 'B', "
              "colors: { North: 'tomato' } }]];\n}")
    a = _a(pg)
    assert "bar" in _said(pg)
    assert a["states"][0] == {"title": "A"} and a["states"][1]["on"] == 1
    assert a["states"][1]["series"][0]["color"] == "#ff6347"
    was = a["states"]
    # a slip is said, and what was there stays
    _type(pg, "function steps(chart) {\n  return [chart, { type: 'lin' }];\n}")
    assert 'Chart 2: there is no chart type "lin"' in _said(pg)
    assert _a(pg)["states"] == was
    _type(pg, "function steps(chart) {\n  return [chart, nothing];\n}")
    assert "nothing is not defined" in _said(pg)
    assert _a(pg)["states"] == was
    # its numbers changed since: it is said, where the steps are
    pg.evaluate("window.SemDeckChart.pane(true)")
    pg.wait_for_timeout(300)
    assert "have changed since" in pg.inner_text("#chartpane")
    # and in the Check panel, for a talk that would show the old ones
    pg.evaluate("document.getElementById('mi-review').click()")
    assert "The steps of this chart are out of date" in pg.inner_text(
        "#rv-lints")
    pg.click("#rv-close")
    # the code off, the steps stay to be changed by hand
    pg.click("#chartpane [data-ck='chs-code']")
    pg.wait_for_timeout(300)
    pg.click("#cdmpane button:has-text('Remove code')")
    pg.wait_for_timeout(300)
    a = _a(pg)
    assert "gen" not in a and a["states"] == was


def test_numbers_changed_while_the_code_runs_are_told(open_deck):
    """the steps are of the numbers it was given, and say so"""
    pg = open_deck(_deck(_chart()))
    _open(pg)
    pg.click("#cdmpane .cdm-eg button:has-text('Change type')")
    _done(pg)
    says = "document.getElementById('chartpane').textContent"
    pg.evaluate("window.SemDeckChart.pane(true)")
    pg.wait_for_timeout(200)
    assert "Made by its code" in pg.evaluate(says)
    pg.click("#chartpane [data-ck='chs-code']")
    pg.wait_for_timeout(300)
    pg.fill("#cdmpane .scr-ta", "async function steps(chart) {\n"
            "  await new Promise(go => setTimeout(go, 900));\n"
            "  return [chart, { title: 'Later' }];\n}")
    pg.press("#cdmpane .scr-ta", "Shift+Enter")
    pg.wait_for_timeout(250)
    pg.evaluate("SemApp.deckPres().slides[0].annots[0].series[0].ys[0]=77")
    _done(pg)
    a = _a(pg)
    assert a["series"][0]["ys"][0] == 77
    assert a["states"][0]["first"] == 1
    assert a["states"][0]["series"][0]["ys"][0] == NORTH[0]
    assert a["states"][1:] == [{"title": "Later"}]
    pg.evaluate("window.SemDeckChart.pane(true)")
    pg.wait_for_timeout(200)
    assert "have changed since" in pg.evaluate(says)
    # code that makes no steps has none to speak for
    pg.click("#chartpane [data-ck='chs-code']")
    pg.wait_for_timeout(300)
    _type(pg, "function steps(chart) {\n  return [chart];\n}")
    assert "gen" in _a(pg) and "states" not in _a(pg)
    pg.evaluate("window.SemDeckChart.pane(true)")
    pg.wait_for_timeout(200)
    assert "Made by its code" not in pg.evaluate(says)
    assert "have changed since" not in pg.evaluate(says)


def test_the_chart_it_arrives_as_is_what_is_seen_of_it(open_deck):
    """by a small picture of the slide, a board, and a show with no clicks:
    not the numbers the code was given"""
    pg = open_deck(_deck(_chart()))
    _open(pg)
    pg.click("#cdmpane .cdm-eg button:has-text('Turn a dial')")
    _done(pg)
    pg.evaluate("document.querySelector('#cdmpane [data-ck=chs-play]')"
                ".click()")                        # what it made is playing
    pg.wait_for_timeout(500)
    small = pg.evaluate("[...document.querySelectorAll('#film-list "
                        ".an-chartsvg text')].map(t=>t.textContent)")
    assert "sin(kx), k = 1.0" in small, small
    assert "Chart \u2014 line, 1 series" in pg.inner_text("#cdmpane")
    # one chart is nothing to click for, and is still the one that is shown
    _type(pg, "function steps(chart) {\n  return { type: 'line' };\n}")
    assert "nothing to click for" in _said(pg)
    assert _a(pg)["states"] == [{"first": 1, "ct": "line"}]
    assert _seen(pg) == ["Sales", "line", False]
    assert "Play" not in pg.inner_text("#cdmpane .chs-row")
    _present(pg)
    assert _seen(pg) == ["Sales", "line", False]


def test_one_chart_has_two_kinds_of_code(open_deck):
    """how it moves, and what it turns into"""
    pg = open_deck(_deck(_chart()))
    _open(pg)
    pg.click("#cdmpane .cdm-eg button:has-text('Change type')")
    _done(pg)
    # the ribbon's tile makes the same pane the one for its moves
    pg.evaluate("document.getElementById('anim-code').click()")
    pg.wait_for_timeout(300)
    assert "Steps as code" not in pg.inner_text("#cdmpane")
    pg.click("#cdmpane .mv-tile[data-eg=bounce]")
    pg.wait_for_function("(SemApp.deckPres().slides[0].annots[0].paths||[])"
                         ".some(p=>p.pts.length>2)")
    a = _a(pg)
    assert a["paths"][0]["eg"] == "bounce" and len(a["states"]) == 2
    _open(pg)
    assert "steps(chart)" in pg.input_value("#cdmpane .scr-ta")
    # an example is said again in the other language, and not run yet
    pg.click("#cdmpane button:has-text('Python')")
    pg.wait_for_timeout(300)
    assert "def steps(chart):" in pg.input_value("#cdmpane .scr-ta")
    assert _a(pg)["gen"]["lang"] == "python" and _a(pg)["states"] == a["states"]


SLOW = ("async function steps(chart) {\n"
        "  await new Promise(go => setTimeout(go, 1500));\n"
        "  return [chart, { title: 'Later' }, { title: 'Last' }];\n}")


def test_a_run_that_ends_while_numbers_are_typed(open_deck):
    pg = open_deck(_deck(_chart()))
    _open(pg)
    pg.click("#cdmpane .cdm-eg button:has-text('Change type')")
    _done(pg)
    pg.fill("#cdmpane .scr-ta", SLOW)
    pg.press("#cdmpane .scr-ta", "Shift+Enter")
    # the chart's own are let be, and go in when they are applied
    _grid(pg)
    _put(pg, "25", "40")
    _done(pg)
    made = [{"title": "Later"}, {"title": "Last"}]
    assert _a(pg)["states"] == made and _a(pg)["series"][0]["ys"] == NORTH
    pg.wait_for_timeout(900)              # nothing plays over them
    _apply(pg)
    a = _a(pg)
    assert a["series"][0]["ys"] == [12, 18, 40, 21] and a["states"] == made
    # those of a step are of one the code makes again
    pg.click("#cdmpane [data-ck='chs-1']")
    pg.wait_for_timeout(1200)
    pg.press("#cdmpane .scr-ta", "Shift+Enter")
    _grid(pg)
    _put(pg, "40", "7")
    _done(pg)
    assert not pg.locator("#chart-data").count()
    assert _a(pg)["states"] == made


def test_the_numbers_of_another_chart_hold_nothing_back(open_deck):
    pg = open_deck(_deck(_chart(), _chart(x=54, w=40)))
    _open(pg)
    pg.click("#cdmpane .cdm-eg button:has-text('Change type')")
    _done(pg)
    pg.fill("#cdmpane .scr-ta", SLOW)
    pg.press("#cdmpane .scr-ta", "Shift+Enter")
    pg.evaluate("window.SemDeckChart.dataDlg(1)")
    _done(pg)
    pg.wait_for_function("document.querySelector('#deck-stage .an-chart')"
                         ".textContent.includes('Last')")
    assert pg.locator("#chart-data").count() == 1


def test_f5_from_the_code_starts_the_show(open_deck):
    pg = open_deck(_deck(_chart()))
    _open(pg)
    pg.click("#cdmpane .cdm-eg button:has-text('Change type')")
    _done(pg)
    pg.focus("#cdmpane .scr-ta")
    pg.keyboard.press("F5")
    pg.wait_for_function("!document.querySelector('.deck.editing')")
    pg.wait_for_timeout(600)
    _next(pg, wait=1300)
    assert _seen(pg) == ["Sales", "line", False]


# --------------------------------------------------------------------------
# everywhere it plays


def test_the_show_plays_each_step(open_deck):
    pg = open_deck([*_deck(_chart(states=STEPS),
                           _sh(x=70, y=60, anim={"type": "fade",
                                                 "order": 0})),
                    {"layout": "blank", "sid": "s1", "annots": [
                        {"k": "text", "x": 5, "y": 5, "w": 40,
                         "text": "Next"}]}])
    _present(pg)
    assert _seen(pg) == ["Sales", "bars", False]
    # what is animated comes first, and the chart's steps after it
    _next(pg, wait=600)
    assert _seen(pg) == ["Sales", "bars", False]
    _next(pg, wait=250)
    assert _seen(pg) == ["Sales", "line", True]
    pg.wait_for_timeout(1100)
    assert _seen(pg) == ["Sales", "line", False]
    # two in one click, and then it rests on the last
    _next(pg, wait=1600)
    assert _seen(pg) == ["On its side", "bars", True]
    pg.wait_for_timeout(900)
    assert _seen(pg) == ["On its side", "bars", False]
    # a step back is at once
    _next(pg, "ArrowLeft", 80)
    assert _seen(pg) == ["Sales", "line", False]
    _next(pg, wait=300)
    _next(pg, wait=600)
    assert pg.evaluate("!document.querySelector('#deck-stage .an-chart')")


ONE = [{"name": "North", "ys": NORTH, "color": "#1f77b4"}]
BOTH = [*ONE, {"name": "South", "ys": SOUTH, "color": "#ff7f0e"}]
WAYS = {
    "a series goes": ({"series": BOTH}, {"series": [
        ONE[0], {**BOTH[1], "hide": 1}]}),
    "bars to a line": ({"series": BOTH}, {"ct": "line"}),
    "bars to a pie": ({"series": ONE}, {"ct": "pie"}),
    "stacked to side by side": ({"series": BOTH, "stack": 1},
                                {"stack": None}),
    "a line to an area": ({"series": BOTH, "ct": "line"}, {"ct": "area"}),
    "one more category": ({"series": ONE}, {
        "cats": [*QUARTERS, "Q5"], "series": [{**ONE[0], "ys": [*NORTH, 30]}]}),
    "onto its side": ({"series": BOTH, "labels": 1}, {"ct": "hbar"}),
    "another title and legend": ({"series": BOTH}, {
        "title": "Later", "legend": "right"}),
}


def test_it_begins_and_ends_as_the_charts_themselves(open_deck):
    """Nothing in it jumps when the change starts, or when it is over."""
    pg = open_deck(_deck(*(_chart(
        2 + i % 4 * 24.5, y=8 + i // 4 * 44, w=22, h=38, **a,
        states=[{**b, "dur": 4}]) for i, (a, b) in enumerate(WAYS.values()))))
    _present(pg)
    assert not {k: n for k, n in zip([*WAYS, "the picture"], _ends(
        pg, len(WAYS)), strict=True) if max(n) > 40}


def test_the_next_click_does_not_wait_for_the_change(open_deck):
    pg = open_deck(_deck(_chart(states=[{"ct": "line", "dur": 4},
                                        {"ct": "pie"}])))
    _present(pg)
    _next(pg, wait=300)
    assert _seen(pg) == ["Sales", "line", True]
    _next(pg, wait=250)
    assert _seen(pg) == ["Sales", "pie", True]
    pg.wait_for_timeout(1200)
    assert _seen(pg) == ["Sales", "pie", False]
    assert pg.evaluate("document.querySelectorAll('#deck-stage .an-chartsvg')"
                       ".length") == 1


def test_a_jump_to_the_start_has_the_chart_it_arrives_as(open_deck):
    pg = open_deck(_deck(_chart(states=[{"ct": "line"}, {"ct": "pie"}])))
    _present(pg)
    _next(pg, wait=1300)
    # half way through the second, back to the start at once
    _next(pg, wait=300)
    assert _seen(pg) == ["Sales", "pie", True]
    pg.keyboard.press("Home")
    pg.wait_for_timeout(120)
    assert _seen(pg) == ["Sales", "bars", False]
    # and from there it goes through them again
    _next(pg, wait=300)
    assert _seen(pg) == ["Sales", "line", True]


def test_a_step_that_comes_by_itself(open_deck):
    pg = open_deck(_deck(_chart(states=[
        {"ct": "line", "dur": 0.2}, {"ct": "pie", "after": 0.5}])))
    _present(pg)
    _next(pg, wait=350)
    assert _seen(pg)[1] == "line"
    pg.wait_for_timeout(1800)
    assert _seen(pg) == ["Sales", "pie", False]


def test_its_series_come_first(open_deck):
    pg = open_deck(_deck(_chart(
        anim={"type": "fade", "order": 0, "by": "series"},
        states=[{"ct": "line"}])))
    _present(pg)
    kinds = [_seen(pg) and _seen(pg)[1]]
    for _ in range(4):
        _next(pg, wait=1300)
        kinds.append(_seen(pg)[1])
    assert kinds[-1] == "line" and kinds[-2] == "bars", kinds


@pytest.mark.parametrize("off", ["the computer's", "the show's"])
def test_with_no_motion_they_still_change(open_deck, off):
    """at once: they are what is shown, not how it is"""
    pg = open_deck(_deck(_chart(states=STEPS)))
    if off == "the computer's":
        pg.emulate_media(reduced_motion="reduce")
    _present(pg)
    if off == "the show's":
        _next(pg, "a", 200)
    assert _seen(pg) == ["Sales", "bars", False]
    _next(pg, wait=60)
    assert _seen(pg) == ["Sales", "line", False]
    _next(pg, wait=60)
    assert _seen(pg) == ["On its side", "bars", False]


def test_the_presenters_window_and_the_scrolling_page(open_deck):
    pg = open_deck(_deck(_chart(states=STEPS)))
    pg.click("#rbn-tab-present")
    pg.wait_for_timeout(300)
    with pg.context.expect_page() as pi:
        pg.click("#pr-presenter")
    w = pi.value
    w.wait_for_timeout(800)
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(900)
    w.wait_for_timeout(300)
    assert _seen(w, "#jvp-now") == ["Sales", "bars", False]
    assert _seen(w, "#jvp-next")[1] == "line"
    _next(pg, wait=350)
    assert _seen(w, "#jvp-now") == ["Sales", "line", True]
    assert _seen(w, "#jvp-next")[:2] == ["On its side", "bars"]
    pg.wait_for_timeout(1200)
    assert _seen(w, "#jvp-now") == ["Sales", "line", False]
    w.close()
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(600)
    pg.evaluate("document.getElementById('pr-scroll').click()")
    page = ".deck-scroll-body .print-page"
    pg.wait_for_selector(page)
    seen = []
    for _ in range(9):
        pg.wait_for_timeout(500)
        seen.append(_seen(pg, page))
    assert ["Sales", "line", True] in seen, seen
    assert seen[-1] == ["On its side", "bars", False], seen


def test_the_story_has_each_click(open_deck):
    pg = open_deck(_deck(_chart(states=STEPS)))
    _tab(pg, "animation")
    pg.evaluate("document.getElementById('anim-story').click()")
    pg.wait_for_timeout(1200)
    stop = "#story-strip .story-stop[data-stop='%d']"
    assert [_seen(pg, stop % i)[:2] for i in range(3)] == [
        ["Sales", "bars"], ["Sales", "line"], ["On its side", "bars"]]
    # picked, the slide is edited with the chart that click shows
    pg.evaluate("s=>document.querySelector(s).click()", stop % 1)
    pg.wait_for_timeout(700)
    assert _seen(pg)[:2] == ["Sales", "line"]
    pg.evaluate("document.getElementById('story-play').click()")
    pg.wait_for_timeout(800)
    assert _seen(pg, "#story-playing")[2]


def test_a_saved_page_plays_them(open_deck, tmp_path):
    pg = open_deck(_deck(_chart(states=STEPS)))
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    f = tmp_path / "talk.html"
    dl.value.save_as(str(f))
    p2 = pg.context.new_page()
    errs = []
    p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.goto(f.as_uri())
    p2.wait_for_timeout(700)
    # read and printed, it is the last
    assert _seen(p2, "#print-root>.print-page")[:2] == ["On its side", "bars"]
    p2.evaluate("document.getElementById('jv-present').click()")
    p2.wait_for_timeout(500)
    show = "#jv-show"
    assert _seen(p2, show) == ["Sales", "bars", False]
    p2.keyboard.press("ArrowRight")
    p2.wait_for_timeout(300)
    assert _seen(p2, show) == ["Sales", "line", True]
    p2.wait_for_timeout(1200)
    assert _seen(p2, show) == ["Sales", "line", False]
    p2.keyboard.press("ArrowRight")
    p2.wait_for_timeout(300)
    assert _seen(p2, show) == ["On its side", "bars", True]
    p2.wait_for_timeout(2200)
    assert _seen(p2, show) == ["On its side", "bars", False]
    p2.keyboard.press("ArrowLeft")
    p2.wait_for_timeout(150)
    assert _seen(p2, show) == ["Sales", "line", False]
    p2.close()
    assert not errs, errs


def test_a_pdf_and_a_page_for_each_click(open_deck):
    pg = open_deck(_deck(_chart(states=STEPS)))
    got = pg.evaluate("""()=>{const r=SemDeckStepsRoot();
      const out=[...r.querySelectorAll(':scope>.print-page .an-chartsvg')]
        .map(s=>s.querySelector('text').textContent
          +(s.querySelector('polyline')?' line':''));
      r.remove();return out;}""")
    assert got == ["Sales", "Sales line", "On its side"]


def test_powerpoint_has_a_chart_for_each(open_deck):
    pg = open_deck(_deck(_chart(states=STEPS), _sh(x=70, y=60)))
    pg.evaluate("window.__p=window.SemDeckPptx();0")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    assert "2 chart steps (one chart replaces another" in pg.inner_text(
        "#ask-dlg")
    pg.click("#ask-ok")
    data = base64.b64decode(pg.evaluate("""async () => {
      const r = await window.__p;
      const u = new Uint8Array(await r.blob.arrayBuffer());
      let s = '';
      for (let i = 0; i < u.length; i += 0x8000)
        s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
      return btoa(s);}"""))
    z = zipfile.ZipFile(io.BytesIO(data))
    charts = [z.read(n).decode() for n in sorted(z.namelist())
              if re.fullmatch(r"ppt/charts/chart\d+\.xml", n)]
    kinds = [re.search(r"<c:(bar|line|pie)Chart>", x).group(1)
             + ("" if '<c:barDir val="bar"/>' not in x else " on its side")
             for x in charts]
    assert sorted(kinds) == ["bar", "bar on its side", "line"]
    slide = z.read("ppt/slides/slide1.xml").decode()
    # the first there from the start; each of the others brought by a click,
    # which takes the one before away
    assert re.findall(r'presetClass="(\w+)"', slide) == [
        "exit", "entr", "exit", "entr"]
    assert slide.count('nodeType="clickEffect"') == 2


# --------------------------------------------------------------------------
# what else is done with it


def test_a_copy_has_its_steps_and_its_own_place_in_them(open_deck):
    pg = open_deck(_deck(_chart(states=STEPS)))
    _tile(pg)
    _press(pg, "chs-1")
    pg.wait_for_timeout(1100)
    pg.keyboard.press("Escape")
    _click(pg, 0)
    pg.keyboard.press("Control+c")
    pg.wait_for_timeout(200)
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(500)
    a, b = _a(pg), _a(pg, 2)
    assert b["k"] == "chart" and b["states"] == a["states"]
    assert b.get("oid") != a.get("oid")


def test_remove_all_animation_leaves_the_steps_and_says_so(open_deck):
    pg = open_deck(_deck(_chart(states=STEPS),
                         _sh(x=70, y=60, anim={"type": "fade", "order": 0})))
    _tab(pg, "animation")
    pg.evaluate("document.getElementById('anim-clear').click()")
    pg.wait_for_timeout(300)
    assert len(_a(pg)["states"]) == 3 and "anim" not in _a(pg, 1)
    said = pg.evaluate("document.getElementById('deck-toast').textContent")
    assert "2 clicks left, for the steps of its chart" in said, said
