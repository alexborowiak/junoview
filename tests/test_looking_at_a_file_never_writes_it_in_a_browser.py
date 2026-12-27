"""Only looking at the files of a project writes none of them.

A project's folder is opened by a browser that has none of it, and each file
is shown in turn with autosave on. No file is written: not the one that was
on screen as the folder was read, not a logbook whose pages are laid out
again, nor one with a picture in its words, nor one with a mark that is
placed again on what it is on, nor one with a slide that has no name yet. A
change is written, to its own file alone.

Opt-in like the other browser suites: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import json
import os
import time

import pytest

import test_a_reload_keeps_the_projects_file_in_a_browser as R
from decks_browser_helpers import deck
from test_a_reload_keeps_the_projects_file_in_a_browser import (  # noqa: F401
    page,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

DOT = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAA"
       "DUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
LINES = 70   # two pages of them

# the writes are counted, and autosave comes round every two seconds
WATCH = """()=>{window.__wrote=[];
  const P=FileSystemFileHandle.prototype,was=P.createWritable;
  P.createWritable=function(){window.__wrote.push(this.name);
    return was.apply(this,arguments);};}"""


# the names of a file's slides, as its file has them and as it is on screen
FILED = """async(f)=>{let d=await navigator.storage.getDirectory();
  d=await d.getDirectoryHandle('climate.junoview');
  const t=await (await (await d.getFileHandle(f)).getFile()).text();
  return SemDeckParse(t).presentations[0].slides.map(s=>s.sid||'');}"""
NAMED = "SemApp.deckPres().slides.map(s=>s.sid||'')"
# how many versions are kept of it
VERSIONS = "SemDeckVersions.count().then(c=>c.mine.n)"


def _logbook():
    body = "".join(f"<p>Line {i}</p>" for i in range(LINES))
    return {"name": R.METHODS, "kind": "logbook", "page": "a4p", "flow": {
        "k": "text",
        "text": "Seen\n\n" + "\n".join(f"Line {i}" for i in range(LINES)),
        "html": '<p>Seen</p><p data-obj="opic1"></p>' + body},
        "slides": [{"layout": "blank", "panes": [], "sid": "sm1", "annots": [
            {"k": "text", "flow": 1, "x": 12.1, "y": 8.55, "w": 75.8, "h": 0,
             "fh": 82.9, "size": 1.31, "bg": 0, "lock": "pos", "text": "",
             "name": "Running text", "oid": "orun1"},
            {"k": "image", "x": 12.1, "y": 20, "w": 30, "h": 12, "src": DOT,
             "oid": "opic1", "wrap": "inline"}]}]}


@pytest.fixture(autouse=True)
def _files(monkeypatch):
    def library(path):
        talks = [deck(R.INTRO, 3), deck(R.RESULTS, 2)]
        for t in talks:
            for i, s in enumerate(t["slides"]):
                s["sid"] = f"s{t['name'][-3:].lower()}{i}"
                for j, a in enumerate(s.get("annots", [])):
                    a.setdefault("oid", f"o{i}{j}{t['name'][-3:].lower()}")
            # the last slide with none, as older versions wrote it
            del s["sid"]
            # a mark as another computer left it, beside its shape
            t["slides"][0]["annots"] = t["slides"][0].get("annots", []) + [
                {"k": "rect", "oid": "oshape", "x": 60, "y": 60, "w": 20,
                 "h": 20, "sw": 2, "color": "#1f5fa8"},
                {"k": "draw", "oid": "omark", "x": 50, "y": 50, "w": 9,
                 "h": 9, "pts": [[0, 0], [1, 1]], "color": "#d1495b",
                 "sw": 4, "mk": {"f": "box", "on": "oshape"}}]
        proj = {"name": "Climate", "kind": "binder", "slides": [],
                "members": [{"deck": n, "own": 1}
                            for n in (R.INTRO, R.METHODS, R.RESULTS)],
                "at": R.INTRO, "play": "one"}
        path.write_text(json.dumps({"junoview": 1, "presentations": [
            talks[0], _logbook(), talks[1], proj]}), encoding="utf-8")
        return path
    monkeypatch.setattr(R, "_library", library)


def test_a_file_only_looked_at_is_not_written(page):  # noqa: F811
    ctx, pg, url, _ = page
    R._save_as_folder(pg)
    # a browser that has nothing of the project but its folder
    pg.goto(url + "version.json")
    pg.evaluate("""async()=>{localStorage.clear();
      localStorage.setItem('plotline-tour','1');
      localStorage.setItem('plotline-tour-editor','1');
      for(const d of await indexedDB.databases())
        await new Promise(r=>{const q=indexedDB.deleteDatabase(d.name);
          q.onsuccess=q.onerror=q.onblocked=()=>r();});}""")
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckOpenFolderDir==='function'",
                         timeout=30000)
    time.sleep(0.8)
    pg.evaluate(WATCH)
    pg.evaluate("""()=>{const i=document.getElementById('sv-secs');
      i.value='2';i.dispatchEvent(new Event('change',{bubbles:true}));}""")
    pg.evaluate("navigator.storage.getDirectory().then(d=>d"
                ".getDirectoryHandle('climate.junoview'))"
                ".then(h=>SemApp.deckOpenFolderDir(h))")
    pg.wait_for_function("SemApp.projOn&&!!SemApp.projOn()", timeout=30000)
    time.sleep(1.5)
    for word in ("Intro", "Methods", "Results", "Methods"):
        R._open_from_tree(pg, word)
        assert pg.evaluate(R.STATE)["name"].endswith(word)
        time.sleep(1.4)
    time.sleep(2.5)
    # (the mark was placed again, or this says nothing of it)
    R._open_from_tree(pg, "Intro")
    pg.evaluate("SemApp.deckGo(0)")
    time.sleep(2.5)
    mark = pg.evaluate("SemApp.deckPres().slides[0].annots"
                       ".find(a=>a.oid==='omark')")
    assert mark["x"] > 58 and mark["w"] > 15, mark
    assert pg.evaluate("window.__wrote") == []
    # (nor of the slide without a name, which has one while it is open)
    R._open_from_tree(pg, "Results")
    names = pg.evaluate(NAMED)
    assert pg.evaluate(FILED, "Results.junoview.html") == ["slts0", ""]
    assert names[0] == "slts0" and names[1], names
    # (looked at twice, one version)
    assert pg.evaluate(VERSIONS) == 1
    R._open_from_tree(pg, "Methods")
    time.sleep(1.4)
    # a change goes to its own file
    pg.evaluate("SemApp.deckGo(0)")
    pg.evaluate("()=>{const t=document.querySelector('.lb-live .lb-tx');"
                "t.focus();}")
    pg.keyboard.type("New words. ")
    time.sleep(4)
    assert pg.evaluate("[...new Set(window.__wrote)]") == [
        "Methods.junoview.html"]
    # the slide is called the same the next time, and is written so with a
    # change to its file
    pg.reload()
    R._ready(pg)
    R._open_from_tree(pg, "Results")
    time.sleep(2)
    assert pg.evaluate(NAMED) == names
    assert pg.evaluate(FILED, "Results.junoview.html") == ["slts0", ""]
    # (and there is nothing new in it to keep a version of)
    assert pg.evaluate(VERSIONS) == 1
    pg.evaluate("SemApp.deckGo(0)")
    pg.click("#deck-stage .annot-layer .an-item[data-idx='0']")
    pg.keyboard.press("ArrowRight")
    time.sleep(4)
    assert pg.evaluate(FILED, "Results.junoview.html") == names
