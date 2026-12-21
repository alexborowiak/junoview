"""The whole repository as one tree: its tab's Tree view.

The repository's folders and notebooks are nodes, each notebook folded and
not loaded. Opening one loads just that notebook and grows its cell tree
under it. The button is a Tree button in the repository tab, beside Folders
and Notebooks. Folders are an outline with each notebook's map as a block
under its row; a notebook not loaded shows its name, folder, mark and "not
loaded"; a loaded one is a quiet tab, opened behind the tree, and joins the
repository's tab group.

Here the pure pieces run under the JS engine (the graph layout lifted out
of buildTree (treeGraph), the rows the outline draws (rtvRows), what the
tree draws at all (rtvMappable, rtvDirs)) and the wiring is pinned: the
view, the one fetch, the tab opened behind, the ribbon's controls acting
on it, its address.
"""
from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets


def _app() -> str:
    return assets.load("js/app.js")


def _run(body: str):
    from test_collections import _node
    return _node(body)


needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


# ---- The graph of one notebook, run ----

def _graph(items):
    return _run(lift_fn(_app(), "treeGraph") + "\nconsole.log(JSON.stringify("
                "treeGraph(" + json.dumps(items) + ")));\n")


@needs_js
def test_a_cell_hangs_off_its_direct_parents_only():
    got = _graph([
        {"anchor": "a", "chain": []},
        {"anchor": "b", "chain": ["a"]},
        {"anchor": "c", "chain": ["a", "b"]},   # a only through b
        {"anchor": "d", "chain": ["a"]},
        {"anchor": "e", "chain": ["b", "d"]},   # two parents of its own
        {"anchor": "f", "chain": ["gone"]},     # a name no cell has
    ])
    assert got["parents"] == [[], [0], [1], [0], [1, 3], []]
    assert got["depth"] == [0, 1, 2, 1, 2, 0]
    assert got["lanes"] == [[0, 5], [1, 3], [2, 4]]


@needs_js
def test_a_lane_is_ordered_under_its_parents():
    # q comes first in the notebook but hangs off the second root: the
    # barycenter pass puts it under its parent, so branches do not cross
    got = _graph([
        {"anchor": "p0", "chain": []},
        {"anchor": "p1", "chain": []},
        {"anchor": "q", "chain": ["p1"]},
        {"anchor": "r", "chain": ["p0"]},
    ])
    assert got["lanes"] == [[0, 1], [3, 2]]


@needs_js
def test_a_cycle_does_not_hang_the_layout():
    got = _graph([{"anchor": "x", "chain": ["y"]},
                  {"anchor": "y", "chain": ["x"]}])
    assert sorted(i for lane in got["lanes"] for i in lane) == [0, 1]


def test_the_notebook_tree_and_the_repository_tree_share_one_map():
    src = _app()
    bt = lift_fn(src, "buildTree")
    assert "treeMap(sh,canvas,{host:host" in bt
    tm = lift_fn(src, "treeMap")
    assert "treeGraph(" in tm
    # a map's own hover scope and zoom: the repository tree holds many
    assert "litEdges(scope,ti,true)" in tm
    assert "mount.closest('.tree-canvas')" in tm
    assert "mount._fill=fillNode" in tm
    # buildTree does not lay the graph out itself
    assert "barycenter" not in bt and "cycle guard" not in bt


# ---- The outline, run ----

_FILES = [
    {"p": "b.ipynb", "fp": "1", "ok": True},
    {"p": "a.ipynb", "fp": "2", "ok": True},
    {"p": "zeta/x.ipynb", "fp": "3", "ok": True},
    {"p": "Alpha/deep/y.ipynb", "fp": "4", "ok": True},
    {"p": "Alpha/z.md", "fp": "5", "ok": True},
]


def _rows(opened):
    src = _app()
    js = (lift_fn(src, "repoTree") + "\n" + lift_fn(src, "rpByName") + "\n"
          + lift_fn(src, "rtvRows") + "\n" + lift_fn(src, "rtvDirs")
          + "\nvar T=repoTree(" + json.dumps(_FILES) + ",false,null);\n"
          "console.log(JSON.stringify([rtvRows(T," + json.dumps(opened)
          + "),rtvDirs(T)]));\n")
    return _run(js)


