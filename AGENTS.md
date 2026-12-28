# AGENTS.md: how to write code in this repo

For anyone changing Junoview, person or coding agent. The rules have one
aim: the place for a change should be obvious, and the repo should stay
small enough to hold in your head.

## Orient first

Read [ARCHITECTURE.md](ARCHITECTURE.md) before your first change; it has a
twenty-minute reading order. The one line that matters:

```
.ipynb ─▶ junoview.notebook ─▶ Document ─▶ junoview.render ─▶ one .html file
```

`Document` is the seam. `notebook/` decides what a notebook means, `render/`
decides what it looks like, and every frontend (server, widget, web build)
uses `Document` and the `render_*` entry points, never the parser's
internals.

The deck's file format is written down in [DECK-FORMAT.md](DECK-FORMAT.md),
with a `validate()` beside it in `notebook/deck_schema.py`.

## Where code goes

- **Understanding a notebook** (parsing, classification, directives,
  provenance) goes in `src/junoview/notebook/`. **Drawing one** (HTML, CSS
  assembly, highlighting, sanitising) goes in `src/junoview/render/`. A
  change that seems to need both is probably at one of the named crossings
  listed in ARCHITECTURE.md. Read that list before adding another, and
  cross the seam in one named, commented place.
- **Frontend**: real files under `src/junoview/assets/` (css, js, html). No
  build step, no framework, no minification.
- **The deck editor** is `assets/js/deck/`: one IIFE split across the files
  `DECK_PARTS` names, joined by `assets.deck_js()` in that order. The parts
  share one closure, so they are fragments, not modules. (ES modules are
  not an option: a rendered page is opened from `file://` as often as from
  a server.) A part does not parse alone; the checks run on the assembled
  file. `99-boot.js` is last because everything above it only declares.
- **Anything that writes to disk** goes in `src/junoview/server/` only.
- **Core stays stdlib-only.** No new runtime dependencies; that is what
  lets the Pyodide browser build work.
- `docs/` is the generated GitHub Pages build. Never edit it by hand;
  regenerate it with `junoview --build-web docs`, as a deliberate deploy
  step and never as a side effect of another change.
- `src/semantic_render.py` is a compatibility shim. Keep it re-exporting
  and do not grow it. A name it exposes keeps its old spelling there even
  after a rename: alias (`new as _old`), never rewrite.
- **A leading underscore means private to its own subpackage.** A name
  imported from another subpackage (`notebook/`, `render/`, `server/`, the
  CLI) must not have one.

## Keeping the repo legible

- **Small modules, one job each.** Every file in `notebook/` and `render/`
  has a one-line description in ARCHITECTURE.md's tree. Code that fits
  none of them wants a new module; add it to the tree.
- **Section banners in the big JS files.** `app.js` and the `deck/` parts
  are navigated by `/* ---- Name ---- */` banners (`grep "/\* ----"`). New
  frontend code goes under an existing banner or a new one, never loose
  between sections.
- **Comments describe the code as it is.** Say what a thing is for and why
  it is this way: an invariant, an ordering rule, a browser quirk. Keep
  them short. No ticket numbers, dates, names, quoted requests or accounts
  of how the code used to work; that belongs in the commit message.
- **Name things once.** The package ships `py.typed`, so public signatures
  and annotations are a contract. Annotate new public functions and do not
  rename public API in passing.

## Frontend rules

- Only `page.html` and `shell.html` are `str.format` templates. The
  stylesheets and scripts are inert values substituted into them: their
  `{` braces must not be escaped, and no stylesheet may become a template.
- All of the deck editor's load-time work runs from the boot sequence in
  `99-boot.js`. Never add a boot call or an executing sub-IIFE mid-file: a
  throw during boot silently kills the whole IIFE, not only the part it
  is in.
- Adding a deck part means creating the file, listing it in `DECK_PARTS`
  and checking that `pyproject.toml` still packages the directory (a
  setuptools `*` does not cross a `/`). `tests/test_js_contract.py` and
  `tests/test_packaging.py` fail on each half.
