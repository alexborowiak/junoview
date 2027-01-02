"""A text style carries everything: size, bold, text colour, background
colour, box border colour, font style, and the other box properties. The
Style system screen shows the x and y position and the size as well, and
its button says "Apply to all".
"""

from __future__ import annotations


def test_the_vocabulary_lives_in_one_list(out):
    """There were four hand-kept copies of it and they had already
    drifted: addCustomType silently dropped `head`, so a style based on
    Heading 2 was not a heading."""
    assert ("  var STYLE_FIELDS=['b','i','font','color','align','lh','pspace',\n"
            "    'head','bg','bdc','bw'].concat(STYLE_MORE);") in out
    # a saved style holds everything Apply style hands round
    assert ("  var STYLE_MORE=['u','strike','paft','ind','op','shadow',\n"
            "    'bds','rad','glow','soft','refl',\n"
            "    'chs','tol','tsh','tgl','tgr','tul','tcs'];") in out
    # every place that used to carry its own list now reads the one
    assert "      STYLE_FIELDS.forEach(function(k){\n" in out
    assert "    STYLE_FIELDS.forEach(function(k){\n" in out
    assert "        STYLE_FIELDS.forEach(function(k){\n" in out
    # a variation copies nothing; a root style still copies all
    assert "            if(!varying) STYLE_FIELDS.forEach(function(k2){\n" in out
    for gone in ("['b','i','font','color','align','lh','pspace','head']",
                 "['b','i','font','color','align','lh','pspace']",
                 "['b','i','font','color','align'].forEach"):
        assert gone not in out, gone


def test_a_style_can_set_the_two_new_colours(out):
    """Behind the words and round the box. 'none' is a real answer and
    different from not having said anything, which is why neither is
    just absent-or-set."""
    assert ("    if(d.bg==='none'){a.bg=0;delete a.bgc;}\n"
            "    else if(d.bg){a.bg=1;a.bgc=d.bg;}\n"
            "    else {delete a.bg;delete a.bgc;}") in out
    assert ("    if(d.bdc&&d.bdc!=='none') a.bdc=d.bdc;\n"
            "    else if(d.bdc==='none') a.bdc='none';\n"
            "    else delete a.bdc;") in out
    # ...and a text box draws the edge it is given
    assert ("        if(a.bdc) d2.style.borderColor=\n"
            "          (a.bdc==='none')?'transparent':tokVal(a.bdc);") in out


def test_both_style_editors_offer_the_whole_vocabulary(out):
    """The inline editor in the Text styles window and the Style system
    screen. Neither is allowed to be the poorer one."""
    # the window's editor
    assert "      var fsel=document.createElement('select');\n" in out
    # the format bar's words: Text, Fill, Border
    assert "      crow.appendChild(colCtl('color','Text','#e6eef5',''));" in out
    assert "      crow.appendChild(colCtl('bg','Fill','#16273a','None'));" in out
    assert "      crow.appendChild(colCtl('bdc','Border','#8aa0b0','None'));" in out
    # the screen shows them in a captioned Colours cluster
    assert "    cg.appendChild(dgCol('color','Text','#e6eef5',''));" in out
    assert "    cg.appendChild(dgCol('bg','Fill','#16273a','None'));" in out
    assert "    cg.appendChild(dgCol('bdc','Border','#8aa0b0','None'));" in out
    assert "    fsel.className='dg-font';" in out
    # both offer the same five faces plus "default"
    assert out.count("['','Default face'],['sans','Sans'],['serif','Serif'],") == 2


def test_the_screen_shows_the_numbers_not_just_the_drag(out):
    """Dragging sets the place roughly; typing sets it exactly, and typing
    is the only way to make two decks agree.

    The numbers are the table's X / Y / Width cells, one row per box. A
    style-level default place is no longer applied, so there is no "Exactly"
    trio under the board.
    """
    # (the layout builder keeps its own dg-nums trio, at a deeper indent)
    assert ("\n    var nums=document.createElement('div');"
            "nums.className='dg-nums';") not in out
    assert "nlab.textContent='Exactly';" not in out
    assert "      cell(dgNum(r,'x'),'dgt-num');" in out
    assert "      cell(dgNum(r,'y'),'dgt-num');" in out
    assert "      cell(dgNum(r,'w'),'dgt-num');" in out
    # a size cell writes points (ptSize, the page's own points); the others
    # write tenths
    assert ("      else r.a[key]=pt?Math.round(ptSize(v)*100)/100"
            ":Math.round(v*10)/10;") in out


def test_the_put_button_names_the_place_it_moves_them_to(out):
    """Apply moves a group of boxes that already share a place, picked on
    the board, not every box onto a "default place". The button says how
    many are not there yet. With nothing picked it says which half is
    missing rather than going grey for two different reasons.
    """
    assert "      var tgt=dgPickedPlace(id);" in out
    assert ("            ?(bic('align')+' Move the other '+others.length"
            "+' box'") in out
    assert "          ?'Pick a place above to match'" in out
    assert "            :'Every box is in this place already'));" in out
    assert "    function putWhat(){" in out
    # the old wording survives only where it is quoted as history
    assert "' Put '" not in out
    assert "+' of them there')" not in out
    assert "' Apply to '+esc(putWhat())" not in out
