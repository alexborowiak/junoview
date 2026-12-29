"""A link to a file somebody has put online (60h-share-a-link.js).

The link is Junoview's address with the file's after it: File > Share a link
makes one and #/open/ follows one. The functions that read an address, make a
link and say what a file holds are called here; making and following a link are
driven in a real browser (JUNOVIEW_BROWSER_TESTS=1) against a small website of
the test's own, which lets other pages read some of its files and not others.
"""

from __future__ import annotations

import http.server
import json
import os
import threading

import pytest

import test_notes_rows_in_a_browser as _rows
from decks_browser_helpers import INIT
from helpers_js import lift_fn, run_json
from junoview import assets

site = _rows.site
browser = _rows.browser

in_a_browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

DECK = assets.deck_js()
APP = assets.app_js()

FNS = "\n".join(lift_fn(DECK, n) for n in (
    "wlAddr", "wlTyped", "wlHost", "wlFile", "wlLink", "wlFound", "wlRead",
    "presKind", "isViewPres", "isColPres"))
PAGE = """
  var JV_WEB='https://junoview.com/',APP={mode:'app'},
    location={protocol:'http:',origin:'http://127.0.0.1:8',pathname:'/'};
  function parseDeckText(t){return JSON.parse(t);}
""" + FNS


def test_an_address_is_read_as_it_is_typed():
    got = run_json(PAGE + """
      console.log(JSON.stringify([
        'https://example.org/a%20talk.junoview.html',
        ' "https://example.org/talk.html#part" ',
        'github.com/me/talks/blob/main/talk.junoview.html',
        'example.org:8443/talk.html?v=2',
        'http://127.0.0.1:8000/talk.html',
        'https://junoview.com/#/open/https://example.org/talk.html',
        /* not addresses this can read */
        'http://example.org/talk.html','ftp://example.org/x','C:/talk.html',
        'my talk','talk','https://','mailto:me@example.org',
        'https://me:secret@example.org/talk.html',''
      ].map(wlTyped)));""")
    assert got == [
        "https://example.org/a%20talk.junoview.html",
        "https://example.org/talk.html",
        "https://github.com/me/talks/blob/main/talk.junoview.html",
        "https://example.org:8443/talk.html?v=2",
        "http://127.0.0.1:8000/talk.html",
        "https://example.org/talk.html",
        "", "", "", "", "", "", "", "", ""]


def test_a_link_gives_its_address_back():
    got = run_json(PAGE + """
      var addr=wlTyped("https://example.org/me/talk (1)'s.html?a=1&b=2"),
        link=wlLink(addr),rest=link.split('#/open/')[1];
      APP.mode='web';location.protocol='https:';location.origin='https://j.org';
      location.pathname='/app/';
      console.log(JSON.stringify({link:link,back:wlAddr(rest),
        coded:wlAddr(encodeURIComponent(addr)),own:wlLink(addr),
        bad:[wlAddr('ftp://x/y'),wlAddr(''),wlAddr('https%3A%2F%2Fa.org%2F%'),
          wlAddr('javascript:alert(1)')],
        file:[wlFile(addr),wlFile('https://example.org/')],
        host:wlHost('https://www.example.org/x')}));""")
    # readable, and nothing in it that ends a link in a message or Markdown
    assert got["link"] == ("https://junoview.com/#/open/https://example.org"
                           "/me/talk%20%281%29%27s.html?a=1&b=2")
    assert got["back"] == ("https://example.org/me/talk%20%281%29%27s.html"
                           "?a=1&b=2")
    assert got["coded"].startswith("https://example.org/me/talk%20(1)")
    # a site of its own links to itself
    assert got["own"].startswith("https://j.org/app/#/open/https://")
    assert got["bad"] == ["", "", "", ""]
    assert got["file"] == ["talk (1)'s.html", "example.org"]
    assert got["host"] == "example.org"


def test_what_a_file_holds_in_words():
    got = run_json(PAGE + """
      function f(list){var x=wlFound(JSON.stringify(
        {junoview:1,presentations:list}));return x&&[x.name,x.what,x.show,x.one];}
      var s=[{},{}];
      console.log(JSON.stringify([
        f([{name:'Talk',slides:s}]),f([{name:'One',slides:[{}]}]),
        f([{name:'Log',kind:'logbook',slides:s}]),
        f([{name:'Board',kind:'starboard',slides:[{}]}]),
        f([{name:'Notes',kind:'notes',slides:[],cards:[{}]}]),
        f([{name:'Figs',kind:'collection',slides:[]}]),
        f([{name:'A',slides:s},{name:'B',slides:s},
          {name:'Trip',kind:'binder',slides:[]}]),
        f([]),wlFound('not JSON'),wlFound('{"cells":[]}')]));""")
    assert got == [
        ["Talk", "2 slides", True, True],
        ["One", "1 slide", True, True],
        ["Log", "A logbook, 2 pages", False, True],
        ["Board", "A starboard", True, True],
        ["Notes", "A notes page, 1 note", False, True],
        ["Figs", "A collection", False, True],
        ["Trip", "A project, 2 files", False, False],
        None, None, None]


