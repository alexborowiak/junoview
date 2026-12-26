# ruff: noqa: F811
"""Movement written as code, driven in Chromium against the real app: the
pane, Run, the show, several objects, a copy, what a saved page plays and a
presentation somebody else made. JavaScript only, so no Python is downloaded;
the Python side is run in test_code_motion.py.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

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
LOOK = """(i=>{const c=getComputedStyle(document.querySelector(
  '#deck-stage .an-item[data-idx="'+i+'"]'));
  return [c.rotate,c.scale,c.opacity];})"""
PANE = "document.getElementById('cdmpane')"


def _open(pg):
    pg.evaluate("document.getElementById('anim-code').click()")
    pg.wait_for_timeout(350)


def _done(pg):
    pg.wait_for_function(
        "(()=>{const o=document.querySelector('#cdmpane .scr-out');"
        "return o&&!o.hidden&&!o.classList.contains('busy');})()")
    pg.wait_for_timeout(150)


def _example(pg, name):
    pg.click(f"#cdmpane .cdm-eg button:has-text('{name}')")
    _done(pg)


def _type(pg, code):
    pg.fill("#cdmpane .scr-ta", code)
    pg.press("#cdmpane .scr-ta", "Shift+Enter")
    _done(pg)


def _said(pg):
    return pg.inner_text("#cdmpane .scr-out")


def test_an_example_is_picked_changed_and_undone(open_deck):
    pg = open_deck(_deck(_sh()))
    assert pg.evaluate("document.getElementById('anim-code').disabled")
    _anim(pg)
    _open(pg)
    assert pg.evaluate("document.querySelectorAll('#cdmpane .cdm-eg button')"
                       ".length") == 9
    assert not pg.query_selector("#cdmpane .scr-ta")
    _example(pg, "Bounce")
    p = _a(pg)["paths"]
    assert len(p) == 1 and p[0]["k"] == "code" and p[0]["at"] == 0
    assert p[0]["ease"] == "linear" and p[0]["dur"] == 2.5
    assert len(p[0]["pts"]) == 76 and p[0]["pts"][-1] == [40, 0]
    assert set(p[0]["tr"]) == {"sy"}
    # it plays, and its path is on the slide with nothing to drag
    assert pg.evaluate("document.querySelectorAll('.an-item.mop-going')"
                       ".length") == 1
    assert pg.evaluate("[document.querySelectorAll('.mop-over').length,"
                       "document.querySelectorAll('.mop-pt').length]") == [1, 0]
    _shot(pg, "cm_pane")
    _type(pg, CODE)
    p = _a(pg)["paths"][0]
    assert p["src"] == CODE and p["pts"][-1] == [40, 0]
    assert p["tr"]["turn"][-1] == 90 and p["tr"]["op"][-1] == 0.5
    assert "runs no code" in _said(pg)
    # a slip is said, and what was kept before stays
    _type(pg, "function frame(t) {\n  return { x: nope * t };\n}")
    assert "nope is not defined (line 2)" in _said(pg)
    assert _a(pg)["paths"][0]["pts"] == p["pts"]
    # the whole of picking an example is one step
    for _ in range(8):
        if "paths" not in _a(pg):
            break
        assert _a(pg)["paths"][0]["src"]
        _undo(pg)
    assert "paths" not in _a(pg)


def test_the_other_language_and_the_typing_that_is_kept(open_deck):
    pg = open_deck(_deck(_sh(paths=[KEPT]), _sh(x=60)))
    _anim(pg)
    _open(pg)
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
    _example(pg, "Orbit")
    pg.click("#cdmpane .cdm-lang button:has-text('Python')")
    pg.wait_for_timeout(200)
    assert "def frame(t, o):" in _a(pg)["paths"][0]["src"]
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
    x0, rest = _a(pg)["x"], pg.evaluate(at)
    _example(pg, "Bounce")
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


def test_several_objects_each_move_their_own_way(open_deck):
    pg = open_deck(_deck(_sh(x=5), _sh(x=35), _sh(x=65)))
    _anim(pg)
    _click(pg, 1, shift=True)
    _click(pg, 2, shift=True)
    _open(pg)
    _example(pg, "Wave")
    ps = [_a(pg, i)["paths"] for i in range(3)]
    assert [len(p) for p in ps] == [1, 1, 1]
    assert {p[0]["at"] for p in ps} == {0}
    assert len({str(p[0]["pts"][0]) for p in ps}) == 3
    _type(pg, "function frame(t, o) { return { x: t * (45 - o.x - o.w / 2) }; }")
    ends = [_a(pg, i)["paths"][0]["pts"][-1][0] for i in range(3)]
    _near([ends[0], ends[2]], [34, -26], 0.7)
    # the object is copied with how it moves
    _blank(pg)
    _click(pg, 0)
    pg.keyboard.press("Control+c")
    pg.keyboard.press("Control+v")
    pg.wait_for_timeout(600)
    n = pg.evaluate("SemApp.deckPres().slides[0].annots.length")
    copy = _a(pg, n - 1)
    assert copy["paths"][0]["src"] == _a(pg)["paths"][0]["src"]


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
    pg.evaluate("document.getAnimations().forEach(a=>{try{a.finish()}"
                "catch(e){}})")
    pg.wait_for_timeout(200)
    assert pg.evaluate(look) == ["90deg", "2", "0.4"]
    _near(_at(pg), [56, 50])
    _next(pg, "ArrowLeft", 400)
    assert pg.evaluate(look) == ["none", "none", "0.8"]
    assert pg.evaluate("[...document.querySelectorAll('iframe')].filter("
                       "f=>/runner/.test(f.title)).length") == 0


def test_a_second_movement_goes_on_from_the_first(open_deck):
    pg = open_deck(_deck(_sh(paths=[KEPT, {**KEPT, "at": 1, "pts": [
        [0, 0], [0, 10], [0, 20]]}])))
    _present(pg)
    _next(pg)
    _next(pg)
    pg.evaluate("document.getAnimations().forEach(a=>{try{a.finish()}"
                "catch(e){}})")
    pg.wait_for_timeout(200)
    assert pg.evaluate(LOOK + "(0)") == ["180deg", "4", "0.25"]
    _near(_at(pg), [56, 70])


def test_a_line_moves_by_code_about_its_own_middle(open_deck):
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


def test_an_exported_page_plays_it(open_deck, tmp_path):
    pg = open_deck(_deck(_sh(paths=[KEPT])))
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
    p2.evaluate("document.getAnimations().forEach(a=>a.play())")
    p2.wait_for_timeout(2600)
    assert p2.evaluate(look) == ["90deg", "2", "0.5"]
    p2.close()


def test_the_doors(open_deck):
    pg = open_deck(_deck(_sh()))
    _anim(pg)
    # Motion path > Code, and the ribbon's button closes what it opened
    pg.evaluate("document.getElementById('anim-mop').click()")
    pg.wait_for_timeout(250)
    pg.click("#mop-menu .mop-kind[data-k=code]")
    pg.wait_for_timeout(300)
    assert not pg.evaluate(PANE + ".hidden")
    assert pg.evaluate("document.getElementById('anim-code')"
                       ".getAttribute('aria-pressed')") == "true"
    _open(pg)
    assert pg.evaluate(PANE + ".hidden")
    _open(pg)
    _example(pg, "Spring")
    pg.click("#cdmpane .scr-acts button:has-text('Remove')")
    pg.wait_for_timeout(300)
    assert "paths" not in _a(pg)
    # a show has no editor's pane
    _present(pg)
    assert pg.evaluate(PANE + ".hidden")
