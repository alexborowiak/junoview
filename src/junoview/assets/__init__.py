"""The frontend: stylesheets, scripts and HTML templates as real files.

They live beside this module as ordinary ``.css`` / ``.js`` / ``.html``
files and are read through :mod:`importlib.resources`, so they work when
the package is imported from a zip (the Pyodide web build and the
single-file ``.pyz``).

Read one with :func:`load`; the named helpers below let callers read as
prose rather than as string keys.
"""

from __future__ import annotations

import functools
from importlib.resources import files

__all__ = [
    "load",
    "core_css", "app_css", "deck_css",
    "app_js", "deck_js", "pptx_js", "saved_file_js", "DECK_PARTS",
    "page_template", "shell_template",
    "deck_html", "help_html", "mathjax_html", "third_party_notices",
    "web_loader",
]


def _resource(relative_path: str):
    resource = files(__package__)
    for part in relative_path.split("/"):
        resource = resource.joinpath(part)
    return resource


@functools.cache
def _read(relative_path: str, _stamp: object) -> str:
    """The cached read. ``_stamp`` is part of the key, never used here."""
    return _resource(relative_path).read_text(encoding="utf-8")


def load(relative_path: str) -> str:
    """Return the text of one asset, e.g. ``load("css/core.css")``.

    Results are cached, keyed on the file's mtime. `junoview --app` is a
    long-running process and the assets have no build step, so a plain
    cache would keep serving the text read at the first render after the
    file changed. An installed copy (a wheel or the zipped web build) has
    no mtime; the stamp is then None and the cache behaves as a plain one.

    Text mode is deliberate: universal-newline decoding turns CRLF
    checkouts back into ``\\n``, so the rendered HTML is byte-identical on
    every platform.
    """
    try:
        stamp = _resource(relative_path).stat().st_mtime_ns
    except (AttributeError, OSError):
        stamp = None
    return _read(relative_path, stamp)


def core_css() -> str:
    """Base styling for the rendered document: cards, rail, typography."""
    return load("css/core.css")


def app_css() -> str:
    """Chrome for the app shell: ribbon, dialogs, tab strip, panels."""
    return load("css/app.css")


def deck_css() -> str:
    """Present mode and the slide/poster builder."""
    return load("css/deck.css")


def app_js() -> str:
    """Viewer behaviour: filtering, folding, tabs, tree view, routing."""
    return load("js/app.js")


