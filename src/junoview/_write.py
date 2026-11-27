"""Writing text files without letting the platform edit them, and the
names Windows does not let a file have.

``Path.write_text`` opens in text mode, so on Windows every ``\\n`` becomes
``\\r\\n``. For a rendered page that means the same notebook produces different
*bytes* depending on who ran the renderer -- which breaks reproducible builds,
makes hashes platform-specific, and shows up as a whole-file diff when a
generated artifact like ``docs/`` is committed from a different machine.

Everything Junoview writes goes through :func:`write_text`, which pins the
newline so the output is the same everywhere.
"""

from __future__ import annotations

import errno
import os
import shutil
import stat
import tempfile
from pathlib import Path

#: Names Windows reserves for devices, in any case and whatever follows
#: the first dot: CON.pptx is the console and cannot be written. Same as
#: ntpath.isreserved's list, which Python has only from 3.13.
DEVICE_NAMES = frozenset(
    ["CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"]
    + [d + n for d in ("COM", "LPT") for n in "123456789\xb9\xb2\xb3"])


def device_safe(name: str) -> str:
    """A file or folder name with a ``_`` before it when Windows keeps it
    for a device, as a browser names such a download (deck.js
    ``deviceSafe`` is the same rule)."""
    first = name.partition(".")[0].rstrip(" ").upper()
    return "_" + name if first in DEVICE_NAMES else name


def write_text(path: Path, text: str) -> None:
    """Write `text` as UTF-8 with LF endings, whatever the platform."""
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def replace_text(path: Path, text: str) -> None:
    """Write `text` over the file at `path`, or leave that file as it was.

    The text goes to a new file beside `path` and is moved over `path` only
    once it is whole and closed, so a failed write (text UTF-8 cannot hold,
    a full disk) never empties the target. On any failure the new file is
    removed and the error is raised. UTF-8 with LF endings, as
    :func:`write_text` writes. A link is written through to the file it
    names, and the file keeps its permissions.

    A file that may not be written is refused up front with
    ``PermissionError``, before anything is made.

    Where the move is not allowed, the text is written into the file
    itself. Windows will not move a file over one that is open elsewhere,
    and a folder may refuse a new file while the file may be written. By
    then the text has been written out whole, so only a disk that fills
    during that write can leave the file short. A file that cannot be
    written that way either raises, unchanged.
    """
    target = Path(os.path.realpath(path))
    try:
        mode: int | None = stat.S_IMODE(os.stat(target).st_mode)
    except OSError:
        mode = None
    if mode is not None and not os.access(target, os.W_OK):
        raise PermissionError(errno.EACCES, os.strerror(errno.EACCES),
                              str(target))
    try:
        fd, tmp = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp",
                                   dir=target.parent)
    except PermissionError:
        if mode is None:
            raise
        # no new file may be made beside the file: the text is encoded
        # whole first, so text that cannot be written fails before the
        # file is opened
        data = text.encode("utf-8")
        with open(target, "wb") as held:
            held.write(data)
        return
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        was_there = mode is not None
        if mode is None:
            # a new file gets the permissions open() would give it
            # (mkstemp's file is owner-only)
            mask = os.umask(0)
            os.umask(mask)
            mode = 0o666 & ~mask
        os.chmod(tmp, mode)
        try:
            os.replace(tmp, target)
        except PermissionError:
            if not was_there:
                raise
            # the file is held open: the bytes just written, into it
            with open(tmp, "rb") as whole, open(target, "wb") as held:
                shutil.copyfileobj(whole, held)
            _drop(tmp)
    except BaseException:
        _drop(tmp)
        raise


def _drop(tmp: str) -> None:
    """Remove the new file :func:`replace_text` made, if it is there."""
    try:
        # (writable first: Windows does not remove a read-only file, and
        # the new file may already have the target's permissions)
        os.chmod(tmp, stat.S_IREAD | stat.S_IWRITE)
        os.unlink(tmp)
    except OSError:
        pass
