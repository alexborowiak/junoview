"""Character spacing, outline, shadow and glow on words: the parts that
need no browser.

What is kept (checked, and the same whoever wrote it), what is drawn, the
lists that carry a look, the .pptx both ways, and the file format. The panel,
the highlighted words and every surface are driven in
test_text_effects_in_a_browser.py.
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

from helpers_js import build_pptx, js_engine, lift_fn, lift_var
from junoview import assets, branding
from junoview.notebook.deck_schema import ANNOT_COMMON, validate_deck
from junoview.notebook.pptx_read import read_pptx
from junoview.notebook.presentations import as_presentations

DECK = assets.deck_js()
HTML = assets.deck_html()
KEYS = ("chs", "tol", "tsh", "tgl", "tgr", "tul", "tcs")


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    lifted = "\n".join(
        [lift_var(DECK, v) for v in ("TFX_KEYS", "TFX_COL")]
        + [lift_fn(DECK, f) for f in (
            "tfxNum", "tfxClean", "tfxOf", "tfxParse", "tfxAttr", "tfxHas",
            "tfxShadowCss", "tfxCss")])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text("""
          function tokVal(c){return c==='@accent'?'#39a9c0':c;}
          function shadowRgba(c,a){return 'rgba('+tokVal(c)+','+a+')';}
          """ + lifted + script + "\nconsole.log(JSON.stringify(out));\n",
                     encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_what_is_kept_is_checked():
    out = _run("""
      var out={
        chs:[0.1,-9,9,0,'0.1',null,NaN,0.123456].map(function(v){
          return tfxClean('chs',v);}),
        tol:[{w:1.5,c:'#f00'},{w:0,c:'#f00'},{w:99,c:'@accent'},{w:1},
          {w:'1',c:'#f00'},{w:1,c:'url(x)'},0,[],'soft',
          {w:1,c:'rgba(1, 2, 3, .5)'}].map(function(v){
          return tfxClean('tol',v);}),
        tsh:[{ang:450,d:3,b:0,a:0.5},{ang:-90,d:300,b:4,a:2,c:'#000000'},
          {ang:0,d:1,b:1,a:0.5,c:'#e5484d'},{ang:0},'soft'].map(function(v){
          return tfxClean('tsh',v);}),
        tgl:[{b:10,a:0.6,c:'@warm'},{b:0,a:1,c:'#fff'},{b:5,c:'#fff'}]
          .map(function(v){return tfxClean('tgl',v);}),
        of:tfxOf({chs:0.1,tol:{w:1},size:4,tgl:{b:5,a:1,c:'#fff',x:1}}),
        bad:tfxAttr('{not json'),
        attr:tfxAttr('{"tol":0,"chs":0.2,"onload":"x"}'),
        has:[tfxHas({chs:0.1}),tfxHas({chs:0}),tfxHas(null)]};
    """)
    assert out["chs"] == [0.1, -0.5, 2, 0, None, None, None, 0.1235]
    assert out["tol"] == [{"w": 1.5, "c": "#f00"}, 0,
                          {"w": 40, "c": "@accent"}, None, None, None, 0,
                          None, None, {"w": 1, "c": "rgba(1, 2, 3, .5)"}]
    assert out["tsh"] == [{"ang": 90, "d": 3, "b": 0, "a": 0.5},
                          {"ang": 270, "d": 100, "b": 4, "a": 1},
                          {"ang": 0, "d": 1, "b": 1, "a": 0.5,
                           "c": "#e5484d"}, None, None]
    assert out["tgl"] == [{"b": 10, "a": 0.6, "c": "@warm"}, 0, None]
    assert out["of"] == {"chs": 0.1, "tgl": {"b": 5, "a": 1, "c": "#fff"}}
    # a span's own: what it says, checked, or nothing at all
    assert out["bad"] == "" and json.loads(out["attr"]) == {"tol": 0,
                                                            "chs": 0.2}
    assert out["has"] == [True, False, False]


def test_the_words_are_kept_by_what_they_wear_never_by_a_style():
    san = lift_fn(DECK, "sanitizeRich")
    assert "var runTfx=(tag==='span')?tfxAttr(n.getAttribute('data-tfx')):'';" \
        in san
    assert "if(runTfx) n.setAttribute('data-tfx',runTfx);" in san
    assert "span[data-tfx]" in san                  # words with one are rich
    # painted whenever the paragraphs are drawn
    assert lift_fn(DECK, "parasDraw").count("tfxRuns(host);") == 2


def test_what_is_drawn():
    out = _run("""
      function el(){return {style:{}};}
      var a=el(),b=el(),c=el(),out;
      tfxCss(a,tfxOf({chs:0.1,tol:{w:1.5,c:'@accent'},
        tsh:{ang:90,d:4,b:6,a:0.5},tgl:{b:10,a:0.6,c:'#f0a848'}}),2);
      tfxCss(b,tfxOf({chs:0,tol:0,tsh:0}),1);
      tfxCss(c,{tgl:{b:10,a:0.6,c:'#f0a848'},tsh:{ang:0,d:1,b:0,a:1}},1,
        {tgl:1});
      out=[a.style,b.style,c.style];
    """)
    a, b, c = out
    assert a["letterSpacing"] == "0.1em"
    assert a["webkitTextStrokeWidth"] == "3.00px"     # twice the page, twice
    assert a["webkitTextStrokeColor"] == "#39a9c0"    # a deck colour, resolved
    sh = a["textShadow"].split("px rgba")
    assert len(sh) == 6                               # a glow's four, a shadow
    assert a["textShadow"].endswith("0.00px 8.00px 12.00px rgba(#000000,0.5)")
    # none, said: words can leave off what the box wears
    assert b == {"letterSpacing": "normal", "webkitTextStrokeWidth": "0px",
                 "webkitTextStrokeColor": "", "textShadow": "none"}
    # a glow of their own does not lose the shadow they are in
    assert "letterSpacing" not in c and c["textShadow"].count("rgba") == 5


def test_every_list_that_carries_a_look_carries_them():
    for var in ("STYLE_MORE", "STYLE_LOOK", "MATCH_PROPS"):
        got = lift_var(DECK, var)
        assert all(f"'{k}'" in got for k in KEYS), var
    for var in ("MATCH_FIELDS", "CMP_FIELDS", "CMP_FINE_FIELDS"):
        got = lift_var(DECK, var)
        assert "'chs','tol','tsh','tgl','tgr','tul','tcs'" in got, var
    assert "textFx:['chs','tol','tsh','tgl','tgr','tul','tcs']" in lift_var(
        DECK, "CMP_FINE_FIELDS")
    # the link that carries them, beside the other text ones
    for var in ("LNK_SLIDE_KEYS", "CMP_COPY_DEFAULT", "LNK_OVERLAPS",
                "LNK_TYPE_GROUPS", "LNK_TYPES"):
        assert "'textFx'" in lift_var(DECK, var), var
    assert "['chs','character spacing'],['tol','text outline']" in lift_var(
        DECK, "CH_FIELDS")
    # Clear formatting takes them off, the box's and the words'
    assert "TFX_KEYS.forEach(function(k){" in lift_fn(DECK, "clearBoxLook")
    assert "tfxClearRun(activeTextEditable());" in lift_fn(
        DECK, "clearRunSelection")


def test_the_door_is_words_and_an_icon_on_the_style_tab():
    at = HTML.index('id="fmt-tfx"')
    btn = HTML[at:HTML.index("</button>", at)]
    assert "Text effects" in btn and 'data-ic="textfx"' in btn
    grp = HTML[:at].rindex('<span class="rbn-grp')
    assert 'data-tab="style"' in HTML[grp:grp + 120]
    for ic in ("textfx", "charspace"):
        assert ic in branding.icons_map(), ic
    build = lift_fn(DECK, "tfxPanelBuild")
    for w in ("'Spacing'", "'Outline'", "'Shadow'", "'Glow'", "'Very tight'"):
        assert w in build or w in DECK, w


RED = {"w": 1.5, "c": "#e5484d"}


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_pptx_has_them_both_ways():
    hp = 1 / 720
    item = {"t": "text", "x": 5, "y": 5, "w": 60, "h": 12, "sizePct": 8,
            "color": "#16202b", "align": "left", "fx": {
                "chs": 0.1, "ln": {"w": 1.5 * hp, "color": "#e5484d"},
                "sh": {"dx": 0, "dy": 4 * hp, "blur": 6 * hp, "alpha": 0.5,
                       "color": "#000000"},
                "gl": {"rad": 12 * hp, "alpha": 0.6, "color": "#f0a848"}}}
    run = {"b": False, "i": False, "u": False, "strike": False, "color": "",
           "sup": False, "sub": False, "hl": "", "em": 1, "link": None,
           "font": ""}
    own = {"chs": 0, "ln": 0, "sh": 0, "gl": 0}
    item["paras"] = [{"runs": [{**run, "t": "Loud ", "fx": None},
                               {**run, "t": "plain", "fx": own},
                               {**run, "t": " wide", "fx": {"chs": 0.3}}]}]
    data, _ = build_pptx({"title": "t", "widthMm": 338.67, "heightMm": 190.5,
                          "slides": [{"bg": "#ffffff", "items": [item]}]})
    x = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode()
    runs = re.findall(r"<a:r>.*?</a:r>", x)
    assert 'spc="432"' in runs[0] and "spc=" not in runs[1]
    assert 'spc="1296"' in runs[2]
    # where the schema puts each: outline, fill, effects
    assert re.search(r"<a:rPr[^>]*><a:ln w=\"14288\"><a:solidFill>.*?</a:ln>"
                     r"<a:solidFill>.*?</a:solidFill><a:effectLst><a:glow .*?"
                     r"</a:glow><a:outerShdw .*?</a:effectLst>", runs[0])
    assert "<a:ln" not in runs[1] and "effectLst" not in runs[1]
    assert "<a:ln" in runs[2] and "effectLst" in runs[2]
    it = read_pptx(data, "x.pptx")["spec"]["slides"][0]["items"][0]
    got = [r.get("fx", {}) for p in it["paras"] for r in p["runs"]]
    full = {"chs": 0.1, "tol": RED,
            "tsh": {"ang": 90.0, "d": 4.0, "b": 6.0, "a": 0.5},
            "tgl": {"b": 12.0, "c": "#f0a848", "a": 0.6}}
    assert got == [full, {}, {**full, "chs": 0.3}]
    assert "fx" not in it                          # not the whole box's
    imp = lift_fn(DECK, "pptRunHtml")
    assert "var rfx=pptRunFx(r,box);" in imp
    assert "if(bfx[k]) a[k]=bfx[k];" in lift_fn(DECK, "pptTextAnnot")


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_gradients_underlines_and_capitals_go_both_ways():
    """What a box's words wear, as the deck hands it to the writer (pptxFx),
    through the file and back; words with their own are their own."""
    grad = {"a": 30, "s": [[0, "#e11d48"], [40, "#f59e0b"], [100, "#2563eb"]]}
    kinds = ("single", "double", "thick", "dotted", "dashed", "wavy")
    boxes = [{"tgr": grad}, {"tcs": "small"}, {"tcs": "all"}] + [
        {"tul": {"k": k, "c": "#0a7d32"}} for k in kinds]
    fx = _run(lift_var(DECK, "PPTX_UL") + lift_fn(DECK, "pptxFx") + """
      var SW_REF_H=720,out=""" + json.dumps(boxes)
              + ".map(function(f){return pptxFx(f);});")
    run = {"b": False, "i": False, "u": False, "strike": False, "color": "",
           "sup": False, "sub": False, "hl": "", "em": 1, "link": None,
           "font": ""}
    none = {"gr": 0, "ul": 0, "cap": 0}
    items = [{"t": "text", "x": 5, "y": 5 + 10 * n, "w": 60, "h": 8,
              "sizePct": 4, "color": "#16202b", "fx": f, "paras": [{"runs": [
                  {**run, "t": "Worn ", "fx": None},
                  {**run, "t": "not", "fx": none}]}]}
             for n, f in enumerate(fx)]
    data, _ = build_pptx({"title": "t", "widthMm": 338.67, "heightMm": 190.5,
                          "slides": [{"bg": "#ffffff", "items": items}]})
    x = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode()
    assert re.search(r'<a:rPr[^>]*><a:gradFill[^>]*>.*?<a:lin ang="1800000"',
                     x)
    assert re.findall(r' u="(\w+)"', x) == [
        "sng", "dbl", "heavy", "dotted", "dash", "wavy"]
    assert x.count("<a:uFill>") == 6 and re.findall(
        r' cap="(\w+)"', x) == ["small", "all"]
    got = read_pptx(data, "x.pptx")["spec"]["slides"][0]["items"]
    for box, it in zip(boxes, got, strict=True):
        worn, bare = (r.get("fx", {}) for r in it["paras"][0]["runs"])
        assert worn == box and bare == {}


def test_the_file_format_says_what_they_are():
    for k in KEYS:
        assert k in ANNOT_COMMON, k
    box = {"k": "text", "x": 1, "y": 1, "w": 10, "text": "a", "chs": 0.1,
           "tol": RED, "tsh": {"ang": 90, "d": 2, "b": 4, "a": 0.5},
           "tgl": {"b": 5, "a": 0.6, "c": "@accent"},
           "tgr": {"a": 30, "s": [[0, "@accent"], [100, "#2563eb"]]},
           "tul": {"k": "wavy", "c": "#e11d48"}, "tcs": "small"}

    def said(b):
        deck = {"name": "d", "slides": [{"layout": "blank", "annots": [b]}]}
        return [p.path for p in validate_deck({"presentations": [deck]})
                if re.search("|".join(KEYS), p.path)]
    assert said(box) == []
    assert said({**box, "tgr": {"a": 0, "s": [[0, "#fff"]]},
                 "tul": {"k": "curly"}, "tcs": "tall"}) == [
        "presentations[0].slides[0].annots[0]" + p
        for p in (".tgr.s", ".tul.k", ".tcs")]
    assert said({**box, "chs": 9, "tol": {"w": "1", "c": 2},
                 "tsh": {"ang": 1, "d": 1, "b": 1, "a": 1, "c": "@"}}) != []
    # kept by the Python side as they are
    kept = as_presentations([{"name": "d", "slides": [
        {"layout": "blank", "annots": [box]}]}])[0]["slides"][0]["annots"][0]
    assert {k: kept[k] for k in KEYS} == {k: box[k] for k in KEYS}
