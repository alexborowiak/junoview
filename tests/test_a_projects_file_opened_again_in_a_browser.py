"""A project's file opened where the project is already, in a real Chromium.

The same project again asks nothing. One that differs asks once, as the
project: Replace is a step for File control's Undo, Keep both makes a
second project with files and pictures of its own, Cancel opens nothing,
and Skip, for one inside a .zip, brings nothing in. What takes the place of
the file on screen is drawn there and saved. A project's own page, opened
with "Open in Junoview", asks about the project.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import base64
import io
import json
import os
import struct
import zipfile
import zlib

import pytest

from app_browser_helpers import app, chromium

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _png(rgb: tuple[int, int, int], w: int = 8, h: int = 6) -> str:
    def part(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff))
    rows = b"".join(b"\0" + bytes(rgb) * w for _ in range(h))
    return "data:image/png;base64," + base64.b64encode(
        b"\x89PNG\r\n\x1a\n"
        + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b"")).decode()


RED, BLUE = _png((200, 40, 40)), _png((40, 60, 200))
YELLOW = _png((200, 200, 40), 40, 30)
PLAN = "Trip - Plan"


def _deck(name: str, says: str, pic: str = "") -> dict:
    annots: list = [{"k": "text", "oid": "t", "x": 5, "y": 5, "w": 60,
                     "text": says, "size": 5}]
    if pic:
        annots.append({"k": "image", "oid": "i", "x": 10, "y": 30, "w": 30,
                       "h": 30, "src": pic, "pf": "fmap"})
    return {"name": name, "slides": [
        {"layout": "blank", "panes": [], "sid": "s1", "annots": annots},
        {"layout": "blank", "panes": [], "sid": "s2", "annots": []}]}


def _trip(plan: str = "Plan as sent", pic: str = RED,
          more: tuple = ()) -> list:
    """What a project's file holds: its presentations, then its record."""
    decks = [_deck(PLAN, plan, pic), _deck("Sums", "Sums as sent"), *more]

    def file(fid: str, path: str, data: str) -> dict:
        size = len(base64.b64decode(data.split(",")[1]))
        return {"id": fid, "path": path, "type": "image/png", "size": size,
                "data": data}
    return [*decks, {
        "name": "Trip", "kind": "binder", "slides": [], "at": PLAN,
        "members": [{"deck": d["name"], "own": 1} for d in decks],
        "dirs": ["images"],
        "files": [file("fmap", "images/map.png", pic),
                  file("fsky", "images/sky.png", BLUE)],
        "pnotes": {"f:fmap": [{"id": "n1", "name": "Notes",
                               "text": "The map"}]},
        "albums": [{"id": "al1", "name": "Best", "pics": ["fmap"]}]}]


def _text(records: list) -> str:
    return json.dumps({"junoview": 1, "presentations": records})


ASKS = """()=>{const d=document.getElementById('ask-dlg');
  return !d||d.hidden?[]:[d.querySelector('#ask-t').textContent,
    ...[...d.querySelectorAll('.aa-foot button')].filter(b=>b.offsetWidth)
      .map(b=>b.textContent.trim())];}"""
# every file here, as it is: the one on screen, and the ones kept
HERE = """()=>new Promise((res,rej)=>{
  const r=indexedDB.open('junoview');r.onerror=()=>rej(r.error);
  r.onsuccess=()=>{const db=r.result,out={files:{},pics:{}},
      names=[...db.objectStoreNames],t=db.transaction(names);
    names.forEach(s=>{const q=t.objectStore(s).openCursor();
      q.onsuccess=()=>{const c=q.result;if(!c) return;
        const key=String(c.key);
        if(s==='drafts'&&typeof c.value==='string'){try{
          const d=JSON.parse(c.value);
          if(d&&d.name&&d.slides) out.files[d.name]=d;}catch(e){}}
        if(key.startsWith('pfile:')) out.pics[key.split(':').pop()]=c.value;
        c.continue();};});
    t.oncomplete=()=>{db.close();res(out);};};})"""


