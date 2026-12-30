"""Transitions with directions, the parts that need no browser.

Checks that a kind and its direction are one string, what the two
normalisers keep, that the drawing uses only what it is handed (the
exported page carries it as text), the controls, and the PowerPoint markup
for each, written and read back. The show itself is driven in
test_transition_directions_in_a_browser.py.
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

from helpers_js import build_pptx, js_engine, lift_fn
from junoview import assets
from junoview.notebook.pptx_read import _trans_kind, read_pptx
from junoview.notebook.presentations import (
    _TRANS_DIRS,
    _trans_cross,
    as_presentations,
)

DECK = assets.deck_js()
HTML = assets.deck_html()
NAMES = ("transBase", "transDirs", "transDirOf", "transWith", "transPick",
         "transDirWords", "transCross")

#: every transition the editor can keep, with the direction each own kind has
KINDS = [""] + [f"{k}:{d}" if d else k for k, ds in _TRANS_DIRS.items()
                for d in ("", *ds)] + ["move"]


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script + "\nconsole.log(JSON.stringify(out));\n",
                     encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def _fns() -> str:
    return "\n".join(lift_fn(DECK, n) for n in NAMES)


def test_a_direction_is_part_of_the_string_and_the_bare_word_is_as_it_was():
    out = _run(_fns() + """
      var out={dirs:{}};
      ['fade','black','push','wipe','cover','uncover','split','zoom','move','']
        .forEach(function(k){out.dirs[k]=transDirs(k).map(function(d){
          return d[0];});});
      out.of=['push','push:t','push:lt','wipe','split','zoom','','nonsense:l']
        .map(transDirOf);
      out.kept=[transWith('push','r'),transWith('push','t'),
        transWith('wipe','lt'),transWith('push','lt'),transWith('fade','l')];
      out.pick=[transPick('push:t','push'),transPick('push:t','wipe'),
        transPick('','')];
      out.words=['push:t','split','wipe:rb','fade'].map(transDirWords);
    """)
    # a push from the right and a wipe from the left, as before there was a
    # choice: a deck made then means what it meant
    assert out["dirs"]["push"] == ["r", "l", "t", "b"]
    assert out["dirs"]["wipe"][0] == "l" and len(out["dirs"]["wipe"]) == 8
    assert out["dirs"]["split"] == ["vo", "vi", "ho", "hi"]
    for k in ("fade", "black", "zoom", "move", ""):
        assert out["dirs"][k] == [], k
    assert out["of"] == ["r", "t", "r", "l", "vo", "", "", ""]
    assert out["kept"] == ["push", "push:t", "wipe:lt", "push", "fade"]
    # the same kind pressed again keeps its direction; another has its own
    assert out["pick"] == ["push:t", "wipe", ""]
    assert out["words"] == ["From the top", "Opening to the sides",
                            "From the bottom right", ""]
    # the two lists are one
    for k, ds in _TRANS_DIRS.items():
        assert out["dirs"][k][1:] == list(ds), k


def test_the_way_into_the_next_presentation_is_the_same_in_both_normalisers():
    asked = ["", "fade", "black", "push", "push:r", "push:t", "push:lt",
             "wipe:lt", "wipe:l", "cover:rb", "uncover:zz", "split:hi",
             "split:vo", "zoom:l", "move", "cut", None, 3, {"a": 1}]
    out = _run(_fns() + f"var out={json.dumps(asked)}.map(transCross);")
    assert out == [_trans_cross(a) for a in asked]
    assert _trans_cross("push:t") == "push:t"
    assert _trans_cross("push:r") == "push" == _trans_cross("push:lt")
    d = as_presentations([{"name": "n", "xfer": {"tr": "split:hi"}, "slides": [
        {"layout": "blank", "annots": [], "trans": "wipe:rb"}]}])[0]
    assert d["xfer"] == {"tr": "split:hi"}
    assert d["slides"][0]["trans"] == "wipe:rb"
    norm = lift_fn(DECK, "normPres")
    assert "var xt=transCross(p.xfer.tr);" in norm
    # (a slide's own is kept as it is, and read by its kind)
    assert "if(typeof s.trans==='string') o.trans=s.trans;" in norm


def test_every_kind_is_drawn_by_what_it_is_handed():
    """transDraw goes into the exported page as text: here it is run with
    nothing of the editor's in reach."""
    out = _run(lift_fn(DECK, "transDraw") + f"""
      var kinds={json.dumps([k for k in KINDS if k and k != 'move'])};
      function el(w,h){{return {{offsetWidth:w,offsetHeight:h,style:{{}},
        runs:[],gone:0,animate:function(f,o){{var s=this;this.runs.push([f,o]);
          return {{cancel:function(){{s.gone++;}}}};}}}};}}
      var out={{}};
      kinds.forEach(function(k){{
        var box=el(1600,900),was=el(1600,900),now=el(1600,900),n=0;
        was.parentNode=box;
        var end=transDraw(was,now,k,700,function(){{n++;}});
        var r={{was:was.runs.map(function(x){{return x[0];}}),
          now:now.runs.map(function(x){{return x[0];}}),
          box:box.runs.length,bg:box.style.background||'',
          ms:was.runs[0][1].duration}};
        end();end();
        r.done=n;
        r.left=was.runs.length-was.gone+now.runs.length-now.gone
          +box.runs.length-box.gone;
        out[k]=r;
      }});
    """)
    for k, r in out.items():
        assert r["was"], k                    # the old slide is in all of them
        assert r["done"] == 1 and r["left"] == 0, k
        assert r["ms"] == 700, k
    move = {k: r["was"][0][-1].get("transform", "") for k, r in out.items()}
    assert move["push"] == "translate(-1600px,0px)"
    assert move["push:l"] == "translate(1600px,0px)"
    assert move["push:t"] == "translate(0px,900px)"
    assert move["uncover:lt"] == "translate(1600px,900px)"
    come = {k: r["now"][0][0]["transform"] for k, r in out.items() if r["now"]}
    assert set(come) == {k for k in out if k.split(":")[0] in ("push", "cover")}
    assert come["cover:rb"] == "translate(1600px,900px)"
    assert come["push:b"] == "translate(0px,900px)"
    clip = {k: r["was"][0][-1].get("clipPath", "") for k, r in out.items()}
    assert clip["wipe"] == "inset(0 0 0 100%)" == clip["cover:l"]
    assert clip["wipe:b"] == "inset(0 0 100% 0)"
    assert clip["split:vi"] == "inset(0 50%)"
    assert clip["split"].startswith("polygon(evenodd,")
    # the two ends of a clip have as many corners, or it would jump
    for k, r in out.items():
        for a, b in (f for f in r["was"] if "clipPath" in f[0]):
            n = [re.sub(r"[^,(]", "", x["clipPath"]) for x in (a, b)]
            assert n[0] == n[1], (k, a, b)
    assert out["black"]["bg"] == "#000" and out["black"]["box"] == 1


