# ruff: noqa: F811
"""Every colour well opens the one picker.

The browser's colour window is not used in Text style and Box style. A
click on any <input type=color> opens #color-pop, each well still changes
what it changed, live where it was live, and a click off closes the
picker and touches nothing.

The browser's window cannot be seen from a page, so a well counts as
refused when the click on it arrives with ``defaultPrevented`` set: a
cancelled click is what keeps the browser from opening it.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_colour_menu_in_a_browser import STUB, _pick, _shown
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (
    SQUARE,
    _blank,
    _click,
)
from test_presentation_tools_in_a_browser import (
    _add_text,
    _bar,
    _canvas,
    _cvq,
    _items,
    app,  # noqa: F401
)
from test_the_editor_loads_on_first_use_in_a_browser import _project

RED = "#ff0000"
BLUE = "#0000ff"
TALK = {"name": "talk", "sections": {"sa": {"name": "Methods"}}, "slides": [
    {"layout": "blank", "sid": "s0", "sec": "sa", "annots": [
        {"k": "image", "x": 70, "y": 70, "w": 12, "h": 20, "src": SQUARE},
        {"k": "text", "x": 5, "y": 5, "w": 40, "size": 3, "text": "Words",
         "style": "body"},
        {"k": "table", "x": 5, "y": 25, "w": 40,
         "thead": 1, "rows": [["Value", "Name"], ["1", "alpha"],
                              ["2", "beta"]],
         "rules": [{"kind": "above", "at": 1, "color": "@accent"}, None]},
        {"k": "chart", "x": 52, "y": 10, "w": 44, "h": 50, "ct": "bar",
         "cats": ["a", "b"], "series": [{"name": "S1", "ys": [1, 3]},
                                        {"name": "S2", "ys": [2, 1]}]},
        {"k": "text", "x": 5, "y": 70, "w": 40, "size": 3,
         "text": "One\nTwo", "anim": {"in": "fade", "hl": 1}}]},
    {"layout": "blank", "sid": "s1", "sec": "sa", "annots": [
        {"k": "text", "x": 5, "y": 5, "w": 40, "text": "More"}]}]}
TEXT, TABLE, CHART, LIT = 1, 2, 3, 4


@pytest.fixture
def pg(browser, tmp_path):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([json.loads(json.dumps(TALK))]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    page = ctx.new_page()
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}",
              wait_until="load")
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    page.evaluate("SemApp.deckChoose('talk')")
    page.wait_for_selector(".annot-layer .an-image")
    page.wait_for_timeout(600)
    yield page
    ctx.close()
    srv.shutdown()
    srv.server_close()
    assert not errs


def _deck(pg):
    data = pg.evaluate("SemDeckParse(SemDeckFileHtml())")
    ps = data if isinstance(data, list) else data.get("presentations", [data])
    return [p for p in ps if p.get("name") == "talk"][0]


def _centre(pg, sel):
    return pg.evaluate(
        "(s=>{const e=[...document.querySelectorAll(s)].filter(n=>"
        "n.getClientRects().length)[0];if(!e)return null;"
        "e.scrollIntoView({block:'nearest'});"
        "const r=e.getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", sel)


def _well(pg, sel):
    """A real click on the well: the picker is up, the browser's window is
    not, and the picker is the top thing on the page."""
    pg.evaluate(
        "(s=>{const e=[...document.querySelectorAll(s)].filter(n=>"
        "n.getClientRects().length)[0];window.__refused=null;"
        "e.addEventListener('click',v=>{window.__refused=v.defaultPrevented;},"
        "{once:true});})", sel)
    xy = _centre(pg, sel)
    assert xy, sel
    pg.mouse.click(*xy)
    pg.wait_for_timeout(120)
    assert pg.evaluate("window.__refused") is True
    assert _up(pg)
    assert pg.evaluate(
        "(()=>{const c=document.getElementById('color-pop'),"
        "r=c.getBoundingClientRect(),"
        "t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);"
        "return c.contains(t)})()")


def _up(pg):
    return _shown(pg, "#color-pop")


def _hex(pg, v):
    pg.fill("#cp-hex", v)
    pg.wait_for_timeout(120)


def _apply(pg):
    pg.click("#cp-apply")
    pg.wait_for_timeout(300)


def _off(pg, xy=None):
    """A real click off the picker: on (xy), the slide's corner if not named.
    Everything the click reaches on the way down is kept."""
    pg.evaluate("window.__hits=[];addEventListener('click',e=>__hits.push("
                "e.target.id||e.target.className),{capture:true,once:true})")
    x, y = xy or pg.evaluate("(()=>{const r=document.querySelector("
                             "'.annot-layer').getBoundingClientRect();"
                             "return [r.x+8,r.bottom-8]})()")
    pg.mouse.click(x, y)
    pg.wait_for_timeout(300)
    assert not _up(pg)
    assert pg.evaluate("__hits") == ["color-pop"]


def _tab(pg, name):
    pg.click(f"#rbn-tab-{name}")
    pg.wait_for_timeout(200)


def _chart_pane(pg):
    _blank(pg)
    _click(pg, CHART)
    pg.evaluate("document.getElementById('fmt-chart').click()")
    pg.wait_for_selector("#chartpane .cp-col")
    pg.wait_for_timeout(200)


def _series(pg):
    return [s.get("color") for s in _deck(pg)["slides"][0]["annots"][CHART]
            ["series"]], [s.get("own") for s in _deck(pg)["slides"][0]
                          ["annots"][CHART]["series"]]


def _bar_fill(pg):
    return pg.evaluate(
        "(()=>{const c=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"3\"]');return c.querySelector('svg rect[fill^=\"#\"],"
        "svg path[fill^=\"#\"]').getAttribute('fill')})()")


def _tokens(pg):
    _tab(pg, "design")
    pg.evaluate("document.getElementById('dsg-tokens').click()")
    pg.wait_for_selector("#tok-pop input[type=color]")
    pg.wait_for_timeout(200)


def _design(pg):
    pg.evaluate("SemDeckDesign()")
    pg.wait_for_selector("#deck-design")
    pg.wait_for_timeout(400)


def _header(pg):
    pg.evaluate("""
      SemDeckAsk({title:'Header',rows:[
        {k:'text',label:'Words',value:'x'},
        {k:'color',label:'Colour',type:'color',value:'',clear:true}],
        ok:'Apply'},v=>{window.__ask=v;});""")
    pg.wait_for_selector(".ask-color")
    pg.wait_for_timeout(200)


# ---- every door: the picker, and never the browser's window -----------------

def _open_tokens(pg):
    _tokens(pg)
    return "#tok-pop input[type=color]"


def _open_chart(pg):
    _chart_pane(pg)
    return "#chartpane .cp-col"


def _open_design_type(pg):
    _design(pg)
    return "#deck-design .dg-col"


def _open_ask(pg):
    _header(pg)
    return ".ask-color"


def _open_find(pg):
    _blank(pg)
    _click(pg, TEXT)
    pg.evaluate("SemDeckFind()")
    pg.wait_for_selector("#find-pop")
    pg.evaluate("document.getElementById('find-m-fmt').click()")
    pg.wait_for_selector("#find-fmt input[type=color]")
    pg.wait_for_timeout(200)
    return "#find-fmt input[type=color]"


def _open_table_fill(pg):
    _blank(pg)
    _click(pg, TABLE)
    _click(pg, TABLE)
    pg.evaluate("document.getElementById('fmt-tbl-fill').click()")
    pg.wait_for_selector(".tbl-fill-menu .tbl-any")
    pg.wait_for_timeout(200)
    return ".tbl-fill-menu .tbl-any"


def _open_style_list(pg):
    _tab(pg, "text")
    pg.click("#dsg-styles")
    pg.wait_for_selector("#dsg-style-menu .stm-arrow")
    pg.click("#dsg-style-menu .stm-arrow")
    pg.wait_for_selector("#dsg-style-menu .stm-colin")
    pg.wait_for_timeout(200)
    return "#dsg-style-menu .stm-colin"


def _open_design_box(pg):
    _design(pg)
    pg.evaluate("[...document.querySelectorAll('#deck-design .dg-tab')]"
                ".find(b=>/^Individual/.test(b.textContent)).click()")
    pg.wait_for_selector("#deck-design .dgt-col")
    pg.wait_for_timeout(300)
    return "#deck-design .dgt-col"


def _open_table_rule(pg):
    _blank(pg)
    _click(pg, TABLE)
    pg.evaluate("document.getElementById('fmt-table').click()")
    pg.wait_for_selector("#tablepane .tp-col")
    pg.wait_for_timeout(200)
    return "#tablepane .tp-col"


def _open_highlight(pg):
    _blank(pg)
    _click(pg, LIT)
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_selector("#animpane-tab-cfg")
    pg.evaluate("document.getElementById('animpane-tab-cfg').click()")
    pg.wait_for_selector(".cfg-hlcol input[type=color]")
    pg.wait_for_timeout(200)
    return ".cfg-hlcol input[type=color]"


DOORS = [_open_tokens, _open_chart, _open_design_type, _open_design_box,
         _open_ask, _open_find, _open_table_fill, _open_table_rule,
         _open_style_list, _open_highlight]


@pytest.mark.parametrize("door", DOORS, ids=lambda d: d.__name__[6:])
def test_a_well_opens_the_picker_and_not_the_browsers_window(pg, door):
    sel = door(pg)
    was = pg.evaluate("(s=>document.querySelector(s).value)", sel)
    _well(pg, sel)
    assert pg.evaluate("document.getElementById('cp-hex').value") == was
    # a well has no opacity to offer
    assert not _shown(pg, "#cp-alpha")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert not _up(pg)
    # ...and the surface the well sits in is still open
    assert _shown(pg, sel)


@pytest.mark.parametrize("door", DOORS, ids=lambda d: d.__name__[6:])
def test_the_eye_dropper_works_from_a_well(pg, door):
    sel = door(pg)
    pg.evaluate(STUB)
    pg.evaluate(
        "(s=>{const e=document.querySelector(s);window.__got=[];"
        "['input','change'].forEach(t=>e.addEventListener(t,()=>"
        "__got.push(t+':'+e.value)));})", sel)
    _well(pg, sel)
    pg.click("#cp-drop")
    pg.wait_for_timeout(120)
    assert pg.evaluate("document.body.classList.contains('cp-dropping')")
    _pick(pg, "#123456")
    assert not _up(pg)
    assert not pg.evaluate("document.body.classList.contains('cp-dropping')")
    assert pg.evaluate("__got")[-1] == "change:#123456"


# ---- what each well changes -------------------------------------------------

def test_deck_colours_applied_and_the_panel_stays(pg):
    _tokens(pg)
    _well(pg, "#tok-pop input[type=color]")
    _hex(pg, RED)
    # nothing yet: this well has only ever written on `change`
    assert RED not in json.dumps(_deck(pg).get("tokens") or {})
    assert pg.evaluate("document.querySelector('#tok-pop input[type=color]')"
                       ".value") == RED
    _apply(pg)
    assert not _up(pg)
    assert _shown(pg, "#tok-pop")
    assert RED in json.dumps(_deck(pg)["tokens"])
    assert pg.evaluate("document.querySelector('#tok-pop .sw-tok').style"
                       ".background") == "rgb(255, 0, 0)"


def test_a_chart_series_is_live_and_a_click_off_puts_it_back(pg):
    _chart_pane(pg)
    was = _series(pg)
    _well(pg, "#chartpane .cp-col")
    _hex(pg, RED)
    assert _bar_fill(pg) == RED
    assert _series(pg)[0][0] == RED
    _off(pg)
    assert _series(pg) == was
    assert _bar_fill(pg) != RED
    assert pg.evaluate("document.querySelector('#chartpane .cp-col').value") \
        != RED


def test_a_chart_series_applied_and_then_a_click_off_keeps_that(pg):
    _chart_pane(pg)
    _well(pg, "#chartpane .cp-col")
    _hex(pg, RED)
    _apply(pg)
    assert _series(pg)[0][0] == RED and _series(pg)[1][0] == 1
    assert _bar_fill(pg) == RED
    _well(pg, "#chartpane .cp-col")
    _hex(pg, BLUE)
    assert _bar_fill(pg) == BLUE
    _off(pg)
    assert _series(pg)[0][0] == RED
    assert _bar_fill(pg) == RED


def test_a_drag_on_the_square_is_live_on_the_design_screen(pg):
    _design(pg)
    sel = "#deck-design .dg-col"
    was = pg.evaluate("(s=>document.querySelector(s).value)", sel)
    styles = _deck(pg).get("styles")
    _well(pg, sel)
    x, y = _centre(pg, "#cp-pad")
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x + 30, y + 10, steps=3)
    pg.wait_for_timeout(120)
    now = pg.evaluate("(s=>document.querySelector(s).value)", sel)
    assert now != was
    assert _up(pg)
    pg.mouse.up()
    pg.wait_for_timeout(200)
    assert _up(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert not _up(pg)
    # Escape closed the picker and left the screen, with the colour back
    assert _shown(pg, "#deck-design")
    assert pg.evaluate("(s=>document.querySelector(s).value)", sel) == was
    assert _deck(pg).get("styles") == styles


def test_a_form_takes_the_colour_applied_and_stays_open(pg):
    _header(pg)
    assert pg.evaluate("document.querySelector('.ask-clear')"
                       ".getAttribute('aria-pressed')") == "true"
    _well(pg, ".ask-color")
    _hex(pg, RED)
    # not applied: the form's Default button still says so when it is shut
    _off(pg)
    assert _shown(pg, ".ask-color")
    assert pg.evaluate("document.querySelector('.ask-clear')"
                       ".getAttribute('aria-pressed')") == "true"
    _well(pg, ".ask-color")
    _hex(pg, RED)
    _apply(pg)
    assert _shown(pg, ".ask-color")
    assert pg.evaluate("document.querySelector('.ask-clear')"
                       ".getAttribute('aria-pressed')") == "false"
    pg.click("#ask-ok")
    pg.wait_for_timeout(200)
    assert pg.evaluate("__ask.color") == RED


def test_enter_in_a_forms_picker_is_apply_and_not_the_forms_button(pg):
    _header(pg)
    _well(pg, ".ask-color")
    _hex(pg, RED)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(250)
    assert not _up(pg)
    assert _shown(pg, ".ask-color")
    assert pg.evaluate("window.__ask===undefined")
    assert pg.evaluate("document.querySelector('.ask-color').value") == RED


def test_a_box_in_the_design_table_is_live_and_escape_puts_it_back(pg):
    sel = _open_design_box(pg)
    was = _deck(pg)["slides"][0]["annots"][TEXT].get("color")
    _well(pg, sel)
    _hex(pg, RED)
    assert _deck(pg)["slides"][0]["annots"][TEXT].get("color") == RED
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert _shown(pg, "#deck-design")
    assert _deck(pg)["slides"][0]["annots"][TEXT].get("color") == was
    _well(pg, sel)
    _hex(pg, RED)
    _apply(pg)
    assert _shown(pg, "#deck-design")
    assert _deck(pg)["slides"][0]["annots"][TEXT].get("color") == RED


def test_a_table_rule_takes_its_colour(pg):
    sel = _open_table_rule(pg)
    _well(pg, sel)
    _hex(pg, RED)
    assert _deck(pg)["slides"][0]["annots"][TABLE]["rules"][0]["color"] \
        == "@accent"
    _apply(pg)
    assert _deck(pg)["slides"][0]["annots"][TABLE]["rules"][0]["color"] == RED


def test_the_lit_bullets_sample_is_live_and_a_click_off_puts_it_back(pg):
    sel = _open_highlight(pg)

    def sample():
        return pg.evaluate("document.querySelector('.cfg-hlprev').style"
                           ".getPropertyValue('--hl-col')")
    was = sample()
    _well(pg, sel)
    _hex(pg, RED)
    assert sample() == RED
    assert (_deck(pg)["slides"][0]["annots"][LIT]["anim"].get("hlcol") or "") \
        != RED
    _off(pg)
    assert sample() == was
    _well(pg, sel)
    _hex(pg, RED)
    _apply(pg)
    assert _deck(pg)["slides"][0]["annots"][LIT]["anim"]["hlcol"] == RED


def test_find_and_replace_reads_the_well_when_it_runs(pg):
    sel = _open_find(pg)
    _well(pg, sel)
    _hex(pg, RED)
    _off(pg)
    assert pg.evaluate("(s=>document.querySelector(s).value)", sel) != RED
    _well(pg, sel)
    _hex(pg, RED)
    _apply(pg)
    assert _shown(pg, "#find-pop")
    assert pg.evaluate("(s=>document.querySelector(s).value)", sel) == RED


def test_a_table_cell_takes_its_fill_and_the_menu_goes(pg):
    sel = _open_table_fill(pg)
    _well(pg, sel)
    _hex(pg, RED)
    _apply(pg)
    assert not _shown(pg, ".tbl-fill-menu")
    assert RED in json.dumps(_deck(pg)["slides"][0]["annots"][TABLE])


def test_the_section_dot_has_no_input_at_all(pg):
    sel = ".film-sec-dot"
    was = pg.evaluate("document.querySelectorAll('input[type=color]').length")
    xy = _centre(pg, sel)
    pg.mouse.click(*xy)
    pg.wait_for_timeout(200)
    assert _up(pg)
    assert pg.evaluate("document.querySelectorAll('input[type=color]')"
                       ".length") == was
    pg.fill("#cp-hex", RED)
    pg.wait_for_timeout(100)
    # it sits under the dot it came from
    assert pg.evaluate("(()=>{const c=document.getElementById('color-pop')"
                       ".getBoundingClientRect(),d=document.querySelector("
                       "'.film-sec-dot').getBoundingClientRect();"
                       "return c.top>=d.bottom||c.bottom<=d.top})()")
    _off(pg)
    assert not (_deck(pg).get("sections") or {}).get("sa", {}).get("color")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(200)
    pg.fill("#cp-hex", RED)
    _apply(pg)
    assert _deck(pg)["sections"]["sa"]["color"] == RED


# ---- a collection box's Colour menu: its own closer, on the document --------

def test_the_collection_colour_menu_stays_under_the_picker(app):
    ctx, pg, errs, _nm = _canvas(app)
    try:
        _cvq(pg, "cv.view.focus();cv.pick=null;return 1")
        t = _add_text(pg, "# Part 2")
        _bar(pg, t["id"], "Colour")
        pg.wait_for_timeout(200)
        sel = ".col-paintmenu input[type=color]"
        _well(pg, sel)
        # a press in the picker is not a click outside the menu
        pg.mouse.click(*_centre(pg, "#cp-pad"))
        pg.wait_for_timeout(200)
        assert _up(pg) and _shown(pg, sel)
        _off(pg, (6, 300))
        assert _shown(pg, sel)
        _well(pg, sel)
        _hex(pg, RED)
        _apply(pg)
        assert not _up(pg) and _shown(pg, sel)
        assert [i for i in _items(pg) if i["id"] == t["id"]][0]["bgc"] == RED
        assert not errs
    finally:
        ctx.close()


# ---- a click off ------------------------------------------------------------

def test_a_click_off_on_a_ribbon_tab_does_not_change_tab(pg):
    _chart_pane(pg)
    on = pg.evaluate("document.querySelector('.rbn-tab[aria-selected=true],"
                     ".rbn-tab.on').id")
    other = "#rbn-tab-insert" if "insert" not in on else "#rbn-tab-design"
    _well(pg, "#chartpane .cp-col")
    _off(pg, _centre(pg, other))
    assert pg.evaluate("document.querySelector('.rbn-tab[aria-selected=true],"
                       ".rbn-tab.on').id") == on


def test_a_click_off_on_another_well_in_the_menu_opens_nothing(pg):
    _tokens(pg)
    _well(pg, "#tok-pop input[type=color]")
    xy = pg.evaluate("(()=>{const r=document.querySelectorAll('#tok-pop "
                     "input[type=color]')[1].getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    # the picker covers the row under its own well: click the far side
    covered = pg.evaluate(
        "(([x,y])=>{const c=document.getElementById('color-pop')"
        ".getBoundingClientRect();return x>=c.left&&x<=c.right&&y>=c.top"
        "&&y<=c.bottom})", xy)
    if covered:
        xy = pg.evaluate("(()=>{const r=document.querySelector('#tok-pop')"
                         ".getBoundingClientRect();return [r.x+6,r.y+6]})()")
    _off(pg, xy)
    assert _shown(pg, "#tok-pop")


def test_words_dragged_out_of_hex_are_not_a_click_off(pg):
    _chart_pane(pg)
    _well(pg, "#chartpane .cp-col")
    x, y = _centre(pg, "#cp-hex")
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x, y + 400, steps=4)
    pg.mouse.up()
    pg.wait_for_timeout(250)
    assert _up(pg)


def test_a_press_in_the_pickers_own_gap_closes_nothing(pg):
    _chart_pane(pg)
    _well(pg, "#chartpane .cp-col")
    x, y = pg.evaluate("(()=>{const r=document.getElementById('color-pop')"
                       ".getBoundingClientRect();return [r.x+3,r.y+3]})()")
    pg.mouse.click(x, y)
    pg.wait_for_timeout(200)
    assert _up(pg)


# ---- the keyboard -----------------------------------------------------------

def test_a_well_is_opened_and_closed_from_the_keyboard(pg):
    _tokens(pg)
    pg.evaluate("document.querySelector('#tok-pop input[type=color]').focus()")
    pg.keyboard.press("Space")
    pg.wait_for_timeout(250)
    assert _up(pg)
    assert pg.evaluate("document.activeElement.id") == "cp-hex"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert not _up(pg)
    assert pg.evaluate("document.activeElement.type") == "color"


def test_a_colour_menu_reached_over_a_well_takes_the_picker_from_it(pg):
    _blank(pg)
    _click(pg, TEXT)
    _tokens(pg)
    sel = "#tok-pop input[type=color]"
    was = pg.evaluate("(s=>document.querySelector(s).value)", sel)
    tokens = _deck(pg).get("tokens")
    _well(pg, sel)
    _hex(pg, RED)
    pg.evaluate("document.getElementById('fmt-txcol-btn').click()")
    pg.wait_for_timeout(250)
    assert not pg.evaluate("document.getElementById('color-pop').classList"
                           ".contains('cp-well')")
    pg.fill("#cp-hex", BLUE) if _shown(pg, "#cp-hex") else pg.evaluate(
        "(v=>{const h=document.getElementById('cp-hex');h.value=v;"
        "h.dispatchEvent(new Event('input',{bubbles:true}));})", BLUE)
    pg.evaluate("document.getElementById('cp-apply').click()")
    pg.wait_for_timeout(300)
    assert _deck(pg)["slides"][0]["annots"][TEXT]["color"] == BLUE
    assert _deck(pg).get("tokens") == tokens
    assert RED not in json.dumps(tokens or {})
    assert was != RED


# ---- the Text style menu is what it was -------------------------------------

def test_text_style_still_offers_opacity_and_the_picker_is_back_in_place(pg):
    _chart_pane(pg)
    _well(pg, "#chartpane .cp-col")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert not pg.evaluate("document.getElementById('color-pop').classList"
                           ".contains('cp-well')")
    _blank(pg)
    _click(pg, TEXT)
    _tab(pg, "style")
    pg.click("#fmt-txcol-btn")
    pg.wait_for_timeout(250)
    assert _shown(pg, "#cp-alpha")


# ---- the notebook's style panel: app.js, outside the editor -----------------

@pytest.fixture
def notebook(browser, tmp_path):
    _project(tmp_path)
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    page = ctx.new_page()
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}",
              wait_until="domcontentloaded")
    page.wait_for_selector(".nbshell .card")
    yield page
    ctx.close()
    srv.shutdown()
    srv.server_close()
    assert not errs


def _sty_panel(pg):
    """Styling a notebook view is only ever entered from the editor (a custom
    view, 50-review-and-overview.js), so the editor is here first."""
    pg.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    pg.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    pg.evaluate("SemApp.enterStyling({name:'v',style:{}},()=>{})")
    pg.evaluate("document.getElementById('sb-doc').click()")
    pg.wait_for_selector("#stylepanel:not([hidden]) .sty-row "
                         "input[type=color]")
    pg.wait_for_timeout(150)


SP = "#stylepanel .sty-row input[type=color]"


def _stamped(pg):
    return pg.evaluate("document.querySelector('.nbshell').getAttribute("
                       "'style')||''")


def test_the_notebook_style_panel_is_live_and_a_click_off_puts_it_back(
        notebook):
    pg = notebook
    _sty_panel(pg)
    _well(pg, SP)
    pg.wait_for_timeout(200)
    assert RED not in _stamped(pg)
    _hex(pg, RED)
    assert RED in _stamped(pg)
    # a press inside the picker leaves the panel alone
    pg.mouse.click(*_centre(pg, "#cp-pad"))
    pg.wait_for_timeout(150)
    assert _shown(pg, "#stylepanel") and _up(pg)
    _hex(pg, RED)
    _off(pg, (30, 300))
    assert _shown(pg, "#stylepanel")
    assert RED not in _stamped(pg)
    assert pg.evaluate("(s=>document.querySelector(s).value)", SP) != RED
    _well(pg, SP)
    _hex(pg, RED)
    _apply(pg)
    assert not _up(pg) and _shown(pg, "#stylepanel")
    assert RED in _stamped(pg)
    _well(pg, SP)
    _hex(pg, BLUE)
    assert BLUE in _stamped(pg)
    _off(pg, (30, 300))
    # what was applied stands: the click off goes back to that, not to unset
    assert RED in _stamped(pg) and BLUE not in _stamped(pg)


def test_the_eye_dropper_works_from_the_notebook_style_panel(notebook):
    pg = notebook
    _sty_panel(pg)
    pg.evaluate(STUB)
    _well(pg, SP)
    pg.click("#cp-drop")
    pg.wait_for_timeout(120)
    _pick(pg, RED)
    assert not _up(pg) and _shown(pg, "#stylepanel")
    assert RED in _stamped(pg)
