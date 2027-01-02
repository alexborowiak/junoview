"""A notebook's words and stored outputs, read the way Jupyter shows them."""

from __future__ import annotations

import base64
import copy
import json
import re
import warnings
from html import unescape

import pytest

from junoview.notebook.outputs import render_outputs
from junoview.notebook.parser import parse_notebook
from junoview.notebook.sources import doc_from_bytes, doc_from_text
from junoview.render.items import render_nav
from junoview.render.markdown import md_to_html, md_words
from junoview.render.page import render_html, render_shell


@pytest.mark.parametrize("text, html", [
    ("> one\n> two", "<blockquote><p>one\ntwo</p></blockquote>"),
    # a line that ends because it was long enough reads on...
    ("A long line\nof words", "<p>A long line\nof words</p>"),
    # ...and two spaces or a backslash end it
    ("One  \ntwo\\\nthree", "<p>One<br>two<br>three</p>"),
    ("a\n\n---\n\nb", "<p>a</p><hr><p>b</p>"),
    ("a\n\n## B *c*", "<p>a</p><h3>B <em>c</em></h3>"),
    ("_it_ __bold__ snake_case_name",
     "<p><em>it</em> <strong>bold</strong> snake_case_name</p>"),
    ("***x***", "<p><strong><em>x</em></strong></p>"),
    ("~~gone~~", "<p><del>gone</del></p>"),
    ("2 * 3 * 4", "<p>2 * 3 * 4</p>"),
    (r"\*stars\*", "<p>*stars*</p>"),
    ("- [ ] a\n- [x] b", "<ul><li>\u2610 a</li><li>\u2611 b</li></ul>"),
    ("[t](http://a.b \"Say\")",
     '<p><a href="http://a.b" title="Say">t</a></p>'),
    ("[t](http://a.b/c_(d))", '<p><a href="http://a.b/c_(d)">t</a></p>'),
    ("[t][1]\n\n[1]: http://a.b", '<p><a href="http://a.b">t</a></p>'),
    ("<https://a.b/?x=1&y=2>",
     '<p><a href="https://a.b/?x=1&amp;y=2">https://a.b/?x=1&amp;y=2</a></p>'),
    ("(see https://a.b/c_d_e).",
     '<p>(see <a href="https://a.b/c_d_e">https://a.b/c_d_e</a>).</p>'),
    ("H<sub>2</sub>O &alpha;", "<p>H<sub>2</sub>O &alpha;</p>"),
    ("<font color='red'>**Note**</font> x",
     '<p><span style="color:red"><strong>Note</strong></span> x</p>'),
])
def test_everyday_markdown(text, html):
    assert md_to_html(text) == html


def test_a_formula_over_several_lines_is_one_formula():
    for text in ("$$\na = b\n+ c\n- d % why\n$$",
                 "\\begin{align}\na &= b \\\\\n+ c\n\\end{align}"):
        out = md_to_html(text)
        assert "<ul>" not in out and "<br>" not in out and "why" not in out
        assert out.count("<p>") == 1
    # in a step, and with its slashes doubled
    assert "$$ x + y $$</li>" in md_to_html("- sum\n  $$\n  x\n  + y\n  $$")
    assert md_to_html(r"so \\(x^2\\) is") == r"<p>so \(x^2\) is</p>"


def test_code_set_in_by_four_spaces():
    out = md_to_html("Use it:\n\n    # install\n    pip install a\n    x*y*z")
    assert "# install\npip install a\nx*y*z" in out
    assert "<em>" not in out and "<h" not in out
    # ...but not the next line of a paragraph
    assert "<pre" not in md_to_html("words\n    more words")


def test_a_numbered_step_keeps_what_is_under_it():
    out = md_to_html("1. One:\n\n    ```bash\n    a\n      b\n    ```\n\n"
                     "2. Two\n\n   more of two\n\n3. Three\n\n    - in\n")
    assert out.count("<ol") == 1 and "start=" not in out
    assert "a\n  b" in out and "```" not in out
    assert out.count("<li>") == 4 and "more of two" in out
    # "1." before every step still counts them
    out = md_to_html("1. a\n\n1. b\n\n1. c")
    assert out.count("<ol") == 1 and out.count("<li>") == 3


def test_links_with_brackets_in_their_words():
    assert '<a href="http://a.b">[1]</a>' in md_to_html("[[1]](http://a.b)")
    text = "See [Name] and `d[Name]`\n\n[Name]: http://a.b"
    assert md_to_html(text).startswith(
        '<p>See <a href="http://a.b">Name</a> and <code>d[Name]</code></p>')
    badge = md_to_html('<a href="http://a.b"><img src="http://a.b/c.svg" '
                       'alt="Open"/></a>')
    assert "&lt;" not in badge
    assert '<a href="http://a.b"' in badge and 'src="http://a.b/c.svg"' in badge


