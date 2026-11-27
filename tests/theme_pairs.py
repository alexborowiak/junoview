"""Resolve a rule's ink and face under every colour scheme.

The arithmetic behind ``test_a_theme_reaches_everything.py``. The ten
schemes in core.css are token tables; a rule is a pair of colours, each
a literal, a token or a mix of both. A pair is only as good as its worst
scheme, and both shapes of defect are a pair that does not move together:

  * a literal ink on a token face -- `.fmt-num{background:var(--chrome-
    2);color:#cdd9e3}`: the face goes white in Light and the ink stays
    the dark theme's (1.44:1), and
  * a token ink on a literal face -- `.ruler{background:#0c1822f2;color:
    var(--chrome-ink-2)}`: the face stays navy and the ink goes dark.

So every rule that paints both is resolved here in every scheme, with
the scheme's own overrides applied (``body.light X``, ``body.th-warm
X``, ``body:not(.light) X`` for the same X), and measured.

It is a model, not a browser: it does not know what a rule with no
face of its own sits on, and the opt-in browser matrix measures the page
itself. What it does know it knows for every scheme at once, in a second,
including any rule added later.
"""

from __future__ import annotations

import re

from junoview import assets

CSS_FILES = ("css/core.css", "css/app.css", "css/deck.css")

# the scheme blocks core.css defines, and the body classes each needs
SCHEMES = {
    "dark": ("body:not(.light)", ()),
    "light": ("body.light", ()),
    "ink": ("body.th-ink", ("th-ink",)),
    "paper": ("body.light.th-paper", ("th-paper",)),
    "forest": ("body.th-forest", ("th-forest",)),
    "forest-light": ("body.light.th-lforest", ("th-lforest",)),
    "forest-blue": ("body.th-forestblue", ("th-forestblue",)),
    "colourful": ("body.th-colorful", ("th-colorful",)),
    "contrast-dark": ("body.th-contrast", ("th-contrast",)),
    "warm": ("body.light.th-warm", ("th-warm",)),
    "navy": ("body.th-navy", ("th-navy",)),
    "purple": ("body.th-purple", ("th-purple",)),
    "dim": ("body.th-dim", ("th-dim",)),
    "contrast-light": ("body.light.th-lcontrast", ("th-lcontrast",)),
    # easy on the eyes, colour-blind friendly, and the times of day
    "night": ("body.th-night", ("th-night",)),
    "sage": ("body.light.th-sage", ("th-sage",)),
    "grey-paper": ("body.light.th-greypaper", ("th-greypaper",)),
    "colourblind-dark": ("body.th-cbdark", ("th-cbdark",)),
    "colourblind-light": ("body.light.th-cblight", ("th-cblight",)),
    "dawn": ("body.light.th-dawn", ("th-dawn",)),
    "day": ("body.light.th-day", ("th-day",)),
    "dusk": ("body.th-dusk", ("th-dusk",)),
}
LIGHT = {"light", "paper", "forest-light", "warm", "contrast-light",
         "sage", "grey-paper", "colourblind-light", "dawn", "day"}


