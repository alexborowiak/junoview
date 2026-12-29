"""The live server, a prototype.

``junoview --live-server`` runs a small web server that several people's
browsers share a presentation through: each save goes up, everyone else who
has it open gets it a moment later, and each sees who else is there and on
which slide. Someone runs it on a machine the group can reach (a lab
desktop, a university VM, a small cloud server); nothing goes through
junoview.com, which only serves the app.

This is not the local app's server opened up. The local app binds 127.0.0.1
and can touch anything the user can. This one touches only its own data
folder, holds no notebook and runs no code; everything it stores came from a
browser and goes back out as JSON.

Who gets into a shared presentation is the room's ``access``:

``link``      anyone holding the link (the room id is 128 random bits)
``passcode``  the link and a passcode (stored as a PBKDF2 hash)
``emails``    the link and a one-time code sent to an address on the list

The person who runs the server holds its host key (printed at start, kept in
the data folder): only that key makes rooms, so a server on the open internet
is not a free file host. Whoever makes a room gets its owner token, which can
change the access later; changing it signs everyone else out.

A save is a few small changes (apply_ops), each naming a slide, an object or
a comment by its id, applied here in the order they come and sent on as
applied; pictures are kept once per room (_lean). Two edits to one box's text
both stay unless they overlap, when the last wins.

Not provided: accounts, HTTPS (put Caddy or the university's proxy in
front), or any claim to have been security-reviewed. The panel says so.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import http.server
import json
import os
import queue
import re
import secrets
import shutil
import smtplib
import sys
import tempfile
import threading
import time
from email.message import EmailMessage
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from ..notebook import deck_pack

API = "/live/api"
DEFAULT_ORIGINS = ("https://junoview.com", "https://www.junoview.com")
MODES = ("link", "passcode", "emails")
# what a link lets its holders do, least to most
# "follow": follows the person who made the link through the presentation,
# view only; comments and chat unless that person turned them off (an
# invite's `talk`)
# "present": edits as "edit" does, and presents to the follow links'
# followers from another computer
ROLES = ("follow", "comment", "text", "edit", "present", "admin")
# the roles that change anything, pictures included
WRITERS = ("edit", "present", "admin")
LOG_KEEP = 300    # changes listed per presentation
CHAT_KEEP = 300   # chat lines kept per presentation
# a sign-in lasts this long after it was last used: every connect asks /me,
# which renews it
TOKEN_DAYS = 30
CODE_MINUTES = 10
TRIES = 8         # wrong passcodes or codes, per presentation and visitor
SENDS = 5         # emailed codes asked for, the same -- both in ten minutes
MAX_PEOPLE = 60   # per presentation: open streams, and the "here" list
# a lecture's followers are counted apart. Each holds one stream (a thread)
# and is left off the "here" list, which goes to everyone on every
# heartbeat.
MAX_FOLLOWERS = 300
# what this server can do, as one number the editor compares with its own:
# 1 = small changes (PATCH), Follow along, private questions, the disk
# report. A server without it is older than all of those, and the Servers
# page then says to update it (on Railway, the Update button).
# 2 = Present links: presenting to the followers from another computer, one
# computer holding control at a time.
# 3 = the followers see the presenter's sliders move, and what code printed.
LIVE_API = 3
# what the code of one presenter's show may have printed, as JSON: more than
# this and the oldest goes (its pictures are in it)
RAN_KEPT = 8 * 1024 * 1024
# seconds between a stream's keep-alives -- also how soon a page that
# vanished without a goodbye is noticed (its next write fails)
HEARTBEAT = 15
_ROOM_RE = re.compile(r"^[A-Za-z0-9_-]{16,64}$")
# A picture goes up once. Every picture in a presentation (a figure's
# snapshot, a pasted image, a clip) is a data: URL inside its JSON, and
# sending them with every save would repeat them for every browser. The room
# keeps each one as a file named by the SHA-256 of its text; the stored
# presentation says `jvasset:<hash>` in its place, and the editor fetches
# each picture once (66-live.js liveFat). Short ones stay where they are: a
# reference would cost more.
ASSET_MIN = 4096
_DATA_URL = re.compile(r"data:[A-Za-z]+/[A-Za-z0-9.+-]+;base64,"
                       rf"[A-Za-z0-9+/=]{{{ASSET_MIN},}}")
_ANY_DATA_URL = re.compile(r"data:[A-Za-z]+/[A-Za-z0-9.+-]+;base64,"
                           r"[A-Za-z0-9+/=]+")
_ASSET_REF = re.compile(r"jvasset:([0-9a-f]{64})")
_HASH_RE = re.compile(r"^[0-9a-f]{64}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_LOOPBACK = re.compile(r"^http://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$")


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def hash_secret(secret: str, salt: bytes | None = None) -> str:
    """A passcode or a sign-in code as ``salt$hash`` -- never the thing."""
    salt = salt or secrets.token_bytes(16)
    h = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt, 200_000)
    return _b64(salt) + "$" + _b64(h)


def check_secret(secret: str, stored: str) -> bool:
    try:
        salt, _ = stored.split("$", 1)
        want = hash_secret(secret, _unb64(salt))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(want, stored)


def clean_emails(raw: Any) -> list[str]:
    """The allow-list as lower-case addresses; anything else is dropped."""
    if isinstance(raw, str):
        raw = re.split(r"[\s,;]+", raw)
    if not isinstance(raw, list):
        return []
    out = []
    for e in raw:
        e = str(e).strip().lower()
        if _EMAIL_RE.match(e) and e not in out:
            out.append(e)
    return out


class LiveError(Exception):
    def __init__(self, status: int, msg: str, extra: dict | None = None):
        super().__init__(msg)
        self.status = status
        # more for the editor to act on, beside the text (the pictures a save
        # named that the room does not hold yet)
        self.extra = extra or {}


class LiveStore:
    """Rooms on disk, plus who is listening to each.

    One lock guards it all: a room's writes are rare (a save every second
    or so at most per person) and tiny next to the network.
    """

    def __init__(self, data: Path, mailer=None):
        self.data = data
        (data / "rooms").mkdir(parents=True, exist_ok=True)
        self.secret = self._keep("secret", lambda: secrets.token_hex(32))
        # a host with no lasting disk (or one set up by a form) names the key
        # in its environment instead
        self.host_key = (os.environ.get("JUNOVIEW_LIVE_HOST_KEY")
                         or self._keep("host-key",
                                       lambda: secrets.token_urlsafe(18)))
        self.lock = threading.Lock()
        self.rooms: dict[str, dict] = {}
        self.listeners: dict[str, list[queue.Queue]] = {}
        self.people: dict[str, dict[str, dict]] = {}
        # where each room's presenter is (slide, step, pointer), for a
        # follower who opens the link mid-lecture; never on disk
        self.leads: dict[str, dict] = {}
        # what code on its slides printed in this show, by object, for the
        # same follower; never on disk
        self.ran: dict[str, dict] = {}
        # which sign-in the followers follow now, one at a time: {fp, name,
        # t}; never on disk, never sent with its fp
        self.control: dict[str, dict] = {}
        self.codes: dict[tuple[str, str, str], dict] = {}
        self.fails: dict[tuple[str, str], list[float]] = {}
        self.sends: dict[tuple[str, str], list[float]] = {}
        self.mailer = mailer or send_code_email

    def _keep(self, name: str, make) -> str:
        p = self.data / name
        if p.exists():
            return p.read_text(encoding="utf-8").strip()
        v = make()
        p.write_text(v, encoding="utf-8")
        try:
            os.chmod(p, 0o600)
        except OSError:
            pass
        return v

    # ---- rooms ----------------------------------------------------------
    def _path(self, room: str, part: str) -> Path:
        if not _ROOM_RE.match(room):
            raise LiveError(404, "no such presentation")
        return self.data / "rooms" / f"{room}.{part}.json"

    def room(self, room: str) -> dict:
        if room in self.rooms:
            return self.rooms[room]
        p = self._path(room, "meta")
        if not p.exists():
            raise LiveError(404, "no such presentation")
        meta = json.loads(p.read_text(encoding="utf-8"))
        self.rooms[room] = meta
        return meta

    def _save_meta(self, room: str, meta: dict) -> None:
        self._path(room, "meta").write_text(json.dumps(meta),
                                            encoding="utf-8")

    # ---- Pictures, kept once per room ---------------------------------------
    def _assets(self, room: str) -> Path:
        if not _ROOM_RE.match(room):
            raise LiveError(404, "no such presentation")
        return self.data / "rooms" / f"{room}.assets"

    def _lean(self, room: str, text: str, write: bool = True) -> str:
        """`text` with each long data: URL kept as a file of the room's and
        named in its place (`jvasset:<sha256>`). A presentation stored whole,
        or sent whole by an older editor, goes in this way. With `write`
        False the URLs are only named: a link that may not add pictures never
        puts a file on this server's disk."""
        if "data:" not in text:
            return text
        folder = self._assets(room)

        def keep(m: re.Match) -> str:
            data = m.group(0)
            h = hashlib.sha256(data.encode("ascii")).hexdigest()
            p = folder / h
            if write and not p.exists():
                folder.mkdir(parents=True, exist_ok=True)
                p.write_text(data, encoding="ascii")
            return "jvasset:" + h
        return _DATA_URL.sub(keep, text)

    def _missing(self, room: str, text: str) -> list[str]:
        """The pictures `text` names that the room does not hold."""
        folder = self._assets(room)
        out = []
        for h in _ASSET_REF.findall(text):
            if h not in out and not (folder / h).exists():
                out.append(h)
        return out

    def _deck_text(self, room: str) -> str:
        """The stored presentation, made lean once if it was stored whole."""
        path = self._path(room, "deck")
        text = path.read_text(encoding="utf-8")
        lean = self._lean(room, text)
        if lean != text:
            path.write_text(lean, encoding="utf-8")
        return lean

    def get_asset(self, room: str, tok: str, h: str) -> str:
        with self.lock:
            self.who(room, tok)
        if not _HASH_RE.match(h):
            raise LiveError(404, "no such picture")
        # read outside the lock: a picture can be megabytes, and a file
        # once written never changes (its name is its contents)
        p = self._assets(room) / h
        try:
            return p.read_text(encoding="ascii")
        except OSError:
            raise LiveError(404, "no such picture") from None

    def put_asset(self, room: str, tok: str, h: str, body: dict) -> dict:
        """One picture a save is about to name. Only a link that may add
        pictures (edit, admin) sends one; it must be a data: URL, and its
        name must be its own hash, so no one can put one picture under
        another's name."""
        data = body.get("data")
        if not isinstance(data, str) or not _ANY_DATA_URL.fullmatch(data):
            raise LiveError(400, "that is not a picture")
        if not _HASH_RE.match(h) or \
                hashlib.sha256(data.encode("ascii")).hexdigest() != h:
            raise LiveError(400, "that picture's name is not its hash")
        with self.lock:
            me = self.who(room, tok)
            if me["role"] not in WRITERS:
                raise LiveError(403, "this link cannot add pictures")
            folder = self._assets(room)
            folder.mkdir(parents=True, exist_ok=True)
            p = folder / h
            if not p.exists():
                p.write_text(data, encoding="ascii")
        return {"have": h}

    # ---- Rooms hold links, each with what its holders may do ----
    # A room has invites (links), each with a role (ROLES), its own way in
    # (link / passcode / emails) and its own generation: changing how one
    # link gets in, or revoking it, signs out only the people who came in by
    # it. The role is read from the invite on every request, so changing what
    # a link may do applies at once. Rooms stored with one way in at the top
    # level read as one "main" invite that edits (_invites).
    def _invites(self, meta: dict) -> dict:
        if "invites" not in meta:
            meta["invites"] = {"main": {
                "role": "edit", "mode": meta.get("mode", "link"),
                "pass": meta.get("pass", ""),
                "emails": meta.get("emails", []), "gen": meta.get("gen", 1),
                "anim": True}}
        return meta["invites"]

    def _invite(self, meta: dict, iid: str) -> tuple[str, dict]:
        inv = self._invites(meta)
        if not iid and len(inv) == 1:     # a link from a room stored before invites
            iid = next(iter(inv))
        got = inv.get(str(iid))
        if not got or got.get("revoked"):
            raise LiveError(404, "that link no longer works -- ask for a "
                            "new one")
        return str(iid), got

    def _host(self, host_key: str) -> None:
        # bytes: compare_digest refuses a str that is not ASCII (a 500)
        if not hmac.compare_digest(str(host_key).encode("utf-8"),
                                   self.host_key.encode("utf-8")):
            raise LiveError(403, "that is not this server's host key")

    def create(self, host_key: str, name: str, deck: Any,
               access: dict, invites: Any = None,
               copies: bool = True) -> dict:
        self._host(host_key)
        _deck_ok(deck)
        asked = invites if isinstance(invites, list) and invites \
            else [dict(access or {}, role="edit")]
        room = secrets.token_urlsafe(16)
        meta: dict[str, Any] = {
            "name": str(name or "presentation")[:200], "rev": 1, "by": "",
            "created": int(time.time()), "copies": bool(copies),
            "invites": {}, "log": []}
        for a in asked[:20]:
            meta["invites"][secrets.token_urlsafe(6)] = _new_invite(
                a, "owner")
        with self.lock:
            self._path(room, "deck").write_text(self._lean(room, deck),
                                                encoding="utf-8")
            self._save_meta(room, meta)
            self.rooms[room] = meta
        return {"room": room, "token": self.token(room, "owner", "", meta),
                "rev": 1, "invites": self._views(meta)}

    # ---- The host's own view, for the Servers page ----
    # Whoever holds the host key made every room here, so the key lists them,
    # opens any of them as its owner, and takes one off the server.
    def _room_bytes(self, room: str) -> int:
        n = 0
        for f in (self.data / "rooms").glob(f"{room}.*"):
            try:
                if f.is_dir():
                    n += sum(x.stat().st_size for x in f.iterdir())
                else:
                    n += f.stat().st_size
            except OSError:
                pass
        return n

    def disk(self) -> dict:
        """How full the server's disk is, for the Servers page (on a host,
        the volume at /data fills up before anything says so)."""
        try:
            u = shutil.disk_usage(self.data)
            return {"free": u.free, "total": u.total}
        except OSError:
            return {}

    def host_rooms(self, host_key: str) -> list[dict]:
        self._host(host_key)
        out = []
        with self.lock:
            now = time.time()
            for p in (self.data / "rooms").glob("*.meta.json"):
                room = p.name.split(".", 1)[0]
                try:
                    meta = self.room(room)
                except (LiveError, ValueError, OSError):
                    continue
                log = meta.get("log") or []
                here = [v for v in self.people.get(room, {}).values()
                        if now - v["t"] <= 70]
                out.append({"room": room, "name": meta["name"],
                            "created": meta.get("created", 0),
                            "changed": log[-1]["t"] if log
                            else meta.get("created", 0),
                            "here": len(here),
                            "links": len(self._views(meta)),
                            "bytes": self._room_bytes(room)})
        out.sort(key=lambda r: -r["changed"])
        return out

    def host_open(self, host_key: str, room: str) -> dict:
        self._host(host_key)
        with self.lock:
            meta = self.room(room)
            deck = self._deck_text(room)
            return {"room": room, "name": meta["name"], "rev": meta["rev"],
                    "deck": deck, "invites": self._views(meta),
                    "token": self.token(room, "owner", "", meta)}

    def host_remove(self, host_key: str, room: str) -> dict:
        self._host(host_key)
        self.end_streams(room)
        with self.lock:
            self.room(room)   # a 404 for a room that is not here
            for p in (self.data / "rooms").glob(f"{room}.*.json"):
                p.unlink(missing_ok=True)
            shutil.rmtree(self._assets(room), ignore_errors=True)
            self.rooms.pop(room, None)
            self.people.pop(room, None)
            self.listeners.pop(room, None)
            self.leads.pop(room, None)
            self.ran.pop(room, None)
            self.control.pop(room, None)
        return {"removed": room}

    def _views(self, meta: dict) -> list[dict]:
        """The links as an admin sees them: never a passcode's hash."""
        return [{"id": k, "role": v["role"], "mode": v["mode"],
                 "emails": v.get("emails", []), "anim": v.get("anim", True),
                 "talk": v.get("talk", True),
                 "ahead": bool(v.get("ahead", False))}
                for k, v in self._invites(meta).items()
                if not v.get("revoked")]

    def invites(self, room: str, tok: str) -> list[dict]:
        with self.lock:
            me = self.who(room, tok)
            if me["role"] != "admin":
                raise LiveError(403, "only an admin can see the links")
            return self._views(self.room(room))

    def add_invite(self, room: str, tok: str, body: dict) -> dict:
        with self.lock:
            me = self.who(room, tok)
            if me["role"] != "admin":
                raise LiveError(403, "only an admin can make links")
            meta = self.room(room)
            inv = self._invites(meta)
            if len([v for v in inv.values() if not v.get("revoked")]) >= 20:
                raise LiveError(400, "twenty links is the most one "
                                "presentation can have")
            iid = secrets.token_urlsafe(6)
            # a follow link follows whoever made it: the owner (any of their
            # sign-ins), or this admin's own sign-in
            inv[iid] = _new_invite(body, "owner" if me["who"] == "owner"
                                   else me["fp"])
            self._save_meta(room, meta)
            return [v for v in self._views(meta) if v["id"] == iid][0]

    def set_invite(self, room: str, tok: str, iid: str, body: dict) -> dict:
        """Change one link. What it may do (role, animations) applies at
        once; how it gets in (mode, passcode, emails) or revoking it signs
        out whoever came in by it, and only them."""
        with self.lock:
            me = self.who(room, tok)
            if me["role"] != "admin":
                raise LiveError(403, "only an admin can change links")
            meta = self.room(room)
            iid, inv = self._invite(meta, iid)
            # comments and chat on or off for a follow link, alone, is said to
            # its holders and ends no one's stream (hundreds of followers
            # reconnecting at once for a switch). Looking ahead changes what
            # its followers hold, so they pull it again.
            again, rev = False, 0
            if body and set(body) <= {"talk", "ahead"}:
                if "talk" in body:
                    inv["talk"] = bool(body["talk"])
                if "ahead" in body:
                    inv["ahead"] = bool(body["ahead"])
                self._save_meta(room, meta)
                talk = {"invite": iid, "talk": inv.get("talk", True)}
                again = "ahead" in body
                rev = meta["rev"]
            else:
                talk = None
        if talk is not None:
            self.broadcast(room, "talk", talk)
            if again:
                self.broadcast(room, "deck", {"rev": rev, "by": "",
                                              "from": "", "again": True},
                               to="follow",
                               only=lambda q: getattr(q, "inv", "") == iid)
            return dict([v for v in self.invites(room, tok)
                         if v["id"] == iid][0], revoked=False)
        with self.lock:
            me = self.who(room, tok)
            meta = self.room(room)
            iid, inv = self._invite(meta, iid)
            out = False
            if "talk" in body:
                inv["talk"] = bool(body["talk"])
            if body.get("revoke"):
                inv["revoked"] = True
                out = True
            if "role" in body:
                if body["role"] not in ROLES:
                    raise LiveError(400, "no such role")
                inv["role"] = body["role"]
            if "anim" in body:
                inv["anim"] = bool(body["anim"])
            if "mode" in body:
                inv.update(_access(body))
                inv["gen"] = int(inv.get("gen", 1)) + 1
                out = True
            self._save_meta(room, meta)
            # ...and off the list of who is here: the ones still allowed in
            # say so again when their new stream opens
            if out:
                self.people.pop(room, None)
            view = {"id": iid, "role": inv["role"], "mode": inv["mode"],
                    "emails": inv.get("emails", []),
                    "anim": inv.get("anim", True),
                    "talk": inv.get("talk", True),
                    "ahead": bool(inv.get("ahead", False)),
                    "revoked": bool(inv.get("revoked"))}
        self.broadcast(room, "access", {"invite": iid, "out": out})
        # every stream opened on that link ends after saying so: a token is
        # checked when a stream opens, so one opened on the old setting would
        # otherwise go on carrying names and slides. The people still allowed
        # in reconnect and read their role afresh.
        self.end_streams(room, iid)
        return view

    def set_access(self, room: str, tok: str, access: dict) -> dict:
        """Sets the access of the one link of a room stored before invites."""
        with self.lock:
            meta = self.room(room)
            first = next(iter(self._invites(meta)))
        v = self.set_invite(room, tok, first, dict(access))
        return {"mode": v["mode"], "token": tok}

    def settings(self, room: str, tok: str, body: dict) -> dict:
        with self.lock:
            me = self.who(room, tok)
            if me["role"] != "admin":
                raise LiveError(403, "only an admin can change this")
            meta = self.room(room)
            if "copies" in body:
                meta["copies"] = bool(body["copies"])
            self._save_meta(room, meta)
            out = {"copies": meta.get("copies", True)}
        self.broadcast(room, "settings", out)
        return out

    def info(self, room: str, iid: str = "") -> dict:
        meta = self.room(room)
        iid, inv = self._invite(meta, iid)
        return {"name": meta["name"], "mode": inv["mode"],
                "role": inv["role"], "copies": meta.get("copies", True),
                "talk": inv.get("talk", True), "prototype": True}

    def me(self, room: str, tok: str) -> dict:
        """What this sign-in may do now, and the sign-in renewed: the editor
        asks this on every connect, so only a presentation nobody opened for
        TOKEN_DAYS lapses."""
        with self.lock:
            me = self.who(room, tok)
            meta = self.room(room)
            renewed = self._sign(dict(
                me["claims"], e=int(time.time()) + TOKEN_DAYS * 86400))
            # `ops`: this server takes a save as changes (PATCH); an editor
            # talking to an older one sends the deck whole.
            # `talk`: whether a follower may comment and chat; `lead`:
            # whether this sign-in is someone's to follow
            # `control`: who the followers follow now
            # `paused`: sharing to the followers paused
            return {"talk": me["talk"], "lead": self._leads(meta, me),
                    "paused": bool(meta.get("paused")),
                    # how many slides have been shown
                    "shown": len(meta.get("shown") or {}),
                    "control": self._control_out(room, me["fp"]),
                    "role": me["role"], "anim": me["anim"],
                    "owner": me["who"] == "owner",
                    "copies": meta.get("copies", True),
                    "name": meta["name"], "token": renewed, "ops": 1}

    # ---- getting in -----------------------------------------------------
    def token(self, room: str, who: str, iid: str, meta: dict) -> str:
        gen = 1 if not iid else self._invites(meta)[iid].get("gen", 1)
        # `n`: each sign-in has its own, kept when it is renewed; a place in
        # "who is here" is tied to it
        return self._sign({"r": room, "w": who, "i": iid, "g": gen,
                           "n": secrets.token_urlsafe(6),
                           "e": int(time.time()) + TOKEN_DAYS * 86400})

    def _sign(self, claims: dict) -> str:
        body = json.dumps(claims, separators=(",", ":")).encode("utf-8")
        sig = hmac.new(self.secret.encode(), body, "sha256").digest()
        return _b64(body) + "." + _b64(sig)

    def who(self, room: str, tok: str) -> dict:
        """Who a token says it is, for this room, and what that lets them
        do now -- or LiveError(401). {who, invite, role, anim, fp, claims}:
        `fp` names the sign-in itself (who, by which link, which sign-in),
        the same across renewals; `claims` is the token's body."""
        try:
            body_s, sig_s = str(tok).split(".", 1)
            body = _unb64(body_s)
            want = hmac.new(self.secret.encode(), body, "sha256").digest()
            if not hmac.compare_digest(want, _unb64(sig_s)):
                raise ValueError
            d = json.loads(body)
            if not isinstance(d, dict):
                raise ValueError
        except (ValueError, TypeError):
            raise LiveError(401, "sign in again") from None
        meta = self.room(room)
        if d.get("r") != room or d.get("e", 0) < time.time():
            raise LiveError(401, "sign in again")
        who = str(d.get("w", ""))
        # a token made before the nonce (`n`) shares its fp with the other
        # such tokens of its link -- a weaker tie, kept as it is when the
        # token is renewed, so the place it took in the list stays its own
        fp = f"{who}|{d.get('i') or ''}|{d.get('n') or ''}"
        if who == "owner":
            return {"who": who, "invite": "", "role": "admin", "anim": True,
                    "talk": True, "fp": fp, "claims": d}
        inv = self._invites(meta)
        # a token from before invites carries no invite: use the room's first
        iid = str(d.get("i") or next(iter(inv)))
        got = inv.get(iid)
        if (not got or got.get("revoked")
                or d.get("g") != got.get("gen", 1)):
            raise LiveError(401, "sign in again")
        if who.startswith("guest:") and \
                who[6:] not in got.get("emails", [who[6:]]):
            raise LiveError(401, "sign in again")
        return {"who": who, "invite": iid, "role": got["role"],
                "anim": got.get("anim", True),
                "talk": got.get("talk", True), "fp": fp, "claims": d}

    # ---- The person a follow link follows ----
    def _leads(self, meta: dict, me: dict) -> bool:
        """Whether sign-in `me` is the one some follow link follows: the
        owner for a link the owner made, an admin's own sign-in for one that
        admin made, and anyone who came in by a Present link while there is a
        follow link to present to."""
        for v in self._invites(meta).values():
            if v.get("role") != "follow" or v.get("revoked"):
                continue
            lead = v.get("lead", "owner")
            if (lead == "owner" and me["who"] == "owner") or \
                    lead == me["fp"] or me["role"] == "present":
                return True
        return False

    # ---- One computer presents at a time ----
    def _control_out(self, room: str, fp: str) -> dict | None:
        """Who the followers follow now, as sign-in `fp` is told it: their
        name, whether it is `you`, and whether every page of theirs has
        closed (`gone`). None: nobody yet, or a holder whose pages all
        closed over a minute ago. Under the lock."""
        c = self.control.get(room)
        if not c:
            return None
        gone = not self._open(room, c["fp"])
        if gone and time.time() - c["t"] >= 60:
            return None
        return {"name": c["name"], "you": c["fp"] == fp, "gone": gone}

    def _open(self, room: str, fp: str) -> bool:
        """Whether sign-in `fp` has a page open here (a stream)."""
        return any(getattr(q, "fp", "") == fp
                   for q in self.listeners.get(room, []))

    def _control_say(self, room: str) -> None:
        """Tell everyone but the followers who presents now -- the holder's
        own pages that it is them. Not under the lock."""
        with self.lock:
            c = self.control.get(room)
            if not c:
                return
            fp = c["fp"]
            mine, theirs = (self._control_out(room, fp),
                            self._control_out(room, ""))
        self.broadcast(room, "control", mine or {}, to="others",
                       only=lambda q: getattr(q, "fp", "") == fp)
        self.broadcast(room, "control", theirs or {}, to="others",
                       only=lambda q: getattr(q, "fp", "") != fp)

    def lead(self, room: str, tok: str, body: dict) -> dict:
        """Where the presenter is: the slide (by sid, and its place), the
        step of its builds, presenting or editing, the pointer over the
        slide as fractions of its width and height (none: off it), and the
        sliders on the slide that were moved (`kn`), with what code printed
        or drew for them (`ran`). Kept in memory for whoever opens the link
        next, and sent to the followers alone. Nothing else of the
        presenter's screen is.

        One computer presents at a time. Whoever sends this first holds
        control; another sign-in that may lead (the owner at home, a Present
        link at the lectern) is refused (409, with who holds it) unless it
        `take`s control, which the editor does when it starts presenting or
        when Take control is pressed. A holder whose pages have all closed
        for a minute holds it no longer."""
        with self.lock:
            me = self.who(room, tok)
            meta = self.room(room)
            if not self._leads(meta, me):
                raise LiveError(403, "no follow link follows you here")
            c = self.control.get(room)
            now = time.time()
            if c and c["fp"] != me["fp"] and not body.get("take") and (
                    self._open(room, c["fp"]) or now - c["t"] < 60):
                raise LiveError(409, f"{c['name']} is presenting to the "
                                "followers", {"control": self._control_out(
                                    room, me["fp"])})
            name = str(body.get("name", ""))[:60] or "Someone"
            took = not c or c["fp"] != me["fp"] or c["name"] != name
            if not c or c["fp"] != me["fp"]:
                self.ran.pop(room, None)   # another computer's show
            self.control[room] = {"fp": me["fp"], "name": name, "t": now}

            def num(v: Any, lo: float, hi: float) -> float | None:
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    return None
                return min(hi, max(lo, float(v)))
            n, step = num(body.get("n"), 0, 1e6), num(body.get("step"), 0, 1e6)
            st = {"s": str(body.get("s", ""))[:80],
                  "n": int(n or 0), "step": int(step or 0),
                  "mode": "show" if body.get("mode") == "show" else "edit",
                  "x": num(body.get("x"), 0, 1), "y": num(body.get("y"), 0, 1),
                  "away": bool(body.get("away")),
                  "name": str(body.get("name", ""))[:60],
                  # the pointer tool, and a black screen
                  "tool": body.get("tool") if body.get("tool") in (
                      "laser", "lens") else "",
                  "black": bool(body.get("black")),
                  "kn": _knob_values(body.get("kn")),
                  "t": int(time.time() * 1000)}
            self.leads[room] = st
            ran = self._keep_ran(room, st, body.get("ran"))
            followers = sum(1 for q in self.listeners.get(room, [])
                            if getattr(q, "role", "") == "follow")
            paused = bool(meta.get("paused"))
            reveal = None if paused else self._mark_shown(
                room, meta, st, body.get("hold"))
            ahead = _ahead_ids(meta)
            shown = len(meta.get("shown") or {})
        # what this showed for the first time goes to the followers first, so
        # the slide is theirs when they are told to go to it
        if reveal:
            self.broadcast(room, "reveal", {"ops": reveal}, to="follow",
                           only=lambda q: getattr(q, "inv", "") not in ahead)
        # kept while paused, for when sharing is back on, and sent to no
        # follower meanwhile
        if not paused:
            if ran:
                self.broadcast(room, "ran", {"ran": ran}, to="follow")
            self.broadcast(room, "lead", st, to="follow")
        if took:
            self._control_say(room)
        return {"followers": followers, "shown": shown}

    def _keep_ran(self, room: str, st: dict, ran: Any) -> dict:
        """What code printed or drew, by object, kept until the show ends.
        Returns what is new. Under the lock."""
        if st["mode"] != "show":
            self.ran.pop(room, None)
            return {}
        new = {str(k)[:80]: v for k, v in ran.items()
               if isinstance(v, dict)} if isinstance(ran, dict) else {}
        if new:
            kept = self.ran.setdefault(room, {})
            for k, v in new.items():
                kept.pop(k, None)      # the newest is last
                kept[k] = v
            while kept and len(json.dumps(kept)) > RAN_KEPT:
                k = next(iter(kept))
                del kept[k]
                new.pop(k, None)
        return new

    def _mark_shown(self, room: str, meta: dict, st: dict,
                    hold: Any) -> list | None:
        """The presenter's slide is shown now, all but `hold`: the objects
        whose click has not come. Presenting, that is as the presenter's own
        screen has them; editing, it is every object with a build, so
        leafing through in the editor gives nothing away (66-live.js
        liveHeld). What was revealed stays revealed. Returns the changes that
        bring a follower's copy up to it, or None. Under the lock."""
        if st["away"] or not st["s"] or not any(
                v.get("role") == "follow" and not v.get("revoked")
                and not v.get("ahead")
                for v in self._invites(meta).values()):
            return None
        held: list[str] = []
        if isinstance(hold, list):
            held = [str(x)[:80] for x in hold
                    if isinstance(x, str) and x][:500]
        shown = meta.get("shown")
        shown = shown if isinstance(shown, dict) else {}
        sid, prev = st["s"], shown.get(st["s"])
        now = held if prev is None else [x for x in prev if x in held]
        if prev is not None and now == prev:
            return None
        main = _main_deck(json.loads(self._deck_text(room)))
        sids = [_key(x, i, "sid") for i, x in enumerate(_slides(main))]
        if sid not in sids or sid in _private_sids(main):
            return None
        shown = {k: v for k, v in shown.items() if k in sids}
        shown[sid] = now
        meta["shown"] = shown
        self._save_meta(room, meta)
        view = follower_view(main, frozenset(), shown)
        vs = _slides(view)
        j = next(i for i, x in enumerate(vs) if _key(x, i, "sid") == sid)
        if prev is None:
            return [{"o": "S+", "s": sid, "v": vs[j], "at": j}]
        out = []
        for k, a in enumerate(_slides({"slides": vs[j].get("annots")})):
            oid = a.get("oid")
            if oid in prev and oid not in now:
                out.append({"o": "A+", "s": sid, "i": oid, "v": a, "at": k})
        return out

    def get_lead(self, room: str, tok: str) -> dict:
        with self.lock:
            me = self.who(room, tok)
            # paused, a follower is told only that
            if me["role"] == "follow" and self.room(room).get("paused"):
                return {"paused": True}
            st = dict(self.leads.get(room) or {})
            if self.ran.get(room):
                st["ran"] = dict(self.ran[room])
            return st

    def _recent(self, book: dict, room: str, ip: str) -> list[float]:
        """This visitor's entries in `book` from the last ten minutes."""
        now = time.time()
        if len(book) > 5000:   # addresses that stopped trying
            for k in [k for k, v in book.items()
                      if not v or now - v[-1] >= 600]:
                del book[k]
        k = (room, ip)
        book[k] = [t for t in book.get(k, []) if now - t < 600]
        return book[k]

    def _throttle(self, room: str, ip: str) -> None:
        if len(self._recent(self.fails, room, ip)) >= TRIES:
            raise LiveError(429, "too many tries -- wait ten minutes")

    def _failed(self, room: str, ip: str) -> None:
        self.fails.setdefault((room, ip), []).append(time.time())

    def _own(self, room: str, me: str, fp: str) -> str:
        """`me` if it is this sign-in's place in "who is here" (or no
        one's yet), else '' -- for the fields that only label a message
        as someone's (a chat line's, a save's `from`)."""
        held = self.people.get(room, {}).get(me)
        return "" if held and held.get("fp") != fp else me

    def join(self, room: str, body: dict, ip: str) -> dict:
        with self.lock:
            meta = self.room(room)
            iid, inv = self._invite(meta, str(body.get("i", "")))
            mode = inv["mode"]
            if mode == "link":
                return {"token": self.token(room, "guest", iid, meta)}
            self._throttle(room, ip)
            if mode == "passcode":
                if check_secret(str(body.get("passcode", "")),
                                inv.get("pass", "")):
                    return {"token": self.token(room, "guest", iid, meta)}
                self._failed(room, ip)
                raise LiveError(403, "that passcode is not right")
            email = str(body.get("email", "")).strip().lower()
            if not _EMAIL_RE.match(email):
                raise LiveError(400, "that is not an email address")
            # a code sent is not a wrong try: only a wrong code counts
            # against the eight (verify), so a mistyped code and a fresh one
            # asked for do not lock someone out for most of ten minutes.
            # Sends have a limit of their own, so a listed address cannot be
            # flooded.
            sent = self._recent(self.sends, room, ip)
            if len(sent) >= SENDS:
                raise LiveError(429, "too many codes asked for -- wait ten "
                                "minutes")
            sent.append(time.time())
            listed = email in inv.get("emails", [])
            code = f"{secrets.randbelow(10**6):06d}"
            if listed:
                self.codes[(room, iid, email)] = {
                    "h": hash_secret(code),
                    "e": time.time() + CODE_MINUTES * 60, "n": 0}
        # the same answer whether or not the address is listed, so the
        # list cannot be read by trying addresses
        if listed:
            self.mailer(email, code, meta["name"])
        return {"sent": True}

    def verify(self, room: str, body: dict, ip: str) -> dict:
        email = str(body.get("email", "")).strip().lower()
        code = str(body.get("code", "")).strip()
        with self.lock:
            meta = self.room(room)
            iid, inv = self._invite(meta, str(body.get("i", "")))
            self._throttle(room, ip)
            c = self.codes.get((room, iid, email))
            if (c and c["e"] > time.time() and c["n"] < 5
                    and email in inv.get("emails", [])
                    and check_secret(code, c["h"])):
                del self.codes[(room, iid, email)]
                return {"token": self.token(room, "guest:" + email, iid,
                                            meta)}
            if c:
                c["n"] += 1
            self._failed(room, ip)
        raise LiveError(403, "that code is not right, or has run out")

    # ---- the deck -------------------------------------------------------
    def get_deck(self, room: str, tok: str) -> dict:
        with self.lock:
            me = self.who(room, tok)
            meta = self.room(room)
            # a follower gets the follower's copy, and, with sharing paused,
            # the one kept when it was paused
            if me["role"] == "follow":
                if meta.get("paused"):
                    snap = self._paused_copy(room)
                    if snap:
                        # as this link would have had it then
                        look = me["invite"] in _ahead_ids(meta)
                        view = follower_view(
                            snap["main"], _mine(meta, me["fp"]),
                            None if look else snap.get("shown") or {})
                        return {"rev": snap["rev"], "by": "",
                                "name": meta["name"], "paused": True,
                                "deck": json.dumps({"junoview": 1,
                                                    "presentations": [view]})}
                deck = self._follow_text(room, meta, me["fp"],
                                         me["invite"])
                return {"rev": meta["rev"], "by": "", "name": meta["name"],
                        "deck": deck, "paused": bool(meta.get("paused"))}
            deck = self._deck_text(room)
        return {"rev": meta["rev"], "by": meta.get("by", ""),
                "name": meta["name"], "deck": deck}

    # ---- What a follower is sent ----
    def _follow_text(self, room: str, meta: dict, fp: str,
                     iid: str = "") -> str:
        """The presentation as a follower by link `iid` may have it
        (follower_view), as stored text. Under the lock."""
        whole = json.loads(self._deck_text(room))
        return json.dumps({"junoview": 1, "presentations": [
            follower_view(_main_deck(whole), _mine(meta, fp),
                          _shown_for(meta, iid))]})

    # ---- Only what has been shown ----
    def reset_shown(self, room: str, tok: str) -> dict:
        """Start again: the followers hold no slide until the presenter shows
        it again (a lecture given a second time)."""
        with self.lock:
            me = self.who(room, tok)
            meta = self.room(room)
            if not (self._leads(meta, me) or me["role"] == "admin"):
                raise LiveError(403, "only the presenter can do this")
            meta["shown"] = {}
            self.ran.pop(room, None)
            self._save_meta(room, meta)
            rev, ahead = meta["rev"], _ahead_ids(meta)
        self.broadcast(room, "deck", {"rev": rev, "by": "", "from": "",
                                      "again": True}, to="follow",
                       only=lambda q: getattr(q, "inv", "") not in ahead)
        return {"shown": 0}

    def _paused_copy(self, room: str) -> dict | None:
        p = self._path(room, "paused")
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return d if isinstance(d, dict) and isinstance(
            d.get("main"), dict) else None

    def pause(self, room: str, tok: str, body: dict) -> dict:
        """Sharing to the followers on or off. Paused, the followers are sent
        nothing (not where the presenter is, not a change), and a follower
        opening the link gets the copy kept at the moment it was paused;
        their comments wait. Kept on disk, so a server restart never
        unpauses it. Anyone who may lead may pause."""
        on = bool(body.get("paused"))
        with self.lock:
            me = self.who(room, tok)
            meta = self.room(room)
            if not (self._leads(meta, me) or me["role"] == "admin"):
                raise LiveError(403, "only the presenter can pause sharing")
            was = bool(meta.get("paused"))
            if on and not was:
                # the presentation as it is now, and what had been shown,
                # kept here on the server: a follower is sent it as their
                # link has it (get_deck)
                self._path(room, "paused").write_text(json.dumps({
                    "rev": meta["rev"],
                    "main": _main_deck(json.loads(self._deck_text(room))),
                    "shown": meta.get("shown") or {}}), encoding="utf-8")
            if not on:
                self._path(room, "paused").unlink(missing_ok=True)
            meta["paused"] = on
            self._save_meta(room, meta)
            st = dict(self.leads.get(room) or {})
            ran = dict(self.ran.get(room) or {})
            rev = meta["rev"]
        if on != was:
            self.broadcast(room, "pause", {"paused": on})
            if not on:
                # back on: the followers catch up -- the presentation as it
                # is now (a pull), and where the presenter is
                self.broadcast(room, "deck", {"rev": rev, "by": "",
                                              "from": "", "again": True},
                               to="follow")
                if ran:
                    self.broadcast(room, "ran", {"ran": ran}, to="follow")
                if st:
                    self.broadcast(room, "lead", st, to="follow")
        return {"paused": on}

    def put_deck(self, room: str, tok: str, body: dict) -> dict:
        deck = body.get("deck")
        _deck_ok(deck)
        by = str(body.get("name", ""))[:60]
        with self.lock:
            me = self.who(room, tok)
            meta = self.room(room)
            if int(body.get("base", -1)) != meta["rev"]:
                # someone else's save landed first: the client merges and
                # sends again on top of the new one
                raise LiveError(409, str(meta["rev"]))
            # both lean, so a picture named and a picture carried compare as
            # the same picture
            deck = self._lean(room, str(deck),
                              write=me["role"] in WRITERS)
            old = _main_deck(json.loads(self._deck_text(room)))
            new = _main_deck(json.loads(deck))
            rev = self._commit(room, me, meta, old, new, by, deck)
            frm = self._own(room, str(body.get("me", ""))[:40], me["fp"])
            paused = bool(meta.get("paused"))
        self.broadcast(room, "deck", {"rev": rev, "by": by, "from": frm},
                       to="others")
        # a follower pulls the follower's copy (never by name)
        if not paused:
            self.broadcast(room, "deck", {"rev": rev, "by": "", "from": frm},
                           to="follow")
        return {"rev": rev}

    def patch_deck(self, room: str, tok: str, body: dict) -> dict:
        """A save as changes (apply_ops), with no version to match: changes
        to different things land in the order they come. The changes as
        applied go out with the version they made."""
        ops = body.get("ops")
        if not isinstance(ops, list) or len(ops) > MAX_OPS:
            raise LiveError(400, "send a list of changes")
        by = str(body.get("name", ""))[:60]
        seq = body.get("seq")
        with self.lock:
            me = self.who(room, tok)
            meta = self.room(room)
            adds = me["role"] in WRITERS
            # a picture sent inside a change, as an older editor would, is
            # kept like one sent whole
            ops = json.loads(self._lean(room, json.dumps(ops), write=adds))
            if not adds:
                # the figures, clips and name are carried, not changed,
                # by these links (_commit keeps the old ones): such a
                # change is not applied, so it is not sent on either
                ops = [op for op in ops if isinstance(op, dict)
                       and op.get("o") != "E"
                       and not (op.get("o") == "d"
                                and op.get("f") in CARRIED)]
            whole = json.loads(self._deck_text(room))
            old = _main_deck(whole)
            new, applied = apply_ops(old, ops)
            if not applied:
                return {"rev": meta["rev"], "ops": [], "seq": seq}
            rev = self._commit(room, me, meta, old, new, by)
            frm = self._own(room, str(body.get("me", ""))[:40], me["fp"])
            paused = bool(meta.get("paused"))
            ahead = _ahead_ids(meta)
            shown = _shown_for(meta, "")
        self.broadcast(room, "deck", {"rev": rev, "by": by, "from": frm,
                                      "ops": applied, "seq": seq},
                       to="others")
        # the followers' version of the same changes: none of the notes, of
        # a hidden slide or of anyone else's comments; a change to which
        # slides there are is a pull of the follower's copy. Paused, nothing:
        # they catch up when sharing is back on. A follow link that may not
        # look ahead gets none of a slide not shown yet, or of an object
        # whose click has not come.
        if not paused:
            for look, lim in ((True, None), (False, shown)):
                self._follow_say(room, rev, frm, follower_ops(
                    applied, new, lim),
                    lambda q, look=look: (getattr(q, "inv", "") in ahead)
                    == look)
        return {"rev": rev, "ops": applied, "seq": seq}

    def _follow_say(self, room: str, rev: int, frm: str,
                    theirs: list | None, which) -> None:
        """One version's changes to the followers `which(stream)` says:
        none of anyone's comments but to their writer; None, a pull."""
        ev: dict = {"rev": rev, "by": "", "from": frm}
        if theirs is not None:
            ev["ops"] = [op for op in theirs if op.get("o") != "C"]
        self.broadcast(room, "deck", ev, to="follow",
                       only=lambda q: which(q) and (
                           getattr(q, "me", "") != frm or not frm))
        if frm:
            if theirs is not None:
                ev = dict(ev, ops=theirs)   # their own comments too
            self.broadcast(room, "deck", ev, to="follow",
                           only=lambda q: which(q)
                           and getattr(q, "me", "") == frm)

    def _commit(self, room: str, me: dict, meta: dict, old: dict,
                new: dict, by: str, deck: str | None = None) -> int:
        """Check `new` against this link's level, keep it, log it, and
        return the new version. This is the one way a save lands, whole (PUT)
        or as changes (PATCH). `deck` is the text to store when it was sent
        whole; else the one presentation is stored. Under the lock."""
        # who added each comment (by sign-in), so a comment-only or
        # words-only link may take back its own comments and no one else's
        authors = meta.get("cmts")
        authors = authors if isinstance(authors, dict) else {}
        mine = frozenset(k for k, v in authors.items() if v == me["fp"])
        # what this link may change is checked here, against the deck it
        # would replace; the editor only stops honest hands
        why = refused(old, new, me["role"], me["anim"], mine,
                      me.get("talk", True))
        if not why and me["role"] == "follow" and meta.get("paused"):
            why = "the presenter has paused sharing"
        if why:
            raise LiveError(403, why)
        if me["role"] in ("follow", "comment", "text"):
            # the figures, the clips and the name are carried rather than
            # checked (each browser's cached snapshots differ), so these links
            # could otherwise replace them. They are kept as they were,
            # whatever was sent.
            new = dict(new)
            for k in CARRIED:
                if k in old:
                    new[k] = old[k]
                else:
                    new.pop(k, None)
            deck = None
        if deck is None:
            deck = json.dumps({"junoview": 1, "presentations": [new]})
        # every picture it names is here (the editor sends the missing ones,
        # then the save again)
        missing = self._missing(room, deck)
        if missing:
            raise LiveError(428, "send these pictures first",
                            {"missing": missing[:500]})
        what = changes(old, new)
        was, now = _comment_keys(old), _comment_keys(new)
        for k in now - was:
            authors[k] = me["fp"]
        meta["cmts"] = {k: v for k, v in authors.items() if k in now}
        self._path(room, "deck").write_text(deck, encoding="utf-8")
        meta["rev"] += 1
        meta["by"] = by
        if what:
            log = meta.setdefault("log", [])
            t = int(time.time())
            last = log[-1] if log else None
            # typing sends a change every fraction of a second; one person's
            # run of the same kind of change is one line of the log, not
            # hundreds
            if (last and last.get("by") == (by or "Someone")
                    and last.get("what") == what and t - last["t"] < 60):
                last["rev"], last["t"] = meta["rev"], t
            else:
                log.append({"rev": meta["rev"], "by": by or "Someone",
                            "t": t, "what": what})
            del log[:-LOG_KEEP]
        self._save_meta(room, meta)
        return int(meta["rev"])

    def log(self, room: str, tok: str) -> list:
        with self.lock:
            me = self.who(room, tok)
            # who changed what names slides a follower is never sent (hidden
            # ones among them): not a follower's to read
            if me["role"] == "follow":
                return []
            return list(self.room(room).get("log", []))

    # ---- Chat ----
    def chat(self, room: str, tok: str, body: dict | None = None) -> list:
        """The room's chat: the last CHAT_KEEP lines, or one more said.

        A line said `to: "host"` is a private question: only the admins (the
        owner among them) and its writer's own sign-in ever see it, in the
        list and on the stream. Who wrote a line is kept with it (`fp`) for
        that, and never sent."""
        with self.lock:
            me = self.who(room, tok)
            p = self._path(room, "chat")
            lines = json.loads(p.read_text(encoding="utf-8")) \
                if p.exists() else []
            if body is None:
                return [_chat_out(x) for x in lines
                        if _chat_sees(x, me["role"], me["fp"])]
            # a follow link whose presenter turned comments off
            if me["role"] == "follow" and not me["talk"]:
                raise LiveError(403, "comments and chat are turned off "
                                "here")
            text = str(body.get("text", "")).strip()[:1000]
            if not text:
                raise LiveError(400, "say something")
            line = {"by": str(body.get("name", ""))[:60] or "Someone",
                    "me": self._own(room, str(body.get("me", ""))[:40],
                                    me["fp"]),
                    "role": me["role"], "t": int(time.time() * 1000),
                    "text": text, "fp": me["fp"]}
            if body.get("to") == "host":
                line["to"] = "host"
            lines.append(line)
            del lines[:-CHAT_KEEP]
            p.write_text(json.dumps(lines), encoding="utf-8")
        out = _chat_out(line)
        if line.get("to") == "host":
            fp = me["fp"]
            self.broadcast(room, "chat", out, only=lambda q: getattr(
                q, "role", "") in ("admin", "present")
                or getattr(q, "fp", "") == fp)
        else:
            self.broadcast(room, "chat", out)
        return [out]

    # ---- who is here ----------------------------------------------------
    def here(self, room: str, tok: str, body: dict) -> dict:
        me = str(body.get("me", ""))[:40]
        if not me:
            raise LiveError(400, "who are you?")
        with self.lock:
            got = self.who(room, tok)
            if got["role"] == "follow":   # never on the list
                return {"people": []}
            fp = got["fp"]
            ppl = self.people.setdefault(room, {})
            # a place in the list belongs to the sign-in that took it. Every
            # `me` goes out to everyone in "people", and without this check
            # any link could take anyone off the list (leaving) or move them.
            if me in ppl and ppl[me].get("fp") != fp:
                raise LiveError(403, "that is someone else")
            if body.get("leaving"):
                ppl.pop(me, None)
            elif me not in ppl and len(ppl) >= MAX_PEOPLE:
                raise LiveError(429, "too many people have this open")
            else:
                ppl[me] = {"name": str(body.get("name", ""))[:60]
                           or "Someone",
                           "slide": int(body.get("slide", 0) or 0),
                           "t": time.time(), "fp": fp}
            now = time.time()
            for k in [k for k, v in ppl.items() if now - v["t"] > 70]:
                del ppl[k]
            people = [{"me": k, "name": v["name"], "slide": v["slide"]}
                      for k, v in ppl.items()]
            n = self._following(room)
        self.broadcast(room, "people", {"people": people, "followers": n},
                       to="others")
        return {"people": people, "followers": n}

    def listen(self, room: str, tok: str, me: str = "") -> queue.Queue:
        with self.lock:
            got = self.who(room, tok)
            me = me[:40]
            # ...and a stream opened as someone else would take them off
            # the list when it closed (unlisten)
            if self._own(room, me, got["fp"]) != me:
                raise LiveError(403, "that is someone else")
            ls = self.listeners.setdefault(room, [])
            # each stream holds a thread: one link must not take them all.
            # Followers have their own, larger allowance
            follow = got["role"] == "follow"
            same = sum(1 for x in ls
                       if (getattr(x, "role", "") == "follow") == follow)
            if same >= (MAX_FOLLOWERS if follow else MAX_PEOPLE):
                raise LiveError(429, "too many people have this open")
            q: queue.Queue = queue.Queue(maxsize=200)
            q.me = me  # type: ignore[attr-defined]
            q.fp = got["fp"]  # type: ignore[attr-defined]
            q.inv = got["invite"]  # type: ignore[attr-defined]
            q.role = got["role"]  # type: ignore[attr-defined]
            # the presenter's page is back (a reload, a blip): announced
            c = self.control.get(room)
            back = bool(c and c["fp"] == got["fp"]
                        and not self._open(room, got["fp"]))
            ls.append(q)
        if back:
            self._control_say(room)
        return q

    def unlisten(self, room: str, q: queue.Queue) -> None:
        """A stream closed. Whoever it was, unless another of their streams
        is still open, is no longer here: a page that closed without saying so
        (a reload, a crash, a laptop shut) would otherwise stay in "Live · N
        here" until the 70 s ran out."""
        me, fp = getattr(q, "me", ""), getattr(q, "fp", "")
        with self.lock:
            ls = self.listeners.get(room, [])
            was = q in ls
            if was:
                ls.remove(q)
            # the presenter's last page closed: announced, and their hold on
            # the followers lapses a minute after (lead)
            c = self.control.get(room)
            gone = bool(was and c and c["fp"] == fp
                        and not self._open(room, fp))
            if gone and c:
                c["t"] = time.time()
        if gone:
            self._control_say(room)
        with self.lock:
            ls = self.listeners.get(room, [])
            still = any(getattr(x, "me", "") == me
                        and getattr(x, "fp", "") == fp for x in ls)
            ppl = self.people.get(room, {})
            if (not me or still or me not in ppl
                    or ppl[me].get("fp") != fp):
                return
            del ppl[me]
            people = [{"me": k, "name": v["name"], "slide": v["slide"]}
                      for k, v in ppl.items()]
            n = self._following(room)
        self.broadcast(room, "people", {"people": people, "followers": n},
                       to="others")

    def _following(self, room: str) -> int:
        """How many follow along now: their open streams."""
        return sum(1 for q in self.listeners.get(room, [])
                   if getattr(q, "role", "") == "follow")

    def broadcast(self, room: str, kind: str, data: dict,
                  to: str = "", only=None) -> None:
        """An event to a room's open streams: every one, or only the
        followers' (`to="follow"`) or everyone else's (`"others"`), or those
        `only(stream)` says."""
        msg = f"event: {kind}\ndata: {json.dumps(data)}\n\n"
        with self.lock:
            for q in list(self.listeners.get(room, [])):
                if to and (getattr(q, "role", "") == "follow") != \
                        (to == "follow"):
                    continue
                if only is not None and not only(q):
                    continue
                try:
                    q.put_nowait(msg)
                except queue.Full:   # a listener that stopped reading
                    self.listeners[room].remove(q)

    def end_streams(self, room: str, invite: str | None = None) -> None:
        """Close a room's open streams (None is the stream's end): every one,
        or only those opened by one link."""
        with self.lock:
            ls = self.listeners.get(room, [])
            going = [q for q in ls if invite is None
                     or getattr(q, "inv", "") == invite]
            self.listeners[room] = [q for q in ls if q not in going]
            for q in going:
                try:
                    q.put_nowait(None)
                except queue.Full:
                    pass


