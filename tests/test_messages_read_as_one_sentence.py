"""What the app says at the foot of the window, and what counts as styled.

A message is one short sentence, a second only when it says what to do next.
It is a line on a small box, not a paragraph, so it has no full stop at its
end and is not two thoughts held together by a dash or a semicolon.
"""

from __future__ import annotations

import re

import pytest

from helpers_js import lift_fn, run_json
from junoview import assets

SAY = re.compile(r"(?<![\w.])(?:toast|docToast)\(")


def _word(js: str, i: int) -> tuple[str, int]:
    """The string starting at js[i], and where it ends."""
    quote, j, out = js[i], i + 1, []
    while js[j] != quote:
        if js[j] == "\\":
            if js[j + 1] == "u":
                out.append(chr(int(js[j + 2:j + 6], 16)))
                j += 6
                continue
            out.append(js[j + 1])
            j += 2
            continue
        out.append(js[j])
        j += 1
    return "".join(out), j + 1


def _messages(js: str) -> list[list[str]]:
    """The words of each message: the strings of a call's first argument, in
    order, the last one empty when the message ends in a value."""
    out = []
    for m in SAY.finditer(js):
        if js[max(0, m.start() - 9):m.start()] == "function ":
            continue
        i, depth, words, ends = m.end(), 0, [], ""
        while True:
            c = js[i]
            if c in "'\"`":
                ends, i = _word(js, i)
                words.append(ends)
                continue
            if js.startswith("/*", i):
                i = js.index("*/", i) + 2
                continue
            if depth == 0 and c in ",)":
                break
            depth += (c in "([{") - (c in ")]}")
            if c.isalnum() or c in "_$":
                ends = ""
            i += 1
        if words:
            out.append([*words, ends])
    return out


@pytest.fixture(scope="module")
def messages() -> list[list[str]]:
    got = _messages(assets.app_js()) + _messages(assets.deck_js())
    assert len(got) > 500, len(got)
    return got


def test_no_message_ends_in_a_full_stop(messages):
    ends = [m for m in messages if re.search(r"[^.]\.$", m[-1].strip())]
    assert not ends, ends


def test_no_message_is_held_together_by_a_dash_or_a_semicolon(messages):
    two = [m for m in messages
           if any("\u2014" in w or "; " in w for w in m)]
    assert not two, two


def test_a_section_only_looked_at_is_not_a_styled_one():
    """Opening a section's Style panel makes its place in the store. The
    count on Reset and the word Styled wait for something set in it."""
    js = assets.app_js()
    got = run_json(
        "var STY;" + lift_fn(js, "styHas") + lift_fn(js, "countNarrow")
        + "function n(s){STY=s;return countNarrow();}"
        "console.log(JSON.stringify([n(null),n({sec:{},cell:{}}),"
        "n({sec:{a:{}},cell:{b:{}}}),"
        "n({sec:{a:{bg:'#fff'}},cell:{b:{},c:{fg:'#000'}}})]));")
    if got is None:
        pytest.skip("no JS engine")
    assert got == [0, 0, 0, 2]