def test_a_blocks_own_html_holds_markdown():
    out = md_to_html('<div class="alert alert-info">\n\n**Tip** `x`\n\n'
                     "</div>\n\nafter")
    inside, after = out.split("</div>")
    assert "<strong>Tip</strong> <code>x</code>" in inside and "after" in after
    out = md_to_html("<details>\n<summary>Ask</summary>\n\n"
                     "```python\nx = 1\n```\n\n</details>\n\nafter")
    assert "<summary>Ask</summary>" in out
    assert out.index("x = ") < out.index("</details>") < out.index("after")


def test_a_comment_in_a_cell_is_not_shown():
    out = md_to_html("a <!-- this --> c\n\n<!-- that\n\nand that -->\n\nf\n\n"
                     "`<!-- code -->`")
    assert out == ("<p>a  c</p><p>f</p>"
                   "<p><code>&lt;!-- code --&gt;</code></p>")


def test_no_new_way_in_for_a_script():
    for bad in ("[a](javascript:alert(1))", "<javascript:alert(1)>",
                "<a href='javascript:alert(1)'>x</a>",
                "<span onclick='alert(1)'>x</span>",
                "[a][1]\n\n[1]: javascript:alert(1)",
                "<details open ontoggle='alert(1)'>\n\nx\n\n</details>",
                "<div>\n\n<script>alert(1)</script>\n\n</div>",
                "<center onclick='alert(1)'>x</center>",
                "a <img src=x onerror='alert(1)'> b",
                "![a](data:text/html,x)"):
        out = md_to_html(bad)
        assert 'href="javascript' not in out and "<span onclick" not in out
        assert "<script" not in out and "onerror=" not in out
        assert "ontoggle=" not in out and "onclick=" not in out
        assert 'src="data:text' not in out


def _md(*cells):
    return parse_notebook({"cells": [
        {"cell_type": "markdown", "metadata": {}, "source": c}
        for c in cells]})


def test_a_heading_is_its_words():
    doc = _md("# **Bold** `x` [l](http://a.b) $x^2$", "## Learning C#")
    assert doc.title == "Bold x l $x^2$"
    assert doc.sections[1].title == "Learning C#"
    assert md_words("5 &lt; 6") == "5 < 6"


def test_an_anchor_names_the_heading_it_stands_by():
    doc = _md("<a id='top'></a>\n# Title", "<a name='m'></a>", "## Methods")
    assert [(s.title, s.names) for s in doc.sections] \
        == [("Title", ["top"]), ("Methods", ["m"])]
    assert not any(s.items for s in doc.sections)
    assert 'data-jvid="m"' in render_html(doc)


def test_a_pasted_picture_is_shown():
    doc = parse_notebook({"cells": [{
        "cell_type": "markdown", "metadata": {},
        "source": "![pic](attachment:a%20b.png)",
        "attachments": {"a b.png": {"image/png": "iVBO"}}}]})
    assert 'src="data:image/png;base64,iVBO"' in render_html(doc)
    assert 'src="data:image/png;base64,iVBO"' in doc.raw_html


def _one(out):
    return render_outputs([out])[0].payload


def test_a_progress_bar_is_its_last_line():
    out = _one({"output_type": "stream", "name": "stderr",
                "text": "\r 10%|#   |\r100%|####|\x1b[A\x1b[2K done\n"})
    assert "10%" not in out.replace("100%", "")
    assert "100%|####| done" in out and "\x1b" not in out


def test_a_stream_is_one_box_and_its_backspaces_are_taken():
    def says(text, name="stdout"):
        return {"output_type": "stream", "name": name, "text": text}
    bar = [says("\r  0%|  |", "stderr"), says("\r 50%|# |", "stderr"),
           says("\r100%|##|\n", "stderr")]
    got = render_outputs([says("a\n"), says("b\n"), *bar, says("c\n")])
    assert [out.payload.split(">", 1)[1] for out in got] \
        == ["a\nb\n</pre>", "100%|##|\n</pre>", "c\n</pre>"]
    step = "1/2 [=>.] - 1s" + "\b" * 14 + "2/2 [===] - 2s\n"
    assert ">2/2 [===] - 2s\n<" in _one(says(step))


def test_a_coloured_result_is_its_words():
    out = _one({"output_type": "execute_result", "data": {
        "text/plain": "\x1b[1m\x1b[32m1.5\x1b[39m"}})
    assert "1.5" in out and "\x1b" not in out and "[32m" not in out


