"""R, Julia and the other languages a notebook's cells are written in.

They are read by their tokens (notebook/languages.py): enough to colour
them, to take a plot's own title, to say what a cell does, and to follow a
name from the cell that makes it to the figure drawn from it.
"""

from __future__ import annotations

import html
import json
import re

import pytest

from junoview.notebook.languages import (
    cell_language,
    code_kinds,
    code_names,
    code_tokens,
    plot_title,
)
from junoview.notebook.parser import parse_notebook
from junoview.notebook.sources import doc_from_bytes, doc_from_text
from junoview.render.highlight import highlight_code, highlight_python
from junoview.render.page import render_shell

R = '''# First rows
library(tidyverse); library("ggplot2")
cars <- mtcars |> mutate(heavy = wt > 3)
mean_by <- function(df, col, na.rm = TRUE) {
  out <- df %>% group_by({{ col }})   # a comment
  other_thing(out)
}
names(cars) <- toupper(names(cars))
parts$new <- big_table[1:3, "a 'quoted' b"]
summary(fit) -> s
for (i in 1:10) { total <- total + i }
if (flag) {
  y <- 2
}
'''
JULIA = '''using Plots, DataFrames: f
#= how far
   it goes =#
function walk(n::Int; step=0.5)
    x = zeros(n)
    x[1] = step * randn()
    return x'
end
half(q) = q / 2
a, b = walk(10)', other
df[!, :col] = values_of
push!(rows, a)
y = [g(k) for k in keys_of if k != 2]
println("total $tot")
m = map(z -> z + w, a)
w += 1
'''


def _spans(markup: str, kind: str) -> list[str]:
    return [html.unescape(t) for t in re.findall(
        rf'<span class="{kind}">(.*?)</span>', markup, re.S)]


@pytest.mark.parametrize("lang", ["r", "julia", "matlab", "bash", "sql",
                                  "javascript", "fortran"])
def test_the_pieces_add_back_up_to_the_code(lang):
    for code in (R, JULIA, "", "\n\n", "'", '"open', "#= open", "`", "%{ a",
                 "a'b'c''", "x'*y' + 1.e3 .5 1..2 0x1F", "r\"(a\n)\" ${x} $(",
                 "é <- 'ü'; \u2028 x!= y", "/* open", "@", "$"):
        assert "".join(t for _, t in code_tokens(code, lang)) == code
        shown = re.sub(r"<[^>]*>", "", highlight_code(code, lang))
        assert html.unescape(shown) == code


def test_each_language_is_coloured_by_its_own_words():
    r = highlight_code(R, "r")
    assert {"function", "TRUE", "for", "in", "if"} == set(_spans(r, "kw"))
    assert _spans(r, "co") == ["# First rows", "# a comment"]
    assert _spans(r, "st") == ['"ggplot2"', "\"a 'quoted' b\""]
    j = highlight_code(JULIA, "julia")
    assert "#= how far\n   it goes =#" in _spans(j, "co")
    # a transpose is no string, and takes nothing after it along
    assert _spans(j, "st") == ['"total $tot"']
    sh = highlight_code('for f in *.csv; do echo "$f" ${f#a}; done # all',
                        "bash")
    assert _spans(sh, "kw") == ["for", "in", "do", "done"]
    assert _spans(sh, "st") == ['"$f"', "${f#a}"]
    assert _spans(sh, "co") == ["# all"]
    sql = highlight_code("SELECT a from t -- x", "sql")
    assert _spans(sql, "kw") == ["SELECT", "from"]
    # one that is not known is left as it is
    assert highlight_code("a < 1 # x", "fortran") == "a &lt; 1 # x"


def test_python_is_coloured_as_ever_and_a_magic_says_its_language():
    py = "%%time\nimport os  # a\nprint('x')"
    assert highlight_code(py) == highlight_python(py)
    sh = highlight_code("%%bash\nif true; then ls; fi")
    assert sh.startswith("%%bash\n") and _spans(sh, "kw") \
        == ["if", "then", "fi"]
    assert cell_language("%%R -i df\nx <- 1") == ("r", 10)
    assert cell_language("%%timeit\nx = 1") == ("", 0)
    assert cell_language("%%R\nx", "julia") == ("julia", 0)


def test_the_names_a_cell_makes_reads_and_changes():
    made, read, changed = code_names(R, "r")
    assert made == [("tidyverse", "module"), ("ggplot2", "module"),
                    ("cars", "value"), ("mean_by", "function"),
                    ("s", "value"), ("total", "value"), ("y", "number")]
    assert {"mtcars", "big_table", "fit", "total", "flag"} <= read
    # a function's arguments and its own names, an argument's name, a
    # column and a loop's are not the notebook's
    assert not read & {"df", "col", "na.rm", "out", "heavy", "new", "i",
                       "cars"}
    assert changed == {"cars", "parts"}

    made, read, changed = code_names(JULIA, "julia")
    assert made == [("Plots", "module"), ("DataFrames", "module"),
                    ("walk", "function"), ("half", "function"),
                    ("a", "value"), ("b", "value"), ("y", "list"),
                    ("m", "map()"), ("w", "number")]
    assert {"other", "values_of", "rows", "keys_of", "g", "tot", "w"} <= read
    assert not read & {"n", "x", "step", "q", "k", "z", "col", "a", "walk"}
    assert changed == {"df", "rows"}
    assert code_names("x = 1", "fortran") == ([], set(), set())