def _knob_values(v: Any) -> dict[str, dict]:
    """The values of the sliders that were moved on a slide, {object: {name:
    value}}: numbers, yes or no, and words to pick from, no more and no longer
    than a slide has."""
    out: dict[str, dict] = {}
    for oid, vals in list(v.items())[:60] if isinstance(v, dict) else []:
        if isinstance(vals, dict):
            out[str(oid)[:80]] = {
                str(n)[:80]: x if isinstance(x, (bool, int, float))
                else str(x)[:300] for n, x in list(vals.items())[:60]}
    return out


def _chat_sees(line: dict, role: str, fp: str) -> bool:
    """Whether a sign-in sees a chat line: every public one; a private
    question only as an admin, as its writer, or as whoever presents by a
    Present link (the host at the lectern)."""
    return line.get("to") != "host" or role in ("admin", "present") or \
        line.get("fp") == fp


def _chat_out(line: dict) -> dict:
    """A chat line as it is sent: never its writer's sign-in."""
    return {k: v for k, v in line.items() if k != "fp"}


def _deck_ok(deck: Any) -> None:
    """The presentation's text, checked. A live presentation is sent with
    every string where it is used, and every reader below (the merge, the
    changes log, a follower's copy) reads slides. A saved file's own text,
    where each long string is written once (deck_pack), is refused here, not
    unpacked: the editor never sends one, and what such a text unpacks to is
    its entries times their names, which the cap on a request's size does not
    bound."""
    if not isinstance(deck, str) or not deck.strip():
        raise LiveError(400, "no presentation sent")
    try:
        obj = json.loads(deck)
    except ValueError:
        raise LiveError(400, "that is not a presentation") from None
    if not isinstance(obj, (dict, list)):
        raise LiveError(400, "that is not a presentation")
    if deck_pack.is_packed(obj):
        raise LiveError(400, "that is a saved file's text, where each "
                        "picture is written once; a live presentation is "
                        "sent with every picture in its place")
    # one presentation only. The check below reads the last of a file's list
    # and the editor reads the first, so a comment-only link could send
    # [anything, the original]: checked against the original it would pass and
    # log nothing, while every editor took the other.
    n = len(_decks_in(obj))
    if n > 1:
        raise LiveError(400, "a live presentation is one presentation, "
                        f"and this file holds {n}")


