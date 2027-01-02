"""Every box of a kind, in a table you can pull into line.

The Style system screen covers more than titles: images and other objects
too. Clicking a slide at the bottom selects it and brings up the types of
objects, rather than taking you to the slide. There are unselect all and
select all buttons. A table of all the boxes shows colour, font and so on,
and they can be made to match, changed individually, or have title colours
changed in a range. A bunch can be clicked to select them, then "match
style of" and a click on one makes them all match it, choosing what gets
matched (all, or position, colour, font, etc.).

The table was driven in a browser on a three-box deck: ticking two rows
and matching them to the third moved all three to the same X, Y, W and
size, and the slide thumbnails followed.
"""

from __future__ import annotations


def test_the_rail_lists_things_that_are_not_text(out):
    """A figure has no style registry to edit, but it has a position, a
    size and a place in the table."""
    assert "  var DG_OBJ_KINDS=[['text','All text boxes'," in out
    assert "['cell','Figures'" in out
    for kind in ("image', 'Pictures".replace("', '", "','"),
                 "rect','Shapes", "table','Tables",
                 "flip','Flip books", "arrow','Arrows and lines"):
        assert kind in out, kind
    assert "  function dgIsObj(){return /^obj:/.test(dgSel);}" in out
    assert "    hd.className='hd-lab';hd.textContent='Objects';" in out
    # a box with no named style is in a table too, and has a row
    assert "'obj:loose','No style'" in out


def test_the_table_is_the_real_annots(out):
    """No copy and no import step: a number typed here is the number the
    canvas renders."""
    assert "  function dgRows(){" in out
    assert "        if(dgAnnotMatches(a)) out.push({si:si,ai:ai,a:a});" in out
    assert "  function dgRowKey(r){return r.si+':'+r.ai;}" in out
    # typing writes straight onto the annot and redraws the page: a size in
    # points (the page's own points, ptSize), a place and a width in the
    # ribbon's millimetres
    assert "    a.size=sizeClamp(Math.round(ptSize(pt)*100)/100);" in out
    # one pinned to a corner is shown, and moved, by its place on the page
    assert "      var v=pt?a.size:key==='w'?a.w:dgBox(a)[key];" in out
    assert ("        plcPut(r,key==='x'?to:null,key==='y'?to:null,"
            "key==='w'?to:null);") in out
    assert "  function dgWrite(){\n    markDirty();refresh();renderFilm();" in out
    # the columns (the first is the words, and editable; no slide number
    # where there is one slide)
    assert "heads=['','Slide','Contents'];" in out
    assert "    if(!many) heads.splice(1,1);" in out
    assert "    if(isTx) heads=heads.concat(['Size (pt)','Font']);" in out
    # the format bar's words. A column appears only where a box here has the
    # thing it sets, and every heading has a width
    assert "    if(hasInk) heads.push('Colour');" in out
    assert "    if(hasFill) heads.push('Fill');" in out
    for head in ("Slide", "Contents", "Differs from style", "X (mm)",
                 "Y (mm)", "Width (mm)", "Size (pt)", "Font", "Colour",
                 "Fill"):
        assert f"'{head}':'" in out, head


def test_select_all_unselect_all_and_the_count(out):
    assert "    if(rows.length) btn('Select all','Tick every one shown'," in out
    assert "    if(picked) btn('Clear selection','',function(){" in out
    assert "    count.textContent=marked.length+' of '+rows.length+' ticked';" in out


def test_match_style_of_and_what_travels(out):
    """Tick several, press the button, click the one they should follow.
    The chooser says what travels; 'everything' is the union of the
    others, so the two cannot drift apart."""
    assert "  var DG_MATCH={" in out
    assert "    pos:['x','y']," in out
    assert "    size:['w','h','fh','size']," in out
    assert ("    colour:['color','bg','bgc','bdc','fill','fillc','fp','grad',\n"
            "      'txcol','bgcol'],") in out
    assert "    font:['font','b','i','align','lh','pspace']" in out
    assert "  function dgMatchFields(){" in out
    assert "    if(dgMatchWhat!=='all') return DG_MATCH[dgMatchWhat]||[];" in out
    assert "  function dgMatchTo(src,rows){" in out
    assert "          if(src[f]===undefined) delete r.a[f];" in out
    assert "          if(src.anch) r.a.anch=src.anch; else delete r.a.anch;}" \
        in out
    # a locked box is left alone, and one locked in place stays there
    assert "      if(r.a===src||dgShut(r)) return;" in out
    assert "        return !(pinned(r.a)&&(f==='x'||f==='y'));});" in out
    # the chooser
    assert "    [['all','everything'],['pos','only the position']," in out
    assert "     ['size','only the size'],['colour','only the colours']," in out
    assert "     ['font','only the type']].forEach(function(pr){" in out
    # armed state says what to do next
    assert "        ?'Now click the row to match'" in out
    assert "dgMarkedRows(dgRows()),did=dgMatchTo(r.a,to)" in out


def test_the_slide_strip_selects_instead_of_walking_you_out(out):
    """Clicking a slide narrows the table to that slide instead of closing
    the screen and taking you there; clicking an object in it ticks that
    object, or switches the list to its kind."""
    # the picks are a set and they accumulate
    assert ("      if(dgSheetPick[i]) delete dgSheetPick[i]; "
            "else dgSheetPick[i]=1;") in out
    assert "      if(!dgSlideOn(si)) return;" in out
    assert "    cell.setAttribute('aria-pressed',String(on));" in out
    # by the keyboard as well
    assert ("      if(e.target!==cell||(e.key!=='Enter'&&e.key!==' ')) "
            "return;") in out
    # the object's outline
    assert "      if(!dgAnnotMatches(a)){" in out
    assert "        dgSel=dgRowOf(a);" in out
    # ...and nothing in the strip closes the screen any more
    assert "dgClose();refresh();" not in out


def test_the_slides_go_beside_the_places_and_the_table(out):
    """The column of slides narrows what is shown, so it is there for the
    views that show boxes and not for the one that shows a style."""
    # it draws into the column down the side, not into the body
    assert "  function dgSheet(_unused,ov){" in out
    assert "    var body=ov&&ov.querySelector('#dg-sheetcol');" in out
    assert ("    if(view!=='look'&&dgSheetOn()){\n"
            "      if(sheetcol) sheetcol.hidden=false;\n"
            "      dgSheet(body,ov);\n") in out
    assert ".dgt-grid{display:grid;" in out
    assert ".dg-cell.dg-pick{outline:2px solid var(--cyan);" in out
