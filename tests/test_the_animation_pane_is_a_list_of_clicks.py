"""The Animation pane is the list of clicks, and nothing else.

It has no second effect chooser, text-pieces chooser or With-previous row
(those are ribbon controls). Flip-book pages are shown fully, and anchored
pages are looked up by the right index. It is one numbered row per click,
in the order the space bar takes them.
"""

from __future__ import annotations

from junoview import assets


def test_no_second_effect_chooser_in_the_pane(out):
    start = out.index("    function claimName(s,cl){")
    body = out[start:out.index("    /* The only way into the animation pane is View's A"
                               "nimations. The pane's", start)]
    assert "anim-effb" not in body
    assert "'Entrance effect'" not in body
    assert "'How much arrives at a time'" not in body
    assert "Appear with previous" not in body
    assert "Order on this slide" not in body
    # and no Quick animate at its foot: that is the Animation tab's
    assert "' Quick animate'" not in body


def test_one_row_per_thing_numbered_by_the_space_bar(out):
    start = out.index("    function claimName(s,cl){")
    body = out[start:out.index("    /* The only way into the animation pane is View's A"
                               "nimations. The pane's", start)]
    # the heading is a count, and a row is number + name + effect
    assert ("h1.textContent=total?(total+' click'+(total===1?'':'s'))\n"
            "        :'Nothing on this slide is animated';") \
        in body
    assert "      function row(clickNo,names,tag,opts){" in body
    assert "anim-empty" not in body
    assert "anim-detail" not in body
    # the rows are the list of clicks: one row per thing that happens,
    # numbered with its click from flipPlan, so a page turn before it counts
    # (what an object turns into counts as a click of the list, too)
    assert "      var all=timelineAll(s),plan=all.plan,tl=all.tl;" in body
    assert "        var sp=all.stop[c],no=((sp==null?c:sp)|0)+1;" in body
    # a bullet is a row of its own, named by its words (a figure's panels
    # are pieces too)
    assert "          var t=short(textPieces(a)[cl.j]||('Piece '+(cl.j+1)),40);" \
        in body
    assert "          return '\\u2022 '+t;" in body
    # a second row on the same click hangs off the first
    assert "            {sub:cl.k==='p'&&!first,with:x>0,cur:cl.i===selAnnot," \
        in body
    # the selected thing that is not on the list yet, with its two ways
    # onto it
    assert "        sr.className='anim-step anim-off cur';" in body
    assert "        var acts=[['Appear',function(){setType('appear');}]];" in body
    assert ("        if(sa.k==='text'&&!isMaths(sa))\n"
            "          acts.push(['By bullet',function(){setBy('para');}]);"
            ) in body
    # the mover buttons are words, never a bare arrow
    assert "          ['\\u2191 Earlier','',function(){rewrite(up);}," in body
    assert "          ['\\u2193 Later','',function(){rewrite(down);}," in body
    assert ("          else if(first) acts.push(['\\u2715 Remove','The "
            "object stays on the slide',") in body


def test_a_flip_books_pages_are_rows_with_their_own_click(out):
    start = out.index("    function claimName(s,cl){")
    body = out[start:out.index("    /* The only way into the animation pane is View's A"
                               "nimations. The pane's", start)]
    assert "      function stepperRows(ps){" in body
    assert "          var a=p.a,base=plan.base[p.i],cur2=(p.i===selAnnot);" in body
    assert "            var walk=flipWalk(s,a),fr=flipFrames(a);" in body
    # the runs that are not in the list of clicks, by their place in it: a
    # book that is there from the start and leaves turns its pages first
    assert "        stepperRows(all.pre[c]);" in body
    assert "        stepperRows(all.anch[c]);" in body
    assert "      stepperRows(all.tail);" in body


def test_the_canvas_badge_counts_the_same_clicks(out):
    # one badge per object, every click it has, read off the plan
    assert "      var c=plan.stop[st];" in out
    assert "      out.push({n:(c==null?st:c)+1,mark:mark,say:say});" in out
    assert "    bd.className='an-buildno';" in out


def test_the_pane_css_is_rows_not_chips():
    css = assets.deck_css()
    assert ".anim-body{flex:1;min-width:0;display:flex;flex-direction:column;" in css
    # the scheme's ink, not the dark theme's literal
    assert (".anim-name{background:none;border:none;padding:0;"
            "color:var(--chrome-ink);") in css
    # a bullet or a page is a row like any other, not indented under one
    assert ".anim-step.anim-sub{" not in css
    assert ".anim-chip{" not in css
    assert ".anim-effb{" not in css
