"""Undo on File control and on a project's own pages, in a real Chromium.

Undo there takes back one step of the project (a delete, a move, a new name,
a photo album's change, or what was made: a folder, a file, a duplicate, files
added, a copy, an album) and leaves what was done since: a picture's notes,
the words written on a slide that was moved, a new file that was worked on.
Each project has its own. It works from an album's page as from File control,
and a note being typed there keeps its own Undo.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import base64
import json
import os
import time

import pytest

from decks_browser_helpers import (
    center,
    click,
    dblclick,
    kept_versions,
)
from test_a_projects_file_opened_again_in_a_browser import _answer, _open
from test_picture_notes_and_albums_in_a_browser import (
    _ask,
    _new_album,
    _notes_view,
)
from test_picture_reuse_in_a_project_in_a_browser import PASTE_FILE
from test_project_picture_sources_in_a_browser import (
    B64,
    _on_disk,
    _put_on_slide,
    _save_into,
    _show,
    page,
    site,
)

__all__ = ["page", "site"]

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


# whether picture [id] is stored with these bytes
STORED_PIC = """async ([id,b64])=>{
  const db=await new Promise((r,j)=>{const q=indexedDB.open('junoview');
    q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});
  const all=k=>new Promise((r,j)=>{const t=db.transaction('handles',
    'readonly').objectStore('handles')[k]();
    t.onsuccess=()=>r(t.result);t.onerror=()=>j(t.error);});
  const ks=await all('getAllKeys'),vs=await all('getAll');db.close();
  const i=ks.findIndex(k=>/^pfile:/.test(k)&&String(k).endsWith(':'+id));
  return i>=0&&JSON.stringify(vs[i]).includes(b64);}"""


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
    # a note on a picture is no step of the project
    _show(pg, "g:images")
    _notes_view(pg)
    click(pg, "#deck-pfile .pn-card .pn-text", 0)
    pg.keyboard.type("Dawn")
    time.sleep(0.8)
    note = pg.evaluate("SemApp.projNotes()")
    assert note["f:fimg1"][0]["text"] == "Dawn"
    _on_file_control(pg)
    _keys(pg, "Control+z")
    assert _files(pg) == ["images/map.png", "references.bib"]
    assert pg.evaluate("SemApp.projNotes()") == note
    assert _said(pg) == "Undone: Delete of “references.bib”"
    _keys(pg, "Control+y")
    assert _files(pg) == ["images/map.png"]
    assert pg.evaluate("SemApp.projNotes()") == note
    # An album and a picture added are steps of their own, one for each
    # press, All images being the page behind File control.
    _keys(pg, "Control+z")
    _add(pg, "sun.png", "square")
    _new_album(pg, "Field season")
    _on_file_control(pg)
    _keys(pg, "Control+z")
    assert not _albums(pg) and "sun.png" in _files(pg)
    _keys(pg, "Control+z")
    assert _files(pg) == ["images/map.png", "references.bib"]
    _keys(pg, "Control+y")
    _keys(pg, "Control+y")
    assert _files(pg) == ["images/map.png", "references.bib", "sun.png"]
    assert _albums(pg) == [["Field season", []]]


def _said(pg):
    """what File control says over its files"""
    return pg.evaluate("(document.getElementById('fdp-say')||{textContent:''})"
                       ".textContent")


def _ask_yes(pg):
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    click(pg, "#ask-ok")
    time.sleep(0.5)


def _dirs(pg):
    return sorted(pg.evaluate("SemApp.projDirs()"))


def _named(pg, key, words):
    """the row `key`, picked and given a new name with F2"""
    click(pg, f"#deck-folder [data-key='{key}']")
    time.sleep(0.4)
    pg.keyboard.press("F2")
    return _ask(pg, words)


def _open_rows(pg):
    """the rows of the files list, the folders' with a mark when folded"""
    return pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-files [data-key]')].filter(r=>r.offsetWidth)
      .map(r=>r.dataset.key
        +(r.getAttribute('aria-expanded')==='false'?' folded':''))""")


def test_a_folder_made_and_new_names_are_steps(page):
    pg = page
    _on_file_control(pg)
    dirs = _dirs(pg)
    click(pg, "#fc-new-folder")
    _ask(pg, "old talks")
    assert _dirs(pg) == sorted([*dirs, "old talks"])
    _keys(pg, "Control+z")
    assert _dirs(pg) == dirs
    _keys(pg, "Control+y")
    assert _dirs(pg) == sorted([*dirs, "old talks"])
    # a folder's new name, folded as it was
    assert _named(pg, "p:old talks", "lectures") == "old talks"
    assert _dirs(pg) == sorted([*dirs, "lectures"])
    assert "p:lectures folded" in _open_rows(pg)
    _keys(pg, "Control+z")
    assert _dirs(pg) == sorted([*dirs, "old talks"])
    # a picture's
    assert _files(pg) == ["images/map.png", "references.bib"]
    assert _named(pg, "f:fimg1", "chart.png") == "map.png"
    assert _files(pg) == ["images/chart.png", "references.bib"]
    _keys(pg, "Control+z")
    assert _files(pg) == ["images/map.png", "references.bib"]
    _keys(pg, "Control+y")
    assert _files(pg) == ["images/chart.png", "references.bib"]


def test_files_put_in_a_new_folder_are_one_step(page):
    pg = page
    _on_file_control(pg)
    dirs = _dirs(pg)
    for key in ("f:fimg1", "f:fbib1"):
        click(pg, f"#deck-folder .fdp-tick[data-key='{key}']")
    # (the ribbon may have folded the group the button is in)
    pg.evaluate("document.getElementById('fc-sel-group').click()")
    _ask(pg, "sources")
    assert _files(pg) == ["sources/map.png", "sources/references.bib"]
    _keys(pg, "Control+z")
    assert _files(pg) == ["images/map.png", "references.bib"]
    assert _dirs(pg) == dirs


def _decks(pg, project="Climate"):
    return [m["deck"] for m in json.loads(
        pg.evaluate("n=>SemApp.deckRecord(n)", project))["members"]]


def _slides_of(pg, name):
    d = pg.evaluate("n=>SemApp.deckRecord(n)", name)
    return len(json.loads(d)["slides"]) if d else 0


def _can(pg):
    """whether Undo, and Redo, are there to be pressed"""
    return pg.evaluate("""()=>['dc-undo','dc-redo'].map(i=>
      !document.getElementById(i).disabled)""")


def _project(pg, name):
    """another project, or one that is there, on its File control"""
    if name not in [f["name"] for f in pg.evaluate("SemApp.deckFolders()")]:
        pg.evaluate("window.showDirectoryPicker="
                    "()=>navigator.storage.getDirectory()")
        pg.evaluate("SemApp.deckFolderNew()")
        _ask(pg, name)
    else:
        pg.evaluate("n=>SemApp.deckFolderOpen(n)", name)
    pg.wait_for_function("n=>SemApp.projOn()===n", arg=name, timeout=15000)
    time.sleep(0.8)
    _on_file_control(pg)


def _copy_to(pg, key, name, how="Copy to project"):
    """the row `key`, copied to another project from its menu"""
    click(pg, f"#deck-folder .fdp-files [data-key='{key}']", button="right")
    for words in (how, name):
        click(pg, ".sh-menu .vw-opt", text=words)
    time.sleep(0.6)


@pytest.mark.parametrize(("button", "kind"), [
    ("fc-new-pres", "New presentation"), ("fc-new-log", "New logbook"),
    ("fc-new-star", "New starboard"), ("fc-new-notes", "New notes page")])
def test_a_new_file_is_taken_away_again(page, button, kind):
    pg = page
    _on_file_control(pg)
    had, new = _decks(pg), "Climate - Plan"
    assert _can(pg) == [False, False]
    # (the ribbon may have folded the group the button is in)
    pg.evaluate("i=>document.getElementById(i).click()", button)
    _ask(pg, "Plan")
    assert _decks(pg) == [*had, new]
    _keys(pg, "Control+z")
    assert _decks(pg) == had and _can(pg) == [False, True]
    assert _said(pg) == f"Undone: {kind} “Plan”"
    _keys(pg, "Control+y")
    assert _decks(pg) == [*had, new] and _can(pg) == [True, False]
    # opened and only looked at, it still goes, and with it its tab
    _show(pg, "d:" + new)
    pg.wait_for_function("n=>SemApp.deckState().name===n", arg=new,
                         timeout=8000)
    time.sleep(1)
    _on_file_control(pg)
    _keys(pg, "Control+z")
    assert _decks(pg) == had
    assert _said(pg) == f"Undone: {kind} “Plan”"
    assert "d:" + new not in pg.evaluate("SemApp.projTabs()")


def test_a_new_file_worked_on_since_stays(page):
    pg = page
    _on_file_control(pg)
    had, new = _decks(pg), "Climate - Plan"
    click(pg, "#fc-new-folder")
    _ask(pg, "old talks")
    pg.evaluate("document.getElementById('fc-new-pres').click()")
    _ask(pg, "Plan")
    _show(pg, "d:" + new)
    pg.wait_for_function("n=>SemApp.deckState().name===n", arg=new,
                         timeout=8000)
    # a picture pasted on its slide: that is the slide's own Undo
    pg.evaluate(PASTE_FILE, [B64["wide"], "clip.png", "image/png"])
    pg.wait_for_function("SemApp.deckPres().slides[0].annots.length===1",
                         timeout=10000)
    time.sleep(0.5)
    _on_file_control(pg)
    _keys(pg, "Control+z")
    assert _decks(pg) == [*had, new]
    assert _said(pg) == "“Plan” was changed since, so it stays"
    # and Undo goes on to the step before it
    _keys(pg, "Control+z")
    assert "old talks" not in _dirs(pg)
    assert _decks(pg) == [*had, new]


def test_files_added_and_duplicates_are_one_step_each(page):
    pg = page
    _on_file_control(pg)
    files, decks, dirs = _files(pg), _decks(pg), _dirs(pg)
    # three rows ticked, and Duplicate
    for key in ("d:Climate - Results", "f:fimg1", "f:fbib1"):
        click(pg, f"#deck-folder .fdp-tick[data-key='{key}']")
    pg.evaluate("document.getElementById('fc-sel-dup').click()")
    pg.wait_for_function("SemApp.projFiles().length===4", timeout=8000)
    time.sleep(0.6)
    twice = _files(pg), _decks(pg)
    assert "images/map 2.png" in twice[0]
    assert "Climate - Results copy" in twice[1]
    _keys(pg, "Control+z")
    assert (_files(pg), _decks(pg)) == (files, decks)
    assert _said(pg) == "Undone: Duplicate of 3 files"
    _keys(pg, "Control+y")
    assert (_files(pg), _decks(pg)) == twice
    _keys(pg, "Control+z")
    # files added in a folder of their own, which goes with them
    pg.evaluate("""async([a,b])=>{
      await __jvPut('src/sun.png',a);await __jvPut('src/moon.png',b);
      await __jvPut('src/more.bib','','@book{doe2019, title={Ice}}');
      const fs=await Promise.all(['sun.png','moon.png','more.bib'].map(
        async n=>({file:await (await __jvAt('src/'+n)).getFile()})));
      return await SemApp.projUploadMany('sky/day',fs);}""",
                [B64["square"], B64["wide"]])
    time.sleep(0.6)
    more = sorted([*files, "sky/day/sun.png", "sky/day/moon.png",
                   "sky/day/more.bib"])
    assert _files(pg) == more
    assert "sky/day" in _dirs(pg)
    _keys(pg, "Control+z")
    assert (_files(pg), _dirs(pg)) == (files, dirs)
    assert _said(pg) == "Undone: Adding 3 files"
    _keys(pg, "Control+y")
    assert _files(pg) == more
    # back with its bytes
    sun = next(f["id"] for f in pg.evaluate("SemApp.projFiles()")
               if f["path"] == "sky/day/sun.png")
    pg.wait_for_function(STORED_PIC, arg=[sun, B64["square"]], timeout=8000)
    # one of them is on a slide by now: it stays, and the others go
    _put_on_slide(pg, sun)
    _on_file_control(pg)
    _keys(pg, "Control+z")
    assert _files(pg) == sorted([*files, "sky/day/sun.png"])
    assert _said(pg) == ("Undone: Adding 3 files. “sun.png” is in use, "
                         "so it stays")
    assert "sky/day" in _dirs(pg)
    _keys(pg, "Control+y")
    assert _files(pg) == more


def test_a_references_file_cited_since_stays(page):
    pg = page
    pg.evaluate("__jvPut('src/more.bib','','@book{doe2019, title={Ice}}')")
    fid = pg.evaluate("__jvUp('src/more.bib','')")
    assert fid
    _show(pg, "d:Climate - Intro")
    pg.wait_for_function("SemApp.deckState().name==='Climate - Intro'",
                         timeout=8000)
    x, y, *_ = center(pg, "#deck-stage .annot-layer .an-item .an-tx")
    pg.mouse.dblclick(x, y)
    time.sleep(0.3)
    pg.keyboard.press("End")
    pg.keyboard.type(" [@doe2019]")
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    _on_file_control(pg)
    _keys(pg, "Control+z")
    assert "more.bib" in _files(pg)
    assert _said(pg) == "“more.bib” is in use, so it stays"


def test_each_project_has_its_own_undo(page):
    pg = page
    a, b = "Climate", "Other"
    _project(pg, b)
    # (a new project may be asked where it is kept, and has no files yet)
    other = _decks(pg, b)
    _project(pg, a)
    had = _decks(pg)
    pg.evaluate("document.getElementById('fc-new-pres').click()")
    _ask(pg, "Plan")
    _copy_to(pg, "d:Climate - Results", b)
    _copy_to(pg, "f:fimg1", b)
    _project(pg, b)
    assert _decks(pg, b) == [*other, "Other - Results"]
    assert _files(pg) == ["map.png"]
    # a copy is a step of both: here of the project it came to
    _keys(pg, "Control+z")
    assert _files(pg) == []
    assert _said(pg) == "Undone: Copy of “map.png” to “Other”"
    _keys(pg, "Control+z")
    assert _decks(pg, b) == other
    # what was made in the other project is not taken away from here
    assert _can(pg) == [False, True]
    _keys(pg, "Control+z")
    assert _decks(pg, a) == [*had, "Climate - Plan"]
    _keys(pg, "Control+y")
    assert _decks(pg, b) == [*other, "Other - Results"]
    # and of the one it came from
    _project(pg, a)
    assert _can(pg) == [True, True]
    _keys(pg, "Control+z")
    assert _decks(pg, b) == other
    assert _decks(pg, a) == [*had, "Climate - Plan"]
    _keys(pg, "Control+z")
    assert _decks(pg, a) == had


def test_every_kind_of_step_is_done_over_again_by_redo(page):
    """A delete, a new name, a file taken out of the project and files moved
    to another one: each goes back, and each comes again with what was
    undone before it still there to be redone."""
    pg = page
    _project(pg, "Course")
    _project(pg, "Climate")

    def now():
        """each project's presentations and files, and Home's own file"""
        others = json.loads(pg.evaluate("SemApp.deckRecord('Course')"))
        return (_decks(pg), _files(pg), _decks(pg, "Course"),
                [f["path"] for f in others.get("files", [])],
                _slides_of(pg, "Methods"), _slides_of(pg, "Climate - Intro"))

    def delete(*keys):
        for key in keys:
            click(pg, f"#deck-folder .fdp-tick[data-key='{key}']")
        pg.evaluate("document.getElementById('fc-sel-del').click()")
        _ask_yes(pg)

    def take_out():
        pg.evaluate("""()=>document.querySelector(`#deck-folder
          .fdp-files [data-key="d:Climate - Methods"]`).click()""")
        pg.keyboard.press("Delete")
        pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                             timeout=5000)
        click(pg, "#ask-alt")
        time.sleep(0.5)

    did = {
        "Rename of “Results”": lambda: _named(
            pg, "d:Climate - Results", "Findings"),
        "Taking “Methods” out of the project": take_out,
        "Move of “Findings” to “Course”": lambda: _copy_to(
            pg, "d:Climate - Findings", "Course", "Move to project"),
        "Move of “map.png” to “Course”": lambda: _copy_to(
            pg, "f:fimg1", "Course", "Move to project"),
        "Delete of 2 files": lambda: delete("d:Climate - Intro", "f:fbib1"),
    }
    # (one more presentation, so that the project is not left empty)
    click(pg, "#fc-new-pres")
    _ask(pg, "Plan")
    states = [now()]
    for step in did.values():
        step()
        states.append(now())
    assert states[0][:2] == (["Climate - Intro", "Climate - Methods",
                              "Climate - Results", "Climate - Plan"],
                             ["images/map.png", "references.bib"])
    assert states[-1][:4] == (["Climate - Plan"], [],
                              ["Course - Findings"], ["map.png"])
    assert states[-1][4] and not states[-1][5]
    for _round in range(2):
        for i, label in reversed(list(enumerate(did))):
            _keys(pg, "Control+z")
            assert _said(pg) == "Undone: " + label
            assert now() == states[i]
        for i, label in enumerate(did):
            _keys(pg, "Control+y")
            assert _said(pg) == "Redone: " + label
            assert now() == states[i + 1]
    assert _can(pg) == [True, False]


def test_a_file_worked_on_since_is_not_deleted_again(page):
    """Redo of a delete leaves the file that was worked on since it came
    back, and says so."""
    pg = page
    _on_file_control(pg)
    had = _decks(pg)
    click(pg, "#deck-folder [data-key='d:Climate - Results']")
    pg.keyboard.press("Delete")
    _ask_yes(pg)
    assert _decks(pg) == had[:2]
    _keys(pg, "Control+z")
    assert _decks(pg) == had
    _show(pg, "d:Climate - Results")
    pg.wait_for_function("SemApp.deckState().name==='Climate - Results'",
                         timeout=8000)
    shown = "SemApp.deckPres().slides[0].annots.length"
    n = pg.evaluate(shown)
    pg.evaluate(PASTE_FILE, [B64["wide"], "clip.png", "image/png"])
    pg.wait_for_function(f"n=>{shown}===n+1", arg=n, timeout=10000)
    time.sleep(0.5)
    _on_file_control(pg)
    _keys(pg, "Control+y")
    assert _decks(pg) == had
    assert _said(pg) == "“Results” was changed since, so it stays"


def test_a_file_brought_back_has_its_versions(page):
    """A file deleted takes its versions with it, checkpoints too, and the
    Undo that brings the file back brings them: from the message, by the
    key, and again after Redo."""
    pg = page

    def versions():
        """what History lists for the file, the newest first"""
        _show(pg, "d:Climate - Results")
        pg.wait_for_function("SemApp.deckState().name==='Climate - Results'",
                             timeout=8000)
        pg.evaluate("document.getElementById('hm-history').click()")
        pg.wait_for_selector("#deck-history .dh-snap", timeout=8000)
        time.sleep(0.5)
        rows = pg.evaluate("""[...document.querySelectorAll(
          '#deck-history .dh-snap')].map(r=>r.innerText.trim())""")
        pg.keyboard.press("Escape")
        _on_file_control(pg)
        return rows

    def delete():
        click(pg, "#deck-folder [data-key='d:Climate - Results']")
        pg.keyboard.press("Delete")
        _ask_yes(pg)
        assert "Climate - Results" not in _decks(pg)

    _on_file_control(pg)
    _show(pg, "d:Climate - Results")
    pg.evaluate("document.getElementById('hm-check').click()")
    _ask(pg, "Sent to the journal")
    had = versions()
    assert sum("Sent to the journal" in r for r in had) == 1
    delete()
    click(pg, "#deck-toast .toast-act")
    time.sleep(0.8)
    assert versions() == had
    delete()
    _keys(pg, "Control+z")
    _keys(pg, "Control+y")
    assert "Climate - Results" not in _decks(pg)
    _keys(pg, "Control+z")
    assert versions() == had


def test_a_file_moved_to_another_project_keeps_its_versions(page):
    """A move takes the file's versions and checkpoints with it. Undo brings
    them back with the file, and Redo takes them over again."""
    pg, was, now = page, "Climate - Results", "Course - Results"
    _project(pg, "Course")
    _project(pg, "Climate")
    _show(pg, "d:" + was)
    pg.wait_for_function("n=>SemApp.deckState().name===n", arg=was,
                         timeout=8000)
    pg.evaluate("document.getElementById('hm-check').click()")
    _ask(pg, "Sent to the journal")
    _on_file_control(pg)
    had = kept_versions(pg, was)
    assert had, "the file has no version to move"

    def at(name, other):
        assert name in _decks(pg, name.split(" - ")[0])
        assert kept_versions(pg, name) == had
        assert kept_versions(pg, other) == []

    _copy_to(pg, "d:" + was, "Course", "Move to project")
    at(now, was)
    _keys(pg, "Control+z")
    at(was, now)
    _keys(pg, "Control+y")
    at(now, was)


def test_the_copy_open_made_goes_and_its_original_stays(page):
    pg = page
    _on_file_control(pg)
    had = _decks(pg)
    pg.evaluate("document.getElementById('fc-open').click()")
    pg.wait_for_function("document.querySelectorAll('#bp-list .bp-row')"
                         ".length>0", timeout=8000)
    click(pg, "#bp-list .bp-row", 0, "Loose talk")
    click(pg, "#bp-copy")
    time.sleep(0.8)
    _on_file_control(pg)
    assert _decks(pg) == [*had, "Climate - Loose talk"]
    _keys(pg, "Control+z")
    assert _decks(pg) == had
    assert _said(pg) == "Undone: Adding “Loose talk”"
    assert _slides_of(pg, "Loose talk") == 2
    _keys(pg, "Control+y")
    assert _decks(pg) == [*had, "Climate - Loose talk"]
    assert _slides_of(pg, "Climate - Loose talk") == 2


def test_a_file_that_was_on_disk_already_is_not_taken_off_it(page):
    """A picture dropped from the project's own folder is taken in where it
    is. Undo there may not take the person's own file off the disk."""
    pg = page
    _save_into(pg, "undo-disk")
    pg.evaluate("b=>__jvPut('undo-disk.junoview/images/own.png',b)",
                B64["small"])
    assert pg.evaluate("__jvUp('undo-disk.junoview/images/own.png','images')")
    assert "images/own.png" in _files(pg)
    _add(pg, "sun.png", "square")
    pg.wait_for_function("""async()=>{try{
      await __jvAt('undo-disk.junoview/sun.png');return true;}
      catch(e){return false;}}""", timeout=15000)
    _on_file_control(pg)
    for _ in range(3):
        _keys(pg, "Control+z")
    assert "images/own.png" in _files(pg) and "sun.png" not in _files(pg)
    # what Undo took away goes from the disk, and nothing else does
    pg.wait_for_function("""async()=>{try{
      await __jvAt('undo-disk.junoview/sun.png');return false;}
      catch(e){return true;}}""", timeout=15000)
    for path in ("images/own.png", "images/map.png", "references.bib"):
        assert _on_disk(pg, "undo-disk.junoview/" + path), path
    _keys(pg, "Control+y")
    pg.wait_for_function("""async()=>{try{
      await __jvAt('undo-disk.junoview/sun.png');return true;}
      catch(e){return false;}}""", timeout=15000)


