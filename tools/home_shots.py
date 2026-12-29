"""Take Home's player stills again, from the app as it is now.

    python tools/home_shots.py              # every player
    python tools/home_shots.py tree jot     # just these
    python tools/home_players.py            # then put them on the page

junoview.com's Home walks through each feature with a click-through
player of stills (tools/home_demos/<key>/step-N.webp). This takes them:
it builds the web app into a temporary folder (and runs the local app
for the notebook players, which read a notebook from disk), loads a small
project -- Sea ice study: a talk, a logbook, a starboard, a notes page,
pictures and a .bib -- and drives headless Edge over the DevTools
protocol through each player's steps, clicking what each caption says
to click.

Each step's still is written over the old one, at the old one's size.
Its ring (the control the caption names, [x, y, w, h] in the still's
pixels) and its phone view are written into steps.json from where that
control is on the page. The captions and alt text in steps.json are
left alone: they are the words, this is the pictures. A player whose
still changes so much that a caption no longer fits fails loudly here
rather than shipping a picture of something else.

Needs Microsoft Edge, websocket-client, Pillow and matplotlib (the
project's charts are drawn fresh each run).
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
import zipfile
from datetime import date
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tools"))

from home_players import webp_size  # noqa: E402

DEMOS = REPO / "tools" / "home_demos"
W, H, SCALE = 1320, 820, 2     # the window (CSS px) and pixels per CSS px
PAD = 4                        # CSS px between a control and its ring
QUALITY = 76                   # the stills' WebP quality
#: a still drawn before the page settled would catch a panel mid-way
SETTLE = 0.6


def edge() -> str:
    for exe in (shutil.which("msedge"),
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"):
        if exe and Path(exe).is_file():
            return exe
    raise SystemExit("needs Microsoft Edge")


# ------------------------------------------------------------ the browser
class Tab:
    """One DevTools target: commands, expressions, a mouse and keys."""

    def __init__(self, ws_url: str) -> None:
        import websocket  # websocket-client; only the tools need it

        self.ws = websocket.create_connection(ws_url, max_size=None,
                                              suppress_origin=True)
        self.n = 0
        self.errors: list[str] = []
        self.chooser: dict | None = None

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
            if msg.get("method") == "Runtime.exceptionThrown":
                d = msg["params"]["exceptionDetails"]
                self.errors.append(
                    (d.get("exception") or {}).get("description")
                    or d.get("text", ""))
            elif msg.get("method") == "Page.fileChooserOpened":
                self.chooser = msg["params"]

    def plain_picker(self) -> None:
        """Make the page's next Open use a file input, which pick() can
        answer, rather than the system's own open window."""
        self.js("delete window.showOpenFilePicker; 1")

    def folder(self, name: str, files: dict[str, bytes]) -> None:
        """The folder the page's next "choose a folder" gets: the system
        window cannot be answered from here, so the page is handed the
        folder as the browser would hand it over."""
        blobs = {k: base64.b64encode(v).decode() for k, v in files.items()}
        self.js(
            "(function(name,blobs){function file(n){var s=atob(blobs[n]),"
            "u=new Uint8Array(s.length);for(var i=0;i<s.length;i++)"
            "u[i]=s.charCodeAt(i);return new File([u],n,"
            "{lastModified:Date.now()});}"
            "var hs=Object.keys(blobs).map(function(n){return {kind:'file',"
            "name:n,getFile:function(){return Promise.resolve(file(n));}};});"
            "var dir={kind:'directory',name:name,"
            "queryPermission:function(){return Promise.resolve('granted');},"
            "requestPermission:function(){return Promise.resolve('granted');},"
            "values:function(){var i=0;return {next:function(){"
            "return Promise.resolve(i<hs.length?{value:hs[i++],done:false}"
            ":{value:undefined,done:true});}};}};"
            "window.showDirectoryPicker=function(){return Promise.resolve(dir);"
            f"}};}})({json.dumps(name)},{json.dumps(blobs)}); 1")

    def file(self, name: str, data: bytes) -> None:
        """The file the page's next "open a file" gets, kept in the
        page's own private folder: a real handle, so it can be read again
        after this is called once more with the file's new bytes."""
        self.js(
            "(async function(name,b64){var s=atob(b64),"
            "u=new Uint8Array(s.length);for(var i=0;i<s.length;i++)"
            "u[i]=s.charCodeAt(i);"
            "var d=await navigator.storage.getDirectory(),"
            "h=await d.getFileHandle(name,{create:true}),"
            "w=await h.createWritable();await w.write(u);await w.close();"
            "window.showOpenFilePicker=function(){"
            "return Promise.resolve([h]);};return 1;"
            f"}})({json.dumps(name)},"
            f"{json.dumps(base64.b64encode(data).decode())})")

    def pick(self, *paths: Path) -> None:
        """Answer the file picker a click opened with these files."""
        for _ in range(50):
            if self.chooser:
                break
            self.js("1")
            time.sleep(0.1)
        else:
            raise TimeoutError("no file picker opened")
        self.send("DOM.setFileInputFiles", files=[str(p) for p in paths],
                  backendNodeId=self.chooser["backendNodeId"])
        self.chooser = None
        time.sleep(1.5)

    def js(self, expr: str, gesture: bool = False):
        r = self.send("Runtime.evaluate", expression=expr, awaitPromise=True,
                      returnByValue=True, userGesture=gesture)
        if r.get("exceptionDetails"):
            raise RuntimeError(json.dumps(r["exceptionDetails"])[:800])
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

    # -- what a person does
    def key(self, key: str, code: int = 0, mods: int = 0,
            text: str = "") -> None:
        """Press one key. mods: 1 Alt, 2 Ctrl, 4 Meta, 8 Shift."""
        names = {"Enter": 13, "Escape": 27, "Tab": 9, "Backspace": 8,
                 "Delete": 46, "End": 35, "Home": 36, "ArrowLeft": 37,
                 "ArrowUp": 38, "ArrowRight": 39, "ArrowDown": 40}
        code = code or names.get(key, ord(key.upper()) if len(key) == 1
                                 else 0)
        if key == "Enter" and not text:
            text = "\r"
        for t in ("keyDown", "keyUp"):
            p = {"type": t, "key": key, "windowsVirtualKeyCode": code,
                 "modifiers": mods}
            if len(key) == 1:
                p["code"] = "Key" + key.upper()
            if text and t == "keyDown" and not mods & 2:
                p["text"] = text
            self.send("Input.dispatchKeyEvent", **p)
        time.sleep(0.25)

    def type(self, words: str) -> None:
        """Type words where the caret is, a line at a time (Enter between)."""
        for i, line in enumerate(words.split("\n")):
            if i:
                self.key("Enter")
            if line:
                self.send("Input.insertText", text=line)
                time.sleep(0.15)

    def mouse(self, kind: str, x: float, y: float, **kw) -> None:
        self.send("Input.dispatchMouseEvent", type=kind, x=x, y=y, **kw)

    def move(self, x: float, y: float) -> None:
        self.mouse("mouseMoved", x, y)
        time.sleep(0.1)

    def click_at(self, x: float, y: float, count: int = 1,
                 button: str = "left") -> None:
        self.move(x, y)
        for c in range(1, count + 1):
            self.mouse("mousePressed", x, y, button=button, clickCount=c)
            self.mouse("mouseReleased", x, y, button=button, clickCount=c)
        time.sleep(0.5)

    def wheel(self, x: float, y: float, dy: float, mods: int = 0) -> None:
        self.mouse("mouseWheel", x, y, deltaX=0, deltaY=dy, modifiers=mods)
        time.sleep(0.4)

    def drag(self, x0: float, y0: float, x1: float, y1: float,
             steps: int = 12) -> None:
        self.move(x0, y0)
        self.mouse("mousePressed", x0, y0, button="left", clickCount=1)
        for k in range(1, steps + 1):
            self.mouse("mouseMoved", x0 + (x1 - x0) * k / steps,
                       y0 + (y1 - y0) * k / steps, button="left", buttons=1)
            time.sleep(0.02)
        self.mouse("mouseReleased", x1, y1, button="left", clickCount=1)
        time.sleep(0.5)

    # -- finding things
    def find(self, sel: str, words: str | None = None, i: int = 0) -> str:
        """A JS expression for the i-th visible `sel` (whose words start
        with `words`, when given)."""
        return (f"(function(){{var w={json.dumps(words)};"
                f"var e=Array.from(document.querySelectorAll("
                f"{json.dumps(sel)})).filter(function(e){{"
                f"var r=e.getBoundingClientRect();if(!(r.width>0&&r.height>0))"
                f"return false;var s=getComputedStyle(e);"
                f"if(s.visibility==='hidden')return false;"
                f"return w===null||(e.innerText||e.textContent||'')"
                f".replace(/\\s+/g,' ').trim().indexOf(w)===0}});"
                f"return e[{i}]||null}})()")

    def rect(self, expr: str) -> list[float]:
        """[x, y, w, h] in CSS px of what `expr` evaluates to (an element,
        or a selector)."""
        if not expr.lstrip().startswith(("(", "document", "Array")):
            expr = f"document.querySelector({json.dumps(expr)})"
        r = self.js(f"(function(){{var e=({expr});if(!e)return null;"
                    "var r=e.getBoundingClientRect();"
                    "return [r.left,r.top,r.width,r.height]})()")
        if not r:
            raise LookupError(expr[:200])
        return r

    def click(self, sel: str, words: str | None = None, i: int = 0,
              count: int = 1, button: str = "left") -> list[float]:
        """Click the middle of a visible control, as a mouse does."""
        r = self.rect(self.find(sel, words, i))
        self.click_at(r[0] + r[2] / 2, r[1] + r[3] / 2, count, button)
        return r

    def text_rect(self, words: str, scope: str = "body") -> list[float]:
        """Where some words are on the page: [x, y, w, h], the largest
        copy (a page's thumbnail holds a small one)."""
        r = self.js(
            "(function(n,s){var bs=document.querySelectorAll(s),best=null;"
            "for(var b=0;b<bs.length;b++){var w=document.createTreeWalker("
            "bs[b],NodeFilter.SHOW_TEXT),t;while((t=w.nextNode())){"
            "var i=t.textContent.indexOf(n);if(i<0)continue;"
            "var g=document.createRange();g.setStart(t,i);"
            "g.setEnd(t,i+n.length);var q=g.getBoundingClientRect();"
            "if(q.width>0&&(!best||q.height>best[3]))"
            "best=[q.left,q.top,q.width,q.height];}}"
            f"return best}})({json.dumps(words)},{json.dumps(scope)})")
        if not r:
            raise LookupError(words)
        return r


