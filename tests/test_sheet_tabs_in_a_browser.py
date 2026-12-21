"""The sheet tabs along the foot of the editor, used the way a person uses
them, in a real Chromium.

A talk of twelve sections opened from a library file: every tab keeps its
whole name, and the ones past the bar's end are counted and listed by "N
more" (squeezed to fit they would read "Topic 2:...", "Topic 3:..."); a
real mouse drag moves a tab and its slides, with a line where it will land,
and Escape calls one off; the keyboard walks the tabs without losing its
place when the bar is drawn again, moves one with Ctrl+Shift and an arrow,
and Delete on a tab does not delete the slide on screen; a binder's tabs
move the same way; auto-hide with real pointer moves; Light, and a 900px
window.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import (
    ROOT,
    center,
    click,
    drag,
    focused,
    import_library,
    launch,
    library_file,
    open_from_file_control,
    open_page,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

BINDER = {"name": "Term 1", "kind": "binder", "slides": [],
          "members": [{"deck": "Week 1 lecture"}, {"deck": "Week 2 lecture"},
                      {"deck": "Week 3 lecture"}, {"deck": "Week 4 lecture"}],
          "at": "Week 1 lecture", "play": "one"}


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[BINDER])
    yield url, lib
    stop()


def _open(site, deck="Course overview", **kw):
    sync = pytest.importorskip("playwright.sync_api")
    url, lib = site
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx, pg, errors = open_page(browser, url, **kw)
    import_library(pg, lib)
    pg.evaluate("(n) => SemApp.deckChoose(n)", deck)
    time.sleep(1.0)
    # a project opens with nothing open, on File control: its files are
    # opened from their rows there
    if pg.evaluate("SemApp.projPage&&SemApp.projPage()==='empty'"):
        open_from_file_control(pg)
    pg.wait_for_function("document.querySelector('#deck-sheets:not([hidden])')",
                         timeout=20000)
    time.sleep(0.8)
    return pw, browser, pg, errors


@pytest.fixture
def page(site):
    pw, browser, pg, errors = _open(site)
    yield pg
    assert not errors, errors
    browser.close()
    pw.stop()


def _names(page):
    return page.evaluate("""() => [...document.querySelectorAll(
      '#sht-tabs .sht-tab')].map(t=>t.textContent.trim())""")


def _lit(page):
    return page.evaluate("""() => (document.querySelector(
      '#sht-tabs .sht-tab.on')||{}).textContent""")


def _slide(page):
    return page.evaluate("SemApp.deckState().slide")


def _strip_sections(page):
    """The order of the section headings in the thumbnail strip."""
    return page.evaluate("""() => [...document.querySelectorAll(
      '#film-list .film-sec')].map(s=>s.dataset.sec)""")


def _out_of_sight(page):
    """the tabs not on the bar: only whole tabs show (shtFit); the rest are
    in N more, none cut at the bar's edge"""
    return page.evaluate("""() => {const h=document.getElementById('sht-tabs'),
      a=h.getBoundingClientRect(),ts=[...h.querySelectorAll('.sht-tab')];
      if(ts.some(t=>{if(t.hidden) return false;
        const r=t.getBoundingClientRect();
        return r.left<a.left-1||r.right>a.right+1;})) return -1;
      return ts.filter(t=>t.hidden).length;}""")


