"""A diagram typed as Mermaid text.

A Mermaid diagram is a picture that keeps its text. The library runs in a
frame of its own, sealed off from the page, and hands back a picture rebuilt
from a short list of shapes; every colour in it that belongs to the
presentation is known by name, so the picture takes another palette's colours
with no library at all. Covered here: what the text is taken for, how a fault
is reported and on which line, the colours, what the pictures are held to, a
fenced block of a Markdown cell, the file's schema and a .pptx's picture.
tests/test_mermaid_diagrams_in_a_browser.py drives the rest.
"""

from __future__ import annotations

import io
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pytest

from helpers_js import build_pptx, js_engine, lift_fn, lift_var
from junoview import assets
from junoview.notebook.deck_schema import validate_deck
from junoview.notebook.presentations import as_presentations
from junoview.render.markdown import _md_with_headings, md_to_html

APP = assets.load("js/app.js")
DECK = assets.deck_js()


def _run(src: str, body: str) -> object:
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.js"
        p.write_text(src + "\n" + body, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def _app(*names: str) -> str:
    return "\n".join(lift_fn(APP, n) for n in names)


def test_the_doors():
    assert "36b-mermaid" in assets.DECK_PARTS
    html = assets.load("html/deck.html")
    # the fifth kind in the Diagram window, and all that a logbook's is
    diag = lift_fn(DECK, "diagOpen")
    assert "if(isLogbook()){mmdOpen({});return;}" in diag
    assert "diagClose();mmdOpen({});" in diag
    assert "#dc-diagram" not in assets.load("js/deck/57g-kinds.js")
    # Edit diagram is where the picture came from, in the group that never
    # folds
    src = html.split('rbn-grp rbn-sources" data-tab="object"', 1)[1]
    src = src.split('<span class="rbn-lab">', 1)[0]
    assert 'id="fmt-mmd"' in src and " Edit diagram</button>" in src
    assert "    mermaidBoot();" in DECK.split("var EDITOR_TOOLS=[")[1]
    # Escape cancels and Ctrl+Enter inserts, like every dialog
    assert "+'#mmd-dlg,'" in DECK


def test_the_library_runs_in_a_frame_that_reaches_nothing():
    frame = lift_fn(APP, "mmdFrame")
    assert "'sandbox','allow-scripts'" in frame
    assert "allow-same-origin" not in frame
    assert 'content="default-src \'' in frame
    assert "'none'; script-src 'unsafe-inline'" in frame
    assert "connect-src" not in frame       # default-src 'none' is every address
    cfg = lift_fn(APP, "mmdCfg")
    assert "securityLevel:'strict'" in cfg
    # the text cannot undo it: these are not settings a text may set
    assert "'secure','securityLevel'" in cfg


@pytest.mark.parametrize("text", [
    "flowchart LR\n  A --> B",
    "graph TD;\nA-->B",
    "%% a note\n\nsequenceDiagram\n  A->>B: hi",
    "---\ntitle: A title\n---\nflowchart TB\nA-->B",
    "```mermaid\npie title Pets\n  \"Dogs\" : 3\n```",
    "stateDiagram-v2\n[*] --> A",
    "mindmap\n  root\n    a",
    "%%{init: {'theme':'forest'}}%%\ngantt\n  title x\n  section y",
])
def test_text_that_is_a_diagram(text):
    got = _run(lift_var(DECK, "MMD_FIRST") + "\n" + lift_fn(DECK, "mmdLooks"),
               f"console.log(JSON.stringify(mmdLooks({json.dumps(text)})));")
    assert got and not got.startswith("```")


@pytest.mark.parametrize("text", [
    "graph theory is a subject\nwith many results",
    "pie is good\nand so is cake",
    "flowchart",
    "Timeline of the project\n2024 we began",
    "journey to the centre\nof the earth",
    "import pandas as pd\ndf = pd.DataFrame()",
    "```python\nflowchart = 1\n```",
    "class A:\n    pass",
    "",
])
def test_text_that_is_not(text):
    got = _run(lift_var(DECK, "MMD_FIRST") + "\n" + lift_fn(DECK, "mmdLooks"),
               f"console.log(JSON.stringify(mmdLooks({json.dumps(text)})));")
    assert got == ""


def test_a_fault_is_said_in_words_on_its_own_line():
    # (cut by its first and last words: its strings hold lone brackets)
    i = APP.index("  function mmdLine(")
    src = APP[i:APP.index("  /* the same picture in another palette", i)]

    def why(text, **e):
        return _run(src, "console.log(JSON.stringify(mmdWhy("
                    f"{json.dumps(e)},{json.dumps(text)})));")

    # Mermaid counts the lines left without comments, settings and a title
    got = why("flowchart LR\n  %% a note\n  A[Start --> B\n  B --> C",
              err="Parse error on line 3:\n...")
    assert got == {"line": 3, "say": "Line 3 has a [ that is not closed"}
    got = why("---\ntitle: x\n---\n\nflowchart TD\n  A --> ",
              err="Parse error on line 2:\n...")
    assert got == {"line": 6,
                   "say": "Line 6 ends at an arrow that goes to nothing"}
    got = why('flowchart TD\n  A["words --> B',
              err="Lexical error on line 2. Unrecognized text.")
    assert got["say"] == "Line 2 has a quotation mark that is not closed"
    # a class's { } runs over lines: not a fault
    got = why("classDiagram\n  class A{\n    +x\n  }\n  A <<< B",
              err="Parse error on line 5:\n...", got="<")
    assert got["line"] == 5 and "{" not in got["say"]
    got = why("hello there", err="No diagram type detected matching given "
              "configuration for text: hello there")
    assert got["line"] == 1 and "flowchart, sequenceDiagram" in got["say"]
    got = why("sequenceDiagram\n  nonsense here now", err="Parse error on "
              "line 2:\n...", got="nonsense")
    assert got["say"] == "Line 2 could not be read, at “nonsense”"
    assert "slow" not in why("pie\n", err="slow")["say"]


PAL = {"page": "#0b141d", "ink": "#ffffff", "surface": "#16273a",
       "accent": "#39a9c0", "line": "#8aa0b0", "quiet": "#8aa0b0",
       "warm": "#ff6b57", "lift": "#f0a848",
       "series": ["#4fb3d9", "#f0a848", "#8fd18a", "#e07a9a", "#b39ddb",
                  "#f2d16b"]}
LIGHT = {**PAL, "page": "#fdf6e3", "ink": "#222222", "surface": "#f5e6c8",
         "accent": "#c0392b", "line": "#cccccc", "quiet": "#776655",
         "series": ["#c0392b", "#8e5a00", "#256d3a", "#a8265c", "#5d3aa8",
                    "#7a5a00"]}


def _colours() -> str:
    i = APP.index("  var MMD_VARS={")
    return (_app("mmdRgb", "mmdHex", "mmdCol", "mmdLum") + "\n"
            + APP[i:APP.index("  /* each name a colour of its own", i)] + "\n"
            + _app("mmdMarks", "mmdOwn") + "\n" + lift_var(APP, "MMD_FIXED")
            + "\n"
            + _app("mmdFind", "mmdTint") + f"\nvar P={json.dumps(PAL)},"
            f"L={json.dumps(LIGHT)};\n")


def test_every_colour_of_the_palette_is_one_colour_in_the_picture():
    got = _run(_colours(), """
      var m=mmdMarks(P,''),by=m.by,names=Object.keys(by);
      console.log(JSON.stringify({n:names.length,
        u:Object.keys(m.has).length,by:by,
        far:names.map(function(n){var a=mmdRgb(by[n]),b=mmdRgb(mmdCol(n,P));
          return Math.max.apply(null,a.map(function(x,i){
            return Math.abs(x-b[i]);}));})}));""")
    assert got["n"] == got["u"] > 25        # no two the same...
    assert max(got["far"]) <= 4             # ...and none far from its own
    assert got["by"]["ink"] == "#ffffff" and got["by"]["accent"] == "#39a9c0"
    # line and quiet are one colour in this palette, two in the picture
    assert got["by"]["line"] != got["by"]["quiet"]


def test_a_picture_takes_another_palettes_colours():
    got = _run(_colours(), """
      var text='flowchart LR\\nstyle A fill:#39a9c0,stroke:#666';
      var m=mmdMarks(P,text);
      var svg='<svg><rect fill="'+m.by.surface+'" stroke="'+m.by.accent
        +'"/><rect fill="#39a9c0"/><text fill="'+m.by.ink+'"/><rect fill="'
        +m.by['accent%22page']+'"/><rect fill="#b2dfaf"/><path '
        +'stroke="#4e79a7"/><path stroke="#123456"/><path stroke="#666666"/>'
        +'</svg>';
      var f=mmdFind(svg,m,text),c=Object.keys(f).map(function(h){
        return [h,f[h]];});
      console.log(JSON.stringify({f:f,acc:m.by.accent,
        out:mmdTint(svg,c,L),back:mmdTint(svg,c,P)}));""")
    f, out = got["f"], got["out"]
    # the accent is not the colour the text asks for, though it looks it
    assert got["acc"] != "#39a9c0" and "#39a9c0" not in f
    assert sorted(f.values()) == sorted(
        ["surface", "accent", "ink", "accent%22page", "s2%69white", "s0"])
    assert 'fill="#f5e6c8" stroke="#c0392b"' in out
    assert '<text fill="#222222"/>' in out
    # what the text says itself, and what is no one's, stay
    assert 'fill="#39a9c0"' in out and 'stroke="#123456"' in out
    assert 'stroke="#666666"' in out
    assert "#b2dfaf" not in out and "#4e79a7" not in out
    assert 'stroke="#39a9c0"' in got["back"]


def test_a_fenced_block_of_markdown_is_its_lines():
    # (FOUND: a fence in a notebook's Markdown cell was read as prose, its
    # backticks as inline code)
    got = md_to_html("Words\n\n```mermaid\nflowchart LR\n  A --> B\n\n"
                     "  %% a <note>\n```\n\nand after `inline`")
    assert ('<pre class="md-fence"><code class="language-mermaid">'
            "flowchart LR\n  A --&gt; B\n\n  %% a &lt;note&gt;</code></pre>"
            ) in got
    assert got.startswith("<p>Words</p>")
    assert got.endswith("<p>and after <code>inline</code></p>")
    # no language, ~~~, a fence that is not closed, and inline code that
    # only looks like one
    assert md_to_html("```\na  b\n```") == (
        '<pre class="md-fence"><code>a  b</code></pre>')
    assert "<code>x</code></pre>" in md_to_html("~~~\nx\n~~~")
    assert "<code>- not a list</code></pre>" in md_to_html("```\n- not a list")
    assert "<pre" not in md_to_html("```not a fence```")
    # a language's name goes into a class as it is, or not at all
    assert 'class="language-' not in md_to_html('```{"><script>}\nx\n```')
    # a # in a block is a comment, not a heading
    assert "<h" not in _md_with_headings("```python\n# a comment\n```")
    assert "<h3>B</h3>" in _md_with_headings("```\n# a\n```\n## B")


def test_the_file_keeps_the_text_and_the_schema_knows_it():
    a = {"k": "image", "x": 10, "y": 10, "w": 40, "h": 30,
         "src": "data:image/svg+xml;base64,AAAA",
         "mmd": {"t": "flowchart LR\nA-->B", "k": "flowchart-v2", "w": 100,
                 "h": 40, "c": [["#39a9c0", "accent"]], "n": 30}}
    deck = {"name": "d", "slides": [{"layout": "blank", "panes": [],
                                     "annots": [a]}]}
    assert validate_deck(deck) == []
    assert as_presentations([deck])[0]["slides"][0]["annots"][0] == a
    bad = {**a, "mmd": {"t": " ", "c": [["#39a9c0"]]}}
    deck["slides"][0]["annots"] = [bad, {"k": "rect", "x": 1, "y": 1,
                                         "mmd": {"t": "pie"}}]
    got = {(p.path.split("annots")[1], p.level) for p in validate_deck(deck)}
    assert got == {("[0].mmd.t", "error"), ("[0].mmd.c", "error"),
                   ("[1].mmd", "warn")}


PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAA"
       "DUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


def test_a_pptx_has_the_png_and_the_svg_and_the_text():
    out, _ = build_pptx({"title": "t", "bg": "#ffffff", "slides": [{
        "bg": "#ffffff", "items": [{
            "t": "image", "x": 10, "y": 10, "w": 40, "h": 30, "src": PNG,
            "svg": "data:image/svg+xml;base64,PHN2Zy8+",
            "alt": "Flowchart\n\nMermaid text:\nflowchart LR\n  A --> B"}]}]})
    z = zipfile.ZipFile(io.BytesIO(out))
    assert z.read("ppt/media/image2.svg") == b"<svg/>"
    assert 'Extension="svg" ContentType="image/svg+xml"' in z.read(
        "[Content_Types].xml").decode()
    x = z.read("ppt/slides/slide1.xml").decode()
    rels = z.read("ppt/slides/_rels/slide1.xml.rels").decode()
    assert '<a:blip r:embed="rId1"><a:extLst><a:ext uri="{96DAC541' in x
    assert 'r:embed="rId2"/></a:ext></a:extLst></a:blip>' in x
    assert 'Id="rId2"' in rels and "../media/image2.svg" in rels
    # a line of the text is a line in PowerPoint's alt text
    assert 'descr="Flowchart&#10;&#10;Mermaid text:&#10;flowchart LR&#10;' in x


def test_a_picture_with_no_svg_is_written_as_it_was():
    out, _ = build_pptx({"title": "t", "bg": "#ffffff", "slides": [{
        "bg": "#ffffff", "items": [{
            "t": "image", "x": 10, "y": 10, "w": 40, "h": 30, "src": PNG}]}]})
    x = zipfile.ZipFile(io.BytesIO(out)).read("ppt/slides/slide1.xml").decode()
    assert '<a:blip r:embed="rId1"></a:blip>' in x and "extLst" not in x