class Edge:
    """Headless Edge on a fresh profile, one page, the window W x H."""

    def __init__(self, init: str = "") -> None:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.profile = tempfile.mkdtemp(prefix="jv-home-shots-")
        self.proc = subprocess.Popen(
            [edge(), "--headless=new", f"--remote-debugging-port={self.port}",
             "--remote-allow-origins=*", f"--user-data-dir={self.profile}",
             "--no-first-run", "--no-default-browser-check",
             "--disable-extensions", "--hide-scrollbars", "--mute-audio",
             "--force-color-profile=srgb", f"--window-size={W},{H}",
             "about:blank"],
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
        self.tab = t = Tab(pages[0]["webSocketDebuggerUrl"])
        t.send("Page.enable")
        t.send("Runtime.enable")
        t.send("Emulation.setDeviceMetricsOverride", width=W, height=H,
               deviceScaleFactor=SCALE, mobile=False)
        # this laptop's contrast theme would paint every page in forced
        # colours; the stills are the dark look; and nothing is caught
        # mid-movement
        t.send("Emulation.setEmulatedMedia", features=[
            {"name": "forced-colors", "value": "none"},
            {"name": "prefers-color-scheme", "value": "dark"},
            {"name": "prefers-reduced-motion", "value": "reduce"}])
        t.send("Page.addScriptToEvaluateOnNewDocument", source=INIT + init)
        # a file picker is answered by Tab.pick, never shown
        t.send("Page.setInterceptFileChooserDialog", enabled=True)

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


#: Before the page's own scripts: no first-visit tour or intro, no
#: service worker (its offline copy would fetch the runtime in the middle
#: of a still and say so in a toast), and a print that only records.
INIT = ("try{['plotline-tour','plotline-tour-editor',"
        "'junoview:intro','semopts:pptx-protected-told']"
        ".forEach(function(k){localStorage.setItem(k,'1');});}catch(e){}"
        "try{delete Navigator.prototype.serviceWorker;}catch(e){}")


class _Server(ThreadingHTTPServer):
    #: Windows refuses a connection past the five Python lets wait, and a
    #: page that loses one of its scripts that way has no editor
    request_queue_size = 128


def serve(root: Path) -> tuple[ThreadingHTTPServer, str]:
    handler = partial(SimpleHTTPRequestHandler, directory=str(root))
    handler.log_message = lambda *a: None  # type: ignore[method-assign]
    srv = _Server(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


# -------------------------------------------------------------- a player
class Player:
    """One player's stills and where its rings go.

    still() writes step-n.webp at the size the old one had, from a clip
    of the window ([x, y, w] in CSS px; its height follows from the
    still's shape) and puts the ring round `ring` (an element's
    [x, y, w, h] in CSS px, or None). done() writes steps.json."""

    def __init__(self, key: str) -> None:
        self.key = key
        self.dir = DEMOS / key
        self.steps = json.loads((self.dir / "steps.json").read_text("utf-8"))
        self.sizes = {}
        for i, s in enumerate(self.steps, 1):
            # a step with no still yet takes the first one's size
            old = [f for f in (self.dir / f"step-{i}.webp",
                               self.dir / s["img"],
                               self.dir / "step-1.webp") if f.is_file()]
            self.sizes[i] = webp_size(old[0])
        z = self.steps[0].get("zoom")
        w0, h0 = self.sizes[1]
        #: a phone's frame: the first step's view's shape, every view's
        self.narrow = (z[2] / z[3]) if z else (w0 / h0)
        self.got: dict[int, tuple[list[int] | None, list[float]]] = {}
        self.views: dict[int, list[int]] = {}

    def still(self, t: Tab, n: int, clip: list[float],
              ring: list[float] | None = None,
              park: tuple[float, float] | None = (W - 2, H - 2),
              pad: float = PAD, view: list[float] | None = None) -> None:
        """park: where the pointer waits (None: where it is, for a pane
        that shows only while pointed at). pad: the room between a control
        and its ring (less where a word is close by). view: what a phone
        shows of it, [x, y, w] in CSS px, where zoom() is not to choose."""
        from PIL import Image

        sw, sh = self.sizes[n]
        x, y, cw = clip
        ch = cw * sh / sw
        # a toast saying what just happened, a tooltip and the pointer
        # would sit over the still
        if park:
            t.move(*park)
        t.js("document.querySelectorAll('.doc-toast,#deck-toast,"
             ".jv-tip,[role=tooltip]').forEach(function(e){"
             "e.style.visibility='hidden'}); 1")
        # and the Save button's dot (work the next autosave writes) comes
        # and goes with the clock, not with what a step shows
        t.js("var b=document.getElementById('dc-save');"
             "if(b) b.classList.remove('sv-dirty'); 1")
        time.sleep(SETTLE)
        # a clip is measured from the top of the page, which a notebook's
        # page has scrolled away
        down = t.js("window.scrollY")
        data = t.send("Page.captureScreenshot", format="png",
                      clip={"x": x, "y": y + down, "width": cw,
                            "height": ch, "scale": 1})["data"]
        t.js("document.querySelectorAll('.doc-toast,#deck-toast')"
             ".forEach(function(e){e.style.visibility=''}); 1")
        im = Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")
        im = im.resize((sw, sh), Image.Resampling.LANCZOS)
        im.save(self.dir / f"step-{n}.webp", "WEBP", quality=QUALITY,
                method=6)
        k = sw / cw
        box = None
        if ring:
            rx, ry, rw, rh = ring
            rx, ry, rw, rh = rx - pad, ry - pad, rw + 2 * pad, rh + 2 * pad
            bx = min(max(round((rx - x) * k), 2), sw - 6)
            by = min(max(round((ry - y) * k), 2), sh - 6)
            bw = min(round(rw * k) - max(0, bx - round((rx - x) * k)),
                     sw - 2 - bx)
            bh = min(round(rh * k) - max(0, by - round((ry - y) * k)),
                     sh - 2 - by)
            if bw < 4 or bh < 4:
                raise ValueError(f"{self.key} {n}: the ring is off the "
                                 f"still ({ring} in {clip})")
            box = [bx, by, bw, bh]
        self.got[n] = (box, clip)
        if view:
            vw = round(view[2] * k)
            self.views[n] = [round((view[0] - x) * k),
                             round((view[1] - y) * k), vw,
                             round(vw / self.narrow)]
        print(f"  {self.key} {n}: {sw}x{sh} ring {box}", flush=True)

    def zoom(self, n: int, ring: list[int] | None) -> list[int] | None:
        """The part of the still a phone shows: the old view's size or
        more, the players' shape, round the ring."""
        if n in self.views:
            return self.views[n]
        old = self.steps[n - 1].get("zoom")
        if not old or not ring:
            return None if not old else old
        sw, sh = self.sizes[n]
        r = self.narrow
        zw = max(old[2], ring[2] + 80, (ring[3] + 60) * r)
        zw = int(min(zw, sw - 1))
        zh = round(zw / r)
        cx, cy = ring[0] + ring[2] / 2, ring[1] + ring[3] / 2
        zx = min(max(round(cx - zw / 2), 0), sw - zw)
        zy = (min(max(round(cy - zh / 2), 0), sh - zh) if zh <= sh
              else round((sh - zh) / 2))
        zx = max(min(zx, ring[0]), ring[0] + ring[2] - zw)
        zy = max(min(zy, ring[1]), ring[1] + ring[3] - zh)
        return [int(zx), int(zy), int(zw), int(zh)]

    def done(self) -> None:
        missing = [n for n in range(1, len(self.steps) + 1)
                   if n not in self.got]
        if missing:
            raise RuntimeError(f"{self.key}: no still for steps {missing}")
        for n, s in enumerate(self.steps, 1):
            ring = self.got[n][0]
            s["img"] = f"step-{n}.webp"
            s["ring"] = ring
            s["zoom"] = self.zoom(n, ring)
        (self.dir / "steps.json").write_text(
            json.dumps(self.steps, indent=1, ensure_ascii=False) + "\n",
            "utf-8", newline="\n")


# ---------------------------------------------------------- the project
#: NSIDC Sea Ice Index v4: September monthly mean extent, million km2
YEARS = list(range(1979, 2025))
EXT = [7.05, 7.67, 7.14, 7.30, 7.39, 6.81, 6.70, 7.41, 7.28, 7.37, 7.01,
       6.14, 6.47, 7.47, 6.40, 7.14, 6.08, 7.58, 6.69, 6.54, 6.12, 6.25,
       6.73, 5.83, 6.12, 5.98, 5.50, 5.86, 4.27, 4.69, 5.26, 4.87, 4.56,
       3.57, 5.21, 5.22, 4.62, 4.53, 4.82, 4.79, 4.36, 3.92, 4.92, 4.87,
       4.37, 4.35]
LIGHT = {"bg": "#eaf2fb", "ink": "#33475b", "grid": "#d3e0ee",
         "axis": "#9fb3c8", "line": "#1f6fb5"}
DARK = {"bg": "#0b1622", "ink": "#c9d6e3", "grid": "#22364b",
        "axis": "#3b5470", "line": "#4fb0dc"}


def _png(fig) -> bytes:
    import matplotlib.pyplot as plt

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    return buf.getvalue()


def chart(kind: str, look: dict, upto: int = 2024, trend: bool = False,
          title: str = "", size: tuple[float, float] = (9, 5.4)) -> bytes:
    """One of the project's charts: the September series ("line"), its
    decade means ("decades") or its difference from the 1981-2010 mean
    ("anomaly")."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n = YEARS.index(upto) + 1
    ys, vs = YEARS[:n], EXT[:n]
    fig, ax = plt.subplots(figsize=size)
    fig.patch.set_facecolor(look["bg"])
    ax.set_facecolor(look["bg"])
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(look["axis"])
    ax.tick_params(colors=look["ink"], labelsize=12)
    ax.grid(axis="y", color=look["grid"], lw=0.8)
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, color=look["ink"], fontsize=15, loc="left",
                     pad=14)
    unit = "million km\u00b2"
    if kind == "line":
        ax.plot(ys, vs, color=look["line"], lw=2, marker="o", ms=4)
        ax.set_ylim(2.8, 8.2)
        low = ys[vs.index(min(vs))]
        ax.annotate(f"{low}: {min(vs):.1f}, the lowest", (low, min(vs)),
                    xytext=(8, -4), textcoords="offset points",
                    color=look["ink"], fontsize=12)
        ax.annotate(str(ys[-1]), (ys[-1], vs[-1]), xytext=(8, -4),
                    textcoords="offset points", color=look["ink"],
                    fontsize=12)
        if trend:
            k = len(ys)
            mx, my = sum(ys) / k, sum(vs) / k
            b = (sum((x - mx) * (y - my) for x, y in zip(ys, vs,
                                                       strict=True))
                 / sum((x - mx) ** 2 for x in ys))
            ax.plot([ys[0], ys[-1]], [my + b * (ys[0] - mx),
                                      my + b * (ys[-1] - mx)],
                    color="#f5a623", lw=2, ls="--")
            ax.text(0.62, 0.86, f"Trend: \u2212{-b * 10:.1f} {unit} a decade",
                    transform=ax.transAxes, color="#f5a623", fontsize=13)
    elif kind == "decades":
        dec: dict[str, list[float]] = {}
        for y, v in zip(ys, vs, strict=True):
            dec.setdefault(f"{y // 10 * 10}s", []).append(v)
        means = [sum(v) / len(v) for v in dec.values()]
        ax.bar(list(dec), means, width=0.62, color=look["line"]
               if look is DARK else ["#9cc3ea", "#7fb2e5", "#5b9ad6",
                                     "#3b82c4", "#1f6fb5",
                                     "#174f86"][:len(dec)])
        for i, m in enumerate(means):
            ax.text(i, m + 0.1, f"{m:.1f}", ha="center", color=look["ink"],
                    fontsize=12)
        ax.set_ylim(0, 8.2)
    else:
        base = sum(EXT[2:32]) / 30
        ax.bar(ys, [v - base for v in vs], width=0.75,
               color=["#3b82c4" if v >= base else "#d9534f" for v in vs])
        ax.axhline(0, color=look["ink"], lw=0.8)
        unit += " from the 1981\u20132010 mean"
    ax.set_ylabel(unit, color=look["ink"], fontsize=12)
    fig.tight_layout()
    return _png(fig)


def notebook(upto: int) -> dict:
    """sea_ice.ipynb as it is after a run on the data to `upto`: a
    heading, a count and the figure (a trend line from 2024's run on)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n = YEARS.index(upto) + 1
    ys, vs = YEARS[:n], EXT[:n]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(ys, vs, marker="o", ms=4, lw=2, label="September extent")
    if upto >= 2024:
        k = len(ys)
        mx, my = sum(ys) / k, sum(vs) / k
        b = (sum((x - mx) * (y - my) for x, y in zip(ys, vs, strict=True))
             / sum((x - mx) ** 2 for x in ys))
        ax.plot([ys[0], ys[-1]], [my + b * (ys[0] - mx),
                                  my + b * (ys[-1] - mx)], "--",
                color="#e67e22", lw=2,
                label=f"Trend: {b * 10:.2f} million km\u00b2 a decade")
        ax.legend(loc="upper right")
    ax.set_title(f"September Arctic sea-ice extent, 1979\u2013{upto}")
    ax.set_xlabel("Year")
    ax.set_ylabel("Extent (million km\u00b2)")
    ax.set_ylim(3, 8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    png = base64.b64encode(_png(fig)).decode()

    def md(text: str) -> dict:
        return {"cell_type": "markdown", "metadata": {}, "source": text}

    def code(src: str, outputs: list, tag: str = "") -> dict:
        meta = {"tags": [tag]} if tag else {}
        return {"cell_type": "code", "execution_count": None,
                "metadata": meta, "outputs": outputs, "source": src}
    return {"nbformat": 4, "nbformat_minor": 5,
            "metadata": {"kernelspec": {"name": "python3",
                                        "display_name": "Python 3",
                                        "language": "python"}},
            "cells": [
                md("# September Arctic sea ice\n\nThe September minimum, "
                   "from the NSIDC Sea Ice Index."),
                code("import pandas as pd\n"
                     "ice = pd.read_csv('sea_ice_september.csv')\n"
                     "print(len(ice), 'Septembers')",
                     [{"output_type": "stream", "name": "stdout",
                       "text": f"{n} Septembers\n"}]),
                code("ax = ice.plot(x='year', y='extent', marker='o')\n"
                     "ax.set_title('September Arctic sea-ice extent')",
                     [{"output_type": "display_data", "metadata": {},
                       "data": {"image/png": png,
                                "text/plain": "<Figure>"}}],
                     "ice-plot")]}


def word_file() -> bytes:
    """Melt season report.docx: a title, headings, a footnote, a table,
    a comment and a tracked insertion, as OOXML written by hand."""
    ns = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/'
          '2006/main"')

    def r(text: str, extra: str = "") -> str:
        return f'<w:r>{extra}<w:t xml:space="preserve">{text}</w:t></w:r>'

    def p(text: str = "", style: str = "", runs: str | None = None) -> str:
        ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
        return f"<w:p>{ppr}{runs if runs is not None else r(text)}</w:p>"

    def row(cells, head=False):
        b = "<w:rPr><w:b/></w:rPr>" if head else ""
        return "<w:tr>" + "".join(
            f'<w:tc><w:tcPr><w:tcW w:w="3000" w:type="dxa"/></w:tcPr>'
            f"<w:p>{r(c, b)}</w:p></w:tc>" for c in cells) + "</w:tr>"
    rows = [("Decade", "Mean extent (million km\u00b2)",
             "Lowest year (million km\u00b2)"),
            ("1980s", "7.21", "6.70"), ("1990s", "6.66", "6.08"),
            ("2000s", "5.65", "4.27"), ("2010s", "4.65", "3.57"),
            ("2020 to 2024", "4.49", "3.92")]
    edge_ = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" '
                    f'w:color="999999"/>' for s in (
                        "top", "left", "bottom", "right", "insideH",
                        "insideV"))
    table = ('<w:tbl><w:tblPr><w:tblW w:w="9000" w:type="dxa"/>'
             f"<w:tblBorders>{edge_}</w:tblBorders></w:tblPr><w:tblGrid>"
             + '<w:gridCol w:w="3000"/>' * 3 + "</w:tblGrid>"
             + row(rows[0], True) + "".join(row(x) for x in rows[1:])
             + "</w:tbl>")
    summary = (r("The September minimum in 2024 was 4.35 million square "
                 "kilometres")
               + '<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr>'
                 '<w:footnoteReference w:id="1"/></w:r>'
               + r(", within the range of ")
               + '<w:commentRangeStart w:id="0"/>'
               + r("the last fifteen years")
               + '<w:commentRangeEnd w:id="0"/>'
               + '<w:r><w:commentReference w:id="0"/></w:r>' + r("."))
    tracked = (r("The table gives the mean of each decade. ")
               + '<w:ins w:id="7" w:author="Sam" '
                 'w:date="2026-11-10T10:00:00Z">'
               + r("Each decade had less September ice than the decade "
                   "before.") + "</w:ins>")
    doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           f"<w:document {ns}><w:body>"
           + p("Melt season report", "Title")
           + p("Arctic sea ice, September 2024", "Subtitle")
           + p("Summary", "Heading1") + p(runs=summary)
           + p("September extent by decade", "Heading1") + table
           + p(runs=tracked) + p("Next steps", "Heading1")
           + p("Add the 2025 minimum when the Sea Ice Index publishes it, "
               "and compare each decade with the model runs.")
           + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar '
             'w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
             'w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>'
             "</w:body></w:document>")

    def style(sid, name, size, bold=False, color=""):
        rpr = (f'<w:sz w:val="{size}"/>' + ("<w:b/>" if bold else "")
               + (f'<w:color w:val="{color}"/>' if color else ""))
        return (f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name '
                f'w:val="{name}"/><w:basedOn w:val="Normal"/><w:next '
                f'w:val="Normal"/><w:pPr><w:spacing w:before="240" '
                f'w:after="120"/></w:pPr><w:rPr>{rpr}</w:rPr></w:style>')
    styles = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              f"<w:styles {ns}>"
              '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
              '<w:name w:val="Normal"/><w:rPr><w:sz w:val="22"/></w:rPr>'
              "</w:style>" + style("Title", "Title", 56)
              + style("Subtitle", "Subtitle", 28, color="5A5A5A")
              + style("Heading1", "heading 1", 32, True, "1F3864")
              + "</w:styles>")
    foot = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:footnotes {ns}><w:footnote w:id="1"><w:p>'
            + r(" NSIDC Sea Ice Index, version 4, monthly mean extent.")
            + "</w:p></w:footnote></w:footnotes>")
    comments = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                f'<w:comments {ns}><w:comment w:id="0" w:author="Sam" '
                'w:date="2026-11-10T10:05:00Z" w:initials="S"><w:p>'
                + r("Give the range: 3.57 to 5.22.")
                + "</w:p></w:comment></w:comments>")
    pk = "http://schemas.openxmlformats.org/package/2006"
    od = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    wml = "application/vnd.openxmlformats-officedocument.wordprocessingml"
    ct = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          f'<Types xmlns="{pk}/content-types">'
          '<Default Extension="rels" ContentType="application/'
          'vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          f'<Override PartName="/word/document.xml" ContentType="{wml}'
          '.document.main+xml"/>'
          f'<Override PartName="/word/styles.xml" ContentType="{wml}'
          '.styles+xml"/>'
          f'<Override PartName="/word/footnotes.xml" ContentType="{wml}'
          '.footnotes+xml"/>'
          f'<Override PartName="/word/comments.xml" ContentType="{wml}'
          '.comments+xml"/></Types>')

    def rels(pairs):
        return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                f'<Relationships xmlns="{pk}/relationships">' + "".join(
                    f'<Relationship Id="rId{i}" Type="{od}/{t}" '
                    f'Target="{to}"/>' for i, (t, to) in enumerate(pairs, 1))
                + "</Relationships>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels([("officeDocument",
                                          "word/document.xml")]))
        z.writestr("word/document.xml", doc)
        z.writestr("word/_rels/document.xml.rels", rels([
            ("styles", "styles.xml"), ("footnotes", "footnotes.xml"),
            ("comments", "comments.xml")]))
        z.writestr("word/styles.xml", styles)
        z.writestr("word/footnotes.xml", foot)
        z.writestr("word/comments.xml", comments)
    return buf.getvalue()


