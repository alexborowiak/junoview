"""JunoviewSetup.exe: installs Junoview Desktop for this Windows user.

One file to double-click: it asks, unpacks the frozen app (app.zip, built by
windows/build.py) into %LOCALAPPDATA%\\Programs\\Junoview, adds Start
menu and desktop shortcuts and an entry in Settings > Apps so it can be
uninstalled, then offers to open it. Per user, so no administrator
rights: a managed (university) PC can still install it.

``--quiet`` installs with no questions (the build's own check uses it);
``--uninstall`` removes everything it added.
"""

from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import time
import winreg
import zipfile
from pathlib import Path

NAME = "Junoview Desktop"
EXE = "Junoview.exe"
UNINSTALLER = "Uninstall Junoview Desktop.exe"
REG = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\JunoviewDesktop"
NO_WINDOW = 0x08000000


def bundled(name: str) -> Path:
    base = getattr(sys, "_MEIPASS", None) or Path(__file__).parent
    return Path(base) / name


def target() -> Path:
    return Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Junoview"


def ask(text: str, quiet: bool, icon: int = 0x20) -> bool:
    if quiet:
        return True
    return ctypes.windll.user32.MessageBoxW(None, text, NAME, 4 | icon) == 6


def tell(text: str, quiet: bool, icon: int = 0x40) -> None:
    if quiet:
        print(text)
    else:
        ctypes.windll.user32.MessageBoxW(None, text, NAME, icon)


def powershell(script: str) -> None:
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive",
                    "-ExecutionPolicy", "Bypass", "-Command", script],
                   check=True, capture_output=True, creationflags=NO_WINDOW)


def ps_quote(s: str | Path) -> str:
    return "'" + str(s).replace("'", "''") + "'"


def shortcuts(exe: Path | None) -> None:
    """Make the Start menu and desktop shortcuts, or (exe None) remove
    them. Windows says where both folders are: a desktop moved into
    OneDrive is still found."""
    lnk = ps_quote(NAME + ".lnk")
    if exe is None:
        body = "Remove-Item -LiteralPath $p -ErrorAction SilentlyContinue"
    else:
        body = (f"$s=$w.CreateShortcut($p);$s.TargetPath={ps_quote(exe)};"
                f"$s.WorkingDirectory={ps_quote(exe.parent)};"
                f"$s.IconLocation={ps_quote(exe)};"
                "$s.Description='Junoview: a new way to present ideas';"
                "$s.Save()")
    powershell("$w=New-Object -ComObject WScript.Shell;"
               "foreach($f in 'Programs','Desktop'){"
               f"$p=Join-Path ([Environment]::GetFolderPath($f)) {lnk};"
               + body + "}")


def register(dest: Path, version: str) -> None:
    size = sum(f.stat().st_size for f in dest.rglob("*") if f.is_file())
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG) as k:
        for key, value in {
                "DisplayName": NAME, "DisplayVersion": version,
                "Publisher": "Junoview", "URLInfoAbout": "https://junoview.com",
                "DisplayIcon": str(dest / EXE),
                "InstallLocation": str(dest),
                "UninstallString": f'"{dest / UNINSTALLER}" --uninstall',
                "QuietUninstallString":
                    f'"{dest / UNINSTALLER}" --uninstall --quiet'}.items():
            winreg.SetValueEx(k, key, 0, winreg.REG_SZ, value)
        for key, num in {"NoModify": 1, "NoRepair": 1,
                         "EstimatedSize": size // 1024}.items():
            winreg.SetValueEx(k, key, 0, winreg.REG_DWORD, num)


def install(quiet: bool) -> int:
    version = bundled("version.txt").read_text(encoding="utf-8").strip()
    dest = target()
    if not ask(f"Install {NAME} {version} on this computer?\n\n"
               "It runs Junoview in your browser from this computer, "
               "and can start live servers. It goes in the Start menu and "
               "on the desktop; no administrator rights are needed.",
               quiet):
        return 1
    try:
        if dest.exists():
            shutil.rmtree(dest)
        with zipfile.ZipFile(bundled("app.zip")) as z:
            z.extractall(dest)
        if getattr(sys, "frozen", False):
            shutil.copy2(sys.executable, dest / UNINSTALLER)
    except PermissionError:
        tell(f"{NAME} is open. Close its window, then run Setup again.",
             quiet, 0x10)
        return 1
    shortcuts(dest / EXE)
    register(dest, version)
    if quiet:
        print(f"installed {version} in {dest}")
    elif ask(f"{NAME} is installed. It is in the Start menu and on the "
             "desktop.\n\nOpen it now?", False, 0x40):
        subprocess.Popen([str(dest / EXE)], cwd=dest)
    return 0


def uninstall(quiet: bool) -> int:
    dest = target()
    here = Path(sys.executable).resolve()
    # Windows cannot delete a running program, so the uninstaller that
    # lives in the folder runs a copy of itself from the temp folder
    if getattr(sys, "frozen", False) and dest.resolve() in here.parents:
        copy = Path(tempfile.gettempdir()) / UNINSTALLER
        shutil.copy2(here, copy)
        args = [str(copy), "--uninstall"] + (["--quiet"] if quiet else [])
        subprocess.Popen(args, cwd=tempfile.gettempdir())
        return 0
    if not ask(f"Remove {NAME} from this computer?\n\nYour notebooks and "
               "presentations stay where they are.", quiet):
        return 1
    shortcuts(None)
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, REG)
    except FileNotFoundError:
        pass
    for _ in range(20):         # the folder's uninstaller may still be exiting
        try:
            if dest.exists():
                shutil.rmtree(dest)
            break
        except PermissionError:
            time.sleep(0.5)
    else:
        tell(f"{NAME} is open. Close its window, then uninstall again.",
             quiet, 0x10)
        return 1
    tell(f"{NAME} is removed.", quiet)
    return 0


def main(argv: list[str]) -> int:
    quiet = "--quiet" in argv
    if "--uninstall" in argv:
        return uninstall(quiet)
    return install(quiet)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
