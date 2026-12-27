# ruff: noqa: F811
"""What is drawn on an object, and a line joined to it, in one drag, copy or
press of the eye, in Chromium against the real app.

A mark (48q) goes by its object and a joined line's ends by the objects they
are on, so neither is among the things a drag, an arrow key or a paste moves
by itself.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    _click,
    open_deck,
)
from test_motion_paths_in_a_browser import _deck, _sh, _undo
from test_point_out_in_a_browser import _open, _tile

A, B, LINE, PIC, M1, M2 = range(6)
LAYER = "#deck-stage .annot-layer"
# Its stored ends are where it was first drawn; it is seen between the boxes.
JOINED = {"k": "arrow", "oid": "l", "x1": 5, "y1": 90, "x2": 12, "y2": 90,
          "sw": 3, "c1": {"i": A}, "c2": {"i": B}}


def _all(pg, s=0):
    return pg.evaluate("s=>SemApp.deckPres().slides[s].annots", s)


def _at(pg, i):
    """the middle of what is drawn of object i, on the screen"""
    return pg.evaluate(
        "([l,i])=>{const r=(document.querySelector(l+' .an-item[data-idx=\"'"
        "+i+'\"]')||document.querySelector(l+' .an-arrow-line[data-idx=\"'"
        "+i+'\"]')).getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]}", [LAYER, i])


def _shown(pg, i):
    return pg.evaluate(
        "([l,i])=>{const e=document.querySelector(l+' .an-item[data-idx=\"'"
        "+i+'\"]')||document.querySelector(l+' .an-arrow-line[data-idx=\"'"
        "+i+'\"]');return !!e&&e.getClientRects().length>0}", [LAYER, i])


def _near(p, q, by=1.5):
    return all(abs(a - b) <= by for a, b in zip(p, q, strict=True))


def _on(mark, thing):
    """(a mark is drawn as by hand, its middle a little off, never the same)"""
    return _near(mark, thing, 6)


@pytest.fixture
def pg(open_deck):
    """two boxes, a line between them, and a mark on each box"""
    pg = open_deck(_deck(_sh(10, 20, oid="a"), _sh(60, 60, oid="b"), JOINED)
                   + [{"layout": "blank", "sid": "s1", "bg": "#ffffff",
                       "annots": []}])
    for i in (A, B):
        _open(pg, i)
        _tile(pg, "mk-box")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
    got = _all(pg)
    assert [a.get("mk", {}).get("on") for a in got[4:]] == ["a", "b"], got
    return pg


def _drag(pg, i, dx, dy, held=None, escape=False):
    x, y = _at(pg, i)
    if held:
        pg.keyboard.down(held)
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x + dx / 2, y + dy / 2, steps=4)
    pg.mouse.move(x + dx, y + dy, steps=4)
    pg.wait_for_timeout(80)
    seen = [_at(pg, k) for k in (A, B, LINE, M1, M2)]
    if escape:
        pg.keyboard.press("Escape")
        pg.mouse.move(x + dx + 20, y + dy + 20, steps=2)
    pg.mouse.up()
    if held:
        pg.keyboard.up(held)
    pg.wait_for_timeout(400)
    return seen


@pytest.mark.parametrize("held", [None, "Alt"])
def test_escape_puts_the_mark_back_with_its_object(pg, held):
    _click(pg, A)
    was, saw = json.dumps(_all(pg)), [_at(pg, i) for i in range(6)]
    seen = _drag(pg, A, 150, 90, held, escape=True)
    if not held:                   # the mark and the line went along
        assert _near(seen[0], [saw[A][0] + 150, saw[A][1] + 90], 12), seen
        assert _near(seen[3], seen[0], 12), seen
        assert not _near(seen[2], saw[LINE], 20), seen
    assert json.dumps(_all(pg)) == was
    for i in range(6):
        assert _near(_at(pg, i), saw[i]), i


def test_a_drag_takes_the_mark_and_one_undo_brings_both_back(pg):
    _click(pg, A)
    saw = [_at(pg, i) for i in range(6)]
    _drag(pg, A, 150, 90)
    a, m = _at(pg, A), _at(pg, M1)
    assert not _near(a, saw[A], 60) and _on(m, a), (a, m)
    assert _near(_at(pg, M2), saw[M2])
    _undo(pg)
    for i in range(6):
        assert _near(_at(pg, i), saw[i]), i


def test_an_alt_drag_copies_the_mark_with_its_object(pg):
    _click(pg, A)
    saw = [_at(pg, i) for i in range(6)]
    _drag(pg, A, 150, 90, "Alt")
    got = _all(pg)
    new = got[6:]
    assert sorted(a["k"] for a in new) == ["draw", "rect"], got
    box = next(a for a in new if a["k"] == "rect")
    mark = next(a for a in new if a["k"] == "draw")
    assert mark["mk"]["on"] == box["oid"] and box["oid"] != "a"
    for i in range(6):                # the first ones stayed
        assert _near(_at(pg, i), saw[i]), i
    assert _on(_at(pg, got.index(mark)), _at(pg, got.index(box)))


def test_duplicate_in_the_layers_list_copies_the_mark_too(pg):
    pg.evaluate("(()=>{const p=document.querySelector('#selpane');"
                "if(!p||p.hidden) document.querySelector("
                "'[data-pane=selpane]').click();})()")
    pg.wait_for_timeout(600)
    pg.evaluate("(()=>{const r=document.querySelector("
                "'#selpane .sp-kind.k-rect').closest('.sp-row');"
                "r.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,"
                "cancelable:true,clientX:300,clientY:300,button:2}));})()")
    pg.wait_for_timeout(300)
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>"
                "b.getClientRects().length&&/^Duplicate/.test("
                "b.textContent.trim())&&b.closest('.sh-menu,.sp-menu,"
                "[role=menu]')).click()")
    pg.wait_for_timeout(500)
    new = _all(pg)[6:]
    assert sorted(a["k"] for a in new) == ["draw", "rect"], new
    assert new[1]["mk"]["on"] == new[0]["oid"], new


def test_the_arrow_keys_move_a_mark_once(pg):
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+a")
    pg.wait_for_timeout(200)
    saw = [_at(pg, i) for i in range(6)]
    for _ in range(5):
        pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(300)
    by = [_at(pg, i)[0] - saw[i][0] for i in range(6)]
    assert by[0] > 2 and all(abs(b - by[0]) <= 1.5 for b in by), by


def test_all_of_it_on_another_slide(pg):
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+a")
    pg.keyboard.press("Control+c")
    saw = [_at(pg, i) for i in range(6)]
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(500)
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(700)
    got = _all(pg, 1)
    assert [a["k"] for a in got] == [a["k"] for a in _all(pg)], got
    line = got[LINE]
    assert [line["c1"]["i"], line["c2"]["i"]] == [A, B]
    assert [got[M1]["mk"]["on"], got[M2]["mk"]["on"]] \
        == [got[A]["oid"], got[B]["oid"]]
    # each mark on a click of its own, in the order they had
    assert got[M1]["anim"]["order"] < got[M2]["anim"]["order"], got
    for i in range(6):
        assert _near(_at(pg, i), saw[i], 3), i


def test_repeated_on_the_other_slides(pg):
    """The line comes with what it joins; the marks were not picked."""
    for i, more in ((A, False), (B, True)):
        _click(pg, i, shift=more)
    x, y = _at(pg, LINE)
    pg.keyboard.down("Shift")
    pg.mouse.click(x, y)
    pg.keyboard.up("Shift")
    pg.wait_for_timeout(200)
    was, saw = json.dumps(_all(pg)), [_at(pg, i) for i in range(6)]
    x, y = _at(pg, A)
    pg.mouse.click(x, y, button="right")
    pg.wait_for_timeout(400)
    pg.evaluate("[...document.querySelectorAll('#canvas-menu button')].find("
                "b=>b.textContent.trim()==='All other slides').click()")
    pg.wait_for_timeout(500)
    got = _all(pg, 1)
    assert sorted(a["k"] for a in got) == [
        "arrow", "draw", "draw", "rect", "rect"], got
    at = {a["oid"]: i for i, a in enumerate(got)}
    line = next(a for a in got if a["k"] == "arrow")
    ends = [got[line[c]["i"]] for c in ("c1", "c2")]
    assert [(e["k"], round(e["x"])) for e in ends] == [("rect", 10),
                                                       ("rect", 60)], got
    on = [a["mk"]["on"] for a in got if a["k"] == "draw"]
    assert on == [e["oid"] for e in ends], got
    assert json.dumps(_all(pg)) == was
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(600)
    assert _near(_at(pg, got.index(line)), saw[LINE], 3)
    for i, m in ((0, M1), (1, M2)):
        assert _near(_at(pg, at[ends[i]["oid"]]), saw[(A, B)[i]])
        mark = next(a for a in got if a.get("mk", {}).get("on") == on[i])
        assert _near(_at(pg, got.index(mark)), saw[m], 3)
    _undo(pg)
    assert not _all(pg, 1) and json.dumps(_all(pg)) == was


def test_a_line_alone_lands_where_it_was_seen(pg):
    pg.keyboard.press("Escape")
    x, y = _at(pg, LINE)
    pg.mouse.click(x, y)
    pg.wait_for_timeout(250)
    pg.keyboard.press("Control+c")
    saw = _at(pg, LINE)
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(500)
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(600)
    got = _all(pg, 1)
    assert [a["k"] for a in got] == ["arrow"], got
    assert "c1" not in got[0] and "c2" not in got[0]
    assert _near(_at(pg, 0), saw, 3)


def test_the_eye_hides_the_mark_and_leaves_the_line(pg):
    pg.evaluate("(()=>{const p=document.querySelector('#selpane');"
                "if(!p||p.hidden) document.querySelector("
                "'[data-pane=selpane]').click();})()")
    pg.wait_for_timeout(600)
    saw = [_at(pg, i) for i in range(6)]

    pg.evaluate("(()=>{const r=document.querySelector("
                "'#selpane .sp-kind.k-rect').closest('.sp-row');"
                "[...r.querySelectorAll('button')].find(b=>/^Hide/.test("
                "b.title+(b.getAttribute('aria-label')||''))).click();})()")
    pg.wait_for_timeout(400)
    got = _all(pg)
    hid = [i for i in range(6) if got[i].get("hide")]
    assert hid in ([A, M1], [B, M2]), (hid, got)
    assert _near(_at(pg, LINE), saw[LINE], 2)
    assert not _shown(pg, hid[1])
    _undo(pg)
    assert not any(a.get("hide") for a in _all(pg))
    for i in range(6):
        assert _near(_at(pg, i), saw[i], 2), i


def test_escape_while_several_are_resized(pg):
    _click(pg, A)
    _click(pg, B, shift=True)
    was, saw = json.dumps(_all(pg)), [_at(pg, i) for i in range(6)]
    x, y = pg.evaluate("(()=>{const r=document.querySelector('#deck-stage "
                       ".an-selframe .an-rs-se').getBoundingClientRect();"
                       "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x - 160, y - 110, steps=6)
    pg.wait_for_timeout(80)
    # each mark is on its object as it shrinks
    assert not _near(_at(pg, B), saw[B], 30)
    assert _on(_at(pg, M1), _at(pg, A))
    assert _on(_at(pg, M2), _at(pg, B))
    pg.keyboard.press("Escape")
    pg.mouse.move(x - 180, y - 120, steps=2)
    pg.mouse.up()
    pg.wait_for_timeout(400)
    assert json.dumps(_all(pg)) == was
    for i in range(6):
        assert _near(_at(pg, i), saw[i]), i


def test_a_marked_box_pastes_among_words_as_its_words(open_deck):
    def box(y, oid, text):
        return {"k": "text", "oid": oid, "x": 6, "y": y, "w": 50, "size": 5,
                "bg": 0, "text": text}
    pg = open_deck(_deck(box(8, "t", "Alpha beta"), box(40, "u", "Here")))
    pg.context.grant_permissions(["clipboard-read", "clipboard-write"])
    _open(pg, 0)
    _tile(pg, "mk-box")
    pg.keyboard.press("Escape")
    assert [a["k"] for a in _all(pg)] == ["text", "text", "image", "draw"]
    _click(pg, 0)
    pg.keyboard.press("Escape")      # the box, not the words in it
    pg.keyboard.press("Control+c")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")
    r = pg.evaluate("l=>{const r=document.querySelector(l+' .an-item[data-idx="
                    "\"1\"] .an-tx').getBoundingClientRect();"
                    "return [r.x+20,r.y+r.height/2]}", LAYER)
    pg.mouse.dblclick(*r)
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+End")
    pg.keyboard.type(" ")
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(500)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    got = _all(pg)
    assert [a["k"] for a in got] == ["text", "text", "image", "draw"], got
    assert got[1]["text"].split() == ["Here", "Alpha", "beta"], got[1]
