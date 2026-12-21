"""A save writes each picture once, the file opens again, and File size
says what the file weighs, in a browser.

A presentation with one picture on two slides is saved to a file through
the editor's own Save (the file picker is stood in for and the text it is
handed kept), saved again once it has a version, read back, and opened as
another presentation. Then the File size dialog (Save, the arrow, File
size) is checked: its figures against the bytes a save really writes, its
two switches, Escape, and the command search.

Opt-in like every Chromium check: ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import json
import os
import random
import re
import struct
import threading
import zlib
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from decks_browser_helpers import open_from_file_control
from junoview.notebook import deck_pack
from junoview.notebook.presentations import as_presentations, deck_json
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401

PICKERS = """
window.__writes=[];window.__nextFile='';
function fakeFile(name){return {kind:'file',name:name,
  queryPermission:function(){return Promise.resolve('granted');},
  requestPermission:function(){return Promise.resolve('granted');},
  createWritable:function(){return Promise.resolve({
    write:function(t){window.__writes.push({name:name,text:String(t)});
      return Promise.resolve();},
    close:function(){return Promise.resolve();}});}};}
window.showSaveFilePicker=function(o){
  return Promise.resolve(fakeFile(window.__nextFile||o.suggestedName));};
"""


def _noise_png(w: int, h: int, seed: int) -> str:
    """A picture that does not compress: long enough to be worth writing
    once (the suite's flat-colour PNG is a few hundred bytes)."""
    rnd = random.Random(seed)
    raw = b"".join(b"\x00" + bytes(rnd.randrange(256) for _ in range(3 * w))
                   for _ in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data)))

    head = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return "data:image/png;base64," + base64.b64encode(
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head)
        + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")).decode()


PIC = _noise_png(64, 64, 990)
MARK = PIC[40:140]              # a stretch of the picture, to count it by
#: words that would end a script block, or hide its end, if written as
#: they are. On a slide of the project the page boots from: the app's own
#: page carries its presentations in a script block, which escaped the
#: first of the three only (render/page.py app_data_json), so a project
#: holding these words came up with no presentations at all -- found
#: writing this test, since mended; every test here now
#: starts from such a project
WORDS = "</script><!-- <script> a < b"
SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 60, "y": 20, "w": 20, "h": 35.56, "src": PIC},
        {"k": "text", "x": 8, "y": 8, "w": 50, "size": 3, "text": "Title"}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "image", "x": 10, "y": 20, "w": 20, "h": 35.56, "src": PIC},
        {"k": "text", "x": 8, "y": 70, "w": 80, "size": 2, "text": WORDS}]}]
#: the id of a page's data block in each form
ID1, ID2 = 'id="junoview-data">', 'id="junoview-data-2">'


@pytest.fixture
def pg(browser, tmp_path):  # noqa: F811
    assert len(PIC) > 8 * deck_pack.LONG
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
    _boot(page)
    try:
        yield page
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _boot(page):
    """The editor up, on the presentation the project holds."""
    page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
    page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
    page.evaluate("SemApp.deckChoose('talk')")
    page.wait_for_selector(".annot-layer .an-image")
    page.wait_for_timeout(600)


def _shot(pg, name):
    out = os.environ.get("JUNOVIEW_SHOT_DIR")
    if out:
        pg.screenshot(path=str(Path(out) / f"{name}.png"))


def _save_to_a_file(pg, name="talk.junoview.html", n=1):
    """Saves this presentation's own file, chosen from Save's menu: the
    picker answers with `name`, and the file is written (the page's `n`th
    write)."""
    pg.evaluate(f"window.__nextFile={json.dumps(name)}")
    pg.click("#dc-target")
    pg.wait_for_timeout(250)
    pg.click("#tg-here")
    pg.wait_for_function(f"window.__writes.length>={n}")
    pg.wait_for_timeout(900)        # the save's own version is kept


def _block(text: str) -> str:
    """The text of a page's data block, under either id."""
    return re.split(r'id="junoview-data(?:-2)?">', text, maxsplit=1)[1].split(
        "</script>", 1)[0]


