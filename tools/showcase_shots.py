"""Take the showcase's screenshots from the running app.

The showcase deck (tools/showcase_deck.py) shows most features working
on the slide itself. The ones that are windows of the editor rather than
things on a slide -- History, Object history, the overview map, the
animation story, the Create slides and Make as presentation dialogs, a
collection's canvas, a poster's Versions pane, the show's magnifier,
the presenter view --
are screenshots, and this takes them: it renders the example notebook
with the showcase in it, serves it, drives it in headless Edge over the
DevTools protocol, and writes one WebP per shot into tools/showcase/.

    python tools/showcase_shots.py              # every shot
    python tools/showcase_shots.py history ...  # just these
    python tools/showcase_deck.py               # then put them in the deck

Needs Microsoft Edge and websocket-client. Run it twice after changing
the deck: the overview map and the story are pictures of the showcase.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tools"))

import showcase_deck  # noqa: E402

from junoview.notebook.parser import parse_notebook  # noqa: E402
from junoview.render.page import render_page  # noqa: E402

OUT = showcase_deck.SHOTS
W, H, SCALE = 1366, 768, 2      # the window, and the pixels per CSS px
MAX_W = 1400                    # what the deck keeps of a shot
NAME = showcase_deck.NAME
POSTER = "Showcase poster"


def edge() -> str:
    for exe in (shutil.which("msedge"),
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"):
        if exe and Path(exe).is_file():
            return exe
    raise SystemExit("needs Microsoft Edge")


# ------------------------------------------------------------ the browser
class Tab:
    """One DevTools target: send a command, evaluate an expression."""

    def __init__(self, ws_url: str) -> None:
        import websocket  # websocket-client; only this tool needs it

        self.ws = websocket.create_connection(ws_url, max_size=None,
                                              suppress_origin=True)
        self.n = 0

    def send(self, method: str, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method,
                                 "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.n:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})

    def js(self, expr: str):
        r = self.send("Runtime.evaluate", expression=expr, awaitPromise=True,
                      returnByValue=True)
        if r.get("exceptionDetails"):
            raise RuntimeError(json.dumps(r["exceptionDetails"])[:600])
        return r.get("result", {}).get("value")

    def wait(self, cond: str, timeout: float = 30) -> None:
        t0 = time.time()
        while time.time() - t0 < timeout:
            try:
                if self.js(f"!!({cond})"):
                    return
            except RuntimeError:
                pass
            time.sleep(0.2)
        raise TimeoutError(cond)

    def key(self, key: str, code: int, mods: int = 0, text: str = "") -> None:
        for t in ("keyDown", "keyUp"):
            p = {"type": t, "key": key, "code": key,
                 "windowsVirtualKeyCode": code, "modifiers": mods}
            if text and t == "keyDown":
                p["text"] = text
            self.send("Input.dispatchKeyEvent", **p)
        time.sleep(0.3)

    def click(self, sel: str) -> None:
        self.js(f"document.querySelector({json.dumps(sel)}).click(); 1")
        time.sleep(0.4)

    def click_text(self, sel: str, rx: str) -> str:
        """Click the first visible `sel` whose words match the JS regex."""
        got = self.js(
            f"(function(){{var e=Array.from(document.querySelectorAll("
            f"{json.dumps(sel)})).find(function(e){{var r=e.getBoundingClientRect();"
            f"return r.width>0&&r.height>0&&{rx}.test(e.innerText.trim())}});"
            f"if(e){{e.click();return e.innerText.trim()}}return null}})()")
        if got is None:
            raise LookupError(f"{sel} {rx}")
        time.sleep(0.5)
        return got

    def rect(self, expr: str) -> list[float]:
        r = self.js(f"(function(){{var e=({expr});if(!e)return null;"
                    "var r=e.getBoundingClientRect();"
                    "return [r.left,r.top,r.right,r.bottom]})()")
        if not r:
            raise LookupError(expr)
        return r

    def shot(self, name: str, box: list[float] | None = None,
             pad: float = 0) -> None:
        """Save (part of) the window as tools/showcase/<name>.webp."""
        from PIL import Image

        # a toast saying what just happened would sit over the shot
        self.js("document.querySelectorAll('.doc-toast,#deck-toast')"
                ".forEach(function(e){e.style.visibility='hidden'}); 1")
        time.sleep(0.6)
        data = self.send("Page.captureScreenshot", format="png")["data"]
        self.js("document.querySelectorAll('.doc-toast,#deck-toast')"
                ".forEach(function(e){e.style.visibility=''}); 1")
        im = Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")
        if box:
            x0, y0, x1, y1 = box
            im = im.crop((max(0, int((x0 - pad) * SCALE)),
                          max(0, int((y0 - pad) * SCALE)),
                          min(im.width, int((x1 + pad) * SCALE)),
                          min(im.height, int((y1 + pad) * SCALE))))
        if im.width > MAX_W:
            im = im.resize((MAX_W, round(im.height * MAX_W / im.width)),
                           Image.Resampling.LANCZOS)
        OUT.mkdir(parents=True, exist_ok=True)
        # WebP: half a JPEG's bytes at the same sharpness of small words,
        # and every one of these rides inside the example notebook
        im.save(OUT / f"{name}.webp", "WEBP", quality=82, method=6)
        print(f"  {name}.webp {im.width}x{im.height}")


class Edge:
    def __init__(self) -> None:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.profile = tempfile.mkdtemp(prefix="jv-shots-")
        self.proc = subprocess.Popen(
            [edge(), "--headless=new", f"--remote-debugging-port={self.port}",
             "--remote-allow-origins=*", f"--user-data-dir={self.profile}",
             "--no-first-run", "--no-default-browser-check",
             "--disable-extensions", "--hide-scrollbars", "--mute-audio",
             f"--window-size={W},{H}", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(150):
            try:
                pages = [t for t in self.targets() if t["type"] == "page"]
                if pages:
                    break
            except OSError:
                pass
            time.sleep(0.1)
        else:
            raise RuntimeError("Edge offered no page")
        self.tab = Tab(pages[0]["webSocketDebuggerUrl"])
        self.tab.send("Page.enable")
        self.tab.send("Emulation.setDeviceMetricsOverride", width=W, height=H,
                      deviceScaleFactor=SCALE, mobile=False)
        # this laptop's contrast theme would otherwise paint every page in
        # forced colours; and a still wants nothing caught mid-movement
        self.tab.send("Emulation.setEmulatedMedia", features=[
            {"name": "forced-colors", "value": "none"},
            {"name": "prefers-reduced-motion", "value": "reduce"}])

    def targets(self) -> list[dict]:
        url = f"http://127.0.0.1:{self.port}/json"
        with urllib.request.urlopen(url, timeout=3) as r:
            return json.load(r)

    def close(self) -> None:
        # the launcher hands off to children: take the whole tree down
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.proc.pid)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(0.5)
        shutil.rmtree(self.profile, ignore_errors=True)


# -------------------------------------------------------------- the page
def poster() -> dict:
    """A capture-only A0 poster in two versions, from the 3-column
    template's geometry (00-page.js poster-3col), its frames filled."""
    def t(x, y, w, words, style, size, **kw):
        a = {"k": "text", "x": x, "y": y, "w": w, "text": words,
             "style": style, "size": size, "bg": 0}
        a.update(kw)
        return a

    def c(x, y, w, h, anchor):
        return {"k": "cell", "x": x, "y": y, "w": w, "h": h,
                "ref": showcase_deck.ref(anchor)}
    head = [t(3, 1.4, 94, "Tasman blocking follows ENSO", "title", 3.1, b=1,
              align="center"),
            t(8, 5.4, 84, "A worked example \u00b7 Junoview showcase",
              "subtitle", 1.4, align="center")]
    said = {
        "Introduction": "Blocking highs stall the westerlies over the Tasman "
                        "Sea for days at a time, steering storms away.",
        "Method": "A box-mean Z500 anomaly over 150-170E counts a day as "
                  "blocked when it passes 1.5 standard deviations.",
        "Numbers": "Blocked days per summer, the longest events and the "
                   "mean anomaly, from the notebook's own table.",
        "Conclusions": "Warm-phase summers block more often; the "
                       "composite puts the ridge where blocking forms.",
        "Results": "Frequency varies year to year with no clear trend; "
                   "the composite is one localised high.",
        "ENSO": "The leading anomaly mode tracks an ENSO-like index with "
                "a 3-6 year period."}
    cols = []
    for x, parts in ((2.5, [("1 · Introduction", None), (None, "clim_map"),
                            ("2 · Method", None), (None, "zonal_hov")]),
                     (35.15, [("3 · Results", None), (None, "block_freq"),
                              (None, "block_comp"), ("4 · Numbers", None)]),
                     (67.8, [("5 · ENSO", None), (None, "nino34"),
                             (None, "enso_comp"), ("6 · Conclusions", None)])):
        y = 9.2
        for head_, fig in parts:
            if head_:
                cols.append(t(x, y, 29.7, head_, "h2", 1.9, b=1))
                cols.append(t(x, y + 3, 29.7, said[head_.split(" ")[-1]],
                              "body", 1.35))
                y += 17
            else:
                cols.append(c(x, y, 29.7, 15, fig))
                y += 17.5
    cols.append(t(2.5, 93.4, 95, "References · Funding & "
                  "acknowledgements · Code and data: junoview.com",
                  "small", 1.1))
    hero = [c(4, 10, 92, 50, "block_comp"),
            t(4, 62, 92, "One figure, one message: the composite on blocked "
              "days.", "h2", 1.9, b=1, align="center")]
    return {"name": POSTER, "page": "a0p",
            "scale": {"title": 3.1, "subtitle": 1.4, "h2": 1.9, "body": 1.35,
                      "small": 1.1},
            "tokens": showcase_deck.TOKENS,
            "slides": [{"layout": "blank", "panes": [], "label": "Three columns",
                        "annots": head + cols, "sid": "po-1"},
                       {"layout": "blank", "panes": [], "label": "Hero figure",
                        "annots": head + hero, "sid": "po-2"}]}


