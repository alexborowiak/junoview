# ruff: noqa: F811
"""Moves, driven in Chromium against the real app: the gallery, the sliders,
several objects given one together, the code of a move, the show, what a saved
page plays and a presentation somebody else made. JavaScript only, so no
Python is downloaded; every move is run in both in test_code_motion.py.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import re

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    _blank,
    _click,
    open_deck,
)
from test_motion_paths_in_a_browser import (
    AT,
    HOLD,
    _a,
    _anim,
    _at,
    _deck,
    _near,
    _next,
    _present,
    _sh,
    _shot,
    _tab,
    _undo,
)

CODE = """function frame(t, o) {
  return { x: 40 * t, turn: 90 * t, scale: 1 + t, opacity: 1 - t / 2 };
}"""
# as it would be kept: across, turning, growing and fading, over four seconds
KEPT = {"at": 0, "k": "code", "lang": "javascript", "src": CODE, "dur": 4,
        "ease": "linear", "pts": [[0, 0], [20, 0], [40, 0]],
        "tr": {"turn": [0, 45, 90], "sx": [1, 1.5, 2], "sy": [1, 1.5, 2],
               "op": [1, 0.75, 0.5]}}
# from below the slide to its place, on the click that brings it in; and
# down off the slide, gone when it is there
IN = {**KEPT, "in": 1, "g": "m1", "eg": "deal",
      "pts": [[0, 80], [0, 40], [0, 0]], "tr": {}}
OUT = {**KEPT, "eg": "loose", "pts": [[0, 0], [0, 40], [0, 80]],
       "tr": {"op": [1, 1, 0]}}
LOOK = """(i=>{const c=getComputedStyle(document.querySelector(
  '#deck-stage .an-item[data-idx="'+i+'"]'));
  return [c.rotate,c.scale,c.opacity];})"""
# is item i to be seen on the slide shown in `area`
SEEN = """([i,area])=>{const e=document.querySelector(
    area+' .an-item[data-idx="'+i+'"]'); if(!e) return false;
  const l=e.closest('.annot-layer').getBoundingClientRect(),
    r=e.getBoundingClientRect(),c=getComputedStyle(e);
  return c.visibility==='visible'&&c.display!=='none'&&+c.opacity>0
    &&r.bottom>l.top&&r.top<l.bottom&&r.right>l.left&&r.left<l.right;}"""
FINISH = ("document.getAnimations().forEach(a=>{try{a.finish()}"
          "catch(e){}})")
PANE = "document.getElementById('cdmpane')"


def _hidden(pg):
    return pg.evaluate(PANE + ".hidden")


def _open(pg):
    pg.evaluate("document.getElementById('anim-code').click()")
    pg.wait_for_timeout(350)


def _pick(pg, eg):
    """one of the gallery's; run, kept and playing when this is back"""
    was = _a(pg).get("paths", [])
    pg.click(f"#cdmpane .mv-tile[data-eg={eg}]")
    pg.wait_for_function(
        "n=>(SemApp.deckPres().slides[0].annots[0].paths||[]).some(p=>"
        "p.eg===n&&p.pts&&p.pts.length>2)", arg=eg)
    pg.wait_for_timeout(250)
    assert was != _a(pg).get("paths", [])


def _code(pg):
    """the code of the move, unfolded"""
    if not pg.query_selector("#cdmpane .scr-ta"):
        pg.click("#cdmpane .fpn-fold")
        pg.wait_for_timeout(250)


def _done(pg):
    pg.wait_for_function(
        "(()=>{const o=document.querySelector('#cdmpane .scr-out');"
        "return o&&!o.hidden&&!o.classList.contains('busy');})()")
    pg.wait_for_timeout(150)


def _type(pg, code):
    _code(pg)
    pg.fill("#cdmpane .scr-ta", code)
    pg.press("#cdmpane .scr-ta", "Shift+Enter")
    _done(pg)


def _said(pg):
    return pg.inner_text("#cdmpane .scr-out")


def _button(pg, words):
    pg.click(f"#cdmpane button:has-text('{words}')")
    pg.wait_for_timeout(300)


