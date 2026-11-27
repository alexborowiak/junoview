"""The graph of the notes, in a real Chromium.

Graph on the ribbon, and beside Grid and List, shows a notes page's
forty-five notes as dots joined by their links, each as big as its links make
it and in its note's colour. It is worked out before it is drawn and does not
move by itself (the machine asks for no motion). A dot dragged moves alone,
the paper drags, the wheel and Zoom in come closer, Fit shows it all; a press
on a dot opens its note; pointing lights a dot's neighbours and says its name;
a label narrows it, Every notes page in the project widens it, and Notes with
no links hides the lone ones. The keys go from dot to dot. A note's own graph
stands beside its backlinks.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import INIT, ROOT, click, launch, serve
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

N = 45


def _library(path):
    cards = []
    for i in range(N):
        cards.append({"id": f"k{i}", "title": f"Note {i} with a long title "
                      "about ocean heat", "text": f"Words {i}.",
                      "made": 1000 + i, "at": 1000 + i})
    # a hub every fifth note links to, and a chain of three; the rest alone
    for i in range(5, N, 5):
        cards[i]["html"] = '<p>See <a data-jn="k0">Note 0</a>.</p>'
    cards[1]["html"] = '<p><a data-jn="k2">2</a></p>'
    cards[2]["html"] = '<p><a data-jn="k3">3</a></p>'
    cards[0]["color"] = "teal"
    cards[0]["labels"] = ["project/alpha"]
    cards[5]["labels"] = ["project/alpha"]
    cards[10]["labels"] = ["project"]
    # two notes of a type of this page's own, by its name
    cards[3]["type"] = cards[4]["type"] = "tRecipe1"
    page = {"name": "post-doc - Notes", "kind": "notes", "cards": cards,
            "ntypes": [{"id": "tRecipe1", "name": "Recipe", "props": []}],
            "slides": [{"layout": "blank", "panes": []}]}
    other = {"name": "post-doc - Reading", "kind": "notes", "cards": [
        {"id": "r1", "title": "A paper", "text": "x", "made": 1, "at": 1,
         "html": '<p><a data-jn="k0">Note 0</a></p>'}],
        "slides": [{"layout": "blank", "panes": []}]}
    proj = {"name": "post-doc", "kind": "binder", "slides": [],
            "at": "post-doc - Notes", "play": "one", "dirs": [], "files": [],
            "members": [{"deck": d, "own": 1} for d in (
                "post-doc - Notes", "post-doc - Reading")]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        page, other, proj]}), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture()
def pg(site, tmp_path):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1300, "height": 820})
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site)
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.notesOf==='function'",
                           timeout=60000)
    time.sleep(1)
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(_library(tmp_path / "lib.json")))
    time.sleep(2)
    page.evaluate("SemApp.deckChoose('post-doc - Notes')")
    time.sleep(2)
    yield page
    assert not errors, errors
    ctx.close()
    browser.close()
    pw.stop()


def _graph(pg):
    return pg.evaluate("SemApp.notesGraph()")


def _dot(pg, nid):
    """Where a note's dot is drawn, in the page's coordinates."""
    return pg.evaluate("i => SemApp.notesGraphAt(i)", nid)


# the Graph beside Grid and List over the notes
GRAPH_B = ("[...document.querySelectorAll('.jn-seg .jn-btn')]"
           ".find(b=>b.textContent.trim()==='Graph')")


def test_graph_on_the_ribbon_shows_the_notes_and_their_links(pg):
    # Graph is beside Grid and List over the notes, and not on the ribbon as
    # well
    click(pg, ".jn-seg .jn-btn", text="Graph")
    time.sleep(1)
    assert pg.evaluate(GRAPH_B + ".getAttribute('aria-pressed')") == "true"
    assert pg.evaluate("!!document.querySelector('#deck-notes .jn-graph-cv')")
    assert not pg.evaluate("document.querySelectorAll('#deck-notes "
                           ".jn-card').length")
    g = _graph(pg)
    assert g["nodes"] == N and g["edges"] == 8 + 2
    assert "45 notes, 10 links" in pg.evaluate(
        "document.querySelector('.jn-gsay').textContent")
    # the dot with the most links is the biggest, in its note's colour
    assert g["r"]["k0"] > g["r"]["k1"] > g["r"]["k44"]
    # it does not move by itself: what is drawn now is what is drawn later
    before = _dot(pg, "k0")
    time.sleep(1.2)
    assert _dot(pg, "k0") == before
    if os.environ.get("JUNOVIEW_GRAPH_SHOT"):
        pg.screenshot(path=os.environ["JUNOVIEW_GRAPH_SHOT"])
    # pointing lights a dot and says its whole name
    a = _dot(pg, "k5")
    pg.mouse.move(a[0], a[1], steps=3)
    time.sleep(.3)
    assert pg.evaluate("document.querySelector('.jn-graph-tip').textContent"
                       ) == "Note 5 with a long title about ocean heat"
    # dragged, a dot moves alone
    others = _dot(pg, "k0")
    pg.mouse.down()
    pg.mouse.move(a[0] + 60, a[1] + 40, steps=6)
    pg.mouse.up()
    time.sleep(.3)
    b = _dot(pg, "k5")
    assert abs(b[0] - a[0] - 60) < 3 and abs(b[1] - a[1] - 40) < 3
    assert _dot(pg, "k0") == others
    assert not pg.evaluate("!!document.querySelector('.jn-modal')")
    # a press on a dot opens its note
    pg.mouse.click(b[0], b[1])
    time.sleep(.7)
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-title')"
                       ".value") == "Note 5 with a long title about ocean heat"
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # the wheel and Zoom in come closer; Fit shows it all. Fit first: the dot
    # dragged above can lie outside the first fit, as it does when the
    # calendar leaves this board its room
    click(pg, ".jn-gbar .jn-btn", text="Fit")
    time.sleep(.2)
    z0 = _graph(pg)["z"]
    c = pg.evaluate("""() => {const r=document.querySelector('.jn-graph-cv')
        .getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.move(c[0], c[1])
    pg.mouse.wheel(0, -400)
    time.sleep(.3)
    assert _graph(pg)["z"] > z0
    click(pg, ".jn-gbar .jn-btn", text="Fit")
    time.sleep(.2)
    assert abs(_graph(pg)["z"] - z0) < 1e-6
    click(pg, ".jn-gbar .jn-btn", text="Zoom in")
    assert _graph(pg)["z"] > z0


def test_the_graph_is_narrowed_and_widened(pg):
    click(pg, ".jn-seg .jn-btn", text="Graph")
    time.sleep(1)
    # on a notes page Home's Filter narrows the graph; the graph's own Label
    # and Type lists belong to a pane
    assert not pg.evaluate("""() => [...document.querySelectorAll(
        '.jn-gbar select')].some(s=>[...s.options].some(o=>o.value===
        'project'||o.value==='tRecipe1'))""")

    def filt(btn, words):
        pg.evaluate("document.querySelector('#rbn-tabs .rbn-tab[data-tab=home]')"
                    ".click()")
        time.sleep(.3)
        pg.evaluate(f"document.getElementById('{btn}').click()")
        time.sleep(.4)
        pg.evaluate("w => [...document.querySelectorAll('.jn-filtmenu button')]"
                    ".find(b=>b.textContent.trim()===w).click()", words)
        time.sleep(.6)
    # a label: the tag and the tags under it (#project has #project/alpha)
    filt("jn-f-lab", "project")
    assert _graph(pg)["nodes"] == 3
    filt("jn-f-lab", "Any label")
    # a type, by its name
    filt("jn-f-type", "Recipe")
    assert _graph(pg)["nodes"] == 2
    filt("jn-f-type", "Any type")
    click(pg, ".jn-glone input")
    time.sleep(.6)
    assert _graph(pg)["nodes"] == 8 + 1 + 3
    click(pg, ".jn-glone input")
    time.sleep(.6)
    # every notes page in the project: the other page's note, linked to k0
    pg.evaluate("""() => {const s=[...document.querySelectorAll(
        '.jn-gbar select')].find(s=>[...s.options].some(o=>o.value==='all'));
        s.value='all';s.dispatchEvent(new Event('change'));}""")
    time.sleep(.6)
    g = _graph(pg)
    assert g["nodes"] == N + 1 and g["edges"] == 11
    # the keys: the arrows go from dot to dot, Enter opens one
    pg.evaluate("document.querySelector('.jn-graph-cv').focus()")
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("ArrowRight")
    time.sleep(.2)
    assert _graph(pg)["key"] >= 0
    pg.keyboard.press("Enter")
    time.sleep(.6)
    assert pg.evaluate("!!document.querySelector('.jn-modal')")
    pg.keyboard.press("Escape")
    time.sleep(.4)
    # Grid is the cards again
    click(pg, ".jn-seg .jn-btn", text="Grid")
    time.sleep(.6)
    assert pg.evaluate("document.querySelectorAll('#deck-notes .jn-card')"
                       ".length") > 10
    assert pg.evaluate(GRAPH_B + ".getAttribute('aria-pressed')") == "false"


def test_a_notes_own_graph_is_beside_its_backlinks(pg):
    pg.evaluate("document.querySelector('.jn-card[data-id=k0] .jn-words')"
                ".click()")
    time.sleep(1)
    side = pg.evaluate("""() => {const s=document.querySelector(
        '.jn-modal .jn-refs-side');return s&&!s.hidden&&
        !!s.querySelector('canvas');}""")
    assert side
    assert pg.evaluate("document.querySelector('.jn-modal .jn-refs-side "
                       "canvas').getAttribute('aria-label')").startswith(
        "The notes linked to this one: ")
    pg.keyboard.press("Escape")
    time.sleep(.4)
    # a note with no links has none
    pg.evaluate("document.querySelector('.jn-card[data-id=k44] .jn-words')"
                ".click()")
    time.sleep(1)
    # nothing under it at all when nothing links to it
    assert pg.evaluate("(()=>{const s=document.querySelector("
                       "'.jn-modal .jn-refs-side');return !s||!s.offsetParent"
                       "||s.hidden;})()")
