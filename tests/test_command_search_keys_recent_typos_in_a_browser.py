# ruff: noqa: F811
"""The command search shows shortcuts, lists recent commands in an empty
box, and finds a command through a typo.

The matcher is checked on its own; the rest in the browser.

The browser half is opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)
from test_search_finds_right_click_commands_in_a_browser import ROWS


def _js(expr):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    # a regex literal is lifted as its own line (it holds ; and quotes)
    rx = [ln for ln in src.splitlines()
          if ln.strip().startswith("var CMD_KEY_RE=")][0]
    script = (rx + "\n" + lift_fn(src, "cmdNear")
              + "\n" + lift_fn(src, "cmdFuzzy") + "\n"
              + "console.log(JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_word_a_letter_off_still_finds_it():
    got = _js("""[
      cmdFuzzy('algin','align left ribbon'),        // two letters swapped
      cmdFuzzy('bakground','page background colour'),
      cmdFuzzy('duplciate','duplicate this slide'),
      cmdFuzzy('dupl','duplicate'),                  // as typed: a start
      cmdFuzzy('cat','chart'),                       // short words: exact
      cmdFuzzy('zebra','align left'),
      cmdNear('kitten','sitting',2),cmdNear('kitten','sitting',1),
      (CMD_KEY_RE.exec('Duplicate this slide (Ctrl+D)')||[])[1],
      (CMD_KEY_RE.exec('Undo (Ctrl + Shift + Z)')||[])[1],
      CMD_KEY_RE.exec('Control the page')]""")
    assert got[:6] == [True, True, True, True, False, False]
    assert got[6] is False and got[7] is False
    assert got[8] == "Ctrl+D"
    assert got[9] == "Ctrl + Shift + Z"
    assert got[10] is None


DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 80, "y": 70, "w": 10, "h": 17, "src": SQUARE},
    {"k": "text", "x": 8, "y": 10, "w": 50, "text": "Words"}]}]


def _type(pg, words):
    pg.click("#rbn-search-in")
    pg.keyboard.press("Control+a")
    pg.keyboard.press("Backspace")
    if words:
        pg.keyboard.type(words)
    pg.wait_for_timeout(400)
    return pg.evaluate(ROWS)


def test_keys_typos_and_the_recent_list(open_deck):
    pg = open_deck(DECK)
    # a typo finds the command
    rows = _type(pg, "duplciate slide")
    assert any("Duplicate" in r["t"] for r in rows), rows
    # and the slide's Duplicate shows its keys
    keys = pg.evaluate("""[...document.querySelectorAll('#rbn-search-list
      .rbn-search-row')].map(r=>[r.querySelector('.rbn-search-t')
      .textContent,(r.querySelector('.rbn-search-k')||{}).textContent||''])
      """.replace("\n      .rbn-search-row", " .rbn-search-row"))
    assert ["Duplicate", "Ctrl+D"] in [[k[0].strip(), k[1]] for k in keys] \
        or any(k[1] == "Ctrl+D" for k in keys), keys
    # run one; the empty box then lists it under Recently used
    pg.keyboard.press("Escape")
    _type(pg, "notes")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    pg.keyboard.press("Escape")
    rows = _type(pg, "")
    assert rows and rows[0]["t"] == "Recently used", rows
    assert len(rows) >= 2
