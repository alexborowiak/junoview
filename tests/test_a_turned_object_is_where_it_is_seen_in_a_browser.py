# ruff: noqa: F811
"""A turned object is worked with where it is seen, in a browser.

A box turned on the page keeps its own width, height and corner, which is
not the outline that shows. What a person does to it goes by the outline: a
marquee, snapping, an arrow's end, a pin, a stretch of several objects, a
comment's marker and a caption. What is typed or copied goes by its own box.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import math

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


def marker(pg, sel):
    """Where a small thing on the page is, in per cent of it."""
    return pg.evaluate("""s=>{const e=document.querySelector(s);
      if(!e) return null;
      const r=e.getBoundingClientRect(),
        o=document.querySelector('#deck-stage .annot-layer')
          .getBoundingClientRect();
      return [(r.left-o.left)/o.width*100,(r.top-o.top)/o.height*100,
        (r.right-o.left)/o.width*100,(r.bottom-o.top)/o.height*100];}""", sel)


def ends(pg, i):
    """Where line i is drawn from and to, in pixels of the page."""
    return pg.evaluate("""i=>{const p=document.querySelector(
      '#deck-stage .annot-layer .an-arrow-line[data-idx="'+i+'"]'),
      L=p.getTotalLength(),a=p.getPointAtLength(0),b=p.getPointAtLength(L);
      return [[a.x,a.y],[b.x,b.y]];}""", i)


def test_a_marquee_and_a_snap_go_by_the_outline(browser, tmp_path):
    # a bar 40 by 4, stood on end: it shows at 48.9 to 51.1 across
    with app(browser, tmp_path, talk(
            [box(30, 50, 40, 4, rot=90), box(4, 10, 12, 10)])) as pg:
        b = seen(pg, 0)
        assert b["r"] - b["l"] < 3 and b["b"] - b["t"] > 60
        drag(pg, at(pg, b["l"] - 4, b["t"] - 4), at(pg, b["r"] + 4, b["b"] + 4))
        assert picked(pg) == [0]
        pg.keyboard.press("Escape")
        # round the box it would have lying down, which shows only its middle
        drag(pg, at(pg, 27, 46), at(pg, 73, 58))
        assert picked(pg) == []
        # another thing's edge meets the edge that shows...
        m, w = mid(pg, 1), page_rect(pg)[2]
        drag(pg, m, (m[0] + (b["l"] - 16 - 0.25) / 100 * w, m[1] + 30))
        assert annots(pg)[1]["x"] + 12 == pytest.approx(b["l"], abs=0.03)
        # ...and not one that does not (30, where the lying box would start)
        m = mid(pg, 1)
        drag(pg, m, (m[0] + (30.25 - b["l"]) / 100 * w, m[1]))
        assert annots(pg)[1]["x"] + 12 == pytest.approx(30.25, abs=0.1)


def test_an_arrow_meets_the_edge_of_what_is_turned(browser, tmp_path):
    with app(browser, tmp_path, talk([
            box(10, 40, 30, 6, rot=90), box(60, 40, 30, 6, rot=45),
            line(25, 43, 75, 43, c1={"i": 0}, c2={"i": 1}),
            box(60, 80, 24, 8, "ellipse", rot=60),
            line(25, 43, 75, 84, c1={"i": 0}, c2={"i": 3}, bend="h"),
            box(40, 8, 12, 16, "triangle"),
            line(25, 43, 46, 16, c1={"i": 0}, c2={"i": 5}, bend="h")])) as pg:
        _l, _t, W, H = page_rect(pg)

        def off(i, p, round_=False):
            """How far pixel p is from the middle of box i, in halves of it
            along its own axes: 1 is on its edge."""
            a = annots(pg)[i]
            t = math.radians(a.get("rot", 0))
            dx = p[0] - (a["x"] + a["w"] / 2) / 100 * W
            dy = p[1] - (a["y"] + a["h"] / 2) / 100 * H
            u = (dx * math.cos(t) + dy * math.sin(t)) / (a["w"] / 200 * W)
            v = (dy * math.cos(t) - dx * math.sin(t)) / (a["h"] / 200 * H)
            return math.hypot(u, v) if round_ else max(abs(u), abs(v))

        straight, elbow, tri = ends(pg, 2), ends(pg, 4), ends(pg, 6)
        # (the line stops a little short of its head's point)
        assert off(0, straight[0]) == pytest.approx(1, abs=0.15)
        assert off(1, straight[1]) == pytest.approx(1, abs=0.35)
        assert off(3, elbow[1], True) == pytest.approx(1, abs=0.35)
        # level into the side of a triangle, which is halfway across its box
        left = (40 + 12 / 4) / 100 * W
        assert abs(tri[1][0] - left) < 12


def test_an_arrows_end_takes_hold_of_what_shows(browser, tmp_path):
    with app(browser, tmp_path, talk([box(30, 47, 40, 6, rot=90),
                                      line(5, 20, 15, 20)])) as pg:
        pg.mouse.click(*at(pg, 10, 20))
        end = pg.locator('.an-endpt.sel').last.bounding_box()
        p = (end["x"] + end["width"] / 2, end["y"] + end["height"] / 2)
        drag(pg, p, at(pg, 50, 25))         # on the bar, high up
        assert annots(pg)[1].get("c2") == {"i": 0}
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(300)
        drag(pg, p, at(pg, 36, 50))         # where it would lie, were it flat
        assert "c2" not in annots(pg)[1]


def test_a_stretch_widens_what_lies_on_its_side(browser, tmp_path):
    with app(browser, tmp_path, talk([
            box(10, 30, 16, 16), box(40, 35, 20, 10, rot=90),
            words(66, 40, 20, "Depth", rot=90)])) as pg:
        was = [seen(pg, i) for i in range(3)]
        pg.keyboard.press("Control+a")
        pg.wait_for_timeout(200)
        h = handle(pg, "e", True)
        drag(pg, h, (h[0] + 120, h[1]))
        now = [seen(pg, i) for i in range(3)]
        for a, b in zip(was, now, strict=True):       # nothing is taller
            assert b["b"] - b["t"] == pytest.approx(a["b"] - a["t"], abs=0.4)
        for i in (0, 1):                               # the shapes are wider
            k = (now[i]["r"] - now[i]["l"]) / (was[i]["r"] - was[i]["l"])
            assert k > 1.1
        # and the frame is still round them
        f = marker(pg, ".an-selframe")
        assert f[1] == pytest.approx(min(b["t"] for b in now), abs=0.5)
        assert f[3] == pytest.approx(max(b["b"] for b in now), abs=0.5)


def test_pinned_typed_and_cloned_it_keeps_its_place_and_size(
        browser, tmp_path):
    with app(browser, tmp_path, talk(
            [box(40, 40, 20, 6, rot=90)], [box(20, 20, 30, 20, rot=30)],
            [words(20, 40, 24, "Depth (km)", rot=90),
             box(45, 40, 12, 12)])) as pg:
        # pinned to a corner, it does not move
        was = mid(pg, 0)
        menu(pg, was, "Arrange", "Pin to a corner", "Bottom right")
        assert annots(pg)[0]["anch"] == "br"
        assert mid(pg, 0) == pytest.approx(was, abs=0.6)
        # a width typed is the width kept, whatever is typed after it
        go(pg, 1)
        pg.mouse.click(*mid(pg, 0))
        for name, v in (("#rb-w", "100"), ("#rb-x", "50"), ("#rb-y", "60")):
            pg.locator(name).click()
            pg.keyboard.press("Control+a")
            pg.keyboard.type(v)
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(150)
        assert pg.locator("#rb-w").input_value() == "100"
        # a clone is as wide as what it is a clone of, and clear of it; it
        # stays so when the first one is turned
        go(pg, 2)
        menu(pg, mid(pg, 0), "Add a clone")
        a = annots(pg, 2)
        assert a[2]["w"] == pytest.approx(24, abs=0.01)
        p, q = seen(pg, 0), seen(pg, 2)
        assert q["l"] >= p["r"] or q["r"] <= p["l"] \
            or q["t"] >= p["b"] or q["b"] <= p["t"]
        pg.keyboard.press("Escape")
        pg.mouse.click(*mid(pg, 0))
        pg.keyboard.press("Alt+ArrowRight")
        pg.wait_for_timeout(300)
        a = annots(pg, 2)
        assert a[0]["rot"] == a[2]["rot"] == 105
        assert a[2]["w"] == pytest.approx(24, abs=0.01)


def test_what_goes_with_it_is_beside_what_shows(browser, tmp_path):
    with app(browser, tmp_path, talk(
            [box(-8, 47, 30, 6, rot=90)], [
                {"k": "image", "x": 30, "y": 30, "w": 40, "h": 29, "rot": 90,
                 "src": PIC}])) as pg:
        # the whole bar is on the page, though the box it has is not
        b = seen(pg, 0)
        assert 0 < b["l"] and 0 < b["t"]
        assert not pg.evaluate("document.querySelector('.an-item')"
                               ".classList.contains('an-offpage')")
        # a comment's marker is at the corner that shows
        pg.mouse.click(*mid(pg, 0))
        pg.keyboard.press("Control+Alt+m")
        pg.wait_for_timeout(400)
        pg.keyboard.type("Check the scale")
        pg.keyboard.press("Control+Enter")
        pg.wait_for_timeout(400)
        b, m = seen(pg, 0), marker(pg, ".cmt-pin")
        assert abs((m[0] + m[2]) / 2 - b["r"]) < 2
        assert abs((m[1] + m[3]) / 2 - b["t"]) < 3
        # a caption goes under the picture as it stands, as wide as it is
        go(pg, 1)
        menu(pg, mid(pg, 0), "Add a caption")
        b, c = seen(pg, 0), seen(pg, 1)
        assert b["b"] <= c["t"] < b["b"] + 3
        assert c["l"] == pytest.approx(b["l"], abs=0.3)
        assert c["r"] - c["l"] == pytest.approx(b["r"] - b["l"], abs=0.3)


def test_tidying_and_laying_out_go_by_the_outline(browser, tmp_path):
    board = {"name": "board", "kind": "starboard", "slides": [
        {"layout": "blank", "annots": [
            box(0, 40, 10, 10), box(150, 40, 160, 6, rot=90)]}]}
    with app(browser, tmp_path, talk(
            # its lying box starts a hair off the other's edge; what shows
            # is nowhere near it
            [box(30, 50, 40, 4, rot=90), box(31, 20, 10, 10)],
            [box(5, 5, 10, 10), box(20, 5, 10, 10), box(35, 5, 10, 10),
             box(0, 60, 30, 4, rot=90), box(40, 65, 10, 10),
             box(60, 61, 10, 10)]) + [board]) as pg:
        pg.locator(".rbn-tabs button", has_text="Design").first.click()
        pg.locator("#dsg-tidy").click()
        pg.wait_for_timeout(300)
        assert pg.locator("#tidy-ov-sub").inner_text() == "Nothing to tidy"
        pg.keyboard.press("Escape")
        # three laid out like the row above them: its gaps, 5 per cent
        go(pg, 1)
        pg.mouse.click(*mid(pg, 3))
        pg.keyboard.down("Shift")
        pg.mouse.click(*mid(pg, 4))
        pg.mouse.click(*mid(pg, 5))
        pg.keyboard.up("Shift")
        menu(pg, mid(pg, 3), "More", "Arrange these like a group you click")
        pg.mouse.click(*mid(pg, 1))
        pg.wait_for_timeout(300)
        a, b, c = (seen(pg, i) for i in (3, 4, 5))
        assert a["l"] == pytest.approx(5, abs=0.1)
        assert b["l"] - a["r"] == pytest.approx(5, abs=0.1)
        assert c["l"] - b["r"] == pytest.approx(5, abs=0.1)
        # everything on a board is the room it shows, and in the middle
        pg.evaluate("SemApp.deckChoose('board')")
        pg.wait_for_timeout(900)
        pg.keyboard.press("End")
        pg.wait_for_timeout(900)
        got = pg.evaluate("""()=>{const q=s=>document.querySelector(s)
          .getBoundingClientRect(),a=q('.an-item[data-idx="0"]'),
          b=q('.an-item[data-idx="1"]'),s=q('#deck-stage');
          return [a.left-s.left,s.right-b.right,b.top-s.top,
            s.bottom-b.bottom];}""")
        assert min(got) > 0
        assert got[0] == pytest.approx(got[1], abs=90)