def test_a_table_that_names_xarray_is_a_table():
    table = ('<table border="1" class="dataframe"><tbody><tr><td>xarray</td>'
             "</tr></tbody></table>")
    got = render_outputs([{"output_type": "display_data",
                           "data": {"text/html": table}}])[0]
    assert (got.ot, got.has_xarray) == ("dataframe", False)


def test_a_bokeh_figure_is_drawn_from_its_script():
    """Bokeh stores an empty box, then the JavaScript that fills it"""
    def js(does, text):
        return {"output_type": "display_data", "data": {
            "application/javascript": text,
            f"application/vnd.bokehjs_{does}.v0+json": ""}}

    def shows(html):
        return {"output_type": "display_data", "data": {"text/html": html}}
    box = shows('<div id="a" data-root-id="p1"></div>')
    got = render_outputs([js("load", "LOAD()"), box,
                          js("exec", "root.Bokeh.embed()")])
    assert [(out.kind, out.pt) for out in got] \
        == [("html", ""), ("plotly", "bokeh")]
    assert got[0].payload.startswith("<div hidden ")   # nothing to look at
    assert "LOAD()" in got[0].payload
    assert "data-root-id" in got[1].payload
    assert "root.Bokeh.embed()" in got[1].payload
    # a table before a script is not its box
    table = shows('<table class="dataframe"><tr><td>1</td></tr></table>')
    got = render_outputs([table, js("load", "LOAD()")])
    assert got[0].ot == "dataframe" and "LOAD()" not in got[0].payload


def test_a_module_and_a_data_block_keep_their_type():
    out = _one({"output_type": "display_data", "data": {"text/html": (
        '<p id="t">wait</p><script type="module">import a from "x"</script>'
        '<script type="application/json">{"a": 1}</script>')}})
    assert 'data-jvtype="module"' in out
    assert '<script type="application/json">{"a": 1}</script>' in out


def test_maths_and_markdown_outputs_are_drawn():
    data = {"text/latex": "$\\frac{a}{b}$", "text/plain": "a/b"}
    assert "$\\frac{a}{b}$" in _one(
        {"output_type": "display_data", "data": data})
    data = {"text/latex": "\\begin{tabular}{l}a\\end{tabular}",
            "text/plain": "a"}
    assert ">a</pre>" in _one({"output_type": "display_data", "data": data})
    assert "<strong>b</strong>" in _one({
        "output_type": "display_data",
        "data": {"text/markdown": ["**b**"], "text/plain": "<x>"}})


def test_an_error_saved_without_its_traceback():
    assert "ValueError: no" in _one({
        "output_type": "error", "ename": "ValueError", "evalue": "no",
        "traceback": []})


def test_a_table_from_an_older_program():
    for data in ("st\u00e4dte;x\nZ\u00fcrich;1\n".encode("cp1252"),
                 "st\u00e4dte\tx\nZ\u00fcrich\t1\n".encode("utf-16")):
        item = doc_from_bytes("t.csv", data).sections[0].items[0]
        assert "<th>st\u00e4dte</th>" in item.outputs[0].payload
        assert "<td>Z\u00fcrich</td>" in item.outputs[0].payload
        assert item.caption == "1 row \u00d7 2 columns."


def test_everyday_latex_reads_as_words():
    doc = doc_from_text("p.tex", r"""
\title{A \emph{fine} paper \& more}
\author{A \texttt{b}}
\begin{document}
\section{Results \& \textbf{more}}
Gr\"o{\ss}e is 50\% --- ``so''. See \ref{e}.
\begin{itemize}\item one \item two\end{itemize}
\begin{gather}\label{e} a \\ b \end{gather}
\begin{tabular}{ll}A \& B & c\\\end{tabular}
\end{document}""")
    assert doc.title == "A fine paper & more"
    assert doc.sections[-1].title == "Results & more"
    note, eq, table = doc.sections[-1].items
    assert "Gr\u00f6\u00dfe is 50% \u2014 \u201cso\u201d." in note.caption
    assert f"[the equation](#{eq.anchor})" in note.caption
    assert "\n- one\n- two" in note.caption
    assert eq.caption == r"$$\begin{gathered}a \\ b\end{gathered}$$"
    assert "<th>A &amp; B</th>" in table.outputs[0].payload


def test_an_emoji_cut_in_half_by_a_print():
    """``print(text[:5])`` can leave half an emoji, which a page cannot
    hold: it reads as the replacement character."""
    nb = {"nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": [
        {"cell_type": "markdown", "metadata": {}, "source": "# T \ud83d"},
        {"cell_type": "code", "metadata": {}, "execution_count": 1,
         "source": "print(s[:4])", "outputs": [
             {"output_type": "stream", "name": "stdout",
              "text": ["abc\ud83d\n"]}]}]}
    page = render_html(parse_notebook(nb))
    assert "abc\ufffd" in page
    page.encode("utf-8")


