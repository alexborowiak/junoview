# ruff: noqa: F811
"""Timed slide advance and a show that runs by itself, in a browser.

Driven:

* Animation > Slide timing: a slide's time, its clicks' time, On a click and
  Apply to every slide, each a step Ctrl+Z takes back;
* the show left alone: clicks and slides come when they should, and a slide
  with no time waits;
* Present > Run by itself: every slide moves on and the last is followed by
  the first; moving the pointer stops the times and S starts them again;
  nothing is drawn on the slide;
* the presenter window counts down, and its Pause holds the slide's time;
* a mouse press does not advance a slide set not to advance on a click;
* the exported page behaves the same, and so does the .pptx (read back).

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import json
import os
import zipfile
from pathlib import Path

from junoview.notebook.pptx_read import read_pptx
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)


def _deck(**first):
    return [
        {"layout": "blank", "sid": "s0", **first, "annots": [
            {"k": "image", "x": 75, "y": 10, "w": 10, "h": 17, "src": SQUARE},
            {"k": "text", "x": 8, "y": 8, "w": 60, "text": "One"},
            {"k": "text", "x": 8, "y": 30, "w": 60, "text": "First",
             "anim": {"type": "appear", "order": 0}},
            {"k": "text", "x": 8, "y": 50, "w": 60, "text": "Second",
             "anim": {"type": "appear", "order": 1}}]},
        {"layout": "blank", "sid": "s1", "annots": [
            {"k": "text", "x": 8, "y": 8, "w": 60, "text": "Two"}]},
        {"layout": "blank", "sid": "s2", "annots": [
            {"k": "text", "x": 8, "y": 8, "w": 60, "text": "Three"}]}]


# every change of what can be seen on the stage, with when
WATCH = """(root)=>{window.__seen=[];const t0=performance.now();
  clearInterval(window.__watch);
  window.__watch=setInterval(()=>{const o=[];
    document.querySelectorAll(root+' .an-text').forEach(e=>{
      const t=e.textContent.trim(),cs=getComputedStyle(e);
      if(t&&cs.visibility!=='hidden'&&cs.opacity!=='0'
         &&e.getClientRects().length) o.push(t);});
    const s=o.sort().join(' '),l=window.__seen[window.__seen.length-1];
    if(s&&(!l||l[1]!==s))
      window.__seen.push([Math.round(performance.now()-t0)/1000,s]);},40);}"""
SHOW = "#deck .deck-stage"


def _present(pg, door="pr-start"):
    pg.mouse.move(400, 500)
    pg.evaluate(WATCH, SHOW)
    pg.evaluate(f"document.getElementById('{door}').click()")
    pg.wait_for_function("!document.querySelector('.deck.editing')")


def _seen(pg):
    return [s for _, s in pg.evaluate("window.__seen")]


def _tab(pg, t):
    pg.evaluate(f"document.getElementById('rbn-tab-{t}').click()")
    pg.wait_for_timeout(350)


def _slides(pg):
    return pg.evaluate("SemApp.deckPres().slides.map(s=>[s.adv||0,s.advb||0,"
                       "s.advc||0])")


def test_slide_timing_is_on_the_animation_tab_and_undone(open_deck):
    pg = open_deck(_deck())
    pg.evaluate("SemApp.deckGo(0)")
    _tab(pg, "animation")
    assert pg.evaluate("document.querySelector('.rbn-adv').offsetParent"
                       "!==null")
    pg.fill("#adv-s", "5")
    pg.keyboard.press("Enter")
    pg.fill("#adv-b", "2.25")
    pg.keyboard.press("Enter")
    pg.click("#adv-click")
    pg.wait_for_timeout(200)
    assert _slides(pg)[0] == [5, 2.3, 1]         # tenths, as they are kept
    assert pg.evaluate("document.getElementById('adv-click')"
                       ".getAttribute('aria-pressed')") == "false"
    pg.click("#adv-scope")
    pg.wait_for_timeout(250)
    rows = pg.evaluate("[...document.querySelectorAll('#adv-scope-menu button"
                       "')].map(b=>b.textContent.trim())")
    assert rows == ["Every slide", "Choose slides"]
    pg.evaluate("document.querySelector('#adv-scope-menu button').click()")
    pg.wait_for_timeout(200)
    assert _slides(pg) == [[5, 2.3, 1]] * 3
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert _slides(pg) == [[5, 2.3, 1], [0, 0, 0], [0, 0, 0]]
    # the next slide has no clicks to time, and says its own time
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(300)
    assert pg.evaluate("[document.getElementById('adv-s').value,"
                       "document.getElementById('adv-b').disabled]"
                       ) == ["", True]
    pg.evaluate("SemApp.deckGo(0)")
    pg.fill("#adv-s", "")
    pg.keyboard.press("Enter")
    assert _slides(pg)[0] == [0, 2.3, 1]
    # kept in the file, and read back
    back = pg.evaluate("window.SemDeckParse(window.SemDeckFileHtml())"
                       ".presentations[0].slides[0]")
    assert back["advb"] == 2.3 and back["advc"] == 1 and "adv" not in back


def test_a_timed_slide_takes_its_clicks_and_moves_on(open_deck):
    pg = open_deck(_deck(advb=0.8, adv=1.2))
    _present(pg)
    pg.wait_for_timeout(5200)
    got = pg.evaluate("window.__seen")
    assert [s for _, s in got] == ["One", "First One", "First One Second",
                                   "Two"], got
    t = [x for x, _ in got]
    assert 0.6 <= t[1] - t[0] <= 1.5, t
    assert 0.6 <= t[2] - t[1] <= 1.3, t
    assert 1.0 <= t[3] - t[2] <= 1.7, t
    # a slide with no time waits; a key steps as it always did
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(400)
    assert _seen(pg)[-1] == "Three"
    # Home starts the first slide over: its clicks to come, and its times
    pg.keyboard.press("Home")
    pg.wait_for_timeout(300)
    assert _seen(pg)[-1] == "One"
    pg.wait_for_timeout(3400)
    assert _seen(pg)[-4:] == ["One", "First One", "First One Second", "Two"]
    # back a click on a timed slide: its time starts again
    pg.keyboard.press("ArrowLeft")
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(300)
    assert _seen(pg)[-1] == "First One"
    pg.wait_for_timeout(3000)
    assert _seen(pg)[-2:] == ["First One Second", "Two"]


def test_the_times_are_held_with_the_screen_black_and_by_s(open_deck):
    pg = open_deck(_deck(advb=0.8, adv=0.8))
    _present(pg)
    pg.wait_for_timeout(300)
    pg.keyboard.press("b")                   # black: no time runs
    pg.wait_for_timeout(1600)
    assert _seen(pg) == ["One"]
    pg.keyboard.press("b")
    pg.wait_for_timeout(1000)
    assert _seen(pg) == ["One", "First One"]
    pg.keyboard.press("s")
    pg.wait_for_timeout(1500)
    assert _seen(pg) == ["One", "First One"]
    pg.keyboard.press("s")
    pg.wait_for_timeout(2400)
    assert _seen(pg)[-1] == "Two"
    # a show with no times has no use for S
    pg.evaluate("SemApp.deckPres().slides.forEach(s=>{delete s.adv;"
                "delete s.advb;})")
    pg.keyboard.press("s")
    assert pg.evaluate("document.querySelector('#talk-hold .tk-state')"
                       ".textContent") == "Running"


def test_a_show_that_runs_by_itself_goes_round(open_deck):
    pg = open_deck(_deck())
    _tab(pg, "present")
    pg.click("#pr-loop-caret")
    pg.wait_for_timeout(250)
    assert pg.evaluate("[document.getElementById('pr-loop-s').value,"
                       "document.getElementById('pr-loop-b').value]"
                       ) == ["10", "3"]
    # 3 + 3 + 10 on the first slide, 10 on each of the others
    assert pg.evaluate("document.getElementById('pr-loop-once').textContent"
                       ) == "Once through takes 36 s"
    pg.fill("#pr-loop-s", "1")
    pg.keyboard.press("Tab")
    pg.fill("#pr-loop-b", "0.6")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    pg.click("#pr-loop")
    pg.wait_for_timeout(250)
    assert pg.evaluate("SemApp.deckPres().auto") == {"on": 1, "s": 1,
                                                     "b": 0.6}
    assert pg.evaluate("document.getElementById('pr-loop')"
                       ".getAttribute('aria-pressed')") == "true"
    assert pg.evaluate("document.getElementById('pl-auto')"
                       ".getAttribute('aria-pressed')") == "true"
    _present(pg)
    pg.wait_for_timeout(7500)
    once = ["One", "First One", "First One Second", "Two", "Three"]
    assert _seen(pg)[:6] == once + ["One"], _seen(pg)   # round, from the start
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        pg.screenshot(path=str(Path(os.environ["JUNOVIEW_SHOT_DIR"])
                               / "by-itself.png"))
    # somebody at the screen: the times stop, and nothing is said on it
    pg.mouse.move(500, 400)
    pg.mouse.move(560, 440)
    pg.wait_for_timeout(300)
    n = len(_seen(pg))
    pg.wait_for_timeout(2600)
    assert len(_seen(pg)) == n
    assert pg.evaluate("document.getElementById('deck-toast').hidden")
    # ...and what they press does what it does
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(300)
    assert len(_seen(pg)) == n + 1
    pg.wait_for_timeout(1500)
    assert len(_seen(pg)) == n + 1
    # S, twice: paused, and running again now
    pg.keyboard.press("s")
    pg.keyboard.press("s")
    pg.wait_for_timeout(2200)
    assert len(_seen(pg)) > n + 1
    # the Talk panel: not by itself, for this show only
    pg.evaluate("document.getElementById('talk-auto').click()")
    assert pg.evaluate("document.querySelector('#talk-auto .tk-state')"
                       ".textContent") == "Off"
    pg.wait_for_timeout(300)
    n = len(_seen(pg))
    pg.wait_for_timeout(2500)
    assert len(_seen(pg)) == n
    assert pg.evaluate("SemApp.deckPres().auto.on") == 1
    pg.evaluate("document.getElementById('deck-exit').click()")
    pg.wait_for_timeout(500)
    pg.keyboard.press("Control+z")           # Run by itself is a step
    pg.wait_for_timeout(300)
    assert not pg.evaluate("(SemApp.deckPres().auto||{}).on||0")


def test_the_presenter_window_counts_down_and_its_pause_holds(open_deck):
    pg = open_deck(_deck(adv=3, advb=3))
    with pg.context.expect_page() as pw:
        pg.evaluate("document.getElementById('pr-presenter').click()")
    win = pw.value
    win.wait_for_selector("#jvp-adv", state="attached")
    _present(pg)
    pg.wait_for_timeout(900)
    say = "document.getElementById('jvp-adv').textContent"
    assert win.evaluate(say).startswith("next click in ")
    win.evaluate("document.getElementById('jvp-pause').click()")
    pg.wait_for_timeout(700)
    assert win.evaluate(say) == "timing paused"
    pg.wait_for_timeout(3500)
    assert _seen(pg) == ["One"]
    win.evaluate("document.getElementById('jvp-pause').click()")
    pg.wait_for_timeout(3200)
    assert _seen(pg) == ["One", "First One"]
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(700)
    assert win.evaluate(say).startswith("moves on in ")
    # a slide with no time says nothing
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(700)
    assert win.evaluate(say) == ""
    win.close()


def test_a_press_does_not_move_on_a_slide_told_not_to(open_deck):
    pg = open_deck(_deck(advc=1))
    _present(pg)
    pg.wait_for_timeout(600)
    for _ in range(4):
        pg.mouse.click(640, 560)
        pg.wait_for_timeout(250)
    # its two clicks it takes; the slide it does not
    assert _seen(pg) == ["One", "First One", "First One Second"]
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(400)
    assert _seen(pg)[-1] == "Two"
    pg.mouse.click(640, 560)
    pg.wait_for_timeout(400)
    assert _seen(pg)[-1] == "Three"


def test_the_exported_page_runs_by_itself(open_deck, tmp_path):
    pg = open_deck(_deck(adv=1.4, advb=0.7))
    pg.evaluate("SemApp.deckPres().auto={on:1,s:0.9}")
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
                       "a.dataset.jvF-b.dataset.jvF).map("
                       "e=>e.getAttribute('data-jv-w'))"
                       ) == ["0.7", "0.7", "1.4", "0.9", "0.9"]
    p2.evaluate(WATCH, "#jv-show")
    p2.evaluate("document.getElementById('jv-present').click()")
    p2.wait_for_timeout(6600)
    once = ["One", "First One", "First One Second", "Two", "Three"]
    assert _seen(p2)[:6] == once + ["One"], _seen(p2)
    p2.mouse.move(300, 300)
    p2.mouse.move(380, 340)
    p2.wait_for_timeout(300)
    n = len(_seen(p2))
    p2.wait_for_timeout(2200)
    assert len(_seen(p2)) == n               # somebody is at the screen
    p2.keyboard.press("s")
    p2.keyboard.press("s")
    p2.wait_for_timeout(2400)
    assert len(_seen(p2)) > n
    assert errs == [], errs


def test_the_pptx_has_powerpoints_times_and_they_come_back(open_deck):
    pg = open_deck(_deck(adv=4, advb=2, advc=1))
    pg.evaluate("SemApp.deckPres().auto={on:1,s:7}")
    pg.context.route("**/api/export", lambda r: r.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"ok": True, "path": "/nonexistent/x.pptx",
                         "name": "x.pptx", "folder": "Downloads"})))
    b64 = pg.evaluate("""async () => {
      const r = await window.SemDeckPptx();
      const u = new Uint8Array(await r.blob.arrayBuffer());
      let s = '';
      for (let i = 0; i < u.length; i += 0x8000)
        s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
      return btoa(s);}""")
    data = base64.b64decode(b64)
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        (Path(os.environ["JUNOVIEW_SHOT_DIR"]) / "times.pptx"
         ).write_bytes(data)
    z = zipfile.ZipFile(io.BytesIO(data))
    one = z.read("ppt/slides/slide1.xml").decode()
    # 2 s to each of two clicks and 4 s more, from the slide's start
    assert 'advClick="0" advTm="8000"' in one
    assert 'evt="onBegin"' in one and 'delay="4000"' in one
    assert "mediacall" not in one
    assert 'advTm="7000"' in z.read("ppt/slides/slide2.xml").decode()
    assert 'loop="1"' in z.read("ppt/presProps.xml").decode()
    spec = read_pptx(data, "x.pptx")["spec"]
    s = spec["slides"]
    assert (s[0]["adv"], s[0]["advb"], s[0]["advc"]) == (4, 2, 1)
    assert [i.get("animStep") for i in s[0]["items"]
            if i.get("animStep") is not None] == [0, 1]
    assert s[1]["adv"] == 7 and spec["loop"] is True
