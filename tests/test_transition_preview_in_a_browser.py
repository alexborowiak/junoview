# ruff: noqa: F811
"""A slide's transition, previewed in the editor, in a browser.

Picking a kind or a direction plays the transition once over the slide, and
Present > Preview, beside Slide transition, plays it again: the previous
slide as its last click leaves it, into this one as it arrives. Driven part
of the way through each kind, with reduced motion requested; Move; the
first slide; and what stops it.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import os
from pathlib import Path

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)
from test_transition_directions_in_a_browser import FREEZE, SEEN, WHICH

PIC = {"k": "image", "x": 75, "y": 10, "w": 10, "h": 17, "src": SQUARE}


def _deck(kind="fade", **k):
    return [
        {"layout": "blank", "sid": "s0", "bg": "#402030", "annots": [
            PIC, {"k": "text", "x": 8, "y": 8, "w": 60, "text": "Before",
                  "oid": "words"},
            {"k": "text", "x": 8, "y": 60, "w": 60, "text": "Its last click",
             "anim": {"type": "fade", "order": 0}}]},
        {"layout": "blank", "sid": "s1", "trans": kind, "tdur": 4,
         "bg": "#fdf6e3", "annots": [
             {"k": "text", "x": 38, "y": 58, "w": 60, "text": "After",
              "oid": "words"},
             {"k": "text", "x": 8, "y": 80, "w": 60, "text": "Not yet",
              "anim": {"type": "fade", "order": 0}}], **k}]


def _shot(pg, name):
    d = os.environ.get("JUNOVIEW_SHOT_DIR")
    if d:
        pg.screenshot(path=str(Path(d) / (name + ".png")))


def _on(pg):
    return pg.evaluate("!!document.getElementById('trans-pv')")


def _preview(pg):
    pg.evaluate("document.getElementById('trans-preview').click()")
    pg.wait_for_timeout(150)


def test_each_kind_is_seen_as_the_show_has_it(open_deck):
    pg = open_deck(_deck())
    pg.emulate_media(reduced_motion="reduce")
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    for k, want in SEEN.items():
        pg.evaluate("k=>{SemApp.deckPres().slides[1].trans=k;}", k)
        _preview(pg)
        assert _on(pg), k
        pg.evaluate(FREEZE)
        # its pictures take no press, so what is on top is asked of the
        # pictures themselves
        pg.evaluate("document.querySelector('.trans-pv').classList.remove("
                    "'trans-pv')")
        got = pg.evaluate(WHICH, ["#trans-pv>div:last-child", "#trans-pv"])
        assert got == want, (k, got)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(120)
        assert not _on(pg), k


def test_both_slides_are_as_they_are_then(open_deck):
    pg = open_deck(_deck("push"))
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    _preview(pg)
    pg.evaluate(FREEZE)
    _shot(pg, "tp_push")
    got = pg.evaluate(
        """()=>{const p=document.getElementById('trans-pv');
          const seen=e=>[...e.querySelectorAll('.an-item')].filter(n=>
            !n.classList.contains('an-prebuild')).map(n=>
            n.textContent.trim()).filter(Boolean);
          const w=p.children[1],n=p.children[0];
          const bg=e=>getComputedStyle(e.querySelector('.slide'))
            .backgroundColor;
          const r=p.getBoundingClientRect(),
            s=document.querySelector('#deck-stage>.slide')
              .getBoundingClientRect();
          return [seen(w),seen(n),bg(w),bg(n),
            Math.abs(r.x-s.x)<1&&Math.abs(r.width-s.width)<1]}""")
    assert got == [["Before", "Its last click"], ["After"],
                   "rgb(64, 32, 48)", "rgb(253, 246, 227)", True], got
    # nothing of it in the deck, nor a step of undo
    assert pg.evaluate("SemApp.deckPres().slides.length") == 2
    pg.mouse.click(*pg.evaluate(
        "(()=>{const r=document.getElementById('trans-pv')"
        ".getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()"))
    pg.wait_for_timeout(150)
    assert not _on(pg)
    assert pg.evaluate("document.querySelectorAll('#deck-stage .an-item')"
                       ".length") >= 2


def test_picking_a_kind_or_a_direction_plays_it(open_deck):
    pg = open_deck(_deck("", tdur=0.6))
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('rbn-tab-present').click()")
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.getElementById('trans-preview').disabled")
    pg.evaluate("document.getElementById('trans-wipe').click()")
    pg.wait_for_timeout(120)
    assert _on(pg)
    assert not pg.evaluate("document.getElementById('trans-preview')"
                           ".disabled")
    pg.wait_for_timeout(1500)
    assert not _on(pg)                    # it ends by itself
    pg.evaluate("document.getElementById('trans-dir').click()")
    pg.wait_for_timeout(250)
    pg.evaluate("document.querySelector('#trans-dir-menu [data-dir=t]')"
                ".click()")
    pg.wait_for_timeout(120)
    assert _on(pg)
    assert pg.evaluate("SemApp.deckPres().slides[1].trans") == "wipe:t"
    # another slide ends it
    pg.evaluate("SemApp.deckGo(0)")
    pg.wait_for_timeout(200)
    assert not _on(pg)
    # a cut is nothing to see
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('trans-cut').click()")
    pg.wait_for_timeout(150)
    assert not _on(pg)


def test_move_takes_what_is_on_both_from_where_it_was(open_deck):
    pg = open_deck(_deck("move"))
    pg.emulate_media(reduced_motion="reduce")
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    _preview(pg)

    def at(ms):
        pg.evaluate("ms=>document.getAnimations().forEach(a=>{if(a.effect"
                    ".getTiming().duration===4000){a.pause();"
                    "a.currentTime=ms}})", ms)
        return pg.evaluate(
            """()=>{const p=document.getElementById('trans-pv');
              const e=[...p.querySelectorAll('.an-item')].find(n=>
                n.textContent.trim()==='After');
              const r=e.getBoundingClientRect(),a=p.getBoundingClientRect();
              return [(r.x-a.x)/a.width*100,(r.y-a.y)/a.height*100]}""")
    x, y = at(0)
    assert abs(x - 8) < 0.8 and abs(y - 8) < 0.8, (x, y)
    x, y = at(3999)
    assert abs(x - 38) < 0.8 and abs(y - 58) < 0.8, (x, y)


def test_the_first_slide_comes_out_of_black(open_deck):
    pg = open_deck(_deck())
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(300)
    pg.evaluate("SemApp.deckPres().slides[0].trans='fade'")
    pg.evaluate("SemApp.deckGo(0)")
    pg.wait_for_timeout(300)
    _preview(pg)
    assert _on(pg)
    assert pg.evaluate("document.querySelectorAll('#trans-pv .slide')"
                       ".length") == 1
    pg.wait_for_timeout(1500)
    assert not _on(pg)


def test_the_present_tab_is_one_row_with_it(open_deck):
    pg = open_deck(_deck("push"))
    for w in (1300, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 800})
        pg.wait_for_timeout(600)
        pg.evaluate("SemApp.deckGo(1)")
        pg.evaluate("document.getElementById('rbn-tab-present').click()")
        pg.wait_for_timeout(600)
        got = pg.evaluate(
            """()=>{const b=document.getElementById('edit-tools');
              const gs=[...b.querySelectorAll('.rbn-grp')].filter(g=>
                g.offsetWidth);
              const r=gs.map(g=>g.getBoundingClientRect());
              return [Math.max(...r.map(q=>q.right))<=innerWidth+1,
                new Set(r.map(q=>Math.round(q.top))).size,
                !!document.querySelector('.rbn-transpv').offsetWidth]}""")
        assert got == [True, 1, True], (w, got)
        _shot(pg, f"tp_present_{w}")
