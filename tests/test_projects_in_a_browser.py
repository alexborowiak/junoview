"""Projects, in a real Chromium.

A project opened from a file shows its files beside the editor as a tree
(folders first, an empty one kept, All images under it), and the tabs
along the top are only its open files. A double-click opens a picture, a
references file or the list of every picture as a tab, and a presentation as
a tab of its own. Closing every tab leaves a page that says how to open
one. A new folder is made from the list's button, two files are uploaded
into it, and a presentation is dragged into a folder with a real mouse.
Insert's Project image puts the project's picture on the slide linked to its
file, and All images then counts the use. Cite on the references page puts
the citation on the slide. Home shows every tab again, the project as one;
its tab goes back in. Add existing moves a loose presentation in, leaving
only the project's copy.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import base64
import json
import os
import struct
import time
import uuid
import zlib

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    center,
    dblclick,
    deck,
    drag,
    files_panel,
    launch,
    menu_row,
    open_from_file_control,
    peek_files,
    ribbon_click,
    serve,
)
from decks_browser_helpers import click as _click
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


def _data(png: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(png).decode()


MAP = _data(_png(160, 120, (40, 120, 200)))
PASTED = _data(_png(90, 60, (220, 90, 40)))


def _library(path):
    a = deck("Climate - Intro", 3)
    b = deck("Climate - Methods", 4)
    c = deck("Climate - Results", 2)
    loose = deck("Loose talk", 2)
    b["slides"][1]["annots"].append({"k": "image", "x": 10, "y": 10,
                                     "w": 30, "h": 20, "src": MAP,
                                     "pf": "fimg1"})
    c["slides"][0]["annots"].append({"k": "image", "x": 10, "y": 10,
                                     "w": 30, "h": 20, "src": PASTED})
    proj = {"name": "Climate", "kind": "binder", "slides": [],
            "members": [{"deck": "Climate - Intro", "own": 1},
                        {"deck": "Climate - Methods", "own": 1,
                         "loc": "chapters"},
                        {"deck": "Climate - Results", "own": 1,
                         "loc": "chapters"}],
            "at": "Climate - Intro", "play": "one",
            "dirs": ["images", "chapters", "drafts"],
            "files": [{"id": "fimg1", "path": "images/map.png",
                       "type": "image/png", "w": 160, "h": 120,
                       "size": 300, "data": MAP},
                      {"id": "fbib1", "path": "references.bib",
                       "type": "text/x-bibtex",
                       "text": "@article{smith2020,\n  author = {Smith, Jo},"
                               "\n  title = {Sea ice},\n  year = {2020},\n"
                               "  journal = {Nature}\n}\n"}]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        a, b, c, loose, proj]}), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    d = tmp_path_factory.mktemp("lib")
    (d / "upload-a.png").write_bytes(_png(64, 64, (30, 200, 90)))
    (d / "more.bib").write_text("@book{doe2019,\n author={Doe, Ann},\n"
                                " title={Ice},\n year={2019}\n}\n",
                                encoding="utf-8")
    yield url, _library(d / "library.junoview"), d
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib, d = site
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(0.8)
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(lib))
    pg.wait_for_function("SemApp.projOn&&SemApp.projOn()==='Climate'",
                         timeout=30000)
    time.sleep(1.2)
    pg.files_dir = d
    # what the project opened on (it opens with nothing open, on File
    # control), kept for the test that checks it; then Intro is opened from
    # its row and the project's list brought up beside it, as the rest of
    # these tests start from
    pg.wait_for_function("!!document.getElementById('deck-folder')",
                         timeout=10000)
    pg.opened = _state(pg)
    pg.opened["folder"] = pg.evaluate(
        "!!document.getElementById('deck-folder')")
    pg.opened["pfile"] = pg.evaluate(
        "!!document.getElementById('deck-pfile')")
    pg.opened["rows"] = pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-files .ct-nm')].map(e=>e.textContent.trim())""")
    open_from_file_control(pg, "Climate - Intro")
    peek_files(pg)
    yield pg
    browser.close()
    pw.stop()
    assert not errors, errors


def _state(pg):
    return pg.evaluate("""()=>({tabs:SemApp.projTabs(SemApp.projOn()),
      page:SemApp.projPage(),name:(SemApp.deckState()||{}).name,
      top:[...document.querySelectorAll('#top-tabstrip > .top-pres-tab')].filter(e=>
        getComputedStyle(e).display!=='none'&&e.offsetWidth)
        .map(e=>e.textContent.trim()),
      tree:[...document.querySelectorAll('#pjt-list .pjt-row')].map(r=>
        [r.querySelector('.nm').textContent,
         parseInt(r.getAttribute('aria-level'),10)]),
      lib:!document.getElementById('pj-pres').hidden})""")


# File control's list has no New, Folder, Add files or Add existing in sight
# (its page has them); pressed here for what they do
HIDDEN_DOORS = ("#pjt-new", "#pjt-folder", "#pjt-upload", "#pjt-add",
                "#pjt-nb")


def click(pg, sel, idx=0, text=None, button="left"):
    """a click, File control's panel up first for a row in it"""
    if sel in HIDDEN_DOORS:
        pg.evaluate("s=>document.querySelector(s).click()", sel)
        time.sleep(0.45)
        return
    if sel.lstrip().startswith(("#pjt", "#filespane")):
        peek_files(pg)
    _click(pg, sel, idx, text, button)


def _dbl(pg, text):
    peek_files(pg)
    c = center(pg, "#pjt-list .pjt-row", 0, text)
    assert c, text
    pg.mouse.move(c[0], c[1], steps=3)
    time.sleep(0.1)
    pg.mouse.dblclick(c[0], c[1])
    time.sleep(0.6)


def _bar(pg, name):
    """a file's tab in the bar under the page, or its row in N more where
    the bar has no room for it whole"""
    tab = "#sht-tabs .sht-tab:not([hidden])"
    if center(pg, tab, 0, name):
        click(pg, tab, 0, name)
        return
    click(pg, "#sht-more")
    click(pg, ".sht-more-menu .vw-opt", 0, name)


def _close_current(pg):
    c = center(pg, "#top-tabstrip .top-pres-tab.current .tab-b")
    assert c
    pg.mouse.move(c[0], c[1], steps=2)
    time.sleep(0.2)
    pg.mouse.click(c[0], c[1])
    time.sleep(0.6)


def _saved(pg):
    """Where the project is saved: said on hover over its name (the tooltip
    keeps the words in data-tip once the pointer has been on it)."""
    return pg.evaluate("""()=>{const h=document.querySelector('.fdp-name');
      return h.title||h.getAttribute('data-tip')||'';}""")


def test_a_project_opens_with_nothing_open_on_file_control(page):
    o = page.opened
    # no tab, no file on screen: File control with every file, not a "No
    # file is open" page
    assert o["tabs"] == [] and o["page"] == "empty" and o["top"] == [], o
    assert o["folder"] and not o["pfile"], o
    assert "Intro" in o["rows"], o


def test_a_project_is_a_tree_and_its_tabs_are_its_open_files(page):
    pg = page
    s = _state(pg)
    assert not s["lib"]          # the presentations' list is set aside
    # only files: the project's own pages are the buttons under it
    assert s["tree"] == [["chapters", 1], ["Methods", 2],
                         ["Results", 2], ["drafts", 1], ["images", 1],
                         ["map.png", 2], ["Intro", 1],
                         ["references.bib", 1]]
    # the file opened from the tree is open, and is the only tab
    assert s["name"] == "Climate - Intro" and s["top"] == ["Intro"]
    _dbl(pg, "map.png")
    _dbl(pg, "references.bib")
    assert pg.evaluate("[...document.querySelectorAll('#pjt-all button')]"
                       ".map(b=>b.textContent.trim())") == [
        "Full page", "All images", "All references"]
    pg.evaluate("document.getElementById('pjt-all-images').click()")
    time.sleep(0.6)
    s = _state(pg)
    assert s["top"] == ["Intro", "map.png", "references.bib", "All images"]
    assert s["page"] == "g:images"
    # Asset pages leave the project tabs reachable at the bottom too.
    assert pg.evaluate("""() => [...document.querySelectorAll(
      '#sht-tabs .sht-tab')].map(t=>t.textContent.trim())""") == s["top"]
    _bar(pg, "map.png")
    assert _state(pg)["page"].startswith("f:")
    _bar(pg, "All images")
    rows = pg.evaluate("""()=>[...document.querySelectorAll(
      '#pfp-images tbody tr')].map(r=>[r.querySelector('.pfp-path')
        .textContent,r.querySelector('.pfp-used').textContent,
        r.querySelector('.pfp-size').textContent])""")
    assert rows[0][0] == "images/map.png" and "Methods › slide 2" in rows[0][1]
    assert "160 × 120 px" in rows[0][2]
    assert rows[1][0] == "Inside “Results”" and "Results › slide 1" in rows[1][1]
    # a single click on a file selects it; only a double-click opens
    click(pg, "#pjt-list .pjt-row", 0, "Results")
    assert _state(pg)["page"] == "g:images"
    _dbl(pg, "Results")
    s = _state(pg)
    assert s["name"] == "Climate - Results" and s["page"] == ""
    assert s["top"][-1] == "Results"
    # every tab closed: File control, no stray tab
    for _ in range(6):
        if not center(pg, "#top-tabstrip .top-pres-tab.current .tab-b"):
            break
        _close_current(pg)
    s = _state(pg)
    assert s["tabs"] == [] and s["page"] == "empty" and s["top"] == []
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    assert pg.evaluate("!document.getElementById('deck-pfile')")