def test_every_tab_keeps_its_name_and_the_rest_are_listed(page):
    assert len(_names(page)) == 12
    # whole names: squeezed, twelve sections read "Topic 2:..." and lost
    # the words that told them apart
    assert page.evaluate("""() => [...document.querySelectorAll(
      '#sht-tabs .sht-nm')].every(n=>n.scrollWidth<=n.clientWidth)""")
    # a section wears its strip heading's colour, on its file's mark, which
    # every tab wears
    assert page.evaluate("""() => [...document.querySelectorAll(
      '#sht-tabs .sht-tab')].every(t=>t.querySelector('.sht-ic svg')
        &&t.style.getPropertyValue('--sht-c'))""")
    # the ones past the end are counted, in words beside an icon
    hidden = _out_of_sight(page)
    assert hidden > 0
    more = page.evaluate("""() => {const m=document.getElementById('sht-more');
      return {shown:!m.hidden&&m.getClientRects().length>0,
        text:m.textContent.trim(),icon:!!m.querySelector('svg,.bic')};}""")
    assert more["shown"] and more["text"] == f"{hidden} more" and more["icon"]
    # ...and listed: only the ones out of sight, not those on the bar; one
    # chosen is gone to
    click(page, "#sht-more")
    rows = page.evaluate("""() => [...document.querySelectorAll(
      '.sht-more-menu .vw-opt')].map(r=>r.querySelector('.sht-more-nm')
        .textContent)""")
    assert len(rows) == hidden and "Topic 1: Heat" not in rows
    assert "Topic 11: Outlook" in rows
    click(page, ".sht-more-menu .vw-opt", 0, "Topic 11: Outlook")
    assert _lit(page) == "Topic 11: Outlook" and _slide(page) == 20
    assert page.evaluate("""() => {const h=document.getElementById('sht-tabs'),
      o=h.querySelector('.sht-tab.on'),a=h.getBoundingClientRect(),
      b=o.getBoundingClientRect();return b.left>=a.left-1&&b.right<=a.right+1;}""")
    # the count follows the bar as it scrolls
    page.evaluate("document.getElementById('sht-tabs').scrollLeft=0")
    time.sleep(0.3)
    assert page.evaluate("document.getElementById('sht-more').textContent"
                         ".trim()") == f"{_out_of_sight(page)} more"


def test_the_keyboard_keeps_its_place_along_the_bar(page):
    click(page, "#sht-tabs .sht-tab", 1)
    assert _lit(page) == "Topic 2: Salinity" and focused(page) == "s1"
    # Right moves the keyboard, not the slide; Enter goes there -- and the
    # bar drawn again keeps the keyboard on its tab (it went to the page)
    page.keyboard.press("ArrowRight")
    time.sleep(0.25)
    assert focused(page) == "s2" and _slide(page) == 2
    page.keyboard.press("Enter")
    time.sleep(0.5)
    assert _lit(page) == "Topic 3: Currents" and _slide(page) == 4
    assert focused(page) == "s2"
    page.keyboard.press("End")
    time.sleep(0.2)
    assert focused(page) == "s11"
    page.keyboard.press("ArrowRight")    # round the end
    time.sleep(0.2)
    assert focused(page) == "s0"
    # Delete on a tab: the editor's own Delete took the slide on screen
    n = page.evaluate("document.querySelectorAll('#film-list .film-row')"
                      ".length")
    page.keyboard.press("Delete")
    page.keyboard.press("Backspace")
    time.sleep(0.4)
    assert page.evaluate("document.querySelectorAll('#film-list .film-row')"
                         ".length") == n
    # one Tab stop: the keyboard's tab, and back in, the lit one
    assert page.evaluate("""() => [...document.querySelectorAll(
      '#sht-tabs .sht-tab')].filter(t=>t.tabIndex===0).length""") == 1
    # Escape goes back to the slide, and the editor stays open
    page.keyboard.press("Escape")
    time.sleep(0.3)
    assert page.evaluate("document.activeElement.id") == "deck-stage"
    assert page.evaluate("document.getElementById('deck').classList"
                         ".contains('editing')")


def test_ctrl_shift_and_an_arrow_move_a_tab_and_ctrl_z_puts_it_back(page):
    click(page, "#sht-tabs .sht-tab", 1)
    page.keyboard.press("Control+Shift+ArrowRight")
    time.sleep(0.6)
    assert _names(page)[:4] == ["Topic 1: Heat", "Topic 3: Currents",
                                "Topic 2: Salinity", "Topic 4: Ice"]
    # its slides went with it, and the keyboard stayed on it
    assert _strip_sections(page)[:4] == ["s0", "s2", "s1", "s3"]
    assert focused(page) == "s1" and _lit(page) == "Topic 2: Salinity"
    page.keyboard.press("Control+z")
    time.sleep(0.8)
    assert _names(page)[:3] == ["Topic 1: Heat", "Topic 2: Salinity",
                                "Topic 3: Currents"]


def test_a_tabs_menu_moves_it_and_its_ends_say_so(page):
    click(page, "#sht-tabs .sht-tab", 0, button="right")
    rows = page.evaluate("""() => [...document.querySelectorAll(
      '.sht-menu .vw-opt')].map(r=>[r.textContent.trim(),r.disabled])""")
    assert ["← Move left", True] in rows and ["Move right →", False] in rows
    click(page, ".sht-menu .vw-opt", 0, "Move right")
    assert _names(page)[:2] == ["Topic 2: Salinity", "Topic 1: Heat"]
    assert _strip_sections(page)[:2] == ["s1", "s0"]


