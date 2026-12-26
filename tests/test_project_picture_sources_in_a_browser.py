"""Pictures in project folders, in a real Chromium.

A file uploaded into a project keeps where it came from: a file of this
computer (its handle kept in this browser) or a figure of a notebook.
Refresh from source reads it again and puts it in every place it is used,
in the presentation on screen and in a closed one. A source the browser
may not read, or one moved away, says which and keeps the picture as it
was. Files dropped from the desktop on a File control folder's row, on an
empty folder's zone, on a picture's page and on the tree land in that
folder, never on the slide hidden under the page, and the "drop to open"
sheet stands aside. A dropped folder is walked into folders. A notebook's
SVG figure (its minus sign kept, UTF-8) and Plotly figure are picked into
the project; a figure changed in the notebook says so, and Refresh reads it
again. A PDF is refused by name, a group of documents keeps nothing, and a
.bib kept in step with a file is untied by a change made here, typed or by
its page's own buttons. A project kept in a folder on disk never writes
over a picture or text changed there. A picture whose bytes are missing
does not stop the group file. Escape closes the pickers wherever their
focus is. With the file open in another window, a refresh reaches that
window; with that window gone, the closed file is changed instead.

The source's handles are the browser's own (the origin-private file
system: getFile, isSameEntry, permissions), as test_rerun_update does.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import base64
import json
import os
import time
import zlib
from pathlib import Path

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    deck,
    launch,
    open_from_file_control,
    peek_files,
    serve,
)
from decks_browser_helpers import (
    pane_click as click,
)
from junoview.web import build_web
from test_projects_in_a_browser import _data, _library, _png

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

SQUARE = _png(64, 64, (30, 200, 90))
WIDE = _png(64, 32, (200, 40, 90))
SMALL = _png(20, 20, (10, 10, 240))
B64 = {k: base64.b64encode(v).decode() for k, v in
       (("square", SQUARE), ("wide", WIDE), ("small", SMALL))}

# the browser's own picker and files, from the origin-private file system
OPFS = """
window.__jvPick=[];
window.__jvAt=async function(path,create){
  let d=await navigator.storage.getDirectory();
  const bits=path.split('/'),name=bits.pop();
  for(const b of bits) d=await d.getDirectoryHandle(b,{create:!!create});
  return d.getFileHandle(name,{create:!!create});
};
window.__jvDir=async function(path){
  let d=await navigator.storage.getDirectory();
  for(const b of path.split('/')) d=await d.getDirectoryHandle(b,{create:true});
  return d;
};
window.showOpenFilePicker=async function(){
  const hs=[];
  for(const n of window.__jvPick) hs.push(await window.__jvAt(n));
  return hs;
};
window.__jvPut=async function(path,b64,text){
  const h=await window.__jvAt(path,true);
  const w=await h.createWritable();
  if(text!=null) await w.write(text);
  else {const bin=atob(b64),u=new Uint8Array(bin.length);
    for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
    await w.write(u);}
  await w.close();
  return true;
};
window.__jvRead=async function(path){
  const f=await (await window.__jvAt(path)).getFile();
  const u=new Uint8Array(await f.arrayBuffer());let s='';
  for(const c of u) s+=String.fromCharCode(c);
  return btoa(s);
};
window.__jvUp=async function(path,dir){
  const h=await window.__jvAt(path);
  const k=await SemApp.projUploadMany(dir,[{file:await h.getFile(),handle:h}]);
  return k&&k[0]?k[0].slice(2):'';
};
window.__toast=()=>{const t=document.getElementById('deck-toast');
  return t&&!t.hidden?t.textContent:'';};
"""

# a closed file as the store holds it, read past this window's memory
STORED = """async (nm)=>{
  const PFX='sempres:web:'+location.pathname+':';
  const db=await new Promise((r,j)=>{const q=indexedDB.open('junoview');
    q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});
  const v=await new Promise((r,j)=>{const t=db.transaction('drafts',
    'readonly');const q=t.objectStore('drafts').get(PFX+nm);
    q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});
  db.close();
  return v?JSON.parse(v):null;}"""

BLOB_KEYS = """async ()=>{
  const db=await new Promise((r,j)=>{const q=indexedDB.open('junoview');
    q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});
  const ks=await new Promise((r,j)=>{const t=db.transaction('handles',
    'readonly');const q=t.objectStore('handles').getAllKeys();
    q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});
  db.close();
  return ks.filter(k=>String(k).indexOf('pfile:')===0).length;}"""


def _lib(path):
    """The projects suite's library, and a document with a group."""
    _library(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    notes = deck("Notes", 1)
    notes["group"] = ["Notes more"]
    data["presentations"] += [notes, deck("Notes more", 1)]
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    d = tmp_path_factory.mktemp("lib")
    yield url, _lib(d / "library.junoview")
    stop()


def _boot(ctx, url, errors):
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'"
                         "&&typeof SemApp.projSrcState==='function'",
                         timeout=60000)
    time.sleep(0.8)
    return pg


def _open_library(pg, lib):
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(lib))
    pg.wait_for_function("SemApp.projOn&&SemApp.projOn()==='Climate'",
                         timeout=30000)
    time.sleep(1.2)
    # the project opens with nothing open, on File control
    open_from_file_control(pg)
    pg.evaluate("() => {" + OPFS + " return 1;}")


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib = site
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(INIT)
    errors: list[str] = []
    pg = _boot(ctx, url, errors)
    _open_library(pg, lib)
    yield pg
    browser.close()
    pw.stop()
    assert not errors, errors


def _file(pg, path):
    got = [f for f in pg.evaluate("SemApp.projFiles()") if f["path"] == path]
    return got[0] if got else None


def _wait_toast(pg, words, timeout=10000):
    pg.wait_for_function("(w)=>window.__toast().includes(w)", arg=words,
                         timeout=timeout)
    return pg.evaluate("window.__toast()")


def _show(pg, key):
    pg.evaluate("k=>SemApp.projTabShow(k)", key)
    time.sleep(0.7)


def _put_on_slide(pg, fid):
    """the picture's page, and its Put on the slide, on the file under it"""
    _show(pg, "f:" + fid)
    click(pg, "#deck-pfile .pfp-acts .dbtn", 0, "Put on the slide")
    pg.wait_for_function("!SemApp.projPage()", timeout=5000)
    time.sleep(0.5)


def _uses_src(pg, fid):
    return pg.evaluate("""(id)=>{const out=[];
      (SemApp.deckPres().slides||[]).forEach(s=>(s.annots||[]).forEach(a=>{
        if(a&&a.pf===id) out.push(a.src);}));return out;}""", fid)


def test_an_upload_keeps_the_file_it_came_from(page):
    pg = page
    pg.evaluate("([p,b])=>__jvPut(p,b)", ["src/map2.png", B64["square"]])
    click(pg, "#pjt-list .pjt-row", 0, "Intro")
    click(pg, "#pjt-folder")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.fill("#ask-in", "figures")
    pg.keyboard.press("Enter")
    time.sleep(0.6)
    click(pg, "#pjt-list .pjt-row", 0, "figures")
    pg.evaluate("window.__jvPick=['src/map2.png']")
    click(pg, "#pjt-upload")
    pg.wait_for_function("SemApp.projFiles().some(f=>f.path==='figures/map2.png')",
                         timeout=10000)
    f = _file(pg, "figures/map2.png")
    assert f["from"]["k"] == "file" and f["from"]["name"] == "map2.png"
    assert f["from"]["size"] == len(SQUARE) and f["from"]["mod"] > 0
    assert (f["w"], f["h"]) == (64, 64) and "data" not in f
    assert pg.evaluate("""async id=>{const h=await SemApp.projSrcHandle(id);
      return h?h.name:''}""", f["id"]) == "map2.png"
    _show(pg, "f:" + f["id"])
    pg.wait_for_function("""()=>{const l=document.getElementById('pfp-from');
      return l&&l.textContent.includes('From your computer: map2.png')}""",
                         timeout=5000)
    # its right-click has the source's three doors
    _show(pg, "d:Climate - Intro")
    click(pg, "#pjt-list .pjt-row", 0, "map2.png", button="right")
    assert pg.evaluate("""()=>['pjt-replace','pjt-refresh-src','pjt-untie']
      .every(i=>{const b=document.getElementById(i);
        return b&&b.querySelector('.bic,svg')&&b.textContent.trim().length>4;})""")
    pg.keyboard.press("Escape")