def test_bottom_tab_close_keeps_the_project_file(page):
    pg = page
    _dbl(pg, "map.png")
    assert pg.evaluate("""() => [...document.querySelectorAll('#sht-tabs .sht-close')]
      .some(b=>b.getAttribute('aria-label')==='Close map.png')""")
    pg.evaluate("""() => [...document.querySelectorAll('#sht-tabs .sht-close')]
      .find(b=>b.getAttribute('aria-label')==='Close map.png').click()""")
    assert "map.png" not in _state(pg)["top"]
    assert "map.png" in [r[0] for r in _state(pg)["tree"]]


def test_folders_uploads_and_a_drag(page):
    pg = page
    click(pg, "#pjt-list .pjt-row", 0, "Intro")      # at the top level
    click(pg, "#pjt-folder")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.fill("#ask-in", "figures")
    pg.keyboard.press("Enter")
    time.sleep(0.6)
    assert "figures" in pg.evaluate("SemApp.projDirs()")
    click(pg, "#pjt-list .pjt-row", 0, "figures")
    # Upload asks the browser's own picker first (it hands over the file
    # itself, to read again); without one, the file field
    pg.evaluate("window.showOpenFilePicker=undefined")
    with pg.expect_file_chooser() as fc:
        click(pg, "#pjt-upload")
    d = pg.files_dir
    fc.value.set_files([str(d / "upload-a.png"), str(d / "more.bib")])
    pg.wait_for_function("SemApp.projFiles().length===4", timeout=10000)
    paths = [f["path"] for f in pg.evaluate("SemApp.projFiles()")]
    assert "figures/upload-a.png" in paths and "figures/more.bib" in paths
    up = [f for f in pg.evaluate("SemApp.projFiles()")
          if f["path"] == "figures/upload-a.png"][0]
    assert (up["w"], up["h"]) == (64, 64) and "data" not in up
    # a real drag: Intro onto chapters
    peek_files(pg)
    a = center(pg, "#pjt-list .pjt-row", 0, "Intro")
    b = center(pg, "#pjt-list .pjt-row", 0, "chapters")
    pg.mouse.move(a[0], a[1])
    pg.mouse.down()
    for k in range(1, 12):
        pg.mouse.move(a[0] + (b[0] - a[0]) * k / 11,
                      a[1] + (b[1] - a[1]) * k / 11)
        time.sleep(0.03)
    assert pg.evaluate("document.querySelector('#pjt-list .dropping .nm')"
                       ".textContent").startswith("chapters")
    pg.mouse.up()
    time.sleep(0.6)
    tree = _state(pg)["tree"]
    assert tree[0:4] == [["chapters", 1], ["Intro", 2], ["Methods", 2],
                         ["Results", 2]]
    # the menu's Move to takes it back to the top
    click(pg, "#pjt-list .pjt-row", 0, "Intro", button="right")
    click(pg, "#pjt-menu .vw-opt", 0, "The top of the project")
    assert ["Intro", 1] in _state(pg)["tree"]


def test_project_button_opens_folder_view_without_side_panel(page):
    pg = page
    files_panel(pg, False)
    click(pg, "#sht-contents")
    assert pg.evaluate("!document.getElementById('deck-folder').hidden")
    assert pg.evaluate("document.getElementById('sht-contents')"
                       ".textContent.trim()") == "File control"
    assert pg.evaluate("""() => {
      const row=document.querySelector('.fdp-row');
      return row.querySelector('.ct-hd').getBoundingClientRect().height<60
        && !row.textContent.includes('Show tab');
    }""")
    names = pg.evaluate("""() => [...document.querySelectorAll(
      '.fdp-files .pjt-row .nm, .fdp-files .fdp-row .ct-nm')]
      .map(e=>e.textContent)""")
    assert "chapters" in names and "Methods" in names and "map.png" in names
    assert pg.evaluate("""() => {
      const r=document.querySelector('.fdp-row[data-deck="Climate - Methods"]');
      return !!r.querySelector('.ct-c-sz')
        && parseInt(r.querySelector('.ct-c-name').style.paddingLeft)>0;
    }""")
    dblclick(pg, '.fdp-row[data-deck="Climate - Methods"] .ct-go')
    assert _state(pg)["name"] == "Climate - Methods"


def test_new_project_logbook_asks_for_a_name(page):
    pg = page
    click(pg, "#sht-add")
    click(pg, "#sht-new-log")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=10000)
    assert "New logbook" in pg.inner_text("#ask-dlg")
    pg.fill("#ask-in", "Research notes")
    pg.keyboard.press("Enter")
    time.sleep(0.5)
    # made, not opened: File control shows it, its row picked
    assert pg.evaluate("document.querySelector('#deck-folder .fdp-row.is-sel')"
                       ".dataset.deck") == "Climate - Research notes"
    dblclick(pg, "#deck-folder .fdp-row.is-sel .ct-go")
    time.sleep(0.5)
    assert _state(pg)["name"] == "Climate - Research notes"


def test_a_picture_from_the_project_and_a_citation(page):
    pg = page
    n0 = pg.evaluate("SemApp.projUses('fimg1')")
    tab = pg.evaluate("document.getElementById('et-pimage')"
                      ".closest('[data-tab]').dataset.tab")
    pg.evaluate("t=>[...document.querySelectorAll('#rbn-tabs [data-tab]')]"
                ".find(x=>x.dataset.tab===t).click()", tab)
    time.sleep(0.4)
    click(pg, "#et-pimage")
    click(pg, "#pic-pick .pjt-tile", 0, "map.png")
    assert pg.evaluate("SemApp.projUses('fimg1')") == n0 + 1

    def cites():
        return pg.evaluate("""()=>SemApp.deckPres().slides.flatMap(
          s=>(s.annots||[]).filter(a=>a.text==='[@smith2020]')).length""")

    # a .bib opens in the References pane, beside the slide. Cite with no
    # text box chosen: a text box holding the citation...
    _dbl(pg, "references.bib")
    click(pg, "#citepane button", 0, "Cite")
    time.sleep(0.4)
    assert cites() == 1
    # ...drawn as its number, from the project's .bib file
    assert "[1]" in pg.inner_text("#deck-stage")
    # and Open as a tab is the file's own page, whose Cite goes back to
    # the slide with it
    pg.keyboard.press("Escape")
    click(pg, "#citepane button", 1, "Open as a tab")
    pg.wait_for_function("SemApp.projPage()==='f:fbib1'", timeout=5000)
    click(pg, "#deck-pfile .pfp-ref button", 0, "Cite")
    time.sleep(0.4)
    assert pg.evaluate("SemApp.projPage()") == ""
    assert cites() == 2


def test_home_shows_everything_and_the_project_is_one_tab(page):
    pg = page
    pg.evaluate("SemApp.goHome(true)")
    time.sleep(0.8)
    assert _state(pg)["top"] == ["Climate"]
    click(pg, "#top-tabstrip .top-pres-tab", 0, "Climate")
    time.sleep(0.8)
    s = _state(pg)
    assert s["top"] == ["Intro"] and not s["lib"]


def test_move_into_the_project_leaves_only_its_copy(page):
    pg = page
    click(pg, "#pjt-list .pjt-row", 0, "drafts")
    click(pg, "#pjt-add")
    click(pg, "#bnd-pick .bp-row", 0, "Loose talk")
    assert pg.inner_text("#bp-move").strip() == "Move into project"
    click(pg, "#bp-move")
    time.sleep(1)
    names = [d["name"] for d in pg.evaluate("SemApp.deckNames()")]
    assert "Loose talk" not in names and "Climate - Loose talk" in names
    tree = _state(pg)["tree"]
    assert tree[tree.index(["drafts", 1]) + 1] == ["Loose talk", 2]