def test_a_save_writes_each_picture_once_and_the_file_opens_again(pg):
    _save_to_a_file(pg)
    first = pg.evaluate("window.__writes[0].text")
    block = _block(first)
    # one table, each long string once: the picture is on two slides --
    # the presentations under `decks`, in a block with form 2's own id,
    # so that a Junoview from before form 2 refuses the file
    assert block.lstrip().startswith('{"junoview":2,"decks":[')
    assert first.count(ID2) == 1 and ID1 not in first
    assert '"presentations"' not in block
    assert first.count(MARK) == 1
    # compact: the data is one line
    assert "\n" not in block.strip()
    # the browser's own HTML parser hands the block back whole
    got = pg.evaluate("""t=>{
      const d=new DOMParser().parseFromString(t,'text/html');
      const raw=JSON.parse(d.getElementById('junoview-data-2').textContent);
      const o=window.SemDeckParse(t),s=o.presentations[0].slides;
      return {table:raw.strings.length,ver:o.junoview,
        strings:'strings' in o,decks:'decks' in o,
        src:[s[0].annots[0].src,s[1].annots[0].src],
        words:[s[0].annots[1].text,s[1].annots[1].text]};}""", first)
    assert got["table"] == 1
    assert got["ver"] == 1 and got["strings"] is False
    assert got["decks"] is False
    assert got["src"] == [PIC, PIC]
    # (the words that would end a script block came through the app's own
    # page, which the project booted from, and the file's)
    assert got["words"] == ["Title", WORDS]
    # Python reads the same file
    back = deck_json(first)["presentations"][0]["slides"]
    assert back[0]["annots"][0]["src"] == PIC
    assert back[0]["annots"][1]["text"] == "Title"
    assert back[1]["annots"][1]["text"] == WORDS
    # saved again, the file carries the versions -- and the picture the
    # versions hold is the same one entry
    pg.click("#dc-save")
    pg.wait_for_function("window.__writes.length>=2")
    pg.wait_for_timeout(600)
    second = pg.evaluate("window.__writes[1].text")
    assert '"history":{' in _block(second)
    assert second.count(MARK) == 1
    assert len(second) - len(first) < 4000
    vers = pg.evaluate("""t=>{const o=window.SemDeckParse(t);
      const h=o.history.talk;
      return {n:h.versions.length,
        big:Object.keys(h.big).map(k=>h.big[k])};}""", second)
    assert vers["n"] >= 1 and vers["big"] == [PIC]
    # the file opened as another presentation shows its pictures -- its
    # title now words that would end a script block
    pg.evaluate("""([t,words])=>{
      const o=window.SemDeckParse(t);
      o.presentations[0].name='moved';
      o.presentations[0].slides[0].annots[1].text=words;
      o.history={moved:o.history.talk};
      window.SemDeckImport(JSON.stringify(o),false);}""", [second, WORDS])
    pg.wait_for_timeout(1200)
    pg.wait_for_selector(".annot-layer .an-image img")
    seen = pg.evaluate("""(()=>{
      const im=document.querySelector('.annot-layer .an-image img');
      return {src:im.getAttribute('src'),w:im.naturalWidth,
        name:(document.querySelector('#sv-name')||{}).value};})()""")
    assert seen["src"] == PIC and seen["w"] == 64
    assert seen["name"] == "moved"
    # saved, what could end the block is escaped -- and only that
    _save_to_a_file(pg, "moved.junoview.html", 3)
    third = pg.evaluate("window.__writes[2].text")
    block = _block(third)
    assert pg.evaluate("window.__writes[2].name") == "moved.junoview.html"
    assert "</" not in block and "<!" not in block
    assert "<script" not in block.lower()
    assert " a < b" in block
    assert third.count(MARK) == 1
    got = pg.evaluate("""t=>{
      const d=new DOMParser().parseFromString(t,'text/html');
      const raw=JSON.parse(d.getElementById('junoview-data-2').textContent);
      return {words:raw.decks[0].slides[0].annots[1].text,
        scripts:d.querySelectorAll('script').length};}""", third)
    # (where to open, the data, and the page's own script after it)
    assert got == {"words": WORDS, "scripts": 3}
    assert deck_json(third)["presentations"][0]["slides"][0][
        "annots"][1]["text"] == WORDS


def _open_file_size(pg):
    """Opens File > Make this file smaller, and its More."""
    pg.click("#dc-file")
    pg.wait_for_timeout(250)
    pg.click("#sv-size")
    pg.wait_for_selector("#fsz-dlg:not([hidden])")
    m = _weighed(pg, "m=>!!m")
    pg.evaluate("document.getElementById('fsz-more').open=true")
    pg.wait_for_timeout(100)
    return m


