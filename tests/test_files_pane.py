"""A whole repository, open in a tab of its own.

Opening a repository shows its files and structure without loading each
file; refreshing picks up new files and names. Repositories and notebooks
can be pinned or recent. The repository view is a tab, and a file opened
from it opens as a tab grouped with it. The structure can be shown as a
file list, a tree, or just the notebooks as a list.

Here: the app's listing of a local repository (/api/repofiles) is checked
against a real git repository. The pure pieces (the address parser, the
tree, the new/changed marks, the Notebooks list, and a file joining its
repository's tab group) run under the JS engine. The entry points, the
boot calls, the three views, the ribbon and the shared pin list are
checked as wiring.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets
from junoview.server import vcs
from junoview.server.routes import _make_handler
from junoview.server.state import _AppState, _openable_name

NB = json.dumps({"cells": [], "metadata": {}, "nbformat": 4,
                 "nbformat_minor": 5})


def _app() -> str:
    return assets.load("js/app.js")


def _git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                       text=True, encoding="utf-8", timeout=20)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


@pytest.fixture
def repo(tmp_path):
    if not shutil.which("git"):
        pytest.skip("git is unavailable")
    root = tmp_path / "proj"
    (root / "analysis").mkdir(parents=True)
    _git(root, "init", "-q")
    _git(root, "config", "user.name", "Files Pane Test")
    _git(root, "config", "user.email", "files-pane@test.invalid")
    (root / "analysis" / "climate.ipynb").write_text(NB, encoding="utf-8")
    (root / "analysis" / "model.py").write_text("x = 1\n", encoding="utf-8")
    (root / "README.md").write_text("# hi\n", encoding="utf-8")
    (root / "gone.ipynb").write_text(NB, encoding="utf-8")
    (root / ".gitignore").write_text("scratch/\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "one")
    # after the commit: one untracked, one ignored, one deleted
    (root / "new.ipynb").write_text(NB, encoding="utf-8")
    (root / "scratch").mkdir()
    (root / "scratch" / "tmp.ipynb").write_text(NB, encoding="utf-8")
    (root / "gone.ipynb").unlink()
    cp = root / "analysis" / ".ipynb_checkpoints"
    cp.mkdir()
    (cp / "climate-checkpoint.ipynb").write_text(NB, encoding="utf-8")
    vcs._REPOS.clear()
    return root


def _paths(ans: dict) -> dict:
    return {p: fp for p, fp in ans["files"]}


# ---- The server's listing --------------------------------------------------

def test_a_local_repository_is_listed_whole_new_files_included(repo):
    ans = vcs._git_repo_files(repo / "analysis" / "climate.ipynb",
                              _openable_name)
    assert ans["repo"] is True
    assert Path(ans["root"]) == repo.resolve() or \
        Path(ans["root"]).samefile(repo)
    assert ans["name"] == "proj" and ans["truncated"] is False
    got = _paths(ans)
    # tracked, and untracked-but-not-ignored: the notebook saved a minute
    # ago is the one Refresh is pressed to find
    assert "analysis/climate.ipynb" in got and "new.ipynb" in got
    assert "README.md" in got and "analysis/model.py" in got
    # ignored and deleted files are not offered
    assert "scratch/tmp.ipynb" not in got and "gone.ipynb" not in got
    # nor Jupyter's own copies of the notebooks
    assert not [p for p in got if "checkpoint" in p]


def test_only_what_can_be_opened_carries_a_fingerprint(repo):
    got = _paths(vcs._git_repo_files(repo / "README.md", _openable_name))
    assert re.fullmatch(r"\d+-\d+", got["analysis/climate.ipynb"])
    assert got["README.md"]                  # Markdown opens
    assert got["analysis/model.py"] == ""    # listed, never stat'ed
    assert got[".gitignore"] == ""


def test_the_fingerprint_moves_when_the_file_does(repo):
    f = repo / "new.ipynb"
    one = _paths(vcs._git_repo_files(f, _openable_name))["new.ipynb"]
    f.write_text(NB + "\n\n", encoding="utf-8")
    two = _paths(vcs._git_repo_files(f, _openable_name))["new.ipynb"]
    assert one != two


def test_a_folder_outside_git_is_not_a_repository(tmp_path):
    if not shutil.which("git"):
        pytest.skip("git is unavailable")
    (tmp_path / "a.ipynb").write_text(NB, encoding="utf-8")
    vcs._REPOS.clear()
    assert vcs._git_repo_files(tmp_path / "a.ipynb",
                               _openable_name) == {"repo": False}


def test_the_listing_stops_at_its_cap(repo, monkeypatch):
    monkeypatch.setattr(vcs, "REPO_FILES_CAP", 2)
    ans = vcs._git_repo_files(repo / "README.md", _openable_name)
    assert len(ans["files"]) == 2 and ans["truncated"] is True


def test_the_route_takes_a_notebook_or_a_folder_and_never_a_link(repo):
    H = _make_handler(_AppState(repo))
    h = H.__new__(H)
    by_file = h._repo_files({"path": str(repo / "analysis" /
                                         "climate.ipynb")})
    by_dir = h._repo_files({"path": str(repo / "analysis")})
    assert by_file["repo"] and by_dir["repo"]
    assert _paths(by_file) == _paths(by_dir)
    assert h._repo_files({"path": "https://github.com/a/b"}) == \
        {"repo": False}
    assert h._repo_files({"path": ""}) == {"repo": False}
    with pytest.raises(FileNotFoundError):
        h._repo_files({"path": str(repo / "nope.ipynb")})


def test_the_route_is_wired():
    src = Path(vcs.__file__).with_name("routes.py").read_text(
        encoding="utf-8")
    assert 'url.path == "/api/repofiles"' in src
    assert "self._repo_files(body)" in src


def test_openable_names_are_what_open_takes():
    for ok in ("a.ipynb", "b.md", "c.qmd", "d.tex", "e.csv", "f.tsv",
               "g.junoview", "h.junoview.html", "i.pptx"):
        assert _openable_name(ok), ok
    for no in ("model.py", "data.parquet", "README", ".gitignore",
               "fig.png"):
        assert not _openable_name(no), no


# ---- The pane's pure pieces, run ------------------------------------------

def _run(body: str):
    from test_collections import _node
    return _node(body)


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_an_address_is_a_repository_and_a_file_link_is_not():
    src = _app()
    cases = [
        "https://github.com/alice/climate",
        "https://github.com/alice/climate/",
        "https://github.com/alice/climate.git",
        "http://www.github.com/alice/climate?tab=readme",
        "https://github.com/alice/climate/tree/main",
        "https://github.com/alice/climate/tree/feature/x/analysis",
        "https://github.com/alice/climate/tree/main/my%20folder",
        "repo:C:\\Users\\alice\\climate",
        "https://github.com/alice/climate/blob/main/a.ipynb",
        "https://raw.githubusercontent.com/alice/climate/main/a.ipynb",
        "https://github.com/alice/climate/issues",
        "https://example.com/alice/climate",
        "alice/climate",
        "repo:",
    ]
    got = _run(lift_var(src, "REPO_GH") + "\n" + lift_fn(src, "repoParse")
               + "\nconsole.log(JSON.stringify(" + json.dumps(cases)
               + ".map(repoParse)));\n")
    gh = "https://github.com/alice/climate"
    for i in range(4):
        assert got[i]["kind"] == "gh" and got[i]["key"] == gh, got[i]
        assert got[i]["owner"] == "alice" and got[i]["repo"] == "climate"
        assert got[i]["rest"] == []
    assert got[4]["key"] == gh + "/tree/main" and got[4]["rest"] == ["main"]
    assert got[5]["rest"] == ["feature", "x", "analysis"]
    assert got[6]["rest"] == ["main", "my folder"]
    assert got[7] == {"kind": "local", "root": "C:\\Users\\alice\\climate",
                      "key": "repo:C:\\Users\\alice\\climate"}
    # a file's link opens as a notebook, as it always did
    assert got[8:] == [None] * 6


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_the_tree_keeps_what_opens_and_counts_the_marks():
    src = _app()
    files = [
        {"p": "analysis/climate.ipynb", "fp": "1", "ok": True},
        {"p": "analysis/deep/run.ipynb", "fp": "2", "ok": True},
        {"p": "analysis/model.py", "fp": "", "ok": False},
        {"p": "data/raw.parquet", "fp": "", "ok": False},
        {"p": "README.md", "fp": "3", "ok": True},
    ]
    marks = {"analysis/deep/run.ipynb": "new"}
    js = (lift_fn(src, "repoTree") + "\nvar F=" + json.dumps(files)
          + ",M=" + json.dumps(marks) + ";\n"
          "function shape(d){var o={n:d.n,m:d.m,files:d.files.map("
          "function(f){return f.p;}),dirs:{}};for(var k in d.dirs)"
          "o.dirs[k]=shape(d.dirs[k]);return o;}\n"
          "console.log(JSON.stringify([shape(repoTree(F,false,M)),"
          "shape(repoTree(F,true,null))]));\n")
    some, every = _run(js)
    # without All files a folder holding nothing that opens is not there
    assert set(some["dirs"]) == {"analysis"}
    assert some["n"] == 3 and some["m"] == 1
    an = some["dirs"]["analysis"]
    assert an["files"] == ["analysis/climate.ipynb"]
    assert an["n"] == 2 and an["m"] == 1
    assert an["dirs"]["deep"]["m"] == 1
    assert some["files"] == ["README.md"]
    # with it, every file is in its folder, and the counts are the same
    assert set(every["dirs"]) == {"analysis", "data"}
    assert every["n"] == 3 and every["m"] == 0
    assert every["dirs"]["data"]["n"] == 0
    assert "analysis/model.py" in every["dirs"]["analysis"]["files"]


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_marks_are_new_and_changed_since_the_listing_before():
    src = _app()
    files = [
        {"p": "a.ipynb", "fp": "1", "ok": True},
        {"p": "b.ipynb", "fp": "9", "ok": True},
        {"p": "c.ipynb", "fp": "3", "ok": True},
        {"p": "d.py", "fp": "", "ok": False},
    ]
    before = {"a.ipynb": "1", "b.ipynb": "2"}
    got = _run(lift_fn(src, "repoMarks") + "\nconsole.log(JSON.stringify(["
               "repoMarks(" + json.dumps(before) + "," + json.dumps(files)
               + "),repoMarks(null," + json.dumps(files) + ")]));\n")
    assert got[0] == {"b.ipynb": "changed", "c.ipynb": "new"}
    # the first listing marks nothing: everything would be "new"
    assert got[1] == {}


# ---- Entry points and wiring ----------------------------------------------

def _page() -> str:
    return assets.load("html/page.html")


def test_every_door_is_there():
    page = _page()
    # the ribbon's Panels group, beside Outline and Variables: this
    # notebook's repository, in words
    panels = page[page.index('id="ab-nav"'):]
    panels = panels[:panels.index("Panels</span>")]
    btn = panels[panels.index('id="files-btn"'):]
    btn = btn[:btn.index("</button>")]
    assert 'data-ic="repo"' in btn and "> Repository" in btn
    assert "aria-pressed" not in btn     # it opens a tab: nothing to press
    # a row of File's open section, and Home's Notebooks doors
    menu = page[page.index('id="app-file-menu"'):]
    menu = menu[:menu.index('<div class="dc-mhead">app</div>')]
    assert 'id="file-repo"' in menu and "Repository" in menu
    doors = page[page.index('id="wj-nb"'):]
    doors = doors[:doors.index("</h2>")]
    assert 'id="welcome-repo"' in doors and "Repository</button>" in doors
    # the dialog they open, with what app.js fills
    dlg = page[page.index('id="repodlg"'):]
    dlg = dlg[:dlg.index('<div class="drophint"')]
    for el in ("rpd-input", "rpd-go", "rpd-close", "rpd-err", "rpd-here",
               "rpd-list"):
        assert f'id="{el}"' in dlg, el
    assert 'role="dialog"' in dlg and "> Open a" in dlg
    # and nothing of a repository is left in the side pane
    pane = page[page.index('id="filespane"'):]
    pane = pane[:pane.index("</aside>")]
    for gone in ("fs-tab-repo", "fs-repo", "rp-head", "rp-tree",
                 "rp-treeview", "rp-foot"):
        assert gone not in pane, gone


def test_the_doors_are_wired_at_boot_after_every_declaration():
    src = _app()
    boot = src[src.index("/* ================= boot: mount shells"):]
    assert "repoBoot();" in boot
    # the tabs kept from before come back only after the page's own
    # notebooks are registered: a repository's tab is an .nbshell too,
    # and one already in #docs was taken for a notebook (drawn twice)
    assert boot.index("registerLazyShell(sh)") < boot.index("rpRestore();")
    rb = lift_fn(src, "repoBoot")
    assert "fb.addEventListener('click',rpHere)" in rb
    for door in ("#file-repo", "#welcome-repo", "#rpd-close", "#rpd-go",
                 "#rpd-input", "#filespane-close"):
        assert door in rb, door
    assert "e.key==='Escape'" in rb and "e.key==='Enter'" in rb
    # a rendered page has no way to open anything: no doors there
    assert "APP.mode==='app'||APP.mode==='web'" in rb
    assert "rtvBoot();" in rb
    # a switch to an open tab raises only sem:activate (sem:shell is the
    # wiring, which comes before the tab is in front)
    rt = lift_fn(src, "rtvBoot")
    for ev in ("'sem:activate'", "'sem:shell'", "'sem:shellclosed'"):
        assert ev in rt, ev
    # put back behind what is in front, without spending one of GitHub's
    # sixty requests an hour on a reload a minute after the last listing
    rr = lift_fn(src, "rpRestore")
    assert "openRepo(k,{lazy:true,behind:true})" in rr
    # ...with the one the old side pane was showing, once
    assert "keep.push(was)" in rr and ":files-pane" in rr
    assert "Date.now()-(st.at||0)<120000" in lift_fn(src, "rpList")


def test_repositories_share_the_pin_list_and_join_recent():
    src = _app()
    rwp = lift_fn(src, "recentWithPins")
    assert "repoRecent()" in rwp and ".slice(0,3)" in rwp
    # Home's Recent column takes them the same way, ahead of its six
    home = lift_fn(src, "renderRecent")
    assert home.index(".slice(0,6);") < home.index("repoRecent()")
    assert ".slice(0,3).concat(rec);" in home
    # Home's rows (homeNbRow, All's too) and the dialog's open a
    # repository row as a repository
    for fn in ("homeNbRow", "renderDlgRecent"):
        body = lift_fn(src, fn)
        assert "isRepoKey(p)" in body and "openRepo(p)" in body, fn
        assert "bic('repo')" in body, fn
    # a pin toggled anywhere repaints each repository's tab, which wears
    # its own at the end of its name, and Open a repository's lists
    tog = lift_fn(src, "nbPinToggle")
    assert "rtvEach(rpHead);" in tog and "rpdRender('')" in tog
    assert "pinButton(r.key,pinned,'recent-pin')" in lift_fn(src, "rpHead")
    assert "pinButton(k,on,'recent-pin')" in lift_fn(src, "rpdRender")


def test_a_pasted_repository_address_opens_its_tab():
    src = _app()
    # the dialog's box and the Open pop-up's are one openTyped
    assert "openTyped(inp.value);" in lift_fn(src, "submitOpenInput")
    sub = lift_fn(src, "openTyped")
    assert sub.index("repoParse(v)") < sub.index("if(APP.mode==='web')")
    # Info on an open notebook leads to its repository, both kinds, with
    # the notebook shown in it
    wfi = lift_fn(src, "wireFileInfo")
    assert wfi.count("' Open repository'") == 2
    assert "openRepo(ghRepoKey(gh),{reveal:path})" in wfi
    assert "rpOpenLocal(path,path)" in wfi
    # Open a repository takes owner/name, a github.com address without its
    # scheme, or a file's link (its repository, with that file shown).
    # This is repoTyped, which the Open pop-up's Repositories tab uses
    go = lift_fn(src, "repoTyped")
    assert "var err=repoTyped(inp.value,rpdHide);" in lift_fn(src, "rpdGo")
    assert "v='https://github.com/'+v" in go and "v='https://'+v" in go
    assert "openRepo(ghRepoKey(gh),{reveal:normNbUrl(v)})" in go


def test_github_is_asked_afresh_and_the_limit_is_named():
    gh = lift_fn(_app(), "ghApi")
    # Refresh never gets the list GitHub let the browser keep a minute
    assert "cache:'no-cache'" in gh
    assert "x-ratelimit-remaining" in gh and "x-ratelimit-reset" in gh


# ---- A repository is a tab of its own -------------------------------------

def test_a_repository_is_a_tab_of_its_own_not_a_pane_down_the_side():
    """The repository view opens as a tab in itself, not down the side."""
    src = _app()
    sh = lift_fn(src, "rpShell")
    assert "'shell nbshell tracetab rtv-tab'" in sh
    assert "trace:true,repo:r.key" in sh and "APP.traces.push(key)" in sh
    assert "title:repoShort(r.key)" in sh
    op = lift_fn(src, "openRepo")
    # one tab a repository: open again, it is brought forward
    assert "var rt=rtvOf(r.key),fresh=!rt;" in op
    assert "if(fresh) rt=rpShell(r);" in op
    assert "activate(rtvKey(r.key))" in op and "if(o.behind) renderTabs();" \
        in op
    # each tab is its own: two repositories side by side, each listed,
    # marked and searched on its own
    for bit in ("listing:null", "marks:{}", "q:''", "view:rpViewOf(r.key)"):
        assert bit in sh, bit
    # and the side pane's repository is gone, all of it
    for gone in ("function fpRender(", "function fpHead(", "function "
                 "fpPicker(", "function fpTabsBoot(", "var FP={",
                 "function rtvOpen(", "fs-tab"):
        assert gone not in src, gone
    # its tab names it, with the repository's mark
    tab = lift_fn(src, "makeTab")
    assert "ric.innerHTML=bic('repo');" in tab
    assert "'Close the repository'" in tab
    # closed, it does not come back after a reload
    assert "if(sh.repo) rpRemember();" in lift_fn(src, "closeNotebook")


def test_three_views_kept_with_the_repository():
    """ "You can see the repo structure in different forms as well.
    Perhaps as regular file list, or tree, or just the nb files as a
    list". """
    src = _app()
    assert "var RP_VIEWS=['files','nbs','tree'];" in src
    sh = lift_fn(src, "rpShell")
    for view, ic, word in (("files", "open", "Folders"),
                           ("nbs", "nb", "Notebooks"),
                           ("tree", "tree", "Tree")):
        assert f"['{view}','{ic}','{word}'," in sh, view
    assert "b.setAttribute('aria-pressed','false');" in sh
    v = lift_fn(src, "rpView")
    assert "rt.el.classList.toggle('tree',v==='tree');" in v
    assert "st.view=v;repoSave(rt.key);" in v
    assert "return RP_VIEWS.indexOf(v)>=0?v:'files';" in lift_fn(src,
                                                                 "rpViewOf")
    head = lift_fn(src, "rpHead")
    # Find is the lists', All files the folders'
    assert "rt.find.hidden=rt.view==='tree';" in head
    assert "rt.allw.hidden=rt.view!=='files';" in head
    rnd = lift_fn(src, "rpRender")
    assert "if(rt.view==='tree'){rtvTake(rt);return;}" in rnd
    assert "if(rt.view==='nbs'){rpNotebooks(rt,body);return;}" in rnd


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_notebooks_lists_every_notebook_by_name_with_its_folder():
    src = _app()
    files = [
        {"p": "notebooks/plot_10.ipynb", "ok": True},
        {"p": "archive/plot_2.ipynb", "ok": True},
        {"p": "notebooks/calc_01.ipynb", "ok": True},
        {"p": "README.md", "ok": True},
        {"p": "lib/model.py", "ok": False},
        {"p": "archive/calc_01.ipynb", "ok": True},
        {"p": "deck.junoview", "ok": True},
    ]
    js = (lift_fn(src, "rpByName") + "\n" + lift_fn(src, "rpNbItems")
          + "\nvar F=" + json.dumps(files) + ";\n"
          "function ps(a){return a.map(function(f){return f.p;});}\n"
          "console.log(JSON.stringify([ps(rpNbItems(F,'')),"
          "ps(rpNbItems(F,'ARCH'))]));\n")
    every, some = _run(js)
    # notebooks only; by name as a person reads them (plot_2 before
    # plot_10), whatever folder each is in; one name twice by its folder
    assert every == ["archive/calc_01.ipynb", "notebooks/calc_01.ipynb",
                     "archive/plot_2.ipynb", "notebooks/plot_10.ipynb"]
    # Find narrows it by the whole path, any case
    assert some == ["archive/calc_01.ipynb", "archive/plot_2.ipynb"]
    # each row says its folder
    assert "rpFileRow(rt,f,0,true)" in lift_fn(src, "rpNotebooks")


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_a_file_opened_from_it_joins_its_group_at_the_end():
    """ "...when you open something from it it opens as a tab that is
    grouped with this". """
    src = _app()
    js = ("\n".join(lift_fn(src, f) for f in (
        "tgColours", "tabsNorm", "tabsSeq", "tabsNewGroup", "tabsSetGroup",
        "tabsJoin"))
        + "\nvar R='repo::https://github.com/a/b';\n"
        "var lay=tabsNorm({order:['nb:x',R,'nb:y'],groups:[],of:{}});\n"
        "lay=tabsNewGroup(lay,R,'g1');\n"
        "lay=tabsSetGroup(lay,'g1',{name:'b'});\n"
        "function show(l,keys){return tabsSeq(l,keys,[]).map(function(e){"
        "return e.head?'['+e.g:e.k+(e.g?'@'+e.g:'');});}\n"
        "var a=tabsJoin(lay,'nb:z','g1');\n"
        "var b=tabsJoin(lay,'nb:x','g1');\n"
        "console.log(JSON.stringify([lay.groups[0].name,"
        "show(a,['nb:x',R,'nb:y','nb:z']),show(b,['nb:x',R,'nb:y'])]));\n")
    name, opened, moved = _run(js)
    assert name == "b"
    # a file opened from it: into its group, after the repository's tab
    assert opened == ["nb:x", "[g1", R_KEY + "@g1", "nb:z@g1", "nb:y"]
    # one already on the row, opened from it: moved to the group's end
    assert moved == ["[g1", R_KEY + "@g1", "nb:x@g1", "nb:y"]
    # the wiring: its group is made with the tab, named for it, never
    # again for a tab taken out of its group while open; a file joins it
    # when it opened a new tab, from a list or from the tree
    grp = lift_fn(src, "rpGroup")
    assert "if(rpGroupOf(rt)) return;" in grp
    assert "tabsNewGroup(tabsLay(),rtvKey(rt.key),id)" in grp
    assert "{name:repoShort(rt.key)}" in grp
    assert "rpGroup(rt);" in lift_fn(src, "rpShell")
    assert "tabsChange(tabsJoin(tabsLay(),k,g));" in lift_fn(src, "rpJoin")
    assert "if(s&&APP.shells[s]&&!stem) rpJoin(rt,s);" in lift_fn(
        src, "rpOpenFile")
    assert "rpJoin(rt,stem);rtvCame(stem,false);" in lift_fn(src, "rtvLoad")


