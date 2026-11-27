"""Picture corrections as sliders, driven.

Style > Corrections holds a slider and a typed number each for brightness,
contrast and colour saturation. The window opens with every row on the
first click, a drag previews on the canvas and is one step for Ctrl+Z, a
held key is one step and never moves the picture, a shadow keeps its place
beside the corrections, and the thumbnail, the print pages and the .pptx
all show them.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import threading
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState

#: a grey pixel: a picture needs bytes, not a good picture
PX = ("data:image/png;base64," + base64.b64encode(bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360606060000000050001a5f645"
    "400000000049454e44ae426082")).decode())

SLIDES = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "text", "x": 5, "y": 5, "w": 30, "text": "Words"},
    {"k": "image", "x": 40, "y": 55, "w": 15, "h": 15, "src": PX},
    {"k": "image", "x": 5, "y": 55, "w": 15, "h": 15, "src": PX,
     "pfx": {"c": 20}},
    {"k": "image", "x": 75, "y": 55, "w": 15, "h": 15, "src": PX,
     "shadow": "soft"},
    {"k": "flip", "x": 40, "y": 80, "w": 15, "h": 15, "fid": "fb1",
     "frames": [{"src": PX, "label": "First"},
                {"src": PX, "label": "Second"}]}]}]
TEXT, IMG, IMG2, SHD, FLIP = 0, 1, 2, 3, 4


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


def _serve(browser, root, deck, w=1300, notebook=False,
           ready="!!document.querySelector('.annot-layer .an-item')"):
    st = _AppState(root)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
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
    if notebook:
        page.wait_for_selector(".nbshell .card")
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    page.evaluate("n=>SemApp.deckChoose(n)", deck)
    page.wait_for_function(ready, timeout=20000)
    page.wait_for_timeout(500)
    try:
        yield page
        assert errs == [], errs
        assert not [m for m in warns if "governed by nothing" in m], warns
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


@pytest.fixture
def pg(browser, tmp_path, request):
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([{"name": "talk",
                                             "slides": SLIDES}]),
         "open": [], "recent": []}), encoding="utf-8")
    yield from _serve(browser, tmp_path, "talk",
                      getattr(request, "param", 1300))


#: the example notebook: a placed figure and a placed note frame
NB = (Path(__file__).resolve().parents[1] / "examples"
      / "example_climate_analysis.ipynb")
NOTE_REF = "cell:83402c05"          # one of its markdown cells
FIG, NOTE = 1, 2


@pytest.fixture
def nbpg(browser, tmp_path):
    nb = tmp_path / NB.name
    nb.write_bytes(NB.read_bytes())
    deck = {"name": "fig", "slides": [{"layout": "blank", "sid": "a",
        "annots": [
            {"k": "text", "x": 5, "y": 5, "w": 40, "text": "A figure"},
            {"k": "cell", "x": 45, "y": 25, "w": 40, "h": 40,
             "ref": f"{nb.stem}::clim_map", "part": "output"},
            # a note frame with corrections a multi-select drag can give it
            {"k": "cell", "x": 5, "y": 25, "w": 30, "h": 30,
             "ref": f"{nb.stem}::{NOTE_REF}", "part": "note",
             "pfx": {"c": -100}}]}]}
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([deck]), "open": [str(nb)],
         "recent": [str(nb)]}), encoding="utf-8")
    yield from _serve(
        browser, tmp_path, "fig", notebook=True,
        ready="!!document.querySelector('.annot-layer .an-item"
              "[data-idx=\"1\"] img[src^=\"data:\"]')")


def _centre(pg, i):
    return pg.evaluate(
        "(i=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", i)


def _select(pg, i, shift=False):
    if shift:
        pg.keyboard.down("Shift")
    pg.mouse.click(*_centre(pg, i))
    if shift:
        pg.keyboard.up("Shift")
    pg.wait_for_timeout(300)


def _tab(pg, name):
    pg.evaluate(f"document.querySelector('.rbn-tab[data-tab={name}]').click()")
    pg.wait_for_timeout(350)


def _shown(pg, sel):
    return pg.evaluate(
        "(s=>{const e=document.querySelector(s);"
        "return !!e&&!!e.getClientRects().length})", sel)


def _open(pg):
    """the Corrections door, really clicked, for what is selected"""
    _tab(pg, "style")
    pg.click("#fmt-pic")
    pg.wait_for_timeout(250)
    assert _shown(pg, "#fmt-pic-menu")


def _pic_menu(pg, i=IMG):
    _select(pg, i)
    _open(pg)


def _ann(pg, i=IMG):
    return pg.evaluate("SemApp.deckAnnots()")[i]


def _pfx(pg, i=IMG):
    return _ann(pg, i).get("pfx")


def _focus_id(pg):
    return pg.evaluate("document.activeElement&&document.activeElement.id")


def _undo(pg):
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)


def _redo(pg):
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(300)


def _filter(pg, i=IMG):
    """the computed filter on object i's picture"""
    return pg.evaluate(
        "(i=>getComputedStyle(document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"] img')).filter)", i)


