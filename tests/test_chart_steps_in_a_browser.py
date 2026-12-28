# ruff: noqa: F811
"""A chart that turns into other charts on its clicks, driven in Chromium
against the real app: the steps in the Chart pane, the gallery of ways to
change, their sliders and their code, the show, the presenter's window, the
Story, the scrolling page, a saved page, a PDF's pages and a .pptx.
JavaScript only, so no Python is downloaded; the Python side is run in
test_chart_code.py and test_ways.py.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import json
import re
import zipfile

import pytest

from decks_browser_helpers import menu_row
from helpers_steps_pane import (
    BOX,
    cards,
    code,
    done,
    knob,
    made,
    press,
    says,
    shown,
    take,
    tile,
    type_code,
    ways,
)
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


def _js(v):
    """a value as JSON.stringify writes it, as a string in the page"""
    return json.dumps(json.dumps(v, separators=(",", ":")))


def _seen(pg, area="#deck-stage"):
    return pg.evaluate(SEEN, area)


def _ends(pg, n, area="#deck-stage"):
    """Of each object on the slide shown in `area`, how many dots are another
    colour in the first moment of its change than at rest before it, and in
    the last than at rest after it. `n` of them change, each on a click of
    its own and for four seconds. A dot counts with the eight round it:
    edges are smoothed one way in a drawing and another at rest, and how
    differs from one system to the next."""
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
            const [u,v]=got.map(c=>c.getImageData(...q).data),[,,w,h]=q;
            const by=(x,y,c)=>{let s=0;
              for(let j=y-1;j<y+2;j++) for(let i=x-1;i<x+2;i++)
                s+=u[(j*w+i)*4+c]-v[(j*w+i)*4+c];
              return Math.abs(s/9);};
            let n=0;
            for(let y=1;y<h-1;y++) for(let x=1;x<w-1;x++)
              if(by(x,y,0)+by(x,y,1)+by(x,y,2)>80) n++;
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


def _tile(pg):
    """its steps, by the tile on the Animation tab"""
    _click(pg, 0)
    tile(pg)


def _look(pg):
    """the other tab, where a step is changed"""
    pg.click("#chartpane-tab-look")
    pg.wait_for_timeout(300)


def _kind(pg, name):
    pg.click(f"#chartpane button:has-text('{name}') >> nth=0")
    pg.wait_for_timeout(300)


# --------------------------------------------------------------------------
# by hand


def test_who_the_tile_is_for(open_deck):
    """It is always there. For what has no steps it is greyed, and says what
    to select."""
    pg = open_deck(_deck(_chart(), _sh(x=70, y=60),
                         {"k": "image", "x": 60, "y": 5, "w": 20, "h": 15,
                          "src": "data:image/gif;base64,R0lGODlhAQABAAAAACw="
                          }))
    _tab(pg, "animation")
    b = pg.locator("#anim-steps")
    assert b.inner_text().strip() == "Turn into"
    for pick, on, tip in (
            ((0,), True, "Make this chart turn into something else"),
            ((1,), True, "Make this shape turn into something else"),
            ((2,), False, "Select a chart, equation, shape or text box"),
            ((0, 1), False, "Select one object first")):
        for n, i in enumerate(pick):
            _click(pg, i, shift=n > 0)
        _tab(pg, "animation")
        assert b.is_visible() and b.is_enabled() is on, pick
        assert tip in b.get_attribute("title"), pick


def test_a_step_is_made_and_changed_and_undone(open_deck):
    pg = open_deck(_deck(_chart(), _sh(x=70, y=60)))
    _tile(pg)
    # with none there is what this is, and two ways to begin
    assert "Turn into another chart" in says(pg)
    assert shown(pg, "[data-ck='chs-pick']") == 1
    assert not shown(pg, ".chs-card") and "states" not in _a(pg)
    press(pg, "chs-add1")
    # one that is no different says so, and what to do
    assert _a(pg)["states"] == [{}]
    assert "Still the same as step 1. Change the chart’s type" in says(pg)
    assert cards(pg) == [["1", "arrives", False], ["2", "click", True]]
    press(pg, "chs-look")
    _kind(pg, "Line")
    assert _a(pg)["states"] == [{"ct": "line"}] and _a(pg)["ct"] == "bar"
    assert "Step 2 of 2" in says(pg)
    assert "What you change here is step 2." in says(pg)
    assert _seen(pg)[1] == "line"
    _shot(pg, "chart-steps-look")
    # a title typed is this step's alone
    box = "#chartpane input.cp-text >> nth=0"
    pg.fill(box, "Later")
    pg.press(box, "Enter")
    pg.wait_for_timeout(300)
    assert _a(pg)["states"] == [{"ct": "line", "title": "Later"}]
    assert _a(pg)["title"] == "Sales"
    # the first is the chart as it was; a small picture has that one
    pg.click("#chartpane [data-ck='chb-up']")
    pg.wait_for_timeout(300)
    assert _seen(pg)[:2] == ["Sales", "bars"]
    assert pg.input_value(box) == "Sales"
    assert pg.is_disabled("#chartpane [data-ck='chb-up']")
    small = "document.querySelectorAll('#film-list .an-chartsvg %s').length"
    assert pg.evaluate(small % "rect") and not pg.evaluate(small % "polyline")
    # going on to the next plays it
    pg.click("#chartpane-tab-steps")
    pg.wait_for_timeout(300)
    _shot(pg, "chart-steps-pane")
    press(pg, "chs-1", wait=200)
    assert _seen(pg) == ["Later", "line", True]
    pg.wait_for_timeout(1100)
    assert _seen(pg) == ["Later", "line", False]
    _undo(pg)
    assert _a(pg)["states"] == [{"ct": "line"}]
    _undo(pg)
    assert _a(pg)["states"] == [{}]


def test_each_step_has_its_picture(open_deck):
    """drawn as the slide draws it, and again when the step changes"""
    pg = open_deck(_deck(_chart(states=STEPS)))
    _tile(pg)
    pics = """[...document.querySelectorAll('#chartpane .chs-card .pic')].map(
      p=>{const s=p.querySelector('.an-chartsvg');return !s?null:
        [s.querySelector('text').textContent,
         s.querySelector('polygon')?'area':s.querySelector('polyline')?'line'
          :s.querySelector('path')?'pie':'bars'];})"""
    want = [["Sales", "bars"], ["Sales", "line"], ["As a pie", "pie"],
            ["On its side", "bars"], None]
    pg.wait_for_function(f"JSON.stringify({pics})==={_js(want)}")
    assert cards(pg) == [["1", "arrives", True], ["2", "click", False],
                         ["3", "click", False], ["4", "goes on", False]]
    press(pg, "chs-1", wait=1300)
    _look(pg)
    _kind(pg, "Area")
    pg.click("#chartpane-tab-steps")
    want[1] = ["Sales", "area"]
    pg.wait_for_function(f"JSON.stringify({pics})==={_js(want)}")


def test_how_a_step_comes_and_in_what_order(open_deck):
    pg = open_deck(_deck(_chart(states=STEPS[:2])))
    _tile(pg)
    press(pg, "chs-2", wait=1200)
    # after the one before: straight on, or so many seconds later
    pg.select_option(BOX + "[data-ck='chs-start']", "after")
    pg.wait_for_timeout(200)
    assert _a(pg)["states"][1] == {"ct": "pie", "title": "As a pie", "on": 1}
    for what, key, least in (("Seconds to wait", "after", None),
                             ("Seconds", "dur", 0.1)):
        box = f"{BOX}.kn-num[aria-label='{what}']"
        for v, want in (("99", 10), ("2.5", 2.5), ("", 2.5),
                        ("0", least)):
            pg.fill(box, v)
            pg.press(box, "Enter")
            pg.wait_for_timeout(150)
            assert _a(pg)["states"][1].get(key) == want, (what, v)
    assert _a(pg)["states"][1]["on"] == 1
    # one timing for them all
    press(pg, "chs-all")
    assert [(s.get("on"), s.get("after"), s["dur"])
            for s in _a(pg)["states"]] == [(None, 0.1, 0.1), (1, None, 0.1)]
    _undo(pg)
    pg.select_option(BOX + "[data-ck='chs-start']", "click")
    pg.wait_for_timeout(200)
    assert "on" not in _a(pg)["states"][1]
    # its place changed, it is still itself
    press(pg, "chs-up")
    assert _a(pg)["states"] == [
        {"ct": "pie", "title": "As a pie", "dur": 0.1},
        {"ct": "line", "title": "Sales"}]
    press(pg, "chs-dn")
    assert _a(pg)["states"] == [{"ct": "line"},
                                {"ct": "pie", "title": "As a pie", "dur": 0.1}]
    # another like it, which comes as it does
    press(pg, "chs-dup")
    assert _a(pg)["states"][2] == {"dur": 0.1}
    press(pg, "chs-del")
    press(pg, "chs-1", wait=1200)
    press(pg, "chs-del")
    assert _a(pg)["states"] == [{"ct": "pie", "title": "As a pie",
                                 "dur": 0.1}]
    # the first out: the chart is what the second was
    press(pg, "chs-0")
    press(pg, "chs-del")
    a = _a(pg)
    assert a["ct"] == "pie" and "states" not in a
    # all of it is one Ctrl+Z each
    _undo(pg)
    assert _a(pg)["ct"] == "bar" and len(_a(pg)["states"]) == 1
    # and all of them go at once
    press(pg, "chs-off")
    assert "states" not in _a(pg) and _a(pg)["ct"] == "bar"


def test_play_goes_through_them(open_deck):
    pg = open_deck(_deck(_chart(states=STEPS)))
    _tile(pg)
    play = BOX + "[data-ck='chs-play']"
    assert "2 clicks, 3 seconds" in says(pg)
    pg.click(play)
    seen = []
    for _ in range(26):
        pg.wait_for_timeout(200)
        now = _seen(pg)[0]
        if not seen or seen[-1] != now:
            seen.append(now)
    assert seen == ["Sales", "On its side"]
    assert pg.inner_text(play).strip() == "Play"     # and stops at the end
    # stopped, it stays where it is
    press(pg, "chs-play")
    assert pg.inner_text(play).strip() == "Stop"
    press(pg, "chs-play")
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
    menu_row(pg, "Turn into another chart on a click…")
    # the ways there are, and it can be made by hand
    pg.wait_for_selector("#wpk-dlg .fpk-tile")
    pg.click("#wpk-dlg button:has-text('Make a step by hand')")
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
    press(pg, "chs-1", wait=1500)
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
    press(pg, "chs-2", wait=1500)
    said = pg.evaluate("document.querySelector('#deck-stage .an-chart')"
                       ".textContent")
    assert "End" in said and "Coast" in said and "South" not in said


def test_an_undo_while_the_numbers_are_open(open_deck):
    pg = open_deck(_deck(_chart(states=[{"ct": "line"}])))
    _tile(pg)
    press(pg, "chs-1", wait=1500)
    _look(pg)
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
    pg.click("#chartpane-tab-steps")
    pg.wait_for_timeout(300)
    press(pg, "chs-add")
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
    press(pg, "chs-1", wait=1500)
    _look(pg)
    _click(pg, 1)
    _click(pg, 0, shift=True)
    assert ("2 charts selected. Title, numbers and series are for the last "
            "chart selected. The rest is for all 2 charts." in says(pg))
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
    _click(pg, 0)
    pg.evaluate("window.SemDeckChart.pane(true)")
    pg.wait_for_timeout(300)
    assert "Data labels" in says(pg)
    assert not pg.is_visible("#chartpane-tabs") and "Step" not in says(pg)


# --------------------------------------------------------------------------
# one bar in a colour of its own


def test_one_bar_gets_a_colour(open_deck):
    """by a right click on it, and in the pane"""
    pg = open_deck(_deck(_chart()))
    at = pg.evaluate("""()=>{const r=[...document.querySelectorAll(
      '#deck-stage .an-chart g[data-series=North] rect')][2]
      .getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}""")
    # (the legend has a mark of the series too, after its bars)
    fills = ("[...document.querySelectorAll('#deck-stage .an-chart "
             "g[data-series=North] rect')].slice(0,4)"
             ".map(r=>r.getAttribute('fill'))")
    was = pg.evaluate(fills)
    assert len(set(was)) == 1
    pg.mouse.click(*at, button="right")
    pg.wait_for_timeout(300)
    row = pg.locator("#canvas-menu button:has-text('Colour this bar')")
    assert row.count() == 1
    row.evaluate("b=>b.click()")
    # the colour pop-up the whole app has, for that one
    pg.wait_for_selector(".chart-well", state="attached")
    pg.evaluate("""()=>{const w=document.querySelector('.chart-well');
      w.value='#ff0000';w.dispatchEvent(new Event('input'));
      w.dispatchEvent(new Event('change'));}""")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert _a(pg)["series"][0]["cols"] == {"Q3": "#ff0000"}
    assert "cols" not in _a(pg)["series"][1]
    assert pg.evaluate(fills) == [was[0], was[0], "#ff0000", was[0]]
    # the pane has it, takes it off, and gives another one
    pg.evaluate("window.SemDeckChart.pane(true)")
    _click(pg, 0)
    pg.wait_for_timeout(300)
    assert "Bars in a colour of their own" in says(pg)
    assert "North: Q3" in says(pg)
    pg.click("#chartpane [data-ck='mk-0-Q3']")
    pg.wait_for_timeout(300)
    assert "cols" not in _a(pg)["series"][0]
    pg.select_option("#chartpane [data-ck='mk-add']", label="South: Q2")
    pg.wait_for_timeout(300)
    assert list(_a(pg)["series"][1]["cols"]) == ["Q2"]
    _undo(pg)
    assert "cols" not in _a(pg)["series"][1]


# --------------------------------------------------------------------------
# a way of the gallery, and its code


def test_a_way_is_picked_and_its_steps_are_kept(open_deck):
    pg = open_deck(_deck(_chart()))
    _tile(pg)
    had = ways(pg)
    # those this chart can have, and each is played on this very chart
    assert {"grow", "race", "turn", "wave"} <= set(had)
    assert not {"errors", "smooth", "own"} & set(had)
    pg.wait_for_function("document.querySelectorAll('#wpk-dlg .fpk-tile "
                         ".an-chartsvg').length>3")
    assert pg.evaluate("[...document.querySelectorAll('#wpk-dlg .fpk-tile"
                       "[data-way=light] .an-chartsvg text')].some("
                       "t=>t.textContent==='Sales')")
    _shot(pg, "chart-ways")
    pg.click("#wpk-dlg [data-kind=formula]")
    assert pg.locator("#wpk-dlg .fpk-tile").filter(visible=True).count() == 7
    pg.click("#wpk-dlg [data-kind='']")
    pg.fill("#wpk-dlg .fpk-find", "change type")
    assert pg.locator("#wpk-dlg .fpk-tile").filter(visible=True).count() == 1
    pg.click("#wpk-dlg .fpk-tile[data-way=turn]")
    made(pg)
    a = _a(pg)
    # (a ring has room for one series, and this chart has two)
    assert a["states"] == [{"ct": "line"}, {"ct": "area"}]
    assert a["gen"]["eg"] == "turn" and "steps" in a["gen"]["src"]
    assert "Change type" in says(pg)
    # what it made plays at once, and the show plays it with no code
    pg.wait_for_timeout(300)
    _present(pg)
    pg.evaluate("document.querySelectorAll('iframe').forEach(f=>f.remove())")
    assert _seen(pg) == ["Sales", "bars", False]
    _next(pg, wait=300)
    assert _seen(pg) == ["Sales", "line", True]
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(700)
    # one Ctrl+Z takes it back
    _undo(pg)
    assert "states" not in _a(pg) and "gen" not in _a(pg)


def test_a_slider_of_it_makes_its_steps_anew(open_deck):
    pg = open_deck(_deck(_chart(series=[{"name": "North", "ys": NORTH}])))
    _tile(pg)
    take(pg, "whatif")
    one = _a(pg)["states"]
    # the largest is the one, and it goes up by half and comes back
    assert one[0]["series"][0]["ys"] == [12, 18, 37.5, 21]
    knob(pg, "which").fill("1")
    pg.wait_for_function("(SemApp.deckPres().slides[0].annots[0].states[0]"
                         ".series||[{}])[0].ys[0]===18")
    assert _a(pg)["states"][0]["series"][0]["ys"] == [18, 18, 25, 21]
    assert _a(pg)["gen"]["eg"] == "whatif"
    pg.wait_for_timeout(300)
    _undo(pg)
    assert _a(pg)["states"] == one
    # another way takes its place
    take(pg, "light")
    assert _a(pg)["gen"]["eg"] == "light"
    assert "What if" not in says(pg) and "Highlight each" in says(pg)


def test_code_of_your_own_and_a_slip_in_it(open_deck):
    pg = open_deck(_deck(_chart()))
    _tile(pg)
    take(pg, "grow")
    a = _a(pg)
    assert a["states"][0]["first"] == 1
    assert [s.get("on") for s in a["states"]][:4] == [None, None, 1, 1]
    assert a["cats"] == QUARTERS and a["series"][0]["ys"] == NORTH
    code(pg)
    said = type_code(pg, "function steps(chart) {\n  console.log(chart.type);"
                     "\n  return [chart, [{ title: 'A' }, { title: 'B', "
                     "colors: { North: 'tomato' } }]];\n}")
    a = _a(pg)
    assert "bar" in said
    assert a["states"][0] == {"title": "A"} and a["states"][1]["on"] == 1
    assert a["states"][1]["series"][0]["color"] == "#ff6347"
    was = a["states"]
    # it is still the way it was picked as, whose code can be put back
    assert a["gen"]["eg"] == "grow" and "One by one" in says(pg)
    assert shown(pg, "button:has-text('Put the code back')") == 1
    # a slip is said, and what was there stays
    said = type_code(pg, "function steps(chart) {\n"
                     "  return [chart, { type: 'lin' }];\n}")
    assert 'Chart 2: there is no chart type "lin"' in said
    assert _a(pg)["states"] == was
    said = type_code(pg, "function steps(chart) {\n"
                     "  return [chart, nothing];\n}")
    assert "nothing is not defined" in said
    assert _a(pg)["states"] == was
    # the code changed since: it is said, where the steps are
    assert "have changed since these steps were made" in says(pg)
    # and in the Check panel, for a talk that would show the old ones
    pg.evaluate("document.getElementById('mi-review').click()")
    assert "The steps of this chart are out of date" in pg.inner_text(
        "#rv-lints")
    pg.click("#rv-close")
    pg.click(BOX + "button:has-text('Put the code back')")
    made(pg)
    assert len(_a(pg)["states"]) == 4 and "grow" == _a(pg)["gen"]["eg"]
    assert "have changed since" not in says(pg)


def test_steps_changed_by_hand_say_so(open_deck):
    """a slider would take what was changed, so that is said beside it"""
    pg = open_deck(_deck(_chart()))
    _tile(pg)
    take(pg, "turn")
    assert "Changed by hand" not in says(pg)
    press(pg, "chs-1", wait=1400)
    _look(pg)
    box = "#chartpane input.cp-text >> nth=0"
    pg.fill(box, "Mine")
    pg.press(box, "Enter")
    pg.wait_for_timeout(300)
    pg.click("#chartpane-tab-steps")
    pg.wait_for_function(
        "q=>[...document.querySelectorAll(q)].some(p=>!p.hidden&&"
        "p.textContent.includes('Changed by hand'))",
        arg=BOX + ".scr-note")
    assert _a(pg)["states"][0]["title"] == "Mine"


def test_steps_made_by_hand_are_written_out(open_deck):
    """in the language that is picked, and again in the other one"""
    pg = open_deck(_deck(_chart(states=STEPS)))
    _tile(pg)
    press(pg, "chs-code")
    src = pg.input_value(BOX + ".scr-ta")
    assert "function steps(chart)" in src and '"As a pie"' in src
    assert _a(pg)["states"] == STEPS
    assert "Changed by hand" not in says(pg)
    pg.click(BOX + ".cdm-lang button:has-text('Python')")
    pg.wait_for_timeout(300)
    src = pg.input_value(BOX + ".scr-ta")
    assert "def steps(chart):" in src and '"As a pie"' in src
    assert _a(pg)["states"] == STEPS
    pg.click(BOX + ".cdm-lang button:has-text('JavaScript')")
    pg.wait_for_timeout(300)
    pg.press(BOX + ".scr-ta", "Shift+Enter")
    assert "went wrong" not in done(pg).lower()
    assert _a(pg)["states"] == STEPS


def test_numbers_changed_while_the_code_runs_are_told(open_deck):
    """the steps are of the numbers it was given, and say so"""
    pg = open_deck(_deck(_chart()))
    _tile(pg)
    take(pg, "turn")
    assert "have changed since" not in says(pg)
    code(pg)
    type_code(pg, "async function steps(chart) {\n"
              "  await new Promise(go => setTimeout(go, 900));\n"
              "  return [chart, { title: 'Later' }];\n}", wait=False)
    pg.wait_for_timeout(250)
    pg.evaluate("SemApp.deckPres().slides[0].annots[0].series[0].ys[0]=77")
    done(pg)
    a = _a(pg)
    assert a["series"][0]["ys"][0] == 77
    assert a["states"][0]["first"] == 1
    assert a["states"][0]["series"][0]["ys"][0] == NORTH[0]
    assert a["states"][1:] == [{"title": "Later"}]
    assert "have changed since" in says(pg)
    # one press makes them of what is there now
    press(pg, "chs-anew")
    done(pg)
    assert _a(pg)["states"] == [{"title": "Later"}]
    assert "have changed since" not in says(pg)
    # code that makes no steps has none to speak for
    type_code(pg, "function steps(chart) {\n  return [chart];\n}")
    assert "gen" in _a(pg) and "states" not in _a(pg)
    assert "have changed since" not in says(pg)


def test_the_chart_it_arrives_as_is_what_is_seen_of_it(open_deck):
    """by a small picture of the slide, a board, and a show with no clicks:
    not the numbers the code was given"""
    pg = open_deck(_deck(_chart()))
    _tile(pg)
    take(pg, "wave")
    press(pg, "chs-play")                        # what it made is playing
    small = pg.evaluate("[...document.querySelectorAll('#film-list "
                        ".an-chartsvg text')].map(t=>t.textContent)")
    assert any("sin" in t for t in small) and "Sales" not in small, small
    # the chart's own numbers are the picture that is not shown
    assert cards(pg)[0][0] == "Numbers"
    code(pg)
    # one chart is nothing to click for, and is still the one that is shown
    said = type_code(pg, "function steps(chart) {\n"
                     "  return { type: 'line' };\n}")
    assert "nothing to click for" in said
    assert _a(pg)["states"] == [{"first": 1, "ct": "line"}]
    assert _seen(pg) == ["Sales", "line", False]
    assert not shown(pg, "[data-ck='chs-play']")
    _present(pg)
    assert _seen(pg) == ["Sales", "line", False]


def test_one_chart_has_two_kinds_of_code(open_deck):
    """how it moves, and what it turns into"""
    pg = open_deck(_deck(_chart()))
    _tile(pg)
    take(pg, "turn")
    pg.evaluate("document.getElementById('anim-code').click()")
    pg.wait_for_timeout(300)
    pg.click("#cdmpane .mv-tile[data-eg=bounce]")
    pg.wait_for_function("(SemApp.deckPres().slides[0].annots[0].paths||[])"
                         ".some(p=>p.pts.length>2)")
    a = _a(pg)
    assert a["paths"][0]["eg"] == "bounce" and len(a["states"]) == 2
    pg.evaluate("document.getElementById('anim-steps').click()")
    pg.wait_for_selector(BOX)
    code(pg)
    assert "steps(chart)" in pg.input_value(BOX + ".scr-ta")
    # a way is there in the other language too, and not run yet
    pg.click(BOX + ".cdm-lang button:has-text('Python')")
    pg.wait_for_timeout(300)
    assert "def steps(chart):" in pg.input_value(BOX + ".scr-ta")
    assert _a(pg)["gen"]["lang"] == "python" and _a(pg)["states"] == a["states"]


SLOW = ("async function steps(chart) {\n"
        "  await new Promise(go => setTimeout(go, 1500));\n"
        "  return [chart, { title: 'Later' }, { title: 'Last' }];\n}")


def test_a_run_that_ends_while_numbers_are_typed(open_deck):
    pg = open_deck(_deck(_chart()))
    _tile(pg)
    take(pg, "turn")
    code(pg)
    type_code(pg, SLOW, wait=False)
    # the chart's own are let be, and go in when they are applied. (The
    # steps just picked may still be playing: the chart itself is put back)
    press(pg, "chs-0")
    _grid(pg)
    _put(pg, "25", "40")
    done(pg)
    want = [{"title": "Later"}, {"title": "Last"}]
    assert _a(pg)["states"] == want and _a(pg)["series"][0]["ys"] == NORTH
    pg.wait_for_timeout(900)              # nothing plays over them
    _apply(pg)
    a = _a(pg)
    assert a["series"][0]["ys"] == [12, 18, 40, 21] and a["states"] == want
    # those of a step are of one the code makes again
    press(pg, "chs-1", wait=1500)
    pg.press(BOX + ".scr-ta", "Shift+Enter")
    _grid(pg)
    _put(pg, "40", "7")
    done(pg)
    assert not pg.locator("#chart-data").count()
    assert _a(pg)["states"] == want


def test_the_numbers_of_another_chart_hold_nothing_back(open_deck):
    pg = open_deck(_deck(_chart(), _chart(x=54, w=40)))
    _tile(pg)
    take(pg, "turn")
    code(pg)
    type_code(pg, SLOW, wait=False)
    pg.evaluate("window.SemDeckChart.dataDlg(1)")
    pg.wait_for_function("document.querySelector('#deck-stage .an-chart')"
                         ".textContent.includes('Last')")
    assert pg.locator("#chart-data").count() == 1


def test_f5_from_the_code_starts_the_show(open_deck):
    pg = open_deck(_deck(_chart()))
    _tile(pg)
    take(pg, "turn")
    code(pg)
    pg.focus(BOX + ".scr-ta")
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
    press(pg, "chs-1")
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
    assert "2 clicks are left for the steps of its chart" in said, said
