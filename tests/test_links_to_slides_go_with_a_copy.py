"""A link to a slide goes by the slide's name, and a name means nothing in
another presentation. What is copied there has its links sent to the slides
that came along, or to one there by that name; a link that goes to neither is
taken off, and its words stay.

The rule is run here as it ships; the app is driven by the
``_in_a_browser`` twin.
"""

from __future__ import annotations

import json

from helpers_js import lift_fn, run_json
from junoview import assets

SRC = assets.deck_js()
RULE = "\n".join(lift_fn(SRC, f) for f in ("linksEach", "linksHere"))


def _here(things, came=None, names=()):
    """what the things are after it, and how many links were taken off"""
    it, came, there = map(json.dumps, (
        things, came, [{"sid": s} for s in names]))
    return run_json(f"""{RULE}
      var it={it},n=linksHere(it,{came},{there});
      console.log(JSON.stringify([it,n]));""")


def _to(sid):
    return {"k": "shape", "link": {"to": "slide", "sid": sid}}


def test_one_that_goes_nowhere_is_taken_off():
    got, lost = _here([_to("a"), _to("b")], names=["b"])
    assert got == [{"k": "shape"}, _to("b")]
    assert lost == 1


def test_it_goes_to_the_slide_that_came_along():
    # ...before one that only has its old name
    got, lost = _here([_to("a"), _to("b")], {"a": "new"}, ["a", "b"])
    assert got == [_to("new"), _to("b")]
    assert lost == 0


def test_a_web_address_and_a_script_are_left_alone():
    kept = [{"link": {"to": "url", "href": "https://example.org"}},
            {"link": {"to": "script", "id": "s1"}}]
    assert _here(kept) == [kept, 0]


def test_linked_words_stay_as_words():
    html = ('See <a data-sid="a">the <b>plan</b></a>, <a data-sid="b">the'
            ' map</a> and <a href="https://example.org">a page</a>')
    got, lost = _here([{"k": "text", "html": html}], {"b": "new"})
    assert got[0]["html"] == (
        'See the <b>plan</b>, <a data-sid="new">the map</a> and '
        '<a href="https://example.org">a page</a>')
    assert lost == 1


def test_it_reaches_every_place_words_are_kept():
    a = '<a data-sid="gone">x</a>'
    slide = {"sid": "s", "annots": [
        {"k": "text", "html": a, "states": [{"html": a}]},
        {"k": "table", "rows": [[a, "y"]]},
        # a picture is not read through, and is left as it is
        {"k": "image", "src": a}]}
    got, lost = _here([slide])
    assert got == [{"sid": "s", "annots": [
        {"k": "text", "html": "x", "states": [{"html": "x"}]},
        {"k": "table", "rows": [["x", "y"]]},
        {"k": "image", "src": a}]}]
    assert lost == 3


def test_every_road_into_another_presentation_uses_it():
    """objects, slides, Reuse slides, a move in File control and a file made
    from some of a presentation's slides"""
    body = {f: lift_fn(SRC, f) for f in (
        "pasteBuf", "slidePaste", "slidesPaste", "rsInsert",
        "folderMoveSlides")}
    assert "linksHere(copies,null,pres.slides)" in body["pasteBuf"]
    for f in ("slidePaste", "slidesPaste", "rsInsert"):
        assert "linksOfSlides(" in body[f], f
    assert "linksHere(add,map,list)" in body["folderMoveSlides"]
    assert "linksHere(copies,null,copies)" in SRC
