# ruff: noqa: F811
"""Choosing a tool leaves the slide's layer as it was.

setTool must not replace the layer's whole class, which would drop what the
layer wears besides its tool: an-spill (what is past the page's edge is seen
while editing, to drag it back), has-blend (a blended object mixes with the
page and nothing else) and an-spotlit (a focus effect being played).

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium

TALK = {"name": "talk", "slides": [{"layout": "blank", "sid": "s0",
    "bg": "#ffffff", "annots": [
        {"k": "rect", "shape": "rect", "x": 85, "y": 40, "w": 30, "h": 20,
         "fill": 1, "fillc": "#2266cc", "color": "none"},
        {"k": "rect", "shape": "rect", "x": 10, "y": 10, "w": 20, "h": 20,
         "fill": 1, "fillc": "#20a040", "color": "none",
         "blend": "multiply"}]}]}
CLS = "[...document.querySelector('#deck-stage .annot-layer').classList]"


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _past_the_edge(pg):
    """Is the part of the box past the page's right edge on the screen?"""
    return pg.evaluate("""()=>{const it=document.querySelector(
      '#deck-stage .annot-layer [data-idx="0"]'),r=it.getBoundingClientRect(),
      s=document.querySelector('#deck-stage .slide').getBoundingClientRect();
      const x=Math.round(s.right+8),y=Math.round(r.top+r.height/2);
      const e=document.elementFromPoint(x,y);
      return !!(e&&e.closest&&e.closest('[data-idx="0"]'));}""")


def test_a_tool_keeps_an_spill_and_has_blend(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        was = pg.evaluate(CLS)
        assert "an-spill" in was and "has-blend" in was, was
        assert _past_the_edge(pg)
        for door in ("line", "arrow", "draw", "table"):
            pg.evaluate(f"document.querySelector('.et[data-tool=\"{door}\"]')"
                        ".click()")
            pg.wait_for_timeout(250)
            got = pg.evaluate(CLS)
            assert "an-spill" in got and "has-blend" in got, (door, got)
            assert f"tool-{door}" in got and len(
                [c for c in got if c.startswith("tool-")]) == 1, got
            assert _past_the_edge(pg), door
            # Escape puts the tool down, and the layer is as it was
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(250)
            got = pg.evaluate(CLS)
            assert "tool-select" in got and "an-spill" in got, got
        pg.screenshot(path=str(tmp_path / "tool.png"))