def _weighed(pg, test):
    pg.wait_for_function(
        "(()=>{const m=window.SemDeckFileSize();"
        f"return !!(m&&m.whole&&({test})(m));}})()")
    pg.wait_for_timeout(120)
    return pg.evaluate("window.SemDeckFileSize()")


def test_file_size_weighs_the_file_and_holds_the_two_switches(pg):
    _save_to_a_file(pg)
    pg.click("#dc-save")
    pg.wait_for_function("window.__writes.length>=2")
    pg.wait_for_timeout(900)
    # the door: a row of the File menu, by what it is for
    pg.click("#dc-file")
    pg.wait_for_timeout(250)
    row = pg.evaluate("""(()=>{const b=document.querySelector('#sv-size');
      const r=b.getBoundingClientRect();
      return {t:b.textContent.trim(),
        w:r.width,h:r.height,
        in:!!b.closest('#dc-menu')};})()""")
    assert row == {"t": "Make this file smaller", "w": row["w"],
                   "h": row["h"], "in": True}
    assert row["w"] > 60 and row["h"] > 16
    _shot(pg, "file-size-menu")
    pg.click("#sv-size")
    pg.wait_for_selector("#fsz-dlg:not([hidden])")
    m = _weighed(pg, "m=>!!m")
    pg.evaluate("document.getElementById('fsz-more').open=true")
    pg.wait_for_timeout(100)
    # the menu went, the dialog is inside the editor, the focus on Done
    state = pg.evaluate("""(()=>{const d=document.querySelector('#fsz-dlg');
      const b=d.querySelector('.aa-box').getBoundingClientRect();
      return {menu:document.querySelector('#dc-menu').hidden,
        inDeck:!!d.closest('#deck'),focus:document.activeElement.id,
        fits:b.left>=0&&b.top>=0&&b.right<=innerWidth&&b.bottom<=innerHeight,
        once:document.querySelector('#fsz-once').checked,
        indent:document.querySelector('#fsz-indent').checked};})()""")
    assert state == {"menu": True, "inDeck": True, "focus": "fsz-done",
                     "fits": True, "once": True, "indent": False}
    # the whole file is the bytes a save writes this moment
    real = pg.evaluate("new Blob([window.SemDeckFileHtml()]).size")
    assert m["whole"] == real
    assert m["once"] is True and m["indent"] is False
    # its parts: the picture, once; the versions; everything else
    assert m["pics"] == len(PIC) + 3
    assert m["vers"] > 100 and m["rest"] > 1000
    assert m["pics"] + m["vers"] + m["rest"] == m["whole"]
    # written once it is two slides' and the versions' copies smaller
    assert m["shared"] == 1
    assert 2 * len(PIC) - 200 < m["saves"] < 2 * len(PIC)
    said = pg.evaluate("""(()=>{const t=i=>document.getElementById(i)
      .textContent;return {whole:t('fsz-whole'),pics:t('fsz-pics'),
      vers:t('fsz-vers'),rest:t('fsz-rest'),saves:t('fsz-saves')};})()""")
    assert said["whole"].endswith(" KB") and said["pics"].endswith(" KB")
    assert said["saves"].startswith(
        "Each picture is written once. That makes this file ")
    assert "1 picture is used more than once" in said["saves"]
    _shot(pg, "file-size-dark")
    packed = pg.evaluate("window.SemDeckFileHtml()")
    assert packed.count(MARK) == 1

    # Write each picture once, off: the older form, and the file is as
    # much bigger as the dialog said
    pg.click("#fsz-once")
    off = _weighed(pg, "m=>m.once===false")
    assert abs(off["whole"] - (m["whole"] + m["saves"])) < 64
    assert abs(off["saves"] - m["saves"]) < 64
    assert pg.evaluate("document.activeElement.id") == "fsz-once"
    assert "Writing each once would save" in pg.evaluate(
        "document.getElementById('fsz-saves').textContent")
    inline = pg.evaluate("window.SemDeckFileHtml()")
    # ...which is the form, and the id, every Junoview reads
    assert _block(inline).lstrip().startswith(
        '{"junoview":1,"presentations":[')
    assert inline.count(ID1) == 1 and ID2 not in inline
    assert inline.count(MARK) == 3
    # one key for the browser, with no project and no page in its name
    assert pg.evaluate(
        "Object.keys(localStorage).filter(k=>/fsz|file-size/.test(k))"
        ".map(k=>[k,localStorage.getItem(k)])") == [
            ["junoview:file-size", '{"once":false}']]
    # ...and both forms are the same presentation to every reader
    assert pg.evaluate(
        "([a,b])=>JSON.stringify(window.SemDeckParse(a))"
        "===JSON.stringify(window.SemDeckParse(b))", [packed, inline])
    assert deck_json(inline) == deck_json(packed)
    pg.click("#fsz-once")
    on = _weighed(pg, "m=>m.once===true")
    assert on["whole"] == m["whole"]

    # Put each value on a separate line, on: a value a line, and the cost it said
    pg.click("#fsz-indent")
    ind = _weighed(pg, "m=>m.indent===true")
    assert abs(ind["whole"] - (m["whole"] + m["indentAdds"])) < 32
    wide = pg.evaluate("window.SemDeckFileHtml()")
    assert '\n  "decks": [\n' in _block(wide)
    assert wide.count(ID2) == 1 and ID1 not in wide
    assert '\n  "strings": [\n    "data:image/png;base64,' in _block(wide)
    assert deck_json(wide) == deck_json(packed)
    pg.click("#fsz-indent")
    _weighed(pg, "m=>m.indent===false")
    assert pg.evaluate("window.SemDeckFileHtml()") == packed

    # Refresh weighs again; Escape closes
    pg.click("#fsz-refresh")
    again = _weighed(pg, "m=>!!m")
    assert again["whole"] == m["whole"]
    pg.keyboard.press("Escape")
    pg.wait_for_function("document.querySelector('#fsz-dlg').hidden")

    # the command search finds the door by its name, and opens it
    pg.click("#rbn-search-in")
    pg.keyboard.type("file size")
    pg.wait_for_function(
        "[...document.querySelectorAll('#rbn-search-list .rbn-search-row')]"
        ".some(r=>/Make this file smaller/.test(r.textContent))")
    first_row = pg.evaluate(
        "document.querySelector('#rbn-search-list .rbn-search-row')"
        ".textContent")
    assert "Make this file smaller" in first_row and "File" in first_row
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#fsz-dlg:not([hidden])")
    _weighed(pg, "m=>!!m")
    # the Light theme, and a narrow window: nothing off the edge
    pg.evaluate("window.SemTheme.applyScheme('light')")
    pg.set_viewport_size({"width": 900, "height": 640})
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.body.classList.contains('light')")
    fits = pg.evaluate("""(()=>{const b=document.querySelector(
      '#fsz-dlg .aa-box').getBoundingClientRect();
      const body=document.querySelector('#fsz-body');
      return b.left>=0&&b.right<=innerWidth&&b.bottom<=innerHeight
        &&body.scrollWidth<=body.clientWidth+1;})()""")
    assert fits
    _shot(pg, "file-size-light-narrow")
    pg.click("#fsz-done")
    pg.wait_for_function("document.querySelector('#fsz-dlg').hidden")


