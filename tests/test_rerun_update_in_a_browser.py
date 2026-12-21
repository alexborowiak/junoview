"""In a real browser, on the web build: a re-run notebook goes into the
same tab, and Home > Update offers its new figure beside the old one.

A notebook is opened from a file on this computer, its figure put on a
slide (Create slides), and the re-run copy (same file name, a figure drawn
in another colour) brought in each way: chosen again through + Open (the
browser's file input, which gives no file handle, so the question is
asked), read again through the file handle Chrome and Edge give (the picker
answered from the origin-private file system, so real
FileSystemFileHandles), opened on purpose in a new tab, dropped on the
slide editor, two re-runs chosen together, and a closed tab's re-run opened
from a download. Each time Home > Update > The whole presentation shows the
saved figure beside the new one, Use new version puts the new one on the
slide, and the deck's own staleness answer agrees afterwards. It also
checks what must not happen: another notebook with the same file name
compared with the slides, a file of another name put in the tab by Reload,
and a refused permission reported as a missing file.
Python runs in the page (Pyodide from its CDN): without it the tests skip.

Opt-in like the other browser suites: set ``JUNOVIEW_BROWSER_TESTS=1``
(tests/pwshim stands in for Playwright where it is not installed).
"""

from __future__ import annotations

import base64
import json
import os
import struct
import time
import zlib

import pytest

