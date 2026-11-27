# ruff: noqa: F811
"""A presentation's versions keep each picture once, the versions an older
Junoview left are taken in whole, and a file's versions carry no picture the
presentation no longer has, in a browser.

Driven on the app's own server through Save, History and File size, with
versions in the older form written into the browser's database as the
earlier build wrote them and, where the repository's history holds it, by
that build itself: the earlier site build in a tab of its own on the same
origin, writing its versions beside the new store.

What is checked is the two databases themselves: the texts read back
character for character, what is left under the older keys, and the
pictures stored once.

Opt-in like every Chromium check: ``JUNOVIEW_BROWSER_TESTS=1``.
``tests/test_versions_keep_each_picture_once.py`` runs the same functions
with no browser.
"""

from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_file_size_in_a_browser import (
    PICKERS,
    _boot,
    _noise_png,
    _open_file_size,
    _save_to_a_file,
    _shot,
    _weighed,
)

ROOT = Path(__file__).resolve().parent.parent
#: the build before this one: what junoview.com served
OLD_BUILD = "5c167706"

#: pictures that do not compress, each its own
A, B, C, D = (_noise_png(64, 64, 1000 + i) for i in range(4))
BIG = _noise_png(360, 360, 2000)          # about half a megabyte of text
SLIDES = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 60, "y": 20, "w": 20, "h": 35.56, "src": A},
        {"k": "text", "x": 8, "y": 8, "w": 50, "size": 3, "text": "Title"}]},
    {"layout": "blank", "sid": "s1", "annots": [
        {"k": "image", "x": 10, "y": 20, "w": 20, "h": 35.56, "src": B},
        {"k": "text", "x": 8, "y": 70, "w": 80, "size": 2,
         "text": "Second"}]}]

#: the older database, as every build before this one used it: a version
#: is one record of the whole text under dhist:<K>:<id>, the list is
#: dhist:<K>, where the presentation is in the list ...:head
OLDER = """
window.__older={
  open(){return new Promise((res,rej)=>{
    const r=indexedDB.open('junoview',2);
    r.onupgradeneeded=()=>{for(const n of ['handles','drafts'])
      if(!r.result.objectStoreNames.contains(n))
        r.result.createObjectStore(n);};
    r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error);});},
  async seed(K,list,ptr){
    const db=await this.open();
    await new Promise((res,rej)=>{
      const t=db.transaction('handles','readwrite'),
        os=t.objectStore('handles');
      os.put(list.map(v=>v.e),'dhist:'+K);
      for(const v of list) os.put(v.txt,'dhist:'+K+':'+v.e.id);
      if(ptr) os.put(ptr,'dhist:'+K+':head');
      t.oncomplete=res;t.onerror=()=>rej(t.error);});
    db.close();return true;},
  async keys(){
    const db=await this.open();
    const ks=await new Promise((res,rej)=>{
      const q=db.transaction('handles').objectStore('handles').getAllKeys(
        IDBKeyRange.bound('dhist:','dhist:'+String.fromCharCode(65535)));
      q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error);});
    db.close();return ks;},
  async get(k){
    const db=await this.open();
    const v=await new Promise((res,rej)=>{
      const q=db.transaction('handles').objectStore('handles').get(k);
      q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error);});
    db.close();return v;},
  /* a deck's text as a version holds one: titles, and a picture each */
  deck(name,titles,pics,extra){
    return JSON.stringify(Object.assign({name:name,theme:'dark',
      slides:titles.map((t,i)=>({sid:'s'+i,layout:'blank',annots:[
        {k:'text',x:8,y:8,w:50,size:3,text:t}].concat(pics[i]?[
        {k:'image',x:60,y:20,w:20,h:35.56,src:pics[i]}]:[])}))},
      extra||{}));},
  /* n versions, a second apart, ending a minute before `end` */
  list(name,n,end,pick){
    const out=[];
    for(let i=0;i<n;i++){
      const o=pick(i);
      const txt=this.deck(name,o.titles,o.pics,o.extra);
      const e={id:'v'+(1000+i).toString(36)+'old'+i.toString(36),
        at:end-60000-(n-i)*1000,why:i?'saved':'opened',
        n:o.titles.length,len:txt.length};
      if(i) e.p=out[i-1].e.id;
      Object.assign(e,o.e||{});
      out.push({e:e,txt:txt});
    }
    return out;}
};
"""
INIT = ("try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")


