"""Linked presentations are read only until you say.

Creating a new presentation makes it part of this one. "Link presentation
in" brings it up as a linked presentation, read only, with a link
appearing above each slide from that presentation. Clicking a read-only
slide says "these slides are from another presentation and are read
only", with "enable edits here" or "make a copy here". Save has options
for just this presentation or the grouped presentation. Labels carry no
ellipsis.

What goes back to the linked presentation when its slides are edited here
runs against stubs (test_one_talk_made_of_parts.py's harness): the slides,
their sections there, their masters, and that the next look finds nothing
changed.
"""

from __future__ import annotations

import re

from helpers_js import lift_fn
from junoview import assets
from test_one_talk_made_of_parts import _MODEL, _run

_BACK = _MODEL + ("partWriteBack", "partsWriteBack")

_STUB = """
  var DRAFTS={},META={},OWED=[];
  function draftSet(n,j){DRAFTS[n]=j;DECKS[n]=JSON.parse(j);return true;}
  function deckMetaSet(n,o){META[n]=o;}
  function deckHomeOf(n){return 'project';}
  function cpsColKept(n){OWED.push(n);}
  DECKS.Methods={name:'Methods',
    sections:{a:{name:'Intro',trans:'fade'},b:{name:'Results'}},
    masters:{m1:{name:'Dark',bg:'#000'}},
    slides:[T('m1'),T('m2'),T('m3')]};
  DECKS.Methods.slides[0].sec='a';DECKS.Methods.slides[0].sid='x1';
  DECKS.Methods.slides[0].cuts=['k'];
  DECKS.Methods.slides[1].sec='b';DECKS.Methods.slides[1].sid='x2';
  DECKS.Methods.slides[1].mast='m1';
  DECKS.Methods.slides[2].sec='b';DECKS.Methods.slides[2].sid='x3';
  pres={name:'Talk',slides:[T('title')],masters:{m4:{name:'Mine',bg:'#fff'}},
    sections:{s9:{name:'Methods',link:{deck:'Methods',sig:'',at:0}}}};
  partApply('s9',partLook('s9'));
"""


def test_read_only_until_edits_are_enabled_then_they_go_back():
    got = _run(_STUB + """
      var locked=pres.slides[1].annots[0].lock;
      /* read only: nothing goes back, however it differs */
      pres.slides[1].annots[0].text='changed';
      var none=partsWriteBack();
      pres.sections.s9.link.edit=1;
      pres.slides.forEach(function(s){
        if(s.lk==='s9') s.annots.forEach(partUnlockAnnot);});
      var back=partsWriteBack(),again=partsWriteBack();
      /* a slide added in the part is the part's, and goes back too */
      var add=T('new');add.sec='s9';pres.slides.splice(3,0,add);
      partNorm();
      partsWriteBack();
      var m=DECKS.Methods;
      partsRefresh(false);
      console.log(JSON.stringify({locked:locked,none:none,back:back,
        again:again,owed:OWED,m:m,why:partState.s9.why,
        sig:pres.sections.s9.link.sig===partSig(pres.slides.filter(
          function(s){return s.lk==='s9';}),pres.masters)}));
    """, _BACK)
    assert got["locked"] == 1
    assert got["none"] == []
    assert got["back"] == ["Methods"] and got["again"] == []
    # owed to its own home, as a closed deck with a change is
    assert got["owed"] == ["Methods", "Methods"]
    m = got["m"]
    texts = [s["annots"][0]["text"] for s in m["slides"]]
    assert texts == ["changed", "m2", "new", "m3"]
    one, two, new, three = m["slides"]
    # each slide goes back to the section, versions and arrival it had
    assert one["sec"] == "a" and one["cuts"] == ["k"] and "trans" not in one
    assert two["sec"] == "b" and new["sec"] == "b" and three["sec"] == "b"
    # never this talk's marks or locks
    for s in m["slides"]:
        assert "lk" not in s
        assert all("lkLock" not in a and "lock" not in a
                   for a in s["annots"])
    # the master is matched there by what it looks like
    assert two["mast"] == "m1" and list(m["masters"]) == ["m1"]
    # and the next look finds both the same: no "changed here" question
    assert got["why"] == "current" and got["sig"]


