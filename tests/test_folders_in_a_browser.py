"""Folders, used as a person would, in a real Chromium.

A folder of three files opened from a library file lands on its front
page, in the slide's place: the folder's name and what it holds, Present
all, the files in order, each opening to show its slides. Slides picked
there (click, Shift) move into another file with real clicks and come
back by a real drag. A custom show made of runs from two files plays
those slides and no others, in that order, from Present. Present all
plays every file through. A file's row dragged by its handle changes the
order. Home has a Folders list, and a file in it carries a badge that
opens the folder. A presentation with headings splits into a folder of
files (Into files), and a folder joins into one file with a heading for
each. A document with a group opens as a folder.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import tempfile
import time

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    answer_name,
    answer_new_project,
    center,
    click,
    dblclick,
    deck,
    drag,
    import_library,
    in_a_project,
    launch,
    library_file,
    open_link_picker,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _sid(d: dict) -> dict:
    for i, s in enumerate(d["slides"]):
        s["sid"] = d["name"].split()[-1][:2].lower() + str(i)
    return d


A = _sid(deck("Climate - Intro", 4))
B = _sid(deck("Climate - Methods", 5))
C = _sid(deck("Climate - Results", 3))
FOLDER = {"name": "Climate", "kind": "binder", "slides": [],
          "members": [{"deck": "Climate - Intro", "own": 1},
                      {"deck": "Climate - Methods", "own": 1},
                      {"deck": "Climate - Results", "own": 1}],
          "at": "Climate - Intro", "play": "one",
          "shows": [{"id": "f1", "name": "Short talk",
                     "runs": [{"deck": "Climate - Methods", "a": "me1",
                               "b": "me2"},
                              {"deck": "Climate - Intro", "a": "in0",
                               "b": "in0"}]}]}


# presenting: the editor is up and neither editing nor making slides
PRESENTING = ("(()=>{const d=document.getElementById('deck');"
              "return d&&!d.hidden&&!d.classList.contains('editing')"
              "&&!d.classList.contains('creating');})()")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview",
                       extra=[A, B, C, FOLDER, TALK, P1, P2])
    yield url, lib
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
    ctx = browser.new_context(viewport={"width": 1366, "height": 768})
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
    import_library(pg, lib)
    yield pg
    browser.close()
    pw.stop()
    assert not errors, errors


def _slides(pg, name):
    return pg.evaluate(
        "(n)=>{const d=JSON.parse(SemApp.deckDraftText?SemApp.deckDraftText(n)"
        ":'null');return d?d.slides.length:-1;}", name)


def _count(pg, name):
    """slides of `name`, read off the front page's row"""
    return pg.evaluate("""(n)=>{const r=[...document.querySelectorAll(
      '#deck-folder .fdp-row')].find(x=>x.dataset.deck===n);
      return r?parseInt(r.querySelector('.ct-c-n').textContent,10):-1;}""", name)


def _on_page(pg):
    """File control's page. A project opens on the file shown last, its
    files listed beside it, and File control is the list's own button,
    pressed here when it is not up."""
    try:
        pg.wait_for_function("!!document.querySelector('#deck-folder')"
                             "||(SemApp.projOn&&!!SemApp.projOn())",
                             timeout=10000)
    except Exception:       # noqa: BLE001 -- the assertion below says why
        pass
    if not pg.evaluate("!!document.querySelector('#deck-folder')"):
        time.sleep(0.4)
        click(pg, "#pjt-settings")
    pg.wait_for_function("!!document.querySelector('#deck-folder')",
                         timeout=10000)
    time.sleep(0.3)
    # These tests exercise the advanced file details and slide previews.
    pg.evaluate("""() => {const d=document.querySelector('.fdp-file-details');
      if(d) d.open=true;}""")
    time.sleep(0.2)


def _open_from_page(pg, deck="Climate - Intro"):
    """A project opens with nothing open, so File control has no Back to
    file; a file is opened from its row instead."""
    dblclick(pg, f'#deck-folder .fdp-row[data-deck="{deck}"] .ct-go')
    pg.wait_for_function("!document.querySelector('#deck-folder')",
                         timeout=5000)
    time.sleep(0.3)


def _door(pg):
    """the button under the slide: File control, with the project in its
    tooltip"""
    return pg.evaluate("""()=>{const b=document.getElementById(
      'sht-contents');return [b.textContent.trim(),b.title];}""")


def _show(pg):
    return pg.evaluate("""()=>{const s=SemApp.deckState();
      return [s.name||s.pres, s.cur, s.mode];}""")


def test_the_folder_opens_on_its_front_page(page):
    pg = page
    _on_page(pg)
    t = pg.evaluate("""()=>{const o=document.querySelector('#deck-folder');
      return {name:o.querySelector('.fdp-name').textContent,
        sub:o.querySelector('.fdp-name').title.split('\\n')[0],
        rows:[...o.querySelectorAll('.fdp-row .ct-nm')].map(e=>e.textContent),
        kinds:[...o.querySelectorAll('.fdp-row .ct-c-kind')].map(
          e=>e.textContent),
        shows:o.querySelectorAll('.fdp-show-name').length,
        buttons:[...o.querySelectorAll('.fdp-fh button')].length
      };}""")
    assert t["name"] == "Climate"
    # what it holds is said on the name, pointed at: commas, not dots,
    # between the words
    assert t["sub"].startswith("3 documents, 3 presentations, 12 slides")
    assert t["rows"] == ["Intro", "Methods", "Results"]
    assert t["kinds"] == ["Presentation"] * 3
    # no buttons over the files and no custom shows on the page; the
    # ribbon's File control tab is up with the folder's own
    assert t["shows"] == 0 and t["buttons"] == 0, t
    assert pg.evaluate("document.getElementById('rbn-tab-folder')"
                       ".getAttribute('aria-selected')") == "true"
    assert pg.evaluate("""()=>['fc-new-pres','fc-new-log','fc-new-star',
      'fc-open','pz-join'].every(id=>{
      const b=document.getElementById(id);
      return !!(b&&b.offsetParent);})""")
    # nothing linked in, so no Copy linked files
    assert pg.evaluate("document.getElementById('fc-copyall').hidden")
    # Present all and the custom shows are the Present tab's Folder group,
    # next to each other
    pg.evaluate("document.getElementById('rbn-tab-present').click()")
    time.sleep(0.3)
    assert pg.evaluate("""()=>{const a=document.getElementById('pr-fall'),
      b=document.getElementById('pr-fshows');return !!(a&&b&&a.offsetParent
      &&b.offsetParent&&a.nextElementSibling===b);}""")
    # over the thumbnails as well as the slide, never over the tabs
    cover = pg.evaluate("""()=>{const o=document.getElementById('deck-folder')
      .getBoundingClientRect(),f=document.querySelector('.dc-film')
      .getBoundingClientRect(),s=document.getElementById('deck-sheets')
      .getBoundingClientRect();return [o.left<=f.left+1,o.bottom<=s.top+1];}""")
    assert cover == [True, True], cover
    # the project opened with no file open, so File control stands; Escape
    # leaves it, and a file opened from it puts the slide back
    assert pg.evaluate("SemApp.projPage()") == "empty"
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    assert pg.evaluate("!!document.querySelector('#deck-folder')")
    dblclick(pg, "#deck-folder .fdp-row .ct-go")
    time.sleep(0.4)
    assert not pg.evaluate("!!document.querySelector('#deck-folder')")
    # File control's tab and buttons appear only with File control: gone
    # with its page, back with it
    assert pg.evaluate("""()=>document.getElementById('rbn-tab-folder')
      .classList.contains('rbn-tab-off')&&!document.getElementById('fc-new')
      .offsetParent""")
    click(pg, "#sht-contents")
    _on_page(pg)
    assert not pg.evaluate("""()=>document.getElementById('rbn-tab-folder')
      .classList.contains('rbn-tab-off')""")


