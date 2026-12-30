"""Clone links: what the clones share, one switch at a time.

A set's definition lists its switches (`links`): content, text style, fill
and border, size, position, rotation, crop and animation. A set with no
`links` reads its old `link` as the bundle of switches it meant. The
switches are on the Object tab while a clone is selected, one pressed
button per link.

The link rules are run here, lifted out of the deck as they ship, in a JS
engine (helpers_js); the controls are pinned as text.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import (
    effects_js,
    js_engine,
    lift_fn,
    lift_var,
    shapes_js,
)
from junoview import assets

SWITCHES = ["content", "text", "fill", "size", "place", "turn", "crop",
            "anim"]


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    lifted = shapes_js() + effects_js() + "\n".join(
        [lift_fn(src, "deep"), lift_var(src, "MATCH_PROPS"),
         lift_var(src, "CMP_SKIP"), lift_var(src, "CMP_SWITCHES"),
         lift_var(src, "CMP_FIELDS"), lift_var(src, "CMP_OWN"),
         lift_var(src, "CMP_FINE_FIELDS"),
         lift_var(src, "CMP_LOOK"), lift_var(src, "CMP_PRESETS")]
        + [lift_fn(src, f) for f in
           ("cmpGroupOf", "cmpFineGroupOf", "cmpCarries", "cmpLinks",
            "cmpHasPlace", "cmpPresetKeys",
            "cmpPresetOf", "cmpLookOf", "cmpCopyField", "cmpOwn", "cmpCarry",
            "cmpShift")])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(lifted + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_an_old_set_reads_its_kind_as_the_switches_it_meant():
    got = _run("""
      function on(def){var L=cmpLinks(def);
        return CMP_SWITCHES.map(function(s){return s[0];})
          .filter(function(k){return L[k];});}
      console.log(JSON.stringify({
        none:on({}), look:on({link:'look'}), place:on({link:'place'}),
        both:on({link:'both'}), mine:on({link:'place',links:['crop']}),
        pre:[cmpPresetOf({}),cmpPresetOf({link:'place'}),
             cmpPresetOf({link:'both'}),cmpPresetOf({links:['text','fill']}),
             cmpPresetOf({links:['turn']})]}));
    """)
    # the old kinds behave as before: content, crop and animation are
    # never shared, and size always is
    assert got["none"] == ["text", "fill", "size", "turn"]
    assert got["look"] == ["text", "fill", "size", "turn"]
    assert got["place"] == ["size", "place"]
    assert got["both"] == ["text", "fill", "size", "place", "turn"]
    # a set that says its switches is read by them alone
    assert got["mine"] == ["crop"]
    assert got["pre"] == ["look", "place", "both", "style", ""]


def test_every_look_field_belongs_to_one_switch():
    """A field in the look no switch names would be copied by none and
    silently stop following -- so every one is grouped, and content is
    whatever is left."""
    got = _run("""
      var miss=CMP_LOOK.filter(function(p){
        return !cmpGroupOf(p,'text')||!cmpGroupOf(p,'arrow');});
      var keys=CMP_SWITCHES.map(function(s){return s[0];});
      console.log(JSON.stringify({miss:miss,keys:keys,
        presets:CMP_PRESETS.map(function(p){return p[0];}),
        line:[cmpGroupOf('color','arrow'),cmpGroupOf('color','text'),
              cmpGroupOf('style','rect'),cmpGroupOf('style','text'),
              cmpGroupOf('text','text'),cmpGroupOf('src','image')]}));
    """)
    assert got["miss"] == []
    assert got["keys"] == SWITCHES
    assert got["presets"] == ["look", "style", "place", "both", "all"]
    # a line's colour and dash are the line, not the words
    assert got["line"] == ["fill", "text", "fill", "text", "", ""]


def test_the_style_only_clone_keeps_its_own_words():
    """Changing the text colour of one clone updates them all, but each
    keeps its own content."""
    got = _run("""
      var src={k:'text',text:'Question 1',color:'#c00',b:1,size:28,
               x:5,y:5,w:40,cmp:'c1',ci:0,cinst:'i1'};
      var it={k:'text',props:cmpLookOf(src)};
      var a={k:'text',text:'Question 2',color:'#000',i:1,size:20,
             x:50,y:60,w:30,cmp:'c1',ci:0,cinst:'i2'};
      cmpCarry(a,it,src,cmpLinks({links:cmpPresetKeys('style')}),
        function(){return 9;});
      console.log(JSON.stringify(a));
    """)
    assert got["color"] == "#c00" and got["b"] == 1 and got["size"] == 28
    # italic was on this clone only: the model has none, so it goes
    assert "i" not in got
    assert got["text"] == "Question 2"
    assert (got["x"], got["y"], got["w"]) == (50, 60, 30)
    assert got["cinst"] == "i2"


def test_each_new_style_link_carries_only_what_it_names():
    got = _run("""
      var src={k:'text',font:'A',b:1,size:30,color:'#c00',txop:.4,
        align:'center',lh:1.5,bgc:'#fff',bgop:.3,bdc:'#000',bw:4,
        op:.8,shadow:'soft'};
      function take(k){var a={k:'text',font:'B',size:12,color:'#000',
          txop:1,align:'left',lh:1,bgc:'#333',bgop:1,bdc:'#444',bw:1,
          op:1,shadow:'hard'};
        var L={};L[k]=true;cmpCarry(a,{k:'text',props:cmpLookOf(src)},src,L,
          function(){return 1;});return a;}
      console.log(JSON.stringify({font:take('font'),size:take('textSize'),
        colour:take('textColor'),txop:take('textOpacity'),
        align:take('textAlign'),space:take('textSpace'),
        fill:take('boxFill'),bgop:take('bgOpacity'),
        border:take('border'),op:take('opacity'),shadow:take('shadow')}));
    """)
    assert got["font"]["font"] == "A" and got["font"]["b"] == 1
    assert got["font"]["size"] == 12
    assert got["size"]["size"] == 30 and got["size"]["color"] == "#000"
    assert got["colour"]["color"] == "#c00"
    assert got["txop"]["txop"] == .4
    assert got["align"]["align"] == "center"
    assert got["space"]["lh"] == 1.5
    assert got["fill"]["bgc"] == "#fff"
    assert got["bgop"]["bgop"] == .3
    assert (got["border"]["bdc"], got["border"]["bw"]) == ("#000", 4)
    assert got["op"]["op"] == .8
    assert got["shadow"]["shadow"] == "soft"


def test_a_clone_moves_on_clicks_and_in_a_group_of_its_own():
    got = _run("""
      var src={k:'rect',cmp:'c1',cinst:'i1',anim:{type:'appear',order:3},
        paths:[{at:3,k:'code','in':1,g:'m1',pts:[]},{at:4,k:'line',pts:[]}]};
      function take(more){
        var a=Object.assign({k:'rect',cmp:'c1',cinst:'i2'},more),n=20;
        cmpCarry(a,{k:'rect',props:{}},src,{anim:true},function(){return n++;});
        cmpCarry(a,{k:'rect',props:{}},src,{anim:true},function(){return n++;});
        return [a.anim,a.paths.map(function(p){return [p.at,p.g||''];})];}
      console.log(JSON.stringify([take({}),
        take({anim:{type:'fade',order:7},paths:[{at:7},{at:8}]})]));
    """)
    # the one that brings it in is on its entrance's click
    assert got[0] == [{"type": "appear", "order": 20},
                      [[20, "m1~i2"], [21, ""]]]
    assert got[1] == [{"type": "appear", "order": 7},
                      [[7, "m1~i2"], [8, ""]]]


def test_what_code_printed_follows_with_the_code():
    """A code box's `out` is its result, and other objects' the click they
    leave on, which stays each clone's own."""
    got = _run("""
      var src={k:'code',text:'print(2)',run:1,out:{ok:true,t:'2'},
               outfx:{type:'fade',at:3}},
        a={k:'code',text:'print(1)',run:1,out:{ok:true,t:'1'}},
        b={k:'text',text:'t',out:4};
      cmpCarry(a,{k:'code',props:{}},src,{content:true},
        function(){return 1;});
      cmpCarry(b,{k:'text',props:{}},{k:'text',text:'u',out:2},
        {content:true},function(){return 1;});
      delete src.out;delete src.run;
      var c=deep(a);
      cmpCarry(c,{k:'code',props:{}},src,{content:true},
        function(){return 1;});
      console.log(JSON.stringify([a,b,c]));
    """)
    assert got[0] == {"k": "code", "text": "print(2)", "run": 1,
                      "out": {"ok": True, "t": "2"}}
    assert got[1] == {"k": "text", "text": "u", "out": 4}
    # cleared in one, it is cleared in all
    assert got[2] == {"k": "code", "text": "print(2)"}