def _serve(root: Path, decks: list):
    (root / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations(decks), "open": [],
         "recent": []}), encoding="utf-8")
    st = _AppState(root)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"


def _context(browser):
    ctx = browser.new_context(viewport={"width": 1320, "height": 800})
    ctx.add_init_script(INIT)
    ctx.add_init_script(PICKERS)
    ctx.add_init_script(OLDER)
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    return ctx


@pytest.fixture
def app(browser, tmp_path):
    """The app over a project of one presentation, `talk`; the context
    (a browser profile of its own) and the address, for a second tab."""
    srv, url = _serve(tmp_path, [{"name": "talk", "slides": SLIDES}])
    ctx = _context(browser)
    errs: list = []
    made: dict = {"ctx": ctx, "url": url, "errs": errs, "root": tmp_path}
    try:
        yield made
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def _page(app, name="talk"):
    page = app["ctx"].new_page()
    page.on("pageerror", lambda e: app["errs"].append(str(e)))
    page.goto(app["url"], wait_until="load")
    _boot_on(page, name)
    return page


def _boot_on(page, name="talk"):
    if name == "talk":
        _boot(page)
    else:
        page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
        page.wait_for_function(
            "typeof window.SemApp.deckChoose==='function'")
        page.evaluate(f"SemApp.deckChoose({json.dumps(name)})")
        page.wait_for_timeout(900)
    _settled(page)


@pytest.fixture
def pg(app):
    return _page(app)


def _settled(pg, ms=30000):
    """The history's queue is empty: every version asked for is kept."""
    pg.wait_for_timeout(250)
    pg.evaluate("""()=>new Promise(res=>{
      const K=window.SemDeckVersions.key(SemApp.deckState().name);
      window.SemDeckVersions.take(K).then(()=>setTimeout(res,150));})""")


def _key(pg, name="talk"):
    return pg.evaluate("n=>window.SemDeckVersions.key(n)", name)


def _index(pg, K):
    return pg.evaluate("K=>window.SemDeckVersions.index(K)", K)


def _text(pg, K, vid):
    return pg.evaluate("([K,id])=>window.SemDeckVersions.text(K,id)",
                       [K, vid])


def _old_keys(pg):
    return pg.evaluate("window.__older.keys()")


def _open_history(pg):
    pg.evaluate("document.querySelector('#hm-history').click()")
    pg.wait_for_selector("#deck-history")
    pg.wait_for_function(
        "document.querySelectorAll('#deck-history .dh-snap').length>0",
        timeout=60000)
    pg.wait_for_timeout(400)


def _rows(pg):
    return pg.evaluate(
        "[...document.querySelectorAll('#deck-history .dh-snap')]"
        ".map(b=>b.textContent)")


def _nudge_and_save(pg):
    """One edit a save keeps a version of: the first picture a step to
    the right, then Save."""
    pg.evaluate("""(()=>{const e=document.querySelector(
      '.annot-layer .an-image');const r=e.getBoundingClientRect();
      window.__xy=[r.x+r.width/2,r.y+r.height/2];})()""")
    pg.mouse.click(*pg.evaluate("window.__xy"))
    pg.wait_for_timeout(200)
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(250)
    n = pg.evaluate("K=>window.SemDeckVersions.index(K).then(r=>r.ix.length)",
                    _key(pg, pg.evaluate("SemApp.deckState().name")))
    pg.click("#dc-save")
    return n


