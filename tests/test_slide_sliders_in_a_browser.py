# ruff: noqa: F811
"""Sliders on the slide, in a browser: which values have one, dragging one
in the editor and in a show, its keys, the presenter's window, an enlarged
copy, and the code that goes on from it.

What a slider writes and which code it reaches is checked without a page in
test_slide_sliders.py. Opt-in like every Chromium check
(``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from helpers_films import film
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    open_deck,
)
from test_motion_paths_in_a_browser import (
    _a,
    _deck,
    _next,
    _present,
    _shot,
    _tab,
    _undo,
)

STAGE = "#deck-stage"
FREQ = "const freq = 2;\nconst kind = 'sine';\nconst loud = true;\n" \
       "console.log(kind, loud, freq * 10);"


def _film(*names, **k):
    """the red ball, whose size is a setting"""
    a = film(**k)
    if names:
        a["sliders"] = [{"n": n} for n in names]
    return a


def _code(text=FREQ, y=5, out=None, **k):
    a = {"k": "code", "lang": "javascript", "run": 1, "x": 4, "y": y, "w": 40,
         "text": text, **k}
    if out:
        a["out"] = {"ok": True, "t": out + "\n"}
    return a


def _rows(pg, area=STAGE):
    """each slider in `area`: its name and what it is at"""
    return pg.evaluate("""q=>[...document.querySelectorAll(q+' .an-kn-i')]
      .map(e=>{const c=e.querySelector('input,select');
        return [e.querySelector('.an-kn-l').textContent,
          c.type==='checkbox'?c.checked:c.type==='range'?+c.value:c.value];
      })""", area)


def _outs(pg, area=STAGE):
    """what each code box in `area` shows as printed"""
    return pg.evaluate("""q=>[...document.querySelectorAll(q+' .an-code')]
      .map(e=>(e.querySelector('.an-code-out-tx')||{textContent:''})
        .textContent.trim())""", area)


def _drag(pg, name, to, area=STAGE, up=True):
    """the slider called `name` dragged to `to`, 0 at its left end and 1 at
    its right"""
    r = pg.evaluate("""([q,n])=>{const e=document.querySelector(
        q+' [data-knob="'+n+'"]'),r=e.getBoundingClientRect();
      return [r.left,r.top+r.height/2,r.width,(e.value-e.min)/(e.max-e.min)];
      }""", [area, name])

    def x(f):
        # past the end of the line for the last value each way
        return r[0] + (-6 if f <= 0 else r[2] + 6 if f >= 1
                       else r[2] * (0.05 + 0.9 * f))

    pg.mouse.move(r[0] + r[2] * (0.05 + 0.9 * r[3]), r[1])
    pg.mouse.down()
    for i in range(1, 9):
        pg.mouse.move(x(r[3] + (to - r[3]) * i / 8), r[1])
        pg.wait_for_timeout(40)
    if up:
        pg.mouse.up()
    pg.wait_for_timeout(500)


def _ball(pg, area=STAGE):
    """how much of its drawing the red ball takes up, in thousandths"""
    return pg.evaluate("""q=>{const c=document.querySelector(q
        +' canvas.an-film');
      const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
      let n=0;for(let i=0;i<d.length;i+=4)
        if(d[i+3]>128&&d[i]>200&&d[i+1]<60&&d[i+2]<60) n++;
      return Math.round(1000*n/(c.width*c.height));}""", area)


def _deck_now(pg):
    return pg.evaluate("JSON.stringify(SemApp.deckPres().slides)")


def _end(pg):
    for _ in range(3):
        if pg.evaluate("!!document.querySelector('.deck.editing')"):
            return
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(600)


def _pick(pg, i):
    xy = pg.evaluate("""i=>{const r=document.querySelector(
      '#deck-stage .an-item[data-idx="'+i+'"]').getBoundingClientRect();
      return [r.right-8,r.top+6];}""", i)
    pg.mouse.click(*xy)
    pg.wait_for_timeout(350)


# --------------------------------------------------------------------------
# a drawing


def test_a_setting_of_a_drawing_is_ticked_for_the_slide(open_deck):
    pg = open_deck(_deck(_film(rep=1)))
    _pick(pg, 0)
    _tab(pg, "object")
    pg.click("#fmt-film")
    pg.wait_for_selector("#flmpane .fpn-sl .kn-tick")
    assert _rows(pg) == []
    pg.click("#flmpane .fpn-sl .kn-tick")
    pg.wait_for_timeout(400)
    assert _a(pg)["sliders"] == [{"n": "size"}]
    assert _rows(pg) == [["How big it is", 0.6]]
    # in the drawing's own box, under the drawing
    box, row, pic = pg.evaluate("""['.an-image.an-has-kn','.an-kn',
      '.an-has-kn .an-imgel'].map(q=>{const r=document.querySelector(
        '#deck-stage '+q).getBoundingClientRect();return [r.top,r.bottom];})""")
    assert pic[1] <= row[0] + 1 and row[1] <= box[1] + 1
    _shot(pg, "sliders-ticked")
    _undo(pg)
    assert "sliders" not in _a(pg) and _rows(pg) == []


def test_a_drag_in_the_show_changes_the_drawing_and_not_the_file(open_deck):
    pg = open_deck(_deck(_film("size", rep=1))
                   + [{"sid": "s1", "layout": "blank", "annots": [
                       {"k": "text", "text": "Next", "x": 5, "y": 5,
                        "w": 30}]}])
    was = _deck_now(pg)
    _present(pg)
    small = _ball(pg)
    _drag(pg, "size", 1, up=False)
    # it follows while it is held
    assert _rows(pg) == [["How big it is", 2]] and _ball(pg) > small * 4
    pg.mouse.up()
    pg.wait_for_timeout(400)
    _shot(pg, "sliders-show")
    # the next slide is one key away, and the drawing is as it was left
    _next(pg, wait=500)
    assert "Next" in pg.inner_text(f"{STAGE} .slide")
    _next(pg, "ArrowLeft", wait=500)
    assert _rows(pg) == [["How big it is", 2]] and _ball(pg) > small * 4
    assert _deck_now(pg) == was
    _end(pg)
    assert _rows(pg) == [["How big it is", 0.6]] and _deck_now(pg) == was


def test_a_drag_in_the_editor_is_one_step(open_deck):
    pg = open_deck(_deck(_film("size", rep=1)))
    src = _a(pg)["film"]["src"]
    assert pg.evaluate("document.getElementById('flmpane').hidden")
    _drag(pg, "size", 1)
    pg.wait_for_timeout(900)
    a = _a(pg)
    assert "const size = 2;" in a["film"]["src"]
    assert _rows(pg) == [["How big it is", 2]]
    # the picture it is kept as is of the new drawing, and nothing plays on
    assert a["film"]["of"] == len(a["src"])
    assert pg.evaluate("document.querySelectorAll('#deck-stage canvas"
                       ".an-film').length") == 0
    _undo(pg)
    assert _a(pg)["film"]["src"] == src
    assert _rows(pg) == [["How big it is", 0.6]]


def test_a_locked_drawing_has_its_slider_in_the_show_alone(open_deck):
    pg = open_deck(_deck({**_film("size", rep=1), "lock": 1}))
    off = "document.querySelector('#deck-stage [data-knob]').disabled"
    assert pg.evaluate(off)
    _present(pg)
    assert not pg.evaluate(off)
    _drag(pg, "size", 1)
    assert _rows(pg) == [["How big it is", 2]]


def test_the_presenters_window_and_the_room_are_the_same(open_deck):
    pg = open_deck(_deck(_film("size", rep=1),
                         _code(y=60, out="sine true 20",
                               sliders=[{"n": "freq", "lo": 0, "hi": 10}]),
                         _code("console.log('half', freq / 2)", y=85, x=50,
                               out="half 1")))
    pg.click("#rbn-tab-present")
    pg.wait_for_timeout(300)
    with pg.context.expect_page() as pi:
        pg.click("#pr-presenter")
    w = pi.value
    w.wait_for_timeout(800)
    pg.evaluate("document.getElementById('dc-play').click()")
    pg.wait_for_timeout(1400)
    now = "#jvp-now"
    assert _rows(w, now) == [["How big it is", 0.6], ["Freq", 2]]
    small = _ball(pg)
    _drag(w, "size", 1, now)
    assert _rows(pg) == _rows(w, now) == [["How big it is", 2], ["Freq", 2]]
    assert _ball(pg) > small * 4 and _ball(w, now) > small * 4
    _drag(w, "freq", 0.8, now)
    assert _outs(pg) == _outs(w, now) == ["sine true 80", "half 4"]
    # and the other way
    _drag(pg, "freq", 0.3)
    assert _outs(pg) == _outs(w, now) == ["sine true 30", "half 1.5"]


def test_an_enlarged_drawing_has_its_slider(open_deck):
    a, b = _film("size", rep=1), _film("size", rep=1, x=55)
    pg = open_deck(_deck(a, {**b, "sync": 4}, {**b, "x": 30, "y": 60,
                                               "sync": 4}))
    _present(pg)

    def big(i):
        r = pg.evaluate("""i=>{const r=document.querySelector('#deck-stage '
          +'.an-item[data-idx="'+i+'"]').getBoundingClientRect();
          return [r.left+r.width/2,r.top+r.height/4];}""", i)
        pg.keyboard.down("Alt")
        pg.mouse.click(*r)
        pg.keyboard.up("Alt")
        pg.wait_for_timeout(700)

    spot = ".jv-spot-wrap"
    big(0)
    small = _ball(pg, spot)
    _drag(pg, "size", 1, spot)
    assert _rows(pg, spot) == [["How big it is", 2]]
    assert _ball(pg, spot) > small * 4 and _ball(pg) > small * 4
    _shot(pg, "sliders-enlarged")
    # pressing beside it closes it, pressing the slider did not
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    assert pg.evaluate("!document.querySelector('.jv-spot-wrap')")
    # two side by side both move, and each has its own
    big(1)
    assert pg.evaluate("document.querySelectorAll('.jv-spot-wrap canvas"
                       ".an-film').length") == 2
    _drag(pg, "size", 0, spot)
    assert _rows(pg, spot) == [["How big it is", 0.2], ["How big it is", 0.6]]


def test_the_magnifier_shows_it_and_takes_no_press(open_deck):
    pg = open_deck(_deck(_film("size", rep=1), SHARED[0]))
    _present(pg)
    pg.keyboard.press("m")
    pg.wait_for_timeout(300)
    # the press goes through the glass to the slide's own slider
    slide, glass = f"{STAGE} .annot-layer", ".jv-lensbox"
    _drag(pg, "size", 1, slide)
    pg.select_option(f"{slide} [data-knob=kind] >> nth=0", "square")
    pg.wait_for_timeout(600)
    assert _rows(pg, glass)[:3] == [["How big it is", 2], ["Freq", 2],
                                    ["Kind", "square"]]
    # and the drawing is in the glass, not an empty box
    assert _ball(pg, glass) > 0
    pg.keyboard.press("m")


# --------------------------------------------------------------------------
# its keys


def test_the_keys_are_the_talks_until_a_slider_is_reached_with_tab(open_deck):
    pg = open_deck(_deck(_film("size", rep=1))
                   + [{"sid": "s1", "layout": "blank", "annots": []}])
    _present(pg)
    held = "!!document.activeElement.closest('.an-kn')"
    at = ("(document.querySelector('#deck-stage .slide').innerText,"
          "document.querySelectorAll('#deck-stage .an-kn').length)")
    _drag(pg, "size", 0.5)
    assert not pg.evaluate(held)
    pg.evaluate("document.querySelector('#deck-stage [data-knob]').focus()")
    was = _rows(pg)[0][1]
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(400)
    assert _rows(pg)[0][1] > was and pg.evaluate(held)
    # Escape is the slider's first: the show is still on
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert not pg.evaluate(held)
    assert not pg.evaluate("!!document.querySelector('.deck.editing')")
    # a clicker's keys are the talk's whatever has the keys
    pg.evaluate("document.querySelector('#deck-stage [data-knob]').focus()")
    pg.keyboard.press("PageDown")
    pg.wait_for_timeout(500)
    assert pg.evaluate(at) == 0
    pg.keyboard.press("PageUp")
    pg.wait_for_timeout(500)
    assert pg.evaluate(at) == 1 and not pg.evaluate(held)


# --------------------------------------------------------------------------
# code


def test_the_values_of_some_code_are_picked(open_deck):
    pg = open_deck(_deck(_code()))
    _pick(pg, 0)
    _tab(pg, "code")
    assert pg.get_attribute("#cb-sliders", "aria-pressed") == "false"
    pg.click("#cb-sliders")
    pg.wait_for_timeout(300)
    f = "#ask-more [aria-label^='{}']"
    assert pg.evaluate("[...document.querySelectorAll('.sld-ask code')].map("
                       "e=>e.textContent)") == ["freq", "kind", "loud"]
    assert pg.input_value(f.format("freq, from")) == "1"
    # typing in a row ticks it, and one word is nothing to choose from
    pg.fill(f.format("kind, name"), "Wave")
    pg.click("#ask-ok")
    assert "two or more choices for kind" in pg.inner_text("#ask-note")
    pg.fill(f.format("kind, choices"), "sine, square , saw,")
    pg.fill(f.format("freq, to"), "0")
    pg.fill(f.format("freq, from"), "5")
    pg.check(".sld-ask input[type=checkbox] >> nth=2")
    pg.press(f.format("freq, from"), "Enter")
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.getElementById('ask-dlg').hidden")
    assert _a(pg)["sliders"] == [
        {"n": "freq", "lo": 0, "hi": 5},
        {"n": "kind", "opts": ["sine", "square", "saw"], "label": "Wave"},
        {"n": "loud"}]
    assert _rows(pg) == [["Freq", 2], ["Wave", "sine"], ["Loud", True]]
    assert pg.get_attribute("#cb-sliders", "aria-pressed") == "true"
    _shot(pg, "sliders-code")
    # asked again, it is as it was left; with nothing ticked they are gone
    pg.click("#cb-sliders")
    pg.wait_for_timeout(300)
    assert pg.input_value(f.format("freq, to")) == "5"
    for n in range(3):
        pg.uncheck(f".sld-ask input[type=checkbox] >> nth={n}")
    pg.click("#ask-ok")
    pg.wait_for_timeout(400)
    assert "sliders" not in _a(pg) and _rows(pg) == []


def test_code_with_no_value_says_what_to_add(open_deck):
    pg = open_deck(_deck(_code("console.log(3);")))
    _pick(pg, 0)
    _tab(pg, "code")
    pg.click("#cb-sliders")
    pg.wait_for_timeout(300)
    assert "freq = 2" in pg.inner_text("#ask-dlg")


SHARED = [_code(sliders=[{"n": "freq", "lo": 0, "hi": 10},
                         {"n": "kind", "opts": ["sine", "square"]},
                         {"n": "loud"}], out="sine true 20"),
          _code("console.log('half', freq / 2)", y=50, out="half 1"),
          _code("console.log('none')", y=70, out="kept as it was")]


def test_a_drag_runs_the_code_and_what_goes_on_from_it(open_deck):
    pg = open_deck(_deck(*SHARED))
    was = _deck_now(pg)
    _present(pg)
    _drag(pg, "freq", 0.8, up=False)
    assert _outs(pg) == ["sine true 80", "half 4", "kept as it was"]
    # the code on the slide says so too
    assert "freq = 8" in pg.inner_text(f"{STAGE} .an-code-src")
    pg.mouse.up()
    pg.select_option(f"{STAGE} [data-knob=kind]", "square")
    pg.wait_for_timeout(400)
    pg.click(f"{STAGE} .an-kn-tick .an-kn-l")
    pg.wait_for_timeout(400)
    assert _outs(pg)[0] == "square false 80"
    assert _deck_now(pg) == was
    _end(pg)
    pg.wait_for_timeout(500)
    assert _deck_now(pg) == was
    assert _outs(pg) == ["sine true 20", "half 1", "kept as it was"]
    # and code that shares its variables has the file's own again
    _pick(pg, 1)
    _tab(pg, "code")
    pg.click("#cb-run")
    pg.wait_for_timeout(700)
    assert _outs(pg)[1] == "half 1"


def test_a_drag_in_the_editor_writes_the_code_and_is_one_step(open_deck):
    pg = open_deck(_deck(*SHARED))
    _drag(pg, "freq", 0.8)
    pg.wait_for_timeout(600)
    assert _a(pg)["text"].startswith("const freq = 8;")
    assert _a(pg)["out"]["t"] == "sine true 80\n"
    assert _a(pg, 1)["out"]["t"] == "half 4\n"
    _undo(pg)
    pg.wait_for_timeout(300)
    assert _a(pg)["text"] == FREQ and _a(pg)["out"]["t"] == "sine true 20\n"
    assert _a(pg, 1)["out"]["t"] == "half 1\n"
    assert _rows(pg)[0] == ["Freq", 2]


def test_the_sliders_wait_for_the_click_that_runs_the_code(open_deck):
    pg = open_deck(_deck(*SHARED))
    _pick(pg, 0)
    _tab(pg, "code")
    pg.click("#cb-runclick")
    pg.wait_for_timeout(300)
    _present(pg)
    assert _rows(pg) == [] and _outs(pg)[0] == ""
    _next(pg, wait=900)
    assert _rows(pg)[0] == ["Freq", 2] and _outs(pg)[0] == "sine true 20"
    _drag(pg, "freq", 0.5)
    assert _outs(pg)[:2] == ["sine true 50", "half 2.5"]


def test_code_typed_in_a_show_goes_on_from_its_slider(open_deck):
    slides = _deck(*SHARED)
    pg = open_deck(slides, more={"cbLive": 1})
    _present(pg)
    _drag(pg, "freq", 0.8)
    r = pg.evaluate("""(r=>[r.left+r.width*.9,r.top+r.height*.5])(document
      .querySelector('#deck-stage .an-code-src').getBoundingClientRect())""")
    pg.mouse.click(*r)
    pg.wait_for_timeout(400)
    ta = f"{STAGE} .an-code-ta"
    # what is typed in is what is on the slide
    assert pg.input_value(ta).startswith("const freq = 8;")
    pg.fill(ta, pg.input_value(ta).replace("* 10", "* 100"))
    pg.wait_for_timeout(300)
    _drag(pg, "freq", 0.3)
    assert _outs(pg)[0] == "sine true 300"


# --------------------------------------------------------------------------
# where there are none


def test_a_page_of_its_own_has_the_object_as_it_was_made(open_deck, tmp_path):
    pg = open_deck(_deck(_film("size", rep=1), SHARED[0]))
    # the slide has the sliders, a thumbnail of it none
    assert pg.evaluate("document.querySelectorAll('.an-kn').length") == 2
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    f = tmp_path / "talk.html"
    dl.value.save_as(str(f))
    p2 = pg.context.new_page()
    p2.goto(f.as_uri())
    p2.wait_for_timeout(700)
    assert p2.evaluate("document.querySelectorAll('.an-kn,.an-has-kn')"
                       ".length") == 0
    assert p2.evaluate("document.querySelectorAll('#print-root canvas"
                       ".an-film').length") == 1
    p2.close()
