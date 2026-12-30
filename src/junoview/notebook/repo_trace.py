"""Provenance across a repository: the code a notebook's cells bring in.

chains.py traces one notebook: the cell that last bound each name a cell
reads. A name bound by ``from helpers import make_fig`` ends there, at the
import, although the figure is drawn by code in helpers.py. This module
follows it. It resolves each import the traced cells use to a file in the
repository, the way Python would from the notebook's folder, the
repository's root and a ``src/`` layout (and a literal ``sys.path.append``
in the notebook); parses that file with :mod:`ast`; and keeps only the
top-level definitions the traced cells use, then what those use in turn, in
the same file and through the file's own imports of the repository's files.
``%run file.py`` and ``%run other.ipynb`` are followed the same way.
Installed packages and the standard library are named, never followed; a
``*`` import is named, never expanded.

Nothing is executed and nothing is fetched here. The caller hands in the
repository's file list and a ``read`` that returns a file's text, or None
when it cannot have it: the app reads the disk (server/routes.py), the web
build fetches from GitHub a few files at a time (web.py and
:func:`trace_request`, which says which files it still needs).
"""

from __future__ import annotations

import ast
import builtins
import json
import posixpath
import re
import shlex
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from .classify import _parse_or_none, _parsed, _strip_magics

Reader = Callable[[str], "str | None"]

# a notebook's own names that are not Python's: never a sign that a %run
# brought a name in
_BUILTINS = frozenset(dir(builtins)) | {
    "display", "get_ipython", "In", "Out", "exit", "quit"}
_STDLIB = frozenset(getattr(sys, "stdlib_module_names", ())) | {
    "__future__"}

# Installed packages a notebook imports by name. Only consulted when no
# repository is open, to say which imports may be the notebook's own
# files: with a repository, its file list says what is local.
KNOWN_PACKAGES = frozenset({
    "IPython", "PIL", "altair", "arviz", "astropy", "attr", "attrs",
    "bokeh", "boto3", "bs4", "cartopy", "cftime", "click", "cmocean",
    "cv2", "dash", "dask", "datasets", "emcee", "folium", "geopandas",
    "gensim", "google", "h5py", "holoviews", "iris", "ipywidgets", "jax",
    "joblib", "keras", "lightgbm", "lmfit", "matplotlib", "metpy",
    "mpl_toolkits", "netCDF4", "networkx", "nltk", "numba", "numpy",
    "openpyxl", "pandas", "plotly", "polars", "pooch", "pyarrow", "pydantic",
    "pymc", "pyproj", "pytest", "rasterio", "regionmask", "requests",
    "rich", "scipy", "seaborn", "shapely", "skimage", "sklearn", "spacy",
    "sqlalchemy", "statsmodels", "streamlit", "sympy", "tensorflow",
    "torch", "torchvision", "tqdm", "transformers", "xarray", "xesmf",
    "xgboost", "yaml", "zarr",
})

# What one trace reads at most: a notebook importing a big package of its
# own must not read the whole repository to draw one figure's lineage.
# A notebook a %run names is mostly its stored outputs -- a few figures
# are megabytes -- and only its code is read, so its own cap is on the
# file and MAX_CHARS is on the code in it.
MAX_FILES = 40
MAX_CHARS = 1_000_000
MAX_NOTEBOOK_CHARS = 30_000_000


def max_chars(path: str) -> int:
    """The most of a file the trace reads: its text, for a notebook the
    whole file with its outputs (the app's route asks before reading)."""
    return (MAX_NOTEBOOK_CHARS if path.lower().endswith(".ipynb")
            else MAX_CHARS)


def notebook_code(text: str) -> str:
    """A notebook's text with only what the trace reads of it, its cells'
    kinds and code -- not its stored outputs, megabytes for a few figures.
    The app's route keeps a %run notebook so (the web build's rtSlim, in
    app.js, does the same before handing one to Python); text that is not
    a notebook is handed back as it is, to be said to be one."""
    try:
        nb = json.loads(text.removeprefix("﻿"))
        cells = nb.get("cells") if isinstance(nb, dict) else None
    except ValueError:
        return text
    if not isinstance(cells, list):
        return text
    return json.dumps({"cells": [
        {"cell_type": c.get("cell_type"), "source": c.get("source")}
        for c in cells if isinstance(c, dict)]}, ensure_ascii=False)

_RUN_RE = re.compile(r"^\s*%run\s+(.+?)\s*$")
_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef,
           ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


@dataclass
class TraceCell:
    """One notebook card handed to the trace: its id (the card id the page
    knows it by), its code as shown, and whether it is in the lineage. A
    cell outside the lineage is read only for its ``%run`` lines and its
    ``sys.path`` changes: the names a %run brings in are invisible to
    chains.py, so the cell that runs a file is found here, not there."""
    id: str
    code: str
    traced: bool = True


@dataclass
class _Binding:
    local: str                 # the name the import binds ("*": a * import)
    module: str                # dotted, as written ("" for `from . import x`)
    attr: str | None           # `from M import attr`; None: a module object
    level: int = 0             # leading dots of a relative import
    via: str = ""              # the import, as one line of source
    # `import pkg.a` binds pkg, and names the submodule a: ("a",). Two
    # such imports bind the same name; each brings in its own submodule
    sub: tuple[str, ...] = ()


@dataclass
class _Module:
    path: str
    lines: list[str]
    body: list[ast.stmt]
    defs: dict[str, list[int]] = field(default_factory=dict)
    star: list[int] = field(default_factory=list)
    runs: list[str] = field(default_factory=list)     # %run lines (.ipynb)
    cells: list[tuple[int, int]] = field(default_factory=list)  # (line, cell)


# ---- reading statements ----------------------------------------------------

def _import_names(node: ast.Import | ast.ImportFrom) -> set[str]:
    return {(a.asname or a.name.split(".")[0])
            for a in node.names if a.name != "*"}


def _binds(stmt: ast.AST) -> set[str]:
    """The names a top-level statement binds in its module: a def's or a
    class's name, assignment targets, import names -- looking into
    ``if``/``try``/``for``/``with`` blocks (their bindings are globals) but
    never into a function, a class body or a comprehension. A loop, not a
    recursion: an expression a thousand levels deep is still a statement
    to read."""
    out: set[str] = set()
    todo: list[ast.AST] = [stmt]
    while todo:
        n = todo.pop()
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef,
                          ast.ClassDef)):
            out.add(n.name)
            continue
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            out.update(_import_names(n))
            continue
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            out.add(n.id)
        if isinstance(n, _SCOPES):
            continue
        todo.extend(ast.iter_child_nodes(n))
    return out


