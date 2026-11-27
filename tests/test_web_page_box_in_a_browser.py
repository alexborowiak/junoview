# ruff: noqa: F811
"""A better web page box: page zoom, an offline snapshot used in PDF and
.pptx, and a warning when a site refuses to be framed.

The server's check is driven against a local server sending each kind of
header. In the browser, the checks cover the page's zoom, the Web page menu,
a picture taken of the box (the screen share is stood in for by a canvas
stream, since a headless browser has no screen to share), and the picture
standing in for the page on a Story card.

The browser half is opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from junoview.server.routes import frame_check
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

HEADERS = {
    "/deny": [("X-Frame-Options", "DENY")],
    "/same": [("X-Frame-Options", "sameorigin")],
    "/csp": [("Content-Security-Policy",
              "default-src 'self'; frame-ancestors 'self' https://a.example")],
    "/cspnone": [("Content-Security-Policy", "frame-ancestors 'none'")],
    "/open": [("Content-Security-Policy", "frame-ancestors *")],
    "/plain": [],
}


class _H(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        self.send_response(200)
        for k, v in HEADERS.get(self.path, []):
            self.send_header(k, v)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<p>x</p>")

    def log_message(self, *a):
        pass


def test_the_frame_check_reads_the_headers_only():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        got = {p: frame_check(base + p) for p in HEADERS}
    finally:
        srv.shutdown()
        srv.server_close()
    assert got["/deny"] == {"refuses": True, "why": "X-Frame-Options: DENY",
                            "reached": True}
    assert got["/same"]["refuses"] and "SAMEORIGIN" in got["/same"]["why"]
    assert got["/csp"]["refuses"]
    assert got["/csp"]["why"] == "frame-ancestors 'self' https://a.example"
    assert got["/cspnone"]["refuses"]
    assert not got["/open"]["refuses"] and not got["/plain"]["refuses"]
    # nowhere to reach is not a refusal; a bad address is an error
    assert frame_check("http://127.0.0.1:1/x")["reached"] is False
    try:
        frame_check("ftp://example.com")
    except ValueError:
        pass
    else:
        raise AssertionError("an ftp address was checked")


DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 80, "y": 70, "w": 10, "h": 17.78, "src": SQUARE},
    {"k": "web", "x": 10, "y": 10, "w": 50, "h": 50,
     "url": "https://example.com/", "wz": 50},
    {"k": "text", "x": 10, "y": 70, "w": 40, "text": "Words",
     "anim": {"type": "fade", "order": 0}}]}]

SLIDES = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides")

# a red screen to share: what the browser would hand over for this tab
STUB = """(()=>{navigator.mediaDevices.getDisplayMedia=async function(){
  const c=document.createElement('canvas');c.width=innerWidth;
  c.height=innerHeight;const g=c.getContext('2d');
  const paint=()=>{g.fillStyle='#ff0000';g.fillRect(0,0,c.width,c.height);};
  paint();setInterval(paint,50);return c.captureStream(20);};})()"""


def _select_web(pg):
    xy = pg.evaluate("(()=>{const r=document.querySelector('#deck-stage "
                     ".annot-layer .an-item[data-idx=\"1\"]')"
                     ".getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(300)


def test_zoom_a_picture_of_it_and_where_the_picture_stands_in(open_deck):
    pg = open_deck(DECK)
    # the page at 50%: drawn twice as large and scaled back to the box
    st = pg.evaluate("(f=>[f.style.width,f.style.transform])(document."
                     "querySelector('#deck-stage .an-webframe'))")
    assert st == ["200%", "scale(0.5)"]
    _select_web(pg)
    assert pg.evaluate("!document.getElementById('fmt-webpage').hidden")
    pg.evaluate("document.getElementById('fmt-webpage').click()")
    pg.wait_for_selector("#web-menu", state="visible")
    assert "50%" in pg.evaluate(
        "document.querySelector('#web-menu .web-zoomval').textContent")
    pg.evaluate("""Array.from(document.querySelectorAll('#web-menu .dbtn'))
      .find(b=>b.textContent.trim()==='Larger').click()""")
    pg.wait_for_timeout(300)
    assert pg.evaluate(SLIDES + "[0].annots[1].wz") == 60
    assert "No picture yet" in pg.evaluate(
        "document.getElementById('web-menu').textContent")
    # take a picture of it
    pg.evaluate(STUB)
    pg.evaluate("""Array.from(document.querySelectorAll('#web-menu .vw-opt'))
      .find(b=>/Take a picture/.test(b.textContent)).click()""")
    pg.wait_for_function(SLIDES + "[0].annots[1].snap", timeout=8000)
    a = pg.evaluate(SLIDES + "[0].annots[1]")
    assert a["snap"].startswith("data:image/jpeg")
    assert len(a["snapAt"]) == 10
    # the live page stays live on the slide...
    assert pg.evaluate("!!document.querySelector('#deck-stage "
                       ".an-webframe')")
    # ...and the picture stands in where a live page cannot be: a Story
    # picture, a printed page, offline
    pg.evaluate("document.getElementById('anim-story').click()")
    pg.wait_for_selector("#story-strip .story-stop[data-stop=\"1\"]")
    pg.wait_for_function("!!document.querySelector('#story-strip "
                         ".an-websnap')", timeout=5000)
    assert not pg.evaluate("!!document.querySelector('#story-strip "
                           ".an-webframe')")
