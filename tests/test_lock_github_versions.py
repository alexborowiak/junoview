"""Which figures can be locked, and where their versions come from.

verGh (10-decks.js) says a notebook's versions can be read from GitHub:
the web build, an address GitHub serves.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

DECK = assets.deck_js()


def test_versions_come_from_github_only_in_the_web_build():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = ("var APP={mode:'web',ghFromUrl:function(u){return /github/.test(u)"
           "?{}:null;}};\n" + lift_fn(DECK, "verGh") + """
var out=[verGh('https://raw.githubusercontent.com/o/r/main/a.ipynb'),
  verGh('https://example.com/a.ipynb'),verGh('C:/x/a.ipynb'),verGh('')];
APP.mode='app';
out.push(verGh('https://raw.githubusercontent.com/o/r/main/a.ipynb'));
console.log(JSON.stringify(out));""")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:1500]
    assert json.loads(r.stdout.strip().splitlines()[-1]) == [
        True, False, False, False, False]


def test_every_door_to_a_lock_asks_the_same_question():
    assert "return (verGh(path)?APP.ghVersionCards(path,commit,anchors)" in DECK
    assert "if(APP.mode!=='app'&&!verGh(lp.path)) return null;" in DECK
    assert "if(verGh(path)) return APP.ghLatest(path).then(function(c){" in DECK
    assert "(verGh(path)?APP.ghLatest(path).then(function(c){" in DECK
    app = assets.load("js/app.js")
    assert "APP.ghVersionCards=function(path,commit,anchors){" in app
    assert "APP.ghLatest=function(path){" in app