def _choose(pg, data: bytes, name: str) -> list:
    """The file chosen with Open; what is asked, if anything."""
    pg.evaluate("""([b,n])=>{
      const u=Uint8Array.from(atob(b),c=>c.charCodeAt(0)),
        d=new DataTransfer(),i=document.getElementById('deckfile');
      d.items.add(new File([u],n));i.files=d.files;
      i.dispatchEvent(new Event('change',{bubbles:true}));}""",
                [base64.b64encode(data).decode(), name])
    pg.wait_for_timeout(1300)
    return pg.evaluate(ASKS)


def _open(pg, records: list, name: str = "Trip.junoview.html") -> list:
    return _choose(pg, _text(records).encode(), name)


def _open_zip(pg, **files: list) -> list:
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as f:
        for name, records in files.items():
            f.writestr(name + ".junoview.html", _text(records))
    return _choose(pg, z.getvalue(), "some.zip")


def _answer(pg, says: str) -> None:
    pg.evaluate("""t=>[...document.querySelectorAll(
      '#ask-dlg .aa-foot button')].find(b=>b.offsetWidth
        &&b.textContent.trim()===t).click()""", says)
    pg.wait_for_timeout(1500)


def _disk(pg) -> dict:
    """The records in the folder's project file, by name."""
    f = pg.folder / "junoview_project.json"
    return {d["name"]: d for d in json.loads(
        f.read_text(encoding="utf-8")).get("presentations", [])}


def _here(pg) -> tuple[dict, dict]:
    """{file: what its first slide says and its picture}, {project: its
    files, pictures and album}, with each picture by its bytes."""
    pg.wait_for_timeout(700)
    got = pg.evaluate(HERE)
    called = {RED: "red", BLUE: "blue", YELLOW: "yellow"}
    files, projects = {}, {}
    for name, d in {**_disk(pg), **got["files"]}.items():
        if d.get("kind") == "binder":
            pics = {f["id"]: called.get(got["pics"].get(f["id"]))
                    for f in d.get("files", [])}
            projects[name] = {
                "files": [m["deck"] for m in d["members"]], "ids": set(pics),
                "pics": sorted(map(str, pics.values())),
                "noted": [pics.get(k[2:]) for k in d.get("pnotes", {})],
                "album": [pics.get(p) for a in d.get("albums", [])
                          for p in a["pics"]]}
        else:
            a = d["slides"][0]["annots"]
            files[name] = [a[0]["text"], *(called.get(x["src"])
                                           for x in a if x["k"] == "image")]
    return files, projects


def _screen(pg) -> list:
    """The file on screen, and what its slide says as drawn."""
    return pg.evaluate("""()=>[SemApp.deckPres().name,
      document.querySelector('#deck .annot-layer .an-text').innerText.trim()]""")


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


@pytest.fixture
def pg(browser, tmp_path):
    """The app with the project opened from its file, and a talk of no
    project."""
    with app(browser, tmp_path, [_deck("away", "Another talk")],
             name="away") as page:
        page.folder = tmp_path
        assert _open(page, _trip()) == []
        yield page


AS_SENT = {"away": ["Another talk"], PLAN: ["Plan as sent", "red"],
           "Sums": ["Sums as sent"]}


def test_the_same_project_asks_nothing(pg):
    before = _here(pg)
    assert before[0] == AS_SENT and list(before[1]) == ["Trip"]
    assert before[1]["Trip"]["pics"] == ["blue", "red"]
    assert _open(pg, _trip()) == []
    assert _here(pg) == before
    # nor does its file under another name
    assert _open(pg, _trip(), "Trip from my mail.junoview.html") == []
    assert _here(pg) == before


