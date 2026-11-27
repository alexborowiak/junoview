# ruff: noqa: F811
"""The Junoview from before form 2, in a browser, handed the files this build
writes: it opens none of them, and changes nothing on disk.

That build, handed a file written with each picture once, would open it
without a word, show nothing where the pictures were, and its autosave
(fifteen seconds after one edit) would write the file back with the names in
place of the pictures (67,402 bytes became 26,258), leaving no picture in the
file or in the versions the file carries.

This build writes the files through its own routes: Save to a file, the
project's download as one file, and a project saved as a folder (files in the
browser's private file system, whose handles are the ones a picker hands
over). The older build (commit ``e341b01d``, taken out of this repository's
history and served by its own server, in a process of its own) is then handed
each: by File > Open's picker, by the importer a dropped file reaches, by the
text a saved file's Open in Junoview posts, by Open folder, and by the file
it remembers at boot. It must refuse every one, say so, keep the
presentations it had, and after an edit and more than an autosave's wait,
every file must be byte for byte what this build wrote.

With *Write each picture once* off, the same presentation is a file that
build opens, pictures and all.

``tests/test_an_older_junoview_refuses_a_new_file.py`` runs that build's
readers without a browser. Opt-in (``JUNOVIEW_BROWSER_TESTS=1``); skips
where the commit is not in this checkout's history.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.deck_api import Deck
from junoview.notebook.presentations import as_presentations, deck_json
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_an_older_junoview_refuses_a_new_file import old_src  # noqa: F401
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_file_size_in_a_browser import MARK, PIC, SLIDES
from test_linked_pictures_and_the_link_pop_up_in_a_browser import _click

ID1, ID2 = 'id="junoview-data">', 'id="junoview-data-2">'
#: longer than the 15 seconds an autosave waits after an edit
AUTOSAVE_MS = 18000

#: the pickers, answered by the page's private file system -- its file
#: and directory handles are the very kind a picker hands over, and a
#: write through one is a write to a file; what is in it, read back; and
#: every Blob a download is made of, kept
HOOKS = """
window.__blobs=[];window.__openFiles=[];window.__nextFile='';
(function(){var o=URL.createObjectURL;
  URL.createObjectURL=function(b){window.__blobs.push(b);
    return o.call(URL,b);};})();
window.__root=function(){return navigator.storage.getDirectory();};
window.showDirectoryPicker=function(){return window.__root();};
window.showOpenFilePicker=function(){return window.__root().then(
  function(r){return Promise.all(window.__openFiles.map(
    function(n){return r.getFileHandle(n);}));});};
window.showSaveFilePicker=function(o){return window.__root().then(
  function(r){return r.getFileHandle(
    window.__nextFile||o.suggestedName,{create:true});});};
window.__ls=async function(){const out={};
  async function walk(d,pre){for await (const [n,h] of d.entries()){
    if(h.kind==='directory'){await walk(h,pre+n+'/');continue;}
    /* a file being written has a <name>.crswap beside it, which is no
       file of the app's and is gone when the write closes: listed while
       the app was writing, it was a file that could not be read a moment
       later, and the listing threw (with four
       suites running at once this module's fixture met one, and all five
       tests were errors) */
    if(/\\.crswap$/.test(n)) continue;
    try{out[pre+n]=await (await h.getFile()).text();}
    catch(e){if(!e||e.name!=='NotFoundError') throw e;}}}
  await walk(await window.__root(),'');return out;};
window.__put=async function(path,text){
  const parts=path.split('/');let d=await window.__root();
  for(const p of parts.slice(0,-1))
    d=await d.getDirectoryHandle(p,{create:true});
  const h=await d.getFileHandle(parts[parts.length-1],{create:true});
  const w=await h.createWritable();await w.write(text);await w.close();
  return true;};
