"""What the local app knows: open notebooks, the project file, the file browser.

One :class:`_AppState` per running app. Presentations and recent files persist
to a project JSON next to where the app was started, so a session survives a
restart.
"""

from __future__ import annotations

import json
import os
import secrets
import threading
from pathlib import Path

from .._write import replace_text
from ..notebook.deck_copies import copy_named, own_copies
from ..notebook.deck_pack import escape_surrogates
from ..notebook.loader import is_url, stem_for, url_stem
from ..notebook.pptx_read import is_pptx_name
from ..notebook.presentations import plain_presentations
from ..notebook.sources import source_label
from ..render.page import (
    app_data_json,
    encode_pieces,
    join_shells,
    page_pieces,
    page_title,
)
from .shells import DOWNLOADS, Shell, local_shell, local_source, url_shell

_PROJECT_FILE = "junoview_project.json"


class StaleWrite(Exception):
    """A save carried a revision older than the one held here.

    Carries the current revision and presentations so the caller can
    hand them straight back for the client to merge against, and the
    revision each presentation last changed at, so it can tell one changed
    by two windows from one only it has changed.
    """

    def __init__(self, revision: int, presentations: list,
                 changed: dict[str, int] | None = None):
        super().__init__(f"stale write; current revision {revision}")
        self.revision = revision
        self.presentations = presentations
        self.changed = dict(changed or {})


