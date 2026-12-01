# ruff: noqa: F811
"""A picture of a project is kept once on disk, in a real Chromium.

A project saved as a folder writes each picture of the project as its own
file (images/map.png), and a presentation's file in the folder names that
picture with a small reference picture instead of holding its bytes again.
This is so both in the folder's write of every file and in the
presentation's own Save. The reference is a real picture that says where
the picture is kept; opening the project puts the picture back. A picture
that is not a file of the project is written as before, and File size's
switch writes every picture again.

Opt-in: ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import time

from test_file_size_in_a_browser import _noise_png
from test_project_picture_sources_in_a_browser import (  # noqa: F401
    _put_on_slide,
    _save_into,
    _show,
    page,
    site,
)
from test_projects_in_a_browser import PASTED

#: a picture of the project long enough to be written once (the table
#: holds every string over 1024 characters; a smaller one stays in place)
NOISE = _noise_png(48, 48, 4242)

#: every file of the folder, path -> text, for the .html files
FILES = """async (root)=>{
  const out={};
  async function walk(d,pre){
    for await (const [n,h] of d.entries()){
      if(h.kind==='directory') await walk(h,pre+n+'/');
      else if(/\\.html$/.test(n)) out[pre+n]=await (await h.getFile()).text();
    }
  }
  let d=await navigator.storage.getDirectory();
  d=await d.getDirectoryHandle(root);
  await walk(d,'');
  return out;}"""

MAP_MARK = NOISE[60:200]
PASTED_MARK = PASTED[60:200]


def _files(pg, root):
    return pg.evaluate(FILES, root)


def _of(files, word):
    hit = [t for p, t in files.items() if word in p]
    assert len(hit) == 1, list(files)
    return hit[0]


def _nudge_and_save(pg, root, word):
    """one step right for the slide's first picture, then Save; waits for
    the presentation's file in the folder to change"""
    was = _of(_files(pg, root), word)
    pg.evaluate("""(()=>{const e=document.querySelector(
      '.annot-layer .an-image');const r=e.getBoundingClientRect();
      window.__xy=[r.x+r.width/2,r.y+r.height/2];})()""")
    pg.mouse.click(*pg.evaluate("window.__xy"))
    time.sleep(0.2)
    pg.keyboard.press("ArrowRight")
    time.sleep(0.3)
    pg.click("#dc-save")
    end = time.time() + 15
    while time.time() < end:
        now = _of(_files(pg, root), word)
        if now != was:
            return now
        time.sleep(0.3)
    raise AssertionError("the file was not written again")


def test_a_project_folder_keeps_each_picture_of_the_project_once(page):
    pg = page
    pg.evaluate("([p,b])=>__jvPut(p,b)",
                ["src/noise.png", NOISE.split(",", 1)[1]])
    fid = pg.evaluate("__jvUp('src/noise.png','images')")
    assert fid
    _show(pg, "d:Climate - Methods")
    _put_on_slide(pg, fid)
    _save_into(pg, "once")
    files = _files(pg, "once.junoview")
    methods = _of(files, "Methods")
    results = _of(files, "Results")
    # the picture of the project is named, not held; the folder has it
    assert f"jvpf={fid};" in methods and MAP_MARK not in methods
    assert pg.evaluate("""async()=>{const f=await (await __jvAt(
      'once.junoview/images/map.png')).getFile();return f.size>0;}""")
    # a picture that is no file of the project is held as before
    assert PASTED_MARK in results
    # the file opened alone: the reference is a picture that says where
    pic = pg.evaluate("""t=>{const o=SemDeckParse(t);let s='';
      for(const d of o.presentations) for(const sl of d.slides||[])
        for(const a of sl.annots||[]) if(a.pf===id) s=a.src;
      return s;}""".replace("a.pf===id", "a.pf==="+repr(fid)), methods)
    assert pic.startswith(f"data:image/svg+xml;jvpf={fid};base64,")
    svg = base64.b64decode(pic.split(",", 1)[1]).decode("utf-8")
    assert "images/noise.png" in svg and "Open the project" in svg
    assert pg.evaluate("""s=>{const im=new Image();im.src=s;
      return im.decode().then(()=>im.naturalWidth>0,()=>false);}""", pic)
    # the project opened: a presentation naming the picture gets it back
    _show(pg, "d:Climate - Methods")
    pg.evaluate("""([ref,id])=>{for(const s of SemApp.deckPres().slides)
      for(const a of s.annots||[]) if(a.pf===id) a.src=ref;}""", [pic, fid])
    assert pg.evaluate("SemApp.projHydrate()") >= 1
    assert pg.evaluate("""(id)=>{let s='';for(const sl of SemApp.deckPres()
      .slides) for(const a of sl.annots||[]) if(a.pf===id) s=a.src;
      return s;}""", fid) == NOISE
    # The presentation's own save names the picture too
    saved = _nudge_and_save(pg, "once.junoview", "Methods")
    assert f"jvpf={fid};" in saved and MAP_MARK not in saved
    # File size's switch off: the file holds every picture again
    pg.evaluate("localStorage.setItem('junoview:file-size',"
                "JSON.stringify({projonce:false}))")
    saved = _nudge_and_save(pg, "once.junoview", "Methods")
    assert MAP_MARK in saved and "jvpf=" not in saved
    pg.evaluate("localStorage.removeItem('junoview:file-size')")
    # A presentation opened while it names the picture gets it back, read
    # from the project's folder when this browser no longer holds it
    pg.evaluate("id=>SemApp.projBlobDrop(id)", fid)
    pg.evaluate("""([ref,id])=>{for(const s of SemApp.deckPres().slides)
      for(const a of s.annots||[]) if(a.pf===id) a.src=ref;}""", [pic, fid])
    pg.evaluate("""(()=>{const e=document.querySelector(
      '.annot-layer .an-image');const r=e.getBoundingClientRect();
      window.__xy=[r.x+r.width/2,r.y+r.height/2];})()""")
    pg.mouse.click(*pg.evaluate("window.__xy"))
    time.sleep(0.2)
    pg.keyboard.press("ArrowRight")     # the draft holds the reference
    time.sleep(0.5)
    _show(pg, "d:Climate - Results")
    _show(pg, "d:Climate - Methods")
    pg.wait_for_function("""(id)=>{let s='';for(const sl of SemApp.deckPres()
      .slides) for(const a of sl.annots||[]) if(a.pf===id) s=a.src;
      return s.startsWith('data:image/png');}""", arg=fid, timeout=8000)
    assert pg.evaluate("id=>SemApp.projBlob(id)", fid) == NOISE
