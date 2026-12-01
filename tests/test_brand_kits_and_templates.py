"""Brand kits and templates: what is kept, with no browser.

The shape a kit is read in (deck.js ``kitNorm``, run; Python's
``brand_kit``), how a family is drawn with what stands in for it, what a
template is, and the controls. Driven in
``test_brand_kits_and_templates_in_a_browser.py``.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets
from junoview.notebook.deck_schema import validate_deck
from junoview.notebook.presentations import as_presentations, brand_kit

NAMES = ("kitStr", "kitFontOk", "kitColoursNorm", "kitFontsNorm",
         "kitStylesNorm", "kitNorm", "kitSame", "kitFontOf", "kitFontVal",
         "kitBuilt", "kitFontCss", "kitTokens", "kitStyles", "kitSlug",
         "kitListNorm", "kitParse", "kitText", "kitFileName", "tplOne",
         "tplListNorm", "deep")


def run(body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(lift_var(src, "FONTS") + "\n"
                     + "var KITKIND='junoview-brand-kit';\n" + "\n".join(
                         lift_fn(src, n) for n in NAMES)
                     + "\nconsole.log(JSON.stringify((function(){" + body
                     + "})()));\n", encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln[:1] in "[{\"n"][-1])


def test_what_a_kit_holds_and_what_it_does_not():
    got = run(r"""
      return kitNorm({id:'bk1',name:'  Uni<b>  ',v:3.7,evil:1,np:1,rad:4,
        colours:[{k:'accent',name:'Red',c:'#AA0000'},{k:'accent',c:'#000000'},
          {k:'kit-gold',name:'Gold',c:'#b8860b'},{k:'kit-x',c:'red'},
          {k:'bogus',c:'#111111'},null],
        fonts:[{r:'title',name:'Inter',fb:['Arial','a;b{','Calibri']},
          {r:'title',name:'Second'},{r:'body',name:'x"}; y'},
          {r:'other',name:'Verdana'}],
        styles:{h1:{size:5,b:true,font:'*title',color:'@kit-gold',js:'x',
            lh:'1.5',shadow:{ang:1}},'bad id!':{size:1},h2:3},
        types:[{id:'quote',label:'Quote'},{id:'no id'},7],
        pics:[{id:'p1',name:'Crest',src:'data:image/png;base64,AA',w:10.4,
            h:-1,logo:true},{id:'p2',src:'https://x/y.png'},
          {id:'p1',src:'data:image/png;base64,BB'},
          {id:'p3',src:'data:text/html,<script>'}]});
    """)
    assert got["name"] == "Unib" and got["v"] == 3 and "evil" not in got
    assert [(c["k"], c["c"]) for c in got["colours"]] == [
        ("accent", "#aa0000"), ("kit-gold", "#b8860b")]
    assert got["fonts"] == [
        {"r": "title", "name": "Inter", "fb": ["Arial", "Calibri"]},
        {"r": "", "name": "Second"}, {"r": "", "name": "Verdana"}]
    assert got["styles"] == {"h1": {"size": 5, "b": 1, "font": "*title",
                                    "color": "@kit-gold",
                                    "shadow": {"ang": 1}}}
    assert [t["id"] for t in got["types"]] == ["quote"]
    assert got["pics"] == [{"id": "p1", "name": "Crest", "w": 10, "logo": 1,
                            "src": "data:image/png;base64,AA"}]
    assert got["np"] == 1 and got["rad"] == 4
    got = run(r"""
      return [kitNorm(null),kitNorm([]),kitNorm({id:'../x'}),
        kitNorm({id:'ok'}),kitListNorm('not json'),
        kitListNorm([{id:'a'},{id:'a'},{id:'b!'},4]).length];
    """)
    assert got[:3] == [None, None, None]
    assert got[3] == {"id": "ok", "name": "Brand kit", "v": 1, "colours": []}
    assert got[4] == [] and got[5] == 1


def test_a_family_and_what_stands_in_for_it():
    got = run(r"""
      return [kitFontCss({name:'Inter',fb:['Georgia']}),
        kitFontCss({name:'Inter'}),kitFontCss({name:'Georgia',fb:['Times']}),
        kitFontVal('georgia'),kitFontVal('Inter'),kitFontVal('Sans'),
        kitStyles({fonts:[{r:'title',name:'Inter'},{r:'body',name:'Sans'}],
          styles:{h1:{font:'*title'},body:{font:'*body',size:3},
            h2:{font:'*none'},small:{font:'Verdana'}}})];
    """)
    assert got[0] == '"Inter",Georgia,serif'
    assert got[1] == '"Inter",sans-serif'
    assert got[2].startswith("Georgia,serif,\"Times New Roman\"")
    assert got[3:6] == ["georgia", "Inter", "sans"]
    # the app's own Sans is no font of its own on a box
    assert got[6] == {"h1": {"font": "Inter"}, "body": {"size": 3},
                      "h2": {"font": "*none"}, "small": {"font": "verdana"}}


def test_two_versions_the_same_and_the_file_of_one():
    got = run(r"""
      var a={id:'k1',name:'Uni',v:1,colours:[{k:'accent',name:'R',c:'#aa0000'}]},
        b=deep(a),c=deep(a);
      b.v=9;b.np=1;c.colours[0].c='#aa0001';
      return [kitSame(a,b),kitSame(a,c),kitParse(kitText(a)),
        kitParse('{"kind":"x","kit":{}}'),kitParse('nonsense'),
        kitFileName({name:'A/B: <C>'}),kitSlug('Signal Red!'),kitSlug('')];
    """)
    assert got[0] is True and got[1] is False
    assert got[2]["name"] == "Uni" and got[3] is None and got[4] is None
    assert got[5] == "A B C.junoview-kit"
    assert got[6] == "signal-red" and got[7] == "colour"


def test_a_template_is_a_deck_with_a_name_and_a_kind():
    got = run(r"""
      var d={slides:[{layout:'blank'}]};
      return [tplOne({id:'u1',label:'A',kind:'deck',deck:d}),
        tplOne({id:'u1',label:'A',kind:'other',deck:d}),
        tplOne({id:'u1',kind:'deck',deck:{slides:[]}}),
        tplOne({id:'<x>',kind:'deck',deck:d}),tplOne(null),
        tplListNorm([{id:'u1',kind:'poster',deck:d},{id:'u1',kind:'deck',
          deck:d}]).length];
    """)
    assert got[0]["label"] == "A" and got[0]["own"] == 1
    assert got[1:5] == [None, None, None, None] and got[5] == 1


def test_python_keeps_a_kit_and_a_projects_choice_of_one():
    kit = {"id": "bk1", "name": "Uni", "v": 2.0, "rad": 3, "np": 1, "evil": 1,
           "colours": [{"k": "accent", "name": "Red", "c": "#aa0000"},
                       {"k": "ink", "c": "red"}, 4],
           "fonts": [{"r": "title", "name": "Inter"}, {"r": "body"}],
           "styles": {"h1": {"size": 5}, "h2": 3},
           "types": [{"id": "quote"}, {}],
           "pics": [{"id": "p", "src": "data:image/png;base64,AA"},
                    {"id": "q", "src": "https://x/y.png"}]}
    got = as_presentations([{"name": "a", "slides": [], "kit": kit}])[0]["kit"]
    assert got == {"id": "bk1", "name": "Uni", "v": 2, "rad": 3, "np": 1,
                   "colours": [{"k": "accent", "name": "Red", "c": "#aa0000"}],
                   "fonts": [{"r": "title", "name": "Inter"}],
                   "styles": {"h1": {"size": 5}}, "types": [{"id": "quote"}],
                   "pics": [{"id": "p", "src": "data:image/png;base64,AA"}]}
    for bad in (None, [], "kit", {"id": "../x"}, {"id": 3}, {}):
        assert brand_kit(bad) is None
        assert "kit" not in as_presentations(
            [{"name": "a", "slides": [], "kit": bad}])[0]
    b = as_presentations([{"name": "p", "kind": "binder", "members": [],
                           "kit": "bk1"}])[0]
    assert b["kit"] == "bk1"
    assert "kit" not in as_presentations(
        [{"name": "p", "kind": "binder", "members": [], "kit": "<x>"}])[0]
    # nothing to say of a deck that uses one, or of its picture on a slide
    deck = {"name": "a", "kit": got, "slides": [{
        "layout": "blank", "panes": [], "annots": [
            {"k": "image", "x": 1, "y": 1, "w": 9, "h": 9, "kp": "p",
             "src": "data:image/png;base64,AA"}]}]}
    assert validate_deck([deck]) == []


def test_the_parts_and_the_doors():
    js, html = assets.deck_js(), assets.deck_html()
    for part in ("42b-brand-kit", "42c-brand-kits", "42d-brand-kit-sheet",
                 "57g2-templates"):
        assert part in assets.DECK_PARTS
    assert 'id="dsg-kit"' in html
    assert 'id="mi-lbtpl" data-kinds="deck starboard logbook"' in html
    # the naming questions: a new one's, and a project's
    assert ":typeof tplMore==='function'?tplMore():null;" in js
    assert ":kind==='notes'?null:function(h){tplStrip(h,false,pick);};" \
        in lift_fn(js, "projNewIn")
    # yours among what a new file starts as, a poster's for a presentation
    assert "tplList(kind).concat(also?tplList(also):[])];" in lift_fn(
        js, "tplOffers")
    # a step of undo, and read when a deck comes on screen
    assert "kit:pres.kit||null," in js
    assert "if(d.kit) pres.kit=d.kit; else delete pres.kit;" in js
    assert "if(typeof kitSync==='function') kitSync();" in lift_fn(
        js, "syncCustomTypes")
    # normPres runs while the script is still being read: what it calls for
    # the kit uses no variable of any part
    for fn in ("kitStr", "kitFontOk", "kitColoursNorm", "kitFontsNorm",
               "kitStylesNorm", "kitNorm"):
        body = lift_fn(js, fn)
        assert "KIT_ROLES" not in body and "STYLE_FIELDS" not in body, fn
