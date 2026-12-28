"""The auto-hidden ribbon comes down in front of the slide.

The bar was z-index 1 (the strip 2) and nothing between it and the slide
makes a stacking context, so the slide's own layers were ranked against the
bar directly: `.annot-layer` at 6 painted the text boxes and frames a
peeking bar overlaps on top of it.

These pin the ranking rather than one number: the bar must beat everything
the stage and the slide column put under it, and lose to the strip and the
title row it parks behind.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

import junoview.assets as assets
from helpers_js import js_engine, lift_fn


def _z(css: str, head: str) -> int:
    """The z-index declared in the rule that starts with `head`."""
    i = css.index(head)
    body = css[i:css.index("}", i)]
    m = re.search(r"z-index:(\d+)", body)
    assert m, f"no z-index in {head!r}"
    return int(m.group(1))


def test_the_peeking_ribbon_outranks_the_slide_and_the_column():
    css = assets.deck_css()
    bar = _z(css, ".deck.editing.rbn-auto>.edit-tools{")
    # the slide's layers, ranked in the deck's own stacking context
    assert bar > _z(css, ".annot-layer{position:absolute;")
    assert bar > _z(css, ".deck-count{")
    # the auto-hidden slide column, which a peeking bar overlaps too
    assert bar > _z(css, ".deck.editing.film-auto>.deck-create{")


def test_the_ribbon_still_parks_behind_the_strip_and_the_title_row():
    css = assets.deck_css()
    bar = _z(css, ".deck.editing.rbn-auto>.edit-tools{")
    assert bar < _z(css, ".deck-qat,.deck-top,.rbn-tabs{")
    assert bar < _z(css, ".deck-qat{z-index:")
    # the strip is not cut down to sit just over a bar at 1: at 2 it would
    # rank under the bar it has to hide
    assert ".rbn-auto>.rbn-tabs{" not in css


def test_the_column_handles_tie_the_bar_and_come_first():
    """At an equal z-index the later element paints on top, so the two
    resize handles (130) must come before the bar in the markup."""
    css = assets.deck_css()
    bar = _z(css, ".deck.editing.rbn-auto>.edit-tools{")
    html = assets.load("html/deck.html")
    for handle in ("film-resize", "dc-resize"):
        assert _z(css, f"\n.{handle}{{") <= bar
        assert html.index(f'id="{handle}"') < html.index('id="edit-tools"')


def test_the_shelf_is_an_opaque_part_of_the_peeking_ribbon():
    """The shelf is the peeking ribbon's second row, so it cannot rely on
    transformed-parent compositing to hide the slide beneath it."""
    css = assets.deck_css()
    start = css.index(".rbn-shelf{min-width:0;display:flex;")
    rule = css[start:css.index("}", start)]
    assert "background:var(--chrome-1,#0e1926);" in rule


MENU_SCRIPT = """
var inBar={}, kid={}, far={};
var bar={contains:function(n){return n===inBar||n===kid;}};
var overlayStack=[], got=[];
got.push(ribbonMenuOpen(bar));                         /* nothing open */
overlayStack=[{btn:far,menu:far}];
got.push(ribbonMenuOpen(bar));                         /* someone else's */
overlayStack=[{btn:inBar,menu:far}];
got.push(ribbonMenuOpen(bar));                         /* floated out */
overlayStack=[{btn:null,menu:kid}];
got.push(ribbonMenuOpen(bar));                         /* its own menu */
overlayStack=[{btn:inBar,menu:far},{btn:far,menu:far}];
got.push(ribbonMenuOpen(bar));                         /* a child of one */
console.log(JSON.stringify(got));
"""


def test_a_menu_the_peeking_bar_opened_keeps_it_down():
    """A menu the bar opened holds it down. Paste's menu hangs below the
    bar, and moving to its last row (more than 40px under the bar) must not
    roll the bar up and the menu with it."""
    src = assets.deck_js()
    body = lift_fn(src, "initRibbonAuto")
    assert body.index("if(ribbonMenuOpen(bar)) return;") \
        < body.index("deckEl.classList.remove('rbn-peek');")
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(lift_fn(src, "ribbonMenuOpen") + MENU_SCRIPT,
                     encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    got = json.loads([ln for ln in r.stdout.splitlines()
                      if ln.startswith("[")][-1])
    assert got == [False, False, True, True, True]
