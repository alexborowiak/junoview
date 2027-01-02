"""The ``junoview`` command line.

With no arguments it launches the local app; with notebook paths it exports a
static page. See ``junoview --help``.
"""

from __future__ import annotations

import argparse
import os
import sys
import urllib.error
from pathlib import Path

from ._write import write_text
from .notebook.deck_pack import UNPACKED_CAP
from .notebook.loader import (
    doc_from_url,
    is_url,
    load_doc,
    not_a_source,
    stem_for,
)
from .notebook.presentations import (
    as_presentations,
    deck_json,
    embed_deck,
)
from .render.page import render_page
from .server.app import run_app
from .web import build_web


def _error(what: str) -> int:
    print(f"error: {what}", file=sys.stderr)
    return 1


def _why(e: Exception) -> str:
    """Why a file did not open, or was not written, in the system's words
    and without its error number."""
    if isinstance(e, urllib.error.URLError) and isinstance(e.reason, OSError):
        e = e.reason
    return e.strerror if isinstance(e, OSError) and e.strerror else str(e)


def _deck_file(path: Path) -> list[dict]:
    """The presentations in the file ``--deck`` names; ValueError, naming
    it, when there are none to be had."""
    try:
        pres = as_presentations(
            deck_json(path.read_text(encoding="utf-8-sig"), UNPACKED_CAP))
    except (OSError, ValueError) as e:
        raise ValueError(f"{path} could not be read: {_why(e)}") from e
    if not pres:
        raise ValueError(f"{path} holds no presentation")
    return pres


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Semantic notebook environment: run with no arguments "
        "to launch the local GUI app (open .ipynb files as tabs), or pass "
        "notebook path(s) to export a static HTML page.")
    p.add_argument("notebooks", nargs="*",
                   help="path(s) to executed .ipynb notebooks; several "
                   "render as tabs in one page")
    p.add_argument("-o", "--output",
                   help="output .html (default: alongside the notebook, or "
                   "semantic_view.html for a multi-notebook bundle)")
    p.add_argument("--title", help="override the analysis title "
                   "(single-notebook export only)")
    p.add_argument("--deck", help="presentation deck JSON to use "
                   "(default: <notebook>.deck.json sidecar, then embedded "
                   "metadata)")
    p.add_argument("--embed-deck", metavar="DECK_JSON",
                   help="write DECK_JSON into the notebook's "
                   "metadata.semantic.presentations (modifies the .ipynb) "
                   "and exit")
    p.add_argument("--app", action="store_true",
                   help="launch the local GUI app (implied when no "
                   "notebooks are given); listed notebooks preload as tabs")
    p.add_argument("--root", help="app mode: the folder the app works in, "
                   "where it keeps junoview_project.json (default: a folder "
                   "given in place of a notebook, the first notebook's "
                   "folder, else the current folder)")
    p.add_argument("--port", type=int, default=None,
                   help="app mode: port to serve on (default 8765; falls "
                   "back to a free port when busy); live server: 8800")
    p.add_argument("--no-browser", action="store_true",
                   help="app mode: don't auto-open the browser")
    p.add_argument("--build-web", metavar="DIR",
                   help="write the deployable client-side web app "
                   "(index.html + this module, runs Python in the "
                   "browser via Pyodide) into DIR and exit")
    # the live server, a prototype: a separate program from the local app
    # (server/live.py says why), sharing only the command
    p.add_argument("--live-server", action="store_true",
                   help="PROTOTYPE: run a live server that several "
                   "people share presentations through, and exit on "
                   "Ctrl+C (uses --port, default 8800 here)")
    p.add_argument("--host", default="127.0.0.1",
                   help="live server: address to listen on (default "
                   "127.0.0.1, this computer only; 0.0.0.0 for others, "
                   "behind HTTPS)")
    p.add_argument("--data", help="live server: folder it keeps its "
                   "presentations in (default ./junoview-live)")
    p.add_argument("--public-url", default="",
                   help="live server: the https:// address people reach "
                   "it at, for the links it prints")
    p.add_argument("--allow-origin", action="append", default=[],
                   help="live server: another web address whose Junoview "
                   "may connect (junoview.com always can)")
    p.add_argument("--no-app", action="store_true",
                   help="live server: serve only the API, not the app")
    p.add_argument("--trust-proxy", action="store_true",
                   help="live server: it sits behind an HTTPS proxy "
                   "(Caddy, a hosting platform), so count tries by the "
                   "address the proxy forwards")
    p.add_argument("--self-test", action="store_true",
                   help="run a built-in sanity check and exit")
    args = p.parse_args(argv)

    if args.self_test:
        from ._smoke import self_test
        return self_test()

    if args.live_server:
        from .server.live import run_live_server
        # a hosting platform says its port in port and is set up by
        # environment, not flags (LIVE-SERVER.md)
        env = os.environ
        return run_live_server(
            host=args.host, port=args.port or int(env.get("PORT") or 8800),
            data=Path(d) if (d := args.data
                             or env.get("JUNOVIEW_LIVE_DATA")) else None,
            serve_app=not args.no_app, allow=tuple(args.allow_origin),
            public_url=args.public_url or env.get("JUNOVIEW_PUBLIC_URL", ""),
            trust_proxy=args.trust_proxy)

    if args.build_web:
        build_web(Path(args.build_web))
        print(f"wrote web app to {Path(args.build_web) / 'index.html'}")
        print("Deploy: commit that folder and enable GitHub Pages for "
              "it (or drop it on any static host).")
        return 0

    items = list(args.notebooks)
    local = [Path(n) for n in items if not is_url(n)]

    if args.embed_deck:
        if len(items) != 1 or not local:
            p.error("--embed-deck needs exactly one local notebook")
        if not local[0].exists():
            return _error(f"{local[0]} not found")
        # a bad deck file raises ValueError from the loader (the server
        # needs it catchable), so the CLI prints the same one-line error
        # itself
        try:
            _deck_file(Path(args.embed_deck))
            embed_deck(local[0], Path(args.embed_deck))
        except OSError as e:
            return _error(f"{local[0]} could not be written: {_why(e)}")
        except ValueError as e:
            return _error(str(e))
        print(f"embedded {args.embed_deck} into {local[0]} "
              "(metadata.semantic.presentations)")
        return 0

    if args.app or not items:
        folders = [f for f in local if f.is_dir()]
        root = Path(args.root) if args.root else folders[0] if folders \
            else local[0].parent if local else Path.cwd()
        if not root.is_dir():
            p.error(f"--root {root} is not a folder")
        preload = [n if is_url(n) else Path(n) for n in items
                   if Path(n) not in folders]
        return run_app(root, preload, port=args.port or 8765,
                       open_browser=not args.no_browser)

    bad = [f"{f} not found" if not f.exists() else not_a_source(f)
           for f in local]
    for b in filter(None, bad):
        _error(b)
    if any(bad):
        return 1

    deck = Path(args.deck) if args.deck else None
    single = len(items) == 1
    if not single and args.title:
        print("note: --title is ignored for multi-notebook bundles",
              file=sys.stderr)
    docs = []
    taken: set[str] = set()
    # the deck file and each notebook are read one at a time, so the one-line
    # error names the one that would not open. The loader raises ValueError.
    try:
        pres = _deck_file(deck) if deck is not None else []
    except ValueError as e:
        return _error(str(e))
    for n in items:
        try:
            if is_url(n):
                doc = doc_from_url(n)
                if single and args.title:
                    doc.title = args.title
                if single and pres:
                    doc.presentations = pres
                name = Path(doc.source_name + ".ipynb")
            else:
                name = Path(n)
                doc = load_doc(name, title=args.title if single else None,
                               deck_path=deck if single else None)
        except (OSError, ValueError) as e:
            return _error(f"{n} could not be read: {_why(e)}")
        doc.source_name = stem_for(name, taken)
        taken.add(doc.source_name)
        docs.append(doc)
    cfg = {"presentations": pres} if pres and not single else {}
    html_out = render_page(docs, app_cfg=cfg)
    if single and not is_url(items[0]):
        out_path = Path(items[0]).with_suffix(".html")
    elif single:
        out_path = Path(docs[0].source_name + ".html")
    else:
        out_path = (local[0].parent if local else Path.cwd()) \
            / "semantic_view.html"
    if args.output:
        # a folder is where the page goes, under the name it would have had
        given = Path(args.output)
        out_path = given / out_path.name if given.is_dir() else given
    # never over what it was made from: page.html has page.html for a name
    if any(out_path.exists() and out_path.samefile(f)
           for f in [*local, *([deck] if deck else [])]):
        return _error(f"{out_path} is one of the files being read. "
                      "Name the page with -o")
    try:
        write_text(out_path, html_out)
    except OSError as e:
        return _error(f"{out_path} could not be written: {_why(e)}")
    print(f"wrote {out_path}  ({len(html_out)//1024} KB)")
    return 0
