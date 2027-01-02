"""The panels beside a slide and the tabs that bring them up (05b-docks.js),
used the way a person uses them, in a real Chromium.

Each side shows one panel at a time, with its tabs on the panel's inner
edge. The thumbnails run down to the window's foot, and the open files' bar
starts beside them. The tab of the open panel, or its collapse button, puts
the side away and leaves the tabs. A tab dragged across takes its panel to
the other side. Auto-hide keeps a side away until its tab is pointed at.
Thumbnails and the open files, and nothing else, can go along the bottom.
File control's files come up over its button on that bar. The arrow keys stop
at the last slide of the file.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import (
    ROOT,
    center,
    click,
    files_pop,
    import_library,
    launch,
    library_file,
    open_from_file_control,
    open_page,
    ribbon_click,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PROJECT = {"name": "Term 1", "kind": "binder", "slides": [],
           "members": [{"deck": "Week 1 lecture"}, {"deck": "Week 2 lecture"},
                       {"deck": "Week 3 lecture"}],
           "at": "Week 1 lecture"}

# a notes page in no project
NOTES = {"name": "Field log", "kind": "notes",
         "slides": [{"layout": "blank", "annots": []}],
         "cards": [{"id": "n1", "title": "First site", "made": 1, "at": 1,
                    "text": "Cold and windy"}]}


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[PROJECT])
    yield url, lib
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    url, lib = site
    with sync.sync_playwright() as pw:
        browser = launch(pw)
        if browser is None:
            pytest.skip("Chromium unavailable")
        ctx, pg, errors = open_page(browser, url)
        import_library(pg, lib)
        _choose(pg, "Course overview")
        yield pg
        assert not errors, errors
        browser.close()


def _choose(pg, name):
    pg.evaluate("n => SemApp.deckChoose(n)", name)
    time.sleep(1.0)


STATE = """()=>{
  const on=e=>!!e&&e.getClientRects().length>0
    &&getComputedStyle(e).visibility!=='hidden';
  const box=e=>{const b=e.getBoundingClientRect();return {l:Math.round(b.left),
    t:Math.round(b.top),r:Math.round(b.right),b:Math.round(b.bottom)};};
  const rail=id=>[...document.querySelectorAll('#'+id+' .pane-tab')]
    .filter(on).map(t=>t.dataset.pane);
  const panels={};
  for(const id of ['filespane','jnpane','openpane','selpane','notespane',
      'animpane','linkpane']){
    const e=document.getElementById(id);
    if(on(e)) panels[id]=box(e);
  }
  const film=document.getElementById('deck-create');
  if(on(film)) panels.film=box(film);
  const slide=document.querySelector('#deck-stage .slide-page')
    ||document.querySelector('#deck-stage .annot-layer');
  return {left:rail('pane-tabs-left'),right:rail('pane-tabs'),
    bottom:rail('pane-tabs-bottom'),panels:panels,
    lit:[...document.querySelectorAll('.pane-tab[aria-pressed=true]')]
      .filter(on).map(t=>t.dataset.pane),
    slide:box(slide),
    bar:on(document.getElementById('deck-sheets'))
      ?box(document.getElementById('deck-sheets')):null};}"""


def _state(pg):
    return pg.evaluate(STATE)


def _tab(pg, pane):
    click(pg, f'.pane-tab[data-pane="{pane}"]')
    time.sleep(0.3)


def _arrange(pg, key):
    """a choice made in View > Arrange panels, and the window shut"""
    click(pg, "#rbn-tab-view")
    ribbon_click(pg, "#vw-arrange")
    time.sleep(0.3)
    click(pg, f'.dock-arr input[data-k="{key}"]')
    time.sleep(0.3)
    pg.keyboard.press("Escape")
    time.sleep(0.4)


def test_a_side_shows_one_panel_at_a_time(page):
    s = _state(page)
    assert s["left"] == ["film", "filespane", "jnpane"]
    assert s["right"] == ["fmtpane", "selpane", "notespane", "animpane",
                          "linkpane"]
    assert set(s["panels"]) == {"film"} and s["lit"] == ["film"]
    # the tabs stand between the panel and the slide
    rail = page.evaluate("Math.round(document.getElementById('pane-tabs-left')"
                         ".getBoundingClientRect().left)")
    assert abs(rail - s["panels"]["film"]["r"]) <= 1
    _tab(page, "filespane")
    s = _state(page)
    assert set(s["panels"]) == {"filespane"} and s["lit"] == ["filespane"]
    assert s["panels"]["filespane"]["r"] <= s["slide"]["l"], s
    _tab(page, "jnpane")
    assert set(_state(page)["panels"]) == {"jnpane"}
    _tab(page, "film")
    # the other side is its own
    _tab(page, "selpane")
    s = _state(page)
    assert set(s["panels"]) == {"film", "selpane"}
    assert s["panels"]["selpane"]["l"] >= s["slide"]["r"], s
    _tab(page, "notespane")
    assert set(_state(page)["panels"]) == {"film", "notespane"}


def test_the_open_files_start_beside_the_thumbnails(page):
    """The bar under the slide takes no height from the thumbnails, and
    changing to another panel of that side moves neither it nor the
    slide."""
    foot = page.evaluate("innerHeight")
    was = _state(page)
    film, bar = was["panels"]["film"], was["bar"]
    assert film["b"] == foot and bar["b"] == foot, was
    assert bar["l"] == film["r"], was
    for pane in ("filespane", "jnpane"):
        _tab(page, pane)
        s = _state(page)
        assert s["panels"][pane]["b"] == foot, s
        assert (s["bar"], s["slide"]) == (bar, was["slide"]), (pane, s, was)
    # a panel of the other side ends above the bar, which runs on under it
    _tab(page, "selpane")
    s = _state(page)
    lay = s["panels"]["selpane"]
    assert abs(lay["b"] - bar["t"]) <= 1 and s["bar"] == bar, s
    assert bar["r"] >= lay["r"], s
    # with that side put away, the bar has the window's whole width
    _tab(page, "jnpane")
    assert _state(page)["bar"]["l"] <= 1


def test_the_bar_ends_at_a_panel_beside_the_thumbnails_right(page):
    """The thumbnails on the right with the tools down the right as well: a
    panel in the thumbnails' place ends at the tools, and the bar at the
    panel."""
    click(page, "#rbn-tab-view")
    page.evaluate("document.getElementById('vw-side').click()")
    time.sleep(0.6)
    page.evaluate("document.getElementById('vw-arrange').click()")
    time.sleep(0.3)
    click(page, '.dock-arr input[data-k="film:right"]')
    page.keyboard.press("Escape")
    time.sleep(0.6)
    tools = page.evaluate("Math.round(document.getElementById('edit-tools')"
                          ".getBoundingClientRect().left)")
    for pane in ("film", "selpane"):
        s = _state(page)
        if pane not in s["panels"]:
            _tab(page, pane)
            s = _state(page)
        p = s["panels"][pane]
        assert abs(p["r"] - tools) <= 1, (pane, tools, s)
        assert p["b"] == page.evaluate("innerHeight"), (pane, s)
        assert abs(s["bar"]["r"] - p["l"]) <= 1, (pane, s)
        assert s["slide"]["r"] <= p["l"], (pane, s)


def test_add_slide_and_add_section_share_a_line(page):
    """Side by side under the thumbnails, each against its own arrow. Add
    section's arrow has the settings of the section the slide is in, so it
    is there once the slide is in one."""
    where = """()=>Object.fromEntries(['film-add','film-add-caret','film-sec',
      'film-sec-caret'].map(i=>[i,document.getElementById(i)])
      .filter(p=>p[1].getClientRects().length).map(p=>{
        const b=p[1].getBoundingClientRect();
        return [p[0],[b.left,b.right,b.top].map(Math.round)];}))"""
    _choose(page, "Week 1 lecture")   # (it has no sections)
    out = page.evaluate(where)
    assert set(out) == {"film-add", "film-add-caret", "film-sec"}, out
    click(page, "#film-sec")
    time.sleep(0.4)
    page.keyboard.type("Methods")
    page.keyboard.press("Enter")
    time.sleep(0.8)
    at = page.evaluate(where)
    assert len(at) == 4 and len({b[2] for b in at.values()}) == 1, at
    add, add_v, sec, sec_v = at.values()
    assert abs(add[1] - add_v[0]) <= 1 and abs(sec[1] - sec_v[0]) <= 1, at
    assert add_v[1] < sec[0], at
    click(page, "#film-sec-caret")
    time.sleep(0.4)
    rows = page.evaluate("[...document.querySelectorAll('#film-menu .vw-opt')]"
                         ".map(e=>e.textContent.trim())")
    assert rows[:2] == ["Rename", "Collapse"] and len(rows) == 4, rows
    page.keyboard.press("Escape")


def test_what_can_be_done_to_several_slides_is_on_one_line(page):
    page.keyboard.down("Control")
    for i in (0, 1):
        click(page, "#film-list .film-row", i)
    page.keyboard.up("Control")
    time.sleep(0.3)
    got = page.evaluate("""()=>[...document.querySelectorAll(
      '#film-pickbar>*')].map(e=>{const b=e.getBoundingClientRect();
      return [e.textContent.trim(),Math.round((b.top+b.bottom)/2)];})""")
    assert [g[0] for g in got] == ["2 slides", "Clear", "Duplicate",
                                   "Delete"], got
    assert max(g[1] for g in got) - min(g[1] for g in got) <= 1, got
    page.keyboard.press("Escape")


def test_a_narrow_bar_keeps_the_open_files_tab_whole(page):
    """As the window narrows the bar gives up its own Auto-hide and then
    the zoom's steps before the tab of the file on screen is cut."""
    _choose(page, "Term 1")
    open_from_file_control(page)
    say = """()=>{const on=e=>!!e&&e.getClientRects().length>0,
      q=s=>document.querySelector('#deck-sheets '+s),
      t=q('.sht-tab.on').getBoundingClientRect(),
      h=q('.sht-tabs').getBoundingClientRect();
      return {auto:on(q('[data-dock-auto]')),steps:on(q('#zoom-in')),
        w:Math.round(t.width),whole:t.left>=h.left-1&&t.right<=h.right+1,
        past:Math.round(q('[data-dock-shut]').getBoundingClientRect().right
          -innerWidth)};}"""
    size = page.viewport_size
    wide = page.evaluate(say)
    assert wide["auto"] and wide["steps"] and wide["whole"], wide
    got = {}
    for w in (1000, 800):
        page.set_viewport_size({"width": w, "height": size["height"]})
        time.sleep(0.8)
        got[w] = page.evaluate(say)
        assert got[w]["whole"] and got[w]["w"] >= wide["w"] - 24, (w, got)
        assert got[w]["past"] <= 0, (w, got)
    assert not got[1000]["auto"] and got[1000]["steps"], got
    page.set_viewport_size(size)


