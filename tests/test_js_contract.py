"""The contracts between the JS assets and everything around them.

The frontend is plain files with no build step, no bundler and no test
runner of its own -- which means nothing ever parses the JS before a
browser does, and nothing checks that the ids the scripts look up still
exist in the templates they run against. These tests are that missing
half. None of them *executes* any JavaScript; they read the files as
text and hold three cheap promises:

1. Every element id the scripts look up exists somewhere -- in a
   template, or on the curated list of ids the JS itself creates.
   deck.js in particular returns out of its entire IIFE if `#deck` is
   missing (deck.js:3-5), so a renamed id doesn't error: the deck
   feature silently vanishes.
2. The CDN pins agree. The service worker precaches Pyodide, MathJax
   and Plotly under *version-stamped* URLs; each of those versions is
   also pinned where it is loaded (web-loader.html, mathjax.html,
   app.js). ARCHITECTURE.md says "bump the two together" -- this test
   is what turns forgetting that red.
3. The JS actually parses, using whatever node happens to be around
   (including VS Code's Electron run as node, since dev machines here
   deliberately have no Node toolchain).
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ASSETS = Path(__file__).resolve().parent.parent / "src" / "junoview" \
    / "assets"
JS = ASSETS / "js"
HTML = ASSETS / "html"

# The documents app.js and deck.js actually run inside are assembled from
# these four templates (page.html is the static page, shell.html one
# notebook tab, deck.html the presentation builder, help.html the overlay).
TEMPLATES = ["deck.html", "page.html", "shell.html", "help.html",
             "mathjax.html"]   # spliced into page.html's <head>

# Ids the JS looks up that exist in no template because the JS builds the
# element itself at runtime. Curated by hand -- a new entry needs a note
# saying where the element is created, so the next reader can re-verify.
RUNTIME_IDS = {
    # Straighten, at the foot of Flip's menu (40 rotDegBoot)
    "fmt-rot-0",
    # the Match bar's parts and its "What is matched" pop-up, made the first
    # time a match waits (35 matchDockBuild)
    "md-keys-t", "md-multi", "md-say", "md-swap", "objmatch-dock-menu",
    # File control's pinned preview, there while a file is picked, and the
    # button over the files that pins it (57v2, 57v fdpViewBar)
    "fdp-pv", "fdp-pv-btn",
    # the Quick note caret's menu, made each time it opens (59g jnQuickMenu)
    # the label riding with a picture dragged from the project's list onto
    # the slide, made as the drag begins (57w pjtSlideMark)
    "pjt-ghost",
    # Apply to all's type list, made each time the dialog is drawn (40
    # buildWhat) and looked up by the dialog's one press-off closer
    "aa-typemenu",
    # the sheet a brand kit is changed on, made when it opens (42d
    # kitOpen), and Insert > Image's pictures of the kit (42c kitPicsOpen)
    "kit-close", "kit-rail", "kit-body", "kit-foot", "kit-fonts", "kit-pv",
    "kit-name-boxes", "kit-pics",
    # Motion path's menu, made each time it opens (48f mopMenu)
    "mop-menu",
    # an effect's directions, made each time they open (48a3 fxpDirMenu)
    "fx-dir-menu",
    # the Animation panel's button for Point out, made with the panel's
    # section each time it is drawn (48s cfgPoint)
    "cfg-point",
    # the sheet a slide is merged on, made when it opens (46d mgOpen)
    "mg-t", "mg-from", "mg-close", "mg-rail", "mg-frames", "mg-tools",
    "mg-list", "mg-say", "mg-undo", "mg-all", "mg-go",
    "help-report",       # render/page.py _report_link, in Help's heading
    # the Web page menu, made the first time it opens (53-web-page)
    "web-menu",
    # MathJax's own style sheet, which it makes as it first draws, and the
    # presenter window's copy of its rules (45 presMathsCss)
    "MJX-CHTML-styles", "jvp-mjx",
    # the page's own eye dropper, made when it opens (30-format-bar
    # cpSlideDrop)
    "cp-slidedrop",
    # the Story strip's verbs about the lit stop, made with the strip each
    # time it is drawn (56-story storyActs)
    "story-play", "story-in", "story-out",
    # the References pane's own controls, made the first time it is drawn
    # (23e-ref-pane rpSkel)
    "refp-q", "refp-in", "refp-bibbar", "refp-list", "refp-export", "refp-newbib",
    "refp-foot", "refp-preview", "ct-style",
    # File size's rows of what this browser keeps of the versions, and the
    # button that moves the older ones (60-saving fszKeptEl)
    "fsz-kept", "fsz-move",
    # a folder's front page (57v folderPage), made when opened
    "deck-folder", "fdp-col",
    "jv-cvd-defs",   # the colour-blind filters, made on first use
    "jv-tstyles",   # the word/paragraph styles sheet (15 tstylesApply)
    "lb-menu",   # a logbook's right-click menu (57h lbMenu)
    "lb-lit",    # dark words' lighter shades on a dark page (15 lbLitWords)
    "pfp-pop",   # a picture's details on All images (57w projImgPop)
    "pjt-nbpick",   # Figures from notebooks (57y projNbPick), made when opened
    # Move into project, beside Copy into project (57d binderAddDialog); a
    # project's page in the slide's place and its references' field
    # (57w-projects.js), made when opened
    "bp-move", "deck-pfile", "pfp-src",
    "pfp-col",   # the column of a project page (57w projPageDraw)
    "show-end",  # the black screen past the last slide (50 showEndSet)
    # the bar over a file another window is editing, and its Edit here
    # (57x-windows.js winBar), made the first time it is shown
    "win-bar", "win-bar-take",
    # the list under the caret as \ref{ is typed (41-refs.js refPopEl) and
    # Insert reference (refDlgEl), made when first shown
    "ref-pop", "ref-dlg",
    "lb-bmdlg",
    # Add reference (23d-cite-ui.js srcEl) and Insert citation's list
    # (citePickEl), made when first shown
    "src-dlg", "src-key", "src-said", "src-warn", "cite-pick",
    # Insert > Image's pop-up (45b-insert-picture.js picSrcEl) and From
    # files (picFilesEl), made when first shown
    "pic-src", "pic-pick",
    # Save to folder or photo album's menu and an album's Add pictures
    # (57y2-picture-albums.js picKeepAsk, albPick), made when asked for
    "pic-keep", "alb-pick",
    # Export view's print frame (app.js viewExportPrint), made per print
    "jv-vxprint",
    # a logbook's Headings pane (57h lbNavEl) and the group picker (57g
    # groupAddDialog), made when first shown
    "lb-nav", "grp-dlg",
    # the Arrange menu's Columns and Rows (arrangeHeadsBoot)
    "ar-grid", "ar-cols", "ar-rows",
    # Arrange's headings (40-captions-and-components.js arrangeHeadsBoot)
    # and the typed weight at the foot of Weight (30-format-bar.js
    # weightBoot), both made from the boot sequence
    "ar-h-align", "fmt-sw-pt",
    # app.js live servers builds the Servers page's Connect form, its
    # address and host key boxes, when Connect an online server is clicked
    "sv-addr", "sv-key",
    # 15-annotations.js builds the deck-wide corner/spacing panel when
    # Home -> Corners and gaps is opened and removes it when the overlay closes.
    "deck-layout-pop",
    # 05-figures-and-ribbon.js builds this popover on demand from the
    # Layers pane build column and removes it on close
    "step-menu",
    # The transition scope menu: 45-images.js openTransScope builds it on
    # open and overlayMount removes it on close, the same way openMatchMenu
    # builds #match-menu. Its dialog (#ts-dlg) is static markup in
    # deck.html; only the menu is transient.
    "trans-scope-menu",
    # ...and the menu of a transition's directions (45c-transitions.js
    # transDirMenu)
    "trans-dir-menu",
    "cb-theme-menu",
    # 47-charts.js builds this popover on demand when you tie an object to
    # a chart series, and removes it on close
    "series-tie",
    # The presenter console is a popup window whose whole body is one
    # markup string in deck.js (~line 13950, 'jvp-' = junoview presenter);
    # these lookups run against that popup's document, not the app's.
    "jvp-clock", "jvp-count", "jvp-goal", "jvp-next-b", "jvp-notes",
    "jvp-adv", "jvp-now", "jvp-pace", "jvp-pause", "jvp-prev", "jvp-reset",
    "jvp-late",   # Running late in the presenter window
    "jvp-saves", "jvp-enough",   # what it saves; Skip just ...
    # the time of day, Black screen, End show and the notes' size
    "jvp-tod", "jvp-black", "jvp-end", "jvp-nsmall", "jvp-nbig",
    "jvp-slideclock", "jvp-anims",
    "jvp-talk", "jvp-find", "jvp-hits",
    # the laser, magnifier and slide grid, and the next label
    "jvp-laser", "jvp-lens", "jvp-grid", "jvp-gridbox", "jvp-gridx",
    "jvp-cells", "jvp-nextlab",
    # the next-slide preview box, looked up by its id since presenterPush
    # keys the preview pair on both boxes' sizes (45-images.js)
    "jvp-next",
    # The PDF/print export builds a throwaway container:
    # deck.js ~line 17471, root.id='print-root'.
    "print-root",
    # The local app's page names the slide editor without running it:
    # render/static.py StaticFile.deferred_link writes this element in
    # place of deck.js's <script src>, and app.js jvDeck swaps in the
    # real script when the editor is first needed. Only that page has
    # it; everywhere else jvDeck finds none and the deck is on the page.
    "jv-deck-src",
    # the Comments pane's new-comment box, built by cmtRender in
    # 63-comments.js every time the pane draws
    "cmt-new",
    # The two "show me the others" popups, both built the same way as the
    # canvas menu: created on open, removed on close, never shipped in the
    # markup (35-arranging.js openObjMatchMenu and
    # 40-captions-and-components.js openCmpInstMenu).
    "objmatch-menu", "cmp-inst-menu",
    # the clone menus, built on open and dropped on close like
    # cmp-inst-menu (40-captions-and-components.js cmpAddMenu and
    # cmpLinkMenu). The lnk-clone-draft-menu is folded into cmp-add-menu's
    # own grid.
    "cmp-add-menu", "cmp-link-menu",
    # the menu for a link line and the link graph (42-links.js)
    "lnk-menu", "lnk-graph",
    # Object > Object info's pop-up (35-arranging.js objInfoOpen)
    "obj-info",
    # 51b's Hide in handouts and 51c's Lecture ink, built as they open
    "hoh-menu", "lec-menu",
    # the Clone... menu on Images > Place, same shape
    # (40-captions-and-components.js cmpPickMenu)
    "cmp-pick-menu",
    # the layout-ideas chooser, built on open and removed on close like
    # the two menus above (35-arranging.js openLayoutIdeas)
    "lay-ideas",
    # app.js creates the one Labels filter button only once a notebook has
    # a pin or label; its grouped popover itself has no id.
    "marks-filter",
    # the reading-order panel, built on open and removed on close
    # (45-images.js openReadingOrder)
    "rd-order",
    # the chart-numbers dialog, built on open and removed on close
    # (47-charts.js chartDataDlg)
    "chart-data",
    # the chart gallery, built on open and removed on a pick or a click off
    # it (47b-chart-types.js chartGalleryPop)
    "chart-gallery",
    # the masters panel, built on open and removed on close
    # (40-captions-and-components.js openMasters)
    "mast-panel",
    # What goes in an object frame: built on first open and then kept,
    # because it floats over the canvas rather than living in a ribbon
    # group (45-images.js openObjSrc).
    "obj-src-menu",
    # The saved-to chip's countdown, written into #qat-auto's innerHTML by
    # syncAutoChip (60-saving-and-export.js) rather than shipped in the
    # markup, because the chip is rebuilt whenever the cadence or the
    # pending state changes.
    "qat-tick",
    # Dropdown menus the deck builds on first open rather than shipping
    # in the markup: deck.js ~line 15375 (film strip's view menu) and
    # ~line 11853 (the matching bar's property menu).
    "film-menu", "match-menu",
    # The right-click menu of a slide, built per click and removed on the
    # next one (25b-right-click.js).
    "canvas-menu",
    # The ribbon customiser, built on right-clicking the ribbon and
    # removed on the next click (deck.js, the ribbon customiser section).
    "rbn-cust",
    # The overview map, an overlay built per open and removed on close
    # (deck.js, the overview section). Its search box is built with it.
    "deck-overview", "ovw-find",
    # The Parts view, the same kind of overlay, built per open with its
    # header, message line and body (57-parts.js, the Parts view section).
    "deck-parts", "prt-title", "prt-say", "prt-body", "prt-add",
    "prt-back", "prt-upall",
    # The deck-token editor, built on demand: deck.js, design tokens.
    "tok-pop",
    "ac-pop",
    # The animation story's off-screen paint host, built the first time a
    # stop is pictured (56-story.js).
    "story-paint",
    # The roomy notes editor, an overlay built per open and removed on
    # close (deck.js, the notes editor section).
    "deck-notesed",
    # The history panel, the same shape (deck.js, the history section).
    # Its rail and body are reached through the overlay rather than by id,
    # so only the overlay itself is looked up globally.
    "deck-history",
    # The design surface, built the same way and deliberately the same
    # shape (deck/50-review-and-overview.js, the design surface section).
    "deck-design",
    # All text, on the design surface's screen (deck/50b-all-text.js)
    "deck-alltext",
    # The review panel, likewise (deck.js, the review section).
    "deck-review",
    # The ribbon-layout gallery, built per open and removed on close:
    # deck/07-ribbon-layouts.js, the gallery.
    # Its overflow warning is also looked up directly so applying a
    # too-wide layout can reveal the remedy above the deck's toast layer.
    "rbn-gallery", "rbn-gal-warn",
    # The open-items bar's "where it sits" menu, built on open and removed
    # on close like flip-add-menu (deck/50-review-and-overview.js
    # barDockMenu).
    "openbar-menu",
    # the Files pane's preview of a pointed-at presentation, made on first
    # use beside the pane (deck/57b-project-list.js pjPvShow)
    "pj-pv",
    # the binder's picker and its parts, made each time it opens
    # (deck/57d-binders.js binderAddDialog)
    "bnd-pick", "bp-find", "bp-pv", "bp-count", "bp-link", "bp-copy",
}

# Lookups of elements that were removed from the markup but whose
# null-guarded JS was left behind. All such leftovers have been deleted
# from the JS; the set stays so a new miss still fails loudly. Add an
# entry (with a note) only as a deliberate, temporary tolerance.
VESTIGIAL_IDS: set[str] = set()

# The three ways these scripts look an element up by id. $ / $$ are the
# querySelector helpers both files define; only single-quoted literal
# arguments count -- computed ids ($('#'+x)) are invisible to a static
# check and rightly so.
_LOOKUP = re.compile(
    r"\$\$?\(\s*'#([A-Za-z0-9_-]+)'\s*[),]"
    r"|getElementById\(\s*'([A-Za-z0-9_-]+)'\s*\)"
)


def _looked_up_ids() -> set[str]:
    """Every id the frontend asks the DOM for.

    deck.js is js/deck/: the fragments DECK_PARTS names, one IIFE between
    them. The scan reads what assets.deck_js() assembles, so there is one
    source of truth about which parts are in it.
    """
    from junoview import assets

    ids: set[str] = set()
    for text in ((JS / "app.js").read_text(encoding="utf-8"),
                 assets.deck_js()):
        for m in _LOOKUP.finditer(text):
            ids.add(m.group(1) or m.group(2))
    return ids


def _template_ids() -> set[str]:
    ids: set[str] = set()
    for name in TEMPLATES:
        text = (HTML / name).read_text(encoding="utf-8")
        ids.update(re.findall(r'id="([A-Za-z0-9_-]+)"', text))
    return ids


def test_every_id_the_js_looks_up_exists_somewhere():
    looked_up = _looked_up_ids()
    # If the extraction regex rots (someone renames the $ helpers, say)
    # this test would silently check nothing; app.js+deck.js look up
    # hundreds of ids, so an implausibly small haul is the regex's fault.
    assert len(looked_up) > 20, (
        f"only extracted {len(looked_up)} id lookups -- the extraction "
        "regex no longer matches how app.js/deck.js query elements"
    )
    known = _template_ids() | RUNTIME_IDS | VESTIGIAL_IDS
    missing = looked_up - known
    assert not missing, (
        f"JS looks up ids that no template defines: {sorted(missing)}. "
        "Either the template lost the element (the lookup now returns "
        "null and the feature silently degrades) or the JS creates it "
        "at runtime -- then add it to RUNTIME_IDS with a note saying "
        "where."
    )
    # Keep the allowlists honest in the other direction too: an entry
    # nothing looks up any more is a stale exemption waiting to hide a
    # real regression under the same name.
    stale = (RUNTIME_IDS | VESTIGIAL_IDS) - looked_up
    assert not stale, (
        f"allowlisted ids no longer looked up by any JS: "
        f"{sorted(stale)} -- remove them from RUNTIME_IDS/VESTIGIAL_IDS"
    )


def test_the_deck_mount_point_exists():
    """`#deck` deserves its own line: deck.js:3-5 returns out of the whole
    IIFE when it is absent, so losing it doesn't throw -- every deck
    feature just quietly stops existing."""
    assert "deck" in _template_ids(), (
        'no template carries id="deck"; deck.js will bail out of its '
        "entire IIFE at load"
    )


def test_cdn_pins_match_the_service_worker():
    """Each CDN dependency is pinned twice: where it is loaded, and in
    sw.js's precache list. If they drift, the app runs one version online
    and caches another -- offline (the PWA's whole point) then runs code
    that was never tested. A one-sided bump must fail here."""
    sw = (JS / "sw.js").read_text(encoding="utf-8")

    # Python now loads in the parsing worker; its pin still matches SW.
    loader = (JS / "web-worker.js").read_text(encoding="utf-8")
    m = re.search(
        r"PYODIDE_BASE='(https://cdn\.jsdelivr\.net/pyodide/v[^']+/)'",
        loader)
    assert m, "web-worker.js no longer pins Pyodide where expected"
    assert m.group(1) in sw, (
        f"Pyodide pinned at {m.group(1)} in web-worker.js but sw.js "
        "precaches a different version -- bump the two together "
        "(see the comment above PY in sw.js)"
    )

    # Plotly: app.js's lazy ensurePlotly loader vs sw.js's precache.
    app = (JS / "app.js").read_text(encoding="utf-8")
    m = re.search(r"'(https://cdn\.plot\.ly/plotly-[^']+\.js)'", app)
    assert m, "app.js no longer pins Plotly where expected"
    assert m.group(1) in sw, (
        f"Plotly pinned at {m.group(1)} in app.js but sw.js precaches "
        "a different version -- bump the two together"
    )

    # Mermaid: app.js's MMD_URL vs the one sw.js keeps.
    m = re.search(r"MMD_URL='(https://cdn\.jsdelivr\.net/npm/mermaid@[^']+)'",
                  app)
    assert m, "app.js no longer pins Mermaid where expected"
    assert f"var MERMAID = '{m.group(1)}';" in sw, (
        f"Mermaid pinned at {m.group(1)} in app.js but sw.js keeps "
        "a different version -- bump the two together"
    )

    # pdf.js: 62b-pdf-in.js's PDF_BASE vs the one sw.js keeps.
    pdf = (JS / "deck" / "62b-pdf-in.js").read_text(encoding="utf-8")
    m = re.search(
        r"PDF_BASE='(https://cdn\.jsdelivr\.net/npm/pdfjs-dist@[^']+/)'", pdf)
    assert m, "62b-pdf-in.js no longer pins pdf.js where expected"
    assert f"var PDFJS = '{m.group(1)}';" in sw, (
        f"pdf.js pinned at {m.group(1)} in 62b-pdf-in.js but sw.js keeps "
        "a different version -- bump the two together"
    )

    # MathJax: mathjax.html's script tag vs sw.js's MJ base + file. The
    # worker builds the URL as MJ + 'tex-chtml.js', so check both parts.
    mathjax = (HTML / "mathjax.html").read_text(encoding="utf-8")
    m = re.search(
        r'src="(https://cdn\.jsdelivr\.net/npm/mathjax@[^"]+/)([^"/]+)"',
        mathjax)
    assert m, "mathjax.html no longer pins MathJax where expected"
    base, script = m.group(1), m.group(2)
    assert base in sw, (
        f"MathJax pinned at {base} in mathjax.html but sw.js precaches "
        "a different version -- bump the two together"
    )
    assert script in sw, (
        f"mathjax.html loads {script} but sw.js does not precache it"
    )
    # ...and the components it has MathJax load (ui/safe), which come from
    # the same place
    load = re.search(r"loader: \{load: \[([^\]]*)\]", mathjax)
    assert load, "mathjax.html no longer has MathJax load ui/safe"
    for part in re.findall(r"'([^']+)'", load.group(1)):
        assert f"MJ + '{part}.js'" in sw, (
            f"mathjax.html has MathJax load {part} but sw.js does not "
            "precache it"
        )


def test_no_asset_reaches_for_a_webfont_cdn():
    """A static export is one file someone emails, and it has to look the
    same offline as online.

    Every mode inlines core.css verbatim (the local app, the exported
    .html, the deck's standalone export and the widget's scoped copy), so
    an @import of a webfont from a CDN would make "self-contained" mean
    "plus two Google hosts". The IBM Plex families stay first in the
    stacks for anyone who has them installed; nothing is fetched to get
    them.
    """
    # block comments are stripped first: naming a host to explain why it
    # is not used is documentation, and a rule that forbids the
    # explanation as loudly as the fetch teaches people to delete the
    # explanation.
    strip = re.compile(r"/\*.*?\*/|<!--.*?-->", re.S)
    for path in sorted(ASSETS.rglob("*")):
        if path.suffix not in (".css", ".js", ".html"):
            continue
        text = strip.sub("", path.read_text(encoding="utf-8"))
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            assert host not in text, (
                f"{path.relative_to(ASSETS)} fetches a webfont from "
                f"{host}; a rendered page must not depend on a font CDN"
            )
    # ...and the rendered page agrees, in both modes
    from junoview.render.page import render_page
    for mode in ("static", "web"):
        page = render_page([], mode=mode)
        assert "fonts.googleapis.com" not in page
        assert "fonts.gstatic.com" not in page
    # the stack itself survives -- the fix is "no fetch", not "no Plex"
    assert "'IBM Plex Sans',system-ui" in render_page([])


def _js_engine() -> tuple[list[str], dict[str, str]] | None:
    """Find something that can parse JS: node, else VS Code's Electron.

    Dev machines here deliberately have no Node toolchain (the project
    needs none), but VS Code ships one inside Electron:
    ELECTRON_RUN_AS_NODE=1 makes Code.exe behave as a plain node binary.
    """
    node = shutil.which("node")
    if node:
        return [node], dict(os.environ)
    for base in (os.environ.get("LOCALAPPDATA", ""),
                 os.environ.get("ProgramFiles", "")):
        exe = Path(base) / "Programs" / "Microsoft VS Code" / "Code.exe"
        if not exe.exists():
            exe = Path(base) / "Microsoft VS Code" / "Code.exe"
        if base and exe.exists():
            return [str(exe)], {**os.environ, "ELECTRON_RUN_AS_NODE": "1"}
    return None


def test_every_asset_js_file_parses():
    """`--check` parses without executing, so sw.js's worker globals and
    the browser-only APIs everywhere else are fine. This is the only
    pre-browser syntax gate the no-build-step frontend gets locally
    (CI runs node --check too, but only after push)."""
    engine = _js_engine()
    if engine is None:
        pytest.skip("no JS engine found (no node on PATH, no VS Code "
                    "Electron to run as node)")
    cmd, env = engine
    for path in sorted(JS.glob("*.js")):
        proc = subprocess.run(
            cmd + ["--check", str(path)],
            capture_output=True, text=True, encoding="utf-8", env=env,
            timeout=120,
        )
        assert proc.returncode == 0, (
            f"{path.name} does not parse:\n{proc.stderr}"
        )


def test_no_script_holds_a_comment_opening():
    """A script inline in a page must not hold a comment opening.

    A page that carries a script inline (every rendered export) treats
    "<!--" followed by any later "<script" (a comment's words will do) as
    a place where its own </script> no longer ends the script, which then
    runs to the end of the page and is a syntax error. So every file, and
    the deck as it ships, writes it in pieces ('<!'+'--'). A closing
    script tag, even in a comment, ends the script there ('</'+'script>')."""
    from junoview import assets

    srcs = {p.name: p.read_text(encoding="utf-8")
            for p in sorted(JS.glob("*.js"))}
    srcs["the assembled deck"] = assets.deck_js()
    for name, src in srcs.items():
        assert "<!--" not in src, name
        assert not re.search(r"(?i)</script", src), name


def test_the_assembled_deck_parses():
    """js/deck/ holds fragments of one IIFE, so checking one of them means
    nothing: half of them do not balance alone, by construction. The gate
    is on what actually ships: assemble the parts exactly as
    assets.deck_js() does, and parse that.

    This is stricter than a per-file check, because it also catches a part
    that parses on its own and breaks the join.
    """
    import tempfile

    from junoview import assets

    engine = _js_engine()
    if engine is None:
        pytest.skip("no JS engine found")
    cmd, env = engine
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "deck.assembled.js"
        f.write_text(assets.deck_js(), encoding="utf-8", newline="\n")
        proc = subprocess.run(
            cmd + ["--check", str(f)],
            capture_output=True, text=True, encoding="utf-8", env=env,
            timeout=180,
        )
    assert proc.returncode == 0, (
        f"the assembled deck.js does not parse:\n{proc.stderr}")


def test_the_boot_sequence_is_last_by_filename_not_by_habit():
    """All of deck's load-time work runs from the boot sequence, after
    every declaration above it. That is enforced by the directory listing:
    the boot has a file of its own, last by name.
    """
    from junoview import assets

    assert assets.DECK_PARTS[-1] == "99-boot"
    assert assets.DECK_PARTS == tuple(sorted(assets.DECK_PARTS)), (
        "the parts are concatenated in the order listed, and that order "
        "has to match what a directory listing shows, or reading them "
        "in order means reading them in a different order")
    boot = (JS / "deck" / "99-boot.js").read_text(encoding="utf-8")
    assert "/* ================= The boot sequence" in boot
    assert boot.rstrip().endswith("})();")


def test_every_deck_part_is_listed_and_every_listing_is_a_part():
    """A part on disk that nothing concatenates is dead code that still
    looks alive; a listed part that is missing is a page that will not
    load. Both are silent, so both are checked.
    """
    from junoview import assets

    on_disk = {p.stem for p in (JS / "deck").glob("*.js")}
    assert on_disk == set(assets.DECK_PARTS), (
        f"only on disk: {sorted(on_disk - set(assets.DECK_PARTS))}; "
        f"only listed: {sorted(set(assets.DECK_PARTS) - on_disk)}")


def test_a_deck_part_says_what_it_is():
    """A fragment whose braces do not balance has to explain itself in
    its first line, or the next person to open one assumes it is broken.
    """
    from junoview import assets

    for name in assets.DECK_PARTS:
        if name == "00-page":
            continue
        src = (JS / "deck" / f"{name}.js").read_text(encoding="utf-8")
        flat = " ".join(src[:src.index("*/")].split())
        assert ("Part of the deck editor's single IIFE (see 00-page.js); "
                "it does not parse on its own") in flat, name


def _declared(src, i):
    """The names one ``var`` statement declares, read from just after the
    word: what stands outside every bracket, string, comment and regular
    expression, up to its semicolon."""
    bare, depth, last = "", 0, ""
    while i < len(src):
        c = src[i]
        if c in "'\"":
            i += 1
            while src[i] != c:
                i += 2 if src[i] == "\\" else 1
        elif src.startswith("/*", i):
            i = src.index("*/", i) + 1
        elif c == "/" and last in "=([,:;!&|?{}":
            i, among = i + 1, False
            while src[i] != "/" or among:
                if src[i] == "\\":
                    i += 1
                elif src[i] in "[]":
                    among = src[i] == "["
                i += 1
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif depth == 0:
            if c == ";":
                break
            bare += c
        last = c if not c.isspace() else last
        i += 1
    return [d.split("=", 1)[0].strip() for d in bare.split(",")]


def test_no_name_is_declared_twice_at_the_top_of_the_one_iife():
    """deck/ is one scope across its files, so a name declared in two of
    them is not two functions: it is the later one, and every call written
    against the earlier body silently gets the wrong one.

    For example, `moveSection(id,dir)` (nudge the run one place, return
    how many slides moved) and `moveSection(id,beforeAt)` (drop the run at
    a divider) cannot both exist. The second wins, so "Move the section
    up" would read dir=-1 as beforeAt=-1 and splice the whole run in
    before the last slide, "down" would do nothing for a section at the
    front, and neither would toast, because the surviving body returns
    nothing.

    Nor can a function and a variable: `var histWords=true` is assigned as
    the parts load, over a `function histWords` in any of them, and the
    first call of it throws.

    Nothing else catches it. The language does not complain, and a
    substring test finds both spellings present in the page and is
    satisfied.
    """
    import collections
    import re

    top = re.compile(r"^  function ([A-Za-z_$][\w$]*)\s*\(", re.M)
    var = re.compile(r"^  var ", re.M)
    seen = collections.defaultdict(list)
    for path in sorted((ASSETS / "js" / "deck").glob("*.js")):
        src = path.read_text(encoding="utf-8")
        found = [(m.start(), [m.group(1)]) for m in top.finditer(src)]
        found += [(m.start(), _declared(src, m.end()))
                  for m in var.finditer(src)]
        for k, names in found:
            line = src.count("\n", 0, k) + 1
            for name in names:
                seen[name].append(f"{path.name}:{line}")

    assert len(seen) > 400, (
        f"only {len(seen)} top-level functions found — the fragments no "
        "longer indent the IIFE's own level by two spaces")
    dupes = {k: v for k, v in seen.items() if len(v) > 1}
    assert not dupes, (
        "declared twice at the top level of the one IIFE (the later one "
        f"silently wins): { {k: v for k, v in sorted(dupes.items())} }")


def test_saved_files_are_read_once_every_part_is_there():
    """The boot-order trap: 99-boot.js owns all load-time execution, and
    reading the project's saved files is part of it. ``normPres`` asks later
    parts what a named value, a word limit or a language is, and it stores
    inline ``emb`` copies in caches; as its own part loads, their tables are
    hoisted but unassigned. A saved file then opens without what it says of
    itself, or the whole editor is silently gone at boot. ``node --check``
    cannot see it, so the order is the contract.
    """
    boot = (JS / "deck" / "99-boot.js").read_text(encoding="utf-8")
    decks = (JS / "deck" / "10-decks.js").read_text(encoding="utf-8")
    assert "  var projectPres=[];\n" in decks
    assert boot.index("projectPresRead();") < boot.index(
        "initShellRegistry();") < boot.index("initFirstPresentation();")


def test_no_template_emits_a_duplicate_id():
    """One id, one element. $() is querySelector, so leftovers from a
    half-finished move (a second deck-status/qat-auto pair, say) are dead
    markup that still fools every DOM count. There is no allow-list: a
    duplicate id in the assembled editor is always a bug."""
    import re
    from collections import Counter

    from junoview import assets

    for name, html in [("deck.html", assets.deck_html()),
                       ("page.html", assets.page_template()),
                       ("shell.html", assets.shell_template()),
                       ("help.html", assets.help_html()),
                       ("web-loader.html", assets.web_loader())]:
        ids = re.findall(r'id="([^"{}]+)"', html)
        dupes = {k: v for k, v in Counter(ids).items() if v > 1}
        assert not dupes, f"{name} emits duplicate id(s): {dupes}"

def test_the_shared_menu_wiring_is_only_ever_handed_id_strings():
    """The shared menu wiring is only ever handed id strings.

    wireMenuToggle takes three id strings and builds `'#'+id` from each.
    Handed an element it produces the selector `#[object
    HTMLButtonElement]`, and querySelector raises a SyntaxError. Thrown
    from the boot sequence, that takes the rest of the deck IIFE with it:
    no overlay closer, no reuse buttons, no ribbon preferences, and an
    Insert ribbon whose Chart button does nothing.

    The call reads perfectly well as a substring, so this pins the
    argument shape: a caller that passes elements fails here instead of in
    a browser.
    """
    from junoview import assets

    src = assets.deck_js()
    q = "'" + '"'
    bad = []
    for args in re.findall(r"wireMenuToggle\(([^()]*)\)", src):
        if not args.strip():
            continue
        for a in args.split(","):
            a = a.strip()
            # the helper's own signature and its one pass-through call
            if a in ("wrapId", "btnId", "menuId"):
                continue
            if not (a[:1] in q and a[-1:] == a[:1]):
                bad.append(args.strip()[:70])
                break
    assert not bad, (
        "wireMenuToggle is passed something that is not an id string: "
        + repr(bad)
        + " -- it does $('#'+arg), so an element there is a SyntaxError "
        "at boot, and the rest of the deck never wires up. Wire that "
        "menu directly instead."
    )


# How many executing sub-IIFEs the deck's parts still carry mid-file. The
# boot sequence (99-boot.js) owns every load-time call whose order
# matters; these are older wiring blocks that only put listeners on markup
# the id test above proves exists, and read no `var` declared after them.
# The number may fall (lower it here when you fold one into a boot
# function) and must never climb, because a throw inside any of them
# silently kills the rest of the IIFE.
MID_FILE_SUB_IIFES = 51


def _mid_file_sub_iifes() -> list[str]:
    hits = []
    for path in sorted((JS / "deck").glob("*.js")):
        for i, line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("  (function("):
                hits.append(f"{path.name}:{i}")
    return hits


def test_mid_file_sub_iifes_only_ever_get_fewer():
    """New executing sub-IIFEs are not allowed mid-file.

    The boot-sequence rule (99-boot.js) says all load-time work runs from
    there, but older sub-IIFEs still execute mid-file. This ratchets the
    count: a new one fails here with the list, and the fix is a boot
    function.
    """
    hits = _mid_file_sub_iifes()
    assert len(hits) <= MID_FILE_SUB_IIFES, (
        f"{len(hits)} executing sub-IIFEs mid-file, more than the "
        f"{MID_FILE_SUB_IIFES} ratcheted here. A sub-IIFE that runs at "
        "script evaluation takes the whole deck IIFE with it when it "
        "throws: give the new one a name and call it from THE "
        "BOOT SEQUENCE in 99-boot.js instead. Found: "
        + ", ".join(hits))
    assert len(hits) >= MID_FILE_SUB_IIFES - 10, (
        f"only {len(hits)} sub-IIFEs matched -- either a real "
        "migration (lower MID_FILE_SUB_IIFES to match) or the parts no "
        "longer indent the IIFE's own level by two spaces")


def test_no_unguarded_lookup_at_the_top_of_the_iife():
    """`$('#x').addEventListener(...)` at the IIFE's own level runs at
    script evaluation, and a template split that drops #x turns it into a
    TypeError that kills every later declaration. Such lookups must be
    guarded, as in `var b=$('#x'); if(b) b.addEventListener`.
    """
    pat = re.compile(r"^  \$\('#[^']+'\)\.")
    bad = []
    for path in sorted((JS / "deck").glob("*.js")):
        for i, line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), 1):
            if pat.match(line):
                bad.append(f"{path.name}:{i}: {line.strip()[:60]}")
    assert not bad, (
        "a lookup at the top level of the deck IIFE is used unguarded; "
        "write `var el=$('#x'); if(el) el....` as its neighbours do: "
        + "; ".join(bad))


def test_every_fmt_control_in_the_markup_is_governed_or_wrapped():
    """The static half of showFmt's completeness self-check.

    Every `#fmt-*` element inside #et-fmt (deck.html) is in FMT_KINDS, in
    FMT_MANUAL, a menu body, or inside a wrapper one of the tables names.
    The runtime check reasons only about the element itself, so an element
    inside a governed wrapper (#fmt-chart, #fmt-media, #fmt-table) would be
    reported as "governed by nothing" on every first selection, and a
    warning that always fires is never read. This test fails on a real
    stray at test time instead.
    """
    from html.parser import HTMLParser

    from junoview import assets

    src = assets.deck_js()
    kinds = src[src.index("var FMT_KINDS={"):src.index("var FMT_MANUAL=")]
    manual = src[src.index("var FMT_MANUAL="):]
    manual = manual[:manual.index(".split(' ')")]
    governed = set(re.findall(r"'(#fmt-[A-Za-z0-9_-]+)'", kinds))
    governed.update(re.findall(r"#fmt-[A-Za-z0-9_-]+", manual))

    class Walk(HTMLParser):
        VOID = {"br", "hr", "img", "input", "i", "meta", "link"}

        def __init__(self):
            super().__init__()
            self.stack: list[str | None] = []   # id per open element
            self.inside = 0
            self.stray: list[str] = []

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            eid = a.get("id")
            if tag in self.VOID and tag != "i":
                return
            if eid == "et-fmt":
                self.inside = len(self.stack) + 1
            if (self.inside and eid and eid.startswith("fmt-")
                    and not eid.endswith("-menu")
                    and "#" + eid not in governed
                    and not any(s and "#" + s in governed
                                for s in self.stack)):
                self.stray.append("#" + eid)
            self.stack.append(eid)

        def handle_endtag(self, tag):
            if tag in self.VOID and tag != "i":
                return
            if self.stack:
                self.stack.pop()
            if self.inside and len(self.stack) < self.inside:
                self.inside = 0

    w = Walk()
    w.feed((HTML / "deck.html").read_text(encoding="utf-8"))
    assert len(governed) > 80, "FMT_KINDS / FMT_MANUAL did not parse"
    assert not w.stray, (
        "contextual controls governed by nothing in showFmt -- they will "
        "show for every selection, forever: " + ", ".join(w.stray)
        + ". Add each to FMT_KINDS (with the kinds it applies to) or "
        "FMT_MANUAL (if showFmt decides it by hand) in 25-selecting.js.")
