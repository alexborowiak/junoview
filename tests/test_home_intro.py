"""junoview.com's Home introduces its five doors as a scene.

The wordmark goes; the tagline writes itself where it was; then one at a
time, in big clear words, a sign for each door with a pencil arrow
pointing at it; with all of them up they are drawn into the play button,
and the wordmark comes back. The full stop of the wordmark is the play
button, the tagline is off the page and in the scene, and the signs are
big words, never boxes.

This reads the markup, the styles and the script, and runs the arrow's
pure maths. The live run is tests/test_home_intro_in_a_browser.py.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.render.page import render_page


def _section() -> str:
    js = assets.app_js()
    at = js.index("  /* ---- Home's introduction")
    return js[at:js.index("\n  })();\n", at)]


def _signs() -> list[dict]:
    sec = _section()
    body = sec[sec.index("var SIGNS=[") + len("var SIGNS="):]
    body = body[:body.index("];") + 1]
    body = re.sub(r"'\s*\n\s*\+'", "", body)       # 'a '\n +'b' -> 'a b'
    body = re.sub(r"(\b(?:side|t|s)):", r'"\1":', body)
    return json.loads(body.replace("'", '"'))


def test_the_full_stop_is_the_play_button():
    page = render_page([], mode="web")
    hero = page[page.index('<div class="lp-hero">'):]
    h1 = hero[hero.index('<h1 class="lp-logo"'):hero.index("</h1>") + 5]
    # the word, then the button where its full stop was: no "." glyph, no
    # words beside it
    assert '<span class="lp-word">junoview</span><button' in h1
    btn = h1[h1.index("<button"):h1.index("</button>")]
    assert 'class="lp-play" id="welcome-intro"' in btn
    assert 'aria-label="Play the introduction"' in btn
    assert re.sub(r"<[^>]+>", "", btn).strip() == ""
    assert '<path d="M7.4 5.2v9.6l7.6-4.8z"/>' in re.sub(r"\s+", " ", btn)
    assert "Intro<" not in hero and 'class="lp-intro"' not in hero
    # the heading still reads as the name
    assert '<h1 class="lp-logo" aria-label="junoview">' in h1
    # the local app's Home is the site's, button and all; a rendered
    # notebook keeps its own start screen, with no hero and no button
    assert '<div class="lp-hero">' in render_page([], mode="app")
    other = render_page([], mode="static")
    assert re.search(r'class="lp-hero"[^>]* hidden', other)
    css = assets.load("css/app.css")
    # the dot's size and place: on the baseline, about a fifth of the
    # wordmark's size, in the logo's amber
    rule = re.search(r"\.lp-play\{([^}]*)\}", css).group(1)
    for need in ("width:.23em", "height:.23em", "border-radius:50%",
                 "background:var(--lp-hi)", "vertical-align:baseline",
                 "font:inherit"):
        assert need in rule, need
    # an icon-only button is allowed only where the project's rules list
    # it
    rules = (Path(__file__).resolve().parents[1] / "AGENTS.md").read_text(
        encoding="utf-8")
    assert "`.lp-play`" in rules


def test_the_tagline_is_off_the_page_and_in_the_scene():
    page = render_page([], mode="web")
    top = page[page.index('<div class="welcome-top">'):
               page.index('<div class="welcome-more"')]
    assert "Turn technical content" not in re.sub(r"<!--.*?-->", "", top,
                                                  flags=re.S)
    sec = _section()
    assert ("var TAG='Turn technical content into clear, beautiful "
            "presentations.';") in sec


def test_a_sign_for_every_door_in_the_owners_words():
    signs = _signs()
    page = render_page([], mode="web")
    doors = re.findall(r'class="wk-door" id="welcome-side-\w+" type="button"'
                       r'\s+data-side="(\w+)"', page)
    # All is every kind at once; the signs are for the kinds
    doors = [d for d in doors if d != "all"]
    assert sorted(s["side"] for s in signs) == sorted(doors)
    # each kind on its own first, then the project that holds them
    assert [s["side"] for s in signs] == ["pres", "log", "star", "notes",
                                          "nb", "folder"]
    assert {s["side"]: s["t"] for s in signs} == {
        "pres": "For presentations and posters",
        "log": "For writing documents",
        "star": "For mapping out ideas",
        "notes": "For notes and checklists",
        "nb": "For viewing Jupyter notebooks",
        "folder": "For grouping related files",
    }
    # what a project can hold is what a project's file tree takes in
    # (deck/57w-projects.js): its decks, pictures and .bib references
    assert signs[-1]["s"] == ("A project can hold presentations, logbooks, "
                              "starboards, notes, pictures and references")
    for s in signs:
        for w in (" it ", " them ", " one ", "fold"):
            assert w not in f" {s['t']} {s.get('s', '')} ", (s, w)


def test_big_chalk_board_signs_never_crammed():
    """Big handwritten words in a chalk box: the box at the sign's own
    edge, round the room its words take, so nothing is crammed."""
    sec = _section()
    css = assets.load("css/app.css")
    assert re.search(r"\.jvi-t\{[^}]*font:700 var\(--jvi-fs,28px\)/1\.16 "
                     r"var\(--jvi-hand\)", css)
    assert re.search(r"--jvi-hand:'Ink Free','Segoe Print','Bradley Hand'",
                     css)
    assert re.search(r"\.jvi-note\{[^}]*box-sizing:border-box;padding:", css)
    place = lift_fn(sec, "rows")
    assert "sg.w=sg.note.offsetWidth;sg.h=sg.note.offsetHeight;" in place
    assert "d:roughBox(x,y,sg.w,sg.h,rnd)" in sec
    assert re.search(r"\.jvi-box\{[^}]*filter:url\(#jvi-pencil\)", css)
    # the words are written in from left to right, after the box
    show = lift_fn(sec, "showSign")
    assert show.index("ink(sg.box,560,0);") < show.index(
        "{clipPath:'inset(-14px -14px -14px -14px)'}")
    # as big as fits, 28 px down to 22, else one at a time
    assert "for(var fs=28;fs>=22;fs-=2){" in sec
    assert "if(!scene.mode){oneByOne();scene.mode='one';}" in sec
    rows = lift_fn(sec, "rows")
    # a word wider than its room is not a fit
    assert "sg.note.scrollWidth>sg.note.clientWidth+1" in rows
    # the low row stays clear of the high row's arrows either side
    assert "if(sg.row){L=Math.max(L,ics[i-1].cx+26);" in rows
    # and the arrows are pencil: the amber, roughened, a second line
    assert re.search(r"\.jvi-arrow\{[^}]*stroke:var\(--lp-hi\)[^}]*"
                     r"filter:url\(#jvi-pencil\)", css)
    assert "feDisplacementMap" in sec and "jvi-ghost" in sec


def test_the_tagline_shrinks_up_and_each_sign_has_time_to_be_read():
    """The text is big, then shrinks and goes up. Each sign sits long
    enough to be read."""
    sec = _section()
    # the links step aside; the tagline goes up into their row as itself
    # (one move, the same words), one line where one line fits
    assert "$$('.welcome-links,.lp-ver',sc.host)" in sec
    assert "jvi-head" not in sec
    assert ("anim(sc.tag,[{transform:'none'},\n"
            "          {transform:sc.headAt.transform}],") in sec
    assert "tag.style.whiteSpace='nowrap';" in sec
    assert "scene.heading" not in sec and "run.headShown=true;" in sec
    # the next sign waits until the one before has been read: 1100 ms plus
    # 85 ms a word
    assert "return 1100+n*85;" in lift_fn(sec, "readFor")
    assert "at(arrive+readFor(sg.note),nextSign);" in sec
    assert "at(shown+readFor(sg.note),function(){" in sec


def test_everything_goes_in_and_out_through_the_full_stop():
    """Arrows and headings shrink and move to where the play button is,
    and disappear when they reach it, rather than fading."""
    sec = _section()
    into = lift_fn(sec, "intoDot")
    # the origin on the full stop: a scale down carries every point of
    # the sign along the line to it
    assert "el.style.transformOrigin=f1(d.x)+'px '+f1(d.y)+'px';" in into
    # whole until it gets there: no fading on the way
    assert ("{transform:'scale(.04)',opacity:1,offset:0.9,easing:'linear'}"
            in into)
    assert "filter" not in into
    # the wordmark goes in the same way, and springs back out; the
    # tagline springs out of the full stop
    assert "wordOrigin();" in lift_fn(sec, "play")
    assert "outOfDot(sc.tagBox," in lift_fn(sec, "play")
    assert "wordOrigin();" in lift_fn(sec, "finish")
    # every sign and the heading go in, nearest first
    suck = lift_fn(sec, "suck")
    assert "intoDot(it.el,delay,dur);" in suck
    assert "items.push({el:r.sc.tagBox," in suck


def test_every_move_is_a_glide():
    """Every move and shrink is smooth, never a jump. The 'technical
    presentation' text lingers briefly, then moves and shrinks smoothly."""
    sec = _section()
    # no curve overshoots: every cubic-bezier's y values stay within 0..1
    for m in re.finditer(r"cubic-bezier\(([^)]*)\)", sec):
        x1, y1, x2, y2 = (float(v) for v in m.group(1).split(","))
        assert 0 <= y1 <= 1 and 0 <= y2 <= 1, m.group(0)
    # nothing turns, nothing blurs, nothing jumps in its size
    for no in ("rotate(", "blur(", "scale(1.05)", "scale(1.25)",
               "scale(1.04)"):
        assert no not in sec, no
    # the tagline sits only a moment, then glides up as it shrinks
    play = lift_fn(sec, "play")
    assert "t+=760+650;" in play
    assert "{duration:900,easing:GLIDE,fill:'forwards'}" in play


