"""Three places where the normal thing did nothing: the keystroke, the
clock and the gesture a person tries first.
"""

from __future__ import annotations


def test_the_browser_is_offered_as_a_temporary_answer(out):
    """The question a new file asks offers the browser as a temporary
    answer, since it is the only destination that can lose your work, yet it
    is still a fair answer from somebody who just wants to start.

    The label carries the provisional, the note carries the warning, and
    the row is marked so it does not look like the two that keep a file.
    Amber and not red, because choosing it is reasonable and nothing is
    broken."""
    assert "    l.push(['browser','This browser, for now'," in out
    assert "      'Lost if you clear your browsing data']);" in out
    assert "l.className='nf-opt'+(o[0]==='browser'?' sa-warn':'');" in out
    assert ".nf-opt.sa-warn .sa-t{color:var(--warning);}" in out
    # the two that do keep a file are not marked ("In the notebooks'
    # folder": a project is the file tree)
    assert "l.push(['project','In the notebooks\\u2019 folder'," in out


def test_ctrl_p_prints_the_deck_not_the_editor(out):
    """PDF is this product's most-used way out, and Ctrl+P went to the
    browser -- which prints the EDITOR: the ribbon, the strip, the panes
    and whichever single slide was on the stage. printDeck builds the
    real print root (every slide at the page's true size, crop marks,
    the background forced through print-color-adjust in both spellings)
    and File > Print already called it."""
    assert ("    else if((e.ctrlKey||e.metaKey)&&(e.key==='p'||e.key==='P')\n"
            "            &&!deckEl.hidden){") in out
    # a notes page prints its notes, as its own File > Print does
    assert ("      else if(jnUp()) jnPrint();\n"
            "      else printDeck();") in out
    # guarded on the deck: Ctrl+P over the notebook still prints the
    # notebook, which is the right answer there
    assert "&&!deckEl.hidden){" in out


def test_the_presenter_clock_starts_when_the_talk_does(out):
    """presStart was set when the presenter window opened, so the
    elapsed time already included however long you spent dragging that
    window onto the second screen and lining it up. The behind/ahead
    badge reads straight off it."""
    assert "  function presTimerStart(){" in out
    assert "    presStart=Date.now();presPaused=0;presPauseAt=0;" in out
    # called from the one place that knows a talk has begun
    assert ("      toastAway();docToastAway();\n      rehStart();") in out
    assert "      if(typeof presTimerStart==='function') presTimerStart();" in out
    # opening the window does not start the clock on its own
    assert ("    if(!presStart&&typeof rehOn!=='undefined'&&rehOn) "
            "presStart=Date.now();") in out


def test_an_image_dropped_on_a_slide_lands_on_the_slide(out):
    """The window drop handler filtered to decks and to SRC_RE sources,
    so a PNG matched neither: the full-window "Drop .ipynb files" sheet
    appeared, went away, and the file was discarded in silence.

    Driven on a web build: an image/png dropped with the editor open
    takes the slide's image count from 0 to 1. On a rendered export the
    handler is not wired at all (it sits behind
    `APP.mode==='app'||APP.mode==='web'`), which is correct -- there is
    nothing to open there.
    """
    # (with the drop's event, to aim at an empty picture spot under it)
    assert "  window.SemApp.deckDropImage=function(file,e){" in out
    # only while the editor is up: on the notebook view an image still
    # has nowhere to go, and saying nothing there is at least honest
    assert "    if(deckEl.hidden||mode!=='edit') return false;" in out
    assert "      var imgs=files.filter(function(f){" in out
    assert ("      if(APP.deckDropImage)\n        imgs.forEach(function(f){"
            "if(APP.deckDropImage(f,e)) took++;});") in out
    # ...and it does not fall through to the notebook parsers after, once
    # the clips and the text files of the same drop are on the slide too
    assert "took++;});\n      if(took) return;" in out
