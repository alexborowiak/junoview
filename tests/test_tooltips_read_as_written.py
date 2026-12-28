"""A tooltip reads as one sentence.

The tooltip bubble is white-space:pre-line, for tips that deliberately
contain a line break. A tip that runs onto a second source line in the
markup must not break there, so a break followed by the markup's
indentation is read as a wrap.
"""

from __future__ import annotations

import re

import pytest

from helpers_js import lift_fn, run_json
from junoview import assets

WRAP = re.compile(r"\n[ \t]+")


def test_the_tip_takes_a_source_wrap_for_a_space():
    js = assets.load("js/app.js")
    assert ("      var tt=(t.getAttribute('title')||'')"
            ".replace(/\\n[ \\t]+/g,' ').trim();") in js
    css = assets.load("css/app.css")
    # the bubble still keeps a break code asks for
    assert "white-space:pre-line;" in css.split(".apptip{")[1].split("}")[0]


def test_no_tip_in_the_markup_breaks_mid_sentence():
    for name in ("html/deck.html", "html/page.html", "html/shell.html"):
        html = assets.load(name)
        for m in re.finditer(r'\btitle="([^"]*)"', html):
            shown = WRAP.sub(" ", m.group(1))
            assert "\n" not in shown, (name, m.group(1)[:80])


def test_a_tip_that_only_repeats_its_button_is_not_shown():
    js = assets.load("js/app.js")
    got = run_json(
        lift_fn(js, "cardLinkName") + "\n" + lift_fn(js, "tipRepeats")
        + """
console.log(JSON.stringify([
  tipRepeats('Title + text','Title + text'),
  tipRepeats('\u201cwork-and-future\u201d','work-and-future'),
  tipRepeats('a. b. c.','a.b.c.'),
  tipRepeats('Add slides from your other presentations','Reuse slides'),
  tipRepeats('Zoom in (+)','+'),
  tipRepeats('\u25be','\u2212')]));""")
    if got is None:
        pytest.skip("no JavaScript engine here")
    assert got == [True, True, True, False, False, False]
    # what is cut short on the control is still told in full
    tip = js.split("tipRepeats(tip,t.innerText)")[1].split("tip='';")[0]
    assert "return cutName(x);" in tip