def _amount(css, fn):
    m = re.search(fn + r"\(([\d.]+)\)", css)
    assert m, (fn, css)
    return float(m.group(1))


def _press_thumb(pg, rid, frac):
    """press a slider's thumb and drag it to `frac` of the track in ten
    steps, leaving the button down"""
    x, y, w, h, v, lo, hi = pg.evaluate(
        "(id=>{const e=document.getElementById(id),b=e.getBoundingClientRect();"
        "return [b.x,b.y,b.width,b.height,+e.value,+e.min,+e.max]})", rid)

    def at(f):
        return x + 8 + (w - 16) * f
    pg.mouse.move(at((v - lo) / (hi - lo)), y + h / 2)
    pg.mouse.down()
    if frac is not None:
        pg.mouse.move(at(frac), y + h / 2, steps=10)
    pg.wait_for_timeout(150)


def _type(pg, sel, text):
    pg.fill(sel, text)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)


def _row_state(pg):
    return pg.evaluate("""(()=>{const b=document.getElementById('edit-tools');
      return {over:b.scrollWidth>b.clientWidth+1,
        folded:[...b.querySelectorAll('.rbn-grp.rbn-folded')]
          .filter(g=>g.getClientRects().length).length}})()""")


def _chip(pg, label):
    """Greyscale or Reset picture, as a selector"""
    n = pg.evaluate(
        "(l=>[...document.querySelectorAll('#fmt-pic-g .opt-chip')]"
        ".findIndex(b=>b.textContent===l)+1)", label)
    assert n, label
    return f"#fmt-pic-g .opt-chip:nth-child({n})"


# -- 1 ----------------------------------------------------------------------

def test_the_window_opens_full(pg):
    pg.set_viewport_size({"width": 1300, "height": 750})
    pg.wait_for_timeout(300)
    _pic_menu(pg)
    st = pg.evaluate("""(()=>{
      const m=document.getElementById('fmt-pic-menu');
      const rows=['b','c','s','g'].map(k=>document.getElementById('fmt-pic-'+k));
      return {h:m.getBoundingClientRect().height,
        hidden:rows.map(r=>r.hidden),
        heads:[...m.querySelectorAll('.hd-lab')].map(h=>!!h.getClientRects().length),
        ranges:rows.slice(0,3).map(r=>r.querySelectorAll('.fx-range').length),
        nums:rows.slice(0,3).map(r=>r.querySelectorAll('.fx-num').length),
        labs:rows.slice(0,3).map(r=>r.querySelectorAll('.fx-lab').length),
        fit:m.scrollWidth<=m.clientWidth,
        aria:[...m.querySelectorAll('.fx-range,.fx-num')].map(e=>
          e.getAttribute('aria-label'))};})()""")
    assert st["h"] > 150, st
    assert st["hidden"] == [False] * 4, st
    # (and Blur, Sharpen, Recolour and Transparent colour)
    assert st["heads"] == [True] * 8, st
    assert st["ranges"] == [1, 1, 1] and st["nums"] == [1, 1, 1], st
    assert st["labs"] == [0, 0, 0], st
    assert st["fit"], st
    assert st["aria"] == [
        "Brightness", "Brightness, in percent", "Contrast",
        "Contrast, in percent", "Colour saturation",
        "Colour saturation, in percent", "Blur", "Blur, in pixels",
        "Sharpen", "Sharpen, in percent"], st
    assert [pg.input_value(f"#fmt-pic-{k}") for k in ("bri", "con", "sat")] \
        == ["0", "0", "100"]
    assert [pg.input_value(f"#fmt-pic-{k}-n") for k in ("bri", "con", "sat")] \
        == ["0", "0", "100"]
    # Tab goes from the door into the sliders and their numbers, in order
    assert _focus_id(pg) == "fmt-pic"
    seen = []
    for _ in range(6):
        pg.keyboard.press("Tab")
        seen.append(_focus_id(pg))
    assert seen == ["fmt-pic-bri", "fmt-pic-bri-n", "fmt-pic-con",
                    "fmt-pic-con-n", "fmt-pic-sat", "fmt-pic-sat-n"], seen
    # a second picture's own numbers, on the window's next opening
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    _pic_menu(pg, IMG2)
    assert pg.input_value("#fmt-pic-con") == "20"
    assert pg.input_value("#fmt-pic-con-n") == "20"


