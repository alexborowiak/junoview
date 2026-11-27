"""A JS engine's output is read back as UTF-8, on every machine.

node and Electron write stdout as UTF-8. ``subprocess.run(text=True)``
without an ``encoding`` decodes it with the locale's codec instead, which
is UTF-8 on Linux (so CI is green) and cp1252 on Windows. Four tests
written in a cloud session passed CI and failed on the Windows laptop: an
em dash came back as mojibake, and one ``\\u201d`` killed the reader
thread so ``stdout`` was None. Every run that hands the engine its
``env`` names the encoding.
"""

from __future__ import annotations

import ast
from pathlib import Path

TESTS = Path(__file__).resolve().parent


def _unpinned_runs(path: Path) -> list[int]:
    lines = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "run"):
            continue
        kw = {k.arg: k.value for k in node.keywords if k.arg}
        text = kw.get("text")
        if (isinstance(text, ast.Constant) and text.value is True
                and "env" in kw and "encoding" not in kw):
            lines.append(node.lineno)
    return lines


def test_every_js_engine_run_names_its_encoding():
    bad = [f"{p.name}:{n}" for p in sorted(TESTS.glob("*.py"))
           for n in _unpinned_runs(p)]
    assert not bad, (
        'add encoding="utf-8" to these subprocess.run calls: '
        + ", ".join(bad))
