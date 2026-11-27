"""A trace follows a notebook's imports and %run lines into its
repository's own files (notebook/repo_trace.py).

A trace covers all the code that goes into a figure or a variable across
a whole repository. These call the resolver and the slicer with a
repository held in a dict (what both frontends hand it) and check what
comes back: which files, which pieces of them, in what order, and what is
named but not followed.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import threading
import urllib.request
from pathlib import Path

import pytest

from junoview.notebook.repo_trace import (
    MAX_CHARS,
    MAX_FILES,
    TraceCell,
    local_imports,
    max_chars,
    trace_repository,
    trace_request,
)

FIX = Path(__file__).parent / "fixtures" / "repo_trace"
NB = "notebooks/analysis.ipynb"


def _repo(root: Path = FIX) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8")
            for p in sorted(root.rglob("*")) if p.is_file()}


def _fixture_cells(traced=("c-imports", "c-data", "c-figure")):
    """The fixture notebook's code cells as the page sends them: the
    figure's lineage traced, the %run cell outside it."""
    nb = json.loads((FIX / NB).read_text(encoding="utf-8"))
    out = []
    for c in nb["cells"]:
        if c["cell_type"] != "code":
            continue
        code = "".join(c["source"])
        code = "\n".join(ln for ln in code.splitlines()
                         if not ln.startswith("#|"))
        out.append(TraceCell(c["id"], code, c["id"] in traced))
    return out


def _trace(repo: dict, cells: list, nb: str = "nb.ipynb") -> dict:
    return trace_repository(cells, nb, list(repo) + [nb], repo.get)


def _paths(out: dict) -> list[str]:
    return [f["path"] for f in out["files"]]


def _code(out: dict, path: str) -> str:
    return "\n".join(p["code"] for f in out["files"] if f["path"] == path
                     for p in f["pieces"])


def _file(out: dict, path: str) -> dict:
    return next(f for f in out["files"] if f["path"] == path)


def test_a_figure_brings_in_only_what_it_uses_in_the_order_it_runs():
    out = trace_repository(_fixture_cells(), NB, list(_repo()),
                           _repo().get)
    # each file after the files its pieces import; the %run files at
    # the %run cell
    assert _paths(out) == ["src/plotkit/shapes.py", "notebooks/helpers.py",
                           "src/plotkit/style.py", "notebooks/setup_vars.py",
                           "notebooks/constants.ipynb"]
    helpers = _code(out, "notebooks/helpers.py")
    assert "def wave(x):" in helpers and "AMPLITUDE = 2.0" in helpers
    assert "import numpy as np" in helpers
    assert "from plotkit.shapes import envelope" in helpers
    assert "unused_helper" not in helpers
    shapes = _code(out, "src/plotkit/shapes.py")
    assert "def envelope" in shapes and "never_used" not in shapes
    assert "def styled" in _code(out, "src/plotkit/style.py")
    assert _code(out, "notebooks/setup_vars.py") == "N_POINTS = 50"
    # line numbers are the file's own
    wave = next(p for p in _file(out, "notebooks/helpers.py")["pieces"]
                if "wave" in p["names"])
    assert (wave["start"], wave["end"], wave["kind"]) == (8, 10, "function")
    # a notebook a %run names: its cell, and the line in that cell
    title = _file(out, "notebooks/constants.ipynb")["pieces"]
    assert [(p["cell"], p["cellStart"], p["code"]) for p in title] == [
        (2, 1, 'TITLE = "A fading wave"')]
    # what brought each in, and the cell it comes in ahead of
    helpers_f = _file(out, "notebooks/helpers.py")
    assert helpers_f["before"] == "c-imports"
    assert helpers_f["via"] == "from helpers import wave"
    assert helpers_f["viaFile"] == ""
    assert helpers_f["uses"] == ["src/plotkit/shapes.py"]
    shapes_f = _file(out, "src/plotkit/shapes.py")
    assert shapes_f["viaFile"] == "notebooks/helpers.py"
    assert _file(out, "notebooks/setup_vars.py")["before"] == "c-run"
    # the %run cell is outside the lineage chains.py drew, and joins it;
    # the cells that read what it runs are named
    assert out["runs"] == ["c-run"]
    assert out["readers"] == {"c-run": ["c-data", "c-figure"]}
    assert out["external"] == ["matplotlib", "numpy"]
    assert out["problems"] == []