from decks_browser_helpers import launch, serve

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def _png(rgb: tuple[int, int, int]) -> str:
    """A small solid PNG, base64 -- no imaging library needed."""
    w = h = 24
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))

    def chunk(t: bytes, d: bytes) -> bytes:
        return (struct.pack(">I", len(d)) + t + d
                + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF))
    return base64.b64encode(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")).decode()


RED, BLUE = _png((220, 50, 50)), _png((50, 100, 200))
GREEN, PURPLE = _png((40, 180, 60)), _png((140, 40, 160))
GREY = _png((120, 120, 120))


def _nb(fig: str, n: int, title: str = "Sea ice extent",
        ids: tuple[str, str, str] = ("intro", "load", "extent"),
        note: str = "The September minimum.") -> str:
    return json.dumps({"nbformat": 4, "nbformat_minor": 5, "metadata": {},
                       "cells": [
        {"cell_type": "markdown", "id": ids[0], "metadata": {},
         "source": f"# {title}\n\n{note}"},
        {"cell_type": "code", "id": ids[1], "metadata": {},
         "execution_count": 1, "source": f"n = {n}\nprint(n)",
         "outputs": [{"output_type": "stream", "name": "stdout",
                      "text": f"{n}\n"}]},
        {"cell_type": "code", "id": ids[2], "metadata": {},
         "execution_count": 2, "source": "plt.plot(extent)",
         "outputs": [{"output_type": "display_data", "metadata": {},
                      "data": {"image/png": fig,
                               "text/plain": "<Figure>"}}]}]})


V1, V2 = _nb(RED, 3), _nb(BLUE, 4)
# another notebook that only shares the file name
ELSEWHERE = _nb(GREY, 9, "Glacier mass balance", ("g1", "g2", "g3"))

# the browser's own picker, answered from the origin-private file system:
# real FileSystemFileHandles (getFile, isSameEntry, permissions)
OPFS = """
window.__jvPick=[];
window.__jvAt=async function(path,create){
  let d=await navigator.storage.getDirectory();
  const bits=path.split('/'),name=bits.pop();
  for(const b of bits) d=await d.getDirectoryHandle(b,{create:!!create});
  return d.getFileHandle(name,{create:!!create});
};
window.showOpenFilePicker=async function(){
  const hs=[];
  for(const n of window.__jvPick) hs.push(await window.__jvAt(n));
  return hs;
};
window.__jvWrite=async function(path,text){
  const h=await window.__jvAt(path,true);
  const w=await h.createWritable();await w.write(text);await w.close();
  return true;
};
"""
# Firefox and Safari: no picker that gives handles, so the file input
NO_PICKER = ("try{delete Window.prototype.showOpenFilePicker;}catch(e){}"
             "try{delete window.showOpenFilePicker;}catch(e){}")

FIG = ("(()=>{const i=document.querySelector('.nbshell:not([hidden]) "
       ".card[data-kind=\"figure\"] .cardbody img');"
       "return i?(i.getAttribute('data-jvsrc')||i.src):'';})()")
FIG_OF = ("(s)=>{const sh=SemApp.shells[s];const i=sh&&sh.el&&"
          "sh.el.querySelector('.card[data-kind=\"figure\"] .cardbody img');"
          "return i?(i.getAttribute('data-jvsrc')||i.src):'';}")
SLIDE = ("(()=>{const i=document.querySelector('#deck-stage .an-item img');"
         "return i?i.src:'';})()")
ASK_UP = ("(()=>{const d=document.getElementById('ask-dlg');"
          "return !!d&&!d.hidden;})()")
ASK = """(()=>{const t=id=>{const e=document.getElementById(id);
  return e&&!e.hidden?e.textContent.trim():null;};
  return {title:t('ask-t'),ok:t('ask-ok'),alt:t('ask-alt'),
    cancel:t('ask-cancel'),what:t('ask-what'),
    icons:document.querySelectorAll('#ask-ok svg,#ask-alt svg').length};})()"""
TOAST = "document.getElementById('doc-toast').textContent"
DTOAST = "document.getElementById('deck-toast').textContent"
REVIEW = """(()=>{const d=document.querySelector('dialog.fig-review[open]');
  return {sub:d.querySelector('.fig-review-sub').textContent,
    labels:[...d.querySelectorAll('.fig-review-label')].map(
      x=>x.textContent),
    imgs:[...d.querySelectorAll('.fig-review-frame img')].map(
      i=>i.src)};})()"""
# every figure ref on the deck, and what the deck's own staleness answer
# says of them (the badge, Source freshness, Take the notebook's version)
REFS = """(()=>window.SemDeckStaleFigures?SemDeckStaleFigures().map(
  p=>p.st+' '+p.ref):null)()"""


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    from junoview.web import build_web
    out = tmp_path_factory.mktemp("site")
    build_web(out)
    # a notebook read from a link (the site serves it), as junoview.com's
    # example or a GitHub link is
    (out / "links").mkdir()
    (out / "links" / "sea_ice.ipynb").write_text(V1, encoding="utf-8")
    # a second link, so the first can be a tab not in front
    (out / "links" / "other.ipynb").write_text(_nb(GREEN, 7, "Other"),
                                               encoding="utf-8")
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    root = tmp_path_factory.mktemp("nbs")
    for sub, text in (("v1", V1), ("v2", V2)):
        (root / sub).mkdir()
        (root / sub / "sea_ice.ipynb").write_text(text, encoding="utf-8")
    (root / "v1" / "other.ipynb").write_text(_nb(GREEN, 7, "Other"),
                                             encoding="utf-8")
    (root / "v2" / "other.ipynb").write_text(_nb(PURPLE, 8, "Other"),
                                             encoding="utf-8")
    # another notebook with the same file name and title, but other cells
    (root / "twin").mkdir()
    (root / "twin" / "sea_ice.ipynb").write_text(
        _nb(GREEN, 5, "Sea ice extent", ("x1", "x2", "x3")),
        encoding="utf-8")
    (root / "elsewhere").mkdir()
    (root / "elsewhere" / "sea_ice.ipynb").write_text(ELSEWHERE,
                                                      encoding="utf-8")
    # the first run with its note reworded too: both placed cards change
    (root / "v1b").mkdir()
    (root / "v1b" / "sea_ice.ipynb").write_text(
        _nb(RED, 3, note="The March maximum."), encoding="utf-8")
    (root / "dl").mkdir()
    (root / "dl" / "sea_ice (1).ipynb").write_text(V2, encoding="utf-8")
    # Firefox numbers a download with no space
    (root / "ff").mkdir()
    (root / "ff" / "sea_ice(1).ipynb").write_text(V2, encoding="utf-8")
    # the first run saved an hour before the re-run: the files' saved times
    # decide which tab holds the newer version, not which tab was opened
    # last
    then, now = time.time() - 3600, time.time()
    for p in root.rglob("*.ipynb"):
        t = then if p.parent.name == "v1" else now
        os.utime(p, (t, t))
    return root


@pytest.fixture
def session(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")

    def start(init: str):
        ctx = browser.new_context(viewport={"width": 1366, "height": 800})
        # no service worker, no tours
        ctx.add_init_script(
            "try{delete Navigator.prototype.serviceWorker;}catch(e){}"
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');}catch(e){}"
            + init)
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(site, wait_until="load")
        page.wait_for_function("window.SemApp&&SemApp.openPop",
                               timeout=60000)
        return page, errors
    yield start
    browser.close()
    pw.stop()


def _from_this_computer(page, paths=None, name=None):
    """+ Open > Notebooks > From this computer"""
    page.evaluate("SemApp.openPop(null,'nb')")
    page.wait_for_function("!document.getElementById('open-pop').hidden")
    if name:
        page.evaluate("(n)=>{window.__jvPick=[n];}", name)
        page.click("#op-nb-file")
        return
    with page.expect_file_chooser() as fc:
        page.click("#op-nb-file")
    fc.value.set_files([str(p) for p in paths])


def _shows(page, b64: str, timeout=60000):
    page.wait_for_function(f"({FIG}).indexOf({json.dumps(b64)})>=0",
                           timeout=timeout)


def _tab_shows(page, stem: str, b64: str, timeout=60000):
    page.wait_for_function(
        f"({FIG_OF})({json.dumps(stem)}).indexOf({json.dumps(b64)})>=0",
        timeout=timeout)


def _python(page):
    # Python first (Pyodide, from its CDN): without it, nothing to test
    page.evaluate("window.semPy.start();semPy.ready.then(function(){"
                  "window.__jvPy=1;})")
    try:
        page.wait_for_function("window.__jvPy===1", timeout=240000)
    except Exception as e:      # noqa: BLE001 -- no CDN here
        pytest.skip(f"Python did not start in the page: {e}")


def _first_open(page, path=None, name=None):
    _python(page)
    _from_this_computer(page, [path] if path else None, name)
    _shows(page, RED)
    assert page.evaluate("SemApp.order.slice()") == ["sea_ice"]


def _ask(page, timeout=30000) -> dict:
    page.wait_for_function(ASK_UP, timeout=timeout)
    return page.evaluate(ASK)


def _slides(page) -> str:
    """Create slides, in the notebook's own ribbon -- the figure stays
    linked -- then back to the notebook."""
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckState==='function'",
                           timeout=60000)
    page.click("#doc-autoslides")
    page.click("#auto-slides-create")
    page.wait_for_function("SemApp.deckNames().length===1", timeout=30000)
    name = page.evaluate("SemApp.deckNames()[0].name")
    time.sleep(1)
    if page.evaluate("!!SemApp.deckState()"):
        page.evaluate("SemApp.deckClose()")
        time.sleep(0.8)
    return name


def _editor(page, deck: str):
    if not page.evaluate("!!SemApp.deckState()"):
        page.evaluate("(n)=>SemApp.deckChoose(n)", deck)
        page.wait_for_selector("#hm-update", timeout=30000)
        time.sleep(1.2)


def _update(page, deck: str, which="The whole presentation"):
    """Home > Update > The whole presentation, in the slide editor. A file
    of one slide has the one row, Every figure and picture."""
    _editor(page, deck)
    if page.evaluate("document.querySelectorAll('#film-list .film-row')"
                     ".length") == 1:
        which = "Every figure and picture"
    page.evaluate("document.getElementById('deck-toast').textContent=''")
    page.click("#hm-update")
    page.locator("#hm-upd-menu button", has_text=which).click()


def _review(page, old=RED, new=BLUE) -> dict:
    page.wait_for_selector("dialog.fig-review[open]", timeout=30000)
    got = page.evaluate(REVIEW)
    # the deck's copy on the left, the notebook's new figure on the right
    assert old in got["imgs"][0] and new in got["imgs"][1], got["labels"]
    # one figure changed: the unchanged note is not offered
    assert len(got["labels"]) == 1, got["labels"]
    page.locator("dialog.fig-review[open] button.primary",
                 has_text="Use new version").click()
    page.wait_for_function(f"({SLIDE}).indexOf({json.dumps(new)})>=0",
                           timeout=15000)
    return got


def _said(page, text: str, timeout=15000) -> str:
    page.wait_for_function(f"({DTOAST}).indexOf({json.dumps(text)})>=0",
                           timeout=timeout)
    return page.evaluate(DTOAST)


def test_the_rerun_chosen_again_goes_into_the_same_tab(session, files):
    v1, v2 = files / "v1" / "sea_ice.ipynb", files / "v2" / "sea_ice.ipynb"
    page, errors = session(NO_PICKER)
    _first_open(page, path=v1)
    # Info > Reload is there for a notebook opened from this computer
    page.click(".rf-info")
    rel = page.evaluate("""(()=>{const b=document.querySelector(
      '.rf-panel:not([hidden]) .rf-reload');
      return b&&!b.hidden&&b.getBoundingClientRect().width>0;})()""")
    assert rel
    page.click(".rf-info")
    deck = _slides(page)
    # the re-run, chosen again: the question names what is open, and
    # where; Replace first, words plus icons
    _from_this_computer(page, [v2])
    q = _ask(page)
    assert {k: q[k] for k in ("title", "ok", "alt", "cancel")} == {
        "title": "sea_ice.ipynb is open in the tab sea_ice",
        "ok": "Replace the open notebook", "alt": "Open in a new tab",
        "cancel": "Cancel"}
    assert q["what"].startswith("You chose sea_ice.ipynb.")
    assert q["icons"] == 2
    page.click("#ask-ok")
    _shows(page, BLUE)
    # the same tab, no sea_ice-2, and what changed said
    assert page.evaluate("SemApp.order.slice()") == ["sea_ice"]
    assert page.evaluate(TOAST).startswith(
        "Reloaded sea_ice.ipynb: 1 figure changed")
    _update(page, deck)
    got = _review(page)
    assert got["labels"] == ["Slide 1, sea_ice, cell:extent"]
    # pressed again, nothing is left -- and it does not claim the file
    # was read: this browser kept no handle to read it with
    time.sleep(1)
    _update(page, deck)
    said = _said(page, "as Junoview last read the file")
    assert said.startswith("Every figure on the presentation matches "
                           "sea_ice.ipynb as Junoview last read")
    assert ("To compare with a re-run, press Info › Reload in the tab "
            "sea_ice and choose sea_ice.ipynb, then Update") in said
    assert page.evaluate(REFS) == []
    # Info > Reload asks for the file by name, and puts it in the tab
    page.evaluate("SemApp.deckClose()")
    time.sleep(0.8)
    page.click(".rf-info")
    page.click(".rf-panel:not([hidden]) .rf-reload")
    q = _ask(page)
    assert q["title"] == "Reload sea_ice.ipynb"
    assert q["ok"] == "Choose sea_ice.ipynb"
    with page.expect_file_chooser() as fc:
        page.click("#ask-ok")
    fc.value.set_files(str(v1))
    _shows(page, RED)
    assert page.evaluate("SemApp.order.slice()") == ["sea_ice"]
    assert page.evaluate(TOAST).startswith(
        "Reloaded sea_ice.ipynb: 1 figure changed")
    # ...and a file of another name chosen there is not put in the tab
    # without asking (the review: one wrong click relinked the slides)
    page.click(".rf-info")
    page.click(".rf-panel:not([hidden]) .rf-reload")
    _ask(page)
    with page.expect_file_chooser() as fc:
        page.click("#ask-ok")
    fc.value.set_files(str(files / "v1" / "other.ipynb"))
    q = _ask(page)
    assert q["title"] == "other.ipynb is not sea_ice.ipynb"
    assert q["ok"] == "Open other.ipynb in a new tab"
    assert q["alt"] == "Put other.ipynb in the tab sea_ice"
    page.click("#ask-ok")
    page.wait_for_function("SemApp.order.length===2", timeout=60000)
    assert page.evaluate("SemApp.order.slice()") == ["sea_ice", "other"]
    _tab_shows(page, "sea_ice", RED)
    assert page.evaluate("SemApp.shells.sea_ice.local.name") \
        == "sea_ice.ipynb"
    # Firefox's download name, "sea_ice(1).ipynb", is the same notebook:
    # it goes in with nothing asked
    page.evaluate("SemApp.activate('sea_ice')")
    time.sleep(0.5)
    page.click(".rf-info")
    page.click(".rf-panel:not([hidden]) .rf-reload")
    _ask(page)
    with page.expect_file_chooser() as fc:
        page.click("#ask-ok")
    fc.value.set_files(str(files / "ff" / "sea_ice(1).ipynb"))
    _tab_shows(page, "sea_ice", BLUE)
    assert not page.evaluate(ASK_UP)
    assert page.evaluate(TOAST).startswith(
        "Reloaded sea_ice.ipynb from the file sea_ice(1).ipynb: 1 figure "
        "changed")
    assert page.evaluate("SemApp.order.slice()") == ["sea_ice", "other"]
    assert errors == []


def test_update_reads_the_file_again_through_its_handle(session):
    page, errors = session(OPFS)
    page.evaluate("(t)=>window.__jvWrite('sea_ice.ipynb',t)", V1)
    _first_open(page, name="sea_ice.ipynb")
    assert page.evaluate("!!SemApp.shells.sea_ice.local.handle")
    deck = _slides(page)
    # re-run: the file on disk changes, and nothing is opened or reloaded
    page.evaluate("(t)=>window.__jvWrite('sea_ice.ipynb',t)", V2)
    _update(page, deck)
    _review(page)
    assert page.evaluate("SemApp.order.slice()") == ["sea_ice"]
    assert page.evaluate(REFS) == []
    # the same file chosen again: the browser says it is the same file,
    # so it goes into the tab with nothing asked
    page.evaluate("SemApp.deckClose()")
    time.sleep(0.8)
    page.evaluate("(t)=>window.__jvWrite('sea_ice.ipynb',t)", V1)
    _from_this_computer(page, name="sea_ice.ipynb")
    _shows(page, RED)
    assert not page.evaluate(ASK_UP)
    assert page.evaluate("SemApp.order.slice()") == ["sea_ice"]
    # a file of the very same name from another folder: the handles say
    # it is another file, so the question puts Open in a new tab first
    # (the review: Replace was the default even then)
    page.evaluate("(t)=>window.__jvWrite('elsewhere/sea_ice.ipynb',t)",
                  ELSEWHERE)
    _from_this_computer(page, name="elsewhere/sea_ice.ipynb")
    q = _ask(page)
    assert (q["ok"], q["alt"]) == ("Open in a new tab",
                                   "Replace the open notebook")
    assert ("You chose sea_ice.ipynb from another folder: the tab sea_ice "
            "holds a different file of the same name") in q["what"]
    page.click("#ask-cancel")
    assert page.evaluate("SemApp.order.slice()") == ["sea_ice"]
    # and Info > Reload reads it through the handle, asking nothing
    page.evaluate("(t)=>window.__jvWrite('sea_ice.ipynb',t)", V2)
    page.click(".rf-info")
    page.click(".rf-panel:not([hidden]) .rf-reload")
    _shows(page, BLUE)
    assert not page.evaluate(ASK_UP)
    assert page.evaluate(TOAST).startswith(
        "Reloaded sea_ice.ipynb: 1 figure changed")
    # unchanged since: said without "it"
    page.click(".rf-info")
    page.click(".rf-panel:not([hidden]) .rf-reload")
    page.wait_for_function(f"({TOAST}).indexOf('Already up to date')>=0")
    assert page.evaluate(TOAST) == (
        "Already up to date: sea_ice.ipynb has not changed since Junoview "
        "last read the file")
    # reading refused (the browser's prompt answered no): the handle is
    # kept, and the question says so -- not "moved or deleted"
    page.evaluate("""(t)=>{
      FileSystemHandle.prototype.queryPermission=async()=>'prompt';
      FileSystemHandle.prototype.requestPermission=async()=>'denied';
      return window.__jvWrite('sea_ice.ipynb',t);}""", V1)
    page.click(".rf-info")
    page.click(".rf-panel:not([hidden]) .rf-reload")
    q = _ask(page)
    assert q["title"] == "Reading sea_ice.ipynb was not allowed"
    # the button names the file and the action ("Try
    # again" named neither)
    assert (q["ok"], q["alt"]) == ("Read sea_ice.ipynb again",
                                   "Choose sea_ice.ipynb")
    assert "moved" not in q["what"]
    page.click("#ask-cancel")
    assert page.evaluate("!!SemApp.shells.sea_ice.local.handle")
    # allowed this time: Try again reads the file through the same handle
    page.click(".rf-info")
    page.click(".rf-panel:not([hidden]) .rf-reload")
    _ask(page)
    page.evaluate("FileSystemHandle.prototype.requestPermission="
                  "async()=>'granted'")
    page.click("#ask-ok")
    _shows(page, RED)
    # a download of the re-run put in the tab: the tab keeps its name, the
    # handle reads the download, and "Already up to date" names the file it
    # read, not the tab's name
    page.evaluate("(t)=>window.__jvWrite('dl/sea_ice (1).ipynb',t)", V2)
    _from_this_computer(page, name="dl/sea_ice (1).ipynb")
    q = _ask(page)
    assert q["ok"] == "Replace the open notebook"
    page.click("#ask-ok")
    _shows(page, BLUE)
    assert page.evaluate("SemApp.shells.sea_ice.local.name") \
        == "sea_ice.ipynb"
    page.click(".rf-info")
    page.click(".rf-panel:not([hidden]) .rf-reload")
    page.wait_for_function(f"({TOAST}).indexOf('Already up to date')>=0")
    assert page.evaluate(TOAST) == (
        "Already up to date: sea_ice (1).ipynb (the file in the tab "
        "sea_ice) has not changed since Junoview last read the file")
    assert errors == []


def test_a_new_tab_of_the_same_notebook_is_compared_and_followed(
        session, files):
    v1, v2 = files / "v1" / "sea_ice.ipynb", files / "v2" / "sea_ice.ipynb"
    page, errors = session(NO_PICKER)
    _first_open(page, path=v1)
    deck = _slides(page)
    _from_this_computer(page, [v2])
    _ask(page)
    page.click("#ask-alt")      # Open in a new tab
    page.wait_for_function("SemApp.order.length===2", timeout=60000)
    assert page.evaluate("SemApp.order.slice()") == ["sea_ice", "sea_ice-2"]
    # the same title and cells: a tab of the same notebook, and said --
    # with the tab Update compares with, and why ("the
    # tab holding the newer version" was the tab opened last)
    assert page.evaluate("SemApp.shells['sea_ice-2'].copyOf") == "sea_ice"
    assert page.evaluate(TOAST) == (
        "sea_ice.ipynb is open in the new tab sea_ice-2. Both hold the "
        "same notebook, so Home › Update compares the slides with the tab "
        "sea_ice-2, whose file was saved last")
    # every door reads the newest tab at once: the badge calls the figure
    # out of date before Update, and a live link shows the re-run
    _editor(page, deck)
    assert page.evaluate(REFS) == ["stale sea_ice::cell:extent"]
    page.click("#hm-images")
    page.wait_for_selector("#imgpane .img-row", timeout=15000)
    page.locator("#imgpane .img-act", has_text="Kept").first.click()
    page.wait_for_function(f"({SLIDE}).indexOf({json.dumps(BLUE)})>=0",
                           timeout=15000)
    _update(page, deck)
    got = _review(page)
    # the review and the sentence after it name the tab compared with
    assert got["labels"] == ["Slide 1, sea_ice-2, cell:extent"]
    assert ("The new version is from the tab sea_ice-2, the newest of the "
            "2 tabs of sea_ice.ipynb.") in got["sub"]
    _said(page, "Compared with the tab sea_ice-2, the newest of the 2 tabs "
          "of sea_ice.ipynb")
    # After Update the deck agrees: the badge reads the tab Update read, so
    # the figure taken is not called out of date and its one-click fix does
    # not put the old figure back. The figure keeps naming the notebook's
    # own tab ("sea_ice-2" is only this session's name), and its live link,
    # kept under that name, is still on.
    time.sleep(0.5)
    assert page.evaluate(REFS) == []
    refs = page.evaluate("SemDeckFigureRefs()")
    assert refs and all(r.startswith("sea_ice::") for r in refs), refs
    page.wait_for_selector("#imgpane .img-row", timeout=15000)
    assert page.locator("#imgpane .img-act", has_text="Live link").count() \
        >= 1
    # ...and Update again, this slide only, has nothing to offer
    _update(page, deck, "Just this slide")
    _said(page, "matches")
    assert not page.evaluate(
        "!!document.querySelector('dialog.fig-review[open]')")
    assert errors == []


def test_a_rerun_beside_a_link_stays_the_newest_after_the_link_wakes(
        session, files, site):
    """Of a link's tab and a tab from this computer, the one mounted last is
    not automatically the newest, because only link tabs sleep and waking a
    stale link tab would make it the newest again. A file from this computer
    comes before a link unless the link, read again, shows changed
    figures."""
    page, errors = session(NO_PICKER)
    _python(page)
    page.evaluate("SemApp.openPop(null,'nb')")
    page.wait_for_function("!document.getElementById('open-pop').hidden")
    page.fill("#op-nb-in", site.rstrip("/") + "/links/sea_ice.ipynb")
    page.evaluate("document.getElementById('op-nb-form').requestSubmit()")
    _shows(page, RED)
    assert page.evaluate("SemApp.order.slice()") == ["sea_ice"]
    assert page.evaluate("/^https?:/.test(SemApp.shells.sea_ice.path)")
    deck = _slides(page)
    # the re-run, chosen from this computer: Open in a new tab comes
    # first beside a link's tab
    _from_this_computer(page, [files / "v2" / "sea_ice.ipynb"])
    q = _ask(page)
    assert q["ok"] == "Open in a new tab"
    page.click("#ask-ok")
    page.wait_for_function("SemApp.order.length===2", timeout=60000)
    assert page.evaluate("SemApp.shells['sea_ice-2'].copyOf") == "sea_ice"
    assert page.evaluate(TOAST).endswith(
        "compares the slides with the tab sea_ice-2, which holds the file "
        "from this computer, not the link")
    # the link's tab sleeps, and is woken: mounted after everything else,
    # the same figures -- not a newer version
    assert page.evaluate("SemApp.napShell('sea_ice')")
    page.evaluate("SemApp.activate('sea_ice')")
    page.wait_for_function("SemApp.shells.sea_ice&&!SemApp.shells.sea_ice"
                           ".asleep", timeout=60000)
    _tab_shows(page, "sea_ice", RED)
    assert page.evaluate("SemApp.shells.sea_ice.openedAt<"
                         "SemApp.shells['sea_ice-2'].openedAt")
    assert not page.evaluate("SemApp.shells.sea_ice.chgAt||0")
    _update(page, deck)
    got = _review(page)
    assert got["labels"] == ["Slide 1, sea_ice-2, cell:extent"]
    assert ("The new version is from the tab sea_ice-2, which holds "
            "sea_ice.ipynb from this computer, not the tab that reads a "
            "link.") in got["sub"]
    said = _said(page, "Compared with the tab sea_ice-2")
    assert ("Compared with the tab sea_ice-2, which holds sea_ice.ipynb "
            "from this computer, not the tab that reads a link") in said
    assert "newest" not in said
    time.sleep(0.5)
    assert page.evaluate(REFS) == []
    assert all(r.startswith("sea_ice::")
               for r in page.evaluate("SemDeckFigureRefs()"))
    assert errors == []


def test_a_deck_updated_from_a_second_tab_opens_tomorrow(session, files):
    """Update must not write the second tab's key ("sea_ice-2") into the
    figures. Build slides, open a re-run as a second copy, Update and
    accept, save, reload the page (a new session), open the notebook again
    under its plain name: every figure resolves and compares."""
    v1, v2 = files / "v1" / "sea_ice.ipynb", files / "v2" / "sea_ice.ipynb"
    page, errors = session(NO_PICKER)
    _first_open(page, path=v1)
    deck = _slides(page)
    _from_this_computer(page, [v2])
    _ask(page)
    page.click("#ask-alt")      # Open in a new tab
    page.wait_for_function("SemApp.order.length===2", timeout=60000)
    _update(page, deck)
    _review(page)
    _said(page, "Compared with the tab sea_ice-2")
    assert all(r.startswith("sea_ice::")
               for r in page.evaluate("SemDeckFigureRefs()"))
    # saved: the draft and the kept copies are written, then a new session
    page.evaluate("SemApp.deckClose()")
    time.sleep(2.5)
    page.reload(wait_until="load")
    page.wait_for_function("window.SemApp&&SemApp.openPop", timeout=60000)
    assert "sea_ice-2" not in page.evaluate("SemApp.order.slice()")
    _python(page)
    _from_this_computer(page, [v2])
    page.wait_for_function("SemApp.order.indexOf('sea_ice')>=0",
                           timeout=60000)
    _shows(page, BLUE)
    assert "sea_ice-2" not in page.evaluate("SemApp.order.slice()")
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckChoose==='function'",
                           timeout=60000)
    _editor(page, deck)
    refs = page.evaluate("SemDeckFigureRefs()")
    assert refs and all(r.startswith("sea_ice::") for r in refs), refs
    page.wait_for_function(f"({SLIDE}).indexOf({json.dumps(BLUE)})>=0",
                           timeout=15000)
    # every figure compared with the notebook open under its plain name
    _update(page, deck)
    said = _said(page, "as Junoview last read the file")
    assert said.startswith("Every figure on the presentation matches "
                           "sea_ice.ipynb as Junoview last read the "
                           "file."), said
    assert "not open" not in said and "no longer has" not in said
    # ...and compares: the first run put in the tab is out of date
    page.evaluate("SemApp.deckClose()")
    time.sleep(0.8)
    _from_this_computer(page, [v1])
    _ask(page)
    page.click("#ask-ok")       # Replace the open notebook
    _tab_shows(page, "sea_ice", RED)
    _editor(page, deck)
    page.wait_for_function(f"({REFS}).length===1", timeout=15000)
    assert page.evaluate(REFS) == ["stale sea_ice::cell:extent"]
    assert errors == []


