# ruff: noqa: F811
"""The tools that act on the objects of a slide, in a browser.

Each is asked for what its button says and looked at afterwards: what it was
given is done, what goes along with it has gone along, and nothing it was not
asked about is different.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64

import pytest

from app_browser_helpers import app, chromium
from objects_browser_helpers import (
    annots,
    at,
    box,
    drag,
    go,
    handle,
    line,
    menu,
    mid,
    page_rect,
    picked,
    png,
    seen,
    talk,
    words,
)


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


PIC = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAA"
       "AADUlEQVR42mNkqPr/HwAEfwKA0m9VawAAAABJRU5ErkJggg==")


def pic(x, y, w, h, **kw):
    return {"k": "image", "src": PIC, "x": x, "y": y, "w": w, "h": h, **kw}


def tab(pg, name):
    pg.locator(".rbn-tabs button", has_text=name).first.click()
    pg.wait_for_timeout(120)


def field(pg, k, value, end="Enter"):
    """A number typed in a field of the Object tab, digit by digit."""
    tab(pg, "Object")
    pg.locator("#rb-" + k).click()
    pg.keyboard.press("Control+a")
    pg.keyboard.type(value, delay=20)
    pg.keyboard.press(end)
    pg.wait_for_timeout(200)


def under(pg, fig, cap):
    """How a caption stands to its figure: the gap under it, and how much
    its left and right edges are out, in per cent of the page."""
    f, c = seen(pg, fig), seen(pg, cap)
    return [round(c["t"] - f["b"], 1), round(c["l"] - f["l"], 1),
            round(c["r"] - f["r"], 1)]


def findings(pg):
    return pg.evaluate("""()=>[...document.querySelectorAll(
      '#tidy-ov-body .std-find')].map(e=>e.innerText)""")


def test_tidy_lines_up_a_figure_and_its_caption_in_one_press(
        browser, tmp_path):
    with app(browser, tmp_path, talk([
            words(20, 5, 30, "one"), words(20, 15, 30, "two"),
            words(20, 25, 30, "three"), pic(20.5, 40, 30, 35, cap="f1"),
            words(20.5, 77, 30, "Figure {fig}. A caption", size=2,
                  capOf="f1")])) as pg:
        pg.locator(".rbn-tabs button", has_text="Design").first.click()
        pg.locator("#dsg-tidy").click()
        pg.wait_for_timeout(300)
        # the caption by its number, as it is read on the slide
        assert "Figure 1. A caption" in " ".join(findings(pg))
        pg.locator("#tidy-ov-body .std-do", has_text="left edges") \
            .first.click()
        pg.wait_for_timeout(300)
        # both by their own amount, once
        assert [round(a["x"], 2) for a in annots(pg)] == [20] * 5
        assert not [f for f in findings(pg) if "left edges" in f]


def test_a_typed_size_is_worked_out_from_the_box_there_was(browser, tmp_path):
    """Every digit is applied as it is typed: the 1 of 120 makes a box a
    millimetre wide, whose words are metres tall."""
    with app(browser, tmp_path, talk(
            [words(20, 20, 20, shape="rect", fh=30, fill=1, lockar=1),
             words(60, 20, 20, "Some words that go on a while", fh=30,
                   lockar=1)],
            [pic(20, 10, 30, 35, cap="f1"),
             words(20, 48, 30, "Figure {fig}. A caption", size=2,
                   capOf="f1")])) as pg:
        for i in (0, 1):
            pg.mouse.click(*mid(pg, i))
            field(pg, "w", "120")
            a = annots(pg)[i]
            assert a["fh"] / a["w"] == pytest.approx(1.5, abs=0.01)
            field(pg, "h", "60")
            a = annots(pg)[i]
            assert a["fh"] / a["w"] == pytest.approx(1.5, abs=0.01)
        # a caption keeps its place under its figure
        go(pg, 1)
        pg.mouse.click(*mid(pg, 0))
        was, gap = annots(pg, 1), under(pg, 0, 1)
        field(pg, "w", "150")
        assert annots(pg, 1)[1]["w"] == pytest.approx(
            annots(pg, 1)[0]["w"]) != was[1]["w"]
        assert under(pg, 0, 1) == gap
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(200)
        assert annots(pg, 1) == was
        # Escape takes back what was typed and gives the keys to the slide
        pg.mouse.click(*mid(pg, 0))
        field(pg, "w", "55", "Escape")
        assert annots(pg, 1) == was
        assert pg.evaluate("document.activeElement.id") != "rb-w"
        assert not pg.locator("#rb-w").input_value().startswith("55")


def test_a_corner_of_a_held_shape_goes_where_the_hand_goes(
        browser, tmp_path):
    """Along its diagonal, whichever way the hand went: down and up as well
    as across."""
    def sizes(pg, n, by, frame):
        """How much wider and taller a corner dragged by `by` pixels makes
        what is selected, then put back."""
        def now():
            bs = [seen(pg, i) for i in range(len(annots(pg, n)))]
            lt = at(pg, min(b["l"] for b in bs), min(b["t"] for b in bs))
            rb = at(pg, max(b["r"] for b in bs), max(b["b"] for b in bs))
            return rb[0] - lt[0], rb[1] - lt[1]
        was, h = now(), handle(pg, "se", frame)
        h = h[0] + 4, h[1] + 4      # pressed off its middle, as it is
        # (Alt: no snapping)
        drag(pg, h, (h[0] + by[0], h[1] + by[1]), keys=["Alt"])
        new = now()
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(200)
        return [new[0] - was[0], new[1] - was[1]], was[0] / was[1]

    with app(browser, tmp_path, talk(
            [box(20, 20, 24, 30, lockar=1)],
            [box(20, 20, 10, 15), box(34, 30, 10, 20)])) as pg:
        for n in (0, 1):
            go(pg, n)
            pg.mouse.click(*mid(pg, 0))
            if n:
                pg.keyboard.press("Control+a")
            pg.wait_for_timeout(150)
            for by in ((0, 80), (80, 0), (0, -60), (-60, 0), (60, 60)):
                (w, h), shape = sizes(pg, n, by, bool(n))
                # as the hand's way along the diagonal, the shape kept
                want = (by[0] * shape + by[1]) / (shape * shape + 1)
                assert h == pytest.approx(want, abs=1.5), (n, by)
                assert w == pytest.approx(want * shape, abs=1.5), (n, by)


def test_a_caption_goes_along_with_a_cropped_and_a_turned_figure(
        browser, tmp_path):
    with app(browser, tmp_path, talk(
            [pic(20, 15, 40, 40, cap="f1"),
             words(20, 56, 40, "Figure {fig}. A caption", size=2,
                   capOf="f1")],
            [pic(30, 20, 30, 40, cap="f2", rot=90, stretch=1, lockar=0),
             words(33.8, 68, 22.5, "Figure {fig}. A caption", size=2,
                   capOf="f2")])) as pg:
        pg.mouse.click(*mid(pg, 0))
        was, gap = annots(pg), under(pg, 0, 1)
        tab(pg, "Style")
        pg.locator("#fmt-crop").click()
        pg.wait_for_timeout(200)
        h = pg.evaluate("""()=>{const r=document.querySelector(
          '.an-crop-b').getBoundingClientRect();
          return [r.left+r.width/2,r.top+r.height/2];}""")
        drag(pg, h, (h[0], h[1] - 100))
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(200)
        assert annots(pg)[0]["h"] < was[0]["h"] - 10
        assert under(pg, 0, 1)[0] == gap[0]
        # the trim and the caption are one step
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(200)
        assert annots(pg) == was

        # on its side a figure is as wide as its box is tall
        go(pg, 1)
        pg.mouse.click(*mid(pg, 0))
        pg.wait_for_timeout(120)
        gap = under(pg, 0, 1)
        for side, by in (("s", (-60, 0)), ("e", (0, 50))):
            h = handle(pg, side)
            drag(pg, h, (h[0] + by[0], h[1] + by[1]), keys=["Alt"])
            assert under(pg, 0, 1) == pytest.approx(gap, abs=0.2), side


def test_copied_pictures_that_zoom_together_are_a_set_of_their_own(
        browser, tmp_path):
    def sets(pg, n):
        return [a.get("sync") for a in annots(pg, n)]

    with app(browser, tmp_path, talk(
            [pic(5, 5, 20, 25, sync=1), pic(30, 5, 20, 25, sync=1)],
            [pic(5, 5, 20, 25, sync=1), pic(30, 5, 20, 25, sync=1)])) as pg:
        pg.mouse.click(*mid(pg, 0))
        pg.keyboard.press("Control+a")
        pg.keyboard.press("Control+c")
        go(pg, 1)
        pg.keyboard.press("Control+v")
        pg.wait_for_timeout(250)
        assert sets(pg, 1) == [1, 1, 2, 2]
        # one by itself is not in the set it was copied from
        go(pg, 0)
        pg.mouse.click(*mid(pg, 1))
        pg.keyboard.press("Control+d")
        pg.wait_for_timeout(250)
        assert sets(pg, 0) == [1, 1, None]


def test_a_handle_off_the_page_follows_the_hand(browser, tmp_path):
    """What hangs off the page is as big as it is drawn there: its handles
    and a line's ends go where the pointer goes, on the page or off it."""
    with app(browser, tmp_path, talk(
            [box(80, 20, 40, 30)], [box(60, 20, 30, 30)],
            [line(80, 30, 115, 60)])) as pg:
        for _ in range(4):
            pg.keyboard.press("-")
        pg.wait_for_timeout(300)
        px = page_rect(pg)[2] / 100
        for n, side, by, grown in ((0, "se", -60, -60), (0, "se", 40, 40),
                                   (1, "e", 120, 120)):
            go(pg, n)
            b = seen(pg, 0)
            pg.mouse.click(*at(pg, b["l"] + 5, (b["t"] + b["b"]) / 2))
            pg.wait_for_timeout(120)
            h = handle(pg, side)
            drag(pg, h, (h[0] + by, h[1]), keys=["Alt"])
            new = seen(pg, 0)
            assert (new["r"] - b["r"]) * px == pytest.approx(grown, abs=1.5)
            pg.keyboard.press("Control+z")
            pg.wait_for_timeout(200)
        go(pg, 2)
        pg.mouse.click(*at(pg, 85, 30 + 30 / 7))
        pg.wait_for_timeout(150)
        e = pg.evaluate("""()=>{const r=[...document.querySelectorAll(
          '.annot-layer .an-endpt')].pop().getBoundingClientRect();
          return [r.left+r.width/2,r.top+r.height/2];}""")
        drag(pg, e, (e[0] - 5 * px, e[1]), keys=["Alt"])
        assert annots(pg, 2)[0]["x2"] == pytest.approx(110, abs=.6)