def test_relative_imports_resolve_against_their_package():
    repo = {"pkg/__init__.py": "from .core import run as go\n",
            "pkg/core.py": ("from . import util\n\n"
                            "def run():\n    return util.helper()\n"),
            "pkg/util.py": "def helper():\n    return 1\n\n"
                           "def other():\n    return 2\n"}
    out = _trace(repo, [TraceCell("a", "from pkg import go\ngo()")])
    assert _paths(out) == ["pkg/util.py", "pkg/core.py", "pkg/__init__.py"]
    assert _code(out, "pkg/__init__.py") == "from .core import run as go"
    assert "def run" in _code(out, "pkg/core.py")
    assert "from . import util" in _code(out, "pkg/core.py")
    assert "def helper" in _code(out, "pkg/util.py")
    assert "other" not in _code(out, "pkg/util.py")


def test_aliases_and_attribute_paths():
    repo = {"pkg/__init__.py": "",
            "pkg/core.py": "def run():\n    return 1\n",
            "pkg/util.py": "def helper():\n    return 1\n"}
    out = _trace(repo, [TraceCell("a", "import pkg.core as pc\n"
                                       "from pkg.util import helper as h\n"
                                       "import pkg\n"),
                        TraceCell("b", "pc.run()\nh()\n")])
    assert sorted(_paths(out)) == ["pkg/core.py", "pkg/util.py"]
    # `import pkg.core` binds pkg; pkg.core.run is reached through it
    out2 = _trace(repo, [TraceCell("a", "import pkg.core\npkg.core.run()")])
    assert _paths(out2) == ["pkg/core.py"]


def test_an_import_inside_a_function_is_followed():
    """A name a function imports inside itself is the function's own, so
    the reads leave it out -- and the code it brings in is still the code
    the function runs: in a file of the repository, and in a cell."""
    repo = {"pkg/__init__.py": "",
            "pkg/core.py": ("def run():\n"
                            "    from .util import helper as h\n"
                            "    return h()\n"),
            "pkg/util.py": "def helper():\n    return 1\n\n"
                           "def other():\n    return 2\n",
            "tools.py": "def kk():\n    return 3\n"}
    out = _trace(repo, [TraceCell("a", "from pkg.core import run\n"
                                       "def go():\n"
                                       "    import tools\n"
                                       "    return tools.kk() + run()\n"
                                       "go()")])
    assert sorted(_paths(out)) == ["pkg/core.py", "pkg/util.py", "tools.py"]
    assert "def helper" in _code(out, "pkg/util.py")
    assert "other" not in _code(out, "pkg/util.py")
    assert _code(out, "tools.py") == "def kk():\n    return 3"
    # and util.py is listed as what core.py brings in
    assert _file(out, "pkg/util.py")["viaFile"] == "pkg/core.py"
    assert _file(out, "pkg/util.py")["via"] == \
        "from .util import helper as h"
    # with no repository, the inner import is one it could follow
    assert local_imports([TraceCell("a", "def go():\n"
                                         "    import tools\n"
                                         "    return tools.kk()\n")]) \
        == ["tools"]


def test_a_star_import_is_named_and_not_expanded():
    repo = {"stars.py": "def a():\n    return 1\n"}
    out = _trace(repo, [TraceCell("a", "from stars import *\na()")])
    assert out["files"] == []
    assert any(n.startswith("from stars import * (stars.py) is named but "
                            "not followed") for n in out["notes"])


