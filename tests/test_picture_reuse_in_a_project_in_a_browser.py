# ruff: noqa: F811
"""A picture of a project used again, in a real Chromium.

Image opens the project's pictures (with This computer only beside Upload
into). Copy on a picture of the project and Ctrl+V in another file of the
project pastes the picture tied to the project's file. A picture pasted
from this computer becomes a file of the images folder under its own name
(a screenshot is named for the moment) and goes on the slide linked to it.
Pasting the same picture again, or another picture of the same name, asks
first. File size's switch turns the filing off, and the pasted picture
keeps the name its file had.

The paste is the page's own listener, sent a paste event holding what the
clipboard would (a file, or the text a copy wrote).

Opt-in: ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import time

from test_project_picture_sources_in_a_browser import (  # noqa: F401
    B64,
    _file,
    _show,
    page,
    site,
)
from test_projects_in_a_browser import _png

OTHER = _png(40, 30, (240, 160, 20))

PASTE_FILE = """([b64,name,type])=>{
  const bin=atob(b64),u=new Uint8Array(bin.length);
  for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
  const dt=new DataTransfer();
  dt.items.add(new File([u],name,{type:type||'image/png'}));
  document.getElementById('deck-stage').dispatchEvent(
    new ClipboardEvent('paste',{clipboardData:dt,bubbles:true}));
  return true;}"""

PASTE_WORDS = """(w)=>{const dt=new DataTransfer();dt.setData('text/plain',w);
  document.getElementById('deck-stage').dispatchEvent(
    new ClipboardEvent('paste',{clipboardData:dt,bubbles:true}));
  return true;}"""


def _images(pg):
    return pg.evaluate("""()=>{const out=[];
      (SemApp.deckPres().slides||[]).forEach(s=>(s.annots||[]).forEach(a=>{
        if(a&&a.k==='image') out.push({pf:a.pf||'',fname:a.fname||''});}));
      return out;}""")


def _paste(pg, b64, name):
    n = len(_images(pg))
    pg.evaluate(PASTE_FILE, [b64, name, "image/png"])
    return n


def _wait_more(pg, n, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if len(_images(pg)) > n:
            return _images(pg)[-1]
        time.sleep(0.2)
    raise AssertionError("no picture landed")


def _ask(pg):
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=10000)
    return pg.evaluate("""()=>({t:document.querySelector('#ask-dlg h2,'
      +'#ask-dlg .ask-t,#ask-title')?.textContent||'',
      all:document.getElementById('ask-dlg').textContent,
      ok:document.getElementById('ask-ok').textContent,
      alt:document.getElementById('ask-alt').textContent})""")


def _pics(pg):
    return sorted(f["path"] for f in pg.evaluate("SemApp.projFiles()")
                  if f["path"].startswith("images/"))


def test_image_opens_the_projects_pictures_and_copy_pastes_tied(page):
    pg = page
    _show(pg, "d:Climate - Intro")
    # Image is a small pop-up of four; From files the pictures
    pg.evaluate("document.getElementById('et-image').click()")
    pg.wait_for_selector("#pic-src:not([hidden])")
    assert pg.evaluate("[...document.querySelectorAll('#pic-src .pic-src-t')]"
                       ".map(t=>t.textContent)") == [
        "From computer", "From notebook", "From web", "From a PDF",
        "From files"]
    pg.evaluate("document.querySelector('#pic-src [data-src=files]').click()")
    pg.wait_for_selector("#pic-pick:not([hidden])")
    assert pg.evaluate("document.getElementById('pic-src').hidden")
    assert pg.evaluate("!!document.getElementById('pic-pick-up')")
    tiles = pg.evaluate("[...document.querySelectorAll('#pic-pick .pjt-cell')]"
                        ".map(c=>c.querySelector('.pjt-tile-nm').textContent)")
    assert "map.png" in tiles
    i = tiles.index("map.png")
    cells = "#pic-pick .pjt-cell"
    pg.evaluate("([s,i])=>document.querySelectorAll(s)[i]"
                ".querySelector('.pjt-copy').click()", [cells, i])
    pg.wait_for_function("window.__toast().includes('Copied')", timeout=8000)
    fid = _file(pg, "images/map.png")["id"]
    # into another file of the project: the paste is tied to the same file
    _show(pg, "d:Climate - Results")
    n = len(_images(pg))
    pg.evaluate(PASTE_WORDS, "Image")
    got = _wait_more(pg, n)
    assert got["pf"] == fid
    assert _pics(pg).count("images/map.png") == 1


def test_a_pasted_picture_is_filed_named_and_asked_about(page):
    pg = page
    _show(pg, "d:Climate - Intro")
    # File size's "pasted pictures become the project's files", which is
    # off unless turned on
    pg.evaluate("localStorage.setItem('junoview:file-size',"
                "JSON.stringify({projpics:true}))")
    before = _pics(pg)
    # a picture copied in a file manager: its own name, in images/
    n = _paste(pg, B64["wide"], "plot.png")
    got = _wait_more(pg, n)
    f = _file(pg, "images/plot.png")
    assert f and got["pf"] == f["id"]
    pg.wait_for_function("window.__toast().includes('images/plot.png')",
                         timeout=8000)
    # the same picture again, under another name: asked, and used again
    n = _paste(pg, B64["wide"], "again.png")
    said = _ask(pg)
    assert "has this picture already" in said["all"]
    assert said["ok"] == "Use plot.png again"
    assert said["alt"] == "Add a second copy"
    pg.click("#ask-ok")
    got = _wait_more(pg, n)
    assert got["pf"] == f["id"]
    assert _file(pg, "images/again.png") is None
    # another picture at the same place: asked, and kept both
    import base64
    n = _paste(pg, base64.b64encode(OTHER).decode(), "plot.png")
    said = _ask(pg)
    assert "images/plot.png” is in the project already" in said["all"]
    assert said["alt"] == "Keep both"
    pg.click("#ask-alt")
    got = _wait_more(pg, n)
    new = [p for p in _pics(pg) if p not in before and p != "images/plot.png"]
    assert len(new) == 1 and new[0].startswith("images/plot")
    assert got["pf"] == _file(pg, new[0])["id"]
    assert _file(pg, "images/plot.png")["id"] == f["id"]   # untouched
    # A screenshot has no name of its own: named for the moment
    n = _paste(pg, B64["small"], "image.png")
    got = _wait_more(pg, n)
    shot = [p for p in _pics(pg) if p.startswith("images/pasted ")]
    assert len(shot) == 1 and shot[0].endswith(".png")
    assert got["pf"] == _file(pg, shot[0])["id"]
    # File size's switch off: a picture of its own, with its file's name
    pg.evaluate("localStorage.setItem('junoview:file-size',"
                "JSON.stringify({projpics:false}))")
    count = len(_pics(pg))
    n = _paste(pg, B64["square"], "loose.png")
    got = _wait_more(pg, n)
    assert got["pf"] == "" and got["fname"] == "loose.png"
    assert len(_pics(pg)) == count
    pg.evaluate("localStorage.removeItem('junoview:file-size')")