def test_a_charts_type_follows_with_its_numbers():
    """`ct` is a chart's type; on any other object it is what a collection
    gave it, which stays each clone's own"""
    got = _run("""
      var src={k:'chart',ct:'area',stack:1,cats:['a'],series:[{ys:[2]}]},
        a={k:'chart',ct:'bar',cats:['b'],series:[{ys:[1]}]},
        b={k:'text',text:'t',ci:'n1',cr:'text',cs:'h1',ct:'h2',cg:'1,2'};
      cmpCarry(a,{k:'chart',props:{}},src,{content:true},
        function(){return 1;});
      cmpCarry(b,{k:'text',props:{}},{k:'text',text:'u',ci:0,cit:'n9',
        cr:'title',cs:'x',ct:'y',cg:'z'},{content:true},
        function(){return 1;});
      console.log(JSON.stringify([a,b,cmpOwn('ct','chart'),
        cmpOwn('ct','text'),cmpOwn('cit','chart')]));
    """)
    assert got[0] == {"k": "chart", "ct": "area", "stack": 1, "cats": ["a"],
                      "series": [{"ys": [2]}]}
    assert got[1] == {"k": "text", "text": "u", "ci": "n1", "cr": "text",
                      "cs": "h1", "ct": "h2", "cg": "1,2"}
    assert got[2:] == [False, True, True]