# ---- The follower's copy ----
# A follower's browser holds what it is sent, and anything it holds can be
# read (its developer tools show it all), so what a follower must not see is
# never sent: the speaker notes (the presentation's and each slide's), the
# slides the show never plays (hidden, and the other versions of a slide),
# the ink kept of the presenter's lectures with the slides it was drawn on,
# and every comment but their own.
FOLLOW_PRIVATE_SLIDE = ("notes",)
FOLLOW_PRIVATE_DECK = ("notes", "lecs")


def _private_sids(d: dict) -> set[str]:
    """The slides the show never plays: hidden (`hide`), and the members
    of a run of versions (`alt`) after its first (55-sections-and-strip.js
    slideIsAlt)."""
    out: set[str] = set()
    sl = _slides(d)
    for i, s in enumerate(sl):
        alt = s.get("alt")
        if s.get("hide") or (isinstance(alt, str) and alt and i > 0
                             and sl[i - 1].get("alt") == alt):
            out.add(_key(s, i, "sid"))
    return out


def _mine(meta: dict, fp: str) -> frozenset:
    """The comments sign-in `fp` wrote, as `<slide>|<comment>` keys."""
    authors = meta.get("cmts")
    if not fp or not isinstance(authors, dict):
        return frozenset()
    return frozenset(k for k, v in authors.items() if v == fp)


