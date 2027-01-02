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
            "    'chs','tol','tsh','tgl'];") in out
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
            "    else if(d.bg){a.bg=1;a.bgc=d.bg;}\n") in out
    # one that says nothing of a fill leaves a shape its own; a box of words
    # has none then, or the page's tile when it was given none itself
    assert ("    else if(!shp){\n"
            "      if((a.bg!==undefined||a.bgc)&&!a.fp) a.bg=0; "
            "else delete a.bg;\n"
            "      delete a.bgc;\n    }") in out
    assert ("    if(d.bdc&&d.bdc!=='none') a.bdc=d.bdc;\n"
            "    else if(d.bdc==='none') a.bdc='none';\n"
            "    else if(!shp) delete a.bdc;") in out
    # ...and a text box draws the edge it is given
    assert ("        if(a.bdc) d2.style.borderColor=\n"
            "          (a.bdc==='none')?'transparent':tokVal(a.bdc);") in out


def test_both_style_editors_offer_the_whole_vocabulary(out):
    """The inline editor in the Text styles window and the Style system
    screen. Neither is allowed to be the poorer one."""
    # the window's editor
    assert "      var fsel=fontMenu(d.font,'Default font');" in out
    # the format bar's words: Text, Fill, Border
    assert "      crow.appendChild(colCtl('color','Text','#e6eef5',''));" in out
    assert "      crow.appendChild(colCtl('bg','Fill','#16273a','None'));" in out
    assert "      crow.appendChild(colCtl('bdc','Border','#8aa0b0','None'));" in out
    # the screen shows them in a captioned Colours cluster
    assert "    cg.appendChild(dgCol('color','Text','#e6eef5',''));" in out
    assert "    cg.appendChild(dgCol('bg','Fill','#16273a','None'));" in out
    assert "    cg.appendChild(dgCol('bdc','Border','#8aa0b0','None'));" in out
    assert "    var fsel=fontMenu(d.font,'Default');" in out
    # both offer every typeface the format bar has, from the one list
    assert "      FONTS.forEach(function(f){add(fontMenu0,f.id,f.label);});" in out


def test_the_screen_shows_the_numbers_not_just_the_drag(out):
    """Dragging sets the place roughly; typing sets it exactly, and typing
    is the only way to make two decks agree. The chosen place has X, Y and
    Width fields, and so does each box in the table, in the ribbon's
    millimetres.
    """
    assert "nlab.textContent='Exactly';" not in out
    assert ("    [['x','X (mm)'],['y','Y (mm)'],['w','Width (mm)']]"
            ".forEach(function(f){") in out
    assert "      if(boxes) ['x','y','w'].forEach(function(k){" in out
    assert "heads=heads.concat(['X (mm)','Y (mm)','Width (mm)']);" in out
    # a size is written in points (ptSize, the page's own points), a place
    # and a width in per cent of the page
    assert "    a.size=sizeClamp(Math.round(ptSize(pt)*100)/100);" in out
    assert "        var to=plcPct(v,horiz,r.si);" in out


def test_the_button_names_the_place_it_moves_them_to(out):
    """The places are numbered, on the page and in the list, and a button
    says how many boxes it moves and to which of them. Where there is
    nothing to move there is no button: a sentence says that they are all in
    the same place.
    """
    assert ("      b.innerHTML=bic('align')+' Move '+plcCount(go.length)"
            "+' to place '+on.n;") in out
    assert ("          ?'Move '+go.length:'Move')+' to place '+on.n);"
            in out)
    assert ("      :n===1?plcCount(1):'All '+plcCount(n)+' are in the same "
            "place');") in out
    # which of them is the one the others are compared with
    assert "    pick.title=me?'The place the others are compared with'" in out