def test_content_follows_when_its_switch_is_on():
    got = _run("""
      var src={k:'text',text:'Same words',html:'<b>Same</b> words',
               link:{to:'url',href:'https://a.b'},color:'#c00',
               cmp:'c1',ci:0,cinst:'i1',oid:'o1',cap:'f1',x:1,y:1,w:9};
      var a={k:'text',text:'Old',paras:[{t:'Old'}],color:'#000',
             cmp:'c1',ci:0,cinst:'i2',oid:'o2',x:50,y:50,w:20};
      cmpCarry(a,{k:'text',props:cmpLookOf(src)},src,{content:true},
        function(){return 1;});
      console.log(JSON.stringify(a));
    """)
    assert got["text"] == "Same words"
    assert got["html"] == "<b>Same</b> words"
    assert got["link"] == {"to": "url", "href": "https://a.b"}
    assert "paras" not in got          # the model has none
    # what the switch does not cover stays this clone's own
    assert got["color"] == "#000"
    assert (got["oid"], got["cinst"], got["x"], got["w"]) == \
        ("o2", "i2", 50, 20)
    assert "cap" not in got


def test_two_pictures_share_size_and_turn_but_not_the_crop():
    """Resizing or rotating one picture does the same to the other, but each
    keeps its own crop. Size is the caller's geometry (cmpPlaceOne); the
    turn and the crop are cmpCarry's."""
    got = _run("""
      var src={k:'image',src:'A.png',rot:30,flipH:1,crop:{t:10,l:5},
               x:0,y:0,w:40,h:30};
      var a={k:'image',src:'B.png',rot:0,crop:{b:20},x:50,y:50,w:20,h:20};
      cmpCarry(a,{k:'image',props:cmpLookOf(src)},src,
        cmpLinks({links:['size','turn']}),function(){return 1;});
      var b={k:'image',src:'B.png',crop:{b:20}};
      cmpCarry(b,{k:'image',props:cmpLookOf(src)},src,
        cmpLinks({links:['crop']}),function(){return 1;});
      console.log(JSON.stringify({a:a,b:b}));
    """)
    a, b = got["a"], got["b"]
    assert a["rot"] == 30 and a["flipH"] == 1
    assert a["crop"] == {"b": 20} and a["src"] == "B.png"
    # with Crop linked the crop travels, and still not the picture
    assert b["crop"] == {"t": 10, "l": 5} and b["src"] == "B.png"
    assert "rot" not in b


def test_animation_travels_but_each_slide_keeps_its_own_order():
    got = _run("""
      var src={k:'text',anim:{type:'fade',order:1,by:'para'},out:2,
               motion:'bob'};
      var had={k:'text',anim:{type:'wipe',order:4}};
      var none={k:'text'};
      var n=6;function next(){return ++n;}
      cmpCarry(had,null,src,{anim:true},next);
      cmpCarry(none,null,src,{anim:true},next);
      var gone={k:'text',anim:{type:'wipe',order:3},out:5};
      cmpCarry(gone,null,{k:'text'},{anim:true},next);
      console.log(JSON.stringify({had:had,none:none,gone:gone}));
    """)
    assert got["had"]["anim"] == {"type": "fade", "order": 4, "by": "para"}
    assert got["had"]["out"] == 7 and got["had"]["motion"] == "bob"
    assert got["none"]["anim"]["order"] == 8 and got["none"]["out"] == 9
    assert "anim" not in got["gone"] and "out" not in got["gone"]


