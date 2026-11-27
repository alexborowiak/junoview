"""Handouts to fill in and a lecture's ink: the parts that need no
browser.

What is kept and how it is checked (Python and JavaScript alike), the
.pptx both ways, the lists that say what an object's own is, what a
follower of a live presentation is never sent, and the entry points. The
marks, the sheets and the shows are driven in
test_handout_blanks_in_a_browser.py and test_lecture_ink_in_a_browser.py.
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
from junoview.notebook.deck_schema import (
    ANNOT_COMMON,
    DECK_KEYS,
    validate_deck,
)
from junoview.notebook.pptx_read import read_pptx
from junoview.notebook.presentations import as_presentations, lectures
from junoview.server.live import follower_view
from junoview.server.state import _placed_refs

DECK = assets.deck_js()
HTML = assets.deck_html()


def _run(names, script):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    lifted = "\n".join(lift_fn(DECK, f) for f in names)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(lifted + script
                     + "\nconsole.log(JSON.stringify(out));\n",
                     encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_what_an_object_can_say():
    out = _run(("hohWordy", "hohOf"), """
      var out=[{k:'image',hoh:'box'},{k:'image',hoh:'words'},
        {k:'text',hoh:'words'},{hoh:'words'},{k:'arrow',hoh:'box'},
        {k:'text',bib:1,hoh:'words'},{k:'rect',hoh:'x'},{k:'rect'},null]
        .map(hohOf);
    """)
    assert out == ["box", "", "words", "words", "out", "", "", "", ""]


STROKE = {"t": "pen", "c": "#ff3b30", "sw": 4, "pts": [[10.126, 20], [30, 40]]}
LEC = {"id": "l1", "at": 1795600000000.4, "name": "  Week 3  ",
       "seen": ["s0", "s1", 4], "junk": 1,
       "b": [{"sid": "s1", "n": 1, "k": 2, "x": 1, "ink": [
                 STROKE, {"t": "marker", "c": "#fd0", "sw": 22, "pts": [[1, 2]]},
                 {"t": "pen", "c": "red", "sw": 4, "pts": [[1, 2]]},
                 {"t": "pen", "c": "#fff", "sw": 0, "pts": [[1, 2]]},
                 {"t": "pen", "c": "#fff", "sw": 4, "pts": [["1", 2]]}]},
             {"sid": "s2", "n": -1, "k": "3", "ink": []},
             {"sid": "", "ink": [STROKE]}],
       "sl": {"s1": {"layout": "full", "panes": [None], "sid": "other",
                     "nope": 1},
              "s9": {"layout": "full", "panes": [None]}, "s1b": 4}}


def test_a_lecture_is_read_the_same_by_both():
    got = lectures([LEC, {"id": "a b", "b": LEC["b"]}, {"id": "l2", "b": []},
                    7])
    assert len(got) == 1
    lec = got[0]
    assert lec["name"] == "Week 3" and lec["at"] == 1795600000000
    assert lec["seen"] == ["s0", "s1"] and "junk" not in lec
    assert [(b["sid"], b["n"], b["k"], len(b["ink"])) for b in lec["b"]] \
        == [("s1", 1, 2, 2)]
    assert lec["b"][0]["ink"][0]["pts"] == [[10.13, 20.0], [30.0, 40.0]]
    assert lec["b"][0]["ink"][1]["t"] == "pen"      # no other kinds of ink
    # the slides it keeps: those with ink, each by its own name
    assert list(lec["sl"]) == ["s1"] and lec["sl"]["s1"]["sid"] == "s1"
    assert "nope" not in lec["sl"]["s1"]
    # ...and reading it again changes nothing
    assert lectures(got) == got
    said = json.dumps([LEC, {"id": "a b", "b": LEC["b"]},
                       {"id": "l2", "b": []}, 7])
    js = _run(("lecStroke", "lecBoard", "lecNorm"), """
      function normPres(p){return {slides:p.slides.map(function(s){
        var o={layout:s.layout,panes:[null],sid:s.sid};return o;})};}
      var out=lecNorm(""" + said + ",'');")
    assert js == json.loads(json.dumps(got)), js
    assert not lectures(None) and not lectures({"id": "x"})


def test_the_file_format_knows_them():
    assert "lecs" in DECK_KEYS and "hoh" in ANNOT_COMMON
    deck = {"name": "t", "lecs": [LEC], "slides": [
        {"layout": "blank", "panes": [None], "annots": [
            {"k": "rect", "x": 1, "y": 1, "hoh": "box"},
            {"k": "rect", "x": 1, "y": 1, "hoh": "smudge"}]}]}
    out = as_presentations([deck])[0]
    assert out["lecs"][0]["id"] == "l1"
    said = [p for p in validate_deck(deck) if p.path.endswith(".hoh")]
    assert len(said) == 1 and "smudge" in said[0].message
    # a figure on a slide a lecture keeps is a figure the file keeps a copy of
    deck["lecs"][0]["sl"]["s1"] = {"layout": "blank", "annots": [
        {"k": "cell", "x": 1, "y": 1, "ref": "nb::fig"}]}
    assert "nb::fig" in _placed_refs(deck)
    # a step of Ctrl+Z, and what a reload reads
    assert "lecs:(pres.lecs&&pres.lecs.length)?pres.lecs:undefined," in DECK
    assert "if(d.lecs) pres.lecs=d.lecs; else delete pres.lecs;" in DECK
    assert "if(lecs.length) out.lecs=lecs;" in DECK
    # nothing of it goes to a follower of a live presentation
    assert "lecs" not in follower_view({"lecs": [LEC], "slides": []})


def test_the_words_mark_is_the_sanitizers():
    san = lift_fn(DECK, "sanitizeRich")
    assert "var runHh=(tag==='span'&&n.getAttribute('data-hh')==='1');" in san
    assert "if(runHh) n.setAttribute('data-hh','1');" in san
    assert "span[data-hh]" in san                   # words with one are rich
    # one object's own, not the look a clone or a code box carries
    for var in ("CMP_OWN", "CB_KEEP"):
        assert "'hoh'" in lift_var(DECK, var), var
    for var in ("STYLE_MORE", "MATCH_PROPS", "CMP_FIELDS"):
        assert "hoh" not in lift_var(DECK, var), var


def test_a_formula_is_one_piece():
    m = re.search(r"var HOH_ATOM=/(.*)/g;", DECK)
    assert m
    pat = re.compile(m.group(1))
    found = [x.group(0) for x in pat.finditer(
        r"Energy $E = mc^2$ and $$a\over b$$ [@doe2019; p. 3] {fig:ice} "
        r"\autoref{fig:ice} costs $5 or 6")]
    assert found == ["$E = mc^2$", r"$$a\over b$$", "[@doe2019; p. 3]",
                     "{fig:ice}", r"\autoref{fig:ice}"]


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_pptx_has_them_both_ways():
    items = [
        {"t": "text", "x": 5, "y": 5, "w": 60, "h": 12, "sizePct": 5,
         "color": "#16202b", "align": "left", "paras": [{"runs": [
             {"t": "Some "}, {"t": "hidden", "hh": 1}, {"t": " words"}]}]},
        {"t": "text", "x": 5, "y": 25, "w": 60, "h": 12, "sizePct": 5,
         "color": "#16202b", "align": "left", "text": "All of it",
         "hoh": "words", "link": {"to": "url", "href": "https://a.b/"}},
        {"t": "rect", "x": 5, "y": 45, "w": 20, "h": 20, "fill": "#ff0000",
         "hoh": "box"},
        {"t": "line", "x1": 5, "y1": 80, "x2": 30, "y2": 80,
         "color": "#ff0000", "hoh": "out"},
        {"t": "table", "x": 40, "y": 45, "w": 30, "h": 20, "sizePct": 2,
         "rows": [["a", "b"]], "hoh": "box"}]
    data, rep = build_pptx({"page": {"mm": [338.67, 190.5]},
                            "slides": [{"items": items}]})
    assert rep["skipped"] == 0
    x = zipfile.ZipFile(io.BytesIO(data)).read("ppt/slides/slide1.xml").decode()
    assert x.count("<jv:handout ") == 5
    # where the schema has an object's extension: after its link
    assert re.search(r"<p:cNvPr [^>]*><a:hlinkClick [^>]*/><a:extLst>", x)
    # ...and a run's, after its typeface and link
    assert re.search(r'hide="words"/></a:ext></a:extLst></a:rPr>'
                     r"<a:t>hidden</a:t>", x)
    got = read_pptx(data, "x.pptx")["spec"]["slides"][0]["items"]
    assert [i.get("hoh", "") for i in got] == ["", "words", "box", "out",
                                               "box"]
    assert [r.get("hh", 0) for p in got[0]["paras"] for r in p["runs"]] \
        == [0, 1, 0]
    # the import: a span on the words, the object's own key
    run = lift_fn(DECK, "pptRunHtml")
    assert "if(r.hh) h='<span data-hh=\"1\">'+h+'</span>';" in run
    assert "if(it.hoh&&hohOf({k:a.k,hoh:it.hoh})) a.hoh=it.hoh;" in DECK


def test_a_words_file_names_its_controls():
    out = _run(("hohDocx",), """
      var out=[hohDocx('<w:r/>'),hohDocx('')];""")
    assert '<w:tag w:val="junoview.handout"/>' in out[0]
    assert "<w:sdtContent><w:r/></w:sdtContent>" in out[0] and out[1] == ""
    assert "if(hhW) out=keepH+hohDocx(out);" in DECK
    assert "var hhC=ln==='sdt'&&hohDocxIs(c);" in DECK


def test_the_doors_are_words_and_icons_on_the_present_tab():
    at = HTML.index('class="rbn-grp rbn-handouts"')
    grp = HTML[at:HTML.index('<span class="rbn-lab">Handouts</span>', at)]
    assert 'data-tab="present"' in grp
    for i, words in (("pr-hoh", "Hide in handouts"),
                     ("pr-handouts", "Handouts"),
                     ("pr-lecink", "Lecture ink")):
        btn = grp[grp.index(f'id="{i}"'):]
        btn = btn[:btn.index("</button>")]
        assert words in btn and "data-ic=" in btn, i
    for ic in ("blanks", "handout"):
        assert ic in branding.icons_map(), ic
    # a logbook has the first on Review, and no show to draw in
    assert "['.rbn-handouts','lbreview']" in DECK
    assert "'#pr-handouts','#pr-lecink'" in DECK
    # nothing is drawn over the slide: the marks are only read by the sheet
    css = assets.deck_css()
    assert "[data-hh]" not in css.replace(".hoh-line [data-hl]", "")


def test_the_show_notes_what_was_wiped():
    js = assets.load("js/deck/51-talk-tools.js")
    assert "inkPast.push({s:s,list:list.slice(),b:lecBoards(s)});" in js
    assert "lecWipe(s,had);" in lift_fn(DECK, "inkClearHere")
    leave = lift_fn(DECK, "inkLeave")
    assert "alt:'Keep for a PDF'," in leave
    assert "if(yes==='alt'){lectures();return;}" in leave
    # a lecture for each file the show was on
    assert (".forEach(function(x){lecKeep(x.deck,lecOf(x.deck,show,store));});"
            in leave)
    # a build in the show does not draw the slide again, and is noted too
    assert "if(typeof lecTrack==='function') lecTrack();" in lift_fn(
        DECK, "renderSlide")
    # the copy of a slide is the slide, without what is the speaker's
    assert "['notes','comments','narr','cuts','opt','alt']" in lift_fn(
        DECK, "lecCopy")


def test_a_handout_of_several_sheets_is_not_cut():
    css = assets.deck_css()
    at = css.index(".ho-slot{")
    assert "contain:strict;" in css[at:css.index("}", at)]
