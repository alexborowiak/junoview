"""Undo after a file is deleted or moved into a project, in a real Chromium.

The message that says it was done has an Undo. It brings back a deleted file
with its versions, its pin, its place in the lists and the slide it was on;
a project with its files and pictures; a collection with the presentation
made from it linked to it again. A file of no project goes into one from
Home, from File and from the project's own list, and comes out again.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os

import pytest

from app_browser_helpers import app, chromium
from decks_browser_helpers import kept_versions

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PIC = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJ"
       "AAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


def _deck(name: str, n: int = 3, **more) -> dict:
    return {"name": name, "slides": [
        {"layout": "blank", "panes": [], "sid": f"{name}{i}", "annots": [
            {"k": "text", "oid": "t", "x": 5, "y": 5, "w": 60,
             "text": f"{name} {i}", "size": 5}]} for i in range(n)], **more}


TRIP = {
    "name": "Trip", "kind": "binder", "slides": [], "at": "Trip - Costs",
    "members": [{"deck": "Trip - Plan", "own": 1},
                {"deck": "Trip - Costs", "own": 1}],
    "files": [{"id": "fmap", "path": "images/map.png", "type": "image/png",
               "size": 70, "data": PIC}],
    "pnotes": {"f:fmap": [{"id": "n1", "name": "Notes", "text": "The map"}]}}
ALL = [_deck("Talk"), _deck("Side"), _deck("Trip - Plan"),
       _deck("Trip - Costs"), TRIP]

# the question, and the message that is up
SAYS = """()=>{const d=document.getElementById('ask-dlg'),
  t=document.getElementById('deck-toast');
  return [!d||d.hidden?'':d.querySelector('.aa-what').innerText.trim(),
    !t||t.hidden?'':t.innerText.replace(/\\s+/g,' ').trim()];}"""
# what is kept: every file by name, where each list has it, what is open
KEPT = """()=>{const at=(s,k)=>{const n=Object.keys(s).find(
    x=>x.startsWith('sempres')&&x.includes(k));
    try{return JSON.parse(s.getItem(n))||[];}catch(e){return [];}};
  const up=document.getElementById('deck');
  return {recent:at(localStorage,':recent-presentations'),
    pins:at(localStorage,':pinned-presentations'),
    open:at(sessionStorage,'sempres-open'),
    home:SemApp.deckRecentNames().map(p=>p.name),
    up:!up||up.hidden?'':SemApp.deckPres().name};}"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


@pytest.fixture
def pg(browser, tmp_path):
    with app(browser, tmp_path, ALL, name="Talk") as page:
        page.folder = tmp_path
        yield page


def _answer(pg, n: str = "#ask-ok") -> None:
    pg.wait_for_selector("#ask-dlg:not([hidden])")
    assert "Undo, in the message that follows, brings it back." \
        in pg.evaluate(SAYS)[0]
    pg.click(n)
    pg.wait_for_timeout(600)


def _undo(pg) -> None:
    pg.click("#deck-toast .toast-act")
    pg.wait_for_timeout(900)


def _disk(pg) -> dict:
    """The records in the folder's project file, by name."""
    f = pg.folder / "junoview_project.json"
    return {d["name"]: d for d in json.loads(
        f.read_text(encoding="utf-8")).get("presentations", [])}


def _on_disk(pg, want: set) -> dict:
    """...once the app has written it with the files in `want`."""
    for _ in range(40):
        if set(_disk(pg)) == want:
            break
        pg.evaluate("document.querySelector('#deck-save,#mi-save')?.click()")
        pg.wait_for_timeout(500)
    return _disk(pg)


def test_a_file_comes_back_as_it_was(pg):
    """on screen, at its slide, pinned, with its versions"""
    pg.evaluate("SemApp.deckPinToggle('Talk')")
    pg.evaluate("document.getElementById('hm-check').click()")
    pg.wait_for_timeout(600)
    if pg.query_selector("#ask-dlg:not([hidden])"):
        pg.click("#ask-ok")
    pg.wait_for_timeout(900)
    before = pg.evaluate(KEPT)
    assert before["up"] == "Talk" and before["pins"] == ["Talk"]
    vers = kept_versions(pg, "Talk")
    assert vers
    pg.evaluate("document.querySelector('#mi-del').click()")
    _answer(pg)
    gone = pg.evaluate(KEPT)
    assert "Talk" not in gone["recent"] + gone["pins"] + gone["open"]
    assert pg.evaluate(SAYS)[1] == "Deleted “Talk” Undo"
    _undo(pg)
    assert pg.evaluate(KEPT) == before
    assert kept_versions(pg, "Talk") == vers
    assert pg.evaluate("SemApp.deckPres().slides.length") == 3
    assert pg.evaluate(SAYS)[1] == "“Talk” is back"
    # and the folder's file has it again
    assert set(_on_disk(pg, {d["name"] for d in ALL})) \
        == {d["name"] for d in ALL}


