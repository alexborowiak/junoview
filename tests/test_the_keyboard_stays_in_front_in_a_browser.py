"""The keyboard stays with the window or menu that is in front.

Tab goes round an open sheet or menu and never to what it covers, Escape
gives the keyboard back to the control it came from, and the arrows move
through an open menu instead of moving what is selected behind it.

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

IN = "s=>!!document.activeElement.closest(s)"
AT = "()=>document.activeElement.id"


def _by_key(page, tab: str, sel: str) -> None:
    page.evaluate("t=>document.getElementById('rbn-tab-'+t).click()", tab)
    page.wait_for_timeout(400)
    page.evaluate("s=>document.querySelector(s).focus()", sel)
    page.keyboard.press("Enter")
    page.wait_for_timeout(600)


@pytest.mark.parametrize(("tab", "button", "sheet"), [
    ("home", "dsg-design-btn", "#deck-design"),
    ("home", "hm-history", "#deck-history"),
    ("home", "hm-reuse", "#rs-dlg"),
    ("text", "dsg-sets", "#ss-dlg"),
    ("design", "dsg-tidy", "#tidy-ov"),
])
def test_tab_stays_in_a_sheet_and_escape_gives_the_keyboard_back(
        chromium, site, tab, button, sheet):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _new(page)
        _by_key(page, tab, "#" + button)
        for key in ("Tab", "Tab", "Tab", "Tab", "Shift+Tab", "Shift+Tab",
                    "Shift+Tab", "Shift+Tab", "Shift+Tab", "Shift+Tab"):
            page.keyboard.press(key)
            page.wait_for_timeout(40)
            assert page.evaluate(IN, sheet), key
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
        assert page.evaluate(AT) == button
        assert errors == []
    finally:
        ctx.close()


def test_tab_goes_round_a_menu_and_its_button(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _new(page)
        _by_key(page, "design", "#dsg-layout")
        seen = []
        for _ in range(6):
            page.keyboard.press("Tab")
            page.wait_for_timeout(40)
            seen.append("button" if page.evaluate(AT) == "dsg-layout"
                        else "menu" if page.evaluate(IN, "#deck-layout-pop")
                        else "out")
        assert seen == ["menu", "menu", "button"] * 2, seen
        assert errors == []
    finally:
        ctx.close()


def test_the_arrows_move_through_a_right_click_menu_not_the_object(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _new(page)
        box = page.evaluate(
            "()=>{const r=document.querySelector('#deck-stage>.slide')"
            ".getBoundingClientRect();return [r.x,r.y,r.width,r.height];}")
        x, y = box[0] + box[2] * .5, box[1] + box[3] * .4
        page.mouse.dblclick(x, y)
        page.wait_for_timeout(400)
        page.keyboard.type("Rainfall")
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        spot = page.evaluate(
            "()=>{const r=document.querySelector('#deck-stage .an-tx')"
            ".getBoundingClientRect();"
            "return [r.x+r.width/2,r.y+r.height/2];}")
        where = ("()=>JSON.stringify(SemApp.deckPres().slides[0].annots"
                 ".map(a=>[a.x,a.y]))")
        before = page.evaluate(where)
        page.mouse.click(spot[0], spot[1], button="right")
        page.wait_for_timeout(400)
        page.keyboard.press("ArrowDown")
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(200)
        assert page.evaluate(IN, "#canvas-menu")
        assert page.evaluate(where) == before
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        assert not page.evaluate("()=>!!document.getElementById("
                                 "'canvas-menu')")
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(300)
        assert page.evaluate(where) != before
        assert errors == []
    finally:
        ctx.close()


def test_escape_takes_an_embeds_own_marks_out_of_a_note(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _side(page, "notes")
        page.evaluate("()=>document.getElementById('welcome-newnotes')"
                      ".click()")
        page.wait_for_selector("#ask-dlg:not([hidden])", timeout=20000)
        page.keyboard.press("Enter")
        page.wait_for_selector("#deck-notes .jn-take-in", timeout=20000)
        page.wait_for_timeout(600)
        page.evaluate("()=>document.getElementById('jn-new-note').click()")
        page.wait_for_timeout(500)
        page.keyboard.type("Hello ")
        for button in ("Embed", "Link to note"):
            page.evaluate("()=>document.getElementById('rbn-tab-images')"
                          ".click()")
            page.wait_for_timeout(300)
            page.evaluate("t=>[...document.querySelectorAll("
                          "'#edit-tools button')].find(b=>"
                          "b.innerText.replace(/\\s+/g,' ').trim()===t)"
                          ".click()", button)
            page.wait_for_timeout(400)
            assert page.evaluate("()=>!!document.querySelector('.jn-ac')")
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
            assert page.evaluate(
                "()=>[...document.querySelectorAll('.jn-ed-body')].find("
                "e=>e.offsetWidth).innerText.trim()") == "Hello", button
        assert errors == []
    finally:
        ctx.close()


def _example(page) -> None:
    page.evaluate("()=>document.getElementById('welcome-side-nb').click()")
    page.wait_for_timeout(300)
    page.evaluate("()=>[...document.querySelectorAll('#welcome a')]"
                  ".find(b=>b.innerText.trim()==='Example').click()")
    page.wait_for_selector(".nbshell .card", timeout=60000)
    page.wait_for_timeout(1500)


def test_the_readers_menus_and_find_keep_the_keyboard(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _example(page)
        page.evaluate("()=>document.getElementById('ab-export').focus()")
        page.keyboard.press("Enter")
        page.wait_for_timeout(300)
        seen = []
        for key in ("ArrowDown", "ArrowDown", "Tab", "Tab"):
            page.keyboard.press(key)
            page.wait_for_timeout(40)
            seen.append(page.evaluate(AT))
        assert seen == ["vx-html", "vx-print", "ab-export", "vx-html"]
        page.keyboard.press("Escape")
        page.evaluate("()=>document.getElementById('doc-find').click()")
        page.keyboard.press("Tab")
        assert page.evaluate(AT) == "docfind-prev"
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        assert page.evaluate("()=>document.getElementById('docfind').hidden")
        assert page.evaluate(AT) == "doc-find"
        assert errors == []
    finally:
        ctx.close()


def test_a_dark_page_prints_in_the_light_colours_and_comes_back(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _example(page)
        theme = ("()=>[...document.body.classList].filter(c=>"
                 "c==='light'||c.startsWith('th-')).sort().join(' ')")
        page.evaluate("()=>{document.body.classList.remove('light',"
                      "'th-paper');document.body.classList.add('th-ink')}")
        page.evaluate("()=>window.dispatchEvent(new Event('beforeprint'))")
        assert page.evaluate(theme) == "light"
        page.evaluate("()=>window.dispatchEvent(new Event('afterprint'))")
        assert page.evaluate(theme) == "th-ink"
        assert errors == []
    finally:
        ctx.close()


def test_the_freehand_reminder_never_pushes_present_off_the_row(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        page.set_viewport_size({"width": 1024, "height": 640})
        _new(page)
        page.evaluate("()=>document.getElementById('rbn-tab-images').click()")
        page.wait_for_timeout(300)
        page.evaluate("()=>document.querySelector('[data-tool=\"draw\"]')"
                      ".click()")
        page.wait_for_timeout(300)
        for tab in ("lbrefs", "home", "design"):
            page.evaluate("t=>document.getElementById('rbn-tab-'+t).click()",
                          tab)
            page.wait_for_timeout(400)
            assert page.evaluate(
                "()=>document.getElementById('rbn-fold')"
                ".getBoundingClientRect().right<=innerWidth"), tab
        assert errors == []
    finally:
        ctx.close()


def test_each_equation_key_is_one_tab_stop(chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _new(page)
        page.evaluate("()=>document.getElementById('dc-maths').click()")
        ready = page.evaluate("""async()=>{
          for(let i=0;i<60;i++){
            const m=[...document.querySelectorAll('#eq-pal mjx-container')];
            if(m.length&&m.every(e=>e.tabIndex<0)) return true;
            await new Promise(r=>setTimeout(r,250));}
          return document.querySelectorAll('#eq-pal mjx-container').length
            ?false:null;}""")
        if ready is None:
            pytest.skip("the maths could not be fetched")
        assert ready
        assert errors == []
    finally:
        ctx.close()


@pytest.mark.parametrize("side", [False, True])
def test_the_story_strip_ends_where_a_pane_or_the_side_ribbon_begins(
        chromium, site, side):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _new(page)
        page.evaluate("""s=>{
          if(s) document.getElementById('vw-side').click();
          document.getElementById('rbn-tab-animation').click();
          document.getElementById('anim-story').click();
          document.getElementById('anim-layers').click();}""", side)
        page.wait_for_timeout(900)
        row, pane, ribbon = page.evaluate("""()=>[
          document.querySelector('.story-row').getBoundingClientRect().right,
          Math.min(...[...document.querySelectorAll('.selpane')]
            .filter(p=>p.getClientRects().length)
            .map(p=>p.getBoundingClientRect().left)),
          document.getElementById('edit-tools').getBoundingClientRect().left]""")
        assert row <= pane
        if side:
            assert row <= ribbon
        assert errors == []
    finally:
        ctx.close()


def test_the_page_number_menu_stays_inside_a_narrow_window(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        page.set_viewport_size({"width": 1100, "height": 760})
        _new(page, "log")
        _by_key(page, "lblayout", "#lb-pnum")
        assert page.evaluate(
            "()=>{const r=document.getElementById('lb-pnum-menu')"
            ".getBoundingClientRect();"
            "return r.width>0&&r.left>=0&&r.right<=innerWidth}")
        assert errors == []
    finally:
        ctx.close()


def test_all_tabs_opens_the_file_picked_and_stays_in_the_window(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        page.set_viewport_size({"width": 760, "height": 240})
        for kind in ("pres", "log", "star", "pres", "log", "star"):
            _new(page, kind)
            page.evaluate("()=>document.getElementById('ot-home').click()")
            page.wait_for_timeout(500)
        page.evaluate("()=>document.getElementById('ot-all').click()")
        page.wait_for_timeout(300)
        box = ("()=>{const m=document.querySelector('.tm-menu')"
               ".getBoundingClientRect(),"
               "a=document.activeElement.getBoundingClientRect();"
               "return a.height>0&&a.top>=m.top&&a.bottom<=m.bottom"
               "&&m.bottom<=innerHeight}")
        assert page.evaluate(box)
        page.keyboard.press("ArrowUp")
        assert page.evaluate(box)
        name = page.evaluate("()=>document.activeElement.title")
        assert name
        page.keyboard.press("Enter")
        page.wait_for_timeout(2500)
        assert name == page.evaluate(
            "()=>(t=>t&&(t.getAttribute('data-t')||t.textContent).trim())("
            "document.querySelector('.top-pres-tab.current .tab-t'))")
        assert errors == []
    finally:
        ctx.close()


def test_a_starboards_images_and_diagram_say_board(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _new(page, "star")
        page.evaluate("()=>document.getElementById('hm-images').click()")
        page.wait_for_timeout(300)
        page.evaluate("()=>document.querySelector('#imgpane .jv-q').click()")
        page.wait_for_timeout(300)
        said = page.evaluate(
            "()=>document.getElementById('imgpane').innerText"
            "+document.querySelector('.jv-qpop').innerText")
        assert "None on this board." in said
        assert "slide" not in said.lower()
        page.keyboard.press("Escape")
        page.evaluate("()=>document.getElementById('dc-diagram').click()")
        page.wait_for_timeout(500)
        said = page.evaluate(
            "()=>document.getElementById('dgm-dlg').innerText")
        assert "On the board" in said
        assert errors == []
    finally:
        ctx.close()


def test_escape_in_the_speaker_notes_gives_the_keys_to_the_slide(
        chromium, site):  # noqa: F811
    ctx, page, errors = _open(chromium, site)
    try:
        _new(page)
        page.evaluate("document.querySelector('#notes-btn').click()")
        page.wait_for_timeout(400)
        page.keyboard.type("say this")
        notes = "SemApp.deckPres().slides[0].notes || ''"
        assert page.evaluate(notes) == "say this"
        page.keyboard.press("Escape")
        assert page.evaluate("document.activeElement.id") != "np-notes"
        page.keyboard.press("Control+z")
        page.wait_for_timeout(200)
        assert page.evaluate(notes) == ""
        assert errors == []
    finally:
        ctx.close()