def follower_view(deck: dict, mine: frozenset = frozenset(),
                  shown: dict | None = None) -> dict:
    """`deck` as a follower may have it. The input is never changed. With
    `shown` (sid -> the oids still held back), only the slides shown so far,
    and on each none of what is still held back."""
    d = json.loads(json.dumps(deck))
    for k in FOLLOW_PRIVATE_DECK:
        d.pop(k, None)
    hide = _private_sids(d)
    out = []
    for i, s in enumerate(_slides(d)):
        sid = _key(s, i, "sid")
        if sid in hide:
            continue
        if shown is not None:
            if sid not in shown:
                continue
            held = set(shown[sid] or [])
            if held and isinstance(s.get("annots"), list):
                s["annots"] = [a for a in s["annots"] if not (
                    isinstance(a, dict) and a.get("oid") in held)]
        for k in FOLLOW_PRIVATE_SLIDE:
            s.pop(k, None)
        cs = [c for j, c in enumerate(_cmts(s))
              if f"{sid}|{_key(c, j, 'id')}" in mine]
        if cs:
            s["comments"] = cs
        else:
            s.pop("comments", None)
        out.append(s)
    d["slides"] = out
    return d


def follower_ops(ops: list, new: dict,
                 shown: dict | None = None) -> list | None:
    """The changes `ops` (made `new`) as a follower is sent them, or None
    when they change which slides there are (added, removed, reordered,
    hidden, made a version), in which case the follower pulls the follower's
    copy instead. Comments ("C") stay in; the caller keeps them for their
    writer alone. With `shown`, none on a slide not shown yet or on an object
    still held back."""
    hide = _private_sids(new)
    out = []
    for op in ops:
        o, f, sid = op.get("o"), op.get("f"), op.get("s")
        if o in ("S+", "S-", "S=") or (o == "s" and f in ("hide", "alt")):
            return None
        if o == "d" and f in FOLLOW_PRIVATE_DECK:
            continue
        if o == "s" and f in FOLLOW_PRIVATE_SLIDE:
            continue
        if isinstance(sid, str) and sid in hide:
            continue
        if shown is not None and isinstance(sid, str):
            if sid not in shown:
                continue
            held = set(shown[sid] or [])
            if o in ("a", "A-") and op.get("i") in held:
                continue
            if o == "A=" and held and isinstance(op.get("l"), list):
                op = dict(op, l=[x for x in op["l"] if x not in held])
        out.append(op)
    return out


