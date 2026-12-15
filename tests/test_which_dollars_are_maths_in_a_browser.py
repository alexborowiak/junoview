# ruff: noqa: F811
"""A dollar is money unless a rule says it is maths, driven with the real
MathJax: "$5 and $10" is money everywhere.

One rule says which dollars are maths on the screen, in the show, in
thumbnails, in print, in a logbook, in Markdown boxes, in captions, in the
.pptx and in the Word file. $x$, $5x$, "$ \\alpha $" and real formulas are
maths in all of them.

MathJax comes from its CDN (the test is skipped where that cannot be
reached). Opt-in like every Chromium check: ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import io
import re
import urllib.request
import zipfile

import pytest

from app_browser_helpers import app, chromium, pptx_of, printed, slide_xml

MJ = "https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-chtml.js"
MONEY = "It costs $5 and $10 today"
# each box's words, and the formulas the rule finds in them
BOXES = [
    (MONEY, []),
    ("where $x$ and $5x$ hold", ["x", "5x"]),
    ("and $ \\alpha + \\beta $ too", ["\\alpha + \\beta"]),
    ("a $5 bill, or $ x $ as words, $y$2 too", []),
    ("between $5, $10 and $20 or $x$", ["x"]),
]
TALK = {"name": "talk", "slides": [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "text", "x": 5, "y": 5 + 14 * i, "w": 80, "size": 4,
         "text": t} for i, (t, _) in enumerate(BOXES)] + [
        {"k": "text", "x": 5, "y": 75, "w": 40, "size": 4, "md": "1",
         "text": "**Prices** $5 and $10, maths $y^2$"},
        {"k": "text", "x": 55, "y": 75, "w": 40, "size": 4, "maths": 1,
         "text": "$ x = 2 $"}]},
    {"layout": "title", "sid": "s1", "title": "Tickets $5 and $10",
     "sub": "with $E=mc^2$"}]}
LOG = {"name": "lb", "kind": "logbook",
       "flow": {"k": "text", "text": "x", "html":
                "<p>It costs $5 and $10 today.</p>"
                "<p>Where $x$ and $5x$ hold, and $ \\alpha $ too.</p>"},
       "slides": [{"layout": "blank", "sid": "l0", "annots": [
           {"k": "text", "x": 12, "y": 9, "w": 60, "h": 82, "flow": 1,
            "text": "", "size": 1.6}]}]}
CASES = [t for t, _ in BOXES] + [
    "$$a$$ $5", "\\$5 and $x$", "$a{$}b$ c", "$\\$x$", "$$5 and $$10",
    "$x$$y$", "\\(5 and\\) $6", "$a\nb$", "$5 \\$ 6$", "x $_ $ y $3"]


def _reachable():
    try:
        urllib.request.urlopen(MJ, timeout=10).close()
        return True
    except Exception:       # noqa: BLE001 -- no network here
        return False


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        if not _reachable():
            pytest.skip("MathJax's CDN cannot be reached")
        yield b


def _ready(pg):
    pg.wait_for_function("!!window.jvMath", timeout=60000)
    pg.evaluate("jvMath.ensure().then(()=>1,()=>0)")
    pg.wait_for_function("!!(window.MathJax&&MathJax.typesetPromise)",
                         timeout=60000)
    pg.wait_for_timeout(1500)


def _set(pg, sel):
    """Each box's formulas as MathJax set them: [[latex], ...]."""
    return pg.evaluate("""sel=>[...document.querySelectorAll(sel)].map(b=>
      [...b.querySelectorAll('mjx-container')].map(c=>{
        const m=MathJax.startup.document.getMathItemsWithin(c)[0];
        return m?m.math.trim():'?';}))""", sel)


def test_the_rule_is_mathjaxs(browser, tmp_path):
    """The editor's texFind and MathJax answer alike, case by case."""
    with app(browser, tmp_path, [TALK], cdn=True) as pg:
        _ready(pg)
        got = pg.evaluate("""async cs=>{const out=[];
          for(const t of cs){const d=document.createElement('div');
            d.textContent=t;document.body.appendChild(d);
            await MathJax.typesetPromise([d]);
            out.push([[...MathJax.startup.document.getMathItemsWithin(d)]
              .filter(m=>m.start.delim!==''&&m.end.delim!=='')
              .map(m=>m.math),
              SemApp.omFind(t,false).map(f=>f.tex)]);d.remove();}
          return out;}""", CASES)
        for t, (mj, ours) in zip(CASES, got, strict=True):
            assert [m.strip() for m in mj] == ours, t
        assert got[0] == [[], []]


