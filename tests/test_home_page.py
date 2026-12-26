"""junoview.com's home page: a stance, a feature trail, players.

The web build's Home is the landing page: the wordmark over the doors;
then a feature trail, "For presentations" and "For Jupyter notebooks",
where each feature is a plain heading, the problem it answers, what
Junoview does, and a click-through player of real stills from the live
build; then "And much more". The app's own start screen is separate.

The trail is html/home-trail.html, which only the web build's page
carries (render/page.py home_trail). Each player's steps are written
into it (so the page needs no fetch to know them) from the steps.json
beside its stills in tools/home_demos/<key>/ by tools/home_players.py;
the two are checked against each other here.
"""

from __future__ import annotations

import html
import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets, web
from junoview.render.page import SITE_INK, home_trail, render_page
from junoview.web import build_web

ROOT = Path(__file__).resolve().parents[1]
DEMOS = ROOT / "tools" / "home_demos"
PRES = ["history", "layers", "code", "run", "move", "match", "linkedpic"]
NB = ["filters", "update", "trace", "markdown"]
# the parts for the Projects, Logbooks and Starboards doors
FOLDER = ["tree", "reuse", "refs"]
LOG = ["pages", "notes", "docx"]
STAR = ["board", "show"]
# and Notes'
NOTES = ["jot", "notein"]
ALL = PRES + NB + FOLDER + LOG + STAR + NOTES
STEP = re.compile(r"^step-(\d+)\.webp$")


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def _webp_size(path: Path) -> tuple[int, int]:
    """A WebP's width and height from its header (no Pillow in CI)."""
    b = path.read_bytes()[:30]
    assert b[:4] == b"RIFF" and b[8:12] == b"WEBP", path
    kind = b[12:16]
    if kind == b"VP8 ":
        w = int.from_bytes(b[26:28], "little") & 0x3FFF
        h = int.from_bytes(b[28:30], "little") & 0x3FFF
        return w, h
    if kind == b"VP8L":
        bits = int.from_bytes(b[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if kind == b"VP8X":
        return (int.from_bytes(b[24:27], "little") + 1,
                int.from_bytes(b[27:30], "little") + 1)
    raise AssertionError(f"{path}: unknown WebP chunk {kind!r}")


def _steps(key: str) -> list[dict]:
    return json.loads((DEMOS / key / "steps.json").read_text("utf-8"))


def _web() -> str:
    return render_page([], mode="web")


def _figures(page: str) -> dict[str, str]:
    out = {}
    for m in re.finditer(r'<figure class="hp" data-demo="([a-z]+)"', page):
        out[m.group(1)] = page[m.start():page.index("</figure>", m.start())]
    return out


def _features(page: str) -> dict[str, str]:
    out = {}
    for m in re.finditer(r'<article class="lp-feat" id="lp-([a-z]+)">',
                         page):
        out[m.group(1)] = page[m.start():page.index("</article>",
                                                    m.start())]
    return out


def _words(fragment: str) -> list[str]:
    text = html.unescape(re.sub(r"<[^>]+>", "", fragment))
    return text.split()


def _players_js() -> str:
    js = assets.app_js()
    players = js[js.index("/* ---- Home's click-through players"):]
    return players[:players.index(
        "  if(APP.mode==='app'||APP.mode==='web'){")]


def _narrow_shape(steps: list[dict], key: str) -> tuple[int, int]:
    """The frame's shape on a narrow screen: the first step's zoom, or
    the first still's."""
    z = steps[0].get("zoom")
    return (z[2], z[3]) if z else _webp_size(DEMOS / key / steps[0]["img"])


# ---- the first screen ---------------------------------------------------

def test_the_first_screen_says_what_junoview_is_in_the_owners_words():
    page = _web()
    top = page[page.index('<div class="welcome-top">'):
               page.index('<div class="welcome-more"')]
    flat = _flat(top)
    # the wordmark is the heading, once, with no two-line headline; the
    # tagline in the top right corner and "Without starting from scratch."
    # are gone; the wordmark stands alone, its full stop the
    # introduction's play button (tests/test_home_intro.py)
    order = ['<span class="lp-ver"><span class="welcome-ver" title="',
             '<h1 class="lp-logo" aria-label="junoview"><span class="lp-word"'
             '>junoview</span><button class="lp-play" id="welcome-intro"',
             'id="welcome-side-pres"', 'id="welcome-side-nb"']
    at = [flat.index(s) for s in order]
    assert at == sorted(at)
    assert 'class="lp-sub"' not in top
    # what it costs is off the first screen: one sentence under each
    # part's first line
    assert "lp-free" not in top
    more = page[page.index('<div class="welcome-more"'):]
    heads = re.findall(r'(?s)<div class="lp-part-head">(.*?)</div>', more)
    assert len(heads) == 6
    for head in heads:
        assert re.search(r'(?s)<p class="lp-lede">.*?</p>\s*<p class="lp-free">'
                         r'Free, with no sign-up, no ads and no AI features\.'
                         r'</p>\s*$', head), head
    assert "worth looking at" not in flat
    assert "starting from scratch" not in top
    assert 'class="lp-tag' not in page
    assert flat.count('<span class="lp-word">junoview</span>') == 1
    # not "No tracking": the site counts visits (Cloudflare Web Analytics)
    # (a comment may say why)
    assert "No tracking" not in re.sub(r"<!--.*?-->", "", page, flags=re.S)
    # and the one way down to the trail is a button that says so
    assert "See what Junoview does</button>" in flat
    # the version is on the first screen, in the top right corner, not in
    # the footer
    assert '<span class="lp-ver"><span class="welcome-ver" title="' in flat
    assert "lp-foot-ver" not in page


def test_the_app_wears_the_sites_home_and_a_notebook_keeps_its_own():
    # the local app's Home is the site's: the same wordmark and version,
    # the links in the same corner (the trail of stills stays the site's)
    page = render_page([], mode="app")
    at = page.index("<body", page.index("</head>"))
    body = page[at:page.index(">", at)]
    assert "jv-site" in body
    for cls in ("lp-ver", "lp-hero"):
        assert f'class="{cls}">' in page, cls
    assert re.search(r'class="lp-down"[^>]* hidden', page)
    # a rendered notebook keeps its own start screen
    page = render_page([], mode="static")
    at = page.index("<body", page.index("</head>"))
    body = page[at:page.index(">", at)]
    assert "jv-site" not in body
    for cls in ("lp-ver", "lp-hero", "lp-down"):
        assert re.search(rf'class="{cls}"[^>]* hidden', page), cls
    # every rule that restyles what that start screen already had is
    # scoped to the site's body, so none of it reaches a notebook
    css = assets.load("css/app.css")
    block = css[css.index("/* ---- The site's home page"):
                css.index("/* ---------- drag-drop hint")]
    for sel in (".welcome-id", ".welcome-top", ".welcome-links", ".wk-door",
                ".wj-new", ".welcome-jump", ".welcome-box",
                ".apptip", ".doc-toast"):
        for m in re.finditer(r"([^{}]*)\{", block):
            for one in m.group(1).split(","):
                one = one.split("*/")[-1].strip()
                if sel in one:
                    assert one.startswith("body.jv-site"), one
    page = _web()
    assert '<body class="files-top welcoming jv-site">' in page


def test_the_trail_ships_in_the_web_build_alone():
    """The trail (ten players, their alt text and junoview.com's copy,
    ~32 KB) is not in every rendered notebook and every app start. Only
    the web build's page carries it."""
    trail = home_trail()
    # (its comments are notes for whoever edits it, not page weight)
    assert trail.lstrip().startswith('<div class="welcome-more">')
    assert "<!--" not in trail
    for mode in ("app", "static"):
        page = render_page([], mode=mode)
        for mark in ('class="welcome-more"', 'class="lp-feat"',
                     'class="hp-steps"', "data-demo="):
            assert mark not in page, (mode, mark)
    web_page = _web()
    assert trail in web_page
    # page.html holds the field, not the markup
    tpl = assets.page_template()
    assert "{welcome_more}" in tpl and "lp-feat" not in tpl
    # its fields are the Support link's address and the free line
    assert "ko-fi.com/junoview" in trail and "{" not in trail


def test_the_site_has_a_dark_and_a_light_look_of_its_own():
    css = assets.load("css/app.css")
    dark = re.search(r"body\.jv-site \.welcome\{([^}]*)\}", css).group(1)
    light = re.search(r"body\.jv-site\.light \.welcome\{([^}]*)\}",
                      css).group(1)
    # white paper in light, warm ink in dark (not the app's navy), and the
    # logo's amber in both
    assert "--lp-paper:#f4f5f5" in light and "--lp-card:#ffffff" in light
    assert "--lp-paper:#15130f" in dark and "--lp-hi:#ef9f27" in dark
    # system fonts only: no web font is fetched for the page
    assert "--lp-head:-apple-system,BlinkMacSystemFont,'Segoe UI'" in dark
    assert "@font-face" not in css and "fonts.googleapis" not in _web()
    # the window's right edge and the browser's own bar wear the page's
    # colours too: no gutter beside #welcome's scrollbar, a scrollbar in
    # the page's scheme, the body behind it the page's paper, and the
    # site's ink for theme-color and the manifest
    assert "color-scheme:dark;scrollbar-color:var(--lp-line) " \
        "var(--lp-paper);" in dark
    assert "color-scheme:light;" in light
    assert "html.jv-home{scrollbar-gutter:auto;}" in css
    assert '<html lang="en" class="jv-home">' in _web()
    assert "de.classList.toggle('jv-home',onSite);" in assets.app_js()
    for mode in ("app", "static"):
        assert "jv-home" not in render_page([], mode=mode).split(">")[1]
    assert "body.jv-site.welcoming{background:#15130f;}" in css
    assert "body.jv-site.welcoming.light{background:#f4f5f5;}" in css
    assert SITE_INK == "#15130f"
    assert f'<meta name="theme-color" content="{SITE_INK}">' in _web()
    loader = assets.web_loader()
    assert f'<meta name="theme-color" content="{SITE_INK}">' in loader
    assert "#0a141d" not in loader


# ---- the players ----------------------------------------------------------

def test_the_trail_is_the_features_the_owner_chose_in_order():
    page = _web()
    figs = list(_figures(page))
    assert figs == ALL
    pres = page.index('id="lp-h-pres">For presentations</h2>')
    nb = page.index('id="lp-h-nb">For Jupyter notebooks</h2>')
    assert pres < page.index('data-demo="history"') < nb \
        < page.index('data-demo="filters"')
    # the presentations part opens with a one-line description of the
    # editor
    assert ("A modern presentation editor that fills the gaps the others "
            "leave. Made for today&rsquo;s professionals, with everything "
            "you need and nothing held back.") in page
    # every folder of stills has its player and every player its folder
    assert sorted(p.name for p in DEMOS.iterdir() if p.is_dir()) \
        == sorted(figs)
    # Projects, Logbooks and Starboards each have a part of their own,
    # each hidden until its door is pressed, its features under it
    for side, h2, keys in (("folder", "For projects", FOLDER),
                           ("log", "For logbooks", LOG),
                           ("star", "For starboards", STAR),
                           ("notes", "For notes", NOTES)):
        head = page.index(f'<section class="lp-part" data-side="{side}" '
                          f'aria-labelledby="lp-h-{side}" hidden>')
        at = [page.index(f'data-demo="{k}"') for k in keys]
        assert head < page.index(f'id="lp-h-{side}">{h2}</h2>') < at[0]
        end = page.index("</section>", head)
        assert at == sorted(at) and at[-1] < end, side


def test_every_door_has_a_part_and_shows_its_own():
    """Every door on Home has a part of the same data-side, and pressing a
    door shows that part; a first visit, no door pressed, still gets the
    presentations part."""
    doors = re.findall(r'class="wk-door" id="welcome-side-([a-z]+)" '
                       r'type="button"\s+data-side="([a-z]+)"',
                       assets.page_template())
    assert [d for d, s in doors if d != s] == []
    # All is every kind at once, and shows the presentations part
    doors = [(d, s) for d, s in doors if s != "all"]
    parts = re.findall(r'<section class="lp-part" data-side="([a-z]+)"',
                       home_trail())
    assert sorted(parts) == sorted(s for _d, s in doors)
    sync = assets.app_js()
    sync = sync[sync.index("  function syncHomeSide(){"):]
    sync = sync[:sync.index("\n  }\n")]
    assert ("var partSide=parts.some(function(part){\n"
            "      return part.getAttribute('data-side')===s;})?s:'pres';"
            ) in sync
    assert ("part.hidden=part.getAttribute('data-side')!==partSide;"
            in sync)
    assert "s==='nb'?'nb':'pres'" not in sync


#: the words a caption or an alt text may not lean on without its noun
#: (captions name the thing, not a pronoun)...
PRONOUN = re.compile(r"\b(it|its|them|this one|here|all)\b", re.I)
#: ...except inside the app's own labels, which a caption that says how
#: has to quote as the app writes them (deck/46-history.js; a project's
#: All images, deck/57w-projects.js)
APP_WORDS = re.compile(r"Put it back|Branch from here|you are here|"
                       r"All images")

#: how a caption starts when it says what to do. A caption must say how,
#: naming the buttons used, not just what is going on.
HOW = re.compile(r"^(?:(?:Click|Double-click|Pick|Select|Duplicate|Go to|"
                 r"Scroll|Start|Redraw|After|Paste)\b|On the \w+ tab,|"
                 r"On slide \d|\w+ tab:)")


@pytest.mark.parametrize("key", ALL)
def test_a_players_steps_json_is_well_formed(key):
    steps = _steps(key)
    assert 3 <= len(steps) <= 8, key
    names = sorted(p.name for p in (DEMOS / key).iterdir())
    assert names == sorted({s["img"] for s in steps} | {"steps.json"})
    narrow = _narrow_shape(steps, key)
    for i, s in enumerate(steps, 1):
        assert set(s) == {"img", "caption", "alt", "ring", "zoom"}, s
        # a step's own still, or an earlier step's (the same view again,
        # with only the ring moved: no second copy of the same picture)
        assert s["img"] == f"step-{i}.webp" \
            or s["img"] in [t["img"] for t in steps[:i - 1]], s["img"]
        w, h = _webp_size(DEMOS / key / s["img"])
        assert 0 < w <= 1600 and h > 0, s["img"]
        # a caption is read alone under the still: short, and a sentence a
        # stranger can follow
        cap = s["caption"]
        assert 10 <= len(cap) < 60, cap
        assert not PRONOUN.search(APP_WORDS.sub("", cap)), cap
        # every still says what is in it, in more than its caption does
        assert len(s["alt"]) >= 30 and s["alt"] != cap, s["alt"]
        assert not PRONOUN.search(APP_WORDS.sub("", s["alt"])), s["alt"]
        ring, zoom = s["ring"], s["zoom"]
        if ring is not None:
            assert len(ring) == 4 and all(isinstance(v, int) for v in ring)
            x, y, rw, rh = ring
            assert x >= 0 and y >= 0 and rw > 0 and rh > 0, ring
            assert x + rw <= w and y + rh <= h, (s["img"], ring, w, h)
        if zoom is not None:
            # the part a narrow screen shows: the narrow frame's shape, its
            # middle on the still, and the whole ring in it
            assert len(zoom) == 4 and all(isinstance(v, int) for v in zoom)
            zx, zy, zw, zh = zoom
            assert zw > 0 and zh > 0 and zw < w, zoom
            assert abs(zw / zh - narrow[0] / narrow[1]) < 0.01 * zw / zh, \
                (key, i, zoom, narrow)
            assert 0 <= zx + zw / 2 <= w and 0 <= zy + zh / 2 <= h, zoom
            if ring:
                assert zx <= ring[0] and ring[0] + ring[2] <= zx + zw \
                    and zy <= ring[1] and ring[1] + ring[3] <= zy + zh, \
                    (key, i, ring, zoom)


@pytest.mark.parametrize("key", ALL)
def test_every_step_caption_says_how(key):
    """Every step but the last says what to do to get there (the tab, the
    button and the click, in order; see HOW), and the last may show what
    came of it. A caption that only says what is going on ("Code Off: no
    code") does not tell the reader how."""
    steps = _steps(key)
    for s in steps[:-1]:
        assert HOW.match(s["caption"]), (key, s["caption"])


@pytest.mark.parametrize("key", ALL)
def test_a_player_on_the_page_is_its_steps_json(key):
    fig = _figures(_web())[key]
    steps = _steps(key)
    sizes = [_webp_size(DEMOS / key / s["img"]) for s in steps]
    lis = re.findall(
        r'<li data-img="([^"]+)" data-w="(\d+)" data-h="(\d+)" '
        r'data-ring="([^"]*)" data-zoom="([^"]*)"\s+data-alt="([^"]*)">'
        r'([^<]*)</li>', fig)
    assert len(lis) == len(steps), key

    def nums(v):
        return ",".join(map(str, v)) if v else ""

    for (img, w, h, ring, zoom, alt, cap), s, (sw, sh) in zip(
            lis, steps, sizes, strict=True):
        assert img == f"demos/{key}/{s['img']}"
        assert (int(w), int(h)) == (sw, sh)
        assert ring == nums(s["ring"])
        assert zoom == nums(s["zoom"])
        assert html.unescape(alt) == s["alt"]
        assert html.unescape(cap) == s["caption"]
    n, (w0, h0) = len(steps), sizes[0]
    # the frame is shaped like the first still, which is the one waiting,
    # and on a narrow screen like the first step's zoom (app.css)
    shape = f"--ar:{w0}/{h0}"
    if steps[0]["zoom"]:
        shape += f";--ar-n:{steps[0]['zoom'][2]}/{steps[0]['zoom'][3]}"
    assert f'<div class="hp-frame" style="{shape}">' in fig
    first = re.search(r'<img class="hp-img" data-src="([^"]+)"\s+width="'
                      r'(\d+)" height="(\d+)" decoding="async"\s+alt="([^"]*)"',
                      fig)
    assert first, key
    assert first.group(1) == f"demos/{key}/step-1.webp"
    assert (int(first.group(2)), int(first.group(3))) == (w0, h0)
    assert html.unescape(first.group(4)) == steps[0]["alt"]
    assert f'<span class="hp-n">1 / {n}</span>' in fig
    assert f'in {n} steps">' in fig
    assert html.unescape(steps[0]["caption"]) in html.unescape(fig)
    # a step the reader takes is read out from a region live from the
    # start (one made live only as its words changed was never read)
    assert '<span class="hp-say" aria-live="polite"></span>' in fig


def test_the_markup_is_what_the_tool_writes():
    """tools/home_players.py is how a caption or a ring changes: what it
    would write is what the page has."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "home_players", ROOT / "tools" / "home_players.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    trail = assets.home_trail_html()
    for key in ALL:
        label = re.search(rf'data-demo="{key}"\s+aria-label="(.*?), in \d+ '
                          r'steps">', trail).group(1)
        assert mod.player(key, html.unescape(label)) in trail, key


def test_no_still_is_fetched_until_its_player_nears_the_screen():
    page = _web()
    # no still has a src in the markup: each waits in data-src / data-img
    assert not re.search(r'\ssrc="demos/', page)
    assert page.count('<img class="hp-img" data-src="demos/') \
        == len(ALL)
    css = assets.load("css/app.css")
    assert ".hp-img:not([src]){visibility:hidden;}" in css
    players = _players_js()
    # a player draws (and so fetches) only once it is near the screen,
    # near #welcome's box, which is what scrolls on Home: with the window
    # as the root the 300 px margin would never apply
    assert "if(!near) return;" in players
    assert "var root=$('#welcome');" in players
    assert "},{root:root,rootMargin:'300px 0px'});" in players
    # ...and only where the build said the stills are (web.demos)
    assert "if(APP.mode!=='web'||!(APP.web&&APP.web.demos))" \
        "{figs.forEach(none);return;}" in players


def test_a_late_load_never_shows_under_another_steps_caption():
    """Next then Back before the next still has loaded must not leave
    step 2's picture under step 1's counter and caption; the early return
    for a still already up must not keep the old `want`."""
    players = _players_js()
    draw = players[players.index("function draw(){"):
                   players.index("function show(k,said){")]
    assert draw.index("want=s.img;") \
        < draw.index("if(img.getAttribute('src')===s.img)")
    assert "if(want!==s.img||steps[i]!==s) return;" in draw


def test_the_players_buttons_are_words_and_icons():
    for key, fig in _figures(_web()).items():
        bar = fig[fig.index('<div class="hp-bar">'):fig.index("</div>",
                                                    fig.index("hp-bar"))]
        for word in ("Back", "Play", "Pause", "Next"):
            assert re.search(rf'<svg class="bic"[^>]*>.*?</svg> {word}|'
                             rf'{word} <svg class="bic"', bar), (key, word)
        assert bar.count('type="button"') == 3, key


def test_the_player_autoplays_only_where_it_may():
    players = _players_js()
    # never under reduced motion; not once the reader pressed anything;
    # not while the pointer or the focus is on it; only while on screen
    assert "matchMedia('(prefers-reduced-motion: reduce)')" in players
    assert ("return mode==='auto'&&!still.matches&&!lean&&seen"
            "&&!document.hidden;") in players
    assert "if(mode==='play') return inView;" in players
    assert "return playing()&&!over&&!inside;" in players
    assert "function take(k){mode='stop';" in players
    # Play toggles what the button says: it must not say Pause while
    # nothing can play
    assert "mode=playing()?'stop':'play';" in players
    # "most of it on screen": 60% of the player, or of the screen for a
    # player taller than the screen (a 714 px player in a 390 px window
    # never played)
    assert "&&e.intersectionRect.height>=0.6*Math.min(h,rh)-1);" in players
    # Left and Right step it while it has the focus
    assert "e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0" in players
    css = assets.load("css/app.css")
    assert "@media (prefers-reduced-motion:reduce){.hp-ring{transition:" \
        "none;}}" in css


def _run(fns: list[str], expr: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = "\n".join(lift_fn(assets.app_js(), f) for f in fns)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "ring.js"
        p.write_text(src + "\nconsole.log(JSON.stringify(" + expr + "));\n",
                     encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


FNS = ["hpFit", "hpPc", "hpImgBox", "hpRingBox", "hpRingCss"]


def _ring(cases: list[list]) -> list:
    return _run(FNS, json.dumps(cases)
                + ".map(function(c){return hpRingBox.apply(null,c);})")


def test_a_ring_is_placed_in_percent_of_the_frame():
    got = _ring([
        # a still the frame's own shape: the ring's share of the still
        [[400, 100, 800, 200], 1600, 800, 1600, 800],
        # a still half as tall in a frame shaped like a taller first
        # still: drawn `contain`, so letterboxed top and bottom
        [[0, 0, 1600, 400], 1600, 400, 1600, 800],
        # a still narrower than the frame: pillarboxed left and right
        [[0, 0, 800, 800], 800, 800, 1600, 800],
        # a ring running off the still is cut to its edges
        [[1500, 700, 300, 300], 1600, 800, 1600, 800],
        # nothing to ring
        [None, 1600, 800, 1600, 800],
        [[2000, 0, 10, 10], 1600, 800, 1600, 800],
        [[0, 0, 10], 1600, 800, 1600, 800],
        [[0, 0, 10, 10], 0, 800, 1600, 800],
    ])
    assert got[0] == {"left": 25, "top": 12.5, "width": 50, "height": 25}
    assert got[1] == {"left": 0, "top": 25, "width": 100, "height": 50}
    assert got[2] == {"left": 25, "top": 0, "width": 50, "height": 100}
    assert got[3] == {"left": 93.75, "top": 87.5, "width": 6.25,
                      "height": 12.5}
    assert got[4:] == [None, None, None, None]


def test_a_narrow_screen_shows_the_part_round_the_ring():
    """At 390 px a 1600 px still is drawn 357 px wide and its interface
    text is ~3 px. A step's zoom is the part of the still a narrow screen
    shows, fitted to the frame and kept on the still."""
    got = _run(FNS, json.dumps([
        # a 400x300 zoom in the middle of a 1600x800 still, 4:3 frame:
        # the still is drawn 4x the frame's width, the zoom fills it
        [[600, 250, 400, 300], 1600, 800, 400, 300],
        # a zoom at the still's left edge stays there
        [[0, 0, 400, 300], 1600, 800, 400, 300],
        # a zoom pushed off the right edge is moved back onto the still
        [[1400, 0, 400, 300], 1600, 800, 400, 300],
        # no zoom: the whole still, `contain`, as on a wide screen
        [None, 1600, 800, 1600, 800],
    ]) + ".map(function(c){return hpImgBox.apply(null,c);})")
    assert got[0] == {"left": -150, "top": -83.33, "width": 400,
                      "height": 266.67}
    assert got[1] == {"left": 0, "top": 0, "width": 400, "height": 266.67}
    assert got[2] == {"left": -300, "top": 0, "width": 400,
                      "height": 266.67}
    assert got[3] == {"left": 0, "top": 0, "width": 100, "height": 100}
    rings = _ring([
        # the ring follows the still into the zoom
        [[700, 300, 200, 150], 1600, 800, 400, 300, [600, 250, 400, 300]],
        # a ring outside the zoom is not drawn
        [[0, 0, 100, 100], 1600, 800, 400, 300, [600, 250, 400, 300]],
    ])
    assert rings[0] == {"left": 25, "top": 16.67, "width": 50,
                        "height": 50}
    assert rings[1] is None


def test_a_ring_is_never_cut_off_by_the_frame():
    """The ring is a 3 px outline drawn inside its box, and the frame
    (overflow:hidden) would cut off any side within 6 px of the edge. So
    the box is 6 px out from what it rings and never nearer the frame's
    edge than 3 px."""
    got = _run(FNS, "[hpRingCss({left:0,top:10,width:50,height:90}),"
                    "hpRingCss({left:25,top:12.5,width:50,height:25})]")
    assert got[0] == {"left": "max(3px, calc(0% - 6px))",
                      "top": "max(3px, calc(10% - 6px))",
                      "right": "max(3px, calc(50% - 6px))",
                      "bottom": "max(3px, calc(0% - 6px))"}
    assert got[1]["right"] == "max(3px, calc(25% - 6px))"
    css = assets.load("css/app.css")
    ring = re.search(r"\.hp-ring\{([^}]*)\}", css).group(1)
    assert "outline" not in ring
    assert "box-shadow:inset 0 0 0 3px var(--lp-hi)," in ring
    # every ring of every player, at the frame widths the page has (607
    # px at 1280, 357 px at 390), wide and narrow: the box in px, as the
    # CSS works it out, keeps 3 px clear of every edge and still holds
    # what it rings
    cases = []
    for key in ALL:
        steps = _steps(key)
        w0, h0 = _webp_size(DEMOS / key / steps[0]["img"])
        nw, nh = _narrow_shape(steps, key)
        for s in steps:
            if not s["ring"]:
                continue
            w, h = _webp_size(DEMOS / key / s["img"])
            cases.append([key, s["ring"], w, h, 607, 607 * h0 / w0, None])
            cases.append([key, s["ring"], w, h, 357, 357 * nh / nw,
                          s["zoom"]])
    boxes = _run(FNS, json.dumps(cases) + ".map(function(c){"
                 "return hpRingBox(c[1],c[2],c[3],c[4],c[5],c[6]);})")
    for (key, *_r, fw, fh, _z), b in zip(cases, boxes, strict=True):
        assert b, key
        left = max(3, b["left"] / 100 * fw - 6)
        top = max(3, b["top"] / 100 * fh - 6)
        right = max(3, (100 - b["left"] - b["width"]) / 100 * fw - 6)
        bottom = max(3, (100 - b["top"] - b["height"]) / 100 * fh - 6)
        assert min(left, top, right, bottom) >= 3, key
        assert left + right < fw - 8 and top + bottom < fh - 8, (key, b)


@pytest.mark.parametrize("key", ALL)
def test_no_player_is_a_thin_strip_beside_its_copy(key):
    """No player is a thin strip beside its copy: at 1280 the code player
    must not be much shorter than the copy beside it and the players round
    it (258 to 505 px). Every frame is at least 250 px tall at 607 wide."""
    steps = _steps(key)
    w0, h0 = _webp_size(DEMOS / key / steps[0]["img"])
    assert 607 * h0 / w0 >= 250, (key, w0, h0, round(607 * h0 / w0))


#: The code stills (tools/home_demos/code) are a 908 CSS px wide crop of
#: the editor at 152%, captured at 2x and resized to 1600: 1600/908 still
#: px a CSS px. The ribbon's labels and the Text tab's Code text tile read
#: 11 px there, the code 19.64 px (computed styles), so in the still's
#: own pixels:
CODE_STILL_LABEL = 11 * 1600 / 908
CODE_STILL_CODE = 19.64 * 1600 / 908


def test_the_code_player_reads_on_a_phone():
    """At 390 px the code player must not draw its whole 1600 x 515 still
    356 px wide, where the code is ~7.5 px and the control each caption
    names (Language, Code colours, Text > Code text) ~4.5 px. Every step
    has a phone view (its `zoom`) holding the ring and the code, drawn 357
    px wide there: the named control's label at least 8 px, the code at
    least 11 px. The steps that ring the ribbon menus share one view, so
    the phone does not jump between them."""
    steps = _steps("code")
    for i, s in enumerate(steps, 1):
        zoom = s["zoom"]
        assert zoom, (i, "no phone view: the whole still at 357 px")
        scale = 357 / zoom[2]
        assert CODE_STILL_CODE * scale >= 11, (i, CODE_STILL_CODE * scale)
        if i < len(steps):      # every step but the last names a control
            assert CODE_STILL_LABEL * scale >= 8, \
                (i, CODE_STILL_LABEL * scale)
    assert len({tuple(s["zoom"]) for s in steps[1:6]}) == 1, \
        [s["zoom"] for s in steps[1:6]]
    # the phone frame is the views' shape: not a strip there either
    nw, nh = _narrow_shape(steps, "code")
    assert 357 * nh / nw >= 200, (nw, nh)


def test_a_code_ring_never_lands_on_the_word_beside_what_it_rings():
    """Step 1's ring is the Code tile's own box, and the tile sits ~6
    still px from Markdown, so the ring's line (app.js hpRingCss: 3 px
    wide, 3-6 frame px out from its box) must not cover the n of
    Markdown. Each ring's left and right lines, at the frame widths the
    page draws (458-658 px in two columns, up to 850 in one, 287-727 over
    a phone view), land on no word: no light pixel (the editor is dark)
    under them, between the ring's top and bottom. Pixels need Pillow,
    which CI does not have."""
    image = pytest.importorskip("PIL.Image")
    bad = []
    for i, s in enumerate(_steps("code"), 1):
        im = image.open(DEMOS / "code" / s["img"]).convert("L")
        x, y, w, h = s["ring"]
        scales = [f / im.width for f in (458, 607, 658, 850)] \
            + [f / s["zoom"][2] for f in (287, 357, 727)]
        for sc in scales:
            for side, x0, x1 in (("left", x - 6 / sc, x - 3 / sc),
                                 ("right", x + w + 3 / sc, x + w + 6 / sc)):
                lit = sum(im.getpixel((c, r)) > 150
                          for c in range(round(x0), round(x1) + 1)
                          for r in range(y, y + h))
                if lit:
                    bad.append((i, side, round(sc, 3), lit))
    assert not bad, bad


# ---- the build ------------------------------------------------------------

def test_the_build_copies_the_stills_and_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(web, "find_gifs", lambda: None)
    out = tmp_path / "site"
    out.mkdir()
    # a previous build's still that is no longer in the set goes; a file
    # that is not a player's is left alone
    (out / "demos" / "gone").mkdir(parents=True)
    (out / "demos" / "gone" / "step-1.webp").write_bytes(b"old")
    (out / "demos" / "notes.txt").write_text("not ours")
    build_web(out)
    for key in ALL:
        names = sorted(p.name for p in (out / "demos" / key).iterdir())
        assert names == sorted(p.name for p in (DEMOS / key).iterdir())
        for p in (DEMOS / key).iterdir():
            assert (out / "demos" / key / p.name).read_bytes() \
                == p.read_bytes()
    assert not (out / "demos" / "gone" / "step-1.webp").exists()
    assert (out / "demos" / "notes.txt").read_text() == "not ours"
    idx = (out / "index.html").read_text(encoding="utf-8")
    data = json.loads(re.search(
        r'<script type="application/json" id="app-data">(.*?)</script>',
        idx, re.S).group(1))
    assert data["web"]["demos"] == 1
    man = json.loads((out / "manifest.webmanifest").read_text("utf-8"))
    assert man["background_color"] == man["theme_color"] == SITE_INK


def test_the_stills_are_kept_small():
    total = sum(p.stat().st_size for p in DEMOS.rglob("*") if p.is_file())
    assert total < 4 * 1024 * 1024, total


def test_the_stills_are_not_in_the_package():
    """Like the GIFs: junoview.zip, which every visitor downloads to run
    Python, is built from src/, and the stills live outside it."""
    assert not (ROOT / "src" / "junoview" / "assets" / "demos").exists()
    assert web.find_home_demos() == DEMOS


# ---- the words --------------------------------------------------------------

BANNED = ("open source", "open-source", "powerpoint", "provenance",
          "lineage", " dag ", "reactive", "kernel", "seamless",
          "revolutionary", "supercharge", "effortless", "game-changer",
          "blazing", "powerful")


def test_each_feature_is_a_plain_heading_and_two_short_paragraphs():
    feats = _features(_web())
    assert list(feats) == ALL
    for key, art in feats.items():
        h3 = re.search(r'<h3 class="lp-h3">(.*?)</h3>', art, re.S).group(1)
        assert 3 <= len(_words(h3)) <= 6, h3
        paras = re.findall(r"<p>(.*?)</p>", art, re.S)
        assert len(paras) == 2, key
        for p in paras:
            assert 15 <= len(_words(p)) <= 35, (key, len(_words(p)), p)
        flat = " " + html.unescape(_flat(re.sub(r"<[^>]+>", "", art))
                                   ).lower() + " "
        for word in BANNED:
            assert word not in flat, (key, word)


#: every tab-and-button path the page names ("Home › History", "On the
#: Text tab, click Markdown"), and the deck control that wears that label
#: on that tab -- read from deck.html, so a renamed or moved button fails
#: here before the page tells a stranger to click something that is gone
RIBBON = {
    ("Home", "History"): "hm-history", ("Home", "Checkpoint"): "hm-check",
    ("Home", "Update"): "hm-update",
    ("Object", "Bring to front"): "fmt-front",
    ("Object", "Refresh from file"): "fmt-imgrefresh",
    ("Object", "Clone"): "fmt-cmp-add",
    ("Text", "Code text"): "dc-code", ("Text", "Markdown"): "dc-md",
    ("Text", "Equation"): "dc-maths",
    ("References", "All references"): "lb-refs-tab",
    ("Insert", "Image"): "et-image",
    # code that runs is an object of its own
    ("Insert", "Runnable code"): "et-runcode", ("Design", "Match slide"): "hm-match",
    ("Present", "Presenter view"): "pr-presenter",
    ("Present", "Narrate"): "pr-narrate",
    ("View", "Split by size"): "pz-split",   # Sections are on View
    # the Code tab: a menu named by the caption beside it
    ("Code", "Language"): "cb-langwrap",
    ("Code", "Theme"): "cb-themewrap",
    # running a code box, and running it in the show
    ("Code", "Run as animation"): "cb-runclick",
    ("Code", "Edit during presentation"): "cb-live",
    ("Code", "Run"): "cb-run",
    # a group that folds into one button named by its label
    ("Design", "Page size"): None, ("Present", "Slide transition"): None,
    # a project's picture, and a starboard's Board group
    ("Insert", "Project image"): "et-pimage",
    ("Insert", "From notes"): "et-notes",
    ("Home", "See everything"): "sb-fit",
    ("Home", "Set starting point"): "sb-start-set",
    ("Home", "Starting point"): "sb-start-go",
}

#: the buttons the Logbooks part names, on the tab a logbook shows them
#: on: Word's ribbon (deck/57g-kinds.js). KIND_TABS moves some groups to
#: another tab
LOGBOOK = {
    ("Insert", "Project image"): "et-pimage",
    ("Insert", "Table"): "lb-tbl",
    ("References", "Insert footnote"): "lb-fn",
    ("References", "Insert citation"): "lb-cite",
    ("References", "Cross-reference"): "lb-ref",
    ("References", "Bibliography"): "lb-bib",
    ("Home", "Title"): "lb-st-title", ("Home", "Heading 1"): "lb-st-h1",
}
NAMED = {**RIBBON, **LOGBOOK}


def _logbook_tab_label(deck: str, at: int) -> str:
    """The tab a logbook shows the control at `at` on."""
    kinds = assets.load("js/deck/57g-kinds.js")
    moves = re.findall(r"\['\.([a-z-]+)','([a-z]+)'\]",
                       kinds[kinds.index("var KIND_TABS="):
                             kinds.index("var KIND_LABELS=")])
    labels = dict(re.findall(r"([a-z]+):'([A-Za-z]+)'", kinds[
        kinds.index("var KIND_LABELS={logbook:"):].split(";")[0]))
    cls, tab = re.findall(r'class="rbn-grp([^"]*)" data-tab="([a-z]+)"',
                          deck[:at])[-1]
    for grp, to in moves:
        if grp in cls.split():
            tab = to
    return labels.get(tab) or re.search(
        rf'id="rbn-tab-{tab}"[^>]*>([^<]+)</button>', deck).group(1).strip()


def _tab_label(deck: str, at: int) -> str:
    tab = re.findall(r'class="rbn-grp[^"]*" data-tab="([a-z]+)"',
                     deck[:at])[-1]
    return re.search(rf'id="rbn-tab-{tab}"[^>]*>([^<]+)</button>',
                     deck).group(1).strip()


def test_every_button_the_page_names_is_on_that_tab():
    deck = assets.deck_html()
    for (tab, label), cid in RIBBON.items():
        if cid is None:
            at = deck.index(f'<span class="rbn-lab">{label}</span>')
        else:
            at = deck.index(f'id="{cid}"')
            inner = deck[at:deck.index("</button>", at)].split(">", 1)[1]
            words = html.unescape(re.sub(r"<[^>]+>", " ", inner))
            assert label in _flat(words), (cid, words)
        assert _tab_label(deck, at) == tab, (tab, label)
    for (tab, label), cid in LOGBOOK.items():
        if cid.startswith("lb-st-"):
            at = deck.index(f'class="dbtn rbn-sm lb-st" data-st="{cid[6:]}"')
        else:
            at = deck.index(f'id="{cid}"')
        inner = deck[at:deck.index("</button>", at)].split(">", 1)[1]
        words = html.unescape(re.sub(r"<[^>]+>", " ", inner))
        assert label in _flat(words), (cid, words)
        assert _logbook_tab_label(deck, at) == tab, (tab, label)
    # what the page writes as Tab › Button, or On the Tab tab, click
    # Button, is a pair above (or Info › Reload, the notebook's own)
    text = html.unescape(_flat(re.sub(r"<[^>]+>", " ", home_trail())))
    named = set()
    for m in re.finditer(r"\b(Home|Insert|Object|Text|Design|Present|"
                         r"Parts|Code|Style|Info|References) › "
                         r"(?=(.{1,40}))", text):
        hits = [lb for (t, lb) in NAMED if t == m.group(1)
                and m.group(2).startswith(lb)]
        if m.group(1) == "Info":
            hits = ["Reload"] if m.group(2).startswith("Reload") else []
        assert hits, m.group(0)[:60]
        named.add(m.group(1))
    for m in re.finditer(r"\b(?:On the (\w+) tab, click|(\w+) tab: click) "
                         r"(?=(.{1,40}))", text):
        tab, rest = m.group(1) or m.group(2), m.group(3)
        if tab == "Filters":
            continue
        assert [lb for (t, lb) in NAMED if t == tab
                and rest.startswith(lb)], m.group(0)[:60]
    # ...and a choice picked in a menu ("Code tab: pick R in Language"):
    # the menu is on that tab, and on the Code tab the choice is one of
    # its languages or code colours as deck/53b-code-box.js names them
    code_box = assets.load("js/deck/53b-code-box.js")
    picks = list(re.finditer(r"\b(?:On the (\w+) tab, pick|(\w+) tab: pick) "
                             r"(.{1,20}?) in (?=(.{1,40}))", text))
    assert picks
    for m in picks:
        tab, item, rest = m.group(1) or m.group(2), m.group(3), m.group(4)
        assert [lb for (t, lb) in NAMED if t == tab
                and rest.startswith(lb)], m.group(0)[:60]
        if tab == "Code":
            assert f"name:'{item}'" in code_box, item
    assert named >= {"Home", "Object", "Text", "Insert", "Design",
                     "Present", "Info"}
    # the notebook's own: Info, then Reload in the panel it opens (a
    # re-run is read back into the same tab, so the page names them)
    shell = assets.load("html/shell.html")
    assert re.search(r'rf-info".*?</i>Info\s', shell, re.S)
    assert re.search(r'rf-reload".*?</i>Reload</button>', shell, re.S)
    # the Filters tab's buttons and the words they cycle through
    page, js = assets.page_template(), assets.app_js()
    assert '><span class="abt-doc">Filters</span>' in page
    for tid, word in (("tv-code", "Code"), ("tv-output", "Output"),
                      ("tv-markdown", "Markdown"), ("tv-plots", "Plots")):
        assert f"setTvBtn('{tid}','{word}'" in js, tid
    assert "var CODE_LABEL={visible:'On',collapsed:'Fold',hidden:'Off'," in js
    # and the buttons inside panels and dialogs, as each one is written
    hist = assets.load("js/deck/46-history.js")
    for words in ("' Branch from here'", "' Put it back'",
                  "['pic','Pictures'", "['slide','By slide'"):
        assert words in hist, words
    imgs = assets.load("js/deck/45-images.js")
    assert "['The whole presentation',false," in imgs
    arr = assets.load("js/deck/35-arranging.js")
    assert re.search(r"' Use '\+\(rows\.length===1\s*\?'new version'", arr)
    assert '<button class="dbtn primary" id="md-ok">Insert</button>' in deck
    assert '<span class="btxt">Create slides</span>' in page
    assert re.search(r"<span\s*>Move</span>",
                     deck[deck.index('id="trans-move"'):][:600])
    assert "><span>Clone</span></button>" in deck
    assert "Take the layout of" in assets.load(
        "js/deck/40-captions-and-components.js")


def test_each_feature_says_how_in_its_paragraph():
    """The second paragraph of every feature names the click that does
    what the first paragraph wishes for."""
    for key, art in _features(_web()).items():
        how = re.findall(r"<p>(.*?)</p>", art, re.S)[1]
        assert re.search(r"\bclick\b", how, re.I), (key, how)


def test_the_words_match_what_the_editor_does():
    """The checked facts: figures refresh when you press Update, never by
    themselves; a linked picture refreshes from Object; Trace stays inside
    one notebook."""
    feats = {k: _flat(v) for k, v in _features(_web()).items()}
    up = feats["update"]
    assert "<b>Home &rsaquo; Update</b>" in up
    # a re-run is read again in the same tab, on the web as in the app:
    # Info > Reload, never closing the tab and opening the file again
    assert "click <b>Info &rsaquo; Reload</b> in the notebook" in up
    assert "reopen" not in up and "close the" not in up
    said = re.sub(r"<[^>]+>", " ", up).lower()
    for never in ("automatic", "by themselves", "by itself", "instantly",
                  "live"):
        assert never not in said, never
    lp = feats["linkedpic"]
    assert "<b>Object &rsaquo; Refresh from file</b>" in lp
    assert "(on the web, Chrome and Edge only)" in lp
    # Refresh from file reads the selected pictures on the slide you are
    # on (deck/45-images.js #fmt-imgrefresh), so the problem it answers is
    # one picture, not a hunt through every slide
    assert "every slide" not in lp
    assert "27 languages" in feats["code"]
    assert "13 colour themes" in feats["code"]
    assert "<b>Text &rsaquo; Code text</b>" in feats["code"]
    # the box goes where you click, or as wide as you drag; the language
    # is on Code and the colours are on Style
    assert "click the slide where the box goes, or drag" in feats["code"]
    assert "27 languages on <b>Code</b>" in feats["code"]
    assert "13 colour themes on <b>Style</b>" in feats["code"]
    assert "display-only" in feats["code"]
    assert "top edge" not in feats["code"]
    # only the languages in CB_RUNS run (deck/53c-code-run.js); the output
    # is drawn under the code, and Run as animation is the show's. Code
    # that runs is Insert > Runnable code, with Run beside it
    run = feats["run"]
    assert ("<b>Insert &rsaquo; Runnable code</b>, type Python, R or "
            "JavaScript") in run
    assert ("CB_RUNS={python:'Python',javascript:'JavaScript',r:'R'};"
            in assets.load("js/deck/53c-code-run.js"))
    assert "click <b>Run</b> beside it" in run
    assert "<b>Code &rsaquo; Run as animation</b> runs it in the show" in run
    assert "click Code, Output, Markdown or Plots" in feats["filters"]
    assert "On, Fold and Off" in feats["filters"]
    assert "the notebook file never does" in feats["filters"]
    assert "<b>Text &rsaquo; Markdown</b>" in feats["markdown"]
    assert "<b>Design &rsaquo; Match slide</b>" in feats["match"]
    # what Match copies is the layout, never the slide
    assert "slide to copy" not in feats["match"]
    assert "the slide whose layout you want" in feats["match"]
    assert "<b>Present &rsaquo; Slide transition &rsaquo; Move</b>" \
        in feats["move"]
    assert "the notebook&rsquo;s cells behind that figure" in feats["trace"]
    for word in ("repository", "repo", "across notebooks"):
        assert word not in feats["trace"].lower(), word
    assert "stored" in feats["history"] or "in your browser" \
        in feats["history"]
    # no claim about what other editors keep
    assert "most editors" not in feats["history"].lower()


def test_the_markdown_preview_is_a_block_of_text():
    """The Markdown player shows the preview the editor draws: #md-prev
    wears .eq-prev (a centring flex row) for its panel, which would
    squeeze a heading, a sentence and a list into three narrow centred
    columns. The preview is a block, left-aligned."""
    css = assets.load("css/deck.css")
    assert ".md-prev{overflow:auto;display:block;text-align:left;}" in css
    assert css.index(".eq-prev{") < css.index(".md-prev{overflow:auto;")
    deck = assets.deck_html()
    assert 'class="eq-prev md-prev" id="md-prev"' in deck


def test_and_much_more_is_a_plain_list_of_real_features():
    page = _web()
    more = page[page.index('<section class="lp-more"'):]
    more = more[:more.index("</section>")]
    assert 'id="lp-h-more">And much more</h2>' in more
    items = re.findall(r"<li><b>([^<]+)</b>", more)
    assert items == ["Clones", "Sections", "Equations", "Citations",
                     "Presenter view", "Narration", "Posters", ".pptx",
                     "Export", "File size", "Works offline",
                     "Installs as an app"]
    assert "hp" not in re.findall(r'class="([a-z-]+)"', more)
    assert "Running late" in more and "A0" in more
    # the clone sets' own words (deck.html Make clones): same look, same
    # place on every slide, or both
    assert ("Copies of an object that keep the same look, the same place "
            "on every slide, or both") in more


def test_no_person_is_quoted_or_signed_on_the_home_page():
    """No person is quoted or signed on the home page: no name, no quote
    and no first-person note signed for the site's author. The quote and
    "Why I made this" are gone, and their rules with them."""
    page = _web()
    for gone in ('class="wquote"', 'class="lp-close"',
                 'class="lp-why"', 'class="lp-sig"', "Why I made this"):
        assert gone not in page, gone
    css = assets.load("css/app.css")
    for gone in (".wquote", ".lp-why", ".lp-close", ".lp-sig"):
        assert gone not in css, gone


def test_the_home_tour_names_its_things():
    """The Tour button is on the landing page's first screen, so strangers
    read its cards: "Press it for New, Open, and the ones you pinned" has
    no nouns, and the side's buttons are New and Open/Import."""
    js = assets.app_js()
    tour = js[js.index("var HOME_TOUR_STEPS=["):]
    tour = tour[:tour.index("];")]
    words = "".join(re.findall(r"'([^']*)'", tour))
    # one list a side, not pinned and recent columns
    assert ("Press Presentations for New, Open/Import and a list of your "
            "presentations.") in words
    for bad in ("Press it", "the ones", "keeps it"):
        assert bad not in words, bad
