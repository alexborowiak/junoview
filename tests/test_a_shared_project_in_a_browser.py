"""A project somebody shared, opened by its link in a real Chromium.

test_a_shared_project_is_looked_at.py has the rules that need no browser.
Here the site's own project and one behind a link are followed as somebody
new to Junoview would:

* the project opens as its show: the page of its files, with no ribbon, no
  question and nothing to change, and a row that has Copy to my files;
* its address follows the file and the slide on screen, and each of those
  addresses opens there;
* nothing of it reaches the reader's browser storage, whatever is pressed,
  typed or drawn on it, and the reader's own file is in hand again after it;
* Copy to my files makes the one copy, in which everything can be changed,
  and the shared one then offers that copy;
* a link of the project's, to a slide, a note or another of its files, is
  followed inside it;
* a project that is a folder on a website is read file by file, and one whose
  own page has Open in Junoview is looked at too.

The CDNs and the visit counter are blocked, so it needs no network and
counts nothing. Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs
``playwright`` (or tests/pwshim) and a Chromium, and skips cleanly without
them.
"""

from __future__ import annotations

import base64
import http.server
import json
import os
import struct
import threading
import zlib
from urllib.parse import unquote

import pytest

from decks_browser_helpers import INIT, deck, launch, serve
from junoview import web
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

#: what every name of a visited project ends in (visitMark)
MARK = "\u2060\u2060"
#: the page of a project's files, as people see it
PAGE = "#deck-folder .pjf-item"

#: what is on screen, and what the reader could press
NOW = r"""()=>{
  const vis=q=>{const e=document.querySelector(q);
      return !!e&&e.getClientRects().length>0;},
    d=document.getElementById('deck'),st=SemApp.deckState();
  return {at:decodeURIComponent(location.hash),title:document.title,
    page:vis('#deck-folder .pjf-item'),read:vis('#deck-pfile.pjr'),
    played:!d.hidden&&!d.classList.contains('editing')&&!vis('#deck-folder')
      &&!vis('#deck-pfile'),
    slide:st?st.slide+1:0,
    ribbon:vis('#edit-tools')||vis('#deck-qat')||vis('#rbn-tabs'),
    row:[...document.querySelectorAll('#proj-showbar button')]
      .filter(e=>e.getClientRects().length&&!e.closest('#psb-tabs'))
      .map(e=>e.textContent.trim()),
    tabs:[...document.querySelectorAll('#psb-tabs .sht-tab')].map(e=>
      e.textContent.replace(/\u2060/g,'').trim()
        +(e.classList.contains('on')?' *':'')),
    asked:[...document.querySelectorAll('[role=dialog],dialog')]
      .filter(e=>e.getClientRects().length).map(e=>e.id||e.className),
    said:(e=>e&&!e.hidden?e.textContent:'')(
      document.getElementById('deck-toast'))};}"""

#: every key and value this browser keeps for the page, as one text each
KEPT = """async()=>{
  const out=[];
  for(const st of [localStorage,sessionStorage])
    for(let i=0;i<st.length;i++){
      const k=st.key(i);out.push(k+' = '+st.getItem(k));}
  for(const d of await indexedDB.databases())
    await new Promise(r=>{
      const q=indexedDB.open(d.name);
      q.onerror=()=>r();
      q.onsuccess=()=>{
        const db=q.result,names=[...db.objectStoreNames];
        let left=names.length;
        if(!left){db.close();r();}
        names.forEach(n=>{
          const at=db.transaction(n).objectStore(n),keys=at.getAllKeys(),
            all=at.getAll(),
            done=()=>{if(!--left){db.close();r();}};
          all.onerror=done;
          all.onsuccess=()=>{all.result.forEach((v,i)=>out.push(
            d.name+'/'+n+'/'+keys.result[i]+' = '
              +(typeof v==='string'?v:JSON.stringify(v)||'')));done();};
        });};
    });
  return out;}"""


# ---- the pages -----------------------------------------------------------