def test_a_cycle_of_imports_ends():
    repo = {"a.py": "from b import g\n\ndef f():\n    return g()\n",
            "b.py": "from a import f\n\ndef g():\n    return f()\n"}
    out = _trace(repo, [TraceCell("c", "from a import f\nf()")])
    assert sorted(_paths(out)) == ["a.py", "b.py"]
    assert "def g" in _code(out, "b.py") and "def f" in _code(out, "a.py")
    # two notebooks that %run each other, each reading a name the other
    # defines, and both running a third: the search for B goes from one to
    # two and back, and must end at three. The notebooks define something,
    # so the cycle guard is reached.
    def nb(*cells):
        return json.dumps({"cells": [{"cell_type": "code", "source": c}
                                     for c in cells]})
    repo = {"one.ipynb": nb("%run three.py\n%run two.ipynb\n", "A = B + 1\n"),
            "two.ipynb": nb("%run three.py\n%run one.ipynb\n", "C = A\n"),
            "three.py": "B = 2\n"}
    out = _trace(repo, [TraceCell("c", "%run one.ipynb\nprint(A, Z)")])
    assert out["problems"] == []
    assert _code(out, "one.ipynb") == "A = B + 1"
    assert _code(out, "three.py") == "B = 2"
    assert "two.ipynb" not in _paths(out)
    # a name defined nowhere ends too
    out = _trace(repo, [TraceCell("c", "%run one.ipynb\nmissing_name()")])
    assert out["files"] == [] and out["problems"] == []


def test_a_file_that_cannot_be_read_says_so():
    files = ["utils.py", "nb.ipynb"]
    out = trace_repository([TraceCell("a", "from utils import f\nf()")],
                           "nb.ipynb", files, lambda p: None)
    assert out["files"] == []
    assert out["problems"] == [
        "utils.py could not be read from the repository."]
    # the caller's own words win: the web build's "(GitHub answered 404)"
    out = trace_request({"cells": [{"id": "a", "code": "import utils\n"
                                                       "utils.f()"}],
                         "nb_path": "nb.ipynb", "files": files,
                         "have": {"utils.py": None},
                         "why": {"utils.py": "utils.py could not be read "
                                             "(GitHub answered 404)."}})
    assert out["problems"] == ["utils.py could not be read "
                               "(GitHub answered 404)."]


def test_missing_files_and_names_are_said_not_guessed():
    repo = {"tools.py": "def f():\n    return 1\n"}
    out = _trace(repo, [TraceCell("a", "%run missing.py\n"
                                       "from tools import nothing_here\n"
                                       "nothing_here()")])
    assert ("%run missing.py: the repository has no file missing.py, so "
            "the trace does not follow this %run.") in out["problems"]
    assert ("tools.py has no nothing_here at its top level, so the trace "
            "stops at the import of nothing_here.") in out["problems"]
    # a bad relative import names the file it is in
    repo = {"pkg/__init__.py": "", "pkg/a.py": "from .gone import x\n"
                                               "def f():\n    return x\n"}
    out = _trace(repo, [TraceCell("a", "from pkg.a import f\nf()")])
    assert any("There is no module .gone next to pkg/a.py" in p
               for p in out["problems"])


def test_a_src_layout_and_the_notebook_folder_are_both_roots():
    repo = {"src/lib/m.py": "def f():\n    return 1\n",
            "notebooks/near.py": "def g():\n    return 2\n"}
    out = trace_repository(
        [TraceCell("a", "from lib.m import f\nimport near\nf()\nnear.g()")],
        "notebooks/x.ipynb", list(repo), repo.get)
    assert sorted(_paths(out)) == ["notebooks/near.py", "src/lib/m.py"]


def test_sys_path_append_in_the_notebook_adds_a_root():
    repo = {"lib/tools/m.py": "def f():\n    return 1\n"}
    cells = [TraceCell("p", "import sys\nsys.path.append('../lib')", False),
             TraceCell("a", "from tools.m import f\nf()")]
    out = trace_repository(cells, "notebooks/x.ipynb", list(repo), repo.get)
    assert _paths(out) == ["lib/tools/m.py"]


def test_run_takes_its_options_and_a_py_it_can_leave_off():
    repo = {"tools.py": "K = 3\n\ndef kk():\n    return K\n"}
    out = _trace(repo, [TraceCell("a", "%run -i tools\nkk()")])
    assert _paths(out) == ["tools.py"]
    assert "K = 3" in _code(out, "tools.py")      # what kk reads, too
    assert out["runs"] == []                       # the cell was traced