def build_page(tmp: Path) -> None:
    """The example notebook with the showcase (and the poster) in it,
    rendered as the static page a notebook renders to."""
    nb = json.loads(showcase_deck.NB.read_text(encoding="utf-8"))
    pres = showcase_deck.presentations() + [poster()]
    nb.setdefault("metadata", {}).setdefault("semantic", {})[
        "presentations"] = pres
    doc = parse_notebook(nb)
    doc.source_name = showcase_deck.STEM
    (tmp / "page.html").write_text(render_page([doc], mode="static"),
                                   encoding="utf-8")


def serve(root: Path) -> tuple[ThreadingHTTPServer, int]:
    handler = partial(SimpleHTTPRequestHandler, directory=str(root))
    handler.log_message = lambda *a: None  # type: ignore[method-assign]
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


# ------------------------------------------------------------- the shots
def open_page(t: Tab, url: str) -> None:
    t.send("Page.navigate", url=url)
    t.wait("document.readyState==='complete'", 60)
    time.sleep(1.5)
    t.js("var s=document.querySelector('#tour-skip'); s&&s.click(); 1")
    t.wait("window.SemApp&&SemApp.deckLoad", 30)
    t.js("SemApp.deckLoad(); 1")
    time.sleep(0.5)


def open_deck(t: Tab, name: str, slide: int = 0) -> None:
    t.js(f"SemApp.deckOpen({json.dumps(name)},{slide}); 1")
    t.wait("document.querySelector('.deck.editing')", 20)
    time.sleep(1.5)
    t.js("var s=document.querySelector('#tour-skip'); s&&s.click(); 1")
    time.sleep(0.4)
    # the toast saying what just happened would sit over every shot
    t.js("var d=document.querySelector('#deck-toast'); d&&(d.hidden=true); 1")


