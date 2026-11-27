"""A hidden object is hidden everywhere.

Hidden means not on the slide: not while editing, not in playback, not in
print or PowerPoint, and it claims no click. (The Layers pane's eye must
not mean "out of the way while editing, still shown to the audience".)
"""

from __future__ import annotations

from junoview.notebook.deck_schema import ANNOT_COMMON


def test_the_three_render_sites_skip_a_hidden_object_in_every_mode(out):
    assert out.count("      if(a.hide) return;") >= 1
    assert ("      if(a.hide) return;                     "
            "/* hidden is hidden */") in out
    assert ("        if(a.hide) return;                   "
            "/* hidden is hidden */") in out
    assert "a.hide&&editing" not in out


def test_a_hidden_object_claims_no_click(out):
    # what it claims is read by pieceClaims, after the same gate
    assert ("      if(!a||!a.anim||a.hide) return;") in out
    assert "      pieceClaims(a).forEach(function(c){" in out
    # ...and the list of clicks every rearrangement writes skips it too
    assert ("    ((s&&s.annots)||[]).forEach(function(a,i){\n"
            "      if(!a||a.hide) return;\n"
            "      if(a.anim){\n"
            "        var cs=pieceClaims(a);") in out
    assert ("      if(a&&a.anim&&!a.hide){var o=a.anim.order||0;") in out
    assert ("      if(a&&!a.hide&&stopsFor(s,a)>0) out.push({a:a,i:i});});") in out


def test_powerpoint_leaves_it_out_too(out):
    assert ("      if(a.hide) return;") in out


def test_the_eye_says_what_it_does(out):
    assert "      eye.title=a.hide?'Show it again'" in out
    assert ("        :'Hide it: not shown while editing, presenting or in "
            "exports';") in out


def test_the_schema_says_so():
    assert "not drawn while editing, in playback, in print or in an exported .pptx" in (
        ANNOT_COMMON["hide"][1])
