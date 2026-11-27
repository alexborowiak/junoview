"""Junoview Desktop: what the Windows installer's Junoview.exe runs.

The same program as ``junoview`` from PyPI, frozen with its own Python so
nobody needs one. It always starts the local app: double-clicked, its file
browser is the Documents folder; given a notebook (Open with), it opens
that.
"""

from __future__ import annotations

import ctypes
import sys
import uuid
from pathlib import Path

from junoview.cli import main


def documents() -> Path:
    """The Documents folder Windows says it is, OneDrive-redirected or
    not; the home folder if it cannot say."""
    try:
        buf = ctypes.c_wchar_p()
        guid = uuid.UUID("FDD39AD0-238F-46AF-ADB4-6C85480369C7").bytes_le
        if ctypes.windll.shell32.SHGetKnownFolderPath(
                ctypes.c_char_p(guid), 0, None, ctypes.byref(buf)) == 0:
            path = Path(buf.value or "")
            ctypes.windll.ole32.CoTaskMemFree(buf)
            if path.is_dir():
                return path
    except (AttributeError, OSError):
        pass
    return Path.home()


def run(argv: list[str]) -> int:
    try:
        ctypes.windll.kernel32.SetConsoleTitleW("Junoview Desktop")
    except AttributeError:
        pass
    # each line as it is printed, the app's link too, even into a file
    # (a frozen program ignores PYTHONUNBUFFERED)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)
    print("Junoview Desktop is running. Close this window to quit it.\n")
    if argv:
        return main(["--app", *argv])
    return main(["--app", "--root", str(documents())])


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1:]))
