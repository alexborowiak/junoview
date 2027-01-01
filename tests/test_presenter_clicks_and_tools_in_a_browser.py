# ruff: noqa: F811
"""The presenter window follows the clicks, and has the show's laser,
magnifier and slide grid.

In the show the current slide is drawn at the click it is on (with the ink
on it), the count says "click 1 of 2", and while clicks are left Next is
this slide one click on, labelled "next click"; after the last, "next
slide". Laser and Magnifier aim on the presenter's slide and the show puts
its dot or lens at the same place; Slides opens a grid to jump.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE},
        {"k": "text", "x": 10, "y": 10, "w": 40, "html": "Firstbuild",
         "anim": {"type": "appear", "order": 1}},
        {"k": "text", "x": 10, "y": 30, "w": 40, "html": "Secondbuild",
         "anim": {"type": "appear", "order": 2}}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "text", "x": 10, "y": 10, "w": 40, "html": "Slidetwo"}]},
]

# the words that can be SEEN in a preview: nothing hidden or see-through
SEEN = """(id)=>{const box=document.getElementById(id);
  const out=[];
  box.querySelectorAll('.an-item').forEach(e=>{
    let ok=true;
    for(let n=e;n&&n!==box;n=n.parentElement){
      const cs=getComputedStyle(n);
      if(cs.display==='none'||cs.visibility==='hidden'||+cs.opacity===0)
        ok=false;}
    if(ok&&e.textContent.trim()) out.push(e.textContent.trim());});
  return out;}"""


def open_presenter(pg):
    pg.click("#rbn-tab-present")
    pg.wait_for_timeout(300)
    with pg.context.expect_page() as pi:
        pg.click("#pr-presenter")
    w = pi.value
    w.wait_for_timeout(800)
    return w


def start_show(pg):
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(900)


def text(w, sel):
    return w.evaluate(f"document.querySelector('{sel}').textContent")


def test_the_presenter_follows_each_click(open_deck):
    pg = open_deck(DECK)
    w = open_presenter(pg)
    assert "click" not in text(w, "#jvp-count")          # not in the show
    start_show(pg)
    w.wait_for_timeout(600)
    assert "click 0 of 2" in text(w, "#jvp-count")
    assert text(w, "#jvp-nextlab").startswith("next click")
    assert w.evaluate(SEEN, "jvp-now") == []
    assert w.evaluate(SEEN, "jvp-next") == ["Firstbuild"]
    pg.keyboard.press("ArrowRight")
    w.wait_for_timeout(600)
    assert "click 1 of 2" in text(w, "#jvp-count")
    assert w.evaluate(SEEN, "jvp-now") == ["Firstbuild"]
    assert sorted(w.evaluate(SEEN, "jvp-next")) == ["Firstbuild",
                                                    "Secondbuild"]
    pg.keyboard.press("ArrowRight")
    w.wait_for_timeout(600)
    assert text(w, "#jvp-nextlab") == "next slide"
    assert w.evaluate(SEEN, "jvp-next") == ["Slidetwo"]
    # the presenter's own Next walks the clicks too
    w.click("#jvp-prev")
    w.wait_for_timeout(600)
    assert "click 1 of 2" in text(w, "#jvp-count")
    # ink drawn in the show is on the presenter's current slide
    pg.keyboard.press("i")
    pg.wait_for_timeout(200)
    r = pg.evaluate("(()=>{const r=document.querySelector('#deck-stage "
                    ".slide').getBoundingClientRect();"
                    "return [r.x,r.y,r.width,r.height];})()")
    pg.mouse.move(r[0] + r[2] * 0.3, r[1] + r[3] * 0.6)
    pg.mouse.down()
    for k in range(1, 6):
        pg.mouse.move(r[0] + r[2] * (0.3 + k * 0.05), r[1] + r[3] * 0.6)
    pg.mouse.up()
    w.wait_for_timeout(600)
    assert w.evaluate("document.querySelectorAll('#jvp-now svg.jv-ink path')"
                      ".length") == 1


def test_the_laser_and_the_grid_from_the_presenter(open_deck):
    pg = open_deck(DECK)
    w = open_presenter(pg)
    start_show(pg)
    w.click("#jvp-laser")
    assert w.evaluate("document.getElementById('jvp-laser')"
                      ".getAttribute('aria-pressed')") == "true"
    r = w.evaluate("(()=>{const r=document.querySelector('#jvp-now .slide')"
                   ".getBoundingClientRect();return [r.x,r.y,r.width,r.height];})()")
    w.mouse.move(r[0] + r[2] * 0.25, r[1] + r[3] * 0.5)
    w.wait_for_timeout(300)
    dot = pg.evaluate("""(()=>{const d=document.querySelector('.jv-laserdot');
      if(!d) return null;const s=document.querySelector('#deck-stage .slide')
        .getBoundingClientRect();
      return [(parseFloat(d.style.left)-s.x)/s.width,
              (parseFloat(d.style.top)-s.y)/s.height];})()""")
    assert dot and abs(dot[0] - 0.25) < 0.03 and abs(dot[1] - 0.5) < 0.03, dot
    # off the slide, the dot goes; the button again, the laser stops
    w.mouse.move(2, 2)
    w.wait_for_timeout(300)
    assert pg.evaluate("!document.querySelector('.jv-laserdot')")
    w.click("#jvp-laser")
    # the magnifier, the same way
    w.click("#jvp-lens")
    w.mouse.move(r[0] + r[2] * 0.5, r[1] + r[3] * 0.5)
    w.wait_for_timeout(400)
    assert pg.evaluate("!!document.querySelector('.jv-lensbox')")
    w.keyboard.press("Escape")
    w.wait_for_timeout(300)
    assert w.evaluate("document.getElementById('jvp-lens')"
                      ".getAttribute('aria-pressed')") == "false"
    assert pg.evaluate("!document.querySelector('.jv-lensbox')")
    # the grid: every slide, the current one marked, a click goes there
    w.keyboard.press("g")
    w.wait_for_timeout(800)
    assert w.evaluate("document.querySelectorAll('.jvp-cell').length") == 2
    assert w.evaluate("document.querySelector('.jvp-cell.cur > span')"
                      ".textContent").startswith("1")
    w.evaluate("document.querySelectorAll('.jvp-cell')[1].click()")
    w.wait_for_timeout(700)
    assert not w.evaluate("document.getElementById('jvp-gridbox')"
                          ".classList.contains('on')")
    assert w.evaluate("document.getElementById('jvp-count').textContent"
                      ).startswith("2 / 2")


STATE = """() => {const b=document.querySelector('.jv-black'),
    s=document.querySelector('#deck-stage .slide');
  return [SemApp.deckWhere().slide+1,
    b?(b.classList.contains('white')?'white':'black'):'',
    s?getComputedStyle(s).cursor==='none':false];}"""


def test_the_shows_keys_and_its_pointer(open_deck):
    """The keys PowerPoint's show has: Enter, Down and Up step, B and W are a
    black and a white screen that the same key takes away. The pointer goes
    while it rests and comes back with the hand."""
    pg = open_deck([
        {"layout": "blank", "sid": f"s{n}", "annots": [
            {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE},
            {"k": "text", "x": 10, "y": 10, "w": 40, "html": f"Page {n}"}]}
        for n in range(4)])
    start_show(pg)
    seen = []
    for k in ("ArrowDown", "Enter", "ArrowUp", "w", "w", ".", "b"):
        pg.keyboard.press(k)
        pg.wait_for_timeout(450)
        seen.append(pg.evaluate(STATE)[:2])
    assert seen == [[2, ""], [3, ""], [2, ""], [2, "white"], [2, ""],
                    [2, "black"], [2, ""]]
    pg.mouse.move(500, 400)
    pg.mouse.move(540, 420)
    pg.wait_for_timeout(200)
    assert pg.evaluate(STATE)[2] is False
    pg.wait_for_timeout(2900)
    assert pg.evaluate(STATE)[2] is True, "the pointer stayed on the slide"
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(450)
    assert pg.evaluate(STATE) == [3, "", True], "a slide brought it back"
    pg.mouse.move(560, 430)
    pg.wait_for_timeout(200)
    assert pg.evaluate(STATE)[2] is False