def test_rename_project_and_its_open_file(page):
    pg = page
    click(pg, "#sht-contents")
    pg.evaluate("document.querySelector('.fdp-name').dispatchEvent("
                "new MouseEvent('dblclick', {bubbles:true}))")
    pg.fill('#ask-in', 'New project')
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(0.5)
    assert pg.evaluate("SemApp.projOn()") == 'New project'
    assert pg.evaluate("document.querySelector('.fdp-name').textContent") \
        == "New project"
    pg.evaluate("""() => {const r=[...document.querySelectorAll('.fdp-row')]
      .find(x=>x.textContent.includes('Intro'));r.dispatchEvent(new MouseEvent(
      'contextmenu',{bubbles:true,clientX:200,clientY:200}));}""")
    click(pg, '#pjt-menu .vw-opt', 0, 'Rename')
    pg.fill('#ask-in', 'New intro')
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(0.5)
    assert 'New intro' in pg.evaluate("document.querySelector('#fdp-col').textContent")
    assert pg.evaluate("SemApp.deckState().name") == 'New project - New intro'
    # the open file's tab follows the rename, once
    assert pg.evaluate("SemApp.projTabs('New project')").count(
        'd:New project - New intro') == 1
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("SemApp.deckFolderOpen", timeout=30000)
    pg.wait_for_function("SemApp.deckFolders().length>0", timeout=10000)
    pg.evaluate("SemApp.deckFolderOpen('New project')")
    time.sleep(1)
    pg.wait_for_function("SemApp.projOn && SemApp.projOn()==='New project'",
                         timeout=3000)
    # opened again it is on File control, with the tabs it had, and lists
    # the renamed file under its new name
    pg.wait_for_function("!!document.getElementById('deck-folder')",
                         timeout=5000)
    assert pg.evaluate("SemApp.projTabs('New project')") == [
        'd:New project - New intro']
    assert 'New intro' in pg.evaluate(
        "document.querySelector('#fdp-col').textContent")