R_KEY = "repo::https://github.com/a/b"


def test_a_file_opens_in_front_or_behind_and_its_mark_is_seen():
    src = _app()
    op = lift_fn(src, "rpOpenFile")
    # open already and nothing new about it: its tab comes forward
    assert "if(stem&&!mk){if(!behind) activate(stem);return;}" in op
    assert "rpSeen(rt,p);" in op
    assert "rpOpenAt(rt,f,target,!!behind)" in op
    # a repository already open and in no group comes into this one
    assert ("if(stem&&!tabsLay().of[tabKeyOfStem(stem)]) rpJoin(rt,stem);"
            in op)
    at = lift_fn(src, "rpOpenAt")
    assert "openPath(target,false,behind)" in at
    assert "RAWSHA[normNbUrl(target)]=sha;" in at
    # Ctrl+click or the middle button: behind, staying on the repository
    clk = lift_fn(src, "rpClick")
    assert "e.ctrlKey||e.metaKey||e.button===1" in clk
    assert "'auxclick'" in lift_fn(src, "rpShell")
    # one Junoview cannot open is shown on GitHub instead
    assert "'/blob/'" in op


def test_the_keyboard_walks_the_lists():
    keys = lift_fn(_app(), "rpKeys")
    for k in ("'ArrowDown'", "'ArrowUp'", "'Home'", "'End'", "'ArrowRight'",
              "'ArrowLeft'"):
        assert k in keys, k
    assert "rpToggleDir(rt,b.dataset.dir)" in keys


