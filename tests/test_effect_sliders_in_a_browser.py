"""Effect sliders in a browser: the Shadow menu's Colour and Opacity.

Checks that the picker opened for a field keeps the menu under it, that a
focused menu button never deletes or nudges, and that a drag, a held key
or a typed number is one Ctrl+Z step that lands on the object it was made
for.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json
import os
import re
import threading
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState

SLIDES = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "rect", "x": 10, "y": 30, "w": 20, "h": 20, "fill": 1,
     "fillc": "#ffffff", "shadow": "soft"},
    {"k": "rect", "x": 50, "y": 30, "w": 20, "h": 20, "fill": 1,
     "fillc": "#ffffff"}]}]
SOFT_RECT, BARE_RECT = 0, 1
SOFT = {"ang": 90, "d": 3, "b": 10}


@pytest.fixture(scope="module")
def browser():
    if not os.environ.get("JUNOVIEW_BROWSER_TESTS"):
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1")
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    try:
        b = pw.chromium.launch()
        yield b
        b.close()
    finally:
        pw.stop()


@pytest.fixture
def pg(browser, tmp_path, request):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": SLIDES}]),
         "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    w = getattr(request, "param", 1300)
    ctx = browser.new_context(viewport={"width": w, "height": 900})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    page = ctx.new_page()
    errs: list = []
    warns: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: warns.append(str(m.text)))
    page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}",
              wait_until="load")
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    page.evaluate("SemApp.deckChoose('talk')")
    page.wait_for_selector(".annot-layer .an-item")
    page.wait_for_timeout(500)
    try:
        yield page
        assert errs == [], errs
        assert not [m for m in warns if "governed by nothing" in m], warns
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _centre(pg, i):
    return pg.evaluate(
        "(i=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", i)


def _select(pg, i):
    pg.mouse.click(*_centre(pg, i))
    pg.wait_for_timeout(300)


def _tab(pg, name):
    pg.evaluate(f"document.querySelector('.rbn-tab[data-tab={name}]').click()")
    pg.wait_for_timeout(350)


def _shadow_menu(pg, i=SOFT_RECT):
    _select(pg, i)
    _tab(pg, "style")
    pg.click("#fmt-shd")
    pg.wait_for_timeout(200)
    assert _shown(pg, "#fmt-shd-menu")


def _shown(pg, sel):
    return pg.evaluate(
        "(s=>{const e=document.querySelector(s);"
        "return !!e&&!!e.getClientRects().length})", sel)


def _shadow(pg, i=SOFT_RECT):
    return pg.evaluate("SemApp.deckAnnots()")[i].get("shadow")


def _box_shadow(pg, i=SOFT_RECT):
    return pg.evaluate(
        "(i=>getComputedStyle(document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]')).boxShadow)", i)


def _alpha(css):
    m = re.search(r"rgba?\(\s*\d+,\s*\d+,\s*\d+(?:,\s*([\d.]+))?\)", css)
    assert m, css
    return float(m.group(1) or 1)


def _focus_id(pg):
    return pg.evaluate("document.activeElement&&document.activeElement.id")


def _undo(pg):
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(250)


def _row_state(pg):
    return pg.evaluate("""(()=>{const b=document.getElementById('edit-tools');
      return {over:b.scrollWidth>b.clientWidth+1,
        folded:[...b.querySelectorAll('.rbn-grp.rbn-folded')]
          .filter(g=>g.getClientRects().length).length}})()""")


def _near(got, want, tol=1e-6):
    assert isinstance(got, dict), got
    assert set(got) == set(want), (got, want)
    for k, v in want.items():
        if isinstance(v, str):
            assert got[k] == v, (k, got, want)
        else:
            assert abs(got[k] - v) <= tol, (k, got, want)


def test_the_block_is_there(pg):
    _shadow_menu(pg)
    for sel in (".shd-opts", "#fmt-shd-col", "#fmt-shd-op", "#fmt-shd-op-n"):
        assert _shown(pg, sel), sel
    assert not _shown(pg, ".shd-none")
    assert pg.evaluate("document.querySelector('.shd-colname').textContent") \
        == "Black"
    assert pg.input_value("#fmt-shd-op") == "45"
    assert pg.input_value("#fmt-shd-op-n") == "45"
    # buttons are words plus a picture: the swatch and the colour's name
    assert pg.evaluate("document.querySelector('#fmt-shd-col .shd-colsw')"
                       ".getClientRects().length") == 1
    # the menu holds the rows without a sideways scroll
    assert pg.evaluate("(()=>{const m=document.getElementById('fmt-shd-menu');"
                       "return m.scrollWidth<=m.clientWidth})()")


def test_a_deck_colour_keeps_the_menu_and_is_one_step(pg):
    _shadow_menu(pg)
    pg.click("#fmt-shd-col")
    pg.wait_for_timeout(200)
    assert _shown(pg, "#color-pop") and _shown(pg, "#color-pop .cp-tokrow")
    assert not _shown(pg, "#color-pop .cp-arow")
    assert _shown(pg, "#fmt-shd-menu")
    assert pg.evaluate("document.getElementById('cp-head').textContent") \
        == "Shadow colour"
    chip = "#color-pop .cp-tok[data-c='@accent']"
    rgb = pg.evaluate(f"getComputedStyle(document.querySelector(\"{chip}\"))"
                      ".backgroundColor")
    rgb = re.search(r"(\d+), (\d+), (\d+)", rgb).group(0)
    pg.click(chip)
    pg.wait_for_timeout(250)
    _near(_shadow(pg), {**SOFT, "a": 0.45, "c": "@accent"})
    assert rgb in _box_shadow(pg)
    assert not _shown(pg, "#color-pop")
    assert _shown(pg, "#fmt-shd-menu")
    assert pg.evaluate("document.querySelector('.shd-colname').textContent") \
        == "Accent"
    # read aloud, the button names what it sets as well as the colour
    assert pg.get_attribute("#fmt-shd-col", "aria-label") \
        == "Shadow colour: Accent"
    assert _focus_id(pg) == "fmt-shd-col"
    _undo(pg)
    assert _shadow(pg) == "soft"


def test_apply_keeps_the_menu(pg):
    _shadow_menu(pg)
    pg.click("#fmt-shd-col")
    pg.fill("#cp-hex", "#ff0000")
    pg.click("#cp-apply")
    pg.wait_for_timeout(250)
    sh = _shadow(pg)
    assert sh["c"] == "#ff0000"
    assert not _shown(pg, "#color-pop")
    assert _shown(pg, "#fmt-shd-menu")
    assert "255, 0, 0" in _box_shadow(pg)
    assert pg.evaluate("document.querySelector('.shd-colname').textContent") \
        == "#FF0000"


def test_escape_puts_the_colour_back(pg):
    _shadow_menu(pg)
    pg.click("#fmt-shd-col")
    pg.fill("#cp-hex", "#00ff00")
    pg.wait_for_timeout(200)
    assert "0, 255, 0" in _box_shadow(pg)          # the preview
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    assert _shadow(pg) == "soft"
    assert "0, 255, 0" not in _box_shadow(pg)
    assert not _shown(pg, "#color-pop") and _shown(pg, "#fmt-shd-menu")
    assert _focus_id(pg) == "fmt-shd-col"


# a preview is put back before anything else acts --------

def _free_point(pg, idx=None):
    """A point on the slide that nothing covers: inside object `idx`, or
    on the bare page when `idx` is None. The picker stands over the page
    beside the menu, so a centre may be under it."""
    pt = pg.evaluate("""(idx=>{
      const box=(idx==null?document.querySelector('.slide')
        :document.querySelector('.annot-layer .an-item[data-idx="'+idx+'"]'))
        .getBoundingClientRect();
      for(let fy=0.15;fy<0.9;fy+=0.1) for(let fx=0.1;fx<0.95;fx+=0.05){
        const x=box.x+box.width*fx,y=box.y+box.height*fy;
        const e=document.elementFromPoint(x,y);
        if(!e||e.closest('#color-pop,.sh-menu,#edit-tools')) continue;
        const it=e.closest('.an-item');
        if(idx==null?(!it&&!!e.closest('.slide'))
           :(!!it&&it.getAttribute('data-idx')===String(idx))) return [x,y];
      }
      return null;})""", idx)
    assert pt, f"no uncovered point for {idx}"
    return pt


def _preview_green(pg):
    _shadow_menu(pg)
    pg.click("#fmt-shd-col")
    pg.wait_for_timeout(200)
    pg.fill("#cp-hex", "#00ff00")
    pg.wait_for_timeout(200)
    assert "0, 255, 0" in _box_shadow(pg)          # the preview, on the page


def test_a_press_on_another_object_puts_the_preview_back(pg):
    before = pg.evaluate("SemApp.deckAnnots()")
    _preview_green(pg)
    pg.mouse.click(*_free_point(pg, BARE_RECT))
    pg.wait_for_timeout(400)
    ann = pg.evaluate("SemApp.deckAnnots()")
    # the pressed object is itself, the previewed one as it was
    assert ann[BARE_RECT] == before[BARE_RECT]
    assert ann[SOFT_RECT] == before[SOFT_RECT]
    assert "0, 255, 0" not in _box_shadow(pg)
    assert not _shown(pg, "#color-pop")
    # ...and the press did what a press does: it selected that object
    assert pg.evaluate("document.querySelector('.annot-layer .an-item"
                       "[data-idx=\"1\"]').classList.contains('sel')")
    _undo(pg)
    assert pg.evaluate("SemApp.deckAnnots()") == before


def test_a_press_on_the_page_puts_the_preview_back(pg):
    before = pg.evaluate("SemApp.deckAnnots()")
    _preview_green(pg)
    pg.mouse.click(*_free_point(pg))
    pg.wait_for_timeout(400)
    assert pg.evaluate("SemApp.deckAnnots()") == before
    assert "0, 255, 0" not in _box_shadow(pg)
    assert not _shown(pg, "#color-pop")


@pytest.mark.parametrize("how", ["mouse", "keyboard"])
def test_a_preset_chosen_over_a_preview_sticks(pg, how):
    _preview_green(pg)
    hard = "#fmt-shd-menu [data-shd=hard]"
    if how == "mouse":
        pg.click(hard)
    else:
        pg.focus(hard)
        pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert _shadow(pg) == "hard"
    assert "0, 255, 0" not in _box_shadow(pg)
    assert not _shown(pg, "#color-pop")
    # one step, and it goes back to the shadow before the preview
    _select(pg, SOFT_RECT)
    _undo(pg)
    assert _shadow(pg) == "soft"


@pytest.mark.parametrize("pg", [1300, 1100], indirect=True)
def test_the_picker_stands_beside_the_menu(pg):
    _shadow_menu(pg)
    assert pg.get_attribute("#fmt-shd-col", "aria-expanded") == "false"
    assert pg.get_attribute("#fmt-shd-col", "aria-label") \
        == "Shadow colour: Black"
    pg.click("#fmt-shd-col")
    pg.wait_for_timeout(200)
    geo = pg.evaluate("""(()=>{const R=s=>{const r=document.querySelector(s)
        .getBoundingClientRect();return [r.left,r.top,r.right,r.bottom];};
      return {pop:R('#color-pop'),menu:R('#fmt-shd-menu'),
        btn:R('#fmt-shd-col'),w:innerWidth,h:innerHeight};})()""")
    p, m, b = geo["pop"], geo["menu"], geo["btn"]
    # clear of the menu, so every row under the Colour button shows
    assert p[2] <= m[0] or p[0] >= m[2], geo
    assert p[0] >= 0 and p[2] <= geo["w"] and p[1] >= 0 \
        and p[3] <= geo["h"], geo
    assert abs(p[1] - b[1]) < 1, geo                  # level with the button
    assert pg.evaluate("(()=>{const r=document.getElementById('fmt-shd-op')"
                       ".getBoundingClientRect();const e=document"
                       ".elementFromPoint(r.x+r.width/2,r.y+r.height/2);"
                       "return e&&e.id})()") == "fmt-shd-op"
    # a screen reader is told the picker is open, then shut
    assert pg.get_attribute("#fmt-shd-col", "aria-expanded") == "true"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert pg.get_attribute("#fmt-shd-col", "aria-expanded") == "false"


def test_delete_on_a_menu_button_deletes_nothing(pg):
    _shadow_menu(pg)
    pg.click("#fmt-shd-col")
    pg.click("#color-pop .cp-tok[data-c='@accent']")
    pg.wait_for_timeout(250)
    x0 = pg.evaluate("SemApp.deckAnnots()")[SOFT_RECT]["x"]
    n0 = len(pg.evaluate("SemApp.deckAnnots()"))
    pg.focus("#fmt-shd-col")
    pg.keyboard.press("Delete")
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("Backspace")
    pg.wait_for_timeout(450)
    ann = pg.evaluate("SemApp.deckAnnots()")
    assert len(ann) == n0 and ann[SOFT_RECT]["x"] == x0
    # ...and Ctrl+Z from the same focus still undoes
    assert _focus_id(pg) == "fmt-shd-col"
    _undo(pg)
    assert _shadow(pg) == "soft"


def test_an_opacity_drag_previews_and_is_one_step(pg):
    _shadow_menu(pg)
    pg.evaluate("document.getElementById('fmt-shd-op')._probe=1")
    r = pg.evaluate("(()=>{const b=document.getElementById('fmt-shd-op')"
                    ".getBoundingClientRect();return [b.x,b.y,b.width,"
                    "b.height]})()")
    x, y, w, h = r
    thumb = x + 8 + (w - 16) * 0.45
    pg.mouse.move(thumb, y + h / 2)
    pg.mouse.down()
    end = x + 8 + (w - 16) * 0.8
    pg.mouse.move(end, y + h / 2, steps=10)
    pg.wait_for_timeout(150)
    assert _alpha(_box_shadow(pg)) > 0.7               # mid-drag, on the page
    assert _shadow(pg) != "soft"                       # a preview in the model
    pg.mouse.up()
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.getElementById('fmt-shd-op')._probe") == 1
    v = int(pg.input_value("#fmt-shd-op"))
    assert v >= 70
    sh = _shadow(pg)
    _near(sh, {**SOFT, "a": v / 100})
    assert pg.input_value("#fmt-shd-op-n") == str(v)
    assert _focus_id(pg) == "fmt-shd-op"
    _undo(pg)
    assert _shadow(pg) == "soft"
    assert pg.input_value("#fmt-shd-op") == "45"


def test_a_held_key_is_one_step(pg):
    _shadow_menu(pg)
    x0 = pg.evaluate("SemApp.deckAnnots()")[SOFT_RECT]["x"]
    pg.focus("#fmt-shd-op")
    for _ in range(20):
        pg.keyboard.down("ArrowRight")
    pg.keyboard.up("ArrowRight")
    pg.wait_for_timeout(300)
    sh = _shadow(pg)
    _near(sh, {**SOFT, "a": 0.65})
    assert pg.evaluate("SemApp.deckAnnots()")[SOFT_RECT]["x"] == x0
    assert pg.input_value("#fmt-shd-op-n") == "65"
    _undo(pg)
    assert _shadow(pg) == "soft"
    assert pg.input_value("#fmt-shd-op") == "45"


def test_an_emptied_number_commits_nothing(pg):
    _shadow_menu(pg)
    pg.click("#fmt-shd-op-n")
    pg.keyboard.press("Control+a")
    pg.keyboard.press("Backspace")
    pg.wait_for_timeout(150)
    assert _shadow(pg) == "soft"
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(250)
    assert _shadow(pg) == "soft"
    assert pg.input_value("#fmt-shd-op-n") == "45"


def test_a_typed_value_lands_on_the_object_it_was_typed_for(pg):
    _shadow_menu(pg)
    pg.click("#fmt-shd-op-n")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("30")
    pg.wait_for_timeout(150)
    _select(pg, BARE_RECT)                      # no Enter: a press elsewhere
    ann = pg.evaluate("SemApp.deckAnnots()")
    _near(ann[SOFT_RECT]["shadow"], {**SOFT, "a": 0.3})
    assert "shadow" not in ann[BARE_RECT]
    _select(pg, SOFT_RECT)
    _undo(pg)
    assert _shadow(pg) == "soft"
    assert "shadow" not in pg.evaluate("SemApp.deckAnnots()")[BARE_RECT]


def test_escape_while_typing_is_still_a_step(pg):
    _shadow_menu(pg)
    pg.click("#fmt-shd-op-n")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("60")
    pg.wait_for_timeout(150)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert not _shown(pg, "#fmt-shd-menu")
    _near(_shadow(pg), {**SOFT, "a": 0.6})
    _undo(pg)
    assert _shadow(pg) == "soft"


def test_with_no_shadow_an_option_starts_from_soft(pg):
    _shadow_menu(pg, BARE_RECT)
    assert _shown(pg, ".shd-none")
    assert pg.evaluate("document.querySelector('.shd-none').textContent") \
        == "No shadow yet: changing a shadow option below starts from Soft."
    pg.fill("#fmt-shd-op-n", "20")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert _shadow(pg, BARE_RECT) == {"ang": 90, "d": 3, "b": 10, "a": 0.2}
    assert not _shown(pg, ".shd-none")
    _undo(pg)
    assert "shadow" not in pg.evaluate("SemApp.deckAnnots()")[BARE_RECT]


def _contrast(fg, bg):
    def lum(rgb):
        out = []
        for c in rgb:
            c = c / 255
            out.append(c / 12.92 if c <= 0.03928
                       else ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]
    a, b = lum(fg), lum(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def _over(fg, bg):
    """fg (r,g,b,a) laid on an opaque bg"""
    a = fg[3]
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3))


@pytest.mark.parametrize("light", [False, True])
def test_the_block_reads_in_light_and_dark(pg, light):
    if light:
        pg.evaluate("document.body.classList.add('light')")
        pg.wait_for_timeout(200)
    _shadow_menu(pg)
    got = pg.evaluate("""(()=>{
      const rgba=s=>{const m=s.match(/[\\d.]+/g).map(Number);
        return [m[0],m[1],m[2],m.length>3?m[3]:1];};
      let e=document.getElementById('fmt-shd-menu'),bg=null;
      while(e){const c=rgba(getComputedStyle(e).backgroundColor);
        if(c[3]>0.95){bg=c;break;} e=e.parentElement;}
      const out={bg:bg,fg:{}};
      for(const s of ['.shd-opts .hd-lab','.shd-opts .fx-lab',
                      '.shd-colname','#fmt-shd-op-n','.shd-opts .fx-unit'])
        out.fg[s]=rgba(getComputedStyle(document.querySelector(s)).color);
      return out;})()""")
    bg = got["bg"]
    assert bg, got
    for sel, fg in got["fg"].items():
        ratio = _contrast(_over(fg, bg), bg)
        assert ratio >= 4.5, (light, sel, fg, bg, ratio)


def test_the_ribbon_is_unchanged(pg):
    _select(pg, SOFT_RECT)
    _tab(pg, "style")
    before = _row_state(pg)
    assert not before["over"]
    pg.click("#fmt-shd")
    pg.wait_for_timeout(200)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    after = _row_state(pg)
    assert not after["over"]
    assert after["folded"] == before["folded"]
