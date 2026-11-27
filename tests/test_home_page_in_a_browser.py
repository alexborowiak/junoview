"""junoview.com's home page, served and driven in a real browser.

tests/test_home_page.py reads the markup, the steps and the ring maths;
this serves a real web build and uses it: the headline is on the
first screen, a player fetches its stills only as it nears the screen
(near #welcome's box, which is what scrolls), Next and Back and the arrow
keys step it (the counter, the caption, the picture and the ring all
follow, and a late load never lands under another step), every ring of
every player stays whole inside its frame, Play plays only when asked
under reduced motion and by itself otherwise -- a player taller than the
window too -- the page keeps its own paper in light and its own ink in
dark, and at 390 px wide nothing scrolls sideways and each still shows
the part round its ring -- the code player's controls and code legible
there, and its frame no thin strip beside its copy at 1280.

Opt-in like the other browser suites: set ``JUNOVIEW_BROWSER_TESTS=1``.
Written for Playwright; where it is not installed it runs through
tests/pwshim (see tests/conftest.py).
"""

from __future__ import annotations

import functools
import http.server
import json
import os
import threading
from pathlib import Path

import pytest

from junoview import web
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

ROOT = Path(__file__).resolve().parents[1]
DEMOS = ROOT / "tools" / "home_demos"
KEYS = ["history", "layers", "code", "run", "move", "match", "linkedpic",
        "filters", "update", "trace", "markdown",
        # Projects', Logbooks' and Starboards' parts
        "tree", "reuse", "refs", "pages", "notes", "docx", "board", "show"]


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):   # noqa: D401 -- keep pytest output clean
        pass


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    # the 22 MB of GIFs and the example are not what this is about
    mp.setattr(web, "find_gifs", lambda: None)
    mp.setattr(web, "find_example", lambda: None)
    out = tmp_path_factory.mktemp("home") / "site"
    build_web(out)
    mp.undo()
    handler = functools.partial(_Quiet, directory=str(out))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="module")
def chromium():
    sync = pytest.importorskip("playwright.sync_api")
    with sync.sync_playwright() as pw:
        browser = None
        for kw in ({"channel": "chromium"}, {}):
            try:
                browser = pw.chromium.launch(**kw)
                break
            except Exception:       # noqa: BLE001 -- try the next one
                continue
        if browser is None:
            pytest.skip("Chromium unavailable")
        yield browser
        browser.close()


def _open(chromium, site, motion: str, width=1280, height=900):
    ctx = chromium.new_context(viewport={"width": width, "height": height},
                               reduced_motion=motion)
    ctx.add_init_script(
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
    for url in ("https://cdn.jsdelivr.net/**", "https://cdn.plot.ly/**",
                "https://static.cloudflareinsights.com/**",
                "**/web-worker.js"):
        ctx.route(url, lambda r: r.abort())
    page = ctx.new_page()
    seen: list[str] = []
    page.on("request", lambda r: seen.append(r.url))
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site, wait_until="load")
    page.wait_for_function("!!window.SemApp")
    return ctx, page, seen, errors


def _state(page, key):
    """A player as drawn: its counter, caption and still, and whether its
    ring is whole inside the frame: 2.5 px clear of every edge, since a
    ring drawn outside its box loses the sides the frame cuts off."""
    return page.evaluate("""k=>{const f=document.querySelector(
      '.hp[data-demo="'+k+'"]'),im=f.querySelector('.hp-img'),
      r=f.querySelector('.hp-ring'),fr=f.querySelector('.hp-frame');
      const a=r.getBoundingClientRect(),b=fr.getBoundingClientRect(),
        i=im.getBoundingClientRect();
      return {n:f.querySelector('.hp-n').textContent,
        cap:f.querySelector('.hp-t').textContent,
        src:im.getAttribute('src')||'',alt:im.alt,
        said:(f.querySelector('.hp-say')||{}).textContent||'',
        ring:!r.hidden,inside:r.hidden||(a.left>=b.left+2.5
          &&a.top>=b.top+2.5&&a.right<=b.right-2.5
          &&a.bottom<=b.bottom-2.5&&a.width>8&&a.height>8),
        frame:[b.width,b.height],img:[i.width,i.height],
        playing:!f.querySelector('.hp-on').hidden};}""", key)


