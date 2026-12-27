# ruff: noqa: F811
"""The ways in and the ways out, in Chromium against the real app.

* every one of them in on a click and out on the next, at rest where it
  should be, in the show, the scrolling page and a saved page, moving and with
  reduced motion;
* what plays is what the click is about: Back and a redraw are still;
* choosing one: the ribbon's pop-up, its directions and length, when it
  leaves, the panel's and the Layers list's doors to it, Ctrl+Z;
* a code box that leaves keeps its output.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from junoview.notebook.deck_schema import EFFECTS
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    _click,
    open_deck,
)
from test_motion_paths_in_a_browser import (
    _a,
    _anim,
    _deck,
    _next,
    _present,
    _sh,
    _shot,
    _tab,
    _undo,
)

WORDS = ("type", "code", "count")
FX = list(EFFECTS)


def _one(t: str, i: int, **k) -> dict:
    """object i, that does effect t on click 1 and undoes it on click 2"""
    x, y = 3 + (i % 6) * 16, 4 + i // 6 * 21
    a = ({"k": "text", "x": x, "y": y, "w": 14, "size": 4, "bg": 0,
          "text": "Up to 1234" if t == "count" else "Words here"}
         if t in WORDS else
         {"k": "arrow", "x1": x, "y1": y, "x2": x + 13, "y2": y + 14}
         if t == "draw" else
         _sh(x, y, 14, 17, **({"op": 0.6} if i % 5 == 0 else {})))
    return {**a, "anim": {"type": t, "order": 0}, "out": 1,
            "outfx": {"type": t}, **k}


def _all() -> list:
    return [{"layout": "blank", "sid": "s0", "annots": [
                {"k": "image", "x": 94, "y": 92, "w": 4, "h": 6,
                 "src": _deck()[0]["annots"][0]["src"]},
                *[_one(t, i) for i, t in enumerate(FX)]]},
            {"layout": "blank", "sid": "s1", "annots": []}]


#: [how solid each object is to be seen, by its place in the list; what is
#: still moving], in the slide `q`
LOOK = """(q=>{const s=document.querySelector(q),o={};
  s.querySelectorAll('.an-item[data-idx]:not(.an-arrow-hit),'
    +'.an-arrow-line[data-idx]').forEach(e=>{
    let n=e,op=1,see=getComputedStyle(e).visibility==='visible';
    while(n&&n!==s&&n.nodeType===1){const c=getComputedStyle(n);
      op*=+c.opacity;if(c.display==='none')see=false;n=n.parentNode;}
    o[e.dataset.idx]=see?Math.round(op*100)/100:0;});
  return [o,document.getAnimations().filter(a=>a.playState==='running'
    &&s.contains(a.effect.target)).map(a=>a.animationName||'?')];})"""


def _look(pg, q="#deck-stage .slide"):
    return pg.evaluate(LOOK, q)


def _rest(pg, q="#deck-stage .slide", at_most=8000):
    """what is to be seen once nothing moves any more: no keyframes run, and
    what is drawn or typed is the same twice"""
    was = None
    for _ in range(at_most // 250):
        seen, moving = _look(pg, q)
        now = [seen, pg.evaluate("q=>document.querySelector(q).innerHTML", q)]
        if not moving and now == was:
            return seen
        was = now
        pg.wait_for_timeout(250)
    raise AssertionError(f"still moving: {moving}")


#: ends past the slide's edge, or wholly behind its mask, rather than clear
OUT_OF_SIGHT = {"slide", "wipe", "split", "iris", "clock", "drop", "swing",
                "roll"}


def _check(seen, on: bool, reduced: bool):
    for i, t in enumerate(FX, 1):
        want = (0.6 if (i - 1) % 5 == 0 and t not in WORDS and t != "draw"
                else 1) if on else 0
        if not on and not reduced and t in OUT_OF_SIGHT:
            continue
        assert seen[str(i)] == pytest.approx(want, abs=0.02), (t, on)


@pytest.mark.parametrize("reduced", [True, False])
def test_every_one_arrives_and_leaves_in_the_show(open_deck, reduced):
    pg = open_deck(_all())
    if reduced:
        pg.emulate_media(reduced_motion="reduce")
    _present(pg)
    _check(_look(pg)[0], False, True)              # nothing is there yet
    _next(pg)
    if reduced:
        assert _look(pg)[1] == []                  # it is there at once
    _check(_rest(pg), True, reduced)
    _shot(pg, "fx_in" + ("_reduced" if reduced else ""))
    _next(pg)
    _check(_rest(pg), False, reduced)


def test_every_one_arrives_and_leaves_in_a_saved_page(open_deck, browser,
                                                      tmp_path):
    pg = open_deck(_all())
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    f = tmp_path / "talk.html"
    dl.value.save_as(str(f))
    ctx = browser.new_context(viewport={"width": 1280, "height": 760})
    try:
        out = ctx.new_page()
        errs: list = []
        out.on("pageerror", lambda e: errs.append(str(e)))
        out.goto(f.as_uri(), wait_until="load")
        # as a page to read it has everything that is ever on the slide
        out.wait_for_timeout(300)
        out.evaluate("document.getElementById('jv-present').click()")
        out.wait_for_timeout(500)
        # the page that stands for the slide at a click
        q = """(()=>{document.querySelectorAll('[data-q]').forEach(
            e=>e.removeAttribute('data-q'));
          const s=document.elementsFromPoint(640,370).map(
            e=>e.closest('.slide')).filter(Boolean)[0];
          s.setAttribute('data-q','1');return 1;})()"""
        out.evaluate(q)
        assert set(_look(out, "[data-q]")[0].values()) <= {0, 1}
        _next(out)
        out.evaluate(q)
        moving = _look(out, "[data-q]")[1]
        assert len(moving) >= 10, moving           # they play there too
        _check(_rest(out, "[data-q]"), True, False)
        _next(out)
        out.evaluate(q)
        _check(_rest(out, "[data-q]"), False, False)
        assert errs == [], errs
    finally:
        ctx.close()


def test_what_is_uncovered_is_uncovered_bit_by_bit(open_deck):
    """The edge moves. A mask that only jumps from nothing to all of it looks
    the same as one that works, before and after."""
    edge = """()=>['wipe','split','iris','clock'].map((t,i)=>{
      const c=getComputedStyle(document.querySelector(
        '#deck-stage .an-item[data-idx="'+i+'"]'));
      return c.getPropertyValue(t==='clock'?'--fx-a':'--fx-p')
        +c.maskImage.slice(0,6);})"""
    pg = open_deck(_deck(*[
        {**_sh(4 + 24 * i, 30, 20, 30), "anim": {"type": t, "order": 0,
                                                 "dur": 4}}
        for i, t in enumerate(("wipe", "split", "iris", "clock"))]))
    _present(pg)
    _next(pg, wait=500)
    a = pg.evaluate(edge)
    pg.wait_for_timeout(700)
    b = pg.evaluate(edge)
    for p, q in zip(a, b, strict=True):
        assert p != q and p.strip() and "none" not in p, (a, b)
    # and it is drawn again a little past the object's edge, or one that lies
    # on a fraction of a pixel keeps a sliver of the mask there
    assert pg.evaluate("[...document.querySelectorAll('#deck-stage .an-item')]"
                       ".filter(e=>/fx-m-/.test(e.className)).map(e=>"
                       "getComputedStyle(e).outlineStyle)") == ["solid"] * 4


def test_a_bullet_that_is_wiped_in_has_its_dot(open_deck):
    """The dot stands outside the paragraph's own box, where a mask of that
    box's size would cut it off."""
    pg = open_deck(_deck({
        "k": "text", "x": 20, "y": 20, "w": 50, "size": 6, "bg": 0,
        "text": "One\nTwo",
        "html": '<p data-list="bullet">One</p><p data-list="bullet">Two</p>',
        "anim": {"type": "wipe", "order": 0, "by": "para", "dur": 3}}))
    _present(pg)
    _next(pg, wait=2200)
    w = pg.evaluate("""()=>{const e=document.querySelector(
      '#deck-stage .an-part.fx-m-wipe'),c=getComputedStyle(e);
      return [parseFloat(c.outlineWidth)/parseFloat(c.fontSize),
        c.maskImage!=='none'];}""")
    assert w[0] >= 2 and w[1]