def test_refresh_from_source_reaches_every_use(page):
    pg = page
    pg.evaluate("([p,b])=>__jvPut(p,b)", ["src/ice.png", B64["square"]])
    fid = pg.evaluate("__jvUp('src/ice.png','images')")
    assert fid
    # used in Methods, which is then closed, and in Intro, on screen
    _show(pg, "d:Climate - Methods")
    pg.wait_for_function("SemApp.deckState().name==='Climate - Methods'")
    _put_on_slide(pg, fid)
    _show(pg, "d:Climate - Intro")
    pg.wait_for_function("SemApp.deckState().name==='Climate - Intro'")
    _put_on_slide(pg, fid)
    assert pg.evaluate("id=>SemApp.projUses(id)", fid) == 2
    # changed on this computer: the check says so
    pg.evaluate("([p,b])=>__jvPut(p,b)", ["src/ice.png", B64["wide"]])
    pg.evaluate("SemApp.projSrcCheckNow()")
    pg.wait_for_function("id=>SemApp.projSrcState(id)==='changed'", arg=fid,
                         timeout=5000)
    _show(pg, "f:" + fid)
    pg.wait_for_function("""()=>(document.getElementById('pfp-from')||{})
      .textContent.includes('changed since taken')""", timeout=5000)
    # the tree marks it
    assert pg.evaluate("""(id)=>!!document.querySelector(
      '#pjt-list .pjt-row[data-key="f:'+id+'"] .pjt-stale')""", fid)
    click(pg, "#pfp-from .dbtn", 0, "Refresh from source")
    said = _wait_toast(pg, "2 uses refreshed")
    assert "now 64×32, was 64×64" in said, said
    _show(pg, "d:Climate - Intro")
    assert _uses_src(pg, fid) == [_data(WIDE)]
    pg.wait_for_function(f"""async ()=>{{const d=await ({STORED})(
      'Climate - Methods');let ok=false;(d.slides||[]).forEach(s=>
      (s.annots||[]).forEach(a=>{{if(a.pf==='{fid}'&&a.src==={json.dumps(
        _data(WIDE))}) ok=true;}}));return ok;}}""", timeout=8000)
    f = [x for x in pg.evaluate("SemApp.projFiles()") if x["id"] == fid][0]
    assert (f["w"], f["h"]) == (64, 32) and f["from"]["size"] == len(WIDE)


def test_a_source_refused_or_gone_keeps_the_picture(page):
    pg = page
    pg.evaluate("([p,b])=>__jvPut(p,b)", ["src/r.png", B64["square"]])
    fid = pg.evaluate("__jvUp('src/r.png','images')")
    before = pg.evaluate("id=>SemApp.projBlob(id)", fid)
    pg.evaluate("""()=>{const P=FileSystemHandle.prototype;
      window.__perm=[P.queryPermission,P.requestPermission];
      P.queryPermission=async()=>'prompt';P.requestPermission=async()=>'denied';}""")
    pg.evaluate("([p,b])=>__jvPut(p,b)", ["src/r.png", B64["wide"]])
    pg.evaluate("id=>SemApp.projSrcRefresh(id)", fid)
    _wait_toast(pg, "Junoview was not allowed to read r.png")
    assert pg.evaluate("id=>SemApp.projBlob(id)", fid) == before
    pg.evaluate("""()=>{const P=FileSystemHandle.prototype;
      P.queryPermission=window.__perm[0];P.requestPermission=window.__perm[1];}""")
    pg.evaluate("""async()=>{const d=await (await navigator.storage.getDirectory())
      .getDirectoryHandle('src');await d.removeEntry('r.png');}""")
    pg.evaluate("id=>SemApp.projSrcRefresh(id)", fid)
    said = _wait_toast(pg, "r.png was moved, renamed or deleted")
    assert "Choose the file again with Replace" in said
    assert pg.evaluate("id=>SemApp.projBlob(id)", fid) == before
    assert pg.evaluate("id=>SemApp.projSrcState(id)", fid) == "gone"


def test_replace_refresh_all_and_untie(page):
    pg = page
    pg.evaluate("([a,b])=>Promise.all([__jvPut('src/a.png',a),"
                "__jvPut('src/b.png',b)])", [B64["square"], B64["wide"]])
    fid = pg.evaluate("__jvUp('src/a.png','images')")
    # Replace...: the file chosen is the source from now on
    _show(pg, "f:" + fid)
    pg.evaluate("window.__jvPick=['src/b.png']")
    click(pg, "#pfp-from .dbtn", 0, "Replace")
    pg.wait_for_function("""id=>{const f=SemApp.projFiles().find(x=>x.id===id);
      return f&&f.from&&f.from.name==='b.png'&&f.w===64&&f.h===32;}""",
                         arg=fid, timeout=8000)
    assert pg.evaluate("""async id=>{const h=await SemApp.projSrcHandle(id);
      return h?h.name:''}""", fid) == "b.png"
    assert pg.evaluate("id=>SemApp.projBlob(id)", fid) == _data(WIDE)
    # Refresh all reads what it may without asking, and names the rest
    pg.evaluate("""()=>{const P=FileSystemHandle.prototype;
      window.__perm=[P.queryPermission,P.requestPermission];
      P.queryPermission=async()=>'prompt';P.requestPermission=async()=>{
        window.__asked=1;return 'denied';};}""")
    pg.evaluate("([b])=>__jvPut('src/b.png',b)", [B64["small"]])
    pg.evaluate("SemApp.projSrcRefreshAll()")
    said = _wait_toast(pg, "Files that need permission to be read")
    assert "a.png" in said
    assert not pg.evaluate("!!window.__asked")     # never asked by itself
    assert pg.evaluate("id=>SemApp.projBlob(id)", fid) == _data(WIDE)
    pg.evaluate("""()=>{const P=FileSystemHandle.prototype;
      P.queryPermission=window.__perm[0];P.requestPermission=window.__perm[1];}""")
    pg.evaluate("SemApp.projSrcRefreshAll()")
    _wait_toast(pg, "Read 1 file again")
    assert pg.evaluate("id=>SemApp.projBlob(id)", fid) == _data(SMALL)
    # Unlink: the picture stays, its source and handle go
    pg.evaluate("id=>SemApp.projSrcUntie(id)", fid)
    time.sleep(0.4)
    f = [x for x in pg.evaluate("SemApp.projFiles()") if x["id"] == fid][0]
    assert "from" not in f
    assert pg.evaluate("async id=>!(await SemApp.projSrcHandle(id))", fid)
    assert pg.evaluate("id=>SemApp.projBlob(id)", fid) == _data(SMALL)


DROP = """async ([sel,text,name,b64,both])=>{
  const pick=()=>[...document.querySelectorAll(sel)].find(e=>
    !text||e.textContent.includes(text));
  let el=pick();
  /* (not under File control's preview, which holds the page's foot) */
  el.scrollIntoView({block:'center'});
  const bin=atob(b64),u=new Uint8Array(bin.length);
  for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
  const dt=new DataTransfer();
  dt.items.add(new File([u],name,{type:'image/png'}));
  const at=(e)=>{const r=e.getBoundingClientRect();
    return {x:r.left+Math.min(r.width/2,40),y:r.top+Math.min(r.height/2,12)};};
  /* an empty folder's zone is not drawn until a file is over the page:
     the drag comes in over its list first */
  let p=at(el.getBoundingClientRect().width?el:el.parentElement);
  const fire=(t,x,y)=>(document.elementFromPoint(x,y)||el).dispatchEvent(
    new DragEvent(t,{bubbles:true,cancelable:true,dataTransfer:dt,
      clientX:x,clientY:y}));
  fire('dragenter',p.x,p.y);fire('dragover',p.x,p.y);
  /* an empty folder's zone shows once a file is over the page */
  el=pick();p=at(el);
  fire('dragover',p.x,p.y);
  const h=document.getElementById('drophint');
  const sheet=!h.hidden&&getComputedStyle(h).display!=='none';
  const marked=document.body.classList.contains('pj-dropping');
  fire('drop',p.x,p.y);
  return {sheet,marked,hit:document.elementFromPoint(p.x,p.y)===el
    ||el.contains(document.elementFromPoint(p.x,p.y))};
}"""


# projDropTake asked about a file over a row: whether the project takes it
DECLINE = """([sel,text,name])=>{
  const el=[...document.querySelectorAll(sel)].find(e=>
    e.textContent.includes(text));
  el.scrollIntoView({block:'center'});
  const r=el.getBoundingClientRect(),x=r.left+20,y=r.top+r.height/2;
  const dt=new DataTransfer();
  dt.items.add(new File(['# words'],name));
  return SemApp.projDropTake({dataTransfer:dt,clientX:x,clientY:y,target:el,
    preventDefault(){}});
}"""


def _annots(pg):
    return pg.evaluate("""()=>JSON.stringify((SemApp.deckPres().slides||[])
      .map(s=>(s.annots||[]).length))""")


def _pic_for(name):
    """A picture of its own for each name: the same picture added twice is
    asked about (projDupAsk), which these drops are not."""
    c = zlib.crc32(name.encode())
    return base64.b64encode(_png(20, 20, (c & 255, (c >> 8) & 255,
                                          (c >> 16) & 255))).decode()


def _drop(pg, sel, text, name):
    if sel.startswith(("#pjt-list", "#pjt-all")):
        peek_files(pg)
    was = _annots(pg)
    r = pg.evaluate(DROP, [sel, text, name, _pic_for(name), False])
    assert r["marked"] and not r["sheet"], r
    pg.wait_for_function("(n)=>SemApp.projFiles().some(f=>f.path.endsWith('/'+n)"
                         "||f.path===n)", arg=name, timeout=8000)
    assert _annots(pg) == was      # nothing landed on the hidden slide
    assert pg.evaluate("document.getElementById('drophint').hidden")
    assert not pg.evaluate("document.body.classList.contains('pj-dropping')")
    return [f["path"] for f in pg.evaluate("SemApp.projFiles()")
            if f["path"].endswith(name)][0]


