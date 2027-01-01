"""The HTTP surface of the local app.

A single handler factory closed over the app state. Requests are same-origin and
token-guarded: this server can read and write files, so it must never answer to
a page it did not serve.
"""

from __future__ import annotations

import base64
import html
import http.server
import json
import re
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from contextlib import nullcontext
from pathlib import Path
from typing import Any

from .._write import replace_text
from ..notebook.deck_pack import UNPACKED_CAP, escape_surrogates, is_packed
from ..notebook.deck_pack import dumps as deck_dumps
from ..notebook.loader import (
    fetch_url_bytes,
    is_url,
    normalize_nb_url,
    stem_for,
    url_stem,
)
from ..notebook.outputs import held_key, held_outputs
from ..notebook.parser import parse_notebook
from ..notebook.pptx_read import (
    PPTX_CAP,
    is_pptx_name,
    read_pptx,
    read_pptx_b64,
)
from ..notebook.presentations import (
    as_presentations,
    folder_bundle,
    is_deck_folder,
)
from ..notebook.repo_trace import (
    as_cells,
    as_names,
    local_imports,
    max_chars,
    notebook_code,
    trace_repository,
    trace_request,
)
from ..notebook.sources import (
    EMBED_CAP,
    IMG_MIME,
    NOT_AN_IMAGE,
    SOURCE_SUFFIXES,
    doc_from_bytes,
    doc_from_text,
    with_pictures,
)
from ..render.highlight import highlight_trace
from ..render.items import render_item
from ..render.page import render_shell
from ..render.static import static_file
from .exports import export_folder, reveal, write_export
from .notebook_edit import (
    _store_version,
    _versions_dir,
    insert_note_cell,
    note_in_place,
)
from .shells import local_shell, local_source, url_shell, warm_local
from .state import (
    StaleWrite,
    _app_page,
    _AppState,
    _is_deck_file,
    _list_dir,
    _openable_name,
    emb_payload,
)
from .vcs import (
    CELL_HISTORY_COMMITS,
    _git_branches,
    _git_cell_version,
    _git_commit_file,
    _git_file_log,
    _git_info,
    _git_logbook_sides,
    _git_rel_path,
    _git_repo_files,
    _git_show_bytes,
    _git_version_items,
)

#: The first bytes each format must start with. A suffix is what the user
#: typed; this is what the file actually is, and the two disagreeing is how
#: a mistyped path ships the wrong file's bytes into a deck that then gets
#: shared. SVG has no magic number, so it is checked by parsing instead;
#: webp and avif are containers whose heads are not a fixed prefix, and are
#: the known gap (a test names them, so a third cannot join them quietly).
_IMG_MAGIC = {
    "image/png": [b"\x89PNG\r\n\x1a\n"],
    "image/jpeg": [b"\xff\xd8\xff"],
    "image/gif": [b"GIF87a", b"GIF89a"],
    "image/bmp": [b"BM"],
}


def resolve_image_path(root: Path, raw: str) -> Path:
    """A path that must be an image, small enough to embed.

    This gate matters. Every other content-returning route is held to a
    suffix or a name (.ipynb, SOURCE_SUFFIXES, ``*.junoview*``); a route that
    returned whatever bytes it was pointed at would take what a page can read
    from ten document extensions to every file the account can open. Held to
    ``IMG_MIME`` it adds no reach: ``/api/open`` already makes the server
    read an arbitrary absolute-path image and base64 it into the page, since
    that is how a .md or .tex embeds its figures.

    There is deliberately no root sandbox: a deck legitimately draws on a
    figure in a sibling folder or on a share, and no existing route confines
    a path either.
    """
    f = Path(raw).expanduser()
    if not f.is_absolute():
        f = root / f
    f = f.resolve()
    if not f.exists() or not f.is_file():
        raise FileNotFoundError(f"{f} not found")
    mime = IMG_MIME.get(f.suffix.lower())
    if not mime:
        what = NOT_AN_IMAGE.get(f.suffix.lower())
        raise ValueError(
            f"{f.name} is {what} \u2014 not a picture a slide can show"
            if what else f"{f.name} is not a picture Junoview can read")
    size = f.stat().st_size
    if size > EMBED_CAP:
        raise ValueError(
            f"{f.name} is {size // (1024 * 1024)} MB, over the "
            f"{EMBED_CAP // (1024 * 1024)} MB limit for a picture")
    return f


def read_image_at(root: Path, raw_path: Any) -> dict:
    """Hand back one picture as a data URI, so the deck can keep the bytes
    rather than an address that only resolves on this machine.

    A path in an ``<img>`` cannot work from the app: every spelling of a
    computer path resolves to a ``file:`` URL, and an http document may
    not load one as a subresource. So the Insert menu's "a file path or a
    URL" was telling the truth about half of itself; this is the other
    half, and it is also what lets such a picture be embedded.
    """
    raw = str(raw_path or "").strip().strip('"')
    if not raw:
        raise ValueError("no path given")
    if is_url(raw):
        # http(s) already loads in an <img>; fetching it here would make
        # the server a proxy reachable from the page, which is a new
        # capability and a readable SSRF from loopback, not this one.
        raise ValueError(
            "a web address is loaded by the page itself, not read from disk")
    f = resolve_image_path(root, raw)
    mime = IMG_MIME[f.suffix.lower()]
    data = f.read_bytes()
    heads = _IMG_MAGIC.get(mime)
    if heads and not any(data.startswith(h) for h in heads):
        raise ValueError(
            f"{f.name} is named like {mime.split('/')[-1]} but its "
            "contents are not")
    if mime == "image/svg+xml":
        try:
            ET.fromstring(data)
        except Exception as e:              # noqa: BLE001 -- shown in the UI
            raise ValueError(f"{f.name} is not valid SVG: {e}") from e
    return {"name": f.name, "path": str(f),
            "src": f"data:{mime};base64,"
                   + base64.b64encode(data).decode("ascii")}