NEW = {"nbformat": 4, "nbformat_minor": 5, "metadata": {
    "title": "Named", "semantic": {"presentations": []}}, "cells": [
    {"cell_type": "markdown", "id": "a", "metadata": {},
     "source": ["# Head\n", "First words ![p](attachment:p.png)"],
     "attachments": {"p.png": {"image/png": "aGk="}}},
    {"cell_type": "code", "id": "b", "metadata": {}, "execution_count": 1,
     "source": ["#| title: A figure\n", "draw()"], "outputs": [
        {"output_type": "display_data", "metadata": {}, "data": {
            "image/png": "aGk=", "text/plain": ["<Figure>"]}},
        {"output_type": "stream", "name": "stdout", "text": ["out\n"]},
        {"output_type": "error", "ename": "E", "evalue": "why",
         "traceback": ["one", "two"]}]},
    {"cell_type": "raw", "metadata": {}, "source": "raw"},
    {"cell_type": "markdown", "id": "c", "metadata": {},
     "source": "Last words"}]}
OLD = {"nbformat": 3, "nbformat_minor": 0, "metadata": {}, "worksheets": [
    {"metadata": {}, "cells": [
        {"cell_type": "heading", "level": 1, "metadata": {},
         "source": "Head"},
        {"cell_type": "code", "language": "python", "metadata": {},
         "input": ["draw()"], "prompt_number": 1, "outputs": [
            {"output_type": "display_data", "metadata": {}, "png": "aGk="},
            {"output_type": "stream", "stream": "stdout", "text": "out"},
            {"output_type": "pyerr", "ename": "E", "evalue": "why",
             "traceback": ["one"]}]},
        {"cell_type": "markdown", "metadata": {}, "source": "Last words"}]}]}
SLIDER = {"nbformat": 4, "nbformat_minor": 5, "metadata": {"widgets": {
    "application/vnd.jupyter.widget-state+json": {"state": {
        "box": {"model_name": "VBoxModel", "state": {
            "children": ["IPY_MODEL_k", "IPY_MODEL_sel", "IPY_MODEL_bar",
                         "IPY_MODEL_out"]}},
        "k": {"model_name": "IntSliderModel", "state": {
            "description": "k", "value": 3}},
        "sel": {"model_name": "DropdownModel", "state": {
            "index": 1, "_options_labels": ["lin", "log"]}},
        "bar": {"model_name": "FloatProgressModel", "state": {
            "min": 0, "max": 10, "value": 5}},
        "out": {"model_name": "OutputModel", "state": {"outputs": [
            {"output_type": "stream", "name": "stdout",
             "text": ["drawn\n"]}]}}}}}}, "cells": [
    {"cell_type": "markdown", "metadata": {}, "source": "# Head"},
    {"cell_type": "code", "metadata": {}, "execution_count": 1,
     "source": "interact(draw)", "outputs": [
        {"output_type": "display_data", "metadata": {}, "data": {
            "application/vnd.jupyter.widget-view+json": {"model_id": "box"},
            "text/plain": ["interactive(children=())"]}}]},
    {"cell_type": "markdown", "metadata": {}, "source": "One more: one"},
    {"cell_type": "markdown", "metadata": {}, "source": "Last words"}]}


def _parts(value, path=()):
    """The place of every part of a notebook's JSON."""
    held = (value.items() if isinstance(value, dict)
            else enumerate(value) if isinstance(value, list) else ())
    for k, v in held:
        yield (*path, k)
        yield from _parts(v, (*path, k))


@pytest.mark.parametrize("nb", [NEW, OLD, SLIDER],
                         ids=["now", "old", "widgets"])
def test_a_damaged_part_is_left_out_and_the_rest_is_read(nb):
    """A part that is missing, or of another kind than the format says,
    does not keep the notebook from opening: each part in turn."""
    for path in list(_parts(nb)):
        for odd in ("gone", None, 7, "x", [], {}, [None, 3]):
            hurt = copy.deepcopy(nb)
            at = hurt
            for k in path[:-1]:
                at = at[k]
            if odd == "gone":
                del at[path[-1]]
            else:
                at[path[-1]] = odd
            doc = doc_from_bytes("n.ipynb", json.dumps(hurt).encode())
            shell = render_shell(doc)
            # (all of it is in one list, or in one of its sheets)
            if path[0] not in ("cells", "worksheets"):
                assert "Last words" in shell and "one" in shell, (path, odd)
            elif path[0] == "cells" and path[1:2] == (1,):
                assert "Last words" in shell and "Head" in shell, (path, odd)