def test_a_project_replaced_and_put_back_is_so_on_disk_too(page):
    """Opened over the project here, another copy of it takes its place in
    its folder as well: its words and its picture, at the paths the old ones
    had. Undo puts the old ones back there."""
    pg = page
    name = "undo-swap"
    _save_into(pg, name)
    record = json.loads(pg.evaluate("SemApp.deckRecord('Climate')"))
    decks = [json.loads(pg.evaluate("n=>SemApp.deckRecord(n)", m["deck"]))
             for m in record["members"]]
    for f in record["files"]:
        if f["path"].endswith(".bib"):
            f["text"] = "@book{doe2019, title={Newer}}"
            f["size"] = len(f["text"])
        else:
            f["data"] = "data:image/png;base64," + B64["wide"]
            f["size"] = len(base64.b64decode(B64["wide"]))

    def on_disk(first):
        """the two files there, once the .bib begins with `first`"""
        pg.wait_for_function("""async([p,w])=>
          atob(await __jvRead(p)).startsWith(w)""",
                             arg=[f"{name}.junoview/references.bib", first],
                             timeout=15000)
        time.sleep(0.8)
        return pg.evaluate("p=>__jvRead(p)",
                           f"{name}.junoview/images/map.png")

    old = on_disk("@article{smith2020")
    assert _open(pg, [*decks, record], "Climate.junoview.html")[-1] \
        == "Replace your copy"
    _answer(pg, "Replace your copy")
    assert on_disk("@book{doe2019") == B64["wide"]
    _on_file_control(pg)
    _keys(pg, "Control+z")
    assert on_disk("@article{smith2020") == old
    _keys(pg, "Control+y")
    assert on_disk("@book{doe2019") == B64["wide"]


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