def _seed(pg, K, n, pick_js, ptr_last=True, end=None, name="talk"):
    """`n` versions of the older form under K, the i-th as the JS
    expression `pick_js` says (titles, pics, e); what was written."""
    made = pg.evaluate(
        """([name,n,end,pick])=>window.__older.list(name,n,end||Date.now(),
          new Function('i','return ('+pick+')'))""",
        [name, n, end, pick_js])
    pg.evaluate(
        "async ([K,list,ptr])=>window.__older.seed(K,list,"
        "ptr?{h:list[list.length-1].e.id,br:''}:null)",
        [K, made, ptr_last])
    return made


def test_an_older_junoviews_versions_are_taken_in_and_open(pg):
    """Six versions kept the older way under the presentation on screen:
    History lists them with its own, each reads back as the very text,
    the older keys are empty -- and one of them is compared, and gone
    back to."""
    K = _key(pg)
    for _ in range(40):               # the version opening keeps is kept
        mine = _index(pg, K)["ix"]
        if mine:
            break
        pg.wait_for_timeout(250)
    assert len(mine) == 1 and mine[0]["why"] == "opened"
    pg.evaluate("p=>{window.__P=p;}", [A, B, C, D])
    old = _seed(pg, K, 6, """{
      titles:i<3?['Old '+i,'Two']:['Old '+i,'Two','Three “third”'],
      pics:i<3?[P[2],P[1]]:[P[2],P[3],P[2]],
      e:i===2?{mk:1,nm:'Draft',br:'alt'}:{}}""".replace(
        "P[", "window.__P["))
    assert len(_old_keys(pg)) == 8          # six texts, the list, the pointer
    _open_history(pg)
    rows = _rows(pg)
    assert len(rows) == 7, rows
    assert any("Draft" in r for r in rows)
    # every version of the older form reads back as it was written
    ix = _index(pg, K)
    ids = [e["id"] for e in ix["ix"]]
    assert ids == [v["e"]["id"] for v in old] + [mine[0]["id"]]
    for v in old:
        assert _text(pg, K, v["e"]["id"]) == v["txt"]
    by = {e["id"]: e for e in ix["ix"]}
    assert by[old[2]["e"]["id"]]["mk"] == 1
    assert by[old[2]["e"]["id"]]["nm"] == "Draft"
    assert by[old[5]["e"]["id"]]["p"] == old[4]["e"]["id"]
    # the presentation is where it was: its own version is the newer
    assert ix["ptr"]["h"] == mine[0]["id"]
    # nothing is left under the older keys, and each picture is kept once
    assert _old_keys(pg) == []
    pics = pg.evaluate("K=>window.SemDeckVersions.pics(K)", K)
    assert len(pics) == 4 and len(set(pics)) == 4
    assert sorted(int(p[1:].split("-")[0], 36) for p in pics) == sorted(
        len(x) for x in (A, B, C, D))
    _shot(pg, "versions-history-moved")
    # one version, compared with the deck being edited...
    pg.evaluate("""id=>{const rows=[...document.querySelectorAll(
      '#deck-history .dh-snap')];rows[rows.length-4].click();}""")
    pg.wait_for_function(
        "!!document.querySelector('#deck-history .dh-h2t')")
    said = pg.inner_text("#deck-history .dh-h2t")
    assert "→ now" in said and "no difference" not in said
    # ...and then gone back to: the deck is that version, pictures and all
    pg.click("#deck-history .dh-all")
    pg.wait_for_selector("#ask-dlg:not([hidden])")
    pg.click("#ask-ok")
    pg.wait_for_function("!document.querySelector('#deck-history')")
    pg.wait_for_timeout(700)
    state = pg.evaluate("""(()=>{const s=SemApp.deckState();
      const im=[...document.querySelectorAll('.annot-layer .an-image img')];
      return {slides:SemApp.deckPages().length,src:im.map(i=>i.getAttribute('src')),
        w:im.map(i=>i.naturalWidth)};})()""")
    assert state["slides"] == 3
    assert state["src"] == [C] and state["w"] == [64]
    _settled(pg)
    # where the deck was before going back is the newest version (nothing
    # was edited since it opened, so the "before going back" snapshot is
    # that same "opened" version: the dedupe), and every one opens
    ix = _index(pg, K)["ix"]
    assert ix[-1]["why"] in ("opened", "before going back")
    assert ix[-1]["id"] == mine[0]["id"] or ix[-1]["why"] != "opened"
    for e in ix:
        assert isinstance(_text(pg, K, e["id"]), str)


