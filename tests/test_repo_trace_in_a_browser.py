"""A figure's Trace follows its code into the repository's own files, and a
variable has a Trace of its own, in a real browser.

The fixture (tests/fixtures/repo_trace) is a small repository: a notebook
whose figure is drawn by ``plotkit.style.styled`` (a ``src/`` package) from
data ``helpers.wave`` makes, with a setting from ``%run setup_vars.py`` and
a title from ``%run constants.ipynb``. It is copied into a fresh git
repository, with a presentation whose slide shows the figure, and opened
in the app, whose /api/repotrace reads the files from the disk. The last
test is the web build's: the same files as a public GitHub repository,
GitHub's API and raw.githubusercontent.com answered by routes, Python in
the page. Opt-in like the other browser suites: set
``JUNOVIEW_BROWSER_TESTS=1`` (tests/pwshim stands in for Playwright where
it is not installed).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

FIX = Path(__file__).parent / "fixtures" / "repo_trace"
NB = "notebooks/analysis.ipynb"
TRACE = ".nbshell.tracetab:not([hidden])"


@pytest.fixture
def app(tmp_path):
    sync = pytest.importorskip("playwright.sync_api")
    git = shutil.which("git")
    if not git:
        pytest.skip("git is not installed")
    from junoview.notebook.presentations import as_presentations
    from junoview.server.app import _Server
    from junoview.server.routes import _make_handler
    from junoview.server.state import _PROJECT_FILE, _AppState

    root = tmp_path / "wave-repo"
    shutil.copytree(FIX, root)
    subprocess.run([git, "init", "-q", str(root)], check=True)
    # one slide showing the figure: Present's Code trail and the editor's
    # Where this came from read the same trace
    deck = {"name": "Trace check", "slides": [
        {"layout": "blank", "sid": "s1", "annots": [
            {"k": "cell", "x": 20, "y": 8, "w": 60, "h": 80,
             "ref": "analysis::cell:c-figure"}]}]}
    (root / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": as_presentations([deck])}), encoding="utf-8")
    state = _AppState(root)
    state.note_open(root / NB)
    httpd = _Server(("127.0.0.1", 0), _make_handler(state))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/?t={state.token}"
    with sync.sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as e:      # noqa: BLE001 -- no browser here
            pytest.skip(f"Chromium unavailable: {e}")
        ctx = browser.new_context(viewport={"width": 1366, "height": 800})
        ctx.add_init_script(
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
        ctx.route("https://cdn.jsdelivr.net/**", lambda r: r.abort())
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url, wait_until="load")
        page.wait_for_function(
            "()=>window.SemApp&&document.querySelector("
            "'.nbshell:not([hidden]) .card[data-kind=\"figure\"]')")
        # the editor (which owns the lineage) boots first: booting at its
        # idle moment it moves the page under a click aimed before it, so
        # some first clicks miss the Trace button. Its entry points are
        # checked in test_the_editor_loads_on_first_use_in_a_browser.py.
        page.evaluate("SemApp.deckLoad()")
        page.wait_for_function("typeof SemApp.deckState==='function'")
        yield page, errors
        browser.close()
    httpd.shutdown()
    httpd.server_close()


# the trace tab's cards, in order: each repository file's path, or the
# notebook card's first line of code
CARDS = """(()=>[...document.querySelectorAll(
  '.nbshell.tracetab:not([hidden]) .content > .section > .card')].map(c=>
  c.dataset.repo?('file '+c.dataset.repo)
    :('cell '+((c.querySelector('.codeinner pre.code')||{}).textContent||'')
      .split('\\n')[0])))()"""


def test_a_figures_trace_shows_the_helpers_code(app):
    page, errors = app
    page.click(".nbshell:not([hidden]) .card[data-kind='figure'] "
               ".plot-trace-btn")
    page.wait_for_selector(
        f"{TRACE} .repo-card[data-repo='notebooks/helpers.py']",
        timeout=30000)
    cards = page.evaluate(CARDS)
    # each file ahead of the cell that brings it in, in the order it
    # runs: shapes.py before helpers.py, which imports it
    assert cards == [
        "file src/plotkit/shapes.py", "file notebooks/helpers.py",
        "file src/plotkit/style.py", "cell import numpy as np",
        "file notebooks/setup_vars.py", "file notebooks/constants.ipynb",
        "cell %run setup_vars.py",
        "cell x = np.linspace(0, 1, N_POINTS)",
        "cell fig = pks.styled(x, y)"], cards
    # its words as written: the step label is set in capitals by CSS
    helpers = page.text_content(
        f"{TRACE} .repo-card[data-repo='notebooks/helpers.py']")
    assert "def wave(x):" in helpers
    assert "Lines 8–10, wave" in helpers
    assert "unused_helper" not in helpers
    assert "brought in by" in helpers and "from helpers import wave" \
        in helpers
    note = page.inner_text(f"{TRACE} .trace-repo")
    assert "This trace includes code from 5 files of wave-repo" in note
    assert "matplotlib and numpy" in note
    got = page.evaluate("""(()=>{
      var t=document.querySelector('.nbshell.tracetab:not([hidden])');
      return {graph:t.querySelectorAll('.pg-node.pg-repo').length,
        nav:t.querySelectorAll('.rail .navitem-repo').length,
        meta:t.querySelector('.railmeta').textContent};})()""")
    assert got["graph"] == 5 and got["nav"] == 5
    assert got["meta"].endswith("5 files from the repository")
    # the Tree view takes the files as nodes of their own
    page.click(f"{TRACE} .trace-viewsw .tvw:nth-child(2)")
    page.wait_for_function(
        "document.querySelectorAll('.nbshell.tracetab:not([hidden]) "
        ".treeview .tree-node').length===9")
    assert errors == []


def test_trace_this_variable_opens_its_lineage(app):
    page, errors = app
    page.click("#ab-tab-view")         # View > Variables
    page.click("#vars-btn")
    page.wait_for_selector("#varspane-body .varrow[data-name='y'] "
                           ".var-trace")
    page.click("#varspane-body .varrow[data-name='y'] .var-trace")
    page.wait_for_selector(
        f"{TRACE} .repo-card[data-repo='notebooks/helpers.py']",
        timeout=30000)
    head = page.inner_text(f"{TRACE} .tracetab-head")
    assert "variable trace" in head.lower() and "Variable y" in head
    cards = page.evaluate(CARDS)
    # y = wave(x): its lineage and helpers.py, but not the figure's
    # plotting package or the title the figure's %run brings in
    assert "file notebooks/helpers.py" in cards
    assert "file src/plotkit/style.py" not in cards
    assert "file notebooks/constants.ipynb" not in cards
    assert cards[-1] == "cell x = np.linspace(0, 1, N_POINTS)"
    # the button names its object (the pane's rows are narrow): the object
    # and the action
    label = page.inner_text("#varspane-body .varrow[data-name='y'] "
                            ".var-trace").strip()
    assert label == "Trace variable"
    assert errors == []


def test_trace_this_variable_on_an_imported_name(app):
    """`wave` is bound by `from helpers import wave`, and its cell reads
    nothing, so its trace must not hold the import alone and say nothing
    came from the repository. Its trace is helpers.py's wave, and a
    module's trace is the module."""
    page, errors = app
    page.click("#ab-tab-view")
    page.click("#vars-btn")
    page.wait_for_selector("#varspane-body .varrow[data-name='wave'] "
                           ".var-trace")
    page.click("#varspane-body .varrow[data-name='wave'] .var-trace")
    page.wait_for_selector(
        f"{TRACE} .repo-card[data-repo='notebooks/helpers.py']",
        timeout=30000)
    assert "Variable wave" in page.inner_text(f"{TRACE} .tracetab-head")
    assert page.evaluate(CARDS) == [
        "file src/plotkit/shapes.py", "file notebooks/helpers.py",
        "cell import numpy as np"]
    helpers = page.text_content(
        f"{TRACE} .repo-card[data-repo='notebooks/helpers.py']")
    assert "def wave(x):" in helpers and "unused_helper" not in helpers
    note = page.inner_text(f"{TRACE} .trace-repo")
    assert "This trace includes code from 2 files of wave-repo" in note
    # the step label's names keep their case under the capitals
    assert page.evaluate("""getComputedStyle(document.querySelector(
      '.nbshell.tracetab:not([hidden]) .repo-card .rt-names'))
      .textTransform""") == "none"
    assert errors == []


