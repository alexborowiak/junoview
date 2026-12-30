"""Slides put under headings by hand, in Chromium against the real app.

A slide pasted into the middle of a heading is under it, and the slides
after it stay where they were. In a linked presentation with edits here
turned on, a new slide, a duplicate and a paste go into that presentation
and leave the rest of it whole; Undo and Redo reach it; with edits off again
its slides are read only and say what they said.

What each step does is in the plain twin of this file. Opt-in like every
Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium


def _slide(sid, words, **more):
    return {"sid": sid, "layout": "blank", "panes": [], "annots": [
        {"k": "text", "oid": "o" + sid, "x": 10, "y": 20, "w": 60, "size": 4,
         "text": words}], **more}


TALK = {"name": "talk", "slides": [
            _slide("a1", "A1", sec="sa"), _slide("a2", "A2", sec="sa"),
            _slide("a3", "A3", sec="sa"), _slide("b1", "B1", sec="sb"),
            _slide("b2", "B2", sec="sb")],
        "sections": {"sa": {"name": "Methods"}, "sb": {"name": "Results"}}}
PART = {"name": "Part", "vals": [{"n": "N", "v": "42"}],
        "slides": [_slide("p1", "P1"), _slide("p2", "P2 has {{N}}"),
                   _slide("p3", "P3")]}
MAIN = {"name": "main", "slides": [_slide("m1", "Mine"),
                                   _slide("m2", "More", sec="own")],
        "sections": {"own": {"name": "Own"}}}

#: Each slide's words and the heading it is under.
SAID = """()=>{const d=SemApp.deckPres();return d.slides.map(s=>{
  const h=(d.sections||{})[s.sec]||{};
  return (s.annots[0]||{}).text+(h.link?' ~'+h.link.deck
    :h.name?' '+h.name:'');}).join(', ')}"""
#: ...and what the linked presentation itself holds.
KEPT = """()=>JSON.parse(SemApp.deckRecord('Part')).slides
  .map(s=>(s.annots[0]||{}).text).join(', ')"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _row(pg, i):
    pg.evaluate("i=>SemApp.deckGo(i)", i)
    pg.wait_for_timeout(300)
    pg.click(f'#film-list .film-row[data-idx="{i}"]')
    pg.wait_for_timeout(250)


def _keys(pg, *keys):
    for k in keys:
        pg.keyboard.press(k)
        pg.wait_for_timeout(500)


def _menu(pg, words):
    pg.evaluate("document.getElementById('where-part').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("w=>[...document.querySelectorAll('.sh-menu .vw-opt')]"
                ".find(b=>b.textContent.includes(w)).click()", words)
    pg.wait_for_timeout(400)


def test_pasted_into_the_middle_of_a_heading(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        _row(pg, 3)
        _keys(pg, "Control+c")
        _row(pg, 0)
        _keys(pg, "Control+v")
        assert pg.evaluate(SAID) == (
            "A1 Methods, B1 Methods, A2 Methods, A3 Methods, B1 Results, "
            "B2 Results")
        assert pg.evaluate("()=>[...document.querySelectorAll("
                           "'#film-list .film-sec')].length") == 2
        _keys(pg, "Control+z")
        assert pg.evaluate(SAID).startswith("A1 Methods, A2 Methods, A3")
        # a new slide, and a duplicate, in the middle of one
        _row(pg, 1)
        _keys(pg, "Control+d")
        _row(pg, 3)
        _keys(pg, "Control+m")
        assert pg.evaluate(SAID) == (
            "A1 Methods, A2 Methods, A2 Methods, A3 Methods, Title Methods, "
            "B1 Results, B2 Results")


@pytest.fixture
def linked(browser, tmp_path):
    """`main` with "Part" linked in, its edits on"""
    with app(browser, tmp_path, [PART, MAIN], "main") as pg:
        pg.evaluate("document.getElementById('sht-contents').click()")
        pg.wait_for_timeout(400)
        pg.evaluate("document.getElementById('prt-add').click()")
        pg.wait_for_timeout(300)
        pg.evaluate("()=>[...document.querySelectorAll('.prt-row')]"
                    ".find(b=>/Part/.test(b.textContent)).click()")
        pg.wait_for_timeout(300)
        pg.click("#ask-dlg:not([hidden]) #ask-ok")
        pg.wait_for_timeout(700)
        _keys(pg, "Escape")
        _row(pg, 3)
        assert pg.evaluate(SAID) == (
            "Mine, More Own, P1 ~Part, P2 has 42 ~Part, P3 ~Part")
        _menu(pg, "Enable edits here")
        pg.click("#ask-dlg:not([hidden]) #ask-ok")
        pg.wait_for_timeout(900)
        yield pg


def _wrote(pg, want):
    """the linked presentation is written a moment after the edit"""
    pg.wait_for_function(f"w=>({KEPT})()===w", arg=want, timeout=8000)


def test_slides_added_to_a_linked_presentation_edited_here(linked):
    pg = linked
    # edited here, the value is its name, and its number still shows
    assert "P2 has {{N}} ~Part" in pg.evaluate(SAID)
    assert pg.evaluate("()=>document.querySelector('.annot-layer .an-tx')"
                       ".textContent.trim()") == "P2 has 42"
    _row(pg, 2)
    _keys(pg, "Control+m")
    assert pg.evaluate(SAID) == (
        "Mine, More Own, P1 ~Part, Title ~Part, P2 has {{N}} ~Part, P3 ~Part")
    _wrote(pg, "P1, Title, P2 has {{N}}, P3")
    _keys(pg, "Control+z")
    _wrote(pg, "P1, P2 has {{N}}, P3")
    _keys(pg, "Control+y")
    _wrote(pg, "P1, Title, P2 has {{N}}, P3")
    _keys(pg, "Control+z")
    _row(pg, 2)
    _keys(pg, "Control+d")
    _wrote(pg, "P1, P1, P2 has {{N}}, P3")
    _keys(pg, "Control+z")
    # one of this file's own, copied into it
    _row(pg, 0)
    _keys(pg, "Control+c")
    _row(pg, 2)
    _keys(pg, "Control+v")
    assert pg.evaluate(SAID) == (
        "Mine, More Own, P1 ~Part, Mine ~Part, P2 has {{N}} ~Part, P3 ~Part")
    _wrote(pg, "P1, Mine, P2 has {{N}}, P3")


def test_a_slide_deleted_there_comes_back_as_it_was(linked):
    pg = linked
    _row(pg, 3)
    _keys(pg, "Delete")
    _wrote(pg, "P1, P3")
    _keys(pg, "Control+z")
    _wrote(pg, "P1, P2 has {{N}}, P3")
    assert pg.evaluate("()=>JSON.parse(SemApp.deckRecord('Part')).vals") \
        == [{"n": "N", "v": "42"}]
    # read only again: the words of a value, and the file as it was
    _row(pg, 3)
    _menu(pg, "Stop editing here")
    pg.wait_for_timeout(700)
    assert pg.evaluate(SAID) == (
        "Mine, More Own, P1 ~Part, P2 has 42 ~Part, P3 ~Part")
    _wrote(pg, "P1, P2 has {{N}}, P3")
