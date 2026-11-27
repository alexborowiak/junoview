"""GitHub-style pipe tables in markdown cells.

These pin the GFM rules the renderer follows: alignment from the delimiter
row, escaped pipes, optional outer pipes, short and long rows. A line that
merely contains a pipe is still a paragraph. Cell text goes through the same
escaping and inline rules as the rest of a note.
"""

from __future__ import annotations

from junoview.render.items import render_raw_md
from junoview.render.markdown import md_to_html
from junoview.render.maths import has_math


def test_the_delimiter_row_sets_each_columns_alignment():
    """`:---` left, `:---:` centre, `---:` right, `---` the default --
    as an inline style, which the note's own `text-align:left` cannot
    override the way it would an `align` attribute."""
    h = md_to_html("| L | C | R | D |\n"
                   "|:---|:---:|---:|---|\n"
                   "| 1 | 2 | 3 | 4 |")
    assert h == (
        '<div class="md-table"><table><thead><tr>'
        '<th style="text-align:left">L</th>'
        '<th style="text-align:center">C</th>'
        '<th style="text-align:right">R</th>'
        '<th>D</th></tr></thead><tbody><tr>'
        '<td style="text-align:left">1</td>'
        '<td style="text-align:center">2</td>'
        '<td style="text-align:right">3</td>'
        '<td>4</td></tr></tbody></table></div>')


def test_an_escaped_pipe_stays_in_its_cell():
    r"""`\|` is a pipe inside the cell, not a column break; `\\|` escapes the
    backslash and still splits, as in marked, which draws Jupyter's tables."""
    h = md_to_html("| Result | Test |\n|---|---|\n"
                   r"| \|S/N\|: how far apart | none |")
    assert "<td>|S/N|: how far apart</td><td>none</td>" in h
    assert "\\|" not in h
    h2 = md_to_html("| a | b |\n|---|---|\n" r"| x \\| y |")
    assert "<td>x \\\\</td><td>y</td>" in h2
    # inside code too: the escape is what keeps a pipe out of the split
    h3 = md_to_html("| op |\n|---|\n" r"| `a \| b` |")
    assert "<td><code>a | b</code></td>" in h3


def test_a_table_needs_no_leading_or_trailing_pipes():
    h = md_to_html("Name | Value\n--- | ---:\nalpha | 0.05\nbeta | 2")
    assert h.startswith('<div class="md-table"><table><thead>')
    assert '<th>Name</th><th style="text-align:right">Value</th>' in h
    assert '<td>alpha</td><td style="text-align:right">0.05</td>' in h
    assert h.count("<tr>") == 3 and "|" not in h


def test_a_line_with_pipes_that_is_no_table_is_left_alone():
    """A pipe alone makes no table: it takes a delimiter row under a
    header with the same number of cells."""
    assert md_to_html("x | y and z") == "<p>x | y and z</p>"
    assert md_to_html("a | b\nc | d") == "<p>a | b<br>c | d</p>"
    # the counts disagree
    assert md_to_html("a | b | c\n--- | ---") \
        == "<p>a | b | c<br>--- | ---</p>"
    # not a delimiter row: something other than dashes and colons
    assert "<table" not in md_to_html("| a | b |\n|---|-x-|")
    # `a` over `---` is a setext heading in GFM, never a one-cell table
    assert md_to_html("a\n---") == "<p>a<br>---</p>"
    assert "<table" not in md_to_html("ratio = 1 | 2\n\n---")


def test_rows_are_squared_to_the_header():
    """A short row gets empty cells, a long one loses its extras, a table
    with no body rows has no <tbody>."""
    h = md_to_html("| a | b |\n|---|---|\n| 1 |\n| 1 | 2 | 3 |")
    assert "<tr><td>1</td><td></td></tr>" in h
    assert "<tr><td>1</td><td>2</td></tr>" in h and ">3<" not in h
    assert "<tbody>" not in md_to_html("| a |\n|---|")


def test_cells_get_the_notes_inline_markdown_and_escaping():
    """Code, bold, italic, links and maths read the way they do in a
    paragraph; raw HTML in a cell is text, and an unsafe link stays its
    own source, exactly as outside a table."""
    h = md_to_html(
        "| a | b |\n|---|---|\n"
        "| `EXAMPLE_MODEL` | **What goes in.** |\n"
        "| *SAM Phases* | [calc_02](calc_02.ipynb) |\n"
        "| $\\bar{z}_t$ | <script>alert(1)</script> |\n"
        "| [x](javascript:alert(1)) | 1 < 2 & 3 |")
    assert "<td><code>EXAMPLE_MODEL</code></td>" in h
    assert "<td><strong>What goes in.</strong></td>" in h
    assert "<td><em>SAM Phases</em></td>" in h
    assert '<td><a href="calc_02.ipynb">calc_02</a></td>' in h
    assert "<td>$\\bar{z}_t$</td>" in h and has_math(h)
    assert "<script" not in h and "&lt;script&gt;" in h
    assert "javascript" not in h.replace(
        "[x](javascript:alert(1))", "")
    assert "<td>1 &lt; 2 &amp; 3</td>" in h


def test_a_table_can_follow_prose_and_ends_at_a_list():
    """The line straight above the delimiter row is the header, so a
    table needs no blank line after the sentence that introduces it. Its
    rows run to the end of the paragraph, as in GFM, unless a list
    starts."""
    h = md_to_html("This notebook:\n| S | R |\n|---|---|\n| 1 | mean |\n"
                   "- a point\n- another")
    assert h.startswith("<p>This notebook:</p><div class=\"md-table\">")
    assert h.endswith("</table></div><ul><li>a point</li>"
                      "<li>another</li></ul>")
    assert md_to_html("| a |\n|---|\n| 1 |\nmore").count("<tr>") == 3


def test_the_owners_plot_03a_tables_render():
    """The first cell of plot_03a_mean_and_signal_to_noise.ipynb
    (alexborowiak/ExtAnt-initial), the case that found this: both its
    tables, under a heading and between paragraphs."""
    src = (
        "The figures are in four notebooks:\n\n"
        "| Notebook | Sections |\n|---|---|\n"
        "| plot_03a | 1. Mean change; 2. Signal to noise |\n"
        "| plot_03b | 3. Quantile response; 4. Change in width |\n\n"
        "This notebook:\n\n"
        "| Section | Result | Test |\n|---|---|---|\n"
        "| 1. Mean change | final 21 years | hist-nat bootstrap |\n"
        r"| 2. Signal to noise | \|S/N\|: how far apart | none |" "\n\n"
        "The sections keep one numbering.")
    h = md_to_html(src)
    assert h.count('<div class="md-table"><table>') == 2
    assert "|---|" not in h and "| Notebook" not in h
    assert "<th>Notebook</th><th>Sections</th>" in h
    assert "<td>|S/N|: how far apart</td>" in h
    assert h.endswith("<p>The sections keep one numbering.</p>")
    # the raw view's markdown cell draws the same table
    raw = render_raw_md("# plot_03a\n" + src)
    assert raw.count('<div class="md-table"><table>') == 2


def test_a_wide_table_scrolls_in_its_own_box(out):
    """Wider than the column, the table scrolls inside .md-table, never
    the page; the raw view's cells share the note's table rules."""
    assert ".md-table{max-width:100%;overflow-x:auto;" in out
    assert ".note table,.rawmd table{border-collapse:collapse;" in out
    assert "body:not(.light) .rawmd th,body:not(.light) .rawmd td{" in out
