"""No two top-level declarations in the deck IIFE share a name.

`assets/js/deck/` is one IIFE split across the files DECK_PARTS names, so
every `function foo(){}` and `var foo` written at the top level of any part
is the same binding. Two parts declaring the same name is not shadowing: the
later one wins outright, for everybody.

For example, if 35-arranging.js declares `function flipSel(axis)` and
45-images.js (concatenated after it) declares `var flipSel=-1`, `flipSel` is
the number -1 by the time any handler runs. Choosing a flip from the Arrange
menu then throws `TypeError: flipSel is not a function`, which aborts the
menu handler and leaves the menu closed with nothing happening. A substring
test such as `"function flipSel(axis){" in out` stays green throughout.

A duplicate declaration that nothing reads is also wrong: it says something
untrue to a reader, and there should be one list (STYLE_FIELDS, for example).

This test is a general guard rather than more substring assertions, because a
substring test cannot see two declarations disagreeing.
"""

from __future__ import annotations

import collections
import re

from junoview import assets

# the house convention: IIFE top level is indented exactly two spaces
_FN = re.compile(r"^  function ([A-Za-z_$][\w$]*)\s*\(")
_VAR = re.compile(r"^  var\s+(.*)$")


def _split_top_level(body: str) -> list[str]:
    """Split a `var a=1,b=2` list on the commas that are not nested."""
    out, cur, depth = [], "", 0
    for ch in body:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return out


def _declarations(src: str):
    """{name: [line, ...]} for top-level functions and for top-level vars."""
    fns = collections.defaultdict(list)
    variables = collections.defaultdict(list)
    for n, line in enumerate(src.split("\n"), 1):
        m = _FN.match(line)
        if m:
            fns[m.group(1)].append(n)
            continue
        m = _VAR.match(line)
        if not m:
            continue
        for piece in _split_top_level(m.group(1)):
            name = piece.split("=")[0].strip().rstrip(";").strip()
            if re.fullmatch(r"[A-Za-z_$][\w$]*", name or ""):
                variables[name].append(n)
    return fns, variables


def _report(src: str, label: str) -> list[str]:
    fns, variables = _declarations(src)
    bad = []
    for name in sorted(set(fns) & set(variables)):
        bad.append(
            f"{label}: '{name}' is a function (line {fns[name]}) AND a var "
            f"(line {variables[name]}) at the top level of one IIFE -- the "
            f"var wins and every call to the function throws")
    for name, lines in sorted(fns.items()):
        if len(lines) > 1:
            bad.append(f"{label}: function '{name}' declared at {lines}")
    for name, lines in sorted(variables.items()):
        if len(lines) > 1:
            bad.append(f"{label}: var '{name}' declared at {lines}")
    return bad


def test_the_deck_iife_declares_each_name_once():
    bad = _report(assets.deck_js(), "deck")
    assert not bad, "\n".join(bad)


def test_app_js_declares_each_name_once():
    """app.js is one IIFE too, by the same rule."""
    bad = _report(assets.app_js(), "app.js")
    assert not bad, "\n".join(bad)


def test_the_scan_would_actually_catch_it():
    """A guard that cannot fail is not a guard. Feed it the exact shape
    the bug had and check it reports it."""
    bad = _report(
        "  function flipSel(axis){\n"
        "    return axis;\n"
        "  }\n"
        "  var flipSel=-1;\n",
        "fixture")
    assert len(bad) == 1
    assert "'flipSel' is a function" in bad[0]
    assert "the var wins" in bad[0]


def test_flip_left_to_right_reaches_the_verb():
    """The specific repair, pinned: the Arrange menu's caller and the
    function it means are the same name, and the flip-book pane's index
    is a different one."""
    deck = assets.deck_js()
    assert "  function flipSel(axis){" in deck
    # the flips are one menu's rows alone, so its caller is the one that has
    # to reach the verb
    assert "    function(v){flipSel(v.slice(2));}," in deck
    assert "  var flipPaneIdx=-1,flipDrag=-1;" in deck
    assert "  var flipSel=" not in deck
    # flipSelIdx() is a different, longer name and must not have been
    # caught by the rename
    assert "  function flipSelIdx(){" in deck
