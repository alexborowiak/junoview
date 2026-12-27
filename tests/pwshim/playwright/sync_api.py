"""A stand-in for ``playwright.sync_api`` over CDP and a local Chromium.

Where Playwright is not installed, the opt-in browser suites
(``tests/*_in_a_browser.py`` and their ``*_in_the_browser`` kin) would skip.
With ``JUNOVIEW_BROWSER_TESTS=1`` and no real Playwright, tests/conftest.py
puts this folder first on sys.path and they run through this instead;
wherever Playwright is installed it wins and this file is never imported as
``playwright``.

It drives Edge or Chrome (``$JUNOVIEW_CHROMIUM`` names another) over the
DevTools protocol with websocket-client, and covers what those suites call
and little more: launch, contexts (viewport, a phone's is_mobile and
has_touch, init scripts, routes, permissions, downloads), pages (evaluate,
click, tap, fill, select_option, the keyboard and mouse, waits,
goto/reload, expect_page, expect_download, expect_file_chooser,
pageerror/request/dialog listeners), locators with has_text, element
handles, and CDP sessions.

Where Playwright has a default the suites lean on, this keeps it: launch
flags (hover and a fine pointer in headless, no background throttling, no
popup blocking), a light colour scheme, reduced motion off, forced colours
off (a Windows contrast theme would otherwise turn them on in Edge), a
beforeunload accepted and every other dialog dismissed when no listener
takes it (a reload past the leave guard hangs otherwise), and clicks that
wait for the element to be visible, enabled, still and not covered. A
selector may be ``text=words``, or CSS that ends in ``:has-text('...')`` or
``:text-matches('...')``, and then ``>> nth=0``. It does not support frames,
shadow-piercing selectors, a longer chain of ``>>``, or init scripts and
routes on a popup before its first document (it is attached to once it
exists).

Its browsers' profiles are named ``jv-pwshim-*``, not ``jvd-edge-*``, so a
cleanup of those does not kill a run. (tests/test_the_playwright_stand_in.py
is its own check.)
"""

from __future__ import annotations

import atexit
import base64
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

_TAG = "jv-pwshim-"

# Playwright's own launch flags for Chromium (chromiumSwitches and its
# headless additions): no throttling of a page in the background, popups
# allowed, and in headless a mouse that hovers and points finely -- the
# CSS's (hover:hover) and (pointer:fine) rules depend on that last one
_ARGS = (
    "--disable-field-trial-config", "--disable-background-networking",
    "--disable-background-timer-throttling",
    "--disable-backgrounding-occluded-windows",
    "--disable-back-forward-cache", "--disable-breakpad",
    "--disable-client-side-phishing-detection",
    "--disable-component-extensions-with-background-pages",
    "--disable-component-update", "--no-default-browser-check",
    "--disable-default-apps", "--disable-dev-shm-usage",
    "--disable-extensions",
    "--disable-features=AcceptCHFrame,AvoidUnnecessaryBeforeUnloadCheckSync,"
    "DestroyProfileOnBrowserClose,DialMediaRouteProvider,GlobalMediaControls,"
    "HttpsUpgrades,LensOverlay,MediaRouter,PaintHolding,"
    "ThirdPartyStoragePartitioning,Translate,OptimizationHints",
    "--allow-pre-commit-input", "--disable-hang-monitor",
    "--disable-ipc-flooding-protection", "--disable-popup-blocking",
    "--disable-prompt-on-repost", "--disable-renderer-backgrounding",
    "--force-color-profile=srgb", "--metrics-recording-only",
    "--no-first-run", "--password-store=basic", "--use-mock-keychain",
    "--no-service-autorun", "--disable-search-engine-choice-screen",
    "--edge-skip-compat-layer-relaunch", "--enable-automation",
    "--hide-scrollbars", "--mute-audio",
    "--blink-settings=primaryHoverType=2,availableHoverTypes=2,"
    "primaryPointerType=4,availablePointerTypes=4",
)


class Error(Exception):
    pass


class _Detached(Error):
    """the element went before it was ready; the action finds it again"""


class TimeoutError(Error):  # noqa: A001 -- Playwright's own name for it
    pass


def _chromium() -> str | None:
    """the browser to drive: $JUNOVIEW_CHROMIUM, else Edge or Chrome"""
    named = os.environ.get("JUNOVIEW_CHROMIUM")
    if named:
        return named
    for name in ("msedge", "chrome", "chromium", "chromium-browser",
                 "google-chrome", "google-chrome-stable"):
        found = shutil.which(name)
        if found:
            return found
    for var in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        base = os.environ.get(var)
        for rel in ("Microsoft/Edge/Application/msedge.exe",
                    "Google/Chrome/Application/chrome.exe"):
            if base and (Path(base) / rel).is_file():
                return str(Path(base) / rel)
    mac = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    return str(mac) if mac.is_file() else None


def _deadline(ms):
    return time.monotonic() + ms / 1000


def _past(end):
    return time.monotonic() > end


class _Conn:
    """one CDP websocket: replies matched to their call by id, events
    handed to their listeners on a thread of the connection's own -- so a
    listener (a route, a dialog) may itself call and wait for the reply"""

    def __init__(self, url):
        import websocket  # websocket-client; Browser() checks it imports

        self._ws = websocket.create_connection(
            url, suppress_origin=True, skip_utf8_validation=True)
        self._lock = threading.Lock()
        self._n = 0
        self._waiting: dict = {}
        self._closed = False
        self.handlers: dict = {}
        self._events: queue.Queue = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()
        threading.Thread(target=self._pump, daemon=True).start()

    def _read(self):
        while True:
            try:
                msg = json.loads(self._ws.recv())
            except Exception:  # closed, or the browser went away
                break
            if "id" in msg:
                with self._lock:
                    slot = self._waiting.pop(msg["id"], None)
                if slot:
                    slot[1].append(msg)
                    slot[0].set()
            else:
                self._events.put(msg)
        with self._lock:
            self._closed = True
            slots = list(self._waiting.values())
            self._waiting.clear()
        for done, box in slots:
            box.append({"error": {"message": "the connection closed"}})
            done.set()
        self._events.put(None)

    def _pump(self):
        while (msg := self._events.get()) is not None:
            for fn in list(self.handlers.get(msg.get("method"), ())):
                try:
                    fn(msg.get("params", {}))
                except Exception as e:  # a listener's fault is the test's
                    print(f"pwshim: a {msg.get('method')} listener raised"
                          f" {e!r}", file=sys.stderr)

    def on(self, method, fn):
        self.handlers.setdefault(method, []).append(fn)

    def send(self, method, params=None, timeout=90):
        done: threading.Event = threading.Event()
        box: list = []
        with self._lock:
            if self._closed:
                raise Error(f"{method}: the connection is closed")
            self._n += 1
            n = self._n
            self._waiting[n] = (done, box)
            self._ws.send(json.dumps(
                {"id": n, "method": method, "params": params or {}}))
        if not done.wait(timeout):
            with self._lock:
                self._waiting.pop(n, None)
            raise TimeoutError(f"{method} timed out after {timeout}s")
        msg = box[0]
        if "error" in msg:
            raise Error(f"{method}: {msg['error'].get('message')}")
        return msg.get("result", {})

    def close(self):
        try:
            self._ws.close()
        except Exception:
            pass


class _Expect:
    """``with x.expect_...() as info:`` -- ``info.value`` once the block
    has run"""

    def __init__(self, wait):
        self._wait = wait
        self._value = None

    def __enter__(self):
        return self

    def __exit__(self, kind, *_):
        if kind is None:
            self._value = self._wait()

    @property
    def value(self):
        return self._value


# --------------------------------------------------------------- launch


