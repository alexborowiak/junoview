# ruff: noqa: F811
"""Spacing (Design) and the first three Layout ideas, which arrange what is on
a slide, in a browser.

The slide keeps its sense: the heading is over the rest, words stay on the
figure or the box they are on, a diagram stays a diagram, a band across the
page stays where it is, and nothing is laid over anything else.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from itertools import combinations

import pytest

from app_browser_helpers import app, chromium
from objects_browser_helpers import (
    annots,
    box,
    go,
    line,
    png,
    seen,
    talk,
    words,
)

MUCH = ("Words that go on for a while to say what there is to say about it, "
        "and then some more, so that there are many lines of them.")


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def styled(x, y, w, text, style, size, **kw):
    return words(x, y, w, text, style=style, size=size, bg=0, **kw)


def title(text="Results of the second year", **kw):
    return styled(5, 5, 90, text, "h1", 5, b=1, **kw)


def body(x, y, w, text="What the picture shows, in a line or two", **kw):
    return styled(x, y, w, text, "body", 3.9, **kw)


def image(x, y, w, shape=1.5, **kw):
    """A picture w wide on a 16:9 page, `shape` times as wide as high."""
    return {"k": "image", "src": png(int(40 * shape), 40), "x": x, "y": y,
            "w": w, "h": round(w / shape * 16 / 9, 2), **kw}


def space(pg, n, how="normal"):
    """Design > Spacing on slide n: the slide's boxes before and after."""
    go(pg, n)
    pg.locator(".rbn-tabs button", has_text="Design").first.click()
    pg.wait_for_timeout(150)
    count = len(annots(pg, n))
    was = [seen(pg, i) for i in range(count)]
    pg.evaluate("h=>document.querySelector('[data-tidy=\"'+h+'\"]').click()",
                how)
    pg.wait_for_timeout(350)
    return was, [seen(pg, i) for i in range(count)]


def apart(rects):
    """No two of them overlap by more than a hair."""
    for a, b in combinations(rects, 2):
        wide = min(a["r"], b["r"]) - max(a["l"], b["l"])
        high = min(a["b"], b["b"]) - max(a["t"], b["t"])
        assert not (wide > .3 and high > .3), (a, b)


def same(a, b, slack=.4):
    assert all(abs(a[k] - b[k]) < slack for k in "ltrb"), (a, b)


def place(r, host):
    """Where the middle of r is on its host, as fractions of it."""
    return [((r["l"] + r["r"]) / 2 - host["l"]) / (host["r"] - host["l"]),
            ((r["t"] + r["b"]) / 2 - host["t"]) / (host["b"] - host["t"])]


def test_the_heading_stays_over_the_rest_whatever_style_it_wears(
        browser, tmp_path):
    with app(browser, tmp_path, talk(
            # a slide as the app makes one, its picture on the left
            [title(), image(4, 20, 47), body(56, 23, 39, MUCH)],
            # a title, its authors, and two figures with their captions
            [styled(5, 5, 90, "Results", "title", 7.2, b=1),
             styled(5, 20, 90, "Ann Author, A University", "subtitle", 3.4),
             image(4, 33, 38), image(50, 33, 38),
             styled(4, 79, 40, "Figure 1. The first", "caption", 1.7),
             styled(50, 79, 40, "Figure 2. The second", "caption", 1.7)],
            # three figures, and words typed by hand with no style
            [words(5, 5, 90, "Results", size=6), image(4, 22, 24),
             image(34, 22, 24), image(64, 22, 24),
             words(5, 60, 90, "What they show", size=3)])) as pg:
        was, now = space(pg, 0)
        same(was[0], now[0])
        apart(now)
        assert now[2]["l"] > now[1]["r"], "the words changed sides"
        assert abs(now[1]["t"] - now[2]["t"]) < .4
        was, now = space(pg, 1)
        apart(now)
        assert now[0]["b"] <= now[1]["t"] < now[1]["b"] <= now[2]["t"]
        for fig, cap in ((2, 4), (3, 5)):
            assert abs(now[cap]["l"] - now[fig]["l"]) < .5
            assert 0 < now[cap]["t"] - now[fig]["b"] < 3
        was, now = space(pg, 2)
        apart(now)
        assert all(now[0]["b"] <= r["t"] for r in now[1:])
        assert now[1]["l"] < now[2]["l"]


def test_words_on_a_figure_stay_on_it(browser, tmp_path):
    with app(browser, tmp_path, talk(
            [title(), image(20, 25, 40), words(30, 40, None, "p < 0.05"),
             words(2, 48, 24, "Amount", size=2.6, rot=270),
             body(65, 25, 30), line(68, 60, 50, 50),
             box(40, 55, 6, 8, "ellipse", fill=0)],
            [title(), box(5, 25, 40, 50),
             styled(8, 28, 30, "A card", "h3", 3, b=1),
             words(8, 38, 34, "with words of its own", size=2.6),
             body(55, 25, 40)],
            # a picture turned on its side fits its place as it is seen
            [title(), image(10, 30, 50, 2, rot=90), body(65, 25, 30)])) as pg:
        was, now = space(pg, 0)
        for i in (2, 6):
            assert place(now[i], now[1]) == pytest.approx(
                place(was[i], was[1]), abs=.02)
        # the words up its side are as far from it, and it made them room
        assert now[1]["l"] - now[3]["r"] == pytest.approx(
            was[1]["l"] - was[3]["r"], abs=.5)
        assert now[3]["l"] > 4
        a, old = annots(pg, 0)[5], line(68, 60, 50, 50)
        tip = [dict(l=v["x2"], r=v["x2"], t=v["y2"], b=v["y2"])
               for v in (a, old)]
        assert place(tip[0], now[1]) == pytest.approx(
            place(tip[1], was[1]), abs=.02)
        was, now = space(pg, 1)
        for i in (2, 3):
            assert now[i]["l"] > now[1]["l"] and now[i]["b"] < now[1]["b"]
        apart([now[0], now[1], now[4]])
        was, now = space(pg, 2)
        apart(now)
        assert now[1]["b"] < 95
        assert ((now[1]["r"] - now[1]["l"]) / (now[1]["b"] - now[1]["t"])
                == pytest.approx((was[1]["r"] - was[1]["l"])
                                 / (was[1]["b"] - was[1]["t"]), rel=.02))


