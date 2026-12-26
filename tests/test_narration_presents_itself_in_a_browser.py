# ruff: noqa: F811
"""A narration recorded with its clicks, played back, in a browser.

Driven: Present > Narrate on a slide with two builds, two clicks and a move
to the next slide while the stand-in microphone (a tone from an AudioContext)
records; End show and Keep. The kept takes carry their clicks. Then the show
is started again and left alone: the builds arrive on their own at their
recorded times, and the next slide follows when the first slide's voice ends.
A press of the presenter's own key on a speaking slide takes it back. The
exported web page has Play with narration beside Present.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import time
from pathlib import Path

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 75, "y": 10, "w": 10, "h": 17, "src": SQUARE},
        {"k": "text", "x": 8, "y": 8, "w": 60, "text": "Always here"},
        {"k": "text", "x": 8, "y": 30, "w": 60, "text": "First click",
         "anim": {"type": "appear", "order": 0}},
        {"k": "text", "x": 8, "y": 50, "w": 60, "text": "Second click",
         "anim": {"type": "appear", "order": 1}}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "text", "x": 8, "y": 8, "w": 60, "text": "Last slide"}]},
]

SLIDES = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides")

TONE_MIC = """()=>{navigator.mediaDevices.getUserMedia=async function(){
  const ac=new AudioContext(),o=ac.createOscillator(),
    d=ac.createMediaStreamDestination();
  o.connect(d);o.start();return d.stream;};}"""

# the words on the show's stage that can be seen now
SEEN = """(()=>{const o=[];
  document.querySelectorAll('#deck .deck-stage .an-text').forEach(e=>{
    const t=e.textContent.trim();if(!t) return;
    const cs=getComputedStyle(e);
    if(cs.visibility!=='hidden'&&cs.opacity!=='0'
       &&e.getClientRects().length) o.push(t);});
  return o.sort();})()"""


def _record(pg):
    pg.evaluate(TONE_MIC)
    pg.evaluate("SemApp.deckGo(0)")
    pg.evaluate("document.getElementById('pr-narrate').click()")
    # the bar says Recording once the recorder has begun
    pg.wait_for_function("(document.querySelector('.jv-recbar .rec-t')||{})"
                         ".textContent?.indexOf('Recording')===0",
                         timeout=15000)
    pg.wait_for_timeout(1800)
    pg.keyboard.press("ArrowRight")          # First click, at ~1.8 s
    pg.wait_for_timeout(1000)
    pg.keyboard.press("ArrowRight")          # Second click, at ~2.8 s
    pg.wait_for_timeout(1000)
    pg.keyboard.press("ArrowRight")          # on to the last slide, ~3.8 s
    pg.wait_for_timeout(2000)
    pg.evaluate("document.querySelector('.jv-recbar .rec-end').click()")
    pg.wait_for_selector("#ask-ok", state="visible", timeout=8000)
    what = pg.evaluate("document.getElementById('ask-dlg').textContent")
    pg.evaluate("document.getElementById('ask-ok').click()")
    pg.wait_for_function(SLIDES + "[1].narr", timeout=8000)
    return what


def test_record_the_clicks_and_watch_it_present_itself(open_deck):
    pg = open_deck(DECK)
    what = _record(pg)
    assert "2 slides" in what and "2 clicks" in what
    s = pg.evaluate(SLIDES)
    c0 = s[0]["narr"]["clk"]
    assert [k for _, k in c0] == [1, 2]
    # on the voice's clock: 1.8 s after its recorder began
    assert 1.4 <= c0[0][0] <= 2.6 and 0.6 <= c0[1][0] - c0[0][0] <= 1.6
    assert 2.2 <= s[0]["narr"]["dur"] <= 4.8
    assert s[1]["narr"]["clk"] == []         # moves on by itself, no clicks
    # the Notes pane and the strip say so
    pg.evaluate("SemApp.deckGo(0)")
    pg.evaluate("document.getElementById('hm-notes').click()")
    pg.wait_for_selector("#np-narr .np-narr-lab")
    assert "2 clicks" in pg.evaluate(
        "document.querySelector('#np-narr .np-narr-lab').textContent")
    # ...and now the show, left alone (the voices it plays are kept, to
    # ask how long the first one is)
    pg.evaluate("""()=>{const p=HTMLMediaElement.prototype.play;
      window.__voices=[];HTMLMediaElement.prototype.play=function(){
        if(window.__voices.indexOf(this)<0) window.__voices.push(this);
        return p.apply(this,arguments);};}""")
    pg.evaluate("SemApp.deckGo(0)")
    pg.keyboard.press("F5")
    pg.wait_for_function("document.body.classList.contains('presenting')"
                         "||!!document.querySelector('#deck.view, .deck.view')"
                         "||document.querySelector('#deck .deck-stage')",
                         timeout=8000)
    t0 = time.monotonic()
    pg.wait_for_timeout(300)
    early = pg.evaluate(SEEN)
    pg.wait_for_function(
        "(" + SEEN + ").indexOf('First click')>=0", timeout=6000)
    t_first = time.monotonic() - t0
    # the take is as long as its voice: its clock began when the recorder
    # did, not a second before
    voice = pg.evaluate("window.__voices[0].duration")
    assert abs(voice - s[0]["narr"]["dur"]) <= 0.35, (voice, s[0]["narr"])
    pg.wait_for_function(
        "(" + SEEN + ").indexOf('Second click')>=0", timeout=6000)
    t_second = time.monotonic() - t0
    pg.wait_for_function(
        "(" + SEEN + ").indexOf('Last slide')>=0", timeout=8000)
    t_last = time.monotonic() - t0
    assert early == ["Always here"]
    assert t_first < t_second < t_last
    assert t_second - t_first > 0.4
    # the Talk panel has the recorded clicks' switch
    pg.evaluate("document.getElementById('talkbtn').click()")
    assert pg.evaluate("!document.getElementById('tk-nclk').hidden")
    assert "Playing" in pg.evaluate(
        "document.getElementById('talk-nclk').textContent")


def test_the_presenters_own_key_takes_the_slide_back(open_deck):
    pg = open_deck(DECK)
    _record(pg)
    pg.evaluate("SemApp.deckGo(0)")
    pg.keyboard.press("F5")
    pg.wait_for_timeout(500)
    pg.keyboard.press("ArrowRight")          # yours: First click, now
    pg.wait_for_timeout(300)
    assert "First click" in pg.evaluate(SEEN)
    pg.wait_for_timeout(5200)                # past the voice's end
    seen = pg.evaluate(SEEN)
    # nothing more happened by itself: still the first slide, one click
    assert "Last slide" not in seen and "Second click" not in seen


def test_the_exported_page_has_play_with_narration(open_deck):
    pg = open_deck(DECK)
    _record(pg)
    pg.keyboard.press("Escape")
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    html = Path(dl.value.path()).read_text(encoding="utf-8")
    assert "Play with narration" in html
    assert '"clk":[[' in html
    dst = Path(dl.value.path()).with_suffix(".html")
    dst.write_text(html, encoding="utf-8")
    p2 = pg.context.new_page()
    errs: list = []
    p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.set_viewport_size({"width": 1100, "height": 700})
    p2.goto(dst.as_uri())
    p2.wait_for_timeout(1200)
    btn = p2.evaluate("""(()=>{const a=document.getElementById('jv-present')
      .getBoundingClientRect(),b=document.getElementById('jv-narrate')
      .getBoundingClientRect();return [b.right<=a.left,Math.abs(a.top-b.top),
      document.getElementById('jv-narrate').textContent.trim(),
      !!document.querySelector('#jv-narrate svg')];})()""")
    assert btn[0] and btn[1] < 2 and btn[2] == "Play with narration" \
        and btn[3]
    p2.click("#jv-narrate")
    p2.wait_for_selector("#jv-show")
    num = "document.querySelector('#jv-show .jv-num').textContent"
    p2.wait_for_function(num + ".indexOf('click 1 of 2')>=0", timeout=6000)
    p2.wait_for_function(num + ".indexOf('click 2 of 2')>=0", timeout=6000)
    p2.wait_for_function(num + ".indexOf('2 / 2')===0", timeout=8000)
    assert not errs, errs