def test_skip_and_stop_split_out_of_the_full_stop():
    """The play button moves to the right and splits into a skip and a
    stop button, so a visitor who clicked by accident does not have to
    wait."""
    sec = _section()
    css = assets.load("css/app.css")
    # two buttons, a mark and a word each (never icon-only), in a group
    # that is read out -- the scene itself is not
    built = lift_fn(sec, "ctlBuild")
    assert "[SKIP_IC,'Skip','End the introduction" in built
    assert "var CTL_STOP=[STOP_IC,'Pause'," in sec
    assert "var CTL_PLAY=[PLAY_IC,'Play'," in sec
    assert "e.appendChild(document.createTextNode(v[1]));" in lift_fn(
        sec, "ctlWords")
    assert "c.setAttribute('role','group');" in built
    assert "aria-hidden" not in built
    # Skip is the quick ending and ends the whole thing; Stop holds the
    # scene where it is and becomes Play
    assert "function(){suck(true);}" in built
    assert "if(run&&run.held) carryOn(); else hold();" in built
    # the full stop glides off to the right as the tagline comes out of
    # it, then opens into the two
    play = lift_fn(sec, "play")
    assert "at(t+520,ctlOut);" in play and "dotHide" not in sec
    out = lift_fn(sec, "ctlOut")
    assert "dot.innerHTML=btn.innerHTML;" in out
    assert "{duration:700,easing:GLIDE,fill:'both'}" in out
    split = lift_fn(sec, "ctlSplit")
    assert split.count("{duration:440,easing:GLIDE,fill:'both'}") == 2
    assert "round '+R+')'" in split
    # to the top right corner, level with the heading, when the heading
    # leaves room beside it; else at the right under it
    assert "if(W-18-cw>=W/2+tw*k/2+20) ctlAt={x:W-18-cw,y:hcy-ch/2};" in sec
    assert "else ctlAt={x:W-16-cw,y:hcy+hh/2+10};" in sec
    assert "roomTop=Math.max(roomTop,hcy+hh/2+14,ctlAt.y+ch+14);" in sec
    # at the end they close and the full stop is home before the scene
    # goes into it
    suck = lift_fn(sec, "suck")
    assert "var home=ctlHome(quick);" in suck
    assert "start=Math.max(quick?80:340,home-dur+60)" in suck
    assert "dotShow(" not in suck
    assert "skip(" not in sec and "step(" not in sec
    # Stop holds every move that is running and every timer with what is
    # left of it; Play starts them again from there
    hold = lift_fn(sec, "hold")
    assert "if(a&&a.playState==='running'){" in hold
    assert "try{a.pause();r.held.push(a);}catch(e){}}" in hold
    assert "clearTimeout(t.id);t.left=Math.max(0,t.due-now);});" in hold
    assert "ctlWords(r.sc.ctl.children[1],CTL_PLAY);" in hold
    on = lift_fn(sec, "carryOn")
    assert "h.forEach(function(a){try{a.play();}catch(e){}});" in on
    assert "r.timers.forEach(function(t){t.go();});" in on
    assert "ctlWords(r.sc.ctl.children[1],CTL_STOP);" in on
    # every timer of the scene is one Stop can hold
    assert "later(r,ms,function(){" in lift_fn(sec, "at")
    assert "setTimeout" not in suck and "setTimeout" not in lift_fn(
        sec, "finish")
    assert "if(!r.held) t.go();" in lift_fn(sec, "later")
    assert re.search(r"body\.jv-site #welcome\.jvi-held \.wk-door\.jvi-hit "
                     r"\.wk-ic\{\s*animation-play-state:paused;\}", css)
    # a press on them is theirs: it neither ends nor hurries the scene
    down = sec[sec.index("document.addEventListener('pointerdown'"):]
    assert "t.closest('#welcome-intro,.jvi-ctl')" in down
    keys = sec[sec.index("window.addEventListener('keydown'"):]
    assert "t.closest('.jvi-ctl'))||e.key==='Tab'" in keys
    # gone with the scene, the page's full stop back
    st = lift_fn(sec, "stop")
    assert "if(cw.parentNode) cw.parentNode.removeChild(cw);" in st
    assert "r.btnOff.cancel()" in st
    # above the scene and pressable; the full stop's own amber
    assert re.search(r"\.jvi-ctlw\{[^}]*z-index:4;[^}]*pointer-events:none",
                     css)
    assert re.search(r"\.jvi-ctl\{[^}]*pointer-events:auto", css)
    assert re.search(r"\.jvi-cb\{[^}]*background:var\(--lp-hi\);"
                     r"color:var\(--lp-on-hi\)", css)


