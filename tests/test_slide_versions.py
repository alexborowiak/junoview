"""Alternative versions of one slide.

A group is a contiguous run of slides sharing `alt`. The first of the run
is the main one and nothing stores that: starring an alternative moves it
to the head, which the ordinary slides snapshot already undoes. The
alternatives stay real entries in pres.slides, never nested, so code that
walks the list treats each as a full slide. Four places must skip them:
what plays, what exports, what the strip shows and what the numbers count.

The model half runs in JS: where a run starts and ends, which member is the
main one, what the numbers say, and what the normaliser does to a stray
tag.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets

_STUBS = """
var pres={slides:[]},cur=0;
"""
# these read any deck (a reference to another file's slide); the old
# names read `pres`
_FNS = ("altRun", "altRunOf", "slideIsAlt", "slideIsAltOf", "slideNo",
        "slideNoOf", "slideCount", "slidesNumbered", "slideNosOf",
        "exportRangeParse", "slideAtNumber", "normAlts", "slideNoSay")


def _run(script: str):
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    src = assets.deck_js()
    pre = _STUBS + "\n".join(lift_fn(src, f) for f in _FNS) + "\n"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(pre + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        return json.loads([ln for ln in r.stdout.splitlines()
                           if ln.startswith("{")][-1])


# ------------------------------------------------------------ the model


def test_the_first_of_a_run_is_the_main():
    got = _run("""
      pres.slides=[{},{alt:'g'},{alt:'g'},{alt:'g'},{}];
      console.log(JSON.stringify({
        run:altRun(2), alts:[0,1,2,3,4].map(slideIsAlt),
        single:altRun(0)}));
    """)
    assert got["run"] == {"at": 1, "n": 3, "gid": "g"}
    assert got["alts"] == [False, False, True, True, False]
    assert got["single"] is None


def test_numbers_count_mains_only():
    """The strip, the furniture's {n}/{N} and the counter all agree with
    the talk and the paper: five entries, three slides."""
    got = _run("""
      pres.slides=[{},{alt:'g'},{alt:'g'},{alt:'g'},{}];
      console.log(JSON.stringify({
        nos:[0,1,2,3,4].map(slideNo), count:slideCount()}));
    """)
    assert got["nos"] == [1, 2, 2, 2, 3]
    assert got["count"] == 3


def test_a_list_tells_two_versions_of_a_slide_apart():
    """They have one number, so a list of things on slides says which."""
    got = _run("""
      pres.slides=[{},{alt:'g'},{alt:'g'},{alt:'g',label:'Short'},{}];
      console.log(JSON.stringify({no:[0,1,2,3,4].map(slideNo),
        say:[0,1,2,3,4].map(slideNoSay)}));
    """)
    assert got["no"] == [1, 2, 2, 2, 3]
    assert got["say"] == ["1", "2", "2, Version 2", "2, Short", "3"]


def test_a_stray_tag_becomes_a_slide_of_its_own():
    """A tag that reappears after its run has closed is dropped -- a
    dragged-away version is not teleported back, it just stops being a
    version. A run of one dissolves."""
    got = _run("""
      pres.slides=[{alt:'g'},{alt:'g'},{},{alt:'g'},{alt:'lone'}];
      normAlts();
      console.log(JSON.stringify({tags:pres.slides.map(
        function(s){return s.alt||'';})}));
    """)
    assert got["tags"] == ["g", "g", "", "", ""]


def test_a_divider_can_never_split_a_group():
    """Every member takes the head's section."""
    got = _run("""
      pres.slides=[{sec:'a',alt:'g'},{sec:'b',alt:'g'},{alt:'g'},{sec:'b'}];
      normAlts();
      console.log(JSON.stringify({secs:pres.slides.map(
        function(s){return s.sec||'';})}));
    """)
    assert got["secs"] == ["a", "a", "a", "b"]


# ---------------------------------------------------- the four places


def test_an_alternative_is_never_part_of_the_show(out):
    """slideSkipped is the one predicate presenter mode, the arrows, the
    counter, the overview dimming and the strip's mark all read. It is
    the first clause, before cuts and Running late."""
    body = out.split("function slideSkipped(i){")[1].split("\n  }")[0]
    assert "    if(slideIsAlt(i)) return true;" in body
    assert body.index("slideIsAlt(i)") < body.index("inCut(sl,activeCut())")


