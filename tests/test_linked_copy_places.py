"""A linked copy can go to many more places, with every link option.

Add a linked copy offers: slides beside it, every slide, a section,
slides in a range, and specific slides (separated by commas). It has all
the same options as the link options.

The slide-picking rules are run here, lifted out of the deck as it ships,
in a JS engine (helpers_js); the menu is checked as text.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets

FNS = ("cmpSectionSlides", "cmpParseSlides", "cmpWhereSlides",
       "cmpWhereNone", "cmpTypesStore")


def _run(script: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    lifted = "\n".join([lift_var(src, "CMP_WHERE")]
                       + [lift_fn(src, f) for f in FNS])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text("var pres={slides:[]},cur=0;\n"
                     "function out(v){console.log(JSON.stringify(v));}\n"
                     + lifted + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


#: ten slides: 1-2 untagged, 3-6 in "methods", 7-10 in "results"
DECK = ("pres={slides:[{},{},{sec:'m'},{sec:'m'},{sec:'m'},{sec:'m'},"
        "{sec:'r'},{sec:'r'},{sec:'r'},{sec:'r'}]};")


def test_ranges_and_lists_read_as_the_strip_numbers_them():
    got = _run(DECK + """
      out([cmpParseSlides('2-5, 8, 11',10),
           cmpParseSlides('9 - 7;1',10),
           cmpParseSlides('3, three, 0',10),
           cmpParseSlides('4–6',10)]);""")
    assert got[0] == {"idx": [1, 2, 3, 4, 7], "bad": []}   # 11 is past the end
    assert got[1] == {"idx": [0, 6, 7, 8], "bad": []}      # a range either way
    assert got[2] == {"idx": [2], "bad": ["three"]}        # 0 is no slide
    assert got[3] == {"idx": [3, 4, 5], "bad": []}         # an en dash too


def test_each_place_picks_its_slides_and_skips_ones_that_have_a_copy():
    got = _run(DECK + """
      cur=3;                         // slide 4, in "methods"
      var free=[0,1,2,4,6,7,8,9];    // slide 6 has a copy already
      var r={};
      ['every','after','before','next','section'].forEach(function(w){
        r[w]=cmpWhereSlides(free,w,'');});
      r.list=cmpWhereSlides(free,'list','1, 4-6, 9');
      out(r);""")
    assert got["every"] == [0, 1, 2, 4, 6, 7, 8, 9]
    assert got["after"] == [4, 6, 7, 8, 9]
    assert got["before"] == [0, 1, 2]
    assert got["next"] == [4]
    assert got["section"] == [2, 4]       # its section's other free slides
    assert got["list"] == [0, 4, 8]       # 4 is this slide, 6 has one


def test_the_section_is_the_run_of_slides_the_strip_shows():
    got = _run(DECK + "out([cmpSectionSlides(0),cmpSectionSlides(4),"
               "cmpSectionSlides(9)]);")
    assert got == [[0, 1], [2, 3, 4, 5], [6, 7, 8, 9]]


def test_nothing_added_says_why_for_each_place():
    got = _run(DECK + """
      cur=9;var a=cmpWhereNone('next');
      cur=2;var b=cmpWhereNone('next');
      out([a,b,cmpWhereNone('section'),cmpWhereNone('list')]);""")
    assert got == ["This is the last slide", "The next slide has a clone already",
                   "Every slide in this section has a clone already",
                   "Every slide you listed has a clone already"]


def test_grid_rows_are_stored_as_a_set_stores_them():
    got = _run("out([cmpTypesStore(['w','h','x','y','text']),"
               "cmpTypesStore(['w','xc','y'])]);")
    assert sorted(got[0]) == ["place", "size", "text"]
    assert sorted(got[1]) == ["w", "xc", "y"]


def test_the_menu_has_both_columns_and_every_place():
    out = assets.deck_js()
    assert "m.className='sh-menu match-menu cmp-menu cmp-pop cmp-add-pop';" in out
    assert "    menuHead(what,'what stays linked');" in out
    assert "    menuHead(where,'add a clone');" in out
    # a slide in no section is offered no section row
    assert "      if(w==='section'&&!secId) return;" in out
    # the list row asks; the remembered button asks again if it must
    assert "          if(w==='list') cmpAskSlides(); else cmpCloneNow(w);" in out
    assert "      cmpAskSlides();return;" in out
    assert "  function cmpAskSlides(){" in out
    css = assets.deck_css()
    assert ".cmp-add-cols{display:grid;" in css
