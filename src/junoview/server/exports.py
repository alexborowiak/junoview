"""Exports the local app writes to disk itself.

Windows marks everything a web browser downloads as coming from the internet
(the Zone.Identifier stream, the Mark of the Web), and PowerPoint opens every
file so marked read-only, in Protected View, until Enable Editing is pressed.
A page cannot download a file without that mark, whatever it writes into it.

So the page sends the bytes it built and the server writes them into the
Downloads folder the way any desktop program writes a file, with no mark, and
can then open it or show it in its folder. The server already writes the
project file; this is the same power, held to one suffix, one folder and
files it wrote itself.
"""

from __future__ import annotations

import base64
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import BinaryIO

from .._write import device_safe

#: What may be written. A .pptx, plus a logbook's .docx: this route exists
#: for files Office treats differently when a browser downloaded them, and a
#: route that wrote any suffix could put a script where a double-click runs
#: it. Both are ZIPs, checked the same way.
EXPORT_SUFFIXES = (".pptx", ".docx")

#: Big enough for a deck full of pictures, small enough that a stray
#: request cannot fill a disk.
EXPORT_CAP = 256 * 1024 * 1024

_UNSAFE = re.compile(r'[\\/:*?"<>|\x00-\x1f]+')


def export_folder() -> Path:
    """Where a browser would have put it: the Downloads folder, else home."""
    downloads = Path.home() / "Downloads"
    return downloads if downloads.is_dir() else Path.home()


def export_name(stem: str, suffix: str) -> str:
    """A file name from a presentation's name: nothing a path could use to
    climb out of the folder, no trailing dots or spaces Windows would
    strip, no name Windows keeps for a device, and never empty."""
    s = _UNSAFE.sub("-", str(stem or ""))
    s = re.sub(r"\s+", " ", s).strip(" .-")[:120].strip(" .-")
    return (device_safe(s) or "presentation") + suffix


def create_free(folder: Path, name: str) -> tuple[Path, BinaryIO]:
    """``name`` in ``folder``, or ``name (2)``, ``name (3)``..., made and
    open to be written. An export never replaces a file that is already
    there, which may be open in PowerPoint or be an earlier copy.

    The file is created in the one step that fails when the name is taken,
    because the server answers each request on its own thread and two
    exports of one name could otherwise both find it free and both write it."""
    first = folder / name
    for n in range(1, 1000):
        path = first if n == 1 else \
            folder / f"{first.stem} ({n}){first.suffix}"
        try:
            return path, path.open("xb")
        except FileExistsError:
            continue
        except PermissionError:
            # Windows' word for a FOLDER of that name
            if not path.is_dir():
                raise
    raise FileExistsError(f"no free name for {name} in {folder}")


def write_export(folder: Path, name: str, b64: str) -> Path:
    """Write an export the page built. Returns where it went."""
    suffix = Path(str(name or "")).suffix.lower()
    if suffix not in EXPORT_SUFFIXES:
        raise ValueError(f"{name or 'that'} is not a file Junoview exports "
                         "this way")
    try:
        data = base64.b64decode(str(b64 or ""), validate=True)
    except ValueError:
        raise ValueError("the export arrived damaged") from None
    if not data:
        raise ValueError("the export is empty")
    if len(data) > EXPORT_CAP:
        raise ValueError(f"the export is {len(data) // (1024 * 1024)} MB, "
                         f"over the {EXPORT_CAP // (1024 * 1024)} MB limit")
    # a .pptx is a ZIP; anything else under that name is not one
    if not data.startswith(b"PK\x03\x04"):
        raise ValueError(f"{name} is named like a {suffix} but is not one")
    # cut from the end, not taken as a path: a slash in a presentation's
    # name is part of the name
    path, f = create_free(folder,
                          export_name(str(name)[:-len(suffix)], suffix))
    try:
        with f:
            f.write(data)
    except BaseException:
        path.unlink(missing_ok=True)    # half a file is not an export
        raise
    return path


def reveal(path: Path, how: str = "open") -> None:
    """Open ``path`` with its own program, or show it in its folder."""
    try:
        _launch(path, how)
    except OSError as e:
        # no desktop to hand it to (a server with no xdg-open, say): say
        # so in words, not as a missing-file error about a helper program
        raise ValueError(f"this computer has no program set up to "
                         f"{'open' if how == 'open' else 'show'} "
                         f"{path.name} ({e.strerror or e})") from None


def _launch(path: Path, how: str) -> None:
    if sys.platform == "win32":
        if how == "open":
            os.startfile(str(path))   # the file this server just wrote
        else:
            subprocess.Popen(f'explorer /select,"{path}"')
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)] if how == "open"
                         else ["open", "-R", str(path)])
    else:
        subprocess.Popen(["xdg-open",
                          str(path if how == "open" else path.parent)])