def _bindings(stmt: ast.AST) -> list[_Binding]:
    """Every import binding a statement makes in its own scope, nested
    blocks included (a ``try: import x`` / ``except ImportError``
    fallback) but not what a function or class of it imports inside
    itself (:func:`_inner_imports`)."""
    out: list[_Binding] = []
    for n in _walk_scope(stmt):
        if isinstance(n, ast.Import):
            via = ast.unparse(n)
            for a in n.names:
                if a.asname:
                    out.append(_Binding(a.asname, a.name, None, 0, via))
                else:
                    parts = a.name.split(".")
                    out.append(_Binding(parts[0], parts[0], None, 0, via,
                                        tuple(parts[1:])))
        elif isinstance(n, ast.ImportFrom):
            via = ast.unparse(n)
            for a in n.names:
                out.append(_Binding("*" if a.name == "*" else
                                    (a.asname or a.name),
                                    n.module or "", a.name, n.level or 0,
                                    via))
    return out


def _walk_scope(node: ast.AST) -> Iterable[ast.AST]:
    """ast.walk, but not into a function, lambda, class body or
    comprehension below ``node``."""
    todo = [node]
    while todo:
        n = todo.pop()
        yield n
        if n is node or not isinstance(n, _SCOPES):
            todo.extend(ast.iter_child_nodes(n))


def _reads(node: ast.AST) -> dict[str, set[tuple[str, ...]]]:
    """The names ``node`` reads from the scope around it, each with the
    attribute paths read off it (``np.linspace`` reads np with
    ("linspace",)). A name bound inside a function, lambda, class body or
    comprehension of the node is that scope's own and is not read from
    outside -- one set for the whole node, which over-excludes only when an
    inner scope and the outside share a name."""
    local: set[str] = set()
    glob: set[str] = set()
    # a loop, not a recursion (see _binds)
    todo: list[tuple[ast.AST, bool]] = [(node, False)]
    while todo:
        n, inside = todo.pop()
        if isinstance(n, ast.Global):
            glob.update(n.names)
        if inside:
            if isinstance(n, ast.arg):
                local.add(n.arg)
            elif isinstance(n, ast.Name) and isinstance(n.ctx,
                                                        (ast.Store, ast.Del)):
                local.add(n.id)
            elif isinstance(n, (ast.Import, ast.ImportFrom)):
                local.update(_import_names(n))
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef,
                                ast.ClassDef)):
                local.add(n.name)
        deeper = inside or isinstance(n, _SCOPES)
        todo.extend((c, deeper) for c in ast.iter_child_nodes(n))
    return _chains(node, local - glob)


def _reads_back(stmt: ast.AST, name: str) -> bool:
    """Whether a statement that binds ``name`` builds on the value it had:
    it reads it (``X = X + 1``, ``f = cache(f)``) or adds to it in place
    (``X += [2]``, whose target is a store and so not one of the reads)."""
    if name in _reads(stmt):
        return True
    return any(isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name)
               and n.target.id == name for n in _walk_scope(stmt))


def _chains(node: ast.AST, local: set[str]) -> dict[str, set[tuple[str, ...]]]:
    """Every name ``node`` loads, but those in ``local``, with the
    attribute paths read off it."""
    reads: dict[str, set[tuple[str, ...]]] = {}
    inner = {id(n.value) for n in ast.walk(node)
             if isinstance(n, ast.Attribute)
             and isinstance(n.value, ast.Attribute)}
    taken: set[int] = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Attribute) and id(n) not in inner:
            parts: list[str] = []
            v: ast.AST = n
            while isinstance(v, ast.Attribute):
                parts.append(v.attr)
                v = v.value
            if isinstance(v, ast.Name) and isinstance(v.ctx, ast.Load):
                taken.add(id(v))
                if v.id not in local:
                    reads.setdefault(v.id, set()).add(tuple(reversed(parts)))
    for n in ast.walk(node):
        if (isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
                and id(n) not in taken and n.id not in local):
            reads.setdefault(n.id, set()).add(())
    return reads


def _inner_imports(st: ast.AST) -> list[tuple[_Binding,
                                              set[tuple[str, ...]]]]:
    """The imports written inside a function or a class of ``st``
    (``def f(): from .util import g``), each with what ``st`` reads off
    the name it binds. _reads leaves them out -- a name bound in a
    function is the function's own -- and the code they bring in is
    still the code the function runs."""
    found: list[_Binding] = []
    # a loop, not a recursion (see _binds); in source order
    todo: list[tuple[ast.AST, bool]] = [(st, False)]
    while todo:
        n, inside = todo.pop()
        if inside and isinstance(n, (ast.Import, ast.ImportFrom)):
            found.extend(b for b in _bindings(n) if b.local != "*")
            continue
        deeper = inside or isinstance(n, _SCOPES)
        todo.extend(reversed([(c, deeper) for c in ast.iter_child_nodes(n)]))
    if not found:
        return []
    uses = _chains(st, set())
    return [(b, uses.get(b.local) or {()}) for b in found]


def _literal_path(node: ast.AST, depth: int = 0) -> str | None:
    """A path written out in the code, relative to the notebook's folder --
    what ``sys.path.append(...)`` is usually given: a string;
    ``os.path.join`` / ``abspath`` / ``realpath`` / ``normpath`` of paths;
    ``str(...)``; ``Path(...)`` (``pathlib.Path``, ``PurePath``) and its
    ``/``, ``.resolve()``, ``.absolute()`` and ``.parent``;
    ``os.getcwd()`` and ``Path.cwd()``, the notebook's own folder. None
    for anything else (a variable, an environment variable)."""
    if depth > 20:
        return None
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value.replace("\\", "/")
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        a = _literal_path(node.left, depth + 1)
        b = _literal_path(node.right, depth + 1)
        return None if a is None or b is None else posixpath.join(a, b)
    if isinstance(node, ast.Attribute) and node.attr == "parent":
        p = _literal_path(node.value, depth + 1)
        return None if p is None else posixpath.normpath(
            posixpath.join(p, ".."))
    if not isinstance(node, ast.Call):
        return None
    f = node.func
    fn = f.attr if isinstance(f, ast.Attribute) else (
        f.id if isinstance(f, ast.Name) else "")
    if fn in ("getcwd", "cwd") and not node.args:
        return "."
    if isinstance(f, ast.Attribute) and fn in ("resolve", "absolute",
                                               "expanduser"):
        return _literal_path(f.value, depth + 1)
    args = [_literal_path(a, depth + 1) for a in node.args]
    if not args or any(a is None for a in args):
        return None
    paths = [str(a) for a in args]
    if fn in ("join", "Path", "PurePath", "PurePosixPath",
              "PureWindowsPath", "PosixPath", "WindowsPath"):
        return posixpath.join(*paths)
    if fn in ("abspath", "realpath", "normpath", "str", "fspath") \
            and len(paths) == 1:
        return paths[0]
    if fn == "dirname" and len(paths) == 1:
        return posixpath.normpath(posixpath.join(paths[0], ".."))
    return None