def test_one_deleted_from_home_is_back_in_its_place_and_not_opened(pg):
    for nm in ("Side", "Talk"):
        pg.evaluate("n=>SemApp.deckChoose(n)", nm)
        pg.wait_for_timeout(400)
    pg.evaluate("SemApp.goHome(true)")
    pg.wait_for_timeout(500)
    before = pg.evaluate(KEPT)
    assert before["up"] == "" and before["recent"][:2] == ["Talk", "Side"]
    pg.evaluate("SemApp.deckDelete('Side')")
    _answer(pg)
    assert "Side" not in pg.evaluate(KEPT)["home"]
    _undo(pg)
    assert pg.evaluate(KEPT) == before
    # Ctrl+Z on Home is that Undo
    pg.evaluate("SemApp.deckDelete('Side')")
    _answer(pg)
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(900)
    assert pg.evaluate(KEPT) == before


def test_no_preview_opens_over_a_pointer_at_rest(pg):
    """Home comes up under the button that was pressed: the row that
    happens to be there shows its card once the pointer moves."""
    up = "!!document.querySelector('.pv-card:not([hidden])')"
    pg.evaluate("SemApp.goHome(true)")
    pg.wait_for_timeout(500)
    row = pg.locator(".recent-i:visible").first.bounding_box()
    x, y = row["x"] + 300, row["y"] + row["height"] / 2
    pg.evaluate("SemApp.deckChoose('Talk')")
    pg.wait_for_timeout(600)
    pg.mouse.move(x, y)
    pg.wait_for_timeout(200)
    pg.evaluate("SemApp.goHome(true)")
    pg.wait_for_timeout(1200)
    assert not pg.evaluate(up)
    pg.mouse.move(x + 6, y)
    pg.wait_for_function(up, timeout=4000)


def test_a_project_comes_back_with_its_files_and_pictures(pg):
    pg.evaluate("SemApp.deckChoose('Trip')")
    pg.wait_for_timeout(900)
    names = {d["name"] for d in ALL}
    was = _disk(pg)["Trip"]
    pg.evaluate("SemApp.deckDelete('Trip')")
    pg.wait_for_selector("#ask-dlg:not([hidden])")
    assert "Delete with its 2 files" in pg.inner_text("#ask-dlg")
    _answer(pg)
    assert pg.evaluate(SAYS)[1] == "Deleted “Trip” and its 2 files Undo"
    assert set(_on_disk(pg, {"Talk", "Side"})) == {"Talk", "Side"}
    _undo(pg)
    now = _on_disk(pg, names)
    assert set(now) == names
    for k in ("members", "at", "pnotes"):
        assert now["Trip"].get(k) == was.get(k), k
    assert [f["path"] for f in now["Trip"]["files"]] == ["images/map.png"]
    assert now["Trip - Plan"]["slides"][1]["annots"][0]["text"] \
        == "Trip - Plan 1"
    # the picture's own bytes are there to be shown
    assert pg.evaluate("""()=>new Promise((ok,no)=>{
      const q=indexedDB.open('junoview');q.onerror=()=>no(q.error);
      q.onsuccess=()=>{const t=q.result.transaction([...q.result
        .objectStoreNames]);let n=0;
        [...q.result.objectStoreNames].forEach(s=>{
          const r=t.objectStore(s).getAllKeys();
          r.onsuccess=()=>{n+=r.result.filter(
            k=>String(k).endsWith('fmap')).length;};});
        t.oncomplete=()=>{q.result.close();ok(n);};};})""") >= 1


def test_only_the_project_deleted_takes_its_files_in_again(pg):
    pg.evaluate("SemApp.deckChoose('Trip')")
    pg.wait_for_timeout(900)
    was = _disk(pg)["Trip"]
    names = {d["name"] for d in ALL}
    pg.evaluate("SemApp.deckDelete('Trip')")
    _answer(pg, "#ask-alt")
    free = {"Talk", "Side", "Plan", "Costs"}
    assert set(_on_disk(pg, free)) == free
    _undo(pg)
    now = _on_disk(pg, names)
    assert set(now) == names
    assert now["Trip"]["members"] == was["members"]
    # (they are the project's, and not listed beside it)
    assert not {"Plan", "Costs"} & set(pg.evaluate(KEPT)["home"])


def test_a_collection_s_presentation_is_linked_to_it_again(
        browser, tmp_path):
    col = {"name": "Finds", "kind": "collection", "slides": [], "items": [
        {"id": "c1", "k": "text", "text": "One find"}]}
    made = _deck("Finds slides", 2, col={"name": "Finds", "at": 1})
    made["slides"][0]["ci"] = "c1"
    with app(browser, tmp_path, [made, col], name="Finds slides") as pg:
        link = pg.evaluate("SemApp.deckPres().col")
        assert link["name"] == "Finds"
        pg.evaluate("SemCollect.remove('Finds')")
        _answer(pg)
        assert "no longer linked" in pg.evaluate(SAYS)[1]
        assert not pg.evaluate("SemApp.deckPres().col")
        _undo(pg)
        back = pg.evaluate("SemApp.deckPres()")
        assert back["name"] == "Finds slides" and back["col"] == link
        assert back["slides"][0]["ci"] == "c1"
        assert "Finds" in pg.evaluate("SemCollect.names()")