def go(t: Tab, n: int) -> None:
    t.js(f"SemApp.deckGo({n - 1}); 1")
    time.sleep(0.8)


def tab(t: Tab, name: str) -> None:
    t.click(f"#rbn-tab-{name}")


def answer(t: Tab, words: str) -> None:
    """Type into the editor's own question box and press Enter."""
    t.wait("document.querySelector('#ask-in')", 6)
    t.js("var i=document.querySelector('#ask-in'); i.focus(); i.select(); 1")
    t.send("Input.insertText", text=words)
    t.key("Enter", 13)
    time.sleep(0.5)


def slide_no(title: str) -> int:
    """Where a showcase slide is, by its feature title (1-based)."""
    for n, s in enumerate(showcase_deck.presentations()[0]["slides"], 1):
        if any(a.get("name") == "Feature" and a["text"] == title
               for a in s.get("annots", [])):
            return n
    raise LookupError(title)


#: the dialog box around a control: its widest ancestor still narrower
#: than the window (the overlay around it is the whole window)
PANEL = ("(function(){var e=document.querySelector('%s');"
         "while(e.parentElement&&e.parentElement.getBoundingClientRect().width"
         "<innerWidth*0.95) e=e.parentElement; return e})()")


def shot_create_slides(t: Tab, url: str) -> None:
    open_page(t, url)
    t.click("#doc-autoslides")
    time.sleep(0.8)
    t.shot("create-slides", t.rect(PANEL % "#auto-slides-create"), pad=36)
    t.key("Escape", 27)


