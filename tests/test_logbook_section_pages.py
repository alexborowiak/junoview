"""A logbook section's own page set-up (pres.lbsp): its shape as read from
a file (lbSpNorm in the editor, section_pages in Python), how it moves
with its section, the paper sizes Layout offers, a later section's first
page (lbHfOn), and the Word file's page set-up for a section.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets
from junoview.notebook.presentations import section_pages

FNS = ("lbSpNorm", "lbSpOf", "lbSpPut", "lbSpMove", "lbSpCopy", "lbSpTake",
       "lbSpFirstPage", "lbSpFontK", "lbKey", "lbRunOf",
       "lbPaperId", "lbPaperName", "pageOwnId",
       "dxTw", "dxPageXml", "dxColsXml",
       "lbEnRoman", "lbPnNorm", "lbPnText", "lbPageNoIn", "lbPageNoOf",
       "lbNoNumber", "lbEoOn", "lbEoEven", "lbHfOn", "lbHfFirst", "lbHfAs")
VARS = ("LB_SP_GAP", "LB_PAPERS", "PAGE_OWN_MIN", "PAGE_OWN_MAX")


def _run(expr: str):
    from helpers_js import js_engine, lift_fn, lift_var
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    script = ("\n".join(lift_var(src, v) for v in VARS) + "\n"
              + "\n".join(lift_fn(src, f) for f in FNS)
              + "\nvar pres={slides:[]};function isLogbook(){return true;}"
              # (pageById for the two papers lbSpFontK is asked about)
              + "\nfunction pageById(id){return {a4p:{mm:[210,297]},"
              "a4l:{mm:[297,210]},c297x420:{mm:[297,420]}}[id];}"
              + "\nconsole.log('@'+JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


SAVED = [
    None, [], "x", {},
    {"": {"pg": "a4l"}},
    {"s1": {"pg": "c215.9x355.6", "m": {"t": 12.7, "r": 12.7, "b": 12.7,
                                        "l": 12.7}, "cols": 2, "fp": 1}},
    # what is not its shape is left out, and an entry with nothing left
    {"s1": {"pg": "a4l<b>", "cols": 4, "fp": 2, "m": {"t": 1}},
     "s 2": {"pg": "a4l"}, "s3": {"cols": 3, "x": 1}, "s4": []},
    {"s1": {"m": {"t": -1, "r": 1, "b": 1, "l": 1}, "cols": True}},
    {"s1": {"fp": True, "cols": 2.0}},
]


def test_the_editor_and_python_read_a_saved_one_alike():
    got = _run("[" + ",".join("lbSpNorm(" + json.dumps(v) + ")"
                              for v in SAVED) + "]")
    assert got == [section_pages(v) for v in SAVED]
    assert got[5] == SAVED[5]
    assert got[6] == {"s3": {"cols": 3}}
    assert got[7] is None
    assert got[8] == {"s1": {"fp": 1, "cols": 2}}


def test_it_moves_with_its_section():
    got = _run("""(function(){
      pres={slides:[{},{sec:'a'}],page:'a4p'};
      lbSpPut('a',{pg:'a4l',cols:2});
      lbSpPut('a',{cols:null});           // one taken away
      var one=JSON.stringify(pres.lbsp);
      lbSpCopy('a','b');                  // a section split in two
      lbSpMove('a','');                   // the first run's
      var two=JSON.stringify(pres.lbsp);
      var d={};lbSpTake(pres,'b',d);      // a file of its own
      lbSpPut('',{pg:null});lbSpPut('b',{pg:null});
      return [one,two,d.lbsp,pres.lbsp||null,lbSpOf('zz')];})()""")
    assert json.loads(got[0]) == {"a": {"pg": "a4l"}}
    assert json.loads(got[1]) == {"b": {"pg": "a4l"}, "": {"pg": "a4l"}}
    assert got[2] == {"": {"pg": "a4l"}}
    assert got[3] is None    # nothing left: no key at all
    assert got[4] == {}


def test_the_papers_and_their_page_ids():
    got = _run("[lbPaperId('a4',false),lbPaperId('a4',true),"
               "lbPaperId('lt',true),lbPaperId('a3',false),"
               "lbPaperId('a5',true),lbPaperId('lg',false),"
               "lbPaperId('tb',true),lbPaperId('b5',false),"
               "lbPaperId('??',true),lbPaperName('lg'),lbPaperName('c1')]")
    assert got == ["a4p", "a4l", "ltl", "c297x420", "c210x148",
                   "c215.9x355.6", "c431.8x279.4", "c176x250", "a4l",
                   "Legal", "Custom"]


def test_text_keeps_its_size_on_a_sections_own_paper():
    got = _run("""(function(){
      pres={page:'a4p',slides:[],lbsp:{a:{pg:'a4l'},b:{pg:'c297x420'},
        c:{cols:2}}};
      return ['a','b','c',''].map(lbSpFontK);})()""")
    assert got[0] == pytest.approx(297 / 210)
    assert got[1] == pytest.approx(297 / 420)
    assert got[2:] == [1, 1]


def _wears(pres: dict, k: str = "head"):
    return _run("(function(p){pres=p;return p.slides.map(function(s,i){"
                "var v=lbHfOn('" + k + "',i);return v?(v.text||''):null;});})("
                + json.dumps(pres) + ")")


def test_a_later_section_can_have_a_first_page_of_its_own():
    p = {"slides": [{}, {}, {"sec": "b"}, {"sec": "b"}, {"sec": "c"}],
         "head": {"text": "A", "size": 1, "first": {"text": "F"}},
         "lbsp": {"b": {"fp": 1}}}
    # the first page wears the header (no skipFirst); b's first page the
    # first page's words; c's, with no switch of its own, the header
    assert _wears(p) == ["A", "A", "F", "A", "A"]
    # none of its own: that page wears nothing, as Word's does
    del p["head"]["first"]
    assert _wears(p) == ["A", "A", "", "A", "A"]
    # the first section's switch is the header's own, as before
    p["head"]["skipFirst"] = 1
    p["head"]["first"] = {"text": "T"}
    assert _wears(p) == ["T", "A", "T", "A", "A"]


def test_a_sections_page_in_the_word_file():
    got = _run("[dxPageXml([297,210],{t:12.7,r:12.7,b:12.7,l:12.7}),"
               "dxPageXml([210,297],{t:25.4,r:25.4,b:25.4,l:25.4}),"
               "dxColsXml(1),dxColsXml(2),dxColsXml(3)]")
    assert got[0] == ('<w:pgSz w:w="16838" w:h="11906" w:orient="landscape"/>'
                      '<w:pgMar w:top="720" w:right="720" w:bottom="720" '
                      'w:left="720" w:header="360" w:footer="360" '
                      'w:gutter="0"/>')
    assert got[1].startswith('<w:pgSz w:w="11906" w:h="16838"/>')
    assert got[2:] == ["", '<w:cols w:num="2" w:space="720"/>',
                       '<w:cols w:num="3" w:space="720"/>']