def test_project_group_and_drag_files_into_folders(page):
    pg = page
    assert pg.evaluate("""() => [...document.querySelectorAll('#top-tabstrip .tg-head')]
      .some(e=>e.textContent.includes('Climate'))""")
    _dbl(pg, 'Methods')
    # no +/-: the project chip's own arrow is File control's Show open files
    # at the top
    assert not pg.evaluate("!!document.querySelector('#top-tabstrip "
                           ".tg-project-fold')")
    chev = '#top-tabstrip .tg-project .tg-chev'
    pg.evaluate(f"document.querySelector('{chev}').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate(f"""() => {{
      const old=document.querySelector('.top-pres-tab[data-pres="Climate - Intro"]');
      const c=document.querySelector('{chev}');
      return getComputedStyle(old).display==='none' && c.textContent==='▸'
        && document.body.classList.contains('proj-hide-top-tabs');
    }}""")
    pg.evaluate(f"document.querySelector('{chev}').click()")
    pg.wait_for_timeout(300)
    click(pg, '#top-tabstrip .tg-project')
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    assert pg.evaluate(f"""() => {{
      const c=document.querySelector('{chev}');
      return c.textContent==='▾'
        && !document.body.classList.contains('proj-hide-top-tabs');
    }}""")
    assert pg.evaluate("""() => {
      const dir=[...document.querySelectorAll('.fdp-files .pjt-dir')]
        .find(e=>e.dataset.path==='chapters');
      const root=document.querySelector('.fdp-row[data-deck="Climate - Intro"] .ct-go');
      const child=document.querySelector(
        '.fdp-row[data-deck="Climate - Methods"] .ct-go');
      const icon=dir.querySelector('.rp-ic .bic');
      const x=e=>e.getBoundingClientRect().left;
      return Math.abs(x(icon)-x(root.querySelector('.bic')))<3
        && x(child.querySelector('.bic'))-x(icon)>=25
        && getComputedStyle(dir.querySelector('.nm')).fontSize===
          getComputedStyle(root).fontSize
        && getComputedStyle(icon).width===
          getComputedStyle(root.querySelector('.bic')).width;
    }""")
    pg.set_viewport_size({'width': 900, 'height': 800})
    assert pg.evaluate("""() => {
      const row=document.querySelector('.fdp-row[data-deck="Climate - Intro"]');
      return ['.ct-c-kind','.ct-c-where','.fdp-ro','.fdp-more']
        .every(s=>{const e=row.querySelector(s);return e && e.offsetWidth>0;});
    }""")
    pg.set_viewport_size({'width': 1320, 'height': 800})
    pg.wait_for_timeout(200)
    # a wide window has bigger tabs, each as wide as its name and no wider
    pg.set_viewport_size({'width': 1800, 'height': 900})
    pg.wait_for_timeout(200)
    got = pg.evaluate("""() => [...document.querySelectorAll(
        '.sht-project-tabs .sht-tab')].map(t=>{
      const k=document.createRange(); k.selectNodeContents(t);
      return [getComputedStyle(t).fontSize,t.scrollWidth-t.clientWidth,
        Math.round(t.getBoundingClientRect().width
          -k.getBoundingClientRect().width)];})""")
    assert got and all(f == '14px' and cut <= 1 and spare < 60
                       for f, cut, spare in got), got
    pg.set_viewport_size({'width': 1320, 'height': 800})
    pg.wait_for_timeout(200)
    start = center(pg, '.fdp-row[data-deck="Climate - Intro"] .ct-go')
    target = center(pg, '.fdp-row[data-deck="Climate - Methods"] .ct-go')
    assert start and target
    pg.mouse.move(start[0], start[1])
    pg.mouse.down()
    pg.mouse.move(target[0], target[1], steps=12)
    pg.mouse.up()
    time.sleep(0.5)
    assert pg.evaluate("""() => {
      const d=[...document.querySelectorAll('.fdp-files .pjt-dir')]
        .find(e=>e.dataset.path==='chapters');
      const r=document.querySelector('.fdp-row[data-deck="Climate - Intro"]');
      return d && r && d.compareDocumentPosition(r)&Node.DOCUMENT_POSITION_FOLLOWING
        && parseInt(r.querySelector('.ct-c-name').style.paddingLeft)>0;
    }""")
    start = center(pg, '.fdp-row[data-deck="Climate - Intro"] .ct-go')
    pg.mouse.move(start[0], start[1])
    pg.mouse.down()
    pg.mouse.move(start[0]+10, start[1], steps=3)
    target = center(pg, '.pjt-dropzone[data-path="drafts"]')
    assert target
    pg.mouse.move(target[0], target[1], steps=12)
    pg.mouse.up()
    pg.wait_for_function("""() => {
      const r=document.querySelector('.fdp-row[data-deck="Climate - Intro"]');
      return r && r.dataset.folder==='drafts';
    }""")
    assert not pg.evaluate("!!document.querySelector('.fdp-files .ct-grip')")
    assert pg.evaluate("!!document.getElementById('fc-new-folder') && "
                       "!!document.getElementById('fc-upload')")
    assert not pg.evaluate("!!document.querySelector('#fdp-col .fdp-add')")
    assert pg.evaluate("""() => {
      const h=document.querySelector('.fdp-head');
      const name=h.querySelector('.fdp-name').getBoundingClientRect();
      const icon=h.querySelector('.fdp-ic').getBoundingClientRect();
      return !h.querySelector('.fdp-rename') && icon.top<=name.top+3
        && !h.querySelector('.fdp-location');
    }""")
    pg.evaluate("document.getElementById('fc-set-top').click()")
    assert pg.evaluate("document.body.classList.contains('proj-hide-top-tabs')")
    assert pg.evaluate("!!document.querySelector('#deck-sheets:not([hidden])')")
    pg.evaluate("document.getElementById('fc-set-bottom').click()")
    assert pg.evaluate("document.getElementById('deck-sheets').hidden")
    pg.evaluate("document.getElementById('fc-set-top').click()")
    assert not pg.evaluate("document.body.classList.contains('proj-hide-top-tabs')")
    pg.evaluate("document.getElementById('fc-set-bottom').click()")
    assert not pg.evaluate("document.getElementById('deck-sheets').hidden")
    click(pg, '#fc-new-folder')
    pg.fill('#ask-in', 'New folder')
    pg.evaluate("document.getElementById('ask-ok').click()")
    pg.wait_for_function("""() => [...document.querySelectorAll('.fdp-files .pjt-dir')]
      .some(e=>e.textContent.includes('New folder'))""", timeout=5000)
    pg.evaluate("""() => {window.pickRequested=false;window.showDirectoryPicker=()=>{
      window.pickRequested=true;
      return Promise.reject(new DOMException('','AbortError'));};}""")
    # where it is saved is changed from the ribbon
    click(pg, '#fc-save-folder')
    click(pg, '#ask-ok')
    assert pg.evaluate('window.pickRequested')


def test_file_control_details_and_large_icons(page):
    """File control has a "show details" button that adds size, storage and
    editing, and a large icons view. Pointing at a file in either view
    brings its preview up in Home's card, unless it is pinned below."""
    pg = page
    click(pg, "#sht-contents")
    pg.wait_for_function("!!document.getElementById('deck-folder')",
                         timeout=5000)
    shown = """()=>['.ct-c-sz','.ct-c-where','.ct-c-opt'].map(s=>{
      const e=document.querySelector('#deck-folder .fdp-row '+s);
      return !!e&&getComputedStyle(e).display!=='none';})"""
    # these suites start with the details shown (decks_browser_helpers):
    # Hide details takes size, storage and editing away, and says so
    assert pg.evaluate(shown) == [True, True, True]
    click(pg, "#deck-folder .fdp-detbtn")
    assert pg.evaluate(shown) == [False, False, False]
    assert pg.evaluate("document.querySelector('#deck-folder .fdp-detbtn')"
                       ".textContent.trim()") == "Show details"
    assert pg.evaluate("localStorage.getItem('junoview:fdp-details')") == ""
    # the file, its kind and what it holds are still there
    assert pg.evaluate("""()=>['.ct-c-kind','.ct-c-n'].every(s=>{
      const e=document.querySelector('#deck-folder .fdp-row '+s);
      return !!e&&getComputedStyle(e).display!=='none';})""")
    click(pg, "#deck-folder .fdp-detbtn")
    assert pg.evaluate(shown) == [True, True, True]
    # Large icons: one folder at a time. First the project's own: its
    # folders, each a folder with its name under, then its files, each a
    # picture with its name under (references have nothing to picture:
    # their mark)
    click(pg, "#deck-folder .fdp-viewb[data-view='icons']")
    tiles = """()=>[...document.querySelectorAll('#deck-folder .fdp-icon')]
      .map(t=>[t.querySelector('.fdp-icon-nm').textContent.trim(),
        t.classList.contains('fdp-icon-dir')?'folder'
        :t.querySelector('.fdp-icon-th .mini-diagram,.fdp-icon-th img')
          ?'picture':'mark',
        [...t.children].map(c=>c.className.split(' ')[0])])"""
    top = [["chapters", "folder"], ["drafts", "folder"], ["images", "folder"],
           ["Intro", "picture"], ["references.bib", "mark"]]
    got = pg.evaluate(tiles)
    assert [t[:2] for t in got] == top, got
    # nothing on a tile but what is over the name, and the name; the open
    # file says it is open, and a file has its tick, unseen until the tile
    # is pointed at
    plain = ["fdp-icon-th", "fdp-icon-nm"]
    assert [t[2] for t in got] == [
        plain, plain, plain, plain + ["fdp-open-label", "fdp-tick"],
        plain + ["fdp-tick"]], got
    pg.mouse.move(4, 4)
    pg.wait_for_timeout(300)
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-icon .fdp-tick')].map(
        e=>getComputedStyle(e).opacity)""") == ["0", "0"]
    # the project's own files have no way back over them
    path = "#deck-folder .fdp-path"
    assert not pg.evaluate(f"!!document.querySelector('{path}')")
    # an empty folder says what to do with it, and Backspace goes back up
    drafts = "#deck-folder .fdp-icon-dir[data-path='drafts']"
    dblclick(pg, drafts)
    assert "Empty folder" in pg.inner_text(
        "#deck-folder .fdp-ig[data-path='drafts']")
    assert pg.evaluate(f"""()=>[...document.querySelectorAll(
      '{path} .fdp-crumb')].map(c=>[c.tagName,c.textContent.trim()])""") == [
        ["BUTTON", "Climate"], ["SPAN", "drafts"]]
    pg.keyboard.press("Backspace")
    time.sleep(0.5)
    assert [t[:2] for t in pg.evaluate(tiles)] == top
    # a file dragged onto a folder goes into it, and the folder on screen
    # stays on screen
    bib = "#deck-folder .fdp-icon[data-key='f:fbib1']"
    where = "SemApp.projFiles().find(f=>f.id==='fbib1').path"
    drag(pg, center(pg, bib), center(pg, drafts))
    assert pg.evaluate(where) == "drafts/references.bib"
    assert [t[:2] for t in pg.evaluate(tiles)] == top[:4]
    # ...and from there onto the project's name over the files, out again
    dblclick(pg, drafts)
    assert [t[:2] for t in pg.evaluate(tiles)] == [["references.bib", "mark"]]
    drag(pg, center(pg, bib), center(pg, path + " button.fdp-crumb"))
    assert pg.evaluate(where) == "references.bib"
    assert pg.evaluate(tiles) == []
    # the name over the files goes back up
    click(pg, path + " button.fdp-crumb")
    assert [t[:2] for t in pg.evaluate(tiles)] == top
    # a folder is opened as a file is: its files, each slide whole in its
    # frame, the shape it has
    dblclick(pg, "#deck-folder .fdp-icon-dir[data-path='chapters']")
    assert [t[:2] for t in pg.evaluate(tiles)] == [
        ["Methods", "picture"], ["Results", "picture"]]
    assert pg.evaluate("""()=>{const t=document.querySelector(
      "#deck-folder .fdp-icon[data-deck='Climate - Methods'] .fdp-icon-th"),
      m=t.querySelector('.mini-diagram'),a=t.getBoundingClientRect(),
      b=m.getBoundingClientRect();
      return [Math.round(b.width),Math.round(b.height),b.left>=a.left
        &&b.right<=a.right&&b.top>=a.top&&b.bottom<=a.bottom];}""") == [
        160, 90, True]
    # no Show details there, and the choice is remembered
    assert not pg.evaluate("[...document.querySelectorAll('#deck-folder "
                           ".fdp-detbtn')].some(b=>/details/.test("
                           "b.textContent))")
    assert pg.evaluate("localStorage.getItem('junoview:fdp-view')") == \
        "icons"
    # unpinned, pointing at a presentation brings its preview up in the
    # card Home's rows use, gone again when the pointer leaves
    click(pg, "#fdp-pv-btn")
    assert not pg.evaluate("!!document.getElementById('fdp-pv')")
    card = """()=>{const p=document.querySelector('.pv-card');
      if(!p||p.hidden) return null;const r=p.getBoundingClientRect();
      return {name:p.querySelector('.pv-name').textContent,
        says:p.querySelector('.pv-sub').textContent,
        slides:p.querySelectorAll('.pv-slide').length,
        buttons:[...p.querySelectorAll('.pv-head button')].map(
          b=>b.textContent.trim()),
        inside:r.left>=0&&r.top>=0&&r.right<=innerWidth
          &&r.bottom<=innerHeight};}"""
    want = {"name": "Methods", "says": "Presentation, 4 slides",
            "slides": 4, "buttons": ["Pin below", "Open"], "inside": True}
    tile = "#deck-folder .fdp-icon[data-deck='Climate - Methods']"
    c = center(pg, tile)
    pg.mouse.move(c[0], c[1], steps=4)
    pg.wait_for_function(f"!!({card})()", timeout=3000)
    assert pg.evaluate(card) == want
    pg.mouse.move(5, 5, steps=3)
    time.sleep(0.5)
    assert pg.evaluate(card) is None
    # ...and in the list. A press picks the file and puts nothing on the
    # page
    click(pg, "#deck-folder .fdp-viewb[data-view='list']")
    row = "#deck-folder .fdp-row[data-deck='Climate - Methods'] "
    click(pg, row + ".ct-go")
    time.sleep(0.6)
    assert not pg.evaluate("!!document.getElementById('fdp-pv')")
    pg.mouse.move(5, 5, steps=3)
    c = center(pg, row + ".ct-c-kind")
    pg.mouse.move(c[0], c[1], steps=4)
    pg.wait_for_function(f"!!({card})()", timeout=3000)
    assert pg.evaluate(card) == want
    # Pin below holds it under the files, for each file picked, and no card
    # comes up while it is there
    click(pg, ".pv-card .pv-pin")
    pg.wait_for_function("document.querySelectorAll('#fdp-pv .fdp-tile')"
                         ".length===4", timeout=5000)
    assert pg.evaluate(card) is None
    assert pg.evaluate("document.getElementById('fdp-pv-btn')"
                       ".getAttribute('aria-pressed')") == "true"
    click(pg, "#deck-folder .fdp-row[data-deck='Climate - Results'] .ct-go")
    pg.wait_for_function("document.querySelectorAll('#fdp-pv .fdp-tile')"
                         ".length===2", timeout=5000)
    time.sleep(0.4)
    assert pg.evaluate(card) is None
    # Unpin takes it away
    click(pg, "#fdp-pv .fdp-pv-unpin")
    assert not pg.evaluate("!!document.getElementById('fdp-pv')")
    click(pg, "#fdp-pv-btn")
    click(pg, "#deck-folder .fdp-viewb[data-view='icons']")
    # a double-click opens the file
    c = center(pg, "#deck-folder .fdp-icon[data-deck='Climate - Results']")
    pg.mouse.dblclick(c[0], c[1])
    pg.wait_for_function("!document.getElementById('deck-folder')",
                         timeout=5000)
    assert _state(pg)["name"] == "Climate - Results"
    # back to the list for the rest of these tests
    pg.evaluate("localStorage.setItem('junoview:fdp-view','list')")


def test_file_control_settings_images_and_open_status(page):
    pg = page
    click(pg, '#top-tabstrip .tg-project')
    assert pg.evaluate("""() => {
      const files=document.querySelector('.fdp-files');
      return files.lastElementChild.classList.contains('fdp-images')
        && !files.textContent.includes('made for you');
    }""")
    # the settings are a tab of its ribbon, which stays as files are picked
    click(pg, '#rbn-tab-fcset')
    pressed = """()=>Object.fromEntries([...document.querySelectorAll(
      '.rbn-fcset button[id]')].filter(b=>b.offsetParent).map(
      b=>[b.id.slice(7),b.getAttribute('aria-pressed')==='true']))"""
    was = pg.evaluate(pressed)
    assert was == {"top": True, "bottom": True, "look": True,
                   "autohide": False, "thumbs": was["thumbs"],
                   "lines": False, "apart": False, "always": True,
                   "never": False, "big": False}
    # one collapse rule at a time; the size limits are there for theirs
    assert not pg.evaluate("!!document.getElementById('fc-set-lims')"
                           ".offsetParent")
    click(pg, '#fc-set-big')
    time.sleep(0.3)
    now = pg.evaluate(pressed)
    assert [now[k] for k in ("always", "never", "big")] == \
        [False, False, True]
    pg.fill('#fc-set-slides', '7')
    pg.keyboard.press("Tab")
    assert json.loads(pg.evaluate("localStorage.getItem("
                                  "'junoview:parts-fold')")) == {
        "rule": "big", "slides": 7, "mb": 5}
    click(pg, '#fc-set-always')
    # Auto-hide is there only while there are bottom tabs to hide
    click(pg, '#fc-set-bottom')
    time.sleep(0.3)
    assert "autohide" not in pg.evaluate(pressed)
    click(pg, '#fc-set-bottom')
    time.sleep(0.3)
    assert pg.evaluate(pressed) == was
    click(pg, '.fdp-images .ct-go')
    pg.wait_for_function("document.querySelectorAll('#fdp-pv img').length>0")
    assert pg.evaluate("document.getElementById('rbn-tab-fcset')"
                       ".getAttribute('aria-selected')") == "true"
    row='.fdp-row[data-deck="Climate - Intro"]'
    assert pg.evaluate(
        f"document.querySelector('{row} .fdp-open-label').textContent") == 'Open'
    dblclick(pg, '.fdp-row[data-deck="Climate - Methods"] .ct-go')
    click(pg, '#top-tabstrip .tg-project')
    assert pg.evaluate("!!document.querySelector("
                       "'.fdp-row[data-deck=\"Climate - Methods\"] .fdp-open-label')")
    click(pg, row+' .fdp-open-close')
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    assert not pg.evaluate("SemApp.projTabs('Climate').includes('d:Climate - Intro')")
    assert not pg.evaluate(f"!!document.querySelector('{row} .fdp-open-label')")
    click(pg, '.fdp-row[data-deck="Climate - Methods"] .fdp-open-close')
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    assert not pg.evaluate("SemApp.projTabs('Climate').includes('d:Climate - Methods')")
    dblclick(pg, '.fdp-images .ct-go')
    assert pg.evaluate("SemApp.projPage()==='g:images'")
    click(pg, '#top-tabstrip .tg-project')
    assert pg.evaluate("!!document.querySelector('.fdp-images .fdp-open-label')")
    click(pg, '.fdp-images .fdp-open-close')
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    assert not pg.evaluate("SemApp.projTabs('Climate').includes('g:images')")
    pg.evaluate("document.querySelector('.pjt-file[data-path=\"images/map.png\"]')"
                ".dispatchEvent(new MouseEvent('dblclick',{bubbles:true}))")
    pg.wait_for_function("SemApp.projPage().startsWith('f:')")
    click(pg, '#top-tabstrip .tg-project')
    asset='.fdp-tree-file[data-path="images/map.png"]'
    assert pg.evaluate(f"!!document.querySelector('{asset} .fdp-open-label')")
    click(pg, asset+' .fdp-open-close')
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    assert not pg.evaluate(f"document.querySelector('{asset} .fdp-open-label')")


def test_project_remains_reachable_when_all_files_are_closed(page):
    pg = page
    _close_current(pg)
    assert pg.evaluate("SemApp.projPage()") == 'empty'
    # no file open, so no slides down the side and no paragraph of
    # instructions
    assert pg.evaluate("getComputedStyle(document.querySelector("
                       "'.dc-film')).visibility") == "hidden"
    assert not pg.evaluate("!!document.querySelector('#deck-pfile .pfp-hint')")
    assert pg.evaluate("""() => {
      const h=document.querySelector('#top-tabstrip .tg-project');
      return h && h.offsetWidth && h.textContent.includes('Climate');
    }""")
    # File control is up already, and stands: Escape, a press outside it and
    # its own button leave it there, with nothing behind
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    pg.evaluate("document.getElementById('sht-contents')"
                "&&document.getElementById('sht-contents').click()")
    time.sleep(0.3)
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    click(pg, '#top-tabstrip .tg-project')
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    # ...and a file opens from File control again ("you can't open things
    # from the file control anymore"): its tab, the editor, its slides
    dblclick(pg, '.fdp-row[data-deck="Climate - Methods"] .ct-go')
    pg.wait_for_function("SemApp.projPage()===''", timeout=5000)
    assert _state(pg)["name"] == "Climate - Methods"
    assert pg.evaluate("SemApp.projTabs('Climate')"
                       ".includes('d:Climate - Methods')")
    assert pg.evaluate("!document.getElementById('deck-pfile')")
    assert pg.evaluate("getComputedStyle(document.querySelector("
                       "'.dc-film')).visibility") == "visible"


def test_a_new_file_made_on_file_control_is_on_screen(page):
    """File > New makes a file of its own, outside the project. With nothing
    of the project open, its File control goes, and the new file shows."""
    pg = page
    _close_current(pg)
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    pg.keyboard.press("Enter")
    time.sleep(1.0)
    assert pg.evaluate("SemApp.projOn()") == ""
    assert not pg.evaluate("!!document.getElementById('deck-folder')")
    assert pg.evaluate("getComputedStyle(document.querySelector("
                       "'.dc-film')).visibility") == "visible"
    # the project's tab is there still, and goes back to its File control
    click(pg, '#top-tabstrip > *', text='Climate')
    pg.wait_for_function("!!document.getElementById('deck-folder')",
                         timeout=5000)


def test_open_menu_lists_projects_with_project_actions(page):
    pg = page
    pg.evaluate("SemApp.openPop()")
    click(pg, '#op-tab-project')
    assert pg.evaluate("!document.getElementById('op-p-pres').hidden")
    assert pg.evaluate("!document.querySelector('[data-for=welcome-newfolder]').hidden")
    assert 'Climate' in pg.evaluate("document.getElementById('op-pres').textContent")


def test_existing_project_can_be_saved_as_a_folder(page):
    pg = page
    pg.evaluate("window.showDirectoryPicker=()=>navigator.storage.getDirectory()")
    click(pg, '#top-tabstrip .tg-project')
    assert 'Kept in this browser' in _saved(pg)
    click(pg, '#fc-save-folder')
    assert 'choose where to create it' in pg.inner_text('#ask-dlg')
    pg.fill('#ask-in', 'post-doc-collection')
    click(pg, '#ask-ok')
    pg.wait_for_function("""async () => {
      try {
        const root=await navigator.storage.getDirectory();
        const dir=await root.getDirectoryHandle('post-doc-collection.junoview');
        await dir.getFileHandle('group.junoview.html');
        await dir.getFileHandle('Intro.junoview.html');
        const chapter=await dir.getDirectoryHandle('chapters');
        await chapter.getFileHandle('Methods.junoview.html');
        const images=await dir.getDirectoryHandle('images');
        await images.getFileHandle('map.png');
        return true;
      } catch(e) {return false;}
    }""", timeout=15000)
    assert 'Saved in post-doc-collection.junoview' in _saved(pg)
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("SemApp.deckOpenFolderDir", timeout=30000)
    pg.evaluate("""async () => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle('post-doc-collection.junoview');
      SemApp.deckOpenFolderDir(dir);
    }""")
    pg.wait_for_function("SemApp.projOn && SemApp.projOn()==='Climate'",
                         timeout=15000)
    assert pg.evaluate("SemApp.deckState().name") == 'Climate - Intro'


def test_save_into_an_existing_folder_and_protect_other_projects(page):
    pg = page
    pg.evaluate("""async () => {
      const root=await navigator.storage.getDirectory();
      window.destination=await root.getDirectoryHandle('chosen',{create:true});
      window.showDirectoryPicker=()=>Promise.resolve(window.destination);
    }""")
    click(pg, '#top-tabstrip .tg-project')
    click(pg, '#fc-save-folder')
    click(pg, '#ask-alt')
    pg.wait_for_function("""async () => {
      try {await window.destination.getFileHandle('group.junoview.html');return true;}
      catch(e){return false;}
    }""", timeout=15000)
    assert 'Saved in chosen' in _saved(pg)
    pg.evaluate("""async () => {
      const root=await navigator.storage.getDirectory();
      window.other=await root.getDirectoryHandle('other-project',{create:true});
      const f=await window.other.getFileHandle('group.junoview.html',{create:true});
      const w=await f.createWritable();
      await w.write('do not overwrite');await w.close();
      window.showDirectoryPicker=()=>Promise.resolve(window.other);
    }""")
    click(pg, '#fc-save-folder')
    click(pg, '#ask-alt')
    pg.wait_for_function("document.body.textContent.includes("
                         "'already contains a project')")
    assert pg.evaluate("""async () => (await (await
      window.other.getFileHandle('group.junoview.html')).getFile()).text()""") \
        == 'do not overwrite'


def test_named_project_folder_does_not_overwrite_an_existing_folder(page):
    pg = page
    pg.evaluate("""async () => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle('taken.junoview',{create:true});
      const f=await dir.getFileHandle('keep.txt',{create:true});
      const w=await f.createWritable();await w.write('keep');await w.close();
      window.showDirectoryPicker=()=>Promise.resolve(root);
    }""")
    click(pg, '#top-tabstrip .tg-project')
    click(pg, '#fc-save-folder')
    pg.fill('#ask-in', 'taken')
    click(pg, '#ask-ok')
    pg.wait_for_function("document.body.textContent.includes('already exists')")
    assert pg.evaluate("""async () => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle('taken.junoview');
      return (await (await dir.getFileHandle('keep.txt')).getFile()).text();
    }""") == 'keep'


def test_new_project_saves_files_in_the_selected_folder(page):
    pg = page
    project = 'Project ' + uuid.uuid4().hex[:8]
    pg.evaluate("window.showDirectoryPicker=()=>navigator.storage.getDirectory()")
    pg.evaluate("SemApp.deckFolderNew()")
    pg.fill('#ask-in', project)
    click(pg, '#ask-ok')
    pg.wait_for_function("!!document.querySelector('#deck-folder .fdp-name')",
                         timeout=15000)
    assert pg.evaluate("document.querySelector('.fdp-name').textContent") == project
    assert pg.evaluate("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      return !!(await dir.getFileHandle('group.junoview.html'));
    }""", project)
    click(pg, '#fc-new-pres')
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden", timeout=10000)
    pg.keyboard.press('Enter')      # Create; File control shows it, not opened
    pg.wait_for_timeout(1500)
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    click(pg, '#fc-new-folder')
    pg.fill('#ask-in', 'chapter')
    click(pg, '#ask-ok')
    pg.wait_for_function("""() => [...document.querySelectorAll('.fdp-files .pjt-dir')]
      .some(e=>e.textContent.includes('chapter'))""", timeout=5000)
    start = center(pg, '.fdp-files .fdp-row .ct-go')
    target = center(pg, '.fdp-files .pjt-dir', 0, 'chapter')
    pg.mouse.move(1000, 400)
    pg.mouse.move(1010, 405)
    time.sleep(0.6)
    pg.mouse.move(start[0], start[1])
    pg.mouse.down()
    pg.mouse.move(target[0], target[1], steps=12)
    pg.mouse.up()
    pg.wait_for_function("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      try {const sub=await dir.getDirectoryHandle('chapter');
        await sub.getFileHandle('Presentation.junoview.html');return true;
      } catch(e){return false;}
    }""", project, timeout=15000)
    # (the new file is written before the old one goes)
    pg.wait_for_function("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      try{await dir.getFileHandle('Presentation.junoview.html');return false;}
      catch(e){return e.name==='NotFoundError';}
    }""", project, timeout=15000)
    pg.wait_for_function("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      const file=await (await dir.getFileHandle('group.junoview.html')).getFile();
      return (await file.text()).includes('chapter/Presentation.junoview.html');
    }""", project, timeout=15000)
    pg.evaluate("""() => {SemApp.projUpload('chapter',[
      new File(['alpha'],'notes.txt',{type:'text/plain'})]);}""")
    pg.wait_for_function("""() => [...document.querySelectorAll('.fdp-files .pjt-file')]
      .some(e=>e.textContent.includes('notes.txt'))""", timeout=10000)
    pg.wait_for_function("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      try {const sub=await dir.getDirectoryHandle('chapter');
        await sub.getFileHandle('notes.txt');return true;
      } catch(e){return false;}
    }""", project, timeout=15000)
    start = center(pg, '.fdp-files .pjt-file', 0, 'notes.txt')
    # every file is in a folder: just under the list is the project's own
    # level
    target = pg.evaluate("""() => {const r=document.querySelector(
      '.fdp-files').getBoundingClientRect();
      return [r.left+r.width/2,r.bottom+20];}""")
    pg.mouse.move(start[0], start[1])
    pg.mouse.down()
    pg.mouse.move(target[0], target[1], steps=12)
    pg.mouse.up()
    pg.wait_for_function("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      try {await dir.getFileHandle('notes.txt');
        const sub=await dir.getDirectoryHandle('chapter');
        try{await sub.getFileHandle('notes.txt');return false;}
        catch(e){return e.name==='NotFoundError';}
      } catch(e){return false;}
    }""", project, timeout=15000)
    pg.evaluate("""() => {const f=SemApp.projFiles().find(x=>x.path==='notes.txt');
      SemApp.projTabShow('f:'+f.id);}""")
    # an uploaded text file is kept in step with the file it came from
    # until it is changed here, which unties it
    assert not pg.evaluate("document.getElementById('pfp-src').readOnly")
    assert pg.evaluate("!!document.getElementById('pfp-from')")
    pg.fill('#pfp-src', 'updated notes')
    pg.wait_for_function("""() => {
      const f=SemApp.projFiles().find(x=>x.path==='notes.txt');
      return f&&!f.from&&!document.getElementById('pfp-from');
    }""", timeout=5000)
    pg.wait_for_function("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      const f=await (await dir.getFileHandle('notes.txt')).getFile();
      return (await f.text())==='updated notes';
    }""", project, timeout=15000)
    pg.evaluate("document.getElementById('pjt-settings').click()")
    pg.wait_for_function("!!document.getElementById('deck-folder')", timeout=5000)
    click(pg, '#fc-new-folder')
    pg.fill('#ask-in', 'empty')
    click(pg, '#ask-ok')
    pg.wait_for_function("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      try{await dir.getDirectoryHandle('empty');return true;}catch(e){return false;}
    }""", project, timeout=15000)
    click(pg, '.fdp-files .pjt-dir', 0, 'empty', button='right')
    click(pg, '#pjt-menu .vw-opt', 0, 'Delete the folder')
    pg.wait_for_function("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      try{await dir.getDirectoryHandle('empty');return false;}
      catch(e){return e.name==='NotFoundError';}
    }""", project, timeout=15000)
    click(pg, '#fc-new-folder')
    pg.fill('#ask-in', 'untracked')
    click(pg, '#ask-ok')
    pg.wait_for_function("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      try{await dir.getDirectoryHandle('untracked');return true;}catch(e){return false;}
    }""", project, timeout=15000)
    pg.evaluate("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      const sub=await dir.getDirectoryHandle('untracked');
      const f=await sub.getFileHandle('keep.txt',{create:true});
      const w=await f.createWritable();await w.write('keep');await w.close();
    }""", project)
    click(pg, '.fdp-files .pjt-dir', 0, 'untracked', button='right')
    click(pg, '#pjt-menu .vw-opt', 0, 'Delete the folder')
    pg.wait_for_timeout(1500)
    assert pg.evaluate("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      const sub=await dir.getDirectoryHandle('untracked');
      const f=await (await sub.getFileHandle('keep.txt')).getFile();
      return (await f.text())==='keep';
    }""", project)
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("SemApp.deckOpenFolderDir", timeout=30000)
    pg.evaluate("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      SemApp.deckOpenFolderDir(dir);
    }""", project)
    pg.wait_for_function("name => SemApp.projOn && SemApp.projOn()===name",
                         project, timeout=15000)
    assert pg.evaluate("SemApp.deckState().name").endswith(' - Presentation')


