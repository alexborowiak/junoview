"""A collection and a saved view have pages of their own, and no slides.

Opening the file of one shows that page, from the editor and from Home, and
never the slide editor. Nothing opened over one gives it a slide or marks it
as edited: an empty project puts it down first. A view is saved of a
notebook, and not of a collection or a code trail.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from app_browser_helpers import app, chromium

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _collection(*notes: str) -> dict:
    return {"name": "Things", "kind": "collection", "slides": [],
            "items": [{"id": f"i{n}", "k": "note", "md": md}
                      for n, md in enumerate(notes)]}


VIEW = {"name": "Short view", "kind": "view", "slides": [], "nb": "nb",
        "view": {}}
TALK = {"name": "Talk", "slides": [
    {"layout": "blank", "panes": [], "sid": "s1", "annots": []}]}
EMPTY = {"name": "Empty project", "kind": "binder", "slides": [],
         "members": []}
# a project whose only file is on another computer
AWAY = {"name": "Elsewhere", "kind": "binder", "slides": [],
        "members": [{"deck": "Not here", "own": 1}]}
AT = """()=>{const p=SemApp.deckPres();
  return {name:p.name,slides:(p.slides||[]).length,
    editor:!document.getElementById('deck').hidden,
    page:[...document.querySelectorAll('.coltab')].filter(e=>e.offsetWidth)
      .map(e=>e.innerText).join(' ')};}"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _open(pg, record: dict, answer: str = "") -> None:
    """Its file opened, with ``answer`` to what is asked, if anything."""
    pg.evaluate("""([t,n])=>{const d=new DataTransfer(),
        i=document.getElementById('deckfile');
      d.items.add(new File([t],n));i.files=d.files;
      i.dispatchEvent(new Event('change',{bubbles:true}));}""",
                [json.dumps({"junoview": 1, "presentations": [record]}),
                 record["name"] + ".junoview.html"])
    pg.wait_for_timeout(1500)
    asks = pg.evaluate("()=>!document.getElementById('ask-dlg').hidden")
    assert asks == bool(answer)
    if answer:
        pg.evaluate("""t=>[...document.querySelectorAll(
          '#ask-dlg .aa-foot button')].find(b=>b.offsetWidth
            &&b.textContent.trim()===t).click()""", answer)
        pg.wait_for_timeout(1800)


@pytest.mark.parametrize("start", ["editor", "home"])
def test_its_own_file_opens_on_its_page(browser, tmp_path, start):
    with app(browser, tmp_path, [TALK], name="Talk") as pg:
        if start == "home":
            pg.evaluate("SemApp.goHome(true)")
            pg.wait_for_timeout(900)
        _open(pg, _collection("The first thing"))
        at = pg.evaluate(AT)
        assert (at["name"], at["slides"], at["editor"]) == \
            ("Things", 0, False), at
        assert "The first thing" in at["page"]
        _open(pg, VIEW)
        at = pg.evaluate(AT)
        assert (at["name"], at["slides"], at["editor"]) == \
            ("Short view", 0, False), at


def test_what_is_said_when_a_file_opens(browser, tmp_path):
    """A view shows its notebook, so while that one is closed what is said
    is which notebook to open, whichever way the file came."""
    said = "()=>document.getElementById('deck-toast').textContent.trim()"
    shut = ("\u201c%s\u201d is a view of the notebook nb, which is not open: "
            "open the notebook first")
    with app(browser, tmp_path, [TALK], name="Talk") as pg:
        _open(pg, _collection("The first thing"))
        assert pg.evaluate(said).startswith("Opened. ")
        _open(pg, VIEW)
        assert pg.evaluate(said) == shut % "Short view"
        # and from a link
        for record, says in (
                ({**_collection("Another"), "name": "More things"},
                 "Opened \u201cMore things\u201d"),
                ({**VIEW, "name": "Long view"}, shut % "Long view")):
            pg.evaluate("t=>{SemDeckImport(t,false);}", json.dumps(
                {"junoview": 1, "presentations": [record]}))
            assert pg.evaluate(said) == says


def test_one_replaced_by_its_file_is_drawn_again(browser, tmp_path):
    with app(browser, tmp_path, [TALK, _collection("The first thing")],
             name="Talk") as pg:
        pg.evaluate("SemApp.deckChoose('Things')")
        pg.wait_for_timeout(1200)
        assert "The first thing" in pg.evaluate(AT)["page"]
        _open(pg, _collection("The first thing", "One more"),
              "Replace your copy")
        at = pg.evaluate(AT)
        assert "One more" in at["page"] and not at["editor"], at


@pytest.mark.parametrize("project", ["Empty project", "Elsewhere"])
@pytest.mark.parametrize("record", [_collection("The first thing"), VIEW],
                         ids=["collection", "saved view"])
def test_a_project_with_nothing_to_show_puts_it_down(
        browser, tmp_path, record, project):
    """Such a project opens on its page over a blank slide, which is never
    the collection's or the view's own."""
    with app(browser, tmp_path, [TALK, record, EMPTY, AWAY],
             name="Talk") as pg:
        name = record["name"]
        pg.evaluate("n=>SemApp.deckChoose(n)", name)
        pg.wait_for_timeout(1200)
        pg.evaluate("n=>SemApp.deckChoose(n)", project)
        pg.wait_for_timeout(1500)
        assert pg.evaluate("()=>!!document.getElementById('deck-folder')")
        assert pg.evaluate(AT)["name"] != name
        pg.wait_for_timeout(2500)
        saved = json.loads((tmp_path / "junoview_project.json").read_text(
            encoding="utf-8"))["presentations"]
        assert [d.get("slides") for d in saved if d["name"] == name] == [[]]
        # and it opens again as it was
        pg.evaluate("n=>SemApp.deckChoose(n)", name)
        pg.wait_for_timeout(1200)
        at = pg.evaluate(AT)
        assert (at["name"], at["slides"], at["editor"]) == (name, 0, False)


def test_a_view_is_saved_of_a_notebook(browser, tmp_path):
    """a collection's tab, or a code trail's, is none a view could open again"""
    shown = """()=>['ab-newview','ab-collect'].map(
      i=>document.getElementById(i).offsetWidth>0)"""
    example = (Path(__file__).parents[1] / "examples"
               / "example_climate_analysis.ipynb")
    with app(browser, tmp_path, [TALK, _collection("A note")], name="Talk",
             notebook=json.loads(example.read_text(encoding="utf-8"))) as pg:
        pg.evaluate("SemApp.activate('nb')")
        pg.wait_for_timeout(700)
        assert pg.evaluate(shown) == [True, True]
        # a code trail's cells can be collected
        pg.evaluate("SemTrace.open('nb',"
                    "document.querySelector('[data-trace]').dataset.trace)")
        pg.wait_for_timeout(700)
        assert pg.evaluate("SemApp.shells[SemApp.active].trace")
        assert pg.evaluate(shown) == [False, True]
        pg.evaluate("SemApp.deckChoose('Things')")
        pg.wait_for_timeout(900)
        assert "A note" in pg.evaluate(AT)["page"]
        assert pg.evaluate(shown) == [False, False]
        # nor by the command itself, which asks for a notebook
        pg.evaluate("document.getElementById('pr-newview').click()")
        pg.wait_for_timeout(500)
        assert pg.evaluate("document.getElementById('ask-dlg').hidden")
        assert not pg.evaluate("document.body.classList.contains('styling')")
        pg.evaluate("SemApp.activate('nb')")
        pg.wait_for_timeout(500)
        assert pg.evaluate(shown) == [True, True]
