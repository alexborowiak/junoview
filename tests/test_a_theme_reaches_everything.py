"""A theme reaches everything.

Slide half: a slide needs a single colour context. A deck colour must reach
an object whatever the object's own CSS rule reads, --tk-* must be written
beyond the canvas slide, the page is lit (.page-light) per slide rather than
once per container from whichever page is handy, and the JS renderers (the
chart, the .pptx writer, the thumbnails, the drawing tools) must not keep
literals of their own ('#ff6b57', '#8aa0b0', '#dbe6ee').

App half: a rule must not paint a token face with a literal ink, or a
literal face with a token ink, or only one of the two moves with the scheme
(white on white in Light, navy rulers in Warm).

The arithmetic for the CSS lives in theme_pairs.py; the browser checks are
in test_a_theme_reaches_everything_in_a_browser.py (opt-in).
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

import theme_pairs as tp
from junoview import assets

TEXT = 4.5

# Selectors that sit on a surface of their own that no scheme changes --
# the model cannot see a parent's face, so it is told which one it is.
FIXED_GROUNDS = {
    # the spotlight's close button, on its black backdrop (.jv-spot-wrap)
    ".jv-spot-x": "#000000",
}


def _deck():
    return assets.deck_js()


def _code(js: str) -> str:
    """The script without its comments: a comment that names the old
    line (to say why it is gone) is not the old line."""
    return re.sub(r"/\*.*?\*/", "", js, flags=re.S)


def _css(name: str) -> str:
    return assets.load(f"css/{name}")


# ------------------------------------------------- the app half: the CSS


def test_every_ink_reads_on_its_face_in_every_scheme():
    """Every rule that paints both an ink and a face, resolved in all twelve
    schemes with each scheme's own overrides applied, reads at 4.5:1 or
    better. Light inks and rules that paint their own face are included."""
    tables = tp.scheme_tables()
    pins = tp.slide_pins()
    bad = []
    for sel, ents in tp.pairs().items():
        if not any(not g for g, _d, _f in ents):
            continue
        for scheme, t in tables.items():
            ink, face = tp.effective(ents, scheme)
            if not ink or not face or ink.lower() in (
                    "inherit", "currentcolor", "transparent"):
                continue
            tt, grounds = tp.context(sel, t, pins)
            if sel in FIXED_GROUNDS:
                grounds = (FIXED_GROUNDS[sel],)
            r = tp.measure(ink, face, tt, grounds)
            if r is not None and r < TEXT:
                bad.append(f"{r:.2f}:1 {scheme:14} {sel}  "
                           f"[{tp.kind(ink)} ink {ink} on "
                           f"{tp.kind(face)} face {face}]")
                break
    assert not bad, (
        "these rules pair an ink and a face that do not move together "
        "(or a scheme value that does not read on its own tint) -- take "
        "both from the scheme: --chrome-ink/-2/-3 on --chrome-N faces, "
        "--surface-hover/--surface-active for a hover wash, --on-accent "
        "on an accent fill, a hue mixed with --chrome-ink for a coloured "
        "word:\n  " + "\n  ".join(sorted(bad)))


# what a literal ink with no face of its own may legitimately sit on
NOFACE_FIXED = (
    ".ho-",                 # the handout sheet: white paper, every scheme
    ".sw.sw-custom",        # the "+" on a colour swatch, shadowed
    ".pane.filled .pane-t",  # a title over the pane's picture, shadowed
    ".slide-head",          # page furniture: on the slide, pinned palette
    ".deck-drawer",         # the reader deck's drawer: a fixed navy face
)


def test_no_editor_rule_writes_a_literal_ink_for_a_scheme_it_cannot_see():
    """A literal ink with no face of its own inherits the panel it sits in,
    and that panel is the scheme's, so in every scheme such an ink must
    still read (for example #dbe7ef on Light's white, or #54677a on Neutral
    dim's grey, would not)."""
    tables = tp.scheme_tables()
    bad = []
    for sel, ents in tp.pairs().items():
        if not any(not g and f == "css/deck.css" for g, _d, f in ents):
            continue
        if tp.SLIDE_SEL.search(sel) or any(x in sel for x in NOFACE_FIXED):
            continue
        for scheme, t in tables.items():
            ink, face = tp.effective(ents, scheme)
            if not ink or face is not None or tp.kind(ink) != "lit":
                continue
            if not re.fullmatch(r"#[0-9a-fA-F]{3,8}|white|black",
                                ink.strip()):
                continue
            r = tp.measure(ink, "transparent", t)
            if r is not None and r < TEXT:
                bad.append(f"{r:.2f}:1 {scheme:14} {sel}  {ink}")
                break
    assert not bad, (
        "literal inks with no face, unreadable on some scheme's panels -- "
        "use --chrome-ink, --chrome-ink-2, --chrome-ink-3 (or a hue "
        "mixed with --chrome-ink):\n  " + "\n  ".join(sorted(bad)))


def test_the_ink_on_an_accent_reads_in_every_scheme():
    """F03: Dark set --on-accent #ffffff on #58c4db -- 2.03:1 on every
    filled primary button of the default theme, while every other dark
    scheme had a dark ink there. The contract test only checked that the
    token existed."""
    for scheme, t in tp.scheme_tables().items():
        for ink, face in (("var(--on-accent)", "var(--accent)"),
                          ("var(--on-accent-deep)", "var(--accent-deep)")):
            r = tp.ratio(tp.resolve(ink, t), tp.resolve(face, t))
            assert r >= TEXT, f"{scheme}: {ink} on {face} is {r:.2f}:1"


def test_amber_is_a_scheme_token_and_reads_as_words():
    """F23: --amber was a literal on `*`, so it was set on every element
    and no scheme could re-ink it: 2.1-2.5:1 on every light face. It is
    on :root now with each scheme saying its own, darker in the light
    ones -- and it holds no var(), so it needs no per-element resolution
    (the reason the universal rule exists at all)."""
    core = tp.strip_comments(_css("core.css"))
    star = "".join(b for s, b in tp.rules(core) if s.strip() == "*")
    assert "--amber" not in star
    for scheme, t in tp.scheme_tables().items():
        for ground in ("var(--paper)", "var(--chrome-1)", "var(--chrome-2)"):
            r = tp.ratio(tp.resolve("var(--amber)", t),
                         tp.resolve(ground, t))
            assert r >= TEXT, f"{scheme}: --amber on {ground} {r:.2f}:1"


def test_the_universal_rule_did_not_grow():
    """The `*` rule resolves its declarations on every element. It exists for
    --cyan (which must resolve per element, see core.css) and carries the
    font stacks, so it must not gain anything else, for speed."""
    core = tp.strip_comments(_css("core.css"))
    star = [b for s, b in tp.rules(core) if s.strip() == "*"]
    names = set()
    for b in star:
        names |= set(re.findall(r"(--[a-z0-9-]+)\s*:", b))
    assert names <= {"--cyan", "--cyan-deep", "--sans", "--mono",
                     "--serif", "--rad", "--rail-w"}, names


def test_a_pressed_menu_row_keeps_its_fill_ink():
    """F12: body.light .dc-mi{color:var(--ink-2)} (0,2,1) beat
    .dbtn[aria-pressed="true"] (0,2,0), so Present > Every slide was dark
    words on the dark accent-deep fill (1.02:1 in Warm)."""
    app = _css("app.css")
    assert "body.light .dc-mi{" not in app
    assert 'body.light .dc-mi:not([aria-pressed="true"]){' in app
    deck = _css("deck.css")
    assert ('.dbtn.dc-mi[aria-pressed="true"]{color:var(--on-accent-deep'
            in deck)


def test_hover_inks_on_an_accent_fill_come_from_the_scheme():
    """F02: the Present buttons hovered to #04222b on whatever the accent
    was -- 2.1:1 on High contrast light's dark teal."""
    for name in ("app.css", "deck.css", "core.css"):
        css = tp.strip_comments(_css(name))
        assert "#04222b" not in css.replace("--on-accent:#04222b", ""), name


def test_the_file_bar_hover_has_a_light_answer():
    """F01: .nb-filebar was left out of the light hover override, so
    Find / Info / Reload hovered white on white."""
    app = _css("app.css")
    assert "body.light .nb-filebar .toggle:hover{" in app


def test_the_history_select_is_themed():
    """F22: History's "compare with" was the browser's grey box in every
    scheme; the browser's own controls also follow the scheme now."""
    deck = tp.strip_comments(_css("deck.css"))
    rule = re.search(r"\.dh-vssel\{([^}]*)\}", deck).group(1)
    assert "var(--input-bg)" in rule and "var(--chrome-ink)" in rule
    core = _css("core.css")
    assert "body:not(.light) :is(select,input,textarea){color-scheme:dark;}" \
        in core
    assert "body.light :is(select,input,textarea){color-scheme:light;}" \
        in core


# ------------------------------------------- the slide half: the CSS


def test_a_slide_carries_its_own_colours():
    """R1/R2: the slide had no colour of its own, so a table and a
    notebook output inherited the editor's chrome (and, in the show, the
    app scheme's reader palette). Every picture of a slide is its own
    context now: the deck's Body text, and the reader and chrome palette
    pinned to the page's own."""
    deck = tp.strip_comments(_css("deck.css"))
    base, light = tp.slide_pins()
    for k in ("--paper", "--paper-2", "--ink-2", "--chrome-0",
              "--chrome-1", "--chrome-ink", "--sl-accent"):
        assert k in base, k
    for k in ("--paper", "--paper-2", "--ink-2", "--sl-accent"):
        assert k in light, k
    assert ".slide{color:var(--tk-ink,#fff);" in deck
    assert ".slide.page-light{color:var(--tk-ink,#1b2733);}" in deck
    assert ".mini-diagram{color:var(--tk-ink,#dbe6ee);}" in deck
    # the chrome palette inside a slide is the dark page's, so the editor's
    # remaining bare hints there (an empty book) are told what they sit on
    # when the page is light
    hint = [s for s, b in tp.rules(deck)
            if ".page-light .an-flipempty" in s][0]
    assert ".page-light .an-item.an-text .an-tx:empty::before" not in hint
    # the eyebrow is the deck's accent, not the app's
    assert re.search(r"\.slide-titlefree \.ttl-eyebrow\{[^}]*"
                     r"color:var\(--sl-accent\)", deck)


def test_a_thumbnail_wears_the_deck_not_the_app():
    """F04/R5: body.light .mini-tx{color:var(--ink)} re-inked every
    thumbnail with the APP's ink (1.13:1 on the navy slide), and a mini
    table was the literal #dbe6ee whatever the theme said."""
    app = tp.strip_comments(_css("app.css"))
    assert "body.light .mini-tx" not in app
    deck = tp.strip_comments(_css("deck.css"))
    assert ".mini-it.is-tbl{color:#" not in deck
    assert "border:.5px solid var(--tbl-line,currentColor)" in deck


def test_the_page_is_lit_per_page_not_per_container():
    """R6/R7: .page-light was toggled on #deck from the current slide
    (every thumbnail lit for the slide you stood on) and on the print root
    from the DECK's page (a white slide printed white words). Each page
    is lit for itself, in slideContext."""
    js = _code(_deck())
    assert "deckEl.classList.toggle('page-light'" not in js
    assert "root.classList.toggle('page-light'" not in js
    assert "slideContext(slideEl,s);" in js          # every real slide
    assert "slideContext(d,s);" in js                # every thumbnail
    # the print page takes the master's background too (pageBgOf)
    assert ("slideEl.style.setProperty('background',pageBgOf(s),"
            "'important');") in js


# ---------------------------------------- the slide half: one resolver


def test_no_renderer_keeps_its_own_default_colour():
    """The chart, the .pptx, the strip, the arrows and the freehand pen must
    not each keep a literal for "no colour". A colourless shape follows
    Lines and edges, and they all ask defaultLine/slideLook."""
    js = _code(_deck())
    for pat in (r"tokVal\(a\.color\)\|\|'#", r"a\.color\|\|'#ff6b57'",
                r"\|\|'#ff6b57'\)", r"var ink=pageIsLight\("):
        assert not re.search(pat, js), pat
    # the coral and the page greys are said once, inside defaultLine
    body = re.search(r"function defaultLine\(a,s\)\{(.*?)\n  \}", js,
                     re.S).group(1)
    assert "'#ff6b57'" in body and "'#8aa0b0'" in body
    assert js.count("return '#ff6b57';") == 1
    # a chart's words, rules and series are the slide's
    assert "var lk=slideLook(s||paintSlide||null);" in js
    assert "var pal=chartPalette();" in js
    assert "CHART_PALETTE[i%CHART_PALETTE.length]);" not in js


def test_new_shapes_are_usable_but_still_follow_the_theme():
    """An ordinary shape is visible on arrival, using theme tokens; line
    icons, arrows and drawings remain colourless and theme-driven."""
    js = _deck()
    start = js.index("    var a=(kind==='rect')")
    end = js.index("    var boxed=(a.k==='rect'", start)
    born = js[start:end]
    assert "color:newIcon?undefined:'@accent'" in born
    # a bracket, a brace or an arc is a line too
    assert "fillc:(newIcon||newLine)?undefined:'@accent'" in born
    assert "color:'#" not in born


# ------------------------------------------ the JS, run (node/Electron)


def _run(fns: tuple[str, ...], vars_: tuple[str, ...], script: str):
    from helpers_js import js_engine, lift_fn, lift_var, shapes_js
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    src = _deck()
    pre = shapes_js() + "\n".join(
        [lift_var(src, v) for v in vars_]
        + [lift_fn(src, f) for f in fns]) + "\n"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(pre + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        return json.loads([ln for ln in r.stdout.splitlines()
                           if ln.startswith("{") or ln.startswith("[")][-1])


_LOOK = (
    ("tokRef", "tokVal", "tokDefaults", "tokens", "pageIsLight",
     "deckPageBg", "pageBgOf", "tokOwn", "slideLook", "defaultLine",
     "strokeCol", "tableLine", "deckFace"),
    ("TOKENS_DEFAULT", "TOKENS_LIGHT", "PAGE_BGS", "LOOK_LIT",
     "OLD_LINE_GREY"),
    """
    var PAGE_BG_LIGHT={};
    PAGE_BGS.forEach(function(q){PAGE_BG_LIGHT[q[0]]=!!q[2];});
    var paintSlide=null,cur=0,MASTERS={m1:{bg:'#ffffff'}};
    function sectionColorFor(){return '';}
    function mastOf(s){return s&&s.mast?MASTERS[s.mast]:null;}
    var STYLES={};
    function styleDef(id){return STYLES[id]||null;}
    """)


def test_a_slide_look_is_the_deck_s_answer_for_its_own_page():
    """slideLook: the deck's colour once one has been chosen, else the
    default of this slide's page: slide, then master, then deck."""
    fns, vs, pre = _LOOK
    got = _run(fns, vs, pre + """
      var out={};
      var pres={tokens:{c:{}},slides:[{},{bg:'#ffffff'},{mast:'m1'}]};
      out.plain=slideLook(pres.slides[0]);
      out.white=slideLook(pres.slides[1]);
      out.master=slideLook(pres.slides[2]);
      pres.tokens.c={ink:'#00ff00',line:'#ffff00',quiet:'#ff8800',
        heading:'#ff00ff'};
      out.themed=slideLook(pres.slides[1]);
      STYLES.body={font:'serif'};
      out.font=slideLook(pres.slides[0]).font;
      console.log(JSON.stringify(out));
    """)
    assert got["plain"]["ink"] == "#ffffff" and not got["plain"]["light"]
    assert got["white"]["light"] and got["white"]["ink"] == "#1b2733"
    assert got["white"]["chartInk"] == "#0b141d"
    # a master's white background lights its wearers (R7)
    assert got["master"]["light"] and got["master"]["page"] == "#ffffff"
    t = got["themed"]
    assert (t["ink"], t["heading"], t["quiet"]) == (
        "#00ff00", "#ff00ff", "#ff8800")
    assert t["grid"] == "#ffff0033" and t["axis"] == "#ffff00"
    assert got["font"] == "serif"


def test_a_colourless_stroke_follows_lines_and_edges_everywhere():
    """defaultLine serves every renderer: coral (shape, arrow) and the page's
    grey (line, drawing) on a deck nobody recoloured, and the deck's Lines
    and edges once it has one, for the arrow too."""
    fns, vs, pre = _LOOK
    got = _run(fns, vs, pre + """
      var pres={tokens:{c:{}},slides:[{},{bg:'#ffffff'}]};
      var out=[];
      [{k:'rect'},{k:'arrow'},{k:'arrow',nohead:1},{k:'draw'}].forEach(
        function(a){out.push(strokeCol(a,pres.slides[0]),
                             strokeCol(a,pres.slides[1]));});
      pres.tokens.c={line:'#ffff00'};
      [{k:'rect'},{k:'arrow'},{k:'draw'},{k:'rect',color:'@warm'}]
        .forEach(function(a){out.push(strokeCol(a,pres.slides[0]));});
      // a table: its own line, else the deck's once chosen, else its words
      out.push(tableLine({}),tableLine({color:'#123456'}),
               tableLine({line:'#abcdef'}));
      pres.tokens.c={};
      out.push(tableLine({}));
      // a line or drawing made by an older version carries
      // the grey its tool stamped at birth -- it is that stamp, not a
      // pick (neither grey is a swatch); a shape's coral may be a pick
      var old=[{k:'draw',color:'#8aa0b0'},{k:'arrow',nohead:1,
        color:'#44525C'},{k:'arrow',nohead:1,color:'#8aa0b0'},
        {k:'rect',color:'#ff6b57'},{k:'arrow',color:'#8aa0b0'},
        {k:'draw',color:'#123456'}];
      old.forEach(function(a){out.push(strokeCol(a,pres.slides[0]));});
      out.push(strokeCol(old[1],pres.slides[1]));
      pres.tokens.c={line:'#ffff00'};
      old.forEach(function(a){out.push(strokeCol(a,pres.slides[0]));});
      console.log(JSON.stringify(out));
    """)
    assert got[:8] == ["#ff6b57", "#ff6b57", "#ff6b57", "#ff6b57",
                       "#8aa0b0", "#44525c", "#8aa0b0", "#44525c"]
    assert got[8:12] == ["#ffff00", "#ffff00", "#ffff00", "#ff6b57"]
    assert got[12:16] == ["#ffff00", "", "#abcdef", ""]
    # no theme: the old greys draw as the page's own grey, as before
    assert got[16:23] == ["#8aa0b0", "#8aa0b0", "#8aa0b0", "#ff6b57",
                          "#8aa0b0", "#123456", "#44525c"]
    # a theme's Lines and edges reaches them; a coral shape, an arrow
    # with a head that was given the grey, and a real pick stay
    assert got[23:] == ["#ffff00", "#ffff00", "#ffff00", "#ff6b57",
                        "#8aa0b0", "#123456"]


def test_a_chart_draws_its_series_in_the_deck_palette():
    """A chart's series use the deck's Accent/Warm/Lift/Calm once a theme
    names them, not CHART_PALETTE stamped into each series. A series' own
    colour still wins, and one equal to the built-in colour at its own place
    counts as the palette's (what chartFromRows used to stamp)."""
    got = _run(("tokens", "tokDefaults", "tokOwn", "chartPalette",
                "seriesColor", "seriesOwn", "tokVal", "tokRef",
                "pageIsLight", "pageBgOf", "deckPageBg"),
               ("TOKENS_DEFAULT", "TOKENS_LIGHT", "CHART_PALETTE",
                "PAGE_BGS", "SECTION_HUES"), """
      var PAGE_BG_LIGHT={};
      PAGE_BGS.forEach(function(q){PAGE_BG_LIGHT[q[0]]=!!q[2];});
      var paintSlide=null,cur=0;
      function sectionColorFor(){return '';}
      function mastOf(){return null;}
      var pres={tokens:{c:{}}};
      var out=[];
      out.push(seriesColor({},0),seriesColor({},1));
      pres.tokens.c={accent:'#00ffff',warm:'#ff0000',lift:'#aa55ff',
        calm:'#0088ff'};
      out.push(seriesColor({},0),seriesColor({},1),seriesColor({},3),
        seriesColor({color:'#4fb3d9'},0),seriesColor({color:'#123456'},0),
        seriesColor({color:'@calm'},1));
      // a colour PICKED in the chart pane is the
      // author's even where it equals the built-in one at its place
      out.push(seriesColor({color:'#f0a848',own:1},1));
      // ...and the fifth and sixth: the built-in pair is for a dark
      // page; on a light page, the same hues' light-page partners
      out.push(chartPalette().slice(4));
      pres.tokens.c.page='#eef1f4';
      out.push(chartPalette().slice(4));
      paintSlide={bg:'#0b141d'};
      out.push(chartPalette().slice(4));
      console.log(JSON.stringify(out));
    """)
    assert got[:8] == ["#4fb3d9", "#f0a848", "#00ffff", "#ff0000",
                       "#0088ff", "#00ffff", "#123456", "#0088ff"]
    assert got[8] == "#f0a848"
    assert got[9] == ["#b39ddb", "#f2d16b"]              # dark deck page
    assert got[10] == ["#5d3aa8", "#7a5a00"]             # Business's page
    assert got[11] == ["#b39ddb", "#f2d16b"]             # its dark slide


def test_a_styled_box_takes_the_destination_s_style():
    """R9: a Heading 1 pasted from an Editorial deck kept Editorial's
    box, edge and serif. What the box wore because of its style is
    re-stamped from the deck it lands in; what it said for itself is
    kept."""
    fmt = assets.load("js/deck/30-format-bar.js")
    assert "if(otherDeck) restampStyle(cp,clipOwn[n]);" in fmt
    got = _run(("applyStyleTo", "styleOwnFields", "restampStyle", "deep"),
               ("STYLE_MORE", "STYLE_BAKED"), """
      var DEFS={src:{h1:{size:5,b:1,font:'serif',color:'@heading',
                         bg:'@surface',bdc:'@line'}},
                dst:{h1:{size:6,b:1,color:'@heading'}}};
      var deck='src';
      function styleDef(id){return DEFS[deck][id]||null;}
      var a={k:'text',style:'h1',text:'Hi'};applyStyleTo(a,'h1');
      a.i=1;            // the box's own italic
      a.color='#ff0000';  // ...and its own colour
      var own=styleOwnFields(a);
      deck='dst';
      var cp=JSON.parse(JSON.stringify(a));restampStyle(cp,own);
      console.log(JSON.stringify({own:Object.keys(own).sort(),cp:cp}));
    """)
    assert got["own"] == ["color", "i"]
    cp = got["cp"]
    assert cp["size"] == 6 and cp["b"] == 1          # the destination's
    assert "font" not in cp and "bg" not in cp and "bdc" not in cp
    assert cp["i"] == 1 and cp["color"] == "#ff0000"  # the box's own


# ------------------------------------------------- the app half: JS


def test_the_editor_zone_leaves_with_the_editor():
    """F19: in Colourful the reader's accent was whichever editor tab had
    been used last, because the zone stayed on body after the editor
    closed. It is worn while the editor is in use, and only then."""
    app = assets.app_js()
    body = re.search(r"function zoneLive\(\)\{(.*?)\n  \}", app,
                     re.S).group(1)
    for cls in ("deck-open", "picking", "creating-docs"):
        assert f"'{cls}'" in body
    assert "?themeZoneNow:''" in body


def test_a_saved_scheme_is_on_the_body_before_the_first_paint():
    """F20: app.js is inlined at the END of the body, so a saved Warm
    painted the whole page Dark first (FCP 448 ms, Warm at 1205 ms at 4x
    CPU). The line of script at the top of the body sets the same classes
    -- generated from app.js's SCHEMES, so it cannot drift -- and running
    it gives exactly what applyScheme would."""
    from helpers_js import js_engine
    from junoview.render.page import (
        render_page,
        scheme_boot_js,
        scheme_classes,
        scheme_default,
    )
    app = assets.app_js()
    ids = re.findall(r"\[\s*'([a-z-]+)'\s*,\s*(?:null|'[^']*')",
                     app[app.index("var SCHEMES=["):
                         app.index("];", app.index("var SCHEMES=["))])
    assert set(scheme_classes()) == set(ids) - {"system", "time"}
    from junoview.notebook.loader import load_doc
    root = Path(__file__).resolve().parent.parent
    page = render_page(
        [load_doc(root / "examples" / "example_climate_analysis.ipynb")])
    body = page.index("</head>")
    assert 0 < page.index(scheme_boot_js()) - body < 200
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    # [saved scheme, old light/dark key, system is light, picked in the
    # Theme menu]
    cases = json.dumps([[s, None, False, True] for s in scheme_classes()]
                       + [[None, "light", False, False],
                          [None, None, False, False],
                          [None, "dark", False, False],
                          ["dark", "dark", False, False],
                          ["system", None, True, True],
                          ["system", None, False, True],
                          ["nonsense", None, False, True]])
    script = ("var out={},CASES=" + cases + """;
      CASES.forEach(function(kase){
        var store={};if(kase[0]!==null) store['plotline-scheme']=kase[0];
        if(kase[1]) store['plotline-theme']=kase[1];
        if(kase[3]) store['plotline-scheme-picked']='1';
        globalThis.localStorage={getItem:function(k){
          return store.hasOwnProperty(k)?store[k]:null;}};
        globalThis.window=globalThis;
        globalThis.matchMedia=function(){return {matches:kase[2]};};
        globalThis.document={body:{className:'files-top'}};
        (function(){""" + scheme_boot_js() + """})();
        out[JSON.stringify(kase)]=document.body.className;
      });
      console.log(JSON.stringify(out));
    """)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        got = json.loads(r.stdout.strip().splitlines()[-1])
    def key(*c):
        return json.dumps(list(c), separators=(",", ":"))
    for sid, cls in scheme_classes().items():
        want = ("files-top " + cls).strip()
        assert got[key(sid, None, False, True)] == want, sid
    assert got[key(None, "light", False, False)] == "files-top light"
    # a first visit gets Ink and amber (app.js's DEFAULT_SCHEME), and so does
    # a 'dark' that was only ever the old default saved on load; Dark picked
    # in the Theme menu stays Dark (above)
    assert scheme_default() == "ink"
    assert got[key(None, None, False, False)] == "files-top th-ink"
    assert got[key(None, "dark", False, False)] == "files-top th-ink"
    assert got[key("dark", "dark", False, False)] == "files-top th-ink"
    assert got[key("dark", None, False, True)] == "files-top"
    assert got[key("system", None, True, True)] == "files-top light"
    assert got[key("system", None, False, True)] == "files-top"
    assert got[key("nonsense", None, False, True)] == "files-top"


# ---- Stylesheet and border checks ----


def _flat(css: str) -> str:
    """The stylesheet without comments or line breaks inside a rule."""
    return re.sub(r"\n\s*", "", tp.strip_comments(css))


def _sels(sel: str) -> list[str]:
    """A selector list split at its top-level commas (not inside :is)."""
    out, depth, cur = [], 0, ""
    for ch in sel:
        if ch == "," and not depth:
            out.append(cur.strip())
            cur = ""
            continue
        depth += (ch == "(") - (ch == ")")
        cur += ch
    return out + [cur.strip()]


def _spec(sel: str) -> tuple[int, int, int]:
    """A selector's specificity, enough for the rules below: ids,
    classes/attributes/pseudo-classes (an :is() counts its heaviest
    argument, :not() its argument), element names."""
    def one(s: str) -> list[int]:
        out = [0, 0, 0]
        for m in re.finditer(r":(is|not|where)\(([^()]*)\)", s):
            if m.group(1) != "where":
                best = max((one(a.strip()) for a in m.group(2).split(",")),
                           default=[0, 0, 0])
                out = [x + y for x, y in zip(out, best, strict=True)]
        s = re.sub(r":(is|not|where)\([^()]*\)", " ", s)
        out[0] += len(re.findall(r"#[\w-]+", s))
        out[1] += len(re.findall(r"\.[\w-]+|\[[^\]]*\]|:(?!:)[\w-]+", s))
        out[2] += len(re.findall(r"(?:^|[\s>+~])([a-z][\w-]*)", s))
        return out
    return tuple(one(sel))


def test_a_note_on_a_slide_is_the_slide_s_not_the_reader_s():
    """Review 1: `body:not(.light) .note` (app.css, for custom views)
    outranked every note rule in deck.css, so under the Dark scheme a
    note frame on a slide was the reader's #c4d0da on its white paper
    (1.5:1) and a markdown cell placed as slide copy ignored Body text.
    The slide's own rules must outrank the reader's, on both pages."""
    app = _flat(_css("app.css"))
    deck = _flat(_css("deck.css"))
    reader = [s for s, _ in tp.rules(app) if "body:not(.light) .note" in s]
    assert reader, "the reader's dark note rule moved: re-check this"
    top = max(_spec(x) for s in reader for x in _sels(s) if ".note" in x)
    want = {".slide :is(.an-cell,.slide-fig,.spane) .note":
            "var(--nb-tx,var(--output-ink-2))",
            ".page-light .an-cell .note": "var(--nb-tx,#1b2733)",
            ".slide .an-auto-note .note": "var(--nb-tx,var(--tk-ink,#fff))",
            ".page-light .an-auto-note .note":
            "var(--nb-tx,var(--tk-ink,#1b2733))"}
    got = {}
    for s, b in tp.rules(deck):
        for x in _sels(s):
            if x in want:
                got[x] = tp.decls(b).get("color")
    assert got == want, got
    for sel in want:
        assert _spec(sel) >= (0, 3, 0) and _spec(sel) > _spec(
            "body:not(.light) .note"), sel
    # a caption in a note is the note's words, over the reader's rule
    cap = ".slide :is(.an-cell,.slide-fig,.spane) .note .caption"
    assert cap + ",.mini-diagram .an-cell .note .caption{color:inherit;}" \
        in deck
    assert _spec(cap) > top, (_spec(cap), top)
    # the auto-note's rules come after the frame's, at the same weight
    assert deck.index(".slide .an-auto-note .note") > deck.index(
        ".slide :is(.an-cell,.slide-fig,.spane) .note")
    assert deck.index(".page-light .an-auto-note .note") > deck.index(
        ".page-light .an-cell .note{")


def test_a_thumbnail_s_printout_has_the_dark_page_s_colours():
    """Review 4: a thumbnail does draw a frame's printout (miniCell puts
    framePart's output in it), and with the pin trimmed it inherited the
    strip's #dbe6ee on the light schemes' #eef2f6 paper (1.15:1). Only
    the cell boxes pay for the literal, and the light page's rule, later
    at higher weight, still wins on a white slide."""
    deck = _flat(_css("deck.css"))
    rule = (".mini-it.is-cell pre.result,.mini-it.is-cell pre.stream{"
            "background:#0b141d;border-color:#1a2a38;color:#c4d0da;}")
    assert rule in deck
    lit = ".page-light .an-cell pre.result,.page-light .an-cell pre.stream{"
    # the same weight: the light page's, coming later, wins
    assert deck.index(rule) < deck.index(lit)
    assert _spec(".page-light .an-cell pre.result") == _spec(
        ".mini-it.is-cell pre.result")
    assert tp.ratio(tp.resolve("#c4d0da", {}),
                    tp.resolve("#0b141d", {})) >= TEXT


def test_a_frame_s_edge_is_valid_outside_a_slide():
    """Review 12: --sl-accent is declared on .slide only, so in a
    library or sorter preview the frame's border shorthand was invalid
    at computed-value time -- no border, and a strip thumbnail's text
    rewrapped by a pixel."""
    deck = _flat(_css("deck.css"))
    cell = [b for s, b in tp.rules(deck) if s.strip() == ".an-cell"][0]
    assert ("color-mix(in srgb,var(--sl-accent,var(--accent)) 36%,"
            "transparent)") in cell
    for s, b in tp.rules(deck):
        if s.strip().startswith(".mini") or s.strip() == ".an-cell":
            assert not re.search(r"var\(--sl-accent\)", b), s


def test_the_editor_s_marks_read_on_the_slide_they_sit_on():
    """Review 10: inside a slide the chrome palette is the PAGE's, so a
    Light-scheme grip lost its white ring on a navy slide, the build
    badge went brown on navy (2.8:1) and the outline was the light
    scheme's dark accent on navy (2.6:1). The ring and face are read on
    the stage; the badge is its own amber; the outline takes the
    scheme's soft accent on a dark page and -- the mirror, measured at
    1.5-2.3:1 in every dark scheme -- its deep accent on a white one."""
    deck = _flat(_css("deck.css"))
    assert (".deck-stage{--grip-ring:var(--chrome-0,#0b141d);"
            "--grip-face:var(--chrome-1,#0e1926);}") in deck
    for sel, want in ((".an-resize", "border:2px solid var(--grip-ring,"),
                      (".an-endpt", "border:2px solid var(--grip-ring,"),
                      (".an-rotate", "background:var(--grip-face,")):
        body = "".join(b for s, b in tp.rules(deck) if s.strip() == sel)
        assert want in body, sel
    badge = "".join(b for s, b in tp.rules(deck) if s.strip() == ".an-buildno")
    assert "background:#cf9a4e;color:#241a05;" in badge
    assert tp.ratio(tp.resolve("#241a05", {}), tp.resolve("#cf9a4e", {})) \
        >= TEXT
    assert ("body.light .deck.editing .deck-stage .slide:not(.page-light){"
            "--accent:var(--accent-soft);}") in deck
    assert ("body:not(.light) .deck.editing .deck-stage .slide.page-light{"
            "--accent:var(--accent-deep);}") in deck
    for scheme, t in tp.scheme_tables().items():
        if scheme in tp.LIGHT:
            r = tp.ratio(tp.resolve("var(--accent-soft)", t),
                         tp.resolve("#0b141d", t))
        else:
            r = tp.ratio(tp.resolve("var(--accent-deep)", t),
                         tp.resolve("#ffffff", t))
        assert r >= 3, f"{scheme}: the selection on the other page {r:.2f}:1"


def test_the_slide_furniture_is_the_deck_s_quiet():
    """Review 6: the slide number, header and footer read the chrome
    grey (now pinned by .slide) or a literal, and Quiet was never
    written onto the slide -- so they were #a8b7c4 / #5a6b78 under every
    theme. Quiet rides on --tk-quiet like the other colours (written
    only when it differs from the default: an untouched deck is
    byte-identical)."""
    js = _code(_deck())
    assert ("var TOK_CSS=['ink','page','surface','heading','line',"
            "'accent','quiet'];") in js
    deck = _flat(_css("deck.css"))
    want = {".slide-pageno": "var(--tk-quiet,var(--chrome-ink-2))",
            ".vpage .slide-pageno": "var(--tk-quiet,var(--chrome-ink-2))",
            ".page-light .slide-pageno": "var(--tk-quiet,#5a6b78)",
            ".slide-head": "var(--tk-quiet,var(--chrome-ink-2))",
            ".page-light .slide-head": "var(--tk-quiet,#5b6b78)"}
    got = {}
    for s, b in tp.rules(deck):
        for x in _sels(s):
            if x in want and "color" in tp.decls(b):
                got[x] = tp.decls(b)["color"]
    assert got == want, got


def test_a_slide_border_is_born_without_a_colour():
    """Review 9: Design > Background > Border stamped '#39a9c0' into
    each border at birth, and the canvas, the print and the .pptx fell
    back to the same literal -- so a border never followed the theme's
    Accent. It is born colourless and painted in the deck's Accent; the
    first chip of the colour row puts it back to that."""
    js = _code(_deck())
    assert "||'#39a9c0'};" not in js
    # a weight on a page with none is a Medium border of no colour
    assert ("      var b=x.border?{w:x.border.w,c:x.border.c}:{w:4};\n"
            "      if(w!=null) b.w=w;\n"
            "      if(c!=null){if(c) b.c=c; else delete b.c;}\n"
            "      if(!b.c) delete b.c;") in js
    assert "+(tokVal(bd.c||'@accent')||'#39a9c0'))" in js          # canvas
    assert "+'px '+(tokVal(s.border.c||'@accent')||'#39a9c0');" in js  # print
    assert "color:tokVal(ent.s.border.c||'@accent')||'#39a9c0'," in js  # pptx
    # the first chip of the border's colours is the deck's Accent
    assert ("    var ac=bgSw(m,'','Accent \\u2014 the presentation\\u2019s, "
            "follows the theme','bg-acc');") in js


def test_a_chart_series_picked_in_the_pane_is_the_author_s():
    """Review 3: the well wrote only the colour, and a colour equal to
    the built-in palette's at its place reads as the palette's -- so
    picking the old amber back for series 2 under a theme snapped to
    the theme's colour. A pick carries `own`, and keepLooks and the
    table refresh carry it over with the colour."""
    js = _code(_deck())
    assert "se.color=ci.value;se.own=1;" in js
    assert "if(s2){s2.color=ci.value;s2.own=1;}" in js
    assert "if(own[se.name]){se.color=own[se.name];se.own=1;}" in js
    assert "if(o.own){se.color=o.own;se.own=1;}" in js
    from junoview.notebook import deck_schema
    assert "`own`" in deck_schema.ANNOT_KINDS["chart"][1]


def test_a_colour_theme_keeps_what_a_box_said_for_itself():
    """Review 2: applying a colour theme re-stamped every styled box
    from its style, so a Heading 1 coloured red by hand and a Body box
    given an amber fill lost both (an untyped box and a shape kept
    theirs). The fields a box holds against its style are read before
    the registry changes and given back after; the rest of the theme
    still lands."""
    got = _run(("applyColourTheme", "restyleAll", "applyStyleTo",
                "styleOwnFields", "restampStyle", "deep", "keepDeckPage"),
               ("STYLE_MORE", "STYLE_BAKED"), """
      var REG={h1:{size:5,b:1,color:'@heading'},body:{size:3}};
      function styleDef(id){return REG[id]||null;}
      function deckStyles(){return REG;}
      function styleOrder(){return ['h1','body'];}
      function parentOf(){return '';}
      var STYLE_DEFAULTS={};
      function themeTakesPage(){return true;}
      function markDirty(){}
      function refresh(){}
      var THEME={id:'biz',tokens:{c:{page:'#eef1f4'}},
        styles:{h1:{color:'#1c3d6e',bg:'#d9dee5',bdc:'#b9c2cc'},
                body:{color:'#1f2933',bg:'#d9dee5',bdc:'#b9c2cc'}}};
      function colourThemeById(id){return id==='biz'?THEME:null;}
      var h1={k:'text',text:'Title'},body={k:'text',text:'Words'},
          plain={k:'text',text:'Other'};
      applyStyleTo(h1,'h1');applyStyleTo(body,'body');
      applyStyleTo(plain,'h1');
      h1.color='#e5484d';                // picked by hand
      body.bg=1;body.bgc='#f0a848';      // a hand fill
      var pres={tokens:{},slides:[{annots:[h1,body,plain]}]};
      var n=applyColourTheme('biz');
      console.log(JSON.stringify({n:n,h1:h1,body:body,plain:plain}));
    """)
    assert got["n"] == 3
    h1, body, plain = got["h1"], got["body"], got["plain"]
    assert h1["color"] == "#e5484d"                     # the author's red
    assert (h1["bgc"], h1["bdc"]) == ("#d9dee5", "#b9c2cc")  # the theme
    assert (body["bg"], body["bgc"]) == (1, "#f0a848")  # the author's fill
    assert (body["color"], body["bdc"]) == ("#1f2933", "#b9c2cc")
    assert (plain["color"], plain["bgc"]) == ("#1c3d6e", "#d9dee5")


def test_a_table_look_is_mixed_against_its_own_slide():
    """Review 5: the table looks read the DECK's page and ink, so on a
    slide with its own white background a Soft table's bands were mixed
    toward the dark deck page (#112934 under #1b2733 words, 1.1:1) and
    Strong's header was white on white -- canvas, strip, print and .pptx
    alike. The slide painted (or named) is the ground."""
    fns, vs, pre = _LOOK
    got = _run(fns + ("tableLook", "tblGround", "tblHex", "tblMix",
                      "tblContrast", "rgbOf", "relLum"), vs, pre + """
      var pres={tokens:{c:{}},slides:[{},{bg:'#ffffff'}]};
      var out={};
      ['soft','accent','ink'].forEach(function(id){
        var a={k:'table',tstyle:id};
        var L=tableLook(a,pres.slides[1]);
        paintSlide=pres.slides[1];
        var P=tableLook(a);paintSlide=null;
        out[id]={white:L,painted:P,dark:tableLook(a,pres.slides[0]),
          ink:tblGround(a,pres.slides[1]).ink,
          r:[tblContrast(L.band,tblGround(a,pres.slides[1]).ink),
             tblContrast(L.hd,L.hdInk)]};
      });
      console.log(JSON.stringify(out));
    """)
    for id_, o in got.items():
        assert o["white"] == o["painted"], id_      # paintSlide is the slide
        assert o["ink"] == "#1b2733", id_
        assert o["r"][0] >= TEXT and o["r"][1] >= TEXT, (id_, o)
        assert o["white"]["band"] != o["dark"]["band"], id_
    assert got["soft"]["white"]["band"] == "#e3f3f6"
    assert got["soft"]["dark"]["band"] == "#112934"     # unchanged there
    assert got["ink"]["white"]["hd"] == "#1b2733"