"""
INIT = ("try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")

#: a project of two presentations, as a file from before form 2 holds
#: one: this build opens it, and then writes it its own way
BUNDLE = {"junoview": 1, "presentations": [
    {"name": "Proj - Alpha", "slides": SLIDES},
    {"name": "Proj - Beta", "slides": [SLIDES[1]]},
    {"name": "Proj", "kind": "binder", "slides": [], "members": [
        {"deck": "Proj - Alpha", "own": 1},
        {"deck": "Proj - Beta", "own": 1}]}]}

#: the older build's own server over its own project folder, in a
#: process of its own: argv is its `src`, the folder, and a file of the
#: presentations (pictures are too long for a command line)
OLD_SERVER = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
from http.server import ThreadingHTTPServer
from pathlib import Path
import junoview
from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
assert Path(junoview.__file__).resolve().is_relative_to(
    Path(sys.argv[1]).resolve()), junoview.__file__
root = Path(sys.argv[2])
decks = as_presentations(json.loads(
    Path(sys.argv[3]).read_text(encoding="utf-8")))
(root / _PROJECT_FILE).write_text(json.dumps(
    {"presentations": decks, "open": [], "recent": []}), encoding="utf-8")
st = _AppState(root)
srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
print(json.dumps({"url": "http://127.0.0.1:%d/?t=%s"
                  % (srv.server_address[1], st.token)}), flush=True)
srv.serve_forever()
"""


def _boot(page, url, name):
    page.goto(url, wait_until="load")
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    page.evaluate(f"SemApp.deckChoose({json.dumps(name)})")
    page.wait_for_selector(".annot-layer .an-image")
    page.wait_for_timeout(600)


def _context(browser):
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(INIT)
    ctx.add_init_script(HOOKS)
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    return ctx


def _files(pg, has=None, timeout=20.0):
    """What the page's private file system holds, once `has` is there."""
    end = time.time() + timeout
    while True:
        files = pg.evaluate("window.__ls()")
        if has is None or has in files:
            return files
        assert time.time() < end, (has, sorted(files))
        pg.wait_for_timeout(250)


def _toasts(pg):
    return pg.evaluate(
        "[...document.querySelectorAll('#deck-toast,.deck-toast,.toast')]"
        ".map(t=>t.textContent).join(' | ')")