def _path_roots(tree: ast.Module) -> list[str]:
    """``sys.path.append("../src")``, ``sys.path.insert(0, "..")`` and
    ``sys.path.extend([...])``: the folders a notebook puts on its own
    import path, relative to it."""
    out: list[str] = []
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr in ("append", "insert", "extend")):
            continue
        owner = n.func.value
        if not (isinstance(owner, ast.Attribute) and owner.attr == "path"
                and isinstance(owner.value, ast.Name)
                and owner.value.id == "sys"):
            continue
        arg = n.args[-1] if n.args else None
        given = (list(arg.elts) if n.func.attr == "extend"
                 and isinstance(arg, (ast.List, ast.Tuple))
                 else [arg] if arg is not None else [])
        for a in given:
            p = _literal_path(a)
            if p is not None:
                out.append(p)
    return out


def _run_target(arg: str) -> tuple[str, bool] | None:
    """A ``%run`` line's argument -> (file, False) or (module, True), past
    its options (``-i``, ``-t``, ``-N5``...). None when it names nothing.
    A Windows path's backslashes are folders, not escapes: POSIX shlex
    would make ``scripts\\setup.py`` "scriptssetup.py"."""
    arg = arg.replace("\\", "/")
    try:
        toks = shlex.split(arg)
    except ValueError:
        toks = arg.split()
    i = 0
    while i < len(toks):
        t = toks[i]
        if t == "-m":
            return (toks[i + 1], True) if i + 1 < len(toks) else None
        if t.startswith("-"):
            i += 1
            continue
        return t, False
    return None


def _run_lines(code: str) -> list[str]:
    return [m.group(1) for m in map(_RUN_RE.match, code.splitlines()) if m]


def _module_from_text(path: str, text: str) -> _Module | str:
    """A file's text -> its module, or the reason it is not one. A UTF-8
    byte order mark (Windows editors write one) is not code: Python
    imports such a file, and so does the trace."""
    text = text.removeprefix("﻿")
    if path.lower().endswith(".ipynb"):
        return _module_from_notebook(path, text)
    try:
        tree = _parsed(text)
    except SyntaxError as e:
        return (f"{path} is not valid Python (line {e.lineno}), so the "
                "trace does not follow its code.")
    except (ValueError, RecursionError, MemoryError):
        return f"{path} could not be read as Python."
    return _indexed(_Module(path, text.splitlines(), list(tree.body)))


def _module_from_notebook(path: str, text: str) -> _Module | str:
    """Another notebook a ``%run`` names: its code cells, one after
    another, as one module. Magic lines become blank lines, so every
    statement keeps its line, and each line knows its cell."""
    try:
        nb = json.loads(text)
        cells = nb.get("cells") or []
    except (ValueError, AttributeError):
        return f"{path} could not be read as a notebook."
    lines: list[str] = []
    starts: list[tuple[int, int]] = []
    runs: list[str] = []
    for n, c in enumerate(cells, 1):
        if not isinstance(c, dict) or c.get("cell_type") != "code":
            continue
        src = c.get("source") or ""
        src = "".join(src) if isinstance(src, list) else str(src)
        starts.append((len(lines) + 1, n))
        for ln in src.splitlines():
            if ln.lstrip().startswith(("%", "!")):
                m = _RUN_RE.match(ln)
                if m:
                    runs.append(m.group(1))
                lines.append("")
            else:
                lines.append(ln)
        lines.append("")             # no statement runs on past its cell
    tree = _parse_or_none("\n".join(lines))
    if tree is None:
        # one cell that does not parse should not lose the others
        body: list[ast.stmt] = []
        for k, (first, _n) in enumerate(starts):
            last = (starts[k + 1][0] - 1) if k + 1 < len(starts) \
                else len(lines)
            part = _parse_or_none("\n" * (first - 1)
                                  + "\n".join(lines[first - 1:last]))
            if part is not None:
                body.extend(part.body)
    else:
        body = list(tree.body)
    mod = _indexed(_Module(path, lines, body))
    mod.runs, mod.cells = runs, starts
    return mod


def _indexed(mod: _Module) -> _Module:
    for i, st in enumerate(mod.body):
        if isinstance(st, ast.ImportFrom) and any(a.name == "*"
                                                  for a in st.names):
            mod.star.append(i)
        for n in _binds(st):
            mod.defs.setdefault(n, []).append(i)
    return mod


def _kind(st: ast.stmt) -> str:
    if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return "function"
    if isinstance(st, ast.ClassDef):
        return "class"
    if isinstance(st, (ast.Import, ast.ImportFrom)):
        return "import"
    return "value"


def _first_line(mod: _Module, st: ast.stmt) -> int:
    """Where a statement starts as a reader sees it: its decorators, and
    the comment lines right above it."""
    first = min([st.lineno] + [d.lineno for d in
                               getattr(st, "decorator_list", [])])
    while first > 1 and mod.lines[first - 2].lstrip().startswith("#"):
        first -= 1
    return first


def _cell_of(mod: _Module, line: int) -> tuple[int, int]:
    """A notebook module's line -> (cell number, line in that cell)."""
    cell, start = 0, 1
    for first, n in mod.cells:
        if first > line:
            break
        cell, start = n, first
    return cell, line - start + 1