def test_the_exported_page_carries_the_drawing_and_how_each_slide_arrives():
    exp = lift_fn(DECK, "exportDeckHtml")
    assert "String(transDraw)," in exp
    assert "</" not in lift_fn(DECK, "transDraw")
    fr = lift_fn(DECK, "printFrames")
    assert "page.setAttribute('data-jv-t',k+' '+transDurMs(ent.i));" in fr
    pl = lift_fn(DECK, "htmlPlayer")
    assert pl.startswith("function htmlPlayer(W,IMGS,NARR,LOOP,DRAW,XFER,MOVE,"
                         "MORPH,TWEEN,ITEM,\n      ITWEEN,FILMS,KIT,SHOW,"
                         "FRAME,FINISH,FX,GO,WAS,WINDS,MARK){")
    assert "prefers-reduced-motion: reduce" in pl
    assert "ending=DRAW(sheet,now,kind,ms," in pl


def test_a_transition_still_playing_ends_when_the_next_begins():
    js = assets.load("js/deck/45-images.js")
    cap = js.split("function captureFlip(fromIdx){")[1].split("\n  }\n")[0]
    assert cap.index("transStop();") < cap.index("_flipFrom=null")
    play = lift_fn(DECK, "playFlip")
    # the same two answers as before: the room's, and the machine's
    assert "!motionOK()||talkNoBuilds" in play