# ---- Review checks ---------------------------------------------------------

def _said(pg):
    """Each section of the dialog: its heading and the sentence under the
    heading (not the sentence about the saving, and not a switch's)."""
    return pg.evaluate("""(()=>[...document.querySelectorAll(
      '#fsz-body fieldset')].map(x=>({head:x.querySelector('legend')
      .textContent,why:(x.querySelector(':scope > p.pz-why:not(.fsz-say)')
      ||{}).textContent||''})))()""")


def _closed(pg):
    pg.wait_for_function("document.querySelector('#fsz-dlg').hidden")
    return pg.evaluate("document.activeElement.id")


def test_file_size_names_the_file_and_says_where_save_writes_none(pg):
    """The project this page boots from keeps its presentations in the
    project file: Save writes junoview_project.json, by neither switch,
    and no file of the presentation. The dialog described "this
    presentation's file" all the same. It says what the figures are of
    now -- and names the file once the presentation saves to one."""
    m = _open_file_size(pg)
    said = _said(pg)
    assert said[0]["head"] == ("talk.junoview.html, if downloaded now")
    assert said[0]["why"] == (
        "This presentation is kept in the project file, "
        "junoview_project.json. Save writes the project file, not "
        "measured here. The figures are for File › Download a copy.")
    assert said[2] == {
        "head": "Every file saved from this browser",
        "why": "These settings are kept in this browser, for every file "
               "Junoview writes from it, not for this file alone."}
    # ...and they are: the copy's bytes
    assert m["whole"] == pg.evaluate(
        "new Blob([window.SemDeckFileHtml()]).size")
    _shot(pg, "file-size-project-file")
    # Escape closes, and the focus is back on File, which opened the menu
    # the row is in (it was left on the page, at the top)
    pg.keyboard.press("Escape")
    assert _closed(pg) == "dc-file"
    _save_to_a_file(pg, "my talk.junoview.html")
    _open_file_size(pg)
    said = _said(pg)
    assert said[0] == {"head": "my talk.junoview.html, if saved now", "why": ""}
    assert said[2]["why"] == (
        "These settings are kept in this browser, for every file "
        "Junoview writes from it, not for this file alone. "
        "The next save writes my talk.junoview.html with these "
        "settings.")
    # Done and a click on the shade hand the focus back the same way
    pg.click("#fsz-done")
    assert _closed(pg) == "dc-file"
    _open_file_size(pg)
    pg.mouse.click(6, 6)
    assert _closed(pg) == "dc-file"