class BrowserType:
    name = "chromium"

    def __init__(self):
        self.launched: list = []

    def launch(self, *, args=None, ignore_default_args=None, headless=True,
               **_):
        b = Browser(self, list(args or ()), ignore_default_args, headless)
        self.launched.append(b)
        return b


# every browser still open, closed when Python exits: Playwright's driver
# takes its browsers with it, and a test that fails before its own close
# would otherwise leave an Edge running and its profile on disk
_OPEN: list = []


@atexit.register
def _close_all():
    for b in list(_OPEN):
        b.close()


class Browser:
    def __init__(self, browser_type, args, ignore, headless):
        try:
            import websocket  # noqa: F401
        except ImportError:
            raise Error("the Playwright stand-in needs websocket-client"
                        " (pip install websocket-client)") from None
        exe = _chromium()
        if not exe:
            raise Error("no Chromium found; set JUNOVIEW_CHROMIUM to one")
        self.browser_type = browser_type
        self.contexts: list = []
        self._profile = tempfile.mkdtemp(prefix=_TAG)
        flags = ([] if ignore is True else
                 [a for a in _ARGS if a not in (ignore or ())])
        if headless:
            flags.append("--headless=new")
        self._proc = subprocess.Popen(
            [exe, *flags, "--remote-debugging-port=0",
             "--remote-allow-origins=*", f"--user-data-dir={self._profile}",
             *args, "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # the browser writes the port it chose, and its endpoint's path
        active = Path(self._profile) / "DevToolsActivePort"
        end = _deadline(30000)
        lines: list = []
        while len(lines) < 2:
            if self._proc.poll() is not None or _past(end):
                self._kill()
                raise Error(f"{exe} never offered its DevTools endpoint")
            time.sleep(0.05)
            try:
                lines = active.read_text().split()
            except OSError:
                pass
        self.port = int(lines[0])
        try:
            self.conn = _Conn(f"ws://127.0.0.1:{self.port}{lines[1]}")
        except Exception:
            self._kill()
            raise
        _OPEN.append(self)
        self._downloads: list = []
        self.conn.on("Browser.downloadWillBegin", self._download)
        self.conn.on("Browser.downloadProgress", self._progress)
        self.version = self.conn.send("Browser.getVersion")["product"]

    def _download(self, p):
        for waiter in self._downloads:
            if waiter.guid is None:
                waiter.begin(p)
                return

    def _progress(self, p):
        for waiter in list(self._downloads):
            if waiter.guid == p["guid"] and p["state"] != "inProgress":
                waiter.state = p["state"]
                waiter.done.set()
                self._downloads.remove(waiter)

    def new_context(self, **kw):
        ctx = BrowserContext(self, **kw)
        self.contexts.append(ctx)
        return ctx

    def new_page(self, **kw):
        return self.new_context(**kw).new_page()

    def is_connected(self):
        return self._proc.poll() is None

    def close(self):
        if self not in _OPEN:
            return
        _OPEN.remove(self)
        for ctx in list(self.contexts):
            ctx.close()
        try:
            self.conn.send("Browser.close", timeout=5)
        except Error:
            pass
        self.conn.close()
        try:
            self._proc.wait(10)
        except subprocess.TimeoutExpired:
            pass
        self._kill()

    def _kill(self):
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID",
                            str(self._proc.pid)], capture_output=True)
            # a renderer Edge re-parents outlives the tree: find it by the
            # profile on its command line
            tag = Path(self._profile).name
            subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'"
                 " OR Name='chrome.exe'\" | Where-Object { $_.CommandLine"
                 f" -like '*{tag}*' }} | ForEach-Object {{ Stop-Process -Id"
                 " $_.ProcessId -Force -ErrorAction SilentlyContinue }"],
                capture_output=True)
        elif self._proc.poll() is None:
            self._proc.kill()
        for _ in range(20):
            shutil.rmtree(self._profile, ignore_errors=True)
            if not Path(self._profile).exists():
                break
            time.sleep(0.1)


# ------------------------------------------------------- contexts, routes


def _matcher(pattern):
    """a route's URL test: a glob as Playwright reads one (``**`` any run,
    ``*`` a run not crossing a ``/``, ``{a,b}`` either), a compiled regex
    (searched, as Playwright does), or a predicate"""
    if callable(pattern):
        return pattern
    if isinstance(pattern, re.Pattern):
        return lambda url: pattern.search(url) is not None
    out, group, i = "", False, 0
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**", i):
            out += ".*"
            i += 2
            continue
        if c == "*":
            out += "[^/]*"
        elif c == "{":
            out, group = out + "(?:", True
        elif c == "}" and group:
            out, group = out + ")", False
        elif c == "," and group:
            out += "|"
        else:
            out += re.escape(c)
        i += 1
    rx = re.compile(f"^{out}$")
    return lambda url: rx.match(url) is not None


# Playwright's permission names, as Chromium's
_PERMISSIONS = {"clipboard-read": "clipboardReadWrite",
                "clipboard-write": "clipboardSanitizedWrite",
                "notifications": "notifications",
                "geolocation": "geolocation"}


class BrowserContext:
    def __init__(self, browser, viewport=None, java_script_enabled=True,
                 accept_downloads=True, color_scheme="light",
                 reduced_motion="no-preference", forced_colors="none",
                 device_scale_factor=None, is_mobile=False, has_touch=False,
                 **_):
        self.browser = browser
        self.viewport = dict(viewport or {"width": 1280, "height": 720})
        self.scale = device_scale_factor or 1
        self.mobile, self.touch = is_mobile, has_touch
        self.js = java_script_enabled
        self.media = {"prefers-color-scheme": color_scheme,
                      "prefers-reduced-motion": reduced_motion,
                      "forced-colors": forced_colors,
                      "prefers-contrast": "no-preference"}
        self.id = browser.conn.send(
            "Target.createBrowserContext")["browserContextId"]
        self.scripts: list = []
        self.routes: list = []
        self.pages: list = []
        self.timeout = 30000
        self._downloads = tempfile.mkdtemp(prefix=_TAG + "dl-")
        browser.conn.send("Browser.setDownloadBehavior", {
            "behavior": "allowAndName" if accept_downloads else "deny",
            "browserContextId": self.id, "downloadPath": self._downloads,
            "eventsEnabled": True})

    def set_default_timeout(self, ms):
        self.timeout = ms
        for p in self.pages:
            p.timeout = ms

    def add_init_script(self, script=None, path=None):
        src = Path(path).read_text(encoding="utf-8") if path else script
        self.scripts.append(src)
        for p in self.pages:
            p.conn.send("Page.addScriptToEvaluateOnNewDocument",
                        {"source": src})

    def route(self, url, handler, times=None):
        self.routes.append((url, _matcher(url), handler))
        for p in self.pages:
            p._intercept()

    def unroute(self, url, handler=None):
        self.routes = [r for r in self.routes if not (
            r[0] == url and handler in (None, r[2]))]

    def grant_permissions(self, permissions, origin=None):
        params = {"permissions": [_PERMISSIONS.get(p, p)
                                  for p in permissions],
                  "browserContextId": self.id}
        if origin:
            params["origin"] = origin
        self.browser.conn.send("Browser.grantPermissions", params)

    def clear_permissions(self):
        self.browser.conn.send("Browser.resetPermissions",
                               {"browserContextId": self.id})

    def new_page(self):
        tid = self.browser.conn.send("Target.createTarget", {
            "url": "about:blank", "browserContextId": self.id})["targetId"]
        return self._adopt(tid)

    def _adopt(self, tid):
        page = Page(self, tid)
        self.pages.append(page)
        return page

    def _targets(self):
        return {t["targetId"] for t in self.browser.conn.send(
            "Target.getTargets")["targetInfos"]
            if t["type"] == "page" and t.get("browserContextId") == self.id}

    def expect_page(self, timeout=None):
        """a page this context opens in the block (a popup, a new tab):
        found among the browser's targets once the block has run"""
        before = self._targets()
        end = _deadline(timeout or self.timeout)

        def wait():
            while not _past(end):
                new = self._targets() - before
                if new:
                    return self._adopt(new.pop())
                time.sleep(0.05)
            raise TimeoutError("expect_page: no new page opened")
        return _Expect(wait)

    def new_cdp_session(self, page):
        return CDPSession(page)

    def close(self):
        for p in list(self.pages):
            p.conn.close()
        self.pages.clear()
        try:
            self.browser.conn.send("Target.disposeBrowserContext",
                                   {"browserContextId": self.id})
        except Error:
            pass
        if self in self.browser.contexts:
            self.browser.contexts.remove(self)
        shutil.rmtree(self._downloads, ignore_errors=True)


