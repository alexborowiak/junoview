"""The scrolling version of a presentation.

Driven in Chromium: every slide stacked in one scrolling overlay, scaled
to the window; the title's Fly in plays the first time its page comes into
view and stays put on the way back up.
"""

from __future__ import annotations

from junoview import assets


def test_it_is_one_fragment_with_two_doors(out):
    assert "54-scroll-show" in assets.DECK_PARTS
    assert "  scrollShowBoot();" in out
    part = assets.load("js/deck/54-scroll-show.js")
    assert "})();" not in part
    assert 'id="pl-scroll"' in out and 'id="pr-scroll"' in out
    assert "['pr-presenter','pl-presenter'],['pr-scroll','pl-scroll']," in out


def test_the_pages_are_the_export_pages_scaled_to_the_window(out):
    assert "    var root=buildPrintRoot({frames:true,nolinks:1});" in out
    # the id goes, so a later print builds its own root without deleting this
    assert "    root.removeAttribute('id');" in out
    assert "    root.classList.add('scroll-root');" in out
    assert "      var z=Math.max(0.1,Math.min(1,avail/w));" in out
    assert "      p.style.zoom=z.toFixed(4);" in out
    assert (".deck-scroll .scroll-root{position:static;left:auto;top:auto;"
            "width:auto;") in out


def test_a_page_animates_once_on_first_sight_and_then_stays(out):
    # armed: a slide that comes in on clicks begins as it is before the
    # first of them
    arm = out.split("  function scrollFramesArm(page,fr){")[1]
    assert "scrollFrameShow(page,fr[0]);" in arm.split("\n  }")[0]
    # played once: the observer lets go of a page it has played
    assert "    if(page.dataset.played) return;" in out
    assert "          scrollShowIo.unobserve(e.target);" in out
    assert "      },{root:body,threshold:0.3});" in out
    # click by click, each when what came before it is done
    play = out.split("  function scrollFramesPlay(page){")[1]
    play = play.split("\n  }\n")[0]
    assert "scrollFrameShow(page,fr[k]);" in play
    assert "scrollShowTimers.push(setTimeout(next," in play
    # what is drawn by the effects' own player is started there
    assert "$$('[data-fx]',sl).forEach(function(el){fxer().go(el);});" in play
    # a slide printed a page to a build has its own things arrive a beat
    # apart instead, in the order the presentation gives them
    assert ("      comes.push({el:el,a:a,x:x,"
            "r:orders.indexOf(a.anim.order||0)});") in out
    assert "      },c.r*SCROLL_STAGGER*1000));" in out
    # reduced motion: shown, not animated, and what left is gone, with
    # nothing pointed out any more
    assert "    if(!motionOK()){" in play
    assert "if(end){fxFinish(end);focusOver(end);}" in play
    # Esc closes, arrows step a page, both caught before the deck's keys
    assert "    document.addEventListener('keydown',scrollShowKey,true);" in out
    assert "        closeScrollShow();return;}" in out