def _ahead_ids(meta: dict) -> frozenset:
    """The follow links whose followers may look ahead."""
    inv = meta.get("invites")
    return frozenset(k for k, v in (inv if isinstance(inv, dict)
                                    else {}).items()
                     if isinstance(v, dict) and v.get("ahead"))


def _shown_for(meta: dict, iid: str) -> dict | None:
    """What a follower by link `iid` may hold: the slides shown so far (sid
    -> the oids still held back), or None for everything, for a link that
    may look ahead."""
    if iid and iid in _ahead_ids(meta):
        return None
    shown = meta.get("shown")
    return shown if isinstance(shown, dict) else {}


def _new_invite(a: Any, lead: str = "owner") -> dict:
    """One link's settings from what was asked: its role, its way in,
    whether animations are its to change, whether its followers may comment
    and chat, and whom they follow (`lead`: "owner", or the sign-in that made
    it)."""
    a = a if isinstance(a, dict) else {}
    role = a.get("role", "edit")
    if role not in ROLES:
        raise LiveError(400, "no such role")
    out = _access(a)
    out.update({"role": role, "gen": 1, "anim": bool(a.get("anim", True)),
                "talk": a.get("talk", True) is not False, "lead": lead,
                # followers may look at slides not shown yet
                "ahead": bool(a.get("ahead", False))})
    return out


# ---- What each role may change, checked on every save ----
# The fields a word edit touches; the fields an animation lives in; the
# deck-level fields that are carried assets, not anyone's edit (embedded
# figure snapshots differ with what each browser had cached), so they are
# not checked, and a comment-only or words-only save keeps the old ones
# instead (put_deck).
WORD_FIELDS = frozenset({"text", "html"})
# animation fields: a movement's numbers, a build going away again and how, a
# focus, what an arrival is tied to and the time before it, what a chart turns into
# and the code that says so
ANIM_OBJECT = frozenset({"anim", "motion", "mo", "paths", "out", "outfx",
                         "focus", "tie", "after", "states", "gen"})
ANIM_SLIDE = frozenset({"animRule", "trans", "adv", "advb", "advc"})
ANIM_DECK = frozenset({"animRule"})
CARRIED = frozenset({"emb", "media", "name"})


