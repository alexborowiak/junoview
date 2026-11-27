"""Match slide and Add a linked copy leave a linked presentation's
read-only slides, and locked objects, alone. Typed slide numbers are the
ones the strip shows.

Match slide must not copy position, size and look onto every object of a
part's read-only slide, locked or not, and "Add a linked copy" must not put
copies on every slide: the part would then count as "changed here", stop
updating, and the next Update would throw the work away. "Add a linked
copy to these slides: 3, 4" reads the strip's numbers, which skip a slide's
versions, not positions in the list. Run here, lifted out of the deck as it
ships.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

STUBS = """
var cur=0,EDIT={};
function partOfSlide(s){return (s&&s.lk)||'';}
function partEditable(id){return !!EDIT[id];}
function out(v){console.log(JSON.stringify(v));}
"""


def _run(script: str, fns: tuple[str, ...]):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    lifted = "\n".join(lift_fn(src, f) for f in fns)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(STUBS + lifted + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_part_slide_is_read_only_until_its_edits_are_enabled():
    got = _run("""
      var own={},part={lk:'sP'};
      var a=[slideReadOnly(own),slideReadOnly(part)];
      EDIT.sP=1;a.push(slideReadOnly(part));
      out(a);""", ("slideReadOnly",))
    assert got == [False, True, False]


def test_linked_copies_skip_read_only_part_slides():
    got = _run("""
      var pres={slides:[{},{},{lk:'sP'},{lk:'sP'},{}]};
      out(cmpWhereSlides([1,2,3,4],'every',''));""",
               ("slideReadOnly", "cmpWhereSlides"))
    assert got == [1, 4]


def test_typed_numbers_are_the_strip_s_numbers():
    got = _run("""
      /* slide 2 has a version: the strip shows 1, 2, (v), 3, 4 */
      var ALT={2:1};
      function slideAtNumber(n){var k=0;for(var i=0;i<5;i++){
        if(ALT[i]) continue; k++; if(k===n) return i;} return -1;}
      out(cmpParseSlides('3, 4',4).idx);""", ("cmpParseSlides",))
    assert got == [3, 4]          # not the hidden version at position 2


def test_match_slide_refuses_a_read_only_slide_and_spares_locks():
    out = assets.deck_js()
    body = out.split("  function matchSlide(fromIdx,toIdx){")[1][:2400]
    assert "    if(slideReadOnly(dst)){" in body
    assert "        if(lk==='all') return;" in body
    assert "          if(lk==='pos'&&MATCH_GEOM[prop]) return;" in body