def _steps(key):
    return json.loads((DEMOS / key / "steps.json").read_text("utf-8"))


def _to(page, key, block="center"):
    # the trail shows only the part for the door pressed, so a notebook
    # player is reached by pressing Jupyter notebooks first
    page.evaluate("""k=>{const p=document.querySelector('.hp[data-demo="'
      +k+'"]').closest('.lp-part[data-side]');
      if(p&&p.hidden) document.getElementById('welcome-side-'
        +p.dataset.side).click();}""", key)
    page.evaluate(f"document.querySelector('.hp[data-demo=\"{key}\"]')"
                  f".scrollIntoView({{block:'{block}'}})")


def _shows(page, key, img):
    page.wait_for_function(
        f"(document.querySelector('.hp[data-demo=\"{key}\"] .hp-img')"
        f".getAttribute('src')||'').endsWith('{img}')")


def test_the_headline_and_a_player_stepped_by_hand(site, chromium):
    ctx, page, seen, errors = _open(chromium, site, "reduce")
    # the wordmark is the heading, in the middle of the window
    first = page.evaluate("""(()=>{const h=document.querySelector('.lp-logo'),
      r=h.getBoundingClientRect();return {text:h.textContent.replace(/\\s+/g,
      ' ').trim(),top:r.top,bottom:r.bottom,
      mid:(r.left+r.right)/2-innerWidth/2,
      h1:document.querySelectorAll('h1').length,
      doors:document.getElementById('welcome-side-pres')
        .getBoundingClientRect().bottom,
      ver:!!document.querySelector('.lp-ver .welcome-ver')
        &&document.querySelector('.lp-ver').getBoundingClientRect().top<200,
      body:document.body.className}})()""")
    # the full stop is the introduction's play button, a dot with no text
    # of its own (tests/test_home_intro.py)
    assert first["text"] == "junoview"
    assert 0 < first["top"] and first["bottom"] < 900
    assert abs(first["mid"]) < 12 and first["h1"] == 1
    assert first["doors"] < 900          # the doors are on the first screen
    assert first["ver"]                  # and the version, top right
    assert "jv-site" in first["body"]
    # nothing far down the page has fetched a still yet
    page.wait_for_timeout(400)
    assert not [u for u in seen if "/demos/" in u
                and "/demos/history/" not in u]
    steps = _steps("layers")
    _to(page, "layers")
    _shows(page, "layers", "step-1.webp")
    s = _state(page, "layers")
    assert s["n"] == f"1 / {len(steps)}" and s["cap"] == steps[0]["caption"]
    assert s["alt"] == steps[0]["alt"] and s["ring"] and s["inside"]
    # under reduced motion it does not play by itself
    assert not s["playing"]
    page.wait_for_timeout(600)
    assert _state(page, "layers")["n"] == f"1 / {len(steps)}"
    # Next: the counter, the caption, then the picture and its ring -- and
    # the step is read out, from a region live from the start
    page.click('.hp[data-demo="layers"] .hp-next')
    _shows(page, "layers", "step-2.webp")
    s = _state(page, "layers")
    assert s["n"] == f"2 / {len(steps)}" and s["cap"] == steps[1]["caption"]
    assert s["alt"] == steps[1]["alt"] and s["ring"] and s["inside"]
    assert s["said"] == f"Step 2 of {len(steps)}: {steps[1]['caption']}"
    # the arrow keys step it while one of its buttons has the focus
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("document.querySelector('.hp[data-demo="
                           "\"layers\"] .hp-n').textContent.startsWith('1 /')")
    assert _state(page, "layers")["cap"] == steps[0]["caption"]
    # Back from the first step goes round to the last
    page.click('.hp[data-demo="layers"] .hp-back')
    assert _state(page, "layers")["n"] == f"{len(steps)} / {len(steps)}"
    # Play is the reader's choice even under reduced motion; it says Pause
    page.click('.hp[data-demo="layers"] .hp-play')
    assert _state(page, "layers")["playing"]
    page.click('.hp[data-demo="layers"] .hp-play')
    assert not _state(page, "layers")["playing"]
    assert not errors, errors
    ctx.close()