def test_slides_move_between_files_and_back(page):
    pg = page
    _on_page(pg)
    click(pg, "#deck-folder .fdp-row .ct-go", 0)      # Intro's slides
    time.sleep(.6)
    tiles = "#fdp-pv [data-key='d:Climate - Intro'] .fdp-tile"
    assert pg.evaluate(f"document.querySelectorAll(\"{tiles}\").length") == 4
    click(pg, tiles, 1)
    c = center(pg, tiles, 2)
    pg.keyboard.down("Shift")
    pg.mouse.click(c[0], c[1])
    pg.keyboard.up("Shift")
    time.sleep(0.4)
    assert pg.evaluate("document.querySelector('.fdp-pick-t').textContent"
                       ).startswith("2 slides picked")
    click(pg, "#deck-folder .fdp-pick button", text="Move to")
    click(pg, ".sh-menu .vw-opt", text="Results")
    time.sleep(0.4)
    assert _count(pg, "Climate - Intro") == 2
    assert _count(pg, "Climate - Results") == 5
    # a move between files is undone on the page, both files at once
    pg.keyboard.press("Control+z")
    time.sleep(0.5)
    assert _count(pg, "Climate - Intro") == 4
    assert _count(pg, "Climate - Results") == 3
    click(pg, tiles, 1)
    c = center(pg, tiles, 2)
    pg.keyboard.down("Shift")
    pg.mouse.click(c[0], c[1])
    pg.keyboard.up("Shift")
    time.sleep(0.4)
    click(pg, "#deck-folder .fdp-pick button", text="Move to")
    click(pg, ".sh-menu .vw-opt", text="Results")
    time.sleep(0.4)
    assert _count(pg, "Climate - Intro") == 2
    assert pg.evaluate("!!document.querySelector('#fdp-say .fdp-undo')")
    # and back, by a real drag onto Intro's first slide: with both files
    # ticked both are in the preview; the two picked, pressing one drags both
    for name in ("Climate - Intro", "Climate - Results"):
        pg.evaluate("d=>document.querySelector('#deck-folder .fdp-row"
                    "[data-deck=\"'+d+'\"] .fdp-tick').click()", name)
        time.sleep(.3)
    rt = "#fdp-pv [data-key='d:Climate - Results'] .fdp-tile"
    click(pg, rt, 3)
    c = center(pg, rt, 4)
    pg.keyboard.down("Shift")
    pg.mouse.click(c[0], c[1])
    pg.keyboard.up("Shift")
    time.sleep(0.4)
    a = center(pg, rt, 3)
    # taller file rows can put these previews on different screens. Start
    # the drag before scrolling up; measuring both centres first uses a
    # stale source position after the second scrollIntoView.
    pg.mouse.move(a[0], a[1])
    pg.mouse.down()
    pg.mouse.move(a[0] + 10, a[1] - 10, steps=4)
    pg.mouse.wheel(0, -600)
    time.sleep(0.3)
    b = center(pg, tiles, 0)
    pg.mouse.move(b[0], b[1], steps=14)
    pg.mouse.up()
    time.sleep(0.5)
    assert _count(pg, "Climate - Intro") == 4
    assert _count(pg, "Climate - Results") == 3
    # landed before the first: Intro now reads 2, 3, 1, 4 by its words
    words = pg.evaluate("""()=>{const d=SemApp.deckFolderDebug?
      SemApp.deckFolderDebug('Climate - Intro'):null;return d;}""")
    if words is not None:
        assert words[:2] == ["Slide 2 of 4", "Slide 3 of 4"]


def _shows_dialog(pg):
    pg.evaluate("document.getElementById('rbn-tab-present').click()")
    time.sleep(0.3)
    click(pg, "#pr-fshows")
    click(pg, ".sh-menu .vw-opt", text="Change the custom shows")
    pg.wait_for_function("!document.getElementById('fsh-dlg').hidden",
                         timeout=5000)
    time.sleep(0.3)


