"""What a new logbook can start as: the templates are data the text can hold,
a prompt is never text, and a blank logbook is asked nothing more.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets

FNS = ("paraPh", "lbTp", "lbTph", "lbTpTable", "lbTpDate", "lbDateForms")
LIB = """
var LB_CHK_OPEN='\\u2610';
function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;');}
"""


def _templates() -> list[dict]:
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    at = src.index("  var LB_TEMPLATES=[")
    data = src[at:src.index("\n  ];\n", at) + 5]
    script = (LIB + "\n".join(lift_fn(src, f) for f in FNS) + "\n" + data
              + "\nconsole.log('@'+JSON.stringify(LB_TEMPLATES.map(function(t){"
                "var o={};Object.keys(t).forEach(function(k){"
                "if(k!=='html') o[k]=t[k];});"
                "o.h=t.html();return o;})));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def test_the_five_beside_blank():
    ts = _templates()
    assert [t["id"] for t in ts] == ["report", "lab", "thesis", "meeting", "letter"]
    assert [t["label"] for t in ts] == ["Report", "Lab notebook", "Thesis chapter",
                                        "Meeting notes", "Letter"]
    for t in ts:
        assert t["blurb"] and t["stem"] == t["stem"].lower(), t["id"]
        # a page number on every page but a letter's first
        assert "{n}" in t["foot"]["text"], t["id"]
    assert ts[4]["foot"]["skipFirst"] == 1 and ts[0]["head"]["text"] == "{name}"
    assert ts[0]["lbhn"] == 1 == ts[2]["lbhn"] and "lbhn" not in ts[4]


def test_every_paragraph_is_one_the_text_can_hold():
    notes = assets.load("js/deck/20-notes-and-tables.js")
    styles = set(re.search(r"PARA_ST=/\^\(([^)]*)\)\$/", notes)
                 .group(1).split("|"))
    known = {"data-st", "data-ph", "data-al", "data-sb", "data-sa", "data-list",
             "data-tbl", "data-cw", "data-th", "data-ts"}
    for t in _templates():
        h = t["h"]
        ps = re.findall(r"<p([^>]*)>(.*?)</p>", h)
        # nothing is outside a paragraph
        assert re.sub(r"<p[^>]*>.*?</p>", "", h) == "", t["id"]
        assert len(ps) > 8, t["id"]
        for at, words in ps:
            for name, val in re.findall(r'([a-z-]+)="([^"]*)"', at):
                assert name in known, (t["id"], name)
                if name == "data-st":
                    assert val in styles, (t["id"], val)
            # a prompt is not words, and words are not a prompt
            if "data-ph=" in at:
                assert words == "", (t["id"], at)
                said = re.search(r'data-ph="([^"]*)"', at).group(1)
                assert 4 < len(said) < 100, (t["id"], said)
        # a title block, or a letter's two addresses, before the rest
        if t["id"] == "letter":
            assert ps[0][0].count('data-al="r"') == 1
        else:
            assert any('data-st="title"' in at for at, _ in ps[:2]), t["id"]


def test_the_lab_notebook_has_an_entry_stamp_and_readings():
    lab = _templates()[1]["h"]
    stamp = re.search(r'<p data-st="h2">([^<]*)</p>', lab).group(1)
    assert re.search(r"\d{1,2}[:.]\d\d", stamp) and ", " in stamp
    assert lab.count('data-tbl="lbtplr"') == 4 and "\u2610" in lab


def test_a_blank_one_is_asked_nothing_more():
    kinds = assets.load("js/deck/57g-kinds.js")
    new = kinds[kinds.index("  function newLogbook(){"):]
    new = new[:new.index("\n  }\n")]
    # it opens, and is named, as it was: no dialog of its own before it
    assert new.index("openDeck('edit');") < new.index("askNewFileName(true);")
    assert "$('#" not in new
    # a presentation's and a board's question lists the kinds they can be
    assert ("var strip=isLogbook()?(tpl?function(h){lbTplStrip(h,"
            "!deckFresh());}:null)") in kinds
    # Enter in the name field is the question's, whatever stands under it
    ask = assets.load("js/deck/60-saving-and-export.js")
    assert "if(o.more) o.more(moreEl);" in ask
    html = assets.deck_html()
    assert html.index('id="ask-rows"') < html.index('id="ask-more"') \
        < html.index('id="ask-ok"')


def test_a_prompt_goes_on_the_first_key_and_is_in_no_export():
    lb = assets.load("js/deck/57h-logbook.js")
    assert ("if(p.hasAttribute('data-ph')&&!paraEmpty(p)) "
            "p.removeAttribute('data-ph');") in lb
    css = assets.deck_css()
    # only while it is typed in, and on a card
    assert (".deck.editing .lb-body.lb-live .lb-tx>p[data-ph]"
            ":is([data-emp],[data-pbe])::before,\n"
            ".lb-tplpage .lb-tx>p[data-ph]::before{content:attr(data-ph);") in css
    notes = assets.load("js/deck/20-notes-and-tables.js")
    for bit in ("put('data-ph',p.ph?paraPh(p.ph):'');",
                "if(ph&&paraPh(ph)) at.ph=paraPh(ph);",
                "if(p.ph&&paraPh(p.ph)) s+=' data-ph=\"'+paraPh(p.ph)+'\"';",
                "&&!p.nl&&!p.ph&&!p.dc", "||p.nt||p.ph"):
        assert bit in notes, bit


def test_your_own_are_this_browsers():
    tpl = assets.load("js/deck/57h5-logbook-templates.js")
    assert "idbPut(LB_TPL_KEY,txt)" in tpl and "idbGet(LB_TPL_KEY)" in tpl
    # read back through the reader every saved file goes through
    assert "keep=normPres(t.deck);" in tpl
    # likewise for a presentation and a board
    assert 'id="mi-lbtpl" data-kinds="deck starboard logbook"' \
        in assets.deck_html()