def _row(pg, label):
    """the row of the pane that says `label`"""
    return pg.locator("#cdmpane .kn-row",
                      has_text=re.compile(rf"^\s*{label}\s*$")).nth(0)


# --------------------------------------------------------------------------
# picked and set


def test_a_move_is_picked_from_the_gallery_and_undone(open_deck):
    pg = open_deck(_deck(_sh()))
    assert pg.evaluate("document.getElementById('anim-code').disabled")
    _anim(pg)
    _open(pg)
    tiles = pg.evaluate("[...document.querySelectorAll('#cdmpane .mv-tile')]"
                        ".map(b=>[b.innerText.trim(),b.disabled])")
    assert len(tiles) == 40 and all(t[0] for t in tiles)
    # those for several objects wait for several
    assert [t for t in tiles if t[1]] == tiles[29:]
    assert "hold Shift and click" in pg.inner_text("#cdmpane-body")
    # each is a picture of itself, moving
    ink = """()=>{const c=document.querySelector('#cdmpane .mv-tile canvas');
      return c.toDataURL();}"""
    one = pg.evaluate(ink)
    pg.wait_for_timeout(300)
    assert pg.evaluate(ink) != one
    _shot(pg, "mv_gallery")
    _pick(pg, "bounce")
    p = _a(pg)["paths"]
    assert len(p) == 1 and p[0]["k"] == "code" and p[0]["at"] == 0
    assert p[0]["ease"] == "linear" and p[0]["dur"] == 2.6
    assert len(p[0]["pts"]) == 79 and p[0]["pts"][-1] == [40, 0]
    assert set(p[0]["tr"]) == {"sx", "sy"} and "g" not in p[0]
    # it plays, and its path is on the slide with nothing to drag
    assert pg.evaluate("document.querySelectorAll('.an-item.mop-going')"
                       ".length") == 1
    assert pg.evaluate("[document.querySelectorAll('.mop-over').length,"
                       "document.querySelectorAll('.mop-pt').length]") == [1, 0]
    assert pg.inner_text("#cdmpane .fpn-name") == "Bounce"
    assert pg.inner_text("#cdmpane .fpn-go").strip() == "Stop"
    assert "Hops across the slide" in pg.inner_text("#cdmpane-body")
    assert "Bounce" in pg.inner_text("#anim-code")
    _shot(pg, "mv_set")
    # another in its place, and back without one
    _button(pg, "Change")
    assert pg.query_selector("#cdmpane .mv-tile[data-eg=bounce].on")
    _button(pg, "Back")
    assert pg.inner_text("#cdmpane .fpn-name") == "Bounce"
    _button(pg, "Change")
    _pick(pg, "orbit")
    assert [p["eg"] for p in _a(pg)["paths"]] == ["orbit"]
    # each pick is one step
    _undo(pg)
    assert [p["eg"] for p in _a(pg)["paths"]] == ["bounce"]
    _undo(pg)
    assert "paths" not in _a(pg)
    assert pg.query_selector("#cdmpane .mv-tile")


