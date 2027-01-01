"""Layout lives on Design; Home is three things; images are per slide and
have a full-screen view.

The Design tab holds the layout controls: arrange this slide, save
layout, layouts, match slide, and copy layout to slides. The images pane
has a full-screen version, with headings that are collapsible for all
slides, and "all images" is per slide.
"""

from __future__ import annotations

import re


def _group_of(out: str, cid: str) -> str:
    """The data-tab of the ribbon group holding an id."""
    i = out.index(f'id="{cid}"')
    start = out.rfind('<span class="rbn-grp', 0, i)
    m = re.search(r'data-tab="([a-z]+)"', out[start:start + 120])
    assert m, cid
    return m.group(1)


def test_every_layout_verb_sits_on_design(out):
    for cid in ("lay-btn", "hm-lay-ideas", "hm-lay-tidy", "hm-lay-arrsave",
                "hm-lay-arrs", "hm-match", "hm-lay-give"):
        assert _group_of(out, cid) == "design", cid
    assert '<span class="rbn-lab">Layout</span>' in out
    assert '<span class="rbn-lab">Apply to other slides</span>' in out
    # one seat each: the Layouts menu is the grid alone
    for gone in ('id="lay-ideas-btn"', 'id="lay-tidy"', 'id="lay-arrs"',
                 'id="lay-masters"', 'id="lay-arrsave"', 'id="lay-give"'):
        assert gone not in out, gone
    assert "Change layout &#9662;" in out
    assert "both('#hm-lay-ideas',null,function(){openLayoutIdeas();});" in out
    assert "var hosts=['#hm-lay-tidy'].map(function(sel){" in out
    # Layout, then Apply, then the Slide group
    assert ".rbn-apply{order:1;}" in out


def test_home_is_make_do_and_keep(out):
    for cid in ("hm-newslide", "hm-dupslide", "hm-delslide",
                "hm-update", "hm-images"):        # two became one
        assert _group_of(out, cid) == "home", cid
    for lab in ("New slide", "This slide", "Keep up to date"):
        assert f'<span class="rbn-lab">{lab}</span>' in out, lab
    assert '<span class="rbn-lab">Arrange this slide</span>' not in out
    # New slide is a tall tile at the left of its strip
    assert 'class="fx-tile big-tile rbn-tall" id="hm-newslide"' in out
    # sized by the one standing-tile rule; it also wears the chosen
    # layout's name, so it is a little wider than the tile
    assert (".rbn-row>.fx-tile.rbn-tall,.rbn-row>.rbn-tall>.fx-tile{\n"
            "  height:var(--rbn-tile-h);align-self:center;}") in out
    assert "#hm-newslide.big-tile{" not in out


def test_standardise_says_what_it_does(out):
    """It is "Fix mismatched text", and a tall tile in a group of its own,
    so a narrow window folding Presentation styles does not take it too."""
    # the tile is gone; the check lives inside the Style system screen
    # (the count table, and its Check consistency button) and its hidden
    # button stays for the pane owner
    assert "<span>Fix mismatched text</span></button>" not in out
    assert '<span class="rbn-grp rbn-check" data-tab="home"' not in out
    assert '<button class="dbtn rbn-sm" id="dsg-std" hidden' in out
    assert "      +' Check consistency</button>'" in out
    assert "  function dgCounts(rail,ov,std,under){" in out
    assert "<span>Standardise</span>" not in out


def test_images_are_per_slide_in_the_pane_and_every_slide_full_screen(out):
    assert '<div class="selpane-h"><span>Images</span>' in out
    assert 'id="imgpane-all"' in out and 'id="img-ov"' in out
    assert "function imgSurvey(si){" in out
    assert "function imgRow(r,after){" in out
    assert "var rows=imgSurvey(cur);" in out
    assert "function renderImgOverview(){" in out
    assert "var d=document.createElement('details');d.className='img-sec';" in out
    assert "t.textContent=r.kind;" in out          # no "Slide 1 · Picture"
    assert "e.stopPropagation();renderImgOverview();overlayShow(all,ov);});" in out
    assert ".img-ov{position:fixed;inset:0;z-index:400;" in out
    for cid in ("img-ov-open", "img-ov-fold", "img-ov-close"):
        assert f'id="{cid}"' in out, cid
