"""Every link type wears an icon, and the types sit in plain groups.

The non-positional link types need proper icons, not just differently
coloured lines, and the groups are by what they link: position, text,
background, dimensions and so on.

The rules are read from the deck as it ships: the groups cover every type
exactly once, and every type outside Position names an icon the chrome's
icon table really has (a missing name would draw nothing and fall back to
the old coloured stroke).
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_var
from junoview import assets
from junoview.branding import icons_map


def _lifted(name: str):
    """Evaluate one top-level var of the shipped deck, as JSON."""
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = lift_var(assets.deck_js(), name)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(src + "\nconsole.log(JSON.stringify(" + name + "));",
                     encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_groups_are_named_for_kinds_of_thing():
    groups = _lifted("LNK_TYPE_GROUPS")
    assert [g[0] for g in groups] == [
        "Content and animation", "Text", "Background and border", "Picture",
        "Size and rotation", "Position"]


def test_every_type_is_in_exactly_one_group():
    groups = _lifted("LNK_TYPE_GROUPS")
    types = [r[0] for r in _lifted("LNK_TYPES")]
    listed = [k for g in groups for k in g[1]]
    assert sorted(listed) == sorted(types)
    assert len(listed) == len(set(listed))


def test_position_holds_exactly_the_edge_rows():
    groups = dict((g[0], g[1]) for g in _lifted("LNK_TYPE_GROUPS"))
    edges = [r[0] for r in _lifted("LNK_TYPES") if len(r) > 3]
    assert groups["Position"] == edges


def test_every_type_outside_position_has_a_real_icon():
    icons = _lifted("LNK_TYPE_IC")
    have = icons_map()
    for r in _lifted("LNK_TYPES"):
        if len(r) > 3:          # the edges keep their alignment drawings
            continue
        assert r[0] in icons, r[0]
        assert icons[r[0]] in have, (r[0], icons[r[0]])


def test_the_grid_and_the_filter_both_draw_the_icon():
    out = assets.deck_js()
    assert "  function lnkTypeMark(row,k){" in out
    assert "        } else lnkTypeMark(row,r[0]);" in out
    assert "        if(!r[3]) lnkTypeMark(fr,key);" in out
    # drawn in the type's line colour, so the colour cue stays
    assert "span.style.setProperty('--lnk',LNK_COL[k]);" in out
    assert re.search(r"\.lnk-ic\{[^}]*color:var\(--lnk\)", assets.deck_css())
