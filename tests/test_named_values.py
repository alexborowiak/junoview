"""Named values: a number or a few words written once and read wherever
its name is. The rules are functions over names and words, called here as
they ship; the pane, the atoms in a logbook's text and the exports are
driven in a real browser (test_named_values_in_a_browser.py).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook.presentations import named_values

OPEN, SHUT = "{" * 2, "}" * 2


def _tok(name: str) -> str:
    return OPEN + name + SHUT


def _run(expr: str, vals: list[dict] | None = None):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    # the part only declares; the substitution asks 41-refs where the
    # formulas are, and reads the list off the file on screen
    script = ("var pres=" + json.dumps({"vals": vals} if vals else {}) + ";\n"
              + lift_fn(assets.load("js/deck/41-refs.js"), "refMathsRanges")
              + "\n" + assets.load("js/deck/41c-values.js")
              + "\nconsole.log('@'+JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


VALS = [{"n": "n_ships", "v": "42"}, {"n": "site", "v": "Leeds <North> & co"}]


def test_a_name_reads_as_its_value_wherever_the_words_are_drawn():
    words = ("We saw " + _tok("n_ships") + " ships at " + _tok("site") + "; "
             + _tok("other") + " stays, and so does $n=" + _tok("n_ships")
             + "$ in a formula.")
    got = _run("[valSubst(" + json.dumps(words) + "),valSubst("
               + json.dumps(words) + ",true)]", VALS)
    # a name no value has is left as written; a formula's braces are its own
    assert got[0] == ("We saw 42 ships at Leeds <North> & co; " + _tok("other")
                      + " stays, and so does $n=" + _tok("n_ships")
                      + "$ in a formula.")
    # into markup, what a value says goes in escaped
    assert "at Leeds &lt;North&gt; &amp; co;" in got[1]
    # with no values, nothing is a name
    assert _run("valSubst(" + json.dumps(words) + ")") == words
    assert _run("[valHas(" + json.dumps(words) + "),valHas('no names')]",
                VALS) == [True, False]
    assert _run("valHas(" + json.dumps(words) + ")") is False


def test_what_is_typed_for_a_name_is_made_a_name():
    got = _run("['n ships','  2nd count!','Site-A.1','','***',"
               "'a'.repeat(50)].map(valName)")
    assert got == ["n_ships", "nd_count", "Site-A.1", "", "", "a" * 32]
    assert _run("valTok('n_ships')") == _tok("n_ships")


CASES = [
    # (what a file holds, what is kept of it)
    ([{"n": "n_ships", "v": "  42 \n ships "}], [{"n": "n_ships",
                                                    "v": "42 ships"}]),
    # a name there twice, one that is no name, and one that says nothing
    ([{"n": "a", "v": "1"}, {"n": "a", "v": "2"}, {"n": "2b", "v": "3"},
      {"n": "c", "v": "  "}, {"n": "d d", "v": "4"}, "junk", None],
     [{"n": "a", "v": "1"}]),
    ([{"n": "long", "v": "x" * 500}], [{"n": "long", "v": "x" * 200}]),
    ([], None), ("nothing", None), (None, None),
]


def test_the_list_a_file_holds_is_checked_the_same_way_twice():
    """The editor (valNorm) and the saved file's check (named_values) keep
    the same list."""
    got = _run("(" + json.dumps([c[0] for c in CASES]) + ").map(valNorm)")
    for (held, want), js in zip(CASES, got, strict=True):
        assert js == want, held
        assert named_values(held) == want, held
    # a number written as a number is its words
    assert named_values([{"n": "n", "v": 42}]) == [{"n": "n", "v": "42"}]
    assert named_values([{"n": "n", "v": True}]) is None


def test_the_part_and_its_door():
    assert "41c-values" in assets.DECK_PARTS
    deck = assets.load("html/deck.html")
    # on References, in a presentation as in a logbook
    assert 'id="lb-vals" data-nokinds="starboard"' in deck
    assert 'id="valpane"' in deck and 'id="valpane-body"' in deck
    # the funnel every drawn word goes through, and the words that hold a
    # name open as their names
    assert "t=valSubst(t,!!html);" in assets.load("js/deck/35-arranging.js")
    assert "&&valHas(s))" in assets.load("js/deck/41-refs.js")


def test_the_same_words_elsewhere_are_found_as_words_of_their_own():
    text = ("42 and 142 and 42.5 and (42), 42,000 then $n=42$ and "
            + _tok("n_ships") + " 42")
    got = _run("valWordsIn(" + json.dumps(text) + ",'42')", VALS)
    # the first, the one in brackets and the last: never the 42 of 142, of
    # 42.5 or of 42,000, nor one in a formula
    assert got == [0, text.index("(42)") + 1, len(text) - 2]
    assert _run("valWordsIn('Leeds, Leedsway and the Leeds site','Leeds')") \
        == [0, 24]
    assert _run("valWordsIn('no such words','Leeds')") == []