def test_a_real_drag_moves_a_tab_with_its_slides(page):
    a = center(page, "#sht-tabs .sht-tab", 1)
    b = center(page, "#sht-tabs .sht-tab", 3)
    edge = b[0] + b[2] / 2
    drag(page, a, (edge - 4, b[1]), release=False)
    # mid-drag: the tab picked up dims, a line stands where it will land
    mid = page.evaluate("""() => {const m=document.querySelector('.sht-mark');
      return {line:m&&!m.hidden?m.getBoundingClientRect().left:null,
        dim:document.querySelector('#sht-tabs .sht-tab.sht-dragging')
          .textContent.trim(),tip:getComputedStyle(document.querySelector(
          '.apptip')).display};}""")
    assert mid["dim"] == "Topic 2: Salinity"
    assert mid["line"] is not None and abs(mid["line"] - edge) <= 3, mid
    assert mid["tip"] == "none"    # no tooltip over where it lands
    page.mouse.up()
    time.sleep(0.6)
    assert _names(page)[:5] == ["Topic 1: Heat", "Topic 3: Currents",
                                "Topic 4: Ice", "Topic 2: Salinity",
                                "Topic 5: Models"]
    assert _strip_sections(page)[:4] == ["s0", "s2", "s3", "s1"]
    # the release was the drag's, not a click on the tab under it
    assert _lit(page) == "Topic 1: Heat" and _slide(page) == 0


def test_escape_calls_a_drag_off_and_its_release_clicks_nothing(page):
    before = _names(page)
    a = center(page, "#sht-tabs .sht-tab", 4)
    b = center(page, "#sht-tabs .sht-tab", 1)
    drag(page, a, b, release=False)
    page.keyboard.press("Escape")
    time.sleep(0.2)
    assert page.evaluate("!document.querySelector('.sht-dragging')")
    # let go back over the tab it started on: still nothing
    page.mouse.move(a[0], a[1], steps=6)
    page.mouse.up()
    time.sleep(0.6)
    assert _names(page) == before
    assert _lit(page) == "Topic 1: Heat" and _slide(page) == 0
    assert page.evaluate("document.getElementById('deck').classList"
                         ".contains('editing')")


def test_a_projects_bar_shows_open_files(site):
    """The bottom bar shows open project files, not every file or section."""
    pw, browser, page, errors = _open(site, deck="Term 1")
    try:
        assert _names(page) == ["Week 1 lecture"]
        assert page.evaluate("""() => [...document.querySelectorAll(
          '#pjt-list .pjt-deck .nm')].map(e=>e.textContent)""") == [
            "Week 1 lecture", "Week 2 lecture", "Week 3 lecture",
            "Week 4 lecture"]
        # the Files list is folded at the side until it is pointed at
        page.mouse.move(12, 180, steps=3)
        time.sleep(0.8)
        c = center(page, "#pjt-list .pjt-row", 0, "Week 3 lecture")
        assert c[0] - c[2] / 2 >= 0, c
        page.mouse.move(c[0], c[1], steps=3)
        page.mouse.dblclick(c[0], c[1])
        page.mouse.move(700, 400, steps=3)
        time.sleep(0.8)
        assert _names(page) == ["Week 1 lecture", "Week 3 lecture"]
        assert (_lit(page) or "").strip() == "Week 3 lecture"
        assert page.evaluate("""() => [...document.querySelectorAll(
          '#top-tabstrip .top-pres-tab')].filter(t=>t.offsetWidth).map(
          t=>t.textContent.trim())""") == ["Week 1 lecture", "Week 3 lecture"]
        colors = page.evaluate("""() => [...document.querySelectorAll(
          '#sht-tabs .sht-tab')].map(t=>t.style.getPropertyValue('--sht-c'))""")
        assert colors[0] and colors[1] and colors[0] != colors[1]
        click(page, "#sht-tabs .sht-tab", 1, button="right")
        click(page, ".sht-menu .vw-opt", 0, "Tab colour")
        click(page, ".sht-menu .vw-opt", 0, "Purple")
        assert page.evaluate("""document.querySelectorAll(
          '#sht-tabs .sht-tab')[1].style.getPropertyValue('--sht-c')""") == "#7958a7"
        click(page, "#sht-tabs .sht-tab", 1, button="right")
        click(page, ".sht-menu .vw-opt", 0, "Close tab")
        time.sleep(0.5)
        assert _names(page) == ["Week 1 lecture"]
        assert (_lit(page) or "").strip() == "Week 1 lecture"
        click(page, "#sht-add")
        click(page, ".sht-add-menu .vw-opt", 0, "Week 3 lecture")
        time.sleep(0.5)
        assert _names(page) == ["Week 1 lecture", "Week 3 lecture"]
        assert not errors, errors
    finally:
        browser.close()
        pw.stop()