def test_an_address_that_cannot_be_read_says_why():
    got = run_json(PAGE + """
      var how=[],online=true,navigator={get onLine(){return online;}};
      function site(cors,status,body,there){
        fetch=function(u,o){
          how.push([o.mode||'cors',o.credentials,o.referrerPolicy,o.cache]);
          if(o.mode==='no-cors') return there?Promise.resolve({})
            :Promise.reject(new TypeError('Failed to fetch'));
          if(!cors) return Promise.reject(new TypeError('Failed to fetch'));
          return Promise.resolve({ok:status===200,status:status,
            text:function(){return Promise.resolve(body);}});};
        return wlRead('https://www.example.org/t.html').then(
          function(f){return f.name;},function(e){return [e.message,!!e.shut];});
      }
      var fetch;
      (async function(){
        var r=[await site(true,200,'{"slides":[],"name":"T"}'),
          await site(true,404,''),await site(true,403,''),
          await site(true,200,'<html>'),await site(false,0,'',true),
          await site(false,0,'',false)];
        online=false;r.push(await site(false,0,'',true));
        console.log(JSON.stringify({r:r,how:how.slice(0,1)}));
      })();""")
    assert got["r"] == [
        "T",
        ["There is no public file at that address", False],
        ["example.org answered with error 403", False],
        ["There is no Junoview file at that address", False],
        ["example.org does not let Junoview read the file", True],
        ["No answer from example.org", False],
        ["This computer is offline", False]]
    # nobody's sign-in and nobody's page goes with the request
    assert got["how"] == [["cors", "omit", "no-referrer", "no-store"]]


def test_the_address_bar_and_the_open_box_follow_a_link():
    route = lift_fn(APP, "applyHash")
    assert "parts[0]==='open'&&parts[1]" in route
    # the address as it was written: its slashes are its own
    assert r"replace(/^#\/?open\//,'')" in route
    assert "||parts[0]==='open'" in APP.split(
        "APP.applyInitialRoute=function(){")[1].split("tryRoute();")[0]
    typed = lift_fn(APP, "openTyped")
    assert typed.index("open") < typed.index("repoParse")
    # copies off for a guest of a live share: no way round it here
    assert "liveNoCopy()" in lift_fn(DECK, "wlShare")
    assert ".deck.live-nocopy #mi-weblink" in assets.deck_css()


# ---- in a browser ---------------------------------------------------------

def _deck(name, n, extra=""):
    return {"name": name, "slides": [
        {"layout": "blank", "panes": [], "sid": f"s{i}", "annots": [
            {"k": "text", "x": 12, "y": 20, "w": 70, "h": 16, "size": 3,
             "oid": f"o{i}", "text": f"Slide {i + 1}{extra}"}]}
        for i in range(n)]}


def _page(deck):
    return ('<!doctype html><script type="application/json" '
            'id="junoview-data">' + json.dumps(
                {"junoview": 1, "presentations": [deck]}) + "</script>")


@pytest.fixture()
def web():
    """A website of files: what is under /shut/ is not for other pages."""
    files: dict = {}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            body = files.get(self.path.split("?")[0])
            self.send_response(404 if body is None else 200)
            if not self.path.startswith("/shut/"):
                self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write((body or "").encode("utf-8"))

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield files, f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()
    srv.server_close()


@pytest.fixture()
def tab(browser):  # noqa: F811
    ctx = browser.new_context(viewport={"width": 1300, "height": 800},
                              reduced_motion="reduce")
    ctx.grant_permissions(["clipboard-read", "clipboard-write"])
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    yield pg
    ctx.close()
    assert errs == [], errs


def _asks(pg):
    return pg.evaluate(
        "(d=>d.hidden?'':[d.querySelector('#ask-t').textContent,"
        "d.querySelector('#ask-what').textContent,"
        "...[...d.querySelectorAll('.aa-foot button')].filter(b=>!b.hidden)"
        ".map(b=>b.textContent.trim())].join(' | '))"
        "(document.getElementById('ask-dlg'))")


def _wait_ask(pg):
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=20000)


def _here(pg):
    return pg.evaluate(
        "[SemApp.deckState()&&SemApp.deckState().name,"
        "((SemApp.deckPres()||{}).slides||[]).length,"
        "!!document.fullscreenElement,decodeURIComponent(location.hash)]")


