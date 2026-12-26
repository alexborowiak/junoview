"""The phone remote: a phone on the presenter's network moves the show.

While presenting, the editor's Phone remote control can start a small
server of its own, separate from the app's: it listens on the network
only once the presenter presses "Let a phone on this network connect",
and never by default. It knows one random key, which is in the address
the QR code carries, and with it serves one page
(``assets/html/remote.html``), the slide number and the current slide's
speaker notes as text, and takes two presses, Next and Back. It reads and
writes no file and runs nothing. It stops when the presenter stops it, or
a minute after the editor last asked (its window was closed).

The app's own server stays on 127.0.0.1. The editor reaches this one
through it (``/api/remotestart``, ``/api/remotesync``,
``/api/remotestop``), with the app's token; the phone never sees that
token and cannot reach the app.
"""

from __future__ import annotations

import http.server
import json
import secrets
import socket
import socketserver
import threading
import time
import urllib.parse
from typing import Any

from .. import assets
from .live import lan_address

PORT = 8790          # tried first, so the address is the same most days
QUEUE_MAX = 8        # presses held for the editor to take
TRIES = 30           # wrong keys from one address before it is turned away
NOTES_MAX = 20000    # characters of notes passed on
TITLE_MAX = 200
BODY_MAX = 1024      # a press is a few bytes
IDLE = 60            # seconds without the editor asking before it stops
WATCH = 5            # how often that is checked
QUIET = 20           # seconds a connection may say nothing
# the phone's page loads nothing from anywhere, and runs only its own script
_CSP = ("default-src 'none'; script-src 'unsafe-inline'; "
        "style-src 'unsafe-inline'; connect-src 'self'; img-src data:; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


class RemoteState:
    """What the phone is shown and what it pressed, shared by the phone's
    requests and the editor's."""

    def __init__(self, key: str) -> None:
        self.key = key
        self.lock = threading.Lock()
        self.show: dict[str, Any] = {"on": False, "n": 0, "of": 0,
                                     "title": "", "notes": ""}
        self.presses: list[str] = []
        self.phone_at = 0.0
        self.editor_at = time.time()
        self.misses: dict[str, int] = {}

    def update(self, show: Any) -> list[str]:
        """The editor's side: what the show is at now. Hands back the
        presses made since it last asked, oldest first."""
        s = show if isinstance(show, dict) else {}

        def count(v: Any) -> int:
            return v if isinstance(v, int) and 0 <= v < 100000 else 0

        clean = {"on": bool(s.get("on")), "n": count(s.get("n")),
                 "of": count(s.get("of")),
                 "title": str(s.get("title") or "")[:TITLE_MAX],
                 "notes": str(s.get("notes") or "")[:NOTES_MAX]}
        with self.lock:
            self.show = clean
            self.editor_at = time.time()
            taken, self.presses = self.presses, []
        return taken

    def editor_ago(self) -> float:
        """Seconds since the editor last said where the show is."""
        with self.lock:
            return time.time() - self.editor_at

    def press(self, what: str) -> bool:
        """The phone's side: Next or Back, kept until the editor asks."""
        if what not in ("next", "back"):
            return False
        with self.lock:
            if len(self.presses) >= QUEUE_MAX:
                self.presses.pop(0)
            self.presses.append(what)
            self.phone_at = time.time()
        return True

    def seen(self) -> dict[str, Any]:
        """What the phone is shown; asking is how it is known to be there."""
        with self.lock:
            self.phone_at = time.time()
            return dict(self.show)

    def phone_ago(self) -> float:
        """Seconds since the phone last asked, or -1 if it never has."""
        with self.lock:
            return -1.0 if not self.phone_at else time.time() - self.phone_at

    def missed(self, who: str) -> bool:
        """One more wrong key from `who`; True once there were too many."""
        with self.lock:
            self.misses[who] = self.misses.get(who, 0) + 1
            return self.misses[who] > TRIES

    def turned_away(self, who: str) -> bool:
        with self.lock:
            return self.misses.get(who, 0) > TRIES


def make_handler(state: RemoteState) -> type:
    page = assets.remote_html().encode("utf-8")

    class Handler(http.server.BaseHTTPRequestHandler):
        # a connection that says nothing is let go, not held open
        timeout = QUIET

        def log_message(self, *args: Any) -> None:
            pass

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", _CSP)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj: Any, code: int = 200) -> None:
            self._send(code, json.dumps(obj).encode("utf-8"),
                       "application/json; charset=utf-8")

        def _route(self) -> str | None:
            """The part of the path after a right key: '' for the page,
            'state' or 'go'. None for anything else, counted against the
            asker's address when the key was wrong."""
            who = self.client_address[0]
            if state.turned_away(who):
                return None
            path = urllib.parse.urlsplit(self.path).path
            bits = path.strip("/").split("/")
            if len(bits) < 2 or bits[0] != "r":
                return None
            if not secrets.compare_digest(
                    bits[1].encode("utf-8", "surrogateescape"),
                    state.key.encode("ascii")):
                state.missed(who)
                return None
            rest = "/".join(bits[2:])
            return rest if rest in ("", "state", "go") else None

        def do_GET(self) -> None:
            rest = self._route()
            if rest == "":
                self._send(200, page, "text/html; charset=utf-8")
            elif rest == "state":
                self._json(state.seen())
            else:
                self._json({"error": "not found"}, 404)

        def do_POST(self) -> None:
            if self._route() != "go":
                self._json({"error": "not found"}, 404)
                return
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if not 0 <= n <= BODY_MAX:
                    raise ValueError("too long")
                body = json.loads(self.rfile.read(n) or b"{}")
                what = body.get("go") if isinstance(body, dict) else None
            except ValueError:
                self._json({"error": "bad body"}, 400)
                return
            if not state.press(str(what or "")):
                self._json({"error": "Next or Back only"}, 400)
                return
            self._json({"ok": True})

    return Handler


class _RemoteServer(http.server.ThreadingHTTPServer):
    """No reverse-DNS lookup at bind, and room for more connections to
    wait (see app.py's _Server)."""

    daemon_threads = True
    request_queue_size = 128

    def server_bind(self) -> None:
        socketserver.TCPServer.server_bind(self)
        host, port = self.server_address[:2]
        self.server_name = str(host)
        self.server_port = int(port)


class RemoteRunning:
    def __init__(self, srv: _RemoteServer, state: RemoteState,
                 address: str) -> None:
        self.srv, self.state, self.address = srv, state, address

    @property
    def url(self) -> str:
        return (f"http://{self.address}:{self.srv.server_address[1]}"
                f"/r/{self.state.key}")

    def stop(self) -> None:
        self.srv.shutdown()
        self.srv.server_close()


def network_address() -> str:
    """This computer's address on its network, or '' when it has none a
    phone could reach."""
    ip = lan_address()
    if ip:
        return ip
    try:
        ip = socket.gethostbyname(socket.gethostname())
    except OSError:
        return ""
    return "" if ip.startswith("127.") else ip


def start_remote(host: str = "0.0.0.0",
                 address: str | None = None) -> RemoteRunning:
    """Bind (on PORT, else any free port) and serve in a daemon thread.
    `address` is what the phone is told to open; the network's own by
    default."""
    state = RemoteState(secrets.token_urlsafe(8))
    handler = make_handler(state)
    try:
        srv = _RemoteServer((host, PORT), handler)
    except OSError:
        srv = _RemoteServer((host, 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return RemoteRunning(srv, state, address or network_address()
                         or "127.0.0.1")


_RUN: dict[str, RemoteRunning] = {}
_LOCK = threading.Lock()


def remote_start() -> dict[str, Any]:
    """The presenter's "Let a phone on this network connect": the one way
    the remote starts listening on the network. Nothing starts when this
    computer has no network address a phone could reach."""
    with _LOCK:
        if "run" not in _RUN:
            address = network_address()
            if not address:
                return {"running": False, "lan": False}
            _RUN["run"] = run = start_remote("0.0.0.0", address)
            threading.Thread(target=_watch, args=(run,), daemon=True).start()
    return remote_status()


def _watch(run: RemoteRunning) -> None:
    """Stop the remote once the editor has stopped asking (its window was
    closed): nothing is left listening on the network without it."""
    while True:
        time.sleep(WATCH)
        with _LOCK:
            if _RUN.get("run") is not run:
                return
            if run.state.editor_ago() > IDLE:
                _RUN.pop("run")
                run.stop()
                return


def remote_status() -> dict[str, Any]:
    run = _RUN.get("run")
    if run is None:
        return {"running": False, "lan": bool(network_address())}
    return {"running": True, "lan": True, "url": run.url,
            "phone": round(run.state.phone_ago(), 1)}


def remote_sync(show: Any) -> dict[str, Any]:
    """The editor's poll while the remote is on: it says where the show
    is and takes the presses made since."""
    run = _RUN.get("run")
    if run is None:
        return {"running": False}
    go = run.state.update(show)
    return {"running": True, "go": go,
            "phone": round(run.state.phone_ago(), 1)}


def remote_stop() -> dict[str, Any]:
    """Stop letting a phone connect: the network listener closes."""
    with _LOCK:
        run = _RUN.pop("run", None)
        if run is not None:
            run.stop()
    return {"running": False}
