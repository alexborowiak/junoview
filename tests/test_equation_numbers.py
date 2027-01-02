r"""Equation numbers, and equations in a .pptx as PowerPoint's own maths.

An equation is numbered when it says so (``eqn`` on its box or paragraph)
or has a label. The count runs through the file in reading order, or from
1 in each section with the section's number in front. Where the number is
and how it reads is set by ``pres.eqno``. In a .pptx a formula is an
m:oMath in an mc:AlternateContent, with its number after a # (as Word and
PowerPoint write it), and a picture of the box for a reader that has no
a14. What is drawn, the controls and the export itself are driven in
``tests/test_equation_numbers_in_a_browser.py``.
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

from junoview import assets
from junoview.notebook.pptx_read import read_pptx
from junoview.notebook.presentations import as_presentations, equation_numbers

DECK = Path(assets.__file__).parent / "js" / "deck"
PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0k"
       "AAAAFklEQVR4nGP8z8DwnwEIGJkYGBgYAAAeBAIB0n1eJQAAAABJRU5ErkJggg==")
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"


def _run(fns: tuple, body: str, variables: tuple = ()):
    from helpers_js import js_engine, lift_fn, lift_var
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    script = "\n".join(lift_var(src, v) for v in variables) + "\n" + "\n".join(
        lift_fn(src, f) for f in fns) + "\n" + body
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        return json.loads([ln for ln in r.stdout.splitlines()
                           if ln.startswith("@")][-1][1:])


# ---------------------------------------------------------------- the file's

GIVEN = [None, 3, [], {}, {"s": "l"}, {"s": "r"}, {"by": "sec", "br": "sq"},
         {"by": "page"}, {"br": "no", "x": 1}, {"br": "(", "s": "l"}]


def test_the_two_readers_agree_on_how_a_file_numbers():
    got = _run(("eqnoNorm", "eqnoSay"),
               f"console.log('@'+JSON.stringify({json.dumps(GIVEN)}"
               ".map(eqnoNorm)));")
    assert got == [equation_numbers(v) for v in GIVEN]
    assert got[4] == {"s": "l"} and got[6] == {"by": "sec", "br": "sq"}
    assert got[8] == {"br": "no"} and got[9] == {"s": "l"}


def test_a_file_keeps_how_it_numbers_and_what_is_numbered():
    for kind in ("", "logbook", "poster"):
        p = {"name": "d", "eqno": {"s": "l", "by": "sec", "br": "sq"},
             "slides": [{"layout": "blank", "annots": [
                 {"k": "text", "x": 1, "y": 1, "text": "$$a$$", "maths": 1,
                  "eqn": 1}]}]}
        if kind:
            p["kind"] = kind
        out = as_presentations([p])[0]
        assert out["eqno"] == p["eqno"], kind
        assert out["slides"][0]["annots"][0]["eqn"] == 1
    decks = (DECK / "10-decks.js").read_text("utf-8")
    assert "if(eqn) out.eqno=eqn;" in decks            # normPres
    assert "eqno:pres.eqno||undefined," in decks       # histState...
    assert "if(d.eqno) pres.eqno=d.eqno; else delete pres.eqno;" in decks


def test_the_number_of_an_equation_and_how_it_reads():
    got = _run(("eqnoNorm", "eqnoSay", "refEqCounter", "refEqDrawn"), r"""
function run(eqno,secs){
  var c=refEqCounter({eqno:eqno});
  return secs.map(function(s){c.sec=s;return refEqDrawn(c.put({}));});
}
var c=refEqCounter({}),m,out=[];
c.put({});m=c.at();
out.push(c.put({}).no,c.put({}).no);     /* a slide */
c.back(m);out.push(c.put({}).no);        /* its version: from where it began */
console.log('@'+JSON.stringify([
  run(null,[0,0,1,2]),run({by:'sec'},[0,1,1,2,0]),
  run({br:'sq',by:'sec'},[3]),run({br:'no'},[0,0]),out]));
""")
    assert got[0] == ["(1)", "(2)", "(3)", "(4)"]
    # before the first section, plain numbers of their own
    assert got[1] == ["(1)", "(1.1)", "(1.2)", "(2.1)", "(2)"]
    assert got[2] == ["[3.1]"] and got[3] == ["1", "2"]
    assert got[4] == ["2", "3", "2"]


def test_a_reference_reads_the_number_that_is_drawn():
    got = _run(("refEqDrawn", "refOne", "refAnd", "refNumList", "refGroup"), r"""
