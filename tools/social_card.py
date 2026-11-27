"""Draw social-card.png, the picture a shared junoview.com link shows.

Reddit, Slack, Discord, X and LinkedIn read the page's ``og:image``;
without one a post is a bare line of text. The card is junoview.com's
home page in miniature (its ink and amber, its headline and the pictures
on its doors) at the 1200x630 the platforms ask for, plus one line saying
what Junoview does, since a thumbnail is read by people who have never
heard of it.

It lives at the repo root, outside the package: anything under
src/junoview/ is zipped into junoview.zip, which every visitor downloads
to run Python, and nothing there needs this. ``build_web`` copies it
beside the page, as it does LICENSE.

    python tools/social_card.py      # rewrite social-card.png (needs Edge)
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from junoview.render.page import DOOR_ICONS, home_doors  # noqa: E402

OUT = REPO / "social-card.png"
W, H = 1200, 630
# The first screen of the site in miniature: its ink, the lower-case
# wordmark with the amber full stop, the headline, and the six doors'
# pictures on one line at the foot. It makes no claim about tracking: the
# site counts visits with Cloudflare Web Analytics. The lead already says
# free, so nothing else does.
CSS = (REPO / "src/junoview/assets/css/app.css").read_text(encoding="utf-8")
PICTURE_CSS = "".join(re.findall(r"(?m)^\.dr-[^{]*\{[^}]*\}", CSS))
PICTURES = "".join(re.sub(r"<!--.*?-->", "", svg, flags=re.S) for svg in
                   (home_doors(True)[f"door_{k}"] for k in DOOR_ICONS))
CARD = (
    "<!doctype html><meta charset=utf-8><style>"
    ":root{--sans:'Segoe UI',-apple-system,Arial,sans-serif;"
    "--mono:Consolas,monospace}"
    f"html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden}}"
    "body{background:#15130f;color:#f4f0e6;box-sizing:border-box;"
    "padding:50px 72px 46px;display:flex;flex-direction:column;"
    "font-family:var(--sans)}"
    ".top{display:flex;justify-content:space-between;align-items:baseline}"
    ".mark{font-size:52px;font-weight:800;letter-spacing:-1.8px}"
    ".dot{color:#ef9f27}"
    ".tag{font-size:25px;font-weight:500;color:#aaa394}"
    "h1{margin:auto 0 0;max-width:1010px;font-size:76px;line-height:1.03;"
    "font-weight:800;letter-spacing:-2.6px}"
    ".lead{margin:22px 0 0;font-size:30px;color:#d9d3c5}"
    ".row{margin:auto 0 0;display:flex;justify-content:space-between;"
    "align-items:flex-end;color:#d9d3c5}"
    ".row svg{width:auto;height:112px;overflow:visible}"
    ".row svg[data-door=pres],.row svg[data-door=star]{height:98px}"
    + PICTURE_CSS +
    "</style><div class=top><div class=mark>junoview<span class=dot>.</span>"
    "</div><div class=tag>A new way to present ideas.</div></div>"
    "<h1>From notebooks to something worth looking at.</h1>"
    "<p class=lead>A free presentation editor for people who work with"
    " data</p>"
    f"<div class=row>{PICTURES}</div>")


def edge() -> str:
    for exe in (shutil.which("msedge"),
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"):
        if exe and Path(exe).is_file():
            return exe
    raise SystemExit("needs Microsoft Edge")


def main() -> None:
    # Edge may still hold its profile when the block ends: let it be.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        page = Path(tmp) / "card.html"
        page.write_text(CARD, encoding="utf-8")
        shot = Path(tmp) / "card.png"
        subprocess.run(
            [edge(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
             "--force-device-scale-factor=1", f"--window-size={W},{H}",
             f"--user-data-dir={Path(tmp) / 'profile'}",
             f"--screenshot={shot}", page.as_uri()],
            check=True, capture_output=True, timeout=60)
        # msedge.exe hands off to a browser process and returns at once;
        # the PNG lands a moment later
        for _ in range(100):
            if shot.is_file() and shot.stat().st_size:
                time.sleep(0.5)
                break
            time.sleep(0.2)
        else:
            raise SystemExit("Edge wrote no screenshot")
        OUT.write_bytes(shot.read_bytes())
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