def test_going_back_and_drawing_again_play_nothing(open_deck):
    pg = open_deck(_deck(
        _sh(10, 10, anim={"type": "rise", "order": 0}, out=1,
            outfx={"type": "rise"}),
        _sh(40, 10, anim={"type": "zoom", "order": 0}),
        {"k": "text", "x": 10, "y": 60, "w": 60, "size": 5, "bg": 0,
         "text": "Typed", "anim": {"type": "type", "order": 1}}))
    _present(pg)
    _next(pg, wait=60)
    assert len(_look(pg)[1]) == 2                  # both, on their click
    _rest(pg)
    _next(pg, wait=60)
    assert "anIn-rise" in _look(pg)[1]             # and one goes
    _rest(pg)
    pg.wait_for_timeout(1400)
    _next(pg, "ArrowLeft", wait=60)
    seen, moving = _look(pg)
    assert moving == [] and [seen[k] for k in "012"] == [1, 1, 0]
    # the window at another size
    pg.evaluate("window.dispatchEvent(new Event('resize'))")
    pg.wait_for_timeout(120)
    assert _look(pg)[1] == []
    _next(pg, "ArrowLeft", wait=60)
    seen, moving = _look(pg)
    assert moving == [] and [seen[k] for k in "012"] == [0, 0, 0]
    # and forward it plays again
    _next(pg, wait=60)
    assert len(_look(pg)[1]) == 2