def _decks_in(obj: Any) -> list[dict]:
    """The presentations in a saved deck's JSON: a file holds a list, or
    {presentations: [...]}, or is one presentation itself."""
    if isinstance(obj, dict) and isinstance(obj.get("presentations"), list):
        obj = obj["presentations"]
    if isinstance(obj, list):
        return [d for d in obj if isinstance(d, dict)]
    return [obj] if isinstance(obj, dict) else []


def _main_deck(obj: Any) -> dict:
    """The presentation in a saved deck's JSON. A save holds one
    (_deck_ok); a room stored before that rule may hold more, and then it is
    the last, as in a downloaded file where the last is the current one. It
    is also the one the editor reads (66-live.js liveOneOf)."""
    decks = _decks_in(obj)
    return decks[-1] if decks else {}


def _slides(d: dict) -> list:
    s = d.get("slides")
    return [x for x in s if isinstance(x, dict)] if isinstance(s, list) \
        else []


def _key(x: dict, i: int, name: str) -> str:
    return str(x.get(name) or f"#{i}")


def _empty(v: Any) -> Any:
    """A missing field and an empty one are the same field: the editor's
    normaliser fills in `styles: {}` where a saved copy had none, and that
    is nobody's edit (driven: a comment-only guest's comment was refused
    for it)."""
    return None if v in (None, "", [], {}) else v


def _word_fields(a: dict) -> frozenset:
    """The fields of object `a` a words-only link may change. An HTML box's
    `html` is not words but what the box draws and, with its scripts on,
    runs, so it is not a words link's to rewrite."""
    return frozenset() if a.get("k") == "html" else WORD_FIELDS


# what a refusal calls an HTML box's fields: the reader knows the box's tab,
# not the deck file's field names
HTML_FIELD_WORDS = {"html": "HTML", "js": "Run scripts setting",
                    "net": "Load from the internet setting"}


def _object_field(a: dict, k: str) -> str:
    """The changed field `k` of object `a`, as a refusal names it."""
    if a.get("k") == "html":
        return f"an HTML box's {HTML_FIELD_WORDS.get(k, k)}"
    return f"an object's {k}"


# A mark on words (`mk`) is moved, and drawn again, by typing before them, and
# a focus on words is told which characters they are now: 48q-marks.js, mkTake,
# and 48r-focus.js, focusKeep
MARK_DRAWN = frozenset({"x", "y", "w", "h", "rot", "pts", "pw", "more", "sw",
                        "brush"})
MARK_WORDS = frozenset({"t", "w", "k", "b", "q", "s"})
FOCUS_WORDS = frozenset({"t", "w", "k"})


def _less(x: dict, keys: frozenset) -> dict:
    return {k: v for k, v in x.items() if k not in keys}


def _settled(a: dict) -> dict:
    """Object `a` without what follows the words it points at by itself.
    Typing changes that too, in the same save, and is only typing."""
    mk = a.get("mk")
    if a.get("k") == "draw" and isinstance(mk, dict):
        a = {**_less(a, MARK_DRAWN), "mk": _less(mk, MARK_WORDS)}
    f = a.get("focus")
    at = f if isinstance(f, list) else [f]
    if any(isinstance(x, dict) and x.get("t") for x in at):
        a = {**a, "focus": [
            {**_less(x, FOCUS_WORDS), "t": 1}
            if isinstance(x, dict) and x.get("t") else x for x in at]}
    return a


def _differs(a: dict, b: dict, free: frozenset) -> str:
    """The first field (other than `free`) a and b disagree on, or ''."""
    for k in sorted((set(a) | set(b)) - free):
        if _empty(a.get(k)) != _empty(b.get(k)):
            return k
    return ""


def _same_except(a: dict, b: dict, free: frozenset) -> bool:
    return not _differs(a, b, free)


def _cmts(s: dict) -> list:
    c = s.get("comments")
    return [x for x in c if isinstance(x, dict)] if isinstance(c, list) \
        else []


def _comment_keys(d: dict) -> set[str]:
    """Every comment in a deck, as `<slide>|<comment>` (sid and id)."""
    return {f"{_key(s, i, 'sid')}|{_key(c, j, 'id')}"
            for i, s in enumerate(_slides(d))
            for j, c in enumerate(_cmts(s))}


def _comments_refused(old: dict, new: dict, slide: str,
                      mine: frozenset) -> str:
    """What a comment-only or words-only save did to one slide's comments
    that was not its to do, or ''. Adding a comment, adding a reply, and
    resolving or reopening are anyone's; changing a comment, taking a reply
    away or removing a comment are only its writer's: `mine`, the
    `<slide>|<comment>` keys this sign-in added."""
    now = {_key(c, j, "id"): c for j, c in enumerate(_cmts(new))}
    for j, c in enumerate(_cmts(old)):
        k = _key(c, j, "id")
        if f"{slide}|{k}" in mine:
            continue
        n = now.get(k)
        if n is None:
            return "someone else's comment removed"
        f = _differs(c, n, frozenset({"done", "re"}))
        if f:
            return f"a comment's {f}"
        left = [json.dumps(r, sort_keys=True) for r in n.get("re") or []
                if isinstance(r, dict)]
        for r in c.get("re") or []:
            if not isinstance(r, dict):
                continue
            r = json.dumps(r, sort_keys=True)
            if r not in left:
                return "a reply changed or removed"
            left.remove(r)
    return ""


def refused(old: dict, new: dict, role: str, anim: bool,
            mine: frozenset = frozenset(), talk: bool = True) -> str:
    """Why this save is not this role's to make, or '' when it is. The
    reason names where, so the person (and whoever reads a report) can see
    what the save touched.

    follow   as comment, or nothing at all when the person they follow
             turned comments off (`talk`)
    comment  only a slide's comments may change: added, answered,
             resolved; changed or removed only by whoever wrote them
             (`mine`, see _comments_refused)
    text     also the words in existing boxes and the speaker notes;
             nothing added, removed, moved, restyled or reordered, but
             what points at words goes where they go (_settled)
    edit     anything, but with `anim` off not an animation
    present  anything, as edit
    admin    anything
    """
    if role in ("admin", "present") or (role == "edit" and anim):
        return ""
    if role == "follow":
        if not talk:
            return "comments are turned off here"
        role = "comment"
    so, sn = _slides(old), _slides(new)
    if role == "edit":   # animations locked
        locked = "animations are locked for you here"
        if any(_empty(old.get(k)) != _empty(new.get(k)) for k in ANIM_DECK):
            return f"{locked} (the presentation's animation rule)"
        was = {_key(s, i, "sid"): s for i, s in enumerate(so)}
        for i, s in enumerate(sn):
            t = was.get(_key(s, i, "sid"), {})
            if any(_empty(s.get(k)) != _empty(t.get(k)) for k in ANIM_SLIDE):
                return f"{locked} (slide {i + 1})"
            objs = {_key(a, j, "oid"): a for j, a in
                    enumerate(_slides({"slides": t.get("annots")}))}
            for j, a in enumerate(_slides({"slides": s.get("annots")})):
                b = _settled(objs.get(_key(a, j, "oid"), {}))
                a = _settled(a)
                if any(_empty(a.get(k)) != _empty(b.get(k))
                       for k in ANIM_OBJECT):
                    return f"{locked} (slide {i + 1})"
        return ""
    words_ok = role == "text"
    if role not in ("text", "comment"):
        return "this link cannot change the presentation"
    nope = ("you can only comment here" if role == "comment"
            else "you can only change the words here")
    k = _differs(old, new, CARRIED | {"slides"})
    if k:
        return f"{nope} (the presentation's {k})"
    if [_key(s, i, "sid") for i, s in enumerate(so)] != \
            [_key(s, i, "sid") for i, s in enumerate(sn)]:
        return f"{nope} (slides added, removed or moved)"
    slide_free = frozenset({"comments", "annots"}
                           | ({"notes"} if words_ok else set()))
    for i, (s, t) in enumerate(zip(so, sn, strict=True)):
        k = _differs(s, t, slide_free)
        if k:
            return f"{nope} (slide {i + 1}: {k})"
        k = _comments_refused(s, t, _key(s, i, "sid"), mine)
        if k:
            return f"{nope} (slide {i + 1}: {k})"
        ao = _slides({"slides": s.get("annots")})
        an = _slides({"slides": t.get("annots")})
        if [_key(a, j, "oid") for j, a in enumerate(ao)] != \
                [_key(a, j, "oid") for j, a in enumerate(an)]:
            return f"{nope} (slide {i + 1}: objects added or removed)"
        for a, b in zip(ao, an, strict=True):
            if words_ok:
                a, b = _settled(a), _settled(b)
            k = _differs(a, b, _word_fields(a) if words_ok else frozenset())
            if k:
                return f"{nope} (slide {i + 1}: {_object_field(a, k)})"
    return ""


def changes(old: dict, new: dict) -> list[str]:
    """What a save changed, in words a person reads: which slides, and
    whether their words, their layout, their animations or their comments.
    The log the live panel lists."""
    so, sn = _slides(old), _slides(new)
    was = {_key(s, i, "sid"): (i, s) for i, s in enumerate(so)}
    now = {_key(s, i, "sid") for i, s in enumerate(sn)}
    out: list[str] = []
    for i, s in enumerate(sn):
        k = _key(s, i, "sid")
        if k not in was:
            out.append(f"added slide {i + 1}")
            continue
        t = was[k][1]
        if s == t:
            continue
        kinds = []
        objs = {_key(a, j, "oid"): a for j, a in
                enumerate(_slides({"slides": t.get("annots")}))}
        an = _slides({"slides": s.get("annots")})
        if {_key(a, j, "oid") for j, a in enumerate(an)} != set(objs):
            kinds.append("added or removed objects")
        words = layout = anim = False
        for j, a in enumerate(an):
            b = objs.get(_key(a, j, "oid"))
            if b is None or a == b:
                continue
            if any(a.get(f) != b.get(f) for f in WORD_FIELDS):
                words = True
            a, b = _settled(a), _settled(b)
            if any(a.get(f) != b.get(f) for f in ANIM_OBJECT):
                anim = True
            if not _same_except(a, b, WORD_FIELDS | ANIM_OBJECT):
                layout = True
        if s.get("notes") != t.get("notes"):
            kinds.append("speaker notes")
        if words:
            kinds.append("words")
        if layout:
            kinds.append("layout or style")
        if anim or any(s.get(f) != t.get(f) for f in ANIM_SLIDE):
            kinds.append("animations")
        if s.get("comments") != t.get("comments"):
            kinds.append("comments")
        if not kinds:
            kinds.append("its settings")
        out.append(f"slide {i + 1}: " + ", ".join(kinds))
    for k, (i, _s) in was.items():
        if k not in now:
            out.append(f"deleted slide {i + 1}")
    order_old = [k for k in (_key(s, i, "sid") for i, s in enumerate(so))
                 if k in now]
    order_new = [k for k in (_key(s, i, "sid") for i, s in enumerate(sn))
                 if k in was]
    if order_old != order_new:
        out.append("reordered slides")
    if not _same_except(old, new, CARRIED | {"slides"}):
        out.append("the presentation's design")
    return out[:12]


# ---- A save is a few small changes ----
# What the editor sends (66-live.js liveOps) is a list of changes to the one
# presentation, each naming where by ids that never change: a slide's sid, an
# object's oid, a comment's id. They are applied here in order to the copy
# the server holds, so two people's changes to different things both land
# without either sending again, and the result is checked and logged exactly
# as a whole save is (_commit). What is applied goes out to everyone as it
# was applied, which is what each browser applies.
#
#   {"o": "d", "f": F, "v": V}            the presentation's field F
#   {"o": "s", "s": SID, "f": F, "v": V}  a slide's field
#   {"o": "a", "s": SID, "i": OID, "f": F, "v": V}   an object's field
#        ("x": 1 in place of "v" removes the field; "w": the text the
#        sender changed it from, on a field that holds text, so two
#        edits in one box's text both stay -- _splice)
#   {"o": "S+", "s": SID, "at": N, "v": SLIDE}     {"o": "S-", "s": SID}
#   {"o": "S=", "l": [SID, ...]}          the slides' order
#   {"o": "A+", "s": SID, "at": N, "v": OBJ}       {"o": "A-", ...}
#   {"o": "A=", "s": SID, "l": [OID, ...]}         one slide's objects' order
#   {"o": "C", "s": SID, "c": ID, "v": COMMENT | "x": 1}   a comment
#   {"o": "E", "k": "emb" | "media", "r": KEY, "v": entry}  a figure's
#        snapshot or a clip the presentation now places
# A change to something no longer there (a slide someone deleted) is
# dropped, as the whole-deck merge drops it.
MAX_OPS = 5000
OPS_WORDS = frozenset({"text", "html", "notes"})
_NOT_A_FIELD = {"d": frozenset({"slides"}),
                "s": frozenset({"sid", "annots", "comments"}),
                "a": frozenset({"oid"})}