def _png(w, h, rgb):
    def part(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)))
    rows = b"".join(b"\0" + bytes(rgb) * w for _ in range(h))
    png = (b"\x89PNG\r\n\x1a\n"
           + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")


def _words(text, y, link=""):
    a = {"k": "text", "x": 8, "y": y, "w": 84, "h": 10, "size": 4,
         "text": text}
    if link:
        a["html"] = f"<a {link}>{text}</a>"
    return a


def _project(words="Slide 1 of 3"):
    """A talk with links, a logbook, two notes, a picture and a .bib."""
    talk = deck("Reef - Talk", 3)
    for i, s in enumerate(talk["slides"]):
        s["sid"] = f"s{i + 1}"
    talk["slides"][0]["annots"] = [
        _words(words, 10), _words("The first note", 30, 'data-jn="m1"'),
        _words("The last slide", 50, 'data-sid="s3"')]
    log = deck("Reef - Diary", 2)
    log.update(kind="logbook", page="a4p")
    notes = {"name": "Reef - Notes", "kind": "notes",
             "slides": [{"layout": "blank", "panes": [], "annots": []}],
             "cards": [{"id": "m1", "title": "Where to go first",
                        "text": "Start at the channel", "at": 1700000000000},
                       {"id": "m2", "title": "Species", "text": "Forty two",
                        "at": 1700000100000}]}
    proj = {"name": "Reef", "kind": "binder", "slides": [],
            "about": "One week at the northern sites",
            "members": [{"deck": d["name"], "own": 1}
                        for d in (talk, log, notes)],
            "dirs": ["photos"],
            "files": [{"id": "p1", "path": "photos/dive.png",
                       "type": "image/png", "size": 200, "w": 24, "h": 16,
                       "data": _png(24, 16, (20, 110, 120))},
                      {"id": "b1", "path": "refs.bib", "type": "text/plain",
                       "size": 40, "text": "@article{a, title={Tides}}"}]}
    return [talk, log, notes, proj]


def _folder(at):
    """That project as Save into folder leaves it, under `at`: the record,
    and beside it each file at its path. A slide names a picture of the
    project, which is kept once."""
    *decks, proj = _project()
    decks[0]["slides"][2]["annots"].append(
        {"k": "image", "x": 20, "y": 40, "w": 30, "h": 30, "pf": "p1",
         "src": "data:image/svg+xml;jvpf=p1;base64,PHN2Zy8+"})
    shot, bib = proj["files"]
    out = {f"{at}/photos/dive.png": base64.b64decode(
               shot.pop("data").split(",")[1]),
           f"{at}/refs.bib": bib.pop("text")}
    for d, m in zip(decks, proj["members"], strict=True):
        m["file"] = d["name"].replace("Reef - ", "My ") + ".junoview.html"
        out[f"{at}/{m['file']}"] = _file(d)
    out[f"{at}/group.junoview.html"] = _file(proj)
    return out


def _file(*decks):
    return json.dumps({"junoview": 1, "presentations": list(decks)})


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    with pytest.MonkeyPatch.context() as mp:
        # the clips and the example, which nothing here needs
        for name in ("find_gifs", "find_home_demos", "find_example"):
            mp.setattr(web, name, lambda: None)
        build_web(out)
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture
def away():
    """A website of files that other pages may read."""
    files: dict[str, str | bytes] = {}

    class Files(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):    # noqa: D401 -- keep pytest clean
            pass

        def do_GET(self):
            body = files.get(unquote(self.path.split("?")[0]))
            self.send_response(404 if body is None else 200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Type", "text/html; charset=utf-8"
                             if self.path.endswith("page.html")
                             else "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(body if isinstance(body, bytes)
                             else (body or "").encode("utf-8"))

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Files)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield files, f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="module")
def chromium():
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    b = launch(pw)
    if b is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    yield b
    b.close()
    pw.stop()


@pytest.fixture
def pg(chromium):
    """A reader's browser, with the introductions seen."""
    ctx = chromium.new_context(viewport={"width": 1300, "height": 800},
                               reduced_motion="reduce")
    for url in ("**/cdn.jsdelivr.net/**", "**/cdn.plot.ly/**",
                "**/*cloudflareinsights.com/**"):
        ctx.route(url, lambda r: r.abort())
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    yield page
    ctx.close()
    assert errors == []


