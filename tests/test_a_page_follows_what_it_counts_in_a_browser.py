"""The pictures of the other pages follow a change made on this one, in
Chromium against the real app.

In a presentation the thumbnails and the pages of the scrolling column, and
in a logbook the pages of the sections you are not writing in: a source
cited first, a picture deleted and put back, a slide more, a named value, a
typeface, numbered headings, a footnote before the others.

What they are drawn from is in the plain twin of this file. Opt-in like
every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json

import pytest

from app_browser_helpers import app, chromium

SQUARE = ("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' "
          "width='40' height='20'><rect width='40' height='20' "
          "fill='%23369'/></svg>")
BIB = {"able": {"type": "article", "author": "Able, A", "year": "2001",
                "title": "A"},
       "baker": {"type": "article", "author": "Baker, B", "year": "2002",
                 "title": "B"}}


def _text(oid, words, y=8, **more):
    return {"k": "text", "oid": oid, "x": 8, "y": y, "w": 60, "size": 4,
            "text": words, **more}


def _slide(sid, *annots):
    return {"layout": "blank", "panes": [], "sid": sid, "annots": list(annots)}


def _picture(oid, cap):
    return {"k": "image", "oid": oid, "x": 8, "y": 30, "w": 20, "h": 20,
            "src": SQUARE, "cap": cap}


def _caption(oid, cap, words):
    return _text(oid, words, 62, capOf=cap)


TALK = {"name": "talk", "bib": BIB, "cite": {"style": "num"},
        "vals": [{"n": "N", "v": "42"}],
        "foot": {"text": "{n} of {N}", "align": "l"},
        "slides": [
            _slide("s1", _text("t1", "Opening"), _picture("p1", "fA"),
                   _caption("c1", "fA", "Figure {fig}. A ship")),
            _slide("s2", _text("t2", "Said {{N}} times [@baker]"),
                   _picture("p2", "fB"),
                   _caption("c2", "fB", "Figure {fig}. A boat")),
            _slide("s3", _text("t3", "As in Figure {fig:fB}")),
            _slide("s4", _text("t4", "{n} of {N}", role="num"))]}

#: What each slide's thumbnail says, and each page of the column but the one
#: being edited.
STRIP = """()=>[...document.querySelectorAll(
  '#film-list .film-row .mini-diagram:not(.mini-mast)')]
  .map(e=>e.textContent.replace(/\\s+/g,' ').trim())"""
PAGES = """()=>[...document.querySelectorAll('.sv-pic')]
  .map(e=>[+e.dataset.si,e.querySelector('.annot-layer').textContent
    .replace(/\\s+/g,' ').trim(),e.querySelector('.slide-foot').textContent])
  .sort((a,b)=>a[0]-b[0]).map(x=>x.slice(1))"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _on(pg, oid):
    """where an object of the first slide is, on the page being edited"""
    return pg.evaluate("""o=>{const i=SemApp.deckPres().slides[0].annots
        .findIndex(a=>a.oid===o),
      r=document.querySelector('.slide.sv-live .an-item[data-idx="'+i+'"]')
        .getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2];}""", oid)


def _settle(pg):
    pg.wait_for_timeout(1200)


def test_the_other_slides_say_the_new_numbers(browser, tmp_path):
    with app(browser, tmp_path, [TALK], height=2200) as pg:
        pg.evaluate("document.getElementById('vw-scroll').click()")
        _settle(pg)
        assert pg.evaluate(STRIP) == [
            "OpeningFigure 1. A ship",
            "Said 42 times [1]Figure 2. A boat",
            "As in Figure 2", "4 of 4"]
        assert pg.evaluate(PAGES) == [
            ["Said 42 times [1]Figure 2. A boat", "2 of 4"],
            ["As in Figure 2", "3 of 4"], ["4 of 4", "4 of 4"]]
        # a source cited before the other one
        pg.mouse.dblclick(*_on(pg, "t1"))
        pg.wait_for_timeout(400)
        pg.keyboard.press("Control+End")
        pg.keyboard.type(" [@able]", delay=15)
        pg.keyboard.press("Escape")
        _settle(pg)
        assert pg.evaluate(STRIP)[:2] == [
            "Opening [1]Figure 1. A ship",
            "Said 42 times [2]Figure 2. A boat"]
        assert pg.evaluate(PAGES)[0][0] == "Said 42 times [2]Figure 2. A boat"
        # the first picture deleted: the next is the first
        pg.keyboard.press("Escape")
        pg.mouse.click(*_on(pg, "p1"))
        pg.wait_for_timeout(300)
        pg.keyboard.press("Delete")
        _settle(pg)
        assert [a["k"] for a in pg.evaluate(
            "SemApp.deckPres().slides[0].annots")] == ["text", "text"]
        assert pg.evaluate(STRIP)[1:3] == [
            "Said 42 times [2]Figure 1. A boat", "As in Figure 1"]
        assert [x[0] for x in pg.evaluate(PAGES)[:2]] == [
            "Said 42 times [2]Figure 1. A boat", "As in Figure 1"]
        # and undone
        pg.keyboard.press("Control+z")
        _settle(pg)
        assert pg.evaluate(STRIP)[1:3] == [
            "Said 42 times [2]Figure 2. A boat", "As in Figure 2"]
        assert [x[0] for x in pg.evaluate(PAGES)[:2]] == [
            "Said 42 times [2]Figure 2. A boat", "As in Figure 2"]
        # a value says something else
        pg.evaluate("document.getElementById('lb-vals').click()")
        pg.wait_for_timeout(400)
        pg.fill(".val-say", "57")
        pg.keyboard.press("Enter")
        _settle(pg)
        assert pg.evaluate(STRIP)[1].startswith("Said 57 times")
        assert pg.evaluate(PAGES)[0][0].startswith("Said 57 times")
        # a slide more: the count, on the pages before and after it
        pg.click('#film-list .film-row[data-idx="2"]')
        pg.keyboard.press("Control+d")
        _settle(pg)
        assert pg.evaluate(STRIP)[2:] == [
            "As in Figure 2", "As in Figure 2", "5 of 5"]
        assert [x[1] for x in pg.evaluate(PAGES)] == [
            "1 of 5", "2 of 5", "3 of 5", "5 of 5"]


