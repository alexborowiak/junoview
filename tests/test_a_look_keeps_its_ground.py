"""A style's background and edge reach every consumer that reads a style.

`bg` and `bdc` are style fields (in STYLE_FIELDS), applyStyleTo bakes them
and the renderer draws them. Every consumer must read them too: promoting a
hand-painted box to its style keeps the colour, applying a set replaces the
previous set's grounds, and every specimen shows a colour set as coloured.
"""

from __future__ import annotations


def test_promoting_a_box_keeps_its_background(out):
    """"Update the style from this box" rebuilt the override by hand from
    four fields. The read-back is the one helper now, and it goes through
    applyStyleTo's own mapping of a style's `bg` onto a.bg/a.bgc."""
    assert "  function styleFromBox(a){" in out
    assert "    o.bg=a.bg?(a.bgc||'none'):'none';" in out
    assert "    o.bdc=a.bdc||'none';" in out
    assert "    o.b=a.b?1:0;o.i=a.i?1:0;" in out
    # the menu's Update goes through promoteStyleFromBox, which reads the box
    # the same way (Save as ... style, on the row)
    assert "      promoteStyleFromBox(a,true);" in out
    # the border's weight travels with its colour
    assert "    o.bw=(a.bdc&&a.bdc!=='none'&&a.bw>0)?a.bw:0;" in out
    assert "      :styleFromBox(a);" in out
    # and the "every heading" door carries the ground with the colour
    assert "          var look4=styleFromBox(a4);" in out
    assert "          ['b','i','font','color','bg','bdc'].forEach(function(k){" \
        in out


def test_a_set_zeroes_every_field_it_does_not_name(out):
    """The spell-out loop was a hand-kept six that stopped at pspace, so
    a set that said nothing about backgrounds left the previous set's
    slate boxes under its own headings. STYLE_FIELDS is the one list."""
    body = out.split("function applyStyleSet(id){")[1].split("\n  }")[0]
    assert ("      STYLE_FIELDS.forEach(function(p){\n"
            "        if(o[p]===undefined) o[p]=0;});") in body
    assert "['b','i','font','color','lh','pspace']" not in body


def test_every_specimen_shows_the_ground(out):
    """A look is chosen by looking. The gallery card, the Text styles menu
    row and the Text styles window row paint the box behind the text as well
    as colour and face. The design rail gets a second chip, because its name
    is deliberately left unpainted."""
    assert "  function specimenGround(el,d){" in out
    assert "      el.style.background=tokVal(d.bg);" in out
    assert "specimenGround(ln,d);" in out       # the gallery card
    assert "        specimenGround(t,d);" in out    # the menu row
    assert "        specimenGround(spec,d);" in out  # the window row
    assert "        chipBg.className='dg-swatch dg-swatch-bg';" in out


def test_a_saved_set_keeps_the_palette_its_colours_mean(out):
    """A style's colour may be '@accent'. A saved set must carry the palette
    its colours mean, or '@accent' resolves to the next deck's accent or
    the default teal. applyStyleSet honours a set's tokens."""
    assert "        tokens:deep(tokens())});" in out


def test_the_standardiser_sees_the_ground(out):
    """A box that lost its style's background is a mismatch, and adopting
    a band samples the ground so a slate band stays slate."""
    # read through the default look: transparent is transparent whether the
    # style says 'none' or nothing, and a style that asks for a ground still
    # catches a box that lost it
    assert ("    var abg=a.fp?'picture':((a.bg!==0&&a.bgc)?a.bgc:''),"
            "dbg=d.bg||'';\n"
            "    if(dbg==='none') dbg='';\n"
            "    if(abg!==dbg) out.push('bg');") in out
    assert ("    var abd=a.bdc||'',dbd=d.bdc||'';\n"
            "    if(abd==='none') abd=''; if(dbd==='none') dbd='';\n"
            "    if(abd!==dbd) out.push('bdc');") in out
    assert "     ['lh',0],['pspace',0],['bg',''],['bdc','']].forEach(function(pr){" \
        in out