def test_what_is_joined_goes_as_one(browser, tmp_path):
    def chart(**kw):
        return [box(8, 30, 18, 14, **kw), box(40, 30, 18, 14, **kw),
                box(72, 50, 18, 14, **kw),
                line(26, 37, 40, 37, c1={"i": 1}, c2={"i": 2}, **kw),
                line(58, 37, 72, 57, c1={"i": 2}, c2={"i": 3}, **kw)]

    with app(browser, tmp_path, talk(
            [title(), *chart(), body(8, 75, 80)],
            [title(), *chart(grp=1), body(8, 75, 80)],
            [title(), box(4, 20, 49, 60), image(6, 23, 45),
             body(57, 23, 39)])) as pg:
        for n in (0, 1):
            was, now = space(pg, n)
            one = [dict(l=min(r["l"] for r in rs), t=min(r["t"] for r in rs),
                        r=max(r["r"] for r in rs), b=max(r["b"] for r in rs))
                   for rs in (was[1:4], now[1:4])]
            for i in (1, 2, 3):
                assert place(now[i], one[1]) == pytest.approx(
                    place(was[i], one[0]), abs=.02)
            assert [(a["c1"]["i"], a["c2"]["i"]) for a in annots(pg, n)[4:6]
                    ] == [(1, 2), (2, 3)]
            apart([now[0], one[1], now[6]])
        was, now = space(pg, 2)
        assert place(now[2], now[1]) == pytest.approx(
            place(was[2], was[1]), abs=.02)
        assert now[2]["b"] < now[1]["b"]


def test_what_spans_the_page_stays(browser, tmp_path):
    foot = styled(6, 92, 60, "A footer", "small", 1.7, role="footer")
    with app(browser, tmp_path, talk(
            [box(0, 0, 100, 16), title(), image(4, 22, 40),
             body(52, 23, 39), foot],
            [{**image(0, -9.3, 100)}, title(), body(52, 23, 39, MUCH)],
            [title(grp=1), box(5, 15, 90, .6, grp=1), image(50, 20, 40),
             body(5, 23, 39)])) as pg:
        for n, stays in ((0, (0, 1, 4)), (1, (0, 1)), (2, (0, 1))):
            was, now = space(pg, n)
            for i in stays:
                same(was[i], now[i])
            apart([r for i, r in enumerate(now) if i not in stays]
                  + [now[stays[-1]]])
            assert all(r["t"] >= now[1]["b"] for i, r in enumerate(now)
                       if i not in stays), n


def test_columns_of_words_and_figures_keep_their_order(browser, tmp_path):
    with app(browser, tmp_path, talk(
            [title(), styled(5, 22, 42, "One side", "h2", 3.8),
             styled(53, 22, 42, "Other side", "h2", 3.8),
             body(5, 32, 42, MUCH), body(53, 32, 42, MUCH)],
            # the one on the right was made first
            [title(), image(52, 22, 44), image(4, 22, 44)],
            # as wide as the page: the words go under it, not beside it
            [title(), image(5, 20, 90, 5.5), body(5, 60, 40),
             body(52, 60, 40)])) as pg:
        was, now = space(pg, 0)
        apart(now)
        assert now[1]["l"] == pytest.approx(now[3]["l"], abs=.3)
        assert now[2]["l"] == pytest.approx(now[4]["l"], abs=.3)
        assert now[4]["l"] > now[3]["r"] and now[3]["t"] > now[1]["b"]
        was, now = space(pg, 1)
        assert now[2]["r"] < now[1]["l"]
        was, now = space(pg, 2)
        apart(now)
        assert now[1]["r"] - now[1]["l"] > 85
        assert now[2]["r"] < now[3]["l"]


def test_a_heading_on_a_poster_stays_over_its_words(browser, tmp_path):
    with app(browser, tmp_path, [{"name": "talk", "page": "a0p", "slides": [{
            "layout": "blank", "sid": "s0", "page": "a0p", "annots": [
                words(5, 2, 90, "A poster", size=4, b=1),
                words(5, 10, 40, "Introduction", size=2, b=1),
                words(5, 14, 40, MUCH * 4, size=1.2),
                {**image(5, 34, 38), "h": 17.9},
                words(5, 52.5, 38, "Figure 1. The first", size=.8),
                words(53, 10, 40, "Results", size=2, b=1),
                words(53, 14, 40, MUCH * 5, size=1.2),
                {**image(53, 40, 38), "h": 17.9},
                words(53, 58.5, 38, "Figure 2. The second", size=.8),
                words(53, 72, 40, "Conclusions", size=2, b=1),
                words(53, 75, 40, MUCH * 2, size=1.2)]}]}]) as pg:
        was, now = space(pg, 0)
        apart(now)
        for head, text in ((1, 2), (5, 6), (9, 10)):
            assert now[head]["l"] == pytest.approx(now[text]["l"], abs=.3)
            assert 0 <= now[text]["t"] - now[head]["b"] < 4