# ---- Choosing one ------------------------------------------------------------

def _open(pg, sel="#anim-strip-more"):
    pg.click(sel)
    pg.wait_for_selector("#fx-pop:not([hidden])")
    pg.wait_for_timeout(200)


def _on(pg):
    return pg.evaluate("[...document.querySelectorAll('#fx-pop .fx-tile.on')]"
                       ".map(b=>b.dataset.effect)")


def _type(pg, sel, v):
    pg.fill(sel, str(v))
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(250)


def test_choosing_how_it_arrives(open_deck):
    pg = open_deck(_deck(_sh(30, 40)))
    _anim(pg)
    _open(pg)
    # the lot, under five headings, and what it is now
    assert pg.evaluate("document.querySelectorAll('#fx-pop .fx-tile').length"
                       ) == len(FX) + 1
    assert _on(pg) == ["none"]
    # nothing to set on something that is simply there
    for i in ("fxp-dir", "fxp-dur", "fxp-play"):
        assert not pg.is_visible("#" + i), i
    _shot(pg, "fx_pop")
    # it never covers what it is for
    over = pg.evaluate("""()=>{const a=document.querySelector(
      '#deck-stage .an-item[data-idx="0"]').getBoundingClientRect(),
      b=document.getElementById('fx-pop').getBoundingClientRect();
      return a.right>b.left&&a.left<b.right&&a.bottom>b.top&&a.top<b.bottom;
      }""")
    assert not over
    # pointed at, it plays on the object, and nothing has changed
    pg.hover('#fx-pop [data-effect="slide"]')
    pg.wait_for_timeout(250)
    assert "anIn-slide" in _look(pg)[1]
    assert "anim" not in _a(pg)
    # pressed, it is the one
    pg.click('#fx-pop [data-effect="slide"]')
    pg.wait_for_timeout(300)
    assert _a(pg)["anim"] == {"type": "slide", "order": 0}
    assert _on(pg) == ["slide"]
    pg.select_option("#fxp-dir", "r")
    pg.wait_for_timeout(250)
    _type(pg, "#fxp-dur", 2)
    assert _a(pg)["anim"] == {"type": "slide", "order": 0, "dir": "r",
                              "dur": 2}
    # another keeps the length, and the side where it has one
    pg.click('#fx-pop [data-effect="zoom"]')
    pg.wait_for_timeout(250)
    assert _a(pg)["anim"] == {"type": "zoom", "order": 0, "dur": 2}
    assert not pg.is_visible("#fxp-dir")
    # what an object cannot do is not in the list, nor the heading over it
    assert not pg.is_visible('#fx-pop [data-effect="type"]')
    assert pg.evaluate("[...document.querySelectorAll('#fx-pop .fxp-gh')]"
                       ".filter(e=>e.offsetWidth).map(e=>e.textContent)") == [
        "Plain", "Uncover", "Lively", "Special"]
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    assert not pg.is_visible("#fx-pop")
    # a step at a time back to where it began
    for want in ({"type": "slide", "order": 0, "dir": "r", "dur": 2},
                 {"type": "slide", "order": 0, "dir": "r"},
                 {"type": "slide", "order": 0}):
        _undo(pg)
        assert _a(pg)["anim"] == want
    _undo(pg)
    assert "anim" not in _a(pg)


def test_choosing_how_and_when_it_leaves(open_deck):
    pg = open_deck(_deck(
        _sh(30, 40, anim={"type": "fade", "order": 0}),
        _sh(60, 40, anim={"type": "fade", "order": 1})))
    _anim(pg)
    # the button is the plain thing, its arrow the choice
    pg.click("#anim-out")
    pg.wait_for_timeout(400)
    assert _a(pg)["out"] == 2 and "outfx" not in _a(pg)
    _open(pg, "#anim-out-caret")
    assert _on(pg) == ["fade"]
    pg.click('#fx-pop [data-effect="drop"]')
    pg.wait_for_timeout(300)
    assert _a(pg)["outfx"] == {"type": "drop"}
    # when the other arrives, rather than on a click of its own
    opts = pg.evaluate("[...document.getElementById('fxp-when').options]"
                       ".map(o=>o.textContent)")
    assert opts[:2] == ["On a click of its own", "After previous"]
    assert len(opts) == 3 and opts[2].startswith("When Shape"), opts
    pg.select_option("#fxp-when", label=opts[2])
    pg.wait_for_timeout(300)
    assert _a(pg)["out"] == 1 and _a(pg, 1)["anim"]["order"] == 1
    # and by itself
    pg.select_option("#fxp-when", label="After previous")
    pg.wait_for_timeout(300)
    _type(pg, "#fxp-wait", 1.5)
    assert _a(pg)["outfx"] == {"type": "drop", "after": 1.5}
    _shot(pg, "fx_pop_out")
    # to stay is to leave nothing behind
    pg.click('#fx-pop [data-effect="none"]')
    pg.wait_for_timeout(300)
    assert "out" not in _a(pg) and "outfx" not in _a(pg)


