"""Write each Home player's markup from the steps.json beside its stills.

    python tools/home_players.py          # rewrite html/home-trail.html

junoview.com's Home walks through each feature with a click-through
player of real stills (tools/home_demos/<key>/step-N.webp). Each folder's
steps.json is the one place a step's caption, alt text, ring and phone
view are written; the page carries them in the player's <li>s so it needs
no fetch to know them (app.js, the home page's click-through players).
This puts every player in src/junoview/assets/html/home-trail.html in
step with its steps.json -- tests/test_home_page.py fails when the two
differ. The player's name (its aria-label) is kept as it is.

A step is {img, caption, alt, ring, zoom}: ring and zoom are [x, y, w, h]
in the still's own pixels, or null. zoom is the part of the still a
narrow screen shows (app.js hpFit); the first step's zoom gives the frame
its narrow shape (--ar-n), so every zoom in a player has that shape.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEMOS = ROOT / "tools" / "home_demos"
TRAIL = ROOT / "src" / "junoview" / "assets" / "html" / "home-trail.html"
IND = "          "


def webp_size(path: Path) -> tuple[int, int]:
    """A WebP's width and height from its header (no Pillow needed)."""
    b = path.read_bytes()[:30]
    kind = b[12:16]
    if kind == b"VP8 ":
        return (int.from_bytes(b[26:28], "little") & 0x3FFF,
                int.from_bytes(b[28:30], "little") & 0x3FFF)
    if kind == b"VP8L":
        bits = int.from_bytes(b[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if kind == b"VP8X":
        return (int.from_bytes(b[24:27], "little") + 1,
                int.from_bytes(b[27:30], "little") + 1)
    raise ValueError(f"{path}: not a WebP still")


def _nums(v: list[int] | None) -> str:
    return ",".join(str(x) for x in v) if v else ""


def player(key: str, label: str) -> str:
    """The <figure> for one player, indented as home-trail.html has it."""
    steps = json.loads((DEMOS / key / "steps.json").read_text("utf-8"))
    sizes = [webp_size(DEMOS / key / s["img"]) for s in steps]
    (w0, h0), first, n = sizes[0], steps[0], len(steps)
    shape = f"--ar:{w0}/{h0}"
    if first.get("zoom"):
        shape += f";--ar-n:{first['zoom'][2]}/{first['zoom'][3]}"
    e = html.escape
    out = [
        f'<figure class="hp" data-demo="{key}"',
        f'  aria-label="{e(label)}, in {n} steps">',
        f'  <div class="hp-frame" style="{shape}">',
        f'    <img class="hp-img" data-src="demos/{key}/{first["img"]}"',
        f'      width="{w0}" height="{h0}" decoding="async"',
        f'      alt="{e(first["alt"])}">',
        '    <span class="hp-ring" aria-hidden="true" hidden></span>',
        '  </div>',
        f'  <figcaption class="hp-cap"><span class="hp-n">1 / {n}</span>',
        f'    <span class="hp-t">{e(first["caption"])}</span></figcaption>',
        '  <div class="hp-bar">',
        '    <button class="hp-b hp-back" type="button"',
        '      ><i data-ic="prev"></i> Back</button>',
        '    <button class="hp-b hp-play" type="button"',
        '      ><span class="hp-on" hidden><i data-ic="pause"></i> Pause</span',
        '      ><span class="hp-off"><i data-ic="play"></i> Play</span></button>',
        '    <button class="hp-b hp-next" type="button"',
        '      >Next <i data-ic="next"></i></button>',
        '  </div>',
        '  <span class="hp-say" aria-live="polite"></span>',
        '  <ol class="hp-steps" hidden>',
    ]
    for s, (w, h) in zip(steps, sizes, strict=True):
        out.append(f'    <li data-img="demos/{key}/{s["img"]}" data-w="{w}"'
                   f' data-h="{h}" data-ring="{_nums(s["ring"])}"'
                   f' data-zoom="{_nums(s.get("zoom"))}"')
        out.append(f'      data-alt="{e(s["alt"])}">{e(s["caption"])}</li>')
    out += ["  </ol>", "</figure>"]
    return "\n".join(IND + line for line in out)


def main() -> None:
    text = TRAIL.read_text("utf-8")
    keys = sorted(p.name for p in DEMOS.iterdir() if p.is_dir())

    def swap(m: re.Match) -> str:
        key, label = m.group(1), html.unescape(m.group(2))
        if key not in keys:
            raise SystemExit(f"no tools/home_demos/{key}/ for its player")
        return player(key, label)

    new, count = re.subn(
        r'^ *<figure class="hp" data-demo="([a-z]+)"\s+'
        r'aria-label="(.*?), in \d+ steps">.*?</figure>',
        swap, text, flags=re.S | re.M)
    if count != len(keys):
        raise SystemExit(f"{count} players on the page, {len(keys)} folders")
    TRAIL.write_text(new, "utf-8", newline="\n")
    print(f"wrote {count} players into {TRAIL.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
