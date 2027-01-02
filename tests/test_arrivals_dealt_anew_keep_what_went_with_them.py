"""One per click, All together, Quick animate and an entrance picked for
something that leaves: each says when things arrive, and none of them may
lose what else was on those clicks. Run on the real list of clicks
(helpers_clicks).
"""

from __future__ import annotations

from helpers_clicks import clicks

KEEP = "function(m){delete m.after;return m;}"


def _box(y, order=None, **more):
    a = {"k": "rect", "x": 1, "y": y, "w": 5, "h": 5, **more}
    if order is not None:
        a["anim"] = {"type": "fade", "order": order}
    return a


def _list(s):
    """what is on each click, as 'the object' and how"""
    return clicks("timelineOf(s).map(function(c){return c.map(function(q){"
                  "return q.i+q.k+(q.k==='p'?q.j:'');});})", s=s)


def _anew(annots, one=False, dress=KEEP):
    s = {"annots": annots}
    got = clicks(f"(animDeal(s,{'true' if one else 'false'},{dress}),s)",
                 s=s)
    return got["annots"], _list(got)


def test_what_leaves_as_another_arrives_still_does():
    # 0 leaves as 1 arrives, on the third click
    a, c = _anew([_box(0, 0, out=2), _box(20, 2), _box(40, 1)])
    assert c == [["0in"], ["0out", "1in"], ["2in"]]
    # an object that was simply there has an entrance now, and leaves later
    a, c = _anew([_box(0, out=0), _box(20, 0)])
    assert c == [["0in"], ["0out", "1in"]]
    # read before what it leaves with has come, or after: never lost
    a, c = _anew([_box(40, 0, out=1), _box(0, 1)])
    assert c == [["1in"], ["0in"], ["0out"]]


def test_an_object_keeps_how_it_comes_and_its_bullets():
    text = {"k": "text", "text": "a\nb", "x": 1, "y": 50, "w": 9,
            "anim": {"type": "wipe", "order": 4, "dir": "r", "dur": 2,
                     "by": "para", "hl": 1, "after": 3, "parts": [4, 6]}}
    a, c = _anew([_box(0, 0), text, _box(90)])
    assert c == [["0in"], ["1p0"], ["1p1"], ["2in"]]
    assert a[1]["anim"] == {"type": "wipe", "order": 1, "dir": "r",
                            "dur": 2, "by": "para", "hl": 1}
    assert a[2]["anim"] == {"type": "fade", "order": 3}


def test_a_click_nothing_arrives_on_stays_one_after_what_it_followed():
    spot = _box(0, 0, focus={"at": 2, "fx": "spot"})
    a, c = _anew([spot, _box(20, 1), _box(40, 3)])
    assert c == [["0in"], ["1in"], ["0focus"], ["2in"]]
    # pointed at as it comes, it is so still
    spot = _box(20, 1, focus={"at": 1, "fx": "spot"})
    a, c = _anew([_box(40, 0), spot])
    assert c == [["1in", "1focus"], ["0in"]]


def test_all_together_is_one_click_and_what_leaves_has_its_own():
    a, c = _anew([_box(0, 0, out=2), _box(20, 1, out=2), _box(40, 2)],
                 one=True)
    assert c == [["0in", "1in", "2in"], ["0out", "1out"]]


def test_an_entrance_for_what_leaves_comes_before_it_goes():
    """Fade for the picture that goes as the next one comes: it arrives on a
    click of its own put in before that."""
    s = {"annots": [_box(0, out=1), _box(0, 1), _box(9, 0), _box(9)]}
    got = clicks("(s.annots[0].anim={type:'fade',order:arriveOrder(s,"
                 "[s.annots[0],s.annots[3]])},s)", s=s)
    assert _list(got) == [["2in"], ["0in"], ["0out", "1in"]]
    # one that stays arrives at the end, as ever
    assert clicks("arriveOrder(s,[s.annots[3]])", s=s) == 2


def test_what_is_put_on_something_that_leaves_comes_before_it_goes():
    """A motion path for two, one of which has gone by the slide's last
    click: it is one click for both, while both are there."""
    line = {"at": 3, "k": "line", "pts": [[0, 0], [9, 0]]}
    s = {"annots": [_box(0, 0, out=1, paths=[line]),
                    _box(0, 0, paths=[line]), _box(0, 2)]}
    got = clicks("(chsBefore(s,[0,1],function(q){return q.k==='path';}),s)",
                 s=s)
    assert _list(got) == [["0in", "1in"], ["0path", "1path"], ["0out"],
                          ["2in"]]
    # a move the exit was brought in front of goes before it again, with
    # what moves as one with it
    for a in s["annots"][:2]:
        a["paths"] = [{**line, "g": "m1"}]
    got = clicks("(timelineWrite(s,timelineOf(s)),s)", s=s)
    assert _list(got) == [["0in", "1in"], ["0path", "1path"], ["0out"],
                          ["2in"]]


def test_what_is_moved_past_its_exit_leaves_all_the_same():
    """Quick animate: 0 left as 1 came."""
    s = {"annots": [_box(0, 0, out=1), _box(0, 1), _box(0, 2)]}
    move = ("(function(){{var was=timelineOf(s);{}leaveAfter(s,was);"
            "return s;}})()")
    # both are pressed again, in that order
    got = clicks(move.format("s.annots[0].anim.order=3;"
                             "s.annots[1].anim.order=4;"), s=s)
    assert _list(got) == [["2in"], ["0in"], ["0out", "1in"]]
    # ...the other way round, it goes on a click at the end
    got = clicks(move.format("s.annots[1].anim.order=3;"
                             "s.annots[0].anim.order=4;"), s=s)
    assert _list(got) == [["2in"], ["1in"], ["0in"], ["0out"]]
    # one that is not too soon stays where it is
    got = clicks(move.format("s.annots[2].anim.order=3;"), s=s)
    assert got["annots"][0]["out"] == 1