# -- 2 ----------------------------------------------------------------------

def test_a_drag_previews_and_is_one_step(pg):
    _pic_menu(pg)
    pg.evaluate("document.getElementById('fmt-pic-bri')._probe=1")
    _press_thumb(pg, "fmt-pic-bri", 0.75)
    assert _amount(_filter(pg), "brightness") > 1      # mid-drag, on the page
    assert _pfx(pg)                                   # a preview in the model
    pg.mouse.up()
    pg.wait_for_timeout(300)
    # the slider was never rebuilt under the pointer
    assert pg.evaluate("document.getElementById('fmt-pic-bri')._probe") == 1
    v = int(pg.input_value("#fmt-pic-bri"))
    assert v >= 40
    assert _pfx(pg) == {"b": v}
    assert pg.input_value("#fmt-pic-bri-n") == str(v)
    assert _focus_id(pg) == "fmt-pic-bri"
    _undo(pg)
    assert _pfx(pg) is None
    assert pg.input_value("#fmt-pic-bri") == "0"
    _redo(pg)
    assert _pfx(pg) == {"b": v}
    assert pg.input_value("#fmt-pic-bri") == str(v)


def test_a_press_that_moves_nothing_is_no_step(pg):
    _pic_menu(pg)
    _type(pg, "#fmt-pic-bri-n", "10")
    assert _pfx(pg) == {"b": 10}
    _press_thumb(pg, "fmt-pic-con", None)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    assert _pfx(pg) == {"b": 10}
    _undo(pg)                       # the typed brightness, not an empty step
    assert _pfx(pg) is None


def _pfx_json(pg, i):
    """the stored corrections as JSON, in their stored key order -- what
    the undo stack compares"""
    return pg.evaluate(
        "i=>JSON.stringify(SemApp.deckAnnots()[i].pfx||null)", i)


def test_a_gesture_back_through_the_default_is_no_step(pg):
    # a gesture that crosses 0 (the default, which is not stored) and comes
    # back must not store the key last, or the undo stack sees a change and
    # the first Ctrl+Z appears to do nothing
    _pic_menu(pg, IMG2)                          # {c: 20} of its own
    _type(pg, "#fmt-pic-bri-n", "10")
    _type(pg, "#fmt-pic-sat-n", "150")           # the step to come back to
    before = _pfx_json(pg, IMG2)
    assert json.loads(before) == {"c": 20, "b": 10, "s": 150}
    pg.focus("#fmt-pic-bri")
    for _ in range(10):
        pg.keyboard.down("ArrowLeft")            # 10 -> 0
    for _ in range(10):
        pg.keyboard.down("ArrowRight")           # 0 -> 10
    pg.keyboard.up("ArrowRight")
    pg.keyboard.up("ArrowLeft")
    pg.wait_for_timeout(400)
    assert _pfx_json(pg, IMG2) == before
    # typed through 0 likewise
    pg.click("#fmt-pic-con-n")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("0")
    pg.wait_for_timeout(150)
    pg.keyboard.press("Control+a")
    pg.keyboard.type("20")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert _pfx_json(pg, IMG2) == before
    _undo(pg)                       # the typed saturation, not an empty step
    assert _pfx(pg, IMG2) == {"c": 20, "b": 10}