def _splice(b: str, m: str, t: str) -> str:
    """Two edits to one box's words, from the same words `b`: `m` (this
    change) and `t` (what the server holds now). Each edit is the span
    between what it kept of the start and of the end; spans that do not
    touch both go in. Overlapping ones are the same edit twice: `m`.
    66-live.js liveSplice is the same function."""
    if m == b:
        return t
    if t in (b, m):
        return m

    def span(x: str) -> tuple[int, int, str]:
        p, n = 0, min(len(b), len(x))
        while p < n and b[p] == x[p]:
            p += 1
        s = 0
        while s < n - p and b[len(b) - 1 - s] == x[len(x) - 1 - s]:
            s += 1
        return p, len(b) - s, x[p:len(x) - s]
    a1, z1, mid1 = span(m)
    a2, z2, mid2 = span(t)
    if not (z1 < a2 or z2 < a1):
        return m
    lo, hi = ((a1, z1, mid1), (a2, z2, mid2)) if a1 < a2 \
        else ((a2, z2, mid2), (a1, z1, mid1))
    return b[:lo[0]] + lo[2] + b[lo[1]:hi[0]] + hi[2] + b[hi[1]:]


def _by(items: list, key: str, k: Any) -> int:
    for j, x in enumerate(items):
        if isinstance(x, dict) and x.get(key) == k:
            return j
    return -1


def _reorder(items: list, key: str, order: list) -> list:
    """`items` with the ones `order` names in its order, in the places
    those ones held -- anything it does not name (added meanwhile by
    someone else) stays where it is."""
    want = [k for k in order if isinstance(k, str)]
    rank = {k: n for n, k in enumerate(want)}
    named = sorted((x for x in items
                    if isinstance(x, dict) and x.get(key) in rank),
                   key=lambda x: rank[x[key]])
    it = iter(named)
    return [next(it) if isinstance(x, dict) and x.get(key) in rank else x
            for x in items]


def _set_field(obj: dict, op: dict, words: bool) -> dict | None:
    """Set (or remove) op's field on `obj`; the change as applied."""
    f = op.get("f")
    if not isinstance(f, str) or not f:
        return None
    out = {k: v for k, v in op.items() if k != "w"}
    if op.get("x"):
        obj.pop(f, None)
        return out
    if "v" not in op:
        return None
    v = op["v"]
    w, now = op.get("w"), obj.get(f)
    if (words and f in OPS_WORDS and isinstance(v, str)
            and isinstance(w, str) and isinstance(now, str) and now != w):
        merged = _splice(w, v, now)
        if merged != v:
            out["v"], out["m"] = merged, 1
        v = merged
    obj[f] = v
    return out


def apply_ops(deck: dict, ops: Any) -> tuple[dict, list[dict]]:
    """`deck` with `ops` applied, and the changes as they were applied.
    The input is never changed."""
    d = json.loads(json.dumps(deck))
    if not isinstance(d.get("slides"), list):
        d["slides"] = []
    slides: list = d["slides"]
    done: list[dict] = []
    for op in (ops if isinstance(ops, list) else [])[:MAX_OPS]:
        if not isinstance(op, dict):
            continue
        o, sid = op.get("o"), op.get("s")
        got: dict | None = None
        if o == "d":
            if op.get("f") not in _NOT_A_FIELD["d"]:
                got = _set_field(d, op, False)
        elif o == "S=":
            if isinstance(op.get("l"), list):
                d["slides"] = slides = _reorder(slides, "sid", op["l"])
                got = op
        elif o == "E":
            k, r = op.get("k"), op.get("r")
            if k in ("emb", "media") and isinstance(r, str) and r \
                    and isinstance(op.get("v"), dict):
                if not isinstance(d.get(k), dict):
                    d[k] = {}
                d[k][r] = op["v"]
                got = op
        elif isinstance(sid, str) and sid:
            j = _by(slides, "sid", sid)
            s = slides[j] if j >= 0 else None
            if o == "S+":
                v = op.get("v")
                if s is None and isinstance(v, dict) and v.get("sid") == sid:
                    at = op.get("at")
                    at = at if isinstance(at, int) and at >= 0 \
                        else len(slides)
                    slides.insert(min(at, len(slides)), v)
                    got = op
            elif s is None:
                pass   # the slide is gone: so is this change
            elif o == "S-":
                del slides[j]
                got = op
            elif o == "s":
                if op.get("f") not in _NOT_A_FIELD["s"]:
                    got = _set_field(s, op, True)
            elif o == "C":
                got = _comment_op(s, op)
            elif o in ("a", "A+", "A-", "A="):
                got = _object_op(s, op)
        if got is not None:
            done.append(got)
    return d, done


def _object_op(s: dict, op: dict) -> dict | None:
    if not isinstance(s.get("annots"), list):
        s["annots"] = []
    annots: list = s["annots"]
    o, oid = op.get("o"), op.get("i")
    if o == "A=":
        if not isinstance(op.get("l"), list):
            return None
        s["annots"] = _reorder(annots, "oid", op["l"])
        return op
    if not isinstance(oid, str) or not oid:
        return None
    j = _by(annots, "oid", oid)
    if o == "A+":
        v = op.get("v")
        if j >= 0 or not isinstance(v, dict) or v.get("oid") != oid:
            return None
        at = op.get("at")
        at = at if isinstance(at, int) and at >= 0 else len(annots)
        annots.insert(min(at, len(annots)), v)
        return op
    if j < 0:
        return None
    if o == "A-":
        del annots[j]
        return op
    if op.get("f") in _NOT_A_FIELD["a"]:
        return None
    return _set_field(annots[j], op, True)


def _comment_op(s: dict, op: dict) -> dict | None:
    """A comment set or removed. Two people answering one comment at once
    both keep their reply (by when and what), as the whole-deck merge
    keeps them."""
    cid = op.get("c")
    if not isinstance(cid, str) or not cid:
        return None
    if not isinstance(s.get("comments"), list):
        s["comments"] = []
    cs: list = s["comments"]
    j = _by(cs, "id", cid)
    if op.get("x"):
        if j < 0:
            return None
        del cs[j]
        return op
    v = op.get("v")
    if not isinstance(v, dict) or v.get("id") != cid:
        return None
    if j < 0:
        cs.append(v)
        return op
    seen: set = set()
    re_: list = []
    for r in (cs[j].get("re") or []) + (v.get("re") or []):
        if not isinstance(r, dict):
            continue
        k = (r.get("t"), r.get("text"))
        if k not in seen:
            seen.add(k)
            re_.append(r)
    re_.sort(key=lambda r: r.get("t") or 0)
    v = dict(v)
    if re_:
        v["re"] = re_
    cs[j] = v
    return dict(op, v=v)


def _access(a: Any) -> dict:
    a = a if isinstance(a, dict) else {}
    mode = a.get("mode", "link")
    if mode not in MODES:
        raise LiveError(400, "access must be link, passcode or emails")
    out: dict[str, Any] = {"mode": mode, "pass": "", "emails": []}
    if mode == "passcode":
        pc = str(a.get("passcode", ""))
        if len(pc) < 4:
            raise LiveError(400, "a passcode needs at least 4 characters")
        out["pass"] = hash_secret(pc)
    if mode == "emails":
        out["emails"] = clean_emails(a.get("emails"))
        if not out["emails"]:
            raise LiveError(400, "list at least one email address")
    return out


def send_code_email(to: str, code: str, name: str) -> None:
    """Mail the sign-in code -- or, with no mail server set, print it.

    JUNOVIEW_SMTP_HOST / _PORT / _USER / _PASSWORD / _FROM name the mail
    server. Without them the prototype prints the code in this window,
    for whoever runs the server to pass on by hand.
    """
    host = os.environ.get("JUNOVIEW_SMTP_HOST", "")
    if not host:
        print(f"[live] sign-in code for {to} ({name}): {code}  "
              "(no JUNOVIEW_SMTP_HOST set, so it is shown here instead "
              "of emailed)", flush=True)
        return
    port = int(os.environ.get("JUNOVIEW_SMTP_PORT", "587"))
    msg = EmailMessage()
    msg["Subject"] = f"Your Junoview code: {code}"
    msg["From"] = os.environ.get("JUNOVIEW_SMTP_FROM",
                                 os.environ.get("JUNOVIEW_SMTP_USER", ""))
    msg["To"] = to
    msg.set_content(f"Your code to open “{name}” is {code}.\n"
                    f"It works for {CODE_MINUTES} minutes.\n\n"
                    "If you did not ask for it, ignore this email.")
    try:
        cls = smtplib.SMTP_SSL if port == 465 else smtplib.SMTP
        with cls(host, port, timeout=20) as s:
            if port != 465:
                s.starttls()
            user = os.environ.get("JUNOVIEW_SMTP_USER")
            if user:
                s.login(user, os.environ.get("JUNOVIEW_SMTP_PASSWORD", ""))
            s.send_message(msg)
    except (OSError, smtplib.SMTPException) as e:
        print(f"[live] could not email {to}: {e}", file=sys.stderr)