def test_a_custom_show_plays_its_runs_only(page):
    pg = page
    _on_page(pg)
    _shows_dialog(pg)
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '#fsh-dlg .fdp-show-name')].map(e=>e.textContent)""") == ["Short talk"]
    click(pg, "#fsh-dlg .fdp-show button", text="Present")
    pg.wait_for_function(PRESENTING, timeout=8000)
    time.sleep(0.6)
    seen = []
    for _ in range(4):
        st = pg.evaluate("[SemApp.deckState().name,SemApp.deckState().slide]")
        seen.append(tuple(st))
        pg.keyboard.press("ArrowRight")
        time.sleep(0.6)
    # Methods 2-3 (index 1, 2), then Intro 1 (index 0), then it stops
    assert seen[:3] == [("Climate - Methods", 1), ("Climate - Methods", 2),
                        ("Climate - Intro", 0)], seen
    assert seen[3] == ("Climate - Intro", 0), seen
    pg.keyboard.press("Escape")
    time.sleep(0.5)


def test_present_all_runs_through_every_file(page):
    pg = page
    _on_page(pg)
    pg.evaluate("document.getElementById('rbn-tab-present').click()")
    time.sleep(0.3)
    click(pg, "#pr-fall")
    pg.wait_for_function(PRESENTING, timeout=8000)
    time.sleep(0.6)
    names = []
    for _ in range(13):
        names.append(pg.evaluate("SemApp.deckState().name"))
        pg.keyboard.press("ArrowRight")
        time.sleep(0.35)
    assert names[0] == "Climate - Intro"
    assert "Climate - Methods" in names and "Climate - Results" in names
    assert names.index("Climate - Methods") == 4
    assert names.index("Climate - Results") == 9
    pg.keyboard.press("Escape")


def test_a_file_is_dragged_into_a_folder(page):
    pg = page
    _on_page(pg)
    click(pg, '#fc-new-folder')
    pg.fill('#ask-in', 'drafts')
    click(pg, '#ask-ok')
    pg.wait_for_function("!!document.querySelector('.fdp-files .pjt-dir')")
    source = center(pg, '#deck-folder .fdp-row .ct-go', 2)
    target = center(pg, '.fdp-files .pjt-dir', 0, 'drafts')
    drag(pg, source, target)
    assert pg.evaluate("""() => {
      const r=document.querySelector('.fdp-row[data-deck="Climate - Results"]');
      return parseInt(r.querySelector('.ct-c-name').style.paddingLeft)>0;
    }""")
    assert not pg.evaluate("!!document.querySelector('.fdp-files .ct-grip')")


def test_home_lists_the_folder_and_badges_its_files(page):
    pg = page
    pg.evaluate("SemApp.goHome(true)")
    time.sleep(0.6)
    click(pg, "#welcome-side-folder")
    names = pg.evaluate("""()=>[...document.querySelectorAll(
      '#welcome-folders .recent-nm')].map(e=>e.textContent)""")
    assert "Climate" in names
    click(pg, "#welcome-side-pres")
    # a file kept in the binder opens by itself from Home, and the button
    # with the binder's name opens the binder
    pg.evaluate("SemApp.deckChoose('Climate - Methods')")
    time.sleep(0.8)
    assert pg.evaluate("SemApp.deckState().name") == "Climate - Methods"
    assert pg.evaluate("SemApp.projOn()") == ""
    click(pg, "#qat-proj", text="Climate")
    time.sleep(0.8)
    assert pg.evaluate("SemApp.deckState().name") == "Climate - Methods"
    assert _door(pg) == ["File control", "Open project “Climate”"]
    # it is never among the recent ones under its full name
    pg.evaluate("SemApp.goHome(true)")
    time.sleep(0.6)
    recent = pg.evaluate("""()=>[...document.querySelectorAll(
      '#welcome-pres .recent-nm,#welcome-pres-pins .recent-nm')].map(
      e=>e.textContent)""")
    assert "Climate - Methods" not in recent, recent


def test_files_join_into_one_from_file_control(page):
    pg = page
    _on_page(pg)
    assert pg.evaluate("!!document.getElementById('pz-join').offsetParent")
    pg.evaluate("document.getElementById('pz-join').click()")
    pg.wait_for_function("!!document.querySelector('#ask-dlg:not([hidden])')",
                         timeout=5000)
    pg.keyboard.press("Enter")
    time.sleep(1.0)
    st = pg.evaluate("""()=>{const s=SemApp.deckState();return s.name;}""")
    # (one of the project's own files, named by it)
    assert st == "Climate - Joined"


# the folder picker answered by the page's own private file system, whose
# directories are the same FileSystemDirectoryHandle a picker hands over
# (headless, a real picker cannot be answered)
OPFS = ("window.showDirectoryPicker=()=>navigator.storage.getDirectory()"
        ".then(r=>window.__pickSub?r.getDirectoryHandle(window.__pickSub)"
        ":r)")


def test_a_folder_saves_as_a_directory_and_opens_from_it(page):
    pg = page
    _on_page(pg)
    pg.evaluate(OPFS)
    pg.evaluate("document.getElementById('mi-fsave').click()")   # File
    pg.wait_for_function("""async()=>{const r=await navigator.storage
      .getDirectory();try{const d=await r.getDirectoryHandle(
      'Climate.junoview');await d.getFileHandle('group.junoview.html');
      return true;}catch(e){return false;}}""", timeout=10000)
    time.sleep(1.0)
    files = pg.evaluate("""async()=>{const d=await (await navigator.storage
      .getDirectory()).getDirectoryHandle('Climate.junoview');const out=[];
      for await (const [n] of d.entries()) out.push(n);return out.sort();}""")
    assert files == ["Intro.junoview.html", "Methods.junoview.html",
                     "Results.junoview.html", "group.junoview.html"]
    # the group file holds the record and names each file; a file holds
    # its presentation, opening by itself
    rec = pg.evaluate("""async()=>{const d=await (await navigator.storage
      .getDirectory()).getDirectoryHandle('Climate.junoview');
      const t=await (await (await d.getFileHandle('group.junoview.html'))
      .getFile()).text();
      return window.SemDeckParse(t).presentations;}""")
    assert rec[-1]["kind"] == "binder"
    assert [m.get("file") for m in rec[-1]["members"]] == [
        "Intro.junoview.html", "Methods.junoview.html",
        "Results.junoview.html"]
    assert rec[-1]["shows"][0]["name"] == "Short talk"
    # shown on hover over the project's name
    sub = pg.evaluate("""()=>{const h=document.querySelector('.fdp-name');
      return h.title||h.getAttribute('data-tip')||'';}""")
    assert "Saved in Climate.junoview" in sub
    # a slide moved on the page reaches the files on disk with the next
    # save; then the folder opens again from the directory, as it is there
    pg.evaluate("window.__pickSub='Climate.junoview'")
    pg.evaluate("SemApp.deckOpenFolderDir&&navigator.storage.getDirectory()"
                ".then(r=>r.getDirectoryHandle('Climate.junoview'))"
                ".then(h=>SemApp.deckOpenFolderDir(h))")
    _on_page(pg)
    rows = pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-row .ct-nm')].map(e=>e.textContent)""")
    assert rows == ["Intro", "Methods", "Results"]
    assert pg.evaluate("SemApp.deckFolders().map(f=>f.name)") == ["Climate"]