def shot_canvas(t: Tab, url: str) -> None:
    """Collect four figures and a note, then lay them out on a canvas;
    and the Make as presentation dialog over it."""
    open_page(t, url)
    figs = t.js("document.querySelectorAll('.plot-trace-btn').length")
    for n, k in enumerate((0, 2, 4, 6)[:figs]):
        t.js(f"var h=document.querySelectorAll('.plot-trace-btn')[{k}]"
             ".closest('.card'); h.scrollIntoView({block:'center'});"
             "h.querySelector('.cell-collect').click(); 1")
        time.sleep(0.5)
        if n == 0:
            t.click(".col-menu-new")
            answer(t, "Blocking figures")
        else:
            t.click_text(".col-menu-row", "/Blocking figures/")
        time.sleep(0.4)
    t.click_text("button", "/^Open$/")
    time.sleep(1.2)
    t.click_text(".col-seg-b", "/Canvas/")
    time.sleep(0.8)
    # a note of your own, then one box dragged off the grid by its head:
    # a canvas is boxes where you put them, not a column
    t.click_text(".col-btn", "/^(Add a note|Note)$/")
    time.sleep(0.6)
    t.send("Input.insertText", text="## Why these four\n\nThe blocking story, "
           "start to finish: where, how often, what it looks like, and "
           "what drives it.")
    t.key("Enter", 13, mods=2)
    t.click_text(".col-btn", "/Arrange/")
    time.sleep(0.6)
    t.click_text(".col-btn", "/Fit all/")
    time.sleep(1.0)
    hx, hy = t.js("(function(){var h=Array.from(document.querySelectorAll("
                  "'.cardhead')).filter(function(e){return e.offsetParent});"
                  "var r=h[h.length-2].getBoundingClientRect();"
                  "return [r.left+r.width*0.45,r.top+r.height*0.5]})()")
    t.send("Input.dispatchMouseEvent", type="mousePressed", x=hx, y=hy,
           button="left", clickCount=1)
    for k in range(1, 21):
        t.send("Input.dispatchMouseEvent", type="mouseMoved", button="left",
               buttons=1, x=hx + 26 * k, y=hy - 9 * k)
        time.sleep(0.03)
    t.send("Input.dispatchMouseEvent", type="mouseReleased", x=hx + 520,
           y=hy - 180, button="left", clickCount=1)
    time.sleep(1.0)
    t.shot("canvas", [0, 0, W, H])
    t.click_text("button", "/Make as presentation|Make slides/")
    time.sleep(1.2)
    dlg = ("Array.from(document.querySelectorAll('[role=dialog]')).find("
           "function(e){return e.getBoundingClientRect().width>0})")
    t.shot("make-presentation", t.rect(dlg), pad=30)
    t.key("Escape", 27)


