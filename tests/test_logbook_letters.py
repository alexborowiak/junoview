"""Hyphenation and drop caps in a logbook, the parts that need no browser:
a language as the dictionaries name it, the letter a drop cap is drawn on,
what the Word file and a saved file carry, and how large that letter is in
Word.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets
from junoview.notebook.presentations import as_presentations

FNS = ("lbLangOk", "lbLangFit", "lbLangName", "lbDcLetter", "lbDcFitWord")
VARS = ("LB_LANGS", "LB_DC", "LB_DCS", "PARA_DC")


def _run(expr: str):
    from helpers_js import js_engine, lift_fn, lift_var
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    # (the letter's own pattern holds braces lift_var cannot count)
    i = src.index("  var LB_DC_LETTER=")
    script = ("\n".join(lift_var(src, v) for v in VARS) + "\n"
              + src[i:src.index("\n", i)] + "\n"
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


def test_a_browsers_language_is_one_the_words_can_be_broken_in():
    given = ["en-GB", "en-US", "en", "en-AU", "en-us-posix", "de-AT", "de",
             "pt-BR", "no", "nb-NO", "fr-CA", "ja", "", "x", "<b>", None, 3]
    assert _run("[" + ",".join(json.dumps(g) for g in given)
                + "].map(lbLangFit)") == [
        "en-GB", "en-US", "en-US", "en-GB", "en-US", "de", "de", "pt", "nb",
        "nb", "fr", "ja", "en-GB", "en-GB", "en-GB", "en-GB", "en-GB"]
    assert _run("['en-GB','de','xx-YY'].map(lbLangName)") == [
        "English (UK)", "German", "xx-YY"]
    # every one offered is a language as a page says it, named once
    langs = _run("LB_LANGS")
    assert _run("LB_LANGS.every(function(x){return lbLangOk(x[0])===x[0];})")
    assert len({x[0] for x in langs}) == len(langs) == len({x[1] for x in langs})


def test_the_letter_a_drop_cap_is_drawn_on():
    given = ["Once upon", "  Once", "​Once", "“Quoted” words", "(a) list",
             "1st of May", "Éire", "Øy", "", "   ", "- dash", "漢字", "'Tis"]
    assert _run("[" + ",".join(json.dumps(g) for g in given)
                + "].map(lbDcLetter)") == [
        "O", "O", "O", "“Q", "(a)", "1", "É", "Ø", "", "", "", "漢", "'T"]


def test_what_is_offered_is_what_is_kept():
    got = _run("LB_DCS.map(function(x){return !x[0]||(LB_DC.test(x[0])"
               "&&PARA_DC.test(x[0]));})")
    assert got == [True] * 7
    assert _run("['d1','d5','x3','d','3',''].map(function(v){"
                "return PARA_DC.test(v);})") == [False] * 6


def test_a_drop_cap_is_whole_in_word():
    """Word cuts a letter at the head and the foot of its lines (a Q's tail).
    The foot is a fifth of a line under the last line's baseline."""
    base, pitch, cap = 11, 14.3, 0.63
    inks = {"T": (0.63, 0), "Q": (0.64, 0.16), "Plex Q": (0.71, 0.23),
            "g": (0.47, 0.19), "J": (0.63, 0.02), "Accent": (0.88, 0.0),
            "Accent and tail": (0.88, 0.2)}
    for lines in (2, 3, 4):
        want = ((lines - 1) * pitch + cap * base) / cap     # as it is here
        for name, (a, d) in inks.items():
            got = _run(f"lbDcFitWord({{cap:{cap},a:{a},d:{d},r:0}},{lines},"
                       f"{pitch},{base})")
            size, up = got["size"], got["up"]
            foot = lines * pitch - 0.2 * pitch - up         # the baseline
            assert foot + d * size <= lines * pitch + 1e-6, (name, lines)
            assert foot - a * size >= -1e-6, (name, lines)
            assert size <= want + 1e-6
            # one that hangs no lower is as big as it is here, on the line
            if name in ("T", "J"):
                assert (round(size, 6), up) == (round(want, 6), 0)
            # one that hangs is not raised over the first line's capitals
            if name in ("Q", "Plex Q", "g", "Accent and tail"):
                top = 0.8 * pitch - cap * base
                assert foot - a * size >= top - 1e-6, (name, lines)
                assert size > want * 0.55


def test_the_language_is_checked_as_a_file_is_read():
    def lang(v):
        d = {"name": "L", "kind": "logbook", "lbhy": 1, "lblang": v,
             "slides": [{"layout": "blank", "panes": []}]}
        return as_presentations({"presentations": [d]})[0].get("lblang")
    assert [lang(v) for v in ("en-GB", "de", "zh-Hant-TW", "sr-Latn")] == [
        "en-GB", "de", "zh-Hant-TW", "sr-Latn"]
    for bad in ("", "e", "en_GB", "en-", "<b>", 5, None, ["de"],
                "de-" + "a" * 9, "a-b-c-d-e"):
        assert lang(bad) is None, bad
    # ...and by the editor alike
    given = ["en-GB", "zh-Hant-TW", "", "e", "en_GB", "en-", "<b>", 5, None]
    assert _run("[" + ",".join(json.dumps(g) for g in given)
                + "].map(lbLangOk)") == [
        "en-GB", "zh-Hant-TW", "", "", "", "", "", "", ""]
