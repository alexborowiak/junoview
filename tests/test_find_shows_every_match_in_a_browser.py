"""Find & replace on slides shows what it found, wherever it is (opt-in).

Set ``JUNOVIEW_BROWSER_TESTS=1`` to run it. Every match on the slide is lit:
in a title, a table's cell, a code box and after Markdown as in a text box.
The speaker notes are searched too, and Replace goes on to the next match.
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _slide(sid, *annots, **kw):
    return {"layout": "blank", "sid": sid, "annots": [
        {"x": 6, "w": 50, **a} for a in annots], **kw}


def _text(y, text, **kw):
    return {"k": "text", "y": y, "style": "body", "size": 3.9, "bg": 0,
            "text": text, **kw}


NOTE = "\n".join(f"Line {n} of what is said" for n in range(60))
DECK = [{"name": "talk", "slides": [
    {"layout": "title", "sid": "t", "title": "The cat record",
     "sub": "cat since 1850", "annots": []},
    _slide("s1",
           _text(5, "a cat then\nthe cat", html="<p>a <b>ca</b>t then</p>"
                 "<p>the cat</p>"),
           _text(25, "cat **bold** cat", md=1),
           {"k": "table", "y": 40, "rows": [["cat", "b"], ["the cat", "c"]]},
           {"k": "code", "y": 70, "text": "cat = 1\nprint(cat)",
            "lang": "python"}),
    _slide("s2", _text(5, "No such word"), hide=1,
           notes=NOTE + "\nand the cat at the end"),
    _slide("s3", _text(5, "The last cat"))]}]

# what is lit: the match Find is at, then the others, as [words, object]
LIT = """()=>['jv-find','jv-found'].map(k=>CSS.highlights.has(k)
  ?[...CSS.highlights.get(k)].map(r=>[r.toString(),
    r.startContainer.parentNode.closest('.an-item').dataset.idx]):[])"""
NOTES = """()=>{const t=document.getElementById('np-notes'),
  y=parseFloat(t.style.getPropertyValue('--hit-y'))-t.scrollTop;
  return {open:t.offsetWidth>0,
    words:t.value.slice(t.selectionStart,t.selectionEnd),
    marked:t.classList.contains('np-hit')&&y>=0&&y<t.clientHeight}}"""


def _find(pg, what, rep=None):
    if pg.evaluate("document.getElementById('find-pop').hidden"):
        pg.keyboard.press("Control+f")
        pg.wait_for_function("!document.getElementById('find-pop').hidden")
    pg.fill("#find-q", what)
    if rep is not None:
        pg.fill("#find-r", rep)
        pg.focus("#find-q")
    pg.wait_for_timeout(300)


def _next(pg):
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)


def _at(pg):
    return (pg.evaluate("document.getElementById('find-count').textContent"),
            pg.evaluate("SemApp.deckState().slide"))


def _slides(pg):
    return pg.evaluate("JSON.parse(JSON.stringify(SemApp.deckPres().slides))")


def test_every_match_on_the_slide_is_lit(browser, tmp_path):
    with app(browser, tmp_path, DECK) as pg:
        _find(pg, "cat")
        assert pg.evaluate(LIT) == [[], [["cat", "t"], ["cat", "s"]]]
        for who in ("t", "s", "0", "0", "1", "1", "2", "2", "3", "3"):
            _next(pg)
            now, others = pg.evaluate(LIT)
            assert now == [["cat", who]]
            assert len(others) == (1 if who in "ts" else 7)


def test_speaker_notes_are_found_and_replaced(browser, tmp_path):
    with app(browser, tmp_path, DECK) as pg:
        _find(pg, "the cat at", "the dog at")
        assert _at(pg) == ("1 of 1", 0)
        _next(pg)
        # its slide and its notes, at the line, with the keys still in Find
        assert _at(pg)[1] == 2
        assert pg.evaluate(NOTES) == {"open": True, "words": "the cat at",
                                      "marked": True}
        assert pg.evaluate("document.activeElement.id") == "find-q"
        pg.click("#find-rep")
        pg.wait_for_timeout(400)
        assert _slides(pg)[2]["notes"] == NOTE + "\nand the dog at the end"
        assert not pg.evaluate(NOTES)["marked"]
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(400)
        assert _slides(pg)[2]["notes"] == DECK[0]["slides"][2]["notes"]


def test_replace_goes_on_to_the_next_match_and_shows_it(browser, tmp_path):
    with app(browser, tmp_path, DECK) as pg:
        _find(pg, "cat", "dog")
        for _ in range(10):
            _next(pg)
        assert _at(pg)[1] == 1
        pg.click("#find-rep")
        pg.wait_for_timeout(400)
        assert _slides(pg)[1]["annots"][3]["text"] == "cat = 1\nprint(dog)"
        # on to the notes of the slide after, before they are changed
        assert _at(pg)[1] == 2, "the next match is on a slide not shown"
        assert pg.evaluate(NOTES)["words"] == "cat"
        pg.click("#find-rep")
        pg.wait_for_timeout(400)
        assert _at(pg) == ("10 of 10", 3)
        assert pg.evaluate(LIT)[0] == [["cat", "0"]]


def test_a_pattern_may_look_at_the_words_beside_the_match(browser, tmp_path):
    with app(browser, tmp_path, DECK) as pg:
        _find(pg, "(?<=the )(c)at", "$1$1")
        if not pg.is_checked("#find-regex"):
            pg.click("#find-regex")
        pg.wait_for_timeout(300)
        pg.click("#find-repall")
        pg.wait_for_timeout(500)
        s = _slides(pg)
        assert s[0]["title"] == "The cc record"
        assert s[1]["annots"][0]["text"] == "a cat then\nthe cc"
        assert s[1]["annots"][2]["rows"][1][0] == "the cc"
        assert s[2]["notes"].endswith("and the cc at the end")