def shot_editor(t: Tab, url: str, only: set[str]) -> None:
    """Every shot taken inside the showcase deck itself."""
    open_page(t, url)
    open_deck(t, NAME)
    if "anim-rule" in only:
        tab(t, "animation")
        t.click("#anim-rule")
        time.sleep(1.0)
        t.shot("anim-rule", t.rect(PANEL % "#anr-dlg select"), pad=24)
        t.key("Escape", 27)
    if "story" in only:
        go(t, slide_no("Entrances"))
        tab(t, "animation")
        t.click_text("button", "/^Whole slide/")
        t.click_text("button", "/^Story$/")
        time.sleep(1.5)
        strip = t.rect("document.querySelector('#story-strip')")
        stage = t.rect("document.querySelector('.deck-stage .slide')")
        t.shot("story", [strip[0], strip[1], W, stage[3]], pad=8)
        t.click_text("#story-strip button", "/^Close$/")
    if "overview" in only:
        t.click("#film-view-btn")
        t.click_text("button,[role=menuitem]", "/^Overview map/")
        time.sleep(1.8)
        t.shot("overview", [0, 0, W, 560])
        t.key("Escape", 27)
    if "talk-tools" in only:
        go(t, slide_no("The code behind every figure"))
        t.click("#dc-play")
        time.sleep(2.0)
        t.key("m", 77, text="m")
        fig = t.rect("document.querySelector('.deck-stage .an-item.an-cell')")
        # the lens over the blocking high, at about 150E
        x, y = fig[0] + (fig[2] - fig[0]) * 0.43, fig[1] + (fig[3] - fig[1]) * 0.55
        for k in range(8):
            t.send("Input.dispatchMouseEvent", type="mouseMoved",
                   x=x - 40 + k * 5, y=y)
            time.sleep(0.1)
        time.sleep(1.0)
        t.shot("talk-tools", [0, 0, W, H])
        t.key("Escape", 27)
        t.key("Escape", 27)
    if "object-history" in only:
        # the star: after the slide's eyebrow, title, How, circle, square
        go(t, slide_no("Slide transitions"))
        star = "document.querySelector('.deck-stage .an-item[data-idx=\"5\"]')"
        x0, y0, x1, y1 = t.rect(star)
        for kind in ("mousePressed", "mouseReleased"):
            t.send("Input.dispatchMouseEvent", type=kind, x=(x0 + x1) / 2,
                   y=(y0 + y1) / 2, button="left", clickCount=1)
        time.sleep(0.5)
        tab(t, "style")
        for js in ("document.querySelectorAll('.qk-sw[data-c=\"@lift\"]')[1]",
                   "document.querySelectorAll('.qk-sw[data-c=\"@calm\"]')[1]",
                   "document.querySelectorAll('.qk-sw[data-c=\"@accent\"]')[1]"):
            t.js(js + ".click(); 1")
            time.sleep(0.5)
        tab(t, "object")
        t.click("#fmt-hist")
        time.sleep(1.2)
        dlg = ("Array.from(document.querySelectorAll('[role=dialog]')).find("
               "function(e){return e.getBoundingClientRect().width>0})")
        t.shot("object-history", t.rect(dlg), pad=20)
        t.click_text("button", "/^Close$/")
        for _ in range(3):
            t.key("z", 90, mods=2)
        t.key("Escape", 27)
    if "history" in only:
        tab(t, "home")
        t.click("#hm-check")
        answer(t, "First look")
        go(t, slide_no("Your notebook\u2019s figures, live on the slide"))
        tab(t, "design")
        t.click("#lay-btn")
        t.click_text(".dbtn.lay", "/^Two panels$/")
        t.js("var c=document.querySelector('#rbn-shelf-close');"
             "c&&c.offsetParent&&c.click(); 1")
        tab(t, "home")
        t.click("#hm-check")
        answer(t, "Two panels")
        t.click("#hm-history")
        time.sleep(1.0)
        t.click_text(".dh-r", "/^First look/")
        time.sleep(0.8)
        t.click_text(".dh-tab", "/^Pictures$/")
        time.sleep(1.8)
        t.shot("history", t.rect(PANEL % ".dh-tab"), pad=16)
        t.key("Escape", 27)


def shot_presenter(b: Edge, url: str) -> None:
    """N in the show opens the presenter view: a window of its own, so a
    DevTools target of its own, found by its title."""
    t = b.tab
    open_page(t, url)
    open_deck(t, NAME)
    # the slide with an Only me box and Markdown notes: what only the
    # speaker sees is the point of the window
    go(t, slide_no("Notes to yourself"))
    t.click("#dc-play")
    time.sleep(2.0)
    t.key("n", 78, text="n")
    for _ in range(50):
        found = [x for x in b.targets() if x["type"] == "page"
                 and x.get("title") == "Presenter view"]
        if found:
            break
        time.sleep(0.2)
    else:
        raise LookupError("no presenter window")
    pop = Tab(found[0]["webSocketDebuggerUrl"])
    pop.send("Emulation.setDeviceMetricsOverride", width=W, height=H,
             deviceScaleFactor=SCALE, mobile=False)
    pop.send("Emulation.setEmulatedMedia", features=[
        {"name": "forced-colors", "value": "none"}])
    # the redraw after the resize, and a clock a few seconds into the talk
    time.sleep(3.0)
    pop.shot("presenter")
    t.key("Escape", 27)


def shot_poster(t: Tab, url: str) -> None:
    open_page(t, url)
    open_deck(t, POSTER)
    tab(t, "view")
    t.click("#vw-versions")
    time.sleep(1.2)
    t.shot("poster-versions", [0, 0, W, H])


def shot_marks(t: Tab, name: str, box: list[float],
               marks: dict[str, str]) -> None:
    """The shot, and beside it <name>.json: where each named control is in
    the WebP's own pixels, [x, y, w, h], so the example decks' arrows
    (tools/showcase_deck.py) point at the real control."""
    t.shot(name, box)
    w = (box[2] - box[0]) * SCALE
    k = SCALE * (MAX_W / w if w > MAX_W else 1)
    out = {}
    for key, expr in marks.items():
        x0, y0, x1, y1 = t.rect(expr)
        out[key] = [round((x0 - box[0]) * k), round((y0 - box[1]) * k),
                    round((x1 - x0) * k), round((y1 - y0) * k)]
    (OUT / f"{name}.json").write_text(json.dumps(out, sort_keys=True) + "\n",
                                      encoding="utf-8")


