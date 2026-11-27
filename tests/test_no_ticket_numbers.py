"""Source, tests and docs do not cite ticket numbers.

A comment says what the code does and why. Which ticket a change came from
belongs in the commit message, where it does not go stale.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRS = ("src", "tests", "tools", "windows", "deploy", ".github")
SUFFIXES = {".py", ".js", ".css", ".html", ".md", ".toml", ".yml", ".json",
            ".in", ".cff", ".bat"}
#: T123 or T1234, but not the time in 2026-01-02T09:00
TICKET = re.compile(r"\bT\d{3,4}\b(?!:\d\d)")


def _files():
    for path in sorted(ROOT.iterdir()):
        if path.is_file() and path.suffix in SUFFIXES:
            yield path
    for name in DIRS:
        for path in sorted((ROOT / name).rglob("*")):
            if path.is_file() and path.suffix in SUFFIXES \
                    and "__pycache__" not in path.parts:
                yield path


def test_no_file_cites_a_ticket_number():
    found = []
    for path in _files():
        if path == Path(__file__).resolve():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for n, line in enumerate(text.split("\n"), 1):
            m = TICKET.search(line)
            if m:
                found.append(f"{path.relative_to(ROOT).as_posix()}:{n}: "
                             f"{m.group(0)}")
    assert not found, "ticket numbers in: " + ", ".join(found[:20])
