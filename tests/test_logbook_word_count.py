"""A logbook's word count, the parts that need no browser: what a file may
say is left out of the count and what its limit is, as the editor reads it
and as Python keeps it.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets
from junoview.notebook.deck_schema import validate_deck
from junoview.notebook.presentations import as_presentations, word_count

FNS = ("lbWcKey", "lbWcNorm", "lbWcWords")
VARS = ("LB_WC_PARTS", "LB_WC_MAX", "LB_WC_ZW")


def _run(expr: str):
    from helpers_js import js_engine, lift_fn, lift_var
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    script = ("\n".join(lift_var(src, v) for v in VARS) + "\n"
              + "\n".join(lift_fn(src, f) for f in FNS)
              + "\nconsole.log('@'+JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


GIVEN = [
    {"n": 3000, "off": ["References", " Appendix  A ", "references", 7],
     "no": ["cite", "nope", "fn", "cite"], "lim": {"Abstract": 250, "x": 0}},
    {"n": 0, "off": [], "no": [], "lim": {}},
    {"n": "1500"},
    {"off": [""]},
    {"n": 99999999},
    [], None, "3000", 3000,
]
WANT = [
    {"n": 3000, "off": ["references", "appendix a"], "no": ["cite", "fn"],
     "lim": {"abstract": 250}},
    None,
    {"n": 1500},
    {"off": [""]},
    None, None, None, None, None,
]


def test_what_a_file_says_of_its_count_as_the_editor_reads_it():
    got = _run("[" + ",".join(json.dumps(g) for g in GIVEN) + "].map(lbWcNorm)")
    assert got == WANT


def test_the_parts_are_kept_in_one_order():
    assert _run("lbWcNorm({no:['toc','tbl']})") == {"no": ["tbl", "toc"]}
    assert word_count({"no": ["toc", "tbl"]}) == {"no": ["tbl", "toc"]}


def test_python_keeps_the_same():
    for given, want in zip(GIVEN, WANT, strict=True):
        if isinstance(given, dict) and isinstance(given.get("n"), str):
            continue        # a number written as words is the editor's to read
        assert word_count(given) == want, given
    deck = {"name": "L", "kind": "logbook", "lbwc": GIVEN[0],
            "slides": [{"layout": "blank", "panes": [], "annots": []}]}
    assert as_presentations([deck])[0]["lbwc"] == WANT[0]
    assert validate_deck({**deck, "lbwc": WANT[0]}) == []
    assert "lbwc" not in as_presentations([{**deck, "lbwc": {"n": 0}}])[0]


def test_a_word_is_what_stands_between_spaces():
    zw = "\\u200b"
    got = _run(f"['one two  three\\nfour', 'colour , as', '{zw}', "
               f"'a{zw}b c', ''].map(lbWcWords)")
    # a comma on its own is a word, as Word counts it; a zero-width space
    # is not, nor does it part a word
    assert got == [4, 3, 0, 2, 0]
    assert _run(f"lbWcKey('  Appendix{zw}   A ')") == "appendix a"


def test_the_count_is_kept_with_the_file_and_in_its_undo():
    dk = assets.deck_js()
    assert "if(lwc) out.lbwc=lwc;" in dk
    assert "lbwc:pres.lbwc||undefined," in dk
    assert "if(d.lbwc) pres.lbwc=d.lbwc; else delete pres.lbwc;" in dk


def test_the_part_and_the_doors():
    parts = assets.DECK_PARTS
    assert parts[parts.index("57h5-logbook-templates") + 1] \
        == "57h6-logbook-word-count"
    html = assets.deck_html()
    # on Review, and at the foot of the window on every tab
    assert 'id="lb-count"' in html and 'id="sht-words"' in html
    assert html.index('id="sht-words"') < html.index('id="sht-zoom"')
    assert "lbWcBoot();" in assets.load("js/deck/99-boot.js")
