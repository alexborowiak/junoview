# ruff: noqa: F811
"""The global references, the References tab (All, Global, By project, By
file), a reference added to a project from All, and the copy a file
carries of a global reference it cites.

There is a global reference file across Junoview, and local ones that need
no project. The References tab has buttons for All, By project and By
file. In All you can see what project a reference is in and add it to
other projects.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401

TALK = {"name": "talk", "slides": [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "text", "x": 10, "y": 10, "w": 60, "h": 12, "size": 3,
     "text": "Ice is thinning [@smith2020]."}]}],
    "bib": {"own2021": {"type": "misc", "title": "Field notes",
                        "author": "Own, Ann", "year": "2021"}}}
NOTES = {"name": "Thesis - notes", "slides": [{"layout": "blank", "sid": "n0",
                                               "annots": []}]}
THESIS = {"name": "Thesis", "kind": "binder", "slides": [],
          "members": [{"deck": "Thesis - notes", "own": 1}],
          "at": "Thesis - notes",
          "files": [{"id": "fb1", "path": "references.bib",
                     "type": "text/x-bibtex",
                     "text": "@book{doe2019,\n  author = {Doe, Ann},\n"
                             "  title = {Ice},\n  year = {2019}\n}\n"}]}
EMPTY = {"name": "Field trip", "kind": "binder", "slides": [], "members": []}


@pytest.fixture
def app(browser, tmp_path):  # noqa: F811
    decks = as_presentations([TALK, NOTES, THESIS, EMPTY])
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": decks, "open": [], "recent": []}), encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    ctx = browser.new_context(viewport={"width": 1300, "height": 800})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');"
        "localStorage.setItem('junoview:intro','1');}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    page = ctx.new_page()
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(url, wait_until="load")
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'"
                           "&&!!window.SemDeckRefs&&SemDeckRefs.loaded()")
    yield page
    ctx.close()
    srv.shutdown()
    srv.server_close()
    assert errs == [], errs


def press(pg, words, within="#rf-body"):
    pg.evaluate("([w,s])=>{const b=[...document.querySelectorAll(s+' button')]"
                ".filter(b=>b.textContent.trim()===w);"
                "if(!b.length) throw new Error('no button '+w);b[0].click();}",
                [words, within])
    pg.wait_for_timeout(350)


def src_fill(pg, ok="#src-ok", **fields):
    """The Add reference form: its kind pressed by name, its fields typed by
    BibTeX name, "Cite it as" last; then Add (or `ok`)."""
    pg.wait_for_function("!document.getElementById('src-dlg').hidden")
    kind = fields.pop("kind", None)
    if kind:
        pg.evaluate("(t)=>[...document.querySelectorAll('#src-types "
                    ".src-type')].find(b=>b.textContent===t).click()", kind)
    key = fields.pop("key", None)
    for name, value in fields.items():
        pg.fill(f"#src-{name}", value)
    if key is not None:
        pg.fill("#src-key", key)
    pg.click(ok)
    pg.wait_for_timeout(400)


def rows(pg):
    return pg.evaluate("[...document.querySelectorAll('#rf-body .rf-row')]"
                       ".map(r=>({key:r.dataset.key,where:[...r.querySelectorAll"
                       "('.rf-chip')].map(c=>c.textContent.trim())}))")


def test_global_references_the_tab_and_a_file_carrying_its_copy(app):
    pg = app
    # the References tab, from the page's own door, on Global
    pg.evaluate("SemApp.refsShow({view:'global'})")
    pg.wait_for_selector("#refs-page:not([hidden]) #rf-body .rf-bar")
    assert pg.evaluate("!document.getElementById('ot-refs').hidden")
    assert pg.evaluate("document.getElementById('ot-refs').classList"
                       ".contains('current')")
    assert pg.evaluate("location.hash") == "#/references"
    press(pg, "Add reference")
    src_fill(pg, kind="Journal article", author="Smith, Jo",
             title="Sea ice", year="2020", journal="Nature", key="smith2020")
    assert "@article{smith2020," in pg.evaluate("SemDeckRefs.text()")
    assert [r["key"] for r in rows(pg)] == ["smith2020"]
    # kept in this browser's store, for the next visit
    pg.wait_for_timeout(300)
    kept = pg.evaluate("new Promise(r=>{const q=indexedDB.open('junoview');"
                       "q.onsuccess=()=>{const g=q.result.transaction('handles')"
                       ".objectStore('handles').get('jv-refs:global');"
                       "g.onsuccess=()=>r(g.result)}})")
    assert "smith2020" in kept

    # All: every reference, and where each is kept
    press(pg, "All")
    got = {r["key"]: r["where"] for r in rows(pg)}
    assert got["smith2020"] == ["Global"]
    assert got["doe2019"] == ["Thesis"]
    assert got["own2021"] == ["talk"]
    # ... and added to another project from there: a project with no
    # .bib gets references.bib
    pg.evaluate("[...document.querySelectorAll('#rf-body .rf-row')]"
                ".find(r=>r.dataset.key==='doe2019')"
                ".querySelector('button[title^=\"Put this reference\"]').click()")
    pg.wait_for_timeout(300)
    press(pg, "Field trip", "#rf-body .rf-addto")
    got = {r["key"]: r["where"] for r in rows(pg)}
    assert sorted(got["doe2019"]) == ["Field trip", "Thesis"]
    scan = pg.evaluate("SemDeckRefs.scan().projs.map(p=>[p.bn,p.bibs.map("
                       "b=>[b.path,Object.keys(b.ents)])])")
    assert ["Field trip", [["references.bib", ["doe2019"]]]] in scan

    # By project: find a project, see its references
    press(pg, "By project")
    pg.fill("#rf-pick-find", "thes")
    pg.wait_for_timeout(250)
    names = pg.evaluate("[...document.querySelectorAll('.rf-pick-row')]"
                        ".map(b=>b.textContent.trim())")
    assert len(names) == 1 and names[0].startswith("Thesis")
    press(pg, names[0], "#rf-body .rf-pick-list")
    assert [r["key"] for r in rows(pg)] == ["doe2019"]

    # By file: just the file's own references -- no project needed
    press(pg, "By file")
    pg.fill("#rf-pick-find", "talk")
    pg.wait_for_timeout(250)
    press(pg, pg.evaluate("document.querySelector('.rf-pick-row')"
                          ".textContent.trim()"), "#rf-body .rf-pick-list")
    assert [r["key"] for r in rows(pg)] == ["own2021"]

    # Close: the tab goes
    pg.click("#rf-close")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.getElementById('refs-page').hidden")
    assert pg.evaluate("document.getElementById('ot-refs').hidden")

    # the file cites the global reference: it reads [1], not ?smith2020
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_selector(".annot-layer .an-text")
    pg.wait_for_timeout(500)
    words = pg.evaluate("document.querySelector('.annot-layer .an-text')"
                        ".textContent")
    assert "[1]" in words and "?smith2020" not in words, words
    # ... and carries a copy of it, so it reads on another computer
    carried = pg.evaluate("window.SemDeckParse(window.SemDeckFileHtml())"
                          ".presentations[0].bibg")
    assert carried and carried["smith2020"]["title"] == "Sea ice"
    # the References pane lists it as Global, finds by name, and opens the
    # References page on Global from its Open as a tab
    pg.evaluate("document.getElementById('lb-refs-tab').click()")
    pg.wait_for_selector("#citepane-body .ct-entry")
    froms = pg.evaluate("[...document.querySelectorAll('#citepane-body "
                        ".ct-entry')].map(r=>[r.querySelector('.ct-ref').title,"
                        "(r.querySelector('.ct-from')||{}).textContent||''])")
    assert ["smith2020", "Global"] in froms
    assert pg.evaluate("!!document.getElementById('refp-q')")
    pg.select_option("#refp-in", "global")
    pg.click("#citepane-tab")
    pg.wait_for_selector("#refs-page:not([hidden]) .rf-row")
    assert pg.evaluate("document.querySelector('.rf-views [aria-pressed=true]')"
                       ".dataset.view") == "global"