def test_a_cell_that_is_none_keeps_the_place_of_the_ones_after_it():
    """Cells without ids are told by where they stand."""
    nb = {"nbformat": 4, "nbformat_minor": 4, "metadata": None, "cells": [
        {"cell_type": "code", "metadata": {}, "source": "a = 1",
         "outputs": None}, None,
        {"cell_type": "code", "metadata": {}, "source": ["b", None, " = 2"],
         "outputs": [None, {"output_type": "display_data", "data": {
             "image/png": None, "text/plain": "two"}}]}]}
    a, b = (i for s in parse_notebook(nb).sections for i in s.items)
    assert (a.anchor, b.anchor) == ("cell:p0", "cell:p2")
    assert b.steps[0].code == "b = 2"
    # what is stored is shown, not an empty picture
    assert "two" in b.outputs[0].payload


def test_a_notebook_git_has_left_unfinished_says_what_to_do():
    whole = json.dumps(NEW, indent=1)
    halves = whole.replace(' "nbformat": 4,\n', (
        '<<<<<<< HEAD\n "nbformat": 4,\n=======\n "nbformat": 3,\n'
        '>>>>>>> other\n'), 1)
    assert halves != whole
    with pytest.raises(ValueError, match="merge conflict"):
        doc_from_bytes("n.ipynb", halves.encode())
    with pytest.raises(ValueError, match="git lfs pull"):
        doc_from_bytes("n.ipynb", (
            b"version https://git-lfs.github.com/spec/v1\n"
            b"oid sha256:4d7a\nsize 12345\n"))
    # the app has words of its own for a file that is only cut short
    for text in (whole[:90], "", "<p>"):
        with pytest.raises(json.JSONDecodeError):
            doc_from_bytes("n.ipynb", text.encode())


def test_quotes_in_quotes_may_be_hundreds_deep():
    assert md_to_html(">> a\n>> b") == (
        "<blockquote><blockquote><p>a\nb</p></blockquote></blockquote>")
    out = md_to_html(">" * 3000 + " words")
    assert out.count("<blockquote>") == out.count("</blockquote>") == 3000
    assert "<p>words</p>" in out


def test_what_python_says_about_the_code_is_not_passed_on():
    """`"$\\sigma$"` in a label is a warning to whoever runs the cell. Read
    here, it went to the terminal the app was started from."""
    code = 'plt.xlabel("$\\sigma$")\nplt.title(f"$\\{{{n}\\}}$")'
    with warnings.catch_warnings(record=True) as said:
        warnings.simplefilter("always")
        page = render_shell(parse_notebook({"metadata": {}, "cells": [
            {"cell_type": "code", "metadata": {}, "outputs": [],
             "source": code}]}))
    assert "sigma" in page
    assert [str(w.message) for w in said] == []


def test_an_empty_title_leaves_the_name_to_the_heading():
    for said in ("", None, 5):
        nb = {**NEW, "metadata": {"title": said}}
        assert parse_notebook(nb).title == "Head"
    assert parse_notebook(NEW).title == "Named"


# ---- An output as it was drawn and printed ----

def _nb_of(cells, minor=5):
    return {"cells": cells, "metadata": {}, "nbformat": 4,
            "nbformat_minor": minor}


def _shown(data):
    return render_outputs([{"output_type": "display_data", "data": data}])


@pytest.mark.parametrize("text, html", [
    ("\x1b[31mred\x1b[0m plain",
     '<span class="ansi-red">red</span> plain'),
    # bold goes on into a colour, and each ends on its own
    ("\x1b[1mb\x1b[32mgood\x1b[22m g\x1b[39m.",
     '<span class="ansi-bold">b</span>'
     '<span class="ansi-green ansi-bold">good</span>'
     '<span class="ansi-green"> g</span>.'),
    # black and white are the page's own ink
    ("\x1b[30ma\x1b[37mb\x1b[90mc",
     'ab<span class="ansi-grey">c</span>'),
    ("\x1b[38;5;196ma\x1b[38;2;1;2;3;44mb",
     '<span class="ansi-fg" style="--ansi-fg:#ff0000;">a</span>'
     '<span class="ansi-fg ansi-blue-bg" style="--ansi-fg:#010203;">b'
     '</span>'),
    # a bar that goes back to the start of its line keeps its last colour
    ("\x1b[31m 50%\r\x1b[32m100%\x1b[0m\n",
     '<span class="ansi-green">100%</span>\n'),
    ("a\x08\x1b[31m<b>", '<span class="ansi-red">&lt;b&gt;</span>'),
])
def test_printed_words_keep_their_colours(text, html):
    out = _one({"output_type": "stream", "name": "stdout", "text": text})
    assert out == f'<pre class="stream ot-print">{html}</pre>'