def _norm(path: str) -> str | None:
    """A repository-relative path, or None when it climbs out of it."""
    p = posixpath.normpath(path.replace("\\", "/"))
    if p in (".", ""):
        return ""
    if p == ".." or p.startswith("../") or p.startswith("/"):
        return None
    return p


def _join(*parts: str) -> str:
    return "/".join(p for p in parts if p)


# ---- the trace ---------------------------------------------------------------

_Target = tuple[str | None, str | None]       # (file, package folder)
_DEEP = ("Some of the code is nested too deeply for the trace to follow to "
         "the end; the trace shows the code it reached.")


def _and(items: list[str]) -> str:
    """'a', 'a and b', 'a, b and c'."""
    if len(items) < 2:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _claims(sub: tuple[str, ...], chain: tuple[str, ...]) -> bool:
    """Whether an attribute path read off ``pkg`` goes through the
    submodule ``import pkg.<sub>`` names: ``pkg.a.f`` through ``a``."""
    return chain[:len(sub)] == sub


def _share(b: _Binding, chains: set[tuple[str, ...]],
           subs: list[tuple[str, ...]]) -> set[tuple[str, ...]]:
    """The attribute paths one import binding follows, of those read off
    its name. ``import pkg.a`` and ``import pkg.b`` both bind pkg: each
    follows the paths through its own submodule, and both the paths
    through neither -- so pkg/b.py is said to come from ``import pkg.b``,
    not from whichever import was read first."""
    if not subs:
        return chains
    mine = {c for c in chains if b.sub and _claims(b.sub, c)}
    rest = {c for c in chains if not any(_claims(s, c) for s in subs)}
    return mine | rest