def test_shift_and_ctrl_while_a_shape_is_drawn(browser, tmp_path):
    """Equal sides, and out from the middle, as they do to a handle."""
    with app(browser, tmp_path, talk([])) as pg:
        tab(pg, "Insert")

        def drawn(keys, dx, dy):
            pg.evaluate("""()=>[...document.querySelectorAll('.shape-tile')]
              .find(b=>b.dataset.shape==='ellipse').click()""")
            p = at(pg, 45, 45)
            drag(pg, p, (p[0] + dx, p[1] + dy), keys=keys)
            b, (left, top, w, h) = seen(pg, 0), page_rect(pg)
            pg.keyboard.press("Control+z")
            pg.wait_for_timeout(200)
            return [round(v) for v in (
                left + b["l"] * w / 100 - p[0], top + b["t"] * h / 100 - p[1],
                (b["r"] - b["l"]) * w / 100, (b["b"] - b["t"]) * h / 100)]

        for keys, by, want in (
                ([], (200, 100), (0, 0, 200, 100)),
                (["Shift"], (200, 100), (0, 0, 200, 200)),
                (["Shift"], (-120, -90), (-120, -120, 120, 120)),
                (["Control"], (60, 40), (-60, -40, 120, 80)),
                (["Control", "Shift"], (60, 40), (-60, -60, 120, 120))):
            assert drawn(keys, *by) == pytest.approx(want, abs=1.5), keys


