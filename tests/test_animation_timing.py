"""Timing on the Animation tab, and the numbers that follow it.

The tab has a default timing control like PowerPoint's, with 'With previous'
and 'on click' that can be swapped, options for animating text by sentence
or dot point, animation numbers that always show on the tab, and a clear
indication of which button is pressed.
"""

from __future__ import annotations


def test_start_is_on_click_with_previous_or_after_previous(out):
    """PowerPoint's Start box on the model this deck already has: a stop of
    its own, the previous build's click (mergeUp), or a delay, where the stop
    runs itself N seconds after the one before with no click. Disabled until
    there is a selected build to time.
    """
    for cid in ("anim-onclick", "anim-withprev", "anim-afterprev",
                "anim-delay", "anim-delaywrap", "anim-start"):
        assert f'id="{cid}"' in out, cid
    # a labelled section of the Timing button, keeping its id
    assert '<span class="tm-sec rbn-start" id="anim-start-group">' in out
    assert "function setDelay(sec){" in out
    assert "function timingState(){" in out
    assert "function timingSync(){" in out
    # the whole stop carries the delay, and a path on it
    assert "        if(sec>0) x.anim.after=sec; else delete x.anim.after;}" in out
    assert "      stopAfterSet(s,a.anim.order||0,sec);" in out
    # the three states, read off the model
    assert "mode:after?'after':(shared?'with':'click')," in out
    # nothing to be "with" on the first build
    assert "b.disabled=!st.on||(p[1]==='with'&&st.si<=0&&st.mode!=='with');" in out
    # every selection change and every commit re-reads it, through a wrapper
    # that re-judges the groups when Timing comes or goes
    assert "    function animRibbonSyncNow(){\n      timingSync();" in out
    assert "      animRibbonSyncNow();" in out
    # and the group stands down while Quick animate has the row
    assert "if(start) start.hidden=armed;" in out


def test_how_much_of_a_text_box_arrives_is_on_the_ribbon(out):
    """Text builds are on the ribbon, not only in the order pane. A text box
    with a build shows Whole box / By bullet / By sentence beside the
    timing, through the pane's own setBy.
    """
    for cid in ("anim-by", "anim-by-all", "anim-by-para", "anim-by-sent"):
        assert f'id="{cid}"' in out, cid
    assert "if(by) by.hidden=armed||!st.text;" in out
    assert "e.stopPropagation();setBy(p[1]);});" in out
    assert "by:(a.anim.by==='para'||a.anim.by==='sent')?a.anim.by:''," in out
    assert "        hl:!!a.anim.hl," in out   # includes fig/grid


def test_effect_start_sequence_and_step_behaviour_are_separate(out):
    """Entrance effect says what the object looks like; Start says when it
    runs; Text sequence says which piece owns each click; and the text-step
    mode says whether that piece is revealed or highlighted. None of those
    choices shares a misleading Timing button.
    """
    # the three are labelled sections of one Timing button: still three
    # decisions under three names, behind the one button that shows once the
    # thing has an animation. The effect gallery is "Add animation"
    for sec in ("rbn-start", "rbn-sequence", "rbn-textmode"):
        assert f'<span class="tm-sec {sec}"' in out, sec
    assert 'class="rbn-grp rbn-timing rbn-compact" id="anim-timing-group"' \
        in out
    for label in ("Add animation", "Start", "Text sequence",
                  "Each text step", "Timing"):
        assert f">{label}</span>" in out, label
    assert 'id="anim-by-reveal"' in out
    assert 'id="anim-by-hl"' in out
    # three answers: reveal, appear lit, all there and lit
    assert "function setTextMode(how){" in out
    assert "if(how==='in') an.hl=2;" in out
    assert "else if(highlight) an.hl=1; else delete an.hl;" in out


def test_the_numbers_show_whenever_the_animation_tab_is_up(out):
    """The numbers show whenever the Animation tab is up, not only while the
    order pane or Quick animate is open."""
    assert "deckEl.classList.toggle('tab-animation',t==='animation');" in out
    assert ".deck.tab-animation .an-buildno{display:flex;}" in out


def test_the_lit_chip_beats_the_theme(out):
    """The colourful theme paints every .dbtn three classes deep, which would
    beat the chosen effect's own lit state and leave it looking like its
    neighbours. The pressed state is therefore stated at five classes.

    Quick animate is in the Animation panel, where a chip is a .cfg-chip and
    its lit state is its own rule; the ribbon half of this pair governs every
    pressed button on the row."""
    assert '.rbn-row .rbn-cell .dbtn.rbn-sm[aria-pressed="true"]{' in out
    assert ".cfg-chip.on{background:var(--accent-deep,var(--cyan-deep));" in out
    # ...and the status line says what to do, not only where you are
    assert ("      :'Press what appears on click <b>'+seqNext()+'</b>';"
            ) in out