def test_a_slider_is_followed_while_it_is_dragged(open_deck):
    pg = open_deck(_deck(_sh()))
    _anim(pg)
    _open(pg)
    _pick(pg, "bounce")
    top = "Math.min(...SemApp.deckPres().slides[0].annots[0].paths[0].pts.map("\
          "p=>p[1]))"
    line = ("document.querySelector('.mop-over .mop-line').getAttribute('d')")
    was, drawn = _a(pg)["paths"][0], pg.evaluate(line)
    assert abs(pg.evaluate(top) + 35) < 1
    r = _row(pg, "How high").locator(".kn-range")
    b = r.bounding_box()
    y = b["y"] + b["height"] / 2
    x = b["x"] + 8 + (b["width"] - 16) * (35 - 5) / 75
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x + 20, y, steps=4)
    pg.wait_for_timeout(400)
    # still held: its path has gone with it
    assert pg.evaluate(top) < -40 and pg.evaluate(line) != drawn
    pg.mouse.move(b["x"] + b["width"] + 30, y, steps=4)
    pg.wait_for_timeout(200)
    pg.mouse.up()
    pg.wait_for_timeout(700)
    p = _a(pg)["paths"][0]
    assert "const high = 80;" in p["src"] and abs(pg.evaluate(top) + 80) < 2
    assert p["pts"][-1] == [40, 0]
    # all of the drag is one step
    _undo(pg)
    assert _a(pg)["paths"][0] == was
    # its number is typed; the move is still Bounce
    n = _row(pg, "Bounces").locator(".kn-num")
    n.fill("2")
    n.press("Enter")
    pg.wait_for_timeout(700)
    p = _a(pg)["paths"][0]
    assert "const hops = 2;" in p["src"] and p["eg"] == "bounce"
    # how it plays
    pg.select_option("#cdmpane .kn-sel >> nth=-1", "0")
    pg.wait_for_timeout(300)
    assert _a(pg)["paths"][0]["rep"] == 0
    _row(pg, "There and back").locator("input").click()
    pg.wait_for_timeout(300)
    assert _a(pg)["paths"][0]["back"] == 1


def test_several_objects_move_together(open_deck):
    pg = open_deck(_deck(_sh(x=65), _sh(x=5), _sh(x=35)))
    _anim(pg)
    _click(pg, 1, shift=True)
    _click(pg, 2, shift=True)
    _open(pg)
    # the ones for several are first now, and can be picked
    first = "document.querySelector('#cdmpane .mv-tile')"
    assert pg.evaluate(first + ".dataset.eg") == "wave"
    assert not pg.evaluate(first + ".disabled")
    _pick(pg, "deal")
    ps = [_a(pg, i)["paths"][0] for i in range(3)]
    assert len({p["g"] for p in ps}) == 1 and all(p["in"] for p in ps)
    # they come in, one after another from the left, on one click
    assert [_a(pg, i)["anim"] for i in range(3)] == [
        {"type": "appear", "order": 0}] * 3
    wait = [min(k for k, q in enumerate(p["pts"]) if q[1] < 60) for p in ps]
    assert wait[1] < wait[2] < wait[0]
    assert "and 2 more" in pg.inner_text("#cdmpane-body")
    _shot(pg, "mv_several")
    # one of them selected alone: a slider is still for all of them
    _blank(pg)
    _click(pg, 1)
    assert pg.inner_text("#cdmpane .fpn-name") == "Deal them out"
    n = _row(pg, "Seconds").locator(".kn-num")
    n.fill("4")
    n.press("Enter")
    pg.wait_for_timeout(700)
    assert [_a(pg, i)["paths"][0]["dur"] for i in range(3)] == [4] * 3
    # taken off, all of it goes: they are there from the start again
    _button(pg, "Remove the move")
    assert all("paths" not in _a(pg, i) and "anim" not in _a(pg, i)
               for i in range(3))
    _undo(pg)
    assert all(_a(pg, i)["paths"][0]["in"] for i in range(3))


def test_each_its_own_way_and_a_copy(open_deck):
    pg = open_deck(_deck(_sh(x=5), _sh(x=35), _sh(x=65)))
    _anim(pg)
    _click(pg, 1, shift=True)
    _click(pg, 2, shift=True)
    _open(pg)
    _pick(pg, "swap")
    _type(pg, "function frame(t, o) { return { x: t * (45 - o.x - o.w / 2) }; }")
    ends = [_a(pg, i)["paths"][0]["pts"][-1][0] for i in range(3)]
    _near([ends[0], ends[2]], [34, -26], 0.7)
    # an object is copied with how it moves, on a click after the last, and
    # is not one of those it was copied from
    _blank(pg)
    _click(pg, 0)
    pg.keyboard.press("Control+c")
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(600)
    n = pg.evaluate("SemApp.deckPres().slides[0].annots.length")
    copy, was = _a(pg, n - 1)["paths"][0], _a(pg)["paths"][0]
    assert copy["src"] == was["src"] and copy["pts"] == was["pts"]
    assert copy["at"] == was["at"] + 1 and copy.get("g") != was["g"]


# --------------------------------------------------------------------------
# its code