class _AppState:
    """Project file + open-tab session, shared across requests."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        self.token = secrets.token_hex(8)
        self.lock = threading.Lock()
        self.presentations: list = []
        # bumped on every accepted write; a client sends back the one it
        # last saw so a stale whole-array save can be refused rather than
        # silently clobbering another window's work
        self.revision: int = 0
        # name -> the revision that presentation last changed at
        self.changed: dict[str, int] = {}
        self.open: list[str] = []
        self.recent: list[str] = []
        # the files this run wrote as exports: the only ones /api/reveal will
        # open or show, so it cannot launch anything else
        self.exported: set[str] = set()
        # (name, position) -> (the deck dict, its encoded text): see _write
        self._deck_text: dict = {}
        # the project file as this app last read or wrote it: see _sync
        self._seen: tuple[int, int] | None = None
        # said once, on the next page: a project file that could not be
        # understood, a notebook that would not come back
        self.notes: list[str] = []
        # (key, bytes) of the last boot JSON a page was built with
        self.boot_json: tuple[tuple, bytes] | None = None
        self._load()

    @property
    def project_path(self) -> Path:
        return self.root / _PROJECT_FILE

    def _load(self) -> None:
        path = self.project_path
        if not path.exists():
            # load older project files if present (migrate to the new name on
            # the next save): the former plotline_ name, then the original
            for legacy_name in ("plotline_project.json", "semantic_project.json"):
                legacy = self.root / legacy_name
                if legacy.exists():
                    path = legacy
                    break
        try:
            # -sig: a project file saved with a byte-order mark must still be
            # read, or it would count as no project and the next save would
            # write one over it
            now = self._stamp()
            data = path.read_bytes()
        except OSError:
            # there, and held by something else just now: `_seen` stays
            # None, so the next write reads it first (_sync)
            return
        self._seen = now
        try:
            d = json.loads(data.decode("utf-8-sig"))
        except ValueError:
            self._keep_damaged(path, data)
            return
        if not isinstance(d, dict):
            return
        self.presentations = _read_presentations(d)
        for name in ("open", "recent"):
            v = d.get(name)
            setattr(self, name,
                    [str(x) for x in v if isinstance(x, str)]
                    if isinstance(v, list) else [])

    def _keep_damaged(self, path: Path, data: bytes) -> None:
        """A project file that cannot be understood is kept beside the new
        one the next save writes over it. Each different one is kept."""
        if not data.strip():
            return
        for n in range(1, 100):
            keep = path.with_suffix(
                ".damaged.json" if n == 1 else f".damaged-{n}.json")
            try:
                if keep.read_bytes() == data:
                    return
            except FileNotFoundError:
                keep.write_bytes(data)
                self.notes.append(
                    f"{path.name} is damaged and could not be read. It is "
                    f"kept as {keep.name}")
                return

    def _stamp(self) -> tuple[int, int] | None:
        """The project file's time and size, or None when there is none."""
        try:
            st = self.project_path.stat()
        except OSError:
            return None
        return st.st_mtime_ns, st.st_size

    def _sync(self) -> None:
        """Take in a project file something else wrote: a synced folder, a
        ``git pull``, a second Junoview in the same folder. Its presentations
        become the ones held and the revision moves on, so a page that has not
        seen them is told to merge (:class:`StaleWrite`) and nothing is
        written over them. A file that is gone is left to the next write; one
        that is there and cannot be read just now raises ``OSError``, since
        a write would replace what nobody has read; one that is no longer
        a project (a half-merged ``git pull``) is kept beside the new one."""
        now = self._stamp()
        if now is None or now == self._seen:
            return
        data = self.project_path.read_bytes()
        try:
            d = json.loads(data.decode("utf-8-sig"))
        except ValueError:
            self._keep_damaged(self.project_path, data)
            self._seen = now
            return
        first, self._seen = self._seen is None, now
        if not isinstance(d, dict):
            return
        if first:       # not read when the app started (_load)
            for name in ("open", "recent"):
                held, v = getattr(self, name), d.get(name)
                setattr(self, name, held + [
                    x for x in (v if isinstance(v, list) else [])
                    if isinstance(x, str) and x not in held])
        pres = _read_presentations(d)
        if pres != self.presentations:
            self._note_changed(pres)
            self.presentations = pres
            self.revision += 1

    def _note_changed(self, new: list) -> None:
        """Mark each presentation ``new`` holds that is not as it is here:
        it changes at the next revision. Its figure copies do not count: a
        window sends those when it has time to."""
        def read(ps: list) -> dict:
            # both as a file is read (plain_presentations), so one read
            # back is not a change to one held as a window sent it
            return {str(p.get("name")): p for p in
                    plain_presentations([_lean(p) for p in ps])}
        old = read(self.presentations)
        for name, p in read(new).items():
            if old.get(name) != p:
                self.changed[name] = self.revision + 1

    def _write(self) -> None:
        """Write the project file: the same bytes as one ``json.dumps`` of
        the whole thing, without re-encoding every deck every time.

        Each deck's text is kept beside the dict it was encoded from and
        reused while the deck is unchanged (the same object, or ``==`` to
        it, which is C-speed and short-circuits on the ``emb`` blocks
        ``_keep_embedded`` carries forward by reference). So a save encodes
        the deck that changed, and Open and Close encode none. Held decks are
        never mutated in place (every write replaces the list), which is what
        makes the reuse sound. The test
        ``test_the_project_file_is_byte_identical`` pins the bytes.
        """
        cache = self._deck_text
        fresh: dict = {}
        parts = []
        for i, p in enumerate(self.presentations):
            key = (p.get("name") if isinstance(p, dict) else None, i)
            hit = cache.get(key)
            if hit is not None and hit[0] == p:
                txt = hit[1]
            else:
                # one level in from the list, two from the outer object
                txt = "  " + json.dumps(
                    p, indent=1, ensure_ascii=False).replace("\n", "\n  ")
            fresh[key] = (p, txt)
            parts.append(txt)
        self._deck_text = fresh
        head = ('{\n "presentations": [\n' + ",\n".join(parts) + "\n ],\n"
                if parts else '{\n "presentations": [],\n')
        tail = json.dumps({"open": self.open, "recent": self.recent},
                          indent=1, ensure_ascii=False)
        # half an emoji, which cutting text can leave, goes as its escape:
        # UTF-8 cannot hold one
        replace_text(self.project_path,
                     escape_surrogates(head + tail[2:] + "\n"))
        self._seen = self._stamp()

    def _write_lists(self) -> None:
        """Write the open and recent lists. A folder that may not be
        written, or a project file something is holding, is no reason to
        refuse the notebook being opened or closed: the lists go with the
        next write that lands."""
        try:
            self._sync()
            self._write()
        except OSError:
            pass

    def note_open(self, path: Path | str) -> None:
        with self.lock:
            s = str(path)
            if s not in self.open:
                self.open.append(s)
            self.recent = ([s] + [r for r in self.recent if r != s])[:10]
            self._write_lists()

    def note_close(self, path: str) -> None:
        with self.lock:
            self.open = [p for p in self.open if p != path]
            self._write_lists()

    def note_unrecent(self, path: str) -> None:
        """Take ``path`` off the recent list (Remove from Recent on a Recent
        row of Home and of Open). The open list is not touched; a path not on
        the list writes nothing."""
        with self.lock:
            if path not in self.recent:
                return
            self.recent = [r for r in self.recent if r != path]
            self._write_lists()

    def note_recent_again(self, path: str, at: int) -> None:
        """Put ``path`` back on the recent list, at the place
        :meth:`note_unrecent` took it from (the Undo of it)."""
        with self.lock:
            kept = [r for r in self.recent if r != path]
            kept.insert(max(0, at), path)
            self.recent = kept[:10]
            self._write_lists()

    def save_presentations(self, pres: list, rev: int | None = None) -> int:
        """Replace the saved presentations. Returns the new revision.

        ``rev`` is the revision the caller last saw. If it does not match,
        this raises :class:`StaleWrite` rather than writing.

        Every tab autosaves its entire view of every presentation shortly
        after each keystroke, so without the check a second window open on
        the same project would continuously overwrite the first: a deck
        created or renamed in one tab would vanish when the other typed, and
        a delete in one tab could be resurrected by the other. ``self.lock``
        guards the file write but not the lost update.
        """
        with self.lock:
            self._sync()
            if rev is not None and rev != self.revision:
                raise StaleWrite(self.revision, self.presentations,
                                 self.changed)
            merged = _keep_embedded(self.presentations, pres)
            # a write that changes nothing is not a write: a caret left in a
            # text box would otherwise autosave every 15 s, each rewriting the
            # whole file to a synced folder. Equality is exact, so nothing a
            # real edit carries is skipped; the revision stays put because
            # nothing happened that another window has to merge.
            if merged == self.presentations:
                return self.revision
            held, self.presentations = self.presentations, merged
            try:
                self._write()
            except BaseException:
                # not on disk, so not held either: the same save sent again
                # would otherwise look like one that changes nothing
                self.presentations = held
                raise
            self.presentations = held
            self._note_changed(merged)
            self.presentations = merged
            self.revision += 1
            return self.revision

    def stems_taken(self, skip: Path | None = None,
                    skip_str: str | None = None) -> set[str]:
        """Deduped stems of the open tabs (mirrors the page-build order)."""
        taken: set[str] = set()
        for p in self.open:
            if skip is not None and not is_url(p) and Path(p) == skip:
                continue
            if skip_str is not None and p == skip_str:
                continue
            taken.add(stem_for(Path(p), taken))
        return taken


