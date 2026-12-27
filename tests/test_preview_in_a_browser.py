# ruff: noqa: F811
"""Animation > Preview, in a browser.

Driven: with something selected, the clicks on which it (or a mark on it)
does something and no others, over the slide, with the click named under it;
with nothing selected, every click; what only moves all the time, on the
slide itself; Esc, a press on the slide and the button to stop it; greyed,
with the reason, on a slide where nothing is animated; nothing stored; and in
the Moves gallery, a mark going along with the object whose move is tried.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import re

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _click,
    open_deck,
)

PIC = {"k": "image", "x": 92, "y": 90, "w": 6, "h": 8, "src": SQUARE}


def _t(oid, y, text, **k):
    return {"k": "text", "oid": oid, "x": 6, "y": y, "w": 50, "size": 4,
            "bg": 0, "text": text, **k}


def _circle(on, order, words):
    return {"k": "draw", "x": 0, "y": 0, "w": 1, "h": 1,
            "pts": [[0, 0], [1, 1]], "sw": 4, "color": "#c02020",
            "mk": {"f": "circle", "on": on, "n": 3, "w": words[2],
                   "t": [words[0], words[1]]},
            "anim": {"type": "draw", "order": order, "dur": 0.4}}


#: the title comes on click 1, is circled on 3 and leaves on 5; the line
#: under it comes on 2 and is zoomed in on by 4; the last one just swings
FULL = [{"layout": "blank", "sid": "s0", "bg": "#ffffff", "annots": [
    _t("a", 8, "Revenue grew", anim={"type": "fade", "order": 0, "dur": 0.3},
       out=4),
    _t("b", 30, "Costs fell", anim={"type": "fade", "order": 1, "dur": 0.3},
       focus={"at": 3, "fx": "zoom", "dur": 0.3}),
    _circle("a", 2, [8, 12, "grew"]),
    _t("c", 60, "Nothing happens to this"),
    _t("d", 75, "This swings", motion="wobble"), PIC]}]

SAY = """(()=>{const y=document.querySelector('.story-saying'),
  b=document.getElementById('anim-preview');
  return [!!document.getElementById('story-playing'),b.textContent.trim(),
    y?y.textContent.trim():'',b.disabled]})()"""


def _go(pg, sel=None):
    """The Animation tab, with one object selected or none."""
    if sel is not None:
        _click(pg, sel)
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=animation]')"
                ".click()")
    pg.wait_for_timeout(300)
    if sel is None:
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)


def _play(pg, cap=30_000):
    """Press Preview and read the clicks it names until it is over."""
    pg.evaluate("document.getElementById('anim-preview').click()")
    seen: list[str] = []
    for _ in range(cap // 100):
        on, btn, say, _off = pg.evaluate(SAY)
        if not on:
            break
        assert btn == "Stop"
        if say and (not seen or seen[-1] != say):
            seen.append(say)
        pg.wait_for_timeout(100)
    else:
        raise AssertionError(f"still playing: {seen}")
    out = []
    for s in seen:
        m = re.match(r"Click (\d+) of (\d+)\. Press the slide, or Esc, to "
                     r"stop\.$", s)
        assert m, s
        if not out or out[-1] != int(m[1]):
            out.append(int(m[1]))
    return out


def _kept(pg):
    return pg.evaluate("JSON.stringify(SemApp.deckPres().slides)")


def test_what_is_selected_has_its_own_clicks_played(open_deck):
    pg = open_deck(FULL)
    _go(pg, 0)
    was = _kept(pg)
    # it comes, is circled (the mark is on it) and leaves
    assert _play(pg) == [1, 3, 5]
    assert pg.evaluate(SAY) == [False, "Preview", "", False]
    assert _kept(pg) == was                       # nothing is stored
    # still selected, and as it was on the slide
    assert pg.evaluate("document.querySelectorAll('#deck-stage "
                       ".an-item.sel').length") == 1
    assert pg.evaluate("document.querySelectorAll('.story-play,"
                       ".story-saying').length") == 0


def test_a_zoom_in_and_out_again_are_both_its_clicks(open_deck):
    pg = open_deck(FULL)
    _go(pg, 1)
    assert _play(pg) == [2, 4, 5]


def test_nothing_selected_plays_the_whole_slide(open_deck):
    pg = open_deck(FULL)
    _go(pg)
    assert _play(pg) == [1, 2, 3, 4, 5]
    # nor does something with no animation of its own stand in the way
    _go(pg, 3)
    assert _play(pg) == [1, 2, 3, 4, 5]


def test_esc_a_press_and_the_button_stop_it(open_deck):
    pg = open_deck(FULL)
    _go(pg)
    press = "document.getElementById('anim-preview').click()"
    for stop in (lambda: pg.keyboard.press("Escape"),
                 lambda: pg.mouse.click(*pg.evaluate(
                     "(()=>{const r=document.getElementById('story-playing')"
                     ".getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height*0.9]})()")),
                 lambda: pg.evaluate(press)):
        pg.evaluate(press)
        pg.wait_for_selector("#story-playing")
        pg.wait_for_timeout(700)
        stop()
        pg.wait_for_timeout(200)
        assert pg.evaluate(SAY)[:2] == [False, "Preview"]
    # (and the editor is still there: Esc went to the preview)
    assert pg.evaluate("!!document.querySelector('.deck.editing')")


def test_what_only_moves_all_the_time_moves_for_a_moment(open_deck):
    moving = ("(i=>getComputedStyle(document.querySelector('#deck-stage "
              ".an-item[data-idx=\"'+i+'\"]')).animationName!=='none')")
    pg = open_deck(FULL)
    _go(pg, 4)
    pg.evaluate("document.getElementById('anim-preview').click()")
    pg.wait_for_timeout(200)
    assert pg.evaluate(SAY)[0] is False           # on the slide itself
    assert pg.evaluate(moving, 4)
    # on a slide where that is all there is, with nothing selected too
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        _t("c", 60, "Still"), _t("d", 75, "Swings", motion="wobble"), PIC]}])
    _go(pg)
    pg.emulate_media(reduced_motion="reduce")
    pg.wait_for_timeout(100)
    assert pg.evaluate(SAY)[3] is False and not pg.evaluate(moving, 1)
    pg.evaluate("document.getElementById('anim-preview').click()")
    pg.wait_for_timeout(200)
    assert pg.evaluate(moving, 1) and not pg.evaluate(moving, 0)
    pg.wait_for_timeout(2600)
    assert not pg.evaluate(moving, 1)


def test_with_nothing_animated_it_is_greyed_and_says_why(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        _t("a", 8, "Just words"), PIC]}])
    _go(pg)
    assert pg.evaluate(SAY)[3] is True
    tip = ("(b=>b.title||b.getAttribute('data-tip')||'')"
           "(document.getElementById('anim-preview'))")
    assert pg.evaluate(tip) == "Nothing on this slide has an animation yet"
    # an effect, and it can be pressed
    _go(pg, 0)
    pg.evaluate("document.querySelector('#anim-strip [data-effect=rise]')"
                ".click()")
    pg.wait_for_timeout(400)
    assert pg.evaluate(SAY)[3] is False


def test_a_mark_goes_along_with_a_move_that_is_tried(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "bg": "#ffffff",
                     "annots": [
                         _t("a", 40, "Revenue grew in every region"),
                         _circle("a", 0, [8, 12, "grew"]), PIC]}])
    at = """(()=>{const r=document.querySelector('#deck-stage .an-mark')
      .getBoundingClientRect(),w=document.querySelector(
        '#deck-stage .an-item[data-idx="0"]').getBoundingClientRect();
      return [r.x,r.y,w.x,w.y].map(Math.round)})()"""
    _go(pg, 0)
    pg.evaluate("document.getElementById('anim-code').click()")
    pg.wait_for_selector("#cdmpane .mv-tile")
    pg.wait_for_timeout(500)              # the pane takes room of the slide's
    was = pg.evaluate(at)
    pg.evaluate("document.querySelector('#cdmpane .mv-tile[data-eg=\"jump\"]')"
                ".click()")
    pg.wait_for_function("document.querySelectorAll('.mop-going').length>1")
    # stopped part of the way: both have left the ground, by as much
    far = 0
    for ms in (150, 300, 450, 600, 750):
        pg.evaluate("""ms=>document.getAnimations().forEach(a=>{
          if(a.effect.target.classList.contains('mop-going')){
            a.pause();a.currentTime=ms;}})""", ms)
        now = pg.evaluate(at)
        up, with_it = was[3] - now[3], was[1] - now[1]
        assert abs(up - with_it) <= 3, (ms, was, now)
        far = max(far, up)
    assert far > 20, far
    # ...and at the end it is all as it was
    pg.wait_for_function("!document.querySelector('.mop-going')")
    pg.wait_for_timeout(200)
    assert all(abs(a - b) <= 1 for a, b in zip(was, pg.evaluate(at), strict=True))
