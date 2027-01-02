"""Shared pieces for the multi-presentation browser suites.

These suites use the features the way a person would: a library of
thirty-odd presentations opened from a file, a real mouse (moves, presses,
drags, never a synthetic DragEvent), the keyboard, narrow windows. Opt-in
like every browser suite here (JUNOVIEW_BROWSER_TESTS=1); through
tests/pwshim where Playwright is not installed.
"""

from __future__ import annotations

import functools
import http.server
import json
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# File control hides each file's size, storage and editing until Show details
# is pressed; the suites that work those controls start with the details
# shown (tests/test_projects_in_a_browser.py checks the default), and with
# the preview pinned under the files, where slides are picked and dragged
INIT = ("try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');localStorage.setItem('jv-mini-pin','1');"
        "localStorage.setItem('junoview:fdp-details','1');"
        "localStorage.setItem('junoview:fdp-pvpin','1');}catch(e){}")
INIT_LIGHT = INIT.replace("}catch", "localStorage.setItem('plotline-theme',"
                                    "'light');}catch")

FOLDERS = ["Teaching"] * 10 + ["Conferences"] * 6 + ["Lab meetings"] * 8 \
    + [""] * 6
NAMES = [f"Week {i} lecture" for i in range(1, 11)] + [
    "EGU poster talk", "AGU 2026", "Seminar: ocean heat", "Viva practice",
    "Keynote draft", "Workshop intro"] + [
    f"Lab meeting {i}" for i in range(1, 9)] + [
    "Methods", "Results", "Discussion", "Backup slides", "Scratch",
    "Thesis defence"]


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):   # noqa: D401 -- keep pytest output clean
        pass


def serve(directory: Path):
    """A static server for a web build; (url, shutdown)."""
    handler = functools.partial(_Quiet, directory=str(directory))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return (f"http://127.0.0.1:{server.server_address[1]}/",
            server.shutdown)


def deck(name: str, n: int, folder: str = "") -> dict:
    slides = [{"layout": "blank", "panes": [], "annots": [
        {"k": "text", "x": 8, "y": 28, "w": 84, "h": 16, "text": name,
         "size": 6.4},
        {"k": "text", "x": 8, "y": 52, "w": 84, "h": 8,
         "text": f"Slide {i + 1} of {n}", "size": 3.4}]}
        for i in range(n)]
    d: dict = {"name": name, "slides": slides}
    if folder:
        d["folder"] = folder
    return d


def library_file(path: Path, extra: list | None = None) -> Path:
    """Thirty presentations in three folders and six loose, and one long
    deck of twelve sections ("Course overview"), in one file opened the way a
    person opens one. `extra`: more records, after them."""
    decks = [deck(n, 3 + (i % 6), FOLDERS[i]) for i, n in enumerate(NAMES)]
    long_deck = deck("Course overview", 24, "Teaching")
    topics = ["Heat", "Salinity", "Currents", "Ice", "Models", "Data",
              "Error", "Trends", "Extremes", "Policy", "Outlook", "Summary"]
    for i, s in enumerate(long_deck["slides"]):
        s["sec"] = f"s{i // 2}"
    long_deck["sections"] = {f"s{k}": {"name": f"Topic {k + 1}: {t}"}
                             for k, t in enumerate(topics)}
    decks.append(long_deck)
    decks.extend(extra or [])
    path.write_text(json.dumps({"junoview": 1, "presentations": decks}),
                    encoding="utf-8")
    return path


def launch(pw):
    for kw in ({"channel": "chromium"}, {}):
        try:
            return pw.chromium.launch(**kw)
        except Exception:           # noqa: BLE001 -- try the next one
            continue
    return None


def open_page(browser, url: str, light: bool = False, w: int = 1366,
              h: int = 768):
    ctx = browser.new_context(viewport={"width": w, "height": h},
                              accept_downloads=True)
    ctx.add_init_script(INIT_LIGHT if light else INIT)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.deckState==='function'",
                           timeout=60000)
    time.sleep(0.8)
    return ctx, page, errors


def import_library(page, path: Path) -> None:
    """Open the library file through the deck file door, as File > Open
    a .junoview... does."""
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(path))
    page.wait_for_function("SemApp.deckNames().length>=31", timeout=30000)
    time.sleep(1.5)