def _disk(pg, sub="Climate.junoview"):
    """the file names in the folder's directory, and each file's slides"""
    return pg.evaluate("""async(sub)=>{const d=await (await navigator.storage
      .getDirectory()).getDirectoryHandle(sub);const out={};
      for await (const [n,h] of d.entries()){
        const t=await (await h.getFile()).text();
        let k=null;
        if(/id="junoview-data(-2)?">/.test(t)){
          const ps=window.SemDeckParse(t).presentations;
          k=ps[0].kind==='binder'?'record':ps[0].slides.length;}
        out[n]=k;}
      return out;}""", sub)


def test_the_folder_on_disk_follows_edits_and_files_taken_out(page):
    pg = page
    _on_page(pg)
    pg.evaluate(OPFS)
    pg.evaluate("document.getElementById('mi-fsave').click()")   # File
    pg.wait_for_function("""async()=>{try{const d=await (await navigator
      .storage.getDirectory()).getDirectoryHandle('Climate.junoview');
      await d.getFileHandle('group.junoview.html');return true;}
      catch(e){return false;}}""", timeout=10000)
    time.sleep(1.0)
    assert _disk(pg)["Intro.junoview.html"] == 4
    # an edit to a file in the folder, saved, is in its file on disk
    _open_from_page(pg)
    assert pg.evaluate("SemApp.deckState().name") == "Climate - Intro"
    # (with the project's list beside it the Home tab folds New slide into
    # its tile: the button itself, pressed)
    pg.evaluate("document.getElementById('hm-newslide').click()")
    time.sleep(0.4)
    pg.keyboard.press("Control+s")
    pg.wait_for_function("""async()=>{const d=await (await navigator.storage
      .getDirectory()).getDirectoryHandle('Climate.junoview');
      const t=await (await (await d.getFileHandle('Intro.junoview.html'))
      .getFile()).text();return t.indexOf('Slide 4 of 4')>0
      &&(t.match(/"layout"/g)||[]).length>=5;}""", timeout=15000)
    assert _disk(pg)["Intro.junoview.html"] == 5
    # a file taken out of the folder is taken out of the directory
    click(pg, "#sht-contents")
    _on_page(pg)
    click(pg, "#deck-folder .fdp-row[data-deck='Climate - Results'] .fdp-more")
    # the menu entry reads "Take out of the project"
    click(pg, ".sh-menu .vw-opt", text="Take out of the project")
    pg.wait_for_function("""async()=>{const d=await (await navigator.storage
      .getDirectory()).getDirectoryHandle('Climate.junoview');
      try{await d.getFileHandle('Results.junoview.html');return false;}
      catch(e){return true;}}""", timeout=10000)
    assert sorted(_disk(pg)) == ["Intro.junoview.html",
                                 "Methods.junoview.html",
                                 "group.junoview.html"]
    # ...and stays a presentation of its own in this browser, named as it
    # read in the binder
    names = pg.evaluate("SemApp.deckNames().map(p=>p.name)")
    assert "Results" in names or "Results 2" in names, names
    assert "Climate - Results" not in names


def test_a_group_file_opened_alone_opens_on_the_page(page):
    """The group file opened by itself, none of the files in this
    browser: the folder's page, saying so, with Open the folder…"""
    pg = page
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    rec = {"name": "Elsewhere", "kind": "binder", "slides": [],
           "members": [{"deck": "Elsewhere - A", "own": 1,
                        "file": "A.junoview.html"},
                       {"deck": "Elsewhere - B", "own": 1,
                        "file": "B.junoview.html"}],
           "at": "", "play": "through"}
    d = tempfile.mkdtemp()
    p = os.path.join(d, "group.junoview.html")
    with open(p, "w", encoding="utf-8") as f:
        f.write('<script type="application/json" id="junoview-data">'
                + json.dumps({"junoview": 1, "presentations": [rec]})
                + "</script>")
    fc.value.set_files(p)
    # none of its files here: File control, the only way to bring them in
    pg.wait_for_function("""()=>((document.querySelector(
      '#deck-folder .fdp-name')||{}).textContent==='Elsewhere')""",
                         timeout=15000)
    time.sleep(0.3)
    t = pg.evaluate("""()=>[document.querySelector('.fdp-name').textContent,
      document.querySelector('.fdp-miss').textContent]""")
    assert t[0] == "Elsewhere"
    assert "2 files are not in this browser yet" in t[1]


def _open_record(pg, rec, extra=None):
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    d = tempfile.mkdtemp()
    p = os.path.join(d, "group.junoview.html")
    with open(p, "w", encoding="utf-8") as f:
        f.write('<script type="application/json" id="junoview-data">'
                + json.dumps({"junoview": 1,
                              "presentations": [rec] + (extra or [])})
                + "</script>")
    fc.value.set_files(p)
    # a project opens on a file, its list beside it; File control is the
    # list's button
    pg.wait_for_function("""(n)=>(SemApp.projOn&&SemApp.projOn()===n)
      ||((document.querySelector('#deck-folder .fdp-name')||{})
        .textContent===n)""", arg=rec["name"], timeout=15000)
    time.sleep(0.5)
    if not pg.evaluate("!!document.querySelector('#deck-folder')"):
        click(pg, "#pjt-settings")
    _on_page(pg)