# -- 3 ----------------------------------------------------------------------

def test_a_typed_number_is_one_step(pg):
    _pic_menu(pg)
    _type(pg, "#fmt-pic-con-n", "-35")
    assert _pfx(pg) == {"c": -35}
    assert pg.input_value("#fmt-pic-con") == "-35"
    assert _amount(_filter(pg), "contrast") == pytest.approx(0.65)
    _undo(pg)
    assert _pfx(pg) is None
    # past an end is the end; an emptied field commits nothing
    _type(pg, "#fmt-pic-sat-n", "999")
    assert _pfx(pg) == {"s": 400}
    pg.click("#fmt-pic-sat-n")
    pg.keyboard.press("Control+a")
    pg.keyboard.press("Backspace")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(300)
    assert _pfx(pg) == {"s": 400}
    assert pg.input_value("#fmt-pic-sat-n") == "400"


def _sel_idx(pg):
    return pg.evaluate("[...document.querySelectorAll('.annot-layer "
                       ".an-item.sel')].map(e=>e.dataset.idx)")


def test_after_enter_the_keys_stay_in_the_window(pg):
    # Enter must not blur the field: the focus would fall to the page with
    # the window still open, and the next Backspace would delete the
    # picture, an arrow would move it and Tab would walk the selection on
    _pic_menu(pg)
    n0 = len(pg.evaluate("SemApp.deckAnnots()"))
    x0 = _ann(pg)["x"]
    _type(pg, "#fmt-pic-con-n", "-35")
    assert _pfx(pg) == {"c": -35}
    # the field keeps the focus, its number selected for the next one (the
    # merge of 62A and 62C kept 62C's Enter)
    assert _focus_id(pg) == "fmt-pic-con-n"
    for k in ("Backspace", "Delete", "ArrowRight"):
        pg.keyboard.press(k)
    pg.wait_for_timeout(450)
    ann = pg.evaluate("SemApp.deckAnnots()")
    assert len(ann) == n0 and ann[IMG]["x"] == x0
    assert ann[IMG]["pfx"] == {"c": -35}          # an emptied field is no value
    assert _shown(pg, "#fmt-pic-menu")
    assert _sel_idx(pg) == [str(IMG)]
    # Ctrl+Z from the field is the deck's: the typed number was one step
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert _pfx(pg) is None
    assert _focus_id(pg) == "fmt-pic-con-n"


# -- 4 ----------------------------------------------------------------------

def test_a_held_key_is_one_step_and_never_moves_the_picture(pg):
    _pic_menu(pg)
    x0 = _ann(pg)["x"]
    pg.focus("#fmt-pic-sat")
    for _ in range(20):
        pg.keyboard.down("ArrowLeft")
    pg.keyboard.up("ArrowLeft")
    pg.wait_for_timeout(300)
    assert _pfx(pg) == {"s": 80}
    assert _ann(pg)["x"] == x0
    assert pg.input_value("#fmt-pic-sat-n") == "80"
    assert _focus_id(pg) == "fmt-pic-sat"
    _undo(pg)
    assert _pfx(pg) is None
    assert pg.input_value("#fmt-pic-sat") == "100"


# -- 5 ----------------------------------------------------------------------

def test_a_shadow_keeps_its_place_beside_the_corrections(pg):
    _pic_menu(pg, SHD)

    def inline():
        return pg.evaluate(
            "document.querySelector('.annot-layer .an-item[data-idx=\"3\"] "
            ".an-imgel').style.filter")
    _press_thumb(pg, "fmt-pic-bri", 0.7)
    mid = inline()
    assert "brightness(" in mid and "drop-shadow(" in mid, mid
    pg.mouse.up()
    pg.wait_for_timeout(300)
    after = inline()
    assert "brightness(" in after and "drop-shadow(" in after, after
    assert _ann(pg, SHD)["shadow"] == "soft"


