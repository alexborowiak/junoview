"""The client-side build: the same tool as a static site, no server.

Python runs in the visitor's browser through Pyodide, so notebooks never leave
their machine and the result is safe to host anywhere. :func:`build_web` writes
a directory that can be committed straight to GitHub Pages.

How the package reaches the browser
-----------------------------------
:func:`build_web` writes the application HTML ahead of time and a parsing
worker hands ``junoview.zip`` to Pyodide's ``unpackArchive``. Both ``import``
and :mod:`importlib.resources` work from a zip, so the CSS/JS/HTML assets load
exactly as they do on disk, in one HTTP request.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import zipfile
from contextlib import nullcontext
from importlib.metadata import PackageNotFoundError, files
from pathlib import Path

from . import assets
from ._write import write_text
from .branding import LOGO_SVG
from .notebook.loader import normalize_nb_url, stem_for
from .notebook.outputs import held_key, held_outputs
from .notebook.parser import parse_notebook
from .notebook.pptx_read import read_pptx_b64
from .notebook.presentations import plain_presentations
from .notebook.repo_trace import trace_request
from .notebook.sources import doc_from_bytes, doc_from_text
from .render.highlight import highlight_trace
from .render.page import SITE_INK, has_marked_math, render_page, render_shell
from .render.static import static_files
from .web_learn import learn_sets, write_learn

# A fixed timestamp for every zip member. Without it the archive's bytes change
# on every build, and the committed docs/ Pages build would show a diff each
# time whether or not anything in it actually changed.
_ZIP_EPOCH = (1980, 1, 1, 0, 0, 0)
_LEGAL_FILES = ("LICENSE", "NOTICE")


def _web_held(held: str, data: bytes | str) -> str:
    """The key a notebook the page asked to hold is remembered by (its
    address, or a hash of a dropped file), or "" (not held)."""
    if not held:
        return ""
    return held if _web_base(held) else held_key(data)


def _web_base(held: str) -> str | None:
    """The address the file came from, which the pictures it names by a
    path are worked out from; None for one that has none."""
    return (normalize_nb_url(held)
            if held.startswith(("http://", "https://")) else None)


def web_parse(name: str, text: str, taken_json: str = "[]",
              held: str = "") -> str:
    """Bridge for the Pyodide build: one dropped file's text -> shell HTML.

    Dispatches through the same producer table the CLI uses, so a ``.tex``,
    a ``.md`` or a ``.csv`` dropped on the web build opens the way it does
    locally, with no JavaScript parser to keep in step.
    """
    with held_outputs() if held else nullcontext():
        doc = doc_from_text(name, text, base=_web_base(held))
    doc.held = _web_held(held, text)
    return _web_finish(doc, name, taken_json)


def web_parse_b64(name: str, b64: str, taken_json: str = "[]",
                  held: str = "") -> str:
    """The binary half of the bridge: a dropped .xlsx arrives as base64
    because a workbook has no text to hand over."""
    data = base64.b64decode(b64)
    with held_outputs() if held else nullcontext():
        doc = doc_from_bytes(name, data)
    doc.held = _web_held(held, data)
    return _web_finish(doc, name, taken_json)


def web_import_pptx_b64(name: str, b64: str) -> str:
    """A PowerPoint deck dropped on the web build: the reader's answer (the
    editor's own item spec plus what was lost) as JSON, for the deck's
    specToPres. The same function the app's ``/api/importpptx`` calls, so the
    two cannot drift."""
    return json.dumps(read_pptx_b64(name, b64), ensure_ascii=False)


def web_repo_trace(req_json: str) -> str:
    """One step of a repository trace on the web build: the request app.js
    built (the traced cells, the repository's listing and the files fetched
    from GitHub so far), answered with the files still needed, or the trace
    with its code highlighted. The page fetches what is needed and asks again
    (notebook/repo_trace.py, trace_request); the app's /api/repotrace is the
    same step."""
    req = json.loads(req_json)
    out = trace_request(req if isinstance(req, dict) else {})
    return json.dumps(highlight_trace(out), ensure_ascii=False)


def _web_finish(doc, name: str, taken_json: str) -> str:
    base = re.sub(r"\.[A-Za-z0-9]+$", "", str(name)) or "notebook"
    doc.source_name = stem_for(Path(base + ".ipynb"),
                                set(json.loads(taken_json)))
    return render_shell(doc)


def _is_shipped(path: Path) -> bool:
    """Ship source and assets; skip build leftovers."""
    return (path.is_file()
            and "__pycache__" not in path.parts
            and path.suffix not in (".pyc", ".pyo"))


def _legal_text(name: str) -> str:
    """Read a legal file from a checkout or an installed distribution."""
    root = Path(__file__).resolve().parent
    candidate = root.parents[1] / name
    if candidate.is_file():
        return candidate.read_text(encoding="utf-8")
    try:
        dist_files = files("junoview") or ()
    except PackageNotFoundError:
        dist_files = ()
    for item in dist_files:
        if item.name == name:
            candidate = Path(item.locate())
            if candidate.is_file():
                return candidate.read_text(encoding="utf-8")
    raise FileNotFoundError(f"Junoview distribution has no {name}")


def bundle_package(dest: Path) -> Path:
    """Zip this package so Pyodide can unpack and import it whole.

    Written deterministically -- members sorted, timestamps fixed -- so an
    unchanged package always produces byte-identical output.
    """
    root = Path(__file__).resolve().parent
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(p for p in root.rglob("*") if _is_shipped(p)):
            arcname = Path("junoview") / path.relative_to(root)
            info = zipfile.ZipInfo(arcname.as_posix(), date_time=_ZIP_EPOCH)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes())
        for name in _LEGAL_FILES:
            info = zipfile.ZipInfo(name, date_time=_ZIP_EPOCH)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, _legal_text(name).encode("utf-8"))
    return dest


def find_example() -> Path | None:
    """Locate the bundled example notebook, if this is a source checkout.

    Installed from a wheel there is nothing to find and the web build simply
    ships without a demo -- which is what it did before this was a package too.
    """
    name = "example_climate_analysis.ipynb"
    here = Path(__file__).resolve().parent
    bases = [*here.parents[1:3], Path.cwd()]
    for base in bases:
        for candidate in (base / "examples" / name, base / name):
            if candidate.exists():
                return candidate
    return None


def find_gifs() -> Path | None:
    """Locate the demo GIFs README.md shows (junoview.com/gifs/...).

    They are about 23 MB, so they are not package data: too big to put in a
    wheel for pictures nothing in the app needs. The build copies them
    because the PyPI page links to them on the site.
    """
    here = Path(__file__).resolve().parent
    for base in [*here.parents[1:3], Path.cwd()]:
        for candidate in (base / "docs" / "gifs", base / "gifs"):
            if candidate.is_dir() and any(candidate.glob("*.gif")):
                return candidate
    return None


#: A file _write_static_files wrote: <stem>.<16 hex>.<css|js>. Only names
#: of exactly this shape are ever removed from a build directory.
_HASHED_ASSET = re.compile(
    r"^(core|app|deck|icons|pptx)\.[0-9a-f]{16}\.(css|js)$")

#: The example notebook as build_web renders it: the one URL the page
#: opens it by, and the file the rendering is written to (with the hash
#: of its content, like the assets -- see :func:`_write_example_shell`).
EXAMPLE_URL = "example_climate_analysis.ipynb"
_EXAMPLE_SHELL = re.compile(
    r"^example_climate_analysis\.shell\.[0-9a-f]{16}\.html$")

#: A name earlier builds wrote and this one no longer does: the page carries
#: its runtime inline now. Removed like a stale hashed asset, so a rebuilt
#: docs/ does not keep a file nothing loads.
_RETIRED = ("web-runtime.js",)


def _write_static_files(outdir: Path) -> list[str]:
    """Write the page's content-hashed CSS/JS beside it; return the names.

    A rebuild with changed assets writes new names, so the previous
    build's files are removed here -- otherwise a committed docs/ would
    collect every version ever deployed.
    """
    files = static_files()
    keep = {f.name for f in files}
    for old in outdir.iterdir():
        if _HASHED_ASSET.match(old.name) and old.name not in keep:
            old.unlink()
    for f in files:
        target = outdir / f.name
        if not target.exists() or target.read_bytes() != f.data:
            target.write_bytes(f.data)
    return [f.name for f in files]


def _copy_gifs(outdir: Path) -> bool:
    """Put the demo GIFs beside the page; say whether there are any.

    README.md shows them from junoview.com/gifs/, so a build into a fresh
    directory needs them copied across. Nothing on the page reads them, so
    the answer is not stamped into it.
    """
    gifs = find_gifs()
    dest = outdir / "gifs"
    if gifs and gifs.resolve() != dest.resolve():
        dest.mkdir(exist_ok=True)
        for gif in sorted(gifs.glob("*.gif")):
            target = dest / gif.name
            if not target.exists() or target.stat().st_size != gif.stat().st_size:
                target.write_bytes(gif.read_bytes())
    return dest.is_dir() and any(dest.glob("*.gif"))


#: What a home player's folder may hold: its stills and their steps.
_DEMO_FILE = re.compile(r"^(step-\d+\.webp|steps\.json)$")


def find_home_demos() -> Path | None:
    """Locate tools/home_demos/, the stills Home's players step through.

    Like the GIFs they are not package data: they live in the repo beside
    the tool that made them, outside src/, so junoview.zip -- which every
    visitor downloads to run Python -- does not carry them. An installed
    wheel has none, and its web build simply shows the features' words
    without players (app.js, the home page's click-through players).
    """
    here = Path(__file__).resolve().parent
    for base in [*here.parents[1:3], Path.cwd()]:
        candidate = base / "tools" / "home_demos"
        if candidate.is_dir() and any(candidate.glob("*/steps.json")):
            return candidate
    return None


def _copy_home_demos(outdir: Path) -> bool:
    """Put Home's stills beside the page, at demos/<player>/.

    The page is told whether they are there (``web.demos``), so it never
    downloads one to find out, and a local render, which has none, never
    shows an empty frame or asks for a picture. Only the files a player uses
    are copied, and a previous build's stills that are no longer in the set
    are removed, so a rebuilt docs/ does not keep pictures nothing shows.
    """
    src = find_home_demos()
    dest = outdir / "demos"
    if src and src.resolve() != dest.resolve():
        keep: set[Path] = set()
        for folder in sorted(p for p in src.iterdir() if p.is_dir()):
            for f in sorted(folder.iterdir()):
                if not _DEMO_FILE.match(f.name):
                    continue
                target = dest / folder.name / f.name
                keep.add(target)
                target.parent.mkdir(parents=True, exist_ok=True)
                data = f.read_bytes()
                if not target.exists() or target.read_bytes() != data:
                    target.write_bytes(data)
        for old in sorted(dest.glob("*/*")):
            if old not in keep and _DEMO_FILE.match(old.name):
                old.unlink()
    return dest.is_dir() and any(dest.glob("*/step-1.webp"))


#: The picture a shared link shows (the loader's og:image). Drawn by
#: tools/social_card.py; kept at the repo root, out of the package, so
#: it is not in the junoview.zip every visitor downloads.
SOCIAL_CARD = "social-card.png"


def _copy_social_card(outdir: Path) -> None:
    """Put social-card.png beside the page, when this is a checkout."""
    here = Path(__file__).resolve().parent
    for base in [*here.parents[1:3], Path.cwd()]:
        card = base / SOCIAL_CARD
        if card.is_file():
            target = outdir / SOCIAL_CARD
            if card.resolve() != target.resolve():
                target.write_bytes(card.read_bytes())
            return


def _write_example_shell(outdir: Path, text: str) -> dict[str, object] | None:
    """The example notebook, rendered now: what "Try the example" mounts.

    It is rendered here by the very function the browser's worker calls
    (``web_parse``, nothing else taken), so it is the same markup byte for
    byte, and the page mounts it with no Python at all.

    The file is named for its content, like the page's other files: a copy
    cached anywhere is final, and a new rendering is a new name. The previous
    build's copy is removed. Returns what the page is told (the file, the tab
    name it makes, whether it holds maths, the presentations it carries), or
    None if it cannot be rendered, in which case the page opens the example
    through Python.
    """
    try:
        shell = web_parse(EXAMPLE_URL, text, "[]")
    except Exception:
        shell = ""
    stem = re.search(r'data-nb="([^"]+)"', shell)
    data = shell.encode("utf-8")
    name = ("example_climate_analysis.shell."
            f"{hashlib.sha256(data).hexdigest()[:16]}.html")
    for old in outdir.iterdir():
        if _EXAMPLE_SHELL.match(old.name) and (old.name != name or not stem):
            old.unlink()
    if not stem:
        return None
    target = outdir / name
    if not target.exists() or target.read_bytes() != data:
        target.write_bytes(data)
    info: dict[str, object] = {"shell": name,
                               "stem": html.unescape(stem.group(1))}
    if has_marked_math(shell):
        info["math"] = 1
    decks = _example_decks(text)
    if decks:
        info["decks"] = decks
    return info


def _example_decks(text: str) -> list[str]:
    """The presentations the example carries in its metadata.

    The feature showcase rides in the example notebook, so its address
    (Home's Showcase link, or one pasted anywhere) names a deck no tab holds
    until the example is open. Told the names, the page opens the example for
    such an address and tries it again once it is there.
    """
    try:
        sem = json.loads(text).get("metadata", {}).get("semantic", {})
    except (ValueError, AttributeError):
        return []
    return [p["name"] for p in plain_presentations(
        sem.get("presentations") or sem.get("deck"))
        if not p.get("kind")]


def service_worker(version: str, core: list[str], warm: list[str]) -> str:
    """sw.js for this build: its version, and the names of the files it
    wrote that the worker keeps -- ``core`` at install (the page's own
    files), ``warm`` with the runtime once Python is up (the example:
    its rendering, and the notebook for when Python has to open it).

    Version-stamped with the package hash (token replace, not str.format
    -- the JS is full of braces) so a new build retires the old cache
    while an unchanged package produces byte-identical output, same as
    the zip itself. The names are ones this build wrote (letters, digits,
    dots), so they need no escaping inside the quotes.
    """
    return assets.sw_js().replace("__JV_VERSION__", version).replace(
        "/*__JV_ASSETS__*/", "".join(f", '{name}'" for name in core)).replace(
        "/*__JV_WARM__*/", "".join(f", '{name}'" for name in warm))


def build_web(outdir: Path, example: Path | None = None) -> None:
    """Write a deployable static web app (index.html + the packaged renderer)."""
    outdir.mkdir(parents=True, exist_ok=True)
    zip_path = bundle_package(outdir / "junoview.zip")
    # the package hash is the build's name: the worker's cache key, and the
    # stamp the loader shows so a screenshot can say which build it is
    version = hashlib.md5(zip_path.read_bytes()).hexdigest()[:12]

    # What the page is told about this build: whether Home's players have
    # their stills, and which notebooks it can open already rendered. The
    # GIFs are copied for README.md's links alone.
    _copy_gifs(outdir)
    web: dict[str, object] = {"demos": 1 if _copy_home_demos(outdir) else 0}
    # the ready presentations, each at learn/<id>/
    learn = write_learn(outdir)
    if learn:
        web["learn"] = learn
        web["sets"] = learn_sets()
    pre: dict[str, dict[str, object]] = {}
    # what the service worker keeps with the runtime once Python is up
    warm: list[str] = []
    # bundle the example so "Try the example notebook" works same-origin
    example = example or find_example()
    if example and example.exists():
        (outdir / EXAMPLE_URL).write_bytes(example.read_bytes())
        shell = _write_example_shell(
            outdir, example.read_text(encoding="utf-8"))
        if shell:
            pre[EXAMPLE_URL] = shell
            warm.append(str(shell["shell"]))
        # ...and the notebook itself: with another document open under
        # its name, "Try the example" goes through Python (webOpenUrl),
        # which fetches this -- offline, the worker's copy is the only one
        warm.append(EXAMPLE_URL)
        # also render an instant static demo (no Pyodide load, no install) —
        # a hosted, clickable "live demo above the fold"
        try:
            doc = parse_notebook(json.loads(
                example.read_text(encoding="utf-8")))
            doc.source_name = "example_climate_analysis"
            write_text(outdir / "example_climate_analysis.html",
                       render_page([doc], mode="static"))
        except Exception:
            pass
    web["pre"] = pre

    # Build the empty app here, where Python is already running. The browser
    # can show it immediately while its worker loads the parser. Its
    # stylesheets and scripts are files beside it, named for their content
    # (render/static.py): an inline script gets no code cache, so inlining
    # them would make every visit re-tokenise and recompile them on the main
    # thread.
    page = render_page([], mode="web", app_cfg={"web": web}, asset_base="")
    assets_out = _write_static_files(outdir)
    head = assets.web_loader().split("<head>", 1)[1].split("</head>", 1)[0]
    page = re.sub(r"<title>.*?</title>", "", page, count=1, flags=re.S)
    page = page.replace("<head>", "<head>\n" + head, 1)
    # The bridge to the parsing worker goes in the page: as a file of its
    # own it was a parser-blocking request in <head>, a round trip before
    # the body could even start (load-static #11). It holds no "</".
    runtime = assets.load("js/web-runtime.js").replace(
        "__JV_VERSION__", version).replace(
        "__JV_SETS__", " ".join(learn_sets()))
    if "</" in runtime:
        raise ValueError("web-runtime.js cannot be inlined: it holds '</'")
    page = page.replace("</head>",
                        f'<meta name="junoview-build" content="{version}">\n'
                        f"<script>{runtime}</script>\n</head>", 1)
    write_text(outdir / "index.html", page)
    write_text(outdir / "web-worker.js", assets.load(
        "js/web-worker.js").replace("__JV_VERSION__", version))
    for name in _RETIRED:
        stale = outdir / name
        if stale.is_file():
            stale.unlink()
    write_text(outdir / ".nojekyll", "")
    for name in _LEGAL_FILES:
        write_text(outdir / name, _legal_text(name))
    write_text(outdir / "THIRD_PARTY_NOTICES.html",
               assets.third_party_notices())
    _copy_social_card(outdir)

    # The offline, installable app: a service worker plus a manifest turn
    # the page into a PWA -- one visit caches the app, the Pyodide runtime
    # and MathJax, after which it loads with no internet and the browser
    # offers "Install app".
    write_text(outdir / "sw.js", service_worker(version, assets_out, warm))
    manifest = {
        "name": "Junoview",
        "short_name": "Junoview",
        # the one pitch (tests/test_one_pitch_everywhere.py)
        "description": "A new way to present ideas: a free presentation "
                       "editor for people who work with data — git-style "
                       "version history, layers, code boxes and figures "
                       "from your Jupyter notebooks. No sign-up.",
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        # the site's dark ink, as its Home is painted, for the splash and the
        # window bar (render/page.py SITE_INK)
        "background_color": SITE_INK,
        "theme_color": SITE_INK,
        "icons": [{"src": "icon.svg", "sizes": "any",
                   "type": "image/svg+xml", "purpose": "any"}],
    }
    write_text(outdir / "manifest.webmanifest",
               json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    write_text(outdir / "icon.svg", LOGO_SVG + "\n")