def test_new_project_does_not_overwrite_an_existing_folder(page):
    pg = page
    project = 'Existing ' + uuid.uuid4().hex[:8]
    pg.evaluate("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview',{create:true});
      const file=await dir.getFileHandle('group.junoview.html',{create:true});
      const out=await file.createWritable();
      await out.write('keep me');await out.close();
      window.showDirectoryPicker=()=>navigator.storage.getDirectory();
    }""", project)
    pg.evaluate('SemApp.deckFolderNew()')
    pg.fill('#ask-in', project)
    click(pg, '#ask-ok')
    pg.wait_for_function("document.getElementById('deck-toast').textContent"
                         ".includes('already exists')", timeout=5000)
    assert pg.evaluate("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      const f=await (await dir.getFileHandle('group.junoview.html')).getFile();
      return await f.text();
    }""", project) == 'keep me'
    assert not pg.evaluate("name => SemApp.deckFolders().some(x=>x.name===name)",
                           project)


def test_cancelling_project_location_creates_nothing(page):
    pg = page
    project = 'Cancelled ' + uuid.uuid4().hex[:8]
    pg.evaluate("""() => {window.showDirectoryPicker=()=>Promise.reject(
      new DOMException('', 'AbortError'));}""")
    pg.evaluate('SemApp.deckFolderNew()')
    pg.fill('#ask-in', project)
    click(pg, '#ask-ok')
    pg.wait_for_timeout(400)
    assert not pg.evaluate("name => SemApp.deckFolders().some(x=>x.name===name)",
                           project)