def test_a_linked_file_that_is_missing_is_found_again(page):
    pg = page
    _open_record(pg, {"name": "Linked test", "kind": "binder", "slides": [],
                      "members": [{"deck": "Climate - Intro"},
                                  {"deck": "Gone talk"}],
                      "at": "", "play": "through"})
    pg.wait_for_function("""()=>{const o=document.querySelector(
      '#deck-folder .fdp-name');return o&&o.textContent==='Linked test';}""",
                         timeout=10000)
    time.sleep(0.4)
    click(pg, "#deck-folder .fdp-row[data-deck='Gone talk'] .fdp-more")
    assert pg.evaluate("document.querySelector('.sh-menu .lk-say')"
                       ".textContent").startswith("Not in this browser")
    click(pg, ".sh-menu .vw-opt", text="among your files")
    pg.wait_for_function("!!document.getElementById('bnd-pick')",
                         timeout=5000)
    title = pg.evaluate("document.querySelector('#bnd-pick .ovw-t').textContent")
    assert title == "Find “Gone talk” among your files"
    click(pg, "#bp-list .bp-row", 0, "AGU 2026")
    click(pg, "#bp-link")
    time.sleep(0.8)
    # the files are listed by name, as the tree has them; the one found
    # holds the missing one's place in the project
    rows = pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-row')].map(r=>[r.querySelector('.ct-nm')
      .textContent,r.dataset.at])""")
    assert rows == [["AGU 2026", "1"], ["Climate - Intro", "0"]], rows


def _tabs(pg):
    """the project's files, listed beside the editor by name; the bar under
    the slide is the file's own parts, and the tabs along the top are only
    what is open"""
    return pg.evaluate("""()=>[...document.querySelectorAll(
      '#pjt-list .pjt-deck .nm')].map(t=>t.textContent.trim())""")


def test_a_logbook_added_is_one_more_file(page):
    """A logbook added to a presentation with sections gives two files, two
    tabs and two rows. The sections are parts of one presentation. The
    logbook reads its own name, with its mark saying it is a logbook."""
    pg = page
    pg.evaluate("SemApp.deckChoose('Course overview')")
    time.sleep(1.2)
    # (a file by itself has no Add: it is a project's)
    assert pg.evaluate("!document.getElementById('sht-add').offsetWidth")
    in_a_project(pg, "Course overview project")
    click(pg, "#sht-add")
    words = pg.evaluate("""()=>[...document.querySelectorAll(
      '.sht-add-menu .sht-add-h, .sht-add-menu .sht-add-tile')].map(
      e=>e.textContent.trim())""")
    assert words == ["New", "Presentation", "Logbook", "Starboard",
                     "Notes", "Open", "Open"]
    click(pg, "#sht-new-log")
    # the logbook made in it asks its name
    answer_name(pg)
    # it opens ready to type, as File > New logbook does: the question
    # that names it must not leave the caret nowhere, or the first words
    # typed are lost
    pg.wait_for_function("document.activeElement.classList"
                         ".contains('lb-tx')", timeout=5000)
    pg.keyboard.type("hello")
    time.sleep(0.5)
    assert pg.evaluate("document.querySelector('.lb-live .lb-tx').textContent") \
        == "hello"
    tabs = _tabs(pg)
    assert tabs[-2:] == ["Course overview", "Logbook"], tabs
    assert pg.evaluate("document.getElementById('deck').dataset.kind") \
        == "logbook"
    click(pg, "#sht-contents")
    _on_page(pg)
    rows = pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-row')].map(r=>[r.querySelector('.ct-nm')
      .textContent,r.querySelector('.ct-c-kind').textContent])""")
    assert rows == [["Course overview", "Presentation"],
                    ["Logbook", "Logbook"]], rows
    assert not pg.evaluate("!!document.querySelector('.fdp-many,.fdp-heads')")
    assert "presentations in this one file" not in pg.evaluate(
        "document.getElementById('deck-folder').textContent")


WORK = _sid(deck("Work and future", 6))
for _i, _s in enumerate(WORK["slides"]):
    if _i >= 2:
        _s["sec"] = "a" if _i < 4 else "b"
WORK["sections"] = {"a": {"name": "Sea ice"}, "b": {"name": "Era5"}}