def make_handler(store: LiveStore, app_dir: Path | None,
                 origins: tuple[str, ...], max_bytes: int,
                 public_url: str = "", trust_proxy: bool = False):
    """The request handler: the API under /live/api, the app everywhere
    else (when this server was given one to serve). `public_url` is the
    address people reach it at, for the links it hands out; behind a
    proxy (`trust_proxy`) the visitor's address is the last hop the proxy
    added to X-Forwarded-For, which is what the try limits count by."""
    class Handler(http.server.SimpleHTTPRequestHandler):
        server_version = "JunoviewLive/0.1-prototype"

        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(app_dir or "."), **k)

        # a request that trickles in (or never finishes) gives its thread
        # back; a stream writes at least every 15 s, well inside this
        timeout = 60

        def log_message(self, fmt, *args):   # quiet: no paths, no tokens
            pass

        def list_directory(self, path):   # the app's folders are not a menu
            self.send_error(404)
            return None

        # ---- CORS: junoview.com and this server's own pages -----------
        def _cors(self) -> None:
            o = self.headers.get("Origin", "")
            if o and (o in origins or _LOOPBACK.match(o)):
                self.send_header("Access-Control-Allow-Origin", o)
                self.send_header("Vary", "Origin")

        def end_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            super().end_headers()

        def do_OPTIONS(self) -> None:
            self.send_response(204)
            self._cors()
            self.send_header("Access-Control-Allow-Methods",
                             "GET, POST, PUT, PATCH, OPTIONS")
            self.send_header("Access-Control-Allow-Headers",
                             "Authorization, Content-Type, X-Host-Key")
            self.send_header("Access-Control-Max-Age", "600")
            # Chrome asks before a public page talks to a private address
            if self.headers.get("Access-Control-Request-Private-Network"):
                self.send_header("Access-Control-Allow-Private-Network",
                                 "true")
            self.end_headers()

        def _json(self, status: int, obj: dict) -> None:
            b = json.dumps(obj).encode("utf-8")
            self.send_response(status)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def _asset(self, data: str) -> None:
            """A picture: its name is its contents, so a browser may keep it
            for good, but only this browser, never a shared cache, since it
            took a sign-in to fetch."""
            b = data.encode("ascii")
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "text/plain; charset=us-ascii")
            self.send_header("Cache-Control",
                             "private, max-age=31536000, immutable")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        # what was sent, read before anything is answered
        _sent: bytes = b""
        _sent_n: int = 0

        def _take_body(self) -> None:
            """Read the request's body to its end, whatever the answer will
            be. An answer sent with the body unread (Start again's POST
            .../shown reads none; an address refused before its body was
            wanted) closes the connection under it: the body arrives at a
            closed socket, Windows resets the connection, and a client held up
            between sending its head and its body (a busy machine) loses the
            answer to ConnectionAbortedError. Every request's body is read
            here."""
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            self._sent_n = n
            # (read(-1) would wait for the client to hang up; one too big
            # is refused unread)
            if 0 < n <= max_bytes:
                self._sent = self.rfile.read(n)

        def _body(self) -> dict:
            n = self._sent_n
            if n < 0:
                raise LiveError(400, "say how long the body is")
            if n > max_bytes:
                raise LiveError(413, "that presentation is too big for "
                                "this server")
            try:
                d = json.loads(self._sent or b"{}")
            except ValueError:
                raise LiveError(400, "send JSON") from None
            if not isinstance(d, dict):
                raise LiveError(400, "send a JSON object")
            return d

        def _tok(self, q: dict) -> str:
            h = self.headers.get("Authorization", "")
            if h.startswith("Bearer "):
                return h[7:]
            return (q.get("t") or [""])[0]   # EventSource sends no headers

        def _api(self, method: str) -> None:
            u = urlsplit(self.path)
            q = parse_qs(u.query)
            parts = u.path[len(API):].strip("/").split("/")
            ip = self.client_address[0]
            fwd = self.headers.get("X-Forwarded-For", "")
            if trust_proxy and fwd:
                ip = fwd.split(",")[-1].strip() or ip
            try:
                self._take_body()
                if parts == ["hello"] and method == "GET":
                    # `app`: whether a link can point at this server's own
                    # page, or must go through junoview.com
                    # `url`: the address a link should use, the network or
                    # https one, not the 127.0.0.1 this page may have reached
                    # it by
                    return self._json(200, {"live": 1, "prototype": True,
                                            "api": LIVE_API,
                                            "app": app_dir is not None,
                                            "url": public_url or getattr(
                                                self, "public_url", "")})
                # the host key's own list, for the Servers page
                if parts == ["rooms"] and method == "GET":
                    return self._json(200, {"rooms": store.host_rooms(
                        self.headers.get("X-Host-Key", "")),
                        "api": LIVE_API, "disk": store.disk()})
                if parts == ["rooms"] and method == "POST":
                    b = self._body()
                    return self._json(200, store.create(
                        self.headers.get("X-Host-Key", ""),
                        b.get("name", ""), b.get("deck"),
                        b.get("access") or {}, b.get("invites"),
                        b.get("copies", True) is not False))
                # one link, changed or revoked by an admin
                if (len(parts) == 4 and parts[0] == "rooms"
                        and parts[2] == "invites" and method == "POST"):
                    return self._json(200, store.set_invite(
                        parts[1], self._tok(q), parts[3], self._body()))
                # one picture of a room's, fetched once or sent once
                if (len(parts) == 4 and parts[0] == "rooms"
                        and parts[2] == "assets"):
                    if method == "GET":
                        return self._asset(store.get_asset(
                            parts[1], self._tok(q), parts[3]))
                    if method == "PUT":
                        return self._json(200, store.put_asset(
                            parts[1], self._tok(q), parts[3], self._body()))
                if len(parts) != 3 or parts[0] != "rooms":
                    raise LiveError(404, "no such address")
                room, what = parts[1], parts[2]
                if what in ("host", "remove") and method == "POST":
                    # read what was sent, though nothing in it is used: closed
                    # with it unread, Windows resets the connection and the
                    # answer never arrives
                    self._body()
                    key = self.headers.get("X-Host-Key", "")
                    return self._json(200, store.host_open(key, room)
                                      if what == "host"
                                      else store.host_remove(key, room))
                tok = self._tok(q)
                if what == "info" and method == "GET":
                    return self._json(200, store.info(
                        room, (q.get("i") or [""])[0]))
                if what == "me" and method == "GET":
                    return self._json(200, store.me(room, tok))
                if what == "invites" and method == "GET":
                    return self._json(200, {"invites": store.invites(
                        room, tok)})
                if what == "invites" and method == "POST":
                    return self._json(200, store.add_invite(
                        room, tok, self._body()))
                if what == "settings" and method == "POST":
                    return self._json(200, store.settings(
                        room, tok, self._body()))
                if what == "log" and method == "GET":
                    return self._json(200, {"log": store.log(room, tok)})
                if what == "chat" and method == "GET":
                    return self._json(200, {"chat": store.chat(room, tok)})
                if what == "chat" and method == "POST":
                    return self._json(200, {"chat": store.chat(
                        room, tok, self._body())})
                if what == "join" and method == "POST":
                    return self._json(200, store.join(room, self._body(),
                                                      ip))
                if what == "verify" and method == "POST":
                    return self._json(200, store.verify(room, self._body(),
                                                        ip))
                if what == "deck" and method == "GET":
                    return self._json(200, store.get_deck(room, tok))
                if what == "deck" and method == "PUT":
                    return self._json(200, store.put_deck(room, tok,
                                                          self._body()))
                if what == "deck" and method == "PATCH":
                    return self._json(200, store.patch_deck(room, tok,
                                                            self._body()))
                if what == "lead" and method == "POST":
                    return self._json(200, store.lead(room, tok,
                                                      self._body()))
                if what == "lead" and method == "GET":
                    return self._json(200, store.get_lead(room, tok))
                if what == "pause" and method == "POST":
                    return self._json(200, store.pause(room, tok,
                                                       self._body()))
                if what == "shown" and method == "POST":
                    return self._json(200, store.reset_shown(room, tok))
                if what == "here" and method == "POST":
                    return self._json(200, store.here(room, tok,
                                                      self._body()))
                if what == "access" and method == "POST":
                    return self._json(200, store.set_access(
                        room, tok, self._body()))
                if what == "events" and method == "GET":
                    return self._events(room, tok,
                                        (q.get("me") or [""])[0])
                raise LiveError(404, "no such address")
            except LiveError as e:
                self._json(e.status, dict(e.extra, error=str(e)))
            except (ValueError, TypeError, AttributeError):
                # a field of the wrong kind ("base": "x", a list for an
                # object): an answer, not a dropped connection
                self._json(400, {"error": "a field was not what it should be"})
            except OSError:
                pass   # the browser went away
            except Exception:   # noqa: BLE001 -- never leak a traceback
                self._json(500, {"error": "the live server went wrong"})

        def _events(self, room: str, tok: str, me: str = "") -> None:
            q = store.listen(room, tok, me)
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            # a proxy that buffers (nginx) would hold every event back
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            try:
                self.wfile.write(b"retry: 3000\n\n")
                self.wfile.flush()
                while True:
                    try:
                        msg = q.get(timeout=HEARTBEAT)
                    except queue.Empty:
                        msg = ": still here\n\n"
                    if msg is None:   # end_streams: the access changed
                        break
                    self.wfile.write(msg.encode("utf-8"))
                    self.wfile.flush()
            except OSError:
                pass
            finally:
                store.unlisten(room, q)

        def do_GET(self) -> None:
            if self.path.startswith(API + "/") or self.path == API:
                return self._api("GET")
            if app_dir is None:
                return self._json(404, {"error": "this live server "
                                        "serves no app; open junoview.com"})
            super().do_GET()

        def do_HEAD(self) -> None:
            if app_dir is None or self.path.startswith(API):
                self.send_response(404)
                self.end_headers()
                return
            super().do_HEAD()

        def do_POST(self) -> None:
            self._api("POST")

        def do_PUT(self) -> None:
            self._api("PUT")

        def do_PATCH(self) -> None:
            self._api("PATCH")

    return Handler


class _LiveServer(http.server.ThreadingHTTPServer):
    daemon_threads = True
    #: a room of people opens the link in the same moment, each with six
    #: connections; past this many waiting, Windows refuses the next
    request_queue_size = 128


class LiveRunning:
    """A live server started in this process: the CLI waits on it, the
    local app keeps one in a thread (local_live)."""

    def __init__(self, srv: _LiveServer, store: LiveStore,
                 app_dir: Path | None, url: str, host: str):
        self.srv, self.store, self.app_dir = srv, store, app_dir
        self.url, self.host = url, host

    def stop(self) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        # each open stream has a thread of its own that outlives the
        # listening socket: left open, a page would stay on this store and
        # never come to the server started next
        for room in list(self.store.listeners):
            self.store.end_streams(room)
        if self.app_dir:
            shutil.rmtree(self.app_dir, ignore_errors=True)


def lan_address() -> str:
    """This computer's address on its network, or '' -- the UDP connect
    sends nothing; it only asks the OS which interface would be used."""
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
    except OSError:
        return ""
    return "" if ip.startswith("127.") else ip


def start_live_server(host: str = "127.0.0.1", port: int = 8800,
                      data: Path | None = None, serve_app: bool = True,
                      allow: tuple[str, ...] = (), max_mb: int = 40,
                      public_url: str = "", trust_proxy: bool = False,
                      any_port: bool = False,
                      quiet: bool = False) -> LiveRunning:
    """Build the app (when asked), bind, and serve in a daemon thread."""
    data = data or Path.cwd() / "junoview-live"
    store = LiveStore(data)
    app_dir = None
    if serve_app:
        from ..web import build_web
        app_dir = Path(tempfile.mkdtemp(prefix="jvlive-"))
        if not quiet:
            print("[live] building the app to serve...", flush=True)
        build_web(app_dir)
    try:
        srv = _LiveServer((host, port), make_handler(
            store, app_dir, DEFAULT_ORIGINS + tuple(allow),
            max_mb * 1024 * 1024, public_url, trust_proxy))
    except OSError:
        if not any_port:
            raise
        srv = _LiveServer((host, 0), make_handler(
            store, app_dir, DEFAULT_ORIGINS + tuple(allow),
            max_mb * 1024 * 1024, public_url, trust_proxy))
    bound = srv.server_address[1]
    if public_url:
        url = public_url.rstrip("/")
    elif host in ("0.0.0.0", "::") and lan_address():
        url = f"http://{lan_address()}:{bound}"
    else:
        name = "localhost" if host in ("127.0.0.1", "0.0.0.0") else host
        url = f"http://{name}:{bound}"
    if not public_url:   # the handler's /hello answers with the real one
        handler = srv.RequestHandlerClass
        handler.public_url = url  # type: ignore[attr-defined]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return LiveRunning(srv, store, app_dir, url, host)


_LOCAL: dict[str, LiveRunning] = {}
_LOCAL_LOCK = threading.Lock()


def local_data() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local"
                                                 / "share")
    return Path(base) / "junoview-live"


def local_live(network: bool, keep: bool = False) -> dict:
    """The local app's live server: started on first use, in this process,
    on 8800 or a free port; restarted on all interfaces when asked to let
    people on this network in (same data folder, so the same host key and
    rooms). Never the app server itself, which stays on 127.0.0.1, and never
    opened to the network unless asked. ``keep``: one already open to the
    network stays so (sharing one more presentation, for this computer
    alone, must not cut off the people on another)."""
    host = "0.0.0.0" if network else "127.0.0.1"
    with _LOCAL_LOCK:
        run = _LOCAL.get("run")
        if run and run.host != host and not (keep and not network):
            # off the record too, or a start that fails would leave a
            # stopped server listed as running
            _LOCAL.pop("run").stop()
            run = None
        if run is None:
            run = start_live_server(host=host, port=8800, data=local_data(),
                                    any_port=True, quiet=True)
            _LOCAL["run"] = run
    return local_status()


def local_status() -> dict:
    """Whether the local app's live server is running, and where: what the
    Servers page and File's Start/Stop row read."""
    run = _LOCAL.get("run")
    if run is None:
        return {"running": False, "data": str(local_data())}
    network = run.host != "127.0.0.1"
    return {"running": True, "network": network,
            "srv": f"http://127.0.0.1:{run.srv.server_address[1]}",
            "share": run.url, "key": run.store.host_key,
            "lan": bool(network and lan_address()),
            "data": str(run.store.data)}


def local_stop() -> dict:
    """File > Stop live server. The rooms stay in the data folder; starting
    it again brings them back with the same links."""
    with _LOCAL_LOCK:
        run = _LOCAL.pop("run", None)
        if run is not None:
            run.stop()
    return local_status()


def run_live_server(host: str = "127.0.0.1", port: int = 8800,
                    data: Path | None = None, serve_app: bool = True,
                    allow: tuple[str, ...] = (), max_mb: int = 40,
                    public_url: str = "", trust_proxy: bool = False) -> int:
    """``junoview --live-server``: build the app, serve it, wait."""
    run = start_live_server(host, port, data, serve_app, allow, max_mb,
                            public_url, trust_proxy)
    here, store = run.url, run.store
    print("\nJunoview live server -- PROTOTYPE, in testing\n"
          f"  data:     {store.data}\n"
          f"  address:  {here}\n"
          f"  host key: {store.host_key}\n")
    if run.app_dir:
        print("Open this to share presentations from this server (it "
              "remembers the host key):\n"
              f"  {here}/#junoview-live-host={store.host_key}\n")
    else:
        print("In Junoview: File > Live share, server address "
              f"{here}, host key above.\n")
    if host in ("127.0.0.1", "localhost"):
        print("Only this computer can reach it. To let others in, run it "
              "with --host 0.0.0.0\nbehind HTTPS (see LIVE-SERVER.md) and "
              "pass --public-url.\n")
    print("Ctrl+C stops it.", flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        run.stop()
    return 0
