"""Renaming a text box or a figure frame in Layers shows the name.

annotLabel must read the name before answering for those two kinds. A name
you gave wins, but not the "TextBox 3" / "Title 1" names a .pptx import
brings, which say less than the box's own words. Run here, lifted out of the
deck as it ships.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var, shapes_js
from junoview import assets


def _labels(objs: list[dict]) -> list[str]:
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    script = (shapes_js() + lift_var(src, "AUTO_NAME") + "\n"
              + lift_fn(src, "labelCut") + "\n"
              + lift_fn(src, "annotLabel")
              + "\nfunction resolveRef(){return {title:'Figure: SST map'};}"
              + "\nfunction figSubst(t,a){"
              "return String(t).replace('{fig}',a.capOf?'2':'?');}"
              + "\nconsole.log(JSON.stringify(" + json.dumps(objs)
              + ".map(annotLabel)));")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip())


def test_a_name_you_gave_wins_for_text_and_figure_frames():
    got = _labels([
        {"k": "text", "text": "Sea ice is shrinking", "name": "Headline"},
        {"k": "cell", "ref": "c1", "name": "Main map"},
        {"k": "text", "text": "Unnamed words"},
        {"k": "cell", "ref": "c1"},
        {"k": "rect", "name": "Callout"}])
    assert got == ["Headline", "Main map", "Text: Unnamed words",
                   "Figure: SST map", "Callout"]


def test_powerpoint_s_own_names_do_not_hide_the_words():
    got = _labels([
        {"k": "text", "text": "Results", "name": "TextBox 3"},
        {"k": "text", "text": "Methods", "name": "Title 1"},
        {"k": "text", "text": "Notes", "name": "Content Placeholder 2"},
        {"k": "text", "text": "Words", "name": "Google Shape 14"}])
    assert got == ["Text: Results", "Text: Methods", "Text: Notes",
                   "Text: Words"]


def test_a_caption_is_called_by_its_number():
    assert _labels([{"k": "text", "capOf": "f1",
                     "text": "Figure {fig}. Ice by month"}]) == [
        "Text: Figure 2. Ice by month"]
