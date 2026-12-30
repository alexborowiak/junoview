"""An equation as the words it reads as (texPlain): the name of a slide, a
step in a list, a run of text in a .pptx."""

from __future__ import annotations

import json

import pytest

from helpers_chart_steps import node
from helpers_js import js_engine, lift_var
from junoview import assets

pytestmark = [
    pytest.mark.quick,
    pytest.mark.skipif(js_engine() is None, reason="needs Node"),
]

SAID = {
    r"a x^2 + b x": "a x² + b x",
    # a fraction, with the brackets it cannot be read without
    r"\frac{a}{b}": "a/b",
    r"x^2 + \frac{b}{a}x = -\frac{c}{a}": "x² + b/a x = -c/a",
    r"\frac{-b \pm \sqrt{b^2 - 4ac}}{2a}": "(-b ± √(b² - 4ac))/(2a)",
    r"\frac{a + b}{c^2}": "(a + b)/c²",
    r"\frac{x^3}{3!} + \frac{1}{10}": "x³/3! + 1/10",
    r"\frac{d}{dx}x^2": "d/dx x²",
    r"\frac{1}{\frac{1}{x}}": "1/(1/x)",
    # a colour says nothing
    r"\textcolor{accent}{a x^2} + b": "a x² + b",
    r"{\color{red} x} + \boxed{y}": " x + y",
    r"a\phantom{+ b}": "a",
    # a brace: what it is under, and then its name
    r"\underbrace{a x^2}_{\text{this}}+\underbrace{b x}_{\text{and this}}":
        "a x² (this) +b x (and this) ",
    r"\overbrace{a}^n": "a (n) ",
    r"\underbrace{a} + b": "a + b",
    # a matrix, row by row
    r"R = \begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix}":
        "R = (1, 0; 0, 1)",
    r"\begin{vmatrix} a & b \\ c & d \\ \end{vmatrix} = 0":
        "|a, b; c, d| = 0",
    r"\begin{aligned} x &= 1 \\ y &= 2 \end{aligned}": " x = 1   y = 2 ",
    # a line's label and its missing number say nothing
    r"x = 1\label{eq:one}": "x = 1",
    r"\begin{align} a &= b \label{eq:a} \\ c \nonumber \end{align}":
        " a = b    c  ",
    # half written, as it is typed
    r"\underbrace": "",
    r"\begin{pmatrix} 1 & 2": " 1  2",
    r"\begin": "",
}


def test_an_equation_reads_as_words() -> None:
    js = assets.deck_js()
    # (the braces it looks for are in quotes: cut by its neighbours)
    fns = js[js.index("  function texGroup(src){"):
             js.index("  /* Which dollars are maths.")]
    src = "\n".join([lift_var(js, v) for v in
                     ("TEX_CHAR", "TEX_SUP", "TEX_SUB")] + [
        fns, f"console.log(JSON.stringify({json.dumps(list(SAID))}"
             ".map(texPlain)));"])
    r = node(src)
    assert r.returncode == 0, r.stderr[:2000]
    got = json.loads(r.stdout)
    assert dict(zip(SAID, got, strict=True)) == SAID