def strip_comments(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def rules(css: str):
    """(selector, body) for every plain rule; nothing inside an @-block
    (print, reduced motion and the narrow layouts say nothing about a
    scheme, and keyframes are not rules)."""
    css = strip_comments(css)
    out = []
    stack: list[str] = []
    last = 0
    for m in re.finditer(r"[{}]", css):
        if m.group() == "{":
            stack.append(css[last:m.start()].strip())
            last = m.end()
        else:
            body = css[last:m.start()]
            sel = stack.pop() if stack else ""
            if sel and not sel.startswith("@") \
                    and not any(s.startswith("@") for s in stack):
                out.append((sel, body))
            last = m.end()
    return out


def decls(body: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for m in re.finditer(r"([a-z-]+)\s*:\s*([^;]+)", body):
        out[m.group(1)] = re.sub(r"\s*!important\s*$", "",
                                 m.group(2).strip())
    return out


def _vars(body: str) -> dict[str, str]:
    return {k: v.strip() for k, v in
            re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);?", body)}


def scheme_tables() -> dict[str, dict[str, str]]:
    """Every scheme's custom properties, as the cascade gives them to an
    element: :root, then the universal rule, then the scheme's base
    (dark or light), then its own block."""
    core = strip_comments(assets.load("css/core.css"))
    blocks = {sel.strip(): body for sel, body in rules(core)}
    root = _vars(blocks[":root"])
    star = {}
    for sel, body in rules(core):
        if sel.strip() == "*":
            star.update(_vars(body))
    out = {}
    for name, (sel, _cls) in SCHEMES.items():
        t = dict(root)
        t.update(star)
        base = "body.light" if name in LIGHT else "body:not(.light)"
        t.update(_vars(blocks[base]))
        t.update(_vars(blocks[sel]))
        out[name] = t
    return out


def _split_args(s: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out]


def _hex(s: str):
    s = s.strip().lstrip("#")
    if len(s) in (3, 4):
        s = "".join(c * 2 for c in s)
    r, g, b = (int(s[i:i + 2], 16) for i in (0, 2, 4))
    a = int(s[6:8], 16) / 255 if len(s) == 8 else 1.0
    return (r, g, b, a)


NAMED = {"white": (255, 255, 255, 1.0), "black": (0, 0, 0, 1.0),
         "transparent": (0, 0, 0, 0.0)}


def resolve(v: str, t: dict[str, str], depth: int = 0):
    """A colour value to (r, g, b, a), or None when it is not one this
    model can settle (currentColor, inherit, a gradient)."""
    v = v.strip()
    if depth > 12:
        return None
    if re.fullmatch(r"#[0-9a-fA-F]{3,8}", v):
        return _hex(v)
    if v in NAMED:
        return NAMED[v]
    m = re.fullmatch(r"var\((.*)\)", v, re.S)
    if m:
        a = _split_args(m.group(1))
        if a[0] in t:
            return resolve(t[a[0]], t, depth + 1)
        if len(a) > 1:
            return resolve(",".join(a[1:]), t, depth + 1)
        return None
    m = re.fullmatch(r"color-mix\(in srgb\s*,(.*)\)", v, re.S)
    if m:
        a = _split_args(m.group(1))
        if len(a) != 2:
            return None

        def part(p):
            mm = re.fullmatch(r"(.*?)\s+(\d+(?:\.\d+)?)%", p, re.S)
            return (mm.group(1), float(mm.group(2)) / 100) if mm \
                else (p, None)
        (c1, p1), (c2, p2) = part(a[0]), part(a[1])
        if p1 is None and p2 is None:
            p1 = .5
        if p1 is None:
            p1 = 1 - (p2 or 0)
        r1, r2 = resolve(c1, t, depth + 1), resolve(c2, t, depth + 1)
        if r1 is None or r2 is None:
            return None
        q2 = 1 - p1
        alpha = r1[3] * p1 + r2[3] * q2
        if alpha == 0:
            return (0, 0, 0, 0.0)
        rgb = tuple((r1[i] * r1[3] * p1 + r2[i] * r2[3] * q2) / alpha
                    for i in range(3))
        return rgb + (alpha,)
    return None


def over(fg, bg):
    a = fg[3]
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3)) + (1.0,)


def lum(c) -> float:
    f = []
    for x in c[:3]:
        x /= 255
        f.append(x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4)
    return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]


def ratio(a, b) -> float:
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def kind(v: str) -> str:
    """'tok' when the value moves with the scheme, 'lit' when it does
    not -- a mix of a token and a literal moves, so it is a token."""
    return "tok" if "var(--" in v else "lit"


_GATE = re.compile(
    r"^body((?:\.[A-Za-z0-9_-]+|:not\(\.light\))+)\s+(.*)$", re.S)


def gate(sel: str):
    """('', sel) for an ungated selector; (gate, rest) for one that only
    applies under some schemes -- body.light X, body.th-warm X..."""
    m = _GATE.match(sel)
    if not m:
        return "", sel
    return m.group(1), m.group(2).strip()


