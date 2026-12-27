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
    assert ("  var DG_OBJ_KINDS=[['text','All text boxes','text'],\n"
            "    ['cell','Figures','cellcard'],") in out
    for kind in ("image', 'Pictures".replace("', '", "','"),
                 "rect','Shapes", "table','Tables",
                 "flip','Flip books", "arrow','Arrows and lines"):
        assert kind in out, kind
    assert "  function dgIsObj(){return /^obj:/.test(dgSel);}" in out
    assert "    hd.className='hd-lab';hd.textContent='Objects';" in out
    # a box with no named style appears in a table too
    assert "a box that has never been given a named style" not in out
    assert "in no table at" in out


def test_the_table_is_the_real_annots(out):
    """No copy and no import step: a number typed here is the number the
    canvas renders."""
    assert "  function dgRows(){" in out
    assert "        if(dgAnnotMatches(a)) out.push({si:si,ai:ai,a:a});" in out
    assert "  function dgRowKey(r){return r.si+':'+r.ai;}" in out
    # typing writes straight onto the annot and redraws the page. A size
    # cell writes points (the page's own points, ptSize); the others write
    # tenths
    assert ("      else r.a[key]=pt?Math.round(ptSize(v)*100)/100"
            ":Math.round(v*10)/10;") in out
    # one pinned to a corner is shown, and moved, by its place on the page
    assert "    if(placed) v0=dgBox(r.a)[key];" in out
    assert "anchorSet(r.a,key==='x'?v:q.x,key==='y'?v:q.y,r.a.w,q.h);" in out
    assert "      markDirty();refresh();renderFilm();" in out
    # the columns (the first column is the words, and editable)
    assert "    var heads=['','Slide','Contents',' X',' Y',' Width'];" in out
    assert "    if(isTx) heads=heads.concat(['Size','Font']);" in out
    # the format bar's words, which fit the 34px columns. A column appears
    # only where a box here has the thing it sets
    assert "    if(hasInk) heads.push('Colour');" in out
    assert "    if(hasFill) heads.push('Fill');" in out
    assert "    var isTx=!dgIsObj()||dgObjKind()==='text';" in out


def test_select_all_unselect_all_and_the_count(out):
    assert "    btn('Select all','Tick every box of this kind, on every slide'," in out
    assert "    if(picked) btn('Clear selection','Clear every tick',function(){" in out
    assert "    count.textContent=marked.length+' of '+rows.length+' ticked';" in out


def test_match_style_of_and_what_travels(out):
    """Tick several, press the button, click the one they should follow.
    The chooser says what travels; 'everything' is the union of the
    others, so the two cannot drift apart."""
    assert "  var DG_MATCH={" in out
    assert "    pos:['x','y']," in out
    assert "    size:['w','h','size']," in out
    assert ("    colour:['color','bg','bgc','bdc','fill','fillc','fp','grad',\n"
            "      'txcol','bgcol'],") in out
    assert "    font:['font','b','i','align','lh','pspace']" in out
    assert "  function dgMatchFields(){" in out
    assert "    if(dgMatchWhat!=='all') return DG_MATCH[dgMatchWhat]||[];" in out
    assert "  function dgMatchTo(src,rows){" in out
    assert "        if(src[f]===undefined) delete r.a[f];" in out
    assert "        if(src.anch) r.a.anch=src.anch; else delete r.a.anch;}" in out
    # the chooser
    assert "    [['all','everything'],['pos','only where it sits']," in out
    assert "     ['size','only how big it is'],['colour','only its colours']," in out
    assert "     ['font','only its type']].forEach(function(pr){" in out
    # armed state says what to do next
    assert "        ?'Now click the one to match'" in out
    assert "            var n=dgMatchTo(r.a,dgMarkedRows(dgRows()));" in out


def test_the_slide_strip_selects_instead_of_walking_you_out(out):
    """Clicking a slide narrows the table to that slide instead of closing
    the screen and taking you there; clicking an object in it ticks that
    object, or switches the rail to its kind."""
    # the picks are a set and they accumulate
    assert ("        if(dgSheetPick[i]) delete dgSheetPick[i]; "
            "else dgSheetPick[i]=1;") in out
    assert "      if(dgPickedAny()&&!dgSheetPick[si]) return;" in out
    assert "      only.textContent=np+' slide'+(np===1?'':'s')+' picked " in out
    assert "      cell.classList.toggle('dg-pick',!!dgSheetPick[i]);" in out
    # the object proxy
    assert "          if(!dgAnnotMatches(a)){" in out
    assert "            dgSel=(a.k==='text'&&a.style)?a.style:('obj:'+a.k);" in out
    assert "          var ai=(sl.annots||[]).indexOf(a);" in out
    # ...and nothing in the strip closes the screen any more
    assert "dgClose();refresh();" not in out


def test_the_outline_sheet_serves_both_views(out):
    """It was inline in dgBody, so only the text-style view had it."""
    # it draws into the column down the side, not into the body
    assert "  function dgSheet(_unused,ov){" in out
    assert "    var body=ov&&ov.querySelector('#dg-sheetcol');" in out
    assert out.count("    dgSheet(body,ov);") == 2
    assert ".dgt-grid{display:grid;" in out
    assert ".dg-cell.dg-pick{outline:2px solid var(--cyan);" in out