def answer_new_project(page) -> None:
    """A file in no project put in one (Move to a new presentation): the
    project is named, and its folder made where the folder
    picker says. Here that is the page's own private file system, whose
    directories are the handles a picker gives; a headless browser cannot
    answer a real one."""
    page.evaluate("window.showDirectoryPicker="
                  "()=>navigator.storage.getDirectory()")
    page.wait_for_function("""()=>!document.getElementById('ask-dlg').hidden
      &&document.getElementById('ask-t').textContent==='New project'""",
                           timeout=5000)
    page.keyboard.press("Enter")
    page.wait_for_function("!!SemApp.projOn()", timeout=10000)


def in_a_project(page, name: str) -> str:
    """The file on screen kept in a project, `name`, and open there. Its
    name in the project."""
    page.evaluate("""n=>{const d=JSON.parse(JSON.stringify(
        SemApp.deckPres()));d.name=n+' - '+d.name;
      window.SemDeckImport(JSON.stringify({junoview:1,presentations:[d,
        {name:n,kind:'binder',slides:[],one:1,
          members:[{deck:d.name,own:1}]}]}),false);}""", name)
    # (a copy the same as a file here is that file, linked in)
    page.wait_for_selector("#deck-folder .fdp-row[data-deck] .ct-go",
                           timeout=15000)
    own = page.evaluate("document.querySelector('#deck-folder .fdp-row"
                        "[data-deck]').dataset.deck")
    return open_from_file_control(page, own)


def answer_name(page, name: str | None = None, open_it: bool = True) -> None:
    """A file made in a project asks its name first (`name`, or the one
    offered), and is made without being opened: File control shows it, its
    row picked. With `open_it` the test then opens it from there, as a
    person does."""
    page.wait_for_function("""()=>!document.getElementById('ask-dlg').hidden
      &&/^(Rename|New )/.test(document.getElementById('ask-t').textContent)""",
                           timeout=5000)
    made = page.evaluate(
        "document.getElementById('ask-t').textContent.startsWith('New ')")
    if name is not None:
        page.fill("#ask-in", name)
    page.keyboard.press("Enter")
    page.wait_for_function("document.getElementById('ask-dlg').hidden",
                           timeout=5000)
    if not (made and open_it):
        return
    page.wait_for_function("""()=>!!document.querySelector(
      '#deck-folder .fdp-row.is-sel .ct-go')""", timeout=5000)
    # opened from its row, as a person does
    page.evaluate("""()=>document.querySelector(
      '#deck-folder .fdp-row.is-sel .ct-go').click()""")
    page.wait_for_function("SemApp.projPage()===''"
                           "&&!document.getElementById('deck-folder')",
                           timeout=10000)
    time.sleep(0.5)


def open_from_file_control(page, deck: str | None = None) -> str:
    """A project opens with nothing open, on File control. A test that
    starts from a file opens it from its row there, as a person does; by
    default the presentation loaded under the page. Returns its name."""
    page.wait_for_function("!!document.getElementById('deck-folder')"
                           "&&SemApp.projPage&&SemApp.projPage()==='empty'",
                           timeout=15000)
    if deck is None:
        deck = page.evaluate("SemApp.deckState().name")
    row = f'#deck-folder .fdp-row[data-deck="{deck}"] .ct-go'
    page.wait_for_selector(row, timeout=15000)
    dblclick(page, row)
    page.wait_for_function("SemApp.projPage()===''"
                           "&&!document.getElementById('deck-folder')",
                           timeout=15000)
    time.sleep(0.5)
    return deck


def center(page, sel: str, idx: int = 0, text: str | None = None):
    """The middle of the idx-th element matching sel (and holding text),
    scrolled into view first; None when there is none."""
    return page.evaluate("""([sel,idx,text]) => {
      let els=[...document.querySelectorAll(sel)];
      if(text!==null) els=els.filter(e=>e.textContent.indexOf(text)>=0);
      const e=els[idx]; if(!e) return null;
      e.scrollIntoView({block:'nearest',inline:'nearest'});
      const r=e.getBoundingClientRect();
      return [r.left+r.width/2, r.top+r.height/2, r.width, r.height];}""",
                         [sel, idx, text])


def click(page, sel: str, idx: int = 0, text: str | None = None,
          button: str = "left") -> None:
    """A real click: the pointer moves there, then presses."""
    c = center(page, sel, idx, text)
    assert c, f"nothing at {sel} {text!r}"
    page.mouse.move(c[0], c[1], steps=4)
    time.sleep(0.1)
    page.mouse.click(c[0], c[1], button=button)
    time.sleep(0.45)


_ROWS = """m => [...document.querySelectorAll(m+' .vw-opt')]
  .map(b => (b.querySelector('.cm-w')||b).textContent.trim())"""