def test_existing_flat_project_moves_members_into_their_folders(page):
    pg = page
    project = 'Legacy ' + uuid.uuid4().hex[:8]
    name = project + ' - Talk'
    record = {'name': project, 'kind': 'binder', 'slides': [],
              'members': [{'deck': name, 'own': 1, 'loc': 'chapter',
                           'file': 'Talk.junoview.html'}],
              'dirs': ['chapter'], 'at': name, 'play': 'one'}
    pg.evaluate("""async data => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(data.project+'.junoview',{create:true});
      async function put(name, value){
        const file=await dir.getFileHandle(name,{create:true});
        const out=await file.createWritable();await out.write(value);await out.close();
      }
      const html=o=>'<script type="application/json" id="junoview-data">'
        +JSON.stringify({junoview:1,presentations:[o]})+'</'+'script>';
      await put('group.junoview.html',html(data.record));
      await put('Talk.junoview.html',html(data.deck));
      await put('keep.txt','untouched');
      SemApp.deckOpenFolderDir(dir);
    }""", {'project': project, 'record': record, 'deck': deck(name, 2)})
    pg.wait_for_function("name => SemApp.projOn && SemApp.projOn()===name",
                         project, timeout=15000)
    click(pg, '#sht-contents')
    click(pg, '#fc-new-folder')
    pg.fill('#ask-in', 'another')
    click(pg, '#ask-ok')
    pg.wait_for_function("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      try {const sub=await dir.getDirectoryHandle('chapter');
        await sub.getFileHandle('Talk.junoview.html');return true;
      } catch(e){return false;}
    }""", project, timeout=15000)
    assert pg.evaluate("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      const keep=await (await dir.getFileHandle('keep.txt')).getFile();
      try {await dir.getFileHandle('Talk.junoview.html');return false;}
      catch(e){return e.name==='NotFoundError' && await keep.text()==='untouched';}
    }""", project)


