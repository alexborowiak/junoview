# ruff: noqa: F811
"""One slide's narration recorded from the Notes pane, and narration listed
in the .pptx export, in a browser.

The microphone is stood in for by a tone from an AudioContext.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE}]},
    {"layout": "blank", "sid": "s1", "annots": []}]

SLIDES = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides")

TONE_MIC = """()=>{navigator.mediaDevices.getUserMedia=async function(){
  const ac=new AudioContext(),o=ac.createOscillator(),
    d=ac.createMediaStreamDestination();
  o.connect(d);o.start();return d.stream;};}"""


def narr_button(pg, words):
    pg.evaluate("(w)=>[...document.querySelectorAll('#np-narr button')]"
                ".find(b=>b.textContent.trim().indexOf(w)===0).click()", words)


def test_record_this_slide_and_keep_it(open_deck):
    pg = open_deck(DECK)
    pg.evaluate(TONE_MIC)
    pg.evaluate("document.getElementById('hm-notes').click()")
    pg.wait_for_selector("#np-narr button")
    assert "No narration" in pg.evaluate(
        "document.getElementById('np-narr').textContent")
    narr_button(pg, "Record this slide")
    # it says Recording only once the recorder has begun
    pg.wait_for_function("document.getElementById('np-narr').textContent"
                         ".indexOf('Recording')>=0", timeout=15000)
    pg.wait_for_timeout(3000)
    narr_button(pg, "Stop and keep")
    pg.wait_for_function("document.getElementById('np-narr').textContent"
                         ".indexOf('Narration')>=0", timeout=8000)
    s = pg.evaluate(SLIDES)
    # as long as its voice: the 3 s, and what a slow machine adds
    assert s[0].get("narr") and 2.8 <= s[0]["narr"]["dur"] <= 4.5
    assert "narr" not in s[1]
    # and again: the take is replaced, not added
    narr_button(pg, "Record again")
    pg.wait_for_timeout(1800)
    narr_button(pg, "Cancel")
    pg.wait_for_timeout(600)
    assert pg.evaluate(SLIDES)[0]["narr"] == s[0]["narr"]   # cancel keeps it


def test_the_narration_travels_into_the_pptx(open_deck):
    from test_export_a_range_of_slides_in_a_browser import some_pptx
    pg = open_deck(DECK)
    pg.evaluate(TONE_MIC)
    pg.evaluate("document.getElementById('hm-notes').click()")
    pg.wait_for_selector("#np-narr button")
    narr_button(pg, "Record this slide")
    pg.wait_for_function("document.getElementById('np-narr').textContent"
                         ".indexOf('Recording')>=0", timeout=15000)
    pg.wait_for_timeout(2000)
    narr_button(pg, "Stop and keep")
    pg.wait_for_function("document.getElementById('np-narr').textContent"
                         ".indexOf('Narration')>=0", timeout=8000)
    z = some_pptx(pg, "1")
    names = z.namelist()
    assert any(n.startswith("ppt/media/") and n.endswith(
        (".weba", ".m4a", ".ogg")) for n in names), names
    assert "audioFile" in z.read("ppt/slides/slide1.xml").decode("utf-8")
