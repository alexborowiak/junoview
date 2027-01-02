"""The browser suites wait for what they say they wait for.

Playwright's ``wait_for_function`` takes a promise for something true, so an
async condition is over before it was asked: ``until`` (decks_browser_helpers)
asks it again and again. It calls a function that its words come to, so
"SemApp.deckFolderOpen" presses what it should wait for. And it has its
argument by name alone.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

TESTS = Path(__file__).parent


def _waits():
    for p in sorted(TESTS.glob("*.py")):
        src = p.read_text(encoding="utf-8")
        if "wait_for_function" not in src or p.name == Path(__file__).name:
            continue
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
                    and n.func.attr == "wait_for_function" and n.args:
                yield f"{p.name}:{n.lineno}", n, _words(n.args[0])


def _words(node) -> str:
    """The text of a string, its first part where it is put together."""
    while isinstance(node, (ast.BinOp, ast.JoinedStr, ast.Call)):
        node = (node.left if isinstance(node, ast.BinOp)
                else node.values[0] if isinstance(node, ast.JoinedStr)
                else node.func)
        if isinstance(node, ast.Attribute):
            node = node.value
    return str(node.value) if isinstance(node, ast.Constant) else ""


def test_an_async_condition_is_asked_again():
    bad = [at for at, _n, js in _waits() if re.match(r"\s*async\b", js)]
    assert not bad, f"over at once; use until(): {bad}"


def test_a_function_is_not_called_for_waiting():
    bad = [at for at, _n, js in _waits()
           if re.fullmatch(r"\s*(window\.)?SemApp\.\w+\s*", js)]
    assert not bad, f"write !! before the name: {bad}"


def test_the_argument_is_given_by_name():
    bad = [at for at, n, _js in _waits() if len(n.args) > 1]
    assert not bad, f"write arg=: {bad}"
