"""A logbook exported as a web page, in Chromium.

Each page of it holds its section's whole text, moved up and clipped to the
page's own lines, so without help Select all and Find have every word once
for each page. The page hides the lines that are not its own:

* Select all has each word once, in order, whatever the window's width;
* what is seen is what was seen, to the pixel;
* a word broken between two pages stays whole, or the lines would move.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import random
from collections import Counter
from pathlib import Path

import pytest

from app_browser_helpers import app, chromium

BODY = {"k": "text", "flow": 1, "x": 12.095, "y": 8.552, "w": 75.81, "h": 0,
        "fh": 82.896, "text": ""}
#: which words are drawn inside a page's window, by where each one is
SEEN = r"""()=>[...document.querySelectorAll('.print-page')].flatMap(p=>{
  const b=p.querySelector('.lb-body'),R=b.getBoundingClientRect(),out=[];
  const w=document.createTreeWalker(b.querySelector('.lb-tx'),4);
  let n;while((n=w.nextNode())){const re=/\S+/g;let m;
    while((m=re.exec(n.data))){const r=document.createRange();
      r.setStart(n,m.index);r.setEnd(n,m.index+m[0].length);
      if([...r.getClientRects()].some(q=>{const y=(q.top+q.bottom)/2;
        return y>R.top&&y<R.bottom;})) out.push(m[0]);}}
  return out;})"""


def _text(seed, extra="", sizes=(9, 40, 70, 110, 160)):
    """(html, words): paragraphs whose every word is one of a kind"""
    rnd, html, words = random.Random(seed), [], []
    for i in range(34):
        if i % 9 == 0:
            words.append(f"Heading{i}")
            html.append(f'<p data-st="h2">Heading{i}</p>')
        ws = [f"{extra}w{len(words) + j}" + rnd.choice(["", "ab", "abcdefg"])
              for j in range(rnd.choice(sizes))]
        words += ws
        html.append(f"<p>{' '.join(ws)}</p>" if i % 5 else
                    f"<p><b>{' '.join(ws[:6])}</b> {' '.join(ws[6:])}</p>")
    return "".join(html), words


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _export(browser, tmp_path, html, **more):
    rec = {"name": "log", "kind": "logbook", "page": "a4p",
           "flow": {"k": "text", "text": "x", "html": html},
           "slides": [{"layout": "blank", "panes": [],
                       "annots": [dict(BODY)]}], **more}
    with app(browser, tmp_path, [rec], name="log", wait=".lb-body") as pg:
        pg.wait_for_function("SemApp.deckPres().slides.length>3")
        pg.wait_for_timeout(1200)
        with pg.expect_download() as dl:
            pg.evaluate("document.getElementById('mi-html').click()")
        out = tmp_path / "log.html"
        out.write_bytes(Path(dl.value.path()).read_bytes())
    return out


def _page(browser, path, width=1000, js=True):
    pg = browser.new_context(viewport={"width": width, "height": 800},
                             java_script_enabled=js).new_page()
    pg.goto(path.as_uri())
    pg.wait_for_timeout(700)
    return pg


def _all(pg):
    pg.keyboard.press("Control+a")
    return pg.evaluate("getSelection().toString()").split()


def test_each_word_once_and_nothing_moves(browser, tmp_path):
    html, words = _text(4)
    out = _export(browser, tmp_path, html)
    pg = _page(browser, out)
    n = pg.evaluate("document.querySelectorAll('.print-page').length")
    assert n > 3
    assert pg.evaluate(SEEN) == words
    got = [w for w in _all(pg) if w in set(words)]
    assert got == words
    # another width is another zoom: measured again
    pg.set_viewport_size({"width": 520, "height": 800})
    pg.wait_for_timeout(600)
    got = [w for w in _all(pg) if w in set(words)]
    assert sorted(got) == sorted(pg.evaluate(SEEN))
    pg.set_viewport_size({"width": 1000, "height": 800})
    pg.wait_for_timeout(600)
    pg.evaluate("getSelection().removeAllRanges()")
    assert [w for w in _all(pg) if w in set(words)] == words
    pg.evaluate("getSelection().removeAllRanges()")
    # against the page as it is with no script run
    plain = _page(browser, out, js=False)
    for q in (pg, plain):
        q.add_style_tag(content="body>button{display:none!important}")
    for k in range(n):
        a, b = (q.locator(".print-page").nth(k).screenshot()
                for q in (pg, plain))
        assert a == b, k


def test_a_word_broken_between_two_pages_is_on_both(browser, tmp_path):
    """(each has soft hyphens, so many a line ends inside one)"""
    html, words = _text(6, "long\u00adwinded\u00adword\u00ading", (30, 50, 90))
    out = _export(browser, tmp_path, html)
    pg = _page(browser, out)
    seen = pg.evaluate(SEEN)
    twice = Counter(seen) - Counter(words)
    assert twice, "no word was broken between two pages"
    got = [w for w in _all(pg) if w in set(words)]
    assert got == seen
