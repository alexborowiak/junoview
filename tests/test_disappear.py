"""Disappear has a button, and leaving is an effect.

An object can go on the click another arrives, which is what replacing a
picture is. The effect gallery offers a way to leave as well as the ways to
arrive: the button arms it ("Leaves on click 1"), the caret lists "Stays"
and "Goes on one more click at the end", and in playback the first click
leaves the object on screen fading (.an-anim-out) while the second drops
it, on the same slide, three items to two.
"""

from __future__ import annotations

from junoview import assets


def test_the_door_is_on_the_animation_tab():
    html = assets.deck_html()
    assert '<span class="rbn-grp rbn-exit" data-tab="animation"' in html
    # named for the choice, with a label that does not repeat the word
    assert '<span class="rbn-lab">Exit</span>' in html
    # a tall tile, its readout inside it
    assert '<button class="fx-tile big-tile" id="anim-out"' in html
    # the tile says Disappear, the word people look for. The label is Exit
    # and the readout says when, so the word is not said twice with nothing
    # saying when.
    assert '<span>Disappear</span>' in html
    assert '<span>Send it away</span>' not in html
    for cid in ("anim-outwrap", "anim-out", "anim-out-caret",
                "anim-out-say"):
        assert f'id="{cid}"' in html, cid


def test_the_button_is_the_common_case_and_the_caret_the_rest(out):
    assert "  function animOutBoot(){" in out
    assert "  animOutBoot();" in out
    # a press sends it away on a click of its own, or lets it stay
    assert "      animOutSet(animOut(a)!=null?'none':'fade');" in out
    # the caret has how, and when
    assert "      e.stopPropagation();fxpOpen(c,true);});" in out
    # the clicks it can go on are every arrival, a bullet on a click of its
    # own included, read off the list of clicks
    assert "    var ac=arrivalClicks(s,sel[0].i,'out'),a=sel[0].a;" in out
    assert "When '+" in out and "arrives" in out


def test_the_ribbon_does_not_report_the_state_it_had_before_the_click(out):
    """refresh() re-runs the ribbon's sync on a selection change, and
    pressing a button is not one -- so the button read as off until you
    clicked the object again (caught by driving it)."""
    assert "    fxpDone();\n    if(t!=='none') fxpPlay(true);" in out
    assert "animOutSync();" in out
    assert "  function animOutSync(){" in out
    assert "    if(b) b.setAttribute('aria-pressed',(now!=null).toString());" in out
    assert "      say.textContent=now==null?'never'" in out


def test_leaving_is_an_effect_not_a_cut(out):
    """The stop it goes on keeps the element so the exit can play."""
    assert "    return revealCount>sp+1;" in out
    assert "  function animGoing(s,a){" in out
    assert "    return revealCount===sp+1;" in out
    assert ("        if(mode==='view'&&animGoing(s,ba)){\n"
            "          if(typeof fxOut==='function') fxOut(el,ba);") in out
    css = assets.deck_css()
    # a plain exit is the fade in, backwards; from its own opacity, which
    # the keyframe leaves out
    assert "@keyframes anIn-fade{from{opacity:0}}" in css
    assert (".an-anim-out{animation:anIn-fade .3s ease reverse forwards;\n"
            "  pointer-events:none;}") in css
    assert ("@media (prefers-reduced-motion: reduce){\n"
            "  .an-anim-out:not(.an-pv,.story-play *)"
            "{opacity:0!important;}}") in css


def test_a_slide_whose_only_animation_is_an_exit_still_builds(out):
    """The reveal pass ran only when something had an entrance."""
    assert ("    if(s.annots&&s.annots.some(function(a){\n"
            "      return a&&(a.anim||animOut(a)!=null||a.paths\n"
            "        ||(typeof animFocus==='function'&&animFocus(a)));})){") in out
    # ...and an exit has always claimed a stop of its own
    assert ("      var o=animOut(a);\n"
            "      if(o!=null&&!(o in seen)) seen[o]=1;") in out
