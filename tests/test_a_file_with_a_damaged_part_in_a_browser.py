"""A presentation file with damaged parts opened in a real Chromium: it is
drawn and shown with what could be read, and a file that is none says so in
plain words.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os

import pytest

from app_browser_helpers import app, chromium

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

# as a script or a merge done by hand might leave one
DAMAGED = {"name": "Report", "slides": [
    None,
    {"layout": "blank", "panes": None, "annots": [
        {"k": "text", "oid": "t", "x": 5, "y": 5, "w": 40, "text": 2024,
         "size": 6},
        None,
        {"k": "table", "oid": "tb", "x": 5, "y": 30, "w": 40, "h": 30,
         "rows": [["Year", "Ships"], None, [2023, 41]]},
        {"k": "rect", "oid": "r", "x": 60, "y": 5, "w": 20, "h": 20,
         "fill": 1, "grad": {"type": "linear", "ang": 0,
                             "stops": [None, {"o": 1, "c": "#ff0000"}]}}]},
    {"layout": "blank", "panes": [], "annots": [
        {"k": "chart", "oid": "c", "x": 5, "y": 5, "w": 60, "h": 60,
         "ct": "bar", "cats": [2022, 2023], "series": [
             None, {"name": 7, "ys": [1, 2]}]}, 12]}],
    "masters": {"m1": None}, "guides": {"x": ["a", 50], "b": [" "]}}


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


HOME = {"name": "home", "slides": [{"layout": "blank", "panes": [],
                                    "annots": []}]}
EDITING = "document.getElementById('deck').classList.contains('editing')"


def _choose(pg, name: str, text: str) -> None:
    """a file picked where the browser has no picker of its own"""
    pg.evaluate("""([n,t])=>{const d=new DataTransfer();
      d.items.add(new File([t],n,{type:'application/json'}));
      const f=document.getElementById('deckfile');f.files=d.files;
      f.dispatchEvent(new Event('change',{bubbles:true}));}""", [name, text])


def test_it_opens_and_is_shown_with_what_could_be_read(browser, tmp_path):
    with app(browser, tmp_path, [HOME], name="home") as pg:
        _choose(pg, "Report.json", json.dumps(DAMAGED))
        pg.wait_for_function("SemApp.deckPres().name==='Report'")
        assert pg.evaluate(
            "SemApp.deckPres().slides.map(s=>s.annots.map(a=>a.k))") == [
                ["text", "table", "rect"], ["chart"]]
        item = '#deck-stage .annot-layer .an-item[data-idx="%d"] '
        pg.wait_for_selector(item % 2)
        says = """s=>[...document.querySelectorAll(s)]
          .map(c=>c.textContent.trim())"""
        # (its place in the reading order is written on it as well)
        assert pg.evaluate(says, item % 0)[0].startswith("2024")
        assert pg.evaluate(says, item % 1 + "tr > *") == [
            "Year", "Ships", "2023", "41"]
        # and played, to the end: the second slide's chart is there
        pg.keyboard.press("F5")
        pg.wait_for_function("!" + EDITING)
        pg.keyboard.press("ArrowRight")
        pg.wait_for_selector("#deck-stage .an-chartsvg")
        pg.keyboard.press("Escape")
        pg.wait_for_function(EDITING)


def test_a_file_that_is_none_says_so(browser, tmp_path):
    with app(browser, tmp_path, [HOME], name="home") as pg:
        _choose(pg, "half.junoview", '{"junoview": 1, "presentations": [{')
        pg.wait_for_function(
            """()=>{const t=document.getElementById('deck-toast');
              return t&&!t.hidden&&/is damaged/.test(t.textContent);}""")
        said = pg.evaluate(
            "document.getElementById('deck-toast').textContent")
        assert ("half.junoview is damaged, or it is not a Junoview file."
                in said), said
        assert pg.evaluate("SemApp.deckPres().name") == "home"
