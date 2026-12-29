"""File control, pictures, and page colour, in a browser.

File control covers the file under it. Pictures paste and drop into a
folder. A logbook's Auto page follows the app theme. Background is the
colour menu every box has, with a page range.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import base64
import json
import os
import struct
import time
import zlib

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    click,
    dblclick,
    deck,
    launch,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

SHOTS = os.environ.get("JUNOVIEW_SHOTS", "")


def _png(w: int, h: int, rgb: tuple) -> bytes:
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))

    def chunk(t: bytes, d: bytes) -> bytes:
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


PIC = base64.b64encode(_png(40, 30, (200, 60, 40))).decode()


def _logbook(name: str, words: str) -> dict:
    d = deck(name, 1)
    d["kind"] = "logbook"
    d["page"] = "a4p"
    # a new logbook used to be stamped with a white page of its own
    d["tokens"] = {"c": {"page": "#ffffff"}}
    d["flow"] = {"k": "text", "text": words}
    d["slides"][0]["annots"] = []
    return d


def _library(path):
    log = _logbook("paper - story board",
                   "Story Board\n\nDraft 01\n\n" + "There has not been much "
                   "attribution in Antarctica. " * 40)
    plan = _logbook("plan", "The plan")
    talk = deck("sea-ice", 4)
    proj = {"name": "post-doc folder", "kind": "binder", "slides": [],
            "members": [{"deck": "sea-ice", "own": 1,
                         "loc": "presentations"},
                        {"deck": "paper - story board", "own": 1},
                        {"deck": "plan", "own": 1}],
            "at": "paper - story board", "play": "one",
            "dirs": ["Images", "presentations"],
            "files": []}
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        log, plan, talk, proj]}), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    d = tmp_path_factory.mktemp("lib")
    (d / "map.png").write_bytes(_png(64, 48, (30, 120, 200)))
    yield url, _library(d / "library.junoview"), d
    stop()


@pytest.fixture
def page(site):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    url, lib, d = site
    ctx = browser.new_context(viewport={"width": 1300, "height": 760})
    # the Forest colour scheme
    ctx.add_init_script(INIT.replace(
        "}catch", "localStorage.setItem('plotline-scheme','forest');"
                  "localStorage.setItem('plotline-scheme-picked','1');}catch"))
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'",
                         timeout=60000)
    time.sleep(0.8)
    with pg.expect_file_chooser() as fc:
        pg.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(lib))
    pg.wait_for_function("SemApp.projOn&&SemApp.projOn()==='post-doc folder'",
                         timeout=30000)
    pg.wait_for_function("!!document.getElementById('deck-folder')",
                         timeout=10000)
    time.sleep(1.0)
    pg.files_dir = d
    yield pg
    browser.close()
    pw.stop()
    assert not errors, errors


def _shot(pg, name):
    if SHOTS:
        pg.screenshot(path=os.path.join(SHOTS, name + ".png"))


def _open_logbook(pg):
    dblclick(pg, '#deck-folder .fdp-row[data-deck="paper - story board"] .ct-go')
    pg.wait_for_function("SemApp.projPage()===''"
                         "&&!document.getElementById('deck-folder')",
                         timeout=15000)
    time.sleep(0.8)


def _file_control_again(pg):
    """the project's own tab along the top"""
    at = pg.evaluate("""()=>{const t=[...document.querySelectorAll(
      '#top-tabstrip *')].find(e=>e.offsetWidth&&!e.children.length
      &&e.textContent.trim()==='post-doc folder');
      if(!t) throw new Error('no project tab: '+document.getElementById(
        'top-tabstrip').innerHTML.slice(0,600));
      const r=t.getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.move(at[0], at[1], steps=3)
    pg.mouse.click(at[0], at[1])
    pg.wait_for_function("!!document.getElementById('deck-folder')",
                         timeout=10000)
    time.sleep(0.8)


def _uncovered(pg):
    """points of the editor under the ribbon that File control leaves
    showing: the topmost element there, if it is not the page. The strip
    down the left that holds the tucked-away Files pane's tab is left out"""
    return pg.evaluate("""()=>{
      const ov=document.getElementById('deck-folder');
      const rb=document.getElementById('edit-tools').getBoundingClientRect();
      const sh=document.getElementById('deck-sheets');
      const bottom=(sh&&!sh.hidden&&sh.offsetParent)
        ?sh.getBoundingClientRect().top:innerHeight;
      const bad=[];
      for(let y=Math.ceil(rb.bottom)+2;y<bottom-2;y+=9)
        for(let x=2;x<innerWidth-4;x+=3){
          const e=document.elementFromPoint(x,y);
          if(!e||ov.contains(e)) continue;
          if(e.closest('#deck-sheets,.deck-toast,.doc-toast')) continue;
          bad.push([x,y,(e.id||e.className||e.tagName)+'']);
        }
      return bad.slice(0,12);}""")


def test_file_control_covers_the_logbook_opened_from_design(page):
    pg = page
    _open_logbook(pg)
    click(pg, '#rbn-tabs .rbn-tab[data-tab="design"]')
    time.sleep(0.5)
    # the ribbon at its tallest, on Design, with a fold-out shelf open under
    # it
    door = pg.evaluate("""()=>{const d=[...document.querySelectorAll(
      '#edit-tools .rbn-grp[data-tab="design"].rbn-compact .rbn-foldbtn')]
      .find(e=>e.offsetWidth);if(d) d.click();return !!d;}""")
    time.sleep(0.5)
    tall = pg.evaluate("document.getElementById('edit-tools')"
                       ".getBoundingClientRect().bottom")
    _shot(pg, "design-tab")
    _file_control_again(pg)
    time.sleep(0.6)
    _shot(pg, "file-control-over-logbook")
    short = pg.evaluate("document.getElementById('edit-tools')"
                        ".getBoundingClientRect().bottom")
    assert _uncovered(pg) == [], (door, tall, short)


def _page_bg(pg):
    return pg.evaluate("""()=>{const s=document.querySelector(
      '#deck-stage .slide');return s?getComputedStyle(s).backgroundColor:'';}""")


def test_a_logbook_on_auto_wears_the_app_theme_and_prints_white(page):
    pg = page
    _open_logbook(pg)
    # the stamped white page is gone: Auto follows the Forest theme's page
    # (its --doc-page, a slate green, rgb(16, 39, 31))
    st = pg.evaluate("JSON.stringify(SemApp.deckPres().tokens||null)")
    assert st == "null", st
    assert _page_bg(pg) == "rgb(27, 38, 34)", _page_bg(pg)   # --doc-page
    ink = pg.evaluate("""()=>getComputedStyle(document.querySelector(
      '#deck-stage .slide .an-tx')).color""")
    # pale words on it, as a dark page has
    assert sum(int(x) for x in ink[4:-1].split(",")) > 600, ink
    _shot(pg, "logbook-auto-forest")
    # the app goes light: so does the page
    pg.evaluate("""()=>{const b=document.body;
      [...b.classList].filter(c=>c.indexOf('th-')===0).forEach(c=>
        b.classList.remove(c));b.classList.add('light');}""")
    time.sleep(0.8)
    assert _page_bg(pg) == "rgb(251, 252, 253)", _page_bg(pg)
    # ...and on paper it is paper, whatever the theme
    pg.evaluate("""()=>{const b=document.body;b.classList.remove('light');
      b.classList.add('th-forest');}""")
    time.sleep(0.8)
    assert _page_bg(pg) == "rgb(27, 38, 34)"
    printed = pg.evaluate("""()=>{const r=window.SemDeckPrintRoot();
      const s=r.querySelector('.slide');
      const v=getComputedStyle(s).backgroundColor;r.remove();return v;}""")
    assert printed == "rgb(255, 255, 255)", printed
    # a logbook's Apply to starts on All pages, and says pages
    click(pg, '#rbn-tabs .rbn-tab[data-tab="design"]')
    sc = pg.evaluate("""()=>[...document.querySelectorAll('#bg-scope .bg-sc')]
      .map(b=>[b.textContent.trim(),b.getAttribute('aria-pressed')])""")
    assert sc == [["This page", "false"], ["All pages", "true"],
                  ["Some pages", "false"]], sc
    # the menu's Auto is on, and says what it follows
    click(pg, '#bg-colour-btn')
    _shot(pg, "logbook-design-page-colour")
    auto = pg.evaluate("""()=>{const b=document.querySelector(
      '#bg-colour-menu .bg-auto-row');
      return [b.innerText.trim(),b.getAttribute('aria-pressed')];}""")
    assert auto == ["Auto, the app\u2019s theme on screen, white when printed",
                    "true"], auto
    pg.keyboard.press("Escape")


def test_page_colour_is_the_colour_menu_with_a_range(page):
    pg = page
    dblclick(pg, '#deck-folder .fdp-row[data-deck="sea-ice"] .ct-go')
    pg.wait_for_function("SemApp.projPage()===''"
                         "&&!document.getElementById('deck-folder')",
                         timeout=15000)
    time.sleep(0.8)
    click(pg, '#rbn-tabs .rbn-tab[data-tab="design"]')
    time.sleep(0.4)
    # Apply to: Slides, then 2-3 typed in the box it shows
    click(pg, '#bg-scope .bg-sc[data-sc="range"]')
    click(pg, '#bg-range')
    pg.keyboard.type("2-3")
    time.sleep(0.2)
    assert pg.evaluate("document.querySelector('#bg-scope .bg-sc"
                       "[data-sc=\"range\"]').getAttribute('aria-pressed')"
                       ) == "true"
    click(pg, '#bg-colour-btn')
    pg.wait_for_function("!document.getElementById('bg-colour-menu').hidden",
                         timeout=5000)
    menu = pg.evaluate("""()=>{const m=document.getElementById(
      'bg-colour-menu');return {head:m.querySelector('.hd-lab').textContent,
      auto:!!m.querySelector('.bg-auto-row'),
      deck:m.querySelectorAll('.sw-tokrow .sw-tok').length,
      std:[...m.querySelectorAll('.sw')].filter(b=>b.title==='Red').length,
      picker:!!m.querySelector('#color-pop.cp-inline'),
      eye:!!m.querySelector('#cp-eye,.cp-eye,[id*="eye"]')};}""")
    _shot(pg, "page-colour-menu")
    assert menu["head"] == "Page colour, slides 2-3", menu
    assert menu["auto"] and menu["deck"] >= 3 and menu["std"] == 1, menu
    assert menu["picker"], menu
    click(pg, '#bg-colour-menu .sw[title="Red"]')
    bgs = pg.evaluate("SemApp.deckPres().slides.map(s=>s.bg||'')")
    assert bgs == ["", "#e5484d", "#e5484d", ""], bgs
    # Border: a weight drawn, on the same range
    click(pg, '#bg-border-btn')
    pg.wait_for_function("!document.getElementById('bg-border-menu').hidden",
                         timeout=5000)
    _shot(pg, "border-menu")
    click(pg, '#bg-border-menu .bg-w[data-w="9"]')
    bds = pg.evaluate("SemApp.deckPres().slides.map(s=>s.border?s.border.w:0)")
    assert bds == [0, 9, 9, 0], bds
    # All slides: the deck's colour, every slide's own gone
    click(pg, '#bg-scope .bg-sc[data-sc="all"]')
    click(pg, '#bg-colour-btn')
    click(pg, '#bg-colour-menu .sw[title="Paper"]')
    st = pg.evaluate("""()=>{const d=SemApp.deckPres();return [d.tokens
      &&d.tokens.c&&d.tokens.c.page,d.slides.map(s=>s.bg||'')];}""")
    assert st == ["#f8f6f1", ["", "", "", ""]], st


def test_a_picture_pastes_into_the_selected_folder(page):
    pg = page
    # (as the project opened: nothing of the logbook under it shows, not
    # even the Pages pane's grip)
    assert _uncovered(pg) == []
    # Add files is the ribbon's, into the selected folder
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder button')].every(b=>b.textContent.trim()!=='Add files')""")
    assert pg.evaluate("document.getElementById('fc-upload').textContent"
                       ".trim()") == "Add files"
    _shot(pg, "file-control-add-files")
    # the Images folder chosen, a screenshot pasted
    click(pg, '#deck-folder .pjt-dir[data-path="Images"] .nm')
    pg.evaluate("""(b64)=>{const bin=atob(b64),u=new Uint8Array(bin.length);
      for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      const f=new File([u],'image.png',{type:'image/png'});
      const dt=new DataTransfer();dt.items.add(f);
      const e=new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,
        cancelable:true});
      (document.activeElement||document.body).dispatchEvent(e);}""", PIC)
    pg.wait_for_function("SemApp.projFiles().length===1", timeout=10000)
    f = pg.evaluate("SemApp.projFiles()[0].path")
    assert f.startswith("Images/pasted ") and f.endswith(".png"), f
    # nothing went onto the file under the page
    assert pg.evaluate("""()=>SemApp.deckPres().slides.every(s=>
      !(s.annots||[]).some(a=>a.k==='image'))""")
    _shot(pg, "file-control-pasted")
    # Large icons show one folder: the one the picture just went into,
    # the picture picked in it
    click(pg, '#deck-folder .fdp-viewb[data-view="icons"]')
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-icon')].map(t=>[t.dataset.key.slice(0,2),
        t.classList.contains('is-sel')])""") == [["f:", True]]
    assert pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-path .fdp-crumb')].map(c=>c.textContent.trim())"""
                       )[1:] == ["Images"]
    _shot(pg, "file-control-icons-folder")
    # ...and the project's name over it goes back to the project's own:
    # each folder a folder to open, its name under it
    click(pg, '#deck-folder .fdp-path button.fdp-crumb')
    heads = pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-folder .fdp-icon-dir .fdp-icon-nm')].map(b=>b.textContent)""")
    assert heads == ["Images", "presentations"], heads
    _shot(pg, "file-control-icons")