def test_its_code_is_changed_run_and_put_back(open_deck):
    pg = open_deck(_deck(_sh()))
    _anim(pg)
    _open(pg)
    _pick(pg, "bounce")
    assert not pg.query_selector("#cdmpane .scr-ta")
    _code(pg)
    assert "function frame(t, o)" in pg.input_value("#cdmpane .scr-ta")
    _shot(pg, "mv_code")
    _type(pg, CODE)
    p = _a(pg)["paths"][0]
    assert p["src"] == CODE and p["pts"][-1] == [40, 0]
    assert p["tr"]["turn"][-1] == 90 and p["tr"]["op"][-1] == 0.5
    assert "runs no code" in _said(pg)
    # a slip is said, and what was kept before stays
    _type(pg, "function frame(t) {\n  return { x: nope * t };\n}")
    assert "nope is not defined (line 2)" in _said(pg)
    assert _a(pg)["paths"][0]["pts"] == p["pts"]
    # ...with its code folded away too
    pg.click("#cdmpane .fpn-fold")
    pg.wait_for_timeout(200)
    assert "nope is not defined" in pg.inner_text("#cdmpane .fpn-bad")
    _code(pg)
    _button(pg, "Put the code back")
    _done(pg)
    p = _a(pg)["paths"][0]
    assert "const hops = 4;" in p["src"] and len(p["pts"]) == 79
    for _ in range(8):
        if "paths" not in _a(pg):
            break
        assert _a(pg)["paths"][0]["src"]
        _undo(pg)
    assert "paths" not in _a(pg)


def test_one_of_your_own(open_deck):
    pg = open_deck(_deck(_sh()))
    _anim(pg)
    _open(pg)
    _button(pg, "Write your own")
    _done(pg)
    assert pg.inner_text("#cdmpane .fpn-name") == "Your own move"
    assert _a(pg)["paths"][0]["pts"][-1] != [0, 0]
    # a value at the top with what it may be is a slider
    _type(pg, "const wide = 30; // 0 to 60, how wide\n"
          "function frame(t) { return { x: wide * t }; }")
    assert _row(pg, "How wide").count() == 1
    assert _a(pg)["paths"][0]["pts"][-1] == [30, 0]


def test_the_other_language_and_the_typing_that_is_kept(open_deck):
    pg = open_deck(_deck(_sh(paths=[KEPT]), _sh(x=60)))
    _anim(pg)
    _open(pg)
    _code(pg)
    # typed but not run: kept when another object is picked
    pg.fill("#cdmpane .scr-ta", CODE + "\n// mine")
    _click(pg, 1)
    assert _a(pg)["paths"][0]["src"].endswith("// mine")
    assert not pg.query_selector("#cdmpane .scr-ta")
    _click(pg, 0)
    assert pg.input_value("#cdmpane .scr-ta").endswith("// mine")
    # your own code is not swapped for anything
    pg.click("#cdmpane .cdm-lang button:has-text('Python')")
    pg.wait_for_timeout(200)
    p = _a(pg)["paths"][0]
    assert p["lang"] == "python" and p["src"].endswith("// mine")
    pg.click("#cdmpane .cdm-lang button:has-text('JavaScript')")
    pg.wait_for_timeout(200)
    # the gallery's is written in both, and its sliders stay where they are
    _button(pg, "Change")
    _pick(pg, "orbit")
    n = _row(pg, "How wide").locator(".kn-num")
    n.fill("33")
    n.press("Enter")
    pg.wait_for_timeout(500)
    pg.click("#cdmpane .cdm-lang button:has-text('Python')")
    pg.wait_for_timeout(200)
    src = _a(pg)["paths"][0]["src"]
    assert "def frame(t, o):" in src and "wide = 33" in src
    _blank(pg)
    assert "Select something" in pg.inner_text("#cdmpane-body")