def test_one_that_differs_asks_and_cancel_opens_nothing(pg):
    before = _here(pg)
    assert _open(pg, _trip("Plan, newer")) == [
        "\u201cTrip\u201d is already here", "Keep both", "Cancel",
        "Replace your copy"]
    _answer(pg, "Cancel")
    assert _here(pg) == before


def test_replace_is_a_step_to_undo(pg):
    before = _here(pg)
    _open(pg, _trip("Plan, newer", YELLOW))
    _answer(pg, "Replace your copy")
    files, projects = _here(pg)
    assert files == {**AS_SENT, PLAN: ["Plan, newer", "yellow"]}
    assert projects["Trip"]["pics"] == ["blue", "yellow"]
    assert projects["Trip"]["noted"] == projects["Trip"]["album"] \
        == ["yellow"]
    # the picture it took the place of is still there for Undo
    pg.keyboard.press("Control+z")
    assert _here(pg) == before
    pg.keyboard.press("Control+y")
    assert _here(pg)[0][PLAN] == ["Plan, newer", "yellow"]


def test_keep_both_makes_a_project_all_its_own(pg):
    before = _here(pg)
    _open(pg, _trip("Plan, newer", YELLOW))
    _answer(pg, "Keep both")
    files, projects = _here(pg)
    assert files == {**AS_SENT, "Trip 2 - Plan": ["Plan, newer", "yellow"],
                     "Sums 2": ["Sums as sent"]}
    first, second = projects["Trip"], projects["Trip 2"]
    assert first == before[1]["Trip"]
    assert second["files"] == ["Trip 2 - Plan", "Sums 2"]
    assert second["pics"] == ["blue", "yellow"]
    assert second["noted"] == second["album"] == ["yellow"]
    # nothing is in both, so deleting one leaves the other whole
    assert not first["ids"] & second["ids"]
    pg.evaluate("SemApp.deckDelete('Trip 2')")
    pg.wait_for_timeout(500)
    _answer(pg, pg.evaluate(ASKS)[-1])
    assert _here(pg) == before


def test_all_of_an_opened_project_is_saved_in_the_folder(pg):
    """Its files too, not the one on screen alone, with nothing edited."""
    pg.wait_for_timeout(2500)
    assert {"Trip", PLAN, "Sums"} <= set(_disk(pg))
    _open(pg, _trip("Plan, newer"))
    _answer(pg, "Replace your copy")
    pg.wait_for_timeout(2500)
    assert _disk(pg)[PLAN]["slides"][0]["annots"][0]["text"] == "Plan, newer"


def test_skip_in_a_zip_brings_nothing_in(pg):
    before = _here(pg)
    extra = _trip("Plan, newer", YELLOW, (_deck("Trip - Extra", "New"),))
    assert _open_zip(pg, Trip=extra)[0] == "\u201cTrip\u201d is already here"
    _answer(pg, "Skip it")
    assert _here(pg) == before


def test_a_zip_draws_what_it_put_in_place_of_the_file_on_screen(pg):
    pg.evaluate("n=>SemApp.deckChoose(n)", PLAN)
    pg.wait_for_timeout(900)
    assert _screen(pg) == [PLAN, "Plan as sent"]
    _open_zip(pg, Trip=_trip("Plan, newer"))
    _answer(pg, "Replace it")
    assert _screen(pg) == [PLAN, "Plan, newer"]
    # a presentation by itself too, saved with no further edit
    pg.evaluate("SemApp.deckChoose('away')")
    pg.wait_for_timeout(900)
    _open_zip(pg, away=[_deck("away", "From the zip")])
    _answer(pg, "Replace it")
    assert _screen(pg) == ["away", "From the zip"]
    pg.wait_for_timeout(2500)
    assert _disk(pg)["away"]["slides"][0]["annots"][0]["text"] \
        == "From the zip"


