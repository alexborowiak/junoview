# Architecture

Junoview turns an **executed** Jupyter notebook into a figure-first HTML page.
It is a *static* renderer: it reads the outputs already stored in the `.ipynb`,
so there is no kernel, no backend and no re-execution.

Everything runs on the Python standard library. The only optional dependencies
are `anywidget` and `ipywidgets`, and only for the in-Jupyter widget.

## The one-sentence version

```
.ipynb ──▶ junoview.notebook ──▶ Document ──▶ junoview.render ──▶ one .html file
           (what does it mean?)              (what does it look like?)
```

`Document` is the seam. Everything to its left is about *understanding* a
notebook; everything to its right is about *drawing* one — and every
*frontend* honours it: the server, the widget and the web build all consume a
`Document` plus the `render_*` entry points, never the parser's internals.

Between the two halves themselves, though, the split is a division of labour,
not a wall. The crossings are few and named, and worth knowing before you
move code: `notebook/parser.py` imports `render_raw` to fill `doc.raw_html`
(handing it the parse's already-rendered outputs, so each multi-MB figure is
embedded in the page once — the raw view holds keyed placeholders that app.js
fills by cloning the card's copy, and embeds in full only what the cards
dropped);
`notebook/loader.py` imports `render_html` to offer the one-call
`render_notebook_file`; `notebook/outputs.py` emits the HTML fragments for
stored rich outputs (a figure, an xarray repr) rather than describing them
abstractly -- with what would run taken out of those that are shown and not
meant to run (below); `notebook/sources.py` takes `table_cells` from
`render/markdown.py`, so a standalone `.md` file's tables and a note's split
into the same cells, and `notebook/outputs.py` takes `md_to_html` for an
output that is Markdown; `server/vcs.py` uses the parser's card identities and the public
`render/sanitize.py` allowlist for safe, selected Git-history previews;
`render/` reaches back for `_as_text` and `_HEADING_RE`; and
`render/page.py` and `render/items.py` take `deck_pack.script_safe` -- the
one escape for JSON written into a script block -- for the page's own data
(the app's presentations, a notebook's cards and decks), so a page and a
saved file cannot disagree about what ends a block. So
you can usually change how a figure is *rendered* without touching how it is
*recognised* — unless you are near one of those crossings.
A repository trace (`notebook/repo_trace.py`) hands back plain
data, and the two frontends that ask for it — the app's
`/api/repotrace` and the web build's `web_repo_trace` — each pass it
through `render/highlight.py`'s `highlight_trace` themselves. It crosses
once: `render/items.py`'s `payload_item` asks its `card_imports` which of
a card's imports may be its repository's files (`repoImports`), because a
saved page's trace has neither a server nor Python to ask when it is read.

## Where things live