- In the local app the editor loads when it is first needed, not with the
  page (`jvDeck` in app.js), so its boot may run seconds after app.js's
  and must not assume the page is as it was at load. A control outside the
  editor's own markup that the editor wires must be listed in app.js's
  `DOORS` (its click is held until the editor has booted), and app.js code
  that calls an editor hook (`APP.deck*`, `window.Sem*`) from the notebook
  side goes through `jvDeck.then()`. Two tests hold this:
  `tests/test_the_editor_loads_on_first_use.py` and its `_in_a_browser`
  twin.
- The only runtime network fetches are the pinned CDN URLs precached in
  `assets/js/sw.js` (Pyodide, MathJax, Plotly, Mermaid, pdf.js). A pin must
  match its loader; bump both in the same commit.
  `tests/test_js_contract.py` enforces it.

## UI rules

- Toolbar and ribbon buttons never wrap to a second row. `fitRibbon`
  (app.js) and `fitEditRibbon` (the deck editor) compact the ribbon
  instead.
- Buttons are words plus icons, never icons alone. The exceptions are the
  small `?` help buttons (`.jv-q`), the collapse arrows beside a code box
  (`.an-code-chev`), the « that collapses a side's panels (`.dock-shut`),
  the play button in the home page's wordmark (`.lp-play`) and the bin on a
  Home row (`.recent-bin`).
- A list shows only what is in use. A sidebar, rail or table that
  describes a presentation lists the styles, object types and categories
  that presentation uses: no "unused" or zero rows, no heading over an
  empty section, no dead buttons waiting for a selection.
- The design rules that `tests/test_design_rules.py` checks (no pills,
  no small capitals over headings, no coloured bar down the side of a
  box, and the rest) apply to every new surface.

## Behaviour that must not change

- **Byte-stable output.** The same notebook renders to identical bytes on
  every platform. LF endings are pinned, assets are read in text mode and
  the web-build zip is written deterministically.
- **The renderer never executes notebook code.** It reads stored outputs.
- **Untrusted HTML never goes into a page as it is.** It goes through its
  one way in: Markdown through `render/sanitize.py`, a stored output
  through `_inert` in `outputs.py` (a figure's own scripts wait for the
  reader's yes: `held_outputs`), a saved file's kept copies through
  `keptBody`, rich text through `sanitizeRich`. A new way in needs one too;
  ARCHITECTURE.md ("Invariants") lists them.
- **The local server binds localhost and token-guards every mutation.** It
  can touch anything the user can.

## Style

- Python 3.10+, 79 columns (up to 88 tolerated). Match the lines around
  you.
- `ruff check .` and `mypy` are clean; CI runs both.

## Commits

- **One to three commits for a session's work, grouped by area**, never one
  for each feature or fix. Work in the tree and commit at the end. What
  corrects something not yet in `main` is folded into its commit.
- **The maintainer's name and address are on every commit**, as author and
  committer: `git log -1 --author=Alexander` shows them. Set `user.name` and
  `user.email` before the first commit in a fresh clone. No co-author line and
  no "Generated with" line, in a commit or in a pull request.
- A branch with more commits than that is folded before it is merged. A squash
  on GitHub is not enough: it names every commit's author as a co-author.
- The message says what changed, plainly: no ticket numbers, no dates.

## Tests

- `pytest` from the repo root runs everything except the opt-in browser
  suites (see CONTRIBUTING.md).
- Many assertions are substring checks that pin a UI decision. A failure
  asks "did I mean to change this?", not "how do I make it pass". Read the
  comment on the assertion first.
- `tests/test_characterization.py` pins an MD5 of the rendered example
  page. Update `EXPECTED_MD5` and `EXPECTED_BYTES` only for a deliberate
  output change, in the same commit, and say in the message what changed.
- New logic gets a test that calls the function and checks what it
  returns, in preference to another substring check.
- Every asset JS file is syntax-checked by `tests/test_js_contract.py`.