def test_slides_made_in_a_second_tab_open_tomorrow(session, files):
    """Each figure keeps the file it was placed from. Slides created in the
    tab sea_ice-2 still resolve after a reload, once the notebook is opened
    again as plain "sea_ice": every figure resolves through the tab holding
    sea_ice.ipynb and compares, and the refresh toast names the file once,
    not "2 notebooks"."""
    v1, v2 = files / "v1" / "sea_ice.ipynb", files / "v2" / "sea_ice.ipynb"
    page, errors = session(NO_PICKER)
    _first_open(page, path=v1)
    _from_this_computer(page, [v2])
    _ask(page)
    page.click("#ask-alt")      # Open in a new tab
    page.wait_for_function("SemApp.order.length===2", timeout=60000)
    assert page.evaluate("SemApp.shells['sea_ice-2'].copyOf") == "sea_ice"
    page.evaluate("SemApp.activate('sea_ice-2')")
    time.sleep(0.5)
    _shows(page, BLUE)
    deck = _slides(page)
    # the slides show the re-run they were made from
    _editor(page, deck)
    page.wait_for_function(f"({SLIDE}).indexOf({json.dumps(BLUE)})>=0",
                           timeout=15000)
    assert page.evaluate(REFS) == []
    # saved, then a new session
    page.evaluate("SemApp.deckClose()")
    time.sleep(2.5)
    page.reload(wait_until="load")
    page.wait_for_function("window.SemApp&&SemApp.openPop", timeout=60000)
    page.wait_for_function(
        f"({TOAST}).indexOf('closed by the refresh')>=0",
        timeout=15000)
    # the message, and Open again beside it
    assert page.evaluate(TOAST) == (
        "sea_ice.ipynb, opened from this computer, was closed by the "
        "refreshOpen again")
    # the notebook not open yet: Update names the file to open, never the
    # key "sea_ice-2" (a key no session will give again)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckChoose==='function'",
                           timeout=60000)
    _update(page, deck)
    said = _said(page, "is not open")
    assert said == ("No figure on the presentation was compared with its "
                    "notebook. The notebook sea_ice.ipynb is not open: open "
                    "sea_ice.ipynb, then Update"), said
    page.evaluate("SemApp.deckClose()")
    time.sleep(0.8)
    _python(page)
    _from_this_computer(page, [v2])
    page.wait_for_function("SemApp.order.indexOf('sea_ice')>=0",
                           timeout=60000)
    _shows(page, BLUE)
    assert page.evaluate("SemApp.order.slice()") == ["sea_ice"]
    _editor(page, deck)
    page.wait_for_function(f"({SLIDE}).indexOf({json.dumps(BLUE)})>=0",
                           timeout=15000)
    # every figure compared with the notebook open under its plain name
    _update(page, deck)
    said = _said(page, "as Junoview last read the file")
    assert said.startswith("Every figure on the presentation matches "
                           "sea_ice.ipynb as Junoview last read the "
                           "file."), said
    assert "not open" not in said and "sea_ice-2" not in said \
        and "closed" not in said, said
    # ...and compares: the first run put in the tab is out of date, and
    # Update offers it, from the tab sea_ice
    page.evaluate("SemApp.deckClose()")
    time.sleep(0.8)
    _from_this_computer(page, [v1])
    _ask(page)
    page.click("#ask-ok")       # Replace the open notebook
    _tab_shows(page, "sea_ice", RED)
    _editor(page, deck)
    page.wait_for_function(f"({REFS}).length===1", timeout=15000)
    assert page.evaluate(REFS) == ["stale sea_ice-2::cell:extent"]
    _update(page, deck)
    got = _review(page, old=BLUE, new=RED)
    assert got["labels"] == ["Slide 1, sea_ice, cell:extent"]
    assert "sea_ice-2" not in got["sub"]
    assert errors == []