def gate_applies(g: str, scheme: str) -> bool:
    if not g:
        return True
    light = scheme in LIGHT
    cls = set(SCHEMES[scheme][1]) | ({"light"} if light else set())
    parts = re.findall(r"\.([A-Za-z0-9_-]+)|:not\(\.light\)", g)
    if ":not(.light)" in g and light:
        return False
    for p in parts:
        if p and p not in cls:
            return False
    return True


def _norm(sel: str) -> str:
    return " ".join(sel.split())


def face_of(d: dict[str, str]):
    v = d.get("background-color") or d.get("background")
    if not v or "gradient" in v or "url(" in v:
        return None
    if v.split()[0] in ("none", "inherit", "initial"):
        return None
    return v


def pairs():
    """Every selector that paints both an ink and a face, with the
    overrides the schemes give it: {selector: [(gate, decls)...]}."""
    by_sel: dict[str, list[tuple[str, dict[str, str], str]]] = {}
    for f in CSS_FILES:
        for sel, body in rules(assets.load(f)):
            d = decls(body)
            if "color" not in d and face_of(d) is None:
                continue
            for one in _split_args(sel):
                g, rest = gate(_norm(one))
                if "[data-theme-zone" in g or "[data-theme-zone" in rest:
                    continue
                by_sel.setdefault(rest, []).append((g, d, f))
    return by_sel


def effective(entries, scheme: str):
    """The ink and face a selector ends with under one scheme: the
    ungated rules in source order, then the gated ones that apply (they
    outrank: body plus a class)."""
    ink = face = None
    for g, d, _f in sorted(entries, key=lambda e: bool(e[0])):
        if not gate_applies(g, scheme):
            continue
        if "color" in d:
            ink = d["color"]
        fv = face_of(d)
        if fv is not None:
            face = fv
    return ink, face


# what lives on a slide: inside .slide the reader and chrome palette is
# pinned to the page's own (deck.css), so the app scheme does not reach it.
# The model gives it the pinned table and the page as ground.
SLIDE_SEL = re.compile(
    r"(?:^|[\s>+~(])(?:\.an-|\.mini-|\.slide(?![a-z-])|\.ttl-|"
    r"\.page-light|\.pgrid|\.jv-ink|\.cmt-pin|\.dpi-warn)")


def slide_pins() -> tuple[dict[str, str], dict[str, str]]:
    """The custom properties a .slide pins, and those a light page adds."""
    deck = assets.load("css/deck.css")
    base = light = {}
    for sel, body in rules(deck):
        s = _norm(sel)
        if s == ".slide" and "--chrome-ink" in body:
            base = _vars(body)
        elif s == ".slide.page-light" and "--paper" in body:
            light = _vars(body)
    return base, light


def context(sel: str, t: dict[str, str], pins=None):
    """(table, grounds) a selector is measured in: the scheme's, over its
    panels; or, for slide content, the slide's pinned palette over the
    page it is drawn on."""
    if not SLIDE_SEL.search(sel):
        return t, ("var(--chrome-1)", "var(--chrome-2)")
    base, light = pins or slide_pins()
    tt = dict(t)
    tt.update(base)
    if "page-light" in sel:
        tt.update(light)
        return tt, ("#ffffff",)
    return tt, ("#0b141d",)


def measure(ink: str, face: str, t: dict[str, str],
            grounds=("var(--chrome-1)", "var(--chrome-2)")):
    """The ratio of an ink on a face in one scheme, the face composited
    over the grounds it may sit on; None when either is not a colour
    this model settles."""
    fg, bg = resolve(ink, t), resolve(face, t)
    if fg is None or bg is None:
        return None
    worst = None
    for ground in grounds:
        g = resolve(ground, t)
        if g is None:
            continue
        b = over(bg, g) if bg[3] < 1 else bg
        f = over(fg, b) if fg[3] < 1 else fg
        r = ratio(f, b)
        worst = r if worst is None else min(worst, r)
    return worst