@pytest.fixture(scope="module")
def written(browser, tmp_path_factory):
    """What this build writes, through its own doors."""
    root = tmp_path_factory.mktemp("new")
    decks = as_presentations([{"name": "talk", "slides": SLIDES}])
    (root / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": decks, "open": [], "recent": []}),
        encoding="utf-8")
    st = _AppState(root)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctx = _context(browser)
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    out: dict = {}
    try:
        _boot(pg, f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}",
              "talk")
        assert pg.evaluate("!!document.getElementById('fsz-dlg')")

        def save(name):
            pg.evaluate(f"window.__nextFile={json.dumps(name)}")
            pg.click("#dc-target")
            pg.wait_for_timeout(250)
            pg.click("#tg-here")
            _files(pg, name)
            pg.wait_for_timeout(900)
            pg.click("#dc-save")             # ...and again, with a version
            pg.wait_for_timeout(1500)
            return _files(pg)[name]

        # One file, as Save writes it
        out["single"] = save("talk.junoview.html")
        # ...and with Write each picture once off: the older form
        pg.evaluate("localStorage.setItem('junoview:file-size',"
                    "JSON.stringify({once:false}))")
        out["older"] = save("talk older form.junoview.html")
        pg.evaluate("localStorage.removeItem('junoview:file-size')")
        # A PROJECT: opened from a file, downloaded as one file, and
        # saved as a folder on this computer
        assert pg.evaluate("t=>window.SemDeckImport(t,false)",
                           json.dumps(BUNDLE)) == 3
        pg.wait_for_timeout(1500)
        assert pg.evaluate("SemApp.deckFolders().map(f=>f.name)") == ["Proj"]
        pg.evaluate("window.__blobs=[];"
                    "document.getElementById('mi-bdl').click()")
        pg.wait_for_function("window.__blobs.length>0")
        out["download"] = pg.evaluate(
            "window.__blobs[window.__blobs.length-1].text()")
        pg.evaluate("document.getElementById('mi-fsave').click()")
        _files(pg, "Proj.junoview/group.junoview.html")
        pg.wait_for_timeout(1500)
        out["folder"] = {k: v for k, v in _files(pg).items()
                         if k.startswith("Proj.junoview/")}
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()
    # each is form 2: the block's own id, the presentations under
    # `decks`, each picture once
    for text in [out["single"], out["download"], *out["folder"].values()]:
        assert text.count(ID2) == 1 and ID1 not in text
        assert '{"junoview":2,"decks":[' in text
    assert out["single"].count(MARK) == 1
    assert out["download"].count(MARK) == 1
    assert sorted(out["folder"]) == [
        "Proj.junoview/Alpha.junoview.html",
        "Proj.junoview/Beta.junoview.html",
        "Proj.junoview/group.junoview.html"]
    assert out["folder"]["Proj.junoview/Alpha.junoview.html"].count(MARK) == 1
    # ...and this build, and Python, read each back whole
    assert deck_json(out["single"])["presentations"][0]["slides"][0][
        "annots"][0]["src"] == PIC
    assert [p["name"] for p in deck_json(out["download"])[
        "presentations"]] == ["Proj - Alpha", "Proj - Beta", "Proj"]
    # the older form is form 1 under the old id, each use written
    assert out["older"].count(ID1) == 1 and ID2 not in out["older"]
    assert '{"junoview":1,"presentations":[' in out["older"]
    assert out["older"].count(MARK) >= 2
    # a folder of both forms: the same folder with Beta's file and the
    # folder's own in the older form (as Python's save writes that form)
    work = tmp_path_factory.mktemp("mixed")
    mixed = dict(out["folder"])
    for name in ("Proj.junoview/Beta.junoview.html",
                 "Proj.junoview/group.junoview.html"):
        p = work / name.split("/")[-1]
        p.write_text(mixed[name], encoding="utf-8", newline="\n")
        Deck.open(p).save(pack=False)
        mixed[name] = p.read_text(encoding="utf-8")
        assert mixed[name].count(ID1) == 1 and ID2 not in mixed[name]
        assert deck_json(mixed[name]) == deck_json(out["folder"][name])
    assert mixed["Proj.junoview/Alpha.junoview.html"].count(ID2) == 1
    out["mixed"] = mixed
    return out


@pytest.fixture(scope="module")
def old_app(old_src, tmp_path_factory):
    """The older build, served by its own server over a project of its own:
    a presentation called `other`, and one called `talk`."""
    root = tmp_path_factory.mktemp("older-project")
    run = tmp_path_factory.mktemp("older-run")
    script, decks = run / "serve.py", run / "decks.json"
    script.write_text(OLD_SERVER, encoding="utf-8")
    other = [{"layout": "blank", "sid": "o0", "annots": [
        dict(SLIDES[0]["annots"][0]),
        {"k": "text", "x": 8, "y": 8, "w": 50, "size": 3, "text": "Other"}]}]
    # its `talk` without the words that would end a script block: that
    # build's own page does not load a project holding them (render/page.py
    # handles this now)
    talk = [SLIDES[0], dict(SLIDES[1], annots=SLIDES[1]["annots"][:1])]
    decks.write_text(json.dumps([{"name": "other", "slides": other},
                                 {"name": "talk", "slides": talk}]),
                     encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, str(script), str(old_src), str(root), str(decks)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        encoding="utf-8")
    try:
        line = proc.stdout.readline()
        if not line.strip():
            pytest.fail("the older build's server did not start: "
                        + proc.stderr.read()[-1500:])
        yield json.loads(line)["url"]
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


