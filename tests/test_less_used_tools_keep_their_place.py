"""Where inserted things land, what Find may change, what stays with a
figure when its slide is laid out again, and what a master draws.

Each is run as the function that ships, with the few things it reads.
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import zipfile

import pytest

from helpers_js import build_pptx, js_engine, lift_fn, lift_var
from junoview import assets

pytestmark = pytest.mark.skipif(
    js_engine() is None,
    reason="no JS engine found (no node on PATH, no VS Code Electron)")

PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAA"
       "ACklEQVR4nGNgAAAAAgABc3UBGAAAAABJRU5ErkJggg==")


def _run(tmp_path, names, body, before=""):
    src = assets.deck_js()
    js = (before + "\n".join(lift_fn(src, n) for n in names)
          + "\nconsole.log('@'+JSON.stringify((function(){" + body
          + "})()));\n")
    p = tmp_path / "run.js"
    p.write_text(js, encoding="utf-8")
    cmd, env = js_engine()
    r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                       encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln.startswith("@")][-1][1:])


FREE = """
var cur=0,pres={slides:[{annots:[]}]},ROOM=null;
var stage={querySelector:function(){return {};}};
function annotTurnedPct(l,s,i){var a=s.annots[i];
  return {l:a.x,t:a.y,r:a.x+a.w,b:a.y+a.h};}
function roomSpot(w,h){return ROOM||{x:0,y:0,w:w/2,h:h};}
"""


def test_an_insert_takes_its_usual_place_then_clear_room_then_a_step(tmp_path):
    got = _run(tmp_path, ["freeSpot"], """
      var A=pres.slides[0].annots,out=[freeSpot(28,40,44,10)];
      A.push({k:'text',x:28,y:40,w:44,h:10});
      ROOM={x:28,y:60,w:44,h:10};out.push(freeSpot(28,40,44,10));
      ROOM=null;out.push(freeSpot(28,40,44,10));
      A[0].ph=1;out.push(freeSpot(28,40,44,10));
      return out;""", FREE)
    assert got == [{"x": 28, "y": 40}, {"x": 28, "y": 60},
                   {"x": 30, "y": 44}, {"x": 28, "y": 40}]


def test_find_leaves_the_inside_of_a_token_alone(tmp_path):
    got = _run(tmp_path, ["tokInside"], r"""
      function at(t,w){return tokInside(t,t.indexOf(w),w.length);}
      return [at('see \\autoref{fig:round}','round'),
        at('a round thing \\autoref{fig:x}','round'),
        at('n is {{round}}','round'),at('n is {{round}}','{{round}}'),
        at('as in [@round2020]','round'),at('\\emph{round}','round')];
      """, "function tokHas(t){return /ref/.test(t);}\n")
    assert got == [True, False, True, False, True, False]


def test_a_caption_goes_with_its_figure(tmp_path):
    got = _run(tmp_path, ["slotRound", "capsRiding", "capAfter"], """
      var f={k:'image',cap:'c1',x:10,y:20,w:40,h:40},
        c={k:'text',capOf:'c1',x:10,y:61,w:40,slot:2},
        loose={k:'text',capOf:'gone',x:1,y:1};
      var n=[capsRiding([f,c,loose],[]).length,
        capsRiding([f,c],[{k:'text',style:'caption'}]).length];
      var r=capsRiding([f,c],[])[0],slot={x:50,y:10,w:40,h:80};
      f.x=50;f.y=10;f.w=40;f.h=80;
      capAfter(r,6,slot);
      return {n:n,f:f,c:c};""")
    assert got["n"] == [1, 0]
    f, c = got["f"], got["c"]
    # both stand inside the slot, the caption a point under the figure
    assert c["y"] == pytest.approx(f["y"] + f["h"] + 1)
    assert c["y"] + 6 <= 90.01
    assert (c["x"], c["w"]) == (f["x"], f["w"]) and "slot" not in c
    # the picture gave up height and width alike
    assert f["w"] / f["h"] == pytest.approx(40 / 80, abs=0.01)


def test_a_master_keeps_its_picture_when_the_clones_go(tmp_path):
    got = _run(tmp_path, ["mastContent", "mastKeep"], """
      var def=STORE.logo,seen=mastContent('logo',def);
      mastKeep();LIVE=[];
      return [seen,mastContent('logo',def)];""", """
var STORE={logo:{items:[{k:'image'},{k:'text'}]}},
  LIVE=[{si:0,idxs:[0,1]}];
var pres={masters:{m:{cmp:'logo'}},slides:[{annots:[
  {k:'image',ci:0,src:'data:logo'},{k:'text',ci:1,text:'Our lab'}]}]};