def test_where_this_came_from_opens_the_trace_at_the_file(app):
    """A file's button under From the repository must not open the plot
    trace at its head with the file's card far below: it lands on the file,
    as Made by lands on its cell."""
    page, errors = app
    page.evaluate("SemApp.deckLoad().then(function(){"
                  "SemApp.deckChoose('Trace check');})")
    page.wait_for_selector(".deck.editing .an-item")
    page.click(".deck.editing .an-item")
    page.click(".deck.editing .an-item", button="right")
    page.wait_for_selector("#canvas-menu")
    page.evaluate("""[...document.querySelectorAll('#canvas-menu button')]
      .filter(b=>/^Where this came from/.test(b.textContent.trim()))[0]
      .click()""")
    page.wait_for_function(
        "()=>{var r=document.querySelector('#provpane-list .prov-repo');"
        "return r&&!r.hidden}")
    page.evaluate("""[...document.querySelectorAll(
      '#provpane-list .prov-repo button')].filter(b=>
      b.textContent.trim()==='notebooks/constants.ipynb')[0].click()""")
    page.wait_for_function("""()=>{
      var c=document.querySelector('.nbshell.tracetab:not([hidden]) '
        +'.repo-card[data-repo="notebooks/constants.ipynb"]');
      if(!c) return false;
      var r=c.getBoundingClientRect();
      return r.top>=0&&r.top<innerHeight/2;}""", timeout=30000)
    assert errors == []


