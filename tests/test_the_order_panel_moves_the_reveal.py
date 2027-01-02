""""Order on this slide" moves the reveal as well as the numbers.

The panel sets "the order things are numbered and revealed in", and Quick
animate writes both orders, so the panel's arrows must write the reveal
order as well as the reading order (`rord`). The clicks things arrive on are
dealt back out in the new reading order. Run here on the real list of
clicks (helpers_clicks).
"""

from __future__ import annotations

from helpers_clicks import JS, clicks
from helpers_js import lift_fn

RD = lift_fn(JS, "rdDeal") + "\n" + lift_fn(JS, "rdAnimFollow") + "\n"


def _box(order=None, **more):
    a = {"k": "rect", "x": 1, "y": 1, "w": 5, "h": 5, **more}
    if order is not None:
        a["anim"] = {"type": "fade", "order": order}
    return a


def _follow(annots, ord_):
    """the slide's objects once they are read in the order `ord_`"""
    return clicks("(rdAnimFollow(s,ord),s.annots)", RD,
                  s={"annots": annots}, ord=ord_)


def _orders(annots):
    return [a["anim"]["order"] if "anim" in a else "-" for a in annots]


def test_the_clicks_follow_the_new_reading_order():
    # the first click is order 0, and it moves like any other
    was = [_box(0), {"k": "text", "text": "x"}, _box(1), _box(2)]
    assert _orders(_follow(was, [3, 0, 1, 2])) == [1, "-", 2, 0]
    # and back again is as it was
    assert _orders(_follow(_follow(was, [3, 0, 1, 2]), [0, 1, 2, 3])) \
        == [0, "-", 1, 2]


def test_a_shared_click_stays_shared_and_unanimated_things_stay_put():
    was = [_box(0), _box(0), _box(), _box(1)]
    assert _orders(_follow(was, [0, 2, 3, 1])) == [0, 1, "-", 0]


def test_bullets_and_steps_go_along_with_their_object():
    """Three bullets are three clicks: the picture read before them comes
    before all three, and the other after all three."""
    text = {"k": "text", "text": "a\nb\nc", "x": 1, "y": 1, "w": 9,
            "anim": {"type": "fade", "order": 0, "by": "para"}}
    got = _follow([text, _box(1), _box(2)], [1, 0, 2])
    assert _orders(got) == [1, 0, 4]
    assert "parts" not in got[0]["anim"]
    assert _orders(_follow(got, [0, 1, 2])) == [0, 3, 4]
    # what it turns into, on a click of its own straight after
    turns = _box(0, states=[{"fillc": "#ff0000", "at": 1}])
    got = _follow([turns, _box(2)], [1, 0])
    assert _orders(got) == [1, 0]
    # (a run of steps again: it needs no clicks of its own written down)
    assert "at" not in got[0]["states"][0]


def test_a_bullet_further_on_never_comes_before_the_first():
    """The second bullet shares a picture's click. Read last, the box brings
    it along; the picture does not wait for it."""
    text = {"k": "text", "text": "a\nb", "x": 1, "y": 1, "w": 9,
            "anim": {"type": "fade", "order": 0, "by": "para",
                     "parts": [0, 1]}}
    got = _follow([text, _box(1), _box(2)], [1, 2, 0])
    a = got[0]["anim"]
    assert _orders(got) == [2, 0, 1] and a.get("parts") in (None, [2, 3])


def test_an_exit_stays_on_its_click_and_never_comes_before_the_entrance():
    # the first leaves as the third arrives, and still does
    got = _follow([_box(0, out=2), _box(1), _box(2)], [1, 0, 2])
    assert _orders(got) == [1, 0, 2] and got[0]["out"] == 2
    # read last, it arrives on the click it left on: it leaves on the next
    got = _follow([_box(0, out=1), _box(1)], [1, 0])
    assert _orders(got) == [1, 0] and got[0]["out"] == 2


def test_the_panel_calls_it_on_every_nudge():
    assert ("      s2.rord=ord.map(function(i){return s2.annots[i].oid;});\n"
            "      rdAnimFollow(s2,ord);") in JS
