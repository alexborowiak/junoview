"""Every control the app ships is still there.

Features have gone missing in passing: a block of markup rewritten, a
menu rebuilt without one of its rows. This test keeps a list of what the
frontend offers, in ``tests/features.txt``, and fails when an entry is no
longer in the assets:

- ``id`` lines are element ids written in the HTML templates and scripts
  (buttons, menus, panes, inputs), and the ids given to ``cmMenu`` and
  ``cmList``, which make a menu;
- ``door`` lines are an icon and its words as the scripts build them
  (``bic('upload'),'Add files here'``), which is how a menu row or a
  button made in code looks.

A failure asks "did I mean to take this away?". If yes, delete its line
from ``tests/features.txt`` in the same commit and say so in the message.
A renamed control is a deletion plus an addition: change its line. New
controls need not be added by hand; run this file as a script to append
whatever is new (it never removes a line).

It reads files only, so it runs in a second: it is in the quick tier
(``pytest -m quick``, listed in conftest.py).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src" / "junoview" / "assets"
LIST = Path(__file__).with_name("features.txt")

_ID = re.compile(
    r"""(?:\bid\s*=\s*\\?["']|\.id\s*=\s*["']|\bcm(?:Menu|List)\(["'])"""
    r"""([A-Za-z][A-Za-z0-9_-]*)\\?["']""")
_DOOR = re.compile(
    r"""bic\('([a-z0-9-]+)'\)\s*(?:\+\s*'\s*|,\s*')([^'\\<]{2,60})'""")


def _sources() -> list[Path]:
    return sorted([*ASSETS.glob("html/*.html"), *ASSETS.glob("js/*.js"),
                   *ASSETS.glob("js/deck/*.js")])


def current() -> set[str]:
    """Every ``id`` and ``door`` entry the assets hold now."""
    found: set[str] = set()
    for p in _sources():
        text = p.read_text(encoding="utf-8")
        found.update("id " + m.group(1) for m in _ID.finditer(text))
        for m in _DOOR.finditer(text):
            words = " ".join(m.group(2).split())
            if words.strip("▾ ").strip():
                found.add(f"door {m.group(1)}: {words}")
    return found


def listed() -> list[str]:
    lines = LIST.read_text(encoding="utf-8").splitlines()
    return [ln for ln in lines if ln and not ln.startswith("#")]


def test_the_list_reads_what_the_assets_hold():
    # A pattern that no longer matches anything would pass every check.
    have = current()
    assert len([e for e in have if e.startswith("id ")]) > 1500
    assert len([e for e in have if e.startswith("door ")]) > 250


def test_every_listed_control_is_still_there():
    have = current()
    gone = [e for e in listed() if e not in have]
    assert not gone, (
        f"{len(gone)} control(s) in tests/features.txt are no longer in "
        "the assets. Restore them, or, if they were removed on purpose, "
        "delete their lines from tests/features.txt:\n  "
        + "\n  ".join(gone[:60]))


def test_the_list_has_no_repeats():
    seen = listed()
    assert len(seen) == len(set(seen))


if __name__ == "__main__":
    # Append what is new; never drop a line (removal is a deliberate edit).
    old = listed()
    new = sorted(current() - set(old))
    head = [] if LIST.exists() else [
        "# Controls the frontend offers. See test_features_are_still_there.py."]
    body = LIST.read_text(encoding="utf-8").splitlines() if LIST.exists() \
        else head
    LIST.write_text("\n".join(body + new) + "\n", encoding="utf-8",
                    newline="\n")
    sys.stdout.write(f"{len(new)} added\n")