# ---- what is done on them --------------------------------------------------

def _follow(pg, url):
    """The link opened as from somebody else's page: a new load."""
    pg.goto("about:blank")
    pg.goto(url)
    pg.wait_for_function(
        "()=>window.SemApp&&SemApp.deckState&&SemApp.projOn&&SemApp.projOn()"
        "&&!document.documentElement.classList.contains('jv-learn')",
        timeout=30000)
    pg.wait_for_timeout(500)


def _now(pg, wait=500):
    pg.wait_for_timeout(wait)
    return pg.evaluate(NOW)


def _open(pg, words):
    pg.click(f'{PAGE}[data-key*="{words}"]')


def _links(pg, sel, words):
    """A press on a link by its words, wherever its box is drawn."""
    x, y = pg.evaluate(
        "([q,t])=>{const a=[...document.querySelectorAll(q)].find(e=>"
        "e.textContent.trim()===t&&e.getClientRects().length);"
        "const r=a.getBoundingClientRect();"
        "return [r.left+r.width/2,r.top+r.height/2];}", [sel, words])
    pg.mouse.click(x, y)


def _kept(pg):
    return pg.evaluate(KEPT)


def _own_file(pg, site):
    """The reader has a presentation of their own, open on its slide 2."""
    pg.goto(site)
    pg.wait_for_function("typeof window.SemDeckImport==='function'",
                         timeout=60000)
    pg.evaluate("t=>{window.SemDeckImport(t,false);}",
                _file(deck("Mine", 3)))
    pg.wait_for_function("SemApp.deckState()&&SemApp.deckState().name==='Mine'")
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(1500)


# ---- the site's project ----------------------------------------------------

def test_the_sites_project_opens_to_be_looked_at(pg, site):
    _follow(pg, site + "learn/xarray/")
    s = _now(pg)
    assert s["page"] and not s["ribbon"] and s["asked"] == [], s
    assert s["at"] == "#/learn/xarray" and s["title"].startswith("xarray"), s
    assert s["row"] == ["File control", "Copy to my files", "Home"], s
    names = pg.evaluate("[...document.querySelectorAll("
                        f"'{PAGE} .pjf-nm')].map(e=>e.textContent)")
    assert [n.replace(MARK, "") for n in names] == [
        "xarray 1, Beginner", "xarray 2, Intermediate", "xarray 3, Advanced",
        "Quick array notes"]
    assert pg.inner_text("#deck-folder .pjf-about").strip()

    # a file of it is played, and the address says which and where
    _open(pg, "Beginner")
    s = _now(pg)
    assert s["played"] and not s["ribbon"], s
    assert s["at"] == "#/learn/xarray/xarray-beginner/s1", s
    pg.keyboard.press("ArrowRight")
    s = _now(pg)
    assert s["at"] == "#/learn/xarray/xarray-beginner/s2", s
    # Escape is File control, and there it stays: there is no editor behind
    for _ in range(3):
        pg.keyboard.press("Escape")
    s = _now(pg)
    assert s["page"] and not s["ribbon"] and s["at"] == "#/learn/xarray", s
    # none of this is in the reader's browser
    assert [k for k in _kept(pg) if MARK in k] == []
    assert pg.evaluate("localStorage.getItem('junoview:learn')") is None


def test_an_address_opens_the_file_and_the_slide_it_says(pg, site):
    _follow(pg, site + "#/learn/xarray/xarray-beginner/s3")
    s = _now(pg)
    assert s["played"] and s["slide"] == 3 and not s["ribbon"], s
    # another tab of it, and one that is not there
    for part, up in (("xarray-notes", "read"), ("no-such-file", "page")):
        pg.evaluate("h=>{location.hash=h;}", "#/learn/xarray/" + part)
        s = _now(pg, 900)
        assert s[up] and not s["ribbon"], (part, s)
    assert s["at"] == "#/learn/xarray", s
    # Back goes over the files as they were seen
    pg.evaluate("history.back()")
    assert _now(pg, 900)["read"]
    pg.evaluate("history.back()")
    s = _now(pg, 900)
    assert s["played"] and s["at"] == "#/learn/xarray/xarray-beginner/s3", s


