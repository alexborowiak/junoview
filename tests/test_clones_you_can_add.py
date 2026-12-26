"""Clones can be added, and what they share.

A clone set can be extended from a button as well as from the canvas
right-click menu. A clone placed from the definition has its content, and
changing the original changes all of them without a separate push.
"""

from __future__ import annotations

import json
import subprocess

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets


def test_a_selected_object_has_a_direct_linked_copy_door():
    html = assets.deck_html()
    assert 'id="fmt-cmp-add"' in html
    assert "<span>Clone</span></button>" in html
    out = assets.deck_js()
    # the pane keeps a source across slides; the contextual split button is
    # the short route for one selected object
    assert "    show('#fmt-cmp-addwrap',isNum&&selCount>=1);" in out
    assert "    show('#fmt-cmp-add-caret',isNum&&selCount>=1);" in out
    assert 'data-pane="linkpane"' in html
    assert "  function cmpPaneAdd(){" in out
    assert "+'#fmt-cmp-addwrap #fmt-cmp-add #fmt-cmp-add-caret '" in out
    assert "+'#fmt-cmp-link #fmt-cmp-unlink #fmt-info '" in out
    assert "      e.stopPropagation();cmpCloneNow();});" in out
    assert "      e.stopPropagation();cmpAddMenu(ac);});" in out


def test_exact_links_can_be_chosen_before_the_copy_is_created(out):
    # the caret holds the Link pop-up's whole grid itself, so there is no
    # separate "Choose exact links..." step
    assert "row('Choose exact links\\u2026'" not in out
    assert "  function lnkCloneDraftMenu(btn){" not in out
    assert "      lnkTypeGrid(gridHost,now,function(k,on){" in out
    assert "      else {draft=keys.slice();cmpLastSet('share',draft);}" in out
    # a set already made changes what it shares in place
    assert "      if(def){cmpTypesSet(a.cmp,keys,cur,a.cinst);refresh();}" in out
    # the bundles stay, as quick picks above the grid
    assert "b.type='button';b.className='dbtn cmp-quick-b';" in out
    assert "var LNK_TYPE_GROUPS=[" in out
    assert "if(r[0]==='text') return 'All text settings';" in out
    assert "if(LNK_OVERLAPS[k]) return LNK_OVERLAPS[k].slice();" in out
    assert "var down=below>=mh||below>=above||" in out
    assert "menu.style.maxHeight=Math.floor(room)+'px'" in out
    assert "menu.style.overflowY='auto'" in out


def test_the_add_menu_offers_here_every_slide_and_after(out):
    assert "  function cmpAddMenu(btn){" in out
    assert "    here:['On this slide, beside it'," in out
    assert "    every:['On every slide'," in out
    assert "    after:['On every slide after this one'," in out
    # the next slide, the ones before, this section, a list
    assert "    next:['On the next slide'," in out
    assert "    before:['On every slide before this one'," in out
    assert "    section:['On every slide in this section'," in out
    assert "    list:['On the slides you list\\u2026'," in out
    assert "  function cmpPlaceMany(id,where,from,list){" in out
    assert "  function cmpFreeSlides(id){" in out
    # one history entry for the lot
    assert ("        if(cmpPlace(id,at,si,from,true)) n++;\n"
            "      });\n"
            "    }\n"
            "    if(!n) return 0;\n"
            "    markDirty();refresh();") in out
    # the canvas menu and the Layers pane open the same doors
    assert "        row('Add a clone','',function(){cmpCloneNow();}," in out
    assert "        row('Clone options\\u2026','',function(){cmpAddMenu(null);}," in out
    assert "      function(b){cmpAddMenu(b);});" in out


def test_a_set_is_made_with_its_kind_chosen_not_a_prompt(out):
    # the button makes the set (named for what it is) with the bundle
    # chosen last, and adds the clone, as one undo step
    assert "  function cmpCloneNow(where,list){" in out
    # grid rows are stored as a set stores them (Size, one spot)
    assert ("      id=cmpDefine(cmpAutoName(idxs),idxs,Array.isArray(L.share)\n"
            "        ?cmpTypesStore(L.share):L.share,{quiet:true});") in out
    assert "    if(!n&&made){markDirty();refresh();}" in out
    assert "  function cmpMakeMenu(" not in out
    assert "prompt('Name for this set of clones:'" not in out
    assert "prompt('Name for the component:'" not in out
    # the three kinds are bundles of switches, with two more
    assert "  var CMP_PRESETS=[" in out
    assert "    ['look','Same look',['text','fill','size','turn']," in out
    assert "    ['place','Same place',['size','place']," in out
    assert ("    ['both','Same look and place',"
            "['text','fill','size','place','turn'],") in out


