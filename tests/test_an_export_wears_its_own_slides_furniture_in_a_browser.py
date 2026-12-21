# ruff: noqa: F811
"""An exported slide wears its own master, header and footer, driven in a
browser.

A PDF of slides 3 and 4, a picture of slide 3 and a page for each click must
use the furniture of those slides, not of slides 1 and 2: the export's pages
must not be counted instead of the deck's slides. Every output is checked:
the PDF (all, a range, a page for each click, handouts and notes pages),
pictures, the standalone page and the .pptx.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app_browser_helpers import app, chromium, pptx_of, printed, slide_xml


def _piece(word):
    return {"name": word, "w": 20, "h": 8, "items": [
        {"k": "text", "x": 0, "y": 0, "w": 100, "h": 100,
         "props": {"text": word, "size": 3}}]}


def _slide(i, **kw):
    return {"layout": "blank", "sid": f"s{i}", "annots": [
        {"k": "text", "x": 10, "y": 30, "w": 50, "size": 5,
         "text": f"Body {i + 1}"}], **kw}


# slides 2 and 5 are Beta's, 3 is Alpha's, 1 and 4 have no master; slide 3 is
# built by two clicks; slide 4 is hidden; slide 6 is a version of slide 5
TALK = {
    "name": "talk", "showNums": 1,
    "head": {"text": "Head {n} of {N}", "skipFirst": 1},
    "foot": {"text": "{sec} {sn}/{sN}", "align": "center"},
    "wmark": {"text": "Draft {n}"},
    "components": {"c1": _piece("ALPHA"), "c2": _piece("BETA")},
    "masters": {"m1": {"name": "Alpha", "bg": "#ffe0e0", "cmp": "c1",
                       "pos": "tl"},
                "m2": {"name": "Beta", "bg": "#e0ffe0", "cmp": "c2",
                       "pos": "br"}},
    "sections": {"a": {"name": "Start"}, "b": {"name": "End"}},
    "slides": [
        _slide(0, sec="a"), _slide(1, sec="a", mast="m2"),
        _slide(2, sec="b", mast="m1", notes="Note three"),
        _slide(3, sec="b", hide=1), _slide(4, sec="b", mast="m2", alt="g1"),
        _slide(5, sec="b", alt="g1"), _slide(6, sec="b")],
}
TALK["slides"][2]["annots"][0]["anim"] = {"type": "appear", "order": 1}
# what each slide wears on screen: {slide: (body, master, header, footer, no)}
WEARS = {
    0: ("Body 1", None, None, "Start 1/2", "1"),
    1: ("Body 2", "BETA", "Head 2 of 6", "Start 2/2", "2"),
    2: ("Body 3", "ALPHA", "Head 3 of 6", "End 1/5", "3"),
    4: ("Body 5", "BETA", "Head 5 of 6", "End 3/5", "5"),
    6: ("Body 7", None, "Head 6 of 6", "End 5/5", "6"),
}
READ = """(html)=>{const d=html?new DOMParser().parseFromString(html,
    'text/html'):document;
  return [...d.querySelectorAll('.print-page[data-jv-s]')].map(p=>{
    const t=q=>{const e=p.querySelector(q);return e?e.textContent.trim():null;};
    const b=[...p.querySelectorAll('.annot-layer .an-text')]
      .filter(e=>!e.closest('.slide-mast')).map(e=>e.textContent.trim())[0];
    return [+p.getAttribute('data-jv-s'),[b,t('.slide-mast'),t('.slide-head'),
      t('.slide-foot'),t('.slide-pageno')],t('.slide-wmark'),
      p.querySelector('.slide').style.background,
      !!p.closest('#jv-frames')];});}"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