class Request:
    def __init__(self, req, resource_type, page=None, network_id=None):
        self.url = req["url"]
        self.method = req.get("method", "GET")
        self.headers = {k.lower(): v
                        for k, v in (req.get("headers") or {}).items()}
        self.resource_type = (resource_type or "other").lower()
        self._req, self._page, self._nid = req, page, network_id

    @property
    def post_data(self):
        # Chrome leaves a large body out of the event (a project save is
        # one): its entries, or the browser's own copy, as Playwright asks
        req = self._req
        if "postData" in req:
            return req["postData"]
        if req.get("postDataEntries"):
            return b"".join(base64.b64decode(e.get("bytes", ""))
                            for e in req["postDataEntries"]).decode("utf-8")
        if req.get("hasPostData") and self._page and self._nid:
            try:
                return self._page.conn.send("Network.getRequestPostData", {
                    "requestId": self._nid})["postData"]
            except Error:
                return None
        return None


class Route:
    def __init__(self, page, params):
        self._page, self._id = page, params["requestId"]
        self.request = Request(params["request"], params.get("resourceType"),
                               page, params.get("networkId"))

    def fulfill(self, status=200, body=None, headers=None,
                content_type=None, path=None, json=None):  # noqa: A002
        if json is not None:
            body = _json_dumps(json)
            content_type = content_type or "application/json"
        if path is not None:
            body = Path(path).read_bytes()
        # Playwright answers a cross-origin request for the page itself
        hs = {"Access-Control-Allow-Origin": "*"}
        if content_type:
            hs["Content-Type"] = content_type
        hs.update(headers or {})
        if isinstance(body, str):
            body = body.encode("utf-8")
        self._page.conn.send("Fetch.fulfillRequest", {
            "requestId": self._id, "responseCode": status,
            "responseHeaders": [{"name": k, "value": str(v)}
                                for k, v in hs.items()],
            "body": base64.b64encode(body or b"").decode()})

    def continue_(self, url=None, method=None, headers=None,
                  post_data=None):
        params: dict = {"requestId": self._id}
        if url:
            params["url"] = url
        if method:
            params["method"] = method
        if headers:
            params["headers"] = [{"name": k, "value": v}
                                 for k, v in headers.items()]
        if post_data is not None:
            raw = (post_data.encode("utf-8") if isinstance(post_data, str)
                   else post_data)
            params["postData"] = base64.b64encode(raw).decode()
        self._page.conn.send("Fetch.continueRequest", params)

    def fallback(self, **kw):
        self.continue_(**kw)

    def abort(self, error_code="failed"):
        self._page.conn.send("Fetch.failRequest", {
            "requestId": self._id,
            "errorReason": _ABORTS.get(error_code, "Failed")})


_json_dumps = json.dumps
# Playwright's abort codes, as CDP's network error reasons
_ABORTS = {c.lower(): c for c in (
    "Failed", "Aborted", "TimedOut", "AccessDenied", "ConnectionClosed",
    "ConnectionReset", "ConnectionRefused", "ConnectionAborted",
    "ConnectionFailed", "NameNotResolved", "InternetDisconnected",
    "AddressUnreachable", "BlockedByClient", "BlockedByResponse")}


class CDPSession:
    """a DevTools session of its own on the page's target (a second
    client), so what it enables and listens to stays out of the page's"""

    def __init__(self, page):
        self._conn = _Conn(page._ws_url)

    def send(self, method, params=None):
        return self._conn.send(method, params or {})

    def on(self, event, fn):
        self._conn.on(event, fn)

    def detach(self):
        self._conn.close()


class Dialog:
    def __init__(self, page, p):
        self._page = page
        self.type = p.get("type")
        self.message = p.get("message", "")
        self.default_value = p.get("defaultPrompt", "")

    def accept(self, prompt_text=None):
        params: dict = {"accept": True}
        if prompt_text is not None:
            params["promptText"] = prompt_text
        self._page.conn.send("Page.handleJavaScriptDialog", params)

    def dismiss(self):
        self._page.conn.send("Page.handleJavaScriptDialog", {"accept": False})


class Download:
    def __init__(self, ctx):
        self._ctx = ctx
        self.guid = None
        self.url = self.suggested_filename = None
        self.state = None
        self.began = threading.Event()
        self.done = threading.Event()

    def begin(self, p):
        self.guid, self.url = p["guid"], p["url"]
        self.suggested_filename = p.get("suggestedFilename")
        self.began.set()

    def path(self):
        self.done.wait(120)
        if self.state != "completed":
            raise Error(f"the download {self.state or 'never finished'}")
        return str(Path(self._ctx._downloads) / self.guid)

    def save_as(self, path):
        shutil.copyfile(self.path(), path)

    def failure(self):
        self.done.wait(120)
        return None if self.state == "completed" else self.state


class FileChooser:
    def __init__(self, page, p):
        self.page = page
        self._node = p["backendNodeId"]
        self._multiple = p.get("mode") == "selectMultiple"

    def is_multiple(self):
        return self._multiple

    def set_files(self, files, **_):
        if isinstance(files, (str, os.PathLike)):
            files = [files]
        self.page.conn.send("DOM.setFileInputFiles", {
            "files": [str(Path(f).resolve()) for f in files],
            "backendNodeId": self._node})


# --------------------------------------------------------------- input

# key: (windowsVirtualKeyCode, code, the key's own name, text)
_KEYS = {
    "Enter": (13, "Enter", "Enter", "\r"), "\n": (13, "Enter", "Enter", "\r"),
    "Escape": (27, "Escape", "Escape", ""), "Tab": (9, "Tab", "Tab", ""),
    "\t": (9, "Tab", "Tab", ""),
    "Backspace": (8, "Backspace", "Backspace", ""),
    "Delete": (46, "Delete", "Delete", ""),
    "Insert": (45, "Insert", "Insert", ""),
    "ArrowDown": (40, "ArrowDown", "ArrowDown", ""),
    "ArrowUp": (38, "ArrowUp", "ArrowUp", ""),
    "ArrowLeft": (37, "ArrowLeft", "ArrowLeft", ""),
    "ArrowRight": (39, "ArrowRight", "ArrowRight", ""),
    "Home": (36, "Home", "Home", ""), "End": (35, "End", "End", ""),
    "PageUp": (33, "PageUp", "PageUp", ""),
    "PageDown": (34, "PageDown", "PageDown", ""),
    " ": (32, "Space", " ", " "), "Space": (32, "Space", " ", " "),
    "ContextMenu": (93, "ContextMenu", "ContextMenu", ""),
    **{f"F{n}": (111 + n, f"F{n}", f"F{n}", "") for n in range(1, 13)},
}
# a US layout's punctuation, by code and Windows virtual key: ord('.') is
# VK_DELETE, so a '.' sent by its ord would delete instead of typing
_PUNCT = {".": ("Period", 190), ",": ("Comma", 188), "-": ("Minus", 189),
          "=": ("Equal", 187), ";": ("Semicolon", 186), "/": ("Slash", 191),
          "'": ("Quote", 222), "[": ("BracketLeft", 219),
          "]": ("BracketRight", 221), "\\": ("Backslash", 220),
          "`": ("Backquote", 192), "?": ("Slash", 191),
          ":": ("Semicolon", 186), "_": ("Minus", 189), "+": ("Equal", 187),
          '"': ("Quote", 222), "{": ("BracketLeft", 219),
          "}": ("BracketRight", 221), "|": ("Backslash", 220),
          "~": ("Backquote", 192), "<": ("Comma", 188), ">": ("Period", 190),
          **{c: (f"Digit{d}", 48 + d) for d, c in enumerate(")!@#$%^&*(")}}
