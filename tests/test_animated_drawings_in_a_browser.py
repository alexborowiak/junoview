# ruff: noqa: F811
"""Animated drawings, in a browser.

Driven:

* Insert > Animated drawing: the gallery, its search and kinds, one put on
  the slide; its pane: sliders (each drag one step to undo), a change of
  drawing, code of one's own, what is said of a mistake, both languages;
* the show: round and round, a part for each click, a step back, its slide
  come to again; the presenter window, reduced motion;
* the Story, the order of clicks, a PDF page for each click;
* the exported page in its column and in its show, the scrolling page;
* as a GIF, by itself and in a .pptx; copies; another picture in its place.

What it draws is checked in test_animated_drawings.py. Opt-in like every
Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import re
import zipfile

import pytest

from helpers_films import ball_is, film, still_is
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _click,
    open_deck,
)
from test_motion_paths_in_a_browser import (
    _a,
    _anim,
    _bytes,
    _deck,
    _next,
    _present,
    _sh,
    _shot,
    _tab,
    _undo,
)

STAGE = "#deck-stage"
PANE = "#flmpane"


def _open_gallery(pg):
    _tab(pg, "images")
    pg.click("#et-film")
    pg.wait_for_selector("#fpk-dlg:not([hidden]) .fpk-tile")
    pg.wait_for_timeout(300)


def _place(pg, eg):
    _open_gallery(pg)
    pg.click(f'.fpk-tile[data-eg="{eg}"]')
    pg.wait_for_function("document.getElementById('fpk-dlg').hidden")
    pg.wait_for_timeout(500)


def _runs(pg, area=STAGE):
    """each drawing that plays: which part, whether it stands, how far"""
    return pg.evaluate(
        "q=>[...document.querySelectorAll(q+' canvas.an-film')].map(c=>"
        "[c._film.run.part,!!c._film.run.rest,+c._film.k.toFixed(3)])", area)


def _said(pg):
    return pg.evaluate("document.querySelector('#flmpane .scr-out')"
                       ".textContent")


def _run_it(pg, code):
    pg.fill(f"{PANE} .scr-ta", code)
    pg.focus(f"{PANE} .scr-ta")
    pg.keyboard.press("Control+Enter")
    pg.wait_for_function(
        "(()=>{const o=document.querySelector('#flmpane .scr-out');"
        "return !o.hidden&&!o.classList.contains('busy');})()")
    pg.wait_for_timeout(300)


def _knob(pg, n=0):
    return pg.evaluate("n=>document.querySelectorAll('#flmpane .kn-num')[n]"
                       ".value", n)


# --------------------------------------------------------------------------
# picked, placed, changed


def test_one_is_picked_and_put_on_the_slide(open_deck):
    pg = open_deck(_deck())
    _open_gallery(pg)
    all_ = pg.evaluate("document.querySelectorAll('#fpk-dlg .fpk-tile')"
                       ".length")
    assert all_ > 30
    # its pictures move, or stand for what moves
    assert pg.evaluate("[...document.querySelectorAll('#fpk-dlg .fpk-pv "
                       "canvas')].filter(c=>c.width>40).length") >= 4
    _shot(pg, "films-gallery")
    # one kind, and what is looked for
    kinds = pg.evaluate("[...document.querySelectorAll('.fpk-kinds button')]"
                        ".map(b=>b.textContent)")
    assert kinds[0] == "All" and "Physics" in kinds
    pg.click(".fpk-kinds button:has-text('Physics')")
    pg.wait_for_timeout(200)
    some = pg.evaluate("[...document.querySelectorAll('#fpk-dlg .fpk-tile')]"
                       ".filter(e=>e.offsetParent).length")
    assert 3 < some < all_
    pg.click(".fpk-kinds button:has-text('All')")
    pg.fill(".fpk-find", "no drawing is called this")
    pg.wait_for_timeout(200)
    assert "No drawing is called that" in pg.inner_text(".fpk-list")
    pg.fill(".fpk-find", "sine")
    pg.wait_for_timeout(200)
    pg.click('.fpk-tile[data-eg="sine"]')
    pg.wait_for_function("document.getElementById('fpk-dlg').hidden")
    pg.wait_for_timeout(500)
    a = _a(pg, 1)
    assert a["k"] == "image" and a["src"].startswith("data:image/svg+xml")
    assert a["film"]["eg"] == "sine" and a["film"]["rep"] == 0
    assert a["name"] == "Circle to wave" and a["alt"]
    # its pane is up, with what can be changed, and it moves where it is
    assert not pg.evaluate("document.getElementById('flmpane').hidden")
    labels = pg.evaluate("[...document.querySelectorAll('#flmpane .kn-lab')]"
                         ".map(e=>e.textContent)")
    assert len(labels) >= 3, labels
    ks = []
    for _ in range(3):
        ks.append(_runs(pg)[0][2])
        pg.wait_for_timeout(200)
    assert len(set(ks)) == 3, ks
    _shot(pg, "films-placed")
    # one step to undo, and the slide is as it was
    _undo(pg)
    assert pg.evaluate("SemApp.deckPres().slides[0].annots.length") == 1


def test_a_drag_of_a_slider_draws_it_again_and_is_one_step(open_deck):
    pg = open_deck(_deck(film(rep=0)))
    _click(pg, 0)
    _tab(pg, "object")
    pg.click("#fmt-film")
    pg.wait_for_timeout(500)
    was = _a(pg)["film"]
    b = pg.locator(f"{PANE} .kn-range").first.bounding_box()
    y = b["y"] + b["height"] / 2
    pg.mouse.move(b["x"] + b["width"] * 0.3, y)
    pg.mouse.down()
    for i in range(8):
        pg.mouse.move(b["x"] + b["width"] * (0.3 + 0.08 * i), y)
        pg.wait_for_timeout(60)
    pg.mouse.up()
    pg.wait_for_timeout(700)
    now = _a(pg)["film"]
    size = float(re.search(r"size = ([\d.]+);", now["src"]).group(1))
    assert size > 1.3 and now["d"] != was["d"]
    # nothing but the number is another
    assert re.sub(r"size = [\d.]+; *", "size = ", now["src"]) == \
        re.sub(r"size = [\d.]+; *", "size = ", was["src"])
    _undo(pg)
    assert _a(pg)["film"] == was
    assert float(_knob(pg)) == 0.6
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(400)
    assert _a(pg)["film"]["d"] == now["d"] and float(_knob(pg)) == size


def test_code_of_ones_own_a_mistake_and_put_right(open_deck):
    pg = open_deck(_deck())
    _open_gallery(pg)
    pg.click('#fpk-dlg button:has-text("Write your own")')
    pg.wait_for_function("document.getElementById('fpk-dlg').hidden")
    pg.wait_for_timeout(600)
    was = _a(pg, 1)["film"]
    # its code is open to be written in
    assert "function draw(t" in pg.evaluate(
        "document.querySelector('#flmpane .scr-ta').value")
    _run_it(pg, "function draw(t) {\n  circle(0, 0, 1, { fil: 'red' });\n}")
    assert 'circle does not know "fil"' in _said(pg)
    assert "line 2" in _said(pg)
    _shot(pg, "films-mistake")
    # what was there still is
    assert _a(pg, 1)["film"]["d"] == was["d"]
    _run_it(pg, "const big = 2;   // 1 to 4, how big it is\n"
                "function draw(t) {\n  view(-5, 5, -3, 3);\n"
                "  circle(0, 0, big * t, { fill: 'warm' });\n}")
    now = _a(pg, 1)["film"]
    assert now["d"] != was["d"] and "warm" in now["s"]
    # the value in it is a slider now
    assert _knob(pg) == "2"
    assert "How big it is" in pg.inner_text(f"{PANE} .kn-rows")


def test_another_drawing_in_its_place_keeps_what_it_does(open_deck):
    pg = open_deck(_deck(film(eg="sine", x=30, y=20,
                              anim={"type": "fade", "order": 1})))
    _click(pg, 0)
    _tab(pg, "object")
    pg.click("#fmt-film")
    pg.wait_for_timeout(400)
    pg.click(f"{PANE} button:has-text('Change')")
    pg.wait_for_selector("#fpk-dlg:not([hidden]) .fpk-tile")
    pg.click('.fpk-tile[data-eg="gas"]')
    pg.wait_for_function("document.getElementById('fpk-dlg').hidden")
    pg.wait_for_timeout(500)
    a = _a(pg)
    assert a["film"]["eg"] == "gas" and a["anim"]["type"] == "fade"
    assert pg.evaluate("SemApp.deckPres().slides[0].annots.length") == 2
    b = film(eg="sine", x=30, y=20)
    assert abs(a["x"] + a["w"] / 2 - b["x"] - b["w"] / 2) < 0.5


def test_the_animation_panel_has_a_way_to_it(open_deck):
    pg = open_deck(_deck(film(eg="sine", x=30, y=20)))
    _click(pg, 0)
    _anim(pg)
    pg.evaluate("document.getElementById('vw-anim').click()")
    pg.evaluate("document.getElementById('animpane-tab-cfg').click()")
    pg.wait_for_timeout(400)
    says = pg.inner_text("#animpane-cfg")
    assert "Animated drawing" in says and "again and again" in says, says
    pg.click("#animpane-cfg button:has-text('Play and change it')")
    pg.wait_for_timeout(400)
    assert pg.is_visible(PANE) and not pg.is_visible("#animpane")
    assert pg.locator(f"{PANE} .kn-row").count() > 1
    # a picture that does not move has no such section
    pg.evaluate("document.getElementById('vw-anim').click()")
    _click(pg, 1)
    pg.wait_for_timeout(400)
    assert "Animated drawing" not in pg.inner_text("#animpane-cfg")


def test_a_copy_has_its_own_and_another_picture_ends_it(open_deck):
    pg = open_deck(_deck(film()))
    _click(pg, 0)
    pg.keyboard.press("Control+d")
    pg.wait_for_timeout(500)
    a, b = _a(pg, 0), _a(pg, 2)
    assert b["film"]["d"] == a["film"]["d"] and b["oid"] != a["oid"]
    # another picture put where it was: it is that picture, and is not drawn
    # over by what was there
    pg.evaluate("(s)=>{SemApp.deckPres().slides[0].annots[0].src=s;}", SQUARE)
    pg.evaluate("SemApp.deckPres().slides[0].annots.splice(2,1)")
    _present(pg)
    assert _runs(pg) == []


# --------------------------------------------------------------------------
# the show


def test_it_goes_round_while_its_slide_is_up(open_deck):
    pg = open_deck([*_deck(film(dur=1)), {**_deck()[0], "sid": "s1"}])
    _present(pg)
    seen = set()
    for _ in range(12):
        seen.add(round(ball_is(pg, STAGE) or 0, 1))
        pg.wait_for_timeout(130)
    assert min(seen) < 0.4 and max(seen) > 0.6, seen
    # a click goes on to the next slide: one that only goes round asks for
    # none
    _next(pg, wait=500)
    assert ball_is(pg, STAGE) is None
    # come to again, it begins again
    _next(pg, "ArrowLeft", wait=700)
    assert _runs(pg)[0][0] in (0, -1)


def test_a_part_for_each_click(open_deck):
    pg = open_deck(_deck(film(dur=2, rep=1, stops=[0.25, 0.75])))
    _present(pg)
    pg.wait_for_timeout(500)
    # it goes to its first stop by itself, and waits
    assert _runs(pg) == [[0, False, 0.25]]
    assert ball_is(pg, STAGE) == pytest.approx(0.25, abs=0.02)
    _next(pg, wait=300)
    k = _runs(pg)[0][2]
    assert 0.25 < k < 0.75, k
    pg.wait_for_timeout(1100)
    assert ball_is(pg, STAGE) == pytest.approx(0.75, abs=0.02)
    _next(pg, wait=900)
    assert ball_is(pg, STAGE) == pytest.approx(1, abs=0.02)
    # a step back stands where that part ended, at once
    _next(pg, "ArrowLeft", wait=150)
    assert _runs(pg) == [[1, True, 0.75]]
    # and the next click plays on from there
    pg.evaluate("""q=>{window.__k=[];(function see(){
      const c=document.querySelector(q+' canvas.an-film');
      if(c) __k.push(c._film.k);requestAnimationFrame(see);})();}""", STAGE)
    _next(pg, wait=1100)
    ks = pg.evaluate("__k")
    assert any(0.76 < k < 0.99 for k in ks) and ks[-1] == 1, ks


def test_the_first_part_waits_for_a_click_when_asked_to(open_deck):
    pg = open_deck(_deck(film(dur=1, rep=1, hold=1)))
    _present(pg)
    pg.wait_for_timeout(400)
    assert ball_is(pg, STAGE) == pytest.approx(0, abs=0.02)
    _next(pg, wait=300)
    assert 0.05 < ball_is(pg, STAGE) < 0.95
    pg.wait_for_timeout(1000)
    assert ball_is(pg, STAGE) == pytest.approx(1, abs=0.02)


def test_it_begins_as_it_comes(open_deck):
    """a drawing that comes on a click plays from then, and not unseen"""
    pg = open_deck(_deck(film(dur=3, rep=1,
                              anim={"type": "fade", "order": 1})))
    _present(pg)
    pg.wait_for_timeout(1500)
    _next(pg, wait=500)
    k = ball_is(pg, STAGE)
    assert k is not None and k < 0.5, k


def test_reduced_motion_has_it_stand(open_deck):
    pg = open_deck(_deck(film(dur=2, rep=0),
                         film(dur=2, rep=1, stops=[0.25], x=55)))
    pg.emulate_media(reduced_motion="reduce")
    _present(pg)
    a = _runs(pg)
    pg.wait_for_timeout(400)
    assert _runs(pg) == a and all(r[1] for r in a), a
    # at the moment that stands for it, and at the end of its first part
    assert ball_is(pg, STAGE, 0) == pytest.approx(0.5, abs=0.02)
    assert ball_is(pg, STAGE, 1) == pytest.approx(0.25, abs=0.02)
    _next(pg, wait=400)
    assert ball_is(pg, STAGE, 1) > 0.45


def test_one_on_a_layout_goes_on_from_slide_to_slide(open_deck):
    own = film(dur=8, rep=0, x=0, y=0, w=100, h=100)
    piece = {"name": "Moving", "w": 100, "h": 100, "items": [
        {"k": "image", "x": 0, "y": 0, "w": 100, "h": 100, "own": own}]}
    pg = open_deck([{**_deck()[0], "mast": "m1"},
                    {**_deck()[0], "mast": "m1", "sid": "s1"}],
                   more={"components": {"c1": piece}, "masters": {
                       "m1": {"name": "Moving", "cmp": "c1", "pos": "c"}}})
    _present(pg)
    a = ball_is(pg, STAGE)
    pg.set_viewport_size({"width": 1200, "height": 760})
    pg.wait_for_timeout(500)
    b = ball_is(pg, STAGE)
    _next(pg, wait=400)
    c = ball_is(pg, STAGE)
    assert None not in (a, b, c) and a < b < c < a + 0.5, (a, b, c)


def test_the_presenter_window_plays_it_too(open_deck):
    pg = open_deck(_deck(film(dur=2, rep=1, stops=[0.25, 0.75])))
    pg.click("#rbn-tab-present")
    pg.wait_for_timeout(300)
    with pg.context.expect_page() as pi:
        pg.click("#pr-presenter")
    w = pi.value
    w.wait_for_timeout(800)
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(1400)
    nxt = ("()=>document.querySelector('#jvp-next "
           ".an-item[data-idx=\"0\"] img').src")
    assert ball_is(w, "#jvp-now") == pytest.approx(0.25, abs=0.02)
    # what comes next is the drawing where the next click leaves it
    assert still_is(w.evaluate(nxt)) == pytest.approx(0.75, abs=0.02)
    _next(pg, wait=300)
    assert ball_is(w, "#jvp-now") == pytest.approx(
        ball_is(pg, STAGE), abs=0.12)


# --------------------------------------------------------------------------
# what else shows a slide


def test_the_story_and_the_order_say_what_it_does(open_deck):
    pg = open_deck(_deck(film(dur=2, rep=1, stops=[0.25], name="The ball"),
                         _sh(x=70, y=70, anim={"type": "fade", "order": 1})))
    _anim(pg, 0)
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>"
                "/Animation panel/.test(b.textContent)&&b.offsetParent)"
                ".click()")
    pg.wait_for_timeout(500)
    rows = pg.evaluate("document.getElementById('animpane').innerText")
    assert "The ball, part 2 of 2" in rows, rows
    pg.evaluate("document.getElementById('anim-story').click()")
    pg.wait_for_timeout(1200)
    caps = pg.evaluate("[...document.querySelectorAll('#story-strip "
                       ".story-stop')].map(e=>e.innerText)")
    assert any("The ball goes on" in c for c in caps), caps
    srcs = pg.evaluate(
        """()=>[...document.querySelectorAll('#story-strip .story-stop')]
          .map(c=>c.querySelector('.an-item[data-idx="0"] img'))
          .map(i=>i&&i.src)""")
    # the whole slide has the moment that stands for it; then it is at its
    # first stop until the click that has it go on to its end
    assert [still_is(s) for s in srcs] == pytest.approx(
        [0.5, 0.25, 0.25, 1], abs=0.02), caps


def test_a_pdf_page_for_each_click_has_it_where_it_is(open_deck):
    pg = open_deck(_deck(film(dur=2, rep=0, stops=[0.25, 0.75], still=0.9)))
    pg.evaluate("""window.print=()=>{window.__p=[...document
      .querySelectorAll('.print-page')].map(p=>p.querySelector(
      '.an-item[data-idx="0"] img').src);}""")
    pg.evaluate("document.getElementById('mi-pdf').click()")
    pg.wait_for_timeout(400)
    pg.evaluate("[...document.querySelectorAll('#ask-dlg label')].find(l=>"
                "/A page for each click/.test(l.textContent)).click()")
    pg.click("#ask-ok")
    pg.wait_for_function("window.__p")
    at = [still_is(s) for s in pg.evaluate("window.__p")]
    assert at == pytest.approx([0.25, 0.75, 0.9], abs=0.02)


def test_the_standalone_page_plays_it(open_deck, tmp_path):
    pg = open_deck(_deck(film(dur=2, rep=0),
                         film(dur=2, rep=1, stops=[0.25], x=55)))
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    f = tmp_path / "talk.html"
    dl.value.save_as(str(f))
    p2 = pg.context.new_page()
    errs: list = []
    p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.goto(f.as_uri())
    p2.wait_for_timeout(700)
    # read down the page: both play, the second straight through
    col = "#print-root"
    a = [ball_is(p2, col, 0), ball_is(p2, col, 1)]
    p2.wait_for_timeout(300)
    b = [ball_is(p2, col, 0), ball_is(p2, col, 1)]
    assert a[0] != b[0], (a, b)
    # presented: a part for each click
    p2.evaluate("document.getElementById('jv-present').click()")
    p2.wait_for_timeout(1200)
    show = "#jv-show"
    assert ball_is(p2, show, 1) == pytest.approx(0.25, abs=0.02)
    x = ball_is(p2, show, 0)
    p2.wait_for_timeout(250)
    assert ball_is(p2, show, 0) != x
    p2.keyboard.press("ArrowRight")
    p2.wait_for_timeout(500)
    assert 0.25 < ball_is(p2, show, 1) < 1
    p2.wait_for_timeout(1500)
    assert ball_is(p2, show, 1) == pytest.approx(1, abs=0.02)
    p2.keyboard.press("ArrowLeft")
    p2.wait_for_timeout(200)
    assert ball_is(p2, show, 1) == pytest.approx(0.25, abs=0.02)
    p2.close()
    assert errs == []


def test_the_scrolling_page_plays_it(open_deck):
    pg = open_deck(_deck(film(dur=2, rep=0)))
    pg.evaluate("document.getElementById('pr-scroll').click()")
    pg.wait_for_selector(".deck-scroll-body .print-page")
    pg.wait_for_timeout(900)
    area = ".deck-scroll-body"
    seen = set()
    for _ in range(4):
        seen.add(ball_is(pg, area))
        pg.wait_for_timeout(200)
    assert len(seen) == 4 and None not in seen, seen


# --------------------------------------------------------------------------
# as a file


def _frames(data):
    """how many pictures a GIF has, and how often it plays"""
    from test_animated_drawings import _gif
    w, h, loop, frames = _gif(data)
    return w, h, loop, frames


def test_it_is_saved_as_a_gif(open_deck, tmp_path):
    # small and short, so that the test can read every dot of it
    pg = open_deck(_deck(film(dur=0.5, rep=0, name="Red ball")))
    _click(pg, 0)
    _tab(pg, "object")
    pg.click("#fmt-film")
    pg.wait_for_timeout(400)
    with pg.expect_download() as dl:
        pg.click(f"{PANE} button:has-text('GIF')")
    assert dl.value.suggested_filename == "Red ball.gif"
    f = tmp_path / "a.gif"
    dl.value.save_as(str(f))
    w, _h, loop, frames = _frames(f.read_bytes())
    assert loop == 0 and len(frames) == 10
    where = []
    for shot, cs in frames:
        xs = [i % w for i, c in enumerate(shot)
              if c and c[0] > 200 and c[1] < 90]
        where.append((sum(xs) / len(xs) / w - 0.1) / 0.8)
        assert cs == 5
    assert where == pytest.approx([i / 10 for i in range(10)], abs=0.03)


def test_the_pptx_has_it_moving(open_deck):
    pg = open_deck(_deck(film(dur=1, rep=0)))
    with zipfile.ZipFile(io.BytesIO(_bytes(pg))) as z:
        gifs = [n for n in z.namelist() if n.endswith(".gif")]
        assert len(gifs) == 1
        assert z.read(gifs[0])[:6] == b"GIF89a"
        rels = z.read("ppt/slides/_rels/slide1.xml.rels").decode()
        assert gifs[0].rsplit("/", 1)[1] in rels
        assert 'Extension="gif"' in z.read("[Content_Types].xml").decode()


def test_it_is_kept_and_read_again(open_deck):
    """saved, opened, drawn: the file has it, and holds it to what it is"""
    pg = open_deck(_deck(film(dur=2, rep=1, stops=[0.25])))
    d = _a(pg)["film"]
    pg.evaluate("SemApp.deckPres().slides[0].annots[1].x=80")
    _click(pg, 0)
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(1500)
    pg.reload(wait_until="load")
    pg.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    pg.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_selector(".annot-layer .an-image")
    assert _a(pg)["film"] == d
    svg = base64.b64decode(_a(pg)["src"].split(",")[1]).decode()
    assert svg.startswith("<svg")