def _rows(pg):
    return pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-row')].map(r=>[r.querySelector('.ct-nm')
      .textContent,r.querySelector('.ct-c-kind').textContent])""")


def test_a_binder_of_one_file_with_headings_is_a_row_each(page):
    """A binder whose presentations were one file's own headings (not
    linked ones) gets a row each. The first time it opens, each heading is
    a file of its own, a row each and a tab each; a heading made after
    that is a section of its one presentation, never another row."""
    pg = page
    _open_record(pg, {"name": "Postdoc", "kind": "binder", "slides": [],
                      "members": [{"deck": "Work and future"}],
                      "at": "Work and future", "play": "one"},
                 extra=[WORK])
    pg.wait_for_function("""()=>{const o=document.querySelector(
      '#deck-folder .fdp-name');return o&&o.textContent==='Postdoc';}""",
                         timeout=10000)
    time.sleep(0.6)
    want = [["Era5", "Presentation"], ["Sea ice", "Presentation"],
            ["Work and future", "Presentation"]]
    assert _rows(pg) == want, _rows(pg)
    assert _tabs(pg) == ["Era5", "Sea ice", "Work and future"], _tabs(pg)
    assert [_count(pg, n) for n in ("Postdoc - Work and future",
                                    "Postdoc - Sea ice",
                                    "Postdoc - Era5")] == [2, 2, 2]
    # a new section in a file now stays a section: still three rows
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    click(pg, "#rbn-tab-home")
    # at 1366 px Home's Sections group is folded to its button, so the
    # button itself is pressed
    pg.evaluate("document.getElementById('pz-new').click()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    pg.keyboard.press("Enter")
    time.sleep(0.8)
    click(pg, "#sht-contents")
    _on_page(pg)
    assert _rows(pg) == want, _rows(pg)


def test_a_heading_becomes_a_new_presentation_in_the_binder(page):
    """A section can be made a presentation of its own.

    From its heading's right-click menu, its slides move to a new file
    kept in a project with the presentation, right after it. A file by
    itself gets a new project: it asks for a name and a folder, and keeps
    a copy of the presentation, so the section is still there.
    """
    pg = page
    pg.evaluate("SemApp.deckChoose('Course overview')")
    time.sleep(1.2)
    assert pg.evaluate("""()=>document.getElementById('rbn-tab-folder')
      .classList.contains('rbn-tab-off')""")
    click(pg, "#film-list .film-sec .film-sec-t", text="Topic 3: Currents",
          button="right")
    click(pg, "#film-menu .vw-opt",
          text="Move to a new presentation")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    q = pg.evaluate("""()=>[document.querySelector('#ask-dlg .eq-t,#ask-t')
      .textContent,document.getElementById('ask-in').value]""")
    assert q == ["Make a new presentation",
                 "Topic 3: Currents"], q
    pg.keyboard.press("Enter")
    answer_new_project(pg)
    time.sleep(1.2)
    assert _tabs(pg) == ["Course overview", "Topic 3: Currents"], _tabs(pg)
    heads = pg.evaluate("""()=>[...document.querySelectorAll(
      '#film-list .film-sec .film-sec-t')].map(e=>e.textContent)""")
    assert "Topic 3: Currents" not in heads and len(heads) == 11, heads
    # Ctrl+Z puts the slides back, and the new file stays; Ctrl+Y, gone again
    for key, n in (("Control+z", 24), ("Control+y", 22)):
        pg.keyboard.press(key)
        pg.wait_for_function(f"SemApp.deckPres().slides.length==={n}",
                             timeout=5000)
        assert _tabs(pg) == ["Course overview", "Topic 3: Currents"], key
    click(pg, "#sht-contents")
    _on_page(pg)
    assert _rows(pg) == [["Course overview", "Presentation"],
                         ["Topic 3: Currents", "Presentation"]], _rows(pg)
    own = "Course overview project - "
    assert _count(pg, own + "Course overview") == 22
    assert _count(pg, own + "Topic 3: Currents") == 2


def test_a_logbooks_section_becomes_a_new_logbook(page):
    """A logbook's section becomes a new logbook, for a logbook in no
    project: its words are the new logbook's, and the first section's
    stay. The project's copy of a logbook draws its pages anew, so the
    section is found by its own id, not by its pages."""
    pg = page
    rec = {"name": "Field", "kind": "logbook", "page": "a4p",
           "flow": {"k": "text", "text": "first words"},
           "sections": {"a": {"name": "Second"}},
           "flows": {"a": {"k": "text", "text": "second words"}},
           "slides": [{"layout": "blank", "panes": [], "annots": []},
                      {"layout": "blank", "panes": [], "annots": [],
                       "sec": "a"}]}
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    p = os.path.join(tempfile.mkdtemp(), "Field.junoview.html")
    with open(p, "w", encoding="utf-8") as f:
        f.write('<script type="application/json" id="junoview-data">'
                + json.dumps({"junoview": 1, "presentations": [rec]})
                + "</script>")
    fc.value.set_files(p)
    pg.wait_for_function("(SemApp.deckState()||{}).name==='Field'",
                         timeout=10000)
    time.sleep(1.0)
    click(pg, "#film-list .film-sec .film-sec-t", text="Second",
          button="right")
    click(pg, ".vw-opt", text="Move to a new logbook")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    pg.keyboard.press("Enter")
    answer_new_project(pg)
    time.sleep(1.2)
    assert _tabs(pg) == ["Field", "Second"], _tabs(pg)

    def words():
        return pg.evaluate("""()=>[...document.querySelectorAll('.lb-live .lb-tx')]
          .map(e=>e.textContent)""")

    assert words() == ["first words"], words()
    click(pg, "#sht-contents")
    _on_page(pg)
    _open_from_page(pg, "Field project - Second")
    time.sleep(0.8)
    assert words() == ["second words"], words()


TALK = _sid(deck("post-doc", 3))
P1 = _sid(deck("sea-ice", 4))
P2 = _sid(deck("era5-verification", 2))


def test_a_talk_of_presentations_in_a_folder_is_a_row_each(page):
    """A talk holding other presentations (linked in, from before folders)
    with a logbook beside it is listed as one row, "4 presentations in
    this one file". Opened now, each presentation is a file of its own in
    the folder: a row each, a tab each, with its mark and its kind in
    words. The logbook reads its own name. A linked file has Linked and a
    cross that copies it in after a warning, never back to a link. A copy
    has Read only."""
    pg = page
    pg.evaluate("SemApp.deckChoose('post-doc')")
    time.sleep(1.0)
    open_link_picker(pg)
    for i, name in enumerate(("sea-ice", "era5-verification")):
        if i:
            click(pg, "#prt-add")
        click(pg, "#deck-parts .prt-row", 0, name)
        pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                             timeout=10000)
        click(pg, "#ask-ok")
    pg.keyboard.press("Escape")
    pg.wait_for_function("!document.getElementById('deck-parts')",
                         timeout=10000)
    _open_record(pg, {"name": "post-doc folder", "kind": "binder",
                      "slides": [], "at": "post-doc", "play": "one",
                      "members": [{"deck": "post-doc"},
                                  {"deck": "post-doc folder - post-doc - "
                                   "logbook"}]},
                 extra=[{"name": "post-doc folder - post-doc - logbook",
                         "kind": "logbook", "page": "a4p",
                         "flow": {"k": "text", "text": "notes"},
                         "slides": [{"layout": "blank", "panes": [],
                                     "annots": []}]}])
    _on_page(pg)
    rows = pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-row')].map(r=>[r.querySelector('.ct-nm')
      .textContent,r.querySelector('.ct-c-kind').textContent,
      r.querySelector('.ct-go i,.ct-go svg')?1:0])""")
    names = [r[0] for r in rows]
    assert [r[:2] for r in rows] == [
        ["era5-verification", "Presentation"], ["post-doc", "Presentation"],
        ["post-doc", "Logbook"], ["sea-ice", "Presentation"]], rows
    assert sorted(_tabs(pg)) == sorted(names), _tabs(pg)
    # the header separates contents from storage and file actions
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-cols span')].map(e=>e.textContent).join('|')""") \
        == "File||Kind|Contents|Size|Storage & editing|Actions"
    # Copy into project names the action; it still asks before copying.
    row = "#deck-folder .fdp-row[data-deck='sea-ice'] "
    assert pg.evaluate(f"""()=>document.querySelector("{row}.fdp-linked")
      .textContent""") == "Outside this project Copy into project"
    click(pg, row + ".fdp-linked-x")
    pg.wait_for_function("!!document.querySelector('#ask-dlg:not([hidden])')",
                         timeout=5000)
    what = pg.evaluate("document.getElementById('ask-dlg').textContent")
    assert "All of the content of “sea-ice” will be copied" in what, what
    click(pg, "#ask-ok")
    time.sleep(0.8)
    row = "#deck-folder .fdp-row[data-deck='post-doc folder - sea-ice'] "
    cell = pg.evaluate(f"""()=>[document.querySelector("{row}.ct-c-where")
      .textContent,!!document.querySelector("{row}.fdp-ro input"),
      !!document.querySelector("{row}.fdp-linked-x")]""")
    assert cell == ["In this project Read only", True, False], cell
    assert pg.evaluate(f"""()=>document.querySelector("{row}.ct-nm")
      .textContent""") == "sea-ice"


def test_open_copies_a_presentation_in_and_read_only_is_set_there(page):
    pg = page
    _on_page(pg)
    _open_from_page(pg)
    click(pg, "#sht-add")
    click(pg, "#sht-open")
    pg.wait_for_function("!!document.getElementById('bnd-pick')",
                         timeout=5000)
    click(pg, "#bp-list .bp-row", 0, "AGU 2026")
    click(pg, "#bp-copy")
    time.sleep(1.2)
    assert pg.evaluate("SemApp.deckState().name") == "Climate - AGU 2026"
    click(pg, "#sht-contents")
    _on_page(pg)
    # the page says where it is -- a copy in the folder -- and Read only
    # is set there; a copy never goes back to a link
    row = "#deck-folder .fdp-row[data-deck='Climate - AGU 2026'] "
    how = pg.evaluate(f"""()=>[document.querySelector("{row}.ct-c-where")
      .textContent,document.querySelector("{row}.fdp-ro input").checked,
      !!document.querySelector("{row}.fdp-linked-x")]""")
    assert how == ["In this project Read only", False, False], how
    click(pg, row + ".fdp-ro input")
    time.sleep(0.4)
    assert pg.evaluate(f"""()=>document.querySelector(
      "{row}.fdp-ro input").checked""")