def test_installed_packages_and_the_standard_library_are_named_only():
    out = _trace({}, [TraceCell("a", "import os\nimport numpy as np\n"
                                     "from scipy import stats\n"
                                     "os.getcwd(); np.zeros(1); stats.t")])
    assert out["files"] == []
    assert out["external"] == ["numpy", "os", "scipy"]
    # a stdlib name never resolves to a file of the repository
    out = _trace({"json.py": "def loads(s):\n    return s\n"},
                 [TraceCell("a", "import json\njson.loads('1')")])
    assert out["files"] == [] and out["external"] == ["json"]


def test_a_name_that_reads_itself_keeps_its_earlier_value():
    repo = {"conf.py": "X = 1\nY = 5\nX = X + 1\n"}
    out = _trace(repo, [TraceCell("a", "from conf import X\nX")])
    assert _code(out, "conf.py") == "X = 1\nX = X + 1"


def test_a_notebook_is_measured_by_its_code_not_its_outputs():
    """A notebook a %run names is mostly its stored figures; a .py of the
    same size is too large to follow, the notebook's code is not."""
    big = "A" * (MAX_CHARS + 10)
    nb = {"cells": [{"cell_type": "code", "source": "K = 4\n",
                     "outputs": [{"output_type": "display_data",
                                  "data": {"image/png": big}}]}]}
    repo = {"prep.ipynb": json.dumps(nb), "huge.py": f"H = '{big}'\n"}
    out = _trace(repo, [TraceCell("a", "%run prep.ipynb\n%run huge.py\n"
                                       "K + H")])
    assert _code(out, "prep.ipynb") == "K = 4"
    assert any(p.startswith("huge.py is too large to follow")
               for p in out["problems"])
    assert max_chars("x/prep.IPYNB") > max_chars("huge.py") == MAX_CHARS


def test_a_trace_reads_at_most_its_share_of_the_repository():
    n = MAX_FILES + 5
    repo = {f"m{i}.py": f"from m{i + 1} import f\n" for i in range(n)}
    repo[f"m{n}.py"] = "def f():\n    return 1\n"
    out = _trace(repo, [TraceCell("a", "from m0 import f\nf()")])
    assert len(out["files"]) == MAX_FILES
    assert any(p.startswith(f"The trace reads at most {MAX_FILES}")
               for p in out["problems"])


def test_the_web_build_asks_one_import_deeper_each_round():
    repo = _repo()
    req = {"cells": [{"id": c.id, "code": c.code, "traced": c.traced}
                     for c in _fixture_cells()],
           "nb_path": NB, "files": list(repo), "have": {}}
    rounds = []
    for _ in range(10):
        res = trace_request(req)
        if "need" not in res:
            break
        rounds.append(res["need"])
        for p in res["need"]:
            assert p in repo           # only files of the listing, asked once
            assert p not in req["have"]
            req["have"][p] = repo[p]
    assert len(rounds) >= 2
    assert "notebooks/helpers.py" in rounds[0]
    assert "src/plotkit/shapes.py" not in rounds[0]   # reached through helpers
    direct = trace_repository(_fixture_cells(), NB, list(repo), repo.get)
    assert res == direct
    # nothing the trace does not use is fetched
    assert "src/plotkit/__init__.py" not in req["have"]


def test_with_no_repository_it_names_what_it_could_follow():
    cells = _fixture_cells()
    # the traced cells read N_POINTS and TITLE, which no cell binds: the
    # %run lines of the cell outside the lineage may be where they come
    # from, and the full trace adds both files
    local = ["helpers", "plotkit.style", "%run setup_vars.py",
             "%run constants.ipynb"]
    assert local_imports(cells) == local
    assert trace_request({"cells": [
        {"id": c.id, "code": c.code, "traced": c.traced} for c in cells]}) \
        == {"repo": False, "local": local}
    # with nothing read that no cell binds, a %run outside is not named
    assert local_imports([TraceCell("r", "%run setup.py", False),
                          TraceCell("a", "x = 1\nprint(x)")]) == []
    assert local_imports([TraceCell("a", "%run setup.py\n"
                                         "from . import near\nnear.f()")]) \
        == ["%run setup.py", ".near"]


