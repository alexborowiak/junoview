"""Every row of the animation pane moves, and Remove takes only the
animation.

Every row has Earlier and Later. Remove is on the row where the thing
arrives, not on page rows or bullet rows, and says what stayed. A bullet
move works for lines typed with Shift+Enter (runs between <br>s inside
one block). Every row can be dragged onto its siblings: a build onto
another click, a flip book's page between two clicks, a bullet through
its text.

Dragging click 2's build below click 3 reorders them, dragging "delta"
above "bravo" moves the words, and Remove on a build row leaves the box
on the slide and says so.
"""

from __future__ import annotations


def test_remove_lives_on_the_arrival_row_only_and_says_what_stayed(out):
    fn = out.split("    function removeAnim(i){")[1].split("\n    }")[0]
    # and with it the move that brings the thing in (animGoes)
    assert "      animGoes(a);" in fn
    assert "  function animGoes(a){\n    delete a.anim;\n" in out
    assert ("      toast('Animation removed');") in fn
    # Remove is on the row where the thing arrives (its first piece, for a
    # box in pieces) and nowhere else
    assert ("          else if(first) acts.push(['\\u2715 Remove','The "
            "object stays on the slide',") in out
    for gone in ("function dropPage(", "Take this bullet out of the text",
                 "function pieceEdit("):
        assert gone not in out, gone


def test_a_page_and_a_bullet_move_through_time(out):
    """A page and a bullet move through time like any other row.

    A bullet row moves in time and its words stay where they were typed,
    so bullets are not locked inside their box's block of clicks. A flip
    book's page row moves the same way, so a page can go between two
    bullets."""
    assert "    function movePage(" not in out
    assert "    function pieceMove(" not in out
    # Earlier / Later step one thing one place along the list of clicks
    assert "      function moveActs(c,x){" in out
    # (with what it turns into straight after, when it arrives: tlMoveRun)
    assert ("        var up=alone&&c<=0?tl"
            ":tlMoveRun(tl,c,x,alone?c-1:c,'before'),") in out
    # ...and one button says whether it shares the click above
    assert "          function(){rewrite(tlMove(tl,c,x,c-1,'with'));}," in out
    # one that would leave the list as it is cannot be pressed
    assert "      function same(l,was){" in out
    assert "          c<=0||same(tlMove(tl,c,x,c-1,'with'))];" in out


def test_every_row_drags_before_after_or_onto_another(out):
    assert "      var drag=null;" in out
    assert "          r.draggable=true;" in out
    assert "      function dropHow(r,target,e){" in out
    # the top of a row is before it, the bottom after, the middle onto
    # its click -- the same click, which is how a photo joins its bullet
    assert "        return f<.3?'before':(f>.7?'after':'with');" in out
    assert "          rewrite(tlMoveRun(tl,d.c,d.x,t.c,how));" in out
    # a page of a run goes before or after a click, never onto one and
    # never within its own run
    assert ("        if(target.split!=null&&(drag.split===target.split)) "
            "return '';") in out
    assert "          return f<.5?'before':'after';" in out
    assert ".anim-step.drop-above{box-shadow:0 -3px 0 0 var(--cyan);}" in out
    assert ".anim-step.drop-with{box-shadow:inset 0 0 0 2px var(--cyan);" in out