def test_files_dropped_from_the_desktop_land_in_the_folder(page):
    pg = page
    # File control: a folder's row, an empty folder's zone, a file's row
    pg.evaluate("document.getElementById('pjt-settings').click()")
    pg.wait_for_function("!!document.getElementById('deck-folder')")
    time.sleep(0.5)
    assert _drop(pg, '#deck-folder .pjt-row.pjt-dir', "chapters",
                 "onrow.png") == "chapters/onrow.png"
    assert _drop(pg, '#deck-folder .pjt-dropzone[data-path="drafts"]', "",
                 "inzone.png") == "drafts/inzone.png"
    assert _drop(pg, '#deck-folder .pjt-row.pjt-file', "map.png",
                 "byfile.png") == "images/byfile.png"
    # a notebook's source, a theme and a .tex keep their own way in (app.js
    # opens or imports them); a .md is a file the project keeps
    for name, took in (("analysis.qmd", False), ("theme.potx", False),
                       ("paper.tex", False), ("notes.md", True)):
        assert pg.evaluate(DECLINE, ['#deck-folder .pjt-row.pjt-dir',
                                     "chapters", name]) is took, name
    pg.wait_for_function("SemApp.projFiles().some(f=>f.path==='chapters/notes.md')",
                         timeout=8000)
    pg.keyboard.press("Escape")
    pg.wait_for_function("!document.getElementById('deck-folder')")
    # a picture's page: the picture's folder
    _show(pg, "f:fimg1")
    assert _drop(pg, '#deck-pfile .pfp-pic', "", "onpage.png") \
        == "images/onpage.png"
    _show(pg, "d:Climate - Intro")
    # the tree: the folder under the pointer
    assert _drop(pg, '#pjt-list .pjt-row', "drafts", "ontree.png") \
        == "drafts/ontree.png"
    # ...and All images, the button under the tree, is the images folder
    assert _drop(pg, '#pjt-all-images', "All images", "allimg.png") \
        == "images/allimg.png"
    # a folder dropped: walked into folders, hidden files left out
    pg.evaluate("([b])=>Promise.all([__jvPut('walk/a.png',b),"
                "__jvPut('walk/sub/b.bib',null,'@misc{k,title={T}}'),"
                "__jvPut('walk/.hidden.png',b)])", [B64["small"]])
    pg.evaluate("async()=>SemApp.projDropHandles('images',[await __jvDir('walk')])")
    pg.wait_for_function("SemApp.projFiles().some(f=>f.path==='images/walk/sub/b.bib')",
                         timeout=8000)
    paths = [f["path"] for f in pg.evaluate("SemApp.projFiles()")]
    assert "images/walk/a.png" in paths
    assert not any(".hidden" in p for p in paths)
    assert "images/walk/sub" in pg.evaluate("SemApp.projDirs()")


SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20">'
       '<text x="2" y="15">−1.5</text></svg>')


def test_figures_from_a_notebook_are_kept_and_refreshed(page):
    pg = page
    # the example notebook, opened behind the editor (its page carries it
    # rendered: no Python)
    pg.evaluate("SemApp.openPath('example_climate_analysis.ipynb',false,true)")
    pg.wait_for_function("""()=>SemApp.order.some(s=>SemApp.shells[s]
      &&!SemApp.shells[s].asleep&&SemApp.shells[s].el
      .querySelector('.card .figframe img'))""", timeout=60000)
    time.sleep(1.0)
    if pg.evaluate("SemApp.projOn()") != "Climate":
        pg.evaluate("SemApp.deckOpen('Climate - Intro')")
        pg.wait_for_function("SemApp.projOn()==='Climate'", timeout=10000)
    got = pg.evaluate("""()=>{
      const stem=SemApp.order.find(s=>SemApp.shells[s]&&!SemApp.shells[s].asleep);
      const el=SemApp.shells[stem].el;
      const cards=[...el.querySelectorAll('.card[data-anchor]')].filter(c=>
        c.querySelector('.figframe img')&&!c.querySelector('.figpager'));
      return {stem,anchors:cards.slice(0,3).map(c=>c.getAttribute('data-anchor'))};
    }""")
    stem, anchors = got["stem"], got["anchors"]
    assert stem and len(anchors) == 3, got
    png = _data(SQUARE)
    pg.evaluate("""([stem,an,svg,png])=>{
      const el=SemApp.shells[stem].el;
      const card=a=>el.querySelector('.card[data-anchor="'+a+'"]');
      card(an[0]).querySelector('.figframe').innerHTML=svg;
      const f1=card(an[1]).querySelector('.figframe');
      f1.className='figframe plotframe';
      f1.innerHTML='<div class="plotly-embed"></div>';
      f1.firstChild.setAttribute('data-plotly',JSON.stringify({data:[{y:[1,2]}],
        layout:{width:300,height:200}}));
      window.Plotly={toImage:(spec,o)=>{window.__plo=o;return Promise.resolve(png);}};
    }""", [stem, anchors, SVG, png])
    pg.evaluate("SemApp.projNbPick('figures')")
    pg.wait_for_function("!!document.querySelector('#pjt-nbpick .pjt-nbtile')")
    refs = [stem + "::" + a for a in anchors]
    tile = '#pjt-nbpick .pjt-nbtile[data-ref="{}"]'
    assert pg.evaluate("""(s)=>{const t=document.querySelector(s);
      return !!t.querySelector('.pjt-plotly')
        &&t.textContent.includes('Plotly figure')}""",
                       tile.format(refs[1]))
    for r in refs:
        pg.evaluate("(s)=>document.querySelector(s).scrollIntoView({block:'center'})",
                    tile.format(r))
        click(pg, tile.format(r))
    pg.wait_for_function("""()=>SemApp.projFiles().filter(f=>f.from&&
      f.from.k==='nb').length===3""", timeout=15000)
    nb = {f["from"]["ref"]: f for f in pg.evaluate("SemApp.projFiles()")
          if f.get("from", {}).get("k") == "nb"}
    svg_f, plo_f, img_f = nb[refs[0]], nb[refs[1]], nb[refs[2]]
    assert svg_f["path"].startswith("figures/") and svg_f["path"].endswith(".svg")
    data = pg.evaluate("id=>SemApp.projBlob(id)", svg_f["id"])
    assert data.startswith("data:image/svg+xml;base64,")
    assert "−1.5" in base64.b64decode(data.split(",", 1)[1]).decode("utf-8")
    assert plo_f["path"].endswith(".png")
    assert pg.evaluate("id=>SemApp.projBlob(id)", plo_f["id"]) == png
    assert pg.evaluate("window.__plo") == {"format": "png", "width": 300,
                                           "height": 200, "scale": 2}
    assert pg.evaluate("""(s)=>document.querySelector(s).textContent""",
                       tile.format(refs[2])).find("Added ✓ figures/") >= 0
    assert img_f["from"]["nbtitle"] and img_f["from"]["sig"]
    # the notebook's figure changes: the check says so, Refresh reads it
    pg.evaluate("""([stem,a,png])=>{
      const im=SemApp.shells[stem].el.querySelector('.card[data-anchor="'+a+'"]'
        +' .figframe img');
      im.setAttribute('data-jvsrc',png);im.setAttribute('src',png);
      document.dispatchEvent(new CustomEvent('sem:shell',{detail:{stem,
        el:SemApp.shells[stem].el,data:SemApp.shells[stem].data}}));
    }""", [stem, anchors[2], _data(WIDE)])
    pg.wait_for_function("id=>SemApp.projSrcState(id)==='changed'",
                         arg=img_f["id"], timeout=5000)
    pg.evaluate("id=>SemApp.projSrcRefresh(id)", img_f["id"])
    pg.wait_for_function("async ([id,d])=>(await SemApp.projBlob(id))===d",
                         arg=[img_f["id"], _data(WIDE)], timeout=8000)
    assert pg.evaluate("id=>SemApp.projSrcState(id)", img_f["id"]) == "same"
    # the picker again: a figure in the project says where, and the button's
    # own words for reading it again
    pg.evaluate("SemApp.projNbPick('figures')")
    pg.wait_for_function("!!document.querySelector('#pjt-nbpick .pjt-nbtile')")
    assert pg.evaluate("""(s)=>document.querySelector(s).textContent""",
                       tile.format(refs[2])).endswith(
        "In the project as " + img_f["path"] + " — Refresh from notebook")


