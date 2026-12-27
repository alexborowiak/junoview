# ruff: noqa: F811
"""An object, or a part of one, as the point of a click, in Chromium against
the real app.

* the page moves in on it, straight on to the next, and back out, within its
  own frame;
* a larger copy of it, of its cells or of a part of it; the rest blurred, with
  words or a part of a picture left sharp; a glow; a band of light;
* how long each stays, stepping back, reduced motion;
* the same in the presenter's window, a saved page, the scrolling page and a
  PDF with a page for each click;
* tried from the Animation panel, with nothing left behind;
* the words one is on, as the rest is typed.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    _click,
    open_deck,
)
from test_motion_paths_in_a_browser import (
    _a,
    _deck,
    _next,
    _present,
    _sh,
    _shot,
    _tab,
    _undo,
)

WORDS = "Revenue grew in every region"
TEXT = {"k": "text", "oid": "t", "x": 6, "y": 6, "w": 60, "size": 5, "bg": 0,
        "text": WORDS}
TABLE = {"k": "table", "oid": "g", "x": 55, "y": 60, "w": 40, "h": 24,
         "rows": [["Region", "Sales"], ["North", "19"], ["South", "16"]]}
GREW = {"t": [8, 12], "w": "grew"}


def _slide(*focus: dict | list | None) -> list:
    """words, a shape and a table, with these focuses, and a picture"""
    things = [TEXT, _sh(8, 30, 20, 20, oid="s"), TABLE]
    focus = (*focus, None, None, None)[:3]
    return _deck(*({**a, **({"focus": f} if f else {})}
                   for a, f in zip(things, focus, strict=True)))


#: how a slide looks: {k: how far in the page is, soft: the objects that are
#: blurred, glow: those that glow, lens, lit: copies there are, copy: what the
#: words in the larger copy say, mid: where object `i` is on the screen}
SEE = """([q,i])=>{const s=document.querySelector(q),
  l=s.querySelector('.annot-layer'),o={soft:[],glow:[]};
  o.k=+new DOMMatrix(getComputedStyle(s).transform).a.toFixed(3);
  l.querySelectorAll('.an-item[data-idx]').forEach(e=>{
    const f=getComputedStyle(e).filter;
    if(/blur/.test(f)) o.soft.push(+e.dataset.idx);
    if(/drop-shadow/.test(f)) o.glow.push(+e.dataset.idx);});
  const z=l.querySelector('.an-lens');
  o.lens=z?z.getBoundingClientRect().toJSON():null;
  o.copy=z?z.textContent.trim():'';
  o.lit=l.querySelectorAll('.an-lit').length;
  o.sharp=[...l.querySelectorAll('.an-sharp')].length;
  o.from=l.querySelectorAll('.an-lens-from').length;
  const e=l.querySelector('.an-item[data-idx="'+i+'"]');
  const r=e.getBoundingClientRect();
  o.mid=[r.x+r.width/2,r.y+r.height/2];o.w=r.width;o.h=r.height;
  o.moving=s.getAnimations({subtree:true}).filter(a=>
    a.id.startsWith('fc/')&&a.playState==='running'
    &&a.effect.getTiming().iterations!==Infinity).length;
  return o;}"""

SHOW = "#deck-stage .slide"


def _see(pg, i=1, q=SHOW):
    return pg.evaluate(SEE, [q, i])


def _rest(pg, i=1, q=SHOW):
    """...once it has come to rest"""
    for _ in range(40):
        got = _see(pg, i, q)
        if not got["moving"]:
            pg.wait_for_timeout(60)
            return _see(pg, i, q)
        pg.wait_for_timeout(100)
    raise AssertionError("still moving")


def _frame(pg):
    """the page before anything moves in on it: left, top, width, height"""
    return pg.evaluate("q=>{const r=document.querySelector(q)"
                       ".getBoundingClientRect();"
                       "return [r.x,r.y,r.width,r.height]}", SHOW)


# ---- The show ------------------------------------------------------------------

def test_the_page_moves_in_on_to_the_next_and_back_out(open_deck):
    pg = open_deck(_slide(None, {"at": 0, "fx": "zoom"},
                          {"at": 1, "fx": "zoom"}))
    _present(pg)
    x, y, w, h = _frame(pg)
    assert _see(pg)["k"] == 1
    _next(pg, wait=250)
    half = _see(pg)["k"]
    assert 1 < half < 3                          # on its way
    one = _rest(pg)
    assert one["k"] == 3
    assert abs(one["mid"][0] - (x + w / 2)) < w * 0.17
    assert abs(one["mid"][1] - (y + h / 2)) < h * 0.03
    _shot(pg, "focus_zoom")
    # nothing of it is drawn past the page's own frame
    clip = pg.evaluate("q=>getComputedStyle(document.querySelector(q)"
                       ".parentNode).clipPath", SHOW)
    assert clip.startswith("inset(")
    # straight on to the table, without the page coming back in between
    _next(pg, wait=60)
    low = 9
    for _ in range(14):
        low = min(low, _see(pg)["k"])
        pg.wait_for_timeout(50)
    two = _rest(pg, 2)
    assert 1.5 < two["k"] < 3 and low > 1.4
    assert abs(two["mid"][0] - (x + w / 2)) < w * 0.12
    # back a step: the shape again; and out at the end
    _next(pg, "ArrowLeft")
    assert _rest(pg)["k"] == 3
    _next(pg)
    _rest(pg)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    assert pg.evaluate("q=>document.querySelector(q).style.transform",
                       SHOW) == ""


def test_the_rest_blurs_and_words_or_a_part_stay_sharp(open_deck):
    pg = open_deck(_slide(
        {"at": 1, "fx": "spot", **GREW}, {"at": 0, "fx": "spot"},
        {"at": 2, "fx": "spot", "c": [1, 0, 1, 1]}))
    _present(pg)
    _next(pg)
    pg.wait_for_timeout(500)
    got = _rest(pg)
    # all of an object: every other one blurs
    assert got["soft"] == [0, 2, 3] and got["sharp"] == 0
    # some words: the box blurs as well, with a copy of them in the hole
    _next(pg)
    pg.wait_for_timeout(500)
    got = _rest(pg)
    assert got["soft"] == [0, 1, 2, 3] and got["sharp"] == 1
    lit, box = pg.evaluate("""()=>{const l=document.querySelector(
        '#deck-stage .annot-layer');
      const r=e=>{const q=e.getBoundingClientRect();
        return [q.x,q.y,q.right,q.bottom]};
      const t=l.querySelector('.an-item[data-idx="0"] .an-tx'),
        g=document.createRange(),n=document.createTreeWalker(t,4).nextNode();
      g.setStart(n,8);g.setEnd(n,12);
      return [r(l.querySelector('.an-sharp')),r(g)]}""")
    assert lit[0] < box[0] and lit[2] > box[2]
    assert lit[2] - lit[0] < (box[2] - box[0]) * 2
    _shot(pg, "focus_words_sharp")
    # some cells
    _next(pg)
    pg.wait_for_timeout(500)
    got = _rest(pg)
    assert got["soft"] == [0, 1, 2, 3] and got["sharp"] == 1
    # and nothing of it is left on the next slide or in the editor
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    got = _see(pg)
    assert got["soft"] == [] and got["sharp"] == 0
    assert pg.evaluate("document.querySelectorAll('#deck-stage "
                       "[style*=evenodd]').length") == 0


def test_a_larger_copy_of_cells_or_of_a_part_floats(open_deck):
    pg = open_deck(_slide(
        None, {"at": 1, "fx": "lens", "r": [0.1, 0.1, 0.4, 0.4]},
        {"at": 0, "fx": "lens", "c": [1, 0, 1, 1]}))
    _present(pg)
    x, y, w, h = _frame(pg)
    _next(pg)
    pg.wait_for_timeout(700)
    got = _rest(pg, 2)
    assert "North" in got["copy"]
    z = got["lens"]
    # wider than the row it is of, on the page, and the page is where it was
    assert z["width"] > w * 0.4 * 1.2 and got["k"] == 1
    assert z["x"] >= x and z["x"] + z["width"] <= x + w + 1
    assert z["y"] >= y and z["y"] + z["height"] <= y + h + 1
    # a part of something has a frame, with lines to its copy
    _next(pg)
    pg.wait_for_timeout(800)
    got = _rest(pg)
    assert got["from"] == 1 and got["lens"]
    assert got["lens"]["width"] / (w * 0.2 * 0.4) > 2
    _shot(pg, "focus_lens_part")


def test_a_glow_stays_as_long_as_it_is_told_to(open_deck):
    pg = open_deck(_slide(
        {"at": 1, "fx": "shine"}, {"at": 0, "fx": "glow", "stay": 2},
        {"at": 2, "fx": "glow", "stay": 0, "color": "#ff0000"}))
    _present(pg)
    seen = []
    for _ in range(3):
        _next(pg)
        pg.wait_for_timeout(700)
        seen.append(_see(pg)["glow"])
    assert seen == [[1], [1], [2]]
    assert "rgb(255, 0, 0)" in pg.evaluate(
        "getComputedStyle(document.querySelector("
        "'#deck-stage .an-item[data-idx=\"2\"]')).filter")
    # the band of light was there and is gone by itself
    _next(pg, "ArrowLeft")
    _next(pg, "ArrowLeft")
    _next(pg)
    pg.wait_for_timeout(250)
    there = "document.querySelectorAll('#deck-stage .an-shine').length"
    assert pg.evaluate(there) == 1
    assert _see(pg)["moving"] >= 2
    pg.wait_for_timeout(1500)
    assert _see(pg)["moving"] == 0


def test_with_reduced_motion_it_is_there_at_once(open_deck):
    pg = open_deck(_slide(None, [{"at": 0, "fx": "zoom"},
                                 {"at": 1, "fx": "glow"}],
                          {"at": 2, "fx": "spot"}))
    pg.emulate_media(reduced_motion="reduce")
    _present(pg)
    _next(pg, wait=60)
    got = _see(pg)
    assert got["k"] == 3 and got["moving"] == 0
    _next(pg, wait=60)
    got = _see(pg)
    assert got["k"] == 1 and got["glow"] == [1] and got["moving"] == 0
    _next(pg, wait=60)
    got = _see(pg, 2)
    assert got["soft"] == [0, 1, 3] and got["glow"] == []


# ---- Everywhere else a slide is played --------------------------------------------

def test_the_presenter_window_shows_it(open_deck):
    pg = open_deck(_slide(
        {"at": 1, "fx": "spot", **GREW}, {"at": 0, "fx": "zoom"}))
    _tab(pg, "present")
    with pg.expect_popup() as pop:
        pg.evaluate("document.getElementById('pr-presenter').click()")
    pop = pop.value
    pg.wait_for_timeout(700)
    _present(pg)
    look = """()=>{const s=[...document.querySelectorAll('.slide')][0];
      return [+new DOMMatrix(getComputedStyle(s).transform).a.toFixed(2),
        s.querySelectorAll('.an-spotlit').length,
        s.querySelectorAll('.an-sharp').length,
        getComputedStyle(s.parentNode).overflow]}"""
    _next(pg, wait=1300)
    got = pop.evaluate(look)
    assert got[0] == 3 and got[3] == "hidden"
    _next(pg, wait=900)
    assert pop.evaluate(look)[1:3] == [1, 1]


@pytest.mark.parametrize("reduced", [False, True])
def test_a_saved_page_plays_it(open_deck, browser, tmp_path, reduced):
    pg = open_deck(_slide(
        {"at": 1, "fx": "spot", **GREW},
        [{"at": 0, "fx": "zoom"}, {"at": 3, "fx": "glow"}],
        {"at": 2, "fx": "lens"}))
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    f = tmp_path / "talk.html"
    dl.value.save_as(str(f))
    ctx = browser.new_context(viewport={"width": 1280, "height": 760})
    try:
        out = ctx.new_page()
        if reduced:
            out.emulate_media(reduced_motion="reduce")
        errs: list = []
        out.on("pageerror", lambda e: errs.append(str(e)))
        out.goto(f.as_uri(), wait_until="load")
        out.wait_for_timeout(300)
        out.evaluate("document.getElementById('jv-present').click()")
        out.wait_for_timeout(500)
        here = """(()=>{document.querySelectorAll('[data-q]').forEach(
            e=>e.removeAttribute('data-q'));
          const s=document.elementsFromPoint(640,370).map(
            e=>e.closest('.slide')).filter(Boolean)[0];
          s.setAttribute('data-q','1');return 1;})()"""

        def see(i=1):
            out.evaluate(here)
            return (_see if reduced else _rest)(out, i, "[data-q]")
        assert see()["k"] == 1
        _next(out, wait=120)
        if not reduced:
            out.evaluate(here)
            assert 1 < _see(out, 1, "[data-q]")["k"] < 3
        got = see()
        assert got["k"] == 3 and got["soft"] == []
        _next(out, wait=600)
        got = see()
        assert got["k"] == 1 and got["sharp"] == 1
        assert got["soft"] == [0, 1, 2, 3]
        _next(out, wait=700)
        got = see(2)
        assert got["soft"] == [] and "North" in got["copy"]
        _next(out, wait=500)
        got = see()
        assert got["glow"] == [1] and got["lens"] is None
        # and back
        for _ in range(3):
            _next(out, "ArrowLeft", wait=150)
        assert see()["k"] == 3
        assert errs == []
    finally:
        ctx.close()


def test_the_scrolling_page_plays_it_and_is_left_to_be_read(open_deck):
    pg = open_deck(_slide(
        {"at": 0, "fx": "spot", **GREW}, {"at": 2, "fx": "zoom"},
        {"at": 1, "fx": "glow"}))
    _tab(pg, "present")
    pg.evaluate("document.getElementById('pr-scroll').click()")
    seen = {"k": 1.0, "sharp": 0, "glow": 0}
    out = 0                       # it goes back out, and does not jump
    for _ in range(300):
        got = pg.evaluate("""()=>{const s=document.querySelector(
            '.deck-scroll-body .print-page .slide');
          if(!s) return null;
          return [new DOMMatrix(getComputedStyle(s).transform).a,
            s.querySelectorAll('.an-sharp').length,
            [...s.querySelectorAll('.an-item[data-idx]')].filter(e=>
              /drop-shadow/.test(getComputedStyle(e).filter)).length]}""")
        if got:
            seen["k"] = max(seen["k"], got[0])
            seen["sharp"] = max(seen["sharp"], got[1])
            seen["glow"] = max(seen["glow"], got[2])
            out += seen["k"] > 2.9 and 1.01 < got[0] < 2.9
            if seen["glow"] and got == [1, 0, 0]:
                break
        pg.wait_for_timeout(50)
    assert seen["k"] == pytest.approx(3, abs=0.01)
    assert seen["sharp"] == 1 and seen["glow"] == 1 and out
    assert got == [1, 0, 0], "something is still pointed out"


def test_a_pdf_has_it_on_the_page_of_its_click(open_deck):
    pg = open_deck(_slide(
        {"at": 1, "fx": "spot", **GREW}, {"at": 0, "fx": "zoom"},
        {"at": 2, "fx": "lens"}))
    got = pg.evaluate("""async()=>{const r=await SemDeckStepsRoot();
      r.style.cssText='position:absolute;left:0;top:0;display:block';
      document.body.appendChild(r);
      const o=[...r.querySelectorAll('.print-page')].map(p=>{
        const s=p.querySelector('.slide');
        return [+new DOMMatrix(getComputedStyle(s).transform).a.toFixed(2),
          s.querySelectorAll('.an-sharp').length,
          s.querySelectorAll('.an-lens').length,
          s.getAnimations({subtree:true}).length]});
      r.remove();return o;}""")
    assert got == [[1, 0, 0, 0], [3, 0, 0, 0], [1, 1, 0, 0], [1, 0, 1, 0]]


# ---- The editor ------------------------------------------------------------------

def _cfg(pg, i):
    _click(pg, i)
    _tab(pg, "animation")
    pg.evaluate("document.getElementById('animpane').hidden&&"
                "document.getElementById('vw-anim').click()")
    pg.wait_for_timeout(250)
    pg.evaluate("document.getElementById('animpane-tab-cfg').click()")
    pg.wait_for_timeout(250)


def _chip(pg, name):
    pg.evaluate("n=>[...document.querySelectorAll('#animpane-cfg button')]"
                ".filter(b=>b.textContent.trim()===n)[0].click()", name)


def test_choosing_one_shows_it_and_leaves_nothing_behind(open_deck):
    pg = open_deck(_slide())
    _cfg(pg, 1)
    clean = pg.evaluate("document.querySelector('#deck-stage .slide')"
                        ".parentNode.style.clipPath")
    for name, fx in (("Zoom in", "zoom"), ("Magnify", "lens"),
                     ("Blur the rest", "spot"), ("Glow", "glow"),
                     ("Shine", "shine")):
        _chip(pg, name)
        pg.wait_for_timeout(350)
        assert _a(pg, 1)["focus"]["fx"] == fx
        got = _see(pg)
        assert (got["k"] > 1 if fx == "zoom" else got["lens"]
                if fx == "lens" else got["soft"] == [0, 2, 3]
                if fx == "spot" else got["glow"] == [1]
                if fx == "glow" else got["lit"]), name
        pg.wait_for_timeout(4200)
        got = _see(pg)
        assert got["k"] == 1 and not got["lens"] and not got["soft"], name
        assert not got["glow"] and not got["lit"], name
        assert pg.evaluate("document.querySelector('#deck-stage .slide')"
                           ".parentNode.style.clipPath") == clean, name
    # five choices are five steps to undo
    for fx in ("glow", "spot", "lens", "zoom"):
        _undo(pg)
        assert _a(pg, 1)["focus"]["fx"] == fx
    _undo(pg)
    assert "focus" not in _a(pg, 1)


def test_it_stays_on_its_words_as_the_rest_is_typed(open_deck):
    pg = open_deck(_slide({"at": 0, "fx": "glow", **GREW}))
    pg.dblclick("#deck-stage .an-item[data-idx='0'] .an-tx")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+Home")
    pg.keyboard.type("Total ")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    a = _a(pg, 0)
    assert a["text"] == "Total " + WORDS
    f = a["focus"]
    assert f["w"] == "grew" and a["text"][f["t"][0]:f["t"][1]] == "grew"
    # the typing is one step, and its words come back to where they were
    _undo(pg)
    a = _a(pg, 0)
    assert a["text"] == WORDS and a["focus"]["t"] == [8, 12]