def test_a_group_keeps_its_name_when_it_is_moved_or_copied(
        browser, tmp_path):
    """Cut and pasted, or copied to another slide, it is still Flow; beside
    the one it was copied from it is Flow copy."""
    slides = talk([box(10, 10, 15, 15, grp=1), box(30, 20, 15, 15, grp=1)],
                  [box(60, 60, 5, 5)])
    slides[0]["slides"][0]["grpmeta"] = {"1": {"name": "Flow"}}
    with app(browser, tmp_path, slides) as pg:
        def names(n):
            return pg.evaluate("""n=>{const s=SemDeckParse(SemDeckFileHtml())
              .presentations[0].slides[n];
              return [...new Set(s.annots.map(a=>a.grp).filter(Boolean))]
                .map(g=>s.grpmeta[g].name);}""", n)

        def press(*keys):
            for k in keys:
                pg.keyboard.press(k)
                pg.wait_for_timeout(200)

        go(pg, 0)
        press("Control+a", "Control+x", "Control+v")
        assert names(0) == ["Flow"]
        press("Control+a", "Control+d")
        assert names(0) == ["Flow", "Flow copy"]
        press("Control+c")
        go(pg, 1)
        press("Control+v")
        assert names(1) == ["Flow copy"]
        press("Control+v")
        assert names(1) == ["Flow copy", "Flow copy 2"]