def test_what_a_project_refuses(page):
    pg = page
    pg.evaluate("""()=>SemApp.projUploadMany('',[
      {file:new File(['%PDF-1.4'],'fig.pdf')},{file:new File(['x'],'run.nc')}])""")
    said = _wait_toast(pg, "Not added: fig.pdf, run.nc")
    assert "a project keeps pictures, .bib and text" in said
    assert not any(f["path"] in ("fig.pdf", "run.nc")
                   for f in pg.evaluate("SemApp.projFiles()"))
    # text of a name the project does not list is text all the same (a
    # .tex, a .py); a file that is not text is refused by its name
    pg.evaluate("""()=>SemApp.projUploadMany('',[
      {file:new File(['% a LaTeX file'],'main.tex')},
      {file:new File(['print(1)'],'plot.py')},
      {file:new File([new Uint8Array([1,0,2,0])],'blob.dat')}])""")
    _wait_toast(pg, "Not added: blob.dat")
    paths = {f["path"]: f for f in pg.evaluate("SemApp.projFiles()")}
    assert paths["main.tex"]["text"] == "% a LaTeX file"
    assert paths["main.tex"]["type"] == "text/plain"
    assert paths["plot.py"]["text"] == "print(1)"
    assert "blob.dat" not in paths
    # a group of documents stores nothing, not even a picture's bytes
    n = pg.evaluate(BLOB_KEYS)
    keys = pg.evaluate("""([b])=>{const bin=atob(b),u=new Uint8Array(bin.length);
      for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      return SemApp.projUploadInto('Notes','',
        [{file:new File([u],'g.png',{type:'image/png'})}]);}""", [B64["small"]])
    assert keys == []
    _wait_toast(pg, "Make a project first")
    time.sleep(0.5)
    assert pg.evaluate(BLOB_KEYS) == n
    # a .bib kept in step with a file can still be typed in (which unties
    # it), and an edit still waiting when Refresh from source is pressed
    # gives way to what the source gives
    pg.evaluate("([p])=>__jvPut(p,null,'@misc{one,title={One}}')", ["src/refs.bib"])
    fid = pg.evaluate("__jvUp('src/refs.bib','')")
    _show(pg, "f:" + fid)
    assert not pg.evaluate("document.getElementById('pfp-src').readOnly")
    assert "Updates from refs.bib" in pg.inner_text("#pfp-from")
    pg.evaluate("""()=>{const t=document.getElementById('pfp-src');
      t.value='WIPED';t.dispatchEvent(new Event('input'));}""")
    pg.evaluate("([p])=>__jvPut(p,null,'@misc{two,title={Two}}')", ["src/refs.bib"])
    pg.evaluate("id=>SemApp.projSrcRefresh(id)", fid)
    time.sleep(1.2)
    f = [x for x in pg.evaluate("SemApp.projFiles()") if x["id"] == fid][0]
    assert f["text"] == "@misc{two,title={Two}}"
    assert pg.evaluate("document.getElementById('pfp-src').value") \
        == "@misc{two,title={Two}}"
    # Replace takes the same kind of file: a PDF is refused for the .bib
    # and for a picture, and neither changes
    pg.evaluate("([p])=>__jvPut(p,null,'%PDF-1.4 binary')", ["src/paper.pdf"])
    pg.evaluate("window.__jvPick=['src/paper.pdf']")
    _show(pg, "d:Climate - Intro")
    for row, kind in (("refs.bib", "a .bib or text file"),
                      ("map.png", "a picture")):
        click(pg, "#pjt-list .pjt-row", 0, row, button="right")
        click(pg, "#pjt-replace")
        said = _wait_toast(pg, "Not replaced: paper.pdf")
        assert kind in said, said
        pg.evaluate("document.getElementById('deck-toast').hidden=true")
    f = [x for x in pg.evaluate("SemApp.projFiles()") if x["id"] == fid][0]
    assert f["text"] == "@misc{two,title={Two}}" and f["from"]["name"] == "refs.bib"
    assert _file(pg, "images/map.png")["type"] == "image/png"
    assert pg.evaluate("SemApp.projBlob('fimg1')").startswith("data:image/png")
    # typing in it, and letting the edit land, unties it and keeps the words
    _show(pg, "f:" + fid)
    assert pg.evaluate("!!document.getElementById('pfp-from')")
    pg.evaluate("""()=>{const t=document.getElementById('pfp-src');
      t.value='@misc{three,title={Three}}';t.dispatchEvent(new Event('input'));}""")
    _wait_toast(pg, "Changed here, so")
    f = [x for x in pg.evaluate("SemApp.projFiles()") if x["id"] == fid][0]
    assert f["text"] == "@misc{three,title={Three}}" and not f.get("from")
    assert not pg.evaluate("!!document.getElementById('pfp-from')")
    assert pg.evaluate("document.getElementById('pfp-src').value") \
        == "@misc{three,title={Three}}"


def test_a_project_on_disk_never_writes_over_a_change_made_there(page):
    pg = page
    pg.evaluate("window.showDirectoryPicker=()=>navigator.storage.getDirectory()")
    pg.evaluate("document.getElementById('pjt-settings').click()")
    pg.wait_for_function("!!document.getElementById('deck-folder')")
    click(pg, "#fc-save-folder")
    pg.fill("#ask-in", "disk")
    click(pg, "#ask-ok")
    pg.wait_for_function("""async()=>{try{await __jvAt('disk.junoview/images/map.png');
      await __jvAt('disk.junoview/group.junoview.html');return true;}
      catch(e){return false;}}""", timeout=15000)
    time.sleep(1.0)
    # images/map.png rewritten outside, while it was changed here too
    pg.evaluate("([b])=>__jvPut('disk.junoview/images/map.png',b)", [B64["wide"]])
    pg.evaluate("SemApp.projDirtyMark('fimg1')")
    pg.evaluate("""([b])=>{const bin=atob(b),u=new Uint8Array(bin.length);
      for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      return SemApp.projUploadMany('images',
        [{file:new File([u],'other.png',{type:'image/png'})}]);}""", [B64["small"]])
    said = _wait_toast(pg, "images/map.png changed on disk; the disk copy was kept",
                       timeout=12000)
    assert said
    pg.wait_for_function("""async()=>{try{
      await __jvAt('disk.junoview/images/other.png');
      return true;}catch(e){return false;}}""", timeout=8000)
    assert pg.evaluate("__jvRead('disk.junoview/images/map.png')") == B64["wide"]
    pg.wait_for_function("async (d)=>(await SemApp.projBlob('fimg1'))===d",
                         arg=_data(WIDE), timeout=8000)
    # ...and its uses (Methods, closed) take it
    pg.wait_for_function(f"""async ()=>{{const d=await ({STORED})(
      'Climate - Methods');let ok=false;(d.slides||[]).forEach(s=>
      (s.annots||[]).forEach(a=>{{if(a.pf==='fimg1'&&a.src==={json.dumps(
        _data(WIDE))}) ok=true;}}));return ok;}}""", timeout=8000)
    # a picture whose bytes went missing: said, and the group file written
    fid = pg.evaluate("""async([b])=>{const bin=atob(b),u=new Uint8Array(bin.length);
      for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      const k=await SemApp.projUploadMany('images',
        [{file:new File([u],'lost.png',{type:'image/png'})}]);
      const id=k[0].slice(2);await SemApp.projBlobDrop(id);
      /* (the Files pane may have been reading it as it went) */
      await new Promise(r=>setTimeout(r,250));
      await SemApp.projBlobDrop(id);return id;}""",
                      [_pic_for("lost.png")])
    assert fid
    _wait_toast(pg, "images/lost.png was not saved", timeout=12000)
    pg.wait_for_function("""async()=>{const f=await (await __jvAt(
      'disk.junoview/group.junoview.html')).getFile();
      return (await f.text()).includes('images/lost.png');}""", timeout=8000)
    # the window back in front: a picture changed in the folder is read in
    # and its uses refresh; a picture put there joins the project
    time.sleep(1.5)
    pg.evaluate("([a,b])=>Promise.all([__jvPut('disk.junoview/images/map.png',a),"
                "__jvPut('disk.junoview/images/new.png',b)])",
                [B64["square"], B64["small"]])
    pg.evaluate("SemApp.projDiskRecheck()")
    pg.wait_for_function("SemApp.projFiles().some(f=>f.path==='images/new.png')",
                         timeout=10000)
    pg.wait_for_function(f"""async ()=>{{const d=await ({STORED})(
      'Climate - Methods');let ok=false;(d.slides||[]).forEach(s=>
      (s.annots||[]).forEach(a=>{{if(a.pf==='fimg1'&&a.src==={json.dumps(
        _data(SQUARE))}) ok=true;}}));return ok;}}""", timeout=10000)
    assert pg.evaluate("__jvRead('disk.junoview/images/map.png')") \
        == B64["square"]


# every toast said, in order (one can replace another before a poll sees it)
TOASTS = """()=>{window.__toasts=[];const t=document.getElementById('deck-toast');
  new MutationObserver(()=>{if(!t.hidden&&t.textContent
    &&window.__toasts[window.__toasts.length-1]!==t.textContent)
    window.__toasts.push(t.textContent);}).observe(t,{childList:true,
    subtree:true,characterData:true,attributes:true});return 1;}"""


def _said(pg, words, timeout=12000):
    pg.wait_for_function("(w)=>window.__toasts.some(t=>t.includes(w))",
                         arg=words, timeout=timeout)
    return [t for t in pg.evaluate("window.__toasts") if words in t][0]


def _save_into(pg, name):
    """the project saved into a new folder `name`.junoview (OPFS)"""
    pg.evaluate("window.showDirectoryPicker=()=>navigator.storage.getDirectory()")
    pg.evaluate("document.getElementById('pjt-settings').click()")
    pg.wait_for_function("!!document.getElementById('deck-folder')")
    click(pg, "#fc-save-folder")
    pg.fill("#ask-in", name)
    click(pg, "#ask-ok")
    pg.wait_for_function("""async(n)=>{try{
      await __jvAt(n+'.junoview/images/map.png');
      await __jvAt(n+'.junoview/group.junoview.html');return true;}
      catch(e){return false;}}""", arg=name, timeout=15000)
    time.sleep(1.2)
    pg.keyboard.press("Escape")
    pg.wait_for_function("!document.getElementById('deck-folder')")
    time.sleep(0.4)