def test_position_without_size_moves_a_clone_and_keeps_its_size():
    got = _run("""
      var a={k:'rect',x:10,y:20,w:5,h:6};
      var ar={k:'arrow',x1:1,y1:2,x2:3,y2:4,mid:[[2,3]]};
      cmpShift(a,5,-5);cmpShift(ar,1,1);
      console.log(JSON.stringify({a:a,ar:ar}));
    """)
    assert got["a"] == {"k": "rect", "x": 15, "y": 15, "w": 5, "h": 6}
    assert got["ar"] == {"k": "arrow", "x1": 2, "y1": 3, "x2": 4, "y2": 5,
                         "mid": [[3, 4]]}


def test_the_sync_takes_each_switch_from_the_clone_that_changed(out):
    sync = out[out.index("  function cmpSyncAll(id,skipSi,skipInst,quiet){"):
               out.index("  function cmpDetach(si,inst){")]
    assert "var n=0,onCur=false,L=cmpLinks(def);" in sync
    assert "if(a&&a.cmp===id&&a.cinst===skipInst) srcBy[a.ci]=a;});" in sync
    assert ("          cmpCarry(a,it,srcBy[k],L,nextOrd,def.loose);\n"
            "          if(L.size) cmpPlaceOne(a,it,ox,oy,W,H);\n"
            "          else if(L.place) cmpShift(a,ox-ownX,oy-ownY);") in sync
    # a switch turned on takes the clone you are standing on as its model
    assert ("    var n=gained?stpBareFor(function(){\n"
            "      return cmpPush(id,si,inst,true);}):0;") in out
    # a set made now says its switches
    assert "      links:cmpPresetKeys(link)};" in out


def test_the_switches_are_on_the_object_tab_as_words_and_icons():
    html = assets.deck_html()
    i = html.index('<span class="rbn-grp rbn-clonelinks" data-tab="object"')
    grp = html[i:html.index('<span class="rbn-lab">Clones share</span>', i)]
    ids = re.findall(r'\bid="([a-z0-9-]+)"', grp)
    assert ids == ["fmt-lk-" + k for k in SWITCHES]
    labels = re.findall(r'><i data-ic="[a-z]+"></i> ([^<]+)</button>', grp)
    assert labels == ["Content", "Text style", "Fill and border", "Size",
                      "Position", "Rotation", "Crop", "Animation"]
    assert grp.count('aria-pressed="false"') == 8
    assert grp.count(" hidden\n") == 8
    # after Reuse, in the Object tab's order
    assert html.index('<span class="rbn-lab">Reuse</span>') < i
    css = assets.deck_css()
    assert '.et-fmt .rbn-grp[data-tab="object"].rbn-clonelinks{order:7;}' in css


def test_the_switches_are_governed_wired_and_pressed(out):
    for k in SWITCHES:
        assert f"#fmt-lk-{k}" in out[out.index("var FMT_MANUAL="):
                                     out.index("function fmtAllIds(){")]
    # linked copies use the same full type grid as ordinary links in the
    # side pane
    assert ("    if(typeof cmpLinkBarSync==='function') "
            "cmpLinkBarSync(null);") in out
    assert "lnkTypeGrid(body,now,function(k,on){" in out
    assert "      var b=$('#fmt-lk-'+r[0]); if(!b) return;" in out
    assert "      b.setAttribute('aria-pressed',on?'true':'false');" in out
    assert "        else cmpToggleLink(r[0]);});" in out
    # Crop is greyed and says why for a set with nothing to crop
    assert "'There is no picture to crop'" in out
    # the add menu offers the bundles and names where the switches are;
    # the whole type grid sits in the add menu itself
    assert "      lnkTypeGrid(gridHost,now,function(k,on){" in out
    # linked objects never share content, and the group says so
    assert "'Linked objects keep their own content'" in out
    assert "'Linked objects share'" in out


def test_the_format_lists_the_switches():
    fmt = open("DECK-FORMAT.md", encoding="utf-8").read()
    assert "{id: {name, w, h, items, links, link, x, y}}" in fmt
    for k in SWITCHES:
        assert f"`{k}`" in fmt
    from junoview.notebook import deck_schema
    src = open(deck_schema.__file__, encoding="utf-8").read()
    assert "items, links, link, x, y}}" in src