def test_a_folder_in_a_folder(page):
    pg = page
    _open_record(pg, {"name": "Outer", "kind": "binder", "slides": [],
                      "members": [{"deck": "Climate", "own": 1},
                                  {"deck": "AGU 2026"}],
                      "at": "", "play": "through"})
    pg.wait_for_function("""()=>{const o=document.querySelector(
      '#deck-folder .fdp-name');return o&&o.textContent==='Outer';}""",
                         timeout=10000)
    time.sleep(0.4)
    rows = pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-row')].map(r=>[r.dataset.deck,
      r.classList.contains('fdp-sub')])""")
    assert rows == [["AGU 2026", False], ["Climate", True]]
    # Present all plays the folder in it too, then the file after it
    pg.evaluate("document.getElementById('rbn-tab-present').click()")
    time.sleep(0.3)
    click(pg, "#pr-fall")
    pg.wait_for_function(PRESENTING, timeout=8000)
    time.sleep(0.6)
    names = []
    for _ in range(13):
        names.append(pg.evaluate("SemApp.deckState().name"))
        pg.keyboard.press("ArrowRight")
        time.sleep(0.35)
    assert names[0] == "Climate - Intro"
    assert names[-1] == "AGU 2026", names
    pg.keyboard.press("Escape")
    time.sleep(0.6)
    # the folder's row opens that folder, which says which folder it is in
    click(pg, "#sht-contents")
    _on_page(pg)
    dblclick(pg, "#deck-folder .fdp-sub .ct-go")
    # the folder opens as a project, on its file; File control is the
    # tree's button
    pg.wait_for_function("SemApp.projOn()==='Climate'", timeout=8000)
    time.sleep(0.6)
    _on_page(pg)
    pg.wait_for_function("""()=>{const o=document.querySelector(
      '#deck-folder .fdp-name');return o&&o.textContent==='Climate';}""",
                         timeout=8000)
    assert pg.evaluate("document.querySelector('.fdp-up').textContent"
                       ".trim()") == "In the project “Outer”"


def test_home_renames_and_pins_a_folder(page):
    pg = page
    pg.evaluate("SemApp.goHome(true)")
    time.sleep(0.6)
    click(pg, "#welcome-side-folder")
    # a double click on the name renames; the project does not open
    at = pg.evaluate("""()=>{const r=document.querySelector(
      '#welcome-folders .recent-nm').getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2]}""")
    pg.mouse.dblclick(*at)
    pg.wait_for_function("!!document.querySelector('#ask-dlg:not([hidden])')",
                         timeout=5000)
    pg.keyboard.press("Control+a")
    pg.keyboard.type("Climate talks")
    pg.keyboard.press("Enter")
    time.sleep(0.8)
    names = pg.evaluate("""()=>[...document.querySelectorAll(
      '#welcome-folders .recent-nm')].map(e=>e.textContent)""")
    assert names == ["Climate talks"]
    time.sleep(0.5)
    assert not pg.evaluate("SemApp.projOn&&SemApp.projOn()")
    # F2 renames as well
    pg.evaluate("document.querySelector('#welcome-folders .recent-i').focus()")
    pg.keyboard.press("F2")
    pg.wait_for_function("!!document.querySelector('#ask-dlg:not([hidden])')",
                         timeout=5000)
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    # pin, x and bin hold their places whether or not the row is pointed at
    rects = """()=>[...document.querySelectorAll('#welcome-folders '
      +'.recent-i>button')].map(b=>{const r=b.getBoundingClientRect();
      return [b.className,Math.round(r.left),Math.round(r.width)]})"""
    pg.mouse.move(2, 2)
    off = pg.evaluate(rects)
    assert [r[0] for r in off] == ["recent-pin", "recent-x",
                                   "recent-x recent-bin"]
    pg.mouse.move(*at)
    time.sleep(0.5)
    assert pg.evaluate(rects) == off
    # the bin asks first, and deletes nothing when told to keep it
    click(pg, "#welcome-folders .recent-i .recent-bin")
    time.sleep(0.5)
    assert "Delete" in pg.evaluate(
        "document.querySelector('#ask-dlg:not([hidden])').textContent")
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    assert len(pg.evaluate("SemApp.deckFolders()")) == 1
    click(pg, "#welcome-folders .recent-i .recent-pin")
    # a pinned binder is in Pinned, beside Recent
    assert pg.evaluate("document.querySelector('#welcome-folders-pins "
                       ".recent-i').classList.contains('pinned')")
    assert not pg.evaluate("!!document.querySelector('#welcome-folders "
                           ".recent-i')")
    # one click on the name opens the project, a moment later
    click(pg, "#welcome-folders-pins .recent-nm")
    pg.wait_for_function("SemApp.projOn()==='Climate talks'", timeout=8000)


def test_a_files_tab_has_its_mark(page):
    """A project's open files are the tabs along the top, each wearing its
    kind's mark; the bar under the slide is the file's own parts, with
    File control first."""
    pg = page
    _on_page(pg)
    # the project opened with nothing open, so File control has no Back to
    # file; a file is opened from it instead
    assert not pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-head button')].some(b=>/Back to file/.test(
        b.textContent))""")
    dblclick(pg, "#deck-folder .fdp-row .ct-go")
    time.sleep(0.5)
    marks = pg.evaluate("""()=>[...document.querySelectorAll(
      '#top-tabstrip .top-pres-tab')].filter(t=>t.offsetWidth).map(
      t=>!!t.querySelector('.tab-ico svg'))""")
    assert marks and all(marks), marks
    assert _door(pg) == ["File control", "Open project “Climate”"]
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '#sht-tabs .sht-tab')].map(t=>t.textContent.trim())""") == ["Intro"]


# the default folder a picker would give: "Talks" in the origin's own file
# system
TALKS = ("window.showDirectoryPicker=()=>navigator.storage.getDirectory()"
         ".then(r=>r.getDirectoryHandle('Talks',{create:true}))")


def _names(pg, *path):
    """the names in a directory of the origin's file system, with each
    file's size"""
    return pg.evaluate("""async(path)=>{let d=await navigator.storage
      .getDirectory();for(const n of path) d=await d.getDirectoryHandle(n);
      const out={};for await (const [n,h] of d.entries())
        out[n]=h.kind==='file'?(await h.getFile()).size:'dir';
      return out;}""", list(path))