def _on_disk(pg, path):
    return pg.evaluate("async p=>{try{await __jvAt(p);return true;}"
                       "catch(e){return false;}}", path)


GROUP_TEXT = """async (n)=>(await (await __jvAt(n+
  '.junoview/group.junoview.html')).getFile()).text()"""


def test_a_name_taken_on_disk_is_never_written_over_or_swept(page):
    """A picture renamed onto the name of a file the project does not know,
    in its folder on disk, must not delete the picture's own file or name
    the other file as the project's. Rename says the name is taken there; a
    move onto such a name saves the picture under a free name, deleting
    nothing."""
    pg = page
    _save_into(pg, "clash")
    mine = pg.evaluate("__jvRead('clash.junoview/images/map.png')")
    blob = pg.evaluate("SemApp.projBlob('fimg1')")
    pg.evaluate("([b])=>__jvPut('clash.junoview/images/clash.png',b)", [B64["small"]])
    click(pg, "#pjt-list .pjt-row", 0, "map.png", button="right")
    click(pg, ".vw-opt", 0, "Rename")
    pg.fill("#ask-in", "clash.png")
    click(pg, "#ask-ok")
    _wait_toast(pg, "in the project’s folder on disk already")
    assert _file(pg, "images/map.png")["id"] == "fimg1"
    time.sleep(1.5)
    assert _on_disk(pg, "clash.junoview/images/map.png")
    assert pg.evaluate("__jvRead('clash.junoview/images/clash.png')") == B64["small"]
    # moved onto a name a file of its own has there: a free name instead
    pg.evaluate(TOASTS)
    pg.evaluate("([b])=>__jvPut('clash.junoview/other/map.png',b)", [B64["wide"]])
    assert pg.evaluate("SemApp.projMoveTo('f:fimg1','other')")
    said = _said(pg, "the project’s file was saved as other/map 2.png")
    assert said.startswith("other/map.png was already on disk")
    pg.wait_for_function("SemApp.projFiles().some(f=>f.id==='fimg1'"
                         "&&f.path==='other/map 2.png')", timeout=8000)
    pg.wait_for_function(f"""async()=>{{const t=await ({GROUP_TEXT})('clash');
      return t.includes('other/map 2.png')&&!t.includes('"other/map.png"');}}""",
                         timeout=8000)
    assert pg.evaluate("__jvRead('clash.junoview/other/map.png')") == B64["wide"]
    assert pg.evaluate("__jvRead('clash.junoview/other/map 2.png')") == mine
    # the window back in front: the picture keeps its own bytes
    pg.evaluate("SemApp.projDiskRecheck()")
    time.sleep(2.0)
    assert pg.evaluate("SemApp.projBlob('fimg1')") == blob
    assert _file(pg, "other/map 2.png")["id"] == "fimg1"


# the next createWritable on a file of this name fails, once
FAIL_ONCE = """(name)=>{const P=FileSystemFileHandle.prototype;
  if(!window.__cw) window.__cw=P.createWritable;
  window.__fail=name;
  P.createWritable=function(){
    if(this.name===window.__fail){window.__fail='';
      return Promise.reject(new Error('locked'));}
    return window.__cw.apply(this,arguments);};return 1;}"""


def test_a_failed_write_still_owes_its_files_and_keeps_its_stamps(page):
    """A failed write must still owe its files (the next write must not
    skip them as already on disk), and one that failed after writing a file
    must keep that file's stamp (otherwise the next edit is taken for a
    change made on disk, and the disk's older copy is read back over it)."""
    pg = page
    _save_into(pg, "fail")
    pg.evaluate(TOASTS)
    pg.evaluate("([p,b])=>__jvPut(p,b)", ["src/fw.png", B64["square"]])
    fid = pg.evaluate("__jvUp('src/fw.png','images')")
    pg.wait_for_function("""async(b)=>{try{return (await __jvRead(
      'fail.junoview/images/fw.png'))===b;}catch(e){return false;}}""",
                         arg=B64["square"], timeout=10000)
    time.sleep(1.0)
    # the file's own write fails: it is still owed, and the next write has it
    pg.evaluate("([p,b])=>__jvPut(p,b)", ["src/fw.png", B64["wide"]])
    pg.evaluate(FAIL_ONCE, "fw.png")
    pg.evaluate("id=>SemApp.projSrcRefresh(id)", fid)
    _said(pg, "Could not save the project: locked")
    assert pg.evaluate("__jvRead('fail.junoview/images/fw.png')") == B64["square"]
    time.sleep(0.5)
    pg.evaluate("""([b])=>{const bin=atob(b),u=new Uint8Array(bin.length);
      for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      return SemApp.projUploadMany('images',
        [{file:new File([u],'later.png',{type:'image/png'})}]);}""", [B64["small"]])
    pg.wait_for_function("""async(b)=>{try{return (await __jvRead(
      'fail.junoview/images/fw.png'))===b;}catch(e){return false;}}""",
                         arg=B64["wide"], timeout=12000)
    time.sleep(1.0)
    # the group file's write fails after the picture is written: its stamp
    # is kept, and the next change is written, not taken for a disk change
    pg.evaluate("([p,b])=>__jvPut(p,b)", ["src/fw.png", B64["small"]])
    pg.evaluate("window.__toasts=[]")
    pg.evaluate(FAIL_ONCE, "group.junoview.html")
    pg.evaluate("id=>SemApp.projSrcRefresh(id)", fid)
    _said(pg, "Could not save the project: locked")
    assert pg.evaluate("__jvRead('fail.junoview/images/fw.png')") == B64["small"]
    time.sleep(0.5)
    pg.evaluate("([p,b])=>__jvPut(p,b)", ["src/fw.png", B64["square"]])
    pg.evaluate("id=>SemApp.projSrcRefresh(id)", fid)
    pg.wait_for_function("""async(b)=>{try{return (await __jvRead(
      'fail.junoview/images/fw.png'))===b;}catch(e){return false;}}""",
                         arg=B64["square"], timeout=12000)
    time.sleep(1.0)
    assert not [t for t in pg.evaluate("window.__toasts") if "changed on disk" in t]
    assert pg.evaluate("id=>SemApp.projBlob(id)", fid) == _data(SQUARE)


def test_files_found_in_a_folder_on_disk_are_taken_in_with_care(page):
    """A large .csv a notebook wrote into the folder must not be read whole
    into the project, and a folder opened again from Home must not take in
    every file that has sat in it untracked since it was first opened. Text
    past what an upload keeps is left out and named; only what is new since
    the folder was last read joins the project."""
    pg = page
    _save_into(pg, "big")
    pg.evaluate(TOASTS)
    pg.evaluate("""()=>Promise.all([
      __jvPut('big.junoview/data/run.csv',null,'1,'.repeat(3000000)),
      __jvPut('big.junoview/notes/small.txt',null,'a note')])""")
    pg.evaluate("SemApp.projDiskRecheck()")
    said = _said(pg, "too large")
    assert "data/run.csv" in said
    pg.wait_for_function("SemApp.projFiles().some(f=>f.path==='notes/small.txt')",
                         timeout=8000)
    assert not _file(pg, "data/run.csv")
    # a folder opened for the first time takes in none of the files beside
    # its presentations; opened again after its presentation's file was
    # saved, still none
    talk = json.dumps(deck("Talk one", 1))
    pg.evaluate("""([t,b])=>Promise.all([__jvPut('teach/talk.junoview',null,t),
      __jvPut('teach/old/fig1.png',b),__jvPut('teach/notes.txt',null,'n')])""",
                [talk, B64["small"]])
    pg.evaluate("async()=>{SemApp.deckOpenFolderDir(await __jvDir('teach'));}")
    pg.wait_for_function("SemApp.projOn()&&SemApp.projOn()!=='Climate'",
                         timeout=15000)
    time.sleep(2.0)
    teach = pg.evaluate("SemApp.projOn()")
    assert pg.evaluate("SemApp.projFiles().map(f=>f.path)") == []
    pg.evaluate("([t])=>__jvPut('teach/talk.junoview',null,t)", [talk])
    time.sleep(0.3)
    pg.evaluate("async()=>{SemApp.deckOpenFolderDir(await __jvDir('teach'));}")
    time.sleep(3.0)
    assert pg.evaluate("SemApp.projOn()") == teach   # the same project, read again
    assert pg.evaluate("SemApp.projFiles().map(f=>f.path)") == []
    assert not [t for t in pg.evaluate("window.__toasts")
                if "found in the project’s folder: old" in t]


IDB_PUT = """async ([k,v,path])=>{
  if(path) v=await __jvAt(path);
  const db=await new Promise((r,j)=>{const q=indexedDB.open('junoview');
    q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});
  await new Promise((r,j)=>{const t=db.transaction('handles','readwrite');
    t.objectStore('handles').put(v,k);t.oncomplete=r;t.onerror=()=>j(t.error);});
  db.close();return 1;}"""

IDB_HAS = """async (k)=>{
  const db=await new Promise((r,j)=>{const q=indexedDB.open('junoview');
    q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});
  const v=await new Promise((r,j)=>{const t=db.transaction('handles',
    'readonly');const q=t.objectStore('handles').get(k);
    q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});
  db.close();return v!==undefined;}"""