def test_the_two_switches_are_kept_across_a_reload(pg):
    """The switches were kept among the names of the presentations this
    browser keeps, so the next page load took each for a presentation
    left by an older build, moved it into the draft store and deleted
    the key: Write each picture once, turned off for a file that has to
    open in an older Junoview, was on again after a reload."""
    names = pg.evaluate("window.SemApp.deckNames().map(d=>d.name)")
    _open_file_size(pg)
    pg.click("#fsz-once")
    _weighed(pg, "m=>m.once===false")
    pg.click("#fsz-indent")
    _weighed(pg, "m=>m.once===false&&m.indent===true")
    pg.click("#fsz-done")
    _closed(pg)
    kept = '{"once":false,"indent":true}'
    assert pg.evaluate("localStorage.getItem('junoview:file-size')") == kept
    older = '{\n  "junoview": 1,\n  "presentations": ['
    assert _block(pg.evaluate("window.SemDeckFileHtml()")).lstrip(
        ).startswith(older)

    pg.reload(wait_until="load")
    _boot(pg)
    pg.wait_for_timeout(1500)        # the draft store has answered
    assert pg.evaluate("localStorage.getItem('junoview:file-size')") == kept
    # a file is still written the way the switches say
    text = pg.evaluate("window.SemDeckFileHtml()")
    assert _block(text).lstrip().startswith(older)
    assert text.count(ID1) == 1 and ID2 not in text
    assert text.count(MARK) >= 2
    # no switch was taken for a presentation
    after = pg.evaluate("window.SemApp.deckNames().map(d=>d.name)")
    assert after == names
    assert not [n for n in after if "fsz" in n or "file-size" in n]
    # and the dialog shows them as they were left
    _open_file_size(pg)
    assert pg.evaluate(
        "[document.querySelector('#fsz-once').checked,"
        "document.querySelector('#fsz-indent').checked]") == [False, True]
    # turned back, a file is form 2 again, compact
    pg.click("#fsz-once")
    _weighed(pg, "m=>m.once===true")
    pg.click("#fsz-indent")
    _weighed(pg, "m=>m.once===true&&m.indent===false")
    text = pg.evaluate("window.SemDeckFileHtml()")
    assert _block(text).lstrip().startswith('{"junoview":2,"decks":[')
    assert text.count(ID2) == 1 and text.count(MARK) == 1


def test_the_search_words_of_file_size_are_no_other_commands(pg):
    """`indent`, with nothing selected, listed File size first -- above
    Indent -- and Enter opened the dialog."""
    for word in ("indent", "history", "compact"):
        pg.click("#rbn-search-in")
        pg.keyboard.press("Control+a")
        pg.keyboard.type(word)
        pg.wait_for_timeout(400)
        rows = pg.evaluate(
            "[...document.querySelectorAll('#rbn-search-list > *')]"
            ".map(r=>r.textContent)")
        assert not [r for r in rows if "Make this file smaller" in r], (
            word, rows)
        if word == "indent":
            assert rows and rows[0].startswith("Indent"), rows
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(150)


