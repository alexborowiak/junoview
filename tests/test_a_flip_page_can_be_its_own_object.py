"""A flip-book page can be its own object.

A book's pages share one box (see the letterbox note in renderAnnots). A
page that needs its own place is taken out of the box and linked to it: the
picture becomes an ordinary object on the slide that shows with this page
only (the a.fb/a.fbf tie captions already use), and the page stays in the
book as a blank leaf ({own:1}) so the click stops, the numbering and every
other tie are unchanged. "Put back" is the reverse.
"""

from __future__ import annotations


def test_a_page_leaves_the_box_and_stays_tied_to_it(out):
    assert "  function flipUnlink(a,i){" in out
    assert "    if(!a.fid) a.fid=flipId();" in out
    assert ("    var o={x:a.x,y:a.y,w:a.w||40,h:a.h||32,"
            "fb:a.fid,fbf:i,fbm:'only'};") in out
    assert "    if(f.src){o.k='image';o.src=f.src;if(f.okey) o.okey=f.okey;}" in out
    assert "      o.k='cell';o.ref=f.ref;" in out
    # the leaf keeps the page's place in the book
    assert "    var leaf={own:1};" in out
    assert "    fr[i]=leaf;a.frames=fr;a.at=i;" in out
    # the object takes the box the picture filled, not the whole book
    assert "  function fitObjToPicture(o,s){" in out
    assert "      if(bw/bh>ar) fw=bh*ar; else fh=bw/ar;" in out


def test_put_back_is_the_reverse(out):
    assert "  function flipRelink(a,i){" in out
    assert "  function flipOwnObj(s,a,i){" in out
    assert "    if(o.k==='image'){back.src=o.src;if(o.okey) back.okey=o.okey;}" in out
    assert "    fr[i]=back;a.frames=fr;a.at=i;" in out
    # arrows tied past the page follow it out (retieAfter)
    assert ("    if(at>=0){\n"
            "      var was=s.annots.slice(),ends=tiedEnds(s);\n"
            "      s.annots.splice(at,1);retieAfter(s,was,ends);") in out


def test_the_doors_are_the_pane_row_and_the_object_tab(out):
    # the pane row: words on the verb, and the number says it is out
    assert "        act(bic('width')+' Resize page','Take page '+(i+1)+' out of the '" \
        in out
    assert "          function(){flipUnlink(a,i);},'fp-own');" in out
    assert ("        act(bic('link')+' Back in book','Make page '+(i+1)+"
            "' the same size '") in out
    assert "as the other pages again',function(){flipRelink(a,i);}," in out
    assert "        +(f&&f.own?' own':'');" in out
    # the Object tab's button for the page showing, named for the direction
    # it goes
    assert "      if(pgF.own) flipRelink(bk,pgAt); else flipUnlink(bk,pgAt);" in out
    assert "          +(pgF.own?'Back in book':'Resize page')+'</span>';" in out


def test_a_blank_leaf_says_so_while_editing_and_costs_nothing_in_pptx(out):
    assert "        } else if(fdef&&fdef.own&&editing){" in out
    assert "          fown.className='an-flipempty an-flipown';" in out
    # an empty book (no page) is not counted as a figure left out either
    assert "        else if(fsel&&!fsel.own) note.skipped++;" in out
    assert ("    if(f.own) return 'Page '+(i+1)+' \\u2014 its own object';") in out


def test_the_format_says_what_a_leaf_is():
    fmt = open("DECK-FORMAT.md", encoding="utf-8").read()
    assert "`{own: 1}`" in fmt and "" in fmt
    from junoview.notebook import deck_schema
    src = open(deck_schema.__file__, encoding="utf-8").read()
    assert "{own: 1} -- a blank leaf" in src
