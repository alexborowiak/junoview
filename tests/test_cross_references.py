"""\\label and \\ref across a project: the parts that need no page.

What a reference reads is worked out where the words are drawn, from the
token kept in them: `\\ref{fig:ice}` is "3", `\\autoref` "Figure 3",
`\\eqref` "(3)", `\\cref`/`\\Cref` "fig. 3"/"Figure 3", `\\nameref` the
caption's words; a list `\\cref{a,b,c}` "figs. 1 to 3"; a name that leads
nowhere "[missing fig:x]", with no backslash in it. A new label is a prefix
for its kind and the first words of what it names, unique in the project.
"Figure 3" inserts `\\ref` instead after a word that already says Figure.

These run the functions that ship, lifted out of the assembled deck.js
(helpers_js.lift_fn), in node or VS Code's Electron; they skip with
neither. The browser halves are test_cross_references_in_a_browser.py and
test_cross_references_in_a_logbook_in_a_browser.py.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "src" / "junoview" / "assets" / "js" / "deck"

_VARS = ("REF_LBL", "REF_CMDS", "REF_RE", "LABEL_RE", "REF_TYPING",
         "REF_TYPING_AT", "REF_NAME", "REF_KW", "REF_PFX", "refWordsDeep",
         "REF_ENV_RE")
_FNS = ("tokHas", "refNames", "refNamesPut", "refSlugWords", "refSlug",
        "refUnique", "refWordNeeded", "refOne", "refAnd", "refNumList",
        "refGroup", "refMissWords", "refFormat", "refMathsRanges",
        "refLook", "refSubst", "refLiftParas", "refStripToks", "refWords",
        # page references
        "refIsPage", "refPageOf", "refPageFormat", "refThing", "refPageNo",
        # heading numbers
        "refHeadNo",
        # environments and equation lines
        "refEnvRanges", "refInEnv", "refEqLines", "refStripOutside",
        "refEqTags",
        # equation numbering
        "refEqDrawn")


def _run(body: str):
    from helpers_js import js_engine, lift_fn, lift_var
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    lib = "\n".join(lift_var(src, v) for v in _VARS) + "\n" + "\n".join(
        lift_fn(src, f) for f in _FNS)
    # figSubst keeps a lone brace in a string ('{fig'), which lift_fn's
    # brace count cannot cross: cut by its indentation instead
    i = src.index("  function figSubst(txt,a,map,html){")
    lib += "\n" + src[i:src.index("\n  }\n", i) + 4]
    script =(lib + "\nvar refBusy=false,pres={name:'Intro'};\n"
              "function citeSubst(t){return t;}\n"
              "function figNumbers(){return {};}\n"
              "function figShown(){return false;}\n"
              + body)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


# a small project: this file Intro, another Methods
_INDEX = r"""
function T(kind,n,words,file,names){return {kind:kind,n:n,words:words,
  file:file||'Intro',names:names||[],lbls:names||[]};}
var ice=T('figure',3,'Sea ice extent','Intro',['fig:ice']);
var tb=T('table',2,'Stations','Intro',['tab:st']);
var eq=T('equation',2,'a=b','Intro',['eq:ab']);
var sec=T('section',0,'Methods','Intro',['sec:m']);
var sl=T('slide',4,'Results so far','Intro',['slide:r']);
var far=T('figure',3,'Melt ponds','Methods - x',['fig:far']);
var nonum=T('figure',0,'Uncaptioned','Intro',['fig:nonum']);
var f1=T('figure',1,'a','Intro',['a']),f2=T('figure',2,'b','Intro',['b']),
    f3=T('figure',3,'c','Intro',['c']),f5=T('figure',5,'e','Intro',['e']);
var I={here:'Intro',unread:[],short:{'Methods - x':'Methods'},byName:{}};
[ice,tb,eq,sec,sl,far,nonum,f1,f2,f3,f5].forEach(function(t){
  t.names.forEach(function(n){I.byName[n]=[t];});});
function refIndex(){return I;}
function S(t){return refSubst(t,null,I);}
"""


def test_the_token_forms():
    got = _run(r"""
var cases=['\\ref{fig:ice}','\\eqref{eq:ab}','\\autoref{fig:ice}',
  '\\cref{fig:ice}','\\Cref{fig:ice}','\\nameref{fig:ice}',
  '\\ref*{fig:ice}','\\cref{a, b,c}','~\\cref{a}','\\refx{fig:ice}',
  '\\ref{has space}','\\label{fig:ice}','\\ref{x/y.z+1-2_3}'];
console.log('@'+JSON.stringify(cases.map(function(c){
  var m=new RegExp(REF_RE.source).exec(c);return m?[m[1],m[2],m[3]]:null;})
  .concat([new RegExp(LABEL_RE.source).exec('a \\label{eq:x} b')[1],
    REF_TYPING.exec('see \\cref*{a,se').slice(1),
    REF_TYPING.exec('see \\label{').slice(1),
    REF_TYPING.exec('see \\citep{smi').slice(1),
    REF_TYPING.exec('see \\ref{a} more'),
    REF_TYPING_AT.exec('as in [@smi').slice(1),
    [tokHas('a \\ref{x}'),tokHas('{fig}'),tokHas('[@k]'),tokHas('\\refx'),
     tokHas('\\label{x}'),tokHas('plain \\alpha')],
    ['\\cite{k}','\\citep{k}','\\citet*{k}','\\citeauthor{k}','\\citeyear{k}',
     '\\citealp[p.~2]{k}','\\Citep{k}'].map(tokHas),
    ['see \\cref{fig:a, ','see \\cref{fig:a, Sea','see \\cref{a ,b,  c',
     'see \\ref{sea ','see \\ref{a b'].map(function(s){
      var m=REF_TYPING.exec(s);return m?m.slice(1):null;})])));
