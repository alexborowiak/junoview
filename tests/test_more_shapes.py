"""The shapes PowerPoint has, drawn as PowerPoint draws them, and the text
inside them.

The geometry of 13-shapes.js was checked against PowerPoint's own drawing of
every shape at four sizes and two sets of values; the pictures agree except
in how a line's cusps are joined. Kept here are PowerPoint's own numbers for
where the text sits, the ids, and that a handle stands where its shape is
drawn. The browser half is test_more_shapes_in_a_browser.py.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import build_pptx, js_engine, shapes_js
from junoview import assets
from junoview.notebook.pptx_read import (
    _NEAR,
    _PRESET_ID,
    PRESETS,
    _shape_id,
    read_pptx,
)

#: the words' rectangle PowerPoint gives a shape 63 by 96 points with these
#: values (TextRange's bounds, a letter hard in each corner): l, t, r, b
WORDS = {
    "roundRect": ({"adj": 11667}, (2.1, 2.1, 61.6, 93.8)),
    "round2SameRect": ({"adj1": 11667, "adj2": 9000}, (2.1, 2.1, 61.6, 94.3)),
    "snip1Rect": ({"adj": 11667}, (0.0, 3.7, 60.1, 96.0)),
    "ellipse": ({}, (9.2, 14.1, 54.6, 81.9)),
    "isoTriangle": ({"adj": 35000}, (11.0, 48.0, 43.4, 96.0)),
    "rtTriangle": ({}, (5.2, 56.0, 37.6, 88.0)),
    "parallelogram": ({"adj": 17500}, (9.8, 15.0, 54.0, 81.0)),
    "trapezoid": ({"adj": 17500}, (7.3, 11.2, 56.5, 96.0)),
    "pentagonReg": ({}, (12.0, 22.7, 51.8, 96.0)),
    "hexagonReg": ({"adj": 17500}, (8.9, 13.6, 54.9, 82.4)),
    "octagon": ({"adj": 20502}, (6.5, 6.5, 57.3, 89.5)),
    "plaque": ({"adj": 11667}, (5.2, 5.2, 58.6, 90.8)),
    "can": ({"adj": 17500}, (0.0, 11.0, 63.9, 90.5)),
    "cube": ({"adj": 17500}, (0.0, 11.0, 52.8, 96.0)),
    "bevel": ({"adj": 8750}, (5.5, 5.5, 58.3, 90.5)),
    "blockArc": ({"adj1": 12300000, "adj2": 9000, "adj3": 17500},
                 (1.4, 0.0, 63.8, 48.1)),
    "foldedCorner": ({"adj": 11667}, (0.0, 0.0, 63.9, 88.7)),
    "heartShape": ({}, (10.5, 24.0, 53.4, 64.0)),
    "sun": ({"adj": 17500}, (17.0, 25.9, 46.8, 70.1)),
    "moon": ({"adj": 35000}, (6.5, 26.8, 22.8, 69.2)),
    "cloudShape": ({}, (8.7, 14.5, 50.7, 77.0)),
    "rightArrow": ({"adj1": 35000, "adj2": 35000}, (0.0, 31.2, 56.1, 64.8)),
    "leftArrow": ({"adj1": 35000, "adj2": 35000}, (7.7, 31.2, 63.8, 64.8)),
    "quadArrow": ({"adj1": 15750, "adj2": 15750, "adj3": 15750},
                  (5.0, 43.0, 58.8, 53.0)),
    "homePlate": ({"adj": 35000}, (0.0, 0.0, 52.8, 96.0)),
    "chevron": ({"adj": 35000}, (22.1, 0.0, 41.8, 96.0)),
    "rightArrowCallout": ({"adj1": 17500, "adj2": 17500, "adj3": 17500,
                           "adj4": 45484}, (0.0, 0.0, 29.5, 96.0)),
    "flowChartDocument": ({}, (0.0, 0.0, 63.9, 77.0)),
    "flowChartTerminator": ({}, (3.0, 14.1, 60.8, 81.9)),
    "flowChartMagneticTape": ({}, (9.2, 14.1, 54.6, 81.9)),
    "wedgeRoundRectCallout": ({"adj1": 62000, "adj2": -30000, "adj3": 30000},
                              (5.5, 5.5, 58.3, 90.5)),
    "star5": ({"adj": 13369}, (23.1, 41.6, 40.7, 67.3)),
    "star8": ({"adj": 26250}, (16.2, 24.7, 47.6, 71.3)),
    "star12": ({"adj": 26250}, (19.8, 30.2, 44.1, 65.8)),
    "ribbon2": ({"adj1": 11667, "adj2": 35000}, (20.5, 0.0, 43.4, 84.8)),
    "ribbon": ({"adj1": 11667, "adj2": 35000}, (20.5, 11.2, 43.4, 96.0)),
    "wave": ({"adj1": 8750, "adj2": 9000}, (11.3, 16.8, 52.5, 79.2)),
    "mathPlus": ({"adj1": 16464}, (8.3, 42.8, 55.5, 53.2)),
    "rightBracket": ({"adj": 5833}, (0.0, 1.1, 45.4, 94.9)),
    "leftBrace": ({"adj1": 5833, "adj2": 35000}, (40.7, 1.1, 63.9, 94.9)),
    "bracePair": ({"adj": 5833}, (4.8, 4.8, 59.0, 94.9)),
}


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    pre = ("var SHAPE_GLYPH={exclaim:'!',question:'?'},SW_DEFAULT=3;\n"
           "function deep(o){return JSON.parse(JSON.stringify(o));}\n"
           "function lineIcon(s){return /^ic-/.test(String(s||''))?[1]:null;}\n"
           "function lineStyle(a){return isShapeText(a)?(a.bds||'solid')"
           ":(a.style||'solid');}\n"
           "function swOf(a){return isShapeText(a)?(a.bw>0?a.bw:SW_DEFAULT)"
           ":(a.sw!=null?a.sw:SW_DEFAULT);}\n" + shapes_js())
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(pre + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_reader_and_the_editor_have_the_same_shapes():
    ids = _run("console.log(JSON.stringify(shpIds()));")
    own = {"langle", "rangle", "exclaim", "question"}
    assert len(ids) == len(set(ids)) >= 149
    assert {i for i in ids if i not in own} \
        == {_PRESET_ID.get(p, p) for p in PRESETS}
    # what the rest arrive as is something there is
    assert all(v in PRESETS for v in _NEAR.values())
    assert not set(_NEAR) & PRESETS


def test_a_preset_there_is_none_of_is_the_nearest_and_says_so():
    assert _shape_id("triangle") == ("isoTriangle", "")
    assert _shape_id("flowChartOr") == ("flowChartOr", "")
    assert _shape_id("gear6") == ("star12", "star12")
    assert _shape_id("actionButtonHome") == ("bevel", "bevel")
    assert _shape_id("somethingNew") == ("rect", "rect")


def test_the_words_rectangle_is_powerpoints():
    got = _run("var W=" + json.dumps({k: v[0] for k, v in WORDS.items()})
               + ",o={};Object.keys(W).forEach(function(k){"
                 "o[k]=shpGeo(k,W[k],63,96).rect;});"
                 "console.log(JSON.stringify(o));")
    bad = {}
    for k, (_adj, want) in WORDS.items():
        # (the letter PowerPoint measured is most of a point wide)
        if max(abs(a - b) for a, b in zip(got[k], want, strict=True)) > 1.3:
            bad[k] = (got[k], want)
    assert bad == {}


def test_every_shape_draws_and_every_handle_is_on_it():
    out = _run("""
      var bad=[],n=0;
      shpIds().forEach(function(id){
        if(!shpHas(id)) return;
        [[200,100],[60,140],[100,100],[1,400]].forEach(function(b){
          var g=shpGeo(id,null,b[0],b[1]);n++;
          if(!g.paths.length||g.paths.some(function(p){
            return /NaN|Infinity|undefined/.test(p.d)||!/^M/.test(p.d);}))
            bad.push([id,b,'path']);
          if(g.rect.some(function(v){return !(v>=-1e-6&&v<=Math.max(b[0],b[1])+1e-6);})
             ||g.rect[2]<g.rect[0]-1e-6||g.rect[3]<g.rect[1]-1e-6)
            bad.push([id,b,'rect',g.rect]);
          if(g.hands.some(function(h){return !isFinite(h[0])||!isFinite(h[1]);}))
            bad.push([id,b,'hand']);
        });
        if(!shpName(id)||!shpDef(id).find&&shpDef(id).find!=='') bad.push([id,'name']);
      });
      console.log(JSON.stringify({bad:bad,n:n}));""")
    assert out["bad"] == [] and out["n"] >= 580


def test_a_handle_follows_the_pointer():
    """Dragged to a place, a handle stands nearer it than it did -- and
    where its shape lets it stand there, exactly there."""
    out = _run("""
      var bad=[],W=200,H=120;
      shpIds().forEach(function(id){
        var d=shpDef(id);if(!d) return;
        d.hands.forEach(function(h,i){
          var p=shpGeo(id,null,W,H).hands[i];
          [[18,0],[-18,0],[0,14],[0,-14]].forEach(function(v){
            var t=[p[0]+v[0],p[1]+v[1]];
            var adj=shpDrag(id,null,W,H,i,t[0],t[1]);
            var q=shpGeo(id,adj,W,H).hands[i];
            function far(a){return Math.hypot(a[0]-t[0],a[1]-t[1]);}
            /* (an angle follows the ray to the pointer, round an ellipse) */
            var most=h.m[0].k==='A'?far(p)*1.15+0.6:far(p)+0.6;
            if(far(q)>most) bad.push([id,i,v,far(p),far(q)]);
            if(h.m[0].lo==='-'&&far(q)>0.05) bad.push([id,i,v,'pointer']);
          });
        });
      });
      console.log(JSON.stringify(bad));""")
    assert out == []


def test_only_what_was_changed_is_kept_and_all_of_it_is_sent():
    out = _run("""
      console.log(JSON.stringify([
        shpAdjNorm('roundRect',{adj:16667}),
        shpAdjNorm('roundRect',{adj:20000.4,nope:3}),
        shpAdjNorm('rightArrow',{adj1:50000,adj2:1}),
        shpAdjNorm('notashape',{adj:1}),
        shpAdjAll('wedgeRoundRectCallout',{adj1:1}),
        shpAdjAll('star5',{adj:100}),shpAdjAll('rightArrow',null)]));""")
    assert out == [None, {"adj": 20000}, {"adj2": 1}, None,
                   {"adj1": 1, "adj2": 62500, "adj3": 16667},
                   {"adj": 100, "hf": 105146, "vf": 110557}, None]


def test_a_shape_is_itself_again_when_its_words_go():
    out = _run("""
      var a={k:'rect',shape:'star5',x:1,y:2,w:30,h:20,color:'#ff0000',sw:4,
        style:'dash',fill:1,fillc:'#00ff00',shadow:'soft',oid:'o1',
        adj:{adj:30000}},b=deep(a);
      shpWords(b);var mid=deep(b);
      b.text='x';b.html='<p>x</p>';b.b=1;b.ins=[1,1,1,1];
      var was=shpBare(b);
      var r={k:'rect',x:0,y:0,w:5,h:5};shpWords(r);
      var plain=deep(r);shpBare(r);
      console.log(JSON.stringify({a:a,b:b,mid:mid,was:was,plain:plain,r:r,
        no:[shpTakesWords({k:'rect',shape:'ic-bulb'}),
            shpTakesWords({k:'rect',shape:'exclaim'}),
            shpTakesWords({k:'text'}),shpTakesWords({k:'rect'})]}));""")
    assert out["b"] == out["a"] and out["was"] is True
    m = out["mid"]
    assert (m["k"], m["fh"], m["bdc"], m["bw"], m["bds"], m["bg"]) == (
        "text", 20, "#ff0000", 4, "dash", 0)
    assert "h" not in m and "color" not in m and "style" not in m
    assert out["plain"]["shape"] == "rect" and "bdc" not in out["plain"]
    assert out["r"] == {"k": "rect", "x": 0, "y": 0, "w": 5, "h": 5, "sw": 3}
    assert out["no"] == [False, False, False, True]


def test_a_look_goes_between_a_shape_and_one_with_words():
    out = _run("""
      var s={k:'rect',shape:'chevron',w:9,h:9,x:1,y:1,color:'#111111',sw:7,
        style:'dot',fill:1,fillc:'#222222'};
      var t={k:'text',shape:'ellipse',w:20,fh:10,x:5,y:5,text:'words',size:4,
        color:'#333333',bdc:'#444444',bw:1,fill:1,fillc:'#555555',bg:0};
      var box={k:'text',w:9,x:1,y:1,text:'b',bg:1,bgc:'#666666'};
      console.log(JSON.stringify([shpAs(s,t),shpAs(t,s),shpAs(box,t),
        shpAs(t,box),shpAs(box,box)===box,shpAs(s,s)===s].concat(
        [[g,1],[g,0]].map(function(q){
          return [shpAs(Object.assign({},t,{fill:q[1],grad:q[0],bds:'dash'}),box),
            shpAs(Object.assign({},box,{bg:q[1],grad:q[0],bdc:'#777777',
              bds:'dot'}),t)];}))));""".replace(
        "var box=", "var g={ang:30,stops:[{o:0,c:'#1'},{o:1,c:'#2'}]};var box="))
    on, back, frm, to, same, same2, (to_g, frm_g), (to_n, frm_n) = out
    assert (on["bdc"], on["bw"], on["bds"], on["fillc"]) == (
        "#111111", 7, "dot", "#222222")
    assert (on["text"], on["color"], on["shape"]) == (
        "words", "#333333", "ellipse")
    assert (back["color"], back["sw"], back["fillc"]) == (
        "#444444", 1, "#555555")
    assert back["k"] == "rect" and "text" not in back
    assert frm["fillc"] == "#666666" and frm["bdc"] == "none"
    assert to["bg"] == 1 and to["bgc"] == "#555555" and "fill" not in to
    assert same and same2
    # a gradient ground and a dashed edge are either's, if it has a ground
    assert to_g["bg"] == 1 and to_g["grad"]["ang"] == 30
    assert frm_g["fill"] == 1 and frm_g["grad"]["ang"] == 30
    assert (to_g["bds"], frm_g["bds"], frm_g["bdc"]) == (
        "dash", "dot", "#777777")
    assert to_n["bg"] == 0 and "grad" not in to_n
    assert "fill" not in frm_n and "grad" not in frm_n


# ------------------------------------------------------------ the .pptx


def _spec(*items):
    return {"title": "t", "widthMm": 338.67, "heightMm": 190.5,
            "slides": [{"items": list(items)}]}


def test_a_shape_and_its_words_are_one_shape_of_powerpoints():
    data, _ = build_pptx(_spec({
        "t": "text", "x": 10, "y": 10, "w": 30, "h": 20, "text": "Hello",
        "sizePct": 3, "geom": "flowChartDecision", "adj": None,
        "fill": "#9cc4ee", "line": {"color": "#1f5fa8", "swPct": 0.3,
                                    "dash": "dash"},
        "ins": [1.333, 0.667, 1.333, 0.667], "va": "m", "fit": "shrink",
        "align": "center", "flipV": 1}))
    import io
    import zipfile
    x = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode()
    assert x.count("<p:sp>") == 1 and 'txBox="1"' not in x
    assert '<a:prstGeom prst="flowChartDecision"><a:avLst/>' in x
    assert '<a:miter lim="800000"/></a:ln>' in x
    # PowerPoint turns the words of a shape mirrored top to bottom over: they
    # are turned back
    assert '<a:bodyPr rot="10800000" wrap="square" lIns="' in x
    it = read_pptx(data, "x.pptx")["spec"]["slides"][0]["items"][0]
    assert it["t"] == "text" and it["shape"] == "flowChartDecision"
    assert it["text"] == "Hello" and it["anchor"] == "ctr"
    assert it["line"]["dash"] == "dash" and it["flipV"] == 1


def test_the_older_shapes_have_a_preset_each():
    """Eight of them left as plain rectangles."""
    src = assets.load("js/deck/13b-shape-words.js")
    for k in ("pentagon", "hexagon", "cross", "arrow", "heart", "cloud",
              "bubble", "lightning"):
        assert k + ":[" in src.split("var SHP_OLDX={")[1].split("};")[0], k
    now = _run("console.log(JSON.stringify(Object.keys(SHP_OLD).map("
               "function(k){return shpPrst(SHP_OLD[k]);})));")
    assert set(now) <= PRESETS
