"""Take the pictures of the site's ready presentations again.

    python tools/learn_shots.py              # every presentation
    python tools/learn_shots.py numpy        # just this one
    python tools/learn_shots.py numpy 3 7    # just these slides of it

junoview.com/learn/ shows a slide's picture while the slide itself loads,
and a link's preview shows the first one (src/junoview/web_learn.py). This
opens each examples/learn/<id>/deck.junoview in the show, takes every slide
as it is once all its steps have come, and writes <n>.webp and card.jpg
beside the file; then each project's card.jpg, its files side by side.

To change a presentation, open its deck.junoview in Junoview, save it there,
and run this.

Needs Microsoft Edge, websocket-client and Pillow.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tools"))

from home_shots import Edge, Run, Tab, serve  # noqa: E402

from junoview import web, web_learn  # noqa: E402

LEARN = REPO / "examples" / "learn"
SLIDE, CARD, NOTES = (1120, 630), (1200, 630), (1280, 720)
#: the show's own buttons and passing messages, which are not the slide's
PLAIN = ("#deck-top-handle,#talkbtn,#deck-count,.doc-toast,#deck-toast"
         "{display:none!important}")
#: longer than any step here waits before it comes by itself
WAIT = 1.3
GAP, BEHIND = 12, "#2b3d59"        # between a project's files, and behind


def window(t: Tab, w: int, h: int) -> None:
    t.send("Emulation.setDeviceMetricsOverride", width=w, height=h,
           deviceScaleFactor=1, mobile=False)
    time.sleep(0.3)


def shot(t: Tab) -> bytes:
    return base64.b64decode(
        t.send("Page.captureScreenshot", format="png")["data"])


def still(t: Tab) -> bytes:
    """The window once nothing more comes by itself."""
    was = b""
    while (now := shot(t)) != was:
        was = now
        time.sleep(WAIT)
    return was


def last_look(t: Tab, n: int, w: int, h: int) -> bytes:
    """Slide n in the show, once every step of it has come."""
    where = ("SemApp.deckState().slide+' '"
             "+/End of the show/.test(document.body.innerText)")
    window(t, w, h)
    t.js(f"SemApp.deckGo({n - 1});"
         "document.getElementById('dc-play').click(); 1")
    time.sleep(0.6)
    here = t.js(where)
    while t.js(where) == here:
        look = still(t)
        t.key("ArrowRight")
        time.sleep(0.4)
    t.key("Escape")
    return look


def notes_card(t: Tab):
    """A notes page's card: its notes, from the first, in the card's shape."""
    from PIL import Image

    window(t, 1230, 900)
    time.sleep(1)
    left, top, right = t.js(
        "(function(){var r=[].map.call(document.querySelectorAll('.jn-card'),"
        "function(e){return e.getBoundingClientRect()});"
        "function of(k,f){return f.apply(null,r.map(function(x){"
        "return x[k]}))}"
        "return [of('left',Math.min),of('top',Math.min),"
        "of('right',Math.max)]})()")
    x, y, wide = left - 24, top - 14, right - left + 48
    im = Image.open(io.BytesIO(shot(t))).convert("RGB")
    return im.crop((round(x), round(y), round(x + wide),
                    round(y + wide * CARD[1] / CARD[0]))).resize(
        CARD, Image.Resampling.LANCZOS)


def presentation(t: Tab, i: str, only: list[int]) -> None:
    from PIL import Image

    deck = web_learn.read_deck(LEARN / i / "deck.junoview")
    Run.load(t, [deck], open_=True)
    t.js("(function(c){var s=document.createElement('style');"
         f"s.textContent=c;document.head.appendChild(s)}})({PLAIN!r}); 1")
    notes = deck.get("kind") == "notes"
    count = 1 if notes else len(deck["slides"])
    if notes:
        window(t, *NOTES)

    def save(png: bytes, name: str) -> None:
        Image.open(io.BytesIO(png)).convert("RGB").save(
            LEARN / i / name, quality=82, method=6)

    for n in only or range(1, count + 1):
        save(still(t) if notes else last_look(t, n, *SLIDE), f"{n}.webp")
    if not only or 1 in only:
        if notes:
            card = notes_card(t)
        else:
            tall = CARD[0] * 9 // 16
            top = (tall - CARD[1]) // 2
            card = Image.open(io.BytesIO(last_look(t, 1, CARD[0], tall))) \
                .convert("RGB").crop((0, top, CARD[0], top + CARD[1]))
        card.save(LEARN / i / "card.jpg", quality=88, optimize=True,
                  progressive=True)
    for old in LEARN.glob(f"{i}/*.webp"):
        if int(old.stem) > count:
            old.unlink()


def project(i: str, files: list[str]) -> None:
    """A project's card: the cards of its first four files, two by two."""
    from PIL import Image

    w, h = (CARD[0] - GAP) // 2, (CARD[1] - GAP) // 2
    out = Image.new("RGB", CARD, BEHIND)
    for k, f in enumerate(files[:4]):
        im = Image.open(LEARN / f / "card.jpg").convert("RGB")
        out.paste(im.resize((w, round(im.height * w / im.width)),
                            Image.Resampling.LANCZOS).crop((0, 0, w, h)),
                  (k % 2 * (w + GAP), k // 2 * (h + GAP)))
    (LEARN / i).mkdir(exist_ok=True)
    out.save(LEARN / i / "card.jpg", quality=88, optimize=True,
             progressive=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("id", nargs="?", help="just this presentation")
    ap.add_argument("slide", nargs="*", type=int, help="just these slides")
    args = ap.parse_args(argv)
    told = json.loads((LEARN / "learn.json").read_text(encoding="utf-8"))
    ids = [args.id] if args.id else list(told["presentations"])
    if args.id and args.id not in told["presentations"]:
        raise SystemExit(f"learn.json has no {args.id}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        # the app alone: a new presentation has no pictures to write yet
        web.write_learn = lambda outdir: {}
        web.build_web(Path(tmp))
        srv, url = serve(Path(tmp))
        try:
            for i in ids:
                print(i, flush=True)
                b = Edge()
                try:
                    t = b.tab
                    t.send("Emulation.setEmulatedMedia", features=[
                        {"name": "forced-colors", "value": "none"},
                        {"name": "prefers-color-scheme", "value": "light"},
                        {"name": "prefers-reduced-motion",
                         "value": "reduce"}])
                    t.send("Page.navigate", url=url)
                    t.wait("window.SemApp&&SemApp.deckLoad", 60)
                    time.sleep(1)
                    presentation(t, i, args.slide)
                    if t.errors:
                        raise RuntimeError(f"{i}: {t.errors[0]}")
                finally:
                    b.close()
        finally:
            srv.shutdown()
    for i, p in told["projects"].items():
        project(i, p["files"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