""")
    assert got[:9] == [
        ["", "ref", "fig:ice"], ["", "eqref", "eq:ab"],
        ["", "autoref", "fig:ice"], ["", "cref", "fig:ice"],
        ["", "Cref", "fig:ice"], ["", "nameref", "fig:ice"],
        ["", "ref", "fig:ice"], ["", "cref", "a, b,c"], ["~", "cref", "a"]]
    assert got[9] is None            # \refx is not \ref
    assert got[10] is None           # a label has no spaces
    assert got[11] is None           # a label is not a reference
    assert got[12] == ["", "ref", "x/y.z+1-2_3"]
    assert got[13] == "eq:x"
    assert got[14] == ["cref", "a,se"]
    assert got[15] == ["label", ""]
    assert got[16] == ["citep", "smi"]
    assert got[17] is None           # the brace is closed: nothing open
    assert got[18] == ["smi"]
    assert got[19] == [True, True, True, False, True, False]
    # every \cite* is a token, natbib's too: a box citing \citep opens as
    # its token, never as the "[1]" it draws (that was stored for good)
    assert got[20] == [True, True, True, True, True, True, False]
    # a space after a comma keeps the list open (\cref{a, b} is how it is
    # usually written); a space after a name ends the token
    assert got[21] == [["cref", "fig:a, "], ["cref", "fig:a, Sea"],
                       ["cref", "a ,b,  c"], None, None]


def test_every_command_on_every_kind():
    got = _run(_INDEX + r"""
var cmds=['ref','eqref','autoref','cref','Cref','nameref'];
var ts=[ice,tb,eq,sec,sl];
console.log('@'+JSON.stringify(cmds.map(function(c){
  return ts.map(function(t){return refFormat(c,[{name:'x',t:t}],'Intro',{});});})));
""")
    assert got == [
        ["3", "2", "2", "‘Methods’", "4"],
        ["(3)", "(2)", "(2)", "‘Methods’", "(4)"],
        ["Figure 3", "Table 2", "Equation (2)", "Section ‘Methods’",
         "Slide 4"],
        ["fig. 3", "table 2", "eq. (2)", "section ‘Methods’", "slide 4"],
        ["Figure 3", "Table 2", "Equation (2)", "Section ‘Methods’",
         "Slide 4"],
        ["Sea ice extent", "Stations", "(2)", "Methods", "Results so far"],
    ]


def test_a_page_reference():
    r"""\pageref reads the page a target is on (its slide in a presentation),
    \cpageref and \Cpageref with the word; anything labelled has a page,
    numbered or not."""
    got = _run(_INDEX + r"""
ice.pg=4;tb.pg=4;eq.pg=6;sl.pg=4;far.pg=2;nonum.pg=7;f1.pg=1;f2.pg=2;f3.pg=3;
console.log('@'+JSON.stringify([S('\\pageref{fig:ice}'),S('\\cpageref{fig:ice}'),
  S('\\Cpageref{fig:ice}'),S('\\cpageref{a,b,c}'),S('\\pageref{fig:far}'),
  S('\\pageref{fig:nonum}'),S('\\pageref{fig:none}'),
  S('\\cpageref{fig:ice,eq:ab}'),S('\\cpageref{fig:ice,tab:st}'),
  tokHas('see \\pageref{x}'),tokHas('\\Cpageref{x}')]));
""")
    assert got == ["4", "page 4", "Page 4", "pages 1 to 3", "2 in Methods",
                   "7", "[missing fig:none]", "pages 4 and 6", "page 4",
                   True, True]


def test_numbered_headings_are_referred_to_by_number():
    r"""A logbook that numbers its headings counts them 1, 1.1, 1.1.1, and
    \ref to one reads its number; \nameref still reads its words."""
    got = _run(_INDEX + r"""
var c=[0,0,0];
var nos=['h1','h2','h2','h3','h1','h3','title'].map(function(st){
  return refHeadNo(c,st);});
sec.sn='2.1';
var s2=T('section',0,'Results','Intro',['sec:r']);s2.sn='3';
I.byName['sec:r']=[s2];
console.log('@'+JSON.stringify([nos,S('\\ref{sec:m}'),S('\\autoref{sec:m}'),
  S('\\cref{sec:m}'),S('\\Cref{sec:m}'),S('\\nameref{sec:m}'),
  S('\\cref{sec:m,sec:r}'),S('\\eqref{sec:m}')]));
""")
    assert got == [["1", "1.1", "1.2", "1.2.1", "2", "2.0.1", ""], "2.1",
                   "Section 2.1", "section 2.1", "Section 2.1", "Methods",
                   "sections 2.1 and 3", "(2.1)"]


def test_a_multi_line_equation_numbers_each_line():
    r"""Each labelled line of an align (or gather, multline...) is a target of
    its own. The labels stay on their lines in the words (only one outside
    such an environment is lifted), and what MathJax is handed has each
    line's label as its number, \tag{n}, since an aligned made an align,
    which takes one."""
    got = _run(_INDEX + r"""
