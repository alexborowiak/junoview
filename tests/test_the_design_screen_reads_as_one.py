"""The Style system screen reads as one thing.

Slides opens a column down the side only when needed, the controls read as
five captioned clusters, Show other objects draws the other boxes with a
key, and picking two slides accumulates and filters both the table and the
board. Selected thumbnails stay selected and are cumulative. The board
shows the location of every individual heading, not only the master, and
the one in question glows and has a thicker border.

Checked at 1700px.
"""

from __future__ import annotations

from helpers_js import lift_fn, run_json
from junoview import assets


def test_the_optional_slides_go_down_the_side(out):
    assert "'<div class=\"dg-sheetcol\" id=\"dg-sheetcol\"></div></div>';" in out
    assert "  function dgSheet(_unused,ov){" in out
    assert "    var body=ov&&ov.querySelector('#dg-sheetcol');" in out
    assert ".dg-sheetcol{width:250px;flex:none;overflow-y:auto;" in out
    # one column, so a thumbnail is big enough to read
    assert (".dg-sheet{display:grid;gap:10px;margin-top:10px;\n"
            "  grid-template-columns:1fr;}") in out
    assert "  function dgSheetButton(ov){" in out
    assert "b.setAttribute('aria-pressed',dgSheetOpen?'true':'false');" in out
    assert "b.innerHTML=bic('present')+' Slides'" in out
    assert "dgSheetOpen=!dgSheetOpen;dgBodyKeep(ov);" in out


def test_the_style_editor_is_three_clear_views(out):
    assert (".dg-h{font-family:var(--sans);font-size:15px;font-weight:600;\n"
            "  letter-spacing:0;text-transform:none;") in out
    assert ".dg-count{font-family:var(--sans);font-size:11.5px;" in out
    assert "    function grp(name){" in out
    assert "      g.dataset.group=name.toLowerCase()||'reset';" in out
    for name in ("Size", "Emphasis", "Alignment", "Font", "Colours"):
        assert f"    grp('{name}');" in out, name
    assert (".dg-ctrls{display:grid;grid-template-columns:repeat(2,"
            "minmax(0,1fr));") in out
    assert ".dg-grp{display:flex;align-items:center;gap:4px;min-width:0;" in out
    assert '.dg-grp[data-group="colours"],.dg-grp[data-group="reset"]{' in out
    assert ".dg-grplab:empty{display:none;}" in out
    assert "rst.className='dbtn dg-b';rst.textContent='Reset appearance';" in out
    # the three jobs are three views, and only the chosen one is drawn
    assert "nlab.textContent='Exactly';" not in out
    assert "  function dgTabs(body,ov){" in out
    assert "  function dgViews(){" in out
    assert "[['look','Appearance']]" in out
    assert "[['place','Placement']]" in out
    assert "[['boxes','Individual '+dgWord(2)]]" in out
    assert "    body.className='dg-body dg-view-'+view;" in out
    assert "    if(view==='look') dgLook(body,ov,id,d);" in out
    assert "    else if(view==='place') plcView(body,ov);" in out
    assert "    else dgTable(body,ov);" in out
    assert "    var top=document.createElement('div');top.className='dg-top';" in out
    assert ".dg-top{display:block;width:100%;max-width:980px;" in out
    # the window keeps its size as the view changes: nothing jumps
    assert ".deck-design{position:fixed;inset:0;" in out


def test_the_rail_is_navigation_not_a_second_specimen(out):
    rail = out.split("  function dgRail(ov){", 1)[1].split(
        "\n  /* ---- The looks this type comes in ----", 1)[0]
    assert "nm.className='dg-name';nm.textContent=d.label||id;" in rail
    assert "dgSpecimen(nm,id);" not in rail
    assert (".dg-name{line-height:1.35;min-width:0;overflow:hidden;\n"
            "  text-overflow:ellipsis;white-space:nowrap;font-size:13px;") in out
    assert "stylesHead.textContent='Text styles';" in out
    assert "hd.className='hd-lab';hd.textContent='Objects';" in out


def test_unused_variation_ideas_stay_behind_one_door(out):
    assert "lab.className='dg-lookslab';lab.textContent='Variations';" in out
    assert "sum.className='dbtn dg-lookadd';sum.textContent='Add variation';" in out
    assert "sum.setAttribute('role','button');" in out
    assert "sum.setAttribute('aria-expanded','false');" in out
    assert ("offers=document.createElement('div');"
            "offers.className='dg-lookoffers';") in out
    assert ".dg-lookmore>summary{list-style:none;cursor:pointer;" in out