# -- 6 ----------------------------------------------------------------------

def test_several_pictures_take_one_setting_each(pg):
    _pic_menu(pg)
    _type(pg, "#fmt-pic-bri-n", "40")
    assert _pfx(pg) == {"b": 40}
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    _select(pg, IMG2, shift=True)
    _open(pg)
    _press_thumb(pg, "fmt-pic-con", 0.75)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    v = int(pg.input_value("#fmt-pic-con"))
    assert 40 <= v <= 60
    assert _pfx(pg, IMG) == {"b": 40, "c": v}
    assert _pfx(pg, IMG2) == {"c": v}
    _undo(pg)                         # one step for both
    assert _pfx(pg, IMG) == {"b": 40}
    assert _pfx(pg, IMG2) == {"c": 20}


# -- 7 ----------------------------------------------------------------------

def test_greyscale_turns_saturation_off(pg):
    _pic_menu(pg)
    tip = pg.evaluate("document.getElementById('fmt-pic-sat')"
                      ".closest('.fx-row').title")
    assert tip.startswith("Colour saturation: 0% is grey")
    pg.click(_chip(pg, "Greyscale"))
    pg.wait_for_timeout(300)
    assert _pfx(pg) == {"g": 1}
    st = pg.evaluate("""(()=>{const r=document.getElementById('fmt-pic-sat');
      return [r.disabled,document.getElementById('fmt-pic-sat-n').disabled,
        r.closest('.fx-row').title,parseFloat(getComputedStyle(r).opacity),
        document.getElementById('fmt-pic-bri').disabled]})()""")
    assert st[:3] == [True, True,
                      "Colour saturation does nothing while Greyscale is on"]
    assert st[3] < 0.6                     # and looks it
    assert st[4] is False
    assert pg.get_attribute(_chip(pg, "Greyscale"), "aria-pressed") == "true"
    # the chip pressed keeps the focus on the row it was rebuilt in
    assert pg.evaluate("document.activeElement.textContent") == "Greyscale"
    pg.click(_chip(pg, "Greyscale"))
    pg.wait_for_timeout(300)
    assert _pfx(pg) is None
    assert pg.evaluate("[document.getElementById('fmt-pic-sat').disabled,"
                       "document.getElementById('fmt-pic-sat').closest("
                       "'.fx-row').title]") == [False, tip]


# -- 8 ----------------------------------------------------------------------

def test_reset_picture_puts_the_picture_back(pg):
    _pic_menu(pg)
    assert pg.evaluate(f"document.querySelector('{_chip(pg, 'Reset picture')}')"
                       ".disabled") is True
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    _pic_menu(pg, IMG2)
    reset = _chip(pg, "Reset picture")
    assert pg.evaluate(f"document.querySelector('{reset}').disabled") is False
    pg.click(reset)
    pg.wait_for_timeout(300)
    assert _pfx(pg, IMG2) is None
    assert pg.evaluate(f"document.querySelector('{_chip(pg, 'Reset picture')}')"
                       ".disabled") is True
    assert "Picture reset" in pg.inner_text("#deck-toast")
    assert pg.input_value("#fmt-pic-con") == "0"
    _undo(pg)
    assert _pfx(pg, IMG2) == {"c": 20}


# -- 9 and 10 ---------------------------------------------------------------

def test_the_thumbnail_and_the_print_pages_wear_the_corrections(pg):
    _pic_menu(pg)
    _type(pg, "#fmt-pic-bri-n", "30")
    assert _pfx(pg) == {"b": 30}
    pg.wait_for_function(
        "(()=>{const r=document.querySelector('#film-list .film-row.cur')"
        "||document.querySelector('#film-list .film-row');"
        "const m=r&&r.querySelector('.mini-diagram .mini-it.is-img');"
        "return !!m&&/brightness\\(/.test(m.style.filter)})()",
        timeout=5000)
    got = pg.evaluate("""(()=>{const r=SemDeckStepsRoot();
      const f=[...r.querySelectorAll('img')].map(i=>i.style.filter)
        .filter(f=>/brightness\\(/.test(f));
      r.remove();return f;})()""")
    assert got and _amount(got[0], "brightness") == pytest.approx(1.3), got


