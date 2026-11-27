"""Paste with links keeps the link between the objects pasted together.

Copy a matched box and a box that matches it, then Paste with links into
another presentation (or cut, then Paste with links in the same one). The
copy of the matched box takes its original's name back, so its partner
must be pointed at that name and not at a fresh one. A paste into another
presentation must not compare slide positions across decks or keep a
clone-set id that joins that deck's own set. Run here, lifted out of the
deck as it ships.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets

STUBS = """
var lnkSeq=0,cinstSeq=0,pres;
function deep(o){return JSON.parse(JSON.stringify(o));}
function nextGrp(){return 1;}
function figId(){return 'f'+Math.random().toString(36).slice(2,7);}
function out(v){console.log(JSON.stringify(v));}
var ONE={name:'One',slides:[{annots:[
  {k:'text',text:'Matched',x:10,y:10,w:20,h:10,bg:'#f00',lid:'lA'},
  {k:'rect',x:40,y:10,w:20,h:10,bg:'#f00',lnk:[{of:'lA',k:'fill'}]}]}]};
function paste(buf,into,keep){
  var c=independentCopies(buf,into.slides[0],{});lnkPasteJoin(c,buf);
  into.slides[0].annots=(keep?into.slides[0].annots:[]).concat(c);
  return lnkScan().edges.length;
}
"""


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    lifted = "\n".join([lift_var(src, "LNK_TYPES")] + [
        lift_fn(src, f) for f in ("independentCopies", "refStripEq", "refIsEq",
                                  "lnkPasteJoin",
                                  "lnkScan", "lnkTypeOf", "lnkMint",
                                  "nextCinst")])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(lifted + "\n" + STUBS + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_into_another_presentation_the_pair_stays_linked():
    got = _run("""
      var buf=deep(ONE.slides[0].annots);
      pres={name:'Two',slides:[{annots:[]}]};
      out(paste(buf,pres,false));""")
    assert got == 1


def test_after_a_cut_the_pair_stays_linked():
    got = _run("""
      pres=deep(ONE);var buf=deep(pres.slides[0].annots);
      out(paste(buf,pres,false));""")
    assert got == 1


def test_a_copy_beside_its_original_still_joins_it():
    got = _run("""
      pres=deep(ONE);var buf=deep(pres.slides[0].annots);
      out(paste(buf,pres,true));""")
    assert got == 2      # the original's link, and the copies' own


def test_a_paste_elsewhere_compares_nothing_with_its_old_slide():
    out = assets.deck_js()
    assert "dx=dy=(clipFrom===cur&&clipDeck===pres.name)?3:0;" in out
    assert "return (clipFrom===cur&&clipDeck===pres.name)?c:null;" in out
    assert ("    if(linked&&otherDeck) copies.forEach(function(cp){\n"
            "      delete cp.cmp;delete cp.ci;delete cp.cinst;});") in out