def test_a_linked_slide_is_covered_and_its_click_is_the_menu():
    out = assets.deck_js()
    shield = lift_fn(out, "partShield")
    for bit in ("if(partLink(id).edit) return;",
                "sh.className='lk-shield';sh.title=LK_RO;",
                "partRoMenu(id,null,e)"):
        assert bit in shield, bit
    # no tab on the slide's edge any more ("It gets in the way")
    assert "lk-bar" not in out and ".lk-bar" not in assets.load(
        "css/deck.css")
    # the slide column's chip is the menu too, never the presentation
    # opened at once ("too easy to do")
    chip = lift_fn(out, "partChipClick")
    assert "partRoMenu(b.dataset.sec,b,null)" in chip
    assert "partEdit(" not in chip
    assert ("var LK_RO='These slides are from another presentation and "
            "are read only';") in out
    menu = lift_fn(out, "partRoMenu")
    for verb in ("'Enable edits here'", "'Make a copy here'",
                 "'Stop editing here'", "partEditAsk(id)",
                 "partEmbedAsk(id)", "setTimeout(function(){"):
        assert verb in menu, verb
    # drawn with every slide in the editor
    assert ("if(mode==='edit'&&typeof partShield==='function') "
            "partShield(slideEl);") in out
    # written back before this deck's own draft
    w = lift_fn(out, "writeDraftNow")
    assert w.index("partsWriteBack()") < w.index("draftSet(")
    # the flag survives a load
    assert "if(d.link.edit) keep[k].link.edit=1;" in out
    css = assets.load("css/deck.css")
    assert ".deck.editing .slide>.lk-shield{position:absolute;inset:0;z-index:8;" in css
    # a part edited here keeps its order with it
    assert "if(id&&!partEditable(id)){toast(partSays(id),6000);return true;}" \
        in lift_fn(out, "partGuardMove")


def test_new_presentation_is_part_of_this_one():
    out = assets.deck_js()
    new = lift_fn(out, "partNewHere")
    assert "secMap()[id]={name:v};" in new and "link" not in new
    assert "function partNew(" not in out
    # the bar's Add makes new files, in a folder; a new heading in this
    # presentation is the strip's Section button
    for where in ("partContents",):
        assert "partNewHere(" in lift_fn(out, where), where
    # the ribbon's Section is that same button
    assert "on('pz-new',function(){$('#film-sec').click();});" \
        in lift_fn(out, "pzBoot")


def test_save_offers_this_one_or_the_whole_group():
    html = assets.deck_html()
    menu = html[html.index('id="target-menu"'):html.index('id="sv-name"')]
    assert ">Just this presentation</button>" in menu
    assert ">All the open presentations together</button>" in menu
    out = assets.deck_js()
    names = lift_fn(out, "saveGroupNames")
    assert "binderRec(bn)" in names and "partLinksOf(pres)" in names
    grp = lift_fn(out, "saveGroup")
    assert grp.index("flushDraftWrite();") < grp.index("saveBtn.click();")
    # the click asks again for a lapsed grant, each file is written once,
    # and the toast names any that were not (it must not say "Saved"
    # always)
    assert "if(files.length&&deckDir) asks.push(permAsk(deckDir));" in grp
    assert "return Promise.all([files.length?fileOwedWrite():null," in grp
    assert "var bad=files.filter(function(nm){return !!fileOwed[nm];})" \
        in grp
    assert "could not be written" in grp
    assert "function saveClosedNow(" not in out
    assert "saveGroupSync();" in out


def test_no_label_ends_in_an_ellipsis():
    """'why do you keep adding elipsis. So many things have ... after it'."""
    for html in (assets.deck_html(), assets.load("html/page.html")):
        name = html[:40]
        body = re.sub(r"<!--.*?-->", "", html, flags=re.S)
        bad = re.findall(r"[A-Za-z)](?:&#8230;|&hellip;|…)\s*<", body)
        assert not bad, (name, bad[:5])
    out = assets.deck_js()
    assert not re.search(r"\b(?:row|shtMenuRow|partBtn)\('[^']*…'", out)
    # a button or a menu row with an icon before its words, or a menu first
    assert not re.findall(
        r"\b(?:pjtMenuRow|pfBtn|partBtn|shtMenuRow)\("
        r"(?:m,)?(?:(?:\|\|)?bic\('\w+'\))*(?:'\w+')?,?\s*'[^'\n]*\u2026'", out)


def test_the_combine_tab_has_no_list_and_each_tab_menu_says_read_only():
    """The Combine tab has no list, and each tab menu says read only."""
    html = assets.deck_html()
    assert 'id="pz-list"' not in html and 'id="pz-contents"' not in html
    out = assets.deck_js()
    assert "function pzListSync(" not in out
    menu = lift_fn(out, "shtMenu")
    assert "if(anchor){overlayMount(anchor,m);return;}" in menu
    assert "say.textContent=partEditable(t.id)" in menu
    # Saved here -> Linked, from the menu now the Kind choice is gone. A
    # new presentation goes in the binder and is never linked back in.
    assert ":'Move to a new presentation'," in menu
    assert "folderMakeSection(t.id);" in menu and "partMake(" not in menu


def test_contents_is_in_the_slides_place_and_greys_the_ribbon():
    out = assets.deck_js()
    op = lift_fn(out, "openParts")
    for bit in ("var wrap=$('#deck-stagewrap');", "(wrap||deckEl).appendChild(ov);",
                "partsFit();", "deckEl.classList.add('ct-open');",
                "document.addEventListener('pointerdown',partsOutside,true);",
                # a door pressed again shuts it
                "if($('#deck-parts')){partsClose();return;}"):
        assert bit in op, bit
    assert "document.body.appendChild(ov);" not in op
    fit = lift_fn(out, "partsFit")
    assert "ov.style.top=st.offsetTop+'px';ov.style.height=st.offsetHeight+'px';" in fit
    shut = lift_fn(out, "partsClose")
    assert "deckEl.classList.remove('ct-open');" in shut
    outside = lift_fn(out, "partsOutside")
    assert "ov.contains(t)" in outside and "partsClose();" in outside
    css = assets.load("css/deck.css")
    assert ".deck.ct-open #edit-tools .rbn-grp{opacity:.38;pointer-events:none;" in css
    assert ".deck-parts{position:absolute;left:0;right:0;z-index:125;" in css