# the modifier bit CDP wants, and each key's own description
_MODS = {"Alt": (1, 18, "AltLeft"), "Control": (2, 17, "ControlLeft"),
         "Meta": (4, 91, "MetaLeft"), "Shift": (8, 16, "ShiftLeft")}


def _describe(key, shift):
    """(vk, code, key, text) for a Playwright key name or one character;
    None for a character no US key types (it is inserted instead)"""
    if key in _KEYS:
        return _KEYS[key]
    if len(key) != 1:
        raise Error(f'Unknown key: "{key}"')
    if key.isascii() and key.isalpha():
        ch = key.upper() if shift else key
        return ord(key.upper()), "Key" + key.upper(), ch, ch
    if key.isascii() and key.isdigit():
        return ord(key), "Digit" + key, key, key
    if key in _PUNCT:
        code, vk = _PUNCT[key]
        return vk, code, key, key
    return None


class Keyboard:
    def __init__(self, page):
        self._page = page
        self.mods = 0
        self._held: set = set()

    def _send(self, **ev):
        self._page.conn.send("Input.dispatchKeyEvent",
                             {"modifiers": self.mods, **ev})

    def down(self, key):
        if key in _MODS:
            bit, vk, code = _MODS[key]
            self.mods |= bit
            self._send(type="rawKeyDown", key=key, code=code,
                       windowsVirtualKeyCode=vk)
            return
        d = _describe(key, bool(self.mods & 8))
        if d is None:
            self.insert_text(key)
            return
        vk, code, name, text = d
        if self.mods & ~8:  # with anything but Shift held, no text
            text = ""
        repeat = key in self._held
        self._held.add(key)
        extra = {"text": text, "unmodifiedText": text} if text else {}
        self._send(type="keyDown" if text else "rawKeyDown", key=name,
                   code=code, windowsVirtualKeyCode=vk,
                   nativeVirtualKeyCode=vk, autoRepeat=repeat, **extra)

    def up(self, key):
        if key in _MODS:
            bit, vk, code = _MODS[key]
            self.mods &= ~bit
            self._send(type="keyUp", key=key, code=code,
                       windowsVirtualKeyCode=vk)
            return
        self._held.discard(key)
        d = _describe(key, bool(self.mods & 8))
        if d is not None:
            vk, code, name, _ = d
            self._send(type="keyUp", key=name, code=code,
                       windowsVirtualKeyCode=vk, nativeVirtualKeyCode=vk)

    def press(self, combo, delay=0):
        *mods, key = _split_combo(combo)
        for m in mods:
            self.down(m)
        self.down(key)
        if delay:
            time.sleep(delay / 1000)
        self.up(key)
        for m in reversed(mods):
            self.up(m)

    def type(self, text, delay=0):
        for ch in text:
            self.press(ch)
            if delay:
                time.sleep(delay / 1000)

    def insert_text(self, text):
        self._page.conn.send("Input.insertText", {"text": text})


def _split_combo(combo):
    """'Control+Shift+z' -> its keys; a '+' of its own is a key"""
    if combo == "+":
        return ["+"]
    if combo.endswith("++"):
        return [*combo[:-2].split("+"), "+"]
    return combo.split("+")


_BUTTONS = {"left": 1, "right": 2, "middle": 4}


class Mouse:
    def __init__(self, page):
        self._page = page
        self.x = self.y = 0.0
        self._buttons = 0

    def _send(self, kind, button="none", **ev):
        self._page.conn.send("Input.dispatchMouseEvent", {
            "type": kind, "x": self.x, "y": self.y, "button": button,
            "buttons": self._buttons,
            "modifiers": self._page.keyboard.mods, **ev})

    def move(self, x, y, steps=1):
        x0, y0 = self.x, self.y
        held = next((b for b, bit in _BUTTONS.items()
                     if self._buttons & bit), "none")
        for i in range(1, steps + 1):
            self.x = x0 + (x - x0) * i / steps
            self.y = y0 + (y - y0) * i / steps
            self._send("mouseMoved", held)

    def down(self, button="left", click_count=1):
        self._buttons |= _BUTTONS[button]
        self._send("mousePressed", button, clickCount=click_count)

    def up(self, button="left", click_count=1):
        self._buttons &= ~_BUTTONS[button]
        self._send("mouseReleased", button, clickCount=click_count)

    def click(self, x, y, button="left", click_count=1, delay=0):
        self.move(x, y)
        for n in range(1, click_count + 1):
            self.down(button, n)
            if delay:
                time.sleep(delay / 1000)
            self.up(button, n)

    def dblclick(self, x, y, button="left", delay=0):
        self.click(x, y, button, 2, delay)

    def wheel(self, delta_x, delta_y):
        self._send("mouseWheel", deltaX=delta_x, deltaY=delta_y)


class Touchscreen:
    def __init__(self, page):
        self._page = page

    def tap(self, x, y):
        if not self._page.context.touch:
            raise Error("tap: the context was not made with has_touch")
        for kind, points in (("touchStart", [{"x": x, "y": y}]),
                             ("touchEnd", [])):
            self._page.conn.send("Input.dispatchTouchEvent", {
                "type": kind, "touchPoints": points,
                "modifiers": self._page.keyboard.mods})


# ---------------------------------------------------- handles, locators

# What a locator's steps pick out, and Playwright's idea of visible: a box
# of some size, not visibility:hidden, display:contents by its children.
# A step is [css or null (a filter of the last), has_text, nth, visible].
# Words that are {own} are looked for in the smallest element that has them.
_JS = r"""({
q(steps){let els=[document];
 const norm=s=>(s||'').replace(/\s+/g,' ').trim();
 for(const [sel,txt,nth,see] of steps){
  let next=els;
  if(sel!=null){const seen=new Set();next=[];
   for(const r of els) for(const e of r.querySelectorAll(sel))
    if(!seen.has(e)){seen.add(e);next.push(e)}}
  if(txt!=null){const rx=txt.re!=null?new RegExp(txt.re,txt.flags):null;
   const want=rx?null:norm(txt.own||txt).toLowerCase();
   const has=e=>rx?rx.test(norm(e.textContent))
    :norm(e.textContent).toLowerCase().includes(want);
   next=next.filter(e=>has(e)&&!(txt.own&&([...e.children].some(has)
    ||/^(html|head|script|style|template)$/.test(e.localName))))}
  if(see!=null)next=next.filter(e=>this.vis(e)===see);
  if(nth!=null){const k=nth<0?next.length+nth:nth;
   next=next[k]?[next[k]]:[]}
  els=next}
 return els},
vis(e){if(!e||!e.isConnected)return false;const s=getComputedStyle(e);
 if(s.display==='contents'){for(const c of e.children)
  if(this.vis(c))return true;return false}
 if(e.checkVisibility&&!e.checkVisibility())return false;
 if(s.visibility!=='visible')return false;
 const r=e.getBoundingClientRect();return r.width>0&&r.height>0},
off(e){return e.matches(':disabled')||!!e.closest('[aria-disabled="true"]')}
})"""