def test_home_keeps_its_groups_through_a_reload(page):
    """Layers and Speaker notes have a tab each at the side, so Home has no
    tile for them, before a reload and after one."""
    tiles = """()=>['hm-layers','hm-notes'].filter(i=>
      document.getElementById(i).getClientRects().length)"""
    click(page, "#rbn-tab-home")
    assert page.evaluate(tiles) == []
    page.reload()
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("SemApp.deckState&&(SemApp.deckState()||{}).name",
                           timeout=60000)
    time.sleep(1.2)
    click(page, "#rbn-tab-home")
    assert "selpane" in _state(page)["right"]
    assert page.evaluate(tiles) == []


def test_a_press_that_moves_the_page_brings_up_no_tip(page):
    """What comes under a mouse that has not moved since its press was not
    pointed at, so nothing is said about it until the mouse moves."""
    tip = """()=>{const t=document.querySelector('.apptip');
      return t&&getComputedStyle(t).display!=='none'?t.textContent:'';}"""
    page.evaluate("""()=>{const one=document.createElement('button'),
        two=document.createElement('button');
      one.id='tp-one';one.textContent='Press';two.id='tp-two';
      two.textContent='Other';two.title='Words about the other';
      [one,two].forEach(b=>b.style.cssText='position:fixed;left:600px;'
        +'top:300px;width:120px;height:60px;z-index:99999');
      two.hidden=true;two.style.display='none';
      one.addEventListener('click',()=>{one.remove();two.hidden=false;
        two.style.display='';});
      document.body.append(one,two);}""")
    page.mouse.move(640, 320)
    time.sleep(0.2)
    page.mouse.down()
    page.mouse.up()
    time.sleep(1.1)
    assert page.evaluate(tip) == ""
    page.mouse.move(500, 200, steps=2)
    page.mouse.move(650, 325, steps=3)
    time.sleep(0.9)
    assert page.evaluate(tip) == "Words about the other"
    page.evaluate("document.getElementById('tp-two').remove()")