def test_into_and_out_of_a_repository_each_tab_keeps_its_place():
    """Every tab scrolls the one page: a notebook opened from far down a
    list began half way down itself (found live), and two notebooks shared
    one place. activate reads the place before the tab is hidden."""
    act = lift_fn(_app(), "activate")
    assert "shWas.scrollAt=window.scrollY;" in act
    assert "window.scrollTo({top:APP.shells[stem].scrollAt||0" in act
    assert act.index("shWas.scrollAt=") < act.index(".el.hidden=(s!==stem)")


def test_the_ribbon_on_a_repositorys_tab():
    src = _app()
    rv = lift_fn(src, "renderViewBtns")
    assert "syncTreeRibbon(isTree||!!(sh&&sh.repo));" in rv
    assert "rpRibbon();" in rv
    rib = lift_fn(src, "rpRibbon")
    assert "cl.toggle('repo-tab',!!rt)" in rib
    assert "cl.toggle('repo-tree',tv)" in rib
    assert "lt=(rt&&!tv)?'Folders':'Tree'" in rib
    # Expand all and Collapse all open and close Folders' folders too
    assert "var lr=listOf(); if(lr){rpFoldAll(lr,true);return;}" in src
    assert "var lr=listOf(); if(lr){rpFoldAll(lr,false);return;}" in src
    page = _page()
    assert '<span class="abt-repo">Repository</span' in page
    css = assets.load("css/app.css")
    assert "body.repo-tab .ab-tab .abt-repo{display:inline;}" in css
    assert ("body.repo-tab #ab-saveview,body.repo-tab #ab-images"
            "{display:none!important;}") in css
    assert ("body.repo-tab #menubtn,body.repo-tab #vars-btn,"
            "body.repo-tab #ab-look,") in css