def test_the_web_entry_highlights_what_it_hands_back():
    import junoview
    from junoview.web import web_repo_trace
    assert junoview.web_repo_trace is web_repo_trace
    repo = {"tools.py": "def kk():\n    return 3\n"}
    out = json.loads(web_repo_trace(json.dumps({
        "cells": [{"id": "a", "code": "from tools import kk\nkk()"}],
        "nb_path": "nb.ipynb", "files": list(repo), "have": repo})))
    piece = out["files"][0]["pieces"][0]
    assert piece["code"] == "def kk():\n    return 3"
    assert '<span class="kw">def</span>' in piece["html"]
    from junoview import assets
    assert "repoTrace:'web_repo_trace'" in assets.load("js/web-worker.js")


def test_a_variables_trace_is_rooted_at_its_last_definition():
    from junoview.notebook.parser import parse_notebook
    from junoview.render.items import render_varpanel

    def code(i, src):
        return {"cell_type": "code", "id": i, "metadata": {},
                "execution_count": 1, "outputs": [], "source": src}
    nb = {"cells": [code("first", "total = 1"),
                    code("second", "total = total + 1"),
                    code("third", "print(total)")],
          "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
    doc = parse_notebook(nb)
    html = render_varpanel(doc)
    # its own class: .plot-trace-btn is a figure's Trace, and the first
    # one in a notebook's shell must stay the figure's
    assert 'class="var-trace"' in html and "plot-trace-btn" not in html
    assert 'aria-label="Trace this variable"' in html
    # the card of the REdefinition, by its anchor (from the cell's own id)
    assert 'data-trace="cell:second" data-var="total"' in html


# ---- Imports, %run lines and cycles ----

def test_a_variables_trace_follows_the_import_that_binds_it():
    """Trace this variable on `wave`, bound by `from helpers import wave`:
    its cell binds wave and reads nothing, so no import was followed and
    the trace held the import alone. The variable's own name is a read."""
    repo = _repo()
    imports = [c for c in _fixture_cells(("c-imports",))
               if c.id == "c-imports"]
    out = trace_repository(imports, NB, list(repo), repo.get,
                           names=["wave"])
    assert _paths(out) == ["src/plotkit/shapes.py", "notebooks/helpers.py"]
    assert "def wave(x):" in _code(out, "notebooks/helpers.py")
    assert "plotkit/style.py" not in " ".join(_paths(out))
    # a variable that is a module is made by all of it
    out = trace_repository(imports, NB, list(repo), repo.get, names=["pks"])
    assert "def styled" in _code(out, "src/plotkit/style.py")
    assert "def envelope" in _code(out, "src/plotkit/shapes.py")
    assert "notebooks/helpers.py" not in _paths(out)
    # the web's step and the no-repository hint take the name too
    req = {"cells": [{"id": c.id, "code": c.code} for c in imports],
           "names": ["wave"], "nb_path": NB, "files": list(repo),
           "have": repo}
    assert [f["path"] for f in trace_request(req)["files"]] == \
        ["src/plotkit/shapes.py", "notebooks/helpers.py"]
    del req["files"]
    assert trace_request(req) == {"repo": False, "local": ["helpers"]}


def test_an_augmented_assignment_keeps_what_it_adds_to():
    out = _trace({"mod.py": "X = [1]\nY = 0\nX += [2]\n"},
                 [TraceCell("a", "from mod import X\nprint(X)")])
    assert _code(out, "mod.py") == "X = [1]\nX += [2]"


def test_a_byte_order_mark_is_not_code():
    out = _trace({"mod.py": "﻿def f():\n    return 1\n"},
                 [TraceCell("a", "from mod import f\nf()")])
    assert out["problems"] == [] and _paths(out) == ["mod.py"]
    nb = "﻿" + json.dumps({"cells": [{"cell_type": "code",
                                           "source": "K = 1\n"}]})
    out = _trace({"prep.ipynb": nb}, [TraceCell("a", "%run prep.ipynb\nK")])
    assert out["problems"] == [] and _code(out, "prep.ipynb") == "K = 1"


def test_a_run_path_with_backslashes_is_a_path():
    out = _trace({"scripts/setup.py": "A = 1\n"},
                 [TraceCell("a", "%run scripts\\setup.py\nprint(A)")])
    assert out["problems"] == [] and _paths(out) == ["scripts/setup.py"]


def test_a_deeply_nested_cell_does_not_stop_the_trace():
    deep = "from helpers import f\nx = f(1)" + " + 1" * 1200
    repo = {"helpers.py": "def f(a):\n    return a\n",
            "other.py": "def g():\n    return 2\n"}
    cells = [TraceCell("a", deep), TraceCell("b", "from other import g\ng()")]
    out = _trace(repo, cells)
    assert _paths(out) == ["helpers.py", "other.py"]
    assert local_imports(cells) == ["helpers", "other"]
    # deeper than the parser goes: the cell is skipped, the next one is not
    cells[0] = TraceCell("a", "from helpers import f\nx = " + "(" * 5000
                         + "1" + ")" * 5000)
    out = _trace(repo, cells)
    assert _paths(out) == ["other.py"]


def test_what_brought_a_file_in_is_what_included_it():
    """A file read for a %run outside the lineage, which defines nothing
    the cells read, did not bring the file in: the import that later
    includes a piece of it did. And of `import pkg.a` / `import pkg.b`,
    each brings in its own submodule."""
    out = _trace({"tools.py": "K = 3\n"},
                 [TraceCell("c0", "%run tools.py", False),
                  TraceCell("c1", "x = 1"),
                  TraceCell("c2", "import tools\nprint(tools.K)")])
    f = _file(out, "tools.py")
    assert (f["before"], f["via"]) == ("c2", "import tools")
    assert out["runs"] == []
    repo = {"pkg/__init__.py": "", "pkg/a.py": "def f():\n    return 1\n",
            "pkg/b.py": "def g():\n    return 2\n",
            "pkg/c.py": "def h():\n    return 3\n"}
    out = _trace(repo, [TraceCell("c", "import pkg.a\nimport pkg.b\n"
                                       "import pkg.c\npkg.a.f(); pkg.b.g()")])
    assert [(f["path"], f["via"]) for f in out["files"]] == [
        ("pkg/a.py", "import pkg.a"), ("pkg/b.py", "import pkg.b")]
    # the same in a file of the repository: both imports are its code
    repo["use.py"] = ("import pkg.a\nimport pkg.b\n\n"
                      "def go():\n    return pkg.a.f() + pkg.b.g()\n")
    out = _trace(repo, [TraceCell("c", "from use import go\ngo()")])
    assert _code(out, "use.py").startswith("import pkg.a\nimport pkg.b")
    assert _file(out, "pkg/b.py")["via"] == "import pkg.b"


def test_modules_are_found_in_the_order_python_finds_them():
    # a package before a module of the same name, in one folder
    out = _trace({"foo.py": "def g():\n    return 1\n",
                  "foo/__init__.py": "def g():\n    return 2\n"},
                 [TraceCell("a", "from foo import g\ng()")])
    assert _paths(out) == ["foo/__init__.py"]
    # a module in a later folder before a folder with no __init__.py
    repo = {"src/utils.py": "def load():\n    return 1\n"}
    out = trace_repository(
        [TraceCell("a", "from utils import load\nload()")],
        "notebooks/a.ipynb", ["notebooks/utils/sample.csv", *repo],
        repo.get)
    assert _paths(out) == ["src/utils.py"] and out["problems"] == []
    # ... but a folder of modules with no __init__.py is still a package
    repo = {"ns/m.py": "def f():\n    return 1\n"}
    out = _trace(repo, [TraceCell("a", "from ns.m import f\nf()")])
    assert _paths(out) == ["ns/m.py"]


def test_sys_path_written_with_pathlib_adds_a_root_and_its_cell():
    repo = {"lib/tools/plotting.py": "def make_fig():\n    return 1\n"}
    for line in ("sys.path.append(str(Path('../../lib').resolve()))",
                 "sys.path.insert(0, str(Path.cwd().parent.parent / 'lib'))",
                 "sys.path.extend([os.path.join(os.getcwd(), '..', '..', "
                 "'lib')])"):
        cells = [TraceCell("p", "import os, sys\nfrom pathlib import Path\n"
                                + line, False),
                 TraceCell("a", "from tools.plotting import make_fig\n"
                                "make_fig()")]
        out = trace_repository(cells, "analysis/deep/fig.ipynb", list(repo),
                               repo.get)
        assert _paths(out) == ["lib/tools/plotting.py"], line
        # the cell that puts lib on the path is part of the trace, ahead
        # of the cell whose import it lets Python find
        assert out["runs"] == ["p"] and out["readers"] == {"p": ["a"]}
        assert out["external"] == [] and out["problems"] == []


def test_a_module_the_trace_cannot_find_is_never_called_installed():
    repo = {"lib/tools/plotting.py": "def make_fig():\n    return 1\n"}
    cells = [TraceCell("p", "import sys\nsys.path.append(LIB)", False),
             TraceCell("a", "from tools.plotting import make_fig\n"
                            "from missing_helpers import load_data\n"
                            "import numpy\n"
                            "make_fig(); load_data(); numpy.zeros(1)")]
    out = trace_repository(cells, "analysis/deep/fig.ipynb", list(repo),
                           repo.get)
    assert out["external"] == ["numpy"]
    assert any(p.startswith("The trace could not find tools from the "
                            "notebook’s folder or the top of the "
                            "repository, though the repository has a folder "
                            "lib/tools") for p in out["problems"])
    assert ("missing_helpers is not a file of the repository, so the trace "
            "stops at from missing_helpers import load_data; it may be an "
            "installed package.") in out["notes"]


def test_a_run_of_a_missing_file_is_said_when_its_cell_joins():
    repo = {"setup.py": "N = 3\n"}
    out = _trace(repo, [TraceCell("r", "%run setup.py\n%run nothere.py",
                                  False),
                        TraceCell("a", "print(N)")])
    assert out["runs"] == ["r"]
    assert ("%run nothere.py: the repository has no file nothere.py, so "
            "the trace does not follow this %run.") in out["problems"]
    # a cell that stays out of the trace says nothing
    out = _trace(repo, [TraceCell("r", "%run nothere.py", False),
                        TraceCell("a", "print(1)")])
    assert out["problems"] == [] and out["runs"] == []


def test_a_saved_page_names_a_cards_own_imports():
    from junoview.notebook.repo_trace import card_imports
    assert card_imports("import numpy as np\nfrom helpers import wave\n"
                        "import plotkit.style as pks\nimport os\n"
                        "%run setup.py\nfrom . import near") == [
        "%run setup.py", "helpers", "plotkit.style", ".near"]
    assert card_imports("import numpy as np\nimport matplotlib.pyplot as plt"
                        ) == []
    assert card_imports("def (") == []


# ---- the app's route: a notebook in a git repository on this computer ----

def _git() -> str:
    g = shutil.which("git")
    if not g:
        pytest.skip("git is not installed")
    return g


@pytest.fixture
def server(tmp_path):
    from junoview.server.app import _Server
    from junoview.server.routes import _make_handler
    from junoview.server.state import _AppState
    state = _AppState(tmp_path)
    httpd = _Server(("127.0.0.1", 0), _make_handler(state))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"

    def post(path: str, body: dict) -> dict:
        req = urllib.request.Request(
            f"{base}{path}?t={state.token}", data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    yield post
    httpd.shutdown()
    httpd.server_close()


def _cells_json():
    return [{"id": c.id, "code": c.code, "traced": c.traced}
            for c in _fixture_cells()]


def test_the_app_reads_a_git_repository_from_the_disk(tmp_path, server):
    git = _git()
    root = tmp_path / "proj"
    shutil.copytree(FIX, root)
    subprocess.run([git, "init", "-q", str(root)], check=True)
    out = server("/api/repotrace", {"path": str(root / NB),
                                    "cells": _cells_json()})
    assert out["repo"] is True
    assert Path(out["root"]).resolve() == root.resolve()
    assert _paths(out)[:3] == ["src/plotkit/shapes.py",
                               "notebooks/helpers.py", "src/plotkit/style.py"]
    assert "def wave" in _code(out, "notebooks/helpers.py")
    assert all("html" in p for f in out["files"] for p in f["pieces"])


def test_the_app_reads_what_windows_writes_and_passes_over_a_huge_file(
        tmp_path, server):
    """A .py and a %run notebook saved with a UTF-8 byte order mark are
    read as Python reads them; a variable's name rides the request; and
    a notebook of more bytes than the trace reads characters is not read
    at all (it was read whole, up to 120 MB, on every trace)."""
    from junoview.notebook import repo_trace
    from junoview.server import routes
    git = _git()
    root = tmp_path / "bom"
    (root / "nb").mkdir(parents=True)
    (root / "nb" / "helpers.py").write_bytes(
        b"\xef\xbb\xbfdef wave(x):\n    return x\n")
    nb = {"cells": [{"cell_type": "code", "source": "K = 1\n",
                     "outputs": [{"output_type": "stream", "name": "stdout",
                                  "text": "x" * 4000}]}]}
    (root / "nb" / "prep.ipynb").write_bytes(
        b"\xef\xbb\xbf" + json.dumps(nb).encode())
    (root / "nb" / "a.ipynb").write_text("{}", encoding="utf-8")
    subprocess.run([git, "init", "-q", str(root)], check=True)
    out = server("/api/repotrace", {
        "path": str(root / "nb" / "a.ipynb"), "names": ["wave"],
        "cells": [{"id": "a", "code": "from helpers import wave"},
                  {"id": "b", "code": "%run prep.ipynb\nprint(K)"}]})
    assert out["problems"] == []
    assert _paths(out) == ["nb/helpers.py", "nb/prep.ipynb"]
    # kept as its code, not its outputs
    kept = [v for k, v in routes._TRACE_READS.items()
            if k[0].endswith("prep.ipynb")]
    assert kept and "outputs" not in kept[0]
    # too large: turned away by its size, unread
    old = repo_trace.MAX_NOTEBOOK_CHARS
    try:
        repo_trace.MAX_NOTEBOOK_CHARS = 1000
        routes._TRACE_READS.clear()
        out = server("/api/repotrace", {
            "path": str(root / "nb" / "a.ipynb"),
            "cells": [{"id": "b", "code": "%run prep.ipynb\nprint(K)"}]})
    finally:
        repo_trace.MAX_NOTEBOOK_CHARS = old
    assert out["problems"] == ["nb/prep.ipynb is too large to follow."]
    assert not any(k[0].endswith("prep.ipynb") for k in routes._TRACE_READS)


def test_the_app_outside_a_git_repository_names_the_imports(tmp_path,
                                                            server):
    root = tmp_path / "loose"
    shutil.copytree(FIX, root)
    out = server("/api/repotrace", {"path": str(root / NB),
                                    "cells": _cells_json()})
    if out.get("repo"):
        pytest.skip("the temporary folder is inside a git repository")
    assert out == {"repo": False, "git": False,
                   "local": ["helpers", "plotkit.style",
                             "%run setup_vars.py", "%run constants.ipynb"]}


def test_the_app_runs_the_web_step_for_a_notebook_from_github(server):
    repo = {"tools.py": "def kk():\n    return 3\n"}
    out = server("/api/repotrace", {
        "path": "https://raw.githubusercontent.com/o/r/main/nb.ipynb",
        "cells": [{"id": "a", "code": "from tools import kk\nkk()"}],
        "nb_path": "nb.ipynb", "files": list(repo), "have": {}})
    assert out == {"need": ["tools.py"]}