```
src/junoview/
├── notebook/          reading notebooks and working out what they mean
│   ├── model.py           Document / Section / Item / CodeStep  ← start here
│   ├── directives.py      the `#| key: value` lines an author writes
│   ├── classify.py        inference for everything they didn't write
│   ├── outputs.py         what a stored output actually is (figure? repr? text?)
│   ├── parser.py          the single pass that ties the above together
│   ├── chains.py          provenance: which cell feeds which
│   ├── repo_trace.py      provenance across a repository: the definitions
│   │                      a trace's cells import or %run from its own
│   │                      files (ast, nothing run; the caller reads them)
│   ├── variables.py       the variables index the sidebar's Variables view lists
│   ├── presentations.py   reading saved decks off a notebook
│   ├── pptx_read.py       a .pptx read into what the deck's import draws
│   ├── symbol_fonts.py    Symbol and Wingdings letters as the characters
│   │                      they look like
│   ├── notes_page.py      a notes page's notes, checked
│   ├── deck_api.py         live, lossless views for editing and saving deck JSON
│   ├── deck_copies.py     which kept copy of a cell a presentation's ref
│   │                      names, where two in one project keep their own
│   ├── deck_pack.py       a saved file's long strings written once: the
│   │                      one place Python reads and writes that form,
│   │                      and the limit every reader of a file passes
│   ├── deck_schema.py     the deck format written down, and a
│   │                      validate() that reports against it
│   └── loader.py          getting notebooks from disk or a URL
│
├── render/            turning a Document into HTML
│   ├── items.py           one card, the nav rail, the raw view
│   ├── page.py            assembling the finished page from templates
│   ├── static.py          the CSS/JS as content-hashed files (app, web)
│   ├── highlight.py       Python syntax highlighting
│   ├── markdown.py        just enough Markdown for notebook prose
│   ├── maths.py           which fragments hold maths (data-math), so the
│   │                      page typesets as it is read
│   ├── sanitize.py        allow-list sanitizer for untrusted notebook HTML
│   └── graph.py           the provenance drawing, as SVG
│
├── assets/            the frontend, as real files
│   ├── css/               core.css · app.css · deck.css · widget.css
│   │                      · widget-media.css  (the widget's responsive rules)
│   ├── js/                app.js · deck/ · pptx.js · widget.js
│   │                      · sw.js  (the web build's offline service worker)
│   │                      · web-runtime.js  (async import bridge + PWA;
│   │                        build_web writes it into the page's <head>)
│   │                      · web-worker.js  (Python parsing off the UI thread)
│   │                      · saved-file.js  (what a saved .junoview.html
│   │                        runs: Open in Junoview hands its deck over)
│   │   └── deck/          the slide editor: ONE IIFE, one file per
│   │                      fragment, in the order DECK_PARTS names
│   └── html/              page.html · shell.html · deck.html · help.html · …
│
├── server/            the local GUI app (the only part that writes to disk)
│   ├── app.py             starts it
│   ├── listen.py          how its small servers listen
│   ├── routes.py          the HTTP surface
│   ├── state.py           open tabs, the project file, the file browser
│   ├── shells.py          rendered notebooks kept between page builds,
│   │                      their versions, URL notebooks downloaded at once
│   ├── notebook_edit.py   writing notes back into an .ipynb, with snapshots
│   ├── exports.py         a .pptx the page built, written unmarked into
│   │                      Downloads (no Protected View), and opened
│   ├── remote.py          the phone remote: its own small server, on the
│   │                      network only once the presenter says so
│   ├── live.py            the live server (`--live-server`), for a
│   │                      presentation several people have open
│   └── vcs.py             optional git awareness
│
├── web.py             the client-side (Pyodide) build
├── web_learn.py       the ready presentations beside it (examples/learn/),
│                      each at an address of its own
├── widget.py          the in-Jupyter anywidget view
├── branding.py        icons, logo, favicon, links
└── cli.py             the `junoview` command
```

`src/semantic_render.py` is a deprecation shim: it re-exports the package so
old `import semantic_render` code keeps working.

## Reading order

If you are new, this path gets you oriented in about twenty minutes:

1. **`notebook/model.py`** (71 lines) — four dataclasses. Everything else
   produces or consumes these.
2. **`notebook/directives.py`** — the contract with the notebook's author.
3. **`notebook/parser.py`** — `parse_notebook()`, the one pass over the cells.
4. **`render/items.py`** — how a single card becomes HTML.
5. **`render/page.py`** — how the cards, the CSS and the JS become a page.

## Two things worth knowing before you change anything

### The frontend is not Python

About three-quarters of this project by volume is CSS and JavaScript. It used
to live in Python string constants, which meant no syntax highlighting, no
linting and unreadable diffs. It is now ordinary files under `assets/`, loaded
through `importlib.resources`:

```python
from junoview import assets
assets.core_css()      # reads assets/css/core.css, cached
```

Two of those files are `str.format` templates with named placeholders
(`page.html`, `shell.html`). The stylesheets and scripts are **not** templates —
they are inert values substituted *into* those templates, which is why their
many `{` braces need no escaping. If you ever make a stylesheet a template, you
must escape every brace in it; don't.

Reading assets through `importlib.resources` rather than `open(__file__/...)` is
deliberate: it keeps working when the package is imported from inside a zip,
which is exactly how the web build runs.

### The web build ships a zip

`junoview --build-web DIR` writes a static site that runs Python in the
visitor's browser via Pyodide. Because a package cannot be fetched as one file
the way the old single module could, `build_web()` writes `junoview.zip` and
`web-worker.js` hands it to Pyodide's `unpackArchive`. Imports and
`importlib.resources` both work from that zip, so assets load normally.
The application HTML is generated at build time and sent as the welcome
screen. Python starts late: on the first call, the first sign that a notebook
is coming (the Open dialog, a file dragged over the window), or once the page
has loaded and gone quiet — never from `<head>`, where its ~7 MB used to
share the line with the page itself. `web-runtime.js` (inlined into the page)
exposes a Promise-based import bridge; `app.js` serializes parse-and-mount
jobs so simultaneous drops get unique names. The bundled example is rendered
at build time by the same `web_parse` the worker runs, so "Try the example"
mounts it with no Python at all (unless its tab name is taken). Whether the
demo clips were copied is stamped into the page (`web.demos`), not probed.
Editor-only galleries and controls initialize on first editor entry.

The archive is written deterministically — members sorted, timestamps fixed — so
an unchanged package produces byte-identical output and the committed `docs/`
build doesn't churn.

The build is also an installable, offline-capable PWA: `build_web()` writes
`sw.js` (a service worker — version-stamped with the package hash so it
follows the same determinism rule), `manifest.webmanifest` and `icon.svg`.
The worker is registered once the page has loaded, and its install takes only
the app (the page and its files); the page asks for the rest — `junoview.zip`,
the Pyodide runtime, MathJax and the example — once Python is up, so it comes
from what the browser already holds. Plotly is kept the first time a page uses
it, and a new build carries the old one's pinned runtime files over.
The Pyodide version is pinned in two places — `web-worker.js` and the service
worker's lists — bump them together.

The site also carries ready presentations (`examples/learn/`), so that a link
in a forum opens one with its code ready to run. `web_learn.py` writes a page
for each at `learn/<id>/`, with its own title and picture for the link's
preview, and that page goes straight on to `#/learn/<id>/s<n>` in the app,
where `deck/68-learn.js` opens the file as one of the reader's own. A project
of them (`learn_sets`) opens read only instead, as a visit (below). After
changing one, `tools/learn_shots.py` takes its pictures again.

## Testing

```bash
pip install -e ".[dev]"
pytest
```

The suite began life as a single 1,500-line `_self_test()` function. Most of it
is *characterization* testing: assertions that a particular string appears in
the rendered page, each pinning a UI decision that was made for a reason. The
comments explaining those reasons were kept — they are the project's design
history, and they tell you what breaking a test would actually mean.

`tests/test_characterization.py` is the important one: it renders the example
notebook and compares against a recorded hash, so any unintended change to the
output is caught immediately.

## Three frontends, one model

The durable asset is the **directive spec plus the parser and model** in
`junoview.notebook`. Every frontend is a consumer of it, which is why adding one
does not disturb the others:

- **Static HTML** (`render_html`) — share, publish, attach to CI. No Jupyter.
- **The widget** (`SemanticNotebook`) — explore in-kernel: recompute, and
  arrange/hide state that persists back to Python. See [WIDGET.md](WIDGET.md).
- A full JupyterLab extension (directive autocomplete, continuous two-way model
  sync, editor squiggles) is the obvious next one — worth building only if this
  becomes the primary way several people read notebooks day to day.

If you are adding a frontend, consume `Document`; don't reach into the parser.

## How a slide is animated

A click of the show is a **build order**: the entrances (`anim.order`), exits
(`out`), paths, steps and focuses of a slide that share a number happen
together. `timelineOf` (deck/15-annotations.js) turns a slide into its list of
clicks and `timelineWrite` puts a changed list back, so nothing else has to
know how each kind keeps its number. A flip book's pages, a chart's series and
what an object turns into are *runs*: clicks one after another straight after
the object arrives, with no number of their own, until something else comes
between two pages or two steps. `timelineAll` is the list with the runs of
steps opened, for what shows the clicks and moves them (the Animation pane, the
Story, Start), and `timelineWrite` closes the ones that are runs still.

- **The ways in and out are one list**, `FX` (deck/48a-effects.js). A row says
  what an effect is called coming in and going out, which directions it has,
  how long it takes and what can do it. The choosers, the show, an exported
  page, a PDF and the .pptx all read it. A new effect is a row; its keyframes
  (`anIn-…` in deck.css, which run backwards to go out) or, where keyframes
  cannot draw it, a function in the kit (deck/48a2); and PowerPoint's preset for
  it, written by `fxPlan` (pptx.js) and read by `_effect_kind`
  (notebook/pptx_read.py). `EFFECTS` in notebook/deck_schema.py is the list for a
  file, and a test holds the two together.
- **What points something out is one of three things**, and one pop-up
  (deck/48s) offers them all. A *mark* (deck/48q) is a drawing with `mk`, which
  says what it is on: an object, by its `oid`, and which words, cells or part of
  it. Where that is comes from the page as it is drawn, so `mkFollow` runs after
  a slide is painted and puts each mark where its object is; in the editor the
  mark is changed, in a show only what is drawn of it. Which words those are
  after an edit, or in a box that turns into other words, is deck/48q2; how a
  mark gets from one step of its object to the next is deck/48q3, and there a
  file has the mark where it is as the object arrives. A *focus* (deck/48r) is
  not an object: the slide zooms, blurs or glows for as long as it stays. A *move*
  is a motion path that comes back to where it began (deck/48g2).
- **Only a step forward plays.** A slide is drawn again on every click, on a
  step back and when the window changes size. `fxStage` says which of those a
  drawing is, and what is not new is drawn at rest.
- **An exported page has no editor in it.** What plays things there (`fxKit`,
  `filmKit`, `itemTween`, `chartTween`, `mopMove`) is carried into the page as
  text by `htmlPlayer` (deck/60-saving-and-export.js), so each of those functions
  uses nothing from the closure around it.
- **Presenting runs nobody's code.** A move, a step or a drawing made by code is
  kept as what the code answered, and that is what plays (see Invariants).

## The Format panel, and what a look is

Every setting of what is selected is in one panel (deck/30b to 30r). It keeps no
value of its own. A row reads the deck each time it is shown, and changes it
through the functions the ribbon uses.

- **A part of the panel is a line of `FMP_SECS`** (30b): its name, whether it has
  anything to set on what is selected, what its rows depend on, and the function
  that makes them out of `fmpKit`'s pieces. A new setting is a row in the part it
  belongs to. A new part is a file of its own and a line in that list.
- **A look is kept in one place and read through one function that checks it.** A
  point's is on its paragraph (`PARA_LOOK`, 20), words' effects are on the box or
  on a span (`data-tfx`, 20b), the shape of a box's words is its `warp` (20c), a
  highlight's style is on its span (`data-hs`, 20d), and corners, outlines,
  glows, soft edges and reflections are on the object (45f). The page, a
  thumbnail, a show, a handout and a PDF are drawn from the same CSS and SVG.
- **A look leaves with the file.** A slide saved as an SVG is 60c. PowerPoint's
  form of a look is written by 60, 60i and pptx.js, and read back by
  notebook/pptx_read.py and 62. Word's is written by 57j, 57j4 and 57j7, and read
  back by 57s, 57u and 57u2. What one of them has no form for goes along as a
  note beside the nearest thing it has, for when the file is opened here again.
  DECK-FORMAT.md says what is stored, and notebook/deck_schema.py checks it.

## Notebook-first, on purpose

Junoview opens more than notebooks: the producer table in
`notebook/sources.py` turns Markdown, Quarto, LaTeX and CSV/TSV into the
same `Document`, and every *document-level* door is theirs too — they
render, list in the file browser under their kind, keep suffix-keyed
snapshot history, open at any git commit, land on slides, and refresh
placed figures from disk.

What they do **not** get are the features that read notebook **cells**
rather than the document: Plot trace and the dependency graph (built
from code provenance), the variables panel, Insert note (it writes a
markdown cell into the `.ipynb`), and figure locks' version cards (they
parse a commit's notebook JSON back into cards). That is a boundary,
not a backlog. A `.tex` has no cells, no stored outputs and no
execution order; "support it later" would mean inventing them, which is
a different product.

The rule when adding a feature, so the boundary stays deliberate:

- If it consumes `Document`, it must work for **every** producer — the
  door-parity tests in `tests/test_sources.py` fail when a door is
  narrower than the registry.
- If it reads cells, gate it on `.ipynb` **at the door** (do not offer
  it, rather than offer-and-refuse) and keep the server route strict
  (`_resolve_nb_path`).

The asymmetry runs the other way too: notebooks are the product
("notebook-first, deepened" is the stated direction), and
the other sources exist so figures can be *quoted* from wherever they
live — an Overleaf chapter, a data export — and refreshed from their
source. Junoview is not trying to become a LaTeX or spreadsheet editor.

## Invariants

Things that are load-bearing and easy to break by accident:

- **Rendered output is byte-stable.** The same notebook must produce the same
  bytes on every platform. That is why `.gitattributes` pins the assets to LF
  endings and why the asset loader reads in text mode.
- **The renderer never executes notebook code.** It reads stored outputs only.
- **Untrusted HTML never goes into a page as it is.** A notebook, a saved
  file and a formula can hold anything, and rendered pages get shared. Each
  kind has its one way in:
  - HTML in Markdown: `render/sanitize.py`'s allowlist.
  - A stored output that is shown (a table, a repr, a picture):
    `notebook/outputs.py` `_inert` -- byte for byte when nothing in it runs,
    and without what does otherwise. An output with a `<script>` or
    an `<iframe>` of its own (Plotly, Bokeh, Altair, Folium) is meant to run
    and does, as nbconvert's does, in a notebook from the reader's own files.
    From an address, GitHub or a drop it asks first:
    rendered under `outputs.held_outputs()`, the figure is `_inert` and its
    own HTML waits in a `<template>` until app.js's bar is answered yes
    (`nbHeldMount`), which is remembered for that notebook.
  - A saved file's kept copies: `keptBody` (deck/10-decks.js), which takes
    out what `_inert` takes out, and seals a frame off from the page.
  - A text box's, a note's or a logbook's words: `sanitizeRich`
    (deck/15-annotations.js); an HTML box and a code box run in a sandboxed
    frame with no origin of the app's (53d, 53c). The code of a move (48g)
    and of the steps of a chart, an equation, a shape or a text box (47e,
    47i) runs where a code box's does, and only when the author presses Run,
    moves one of its sliders or picks one from its gallery (47m); what it
    answers is held to being numbers, words, names and known settings, and
    that is what is kept and played. So is an animated drawing (48h to 48p):
    its code answers with what it drew, as numbers and words (`flmSound`),
    and those are all the show, the presenter's window and an exported page
    are given. In the show a drawing or a code box runs again when someone
    moves a slider it has on the slide (48t), in the same frame, and what
    comes back is held for that show and never kept.
  - TeX: MathJax with `ui/safe` (html/mathjax.html), which sets no
    `javascript:` link and no class, id or style of the page's own.
- **A shared project is looked at and never kept.** One of the site's, or one
  behind a link, opens as a *visit* (deck/57z3): the project's show, with
  nothing in it to change. It is in the page's memory only. The names of a
  visit end in a mark nobody types (`visitMark`), and each door to a store
  (`lsSet`, `ssSet`, `draftSet`, `idbPut`, `mediaPut`, `embSaveSoon`) asks
  the visit first, so none of it is written among the reader's own files. A
  new door asks too. Copy to my files is the one way in.
- **The local server is not a web server.** It binds to localhost and guards
  mutating requests with a per-session token, because it can read and write
  files anywhere the user can. The phone remote (`server/remote.py`) is a
  second server, not this one opened up: it listens on the network only
  after the presenter presses "Let a phone on this network connect",
  answers only its own random key, reads and writes no file, and can only
  move the show and pass on the current slide's notes.