def test_open_a_repository_offers_the_ones_known():
    src = _app()
    rd = lift_fn(src, "rpdRender")
    # headings are in words, sentence case
    assert "list('Pinned',pr,true);" in rd and "list('Recent',rec,false);" \
        in rd
    assert "'No recent repositories'" in rd
    # the repository of the notebook in front, and in the app its folder's.
    # The ones near what is on screen are repoHere's, which the Open
    # pop-up's Repositories tab shows too
    assert "repoHere(here,rpdHide);" in rd
    near = lift_fn(src, "repoHere")
    # each names the repository it opens
    assert "'Repository of this notebook: '" in near
    assert "'This notebook’s repository'" in near
    assert "'This folder’s repository'" in near
    assert "rpOpenLocal(APP.root,'')" in near
    # the ribbon's Repository goes straight to the notebook's own
    here = lift_fn(src, "rpHere")
    assert "openRepo(ghRepoKey(gh),{reveal:p})" in here
    assert "rpOpenLocal(p,p)" in here and "rpPick();" in here


# ---- The side pane: the editor's list of presentations --------------------

def test_the_side_pane_is_the_editors_list_of_presentations():
    page = _page()
    pane = page[page.index('id="filespane"') - 60:]
    pane = pane[:pane.index("</aside>")]
    assert 'aria-label="Files"' in pane
    head = pane[pane.index('class="fs-head"'):]
    head = head[:head.index("</div>")]
    assert "Files" in head and 'id="pj-pres-n"' in head
    assert 'id="filespane-close"' in head
    css = assets.load("css/app.css")
    # only while the editor is open, and the notebook's page never steps
    # aside for it
    assert (".filespane[hidden],body:not(.slide-editing) .filespane,\n"
            "body.doc-presenting .filespane{display:none;}") in css
    assert "body.files-open:not(.doc-presenting):not(.creating-docs)" \
        not in css
    fp = lift_fn(_app(), "fpSet")
    lit = lift_fn(_app(), "fpLit")
    # the button it presses is the editor's, lit while the list is seen
    assert "fpLit();" in fp and "'#files-btn'" not in fp
    assert "var b=$('#vw-files')" in lit and "files-btn" not in lit