class _Tracer:
    def __init__(self, nb_path: str, files: Iterable[str], read: Reader,
                 why: dict[str, str] | None = None,
                 names: Iterable[str] = (),
                 scope: str = "the repository") -> None:
        self.files = {f for f in (_norm(str(x)) for x in files) if f}
        self.dirs: set[str] = set()
        for f in self.files:
            d = posixpath.dirname(f)
            while d and d not in self.dirs:
                self.dirs.add(d)
                d = posixpath.dirname(d)
        # the notebook traced: its cells are the trace's own, never a
        # file a %run brings in (a notebook it runs may run it back)
        self.nb_path = _norm(nb_path) or ""
        self.nb_dir = posixpath.dirname(self.nb_path)
        # the caller's own dict, kept: the app's reader adds to it as it
        # reads (a file too large to follow)
        self.read, self.why = read, (why if why is not None else {})
        roots = [self.nb_dir, ""] + (["src"] if "src" in self.dirs else [])
        self.roots = list(dict.fromkeys(roots))
        # a variable's trace (View > Variables): the variable's own name,
        # read by its cell -- `from helpers import wave` binds wave and
        # reads nothing, and the trace of wave is helpers.py's wave
        self.names = {str(n) for n in names if n}
        # what the listing is, in the sentences: "the repository", or on
        # the web "the folder notebooks" for a repository opened at one
        self.scope = scope or "the repository"
        self.cells: list[TraceCell] = []
        self.mods: dict[str, _Module | None] = {}
        self.included: dict[str, set[int]] = {}
        self.followed: set[tuple] = set()
        # (file, name) asked of a notebook's %run files: two notebooks
        # that %run each other, and a third both run, must not send the
        # search back and forth (test_a_cycle_of_imports_ends)
        self.asked: set[tuple[str, str]] = set()
        self.first: dict[str, int] = {}        # file -> first cell's index
        # file -> (the import that first reached it, the file it is in;
        # "" for the notebook)
        self.via: dict[str, tuple[str, str]] = {}
        self.deps: dict[str, list[str]] = {}
        self.readers: dict[str, list[str]] = {}    # %run cell -> readers
        self.cell_reads: dict[str, set[str]] = {}  # traced cell -> names
        # a folder the notebook puts on sys.path -> the cell that does;
        # that cell -> the cells whose imports were found through it
        self.root_of: dict[str, str] = {}
        self.path_readers: dict[str, list[str]] = {}
        self.external: set[str] = set()
        # a top-level module found nowhere -> the import that names it
        self.unfound: dict[str, str] = {}
        self.notes: list[str] = []
        self.problems: list[str] = []
        self.cell = 0
        self.via_now: tuple[str, str] = ("", "")

    def _say(self, bucket: list[str], text: str) -> None:
        if text not in bucket:
            bucket.append(text)

    # -- where a module lives
    def _find(self, base: str) -> _Target | None:
        """'a/b' in one folder of the import path -> (file, package
        folder), looked for as Python's finder does: a package
        (a/b/__init__.py) before a module (a/b.py). A folder with neither
        -- a namespace package, or a folder of data -- is no hit here: on
        the import path, a module in a later folder beats it
        (:meth:`_target`)."""
        init = _join(base, "__init__.py")
        if init in self.files:
            return init, base
        if base + ".py" in self.files:
            return base + ".py", None
        return None

    def _find_ns(self, base: str) -> _Target | None:
        """:meth:`_find`, or a folder of modules with no __init__.py --
        inside a package, or for a relative import, where there is only
        the one folder to look in."""
        hit = self._find(base)
        if hit is None and base in self.dirs:
            return None, base
        return hit

    def _package(self, d: str) -> _Target:
        init = _join(d, "__init__.py")
        return (init if init in self.files else None), d

    def _target(self, dotted: str, level: int,
                from_dir: str) -> _Target | None:
        parts = [p for p in dotted.split(".") if p]
        if level:
            d = from_dir
            for _ in range(level - 1):
                if not d:
                    return None          # above the repository's root
                d = posixpath.dirname(d)
            return self._find_ns(_join(d, *parts)) if parts \
                else self._package(d)
        if not parts or parts[0] in _STDLIB:
            return None
        ns: _Target | None = None
        ns_root = ""
        for root in self.roots + ([from_dir] if from_dir not in self.roots
                                  else []):
            base = _join(root, *parts)
            hit = self._find(base)
            if hit is not None:
                self._through(root)
                return hit
            if ns is None and base in self.dirs:
                ns, ns_root = (None, base), root
        if ns is not None:
            self._through(ns_root)
        return ns

    def _through(self, root: str) -> None:
        """A module was found in a folder a cell puts on sys.path: that
        cell is part of the trace, ahead of the cell importing it."""
        cid = self.root_of.get(root)
        if cid is None or not self.cells:
            return
        cur = self.cells[min(self.cell, len(self.cells) - 1)].id
        if cur and cur != cid:
            got = self.path_readers.setdefault(cid, [])
            if cur not in got:
                got.append(cur)

    def _elsewhere(self, top: str) -> str:
        """A folder or a .py named ``top`` anywhere in the repository --
        what a module the trace could not find may be -- or ''."""
        dirs = sorted(d for d in self.dirs if posixpath.basename(d) == top)
        if dirs:
            return f"a folder {dirs[0]}"
        mods = sorted(f for f in self.files
                      if posixpath.basename(f) == top + ".py")
        return f"a file {mods[0]}" if mods else ""

    # -- reading a file, at most once
    def _module(self, path: str) -> _Module | None:
        if path in self.mods:
            return self.mods[path]
        if sum(1 for m in self.mods.values() if m is not None) >= MAX_FILES:
            self._say(self.problems,
                      f"The trace reads at most {MAX_FILES} of the "
                      f"repository’s files, so {path} was not read.")
            self.mods[path] = None
            return None
        text = self.read(path)
        mod: _Module | None = None
        if text is None:
            self._say(self.problems, self.why.get(
                path, f"{path} could not be read from the repository."))
        elif len(text) > max_chars(path):
            self._say(self.problems,
                      f"{path} is too large to follow "
                      f"({len(text) // 1000:,} kB).")
        else:
            got = _module_from_text(path, text)
            if isinstance(got, str):
                self._say(self.problems, got)
            elif sum(len(ln) + 1 for ln in got.lines) > MAX_CHARS:
                self._say(self.problems,
                          f"{path} holds too much code to follow "
                          f"(over {MAX_CHARS // 1000:,} kB).")
            else:
                mod = got
        self.mods[path] = mod
        return mod

    # -- following an import binding
    def _follow(self, b: _Binding, chains: set[tuple[str, ...]],
                from_dir: str, src: str | None, whole: bool = False) -> None:
        # what a file reached from here says brought it in: this import,
        # and the file it is in when it is not the notebook's
        was = self.via_now
        self.via_now = (b.via, src or "")
        try:
            self._follow_one(b, chains, from_dir, src, whole)
        finally:
            self.via_now = was

    def _follow_one(self, b: _Binding, chains: set[tuple[str, ...]],
                    from_dir: str, src: str | None, whole: bool) -> None:
        dots = "." * b.level + b.module
        if b.local == "*":
            t = self._target(b.module, b.level, from_dir)
            if t is None or t[0] is None:
                if not b.level and b.module:
                    self._not_here(b.module.split(".")[0], b.via)
                return
            self._say(self.notes,
                      f"from {dots} import * ({t[0]}) is named but not "
                      "followed: a * import does not list the names it "
                      "brings in. Write the import out name by name "
                      f"(from {dots} import a, b) and the trace follows "
                      "each name.")
            return
        if b.attr is not None:
            dotted = f"{b.module}.{b.attr}" if b.module else b.attr
            sub = self._target(dotted, b.level, from_dir)
            if sub is not None:           # `from pkg import submodule`
                self._follow_module(sub, dotted, chains, src, whole)
                return
            t = self._target(b.module, b.level, from_dir)
            if t is None:
                self._outside(b, b.module or b.attr, src)
                return
            if t[0] is None:
                where = (f"The folder {t[1]}" if t[1]
                         else "The repository’s top folder")
                self._say(self.problems,
                          f"{where} has no {b.attr}, so the trace stops at "
                          f"{b.via or 'the import of ' + b.attr}.")
                return
            self._edge(src, t[0])
            self._want(t[0], b.attr, chains, missing=True)
            return
        t = self._target(b.module, b.level, from_dir)
        if t is None:
            self._outside(b, dots, src)
            return
        self._follow_module(t, b.module, chains, src, whole)

    def _outside(self, b: _Binding, dotted: str, src: str | None) -> None:
        if b.level:
            self._say(self.problems,
                      f"There is no module {'.' * b.level + dotted.lstrip('.')}"
                      f" next to {src or 'the notebook'} in the repository, "
                      f"so the trace stops at {b.via or 'the import'}.")
        else:
            self._not_here(b.module.split(".")[0], b.via)

    def _not_here(self, top: str, via: str) -> None:
        """A module that is no file of the repository the trace can find:
        an installed package or the standard library, named and not
        followed -- or, when it is neither of the packages the trace
        knows, said to be missing, never called installed (a helper the
        notebook's import path finds in a way the trace cannot read is
        named with the folder it may be)."""
        if not top:
            return
        if top in _STDLIB or top in KNOWN_PACKAGES:
            self.external.add(top)
            return
        where = self._elsewhere(top)
        if where:
            self._say(self.problems,
                      f"The trace could not find {top} from the "
                      "notebook’s folder or the top of the repository, "
                      f"though the repository has {where}: the notebook may "
                      "put it on Python’s import path in a way the "
                      "trace cannot read. The trace stops at "
                      f"{via or 'the import of ' + top}.")
            return
        self.unfound.setdefault(top, via)

    def _follow_module(self, t: _Target, dotted: str,
                       chains: set[tuple[str, ...]],
                       src: str | None, whole: bool = False) -> None:
        """A module object read through attribute paths: ``helpers.f``
        wants f from helpers; ``pkg.sub.g`` finds pkg/sub.py first. With
        ``whole`` -- the module is the variable traced -- a path that ends
        at the module brings in all of it."""
        for chain in chains or {()}:
            file, pkg = t
            k = 0
            # down the sub-packages while the path names one
            while k < len(chain) and pkg is not None:
                hit = self._find_ns(_join(pkg, chain[k]))
                if hit is None:
                    break
                file, pkg = hit
                k += 1
            if file is None:
                continue             # a folder of modules, read as a whole
            self._edge(src, file)
            if k < len(chain):
                self._want(file, chain[k], {chain[k + 1:]}, missing=True)
            elif whole:
                self._whole(file)
            elif self._module(file) is not None:
                self._say(self.notes,
                          f"{dotted} ({file}) is used as a whole module, so "
                          "the trace does not pick out one definition from "
                          f"{file}.")

    def _whole(self, path: str) -> None:
        """Every definition of a module, and what each uses: a variable
        that is a module (`import plotkit.style as pks`) is made by all
        of it. Its imports come in as its definitions read them."""
        mod = self._module(path)
        if mod is None:
            return
        for n, idxs in list(mod.defs.items()):
            if any(not isinstance(mod.body[i], (ast.Import, ast.ImportFrom))
                   for i in idxs):
                self._want(path, n, {()})

    def _edge(self, src: str | None, dst: str) -> None:
        if src is not None and src != dst:
            d = self.deps.setdefault(src, [])
            if dst not in d:
                d.append(dst)

    # -- one name from one file
    def _run_def(self, path: str, name: str, seen: set[str]) -> bool:
        """Whether ``name`` is defined by the file ``path``, or by a file
        it %runs, or one that runs -- each file looked in once."""
        mod = self._module(path)
        if mod is None:
            return False
        if name in mod.defs:
            return True
        for run in mod.runs:
            rp = self._run_file(run, posixpath.dirname(path))
            if rp and rp not in seen and rp != self.nb_path:
                seen.add(rp)
                if self._run_def(rp, name, seen):
                    return True
        return False

    def _want(self, path: str, name: str, chains: set[tuple[str, ...]],
              missing: bool = False) -> None:
        mod = self._module(path)
        if mod is None:
            return
        idxs = mod.defs.get(name)
        if not idxs:
            if (path, name) in self.asked:
                return
            self.asked.add((path, name))
            # the last file run that defines it is the one that counts
            for run in reversed(mod.runs):
                rp = self._run_file(run, posixpath.dirname(path))
                if not rp or rp == self.nb_path or (rp, name) in self.asked \
                        or not self._run_def(rp, name, {path, rp}):
                    continue
                self._edge(path, rp)
                was = self.via_now
                self.via_now = (f"%run {run}", path)
                try:
                    self._want(rp, name, chains)
                finally:
                    self.via_now = was
                return
            if mod.star:
                self._say(self.notes,
                          f"{name} may come from a * import in {path}; a * "
                          "import is named but not followed.")
            elif missing:
                self._say(self.problems,
                          f"{path} has no {name} at its top level, so the "
                          f"trace stops at the import of {name}.")
            return
        need = self._needed(mod, idxs, name)
        # `import pkg.a` and `import pkg.b` both bind pkg, and each is
        # needed for the paths through its own submodule
        subs = [b.sub for i in idxs for b in _bindings(mod.body[i])
                if b.local == name and b.sub]
        if subs:
            for i in idxs:
                if i not in need and isinstance(mod.body[i], ast.Import) \
                        and any(b.local == name and b.sub
                                and any(_claims(b.sub, c) for c in chains)
                                for b in _bindings(mod.body[i])):
                    need.append(i)
            need.sort()
        for i in need:
            self._include(mod, i)
            for b in _bindings(mod.body[i]):
                if b.local != name:
                    continue
                for c in _share(b, chains or {()}, subs):
                    key = (path, name, c)
                    if key in self.followed:
                        continue
                    self.followed.add(key)
                    self._follow(b, {c}, posixpath.dirname(path), path)

    def _needed(self, mod: _Module, idxs: list[int], name: str) -> list[int]:
        """The statements that leave ``name`` its final value: the last
        that binds it, and the one before while each builds on it
        (``X = X + 1``, ``f = cache(f)``, ``X += [2]``)."""
        out = [idxs[-1]]
        k = len(idxs) - 1
        while k > 0 and _reads_back(mod.body[idxs[k]], name):
            k -= 1
            out.append(idxs[k])
        return sorted(out)

    def _include(self, mod: _Module, i: int) -> None:
        got = self.included.setdefault(mod.path, set())
        if i in got:
            return
        got.add(i)
        # where the file comes in, and what brought it in: when its first
        # piece is, not when it was first read -- a file read to learn it
        # defines nothing the cells use brought in nothing
        self.first.setdefault(mod.path, self.cell)
        self.via.setdefault(mod.path, self.via_now)
        st = mod.body[i]
        if isinstance(st, (ast.Import, ast.ImportFrom)):
            return                   # followed name by name, in _want
        for n, chains in sorted(_reads(st).items()):
            if n in mod.defs or (mod.runs and n not in _BUILTINS):
                self._want(mod.path, n, chains)
            elif mod.star and n not in _BUILTINS:
                self._say(self.notes,
                          f"{n} may come from a * import in {mod.path}; a * "
                          "import is named but not followed.")
        for b, chains in _inner_imports(st):
            self._follow(b, chains, posixpath.dirname(mod.path), mod.path)

    # -- %run
    def _run_file(self, arg: str, from_dir: str) -> str | None:
        got = _run_target(arg)
        if got is None:
            return None
        name, is_mod = got
        if is_mod:
            t = self._target(name, 0, from_dir)
            return t[0] if t else None
        p = _norm(_join(from_dir, name))
        if p is None:
            return None
        if p in self.files:
            return p
        if p + ".py" in self.files:
            return p + ".py"
        return None

    # -- the notebook's side
    def run(self, cells: list[TraceCell]) -> dict:
        self.cells = cells
        trees = [(c, _parse_or_none(_strip_magics(c.code))) for c in cells]
        reads: dict[str, set[tuple[str, ...]]] = {}
        own: set[str] = set()
        subs: dict[str, list[tuple[str, ...]]] = {}
        for c, tree in trees:
            if tree is None:
                continue
            try:
                for p in _path_roots(tree):
                    r = _norm(_join(self.nb_dir, p))
                    if r is not None and r not in self.roots:
                        self.roots.insert(1, r)
                        self.root_of[r] = c.id
                if not c.traced:
                    continue
                mine = _reads(tree)
                self.cell_reads[c.id] = set(mine)
                for n, ch in mine.items():
                    reads.setdefault(n, set()).update(ch)
                for st in tree.body:
                    # a name the traced cells bind -- by an import too --
                    # is theirs: a %run file that also defines it is not
                    # where the trace's value comes from
                    own |= _binds(st)
                    for b in _bindings(st):
                        if b.sub:
                            subs.setdefault(b.local, []).append(b.sub)
            except RecursionError:
                self._say(self.problems, _DEEP)
        for n in self.names:
            reads.setdefault(n, set()).add(())
        runs: list[str] = []
        # one cell that cannot be followed to the end does not stop the
        # following of the cells after it
        for k, (c, tree) in enumerate(trees):
            self.cell = k
            try:
                self._runs_of(c, reads, own, runs)
                if not c.traced or tree is None:
                    continue
                for st in tree.body:
                    for b in _bindings(st):
                        if b.local == "*":
                            self._follow(b, set(), self.nb_dir, None)
                            continue
                        if b.local not in reads:
                            continue
                        chains = _share(b, reads[b.local],
                                        subs.get(b.local, []))
                        if chains:
                            self._follow(b, chains, self.nb_dir, None,
                                         whole=b.local in self.names)
                    # and what the cell's own functions import inside
                    # themselves
                    for b, chains in _inner_imports(st):
                        self._follow(b, chains, self.nb_dir, None)
            except RecursionError:
                self._say(self.problems, _DEEP)
            finally:
                self.via_now = ("", "")
        return self._result(cells, runs)

    def _runs_of(self, c: TraceCell, reads: dict, own: set[str],
                 runs: list[str]) -> None:
        """A cell's %run lines: each file run, and what of it the traced
        cells read. What went wrong is said for a cell in the trace -- a
        traced one, or one that joins it because a file it runs defines
        a name the trace reads."""
        problems: list[str] = []
        notes: list[str] = []
        for arg in _run_lines(c.code):
            self.via_now = (f"%run {arg}", "")
            path = self._run_file(arg, self.nb_dir)
            if path is not None and path == self.nb_path:
                continue             # the notebook running itself
            if path is None:
                got = _run_target(arg)
                if got is not None:
                    what = ("module" if got[1] else "file")
                    problems.append(
                        f"%run {arg}: the repository has no {what} "
                        f"{got[0]}, so the trace does not follow this %run.")
                continue
            mod = self._module(path)
            if mod is None:
                continue
            wanted = [n for n in reads if n not in own and n not in _BUILTINS
                      and self._run_def(path, n, {path})]
            if not wanted:
                notes.append(f"%run {arg}: nothing {path} defines is read "
                             "by the cells in this trace.")
                continue
            if not c.traced and c.id not in runs:
                runs.append(c.id)
            # chains.py never saw these names bound, so the cells that
            # read them do not have this cell upstream: say which they are
            got_names = set(wanted)
            rd = self.readers.setdefault(c.id, [])
            for cid, names in self.cell_reads.items():
                if cid != c.id and names & got_names and cid not in rd:
                    rd.append(cid)
            for n in wanted:
                self._want(path, n, reads[n])
        if c.traced or c.id in runs:
            for t in problems:
                self._say(self.problems, t)
            for t in notes:
                self._say(self.notes, t)

    def _ordered(self) -> list[str]:
        """The files in the order they run: each after the files its
        pieces import, all of them in the order the cells reach them."""
        out: list[str] = []
        seen: set[str] = set()
        met = {p: i for i, p in enumerate(self.mods)}

        def visit(p: str) -> None:
            if p in seen:
                return
            seen.add(p)
            for d in self.deps.get(p, []):
                visit(d)
            if self.included.get(p):
                out.append(p)

        for p in sorted(self.included, key=lambda q: (self.first.get(q, 0),
                                                      met.get(q, 0))):
            visit(p)
        return out

    def _pieces(self, mod: _Module) -> list[dict]:
        spans: list[list] = []
        for i in sorted(self.included.get(mod.path, ())):
            st = mod.body[i]
            a, b = _first_line(mod, st), st.end_lineno or st.lineno
            names = sorted(_import_names(st) if isinstance(
                st, (ast.Import, ast.ImportFrom)) else _binds(st))
            cell = _cell_of(mod, a)[0] if mod.cells else 0
            if spans and a <= spans[-1][1] + 1 and spans[-1][4] == cell:
                spans[-1][1] = max(spans[-1][1], b)
                spans[-1][2] += [n for n in names if n not in spans[-1][2]]
                if spans[-1][3] != _kind(st):
                    spans[-1][3] = "mixed"
                continue
            spans.append([a, b, names, _kind(st), cell])
        out = []
        for a, b, names, kind, cell in spans:
            piece = {"start": a, "end": b, "names": names, "kind": kind,
                     "code": "\n".join(mod.lines[a - 1:b])}
            if mod.cells:
                piece["cell"] = cell
                piece["cellStart"] = _cell_of(mod, a)[1]
                piece["cellEnd"] = _cell_of(mod, b)[1]
            out.append(piece)
        return out

    def _result(self, cells: list[TraceCell], runs: list[str]) -> dict:
        files = []
        order = self._ordered()
        for p in order:
            mod = self.mods.get(p)
            if mod is None:
                continue
            k = self.first.get(p, 0)
            via, via_file = self.via.get(p, ("", ""))
            files.append({"path": p,
                          "before": cells[k].id if k < len(cells) else "",
                          "via": via, "viaFile": via_file,
                          "uses": [d for d in self.deps.get(p, [])
                                   if d in order],
                          "pieces": self._pieces(mod)})
        # a cell that puts a folder on sys.path, through which a file of
        # the trace was found, is part of it too (runs, as a %run cell)
        at = {c.id: i for i, c in enumerate(cells)}
        traced = {c.id for c in cells if c.traced}
        readers = {k: v for k, v in self.readers.items() if v}
        for cid, rd in self.path_readers.items():
            if cid not in traced and cid not in runs:
                runs.append(cid)
            readers.setdefault(cid, [])
            readers[cid] += [r for r in rd if r not in readers[cid]]
        runs.sort(key=lambda cid: at.get(cid, 0))
        notes = list(self.notes)
        if self.unfound:
            tops = sorted(self.unfound)
            if len(tops) == 1:
                via = self.unfound[tops[0]]
                notes.append(f"{tops[0]} is not a file of {self.scope}, "
                             f"so the trace stops at "
                             f"{via or 'the import of ' + tops[0]}; it may "
                             "be an installed package.")
            else:
                notes.append(f"{_and(tops)} are not files of "
                             f"{self.scope}, so the trace stops at their "
                             "imports; they may be installed packages.")
        return {"repo": True, "files": files, "runs": runs,
                "readers": readers,
                "external": sorted(self.external), "notes": notes,
                "problems": self.problems}