#: a project of two presentations, as a file holds one
PROJECT = {"junoview": 1, "presentations": [
    {"name": "Proj - Alpha", "slides": SLIDES},
    {"name": "Proj - Beta", "slides": [SLIDES[1]]},
    {"name": "Proj", "kind": "binder", "slides": [], "members": [
        {"deck": "Proj - Alpha", "own": 1},
        {"deck": "Proj - Beta", "own": 1}]}]}
#: the folder picker answered by the page's private file system, whose
#: directories are the handles a picker hands over; and what is in it:
#: each file's size -- or, asked, its text or the time it was last
#: written. (A file being written has
#: a <name>.crswap beside it until the write closes: no file of the
#: app's, and gone a moment later -- left out, and a file that went
#: while it was read is not an error.)
FOLDER = """(()=>{
  window.showDirectoryPicker=()=>navigator.storage.getDirectory();
  window.__ls=async(text)=>{const out={};
    async function walk(d,pre){for await (const [n,h] of d.entries()){
      if(h.kind==='directory'){await walk(h,pre+n+'/');continue;}
      if(/\\.crswap$/.test(n)) continue;
      try{const f=await h.getFile();
        out[pre+n]=text==='time'?f.lastModified:text?await f.text():f.size;}
      catch(e){if(!e||e.name!=='NotFoundError') throw e;}}}
    await walk(await navigator.storage.getDirectory(),'');return out;};
})()"""


def test_in_a_project_file_size_names_the_projects_file_of_the_presentation(
        pg):
    """On a project the dialog said "This presentation's file" of
    whichever presentation was shown last, and "the next save writes
    this file" where Save writes every file of the project."""
    assert pg.evaluate("t=>window.SemDeckImport(t,false)",
                       json.dumps(PROJECT)) == 3
    pg.wait_for_timeout(1500)
    # the project opens on File control, where no file is this one
    assert not pg.evaluate("document.getElementById('sv-size').offsetWidth")
    open_from_file_control(pg, "Proj - Alpha")
    # the project is in this browser only: no save writes a file
    _open_file_size(pg)
    said = _said(pg)
    assert said[0]["head"] == ("Alpha.junoview.html, if downloaded now")
    assert said[0]["why"].startswith(
        "This presentation is kept in this browser only, in the project "
        "“Proj”. Save writes no file of this presentation.")
    assert said[2]["why"] == (
        "These settings are kept in this browser, for every file "
        "Junoview writes from it, not for this file alone.")
    pg.keyboard.press("Escape")
    _closed(pg)
    # saved as a folder on this computer: a file for each presentation
    pg.evaluate(FOLDER)
    pg.evaluate("document.getElementById('mi-fsave').click()")
    name = "Proj.junoview/Alpha.junoview.html"
    for _ in range(60):
        disk = pg.evaluate("window.__ls()")
        if name in disk and "Proj.junoview/group.junoview.html" in disk:
            break
        pg.wait_for_timeout(250)
    pg.wait_for_timeout(1500)
    m = _open_file_size(pg)
    said = _said(pg)
    assert said[0] == {"head": "Alpha.junoview.html, if saved now", "why": ""}
    assert said[2]["why"] == EACH
    # the figure is that file's: what the project wrote for Alpha
    disk = pg.evaluate("window.__ls()")
    assert abs(m["whole"] - disk[name]) < 400, (m["whole"], disk)
    _shot(pg, "file-size-project")
    pg.click("#fsz-done")
    _closed(pg)


#: what File size says of a project kept as a folder on this computer:
#: while the folder is written as the settings are, and once a setting
#: has changed since the folder was last written
EACH = ("These settings are kept in this browser, for every file "
        "Junoview writes from it, not for this file alone. "
        "Each file in “Proj” uses these settings when saved.")
EVERY = ("These settings are kept in this browser, for every file "
         "Junoview writes from it, not for this file alone. "
         "A setting has changed: the next save rewrites every "
         "file in “Proj”.")
FILES = ["Proj.junoview/Alpha.junoview.html",
         "Proj.junoview/Beta.junoview.html",
         "Proj.junoview/group.junoview.html"]