def _read_presentations(d: dict) -> list:
    """A project file's presentations. Plain: this file keeps them as a
    list, and a packed form found here is not unpacked. Where two have a copy
    of their own of one figure, each has a ref of its own for it: the page
    boots without the copies, and cannot tell."""
    return own_copies(plain_presentations(d.get("presentations")))


def _keep_embedded(old: list, new: list) -> list:
    """Carry each deck's ``emb`` block forward when the write omits it.

    The editor autosaves the lean form (refs, no figures) shortly after every
    keystroke, and only rewrites the self-contained form on a deliberate Save
    or after 20 idle seconds. Because this method replaces the whole array, a
    lean write would delete every ``emb`` block from junoview_project.json,
    leaving the figures only in one browser profile's IndexedDB.

    Omission is not deletion, so absence carries forward and an explicit
    ``emb`` (including an empty one, which is what a deck with no placed
    figures sends) replaces it.

    Matched on the deck's name, because a name is the only identity a saved
    presentation has (``as_presentations`` writes no id). Renaming a deck
    therefore drops the carry-forward for one write; the rename is a
    deliberate Save, which sends the self-contained form anyway.
    """
    def key(p):
        return p.get("name") if isinstance(p, dict) else None

    # the clips (`media`) ride the same rule: a lean autosave omits them for
    # the same reason it omits `emb`, and must not lose a video
    held: dict = {}
    for p in old or []:
        k = key(p)
        if not k:
            continue
        for f in ("emb", "media"):
            if isinstance(p.get(f), dict) and p[f]:
                held.setdefault(k, {})[f] = p[f]
    if not held:
        return new
    out = []
    for p in new or []:
        k = key(p)
        if isinstance(p, dict) and k in held:
            add = {f: v for f, v in held[k].items() if f not in p}
            # an explicit block that is missing a copy the deck still shows is
            # a gap, not a deletion. The page boots without the snapshots and
            # fetches them after, so a self-contained write made before they
            # arrived (or by a window whose fetch failed) carries only the
            # figures it could capture. Only a copy of a ref (or clip) the
            # incoming deck still places is carried; a figure taken off the
            # deck goes with its copy, which is the explicit-empty rule above.
            for f, placed in (("emb", _placed_refs), ("media", _placed_clips)):
                mine, theirs = p.get(f), held[k].get(f)
                if f in add or not isinstance(mine, dict) or not theirs:
                    continue
                gap = {r: v for r, v in theirs.items()
                       if r not in mine and r in placed(p)}
                if gap:
                    add[f] = {**mine, **gap}
            # a figure the page has since given a name of its own (a version
            # of its cell) has its copy here under the name it had
            emb, theirs = add.get("emb", p.get("emb")), held[k].get("emb")
            if isinstance(emb, dict) and theirs:
                late = {r: copy_named(r, theirs)
                        for r in sorted(_placed_refs(p) - emb.keys())}
                if any(late.values()):
                    add["emb"] = {**emb, **{r: c for r, c in late.items() if c}}
            if add:
                p = {**p, **add}
        out.append(p)
    return out