@pytest.fixture
def old(browser, old_app):
    ctx = _context(browser)
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    _boot(pg, old_app, "other")
    # the build before form 2: no File size, no reader of the form
    assert not pg.evaluate("!!document.getElementById('fsz-dlg')")
    assert pg.evaluate("typeof window.SemDeckParse") == "undefined"
    try:
        yield pg
        assert errs == [], errs
    finally:
        ctx.close()


def _names(pg):
    """Every presentation that browser holds, and its slides."""
    return sorted(pg.evaluate(
        "SemApp.deckNames().map(d=>d.name+':'+d.slides)"))


def _edit_and_wait(pg):
    """One edit to the presentation on screen, and longer than an
    autosave waits: whatever that build is going to write, it has."""
    _click(pg, 0)
    pg.wait_for_timeout(200)
    x = pg.evaluate("SemApp.deckAnnots()[0].x")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(300)
    assert pg.evaluate("SemApp.deckAnnots()[0].x") > x
    pg.wait_for_timeout(AUTOSAVE_MS)


def _no_names_for_pictures(pg):
    """No picture anywhere in that browser is a name: a NUL and a number."""
    return pg.evaluate("""(()=>{const bad=[];
      for(const d of SemApp.deckNames()){
        const t=SemApp.deckDraftText?SemApp.deckDraftText(d.name):'';
        if(t&&/\\\\u0000[0-9]+;/.test(t)) bad.push(d.name);}
      const p=JSON.stringify(SemApp.deckPres());
      if(/\\\\u0000[0-9]+;/.test(p)) bad.push('on screen');
      return bad;})()""")


@pytest.mark.parametrize("which", ["single", "download"])
def test_file_open_a_drop_and_the_hand_off_are_refused_and_the_file_kept(
        old, written, which):
    pg, text = old, written[which]
    names = _names(pg)
    assert pg.evaluate("([p,t])=>window.__put(p,t)", ["new.junoview.html",
                                                       text])
    # FILE > OPEN (its own function, as the Open rows call it), by the
    # picker: said, and nothing opened
    pg.evaluate("window.__openFiles=['new.junoview.html'];"
                "window.SemDeckOpenFile()")
    pg.wait_for_function(
        "/Could not open that file: no Junoview data in that HTML file/"
        ".test((document.getElementById('deck-toast')||{}).textContent||'')",
        timeout=15000)
    assert _names(pg) == names
    # A dropped file reaches the same importer, which throws for the
    # door to say
    got = pg.evaluate("""t=>{try{return {n:window.SemDeckImport(t,false)};}
      catch(e){return {threw:String(e&&e.message||e)};}}""", text)
    assert got == {"threw": "no Junoview data in that HTML file"}
    # the hand-off: what a saved file's Open in Junoview posts is the block's
    # text alone, in which that build finds no presentation
    block = text.split(ID2, 1)[1].split("</script>", 1)[0]
    got = pg.evaluate("""t=>{try{return {n:window.SemDeckImport(t,false)};}
      catch(e){return {threw:String(e&&e.message||e)};}}""", block)
    assert got == {"n": 0}
    pg.wait_for_function(
        "/That file does not look like a saved deck/.test("
        "(document.getElementById('deck-toast')||{}).textContent||'')")
    assert _names(pg) == names
    assert pg.evaluate("SemApp.deckState().name") == "other"
    # an edit, an autosave's wait: the file is what this build wrote
    _edit_and_wait(pg)
    assert _files(pg) == {"new.junoview.html": text}
    assert _names(pg) == names
    assert _no_names_for_pictures(pg) == []