def test_project_move_does_not_overwrite_an_untracked_file(page):
    pg = page
    project = 'Conflict ' + uuid.uuid4().hex[:8]
    name = project + ' - Talk'
    record = {'name': project, 'kind': 'binder', 'slides': [],
              'members': [{'deck': name, 'own': 1, 'loc': 'chapter',
                           'file': 'Talk.junoview.html'}],
              'dirs': ['chapter'], 'at': name, 'play': 'one'}
    pg.evaluate("""async data => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(data.project+'.junoview',{create:true});
      const sub=await dir.getDirectoryHandle('chapter',{create:true});
      async function put(parent,name,value){
        const f=await parent.getFileHandle(name,{create:true});
        const w=await f.createWritable();await w.write(value);await w.close();
      }
      const html=o=>'<script type="application/json" id="junoview-data">'
        +JSON.stringify({junoview:1,presentations:[o]})+'</'+'script>';
      await put(dir,'group.junoview.html',html(data.record));
      await put(dir,'Talk.junoview.html',html(data.deck));
      await put(sub,'Talk.junoview.html','untracked file');
      SemApp.deckOpenFolderDir(dir);
    }""", {'project': project, 'record': record, 'deck': deck(name, 2)})
    pg.wait_for_function("name => SemApp.projOn && SemApp.projOn()===name",
                         project, timeout=15000)
    click(pg, '#sht-contents')
    click(pg, '#fc-new-folder')
    pg.fill('#ask-in', 'another')
    click(pg, '#ask-ok')
    pg.wait_for_function("document.getElementById('deck-toast').textContent"
                         ".includes('already exists')", timeout=15000)
    assert pg.evaluate("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      const original=await (await dir.getFileHandle('Talk.junoview.html')).getFile();
      const sub=await dir.getDirectoryHandle('chapter');
      const other=await (await sub.getFileHandle('Talk.junoview.html')).getFile();
      return (await original.text()).includes('junoview-data')
        && (await other.text())==='untracked file';
    }""", project)


def test_splitting_a_standalone_presentation_chooses_a_project_folder(page):
    pg = page
    project = 'Together ' + uuid.uuid4().hex[:8]
    pg.evaluate("SemApp.deckChoose('Loose talk')")
    pg.wait_for_function("SemApp.deckState().name==='Loose talk'", timeout=10000)
    pg.evaluate("window.showDirectoryPicker=()=>navigator.storage.getDirectory()")
    # its second slide a file of its own: named, then the project the two
    # go into, and where that is kept
    files_panel(pg, False)
    click(pg, '#film-list .film-row', 1, button='right')
    menu_row(pg, 'Make a new presentation from here', menu='#film-menu')
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden", timeout=5000)
    pg.fill('#ask-in', 'Presentation')
    pg.keyboard.press('Enter')
    pg.wait_for_function("document.getElementById('ask-t').textContent"
                         "==='New project'", timeout=5000)
    pg.fill('#ask-in', project)
    click(pg, '#ask-ok')
    pg.wait_for_function("name => SemApp.projOn && SemApp.projOn()===name",
                         project, timeout=15000)
    pg.wait_for_function("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      try {await dir.getFileHandle('Loose talk.junoview.html');
        await dir.getFileHandle('Presentation.junoview.html');return true;
      } catch(e){return false;}
    }""", project, timeout=15000)
    assert pg.evaluate("SemApp.deckNames().some(x=>x.name==='Loose talk')")


def test_renamed_project_keeps_its_files_and_reopens(page):
    pg = page
    project = 'Rename ' + uuid.uuid4().hex[:8]
    renamed = project + ' revised'
    pg.evaluate("window.showDirectoryPicker=()=>navigator.storage.getDirectory()")
    pg.evaluate('SemApp.deckFolderNew()')
    pg.fill('#ask-in', project)
    click(pg, '#ask-ok')
    pg.wait_for_function("!!document.querySelector('#deck-folder .fdp-name')",
                         timeout=15000)
    click(pg, '#fc-new-pres')
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden", timeout=5000)
    pg.keyboard.press('Enter')
    pg.wait_for_function("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      try{await dir.getFileHandle('Presentation.junoview.html');return true;}
      catch(e){return false;}
    }""", project, timeout=15000)
    click(pg, '#sht-contents')
    pg.evaluate("document.querySelector('.fdp-name').dispatchEvent("
                "new MouseEvent('dblclick',{bubbles:true}))")
    pg.fill('#ask-in', renamed)
    click(pg, '#ask-ok')
    pg.wait_for_function("""async info => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(info.old+'.junoview');
      const f=await (await dir.getFileHandle('group.junoview.html')).getFile();
      return (await f.text()).includes(info.newname);
    }""", {'old': project, 'newname': renamed}, timeout=15000)
    assert pg.evaluate("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      const f=await (await dir.getFileHandle('Presentation.junoview.html')).getFile();
      return (await f.text()).includes('junoview-data');
    }""", project)
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate('SemApp.deckLoad()')
    pg.wait_for_function('SemApp.deckOpenFolderDir', timeout=30000)
    pg.evaluate("""async name => {
      const root=await navigator.storage.getDirectory();
      SemApp.deckOpenFolderDir(await root.getDirectoryHandle(name+'.junoview'));
    }""", project)
    pg.wait_for_function("name => SemApp.projOn && SemApp.projOn()===name",
                         renamed, timeout=15000)
    assert pg.evaluate('SemApp.deckState().name') == renamed+' - Presentation'


def test_a_new_file_whose_own_file_is_already_there_saves(page):
    """A new file in a project folder must not fail with "Could not save the
    project: “Story board.junoview.html” already exists in the project
    folder" when the file there held that very presentation (written
    before the group file named it). It is the file's own, and is written
    over. An unrelated file is still never touched (above)."""
    pg = page
    project = 'Own ' + uuid.uuid4().hex[:8]
    first = project + ' - Talk'
    record = {'name': project, 'kind': 'binder', 'slides': [],
              'members': [{'deck': first, 'own': 1,
                           'file': 'Talk.junoview.html'}],
              'at': first, 'play': 'one'}
    pg.evaluate("""async data => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(data.project+'.junoview',{create:true});
      async function put(name,value){
        const f=await dir.getFileHandle(name,{create:true});
        const w=await f.createWritable();await w.write(value);await w.close();
      }
      const html=o=>'<script type="application/json" id="junoview-data">'
        +JSON.stringify({junoview:1,presentations:[o]})+'</'+'script>';
      await put('group.junoview.html',html(data.record));
      await put('Talk.junoview.html',html(data.deck));
      await put('Story board.junoview.html',html(data.own));
      SemApp.deckOpenFolderDir(dir);
    }""", {'project': project, 'record': record, 'deck': deck(first, 2),
           'own': deck(project + ' - Story board', 1)})
    pg.wait_for_function("name => SemApp.projOn && SemApp.projOn()===name",
                         project, timeout=15000)
    click(pg, '#sht-contents')
    click(pg, '#fc-new-star')
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    pg.fill('#ask-in', 'Story board')
    click(pg, '#ask-ok')
    pg.wait_for_function("""async name => {
      const root=await navigator.storage.getDirectory();
      const dir=await root.getDirectoryHandle(name+'.junoview');
      const g=await (await dir.getFileHandle('group.junoview.html')).getFile();
      return (await g.text()).includes('Story board.junoview.html');
    }""", project, timeout=15000)
    assert "already exists" not in pg.evaluate(
        "document.getElementById('deck-toast').textContent")


