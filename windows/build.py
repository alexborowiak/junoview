"""Build JunoviewSetup.exe, the Windows installer.

Run it with a Python that has PyInstaller (and nothing of Junoview's:
the package is taken from src/, and needs only the standard library):

    python -m venv %LOCALAPPDATA%\\junoview-build
    %LOCALAPPDATA%\\junoview-build\\Scripts\\pip install pyinstaller
    %LOCALAPPDATA%\\junoview-build\\Scripts\\python windows\\build.py

Two PyInstaller runs: Junoview.exe with its own Python beside it (a
folder, so it starts at once rather than unpacking itself every launch),
zipped, then that zip inside one setup program (junoview_setup.py) that
puts it in place. The result is docs/download/JunoviewSetup.exe, which
the Servers page links to, unless a path is given.

The build checks that the app holds the package's files (check_app). It
does not run what it has built: .github/workflows/windows-installer.yml
does, on a Windows machine (it installs the setup program and starts the
app with smoke.py). Run that workflow before a new installer goes out.
"""

from __future__ import annotations

import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = ROOT / "src"
# outside the checkout: on this laptop that is OneDrive, which locks and
# uploads every one of PyInstaller's thousands of scratch files
WORK = Path(tempfile.gettempdir()) / "junoview-windows-build"
# The package is on this build's own path as well as PyInstaller's
# (--paths): --collect-data looks a package up where this program can
# import it, and one it cannot find is skipped with a warning. The app
# was then built without its stylesheets, scripts and templates: it
# started, and could not draw a page.
sys.path.insert(0, str(SRC))


def version() -> str:
    src = (ROOT / "src" / "junoview" / "__init__.py").read_text(encoding="utf-8")
    m = re.search(r'__version__\s*=\s*"([^"]+)"', src)
    if not m:
        raise SystemExit("no __version__ in src/junoview/__init__.py")
    return m.group(1)


def package_data() -> list[str]:
    """Every file of the package that is not Python, as the app must hold
    it: 'assets/css/core.css'."""
    pkg = SRC / "junoview"
    return sorted(f.relative_to(pkg).as_posix() for f in pkg.rglob("*")
                  if f.is_file() and f.suffix != ".py"
                  and "__pycache__" not in f.parts)


def check_app(app: Path) -> None:
    """Stop the build unless the frozen app holds the package's files, each
    as it is in src/. An installer is not started by its build, so nothing
    else would say that one had gone out empty."""
    held = app / "_internal" / "junoview"
    wrong = [n for n in package_data()
             if not (held / n).is_file()
             or (held / n).read_bytes() != (SRC / "junoview" / n).read_bytes()]
    if wrong:
        raise SystemExit(
            f"the app was built without {len(wrong)} of the package's "
            f"files (first: {wrong[0]}); nothing was written")


def pyinstaller(*args: str) -> None:
    # here, not at the top: the checks above are run by the tests, which
    # have no PyInstaller
    import PyInstaller.__main__
    PyInstaller.__main__.run([
        "--noconfirm", "--clean", "--icon", str(HERE / "junoview.ico"),
        "--distpath", str(WORK / "dist"), "--workpath", str(WORK / "work"),
        "--specpath", str(WORK), *args])


def main(argv: list[str]) -> int:
    out = Path(argv[0]) if argv else ROOT / "docs" / "download" / "JunoviewSetup.exe"
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    ver = version()

    pyinstaller("--name", "Junoview", "--console",
                "--paths", str(SRC),
                "--collect-submodules", "junoview",
                "--collect-data", "junoview",
                str(HERE / "junoview_desktop.py"))
    app = WORK / "dist" / "Junoview"
    check_app(app)
    with zipfile.ZipFile(WORK / "app.zip", "w", zipfile.ZIP_DEFLATED,
                         compresslevel=9) as z:
        for f in sorted(app.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(app).as_posix())
    (WORK / "version.txt").write_text(ver + "\n", encoding="utf-8")

    pyinstaller("--name", "JunoviewSetup", "--onefile", "--windowed",
                "--add-data", f"{WORK / 'app.zip'};.",
                "--add-data", f"{WORK / 'version.txt'};.",
                str(HERE / "junoview_setup.py"))
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(WORK / "dist" / "JunoviewSetup.exe", out)
    print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB), Junoview {ver}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
