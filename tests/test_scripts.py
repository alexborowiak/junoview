"""The presentation's scripts, and collapsed output.

The naming half of 53e-scripts.js is pure and runs here, in the JS engine,
as it ships; the rest is pinned as text and driven in Chromium in
tests/test_scripts_in_a_browser.py.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine
from junoview import assets
from junoview.notebook.deck_schema import validate_deck
from junoview.notebook.presentations import as_presentations
from test_code_boxes import _run as _run_code_half

PART = "js/deck/53e-scripts.js"
NO_JS = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _names() -> str:
    src = assets.load(PART)
    a = src.index("  /* ---- The names (pure: tests/test_scripts.py runs this half) ---"
                  "------- */")
    b = src.index("  /* ---- The scripts in the presentation ---- */")
    return src[a:b]


def _run(probe: str):
    cmd, env = js_engine()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(_names() + "\n" + probe, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    line = [ln for ln in r.stdout.splitlines() if ln[:1] in "[{"][-1]
    return json.loads(line)


def test_the_part_is_listed_booted_and_one_fragment(out):
    assert "53e-scripts" in assets.DECK_PARTS
    assert assets.DECK_PARTS.index("53e-scripts") \
        == assets.DECK_PARTS.index("53d-html-box") + 1
    part = assets.load(PART)
    assert "Part of the deck editor's single IIFE" in part[:400]
    assert "})();" not in part
    assert "    scriptsBoot();" in out


@NO_JS
def test_a_name_says_its_language_and_stays_unique():
    got = _run(
        "console.log(JSON.stringify({"
        "lang:['a.py','b.JS','c.mjs','d.R','e.r','f.txt','g'].map(scrLang),"
        "clean:['C:\\\\x\\\\helpers.py','dir/run.js','  my  tools ','',"
        "'notes.txt'].map(scrClean),"
        "uniq:[scrUnique('helpers.py',['Helpers.py']),"
        "scrUnique('helpers.py',['helpers.py','helpers (2).py']),"
        "scrUnique('helpers (2).py',['helpers (2).py']),"
        "scrUnique('a.py',[])],"
        "line:[scrLine('Traceback\\n  File x\\nNameError: y\\n',false),"
        "scrLine('\\nfirst\\nsecond',true),scrLine('',true)]}));")
    assert got["lang"] == ["python", "javascript", "javascript", "r", "r",
                           "", ""]
    # the path goes, and a name with no language is a Python file
    assert got["clean"] == ["helpers.py", "run.js", "my tools.py",
                            "script.py", "notes.txt.py"]
    assert got["uniq"] == ["helpers (2).py", "helpers (3).py",
                           "helpers (3).py", "a.py"]
    # an error's last line says what went wrong; an output's first line
    assert got["line"] == ["NameError: y", "first", ""]


@NO_JS
def test_collapsed_output_says_what_it_holds():
    got = _run_code_half(
        "console.log(JSON.stringify([cbOutWords('a\\nb\\n',0),"
        "cbOutWords('one',1),cbOutWords('',2),cbOutWords('',0),"
        "cbFoldWords(1),cbFoldWords(6)]));")
    assert got == ["Output collapsed: 2 lines", "Output collapsed: 1 line "
                   "and 1 plot", "Output collapsed: 2 plots",
                   "Output collapsed: no output", "1 more line",
                   "6 more lines"]


def test_scripts_are_kept_in_the_file_and_nothing_else_of_them():
    deck = assets.deck_js()
    # normPres keeps id, name, text and init -- never a run's output
    assert "        var o={id:x.id,name:x.name,text:String(x.text||'')};" \
        in deck
    assert "      scripts:(pres.scripts&&pres.scripts.length)?pres.scripts:null," \
        in deck
    assert ("    if(d.scripts) pres.scripts=d.scripts; else delete "
            "pres.scripts;") in deck
    # the Python rebuild keeps the same list
    p = as_presentations([{"name": "t", "slides": [{"annots": []}],
                           "scripts": [
                               {"id": "a", "name": "h.py", "text": "x=1",
                                "init": True, "out": "dropped"},
                               {"id": "", "name": "bad.py"},
                               "junk"]}])[0]
    assert p["scripts"] == [{"id": "a", "name": "h.py", "text": "x=1",
                             "init": 1}]
    deck_obj = {"name": "t", "scripts": p["scripts"], "slides": [{"annots": [
        {"k": "text", "x": 1, "y": 1, "text": "Run h.py",
         "link": {"to": "script", "id": "a"}},
        {"k": "code", "x": 1, "y": 20, "text": "x", "run": 1,
         "fold": 1, "foldOut": 1}]}]}
    assert validate_deck(deck_obj) == []
    doc = (Path(__file__).resolve().parent.parent
           / "DECK-FORMAT.md").read_text(encoding="utf-8")
    assert "| `scripts` | list |" in doc
    assert '`"script"` with an `id`' in doc
    assert "`foldOut` 1 collapses its output" in doc


def test_run_at_start_runs_first_once_and_again_after_restart():
    deck = assets.deck_js()
    part = assets.load(PART)
    # before every code box's run, in its language
    assert ("    /* the scripts marked Run at start go first */\n"
            "    if(typeof scrInitFor==='function') scrInitFor(lang);") in deck
    # once a namespace on this runner; never with Share variables off
    init = part[part.index("  function scrInitFor("):]
    init = init[:init.index("\n  }\n")]
    assert "    if(!ns) return;   /* Share variables off" in init
    assert "    if(R.scrInit[ns]) return;\n    R.scrInit[ns]=1;" in init
    # Restart forgets it, so they run again
    assert ("      if(cbRunners[lang].scrInit) delete "
            "cbRunners[lang].scrInit[ns];") in deck
    # a script runs in the code boxes' own shared variables
    assert "    },cbNs(),function(text){" in part


def test_a_button_on_the_slide_runs_its_script():
    deck = assets.deck_js()
    part = assets.load(PART)
    # a text box linked to the script: a third kind on the link allow-list
    assert ("    if(l.to==='script'&&typeof l.id==='string'&&l.id)\n"
            "      return {to:'script',id:l.id};") in deck
    assert ("      align:'center',bgc:'@accent',color:'@page',bdc:'none',\n"
            "      name:'Button: run '+sc.name,link:{to:'script',id:sc.id}};"
            ) in part
    # the show follows it; the editor has Run beside it
    assert ("    if(el.getAttribute('data-link')==='script'){\n"
            "      if(typeof scrRunById==='function')") in deck
    assert deck.count("if(typeof scrPinMount==='function') scrPinMount(") == 2
    # a button whose script was deleted is reported by Check
    assert "          head:'This button runs nothing'," in deck


def test_the_pane_is_a_pane_and_its_door_is_on_the_code_tab():
    html = assets.load("html/deck.html")
    at = html.index('class="rbn-grp rbn-cb-files')
    files = html[at:html.index('<span class="rbn-lab">Files</span>', at)]
    assert '<i data-ic="doc"></i><span>Scripts</span></button>' in files
    assert '<i data-ic="open"></i><span>Data folder</span></button>' in files
    assert '<aside class="selpane scrpane" id="scrpane" hidden' in html
    deck = assets.deck_js()
    assert "'reviewpane','a11ypane','compane','scrpane','jnpane'];" in deck
    assert "    scrpane:'#cb-scripts'," in deck
    # closed when the show starts, as every editing pane is
    assert "      var spn=$('#scrpane');" in deck
    part = assets.load(PART)
    # New, Add files and a drop; Run at start, Add button, Full screen,
    # Rename, Delete -- each in words with an icon
    for words in ("'New script'", "'Add files'", "' Run at start'",
                  "'Add button'", "'Full screen'", "'Rename'", "'Delete'"):
        assert words in part, words
    assert "    p.addEventListener('drop',function(e){" in part
    assert "inp.accept='.py,.js,.mjs,.r,.R';" in part
    # the code box's own editor: colours, keys, undo
    assert "    cbHistory(ta);" in part
    assert "ed=cbKeyEnter(v,s,en,lang);" in part
    css = assets.load("css/deck.css")
    assert ".selpane.scrpane.scr-full{position:fixed;" in css


def test_collapsed_output_is_drawn_everywhere_the_box_is():
    deck = assets.deck_js()
    # on the slide, a run in progress still shows
    assert "    if(!busy&&a.foldOut){" in deck
    # the .pptx and the thumbnail as the slide
    assert "    if(a.foldOut) return out;" in deck
    assert "    if(!outF) cbFigs(a).forEach(function(f){" in deck
    # the doors: the ribbon (for code that runs), the label
    assert "    show('#cb-foldout',isNum&&kind==='code'&&cbExe(a));" in deck
    assert "        if(on&&cbExe(x)) x.foldOut=1; else delete x.foldOut;}));" \
        in deck
    # and the arrow beside the output, where the box is worked on
    assert "      if(live) w.appendChild(cbChev(a,'foldOut'));" \
        in deck
    assert "      p.appendChild(cbChev(a,'foldOut'));" in deck
    html = assets.load("html/deck.html")
    assert '<i data-ic="collapse"></i> Collapse output</button>' in html
    # a column of Selected code
    run = html[html.index('class="rbn-grp rbn-cb-run"'):
               html.index('<span class="rbn-lab">Selected code</span>')]
    assert 'id="cb-foldout"' in run