def test_every_use_catches_up_and_update_says_what_it_did_not_compare(page):
    """After Replace and Not now, Refresh all and Refresh from source must
    not say every file matched its source while the slide keeps the old
    picture. Update must not call a picture whose file only needs the
    browser's permission again "could not be found". A refresh must not
    delete the full-size original that a copy of the picture shares."""
    pg = page
    pg.evaluate(TOASTS)
    pg.evaluate("([a,b,c])=>Promise.all([__jvPut('src/a.png',a),"
                "__jvPut('src/b.png',b),__jvPut('src/c.png',c)])",
                [B64["square"], B64["wide"], B64["small"]])
    fid = pg.evaluate("__jvUp('src/a.png','images')")
    _show(pg, "d:Climate - Intro")
    pg.wait_for_function("SemApp.deckState().name==='Climate - Intro'")
    _put_on_slide(pg, fid)
    # the use keeps a full-size original, which a copy without a file shares
    pg.evaluate(IDB_PUT, ["okey:t979", _data(SQUARE), ""])
    pg.evaluate("""(id)=>{const p=SemApp.deckPres();
      p.slides.forEach(s=>{const add=[];(s.annots||[]).forEach(a=>{
        if(a.pf!==id) return;a.okey='okey:t979';
        const c=JSON.parse(JSON.stringify(a));delete c.pf;c.x=(c.x||0)+5;
        add.push(c);});s.annots=(s.annots||[]).concat(add);});}""", fid)

    def replace_not_now(src):
        _show(pg, "f:" + fid)
        pg.evaluate("p=>{window.__jvPick=[p];}", src)
        click(pg, "#pfp-from .dbtn", 0, "Replace")
        pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
        click(pg, "#ask-cancel")
        time.sleep(0.4)
        _show(pg, "d:Climate - Intro")

    replace_not_now("src/b.png")
    assert _uses_src(pg, fid) == [_data(SQUARE)]
    pg.evaluate("SemApp.projSrcRefreshAll()")
    _said(pg, "of the project’s pictures refreshed")
    assert _uses_src(pg, fid) == [_data(WIDE)]
    assert pg.evaluate(IDB_HAS, "okey:t979")
    # Refresh from source, the source unchanged, still brings the use along
    replace_not_now("src/c.png")
    pg.evaluate("id=>SemApp.projSrcRefresh(id)", fid)
    _said(pg, "has not changed since Junoview last read the file: 1 use of "
              "a.png refreshed")
    assert _uses_src(pg, fid) == [_data(SMALL)]
    # Update with the file's permission lapsed: not compared, and said so
    pg.evaluate("""()=>{const P=FileSystemHandle.prototype;
      window.__perm=[P.queryPermission,P.requestPermission];
      P.queryPermission=async()=>'prompt';}""")
    pg.evaluate("SemApp.deckUpdateFigures('Climate - Intro')")
    said = _said(pg, "needs you to allow reading its file")
    assert "could not be found" not in said, said
    assert "a.png" in said and "that was compared" in said, said
    pg.evaluate("""()=>{const P=FileSystemHandle.prototype;
      P.queryPermission=window.__perm[0];P.requestPermission=window.__perm[1];}""")


def test_a_picture_kept_as_a_file_from_a_slide_is_not_called_changed(page):
    """Save as file on a picture added to a slide from a file of this
    computer ties the new file to that file with its time and size, so the
    check does not call it changed at once."""
    pg = page
    pg.evaluate("([p,b])=>__jvPut(p,b)", ["src/inside.png", B64["square"]])
    pg.evaluate(IDB_PUT, ["fk:t979", None, "src/inside.png"])
    _show(pg, "d:Climate - Intro")
    pg.wait_for_function("SemApp.deckState().name==='Climate - Intro'")
    pg.evaluate("""(d)=>{const s=SemApp.deckPres().slides[0];
      s.annots=(s.annots||[]).concat([{k:'image',x:20,y:20,w:30,h:30,src:d,
        fkey:'fk:t979',fname:'inside.png'}]);}""", _data(SQUARE))
    _show(pg, "g:images")
    pg.evaluate("""()=>{const r=[...document.querySelectorAll(
      '#pfp-images .pfp-inside')].find(x=>x.textContent.includes('inside.png'));
      [...r.querySelectorAll('.dbtn')].find(b=>/Save as file/.test(
        b.textContent)).click();}""")
    pg.wait_for_function("""SemApp.projFiles().some(f=>f.from&&
      f.from.name==='inside.png')""", timeout=8000)
    f = [x for x in pg.evaluate("SemApp.projFiles()")
         if x.get("from", {}).get("name") == "inside.png"][0]
    assert f["from"]["size"] == len(SQUARE) and f["from"]["mod"] > 0
    pg.evaluate("SemApp.projSrcCheckNow()")
    time.sleep(0.6)
    assert pg.evaluate("id=>SemApp.projSrcState(id)", f["id"]) == "same"


PROBE = Path(__file__).with_name("ribbon_fit_probe.js")


TREE_ROWS = """()=>[...document.querySelectorAll('#pjt .pjt-h')].map(h=>
  [...h.children].filter(c=>c.getClientRects().length).map(c=>
    [c.id||c.className,Math.round(c.getBoundingClientRect().top)]))"""

OFF_THE_PAGE = """()=>{const ov=document.getElementById('deck-pfile');
  const R=ov.getBoundingClientRect().right;
  return [...ov.querySelectorAll('button')].filter(b=>b.getClientRects().length
    &&b.getBoundingClientRect().right>R+0.5).map(b=>b.textContent.trim());}"""


def test_the_trees_rows_and_all_images_fit_at_the_owners_widths(page):
    """No row of the tree's header wraps. All images, with a picture tied to a
    file, keeps every button on the page at 1320 and 1280: Add notebook figure
    must not wrap onto a line of its own, and a picture's Refresh from
    source must not push every row's buttons past the edge."""
    pg = page
    pg.evaluate("([p,b])=>__jvPut(p,b)", ["src/fit.png", B64["square"]])
    assert pg.evaluate("__jvUp('src/fit.png','images')")
    _show(pg, "g:images")
    for w in (1320, 1280, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 800})
        time.sleep(0.5)
        # (Add existing and Add notebook figure are File control's now: the
        # tree's header keeps them off, so only the wrap is checked here)
        rows = pg.evaluate(TREE_ROWS)
        for row in rows:
            tops = [t for _, t in row]
            assert not tops or max(tops) - min(tops) <= 4, (w, rows)
        if w >= 1280:
            assert pg.evaluate(OFF_THE_PAGE) == [], w
    # one Refresh on the row, which reads the source again
    assert pg.evaluate("""()=>{const r=document.querySelector(
      '#pfp-images .pfp-img-row.pfp-file');
      return [...r.querySelectorAll('.dbtn')].filter(b=>
        /Refresh/.test(b.textContent)).map(b=>b.textContent.trim())}"""
                       ) == ["Refresh"]


def test_file_controls_ribbon_with_notebook_figure_never_wraps(page):
    """The File control tab has Add notebook figure (words and an icon), and at
    laptop widths its row still never wraps."""
    pg = page
    pg.evaluate("document.getElementById('pjt-settings').click()")
    pg.wait_for_function("!!document.getElementById('deck-folder')")
    time.sleep(0.5)
    pg.add_script_tag(content=PROBE.read_text(encoding="utf-8"))
    pg.evaluate("window.__rbnWords()")
    bad: list[str] = []
    for w in (1320, 1280, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 800})
        pg.evaluate("window.__rbnSettle()")
        time.sleep(0.3)
        assert pg.evaluate("""()=>{const b=document.getElementById('fc-from-nb');
          const g=b&&b.closest('.rbn-grp');
          return !!b&&!!g&&g.getClientRects().length>0
            &&(b.getClientRects().length===0
               ||(/Add notebook figure/.test(b.textContent)
                  &&!!b.querySelector('svg,i')));}""")
        r = pg.evaluate("t=>window.__rbnProbe(t)", f"File control {w}")
        bad += r["bad"]
    assert not bad, "\n".join(bad[:20])
    # the notebook figure door on the tree, beside Add existing, with the
    # same words as File control's
    assert pg.evaluate("""()=>{const b=document.getElementById('pjt-nb');
      return !!b&&b.closest('.pjt-hadd')&&/Add notebook figure/.test(b.textContent)}""")


SHOWN = "(s)=>{const o=document.querySelector(s);return !!o&&!o.hidden;}"


