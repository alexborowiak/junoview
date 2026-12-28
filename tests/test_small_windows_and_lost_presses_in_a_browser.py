"""Small windows reach every control, and no press or key is lost.

The ribbon slides where it cannot fold any further, menus and the slide
sorter keep inside the window, the open file's tab stays in view, and a
press or a letter made while something is being drawn again still lands.

Opt-in like the other browser suites: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import os

import pytest

from test_interactive_guides_in_a_browser import (  # noqa: F401
    _new,
    _open,
    _side,
    chromium,
    site,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

BOX = """s=>{const e=[...document.querySelectorAll(s)].filter(
  e=>e.getClientRects().length).pop();if(!e)return null;
  const r=e.getBoundingClientRect();
  return [r.left,r.top,r.right,r.bottom];}"""
# the element, or something in it, is what is drawn at its middle
SEEN = """s=>{const e=[...document.querySelectorAll(s)].filter(
  e=>e.getClientRects().length).pop();if(!e)return false;
  const r=e.getBoundingClientRect(),
    t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
  return !!t&&(e.contains(t)||t.contains(e))&&r.left>=0&&r.right<=innerWidth;}"""


def _press(page, sel: str, wait: int = 500) -> None:
    box = page.evaluate(BOX, sel)
    assert box, sel
    page.mouse.click((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    page.wait_for_timeout(wait)


def _notes(page) -> None:
    _side(page, "notes")
    page.evaluate("()=>document.getElementById('welcome-newnotes').click()")
    page.wait_for_selector("#ask-dlg:not([hidden])", timeout=20000)
    page.keyboard.press("Enter")
    page.wait_for_selector("#deck-notes .jn-take-in", timeout=20000)
    page.wait_for_timeout(600)


def test_the_last_ribbon_button_is_reached_in_a_narrow_window(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site, width=390, height=760)
    try:
        _new(page)
        page.evaluate("()=>document.getElementById('rbn-tab-view').click()")
        page.wait_for_timeout(700)
        bar = page.evaluate("""()=>{const b=document.getElementById(
          'edit-tools');return [b.scrollWidth-b.clientWidth,
          b.classList.contains('rbn-slides')];}""")
        assert bar[0] > 10 and bar[1], bar
        box = page.evaluate(BOX, "#edit-tools")
        page.mouse.move(box[0] + 100, (box[1] + box[3]) / 2)
        page.mouse.wheel(0, 3000)
        page.wait_for_timeout(500)
        assert page.evaluate("""()=>{const b=document.getElementById(
          'edit-tools');return Math.abs(b.scrollWidth-b.clientWidth
          -b.scrollLeft)<3;}""")
        # another tab starts at its beginning
        page.evaluate("()=>document.getElementById('rbn-tab-home').click()")
        page.wait_for_timeout(500)
        assert page.evaluate(
            "()=>document.getElementById('edit-tools').scrollLeft") == 0
        assert errors == []
    finally:
        ctx.close()


def test_a_ribbon_menu_is_not_cut_by_a_row_that_slides(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site, width=390, height=760)
    try:
        _new(page)
        for tab, sel in (("home", "#hm-update"), ("view", "#vw-more")):
            page.evaluate("t=>document.getElementById('rbn-tab-'+t).click()",
                          tab)
            page.wait_for_timeout(700)
            page.evaluate("s=>document.querySelector(s).scrollIntoView("
                          "{inline:'center'})", sel)
            _press(page, sel)
            assert page.evaluate("""s=>{const m=document.querySelector(s)
              .parentElement.querySelector('.sh-menu,.dc-menu'),
              r=m.getBoundingClientRect(),t=document.elementFromPoint(
                r.left+r.width/2,r.bottom-8);
              return !m.hidden&&m.contains(t)&&r.left>=0
                &&r.right<=innerWidth;}""", sel), sel
            page.keyboard.press("Escape")
        assert errors == []
    finally:
        ctx.close()


def test_the_open_files_tab_stays_in_view_as_the_window_narrows(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        for _ in range(4):
            page.evaluate("()=>{const h=document.getElementById('ot-home');"
                          "if(h)h.click();}")
            page.wait_for_timeout(600)
            _new(page)
        page.set_viewport_size({"width": 520, "height": 670})
        page.wait_for_timeout(700)
        assert page.evaluate("""()=>{const t=document.querySelector(
          '#top-tabstrip .on, #top-tabstrip [aria-selected="true"]'),
          s=document.getElementById('top-tabstrip');
          const a=t.getBoundingClientRect(),b=s.getBoundingClientRect();
          return a.left>=b.left-2&&a.left<b.right-20;}""")
        assert errors == []
    finally:
        ctx.close()


def test_the_slide_sorters_close_is_on_a_small_window(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site, width=1000, height=600)
    try:
        _new(page)
        page.evaluate("()=>document.getElementById('vw-sorter').click()")
        page.wait_for_selector("#deck-overview")
        assert page.evaluate("""()=>[...document.querySelectorAll(
          '.ovw-head button,.ovw-head input')].every(e=>{
          const r=e.getBoundingClientRect();
          return r.left>=0&&r.right<=innerWidth;})""")
        assert errors == []
    finally:
        ctx.close()


def test_letters_typed_over_the_double_click_menu_start_a_box(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _new(page)
        box = page.evaluate(BOX, "#deck-stage>.slide")
        page.mouse.dblclick((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
        page.wait_for_timeout(500)
        page.keyboard.type("Rough guess")
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
        texts = page.evaluate("()=>[...document.querySelectorAll("
                              "'#deck-stage .an-tx')].map(e=>e.innerText)")
        assert any(t.strip() == "Rough guess" for t in texts), texts
        assert errors == []
    finally:
        ctx.close()


def test_a_note_taken_over_the_graph_is_seen(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _notes(page)
        _press(page, "#deck-notes .jn-take-in")
        page.keyboard.type("First")
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
        _press(page, "#jn-vw-graph", 800)
        _press(page, "#jn-new-note", 600)
        assert page.evaluate(SEEN, ".jn-take .jn-ed-body")
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
        assert page.evaluate(BOX, ".jn-take") is None
        assert errors == []
    finally:
        ctx.close()


def test_the_first_press_on_close_shuts_a_note_whose_field_was_typed_in(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _notes(page)
        _press(page, "#deck-notes .jn-take-in")
        page.keyboard.type("First")
        page.evaluate("()=>document.getElementById('rbn-tab-images').click()")
        page.wait_for_timeout(300)
        _press(page, "#jn-ins-field")
        page.keyboard.type("Status")
        _press(page, ".jn-fieldask .jn-fa-add")
        _press(page, ".jn-ed .jn-prop-in")
        page.keyboard.type("Open")
        _press(page, ".jn-ed .jn-close", 700)
        assert page.evaluate(
            "()=>document.querySelectorAll('.jn-ed').length") == 0
        assert errors == []
    finally:
        ctx.close()


def test_homes_preview_goes_when_the_file_is_opened(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _new(page)
        page.evaluate("()=>document.getElementById('ot-home').click()")
        page.wait_for_timeout(900)
        box = page.evaluate(BOX, ".recent-i")
        page.mouse.move(box[0] + 40, box[1] + 5)
        page.mouse.move(box[0] + 60, (box[1] + box[3]) / 2)
        page.wait_for_function(
            "()=>{const c=document.querySelector('.pv-card');"
            "return !!c&&!c.hidden;}", timeout=6000)
        page.mouse.click(box[0] + 60, (box[1] + box[3]) / 2)
        page.wait_for_timeout(900)
        assert page.evaluate("()=>document.querySelector('.pv-card').hidden")
        assert errors == []
    finally:
        ctx.close()


TABS_IN_REACH = """()=>[...document.querySelectorAll('.pane-tab')]
  .filter(t=>t.getClientRects().length).map(t=>{
    const r=t.getBoundingClientRect(),
      e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
    return !!e&&e.closest('.pane-tab')===t;})"""


def test_the_side_tabs_stand_behind_a_dialog(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _new(page)
        page.evaluate("()=>document.getElementById('rbn-tab-text').click()")
        page.wait_for_timeout(500)
        page.evaluate("()=>document.getElementById('rbn-tab-lbrefs').click()")
        page.wait_for_timeout(500)
        tabs = page.evaluate(TABS_IN_REACH)
        assert tabs and all(tabs), tabs
        page.evaluate("""()=>[...document.querySelectorAll(
          '#edit-tools button')].find(b=>/^Add\\s+reference/.test(
          b.innerText.trim())).click()""")
        page.wait_for_timeout(700)
        assert not any(page.evaluate(TABS_IN_REACH))
        page.keyboard.press("Escape")
        page.wait_for_timeout(900)
        assert page.evaluate(TABS_IN_REACH) == tabs
        assert errors == []
    finally:
        ctx.close()


def test_the_list_of_guides_shows_every_guide(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site, width=1300, height=660)
    try:
        _side(page, "pres")
        page.evaluate("()=>document.getElementById('welcome-guides').click()")
        page.wait_for_timeout(400)
        got = page.evaluate("""()=>{const m=document.getElementById(
          'gd-list'),r=m.getBoundingClientRect(),b=document.getElementById(
          'welcome-guides').getBoundingClientRect();
          return [m.querySelectorAll('[data-guide]').length,
            [...m.querySelectorAll('[data-guide]')].filter(e=>
              e.getBoundingClientRect().bottom<=innerHeight).length,
            r.top>=0&&r.bottom<=innerHeight&&r.right<=innerWidth,
            r.left>=b.right||r.right<=b.left];}""")
        assert got[0] == got[1] and got[2] and got[3], got
        assert errors == []
    finally:
        ctx.close()


def test_animations_off_is_said_in_the_presenter_window_only(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _new(page)
        with ctx.expect_page(timeout=10000) as pi:
            page.evaluate("()=>document.getElementById('pl-presenter')"
                          ".click()")
        pop = pi.value
        pop.wait_for_load_state()
        page.bring_to_front()
        page.evaluate("()=>document.getElementById('dc-play').click()")
        page.wait_for_timeout(900)
        said = "()=>{const e=document.getElementById('jvp-anims');" \
               "return e.getClientRects().length?e.textContent:'';}"
        assert pop.evaluate(said) == ""
        page.keyboard.press("a")
        page.wait_for_timeout(400)
        assert pop.evaluate(said) == "Animations off"
        assert "Animations off" not in page.evaluate(
            "()=>document.body.innerText")
        page.keyboard.press("a")
        page.wait_for_timeout(400)
        assert pop.evaluate(said) == ""
        assert errors == []
    finally:
        ctx.close()


def test_the_last_font_in_a_logbooks_list_can_be_reached(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site, width=900, height=600)
    try:
        _new(page, "log")
        page.evaluate("()=>document.getElementById('rbn-tab-design').click()")
        page.wait_for_timeout(300)
        page.evaluate("()=>document.getElementById('lb-font').click()")
        page.wait_for_timeout(300)
        got = page.evaluate("""()=>{const m=document.getElementById(
          'lb-font-menu');m.scrollTop=1e5;
          const r=m.lastElementChild.getBoundingClientRect();
          return [r.top,r.bottom,innerHeight];}""")
        assert 0 < got[0] and got[1] <= got[2], got
        assert errors == []
    finally:
        ctx.close()


def test_pop_ups_keep_their_buttons_on_a_phone(chromium, site):  # noqa: F811
    """At a phone's width: Print check's Close, the video size and the
    Style system's controls all inside the window, and the menus of Apply
    to slides wide enough to read."""
    ctx, page, errors = _open(chromium, site, width=390, height=800)
    right = """s=>{const e=document.querySelector(s),
      r=e.getBoundingClientRect();
      return r.width>0&&r.left>=0&&r.right<=innerWidth;}"""
    try:
        _new(page)

        def press(sel):
            page.evaluate("s=>document.querySelector(s).click()", sel)
            page.wait_for_timeout(500)

        press("#vw-preflight")
        assert page.evaluate(right, "#pf-ov-close")
        press("#pf-ov-close")
        press("#pr-video")
        assert page.evaluate(right, "#ask-r1")
        press("#ask-cancel")
        press("#anim-rule")
        assert page.evaluate("""()=>document.querySelector('.anr-fx')
            .getBoundingClientRect().width""") > 60
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        press("#dsg-design-btn")
        assert page.evaluate("""()=>document.querySelector('.dg-body')
            .getBoundingClientRect().width""") > 300
        assert errors == []
    finally:
        ctx.close()