var REF_KW={equation:['eq.','eqs.','Equation','Equations'],
  figure:['fig.','figs.','Figure','Figures']};
function refWords(t){return t.words||'';}
function E(n,no,say){return {kind:'equation',n:n,no:no,say:say,file:'A'};}
var a=E(4,'2.1','(2.1)'),b=E(5,'2.2','(2.2)'),c=E(6,'2.3','(2.3)'),q=E(1,'1','[1]');
console.log('@'+JSON.stringify([
  ['ref','eqref','autoref','cref','Cref','nameref'].map(
    function(k){return refOne(k,a);}),
  refOne('eqref',q),refOne('ref',q),
  refGroup('cref',[a,b,c],'A',{}),refGroup('ref',[b,a],'A',{}),
  refGroup('eqref',[a,c],'A',{}),
  refOne('eqref',{kind:'equation',n:7})]));
""")
    assert got[0] == ["2.1", "(2.1)", "Equation (2.1)", "eq. (2.1)",
                      "Equation (2.1)", "(2.1)"]
    assert got[1] == "[1]" and got[2] == "1"
    assert got[3] == "eqs. (2.1) to (2.3)" and got[4] == "2.1 and 2.2"
    assert got[5] == "(2.1) and (2.3)" and got[6] == "(7)"


def test_which_boxes_are_one_equation():
    got = _run(("refIsEq", "refEqWhole"), r"""
console.log('@'+JSON.stringify([
  {k:'text',maths:1,text:'$x$'},{k:'text',text:'$$a=b$$'},
  {k:'text',text:' $$a$$ and $$b$$ '},{k:'text',text:'words\n$$a$$'},
  {k:'text',md:1,text:'words\n$$a$$'},{k:'text',text:'$x$'},
  {k:'text',flow:1,text:'$$a$$'},{k:'rect'}].map(function(a){
    return [refIsEq(a),refEqWhole(a)];})));
""")
    assert got == [[True, True], [True, True], [True, False], [True, False],
                   [True, True], [False, False], [False, False], [False, False]]


def test_a_copy_of_an_equation_is_numbered_with_no_label():
    got = _run(("refIsEq", "refStripEq", "refLinesNew", "refEnvRanges",
                "refInEnv", "refUnique"), r"""
var pages=[];
function refIndex(){return {byName:{'eq:one':[1],'eq:one-2':[1],'eq:two':[1]}};}
var held=function(l){return l!=='eq:gone';};
var a={k:'text',maths:1,text:'$$a=b$$',lbl:'eq:a'},
    b={k:'text',text:'w\n$$a$$',html:'<p>w</p><p data-lbl="eq:a">$$a$$</p>'
      +'<p data-lbl="eq:gone">$$b$$</p>'},
    c={k:'text',maths:1,text:'$$\\begin{align}a&=b\\label{eq:one}\\\\c&=d'
      +'\\label{eq:two}\\\\e&=f\\label{eq:gone}\\end{align}$$'},
    d={k:'image',lbl:'fig:a'};
[a,b,c,d].forEach(function(x){refStripEq(x,held);});
console.log('@'+JSON.stringify([a,b.html,c.text,d]));
""", ("REF_LBL", "LABEL_RE", "REF_ENV_RE"))
    assert got[0]["eqn"] == 1
    assert got[1] == ('<p>w</p><p data-eqn="1">$$a$$</p>'
                      '<p data-lbl="eq:gone">$$b$$</p>')
    assert re.findall(r"\\label\{([^}]*)\}", got[2]) == [
        "eq:one-3", "eq:two-2", "eq:gone"]
    assert "eqn" not in got[3]


def test_a_paragraphs_number_is_said_wherever_its_label_is():
    notes = (DECK / "20-notes-and-tables.js").read_text("utf-8")
    for line in ("if(at.eqn) p.eqn=1;",
                 "if(e.getAttribute('data-eqn')==='1') at.eqn=1;",
                 "put('data-eqn',(p.eqn&&paraEqnOk(p,e))?1:'');",
                 "if(p.eqn&&paraEqnOk(p)) s+=' data-eqn=\"1\"';"):
        assert line in notes, line
    assert "p.eqn?1:0,p.rh||'',p.rc||''," in notes   # paraKey
    assert "&&!p.eqn" in notes                         # parasPlain
    assert "p[data-eqn]" in (DECK / "15-annotations.js").read_text("utf-8")


def test_words_being_typed_are_never_typeset():
    """Words being typed are never typeset.

    A page added to a logbook under the caret must not typeset the column
    being typed in, or the next commit stores the rendered equations with
    the LaTeX gone."""
    notes = (DECK / "20-notes-and-tables.js").read_text("utf-8")
    begin = notes.split("    function beginEdit(){")[1].split("\n    }\n")[0]
    end = notes.split("    function endEdit(){")[1].split("\n    }\n")[0]
    assert begin.index("el.classList.add('mathjax_ignore');") \
        < begin.index("el.contentEditable=editMode")
    assert "el.classList.remove('mathjax_ignore');" in end


def test_the_doors_are_words_with_an_icon_on_the_row():
    html = (Path(assets.__file__).parent / "html" / "deck.html").read_text(
        "utf-8")
    for bid, words in (("eq-number", "Number equation"),
                       ("eq-nums", "Equation numbers"),
                       ("fmt-eqnum", "Number equation")):
        m = re.search(rf'id="{bid}"[\s\S]*?</button>', html)
        assert m and "data-ic=" in m.group(0) and words in m.group(0), bid
    # References is every file's tab; its Captions group is not a logbook's
    cap = html.split('class="rbn-grp rbn-lbxref"')[1].split("</span>\n")[0]
    assert "data-kinds" not in cap.split(">")[0]


# --------------------------------------------------------------- the formulas

def test_which_dollars_are_maths_in_an_export():
    got = _run(("texIsh", "texInline", "texEnd", "texFrom", "texFind",
                "omFind"), r"""
