"""A logbook table's caption, and a picture whose words change section.

A table in the words has its caption in the line over it (style tcap). It is
counted with the tables that are objects, in the order the words have them.
When a section is split, a picture in line goes with its line, and its
caption with it.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets

FNS = ("tcapNumber", "refLbSections", "lbObjGather", "lbObjFind", "lbRunOf",
       "lbKey", "capOfFig")


def _run(body: str):
    from helpers_js import js_engine, lift_fn, lift_var
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    script = ("var pres;\n" + lift_var(src, "PARA_ST") + "\n"
              + "\n".join(lift_fn(src, f) for f in FNS) + "\n" + body)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        return json.loads(r.stdout.strip().splitlines()[-1])


def test_tables_are_counted_in_the_order_of_the_words():
    got = _run("""
var cap='<p data-st="tcap">Ice</p>',ob='<p data-obj="o1"></p>';
var d={slides:[{sec:''},{sec:'b'}],flow:{html:cap+ob+cap},
  flows:{b:{html:'<p>x</p>'+cap}}};
// one table object in line between the two captions, one that floats
var map={c1:{n:1},c2:{n:2}};
tcapNumber(d,map,[{k:'c1',oid:'o1',sec:''},{k:'c2',oid:'o2',sec:''}]);
var out=Object.keys(map).map(function(k){return [k,map[k].n];});
console.log(JSON.stringify([out,PARA_ST.test('tcap')]));
""")
    assert dict(got[0]) == {"#|0": 1, "c1": 2, "#|1": 3, "c2": 4, "#b|0": 5}
    assert got[1] is True


def test_a_picture_in_line_goes_with_its_line():
    got = _run("""
pres={slides:[{annots:[{k:'image',oid:'o1',cap:'f1'},{k:'rect',oid:'o2'},
  {k:'text',capOf:'f1'}]},{sec:'b',annots:[]}]};
// the line of o1 is now in section b; that of o2 stayed
lbObjGather('b',[{h:'x'},{obj:'o1'}]);
console.log(JSON.stringify(pres.slides.map(function(s){
  return s.annots.map(function(a){return a.oid||a.capOf;});})));
""")
    assert got == [["o2"], ["o1", "f1"]]


def test_insert_caption_reaches_the_table_the_caret_is_in():
    pane = assets.load("js/deck/23e-ref-pane.js")
    cap = pane[pane.index("var cap=$('#ref-cap');"):]
    assert cap.index("var tb=lbk?lbTblAt():null;") < cap.index(
        "if(tb){lbTblCaption(tb);return;}") < cap.index("addCaption(selAnnot);")
