# ruff: noqa: F811
"""An object that moves along a path on a click, in a browser.

Driven:

* Animation > Motion path: the kinds, drawn; a path drawn by hand, dragged or
  corner by corner; its numbers on the ribbon and in the Animation panel;
* the path on the slide only while its object is selected and the Animation
  tab is up, its points dragged, inserted and removed, each one Ctrl+Z step;
* Preview, with reduced motion asked for;
* the show: along the path, at its end for the rest of the slide, back with a
  step back; several paths one after another; there and back; until the slide
  ends; by itself; with a wobble; with an arrow tied to what moves; reduced
  motion; the presenter window; the Story;
* the standalone page, the scrolling page, the PDF's page for each click;
* the order of clicks, copies, clones, Remove all.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import os
from pathlib import Path

import pytest

from junoview.notebook.pptx_read import read_pptx
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _blank,
    _click,
    open_deck,
)

PIC = {"k": "image", "x": 92, "y": 90, "w": 6, "h": 8, "src": SQUARE}


def _deck(*boxes, **k):
    return [{"layout": "blank", "sid": "s0", "bg": "#ffffff",
             "annots": [*boxes, PIC], **k}]


def _sh(x=10, y=40, w=12, h=20, **k):
    return {"k": "rect", "shape": "roundRect", "x": x, "y": y, "w": w, "h": h,
            "color": "#1f5fa8", "fill": 1, "fillc": "#9cc4ee", "sw": 2, **k}


def _line(dx=40, dy=0, at=0, **k):
    return {"at": at, "k": "line", "pts": [[0, 0], [dx, dy]], "dur": 4,
            "ease": "linear", **k}


def _a(pg, i=0, s=0):
    return pg.evaluate("([s,i])=>SemApp.deckPres().slides[s].annots[i]",
                       [s, i])


def _tab(pg, t):
    pg.evaluate("t=>document.querySelector('.rbn-tab[data-tab='+t+']')"
                ".click()", t)
    pg.wait_for_timeout(350)


def _undo(pg):
    pg.evaluate("document.activeElement&&document.activeElement.blur&&"
                "document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(350)


def _shot(pg, name):
    d = os.environ.get("JUNOVIEW_SHOT_DIR")
    if d:
        pg.screenshot(path=str(Path(d) / (name + ".png")))


# the middle of item i, percent of the page it is drawn on
AT = """([i,area])=>{const l=document.querySelector(area+' .annot-layer')
  .getBoundingClientRect();
  const e=document.querySelector(area+' .an-item[data-idx="'+i+'"]')
    ||document.querySelector(area+' .an-arrow-line[data-idx="'+i+'"]');
  const r=e.getBoundingClientRect();
  return [(r.x+r.width/2-l.x)/l.width*100,(r.y+r.height/2-l.y)/l.height*100];
}"""
# stop every movement `ms` into itself
HOLD = """ms=>{document.getAnimations().forEach(a=>{
  const t=a.effect.getTiming();
  if(a.effect.getKeyframes().some(k=>k.translate)&&t.duration>=1000){
    a.pause();a.currentTime=ms;}});}"""


def _at(pg, i=0, area="#deck-stage"):
    return [round(v, 1) for v in pg.evaluate(AT, [i, area])]


def _near(a, b, tol=0.6):
    assert abs(a[0] - b[0]) <= tol and abs(a[1] - b[1]) <= tol, (a, b)


def _over(pg):
    return pg.evaluate("document.querySelectorAll('.mop-over').length")


def _handle(pg, n):
    return pg.evaluate(
        "n=>{const r=document.querySelector('.mop-over .mop-pt[data-n=\"'+n"
        "+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]}", n)


def _page_xy(pg, x, y):
    return pg.evaluate(
        "([x,y])=>{const r=document.querySelector('#deck-stage .annot-layer')"
        ".getBoundingClientRect();"
        "return [r.x+r.width*x/100,r.y+r.height*y/100]}", [x, y])


def _drag(pg, a, b, steps=6, key=None):
    pg.mouse.move(*a)
    pg.mouse.down()
    if key:
        pg.keyboard.down(key)
    for k in range(1, steps + 1):
        pg.mouse.move(a[0] + (b[0] - a[0]) * k / steps,
                      a[1] + (b[1] - a[1]) * k / steps)
    pg.mouse.up()
    if key:
        pg.keyboard.up(key)
    pg.wait_for_timeout(400)


def _anim(pg, i=0):
    _click(pg, i)
    _tab(pg, "animation")


def _add(pg, k):
    pg.evaluate("document.getElementById('anim-mop').click()")
    pg.wait_for_timeout(250)
    pg.click(f"#mop-menu .mop-kind[data-k={k}]")
    pg.wait_for_timeout(400)


def _set(pg, sel, v):
    pg.evaluate("([q,v])=>{const e=document.querySelector(q);e.value=v;"
                "e.dispatchEvent(new Event('change',{bubbles:true}));}",
                [sel, v])
    pg.wait_for_timeout(300)


def _bytes(pg):
    """the deck as a .pptx"""
    return base64.b64decode(pg.evaluate("""async () => {
      const r = await window.SemDeckPptx();
      const u = new Uint8Array(await r.blob.arrayBuffer());
      let s = '';
      for (let i = 0; i < u.length; i += 0x8000)
        s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
      return btoa(s);}"""))


def _present(pg):
    pg.evaluate("document.getElementById('pr-start').click()")
    pg.wait_for_function("!document.querySelector('.deck.editing')")
    pg.wait_for_timeout(600)


def _next(pg, key="ArrowRight", wait=150):
    pg.keyboard.press(key)
    pg.wait_for_timeout(wait)


# --------------------------------------------------------------------------
# the editor


@pytest.mark.parametrize("k,n,pts", [
    ("line", 2, 2), ("curve", 4, 4), ("arc", 3, 3), ("circle", 3, 3),
    ("loop", 4, 4)])
def test_each_kind_is_given_from_the_menu(open_deck, k, n, pts):
    pg = open_deck(_deck(_sh()))
    _anim(pg)
    assert _over(pg) == 0
    _add(pg, k)
    p = _a(pg)["paths"]
    assert len(p) == 1 and p[0]["k"] == k and len(p[0]["pts"]) == pts
    assert p[0]["at"] == 0 and p[0]["pts"][0] == [0, 0]
    # looked at: the path, and a handle on each of its points
    assert _over(pg) == 1
    assert pg.evaluate("document.querySelectorAll('.mop-over .mop-pt')"
                       ".length") == n
    _near([round(v, 1) for v in pg.evaluate(
        """()=>{const l=document.querySelector('#deck-stage .annot-layer')
          .getBoundingClientRect();
          const r=document.querySelector('.mop-pt.mop-start')
            .getBoundingClientRect();
          return [(r.x+r.width/2-l.x)/l.width*100,
            (r.y+r.height/2-l.y)/l.height*100]}""")], [16, 50])
    # ...and played, once, and put back where it is edited
    pg.wait_for_timeout(3000)
    _near(_at(pg), [16, 50])
    _shot(pg, "mp_" + k)
    _undo(pg)
    assert "paths" not in _a(pg)
    assert _over(pg) == 0


def test_the_path_is_there_only_while_it_is_looked_at(open_deck):
    pg = open_deck(_deck(_sh(paths=[_line()]), _sh(x=60)))
    assert _over(pg) == 0
    _click(pg, 0)
    _tab(pg, "object")
    assert _over(pg) == 0
    _tab(pg, "animation")
    assert _over(pg) == 1
    # the panel shows it on any tab
    _tab(pg, "object")
    assert _over(pg) == 0
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_timeout(400)
    assert _over(pg) == 1
    pg.evaluate("document.getElementById('animpane-close').click()")
    pg.wait_for_timeout(300)
    _tab(pg, "animation")
    _click(pg, 1)
    assert _over(pg) == 0
    _click(pg, 0)
    assert _over(pg) == 1
    # nowhere a slide is shown: the strip, the show
    assert pg.evaluate("document.querySelectorAll('#film .mop-over,"
                       ".film-thumb .mop-over').length") == 0
    _present(pg)
    assert _over(pg) == 0
    _next(pg, wait=400)
    assert _over(pg) == 0


def test_its_points_are_dragged_put_in_and_taken_out(open_deck):
    pg = open_deck(_deck(_sh(paths=[_line(30)])))
    _anim(pg)
    # the end
    _drag(pg, _handle(pg, 1), _page_xy(pg, 66, 80))
    end = _a(pg)["paths"][0]["pts"][1]
    _near(end, [50, 30], 0.5)
    _undo(pg)
    assert _a(pg)["paths"][0]["pts"] == [[0, 0], [30, 0]]
    # Shift keeps it level
    _drag(pg, _handle(pg, 1), _page_xy(pg, 66, 54), key="Shift")
    end = _a(pg)["paths"][0]["pts"][1]
    assert abs(end[1]) < 0.05 and end[0] > 45, end
    _undo(pg)
    # the start is the object's own place: it goes there, and the end stays
    _drag(pg, _handle(pg, 0), _page_xy(pg, 20, 30))
    a = _a(pg)
    _near([a["x"], a["y"]], [14, 20], 0.6)
    assert a["paths"][0]["pts"][0] == [0, 0]
    _near(a["paths"][0]["pts"][1], [26, 20], 0.6)
    _near(_at(pg), [20, 30], 0.8)
    _undo(pg)
    a = _a(pg)
    assert [a["x"], a["y"]] == [10, 40]
    assert a["paths"][0]["pts"] == [[0, 0], [30, 0]]
    # a double-click on the line puts a point there, and one on a point
    # takes it out
    x, y = _page_xy(pg, 35, 50)
    pg.mouse.dblclick(x, y)
    pg.wait_for_timeout(500)
    p = _a(pg)["paths"][0]
    assert p["k"] == "poly" and len(p["pts"]) == 3
    _near(p["pts"][1], [19, 0], 0.8)
    _drag(pg, _handle(pg, 1), _page_xy(pg, 35, 20))
    _near(_a(pg)["paths"][0]["pts"][1], [19, -30], 0.6)
    pg.mouse.dblclick(*_handle(pg, 1))
    pg.wait_for_timeout(500)
    p = _a(pg)["paths"][0]
    assert p["k"] == "line" and len(p["pts"]) == 2
    # the object, dragged, takes its path with it
    _drag(pg, _page_xy(pg, 12, 44), _page_xy(pg, 22, 64))
    _near([_a(pg)["x"], _a(pg)["y"]], [20, 60], 1.2)
    assert _a(pg)["paths"][0]["pts"] == [[0, 0], [30, 0]]
    _near([round(v, 1) for v in pg.evaluate(
        """()=>{const l=document.querySelector('#deck-stage .annot-layer')
          .getBoundingClientRect();
          const r=document.querySelector('.mop-pt.mop-start')
            .getBoundingClientRect();
          return [(r.x+r.width/2-l.x)/l.width*100,
            (r.y+r.height/2-l.y)/l.height*100]}""")],
          [_a(pg)["x"] + 6, _a(pg)["y"] + 10], 0.8)


def test_a_path_is_drawn(open_deck):
    pg = open_deck(_deck(_sh()))
    _anim(pg)
    # dragged, from the object: a curve, as it was drawn
    _add(pg, "free")
    assert pg.evaluate("!document.getElementById('mopbar').hidden")
    a = _page_xy(pg, 16, 50)
    pg.mouse.move(*a)
    pg.mouse.down()
    for x, y in ((25, 40), (35, 30), (45, 34), (55, 50), (65, 66), (75, 62)):
        pg.mouse.move(*_page_xy(pg, x, y))
    pg.mouse.up()
    pg.wait_for_timeout(400)
    p = _a(pg)["paths"][0]
    assert p["k"] == "curve" and 4 <= len(p["pts"]) <= 8
    _near(p["pts"][0], [0, 0], 0.1)
    _near(p["pts"][-1], [59, 12], 0.8)
    assert pg.evaluate("document.getElementById('mopbar').hidden")
    _shot(pg, "mp_drawn")
    # corners, begun away from the object: it goes there first
    _add(pg, "free")
    for x, y in ((40, 20), (60, 20), (60, 80)):
        pg.mouse.click(*_page_xy(pg, x, y))
        pg.wait_for_timeout(350)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(400)
    ps = _a(pg)["paths"]
    assert len(ps) == 2 and ps[1]["k"] == "poly"
    assert ps[1]["at"] == 1
    assert len(ps[1]["pts"]) == 4 and ps[1]["pts"][0] == [0, 0]
    # ...from where the first path left it
    _near(ps[1]["pts"][1], [40 - 75, 20 - 62], 1)
    # Escape draws nothing, and leaves the object selected
    _add(pg, "free")
    pg.mouse.click(*_page_xy(pg, 40, 20))
    pg.wait_for_timeout(200)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert len(_a(pg)["paths"]) == 2
    assert pg.evaluate("document.querySelector('#deck-stage .an-item"
                       "[data-idx=\"0\"]').classList.contains('sel')")


def test_its_numbers_on_the_ribbon_and_in_the_panel(open_deck):
    pg = open_deck(_deck(
        _sh(x=60, anim={"type": "fade", "order": 0}), _sh(y=10),
        _sh(y=70, anim={"type": "fade", "order": 1})))
    _anim(pg, 1)
    hidden = ("document.getElementById('anim-mop-durcell').hidden")
    assert pg.evaluate(hidden)
    _add(pg, "line")
    assert not pg.evaluate(hidden)
    assert _a(pg, 1)["paths"][0]["at"] == 2
    _set(pg, "#anim-mop-dur", "3.5")
    _set(pg, "#anim-mop-rep", "0")
    pg.evaluate("document.getElementById('anim-mop-back').click()")
    pg.wait_for_timeout(300)
    p = _a(pg, 1)["paths"][0]
    assert (p["dur"], p["rep"], p["back"]) == (3.5, 0, 1)
    # when: with the click before, on its own again, by itself
    _set(pg, "#anim-mop-start", "with")
    assert _a(pg, 1)["paths"][0]["at"] == 1
    assert pg.evaluate("document.getElementById('anim-mop-start').value"
                       ) == "with"
    _set(pg, "#anim-mop-start", "click")
    assert _a(pg, 1)["paths"][0]["at"] == 2
    _set(pg, "#anim-mop-start", "after")
    assert _a(pg, 1)["paths"][0]["after"] == 1
    assert not pg.evaluate("document.getElementById('anim-mop-waitcell')"
                           ".hidden")
    _set(pg, "#anim-mop-wait", "0.4")
    assert _a(pg, 1)["paths"][0]["after"] == 0.4
    # once, from the start of the slide, is the default and is not kept
    _set(pg, "#anim-mop-rep", "1")
    pg.evaluate("document.getElementById('anim-mop-back').click()")
    pg.wait_for_timeout(250)
    _set(pg, "#anim-mop-dur", "2")
    assert _a(pg, 1)["paths"][0] == {
        "at": 2, "k": "line", "after": 0.4,
        "pts": _a(pg, 1)["paths"][0]["pts"]}
    # the panel has them all, with Delay, and the order has its row
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_timeout(400)
    rows = pg.evaluate("[...document.querySelectorAll('#animpane-body "
                       ".anim-step')].map(r=>[r.querySelector('.anim-num')"
                       ".textContent,(r.querySelector('.anim-tag')||{})"
                       ".textContent])")
    assert rows[-1] == ["3", "Path: line, after 0.4 s"], rows
    pg.evaluate("document.getElementById('animpane-tab-cfg').click()")
    pg.wait_for_timeout(300)
    words = pg.evaluate("document.getElementById('animpane-cfg').innerText")
    for w in ("Moves along a path", "Line, click 3.", "Duration",
              "Delay", "Repeat", "Back and forth", "Reverse",
              "Remove path", "Draw a path"):
        assert w.lower() in words.lower(), (w, words)
    was = _a(pg, 1)["paths"][0]["pts"]
    pg.evaluate("[...document.querySelectorAll('#animpane-cfg .anim-mini')]"
                ".find(b=>b.textContent==='Reverse').click()")
    pg.wait_for_timeout(300)
    now = _a(pg, 1)["paths"][0]["pts"]
    assert now == [[0, 0], [-was[1][0], -was[1][1]]]
    ease = ("[...document.querySelectorAll('#animpane-cfg .cfg-sel')].find("
            "e=>e.textContent.startsWith('Easing')).querySelector('select')")
    pg.evaluate(f"(()=>{{const s={ease};s.value='ease-out';s.dispatchEvent("
                "new Event('change',{bubbles:true}))})()")
    pg.wait_for_timeout(300)
    assert _a(pg, 1)["paths"][0]["ease"] == "ease-out"
    pg.evaluate("document.getElementById('anim-mop').click()")
    pg.wait_for_timeout(250)
    pg.evaluate("document.querySelector('#mop-menu .mop-out').click()")
    pg.wait_for_timeout(300)
    assert "paths" not in _a(pg, 1)
    assert [_a(pg, 0)["anim"]["order"], _a(pg, 2)["anim"]["order"]] == [0, 1]
    assert pg.evaluate(hidden)


def test_preview_plays_whatever_the_machine_asks(open_deck):
    pg = open_deck(_deck(_sh(paths=[_line(), _line(0, 30, 1)])))
    pg.emulate_media(reduced_motion="reduce")
    _anim(pg)
    pg.evaluate("document.getElementById('anim-preview').click()")
    over = "#story-playing"
    said = ("document.querySelector('.story-saying').textContent.trim()"
            ".startsWith('Click %d of 2')&&document.getAnimations().some("
            "a=>a.effect.target.closest('#story-playing')"
            "&&a.playState==='running')")
    pg.wait_for_function(said % 1)
    pg.evaluate(HOLD, 2000)
    _near(_at(pg, area=over), [36, 50], 1)     # half way along the first
    # the second goes from where that one ends
    pg.evaluate("document.getAnimations().forEach(a=>a.play())")
    pg.wait_for_function(said % 2)
    pg.evaluate(HOLD, 2000)
    _near(_at(pg, area=over), [56, 65], 1)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert pg.evaluate("!document.getElementById('story-playing')")
    _near(_at(pg), [16, 50])


def test_a_press_on_the_path_stops_the_run_it_is_shown_with(open_deck):
    pg = open_deck(_deck(_sh()))
    pg.emulate_media(reduced_motion="reduce")
    _anim(pg)
    _add(pg, "line")
    # a new one runs once, on the slide itself
    assert pg.evaluate("document.querySelectorAll('.mop-going').length") == 1
    pg.mouse.move(*_handle(pg, 0))
    pg.mouse.down()
    pg.mouse.up()
    pg.wait_for_timeout(200)
    assert pg.evaluate("document.querySelectorAll('.mop-going').length") == 0
    _near(_at(pg), [16, 50])


def test_several_go_together(open_deck):
    pg = open_deck(_deck(_sh(), _sh(x=24)))
    _click(pg, 0)
    _click(pg, 1, shift=True)
    _tab(pg, "animation")
    _add(pg, "line")
    a, b = _a(pg, 0)["paths"][0], _a(pg, 1)["paths"][0]
    assert a == b and a["at"] == 0
    assert _over(pg) == 1
    _drag(pg, _handle(pg, 1), _page_xy(pg, 50, 80))
    assert _a(pg, 0)["paths"][0]["pts"] == _a(pg, 1)["paths"][0]["pts"]
    _set(pg, "#anim-mop-dur", "5")
    assert _a(pg, 1)["paths"][0]["dur"] == 5
    assert pg.evaluate("document.getElementById('anim-preview').disabled"
                       ) is False


def test_a_line_joined_to_something_goes_where_that_goes(open_deck):
    pg = open_deck(_deck(_sh(), _sh(x=70), {
        "k": "arrow", "x1": 20, "y1": 50, "x2": 70, "y2": 50,
        "color": "#333333", "c1": {"i": 0}, "c2": {"i": 1}}))
    x, y = _page_xy(pg, 46, 50)
    pg.mouse.click(x, y)
    pg.wait_for_timeout(350)
    _tab(pg, "animation")
    assert pg.evaluate("document.getElementById('anim-mop').disabled")


# --------------------------------------------------------------------------
# the show


def test_the_show_moves_it_and_it_stays(open_deck):
    pg = open_deck([
        {"layout": "blank", "sid": "s0", "bg": "#ffffff", "annots": [
            _sh(paths=[_line(), _line(0, -30, 2)]),
            _sh(x=70, y=70, anim={"type": "fade", "order": 1}), PIC]},
        {"layout": "blank", "sid": "s1", "annots": [PIC]}])
    _present(pg)
    _near(_at(pg), [16, 50])
    _next(pg)
    pg.evaluate(HOLD, 1000)
    _near(_at(pg), [26, 50])
    pg.evaluate(HOLD, 3000)
    _near(_at(pg), [46, 50])
    # the next click leaves it going, from the very node it was on
    pg.evaluate("document.querySelector('#deck-stage .an-item[data-idx=\"0\"]"
                "').__mark=1")
    pg.evaluate("document.getAnimations().forEach(a=>a.play())")
    _next(pg)
    assert pg.evaluate("document.querySelector('#deck-stage .an-item"
                       "[data-idx=\"0\"]').__mark") == 1
    x = _at(pg)[0]
    assert 46 < x < 54
    pg.wait_for_timeout(1300)
    _near(_at(pg), [56, 50])             # it stays at the end
    _next(pg)
    pg.evaluate(HOLD, 2000)
    _near(_at(pg), [56, 35])
    pg.evaluate("document.getAnimations().forEach(a=>a.finish())")
    _near(_at(pg), [56, 20])
    # a step back is at once, as it was before the click
    _next(pg, "ArrowLeft")
    _near(_at(pg), [56, 50])
    _next(pg, "ArrowLeft")
    _next(pg, "ArrowLeft")
    _near(_at(pg), [16, 50])
    # the slide come back to is as it was left, with nothing moving
    for _ in range(4):
        _next(pg)
    pg.wait_for_timeout(500)
    assert pg.evaluate("SemApp.deckPres()&&document.querySelectorAll("
                       "'#deck-stage .an-item').length") == 1
    _next(pg, "ArrowLeft", 600)
    _near(_at(pg), [56, 20])
    assert pg.evaluate("document.getAnimations().filter(a=>a.effect"
                       ".getKeyframes().some(k=>k.translate)).length") == 0
    # and in the editor it is where it is put
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(700)
    pg.evaluate("SemApp.deckGo(0)")
    pg.wait_for_timeout(400)
    assert _a(pg)["x"] == 10


def test_the_window_made_smaller_while_it_moves(open_deck):
    pg = open_deck(_deck(_sh(paths=[_line()])))
    _present(pg)
    _next(pg)
    pg.wait_for_timeout(800)
    before = _at(pg)[0]
    assert before > 18
    pg.set_viewport_size({"width": 900, "height": 700})
    pg.wait_for_timeout(700)
    x = _at(pg)[0]
    assert before < x < 56               # it goes on from where it was
    pg.wait_for_timeout(3000)
    _near(_at(pg), [56, 50])


def test_there_and_back_and_until_the_slide_ends(open_deck):
    pg = open_deck(_deck(
        _sh(y=5, h=14, paths=[_line(back=1, dur=1)]),
        _sh(y=40, h=14, paths=[_line(at=0, rep=0, dur=1)]),
        _sh(y=75, h=14, paths=[_line(at=0, dl=3, rep=2, dur=1)])))
    _present(pg)
    _next(pg)
    pg.evaluate("document.getAnimations().forEach(a=>a.pause())")

    def hold(ms):
        pg.evaluate("ms=>document.getAnimations().forEach(a=>{"
                    "a.currentTime=ms})", ms)
        return [_at(pg, i)[0] for i in range(3)]
    assert hold(500) == [36, 36, 16]
    assert hold(1500)[0] == 36 and hold(1900)[0] == 20
    assert hold(2500)[0] == 16           # back where it was
    assert hold(2900)[2] == 16           # waiting
    assert hold(3500)[2] == 36
    assert hold(4500)[2] == 36
    assert hold(6000)[2] == 56
    assert hold(90500)[1] == 36          # still going


def test_it_starts_by_itself_and_what_is_after_it_waits(open_deck):
    pg = open_deck(_deck(
        _sh(paths=[_line(dur=0.8)]),
        _sh(x=70, y=5, anim={"type": "appear", "order": 1, "after": 0.3}),
        _sh(x=70, y=70, paths=[_line(-40, at=2, dur=0.5, after=0.3)])))
    _present(pg)
    _next(pg, wait=500)
    seen = ("getComputedStyle(document.querySelector('#deck-stage .an-item"
            "[data-idx=\"1\"]')).opacity")
    assert pg.evaluate(seen) == "0"      # the path is still going
    pg.wait_for_timeout(1000)
    assert pg.evaluate(seen) == "1"
    pg.wait_for_timeout(1200)
    _near(_at(pg, 2), [36, 80])


def test_reduced_motion_is_at_the_end_at_once(open_deck):
    pg = open_deck(_deck(_sh(paths=[_line()])))
    pg.emulate_media(reduced_motion="reduce")
    _present(pg)
    _next(pg)
    _near(_at(pg), [56, 50])
    assert pg.evaluate("document.getAnimations().filter(a=>a.effect"
                       ".getKeyframes().some(k=>k.translate)).length") == 0


def test_a_wobble_and_an_entrance_go_with_it(open_deck):
    pg = open_deck(_deck(
        _sh(motion="sway", paths=[_line()]),
        _sh(y=70, anim={"type": "slide", "order": 0, "dur": 4},
            paths=[_line(at=0)])))
    _present(pg)
    _next(pg)
    pg.evaluate("document.getAnimations().forEach(a=>{a.pause();"
                "a.currentTime=2000})")
    # its sway is ten pixels of a page a thousand wide, added to the path
    assert abs(_at(pg)[0] - 36) < 1.6 and _at(pg)[0] != 36
    # it flies in from past the slide's edge as it goes along its path, and
    # halfway through both it has a little of the way in left
    assert 29 < _at(pg, 1)[0] < 35


def test_an_arrow_tied_to_it_goes_with_it(open_deck):
    pg = open_deck(_deck(
        _sh(paths=[_line(20, 20)]), _sh(x=70, y=5),
        {"k": "arrow", "x1": 22, "y1": 50, "x2": 70, "y2": 15,
         "color": "#333333", "c1": {"i": 0}, "c2": {"i": 1}},
        {"k": "text", "x": 40, "y": 88, "w": 20, "text": "Words",
         "paths": [_line(0, -20)]},
        {"k": "arrow", "x1": 10, "y1": 92, "x2": 40, "y2": 92,
         "color": "#333333", "c2": {"i": 3}}))
    _present(pg)

    def ends(i):
        return pg.evaluate(
            """i=>{const l=document.querySelector('#deck-stage .annot-layer')
              .getBoundingClientRect();
              const p=document.querySelector('#deck-stage .an-arrow-line'
                +'[data-idx="'+i+'"]');
              const n=p.getTotalLength(),m=p.getScreenCTM();
              return [0,n].map(t=>{const q=p.getPointAtLength(t)
                .matrixTransform(m);
                return [(q.x-l.x)/l.width*100,(q.y-l.y)/l.height*100]})}""", i)
    was = ends(2)
    _next(pg, wait=2000)
    now = ends(2)
    assert now[0][0] - was[0][0] > 4, (was, now)
    assert now[0][1] - was[0][1] > 4
    _near(now[1], was[1], 2.5)
    x, y = _at(pg)
    assert x - 7 < now[0][0] < x + 7 and y - 11 < now[0][1] < y + 11
    pg.wait_for_timeout(2600)
    end = ends(2)
    _near(_at(pg), [36, 70])
    assert 29 < end[0][0] < 43 and 59 < end[0][1] < 81
    assert ends(4)[1][1] < 80            # and one tied to words
    # a figure that settles later redraws the arrows where it is
    pg.evaluate("window.dispatchEvent(new Event('resize'))")
    pg.wait_for_timeout(400)
    _near(ends(2)[0], end[0], 0.8)


# --------------------------------------------------------------------------
# everywhere else it plays


def test_the_presenter_window_moves_it_too(open_deck):
    pg = open_deck(_deck(_sh(paths=[_line()])))
    pg.click("#rbn-tab-present")
    pg.wait_for_timeout(300)
    with pg.context.expect_page() as pi:
        pg.click("#pr-presenter")
    w = pi.value
    w.wait_for_timeout(800)
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(900)
    w.wait_for_timeout(400)
    _near([round(v, 1) for v in w.evaluate(AT, [0, "#jvp-next"])], [56, 50])
    _next(pg, wait=700)
    n = w.evaluate("document.getAnimations().filter(a=>a.effect"
                   ".getKeyframes().some(k=>k.translate)).length")
    assert n == 1
    w.evaluate(HOLD, 2000)
    _near([round(v, 1) for v in w.evaluate(AT, [0, "#jvp-now"])], [36, 50])


def test_the_story_has_each_click_and_plays_it(open_deck):
    pg = open_deck(_deck(_sh(paths=[_line(dur=1.5)]), _sh(x=70, y=70,
                         anim={"type": "fade", "order": 1})))
    pg.emulate_media(reduced_motion="reduce")
    _tab(pg, "animation")
    pg.evaluate("document.getElementById('anim-story').click()")
    pg.wait_for_timeout(1200)
    caps = pg.evaluate("[...document.querySelectorAll('#story-strip "
                       ".story-stop')].map(e=>e.innerText)")
    assert any("moves" in c for c in caps), caps
    # its picture has the object at the end of its path
    xs = pg.evaluate(
        """()=>[...document.querySelectorAll('#story-strip .story-stop')]
          .map(c=>{const l=c.querySelector('.annot-layer');
            if(!l) return null;const r=l.getBoundingClientRect();
            const e=c.querySelector('.an-item[data-idx="0"]')
              .getBoundingClientRect();
            return Math.round((e.x+e.width/2-r.x)/r.width*100)})""")
    assert xs[-2:] == [56, 56] and 16 in xs, xs
    # picked, the slide is edited with it there
    pg.evaluate("document.querySelector('#story-strip .story-stop"
                "[data-stop=\"1\"]').click()")
    pg.wait_for_timeout(700)
    _near(_at(pg), [56, 50])
    a = _page_xy(pg, 54, 46)
    _drag(pg, a, (a[0], a[1] + 60))
    assert _a(pg)["x"] == pytest.approx(10, abs=0.6) and _a(pg)["y"] > 46
    _undo(pg)
    pg.evaluate("document.querySelector('#story-strip .story-stop"
                "[data-stop=\"0\"]').click()")
    pg.wait_for_timeout(600)
    _near(_at(pg), [16, 50])
    # Play is a press that plays
    pg.evaluate("document.getElementById('story-play').click()")
    pg.wait_for_timeout(1900)
    xs = pg.evaluate("document.querySelectorAll('#story-playing .an-item')"
                     ".length")
    assert xs
    x = pg.evaluate(AT, [0, "#story-playing"])[0]
    assert 17 < x < 55, x


def test_the_standalone_page_plays_it(open_deck, tmp_path):
    pg = open_deck(_deck(
        _sh(paths=[_line()]),
        _sh(x=70, y=70, anim={"type": "fade", "order": 1}),
        {"k": "arrow", "x1": 10, "y1": 90, "x2": 30, "y2": 90,
         "color": "#333333", "paths": [_line(0, -60, 1)]}))
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    f = tmp_path / "talk.html"
    dl.value.save_as(str(f))
    p2 = pg.context.new_page()
    p2.goto(f.as_uri())
    p2.wait_for_timeout(800)
    # read and printed, it is where it was put
    _near([round(v, 1) for v in p2.evaluate(AT, [0, "#print-root>"
          ".print-page"])], [16, 50])
    p2.evaluate("document.getElementById('jv-present').click()")
    p2.wait_for_timeout(500)
    show = "#jv-show"
    _near([round(v, 1) for v in p2.evaluate(AT, [0, show])], [16, 50])
    p2.keyboard.press("ArrowRight")
    p2.wait_for_timeout(120)
    p2.evaluate(HOLD, 1000)
    _near([round(v, 1) for v in p2.evaluate(AT, [0, show])], [26, 50])
    p2.evaluate("document.getAnimations().forEach(a=>{if(a.playState"
                "==='paused') a.play()})")
    # the next click comes while it goes: it goes on, and so does the arrow
    p2.keyboard.press("ArrowRight")
    p2.wait_for_timeout(150)
    x = p2.evaluate(AT, [0, show])[0]
    assert 16 < x < 40, x
    y = p2.evaluate(AT, [2, show])[1]
    assert 75 < y < 90.1, y
    p2.wait_for_timeout(4600)
    _near([round(v, 1) for v in p2.evaluate(AT, [0, show])], [56, 50])
    _near([round(v, 1) for v in p2.evaluate(AT, [2, show])], [20, 30], 1)
    # a step back plays nothing
    p2.keyboard.press("ArrowLeft")
    p2.keyboard.press("ArrowLeft")
    p2.wait_for_timeout(200)
    _near([round(v, 1) for v in p2.evaluate(AT, [0, show])], [16, 50])
    p2.close()


def test_the_scrolling_page_plays_it(open_deck):
    pg = open_deck(_deck(_sh(paths=[_line(dur=2)])))
    pg.evaluate("document.getElementById('pr-scroll').click()")
    pg.wait_for_selector(".deck-scroll-body .print-page")
    pg.wait_for_timeout(1300)
    x = pg.evaluate(AT, [0, ".deck-scroll-body .print-page"])[0]
    assert 17 < x < 56, x
    pg.wait_for_timeout(2600)
    x = pg.evaluate(AT, [0, ".deck-scroll-body .print-page"])[0]
    assert abs(x - 56) < 0.6, x


# --------------------------------------------------------------------------
# what else is done with it


def test_copies_clones_and_remove_all(open_deck):
    pg = open_deck([
        {"layout": "blank", "sid": "s0", "bg": "#ffffff", "annots": [
            _sh(paths=[_line()]), PIC]},
        {"layout": "blank", "sid": "s1", "annots": [
            _sh(anim={"type": "fade", "order": 0}), PIC]}])
    _click(pg, 0)
    pg.keyboard.press("Control+c")
    pg.wait_for_timeout(250)
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(500)
    assert pg.evaluate("SemApp.deckPres().slides[0].annots.length") == 3
    assert _a(pg, 2)["paths"][0]["pts"] == _a(pg)["paths"][0]["pts"]
    _undo(pg)
    _tab(pg, "animation")
    pg.evaluate("document.getElementById('anim-clear').click()")
    pg.wait_for_timeout(400)
    assert "paths" not in _a(pg)
    assert pg.evaluate("document.getElementById('deck-toast').textContent"
                       ) == "Animations cleared"
    _undo(pg)
    assert len(_a(pg)["paths"]) == 1
    # an effect given after it: the path stays after its object arrives
    _anim(pg)
    pg.evaluate("document.querySelector('#anim-strip [data-effect=fade]')"
                ".click()")
    pg.wait_for_timeout(400)
    a = _a(pg)
    assert a["paths"][0]["at"] > a["anim"]["order"], a


@pytest.mark.parametrize("w", [1300, 1200, 1100])
def test_the_ribbon_is_one_row(open_deck, w):
    pg = open_deck(_deck(
        _sh(anim={"type": "fade", "order": 0}, paths=[
            _line(after=1, at=1)]),
        {"k": "text", "x": 40, "y": 10, "w": 30, "text": "Some words",
         "anim": {"type": "fade", "order": 2}, "paths": [_line(at=3)]}))
    pg.set_viewport_size({"width": w, "height": 800})
    pg.wait_for_timeout(700)
    for i in (0, 1):
        _anim(pg, i)
        pg.wait_for_timeout(500)
        got = pg.evaluate(
            """()=>{const b=document.getElementById('edit-tools');
              const r=b.getBoundingClientRect();
              const gs=[...b.querySelectorAll('.rbn-grp')].filter(g=>
                g.offsetWidth&&getComputedStyle(g).display!=='none');
              const tops=gs.map(g=>Math.round(g.getBoundingClientRect().top));
              return [r.height,Math.max(...gs.map(g=>g.getBoundingClientRect()
                .right))<=innerWidth+1,new Set(tops).size,
                !!document.querySelector('#anim-mop-group').offsetWidth]}""")
        assert got[1] and got[2] == 1 and got[3], (w, i, got)
        _shot(pg, f"mp_ribbon_{w}_{i}")
        _blank(pg)


def test_a_pdf_page_for_each_click_has_it_where_it_is(open_deck):
    pg = open_deck(_deck(
        _sh(paths=[_line()]),
        _sh(x=70, y=70, anim={"type": "fade", "order": 1}),
        _sh(x=40, y=5, paths=[_line(0, 60, 2)])))
    got = pg.evaluate(
        """()=>{const r=SemDeckStepsRoot();
          const out=[...r.querySelectorAll(':scope>.print-page')].map(p=>
            [0,2].map(i=>{const e=p.querySelector('.an-item[data-idx="'+i
              +'"]');return [e.style.marginLeft,e.style.marginTop]}));
          r.remove();return out;}""")
    # shares of the page's width, so 60 down is a little over a third of it
    down = got[3][1][1]
    assert abs(float(down.rstrip("%")) - 33.8) < 0.1, down
    assert got == [[["", ""], ["", ""]], [["40%", ""], ["", ""]],
                   [["40%", ""], ["", ""]], [["40%", ""], ["", down]]], got


def test_the_pptx_has_it_and_it_comes_back(open_deck):
    pg = open_deck(_deck(
        _sh(anim={"type": "fade", "order": 0}, paths=[
            _line(30, 10, 1, back=1), {
                "at": 2, "k": "arc", "pts": [[0, 0], [10, -20], [20, 0]],
                "ease": "ease-in", "rep": 2, "dur": 1.5}]),
        {"k": "arrow", "x1": 60, "y1": 80, "x2": 80, "y2": 80,
         "color": "#333333", "paths": [_line(0, -40, 1)]},
        {"k": "text", "x": 40, "y": 5, "w": 30, "text": "Some words",
         "paths": [_line(-30, 0, 3, after=0.5)]}))
    data = _bytes(pg)
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        (Path(os.environ["JUNOVIEW_SHOT_DIR"]) / "paths.pptx"
         ).write_bytes(data)
    assert not read_pptx(data, "x.pptx")["lost"]
    # opened, as anybody's .pptx is
    pg.evaluate("""async b=>{const s=atob(b),u=new Uint8Array(s.length);
      for(let i=0;i<s.length;i++) u[i]=s.charCodeAt(i);
      SemDeckImportPptx(new File([u],'moved.pptx'));}""",
                base64.b64encode(data).decode())
    pg.wait_for_timeout(1500)
    if pg.evaluate("!document.getElementById('ask-dlg').hidden"):
        pg.evaluate("document.getElementById('ask-ok').click()")
    pg.wait_for_function("SemApp.deckPres().name!=='talk'", timeout=15000)
    pg.wait_for_timeout(800)
    annots = pg.evaluate("SemApp.deckPres().slides[0].annots")
    by = {a["k"]: a for a in annots if a.get("paths")}
    assert set(by) == {"rect", "arrow", "text"}, annots
    r = by["rect"]
    assert r["anim"]["order"] == 0
    assert r["paths"] == [
        {"at": 1, "k": "line", "pts": [[0, 0], [30, 10]], "dur": 4,
         "ease": "linear", "back": 1},
        {"at": 2, "k": "arc", "pts": [[0, 0], [10, -20], [20, 0]],
         "ease": "ease-in", "rep": 2, "dur": 1.5}]
    assert by["arrow"]["paths"] == [
        {"at": 1, "k": "line", "pts": [[0, 0], [0, -40]], "dur": 4,
         "ease": "linear"}]
    assert by["text"]["paths"] == [
        {"at": 3, "k": "line", "pts": [[0, 0], [-30, 0]], "dur": 4,
         "ease": "linear", "after": 0.5}]


def test_where_one_path_ends_and_the_next_starts_is_one_place(open_deck):
    pg = open_deck(_deck(_sh(paths=[_line(30), _line(0, 30, 1)])))
    _anim(pg)
    pg.evaluate("document.getElementById('anim-mop').click()")
    pg.wait_for_timeout(250)
    pg.evaluate("document.querySelectorAll('#mop-menu .mop-one')[1].click()")
    pg.wait_for_timeout(300)
    _drag(pg, _handle(pg, 0), _page_xy(pg, 60, 40))
    a = _a(pg)
    _near(a["paths"][0]["pts"][1], [44, -10], 0.6)
    _near(a["paths"][1]["pts"][1], [-14, 40], 0.6)
    assert a["paths"][1]["pts"][0] == [0, 0]
    assert [a["x"], a["y"]] == [10, 40]
    # one a file says starts off its object is dragged as it is
    pg.evaluate("()=>{const a=SemApp.deckPres().slides[0].annots[0];"
                "a.paths=[{at:0,k:'line',pts:[[10,10],[30,10]]}];"
                "SemApp.deckGo(0);}")
    pg.wait_for_timeout(300)
    _blank(pg)
    _click(pg, 0)
    _drag(pg, _handle(pg, 0), _page_xy(pg, 31, 70))
    a = _a(pg)
    _near(a["paths"][0]["pts"][0], [15, 20], 0.6)
    assert [a["x"], a["y"]] == [10, 40]
