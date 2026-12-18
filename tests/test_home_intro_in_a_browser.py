"""junoview.com's Home introduction, played in a real browser.

tests/test_home_intro.py reads the markup, the styles and the script; this
serves a real web build and watches it. A first visit (no earlier visit in
the browser's storage) dissolves the wordmark, sets the six signs in two
rows above the doors, every word written and every arrow drawn, then
draws them into the full stop -- the play button -- and brings the
wordmark back; the next visit plays nothing. Pressing the full stop plays
it again; a press on a door ends it at once and opens that door's side;
Escape draws the signs in early; a phone-width window shows the signs one
at a time and follows the doors when only its height changes; and under
reduced motion it moves all the same, the first visit's own play as well
as a press of the full stop.

Opt-in like the other browser suites: set ``JUNOVIEW_BROWSER_TESTS=1``.
Written for Playwright; where it is not installed it runs through
tests/pwshim (see tests/conftest.py).
"""

from __future__ import annotations

import functools
import http.server
import os
import threading

import pytest

from junoview import web
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

SEEN = "try{localStorage.setItem('junoview:intro','1');}catch(e){}"


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):   # noqa: D401 -- keep pytest output clean
        pass


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    mp.setattr(web, "find_gifs", lambda: None)
    mp.setattr(web, "find_example", lambda: None)
    out = tmp_path_factory.mktemp("intro") / "site"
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


def _open(chromium, site, *, init="", width=1280, height=800,
          motion="no-preference"):
    ctx = chromium.new_context(viewport={"width": width, "height": height},
                               reduced_motion=motion)
    if init:
        ctx.add_init_script(init)
    for url in ("https://cdn.jsdelivr.net/**", "https://cdn.plot.ly/**",
                "https://static.cloudflareinsights.com/**",
                "**/web-worker.js"):
        ctx.route(url, lambda r: r.abort())
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site, wait_until="load")
    page.wait_for_function("!!window.SemApp")
    return ctx, page, errors


def _now(page) -> dict:
    return page.evaluate("""(()=>{const l=document.querySelector('.jvi-layer'),
      b=document.querySelector('#welcome-intro'),cs=getComputedStyle(b),
      r=b.getBoundingClientRect();
      return {layer:!!l,at:l?l.getAttribute('data-at'):'',
        signs:l?l.querySelectorAll('.jvi-note').length:0,
        dot:+cs.opacity===1&&r.width>10&&cs.visibility==='visible',
        word:+getComputedStyle(document.querySelector('.lp-word')).opacity,
        seen:localStorage.getItem('junoview:intro')};})()""")