def read_pdf_at(root: Path, raw_path: Any) -> dict:
    """One PDF from a path on this computer, its bytes as base64, for a path
    typed into the Open dialog: the page draws its pages.

    Held to the one suffix and to what a PDF starts with, as the picture and
    PowerPoint routes are held to theirs. The file is never written to.
    """
    raw = str(raw_path or "").strip().strip('"')
    if not raw:
        raise ValueError("no path given")
    if is_url(raw):
        raise ValueError(
            "a web address is loaded by the page itself, not read from disk")
    f = Path(raw).expanduser()
    if not f.is_absolute():
        f = root / f
    f = f.resolve()
    if f.suffix.lower() != ".pdf":
        raise ValueError(f"{f.name} is not a PDF")
    if not f.exists() or not f.is_file():
        raise FileNotFoundError(f"{f} not found")
    size = f.stat().st_size
    if size > PPTX_CAP:
        raise ValueError(
            f"{f.name} is {size // (1024 * 1024)} MB, over the "
            f"{PPTX_CAP // (1024 * 1024)} MB this will read")
    data = f.read_bytes()
    if b"%PDF-" not in data[:1024]:
        raise ValueError(f"{f.name} is named like a PDF but its contents "
                         "are not")
    return {"name": f.name, "b64": base64.b64encode(data).decode("ascii")}


def read_pptx_at(root: Path, raw_path: Any) -> dict:
    """One PowerPoint deck from a path on this computer, as the editor's own
    item spec plus what was lost, for a .pptx row in the Open dialog or a
    path typed into it.

    Held to the PowerPoint suffixes the way read_image_at is held to
    IMG_MIME: a route that read whatever it was pointed at would have no
    gate. The file is never written to.
    """
    raw = str(raw_path or "").strip().strip('"')
    if not raw:
        raise ValueError("no path given")
    if is_url(raw):
        raise ValueError(
            "a web address is fetched by the page itself, not read from disk")
    f = Path(raw).expanduser()
    if not f.is_absolute():
        f = root / f
    f = f.resolve()
    if not is_pptx_name(f.name):
        raise ValueError(f"{f.name} is not a .pptx file")
    if not f.exists() or not f.is_file():
        raise FileNotFoundError(f"{f} not found")
    size = f.stat().st_size
    if size > PPTX_CAP:
        raise ValueError(
            f"{f.name} is {size // (1024 * 1024)} MB, over the "
            f"{PPTX_CAP // (1024 * 1024)} MB this will read")
    got = read_pptx(f.read_bytes(), f.name)
    return {"name": f.name, "path": str(f), "spec": got["spec"],
            "lost": got["lost"]}


#: A DOI is "10." then a registrant and a slash and a suffix. The route
#: below builds a doi.org URL out of one, so the shape is the gate: it
#: is the difference between a lookup and an open proxy.
_DOI_RE = re.compile(r"^10\.\d{4,9}/[^\s?#]+$")
#: doi.org answers content negotiation with BibTeX, which is exactly the
#: format the deck already reads. 64 KB is far more than any entry.
DOI_CAP = 64 * 1024

#: The largest single ``.junoview`` file the app hands to the page, as it
#: is on disk.
DECK_FILE_CAP = 64 * 1024 * 1024
#: ...and, for a file this server reads itself (a project folder's), the
#: most its long strings may come to once each is back everywhere the file
#: uses it (``deck_pack.unpack``'s ``limit``): sixteen times the file cap
#: above. The number is ``deck_pack``'s, where the loader and the command
#: line read it too.
DECK_UNPACKED_CAP = UNPACKED_CAP


def fetch_doi(doi: str) -> dict:
    """One DOI -> its BibTeX, from doi.org.

    Together with frame_check, this is the only outbound fetch this server
    makes, and it is allowed for a reason: everything else here reads the
    user's own disk, and a rendered deck touches the network only for the
    pinned CDNs. A citation lookup cannot be done offline, the user asks for
    it by typing a DOI, and the reach is held to one host and one URL shape,
    so it is a lookup, not a proxy the page could be talked into pointing
    anywhere.
    """
    d = str(doi or "").strip()
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d, flags=re.I)
    d = re.sub(r"^doi:\s*", "", d, flags=re.I)
    if not _DOI_RE.match(d):
        raise ValueError(
            f"{d or 'that'} is not a DOI -- they start \"10.\" and then "
            "a slash")
    url = "https://doi.org/" + urllib.parse.quote(d, safe="/:._-()")
    req = urllib.request.Request(url, headers={
        "Accept": "application/x-bibtex; charset=utf-8",
        "User-Agent": "Junoview/citation-lookup",
    })
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read(DOI_CAP + 1)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise ValueError(f"doi.org does not know {d}") from e
        raise ValueError(f"doi.org answered {e.code}") from e
    except OSError as e:
        raise ValueError(f"could not reach doi.org: {e}") from e
    if len(raw) > DOI_CAP:
        raise ValueError("doi.org sent more than a citation could be")
    text = raw.decode("utf-8", errors="replace")
    if "@" not in text:
        raise ValueError("doi.org sent no BibTeX for that DOI")
    return {"doi": d, "bibtex": text}