# the point a click aims for, once the element is visible, enabled and
# has held its box for two frames; and what is really under that point
_AIM = r"""async([e,pos,force])=>{const H=""" + _JS + r""";
 if(!e.isConnected)return {gone:true};
 if(!force&&!H.vis(e))return {wait:'visible'};
 if(!force&&H.off(e))return {wait:'enabled'};
 e.scrollIntoViewIfNeeded?e.scrollIntoViewIfNeeded(true)
  :e.scrollIntoView({block:'center',inline:'center'});
 const box=()=>{const r=e.getBoundingClientRect();
  return [r.x,r.y,r.width,r.height].join()};
 const frame=()=>new Promise(f=>{requestAnimationFrame(()=>f());
  setTimeout(f,100)});
 if(!force){const a=box();await frame();await frame();
  if(box()!==a)return {wait:'stable'}}
 const r=pos?e.getBoundingClientRect():(e.getClientRects()[0]
  ||e.getBoundingClientRect());
 const x=pos?r.x+pos.x:r.x+r.width/2,y=pos?r.y+pos.y:r.y+r.height/2;
 if(!force){const t=e.closest('button,[role=button],a,[role=link]')||e;
  const hit=document.elementFromPoint(x,y);
  if(!hit||!t.contains(hit)){const d=hit?hit.outerHTML.slice(0,120):'?';
   return {wait:'hit',over:d}}}
 return {x,y}}"""


def _text_arg(has_text):
    if has_text is None or isinstance(has_text, str):
        return has_text
    flags = "i" if has_text.flags & re.IGNORECASE else ""
    return {"re": has_text.pattern, "flags": flags}


_ENDS = re.compile(r"""^(?: text=(?P<own>.+?) | (?P<css>.+?)
      (?: :(?P<how>has-text|text-matches)
          \( (?P<q>['"]) (?P<says>.*?) (?P=q) \) )? )
    (?: \s*>>\s*nth=(?P<nth>-?\d+) )?$""", re.S | re.X)


def _steps_of(selector, has_text=None):
    """a selector as steps: its CSS, the words at its end, which of them,
    and the words asked for beside it"""
    m = _ENDS.match(selector)
    assert m is not None
    says = m["says"]
    if m["own"] is not None:
        says = {"own": m["own"]}
    elif m["how"] == "text-matches":     # escaped as a CSS string is
        says = {"re": says.replace("\\\\", "\\"), "flags": ""}
    nth = None if m["nth"] is None else int(m["nth"])
    steps = [[m["css"] or "*", says, nth]]
    if has_text is not None:
        steps.append([None, _text_arg(has_text), None])
    return steps


class JSHandle:
    def __init__(self, page, oid):
        self._page, self._oid = page, oid

    def evaluate(self, expression, arg=None):
        return self._page._invoke(
            f"(([e,a])=>({expression})(e,a))", [self, arg])

    def json_value(self):
        return self._page._invoke("e=>e", self)

    def dispose(self):
        try:
            self._page.conn.send("Runtime.releaseObject",
                                 {"objectId": self._oid})
        except Error:
            pass


class ElementHandle(JSHandle):
    """a live element, held by its remote object as Playwright holds one"""

    def _js(self, body, arg=None):
        return self._page._invoke(
            "(([e,a])=>{const H=" + _JS + ";" + body + "})", [self, arg])

    def _aim(self, position, force, timeout):
        end = _deadline(timeout or self._page.timeout)
        last: dict = {}
        while True:
            got = self._page._invoke(_AIM, [self, position, force])
            if got.get("gone"):
                raise _Detached("Element is not attached to the DOM")
            if "x" in got:
                return got["x"], got["y"]
            last = got
            if _past(end):
                why = ("<" + last["over"] + "> intercepts pointer events"
                       if last.get("wait") == "hit"
                       else f"element is not {last.get('wait')}")
                raise TimeoutError(f"click: {why}")
            time.sleep(0.05)

    def click(self, button="left", click_count=1, modifiers=None,
              position=None, force=False, timeout=None, delay=0, **_):
        x, y = self._aim(position, force, timeout)
        kb = self._page.keyboard
        for m in modifiers or ():
            kb.down(m)
        self._page.mouse.click(x, y, button, click_count, delay)
        for m in reversed(modifiers or ()):
            kb.up(m)

    def dblclick(self, **kw):
        self.click(click_count=2, **kw)

    def tap(self, position=None, force=False, timeout=None, **_):
        self._page.touchscreen.tap(*self._aim(position, force, timeout))

    def hover(self, position=None, force=False, timeout=None, **_):
        x, y = self._aim(position, force, timeout)
        self._page.mouse.move(x, y)

    def check(self, **kw):
        if not self.is_checked():
            self.click(**kw)
            if not self.is_checked():
                raise Error("Clicking the checkbox did not change its state")

    def uncheck(self, **kw):
        if self.is_checked():
            self.click(**kw)

    def is_checked(self):
        return bool(self._js("return e.checked"))

    def fill(self, value, force=False, timeout=None, **_):
        end = _deadline(timeout or self._page.timeout)
        while True:
            how = self._js(
                "if(!e.isConnected)return 'gone';"
                "if(!H.vis(e)||H.off(e)||e.readOnly)return 'wait';"
                "const t=(e.type||'').toLowerCase();"
                "if(e.nodeName==='INPUT'&&['color','date','time',"
                "'datetime-local','month','range','week'].includes(t)){"
                "e.value=a;e.dispatchEvent(new Event('input',{bubbles:true}));"
                "e.dispatchEvent(new Event('change',{bubbles:true}));"
                "return 'set'}"
                "if(e.nodeName==='INPUT'||e.nodeName==='TEXTAREA'){e.focus();"
                "e.select();return 'type'}"
                "if(e.isContentEditable){e.focus();const r=document"
                ".createRange();r.selectNodeContents(e);const s=getSelection();"
                "s.removeAllRanges();s.addRange(r);return 'type'}"
                "return 'not'", value)
            if how == "gone":
                raise _Detached("Element is not attached to the DOM")
            if how == "not":
                raise Error("Element is not an <input>, <textarea> or"
                            " [contenteditable] element")
            if how != "wait" or force:
                break
            if _past(end):
                raise TimeoutError("fill: the element is not editable")
            time.sleep(0.05)
        if how == "type":
            if value:
                self._page.keyboard.insert_text(value)
            else:
                self._page.keyboard.press("Delete")

    def select_option(self, value=None, label=None, index=None,
                      timeout=None, **_):
        def many(v):
            return [] if v is None else [v] if isinstance(v, (str, int)) \
                else list(v)
        want = {"v": many(value), "l": many(label), "i": many(index)}
        end = _deadline(timeout or self._page.timeout)
        while True:
            got = self._js(
                "if(e.nodeName!=='SELECT')throw new Error("
                "'Element is not a <select> element');"
                "const o=[...e.options],pick=[];"
                "for(const v of a.v){const m=o.find(x=>x.value===v"
                "||x.label===v);if(m)pick.push(m)}"
                "for(const v of a.l){const m=o.find(x=>x.label===v);"
                "if(m)pick.push(m)}"
                "for(const v of a.i){if(o[v])pick.push(o[v])}"
                "const n=a.v.length+a.l.length+a.i.length;"
                "if(n&&!pick.length)return null;"
                "const keep=e.multiple?pick:pick.slice(0,1);"
                "for(const x of o)x.selected=keep.includes(x);"
                "e.dispatchEvent(new Event('input',{bubbles:true}));"
                "e.dispatchEvent(new Event('change',{bubbles:true}));"
                "return keep.map(x=>x.value)", want)
            if got is not None:
                return got
            if _past(end):
                raise TimeoutError(f"select_option: no option {want}")
            time.sleep(0.05)

    def focus(self):
        self._js("e.focus()")

    def press(self, key, **kw):
        self.focus()
        self._page.keyboard.press(key, **kw)

    def type(self, text, **kw):
        self.focus()
        self._page.keyboard.type(text, **kw)

    def scroll_into_view_if_needed(self, **_):
        self._js("e.scrollIntoViewIfNeeded?e.scrollIntoViewIfNeeded(true)"
                 ":e.scrollIntoView({block:'center'})")

    def bounding_box(self):
        return self._js(
            "if(!e.isConnected||!e.getClientRects().length)return null;"
            "const r=e.getBoundingClientRect();"
            "return {x:r.x,y:r.y,width:r.width,height:r.height}")

    def is_visible(self):
        return bool(self._js("return H.vis(e)"))

    def is_hidden(self):
        return not self.is_visible()

    def is_enabled(self):
        return not self._js("return H.off(e)")

    def is_disabled(self):
        return not self.is_enabled()

    def text_content(self):
        return self._js("return e.textContent")

    def inner_text(self):
        return self._js("return e.innerText")

    def inner_html(self):
        return self._js("return e.innerHTML")

    def input_value(self):
        return self._js("return e.value")

    def get_attribute(self, name):
        return self._js("return e.getAttribute(a)", name)

    def query_selector(self, selector):
        return self._page._element(
            "e=>e.querySelector(" + json.dumps(selector) + ")", self)

    def query_selector_all(self, selector):
        return self._page._elements(
            "e=>[...e.querySelectorAll(" + json.dumps(selector) + ")]", self)

    def screenshot(self, path=None, **_):
        box = self.bounding_box()
        return self._page.screenshot(path=path, clip=box)