@pytest.mark.parametrize("which", ["folder", "mixed"])
def test_a_project_folder_is_refused_and_no_file_in_it_changes(
        old, written, which):
    """`mixed`: a folder of both forms -- one presentation's file as this
    build writes it, the other's and the folder's own in the older form,
    which is what a folder from before form 2 is once one presentation
    has been saved since. That build reads the folder's own file there,
    and still opens nothing: the first file it cannot read stops it."""
    pg, files = old, written[which]
    names = _names(pg)
    for path, text in files.items():
        assert pg.evaluate("([p,t])=>window.__put(p,t)", [path, text])
    assert _files(pg) == files
    pg.evaluate("window.__root().then(r=>r.getDirectoryHandle("
                "'Proj.junoview')).then(h=>SemApp.deckOpenFolderDir(h))")
    pg.wait_for_function(
        "/Could not open the folder: no Junoview data in that HTML file/"
        ".test((document.getElementById('deck-toast')||{}).textContent||'')",
        timeout=15000)
    assert _names(pg) == names
    assert pg.evaluate("SemApp.deckFolders().map(f=>f.name)") == []
    # a folder with no record that build can read is, to it, every
    # .junoview.html in the folder: each of those is refused too
    for path in ("Alpha.junoview.html", "Beta.junoview.html"):
        if which == "mixed" and path.startswith("Beta"):
            continue          # (in the older form: a file that build reads)
        got = pg.evaluate(
            """t=>{try{return {n:window.SemDeckImport(t,false)};}
              catch(e){return {threw:String(e&&e.message||e)};}}""",
            files["Proj.junoview/" + path])
        assert got == {"threw": "no Junoview data in that HTML file"}
    _edit_and_wait(pg)
    assert _files(pg) == files
    assert _names(pg) == names
    assert _no_names_for_pictures(pg) == []


def test_the_file_remembered_at_boot_is_not_half_read(old, written, old_app):
    """That build saved `talk` to a file and remembers the file. This
    build has saved the file since. At its next boot that build reads
    the file it remembers: it must not take names for pictures, and must
    not write the file."""
    pg, text = old, written["single"]
    pg.evaluate("SemApp.deckChoose('talk')")
    pg.wait_for_selector(".annot-layer .an-image")
    pg.wait_for_timeout(500)
    pg.evaluate("window.__nextFile='talk.junoview.html'")
    pg.click("#dc-target")
    pg.wait_for_timeout(250)
    pg.click("#tg-here")
    _files(pg, "talk.junoview.html")
    pg.wait_for_timeout(1200)
    mine = _files(pg)["talk.junoview.html"]
    assert mine.count(ID1) == 1 and '"junoview": 1' in mine  # its own form
    # ...this build saves the same file
    assert pg.evaluate("([p,t])=>window.__put(p,t)",
                       ["talk.junoview.html", text])
    _boot(pg, old_app, "talk")
    pg.wait_for_timeout(2500)             # the remembered file is read
    # the presentation is that browser's own copy, pictures and all
    drawn = pg.evaluate("""(()=>[...document.querySelectorAll(
      '.annot-layer .an-image img')].map(i=>[
        String(i.getAttribute('src')||'').slice(0,22),i.naturalWidth]))()""")
    assert drawn == [[PIC[:22], 64]], drawn
    assert _no_names_for_pictures(pg) == []
    # and, with nothing edited, the file is as this build left it
    pg.wait_for_timeout(AUTOSAVE_MS)
    assert _files(pg)["talk.junoview.html"] == text


def test_the_older_form_opens_there_with_its_pictures(old, written):
    """Write each picture once, off: the file every Junoview reads."""
    pg, text = old, written["older"]
    got = pg.evaluate("""t=>{try{return {n:window.SemDeckImport(t,false)};}
      catch(e){return {threw:String(e&&e.message||e)};}}""", text)
    assert got.get("n", 0) >= 1, got
    pg.wait_for_timeout(1200)
    name = pg.evaluate("SemApp.deckState().name")
    assert name.startswith("talk"), name
    pg.wait_for_selector(".annot-layer .an-image img")
    drawn = pg.evaluate("""(()=>[...document.querySelectorAll(
      '.annot-layer .an-image img')].map(i=>[
        i.getAttribute('src'),i.naturalWidth]))()""")
    assert drawn == [[PIC, 64]]
    assert _no_names_for_pictures(pg) == []
