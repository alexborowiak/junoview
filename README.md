<!-- This file is also the PyPI page, which does not rewrite relative
     links: every link and image here must be an absolute URL.
     tests/test_packaging.py holds this. -->

# Junoview

**A new way to present ideas: a free presentation editor for people who work with data — git-style version history, layers, code boxes and figures from your Jupyter notebooks.**

[![PyPI](https://img.shields.io/pypi/v/junoview)](https://pypi.org/project/junoview/)
[![Python](https://img.shields.io/pypi/pyversions/junoview)](https://pypi.org/project/junoview/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](https://junoview.com/LICENSE)

> NASA's **Juno** probe viewed Jupiter; **Junoview** views your **Jupyter**.

```bash
pip install junoview   # then: junoview
```

**▶ [Live demo, no install](https://junoview.com/example_climate_analysis.html)**: an example climate notebook, rendered.

**▶ [Feature showcase](https://junoview.com/#/pres/Junoview%20showcase)**: the slide editor, one feature per slide, each naming the button that does it (also *Showcase* on the site's Home).

![Folding code away to leave the figures](https://junoview.com/gifs/code_folding.gif)

Turn an **executed** Jupyter notebook into a figure-first, nonlinear analysis
environment. Instead of rendering every cell with equal weight (the Quarto /
nbconvert model), it recovers the scientific structure underneath the notebook —

```
Dataset → Transform → Diagnostic → Figure → Interpretation
```

— and renders figures as the primary objects, with code collapsed behind them,
sections in a navigable rail, and a live **provenance graph** of how each
diagnostic derives from the data.

There is no kernel and no re-execution: run your notebook once, normally, in
Jupyter; the renderer reads the outputs already stored in the `.ipynb`. The only
dependency is the Python standard library.

## Contents

| | |
| --- | --- |
| [Run it](#run-it) | the app, static export, and publishing to the web |
| [Notebook top ten][notebook-ten] | features worth trying |
| [Presentation top ten][presentation-ten] | features worth trying |
| [What you get in the page](#what-you-get-in-the-page) | the reading experience |
| [Authoring a notebook](#authoring-a-notebook-for-it) | the `#\|` directive lines |
| [Presentations](#presentations) | slide decks and conference posters |
| [Projects, logbooks, starboards and notes](#projects-logbooks-starboards-and-notes) | a project's files together, documents, endless boards, notes |
| [Live in Jupyter](#live-in-jupyter) | the live, in-kernel view |

[notebook-ten]: #ten-notebook-features-worth-trying
[presentation-ten]: #ten-presentation-features-worth-trying

## See it work

<details>
<summary><b>Filtering by code type</b> — keep the plotting, drop the imports</summary>

![Filtering by code type](https://junoview.com/gifs/code_types.gif)
</details>

<details>
<summary><b>Hiding what you don't want</b> — strip a notebook to its argument</summary>

![Hiding cells and sections](https://junoview.com/gifs/remove_what_you_dont_want.gif)
</details>

<details>
<summary><b>Plot trace</b> — the exact chain of cells behind a figure</summary>

![Tracing a plot back to its sources](https://junoview.com/gifs/plot_trace.gif)
</details>

<details>
<summary><b>Tree view</b> — the whole analysis as a dependency map</summary>

![The analysis as a map](https://junoview.com/gifs/tree_view.gif)
</details>

<details>
<summary><b>Building a presentation</b> — drag cards onto slides</summary>

![Creating a presentation](https://junoview.com/gifs/create_presentation.gif)
</details>

<details>
<summary><b>Present mode</b> — scale figures and text, then go full screen</summary>

![Scaling figures and text, then presenting](https://junoview.com/gifs/make_figure_and_text_bigger_and_present_them.gif)
</details>

---

## Ten notebook features worth trying

1. **Open an ordinary executed notebook.** No directives are required and
   Junoview never runs its code. It classifies the stored outputs into figures,
   datasets, metrics, prose and code automatically.
2. **Read figures first.** Outputs become titled cards with the implementation
   folded behind them, instead of every input and output receiving equal visual
   weight.
3. **Trace a plot back to its inputs.** Plot trace follows explicit
   `depends:` links and the variables each cell reads to show the chain that
   produced a figure.
4. **See the whole analysis as a graph.** Stable cell ids become nodes in a
   navigable provenance map; selecting a node jumps to the corresponding card.
5. **Turn several cells into one reproducible figure.** `group:` combines a
   small pipeline into one card with named, ordered code steps.
6. **Reuse shared preparation without copying it.** `stack:` can fold the same
   loading, regridding or plotting helper under several figures.
7. **Make a focused view without changing the notebook.** Filter, hide,
   collapse and style sections to make a reading view for a particular
   audience while leaving the source document alone.
8. **Check the transformation.** Raw notebook view puts every original cell,
   directive and output back in authored order, so the polished view is never
   a black box.
9. **Work across a project.** Open several notebooks as tabs, compare them
   without leaving the app, and refresh each one from disk after re-running it.
10. **Move from static reading to live exploration.** The Jupyter widget uses
    the same document model but can recompute against a live kernel and retain
    its view state.

The app's **Help** has the full directive table, grouping and stacking
included.

## Ten presentation features worth trying

1. **Build directly from notebook evidence.** Place figures, markdown, code or
   other cards from any open notebook, or generate a first deck from notebook
   sections automatically.
2. **Keep the scientific trail attached.** A placed figure remembers its
   notebook and cell, can show the code trail that produced it, and can take a
   newer notebook version without moving, resizing or losing its crop.
3. **Number figures without maintenance.** Tie captions to figures and use
   `{fig}` references; moving slides renumbers captions and cross-references
   automatically.
4. **Find the one heading that drifted.** **Check consistency** groups text and
   figures that should agree, spots headings changed by hand or jumping between
   slides, and proposes individual fixes without silently changing the deck.
5. **Make slides agree by pointing at a good one.** **Match slide** transfers
   layout and appearance while keeping each slide's own words and figures;
   **Copy layout to slides** sends the good arrangement to several slides at
   once.
6. **Lay out a poster.** Work at A4 through A0 with millimetre rulers,
   grids, guide boxes, snapping, print-margin checks and optional crop marks;
   PDF export keeps the true page size.
7. **Prepare the talk, not only the slides.** Markdown speaker notes,
   presenter view, slide search, private on-slide annotations and remembered
   rehearsal timings all travel with the deck.
8. **Keep several talk lengths in one file.** Sections, optional slides and
   named versions avoid duplicate decks; **Running late** skips the remaining
   optional material during the talk.
9. **Build a reusable visual system.** Shared colours, named text styles,
   components and saved layouts let repeated elements change together while
   each instance keeps its own content.
10. **Exchange finished work.** Import `.pptx`; export editable PowerPoint
    text, tables and charts; or use PDF and standalone HTML when exact
    appearance, equations or offline playback matter more. Copy a slide as a
    picture, or save PNG or SVG files of slides. The standalone
    page presents itself: its **Present** button plays the talk click by
    click, full screen, with no Junoview needed.

The [feature showcase](https://junoview.com/#/pres/Junoview%20showcase) walks
the editor one feature per slide, each naming the button that does it.

## Projects, logbooks, starboards and notes

Beside presentations and notebooks, Junoview has four more kinds of file,
each with its own door on Home: **Projects**, **Logbooks**, **Starboards**
and **Notes**.

### Projects

A project keeps the talk, the write-up, the pictures and the `.bib`
references of one piece of work together, in folders. The project's files
are listed beside the editor; double-click a file to open the file as a tab.

- **Pictures shared by every file.** **Objects › Project image** places a
  picture from the project's `images` folder. **All images** lists where
  each picture is used, and **Refresh** updates every use at once.
- **Citations and cross-references.** Open `references.bib` and click
  **Cite**: `[@key]` works in every file of the project. `\ref{fig:extent}`,
  `\eqref` and `\cref` point at numbered figures, tables, equations and
  headings in any file of the project, and renumber when slides move.
- **Smaller files.** **Save ▾ › File size** shows what a file weighs. Each
  picture is saved once however often it is used, and **Make pictures
  smaller** cuts away cropped parts and fits each picture's resolution,
  keeping the originals in this browser.

![A project's files beside the editor, with a logbook open as a tab](https://junoview.com/demos/tree/step-3.webp)

### Logbooks

A logbook is a document of running text on pages, the way a word processor
keeps one: Title and Heading styles, footnotes, tables in the text,
pictures the words flow round, citations and a bibliography, comments and
tracked changes, sections and page numbers. **Open a Word file** reads a
`.docx` with its styles, footnotes, tables, comments and tracked changes,
and **File › Word (.docx)** writes one back.

A logbook also does what a word processor leaves to add-ins. **Proofread**
checks the words against themselves: a word spelled two ways, an
abbreviation never spelled out, a note left to finish. The word count
leaves out the references and warns at a word limit, for the logbook or for
one heading. **Values** keeps a number written once and changes every place
that uses it. A table's **Total** adds up the numbers above it and follows
them. **Abbreviations** builds its list from the text, **Focus**
dims all but the sentence being written, Find takes a pattern, and words
pasted from a PDF arrive as paragraphs, not as a page's lines.
**File › LaTeX (.tex)** writes the logbook as an article that compiles as
it is, for a journal's template or Overleaf.

![A Word file opened as a logbook: a title, a footnote and a table](https://junoview.com/demos/docx/step-2.webp)

### Starboards

A starboard is one endless board for mapping out ideas: notes, pictures and
charts placed anywhere. A star marks where the board starts. Scroll to move
across the board and Ctrl+scroll to zoom; **See everything** zooms out over
the whole board and **Starting point** goes back to the star. **Look** on the
Home tab sets the board's background, its grid (or none) and its star.
**Present** opens the show on the starting point and pans and zooms the same
way, and a PDF of a starboard is one page holding the whole board.

![A starboard zoomed out: a chart and coloured notes round the starting point](https://junoview.com/demos/board/step-2.webp)

### Notes

A notes page holds notes and checklists: coloured, labelled and pinned
cards, with pictures, drawings, reminders, an archive and a search. **From
Google Keep** brings in the notes of Google's own Keep export. In a
presentation, a starboard or a logbook, **From notes** opens the notes down
the side: **Paste in** puts a copy of a note there, and **Link in** keeps
the note linked, so the words change with the note. In a project, **File
control › Notes** shows every note of the project's notes pages.

![A note linked into a slide, with the notes down the side](https://junoview.com/demos/notein/step-2.webp)

---

## Run it

### The app (recommended)

```bash
junoview
```

launches a small local server and opens the **Junoview app** in your
browser. The layout is IDE-style: a quiet file line and reader controls at the
top, ordinary **open-document tabs** when there is a choice, and one shared
application rail down the left edge.

- **Open** (the file line) browses your file system; or just
  **drag-and-drop `.ipynb` files** anywhere onto the window — or paste a
  **URL** into the open dialog (GitHub `blob` links are converted to raw
  automatically). URL notebooks reload with ↻ and come back on restart.
- Every open notebook and presentation appears in the shared **left rail**;
  with two or more open, the same items also appear as familiar horizontal
  tabs. Click to switch, **↻** re-reads a notebook from disk after you
  re-run it in Jupyter, and **✕** closes an open item without deleting it.
- The **Junoview logo** in the rail goes Home. **New** starts a presentation;
  unsaved drafts carry an amber dot. Recents and the full presentation library
  are separate from the short list of currently open items. **«** collapses
  the rail to icons, and again to hide it completely — a small **»** handle
  at the bottom-left brings it back. The rail and top tabs stay usable while
  editing slides, so another notebook is always available as a card source.
- Open tabs and recent files are remembered in `junoview_project.json` next to
  where you launched the app — restart later and your workspace comes back.
- Presentations can **mix cards from every open tab** and save into the same
  project file.

Options: preload tabs with `junoview --app A.ipynb B.ipynb`;
choose the project folder with `--root`, the port with `--port`, and skip the
auto-opened browser with `--no-browser`. The server binds to `127.0.0.1` only
and the URL carries a session token.

### Static export

For a shareable, self-contained page — one file, no server, no build step
and no webfonts, so it renders the same offline as online. (A notebook with
LaTeX in it still fetches MathJax from a CDN to typeset the equations;
everything else, figures included, is inline.)

```bash
# one notebook -> my_notebook.html next to it
junoview my_notebook.ipynb

# choose output / title
junoview my_notebook.ipynb -o report.html --title "Run 42"

# several notebooks -> ONE page with tabs (default: semantic_view.html)
junoview part1.ipynb part2.ipynb -o project.html
```

To try it on the example, download
[`example_climate_analysis.ipynb`](https://junoview.com/example_climate_analysis.ipynb)
and render it:

```bash
junoview example_climate_analysis.ipynb   # -> example_climate_analysis.html
```

The example ships already executed, so it renders with no extra dependencies.
To re-run it yourself first (needs `nbclient`, `xarray`, `matplotlib`):

```bash
jupyter execute example_climate_analysis.ipynb   # or run it in Jupyter
junoview example_climate_analysis.ipynb
```

### Publish it — the hosted web version

The tool ships as a **fully client-side web app**: the very same Python code
runs *in the visitor's browser* via [Pyodide](https://pyodide.org)
(Python compiled to WebAssembly). There is no backend at all, which means
free static hosting, nothing to maintain, and — the important part for
science — **notebooks are never uploaded anywhere**; files people open
stay on their machine.

```bash
junoview --build-web docs
```

writes `docs/index.html` + `docs/junoview.zip` (the renderer, which the page
unpacks into Pyodide). The archive is written deterministically, so rebuilding
without source changes produces no diff. To publish on GitHub Pages:

1. Commit the `docs/` folder and push.
2. On GitHub: *Settings → Pages → Source: Deploy from a branch →*
   `main` */docs*.
3. Your tool is live at `https://<you>.github.io/<repo>/`.

(Any static host works — Netlify, Cloudflare Pages, a plain web server.)
The web version supports drag-and-drop, a file picker, and opening
notebooks by URL; presentations autosave as browser drafts and can be
downloaded as JSON or saved into a notebook via the file picker. Run
the build from the folder holding the example notebook and it bundles
it, so first-time visitors get a **Try the example notebook** button;
every mode has a **Help** overlay covering the directives and
everything the tool can do. The
first visit downloads the Python runtime (a few MB, then cached).

**Do not deploy the local app server (`--app`) to a public machine** —
it is deliberately single-user: it binds to `127.0.0.1` and browses the
host's filesystem. The web build above is the safe public face; the app
server is for your own machine.

### Share a presentation live — a prototype, in testing

In the local app, **File → Live share** starts a live server on your
computer by itself: only for you, or open to people on your network. For
a link that works from anywhere, someone in your group runs one on a
machine that stays on (a university VM, a small cloud server, a hosting
platform; `LIVE-SERVER.md` beside this README covers each, with HTTPS):

```bash
junoview --live-server
```

It serves the app, prints its address and a link that hands your browser
its **host key**, and keeps its presentations in `./junoview-live`. In the
editor, **File → Live share** puts the open presentation on it and gives
you a link. Everyone who opens the link edits the same presentation and
sees each other's edits a second or two later, and who is on which slide.
Choose who can open it: **anyone with the link**, **the link and a
passcode**, or **only listed email addresses**, who are sent a one-time
code (set `JUNOVIEW_SMTP_HOST`, `_PORT`, `_USER`, `_PASSWORD` and `_FROM`;
without a mail server the code is printed in the server's window).

It is a prototype. Two people on different slides, different boxes, or
different parts of one box's words all keep their changes; two edits to
the same words, the last save wins. It listens only on this
computer until you pass `--host 0.0.0.0`, and should then sit behind
HTTPS (Caddy, or your university's proxy) with `--public-url`. It has not
had a security review, so don't use it for anything confidential yet. It
is a separate program from the local app, which stays localhost-only.

### Use it offline — install it as an app

The web build is a **PWA**: the first visit caches the page, the Python
runtime and the maths fonts, and every visit after that works **with no
internet at all** — on a plane, on conference Wi-Fi, wherever. The
browser will also offer to **install it as an app** (menu → *Apps →
Install Junoview*, or the *Install as an app* link on the welcome
screen): you get a Start-menu/dock icon and its own window, and it keeps
working offline. Nothing to install by hand, nothing uploaded — it is
the same fully client-side app.

Presentations survive offline too: saved decks embed their own copies of
every placed card, so a `.junoview.html` file presents with its figures
even when the notebook it came from isn't there.

### Install as a command

```bash
pip install junoview     # or: pipx install junoview
junoview                 # launches the app from anywhere
```

The Jupyter widget extras come with `pip install "junoview[widget]"`.

---

## What you get in the page

- **Left rail** — section tree plus a live analysis graph. Scrolling highlights
  the active section and its node; clicking a node jumps to that card.
- **Figure stage** — each diagnostic as a card: title, output, serif caption,
  amber `derives from …` provenance chips (click to jump to a source), and a
  collapsible code block.
- **Reader header** — Outline, Variables and the full filter controls are
  visible by default; **Filters** can collapse that row when a shorter header
  is useful. The file name and compact source path live above it, while view
  actions stay together on the right. The controls filter figures, markdown,
  code and output for the active notebook. A hidden card collapses to a slim
  dashed stub that expands in place when clicked.
- **Raw notebook** (reader header) — flips the active tab to the notebook
  exactly as authored: every cell in order, `#|` directives visible,
  outputs underneath. This is the transparency view — it shows precisely
  where each card's title, caption and section came from. Click again
  (or any nav link) to return to the formatted view.
- **Open-document tabs** — the conventional horizontal strip and the left
  rail mirror each other whenever two or more notebooks, traces or
  presentations are open.
- **Application rail** (left edge, vertical) — the logo goes Home; it lists
  only open files and presentations, with separate doors to recents and the
  full presentation library.
- Responsive to mobile, keyboard-navigable, respects reduced-motion.

---

## Authoring a notebook for it

You annotate cells with `#| key: value` **directive lines at the very top of a
code cell** — all of them optional. What you leave out is inferred: an image
output is a figure, an xarray repr is a dataset, bare text is a print.

```python
#| display: figure
#| id: clim
#| depends: load
#| title: Climatology
#| caption: Note the ridge over the Tasman.
plot_climatology(ds)
```

Markdown headings open sections, and prose beneath a heading becomes the
interpretation attached to the figure it discusses.

The app's **Help** has the whole directive table: titles, captions, sections,
ids and `depends:`, card types, and grouping vs stacking.

## Presentations

Drop cards onto slides, pick a **slide layout**, and present full screen — or
lay out an A0 conference poster from the same cells. Formatting for the thing
you click lives on its contextual **Object** tab; the permanent **Ribbon
layouts** button switches the arrangement of the editor itself. A deck names
its cells by anchor, so re-running the notebook updates the slides wherever the
deck is kept: in the browser, in a `.junoview.html` file (kept beside the
notebook, it opens with it), or in the app's project file. To carry a deck
inside the notebook itself, `junoview analysis.ipynb --embed-deck
talk.junoview.html` writes it into the notebook's metadata.
Deck-wide **Design tokens** and the page-wide **Tidy page** report stay on
**Design**; neither asks you to select an unrelated object first.

Decks can also be edited without opening the browser. `open_deck` is a live
Python view with slide, item, move, remove and save operations:

```python
from junoview import open_deck

deck = open_deck("talk.junoview.html", name="Conference talk")
deck.slide(3).figures["toe_map"].place(x=8, w=60)
deck.remove_slide(7)
problems = deck.save("talk.json")   # the explicit target chooses JSON
```

## Live in Jupyter

The static page is for sharing. When you want to *explore*, `SemanticNotebook`
renders the same figure-first view **inside a notebook**, against the live
kernel — with view state that persists back to Python, and figures that
recompute from a slider.

```python
from junoview.widget import SemanticNotebook   # pip install "junoview[widget]"

view = SemanticNotebook.from_ipynb("analysis.ipynb")   # an executed notebook
view                                # hide cards, switch layout, live
view.export_html("clean.html")      # static page with hidden cards dropped
```

---

## Design notes

- The package is split by what each part does: reading notebooks
  (`junoview.notebook`), rendering them (`junoview.render`), the frontend as
  `.css`/`.js`/`.html` files (`junoview/assets/`), and the local app
  (`junoview.server`).
- No runtime dependencies: the core is pure standard library, which is why the
  in-browser build works at all. There is no build step and no Node toolchain:
  the frontend ships as the files it is written as.
- Because the static page is precomputed, its interactivity is limited to what
  can be baked in (navigation, provenance highlighting, code toggles). For a
  *live* kernel — recompute and persistent arrangement — use
  [the widget](#live-in-jupyter).

## Licence and citation

Apache-2.0 — see [LICENSE](https://junoview.com/LICENSE) and
[NOTICE](https://junoview.com/NOTICE), which also ship inside the package. If
you use Junoview in published work, please cite it as: Alex Borowiak,
*Junoview*, https://junoview.com.

The source is on [GitHub](https://github.com/alexborowiak/junoview). Bug reports and pull requests are welcome:
see [CONTRIBUTING.md](https://github.com/alexborowiak/junoview/blob/main/CONTRIBUTING.md).
