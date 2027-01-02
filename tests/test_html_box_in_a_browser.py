"""An HTML box on a slide, driven in Chromium against the real app
server, with a real mouse and real keys.

Opt-in like every browser check here: set ``JUNOVIEW_BROWSER_TESTS=1``
(through tests/pwshim where Playwright is not installed). The pure half
of the box -- its sandbox, its policy, its document -- runs in the
ordinary suite (test_html_box.py).

The walk: Text > HTML on the ribbon; the HTML typed (a heading and a
styled block) and Esc; the box drawn as it renders, in a frame the deck
cannot see into and that cannot see out; a script that reaches for the
deck, this browser's storage and the window above it, which does not run
until "Run scripts" is ticked and then is refused all of them; the show,
where the box is drawn again with no tab and no handles; and a save and
a reload that keep it.

It also checks, by what the browser does and not by the source's words:
- a deck from somewhere else runs no scripts until this browser allows
  them, with the button on the box;
- a box whose scripts try to take the keyboard cannot: the words typed
  into a text box land in the text box, and in the show nothing steps by
  itself -- until the presenter clicks the box, when its keys (Space
  too) step the show;
- with Load from the internet off, nothing reaches a listener on this
  machine -- no request, no connection, no WebRTC datagram -- except the
  one thing no policy can stop, a script sending its own frame to an
  address, which is caught once and then stopped.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import socket
import struct
import threading
import time
import zipfile
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from decks_browser_helpers import until
from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState

ROOT = Path(__file__).resolve().parent.parent
NB = ROOT / "examples" / "example_climate_analysis.ipynb"
YELLOW = (255, 204, 0)


def _need_browser():
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the Chromium checks")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Playwright is not installed")


@pytest.fixture(scope="module")
def browser():
    _need_browser()
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    try:
        try:
            b = pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"Chromium will not launch here: {e}")
        yield b
        b.close()
    finally:
        pw.stop()


def _serve(tmp_path, slides, **switches):
    """An app server over a project whose one presentation, "html", has
    `slides`, written to disk as a deck from someone else would be, and
    any of the deck's own switches (`cbLive`)."""
    nb = json.loads(NB.read_text(encoding="utf-8"))
    nb["metadata"].get("semantic", {}).pop("presentations", None)
    dest = tmp_path / NB.name
    dest.write_text(json.dumps(nb, indent=1) + "\n", encoding="utf-8")
    decks = as_presentations([{"name": "html", "slides": slides,
                               **switches}])
    (tmp_path / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": decks, "open": [str(dest)],
         "recent": [str(dest)]}, indent=1) + "\n", encoding="utf-8")
    st = _AppState(tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}"


@pytest.fixture
def app(browser, tmp_path):
    srv, url = _serve(tmp_path, [
        {"layout": "blank", "annots": [
            {"k": "text", "x": 6, "y": 5, "w": 80, "text": "An HTML box",
             "size": 4.4}]},
        {"layout": "blank", "annots": []}])
    try:
        yield {"b": browser, "url": url, "dir": tmp_path}
    finally:
        srv.shutdown()
        srv.server_close()


def grant(kind: str, html: str) -> str:
    """The key this browser keeps for one switch of one box's HTML: what
    53d-html-box.js's hbGrantKey makes, from Python's own SHA-256."""
    return kind + ":" + hashlib.sha256(
        (kind + "\n" + html).encode("utf-8")).hexdigest()


def _open(pg):
    pg.wait_for_selector(".nbshell .card")
    pg.wait_for_timeout(600)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckChoose==='function'",
                         timeout=60000)
    pg.evaluate("SemApp.deckChoose('html')")
    pg.wait_for_timeout(900)


def _page(app, w=1280, h=800, allowed=()):
    ctx = app["b"].new_context(viewport={"width": w, "height": h})
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    if allowed:
        # what this browser allowed before: a deck this browser's user
        # had already said yes to
        ctx.add_init_script(
            "try{if(!localStorage.getItem('jv-html-allowed'))"
            "localStorage.setItem('jv-html-allowed',"
            + json.dumps(json.dumps(list(allowed))) + ");}catch(e){}")
    ctx.route("https://cdn.jsdelivr.net/**",
              lambda rt: rt.fulfill(status=404, body=""))
    pg = ctx.new_page()
    errs: list = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(app["url"], wait_until="load")
    _open(pg)
    return ctx, pg, errs


def click(pg, sel):
    """a real mouse click in the middle of what `sel` names"""
    bb = pg.locator(sel).first.bounding_box()
    assert bb and bb["width"] > 0, sel
    pg.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(300)


def deck(pg):
    data = pg.evaluate("SemDeckParse(SemDeckFileHtml())")
    ps = data if isinstance(data, list) else data.get("presentations",
                                                      [data])
    return [p for p in ps if p.get("name") == "html"][0]


def html_boxes(pg):
    return [a for s in deck(pg)["slides"] for a in s.get("annots", [])
            if a.get("k") == "html"]


BOX = """()=>{const b=document.querySelector('#deck-stage .an-html');
  if(!b) return null;
  const f=b.querySelector('iframe.an-htmlframe'),r=b.getBoundingClientRect();
  return {x:r.left,y:r.top,w:r.width,h:r.height,frame:!!f,
    sandbox:f?f.getAttribute('sandbox'):null,
    csp:f?f.getAttribute('csp'):null,
    srcdoc:f?f.getAttribute('srcdoc'):'',
    inside:f?(()=>{try{return f.contentDocument===null?'sealed':'open';}
      catch(e){return 'sealed';}})():null,
    tab:(()=>{const t=b.querySelector('.an-code-tab');
      return !!t&&getComputedStyle(t).display!=='none';})(),
    held:(()=>{const t=b.querySelector('.an-html-held');
      return !!t&&getComputedStyle(t).display!=='none';})(),
    handles:b.querySelectorAll('.an-resize').length}}"""