def test_next_then_back_never_leaves_the_wrong_still(site, chromium):
    """Next and Back in one go, before step 2's still has loaded, must not
    leave step 2's picture (and ring and alt) under step 1's counter and
    caption."""
    ctx, page, _seen, errors = _open(chromium, site, "reduce")
    steps = _steps("move")
    _to(page, "move")
    _shows(page, "move", "step-1.webp")
    page.evaluate("""(()=>{const f=document.querySelector(
      '.hp[data-demo="move"]');f.querySelector('.hp-next').click();
      f.querySelector('.hp-back').click();})()""")
    page.wait_for_timeout(1500)
    s = _state(page, "move")
    assert s["n"] == f"1 / {len(steps)}" and s["cap"] == steps[0]["caption"]
    assert s["src"].endswith("step-1.webp") and s["alt"] == steps[0]["alt"]
    assert not errors, errors
    ctx.close()


def test_a_still_is_asked_for_before_its_player_scrolls_in(site, chromium):
    """The page scrolls inside #welcome, so an observer on the window would
    never see its 300 px margin and each still would be asked for only
    once its empty frame was already in view."""
    ctx, page, seen, errors = _open(chromium, site, "reduce")
    page.evaluate("""(()=>{const w=document.getElementById('welcome'),
      f=document.querySelector('.hp[data-demo="layers"]');
      w.scrollTop+=f.getBoundingClientRect().top
        -w.getBoundingClientRect().bottom-150;})()""")
    page.wait_for_function("""(()=>{const w=document.getElementById(
      'welcome'),f=document.querySelector('.hp[data-demo="layers"]');
      return f.getBoundingClientRect().top>w.getBoundingClientRect()
        .bottom+100;})()""")
    page.wait_for_function("!!document.querySelector('.hp[data-demo="
                           "\"layers\"] .hp-img').getAttribute('src')",
                           timeout=3000)
    assert [u for u in seen if u.endswith("/demos/layers/step-1.webp")]
    assert not errors, errors
    ctx.close()


@pytest.mark.parametrize("width,height", [(1280, 900), (390, 844)])
def test_every_ring_stays_whole_in_its_frame(site, chromium, width, height):
    """Every step of every player, at the two widths the page is checked
    at, wide (the whole still) and narrow (the part round the ring)."""
    ctx, page, _seen, errors = _open(chromium, site, "reduce", width,
                                     height)
    bad = []
    for key in KEYS:
        steps = _steps(key)
        _to(page, key)
        for i, s in enumerate(steps, 1):
            if i > 1:
                page.click(f'.hp[data-demo="{key}"] .hp-next')
            page.wait_for_function(
                f"document.querySelector('.hp[data-demo=\"{key}\"] .hp-n')"
                f".textContent.startsWith('{i} /')")
            _shows(page, key, s["img"])
            page.wait_for_timeout(60)
            st = _state(page, key)
            if st["alt"] != s["alt"]:
                bad.append((key, i, "alt"))
            if s["ring"] and not (st["ring"] and st["inside"]):
                bad.append((key, i, "ring"))
    assert not bad, bad
    assert not errors, errors
    ctx.close()


def test_the_trail_shows_the_part_for_the_door_pressed(site, chromium):
    """The 'For presentation' part is there only when you are on
    presentations, and the 'for jupyter notebooks' part only when you
    click on the jupyter notebooks. A first visit, no door pressed, has
    the presentations part; each door then shows its own part alone, and
    still does after a reload."""
    ctx, page, _seen, errors = _open(chromium, site, "reduce")
    parts = """(()=>[...document.querySelectorAll('.lp-part[data-side]')]
      .filter(p=>p.getClientRects().length).map(p=>p.dataset.side))()"""
    assert page.evaluate(parts) == ["pres"]
    page.click("#welcome-side-nb")
    assert page.evaluate(parts) == ["nb"]
    _to(page, "filters")
    _shows(page, "filters", "step-1.webp")
    page.click("#welcome-side-pres")
    assert page.evaluate(parts) == ["pres"]
    page.click("#welcome-side-nb")
    page.reload(wait_until="load")
    page.wait_for_function("!!window.SemApp")
    assert page.evaluate(parts) == ["nb"]
    # Projects, Logbooks and Starboards each show their own part, its
    # first player's still loading as it nears the screen
    for side, first in (("folder", "tree"), ("log", "pages"),
                        ("star", "board")):
        page.click(f"#welcome-side-{side}")
        assert page.evaluate(parts) == [side]
        _to(page, first)
        _shows(page, first, "step-1.webp")
    assert not errors, errors
    ctx.close()