class Locator:
    """a query run again each time it is used, as Playwright's are; its
    actions are strict (one element or an error), the page's are not"""

    def __init__(self, page, steps, strict=True):
        self.page, self._steps, self._strict = page, steps, strict

    def _then(self, sel=None, has_text=None, nth=None, visible=None):
        return Locator(self.page,
                       [*self._steps, [sel, _text_arg(has_text), nth,
                                       visible]],
                       self._strict)

    def locator(self, selector, has_text=None):
        return Locator(self.page,
                       [*self._steps, *_steps_of(selector, has_text)],
                       self._strict)

    def filter(self, has_text=None, visible=None):
        return self._then(None, has_text, visible=visible)

    @property
    def first(self):
        return self._then(nth=0)

    @property
    def last(self):
        return self._then(nth=-1)

    def nth(self, index):
        return self._then(nth=index)

    def count(self):
        return self.page._invoke(
            "(s=>(" + _JS + ").q(s).length)", self._steps)

    def all(self):
        return [self.nth(i) for i in range(self.count())]

    def _handle(self, wait=True, timeout=None):
        """the one element (the first, for a page's own action), waiting
        for it to exist; None if it does not and `wait` is false"""
        end = _deadline(timeout or self.page.timeout)
        while True:
            n = self.count()
            if n > 1 and self._strict:
                raise Error(f"strict mode violation: {self._steps} resolved"
                            f" to {n} elements")
            if n:
                h = self.page._element(
                    "(s=>(" + _JS + ").q(s)[0])", self._steps)
                if h is not None:
                    return h
            if not wait:
                return None
            if _past(end):
                raise TimeoutError(f"waiting for locator {self._steps}")
            time.sleep(0.05)

    def element_handle(self, timeout=None):
        return self._handle(timeout=timeout)

    def wait_for(self, state="visible", timeout=None):
        end = _deadline(timeout or self.page.timeout)
        while True:
            h = self._handle(wait=False)
            ok = {"attached": h is not None, "detached": h is None,
                  "visible": h is not None and h.is_visible(),
                  "hidden": h is None or not h.is_visible()}[state]
            if ok:
                return
            if _past(end):
                raise TimeoutError(f"locator {self._steps} never {state}")
            time.sleep(0.05)

    def is_visible(self):
        h = self._handle(wait=False)
        return h is not None and h.is_visible()

    def is_hidden(self):
        return not self.is_visible()

    def _do(self, name, timeout, *a, **kw):
        """the handle's `name` on the element, found again if it is
        replaced before it is ready (as Playwright retries)"""
        end = _deadline(timeout or self.page.timeout)
        while True:
            left = max(1.0, (end - time.monotonic()) * 1000)
            fn = getattr(self._handle(timeout=left), name)
            try:
                return fn(*a, timeout=left, **kw) if name in _TIMED \
                    else fn(*a, **kw)
            except _Detached:
                if _past(end):
                    raise TimeoutError(f"{name}: {self._steps} kept being"
                                       " replaced") from None

    def __getattr__(self, name):
        # every other action waits for its element and is the handle's
        if name.startswith("_") or not hasattr(ElementHandle, name):
            raise AttributeError(name)
        return lambda *a, timeout=None, **kw: self._do(name, timeout, *a,
                                                       **kw)


_TIMED = {"click", "dblclick", "tap", "hover", "fill", "select_option",
          "check", "uncheck"}


# ----------------------------------------------------------------- page


def _value(res):
    """a CDP RemoteObject as the Python value Playwright gives back"""
    if "unserializableValue" in res:
        u = res["unserializableValue"]
        return {"NaN": float("nan"), "Infinity": float("inf"),
                "-Infinity": float("-inf"), "-0": -0.0}.get(u, u)
    return res.get("value")


def _is_fn(src):
    return bool(re.match(
        r"^(async\s*)?(function\b|\([^()]*\)\s*=>"
        r"|[A-Za-z_$][\w$]*\s*=>)", src))


