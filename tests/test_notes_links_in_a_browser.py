"""Links between notes, in a real Chromium.

On a notes page of forty-five notes in a project with a second notes page:
[[ in a note's text opens a list of notes that narrows as you type, the
project's other notes page's with them; Enter links the one picked, a name no
note has is made, and [[Name]] typed whole links or makes it. A link goes by
the note's id, so it says the note's new name once the note is renamed; a
press on it opens the note, with a way back. Ctrl+K and the ribbon's Link to
note start one, the ribbon's in the note being taken on the board, which
stays open. Paste in carries a link into a slide and Link in into a logbook,
where Ctrl and a press opens the note; a link pasted into a slide's text is
one too.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import INIT, ROOT, click, launch, ribbon_click, serve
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


def _library(path):
    cards = [{"id": f"k{i}", "title": t,
              "text": f"Words of {t.lower()}.", "made": 1000 + i,
              "at": 1000 + i} for i, t in enumerate(TITLES)]
    page = {"name": "post-doc - Notes", "kind": "notes", "cards": cards,
            "slides": [{"layout": "blank", "panes": []}]}
    reading = {"name": "post-doc - Reading", "kind": "notes", "cards": [
        {"id": "r1", "title": "Argo array design paper", "text": "Read it.",
         "made": 1, "at": 1}], "slides": [{"layout": "blank", "panes": []}]}
    talk = {"name": "sea-ice", "slides": [{"layout": "blank", "panes": [],
                                           "annots": []}]}
    log = {"name": "paper", "kind": "logbook", "page": "a4p",
           "flow": {"k": "text", "text": "Title\n\nSome words."},
           "slides": [{"layout": "blank", "panes": [], "annots": []}]}
    proj = {"name": "post-doc", "kind": "binder", "slides": [],
            "at": "sea-ice", "play": "one", "dirs": [], "files": [],
            "members": [{"deck": d, "own": 1} for d in (
                "sea-ice", "paper", "post-doc - Notes",
                "post-doc - Reading")]}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        page, reading, talk, log, proj]}), encoding="utf-8")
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


def _note(pg, nid, page="post-doc - Notes"):
    return [n for n in pg.evaluate("p => SemApp.notesOf(p)", page)
            if n["id"] == nid][0]


def _open(pg, nid):
    pg.evaluate("i => document.querySelector(`.jn-card[data-id=${i}] "
                ".jn-words`).click()", nid)
    time.sleep(.6)
    pg.evaluate("""() => {const b=document.querySelector('.jn-modal .jn-ed-body');
        b.focus();const s=getSelection();s.selectAllChildren(b);
        s.collapseToEnd();}""")


def _rows(pg):
    return pg.evaluate("[...document.querySelectorAll('.jn-ac .jn-ac-row')]"
                       ".map(b=>b.querySelector('.jn-ac-t').textContent)")


def test_double_brackets_link_a_note_by_its_id(pg):
    _open(pg, "k2")
    pg.keyboard.type(" See [[")
    time.sleep(.4)
    # the list: this page's notes and the project's other notes page's
    assert len(_rows(pg)) >= 40
    pg.keyboard.type("argo")
    time.sleep(.4)
    assert _rows(pg) == ["Argo floats", "Argo array design paper",
                         "Make the note “argo”"]
    assert pg.evaluate("document.querySelectorAll('.jn-ac .jn-ac-p').length"
                       ) == 1      # the other page says which it is
    # Escape is the list's: the note stays open
    pg.keyboard.press("Escape")
    time.sleep(.2)
    assert not pg.evaluate("!!document.querySelector('.jn-ac')")
    assert pg.evaluate("!!document.querySelector('.jn-modal')")
    pg.keyboard.type(" f")       # typing goes on opens it again
    time.sleep(.3)
    assert _rows(pg)[0] == "Argo floats"
    pg.keyboard.press("Enter")
    time.sleep(.4)
    a = pg.evaluate("""() => {const a=document.querySelector(
        '.jn-modal .jn-ed-body a[data-jn]');
        return [a.dataset.jn,a.textContent,a.contentEditable];}""")
    assert a == ["k9", "Argo floats", "false"]
    # a name no note has: offered as a new note, and made
    pg.keyboard.type("and [[Seaweed lore")
    time.sleep(.4)
    assert _rows(pg)[-1] == "Make the note “Seaweed lore”"
    pg.keyboard.press("ArrowUp")     # the last row from the first
    pg.keyboard.press("Enter")
    time.sleep(.5)
    # [[Name]] typed whole: the note of that name, any case
    pg.keyboard.type("and [[data SOURCES]] too")
    time.sleep(.5)
    pg.keyboard.press("Escape")
    time.sleep(.7)
    n = _note(pg, "k2")
    made = [x for x in pg.evaluate("SemApp.notesOf('post-doc - Notes')")
            if x["title"] == "Seaweed lore"]
    assert len(made) == 1
    assert 'data-jn="k9"' in n["html"] and 'data-jn="k7"' in n["html"]
    assert f'data-jn="{made[0]["id"]}"' in n["html"]
    assert "See Argo floats and Seaweed lore and Data sources too" \
        in n["text"].replace("\xa0", " ").replace("  ", " ")
    assert pg.evaluate("SemApp.notesLinksOf('k2')") == [
        "k9", made[0]["id"], "k7"]
    # renamed, the note's links say its new name
    pg.evaluate("SemApp.notesDo('post-doc - Notes',[{k:'set',ids:['k9'],"
                "f:{title:'Argo float array',at:Date.now()}}])")
    time.sleep(.6)
    card = ".jn-card[data-id=k2] a[data-jn=k9]"
    assert pg.evaluate(f"document.querySelector('{card}').textContent"
                       ) == "Argo float array"
    # a press on it opens that note
    click(pg, card)
    time.sleep(.6)
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-title')"
                       ".value") == "Argo float array"
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # ...and from inside a note, with Back to the note it was in
    _open(pg, "k2")
    click(pg, ".jn-modal .jn-ed-body a[data-jn=k7]")
    time.sleep(.7)
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-title')"
                       ".value") == "Data sources"
    back = pg.evaluate("document.querySelector('.jn-ed-back .jn-btn')"
                       ".textContent")
    assert back == "Back to “Baseline period choice”"
    click(pg, ".jn-ed-back .jn-btn")
    time.sleep(.6)
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-title')"
                       ".value") == "Baseline period choice"
    assert not pg.evaluate("!!document.querySelector('.jn-ed-back')")
    pg.keyboard.press("Escape")
    time.sleep(.4)
    # a note deleted: its links say so, and open nothing
    pg.evaluate("SemApp.notesDo('post-doc - Notes',[{k:'del',ids:['k7']}])")
    time.sleep(.6)
    assert pg.evaluate("document.querySelector('.jn-card[data-id=k2] "
                       "a[data-jn=k7]').classList.contains('jn-nl-gone')")


def test_ctrl_k_and_the_ribbon_start_a_link(pg):
    _open(pg, "k3")
    # words highlighted are what the list looks for
    pg.keyboard.type(" methods")
    pg.keyboard.down("Shift")
    for _ in range(7):
        pg.keyboard.press("ArrowLeft")
    pg.keyboard.up("Shift")
    pg.keyboard.press("Control+k")
    time.sleep(.4)
    assert _rows(pg)[0] == "Methods section"
    pg.keyboard.press("Tab")
    time.sleep(.4)
    assert 'data-jn="k5"' in pg.evaluate(
        "document.querySelector('.jn-modal .jn-ed-body').innerHTML")
    # Insert's Link to note, in the note open (the note has no row of buttons
    # of its own; the ribbon over it can be pressed)
    click(pg, "#rbn-tab-images")
    ribbon_click(pg, "#jn-link")
    time.sleep(.3)
    assert len(_rows(pg)) > 10
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # on the ribbon: in the note being taken on the board, which stays open
    click(pg, ".jn-take-in")
    time.sleep(.4)
    pg.keyboard.type("Plan with ")
    time.sleep(.2)
    ribbon_click(pg, "#jn-link")
    time.sleep(.5)
    assert pg.evaluate("!!document.querySelector('.jn-take .jn-ed')")
    pg.keyboard.type("talk at")
    time.sleep(.3)
    assert _rows(pg)[0] == "Talk at EGU"
    pg.keyboard.press("Enter")
    time.sleep(.3)
    pg.keyboard.press("Escape")
    time.sleep(.7)
    n = pg.evaluate("SemApp.notesOf('post-doc - Notes')")[0]
    assert n["text"].startswith("Plan with Talk at EGU")
    assert 'data-jn="k6"' in n["html"]
    # and with nothing being written, a new note with the list open
    ribbon_click(pg, "#jn-link")
    time.sleep(.6)
    assert pg.evaluate("!!document.querySelector('.jn-take .jn-ed')")
    assert len(_rows(pg)) > 10
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    time.sleep(.4)


def test_a_link_in_a_slide_or_a_logbook_opens_the_note(pg):
    pg.evaluate("SemApp.notesDo('post-doc - Notes',[{k:'set',ids:['k4'],"
                "f:{text:'See Argo floats.',html:'<p>See <a data-jn=\"k9\">"
                "Argo floats</a>.</p>',at:Date.now()}}])")
    time.sleep(.4)
    pg.evaluate("SemApp.deckChoose('sea-ice')")
    time.sleep(1.5)
    pg.evaluate("SemApp.notesPutIn(['k4'],false)")
    time.sleep(.8)
    box = [a for a in pg.evaluate("SemApp.deckAnnots()")
           if "Argo" in a.get("text", "")][0]
    assert 'data-jn="k9"' in box["html"]
    sel = "#deck-stage .an-tx a[data-jn=k9]"
    # (the page's tooltips keep a title as data-tip)
    assert "Ctrl+click to open the note" in pg.evaluate(
        f"""(()=>{{const a=document.querySelector('{sel}');
        a.dispatchEvent(new MouseEvent('mouseover',{{bubbles:true}}));
        return a.title||a.dataset.tip;}})()""")
    pg.keyboard.down("Control")
    click(pg, sel)
    pg.keyboard.up("Control")
    time.sleep(.7)
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-title')"
                       ".value") == "Argo floats"
    pg.keyboard.press("Escape")
    time.sleep(.5)
    # Link in, in a logbook: the link in the note's paragraphs
    pg.evaluate("SemApp.deckChoose('paper')")
    time.sleep(1.5)
    at = pg.evaluate("""() => {const p=[...document.querySelectorAll(
      '.lb-live .lb-tx p')]
        .find(p=>p.textContent.includes('Some words'));
        const r=p.getBoundingClientRect();return [r.left+30,r.top+r.height/2];}""")
    pg.mouse.click(at[0], at[1])
    time.sleep(.4)
    pg.evaluate("SemApp.notesPutIn(['k4'],true)")
    time.sleep(1)
    sel = ".lb-live .lb-tx p[data-nt=k4] a[data-jn=k9]"
    assert pg.evaluate(f"!!document.querySelector('{sel}')")
    pg.evaluate(f"document.querySelector('{sel}').scrollIntoView("
                "{block:'center'})")
    time.sleep(.3)
    pg.keyboard.down("Control")
    click(pg, sel)
    pg.keyboard.up("Control")
    time.sleep(.7)
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-title')"
                       ".value") == "Argo floats"
    pg.keyboard.press("Escape")
    time.sleep(.4)
    # Copy link, in a note's More: the link on the clipboard
    pg.evaluate("SemApp.deckChoose('post-doc - Notes')")
    time.sleep(1.5)
    pg.evaluate("""() => {window.__clip=null;
      navigator.clipboard.write=function(items){window.__clip=items;
        return Promise.resolve();};}""")
    pg.evaluate("document.querySelector('.jn-card[data-id=k9]')"
                ".dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,"
                "clientX:600,clientY:300}))")
    time.sleep(.5)
    click(pg, ".jn-menu .vw-opt", text="Copy link")
    time.sleep(.4)
    assert pg.evaluate("""async () => [await (await window.__clip[0]
      .getType('text/html')).text(),await (await window.__clip[0]
      .getType('text/plain')).text()]""") == [
        '<p><a data-jn="k9">Argo floats</a></p>', "Argo floats"]
    assert "Copied a link to “Argo floats”" in pg.evaluate(
        "document.getElementById('deck-toast').textContent")
    # Copy link is in a note's More
    pg.evaluate("SemApp.deckChoose('post-doc - Notes')")
    time.sleep(1.5)
    pg.evaluate("document.querySelector('.jn-card[data-id=k1]')"
                ".dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,"
                "clientX:600,clientY:300}))")
    time.sleep(.5)
    assert "Copy link" in pg.evaluate(
        "[...document.querySelectorAll('.jn-menu .vw-opt')]"
        ".map(b=>b.textContent.trim())")
    pg.keyboard.press("Escape")
    time.sleep(.3)


def test_a_pasted_link_is_a_link_in_a_slides_words(pg):
    pg.evaluate("SemApp.deckChoose('sea-ice')")
    time.sleep(1.5)
    pg.evaluate("SemApp.notesPutIn(['k3'],false)")
    time.sleep(.8)
    # its words being written: a copied link pasted into them
    at = pg.evaluate("""() => {const e=[...document.querySelectorAll(
        '#deck-stage .an-item')].find(e=>e.textContent.includes('Reviewer'));
        const r=e.getBoundingClientRect();
        return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.dblclick(at[0], at[1])
    time.sleep(.5)
    paste = """(q) => {const t=document.querySelector(q);t.focus();
      const s=getSelection();s.selectAllChildren(t);s.collapseToEnd();
      const c=SemApp.notesLinkClip('k9'),d=new DataTransfer();
      d.setData('text/html',c.html);d.setData('text/plain',c.text);
      t.dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,
        bubbles:true,cancelable:true}));}"""
    # what Copy link puts on the clipboard
    assert pg.evaluate("SemApp.notesLinkClip('k9')") == {
        "html": '<p><a data-jn="k9">Argo floats</a></p>',
        "text": "Argo floats"}
    pg.evaluate(paste, '#deck-stage [contenteditable="true"]')
    time.sleep(.3)
    pg.keyboard.press("Escape")
    time.sleep(.6)
    texts = [a.get("html", "") for a in pg.evaluate("SemApp.deckAnnots()")]
    assert any('data-jn="k9"' in h for h in texts), texts
    # ...and into a note's words, where it is a link at the caret
    pg.evaluate("SemApp.deckChoose('post-doc - Notes')")
    time.sleep(1.5)
    _open(pg, "k5")
    pg.keyboard.type(" and ")
    pg.evaluate(paste, ".jn-modal .jn-ed-body")
    time.sleep(.3)
    pg.keyboard.type("too")
    time.sleep(.2)
    pg.keyboard.press("Escape")
    time.sleep(.6)
    n = _note(pg, "k5")
    assert n["text"].endswith("and Argo floats too"), n["text"]
    assert 'data-jn="k9"' in n["html"]