def test_exports_show_the_main_only(out):
    """outputSlides never consulted slideSkipped -- deliberately, so a
    rehearsal cut does not silently trim a PDF -- so the deck-state half
    of the test is asked there directly. PDF, pptx and standalone HTML
    all read that one list."""
    body = out.split("function outputSlides(withHidden){")[1].split("\n  }")[0]
    assert "      if(slideIsAlt(i)) return;" in body


def test_the_strip_collapses_versions_under_their_main(out):
    """Hidden unless the group is open -- or it is the slide you are on,
    which always shows because refreshThumb looks its row up by
    data-idx. The main wears the pill and the pill is the fold toggle;
    a version wears its name where 'not shown' would go."""
    film = out[out.index("function renderFilm(){"):]
    film = film[:film.index("  function clearFilmMarks(){")]
    assert "      var ar=altRun(i),isAlt=!!(ar&&i>ar.at);" in film
    assert "      if(isAlt&&!altOpen[ar.gid]&&i!==cur) return;" in film
    assert "        pill.className='film-mark alt-pill';" in film
    assert "          if(open) delete altOpen[ar.gid]; else altOpen[ar.gid]=1;" in film
    assert "        mark('alt',s.label||('Version '+(i-ar.at+1))," in film
    # Version 1 is the master, and a version can be promoted from its row
    assert "(s.label||'Version 1')+' (main)'" in film
    assert "prm.className='film-mark alt-pill alt-promote';" in film
    # fold state is session-only: never on pres, never in the undo stack
    assert "  var altSeq=0,altOpen={};" in out
    assert "altOpen" not in out.split("function histState(keys){")[1].split("\n  }")[0]


def test_starring_moves_the_slide_to_the_head(out):
    """No stored flag: the main is the first of the run, so starring is a
    splice the ordinary slides snapshot already undoes."""
    body = out.split("  function starVersion(i){")[1].split("\n  }")[0]
    assert ("    var s=pres.slides.splice(i,1)[0];\n"
            "    pres.slides.splice(r.at,0,s);") in body
    assert "    cur=pres.slides.indexOf(keep);" in body


def test_duplicate_never_grows_a_group(out):
    """New version is the verb that does. A duplicate is an ordinary
    slide placed after the whole group, or it would land inside the run
    and become a version."""
    # (the copying rules are slideCopyAt's, which putSlideCopy and the
    # slide sorter share)
    body = out.split("  function slideCopyAt(source,i){")[1].split("\n  }")[0]
    assert "    delete cp.alt;" in body
    assert "    var at=ar?(ar.at+ar.n):(i+1);" in body
    dup = out.split("  function dupSlide(i){")[1].split("\n  }")[0]
    assert "    return putSlideCopy(s,i);" in dup


def test_delete_slide_hands_a_version_to_its_group(out):
    body = out.split("  function delSlide(i){")[1].split("\n  }")[0]
    assert "    if(delVersion(i)) return true;" in body


def test_the_doors(out):
    """Home > This slide > New version, always; the star only when the
    slide is grouped, pressed and inert on the main. And the right-click
    menu on the strip, where the thing being versioned is visible."""
    html = assets.deck_html()
    assert 'id="hm-version"' in html and 'id="hm-main" hidden' in html
    assert "    if(b) b.addEventListener('click',function(){addVersion(cur);});" in out
    assert "      st.hidden=!r;\n      st.disabled=!!(r&&!isA);" in out
    assert "    row('New version of this slide',function(){addVersion(i);}," in out
    assert ("      row('Make this the main version',"
            "function(){starVersion(i);},") in out
    # every ribbon layout lists the two new buttons beside Duplicate
    assert out.count("'hm-newslide','hm-dupslidewrap','hm-version','hm-main',") >= 8


def test_the_tag_survives_every_rebuild():
    """The five schema touches, in one commit -- the parity test goes red
    if one is missed."""
    root = Path(__file__).resolve().parent.parent
    js = assets.deck_js()
    assert "        if(typeof s.alt==='string'&&s.alt) o.alt=s.alt;" in js
    py = (root / "src" / "junoview" / "notebook" / "presentations.py").read_text(
        encoding="utf-8")
    assert 'if isinstance(s.get("alt"), str) and s["alt"].strip():' in py
    schema = (root / "src" / "junoview" / "notebook" / "deck_schema.py").read_text(
        encoding="utf-8")
    assert '"alt": (str, "The version group this slide belongs to.' in schema
    doc = (root / "DECK-FORMAT.md").read_text(encoding="utf-8")
    assert "| `alt` | str |" in doc


# ------------------------------------------------------ deleting a version