def _lecture_slides(p: dict) -> list:
    """The slides a deck keeps as they were in its lectures: a figure one
    shows is kept as any placed figure is."""
    out: list = []
    for lec in p.get("lecs") or []:
        sl = lec.get("sl") if isinstance(lec, dict) else None
        if isinstance(sl, dict):
            out.extend(sl.values())
    return out


def _placed_refs(p: dict) -> set:
    """Every notebook ref a saved deck or collection shows -- the refs the
    editor's embedAssets keys `emb` by: placed cells, flip-book pages,
    legacy panes and a collection's cells."""
    refs: set = set()

    def add(r):
        if isinstance(r, str) and r:
            refs.add(r)
    for s in [*(p.get("slides") or []), *_lecture_slides(p)]:
        if not isinstance(s, dict):
            continue
        for r in s.get("panes") or []:
            add(r)
        for a in s.get("annots") or []:
            if not isinstance(a, dict):
                continue
            if a.get("k") == "cell":
                add(a.get("ref"))
            elif a.get("k") == "flip":
                for fr in a.get("frames") or []:
                    if isinstance(fr, dict):
                        add(fr.get("ref"))
    for it in p.get("items") or []:
        if isinstance(it, dict):
            add(it.get("ref"))
            for u in it.get("under") or []:
                if isinstance(u, dict):
                    add(u.get("ref"))
    return refs


def _placed_clips(p: dict) -> set:
    """Every clip key a saved deck plays: its video/audio items and its
    slides' narration (the keys the editor's mediaEmbed writes)."""
    keys: set = set()
    for s in p.get("slides") or []:
        if not isinstance(s, dict):
            continue
        for a in s.get("annots") or []:
            if (isinstance(a, dict) and a.get("k") == "video"
                    and isinstance(a.get("vkey"), str) and a["vkey"]):
                keys.add(a["vkey"])
        nar = s.get("narr")
        if (isinstance(nar, dict) and isinstance(nar.get("vkey"), str)
                and nar["vkey"]):
            keys.add(nar["vkey"])
    return keys


def _lean(p):
    """A saved deck without its figure and clip copies (the boot form)."""
    if isinstance(p, dict) and ("emb" in p or "media" in p):
        return {k: v for k, v in p.items() if k not in ("emb", "media")}
    return p


def _snap_key(v) -> object:
    """Content identity of one stored copy, for de-duplication."""
    if isinstance(v, dict):
        try:
            k = tuple(sorted(v.items()))
            hash(k)
            return k
        except TypeError:           # a hand-edited value that is a list
            pass
    return ("id", id(v))