def test_escape_closes_the_pickers_from_the_folder_list_or_the_heading(page):
    """Figures from notebooks and Insert › Project image close on Escape
    with their "into [folder]" list focused (the list must not keep every
    key to itself), and after a click on the heading Escape must not step
    the editor's own ladder, dropping the slide's selection, under a picker
    left open."""
    pg = page
    _show(pg, "d:Climate - Intro")
    pg.wait_for_function("SemApp.deckState().name==='Climate - Intro'")
    # Project image is From files, its list of files beside the search
    pickers = (("SemApp.projNbPick('figures')", "#pjt-nbpick", "#pjt-nbpick-dir"),
               ("document.getElementById('et-pimage').click()", "#pic-pick",
                "#pic-pick-in"))
    for opener, sel, dirsel in pickers:
        # the folder list focused, as it is after a folder is picked
        pg.evaluate(opener)
        pg.wait_for_function(SHOWN, arg=sel, timeout=5000)
        pg.evaluate("(s)=>document.querySelector(s).focus()", dirsel)
        assert pg.evaluate("(s)=>document.activeElement===document.querySelector(s)",
                           dirsel)
        pg.keyboard.press("Escape")
        pg.wait_for_function("(s)=>{const o=document.querySelector(s);"
                             "return !o||o.hidden;}", arg=sel, timeout=3000)
        # the heading clicked: the picker has the focus, and Escape closes it
        pg.evaluate(opener)
        pg.wait_for_function(SHOWN, arg=sel, timeout=5000)
        click(pg, sel + " .ovw-t")
        assert pg.evaluate("(s)=>document.activeElement===document.querySelector(s)",
                           sel)
        pg.keyboard.press("Escape")
        pg.wait_for_function("(s)=>{const o=document.querySelector(s);"
                             "return !o||o.hidden;}", arg=sel, timeout=3000)
    # the editor stayed where it was under the pickers
    assert pg.evaluate("SemApp.deckState().name") == "Climate - Intro"
    assert not pg.evaluate("document.getElementById('deck').hidden")


def _text(pg, fid):
    got = [f for f in pg.evaluate("SemApp.projFiles()") if f["id"] == fid]
    return got[0] if got else None


def test_a_tied_bibs_own_buttons_change_that_file_and_untie_it(page, tmp_path):
    """Every upload is kept in step with its file. On such a .bib's page,
    Add by hand and Add a .bib must write the entry into that file, not
    another .bib or the deck, and the Citations pane's Remove must work.
    Each changes the file the page shows, and unties it, as typing on the
    page does."""
    pg = page
    pg.evaluate(TOASTS)
    put = "([p,t])=>__jvPut(p,null,t)"
    pg.evaluate(put, ["src/hand.bib", "@misc{one,title={One}}"])
    pg.evaluate(put, ["src/more.bib", "@misc{two,title={Two}}"])
    pg.evaluate(put, ["src/drop.bib",
                      "@misc{gone,title={Gone}}\n\n@misc{stay,title={Stay}}\n"])
    hand = pg.evaluate("__jvUp('src/hand.bib','')")
    more = pg.evaluate("__jvUp('src/more.bib','')")
    drop = pg.evaluate("__jvUp('src/drop.bib','')")
    assert all(_text(pg, i)["from"]["k"] == "file" for i in (hand, more, drop))
    # Add reference on hand.bib's page (the Add reference form)
    _show(pg, "f:" + hand)
    click(pg, "#deck-pfile .pfp-acts .dbtn", 0, "Add reference")
    pg.wait_for_function("!document.getElementById('src-dlg').hidden")
    pg.fill("#src-title", "Typed in by hand")
    pg.fill("#src-key", "byhand1")
    click(pg, "#src-ok")
    pg.wait_for_function("""(id)=>{const f=SemApp.projFiles().find(x=>x.id===id);
      return f&&f.text.includes('byhand1')&&!f.from;}""", arg=hand, timeout=8000)
    _said(pg, "cite it as [@byhand1] (in the project’s references file)")
    # the button's own message says the file was untied, as typing does
    # (the untie message alone was replaced at once by "Added — …")
    got = _said(pg, "“hand.bib” no longer updates from hand.bib")
    assert "cite it as [@byhand1]" in got
    assert got.count("no longer") == 1
    assert not [f["path"] for f in pg.evaluate("SemApp.projFiles()")
                if f["id"] != hand and "byhand1" in (f.get("text") or "")]
    assert not pg.evaluate("!!(SemApp.deckPres().bib||{}).byhand1")
    assert "byhand1" in pg.evaluate("document.getElementById('pfp-src').value")
    # Import .bib on more.bib's page, named as the ribbon names it
    extra = tmp_path / "extra.bib"
    extra.write_text("@misc{extra1,title={From a file}}\n", encoding="utf-8")
    _show(pg, "f:" + more)
    with pg.expect_file_chooser() as fc:
        click(pg, "#deck-pfile .pfp-acts .dbtn", 0, "Import .bib")
    fc.value.set_files(str(extra))
    pg.wait_for_function("""(id)=>{const f=SemApp.projFiles().find(x=>x.id===id);
      return f&&f.text.includes('extra1')&&f.text.includes('two')&&!f.from;}""",
                         arg=more, timeout=8000)
    got = _said(pg, "“more.bib” no longer updates from more.bib")
    assert "Read 1 source from extra.bib" in got
    assert not pg.evaluate("!!(SemApp.deckPres().bib||{}).extra1")
    # Remove, in the Citations pane, of an entry of drop.bib
    _show(pg, "d:Climate - Intro")
    pg.wait_for_function("SemApp.deckState().name==='Climate - Intro'")
    pg.evaluate("SemDeckCite.pane(true)")
    pg.wait_for_function("""()=>[...document.querySelectorAll(
      '#citepane-body .ct-entry .ct-ref')].some(r=>r.title==='gone')""",
                         timeout=5000)
    pg.evaluate("""()=>{const r=[...document.querySelectorAll(
      '#citepane-body .ct-entry')].find(x=>x.querySelector('.ct-ref').title==='gone');
      [...r.querySelectorAll('.ct-btn')].find(b=>b.textContent.trim()==='Remove')
        .click();}""")
    pg.wait_for_function("""(id)=>{const f=SemApp.projFiles().find(x=>x.id===id);
      return f&&!f.text.includes('gone')&&f.text.includes('stay')&&!f.from;}""",
                         arg=drop, timeout=8000)
    # Remove says nothing of its own: the untie message stands, said once
    got = _said(pg, "Changed here, so “drop.bib” no longer updates from")
    time.sleep(0.3)
    assert [t for t in pg.evaluate("window.__toasts")
            if "“drop.bib” no longer updates" in t] == [got]
    assert not pg.evaluate("""()=>[...document.querySelectorAll(
      '#citepane-body .ct-entry .ct-ref')].some(r=>r.title==='gone')""")


TEXT_AT = """async (p)=>{try{return await (await (await __jvAt(p)).getFile())
  .text();}catch(e){return null;}}"""


def test_a_look_at_the_folder_never_stamps_over_an_edit_still_owed(page):
    """A text file changed here whose write failed, then changed on disk
    too, must not be stamped by the window's look at the folder without
    being read. Otherwise the next write goes over the change made outside,
    and "the disk copy was kept" never appears."""
    pg = page
    _save_into(pg, "held")
    pg.evaluate(TOASTS)
    pg.evaluate("""()=>SemApp.projUploadMany('',
      [{file:new File(['v1'],'held.txt',{type:'text/plain'})}])""")
    pg.wait_for_function(f"async()=>(await ({TEXT_AT})('held.junoview/held.txt'))"
                         "==='v1'", timeout=10000)
    time.sleep(1.0)
    fid = _file(pg, "held.txt")["id"]
    # changed here; its write fails, so the change is still owed
    pg.evaluate(FAIL_ONCE, "held.txt")
    _show(pg, "f:" + fid)
    pg.evaluate("""()=>{const t=document.getElementById('pfp-src');
      t.value='typed here';t.dispatchEvent(new Event('input'));}""")
    _said(pg, "Could not save the project: locked")
    assert pg.evaluate(TEXT_AT, "held.junoview/held.txt") == "v1"
    time.sleep(0.6)
    # changed on disk as well, and the window looks at the folder again
    pg.evaluate("()=>__jvPut('held.junoview/held.txt',null,'changed outside')")
    pg.evaluate("SemApp.projDiskRecheck()")
    time.sleep(1.5)
    assert _text(pg, fid)["text"] == "typed here"   # not read over the edit
    # the next write keeps the disk copy, and reads it in
    pg.evaluate("""()=>SemApp.projUploadMany('',
      [{file:new File(['x'],'later.txt',{type:'text/plain'})}])""")
    _said(pg, "held.txt changed on disk; the disk copy was kept")
    pg.wait_for_function(f"async()=>(await ({TEXT_AT})('held.junoview/later.txt'))"
                         "==='x'", timeout=10000)
    assert pg.evaluate(TEXT_AT, "held.junoview/held.txt") == "changed outside"
    pg.wait_for_function("(id)=>SemApp.projFiles().some(f=>f.id===id"
                         "&&f.text==='changed outside')", arg=fid, timeout=8000)


def _boot2(ctx, url, errors):
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'"
                         "&&typeof SemApp.winState==='function'",
                         timeout=60000)
    time.sleep(0.8)
    pg.evaluate("() => {" + OPFS + " return 1;}")
    return pg


