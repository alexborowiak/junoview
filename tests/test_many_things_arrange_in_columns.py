"""A poster's words and figures, arranged, stand in columns.

One row under the figures, shared by every text box, squeezed a poster's
paragraphs into slivers. columnFlow is run here as it ships.
"""

from __future__ import annotations

import json
import subprocess

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn


def _flow(tmp_path, items, cols, room, gap):
    engine = js_engine()
    if not engine:
        pytest.skip("no JavaScript engine here")
    src = assets.deck_js()
    js = "\n".join(lift_fn(src, f)
                   for f in ("columnFlow", "columnFoot", "columnTry"))
    call = ",".join(json.dumps(v) for v in (items, cols, room, gap))
    path = tmp_path / "flow.js"
    path.write_text(f"{js}\nconsole.log(JSON.stringify(columnFlow({call})));",
                    encoding="utf-8")
    cmd, env = engine
    run = subprocess.run([*cmd, str(path)], capture_output=True,
                         encoding="utf-8", timeout=60, env=env)
    assert run.returncode == 0, run.stderr
    return {q["i"]: q for q in json.loads(run.stdout)}


ITEMS = [{"i": 0, "h": 3, "tie": True}, {"i": 1, "h": 20},
         {"i": 2, "h": 3, "tie": True}, {"i": 3, "h": 40, "fig": True},
         {"i": 4, "h": 3, "tie": True}, {"i": 5, "h": 25},
         {"i": 6, "h": 60, "fig": True}]


def test_it_all_fits_and_nothing_is_on_top_of_anything(tmp_path):
    got = _flow(tmp_path, ITEMS, 3, 70, 3)
    assert len(got) == len(ITEMS)
    for i, q in got.items():
        assert q["y"] + q["h"] <= 70.02
        after = got.get(i + 1)
        if after and after["c"] == q["c"]:
            assert after["y"] >= q["y"] + q["h"]
    assert [got[i]["c"] for i in range(7)] == sorted(
        got[i]["c"] for i in range(7))


def test_a_heading_stays_with_what_it_heads(tmp_path):
    for room in (45, 60, 90):
        got = _flow(tmp_path, ITEMS, 3, room, 3)
        for i in (0, 2, 4):
            assert got[i]["c"] == got[i + 1]["c"]


def test_figures_give_way_and_words_keep_their_height(tmp_path):
    got = _flow(tmp_path, ITEMS, 2, 60, 3)
    assert got[6]["h"] < 60
    assert got[1]["h"] == 20 and got[5]["h"] == 25
    roomy = _flow(tmp_path, ITEMS, 3, 200, 3)
    assert roomy[6]["h"] == 60
