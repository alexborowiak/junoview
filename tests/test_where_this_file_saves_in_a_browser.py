"""A default folder, and where this file saves, are two separate things.

A file can be saved somewhere other than the default folder without
changing the default, and clicking the auto-save button can save it.

A real picker needs a person, so the two browser pickers are stood in for:
what is driven is everything of ours either side of them, against the real
app server. Opt-in like every Chromium check: ``JUNOVIEW_BROWSER_TESTS=1``.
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

PICKERS = """
window.__writes=[];window.__picks=[];window.__nextFile='';window.__nextDir='Talks';
window.__mine=[];
function fakeFile(name){return {kind:'file',name:name,
  queryPermission:function(){return Promise.resolve('granted');},
  requestPermission:function(){return Promise.resolve('granted');},
  createWritable:function(){return Promise.resolve({
    write:function(){window.__writes.push(name);return Promise.resolve();},
    close:function(){return Promise.resolve();}});}};}
window.showSaveFilePicker=function(o){
  window.__picks.push(['file',o.suggestedName,!!o.startIn]);
  return Promise.resolve(fakeFile(window.__nextFile||o.suggestedName));};
window.showDirectoryPicker=function(){
  window.__picks.push(['dir']);
  return Promise.resolve({kind:'directory',name:window.__nextDir,
    queryPermission:function(){return Promise.resolve('granted');},
    requestPermission:function(){return Promise.resolve('granted');},
    resolve:function(h){return Promise.resolve(
      window.__mine.indexOf(h.name)>=0?[h.name]:null);},
    getFileHandle:function(n){window.__mine.push(n);
      return Promise.resolve(fakeFile(n));}});};
"""
SLIDES = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "text", "x": 10, "y": 10, "w": 40, "size": 3, "text": "Words"}]}]


@pytest.fixture
def pg(browser, tmp_path):  # noqa: F811
    decks = as_presentations([{"name": "talk", "slides": SLIDES}])
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": decks, "open": [], "recent": []}),
        encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    ctx.add_init_script(PICKERS)
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    page = ctx.new_page()
    errs: list = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(url, wait_until="load")
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    page.evaluate("SemApp.deckChoose('talk')")
    page.wait_for_selector(".annot-layer .an-text")
    page.wait_for_timeout(500)
    try:
        yield page
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _menu(pg):
    pg.click("#dc-target")
    pg.wait_for_timeout(250)
    got = pg.evaluate(
        "(()=>{const t=i=>{const e=document.getElementById(i);"
        "return e&&!e.hidden?e.textContent:null};"
        "return {where:t('sv-where'),dflt:t('sv-default'),here:t('tg-here'),"
        "folder:t('tg-folder'),"
        "hereTip:document.getElementById('tg-here').title,"
        "labs:[...document.querySelectorAll('#target-menu .sv-lab')]"
        ".filter(e=>!e.hidden).map(e=>e.textContent)}})()")
    return got


def _press(pg, cid):
    pg.click(cid)
    pg.wait_for_timeout(500)


def _default_target(pg):
    return pg.evaluate(
        "Object.keys(localStorage).filter(k=>/target/i.test(k))"
        ".map(k=>localStorage.getItem(k)).join()")


def test_the_menu_says_the_two_apart(pg):
    m = _menu(pg)
    # a row each: the file's name, where this file is, the default folder
    assert m["labs"] == ["File name", "Location", "Default folder"]
    assert "junoview_project.json" in m["where"]
    # each place has its own button, and this file's says it is this file's
    assert (m["here"], m["folder"]) == ("Change", "Choose")
    assert (" ".join(m["hereTip"].split())
            == "Choose the file this presentation saves to")
    assert m["dflt"] == "None"


def test_this_file_moves_and_the_default_does_not(pg):
    # a default first, and the deck in the project file stays there
    was = _default_target(pg)
    _menu(pg)
    _press(pg, "#tg-folder")
    assert pg.evaluate("window.__writes") == []
    m = _menu(pg)
    assert "junoview_project.json" in m["where"]
    assert m["dflt"] == "Talks"
    assert m["folder"] == "Change"
    assert _default_target(pg) != was
    # this file alone
    pg.evaluate("window.__nextFile='poster.junoview.html'")
    now = _default_target(pg)
    _press(pg, "#tg-here")
    assert pg.evaluate("window.__picks[1][0]") == "file"
    assert pg.evaluate("window.__writes") == ["poster.junoview.html"]
    m = _menu(pg)
    assert m["where"] == "poster.junoview.html"
    assert m["here"] == "Change"
    assert m["dflt"] == "Talks"
    assert _default_target(pg) == now
    # and again: the picker opens where this file is
    pg.evaluate("window.__nextFile='elsewhere.junoview.html'")
    _press(pg, "#tg-here")
    assert pg.evaluate("window.__picks[2][2]") is True
    pg.click("#dc-save")
    pg.wait_for_timeout(500)
    assert pg.evaluate("window.__writes.pop()") == "elsewhere.junoview.html"
    # a new default leaves this file where it is
    pg.evaluate("window.__writes.length=0;window.__nextDir='Other'")
    m = _menu(pg)
    assert m["where"] == "elsewhere.junoview.html"
    _press(pg, "#tg-folder")
    assert pg.evaluate("window.__writes") == []
    m = _menu(pg)
    assert m["where"] == "elsewhere.junoview.html"
    assert m["dflt"] == "Other"


def test_a_file_in_the_default_folder_says_so(pg):
    _menu(pg)
    _press(pg, "#tg-folder")
    pg.evaluate("window.__mine.push('poster.junoview.html');"
                "window.__nextFile='poster.junoview.html'")
    _menu(pg)
    _press(pg, "#tg-here")
    _menu(pg)
    pg.wait_for_timeout(200)
    # Location is the folder, said to be the default one; the file's name
    # has its own row
    where = "document.getElementById('sv-where')"
    assert pg.evaluate(where + ".textContent") == "Talks"
    assert pg.evaluate(where + ".title") == "In your default folder"
    assert pg.evaluate("document.getElementById('sv-name').value") == "poster"


def test_clicking_autosave_saves_and_says_so_on_the_button(pg):
    b = "document.getElementById('dc-save')"
    label = pg.evaluate(b + ".innerText")
    wide = pg.evaluate(b + ".offsetWidth")
    assert "Auto" in label
    pg.click("#dc-save")
    pg.wait_for_timeout(300)
    assert pg.evaluate(b + ".innerText").strip() == "Saved"
    assert pg.evaluate(b + ".offsetWidth") == wide      # nothing in the row moved
    pg.wait_for_timeout(1700)
    assert pg.evaluate(b + ".innerText") == label
    assert pg.evaluate(b + ".style.minWidth") == ""
    # a save of a change, by the keyboard, the same
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(300)
    assert pg.evaluate(b + ".innerText").strip() == "Saved"
