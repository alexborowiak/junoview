"""Font and Paragraph ribbon groups, and the popover that can be closed.

Text-related controls (text styles, deck colours, style system, find
mismatched text) belong with Text, the Slides button belongs in View, and
the Text tab has a text style group (colour, fill, font, font size) and a
paragraph group (list, alignment, spacing).
"""

from __future__ import annotations

import re

from junoview import assets


def _row(html: str, label: str) -> str:
    fmt = html.index('<span class="et-fmt" id="et-fmt" hidden>')
    lab = html.index('<span class="rbn-lab">' + label + "</span>", fmt)
    return html[html.rfind('<span class="rbn-row">', fmt, lab):lab]


def test_the_presentation_style_system_is_on_home(out):
    """Styles, shared colours and consistency span more than typed text."""
    # the Style system alone stays on Home, never folded; the type
    # controls are in Text and the deck-wide ones in Design
    assert ('class="rbn-grp rbn-type rbn-stylesys" data-tab="home"') in out
    assert 'class="rbn-grp rbn-type" data-tab="design"' not in out
    assert '<span class="rbn-lab">Style system</span>' in out
    assert '<span class="rbn-lab">Presentation text</span>' in out
    assert '<span class="rbn-lab">Whole presentation</span>' in out
    for cid in ("dsg-styles", "dsg-tokens", "dsg-std", "dsg-design-btn"):
        assert f'id="{cid}"' in out, cid
    assert "if(ids.length) menuHead(list,'in this file');" in out
    assert ("var ids=styleOrder().filter(function(id){return "
            "worn[id]||id===openEdit;});") in out
    # Design keeps the four groups that are about the page itself
    for lab in ("Background", "Layout", "Apply to other slides",
                "Header &amp; footer"):
        assert f'<span class="rbn-lab">{lab}</span>' in out, lab


def test_design_stops_looking_hectic(out):
    """Background was a half-height button alone in a column with an empty
    cell under it; the page strip's toggle is a view; and a lone button
    was drawn the width of whatever wide run shared its column, which is
    how Tidy page ended up the size of the Spacing run."""
    html = assets.deck_html()
    # Background is on the row (Page colour, Border, Apply to); the block
    # keeps the id the ribbon layouts move
    assert '<span class="bg-block" id="bg-drop">' in html
    assert ('<span class="rbn-grp rbn-slide" data-tab="design"'
            ) in html
    # the tile in a tall wrapper is sized by the one standing-tile rule,
    # not a copy per id
    assert (".rbn-row>.fx-tile.rbn-tall,.rbn-row>.rbn-tall>.fx-tile{\n"
            "  height:var(--rbn-tile-h);align-self:center;}") in out
    assert "#bg-drop.rbn-tall>.fx-tile" not in out
    # the strip toggle is a View control now
    view = out.split('class="rbn-grp rbn-fixed rbn-view"')[1].split(">View</span>")[0]
    assert 'id="vw-versions"' in view
    # a cell is its own width, the way PowerPoint's are
    assert ("  align-items:stretch;justify-items:start;"
            "height:var(--rbn-band);}") in out
    assert (".rbn-row>.rbn-cell,.rbn-row>.sh-drop,.rbn-row>.dc-menuwrap,\n"
            ".rbn-row>.strip-frame,.rbn-row>.fx-strip{justify-self:stretch;}") in out
    assert ".rbn-row>.rbn-cell.rbn-seg{justify-self:start;}" in out


def test_the_style_tab_is_font_then_paragraph(out):
    """Style holds how the letters look, then how the block is set."""
    html = assets.deck_html()
    assert 'class="rbn-grp rbn-fontgrp" data-tab="style"' in html
    assert 'class="rbn-grp rbn-paragrp" data-tab="style"' in html
    font = re.findall(r'\bid="([a-z0-9-]+)"', _row(html, "Font"))
    for cid in ("fmt-font", "fmt-sizecell", "tx-run-style"):
        assert cid in font, cid
    # the colours are a group of their own: the words', the highlight's
    # and the box's, each door over its run
    colour = re.findall(r'\bid="([a-z0-9-]+)"', _row(html, "Colour"))
    assert colour[:2] == ["fmt-txcolwrap", "fmt-txcol-btn"]
    for cid in ("fmt-txquick", "fmt-highlightwrap", "fmt-hlquick",
                "fmt-fillcolwrap", "fmt-bgquick"):
        assert cid in colour and cid not in font, cid
    # the box's named style is a group of its own, and its fill and border
    # (Box style) and Text box are with its shadow
    tstyle = re.findall(r'\bid="([a-z0-9-]+)"', _row(html, "Text style"))
    for cid in ("fmt-stylewrap-tx", "fmt-stylesave", "fmt-styleallwrap"):
        assert cid in tstyle and cid not in font, cid
    box = re.findall(r'\bid="([a-z0-9-]+)"', _row(html, "Box &amp; shadow"))
    for cid in ("fmt-boxwrap", "fmt-opcell", "fmt-shdwrap"):
        assert cid in box and cid not in font, cid
    para = re.findall(r'\bid="([a-z0-9-]+)"', _row(html, "Paragraph"))
    for cid in ("fmt-bullets", "fmt-numbers", "tx-list-levels",
                "fmt-outdent", "fmt-indent", "tx-run-align", "fmt-lhwrap",
                "fmt-parawrap"):
        assert cid in para, cid
    # neither group holds the other's controls
    assert "fmt-parawrap" not in font and "fmt-txcolwrap" not in para
    assert font.index("fmt-font") < font.index("fmt-caseclear") \
        < font.index("tx-run-style") < font.index("fmt-sizecell")
    assert ".rbn-txstyle{order:1;}" in out
    assert ".rbn-fontgrp{order:0;}" in out and ".rbn-paragrp{order:1;}" in out
    # The long face list is an expandable native menu with meaningful
    # groups, not one flat wall of names.
    assert "var fontGroups=[['Common'" in out
    assert "<optgroup label=\"" in out