def test_a_refresh_reaches_the_window_holding_the_file(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib = site
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(INIT)
    errors: list[str] = []
    try:
        a = _boot(ctx, url, errors)
        _open_library(a, lib)
        b = _boot2(ctx, url, errors)
        b.evaluate("n=>SemApp.deckFolderOpen('Climate',n)",
                   "Climate - Methods")
        b.wait_for_function("SemApp.projOn()==='Climate'", timeout=10000)
        time.sleep(1.0)
        assert b.evaluate("SemApp.winState().hold") == "Climate - Methods"
        # window B puts a picture taken from a file on Methods
        b.evaluate("([p,x])=>__jvPut(p,x)", ["src/two.png", B64["square"]])
        fid = b.evaluate("__jvUp('src/two.png','images')")
        _put_on_slide(b, fid)
        time.sleep(1.0)
        a.wait_for_function("id=>SemApp.projFiles().some(f=>f.id===id)", arg=fid,
                            timeout=8000)
        # window A refreshes it: B, which holds Methods, changes its copy
        a.evaluate("([p,x])=>__jvPut(p,x)", ["src/two.png", B64["wide"]])
        a.evaluate("id=>SemApp.projSrcRefresh(id)", fid)
        b.wait_for_function("([id,d])=>JSON.stringify(SemApp.deckPres()).includes(d)"
                            "&&(SemApp.deckPres().slides||[]).some(s=>(s.annots||[])"
                            ".some(x=>x.pf===id&&x.src===d))",
                            arg=[fid, _data(WIDE)], timeout=8000)
        # ...and B's next save keeps it
        b.wait_for_function(f"""async ()=>{{const d=await ({STORED})(
          'Climate - Methods');return JSON.stringify(d).includes(
          {json.dumps(_data(WIDE))});}}""", timeout=10000)
        # B gone: the closed file is changed here instead
        b.close()
        time.sleep(1.0)
        a.evaluate("([p,x])=>__jvPut(p,x)", ["src/two.png", B64["small"]])
        a.evaluate("id=>SemApp.projSrcRefresh(id)", fid)
        a.wait_for_function(f"""async ()=>{{const d=await ({STORED})(
          'Climate - Methods');return JSON.stringify(d).includes(
          {json.dumps(_data(SMALL))});}}""", timeout=10000)
    finally:
        browser.close()
        pw.stop()
    assert not errors, errors


def test_a_refresh_reaches_a_window_with_a_project_page_open(site):
    """The window editing a file opened a project's page (a picture's),
    which lets the file go while its copy stays in memory. A refresh from
    the other window then changes the stored file only, and the first
    window, back on the file, must not write its old copy (the old picture)
    back with its next change."""
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib = site
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(INIT)
    errors: list[str] = []
    try:
        a = _boot(ctx, url, errors)
        _open_library(a, lib)
        b = _boot2(ctx, url, errors)
        b.evaluate("n=>SemApp.deckFolderOpen('Climate',n)",
                   "Climate - Methods")
        b.wait_for_function("SemApp.projOn()==='Climate'", timeout=10000)
        time.sleep(1.0)
        assert b.evaluate("SemApp.winState().hold") == "Climate - Methods"
        b.evaluate("([p,x])=>__jvPut(p,x)", ["src/two.png", B64["square"]])
        fid = b.evaluate("__jvUp('src/two.png','images')")
        _put_on_slide(b, fid)
        time.sleep(1.0)
        a.wait_for_function("id=>SemApp.projFiles().some(f=>f.id===id)", arg=fid,
                            timeout=8000)
        # B opens the picture's page: Methods is let go, still loaded in B
        _show(b, "f:" + fid)
        b.wait_for_function("SemApp.winState().hold===''", timeout=5000)
        assert b.evaluate("SemApp.deckPres().name") == "Climate - Methods"
        # A refreshes the picture: no window holds Methods, so the stored
        # file takes it -- and B's copy too
        a.evaluate("([p,x])=>__jvPut(p,x)", ["src/two.png", B64["wide"]])
        a.evaluate("id=>SemApp.projSrcRefresh(id)", fid)
        a.wait_for_function(f"""async ()=>{{const d=await ({STORED})(
          'Climate - Methods');return JSON.stringify(d).includes(
          {json.dumps(_data(WIDE))});}}""", timeout=10000)
        # B back on Methods shows the refreshed picture...
        _show(b, "d:Climate - Methods")
        b.wait_for_function("([id,d])=>(SemApp.deckPres().slides||[]).some(s=>"
                            "(s.annots||[]).some(x=>x.pf===id&&x.src===d))",
                            arg=[fid, _data(WIDE)], timeout=8000)
        # ...and B's next change keeps it
        b.evaluate("([p,x])=>__jvPut(p,x)", ["src/three.png", B64["small"]])
        fid3 = b.evaluate("__jvUp('src/three.png','images')")
        _put_on_slide(b, fid3)
        b.wait_for_function(f"""async (id3)=>{{const d=await ({STORED})(
          'Climate - Methods');const s=JSON.stringify(d);
          return s.includes(id3)&&s.includes({json.dumps(_data(WIDE))})
            &&!s.includes({json.dumps(_data(SQUARE))});}}""", arg=fid3,
                            timeout=10000)
    finally:
        browser.close()
        pw.stop()
    assert not errors, errors


def test_a_refresh_reaches_a_file_open_by_itself(site):
    """A window with one file of the project open by itself holds that file
    as a window with the project does: a picture refreshed in the project
    changes there too, and its next save keeps it."""
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib = site
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(INIT)
    errors: list[str] = []
    try:
        a = _boot(ctx, url, errors)
        _open_library(a, lib)
        # the picture is on Methods, and the project then shows Intro
        _show(a, "d:Climate - Methods")
        a.evaluate("([p,x])=>__jvPut(p,x)", ["src/two.png", B64["square"]])
        fid = a.evaluate("__jvUp('src/two.png','images')")
        _put_on_slide(a, fid)
        _show(a, "d:Climate - Intro")
        a.wait_for_function(f"""async ()=>{{const d=await ({STORED})(
          'Climate - Methods');return JSON.stringify(d).includes(
          {json.dumps(_data(SQUARE))});}}""", timeout=10000)
        b = _boot2(ctx, url, errors)
        b.evaluate("n=>SemApp.deckOpen(n)", "Climate - Methods")
        b.wait_for_function("(SemApp.deckState()||{}).name==="
                            "'Climate - Methods'", timeout=10000)
        time.sleep(1.0)
        assert b.evaluate("SemApp.projOn()") == ""
        assert b.evaluate("SemApp.winState().hold") == "Climate - Methods"
        a.evaluate("([p,x])=>__jvPut(p,x)", ["src/two.png", B64["wide"]])
        a.evaluate("id=>SemApp.projSrcRefresh(id)", fid)
        b.wait_for_function("([id,d])=>(SemApp.deckPres().slides||[]).some(s=>"
                            "(s.annots||[]).some(x=>x.pf===id&&x.src===d))",
                            arg=[fid, _data(WIDE)], timeout=8000)
        b.wait_for_function(f"""async ()=>{{const d=await ({STORED})(
          'Climate - Methods');return JSON.stringify(d).includes(
          {json.dumps(_data(WIDE))});}}""", timeout=10000)
    finally:
        browser.close()
        pw.stop()
    assert not errors, errors


def test_a_picture_labelled_before_it_is_placed(page):
    r"""A picture of the project gets a label on its page before it is
    placed. A reference written to it reads "[later.png is not placed
    yet]". Put on a slide, the label moves from the file onto the picture
    placed, and the same reference reads that picture."""
    pg = page
    pg.evaluate("([p,b])=>__jvPut(p,b)", ["src/later.png", B64["wide"]])
    fid = pg.evaluate("p=>__jvUp(p,'images')", "src/later.png")
    assert fid
    _show(pg, "f:" + fid)
    click(pg, "#deck-pfile .pfp-acts .dbtn", 0, "Label")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.fill("#ask-in", "fig:later")
    pg.keyboard.press("Enter")
    time.sleep(0.6)
    assert _file(pg, "images/later.png")["lbl"] == "fig:later"
    _show(pg, "d:Climate - Intro")
    pg.evaluate("""()=>{const p=SemApp.deckPres(),at=SemApp.deckState().slide||0,
      s=p.slides[at];
      s.annots=s.annots||[];
      s.annots.push({k:'text',x:10,y:80,w:70,size:2.4,
        text:'see \\\\autoref{fig:later}'});
      SemApp.deckGo(at?0:1);SemApp.deckGo(at);}""")
    time.sleep(0.8)
    said = pg.evaluate("""()=>{const t=[...document.querySelectorAll(
      '.annot-layer .an-text .an-tx')].map(e=>e.textContent)
      .filter(w=>w.startsWith('see '));return t[0]||''}""")
    assert said == "see [later.png is not placed yet]", said
    _put_on_slide(pg, fid)
    placed = pg.evaluate("""(id)=>{let out=null;
      SemApp.deckPres().slides.forEach(s=>(s.annots||[]).forEach(a=>{
        if(a&&a.pf===id) out=a.lbl||'';}));return out;}""", fid)
    assert placed == "fig:later", placed
    assert "lbl" not in _file(pg, "images/later.png")
    pg.evaluate("(()=>{const at=SemApp.deckState().slide||0;"
                "SemApp.deckGo(at?0:1);SemApp.deckGo(at);})()")
    time.sleep(0.6)
    said = pg.evaluate("""()=>{const t=[...document.querySelectorAll(
      '.annot-layer .an-text .an-tx')].map(e=>e.textContent)
      .filter(w=>w.startsWith('see '));return t[0]||''}""")
    assert said == "see [fig:later has no numbered caption]", said
