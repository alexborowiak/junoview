"""Duplicate, empty and Clone, empty in Chromium against the real app:

* the copy of a slide has its boxes with nothing in them, on the slide, in
  the strip, in the show and in PowerPoint, and one Ctrl+Z takes it back;
* each box opens empty, and what is typed in it looks as the first one's did;
* what fills a frame of an empty clone still goes where the first slide's
  object goes;
* a title slide's copy has no title.

What is left of each kind of object is in the plain twin of this file. Opt-in
like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json

import pytest

from app_browser_helpers import app, chromium, pptx_of, slide_xml

W = "Secretword"
SLIDE = {"layout": "blank", "panes": [], "notes": W, "annots": [
    {"k": "text", "oid": "t", "x": 4, "y": 6, "w": 40, "text": W, "size": 5,
     "bg": 0, "anim": {"type": "fade", "order": 0}, "states": [{"text": W}]},
    {"k": "text", "oid": "e", "maths": 1, "x": 4, "y": 30, "w": 30,
     "text": f"$$\\text{{{W}}}$$"},
    {"k": "text", "oid": "s", "shape": "ellipse", "x": 70, "y": 6, "w": 24,
     "fh": 20, "text": W, "size": 4, "fill": 1, "fillc": "#246810"},
    {"k": "chart", "oid": "c", "x": 50, "y": 40, "w": 40, "h": 40,
     "ct": "bar", "cats": [W, "b"], "series": [{"name": W, "ys": [1, 2]}]},
    {"k": "html", "oid": "h", "x": 4, "y": 60, "w": 30, "h": 20,
     "html": f"<b>{W}</b>"}]}


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _slides(pg) -> list[dict]:
    return json.loads(pg.evaluate("JSON.stringify(SemApp.deckPres().slides)"))


def _a(pg, oid: str, si: int = 1) -> dict:
    return next(a for a in _slides(pg)[si]["annots"] if a.get("oid") == oid)


def _press(pg, button: str) -> None:
    pg.evaluate("id=>document.getElementById(id).click()", button)
    pg.wait_for_timeout(700)


def _at(pg, oid: str, si: int = 1) -> tuple[float, float]:
    """the middle of an object of the slide on screen"""
    i = [a.get("oid") for a in _slides(pg)[si]["annots"]].index(oid)
    r = pg.locator(f'#deck .annot-layer .an-item[data-idx="{i}"]').first \
        .bounding_box()
    return r["x"] + r["width"] / 2, r["y"] + r["height"] / 2


def _go(pg, si: int) -> None:
    pg.locator(f'#film-list .film-row[data-idx="{si}"]').click()
    pg.wait_for_timeout(600)


def test_an_empty_copy_shows_nothing_of_the_first(browser, tmp_path):
    with app(browser, tmp_path, [{"name": "talk", "slides": [SLIDE]}]) as pg:
        _press(pg, "hm-dupslide-empty")
        assert len(_slides(pg)) == 2
        assert W not in json.dumps(_slides(pg)[1])
        layer = pg.locator("#deck .annot-layer").first
        assert W not in layer.inner_text()
        assert "Click to add a chart" in layer.inner_text()
        assert "Empty HTML box" in layer.inner_text()
        assert W not in pg.locator(
            '#film-list .film-row[data-idx="1"]').inner_text()
        # the shape waits for its words: in PowerPoint it is the shape alone
        xml = slide_xml(pptx_of(pg, "2"))[0]
        assert 'prst="ellipse"' in xml and "<a:t>" not in xml
        pg.keyboard.press("Escape")
        # and it is one step to undo
        pg.mouse.click(*_at(pg, "h"))
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(600)
        assert len(_slides(pg)) == 1


def test_each_box_opens_empty_and_keeps_its_look(browser, tmp_path):
    with app(browser, tmp_path, [{"name": "talk", "slides": [SLIDE]}]) as pg:
        _press(pg, "hm-dupslide-empty")
        for oid, size in (("t", 5), ("s", 4)):
            pg.mouse.dblclick(*_at(pg, oid))
            pg.wait_for_timeout(500)
            pg.keyboard.type("Mine")
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(500)
            a = _a(pg, oid)
            assert (a["text"], a["size"]) == ("Mine", size), a
            assert "ph" not in a and "states" not in a, a
        assert _a(pg, "s")["shape"] == "ellipse"
        pg.mouse.dblclick(*_at(pg, "e"))
        pg.wait_for_selector("#eq-src")
        assert pg.input_value("#eq-src") == ""


def test_what_fills_an_empty_clone_follows_the_first_slide(browser, tmp_path):
    with app(browser, tmp_path, [{"name": "talk", "slides": [SLIDE]}]) as pg:
        _press(pg, "hm-cloneslide-empty")
        pg.mouse.click(*_at(pg, "c"))
        pg.wait_for_timeout(700)
        made = _a(pg, "c")
        assert made["k"] == "chart" and W not in json.dumps(made)
        _go(pg, 0)
        pg.mouse.click(*_at(pg, "c", 0))
        pg.wait_for_timeout(300)
        for _ in range(4):
            pg.keyboard.press("ArrowLeft")
        pg.wait_for_timeout(900)
        first, second = _a(pg, "c", 0), _a(pg, "c")
        assert first["x"] < made["x"] - 0.5
        assert second["x"] == pytest.approx(first["x"], abs=0.05)
        # each has its own numbers
        assert W in json.dumps(first) and W not in json.dumps(second)


def test_an_empty_copy_of_a_title_slide_has_no_title(browser, tmp_path):
    s = {"layout": "title", "panes": [], "annots": [], "title": W, "sub": W}
    with app(browser, tmp_path, [{"name": "talk", "slides": [s]}]) as pg:
        _press(pg, "hm-dupslide-empty")
        assert W not in json.dumps(_slides(pg)[1])
        said = pg.locator("#deck .annot-layer").first.inner_text()
        assert W not in said and "Click to edit title" in said
