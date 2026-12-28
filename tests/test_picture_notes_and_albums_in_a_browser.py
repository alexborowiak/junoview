"""Notes on a project's pictures and photo albums, in a real Chromium.

All images has a Notes view: each picture beside its notes, in tabs that
are added, renamed and kept as they are typed. A photo album is made from
New, takes pictures from Add pictures (a picture held only inside a
presentation becomes a file as it goes in), lists them as a small All
images and lets one go with Take out; All images still lists every one.
A picture on a slide is saved to an album from its right-click, and a tab
of its notes becomes its caption.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    click,
    files_panel,
    files_pop,
    launch,
    menu_row,
    menu_rows,
    pane_click,
    peek_files,
    serve,
)
from junoview.web import build_web
from test_project_picture_sources_in_a_browser import (
    _boot,
    _lib,
    _open_library,
    _save_into,
    _show,
    _wait_toast,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    d = tmp_path_factory.mktemp("lib")
    yield url, _lib(d / "library.junoview")
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib = site
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(INIT)
    errors: list[str] = []
    pg = _boot(ctx, url, errors)
    _open_library(pg, lib)
    yield pg
    browser.close()
    pw.stop()
    assert not errors, errors


CARDS = """()=>[...document.querySelectorAll('#deck-pfile .pn-card')].map(c=>
  [c.querySelector('.pn-nm').textContent.trim(),
   [...c.querySelectorAll('.pn-tab')].map(t=>t.textContent.trim())])"""


def _notes_view(pg):
    click(pg, "#deck-pfile .pfp-imgview .dbtn", 0, "Notes")
    pg.wait_for_function("document.querySelectorAll('#deck-pfile .pn-card')"
                         ".length>0", timeout=5000)


def _type_in(pg, card, words):
    click(pg, "#deck-pfile .pn-card .pn-text", card)
    pg.keyboard.type(words)
    time.sleep(0.8)


def _ask(pg, words=None):
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    said = pg.input_value("#ask-in")
    if words is not None:
        pg.fill("#ask-in", words)
    pg.keyboard.press("Enter")
    time.sleep(0.6)
    return said


def _new_album(pg, name):
    pane_click(pg, "#pjt-new")
    click(pg, "#pjt-new-album")
    _ask(pg, name)
    got = [a for a in pg.evaluate("SemApp.projAlbums()") if a["name"] == name]
    assert got, pg.evaluate("SemApp.projAlbums()")
    return got[0]["id"]


def test_each_picture_has_notes_in_tabs_in_all_images(page):
    pg = page
    _show(pg, "g:images")
    _notes_view(pg)
    cards = pg.evaluate(CARDS)
    # map.png and the picture pasted into Results, each with one tab
    assert [c[0] for c in cards] == ["map.png", "A picture in “Results”"]
    assert all(c[1] == ["Notes"] for c in cards), cards
    _type_in(pg, 0, "Redo with a larger font")
    assert pg.evaluate("SemApp.projNotes()") == {"f:fimg1": [
        {"id": "t1", "name": "Notes", "text": "Redo with a larger font"}]}
    # New tab: Caption is offered first
    click(pg, "#deck-pfile .pn-card .pn-new", 0)
    assert _ask(pg) == "Caption"
    assert pg.evaluate(CARDS)[0][1] == ["Notes", "Caption"]
    assert pg.evaluate("""()=>document.querySelector('#deck-pfile .pn-card '
      +'.pn-tab[aria-selected="true"]').textContent""") == "Caption"
    _type_in(pg, 0, "Sea ice in September.")
    # Rename tab
    click(pg, "#deck-pfile .pn-card .pn-acts .dbtn", 0, "Rename tab")
    assert _ask(pg, "Journal caption") == "Caption"
    assert pg.evaluate("SemApp.projNotes()")["f:fimg1"] == [
        {"id": "t1", "name": "Notes", "text": "Redo with a larger font"},
        {"id": "t2", "name": "Journal caption",
         "text": "Sea ice in September."}]
    # with two names in use the view shows one tab across the pictures
    assert pg.evaluate("!!document.querySelector('#deck-pfile .pn-which')")
    # the notes of the picture held inside Results, kept by its bytes
    _type_in(pg, 1, "From the 2019 run")
    keys = sorted(pg.evaluate("Object.keys(SemApp.projNotes())"))
    assert keys[0] == "f:fimg1" and keys[1].startswith("s:")
    # the picture's details hold the same notes
    pg.evaluate("""()=>document.querySelector(
      '#deck-pfile .pn-card .pn-pic img').click()""")
    pg.wait_for_function("!!document.querySelector('.pfp-pop-side .pn-ed')",
                         timeout=5000)
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '.pfp-pop-side .pn-tab')].map(t=>t.textContent)""") == [
        "Notes", "Journal caption"]
    # words added there are on the card behind it, which goes on from them
    click(pg, ".pfp-pop-side .pn-text")
    pg.keyboard.press("Control+End")
    pg.keyboard.type(" Checked.")
    time.sleep(0.8)
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    click(pg, "#deck-pfile .pn-card .pn-text", 0)
    pg.keyboard.press("Control+End")
    pg.keyboard.type(" Sent.")
    time.sleep(0.8)
    said = [n["text"] for n in pg.evaluate("SemApp.projNotes()")["f:fimg1"]]
    assert any(s.endswith(" Checked. Sent.") for s in said), said