def trace_repository(cells: list[TraceCell], nb_path: str,
                     files: Iterable[str], read: Reader,
                     why: dict[str, str] | None = None,
                     names: Iterable[str] = (),
                     scope: str = "the repository") -> dict:
    """The code ``cells`` bring in from the repository whose files are
    ``files`` (paths from its top, ``/``-separated), the notebook being at
    ``nb_path`` in it. ``names``: for a variable's trace, the variable --
    read by the cells as a figure's code reads the names it uses, so the
    import that binds it is followed. ``scope``: what ``files`` are, in
    the sentences ("the repository", "the folder notebooks").

    Returns ``{"repo": True, "files": [...], "runs": [...], "external":
    [...], "notes": [...], "problems": [...]}``. Each file, in the order it
    runs, is ``{"path", "before", "via", "pieces"}``: ``before`` is the id
    of the cell it comes in ahead of (the first that reaches it), ``via``
    the import that did, and each piece ``{"start", "end", "names", "kind",
    "code"}`` (and ``cell``/``cellStart``/``cellEnd`` in a notebook a %run
    names). ``runs`` are cells outside the lineage whose %run brings in a
    name the lineage reads, or whose sys.path change finds a module it
    imports; ``external`` the installed packages and the standard library,
    named and not followed; ``notes`` and ``problems`` plain sentences for
    the reader.
    """
    return _Tracer(nb_path, files, read, why, names, scope).run(cells)