def test_the_doors_are_words_and_icons():
    from junoview import branding
    for k, word in (("black", "Through black"), ("cover", "Cover"),
                    ("uncover", "Uncover"), ("split", "Split")):
        at = HTML.index(f'id="trans-{k}"')
        btn = HTML[at:HTML.index("</button>", at)]
        assert word in btn, k
        ic = re.search(r'data-ic="(\w+)"', btn)
        assert ic and ic.group(1) in branding.icons_map(), k
    at = HTML.index('id="trans-dir"')
    assert "Direction" in HTML[at:HTML.index("</button>", at)]
    for ic in ("splitout", "splitin", "down"):
        assert ic in branding.icons_map(), ic
    for cid in ("pz-xdir", "anr-tdir"):
        assert f'id="{cid}"' in HTML, cid
    # every kind has its tile, and the list in the dialog names it
    tiles = re.findall(r'class="fx-tile" id="trans-(\w+)"', HTML)
    assert [t for t in tiles if t != "scope"] == [
        "cut", "fade", "black", "push", "wipe", "cover", "uncover", "split",
        "zoom", "move"]
    strip = HTML[HTML.index('id="pz-xtr"'):HTML.index('id="pz-xdir"')]
    for k in _TRANS_DIRS:
        assert f'value="{k}"' in strip, k


#: The PowerPoint element for each transition (each opens in PowerPoint as
#: the EntryEffect it is named for)
POWERPOINT = {
    "black": '<p:fade thruBlk="1"/>', "push:t": '<p:push dir="d"/>',
    "push:l": '<p:push dir="r"/>', "wipe": '<p:wipe dir="r"/>',
    "wipe:r": '<p:wipe dir="l"/>', "wipe:lt": '<p:strips dir="rd"/>',
    "wipe:rb": '<p:strips dir="lu"/>', "cover": '<p:cover dir="l"/>',
    "cover:lb": '<p:cover dir="ru"/>', "uncover": '<p:pull dir="l"/>',
    "uncover:rt": '<p:pull dir="ld"/>',
    "split": '<p:split orient="vert" dir="out"/>',
    "split:hi": '<p:split orient="horz" dir="in"/>'}


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_pptx_has_powerpoints_own_and_they_come_back():
    slides = [{"bg": "#ffffff", "trans": k, "tdur": 700 if k else 0,
               "items": []} for k in KINDS]
    data, _ = build_pptx({"title": "t", "widthMm": 254, "heightMm": 190.5,
                          "slides": slides})
    z = zipfile.ZipFile(io.BytesIO(data))
    for k, want in POWERPOINT.items():
        xml = z.read(f"ppt/slides/slide{KINDS.index(k) + 1}.xml").decode()
        assert xml.count(want) == 2, k          # the Choice and the Fallback
    sl = read_pptx(data, "t.pptx")["spec"]["slides"]
    assert [s.get("trans") for s in sl] == KINDS
    assert {s.get("tdur") for s in sl[1:]} == {0.7}


def test_powerpoints_defaults_are_read_as_it_means_them():
    # an element that names no direction has PowerPoint's own
    assert _trans_kind("push", "", "", False) == "push"         # from the right
    assert _trans_kind("wipe", "", "", False) == "wipe:r"
    assert _trans_kind("strips", "", "", False) == "wipe:rb"
    assert _trans_kind("pull", "", "", False) == "uncover"
    assert _trans_kind("split", "", "", False) == "split:ho"
    assert _trans_kind("fade", "", "", True) == "black"
    for k in ("blinds", "checker", "newsflash", "wheel", "dissolve"):
        assert _trans_kind(k, "", "", False) == "", k