def test_a_copy_of_the_sites_project_is_the_readers(pg, site):
    _follow(pg, site + "#/learn/xarray")
    pg.click("#psb-copy")
    s = _now(pg, 1500)
    assert s["at"] == "#/pres/xarray/files" and s["ribbon"], s
    assert s["row"] == [] and s["said"].startswith("Copied to your files"), s
    held = json.loads(pg.evaluate("SemApp.deckRecord('xarray')"))
    names = [m["deck"] for m in held["members"]]
    assert names == ["xarray 1, Beginner", "xarray 2, Intermediate",
                     "xarray 3, Advanced", "Quick array notes"]
    # the shared one is there as before, and says there is a copy
    _follow(pg, site + "#/learn/xarray")
    s = _now(pg)
    assert s["page"] and not s["ribbon"], s
    assert s["row"] == ["File control", "Open my copy", "Home"], s
    pg.click("#psb-copy")
    s = _now(pg, 1500)
    assert s["at"] == "#/pres/xarray/files" and s["ribbon"], s
    n = pg.evaluate("SemApp.deckNames().map(d=>d.name)")
    assert sorted(n) == sorted(names + ["xarray"]), n


# ---- a project behind a link -----------------------------------------------

def test_a_project_behind_a_link_opens_to_be_looked_at(pg, site, away):
    files, url = away
    files["/reef.junoview"] = _file(*_project())
    at = f"#/open/{url}reef.junoview"
    _follow(pg, site + at)
    s = _now(pg)
    assert s["page"] and not s["ribbon"] and s["asked"] == [], s
    assert s["at"] == at and s["title"].startswith("Reef"), s
    assert pg.inner_text("#deck-folder .pjf-about") \
        == "One week at the northern sites"
    assert pg.inner_text("#deck-folder .pjf-from") == "From 127.0.0.1"

    # its own links are followed inside it: to a note, and to a slide
    _open(pg, "Talk")
    s = _now(pg)
    assert s["played"] and s["at"] == at + "#Reef - Talk/s1", s
    _links(pg, ".deck-stage a", "The last slide")
    assert _now(pg)["slide"] == 3
    pg.keyboard.press("Home")
    pg.wait_for_timeout(400)
    _links(pg, ".deck-stage a", "The first note")
    s = _now(pg)
    assert s["read"] and not s["ribbon"], s
    assert s["tabs"] == ["Talk", "Where to go first *"], s
    assert "Start at the channel" in pg.inner_text("#deck-pfile")

    # the logbook, the .bib and the picture are read
    for words, there in (("Diary", "Slide 1 of 2"), ("b1", "Tides"),
                         ("p1", "dive.png")):
        pg.click("#psb-files")
        pg.wait_for_timeout(400)
        _open(pg, words)
        s = _now(pg)
        assert s["read"] and not s["ribbon"], (words, s)
        assert there in pg.inner_text("#deck-pfile"), words
    # and the address of each opens it again
    link = pg.evaluate("location.href")
    assert link.endswith("reef.junoview#~f%3Ap1"), link
    _follow(pg, link)
    assert _now(pg)["read"]
    assert [k for k in _kept(pg) if MARK in k] == []