@needs_js
def test_folders_come_first_by_name_and_open_ones_show_inside():
    rows, dirs = _rows({"Alpha": 1})
    got = [(r["k"], r.get("path") or r.get("p"), r["depth"]) for r in rows]
    assert got == [
        ("dir", "Alpha", 0),
        ("dir", "Alpha/deep", 1),     # shut: its notebook is not a row
        ("nb", "Alpha/z.md", 1),
        ("dir", "zeta", 0),
        ("nb", "a.ipynb", 0),
        ("nb", "b.ipynb", 0),
    ]
    alpha = rows[0]
    assert alpha["open"] is True and alpha["n"] == 2
    assert rows[1]["open"] is False and rows[1]["n"] == 1
    assert sorted(dirs) == ["Alpha", "Alpha/deep", "zeta"]


@needs_js
def test_an_open_folder_inside_an_open_folder_shows_its_notebooks():
    rows, _ = _rows({"Alpha": 1, "Alpha/deep": 1})
    assert ("nb", "Alpha/deep/y.ipynb", 2) in [
        (r["k"], r.get("p"), r["depth"]) for r in rows]
    # a folder open inside a shut one is not on screen
    rows, _ = _rows({"Alpha/deep": 1})
    assert [r.get("path") or r.get("p") for r in rows] == [
        "Alpha", "zeta", "a.ipynb", "b.ipynb"]


@needs_js
def test_only_what_opens_as_a_notebook_is_drawn():
    src = _app()
    files = [
        {"p": "a.ipynb", "ok": True}, {"p": "b.junoview", "ok": True},
        {"p": "c.pptx", "ok": True}, {"p": "d/e.md", "ok": True},
        {"p": "f.py", "ok": False}, {"p": "g.xlsx", "ok": False},
        {"p": "h.csv", "ok": True}, {"p": "i.junoview.html", "ok": True},
    ]
    got = _run(lift_var(src, "SRC_RE") + "\n" + lift_fn(src, "rtvMappable")
               + "\nconsole.log(JSON.stringify(" + json.dumps(files)
               + ".filter(rtvMappable).map(function(f){return f.p;})));\n")
    # a deck or a PowerPoint file opens in the editor and has no cells;
    # a workbook the web build cannot open by link is not ok there
    assert got == ["a.ipynb", "d/e.md", "h.csv"]


# ---- Nothing is fetched until a notebook is opened ----

def test_drawing_the_tree_fetches_nothing():
    src = _app()
    # the tree is the tab's listing drawn again: no request of its own
    # (GitHub allows a browser that is not signed in sixty an hour), and
    # no notebook loaded -- not by opening it, nor by Expand all
    sh = lift_fn(src, "rpShell")
    assert sh.count("rpList(") == 1   # only All files, ticked, lists again
    assert "if(rt.all&&rt.listing&&rt.listing.saved&&!rt.busy) rpList(rt);" \
        in sh
    for fn in ("rpView", "rtvTake", "rtvRender", "rtvHint",
               "rtvFileEl", "rtvPaintNode", "rtvToggleDir", "rtvOpenAll",
               "rtvFoldAll", "rtvMap"):
        body = lift_fn(src, fn)
        for call in ("openPath(", "fetch(", "ghApi(", "api(", "rpList(",
                     "rtvLoad("):
            assert call not in body, (fn, call)
    # opening a notebook node is the one load, and only when no tab has
    # it already
    tog = lift_fn(src, "rtvToggleNb")
    assert "if(!rtvStem(rt,p)){rtvLoad(rt,p);return;}" in tog
    load = lift_fn(src, "rtvLoad")
    assert load.count("rpOpenAt(") == 1 and "openPath(" not in load
    assert "rpOpenAt(rt,f,repoFileTarget(rt.r,p),true)" in load
    # it is a file opened: its new/changed mark is seen, as in the lists
    assert "rpSeen(rt,p);" in load
    assert "rpSeen(rt,p);" in lift_fn(src, "rpOpenFile")