def test_the_row_of_files_follows_a_zip(pg):
    """The file on screen is not in the project that came in, so the row
    below it no longer lists the project's files."""
    _open_zip(pg, Trip=_trip(more=(_deck("Trip - Budget", "Mine"),)))
    _answer(pg, "Replace it")
    pg.evaluate("SemApp.deckChoose('Trip - Budget')")
    pg.wait_for_timeout(900)
    row = """()=>[...document.querySelectorAll('#sht-tabs [role=tab]')]
      .filter(e=>e.offsetWidth).map(e=>e.textContent.trim())"""
    assert any("Budget" in t for t in pg.evaluate(row))
    _open_zip(pg, Trip=_trip())
    _answer(pg, "Replace it")
    assert _screen(pg)[0] == "Trip - Budget"
    assert pg.evaluate(row) == []


def test_a_linked_file_stays_linked(browser, tmp_path):
    """The project here links "Overview", which is not its own. In the file
    it is a copy like the others; it comes in as that file, still linked."""
    sent = _trip(more=(_deck("Overview", "Overview as sent"),))
    here = json.loads(json.dumps(sent))
    here[2] = _deck("Overview", "Overview, mine")
    here[3]["members"][2] = {"deck": "Overview"}
    here[3]["folder"] = "Work"
    with app(browser, tmp_path, [*here, _deck("away", "Another talk")],
             name="away") as page:
        page.folder = tmp_path
        _open(page, sent)
        _answer(page, "Replace your copy")
        files, _ = _here(page)
        assert files["Overview"] == ["Overview as sent"]
        page.wait_for_timeout(2000)
        rec = _disk(page)["Trip"]
        assert rec["members"][2] == {"deck": "Overview"}
        assert rec["folder"] == "Work"


def test_what_is_not_the_projects_is_left_alone(browser, tmp_path):
    """A presentation called as the project is, and one called as a file of
    it: neither is asked about, and neither is changed."""
    with app(browser, tmp_path,
             [_deck("Trip", "A talk"), _deck("Sums", "Sums, another"),
              _deck("away", "Another talk")], name="away") as page:
        page.folder = tmp_path
        assert _open(page, _trip()) == []
        files, projects = _here(page)
        assert files["Trip"] == ["A talk"]
        assert files["Sums"] == ["Sums, another"]
        assert projects["Trip 2"]["files"] == ["Trip 2 - Plan", "Sums 2"]


# -- Open in Junoview, from the project's own page ----------------------------
HAND = """([txt,file])=>{
  window.__w=window.open(location.href.split('#')[0]+'#junoview-handoff');
  addEventListener('message',e=>{
    if((e.data||{}).junoview==='ready') window.__w.postMessage(
      {junoview:'deck',text:txt,file:file,path:'/C:/Downloads/'+file},'*');
  });}"""


def test_a_projects_page_asks_about_the_project(browser, tmp_path):
    with app(browser, tmp_path, [_deck("away", "Another talk")],
             name="away") as page:
        page.evaluate(HAND, [_text(_trip()), "Trip backup.junoview.html"])
        there = "f=>window.__w.eval('('+f+')()')"
        page.wait_for_function(
            "(()=>{try{const d=window.__w.document.getElementById("
            "'ask-dlg');return !!d&&!d.hidden;}catch(e){return false;}})()",
            timeout=30000)
        assert page.evaluate(there, ASKS)[0] == "Open \u201cTrip\u201d?"
        said = page.evaluate(there, """()=>document.getElementById(
          'ask-what').textContent""")
        # its two presentations and its two pictures
        assert said.startswith(
            "A project, 4 files, from Trip backup.junoview.html."), said
        page.evaluate(
            "window.__w.document.getElementById('ask-ok').click()")
        page.wait_for_timeout(2500)
        # it opens as the project: nothing in it is named after the file
        names = page.evaluate(
            there, "()=>SemApp.deckNames().map(d=>d.name||d)")
        assert {"Trip", PLAN, "Sums"} <= set(names), names
        assert not [n for n in names if "backup" in n], names
        assert page.evaluate(there, ASKS) == []