def _bar_y(page):
    return page.evaluate("""() => getComputedStyle(document.getElementById(
      'deck-sheets')).transform""")


def test_auto_hide_with_a_real_pointer(page):
    # Settings is Home > Sections'; the lower bar holds Zoom.
    click(page, "#rbn-tab-home")
    page.evaluate("document.getElementById('pz-settings').click()")
    time.sleep(0.3)
    assert page.evaluate("!document.getElementById('pz-dlg').hidden")
    click(page, "#pz-autohide")
    click(page, "#pz-done")
    assert page.evaluate("document.getElementById('deck').classList"
                         ".contains('sheets-auto')")
    # the pointer leaves the bar for the slide: it slides away
    st = page.evaluate("""() => {const r=document.getElementById('deck-stage')
      .getBoundingClientRect();return [r.left+12,r.top+12];}""")
    page.mouse.click(st[0], st[1])
    time.sleep(1.3)
    assert _bar_y(page) != "none"          # slid away
    foot = page.evaluate("""() => {const r=document.getElementById(
      'deck-sheets').getBoundingClientRect();
      return [r.left+r.width/2, innerHeight-3];}""")
    page.mouse.move(foot[0], foot[1], steps=8)
    time.sleep(0.6)
    assert _bar_y(page) == "none"          # back under the pointer
    page.mouse.move(foot[0], 300, steps=6)
    time.sleep(1.3)
    assert _bar_y(page) != "none"
    # off again in Sections' Settings
    click(page, "#rbn-tab-home")
    page.evaluate("document.getElementById('pz-settings').click()")
    time.sleep(0.3)
    click(page, "#pz-autohide")
    click(page, "#pz-done")
    assert not page.evaluate("document.getElementById('deck').classList"
                             ".contains('sheets-auto')")


def test_zoom_is_where_settings_was_and_still_works(page):
    assert page.evaluate("document.getElementById('deck-zoombar').parentNode.id") \
        == "sht-zoom"
    assert page.evaluate("!document.getElementById('sht-cfg')")
    before = page.evaluate("document.getElementById('zoom-val').textContent")
    click(page, "#zoom-in")
    time.sleep(0.3)
    assert page.evaluate("document.getElementById('zoom-val').textContent") \
        != before


@pytest.mark.parametrize("light,w", [(True, 1366), (True, 900), (False, 900)])
def test_the_bar_fits_light_and_narrow(site, light, w):
    pw, browser, page, errors = _open(site, light=light, w=w)
    try:
        bar = page.evaluate("""() => {const b=document.getElementById(
          'deck-sheets').getBoundingClientRect(),out=[];
          for(const id of ['sht-more','zoom-val','zoom-out','zoom-in']){
            const r=document.getElementById(id).getBoundingClientRect();
            out.push([id,Math.round(r.top),Math.round(r.right)]);}
          return {h:Math.round(b.height),right:Math.round(b.right),
            top:Math.round(b.top),btns:out,
            add:!document.getElementById('sht-add').hidden,
            light:document.body.classList.contains('light')};}""")
        # The larger project tabs also give the bar a larger click target.
        assert bar["light"] == light and bar["h"] == 42
        # Add puts a file in a project: a presentation of none has no Add
        assert not bar["add"], bar
        # one row: every button on the bar's row and inside the window
        for _id, top, right in bar["btns"]:
            assert bar["top"] <= top <= bar["top"] + 36 and right <= w, bar
        assert _out_of_sight(page) > 0
        assert page.evaluate("document.getElementById('sht-more').textContent"
                             ".trim()") == f"{_out_of_sight(page)} more"
        # the lit tab is in sight, whole
        assert page.evaluate("""() => {const h=document.getElementById(
          'sht-tabs'),o=h.querySelector('.sht-tab.on'),
          a=h.getBoundingClientRect(),b=o.getBoundingClientRect();
          return b.left>=a.left-1&&b.right<=a.right+1;}""")
        assert not errors, errors
    finally:
        browser.close()
        pw.stop()
