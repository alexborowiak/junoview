# ruff: noqa: F811
"""A slide saved as a picture, or printed, has every look the slide has.

One deck with the looks the Format panel gives: borders, round corners,
glows, soft edges and reflections; words cut out of a gradient, lines under
words, words in a shape; points with markers and room of their own; every
style of highlight, on straight words and on bent ones.

* drawn on its own, the SVG is the PNG;
* the page a PDF is made from is the PNG too, with shapes in the places where
  a PDF reader would show a coarse picture, a block of colour or nothing;
* what hangs over a page's foot neither changes shape nor makes a page.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import re

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_handout_blanks_in_a_browser import _pdf
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    open_deck,
)
from test_slide_picture_in_a_browser import PIC, _differ, _make

INK, RED, BLUE = "#1b2b44", "#d62828", "#1d4ed8"
GLOW = {"b": 10, "a": 0.8, "c": "#f59e0b"}
GRAD = {"a": 0, "s": [[0, RED], [100, BLUE]]}
MARKS = ["", "pen", "brush", "fade", "box", "hatch", "dbl", "wave", "dash",
         "dot"]


def _said(**k) -> str:
    return json.dumps(k, separators=(",", ":")).replace('"', "&quot;")


def _hl(words: str, c: str, **k) -> str:
    return (f'<span data-hl="1" data-hs="{_said(c=c, **k)}" '
            f'style="background-color:{c}">{words}</span>')


def _box(x, y, html, w=28, size=3.4, **k):
    h = html if html.startswith("<p") else f"<p>{html}</p>"
    text = "\n".join(re.sub("<[^>]+>", "", p) for p in h.split("</p>")[:-1])
    return {"k": "text", "x": x, "y": y, "w": w, "size": size, "bg": 0,
            "color": INK, "text": text, "html": h, **k}


def _slide(*boxes, **k):
    return {"layout": "blank", "bg": "#ffffff", "annots": list(boxes), **k}


def _looks():
    pic = {"k": "image", "w": 20, "h": 26, "src": PIC}
    return _slide(
        {**pic, "x": 4, "y": 4, "bdc": BLUE, "bw": 4, "rad": 16},
        {**pic, "x": 28, "y": 4, "glow": GLOW, "bdc": INK, "bw": 3,
         "bds": "dash"},
        {**pic, "x": 52, "y": 4, "soft": 10},
        {**pic, "x": 76, "y": 4, "refl": {"s": 0.5, "a": 0.6}},
        {**pic, "x": 4, "y": 60, "rad": 30, "bdc": INK, "bw": 3, "glow": GLOW,
         "refl": {"s": 0.5, "a": 0.5, "d": 3, "b": 2}},
        {"k": "rect", "shape": "ellipse", "x": 30, "y": 60, "w": 18, "h": 24,
         "fill": 1, "fillc": "#fde68a", "color": RED, "sw": 3, "glow": GLOW},
        {"k": "table", "x": 54, "y": 56, "w": 40, "h": 34, "thead": 1,
         "size": 2.8, "lines": "ends",
         "rows": [["Region", "Heat"], ["North", "112"], ["South", "91"]]})


def _words():
    kinds = ("single", "double", "thick", "dotted", "dashed", "wavy")
    return _slide(
        *(_box(3, 4 + 14 * i, f"Going {k} under it", tul={"k": k, "c": RED},
               size=4) for i, k in enumerate(kinds)),
        _box(36, 4, "All of it a gradient", tgr=GRAD, size=4),
        _box(36, 18, f'Some <span data-tfx="{_said(tgr=GRAD)}">of it</span> is',
             size=4),
        _box(36, 32, "An outline", tol={"w": 1, "c": RED}, size=5, b=1),
        _box(36, 48, "Small Capitals", tcs="small", size=4),
        _box(36, 62, "Bent and a gradient", arc=40, tgr=GRAD, size=4, b=1,
             refl={"s": 0.5, "a": 0.6}),
        _box(36, 80, "In waves", warp={"k": "flag", "v": 40}, size=5),
        _box(68, 4, _hl("gradient over a line", "#e67700", k="wave"),
             tgr=GRAD, size=3.6),
        # (the fixture waits for a picture)
        {"k": "image", "x": 88, "y": 84, "w": 8, "h": 10, "src": PIC})


def _points():
    def p(words, **a):
        at = "".join(f' data-{k}="{v}"' for k, v in a.items())
        return f"<p{at}>{words}</p>"
    return _slide(
        _box(4, 4, "".join(p(w, list="number", lf="#)") for w in
                           ("One", "and more", *"abcdefghi"))),
        _box(36, 4, p("Nearer", list="bullet", li="1", lg="0.1")
             + p("Further", list="bullet", li="1", lg="0.9")
             + p("Own", list="bullet", lm="Q:", li="2.2", lg="0.4")),
        _box(36, 40, p("Kelp", list="bullet") + p("Sea grass", list="bullet"),
             align="center"),
        _box(68, 4, p("Kelp", list="number", lf="Step #:", li="4", lg="0.5")
             + p("Grass", list="number", lf="Step #:", li="4", lg="0.5")))


def _marks():
    out = []
    for i, k in enumerate(MARKS):
        o = {"k": k} if k else {}
        c = "#ffe066" if k in ("", "pen", "brush", "fade") else RED
        out += [
            _box(3, 2 + 9.4 * i, "Some " + _hl("kelp in gardens", c, **o) + " on"),
            _box(36, 2 + 9.4 * i, _hl("kelp ", c, **o)
                 + '<a href="https://example.org">' + _hl("in a", c, **o)
                 + "</a>" + _hl(" link", c, **o)),
            _box(68, 1 + 9.4 * i, "On " + _hl("the waves", c, **o) + " too",
                 warp={"k": "flag", "v": 40}, size=3)]
    return _slide(*out)


DECK = [_looks(), _words(), _points(), _marks()]

#: prints, and keeps the pages (they are cleared away 800 ms later)
PRINT = """(args)=>new Promise((ok,no)=>{const st=window.setTimeout;
  window.print=()=>{window.setTimeout=(f,ms,...a)=>ms===800?0:st(f,ms,...a);
    ok();};
  window.SemDeckPrint(...args);st(()=>no(new Error('never printed')),15000);})"""


def _printed(pg, n: int, *args):
    """The pages to be printed, as pictures of them on paper."""
    pg.evaluate(PRINT, list(args))
    pg.set_viewport_size({"width": 1280, "height": 720 * n})
    pg.conn.send("Emulation.setEmulatedMedia", {"media": "print"})
    pg.wait_for_timeout(500)
    return [pg.screenshot(clip={"x": 0, "y": 720 * i, "width": 1280,
                                "height": 720}) for i in range(n)]


def test_the_svg_has_every_look(open_deck, tmp_path):
    pg = open_deck(DECK)
    rg = list(range(len(DECK)))
    pngs = _make(pg, {"as": "png", "k": 1, "range": rg})
    svgs = [s.decode("utf-8") for s in _make(pg, {"as": "svg", "range": rg})]
    assert all("foreignObject" not in s for s in svgs)
    looks, words, points, marks = svgs
    # (the straight words under a bent drawing of them are not drawn)
    assert "Going" in words and "In waves" not in words
    # a border is as long as what it is round, not as the picture
    assert 'width="100%"' not in looks
    # one line is the letters' own, the others are drawn
    assert words.count('text-decoration="underline"') == 0
    assert "stroke-dasharray" in words
    # a marker, as it is said, is words
    for w in ("Q:", "Step 1:", "11)"):
        assert f">{w}<" in points, w
    # a marker's figures are all one width, as on the slide
    assert points.count("tabular-nums") >= 11
    assert marks.count("<clipPath") >= 10
    p2 = pg.context.new_page()
    p2.set_viewport_size({"width": 1280, "height": 720})
    for i, s in enumerate(svgs):
        f = tmp_path / f"s{i}.svg"
        f.write_text(s, encoding="utf-8")
        p2.goto(f.as_uri())
        p2.wait_for_timeout(300)
        got = _differ(pg, pngs[i], p2.screenshot())
        # (a hatching is the same lines from another place along)
        assert got["thin"] < 0.012, (i, got)
        assert got["blocks"] <= (40 if i == 3 else 0), (i, got)
    p2.close()


def test_a_printed_page_has_every_look(open_deck):
    pg = open_deck(DECK)
    pngs = _make(pg, {"as": "png", "k": 1, "range": list(range(len(DECK)))})
    pages = _printed(pg, len(DECK))
    for i, got in enumerate(pages):
        d = _differ(pg, pngs[i], got)
        assert d["thin"] < 0.02, (i, d)
        assert d["blocks"] <= (40 if i == 3 else 0), (i, d)
    left, drawn, far, letters, cut, fade = pg.evaluate("""()=>{
      const r=document.querySelector('#print-root'),
        q=s=>[...r.querySelectorAll(s)],see=e=>getComputedStyle(e);
      return [q('.hl-fx').filter(e=>see(e).backgroundImage!=='none'
          &&see(e).visibility!=='hidden').length,
        q('.an-hlsvg').map(e=>e.querySelectorAll(':scope>g').length),
        q('.tfx-grad,[data-tfx*="tgr"]').filter(e=>see(e).visibility!=='hidden')
          .map(e=>Math.min(...[...e.getClientRects()].map(b=>b.width))),
        q('.an-arcsvg text[fill^="url("]').length,
        q('.an-arcsvg rect[mask]').length,
        q('.an-refl').map(e=>e.offsetHeight-e.firstChild.offsetHeight)];}""")
    # a tile repeated behind the words is a coarse picture in a PDF: every
    # line of it is shapes instead (4 kinds, in one piece and in three, and
    # the line under the gradient words)
    assert left == 0
    assert sorted(drawn) == [1] * 5 + [3] * 4
    # a mask's edges show in some readers: they are far off the page
    assert len(far) == 3 and min(far) > 10000
    # letters filled with a gradient are nothing in some readers, in the bent
    # words and in their reflection
    assert letters == 0 and cut == 2
    # and some draw what lies along the edge of a reflection's fade
    assert len(fade) == 3 and min(fade) >= 80


def test_what_hangs_over_the_foot_makes_no_page_of_its_own(open_deck):
    """A page with crop marks let it through, onto the next sheet and, from
    the last one, a sheet of its own."""
    over = {"k": "rect", "shape": "ellipse", "x": 30, "y": 80, "w": 20,
            "h": 40, "fill": 1, "fillc": BLUE, "color": "none"}
    sl = _slide(over, {"k": "image", "x": 60, "y": 70, "w": 20, "h": 50,
                       "src": PIC})
    for more in ({}, {"cropMarks": 1}, {"cropMarks": 1, "page": "a4p"}):
        pg = open_deck([sl, sl], more=more)
        pg.evaluate(PRINT, [])
        raw = _pdf(pg)
        assert len(re.findall(rb"/Type\s*/Page\b", raw)) == 2, more


def test_the_sheet_of_comments_can_be_read_in_a_dark_talk(open_deck):
    sl = _slide({"k": "image", "x": 60, "y": 10, "w": 20, "h": 30, "src": PIC},
                bg="#14213d", comments=[{"id": "c1", "by": "me",
                                         "text": "A comment"}])
    pg = open_deck([sl], more={"bg": "#14213d"})
    pg.evaluate(PRINT, ["slides", True])
    got = pg.evaluate("""()=>{const e=document.querySelector(
      '#print-root .print-comments'),c=getComputedStyle(e);
      return [e.textContent,c.backgroundColor,c.color];}""")
    assert "A comment" in got[0]
    assert got[1:] == ["rgb(255, 255, 255)", "rgb(17, 17, 17)"]