def emb_payload(presentations: list, revision: int) -> dict:
    """The figure and clip copies every saved deck carries, each distinct
    copy sent once (``GET /api/emb``).

    The app page boots lean, without these, and fetches them at idle or the
    moment a deck needs one, instead of inlining every deck's ``emb`` in its
    boot JSON. Decks keep their order (the editor absorbs them first come,
    first kept) and each names its copies by position in ``snaps`` and
    ``clips``.
    """
    snaps: list = []
    clips: list = []
    seen_s: dict = {}
    seen_c: dict = {}
    decks = []

    def put(seen, store, v):
        k = _snap_key(v)
        if k not in seen:
            seen[k] = len(store)
            store.append(v)
        return seen[k]
    for p in presentations or []:
        if not isinstance(p, dict):
            continue
        e = p.get("emb") if isinstance(p.get("emb"), dict) else {}
        m = p.get("media") if isinstance(p.get("media"), dict) else {}
        if not (e or m):
            continue
        d: dict = {"name": p.get("name")}
        if e:
            d["emb"] = {r: put(seen_s, snaps, v) for r, v in e.items()}
        if m:
            d["media"] = {r: put(seen_c, clips, v) for r, v in m.items()}
        decks.append(d)
    return {"rev": revision, "snaps": snaps, "clips": clips, "decks": decks}


def _is_deck_file(name: str) -> bool:
    """A saved presentation on disk: name.junoview.html (the polyglot HTML
    save) or a bare-JSON .junoview from before the wrapper existed."""
    low = name.lower()
    return low.endswith(".junoview") or low.endswith(".junoview.html")


def _openable_name(name: str) -> bool:
    """Whether this is a file the app opens: a source, a saved presentation,
    or a .pptx or a PDF to import. The Files pane lists these and dims the
    rest: the same tests _list_dir sorts a folder by."""
    return (bool(source_label(name)) or _is_deck_file(name)
            or is_pptx_name(name) or name.lower().endswith(".pdf"))