def test_home_wears_the_colour_scheme():
    """Ink and amber and Paper and amber are Home's own look; under any
    other scheme Home takes that scheme, so themes apply site wide."""
    css = assets.load("css/app.css")
    rule = re.search(r"body\.jv-site:not\(\.th-ink\):not\(\.th-paper\) "
                     r"\.welcome\{([^}]*)\}", css).group(1)
    for tok in ("--paper", "--paper-2", "--ink", "--accent", "--line"):
        assert f"{tok}:inherit;" in rule, tok
    for pair in ("--lp-paper:var(--paper-2)", "--lp-ink:var(--ink)",
                 "--lp-hi:var(--accent)", "--lp-on-hi:var(--paper-2)"):
        assert pair in rule, pair
    assert re.search(r"body\.jv-site\.welcoming:not\(\.th-ink\):not\("
                     r"\.th-paper\)\{\s*background:var\(--paper-2\);\}", css)
    # the scene's rings are the scheme's accent, not a fixed amber
    block = css[css.index("/* ---- Home's introduction"):]
    block = block[:block.index("/* the doors and a side's buttons, in the page's")]
    assert "rgba(239,159,39" not in block
    assert "rgba(239,159,39," not in _section().replace(
        "||[239,159,39]", "")


def test_only_a_first_visit_plays_by_itself():
    sec = _section()
    first = sec[sec.index("function firstVisit(){"):]
    first = first[:first.index("\n    }\n")]
    # no introduction played, no tour seen, no door pressed: every sign
    # of an earlier visit (and the browser suites, which all set the tour
    # flags, are never met by it)
    for key in ("KEY", "'plotline-tour'", "'plotline-tour-editor'",
                "'junoview:home-side'"):
        assert f"!localStorage.getItem({key})" in first, key
    assert "var KEY='junoview:intro'" in sec
    # nor by somebody who follows a link to a file
    assert "if(!firstVisit()||/^#\\/?open\\//.test(initialHash)) return;" in sec
    assert ("if(!btn||!document.body.classList.contains('jv-site')) return;"
            in sec)
    due = sec[sec.index("function due(){"):]
    assert "document.hidden" in due
    assert "$('.welcome-jump.chosen')" in due
    assert due.index("localStorage.setItem(KEY,'1')") < due.index("play();")