#: The parts of ``js/deck/``, in the order they are concatenated. The
#: order matters, which is why this is a list and not a glob: ``99-boot``
#: runs every load-time call and must come after every declaration above
#: it.
DECK_PARTS = (
    "00-page",
    "05-figures-and-ribbon",
    "05b-docks",
    "07-ribbon-layouts",
    "10-decks",
    "11-autodeck",
    "12-icons",
    "13-shapes",
    "13b-shape-words",
    "15-annotations",
    "17-text-builds",
    "20-notes-and-tables",
    "20b-text-effects",
    "20c-text-shapes",
    "20d-highlights",
    "21-table-columns",
    "22-autocorrect",
    "22b-paste-pdf",
    "23-citations",
    "23b-ref-library",
    "23c-cite-styles",
    "23d-cite-ui",
    "23e-ref-pane",
    "25-selecting",
    "25b-right-click",
    "26-several-selected",
    "30-format-bar",
    "30b-format-panel",
    "30c-format-lists", "30d-format-highlight",
    "30e-format-gradient", "30f-format-words", "30g-format-shape",
    "30h-format-paragraph", "30i-format-picture", "30j-format-fill",
    "30k-format-outline", "30l-format-effects", "30m-format-place",
    "30n-format-table", "30o-format-chart", "30p-format-code",
    "30q-format-live",
    "30r-format-logbook-table",
    "32-mini-toolbar",
    "35-arranging",
    "35b-merge-shapes",
    "36-diagrams", "36b-mermaid",
    "40-captions-and-components",
    "41-refs", "41b-equation-numbers", "41c-values",
    "42-links",
    "42b-brand-kit",
    "42c-brand-kits",
    "42d-brand-kit-sheet",
    "45-images",
    "45b-insert-picture",
    "45c-transitions", "45d-fills", "45e-picture-filters",
    "45f-object-looks",
    "46-history",
    "46b-version-store",
    "46c-slide-merge",
    "46c2-merge-rows",
    "46c3-merge-make",
    "46d-merge-screen",
    "46d2-merge-list",
    "46e-history-words",
    "47-charts",
    "47b-chart-types",
    "47c-chart-steps", "47d-chart-morph", "47e-chart-code",
    "47f-item-steps", "47g-item-morph", "47h-steps-pane", "47i-item-code",
    "47j-ways", "47k-ways-chart", "47l-ways-item", "47m-ways-pick",
    "47n-steps-box",
    "48-animation",
    "48a-effects", "48a2-effects-kit", "48a3-effects-pick",
    "48b-motion",
    "48c-anim-rule",
    "48d-advance",
    "48e-motion-path",
    "48f-motion-path-edit",
    "48g-code-motion", "48g2-moves", "48g3-moves-pane",
    "48h-film-kit",
    "48i-film-code",
    "48j-film-gallery",
    "48k-knobs",
    "48l-film-play",
    "48m-film-make",
    "48n-film-pick",
    "48o-film-pane",
    "48p-film-gif",
    "48q-marks", "48q2-mark-words", "48q3-mark-steps",
    "48r-focus",
    "48s-point-out",
    "48s2-part-pick",
    "48t-slide-sliders",
    "48t2-slider-pick",
    "49-media",
    "50-review-and-overview",
    "50b-all-text",
    "51-talk-tools",
    "51b-handout-blanks",
    "51c-lecture-ink",
    "52-layout-builder",
    "53-web-page",
    "53b-code-box",
    "53c-code-run",
    "53d-html-box",
    "53e-scripts", "53f-code-walk",
    "53g-camera",
    "54-scroll-show",
    "54b-scroll-view",
    "54c-thumb-rail",
    "55-sections-and-strip", "55b-what-goes-along",
    "56-story",
    "57-parts",
    "57a-part-changes",
    "57b-project-list",
    "57c-sheets",
    "57d-binders",
    "57e-presentations",
    "57f-split",
    "57g-kinds",
    "57g2-templates",
    "57h-logbook",
    "57h2-logbook-breaks",
    "57h3-logbook-letters",
    "57h4-logbook-line-numbers",
    "57h5-logbook-templates",
    "57h6-logbook-word-count",
    "57h7-logbook-page-setup",
    "57h8-logbook-keys",
    "57i-starboard",
    "57j-logbook-out",
    "57j2-word-lines",
    "57j3-logbook-charts",
    "57j4-word-effects",
    "57j5-logbook-markdown", "57j6-logbook-latex", "57j7-word-lists",
    "57k-logbook-sections",
    "57l-logbook-hf",
    "57m-logbook-notes",
    "57m2-logbook-endnotes",
    "57m3-logbook-abbreviations",
    "57n-logbook-tables",
    "57n2-logbook-table-look",
    "57n3-logbook-table-clip",
    "57n4-logbook-table-docx",
    # column width, set by dragging
    "57n5-logbook-table-widths",
    "57n6-logbook-table-rows", "57n7-logbook-table-totals",
    "57o-logbook-inline",
    "57o2-logbook-bookmarks",
    "57p-logbook-cite",
    "57q-logbook-review",
    "57q2-logbook-proof-rules",
    "57q3-logbook-proof",
    "57q4-logbook-focus",
    "57q5-logbook-merge",
    "57r-logbook-versions",
    "57s-logbook-docx-in",
    "57s2-word-styles",
    "57t-logbook-both",
    "57u-logbook-docx-draw", "57u2-logbook-docx-looks",
    "57v-folders",
    "57v2-file-preview",
    "57w-projects",
    "57x-windows",
    "57y-project-sources",
    "57y2-picture-albums",
    "57z-tab-look",
    "57z2-project-show",
    "57z3-project-visit",
    "58-command-search",
    "59-notes",
    "59b-notes-board",
    "59c-notes-page",
    "59d-notes-in",
    "59e-notes-links",
    "59f-notes-graph",
    "59f2-note-view",
    "59g-notes-days",
    "59h-notes-types",
    "59i-notes-goto",
    "59j-notes-lists",
    "59k-notes-kanban",
    "59l-notes-views",
    "59m-notes-dates",
    "60-saving-and-export",
    "60b-slide-picture",
    "60c-slide-svg",
    "60d-office-maths",
    "60e-pdf-file",
    "60f-save-everything",
    "60g-merge-a-file",
    "60h-share-a-link",
    "60i-office-text-shapes",
    "62-pptx-import", "62b-pdf-in",
    "63-comments",
    "64-collections",
    "64b-collection-slides",
    "64c-canvas-play",
    "64d-presentation-tools",
    "65-narration",
    "65b-talk-video",
    "66-live",
    "66b-phone-remote",
    "67-interactive-guides",
    "68-learn",
    "99-boot",
)


