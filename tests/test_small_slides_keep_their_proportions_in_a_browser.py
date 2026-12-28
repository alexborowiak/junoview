"""A slide drawn small is the slide at another size, in a real Chromium.

The words and lines of a small drawing are px, worked out from the height of
the box it goes in (miniOf, miniAt), so words 8% of the page high are 8% of
the drawing wherever it is: the strip, the overview map (which shows the
strip's own drawings, to scale), History, Contents, Saved layouts, Save as
template and a project's custom shows. The strip is made wide first, as its
height is the one a drawing would take by mistake. An object's own history
draws its earlier states in its shape and proportions too.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os

import pytest

from app_browser_helpers import app, chromium

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

SIZE = 8        # the words' height, in percent of the page


def _slides(n, sec=""):
    out = []
    for i in range(n):
        s = {"layout": "blank", "sid": f"s{i}", "annots": [
            {"k": "text", "x": 10, "y": 20, "w": 80, "size": SIZE,
             "text": f"Slide number {i + 1}"}]}
        out.append({**s, "sec": sec} if sec else s)
    return out


# more slides than the map draws at once, so some are drawn as they come up
WIDE = {"name": "Talk", "sections": [{"id": "a", "name": "One"}],
        "slides": _slides(44, "a")}
TALL = {"name": "Handout", "page": "a4p", "slides": _slides(3)}
STAR = {"name": "Star", "slides": [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "rect", "shape": "star5", "x": 20, "y": 30, "w": 9, "h": 32,
     "fill": 1, "fillc": "@coral"}]}]}
PROJECT = {"name": "Term 1", "kind": "binder", "slides": [],
           "members": [{"deck": "Talk"}, {"deck": "Handout"}],
           "shows": [{"id": "w1", "name": "Short", "runs": [
               {"deck": "Talk", "a": "s0", "b": "s4"}]}], "at": "Talk"}

# [width over height, the words' share of the height] of every small slide
# in view under `sel`
SEEN = """(sel)=>[...document.querySelectorAll(sel)].map(host=>{
  const m=host.querySelector('.mini-diagram');
  const t=m&&m.getClientRects().length&&m.querySelector('.mini-tx');
  if(!t) return null;
  const r=m.getBoundingClientRect(),shown=r.height/m.offsetHeight;
  return [r.width/r.height,
    100*parseFloat(getComputedStyle(t).fontSize)*shown/r.height];
}).filter(Boolean)"""

WIDE_SHAPE, TALL_SHAPE = 16 / 9, 210 / 297


def _right(pg, sel, shape, at_least=1):
    seen = pg.evaluate(SEEN, sel)
    assert len(seen) >= at_least, (sel, seen)
    for ratio, words in seen:
        assert ratio == pytest.approx(shape, rel=0.03), (sel, seen[:3])
        assert words == pytest.approx(SIZE, rel=0.05), (sel, seen[:3])


def _press(pg, sel, words=""):
    pg.evaluate("""([sel,words])=>[...document.querySelectorAll(sel)]
      .filter(b=>b.textContent.includes(words)&&(b.id||b.getClientRects()
        .length))[0].click()""", [sel, words])
    pg.wait_for_timeout(500)


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


@pytest.fixture
def opened(browser, tmp_path):
    def go(name):
        return app(browser, tmp_path, [WIDE, TALL, STAR, PROJECT], name=name,
                   width=1316, height=670)
    return go


def _widen_the_strip(pg):
    pg.wait_for_timeout(900)
    x, y = pg.evaluate("""()=>{const r=document.querySelector('.film-resize')
      .getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x + 60, y, steps=4)
    pg.mouse.move(x + 120, y, steps=4)
    pg.mouse.up()
    pg.wait_for_timeout(700)


def test_the_map_and_the_windows_of_a_wide_deck(opened):
    with opened("Talk") as pg:
        _widen_the_strip(pg)
        _right(pg, "#film-list .film-row:not(.current)", 116 / 66, 5)
        pg.evaluate("document.getElementById('vw-sorter').click()")
        pg.wait_for_selector(".ovw-tile")
        _right(pg, ".ovw-tile", WIDE_SHAPE, 30)
        pg.evaluate("document.querySelector('.ovw-body').scrollTop=9999")
        pg.wait_for_timeout(500)
        _right(pg, ".ovw-tile", WIDE_SHAPE, 44)
        pg.keyboard.press("Escape")

        _press(pg, "#hm-lay-arrs")
        _press(pg, "#ar-save")
        pg.keyboard.type("Mine")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(500)
        _right(pg, ".ar-th", WIDE_SHAPE)
        pg.keyboard.press("Escape")

        _press(pg, "#mi-lbtpl")
        _right(pg, ".tpl-pick", WIDE_SHAPE, 44)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)

        _press(pg, "#mi-parts")
        _press(pg, "#deck-parts [title='Show the thumbnails']")
        _right(pg, ".ct-tile", WIDE_SHAPE, 44)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)

        _press(pg, "#hm-history")
        _press(pg, ".dh-tab", "Pictures")
        _press(pg, ".deck-history input[type=checkbox]")
        _right(pg, ".dh-cell", WIDE_SHAPE, 8)


def test_upright_pages_and_a_custom_show(opened):
    with opened("Handout") as pg:
        _widen_the_strip(pg)
        pg.evaluate("document.getElementById('vw-sorter').click()")
        pg.wait_for_selector(".ovw-tile")
        _right(pg, ".ovw-tile", TALL_SHAPE, 3)
        pg.keyboard.press("Escape")
        _press(pg, "#mi-lbtpl")
        _right(pg, ".tpl-pick", TALL_SHAPE, 3)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)

        pg.evaluate("SemApp.deckChoose('Term 1')")
        pg.wait_for_timeout(1000)
        _press(pg, "#rbn-tab-present")
        _press(pg, "#pr-fshows")
        _press(pg, "button", "Change the custom shows")
        _right(pg, ".fdp-run-pv", WIDE_SHAPE)


def test_an_objects_history_draws_its_shape(opened):
    with opened("Star") as pg:
        pg.wait_for_timeout(700)
        x, y = pg.evaluate("""()=>{const r=document.querySelector(
          '#deck-stage .an-item').getBoundingClientRect();
          return [r.x+r.width/2,r.y+r.height/2];}""")
        pg.mouse.click(x, y)
        pg.wait_for_timeout(400)
        for c in ("@lift", "@calm"):
            pg.evaluate("c=>document.querySelector('#fmt-bgquick [data-c=\"'"
                        "+c+'\"]').click()", c)
            pg.wait_for_timeout(300)
        _press(pg, "#fmt-hist")
        seen = pg.evaluate("""()=>[...document.querySelectorAll('.oh-thumb')]
          .filter(e=>e.getClientRects().length).map(e=>{
            const r=e.getBoundingClientRect(),p=e.querySelector('path');
            return [r.width/r.height,p&&p.getAttribute('d'),
              p&&p.getAttribute('fill')];})""")
        assert len(seen) == 3, seen
        # half as wide as high: 9% of 16 by 32% of 9
        assert all(r == pytest.approx(0.5, rel=0.05) for r, _, _ in seen), seen
        assert len({d for _, d, _ in seen}) == 1 and seen[0][1], seen
        assert len({fill for _, _, fill in seen}) == 3, seen