def test_a_player_on_screen_plays_by_itself_until_pressed(site, chromium):
    ctx, page, _seen, errors = _open(chromium, site, "no-preference")
    _to(page, "history")
    # move the pointer off it: a player under the pointer waits
    page.mouse.move(2, 2)
    page.wait_for_function("!document.querySelector('.hp[data-demo="
                           "\"history\"] .hp-on').hidden")
    page.wait_for_function("document.querySelector('.hp[data-demo="
                           "\"history\"] .hp-n').textContent.startsWith('2 /')",
                           timeout=12000)
    # pressed Next: the reader has taken over, and it stops playing
    page.click('.hp[data-demo="history"] .hp-next')
    page.mouse.move(2, 2)
    s = _state(page, "history")
    assert s["n"].startswith("3 /") and not s["playing"]
    page.wait_for_timeout(5000)
    assert _state(page, "history")["n"].startswith("3 /")
    assert not errors, errors
    ctx.close()


def test_a_player_taller_than_the_window_still_plays(site, chromium):
    """A player taller than the window still plays. At 844x390 the Filters
    player was ~700 px tall, so 60% of it never fitted the window and its
    button said Pause and nothing moved, even after Play was pressed. The
    player is now 604 px tall, so the window here is 340."""
    ctx, page, _seen, errors = _open(chromium, site, "no-preference", 844,
                                     340)
    _to(page, "filters", "start")
    tall = page.evaluate("document.querySelector('.hp[data-demo=\"filters\"]')"
                         ".getBoundingClientRect().height")
    assert tall > 340 / 0.6
    page.mouse.move(2, 2)
    page.wait_for_function("document.querySelector('.hp[data-demo="
                           "\"filters\"] .hp-n').textContent.startsWith('2 /')",
                           timeout=12000)
    assert _state(page, "filters")["playing"]
    assert not errors, errors
    ctx.close()


def test_light_and_dark_keep_the_pages_own_look(site, chromium):
    ctx, page, _seen, _errors = _open(chromium, site, "reduce")
    look = page.evaluate("""(()=>{const w=document.getElementById('welcome'),
      bg=()=>getComputedStyle(w).backgroundColor,
      ink=()=>getComputedStyle(document.querySelector('.lp-logo')).color,
      body=()=>getComputedStyle(document.body).backgroundColor,
      gut=()=>getComputedStyle(document.documentElement).scrollbarGutter;
      document.body.classList.remove('light');
      const dark=[bg(),ink(),body(),gut()];
      document.body.classList.add('light');
      const light=[bg(),ink(),body(),gut()];
      return {dark,light,wide:[w.offsetWidth,innerWidth]};})()""")
    # the page, and the body behind it -- the window's right edge -- in the
    # page's own colours, with no empty gutter beside #welcome's scrollbar
    assert look["dark"] == ["rgb(21, 19, 15)", "rgb(244, 240, 230)",
                            "rgb(21, 19, 15)", "auto"]
    assert look["light"] == ["rgb(244, 245, 245)", "rgb(20, 20, 20)",
                             "rgb(244, 245, 245)", "auto"]
    assert look["wide"][0] == look["wide"][1]
    ctx.close()