_ROW_AT = """([m,w]) => {
  const b=[...document.querySelectorAll(m+' .vw-opt')].find(b =>
    b.getClientRects().length
    &&(b.querySelector('.cm-w')||b).textContent.trim()===w);
  if(!b) return null;
  b.scrollIntoView({block:'nearest'});
  const r=b.getBoundingClientRect();
  return [r.x+r.width/2,r.y+r.height/2];}"""
_ROW_DOOR = """([m,w]) => {
  const b=[...document.querySelectorAll(m+' .vw-opt')].find(b =>
    (b.querySelector('.cm-w')||b).textContent.trim()===w);
  const f=b&&b.closest('.cm-fly');
  return f&&f.hidden?f.getAttribute('aria-label'):null;}"""


def menu_rows(page, menu: str = "#canvas-menu") -> list[str]:
    """The rows of an open right-click menu by name, those in its flyouts
    too (a flyout made as it opens has none until then)."""
    return page.evaluate(_ROWS, menu)


def menu_row(page, words: str, menu: str = "#canvas-menu",
             fly: str | None = None, press: bool = True):
    """A row of an open right-click menu, pressed the way a person gets to
    it: the row that opens its flyout is pointed at first, when it stands in
    one. `fly` names that row for a flyout made as it opens. With `press`
    off the pointer only goes there. Returns its place."""
    door = fly or page.evaluate(_ROW_DOOR, [menu, words])
    at = None
    for name in [door, words] if door else [words]:
        at = page.evaluate(_ROW_AT, [menu, name])
        assert at, f"no row {name!r} in {menu}: {menu_rows(page, menu)}"
        page.mouse.move(*at)
        # a row with a flyout opens it a moment after it is pointed at
        page.wait_for_function(
            """([m,w]) => ![...document.querySelectorAll(m+' .cm-flyt')]
              .some(b => b.querySelector('.cm-w').textContent.trim()===w
                &&b.getAttribute('aria-expanded')!=='true')""",
            arg=[menu, name], timeout=5000)
    if press:
        page.mouse.click(*at)
        time.sleep(0.35)
    return at


def menu_ticks(page, menu: str = "#canvas-menu") -> list[str]:
    """The rows of an open right-click menu that are on."""
    return page.evaluate("""m => [...document.querySelectorAll(
      m+' .vw-opt[aria-checked=true]')].map(b =>
      (b.querySelector('.cm-w')||b).textContent.trim())""", menu)


#: File control's list has no New, Folder, Add files or Add existing in sight
#: (its page has them); a test presses them for what they do
PANE_DOORS = ("#pjt-new", "#pjt-folder", "#pjt-upload", "#pjt-add",
              "#pjt-nb")


def files_panel(page, on: bool = True) -> None:
    """File control's panel beside the file on screen, brought up by its
    tab at the side, or put away for the thumbnails by theirs (by its own
    where there are none). On File control's own page there are no tabs, and
    nothing to do."""
    if page.evaluate("""on => {
          const tab=n=>[...document.querySelectorAll('.pane-tab[data-pane="'
            +n+'"]')].find(t=>t.getClientRects().length);
          const t=(on?null:tab('film'))||tab('filespane');
          if(!t||(!document.getElementById('filespane').hidden)===on)
            return false;
          t.click();return true;}""", on):
        time.sleep(0.5)


def files_pop(page) -> None:
    """File control's list up over its button under the slide, by resting
    the pointer on the button. The only way to the list from a page of the
    project's own (All images, an album, a picture), which has no side
    tabs."""
    if page.evaluate("document.getElementById('filespane').classList"
                     ".contains('fp-pop')"):
        return
    c = center(page, "#sht-contents")
    assert c, "no File control button"
    page.mouse.move(c[0], c[1] - 60)
    page.mouse.move(c[0], c[1], steps=4)
    page.wait_for_function("""()=>{const p=document.getElementById(
      'filespane');return p.classList.contains('fp-pop')
      &&p.getClientRects().length>0;}""", timeout=5000)
    time.sleep(0.2)


def peek_files(page) -> None:
    """File control's list in sight: beside the file on screen, or over its
    button on a page of the project's own. File control's own page is the
    list."""
    files_panel(page)
    if page.evaluate("""()=>!document.getElementById('deck-folder')
      &&!document.getElementById('filespane').getClientRects().length
      &&!!document.getElementById('sht-contents').getClientRects().length"""):
        files_pop(page)