_DEL_STUBS = """
var activePane=0,selAnnot=null,selSet=[],said=[],steps=0;
function histSettle(){}
function markDirty(){steps++;}
function refresh(){}
function normSections(){normAlts();}
function toast(t){said.push(t);}
function isLogbook(){return false;}
function pageOf(){return {};}
function partGuardMove(){return false;}
"""


def _del(slides: list, at: int, on: int, verb: str = "delVersion"):
    from helpers_js import lift_fn
    src = assets.deck_js()
    lifted = "\n".join(lift_fn(src, f) for f in
                       ("delVersion", "delSlide", "altRelabel"))
    return _run(_DEL_STUBS + lifted + f"""
      pres.slides={json.dumps(slides)};cur={on};
      var ok={verb}({at});
      console.log(JSON.stringify({{ok:ok,cur:cur,steps:steps,said:said,
        slides:pres.slides.map(function(s){{
          return [s.t,s.alt||'',s.label||''];}})}}));
    """)


_GROUP = [{"t": "a"}, {"t": "m", "alt": "g"},
          {"t": "v2", "alt": "g", "label": "Version 2"},
          {"t": "v3", "alt": "g", "label": "Version 3"}, {"t": "z"}]


def test_deleting_the_version_you_are_on_shows_the_next():
    got = _del(_GROUP, 2, 2)
    assert got["ok"] is True and got["steps"] == 1   # one undo step
    assert got["slides"] == [["a", "", ""], ["m", "g", ""],
                             ["v3", "g", "Version 2"], ["z", "", ""]]
    assert got["cur"] == 2                            # the next version
    assert got["said"] == ["“Version 2” deleted. "
                           "Ctrl+Z brings it back"]


def test_deleting_the_last_version_you_are_on_shows_the_one_before():
    got = _del(_GROUP, 3, 3)
    assert got["cur"] == 2 and got["slides"][2] == ["v2", "g", "Version 2"]


def test_deleting_another_version_keeps_your_slide():
    got = _del(_GROUP, 2, 4)
    assert got["cur"] == 3 and got["slides"][got["cur"]][0] == "z"


def test_deleting_the_master_promotes_the_next():
    got = _del(_GROUP, 1, 1, "delSlide")
    assert got["slides"][1:3] == [["v2", "g", ""], ["v3", "g", "Version 2"]]
    assert got["cur"] == 1
    assert "is the main version now" in got["said"][0]


def test_deleting_the_last_alternative_leaves_a_plain_slide():
    two = [{"t": "m", "alt": "g"}, {"t": "v2", "alt": "g",
                                    "label": "Version 2"}]
    got = _del(two, 0, 0, "delSlide")
    assert got["slides"] == [["v2", "", ""]] and got["cur"] == 0
    got = _del(two, 1, 1, "delSlide")
    assert got["slides"] == [["m", "", ""]] and got["cur"] == 0


def test_a_slide_on_its_own_is_not_a_version():
    got = _del(_GROUP, 0, 0)
    assert got["ok"] is False and got["steps"] == 0


def test_every_version_has_a_delete_door(out):
    """Words and an icon on each version in the open group, and a row in
    the strip's right-click menu, for a version and for its master."""
    assert "vdl.textContent='\u2715 Delete';" in out
    assert "    row('Delete',function(){delSlide(i);},isAlt?" in out
    # ...and a logbook's sections have a menu of their own
    assert ("cmRow(l.m,'Delete this version','',"
            "function(){lbVerDelete(gid,g.on);},") in out


def test_a_typed_number_is_the_one_on_the_thumbnail():
    """Slide 2 has two versions: 2 is both of them, and 3 is the slide
    after them, whatever place they have in the list."""
    got = _run("""
      pres.slides=[{},{alt:'g'},{alt:'g'},{},{}];
      console.log(JSON.stringify({
        two:slidesNumbered([2]), last:exportRangeParse('3-4'),
        past:exportRangeParse('5'), all:exportRangeParse('all'),
        nos:slideNosOf([0,1,2,3]), at:slideAtNumber(3)}));
    """)
    assert got == {"two": [1, 2], "last": [3, 4], "past": False,
                   "all": None, "nos": [1, 2, 3], "at": 3}
    # a link asks for the same number it shows
    sel = assets.load("js/deck/25-selecting.js")
    assert "var idx=slideAtNumber(+n[1]);" in sel
    assert "return i<0?'':(isLogbook()?'page ':'slide ')+slideNo(i);" in sel