def _forms(pg, want=None, timeout=20000):
    """Which form each file of the project's folder is in -- polled until
    it is `want` for every file, when a form is wanted."""
    waited = 0
    while True:
        disk = pg.evaluate("window.__ls(true)")
        forms = {k: (2 if v.count(ID2) == 1 and ID1 not in v else
                     1 if v.count(ID1) == 1 and ID2 not in v else 0)
                 for k, v in disk.items() if k.startswith("Proj.junoview/")}
        if want is None or (sorted(forms) == FILES
                            and set(forms.values()) == {want}):
            return forms, disk
        assert waited < timeout, (want, forms)
        pg.wait_for_timeout(300)
        waited += 300


def _switch(pg, box, test):
    """One switch of File size, pressed in the dialog; what the dialog
    then says of the project."""
    _open_file_size(pg)
    pg.click(box)
    _weighed(pg, test)
    why = _said(pg)[2]["why"]
    pg.click("#fsz-done")
    _closed(pg)
    return why


def test_a_changed_switch_takes_every_file_of_the_project_with_it(pg):
    """Changing a switch applies to every file of the project.

    A project is saved as a folder, with Write each picture once turned
    off (for a project that has to open in an older Junoview), and Save.
    Every file must follow the next save, whether pressed or autosaved,
    keeping the versions each file carried: the other file and the group
    file take the new form, the older Junoview still refuses the folder,
    and File size says "the next save of the project writes each file".
    """
    assert pg.evaluate("t=>window.SemDeckImport(t,false)",
                       json.dumps(PROJECT)) == 3
    pg.wait_for_timeout(1500)
    pg.evaluate(FOLDER)
    pg.evaluate("document.getElementById('mi-fsave').click()")
    first, _disk = _forms(pg, 2)
    assert sorted(first) == FILES
    pg.wait_for_timeout(800)
    # the other file gets a version of its own, which its file carries
    pg.evaluate("SemApp.deckChoose('Proj - Beta')")
    pg.wait_for_selector(".annot-layer .an-image")
    pg.wait_for_timeout(600)
    for _ in range(2):
        pg.click("#dc-save")
        pg.wait_for_timeout(1200)
    _f, disk = _forms(pg, 2)
    assert '"history":{' in _block(disk[FILES[1]])
    # A new visit, with the first file on screen: the other file's
    # versions are in this browser's store, not in the page's memory
    pg.reload(wait_until="load")
    _boot(pg)
    pg.evaluate(FOLDER)
    pg.evaluate("SemApp.deckChoose('Proj - Alpha')")
    pg.wait_for_selector(".annot-layer .an-image")
    pg.wait_for_timeout(1200)
    assert pg.evaluate("SemApp.deckState().name") == "Proj - Alpha"
    # the settings as the folder was written: each file when it is saved
    _open_file_size(pg)
    assert _said(pg)[2]["why"] == EACH
    pg.click("#fsz-done")
    _closed(pg)

    # Write each picture once, off. The dialog says what the next save of
    # the project does...
    assert _switch(pg, "#fsz-once", "m=>m.once===false") == EVERY
    assert _forms(pg)[0] == first                # nothing written yet
    # ...and Save does it: every file in the older form, under the id
    # every Junoview reads -- the file on screen, the other file and the
    # folder's own
    pg.click("#dc-save")
    forms, disk = _forms(pg, 1)
    assert forms == dict.fromkeys(FILES, 1)
    for name in FILES:
        assert _block(disk[name]).lstrip().startswith(
            '{"junoview":1,"presentations":['), name
    assert disk[FILES[0]].count(MARK) >= 2       # each use written
    # the other file still carries its versions
    assert '"history":{' in _block(disk[FILES[1]])
    assert deck_json(disk[FILES[1]])["history"]["Proj - Beta"]["versions"]
    assert [p["name"] for p in deck_json(disk[FILES[2]])[
        "presentations"]] == ["Proj"]
    # the folder is as the settings are, and the dialog says so
    pg.wait_for_timeout(600)
    _open_file_size(pg)
    assert _said(pg)[2]["why"] == EACH
    pg.click("#fsz-done")
    _closed(pg)
    assert pg.evaluate(
        "Object.keys(localStorage).filter(k=>/^jv-foldform:/.test(k))"
        ".map(k=>localStorage.getItem(k))") == ['{"Proj":"00"}']
    # a second Save writes the file on screen and no other: the other
    # file and the folder's own are the very files they were
    was = pg.evaluate("window.__ls('time')")
    pg.wait_for_timeout(1100)
    pg.click("#dc-save")
    pg.wait_for_timeout(2500)
    assert _forms(pg)[0] == dict.fromkeys(FILES, 1)
    now = pg.evaluate("window.__ls('time')")
    assert now[FILES[0]] > was[FILES[0]]
    assert {k: now[k] for k in FILES[1:]} == {k: was[k] for k in FILES[1:]}

    # Back on, and no Save pressed: one edit, and the autosave takes
    # every file with it, asking nobody
    assert _switch(pg, "#fsz-once", "m=>m.once===true") == EVERY
    pg.evaluate("""(()=>{const e=document.querySelector(
      '.annot-layer .an-image');const r=e.getBoundingClientRect();
      window.__xy=[r.x+r.width/2,r.y+r.height/2];})()""")
    pg.mouse.click(*pg.evaluate("window.__xy"))
    pg.wait_for_timeout(250)
    x = pg.evaluate("SemApp.deckAnnots()[0].x")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(300)
    assert pg.evaluate("SemApp.deckAnnots()[0].x") > x
    forms, disk = _forms(pg, 2, timeout=40000)
    assert forms == dict.fromkeys(FILES, 2)
    assert disk[FILES[0]].count(MARK) == 1
    assert '"history":{' in _block(disk[FILES[1]])
    assert deck_json(disk[FILES[0]])["presentations"][0]["slides"][0][
        "annots"][0]["x"] > x - 0.01
    # (back as a folder with nothing remembered is taken to be)
    pg.wait_for_timeout(400)
    assert pg.evaluate(
        "Object.keys(localStorage).filter(k=>/^jv-foldform:/.test(k))"
        ".map(k=>localStorage.getItem(k))") == ["{}"]