def test_a_coloured_traceback_is_not_one_red():
    def error(line):
        return _one({"output_type": "error", "ename": "E", "evalue": "",
                     "traceback": [line]})
    assert '<pre class="error ot-error ansi">' in error("\x1b[32m1\x1b[0m")
    assert '<pre class="error ot-error">' in error("plain")


def _cairo(word, extra=""):
    return ('<?xml version="1.0" encoding="ISO-8859-1"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9">'
            f'<defs><path id="glyph0-1" d="{word}"/></defs>{extra}'
            '<use href="#glyph0-1"/><text>\u2212</text></svg>')


def test_a_drawing_with_named_parts_is_a_picture_of_its_own():
    """Two figures both call a letter glyph0-1, and a page has one of each
    id: in the page, the second would be spelt with the first one's."""
    a, b = (_shown({"image/svg+xml": _cairo(w)})[0].payload for w in "MZ")
    for out, word in ((a, "M"), (b, "Z")):
        src = re.search(r'<img [^>]*src="data:image/svg\+xml;base64,'
                        r'([^"]*)">', out)
        drawn = base64.b64decode(src[1]).decode("utf-8")
        assert f'd="{word}"' in drawn and "\u2212" in drawn
        assert drawn.startswith("<svg")      # no encoding it is not in
        assert "<svg" not in out
    # one without names goes in as it is, and so does one that is not whole
    plain = '<svg xmlns="http://www.w3.org/2000/svg"><path d="M"/></svg>'
    assert plain in _shown({"image/svg+xml": plain})[0].payload
    cut = _cairo("M").replace("</defs>", "")
    assert "<img" not in _shown({"image/svg+xml": cut})[0].payload
    # a script in one runs nowhere, whatever the picture is made of
    bad = _shown({"image/svg+xml": _cairo("M", "<script>x()</script>")})
    assert "x()" not in bad[0].payload and "<img" not in bad[0].payload


def test_an_outputs_stylesheet_is_for_that_output():
    """A page holds every output of every notebook that is open, and the
    app's own buttons."""
    css = ("@import url(x.css);body{color:red}td,th:is(.a,.b){x:y}"
           "@media print{h1{z:1}}#T_1 td{q:1}#other{w:1}"
           "@font-face{font-family:F}")
    out = _shown({"text/html": f"<style>{css}</style><p id='T_1'>a</p>"
                  "<link rel='stylesheet' href='//a.b/c.css'>"})[0].payload
    mark = re.search(r'<div class="rich ot-result" data-jvcss="(\w+)">',
                     out)[1]
    at = f'[data-jvcss="{mark}"]'
    assert (f"{at}{{color:red}}{at} td,{at} th:is(.a,.b){{x:y}}"
            f"@media print{{{at} h1{{z:1}}}}#T_1 td{{q:1}}{at} #other{{w:1}}"
            "@font-face{font-family:F}") in out
    assert "<link" not in out and "@import" not in out
    # pandas's own rules are for its table already
    own = ("<style scoped>.dataframe tbody tr th{x:y}</style>"
           '<table class="dataframe"><tr><td>1</td></tr></table>')
    assert "data-jvcss" not in _shown({"text/html": own})[0].payload


@pytest.mark.parametrize("html", [
    "<style>.container{width:100%}</style>",
    "<!-- set up -->\n", "<meta charset='utf-8'><title>t</title>"])
def test_an_output_with_nothing_to_look_at_is_none(html):
    assert _shown({"text/html": html, "text/plain": "<IPython.HTML>"}) == []


def test_a_cell_that_loads_a_script_is_code_not_a_plot():
    """plotly's init_notebook_mode and %%javascript leave a script behind,
    and nothing to look at"""
    nb = _nb_of([{"cell_type": "code", "source": "init()", "metadata": {},
                  "outputs": [{"output_type": "display_data", "data": {
                      "text/html": "<script>window.a=1</script>"}}]},
                 {"cell_type": "code", "source": "%%javascript\na()",
                  "metadata": {}, "outputs": [
                      {"output_type": "display_data", "data": {
                          "application/javascript": "a()",
                          "text/plain": "<IPython.Javascript>"}}]}])
    doc = parse_notebook(nb)
    assert [it.kind for it in doc.sections[0].items] == ["code", "code"]
    page = render_shell(doc, "nb")
    assert page.count('data-noout="1"') == 2
    assert "<div hidden" in page          # ...which still runs when it may
    assert "IPython.Javascript" not in page


