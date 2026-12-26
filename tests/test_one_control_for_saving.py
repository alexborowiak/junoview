"""One control for saving; Search on the right, with Find & replace.

Save's menu holds the autosave settings and all the save options, merged into
one control with a drop-down beside the autosave. The back and forward
buttons are next to the zoom. Search is on the right, called "Search", with an
Advanced search (slide range, match case, find and replace, replace all,
options).

Which slides Find & replace looks in runs here (inRange, against stubs).
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets
from test_one_talk_made_of_parts import _run


def test_save_says_how_often_and_its_menu_has_the_rest():
    html = assets.deck_html()
    menu = html.split('id="target-menu"')[1].split("</div>\n      </span>")[0]
    # where it is saved, then how often, by seconds or by edits
    order = ['id="sv-now"', 'id="sv-name"', 'id="sv-where"', 'id="tg-folder"',
             '<div class="dc-mhead">Autosave</div>', 'id="sv-am-time"',
             'id="sv-secs"', 'id="sv-am-edits"', 'id="sv-edits"',
             'id="sv-am-off"']
    at = [menu.index(x) for x in order]
    assert at == sorted(at)
    assert 'type="number"' in menu and "Save to" not in menu
    out = assets.deck_js()
    item = lift_fn(out, "renderAutosaveItem")
    assert "var sb=$('#dc-save');" in item and "qa.hidden=true;" in item
    assert "autoMenuFill();" in item
    fill = lift_fn(out, "autoMenuFill")
    assert "document.activeElement!==i" in fill
    mode = lift_fn(out, "setAutoMode")
    assert "autoMode=mode==='edits'?'edits':'time';" in mode
    # an edit Ctrl+Z would undo counts toward "after every n edits"
    assert "if(!quiet&&typeof autoEditCount==='function') autoEditCount();" \
        in lift_fn(out, "markDirty")
    sched = lift_fn(out, "scheduleAutosave")
    assert ("if(autoMode==='edits'&&autoEdits>=autoEditsN) "
            "soon=Math.min(soon||400,400);") in sched
    # the readout is the button's tooltip and dot; its pill only when it
    # needs you
    st = lift_fn(out, "status")
    assert "try{statusSay();}finally{saveMirror();}" in st
    mirror = lift_fn(out, "saveMirror")
    assert "b.classList.toggle('sv-dirty',dirty);" in mirror
    css = assets.load("css/deck.css")
    assert ".deck-status:not(.unsaved){display:none!important;}" in css
    # with a group, its two take Save now's place
    assert "var nw=$('#sv-now'); if(nw) nw.hidden=on;" in lift_fn(
        out, "saveGroupSync")


def test_undo_and_redo_are_beside_the_zoom():
    html = assets.deck_html()
    zb = html.split('id="deck-zoombar"')[1].split("</span>\n    <button")[0]
    assert zb.index('id="dc-undo"') < zb.index('id="dc-redo"') < zb.index(
        'id="zoom-out"')


def test_search_is_on_the_right_and_find_and_replace_is_beside_it():
    html = assets.deck_html()
    qat = html.split('<div class="deck-qat" id="deck-qat"')[1].split(
        '<div class="rbn-tabs" id="rbn-tabs"')[0]
    assert qat.index('id="rbn-search"') < qat.index('id="deck-status"')
    # and Save is beside Present
    strip = html.split('<div class="rbn-tabs" id="rbn-tabs"')[1]
    assert strip.index('id="dc-save"') < strip.index('id="dc-play"')
    assert '><i data-ic="find"></i> Find &amp; replace</button>' in qat
    out = assets.deck_js()
    # by way of cmdFindWords: on a notes page the words go to the page's own
    # Search notes
    assert "cmdFindWords(q);" in lift_fn(out, "cmdFindRow")
    assert "if(window.SemDeckFind) window.SemDeckFind(q);" in lift_fn(
        out, "cmdFindWords")
    # on File control only the project's files are looked in: Find & replace
    # is of the file behind the page
    paint = lift_fn(out, "cmdPaint")
    assert "if(!cmdOnFiles()) list.appendChild(cmdFindRow(q));" in paint
    assert "cmdProjRows(list,q);" in paint
    assert "if(typeof q==='string'&&q) qi.value=q;" in out
    for iid in ("find-range", "find-from", "find-to", "find-case",
                "find-word", "find-rep", "find-repall"):
        assert f'id="{iid}"' in html, iid


def test_find_looks_only_in_the_slides_asked_for():
    got = _run("""
      var cur=3,pres={slides:[{},{},{sec:'a'},{sec:'a'},{sec:'a'},{}]};
      function sectionRuns(){return [{id:'',at:0,n:2},{id:'a',at:2,n:3},
        {id:'',at:5,n:1}];}
      var rgSel={value:'all'},rgFrom={value:''},rgTo={value:''};
      function pick(){return pres.slides.map(function(_,i){return i;})
        .filter(inRange);}
      var all=pick();
      rgSel.value='here';var here=pick();
      rgSel.value='span';rgFrom.value='5';rgTo.value='2';var span=pick();
      rgFrom.value='';rgTo.value='';var open=pick();
      console.log(JSON.stringify({all:all,here:here,span:span,open:open}));
    """, ("inRange",))
    assert got["all"] == [0, 1, 2, 3, 4, 5]
    assert got["here"] == [2, 3, 4]
    # a span typed backwards is the same span; an empty one is all
    assert got["span"] == [1, 2, 3, 4]
    assert got["open"] == [0, 1, 2, 3, 4, 5]
    out = assets.deck_js()
    assert "if(!inRange(si)) return;" in lift_fn(out, "fields")


def test_the_tab_rows_right_end_is_one_height():
    """The present button with its drop-down arrow is aligned, the back and
    forward buttons sit at the same height, and the collapse ribbon button is
    full size."""
    css = assets.load("css/deck.css")
    block = css.split("/* ---- Right end of the tab row")[1]
    assert ".rbn-tabs .rbn-fold{height:24px;min-height:0;margin:0;" in block
    assert ".rbn-tabs .rbn-fold{width:26px;padding:0;" in block
    assert ".rbn-tabs .deck-zoombar .zb-hist{align-self:center;" in block


def test_a_talks_group_folds_its_presentation_tabs():
    app = assets.load("js/app.js")
    place = lift_fn(app, "tabsPlaceIn")
    assert ("var hide=!!e.hide||(!!g&&!!g.folded&&el.classList.contains("
            "'pz-rtab')") in place
    # and its folded count is its presentations, not the one hidden tab
    assert "if(rd) n+=rd-(u.el[seq[j].k].classList.contains('pz-lead')?1:0);" \
        in place


def test_tabs_at_the_side_is_a_file_row():
    """The "tabs at side" button is in the file options with App, not
    somewhere people have quick access to."""
    for html in (assets.deck_html(), assets.load("html/page.html")):
        assert 'class="dc-mi jv-tabsat" type="button"' in html
    app = assets.load("js/app.js")
    assert "document.addEventListener('click',tabsAtToggle,true);" in app
    assert "setFilesAt(filesAt()==='side'?'top':'side');" in lift_fn(
        app, "tabsAtToggle")
    css = assets.load("css/app.css")
    assert "#ot-files-side{display:none!important;}" in css
    assert 'body.files-side .jv-tabsat::before{content:"\\2713  ";' in css
