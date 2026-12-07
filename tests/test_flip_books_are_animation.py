"""A flip book has one big "+ Add", no dead colour control, and a page
that turns as an animation.

Driven with a three-figure book at 1700px: the tile is 72x56 and the
first control in Picture, its menu holds the three things you can do to
the contents, the Colour control and its swatch row are hidden, the
Animation tab has a Flip book group reading "3 figures - 2 clicks", and
turning a page adds the keyframe class exactly once per turn (and not on
an idle redraw).
"""

from __future__ import annotations

import re

from junoview import assets


def _row(html: str, label: str) -> str:
    fmt = html.index('<span class="et-fmt" id="et-fmt" hidden>')
    lab = html.index('<span class="rbn-lab">' + label + "</span>", fmt)
    row = html.rfind('<span class="rbn-row">', fmt, lab)
    return html[row:lab]


def test_compact_flip_book_controls_follow_info():
    html = assets.deck_html()
    # what goes into the book, then the book's pages
    ids = re.findall(r'\bid="([a-z0-9-]+)"', _row(html, "Insert"))
    assert ids == ["fmt-figures", "fmt-flip-imgs", "fmt-flip-proj"]
    ids = re.findall(r'\bid="([a-z0-9-]+)"', _row(html, "Flip book"))
    assert ids == ["fmt-flip-pages", "fmt-flip-own"]
    fmt = html.index('<span class="et-fmt" id="et-fmt" hidden>')
    assert html.index('<span class="rbn-lab">Info</span>', fmt) < \
        html.index('<span class="rbn-lab">Insert</span>', fmt) < \
        html.index('<span class="rbn-lab">Flip book</span>', fmt)
    assert 'class="dbtn etm" id="fmt-figures"' in html


def test_the_options_are_on_the_row(out):
    """The three other entry buttons stand beside the tile, not in a menu
    behind it."""
    assert "flipAddMenu" not in out
    assert "flip-add-menu" not in out
    for cid in ("fmt-flip-imgs", "fmt-flip-proj", "fmt-flip-pages",
                "fmt-flip-own"):
        assert f'id="{cid}" hidden' in out, cid
        assert f"'#{cid}':'flip'" in out, cid
    assert "    door('#fmt-figures',function(idx){startPick(idx,true);});" in out
    assert "    door('#fmt-flip-pages',function(idx){showFlipPane(true,idx);});" \
        in out
    assert "      if(pgF.own) flipRelink(bk,pgAt); else flipUnlink(bk,pgAt);" \
        in out
    # the own-object door names the page showing and which way it goes
    assert "          +(pgF.own?'Back in book':'Resize page')+'</span>';" in out


def test_a_flip_book_has_no_colour(out):
    """Nothing renders a.color for one -- applyCommon writes opacity and
    rotation and stops -- so the door did nothing at all."""
    assert ("    var hasInk=isText||isTbl||noteCell||kind==='arrow'"
            "||kind==='rect'" in out)
    assert "      ||kind==='draw';" in out
    assert "    show('#fmt-txcol-btn',hasInk);" in out
    assert "    show('#fmt-txquick',hasInk);" in out


def test_the_page_turn_is_an_animation(out):
    html = assets.deck_html()
    assert '<span class="rbn-grp rbn-flipfx rbn-compact" data-tab="animation"' \
        in html
    assert '<span class="rbn-lab">Flip book</span>' in html
    for k in ("none", "fade", "rise", "zoom"):
        assert f'id="anim-flip-{k}"' in html, k
    assert 'id="anim-flip-say"' in html
    assert "  var FLIP_FX=[['','None'],['fade','Fade'],['rise','Float up']," in out
    assert "  function flipFxBoot(){" in out
    assert "  flipFxBoot();" in out
    assert "        if(pr[0]) a.fanim=pr[0]; else delete a.fanim;" in out
    # the readout answers "how do animations work with flip books"
    assert "      say.querySelector('b').textContent=n" in out
    assert "        ?(n+' figure'+(n===1?'':'s')+', '+clicks+' click'" in out
    # ...and the group stands down with nothing to say
    assert "    if(run) run.hidden=!a;" in out
    assert "      flipFxSync();" in out


def test_the_turn_is_a_moment_not_a_diff(out):
    """The page turn is a moment, not a diff.

    flipGo calls markDirty and then renderSlide, and markDirty renders
    too, so one arrow press rebuilds the stage more than once. A
    since-the-last-render test fires on the first pass, and the second
    pass rebuilds the same node without the class."""
    assert "  var flipSeen={},flipTurn={},FTURN_MS=400;" in out
    assert "        if(flipSeen[fkey]!==at){" in out
    assert "          if(flipSeen[fkey]!=null) flipTurn[fkey]=Date.now();" in out
    assert ("        if(a.fanim&&motionOK()&&flipTurn[fkey]\n"
            "          &&(Date.now()-flipTurn[fkey])<FTURN_MS)\n"
            "          fst.className+=' fturn fturn-'+a.fanim;") in out
    css = assets.deck_css()
    for k in ("fade", "rise", "zoom"):
        assert f"@keyframes fturn-{k}{{" in css, k
        assert f".an-flipstage.fturn-{k}{{animation:fturn-{k}" in css, k
    assert ("@media (prefers-reduced-motion: reduce){\n"
            "  .an-flipstage.fturn{animation:none!important;}}") in css


def test_the_animations_list_names_the_effect(out):
    # on each page's own row, with the click it turns on: a page turn is
    # simply the next page, and the ribbon offers no effects for it
    assert "            var fx='Next';" in out
    assert ".edit-tools .rbn-grp.rbn-flipfx{display:none!important;}" in out
    # the effect word is the row's tag, nothing more
    # ...and moves between the other clicks with Earlier and Later
    assert ("              row(base+d,[[name,p.i]],fx,{sub:true,cur:cur2,\n"
            "                acts:pageActs(p.i,d-1),drag:{split:p.i,j:d-1}});"
            ) in out