def test_the_page_shows_the_real_boxes_not_only_the_style(out):
    """Every box that wears the style, over one page: the boxes in one spot
    are one place, numbered and coloured the same on the page and in the
    list. The slide the chosen place is on shows faintly behind, so there
    are words to see and not only outlines. Everything else on the slides is
    one press away, and the key says "figure", not "cell"."""
    place = assets.load("js/deck/50a-placement.js")
    assert "  var plcOthers=false;" in place
    assert "  var DG_KIND_COL={text:'#6b9bff',cell:'#f0a848',image:'#a586e8'," \
        in place
    assert "b.innerHTML=bic('eye')+' Show other objects';" in place
    assert "      var it=plcEl('span','plc-key',DG_KIND_WORD[k]||k);" in place
    assert "      el.appendChild(miniAt(h,s));" in place
    # a style's page shows its looks' boxes too
    assert ("    return a.k==='text'&&dgInFamily(a.style,dgSel);"
            in assets.load("js/deck/50-review-and-overview.js"))
    # the board before it is gone with its css
    assert "dgGhostsFor" not in out and ".dg-real{" not in out
    assert ".plc-board{" in out and ".plc-out{" in out


def test_picking_slides_is_cumulative_and_feeds_the_table(out):
    assert "  var dgSheetPick={};" in out
    assert "  function dgPickedAny(){" in out
    assert ("      if(dgSheetPick[i]) delete dgSheetPick[i]; "
            "else dgSheetPick[i]=1;") in out
    # the table, the page of places and the measuring all read one list
    assert "  function dgSlideOn(si){" in out
    assert "      if(!dgSlideOn(si)) return;" in out
    # ...and what narrows the view says so, with the way back beside it
    assert "  function dgShowAll(ov){" in out


def test_the_table_edits_the_words_and_its_boxes_are_smaller(out):
    assert "heads=['','Slide','Contents'];" in out
    assert "        ti.type='text';ti.className='dgt-tx';" in out
    assert "        ti.value=String(r.a.text||'');" in out
    # the words, as the box's one paragraph (the markers and levels of a
    # box that has them stay, line for line)
    assert "          parasReplaceText(r.a,ti.value);" in out
    # a list, and words on several lines, keep their label: a one-line input
    # cannot say what one is, and would join the lines
    assert "      if(dgOneLine(r.a)){" in out
    assert "lb2.title=isList?'A list: change its words on the slide'" in out
    # the two colour columns hold a picker and its Default / None
    assert "    'Colour':'88px','Fill':'74px'};" in out


def test_words_on_several_lines_are_not_joined_by_the_table():
    """The table's field is one line, and a browser drops the line breaks of
    what is put in one, so typing in it would run the paragraphs together."""
    got = run_json(
        "function boxHasList(a){return !!a.list;}\n"
        + lift_fn(assets.deck_js(), "dgOneLine")
        + "\nconsole.log(JSON.stringify([{k:'text',text:'One line'},"
          "{k:'text',text:'One\\nTwo'},{k:'text',text:'a',list:1},"
          "{k:'text'},{k:'shape',text:'x'}].map(dgOneLine)));")
    assert got == [True, False, False, True, False]


def test_the_slide_column_has_pick_all_and_clear(out):
    """It picks slides, so it needs the two buttons the table has. Clear is
    there once there is something to clear."""
    assert "picks.className='dg-picks';" in out
    assert "    pickBtn('Pick all','Pick every slide listed here',function(){" \
        in out
    assert "    if(dgPickedAny()) pickBtn('Clear','Pick none',function(){" in out
    # Pick all takes what the column is showing, which its scope decides
    assert "        if(dgInScope(dgSheetScope,i)) dgSheetPick[i]=1;});" in out
    assert ".dg-picks{display:flex;" in out
    assert "    dgSectionHead(body,'Slides'," in out
    assert ".dg-sheetcol[hidden]{display:none!important;}" in out


def test_a_move_says_which_boxes_and_has_no_scope_of_its_own(out):
    """One answer to "which boxes": the ones on the slides shown. A button
    says how many it moves, and where to; what is locked is not counted."""
    assert "var dgPutScope" not in out
    place = assets.load("js/deck/50a-placement.js")
    assert "    var go=strays.filter(function(p){return !plcHeld(p);});" in place
    assert ("bic('align')+' Move '+plcCount(go.length)+' to place '+on.n;"
            in place)
    # none of them anywhere else: no button, and a sentence that says so
    assert "' are in the same place'" in place