def test_json_is_shown_as_json():
    out = _shown({"application/json": {"a": [1], "b": "<"},
                  "text/plain": "<IPython.core.display.JSON object>"})[0]
    assert out.ot == "dict" and "IPython" not in out.payload
    assert '{\n  "a": [\n    1\n  ],\n  "b": "<"\n}' in unescape(out.payload)


def test_two_cells_with_one_id_are_two_cells():
    """A cell copied as text, or two branches merged, leaves an id twice. A
    slide asks for its figure by that name."""
    def cell(n):
        return {"cell_type": "code", "id": "same", "source": f"t{n}",
                "metadata": {}, "outputs": [
                    {"output_type": "execute_result", "metadata": {},
                     "execution_count": 1, "data": {"text/plain": str(n)}}]}
    doc = parse_notebook(_nb_of([
        cell(1), cell(2), {"cell_type": "markdown", "id": "same",
                           "source": "words", "metadata": {}}]))
    anchors = [it.anchor for s in doc.sections for it in s.items]
    assert anchors[0] == "cell:same" and len(set(anchors)) == 3


def _box(kind, title, body):
    return (f'<div class="alert alert-{kind}"><p class="alert-h"><strong>'
            f'{title}</strong></p>{body}</div>')


@pytest.mark.parametrize("text, html", [
    ("A claim.[^a]\n\n[^a]: Seen *twice*.",
     '<p>A claim.<sup class="md-fn" title="Seen twice.">1</sup></p>'
     '<div class="md-fns"><p><sup>1</sup> Seen <em>twice</em>.</p></div>'),
    ("> [!WARNING]\n> Old data.",
     _box("warning", "Warning", "<p>Old data.</p>")),
    ("> [!note] Read this\n> First.",
     _box("info", "Read this", "<p>First.</p>")),
    ('::: {.callout-tip title="Try it"}\nRun it.\n:::',
     _box("success", "Try it", "<p>Run it.</p>")),
    (":::{note} Read this\nFirst.\n:::",
     _box("info", "Read this", "<p>First.</p>")),
    ("```{warning}\nMind *this*.\n```",
     _box("warning", "Warning", "<p>Mind <em>this</em>.</p>")),
    ('!!! note "Mind"\n    The step.\n\nAfter.',
     _box("info", "Mind", "<p>The step.</p>") + "<p>After.</p>"),
    ("!!! tip\n\n    - a\n    - b",
     _box("success", "Tip", "<ul><li>a</li><li>b</li></ul>")),
    (":::: {.columns}\n::: {.column}\nLeft\n:::\n::: {.column}\nRight\n:::\n"
     "::::", "<p>Left</p><p>Right</p>"),
    ("```math\nE = mc^2\n```", "<p>$$ E = mc^2 $$</p>"),
    ("```{math}\n:label: e\nE = mc^2\n```", "<p>$$ E = mc^2 $$</p>"),
    ("![A map](m.png){width=50%}", '<p><img src="m.png" alt="A map" '
     'style="width:50%" loading="lazy"></p>'),
    ("## Method {#sec-method .unnumbered}", "<h3>Method</h3>"),
    ("(methods)=\n## Method", "<h3>Method</h3>"),
])
def test_boxes_footnotes_and_what_goes_with_them(text, html):
    """as GitHub, Quarto, Jupyter Book and MkDocs write them"""
    assert md_to_html(text) == html


def test_what_looks_like_a_box_or_a_note_and_is_not():
    for text, html in [
            ("[^a] alone", "<p>[^a] alone</p>"),
            # a note that nothing points at is still there to read
            ("`[^a]`\n\n[^a]: x", "<p><code>[^a]</code></p>"
             '<div class="md-fns"><p><sup>a</sup> x</p></div>'),
            ("> see [!NOTE]", "<blockquote><p>see [!NOTE]</p></blockquote>"),
            ("a ::: b", "<p>a ::: b</p>"),
            ("!!!", "<p>!!!</p>")]:
        assert md_to_html(text) == html, text
    # a note's own way in is the sanitizer's, as any cell's is
    out = md_to_html("::: {.callout-note title='<img src=x onerror=f()>'}\n"
                     "<script>f()</script>\n:::\n\na[^1]\n\n"
                     "[^1]: <svg onload=f()>\" onmouseover=f() x=\"")
    assert "<script" not in out and "<svg" not in out
    assert not re.search(r"\son\w+=", re.sub(r'"[^"]*"|>[^<]*<', "", out)), out