def test_a_side_collapses_to_its_tabs(page):
    before = _state(page)
    _tab(page, "film")              # the open panel's own tab
    shut = _state(page)
    assert shut["panels"] == {} and shut["lit"] == []
    assert shut["left"] == before["left"]
    # the slide is in the middle of the wider room
    assert shut["slide"]["l"] < before["slide"]["l"] - 60, (shut, before)
    _tab(page, "filespane")
    click(page, "#filespane-close")     # the button in the panel's head
    time.sleep(0.3)
    assert _state(page)["panels"] == {}
    # which stays through a reload
    page.reload()
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("SemApp.deckState&&(SemApp.deckState()||{}).name",
                           timeout=60000)
    time.sleep(1.2)
    s = _state(page)
    assert s["panels"] == {} and s["left"] == before["left"]


def test_a_panel_is_drawn_when_its_tab_brings_it_up(page):
    for pane in ("selpane", "animpane", "linkpane", "notespane"):
        _tab(page, pane)
        words = page.evaluate("""id=>{const p=document.getElementById(id);
          return [...p.children].filter(c=>!c.classList.contains('selpane-h'))
            .map(c=>c.innerText).join(' ').trim();}""", pane)
        assert len(words) > 8, (pane, words)


def test_a_tab_dragged_across_takes_its_panel_along(page):
    _tab(page, "selpane")
    a = center(page, '.pane-tab[data-pane="selpane"]')
    rail = page.evaluate("""()=>{const r=document.getElementById(
      'pane-tabs-left').getBoundingClientRect();
      return [r.left+r.width/2,r.bottom-12];}""")
    page.mouse.move(a[0], a[1], steps=3)
    page.mouse.down()
    page.mouse.move(a[0] - 60, a[1], steps=6)
    page.mouse.move(rail[0], rail[1], steps=12)
    time.sleep(0.2)
    page.mouse.up()
    time.sleep(0.6)
    s = _state(page)
    assert "selpane" in s["left"] and "selpane" not in s["right"], s
    assert set(s["panels"]) == {"selpane"}, s
    assert s["panels"]["selpane"]["r"] <= s["slide"]["l"], s
    # and its menu takes it back
    click(page, '.pane-tab[data-pane="selpane"]', button="right")
    click(page, "#dock-menu .vw-opt", 0, "right")
    time.sleep(0.5)
    s = _state(page)
    assert "selpane" in s["right"] and "selpane" not in s["left"], s