def test_a_flip_book_takes_the_corrections_too(pg):
    _pic_menu(pg, FLIP)
    _type(pg, "#fmt-pic-bri-n", "25")
    assert _pfx(pg, FLIP) == {"b": 25}
    assert "brightness(1.25)" in pg.evaluate(
        "document.querySelector('.annot-layer .an-item[data-idx=\"4\"] img')"
        ".style.filter")
    pg.wait_for_function(
        "[...document.querySelectorAll('#film-list .mini-it.is-flip')]"
        ".some(m=>/brightness\\(/.test(m.style.filter))", timeout=5000)


def test_a_notebook_figure_s_thumbnail_wears_the_corrections(nbpg):
    pg = nbpg
    thumbs = """(()=>{const d=document.querySelector(
      '#film-list .film-row[data-idx="0"] .mini-diagram');
      const f=e=>e?e.style.filter:null;
      const note=d&&d.querySelector('.mini-it.is-cell');
      return {gen:d?d._probe||0:-1,
        fig:f(d&&d.querySelector('.mini-pane img')),
        note:note?[note,...note.querySelectorAll('*')].map(f)
          .filter(Boolean):null};})()"""
    # the note frame: the canvas filters a cell's pictures and a note has
    # none, so neither its page nor its thumbnail goes grey
    got = pg.evaluate(thumbs)
    assert got["note"] == [], got
    assert pg.evaluate(
        "[...document.querySelectorAll('.annot-layer .an-item[data-idx=\"2\"]"
        " *')].filter(e=>e.style.filter).length") == 0
    _pic_menu(pg, FIG)
    pg.evaluate("document.querySelector('#film-list .film-row[data-idx=\"0\"]"
                " .mini-diagram')._probe=1")
    _type(pg, "#fmt-pic-bri-n", "40")
    assert _pfx(pg, FIG) == {"b": 40}
    assert _amount(_filter(pg, FIG), "brightness") == pytest.approx(1.4)
    # the strip is redrawn (a new thumbnail), and the figure in it is
    # corrected as the page is
    pg.wait_for_function(
        "(()=>{const d=document.querySelector('#film-list .film-row"
        "[data-idx=\"0\"] .mini-diagram');return !!d&&!d._probe})()",
        timeout=5000)
    got = pg.evaluate(thumbs)
    assert got["fig"], got
    assert _amount(got["fig"], "brightness") == pytest.approx(1.4), got
    assert got["note"] == [], got


# -- 11 ---------------------------------------------------------------------

def _pptx(pg):
    pg.route("**/api/export", lambda r: r.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"ok": True, "path": "/nonexistent/x.pptx",
                         "name": "x.pptx", "folder": "Downloads"})))
    b64 = pg.evaluate(r"""async ()=>{
      const pr=window.SemDeckPptx();
      for(let k=0;k<40;k++){
        await new Promise(r=>setTimeout(r,250));
        const b=[...document.querySelectorAll('button')].find(b=>
          /^Export \.pptx$/.test(b.textContent.trim())&&b.offsetParent);
        if(b){b.click();break;}
      }
      const r=await pr; if(!r||!r.blob) return null;
      const buf=new Uint8Array(await r.blob.arrayBuffer());
      let s='';for(let i=0;i<buf.length;i+=0x8000)
        s+=String.fromCharCode.apply(null,buf.subarray(i,i+0x8000));
      return btoa(s);}""")
    assert b64, "the .pptx was not produced"
    return zipfile.ZipFile(io.BytesIO(base64.b64decode(b64)))


