"""Numbered and nested lists in markdown cells.

These pin the CommonMark rules the renderer follows: where a list may start
(including under an introducing sentence), how it nests, what continues an
item, and that a line which merely begins with a number stays prose.
"""

from __future__ import annotations

from junoview.render.items import render_raw_md
from junoview.render.markdown import md_to_html


def test_a_numbered_list_is_an_ol():
    assert md_to_html("1. one\n2. two\n3. three") \
        == "<ol><li>one</li><li>two</li><li>three</li></ol>"
    # `1)` is the other spelling of the marker
    assert md_to_html("1) one\n2) two") \
        == "<ol><li>one</li><li>two</li></ol>"


def test_a_numbered_list_keeps_its_first_number():
    """`<ol start>`: a list split by a blank line counts on rather than
    starting again from 1."""
    assert md_to_html("3. three\n4. four") \
        == '<ol start="3"><li>three</li><li>four</li></ol>'
    assert md_to_html("1. a\n2. b\n\n3. c") == (
        '<ol><li>a</li><li>b</li></ol><ol start="3"><li>c</li></ol>')


def test_a_list_may_start_under_its_sentence():
    """No blank line needed between a sentence and the list it opens --
    bulleted or numbered from 1. A line that merely starts with another
    number under a paragraph line is still that paragraph's."""
    assert md_to_html("Every section shows:\n1. a\n2. b") \
        == "<p>Every section shows:</p><ol><li>a</li><li>b</li></ol>"
    assert md_to_html("Intro:\n- a\n- b") \
        == "<p>Intro:</p><ul><li>a</li><li>b</li></ul>"
    assert md_to_html("The year was\n1984. A good year") \
        == "<p>The year was<br>1984. A good year</p>"


def test_lists_nest_by_indentation():
    assert md_to_html("1. step\n   - detail\n   - more\n2. next") == (
        "<ol><li>step<ul><li>detail</li><li>more</li></ul></li>"
        "<li>next</li></ol>")
    assert md_to_html("- a\n  - b\n    - c\n- d") == (
        "<ul><li>a<ul><li>b<ul><li>c</li></ul></li></ul></li>"
        "<li>d</li></ul>")
    # one space is not enough to nest: a sibling
    assert md_to_html("- a\n - b") == "<ul><li>a</li><li>b</li></ul>"
    # the other kind of marker at the same depth is a new list
    assert md_to_html("- a\n1. b") \
        == "<ul><li>a</li></ul><ol><li>b</li></ol>"


def test_a_line_that_is_no_item_continues_the_item_above():
    assert md_to_html("- a\ncontinued\n- b") \
        == "<ul><li>a<br>continued</li><li>b</li></ul>"


def test_items_get_inline_markdown_and_escaping():
    h = md_to_html("1. **What goes in.** one model (`EXAMPLE_MODEL`)\n"
                   "2. $\\bar{z}_d$ and <script>x</script>")
    assert "<li><strong>What goes in.</strong> one model " \
        "(<code>EXAMPLE_MODEL</code>)</li>" in h
    assert "<li>$\\bar{z}_d$ and &lt;script&gt;x&lt;/script&gt;</li>" in h


def test_a_numbered_list_under_raw_html_is_a_list_too():
    """The rule bullets already had: <b>Title</b> straight above the
    list leaves the list a list."""
    assert md_to_html("<b>Steps</b>\n1. one\n2. two") \
        == "<p><b>Steps</b></p><ol><li>one</li><li>two</li></ol>"


def test_a_numbered_line_ends_a_table_only_from_1():
    """marked's rule for a table's rows: a list interrupts them, and a
    numbered one only from 1, so `2. ...` is a row."""
    h = md_to_html("| a | b |\n|---|---|\n2. still a row\n1. a list")
    assert "<td>2. still a row</td>" in h
    assert h.endswith("</table></div><ol><li>a list</li></ol>")


def test_the_owners_plot_03a_list_renders():
    """The first cell of plot_03a_mean_and_signal_to_noise.ipynb
    (alexborowiak/ExtAnt-initial), whose four figures are a numbered
    list -- in the note and in the raw view."""
    src = ("Every section shows its result in the same four figures:\n\n"
           "1. **What goes in.** The quantities the result is made from.\n"
           "2. **One model.** The parts and the result.\n"
           "3. **Every model.** The result for every model (rows).\n"
           "4. **How many models.** The multi-model median.\n\n"
           "This notebook:")
    h = md_to_html(src)
    assert h.count("<li>") == 4 and "<br>2." not in h
    assert "<ol><li><strong>What goes in.</strong>" in h
    assert render_raw_md("# plot_03a\n" + src).count("<li>") == 4