def test_auto_hide_brings_a_side_out_at_its_tab(page):
    click(page, '#deck-create [data-dock-auto="film"]')
    page.mouse.move(700, 420, steps=6)
    time.sleep(1.0)
    away = _state(page)
    assert "film" not in away["lit"], away
    left = page.evaluate("Math.round(document.getElementById('deck-create')"
                         ".getBoundingClientRect().right)")
    assert left <= 2                                # out of the window
    t = center(page, '.pane-tab[data-pane="filespane"]')
    page.mouse.move(t[0], t[1], steps=6)
    time.sleep(0.8)
    out = _state(page)
    assert "filespane" in out["panels"], out
    # it comes out over the slide, which stays where it is
    assert out["slide"] == away["slide"], (out, away)
    page.mouse.move(760, 420, steps=6)
    time.sleep(1.2)
    assert "filespane" not in _state(page)["panels"]


def test_only_thumbnails_and_open_files_go_along_the_bottom(page):
    click(page, "#rbn-tab-view")
    ribbon_click(page, "#vw-arrange")
    time.sleep(0.3)
    foot = page.evaluate("""()=>[...document.querySelectorAll(
      '.dock-arr input[data-k$=":bottom"]')].map(i=>i.dataset.k)""")
    assert sorted(foot) == ["auto:bottom", "film:bottom", "openpane:bottom"]
    page.keyboard.press("Escape")
    _arrange(page, "film:bottom")
    s = _state(page)
    film, bar = s["panels"]["film"], s["bar"]
    assert film["r"] - film["l"] > 1200 and film["t"] >= s["slide"]["b"], s
    assert film["b"] <= bar["t"] + 1, s
    # the row of thumbnails runs across
    tops = page.evaluate("""()=>new Set([...document.querySelectorAll(
      '#film-list .film-row')].map(e=>Math.round(
        e.getBoundingClientRect().top))).size""")
    assert tops == 1
    # the open files, down the side: the bar's own list, in a panel
    _arrange(page, "openpane:left")
    s = _state(page)
    assert "openpane" in s["left"], s
    assert s["bar"]["r"] <= s["panels"]["openpane"]["r"], s
    assert s["bar"]["b"] - s["bar"]["t"] > 200, s
    # and everything back
    click(page, "#rbn-tab-view")
    ribbon_click(page, "#vw-arrange")
    time.sleep(0.3)
    click(page, ".dock-arr .dock-back")
    page.keyboard.press("Escape")
    time.sleep(0.6)
    s = _state(page)
    assert s["left"] == ["film", "filespane", "jnpane"], s
    assert s["bar"]["t"] >= s["slide"]["b"], s