def test_the_menu_says_the_keys_that_do_the_same(browser, tmp_path):
    with app(browser, tmp_path, talk(
            [box(10, 10, 15, 15, grp=1), box(30, 20, 15, 15, grp=1),
             box(60, 20, 15, 15)])) as pg:
        pg.mouse.click(*mid(pg, 0))
        pg.keyboard.down("Shift")
        pg.mouse.click(*mid(pg, 1))
        pg.keyboard.up("Shift")
        pg.mouse.click(*mid(pg, 1), button="right")
        pg.wait_for_timeout(200)
        keys = pg.evaluate("""()=>Object.fromEntries(
          [...document.querySelectorAll('.sh-menu button')].map(b=>[
            (b.querySelector('.cm-w')||b).textContent.trim(),
            (b.querySelector('kbd,.cm-k')||{}).textContent]))""")
        assert keys["Bring to front"] == "Ctrl+Shift+]"
        assert keys["Send to back"] == "Ctrl+Shift+["
        assert keys["Ungroup"] == "Ctrl+Shift+G"
        pg.keyboard.press("Escape")
        pg.keyboard.press("Control+Shift+]")
        pg.wait_for_timeout(150)
        assert [a["x"] for a in annots(pg)] == [60, 10, 30]
        pg.keyboard.press("Control+Shift+G")
        pg.wait_for_timeout(150)
        assert not any(a.get("grp") for a in annots(pg))


def test_what_is_typed_reaches_everything_picked_in_one_go(
        browser, tmp_path):
    """A flow chart picked with a marquee has its boxes' width to type, not
    the length of its last arrow; a length typed is every line's."""
    with app(browser, tmp_path, talk(
            [box(10, 20, 15, 10), box(45, 20, 20, 10), box(45, 60, 20, 10),
             line(25, 25, 45, 25, c1={"i": 0}, c2={"i": 1}),
             line(55, 30, 55, 60, c1={"i": 1}, c2={"i": 2})],
            [line(10, 20, 30, 20, lock="pos"), line(10, 40, 50, 40),
             line(10, 60, 30, 60)])) as pg:
        go(pg, 0)
        drag(pg, at(pg, 5, 10), at(pg, 80, 80))
        pg.wait_for_timeout(200)
        assert picked(pg) == [0, 1, 2, 3, 4]
        assert pg.locator("#rb-w").is_visible()
        assert not pg.locator("#rb-len").is_visible()
        field(pg, "w", "50")
        wide = [a["w"] for a in annots(pg)[:3]]
        assert wide == [pytest.approx(wide[0])] * 3 and wide[0] < 15
        go(pg, 1)
        pg.keyboard.press("Control+a")
        pg.wait_for_timeout(200)
        field(pg, "len", "100")
        long = [round(a["x2"] - a["x1"], 1) for a in annots(pg, 1)]
        assert long == [20] + [pytest.approx(29.5, abs=.1)] * 2
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(200)
        assert [a["x2"] for a in annots(pg, 1)] == [30, 50, 30]