def test_a_first_visit_plays_the_scene_into_the_full_stop(chromium, site):
    ctx, page, errors = _open(chromium, site)
    try:
        # the full stop is the play button, there from the start
        assert page.evaluate("""(()=>{const b=document.querySelector(
          '#welcome-intro'),w=document.querySelector('.lp-word');
          // (where they are laid out: the scene may be moving the word)
          return b.closest('h1.lp-logo')!==null
            &&b.offsetLeft>=w.offsetLeft+w.offsetWidth-2
            &&Math.abs(b.offsetTop+b.offsetHeight-w.offsetTop
              -w.offsetHeight)<w.offsetHeight*0.35;})()""")
        page.wait_for_function("!!document.querySelector('.jvi-layer')",
                               timeout=5000)
        page.wait_for_timeout(1500)
        now = _now(page)
        # the wordmark gone, the tagline being written where it was
        assert now["at"] == "rows" and now["signs"] == 6, now
        assert now["word"] < 0.2 and not now["dot"], now
        assert now["seen"] == "1", now
        assert page.evaluate("""document.querySelector('.jvi-tag')
          .textContent.replace(/\\s+/g,' ').trim()""") == (
            "Turn technical content into clear, beautiful presentations.")
        # the last sign (Projects) lands on its door ...
        page.wait_for_function(
            "document.querySelector('#welcome-side-folder')"
            ".classList.contains('jvi-hit')", timeout=32000)
        page.wait_for_timeout(300)
        # ... with every sign written in whole and its chalk box and arrow
        # drawn, none of the words spilling out of its sign, no two signs
        # over each other
        drawn = page.evaluate("""(()=>{
          const notes=[...document.querySelectorAll('.jvi-note')],
            ps=[...document.querySelectorAll('.jvi-sign path')],
            ns=notes.map(n=>n.getBoundingClientRect());
          const meet=ns.some((a,i)=>ns.some((b,j)=>j>i&&a.left<b.right
            &&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom));
          return {words:notes.every(n=>!/100%/.test(
              getComputedStyle(n).clipPath)),
            arrows:ps.length===24&&ps.every(p=>parseFloat(
              getComputedStyle(p).strokeDashoffset)<=0.5),
            spill:[...document.querySelectorAll('.jvi-note')].some(n=>
              n.scrollWidth>n.clientWidth+1),meet:meet};})()""")
        assert drawn == {"words": True, "arrows": True, "spill": False,
                         "meet": False}, drawn
        # then drawn into the full stop, and the wordmark is back
        page.wait_for_function("!document.querySelector('.jvi-layer')",
                               timeout=14000)
        page.wait_for_timeout(1200)
        now = _now(page)
        assert now["dot"] and now["word"] == 1, now
        assert not page.evaluate("document.querySelector('.jvi-hit')")
        # the next visit plays nothing
        page.reload(wait_until="load")
        page.wait_for_function("!!window.SemApp")
        page.wait_for_timeout(1500)
        now = _now(page)
        assert not now["layer"] and now["dot"], now
        assert errors == []
    finally:
        ctx.close()


def test_the_full_stop_plays_it_again_and_a_door_ends_it(chromium, site):
    ctx, page, errors = _open(chromium, site, init=SEEN)
    try:
        page.wait_for_timeout(900)
        assert not _now(page)["layer"]
        page.click("#welcome-intro")
        page.wait_for_function("!!document.querySelector('.jvi-layer')",
                               timeout=3000)
        page.wait_for_timeout(5000)
        assert _now(page)["word"] < 0.2
        # a press on a door: the scene is gone at once and the door does
        # what it does
        page.click("#welcome-side-log")
        page.wait_for_timeout(250)
        now = _now(page)
        assert not now["layer"] and now["dot"] and now["word"] == 1, now
        assert page.get_attribute("#welcome-side-log",
                                  "aria-pressed") == "true"
        assert errors == []
    finally:
        ctx.close()


def test_escape_draws_the_signs_in_early(chromium, site):
    ctx, page, errors = _open(chromium, site, init=SEEN)
    try:
        page.wait_for_timeout(600)
        assert page.evaluate("SemApp.introPlay()") is True
        page.wait_for_timeout(5000)
        page.keyboard.press("Escape")
        page.wait_for_function("!document.querySelector('.jvi-layer')",
                               timeout=3000)
        page.wait_for_timeout(700)
        now = _now(page)
        assert now["dot"] and now["word"] == 1, now
        # Escape went no further than the scene: Home is still Home
        assert page.evaluate(
            "document.body.classList.contains('welcoming')")
        assert errors == []
    finally:
        ctx.close()


_CTL = """(()=>{const c=document.querySelector('.jvi-ctl');
  if(!c)return null;const r=c.getBoundingClientRect(),
  t=document.querySelector('.jvi-tag').getBoundingClientRect();
  return {words:[...c.querySelectorAll('button')].map(b=>b.textContent),
    icons:c.querySelectorAll('button svg').length,shown:c.style.visibility,
    left:r.left,right:r.right,top:r.top,bottom:r.bottom,W:innerWidth,
    clear:r.left>=t.right+8||r.top>=t.bottom+4,
    rings:document.querySelectorAll('.wk-door.jvi-hit').length,
    drawn:[...document.querySelectorAll('.jvi-note')].filter(n=>
      getComputedStyle(n).clipPath==='none'||!/100%/.test(
        getComputedStyle(n).clipPath)).length};})()"""