def test_a_phone_never_scrolls_sideways(site, chromium):
    ctx, page, _seen, errors = _open(chromium, site, "reduce", 390, 844)
    for theme in ("", "light"):
        page.evaluate(f"document.body.classList.toggle('light',"
                      f"{'true' if theme else 'false'})")
        # every player near the screen in turn, so each still is drawn
        page.evaluate("""(async()=>{for(const f of document.querySelectorAll(
          '.hp')){f.scrollIntoView({block:'center'});
          await new Promise(r=>setTimeout(r,120));}
          document.getElementById('welcome').scrollTop=0;})()""")
        page.wait_for_timeout(500)
        # #welcome is what scrolls on Home (measuring the document would
        # miss it, as a fixed #welcome can never widen it), and nothing in
        # it reaches past the window, except a still a player's frame
        # shows part of, which the frame clips
        wide = page.evaluate("""(()=>{const w=document.getElementById(
          'welcome'),W=document.documentElement.clientWidth,out=[];
          for(const el of w.querySelectorAll('*')){
            if(!el.getClientRects().length) continue;
            if(el.closest('[hidden]')||el.closest('.hp-frame')) continue;
            const r=el.getBoundingClientRect();
            if(r.right>W+1||r.left<-1) out.push((el.className||el.tagName)
              +' '+Math.round(r.left)+'..'+Math.round(r.right));}
          return {sw:w.scrollWidth,cw:w.clientWidth,W,
            out:out.slice(0,8)};})()""")
        assert wide["sw"] <= wide["cw"], (theme, wide)
        assert not wide["out"], (theme, wide)
    # the player's buttons still read as words at this width
    bar = page.evaluate("""[...document.querySelectorAll(
      '.hp[data-demo="code"] .hp-b')].map(b=>b.innerText.trim())""")
    assert bar == ["Back", "Play", "Next"], bar
    # a narrow screen shows the part of a still round its ring: History's
    # frame takes its zoom's shape, and the still is drawn wider than it
    _to(page, "history")
    _shows(page, "history", "step-1.webp")
    s = _state(page, "history")
    zoom = _steps("history")[0]["zoom"]
    assert abs(s["frame"][0] / s["frame"][1] - zoom[2] / zoom[3]) < 0.02
    assert s["img"][0] > 1.8 * s["frame"][0]
    assert s["ring"] and s["inside"]
    assert not errors, errors
    ctx.close()


def test_the_code_player_reads_on_a_phone_and_is_no_strip(site, chromium):
    """At 390 px every step of the code player shows its own view (the
    still placed where its zoom says), the named control's label at least
    8 px, the code at least 11 px and the ring whole; drawing the whole
    still 356 px wide would make the code ~7.5 px and the named control
    ~4.5 px. At 1280 the frame is about as tall as the copy beside it, not
    a 607 x 195 strip."""
    from test_home_page import CODE_STILL_CODE, CODE_STILL_LABEL
    steps = _steps("code")
    ctx, page, _seen, errors = _open(chromium, site, "reduce", 390, 844)
    _to(page, "code")
    bad = []
    for i, s in enumerate(steps, 1):
        if i > 1:
            page.click('.hp[data-demo="code"] .hp-next')
        page.wait_for_function("document.querySelector('.hp[data-demo="
                               f"\"code\"] .hp-n').textContent"
                               f".startsWith('{i} /')")
        _shows(page, "code", s["img"])
        page.wait_for_timeout(60)
        st = _state(page, "code")
        at = page.evaluate("""()=>{const f=document.querySelector(
          '.hp[data-demo="code"]'),a=f.querySelector('.hp-img')
          .getBoundingClientRect(),b=f.querySelector('.hp-frame')
          .getBoundingClientRect();return [a.left-b.left,a.top-b.top];}""")
        scale = st["img"][0] / 1600          # frame px a still px
        zoom = s["zoom"] or [0, 0, 1600, 0]
        if abs(scale - st["frame"][0] / zoom[2]) > 0.01 \
                or abs(at[0] + zoom[0] * scale) > 1.5 \
                or abs(at[1] + zoom[1] * scale) > 1.5:
            bad.append((i, "not its view", round(scale, 3), at))
        if CODE_STILL_CODE * scale < 11:
            bad.append((i, "code", round(CODE_STILL_CODE * scale, 1)))
        if i < len(steps) and CODE_STILL_LABEL * scale < 8:
            bad.append((i, "label", round(CODE_STILL_LABEL * scale, 1)))
        if not (st["ring"] and st["inside"]):
            bad.append((i, "ring"))
    assert not bad, bad
    assert not errors, errors
    ctx.close()
    ctx, page, _seen, errors = _open(chromium, site, "reduce")
    _to(page, "code")
    _shows(page, "code", "step-1.webp")
    h = page.evaluate("""()=>{const a=document.getElementById('lp-code');
      return [a.querySelector('.hp-frame').getBoundingClientRect().height,
        a.querySelector('.lp-copy').getBoundingClientRect().height];}""")
    assert h[0] >= 250 and h[0] >= 0.9 * h[1], h
    assert not errors, errors
    ctx.close()
