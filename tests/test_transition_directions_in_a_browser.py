# ruff: noqa: F811
"""Transitions with directions, in a browser.

Driven:

* Present > Slide transition: the ten kinds, and Direction for the kinds that
  have one (its icon shows the current direction), a step Ctrl+Z takes back;
* the same from a slide's and a section's right-click menu, the animation
  rule's dialog and Settings;
* the show, frozen part of the way through each transition: which of the two
  slides is on screen at nine points; the old slide keeps its own background
  and lighting; a second press ends the first; nothing is left behind, and
  nothing plays with reduced motion;
* the exported page behaves the same, and Move takes an object from where it
  was;
* the ribbon's line at 1300, 1200 and 1100 pixels.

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

COLS = ["#fdf6e3", "#402030"]
RGB = ["rgb(253, 246, 227)", "rgb(64, 32, 48)"]

#: which slide is seen at three places across and three down, when a
#: transition's edge has come two fifths of the way: o the old, n the new
SEEN = {
    "push": "oon oon oon", "push:l": "noo noo noo",
    "push:t": "nnn ooo ooo", "push:b": "ooo ooo nnn",
    "wipe": "noo noo noo", "wipe:r": "oon oon oon",
    "wipe:t": "nnn ooo ooo", "wipe:lt": "nno noo ooo",
    "wipe:rb": "ooo oon onn", "wipe:rt": "onn oon ooo",
    "cover": "oon oon oon", "cover:t": "nnn ooo ooo",
    "cover:lt": "noo ooo ooo", "cover:rb": "ooo ooo oon",
    "uncover": "oon oon oon", "uncover:b": "ooo ooo nnn",
    "uncover:lt": "nnn noo noo", "split": "ono ono ono",
    "split:vi": "non non non", "split:ho": "ooo nnn ooo",
    "split:hi": "nnn ooo nnn",
}


def _deck(kinds, secs=4):
    out = [{"layout": "blank", "sid": "s0", "bg": COLS[1], "annots": [
        {"k": "image", "x": 75, "y": 10, "w": 10, "h": 17, "src": SQUARE},
        {"k": "text", "x": 8, "y": 8, "w": 60, "text": "Start"}]}]
    for i, k in enumerate(kinds):
        out.append({"layout": "blank", "sid": f"s{i + 1}", "trans": k,
                    **({"tdur": secs} if secs else {}),
                    "bg": COLS[i % 2], "annots": [
                        {"k": "text", "x": 8, "y": 8, "w": 60,
                         "text": f"Slide {i + 1}"}]})
    return out


# stop every transition at two fifths, with its edge at two fifths too
FREEZE = """()=>{document.getAnimations().forEach(a=>{
  const t=a.effect.getTiming();
  if(t.duration===4000){a.effect.updateTiming({easing:'linear'});
    a.pause();a.currentTime=1600;}});}"""
# which of the two slides is on top, at nine places of the new slide's box
WHICH = """([ghost,area])=>{
  const g=document.querySelector(ghost);
  if(g){g.style.pointerEvents='none';
    g.querySelectorAll('*').forEach(e=>e.style.pointerEvents='auto');}
  const r=document.querySelector(area).getBoundingClientRect();
  const out=[];
  [1,3,5].forEach(y=>{let s='';[1,3,5].forEach(x=>{
    const e=document.elementFromPoint(r.x+r.width*x/6,r.y+r.height*y/6);
    s+=!e?'-':(g&&g.contains(e))?'o':'n';});out.push(s);});
  return out.join(' ');}"""


def _present(pg):
    pg.evaluate("document.getElementById('pr-start').click()")
    pg.wait_for_function("!document.querySelector('.deck.editing')")
    pg.wait_for_timeout(500)


def _shot(pg, name):
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        pg.screenshot(path=str(Path(os.environ["JUNOVIEW_SHOT_DIR"]) / name))


def _trans(pg):
    return pg.evaluate("SemApp.deckPres().slides.map(s=>s.trans===undefined"
                       "?null:s.trans)")


def _shelf(pg):
    pg.evaluate("document.getElementById('rbn-tab-present').click()")
    pg.wait_for_timeout(350)
    pg.evaluate("document.querySelector('.rbn-trans .rbn-foldbtn').click()")
    pg.wait_for_timeout(350)


def test_the_show_draws_each_with_both_slides(open_deck):
    kinds = list(SEEN)
    pg = open_deck(_deck(kinds))
    pg.evaluate("SemApp.deckGo(0)")
    _present(pg)
    for i, k in enumerate(kinds):
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(120)
        pg.evaluate(FREEZE)
        got = pg.evaluate(WHICH, [".trans-ghost", ".trans-ghost"])
        assert got == SEEN[k], (k, got)
        # the old slide wears its own colour and its own light, and there is
        # one ghost however soon the next press came
        was = pg.evaluate(
            "[...document.querySelectorAll('.trans-ghost .slide')].map(e=>["
            "getComputedStyle(e).backgroundColor,"
            "e.classList.contains('page-light')])")
        old = i % 2 if i else 0
        col = RGB[1] if i == 0 else RGB[(i - 1) % 2]
        assert was == [[col, col == RGB[0]]], (k, was, old)
        _shot(pg, "trans-" + k.replace(":", "-") + ".png")
    # back a slide plays that slide's own, as it always did
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(120)
    pg.evaluate(FREEZE)
    assert pg.evaluate(WHICH, [".trans-ghost", ".trans-ghost"]
                       ) == SEEN[kinds[-2]]
    pg.evaluate("document.getAnimations().forEach(a=>a.play())")
    pg.wait_for_timeout(4600)
    assert pg.evaluate("[document.querySelectorAll('.trans-ghost').length,"
                       "document.querySelector('#deck-stage .slide')"
                       ".getAnimations().length]") == [0, 0]


def test_a_fade_through_black_is_black_in_the_middle(open_deck):
    pg = open_deck(_deck(["black", "fade"]))
    pg.evaluate("SemApp.deckGo(0)")
    _present(pg)
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(120)
    pg.evaluate("document.getAnimations().forEach(a=>{if(a.effect.getTiming()"
                ".duration===4000){a.pause();a.currentTime=2000;}})")
    assert pg.evaluate(
        "(()=>{const g=document.querySelector('.trans-ghost'),c=getComputedStyle;"
        "return [c(g).backgroundColor,c(g).opacity,c(g.firstChild).opacity]})()"
        ) == ["rgb(0, 0, 0)", "1", "0"]


def test_nothing_plays_with_reduced_motion(open_deck):
    pg = open_deck(_deck(["push:t", "split"]))
    pg.emulate_media(reduced_motion="reduce")
    pg.evaluate("SemApp.deckGo(0)")
    _present(pg)
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(100)
    assert pg.evaluate("document.querySelectorAll('.trans-ghost').length") == 0


def test_the_ribbon_has_the_kinds_and_a_direction(open_deck):
    pg = open_deck(_deck(["", ""], 0))
    pg.set_viewport_size({"width": 1300, "height": 800})
    pg.evaluate("SemApp.deckGo(1)")
    _shelf(pg)
    hidden = "document.getElementById('trans-dirwrap').hidden"
    assert pg.evaluate(hidden) is True            # a cut has no direction
    pg.click("#trans-cover")
    pg.wait_for_timeout(250)
    assert _trans(pg)[1] == "cover" and pg.evaluate(hidden) is False
    pg.click("#trans-dir")
    pg.wait_for_timeout(250)
    _shot(pg, "trans-dirmenu.png")
    rows = pg.evaluate("[...document.querySelectorAll('#trans-dir-menu button')]"
                       ".map(b=>[b.textContent.trim(),b.className.includes(' on'),"
                       "!!b.querySelector('svg')])")
    assert rows[0] == ["From the right", True, True] and len(rows) == 8
    assert all(r[2] for r in rows)
    pg.click("#trans-dir-menu [data-dir='lt']")
    pg.wait_for_timeout(250)
    assert _trans(pg)[1] == "cover:lt"
    assert pg.evaluate("document.getElementById('trans-dir').title"
                       ) == "Direction: from the top left"
    assert pg.evaluate("document.getElementById('deck-toast').textContent"
                       ) == "This slide arrives: cover from the top left"
    # the same kind again keeps its direction; another kind has its own
    pg.click("#trans-cover")
    pg.wait_for_timeout(150)
    assert _trans(pg)[1] == "cover:lt"
    assert pg.evaluate("document.getElementById('trans-cover')"
                       ".getAttribute('aria-pressed')") == "true"
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert _trans(pg)[1] == "cover"
    pg.click("#trans-split")
    pg.wait_for_timeout(200)
    pg.click("#trans-dir")
    pg.wait_for_timeout(250)
    assert pg.evaluate("[...document.querySelectorAll('#trans-dir-menu button')]"
                       ".map(b=>b.textContent.trim())") == [
        "Opening to the sides", "Closing from the sides",
        "Opening up and down", "Closing from top and bottom"]
    pg.click("#trans-dir-menu [data-dir='ho']")
    pg.wait_for_timeout(200)
    # its natural length, and Give it to with the direction
    assert pg.evaluate("document.getElementById('trans-dur').value") == "0.7"
    pg.click("#trans-scope")
    pg.wait_for_timeout(250)
    assert "split opening up and down" in pg.evaluate(
        "document.querySelector('#trans-scope-menu .hd-lab').textContent")
    pg.evaluate("[...document.querySelectorAll('#trans-scope-menu button')]"
                ".find(b=>/All slides/.test(b.textContent)).click()")
    pg.wait_for_timeout(300)
    assert _trans(pg) == ["split:ho"] * 3
    # kept in the file
    back = pg.evaluate("window.SemDeckParse(window.SemDeckFileHtml())"
                       ".presentations[0].slides.map(s=>s.trans)")
    assert back == ["split:ho"] * 3


def test_the_shelf_is_one_line_at_1300_and_never_scrolls(open_deck):
    pg = open_deck(_deck(["wipe:rb"]))
    for w, lines in ((1300, 1), (1200, 2), (1100, 2)):
        pg.set_viewport_size({"width": w, "height": 800})
        pg.wait_for_timeout(400)
        pg.evaluate("SemApp.deckGo(1)")
        if not pg.evaluate("document.querySelector('.edit-tools').classList"
                           ".contains('shelf-open')"):
            _shelf(pg)
        got = pg.evaluate("""(()=>{const b=document.getElementById('rbn-shelf-body'),
          q=[...b.querySelectorAll('.fx-tile,#trans-dir,#trans-durcell')]
            .filter(e=>e.offsetParent).map(e=>e.getBoundingClientRect()),
          R=b.getBoundingClientRect();
          return [b.scrollWidth<=b.clientWidth+1,
            q.every(r=>r.right<=R.right+1),
            new Set(q.map(r=>Math.round(r.y/16))).size]})()""")
        assert got[0] and got[1], (w, got)
        assert got[2] <= lines, (w, got)
        _shot(pg, f"trans-shelf-{w}.png")


def test_a_slide_and_a_section_choose_a_direction_in_their_menus(open_deck):
    slides = _deck(["push", "push"])
    slides.append({"layout": "blank", "sid": "x1", "sec": "k", "annots": []})
    pg = open_deck(slides)
    pg.evaluate("SemApp.deckPres().sections={k:{name:'Results',"
                "trans:'uncover'}};SemApp.deckGo(0)")
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(300)

    def menu(sel):
        xy = pg.evaluate(f"(()=>{{const r={sel}.getBoundingClientRect();"
                         "return [r.x+r.width/2,r.y+r.height/2]})()")
        pg.mouse.click(*xy, button="right")
        pg.wait_for_timeout(300)
        # Slide animation is one row of the menu, its choices a menu of
        # their own, the direction among them
        pg.evaluate("[...document.querySelectorAll('#film-menu .vw-opt')]"
                    ".find(b=>b.textContent.trim()"
                    ".startsWith('Slide animation')).click()")
        pg.wait_for_timeout(300)

    menu("document.querySelectorAll('.film-row')[1]")
    assert pg.evaluate("document.querySelector('#film-menu .trans-dirrow')"
                       ".textContent") == "Direction: from the right"
    pg.evaluate("document.querySelector('#film-menu .trans-dirrow').click()")
    pg.wait_for_timeout(250)
    pg.click("#trans-dir-menu [data-dir='b']")
    pg.wait_for_timeout(250)
    assert _trans(pg)[1:3] == ["push:b", "push"]
    # a slide with no transition of its own has its section's to turn, and
    # takes it as its own
    pg.evaluate("SemApp.deckGo(3)")
    pg.wait_for_timeout(300)
    menu("[...document.querySelectorAll('.film-sec-n')].pop()")
    assert pg.evaluate("document.querySelector('#film-menu .trans-dirrow')"
                       ".textContent") == "Direction: from the right"
    pg.evaluate("document.querySelector('#film-menu .trans-dirrow').click()")
    pg.wait_for_timeout(250)
    pg.click("#trans-dir-menu [data-dir='t']")
    pg.wait_for_timeout(250)
    assert pg.evaluate("SemApp.deckPres().sections.k.trans") == "uncover:t"
    assert pg.evaluate("document.querySelector('#trans-dir-menu')===null")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert pg.evaluate("SemApp.deckPres().sections.k.trans") == "uncover"


def test_a_rule_and_the_next_presentation_have_one_too(open_deck):
    pg = open_deck(_deck(["", ""]))
    pg.evaluate("document.getElementById('rbn-tab-animation').click()")
    pg.evaluate("document.getElementById('anim-rule').click()")
    pg.wait_for_timeout(500)
    assert pg.evaluate("document.getElementById('anr-tdir').hidden") is True
    pg.select_option("#anr-trans", "wipe")
    pg.select_option("#anr-tdir", "rt")
    pg.select_option("#anr-scope", "all")
    pg.wait_for_timeout(250)
    pg.evaluate("document.getElementById('anr-apply').click()")
    pg.wait_for_timeout(900)
    assert _trans(pg) == ["wipe:rt"] * 3
    pg.evaluate("document.getElementById('pz-settings').click()")
    pg.wait_for_timeout(400)
    pg.select_option("#pz-xtr", "cover")
    pg.wait_for_timeout(200)
    assert pg.evaluate("document.getElementById('pz-xdir').value") == "r"
    pg.select_option("#pz-xdir", "lb")
    pg.wait_for_timeout(200)
    assert pg.evaluate("SemApp.deckPres().xfer") == {"tr": "cover:lb"}
    pg.select_option("#pz-xtr", "zoom")
    pg.wait_for_timeout(200)
    assert pg.evaluate("[SemApp.deckPres().xfer.tr,"
                       "document.getElementById('pz-xdir').hidden]"
                       ) == ["zoom", True]


def test_the_exported_page_has_the_transitions(open_deck, tmp_path):
    kinds = ["push:t", "wipe:lt", "cover:rb", "split", "uncover", "move"]
    slides = _deck(kinds)
    # the same thing on the last two slides, in two places
    for s, x in ((slides[-2], 8), (slides[-1], 40)):
        s["annots"][0].update(oid="same", x=x, w=30)
    pg = open_deck(slides)
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    f = tmp_path / "show.html"
    f.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = pg.context.new_page()
    errs: list = []
    p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.goto(f.as_uri())
    p2.wait_for_timeout(900)
    assert p2.evaluate("[...document.querySelectorAll('[data-jv-f]')].sort((a,b)=>"
                       "a.dataset.jvF-b.dataset.jvF).map(e=>e.getAttribute("
                       "'data-jv-t'))") == [None] + [k + " 4000" for k in kinds]
    p2.evaluate("document.getElementById('jv-present').click()")
    p2.wait_for_timeout(400)
    for k in kinds[:-1]:
        p2.keyboard.press("ArrowRight")
        p2.wait_for_timeout(120)
        p2.evaluate(FREEZE)
        # the box on top is the old slide's
        got = p2.evaluate(WHICH, ["#jv-show .jv-box:nth-child(2)",
                                  "#jv-show .jv-box:nth-child(2)"])
        assert got == SEEN[k], (k, got)
        _shot(p2, "html-" + k.replace(":", "-") + ".png")
    p2.keyboard.press("ArrowRight")              # Move
    p2.wait_for_timeout(120)
    x = ("(()=>{const e=document.querySelector('#jv-show [data-jv-o]"
         "'),s=document.querySelector('#jv-show .print-page')"
         ".getBoundingClientRect();return (e.getBoundingClientRect().x-s.x)"
         "/s.width*100})()")
    p2.evaluate("document.getAnimations().forEach(a=>{if(a.effect.getTiming()"
                ".duration===4000){a.effect.updateTiming({easing:'linear'});"
                "a.pause();a.currentTime=2000;}})")
    assert abs(p2.evaluate(x) - 24) < 1.5            # half of the way
    p2.evaluate("document.getAnimations().forEach(a=>a.finish())")
    p2.wait_for_timeout(100)
    assert abs(p2.evaluate(x) - 40) < 1
    assert p2.evaluate("document.querySelectorAll('#jv-show .jv-box').length"
                       ) == 1
    # back, and to the end of a transition: one slide on the screen
    p2.keyboard.press("ArrowLeft")
    p2.wait_for_timeout(4600)
    assert p2.evaluate("document.querySelectorAll('#jv-show .jv-box').length"
                       ) == 1
    assert errs == [], errs
    p3 = pg.context.new_page()
    p3.emulate_media(reduced_motion="reduce")
    p3.goto(f.as_uri())
    p3.wait_for_timeout(600)
    p3.evaluate("document.getElementById('jv-present').click()")
    p3.wait_for_timeout(300)
    p3.keyboard.press("ArrowRight")
    p3.wait_for_timeout(100)
    assert p3.evaluate("[document.querySelectorAll('#jv-show .jv-box').length,"
                       "document.getAnimations().length]") == [1, 0]