def test_update_reads_the_tab_whose_file_was_saved_since(session):
    """Update reads each tab's file time first, then picks the tab to
    compare. With the slides' tab A, a backup copy B of the same notebook
    opened later in a new tab, and then A re-run, Update must read A's
    re-run, not stop at the unchanged B."""
    page, errors = session(OPFS)
    page.evaluate("(t)=>window.__jvWrite('sea_ice.ipynb',t)", V1)
    _first_open(page, name="sea_ice.ipynb")
    deck = _slides(page)
    time.sleep(1.1)
    page.evaluate("(t)=>window.__jvWrite('backup/sea_ice.ipynb',t)", V1)
    _from_this_computer(page, name="backup/sea_ice.ipynb")
    q = _ask(page)
    assert q["ok"] == "Open in a new tab"      # another file, the same name
    page.click("#ask-ok")
    page.wait_for_function("SemApp.order.length===2", timeout=60000)
    assert page.evaluate("SemApp.shells['sea_ice-2'].copyOf") == "sea_ice"
    assert page.evaluate("SemApp.shells['sea_ice-2'].local.mod>"
                         "SemApp.shells.sea_ice.local.mod")
    # the slides' own file re-run, after the backup was read
    time.sleep(1.1)
    page.evaluate("(t)=>window.__jvWrite('sea_ice.ipynb',t)", V2)
    _update(page, deck)
    got = _review(page)
    assert got["labels"] == ["Slide 1, sea_ice, cell:extent"]
    _tab_shows(page, "sea_ice", BLUE)
    _tab_shows(page, "sea_ice-2", RED)
    said = _said(page, "Compared with the tab sea_ice")
    assert ("Compared with the tab sea_ice, the newest of the 2 tabs of "
            "sea_ice.ipynb") in said
    time.sleep(0.5)
    assert page.evaluate(REFS) == []
    assert errors == []


