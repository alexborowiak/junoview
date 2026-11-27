"""The default look is not a difference.

Every template-born box carries align:'left' and bg:0, and a style that
says nothing about either means "the default": left, transparent.
stdMatchesStyle must read both that way, so a poster fresh from its
template, or a deck built from the Title + text layout, does not report its
headings as no longer matching the style. A style that asks for a ground
still catches a box that lost it.

Checked: the 3-column poster template and three Title + text slides both
standardise to no named findings.
"""

from __future__ import annotations


def _diffs(out):
    return out.split("  function stdDiffs(a,d){")[1].split("\n  }")[0]


def test_left_is_the_default_alignment(out):
    fn = _diffs(out)
    assert ("    if((a.align||'left')!==(d.align||'left')) out.push('align');"
            in fn)
    assert "(a.align||'')!==(d.align||'')" not in fn


def test_transparent_is_transparent(out):
    fn = _diffs(out)
    assert ("    var abg=a.fp?'picture':((a.bg!==0&&a.bgc)?a.bgc:''),"
            "dbg=d.bg||'';") in fn
    assert "    if(dbg==='none') dbg='';" in fn
    # a style that asks for a ground still compares it
    assert "    if(abg!==dbg) out.push('bg');" in fn
    # the verdict is that list, empty
    assert "  function stdMatchesStyle(a,d){return !stdDiffs(a,d).length;}" \
        in out
