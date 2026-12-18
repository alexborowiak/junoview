"""Contents in a grid, the talk as a tab group, and the way across.

Contents shows the file size and number of slides in an aligned grid, with
an overall row at the top and the settings here. The thumbnails have a
heading for each group, and slides with no section are not labelled "(no
section)". The slide sorter is under View only.

Which move crosses into another presentation, and what playFlip is then
handed, runs (pzCross / pzCrossTake, against stubs).
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets
from test_one_talk_made_of_parts import _run


def test_the_talk_is_a_tab_group_of_its_presentations():
    out = assets.deck_js()
    sync = lift_fn(out, "pzTabsSync")
    assert "APP.tabsGather(['pres:'+lead],lead)" in sync
    top = lift_fn(out, "pzTopDoor")
    # a tab per presentation after the talk's, which is hidden; no Contents
    # tab (the group's label is Contents); and the talk's x on the lit tab
    assert "presBefore" not in top and "'Contents'" not in top
    assert "r.dataset.presAfter=lead;r.dataset.run=t.key;" in top
    assert "APP.tgLabelHook=pzLabelHook;" in lift_fn(out, "pzBoot")
    css0 = assets.load("css/deck.css")
    assert ".top-pres-tab.pz-rtab:not(.current) .tab-b{display:none;}" in css0
    assert "if(own) own.classList.add('pz-lead');" in top
    assert "shtGo(t.key);" in top and "shtMenu(now,e);" in top
    assert "x.click();" in top
    app = assets.load("js/app.js")
    units = lift_fn(app, "tabsUnits")
    assert "el.dataset.presAfter!=null" in units
    assert "(u.riders[ak]||(u.riders[ak]=[])).push(el);" in units
    assert ("'.top-pres-tab.current:not(.pz-lead)'"
            in lift_fn(app, "keepTabInView"))
    css = assets.load("css/deck.css")
    assert ".top-pres-tab.pz-lead{display:none!important;}" in css
    # the lit tab follows the slide, and a press on one from Contents
    # goes there (Contents shuts itself)
    assert "pzRunTabsLit();" in lift_fn(out, "pzSync")
    assert ".pz-rtab," in lift_fn(out, "partsOutside")


def test_contents_is_one_grid_with_its_total_at_the_top():
    out = assets.deck_js()
    pc = lift_fn(out, "partContents")
    for col in ("'Presentation'", "'Slides'", "'Size'", "'Stored'"):
        assert col in pc, col
    assert pc.index("ct-total") < pc.index("ct-list") < pc.index("ct-add")
    assert "hd.appendChild(ctCell('ct-c-n',String(partRowSlides(t))));" in pc
    # adding more is under the list, not at the title's far end
    op = lift_fn(out, "openParts")
    assert "prt-add" not in op.split("var first=")[0]
    assert "prt-sub" not in op
    css = assets.load("css/deck.css")
    grid = css.split(".ct-cols,.ct-total,.ct-hd{")[1].split("}")[0]
    assert ("grid-template-columns:18px 20px minmax(0,1fr) 56px 72px "
            "minmax(290px,auto);" in grid)


def test_the_settings_are_on_contents_and_back_in_their_dialog_after():
    out = assets.deck_js()
    op = lift_fn(out, "openParts")
    assert "var pb=$('#pz-body'); if(pb) set.appendChild(pb);" in op
    close = lift_fn(out, "partsClose")
    assert "box.insertBefore(pb,$('.aa-foot',box));" in close
    assert "set.scrollIntoView(" in lift_fn(out, "pzSettings")
    html = assets.deck_html()
    assert '<div class="pz-body" id="pz-body">' in html
    for iid in ("pz-show-tabs", "pz-show-thumbs", "pz-show-bottom",
                "pz-xtr", "pz-xcard"):
        assert f'id="{iid}"' in html, iid
    assert "<b>Hide the bottom tabs until you point at them</b>" not in html
    assert ("<b>Show the bottom tabs only when the mouse is near</b>"
            in " ".join(html.split()))


def test_into_the_next_presentation_presenting():
    got = _run("""
      var pzXferAt=-1,pzXferKind='';
      var mode='view',cur=0,pres={name:'T',slides:[{},{},{sec:'a'},{sec:'a'}],
        xfer:{tr:'fade',card:1}},cards=0;
      function binderOn(){return '';}
      function pzCrossCard(){cards++;}
      var out=[];
      function step(to){var p=cur;cur=to;pzCross(p);out.push(pzCrossTake());}
      step(1);step(2);step(3);step(2);step(1);
      mode='edit';step(2);
      pres.xfer={tr:'spin'};mode='view';step(1);
      console.log(JSON.stringify({out:out,cards:cards}));
    """, ("pzXfer", "pzRunOf", "pzCross", "pzCrossTake",
          "transBase", "transDirs", "transDirOf", "transWith", "transCross"))
    # only a move from one presentation's slides into another's, and only
    # presenting; a transition it does not know is none
    assert got["out"] == ["", "fade", "", "", "fade", "", ""]
    assert got["cards"] == 2
    out = assets.deck_js()
    assert ("if(typeof partShowNote==='function') partShowNote();\n"
            "    /* and, into another presentation, the talk's way "
            "across */\n    if(typeof pzCross==='function') pzCross(prev);"
            ) in out
    flip = lift_fn(out, "playFlip")
    assert "if(!kind&&xk){kind=xk;dur=transDefMs(xk);}" in flip
    norm = lift_fn(out, "normPres")
    assert "if(xf.tr||xf.card) out.xfer=xf;" in norm


def test_every_presentation_heads_the_thumbnails():
    out = assets.deck_js()
    heads = lift_fn(out, "partTalkHeads")
    assert "(pres.slides||[]).some(function(s){return !!(s&&s.sec);})" in heads
    assert "sectionRuns" not in heads and "partIds" not in heads
    assert "el.classList.add('linked','film-own-sec');" in out
    assert "partTalkHeads()?partOwnBase():'(no section)'" in lift_fn(
        out, "openOverview")
    # the slide sorter's door is View's, not the thumbnails'
    html = assets.deck_html()
    assert '<button class="dbtn rbn-sm" id="where-btn" hidden' in html
    assert "{sel:'#where-btn'" not in assets.load("js/app.js")


def test_headings_off_is_no_headings_and_none_merges():
    """With headings off there are no headings, and no presentation merges
    into another. The heading's remove-divider button is not offered: it
    would merge two presentations. The rename one stays, and its words say
    what the heading is: a linked one is a presentation, any other the
    section that Add section made."""
    out = assets.deck_js()
    film = lift_fn(out, "renderFilm")
    assert "var heads=typeof pzThumbsOn!=='function'||pzThumbsOn();" in film
    assert "if(heads) runs.forEach(function(r){" in film
    sec = lift_fn(out, "secRow")
    assert "'Rename this presentation'" in sec
    assert "'Rename this section'" in sec
    menu = lift_fn(out, "openFilmMenu")
    assert "menuHead(m,'this '+rw);" in menu
    assert "?'presentation':'section';" in menu