def _list_dir(raw: str) -> dict:
    d = Path(raw).expanduser()
    if not d.is_dir():
        raise FileNotFoundError(
            f"Junoview cannot open {d.name}" if d.is_file()
            else f"{d} is not a folder")
    d = d.resolve()
    dirs, nbs, decks, srcs, pdfs = [], [], [], [], []
    # os.scandir, not iterdir + is_dir()/stat() per entry: on Windows the
    # listing itself already carries each entry's type and size, and a
    # separate call per file makes a big (or OneDrive) folder slow to show.
    # DirEntry's is_dir() and stat() follow symlinks, as Path's do.
    try:
        with os.scandir(d) as it:
            entries = sorted(it, key=lambda e: e.name.lower())
    except OSError:
        entries = []
    for p in entries:
        name = p.name
        if name.startswith(".") or name == "__pycache__":
            continue
        try:
            if p.is_dir() and _is_deck_file(name):
                # a .junoview folder is a thing you open, listed with the
                # presentations, not a place you go into
                decks.append({"name": name, "path": str(d / name),
                              "size": "folder", "kind": "folder"})
            elif p.is_dir():
                dirs.append({"name": name, "path": str(d / name)})
            elif Path(name).suffix.lower() == ".ipynb":
                kb = max(1, p.stat().st_size // 1024)
                nbs.append({"name": name, "path": str(d / name),
                            "size": f"{kb} KB"})
            elif _is_deck_file(name):
                # saved presentations open from the same dialog
                kb = max(1, p.stat().st_size // 1024)
                decks.append({"name": name, "path": str(d / name),
                              "size": f"{kb} KB"})
            elif is_pptx_name(name):
                # a .pptx presentation imports from this dialog too. Listed
                # with the decks, carrying its kind, because that is the shelf
                # a person looks on for a presentation.
                kb = max(1, p.stat().st_size // 1024)
                decks.append({"name": name, "path": str(d / name),
                              "size": f"{kb} KB", "kind": ".pptx"})
            elif name.lower().endswith(".pdf"):
                # a PDF's pages come in as slides. Listed after everything
                # else on the shelf: a folder can hold many.
                kb = max(1, p.stat().st_size // 1024)
                pdfs.append({"name": name, "path": str(d / name),
                             "size": f"{kb} KB", "kind": ".pdf"})
            elif source_label(name):
                # every other source the producer table knows: Markdown,
                # Quarto, LaTeX, csv/tsv. Without them the same file would
                # open or not depending on the entry point. The label comes
                # from SOURCES rather than a second list in this file.
                kb = max(1, p.stat().st_size // 1024)
                srcs.append({"name": name, "path": str(d / name),
                             "size": f"{kb} KB",
                             "kind": source_label(name)})
        except OSError:
            continue
    parent = str(d.parent) if d.parent != d else ""
    return {"dir": str(d), "parent": parent, "dirs": dirs,
            "notebooks": nbs, "decks": decks + pdfs, "sources": srcs}


def _app_page(state: _AppState, *, warm: bool = False) -> bytes:
    """The whole app page for the session's open notebooks, as bytes.

    Each notebook's shell comes from server/shells.py, so a notebook that
    has not changed since the last build is not parsed or rendered again,
    and the stylesheets and scripts are links to content-hashed files the
    browser keeps (render/static.py). ``warm``: this is the startup
    pre-render, run while the browser is still starting.
    """
    shells: list[Shell] = []
    pruned: list[str] = []
    taken: set[str] = set()
    opened = list(state.open)
    # every URL notebook downloads at once, rather than one after another
    # with a 30 s timeout each inside the loop below
    fetched = DOWNLOADS.fetch([p for p in opened if is_url(p)], warm=warm)
    for p in opened:
        if is_url(p):
            got = fetched.get(p)
            try:
                if got is None:
                    raise ValueError("not downloaded")
                stem = stem_for(Path(url_stem(got[0]) + ".ipynb"), taken)
                shell = url_shell(p, got[1], stem)
            except Exception:       # noqa: BLE001 -- likely transient
                continue            # keep the URL in the session
            taken.add(stem)
            shells.append(shell)
            continue
        f = Path(p)
        stem = stem_for(f, taken)
        try:
            # lenient: a corrupt deck file beside a healthy notebook opens it
            # deckless; only a notebook that is really gone or bad is pruned
            # below
            shell = local_shell(local_source(f, stem, str(f)), lenient=True)
        except (OSError, ValueError) as e:
            pruned.append(p)
            why = ("is not there any more" if isinstance(e, FileNotFoundError)
                   else "could not be read")
            state.notes.append(f"{f.name} {why}, so it is closed")
            continue
        taken.add(stem)
        shells.append(shell)
    with state.lock:
        try:
            state._sync()           # the page boots from what is on disk now
        except OSError:
            pass                    # held by something else: the next write
        if pruned:                  # notebooks meanwhile deleted / moved
            state.open = [p for p in state.open if p not in pruned]
            state._write_lists()
    boot = _boot_json(state)
    if not warm:
        state.notes = []
    return encode_pieces(page_pieces(
        mode="app", title=page_title([s.title for s in shells]),
        # every notebook but the first arrives hidden (join_shells)
        shells=join_shells([s.body() for s in shells]),
        app_data=boot, asset_base="/static/",
        math=any(s.math for s in shells),
        # the slide editor loads when it is first needed (app.js jvDeck)
        deferred=True))


def _boot_json(state: _AppState) -> bytes:
    """The page's boot JSON, encoded once per state of the project.

    On a project with many saved decks this is megabytes, and encoding it
    was a large share of every page build. It changes only when a save
    lands -- which replaces ``presentations`` and bumps ``revision`` --
    or the recent list moves, so that is the key.
    """
    key = (state.revision, id(state.presentations), tuple(state.recent),
           state.token, str(state.root), tuple(state.notes))
    cached = state.boot_json
    if cached is not None and cached[0] == key:
        return cached[1]
    # Lean boot: the decks without their figure and clip copies, which the
    # editor fetches from /api/emb once the page is up. `lazyEmb` says there
    # is something to fetch; without it the editor behaves as it does on the
    # static page.
    held = state.presentations
    body = app_data_json("app", {
        "token": state.token,
        "root": str(state.root),
        "presentations": [_lean(p) for p in held],
        "lazyEmb": any(isinstance(p, dict) and (p.get("emb") or p.get("media"))
                       for p in held),
        # the client echoes this back on every save so a second
        # window's stale whole-array write is refused, not applied
        "rev": state.revision,
        "recent": state.recent,
        "notes": state.notes,
    }).encode("utf-8")
    state.boot_json = (key, body)
    return body