def _tree(pg):
    """the project's list beside one of its presentations"""
    _show(pg, "d:Climate - Results")
    pg.wait_for_function("SemApp.deckState().name==='Climate - Results'",
                         timeout=8000)
    files_panel(pg)


def test_a_picture_whose_file_is_gone_is_tied_to_the_new_one(page):
    """A picture naming a project file that is no longer there is saved as
    a file again, and is then one picture of that file, not two."""
    pg = page
    _show(pg, "d:Climate - Results")
    pg.wait_for_function("SemApp.deckState().name==='Climate - Results'",
                         timeout=8000)
    pg.evaluate("""()=>{SemApp.deckPres().slides[0].annots.forEach(a=>{
      if(a.k==='image') a.pf='gone';});}""")
    _show(pg, "g:images")
    _notes_view(pg)
    assert [c[0] for c in pg.evaluate(CARDS)] == [
        "map.png", "A picture in “Results”"]
    pg.evaluate("""()=>document.querySelectorAll(
      '#deck-pfile .pn-card .pn-pic img')[1].click()""")
    pg.wait_for_function("!!document.querySelector('.pfp-pop-side .pn-ed')",
                         timeout=5000)
    click(pg, ".pfp-pop .dbtn", 0, "Save as file")
    pg.wait_for_function("""()=>{const a=SemApp.deckPres().slides[0].annots
      .find(x=>x.k==='image');return a&&a.pf&&a.pf!=='gone';}""",
                         timeout=8000)
    time.sleep(0.8)
    names = [c[0] for c in pg.evaluate(CARDS)]
    assert len(names) == 2 and "A picture in “Results”" not in names, names


