"""A notes list linked into a slide or a logbook follows the notes it picks.

Link in must follow the notes the list picks, not only the note's own text
(jnSig), or the linked list goes stale.

In a project of a notes page of forty-five notes, a talk and a logbook: the
note Reading holds a notes list of the books by title (Dune, Foundation,
Hyperion). Linked into a slide with the Notes pane's Link in, the box lists
the three. A book added, Dune renamed Dune Messiah and Foundation made no
longer a book (one at a time, as the notes page would): the box lists Dune
Messiah, Hyperion and Neuromancer, in that order, after each change as it is.
Kept: after a reload the box says the same. Linked into a logbook's page, the
same changes reach its paragraphs. A note linked in with no list is not drawn
again by any of this.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import INIT, ROOT, click, deck, launch, serve
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PAGE = "post-doc - Notes"
LIST = ('<p>Books:</p><p><a data-nq="t=book&amp;s=title">Notes list</a></p>')


def _library(path):
    cards = [{"id": f"k{i}", "title": f"Note {i}: what the reviewers said "
              f"about the September sea ice figure and the baseline we chose",
              "text": "A line of words.", "made": 1000 + i, "at": 1000 + i}
             for i in range(45)]
    cards[3].update(title="Dune", type="book", at=2003,
                    props={"author": "Herbert", "year": 1965})
    cards[4].update(title="Foundation", type="book", at=2004,
                    props={"author": "Asimov", "year": 1951})
    cards[5].update(title="Hyperion", type="book", at=2005,
                    props={"author": "Simmons", "year": 1989})
    cards[9].update(title="Reading", text="Books:\nNotes list", html=LIST)
    cards[12].update(title="Plain note", text="Words of its own.")
    page = {"name": PAGE, "kind": "notes", "cards": cards,
            "slides": [{"layout": "blank", "panes": []}]}
    talk = deck("sea-ice", 2)
    log = deck("paper", 1)
    log.update(kind="logbook", page="a4p",
               flow={"k": "text", "text": "Title\n\nSome words."})
    log["slides"][0]["annots"] = []
    proj = {"name": "post-doc", "kind": "binder", "slides": [],
            "at": "sea-ice", "play": "one", "dirs": [], "files": [],
            "members": [{"deck": d, "own": 1}
                        for d in ("sea-ice", "paper", PAGE)]}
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


def _boot(page):
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1)


@pytest.fixture()
def pg(site, tmp_path):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1300, "height": 860})
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site)
    _boot(page)
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(_library(tmp_path / "lib.json")))
    time.sleep(2)
    yield page
    assert not errors, errors
    ctx.close()
    browser.close()
    pw.stop()


def _do(pg, ops):
    pg.evaluate("([p,o]) => SemApp.notesDo(p,o)", [PAGE, ops])
    time.sleep(.8)


CHANGES = [
    # a book added
    ([{"k": "put", "note": {"id": "k50", "title": "Neuromancer",
                            "type": "book", "text": "", "made": 3000,
                            "at": 3000}}],
     ["Dune", "Foundation", "Hyperion", "Neuromancer"]),
    # a book renamed
    ([{"k": "set", "ids": ["k3"], "f": {"title": "Dune Messiah"}}],
     ["Dune Messiah", "Foundation", "Hyperion", "Neuromancer"]),
    # a note that is no longer a book
    ([{"k": "set", "ids": ["k4"], "f": {"type": None}}],
     ["Dune Messiah", "Hyperion", "Neuromancer"]),
]


def _box_books(pg):
    boxes = [a for a in pg.evaluate("SemApp.deckAnnots()")
             if (a.get("note") or {}).get("id") == "k9"]
    assert len(boxes) == 1, boxes
    return boxes[0]["text"].split("\n")[2:]


def test_a_list_linked_into_a_slide_follows(pg):
    pg.evaluate("n => SemApp.deckChoose(n)", "sea-ice")
    time.sleep(1.5)
    pg.evaluate("document.querySelector('#rbn-tabs .rbn-tab[data-tab=images]')"
                ".click()")
    time.sleep(.4)
    click(pg, "#et-notes")
    time.sleep(.8)
    for nid in ("k9", "k12"):
        pg.evaluate(f"document.querySelector('#jnpane .jn-card[data-id=\"{nid}\"]')"
                    ".scrollIntoView({block:'center'})")
        time.sleep(.3)
        click(pg, f'#jnpane .jn-card[data-id="{nid}"] .jn-use .jn-btn',
              text="Link in")
        time.sleep(.8)
    assert _box_books(pg) == ["Dune", "Foundation", "Hyperion"]
    plain = [a for a in pg.evaluate("SemApp.deckAnnots()")
             if (a.get("note") or {}).get("id") == "k12"][0]
    for ops, want in CHANGES:
        _do(pg, ops)
        assert _box_books(pg) == want, (ops, _box_books(pg))
        # what is on the slide says so too
        shown = pg.evaluate("""() => [...document.querySelectorAll(
          '#deck-stage .annot-layer .an-tx')].map(e=>e.innerText)
          .filter(t=>t.indexOf('Books:')>=0)[0]""")
        assert all(w in shown for w in want), shown
    # the note with no list was not drawn again
    now = [a for a in pg.evaluate("SemApp.deckAnnots()")
           if (a.get("note") or {}).get("id") == "k12"][0]
    assert now["note"]["s"] == plain["note"]["s"]
    # kept
    time.sleep(1.5)
    pg.reload()
    _boot(pg)
    pg.evaluate("SemApp.deckChoose('sea-ice')")
    time.sleep(1.8)
    assert _box_books(pg) == ["Dune Messiah", "Hyperion", "Neuromancer"]


PAGE_EDGES = """(()=>{const s=document.querySelector('#deck-stage .slide'),
  p=document.getElementById('jnpane'),r=s.getBoundingClientRect();
  return [Math.round(r.left),Math.round(r.right),
    p&&!p.hidden?Math.round(p.getBoundingClientRect().right):null];})()"""


def _notes_pane(pg):
    pg.evaluate("document.getElementById('et-notes').click()")
    time.sleep(1.2)
    return pg.evaluate(PAGE_EDGES)


def test_a_logbooks_page_clears_the_quick_note_panel(pg):
    """The page, words and all, stands clear of the Quick note panel beside
    it. With the panel gone it is centred in the room there is; a zoom
    chosen by hand is kept, with the panel and without."""
    pg.evaluate("n => SemApp.deckChoose(n)", "paper")
    time.sleep(2)
    left, right, pane = _notes_pane(pg)
    assert pane is not None and left >= pane, (left, right, pane)
    beside, wide = left, right - left
    left, right, pane = _notes_pane(pg)
    assert pane is None and 0 < left < beside, (beside, left)
    assert right <= 1300 and right - left >= wide, (left, right)
    pg.evaluate("document.getElementById('zoom-in').click()")
    time.sleep(.8)
    left, right, _pane = pg.evaluate(PAGE_EDGES)
    big = right - left
    assert big > wide
    left, right, pane = _notes_pane(pg)
    assert pane is not None and left >= pane, (left, right, pane)
    assert abs(right - left - big) <= 1      # each edge is rounded
    _notes_pane(pg)


def test_a_list_linked_into_a_logbook_follows(pg):
    pg.evaluate("n => SemApp.deckChoose(n)", "paper")
    time.sleep(2)
    at = pg.evaluate("""() => {const p=[...document.querySelectorAll(
      '.lb-live .lb-tx p')]
        .find(p=>p.textContent.includes('Some words'));
        const r=p.getBoundingClientRect();return [r.left+30,r.top+r.height/2];}""")
    pg.mouse.click(at[0], at[1])
    time.sleep(.4)
    pg.evaluate("SemApp.notesPutIn(['k9'],true)")
    time.sleep(1.2)

    def books():
        return pg.evaluate("""() => [...document.querySelectorAll(
          '.lb-live .lb-tx p[data-nt="k9"]')].map(p=>p.textContent.trim())""")[2:]
    assert books() == ["Dune", "Foundation", "Hyperion"], books()
    for ops, want in CHANGES:
        _do(pg, ops)
        assert books() == want, (ops, books())
