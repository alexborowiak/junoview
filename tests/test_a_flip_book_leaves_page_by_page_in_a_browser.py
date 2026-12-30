# ruff: noqa: F811
"""A flip book's pages are slides of their own in a .pptx, and each holds
only the clicks made while it is up, in a browser.

What arrived before a page was turned to is there on it, what left is gone,
and what comes later is not there yet. The slide's transition is the first
page's alone.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import re

from app_browser_helpers import pptx_boxes, pptx_clicks
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_export_a_range_of_slides_in_a_browser import some_pptx
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)


def _text(words, y, **kw):
    return {"k": "text", "x": 5, "y": y, "w": 40, "text": words, **kw}


def _book(fid, **kw):
    return {"k": "flip", "fid": fid, "x": 55, "y": 20, "w": 30, "h": 50,
            "frames": [{"src": SQUARE, "label": n} for n in "abc"], **kw}


def _fade(order, **kw):
    return {"type": "fade", "order": order, **kw}


SMALL = {"k": "image", "x": 90, "y": 80, "w": 8, "h": 14, "src": SQUARE}
DECK = [
    {"layout": "blank", "sid": "s0", "trans": "fade", "annots": [
        SMALL, _text("Before", 10, anim=_fade(0)), _text("Leaves", 25, out=0),
        _book("f0", anim=_fade(1)), _text("After", 60, anim=_fade(2))]},
    {"layout": "blank", "sid": "s1", "annots": [
        SMALL, _text("one\ntwo\nthree", 10,
                     anim=_fade(0, by="para", sync="f1")), _book("f1")]},
    {"layout": "blank", "sid": "s2", "annots": [
        SMALL, _book("f2", stretch=1)]},
]


def test_what_an_object_turns_into_is_on_the_page_it_does_it_on(open_deck):
    """a chart, words with a mark on them and code, their steps between the
    book's pages: each page has them as they are when it comes, and what they
    turn into while it is up, on its clicks"""
    chart = {"k": "chart", "oid": "c", "x": 5, "y": 55, "w": 30, "h": 30,
             "ct": "bar", "cats": ["a", "b"], "series": [
                 {"name": "N", "ys": [1, 2]}],
             "states": [{"ct": "line", "at": 1}, {"ct": "pie", "at": 3}]}
    words = _text("Profit went up", 10, oid="w", size=5, states=[
        {"text": "Up went the Profit", "at": 3}])
    mark = {"k": "draw", "oid": "m", "x": 5, "y": 10, "w": 10, "h": 5,
            "pts": [[0, 0], [1, 1]], "anim": _fade(0),
            "mk": {"f": "circle", "on": "w", "t": [0, 6], "w": "Profit"}}
    code = {"k": "code", "oid": "k", "x": 60, "y": 70, "w": 30,
            "lang": "python", "text": "a = 1\nb = 2", "name": "Sum",
            "walk": {"s": [{"l": "1"}, {"l": "2"}]}}
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        SMALL, _book("f0", pgAt=[2, 4]), chart, words, mark, code]}])
    z = some_pptx(pg, "1")
    pages = [f"ppt/slides/slide{n}.xml" for n in (1, 2, 3)]
    # (all but the page itself, the small picture and the book's)
    on = [[k for k in pptx_boxes(z, p)
           if k not in ("Slide", "a", "b", "c") and "Picture" not in k]
          for p in pages]
    step = "Text box, step {} of 2".format
    place = "Circle, place {} of 2".format
    lit = "Sum, step {} of 2".format
    assert on == [
        ["Chart 4", "Chart 5", step(1), place(1), "Sum"],
        ["Chart 4", "Chart 5", step(1), step(2), place(1), place(2), "Sum"],
        ["Chart 4", step(2), place(2), lit(2), lit(1), "Sum"]], on
    turned = [("exit", "Chart 4"), ("entr", "Chart 5")]
    assert pptx_clicks(z, pages[0]) == [[("entr", place(1))], turned]
    assert pptx_clicks(z, pages[1]) == [turned + [
        ("exit", step(1)), ("entr", step(2)),
        ("exit", place(1)), ("entr", place(2))]]
    # (the code's own come after everything else)
    assert pptx_clicks(z, pages[2]) == [
        [("entr", lit(1)), ("exit", "Sum")],
        [("entr", lit(2)), ("exit", lit(1))]]


def test_a_book_resized_freely_keeps_its_shape(open_deck):
    """Its pages fill the box on the slide; any other book's keep their
    own shape inside it (the pictures here are square)."""
    z = some_pptx(open_deck(DECK), "1-3")
    w, h = map(int, re.search(r'sldSz cx="(\d+)" cy="(\d+)"', z.read(
        "ppt/presentation.xml").decode("utf-8")).groups())

    def book(n):
        xml = z.read(f"ppt/slides/slide{n}.xml").decode("utf-8")
        sizes = [[int(v) for v in s] for s in re.findall(
            r'<p:pic>.*?<a:ext cx="(\d+)" cy="(\d+)"/>.*?</p:pic>', xml,
            re.S)]
        cx, cy = max(sizes)
        return round(cx / w * 100, 1), round(cy / h * 100, 1)
    assert book(7) == (30, 50)
    assert book(1) == (28.1, 50)


def test_each_page_holds_its_own_clicks(open_deck):
    pg = open_deck(DECK)
    z = some_pptx(pg, "1-2")
    pages = [z.read(f"ppt/slides/slide{n}.xml").decode("utf-8")
             for n in range(1, 7)]
    assert "ppt/slides/slide7.xml" not in z.namelist()
    words = [re.findall(r"<a:t>([^<]+)</a:t>", x) for x in pages]
    clicks = [x.count('nodeType="clickEffect"') for x in pages]
    # Before, and the figure, each on a click; then the figure alone turns;
    # then After on a click of its own
    assert words[:3] == [["Before", "Leaves"], ["Before"],
                         ["Before", "After"]]
    assert clicks[:3] == [2, 0, 1]
    assert pages[0].count('presetClass="exit"') == 1
    assert "exit" not in pages[1] + pages[2]
    # a book that turns with the bullets: each page has the bullets so far
    assert words[3:] == [["one"], ["one", "two"], ["one", "two", "three"]]
    assert clicks[3:] == [1, 0, 0]
    # and the slide arrives once
    assert ["<p:transition" in x for x in pages] == [True] + [False] * 5
