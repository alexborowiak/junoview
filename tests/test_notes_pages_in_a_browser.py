"""Notes pages, in a real Chromium.

A notes page is made from Home's Notes button and written on with the
keyboard: a note, a checklist whose items indent and tick, bullets on one
line alone; a note is coloured, labelled, pinned, searched for, archived,
deleted and brought back by Ctrl+Z, and dragged into another place; it is all
there after a reload. In a project, File control has its notes between the
files and Settings, and a note is taken there. Beside a slide the Notes pane
pastes a note in and links one in: the linked one follows its note, opens the
note on a double-click, and unlinks. In a logbook a linked note is paragraphs
that are not typed in and follow the note, its picture with it. Google Keep's
own .zip comes in; a drawing is a picture of a note; notes make a new
presentation, linked.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import base64
import json
import os
import struct
import time
import zipfile
import zlib

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    center,
    click,
    deck,
    launch,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _png(w: int, h: int, rgb: tuple) -> bytes:
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))

    def chunk(t: bytes, d: bytes) -> bytes:
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


PIC = "data:image/png;base64," + base64.b64encode(
    _png(60, 40, (40, 110, 180))).decode()
NOTES = [
    {"id": "n1", "title": "Story", "text": "Lead with the September figure.",
     "color": "yellow", "labels": ["Paper"], "made": 1, "at": 1},
    {"id": "n2", "title": "Before the talk", "color": "teal", "items": [
        {"id": "a1", "t": "Book the train"}, {"id": "a2", "t": "Print", "c": 1}],
     "made": 1, "at": 1},
    {"id": "n3", "title": "", "text": "Ask Jan about the baseline.",
     "made": 1, "at": 1},
    {"id": "n4", "title": "Figure idea", "text": "Two panels.",
     "pics": [{"id": "p1", "src": PIC, "w": 60, "h": 40}], "made": 1, "at": 1},
]


def _library(path):
    page = {"name": "Notes", "kind": "notes", "cards": NOTES,
            "labels": ["Paper"], "slides": [{"layout": "blank", "panes": []}]}
    log = deck("paper", 1)
    log.update(kind="logbook", page="a4p",
               flow={"k": "text", "text": "Title\n\nSome words."})
    log["slides"][0]["annots"] = []
    talk = deck("sea-ice", 2)
    proj = {"name": "post-doc", "kind": "binder", "slides": [], "at": "paper",
            "play": "one", "dirs": [], "files": [],
            "members": [{"deck": d, "own": 1}
                        for d in ("sea-ice", "paper", "Notes")]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        page, log, talk, proj]}), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture()
def pg(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1316, "height": 800},
                              accept_downloads=True)
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site)
    _boot(page)
    yield page
    assert not errors, errors
    ctx.close()
    browser.close()
    pw.stop()


def _boot(page):
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1)


def _open(page, tmp_path, name):
    path = _library(tmp_path / "lib.json")
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(path))
    time.sleep(2)
    page.evaluate("n => SemApp.deckChoose(n)", name)
    time.sleep(2)


def _notes(page, name=None):
    return page.evaluate("n => SemApp.notesOf(n)", name)


def _text(page, sel):
    return page.evaluate("q => [...document.querySelectorAll(q)].map("
                         "e => e.textContent.trim())", sel)


def test_a_notes_page_is_written_on_and_kept(pg):
    pg.evaluate("document.getElementById('welcome-side-notes').click()")
    time.sleep(.4)
    # the side says Notes, and only its own doors are on it
    assert pg.evaluate("document.querySelector('#wj-none-pres').textContent"
                       ) == "No notes pages yet"
    doors = pg.evaluate("[...document.querySelectorAll('#wj-pres .wj-new')]"
                        ".filter(b=>b.offsetParent).map(b=>b.id)")
    assert doors == ["welcome-newnotes", "welcome-keep", "welcome-import"]
    click(pg, "#welcome-newnotes")
    time.sleep(1.6)
    pg.keyboard.press("Enter")      # the question a new file asks: Create
    time.sleep(.3)
    for _ in range(2):
        pg.keyboard.press("Escape")
        time.sleep(.3)
    # the ribbon's tabs (Home, Insert, Organise and View, as a logbook's
    # ribbon has tabs), and no slide or thumbnails on screen
    assert pg.evaluate("[...document.querySelectorAll('#rbn-tabs .rbn-tab')]"
                       ".filter(b=>b.offsetParent).map(b=>b.textContent)"
                       ) == ["Home", "Insert", "Organise", "View"]
    assert pg.evaluate("!document.querySelector('.dc-film').offsetParent")
    assert pg.evaluate("getComputedStyle(document.getElementById("
                       "'deck-stage')).visibility") == "hidden"
    # a note, and a checklist: Enter for the next item, Tab indents, an
    # empty last item is dropped
    pg.keyboard.press("c")
    time.sleep(.3)
    pg.keyboard.type("first line")
    for line in ("second line", "third line"):
        pg.keyboard.press("Enter")
        pg.keyboard.type(line)
    # Bullets list the caret's line and no other
    pg.keyboard.press("ArrowUp")
    time.sleep(.1)
    click(pg, "#fmt-bullets")             # Home's List
    time.sleep(.2)
    pg.keyboard.press("Escape")
    time.sleep(.5)
    n = _notes(pg)[0]
    assert n["text"] == "first line\nsecond line\nthird line"
    assert n["html"].count("data-list") == 1
    assert '<p data-list="bullet">second line</p>' in n["html"]
    pg.keyboard.press("l")
    time.sleep(.3)
    pg.keyboard.type("Milk")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Full cream")
    pg.keyboard.press("Tab")
    pg.keyboard.press("Enter")
    time.sleep(.2)
    pg.keyboard.press("Escape")
    time.sleep(.5)
    it = _notes(pg)[0]["items"]
    assert [(i["t"], i.get("l")) for i in it] == [("Milk", None),
                                                 ("Full cream", 1)]
    # ticked on the card, the item under it with it
    click(pg, ".jn-card .jn-ci .jn-ck")
    time.sleep(.4)
    assert [i.get("c") for i in _notes(pg)[0]["items"]] == [1, 1]
    # nothing written is no note
    pg.keyboard.press("c")
    time.sleep(.3)
    pg.keyboard.press("Escape")
    time.sleep(.4)
    assert len(_notes(pg)) == 2
    # one undo step a note
    pg.keyboard.press("Control+z")
    time.sleep(.4)
    assert [i.get("c") for i in _notes(pg)[0]["items"]] == [None, None]
    time.sleep(1.5)
    pg.reload()
    _boot(pg)
    name = pg.evaluate("SemApp.deckState().name")
    assert len(_notes(pg, name)) == 2


def test_notes_are_coloured_labelled_searched_archived_and_dragged(pg, tmp_path):
    _open(pg, tmp_path, "Notes")
    # the keys are the page's as it opens
    assert pg.evaluate("document.activeElement.id") == "deck-notes"
    # open one: Colour and Labels are buttons along its foot
    click(pg, '.jn-card[data-id="n3"] .jn-body')
    time.sleep(.5)
    click(pg, ".jn-ed-acts .jn-o-color")
    time.sleep(.3)
    click(pg, '.jn-colors .jn-sw[title="Green"]')
    time.sleep(.3)
    click(pg, ".jn-ed-acts .jn-o-labels")
    time.sleep(.3)
    pg.keyboard.type("Reviewers")
    pg.keyboard.press("Enter")
    time.sleep(.3)
    pg.keyboard.press("Escape")       # the menu
    time.sleep(.3)
    assert pg.evaluate("!!document.querySelector('.jn-modal')")
    pg.keyboard.press("Escape")       # the note
    time.sleep(.5)
    assert not pg.evaluate("!!document.querySelector('.jn-modal')")
    n3 = [n for n in _notes(pg) if n["id"] == "n3"][0]
    assert n3["color"] == "green" and n3["labels"] == ["Reviewers"]
    assert "Reviewers1" in _text(pg, ".jn-nav")
    # search reads titles, words, items and labels
    for q, want in (("september", ["n1"]), ("train", ["n2"]),
                    ("reviewers", ["n3"]), ("zzz", [])):
        pg.keyboard.press("/")
        time.sleep(.2)
        pg.keyboard.press("Control+a")
        pg.keyboard.type(q)
        time.sleep(.4)
        assert pg.evaluate("[...document.querySelectorAll('.jn-card')]"
                           ".map(c=>c.dataset.id)") == want, q
        pg.keyboard.press("Escape")
        pg.keyboard.press("Escape")
        time.sleep(.2)
    # several at once, pinned; then one archived and one deleted
    for i in ("n2", "n4"):
        pg.evaluate("i => document.querySelector(`.jn-card[data-id=${i}] "
                    ".jn-tick`).click()", i)
        time.sleep(.2)
    assert _text(pg, "#jn-sel-lab")[0] == "2 selected"
    pg.evaluate("[...document.querySelectorAll('#jn-sel-row .jn-btn')]"
                ".find(b=>b.textContent.trim()==='Pin').click()")
    time.sleep(.3)
    pg.keyboard.press("Escape")
    time.sleep(.3)
    assert _text(pg, ".jn-sec-t") == ["Pinned", "Others"]
    pg.evaluate("document.querySelector('.jn-card[data-id=n1]').focus()")
    pg.keyboard.press("e")
    time.sleep(.4)
    pg.evaluate("document.querySelector('.jn-card[data-id=n3]').focus()")
    pg.keyboard.press("Delete")
    time.sleep(.4)
    state = {n["id"]: ("arch" if n.get("arch") else "bin" if n.get("bin")
                       else "") for n in _notes(pg)}
    assert state["n1"] == "arch" and state["n3"] == "bin"
    click(pg, ".jn-nav", text="Bin")
    time.sleep(.3)
    assert "30 days" in _text(pg, ".jn-binbar")[0]
    pg.keyboard.press("Escape")
    time.sleep(.3)
    pg.keyboard.press("Control+z")
    time.sleep(.4)
    pg.keyboard.press("Control+z")
    time.sleep(.4)
    assert not any(n.get("arch") or n.get("bin") for n in _notes(pg))
    # dragged past the note beside it
    pg.evaluate("SemApp.notesDo('Notes',[{k:'set',ids:['n2','n4'],f:{pin:null}}])")
    time.sleep(.5)
    before = [n["id"] for n in _notes(pg)]
    a = center(pg, '.jn-card[data-id="n1"] .jn-body')
    b = pg.evaluate("(()=>{const r=document.querySelector('.jn-card[data-id=n2]')"
                    ".getBoundingClientRect();"
                    "return [r.left+r.width/2,r.bottom-8];})()")
    pg.mouse.move(a[0], a[1])
    pg.mouse.down()
    pg.mouse.move(a[0] + 12, a[1] + 12, steps=4)
    pg.mouse.move(b[0], b[1], steps=10)
    time.sleep(.2)
    pg.mouse.up()
    time.sleep(.5)
    after = [n["id"] for n in _notes(pg)]
    assert sorted(after) == sorted(before) and after.index("n1") > 0
    assert not pg.evaluate("!!document.querySelector('.jn-modal')")


def test_file_control_shows_the_projects_notes(pg, tmp_path):
    _open(pg, tmp_path, "sea-ice")
    pg.evaluate("SemApp.deckFolderOpen('post-doc')")
    time.sleep(1.5)
    assert _text(pg, ".fdp-viewbar .fdp-viewb") == ["List", "Large icons"]
    assert "4 notes" in pg.evaluate("document.querySelector('.fdp-name')"
                                    ".title")
    # between the files and Settings
    assert pg.evaluate("""()=>[...document.querySelectorAll('#fdp-col>*')]
      .map(e=>e.className).slice(-3)""") == [
          "ct-list fdp-files", "fdp-notes-set", "fdp-set"]
    assert len(_text(pg, ".fdp-notes .jn-card")) == 4
    click(pg, ".fdp-notes .jn-take-in")
    time.sleep(.4)
    pg.keyboard.type("From File control")
    time.sleep(1.2)                   # kept as you pause: the page is not
    pg.keyboard.type(", and more")    # drawn again under the words
    time.sleep(.2)
    # (the note being written is not a card as well)
    assert len(_text(pg, ".fdp-notes .jn-card")) == 4
    pg.keyboard.press("Escape")
    time.sleep(.6)
    assert _notes(pg, "Notes")[0]["text"] == "From File control, and more"
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    # (Escape was the note's, not the page's)
    assert not pg.evaluate("!!document.querySelector('.fdp-notes .jn-ed')")
    assert "5 notes" in pg.evaluate("document.querySelector('.fdp-name')"
                                    ".title")
    # a press on something else closes the note and is heard
    click(pg, ".fdp-notes .jn-take-in")
    time.sleep(.3)
    pg.keyboard.type("Sixth")
    pg.evaluate("document.querySelector('#deck-folder .fdp-row .ct-ex')"
                ".scrollIntoView({block:'center'})")
    time.sleep(.2)
    click(pg, "#deck-folder .fdp-row .ct-ex")
    time.sleep(.9)
    assert _text(pg, "#deck-folder .fdp-row .ct-ex")[0] == "Preview ▴"
    assert _notes(pg, "Notes")[0]["text"] == "Sixth"
    # folded, it stays folded; its own button goes to the notes page
    pg.evaluate("document.querySelector('.fdp-notes-set>summary').click()")
    time.sleep(.4)
    pg.evaluate("document.querySelector('.fdp-viewbar [data-view=icons]').click()")
    time.sleep(.8)
    assert not pg.evaluate("document.querySelector('.fdp-notes-set').open")
    pg.evaluate("document.querySelector('.fdp-notes-set>summary').click()")
    time.sleep(.6)
    assert len(_text(pg, ".fdp-notes .jn-card")) == 6
    pg.evaluate("document.querySelector('.fdp-notes-open').click()")
    time.sleep(1.2)
    assert pg.evaluate("SemApp.deckState().name") == "Notes"
    # File control's ribbon is there with a notes page open
    pg.evaluate("document.querySelector('#sht-contents').click()")
    time.sleep(1)
    seen = ("(q)=>[...document.querySelectorAll(q)].filter(e=>e.offsetWidth)"
            ".map(e=>e.textContent.trim())")
    assert "Add files" in pg.evaluate(seen, "#edit-tools .fx-tile")
    assert pg.evaluate(seen, "#rbn-tabs .rbn-tab") == ["File control"]


def test_a_projects_first_note_makes_its_notes_page(pg, tmp_path):
    lib = tmp_path / "lib.json"
    lib.write_text(json.dumps({"junoview": 1, "presentations": [
        deck("sea-ice", 2),
        {"name": "Fieldwork", "kind": "binder", "slides": [], "at": "sea-ice",
         "play": "one", "dirs": [], "files": [],
         "members": [{"deck": "sea-ice", "own": 1}]}]}), encoding="utf-8")
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(lib))
    time.sleep(1.5)
    pg.evaluate("SemApp.deckFolderOpen('Fieldwork')")
    time.sleep(1.5)
    files = ("[...document.querySelectorAll('#deck-folder .fdp-row .ct-nm')]"
             ".map(e=>e.textContent)")
    # opened and left empty, nothing is made
    click(pg, ".fdp-notes .jn-take-in")
    time.sleep(.3)
    pg.keyboard.press("Escape")
    time.sleep(.6)
    assert pg.evaluate(files) == ["sea-ice"]
    click(pg, ".fdp-notes .jn-take-in")
    time.sleep(.3)
    pg.keyboard.type("The first one")
    time.sleep(.8)
    pg.keyboard.press("Escape")
    time.sleep(.9)
    assert sorted(pg.evaluate(files)) == ["Notes", "sea-ice"]
    assert _notes(pg, "Fieldwork - Notes")[0]["text"] == "The first one"
    assert pg.evaluate("!!document.getElementById('deck-folder')")


def test_a_note_is_pasted_in_and_linked_in_on_a_slide(pg, tmp_path):
    _open(pg, tmp_path, "sea-ice")
    pg.evaluate("document.querySelector('#rbn-tabs .rbn-tab[data-tab=images]')"
                ".click()")
    time.sleep(.4)
    click(pg, "#et-notes")
    time.sleep(.8)
    assert len(_text(pg, "#jnpane .jn-card")) == 4
    click(pg, '#jnpane .jn-card[data-id="n1"] .jn-use .jn-btn', text="Paste in")
    time.sleep(.6)
    click(pg, '#jnpane .jn-card[data-id="n1"] .jn-use .jn-btn', text="Link in")
    time.sleep(.6)
    boxes = [a for a in pg.evaluate("SemApp.deckAnnots()") if a.get("bgc")]
    assert len(boxes) == 2
    pasted = [a for a in boxes if not a.get("note")][0]
    linked = [a for a in boxes if a.get("note")][0]
    assert pasted["text"] == linked["text"] \
        == "Story\nLead with the September figure."
    # neither covers the words that were on the slide, nor each other
    rects = pg.evaluate("""() => [...document.querySelectorAll(
        '#deck-stage .an-item[data-idx]')].map(e=>{const r=
        e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom];})""")
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            assert (a[2] <= b[0] + 1 or b[2] <= a[0] + 1
                    or a[3] <= b[1] + 1 or b[3] <= a[1] + 1), (a, b)
    # the note changes: the linked one with it, the pasted one not
    pg.evaluate("SemApp.notesDo('Notes',[{k:'set',ids:['n1'],"
                "f:{text:'New words',color:'blue',at:Date.now()}}])")
    time.sleep(.6)
    texts = sorted(a["text"] for a in pg.evaluate("SemApp.deckAnnots()")
                   if a.get("bgc"))
    assert texts == ["Story\nLead with the September figure.",
                     "Story\nNew words"]
    # a double-click opens the note; what is typed there is on the slide
    at = pg.evaluate("""() => {const e=[...document.querySelectorAll(
        '#deck-stage .an-item')].find(e=>e.textContent.includes('New words'));
        const r=e.getBoundingClientRect();
        return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.dblclick(at[0], at[1])
    time.sleep(.7)
    assert pg.evaluate("!!document.querySelector('.jn-modal')")
    pg.evaluate("""() => {const b=document.querySelector('.jn-modal .jn-ed-body');
        b.focus();getSelection().selectAllChildren(b);
        getSelection().collapseToEnd();}""")
    pg.keyboard.type(" typed")
    pg.keyboard.press("Escape")
    time.sleep(.7)
    assert any(a["text"] == "Story\nNew words typed"
               for a in pg.evaluate("SemApp.deckAnnots()") if a.get("note"))
    # Unlink: the words stay and stop following
    pg.mouse.click(at[0], at[1], button="right")
    time.sleep(.5)
    click(pg, ".sh-menu .vw-opt", text="Unlink")
    time.sleep(.5)
    assert not any(a.get("note") for a in pg.evaluate("SemApp.deckAnnots()"))
    # changed while its presentation is closed, a linked note is as it now
    # is when the presentation is opened, with nothing to undo
    pg.evaluate("SemApp.notesPutIn(['n3'],true)")
    time.sleep(.5)
    pg.evaluate("SemApp.deckChoose('Notes')")
    time.sleep(1.2)
    pg.evaluate("SemApp.notesDo('Notes',[{k:'set',ids:['n3'],"
                "f:{text:'Jan said 1991 to 2020.',at:Date.now()}}])")
    time.sleep(.4)
    pg.evaluate("SemApp.deckChoose('sea-ice')")
    time.sleep(1.5)
    assert [a["text"] for a in pg.evaluate("SemApp.deckAnnots()")
            if a.get("note")] == ["Jan said 1991 to 2020."]


def test_a_linked_notes_pictures_follow_it_on_a_slide(pg, tmp_path):
    """A picture the note gains comes in beside it, one it loses goes, and one
    deleted from the slide is not brought back; text comes in for a note that
    was only a picture."""
    _open(pg, tmp_path, "sea-ice")
    pg.evaluate("SemApp.notesPutIn(['n4'],true)")
    time.sleep(.6)
    pics = ("SemApp.deckAnnots().filter(a=>a.note&&a.note.pic)"
            ".map(a=>a.note.pic)")
    assert pg.evaluate(pics) == ["p1"]

    def have(ids, **f):
        pg.evaluate("""([ids,src,f])=>SemApp.notesDo('Notes',[{k:'set',
          ids:['n4'],f:Object.assign({pics:ids.map(i=>({id:i,src:src,w:60,
          h:40}))},f)}])""", [ids, PIC, f])
        time.sleep(.7)
    have(["p1", "p2"])
    assert pg.evaluate(pics) == ["p1", "p2"]
    # on the page, and covering nothing of the note's
    r = pg.evaluate("""()=>{const l=document.querySelector(
      '#deck-stage .annot-layer').getBoundingClientRect();
      return [...document.querySelectorAll('#deck-stage .an-item[data-idx]')]
      .map(e=>{const q=e.getBoundingClientRect();
        return [q.left-l.left,q.top-l.top,q.right-l.left,q.bottom-l.top,
          l.width,l.height];});}""")
    a = pg.evaluate("SemApp.deckAnnots().map(a=>a.note&&a.note.pic||'')")
    new = r[a.index("p2")]
    assert new[0] >= -1 and new[2] <= new[4] + 1
    assert new[1] >= -1 and new[3] <= new[5] + 1
    for i, o in enumerate(r):
        if i != a.index("p2"):
            assert (new[0] >= o[2] - 1 or new[2] <= o[0] + 1
                    or new[1] >= o[3] - 1 or new[3] <= o[1] + 1), (i, o, new)
    # deleted from the slide, it stays deleted
    click(pg, f'#deck-stage .an-item[data-idx="{a.index("p2")}"]')
    time.sleep(.3)
    pg.keyboard.press("Delete")
    time.sleep(.5)
    assert pg.evaluate(pics) == ["p1"]
    have(["p1", "p2"], title="Figure idea, again")
    assert pg.evaluate(pics) == ["p1"]
    # a picture the note loses goes from the slide; its words stay
    have(["p2"])
    assert pg.evaluate(pics) == []
    assert any(a.get("k") == "text" and (a.get("note") or {}).get("id") == "n4"
               for a in pg.evaluate("SemApp.deckAnnots()"))
    # a note of only a picture, given words
    pg.evaluate("""(src)=>SemApp.notesDo('Notes',[{k:'put',note:{id:'n9',
      title:'',text:'',pics:[{id:'q1',src:src,w:60,h:40}]}}])""", PIC)
    pg.evaluate("SemApp.notesPutIn(['n9'],true)")
    time.sleep(.6)
    pg.evaluate("""SemApp.notesDo('Notes',[{k:'set',ids:['n9'],
      f:{text:'Words for the picture'}}])""")
    time.sleep(.7)
    words = [a["text"] for a in pg.evaluate("SemApp.deckAnnots()")
             if a.get("k") == "text" and (a.get("note") or {}).get("id") == "n9"]
    assert words == ["Words for the picture"]


def test_a_linked_note_in_a_logbook_is_the_notes(pg, tmp_path):
    _open(pg, tmp_path, "paper")
    at = pg.evaluate("""() => {const p=[...document.querySelectorAll(
      '.lb-live .lb-tx p')]
        .find(p=>p.textContent.includes('Some words'));
        const r=p.getBoundingClientRect();return [r.left+30,r.top+r.height/2];}""")
    pg.mouse.click(at[0], at[1])
    time.sleep(.4)
    pg.evaluate("SemApp.notesPutIn(['n1'],false)")
    time.sleep(.8)
    pg.evaluate("SemApp.notesPutIn(['n2','n4'],true)")
    time.sleep(1.2)

    def paras():
        return pg.evaluate("""() => [...document.querySelectorAll('.lb-live .lb-tx p')]
            .map(p=>[p.dataset.nt||'',p.dataset.obj?'PIC'
              :p.textContent.trim()])""")
    got = paras()
    assert ["", "Story"] in got                      # pasted: the logbook's own
    assert [p for p in got if p[0] == "n2"] == [
        ["n2", "Before the talk"], ["n2", "☐ Book the train"],
        ["n2", "☑ Print"]]
    assert [p for p in got if p[0] == "n4"] == [
        ["n4", "PIC"], ["n4", "Figure idea"], ["n4", "Two panels."]]
    assert got.index(["", "Some words."]) < got.index(["", "Story"]) \
        < got.index(["n2", "Before the talk"])
    # not typed in
    assert pg.evaluate("[...document.querySelectorAll('.lb-live .lb-tx p[data-nt]')]"
                       ".every(p=>p.contentEditable==='false')")
    # the note changes, and loses its picture: so does the logbook
    pg.evaluate("SemApp.notesDo('Notes',[{k:'set',ids:['n2'],f:{title:'Soon',"
                "items:[{id:'z',t:'Only item'}],at:Date.now()}},"
                "{k:'set',ids:['n4'],f:{pics:null,at:Date.now()}}])")
    time.sleep(1)
    got = paras()
    assert [p for p in got if p[0] == "n2"] == [["n2", "Soon"],
                                                ["n2", "☐ Only item"]]
    assert [p for p in got if p[0] == "n4"] == [["n4", "Figure idea"],
                                                ["n4", "Two panels."]]
    assert not any(a["k"] == "image"
                   for a in pg.evaluate("SemApp.deckAnnots()"))
    # a double-click opens the note; a right-click unlinks it
    at = pg.evaluate("""() => {const p=[...document.querySelectorAll(
        '.lb-live .lb-tx p[data-nt]')].find(p=>p.textContent.includes('Only item'));
        p.scrollIntoView({block:'center'});
        const r=p.getBoundingClientRect();return [r.left+30,r.top+r.height/2];}""")
    time.sleep(.3)
    pg.mouse.dblclick(at[0], at[1])
    time.sleep(.7)
    assert pg.evaluate("!!document.querySelector('.jn-modal')")
    pg.keyboard.press("Escape")
    time.sleep(.5)
    pg.mouse.click(at[0], at[1], button="right")
    time.sleep(.5)
    click(pg, ".jn-menu .vw-opt", text="Unlink")
    time.sleep(.8)
    got = paras()
    assert ["", "Soon"] in got and not any(p[0] == "n2" for p in got)
    # kept: the words and the links are the logbook's own file's
    time.sleep(1.5)
    pg.reload()
    _boot(pg)
    pg.evaluate("SemApp.deckChoose('paper')")
    time.sleep(1.8)
    assert [p for p in paras() if p[0] == "n4"] == [["n4", "Figure idea"],
                                                    ["n4", "Two panels."]]


def test_keeps_zip_a_drawing_a_reminder_and_a_new_presentation(pg, tmp_path):
    _open(pg, tmp_path, "Notes")
    z = tmp_path / "takeout.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        f.writestr("Takeout/Keep/a.json", json.dumps({
            "color": "YELLOW", "isPinned": True, "textContent": "From Keep",
            "title": "Kept", "userEditedTimestampUsec": 1700000000000000,
            "labels": [{"name": "Ideas"}],
            "attachments": [{"filePath": "p.jpeg"}]}))
        f.writestr("Takeout/Keep/p.jpg", _png(30, 20, (200, 30, 30)))
        f.writestr("Takeout/Keep/Labels.txt", "Ideas")
    # File's Notes from Google Keep, as every file's import
    pg.evaluate("document.getElementById('mi-jn-keep').click()")
    time.sleep(.5)
    with pg.expect_file_chooser() as fc:
        click(pg, "#ask-ok")
    fc.value.set_files(str(z))
    time.sleep(1.5)
    n = _notes(pg)[0]
    assert (n["title"], n["color"], n["pin"], n["labels"]) == (
        "Kept", "yellow", 1, ["Ideas"])
    assert n["pics"][0]["w"] == 30 and len(_notes(pg)) == 5
    # a drawing is a picture of a new note, cut to what was drawn
    click(pg, "#jn-new-draw")
    time.sleep(.6)
    r = pg.evaluate("(()=>{const r=document.querySelector('.jn-dr-cv')"
                    ".getBoundingClientRect();return [r.left,r.top];})()")
    pg.mouse.move(r[0] + 200, r[1] + 120)
    pg.mouse.down()
    pg.mouse.move(r[0] + 420, r[1] + 260, steps=6)
    pg.mouse.up()
    time.sleep(.3)
    click(pg, ".jn-dr-foot .jn-btn", text="Add drawing")
    time.sleep(1.2)
    pg.keyboard.press("Escape")
    time.sleep(.5)
    d = _notes(pg)[0]
    assert d["pics"][0]["src"].startswith("data:image/png")
    assert 150 < d["pics"][0]["w"] < 900
    # a reminder whose time has come is said once
    pg.evaluate("""() => {const d=new Date(Date.now()-60000),
        p=n=>(n<10?'0':'')+n;
        SemApp.notesDo('Notes',[{k:'set',ids:['n1'],f:{due:d.getFullYear()+'-'
          +p(d.getMonth()+1)+'-'+p(d.getDate())+'T'+p(d.getHours())+':'
          +p(d.getMinutes())}}]);SemApp.notesTick();}""")
    time.sleep(.3)
    assert "Reminder: “Story”" in _text(pg, "#deck-toast")[0]
    pg.evaluate("document.getElementById('deck-toast').hidden=true;"
                "SemApp.notesTick()")
    time.sleep(.2)
    assert pg.evaluate("document.getElementById('deck-toast').hidden")
    # the selected notes, a slide each, linked
    for i in ("n1", "n2"):
        pg.evaluate("i => document.querySelector(`.jn-card[data-id=${i}] "
                    ".jn-tick`).click()", i)
        time.sleep(.2)
    # File's "A presentation of these notes"
    pg.evaluate("document.getElementById('mi-jn-todeck').click()")
    time.sleep(.5)
    assert _text(pg, "#ask-ok") == ["Paste in"]
    assert _text(pg, "#ask-alt") == ["Link in"]
    click(pg, "#ask-alt")
    time.sleep(2)
    assert pg.evaluate("SemApp.deckState().name") == "post-doc - Notes slides"
    parts = pg.evaluate("SemApp.deckPres().slides.map(s=>s.annots.map("
                        "a=>[a.note.part,a.text]))")
    assert parts[0] == [["t", "Story"], ["b", "Lead with the September figure."]]
    assert parts[1][0] == ["t", "Before the talk"]
    pg.evaluate("SemApp.notesDo('Notes',[{k:'set',ids:['n1'],"
                "f:{title:'A new title',at:Date.now()}}])")
    time.sleep(.5)
    assert pg.evaluate("SemApp.deckPres().slides[0].annots[0].text") \
        == "A new title"