console.log('@'+JSON.stringify([
  omFind('It costs $5 and $10',false),
  omFind('where $x$ is',false).map(function(f){return f.tex;}),
  omFind('a $$b\n=c$$ d $\\alpha$',false).map(function(f){return [f.tex,f.d];}),
  omFind('\\(x^2\\) and \\[y\\]',false).map(function(f){return [f.tex,f.d];}),
  omFind('$ 5 $',true).map(function(f){return f.tex;}),
  omFind('$5 or $x^2$',false).map(function(f){return f.tex;})]));
""")
    assert got[0] == []
    assert got[1] == ["x"]
    assert got[2] == [["b\n=c", True], ["\\alpha", False]]
    assert got[3] == [["x^2", False], ["y", True]]
    assert got[4] == ["5"]
    assert got[5] == ["x^2"]


OM = ('<m:sSup><m:sSupPr><m:ctrlPr>\x01010\x02</m:ctrlPr></m:sSupPr><m:e>'
      '<m:r>\x01010\x02<m:t>c</m:t></m:r></m:e><m:sup><m:r>\x01010#FF0000\x02'
      '<m:t>2</m:t></m:r></m:sup></m:sSup>')


def _spec(**more):
    item = {"t": "text", "x": 10, "y": 10, "w": 40, "h": 12, "sizePct": 4,
            "color": "#112233", "text": "c²", "omk": 1.05, "descr": "c^2",
            "paras": [{"runs": [{"t": "c²", "om": OM, "d": 1, **more}],
                       "eq": 1, "lvl": 0}]}
    return {"title": "t", "widthMm": 338.67, "heightMm": 190.5, "bg": "#ffffff",
            "slides": [{"bg": "#ffffff", "items": [item]}]}


def _slide(spec) -> tuple[bytes, str]:
    from helpers_js import build_pptx, js_engine
    if js_engine() is None:
        pytest.skip("no JS engine")
    data, report = build_pptx(spec)
    assert report["skipped"] == 0
    return data, zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")


def test_a_formula_is_powerpoints_own_maths_in_the_words_size_and_colour():
    data, xml = _slide(_spec())
    assert 'Requires="a14"' in xml and "<a14:m " in xml
    choice, fall = xml.split("<mc:Fallback>")
    assert f'<m:oMathPara xmlns:m="{M}">' in choice
    assert "<m:t>c</m:t>" in choice and "oMath" not in fall
    # 4% of a 540 pt page is 21.6 pt, at what the slide draws its maths at
    assert choice.count('sz="2268"') == 3
    # the letter's and the raised one's place, in the words' colour; the 2's own
    assert len(re.findall(r'<a:srgbClr val="112233"', choice)) == 2
    assert '<a:srgbClr val="FF0000"' in choice
    assert 'typeface="Cambria Math"' in choice
    assert "\x01" not in xml and "\x02" not in xml
    assert 'descr="c^2"' in choice
    # with no picture, the words are what a reader with no a14 has
    assert "<a:t>c²</a:t>" in fall
    # one shape in the file, whichever is read
    assert re.findall(r'<p:cNvPr id="(\d+)"', choice.split("<mc:Choice")[1]
                      ) == re.findall(
        r'<p:cNvPr id="(\d+)"', fall.split("</mc:Fallback>")[0])


def test_its_picture_is_for_a_reader_with_no_maths():
    spec = _spec()
    spec["slides"][0]["items"][0].update(
        mpic=PNG, mbox={"x": 9, "y": 8, "w": 42, "h": 16})
    data, xml = _slide(spec)
    fall = xml.split("<mc:Fallback>")[1]
    rid = re.search(r'<p:pic>.*r:embed="(rIdM\d+)"', fall).group(1)
    z = zipfile.ZipFile(io.BytesIO(data))
    rels = z.read("ppt/slides/_rels/slide1.xml.rels").decode()
    target = re.search(rf'Id="{rid}"[^>]*Target="\.\./(media/[^"]+)"', rels) \
        or re.search(rf'Target="\.\./(media/[^"]+)"[^>]*Id="{rid}"', rels)
    assert z.read("ppt/" + target.group(1))[:8] == b"\x89PNG\r\n\x1a\n"


def test_its_number_is_the_equations_own():
    _, xml = _slide(_spec(no="(2.1)"))
    choice = xml.split("<mc:Fallback>")[0]
    assert '<m:eqArr><m:eqArrPr><m:maxDist m:val="1"/>' in choice
    assert "<m:t>#</m:t>" in choice and "<m:t>(2.1)</m:t>" in choice
    assert "   (2.1)" in xml.split("<mc:Fallback>")[1]


def test_words_with_no_formula_are_written_as_they_were():
    spec = _spec()
    spec["slides"][0]["items"][0]["paras"][0]["runs"] = [{"t": "words"}]
    _, xml = _slide(spec)
    assert "AlternateContent" not in xml and "descr=" not in xml


def test_a_pptx_hands_its_formulas_back():
    spec = _spec(no="(1)")
    spec["slides"][0]["items"][0]["paras"].insert(
        0, {"runs": [{"t": "Words and "}, {"t": "c²", "om": OM, "d": 0}],
            "lvl": 0})
    spec["slides"][0]["items"][0].update(
        mpic=PNG, mbox={"x": 9, "y": 8, "w": 42, "h": 16})
    data, _ = _slide(spec)
    items = read_pptx(data, "x.pptx")["spec"]["slides"][0]["items"]
    # the box, not its picture
    assert [it["t"] for it in items] == ["text"]
    p0, p1 = items[0]["paras"]
    assert [bool(r.get("om")) for r in p0["runs"]] == [False, True]
    assert p0["runs"][1]["t"] == "c2"
    om = p1["runs"][0]["om"]
    assert om.startswith("<") and "oMathPara" in om and "maxDist" in om
    # a letter of maths leans; the words it is in do not
    assert not any(r["i"] or r["b"] for p in (p0, p1) for r in p["runs"])
    assert p1["runs"][0]["font"] == "" and p1["runs"][0]["color"] == "#112233"
    assert items[0]["i"] is False


@pytest.mark.parametrize("jc, side", [
    (None, "center"), ("left", "left"), ("right", "right")])
def test_an_equation_is_at_the_side_of_its_box_that_it_says(jc, side):
    """PowerPoint goes by the formula's own justification, never by the
    paragraph's: the box's words are left unless they say otherwise."""
    spec = _spec(**({"jc": jc} if jc else {}))
    spec["slides"][0]["items"][0]["align"] = "left"
    data, xml = _slide(spec)
    assert f'<m:jc m:val="{side}"/>' in xml
    it = read_pptx(data, "x.pptx")["spec"]["slides"][0]["items"][0]
    assert it["align"] == side


def test_a_formula_over_words_does_not_say_where_the_words_go():
    spec = _spec()
    it = spec["slides"][0]["items"][0]
    it["align"] = "right"
    it["paras"].append({"runs": [{"t": "Words"}], "lvl": 0})
    data, _ = _slide(spec)
    got = read_pptx(data, "x.pptx")["spec"]["slides"][0]["items"][0]
    assert [p["align"] for p in got["paras"]] == ["center", "right"]
    assert got["align"] == "right"


def test_a_box_beside_other_alternate_content_is_read_as_before():
    """only a Choice that holds maths is read instead of its Fallback"""
    src = (Path(assets.__file__).parents[1] / "notebook"
           / "pptx_read.py").read_text("utf-8")
    assert 'if ch is not None and ch.find(f".//{{{_A14}}}m") is not None:' in src