def test_the_layers_lists_step_opens_beside_its_row(open_deck):
    pg = open_deck(_deck(_sh(20, 40, anim={"type": "fade", "order": 0})))
    _click(pg, 0)
    _tab(pg, "home")
    pg.evaluate("[...document.querySelectorAll('#edit-tools button')]"
                ".find(b=>b.innerText.trim()==='Layers').click()")
    pg.wait_for_timeout(400)
    r = pg.evaluate("""()=>{const r=[...document.querySelectorAll(
      '#selpane .sp-step')].find(e=>/Arrives/.test(e.title))
      .getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
    pg.mouse.click(*r)
    pg.wait_for_selector("#step-menu:not([hidden])")
    near = """q=>{const b=document.querySelector(q).getBoundingClientRect();
      return [b.left,b.top,b.right,b.bottom,innerWidth,innerHeight];}"""
    left, top, right, bottom, w, h = pg.evaluate(near, "#step-menu")
    assert left > 40 or top > 60                  # not the window's corner
    assert top - 260 < r[1] < bottom + 260 and right <= w and bottom <= h
    pg.evaluate("[...document.querySelectorAll('#step-menu button')]"
                ".find(b=>/^Arrives: /.test(b.innerText.trim())).click()")
    pg.wait_for_selector("#fx-pop:not([hidden])")
    left, top, right, bottom, w, h = pg.evaluate(near, "#fx-pop")
    assert (left > 40 or top > 60) and right <= w and bottom <= h
    pg.click('#fx-pop [data-effect="clock"]')
    pg.wait_for_timeout(300)
    assert _a(pg)["anim"] == {"type": "clock", "order": 0}


def test_a_folded_timing_group_says_when_it_starts(open_deck):
    pg = open_deck(_deck(
        _sh(20, 40, anim={"type": "fade", "order": 0}),
        _sh(50, 40, anim={"type": "fade", "order": 1})))
    _anim(pg, 1)
    say = ("()=>document.getElementById('anim-timing-group')"
           ".getAttribute('data-say')||''")
    assert pg.evaluate(say) == "On click"
    pg.evaluate("document.getElementById('anim-withprev').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate(say) == "With previous"
    pg.evaluate("document.getElementById('anim-afterprev').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate(say) == "After previous"
    _click(pg, 2)                                  # the picture, just there
    pg.wait_for_timeout(300)
    assert pg.evaluate(say) == ""


def test_a_code_box_that_leaves_keeps_its_output(open_deck):
    pg = open_deck(_deck({
        "k": "code", "x": 10, "y": 20, "w": 40, "size": 3, "run": 1,
        "lang": "python", "text": "print(42)", "out": {"ok": True, "t": "42"}}))
    _anim(pg)
    pg.click("#anim-out")
    pg.wait_for_timeout(400)
    a = _a(pg)
    assert a["out"] == {"ok": True, "t": "42"} and a["outfx"]["at"] == 0
    _open(pg, "#anim-out-caret")
    pg.click('#fx-pop [data-effect="wipe"]')
    pg.wait_for_timeout(300)
    assert _a(pg)["outfx"] == {"type": "wipe", "at": 0}
    pg.keyboard.press("Escape")
    _present(pg)
    assert _look(pg)[0]["0"] == 1
    assert "42" in pg.evaluate("document.querySelector("
                               "'#deck-stage .an-item').innerText")
    _next(pg, wait=900)
    assert pg.evaluate("getComputedStyle(document.querySelector("
                       "'#deck-stage .an-item[data-idx=\"0\"]')).maskImage"
                       ) != "none"
    pg.keyboard.press("Escape")
    pg.wait_for_function("document.querySelector('.deck.editing')")
    pg.wait_for_timeout(300)
    _click(pg, 0)
    _tab(pg, "animation")
    _open(pg, "#anim-out-caret")
    pg.click('#fx-pop [data-effect="none"]')
    pg.wait_for_timeout(300)
    a = _a(pg)
    assert a["out"] == {"ok": True, "t": "42"} and "outfx" not in a
