"""Start the app a build has made, and ask it for its page.

    python windows/smoke.py <path to Junoview.exe>

The build checks that the frozen app holds the package's files
(build.py, check_app). This checks that it runs: the program is started
on a folder of its own, the address it prints is read, and the page and
the editor's script are fetched from it. The installer's workflow
(.github/workflows/windows-installer.yml) runs it on the app the setup
program has just put in place.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

#: seconds the program has to print its address
START = 120


def check(command: list[str], port: int = 8791) -> str:
    """Start ``command`` as the app, fetch its page and the editor's
    script, stop it. Returns what was found, or raises SystemExit saying
    what was not."""
    with tempfile.TemporaryDirectory() as root:
        proc = subprocess.Popen(
            [*command, "--root", root, "--port", str(port), "--no-browser"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            encoding="utf-8", errors="replace")
        said: list[str] = []

        def read() -> None:
            assert proc.stdout is not None
            for line in proc.stdout:
                said.append(line.rstrip())

        threading.Thread(target=read, daemon=True).start()
        try:
            address = ""
            end = time.monotonic() + START
            while not address and time.monotonic() < end:
                for line in list(said):
                    m = re.search(r"https?://\S+", line)
                    if m:
                        address = m.group(0)
                if proc.poll() is not None:
                    break
                time.sleep(0.2)
            if not address:
                raise SystemExit("the app printed no address:\n"
                                 + "\n".join(said[-20:]))
            page = _get(address)
            script = re.search(r'src="([^"]*deck[^"]*\.js)"', page)
            if "<body" not in page or not script:
                raise SystemExit("the app's page has no editor script")
            base = address.split("?")[0].rstrip("/")
            editor = _get(base + "/" + script.group(1).lstrip("/"))
            if len(editor) < 1_000_000:
                raise SystemExit("the editor's script is not whole: "
                                 f"{len(editor)} characters")
            return (f"page {len(page)} characters, editor "
                    f"{len(editor)} characters")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()


def _get(url: str) -> str:
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read().decode("utf-8")


def main(argv: list[str]) -> int:
    if len(argv) != 1 or not Path(argv[0]).is_file():
        raise SystemExit("usage: python windows/smoke.py <Junoview.exe>")
    print("the app starts and draws:", check([argv[0]]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