def test_what_the_clones_share_is_on_the_definition(out):
    # an old set's `link` reads as the switches it meant
    # (test_clone_link_switches runs it)
    assert "  function cmpLinks(def){" in out
    assert "    if(l!=='place'){on.text=true;on.fill=true;on.turn=true;}" in out
    assert "  function cmpHasPlace(def){return !!cmpLinks(def).place;}" in out
    assert "    if(cmpHasPlace(def)){def.x=bb.l;def.y=bb.t;}\n" in out
    # a place-linked set's origin is the definition's spot, on every slide
    assert "      if(cmpHasPlace(def)&&def.x!=null){ox=def.x;oy=def.y||0;}" in out
    assert ("    if(cmpHasPlace(def)&&def.x!=null){ox=def.x;oy=def.y||0;}"
            "   /* a place-linked set uses its remembered spot */") in out
    assert ("    if(cmpHasPlace(def)){def.x=bb.l;def.y=bb.t;}"
            "   /* the spot */") in out
    # a place-linked clone keeps its own look: only what is linked is
    # carried
    assert "          cmpCarry(a,it,srcBy[k],L,nextOrd,def.loose);" in out
    assert "  function cmpSetLinks(id,keys,si,inst){" in out
    # a second place-linked clone on the same slide would sit on top of the
    # first, so that row is greyed and the button goes to the next slides
    # instead
    assert "      whereRows.here.disabled=on;" in out
    assert "    if(where==='here'&&cmpHasPlace(def)) where='after';" in out


def test_following_is_live(out):
    """markDirty pushes from a selected clone before the history entry,
    so undo is one step and the draft holds the synced deck."""
    assert "    if(!quiet&&typeof cmpFollowSel==='function') cmpFollowSel();" in out
    assert "  function cmpFollowSel(){" in out
    assert "    if(cmpFollowing||mode!=='edit') return;" in out
    # what is pushed is the object as the file has it, not the step the
    # stage shows
    assert ("      try{stpBareFor(function(){"
            "cmpPush(a.cmp,cur,a.cinst,true);});}") in out
    assert "      finally{cmpFollowing=false;}" in out
    # a quiet sync writes no history and refills the layer that exists
    assert ("    if(quiet){if(n) cmpRepaint(onCur);}\n"
            "    else {markDirty();refresh();}") in out
    assert "      if(l){renderAnnots(l,pres.slides[cur]);paintSel(l);}" in out


def test_a_placed_clone_has_the_original_s_content(out):
    assert "  function cmpSeed(src,it){" in out
    assert "    var a=src?deep(src.stp?stpBare(src):src):{};" in out
    assert ("  var CMP_NOT_COPIED=['cmp','ci','cinst','cap','capOf',"
            "'grp','oid','anim',") in out
    assert "    var src=from||cmpInstances(id)[0]||null,srcBy={};" in out
    assert "      var a=cmpSeed(srcBy[n],it);" in out


def test_the_format_says_what_link_means():
    fmt = open("DECK-FORMAT.md", encoding="utf-8").read()
    assert "{id: {name, w, h, items, links, link, x, y}}" in fmt
    assert "`link` says what the clones share" in fmt
    from junoview.notebook import deck_schema
    text = str(deck_schema.__dict__.get("PRES_KEYS") or "")
    src = open(deck_schema.__file__, encoding="utf-8").read()
    assert "link, x, y}}" in src
    assert "'place' (one spot, x/y, on every " in src
    assert text is not None


def test_a_second_clone_goes_beside_the_first(tmp_path):
    """Whole and clear of the others: right, else left, below, above, and
    clear of the slide's other objects if one of those is. With no such room
    it goes over the first, a little offset."""
    engine = js_engine()
    if engine is None:
        pytest.skip("JavaScript engine unavailable")
    cmd, env = engine
    js = assets.load("js/deck/40-captions-and-components.js")
    script = tmp_path / "check.js"
    script.write_text(
        "var cur=0,boxes=[],pres={slides:[{annots:[{k:'rect'}]}]},other=null;"
        "\nfunction at(l,t,r,b){return {left:l,top:t,right:r,bottom:b,"
        "width:r-l,height:b-t};}\n"
        "var layer={getBoundingClientRect:function(){return at(0,0,100,100);},"
        "querySelectorAll:function(){return other?[{dataset:{idx:'0'},"
        "getBoundingClientRect:function(){return other;}}]:[];}};\n"
        "var stage={querySelector:function(){return layer;}};\n"
        "function cmpInstances(){return boxes.map(function(b,i){"
        "return {si:0,inst:i};});}\n"
        "function cmpInstBox(si,id,i){return boxes[i];}\n"
        + lift_fn(js, "cmpMid") + "\n" + lift_fn(js, "cmpBeside") + """
function go(w,h,list,o){boxes=list;other=o||null;
  var p=cmpBeside('a',{w:w,h:h},list[0]);
  return [p.x-w/2,p.y-h/2];}
console.log(JSON.stringify([
  go(20,20,[{l:10,t:10}]),
  go(20,20,[{l:75,t:10}]),
  go(20,20,[{l:10,t:10},{l:32,t:10}]),
  go(90,30,[{l:5,t:65}]),
  go(90,90,[{l:2,t:2}]),
  go(20,20,[{l:40,t:40}],at(65,40,80,60)),
  go(20,20,[{l:40,t:40}],at(0,0,100,100))]));""", encoding="utf-8")
    done = subprocess.run(cmd + [str(script)], env=env, capture_output=True,
                          text=True, encoding="utf-8", timeout=30)
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == [
        [32, 10], [53, 10], [10, 32], [5, 33], [5, 5], [18, 40], [62, 40]]
