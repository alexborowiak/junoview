"""A notebook's words and stored outputs, read the way Jupyter shows them."""

from __future__ import annotations

import copy
import json
import warnings

import pytest

from junoview.notebook.outputs import render_outputs
from junoview.notebook.parser import parse_notebook
from junoview.notebook.sources import doc_from_bytes, doc_from_text
from junoview.render.markdown import md_to_html, md_words
from junoview.render.page import render_html, render_shell


@pytest.mark.parametrize("text, html", [
    ("> one\n> two", "<blockquote><p>one<br>two</p></blockquote>"),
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


def _parts(value, path=()):
    """The place of every part of a notebook's JSON."""
    held = (value.items() if isinstance(value, dict)
            else enumerate(value) if isinstance(value, list) else ())
    for k, v in held:
        yield (*path, k)
        yield from _parts(v, (*path, k))


@pytest.mark.parametrize("nb", [NEW, OLD], ids=["now", "old"])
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
    for text in (whole[:90], "", "<html></html>"):
        with pytest.raises(json.JSONDecodeError):
            doc_from_bytes("n.ipynb", text.encode())


def test_quotes_in_quotes_may_be_hundreds_deep():
    assert md_to_html(">> a\n>> b") == (
        "<blockquote><blockquote><p>a<br>b</p></blockquote></blockquote>")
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