@in_a_browser
def test_following_a_link(tab, site, web):  # noqa: F811
    pg, (files, at) = tab, web
    files["/ok/ice.junoview.html"] = _page(_deck("Ice talk", 3))
    link = f"#/open/{at}/ok/ice.junoview.html"
    pg.goto(site + link, wait_until="load")
    _wait_ask(pg)
    # what it is and where from, before anything is opened
    assert _asks(pg) == ("Open “Ice talk”? | 3 slides, from 127.0.0.1"
                         " | Open | Cancel | Present")
    assert _here(pg)[0] is None
    # somebody who came for the file is not shown Home's introduction
    assert pg.evaluate("localStorage.getItem('junoview:intro')") is None
    pg.click("#ask-ok")
    pg.wait_for_function("!!document.fullscreenElement", timeout=8000)
    assert _here(pg) == ["Ice talk", 3, True, "#/pres/Ice talk/s1"]
    pg.keyboard.press("Escape")
    pg.wait_for_function("!document.fullscreenElement", timeout=8000)

    def follow():
        pg.evaluate("h=>{location.hash=h;}", link)
        _wait_ask(pg)

    # a newer copy online, and nothing changed here: the newer one opens
    files["/ok/ice.junoview.html"] = _page(_deck("Ice talk", 4, " new"))
    follow()
    pg.click("#ask-alt")
    pg.wait_for_function("SemApp.deckPres().slides.length===4", timeout=8000)
    pg.wait_for_timeout(400)
    assert _asks(pg) == "" and _here(pg)[2] is False
    # changed here too: that is asked about, as any file is
    box = pg.locator(".an-item").first.bounding_box()
    pg.mouse.dblclick(box["x"] + box["width"] / 2,
                      box["y"] + box["height"] / 2)
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+a")
    pg.keyboard.type("mine")
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(700)
    files["/ok/ice.junoview.html"] = _page(_deck("Ice talk", 5, " newer"))
    follow()
    pg.click("#ask-alt")
    pg.wait_for_timeout(600)
    assert _asks(pg).startswith("“Ice talk” is already here")
    pg.click("#ask-cancel")
    pg.wait_for_timeout(300)
    assert _here(pg)[1] == 4
    # Cancel opens nothing, and the address says what is on screen
    follow()
    pg.click("#ask-cancel")
    pg.wait_for_timeout(300)
    assert _here(pg) == ["Ice talk", 4, False, "#/pres/Ice talk/s1"]


@in_a_browser
def test_making_a_link(tab, site, web):  # noqa: F811
    pg, (files, at) = tab, web
    pg.goto(site, wait_until="load")
    pg.wait_for_function("typeof window.SemDeckImport==='function'")
    pg.evaluate("t=>{window.SemDeckImport(t,false);}",
                _page(_deck("Ice talk", 3)))
    pg.wait_for_timeout(900)
    files["/ok/same.html"] = pg.evaluate("SemDeckFileHtml()")
    files["/ok/old.html"] = _page(_deck("Ice talk", 2))
    files["/ok/other.html"] = _page(_deck("Snow", 2))
    files["/shut/ice.html"] = files["/ok/same.html"]
    pg.click("#dc-file")
    pg.click("#mi-weblink")
    _wait_ask(pg)

    def note(addr):
        pg.fill("#ask-in", addr)
        pg.wait_for_function(
            "a=>!/^(|Reading.*)$/.test(document.getElementById('ask-note')"
            ".textContent)", arg=None, timeout=8000)
        return pg.evaluate("document.getElementById('ask-note').textContent")

    assert note(at + "/ok/old.html") == (
        "The copy online is not the same as this presentation")
    assert note(at + "/ok/other.html") == (
        "That address has “Snow”, not this presentation")
    assert note(at + "/shut/ice.html").startswith(
        "127.0.0.1 does not let Junoview read the file. ")
    # no link is copied for a file nobody could open
    pg.click("#ask-ok")
    pg.wait_for_timeout(200)
    assert _asks(pg).startswith("Share a link | ")
    # the copy to put online, and the question stays
    with pg.expect_download() as got:
        pg.click("#ask-alt")
    assert got.value.suggested_filename == "Ice talk.junoview.html"
    assert _asks(pg).startswith("Share a link | ")
    assert pg.input_value("#ask-in") == at + "/shut/ice.html"
    assert note(at + "/ok/same.html") == "The copy online is up to date"
    pg.click("#ask-ok")
    pg.wait_for_timeout(300)
    assert _asks(pg) == ""
    link = pg.evaluate("navigator.clipboard.readText()")
    assert link == f"https://junoview.com/#/open/{at}/ok/same.html"
    # the address is remembered for the next time
    pg.evaluate("document.getElementById('mi-weblink').click()")
    assert pg.input_value("#ask-in") == at + "/ok/same.html"