def test_a_binders_files_save_as_one_folder_in_the_default_folder(page):
    # a binder's files go into the binder's own folder, under their own
    # names, as Save the binder writes it, not into the default folder one
    # by one as "<binder> - <name>.junoview.html"
    pg = page
    _on_page(pg)
    pg.evaluate(TALKS)
    _open_from_page(pg)
    assert pg.evaluate("SemApp.deckState().name") == "Climate - Intro"
    pg.evaluate("document.getElementById('tg-folder').click()")
    pg.wait_for_function("""async()=>{try{const d=await (await (await
      navigator.storage.getDirectory()).getDirectoryHandle('Talks'))
      .getDirectoryHandle('Climate.junoview');
      await d.getFileHandle('group.junoview.html');return true;}
      catch(e){return false;}}""", timeout=15000)
    time.sleep(1.5)
    assert list(_names(pg, "Talks")) == ["Climate.junoview"]
    inside = _names(pg, "Talks", "Climate.junoview")
    assert sorted(inside) == ["Intro.junoview.html", "Methods.junoview.html",
                              "Results.junoview.html", "group.junoview.html"]
    assert all(v > 0 for v in inside.values()), inside
    # the next save of a file in it goes there too, and nowhere else
    click(pg, "#hm-newslide")
    pg.keyboard.press("Control+s")
    pg.wait_for_function("""async()=>{const d=await (await (await
      navigator.storage.getDirectory()).getDirectoryHandle('Talks'))
      .getDirectoryHandle('Climate.junoview');
      const t=await (await (await d.getFileHandle('Intro.junoview.html'))
      .getFile()).text();return (t.match(/"layout"/g)||[]).length>=5;}""",
                         timeout=15000)
    assert list(_names(pg, "Talks")) == ["Climate.junoview"]


def test_a_file_that_could_not_be_written_is_not_left_empty(page):
    # a failed write must not leave empty .junoview.html files in the
    # default folder
    pg = page
    _on_page(pg)
    pg.evaluate(TALKS)
    pg.evaluate("SemApp.deckChoose('sea-ice')")
    pg.wait_for_function("SemApp.deckState().name==='sea-ice'",
                         timeout=10000)
    time.sleep(0.5)
    pg.evaluate("""()=>{const P=FileSystemFileHandle.prototype;
      P._cw=P.createWritable;
      P.createWritable=function(){P.createWritable=P._cw;
        return Promise.reject(new Error('disk full'));};}""")
    pg.evaluate("document.getElementById('tg-folder').click()")
    time.sleep(2.5)
    assert _names(pg, "Talks") == {}
    # ...and the next save makes it, with what it holds
    pg.keyboard.press("Control+s")
    pg.wait_for_function("""async()=>{try{const d=await (await navigator
      .storage.getDirectory()).getDirectoryHandle('Talks');
      const f=await (await d.getFileHandle('sea-ice.junoview.html'))
      .getFile();return f.size>0;}catch(e){return false;}}""",
                         timeout=15000)


def test_a_binders_file_menu_and_label_say_what_is_on_screen(page):
    # the slide's name label reads the file's display name rather than the
    # name it is kept by; File's rows about the binder are not under "this
    # presentation"; and File > Delete deletes the file on screen and does
    # not open whichever presentation comes first outside the binder
    pg = page
    _on_page(pg)
    _open_from_page(pg)
    assert pg.evaluate("SemApp.deckState().name") == "Climate - Intro"
    pg.evaluate("document.getElementById('dc-file').click()")
    time.sleep(0.4)
    got = pg.evaluate("""()=>[document.getElementById('mi-this').textContent,
      document.getElementById('mi-del').textContent.trim(),
      document.getElementById('mi-binder-head').hidden,
      document.getElementById('mi-binder-head').textContent]""")
    assert got == ["this presentation", "Delete presentation", False,
                   "the project “Climate”"], got
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    # the name on every slide is the file's own
    pg.evaluate("document.getElementById('pz-settings').click()")
    time.sleep(0.3)
    pg.evaluate("document.getElementById('pz-label').click()")
    time.sleep(0.6)
    assert pg.evaluate("(document.querySelector('.slide .slide-pzlabel')"
                       "||{}).textContent") == "Intro"
    pg.evaluate("document.getElementById('pz-done').click()")
    time.sleep(0.3)
    # File > Delete asks as File control does, and the binder goes on
    pg.evaluate("document.getElementById('dc-file').click()")
    time.sleep(0.3)
    pg.evaluate("document.getElementById('mi-del').click()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=5000)
    ask = pg.evaluate("document.getElementById('ask-dlg').innerText")
    assert "Delete “Intro”?" in ask and "Take out of the project" in ask
    click(pg, "#ask-ok")
    time.sleep(1.5)
    assert pg.evaluate("SemApp.deckState().name") == "Climate - Methods"
    assert "Climate - Intro" not in pg.evaluate(
        "SemApp.deckNames().map(p=>p.name)")
    assert [t.rstrip(" *") for t in _tabs(pg)] == ["Methods", "Results"]


def test_open_finds_as_you_type_over_file_control(page):
    # with Open's picker over File control, keys must not all go to the
    # page, or its Find box takes nothing
    pg = page
    _on_page(pg)
    pg.evaluate("document.getElementById('fc-open').click()")
    pg.wait_for_function("!!document.getElementById('bp-find')",
                         timeout=5000)
    time.sleep(0.3)
    pg.keyboard.type("sea", delay=0)
    time.sleep(0.3)
    assert pg.evaluate("document.getElementById('bp-find').value") == "sea"
    shown = pg.evaluate("""()=>[...document.querySelectorAll(
      '#bp-list .bp-row')].filter(r=>!r.hidden).map(r=>r.dataset.name)""")
    assert shown == ["sea-ice"], shown
    # each way in says what it does
    click(pg, "#bp-list .bp-row", 0, "sea-ice")
    for sel, says in (("#bp-copy", "Copy into project"),
                      ("#bp-move", "Move into project")):
        assert pg.evaluate(f"document.querySelector('{sel}').textContent"
                           ".trim()") == says, sel