def test_a_question_asked_over_the_notebooks_comes_back(session, files):
    """A question asked while the notebook's question is up (a PowerPoint
    file's, from the same pick) must not drop the notebook's answer slot, or
    every file opened afterwards waits on it."""
    page, errors = session(NO_PICKER)
    _first_open(page, path=files / "v1" / "sea_ice.ipynb")
    _from_this_computer(page, [files / "v2" / "sea_ice.ipynb"])
    q = _ask(page)
    assert q["title"] == "sea_ice.ipynb is open in the tab sea_ice"
    page.evaluate("""window.SemAsk({yes:true,title:'Another question',
      what:'Asked over the notebook question.',ok:'OK'},
      function(v,why){window.__jvOther=(v===null?'no':'yes');})""")
    assert _ask(page)["title"] == "Another question"
    page.click("#ask-ok")
    page.wait_for_function("window.__jvOther==='yes'")
    # the notebook's question again, once the dialog is free
    page.wait_for_function(
        "(()=>{const t=document.getElementById('ask-t');const d="
        "document.getElementById('ask-dlg');return d&&!d.hidden&&t&&"
        "t.textContent==='sea_ice.ipynb is open in the tab sea_ice';})()",
        timeout=15000)
    page.click("#ask-ok")       # Replace the open notebook
    _tab_shows(page, "sea_ice", BLUE)
    # ...and the files after it still open
    _from_this_computer(page, [files / "v1" / "other.ipynb"])
    page.wait_for_function("SemApp.order.length===2", timeout=60000)
    assert page.evaluate("SemApp.order.slice()") == ["sea_ice", "other"]
    assert errors == []


def test_a_figure_refreshed_alone_uses_the_tab_update_uses(session, files):
    """A figure's own Refresh (Home > Update > Sources, the Images panel)
    reads the same tab as Home > Update, so both offer the same figure."""
    v1, v2 = files / "v1" / "sea_ice.ipynb", files / "v2" / "sea_ice.ipynb"
    page, errors = session(NO_PICKER)
    _first_open(page, path=v1)
    deck = _slides(page)
    _from_this_computer(page, [v2])
    _ask(page)
    page.click("#ask-alt")      # Open in a new tab
    page.wait_for_function("SemApp.order.length===2", timeout=60000)
    _editor(page, deck)
    page.click("#hm-images")
    page.wait_for_selector("#imgpane .img-row", timeout=15000)
    page.locator("#imgpane .img-act", has_text="Refresh").first.click()
    got = _review(page)
    assert got["labels"] == ["Slide 1, sea_ice-2, cell:extent"]
    _said(page, "Compared with the tab sea_ice-2")
    time.sleep(0.5)
    assert page.evaluate(REFS) == []
    # ...and Home > Update agrees: nothing left to offer
    _update(page, deck)
    _said(page, "matches")
    assert not page.evaluate(
        "!!document.querySelector('dialog.fig-review[open]')")
    assert errors == []


def test_another_notebook_of_the_same_name_is_left_alone(session, files):
    """A different notebook that only shares the file name, opened in a new
    tab, is not compared with the slides and its figures are not offered as
    replacements."""
    v1 = files / "v1" / "sea_ice.ipynb"
    page, errors = session(NO_PICKER)
    _first_open(page, path=v1)
    deck = _slides(page)
    _from_this_computer(page, [files / "elsewhere" / "sea_ice.ipynb"])
    _ask(page)
    page.click("#ask-alt")      # Open in a new tab
    page.wait_for_function("SemApp.order.length===2", timeout=60000)
    assert page.evaluate("SemApp.shells['sea_ice-2'].copyOf||''") == ""
    assert ("It is not the notebook in the tab sea_ice"
            in page.evaluate(TOAST))
    _update(page, deck)
    said = _said(page, "as Junoview last read the file")
    assert "sea_ice-2" not in said
    assert not page.evaluate(
        "!!document.querySelector('dialog.fig-review[open]')")
    assert errors == []