def until(page, js: str, arg=None, timeout: float = 15000):
    """Wait until the async function ``js`` gives something true, and give
    that.

    ``wait_for_function`` takes the promise itself for something true, so
    what has to be waited for inside the page (a file on disk, a stored
    picture) is asked for here, again and again."""
    from playwright.sync_api import Error
    end = time.monotonic() + timeout / 1000
    while True:
        why = ""
        try:
            got = page.evaluate(js, arg)
            if got:
                return got
        except Error as e:   # not there yet, say
            why = str(e)
        assert time.monotonic() < end, f"never came true: {js[:400]} {why}"
        page.wait_for_timeout(60)


def kept_versions(page, name: str) -> list[str]:
    """The ids of the versions this browser keeps of a file, the oldest
    first."""
    return page.evaluate("""(name)=>new Promise((ok,no)=>{
      const q=indexedDB.open('junoview-versions');
      q.onerror=()=>no(q.error);
      q.onsuccess=()=>{
        const s=q.result.transaction('index').objectStore('index'),
          ks=s.getAllKeys(),vs=s.getAll();
        vs.onsuccess=()=>{q.result.close();
          const i=ks.result.findIndex(k=>String(k).endsWith(':'+name));
          ok(i<0?[]:vs.result[i].ix.map(e=>e.id));};};})""",
                         name)


def project_files(page) -> list[str]:
    """The project's files by name, as File control lists them: on its own
    page, or beside the file on screen, which gets its thumbnails back."""
    if page.evaluate("!!document.getElementById('deck-folder')"):
        return page.evaluate("""()=>[...document.querySelectorAll(
          '#deck-folder .fdp-row .ct-nm')].map(e=>e.textContent.trim())""")
    peek_files(page)
    got = page.evaluate("""()=>[...document.querySelectorAll(
      '#pjt-list .pjt-deck .nm')].map(e=>e.textContent.trim())""")
    files_panel(page, False)
    return got


def pane_click(page, sel: str, idx: int = 0, text: str | None = None,
               button: str = "left") -> None:
    """click(), with File control's panel up first for a row in it."""
    if sel in PANE_DOORS:
        page.evaluate("s=>document.querySelector(s).click()", sel)
        time.sleep(0.45)
        return
    # the tree and what sits under it are in the panel; a pop-up such as
    # #pjt-nbpick is over the editor
    if sel.lstrip().startswith(("#pjt-list", "#pjt-all", "#filespane")):
        peek_files(page)
    click(page, sel, idx, text, button)


def ribbon_click(page, sel: str) -> None:
    """A ribbon control clicked the way a person reaches it: on the row, or,
    where the window has folded its group into a single control (Home's
    Sections at 1366, rbn-foldfirst), through that control first. A plain
    click() on a folded control finds a 0x0 box and presses (0, 0). A
    control on a tab not on screen (a notes page's ribbon is in tabs) is
    reached by its tab first."""
    tab = page.evaluate("""(sel) => {const e=document.querySelector(sel);
      const g=e&&e.closest('#edit-tools .rbn-grp[data-tab]');
      if(!g||e.getClientRects().length) return null;
      const t=document.querySelector('#rbn-tabs .rbn-tab[data-tab="'
        +g.dataset.tab+'"]');
      return t&&t.getClientRects().length&&t.getAttribute('aria-selected')
        !=='true'?'#'+t.id:null;}""", sel)
    if tab:
        click(page, tab)
        time.sleep(.3)
    door = page.evaluate("""(sel) => {const e=document.querySelector(sel);
      if(!e||e.getClientRects().length) return null;
      const g=e.closest('.rbn-grp.rbn-folded');
      return g?'.'+[...g.classList].find(c=>c!=='rbn-grp'
        &&document.querySelectorAll('.rbn-grp.'+c).length===1):null;}""",
                         sel)
    if door:
        click(page, f"{door} .rbn-foldbtn")
        page.wait_for_function(
            "(s) => document.querySelector(s).getClientRects().length>0",
            arg=sel, timeout=5000)
    click(page, sel)


def dblclick(page, sel: str, idx: int = 0) -> None:
    """A real double-click: how a row of File control opens its file."""
    x, y, *_ = center(page, sel, idx)
    page.mouse.dblclick(x, y)
    time.sleep(.35)


def notes_show(page, place: str) -> None:
    """One of a notes page's places, chosen on Home's Show: notes, due, days,
    tpl, arch or bin. A place with nothing in it is not on the ribbon;
    Templates is then reached from From a template."""
    there = page.evaluate("p => { const b=document.querySelector("
                          "'#jn-places [data-place=\"'+p+'\"]');"
                          "return !!b&&!b.hidden; }", place)
    if place == "tpl" and not there:
        ribbon_click(page, "#jn-tpl-new")
        time.sleep(.4)
        click(page, ".jn-menu .vw-opt", text="Edit templates")
    else:
        ribbon_click(page, f'#jn-places [data-place="{place}"]')
    time.sleep(.4)