def test_a_tab_put_away_comes_back_from_arrange_panels(page):
    page.evaluate("""()=>document.querySelector(
      '[data-tab-off="linkpane"]').click()""")
    time.sleep(0.4)
    assert "linkpane" not in _state(page)["right"]
    _arrange(page, "linkpane:right")
    assert "linkpane" in _state(page)["right"]


def test_the_projects_files_come_up_over_file_control(page):
    _choose(page, "Term 1")
    open_from_file_control(page)
    b = center(page, "#sht-contents")
    page.mouse.move(b[0], b[1], steps=5)
    time.sleep(0.8)
    got = page.evaluate("""()=>{const p=document.getElementById('filespane'),
      r=p.getBoundingClientRect(),
      b=document.getElementById('sht-contents').getBoundingClientRect();
      return {shown:!p.hidden,gap:Math.round(b.top-r.bottom),
        side:Math.round(r.left-b.left),
        rows:p.querySelectorAll('#pjt-list .pjt-row').length};}""")
    assert got["shown"] and got["rows"] >= 3, got
    assert -2 <= got["gap"] <= 2 and abs(got["side"]) <= 8, got
    # from the button onto the list, which stays; off both, it goes
    page.mouse.move(b[0] + 20, b[1] - 60, steps=5)
    time.sleep(0.6)
    assert not page.evaluate("document.getElementById('filespane').hidden")
    page.mouse.move(900, 300, steps=8)
    time.sleep(0.8)
    assert page.evaluate("document.getElementById('filespane').hidden")