def test_two_reruns_chosen_together_each_get_their_question(
        session, files):
    """A second question must not take the first one's answer slot and
    silently drop the first notebook."""
    page, errors = session(NO_PICKER)
    _python(page)
    _from_this_computer(page, [files / "v1" / "sea_ice.ipynb",
                               files / "v1" / "other.ipynb"])
    page.wait_for_function("SemApp.order.length===2", timeout=60000)
    _from_this_computer(page, [files / "v2" / "sea_ice.ipynb",
                               files / "v2" / "other.ipynb"])
    first = _ask(page)
    page.click("#ask-ok")
    time.sleep(0.3)
    second = _ask(page)
    assert {first["title"], second["title"]} == {
        "sea_ice.ipynb is open in the tab sea_ice",
        "other.ipynb is open in the tab other"}
    page.click("#ask-ok")
    _tab_shows(page, "sea_ice", BLUE)
    _tab_shows(page, "other", PURPLE)
    assert sorted(page.evaluate("SemApp.order.slice()")) == [
        "other", "sea_ice"]
    assert errors == []


def test_a_drop_on_the_slide_editor_keeps_the_editor(session, files):
    """Replace from a drop on the slide editor keeps the editor open."""
    page, errors = session(NO_PICKER)
    _first_open(page, path=files / "v1" / "sea_ice.ipynb")
    deck = _slides(page)
    _editor(page, deck)
    page.evaluate("""(t)=>{const dt=new DataTransfer();
      dt.items.add(new File([t],'sea_ice.ipynb',
        {type:'application/x-ipynb+json'}));
      window.dispatchEvent(new DragEvent('drop',{dataTransfer:dt,
        bubbles:true,cancelable:true}));}""", V2)
    q = _ask(page)
    assert q["what"].startswith("You dropped sea_ice.ipynb.")
    page.click("#ask-ok")
    _tab_shows(page, "sea_ice", BLUE)
    time.sleep(0.8)
    assert page.evaluate("document.body.classList.contains('slide-editing')")
    assert page.evaluate("!!SemApp.deckState()")
    # ...and Update, pressed straight away, offers the new figure; its
    # answer is not hidden under the notebook's toast
    _update(page, deck)
    _review(page)
    assert page.evaluate("document.getElementById('doc-toast').hidden")
    assert errors == []


def test_a_closed_tab_is_answered_by_its_rerun_download(session, files):
    """With the slides' tab closed, Update does not say every figure matched
    its source. A re-run opened as "sea_ice (1).ipynb" gets a tab of its own
    that the slides read."""
    page, errors = session(NO_PICKER)
    _first_open(page, path=files / "v1" / "sea_ice.ipynb")
    deck = _slides(page)
    page.evaluate("SemApp.closeNotebook('sea_ice')")
    page.wait_for_function("SemApp.order.length===0")
    _update(page, deck)
    said = _said(page, "was compared")
    # named by its file, the tab being closed
    assert said == ("No figure on the presentation was compared with its "
                    "notebook. The notebook sea_ice.ipynb is not open: open "
                    "sea_ice.ipynb, then Update")
    page.evaluate("SemApp.deckClose()")
    time.sleep(0.8)
    _from_this_computer(page, [files / "dl" / "sea_ice (1).ipynb"])
    page.wait_for_function("SemApp.order.length===1", timeout=60000)
    st = page.evaluate("SemApp.order[0]")
    _update(page, deck)
    got = _review(page)
    assert got["labels"] == [f"Slide 1, {st}, cell:extent"]
    _said(page, f"The tab sea_ice is closed, so the slides were compared "
          f"with the tab {st}")
    time.sleep(0.5)
    assert page.evaluate(REFS) == []
    assert errors == []


# ---- Update says one thing one way, and compares only what it read --

# the Check pane's Figures out of date row: its badge and its scope line
FRESH = """(()=>{const r=[...document.querySelectorAll('#reviewpane .rv-cat')]
  .find(x=>x.querySelector('.rv-cat-nm').textContent==='Figures out of date');
  return r?{n:r.querySelector('.rv-cat-n').textContent,
    scope:r.querySelector('.rv-cat-scope').textContent}:null;})()"""
NOTE = ("document.querySelector('dialog.fig-review[open] .fig-review-note')"
        ".textContent")
CAPS = ("[...document.querySelectorAll('dialog.fig-review[open] "
        ".fig-review-cap')].map(x=>x.textContent)")


def _check_pane(page):
    """View › Check, in the slide editor (the Check pane)."""
    if page.evaluate("document.getElementById('reviewpane').hidden"):
        page.evaluate("document.getElementById('vw-check').click()")
    page.wait_for_function("!document.getElementById('reviewpane').hidden")
    return page.evaluate(FRESH)


def _source_freshness(page):
    """the Check pane's Figures out of date › Update figures"""
    _check_pane(page)
    page.evaluate("document.getElementById('deck-toast').textContent=''")
    page.locator("#reviewpane .rv-cat", has_text="Figures out of date") \
        .locator(".rv-cat-open").click()


def _refresh_one(page):
    """the Images panel's Refresh on the slides' figure"""
    if page.evaluate("document.getElementById('imgpane').hidden"):
        page.click("#hm-images")
    page.wait_for_selector("#imgpane .img-row", timeout=15000)
    page.evaluate("document.getElementById('deck-toast').textContent=''")
    page.locator("#imgpane .img-act", has_text="Refresh").first.click()


# the frames showing the deck's saved copy (marked, said in Object info,
# never a chip on the slide)
CHIPS = "document.querySelectorAll('#deck-stage .an-embedded').length"