var src='$$\\begin{align} a&=b \\label{eq:one} \\\\ c&=d \\nonumber \\\\ '
  +'e&=f\\label{eq:two}\\end{align}$$';
var one=T('equation',3,'a&=b','Intro',['eq:one']),
    two=T('equation',4,'e&=f','Intro',['eq:two']);
I.byName['eq:one']=[one];I.byName['eq:two']=[two];
var al='$$\\begin{aligned} x&=1\\label{eq:one}\\end{aligned}$$';
var ps=[{h:src},{h:'$$y=2\\label{eq:ab}$$'}];
var n=refLiftParas(ps);
console.log('@'+JSON.stringify([refEqLines(src),
  refStripOutside('a \\label{x} '+src)===('a  '+src),
  refEqTags(src,I),refEqTags(al,I),S('see \\eqref{eq:two}'),
  n,ps[0].lbl||'',ps[1].lbl||'',ps[0].h===src,
  refEqLines('$$a=b\\label{x}$$'),S(src).indexOf('\\label{eq:two}')>=0]));
""")
    assert got[0] == [{"name": "eq:one", "words": "a&=b"},
                      {"name": "eq:two", "words": "e&=f"}]
    assert got[1] is True
    assert got[2] == (r"$$\begin{align} a&=b \tag{3} \\ c&=d \nonumber \\ "
                      r"e&=f\tag{4}\end{align}$$")
    assert got[3] == r"$$\begin{align} x&=1\tag{3}\end{align}$$"
    assert got[4] == "see (4)"
    # lifted: the single equation's label, not the lines'
    assert got[5:9] == [1, "", "eq:ab", True]
    assert got[9] == []           # one equation, no lines: the box's own
    assert got[10] is True        # drawn words keep the lines' labels


def test_lists_other_files_and_misses():
    got = _run(_INDEX + r"""
console.log('@'+JSON.stringify([
  S('\\cref{a,b}'), S('\\cref{a,b,c}'), S('\\Cref{c,a,b,e}'),
  S('\\cref{a,eq:ab}'), S('\\cref{a,eq:ab,slide:r}'),
  S('\\autoref{fig:far}'), S('\\ref{fig:far}'),
  S('Figs.~\\cref{a,b}'), S('see \\ref{fig:gone}.'),
  S('\\ref{fig:nonum}'), S('x \\label{fig:ice} y'),
  S('$$a=b \\eqref{eq:ab}$$'), S('$x$ and \\eqref{eq:ab} $y$'),
  S('\\ref{a,b}')]));
""")
    assert got[0] == "figs. 1 and 2"
    assert got[1] == "figs. 1 to 3"
    assert got[2] == "Figures 1 to 3 and 5"
    assert got[3] == "fig. 1 and eq. (2)"
    assert got[4] == "fig. 1, eq. (2) and slide 4"
    assert got[5] == "Figure 3 in Methods"
    assert got[6] == "3 in Methods"
    assert got[7] == "Figs.\u00a0figs. 1 and 2"
    assert got[8] == "see [missing fig:gone]."
    assert got[9] == "[fig:nonum has no numbered caption]"
    assert got[10] == "x  y"                       # a label never shows
    assert got[11] == "$$a=b \\text{(2)}$$"       # words in maths
    assert got[12] == "$x$ and (2) $y$"
    assert got[13] == "1 and 2"
    assert all("\\" not in g for g in got if "\\text" not in g)


def test_a_file_that_could_not_be_read():
    got = _run(_INDEX + r"""