def test_the_list_comes_up_over_a_project_page_too(page):
    """All images has no panels at its sides, so the button is the way to
    the list, whether or not the list is open beside the file under it."""
    _choose(page, "Term 1")
    open_from_file_control(page)
    _tab(page, "filespane")
    was = _state(page)
    assert "filespane" in was["panels"]
    page.evaluate("SemApp.projTabShow('g:images')")
    time.sleep(0.6)
    assert "filespane" not in _state(page)["panels"]
    files_pop(page)
    assert "filespane" in _state(page)["panels"]
    page.mouse.move(900, 300, steps=8)
    time.sleep(0.8)
    assert "filespane" not in _state(page)["panels"]
    # back in the file, the panel and the slide are where they were
    click(page, "#sht-tabs .sht-tab", 0)
    time.sleep(0.8)
    now = _state(page)
    assert now["panels"]["filespane"] == was["panels"]["filespane"]
    assert now["slide"] == was["slide"]


def test_the_arrow_keys_stop_at_the_files_last_slide(page):
    _choose(page, "Term 1")
    name = open_from_file_control(page)
    click(page, "#film-list .film-row", 0)
    n = page.evaluate("SemApp.deckPres().slides.length")
    for key in ("ArrowDown", "ArrowRight", "PageDown"):
        for _ in range(n + 2):
            page.keyboard.press(key)
            time.sleep(0.12)
        assert page.evaluate("SemApp.deckState().name") == name, key
        assert page.evaluate("document.getElementById('where-t').textContent") \
            .startswith(f"Slide {n} of {n}"), key


def test_a_presentation_of_a_project_lists_itself_alone(page):
    """The project's files are File control's: the Thumbnails menu of a file
    in a project offers ways to see its own slides, and no list of the
    files beside it."""
    said = "()=>[...document.querySelectorAll('#film-view-menu .dc-mi')]" \
        ".filter(e=>e.getClientRects().length).map(e=>e.textContent.trim())"
    click(page, "#film-view-btn")
    time.sleep(0.3)
    alone = page.evaluate(said)
    assert "Contents" in alone, alone
    page.keyboard.press("Escape")
    _choose(page, "Term 1")
    open_from_file_control(page)
    click(page, "#film-view-btn")
    time.sleep(0.3)
    inside = page.evaluate(said)
    assert inside and not {"Contents", "All files"} & set(inside), inside
    page.keyboard.press("Escape")


def test_the_quick_note_panel_lists_the_notes_there_are(page):
    """From notes, in a project with no notes page: a note taken there goes
    to a new one, and until there is one the panel lists the notes of the
    other pages, under the name of each, to put on the slide."""
    page.evaluate("t => window.SemDeckImport(t, true)",
                  json.dumps({"junoview": 1, "presentations": [NOTES]}))
    _choose(page, "Term 1")
    open_from_file_control(page)
    click(page, "#rbn-tab-images")
    ribbon_click(page, "#et-notes")
    time.sleep(0.8)
    shows = """()=>({to:document.querySelector('#jnpane .jn-where select')
        .selectedOptions[0].textContent,
      heads:[...document.querySelectorAll('#jnpane .jn-sec-t')]
        .map(e=>e.textContent),
      cards:[...document.querySelectorAll('#jnpane .jn-card')]
        .filter(e=>e.offsetHeight).map(e=>e.innerText)})"""
    got = page.evaluate(shows)
    assert got["to"] == "A new notes page", got
    assert got["heads"] == ["Field log"], got
    assert len(got["cards"]) == 1 and "First site" in got["cards"][0], got
    click(page, "#jnpane .jn-use button")
    time.sleep(0.8)
    assert "Cold and windy" in page.evaluate(
        "document.querySelector('#deck-stage .annot-layer').textContent")
    # and the ribbon stays where From notes is
    assert page.evaluate("document.querySelector("
                         "'.rbn-tab[aria-selected=true]').id"
                         ) == "rbn-tab-images"
    # a note of the project's own: its page, and only that one
    click(page, "#jnpane .jn-add-note")
    time.sleep(0.4)
    page.keyboard.type("Ask about week 3")
    page.keyboard.press("Escape")
    time.sleep(1.0)
    got = page.evaluate(shows)
    assert got["to"] != "A new notes page" and got["heads"] == [], got
    assert len(got["cards"]) == 1 and "week 3" in got["cards"][0], got
