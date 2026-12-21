"""Backlinks and mentions, in a real Chromium.

An open note shows the notes that link to it, each with the line its link is
in; the notes that name it without a link, each with Link, which makes the
name a link; and the presentations and logbooks it is linked in, each opening
at the place. A press on a note there opens it with a way back. Backlinks on
the ribbon shows or hides it all.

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

TITLES = [
    "Ocean heat content trends since 1990 in the North Atlantic subpolar gyre",
    "Sea ice extent anomalies", "Baseline period choice", "Reviewer two",
    "Figure 3 redraw", "Methods section", "Talk at EGU", "Data sources",
    "ERA5 reanalysis download notes", "Argo floats", "Uncertainty budget",
] + [f"Note number {i} with a title long enough to wrap on a card"
     for i in range(11, 45)]
LINK = '<a data-jn="k9">Argo floats</a>'


def _library(path):
    cards = [{"id": f"k{i}", "title": t, "text": f"Words of {t.lower()}.",
              "made": 1000 + i, "at": 1000 + i} for i, t in enumerate(TITLES)]
    cards[2].update(text="Use Argo floats for the baseline.",
                    html=f"<p>Use {LINK} for the baseline.</p>")
    cards[4].update(text="Redraw with\nthe Argo floats profiles beside it.",
                    html=f"<p>Redraw with</p><p>the {LINK} profiles beside "
                         "it.</p>")
    cards[5].update(text="The methods use argo floats and CTD casts.")
    cards[6].update(text="Argo floatsam is not a word.")
    page = {"name": "post-doc - Notes", "kind": "notes", "cards": cards,
            "slides": [{"layout": "blank", "panes": []}]}
    talk = {"name": "sea-ice", "slides": [
        {"layout": "blank", "panes": [], "annots": []},
        {"layout": "blank", "panes": [], "annots": [
            {"k": "text", "x": 8, "y": 8, "w": 40, "text": "Heading"},
            {"k": "text", "x": 50, "y": 40, "w": 40,
             "text": "Argo floats\nWords of argo floats.",
             "note": {"id": "k9", "p": "post-doc - Notes", "s": "x",
                      "c": ""}}]}]}
    log = {"name": "paper", "kind": "logbook", "page": "a4p",
           "flow": {"k": "text", "text": "Title\nArgo floats\nAfter.",
                    "html": "<p>Title</p><p data-nt=\"k9\"><b>Argo floats"
                            "</b></p><p>After.</p>"},
           "slides": [{"layout": "blank", "panes": [], "annots": []}]}
    proj = {"name": "post-doc", "kind": "binder", "slides": [],
            "at": "sea-ice", "play": "one", "dirs": [], "files": [],
            "members": [{"deck": d, "own": 1} for d in (
                "sea-ice", "paper", "post-doc - Notes")]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        page, talk, log, proj]}), encoding="utf-8")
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


def _open(pg, nid):
    pg.evaluate("i => document.querySelector(`.jn-card[data-id=${i}] "
                ".jn-words`).click()", nid)
    time.sleep(.8)


def _groups(pg):
    return pg.evaluate("""() => [...document.querySelectorAll(
        '.jn-modal .jn-refs-g')].map(g=>[g.querySelector('.jn-refs-h')
        .textContent,[...g.querySelectorAll('.jn-ref')].map(r=>[
          r.querySelector('.jn-ref-t').textContent,
          [...r.querySelectorAll('.jn-ref-l')].map(l=>l.innerHTML)])])""")


def test_an_open_note_shows_what_links_to_it(pg):
    _open(pg, "k9")
    g = _groups(pg)
    assert [x[0] for x in g] == ["Linked from2", "Mentioned in1",
                                 "Used in2"]
    # each note with the line its link is in, the link in bold
    assert g[0][1] == [
        ["Baseline period choice", ["Use <b>Argo floats</b> for the baseline."]],
        ["Figure 3 redraw", ["the <b>Argo floats</b> profiles beside it."]]]
    # named without a link (any case, as words: "floatsam" is not it)
    assert g[1][1] == [["Methods section",
                        ["The methods use <b>argo floats</b> and CTD casts."]]]
    # (by the file's name)
    assert g[2][1] == [["paper", ["Argo floats"]],
                       ["sea-ice", ["Argo floats"]]]
    # Link makes the naming a link: the note is linked from three now
    click(pg, ".jn-modal .jn-ref-link")
    time.sleep(.8)
    n5 = [n for n in pg.evaluate("SemApp.notesOf('post-doc - Notes')")
          if n["id"] == "k5"][0]
    assert '<a data-jn="k9">argo floats</a>' in n5["html"]
    assert [x[0] for x in _groups(pg)] == ["Linked from3", "Used in2"]
    # a press on one opens it, with Back to this note
    click(pg, ".jn-modal .jn-ref-go", text="Figure 3 redraw")
    time.sleep(.7)
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-title')"
                       ".value") == "Figure 3 redraw"
    assert pg.evaluate("document.querySelector('.jn-ed-back .jn-btn')"
                       ".textContent") == "Back to “Argo floats”"
    # a note no note links to shows nothing under it
    pg.keyboard.press("Escape")
    time.sleep(.5)
    _open(pg, "k10")
    assert pg.evaluate("document.querySelector('.jn-modal .jn-refs').hidden")
    pg.keyboard.press("Escape")
    time.sleep(.5)


def test_where_a_note_is_linked_in_opens_at_the_place(pg):
    _open(pg, "k9")
    click(pg, ".jn-modal .jn-ref-go", text="sea-ice")
    time.sleep(2)
    assert not pg.evaluate("!!document.querySelector('.jn-modal')")
    # the slide it is on, with it selected
    assert pg.evaluate("SemApp.deckState()") == {"name": "sea-ice",
                                                  "slide": 1}
    assert pg.evaluate("[...document.querySelectorAll('#deck-stage "
                       ".an-item.sel')].map(e=>e.dataset.idx)") == ["1"]
    pg.evaluate("SemApp.deckChoose('post-doc - Notes')")
    time.sleep(1.5)
    _open(pg, "k9")
    click(pg, ".jn-modal .jn-ref-go", text="paper")
    time.sleep(2)
    assert pg.evaluate("SemApp.deckState().name") == "paper"
    assert pg.evaluate("!!document.querySelector('.lb-live .lb-tx p.jn-here')")


def test_backlinks_on_the_ribbon_shows_or_hides_them(pg):
    btn = "#jn-backlinks"
    _open(pg, "k9")                      # an open note's
    click(pg, "#rbn-tab-view")           # on View
    assert pg.evaluate(f"document.querySelector('{btn}')"
                       ".getAttribute('aria-pressed')") == "true"
    click(pg, btn)
    time.sleep(.4)
    assert pg.evaluate(f"document.querySelector('{btn}')"
                       ".getAttribute('aria-pressed')") == "false"
    assert pg.evaluate("document.querySelector('.jn-modal .jn-refs').hidden")
    pg.keyboard.press("Escape")
    time.sleep(.4)
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1.5)
    pg.evaluate("SemApp.deckChoose('post-doc - Notes')")
    time.sleep(2)
    assert pg.evaluate(f"document.querySelector('{btn}')"
                       ".getAttribute('aria-pressed')") == "false"
    _open(pg, "k9")
    click(pg, "#rbn-tab-view")
    click(pg, btn)
    time.sleep(.3)
    assert not pg.evaluate(
        "document.querySelector('.jn-modal .jn-refs').hidden")