def test_contents_rows_drag_and_say_where_their_slides_live():
    out = assets.deck_js()
    ct = lift_fn(out, "partContents")
    for bit in ("grip.title='Drag to reorder';",
                "grip.addEventListener('pointerdown',function(){row.draggable=true;});",
                "shtMoveTab(d.run,e.clientY<r.top+r.height/2?i:i+1);",
                "ctMoveSlide(d.slide,t,", "whereW.textContent=partWhere(t);",
                "setTimeout(function(){shtMenu(t,null,chip);},0);",
                "partsClose();shtGo(t.key);",
                "partFmtBytes(partRowBytes(t))", "ctTiles(t,row)"):
        assert bit in ct, bit
    for gone in ("Kind", "This one", "'Here'", "'Up'", "'Down'"):
        assert gone not in ct, gone
    where = lift_fn(out, "partWhere")
    # where the slides are stored, named
    for w in ("'In this file'", "'Linked file, read only'",
              "'Linked file, editable'"):
        assert w in where, w
    # an open Contents follows the deck, but not mid-drag
    assert "||ctDrag) return;" in lift_fn(out, "partsLive")
    assert "partsLive();" in lift_fn(out, "pzSync")
    got = _run("""
      console.log(JSON.stringify([partFmtBytes(512),partFmtBytes(4096),
        partFmtBytes(3*1048576),partFmtBytes(30*1048576)]));
    """, ("partFmtBytes",))
    assert got == ["512 B", "4 KB", "3.0 MB", "30 MB"]


def test_a_slide_drags_from_one_presentation_into_another():
    got = _run(_STUB + """
      var said=[],activePane=0,selAnnot=null,selSet=[];
      function toast(m){said.push(m);}
      function markDirty(){} function refresh(){}
      function partSays(id){return 'read only: '+partLink(id).deck;}
      pres.slides.push(T('own2'));pres.sections.s5={name:'Extra'};
      pres.slides.push(T('x1'));pres.slides[5].sec='s5';
      /* title, *m1, *m2, *m3, own2, x1(s5) */
      var intoX=ctMoveSlide(0,{id:'s5',at:5,n:1});
      var w1=words(),sec=pres.slides[5].sec;
      /* out of a read-only linked part: refused, and said */
      var outRo=ctMoveSlide(1,{id:'',at:3,n:1});
      /* into it: refused too */
      var inRo=ctMoveSlide(3,{id:'s9',part:true,deck:'Methods',at:0,n:3});
      console.log(JSON.stringify({intoX:intoX,w1:w1,sec:sec,cur:cur,
        outRo:outRo,inRo:inRo,said:said}));
    """, _BACK + ("ctMoveSlide",))
    assert got["intoX"] is True
    assert got["w1"] == ["*m1", "*m2", "*m3", "own2", "x1", "title"]
    assert got["sec"] == "s5" and got["cur"] == 5
    assert got["outRo"] is False and got["inRo"] is False
    assert got["said"] == ["read only: Methods", "“Methods” is read only here"]


def test_contents_has_a_door_wherever_they_are_shown():
    html = assets.deck_html()
    # at the very top of the thumbnails, in the accent; first on the bar
    assert html.index('id="film-contents"') < html.index('id="film-head"')
    assert html.index('id="sht-contents"') < html.index('id="sht-tabs"')
    assert 'id="mi-parts"' in html and ">Contents</button>" in html
    css = assets.load("css/deck.css")
    assert ("background:color-mix(in srgb,var(--accent) 22%,transparent);"
            in css.split(".film-contents{")[1].split("}")[0])
    out = assets.deck_js()
    doors = lift_fn(out, "pzDoorsSync")
    # A project's files open from its prominent bottom project button; the
    # door over the thumbnails stands in for the bar's while the bar is
    # put away, so Contents is never on screen twice
    assert ("var on=!!n&&pzCfg().thumbs&&!binderOn()\n"
            "        &&!deckEl.classList.contains('sheets-on');") in doors
    assert ("if(had===off&&typeof pzDoorsSync==='function') pzDoorsSync();"
            in out)
    boot = lift_fn(out, "pzBoot")
    for d in ("sht-contents", "film-contents"):
        assert f"on('{d}',pzContents);" in boot, d
    # the top tabs: the talk's group label (pzLabelHook)
    assert "pzContents();" in lift_fn(out, "pzLabelHook")
    assert "if(typeof pzTopDoor==='function') pzTopDoor(top);" in out
    app = assets.load("js/app.js")
    assert "el.dataset.presBefore!=null" in lift_fn(app, "tabsUnits")
    assert ("(u.before[e.k]||[]).concat([u.el[e.k]],u.riders[e.k]||[])"
            in lift_fn(app, "tabsPlaceIn"))