def test_a_failed_read_of_the_tab_update_picked_is_said_and_kept(session):
    """When the files' times on disk pick the slides' own tab sea_ice and
    reading it fails (an .ipynb saved half-written), Update keeps that
    choice beyond the run. The badge, Source freshness's count and a
    figure's own Refresh then do not compare the figure with the backup copy
    sea_ice-2, and Source freshness does not read "clear"."""
    page, errors = session(OPFS)
    page.evaluate("(t)=>window.__jvWrite('sea_ice.ipynb',t)", V1)
    _first_open(page, name="sea_ice.ipynb")
    deck = _slides(page)
    time.sleep(1.1)
    page.evaluate("(t)=>window.__jvWrite('backup/sea_ice.ipynb',t)", V2)
    _from_this_computer(page, name="backup/sea_ice.ipynb")
    _ask(page)
    page.click("#ask-ok")                     # Open in a new tab
    page.wait_for_function("SemApp.order.length===2", timeout=60000)
    assert page.evaluate("SemApp.shells['sea_ice-2'].copyOf") == "sea_ice"
    # the slides' own file, saved since -- half-written
    time.sleep(1.1)
    page.evaluate("(t)=>window.__jvWrite('sea_ice.ipynb',t)",
                  V2[:len(V2) // 2])
    _update(page, deck)
    said = _said(page, "Could not read 1 source")
    assert said == ("Could not read 1 source: sea_ice.ipynb. No figure on "
                    "the presentation was compared with its notebook. Press "
                    "Info › Reload in the tab sea_ice to read sea_ice.ipynb "
                    "again, then Update"), said
    assert not page.evaluate(
        "!!document.querySelector('dialog.fig-review[open]')")
    # every door keeps Update's choice: nothing compared with the backup
    assert page.evaluate(REFS) == []
    # the Check pane says the source was not read -- not "clear", nor a
    # count from the backup
    got = _check_pane(page)
    assert got == {"n": "not read", "scope": "whole presentation. Could not "
                                             "read sea_ice.ipynb"}, got
    # ...and the figure's own Refresh, in Update's words
    _refresh_one(page)
    one = _said(page, "sea_ice.ipynb")
    assert one == ("This figure matches sea_ice.ipynb as Junoview last read "
                   "the file. Press Info › Reload in the tab sea_ice to read "
                   "sea_ice.ipynb again, then Update"), one
    assert not page.evaluate(
        "!!document.querySelector('dialog.fig-review[open]')")
    # ...and its own door says the same sentence as Home › Update
    _source_freshness(page)
    said2 = _said(page, "Could not read 1 source")
    assert said2 == said
    assert page.evaluate(FRESH)["n"] == "not read"
    # the file whole again: read, offered, and the row clear
    page.evaluate("(t)=>window.__jvWrite('sea_ice.ipynb',t)", V2)
    _source_freshness(page)
    _review(page)
    page.wait_for_function(f"({FRESH}).n==='clear'", timeout=15000)
    assert page.evaluate(FRESH)["scope"] == "whole presentation"
    assert errors == []


def test_an_update_from_an_unread_source_is_said_one_way(session):
    """With the notebook's file gone after the tab last read it, the review
    and the Update messages describe the copy as the one last read, not as
    "the source now". Home > Update and the Check pane word the update the
    same way, and the Check pane offers a "Put them back" button."""
    page, errors = session(OPFS)
    page.evaluate("(t)=>window.__jvWrite('sea_ice.ipynb',t)", V1)
    _first_open(page, name="sea_ice.ipynb")
    deck = _slides(page)
    # the re-run read into the tab (Info › Reload), then the file deleted
    page.evaluate("(t)=>window.__jvWrite('sea_ice.ipynb',t)", V2)
    page.click(".rf-info")
    page.click(".rf-panel:not([hidden]) .rf-reload")
    _shows(page, BLUE)
    page.evaluate("navigator.storage.getDirectory().then("
                  "d=>d.removeEntry('sea_ice.ipynb'))")
    want = ("Could not read 1 source: sea_ice.ipynb. 1 figure updated on the "
            "presentation from sea_ice.ipynb as Junoview last read the file. "
            "Press Info › Reload in the tab sea_ice to read sea_ice.ipynb "
            "again, then Update")
    # the Check pane's door
    _editor(page, deck)
    _source_freshness(page)
    page.wait_for_selector("dialog.fig-review[open]", timeout=30000)
    assert page.evaluate(NOTE) == (
        "Saved in the file is on the left; on the right, the notebook as "
        "Junoview last read sea_ice.ipynb. Position, size and crop stay "
        "unchanged.")
    assert page.evaluate(CAPS) == ["Saved in the file",
                                   "As Junoview last read sea_ice.ipynb"]
    _review(page)
    said = _said(page, "Could not read 1 source")
    btn = page.evaluate("document.querySelector('#deck-toast .toast-act')"
                        ".textContent")
    assert btn == "Put the old figures back"
    assert said == want + " " + btn, said
    assert page.evaluate(FRESH)["n"] == "not read"
    # the old figure back, and the open Check pane counts it again
    page.click("#deck-toast .toast-act")
    page.wait_for_function(f"({SLIDE}).indexOf({json.dumps(RED)})>=0",
                           timeout=15000)
    page.wait_for_function(f"({FRESH}).n==='1'", timeout=15000)
    # Home › Update's door: the same sentence, and the same way back
    _update(page, deck)
    page.wait_for_selector("dialog.fig-review[open]", timeout=30000)
    assert page.evaluate(NOTE).startswith(
        "Saved in the file is on the left; on the right, the notebook as "
        "Junoview last read sea_ice.ipynb.")
    _review(page)
    assert _said(page, "Could not read 1 source") == want + " " + btn
    page.click("#deck-toast .toast-act")
    page.wait_for_function(f"({SLIDE}).indexOf({json.dumps(RED)})>=0",
                           timeout=15000)
    page.wait_for_function(f"({FRESH}).n==='1'", timeout=15000)
    # a figure's own door (the Images panel's Refresh): the review says
    # what its right column is, and the sentence is Update's, for one
    # figure -- never "Re-read from the notebook", nor "Put it back"
    _refresh_one(page)
    page.wait_for_selector("dialog.fig-review[open]", timeout=30000)
    assert page.evaluate(NOTE) == (
        "Saved in the file is on the left; on the right, the notebook as "
        "Junoview last read sea_ice.ipynb. Position, size and crop stay "
        "unchanged.")
    assert page.evaluate(CAPS) == ["Saved in the file",
                                   "As Junoview last read sea_ice.ipynb"]
    _review(page)
    one = _said(page, "Junoview last read")
    assert one == ("Updated from sea_ice.ipynb as Junoview last read the "
                   "file — position, size and crop unchanged. Press Info › "
                   "Reload in the tab sea_ice to read sea_ice.ipynb again, "
                   "then Update Put the old figure back"), one
    page.click("#deck-toast .toast-act")
    page.wait_for_function(f"({SLIDE}).indexOf({json.dumps(RED)})>=0",
                           timeout=15000)
    assert _check_pane(page)["n"] == "1"
    assert errors == []


def test_an_unloaded_tabs_figures_are_not_called_a_match(session, site,
                                                          files):
    """When the slides' notebook was read from a link and its tab unloaded to
    save memory (Update does not read a link's tab again on the web, so it
    stays unloaded), Update must not say everything matches its source,
    because nothing was available to compare."""
    page, errors = session(NO_PICKER)
    _python(page)
    page.evaluate("SemApp.openPop(null,'nb')")
    page.wait_for_function("!document.getElementById('open-pop').hidden")
    page.fill("#op-nb-in", site.rstrip("/") + "/links/sea_ice.ipynb")
    page.evaluate("document.getElementById('op-nb-form').requestSubmit()")
    _shows(page, RED)
    deck = _slides(page)
    # another notebook in front, and the slides' tab unloaded
    _from_this_computer(page, [files / "v1" / "other.ipynb"])
    page.wait_for_function("SemApp.order.length===2", timeout=60000)
    page.wait_for_function("SemApp.active==='other'", timeout=30000)
    assert page.evaluate("SemApp.napShell('sea_ice')")
    _update(page, deck)
    said = _said(page, "unloaded")
    # Update does not wake a link's tab: still unloaded, and said so --
    # every placed card of the notebook (Create slides placed its note
    # and its figure)
    assert page.evaluate("SemApp.shells.sea_ice.asleep")
    assert said == ("No figure on the presentation was compared with its "
                    "notebook. The tab sea_ice is unloaded, so 2 figures "
                    "were not compared: open the tab sea_ice, then Update"), \
        said
    assert "already matches" not in said and "Everything" not in said
    # Source freshness says so too, never "clear"
    got = _check_pane(page)
    assert got == {"n": "not compared",
                   "scope": "whole presentation. The tab sea_ice is "
                            "unloaded"}, got
    # ...and the figure's own Refresh calls the tab unloaded, not "not open"
    _refresh_one(page)
    one = _said(page, "unloaded")
    assert one == ("The tab sea_ice is unloaded, so the figure was not "
                   "compared: open the tab sea_ice, then Update"), one
    # the tab opened again: compared, and in step
    page.evaluate("SemApp.deckClose()")
    time.sleep(0.8)
    page.evaluate("SemApp.activate('sea_ice')")
    page.wait_for_function("!SemApp.shells.sea_ice.asleep", timeout=60000)
    _tab_shows(page, "sea_ice", RED)
    _update(page, deck)
    said = _said(page, "already matches")
    assert said == "Everything on the presentation already matches its " \
                   "source", said
    assert _check_pane(page) == {"n": "clear", "scope": "whole presentation"}
    assert errors == []


@pytest.mark.parametrize("known", [True, False], ids=["cells-kept",
                                                       "cells-unknown"])
def test_a_tab_back_asleep_after_a_refresh_keeps_its_cells(session, site,
                                                            files, known):
    """A tab put back asleep by a refresh keeps its cells on its record, so
    nbAlike does not match it on its title alone. A different notebook with
    the same file name and title is not linked as the same notebook and
    Update does not compare the slides with it. A tab whose cells are not
    known is opened again before it is compared."""
    page, errors = session(NO_PICKER)
    _python(page)
    base = site.rstrip("/")
    for nm in ("sea_ice", "other"):
        page.evaluate("SemApp.openPop(null,'nb')")
        page.wait_for_function(
            "!document.getElementById('open-pop').hidden")
        page.fill("#op-nb-in", f"{base}/links/{nm}.ipynb")
        page.evaluate(
            "document.getElementById('op-nb-form').requestSubmit()")
        page.wait_for_function(
            f"SemApp.order.indexOf({json.dumps(nm)})>=0", timeout=60000)
    page.evaluate("SemApp.activate('other')")
    page.wait_for_function("SemApp.active==='other'", timeout=30000)
    # every tab not in front stays unloaded after the refresh
    page.evaluate("SemApp.napSetPrefs({mode:'all'})")
    time.sleep(1)
    page.reload(wait_until="load")
    page.wait_for_function("window.SemApp&&SemApp.openPop", timeout=60000)
    page.wait_for_function("SemApp.shells.sea_ice&&SemApp.shells.other",
                           timeout=60000)
    time.sleep(2)
    assert page.evaluate("!!SemApp.shells.sea_ice.asleep")
    if not known:
        # a record with no cells to tell the tabs apart by
        page.evaluate("delete SemApp.shells.sea_ice.napCells")
    _python(page)
    # another notebook named sea_ice.ipynb, titled "Sea ice extent" too,
    # with other cells: Open in a new tab (first, beside a link's tab)
    _from_this_computer(page, [files / "twin" / "sea_ice.ipynb"])
    q = _ask(page)
    assert q["ok"] == "Open in a new tab"
    page.click("#ask-ok")
    page.wait_for_function("SemApp.order.indexOf('sea_ice-2')>=0",
                           timeout=60000)
    page.wait_for_function(f"({TOAST}).indexOf('sea_ice-2')>=0",
                           timeout=30000)
    assert not page.evaluate("SemApp.shells['sea_ice-2'].copyOf||''")
    assert page.evaluate("SemApp.shells['sea_ice-2'].notOf") == "sea_ice"
    assert ("It is not the notebook in the tab sea_ice"
            in page.evaluate(TOAST))
    if known:
        # told by the cells the refresh kept, with the tab left unloaded
        cells = page.evaluate("SemApp.shells.sea_ice.napCells||[]")
        assert "cell:intro" in cells and "cell:extent" in cells, cells
        assert page.evaluate("!!SemApp.shells.sea_ice.asleep")
    else:
        # opened again (behind) to be told by its cells
        assert not page.evaluate("SemApp.shells.sea_ice.asleep")
        assert page.evaluate("SemApp.active") == "sea_ice-2"
    assert errors == []


def test_yesterdays_second_tab_is_not_a_colleagues_notebook(session, files):
    """Slides made in the second tab sea_ice-2 of sea_ice.ipynb must not be
    compared with another notebook that later takes the key sea_ice-2 (the
    next session opens sea_ice.ipynb as sea_ice, then a different
    sea_ice.ipynb with other cells in a new tab). The figures' cells and
    kept title say which notebook they came from."""
    v1, v2 = files / "v1" / "sea_ice.ipynb", files / "v2" / "sea_ice.ipynb"
    page, errors = session(NO_PICKER)
    _first_open(page, path=v1)
    _from_this_computer(page, [v2])
    _ask(page)
    page.click("#ask-alt")      # Open in a new tab
    page.wait_for_function("SemApp.order.length===2", timeout=60000)
    page.evaluate("SemApp.activate('sea_ice-2')")
    time.sleep(0.5)
    _shows(page, BLUE)
    deck = _slides(page)
    _editor(page, deck)
    page.wait_for_function(f"({SLIDE}).indexOf({json.dumps(BLUE)})>=0",
                           timeout=15000)
    refs = page.evaluate("SemDeckFigureRefs()")
    assert refs and all(r.startswith("sea_ice-2::") for r in refs), refs
    page.evaluate("SemApp.deckClose()")
    time.sleep(2.5)
    page.reload(wait_until="load")
    page.wait_for_function("window.SemApp&&SemApp.openPop", timeout=60000)
    _python(page)
    _from_this_computer(page, [v2])
    page.wait_for_function("SemApp.order.indexOf('sea_ice')>=0",
                           timeout=60000)
    _shows(page, BLUE)
    # the colleague's notebook of the same file name, in a new tab
    _from_this_computer(page, [files / "elsewhere" / "sea_ice.ipynb"])
    _ask(page)
    page.click("#ask-alt")      # Open in a new tab
    page.wait_for_function("SemApp.order.indexOf('sea_ice-2')>=0",
                           timeout=60000)
    page.wait_for_function("SemApp.shells['sea_ice-2'].notOf==='sea_ice'",
                           timeout=30000)
    # the toast names what told the notebooks apart, and claims nothing of
    # the slides made from the new tab
    page.wait_for_function(f"({TOAST}).indexOf('never compares')>=0",
                           timeout=30000)
    assert ("It is not the notebook in the tab sea_ice (another title), "
            "so Home › Update never compares the two") \
        in page.evaluate(TOAST)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckChoose==='function'",
                           timeout=60000)
    _editor(page, deck)
    page.wait_for_function(f"({SLIDE}).indexOf({json.dumps(BLUE)})>=0",
                           timeout=15000)
    # the frames another tab answers are not "saved copy -- its notebook
    # is not open"
    time.sleep(0.5)
    assert page.evaluate(CHIPS) == 0
    _update(page, deck)
    said = _said(page, "as Junoview last read the file")
    assert said.startswith("Every figure on the presentation matches "
                           "sea_ice.ipynb as Junoview last read the "
                           "file."), said
    assert "no longer has" not in said and "sea_ice-2" not in said, said
    # ...and compares with sea_ice: the first run put in it is offered
    page.evaluate("SemApp.deckClose()")
    time.sleep(0.8)
    page.evaluate("SemApp.activate('sea_ice')")
    time.sleep(0.5)
    # (the first run, its note reworded too: both placed cards are offered)
    _from_this_computer(page, [files / "v1b" / "sea_ice.ipynb"])
    q = _ask(page)
    assert q["title"] == "sea_ice.ipynb is open in the tab sea_ice"
    page.click("#ask-ok")       # Replace the open notebook
    _tab_shows(page, "sea_ice", RED)
    _editor(page, deck)
    page.wait_for_function(f"({REFS}).length===2", timeout=15000)
    assert sorted(page.evaluate(REFS)) == ["stale sea_ice-2::cell:extent",
                                           "stale sea_ice-2::cell:intro"]
    _update(page, deck)
    page.wait_for_selector("dialog.fig-review[open]", timeout=30000)
    got = page.evaluate(REVIEW)
    assert sorted(got["labels"]) == ["Slide 1, sea_ice, cell:extent",
                                     "Slide 1, sea_ice, cell:intro"]
    page.locator("dialog.fig-review[open] button.primary",
                 has_text="Use all 2 new versions").click()
    page.wait_for_function(f"({SLIDE}).indexOf({json.dumps(RED)})>=0",
                           timeout=15000)
    # accepting them must not stamp the other notebook's title (the notebook
    # in the tab sea_ice-2 today) onto the figures, or the key would go back
    # to that tab: "2 figures name cells the tab sea_ice-2 no longer has"
    _said(page, "Put the old figures back")
    time.sleep(0.5)
    assert page.evaluate(REFS) == []
    _update(page, deck)
    said = _said(page, "Junoview last read the file")
    assert said.startswith("Every figure on the presentation matches "
                           "sea_ice.ipynb as Junoview last read the "
                           "file."), said
    assert "no longer has" not in said and "sea_ice-2" not in said, said
    assert page.evaluate(CHIPS) == 0
    assert errors == []