#: how long the frame check waits for a page
FRAME_CHECK_TIMEOUT = 8


def frame_check(url: str) -> dict:
    """Does this site let itself be shown inside another page?

    The second outbound request this server makes, beside the DOI lookup,
    and held the same way: the user typed the address into a web page box,
    the box's frame asks the same host for the same page anyway, and only
    the answer's headers are read (X-Frame-Options and Content-Security-
    Policy's frame-ancestors), never its body, and nothing of the page comes
    back but a yes or no and the reason. ``refuses`` is True when the box
    would stay blank.
    """
    u = str(url or "").strip()
    if not re.match(r"^https?://[^\s]+$", u, re.I):
        raise ValueError("not an http or https address")
    req = urllib.request.Request(u, headers={
        "User-Agent": "Junoview/frame-check", "Range": "bytes=0-0"})
    try:
        with urllib.request.urlopen(req, timeout=FRAME_CHECK_TIMEOUT) as r:
            headers = r.headers
    except urllib.error.HTTPError as e:
        headers = e.headers
    except (OSError, ValueError):
        return {"refuses": False, "why": "", "reached": False}
    xfo = (headers.get("X-Frame-Options") or "").strip().lower()
    if xfo in ("deny", "sameorigin"):
        return {"refuses": True, "why": "X-Frame-Options: " + xfo.upper(),
                "reached": True}
    for csp in headers.get_all("Content-Security-Policy") or []:
        m = re.search(r"frame-ancestors([^;]*)", csp, re.I)
        if not m:
            continue
        srcs = m.group(1).split()
        if not any(s in ("*", "http:", "https:") for s in srcs):
            return {"refuses": True,
                    "why": "frame-ancestors " + (" ".join(srcs) or "none"),
                    "reached": True}
    return {"refuses": False, "why": "", "reached": True}


#: The files a repository trace read from the disk, by path, time and size:
#: a %run notebook is read once, not on every trace, and kept as the code
#: the trace reads, not its stored figures. A file changed since has another
#: key, so a trace never shows code older than the disk.
_TRACE_READS: dict[tuple[str, int, int], str] = {}
_TRACE_READS_MAX = 64


def _trace_read(q: Path, rel: str) -> str:
    st = q.stat()
    key = (str(q), st.st_mtime_ns, st.st_size)
    got = _TRACE_READS.get(key)
    if got is None:
        # a byte order mark is not code: Python imports such a file
        got = q.read_text(encoding="utf-8-sig", errors="replace")
        if rel.lower().endswith(".ipynb"):
            got = notebook_code(got)
        while len(_TRACE_READS) >= _TRACE_READS_MAX:
            _TRACE_READS.pop(next(iter(_TRACE_READS)), None)
        _TRACE_READS[key] = got
    return got


def _why_not(e: OSError) -> str:
    """The system's word for a file it would not open or write. Windows
    says "Permission denied" of a file open elsewhere as of a locked one."""
    if isinstance(e, PermissionError):
        return "it is read-only, or open in another program"
    return e.strerror or str(e)


def _in_words(e: Exception) -> str:
    """What the page says of a request that failed. A ValueError raised in
    this package is written to be read; a file that would not open names
    itself; anything else keeps its type, which is all that explains it."""
    if type(e) is ValueError:
        return str(e)
    if isinstance(e, OSError) and e.filename and e.strerror:
        return f"{Path(str(e.filename)).name}: {_why_not(e)}"
    return f"{type(e).__name__}: {e}"