def test_it_is_never_in_the_way():
    sec = _section()
    css = assets.load("css/app.css")
    assert re.search(r"\.jvi-layer\{[^}]*pointer-events:none", css)
    # the scene lives in Home's own box: positioning the first screen's
    # grid instead would pull the version off the window's corner
    assert "var host=$('#welcome')," in sec
    assert not re.search(r"\.welcome-top\{[^}]*position:relative", css)
    assert "layer.setAttribute('aria-hidden','true');" in sec
    down = sec[sec.index("document.addEventListener('pointerdown'"):]
    down = down[:down.index("},true);")]
    assert "t.closest('button,a,input" in down and "stop();return;" in down
    assert down.rstrip().endswith("suck(true);")
    resize = sec[sec.index("window.addEventListener('resize'"):]
    resize = resize[:resize.index("});")]
    assert "if(innerWidth!==run.w){stop();return;}" in resize
    assert "run.layer.style.transform=" in resize
    assert "if(!onHome()){stop();return;}" in lift_fn(sec, "at")


def test_one_scene_moves_and_all_for_everyone():
    """Only first-time visitors get the scene, and it plays automatically
    on the first visit; the browser remembers that it has been seen. Some
    systems ask every page for reduced motion (Windows' Animation effects
    off), and a fading version given there would show no movement: the
    first visit's own play and a press of the full stop are one scene,
    moves and all, whatever the setting."""
    sec = _section()
    css = assets.load("css/app.css")
    assert "prefers-reduced-motion" not in sec
    assert "still" not in re.sub(r"/\*.*?\*/", "", sec, flags=re.S)
    assert "jvi-still" not in css
    assert "function play(){" in sec
    assert "if(run){suck(true);return;}\n      play();" in sec
    assert "APP.introPlay=function(){return play();};" in sec
    # the first visit plays it once, and the browser keeps that it has
    due = sec[sec.index("function due(){"):]
    assert due.index("localStorage.setItem(KEY,'1')") < due.index("play();")
    assert "!localStorage.getItem(KEY)" in sec


def test_the_site_rules_stay_on_the_site():
    css = assets.load("css/app.css")
    block = css[css.index("/* ---- Home's introduction"):]
    block = block[:block.index("/* the doors and a side's buttons, in the page's")]
    for m in re.finditer(r"([^{}]*)\{", block):
        for sel in m.group(1).split(","):
            sel = sel.split("*/")[-1].strip()
            for app_cls in (".wk-door", ".welcome-top"):
                if app_cls in sel:
                    assert sel.startswith("body.jv-site"), sel


def _run(src: str) -> object:
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "intro.js"
        p.write_text(src, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_an_arrow_lands_on_its_mark():
    sec = _section()
    lib = "\n".join(lift_fn(sec, n) for n in ("f1", "arrowPaths"))
    got = _run(lib + """
var ar=arrowPaths(100,50,140,300,14);
console.log(JSON.stringify({body:ar.body,head:ar.head}));
""")
    assert got["body"].startswith("M100 50 C") and \
        got["body"].endswith(" 140 300")
    # the head's two strokes meet on the mark
    assert " L140 300 L" in got["head"]