def test_a_projects_folder_online_opens_with_the_files_beside_it(
        pg, site, away):
    """A repository that has the project's folder in it: the link shows what
    is there, and needs no copy made of it."""
    files, url = away
    files.update(_folder("/work/Reef.junoview"))
    at = f"#/open/{url}work/Reef.junoview/group.junoview.html"
    _follow(pg, site + at)
    s = _now(pg)
    assert s["page"] and s["at"] == at and s["asked"] == [], s
    names = pg.evaluate("[...document.querySelectorAll("
                        f"'{PAGE} .pjf-nm')].map(e=>e.textContent)")
    assert [n.replace(MARK, "") for n in names] == [
        "Talk", "Diary", "Notes", "refs.bib"], names
    # (a picture is shown by itself)
    pg.wait_for_function(f"document.querySelector('{PAGE}.pjf-shot img')"
                         ".naturalWidth===24", timeout=8000)
    # the picture a slide names is the one from the folder
    _open(pg, "Talk")
    pg.keyboard.press("End")
    pg.wait_for_function("(e=>e&&/^data:image\\/png/.test(e.src)"
                         "&&e.naturalWidth===24)(document.querySelector("
                         "'.deck-stage img'))", timeout=8000)
    assert _now(pg)["at"] == at + "#Reef - Talk/s3"
    pg.keyboard.press("Escape")
    pg.wait_for_selector(PAGE)
    assert [k for k in _kept(pg) if MARK in k] == []

    # and all of it is in the copy
    pg.click("#psb-copy")
    pg.wait_for_function("(SemApp.projOn&&SemApp.projOn())==='Reef'")
    pg.wait_for_timeout(1000)
    keys = pg.evaluate("[...document.querySelectorAll('#deck-folder "
                       "[data-key]')].map(e=>e.dataset.key)")
    assert {"d:Reef - Talk", "d:Reef - Diary", "d:Reef - Notes", "f:p1",
            "f:b1", "p:photos"} <= set(keys), keys
    kept = _kept(pg)
    assert any("@article{a, title={Tides}}" in k for k in kept)

    # one that is not there is left out, and said so
    del files["/work/Reef.junoview/My Diary.junoview.html"]
    _follow(pg, site + at)
    s = _now(pg, 100)
    assert s["said"] == "1 file of this project could not be read", s
    assert pg.locator(PAGE).count() == 4


#: a page that hands a project over as a saved file's page does
#: (saved-file.js), and says it is at `path`
HANDS = """<!doctype html><button id="go">Open in Junoview</button><script>
const text=%s,app=%s,path=%s||location.href,heard=[];let w;
document.getElementById('go').onclick=()=>{
  w=window.open(app+'#junoview-handoff');};
addEventListener('message',e=>{
  if(e.source!==w) return;
  heard.push(e.data.junoview);
  if(e.data.junoview==='ready') w.postMessage({junoview:'deck',text:text,
    file:'reef.junoview.html',path:path},new URL(app).origin);});
</script>"""


def test_a_project_handed_over_by_its_page_is_looked_at(pg, site, away):
    """Open in Junoview on a project's own page, on a website: read only, as
    behind a link, with nothing asked and nothing kept."""
    files, url = away

    def hand(name, path=""):
        files[f"/{name}"] = HANDS % (json.dumps(_file(*_project())),
                                     json.dumps(site), json.dumps(path))
        pg.goto(url + name)
        with pg.expect_popup() as p:
            pg.click("#go")
        return p.value

    tab = hand("reef-page.html")
    tab.wait_for_selector(PAGE, timeout=30000)
    s = _now(tab)
    assert s["page"] and not s["ribbon"] and s["asked"] == [], s
    assert s["row"] == ["File control", "Copy to my files", "Home"]
    assert s["at"] == f"#/open/{url}reef-page.html"
    assert "From 127.0.0.1" in tab.inner_text("#deck-folder")
    assert [k for k in _kept(tab) if MARK in k] == []
    pg.wait_for_function("heard.join()==='here,ready,opened'", timeout=5000)
    tab.click("#psb-copy")
    tab.wait_for_function("(SemApp.projOn&&SemApp.projOn())==='Reef'")
    tab.close()

    # a page that says it is on another site is asked about as any file is
    tab = hand("other-page.html", "https://example.org/reef.junoview.html")
    tab.wait_for_function("!document.getElementById('ask-dlg').hidden",
                          timeout=30000)
    assert "Open \u201cReef\u201d?" in tab.inner_text("#ask-dlg")
    assert not _now(tab, 0)["page"]
    tab.close()