class Page:
    def __init__(self, ctx, tid):
        self.context = ctx
        self.target_id = tid
        self._ws_url = f"ws://127.0.0.1:{ctx.browser.port}/devtools/page/{tid}"
        self.conn = _Conn(self._ws_url)
        self.keyboard = Keyboard(self)
        self.mouse = Mouse(self)
        self.touchscreen = Touchscreen(self)
        self.timeout = ctx.timeout
        self.routes: list = []
        self._listeners: dict = {}
        self._choosers: list = []
        self._closed = False
        # the load event, and DOMContentLoaded
        self._loaded = (threading.Event(), threading.Event())
        on = self.conn.on
        on("Runtime.exceptionThrown", self._exception)
        on("Page.loadEventFired", lambda p: self._loaded[0].set())
        on("Page.domContentEventFired", lambda p: self._loaded[1].set())
        on("Fetch.requestPaused", self._paused)
        on("Page.javascriptDialogOpening", self._dialog)
        on("Network.requestWillBeSent", self._request)
        on("Page.fileChooserOpened", self._chooser)
        on("Runtime.consoleAPICalled", self._console)
        send = self.conn.send
        send("Page.enable")
        send("Runtime.enable")
        send("Network.enable")
        for src in ctx.scripts:
            send("Page.addScriptToEvaluateOnNewDocument", {"source": src})
        self.set_viewport_size(ctx.viewport)
        if ctx.touch:
            send("Emulation.setTouchEmulationEnabled", {"enabled": True})
        send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        self._media()
        if not ctx.js:
            send("Emulation.setScriptExecutionDisabled", {"value": True})
        self._intercept()

    # -- events

    def on(self, event, fn):
        self._listeners.setdefault(event, []).append(fn)

    def remove_listener(self, event, fn):
        if fn in self._listeners.get(event, ()):
            self._listeners[event].remove(fn)

    def _emit(self, event, value):
        for fn in list(self._listeners.get(event, ())):
            fn(value)

    def _exception(self, p):
        d = p.get("exceptionDetails", {})
        ex = d.get("exception") or {}
        self._emit("pageerror", Error(ex.get("description")
                                      or d.get("text") or "error"))

    def _request(self, p):
        if self._listeners.get("request"):
            self._emit("request", Request(p["request"], p.get("type"),
                                          self, p.get("requestId")))

    def _console(self, p):
        if self._listeners.get("console"):
            text = " ".join(str(_value(a)) if "value" in a
                            else a.get("description", "")
                            for a in p.get("args", ()))
            self._emit("console", type("ConsoleMessage", (), {
                "type": p.get("type"), "text": text})())

    def _dialog(self, p):
        # with no listener, as Playwright: a beforeunload is accepted (a
        # reload past the leave guard would hang) and the rest dismissed
        if self._listeners.get("dialog"):
            self._emit("dialog", Dialog(self, p))
        else:
            self.conn.send("Page.handleJavaScriptDialog",
                           {"accept": p.get("type") == "beforeunload"})

    def _chooser(self, p):
        if self._choosers:
            self._choosers.pop(0).put(FileChooser(self, p))

    def _paused(self, p):
        url = p["request"]["url"]
        # the page's routes before the context's; the last added first
        for _, match, handler in [*reversed(self.routes),
                                  *reversed(self.context.routes)]:
            if match(url):
                try:
                    handler(Route(self, p))
                except Exception:
                    # a request left paused would hang its page
                    self.conn.send("Fetch.continueRequest",
                                   {"requestId": p["requestId"]})
                    raise
                return
        self.conn.send("Fetch.continueRequest", {"requestId": p["requestId"]})

    def _intercept(self):
        if self.routes or self.context.routes:
            # as Playwright: with routes on, nothing comes from the cache
            # unseen by them
            self.conn.send("Network.setCacheDisabled", {"cacheDisabled": True})
            self.conn.send("Fetch.enable", {"patterns": [{"urlPattern": "*"}]})

    def _media(self):
        self.conn.send("Emulation.setEmulatedMedia", {"features": [
            {"name": k, "value": v} for k, v in self.context.media.items()
            if v is not None]})

    def emulate_media(self, media=None, color_scheme=None,
                      reduced_motion=None, forced_colors=None):
        for k, v in (("prefers-color-scheme", color_scheme),
                     ("prefers-reduced-motion", reduced_motion),
                     ("forced-colors", forced_colors)):
            if v is not None:
                self.context.media[k] = v
        self._media()

    # -- set-up

    def route(self, url, handler, times=None):
        self.routes.append((url, _matcher(url), handler))
        self._intercept()

    def unroute(self, url, handler=None):
        self.routes = [r for r in self.routes if not (
            r[0] == url and handler in (None, r[2]))]

    def add_init_script(self, script=None, path=None):
        src = Path(path).read_text(encoding="utf-8") if path else script
        self.conn.send("Page.addScriptToEvaluateOnNewDocument",
                       {"source": src})

    def set_viewport_size(self, viewport_size):
        self.viewport_size = dict(viewport_size)
        w, h = viewport_size["width"], viewport_size["height"]
        self.conn.send("Emulation.setDeviceMetricsOverride", {
            "width": w, "height": h, "screenWidth": w, "screenHeight": h,
            "deviceScaleFactor": self.context.scale,
            "mobile": self.context.mobile})
        if self.context.touch:
            # a window that holds the screen, bars and all: a page cannot
            # preventDefault a touch that is below its real window
            of = self.conn.send("Browser.getWindowForTarget")["windowId"]
            self.conn.send("Browser.setWindowBounds", {
                "windowId": of, "bounds": {"width": w, "height": h + 300}})

    def set_default_timeout(self, ms):
        self.timeout = ms

    def add_style_tag(self, content=None, path=None, url=None):
        css = Path(path).read_text(encoding="utf-8") if path else content
        return self._element(
            "c=>{const s=document.createElement('style');s.textContent=c;"
            "(document.head||document.documentElement).appendChild(s);"
            "return s}", css)

    def add_script_tag(self, content=None, path=None, url=None, type=""):  # noqa: A002
        js = Path(path).read_text(encoding="utf-8") if path else content
        return self._element(
            "([c,t])=>{const s=document.createElement('script');"
            "if(t)s.type=t;s.textContent=c;"
            "(document.head||document.documentElement).appendChild(s);"
            "return s}", [js, type])

    # -- navigation

    def _arrive(self, wait_until, timeout, what):
        # "domcontentloaded" is what a test asks for when something it
        # holds (a CDN that never answers) would hold the load event too
        if wait_until == "commit":
            return
        ev = self._loaded[wait_until == "domcontentloaded"]
        if not ev.wait((timeout or self.timeout) / 1000):
            raise TimeoutError(f"{what}: the page never reached"
                               f" {wait_until}")
        if wait_until == "networkidle":
            time.sleep(0.5)

    def goto(self, url, wait_until="load", timeout=None, **_):
        for ev in self._loaded:
            ev.clear()
        result = self.conn.send("Page.navigate", {"url": url})
        if result.get("errorText"):
            raise Error(f"navigation failed: {result['errorText']}")
        # a change of the hash alone has no load to wait for
        if result.get("loaderId") is not None:
            self._arrive(wait_until, timeout, "goto")

    def reload(self, wait_until="load", timeout=None, **_):
        for ev in self._loaded:
            ev.clear()
        self.conn.send("Page.reload", {})
        self._arrive(wait_until, timeout, "reload")

    def wait_for_load_state(self, state="load", timeout=None):
        want = {"load": "r==='complete'", "networkidle": "r==='complete'",
                "domcontentloaded": "r!=='loading'"}[state]
        self.wait_for_function(f"(r=>{want})(document.readyState)",
                               timeout=timeout)
        if state == "networkidle":
            time.sleep(0.5)

    @property
    def url(self):
        for t in self.context.browser.conn.send(
                "Target.getTargets")["targetInfos"]:
            if t["targetId"] == self.target_id:
                return t["url"]
        return ""

    def title(self):
        return self.evaluate("document.title")

    def content(self):
        return self.evaluate("document.documentElement.outerHTML")

    def bring_to_front(self):
        self.conn.send("Page.bringToFront")

    def is_closed(self):
        return self._closed

    def close(self, **_):
        self._closed = True
        try:
            self.context.browser.conn.send("Target.closeTarget",
                                           {"targetId": self.target_id})
        except Error:
            pass
        self.conn.close()
        if self in self.context.pages:
            self.context.pages.remove(self)

    # -- script

    def _run(self, src, by_value=True):
        r = self.conn.send("Runtime.evaluate", {
            "expression": src, "awaitPromise": True,
            "returnByValue": by_value, "userGesture": True}, timeout=300)
        return self._result(r)

    def _result(self, r):
        if r.get("exceptionDetails"):
            d = r["exceptionDetails"]
            raise Error(((d.get("exception") or {}).get("description")
                         or d.get("text") or "")[:1500])
        return r.get("result", {})

    def _invoke(self, fn, arg=None, by_value=True):
        """call the JS function source `fn` with `arg`, which may hold
        handles; the CDP result object when not `by_value`"""
        objs: list = []

        def strip(v):
            if isinstance(v, JSHandle):
                objs.append(v._oid)
                return {"__jvh": len(objs) - 1}
            if isinstance(v, (list, tuple)):
                return [strip(x) for x in v]
            if isinstance(v, dict):
                return {k: strip(x) for k, x in v.items()}
            return v
        plain = strip(arg)
        if not objs:
            res = self._run(f"({fn})({json.dumps(plain)})", by_value)
        else:
            decl = ("function(a,...h){const f=v=>v===null||typeof v!=="
                    "'object'?v:Array.isArray(v)?v.map(f):'__jvh' in v?"
                    "h[v.__jvh]:Object.fromEntries(Object.entries(v).map("
                    f"([k,x])=>[k,f(x)]));return ({fn})(f(a))}}")
            res = self._result(self.conn.send("Runtime.callFunctionOn", {
                "functionDeclaration": decl, "objectId": objs[0],
                "arguments": [{"value": plain},
                              *({"objectId": o} for o in objs)],
                "awaitPromise": True, "returnByValue": by_value,
                "userGesture": True}, timeout=300))
        return _value(res) if by_value else res

    def evaluate(self, expression, arg=None):
        """as Playwright: the expression's value -- or, when it is a
        function, what calling it with `arg` gives"""
        src = expression.strip()
        if re.match(r"^(async\s*)?function[\s(]", src):
            src = f"({src})"
        if not _is_fn(src):
            res = self._run(src, by_value=True)
            if res.get("type") != "function":
                return _value(res)
        return self._invoke(src, arg)

    def evaluate_handle(self, expression, arg=None):
        res = self._invoke(expression if _is_fn(expression.strip())
                           else f"()=>({expression})", arg, by_value=False)
        return self._wrap(res)

    def _wrap(self, res):
        if res.get("subtype") == "null" or res.get("type") == "undefined":
            return None
        cls = ElementHandle if res.get("subtype") == "node" else JSHandle
        return cls(self, res["objectId"])

    def _element(self, fn, arg=None):
        return self._wrap(self._invoke(fn, arg, by_value=False))

    def _elements(self, fn, arg=None):
        res = self._invoke(fn, arg, by_value=False)
        props = self.conn.send("Runtime.getProperties", {
            "objectId": res["objectId"], "ownProperties": True})["result"]
        out = [(int(p["name"]), ElementHandle(self, p["value"]["objectId"]))
               for p in props if p["name"].isdigit()]
        return [h for _, h in sorted(out, key=lambda x: x[0])]

    def wait_for_function(self, expression, arg=None, timeout=None,
                          polling=None):
        end = _deadline(timeout or self.timeout)
        last: Exception | None = None
        src = expression.strip()
        if re.match(r"^(async\s*)?function[\s(]", src):
            src = f"({src})"
        fn = src if _is_fn(src) else f"()=>({src})"
        # truthy as the PAGE sees it, as Playwright judges it: a function
        # or an element is truthy there and comes back to Python empty
        # (Playwright hands back a handle, never falsy)
        probe = f"async a=>{{const v=await ({fn})(a);return v?[1,v]:[0]}}"
        while True:
            try:
                got = self._invoke(probe, arg)
                if got and got[0]:
                    return got[1] if got[1] else True
            except Error as e:  # mid-navigation, say: try again
                last = e
            if _past(end):
                raise TimeoutError(f"wait_for_function {expression[:200]}"
                                   f" {last or ''}")
            time.sleep(polling / 1000 if isinstance(polling, (int, float))
                       else 0.05)

    def wait_for_timeout(self, timeout):
        time.sleep(timeout / 1000)

    # -- elements

    def locator(self, selector, has_text=None):
        return Locator(self, _steps_of(selector, has_text))

    def _first(self, selector, timeout=None):
        return self._loose(selector)._handle(timeout=timeout)

    def _loose(self, selector):
        # a page's own actions take the first match, not the only one
        return Locator(self, _steps_of(selector), strict=False)

    def query_selector(self, selector):
        return self._element(
            "s=>(" + _JS + ").q(s)[0]||null", _steps_of(selector))

    def query_selector_all(self, selector):
        return self._elements(
            "s=>(" + _JS + ").q(s)", _steps_of(selector))

    def wait_for_selector(self, selector, state="visible", timeout=None):
        loc = self._loose(selector)
        loc.wait_for(state, timeout)
        return loc._handle(wait=False) if state in ("attached", "visible") \
            else None

    def click(self, selector, timeout=None, **kw):
        self._loose(selector)._do("click", timeout, **kw)

    def dblclick(self, selector, timeout=None, **kw):
        self._loose(selector)._do("dblclick", timeout, **kw)

    def tap(self, selector, timeout=None, **kw):
        self._loose(selector)._do("tap", timeout, **kw)

    def hover(self, selector, timeout=None, **kw):
        self._loose(selector)._do("hover", timeout, **kw)

    def check(self, selector, timeout=None, **kw):
        self._loose(selector)._do("check", timeout, **kw)

    def uncheck(self, selector, timeout=None, **kw):
        self._loose(selector)._do("uncheck", timeout, **kw)

    def fill(self, selector, value, timeout=None, **kw):
        self._loose(selector)._do("fill", timeout, value, **kw)

    def select_option(self, selector, value=None, timeout=None, **kw):
        return self._loose(selector)._do("select_option", timeout, value,
                                         **kw)

    def focus(self, selector, timeout=None):
        self._first(selector, timeout).focus()

    def press(self, selector, key, timeout=None, **kw):
        self._first(selector, timeout).press(key, **kw)

    def type(self, selector, text, timeout=None, **kw):  # noqa: A003
        self._first(selector, timeout).type(text, **kw)

    def text_content(self, selector, timeout=None):
        return self._first(selector, timeout).text_content()

    def inner_text(self, selector, timeout=None):
        return self._first(selector, timeout).inner_text()

    def inner_html(self, selector, timeout=None):
        return self._first(selector, timeout).inner_html()

    def input_value(self, selector, timeout=None):
        return self._first(selector, timeout).input_value()

    def get_attribute(self, selector, name, timeout=None):
        return self._first(selector, timeout).get_attribute(name)

    def is_visible(self, selector):
        h = self.query_selector(selector)
        return h is not None and h.is_visible()

    def is_hidden(self, selector):
        return not self.is_visible(selector)

    def is_enabled(self, selector, timeout=None):
        return self._first(selector, timeout).is_enabled()

    def is_disabled(self, selector, timeout=None):
        return not self.is_enabled(selector, timeout)

    def is_checked(self, selector, timeout=None):
        return self._first(selector, timeout).is_checked()

    def eval_on_selector(self, selector, expression, arg=None):
        return self._first(selector).evaluate(expression, arg)

    def eval_on_selector_all(self, selector, expression, arg=None):
        h = self._element("s=>[...document.querySelectorAll(s)]", selector)
        return h.evaluate(expression, arg)

    # -- waiting on the browser

    def expect_download(self, timeout=None):
        browser = self.context.browser
        dl = Download(self.context)
        browser._downloads.append(dl)
        end = _deadline(timeout or self.timeout)

        def wait():
            if not dl.began.wait(max(0.0, end - time.monotonic())):
                browser._downloads.remove(dl)
                raise TimeoutError("expect_download: none began")
            return dl
        return _Expect(wait)

    def expect_file_chooser(self, timeout=None):
        box: queue.Queue = queue.Queue()
        self._choosers.append(box)
        self.conn.send("Page.setInterceptFileChooserDialog", {"enabled": True})

        def wait():
            try:
                return box.get(timeout=(timeout or self.timeout) / 1000)
            except queue.Empty:
                raise TimeoutError("expect_file_chooser: none opened") \
                    from None
            finally:
                if box in self._choosers:
                    self._choosers.remove(box)
                if not self._choosers:
                    self.conn.send("Page.setInterceptFileChooserDialog",
                                   {"enabled": False})
        return _Expect(wait)

    def expect_popup(self, timeout=None):
        return self.context.expect_page(timeout)

    def screenshot(self, path=None, clip=None, full_page=False, **_):
        params: dict = {"format": "png"}
        if clip:
            params["clip"] = {**clip, "scale": 1}
        if full_page:
            params["captureBeyondViewport"] = True
        data = base64.b64decode(
            self.conn.send("Page.captureScreenshot", params)["data"])
        if path:
            Path(path).write_bytes(data)
        return data


class _Playwright:
    def __init__(self):
        self.chromium = BrowserType()

    def start(self):
        return self

    def stop(self):
        # as Playwright's driver stopping: what it launched goes with it
        for b in self.chromium.launched:
            b.close()
        self.chromium.launched.clear()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.stop()


def sync_playwright():
    return _Playwright()