_FRAME = """[...document.querySelectorAll('.jvi-sign')].map(s=>[
  getComputedStyle(s.querySelector('.jvi-note')||s).clipPath,
  [...s.querySelectorAll('path')].map(p=>getComputedStyle(p)
    .strokeDashoffset).join(' ')].join('|'))"""


def test_skip_and_stop_come_out_of_the_full_stop(chromium, site):
    """The play button moves to the right and splits into a skip and a
    stop button. Skip ends the whole thing, and Stop pauses where it is."""
    ctx, page, errors = _open(chromium, site, init=SEEN, width=1316,
                              height=670)
    try:
        page.wait_for_timeout(600)
        page.click("#welcome-intro")
        page.wait_for_function("""(()=>{const c=document.querySelector(
          '.jvi-ctl');return !!c&&c.style.visibility!=='hidden';})()""",
                               timeout=4000)
        page.wait_for_timeout(700)
        ctl = page.evaluate(_CTL)
        # two buttons, a mark and a word each, in the top right corner,
        # clear of the heading
        assert ctl["words"] == ["Skip", "Pause"], ctl
        assert ctl["icons"] == 2 and ctl["right"] <= ctl["W"] - 10, ctl
        assert ctl["top"] < 60 and ctl["left"] > ctl["W"] / 2, ctl
        assert ctl["clear"], ctl
        # the page's own full stop is out of sight while they are out
        assert not _now(page)["dot"]
        # Stop: the sign being written holds where it is, nothing further
        # comes, and Stop says Play
        page.wait_for_function("""[...document.querySelectorAll(
          '.jvi-note')].some(n=>!/100%/.test(getComputedStyle(n).clipPath))""",
                               timeout=4000)
        page.wait_for_timeout(150)
        page.click(".jvi-stop")
        # (a paused move is held from the next frame on)
        page.wait_for_timeout(250)
        held = page.evaluate(_FRAME)
        assert page.evaluate(_CTL)["words"] == ["Skip", "Play"]
        page.wait_for_timeout(3200)
        assert page.evaluate(_FRAME) == held, held
        assert _now(page)["layer"]
        # Play: on from there
        page.click(".jvi-stop")
        assert page.evaluate(_CTL)["words"] == ["Skip", "Pause"]
        page.wait_for_timeout(1200)
        assert page.evaluate(_FRAME) != held
        # Skip: everything into the full stop, which is home again, and the
        # wordmark back, in well under three seconds
        page.click(".jvi-skip")
        page.wait_for_function("!document.querySelector('.jvi-layer')",
                               timeout=2600)
        assert page.evaluate("!document.querySelector('.jvi-ctlw')")
        page.wait_for_timeout(900)
        now = _now(page)
        assert now["dot"] and now["word"] == 1, now
        assert page.evaluate(
            "document.body.classList.contains('welcoming')")
        assert errors == []
    finally:
        ctx.close()


def test_a_phone_sees_the_signs_one_at_a_time(chromium, site):
    ctx, page, errors = _open(chromium, site, width=390, height=844)
    try:
        page.wait_for_function("!!document.querySelector('.jvi-layer')",
                               timeout=5000)
        page.wait_for_timeout(1200)
        now = _now(page)
        assert now["at"] == "one" and now["signs"] == 6, now
        assert page.evaluate("""(()=>{const w=document.querySelector(
          '#welcome');return w.scrollWidth<=w.clientWidth+1;})()""")
        # every sign fits the phone's width
        assert page.evaluate("""[...document.querySelectorAll('.jvi-note')]
          .every(n=>{const r=n.getBoundingClientRect();
            return r.left>=0&&r.right<=innerWidth
              &&n.scrollWidth<=n.clientWidth+1;})""")
        # a phone's address bar coming and going changes the height alone:
        # the scene stays, moved by as much as the doors moved
        before = page.evaluate("""document.querySelector('#welcome-side-pres')
          .getBoundingClientRect().top-document.querySelector(
          '#welcome .welcome-top').getBoundingClientRect().top""")
        page.set_viewport_size({"width": 390, "height": 760})
        page.wait_for_timeout(300)
        held = page.evaluate("""(()=>{const l=document.querySelector(
          '.jvi-layer');if(!l)return null;
          const d=document.querySelector('#welcome-side-pres')
            .getBoundingClientRect().top-document.querySelector(
            '#welcome .welcome-top').getBoundingClientRect().top;
          const m=/translateY\\(([-\\d.]+)px\\)/.exec(l.style.transform);
          return {door:d,shift:m?+m[1]:0};})()""")
        assert held is not None
        assert abs((held["door"] - before) - held["shift"]) < 1, held
        page.wait_for_function("!document.querySelector('.jvi-layer')",
                               timeout=60000)
        page.wait_for_timeout(1200)
        now = _now(page)
        assert now["dot"] and now["word"] == 1, now
        assert errors == []
    finally:
        ctx.close()