def test_boxes_in_boxes_may_be_hundreds_deep():
    for text in ("> [!NOTE]\n" + "> " * 500 + "x", "::: note\n" * 500,
                 "- " * 600 + "x"):
        assert "x" in md_to_html(text) or ":::" in md_to_html(text)


def _rows(*cells):
    """What the outline calls each cell."""
    return [unescape(t) for t in re.findall(
        r'<span class="navitem-t">(.*?)</span>',
        render_nav(parse_notebook(_nb_of(list(cells)))))]


def _cell(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text}


def _code(text, *outputs):
    return {"cell_type": "code", "metadata": {}, "execution_count": 1,
            "source": text, "outputs": list(outputs)}


def test_the_outline_calls_a_note_by_its_first_words():
    assert _rows(
        _cell("We read the *ERA5* data[^1] of `z500`.\n\nThen more.\n\n"
              "[^1]: Here."),
        _cell("> [!NOTE]\n> Mind the units."),
        _cell("$$x = 1$$"), _cell("![A map of it](m.png)"), _cell("---"),
        _cell("- one\n- two"), _cell("| Model | Score |\n|---|---|\n| a | 1 |"),
        _cell("word " * 40)) == [
        "We read the ERA5 data of z500.", "Note: Mind the units.",
        "Equation", "A map of it", "Line", "one", "Model",
        ("word " * 18).strip() + "\u2026"]


def test_a_cell_with_nothing_to_read_makes_no_card():
    """a comment, a link's address, a gap: and the cells after them keep
    the names that slides know them by"""
    doc = parse_notebook(_nb_of([
        _cell("<!-- ask Ada -->"), _cell("[era5]: https://example.org"),
        _cell("<br>"), _cell("(fig-a)="), _cell("Words.")]))
    assert [(s.title, [(it.item_id, it.caption) for it in s.items])
            for s in doc.sections] == [("Overview", [("note-4", "Words.")])]


def test_a_label_stands_over_its_heading():
    """Jupyter Book names a heading on the line above it"""
    doc = parse_notebook(_nb_of([
        _cell("# Title"), _cell("(sec-method)=\n## Method\n\nWords."),
        _cell("(sec-more)="), _cell("## More")]))
    assert [(s.title, s.names) for s in doc.sections[1:]] == [
        ("Method", ["sec-method"]), ("More", ["sec-more"])]
    assert [it.caption for it in doc.sections[1].items] == ["Words."]


@pytest.mark.parametrize("source, title, caption, shown", [
    ('#| label: fig-a\n#| fig-cap: "Blocked days"\n#| echo: false\ndraw()',
     "draw()", "Blocked days", "draw()"),
    ("#| fig-cap:\n#|   - One map\n#|   - Another\n#| fig-width: 7\ndraw()",
     "draw()", "One map\nAnother", "draw()"),
    ("#| tbl-cap: Scores\n#| caption: Mine\ndraw()", "draw()", "Mine",
     "draw()"),
    ('#| title: "A plot"\ndraw()', "A plot", "", "draw()"),
    ("#| title: 'It''s' and \"so\"\ndraw()", "'It''s' and \"so\"", "",
     "draw()"),
    ("# ==========\n# Load the data\n# ==========\nload()",
     "Load the data", "", None),
    ("# %%\nload()", "load()", "", None),
    ("# ---- Load ----\nload()", "Load", "", None),
    ("#!/usr/bin/env python\n# -*- coding: utf-8 -*-\n# Load\nload()",
     "Load", "", None),
])
def test_what_stands_over_the_code(source, title, caption, shown):
    """Quarto's options go, and its caption is the card's; a ruled line is
    not a title"""
    item = parse_notebook(_nb_of([_code(source)])).sections[0].items[0]
    assert (item.title, item.caption) == (title, caption)
    assert item.steps[0].code == (source if shown is None else shown)


def test_raws_cells_are_named_by_the_cards_they_make():
    """Raw opens at the cell being read: two cells may make one card, and
    some make none"""
    doc = parse_notebook(_nb_of([
        _cell("# Title\n\nWords."), _cell("<!-- ask Ada -->"),
        _code("#| id: fig\n#| group: g\na()"), _code("#| group: g\nb()"),
        {**_code("c()"), "id": "c\"1"}, _code("#| display: hidden\nd()")]))
    cells = re.findall(r'<div class="rawcell \w+"(?: data-anchor="([^"]*)")?',
                       doc.raw_html)
    words, both, last = (it.anchor for s in doc.sections for it in s.items)
    assert [unescape(c) for c in cells] == [words, "", both, both, last, ""]
    assert (both, last) == ("fig", 'cell:c"1')
