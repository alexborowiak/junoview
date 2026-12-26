# ruff: noqa: F811
"""A chart's names are whole where there is room, and the numbers pop-up
stands beside the chart it draws, in a browser.

Driven: the names along the bottom of a bar, a line and a scatter of words
(whole, on two lines, or cut where there is no room); and Edit numbers on a
chart at each side of the slide and on one that fills it, with rows added,
the window narrowed, and the pop-up dragged by its heading.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

PIC = {"k": "image", "x": 97, "y": 95, "w": 2, "h": 3.5, "src": SQUARE}
LONG = ["North", "South east", "Yorkshire and the Humber", "Wales"]


def _ch(ct, cats, n=1, **k):
    a = {"k": "chart", "ct": ct, "x": 4, "y": 6, "w": 60, "h": 70,
         "cats": cats, "series": [
             {"name": f"S{j}", "ys": [(3 * i + j) % 7 + 1
                                      for i in range(len(cats))]}
             for j in range(n)]}
    a.update(k)
    return a


def _deck(*charts):
    return [{"layout": "blank", "sid": f"s{i}",
             "annots": [c] + ([PIC] if not i else [])}
            for i, c in enumerate(charts)]


# the words under the plot, the lowest lines of the chart
WORDS = """()=>{const s=document.querySelector('#deck-stage .an-chartsvg');
  return [...s.querySelectorAll('text')].filter(t=>
    t.getAttribute('text-anchor')==='middle'&&+t.getAttribute('font-size')===9
    &&!/^-?[\\d.]+%?$/.test(t.textContent)).map(t=>t.textContent);}"""
# do any two of the chart's words lie over one another, or off the chart?
CLASH = """()=>{const s=document.querySelector('#deck-stage .an-chartsvg');
  const r=[...s.querySelectorAll('text')].map(t=>[t.textContent,
    t.getBoundingClientRect()]),b=s.getBoundingClientRect(),out=[];
  r.forEach(([t,x],i)=>{if(x.left<b.left-1||x.right>b.right+1
      ||x.bottom>b.bottom+1) out.push('off '+t);
    /* (a line of text's box is taller than its letters by a third) */
    const k=x.height*.3;
    r.slice(i+1).forEach(([u,y])=>{if(x.left<y.right-1&&y.left<x.right-1
      &&x.top<y.bottom-k&&y.top<x.bottom-k) out.push(t+' / '+u);});});
  return out;}"""


def _shot(pg, name):
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        pg.screenshot(path=str(Path(os.environ["JUNOVIEW_SHOT_DIR"])
                               / f"{name}.png"))


@pytest.mark.parametrize("ct", ["bar", "line", "scatter"])
def test_the_names_are_whole_where_there_is_room(open_deck, ct):
    pg = open_deck(_deck(_ch(ct, LONG, 2, xlab="Region"),
                         _ch(ct, [f"Category number {i}" for i in range(12)]),
                         _ch(ct, ["Jan", "Feb", "Mar"])))
    pg.evaluate("SemApp.deckGo(0)")
    pg.wait_for_timeout(700)
    _shot(pg, f"names-{ct}")
    got = pg.evaluate(WORDS)
    assert "Region" not in got                     # (its size is ten)
    words = " ".join(got)
    assert "South east" in words
    assert "Yorkshire and" in got and "the Humber" in got, got
    assert pg.evaluate(CLASH) == []
    # no room for every name: every second or third, cut short, none over
    # its neighbour
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(500)
    got = pg.evaluate(WORDS)
    assert 3 < len(got) < 12 and all(w.startswith("Category") for w in got)
    assert pg.evaluate(CLASH) == []
    # short ones are as they were
    pg.evaluate("SemApp.deckGo(2)")
    pg.wait_for_timeout(500)
    assert pg.evaluate(WORDS) == ["Jan", "Feb", "Mar"]


RECTS = """()=>{const q=s=>{const r=document.querySelector(s)
    .getBoundingClientRect();return [r.left,r.top,r.right,r.bottom];};
  return {c:q('#deck-stage .an-item.an-chart,#deck-stage [data-idx="0"]'),
    p:q('#chart-data'),w:innerWidth,h:innerHeight};}"""


def _over(a, b):
    return (max(0, min(a[2], b[2]) - max(a[0], b[0]))
            * max(0, min(a[3], b[3]) - max(a[1], b[1])))


def _edit(pg):
    pg.evaluate("SemDeckChart.dataDlg(0)")
    pg.wait_for_function("!!document.getElementById('chart-data')")
    pg.wait_for_timeout(300)


def test_the_numbers_stand_beside_their_chart(open_deck):
    pg = open_deck(_deck(
        _ch("bar", LONG, 2, x=3, y=10, w=40, h=50),
        _ch("bar", LONG, 2, x=56, y=10, w=42, h=50),
        _ch("bar", LONG, 2, x=20, y=4, w=60, h=30),
        _ch("bar", LONG, 3, x=2, y=2, w=96, h=94)))
    for w in (1320, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 800})
        pg.wait_for_timeout(500)
        for i in range(4):
            pg.evaluate(f"SemApp.deckGo({i})")
            pg.wait_for_timeout(500)
            _edit(pg)
            r = pg.evaluate(RECTS)
            _shot(pg, f"numbers-{w}-{i}")
            # wholly in the window
            assert r["p"][0] >= 0 and r["p"][2] <= r["w"], (w, i, r)
            assert r["p"][1] >= 0 and r["p"][3] <= r["h"], (w, i, r)
            full = (r["c"][2] - r["c"][0]) * (r["c"][3] - r["c"][1])
            if i < 3:
                assert _over(r["c"], r["p"]) == 0, (w, i, r)
            else:
                assert _over(r["c"], r["p"]) < full * 0.5, (w, i, r)
            # taller by rows: still in the window, and still not over it
            for _ in range(4):
                pg.evaluate("[...document.querySelectorAll('#chart-data .dbtn')]"
                            ".find(b=>b.textContent==='+ Row').click()")
            pg.wait_for_timeout(300)
            r = pg.evaluate(RECTS)
            assert r["p"][3] <= r["h"] and r["p"][1] >= 0, (w, i, r)
            if i < 2:
                assert _over(r["c"], r["p"]) == 0, (w, i, r)
            pg.evaluate("document.getElementById('chart-data-cancel').click()")
            pg.wait_for_timeout(200)


def test_the_numbers_are_moved_by_their_heading(open_deck):
    pg = open_deck(_deck(_ch("bar", LONG, 2, x=3, y=10, w=40, h=50)))
    _edit(pg)
    a = pg.evaluate(RECTS)["p"]
    x, y = a[0] + 60, a[1] + 14
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x - 90, y + 70, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(200)
    b = pg.evaluate(RECTS)["p"]
    assert abs(b[0] - (a[0] - 90)) < 3 and abs(b[1] - (a[1] + 70)) < 3, (a, b)
    # ...and stay there as they are typed in
    pg.evaluate("[...document.querySelectorAll('#chart-data .dbtn')]"
                ".find(b=>b.textContent==='+ Row').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate(RECTS)["p"][0] == b[0]
    pg.keyboard.type("5")
    pg.wait_for_timeout(500)
    assert pg.evaluate("!!document.getElementById('chart-data')")