_MOVING = """(()=>{const w=document.querySelector('.lp-word'),
  m=getComputedStyle(w).transform,s=m&&m!=='none'?new DOMMatrix(m).a:1;
  return {scale:s,opacity:+getComputedStyle(w).opacity};})()"""


def test_a_press_of_the_full_stop_moves_under_reduced_motion(chromium,
                                                             site):
    """Pressing the full stop moves, even where the browser asks every page
    for reduced motion (Windows with Animation effects off)."""
    ctx, page, errors = _open(chromium, site, init=SEEN, motion="reduce")
    try:
        page.wait_for_timeout(700)
        assert not _now(page)["layer"]
        page.click("#welcome-intro")
        page.wait_for_timeout(350)
        # the wordmark is mid-way into the full stop: scaled, not faded
        moving = page.evaluate(_MOVING)
        assert 0.05 < moving["scale"] < 0.97, moving
        assert moving["opacity"] == 1, moving
        page.wait_for_function("!document.querySelector('.jvi-layer')",
                               timeout=40000)
        page.wait_for_timeout(1200)
        now = _now(page)
        assert now["dot"] and now["word"] == 1, now
        assert errors == []
    finally:
        ctx.close()


def test_a_first_visit_moves_under_reduced_motion_and_is_kept(chromium,
                                                              site):
    """A first visit under reduced motion plays the scene by itself, moves
    and all, and the browser keeps that it has: the next visit plays
    nothing."""
    ctx, page, errors = _open(chromium, site, motion="reduce")
    try:
        # (the browser does ask for reduced motion here)
        assert page.evaluate(
            "matchMedia('(prefers-reduced-motion: reduce)').matches")
        page.wait_for_function("!!document.querySelector('.jvi-layer')",
                               timeout=5000)
        page.wait_for_timeout(300)
        moving = page.evaluate(_MOVING)
        assert 0.05 < moving["scale"] < 0.97, moving
        assert moving["opacity"] == 1, moving
        assert _now(page)["seen"] == "1"
        # the tagline glides up into the heading: part way, not a jump
        page.wait_for_function("""(()=>{const t=document.querySelector(
          '.jvi-tag');return !!t&&getComputedStyle(t).transform!=='none';
          })()""", timeout=4000)
        page.wait_for_timeout(250)
        glide = page.evaluate("""(()=>{const t=document.querySelector(
          '.jvi-tag'),m=new DOMMatrix(getComputedStyle(t).transform);
          return m.a;})()""")
        assert 0.56 < glide < 0.995, glide   # 1 to 24/44, part way
        page.wait_for_function("!document.querySelector('.jvi-layer')",
                               timeout=40000)
        page.wait_for_timeout(1200)
        now = _now(page)
        assert now["dot"] and now["word"] == 1, now
        page.reload(wait_until="load")
        page.wait_for_function("!!window.SemApp")
        page.wait_for_timeout(1500)
        now = _now(page)
        assert not now["layer"] and now["dot"], now
        assert errors == []
    finally:
        ctx.close()