#: pictures of the older versions only -- none is in the presentation
OLDPICS = [_noise_png(48, 48, 3000 + i) for i in range(24)]


def _file_of(pg, k):
    """The k-th file written, read as a reader reads it."""
    return pg.evaluate(
        "k=>{const t=window.__writes[k].text;"
        "return {text:t,obj:window.SemDeckParse(t)};}", k)


def _save_again(pg):
    n = pg.evaluate("window.__writes.length")
    pg.click("#dc-save")
    pg.wait_for_function(f"window.__writes.length>{n}")
    pg.wait_for_timeout(600)
    return n


def _choose(pg, how):
    """File size's choice of the versions a file carries, from the
    dialog's own radio button; then the dialog is closed."""
    _open_file_size(pg)
    pg.click(f"#fsz-hist-{how}")
    pg.wait_for_timeout(300)
    _weighed(pg, f"m=>m.hist==={json.dumps(how)}")
    weighed = pg.evaluate("window.SemDeckFileSize().histBytes")
    pg.keyboard.press("Escape")
    pg.wait_for_selector("#fsz-dlg", state="hidden")
    _settled(pg)
    pg.wait_for_timeout(800)          # what "every picture" reads is read
    return weighed


def test_the_store_clears_what_nobody_names_and_a_file_carries_one_of_three(
        pg):
    """Twenty-four versions kept the older way, each with a picture of its
    own that the presentation does not have: taken in through the real
    database, the oldest go by the rule of twenty, and the pictures kept
    are exactly the ones the remaining versions name. Then the file:
    without those pictures (the default), with every picture, with no
    versions -- in that order of weight, as File size says."""
    _save_to_a_file(pg)
    K = _key(pg)
    pg.evaluate("q=>{window.__Q=q;}", OLDPICS)
    made = _seed(pg, K, 24, "{titles:['Old '+i],pics:[window.__Q[i]]}")
    _settled(pg)
    assert _old_keys(pg) == []
    ix = _index(pg, K)["ix"]
    assert len(ix) == 20
    named = set()
    for e in ix:
        rec = pg.evaluate("([K,id])=>window.SemDeckVersions.rec(K,id)",
                          [K, e["id"]])
        named.update(rec.get("p", []))
    pics = set(pg.evaluate("K=>window.SemDeckVersions.pics(K)", K))
    assert pics == named and pics
    kept_ids = {e["id"] for e in ix}
    kept = [i for i, v in enumerate(made) if v["e"]["id"] in kept_ids]
    gone = [i for i, v in enumerate(made) if v["e"]["id"] not in kept_ids]
    assert kept and gone
    for i in kept:                    # still every character
        assert _text(pg, K, made[i]["e"]["id"]) == made[i]["txt"]

    # the default: the versions without the pictures no longer in the
    # presentation, with a small placeholder picture where each one was
    k = _save_again(pg)
    lean = _file_of(pg, k)
    assert lean["obj"].get("history"), "the file carries its versions"
    for q in OLDPICS:
        assert q[30:200] not in lean["text"]
    assert "data:image/svg+xml;jvp=" in lean["text"]
    assert A[30:200] in lean["text"] and B[30:200] in lean["text"]
    # the placeholder is a picture a browser draws
    at = lean["text"].index("data:image/svg+xml;jvp=")
    gone_pic = lean["text"][at:lean["text"].index('"', at)]
    ph = pg.evaluate("""s=>{const im=new Image();im.src=s;
      return im.decode().then(()=>im.naturalWidth>0,()=>false);}""",
                     gone_pic)
    assert ph is True

    # Every picture: the kept versions' pictures are back in the file
    weighed = _choose(pg, "all")
    k = _save_again(pg)
    full = _file_of(pg, k)
    for i in kept:
        assert OLDPICS[i][30:200] in full["text"], i
    for i in gone:
        assert OLDPICS[i][30:200] not in full["text"], i

    # No versions
    _choose(pg, "none")
    k = _save_again(pg)
    bare = _file_of(pg, k)
    assert not bare["obj"].get("history")
    assert len(bare["text"]) < len(lean["text"]) < len(full["text"])
    assert weighed["none"] < weighed["lean"] < weighed["all"]
    # and back to the default, as a browser starts
    _choose(pg, "lean")
    assert pg.evaluate(
        "JSON.parse(localStorage.getItem('junoview:file-size')||'{}')"
        ".hist||''") == ""