def test_the_eraser_takes_ink_wherever_it_shows(browser, tmp_path):
    """A highlighter is three times as wide as its line: rubbed near its
    edge, it goes too."""
    ink = {"k": "draw", "x": 20, "y": 30, "w": 40, "h": 2, "brush": "hl",
           "pts": [[0, .5], [.5, .5], [1, .5]], "sw": 18, "color": "#ff6a4d"}
    with app(browser, tmp_path,
             talk([ink, dict(ink, x=60, y=60, rot=90)])) as pg:
        go(pg, 0)
        half = pg.evaluate("""()=>parseFloat(document.querySelector(
          '#deck-stage .annot-layer .an-draw path').getAttribute(
          'stroke-width'))/2""")
        assert half > 18
        tab(pg, "Insert")
        pg.locator("#dc-draw").click()
        pg.select_option("#pen-brush", "eraser")
        # past its edge and the eraser's own width: it stays
        x, y = at(pg, 40, 31)
        drag(pg, (x, y + half + 15), (x + 30, y + half + 15))
        assert len(annots(pg)) == 2
        drag(pg, (x, y + half - 4), (x + 30, y + half - 4))
        assert len(annots(pg)) == 1
        # one on its side, rubbed beside its middle
        x, y = at(pg, 80, 61)
        drag(pg, (x + half - 4, y), (x + half - 4, y + 30))
        assert annots(pg) == []


def test_corners_typed_as_nought_are_square(browser, tmp_path):
    with app(browser, tmp_path, talk([box(10, 10, 30, 30)])) as pg:
        pg.mouse.click(*mid(pg, 0))
        tab(pg, "Object")
        pg.locator("#fmt-rad").click()
        pg.keyboard.type("0")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(200)
        a = annots(pg)[0]
        assert a["shape"] == "roundRect" and a["adj"] == {"adj": 0}
        assert pg.evaluate("document.getElementById('fmt-rad').value") == "0"
        path = pg.evaluate("""()=>document.querySelector(
          '#deck-stage .an-item[data-idx="0"] path').getAttribute('d')""")
        assert "C" not in path


def test_a_picture_from_the_computer_is_in_a_box_of_its_own_shape(
        browser, tmp_path):
    """However tall or flat it is; and changed for another, its caption goes
    along with it."""
    def choose(wide, high, press):
        f = tmp_path / f"{wide}x{high}.png"
        f.write_bytes(base64.b64decode(png(wide, high).split(",")[1]))
        with pg.expect_file_chooser() as fc:
            press()
        fc.value.set_files(str(f))
        pg.wait_for_timeout(700)

    def insert():
        pg.evaluate("document.getElementById('et-image').click()")
        pg.locator("#pic-src button", has_text="From computer").click()

    def shape(a):
        return a["w"] / a["h"] * 16 / 9

    shot = {**pic(10, 20, 40, 40), "src": png(60, 40), "cap": "f1"}
    with app(browser, tmp_path, talk(
            [], [shot, words(10, 61, 40, "Figure {fig}. A caption",
                             style="caption", size=1.7, capOf="f1")])) as pg:
        pg.evaluate("window.showOpenFilePicker=undefined")
        go(pg, 0)
        for wide, high in ((39, 84), (160, 16), (60, 40)):
            choose(wide, high, insert)
            a = annots(pg)[-1]
            assert shape(a) == pytest.approx(wide / high, rel=.01)
            assert a["h"] <= 86 and a["w"] <= 40
        go(pg, 1)
        was = under(pg, 0, 1)
        choose(160, 16, lambda: menu(pg, mid(pg, 0), "Change the picture"))
        assert shape(annots(pg, 1)[0]) == pytest.approx(10, rel=.01)
        assert under(pg, 0, 1) == pytest.approx(was, abs=.3)
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(200)
        assert annots(pg, 1)[1]["y"] == 61