def _make_handler(state: _AppState):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):       # keep the terminal quiet
            pass

        def _send(self, code: int, body: bytes, ctype: str,
                  cache: str = "no-store") -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj: Any, code: int = 200) -> None:
            self._send(code,
                       escape_surrogates(json.dumps(
                           obj, ensure_ascii=False)).encode("utf-8"),
                       "application/json; charset=utf-8")

        def _html(self, text: str, code: int = 200) -> None:
            self._send(code, text.encode("utf-8"),
                       "text/html; charset=utf-8")

        def _authed(self, query: dict) -> bool:
            tok = (query.get("t") or [""])[0]
            return secrets.compare_digest(tok, state.token)

        def do_GET(self):
            url = urllib.parse.urlsplit(self.path)
            query = urllib.parse.parse_qs(url.query)
            if url.path == "/":
                if not self._authed(query):
                    self._html("<h1>Junoview</h1>"
                               "<p>Open the exact URL printed in the "
                               "terminal (it carries a session token).</p>",
                               403)
                    return
                # the page build must be inside the try/except: a bad
                # notebook in the session would otherwise turn "open the app"
                # into a connection that never answers
                try:
                    page = _app_page(state)
                except Exception as e:  # noqa: BLE001 -- surfaced in UI
                    self._html("<h1>Junoview</h1><p>Failed to build the "
                               f"page: {html.escape(f'{type(e).__name__}: {e}')}"
                               "</p>", 500)
                    return
                self._send(200, page, "text/html; charset=utf-8")
                return
            if url.path.startswith("/static/"):
                # The page's own stylesheets and scripts (render/static.py).
                # No token, deliberately: they are the package's public
                # code, the same bytes for every user, and a token in a
                # <link> or <script src> would make every session's URL --
                # and so every cache entry -- different. Only the current
                # content-hashed names exist; anything else, an older hash
                # included, is a 404, which is what lets the browser keep
                # what it gets here forever.
                sf = static_file(url.path[len("/static/"):])
                if sf is None:
                    self._json({"error": "not found"}, 404)
                    return
                self._send(200, sf.data, sf.content_type,
                           "public, max-age=31536000, immutable")
                return
            if not self._authed(query):
                self._json({"error": "bad token"}, 403)
                return
            try:
                if url.path == "/api/list":
                    raw = (query.get("dir") or [""])[0] or str(state.root)
                    self._json(_list_dir(raw))
                elif url.path == "/api/emb":
                    # the saved decks' figure and clip copies, which the app
                    # page no longer carries in its boot JSON
                    with state.lock:
                        held, rev = state.presentations, state.revision
                    self._json(emb_payload(held, rev))
                else:
                    self._json({"error": "not found"}, 404)
            except FileNotFoundError as e:
                self._json({"error": str(e)}, 404)
            except Exception as e:          # noqa: BLE001 -- surfaced in UI
                self._json({"error": f"{type(e).__name__}: {e}"}, 400)

        def do_POST(self):
            url = urllib.parse.urlsplit(self.path)
            query = urllib.parse.parse_qs(url.query)
            if not self._authed(query):
                self._json({"error": "bad token"}, 403)
                return
            try:
                n = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(n) or b"{}")
                if not isinstance(body, dict):
                    raise ValueError("expected a JSON object")
            except ValueError:
                self._json({"error": "bad JSON body"}, 400)
                return
            try:
                if url.path == "/api/open":
                    self._json(self._open_nb(body))
                elif url.path == "/api/readimage":
                    self._json(self._read_image(body))
                elif url.path == "/api/readdeck":
                    self._json(self._read_deck(body))
                elif url.path == "/api/doi":
                    self._json(fetch_doi(str(body.get("doi") or "")))
                elif url.path == "/api/framecheck":
                    self._json(frame_check(str(body.get("url") or "")))
                elif url.path == "/api/readpdf":
                    self._json(read_pdf_at(state.root, body.get("path")))
                elif url.path == "/api/readpptx":
                    self._json(self._read_pptx(body))
                elif url.path == "/api/importpptx":
                    self._json(self._import_pptx(body))
                elif url.path == "/api/export":
                    self._json(self._export(body))
                elif url.path == "/api/reveal":
                    self._json(self._reveal(body))
                elif url.path == "/api/livestart":
                    # File > Live share starts the live server (its own
                    # program, its own data folder) in this process, so
                    # nobody has to run a second command. This server stays on
                    # 127.0.0.1; only the live one opens to the network, and
                    # only when asked.
                    from .live import local_live
                    self._json(local_live(bool(body.get("network")),
                                          bool(body.get("keep"))))
                elif url.path in ("/api/livestatus", "/api/livestop"):
                    # the Servers page's state, and its Stop
                    from .live import local_status, local_stop
                    self._json(local_stop() if url.path == "/api/livestop"
                               else local_status())
                elif url.path.startswith("/api/remote"):
                    # the phone remote (server/remote.py): a server of its
                    # own, on the network only once the presenter presses
                    # "Let a phone on this network connect"; this one stays
                    # on 127.0.0.1 and the phone never reaches it
                    self._json(self._remote(url.path, body))
                elif url.path == "/api/parse":
                    self._json(self._parse_nb(body))
                elif url.path == "/api/save":
                    # `rev` is the revision the client last saw. Absent (an
                    # older page still in a tab) means "do not check", which
                    # keeps the previous behaviour rather than breaking a
                    # window that has not reloaded.
                    rev = body.get("rev")
                    # The page sends a list. A saved file's data, with each
                    # long string once, is not what a save carries: read here
                    # it would be unpacked with nothing bounding what came
                    # out, and taken for no presentations it would empty the
                    # project file. Refused, and nothing is written
                    if is_packed(body.get("presentations")):
                        raise ValueError(
                            "a save carries its presentations as a "
                            "list, not as a saved file's data")
                    try:
                        new_rev = state.save_presentations(
                            as_presentations(body.get("presentations")),
                            rev if isinstance(rev, int) else None)
                    except StaleWrite as stale:
                        # 409, not a silent overwrite: another window has
                        # written since this one last read. Hand back what
                        # is actually stored so the client can merge.
                        self._json({"error": "stale", "rev": stale.revision,
                                    "presentations": stale.presentations,
                                    "changed": stale.changed},
                                   409)
                        return
                    except OSError as e:
                        raise ValueError(
                            f"{state.project_path.name} cannot be written: "
                            f"{_why_not(e)}") from e
                    self._json({"ok": True, "rev": new_rev})
                elif url.path == "/api/close":
                    state.note_close(str(body.get("path") or ""))
                    self._json({"ok": True})
                elif url.path == "/api/unrecent":
                    # Remove from Recent, on a Recent row of Home or Open;
                    # its Undo says the place the row had
                    path, at = str(body.get("path") or ""), body.get("at")
                    if path and isinstance(at, int):
                        state.note_recent_again(path, at)
                    else:
                        state.note_unrecent(path)
                    self._json({"ok": True})
                elif url.path == "/api/addnote":
                    self._json(self._add_note(body))
                elif url.path == "/api/gitstate":
                    self._json(self._git_state(body))
                elif url.path == "/api/repofiles":
                    self._json(self._repo_files(body))
                elif url.path == "/api/repotrace":
                    self._json(self._repo_trace(body))
                elif url.path == "/api/versions":
                    self._json(self._versions(body))
                elif url.path == "/api/openversion":
                    self._json(self._open_version(body))
                elif url.path == "/api/versioncards":
                    self._json(self._version_cards(body))
                elif url.path == "/api/cellhistory":
                    self._json(self._cell_history(body))
                elif url.path == "/api/cellversion":
                    self._json(self._cell_version(body))
                elif url.path == "/api/gitbranches":
                    # Merge a branch into a logbook: what it can take from
                    self._json(_git_branches(state.project_path))
                elif url.path == "/api/gitmerge":
                    self._json(self._git_merge(body))
                else:
                    self._json({"error": "not found"}, 404)
            except FileNotFoundError as e:
                self._json({"error": str(e)}, 404)
            except Exception as e:          # noqa: BLE001 -- surfaced in UI
                self._json({"error": _in_words(e)}, 400)

        def _remote(self, path: str, body: dict) -> dict:
            """The phone remote's three verbs: start listening for a
            phone, say where the show is and take its presses, stop."""
            from .remote import (
                remote_start,
                remote_status,
                remote_stop,
                remote_sync,
            )
            if path == "/api/remotestart":
                return remote_start()
            if path == "/api/remotesync":
                return remote_sync(body.get("show"))
            if path == "/api/remotestop":
                return remote_stop()
            if path == "/api/remotestatus":
                return remote_status()
            raise FileNotFoundError("not found")

        def _read_image(self, body: dict) -> dict:
            return read_image_at(state.root, body.get("path"))

        def _read_pptx(self, body: dict) -> dict:
            return read_pptx_at(state.root, body.get("path"))

        def _import_pptx(self, body: dict) -> dict:
            """A .pptx the browser holds (picked, dropped): its bytes come up
            as base64 and go back down as the spec."""
            return read_pptx_b64(str(body.get("name") or ""),
                                 str(body.get("b64") or ""))

        def _export(self, body: dict) -> dict:
            """A .pptx the page built, written where a download would go but
            by this server, so it carries no mark of the internet and
            PowerPoint opens it ready to edit."""
            path = write_export(export_folder(),
                                str(body.get("name") or ""),
                                str(body.get("b64") or ""))
            with state.lock:
                state.exported.add(str(path))
            return {"path": str(path), "name": path.name,
                    "folder": path.parent.name}

        def _reveal(self, body: dict) -> dict:
            """Open, or show in its folder, a file this run exported --
            nothing else, so the page cannot use it to launch a file."""
            raw = str(body.get("path") or "")
            with state.lock:
                known = raw in state.exported
            if not known:
                raise ValueError("only a file Junoview exported in this "
                                 "session can be opened from here")
            path = Path(raw)
            if not path.exists():
                raise FileNotFoundError(f"{path.name} is no longer there")
            reveal(path, "folder" if body.get("how") == "folder" else "open")
            return {"ok": True}

        def _read_deck(self, body: dict) -> dict:
            """Hand back a saved .junoview presentation file's TEXT — the
            client's importer (deck.js parseDeckText) already understands
            both the polyglot HTML save and bare JSON, so the server stays
            a reader, not a second parser."""
            raw = str(body.get("path") or "").strip().strip('"')
            if not raw:
                raise ValueError("no path given")
            f = self._resolve_path(raw)
            # a .junoview folder is read whole, as one object, sent as a file
            # is written, each picture once (the project's own picture, the
            # slide's copy of it and the same picture in two files are one
            # string), since the reader is the same parseDeckText
            if is_deck_folder(f):
                return {"name": f.name, "text": deck_dumps(
                    folder_bundle(f, limit=DECK_UNPACKED_CAP))}
            if not _is_deck_file(f.name):
                raise ValueError(f"{f.name} is not a .junoview file")
            if not f.exists():
                raise FileNotFoundError(f"{f} not found")
            if f.stat().st_size > DECK_FILE_CAP:
                raise ValueError(f"{f.name} is too large to open")
            return {"name": f.name,
                    "text": f.read_text(encoding="utf-8", errors="replace")}

        def _open_nb(self, body: dict) -> dict:
            raw = str(body.get("path") or "").strip().strip('"')
            if not raw:
                raise ValueError("no path given")
            # "stem" = load this into an open tab (another version of the
            # same notebook): keep its name and leave the recent list alone
            into = str(body.get("stem") or "").strip()
            if is_url(raw):
                # always downloaded afresh: an explicit open or Reload of a
                # URL means "fetch it now". The rendering is still kept on
                # the bytes, so the same file coming back is not re-parsed.
                url = normalize_nb_url(raw)
                name, data = fetch_url_bytes(url)
                stem = into or stem_for(Path(url_stem(name) + ".ipynb"),
                                        state.stems_taken(skip_str=url))
                shell = url_shell(url, data, stem)
                if not into:
                    state.note_open(url)
                return {"stem": stem, "path": url, "shell": shell.html}
            f = self._resolve_src_path(raw)
            _store_version(f)   # every open/reload keeps a snapshot
            stem = into or stem_for(f, state.stems_taken(skip=f))
            # rendered (or found) before the session hears of it: an open
            # that fails -- a corrupt deck file, a broken notebook -- must
            # not land in the open or recent list, as it never did
            shell = local_shell(local_source(f, stem, str(f)), lenient=False)
            if not into:
                state.note_open(f)
            # The conditional reload. `have` is the version the page's tab
            # was rendered from (its data-ver). When the file, its deck files
            # and everything else the shell depends on still give that
            # version, the tab already holds what a re-render would produce:
            # say so, and the page skips a remount and a MathJax pass that
            # would rebuild identical DOM. The side effects of an open (the
            # snapshot above, the recent list) still happen. local_shell runs
            # above either way: a cache hit costs nothing, and it raises
            # whatever an open of this version raises, so a corrupt deck file
            # is still reported.
            have = str(body.get("have") or "")
            if have and have == shell.ver:
                return {"stem": stem, "path": str(f), "ver": shell.ver,
                        "unchanged": True}
            return {"stem": stem, "path": str(f), "ver": shell.ver,
                    "shell": shell.html}

        def _resolve_path(self, raw: str) -> Path:
            """Relative paths resolve against the app root — shared by the
            notebook and deck-file routes (which differ in what they then
            demand of the file, so only the prefix is common)."""
            f = Path(raw).expanduser()
            if not f.is_absolute():
                f = state.root / f
            return f.resolve()

        def _resolve_nb_path(self, raw: str) -> Path:
            """A path that must be a notebook.

            Kept strict deliberately. The routes that use it read notebook
            JSON (insert_note_cell rewrites cells and _git_show_notebook
            parses a blob out of git), and neither has any meaning for a .tex
            or a .csv; widening this resolver would hand those routes files
            they cannot parse.
            """
            f = self._resolve_path(raw)
            if not f.exists():
                raise FileNotFoundError(f"{f} not found")
            if f.suffix.lower() != ".ipynb":
                raise ValueError(f"{f.name} is not a .ipynb file")
            return f

        def _resolve_src_path(self, raw: str) -> Path:
            """A path that must be something this tool can open.

            SOURCE_SUFFIXES is the producer table in notebook/sources.py, the
            one place that says what this tool reads, so the app's gate and
            the CLI's cannot drift apart.
            """
            f = self._resolve_path(raw)
            if not f.exists():
                raise FileNotFoundError(f"{f} not found")
            if f.suffix.lower() not in SOURCE_SUFFIXES:
                raise ValueError(
                    f"{f.name} is not a file this can open ("
                    + ", ".join(SOURCE_SUFFIXES) + ")")
            return f

        def _add_note(self, body: dict) -> dict:
            """Insert a markdown note cell into the .ipynb on disk (after the
            card the user clicked), optionally git-commit it, and hand back a
            freshly rendered shell."""
            raw = str(body.get("path") or "").strip().strip('"')
            if not raw:
                raise ValueError("no path given")
            if is_url(raw):
                raise ValueError("this notebook was opened from a URL — "
                                 "notes can only be saved to a local file")
            src = str(body.get("source") or "").strip()
            if not src:
                raise ValueError("the note is empty")
            f = self._resolve_nb_path(raw)
            stem = stem_for(f, state.stems_taken(skip=f))
            # One read: the version check below and the cells the note goes
            # into are the same bytes
            cur = local_source(f, stem, str(f))
            _store_version(f)   # keep the pre-note state reachable
            # utf-8-sig: a notebook with a byte-order mark still opens
            nb = json.loads(cur.data.decode("utf-8-sig"))
            old = parse_notebook(nb, render_raw=False)
            nb, idx, cell_id = insert_note_cell(
                nb, str(body.get("after") or ""), src, doc=old)
            text = escape_surrogates(
                json.dumps(nb, ensure_ascii=False, indent=1)) + "\n"
            replace_text(f, text)
            git = _git_info(f)
            if body.get("commit") and git.get("repo"):
                first = src.splitlines()[0][:60]
                git["commit"] = _git_commit_file(
                    f, str(body.get("message") or "") or f"Note: {first}")
            # the version of what was written (replace_text: UTF-8, LF)
            new = local_source(f, stem, str(f), data=text.encode("utf-8"))
            out = {"stem": stem, "path": str(f),
                   "cell": cell_id, "index": idx, "git": git}
            # critic #3: when the page's tab still shows exactly what was
            # on disk (`have`, its data-ver -- the conditional Reload's
            # version) and the note is the only change it would show, the
            # page inserts that one card instead of re-mounting the shell.
            # It then holds `new`, which is rendered for the cache in the
            # background, not on the way out: the page has no use for it.
            have = str(body.get("have") or "")
            note = None
            if have and have == cur.ver and new.ver:
                shown = with_pictures(nb, f.parent)
                note = note_in_place(old,
                                     parse_notebook(shown, render_raw=False),
                                     idx, shown)
            if note:
                warm_local(new)
                return {**out, "ver": new.ver, "note": note}
            shell = local_shell(new, lenient=False)
            return {**out, "ver": shell.ver, "shell": shell.html}

        def _git_state(self, body: dict) -> dict:
            raw = str(body.get("path") or "").strip().strip('"')
            if not raw or is_url(raw):
                return {"repo": False}
            # git tracks any file, so this follows the source gate
            f = self._resolve_src_path(raw)
            info = _git_info(f)
            if info.get("repo"):
                # the figure's Copy links to the file's GitHub page
                info["rel"] = _git_rel_path(f)
                log = _git_file_log(f, 1)
                if log:            # the commit a figure lock binds to
                    info["commit"] = log[0]
            return info

        def _repo_files(self, body: dict) -> dict:
            """The Files pane's listing of a repository on this computer: the
            one a notebook is in, or a folder's. Names (and a fingerprint for
            what can be opened) and no file's contents, so it reaches as far
            as the folder listing does, not only as far as the source gate."""
            raw = str(body.get("path") or "").strip().strip('"')
            if not raw or is_url(raw):
                return {"repo": False}
            p = self._resolve_path(raw)
            if not p.exists():
                raise FileNotFoundError(f"{p} not found")
            # git is asked in a file's folder, and a folder is its own
            return _git_repo_files(p / "_" if p.is_dir() else p,
                                   _openable_name)

        def _repo_trace(self, body: dict) -> dict:
            """One step of a figure's (or a variable's) trace into a
            repository's own files. With ``path`` (a notebook on this
            computer) the git repository it is in is listed and the files the
            trace needs are read straight from the disk: read only, and only
            inside that repository. Without one (a notebook opened from
            GitHub, whose files the page fetches) it is the very step the web
            build's worker runs."""
            raw = str(body.get("path") or "").strip().strip('"')
            if not raw or is_url(raw):
                return highlight_trace(trace_request(body))
            f = self._resolve_path(raw)
            if not f.exists():
                raise FileNotFoundError(f"{f} not found")
            listing = _git_repo_files(f, lambda _name: False)
            cells = as_cells(body.get("cells"))
            names = as_names(body.get("names"))
            if not listing.get("repo"):
                return {"repo": False, "git": False,
                        "local": local_imports(cells, names)}
            top = Path(listing["root"]).resolve()
            try:
                rel = f.resolve().relative_to(top).as_posix()
            except ValueError:
                rel = f.name
            why: dict[str, str] = {}

            def read(p: str) -> str | None:
                q = (top / p).resolve()
                if top not in q.parents or not q.is_file():
                    return None
                try:
                    # not read at all when it cannot fit. A byte is at
                    # most a character, and code is almost all ASCII: a
                    # file of more bytes than the trace reads characters
                    # is passed over unread (a 120 MB notebook was read
                    # whole on every trace before it was turned away)
                    if q.stat().st_size > max_chars(p):
                        why[p] = f"{p} is too large to follow."
                        return None
                    return _trace_read(q, p)
                except OSError:
                    return None

            out = trace_repository(cells, rel,
                                   [e[0] for e in listing["files"]],
                                   read, why, names)
            out["root"] = str(top)
            return highlight_trace(out)

        def _version_cards(self, body: dict) -> dict:
            """Render specific cards from a git version of a notebook —
            locked deck frames fetch these without touching the tab."""
            raw = str(body.get("path") or "").strip().strip('"')
            commit = str(body.get("commit") or "")
            anchors = [str(x) for x in (body.get("anchors") or [])
                       if isinstance(x, str)][:200]
            if not re.fullmatch(r"[0-9a-fA-F]{4,40}", commit):
                raise ValueError("bad commit id")
            f = self._resolve_nb_path(raw)
            by_anchor, meta = _git_version_items(f, commit)
            cards: dict = {}
            for an in anchors:
                # a distinct name from the `it` above: an anchor that is not in
                # this revision resolves to None, and reusing the loop variable
                # hid that from the type checker
                card = by_anchor.get(an)
                cards[an] = ({"html": render_item(card), "title": card.title}
                             if card is not None else None)
            return {"commit": commit, "msg": meta.get("msg", ""),
                    "date": meta.get("date", ""), "cards": cards}

        def _cell_history(self, body: dict) -> dict:
            """Metadata only; a selected revision is read by cellversion."""
            raw = str(body.get("path") or "").strip().strip('"')
            if not raw or is_url(raw):
                raise ValueError("cell history needs a local notebook")
            anchor = str(body.get("anchor") or "")
            if not 0 < len(anchor) <= 200:
                raise ValueError("bad cell anchor")
            f = self._resolve_nb_path(raw)
            return {"commits": _git_file_log(f, CELL_HISTORY_COMMITS)}

        def _cell_version(self, body: dict) -> dict:
            """Only the chosen card's stored output, from one git commit."""
            raw = str(body.get("path") or "").strip().strip('"')
            if not raw or is_url(raw):
                raise ValueError("cell history needs a local notebook")
            anchor = str(body.get("anchor") or "")
            if not 0 < len(anchor) <= 200:
                raise ValueError("bad cell anchor")
            commit = str(body.get("commit") or "")
            if not re.fullmatch(r"[0-9a-fA-F]{4,40}", commit):
                raise ValueError("bad commit id")
            f = self._resolve_nb_path(raw)
            # A hash for some other file/repository must not become an
            # arbitrary `git show` request from the page.
            entries = _git_file_log(f, CELL_HISTORY_COMMITS)
            if not any(e["id"].lower() == commit.lower() for e in entries):
                raise FileNotFoundError("commit is not in this cell history")
            return _git_cell_version(f, commit, anchor, entries)

        def _git_merge(self, body: dict) -> dict:
            """A logbook in the project file, as a branch has it and as it
            was where that branch and this one parted: the page merges the
            three. Read only; the merge is the page's, and is not
            committed."""
            name = str(body.get("name") or "")
            branch = str(body.get("branch") or "")
            if not name or not branch:
                raise ValueError("say which logbook and which branch")
            return _git_logbook_sides(state.project_path, name, branch)

        def _versions(self, body: dict) -> dict:
            raw = str(body.get("path") or "").strip().strip('"')
            if not raw or is_url(raw):
                return {"versions": []}
            f = self._resolve_src_path(raw)
            out = []
            # snapshots keep the source's own suffix, so a .tex and a
            # .ipynb sharing a stem share a directory without either
            # listing the other's history
            for v in sorted(_versions_dir(f).glob("*" + f.suffix.lower()),
                            reverse=True):
                stamp = v.stem.split("_", 1)[0]
                try:
                    label = time.strftime(
                        "%d %b %Y, %H:%M:%S",
                        time.strptime(stamp, "%Y%m%d-%H%M%S"))
                except ValueError:
                    label = v.stem
                out.append({"id": v.name, "label": label})
            git = _git_info(f)
            commits = _git_file_log(f) if git.get("repo") else []
            return {"versions": out, "commits": commits}

        def _open_version(self, body: dict) -> dict:
            """Render an earlier snapshot or a git commit's notebook into
            the notebook's tab (same stem + path, so deck refs keep
            resolving); ↻ returns to live."""
            raw = str(body.get("path") or "").strip().strip('"')
            vid = str(body.get("id") or "")
            commit = str(body.get("commit") or "")
            if commit:
                if not re.fullmatch(r"[0-9a-fA-F]{4,40}", commit):
                    raise ValueError("bad commit id")
                # any source, not only a notebook: git show hands back the
                # file and doc_from_bytes dispatches on the name, so a .tex's
                # or .xlsx's commits open the way a notebook's do. Bytes,
                # because a workbook commit is a ZIP and decoding would
                # corrupt it.
                fc = self._resolve_src_path(raw)
                doc = doc_from_bytes(fc.name,
                                     _git_show_bytes(fc, commit),
                                     base=fc.parent)
                doc.source_name = stem_for(
                    fc, state.stems_taken(skip=fc))
                return {"stem": doc.source_name, "path": str(fc),
                        "version": "git:" + commit,
                        "shell": render_shell(doc, path=str(fc))}
            f = self._resolve_src_path(raw)
            if not re.fullmatch(r"[\w.\-]+" + re.escape(f.suffix.lower()),
                                vid):
                raise ValueError("bad version id")
            vd = _versions_dir(f).resolve()
            vf = (vd / vid).resolve()
            if vf.parent != vd or not vf.exists():
                raise FileNotFoundError("version not found")
            # named and read as the file itself: its pictures are beside
            # it, not beside the kept copy
            doc = doc_from_bytes(f.name, vf.read_bytes(), base=f.parent)
            doc.source_name = stem_for(f, state.stems_taken(skip=f))
            return {"stem": doc.source_name, "path": str(f),
                    "version": vid,
                    "shell": render_shell(doc, path=str(f))}

        def _parse_nb(self, body: dict) -> dict:
            """Render a file the browser holds and the server cannot read.

            Two shapes. ``nb`` is notebook JSON, kept for tabs opened before a
            reload. ``text`` is the file verbatim and dispatches through the
            producer table on its name, which is how a dropped .md or .tex
            gets rendered at all: the server never sees the dropped file, only
            what the browser read.
            """
            name = str(body.get("name") or "notebook.ipynb")
            text = body.get("text")
            b64 = body.get("b64")
            # a file dropped in waits for a yes before its figures' scripts
            # run, and is remembered by a hash of what it holds
            held = held_outputs() if body.get("held") else nullcontext()
            key = ""
            with held:
                if isinstance(b64, str) and b64:
                    # the binary path: the browser read the file as bytes
                    # because a workbook has no text to send
                    data = base64.b64decode(b64)
                    key = held_key(data)
                    doc = doc_from_bytes(name, data)
                elif isinstance(text, str):
                    key = held_key(text)
                    doc = doc_from_text(name, text)
                else:
                    nb = body.get("nb")
                    if isinstance(nb, str):
                        nb = json.loads(nb)
                    if not isinstance(nb, dict):
                        raise ValueError("send either nb (notebook JSON) or "
                                         "text (the file's own contents)")
                    key = held_key(json.dumps(nb, sort_keys=True))
                    doc = parse_notebook(nb)
            if body.get("held"):
                doc.held = key
            base = Path(name).stem or "notebook"
            doc.source_name = stem_for(Path(base + ".ipynb"),
                                       state.stems_taken())
            return {"stem": doc.source_name, "path": "",
                    "shell": render_shell(doc)}

    return Handler