def test_the_edge_is_seen_and_drags_the_pane_to_most_of_the_window():
    """The pane's edge is visible and drags the pane to most of the
    window.

    The edge is a visible grip, not a 7px strip over the list's scroll
    bar, and the pane can be widened beyond 560px."""
    page = _page()
    grip = page[page.index('id="rp-grip"') - 40:]
    grip = grip[:grip.index("</div>")]
    assert 'role="separator"' in grip and 'tabindex="0"' in grip
    assert "<span></span>" in grip    # the grabber, seen at rest
    css = assets.load("css/app.css")
    rule = re.search(r"\.rp-grip\{([^}]*)\}", css).group(1)
    right = int(re.search(r"right:(-?\d+)px", rule).group(1))
    width = int(re.search(r"width:(\d+)px", rule).group(1))
    assert right <= -width     # wholly outside the pane: never the bar
    assert ".rp-grip>span{" in css
    src = _app()
    assert "Math.min(1100,Math.round(window.innerWidth*0.7))" in lift_fn(
        src, "fpWMax")
    grip_js = lift_fn(src, "fpGrip")
    for bit in ("'pointerdown'", "setPointerCapture",
                "'dblclick',function(){fpWidth(FP_W_DEF);}",
                "e.key==='ArrowLeft'", "e.key==='ArrowRight'"):
        assert bit in grip_js, bit
    # a width kept from before is taken back within the new range
    assert "kw>=FP_W_MIN&&kw<=1100" in lift_fn(src, "repoBoot")


def test_the_pane_sits_under_the_editors_menus():
    css = assets.load("css/app.css")
    rule = re.search(r"\.filespane\{([^}]*)\}", css).group(1)
    z = int(re.search(r"z-index:(\d+)", rule).group(1))
    assert 5 < z < 100     # above the page, under the editor's menus
    assert "top:0;" in rule