def deck_js() -> str:
    """Presentation behaviour: slide editing, layout, export, playback.

    Concatenated from ``js/deck/``. The parts are fragments of one IIFE,
    not modules: the editor's state lives in that one closure, and ES
    modules are not an option because a rendered page is opened from
    ``file://`` as often as from a server, where ``type="module"`` is
    blocked outright. Joining files is not a build step — it is the same
    inlining every other asset already gets — and the split buys the
    thing a 24,000-line file costs most: being able to open the part you
    need. See ``js/deck/00-page.js`` for the rest of the argument.

    The join is memoised on the parts themselves, so while no part
    changes this hands back the same string object every call -- the
    content hash the app serves it under (render/static.py) is then a
    dictionary hit rather than three megabytes rehashed per page.
    """
    return _joined(tuple(load(f"js/deck/{name}.js") for name in DECK_PARTS))


@functools.lru_cache(maxsize=2)
def _joined(parts: tuple[str, ...]) -> str:
    # keyed on the parts' text: load() returns one cached object per
    # unchanged file, so the lookup compares by identity, and an edited
    # part is a new key exactly as an edited file is a new load()
    return "".join(parts)


def pptx_js() -> str:
    """The .pptx writer: an OOXML ZIP built in the browser, no dependencies."""
    return load("js/pptx.js")


def saved_file_js() -> str:
    """The script a saved ``.junoview.html`` carries: Open in Junoview.

    The app never runs it. The page holds it as inert text and the save
    writes it into the file, where it hands the file's presentation to a
    Junoview tab.
    """
    return load("js/saved-file.js")


def page_template() -> str:
    """Whole-page skeleton. A :meth:`str.format` template."""
    return load("html/page.html")


def shell_template() -> str:
    """One notebook's document view. A :meth:`str.format` template."""
    return load("html/shell.html")


def deck_html() -> str:
    """Static markup for the presentation overlay."""
    return load("html/deck.html")


def help_html() -> str:
    """Contents of the in-app help overlay."""
    return load("html/help.html")


def home_trail_html() -> str:
    """The lower half of junoview.com's Home: the feature trail and its
    players. Used by the web build's page only (render/page.py home_trail)."""
    return load("html/home-trail.html")


def home_doors_html() -> str:
    """The pictures on Home's six doors (render/page.py home_doors)."""
    return load("html/home-doors.html")


def mathjax_html() -> str:
    """MathJax configuration and CDN script tag."""
    return load("html/mathjax.html")


def remote_html() -> str:
    """The phone remote's page, served as it is to a phone on the
    presenter's network (server/remote.py)."""
    return load("html/remote.html")


def third_party_notices() -> str:
    """Public notices for the web build's separately supplied runtimes."""
    return load("html/third-party-notices.html")


def sw_js() -> str:
    """The web build's service worker: offline caching + installability."""
    return load("js/sw.js")


def learn_html() -> str:
    """The page of a ready presentation; see :mod:`junoview.web_learn`."""
    return load("html/learn.html")


def web_loader() -> str:
    """SEO metadata for the pre-rendered web app; see :mod:`junoview.web`."""
    return load("html/web-loader.html")