def test_a_slide_the_show_print_and_the_strip(browser, tmp_path):
    with app(browser, tmp_path, [TALK], cdn=True) as pg:
        _ready(pg)
        pg.wait_for_timeout(1500)
        want = [w for _, w in BOXES] + [["y^2"], ["x = 2"]]
        assert _set(pg, ".annot-layer .an-text") == want
        assert MONEY in pg.evaluate(
            "document.querySelector('.annot-layer').innerText")
        # an old equation box's own dollars touch its formula now
        assert pg.evaluate("SemApp.deckPres().slides[0].annots[6].text") \
            == "$x = 2$"
        # the PDF
        html = printed(pg)
        got = pg.evaluate("""h=>{const d=new DOMParser().parseFromString(h,
          'text/html');return [...d.querySelectorAll('.print-page')].map(p=>
          [p.querySelectorAll('mjx-container').length,p.innerText||
          p.textContent]);}""", html)
        assert got[0][0] == sum(len(w) for w in want)
        assert MONEY in got[0][1]
        assert got[1][0] == 1 and "Tickets $5 and $10" in got[1][1]
        # the show
        pg.keyboard.press("F5")
        pg.wait_for_timeout(2500)
        assert _set(pg, ".annot-layer .an-text") == want
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(800)
        pg.screenshot(path=str(tmp_path / "slide.png"))


def test_the_pptx(browser, tmp_path):
    with app(browser, tmp_path, [TALK], cdn=True) as pg:
        _ready(pg)
        xs = slide_xml(pptx_of(pg))
        words = "".join(re.findall(r"<a:t>([^<]*)</a:t>", xs[0]))
        assert MONEY in words and "$5 bill, or $ x $ as words, $y$2" in words
        assert "Prices" in words and "$5 and $10, maths" in words
        # each formula is PowerPoint's own maths (one per formula)
        n = sum(len(w) for _, w in BOXES) + 2
        assert xs[0].count("<m:oMath ") == n, xs[0].count("<m:oMath ")
        assert "Tickets $5 and $10" in "".join(
            re.findall(r"<a:t>([^<]*)</a:t>", xs[1]))


def test_a_logbook_and_its_word_file(browser, tmp_path):
    with app(browser, tmp_path, [TALK, LOG], name="lb", cdn=True) as pg:
        _ready(pg)
        pg.wait_for_timeout(1500)
        got = pg.evaluate("""()=>{const t=document.querySelector('.lb-live .lb-tx')
          ||document.querySelector('.annot-layer .an-text');
          return [t.querySelectorAll('mjx-container').length,t.innerText];}""")
        assert got[0] == 3 and "It costs $5 and $10 today." in got[1]
        pg.evaluate("document.getElementById('mi-docx').click()")
        pg.wait_for_function("window.__sent.length>0", timeout=30000)
        z = zipfile.ZipFile(io.BytesIO(base64.b64decode(
            pg.evaluate("window.__sent[0][1]"))))
        doc = z.read("word/document.xml").decode("utf-8")
        words = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", doc))
        assert "It costs $5 and $10 today." in words
        assert doc.count("<m:oMath ") == 3


LOOK = {"name": "look", "slides": [
    {"layout": "blank", "sid": "k0", "annots": [
        {"k": "text", "x": 5, "y": 10, "w": 80, "size": 4,
         "text": "$a + x$ and $y$",
         "html": "<p class=\"an-p\">$a + <b>x</b>$ and $y$</p>"}]}]}


def test_a_change_of_look_inside_dollars_is_words_on_the_slide_and_in_the_pptx(
        browser, tmp_path):
    """MathJax reads no formula across a change of look (a bold x inside
    $...$), so the .pptx must not join the paragraph's runs into an equation
    where the slide had words. Both read it as words; the plain formula
    beside it is maths in both."""
    with app(browser, tmp_path, [LOOK], name="look", cdn=True) as pg:
        _ready(pg)
        pg.wait_for_timeout(1500)
        assert _set(pg, ".annot-layer .an-text") == [["y"]]
        xs = slide_xml(pptx_of(pg))
        assert xs[0].count("<m:oMath ") == 1, xs[0].count("<m:oMath ")
        words = "".join(re.findall(r"<a:t>([^<]*)</a:t>", xs[0]))
        assert "$a + x$ and " in words, words