def test_the_editor_shows_the_same_files(app):
    """Where this came from and Present's Code trail ask app.js the same
    question the trace tab does, and put the answer in the same order: a
    file ahead of the cell that brings it in, and the %run cell (which the
    notebook's own chains never saw bind a name) ahead of the cells that
    read what it runs."""
    page, errors = app
    page.evaluate("SemApp.deckLoad().then(function(){"
                  "SemApp.deckChoose('Trace check');})")
    page.wait_for_selector(".deck.editing .an-item")
    page.click(".deck.editing .an-item")
    page.click(".deck.editing .an-item", button="right")
    page.wait_for_selector("#canvas-menu")
    # the menu is taller than the window and scrolls inside itself
    page.evaluate("""[...document.querySelectorAll('#canvas-menu button')]
      .filter(b=>/^Where this came from/.test(b.textContent.trim()))[0]
      .click()""")
    page.wait_for_function(
        "()=>{var r=document.querySelector('#provpane-list .prov-repo');"
        "return r&&!r.hidden}")
    where = page.evaluate("""(()=>{
      var l=document.querySelector('#provpane-list');
      var made=[],rows=[...l.children],on=false;
      rows.forEach(r=>{
        if(r.classList.contains('hd-lab')) on=/made by/i.test(r.textContent);
        else if(on&&r.tagName==='BUTTON') made.push(r.textContent.trim());
      });
      return {made:made,files:[...l.querySelectorAll('.prov-repo button')]
        .map(b=>[b.textContent.trim(),b.title])};})()""")
    assert where["made"] == ["import numpy as np", "%run setup_vars.py",
                             "x = np.linspace(0, 1, N_POINTS)",
                             "Wave figure"], where
    assert [f[0] for f in where["files"]] == [
        "src/plotkit/shapes.py", "notebooks/helpers.py",
        "src/plotkit/style.py", "notebooks/setup_vars.py",
        "notebooks/constants.ipynb"]
    assert where["files"][1][1].startswith(
        "Lines 2–3, 5 and 8–10 of notebooks/helpers.py.")
    page.evaluate("document.querySelector('#provpane-close')"
                  "&&document.querySelector('#provpane-close').click()")
    page.click("#dc-play")
    page.wait_for_selector(".vtrace .vo-repo")
    page.wait_for_function(
        "()=>document.querySelectorAll('.vtrace .vo-step').length===9")
    trail = page.evaluate("""[...document.querySelectorAll(
      '.vtrace .vo-step')].map(s=>(s.dataset.repo?'file '+s.dataset.repo
        :'cell '+s.querySelector('.vo-step-t').textContent)+' '
        +s.querySelector('.vo-num').textContent)""")
    assert trail == [
        "file src/plotkit/shapes.py 1", "file notebooks/helpers.py 2",
        "file src/plotkit/style.py 3", "cell import numpy as np 4",
        "file notebooks/setup_vars.py 5",
        "file notebooks/constants.ipynb 6", "cell %run setup_vars.py 7",
        "cell x = np.linspace(0, 1, N_POINTS) 8", "cell Wave figure 9"], trail
    page.click(".vtrace .vo-repo[data-repo='notebooks/helpers.py'] "
               ".vo-step-h")
    opened = page.text_content(
        ".vtrace .vo-repo[data-repo='notebooks/helpers.py']")
    assert "def wave(x):" in opened and "unused_helper" not in opened
    assert errors == []


# ---- the web build: a public GitHub repository, GitHub stubbed ----------

GH = "https://github.com/jv-fixture/wave-repo"
RAW = "https://raw.githubusercontent.com/jv-fixture/wave-repo/main/"


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    from decks_browser_helpers import serve
    from junoview.web import build_web
    out = tmp_path_factory.mktemp("site")
    build_web(out)
    url, stop = serve(out)
    yield url
    stop()