def test_the_pptx_carries_what_powerpoint_can_show(pg):
    # the flip book goes first: its slide leaves as a slide per page, so
    # every picture on it would be counted once per page
    _select(pg, FLIP)
    pg.keyboard.press("Delete")
    pg.wait_for_timeout(300)
    assert len(pg.evaluate("SemApp.deckAnnots()")) == 4
    _pic_menu(pg)
    _type(pg, "#fmt-pic-bri-n", "60")
    _type(pg, "#fmt-pic-con-n", "-30")
    _type(pg, "#fmt-pic-sat-n", "250")
    assert _pfx(pg) == {"b": 60, "c": -30, "s": 250}
    pg.keyboard.press("Escape")
    z = _pptx(pg)
    xml = z.read("ppt/slides/slide1.xml").decode("utf-8")
    assert '<a:lum bright="60000" contrast="-30000"/>' in xml
    # branch R: PowerPoint keeps its saturation over a picture it has
    # already redrawn, so none is written -- and the toast says so
    assert "a14:saturation" not in xml and "<a:hsl" not in xml
    pg.wait_for_function(
        "/saturation not kept/.test(document.getElementById('deck-toast')"
        ".textContent)", timeout=5000)
    assert "1 picture’s saturation not kept" in pg.inner_text(
        "#deck-toast")


# -- 12 ---------------------------------------------------------------------

def test_delete_on_reset_picture_deletes_nothing(pg):
    _pic_menu(pg, IMG2)
    n0 = len(pg.evaluate("SemApp.deckAnnots()"))
    x0 = _ann(pg, IMG2)["x"]
    pg.focus(_chip(pg, "Reset picture"))
    pg.keyboard.press("Delete")
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("Backspace")
    pg.wait_for_timeout(450)
    ann = pg.evaluate("SemApp.deckAnnots()")
    assert len(ann) == n0 and ann[IMG2]["x"] == x0
    assert ann[IMG2]["pfx"] == {"c": 20}
    assert _shown(pg, "#fmt-pic-menu")


# -- light and dark -----------------------------------------------------------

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


@pytest.mark.parametrize("light", [False, True])
def test_the_rows_read_in_light_and_dark(pg, light):
    if light:
        # the scheme, switched as the Theme menu does: the default scheme's
        # own class (th-ink) goes, or its dark tokens win over .light
        pg.evaluate("SemTheme.applyScheme('light')")
        pg.wait_for_timeout(200)
        assert pg.evaluate("[...document.body.classList].filter(c=>"
                           "c==='light'||c.startsWith('th-'))") == ["light"]
    _pic_menu(pg)
    got = pg.evaluate("""(()=>{
      const rgba=s=>{const m=s.match(/[\\d.]+/g).map(Number);
        return [m[0],m[1],m[2],m.length>3?m[3]:1];};
      let e=document.getElementById('fmt-pic-menu'),bg=null;
      while(e){const c=rgba(getComputedStyle(e).backgroundColor);
        if(c[3]>0.95){bg=c;break;} e=e.parentElement;}
      const out={bg:bg,fg:{}};
      for(const s of ['#fmt-pic-menu .hd-lab','#fmt-pic-bri-n',
                      '#fmt-pic-b .fx-unit'])
        out.fg[s]=rgba(getComputedStyle(document.querySelector(s)).color);
      return out;})()""")
    bg = got["bg"]
    assert bg, got
    # the window itself is in the scheme asked for
    white = _contrast(bg[:3], (255, 255, 255))
    assert (white < 3) if light else (white > 10), (light, bg)
    for sel, fg in got["fg"].items():
        a = fg[3]
        over = tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3))
        ratio = _contrast(over, bg)
        assert ratio >= 4.5, (light, sel, fg, bg, ratio)


# -- 13 ---------------------------------------------------------------------

def test_the_ribbon_is_unchanged(pg):
    _select(pg, IMG)
    _tab(pg, "style")
    before = _row_state(pg)
    assert not before["over"]
    pg.click("#fmt-pic")
    pg.wait_for_timeout(250)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    after = _row_state(pg)
    assert not after["over"]
    assert after["folded"] == before["folded"]
    # Escape closed the window and gave the focus back to its door
    assert not _shown(pg, "#fmt-pic-menu")
    assert _focus_id(pg) == "fmt-pic"