def _menu(pg, words: str, menu: str) -> None:
    pg.evaluate("""([w,m])=>[...document.querySelectorAll(m)].find(
      b=>b.getClientRects().length&&b.textContent.trim()===w).click()""",
                [words, menu])
    pg.wait_for_timeout(700)


def _home_menu(pg, name: str) -> list[str]:
    """Home's menu for the file ``name``."""
    pg.evaluate("""n=>{const r=[...document.querySelectorAll('.recent-i')]
      .find(x=>x.getClientRects().length&&x.dataset.file===n);
      r.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,
        cancelable:true,clientX:400,clientY:300}));}""", name)
    pg.wait_for_timeout(200)
    return pg.evaluate("[...document.querySelectorAll('.tm-menu .tm-row')]"
                       ".map(b=>b.textContent.trim())")


def _files(pg, project: str = "Trip") -> list[str]:
    return pg.evaluate("n=>SemApp.deckNames().map(d=>d.name).filter("
                       "x=>x.startsWith(n+' - '))", project)


def test_a_file_goes_into_a_project_from_home(pg):
    """its versions with it, and Undo takes it out again"""
    pg.evaluate("document.getElementById('hm-check').click()")
    pg.wait_for_timeout(600)
    if pg.query_selector("#ask-dlg:not([hidden])"):
        pg.click("#ask-ok")
    pg.wait_for_timeout(900)
    vers = kept_versions(pg, "Talk")
    assert vers
    pg.evaluate("SemApp.goHome(true)")
    pg.wait_for_timeout(500)
    before = pg.evaluate(KEPT)
    assert "Move to project" in _home_menu(pg, "Talk")
    _menu(pg, "Move to project", ".tm-menu .tm-row")
    # the projects there are
    assert pg.evaluate("[...document.querySelectorAll('.tm-menu .tm-row')]"
                       ".map(b=>b.textContent)") == ["Trip"]
    _menu(pg, "Trip", ".tm-menu .tm-row")
    assert pg.evaluate(SAYS)[1] == "“Talk” is in the project “Trip” Undo"
    assert "Talk" not in pg.evaluate(KEPT)["home"]
    assert "Trip - Talk" in _files(pg)
    assert kept_versions(pg, "Trip - Talk")[:len(vers)] == vers
    names = {d["name"] for d in ALL} - {"Talk"} | {"Trip - Talk"}
    assert _on_disk(pg, names)["Trip"]["members"][-1] \
        == {"deck": "Trip - Talk", "own": 1}
    # a file of a project has no such row
    assert pg.evaluate("SemApp.deckProjectsFor('Trip - Talk')") == []
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(900)
    assert pg.evaluate(KEPT)["home"] == before["home"]
    assert "Trip - Talk" not in _files(pg)
    assert kept_versions(pg, "Talk")[:len(vers)] == vers


def test_the_file_on_screen_goes_into_a_project(pg):
    """File > Move to project: it is shown as the project's file, and Undo
    shows it by itself again"""
    pg.evaluate("document.querySelector('#dc-file').click()")
    pg.wait_for_timeout(300)
    assert pg.is_visible("#mi-toproj")
    pg.click("#mi-toproj")
    pg.wait_for_timeout(300)
    _menu(pg, "Trip", ".pj-menu .vw-opt")
    pg.wait_for_timeout(500)
    assert pg.evaluate("[SemApp.deckPres().name,SemApp.projOn()]") \
        == ["Trip - Talk", "Trip"]
    # in a project, File has Move to project no more
    pg.evaluate("document.querySelector('#dc-file').click()")
    pg.wait_for_timeout(300)
    assert not pg.is_visible("#mi-toproj")
    pg.keyboard.press("Escape")
    _undo(pg)
    assert pg.evaluate("[SemApp.deckPres().name,SemApp.projOn()]") \
        == ["Talk", ""]
    assert "Trip - Talk" not in _files(pg)


def test_files_moved_in_from_the_project_s_list_come_out_with_undo(pg):
    """Ctrl+Z on File control, and Ctrl+Y moves them in again"""
    pg.evaluate("SemApp.deckChoose('Trip')")
    pg.wait_for_timeout(1200)
    before = pg.evaluate(KEPT)["home"]
    pg.evaluate("document.getElementById('pjt-add').click()")
    pg.wait_for_selector("#bnd-pick")
    for nm in ("Talk", "Side"):
        pg.evaluate("n=>[...document.querySelectorAll('#bp-list .bp-row')]"
                    ".find(r=>r.dataset.name===n).click()", nm)
    pg.click("#bp-move")
    pg.wait_for_timeout(900)
    assert {"Trip - Talk", "Trip - Side"} <= set(_files(pg))
    pg.evaluate("document.querySelector('#sht-contents')?.click()") \
        if not pg.query_selector("#deck-folder") else None
    pg.wait_for_selector("#deck-folder")
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(900)
    assert _files(pg) == ["Trip - Plan", "Trip - Costs"]
    assert set(before) | {"Talk", "Side"} == set(pg.evaluate(KEPT)["home"])
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(900)
    assert {"Trip - Talk", "Trip - Side"} <= set(_files(pg))