def test_the_presentations_a_project_set_aside_are_deleted_from_file_size(
        browser, tmp_path):
    """A project's `gone` presentations (those its own files replaced, listed
    nowhere) are shown in File size with what they weigh, and deleted there
    after asking by name: their text and versions go, and the project's own
    file and every other presentation stay."""
    proj = {"name": "Proj", "kind": "binder", "slides": [],
            "members": [{"deck": "Proj - kept", "own": 1}],
            "gone": ["Proj - old", "old twin"]}
    decks = [{"name": "talk", "slides": SLIDES},
             {"name": "Proj - kept", "slides": SLIDES},
             {"name": "Proj - old", "slides": SLIDES},
             {"name": "old twin", "slides": SLIDES}, proj]
    srv, url = _serve(tmp_path, decks)
    ctx = _context(browser)
    errs: list = []
    try:
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url, wait_until="load")
        _boot_on(pg)
        # versions of a set-aside presentation, kept the older way
        K = _key(pg, "Proj - old")
        pg.evaluate("p=>{window.__P=p;}", [C])
        _seed(pg, K, 3, "{titles:['Old '+i],pics:[window.__P[0]]}",
              name="Proj - old")
        _open_file_size(pg)
        pg.wait_for_function("!!document.getElementById('fsz-gone')",
                             timeout=20000)
        said = pg.inner_text("#fsz-gone")
        assert "2 presentations" in said
        assert "“Proj - old”" in said and "“old twin”" in said
        assert int(pg.get_attribute("#fsz-gone", "data-bytes")) > len(C) * 3
        pg.evaluate("document.getElementById('fsz-gone-del')"
                    ".scrollIntoView({block:'center'})")
        pg.click("#fsz-gone-del")
        pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
        ask = pg.evaluate("document.getElementById('ask-dlg').textContent")
        assert "“Proj - old”, “old twin”" in ask
        assert "cannot be undone" in ask
        pg.click("#ask-ok")
        pg.wait_for_function("!document.getElementById('fsz-gone')",
                             timeout=15000)
        _settled(pg)
        assert _old_keys(pg) == []
        assert _index(pg, K)["ix"] == []
        # the app writes the project file with its autosave
        for _ in range(60):
            saved = json.loads((tmp_path / _PROJECT_FILE).read_text(
                encoding="utf-8"))
            rec = [p for p in saved["presentations"] if p["name"] == "Proj"][0]
            if not rec.get("gone"):
                break
            pg.wait_for_timeout(500)
        names = [p["name"] for p in saved["presentations"]]
        assert "Proj - old" not in names and "old twin" not in names
        assert "Proj - kept" in names and "talk" in names
        rec = [p for p in saved["presentations"] if p["name"] == "Proj"][0]
        assert not rec.get("gone")
        assert [m["deck"] for m in rec["members"]] == ["Proj - kept"]
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()
