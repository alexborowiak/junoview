"""Delete takes what is selected, never more.

Delete with no object selected must not delete the slide. "No object
selected" is also every moment after a click on the bare page, or with a
title slide's title selected (its 't'/'s' are not object indexes), so one
Delete there would take the whole slide without a word.
"""

from __future__ import annotations

from helpers_js import lift_fn


def _branch(out):
    return out.split("      if(e.key==='Delete'||e.key==='Backspace'){")[1] \
        .split("      /* Select everything on this slide. Without this, Ctrl+A would fa"
               "ll")[0]


def test_the_slide_goes_only_after_a_thumbnail_was_chosen(out):
    b = _branch(out)
    order = [b.index("if(selIdxs().length) deleteSel();"),
             b.index("else if((selAnnot==='t'||selAnnot==='s')&&dS){"),
             b.index("else if(slidePicked){"),
             b.index("else toast('Nothing is selected.")]
    assert order == sorted(order)
    # slides picked in the strip go together, else the one chosen
    assert "if(dPk.length) delSlides(dPk); else delSlide(cur);" in b
    # a title slide's selected title or subtitle loses its words, not
    # the slide
    assert "if(selAnnot==='t') dS.title=''; else dS.sub='';" in b


def test_choosing_a_thumbnail_sets_it_and_a_press_on_the_slide_clears_it(
        out):
    assert "  var slidePicked=false;" in out
    # the strip's row, and the thumbnail row under the slide
    assert "        slidePicked=true;" \
        in out
    assert "      slidePicked=true;" in out
    assert ("  if(stage) stage.addEventListener('mousedown',function(){\n"
            "    slidePicked=false;},true);") in out


def test_a_deleted_slide_says_so(out):
    fn = lift_fn(out, "delSlide")
    assert "var n=slideNo(i);" in fn
    assert "toast('Slide '+n+' deleted. Ctrl+Z brings it back',5000);" in fn
    # a version says which one went (delVersion, test_slide_versions.py)
    assert fn.index("if(delVersion(i)) return true;") < fn.index("n=slideNo")
    # the number is read before the slide is taken out
    assert fn.index("n=slideNo(i)") < fn.index("pres.slides.splice(i,1);")