def _maybe_local(b: _Binding) -> str:
    """An import as the no-repository hint names it -- its module,
    dotted, with a relative import's dots -- or '' when it is the
    standard library's or a package the trace knows is installed."""
    top = b.module.split(".")[0]
    if not b.level and (not top or top in _STDLIB or top in KNOWN_PACKAGES):
        return ""
    return "." * b.level + (b.module or b.attr or "")


def _run_name(arg: str) -> str:
    got = _run_target(arg)
    return f"%run {got[0]}" if got else ""


def local_imports(cells: list[TraceCell],
                  names: Iterable[str] = ()) -> list[str]:
    """With no repository open: the imports and %run lines that may be the
    notebook's own files, as written -- what the trace could follow if the
    repository were opened. The traced cells' imports of what they read
    (and ``names``, a variable's trace's own); and, when the traced cells
    read a name none of them binds, the %run lines of the other cells
    sent, which may be where it comes from."""
    out: list[str] = []

    def add(x: str) -> None:
        if x and x not in out:
            out.append(x)

    trees: list[ast.Module | None] = []
    reads: set[str] = set(names)
    bound: set[str] = set()
    for c in cells:
        tree = _parse_or_none(_strip_magics(c.code))
        trees.append(tree)
        if tree is None or not c.traced:
            continue
        try:
            reads |= set(_reads(tree))
            for st in tree.body:
                bound |= _binds(st)
        except RecursionError:
            continue
    free = reads - bound - _BUILTINS
    for c, tree in zip(cells, trees, strict=True):
        if not c.traced:
            if free:
                for arg in _run_lines(c.code):
                    add(_run_name(arg))
            continue
        for arg in _run_lines(c.code):
            add(_run_name(arg))
        if tree is None:
            continue
        try:
            for st in tree.body:
                used = [b for b in _bindings(st)
                        if b.local == "*" or b.local in reads]
                for b in used + [b for b, _ in _inner_imports(st)]:
                    add(_maybe_local(b))
        except RecursionError:
            continue
    return out


