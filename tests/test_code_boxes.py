"""A code box on a slide.

An object of kind ``code`` keeps its source and nothing else of its look:
the colours are drawn from the source on every render, in its language and
theme. The first half of 53b-code-box.js is pure (the languages, the
themes, the tokenizer and what Enter, Tab, Backspace and a bracket do) and
is run here as it ships, in a JS engine (helpers_js). The rest is pinned as
text.
"""

from __future__ import annotations

import io
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

from helpers_js import build_pptx, js_engine
from junoview import assets
from junoview.notebook.deck_schema import ANNOT_KINDS, validate_deck

PART = "js/deck/53b-code-box.js"
NO_JS = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _pure() -> str:
    """The pure half of the part: from the languages to the box."""
    src = assets.load(PART)
    a = src.index("  /* ---- The languages")
    b = src.index("  /* ---- The box on the slide")
    return src[a:b]


def _run(probe: str):
    """Run ``probe`` after the pure half; it console.logs one JSON line."""
    cmd, env = js_engine()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(_pure() + "\n" + probe, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    line = [ln for ln in r.stdout.splitlines() if ln[:1] in "[{"][-1]
    return json.loads(line)


def _toks(src: str, lang: str) -> list[list[str]]:
    return _run("console.log(JSON.stringify(cbToks("
                + json.dumps(src) + "," + json.dumps(lang) + ")));")


def _cls(src: str, lang: str) -> dict[str, str]:
    """{token text: class} for the classed tokens (the last one wins)."""
    return {t: c for c, t in _toks(src, lang) if c}


def test_the_kind_is_one_fragment_and_a_documented_kind(out):
    assert "53b-code-box" in assets.DECK_PARTS
    assert assets.DECK_PARTS.index("53b-code-box") \
        == assets.DECK_PARTS.index("53-web-page") + 1
    # the Code tile is a tool, armed by the shared `.et` wiring; what boots
    # is the Code tab's controls
    assert "    codeBoot();" in out and "placeCodeBox" not in out
    part = assets.load(PART)
    assert "Part of the deck editor's single IIFE" in part[:300]
    assert "})();" not in part
    assert "code" in ANNOT_KINDS
    deck = {"name": "t", "slides": [{"annots": [
        {"k": "code", "x": 25, "y": 18, "w": 50, "text": "x = 1",
         "lang": "python", "cth": "monokai", "size": 1.8}]}]}
    assert validate_deck(deck) == []
    doc = (Path(__file__).resolve().parent.parent
           / "DECK-FORMAT.md").read_text(encoding="utf-8")
    assert "| `code` | `x`, `y` |" in doc


def test_the_doors_on_the_ribbon_on_the_box_and_on_the_keyboard(out):
    html = assets.deck_html()
    i = html.index(">Write</span>")
    write = html[html.rindex('<span class="rbn-grp', 0, i):i]
    # a tile beside Equation and Markdown, with words and an icon; a tool
    # like Table, armed and then placed by a click or a drag on the slide
    # (startDraw)
    assert ('class="fx-tile big-tile rbn-tall et" id="dc-code" '
            'data-tool="code"') in write
    assert "table:1,flip:1,guide:1,code:1,html:1,runcode:1};" in out
    assert "      :(kind==='code')" in out
    assert '<i data-ic="code"></i><span>Code text</span></button>' in write
    assert "Add code to show, not to run" in write
    # every ribbon layout places it (test_ribbon_layouts checks the sets)
    lay = assets.load("js/deck/07-ribbon-layouts.js")
    assert lay.count("'dc-md','dc-code'") == 8
    # the box: double-click, Enter / F2, and the tab on its top edge
    assert "codeEditOpen(layer,i,cbOffsetAt(code,e.clientX,e.clientY));" in out
    assert "      if(a&&a.k==='code') return codeEditOpen(layer,selAnnot);" \
        in out
    assert "      if(mode==='edit') d.appendChild(cbChrome(a));" in out
    # never in the show, not even with Edit in Present
    assert out.count("d.appendChild(cbChrome(a))") == 1
    assert ".an-code.an-code-live .an-code-tab" not in assets.load(
        "css/deck.css")
    # the label names the language and carries Run; the language menu, the
    # colours, the size and the box are the Code tab's
    assert "nm.className='an-code-lang';nm.textContent=cbLangName(a.lang);" \
        in out
    # (the theme is cb-deftheme, the box's colours the colour menu)
    for cid in ("cb-lang", "cb-deftheme", "cb-size", "cb-bgbtn", "cb-bdbtn",
                "cb-run", "cb-clear"):
        assert f'id="{cid}"' in html, cid
    # the label is the editor's only: shown while selected or typed in,
    # never drawn outside the editor (the box is built with it only when
    # editing), and the rotate grip moves under the box to make room
    css = assets.load("css/deck.css")
    assert ".an-code-tab{position:absolute;left:-3px;bottom:calc(100% + 5px);" \
        in css
    assert ".an-code.sel .an-code-tab,.an-code.an-editing .an-code-tab{" \
        "display:flex;}" in css
    assert ".an-code .an-rotate{top:auto;bottom:-30px;}" in css
    assert "    if(editing){\n      if(mode==='edit') d.appendChild(cbChrome(a));" \
        in out


def test_typing_a_fence_into_a_text_box_makes_one(out):
    nt = assets.load("js/deck/20-notes-and-tables.js")
    assert "?cbFenceTyped(editorText(el)):null;" in nt
    # never in a Markdown box, where ``` is the box's own code block, nor in
    # a shape, which stays the shape it is
    assert ("var lgF=(aF&&aF.k==='text'&&!aF.flow&&!aF.md&&!aF.maths&&!aF.bib\n"
            "            &&!isShapeText(aF))") in nt
    # the text editor is shut first, and a late blur stands down
    assert nt.count("endEdit();el.__jvGone=1;delete el.__jvFlush;") == 2
    assert "      if(el.__jvGone) return;" in nt


@NO_JS
def test_the_fence_names_the_language():
    got = _run("console.log(JSON.stringify(['```python','``` py','```Rust',"
               "'```','```haskell','```python3 ','a ```python',"
               "'```js\\nx'].map(cbFenceTyped)));")
    assert got == ["python", "python", "rust", "python", "plain", "python",
                   None, None]


def test_a_paste_of_code_is_a_code_box(out):
    fb = assets.load("js/deck/30-format-bar.js")
    assert "    var na=cbMake(src,f?f.lang:'');" in fb
    nt = assets.load("js/deck/20-notes-and-tables.js")
    assert "      cbBecome(a5,src5,f5?f5.lang:'');" in nt
    # the old baked colours are gone: one highlighter, in 53b
    for gone in ("function codeBoxify(", "function hlPython(", "CODE_INK",
                 "CODE_WORDS"):
        assert gone not in out, gone
    # ...and its detection stays
    assert "  function looksLikeCode(txt){" in out
    assert "  function codeFence(txt){" in out


@NO_JS
def test_tokens_always_add_back_up_to_the_source():
    """Whatever no rule claims is copied through, so nothing typed can go
    missing from the face -- in every language, on code that is not
    even that language."""
    sample = ('x = "unclosed\n/* c */ <a href=\'1\'>&amp;</a> $v @d'
              ' 0x1F 1.5e-3 `t ${x}` # h\n-- s\n% m\n\'\'\'q\n')
    got = _run(
        "var s=" + json.dumps(sample) + ";console.log(JSON.stringify("
        "CB_LANGS.map(function(L){return [L.id,"
        "cbToks(s,L.id).map(function(t){return t[1];}).join('')===s];})));")
    assert len(got) >= 26
    assert all(ok for _, ok in got), [lid for lid, ok in got if not ok]


@NO_JS
def test_the_languages_and_the_themes_are_complete():
    got = _run(
        "var classes='kw bn ty st nu co op fn de va tg at'.split(' ');"
        "console.log(JSON.stringify({"
        "langs:CB_LANGS.map(function(L){return [L.id,L.name,L.ind];}),"
        "themes:CB_THEMES.map(function(t){return [t.id,t.name,"
        "['bg','fg','edge'].concat(classes).filter(function(k){"
        "return !(k in t);})];}),"
        "absent:cbLangOr(undefined).id,unknown:cbLangOr('cobol').id,"
        "alias:['py','JS','c++','yml','tex','sh','rs','jl','m','cs']"
        ".map(cbLangId)}));")
    ids = [lid for lid, _, _ in got["langs"]]
    # the main ones
    for want in ("python", "r", "julia", "matlab", "javascript",
                 "typescript", "java", "c", "cpp", "csharp", "go", "rust",
                 "swift", "kotlin", "php", "ruby", "sql", "bash",
                 "powershell", "html", "css", "json", "yaml", "markdown",
                 "latex", "fortran", "plain"):
        assert want in ids, want
    assert len(set(ids)) == len(ids)
    # the menu reads alphabetically, Plain text last
    names = [n for _, n, _ in got["langs"]]
    assert names[-1] == "Plain text"
    assert names[:-1] == sorted(names[:-1], key=str.lower)
    assert all(ind for _, _, ind in got["langs"])
    # every theme colours every token class (an empty one is the ink)
    assert [t for t in got["themes"] if t[2]] == []
    assert got["themes"][0][:2] == ["jv", "Junoview"]
    assert len(got["themes"]) >= 12
    assert got["absent"] == "python" and got["unknown"] == "plain"
    assert got["alias"] == ["python", "javascript", "cpp", "yaml", "latex",
                            "bash", "rust", "julia", "matlab", "csharp"]


@NO_JS
def test_python_is_coloured_as_jupyter_colours_it():
    c = _cls('@dataclass\nclass Run(Base):\n    def mean(self, xs=1.5e3):'
             '\n        """doc"""\n        return f"{x}" + str(xs)'
             '  # note\n', "python")
    assert c["@dataclass"] == "de"
    assert c["class"] == "kw" and c["Run"] == "ty" and c["Base"] == "ty"
    assert c["def"] == "kw" and c["mean"] == "fn"
    assert c["self"] == "bn" and c["str"] == "bn"
    assert c["1.5e3"] == "nu"
    assert c['"""doc"""'] == "st" and c['f"{x}"'] == "st"
    assert c["return"] == "kw" and c["# note"] == "co"


@NO_JS
def test_each_language_reads_its_own_way():
    sql = _cls("select Name, COUNT(*) from T -- c", "sql")
    assert sql["select"] == "kw" and sql["COUNT"] == "bn"
    assert sql["-- c"] == "co"
    html = _toks('<a href="x">&amp;<script>let y=1</script></a>', "html")
    assert ["tg", "a"] in html and ["at", "href"] in html
    assert ['st', '"x"'] in html and ["nu", "&amp;"] in html
    assert ["kw", "let"] in html            # the script body is JavaScript
    css = _cls(".a:hover { color: #fff; margin: 0 2px }", "css")
    assert css[".a"] == "fn" and css[":hover"] == "de"
    assert css["color"] == "at" and css["#fff"] == "nu" and css["2px"] == "nu"
    # MATLAB's ' after a name is transpose, not a string to the line end
    m = _toks("y = A' + 'str'", "matlab")
    assert ["op", "'"] in m and ["st", "'str'"] in m
    rust = _cls("fn main() { println!(\"{}\", x); }", "rust")
    assert rust["main"] == "fn" and rust["println!"] == "fn"
    bash = _cls("echo $HOME --all # c", "bash")
    assert bash["$HOME"] == "va" and bash["# c"] == "co"
    yaml = _cls("key: true # c", "yaml")
    assert yaml["key"] == "at" and yaml["true"] == "kw"
    js = _cls("const m = new Map(); // c", "javascript")
    assert js["const"] == "kw" and js["Map"] == "ty" and js["// c"] == "co"
    md = _toks("# Head\n```python\nx = 1\n```", "markdown")
    assert ["kw", "# Head"] in md and ["nu", "1"] in md


@NO_JS
def test_the_face_escapes_and_colours_inline():
    got = _run("console.log(JSON.stringify([cbHtml('if a < b & c:',"
               "'python',''),cbHtml('def f',"
               "'python','jupyter'),cbLines('/* a\\nb */ x','c','')]));")
    plain, jup, lines = got
    assert "&lt;" in plain and "&amp;" in plain and "<" not in plain.replace(
        "<span", "").replace("</span", "")
    assert '<span style="color:#6bb8d6">if</span>' in plain
    # Jupyter's keywords are bold, and bold is a tag the .pptx reads
    assert '<span style="color:#008000"><b>def</b></span>' in jup
    # a comment over two lines is cut at the newline, each line whole
    assert len(lines) == 2
    assert all(ln.count("<span") == ln.count("</span>") for ln in lines)


@NO_JS
def test_enter_keeps_the_indent_and_opens_and_closes_blocks():
    got = _run("console.log(JSON.stringify(["
               "cbKeyEnter('def f():',8,8,'python'),"
               "cbKeyEnter('    return x',12,12,'python'),"
               "cbKeyEnter('    x = 1',9,9,'python'),"
               "cbKeyEnter('if (a) {}',8,8,'javascript'),"
               "cbKeyEnter('    ',4,4,'python'),"
               "cbKeyEnter('x = 1  # see: here',18,18,'python'),"
               "cbKeyEnter('for i in x:  # loop',19,19,'python'),"
               "cbKeyEnter('func f() {',10,10,'go'),"
               "cbKeyEnter('<div>',5,5,'html')]));")
    def_, ret, keep, brace, blank, cmt, loop, go, div = got
    assert def_["text"] == "\n    " and def_["s"] == 13
    assert ret["text"] == "\n"
    assert keep["text"] == "\n    "
    # between a bracket and its partner the partner goes down a line
    assert brace["text"] == "\n  \n" and brace["s"] == 11
    # a line of nothing but indent loses it as you leave; the next keeps it
    assert blank["from"] == 0 and blank["text"] == "\n    "
    # a colon inside a comment opens nothing; one before it does
    assert cmt["text"] == "\n" and loop["text"] == "\n    "
    assert go["text"] == "\n\t"
    assert div["text"] == "\n  "


@NO_JS
def test_tab_shift_tab_and_backspace_move_by_a_level():
    got = _run("console.log(JSON.stringify(["
               "cbKeyTab('ab',1,1,'python',false),"
               "cbKeyTab('a\\nb\\n',0,4,'python',false),"
               "cbKeyTab('    a\\n  b',0,10,'python',true),"
               "cbKeyTab('    a',5,5,'python',true),"
               "cbKeyBack('        ',8,8,'python'),"
               "cbKeyBack('      ',6,6,'python'),"
               "cbKeyBack('x  ',3,3,'python'),"
               "cbKeyBack('f()',2,2,'python'),"
               "cbKeyTab('x',0,0,'go',false)]));")
    tab, block, out_, caret, back8, back6, mid, pair, go = got
    assert tab["text"] == "   " and tab["s"] == 4     # to the next stop
    assert block["text"] == "    a\n    b" and block["to"] == 3
    assert out_["text"] == "a\nb"
    assert caret["text"] == "a" and caret["s"] == 1
    assert back8["from"] == 4 and back8["text"] == ""
    assert back6["from"] == 4                          # to the stop
    assert mid is None                                 # words before it
    assert pair == {"from": 1, "to": 3, "text": "", "s": 1, "e": 1}
    assert go["text"] == "\t"


@NO_JS
def test_brackets_pair_step_over_and_close_a_level():
    got = _run("console.log(JSON.stringify(["
               "cbKeyType('f',1,1,'(','python'),"
               "cbKeyType('f()',2,2,')','python'),"
               "cbKeyType('ab',0,2,'[','python'),"
               "cbKeyType('fx',1,1,'(','python'),"
               "cbKeyType('{\\n  ',4,4,'}','javascript'),"
               "cbKeyType('f',1,1,'(','plain')]));")
    pair, over, wrap, before, closer, plain = got
    assert pair["text"] == "()" and pair["s"] == 2
    assert over == {"from": 2, "to": 2, "text": "", "s": 3, "e": 3}
    assert wrap["text"] == "[ab]" and (wrap["s"], wrap["e"]) == (1, 3)
    assert before is None                  # a word right after: no pair
    assert closer["text"] == "}" and closer["from"] == 2
    assert plain is None


@NO_JS
def test_ctrl_slash_comments_lines_out_and_back_in():
    got = _run("console.log(JSON.stringify(["
               "cbKeyComment('  a\\n  b',0,7,'python'),"
               "cbKeyComment('  # a\\n  # b',0,11,'python'),"
               "cbKeyComment('x',0,0,'sql'),"
               "cbKeyComment('a {}',0,4,'css'),"
               "cbKeyComment('<p>',0,3,'html')]));")
    add, remove, sql, css, html = got
    assert add["text"] == "  # a\n  # b"
    assert remove["text"] == "  a\n  b"
    assert sql["text"] == "-- x"
    assert css["text"] == "/* a {} */"
    assert html["text"] == "<!-- <p> -->"


@NO_JS
def test_a_paste_with_no_fence_is_guessed():
    got = _run("console.log(JSON.stringify(["
               "'import os\\nprint(1)','const a = 1;\\nconsole.log(a)',"
               "'x <- c(1, 2)','SELECT a FROM t','#include <stdio.h>',"
               "'fn main() {}','<div>hi</div>','just words'].map(cbGuess)));")
    assert got == ["python", "javascript", "r", "sql", "c", "rust", "html",
                   "python"]


def test_the_editor_is_a_textarea_over_the_face(out):
    css = assets.load("css/deck.css")
    # the same type, padding and wrapping on both, or the caret drifts
    assert ".an-code-pre,.an-code-ta{display:block;margin:0;padding:.6em .8em;" \
        in css
    assert "font-variant-ligatures:none;font-kerning:none;}" in css
    assert ".an-code-ta{position:absolute;inset:0;width:100%;height:100%;" \
        in css
    assert "overflow:hidden;background:transparent;color:transparent;" in css
    # one edit, one step of the textarea's own undo
    assert "ok=document.execCommand(ed.text?'insertText':'delete',false," \
        "ed.text);" in out
    # with the open editors, so a render, a save or a closing tab settles it
    assert "      if(ce==='true'||ce==='plaintext-only'||el.tagName===" \
        "'TEXTAREA')" in out
    assert "    liveEdOn(ta);" in out
    # its keys are its own -- and Ctrl+S, which the canvas steps aside
    # for in a textarea, is answered here
    assert "    e.stopPropagation();\n    var mod=e.ctrlKey||e.metaKey;" in out
    assert "      var sb=$('#dc-save'); if(sb) sb.click();" in out


def test_it_grows_with_its_lines_and_widens_for_a_long_one(out):
    sel = assets.load("js/deck/25-selecting.js")
    assert "      if(!autoTall(a)) a.h=nh;" in sel
    # the vertical handles move a height only where there is one: not a box
    # that grows with its lines, unless a text box keeps a height
    assert "    var hBox=!autoTall(a)||fh0>0;" in sel
    assert "      if(hBox){" in sel
    assert "  function autoTall(a){return !!a&&(a.k==='text'||a.k==='code');}" \
        in out
    assert "      d.appendChild(mkResize('Drag to change the width',1));" in out
    assert "          a.w=Math.max(now,Math.min(want,98-(+a.x||0)));" in out


def test_it_is_drawn_everywhere_the_slide_is(out):
    # the canvas, the show, a print and an export: renderAnnots, with the
    # values its sliders have been moved to
    assert ("      } else if(a.k==='code'){\n        /* a box of code, its fa"
            "ce coloured from its source on every draw\n           "
            "(53b-code-box.js) */\n        placeAnnot(sldAs(a,function(){\n"
            "          return codeBoxEl(layer,s,a,i,editing);}));") in out
    # the strip's thumbnail
    assert "      if(a.k==='code'){miniCode(d,a);return;}" in out
    # named in the Objects pane, found by Find, fenced in the review
    assert "      return cbLangName(a.lang)+' code: '" in out
    assert "      if(a.k==='text'||a.k==='code') bits.push(a.text||'');" in out
    assert "words.push(mdFenced(cbLangOr(a.lang).id,a.text));" in out
    # a Markdown box's ```python fence is coloured too
    assert ("      out.push(cbFenceHtml(cbUnesc(raw),lang)\n"
            "        ||('<pre><code>'+raw+'</code></pre>'));") in out
    # and it has an animation kind and a tidy signature
    assert "    if(k==='code') return 'code';" in out
    assert "    if(a.k==='code') return 'code:'+String(a.text||'')" in out


def test_the_pptx_is_a_coloured_text_box(out):
    # (or one box a step of its walkthrough)
    assert "        var cbi=cws?cws[cws.length-1]:cbPptxItem(a,box);" in out
    assert "        else items.push(cbi);" in out
    # its plots, as pictures under it
    assert "cbPptxFigs(a,cbi,note).forEach(function(it){" in out
    # the Code tab's background and border, and the kept output
    assert "      color:T.fg,align:'left',bgc:cbBoxBg(a,T)," in out
    assert "      bdc:edge==='transparent'?'':edge," in out
    assert "bwPt:a.bw>0?a.bw*pagePt()/720:0," in out
    assert "    var outT=cbOutText(a)+cbTabsText(a,!!cbOutText(a));" in out


@NO_JS
def test_the_writer_keeps_the_indent_and_the_colours():
    """The shape cbPptxItem hands the writer, through the real writer: a
    run a token, the leading spaces of a line kept, the theme's fill."""
    def run(t, color="", b=False):
        return {"t": t, "b": b, "i": False, "u": False, "strike": False,
                "color": color, "sup": False, "sub": False, "hl": "",
                "link": None}
    para = lambda runs: {"runs": runs, "bullet": False, "num": False,  # noqa: E731
                         "lvl": 0, "head": 0}
    spec = {"title": "t", "widthMm": 254, "heightMm": 142.875, "slides": [
        {"items": [{"t": "text", "x": 10, "y": 10, "w": 60, "h": 20,
                    "text": "def f():\n    return 1", "sizePct": 1.8,
                    "color": "#c9d6e0", "align": "left", "bgc": "#0e1b25",
                    "bdc": "#22394b", "font": "Consolas", "bullets": False,
                    "fit": "",
                    "paras": [para([run("def", "#6bb8d6"), run(" f():")]),
                              para([run("    "), run("return", "#6bb8d6"),
                                    run(" "), run("1", "#c98fd0")])]}]}]}
    data, _ = build_pptx(spec)
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    assert 'typeface="Consolas"' in xml
    assert '<a:srgbClr val="0E1B25">' in xml
    assert '<a:srgbClr val="6BB8D6">' in xml
    assert "<a:t>    </a:t>" in xml
    assert xml.count("<a:p>") == 2