def test_nothing_done_to_it_is_kept(pg, site, away):
    """The reader's browser holds what it held, and the reader's own file is
    in the editor's hands again."""
    files, url = away
    files["/reef.junoview"] = _file(*_project())
    _own_file(pg, site)
    was = _kept(pg)
    pg.evaluate("h=>{location.hash=h;}", f"#/open/{url}reef.junoview")
    pg.wait_for_selector(PAGE, timeout=20000)
    pg.wait_for_timeout(500)

    for words in ("Talk", "Diary", "Notes"):
        _open(pg, words)
        pg.wait_for_timeout(500)
        box = pg.evaluate("""()=>{const e=[...document.querySelectorAll(
          '.deck-stage .an-item,#deck-pfile .print-page,#deck-pfile .pjr-note')]
          .find(e=>e.getClientRects().length),r=e.getBoundingClientRect();
          return [r.left+20,r.top+r.height/2];}""")
        # a hand that means to change it
        pg.mouse.dblclick(*box)
        pg.keyboard.type("mine")
        for k in ("Delete", "Backspace", "Control+s", "Control+z",
                  "Control+x", "Control+v", "F2"):
            pg.keyboard.press(k)
        if words == "Talk":
            # the show's pen
            pg.evaluate("document.getElementById('pt-pen')&&"
                        "document.getElementById('pt-pen').click()")
            pg.mouse.move(400, 300)
            pg.mouse.down()
            pg.mouse.move(600, 400, steps=6)
            pg.mouse.up()
            pg.keyboard.press("Escape")
        s = _now(pg)
        assert not s["ribbon"] and s["asked"] == [], (words, s)
        pg.evaluate("document.getElementById('psb-files').click()")
        pg.wait_for_timeout(400)
    s = _now(pg)
    assert s["page"] and s["asked"] == [], s

    # Home: only the reader's file is on it, and nothing was written
    pg.click("#psb-home")
    pg.wait_for_function("document.getElementById('deck').hidden")
    pg.wait_for_timeout(900)
    listed = pg.evaluate("SemApp.deckNames().map(d=>d.name)")
    assert listed == ["Mine"], listed
    assert "Reef" not in pg.inner_text("body")
    now = _kept(pg)
    assert [k for k in now if MARK in k or "Reef" in k] == []
    assert [k for k in was if "Mine" in k and "Slide 1 of 3" in k] \
        == [k for k in now if "Mine" in k and "Slide 1 of 3" in k] != []
    # what was in hand is again, on its slide
    st = pg.evaluate("[(SemApp.deckPres()||{}).name,SemApp.deckState()]")
    assert st[0] == "Mine", st
    # and Back is the project again
    pg.evaluate("history.back()")
    pg.wait_for_selector(PAGE, timeout=20000)
    assert not _now(pg)["ribbon"]


def test_ctrl_p_prints_the_file_that_is_read(pg, site, away):
    """The reader's own file is under it, in the editor's hands, and is not
    what is on screen."""
    _own_file(pg, site)
    files, url = away
    files["/reef.junoview"] = _file(*_project())
    _follow(pg, site + f"#/open/{url}reef.junoview")
    pg.evaluate("""()=>{window.__on=[];
      SemApp.framePrint=f=>{const d=f.contentDocument;
        __on.push([d.title,d.body.innerText.trim(),d.images.length]);};
      window.print=()=>{const r=document.getElementById('print-root');
        __on.push([r.querySelectorAll('.print-page').length,
          r.innerText.trim()]);};}""")

    def printed(words):
        _open(pg, words)
        pg.wait_for_timeout(500)
        pg.evaluate("window.__on=[]")
        pg.keyboard.press("Control+p")
        pg.wait_for_function("window.__on.length>0", timeout=15000)
        got = pg.evaluate("window.__on")
        pg.keyboard.press("Escape")
        pg.wait_for_selector(PAGE)
        assert len(got) == 1, got
        return got[0]
    title, words, _ = printed("Notes")
    assert title == "Notes"
    assert "Start at the channel" in words and "Forty two" in words, words
    pages, words = printed("Diary")
    assert pages == 2 and "Diary" in words and "Mine" not in words, words
    assert printed("p1") == ["dive.png", "", 1]
    title, words, _ = printed("b1")
    assert title == "refs.bib" and "Tides" in words, words
    # nothing of it is a file of the reader's after that either
    assert [k for k in _kept(pg) if MARK in k] == []


