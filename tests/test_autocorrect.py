"""AutoCorrect as you type.

Straight quotes curl, -- is an en dash (a third hyphen an em dash), (c) (r)
(tm) are the signs, ... an ellipsis, -> <- => <=> arrows. Each happens as its
last character is typed, as a step of its own, so Ctrl+Z straight after puts
back what was typed. Never in a Markdown box, a mono
(code) box or an equation, nor inside $maths$ or `code` on the line being
typed. Text > AutoCorrect lists every correction, each with a tick, takes
replacements of the person's own and holds the one switch, all kept in this
browser; the first correction ever says so and offers to turn it off.

Driven at 1440x900 with one input event per character: `start "hi" -- it's
(c) -> x...` becomes `start “hi” – it’s © → x…`. Ctrl+Z straight after `a--`
gives back `a--`. `$f'(x)->$ it's` keeps the prime and the arrow inside the
maths and curls the apostrophe after it. A table cell takes `(r) =>` to `®
⇒`. With the tile off, `--"` stays as typed. The first correction's toast
button turns it off and lights the tile down.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets
from junoview.branding import icon_svg

_FNS = ("acQuote", "acGuarded", "acRule")


def _rules(src: str) -> str:
    m = re.search(r"var AC_RULES=\[.*?\]\];", src, re.S)
    assert m
    return m.group(0)


def _run(calls: list[list[str]]):
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        return None
    cmd, env = eng
    src = assets.deck_js()
    body = _rules(src) + "\n" + "\n".join(lift_fn(src, f) for f in _FNS)
    script = (body + "\nconst calls=" + json.dumps(calls) + ";\n"
              "console.log(JSON.stringify(calls.map(c => c[0]==='rule'"
              " ? acRule(c[1]) : acGuarded(c[1]))));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("[")][-1]
        return json.loads(line)


CASES = [
    (["rule", "x--"], [2, "–"]),
    (["rule", "x–-"], [2, "—"]),           # a third hyphen
    (["rule", "(c)"], [3, "©"]),
    (["rule", "(R)"], [3, "®"]),
    (["rule", "(tm)"], [4, "™"]),
    (["rule", "wait..."], [3, "…"]),
    (["rule", "a->"], [2, "→"]),
    (["rule", "a–>"], [2, "→"]),            # --> after the dash
    (["rule", "a<-"], [2, "←"]),
    (["rule", "a=>"], [2, "⇒"]),
    (["rule", "a<=>"], [3, "⇔"]),                # not =>
    (["rule", "\""], [1, "“"]),                  # a line's start
    (["rule", "say \""], [1, "“"]),
    (["rule", "hi\""], [1, "”"]),
    (["rule", "it'"], [1, "’"]),
    (["rule", "(\""], [1, "“"]),
    (["rule", "a '"], [1, "‘"]),
    (["rule", "a-"], None),
    (["rule", "plain."], None),
    (["guard", "$f'"], True),                         # inside maths
    (["guard", "$x$ it'"], False),
    (["guard", "`a'"], True),                         # inside code
    (["guard", "\\(x'"], True),
    (["guard", "costs \\$5 it'"], False),             # a dollar sign
]


def test_the_rules_run():
    got = _run([c[0] for c in CASES])
    if got is None:
        pytest.skip("no JS engine")
    for (args, want), g in zip(CASES, got, strict=True):
        assert g == want, (args, g, want)


def test_it_is_a_part_and_it_boots(out):
    assert "22-autocorrect" in assets.DECK_PARTS
    assert "acBoot();" in out
    fn = out.split("  function autoCorrect(el,e,a){")[1].split("\n  }\n")[0]
    assert "if(!e||e.inputType!=='insertText'||e.isComposing) return false;" \
        in fn
    assert "if(a&&(a.md||a.maths||a.font==='mono')) return false;" in fn
    # a step of the box's own undo, or of the browser's where there is none,
    # so Ctrl+Z straight after puts it back
    assert "if(!acPut(el,node,off-len,off,hit[1])) return false;" in fn
    fn = out.split("  function acPut(el,node,a,b,txt,end){")[1]
    assert "if(el.__jvOp){" in fn.split("\n  }\n")[0]
    assert "document.execCommand('insertText',false,txt+(end||''));" \
        in fn.split("\n  }\n")[0]


def test_the_first_correction_is_said_in_words():
    """Once, naming what else is changed: a quote mark in quotes, or a link
    called a change of words, reads as a slip."""
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    script = (
        "const said=[],localStorage={getItem:()=>null,setItem(){}},"
        "AC_TOLD='k';function toastUndo(t){said.push(t);}\n"
        + lift_fn(assets.deck_js(), "acTell")
        + "\nacTell('\"','\u201c');acTell('www.a.org',null);"
        "acTell('teh','the');\nconsole.log(JSON.stringify(said));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    quote, link, slip = json.loads(r.stdout.strip().splitlines()[-1])
    assert quote.startswith("AutoCorrect made a straight quote curly. It")
    assert "curls quotes" not in quote       # said already
    assert link.startswith("AutoCorrect made “www.a.org” a link. It")
    assert slip.startswith("AutoCorrect changed “teh” to “the”. It")
    for t in (quote, link, slip):
        assert t.endswith("Ctrl+Z undoes a change")


def test_every_box_and_cell_is_corrected(out):
    assert "autoCorrect(el,e,s5&&annotByIdx(s5,idx));" in out
    assert "autoCorrect(td,e,a);" \
        in out


def test_one_switch_on_the_row(out):
    deck = assets.deck_html()
    grp = deck.split('<span class="rbn-grp rbn-typing" data-tab="text"')[1]
    grp = grp.split('<span class="rbn-lab">Typing</span>')[0]
    assert 'id="tx-autocorrect"' in grp and 'aria-pressed="true"' in grp
    assert '<i data-ic="autocorrect"></i><span>AutoCorrect\n' in grp
    assert icon_svg("autocorrect")
    assert ".rbn-typing{order:7;}" in assets.load("css/deck.css")
    # every ribbon layout places it with the deck's text, none leaves it
    # to a catch-all
    lays = assets.load("js/deck/07-ribbon-layouts.js")
    assert lays.count("'dsg-tokens','dsg-layout','tx-autocorrect'") == 8
    assert "var AC_KEY='jv-autocorrect',AC_TOLD='jv-autocorrect-told';" in out
    assert "'Turn AutoCorrect off'" in out
    helptext = assets.load("html/help.html")
    assert "<b>AutoCorrect</b> tidies as you type" in helptext


WORDS = [
    ("x teh", {"len": 3, "fix": "the"}),
    ("Teh", {"len": 3, "fix": "The"}),
    ("so i", {"len": 1, "fix": "I"}),
    ("(i", None),                          # a list's own i is not I
    ("I", None),
    ("tehx", None),                        # whole words only
    ("see www.example.com.", {"len": 16, "cut": 1,
                              "url": "https://www.example.com",
                              "text": "www.example.com"}),
    ("at https://a.org/x", {"len": 15, "cut": 0, "url": "https://a.org/x",
                            "text": "https://a.org/x"}),
    ("plain words", None),
    ("the constructor", None),             # a name every object has
]


# what the store held, broken rows and all
MINE = {"add": [["omw", "on my way"], ["CO2", "CO\u2082"], ["omw", "twice"],
                ["same", "same"], ["", "x"], "junk",
                [" asap ", "as  soon as possible"]],
        "off": ["(c)", "alot", 7, "alot"]}
OWN = [
    ("so omw", " ", "on my way"),
    ("Omw", ".", "On my way"),             # a capital stays a capital
    ("xomw", " ", None),                   # whole words only
    ("of CO2", ",", "CO\u2082"),
    ("of co2", " ", None),                 # with capitals: as written
    ("has alot", " ", None),               # turned off
    ("teh", "!", "the"),
    ("i", ".", None),                      # i.e.
    ("i", ")", None),                      # a list's own i
    ("so i", ",", "I"),
    ("www.example.com", ".", None),        # the address may go on
]


def test_the_list_is_one_press_from_the_tile():
    src = assets.deck_js()
    assert "e.stopPropagation();acPanel(b);" in src
    assert "tick(m,'Correct as you type',acOn(),acSet);" in src
    assert "acBuiltIn().forEach(function(r){" in src


def test_a_space_puts_slips_right_and_makes_links():
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    m = re.search(r"var AC_WORDS=\{.*?\};", src, re.S)
    assert m
    body = "\n".join([m.group(0), *(lift_fn(src, f) for f in (
        "acOwn", "acWord", "acRule", "acQuote", "acMineNorm"))])
    script = (body + "\n" + _rules(src) + "\nconst t="
              + json.dumps([w[0] for w in WORDS]) + ",own="
              + json.dumps(OWN) + ",mine=acMineNorm(" + json.dumps(MINE)
              + ");\nconsole.log(JSON.stringify([t.map(x=>acWord(x)),"
              "own.map(o=>acWord(o[0],mine,o[1])),"
              "acRule('(c)',mine.off),acRule('x->',mine.off),mine]));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        got, own, sign, arrow, mine = json.loads(
            [ln for ln in r.stdout.splitlines() if ln.startswith("[")][-1])
    for (txt, want), g in zip(WORDS, got, strict=True):
        assert g == want, (txt, g, want)
    # the person's own list, and the built-in ones it turns off
    for (txt, end, fix), g in zip(OWN, own, strict=True):
        assert (g and g["fix"]) == fix, (txt, end, g)
    assert sign is None and arrow == [2, "\u2192"]
    assert mine["add"] == [["omw", "on my way"], ["CO2", "CO\u2082"],
                           ["asap", "as soon as possible"]]
    assert mine["off"] == ["(c)", "alot"]