def test_all_images_views_duplicate_and_tab_colours(page):
    """All images does not keep the last presentation's slides down the
    side. It has a picture size and a pictures-only view whose click shows a
    picture's details. File control's rows have a Duplicate (here, or a copy
    elsewhere). A tab's colour stays when File control opens, and tabs'
    colours do not shift."""
    pg = page
    open_tab = pg.evaluate("""() => {const t=document.querySelector(
      '#sht-tabs .sht-tab.on');return t&&t.style.getPropertyValue('--sht-c');}""")
    assert open_tab
    click(pg, '#top-tabstrip .tg-project')
    # the tab shown last keeps its colour under File control
    assert pg.evaluate("""() => getComputedStyle(document.querySelector(
      '#sht-tabs .sht-tab.on')).boxShadow""") != "none"
    # Duplicate, on the ribbon while a file is ticked
    assert not pg.evaluate("!!document.getElementById('fc-sel-dup')"
                           ".offsetParent")
    click(pg, '.fdp-row[data-deck="Climate - Methods"] input[type=checkbox]')
    assert pg.evaluate("document.getElementById('fc-sel-dup').textContent"
                       ".trim()") == "Duplicate"
    ribbon_click(pg, "#fc-sel-dup")
    time.sleep(0.6)
    assert pg.evaluate("!!document.querySelector("
                       "'.fdp-row[data-deck=\"Climate - Methods copy\"]')")
    # done, nothing is ticked and the group has gone
    assert pg.evaluate("document.getElementById('fc-sel').hidden")
    # ...and Duplicate here, in the file's own Options
    click(pg, '.fdp-row[data-deck="Climate - Results"] .fdp-more')
    assert pg.evaluate("[...document.querySelectorAll('.sh-menu .vw-opt')]"
                       ".some(b=>/Duplicate here/.test(b.textContent))")
    pg.keyboard.press("Escape")
    # All images: no slides down the side, and its two views
    dblclick(pg, '.fdp-images .ct-go')
    pg.wait_for_function("SemApp.projPage()==='g:images'", timeout=5000)
    assert pg.evaluate("!document.querySelector('.dc-film').offsetParent")
    pg.evaluate("[...document.querySelectorAll('.pfp-imgview .prt-b')]"
                ".find(b=>b.textContent.trim()==='Large').click()")
    time.sleep(0.3)
    assert pg.evaluate("document.getElementById('pfp-col')"
                       ".getAttribute('data-isz')") == "l"
    assert pg.evaluate("document.querySelector('.pfp-thumb')"
                       ".getBoundingClientRect().width") > 400
    pg.evaluate("[...document.querySelectorAll('.pfp-imgview .prt-b')]"
                ".find(b=>b.textContent.trim()==='Pictures').click()")
    time.sleep(0.3)
    assert pg.evaluate("document.querySelectorAll('.pfp-grid .pfp-tile')"
                       ".length") >= 1
    pg.evaluate("document.querySelector('.pfp-grid .pfp-tile').click()")
    time.sleep(0.4)
    info = pg.evaluate("document.querySelector('#pfp-pop .pfp-pop-info')"
                       ".textContent")
    assert "Size" in info and "Used in" in info
    pg.keyboard.press("Escape")
    time.sleep(0.2)
    assert not pg.evaluate("!!document.getElementById('pfp-pop')")


def test_each_tab_keeps_its_slide_zoom_and_place(page):
    """Changing between tabs within a project keeps each one's zoom, slide
    and position."""
    pg = page
    click(pg, '#top-tabstrip .tg-project')
    dblclick(pg, '.fdp-row[data-deck="Climate - Methods"] .ct-go')
    pg.wait_for_function("SemApp.deckState().name==='Climate - Methods'",
                         timeout=5000)
    pg.evaluate("SemApp.deckGo(2)")
    time.sleep(0.4)
    for _ in range(3):
        pg.evaluate("document.getElementById('zoom-in').click()")
        time.sleep(0.25)
    time.sleep(0.6)
    pg.evaluate("(()=>{const st=document.getElementById('deck-stage');"
                "st.scrollTop=120;st.scrollLeft=60;})()")
    time.sleep(0.2)
    before = pg.evaluate("""() => {const s=document.getElementById('deck-stage');
      return [SemApp.deckState().cur,document.getElementById('zoom-val')
        .textContent.trim(),s.scrollTop,s.scrollLeft];}""")
    assert before[2] > 0, before
    # to another file's tab, and back
    click(pg, '#top-tabstrip .tg-project')
    dblclick(pg, '.fdp-row[data-deck="Climate - Intro"] .ct-go')
    pg.wait_for_function("SemApp.deckState().name==='Climate - Intro'",
                         timeout=5000)
    time.sleep(0.4)
    click(pg, '#top-tabstrip .tg-project')
    dblclick(pg, '.fdp-row[data-deck="Climate - Methods"] .ct-go')
    pg.wait_for_function("SemApp.deckState().name==='Climate - Methods'",
                         timeout=5000)
    time.sleep(0.8)
    after = pg.evaluate("""() => {const s=document.getElementById('deck-stage');
      return [SemApp.deckState().cur,document.getElementById('zoom-val')
        .textContent.trim(),s.scrollTop,s.scrollLeft];}""")
    assert after == before, (before, after)


def test_back_and_forward_go_through_a_projects_files(page):
    """Back goes from file to file as far as File control, and Forward goes
    through the same files again, each at its own address."""
    pg = page
    names = ["Climate - Intro", "Climate - Methods", "Climate - Results"]
    for name in names[1:]:
        click(pg, "#top-tabstrip .tg-project")
        dblclick(pg, f'.fdp-row[data-deck="{name}"] .ct-go')
        pg.wait_for_function(
            f"SemApp.deckState().name==='{name}'"
            "&&!document.getElementById('deck-folder')", timeout=5000)
        time.sleep(0.4)
    entries = pg.evaluate("history.length")
    seen = []
    for way in ["back"] * 3 + ["forward"] * 3:
        pg.evaluate(f"history.{way}()")
        time.sleep(0.9)
        seen.append(pg.evaluate("""()=>document.getElementById('deck-folder')
          ?'File control '+decodeURIComponent(location.hash)
          :decodeURIComponent(location.hash).replace('#/pres/'
             +SemApp.deckState().name,'at')+' '+SemApp.deckState().name"""))
    assert seen == [f"at/s1 {n}" for n in reversed(names[:2])] \
        + ["File control #/pres/Climate/files"] \
        + [f"at/s1 {n}" for n in names], seen
    assert pg.evaluate("history.length") == entries


def test_tab_does_not_reach_the_slide_under_file_control(page):
    """A slide has things to press on it (a code box's Run, a link), and a
    page over it takes them out of the keyboard's reach until it goes."""
    pg = page
    out = "document.getElementById('deck-stage').inert"
    assert pg.evaluate(out) is False
    click(pg, "#top-tabstrip .tg-project")
    assert pg.evaluate("!!document.getElementById('deck-folder')")
    assert pg.evaluate(out) is True
    # the references' own page, and then a presentation
    dblclick(pg, '#deck-folder .fdp-files [data-key="f:fbib1"]')
    pg.wait_for_function("SemApp.projPage()==='f:fbib1'", timeout=5000)
    assert pg.evaluate(out) is True
    click(pg, "#top-tabstrip .tg-project")
    dblclick(pg, '.fdp-row[data-deck="Climate - Methods"] .ct-go')
    pg.wait_for_function("SemApp.projPage()===''"
                         "&&!document.getElementById('deck-folder')",
                         timeout=5000)
    assert pg.evaluate(out) is False
    # left with File control up, for a file of no project
    click(pg, "#top-tabstrip .tg-project")
    pg.evaluate("SemApp.goHome(true)")
    time.sleep(0.6)
    pg.evaluate("SemApp.deckChoose('Loose talk')")
    pg.wait_for_function("SemApp.deckState().name==='Loose talk'",
                         timeout=5000)
    time.sleep(0.5)
    assert pg.evaluate(out) is False