def test_copy_to_my_files_and_open_my_copy(pg, site, away):
    files, url = away
    files["/reef.junoview"] = _file(*_project())
    link = site + f"#/open/{url}reef.junoview"
    _follow(pg, link)
    pg.click("#psb-copy")
    s = _now(pg, 1500)
    assert s["at"] == "#/pres/Reef/files" and s["ribbon"], s
    assert s["row"] == [] and s["said"].startswith("Copied to your files"), s
    kept = _kept(pg)
    assert [k for k in kept if MARK in k] == []
    # what is changed in it is the reader's, and is kept
    pg.dblclick('#deck-folder .fdp-row[data-deck="Reef - Talk"] .ct-go')
    pg.wait_for_function("SemApp.deckState().name==='Reef - Talk'")
    pg.wait_for_timeout(700)
    pg.keyboard.press("Control+m")               # a slide of their own
    pg.wait_for_function("SemApp.deckPres().slides.length===4")
    pg.wait_for_timeout(1500)

    # the link again: the project as it was shared, and their copy
    _follow(pg, link)
    s = _now(pg)
    assert s["row"] == ["File control", "Open my copy", "Home"], s
    _open(pg, "Talk")
    pg.wait_for_timeout(500)
    assert pg.evaluate("SemApp.deckPres().slides.length") == 3
    pg.click("#psb-copy")
    s = _now(pg, 1500)
    assert s["at"] == "#/pres/Reef/files" and s["ribbon"], s
    assert len(json.loads(pg.evaluate(
        "SemApp.deckRecord('Reef - Talk')"))["slides"]) == 4
    names = sorted(pg.evaluate("SemApp.deckNames().map(d=>d.name)"))
    assert names == ["Reef", "Reef - Diary", "Reef - Notes", "Reef - Talk"]


def test_a_project_of_that_name_is_asked_about_before_it_is_copied(
        pg, site, away):
    """The reader's own project is called Reef as well. Looking at the
    shared one touches nothing of it; copying asks, and Cancel leaves the
    shared one on screen."""
    files, url = away
    mine = _project("My own words")
    files["/reef.junoview"] = _file(*_project())
    pg.goto(site)
    pg.wait_for_function("typeof window.SemDeckImport==='function'",
                         timeout=60000)
    pg.evaluate("t=>{window.SemDeckImport(t,false);}", _file(*mine))
    pg.wait_for_function("SemApp.projOn()==='Reef'")
    pg.wait_for_timeout(1500)
    held = "SemApp.deckRecord('Reef - Talk')"
    was = pg.evaluate(held)
    assert "My own words" in was

    pg.evaluate("h=>{location.hash=h;}", f"#/open/{url}reef.junoview")
    pg.wait_for_function("document.getElementById('psb-copy').offsetParent",
                         timeout=20000)
    _open(pg, "Talk")
    s = _now(pg)
    assert s["played"] and s["tabs"] == ["Talk *"], s
    assert "Slide 1 of 3" in pg.inner_text(".deck-stage")
    pg.click("#psb-copy")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    assert "Reef" in pg.inner_text("#ask-t")
    pg.click("#ask-cancel")
    s = _now(pg)
    assert s["played"] and not s["ribbon"], s
    assert pg.evaluate(held) == was
    # kept beside it, under a name of its own
    pg.click("#psb-copy")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.click("#ask-alt")
    s = _now(pg, 1500)
    assert s["ribbon"] and s["at"] == "#/pres/Reef 2/files", s
    assert pg.evaluate(held) == was
    copy = json.loads(pg.evaluate("SemApp.deckRecord('Reef 2')"))
    talk = copy["members"][0]["deck"]
    assert talk != "Reef - Talk"
    assert "Slide 1 of 3" in pg.evaluate("n=>SemApp.deckRecord(n)", talk)


def test_a_link_that_does_not_open_says_why(pg, site, away):
    files, url = away
    files["/words.html"] = "<p>Nothing of Junoview's</p>"
    for name, words in (
            ("words.html", "There is no Junoview file at that address"),
            ("gone.junoview", "There is no public file at that address")):
        pg.goto("about:blank")
        pg.goto(site + f"#/open/{url}{name}")
        pg.wait_for_function(
            "t=>document.body.innerText.includes(t)", arg=words,
            timeout=20000)