I.unread=['Methods - x'];
console.log('@'+JSON.stringify([S('\\ref{fig:gone}'),S('\\ref{fig:ice}')]));
""")
    assert got == ["[fig:gone: Methods could not be read]", "3"]


def test_words_into_markup_go_escaped():
    """A \\nameref reads a caption's words, which are plain words by then
    (its stored "&lt;img ...&gt;" is "<img ...>"): put into a box's HTML
    as they were, they were tags, and an `onerror` in a shared file ran
    once the box was edited. Into markup they go escaped; into plain words
    (a title, a cell, an atom's tooltip) as they are."""
    got = _run(_INDEX + r"""
var bad=T('figure',4,'A <img src=x onerror="pwn()"> & B','Intro',['fig:bad']);
I.byName['fig:bad']=[bad];
console.log('@'+JSON.stringify([
  refSubst('<p>see \\nameref{fig:bad}</p>',null,I,true),
  refSubst('see \\nameref{fig:bad}',null,I),
  refSubst('$$x \\nameref{fig:bad}$$',null,I,true),
  refSubst('<p>see \\autoref{fig:ice} &amp; more</p>',null,I,true)]));
""")
    assert got[0] == ('<p>see A &lt;img src=x onerror=&quot;pwn()&quot;&gt; '
                      '&amp; B</p>')
    assert "<img" not in got[0]
    assert got[1] == 'see A <img src=x onerror="pwn()"> & B'
    assert "<img" not in got[2] and got[2].startswith("$$x \\text{")
    assert got[3] == "<p>see Figure 3 &amp; more</p>"


def test_words_with_references_in_them_read_as_drawn():
    """A slide's title "About \\autoref{fig:ice}" is what a \\nameref to
    the slide reads, and what the typing list and Insert reference show:
    "About Figure 3", never a backslash. One level deep: two titles that
    name each other end."""
    got = _run(_INDEX + r"""
var t1=T('slide',5,'About \\autoref{fig:ice}','Intro',['slide:a']);
var t2=T('slide',6,'Words \\citep{smith2020} and [@jones]','Intro',['slide:b']);
var t3=T('slide',7,'See \\nameref{slide:d}','Intro',['slide:c']);
var t4=T('slide',8,'Back to \\nameref{slide:c}','Intro',['slide:d']);
var t5=T('section',0,'Results for \\ref{fig:sea-ice}','Intro',['sec:r']);
[t1,t2,t3,t4,t5].forEach(function(t){I.byName[t.names[0]]=[t];});
console.log('@'+JSON.stringify([S('\\nameref{slide:a}'),S('\\nameref{slide:b}'),
  S('\\nameref{slide:c}'),refWords(t1),refWords(t5),S('\\autoref{sec:r}'),
  refStripToks('a \\citep[p.~2]{k} b \\ref{x} c [@y] d')]));
""")
    assert got[0] == "About Figure 3"
    assert got[1] == "Words and"            # citeSubst is a stub here
    assert got[2] == "See Back to"          # the second level is taken out
    assert got[3] == "About Figure 3"
    assert got[4] == "Results for [missing fig:sea-ice]"
    assert got[5] == "Section ‘Results for [missing fig:sea-ice]’"
    assert got[6] == "a b c d"
    assert all("\\" not in g for g in got)


def test_fig_subst_never_meets_the_old_regex():
    """\\ref{fig:ice} goes before the {fig} pass, so it can never read
    '[missing figure]', and an old {fig:id} still renders."""
    got = _run(_INDEX + r"""
refSubst=(function(f){return function(t,a){return f(t,a,I);};})(refSubst);
console.log('@'+JSON.stringify([figSubst('see \\ref{fig:ice}',null,{}),
  figSubst('see \\ref{fig:gone}',null,{}),
  figSubst('old {fig:f1abc}',null,{f1abc:{n:7}}),
  figSubst('Figure {fig}. Ice',{capOf:'f1abc'},{f1abc:{n:7}})]));
""")
    assert got[0] == "see 3"
    assert got[1] == "see [missing fig:gone]" and "figure]" not in got[1]
    assert got[2] == "old 7" and got[3] == "Figure 7. Ice"


def test_new_labels_and_the_word_rule():
    got = _run(r"""
console.log('@'+JSON.stringify([
  refSlug('fig:',['Figure {fig}. Sea-ice extent anomaly in 2023']),
  refSlug('eq:',['$$ E = mc^2 \\label{x} $$']),
  refSlug('sec:',['','Methods file']),
  refSlug('slide:',['']),
  refSlug('fig:',['Über große Flüsse und Seen']),
  refSlug('fig:',['A very long caption with many words that goes on']).length<=32,
  refSlug('tab:',['Stations [@smith2020] and \\ref{fig:x} depths']),
  refUnique('fig:ice',{'fig:ice':1}),
  refUnique('fig:ice',{'fig:ice':1,'fig:ice-2':1}),
  refUnique('fig:new',{'fig:ice':1}),
  refUnique('fig:abcdefghijklmnopqrstuvwxyz0',{'fig:abcdefghijklmnopqrstuvwxyz0':1}),
  refNames('fig:a  fig:b fig:a bad{name x'),
  refNamesPut('fig:a fig:b','fig:c'),
  refNamesPut('fig:a fig:b','fig:b'),
  refNamesPut('1 2 3 4 5 6 7 8','9'),
  ['see ','Figure ','Fig. ','figs.~','Table~','Equation ','Slides ',
   'in Section ','\\autoref{a}, ','\\ref{a} and ','apples, ','Configure ']
    .map(refWordNeeded)]));
""")
    assert got[0] == "fig:sea-ice-extent-anomaly"
    assert got[1] == "eq:e-mc-2"
    assert got[2] == "sec:methods-file"
    assert got[3] == "slide:untitled"
    assert got[4] == "fig:uber-groe-flusse-und"
    assert got[5] is True
    assert got[6] == "tab:stations-and-depths"
    assert got[7] == "fig:ice-2" and got[8] == "fig:ice-3"
    assert got[9] == "fig:new"
    assert len(got[10]) <= 32 and got[10].endswith("-2")
    assert got[11] == ["fig:a", "fig:b", "x"]
    assert got[12] == "fig:c fig:a fig:b"
    assert got[13] == "fig:b fig:a"
    assert got[14] == "9 1 2 3 4 5 6 7"
    assert got[15] == [True, False, False, False, False, False, False,
                       False, False, False, True, True]


def test_maths_ranges_and_lifted_labels():
    got = _run(r"""
var ps=[{h:'Intro',st:'h2'},{h:'text \\label{sec:intro} more',st:''},
  {h:'$$a=b\\label{eq:ab}$$',st:''},{h:'Plain \\label{x:y}',st:'',lbl:''}];
var orphan=[{h:'no heading \\label{q}',st:''}];
var n=refLiftParas(ps),m=refLiftParas(orphan);
console.log('@'+JSON.stringify([refMathsRanges('a $x$ b $$y$$ \\(z\\) \\[w\\] \\$5'),
  n,ps.map(function(p){return [p.h,p.lbl||''];}),m,orphan[0].h]));
""")
    assert got[0] == [[2, 5], [8, 13], [14, 19], [20, 25]]
    assert got[1] == 3
    assert got[2] == [["Intro", "x:y sec:intro"],
                      ["text  more", ""],
                      ["$$a=b$$", "eq:ab"],
                      ["Plain ", ""]]
    assert got[3] == 0 and got[4] == "no heading \\label{q}"


def test_the_part_and_its_seams():
    parts = list(assets.DECK_PARTS)
    assert parts.index("41-refs") == parts.index(
        "40-captions-and-components") + 1
    boot = (DECK / "99-boot.js").read_text("utf-8")
    assert boot.index("lbCiteBoot();") < boot.index("refBoot();")
    refs = (DECK / "41-refs.js").read_text("utf-8")
    # load-time code: declarations only; the boot runs from 99-boot
    assert not re.search(r"^\s*refBoot\(\);", refs, re.M)
    src = assets.deck_js()
    # both token checks of the editor are the one test
    assert src.count("var hasTok=tokHas(srcTok);") == 1
    assert "if(tokHas(tokNow))" in src
    # the old {fig} pass comes after the references
    fs = src.split("function figSubst(txt,a,map,html){")[1].split("\n  }")[0]
    assert fs.index("refSubst") < fs.index("indexOf('{fig')")
    # figNumbers is the open deck's numbers, minted as before
    assert "function figNumbers(){return figNumbersOf(pres,true);}" in src
    # B0: a logbook picture that flows to another page takes its caption
    # (same step, same page, the higher index spliced first)
    place = src.split("  function lbObjPlace(d2){")[1].split("\n  }\n")[0]
    assert "var ci=capOfFig(got.s,a),capA=ci>=0?got.s.annots[ci]:null;" in place
    assert "take.sort(function(p1,p2){return p2-p1;});" in place
    # a copy never takes the references; Duplicate slide strips them (the
    # copy of a numbered equation says that it is one)
    ind = src.split("  function independentCopies(srcs,s,sourceMeta){")[1]
    assert ind.index("refStripEq(cp,held);") \
        < ind.index("if(cp.lbl&&held(cp.lbl)) delete cp.lbl;")
    assert "return !(typeof refHeld==='function'&&!refHeld(l));" in ind[:900]
    # ...by the same rule: a slide cut and pasted back keeps its labels
    # (nothing holds them any more), a copy of one still there drops them
    # -- through the one strip (refStripLabels, test_a_copy_takes_no_label)
    dup = src.split("  function slideCopyAt(source,i){")[1].split("\n  }\n")[0]
    assert "refStripLabels(cp,true);" in dup
    assert "function strip(" not in dup
    # Duplicate this presentation and the project page's Copy to... strip
    # every label: the original is certainly still there (S1, D3)
    sec = src.split("  function dupSection(id){")[1].split("\n  }\n")[0]
    assert "refStripLabels(cp);" in sec
    assert sec.index("refStripLabels(cp);") < sec.index("copies.push(cp);")
    mv = src.split("  function folderMoveSlides(from,sids,to,before,copy){")[1] \
        .split("\n  }\n")[0]
    assert "if(copy) refStripLabels(c);" in mv
    assert mv.index("if(copy) refStripLabels(c);") < mv.index("function into(d){")
    # a clone starts with no label, and keeping in step never carries one
    assert "'lid','lnk','lbl'];" in src.split("var CMP_NOT_COPIED=")[1][:300]
    assert "'mid','lid','lnk','lbl'];" in src.split("var CMP_OWN=")[1][:300]


def test_a_slide_label_survives_python():
    from junoview.notebook.deck_schema import ANNOT_COMMON, SLIDE_KEYS
    from junoview.notebook.presentations import as_presentations
    assert "lbl" in SLIDE_KEYS and "lbl" in ANNOT_COMMON
    deck = {"name": "d", "slides": [
        {"layout": "blank", "panes": [], "lbl": "slide:intro",
         "annots": [{"k": "image", "x": 1, "y": 1, "lbl": "fig:ice",
                     "cap": "f1abc"}]}]}
    out = as_presentations([deck])[0]
    assert out["slides"][0]["lbl"] == "slide:intro"
    assert out["slides"][0]["annots"][0]["lbl"] == "fig:ice"


# ---- more cross-reference cases ------------------------------
def _run_fns(fns: tuple, body: str):
    """`body` run after the shipped functions `fns`, lifted out of the
    assembled deck.js; its last "@" line is the answer"""
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    script = "\n".join(lift_fn(src, f) for f in fns) + "\n" + body
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def test_a_copy_takes_no_label():
    """The one strip every copy of a slide goes through. With onlyHeld
    (Duplicate slide, Cut and Paste) a name nothing holds any more stays, so
    a slide cut and pasted keeps its labels. Without it (Duplicate this
    presentation, Copy to... on the project page) every label goes, the
    slide's and every object's, one in a group too, and nothing else is
    touched"""
    got = _run_fns(("refStripLabels", "refStripEq", "refIsEq"), r"""
var HELD={'fig:ice':1,'slide:a':1,'eq:ab':1};
function refHeld(l){return !!HELD[String(l).split(' ')[0]];}
function mk(){return {lbl:'slide:a',label:'v2',annots:[
  {k:'image',lbl:'fig:ice',cap:'f1'},{k:'text',maths:1,lbl:'eq:ab'},
  {k:'image',lbl:'fig:cut',cap:'f2'},
  {k:'group',kids:[{k:'image',lbl:'fig:ice in-group'},{k:'text',text:'x'}]}]};}
function lbls(s){var out=[s.lbl||''];(function w(v){
  if(!v||typeof v!=='object') return;
  if(Array.isArray(v)){v.forEach(w);return;}
  if(v.k) out.push(v.lbl||'');
  Object.keys(v).forEach(function(k){if(v[k]&&typeof v[k]==='object') w(v[k]);});
})(s.annots);return out;}
var a=refStripLabels(mk(),true),b=refStripLabels(mk());
console.log('@'+JSON.stringify([lbls(a),lbls(b),b.label,b.annots[0].cap,
  refStripLabels(null)===null]));
""")
    # held: the slide's, the figure's, the equation's and the grouped
    # figure's go; fig:cut, which nothing holds, stays
    assert got[0] == ["", "", "", "fig:cut", "", "", ""]
    # every label goes; a version's name and a caption's id stay
    assert got[1] == ["", "", "", "", "", "", ""]
    assert got[2] == "v2" and got[3] == "f1" and got[4] is True


def test_a_copied_slides_figures_are_named_again():
    """A figure's name another slide holds is minted again in a copy, with
    its caption's tie; one nothing else holds (a slide cut and pasted)
    stays"""
    one, two, alone = _run_fns(("capsOfCopy", "figId"), r"""
function sl(a,b){return {annots:[{k:'image',cap:a},{k:'text',capOf:a},
  {k:'chart',cap:b},{k:'text',capOf:b},{k:'text'}]};}
function names(s){return s.annots.map(function(a){return a.cap||a.capOf||'';});}
var one=sl('f1','f2'),two=sl('f1','f9'),alone=sl('f7','f8');
capsOfCopy(two,[one,two]);capsOfCopy(alone,[one,two]);
console.log('@'+JSON.stringify([one,two,alone].map(names)));
""")
    assert one == ["f1", "f1", "f2", "f2", ""]
    assert two[0] == two[1] != "f1" and two[2:] == ["f9", "f9", ""]
    assert alone == ["f7", "f7", "f8", "f8", ""]


def test_a_version_of_a_slide_has_the_slides_figure_numbers():
    """Versions are numbered from where their slide began, and the next
    slide from where the slide itself ended; a figure a version shares
    with the slide keeps the slide's entry"""
    got = _run_fns(("figNumbersOf", "slideIsAltOf", "altRunOf"), r"""
function figNumbered(s){var o={};s.annots.forEach(function(a){o[a.cap]=1;});
  return o;}
function orderedIdx(s){return s.annots.map(function(a,i){return i;});}
function capTarget(a){return true;}
function capKind(a){return a.k==='table'?'table':'figure';}
function pic(c){return {k:'image',cap:c};}
var d={slides:[{annots:[pic('a')]},
  {alt:'g',annots:[pic('b'),{k:'table',cap:'t'}]},
  {alt:'g',annots:[pic('b'),pic('b2'),pic('b3')]},
  {alt:'g',annots:[pic('b4')]},{annots:[pic('c'),{k:'table',cap:'u'}]}]};
var m=figNumbersOf(d);
console.log('@'+JSON.stringify(Object.keys(m).map(function(k){
  return [k,m[k].n,m[k].si];})));
""")
    assert sorted(got) == [
        ["a", 1, 0], ["b", 2, 1], ["b2", 3, 2], ["b3", 4, 2], ["b4", 2, 3],
        ["c", 3, 4], ["t", 1, 1], ["u", 2, 4]]


def test_a_label_minted_in_a_closed_file_is_read_again():
    """S2/R1: in the desktop app a closed member with no draft is changed
    in place (closedDeckEdit), so the object its walk is memoised on stays
    the same object. A label minted there by Insert reference (refMint ->
    refLabelPut -> refLabelClosed) was missing from the next index, and
    the reference just put in read "[missing fig:...]" for the rest of the
    session. refLabelClosed forgets the member's walk. (The browser suites
    run the web build, where closedDeckEdit writes a draft -- a new string
    -- so they cannot reach this path: it is run here, the shipped
    refIndex and refLabelClosed over stand-ins for what they read.)"""
    got = _run_fns(("refIndex", "refForget", "refLabelClosed"), r"""
var deckGen=0,refBusy=false,pres={name:'Intro',slides:[]};
function stpBareFor(fn){return fn();}
var refOpenMemo=null,refMemMemo={},refIdxMemo=null;
var MEM={here:'Intro',names:['Intro','Methods'],ro:{},short:{},bn:'P',
  roHere:false};
function refMembers(){return MEM;}
function refUnplaced(){return [];}
function isLogbook(){return false;}
var methods={name:'Methods',slides:[{annots:[{k:'image',cap:'f1'}]}]};
var drafts={};
function draftGet(n){return drafts[n]||null;}
function savedRawByName(n){return n==='Methods'?methods:null;}
function refWalk(d,o){
  var out={byName:{},list:[]};
  (d.slides||[]).forEach(function(s){(s.annots||[]).forEach(function(a){
    if(!a.lbl) return;
    var t={kind:'figure',n:1,names:[a.lbl],lbls:[a.lbl],file:o.file};
    out.list.push(t);out.byName[a.lbl]=[t];});});
  return out;
}
/* the app's closedDeckEdit for a deck in projectPres with no draft:
   the saved object changed in place, no draft written */
function closedDeckEdit(name,fn){var s=savedRawByName(name);return !!(s&&fn(s));}
function refLabelSet(d,loc,kind,name){d.slides[0].annots[0].lbl=name;return true;}
var owed=[];
function folderOweDeck(n){owed.push(n);}
var before=refIndex();
var hit=refLabelClosed('Methods',{loc:{},kind:'figure'},'fig:ice');
deckGen++;          /* the token put in: markDirty */
var after=refIndex();
console.log('@'+JSON.stringify([hit,!!before.byName['fig:ice'],
  !!after.byName['fig:ice'],after.byName['fig:ice']
    ?after.byName['fig:ice'][0].file:'',owed]));
""")
    assert got[0] is True and got[1] is False
    assert got[2] is True, "the minted label is missing from the index"
    assert got[3] == "Methods" and got[4] == ["Methods"]


FOLDER_MOVE_STAND_INS = r"""
var deckGen=0,refBusy=false,pres={name:'Intro',slides:[]},cur=0;
function stpBareFor(fn){return fn();}
var refOpenMemo=null,refMemMemo={},refIdxMemo=null,folderMoved=[];
var MEM={here:'Intro',names:['Intro','Methods','Results'],ro:{},short:{},
  bn:'P',roHere:false};
function refMembers(){return MEM;}
function refUnplaced(){return [];}
function isLogbook(){return false;}
/* both closed, saved, with no draft: the desktop app's projectPres */
var SAVED={
  Methods:{name:'Methods',slides:[{sid:'m1',annots:[{k:'image',lbl:'fig:melt'}]},
    {sid:'m2',annots:[{k:'image',lbl:'fig:ridges'}]}]},
  Results:{name:'Results',slides:[{sid:'r1',annots:[]}]}};
function draftGet(n){return null;}
function savedRawByName(n){return SAVED[n]||null;}
function refWalk(d,o){
  var out={byName:{},list:[],file:o.file,n:(d.slides||[]).length};
  (d.slides||[]).forEach(function(s,si){(s.annots||[]).forEach(function(a){
    if(!a.lbl) return;
    var t={kind:'figure',si:si,names:[a.lbl],lbls:[a.lbl],file:o.file};
    out.list.push(t);out.byName[a.lbl]=[t];});});
  return out;
}
/* the app's closedDeckEdit for a member in projectPres with no draft */
function closedDeckEdit(name,fn){var s=savedRawByName(name);return !!(s&&fn(s));}
function folderDeck(n){return n===pres.name?pres:(SAVED[n]||null);}
function isBinderPres(){return false;}
function presKind(){return '';}
function folderSidsOf(d){return d.slides.map(function(s){return s.sid||'';});}
function folderSids(n){return folderSidsOf(folderDeck(n));}
function folderUndoPush(){}
function deep(v){return JSON.parse(JSON.stringify(v));}
function folderCarry(){}
function emptySlide(){return {annots:[]};}
function normSections(){}
function markDirty(){deckGen++;}
function refresh(){}
var owed=[];
function folderOweDeck(n){owed.push(n);}
function at(I,n){return (I.byName[n]||[]).map(function(t){return t.file+':'+t.si;});}
function counts(I){var o={};I.walks.forEach(function(w){o[w.file]=w.n;});return o;}
"""


def test_a_move_between_closed_files_is_read_again():
    """S2/R1: Move to and Copy to on the project page change a closed
    member in place in the desktop app (closedDeckEdit, no draft), so the
    object the references' index memoised its walk on stays the same
    object: a figure moved from Methods to Results was still found in
    Methods, at its old place, until the page was reloaded. Every closed
    file folderMoveSlides changes is walked again (refForget): a move
    between files, a move within one, and a copy. Run here, the shipped
    folderMoveSlides and refIndex over stand-ins, as the browser suites
    run the web build, where closedDeckEdit writes a draft string."""
    got = _run_fns(
        ("refIndex", "refForget", "refStripLabels", "refStripEq", "refIsEq",
         "folderMint", "capsOfCopy", "figId", "linksEach", "linksHere",
         "linksLost", "folderMoveSlides"),
        FOLDER_MOVE_STAND_INS + r"""
var I0=refIndex(),r=[at(I0,'fig:ridges')];
folderMoveSlides('Methods',['m2'],'Results',null,false);
var I1=refIndex();r.push(at(I1,'fig:ridges'),counts(I1));
folderMoveSlides('Results',['m2'],'Results','r1',false);
var I2=refIndex();r.push(at(I2,'fig:ridges'));
folderMoveSlides('Methods',['m1'],'Results',null,true);
var I3=refIndex();r.push(at(I3,'fig:melt'),counts(I3),owed);
console.log('@'+JSON.stringify(r));
""")
    assert got[0] == ["Methods:1"]
    # moved: found in Results, at its new place, and no longer in Methods
    assert got[1] == ["Results:1"], "the moved figure is still read in Methods"
    assert got[2] == {"Intro": 0, "Methods": 1, "Results": 2}
    # within Results, before r1
    assert got[3] == ["Results:0"]
    # copied: Results has one slide more; the copy takes no label
    assert got[4] == ["Methods:0"]
    assert got[5] == {"Intro": 0, "Methods": 1, "Results": 3}
    assert got[6] == ["Results", "Methods", "Results", "Results"]


def test_insert_reference_names_the_thing():
    """U4: the words of Insert reference and its toasts name the figure,
    the label and the file, never "it", "its", "the one" or "the old one";
    a read-only file is called by the name the dialog lists it by"""
    refs = (DECK / "41-refs.js").read_text("utf-8")
    for old in ("Give it another label", "the old one still find it",
                "References to its old label", "' things — the one in '",
                "— it follows what it points at", "drag it where it belongs",
                "what is in it '", "the number and what it is",
                "its caption, heading or slide title", "Give it a number"):
        assert old not in refs, old
    assert "' labels '+ts.length+' things; '+refThing(ts[0])+' in '" in refs
    assert "rn.title='Give '+refThing(t)+(t.lbls.length?' another label':' a label'" \
        in refs
    assert "toast(said+'in a new text box',5000);" \
        in refs
    mint = refs.split("  function refMint(t,I){")[1].split("\n  }\n")[0]
    assert "var fnm=(mem0.short&&mem0.short[t.file])||t.file;" in mint
    got = _run_fns(("refThing", "refOne", "refEqDrawn"), r"""
var REF_KW={figure:['fig.','figs.','Figure','Figures'],
  equation:['eq.','eqs.','Equation','Equations'],
  section:['section','sections','Section','Sections']};
function refWords(t){return t.words;}
var I={here:'Intro',short:{'Climate - Methods':'Methods'}};
console.log('@'+JSON.stringify([
  refThing({kind:'figure',n:3,file:'Intro'},I),
  refThing({kind:'figure',n:3,file:'Climate - Methods'},I),
  refThing({kind:'equation',n:0,file:'Intro'},I),
  refThing({kind:'section',n:0,words:'Methods',file:'Intro'},I),
  refThing({kind:'figure',n:2,file:'Climate - Methods'})]));
""")
    assert got == ["Figure 3", "Figure 3 in Methods", "the equation",
                   "Section ‘Methods’", "Figure 2"]


def test_another_window_s_draft_never_redraws_under_an_editor():
    """R2: a draft another window writes redraws this slide's boxes only
    when one holds a reference, and never while any editor is open -- a
    title, a Markdown box and a table cell are plaintext-only, which
    activeTextEditable does not count (the browser half is
    test_cross_references_in_a_browser.py)"""
    src = assets.deck_js()
    oc = src.split("  function refOtherChanged(name){")[1].split("\n  }\n")[0]
    assert "if(lb||liveEditors().length) return;" in oc
    assert "activeTextEditable()" not in oc
    assert "tokHas(" not in oc
    assert "re.test(String(a.text||a.html||''))" in oc


def test_a_pasted_paragraph_keeps_the_label_the_paste_kept():
    """D1: a labelled equation (or heading) cut and pasted in a logbook
    wears its label where it lands -- paraPaste puts each surviving
    label on the paragraph once its words are in, and a copy of the
    caret's paragraph does not take the caret's (the browser half is
    test_cross_references_in_a_logbook_in_a_browser.py)"""
    src = assets.deck_js()
    pp = src.split("  function paraPaste(el,ps){")[1].split("\n  }\n")[0]
    put = "e.setAttribute('data-lbl',q.lbl);"
    assert put in pp and "&&paraLblOk(q,e)){" in pp
    assert pp.index("e.appendChild(tp.content);") < pp.index(put)
    assert "e.removeAttribute('data-lbl');e.removeAttribute('data-eqn');}" in pp
    # the equation's own words picked inside its paragraph carry the
    # label too (the copy stops at the paragraph); pasteParas drops it
    # again while the label is held, so only a cut moves it
    cp = src.split("    function copyParas(e,cut){")[1].split("\n    }\n")[0]
    assert "if(ps.length===1&&!(ps[0].lbl&&ps[0].eqn)){" in cp
    assert "lp===paraAt(el,r.endContainer,r.endOffset)" in cp
    assert cp.index("ps[0].lbl=lv;") < cp.index("parasDraw(host,ps);")
    pa = src.split("    function pasteParas(cd,plainOnly,e){")[1].split("\n    }\n")[0]
    held = pa.split("if(p.lbl&&!(typeof refHeld==='function'&&!refHeld(p.lbl))){")[1]
    assert held.split("}")[0].strip().endswith("delete p.lbl;")


def test_a_version_with_no_words_is_listed_by_its_name():
    """Cross-reference lists every version of a slide: one with no words is
    told from its main slide by its name, and its own words come first."""
    from helpers_js import lift_fn
    got = _run(
        "function refPlain(t){return String(t||'');}\n"
        + lift_fn(assets.deck_js(), "refSlideWords")
        + "\nconsole.log('@'+JSON.stringify(["
          "refSlideWords({label:'Version 2',annots:[]}),"
          "refSlideWords({label:'Version 2',annots:[{k:'text',text:'Ice'}]}),"
          "refSlideWords({annots:[]})]));")
    assert got == ["Version 2", "Ice", ""]
