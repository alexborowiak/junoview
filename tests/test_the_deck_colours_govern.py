"""The five deck colours govern the deck.

A colour follows a token even when the object does not carry '@ink' in its
own field, so setting Body text to red changes the slide, and the panel's
sentence "change one here and every slide follows" is true. Rows read "not
used yet" only when a colour is really unused.
"""

from __future__ import annotations


def test_the_base_colours_are_written_onto_the_slide(out):
    """...and only when they differ from the default, so the literal in
    the CSS stays the one source of the default and an untouched deck
    renders exactly as it did."""
    assert "  var TOK_BASE={ink:1,page:1,surface:1,heading:1,line:1};" in out
    # the default is the page's own (dark ink on a light page, light ink on
    # a dark one), so a white poster's Theme colours read true
    assert ("    var t=tokens(),d=tokDefaults();   "
            "/* the page's own defaults */") in out
    assert "  var TOKENS_LIGHT={ink:'#1b2733',heading:'#16222c',quiet:'#5f6f7d'," in out
    # the five, and the accent a title slide's eyebrow reads
    assert "  var TOK_CSS=['ink','page','surface','heading','line','accent','quiet'];" \
        in out
    assert "    TOK_CSS.forEach(function(k){" in out
    assert "      if(v&&v!==d[k]) slideEl.style.setProperty('--tk-'+k,v);" in out
    assert "      else slideEl.style.removeProperty('--tk-'+k);" in out


def test_the_css_defaults_read_them(out):
    """Every default that was a bare literal names the deck's answer first
    and keeps the literal as its fallback, like --tk-rad."""
    assert ".an-text{position:absolute;max-width:60%;font-family:var(--sans);\n" \
           "  line-height:1.35;color:var(--tk-ink,#fff);" in out
    # the deck's surface, or the dark the default white words were made
    # for, never the editor chrome's colour, which the light editor theme
    # turns pale under white words, in the editor and in the show
    box = out.split(".an-text{position:absolute;")[1].split("}")[0]
    assert "--an-box-bg:var(--tk-surface,#0e1926);--an-bg-op:85%;" in box
    assert "    var(--an-box-bg) var(--an-bg-op),transparent);" in box
    assert "chrome-1" not in box
    assert ".an-title{color:var(--tk-heading,#f0f6fa);}" in out
    assert ".an-rect{position:absolute;border:3px solid var(--tk-line,#ff6b57);" in out
    # the page is resolved in JS, so its last fallback is the token itself:
    # one resolver for the page's colour. The token is the store, and a
    # saved pres.pageBg is absorbed into it by normPres
    assert "  function deckPageBg(){return tokVal('@page');}" in out
    assert "    return tokVal((s&&s.bg)||mbg||'@page');" in out
    assert "    var bg=pageBgOf(s0);" in out


def test_a_base_colour_is_never_reported_as_unused(out):
    """"not used yet" beside a slide full of colour is what made the
    panel read as broken. One of the five is what everything without a
    colour of its own falls back to."""
    assert "  function tokUsesLabel(u,base){" in out
    # a base colour shows only its real counts, or nothing
    assert ("    return bits.length?bits.join(', '):"
            "(base?'':'not used yet');") in out
    assert "      var u=tokUses(k),base=!!TOK_BASE[k];" in out
    assert "      use.textContent=tokUsesLabel(u,base);" in out
    assert ("      use.title=base?'Used by everything without a colour of "
            "its own'\n"
            "        :'Nothing uses this colour yet';") in out