def test_it_is_dragged_while_it_plays_and_while_the_code_runs(open_deck):
    """Taking hold of it ends the playing, and an answer waits until it is
    let go."""
    pg = open_deck(_deck(_sh()))
    at = """()=>{const r=document.querySelector(
      '#deck-stage .an-item[data-idx="0"]').getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2];}"""
    _anim(pg)
    _open(pg)
    _pick(pg, "bounce")
    _code(pg)                        # the wider pane moves the slide over
    pg.click("#cdmpane .fpn-go")
    pg.wait_for_timeout(300)
    x0, rest = _a(pg)["x"], pg.evaluate(at)
    _type(pg, CODE)
    pg.wait_for_timeout(500)
    pg.fill("#cdmpane .scr-ta", "const t0 = Date.now();\n"
            "while (Date.now() - t0 < 700) {}\n" + CODE)
    pg.press("#cdmpane .scr-ta", "Shift+Enter")
    pg.wait_for_timeout(200)
    x, y = pg.evaluate(at)
    assert abs(x - rest[0]) > 20                     # on its way
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x + 60, y, steps=4)
    pg.wait_for_timeout(1300)
    # it goes on following the hand
    pg.mouse.move(x + 150, y, steps=4)
    _near(pg.evaluate(at), (rest[0] + 150, rest[1]), 8)
    pg.mouse.up()
    _done(pg)
    a = _a(pg)
    assert a["x"] > x0 + 5 and a["paths"][0]["pts"][-1] == [40, 0]


# --------------------------------------------------------------------------
# the show, and everywhere else it plays


def test_the_show_plays_what_was_kept_and_runs_nothing(open_deck):
    # the code here would say something else, if anything ran it
    p = {**KEPT, "src": "function frame() { return { x: -90 }; }"}
    pg = open_deck(_deck(_sh(paths=[p], op=0.8)))
    _present(pg)
    look = LOOK + "(0)"
    assert pg.evaluate(look) == ["none", "none", "0.8"]
    _near(_at(pg), [16, 50])
    _next(pg)
    pg.evaluate(HOLD, 2000)
    turn, size, op = pg.evaluate(look)
    assert turn == "45deg" and size == "1.5" and abs(float(op) - 0.6) < 0.01
    _near(_at(pg), [36, 50])
    # it stays as the code left it
    pg.evaluate(FINISH)
    pg.wait_for_timeout(200)
    assert pg.evaluate(look) == ["90deg", "2", "0.4"]
    _near(_at(pg), [56, 50])
    _next(pg, "ArrowLeft", 400)
    assert pg.evaluate(look) == ["none", "none", "0.8"]
    assert pg.evaluate("[...document.querySelectorAll('iframe')].filter("
                       "f=>/runner/.test(f.title)).length") == 0


def test_a_move_that_brings_it_in_and_one_that_takes_it_off(open_deck):
    """Not there before its click, there from the first moment of it, and
    gone after the last; what is off the slide is not beside it."""
    pg = open_deck(_deck(_sh(anim={"type": "appear", "order": 0},
                             paths=[IN, {**OUT, "at": 1}]), _sh(x=60)))
    _present(pg)

    def seen():
        return pg.evaluate(SEEN, [0, "#deck-stage"])
    assert not seen()
    _next(pg)
    pg.evaluate(HOLD, 1000)
    # on its way, and not all there yet: the slide's edge cuts it
    _near(_at(pg), [16, 110])
    layer = "document.querySelector('#deck-stage .annot-layer')"
    assert pg.evaluate(f"getComputedStyle({layer}).overflowX") == "clip"
    pg.evaluate(HOLD, 3990)
    _near(_at(pg), [16, 50])
    pg.evaluate(FINISH)
    _next(pg)
    pg.evaluate(HOLD, 2000)
    _near(_at(pg), [16, 90])
    pg.evaluate(FINISH)
    pg.wait_for_timeout(200)
    assert not seen()
    # and back
    _next(pg, "ArrowLeft", 400)
    assert seen()
    _near(_at(pg), [16, 50])
    _next(pg, "ArrowLeft", 400)
    assert not seen()
    # while the slide is edited, what is beside it is seen, to be taken hold
    # of
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    assert pg.evaluate(f"getComputedStyle({layer}).overflowX") == "visible"
    assert seen()