def test_the_web_build_fetches_only_the_files_the_trace_reads(site):
    """The repository is listed through GitHub's API as the repository
    tab always lists one (two requests: its default branch, its tree),
    the notebook opened from its tab and parsed by Python in the page
    (Pyodide, from its CDN -- the one thing fetched for real), and each
    trace's files fetched from raw.githubusercontent.com a round at a
    time, each once: never the package's __init__.py or anything else
    in the listing the traces do not read, and no further request to
    the API."""
    sync = pytest.importorskip("playwright.sync_api")
    files = sorted(p.relative_to(FIX).as_posix()
                   for p in FIX.rglob("*") if p.is_file())
    api: list[str] = []
    raw: list[str] = []

    def github_api(route):
        u = route.request.url
        api.append(u)
        if u.endswith("/repos/jv-fixture/wave-repo"):
            route.fulfill(json={"default_branch": "main"})
        elif "/git/trees/main" in u:
            route.fulfill(json={"truncated": False, "tree": [
                {"path": p, "type": "blob", "sha": f"s{i}", "size": 10}
                for i, p in enumerate(files)]})
        else:
            route.fulfill(status=404, json={"message": "Not Found"})

    def github_raw(route):
        p = route.request.url.split(RAW, 1)[-1].split("?")[0]
        raw.append(p)
        f = FIX / p
        if p in files:
            route.fulfill(body=f.read_bytes(), content_type="text/plain")
        else:
            route.fulfill(status=404, body="404: Not Found")

    with sync.sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as e:      # noqa: BLE001 -- no browser here
            pytest.skip(f"Chromium unavailable: {e}")
        ctx = browser.new_context(viewport={"width": 1366, "height": 800})
        # no service worker: what it would answer from its cache, the
        # routes below would never see
        ctx.add_init_script(
            "try{delete Navigator.prototype.serviceWorker;}catch(e){}"
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
        ctx.route("https://api.github.com/**", github_api)
        ctx.route(RAW + "**", github_raw)
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(site, wait_until="load")
        page.wait_for_function("()=>window.SemApp&&SemApp.openRepo")
        page.evaluate(f"void SemApp.openRepo('{GH}')")
        row = (".rtv-tab:not([hidden]) "
               ".rp-file[data-p='notebooks/analysis.ipynb']")
        page.wait_for_selector(row, timeout=30000)
        page.click(row)
        # Python starts in the page and reads the notebook
        try:
            page.wait_for_selector(
                ".nbshell:not([hidden]) .card[data-kind='figure'] "
                ".plot-trace-btn", timeout=240000)
        except Exception as e:      # noqa: BLE001 -- no CDN here
            browser.close()
            pytest.skip(f"Python did not start in the page: {e}")
        assert raw == ["notebooks/analysis.ipynb"], raw
        page.evaluate("SemApp.deckLoad()")   # as the app's fixture does
        page.wait_for_function("typeof SemApp.deckState==='function'")
        fig = page.evaluate("""(()=>{
          var b=document.querySelector('.nbshell:not([hidden]) '
            +'.card[data-kind="figure"] .plot-trace-btn');
          b.id='jv-test-fig-trace';return b.id;})()""")
        # first y's trace, from View > Variables: helpers.py, the src/
        # package's shapes.py it imports, setup_vars.py for N_POINTS --
        # and constants.ipynb, read to learn it defines nothing y reads
        page.click("#ab-tab-view")
        page.click("#vars-btn")
        page.click("#varspane-body .varrow[data-name='y'] .var-trace")
        page.wait_for_selector(
            f"{TRACE} .repo-card[data-repo='src/plotkit/shapes.py']",
            timeout=60000)
        assert sorted(raw[1:]) == [
            "notebooks/constants.ipynb", "notebooks/helpers.py",
            "notebooks/setup_vars.py", "src/plotkit/shapes.py"], raw
        assert "file notebooks/constants.ipynb" not in page.evaluate(CARDS)
        # then the figure's, from its card in the notebook's tab
        page.evaluate(f"document.getElementById('{fig}').click()")
        page.wait_for_selector(
            f"{TRACE} .repo-card[data-repo='src/plotkit/style.py']",
            timeout=60000)
        assert page.evaluate(CARDS) == [
            "file src/plotkit/shapes.py", "file notebooks/helpers.py",
            "file src/plotkit/style.py", "cell import numpy as np",
            "file notebooks/setup_vars.py",
            "file notebooks/constants.ipynb", "cell %run setup_vars.py",
            "cell x = np.linspace(0, 1, N_POINTS)",
            "cell fig = pks.styled(x, y)"]
        note = page.inner_text(f"{TRACE} .trace-repo")
        assert ("This trace includes code from 5 files of "
                "jv-fixture/wave-repo") in note
        # each file fetched once -- what y's trace read is not fetched
        # again -- and only the files the traces read: never the
        # package's __init__.py or anything else in the listing
        assert raw[5:] == ["src/plotkit/style.py"], raw
        # the listing was the API's only work: the files are not its
        assert len(api) == 2, api
        assert errors == []
        browser.close()
