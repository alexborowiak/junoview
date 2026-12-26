"""Undo on File control and on a project's own pages, in a real Chromium.

Undo there takes back one step of the project (a delete, a move, a photo
album's change) and leaves what was done since: a picture added, an album
made, the words written on a slide that was moved. It works from an
album's page as from File control, and a note being typed there keeps its
own Undo.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import center, click, dblclick
from test_picture_notes_and_albums_in_a_browser import (
    _ask,
    _new_album,
    _notes_view,
)
from test_project_picture_sources_in_a_browser import (
    B64,
    _show,
    page,
    site,
)

__all__ = ["page", "site"]

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _files(pg):
    return sorted(f["path"] for f in pg.evaluate("SemApp.projFiles()"))


def _albums(pg):
    names = {f["id"]: f["path"] for f in pg.evaluate("SemApp.projFiles()")}
    return [[a["name"], [names[p] for p in a["pics"]]]
            for a in pg.evaluate("SemApp.projAlbums()")]


def _add(pg, name, pic):
    pg.evaluate("([p,b])=>__jvPut(p,b)", ["src/" + name, B64[pic]])
    return pg.evaluate("p=>__jvUp(p,'')", "src/" + name)


def _on_file_control(pg):
    if not pg.evaluate("!!document.getElementById('deck-folder')"):
        click(pg, "#sht-contents")
    pg.wait_for_function("!!document.getElementById('deck-folder')",
                         timeout=8000)
    time.sleep(0.4)


def _keys(pg, keys):
    pg.keyboard.press(keys)
    time.sleep(0.8)


def _row(deck):
    return f'#deck-folder .fdp-row[data-deck="{deck}"] .ct-go'


def _slides(pg, deck):
    return pg.evaluate("""(n)=>parseInt(document.querySelector(
      '#deck-folder .fdp-row[data-deck="'+n+'"] .ct-c-n').textContent,10)""",
                       deck)


def _words(pg):
    return pg.evaluate("""()=>SemApp.deckPres().slides.map(s=>
      (s.annots||[]).map(a=>a.text||'').join(' '))""")


def test_what_came_after_a_delete_stays_when_it_is_undone(page):
    pg = page
    _on_file_control(pg)
    assert _files(pg) == ["images/map.png", "references.bib"]
    click(pg, "#deck-folder [data-key='f:fbib1']")
    pg.keyboard.press("Delete")
    _ask_yes(pg)
    assert _files(pg) == ["images/map.png"]
    _add(pg, "sun.png", "square")
    _new_album(pg, "Field season")
    assert _files(pg) == ["images/map.png", "sun.png"]
    _on_file_control(pg)
    _keys(pg, "Control+z")      # the delete: an upload is no step of it
    assert _files(pg) == ["images/map.png", "references.bib", "sun.png"]
    assert _albums(pg) == [["Field season", []]]
    _keys(pg, "Control+y")
    assert _files(pg) == ["images/map.png", "sun.png"]
    assert _albums(pg) == [["Field season", []]]


def _ask_yes(pg):
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    click(pg, "#ask-ok")
    time.sleep(0.5)


def test_undo_on_a_photo_albums_page(page):
    pg = page
    _add(pg, "sun.png", "square")
    aid = _new_album(pg, "Field season")
    _show(pg, "a:" + aid)
    click(pg, "#alb-add")
    pg.wait_for_function("!!document.getElementById('alb-pick')",
                         timeout=5000)
    for name in ("map.png", "sun.png"):
        click(pg, "#alb-pick .pjt-tile", text=name)
    click(pg, "#alb-pick-go")
    time.sleep(0.5)
    both = _albums(pg)
    assert both == [["Field season", ["images/map.png", "sun.png"]]]
    click(pg, "#deck-pfile button", 0, "Take out")
    assert len(_albums(pg)[0][1]) == 1
    _keys(pg, "Control+z")
    assert _albums(pg) == both
    assert pg.evaluate("""()=>document.querySelectorAll(
      '#deck-pfile .pfp-img-row').length""") == 2
    click(pg, "#deck-pfile button", 0, "Rename")
    _ask(pg, "Summer")
    assert _albums(pg)[0][0] == "Summer"
    _keys(pg, "Control+z")
    assert _albums(pg) == both
    # a note being typed has its own Undo, and the album stays as it is
    _notes_view(pg)
    click(pg, "#deck-pfile .pn-card .pn-text", 0)
    pg.keyboard.type("Dawn")
    _keys(pg, "Control+z")
    assert pg.input_value("#deck-pfile .pn-card .pn-text") != "Dawn"
    assert _albums(pg) == both


def test_a_slide_moved_goes_back_with_what_was_written_on_it(page):
    pg = page
    a, b = "Climate - Intro", "Climate - Results"
    _on_file_control(pg)
    was = _slides(pg, a), _slides(pg, b)
    click(pg, _row(a))
    tiles = f"#fdp-pv [data-key='d:{a}'] .fdp-tile"
    pg.wait_for_function("s=>!!document.querySelector(s)", arg=tiles,
                         timeout=8000)
    click(pg, tiles, 1)
    click(pg, "#deck-folder .fdp-pick button", text="Move to")
    click(pg, ".sh-menu .vw-opt", text="Results")
    time.sleep(0.4)
    assert (_slides(pg, a), _slides(pg, b)) == (was[0] - 1, was[1] + 1)
    dblclick(pg, _row(b))
    pg.wait_for_function("n=>SemApp.deckState().name===n"
                         "&&!document.getElementById('deck-folder')", arg=b,
                         timeout=8000)
    time.sleep(0.5)
    before = _words(pg)
    # words written on the slide that was moved, and on one that was not
    for i, w in ((len(before) - 1, "moved"), (0, "here all along")):
        click(pg, "#film-list .film-row", i)
        x, y, *_ = center(pg, "#deck-stage .annot-layer .an-item .an-tx")
        pg.mouse.dblclick(x, y)
        time.sleep(0.3)
        pg.keyboard.press("End")
        pg.keyboard.type(" " + w)
        pg.keyboard.press("Escape")
        pg.keyboard.press("Escape")
        time.sleep(0.4)
    after = _words(pg)
    assert "moved" in after[-1] and "here all along" in after[0], after
    _on_file_control(pg)
    _keys(pg, "Control+z")
    assert (_slides(pg, a), _slides(pg, b)) == was
    dblclick(pg, _row(b))
    time.sleep(0.8)
    assert _words(pg) == after[:-1]
    _show(pg, "d:" + a)
    pg.wait_for_function("n=>SemApp.deckState().name===n", arg=a,
                         timeout=8000)
    assert _words(pg)[1] == after[-1]