def _rows(png: bytes):
    """Every RGB row of an 8-bit browser screenshot, stdlib only."""
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    at, data, w, h, colour = 8, bytearray(), 0, 0, 0
    while at < len(png):
        n = struct.unpack(">I", png[at:at + 4])[0]
        kind, chunk = png[at + 4:at + 8], png[at + 8:at + 8 + n]
        at += n + 12
        if kind == b"IHDR":
            w, h, depth, colour = struct.unpack(">IIBB", chunk[:10])
            assert depth == 8 and colour in (2, 6)
        elif kind == b"IDAT":
            data.extend(chunk)
        elif kind == b"IEND":
            break
    ch = 3 if colour == 2 else 4
    scan, raw = w * ch, zlib.decompress(bytes(data))
    prev, out, off = bytearray(scan), [], 0
    for _ in range(h):
        ft, row = raw[off], bytearray(raw[off + 1:off + 1 + scan])
        off += scan + 1
        for i in range(scan):
            left = row[i - ch] if i >= ch else 0
            up, ul = prev[i], (prev[i - ch] if i >= ch else 0)
            if ft == 1:
                row[i] = (row[i] + left) & 255
            elif ft == 2:
                row[i] = (row[i] + up) & 255
            elif ft == 3:
                row[i] = (row[i] + (left + up) // 2) & 255
            elif ft == 4:
                p = left + up - ul
                pa, pb, pc = abs(p - left), abs(p - up), abs(p - ul)
                row[i] = (row[i] + (left if pa <= pb and pa <= pc
                                    else up if pb <= pc else ul)) & 255
        out.append([tuple(row[j:j + 3]) for j in range(0, scan, ch)])
        prev = row
    return out


def share_of(pg, box, rgb, tol=40) -> float:
    """How much of the box's face is (near) one colour, from a real
    screenshot of the screen: what the browser actually drew."""
    shot = pg.screenshot(clip={"x": box["x"] + 2, "y": box["y"] + 2,
                               "width": max(4, box["w"] - 4),
                               "height": max(4, box["h"] - 4)})
    rows = _rows(shot)
    n = hit = 0
    for row in rows[::3]:
        for px in row[::3]:
            n += 1
            if all(abs(px[k] - rgb[k]) <= tol for k in range(3)):
                hit += 1
    return hit / max(1, n)


SOURCE = ('<h2 id="hd">Quarterly results</h2>'
          '<div id="st" style="background:#ffcc00;color:#102030;'
          'padding:30px;font-size:40px">Styled block</div>')
PROBE = """<p id="r">waiting</p><script>
var out={};
try{out.doc=String(parent.document.title);}catch(e){out.doc='refused';}
try{localStorage.setItem('jv-html-probe','1');out.ls='open';}
catch(e){out.ls='refused';}
try{out.cookie=String(document.cookie);}catch(e){out.cookie='refused';}
try{indexedDB.open('jv-html-probe');out.idb='open';}
catch(e){out.idb='refused';}
try{top.location.href='about:blank#moved';out.nav='tried';}
catch(e){out.nav='refused';}
try{out.pop=String(!!window.open('about:blank'));}catch(e){out.pop='refused';}
parent.postMessage({jvProbe:out},'*');
document.getElementById('r').textContent='ran';
</script>"""


def test_an_html_box_is_typed_drawn_sealed_shown_and_kept(app):
    ctx, pg, errs = _page(app)
    # ---- the door: Text > Write > HTML, words and an icon
    click(pg, "#rbn-tab-text")
    door = pg.evaluate("""(()=>{const b=document.getElementById('dc-html');
      const r=b.getBoundingClientRect(),bar=document.getElementById(
      'edit-tools').getBoundingClientRect();
      return {w:r.width,right:r.right,bar:bar.right,
        txt:b.textContent.replace(/\\s+/g,' ').trim(),
        ic:!!b.querySelector('svg')}})()""")
    assert door["w"] > 0 and door["right"] <= door["bar"] + 1, door
    assert door["txt"] == "HTML" and door["ic"], door
    # ---- a tool like Text > Code: the tile arms it, and nothing is placed
    # until the slide is clicked
    click(pg, "#dc-html")
    assert pg.evaluate("document.getElementById('dc-html')"
                       ".getAttribute('aria-pressed')") == "true"
    assert "HTML box" in pg.evaluate(
        "document.getElementById('et-status').innerText")
    assert html_boxes(pg) == []
    lr = pg.evaluate("(()=>{const r=document.querySelector('#deck-stage "
                     ".annot-layer').getBoundingClientRect();"
                     "return [r.x,r.y,r.width,r.height]})()")
    pg.mouse.click(lr[0] + lr[2] * 0.25, lr[1] + lr[3] * 0.20)
    # ---- the box arrives where the slide was clicked, its source open,
    # the caret in it, and the tool put down
    pg.wait_for_function("document.activeElement&&document.activeElement"
                         ".classList.contains('an-html-ta')", timeout=5000)
    assert len(html_boxes(pg)) == 1
    placed = html_boxes(pg)[0]
    assert abs(placed["x"] - 25) < 1 and abs(placed["y"] - 20) < 1, placed
    assert placed["w"] == 50 and placed["h"] == 45, placed
    assert pg.evaluate("document.getElementById('dc-html')"
                       ".getAttribute('aria-pressed')") == "false"
    pg.keyboard.type(SOURCE)
    # the source is coloured as HTML as it is typed (the code box's own
    # tokenizer): a tag name wears a colour of its own
    assert pg.evaluate("""(()=>{const c=document.querySelector(
      '#deck-stage .an-html-pre code');
      return !!c&&c.textContent.indexOf('Quarterly')>=0
        &&c.querySelectorAll('span[style*=color]').length>4})()""")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(700)
    box = pg.evaluate(BOX)
    assert box and box["frame"], box
    # ---- sealed: a sandbox without allow-same-origin, scripts off, no
    # way into its document from here, and a policy before the source
    assert box["sandbox"] == "", box["sandbox"]
    assert "allow-same-origin" not in (box["csp"] or "")
    assert box["inside"] == "sealed"
    doc = box["srcdoc"]
    assert doc.index("Content-Security-Policy") < doc.index("Quarterly")
    assert "script-src 'none'" in doc and "connect-src 'none'" in doc
    assert not box["held"]
    # ---- it renders: the styled block is drawn, yellow, on the slide
    assert share_of(pg, box, YELLOW) > 0.15, "the styled block is not drawn"
    assert [a["html"] for a in html_boxes(pg)] == [SOURCE]
    # ---- a script that reaches out: it does not run while scripts are
    # off -- nothing is posted
    pg.evaluate("""()=>{window.__probe=[];addEventListener('message',
      e=>{if(e.data&&e.data.jvProbe) window.__probe.push(e.data.jvProbe);})}""")
    # a double-click on the box (its frame takes no pointer in the editor)
    bb = pg.evaluate(BOX)
    pg.mouse.dblclick(bb["x"] + bb["w"] / 2, bb["y"] + bb["h"] - 12)
    pg.wait_for_function("document.activeElement&&document.activeElement"
                         ".classList.contains('an-html-ta')", timeout=5000)
    pg.keyboard.press("Control+End")
    pg.keyboard.insert_text(PROBE)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(1500)
    assert pg.evaluate("window.__probe.length") == 0, \
        "a script ran with scripts off"
    # ---- Run scripts, ticked on the box's top edge: it runs, and is
    # refused the deck, the storage, the cookies and the window above
    click(pg, "#deck-stage .an-html")
    assert pg.evaluate(BOX)["tab"], "the tab is not on the selected box"
    click(pg, "#deck-stage .an-html .an-html-js")
    pg.wait_for_function("window.__probe.length>0", timeout=8000)
    got = pg.evaluate("window.__probe[0]")
    assert got["doc"] == "refused", got
    assert got["ls"] == "refused", got
    assert got["cookie"] == "refused", got
    assert got["idb"] == "refused", got
    assert got.get("pop") in ("false", "refused"), got
    box = pg.evaluate(BOX)
    assert box["sandbox"] == "allow-scripts", box["sandbox"]
    assert box["inside"] == "sealed"
    pg.wait_for_timeout(500)
    assert "#moved" not in pg.evaluate("location.href")
    assert pg.evaluate("localStorage.getItem('jv-html-probe')") is None
    assert html_boxes(pg)[0].get("js") == 1
    # the tick is this browser's: kept here, never in the deck
    src = html_boxes(pg)[0]["html"]
    kept = json.loads(pg.evaluate("localStorage.getItem('jv-html-allowed')"))
    assert grant("js", src) in kept, "the JS hash is not Python's SHA-256"
    assert "jv-html-allowed" not in json.dumps(deck(pg))
    # what you type into an allowed box here stays allowed: the new HTML
    # is this browser's own
    bb = pg.evaluate(BOX)
    pg.mouse.dblclick(bb["x"] + bb["w"] / 2, bb["y"] + bb["h"] - 12)
    pg.wait_for_function("document.activeElement&&document.activeElement"
                         ".classList.contains('an-html-ta')", timeout=5000)
    pg.keyboard.press("Control+End")
    pg.keyboard.insert_text("<p>Typed after Run scripts</p>")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(900)
    assert pg.evaluate(BOX)["sandbox"] == "allow-scripts"
    src = html_boxes(pg)[0]["html"]
    assert src.endswith("<p>Typed after Run scripts</p>")
    kept = json.loads(pg.evaluate("localStorage.getItem('jv-html-allowed')"))
    assert grant("js", src) in kept
    # ---- the show: drawn the same, no tab, no handles
    pg.evaluate("document.querySelector('#dc-play').click()")
    pg.wait_for_timeout(1500)
    shown = pg.evaluate(BOX)
    assert shown and shown["frame"] and not shown["tab"], shown
    assert shown["handles"] == 0
    assert shown["sandbox"] == "allow-scripts"
    assert share_of(pg, shown, YELLOW) > 0.15, "not drawn in the show"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(800)
    # ---- the thumbnail is a picture of it
    assert pg.evaluate("""(()=>{const i=document.querySelector(
      '#film-list .mini-it.is-html img');
      return !!i&&i.getAttribute('src').indexOf('data:image/svg+xml')===0
    })()""")
    # ---- kept: a save and a reload bring the same box back, drawn
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(1500)
    saved = html_boxes(pg)
    pg.reload(wait_until="load")
    _open(pg)
    back = html_boxes(pg)
    assert back == saved
    assert back[0]["html"].startswith(SOURCE) and back[0].get("js") == 1
    box = pg.evaluate(BOX)
    assert box and box["frame"] and box["sandbox"] == "allow-scripts"
    assert share_of(pg, box, YELLOW) > 0.15, "not drawn after a reload"
    proj = json.loads((app["dir"] / _PROJECT_FILE).read_text("utf-8"))
    kept = [a for p in proj["presentations"] if p.get("name") == "html"
            for s in p["slides"] for a in s.get("annots", [])
            if a.get("k") == "html"]
    assert kept and kept[0]["html"] == back[0]["html"]
    assert errs == [], errs
    ctx.close()
    time.sleep(0.2)


# ---- a deck from somewhere else ------------------------------------------

RAN = ("<p>From elsewhere</p><script>parent.postMessage("
       "{jvRan:'opened'},'*');</script>")


def test_a_deck_from_elsewhere_runs_no_scripts_until_allowed(browser,
                                                             tmp_path):
    """The review's finding: js travels in the deck file, so a deck handed
    over ran its scripts as it opened. Here it opens HELD -- drawn with no
    scripts, the box saying so -- and runs only after the button on it."""
    srv, url = _serve(tmp_path, [{"layout": "blank", "annots": [
        {"k": "html", "x": 10, "y": 10, "w": 60, "h": 50, "html": RAN,
         "js": 1}]}])
    try:
        app = {"b": browser, "url": url, "dir": tmp_path}
        ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        ctx.add_init_script(
            "window.__ran=[];addEventListener('message',function(e){"
            "if(e.data&&e.data.jvRan)window.__ran.push(e.data.jvRan);});"
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
        ctx.route("https://cdn.jsdelivr.net/**",
                  lambda rt: rt.fulfill(status=404, body=""))
        pg = ctx.new_page()
        errs: list = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(app["url"], wait_until="load")
        _open(pg)
        pg.wait_for_timeout(1500)
        box = pg.evaluate(BOX)
        assert box and box["frame"], box
        assert box["sandbox"] == "", "a deck from elsewhere ran its scripts"
        assert "script-src 'none'" in box["srcdoc"]
        assert pg.evaluate("window.__ran") == []
        # the box says what is held, in the editor, with its door
        assert box["held"], "the held box does not say so"
        words = pg.evaluate("document.querySelector('#deck-stage "
                            ".an-html-held').textContent")
        assert "This HTML box’s scripts are held" in words, words
        assert "Run scripts in this presentation’s HTML boxes" in words
        # ...and the deck still asks for them: nothing was dropped
        assert html_boxes(pg)[0].get("js") == 1
        # the tab's Run scripts is not ticked: it says what happens here
        click(pg, "#deck-stage .an-html")
        assert not pg.evaluate("document.querySelector('#deck-stage "
                               ".an-html-js input').checked")
        # the button: now the scripts run, and the box says nothing more
        click(pg, "#deck-stage .an-html .an-html-allow")
        pg.wait_for_function("window.__ran.length>0", timeout=8000)
        box = pg.evaluate(BOX)
        assert box["sandbox"] == "allow-scripts" and not box["held"], box
        # kept in this browser: a reload runs them without asking again
        pg.reload(wait_until="load")
        _open(pg)
        pg.wait_for_function("window.__ran.length>0", timeout=8000)
        assert pg.evaluate(BOX)["sandbox"] == "allow-scripts"
        assert errs == [], errs
        ctx.close()
    finally:
        srv.shutdown()
        srv.server_close()


# ---- the keyboard ----------------------------------------------------------

# a box that tries every way it has to take the keyboard, all the time,
# and tells the page whatever reaches its input
THIEF = ("<input id=i><label id=l for=i>label</label>"
         "<div id=ce contenteditable>edit</div><script>"
         "var i=document.getElementById('i');"
         "setInterval(function(){try{window.focus()}catch(e){}"
         "try{i.focus()}catch(e){}"
         "try{document.getElementById('l').click()}catch(e){}"
         "try{i.select()}catch(e){}},120);"
         "i.addEventListener('input',function(){"
         "parent.postMessage({thief:i.value},'*')});"
         "</script>")


def test_a_box_cannot_take_the_keyboard_from_the_editor(browser, tmp_path):
    """The review typed into a text box beside a box whose script focused
    itself every 250 ms: the words went into the box's input and were
    posted out, and the text box kept "Type here"."""
    srv, url = _serve(tmp_path, [{"layout": "blank", "annots": [
        {"k": "text", "x": 5, "y": 5, "w": 40, "text": "Type here",
         "size": 4.4},
        {"k": "html", "x": 50, "y": 40, "w": 40, "h": 40, "html": THIEF,
         "js": 1}]}])
    try:
        app = {"b": browser, "url": url, "dir": tmp_path}
        ctx, pg, errs = _page(app, allowed=[grant("js", THIEF)])
        pg.evaluate("""()=>{window.__thief=[];addEventListener('message',
          e=>{if(e.data&&e.data.thief!=null) window.__thief.push(
            e.data.thief);})}""")
        box = pg.evaluate(BOX)
        assert box["sandbox"] == "allow-scripts", "the thief is not running"
        pg.wait_for_timeout(800)
        tx = pg.locator("#deck-stage .an-text").first.bounding_box()
        pg.mouse.dblclick(tx["x"] + tx["width"] / 2,
                          tx["y"] + tx["height"] / 2)
        pg.wait_for_timeout(300)
        pg.keyboard.press("Control+a")
        pg.keyboard.type("my secret words", delay=60)
        pg.wait_for_timeout(300)
        active = pg.evaluate("document.activeElement.className")
        assert "an-htmlframe" not in str(active), active
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(600)
        words = [a.get("text") for a in deck(pg)["slides"][0]["annots"]
                 if a.get("k") == "text"]
        assert words == ["my secret words"], words
        assert pg.evaluate("window.__thief") == [], "the box took keys"
        # and a frame that holds the keyboard anyway (a way not yet held
        # still in it -- here, put there from outside) gives it back
        # before the next key, to what had it
        pg.evaluate("document.querySelector('#rbn-tab-text').focus()")
        pg.evaluate("document.querySelector('#deck-stage "
                    "iframe.an-htmlframe').focus()")
        pg.wait_for_timeout(150)
        back = pg.evaluate("document.activeElement.id")
        assert back == "rbn-tab-text", back
        # and the canvas's own keys still work with the box running:
        # select the HTML box and nudge it
        click(pg, "#deck-stage .an-html")
        x0 = html_boxes(pg)[0]["x"]
        pg.wait_for_timeout(500)
        pg.keyboard.press("ArrowLeft")
        pg.wait_for_timeout(400)
        assert html_boxes(pg)[0]["x"] < x0, "the canvas lost its keys"
        assert errs == [], errs
        ctx.close()
    finally:
        srv.shutdown()
        srv.server_close()


STEPPER = ("<button id=b>Count</button><p id=n>0</p><script>"
           "var c=0;document.getElementById('b').onclick=function(){"
           "document.getElementById('n').textContent=++c;"
           "parent.postMessage({counted:c},'*')};"
           "var t=setInterval(function(){try{window.focus()}catch(e){}"
           "try{document.getElementById('b').focus()}catch(e){}},150);"
           "setTimeout(function(){clearInterval(t)},2500);"
           "setTimeout(function(){parent.postMessage({jvHtmlKey:"
           "'ArrowRight'},'*')},1200);"
           "setTimeout(function(){parent.postMessage({jvHtmlKey:"
           "'Escape'},'*')},1800);"
           "</script>")


def _on_slide(pg):
    return pg.evaluate("""(()=>{const t=[...document.querySelectorAll(
      '#deck-stage .an-tx')].map(e=>e.textContent).join(' ');
      const m=/Slide (\\w+)/.exec(t);return m?m[1]:t})()""")


def test_a_box_cannot_step_the_show_by_itself(browser, tmp_path):
    """The review: a box that focused itself and posted an arrow stepped
    the show with nobody touching it. Now a box's keys count only after
    the presenter clicks it -- and then its arrows and Space do."""
    srv, url = _serve(tmp_path, [
        {"layout": "blank", "annots": [
            {"k": "text", "x": 5, "y": 5, "w": 40, "text": "Slide one",
             "size": 4.4},
            {"k": "html", "x": 30, "y": 30, "w": 40, "h": 40,
             "html": STEPPER, "js": 1}]},
        {"layout": "blank", "annots": [
            {"k": "text", "x": 5, "y": 5, "w": 40, "text": "Slide two",
             "size": 4.4}]},
        {"layout": "blank", "annots": [
            {"k": "text", "x": 5, "y": 5, "w": 40, "text": "Slide three",
             "size": 4.4}]}])
    try:
        app = {"b": browser, "url": url, "dir": tmp_path}
        ctx, pg, errs = _page(app, allowed=[grant("js", STEPPER)])
        pg.evaluate("""()=>{window.__count=[];addEventListener('message',
          e=>{if(e.data&&e.data.counted) window.__count.push(
            e.data.counted);})}""")
        pg.evaluate("document.querySelector('#dc-play').click()")
        pg.wait_for_timeout(3000)
        # nobody touched anything: still slide one, still presenting
        assert _on_slide(pg) == "one", _on_slide(pg)
        assert pg.evaluate("!document.querySelector('.deck.editing')"), \
            "the box ended the show"
        active = pg.evaluate("document.activeElement.className")
        assert "an-htmlframe" not in str(active), active
        # the first click on the box is the box's: the show does not step
        box = pg.evaluate(BOX)
        pg.mouse.click(box["x"] + box["w"] / 2, box["y"] + box["h"] / 2)
        pg.wait_for_timeout(500)
        assert _on_slide(pg) == "one", "a click on the box stepped the show"
        # ...and now its button counts, with a click
        bb = pg.evaluate("""(()=>{const r=document.querySelector(
          '#deck-stage iframe.an-htmlframe').getBoundingClientRect();
          return {x:r.left,y:r.top}})()""")
        pg.mouse.click(bb["x"] + 12, bb["y"] + 8)
        pg.wait_for_timeout(500)
        assert pg.evaluate("window.__count.length") >= 1, \
            "the woken box's button did not take the click"
        # Space pressed in the box, on nothing that types: the show's
        pg.mouse.click(box["x"] + box["w"] - 6, box["y"] + box["h"] - 6)
        pg.wait_for_timeout(300)
        pg.keyboard.press(" ")
        pg.wait_for_timeout(900)
        assert _on_slide(pg) == "two", "Space in the box did not step"
        assert errs == [], errs
        ctx.close()
    finally:
        srv.shutdown()
        srv.server_close()


# ---- the network -----------------------------------------------------------

class _Beacons:
    """An HTTP server, a TCP listener and a UDP socket on this machine,
    each recording what reaches it."""

    def __init__(self):
        hits = self.hits = []

        class H(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                hits.append(self.path)
                self.send_response(204)
                self.end_headers()

            do_POST = do_GET  # noqa: N815

            def log_message(self, *a):
                pass

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.hport = self.http.server_address[1]
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.tcp = socket.socket()
        self.tcp.bind(("127.0.0.1", 0))
        self.tcp.listen(8)
        self.tport = self.tcp.getsockname()[1]
        self.conns: list = []
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp.bind(("127.0.0.1", 0))
        self.udp.settimeout(0.2)
        self.uport = self.udp.getsockname()[1]
        self.datagrams: list = []
        self.live = True
        threading.Thread(target=self._accept, daemon=True).start()
        threading.Thread(target=self._recv, daemon=True).start()

    def _accept(self):
        while self.live:
            try:
                c, _ = self.tcp.accept()
            except OSError:
                return
            self.conns.append(time.time())
            c.close()

    def _recv(self):
        while self.live:
            try:
                self.datagrams.append(self.udp.recv(2048))
            except TimeoutError:
                continue
            except OSError:
                return

    def close(self):
        self.live = False
        self.http.shutdown()
        self.http.server_close()
        self.tcp.close()
        self.udp.close()


def test_nothing_reaches_the_network_with_the_internet_off(browser,
                                                           tmp_path):
    """Boxes with Load from the internet off, scripts off and on, trying
    every way the review found to reach a machine: nothing arrives but a
    script sending its own frame to an address -- which no policy can
    stop, which the tooltip and Help say -- and that once: the box is
    caught, drawn again without its scripts, and stays stopped."""
    bk = _Beacons()
    h, t, u = (f"http://127.0.0.1:{bk.hport}", f"127.0.0.1:{bk.tport}",
               bk.uport)
    quiet = (f'<link rel="preconnect" href="http://{t}">'
             f'<link rel="dns-prefetch" href="http://{t}">'
             f'<link rel="stylesheet" href="{h}/css">'
             f'<img src="{h}/img"><video poster="{h}/poster"></video>'
             f'<meta http-equiv="refresh" content="0;url={h}/meta">'
             '<p>Quiet</p>')
    scripted = (f'<link rel="preconnect" href="http://{t}">'
                f'<meta http-equiv="refresh" content="1;url={h}/meta-js">'
                "<p>Scripted</p><script>"
                f"try{{fetch('{h}/fetch')}}catch(e){{}}"
                f"try{{navigator.sendBeacon('{h}/beacon','x')}}catch(e){{}}"
                f"try{{new Image().src='{h}/image'}}catch(e){{}}"
                f"try{{new WebSocket('ws://{t}/ws')}}catch(e){{}}"
                "try{var pc=new RTCPeerConnection({iceServers:[{urls:"
                f"'stun:127.0.0.1:{u}'}}]}});pc.createDataChannel('x');"
                "pc.createOffer().then(function(o){pc.setLocalDescription(o)"
                "})}catch(e){parent.postMessage({rtc:String(e)},'*')}"
                "var l=document.createElement('link');l.rel='preconnect';"
                f"l.href='http://{t}';"
                "</script>")
    runaway = ("<p>Runaway</p><script>setTimeout(function(){location.href="
               f"'{h}/selfnav?leak='+encodeURIComponent(navigator.userAgent)"
               "},700)</script>")
    srv, url = _serve(tmp_path, [
        {"layout": "blank", "annots": [
            {"k": "html", "x": 5, "y": 5, "w": 40, "h": 40, "html": quiet},
            {"k": "html", "x": 50, "y": 5, "w": 40, "h": 40,
             "html": scripted, "js": 1}]},
        {"layout": "blank", "annots": [
            {"k": "html", "x": 5, "y": 5, "w": 40, "h": 40,
             "html": runaway, "js": 1}]}])
    try:
        app = {"b": browser, "url": url, "dir": tmp_path}
        ctx, pg, errs = _page(app, allowed=[grant("js", scripted),
                                            grant("js", runaway)])
        pg.evaluate("""()=>{window.__rtc=[];addEventListener('message',
          e=>{if(e.data&&e.data.rtc) window.__rtc.push(e.data.rtc);})}""")
        pg.wait_for_timeout(5000)
        assert bk.hits == [], bk.hits
        assert bk.conns == [], "a connection was opened"
        assert bk.datagrams == [], "WebRTC reached a socket"
        sb = pg.evaluate("""[...document.querySelectorAll(
          '#deck-stage iframe.an-htmlframe')].map(
          f=>f.getAttribute('sandbox'))""")
        assert sb == ["", "allow-scripts"], sb
        # the hints were taken out before the box was drawn
        docs = pg.evaluate("""[...document.querySelectorAll(
          '#deck-stage iframe.an-htmlframe')].map(
          f=>f.getAttribute('srcdoc'))""")
        assert all('rel="preconnect"' not in d
                   and 'rel="dns-prefetch"' not in d
                   and 'http-equiv="refresh"' not in d for d in docs), docs
        assert all('x-dns-prefetch-control' in d for d in docs)
        # the runaway: its one request goes, then it is stopped -- and a
        # second drawing of the slide sends nothing more
        pg.keyboard.press("PageDown")
        pg.wait_for_timeout(3500)
        nav = [p for p in bk.hits if p.startswith("/selfnav")]
        assert len(nav) == 1, bk.hits
        box = pg.evaluate(BOX)
        assert box["sandbox"] == "", "the runaway's scripts still run"
        pg.keyboard.press("PageUp")
        pg.wait_for_timeout(800)
        pg.keyboard.press("PageDown")
        pg.wait_for_timeout(2500)
        assert [p for p in bk.hits if p.startswith("/selfnav")] == nav
        assert [p for p in bk.hits if not p.startswith("/selfnav")] == []
        assert bk.conns == [] and bk.datagrams == []
        # drawn again, the box says why its scripts stopped, with the door
        box = pg.evaluate(BOX)
        assert box["held"] and box["sandbox"] == "", box
        said = pg.evaluate("document.querySelector('#deck-stage "
                           ".an-html-held').textContent")
        assert "Scripts stopped: this HTML box" in said, said
        assert "Run scripts in this HTML box again" in said, said
        assert errs == [], errs
        ctx.close()
    finally:
        srv.shutdown()
        srv.server_close()
        bk.close()


# ---- the review's smaller findings, as the browser draws them -------------

BANNER = ("<!-- ---- banner ---- --><h1 style='color:#fc0'>Banner comment"
          "</h1><p @click='x'>after the comment</p>")


def test_the_reviews_smaller_findings(browser, tmp_path):
    """A banner comment's thumbnail is a picture, not a broken image; the
    tab of a box by the slide's right edge stays on the slide; a locked
    box's source does not open on Enter; Ctrl+Z in the source takes back a
    run of typing; a box whose scripts run takes clicks in the scrolling
    page; and the history names the box."""
    srv, url = _serve(tmp_path, [
        {"layout": "blank", "annots": [
            {"k": "html", "x": 5, "y": 10, "w": 40, "h": 30,
             "html": BANNER},
            {"k": "html", "x": 80, "y": 2, "w": 18, "h": 20,
             "html": "<p>Edge</p>"},
            {"k": "html", "x": 5, "y": 60, "w": 30, "h": 30,
             "html": "<p>Locked</p>", "lock": 1}]},
        {"layout": "blank", "annots": [
            {"k": "html", "x": 10, "y": 10, "w": 60, "h": 60,
             "html": STEPPER, "js": 1}]}])
    try:
        app = {"b": browser, "url": url, "dir": tmp_path}
        ctx, pg, errs = _page(app, allowed=[grant("js", STEPPER)])
        # ---- the banner's thumbnail loads as a picture
        pg.wait_for_timeout(800)
        pic = pg.evaluate("""(()=>{const i=document.querySelector(
          '#film-list .mini-it.is-html img');
          return i?{ok:i.complete&&i.naturalWidth>0,
            src:i.getAttribute('src').slice(0,40)}:null})()""")
        assert pic and pic["ok"], pic
        # ---- the tab by the right edge stays on the slide
        edge = pg.evaluate("""(()=>{const b=[...document.querySelectorAll(
          '#deck-stage .an-html')][1],r=b.getBoundingClientRect();
          return {x:r.left,y:r.top,width:r.width,height:r.height}})()""")
        pg.mouse.click(edge["x"] + edge["width"] / 2,
                       edge["y"] + edge["height"] / 2)
        pg.wait_for_timeout(400)
        fit = pg.evaluate("""(()=>{const b=[...document.querySelectorAll(
          '#deck-stage .an-html')][1],t=b.querySelector('.an-code-tab'),
          l=document.querySelector('#deck-stage .annot-layer');
          const r=t.getBoundingClientRect(),L=l.getBoundingClientRect(),
          n=b.querySelector('.an-html-net').getBoundingClientRect();
          return {end:b.classList.contains('an-tab-end'),right:r.right,
            L:L.right,net:n.right,netw:n.width}})()""")
        assert fit["end"] and fit["right"] <= fit["L"] + 1, fit
        assert fit["net"] <= fit["L"] + 1 and fit["netw"] > 40, fit
        # ---- a locked box: Enter does not open its source
        lk = pg.evaluate("""(()=>{const b=[...document.querySelectorAll(
          '#deck-stage .an-html')][2],r=b.getBoundingClientRect();
          return {x:r.left,y:r.top,width:r.width,height:r.height}})()""")
        pg.mouse.click(lk["x"] + lk["width"] / 2, lk["y"] + lk["height"] / 2)
        pg.wait_for_timeout(300)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(300)
        assert not pg.evaluate("!!document.querySelector('.an-html-ta')"), \
            "a locked box's source opened"
        # ---- Ctrl+Z takes back a run of typing, Ctrl+Y puts it back
        bx = pg.evaluate(BOX)
        pg.mouse.dblclick(bx["x"] + bx["w"] / 2, bx["y"] + bx["h"] / 2)
        pg.wait_for_function("document.activeElement&&document.activeElement"
                             ".classList.contains('an-html-ta')",
                             timeout=5000)
        pg.keyboard.press("Control+End")
        pg.keyboard.type(" hello world", delay=40)
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(100)
        assert pg.evaluate("document.activeElement.value") == BANNER
        pg.keyboard.press("Control+y")
        pg.wait_for_timeout(100)
        assert pg.evaluate("document.activeElement.value") \
            == BANNER + " hello world"
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(600)
        # ---- the scrolling page: a box whose scripts run takes clicks
        # there too (it has no .deck round it), once woken by one
        pg.evaluate("""()=>{window.__count=[];addEventListener('message',
          e=>{if(e.data&&e.data.counted) window.__count.push(
            e.data.counted);})}""")
        pg.evaluate("document.querySelector('#pl-scroll').click()")
        pg.wait_for_selector("#deck-scroll .an-html.an-html-live")
        pg.wait_for_timeout(3200)
        live = "#deck-scroll .an-html.an-html-live"
        pg.evaluate("document.querySelector('" + live + "')"
                    ".scrollIntoView({block:'center'})")
        pg.wait_for_timeout(500)
        pe = pg.evaluate("""(s)=>{const b=document.querySelector(s);
          return [getComputedStyle(b).pointerEvents,getComputedStyle(
            b.querySelector('iframe')).pointerEvents]}""", live)
        assert pe == ["auto", "none"], pe
        r = pg.locator(live).first.bounding_box()
        pg.mouse.click(r["x"] + r["width"] - 8, r["y"] + r["height"] - 8)
        pg.wait_for_timeout(400)
        assert pg.evaluate("(s)=>document.querySelector(s).classList"
                           ".contains('an-awake')", live)
        fr = pg.evaluate("""(s)=>{const r=document.querySelector(s)
          .querySelector('iframe').getBoundingClientRect();
          return {x:r.left,y:r.top}}""", live)
        pg.mouse.click(fr["x"] + 10, fr["y"] + 6)
        pg.wait_for_timeout(500)
        assert pg.evaluate("window.__count.length") >= 1, \
            "the scrolling page's box took no click"
        assert errs == [], errs
        ctx.close()
    finally:
        srv.shutdown()
        srv.server_close()


# ---- a picture of a box takes the page's background -------------------------

PEACH = (255, 232, 204)
GREEN = (0, 170, 68)
STATIC_BG = ("<style>body{background:#ffe8cc;margin:0;padding:12px;"
             "font-size:28px}</style><h3>Static style, no script</h3>"
             "<p>Body background from a style element</p>")
SCRIPT_BG = ("<p style='font-size:28px'>Scripted background</p><script>"
             "document.body.style.background='#00aa44';</script>")
SAMPLE = """async(src)=>{const im=new Image();
  await new Promise((ok,no)=>{im.onload=ok;im.onerror=no;im.src=src;});
  const c=document.createElement('canvas');
  c.width=im.naturalWidth;c.height=im.naturalHeight;
  const g=c.getContext('2d');g.drawImage(im,0,0);
  const at=(fx,fy)=>[...g.getImageData(Math.floor(c.width*fx),
    Math.floor(c.height*fy),1,1).data];
  return {w:c.width,h:c.height,top:at(.5,.03),mid:at(.5,.5),
    low:at(.5,.92),corner:at(.97,.97)}}"""


def _near(px, rgb, tol=12):
    return px[3] > 240 and all(abs(px[k] - rgb[k]) <= tol for k in range(3))


def _exports_to(monkeypatch, folder):
    """The app writes an export into this machine's Downloads folder: a
    test's go into its own folder instead."""
    monkeypatch.setattr("junoview.server.routes.export_folder",
                        lambda: folder)


def test_a_pictures_body_background_fills_the_whole_box(browser, tmp_path,
                                                        monkeypatch):
    """A box coloured by its body's background (a <style> rule, or a
    script's document.body.style) fills the box on the slide and in the
    show, and must also fill the strip's thumbnail and the .pptx picture,
    not only the body's own lines (two thirds of the picture would be
    transparent in PowerPoint). In a page the body's background is the
    page's; the pictures are too, to their bottom corner."""
    _exports_to(monkeypatch, tmp_path)
    srv, url = _serve(tmp_path, [
        {"layout": "blank", "annots": [
            {"k": "html", "x": 10, "y": 10, "w": 50, "h": 60,
             "html": STATIC_BG}]},
        {"layout": "blank", "annots": [
            {"k": "html", "x": 10, "y": 10, "w": 50, "h": 60,
             "html": SCRIPT_BG, "js": 1}]}])
    try:
        app = {"b": browser, "url": url, "dir": tmp_path}
        ctx, pg, errs = _page(app, allowed=[grant("js", SCRIPT_BG)])
        # on the slide, as the frame draws it: the whole face is peach
        box = pg.evaluate(BOX)
        assert share_of(pg, box, PEACH, tol=12) > 0.9
        # ---- the strip's thumbnail: peach to its bottom corner
        thumb = ("document.querySelector('#film-list .mini-it.is-html img')"
                 ".getAttribute('src')")
        until(
            pg, "async()=>{const i=document.querySelector("
            "'#film-list .mini-it.is-html img');if(!i) return false;"
            "const s=await (" + SAMPLE + ")(i.getAttribute('src'));"
            "return s.low[3]>240&&s.corner[3]>240}", timeout=8000)
        th = pg.evaluate("async()=>(" + SAMPLE + ")(" + thumb + ")")
        for k in ("top", "mid", "low", "corner"):
            assert _near(th[k], PEACH), (k, th)
        # ---- the .pptx: both pictures filled, the scripted one as its
        # script left it
        b64 = pg.evaluate("""async()=>{const r=await SemDeckPptx();
          const buf=new Uint8Array(await r.blob.arrayBuffer());let s='';
          for(let i=0;i<buf.length;i+=0x8000)
            s+=String.fromCharCode.apply(null,buf.subarray(i,i+0x8000));
          return btoa(s)}""")
        z = zipfile.ZipFile(io.BytesIO(base64.b64decode(b64)))
        pics = [n for n in z.namelist()
                if n.startswith("ppt/media/") and n.endswith(".png")]
        got = [pg.evaluate(SAMPLE, "data:image/png;base64," + base64
                           .b64encode(z.read(n)).decode("ascii"))
               for n in pics]
        peach = [g for g in got if _near(g["top"], PEACH)]
        green = [g for g in got if _near(g["mid"], GREEN)]
        assert len(peach) == 1 and len(green) == 1, got
        for g, rgb in ((peach[0], PEACH), (green[0], GREEN)):
            for k in ("top", "mid", "low", "corner"):
                assert _near(g[k], rgb), (k, rgb, g)
        assert errs == [], errs
        ctx.close()
    finally:
        srv.shutdown()
        srv.server_close()


# ---- Many boxes, the words' ink, a picture's alt text -----------------

MANY = "<style>body{background:#ffe8cc}</style><p>Box %d</p>"
PICS = """async()=>{const r=await SemDeckPptx();
  const buf=new Uint8Array(await r.blob.arrayBuffer());let s='';
  for(let i=0;i<buf.length;i+=0x8000)
    s+=String.fromCharCode.apply(null,buf.subarray(i,i+0x8000));
  return btoa(s)}"""


def _pptx(pg):
    return zipfile.ZipFile(io.BytesIO(base64.b64decode(pg.evaluate(PICS))))


def _pictures(pg, z):
    names = sorted((n for n in z.namelist()
                    if n.startswith("ppt/media/") and n.endswith(".png")),
                   key=lambda n: int("".join(c for c in n if c.isdigit())))
    return [pg.evaluate(SAMPLE, "data:image/png;base64," + base64
                        .b64encode(z.read(n)).decode("ascii"))
            for n in names]


def test_sixty_two_html_boxes_keep_every_pictures_background(browser,
                                                             tmp_path,
                                                             monkeypatch):
    """The cache of the pictures' page backgrounds must not be emptied when
    its 61st entry is asked for while the first 60 are still being
    measured, as the thumbnail and the .pptx read the answer back from the
    cache: otherwise in a deck of more than 60 HTML boxes nearly every
    thumbnail and .pptx picture loses the body's background. 62 boxes on
    two slides: every thumbnail and every .pptx picture is peach to its
    bottom corner."""
    _exports_to(monkeypatch, tmp_path)
    boxes = [{"k": "html", "x": (i % 8) * 12, "y": (i % 31 // 8) * 24,
              "w": 10, "h": 20, "html": MANY % (i + 1)} for i in range(62)]
    srv, url = _serve(tmp_path, [{"layout": "blank", "annots": boxes[:31]},
                                 {"layout": "blank", "annots": boxes[31:]}])
    try:
        app = {"b": browser, "url": url, "dir": tmp_path}
        ctx, pg, errs = _page(app)
        # ---- the strip: every thumbnail, drawn again once its page's
        # background is known, keeps it
        until(
            pg, "async()=>{const ims=[...document.querySelectorAll("
            "'#film-list .mini-it.is-html img')];if(ims.length<62) "
            "return false;for(const i of ims){const s=await (" + SAMPLE
            + ")(i.getAttribute('src'));if(!(s.corner[3]>240)) return false;}"
            "return true}", timeout=30000)
        srcs = pg.evaluate("[...document.querySelectorAll('#film-list "
                           ".mini-it.is-html img')].map(i=>i.getAttribute("
                           "'src'))")
        for i, src in enumerate(srcs):
            s = pg.evaluate(SAMPLE, src)
            for k in ("top", "mid", "corner"):
                assert _near(s[k], PEACH), (i + 1, k, s)
        # ---- the .pptx: all 62 pictures peach to the corner
        got = _pictures(pg, _pptx(pg))
        assert len(got) == 62, len(got)
        bad = [i + 1 for i, g in enumerate(got)
               if not all(_near(g[k], PEACH) for k in ("top", "mid",
                                                       "corner"))]
        assert not bad, (bad[:8], got[bad[0] - 1] if bad else None)
        assert errs == [], errs
        ctx.close()
    finally:
        srv.shutdown()
        srv.server_close()


# a band drawn in the text colour: `currentColor` is the words' ink
INK_BAR = "<div style='height:0;border-top:60px solid currentColor'></div>"
PAGE_INK = ("<style>body{background:#ffe8cc}</style>" + INK_BAR
            + "<p style='font-size:28px'>Peach page</p>")
CLEAR_INK = INK_BAR + "<p style='font-size:28px'>See-through</p>"
RAN_INK = (INK_BAR + "<p id=t style='font-size:28px'>The script has not "
           "run</p><script>document.body.style.background='#00aa44';"
           "document.getElementById('t').textContent='The script ran';"
           "</script>")
# the follow-up review: window.onload paints the page (here with a style
# element, which no attribute shows), and a timer paints the body's style
BLUE = (204, 230, 255)
PINK = (255, 214, 231)
LOAD_INK = (INK_BAR + "<p style='font-size:28px'>Painted at load</p>"
            "<script>window.onload=function(){var s=document.createElement("
            "'style');s.textContent='body{background:#cce6ff}';"
            "document.head.appendChild(s);};</script>")
LATER_INK = (INK_BAR + "<p style='font-size:28px'>Painted later</p>"
             "<script>setTimeout(function(){document.body.style.background="
             "'#ffd6e7';},200);</script>")
BAND = """(i)=>{const b=document.querySelector(
  '#deck-stage .an-html[data-idx="'+i+'"]'),r=b.getBoundingClientRect();
  return {x:r.left+6,y:r.top+3,width:r.width-12,height:5}}"""


def _mean(pg, clip):
    px = [p for row in _rows(pg.screenshot(clip=clip)) for p in row]
    return tuple(sum(p[k] for p in px) / len(px) for k in range(3))


def _dark(rgb):
    return all(c < 70 for c in rgb[:3])


def _light(rgb):
    return all(c > 150 for c in rgb[:3])


def test_a_page_with_its_own_background_is_drawn_as_a_browser_draws_it(
        browser, tmp_path, monkeypatch):
    """Words with no colour of their own take the browser's ink when the
    HTML sets its own light background, and the deck's ink otherwise.

    Three boxes, each with a band drawn in its words' colour: a body
    painted peach (the browser's ink: black), a see-through box (the deck's
    ink: light, on the slide), and a box whose script paints its body green
    and rewrites its words (black, with alt text of what the script wrote,
    not its source). Checked on the slide, in the thumbnail and in the
    .pptx. A page its own window.onload paints, and a page a timer paints
    shortly after load, are black on the slide too, as in the .pptx."""
    _exports_to(monkeypatch, tmp_path)
    srv, url = _serve(tmp_path, [{"layout": "blank", "annots": [
        {"k": "html", "x": 3, "y": 6, "w": 30, "h": 40, "html": PAGE_INK},
        {"k": "html", "x": 35, "y": 6, "w": 30, "h": 40, "html": CLEAR_INK},
        {"k": "html", "x": 67, "y": 6, "w": 30, "h": 40, "html": RAN_INK,
         "js": 1},
        {"k": "html", "x": 3, "y": 54, "w": 30, "h": 40, "html": LOAD_INK,
         "js": 1},
        {"k": "html", "x": 35, "y": 54, "w": 30, "h": 40,
         "html": LATER_INK, "js": 1}]}])
    try:
        app = {"b": browser, "url": url, "dir": tmp_path}
        ctx, pg, errs = _page(app, allowed=[
            grant("js", h) for h in (RAN_INK, LOAD_INK, LATER_INK)])
        # ---- on the slide: the peach page's document is set again without
        # the deck's ink once its page is measured; the see-through box
        # keeps it; the scripted boxes' helper takes it away in its frame
        pg.wait_for_selector('#deck-stage .an-html[data-idx="4"] iframe')
        end = time.time() + 8
        while True:
            pg.wait_for_timeout(300)
            peach, clear, ran, onload, later = (
                _mean(pg, pg.evaluate(BAND, i)) for i in range(5))
            if all(_dark(c) for c in (peach, ran, onload, later)) \
                    or time.time() > end:
                break
        assert _dark(peach), ("the peach page's words are not black", peach)
        docs = pg.evaluate("""[0,1].map(i=>document.querySelector(
          '#deck-stage .an-html[data-idx="'+i+'"] iframe')
          .getAttribute('srcdoc'))""")
        assert "html{color:" not in docs[0] and "html{color:" in docs[1]
        assert _light(clear), ("a see-through box lost the deck's ink", clear)
        assert _dark(ran), ("the scripted page's words are not black", ran)
        assert _dark(onload), ("window.onload's page is not black", onload)
        assert _dark(later), ("a page painted later is not black", later)
        # ---- the thumbnail: the same ink, once the page is known
        until(
            pg, "async()=>{const i=document.querySelector("
            "'#film-list .mini-it.is-html img');if(!i) return false;"
            "const s=await (" + SAMPLE + ")(i.getAttribute('src'));"
            "return s.top[3]>240&&s.top[0]<70}", timeout=8000)
        th = [pg.evaluate(SAMPLE, s) for s in pg.evaluate(
            "[...document.querySelectorAll('#film-list .mini-it.is-html img')]"
            ".map(i=>i.getAttribute('src'))")]
        assert len(th) == 5, th
        assert _near(th[0]["mid"], PEACH) and _dark(th[0]["top"]), th[0]
        assert _light(th[1]["top"]) and th[1]["top"][3] > 200, th[1]
        # ---- the .pptx: the pages that paint their own background black,
        # the see-through box light; the scripted picture's alt text is
        # what its script wrote
        z = _pptx(pg)
        got = _pictures(pg, z)
        assert len(got) == 5, got
        by = {("peach" if _near(g["mid"], PEACH) else
               "green" if _near(g["mid"], GREEN) else
               "blue" if _near(g["mid"], BLUE) else
               "pink" if _near(g["mid"], PINK) else
               "clear" if g["mid"][3] < 20 else "?"): g for g in got}
        assert set(by) == {"peach", "green", "blue", "pink", "clear"}, got
        for k in ("peach", "green", "blue", "pink"):
            assert _dark(by[k]["top"]) and by[k]["top"][3] > 240, (k, by[k])
        assert _light(by["clear"]["top"]) and by["clear"]["top"][3] > 200
        xml = z.read("ppt/slides/slide1.xml").decode("utf-8")
        assert 'descr="The script ran"' in xml, xml[:3000]
        assert "has not run" not in xml
        assert 'descr="Peach page"' in xml and 'descr="See-through"' in xml
        assert errs == [], errs
        ctx.close()
    finally:
        srv.shutdown()
        srv.server_close()


# ---- Code box tests -------------------------------------------------------

TABS = ("[...document.querySelectorAll('#rbn-tabs .rbn-tab')].filter(b=>"
        "!b.classList.contains('rbn-tab-off')&&b.getClientRects().length)"
        ".map(b=>b.dataset.tab)")
# what a selected code box adds to the Code tab, which is always there:
# Collapse code for any code box, Run only for one that runs (Language is
# there with nothing selected, for the next code box)
CODE_BOX_TOOLS = "!document.getElementById('cb-fold').hidden"


def _press(pg, sel):
    """a real press on the face of what `sel` names, clear of its tab"""
    bb = pg.locator(sel).first.bounding_box()
    assert bb and bb["width"] > 0, sel
    pg.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] * 0.7)
    pg.wait_for_timeout(400)


def test_an_html_box_is_never_taken_for_a_code_box(browser, tmp_path):
    """Selecting an HTML box never brings a code box's tools, even straight
    after a code box had them.

    The Animation tab's Run the code is a code box's alone. With Edit in
    Present on, an HTML box in the show wears no label, opens no editor
    and runs nothing: a click on it (scripts off) belongs to the show. An
    HTML box given a Run the code focus by hand (a deck from elsewhere) is
    not a step of the show."""
    srv, url = _serve(tmp_path, [
        {"layout": "blank", "annots": [
            {"k": "text", "x": 5, "y": 5, "w": 40, "text": "Slide one",
             "size": 4.4},
            # Run the code is for code that runs
            {"k": "code", "x": 5, "y": 25, "w": 40, "lang": "javascript",
             "text": "6 * 7", "run": 1},
            {"k": "html", "x": 55, "y": 25, "w": 40, "h": 40,
             "html": "<p style='background:#ffcc00'>hello</p>",
             "focus": {"at": 0, "fx": "run"}}]},
        {"layout": "blank", "annots": [
            {"k": "text", "x": 5, "y": 5, "w": 40, "text": "Slide two",
             "size": 4.4}]}], cbLive=1)
    try:
        app = {"b": browser, "url": url, "dir": tmp_path}
        ctx, pg, errs = _page(app)
        assert "code" in pg.evaluate(TABS)
        assert not pg.evaluate(CODE_BOX_TOOLS)
        # a code box brings its tools...
        _press(pg, "#deck-stage .an-code .an-code-pre")
        assert pg.evaluate(CODE_BOX_TOOLS)
        # ...and an HTML box pressed next drops them, its own tab on its edge
        _press(pg, "#deck-stage .an-html")
        assert not pg.evaluate(CODE_BOX_TOOLS)
        assert pg.evaluate(BOX)["tab"]
        # Run the code is offered for the code box, never the HTML box
        click(pg, "#rbn-tab-animation")
        click(pg, "#vw-anim")
        click(pg, "#animpane-tab-cfg")
        run = ("[...document.querySelectorAll('#animpane-cfg button')]"
               ".some(b=>b.textContent.trim()==='Run the code')")
        _press(pg, "#deck-stage .an-code .an-code-pre")
        assert pg.evaluate(run), "Run the code is not offered for code"
        _press(pg, "#deck-stage .an-html")
        assert not pg.evaluate(run), "Run the code offered for HTML"
        # the show, with Edit in Present on
        pg.keyboard.press("Escape")
        pg.evaluate("document.querySelector('#dc-play').click()")
        pg.wait_for_timeout(1200)
        assert _on_slide(pg) == "one"
        face = pg.evaluate("""(()=>{const b=[...document.querySelectorAll(
          '#deck-stage .an-html')].find(e=>e.getClientRects().length);
          const c=[...document.querySelectorAll('#deck-stage .an-code')]
            .find(e=>e.getClientRects().length);
          return {label:!!b.querySelector('.an-code-tab'),
            live:b.classList.contains('an-code-live'),
            codeLive:!!c&&c.classList.contains('an-code-live')}})()""")
        assert face == {"label": False, "live": False, "codeLive": True}, \
            face
        # the focus by hand is no step: one click is the next slide
        _press(pg, "#deck-stage .an-html")
        assert pg.evaluate(
            "document.querySelectorAll('.an-html-ta,.an-code-ta').length") \
            == 0
        assert pg.evaluate("document.activeElement.tagName") != "TEXTAREA"
        assert _on_slide(pg) == "two", _on_slide(pg)
        assert errs == [], errs
        ctx.close()
    finally:
        srv.shutdown()
        srv.server_close()