def uri(png: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(png).decode()


def pictures() -> dict[str, bytes]:
    """Every picture the project and the players use, drawn once."""
    a = "Arctic sea ice extent each September, 1979\u2013"
    return {
        "september-extent.png": chart("line", LIGHT),
        "decade-means.png": chart("decades", LIGHT),
        "extent-anomaly.png": chart("anomaly", LIGHT),
        # the linked picture, before and after it is drawn again
        "old.png": chart("line", DARK, 2019, title=a + "2019",
                         size=(11.4, 5)),
        "new.png": chart("line", DARK, 2024, True, title=a + "2024",
                         size=(11.4, 5)),
        "dark-line.png": chart("line", DARK),
        "dark-decades.png": chart("decades", DARK),
        "wide-decades.png": chart("decades", DARK, size=(11, 5)),
        "warming.png": warming(),
    }


def txt(x, y, w, text, size=3.4, **kw) -> dict:
    # bg 0: no panel behind the words, as a new text box has none
    a = {"k": "text", "x": x, "y": y, "w": w, "text": text, "size": size,
         "bg": 0}
    a.update(kw)
    return a


def pic(src: str, x, y, w, h, **kw) -> dict:
    a = {"k": "image", "x": x, "y": y, "w": w, "h": h, "src": src}
    a.update(kw)
    return a


def slide(*annots, **kw) -> dict:
    s = {"layout": "blank", "panes": [], "annots": list(annots)}
    s.update(kw)
    return s


HEAD = "#12355b"
WHITE = {"c": {"page": "#ffffff", "heading": HEAD}}
#: the logbook Field notes, a paragraph style and its words at a time
FIELD_NOTES = [
    ("title", "Field notes"),
    ("subtitle", "September sea ice, 1979 to 2024"),
    ("h1", "Why September"),
    ("", "Arctic sea ice is at its smallest each September, at the end of "
         "the summer melt. The satellite record of its extent starts in "
         "1979, and the September minimum is the number most studies "
         "follow, because it shows how much ice survives the summer."),
    ("", "Extent counts every grid cell with at least 15% ice cover. It is "
         "not the same as area, which counts only the ice itself, or "
         "volume, which also needs the thickness. These notes use extent, "
         "as the Sea Ice Index publishes it."),
    ("h1", "What the record shows"),
    ("", "In 2024 the September extent was 4.35 million square kilometres, "
         "38% less than in 1979. The lowest year on record is still 2012, "
         "at 3.57 million square kilometres, and 2020 is second at 3.92."),
    ("", "The decline is not steady: a low year is often followed by a "
         "partial recovery, so a trend needs a decade or more of Septembers "
         "before it says anything. The mean of each decade has fallen "
         "every time: 7.21 in the 1980s, 6.66 in the 1990s, 5.65 in the "
         "2000s and 4.65 in the 2010s."),
    ("", "The largest single drop was from 2006 to 2007, when the extent "
         "fell from 5.86 to 4.27 million square kilometres. The years after "
         "2007 never returned to the values of the 1980s and 1990s."),
    ("h1", "What drives the loss"),
    ("", "Warmer summers melt more ice, and thinner ice breaks up sooner. "
         "Open water absorbs more of the sun than ice does, so a summer "
         "with less ice warms the ocean and leaves less ice to start the "
         "next winter."),
    ("", "Winds and ocean currents move the ice as well. Some of the "
         "year-to-year change comes from the summer weather alone: a "
         "cloudy, stormy August can keep more ice than a clear, calm one."),
    ("h1", "Next steps"),
    ("", "Compare the satellite record with the models, and check how much "
         "of the year-to-year change comes from the summer weather. Plot "
         "each decade on one chart, and add the 2025 minimum when it is "
         "published."),
    ("", "Ask the modelling group which runs to compare with, and read the "
         "reviews on the reading list before the next meeting."),
]
BIB = """@article{stroeve2012,
  author = {Stroeve, Julienne C. and Serreze, Mark C. and \
Holland, Marika M. and Kay, Jennifer E. and Malanik, James and \
Barrett, Andrew P.},
  title = {The Arctic's rapidly shrinking sea ice cover: a research synthesis},
  journal = {Climatic Change},
  volume = {110},
  pages = {1005--1027},
  year = {2012}
}

@article{notz2016,
  author = {Notz, Dirk and Stroeve, Julienne},
  title = {Observed Arctic sea-ice loss directly follows anthropogenic CO2 emission},
  journal = {Science},
  volume = {354},
  pages = {747--750},
  year = {2016}
}

@article{serreze2015,
  author = {Serreze, Mark C. and Stroeve, Julienne},
  title = {Arctic sea ice trends, variability and implications for \
seasonal ice forecasting},
  journal = {Philosophical Transactions of the Royal Society A},
  volume = {373},
  year = {2015}
}
"""


def logbook(name: str = "Field notes") -> dict:
    """A logbook holding FIELD_NOTES, as typing them would leave it."""
    tag = {"title": '<p data-st="title">', "subtitle": '<p data-st="subtitle">',
           "h1": '<p data-st="h1">', "": "<p>"}
    html = "".join(tag[st] + t + "</p>" for st, t in FIELD_NOTES)
    box = {"k": "text", "flow": 1, "x": 12.095238095238095,
           "y": 8.552188552188552, "w": 75.80952380952381, "h": 0,
           "fh": 82.8956228956229, "size": 1.31, "bg": 0, "lock": "pos",
           "text": "", "lh": 1.3, "paft": 0.55, "name": "Running text"}
    return {"name": name, "kind": "logbook", "page": "a4p",
            "slides": [slide(box)],
            "flow": {"k": "text", "text": "\n".join(t for _s, t in FIELD_NOTES),
                     "html": html},
            "foot": {"text": "{n}", "size": 1.15, "align": "center"},
            "tokens": {"c": {"page": "#ffffff"}}}


def sea_ice_talk(p: dict[str, str]) -> dict:
    """The project's talk: a title slide, two charts and what comes next."""
    def cap(of, words):
        return txt(6, 80, 52, words, 2.6, capOf=of, color="#4a5d70")
    return {"name": "Sea ice talk", "tokens": WHITE, "slides": [
        slide(txt(8, 32, 84, "Arctic sea ice in September", 6.4, b=1,
                  color=HEAD),
              txt(8, 54, 84, "Forty-six years of satellite records", 3.6,
                  color="#4a5d70")),
        slide(txt(6, 6, 88, "Sea ice is shrinking", 5.2, b=1, color=HEAD),
              pic(p["september-extent.png"], 6, 21, 52, 52, pf="fimg1",
                  cap="cext", lbl="fig:extent", oid="oext"),
              cap("cext", "Figure {fig}. Arctic sea ice extent each "
                  "September, 1979\u20132024."),
              txt(63, 30, 31, "38% less September ice in 2024 than in 1979",
                  3.8, b=1, color="#1f6fb5")),
        slide(txt(6, 6, 88, "Each decade, less ice", 5.2, b=1, color=HEAD),
              pic(p["decade-means.png"], 6, 21, 52, 52, pf="fimg2",
                  cap="cdec", lbl="fig:decades", oid="odec"),
              cap("cdec", "Figure {fig}. The mean September extent of "
                  "each decade.")),
        slide(txt(6, 6, 88, "What comes next", 5.2, b=1, color=HEAD),
              txt(6, 26, 80, "Each tonne of CO2 emitted goes with about 3 "
                  "square metres less September sea ice.", 3.6,
                  color="#1b2733"))]}


def layered(p: dict[str, str]) -> dict:
    """One slide of the talk with seven objects, a red label half under
    the chart (the first is the back one)."""
    def label(x, y, w, words, fill, ink):
        # a shape with words, so the slide is named by its title
        return txt(x, y, w, words, 2.4, shape="rect", fh=6, fill=1,
                   fillc=fill, bdc="none", color=ink, align="center")
    return {"name": "Sea ice talk", "tokens": WHITE, "slides": [slide(
        label(42, 74, 22, "4.35 million km\u00b2 in 2024", "#d9534f",
              "#ffffff"),
        {"k": "rect", "x": 4, "y": 23, "w": 50, "h": 63, "fill": 1,
         "fillc": "#eaf2fb", "color": "#c9d9ea", "name": "Chart panel"},
        pic(p["september-extent.png"], 6, 26, 46, 55, name="Sea-ice chart"),
        txt(6, 5, 80, "Sea ice is shrinking", 5.0, b=1, color=HEAD),
        txt(6, 14, 80, "Arctic sea ice each September, 1979\u20132024",
            2.8, color="#4a5d70"),
        txt(62, 28, 32, "38% less September ice in 2024 than in 1979", 3.4,
            b=1, color="#1f6fb5"),
        label(66, 52, 24, "To do: check the 2024 figure", "#f0a830",
              "#1b2733"))]}


def warming() -> bytes:
    """How fast the Arctic warms against the world, in the dark look."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    look = DARK
    fig, ax = plt.subplots(figsize=(7, 5))
    fig.patch.set_facecolor(look["bg"])
    ax.set_facecolor(look["bg"])
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(look["axis"])
    ax.tick_params(colors=look["ink"], labelsize=12)
    ax.grid(axis="y", color=look["grid"], lw=0.8)
    ax.set_axisbelow(True)
    ax.bar(["Arctic", "World"], [0.73, 0.19], color=look["line"], width=0.6)
    ax.set_title("Warming per decade since 1979, \u00b0C", color=look["ink"],
                 fontsize=14, pad=12)
    fig.tight_layout()
    return _png(fig)


DARK_DECK = {"c": {"page": "#0b1622", "ink": "#e6edf3", "heading": "#ffffff"}}


def two_layouts(p: dict[str, str]) -> dict:
    """Two slides laid out differently: the second is to take the first's
    layout."""
    return {"name": "Arctic talk", "tokens": DARK_DECK, "slides": [
        slide(txt(6, 7, 60, "Sea ice is shrinking", 4.6, b=1),
              pic(p["dark-line.png"], 6, 22, 56, 62),
              txt(68, 36, 26, "September ice was 38% smaller in 2024 than "
                  "in 1979.", 3.0)),
        slide(txt(6, 80, 60, "The Arctic warms fastest", 4.6, b=1),
              txt(6, 12, 40, "Since 1979 the Arctic has warmed nearly four "
                  "times as fast as the world.", 3.0),
              pic(p["warming.png"], 52, 8, 42, 60))]}


def board(p: dict[str, str]) -> dict:
    def note(x, y, words, fill="#f6d27a"):
        return {"k": "text", "x": x, "y": y, "w": 22, "h": 14, "bg": 1,
                "bgc": fill, "text": words, "size": 2.8, "color": "#1b2733",
                "pad": 1.2}
    return {"name": "Ideas board", "kind": "starboard", "tokens": WHITE,
            "slides": [slide(
                txt(4, 4, 60, "Why is September ice shrinking?", 5.0, b=1,
                    color=HEAD),
                pic(p["extent-anomaly.png"], 4, 22, 46, 46, pf="fimg3"),
                note(56, 22, "Warmer summers melt more ice"),
                note(80, 22, "Thinner ice breaks up sooner", "#a8d5ba"),
                note(56, 46, "Open water absorbs more sun", "#9fc5f0"),
                note(80, 46, "Models: first ice-free September?", "#f2b8a2"),
                note(-30, 30, "Ask: data from 1950s ships?", "#e3d5f5"),
                note(112, 70, "Talk to the modelling group"),
                txt(-30, 70, 30, "Reading list", 4.0, b=1, color=HEAD),
                note(-30, 82, "Stroeve et al. 2012", "#ffffff"),
                note(112, 10, "Plot each decade on one chart", "#a8d5ba"))]}


def notes_page() -> dict:
    def card(i, title, text="", **kw):
        c = {"id": f"n{i}", "title": title, "made": 1765900000000 + i,
             "at": 1765900000000 + i}
        if "items" in kw:
            c["items"] = [{"id": f"n{i}i{k}", "t": t, **({"c": 1} if d
                                                         else {})}
                          for k, (t, d) in enumerate(kw.pop("items"))]
        else:
            c["text"] = text
        c.update(kw)
        return c
    return {"name": "Sea ice notes", "kind": "notes", "slides": [slide()],
            "labels": ["Talk", "Paper"], "cards": [
                card(1, "Opening line", "September sea ice in 2024 covered "
                     "4.35 million square km, 38% less than in 1979.",
                     color="yellow", labels=["Talk"], pin=1),
                card(2, "Before the talk", items=[
                    ("Check the 2024 figure", True),
                    ("Add the trend line", False),
                    ("Send slides to Sam", False)], color="green",
                     labels=["Talk"]),
                card(3, "Reviewer 2", "Asks for the September numbers by "
                     "decade, and where the 15% cover comes from.",
                     color="red", labels=["Paper"]),
                card(4, "Why September", "The minimum shows how much ice "
                     "survives the summer.", color="blue",
                     labels=["Paper"]),
                card(5, "Lowest years", "2012: 3.57. 2020: 3.92. "
                     "2019: 4.36.", color="purple", labels=["Talk"]),
                card(6, "Read", "Stroeve et al. 2012; Notz and Stroeve "
                     "2016.", due=date.today().isoformat()),
            ]}


def project(talk="Sea ice talk", notes="Field notes",
            star="Ideas board") -> dict:
    return {"name": "Sea ice study", "kind": "binder", "slides": [],
            "members": [{"deck": talk, "own": 1, "loc": "talks"},
                        {"deck": notes, "own": 1, "loc": "notes"},
                        {"deck": star, "own": 1, "loc": "notes"}],
            "at": talk, "play": "one", "dirs": ["images", "talks", "notes"]}


def project_files(raw: dict[str, bytes]) -> list[dict]:
    files = []
    for i, name in enumerate(("september-extent.png", "decade-means.png",
                              "extent-anomaly.png"), 1):
        files.append({"id": f"fimg{i}", "path": f"images/{name}",
                      "type": "image/png", "w": 900, "h": 540,
                      "size": len(raw[name]), "data": uri(raw[name])})
    files.append({"id": "fbib1", "path": "references.bib",
                  "type": "text/x-bibtex", "text": BIB})
    return files


def study(raw: dict[str, bytes]) -> list[dict]:
    """The project Sea ice study with its talk, logbook and starboard."""
    p = {k: uri(v) for k, v in raw.items()}
    proj = project()
    proj["files"] = project_files(raw)
    return [sea_ice_talk(p), logbook(), board(p), proj]


# ------------------------------------------------------------ a session
class Run:
    """What every player needs: the web app built and served, the
    project's pictures and files on disk, a browser per player."""

    def __init__(self, tmp: Path) -> None:
        from junoview.web import build_web

        self.tmp = tmp
        site = tmp / "site"
        build_web(site)
        self.srv, self.url = serve(site)
        self.raw = pictures()
        self.files = tmp / "files"
        self.files.mkdir()
        for name, data in self.raw.items():
            (self.files / name).write_bytes(data)
        (self.files / "Melt season report.docx").write_bytes(word_file())
        self.b: Edge | None = None

    def fresh(self, decks: list[dict] | None = None, init: str = "") -> Tab:
        """A new browser on the web app's Home, `decks` in its library
        (init: a script of the player's own, run before the page's)."""
        self.close()
        self.b = Edge(init)
        t = self.b.tab
        t.send("Page.navigate", url=self.url)
        t.wait("document.readyState==='complete'", 60)
        t.wait("window.SemApp&&SemApp.deckLoad", 60)
        time.sleep(1.0)
        if decks:
            self.load(t, decks)
        return t

    @staticmethod
    def load(t: Tab, decks: list[dict], open_: bool = False) -> None:
        """Put decks in the library, as opening their file does (open_:
        and open it: a project opens on its files)."""
        t.js("SemApp.deckLoad(); 1")
        t.wait("typeof window.SemDeckImport==='function'"
               "&&typeof SemApp.deckChoose==='function'", 60)
        time.sleep(0.5)
        text = json.dumps({"junoview": 1, "presentations": decks})
        got = t.js(f"SemDeckImport({json.dumps(text)},{json.dumps(not open_)})")
        if not got:
            raise RuntimeError("the library did not take the decks")
        time.sleep(1.5)

    def close(self) -> None:
        if self.b:
            self.b.close()
            self.b = None

    def stop(self) -> None:
        self.close()
        self.srv.shutdown()


def home_row(t: Tab, name: str) -> str:
    """A JS expression for the row of a file on Home (its thumbnail holds
    words too, so the row is found by its name alone)."""
    return ("Array.from(document.querySelectorAll('.recent-i')).filter("
            "function(e){var n=e.querySelector('.recent-nm');"
            "return e.getBoundingClientRect().width>0&&n&&"
            f"n.textContent.trim()==={json.dumps(name)}}})[0]")


def open_from_home(t: Tab, side: str, name: str) -> None:
    home(t, side)
    r = t.rect(home_row(t, name))
    t.click_at(r[0] + r[2] / 2, r[1] + r[3] / 2)
    t.wait(f"SemApp.deckState()&&SemApp.deckState().name==={json.dumps(name)}")
    time.sleep(2.5)


def home(t: Tab, side: str) -> None:
    """Home, with one door pressed (folder, pres, log, star, notes)."""
    t.js("var h=document.querySelector('#tab-home,.top-home,[data-home]');"
         "SemApp.goHome?SemApp.goHome():(h&&h.click()); 1")
    t.wait("document.querySelector('#welcome-side-folder')"
           ".getBoundingClientRect().width>0", 20)
    t.click(f"#welcome-side-{side}")
    time.sleep(0.8)


PLAYERS: dict[str, object] = {}


def player(fn):
    """A function that takes one player's stills: (run, Player)."""
    PLAYERS[fn.__name__.removeprefix("p_")] = fn
    return fn


def files_pane(t: Tab) -> None:
    """The project's files beside the page, brought up by their tab."""
    t.click('.pane-tab[data-pane="filespane"]')
    time.sleep(1.5)


# ---------------------------------------------------------- the players
@player
def p_tree(run: Run, pl: Player) -> None:
    t = run.fresh(study(run.raw))
    home(t, "folder")
    pl.still(t, 1, [150, 268, 1020], t.rect("#welcome-newfolder"))
    t.click("#welcome-folders .recent-i", "Sea ice study")
    time.sleep(3)
    # File control's own buttons: a new file of each kind
    pl.still(t, 2, [0, 0, 880], t.rect(t.find("#edit-tools button",
                                              "Logbook")))
    r = t.text_rect("Field notes", ".fdp-files")
    t.click_at(r[0] + r[2] / 2, r[1] + r[3] / 2, count=2)
    t.wait("SemApp.deckState().name==='Field notes'")
    time.sleep(2)
    files_pane(t)
    row = t.rect(t.find("#pjt [role=treeitem],#pjt-list [role=treeitem]",
                        "Field notes"))
    pl.still(t, 3, [0, 0, 760], row, park=None)


def open_project(t: Tab, name: str = "Sea ice study") -> None:
    """Home › Projects, then the project's row: File control opens."""
    home(t, "folder")
    t.click("#welcome-folders .recent-i", name)
    time.sleep(3)


def row_in_view(t: Tab, name: str) -> None:
    """Scroll File control so a file's row is above the preview, which
    stands on the foot of the page."""
    t.js("(function(){var r=Array.from(document.querySelectorAll("
         "'.fdp-files :is(.ct-row,.pjt-row)')).filter(function(e){"
         f"return e.textContent.indexOf({json.dumps(name)})>=0}})[0];"
         "if(r)r.scrollIntoView({block:'nearest'})})(); 1")
    time.sleep(0.3)


def open_file(t: Tab, name: str, deck: bool = True) -> None:
    """Double-click a file's name in File control (deck: the file is a
    presentation, logbook or board, which then is the one in hand)."""
    row_in_view(t, name)
    r = t.text_rect(name, ".fdp-files")
    t.click_at(r[0] + r[2] / 2, r[1] + r[3] / 2, count=2)
    if deck:
        t.wait(f"SemApp.deckState().name==={json.dumps(name)}")
    time.sleep(2)
    # the file opens on the first click, and the second lands on the
    # slide that opened under the pointer: its Insert pop-up
    t.key("Escape")
    time.sleep(0.3)


def name_ring(t: Tab, name: str, scope: str = ".fdp-files") -> list[float]:
    """A file's icon and name in File control, for a ring."""
    row_in_view(t, name)
    x, y, w, h = t.text_rect(name, scope)
    return [x - 28, y - 6, w + 36, h + 12]


def caret_after(t: Tab, words: str, scope: str = ".lb-live",
                end: bool = True) -> None:
    """Put the text caret just after some words of the page (end: at the
    end of their line)."""
    r = t.text_rect(words, scope)
    t.click_at(r[0] + r[2] - 1, r[1] + r[3] / 2)
    if end:
        t.key("End")
    else:
        # a click lands either side of the last letter
        t.js("(function(){var s=getSelection(),r=document.createRange(),"
             f"n={json.dumps(words)},w=document.createTreeWalker("
             f"document.querySelector({json.dumps(scope)}),"
             "NodeFilter.SHOW_TEXT),x;while((x=w.nextNode())){"
             "var i=x.textContent.indexOf(n);if(i>=0){"
             "r.setStart(x,i+n.length);r.collapse(true);"
             "s.removeAllRanges();s.addRange(r);return}}})(); 1")


@player
def p_reuse(run: Run, pl: Player) -> None:
    t = run.fresh(study(run.raw))
    open_project(t)
    open_file(t, "Field notes")
    t.click("#rbn-tab-images")
    caret_after(t, "ice survives the summer.")
    pl.still(t, 1, [0, 0, 1000], t.rect("#et-pimage"))
    t.click("#et-pimage")
    time.sleep(1.2)
    tile = t.find(".pjt-tile", "september-extent.png")
    pl.still(t, 2, [140, 120, 1050], t.rect(tile))
    t.click(".pjt-tile", "september-extent.png")
    time.sleep(3)
    t.click("#sht-contents")
    time.sleep(2)
    pl.still(t, 3, [80, 120, 1180], name_ring(t, "All images"))
    open_file(t, "All images", deck=False)
    refresh = ("Array.from(document.querySelectorAll('button')).filter("
               "function(b){var r=b.parentElement.parentElement;"
               "return b.textContent.trim()==='Refresh'&&r.textContent"
               ".indexOf('september-extent.png')>=0})[0]")
    pl.still(t, 4, [200, 60, 1110], t.rect(refresh))


@player
def p_refs(run: Run, pl: Player) -> None:
    t = run.fresh(study(run.raw))
    open_project(t)
    open_file(t, "Sea ice talk")
    t.js("SemApp.deckGo(3); 1")
    time.sleep(1.5)
    r = t.text_rect("September sea ice.", "#deck")
    t.click_at(r[0] + r[2] / 2, r[1] + r[3] / 2)
    t.click("#sht-contents")
    time.sleep(2)
    pl.still(t, 1, [80, 120, 1180], name_ring(t, "references.bib"))
    open_file(t, "references.bib", deck=False)
    pl.still(t, 2, [200, 120, 1110], t.rect(t.find("button", "Cite")))
    t.click("button", "Cite")
    time.sleep(2)
    t.click("#sht-contents")
    time.sleep(1)
    open_file(t, "Field notes")
    caret_after(t, "ice survives the summer.")
    t.type(" See ")
    t.click("#rbn-tab-lbrefs")
    time.sleep(0.6)
    t.click("#lb-ref")
    time.sleep(1.2)
    pl.still(t, 3, [230, 100, 880], t.rect(t.find(".ref-dlg-row",
                                                   "Figure 1")))
    t.click(".ref-dlg-row", "Figure 1")
    time.sleep(1.5)
    t.key("Escape")
    # the reference's words are drawn by the page, not held as text
    pl.still(t, 4, [400, 200, 900], t.rect(".lb-live .lb-ref"))


FOOTNOTE = "NSIDC Sea Ice Index, version 4: the September monthly mean extent."
TABLE = ["Decade", "Mean extent (million km\u00b2)", "Lowest (million km\u00b2)",
         "1980s", "7.21", "6.70", "1990s", "6.66", "6.08",
         "2000s", "5.65", "4.27", "2010s", "4.65", "3.57"]


@player
def p_notes(run: Run, pl: Player) -> None:
    t = run.fresh(study(run.raw))
    open_project(t)
    open_file(t, "Field notes")
    t.click("#rbn-tab-lbrefs")
    time.sleep(0.5)
    caret_after(t, "extent starts in 1979", end=False)
    pl.still(t, 1, [180, 0, 1140], t.rect("#lb-fn"))
    t.click("#lb-fn")
    time.sleep(0.8)
    t.type(FOOTNOTE)
    time.sleep(0.8)
    x, y, w, h = t.text_rect(FOOTNOTE, ".lb-live .lb-fnarea")
    pl.still(t, 2, [380, y - 330, 800], [x - 12, y - 4, w + 16, h + 8])
    caret_after(t, "3.92.", end=False)
    t.click("#rbn-tab-images")
    time.sleep(0.5)
    t.click("#lb-tbl")
    time.sleep(0.8)
    one = t.rect('#lb-tbl-menu .lb-tblg-c[data-r="1"][data-c="1"]')
    cell = t.rect('#lb-tbl-menu .lb-tblg-c[data-r="5"][data-c="3"]')
    t.move(cell[0] + cell[2] / 2, cell[1] + cell[3] / 2)
    time.sleep(0.5)
    lab = t.rect("#lb-tbl-menu .lb-tblg-lab")
    pl.still(t, 3, [0, 0, 1100],
             [one[0], lab[1], max(cell[0] + cell[2], lab[0] + lab[2])
              - one[0], cell[1] + cell[3] - lab[1]], park=None)
    t.click('#lb-tbl-menu .lb-tblg-c[data-r="5"][data-c="3"]')
    time.sleep(1)
    for i, c in enumerate(TABLE):
        t.send("Input.insertText", text=c)
        if i < len(TABLE) - 1:
            t.key("Tab")
    time.sleep(0.8)
    caret_after(t, "1980s and 1990s.", end=False)
    t.click("#rbn-tab-lbrefs")
    time.sleep(0.5)
    t.click("#lb-cite")
    time.sleep(1.2)
    pick = t.find("#lb-cite-menu [role=option],button,[role=option],div",
                  "Stroeve et al. 2012")
    pl.still(t, 4, [150, 40, 980], t.rect(pick))
    t.click("button,[role=option],div", "Stroeve et al. 2012")
    time.sleep(1)
    t.click("#lb-bib")
    time.sleep(1.5)
    pl.still(t, 5, [0, 0, 1320], t.rect("#lb-bib"))


def union(*rs: list[float]) -> list[float]:
    """The box round several boxes."""
    x0 = min(r[0] for r in rs)
    y0 = min(r[1] for r in rs)
    x1 = max(r[0] + r[2] for r in rs)
    y1 = max(r[1] + r[3] for r in rs)
    return [x0, y0, x1 - x0, y1 - y0]


def paste_picture(t: Tab, data: bytes) -> None:
    """Paste a PNG where the caret is, as Ctrl+V with a copied chart
    does."""
    b64 = base64.b64encode(data).decode()
    t.js("(function(b){var s=atob(b),u=new Uint8Array(s.length);"
         "for(var i=0;i<s.length;i++)u[i]=s.charCodeAt(i);"
         "var f=new File([u],'image.png',{type:'image/png'}),"
         "d=new DataTransfer();d.items.add(f);"
         "(document.activeElement||document.body).dispatchEvent("
         "new ClipboardEvent('paste',{clipboardData:d,bubbles:true,"
         f"cancelable:true}}))}})({json.dumps(b64)}); 1")
    time.sleep(2.5)


BIG_PICTURE = ("Array.from(document.querySelectorAll('img')).filter("
               "function(i){return i.getBoundingClientRect().width>150})[0]")


@player
def p_pages(run: Run, pl: Player) -> None:
    t = run.fresh(study(run.raw))
    home(t, "log")
    pl.still(t, 1, [150, 268, 1020], t.rect("#welcome-newlog"))
    open_project(t)
    open_file(t, "Field notes")
    caret_after(t, "Field notes", end=True)
    styles = union(t.rect('.lb-st[data-st="title"]'),
                   t.rect('.lb-st[data-st="h1"]'))
    pl.still(t, 2, [0, 0, 1000], styles)
    caret_after(t, "1980s and 1990s.", end=False)
    paste_picture(t, run.raw["september-extent.png"])
    t.wheel(700, 500, 400)
    time.sleep(1)
    pic = t.rect(BIG_PICTURE)
    pl.still(t, 3, [340, pic[1] - 170, 800], pic)
    t.wheel(700, 500, 500)
    time.sleep(1)
    head = t.text_rect("Next steps", ".deck-stagewrap")
    pl.still(t, 4, [200, head[1] - 360, 1100],
             [head[0] - 6, head[1] - 4, head[2] + 12, head[3] + 8])


@player
def p_docx(run: Run, pl: Player) -> None:
    t = run.fresh(study(run.raw))
    home(t, "log")
    pl.still(t, 1, [150, 268, 1020], t.rect("#welcome-import"))
    t.file("Melt season report.docx",
           (run.files / "Melt season report.docx").read_bytes())
    t.click("#welcome-import")
    time.sleep(0.8)
    pl.still(t, 2, [150, 268, 900],
             t.rect(t.find("button", "Open a Word file")))
    t.click("button", "Open a Word file")
    t.wait("SemApp.deckState().name==='Melt season report'")
    time.sleep(2)
    t.click(".cmt-pin")
    time.sleep(1.5)
    pl.still(t, 3, [340, 120, 980], t.rect(".cmt-pin"))
    t.click("#dc-file")
    time.sleep(1)
    pl.still(t, 4, [0, 30, 800], t.rect("#mi-docx"))


FOUR_NOTES = ("Warmer summers melt more ice", "Thinner ice breaks up sooner",
              "Open water absorbs more sun",
              "Models: first ice-free September?")


def notes_box(t: Tab) -> list[float]:
    """The four coloured notes in the middle of Ideas board."""
    rs = []
    for words in FOUR_NOTES:
        expr = ("Array.from(document.querySelectorAll('.an-tx')).filter("
                "function(e){return e.getBoundingClientRect().width>0&&"
                f"e.textContent.trim()==={json.dumps(words)}}})[0]"
                ".closest('.an-item')")
        rs.append(t.rect(expr))
    return union(*rs)


def zoom_on(t: Tab, box: list[float], clicks: int) -> None:
    """Ctrl+scroll over the middle of a box, a click of the wheel at a
    time."""
    for _ in range(clicks):
        t.wheel(box[0] + box[2] / 2, box[1] + box[3] / 2, -200, mods=2)
    time.sleep(1)


@player
def p_board(run: Run, pl: Player) -> None:
    t = run.fresh(study(run.raw))
    home(t, "star")
    pl.still(t, 1, [150, 268, 1020], t.rect("#welcome-newstar"))
    open_from_home(t, "star", "Ideas board")
    t.click("#sb-fit")
    time.sleep(1.5)
    pl.still(t, 2, [0, 0, 1320], t.rect("#sb-fit"))
    zoom_on(t, notes_box(t), 5)
    pl.still(t, 3, [0, 0, 1320], notes_box(t))
    t.click("#sb-start-go")
    time.sleep(1.5)
    pl.still(t, 4, [0, 0, 1320], t.rect("#sb-start-go"))


@player
def p_show(run: Run, pl: Player) -> None:
    t = run.fresh(study(run.raw))
    open_from_home(t, "star", "Ideas board")
    t.click("#sb-fit")
    time.sleep(1.5)
    zoom_on(t, notes_box(t), 6)
    pl.still(t, 1, [0, 0, 1320], t.rect("#sb-start-set"))
    t.click("#sb-start-set")
    time.sleep(1)
    pl.still(t, 2, [0, 0, 1320], t.rect("#dc-play"))
    t.click("#dc-play")
    time.sleep(2.5)
    for _ in range(6):
        t.wheel(W / 2, H / 2, 200, mods=2)
    time.sleep(1.5)
    pl.still(t, 3, [0, 0, 1320])


def choose(t: Tab, name: str) -> None:
    """Open a file of the library by its name (one not on Home's list:
    Home lists the files opened lately and those in projects)."""
    t.js(f"SemApp.deckChoose({json.dumps(name)}); 1")
    t.wait(f"SemApp.deckState()&&SemApp.deckState().name==={json.dumps(name)}")
    time.sleep(2.5)


def click_middle(t: Tab, r: list[float], count: int = 1) -> None:
    t.click_at(r[0] + r[2] / 2, r[1] + r[3] / 2, count)


def ribbon_button(t: Tab, words: str) -> str:
    """A JS expression for a ribbon button by its words."""
    return t.find("#edit-tools button, .rbn button", words)


@player
def p_jot(run: Run, pl: Player) -> None:
    t = run.fresh(study(run.raw) + [notes_page()])
    home(t, "notes")
    pl.still(t, 1, [150, 268, 1020], t.rect("#welcome-newnotes"))
    choose(t, "Sea ice notes")
    t.click(".jn-take")
    time.sleep(0.8)
    t.type("Check the 2025 figure before Friday")
    time.sleep(0.8)
    pl.still(t, 2, [0, 0, 1320], t.rect(".jn-take.is-on"))
    t.click(".jn-take.is-on button", "Close")
    time.sleep(1)
    t.click("#rbn-tab-home")
    time.sleep(0.5)
    colour = ribbon_button(t, "Colour")
    click_middle(t, t.rect(colour))
    time.sleep(1)
    pl.still(t, 3, [0, 0, 1320], t.rect(colour))
    t.key("Escape")
    search = ("Array.from(document.querySelectorAll('input')).filter("
              "function(e){return e.placeholder==='Search notes'&&"
              "e.getBoundingClientRect().width>0})[0]")
    click_middle(t, t.rect(search))
    t.type("september")
    time.sleep(1)
    pl.still(t, 4, [0, 0, 1320], t.rect(search))


LINKED = (".annot-layer .an-item.an-text")


def linked_note(t: Tab) -> list[float]:
    """The box of the slide's note linked in (the last text box)."""
    return t.rect(f"Array.from(document.querySelectorAll('{LINKED}'))"
                  ".filter(function(e){return e.textContent.indexOf("
                  "'Opening line')===0}).pop()")


@player
def p_notein(run: Run, pl: Player) -> None:
    t = run.fresh(study(run.raw) + [notes_page()])
    open_project(t)
    open_file(t, "Sea ice talk")
    t.js("SemApp.deckGo(3); 1")
    time.sleep(1.5)
    t.click("#rbn-tab-images")
    time.sleep(0.5)
    t.click("#et-notes")
    time.sleep(1.5)
    pl.still(t, 1, [0, 0, 1320], t.rect("#et-notes"))
    link = t.find("button", "Link in")
    click_middle(t, t.rect(link))
    time.sleep(1.5)
    pl.still(t, 2, [0, 0, 1320], t.rect(link))
    t.key("Escape")
    time.sleep(0.3)
    click_middle(t, linked_note(t), 2)
    time.sleep(1.5)
    body = t.rect(".jn-ed .jn-ed-body")
    t.click_at(body[0] + body[2] - 5, body[1] + body[3] / 2)
    time.sleep(0.3)
    t.key("a", mods=2)
    t.type("The 2024 summer minimum was 4.28 million square km, "
           "the seventh lowest since 1979.")
    time.sleep(1)
    pl.still(t, 3, [0, 0, 1320], t.rect(".jn-ed"))
    t.click(".jn-ed button", "Close")
    time.sleep(1)
    t.key("Escape")
    time.sleep(1)
    pl.still(t, 4, [0, 0, 1320], linked_note(t))


def layer_row(t: Tab, words: str) -> str:
    """A JS expression for the Layers pane's row of an object."""
    return t.find(".sp-row", words)


def layer_button(t: Tab, words: str, i: int) -> list[float]:
    """The eye (0) or the lock (1) on an object's row in Layers."""
    return t.rect(f"{layer_row(t, words)}.querySelectorAll('.sp-act')[{i}]")


def wide(t: Tab, pl: Player) -> tuple[float, float]:
    """Make the window the shape of the player's stills, so a still holds
    all of it; where the pointer then waits."""
    w, h = pl.sizes[1]
    ch = round(W * h / w)
    t.send("Emulation.setDeviceMetricsOverride", width=W, height=ch,
           deviceScaleFactor=SCALE, mobile=False)
    time.sleep(1.5)
    return (W - 2, ch - 2)


@player
def p_layers(run: Run, pl: Player) -> None:
    t = run.fresh([layered({k: uri(v) for k, v in run.raw.items()})])
    park = wide(t, pl)
    choose(t, "Sea ice talk")
    t.click(".pane-tab", "Layers")
    time.sleep(1.2)
    # the tab moves over as its pane opens
    pl.still(t, 1, [0, 0, W], t.rect(t.find(".pane-tab", "Layers")), park)
    eye = layer_button(t, "Shape: To do", 0)
    click_middle(t, eye)
    time.sleep(0.8)
    pl.still(t, 2, [0, 0, W], eye, park)
    lock = layer_button(t, "Sea-ice chart", 1)
    click_middle(t, lock)
    time.sleep(0.8)
    pl.still(t, 3, [0, 0, W], lock, park)
    click_middle(t, t.rect(layer_row(t, "Shape: 4.35")))
    time.sleep(0.8)
    t.click("#rbn-tab-object")
    time.sleep(0.6)
    front = t.rect("#fmt-front")
    click_middle(t, front)
    time.sleep(1)
    pl.still(t, 4, [0, 0, W], front, park)


def thumb(t: Tab, n: int) -> list[float]:
    """Slide n's thumbnail in the rail."""
    return t.rect(t.find(".film-row", None, n - 1))


SLIDE = "#deck-stage .slide"


@player
def p_match(run: Run, pl: Player) -> None:
    t = run.fresh([two_layouts({k: uri(v) for k, v in run.raw.items()})])
    choose(t, "Arctic talk")
    click_middle(t, thumb(t, 2))
    time.sleep(1)
    # (the picked slide's thumbnail is the larger one)
    pl.still(t, 1, [0, 0, W], thumb(t, 2))
    t.click("#rbn-tab-design")
    time.sleep(0.5)
    t.click("#hm-match")
    time.sleep(1)
    pl.still(t, 2, [0, 0, W],
             t.rect(t.find("button", "Take the layout of another slide")))
    t.click("button", "Take the layout of another slide")
    time.sleep(1)
    first = thumb(t, 1)
    pl.still(t, 3, [0, 0, W], first)
    click_middle(t, first)
    time.sleep(1.5)
    pl.still(t, 4, [0, 0, W], t.rect(SLIDE))


def motion(t: Tab, on: bool) -> None:
    """Let the page move things, or hold them still (as Edge() starts)."""
    t.send("Emulation.setEmulatedMedia", features=[
        {"name": "forced-colors", "value": "none"},
        {"name": "prefers-color-scheme", "value": "dark"},
        {"name": "prefers-reduced-motion",
         "value": "no-preference" if on else "reduce"}])


@player
def p_move(run: Run, pl: Player) -> None:
    t = run.fresh([{
        "name": "Sea ice talk", "tokens": DARK_DECK, "slides": [slide(
            txt(6, 8, 50, "Sea ice is shrinking", 5.0, b=1),
            pic(uri(run.raw["dark-line.png"]), 6, 30, 36, 38),
            txt(50, 36, 44, "Every September the ice is at its smallest.",
                3.2),
            txt(50, 48, 44, "Satellites have measured it since 1979.",
                3.2))]}])
    choose(t, "Sea ice talk")
    t.click("#hm-dupslide")
    time.sleep(1.5)
    # the copy laid out again: the chart large, and two new text boxes in
    # place of the old two (an object kept from slide 1 moves in the show)
    words = [txt(6, 36, 32, "38%", 9, b=1, oid="onew1"),
             txt(6, 56, 34, "less September ice\nin 2024 than in 1979", 3.2,
                 oid="onew2")]
    t.js("(function(){var a=SemApp.deckPres().slides[1].annots;"
         "Object.assign(a[1],{x:42,y:14,w:54,h:72});"
         f"a.splice.apply(a,[2,2].concat({json.dumps(words)}));"
         "SemApp.deckGo(0);SemApp.deckGo(1);})()")
    time.sleep(1)
    # nudged there and back, so the thumbnail is drawn again too
    chart_ = "#deck-stage .an-item.an-image"
    click_middle(t, t.rect(chart_))
    time.sleep(0.5)
    t.key("ArrowRight")
    t.key("ArrowLeft")
    time.sleep(0.5)
    t.click("#rbn-tab-home")
    time.sleep(0.8)
    clip = [0, 0, W]
    pl.still(t, 1, clip, t.rect("#hm-dupslide"))
    t.key("Escape")
    t.click("#rbn-tab-present")
    time.sleep(0.8)
    t.click("button", "Slide transition")
    time.sleep(0.8)
    t.click("#trans-move")
    time.sleep(1)
    pl.still(t, 2, clip, t.rect("#trans-move"))
    # ten seconds of it, so one moment can be caught on the way
    t.click("#trans-dur", count=2)
    t.key("a", mods=2)
    t.type("10")
    t.key("Enter")
    time.sleep(0.8)
    click_middle(t, thumb(t, 1))
    time.sleep(1)
    motion(t, True)
    t.click("#dc-play")
    time.sleep(3)
    show = [0, (H - W * 9 / 16) / 2, W]
    park = (W - 2, H - 2)
    t.move(*park)
    time.sleep(3)
    t.send("Animation.enable")
    t.key("ArrowRight")
    time.sleep(3.4)
    t.send("Animation.setPlaybackRate", playbackRate=0)
    pl.still(t, 3, show, t.rect(chart_))
    t.send("Animation.setPlaybackRate", playbackRate=1)
    time.sleep(10)
    pl.still(t, 4, show, t.rect(chart_))
    motion(t, False)


def nudge(t: Tab, sel: str) -> None:
    """Click an object, and move it there and back: an edit made by hand
    has the slide's thumbnail drawn again, one made in the data does
    not. The object stays selected."""
    click_middle(t, t.rect(sel))
    time.sleep(0.5)
    t.key("ArrowRight")
    t.key("ArrowLeft")
    time.sleep(0.8)


#: The picture file itself, as a folder shows it: a step taken outside
#: Junoview, so it is drawn here and not photographed.
FILE_CARD = """<!doctype html><meta charset="utf-8"><style>
body{margin:0;background:#0f0e0b;color:#f4efe6;
font:20px "Segoe UI",sans-serif;display:flex;flex-direction:column;
gap:26px;height:100vh;box-sizing:border-box;padding:44px 60px}
div{display:flex;gap:20px;align-items:center}b{font-size:30px;
font-weight:600;display:block}i{font-style:normal;color:#b9b1a3}
u{text-decoration:none;background:#2a2722;color:#f5a94a;
border-radius:8px;padding:20px 14px;font-weight:700}
img{width:100%;border-radius:10px}</style>
<div><u>PNG</u><span><b>sea-ice-september.png</b>
<i>Saved again with the data to 2024 and a trend line</i></span></div>
<img src="SRC">"""


@player
def p_linkedpic(run: Run, pl: Player) -> None:
    t = run.fresh([{"name": "Sea ice talk", "tokens": DARK_DECK, "slides": [
        slide(txt(6, 7, 60, "Sea ice is shrinking", 4.6, b=1)),
        slide(txt(6, 7, 60, "What comes next", 4.6, b=1),
              txt(6, 26, 70, "Compare the record with the models.", 3.2)),
    ]}])
    choose(t, "Sea ice talk")
    t.file("sea-ice-september.png", run.raw["old.png"])
    t.click("#rbn-tab-images")
    time.sleep(0.5)
    t.click("#et-image")
    time.sleep(1)
    clip = [0, 0, W]
    pl.still(t, 1, clip, t.rect("#et-image"))
    t.click("button", "From computer")
    time.sleep(2.5)
    t.js("(function(){var a=SemApp.deckPres().slides[0].annots[1];"
         "a.w=88;a.x=6;a.h=a.w*16/9*5/11.4;a.y=22;"
         "SemApp.deckGo(1);SemApp.deckGo(0);})()")
    time.sleep(1)
    picture = "#deck-stage .an-item.an-image"
    nudge(t, picture)
    t.click("#rbn-tab-object")
    time.sleep(0.8)
    t.file("sea-ice-september.png", run.raw["new.png"])
    pl.still(t, 3, clip, t.rect("#fmt-imgrefresh"))
    t.click("#fmt-imgrefresh")
    time.sleep(2.5)
    pl.still(t, 4, clip, t.rect(picture))
    t.js("document.open();document.write("
         + json.dumps(FILE_CARD.replace("SRC", uri(run.raw["new.png"])))
         + ");document.close();1")
    time.sleep(1.5)
    pl.still(t, 2, clip)


@player
def p_markdown(run: Run, pl: Player) -> None:
    t = run.fresh([{"name": "Sea ice talk", "tokens": DARK_DECK, "slides": [
        slide(pic(uri(run.raw["wide-decades.png"]), 14, 46, 60, 48))]}])
    choose(t, "Sea ice talk")
    t.click("#rbn-tab-text")
    time.sleep(0.5)
    t.click("#dc-md")
    time.sleep(1)
    # the box pulled taller by its corner, to hold every line
    r = t.rect("#md-src")
    x, y = r[0] + r[2] - 4, r[1] + r[3] - 4
    t.drag(x, y, x, y + 100)
    time.sleep(0.5)
    t.click("#md-src")
    t.key("a", mods=2)
    t.type("# Sea ice is shrinking\n\nSeptember sea ice was "
           "**38% smaller** in 2024 than in 1979.")
    time.sleep(1)
    clip = [130, 60, 1060]
    pl.still(t, 1, clip, t.rect("#md-src"))
    t.type("\n\n- Smallest summer on record: **2012**\n"
           "- Each decade had less ice than the last\n"
           "- Open water soaks up more heat")
    time.sleep(1)
    pl.still(t, 2, clip, t.rect("#md-dlg .eq-prev, #md-prev"))
    t.click("#md-dlg button", "Insert")
    time.sleep(1.5)
    pl.still(t, 3, [200, 119, 1120], t.rect("#deck-stage .an-item.an-text"))


#: A clock that can be put forward (__later(minutes)), so the versions of
#: one take read as an afternoon's work.
CLOCK = ("(function(){var D=Date,off=0;"
         "window.__later=function(m){off+=m*60000;};"
         "class T extends D{constructor(){if(arguments.length)"
         "super(...arguments);else super(D.now()+off);}"
         "static now(){return D.now()+off;}}window.Date=T;})();")


def history_talk(p: dict[str, str]) -> dict:
    """A short talk, its chart slide still without the chart."""
    return {"name": "Sea ice talk", "tokens": DARK_DECK, "slides": [
        slide(txt(8, 34, 84, "Arctic sea ice in September", 6.4, b=1),
              txt(8, 54, 84, "What forty-six years of satellites show",
                  3.6)),
        slide(txt(6, 7, 80, "Sea ice extent since 1979", 4.6, b=1)),
        slide(txt(6, 7, 80, "Why it matters", 4.6, b=1),
              txt(6, 26, 80, "Open water soaks up more of the sun, and the "
                  "Arctic warms faster.", 3.2))]}


def checkpoint(t: Tab, name: str) -> None:
    t.click("#hm-check")
    time.sleep(1)
    t.type(name)
    t.key("Enter")
    time.sleep(1.5)


@player
def p_history(run: Run, pl: Player) -> None:
    raw = {k: uri(v) for k, v in run.raw.items()}
    t = run.fresh([history_talk(raw)], CLOCK)
    choose(t, "Sea ice talk")
    t.js("__later(4)")
    t.key("s", mods=2)
    time.sleep(2)
    checkpoint(t, "First draft")
    t.js("__later(26)")
    # the chart goes on slide 2, and slide 4 is made from slide 3
    chart_ = json.dumps(pic(raw["dark-line.png"], 6, 22, 60, 64))
    t.js("(function(){SemApp.deckPres().slides[1].annots.push("
         f"{chart_});SemApp.deckGo(0);SemApp.deckGo(1);}})()")
    time.sleep(1)
    nudge(t, "#deck-stage .an-item.an-image")
    t.key("Escape")
    t.key("s", mods=2)
    time.sleep(2)
    t.js("__later(18)")
    click_middle(t, thumb(t, 3))
    time.sleep(0.8)
    t.click("#hm-dupslide")
    time.sleep(1.5)
    t.js("(function(){var a=SemApp.deckPres().slides[3].annots;"
         "a[0].text='What comes next';"
         "a[1].text='Compare the record with the models.';"
         "SemApp.deckGo(0);SemApp.deckGo(3);})()")
    time.sleep(1)
    nudge(t, "#deck-stage .an-item.an-text")
    t.key("Escape")
    time.sleep(0.5)
    checkpoint(t, "Added next steps")
    t.click("#hm-history")
    time.sleep(1.5)
    clip = [0, 0, W]
    pl.still(t, 1, clip, t.rect("#hm-history"))
    t.click(".dh-snap", "First draft")
    time.sleep(1)
    near = [50, 96, 1220]
    pl.still(t, 2, near, t.rect(t.find(".dh-snap", "First draft")))
    # the save between the two checkpoints is named by its time
    t.click(".dh-snap", None, 1)
    time.sleep(1)
    t.click("button", "Branch from here")
    time.sleep(1)
    t.type("Short version")
    time.sleep(0.5)
    pl.still(t, 3, [265, 160, 790], t.rect("document.activeElement"))
    t.key("Enter")
    time.sleep(1.5)
    t.js("__later(26)")
    click_middle(t, thumb(t, 3))
    time.sleep(0.8)
    t.click("#hm-delslide")
    time.sleep(1.5)
    checkpoint(t, "Five-minute cut")
    t.click("#hm-history")
    time.sleep(1.5)
    t.click(".dh-snap", t.js(
        "Array.from(document.querySelectorAll('.dh-snap')).map("
        "function(e){return e.innerText.trim().split('\\n')[0]})"
        ".filter(function(s){return /^\\d\\d:\\d\\d$/.test(s)})[1]"))
    time.sleep(1)
    t.click("button", "Pictures")
    time.sleep(2)
    pl.still(t, 4, near, t.rect(t.find("button", "Put back")))


#: The same two lines in each language the code player picks.
IN_CODE = [
    ("r", 'name <- "Junoview"\nprint(paste(name, "is the best"))'),
    ("julia", 'name = "Junoview"\nprintln("$name is the best")'),
    ("matlab", "name = 'Junoview';\ndisp([name ' is the best'])"),
    ("javascript", 'const name = "Junoview";\n'
                   "console.log(`${name} is the best`);"),
]
CODE_BOX = "#deck-stage .an-item.an-code"


def choose_in(t: Tab, sel: str, value: str) -> None:
    """Pick from a drop-down list, which a still cannot hold open."""
    t.js(f"(function(){{var e=document.querySelector({json.dumps(sel)});"
         f"e.value={json.dumps(value)};"
         "e.dispatchEvent(new Event('change',{bubbles:true}));})()")
    time.sleep(0.8)


def write_code(t: Tab, words: str) -> None:
    """Open a code box's words with a double click and type over them."""
    r = t.rect(CODE_BOX)
    t.click_at(r[0] + 60, r[1] + 22, 2)
    time.sleep(0.6)
    t.key("a", mods=2)
    t.type(words)
    time.sleep(0.5)
    t.key("Escape")
    time.sleep(0.5)


@player
def p_code(run: Run, pl: Player) -> None:
    t = run.fresh([{"name": "Sea ice talk", "tokens": DARK_DECK,
                    "slides": [slide()]}])
    choose(t, "Sea ice talk")
    t.click("#rbn-tab-text")
    time.sleep(0.6)
    t.click("#dc-code")
    time.sleep(0.4)
    r = t.rect(SLIDE)
    t.drag(r[0] + 60, r[1] + 70, r[0] + 560, r[1] + 190)
    time.sleep(0.8)
    t.type("name = 'Junoview'\nprint(f'{name} is the best')")
    time.sleep(0.5)
    t.key("Escape")
    time.sleep(0.5)
    # words large enough to read in the still
    t.click("#rbn-tab-code")
    time.sleep(0.6)
    choose_in(t, "#cb-size", "19")
    t.click("#rbn-tab-text")
    time.sleep(0.6)
    # a piece of the window 908 px wide: tests/test_home_page.py works out
    # how large the words are on a phone from that width
    clip = [0, 34, 908]
    x, y, w, h = t.rect("#dc-code")
    pl.still(t, 1, clip, [x + 4, y, w - 8, h], pad=0, view=[270, 34, 488])
    view = [200, 34, 488]
    for n, (lang, words) in enumerate(IN_CODE, 2):
        t.click("#rbn-tab-code")
        time.sleep(0.6)
        choose_in(t, "#cb-lang", lang)
        write_code(t, words)
        t.click("#rbn-tab-code")
        time.sleep(0.6)
        pl.still(t, n, clip, t.rect("#cb-langwrap"), pad=-1, view=view)
    choose_in(t, "#cb-deftheme", "jupyter")
    pl.still(t, 6, clip, t.rect("#cb-themewrap"), pad=-1, view=view)
    t.key("Escape")
    t.click_at(r[0] + r[2] - 40, r[1] + r[3] - 40)
    time.sleep(0.8)
    pl.still(t, 7, clip, t.rect(CODE_BOX), pad=0, view=[285, 34, 615])


RUN_PRINT = "name = 'Junoview'\nprint(f'{name} is the best')"
RUN_PLOT = ("import matplotlib.pyplot as plt\n"
            "plt.figure(figsize=(6, 1.5))\n"
            "plt.plot([0, 1, 4, 9, 16, 25], 'o-')\n"
            "plt.show()")


def output(t: Tab, n: int, text: str, pictures: int) -> None:
    """Wait until slide n's code has printed `text` and drawn its
    pictures: the first run fetches Python."""
    t.wait("(function(n,text,pictures){"
           "var o=SemApp.deckPres().slides[n].annots[0].out;"
           "return !!(o&&(o.t||'').indexOf(text)>=0&&pictures<="
           "document.querySelectorAll('.an-code-out img').length)}"
           f")({n},{json.dumps(text)},{pictures})", 180)
    time.sleep(1)


@player
def p_run(run: Run, pl: Player) -> None:
    t = run.fresh([{"name": "Sea ice talk", "tokens": DARK_DECK,
                    "slides": [slide(), slide()]}])
    w, h = 1060, 564
    park = (w - 2, h - 2)
    t.send("Emulation.setDeviceMetricsOverride", width=w, height=h,
           deviceScaleFactor=SCALE, mobile=False)
    time.sleep(1)
    choose(t, "Sea ice talk")
    edit, show = [0, 34, w], [0, 0, w]
    for n, words in enumerate((RUN_PRINT, RUN_PLOT)):
        t.js(f"SemApp.deckGo({n})")
        time.sleep(0.8)
        t.click("#rbn-tab-images")
        time.sleep(0.6)
        t.click("#et-runcode")
        time.sleep(0.4)
        r = t.rect(SLIDE)
        t.drag(r[0] + r[2] * .12, r[1] + r[3] * .08,
               r[0] + r[2] * .92, r[1] + r[3] * .4)
        time.sleep(0.8)
        t.type(words)
        time.sleep(0.5)
        t.key("Escape")
        time.sleep(0.5)
        t.click("#rbn-tab-code")
        time.sleep(0.6)
        choose_in(t, "#cb-size", "28")
        t.click("#cb-run")
        output(t, n, "" if n else "best", n)
        if n:
            pl.still(t, 2, edit, t.rect(CODE_BOX + " .an-code-out img"),
                     park)
        else:
            pl.still(t, 1, edit, t.rect(CODE_BOX + " .an-code-run"), park)
    t.click("#cb-runclick")
    time.sleep(0.8)
    pl.still(t, 3, edit, t.rect("#cb-runclick"), park)

    def present() -> None:
        # a window the shape of the still, so the show fits in one
        t.send("Emulation.setDeviceMetricsOverride", width=w, height=w // 2,
               deviceScaleFactor=SCALE, mobile=False)
        t.click("#dc-play")
        time.sleep(3)

    park = (w - 2, w // 2 - 2)
    present()
    pl.still(t, 4, show, t.rect(CODE_BOX), park)
    t.click_at(w / 2, w / 2 - 60)
    output(t, 1, "", 1)
    time.sleep(1)
    pl.still(t, 5, show, t.rect(CODE_BOX + " .an-code-out img"), park)
    t.key("Escape")
    time.sleep(1)
    t.send("Emulation.setDeviceMetricsOverride", width=w, height=h,
           deviceScaleFactor=SCALE, mobile=False)
    time.sleep(1)
    # with the code selected, Edit during presentation is on the row
    click_middle(t, t.rect(CODE_BOX + " .an-code-src"))
    time.sleep(0.6)
    t.click("#rbn-tab-code")
    time.sleep(0.6)
    t.click("#cb-live")
    time.sleep(0.6)
    present()
    # the caret goes in front of the list's closing bracket
    r = t.text_rect("25", CODE_BOX + " .an-code-src")
    t.click_at(r[0] + r[2] + 1, r[1] + r[3] / 2)
    time.sleep(0.6)
    t.type(", 36")
    time.sleep(0.5)
    t.click(CODE_BOX + " .an-code-run")
    time.sleep(4)
    output(t, 1, "", 1)
    pl.still(t, 6, show, t.rect(CODE_BOX + " .an-code-run"), park)


def example(t: Tab, w: int, h: int) -> tuple[float, float]:
    """The example notebook in a window of w by h; where the pointer
    waits."""
    t.send("Emulation.setDeviceMetricsOverride", width=w, height=h,
           deviceScaleFactor=SCALE, mobile=False)
    t.js("document.querySelector('#welcome-demo').click()")
    t.wait("document.querySelector('#card-block-freq')", 60)
    time.sleep(3)
    return (w - 2, h - 2)


def bring(t: Tab, expr: str, y: float) -> None:
    """Scroll until the top of an element is y down the window."""
    for _ in range(2):      # pictures above it may load on the way
        t.js(f"(function(){{var e={expr},p=e.parentElement;"
             "while(p&&!(p.scrollHeight>p.clientHeight+4&&/auto|scroll/"
             ".test(getComputedStyle(p).overflowY)))p=p.parentElement;"
             "(p||document.scrollingElement).scrollTop+="
             f"e.getBoundingClientRect().top-{y};}})()")
        time.sleep(0.8)


def set_filter(t: Tab, sel: str, state: str) -> None:
    """Click a kind's button until it reads `state`."""
    for _ in range(3):
        if t.js(f"document.querySelector({json.dumps(sel)}).innerText")\
                .split()[-1] == state:
            return
        t.click(sel)
        time.sleep(0.8)
    raise LookupError(f"{sel} never reads {state}")


@player
def p_filters(run: Run, pl: Player) -> None:
    t = run.fresh()
    park = example(t, 1200, 846)
    card = "document.querySelector('#card-block-freq')"
    clip = [0, 34, 1200]
    set_filter(t, "#tv-code", "On")
    bring(t, card, 128)
    code = t.rect(f"({card}).querySelector('pre').parentElement")
    pl.still(t, 1, clip, code, park)
    set_filter(t, "#tv-code", "Off")
    bring(t, card, 128)
    pl.still(t, 2, clip, t.rect("#tv-code"), park)
    set_filter(t, "#tv-output", "Off")
    bring(t, card, 128)
    pl.still(t, 3, clip, t.rect("#tv-output"), park)


@player
def p_trace(run: Run, pl: Player) -> None:
    t = run.fresh()
    park = example(t, 1000, 812)
    bring(t, "document.querySelector('#card-clim-map')", 128)
    button = t.find("#card-clim-map button", "Trace")
    pl.still(t, 1, [0, 34, 1000], t.rect(button), park)
    t.click("#card-clim-map button", "Trace")
    time.sleep(3)
    # the tabs above it too: the trace opened in one of its own
    pl.still(t, 2, [0, 0, 1000], t.rect(
        "Array.from(document.querySelectorAll('svg')).filter(function(e){"
        "var r=e.getBoundingClientRect();return r.height>300&&r.width>300})"
        "[0].parentElement"), park)
    grid = t.find("article", "Transform Grid")
    bring(t, grid, 136)
    pl.still(t, 3, [0, 34, 1000], t.rect(
        f"({grid}).querySelector('pre').parentElement"), park)


@player
def p_update(run: Run, pl: Player) -> None:
    t = run.fresh([])
    w, h = 1200, 709
    park = (w - 2, h - 2)
    t.send("Emulation.setDeviceMetricsOverride", width=w, height=h,
           deviceScaleFactor=SCALE, mobile=False)
    time.sleep(1)
    clip = [0, 34, w]
    shown = ("Array.from(document.querySelectorAll('article.has-fig'))"
             ".filter(function(a){return a.offsetParent})[0]")

    def ran(upto: int) -> None:
        # what Jupyter writes when the notebook is run again
        t.file("sea_ice.ipynb", json.dumps(notebook(upto)).encode())

    ran(2019)
    t.click("#welcome-allopen")
    time.sleep(0.8)
    t.click("button,[role=menuitem]", "Notebook, .md")
    time.sleep(0.8)
    t.click("button", "From this computer")
    t.wait(shown, 120)
    time.sleep(2)
    bring(t, shown, 128)
    pl.still(t, 1, clip, t.rect(t.find("button", "Create slides")), park)
    t.click("button", "Create slides")
    time.sleep(1)
    t.click("[role=dialog] button,.jv-ask button,button", "Create slides", 1)
    t.wait(f"document.querySelector({json.dumps(SLIDE + ' img')})", 60)
    time.sleep(3)
    ran(2024)
    t.click(".sh-tab,.tab,[role=tab]", "sea_ice")
    time.sleep(1.5)
    t.click("button", "Info")
    time.sleep(0.8)
    pl.still(t, 2, clip, t.rect(t.find("button", "Reload")), park)
    t.click("button", "Reload")
    t.wait(f"({shown}).innerText&&document.body.innerText"
           ".indexOf('46 Septembers')>=0", 60)
    time.sleep(2)
    bring(t, shown, 128)
    pl.still(t, 3, clip, t.rect(f"({shown}).querySelector('img')"), park)
    t.click(".sh-tab,.tab,[role=tab]", "September Arctic sea ice")
    time.sleep(1.5)
    t.click("#rbn-tab-home")
    time.sleep(0.5)
    t.click("#hm-update")
    time.sleep(0.8)
    every = t.find("button", "Update every figure and picture")
    pl.still(t, 4, clip, t.rect(every), park)
    t.click("button", "Update every figure and picture")
    t.wait(t.find("button", "Use new version"), 60)
    time.sleep(2)
    pl.still(t, 5, clip, t.rect(t.find("button", "Use new version")), park)
    t.click("button", "Use new version")
    time.sleep(3)
    pl.still(t, 6, clip, t.rect(SLIDE + " img"), park)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("only", nargs="*", help="take just these players")
    args = ap.parse_args(argv)
    keys = args.only or sorted(PLAYERS)
    bad = [k for k in keys if k not in PLAYERS]
    if bad:
        raise SystemExit(f"no player {bad}; there are {sorted(PLAYERS)}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        run = Run(Path(tmp))
        try:
            for k in keys:
                print(k, flush=True)
                pl = Player(k)
                PLAYERS[k](run, pl)  # type: ignore[operator]
                pl.done()
        finally:
            run.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