def card_imports(code: str) -> list[str]:
    """One card's imports and %run lines that may be its repository's
    files, whatever reads them: what a saved page's trace -- which has
    neither a server nor Python to ask -- names for the cards it traces
    (render/items.py, payload_item)."""
    out: list[str] = []
    for arg in _run_lines(code):
        x = _run_name(arg)
        if x and x not in out:
            out.append(x)
    tree = _parse_or_none(_strip_magics(code))
    if tree is None:
        return out
    try:
        for st in tree.body:
            for b in _bindings(st) + [b for b, _ in _inner_imports(st)]:
                x = _maybe_local(b)
                if x and x not in out:
                    out.append(x)
    except RecursionError:
        pass
    return out


def as_cells(raw: object) -> list[TraceCell]:
    """The ``cells`` of a request, as sent: [{id, code, traced}]."""
    out: list[TraceCell] = []
    for c in raw if isinstance(raw, list) else []:
        if isinstance(c, dict) and isinstance(c.get("code"), str):
            out.append(TraceCell(str(c.get("id") or ""), c["code"],
                                 c.get("traced", True) is not False))
    return out


def as_names(raw: object) -> list[str]:
    """The ``names`` of a request: a variable's trace's own name."""
    return [n for n in (raw if isinstance(raw, list) else [])
            if isinstance(n, str) and n.isidentifier()]


def trace_request(req: dict, read: Reader | None = None) -> dict:
    """One step of a trace, as both frontends ask for it.

    ``req``: ``cells`` (see :func:`as_cells`), ``names`` (a variable's
    trace: its name), ``scope`` (what the listing is, for the
    sentences), ``nb_path``, ``files`` (the repository's listing;
    absent when no repository is open), and on the web ``have``: the files
    fetched so far (path -> text, or None when it could not be fetched)
    and ``why`` (path -> what went wrong).

    With no listing the answer is ``{"repo": False, "local": [...]}``. With
    a listing and no ``read``, a walk that reaches a file ``have`` does not
    hold answers ``{"need": [paths]}`` instead: the caller fetches them and
    asks again, and each round goes one import deeper. ``read`` (the app's,
    from disk) answers every file at once.
    """
    cells = as_cells(req.get("cells"))
    names = as_names(req.get("names"))
    files = req.get("files")
    if not isinstance(files, list):
        return {"repo": False, "local": local_imports(cells, names)}
    raw_why = req.get("why")
    why = ({str(k): str(v) for k, v in raw_why.items()}
           if isinstance(raw_why, dict) else {})
    nb_path = str(req.get("nb_path") or "")
    scope = str(req.get("scope") or "the repository")
    if read is not None:
        return trace_repository(cells, nb_path, files, read, why, names,
                                scope)
    raw_have = req.get("have")
    have: dict = raw_have if isinstance(raw_have, dict) else {}
    need: list[str] = []

    def from_have(p: str) -> str | None:
        if p in have:
            v = have[p]
            return v if isinstance(v, str) else None
        need.append(p)
        return None

    out = trace_repository(cells, nb_path, files, from_have, why, names,
                           scope)
    if need:
        return {"need": list(dict.fromkeys(need))}
    return out