def test_the_small_things_the_screenshots_showed(out):
    """A- carrying the word Smaller, a strikethrough wider than its
    neighbours, an unlabelled opacity slider and a History button too
    small for the feature behind it."""
    html = assets.deck_html()
    assert 'title="Smaller text">A&#8722;</button>' in html
    assert 'title="Bigger text">A+</button>' in html
    i = html.index('id="fmt-sizecell"')
    cell = html[i:html.index("</span>", i)]
    assert "Smaller</button>" not in cell and "Bigger</button>" not in cell
    # the whole-deck scale rows inside the Text styles window keep their
    # words: they are menu rows, not glyph buttons in a row
    assert ('title="Make every text style one step smaller"\n'
            '                      >A&#8722; Smaller</button>') in html
    # four segments of one width, so the S is not the wide one
    assert (".rbn-cell#tx-run-style .dbtn.etm{min-width:30px;"
            "justify-content:center;") in out
    assert ("#fmt-sizecell .dbtn.etm{min-width:30px;justify-content:center;"
            in out)
    # opacity says what it is
    assert 'class="rbn-cell rbn-seg" id="fmt-opcell"' in html
    assert '<span class="cell-lab">Opacity</span>' in html
    # not for a text box or a placed note, whose Box style holds it
    assert ("show('#fmt-opcell',!!opw&&!opw.hidden&&!(plainText||noteCell));"
            in out)
    # History is the one tall tile in the Object group (it says rbn-tall,
    # so the grid and the column count agree)
    assert '<button class="fx-tile big-tile rbn-tall" id="fmt-hist"' in html
    assert "#fmt-hist.big-tile{" not in out


def test_the_colour_popup_says_whose_colours_they_are(out):
    """It headed one row "Deck" and the next "Text", which read as a
    difference in what they colour rather than in where they come from."""
    # one name everywhere: the ribbon's own "Theme colours" (Logbook
    # colours in a logbook)
    assert "lab.textContent=deckColWord();" in out
    assert ("return typeof isLogbook==='function'&&isLogbook()?'Logbook colours'"
            "\n      :'Theme colours';") in out
    assert "Home \\u2192 " not in out
    assert ">Standard colours</span>" in out
    assert out.count("lab.textContent='Deck';") == 0


def test_the_layers_actions_popover_can_always_be_dismissed(out):
    """The Layers actions popover can always be dismissed.

    The popover is appended to document.body and anchored to a button the
    pane destroys on every rebuild, and the pane's own buttons stop
    propagation before the outside-click listener sees them. Without a
    dedicated close, pressing By build would leave it over the canvas.
    """
    assert "  var spActMenu=null,spActBtn=null;" in out
    assert "  function closeSpActions(){" in out
    assert "  function spActionsBoot(){" in out
    assert "  spActionsBoot();" in out
    # mounted inside the editor's layer, like every other runtime menu
    assert ("    ((typeof deckEl!=='undefined'&&deckEl)||document.body)"
            ".appendChild(m);\n    spActMenu=m;spActBtn=btn;") in out
    assert "    document.body.appendChild(m);\n    spActMenu=m;" not in out
    # the pane closes it before it destroys the button it hangs from
    assert ("    closeSpActions();          "
            "/* its anchor is about to be destroyed */") in out
    # ...and its own button still toggles rather than closing and reopening
    guard = ("      if(spActBtn&&(e.target===spActBtn\n"
             "        ||(spActBtn.contains&&spActBtn.contains(e.target))))"
             " return;")
    assert guard in out
