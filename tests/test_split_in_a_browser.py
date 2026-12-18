"""Split, in a real Chromium: a lecture of 25 slides cut every 10 slides
from the Combine tab, a field season of twelve heavy pictures cut every
0.4 MB, a thumbnail's right-click making the rest of a presentation a new
one, and the entry points on a heading and a bottom tab, among thirty-odd
other presentations, with Ctrl+Z after each.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import base64
import os
import random
import struct
import time
import zlib

import pytest

from decks_browser_helpers import (
    ROOT,
    center,
    click,
    deck,
    import_library,
    launch,
    library_file,
    make_talk,
    open_page,
    serve,
    stage_click,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

LONG, HEAVY = "Lecture marathon", "Field season"


def _noise_png(w: int, h: int, seed: int) -> str:
    """A real PNG that does not compress: about w*h*3 bytes."""
    rnd = random.Random(seed)
    raw = b"".join(b"\0" + bytes(rnd.getrandbits(8) for _ in range(w * 3))
                   for _ in range(h))

    def chunk(t: bytes, d: bytes) -> bytes:
        return (struct.pack(">I", len(d)) + t + d
                + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(png).decode()


def _heavy() -> dict:
    d = deck(HEAVY, 12)
    for i, s in enumerate(d["slides"]):
        # ~145 KB each as stored: two and a bit fit under 0.4 MB
        s["annots"].append({"k": "image", "x": 50, "y": 20, "w": 40,
                            "h": 40, "src": _noise_png(200, 180, i)})
    return d


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[deck(LONG, 25), _heavy()])
    yield url, lib
    stop()


def _open(site, light=False, w=1366):
    sync = pytest.importorskip("playwright.sync_api")
    url, lib = site
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx, pg, errors = open_page(browser, url, light=light, w=w)
    import_library(pg, lib)
    return pw, browser, pg, errors


#: the tabs under the slide of a presentation in one piece: none, since its
#: own tab at the top names it
ONE: list = []


def _choose(page, name):
    page.evaluate("(n) => SemApp.deckChoose(n)", name)
    page.wait_for_function("(n)=>SemApp.deckState().name===n&&"
                           "document.querySelector('#deck-sheets')", arg=name,
                           timeout=20000)
    time.sleep(0.6)


@pytest.fixture
def page(site):
    pw, browser, pg, errors = _open(site)
    _choose(pg, LONG)
    yield pg
    assert not errors, errors
    browser.close()
    pw.stop()


def _tabs(page):
    """The bottom tabs: [name, slides]."""
    return page.evaluate("""() => [...document.querySelectorAll(
      '#sht-tabs .sht-tab')].map(t=>[t.querySelector('.sht-nm').textContent,
      +t.dataset.n])""")


def _heads(page):
    return page.evaluate("""() => [...document.querySelectorAll(
      '#film-list .film-sec .film-sec-t')].map(h=>h.textContent)""")


def _slide(page):
    return page.evaluate("SemApp.deckState().slide")


def _dlg(page):
    return page.evaluate("""() => {const d=document.getElementById(
      'spl-dlg');return {open:!d.hidden,
      t:document.getElementById('spl-dlg-t').textContent,
      says:document.getElementById('spl-says').textContent,
      list:[...document.querySelectorAll('#spl-list li')].map(l=>
        [l.querySelector('b').textContent,
         l.querySelector('.spl-meta').textContent]),
      ok:document.getElementById('spl-ok').textContent.trim(),
      okOff:document.getElementById('spl-ok').disabled,
      which:document.getElementById('spl-which').value,
      whichShown:!!document.getElementById('spl-which').offsetParent,
      opts:[...document.querySelectorAll('#spl-which option')].map(o=>
        [o.textContent,o.disabled]),
      bySlides:document.getElementById('spl-by-slides').checked,
      byMb:document.getElementById('spl-by-mb').checked};}""")


def _menu_rows(page, sel):
    return page.evaluate("""(sel) => [...document.querySelectorAll(sel)]
      .filter(b=>b.offsetParent).map(b=>b.textContent.trim())""", sel)


def _undo(page):
    stage_click(page)
    page.keyboard.press("Control+z")
    time.sleep(0.8)


def test_combine_split_every_ten_slides_and_ctrl_z(page):
    assert _tabs(page) == ONE
    click(page, "#rbn-tab-home")
    # Home's Sections (no Parts tab)
    row = page.evaluate("""() => [...document.querySelectorAll(
      '.rbn-pzsec .rbn-row button')].map(b=>b.textContent.trim())""")
    assert row.index("New section") < row.index("Split by size") \
        < row.index("Settings")
    page.evaluate("document.getElementById('pz-split').click()")
    time.sleep(0.45)
    d = _dlg(page)
    assert d["open"] and d["t"] == f"Split “{LONG}”"
    # one presentation in the file: no choosing which
    assert not d["whichShown"]
    # every 10 slides, the first time: three, listed before anything changes
    assert d["bySlides"] and not d["byMb"]
    assert [x[0] for x in d["list"]] == [LONG, f"{LONG} (2)", f"{LONG} (3)"]
    assert [x[1].split(", ")[0] for x in d["list"]] == [
        "slides 1–10", "slides 11–20", "slides 21–25"]
    assert d["ok"] == "Split into 3" and not d["okOff"]
    assert "The first keeps its name" in d["says"]
    assert _tabs(page) == ONE
    # the number is the plan: 30 is one presentation, nothing to split
    page.fill("#spl-slides", "30")
    time.sleep(0.3)
    d = _dlg(page)
    assert d["list"] == [] and d["okOff"]
    assert d["says"] == (f"“{LONG}” is 25 slides, not over 30: it stays "
                         "one section.")
    page.fill("#spl-slides", "12")
    time.sleep(0.3)
    assert _dlg(page)["ok"] == "Split into 3"
    # Escape is Cancel: nothing changed
    page.keyboard.press("Escape")
    time.sleep(0.3)
    assert not _dlg(page)["open"] and _tabs(page) == ONE
    # kept for the next time; Enter in the box is Split
    page.evaluate("document.getElementById('pz-split').click()")
    time.sleep(0.45)
    assert page.evaluate("document.getElementById('spl-slides').value") \
        == "12"
    page.fill("#spl-slides", "10")
    page.keyboard.press("Enter")
    time.sleep(0.8)
    assert not _dlg(page)["open"]
    assert _tabs(page) == [[LONG, 10], [f"{LONG} (2)", 10],
                           [f"{LONG} (3)", 5]]
    # the new sections head themselves; the slides before them take no
    # heading of their own
    assert _heads(page) == [f"{LONG} (2)", f"{LONG} (3)"]
    # one Ctrl+Z puts it back
    _undo(page)
    assert _tabs(page) == ONE


def test_split_by_size_counts_the_pictures(site):
    pw, browser, pg, errors = _open(site)
    try:
        _choose(pg, HEAVY)
        click(pg, "#rbn-tab-home")
        pg.evaluate("document.getElementById('pz-split').click()")
        time.sleep(0.45)
        # typing a size chooses By size
        pg.fill("#spl-mb", "0.4")
        time.sleep(0.5)
        d = _dlg(pg)
        assert d["byMb"] and not d["bySlides"]
        assert len(d["list"]) == 6, d
        assert [x[1].split(", ")[0] for x in d["list"]] == [
            f"slides {a}–{a + 1}" for a in range(1, 13, 2)]
        # each under the limit, with what its pictures weigh
        for _, meta in d["list"]:
            kb = meta.split(", ")[1]
            assert kb.endswith(" KB") and 250 < int(kb[:-3]) < 410, meta
        assert '"by":"mb"' in pg.evaluate(
            "localStorage.getItem('junoview:split')")
        # bigger than the whole: it says how big it is
        pg.fill("#spl-mb", "50")
        time.sleep(0.4)
        d = _dlg(pg)
        assert d["okOff"] and " MB, not over 50 MB: it stays one " \
            "section." in d["says"]
        pg.fill("#spl-mb", "0.4")
        time.sleep(0.4)
        click(pg, "#spl-ok")
        assert len(_tabs(pg)) == 6
        assert [t[1] for t in _tabs(pg)] == [2] * 6
        _undo(pg)
        assert _tabs(pg) == ONE
        assert not errors, errors
    finally:
        browser.close()
        pw.stop()


def test_a_thumbnails_right_click_makes_the_rest_a_new_presentation(page):
    # not on a presentation's first slide: nothing is before it
    click(page, "#film-list .film-row", 0, button="right")
    rows = _menu_rows(page, "#film-menu .vw-opt")
    assert "New section from here" not in rows
    assert "Make a new presentation from here" not in rows
    assert not any("Start a section" in r for r in rows)
    page.keyboard.press("Escape")
    time.sleep(0.3)
    # the sixth: with the everyday verbs, asked for a name
    click(page, '#film-list .film-row[data-idx="5"]', button="right")
    rows = _menu_rows(page, "#film-menu .vw-opt")
    # (a row's text ends with its key: "DeleteDel")
    # a section of this presentation, or a new presentation (a file of its
    # own in the binder), both from here
    assert rows.index("DeleteDel") < rows.index(
        "New section from here") < rows.index(
        "Make a new presentation from here")
    click(page, "#film-menu .vw-opt", 0, "New section from here")
    q = page.evaluate("""() => ({t:document.getElementById('ask-t')
      .textContent,w:document.getElementById('ask-what').textContent,
      v:document.getElementById('ask-in').value,
      ok:document.getElementById('ask-ok').textContent})""")
    assert q["t"] == "New section from here"
    assert q["v"] == f"{LONG} (2)" and q["ok"] == "Make the section"
    assert q["w"] == (f"Slides 6–25 become a section of their own, "
                      f"after “{LONG}”, in this presentation. Ctrl+Z puts "
                      f"it back.")
    page.keyboard.type("Second half")
    page.keyboard.press("Enter")
    time.sleep(0.8)
    assert _tabs(page) == [[LONG, 5], ["Second half", 20]]
    # a section made half way down leaves the slides above it as they were
    assert _heads(page) == ["Second half"]
    # the new one on screen
    assert _slide(page) == 5
    # its heading's menu splits it again, the dialog on it
    c = center(page, "#film-list .film-sec:not(.film-talk)")
    page.mouse.click(c[0], c[1], button="right")
    time.sleep(0.4)
    click(page, "#film-menu .vw-opt", 0, "Split this section")
    d = _dlg(page)
    assert d["t"] == "Split “Second half”" and d["whichShown"]
    assert [o[0] for o in d["opts"]] == [f"{LONG} — 5 slides",
                                         "Second half — 20 slides"]
    assert [x[0] for x in d["list"]] == ["Second half", "Second half (2)"]
    # the other presentation, chosen in the dialog
    page.select_option("#spl-which", index=0)
    time.sleep(0.3)
    d = _dlg(page)
    assert d["t"] == f"Split “{LONG}”" and d["okOff"]
    click(page, "#spl-cancel")
    # the bottom tab's menu
    c = center(page, "#sht-tabs .sht-tab", 1)
    page.mouse.click(c[0], c[1], button="right")
    time.sleep(0.4)
    click(page, ".sht-menu .vw-opt", 0, "Split this presentation")
    assert _dlg(page)["t"] == "Split “Second half”"
    click(page, "#spl-close")
    assert not _dlg(page)["open"]
    # one Ctrl+Z: one presentation again
    _undo(page)
    assert _tabs(page) == ONE


def test_a_linked_presentation_is_split_where_it_lives(site):
    pw, browser, pg, errors = _open(site)
    try:
        # (one: make_talk's second #prt-add predates the Contents view)
        make_talk(pg, parts=("Methods",))
        names = [t[0] for t in _tabs(pg)]
        assert names[1:] == ["Methods"]
        # a linked slide's menu has no split
        click(pg, '#film-list .film-row[data-idx="9"]', button="right")
        rows = _menu_rows(pg, "#film-menu .vw-opt")
        assert "New section from here" not in rows
        assert "Make a new presentation from here" not in rows
        pg.keyboard.press("Escape")
        time.sleep(0.3)
        # from a linked slide, the dialog opens on one that can be split
        click(pg, "#rbn-tab-home")
        pg.evaluate("document.getElementById('pz-split').click()")
        time.sleep(0.45)
        d = _dlg(pg)
        assert d["t"] == f"Split “{names[0]}”"
        assert [o[1] for o in d["opts"]] == [False, True]
        assert d["opts"][1][0] == "Methods — 3 slides (linked)"
        click(pg, "#spl-cancel")
        assert not errors, errors
    finally:
        browser.close()
        pw.stop()


@pytest.mark.parametrize("light,w", [(False, 1280), (True, 1024)])
def test_the_tab_never_wraps_and_the_dialog_fits(site, light, w):
    pw, browser, pg, errors = _open(site, light=light, w=w)
    try:
        _choose(pg, LONG)
        click(pg, "#rbn-tab-home")
        time.sleep(0.6)
        got = pg.evaluate("""() => {const bar=document.getElementById(
          'edit-tools');const tops=new Set();
          [...bar.querySelectorAll('.rbn-grp')].filter(g=>g.offsetParent)
            .forEach(g=>tops.add(Math.round(g.getBoundingClientRect().top)));
          return {tops:[...tops],sw:bar.scrollWidth,cw:bar.clientWidth};}""")
        assert len(got["tops"]) == 1, got
        assert got["sw"] <= got["cw"] + 1, got
        pg.evaluate("document.getElementById('pz-split').click()")
        time.sleep(0.45)
        box = pg.evaluate("""() => {const r=document.querySelector(
          '#spl-dlg .aa-box').getBoundingClientRect();
          return [r.left,r.top,r.right,r.bottom,innerWidth,innerHeight];}""")
        assert box[0] >= 0 and box[1] >= 0, box
        assert box[2] <= box[4] and box[3] <= box[5], box
        # its verb is words and an icon
        assert pg.evaluate("""() => !!document.querySelector(
          '#spl-ok svg')""")
        assert not errors, errors
    finally:
        browser.close()
        pw.stop()