def test_a_photo_album_holds_pictures_that_stay_in_all_images(page):
    pg = page
    aid = _new_album(pg, "Figures for the journal")
    peek_files(pg)
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '#pjt-list .pjt-row')].some(r=>r.textContent.includes(
      'Figures for the journal'))""")
    _show(pg, "a:" + aid)
    assert pg.evaluate("SemApp.projPage()") == "a:" + aid
    assert pg.evaluate("""()=>document.querySelector(
      '#deck-pfile').textContent.includes('Figures for the journal')""")
    # Add pictures: map.png and the picture inside Results
    click(pg, "#alb-add")
    pg.wait_for_function("!!document.getElementById('alb-pick')",
                         timeout=5000)
    tiles = pg.evaluate("""()=>[...document.querySelectorAll(
      '#alb-pick .pjt-tile')].map(t=>t.textContent)""")
    assert len(tiles) == 2, tiles
    click(pg, "#alb-pick .pjt-tile", 0)
    click(pg, "#alb-pick .pjt-tile", 1)
    click(pg, "#alb-pick-go")
    pg.wait_for_function("""(id)=>{const a=SemApp.projAlbums().find(
      x=>x.id===id);return a&&a.pics.length===2;}""", arg=aid, timeout=8000)
    pics = [a for a in pg.evaluate("SemApp.projAlbums()")
            if a["id"] == aid][0]["pics"]
    assert pics[0] == "fimg1"
    made = [f for f in pg.evaluate("SemApp.projFiles()")
            if f["id"] == pics[1]][0]
    assert made["path"].startswith("images/")
    # the album's page lists both; All images still lists every picture
    _show(pg, "a:" + aid)
    assert pg.evaluate("""()=>document.querySelectorAll(
      '#deck-pfile .pfp-img-row, #deck-pfile .pfp-tile, #deck-pfile .pn-card')
      .length""") == 2
    # a note written in the album is the picture's note everywhere
    _notes_view(pg)
    _type_in(pg, 0, "Panel a")
    _show(pg, "g:images")
    assert pg.evaluate("""()=>document.querySelector(
      '#deck-pfile .pn-card .pn-text').value""") == "Panel a"
    # Take out of the album, from a picture's right-click in the album
    _show(pg, "a:" + aid)
    click(pg, "#deck-pfile .pn-card .pn-pic", 0, button="right")
    pg.wait_for_function("!!document.getElementById('pic-row-menu')",
                         timeout=5000)
    click(pg, "#pic-row-menu .dbtn", 0, "Take out of the album")
    _wait_toast(pg, "is out of the album")
    pics = [a for a in pg.evaluate("SemApp.projAlbums()")
            if a["id"] == aid][0]["pics"]
    assert pics == [made["id"]]
    assert pg.evaluate("""()=>document.querySelectorAll(
      '#deck-pfile .pn-card').length""") == 1
    _show(pg, "g:images")
    assert pg.evaluate("""()=>document.querySelectorAll(
      '#deck-pfile .pn-card').length""") == 2


def _slide_menu(pg, xy):
    """the picture selected, then its right-click; every row's words,
    those behind another row too"""
    # a press on the empty slide first: the format bar of a caption just
    # added is over the picture above it
    at = pg.evaluate("""()=>{const r=document.querySelector(
      '#deck-stage .slide').getBoundingClientRect();
      return [r.right-12,r.bottom-12];}""")
    pg.mouse.click(*at)
    time.sleep(0.4)
    pg.mouse.click(*xy)
    time.sleep(0.4)
    pg.mouse.click(*xy, button="right")
    pg.wait_for_selector("#canvas-menu")
    return menu_rows(pg)


def test_a_slide_picture_is_saved_to_an_album_and_captioned(page):
    pg = page
    aid = _new_album(pg, "Talk figures")
    # a Caption tab on the picture pasted into Results
    _show(pg, "g:images")
    _notes_view(pg)
    click(pg, "#deck-pfile .pn-card .pn-new", 1)
    assert _ask(pg) == "Caption"
    _type_in(pg, 1, "Sea ice, September.")
    _show(pg, "d:Climate - Results")
    pg.wait_for_function("SemApp.deckState().name==='Climate - Results'",
                         timeout=8000)
    time.sleep(0.6)
    xy = pg.evaluate("""()=>{const s=SemApp.deckPres().slides[0].annots;
      const i=s.findIndex(a=>a.k==='image');
      const r=document.querySelector('.annot-layer .an-item[data-idx="'+i
        +'"]').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
    rows = _slide_menu(pg, xy)
    assert "Save to folder or photo album" in rows, rows
    assert "Caption from the notes: Caption" in rows, rows
    menu_row(pg, "Caption from the notes: Caption")
    caps = pg.evaluate("""()=>SemApp.deckPres().slides[0].annots.filter(
      a=>a.style==='caption').map(a=>a.text)""")
    assert caps == ["Figure {fig}. Sea ice, September."]
    # Save to: the album
    _slide_menu(pg, xy)
    menu_row(pg, "Save to folder or photo album")
    pg.wait_for_function("!!document.getElementById('pic-keep')", timeout=5000)
    click(pg, "#pic-keep .pic-keep-alb", 0, "Talk figures")
    pg.wait_for_function("""(id)=>{const a=SemApp.projAlbums().find(
      x=>x.id===id);return a&&a.pics.length===1;}""", arg=aid, timeout=8000)
    fid = [a for a in pg.evaluate("SemApp.projAlbums()")
           if a["id"] == aid][0]["pics"][0]
    # the slide's picture is tied to the new file; its notes went with it
    assert pg.evaluate("""(id)=>SemApp.deckPres().slides[0].annots.some(
      a=>a.k==='image'&&a.pf===id)""", fid)
    notes = pg.evaluate("SemApp.projNotes()")
    assert list(notes) == ["f:" + fid]
    assert notes["f:" + fid][1] == {"id": "t2", "name": "Caption",
                                    "text": "Sea ice, September."}
    # and the menu shows it in the album, a press away from taking it out
    rows = _slide_menu(pg, xy)
    assert "Caption from the notes: Caption" in rows
    menu_row(pg, "Save to folder or photo album")
    pg.wait_for_function("!!document.getElementById('pic-keep')", timeout=5000)
    assert pg.evaluate("""()=>document.querySelector('#pic-keep .pic-keep-alb')
      .classList.contains('on')""")
    pg.keyboard.press("Escape")


def _album(pg, aid):
    return [a for a in pg.evaluate("SemApp.projAlbums()") if a["id"] == aid][0]


def _fill(pg, aid, fid="fimg1"):
    """a picture file into the album, as a drop on its row does"""
    assert pg.evaluate("([k,d])=>SemApp.projMoveTo(k,d)",
                       ["f:" + fid, "a:" + aid])
    time.sleep(0.3)


def _file_control(pg):
    pg.evaluate("document.getElementById('pjt-settings').click()")
    pg.wait_for_function("!!document.getElementById('deck-folder')")
    time.sleep(0.5)


def _xy(pg, sel):
    """a point on the row, once the page has stopped scrolling to it"""
    pg.evaluate("(s)=>document.querySelector(s).scrollIntoView("
                "{block:'nearest',behavior:'instant'})", sel)
    time.sleep(0.3)
    return pg.evaluate("""(s)=>{const r=document.querySelector(s)
      .getBoundingClientRect();
      return [r.x+Math.min(90,r.width/2),r.y+r.height/2];}""", sel)


def _drag(pg, a, onto):
    """a row dragged onto the row `onto`, found once the drag has begun:
    the empty folders open a place to drop in, which moves the rows"""
    pg.mouse.move(*a)
    pg.mouse.down()
    pg.mouse.move(a[0] + 12, a[1] + 6)
    time.sleep(0.2)
    pg.mouse.move(*_xy(pg, onto), steps=8)
    time.sleep(0.2)
    pg.mouse.up()
    time.sleep(0.6)


def test_an_unused_picture_is_still_in_its_album(page):
    """All images can leave out a picture no slide uses; an album lists
    what was put in it."""
    pg = page
    aid = _new_album(pg, "Spare figures")
    fid = pg.evaluate("""async()=>{const c=document.createElement('canvas');
      c.width=90;c.height=60;c.getContext('2d').fillRect(5,5,50,30);
      const b=await new Promise(r=>c.toBlob(r,'image/png'));
      const k=await SemApp.projUploadMany('images',
        [{file:new File([b],'spare.png',{type:'image/png'})}]);
      return k[0].slice(2);}""")
    _fill(pg, aid, fid)
    _show(pg, "a:" + aid)
    assert "spare.png" in pg.evaluate(
        "document.getElementById('pfp-images').textContent")


def test_from_files_captions_the_picture_it_places(page):
    pg = page
    _show(pg, "g:images")
    _notes_view(pg)
    _type_in(pg, 0, "A map of the basin.")
    _show(pg, "d:Climate - Results")
    time.sleep(0.8)
    n = pg.evaluate("SemApp.deckPres().slides[0].annots.length")
    pg.evaluate("document.getElementById('et-pimage').click()")
    pg.wait_for_selector("#pic-pick:not([hidden])")
    pg.select_option("#pic-pick-cap", "Notes")
    click(pg, "#pic-pick .pjt-tile", 0, "map.png")
    time.sleep(1.2)
    pic, cap = pg.evaluate("SemApp.deckPres().slides[0].annots")[n:]
    assert (pic["k"], pic["pf"]) == ("image", "fimg1")
    assert cap["style"] == "caption"
    assert cap["text"].endswith("A map of the basin.")
    assert pic["cap"] == cap["capOf"]


def test_file_control_lists_an_album_and_takes_a_picture_into_it(page):
    pg = page
    _file_control(pg)
    click(pg, "#fc-new-album")
    _ask(pg, "Talk figures")
    aid = pg.evaluate("SemApp.projAlbums()[0].id")
    row = f'#deck-folder .fdp-files>[data-key="a:{aid}"]'
    # the album just made is picked, with its kind and how many it holds
    assert pg.evaluate("(s)=>document.querySelector(s).classList"
                       ".contains('is-sel')", row)
    assert "Photo album" in pg.evaluate(
        "(s)=>document.querySelector(s).textContent", row)
    pic = '#deck-folder .fdp-files>[data-key="f:fimg1"]'
    _drag(pg, _xy(pg, pic), row)
    assert _album(pg, aid)["pics"] == ["fimg1"]
    # the picture stays in its folder
    assert [f["path"] for f in pg.evaluate("SemApp.projFiles()")
            if f["id"] == "fimg1"] == ["images/map.png"]
    assert "1 picture" in pg.evaluate(
        "(s)=>document.querySelector(s).textContent", row)
    # a double-click opens it
    pg.mouse.dblclick(*_xy(pg, row))
    time.sleep(0.8)
    assert pg.evaluate("SemApp.projPage()") == "a:" + aid


def test_an_album_folds_open_in_the_tree(page):
    pg = page
    aid = _new_album(pg, "Talk figures")
    _tree(pg)
    row = f'#pjt-list .pjt-row[data-key="a:{aid}"]'
    kid = f'#pjt-list .pjt-row[data-key="a:{aid}/fimg1"]'
    here = "(s)=>!!document.querySelector(s)"
    # empty: nothing to fold
    assert not pg.evaluate("(s)=>document.querySelector(s)"
                           ".hasAttribute('aria-expanded')", row)
    _fill(pg, aid)
    assert not pg.evaluate(here, kid)
    pane_click(pg, row + " .rp-chev")
    assert pg.evaluate(here, kid)
    # its picture opens the file's own page
    pg.evaluate("""(s)=>document.querySelector(s).dispatchEvent(
      new MouseEvent('dblclick',{bubbles:true}))""", kid)
    time.sleep(0.6)
    assert pg.evaluate("SemApp.projPage()") == "f:fimg1"
    # Delete on it takes it out of the album, and deletes no file
    _tree(pg)
    pg.evaluate("(s)=>document.querySelector(s).focus()", kid)
    pg.keyboard.press("Delete")
    time.sleep(0.4)
    assert _album(pg, aid)["pics"] == []
    assert pg.evaluate("SemApp.projFiles().some(f=>f.id==='fimg1')")


def test_an_album_goes_with_its_folder(page):
    pg = page
    aid = _new_album(pg, "Talk figures")
    _tree(pg)
    pg.evaluate("(d)=>SemApp.projMoveTo(d,'figures')", "a:" + aid)
    time.sleep(0.4)
    assert _album(pg, aid)["loc"] == "figures"
    folder = '#pjt-list .pjt-row[data-key="p:%s"]'
    # renamed: the album is in the folder under its new name
    pg.evaluate("(s)=>document.querySelector(s).focus()", folder % "figures")
    pg.keyboard.press("F2")
    _ask(pg, "plots")
    assert _album(pg, aid)["loc"] == "plots"
    assert "figures" not in pg.evaluate("SemApp.projDirs()")
    # deleted: the album moves up, and the folder is gone
    pg.evaluate("(s)=>document.querySelector(s).focus()", folder % "plots")
    pg.keyboard.press("Delete")
    time.sleep(0.5)
    assert "loc" not in _album(pg, aid)
    assert not pg.evaluate("(s)=>!!document.querySelector(s)",
                           folder % "plots")


def test_notes_and_albums_come_back_from_the_folder_on_disk(page):
    pg = page
    aid = _new_album(pg, "Figures for the journal")
    _fill(pg, aid)
    _show(pg, "a:" + aid)
    _notes_view(pg)
    _type_in(pg, 0, "Panel a")
    want = pg.evaluate("SemApp.projNotes()")
    assert want["f:fimg1"][0]["text"] == "Panel a"
    _save_into(pg, "disk")
    # opened by a browser that has never seen the project
    pg.evaluate("""async()=>{localStorage.clear();
      for(const d of await indexedDB.databases()) indexedDB.deleteDatabase(
        d.name);}""")
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckOpenFolderDir==='function'",
                         timeout=60000)
    assert pg.evaluate("SemApp.deckFolders().length") == 0
    opened = ("navigator.storage.getDirectory().then(r=>r.getDirectoryHandle("
              "'disk.junoview')).then(h=>SemApp.deckOpenFolderDir(h))")
    pg.evaluate(opened)
    pg.wait_for_function("SemApp.projOn()&&SemApp.projAlbums().length===1",
                         timeout=15000)
    assert _album(pg, aid)["name"] == "Figures for the journal"
    assert _album(pg, aid)["pics"] == ["fimg1"]
    assert pg.evaluate("SemApp.projNotes()") == want


def test_an_album_deleted_while_it_is_open_takes_its_page_and_tab(page):
    pg = page
    aid = _new_album(pg, "Short lived")
    _show(pg, "a:" + aid)
    up = "()=>(document.querySelector('#deck-pfile')||{innerText:''})" \
        ".innerText.includes('Short lived')"
    assert pg.evaluate(up)
    # from the list over File control: an album's page has no side tabs
    files_pop(pg)
    row = "(s)=>document.querySelector(s).focus()"
    pg.evaluate(row, f'#pjt-list .pjt-row[data-key="a:{aid}"]')
    pg.keyboard.press("Delete")
    time.sleep(0.8)
    assert not [a for a in pg.evaluate("SemApp.projAlbums()")
                if a["id"] == aid]
    assert not pg.evaluate(up)
    assert not pg.evaluate(
        "()=>[...document.querySelectorAll('.sht-tab,.sht')].some(e=>"
        "e.getClientRects().length&&e.textContent.includes('Short lived'))")