def shot_ribbons(t: Tab, url: str, only: set[str]) -> None:
    """The parts of the window the example presentations point at: the
    Objects tab with Runnable code, the Code tab, the Combine tab and the
    row of open presentations' tabs."""
    q = "document.querySelector(%s)"
    open_page(t, url)
    open_deck(t, showcase_deck.CODE, 1)
    if "rb-objects" in only:
        tab(t, "images")
        time.sleep(0.8)
        tb = t.rect(q % "'#rbn-tab-images'")
        rc = t.rect(q % "'#et-runcode'")
        shot_marks(t, "rb-objects", [0, tb[1] - 1, rc[2] + 30, rc[3] + 8],
                   {"tab": q % "'#rbn-tab-images'",
                    "runcode": q % "'#et-runcode'"})
    if "rb-code" in only:
        # the first slide's code; the second slide is the Objects crop and
        # has none
        go(t, 1)
        box = q % "'.deck-stage .an-item.an-code'"
        x0, y0, x1, y1 = t.rect(box)
        for kind in ("mousePressed", "mouseReleased"):
            t.send("Input.dispatchMouseEvent", type=kind, x=(x0 + x1) / 2,
                   y=y0 + 12, button="left", clickCount=1)
        time.sleep(0.6)
        tab(t, "code")
        time.sleep(0.8)
        tb = t.rect(q % "'#rbn-tab-code'")
        # to the selected code's Run group (Run as animation), the last thing
        # the Runnable code example points at
        lv = t.rect(q % "'.rbn-grp.rbn-cb-run'")
        shot_marks(t, "rb-code", [0, tb[1] - 1, lv[2] + 16, lv[3] + 2],
                   {"tab": q % "'#rbn-tab-code'", "run": q % "'#cb-run'",
                    "lang": q % "'#cb-langwrap'",
                    "runclick": q % "'#cb-runclick'",
                    "live": q % "'#cb-live'"})
        t.key("Escape", 27)
    if "rb-combine" in only:
        tab(t, "parts")
        time.sleep(0.8)
        tb = t.rect(q % "'#rbn-tab-parts'")
        st = t.rect(q % "'#pz-settings'")
        shot_marks(t, "rb-combine", [0, tb[1] - 1, st[2] + 16, st[3] + 8],
                   {"tab": q % "'#rbn-tab-parts'", "new": q % "'#pz-new'",
                    "add": q % "'#pz-add'", "split": q % "'#pz-split'",
                    "tabs": q % "'#pz-tabs'", "heads": q % "'#pz-thumbs'",
                    "bottom": q % "'#pz-bottom'"})
    if "rb-tabs" in only:
        # three presentations open: the showcase, then this one again
        open_deck(t, showcase_deck.NAME)
        open_deck(t, showcase_deck.CODE, 1)
        pres = "document.querySelectorAll('.top-pres-main')[%d]"
        last = t.rect(pres % 1)
        shot_marks(t, "rb-tabs", [0, 0, last[2] + 40, last[3] + 10],
                   {"pres1": pres % 0, "pres2": pres % 1})


EDITOR = ("anim-rule", "story", "overview", "talk-tools", "object-history",
          "history")
RIBBONS = ("rb-objects", "rb-code", "rb-combine", "rb-tabs")
SHOTS = ("create-slides", "canvas", "make-presentation", *EDITOR,
         "presenter", "poster-versions", *RIBBONS)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("only", nargs="*", choices=SHOTS,
                    help="take just these shots")
    args = ap.parse_args(argv)
    only = set(args.only or SHOTS)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        build_page(Path(tmp))
        srv, port = serve(Path(tmp))
        url = f"http://127.0.0.1:{port}/page.html"
        browser = Edge()
        try:
            if "create-slides" in only:
                shot_create_slides(browser.tab, url)
            if only & {"canvas", "make-presentation"}:
                shot_canvas(browser.tab, url)
            if only & set(EDITOR):
                shot_editor(browser.tab, url, only)
            if "presenter" in only:
                shot_presenter(browser, url)
            if "poster-versions" in only:
                shot_poster(browser.tab, url)
            if only & set(RIBBONS):
                shot_ribbons(browser.tab, url, only)
        finally:
            browser.close()
            srv.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