def test_a_loaded_notebook_is_a_quiet_tab_behind_the_tree():
    src = _app()
    op = lift_fn(src, "openPath")
    assert "function openPath(path,keep,behind)" in op
    assert "return webOpenUrl(path,false,behind)" in op
    assert "came=j.path||path;" in op
    assert "mountShellHTML(j.shell,came,false,behind)" in op
    assert "if(!behind) activate(j.stem)" in op
    web = lift_fn(src, "webOpenUrl")
    # Python's tab, the build's rendering, and one kept before
    assert web.count("mountShellHTML(shell,url,false,behind)") == 3
    mount = lift_fn(src, "mountShellHTML")
    assert "activateBehind(stem)" in mount and "return stem;" in mount
    ab = lift_fn(src, "activateBehind")
    # wired and laid out on screen for one task, then what was in front
    # is in front again; the address replaced, never pushed; the slide
    # editor and Home left as they were
    assert "activate(stem);if(back&&APP.shells[back]) activate(back);" in ab
    assert "applyingRoute=true" in ab and "reloadUnderDeck=true" in ab
    assert "atHome=true" in ab
    # its arrival, however it was opened, is what loads the node
    boot = lift_fn(src, "rtvBoot")
    assert "'sem:shell'" in boot and "'sem:shellclosed'" in boot
    assert "rtvCame(d.stem,!!d.replaced)" in boot


# ---- The button, the tab and the ribbon ----

def test_the_tree_is_one_of_the_repositorys_three_views():
    src = _app()
    # the button is the tab's own Tree, beside Folders and Notebooks, in
    # words ("Tree" alone beside a list says nothing)
    sh = lift_fn(src, "rpShell")
    assert "['tree','tree','Tree'," in sh
    assert "el.classList.toggle('tree',rt.view==='tree');" in sh
    assert "if(rt.view==='tree'){rtvTake(rt);return;}" in lift_fn(
        src, "rpRender")
    # a new listing (Refresh) is the tree's listing too
    assert "rpRender(rt);" in lift_fn(src, "rpTake")
    assert ("rt.files=rt.listing?rt.listing.files.filter(rtvMappable):[];"
            in lift_fn(src, "rtvTake"))
    # booted with the doors, in the builds that can open anything
    assert "rtvBoot();" in lift_fn(src, "repoBoot")


def test_the_tree_is_a_tab_in_tree_mode_the_ribbon_acts_on():
    src = _app()
    sh = lift_fn(src, "rpShell")
    assert "'shell nbshell tracetab rtv-tab'" in sh
    assert "trace:true,repo:r.key" in sh
    assert "host._rtv=rt" in sh and "host._fill=" in sh
    assert "APP.traces.push(key)" in sh
    # the ribbon's Expand / Collapse all open the folders too, and the
    # branches are laid out map by map inside the one zoomed canvas
    assert "if(host._rtv) rtvOpenAll(host._rtv);" in src
    assert "if(host._rtv) rtvFoldAll(host._rtv);" in src
    edges = lift_fn(src, "treeLayoutEdges")
    assert "$$('.rtv-map',host)" in edges and "treeEdgesIn(m,m,z)" in edges
    # Tree on the ribbon has nothing to switch back to there
    assert "treeBtn.disabled=!sh||!!sh.repo" in lift_fn(src,
                                                        "renderViewBtns")
    assert "if(!sh||sh.repo) return;" in lift_fn(src, "toggleTree")
    # the tab says what it is, and Home does not cover it when it is
    # the only thing open
    assert "bic('repo')" in lift_fn(src, "makeTab")
    assert "!repoOn" in lift_fn(src, "refreshChrome")


def test_the_tree_has_an_address():
    src = _app()
    assert "setHash('#/repo/'+encodeURIComponent(a.repo))" in lift_fn(
        src, "updateHash")
    ah = lift_fn(src, "applyHash")
    assert "parts[0]==='repo'" in ah and "rtvRoute(parts[1])" in ah
    # (a group's page has an address the same way)
    assert ("if((parts[0]==='repo'||parts[0]==='group')&&parts[1])\n"
            "        pendingRoute=initialHash;") in \
        src[src.index("APP.applyInitialRoute"):]
    rr = lift_fn(src, "rtvRoute")
    # put back after a reload without a request when its last listing is
    # fresh, as the tabs kept from before are
    assert "openRepo(key,{lazy:true})" in rr


def test_the_tree_class_prefix_is_its_own():
    css = assets.load("css/app.css")
    # rt- is the editor's ribbon tabs' (rt-c1, rt-c2, rt-scroll)
    assert ".nbshell.rtv-tab{grid-template-columns:1fr;}" in css
    assert ".rtv-map[hidden]{display:none;}" in css
    assert ".rtv-node .rtv-go[hidden]{display:none;}" in css