@pytest.mark.parametrize("code, lang, title", [
    ("ggplot(d) + labs(title = 'Cars', x = 'W')", "r", "Cars"),
    ("ggplot(d) + ggtitle(\"Cars\") + guides(colour = guide_legend("
     "title = 'Cyl'))", "r", "Cars"),
    ("hist(x, main = \"Counts\")", "r", "Counts"),
    ("ggtitle('A'); ggtitle('B')", "r", ""),
    ("ggtitle(paste('A', b))", "r", ""),
    ("# title = 'Not this'\nplot(x)", "r", ""),
    ("plot(walk(9)', title=\"A walk\", lw=2)", "julia", "A walk"),
    ("title!(\"Up to $n\")", "julia", ""),
    ("plot(x, y); title('Waves')", "matlab", "Waves"),
])
def test_a_plot_is_called_what_it_calls_itself(code, lang, title):
    assert plot_title(code, lang) == title


@pytest.mark.parametrize("code, lang, kinds", [
    ("library(dplyr)\noptions(digits = 3)", "r", ["imports", "settings"]),
    ("library(dplyr)", "r", ["imports"]),
    ("using CSV\nx = f(2)", "julia", ["imports", "code"]),
    ("f <- function(x) {\n  x\n}", "r", ["function"]),
    ("d <- read_csv('a.csv')\nggplot(d)", "r", ["data", "plotting"]),
    ("df = CSV.read(\"a\", DataFrame)", "julia", ["data"]),
    ("# only words", "r", ["comments"]),
    ("x <- 2", "r", ["code"]),
])
def test_what_a_cell_does(code, lang, kinds):
    assert code_kinds(code, lang) == kinds


def _code(cid, src, *outs):
    return {"cell_type": "code", "id": cid, "metadata": {},
            "execution_count": 1, "source": src, "outputs": list(outs)}


PLOT = {"output_type": "display_data", "metadata": {}, "data": {
    "image/png": "iVBORw0KGgo=", "text/plain": "plot without title"}}


def _nb(language: str, *cells: dict) -> dict:
    return {"nbformat": 4, "nbformat_minor": 5, "cells": list(cells),
            "metadata": {"kernelspec": {"name": "k", "language": language}}}


def test_an_r_notebook_from_its_data_to_its_figure():
    doc = parse_notebook(_nb(
        "R", _code("a", "library(ggplot2)"),
        _code("b", "#' The cars\ncars <- read.csv('cars.csv')"),
        _code("c", "other <- 3"),
        _code("d", "shrink <- function(d) {\n  d[1:3, ]\n}"),
        _code("e", "cars$heavy <- cars$wt > 3"),
        _code("f", "ggplot(shrink(cars)) + labs(title = 'Heavy cars')",
              PLOT)))
    items = {it.anchor: it for s in doc.sections for it in s.items}
    fig = items["cell:f"]
    assert fig.title == "Heavy cars" and fig.labelled
    assert fig.chain == ["cell:b", "cell:d", "cell:e"]
    assert items["cell:b"].title == "The cars"
    assert items["cell:d"].title == "shrink()"
    assert items["cell:a"].code_kinds == ["imports"]
    kept = {v.name: (v.type_label, [s.role for s in v.sites])
            for v in doc.variables}
    assert kept["cars"] == ("DataFrame", ["defined", "used", "used"])
    assert kept["shrink"] == ("function", ["defined", "used"])
    shell = render_shell(doc)
    assert '<span class="kw">function</span>' in shell
    # the raw view too, which is not made from the cards
    assert '<span class="kw">function</span>' in doc.raw_html


def test_a_julia_table_is_a_table_like_any_other():
    table = ('<div><div style = "float: left;"><span>2x1 DataFrame</span>'
             '</div></div><div class = "data-frame"><table class = '
             '"data-frame"><tr><td>1</td></tr></table></div>')
    doc = parse_notebook(_nb("julia", _code("a", "df", {
        "output_type": "execute_result", "execution_count": 1,
        "metadata": {}, "data": {"text/html": table}})))
    assert doc.sections[0].items[0].outputs[0].ot == "dataframe"


def test_a_cell_magic_does_not_hide_the_comment_under_it():
    nb = _nb("python", _code("a", "%%time\n# Fit the model\nfit()"),
             _code("b", "%%bash\n# Fetch the data\nwget x"))
    items = [it for s in doc_from_bytes("n.ipynb", json.dumps(nb).encode())
             .sections for it in s.items]
    assert [it.title for it in items] == ["Fit the model", "Fetch the data"]


def test_a_fence_is_coloured_as_what_it_says_it_is():
    doc = doc_from_text("a.md", "```bash\nif x; then y; fi\n```\n\n"
                        "```\nif x: print(1)\n```\n\n```python\nif x: y\n```")
    steps = [s for sec in doc.sections for it in sec.items for s in it.steps]
    assert [s.lang for s in steps] == ["bash", "text", ""]
    shell = render_shell(doc)
    assert '<span class="kw">then</span>' in shell
    assert "if x: print(1)</code>" in shell       # output, or a shell's words