LINE = "The ship sailed north past the ice and the crew wrote it all down. "
BODY = {"k": "text", "flow": 1, "x": 12, "y": 9, "w": 76, "fh": 82,
        "size": 1.3, "text": ""}


def _words(head, *paras):
    html = f'<p data-st="h1">{head}</p>' + "".join(
        f"<p>{p}</p>" for p in paras)
    return {"k": "text", "text": "\n".join([head, *paras]), "html": html}


LOG = {"name": "log", "kind": "logbook", "page": "a4p", "bib": BIB,
       "cite": {"style": "num"}, "vals": [{"n": "W", "v": "12"}],
       "sections": {"s1": {"name": "One"}, "s2": {"name": "Two"}},
       "flows": {"s1": _words("Alpha", LINE * 4),
                 "s2": _words("Beta", "Wind {{W}} knots [@baker]."
                              '<sup data-fn="n2">\u200b</sup>', LINE * 8)},
       "lbfn": {"n2": {"t": "A note on Beta"}},
       "slides": [{"layout": "blank", "panes": [], "sid": f"p{i}",
                   "sec": sec, "annots": [dict(BODY, oid=f"b{i}")]}
                  for i, sec in enumerate(("s1", "s2"))]}

#: What the page of the second section shows.
OTHER = """()=>{const e=document.querySelector('.sv-pic[data-si="1"]'),
  t=e.querySelector('.lb-tx'),h=t.querySelector('p');
  return {no:h.getAttribute('data-hno')||'',
    says:[...t.querySelectorAll('[data-show]')].map(x=>x.dataset.show),
    note:(e.querySelector('.lb-fnarea .lb-fn')||{}).textContent||'',
    font:getComputedStyle(t).fontFamily}}"""


def test_the_other_sections_of_a_logbook_follow(browser, tmp_path):
    with app(browser, tmp_path, [LOG], "log", height=1900,
             wait=".lb-body.lb-live .lb-tx p") as pg:
        _settle(pg)
        was = pg.evaluate(OTHER)
        assert was["no"] == "" and was["says"] == ["12", "[1]"]
        assert was["note"] == "1 A note on Beta"
        # one typeface for every page
        pg.evaluate("""document.querySelector(
          '#lb-font-menu .dc-mi[data-font="mono"]').click()""")
        _settle(pg)
        now = pg.evaluate(OTHER)
        assert now["font"] != was["font"] and "ono" in now["font"]
        # a source cited in the section before
        x, y = pg.evaluate("""()=>{const r=document.querySelectorAll(
          '.lb-live .lb-tx > p')[1].getBoundingClientRect();
          return [r.x+r.width/2,r.y+r.height-6];}""")
        pg.mouse.click(x, y)
        pg.keyboard.press("End")
        pg.keyboard.type("So said [@able].", delay=15)
        _settle(pg)
        assert pg.evaluate(OTHER)["says"] == ["12", "[2]"]
        # a footnote there too: the other counts on from it
        pg.evaluate("document.getElementById('lb-fn').click()")
        _settle(pg)
        pg.keyboard.type("First", delay=15)
        pg.keyboard.press("Escape")
        _settle(pg)
        assert pg.evaluate(OTHER)["note"] == "2 A note on Beta"
        # headings numbered, and a value that says something else
        pg.evaluate("document.getElementById('lb-hnum').click()")
        _settle(pg)
        assert pg.evaluate(OTHER)["no"] == "2"
        pg.evaluate("document.getElementById('lb-vals').click()")
        pg.wait_for_timeout(400)
        pg.fill(".val-say", "30")
        pg.keyboard.press("Enter")
        _settle(pg)
        assert pg.evaluate(OTHER)["says"] == ["30", "[2]"]


def test_a_section_is_as_long_as_its_new_typeface_makes_it(browser, tmp_path):
    """the pages of a section you are not in are counted again when the
    typeface of the whole logbook changes"""
    long = json.loads(json.dumps(LOG))
    long["flows"]["s2"] = _words("Beta", *[LINE * 9] * 9)
    count = "()=>SemApp.deckPres().slides.filter(s=>s.sec==='s2').length"
    with app(browser, tmp_path, [long], "log", height=1200,
             wait=".lb-body.lb-live .lb-tx p") as pg:
        _settle(pg)
        was = pg.evaluate(count)
        pg.evaluate("""document.querySelector(
          '#lb-font-menu .dc-mi[data-font="mono"]').click()""")
        _settle(pg)
        now = pg.evaluate(count)
        # ...as many as when you go there
        pg.evaluate("SemApp.deckGo(1)")
        _settle(pg)
        assert pg.evaluate(count) == now > was, (was, now)