def test_a_second_move_goes_on_from_the_first(open_deck):
    pg = open_deck(_deck(_sh(paths=[KEPT, {**KEPT, "at": 1, "pts": [
        [0, 0], [0, 10], [0, 20]]}])))
    _present(pg)
    _next(pg)
    _next(pg)
    pg.evaluate(FINISH)
    pg.wait_for_timeout(200)
    assert pg.evaluate(LOOK + "(0)") == ["180deg", "4", "0.25"]
    _near(_at(pg), [56, 70])


def test_a_line_moves_about_its_own_middle(open_deck):
    line = {"k": "arrow", "x1": 20, "y1": 50, "x2": 40, "y2": 50,
            "color": "#1f5fa8", "paths": [{**KEPT, "tr": {
                "turn": [0, 90, 180]}}]}
    pg = open_deck(_deck(line))
    _near(_at(pg), [30, 50], 1.5)
    _present(pg)
    _next(pg)
    pg.evaluate(HOLD, 4000)
    _near(_at(pg), [70, 50], 1.5)


def test_reduced_motion_is_at_the_end_at_once(open_deck):
    pg = open_deck(_deck(_sh(paths=[KEPT])))
    pg.emulate_media(reduced_motion="reduce")
    _present(pg)
    _next(pg, wait=300)
    assert pg.evaluate(LOOK + "(0)") == ["90deg", "2", "0.5"]
    _near(_at(pg), [56, 50])


def test_the_presenter_window_plays_it(open_deck):
    pg = open_deck(_deck(_sh(anim={"type": "appear", "order": 0},
                             paths=[IN])))
    pg.click("#rbn-tab-present")
    pg.wait_for_timeout(300)
    with pg.context.expect_page() as pi:
        pg.click("#pr-presenter")
    w = pi.value
    w.wait_for_timeout(800)
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(900)
    w.wait_for_timeout(400)
    assert not w.evaluate(SEEN, [0, "#jvp-now"])
    # the next click, at its end
    _near([round(v, 1) for v in w.evaluate(AT, [0, "#jvp-next"])], [16, 50])
    _next(pg, wait=700)
    w.evaluate(HOLD, 2000)
    _near([round(v, 1) for v in w.evaluate(AT, [0, "#jvp-now"])], [16, 90])
    assert w.evaluate("getComputedStyle(document.querySelector("
                      "'#jvp-now .annot-layer')).overflowX") == "clip"


def test_an_exported_page_plays_it(open_deck, tmp_path):
    pg = open_deck(_deck(_sh(paths=[KEPT]),
                         _sh(x=70, anim={"type": "appear", "order": 1},
                             paths=[{**IN, "at": 1}])))
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    f = tmp_path / "talk.html"
    dl.value.save_as(str(f))
    p2 = pg.context.new_page()
    p2.goto(f.as_uri())
    p2.wait_for_timeout(800)
    p2.evaluate("document.getElementById('jv-present').click()")
    p2.wait_for_timeout(500)
    look = LOOK.replace("#deck-stage", "#jv-show") + "(0)"
    assert p2.evaluate(look) == ["none", "none", "1"]
    p2.keyboard.press("ArrowRight")
    p2.wait_for_timeout(150)
    p2.evaluate(HOLD, 2000)
    turn, size, op = p2.evaluate(look)
    assert turn == "45deg" and size == "1.5" and abs(float(op) - 0.75) < 0.01
    _near(p2.evaluate(AT, [0, "#jv-show"]), [36, 50])
    assert not p2.evaluate(SEEN, [1, "#jv-show"])
    p2.evaluate("document.getAnimations().forEach(a=>a.play())")
    p2.wait_for_timeout(2600)
    assert p2.evaluate(look) == ["90deg", "2", "0.5"]
    # and one that comes in
    p2.keyboard.press("ArrowRight")
    p2.wait_for_timeout(150)
    p2.evaluate(HOLD, 2000)
    _near(p2.evaluate(AT, [1, "#jv-show"]), [76, 90])
    p2.evaluate(FINISH)
    p2.wait_for_timeout(200)
    _near(p2.evaluate(AT, [1, "#jv-show"]), [76, 50])
    p2.close()


