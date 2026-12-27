"""What is saved in a file is still here after a change is let go, in a real
Chromium.

A presentation is kept in a folder and changed. Discard changes, Close
without saving, a step back before the page closes and a rename are each
made the way a person makes them, and the file, this browser's copy and
History are read afterwards.

The folder is the page's own private file system, whose handles are those a
picker gives. Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright``
(or tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import INIT, ROOT, click, launch, serve
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

ASK = "!document.getElementById('ask-dlg').hidden"
_INIT = INIT + """
window.showDirectoryPicker=function(){
  return navigator.storage.getDirectory().then(function(r){
    return r.getDirectoryHandle('Talks',{create:true});});};
"""
# a file of the folder, read, or written as another computer would. A file
# that is written while it is being read gives NotReadableError: read again.
_TEXT = """const text=async n=>{
  const r=await navigator.storage.getDirectory();
  const d=await r.getDirectoryHandle('Talks');
  for(let k=0;;k++){
    try{return await (await (await d.getFileHandle(n)).getFile()).text();}
    catch(e){if(e.name!=='NotReadableError'||k>40) throw e;
      await new Promise(y=>setTimeout(y,50));}}};"""
_READ = "async n=>{" + _TEXT + """
  try{return await text(n);}
  catch(e){if(e.name==='NotFoundError') return null;throw e;}}"""
_SWAP = """async a=>{const r=await navigator.storage.getDirectory();
  const d=await r.getDirectoryHandle('Talks');
  const h=await d.getFileHandle(a[0]);
  const t=await (await h.getFile()).text();
  const w=await h.createWritable();await w.write(t.split(a[1]).join(a[2]));
  await w.close();return t.includes(a[1]);}"""
# the words of the presentation a file holds (its versions are beside it)
_SAID = "async n=>{" + _TEXT + """
  const o=JSON.parse(new DOMParser().parseFromString(await text(n),
    'text/html').querySelector('script[id^=junoview-data]').textContent);
  return o.decks.map(p=>p.slides.map(s=>(s.annots||[])
    .map(a=>a.text||'').filter(Boolean).join(' | ')).join(' / '))[0];}"""
_WORDS = """()=>SemApp.deckPres().slides.map(s=>(s.annots||[])
  .map(a=>a.text||'').filter(Boolean).join(' | ')).join(' / ')"""


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture
def pg(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(_INIT)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site)
    _ready(page)
    yield page
    browser.close()
    pw.stop()
    assert errors == []


def _ready(page):
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckState==='function'",
                           timeout=60000)
    time.sleep(1.0)


def _new(page, name):
    page.evaluate("SemApp.deckNew()")
    page.wait_for_function(ASK, timeout=10000)
    page.fill("#ask-in", name)
    page.keyboard.press("Enter")
    page.wait_for_function("n=>(SemApp.deckState()||{}).name===n", arg=name,
                           timeout=10000)
    time.sleep(0.8)


def _type(page, words, fx, fy):
    box = page.evaluate("""()=>{const r=document.getElementById('deck-stage')
      .getBoundingClientRect();return [r.left,r.top,r.width,r.height]}""")
    page.mouse.dblclick(box[0] + box[2] * fx, box[1] + box[3] * fy)
    time.sleep(0.4)
    page.keyboard.type(words)
    page.keyboard.press("Escape")
    page.keyboard.press("Escape")
    time.sleep(0.3)


def _in_the_folder(page, name="Talk"):
    """a presentation of one box, "giraffe", saved into the folder"""
    _new(page, name)
    _type(page, "giraffe", .7, .4)
    click(page, "#dc-target")
    click(page, "#tg-folder")
    for _ in range(40):
        t = page.evaluate(_READ, name + ".junoview.html")
        if t and "giraffe" in t:
            break
        time.sleep(0.25)
    assert "giraffe" in page.evaluate(_READ, name + ".junoview.html")
    time.sleep(0.4)


def _names(page):
    return page.evaluate("SemApp.deckNames().map(n=>n.name||n)")


def test_discard_keeps_the_presentation_in_this_browser(pg):
    _in_the_folder(pg)
    _type(pg, "zebra", .7, .7)
    assert pg.evaluate(_WORDS) == "giraffe | zebra"
    click(pg, "#dc-file")
    click(pg, "#mi-discard")
    pg.wait_for_function(ASK, timeout=10000)
    click(pg, "#ask-ok")
    pg.wait_for_function("(" + _WORDS + ")()==='giraffe'", timeout=10000)
    # another presentation on screen: it is still one of those here
    _new(pg, "Other")
    assert "Talk" in _names(pg)


def test_close_without_saving_opens_again_as_saved(pg):
    _in_the_folder(pg)
    _type(pg, "zebra", .7, .7)
    click(pg, """.tab-b[aria-label='Close "Talk"']""")
    pg.wait_for_function(ASK, timeout=10000)
    click(pg, "#ask-dlg button", 0, "Close without saving")
    time.sleep(1.2)
    assert pg.evaluate(_SAID, "Talk.junoview.html") == "giraffe"
    click(pg, "#welcome .recent-i", 0, "Talk")
    pg.wait_for_function("(SemApp.deckState()||{}).name==='Talk'",
                         timeout=10000)
    time.sleep(0.6)
    assert pg.evaluate(_WORDS) == "giraffe"


def test_a_step_back_reaches_the_file_after_a_reload(pg):
    _in_the_folder(pg)
    _type(pg, "zebra", .7, .7)
    pg.keyboard.press("Control+s")
    for _ in range(40):
        if pg.evaluate(_SAID, "Talk.junoview.html") == "giraffe | zebra":
            break
        time.sleep(0.25)
    time.sleep(0.8)
    pg.keyboard.press("Control+z")
    time.sleep(0.9)
    assert "zebra" not in pg.evaluate(_WORDS)
    pg.on("dialog", lambda d: d.accept())
    pg.reload()
    _ready(pg)
    here = pg.evaluate(_WORDS)
    assert "zebra" not in here
    for _ in range(40):
        if pg.evaluate(_SAID, "Talk.junoview.html") == here:
            break
        time.sleep(0.25)
    assert pg.evaluate(_SAID, "Talk.junoview.html") == here


def test_a_rename_keeps_what_another_computer_wrote(pg):
    _in_the_folder(pg)
    time.sleep(0.6)
    assert pg.evaluate(_SWAP, ["Talk.junoview.html", "giraffe", "ostrich"])
    click(pg, "#dc-file")
    click(pg, "#mi-rename")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("Lecture")
    pg.keyboard.press("Enter")
    for _ in range(60):
        t = pg.evaluate(_READ, "Lecture.junoview.html")
        if t and "giraffe" in t:
            break
        time.sleep(0.25)
    time.sleep(0.8)
    # the versions kept travel in the file, and theirs is one of them
    assert pg.evaluate(_READ, "Talk.junoview.html") is None
    pg.keyboard.press("Control+s")
    time.sleep(1.5)
    assert "Changed elsewhere" in pg.evaluate(_READ, "Lecture.junoview.html")