def notes_filter(page, btn: str, row: str) -> None:
    """A row of one of Home's filters: notes_filter(pg, "#jn-f-type",
    "Book")."""
    ribbon_click(page, btn)
    time.sleep(.4)
    page.evaluate("""w => [...document.querySelectorAll(
      '.jn-filtmenu .vw-opt,.jn-filtmenu button')].find(
      b => b.textContent.trim().startsWith(w)).click()""", row)
    time.sleep(.4)


def drag(page, a, b, steps: int = 14, release: bool = True) -> None:
    """A real drag: press, move in steps, let go."""
    page.mouse.move(a[0], a[1], steps=3)
    page.mouse.down()
    time.sleep(0.08)
    for k in range(1, steps + 1):
        page.mouse.move(a[0] + (b[0] - a[0]) * k / steps,
                        a[1] + (b[1] - a[1]) * k / steps)
        time.sleep(0.025)
    if release:
        page.mouse.up()
    time.sleep(0.5)


def open_link_picker(page) -> None:
    """Contents, then its Link a presentation in: the picker of
    presentations to link in as parts. Contents keeps its own link picker."""
    # (File control already up stays up: the press would shut it)
    page.evaluate("document.getElementById('deck-folder')"
                  "||document.getElementById('film-contents').click()")
    # in a binder the Contents is File control, whose Open brings one in
    page.wait_for_function("!!(document.getElementById('prt-add')"
                           "||document.getElementById('fc-open'))",
                           timeout=8000)
    page.evaluate("(document.getElementById('prt-add')"
                  "||document.getElementById('fc-open')).click()")
    time.sleep(0.4)


def make_talk(page, talk: str = "Thesis defence",
              parts: tuple = ("Methods", "Results", "Discussion")) -> None:
    """A talk of parts, made the way a person makes one: the sheet bar's Add,
    "Link a presentation in", and a row of the picker for each. In the
    library: the talk's own slides 0-7, Methods 8-10, Results 11-14,
    Discussion 15-19."""
    page.evaluate("(n) => SemApp.deckChoose(n)", talk)
    page.wait_for_function("document.querySelector('#deck-sheets:not([hidden])')",
                           timeout=20000)
    time.sleep(0.6)
    # the sheet bar's Add makes files in a folder; linking a presentation in
    # as a part is the Combine tab's Link one in
    open_link_picker(page)
    page.wait_for_function("!!document.getElementById('deck-parts')",
                           timeout=5000)
    for i, name in enumerate(parts):
        if i:
            click(page, "#prt-add")
        click(page, "#deck-parts .prt-row", 0, name)
        # a live copy is added only once its question is answered
        page.wait_for_function("!document.getElementById('ask-dlg').hidden",
                               timeout=10000)
        click(page, "#ask-ok")
    page.keyboard.press("Escape")
    page.wait_for_function("!document.getElementById('deck-parts')",
                           timeout=10000)
    time.sleep(0.5)


def contents_up(page) -> None:
    """The linked row on the open Contents page, one up its list, from the
    row's own menu. The row's ⠿ handle is a native drag, which the stand-in
    cannot drive, and the menu's move is the same shtMoveTab."""
    click(page, "#deck-parts .ct-row.linked .ct-chip")
    click(page, ".sht-menu .vw-opt", 0, "Move up")


def stage_click(page) -> None:
    """A click on nothing, clear of the side tabs: the keyboard is the
    editor's."""
    st = page.evaluate("""() => {const s=document.getElementById('deck-stage'),
      r=s.getBoundingClientRect();
      for(let y=8;y<r.height;y+=12) for(let x=8;x<r.width;x+=12){
        const e=document.elementFromPoint(r.left+x,r.top+y);
        if(e&&s.contains(e)&&!e.closest('.an-item'))
          return [r.left+x,r.top+y];}
      return null;}""")
    assert st, "nowhere on the stage to press"
    page.mouse.click(st[0], st[1])
    time.sleep(0.3)


def focused(page) -> str:
    """What holds the keyboard: an element's data-key, id or text."""
    return page.evaluate("""() => {const a=document.activeElement;
      if(!a||a===document.body) return 'BODY';
      return a.dataset&&a.dataset.key?a.dataset.key
        :a.id||a.textContent.trim().slice(0,40);}""")