function cmpStore(){return STORE;}
function cmpInstances(){return LIVE;}
function cmpSeed(a){return a;}
""")
    assert got[0] == got[1]
    assert got[0][0]["src"] == "data:logo" and got[0][1]["text"] == "Our lab"


def test_a_table_on_a_poster_is_typed_at_the_posters_size(tmp_path):
    got = _run(tmp_path, ["bornSize"], """
      var out=[bornSize('small',2.2)];pres.scale={small:1.1,body:1.35};
      out.push(bornSize('small',2.2));poster=1;
      out.push(bornSize('small',2.2),bornSize('body',3.6));return out;""",
               "var pres={},poster=0;function pageOf(){"
               "return {poster:poster};}\n")
    assert got == [2.2, 2.2, 1.21, 1.25]


def test_a_circle_crop_is_round_to_its_shorter_side():
    src = assets.deck_js()
    assert "circle(closest-side)" in lift_var(src, "CROP_CLIP")


def _pic(**kw):
    item = {"t": "image", "x": 20, "y": 10, "w": 40, "h": 40, "src": PNG}
    data = build_pptx({"title": "c", "widthMm": 254, "heightMm": 142.875,
                       "slides": [{"bg": "#fff",
                                   "items": [dict(item, **kw)]}]})[0]
    x = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    x = x[x.index("<p:pic>"):]
    cut = re.search(r'srcRect l="(\d+)" t="(\d+)" r="(\d+)" b="(\d+)"', x)
    ext = re.search(r'<a:ext cx="(\d+)" cy="(\d+)"', x)
    return ([int(v) for v in cut.groups()] if cut else None,
            [int(v) for v in ext.groups()])


def test_a_trimmed_picture_keeps_its_frame_in_powerpoint():
    """The frame of a finished trim is already the part kept, so the part
    left out is cut from the picture and the frame stays as it is."""
    whole = _pic()[1]
    cut, ext = _pic(win={"x": 10, "y": 20, "w": 50, "h": 60})
    assert cut == [10000, 20000, 40000, 20000] and ext == whole


def test_a_circle_crop_is_a_circle_in_powerpoint():
    cut, (cx, cy) = _pic(crop={"shape": "circle"}, cropShape="circle")
    assert abs(cx - cy) <= 2
    assert cut[0] == cut[2] > 0 and cut[1] == cut[3] == 0


def test_put_here_goes_to_the_selected_text_box(tmp_path):
    got = _run(tmp_path, ["valPut"], """
      var out=[[valPut('n'),put,said]];
      selAnnot=1;put=[];said=0;out.push([valPut('n'),put,said]);
      return out;""", """
var put=[],said=0,typing=null,selAnnot=0,cur=0;
var pres={slides:[{annots:[{k:'text'},{k:'image'}]}]};
var stage={querySelector:function(){return {};}};
var window={getSelection:function(){return {collapseToEnd:function(){
  put.push('end');}};}};
var document={execCommand:function(c,b,t){put.push(t);}};
function valTok(n){return '{{'+n+'}}';}
function activeTextEditable(){return typing;}
function focusText(){typing={classList:{contains:function(){return false;}}};}
function isLogbook(){return false;}function isMaths(){return false;}
function lockedAll(){return false;}function toast(){said++;}
""".replace("put.push(t);}", "put.push(t);typing=null;}"))
    assert got == [[True, ["end", "{{n}}"], 0], [False, [], 1]]


def test_a_second_camera_takes_another_corner(tmp_path):
    got = _run(tmp_path, ["camCorner"], """
      var A=[],out=[];
      for(var i=0;i<5;i++){var c=camCorner(A,30,30);out.push([c.x,c.y]);
        A.push({k:'camera',x:c.x,y:c.y,w:30,h:30});}
      return out;""")
    assert got == [[66, 66], [4, 66], [66, 4], [4, 4], [35, 35]]


def test_a_boxs_tab_stops_at_an_open_pane(tmp_path):
    got = _run(tmp_path, ["hbTabRoom"], """
      var out=[hbTabRoom(LAYER)];PANE.hidden=true;
      out.push(hbTabRoom(LAYER));return out;""", """
function box(l,r){return {getBoundingClientRect:function(){
  return {left:l,right:r,width:r-l};}};}
var LAYER=box(-500,1600),stage=box(200,1300),PANE=box(1028,1300);
PANE.classList={contains:function(){return false;}};
var PANE_IDS=['selpane'];function $(){return PANE;}
""")
    assert got == [{"l": 200, "r": 1028}, {"l": 200, "r": 1300}]