@pytest.fixture
def pg(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as page:
        yield page


def _check(got, want):
    assert [g[0] for g in got] == want
    for at, wears, mark, bg, _ in got:
        assert tuple(wears) == WEARS[at], (at, wears)
        assert mark == "Draft " + WEARS[at][4]
        assert ("255, 224, 224" in bg) == (at == 2), (at, bg)
        assert ("224, 255, 224" in bg) == (at in (1, 4)), (at, bg)


def test_the_screen_says_the_same(pg):
    """The furniture every export is held to: the slide's on the screen."""
    for at, (_, mast, head, foot, no) in WEARS.items():
        pg.evaluate(f"document.querySelectorAll('#deck-film [data-idx]')"
                    f"&&SemApp.deckGo?SemApp.deckGo({at}):"
                    f"[...document.querySelectorAll('[data-idx]')].filter("
                    f"e=>/film/.test(e.className)&&+e.dataset.idx==={at})[0]"
                    f".click()")
        pg.wait_for_timeout(300)
        got = pg.evaluate("""()=>{const s=document.querySelector(
          '#deck-stage .slide');const t=q=>{const e=s.querySelector(q);
          return e?e.textContent.trim():null;};
          return [t('.slide-mast'),t('.slide-head'),t('.slide-foot'),
            t('.slide-pageno')];}""")
        assert got == [mast, head, foot, no], at


# (a range is the numbers on the slides: the last of the seven is 6)
@pytest.mark.parametrize("rng,want", [
    ("all", [0, 1, 2, 4, 6]), ("3", [2]), ("2-3, 6", [1, 2, 6]), ("5", [4])])
def test_a_pdf(pg, rng, want):
    _check(pg.evaluate(READ, printed(pg, rng=rng)), want)


def test_a_page_for_each_click_of_one_slide(pg):
    got = pg.evaluate(READ, printed(pg, rng="3", steps=True))
    assert len(got) == 2
    for at, wears, mark, _, _ in got:
        assert at == 2 and mark == "Draft 3"
        assert tuple(wears)[1:] == WEARS[2][1:]


@pytest.mark.parametrize("lay", ["ho3", "ho6", "notes"])
def test_handouts_and_notes_pages_of_a_range(pg, lay):
    html = printed(pg, lay=lay, rng="3, 5")
    _check(pg.evaluate(READ, html), [2, 4])
    assert ("Note three" in html) == (lay == "notes")


def test_the_standalone_page(pg):
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    html = Path(dl.value.path()).read_text(encoding="utf-8")
    got = pg.evaluate(READ, html.split("<scr" + "ipt>(function htmlPlayer")[0])
    pages = [g for g in got if not g[4]]
    _check(pages, [0, 1, 2, 4, 6])
    # and the show's frames, which a slide built by clicks has
    frames = [g for g in got if g[4]]
    assert frames and all(tuple(f[1])[1:] == WEARS[f[0]][1:] for f in frames)


def test_a_picture_of_one_slide_is_the_slide(pg):
    """The .svg says its words: the master's, the header's, the number's."""
    for at in (1, 2, 4, 6):
        svg = pg.evaluate("""async at=>{const r=await window.SemDeckPicture(
          {as:'svg',range:[at]});return await r.blobs[0].text();}""", at)
        words = re.sub(r"<[^>]+>", " ", svg)
        _, mast, head, foot, _ = WEARS[at]
        for w in ("ALPHA", "BETA"):
            assert (w in words) == (w == mast), (at, w)
        flat = re.sub(r"\s+", "", words)
        assert head.replace(" ", "") in flat, (at, head)
        assert foot.replace(" ", "") in flat, (at, foot)


def test_the_pptx_of_a_range(pg):
    for rng, want in (("3", [2]), ("2-3, 6", [1, 2, 6])):
        xs = slide_xml(pptx_of(pg, rng))
        assert len(xs) == len(want)
        for at, x in zip(want, xs, strict=True):
            words = re.findall(r"<a:t>([^<]*)</a:t>", x)
            assert WEARS[at][0] in words, (at, words)
            for w in ("ALPHA", "BETA"):
                assert (w in words) == (w == WEARS[at][1]), (at, words)
