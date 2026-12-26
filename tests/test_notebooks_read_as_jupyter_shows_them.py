"""A notebook's words and stored outputs, read the way Jupyter shows them."""

from __future__ import annotations

import pytest

from junoview.notebook.outputs import render_outputs
from junoview.notebook.parser import parse_notebook
from junoview.notebook.sources import doc_from_bytes, doc_from_text
from junoview.render.markdown import md_to_html, md_words
from junoview.render.page import render_html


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


def test_no_new_way_in_for_a_script():
    for bad in ("[a](javascript:alert(1))", "<javascript:alert(1)>",
                "<a href='javascript:alert(1)'>x</a>",
                "<span onclick='alert(1)'>x</span>",
                "[a][1]\n\n[1]: javascript:alert(1)",
                "![a](data:text/html,x)"):
        out = md_to_html(bad)
        assert 'href="javascript' not in out and "<span onclick" not in out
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