# --------------------------------------------------------------------------
# the ribbon and the pane


def test_the_doors(open_deck):
    pg = open_deck(_deck(_sh()))
    _anim(pg)
    # Motion path draws a path; a move is Moves'
    pg.evaluate("document.getElementById('anim-mop').click()")
    pg.wait_for_timeout(250)
    assert pg.query_selector("#mop-menu .mop-kind[data-k=line]")
    assert not pg.query_selector("#mop-menu .mop-kind[data-k=code]")
    pg.keyboard.press("Escape")
    # the ribbon's tile opens the pane, and closes what it opened
    _open(pg)
    assert not _hidden(pg)
    assert pg.evaluate("document.getElementById('anim-code')"
                       ".getAttribute('aria-pressed')") == "true"
    _open(pg)
    assert _hidden(pg)
    _open(pg)
    _pick(pg, "shake")
    _button(pg, "Remove the move")
    assert "paths" not in _a(pg)
    assert pg.query_selector("#cdmpane .mv-tile")
    # a show has no editor's pane
    _present(pg)
    assert _hidden(pg)


def test_the_animation_panel_has_a_way_to_them(open_deck):
    """beside the paths that are drawn; it is a button, not a choice made"""
    pg = open_deck(_deck(_sh()))
    _anim(pg)
    b = pg.locator("#animpane-cfg .cfg-chip", has_text="Pick a move")
    # with one there, the same button picks another beside it
    for eg in ("bounce", "shake"):
        pg.evaluate("document.getElementById('vw-anim').click()")
        pg.evaluate("document.getElementById('animpane-tab-cfg').click()")
        pg.wait_for_timeout(400)
        assert b.get_attribute("aria-pressed") == "false"
        b.click()
        pg.wait_for_selector("#cdmpane .mv-tile")
        _pick(pg, eg)
    assert [p["eg"] for p in _a(pg)["paths"]] == ["bounce", "shake"]


def test_a_wide_pane_is_wide_alone(open_deck):
    """The one with code in it is wider, and the next to open is not."""
    pg = open_deck(_deck(_sh(paths=[KEPT])))
    wide = "id=>Math.round(document.getElementById(id).offsetWidth)"
    _anim(pg)
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_timeout(400)
    was = pg.evaluate(wide, "animpane")
    assert was > 100
    _open(pg)
    mine = pg.evaluate(wide, "cdmpane")
    _code(pg)
    assert pg.evaluate(wide, "cdmpane") > mine > was - 1
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_timeout(400)
    assert pg.evaluate(wide, "animpane") == was


def test_what_the_animation_panel_says_of_it(open_deck):
    pg = open_deck(_deck(_sh(anim={"type": "appear", "order": 0},
                             paths=[IN, {**OUT, "at": 1}])))
    _anim(pg)
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.wait_for_timeout(400)
    says = pg.inner_text("#animpane")
    assert "Move: Deal them out" in says and "Move: Come loose" in says, says
    pg.evaluate("document.getElementById('animpane-tab-cfg').click()")
    pg.wait_for_timeout(400)
    assert "The move “Deal them out” brings the object in." \
        in pg.inner_text("#animpane")
    # and the Story, of the click each is on
    pg.evaluate("document.getElementById('anim-story').click()")
    pg.wait_for_timeout(1000)
    caps = pg.evaluate("[...document.querySelectorAll('#story-strip "
                       ".story-stop')].map(e=>e.innerText)")
    pg.evaluate("document.getElementById('anim-story').click()")
    pg.wait_for_timeout(300)
    assert "Deal them out: Shape" in caps[2] and "arrives" not in caps[2]
    assert "Come loose: Shape" in caps[3], caps
    _click(pg, 0)
    # no entrance is no move that made one, and the other stays
    _tab(pg, "animation")
    pg.evaluate("document.querySelector('#anim-strip [data-effect=none]')"
                ".click()")
    pg.wait_for_timeout(400)
    a = _a(pg)
    assert "anim" not in a and [p["eg"] for p in a["paths"]] == ["loose"]