#: a default folder with a name (the private file system's own has none)
TALKS = """(()=>{
  window.showDirectoryPicker=()=>navigator.storage.getDirectory()
    .then(r=>r.getDirectoryHandle('Talks',{create:true}));
})()"""


def test_a_first_save_into_a_projects_folder_ends_and_keeps_its_version(pg):
    """A project with no folder on this computer yet, a default folder,
    and Save pressed on one of its presentations: the project's folder is
    made in the default folder and written whole (folderHomeFile,
    folderWriteAll), and the Save waits for that write. The version that
    Save keeps is in the history's queue, waiting for the Save.
    Loading the versions each file carries from inside that write would
    deadlock: a load goes through the same queue, behind that version, so
    the Save would wait for a load that waits for the Save. The load is
    its own step before the write (folderFormWrite), for the one write
    that needs it."""
    pg.evaluate(FOLDER)
    pg.evaluate(TALKS)
    # autosave off, so nothing writes the folder before Save is pressed;
    # then the default folder
    pg.click("#dc-target")
    pg.wait_for_timeout(250)
    pg.click("#sv-am-off")
    pg.evaluate("document.getElementById('tg-folder').click()")
    pg.wait_for_timeout(1500)
    assert pg.evaluate("t=>window.SemDeckImport(t,false)",
                       json.dumps(PROJECT)) == 3
    pg.wait_for_timeout(2500)
    assert pg.evaluate("SemApp.deckState().name") == "Proj - Alpha"
    assert pg.evaluate("window.__ls()") == {}
    # Save: every file of the project's folder, in the default folder...
    pg.click("#dc-save")
    want = ["Talks/" + name for name in FILES]
    waited = 0
    while sorted(pg.evaluate("window.__ls()")) != want:
        assert waited < 15000, sorted(pg.evaluate("window.__ls()"))
        pg.wait_for_timeout(300)
        waited += 300
    # ...and the Save ends, and says so
    pg.wait_for_function(
        "[...document.querySelectorAll('#deck-toast,.deck-toast,.toast')]"
        ".some(t=>/^Saved to Alpha\\.junoview\\.html/.test(t.textContent))",
        timeout=15000)
    # the version that Save kept is in the file the next Save writes
    pg.wait_for_timeout(900)
    pg.click("#dc-save")
    waited = 0
    while True:
        alpha = pg.evaluate("window.__ls(true)")[want[0]]
        if '"history":{' in _block(alpha):
            break
        assert waited < 15000, len(alpha)
        pg.wait_for_timeout(300)
        waited += 300
    assert deck_json(alpha)["history"]["Proj - Alpha"]["versions"]
    assert alpha.count(ID2) == 1 and alpha.count(MARK) == 1
