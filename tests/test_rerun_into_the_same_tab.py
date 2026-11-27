"""A re-run notebook goes into the same tab, and Update compares the slides
with the new version.

On the web build a notebook opened from a file on this computer has no
path, so Info > Reload must still work for it, and opening the re-run file
again must not make a second tab ("sea_ice-2") while the slides keep
pointing at the first, or Home > Update says every figure already matched.

The pure parts are run here (the same-notebook rule, which tab Update
compares with, when a new tab is the same notebook, the questions' and the
toasts' words, "the same card" ignoring the page's own measuring). The
wiring is read from the assembled files; the whole flow is driven in a
browser by tests/test_rerun_update_in_a_browser.py.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets


def _app() -> str:
    return assets.app_js()


def _run(src: str, names: list[str], expr: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine (node or VS Code) on this machine")
    cmd, env = eng
    body = "\n".join(lift_fn(src, n) for n in names)
    body += "\nconsole.log('@@'+JSON.stringify(" + expr + "));\n"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    line = [ln for ln in r.stdout.splitlines() if ln.startswith("@@")][-1]
    return json.loads(line[2:])


def _calls(src: str, names: list[str], fn: str, calls: list[list]):
    """`fn` over each argument list, with the functions it calls lifted
    beside it."""
    return _run(src, names,
                f"{json.dumps(calls)}.map(a=>{fn}.apply(null,a))")


RULE = ["nbKey", "nbOwnTab", "nbHeld"]


def _twin(name, shells, order=None, active=""):
    return _calls(_app(), RULE + ["nbTwinOf"], "nbTwinOf",
                  [[name, shells, order or list(shells), active]])[0]


LOCAL = {"local": {"name": "sea_ice.ipynb"}, "path": "", "openedAt": 5}


def test_a_file_of_the_same_name_is_the_same_notebook():
    shells = {"sea_ice": LOCAL, "other": {"local": {"name": "other.ipynb"},
                                          "path": "", "openedAt": 9}}
    assert _twin("sea_ice.ipynb", shells) == "sea_ice"
    # letter case and a browser's download number aside
    assert _twin("Sea_Ice.IPYNB", shells) == "sea_ice"
    assert _twin("sea_ice (1).ipynb", shells) == "sea_ice"
    assert _twin("sea_ice (12).ipynb", shells) == "sea_ice"
    # ...but a name that only starts the same, or another kind of file,
    # is another document
    assert _twin("sea_ice_v2.ipynb", shells) == ""
    assert _twin("sea_ice.md", shells) == ""
    assert _twin("", shells) == ""
    # Firefox numbers a download with no space: "sea_ice(1).ipynb", which
    # Reload must not call "another file"
    assert _twin("sea_ice(1).ipynb", shells) == "sea_ice"
    assert _twin("Sea_Ice(3).IPYNB", shells) == "sea_ice"
    got = _calls(_app(), ["nbKey"], "nbKey",
                 [["sea_ice(1).ipynb"], ["sea_ice (1).ipynb"],
                  ["run(1)x.ipynb"], ["(1).ipynb"]])
    assert got == ["sea_ice.ipynb", "sea_ice.ipynb", "run(1)x.ipynb",
                   "(1).ipynb"]
    # a path handed over whole is read by its file name; a file's own name
    # is never cut at a '#' (only a link's address is)
    assert _twin("C:\\Users\\me\\sea_ice.ipynb", shells) == "sea_ice"
    assert _twin("run#1.ipynb", {"x": {"local": {"name": "run#2.ipynb"}}}) \
        == ""


def test_a_notebook_opened_from_a_link_counts_and_a_trace_does_not():
    gh = ("https://raw.githubusercontent.com/o/r/main/notebooks/"
          "sea_ice.ipynb?jvr=1")
    assert _twin("sea_ice.ipynb", {"sea_ice": {"path": gh}}) == "sea_ice"
    # the example beside the page: a relative path
    ex = {"example_climate_analysis": {
        "path": "example_climate_analysis.ipynb"}}
    assert _twin("example_climate_analysis.ipynb", ex) \
        == "example_climate_analysis"
    for kind in ("trace", "collection", "version", "repo"):
        sh = {**LOCAL, kind: "x"}
        assert _twin("sea_ice.ipynb", {"t": sh}) == "", kind
    # a tab with no file at all (nothing to compare a name with)
    assert _twin("sea_ice.ipynb", {"s": {"path": ""}}) == ""


def test_of_two_tabs_the_one_in_front_else_the_newest():
    shells = {"sea_ice": {**LOCAL, "openedAt": 5},
              "sea_ice-2": {**LOCAL, "openedAt": 8},
              "sea_ice-3": {**LOCAL, "openedAt": 7}}
    assert _twin("sea_ice.ipynb", shells) == "sea_ice-2"
    assert _twin("sea_ice.ipynb", shells, active="sea_ice-3") == "sea_ice-3"
    assert _twin("sea_ice.ipynb", shells, active="unrelated") == "sea_ice-2"


def _newest(stem, shells, order=None, roots=None, gone=None, disk=None):
    return _calls(_app(), RULE + ["nbAlike", "nbPrintOf", "nbTabsOf",
                                  "nbNewestOf"],
                  "nbNewestOf",
                  [[stem, shells, order or list(shells), roots or {},
                    gone or {}, disk]])[0]


def _file(name: str, **kw) -> dict:
    return {"local": {"name": name}, "openedAt": 1, **kw}


def _at(name: str, mod: int, **kw) -> dict:
    return {"local": {"name": name, "mod": mod}, "openedAt": 1, **kw}


GH = "https://raw.githubusercontent.com/o/r/main/sea_ice.ipynb"


def test_update_compares_with_the_newest_tab_of_the_notebook():
    # one tab: itself, nothing to say
    assert _newest("a", {"a": {"openedAt": 3}}) == {
        "stem": "a", "of": 1, "why": ""}
    # a new tab of the same notebook whose file was saved later
    two = {"a": _at("a.ipynb", 1000, openedAt=9),
           "a-2": _at("a.ipynb", 2000, openedAt=3, copyOf="a")}
    assert _newest("a", two) == {"stem": "a-2", "of": 2, "why": "saved"}
    # asked from the copy, the same tabs and the same answer
    assert _newest("a-2", two) == {"stem": "a-2", "of": 2, "why": "saved"}
    # the first closed: the copies answer for it
    assert _newest("a", {"a-2": _at("a.ipynb", 4, copyOf="a"),
                         "a-3": _at("a.ipynb", 6, copyOf="a")}) \
        == {"stem": "a-3", "of": 2, "why": "saved"}
    # a tab of the same name that is not a copy is another notebook; a
    # trace of the copy is not a tab of the notebook
    assert _newest("a", {"a": {"openedAt": 3},
                         "a-2": {"openedAt": 9},
                         "t": {"openedAt": 11, "copyOf": "a",
                               "trace": True}}) == {
        "stem": "a", "of": 1, "why": ""}
    # nothing open: the stem itself (Update reads its kept copies)
    assert _newest("a", {}) == {"stem": "a", "of": 0, "why": ""}


def test_the_newest_is_the_newest_content_not_the_tab_mounted_last():
    """An older run opened after a newer one is not called the newest just
    because it was read last. A link's tab is not ranked by when it was
    mounted, since a nap's wake (only link tabs sleep) would make the stale
    tab the newest, and a committed copy opened last must not be offered
    as the new version."""
    run3 = _at("sea_ice.ipynb", 3000, openedAt=5)
    run2 = _at("sea_ice (1).ipynb", 2000, openedAt=9, copyOf="sea_ice")
    assert _newest("sea_ice", {"sea_ice": run3, "sea_ice-2": run2}) \
        == {"stem": "sea_ice", "of": 2, "why": "saved"}
    run2["local"]["mod"] = 4000
    assert _newest("sea_ice", {"sea_ice": run3, "sea_ice-2": run2}) \
        == {"stem": "sea_ice-2", "of": 2, "why": "saved"}
    # a link (no file time) opened after the file -- a committed copy:
    # the file, and said why
    link = {"path": GH, "openedAt": 20, "copyOf": "sea_ice"}
    assert _newest("sea_ice", {"sea_ice": run3, "sea_ice-2": link}) \
        == {"stem": "sea_ice", "of": 2, "why": "file"}
    # the slides on a link's tab, the re-run from this computer beside
    # it: the file -- and still the file after the link's tab is woken
    # from a nap or reloaded unchanged (mounted later than everything)
    root = {"path": GH, "openedAt": 10}
    rerun = _at("sea_ice.ipynb", 3000, openedAt=12, copyOf="sea_ice")
    tabs = {"sea_ice": root, "sea_ice-2": rerun}
    assert _newest("sea_ice", tabs) == {
        "stem": "sea_ice-2", "of": 2, "why": "file"}
    root["openedAt"] = 99
    assert _newest("sea_ice", tabs)["stem"] == "sea_ice-2"
    # the link read again and its figures changed before the file was
    # saved: still the file
    root["chgAt"] = 2000
    assert _newest("sea_ice", tabs)["stem"] == "sea_ice-2"
    # ...AFTER the file was saved: the link, on that evidence
    root["chgAt"] = 4000
    assert _newest("sea_ice", tabs) == {
        "stem": "sea_ice", "of": 2, "why": "changed"}
    # two links: the one whose figures changed last
    a = {"path": GH, "openedAt": 50}
    b = {"path": GH, "openedAt": 5, "chgAt": 70, "copyOf": "sea_ice"}
    assert _newest("sea_ice", {"sea_ice": a, "sea_ice-2": b}) == {
        "stem": "sea_ice-2", "of": 2, "why": "changed"}
    # nothing to tell two tabs apart (the same file chosen twice): the
    # tab asked about, never the one mounted last -- and said
    same = {"sea_ice": _at("sea_ice.ipynb", 3000, openedAt=1),
            "sea_ice-2": _at("sea_ice.ipynb", 3000, openedAt=9,
                             copyOf="sea_ice")}
    assert _newest("sea_ice", same) == {
        "stem": "sea_ice", "of": 2, "why": "same"}
    assert _newest("sea_ice", {"sea_ice": {"path": GH, "openedAt": 1},
                               "sea_ice-2": {"path": GH, "openedAt": 9,
                                             "copyOf": "sea_ice"}}) == {
        "stem": "sea_ice", "of": 2, "why": "same"}


def test_update_ranks_by_the_files_saved_times_now():
    """Update ranks a notebook's tabs by each tab's file's time on disk,
    read first (APP.nbDiskTimes, `disk`), not by the file times read when
    each tab last read its file. Otherwise, with the slides' tab A (read at
    100) and a backup copy B opened in a new tab (read at 200), a re-run of
    A's file saved at 300 would lose to B and never be read. The newer of
    the file read and the file on disk ranks the tab."""
    tabs = {"sea_ice": _at("sea_ice.ipynb", 100),
            "sea_ice-2": _at("sea_ice.ipynb", 200, copyOf="sea_ice")}
    # without the files' times now: the copy read later
    assert _newest("sea_ice", tabs) == {
        "stem": "sea_ice-2", "of": 2, "why": "saved"}
    # A's file saved since: A, which Update then reads again
    assert _newest("sea_ice", tabs, disk={"sea_ice": 300,
                                          "sea_ice-2": 200}) == {
        "stem": "sea_ice", "of": 2, "why": "saved"}
    # a time on disk older than the file read (a restored backup) does
    # not make a tab older than what it holds
    assert _newest("sea_ice", tabs, disk={"sea_ice-2": 50}) == {
        "stem": "sea_ice-2", "of": 2, "why": "saved"}
    # the wiring: the times are read before the ranking, asking nothing
    deck = assets.deck_js()
    resync = lift_fn(deck, "resyncAllFigures")
    assert resync.index("APP.nbDiskTimes(stems)") \
        < resync.index("used=updFromSet(stems,sourcePaths,dt,true);") \
        < resync.index("APP.reloadTab(st,sourcePaths[st])")
    assert "var w=APP.nbNewest(st,disk);" in lift_fn(deck, "updFromSet")
    app = _app()
    peek = lift_fn(app, "localPeek")
    assert "return p==='granted'?h.getFile():null;});" in peek
    assert "requestPermission" not in peek
    times = app[app.index("APP.nbDiskTimes=function(stems){"):]
    times = times[:times.index("\n  };")]
    assert "APP.nbFamily(st).forEach(function(s){" in times
    assert "return localPeek(h).then(function(f){" in times
    assert "if(APP.mode!=='web') return Promise.resolve({});" in times


def test_a_closed_tab_is_answered_by_the_tab_of_its_notebook():
    # the slides' tab closed, the re-run open from a download: a tab
    # holding a file of the tab's name answers for it
    dl = {"sea_ice (1)": _file("sea_ice (1).ipynb")}
    assert _newest("sea_ice", dl) == {
        "stem": "sea_ice (1)", "of": 1, "why": ""}
    # ...Firefox's download number too
    assert _newest("sea_ice", {"sea_ice(1)": _file("sea_ice(1).ipynb")}) \
        == {"stem": "sea_ice(1)", "of": 1, "why": ""}
    # ...not a tab whose name only starts the same
    assert _newest("sea_ice", {"sea_ice_v2": _file("sea_ice_v2.ipynb")}) \
        == {"stem": "sea_ice", "of": 0, "why": ""}
    # a closed new tab: through the notebook it was a tab of
    assert _newest("sea_ice-2", {"sea_ice": _file("sea_ice.ipynb")},
                   roots={"sea_ice-2": "sea_ice"}) \
        == {"stem": "sea_ice", "of": 1, "why": ""}


def test_a_closed_tab_is_never_answered_by_another_notebook():
    """A tab nbLink called "not the notebook", which Update leaves alone,
    must not answer for the slides' tab once that tab is closed."""
    other = _file("sea_ice.ipynb", notOf="sea_ice")
    assert _newest("sea_ice", {"sea_ice-2": other}) == {
        "stem": "sea_ice", "of": 0, "why": ""}
    # nor a tab whose title and cells disagree with the closed tab's
    gone = {"sea_ice": {"title": "Sea ice extent",
                        "anchors": ["cell:intro", "cell:extent"]}}
    glacier = _file("sea_ice.ipynb", data={
        "title": "Glacier mass balance",
        "items": [{"anchor": "cell:g1"}]})
    assert _newest("sea_ice", {"sea_ice-2": glacier}, gone=gone) == {
        "stem": "sea_ice", "of": 0, "why": ""}
    # ...while the closed tab's re-run, which agrees, still answers
    rerun = _file("sea_ice (1).ipynb", data={
        "title": "Sea ice extent",
        "items": [{"anchor": "cell:intro"}, {"anchor": "cell:extent"}]})
    assert _newest("sea_ice", {"sea_ice (1)": rerun}, gone=gone) == {
        "stem": "sea_ice (1)", "of": 1, "why": ""}


def test_a_sleeping_tab_is_compared_by_its_cells():
    """A tab asleep has no cards on its page, so nbAlike must not fall back
    to the title alone and call any notebook of that title the same
    notebook. Its cells come from what the tab was made of (sh.data), which
    a nap keeps."""
    asleep = {"asleep": True, "el": None, "data": {
        "title": "Results", "items": [{"anchor": "cell:a1"},
                                      {"anchor": "cell:a2"}]}}
    got = _run(_app(), ["nbPrintOf", "nbAlike"],
               "[nbPrintOf(" + json.dumps(asleep) + "),"
               "nbAlike(nbPrintOf(" + json.dumps(asleep) + "),"
               "{title:'Results',anchors:['cell:zz']}),"
               "nbAlike(nbPrintOf(" + json.dumps(asleep) + "),"
               "{title:'Results',anchors:['cell:a2']})]")
    assert got[0] == {"title": "Results", "anchors": ["cell:a1", "cell:a2"]}
    assert got[1] is False and got[2] is True


def test_a_wake_or_an_unchanged_reload_is_not_a_newer_version():
    """nbStamp: a tab mounted again keeps its stamps unless its figures
    changed; when what it showed is unknown, no change is claimed."""
    got = _run(_app(), ["nbStamp"], """(()=>{
      var t=100;globalThis.openedNow=function(){return ++t;};
      var out=[];
      var a={figPrint:'x'},pa={figPrint:'x',chgAt:7,openedAt:3};
      nbStamp(a,pa);out.push([a.chgAt,a.openedAt,a.figPrint]);
      var b={figPrint:'y',openedAt:55},pb={figPrint:'x',chgAt:7,openedAt:3};
      nbStamp(b,pb);out.push([b.chgAt,b.openedAt]);
      var c={figPrint:'y',openedAt:56},pc={chgAt:0,openedAt:4};
      nbStamp(c,pc);out.push([c.chgAt||0,c.openedAt]);
      var d={openedAt:57},pd={figPrint:'x',chgAt:0,openedAt:5};
      nbStamp(d,pd);out.push([d.chgAt||0,d.openedAt]);
      return out;})()""")
    # the same figures: a wake -- the old stamps
    assert got[0] == [7, 3, "x"]
    # changed figures: a newer version, stamped now
    assert got[1] == [101, 55]
    # unknown before, or now: nothing claimed, the old stamps kept
    assert got[2] == [0, 4]
    assert got[3] == [0, 5]


def test_the_figures_print_is_taken_before_any_output_script_runs():
    """The print a nap takes and the print at the wake must come from the
    same kind of page. A drawn page and a page whose scripts have not run
    yet (activateOutputs chains each library's script on its onload) differ,
    for example a vega or Altair chart's menu or an <svg>, so an unchanged
    link tab woken by a click would become "a newer version" and outrank
    the re-run beside it. Every print is taken at the mount, from the page
    as Python wrote it, and none from a drawn page."""
    app = _app()
    shell = lift_fn(app, "initShell")
    assert shell.index("var sigs0=APP.mode==='web'?figSigs(shell):null;") \
        < shell.index("activateOutputs(shell);")
    assert "rec0.figSigs=sigs0;rec0.figPrint=nbSigPrint(sigs0);" in shell
    assert shell.index("rec0.figSigs=sigs0;") < shell.index(
        "if(APP.mode==='web') nbStamp(APP.shells[stem],prev);")
    # no print from a drawn page: not at a nap, not before a Reload, not
    # in the stamp itself
    assert "figPrint=" not in lift_fn(app, "napShell")
    assert "nbFigPrint" not in app and "figPrint" not in lift_fn(
        app, "mountShellHTML")
    stamp = lift_fn(app, "nbStamp")
    assert "figSigs(" not in stamp and "rec.figPrint=" not in stamp
    # the toast counts changed figures from the same prints
    into = lift_fn(app, "localInto")
    assert "var before=(was&&was.figSigs)||null;" in into
    assert "localSays(name,before,sh.figSigs||{},f.name)" in into
    assert "figSigs(was.el)" not in into and "figSigs(sh.el)" not in into
    # what a drawn page would have changed: an <svg> a chart's script
    # adds (vega-embed's menu, in a <details>) is a different print
    got = _run(app, ["figSigs", "nbSigPrint"], """(()=>{
      function el(tag,attrs){return {tagName:tag,attrs:attrs||{},
        textContent:'',outerHTML:'<'+tag+' drawn>',
        getAttribute:function(k){return this.attrs[k]==null?null
          :this.attrs[k];},
        closest:function(){return null;}};}
      var body={imgs:[el('img',{src:'data:a'})],svgs:[]};
      var card=el('div',{'data-anchor':'cell:x'});card.body=body;
      var page={cards:[card]};
      globalThis.$=function(sel,root){return root.body;};
      globalThis.$$=function(sel,root){
        if(sel==='img') return root.imgs||[];
        if(sel==='svg,script') return root.svgs||[];
        return root.cards||[];};
      var before=nbSigPrint(figSigs(page));
      body.svgs.push(el('svg'));
      return [before,nbSigPrint(figSigs(page)),before.indexOf('cell:x=')];})()""")
    assert got[0] != got[1] and got[2] == 0


def test_a_second_tabs_key_from_another_day_is_answered_by_its_file():
    """Slides made in the second tab save the key "sea_ice-2", which Python
    gives only while "sea_ice" is taken. The next session opens the
    notebook as "sea_ice", so the figures must still be comparable, and
    Update must not say to open "sea_ice-2", which nobody can. A figure
    keeps the file it was placed from (a.nbfile, or a link's nbpath), and a
    key no open tab has is answered through the tab holding that file,
    never by the key's look alone, since "sea_ice-2" may be a notebook of
    its own. The key is not rewritten: one ref has one kept copy, and
    Create slides in the re-run's tab under the first tab's key must not
    show the first run's figure."""
    today = {"sea_ice": _file("sea_ice.ipynb")}
    # the figures' file: answered through the tab holding it
    assert _calls(_app(), RULE + ["nbAlike", "nbPrintOf", "nbTabsOf",
                                  "nbNewestOf"], "nbNewestOf",
                  [["sea_ice-2", today, ["sea_ice"], {}, {}, None,
                    "sea_ice.ipynb"],
                   # a link's address names the file too
                   ["sea_ice-2", today, ["sea_ice"], {}, {}, None,
                    "https://raw.githubusercontent.com/o/r/main/"
                    "sea_ice.ipynb"],
                   # no file known: the key alone does not answer
                   ["sea_ice-2", today, ["sea_ice"], {}, {}, None, ""],
                   # a notebook of its own, sea_ice-2.ipynb: not sea_ice
                   ["sea_ice-2", today, ["sea_ice"], {}, {}, None,
                    "sea_ice-2.ipynb"],
                   # ...nor a tab found to be another notebook
                   ["sea_ice-2", {"sea_ice": _file("sea_ice.ipynb",
                                                    notOf="sea_ice-2")},
                    ["sea_ice"], {}, {}, None, "sea_ice.ipynb"]]) == [
        {"stem": "sea_ice", "of": 1, "why": "", "via": "file"},
        {"stem": "sea_ice", "of": 1, "why": "", "via": "file"},
        {"stem": "sea_ice-2", "of": 0, "why": ""},
        {"stem": "sea_ice-2", "of": 0, "why": ""},
        {"stem": "sea_ice-2", "of": 0, "why": ""}]
    deck = assets.deck_js()
    # the file is kept on the figure at every placement door (noteSource,
    # through embedIfAbsent), read from the slides after any edit
    put = lift_fn(deck, "noteSource")
    assert ("if(sh&&sh.local&&sh.local.name&&(force||!o.nbfile))\n"
            "        o.nbfile=String(sh.local.name);") in put
    hint = lift_fn(deck, "nbFileHint")
    assert "nbFileMemo.gen!==filmGen" in hint
    assert "var f=h.nbfile||h.nbpath||'';" in hint
    assert "if(typeof APP!=='undefined'&&APP) APP.nbFileHint=nbFileHint;" \
        in deck
    got = _run(deck, ["splitRef", "nbFileHint"], """(()=>{
      globalThis.filmGen=1;globalThis.nbFileMemo=null;
      globalThis.pres={slides:[{annots:[
        {k:'cell',ref:'sea_ice-2::cell:extent',nbfile:'sea_ice.ipynb'},
        {k:'flip',frames:[{ref:'web-2::c1',nbpath:'https://x/web.ipynb'}]},
        {k:'text',text:'x'}]}]};
      return [nbFileHint('sea_ice-2'),nbFileHint('web-2'),nbFileHint('x')];
      })()""")
    assert got == ["sea_ice.ipynb", "https://x/web.ipynb", ""]
    app = _app()
    # (and the title and cells the slides' figures came from)
    assert "nbHintOf(stem),nbSeenOf(stem));" in app[
        app.index("APP.nbNewest=function("):]
    name = app[app.index("APP.nbFileName=function(stem){"):]
    assert "var h=nbHintOf(stem);" in name[:name.index("\n  };")]
    # Update says nothing of a closed tab for a key it answered by file
    upd = lift_fn(deck, "updFromSet")
    assert "if(w.of>1||(w.stem!==st&&!byFile))" in upd
    assert "closed:!APP.shells[st]&&!byFile" in upd
    assert "refHome" not in deck


def test_the_refresh_toast_names_each_file_once():
    """Two tabs of one notebook (Open in a new tab) must not be reported as
    "2 notebooks opened from this computer ... open them again" naming
    neither, and the toast must not stay up after the notebook is open
    again."""
    app = _app()
    got = _calls(app, ["napLostSays"], "napLostSays",
                 [[["sea_ice.ipynb"]], [["sea_ice.ipynb", "other.ipynb"]],
                  [["a.ipynb", "b.ipynb", "c.ipynb"]],
                  [["a", "b", "c", "d", "e", "f"]], [1], [2]])
    assert got[0] == ("sea_ice.ipynb, opened from this computer, cannot "
                      "come back after a refresh: open sea_ice.ipynb again")
    assert got[1] == ("sea_ice.ipynb and other.ipynb, opened from this "
                      "computer, cannot come back after a refresh: open "
                      "sea_ice.ipynb and other.ipynb again")
    assert got[2].startswith("a.ipynb, b.ipynb and c.ipynb, opened from")
    assert got[3] == ("a, b, c and 3 more notebooks, opened from this "
                      "computer, cannot come back after a refresh: open the "
                      "6 files again")
    # an older record, a count only: no "it" or "them"
    assert got[4].endswith("open the notebook again")
    assert got[5].endswith("open the notebooks again")
    keep = lift_fn(app, "napKeep")
    # one per notebook: the tabs of one file name are one file to open
    assert "var nm=napLostName(sh,s),k=nbKey(nm);" in keep
    assert "if(!seen[k]){seen[k]=1;lost.push(nm);}" in keep
    assert "lost:lost.length,lostNames:lost" in keep
    found = lift_fn(app, "napLostFound")
    assert "if(!napLostLeft.length){t.hidden=true;napLostLeft=null;}" in found
    assert "napLostFound(lr.name);" in lift_fn(app, "localNew")
    assert "napLostFound(name);" in lift_fn(app, "localInto")


def _alike(a, b):
    return _calls(_app(), ["nbAlike"], "nbAlike", [[a, b]])[0]


def test_a_new_tab_is_the_same_notebook_only_when_title_and_cells_agree():
    run1 = {"title": "Sea ice extent",
            "anchors": ["cell:intro", "cell:extent"]}
    # a re-run: the same title, the same cells
    assert _alike(run1, {"title": "Sea ice extent",
                         "anchors": ["cell:intro", "cell:extent",
                                     "cell:new"]})
    # letter case of the title aside
    assert _alike(run1, {"title": "sea ice EXTENT",
                         "anchors": ["cell:extent"]})
    # another notebook of the same file name (the review: "A different
    # sea_ice", "Glacier mass balance")
    assert not _alike(run1, {"title": "Glacier mass balance",
                             "anchors": ["cell:g1"]})
    # a copy saved under another title keeps the cell ids: still another
    # notebook (the review: "Antarctic sea ice")
    assert not _alike(run1, {"title": "Antarctic sea ice",
                             "anchors": ["cell:intro", "cell:extent"]})
    # the same title and no cell in common
    assert not _alike(run1, {"title": "Sea ice extent",
                             "anchors": ["cell:x", "cell:y"]})
    # a notebook with no cells to tell by: the title decides (an unloaded
    # tab whose cells are not known is opened again before nbLink asks; see
    # test_an_unloaded_tab_is_told_by_its_cells)
    assert _alike(run1, {"title": "Sea ice extent", "anchors": []})


def test_the_tab_keeps_its_name_without_a_download_number():
    got = _calls(_app(), ["nbKey", "localName"], "localName",
                 [["sea_ice.ipynb", "sea_ice (1).ipynb"],
                  ["sea_ice (1).ipynb", "sea_ice.ipynb"],
                  ["sea_ice.ipynb", "other.ipynb"],
                  ["", "sea_ice.ipynb"]])
    assert got == ["sea_ice.ipynb", "sea_ice.ipynb", "other.ipynb",
                   "sea_ice.ipynb"]


def test_the_toast_says_how_many_figures_changed():
    calls = [["sea_ice.ipynb", {"a": "1", "b": "2"}, {"a": "1", "b": "3"}],
             ["sea_ice.ipynb", {"a": "1"}, {"a": "1"}],
             ["sea_ice.ipynb", {"a": "1"}, {"a": "2", "b": "3"}],
             ["sea_ice.ipynb", None, {"a": "1"}],
             ["sea_ice.ipynb", {"a": "1"}, {"a": "2"}, "sea_ice (1).ipynb"]]
    got = _calls(_app(), ["localSays"], "localSays", calls)
    assert got[0] == ("Reloaded sea_ice.ipynb: 1 figure changed — Home › "
                      "Update in the slide editor shows each changed "
                      "figure beside the copy on the slides")
    assert got[1] == "Reloaded sea_ice.ipynb: no figure changed"
    assert got[2].startswith("Reloaded sea_ice.ipynb: 2 figures changed — ")
    # a tab that was unloaded had nothing on screen to compare
    assert got[3] == "Reloaded sea_ice.ipynb"
    # the file read, when it is not the name the tab goes by
    assert got[4].startswith("Reloaded sea_ice.ipynb from the file "
                             "sea_ice (1).ipynb: 1 figure changed")


def _ask(*args):
    return _calls(_app(), ["localAskOf"], "localAskOf", [list(args)])[0]


def test_the_question_names_the_open_notebook_and_the_file_chosen():
    q = _ask("sea_ice (1).ipynb", "pick", "sea_ice", "sea_ice.ipynb",
             "a file on this computer", "file")
    # the title names what is open, where -- not the file chosen, which
    # is not open (the review)
    assert q["title"] == "sea_ice.ipynb is open in the tab sea_ice"
    assert q["what"].startswith("You chose sea_ice (1).ipynb. Replace the "
                                "open notebook puts sea_ice (1).ipynb in "
                                "the tab sea_ice")
    # a tab from this computer: Replace first
    assert (q["ok"], q["okIs"], q["alt"], q["altIs"], q["cancel"]) == (
        "Replace the open notebook", "replace", "Open in a new tab", "new",
        "Cancel")
    # words plus icons
    assert (q["okIc"], q["altIc"], q["cancelIc"]) == ("swap", "plus", "none")
    # a drop is called a drop
    assert _ask("sea_ice.ipynb", "drop", "sea_ice", "sea_ice.ipynb",
                "a file on this computer", "file")["what"].startswith(
        "You dropped sea_ice.ipynb.")
    # the whole sentence, with no "it" standing for the tab
    assert q["what"] == (
        "You chose sea_ice (1).ipynb. Replace the open notebook puts "
        "sea_ice (1).ipynb in the tab sea_ice: the tab keeps its place, "
        "filters and scroll, and Home › Update in the slide editor "
        "compares the slides with the new version. Open in a new tab "
        "leaves the tab sea_ice unchanged.")


def test_a_link_tab_is_not_replaced_unless_asked_and_says_so():
    q = _ask("sea_ice.ipynb", "pick", "sea_ice", "sea_ice.ipynb",
             "o/r › sea_ice.ipynb", "link")
    assert (q["ok"], q["okIs"], q["alt"], q["altIs"]) == (
        "Open in a new tab", "new", "Replace the open notebook", "replace")
    assert q["what"] == (
        "You chose sea_ice.ipynb. The tab sea_ice reads sea_ice.ipynb from "
        "o/r › sea_ice.ipynb. Replace the open notebook puts sea_ice.ipynb "
        "in the tab sea_ice, and the tab stops reading from the link. Open "
        "in a new tab leaves the tab sea_ice unchanged.")


def test_a_sentence_about_the_file_read_names_that_file():
    """After "sea_ice (1).ipynb" is put in the tab sea_ice (which keeps the
    shorter name), the handle reads that file, and "Already up to date:
    sea_ice.ipynb" must not name a file nobody checked."""
    got = _calls(_app(), ["localWho"], "localWho",
                 [[{"name": "sea_ice.ipynb", "file": "sea_ice (1).ipynb"},
                   "sea_ice"],
                  [{"name": "sea_ice.ipynb", "file": "sea_ice.ipynb"},
                   "sea_ice"],
                  [{"name": "sea_ice.ipynb"}, "sea_ice"]])
    assert got == ["sea_ice (1).ipynb (the file in the tab sea_ice)",
                   "sea_ice.ipynb", "sea_ice.ipynb"]
    app = _app()
    rel = lift_fn(app, "localReload")
    assert ("docToast('Already up to date: '+localWho(lf,sh.label||stem)\n"
            "          +' has not changed since Junoview last read the "
            "file',") in rel
    choose = lift_fn(app, "localChoose")
    assert "var who=sh.local?localWho(sh.local,tab):nm;" in choose
    assert "var lead=why==='gone'?who+' could not be read again" in choose
    # a refused permission: the file the browser asked about, and a
    # button that names the file and the action (not "Try again")
    deny = lift_fn(app, "localDenied")
    assert "jvAsk({yes:true,title:'Reading '+fl+' was not allowed'," in deny
    assert "ok:'Read '+fl+' again',okIc:'reload',alt:'Choose '+nm," in deny
    assert "Try again" not in deny


def test_another_file_of_the_same_name_opens_in_a_new_tab_first():
    q = _ask("sea_ice.ipynb", "pick", "sea_ice", "sea_ice.ipynb",
             "a file on this computer", "another")
    assert (q["ok"], q["okIs"]) == ("Open in a new tab", "new")
    assert ("from another folder: the tab sea_ice holds a different file "
            "of the same name") in q["what"]


def test_reload_asks_before_a_file_of_another_name_goes_in():
    q = _calls(_app(), ["localWrongOf"], "localWrongOf",
               [["other.ipynb", "sea_ice.ipynb", "sea_ice"]])[0]
    assert q["title"] == "other.ipynb is not sea_ice.ipynb"
    assert (q["ok"], q["alt"], q["cancel"]) == (
        "Open other.ipynb in a new tab",
        "Put other.ipynb in the tab sea_ice", "Cancel")


def test_a_note_the_page_measured_is_the_same_card():
    """A notebook read again under the slide editor is not on screen, so
    its notes are not measured for Show more (data-mdclamp) -- and every
    unchanged note on a slide was offered as a figure update."""
    pairs = [
        ('<div class="cardbody" data-mdclamp="0"><p>x</p></div>',
         '<div class="cardbody"><p>x</p></div>'),
        ('<div class="cardbody mdclamp mdopen" data-mdclamp="1"><p>x</p>'
         '</div>', '<div class="cardbody"><p>x</p></div>'),
        ('<div class="cardbody" data-mdclamp="0"><p>x</p></div>',
         '<div class="cardbody"><p>y</p></div>'),
        # only the body's own tag: the words inside are the card
        ('<div class="cardbody"><p data-mdclamp="0">x</p></div>',
         '<div class="cardbody"><p>x</p></div>'),
    ]
    got = _run(assets.deck_js(), ["sameCardHtml", "mjxNeutral"],
               "[" + ",".join(f"sameCardHtml({json.dumps(a)},"
                              f"{json.dumps(b)})" for a, b in pairs) + "]")
    assert got == [True, True, False, False]


# ---- what Update says ---------------------------------------------------

SAYS = ["updWhy", "updWhyShort", "updAsReadAll", "updNote", "updSays"]


def _says(f, p=None, where="the presentation"):
    return _calls(assets.deck_js(), SAYS, "updSays", [[f, p, where]])[0]


def test_update_never_calls_a_figure_a_match_it_did_not_compare():
    # a notebook this browser cannot read again: as last read, and how
    # to compare with a re-run -- named by its file and its tab
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, "cmp": 1,
                 "asRead": [{"stem": "sea_ice", "file": "sea_ice.ipynb",
                             "reason": "nohandle"}]})
    assert got == ("Every figure on the presentation matches sea_ice.ipynb "
                   "as Junoview last read the file. To compare with a "
                   "re-run, press Info › Reload in the tab sea_ice and "
                   "choose sea_ice.ipynb, then Update")
    # ...reading it was refused: allow reading, not "choose" (Reload asks
    # the browser, not for a file)
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, "cmp": 1,
                 "asRead": [{"stem": "sea_ice", "file": "sea_ice.ipynb",
                             "reason": "noperm"}]})
    assert got == ("Every figure on the presentation matches sea_ice.ipynb "
                   "as Junoview last read the file. To compare with a "
                   "re-run, press Info › Reload in the tab sea_ice and "
                   "allow reading sea_ice.ipynb, then Update")
    # the slides' notebook not open: not compared, not "matches" (the
    # review: after a refresh, and with a download-numbered re-run)
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 0, "cmp": 0,
                 "closed": [{"stem": "sea_ice", "file": ""}]})
    assert got == ("No figure on the presentation was compared with its "
                   "notebook. The notebook sea_ice is not open: open the "
                   "notebook again, then Update")
    # everything compared and in step: as it always said
    assert _says({"n": 0, "tried": 0, "bad": [], "compared": 1,
                  "cmp": 3}) == (
        "Everything on the presentation already matches its source")


def test_update_claims_only_the_figures_it_compared():
    """The opening sentence must be chosen after the sentences that say what
    was not compared, so it never says "Everything ... already matches its
    source" or "Every figure ... matches" with a cell gone or a notebook
    closed. The test checks more than the end of the string."""
    # a cell the tab no longer has: the others, counted
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, "cmp": 1,
                 "gone": [{"stem": "sea_ice", "n": 2}]})
    assert got == ("The one figure on the presentation that was compared "
                   "already matches its source. 2 figures name cells the "
                   "tab sea_ice no longer has, so those figures keep their "
                   "saved copies")
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, "cmp": 3,
                 "gone": [{"stem": "sea_ice", "n": 1}]})
    assert got == ("The 3 figures on the presentation that were compared "
                   "already match their sources. One figure names a cell "
                   "the tab sea_ice no longer has, so that figure keeps its "
                   "saved copy")
    # every figure's cell gone: none compared
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, "cmp": 0,
                 "gone": [{"stem": "sea_ice", "n": 2}]})
    assert got.startswith("No figure on the presentation was compared "
                          "with its notebook. 2 figures name cells")
    # as last read, with a cell gone: never "Every figure"
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, "cmp": 2,
                 "asRead": [{"stem": "sea_ice", "file": "sea_ice.ipynb"}],
                 "gone": [{"stem": "sea_ice", "n": 1}]})
    assert got == ("The 2 figures on the presentation that were compared "
                   "match sea_ice.ipynb as Junoview last read the file. "
                   "To compare with a re-run, press Info › Reload in the tab "
                   "sea_ice and choose sea_ice.ipynb, then Update. One "
                   "figure names a cell the tab sea_ice no longer has, so "
                   "that figure keeps its saved copy")
    # as last read, with another notebook not open: only the figures
    # compared, and the closed one said
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, "cmp": 1,
                 "asRead": [{"stem": "a", "file": "a.ipynb"}],
                 "closed": [{"stem": "b", "file": "b.ipynb"}]})
    assert got == ("The one figure on the presentation that was compared "
                   "matches a.ipynb as Junoview last read the file. To "
                   "compare with a re-run, press Info › Reload in the tab a "
                   "and choose a.ipynb, then Update. The notebook b.ipynb "
                   "is not open: open b.ipynb, then Update")
    # one notebook read again, another compared as last read: the one
    # compared as last read is not called its source
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 2, "cmp": 4,
                 "asRead": [{"stem": "a", "file": "a.ipynb"}]})
    assert got.startswith("Every figure on the presentation already matches "
                          "its source (a.ipynb as Junoview last read "
                          "the file). To compare with a re-run")
    for f in ({"gone": [{"stem": "s", "n": 1}], "cmp": 1},
              {"closed": [{"stem": "s", "file": ""}], "cmp": 1},
              {"bad": ["s"], "cmp": 1}):
        got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, **f})
        assert "Everything" not in got and "Every figure" not in got, got


def test_update_says_which_tab_it_compared_with():
    used = [{"from": "sea_ice", "to": "sea_ice-2", "of": 2,
             "why": "saved", "file": "sea_ice.ipynb"}]
    got = _says({"n": 1, "tried": 1, "bad": [], "compared": 1, "cmp": 1,
                 "used": used})
    assert got == ("1 figure updated on the presentation. Compared with "
                   "the tab sea_ice-2, the newest of the 2 tabs of "
                   "sea_ice.ipynb")
    # with nothing to read again by itself: one sentence names the tab
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, "cmp": 1,
                 "used": used, "asRead": [{"stem": "sea_ice-2",
                                           "file": "sea_ice.ipynb"}]})
    assert got == ("Every figure on the presentation matches sea_ice.ipynb "
                   "in the tab sea_ice-2 (the newest of 2 tabs) as "
                   "Junoview last read the file. To compare with a re-run, "
                   "press Info › Reload in the tab sea_ice-2 and choose "
                   "sea_ice.ipynb, then Update")
    # a file from this computer chosen before a link: said so, never "the
    # newest"
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, "cmp": 1,
                 "used": [{"from": "sea_ice", "to": "sea_ice-2", "of": 2,
                           "why": "file", "file": "sea_ice.ipynb"}]})
    assert got == ("Everything on the presentation already matches its "
                   "source. Compared with the tab sea_ice-2, which holds "
                   "sea_ice.ipynb from this computer, not the tab that "
                   "reads a link")
    assert "newest" not in got
    # ...the slides' own tab, the link opened later: the same, of its own
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, "cmp": 1,
                 "used": [{"from": "sea_ice", "to": "sea_ice", "of": 2,
                           "why": "file", "file": "sea_ice.ipynb"}]})
    assert got.endswith("Compared with the tab sea_ice, which holds "
                        "sea_ice.ipynb from this computer, not the tab that "
                        "reads a link")
    # nothing to tell two tabs apart: which tab, and that nothing showed
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, "cmp": 1,
                 "used": [{"from": "sea_ice", "to": "sea_ice", "of": 2,
                           "why": "same", "file": "sea_ice.ipynb"}]})
    assert got.endswith("Compared with the tab sea_ice, the tab the slides "
                        "name: nothing shows which of the 2 tabs of "
                        "sea_ice.ipynb holds the newer version")
    # a closed tab answered by another
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, "cmp": 1,
                 "used": [{"from": "sea_ice", "to": "sea_ice (1)", "of": 1,
                           "closed": True, "file": "sea_ice (1).ipynb"}]})
    assert got == ("Everything on the presentation already matches its "
                   "source. The tab sea_ice is closed, so the slides were "
                   "compared with the tab sea_ice (1), which holds "
                   "sea_ice (1).ipynb")


def test_the_second_tab_toast_names_the_tab_update_uses_and_why():
    """The toast must not say Update compares with "whichever tab holds the
    newer version" when the tab read last wins."""
    got = _calls(_app(), ["nbWhySays", "copySays"], "copySays",
                 [["sea_ice.ipynb", "sea_ice-2", "sea_ice", True,
                   {"stem": "sea_ice-2", "why": "file"}],
                  ["sea_ice.ipynb from o/r", "sea_ice-2", "sea_ice", True,
                   {"stem": "sea_ice", "why": "file"}],
                  ["sea_ice.ipynb", "sea_ice-2", "sea_ice", True,
                   {"stem": "sea_ice-2", "why": "saved"}],
                  ["sea_ice.ipynb", "sea_ice-2", "sea_ice", True,
                   {"stem": "sea_ice", "why": "same"}]])
    assert got[0] == ("sea_ice.ipynb is open in the new tab sea_ice-2. The "
                      "tabs sea_ice and sea_ice-2 hold the same notebook, so "
                      "Home › Update in the slide editor compares the slides "
                      "with the tab sea_ice-2, which holds the file from "
                      "this computer, not the link")
    assert got[1].endswith("compares the slides with the tab sea_ice, which "
                           "holds the file from this computer, not the link")
    assert got[2].endswith("with the tab sea_ice-2, whose file was saved "
                           "last")
    assert got[3].endswith("with the tab sea_ice: nothing shows which tab "
                           "holds the newer version")
    for s in got:
        assert "whichever" not in s


# ---- the wiring, read from the assembled files ------------------------------

def test_every_door_that_opens_a_file_goes_through_the_rule():
    app = _app()
    # the picker (Open pop-up and Open dialog), the drop, and the files
    # the picker hands over
    assert "webOpenLocal(f,hs&&hs[i],'pick');" in lift_fn(app,
                                                          "webOpenFiles")
    assert "if(APP.mode==='web') webPickFiles();\n      else showDlg();" \
        in lift_fn(app, "opBoot")
    assert "if(isWeb) webPickFiles();\n      else if(fileInput)" in app
    assert ("(srcHs[f.name]=srcHs[f.name]||[]).push("
            "it.getAsFileSystemHandle());") in app
    assert "webOpenLocal(f,q&&q.length?q.shift():null,'drop');" in app
    # the old path that minted name-2 is gone
    assert "webParseText" not in app and "webParseB64" not in app
    # one question at a time, however many files came together
    door = lift_fn(app, "webOpenLocal")
    assert ("var run=localQ.then(function(){return localOpenOne(f,hp,door);"
            "});") in door
    one = lift_fn(app, "localOpenOne")
    assert "var tw=nbTwinOf(f.name,APP.shells,APP.order,APP.active);" in one
    # (a file dropped in asks before its figures' scripts run)
    assert ("if(same) return localInto(tw,f,h,{say:true,drop:door==='drop'});"
            in one)
    assert ("            return localInto(tw,f,h,{say:true,drop:door==='drop'});"
            in one)
    assert "return how==='new'?localNew(f,h,tw,door):'';" in one
    # a new tab is the same notebook only when nbAlike says so
    link = lift_fn(app, "nbLink")
    # (the open tab's print is read once, before an unloaded tab whose
    # cells are not known is opened again)
    assert "var po=nbPrintOf(o);" in link
    assert ("var pp=nbPrintOf(sh),same=nbAlike(po,pp),"
            "root=o.copyOf||of;") in link
    assert "sh.copyOf=root;nbRoots[st]=root;" in link
    # ...and a link opened beside a tab from this computer too
    assert ("if(tw&&APP.shells[tw].local)\n          nbLink(st,tw,name+' "
            "from '") in app
    # the picker keeps the handles; a cancelled picker does nothing
    pick = lift_fn(app, "webPickFiles")
    assert "window.showOpenFilePicker({multiple:true," in pick
    assert "webOpenFiles(files,hs);" in pick
    assert "if(e&&e.name==='AbortError') return;" in pick


def test_the_question_buttons_carry_icons():
    deck = assets.deck_js()
    assert "askLabel(okb,o.ok||'OK',o.okIc);" in deck
    assert ("if(ic&&bic(ic)) b.insertAdjacentHTML('afterbegin',bic(ic)+' ');"
            in lift_fn(deck, "askLabel"))


def test_replacing_keeps_the_tab_key_the_slides_point_at():
    into = lift_fn(_app(), "localInto")
    # parsed under the tab's own name, with that name not taken, so
    # Python gives back the same key and mountShellHTML swaps in place
    assert "var taken=APP.order.filter(function(s){return s!==stem;});" \
        in into
    assert "localParse(f,body,gone?f.name:stem+ext,taken,held)" in into
    assert "st=mountShellHTML(shell,'',false,!!o.behind,lr);" in into
    assert "var lr=localRec(f,h,name);" in into and "sh.local=lr;" in into
    # under the slide editor, which stays up (the review: a drop on the
    # editor closed it)
    assert "if(under) reloadUnderDeck=true;" in into
    assert "if(back&&back!==APP.active&&APP.shells[back]) activate(back);" \
        in into
    # a tab read again stays the file it was, and the copy it was -- or
    # becomes the file just read, before the deck hears of the tab (the
    # Sh.local was written after sem:shell, so the deck's
    # redraw ranked the notebook's tabs with the old file's time)
    shell = lift_fn(_app(), "initShell")
    assert ("if(!woke&&mountLocal&&mountLocal.stem===stem)\n"
            "      APP.shells[stem].local=mountLocal.local;") in shell
    assert shell.index("APP.shells[stem].local=mountLocal.local;") \
        < shell.index("document.dispatchEvent(new CustomEvent('sem:shell',")
    assert ("if(prev.local&&!shell.dataset.path&&!APP.shells[stem].local)\n"
            "        APP.shells[stem].local=prev.local;") in shell
    mount = lift_fn(_app(), "mountShellHTML")
    assert "function mountShellHTML(htmlStr,path,quiet,behind,local){" \
        in mount
    assert ("mountLocal=local?{stem:stem,local:local}:null;\n"
            "    try{initShell(shell);}finally{mountLocal=null;}") in mount
    new = lift_fn(_app(), "localNew")
    assert "var st=mountShellHTML(shell,'',false,false,lr);" in new
    app = _app()
    fn = app[app.index("APP.reloadTab=function(stem,pathHint){"):]
    assert "else mountShellHTML(j.shell,j.path||path,true,false,j.local||null);" \
        in fn[:fn.index("\n  };")]
    assert "if(prev.copyOf) APP.shells[stem].copyOf=prev.copyOf;" in shell
    assert "openedAt:openedNow()};" in shell


def test_reload_is_shown_for_a_notebook_from_this_computer():
    info = lift_fn(_app(), "wireFileInfo")
    assert "var local=!path&&APP.mode==='web';" in info
    assert "rel.hidden=!path&&!local;" in info
    assert "else if(local){closePanel();localReload(stem);}" in info
    rel = lift_fn(_app(), "localReload")
    # through the handle where there is one; else the file asked for
    assert "if(!lf.handle) return localChoose(stem,'',behind);" in rel
    assert "return localInto(stem,f,lf.handle,{say:true,behind:!!behind});" \
        in rel
    # a refusal keeps the handle and asks again; only a file not found
    # lets the handle go (the review)
    assert "if(e&&e.jvPerm) return localDenied(stem,behind);" in rel
    assert "if(e&&e.name==='NotFoundError'){\n        lf.handle=null;" in rel
    assert "Junoview last read the file" in rel
    choose = lift_fn(_app(), "localChoose")
    assert "ok:'Choose '+nm,okIc:'open'," in choose
    assert "localPickInto(stem,behind).then(done,function(){done('');});" \
        in choose
    pick = lift_fn(_app(), "localPickInto")
    assert "if(!nm||nbKey(got.file.name)===nbKey(nm)) return into();" in pick
    assert "var q=localWrongOf(got.file.name,nm,sh.label||stem);" in pick


def test_update_reads_the_file_again_and_the_app_is_as_it_was():
    app = _app()
    fn = app[app.index("APP.reloadTab=function(stem,pathHint){"):]
    fn = fn[:fn.index("\n  };")]
    assert "var lf=APP.mode==='web'&&sh&&sh.local;" in fn
    # the app (and a web tab with no file) declines exactly as before
    assert "if(APP.mode!=='app'&&!lf) return decline('notapp');" in fn
    assert "if(lf&&!lf.handle) return decline('nohandle');" in fn
    assert ("return (lf?localRead(stem):openShell({path:path,stem:stem},"
            "sh?stem:''))") in fn
    assert "if(e&&e.jvPerm) return {stem:stem,ok:false,reason:'noperm'" in fn
    read = lift_fn(app, "localRead")
    assert "if(+f.lastModified===lf.mod&&+f.size===lf.size) return " \
        "{unchanged:true};" in read
    # the app's notebooks are each read from their own path
    assert ("if(APP.mode!=='web')\n      return {stem:stem,of:"
            "APP.shells[stem]?1:0,why:''};") in app


def test_every_door_reads_the_newest_tab_and_the_refs_keep_their_name():
    """Update must not re-point the figures it settled to the second tab's
    key (the old updRepoint): Python gives that key only while the first
    tab holds the name, so the deck would save it and lose its figures the
    next day, and pres.live would stay under the old key, cutting a live
    link unsaid. No ref moves: every door asks which tab holds the
    notebook's newest version (nbTabOf)."""
    deck = assets.deck_js()
    assert "updRepoint" not in deck
    resync = lift_fn(deck, "resyncAllFigures")
    assert "used=updFromSet(stems,sourcePaths,dt,true);" in resync
    # each tab read once (the review: the same tab read twice at once)
    assert "if(tabs.indexOf(st)<0) tabs.push(st);" in resync
    assert "return Promise.all(tabs.map(function(st){" in resync
    # each copy taken under the figure's own ref
    assert "if(!resyncFigure(p.a,p.ref)) return;" in resync
    assert "var k=normRef(p.ref||provRef(p.a));" in resync
    # a refused read is said as "allow reading", not "choose"
    assert ("asRead.push({stem:r.stem,file:updFileOf(r.stem,sourcePaths),\n"
            "            reason:r.reason});") in resync
    # what was compared is counted, a failed read left out (JVR-01)
    assert "var seen=updSeen(only,tabs,sourcePaths,bad);" in resync
    # cleared whichever way the run ends
    assert "function(e){updFromClear();updPaneAgain();throw e;}" in resync
    # one figure's refresh uses the same tab (the review: the Images
    # panel's Refresh and Home › Update disagreed), under its own ref
    one = lift_fn(deck, "reviewOneFigure")
    assert "var used=pr[0]?updFromSet([pr[0]]):[];" in one
    assert "return fin({n:resyncFigure(a,p.ref)});" in one
    # the one rule every door reads: Update's choice while it runs, else
    # the notebook's newest tab
    tab = lift_fn(deck, "nbTabOf")
    assert "if(typeof updFrom!=='undefined'&&updFrom[stem]) return " \
        "updFrom[stem];" in tab
    assert "APP.nbNewest(stem):null;" in tab
    card = lift_fn(deck, "cardEl")
    assert "var tab=(typeof nbTabOf==='function')?nbTabOf(nb):nb;" in card
    prov = lift_fn(deck, "provOf")
    assert "var pr0=splitRef(ref),tab0=pr0[0]?nbTabOf(pr0[0]):'';" in prov
    assert "if(tab0&&tab0!==pr0[0]) live=ITEMS[nsKey(tab0,pr0[1])]||null;" \
        in prov
    # a live link is by ref, and the ref does not move: still live
    assert "if(pres.live[ref]) return true;" in lift_fn(deck, "refIsLive")
    # frames are drawn again when the tab a notebook is read from changes
    # -- every tab of the notebook's (the notebook's
    # own tab reloading left a second tab's frames as they were)
    assert "document.addEventListener('sem:nbcopy',function(e){" in deck
    assert "nbFamDrop(e.detail.stem,root);" in deck
    assert "nbFamDrop(e.detail.stem,nbFamOf(e.detail.stem));" in deck
    assert "nbFamDrop(root,root);" in deck
    drop = lift_fn(deck, "nbFamDrop")
    assert ("((typeof APP.nbFamily==='function')?APP.nbFamily(root||stem):[])"
            in drop)
    fam = _app()[_app().index("APP.nbFamily=function(stem){"):]
    fam = fam[:fam.index("\n  };")]
    assert "add(stem);add(tf.root);tf.fam.forEach(add);" in fam
    assert "if(nbRoots[s]===tf.root) add(s);});" in fam
    assert "if(APP.mode!=='web') return [stem];" in fam
    app = _app()
    assert ("document.dispatchEvent(new CustomEvent('sem:nbcopy',\n"
            "        {detail:{stem:st,of:root}}));") in lift_fn(app, "nbLink")
    # the app answers each notebook with its own tab: unchanged
    assert ("if(APP.mode!=='web')\n      return {stem:stem,of:APP.shells[stem]"
            "?1:0,why:''};") in app
    assert "if(APP.mode!=='web') return '';" in app
    imgs = assets.load("js/deck/45-images.js")
    assert "var msg=updSays(f,p,where),ms=" in imgs


def test_a_newer_version_is_stamped_by_its_figures_not_its_mount():
    app = _app()
    shell = lift_fn(app, "initShell")
    # stamped before the deck hears of the tab
    assert shell.index("if(APP.mode==='web') nbStamp(APP.shells[stem],prev);") \
        < shell.index("document.dispatchEvent(new CustomEvent('sem:shell',")
    assert "if(prev.notOf) APP.shells[stem].notOf=prev.notOf;" in shell
    close = lift_fn(app, "closeNotebook")
    assert "if(APP.mode==='web'&&nbOwnTab(sh)){\n      nbGone[stem]=" \
        "nbPrintOf(sh);" in close
    # ...and its file, which Update's "not open" sentence names
    assert "nbGone[stem].file=nbNameOf(sh);" in close
    assert "if(nbGone[stem]&&nbGone[stem].file) return nbGone[stem].file;" \
        in app
    link = lift_fn(app, "nbLink")
    assert "} else {\n      sh.notOf=root;" in link


def test_a_replaced_question_does_not_hold_up_the_files_after_it():
    """askText must not drop a replaced question's callback: a notebook's
    question replaced by a PowerPoint file's (one pick) must still answer,
    or localQ waits for ever."""
    deck = assets.deck_js()
    ask = lift_fn(deck, "askText")
    assert "var was=askCb;\n    askCb=cb;" in ask
    assert "if(was&&was!==cb) was(null,'replaced');" in ask
    assert ask.index("if(was&&was!==cb) was(null,'replaced');") \
        < ask.index("if(askWired) return;")
    local = lift_fn(_app(), "localAsk")
    assert "if(why==='replaced'){localAskFree(ask);return;}" in local


def test_the_notebook_toast_gives_way_to_the_editor_toast():
    deck = assets.deck_js()
    assert "docToastAway();" in lift_fn(deck, "toast")
    assert "docToastAway();" in lift_fn(deck, "toastUndo")


# ---- Update says one thing one way, and compares only what it read ----

def _both() -> str:
    """app.js and the assembled deck, for a run that needs both halves
    (the names lifted from them are distinct)."""
    return _app() + "\n" + assets.deck_js()


UPD = RULE + ["nbAlike", "nbFitOf", "nbPrintOf", "nbTabsOf", "nbNewestOf",
              "updFromClear", "updFileOf", "updFromSet", "nbTabOf",
              "updHeldOf", "updHold"]


def test_update_holds_its_choice_when_the_disk_picks_the_slides_tab():
    """updFromSet holds a choice whether it is the slides' own tab or
    another tab. The files' times on disk pick the slides' own tab sea_ice
    (its file saved since; the backup sea_ice-2 read later). When that read
    fails, every other door (ranking without the disk's times) must not
    compare the figures with sea_ice-2, count them as compared, and label
    the rows sea_ice-2 under a sentence naming sea_ice."""
    got = _run(_both(), UPD, """(()=>{
      var shells={sea_ice:{local:{name:'sea_ice.ipynb',mod:100},openedAt:1},
        'sea_ice-2':{local:{name:'sea_ice.ipynb',mod:200},openedAt:2,
          copyOf:'sea_ice'}};
      globalThis.updFrom={};globalThis.updUsed=[];
      globalThis.updHeld={};globalThis.updUnread={};
      globalThis.cardElMemo={clear:function(){}};
      globalThis.APP={mode:'web',shells:shells,order:['sea_ice','sea_ice-2'],
        nbNewest:function(st,disk){
          return nbNewestOf(st,shells,this.order,{},{},disk,'');},
        nbFileName:function(){return 'sea_ice.ipynb';}};
      var used=updFromSet(['sea_ice'],{},{sea_ice:300,'sea_ice-2':200},
        true);
      var during=[nbTabOf('sea_ice'),updFrom.sea_ice];
      updFromClear();
      return [during,nbTabOf('sea_ice'),used];})()""")
    # while Update runs: the tab it ranked and read, at every door
    assert got[0] == ["sea_ice", "sea_ice"]
    # after it: the tabs ranked by what they hold again
    assert got[1] == "sea_ice-2"
    assert got[2] == [{"from": "sea_ice", "to": "sea_ice", "of": 2,
                       "why": "saved", "closed": False,
                       "file": "sea_ice.ipynb"}]
    # ...and nothing claims a comparison with the tab whose read failed
    got = _says({"n": 0, "tried": 0, "bad": ["sea_ice"], "compared": 1,
                 "cmp": 0, "badAt": [{"stem": "sea_ice",
                                      "file": "sea_ice.ipynb",
                                      "local": True}],
                 "used": got[2]})
    assert got == ("Could not read 1 source: sea_ice.ipynb. No figure on the "
                   "presentation was compared with its notebook. Press Info "
                   "› Reload in the tab sea_ice to read sea_ice.ipynb again, "
                   "then Update")
    assert "updFrom[st]=w.stem;" in lift_fn(assets.deck_js(), "updFromSet")
    assert "if(w.stem!==st) updFrom" not in assets.deck_js()


def _seen(stem, shells, file, seen, order=None):
    return _calls(_app(), RULE + ["nbAlike", "nbFitOf", "nbPrintOf",
                                  "nbTabsOf", "nbNewestOf"], "nbNewestOf",
                  [[stem, shells, order or list(shells), {}, {}, None, file,
                    seen]])[0]


def _nbtab(title, cells, **kw):
    return _file("sea_ice.ipynb", data={
        "title": title, "items": [{"anchor": c} for c in cells]}, **kw)


def test_a_key_whose_tab_holds_another_notebook_is_answered_by_its_cells():
    """Slides made in yesterday's second tab save "sea_ice-2". Today
    sea_ice.ipynb opens as sea_ice, then a colleague's sea_ice.ipynb with
    Open in a new tab becomes sea_ice-2, which nbLink calls another
    notebook (notOf). The key alone must not answer: yesterday's figures
    must not be compared with the colleague's notebook. The figures' cells
    (their refs) and the title a figure keeps (a.nbtitle) say which
    notebook they came from. Always using the file's tab would break the
    other case: slides made from the colleague's notebook."""
    mine = _nbtab("Sea ice extent", ["cell:intro", "cell:extent"])
    theirs = _nbtab("Glacier mass balance", ["cell:g1", "cell:g2"],
                    notOf="sea_ice")
    tabs = {"sea_ice": mine, "sea_ice-2": theirs}
    via = {"stem": "sea_ice", "of": 1, "why": "", "via": "file"}
    keyed = {"stem": "sea_ice-2", "of": 1, "why": ""}
    # the figures name cells only sea_ice has: sea_ice answers
    assert _seen("sea_ice-2", tabs, "sea_ice.ipynb",
                 {"title": "", "anchors": ["cell:extent"]}) == via
    # the slides were made from the colleague's notebook: its tab, as before
    assert _seen("sea_ice-2", tabs, "sea_ice.ipynb",
                 {"title": "", "anchors": ["cell:g2"]}) == keyed
    # cells shared (one template), the title kept on the figure tells them
    # apart -- either way round
    shared = {"sea_ice": _nbtab("Sea ice extent", ["cell:a", "cell:b"]),
              "sea_ice-2": _nbtab("Glacier mass balance", ["cell:a"],
                                  notOf="sea_ice")}
    assert _seen("sea_ice-2", shared, "sea_ice.ipynb",
                 {"title": "Sea ice extent", "anchors": ["cell:a"]}) == via
    assert _seen("sea_ice-2", shared, "sea_ice.ipynb",
                 {"title": "Glacier mass balance",
                  "anchors": ["cell:a"]}) == keyed
    # and with no title kept (a figure placed before titles were kept),
    # nothing tells two notebooks with the same cells apart: the key's tab
    assert _seen("sea_ice-2", shared, "sea_ice.ipynb",
                 {"title": "", "anchors": ["cell:a"]}) == keyed
    # no figures' print, or a file of another name: the key's tab
    assert _seen("sea_ice-2", tabs, "sea_ice.ipynb", None) == keyed
    assert _seen("sea_ice-2", tabs, "other.ipynb",
                 {"title": "", "anchors": ["cell:extent"]}) == keyed
    # the key's tab is a tab of the same notebook (copyOf, not notOf): the
    # notebook's tabs, ranked as before
    copy = {"sea_ice": mine,
            "sea_ice-2": _nbtab("Sea ice extent", ["cell:extent"],
                                copyOf="sea_ice")}
    assert _seen("sea_ice-2", copy, "sea_ice.ipynb",
                 {"title": "", "anchors": ["cell:g1"]})["of"] == 2
    # a sleeping tab with no cells known is not judged on nothing
    asleep = {"sea_ice": mine, "sea_ice-2": {
        "local": {"name": "sea_ice.ipynb"}, "notOf": "sea_ice",
        "asleep": True, "data": {"title": "", "items": []}}}
    assert _seen("sea_ice-2", asleep, "sea_ice.ipynb",
                 {"title": "", "anchors": ["cell:extent"]}) == keyed
    got = _calls(_app(), ["nbFitOf"], "nbFitOf",
                 [[{"title": "A", "anchors": ["x"]},
                   {"title": "a ", "anchors": ["x", "y"]}],
                  [{"title": "A", "anchors": ["x"]},
                   {"title": "B", "anchors": ["x"]}],
                  [{"title": "", "anchors": ["x"]},
                   {"title": "B", "anchors": ["y"]}],
                  [{"title": "", "anchors": ["x"]},
                   {"title": "B", "anchors": []}]])
    assert got == [1, -1, -1, 0]


def test_the_slides_keep_which_notebook_each_key_came_from():
    deck = assets.deck_js()
    # the title is kept beside the file at every placement door
    put = lift_fn(deck, "noteSource")
    assert ("if(sh&&sh.data&&sh.data.title&&(force||!o.nbtitle))\n"
            "        o.nbtitle=String(sh.data.title);") in put
    got = _run(deck, ["splitRef", "nbFileHint", "nbSlidesPrint"], """(()=>{
      globalThis.filmGen=1;globalThis.nbFileMemo=null;
      globalThis.pres={slides:[{annots:[
        {k:'cell',ref:'sea_ice-2::cell:extent',nbfile:'sea_ice.ipynb',
         nbtitle:'Sea ice extent'},
        {k:'flip',frames:[{ref:'sea_ice-2::cell:trend'},
                          {ref:'sea_ice-2::cell:extent'}]},
        {k:'text',text:'x'}]}]};
      return [nbSlidesPrint('sea_ice-2'),nbSlidesPrint('x'),
        nbFileHint('sea_ice-2')];})()""")
    assert got == [{"title": "Sea ice extent",
                    "anchors": ["cell:extent", "cell:trend"]},
                   None, "sea_ice.ipynb"]
    assert "if(typeof APP!=='undefined'&&APP) APP.nbSlidesPrint=" \
        "nbSlidesPrint;" in deck
    app = _app()
    # asked of a key whose tab holds another notebook, and of no other
    hint = lift_fn(app, "nbHintOf")
    assert "if((sh&&!sh.notOf)||typeof APP.nbFileHint!=='function')" in hint
    seen = lift_fn(app, "nbSeenOf")
    assert "if(!sh||!sh.notOf||typeof APP.nbSlidesPrint!=='function')" \
        in seen
    fam = app[app.index("APP.nbFamily=function(stem){"):]
    assert "nbHintOf(stem),nbSeenOf(stem)),out=[];" in fam[:400]
    # the frames naming the key are drawn again once nbLink calls the new
    # tab another notebook (they were drawn from it at its mount), and
    # when a tab they are read through reloads
    link = lift_fn(app, "nbLink")
    assert "{detail:{stem:st,of:root,same:false}}));" in link
    assert "if(e.detail.stem) dropFrameCache(e.detail.stem);" in deck
    drop = lift_fn(deck, "nbFamDrop")
    assert "if(!APP.shells[s]||fam[nbTabOf(s)]) dropFrameCache(s);" in drop


def test_an_unloaded_tab_is_told_by_its_cells():
    """A tab put back asleep by a refresh (napRegister) or opened unloaded
    has no cells (its record is {title, items: []}), so nbAlike must not
    pass it on its title alone, or a different notebook of the same file
    name and title chosen beside it is linked as the same notebook. The
    refresh's record keeps each tab's cells, and a tab whose cells are
    still unknown is opened again before nbLink compares it."""
    app = _app()
    # the finding's own run: nbAlike over a refresh's record
    got = _run(app, ["nbPrintOf", "nbAlike"], """(()=>{
      var before={data:{title:'Results',items:[]},asleep:true};
      var after={data:{title:'Results',items:[]},asleep:true,
        napCells:['cell:a1','cell:a2']};
      var other={title:'Results',anchors:['cell:zz']};
      return [nbAlike(nbPrintOf(before),other),
        nbAlike(nbPrintOf(after),other),
        nbAlike(nbPrintOf(after),{title:'Results',anchors:['cell:a2']}),
        nbPrintOf(after)];})()""")
    assert got[0] is True          # nothing known: what nbLink now wakes
    assert got[1] is False and got[2] is True
    assert got[3] == {"title": "Results", "anchors": ["cell:a1", "cell:a2"]}
    # napKeep writes each tab's cells into the refresh's record (the web
    # build only), napRegister puts them back
    got = _run(app, ["nbKey", "napKeepable", "napLostName", "nbPrintOf",
                     "examplePre", "napDeckNames", "napKeep"], """(()=>{
      var kept='';
      globalThis.sessionStorage={setItem:function(k,v){kept=v;}};
      globalThis.NAP_SS='k';globalThis.NAP_CELLS=2;globalThis.napKeepT=0;
      globalThis.atHome=true;globalThis.readingAt=function(){return null;};
      globalThis.APP={mode:'web',order:['a','b'],active:'a',shells:{
        a:{path:'https://x/a.ipynb',title:'A',
           data:{title:'A',items:[{anchor:'c1'},{anchor:'c2'},{anchor:'c3'}]}},
        b:{path:'https://x/b.ipynb',title:'B',asleep:true,
           data:{title:'B',items:[]},napCells:['d1']}}};
      napKeep(true);
      var web=JSON.parse(kept).tabs.map(function(t){return t.cells||null;});
      APP.mode='app';napKeep(true);
      var desk=JSON.parse(kept).tabs.map(function(t){return t.cells||null;});
      return [web,desk];})()""")
    assert got == [[["c1", "c2"], ["d1"]], [None, None]]
    got = _run(app, ["napRegister"], """(()=>{
      globalThis.NAP_CELLS=400;
      globalThis.napPlaceholder=function(){return {};};
      globalThis.tabForPath=function(){return null;};
      globalThis.$=function(){return {appendChild:function(){}};};
      globalThis.napKeep=function(){};
      globalThis.APP={shells:{},order:[]};
      napRegister({stem:'a',path:'https://x/a.ipynb',title:'A',
        cells:['c1',7,'','c2']});
      napRegister({stem:'b',path:'https://x/b.ipynb',title:'B'});
      return [APP.shells.a.napCells,APP.shells.b.napCells||null];})()""")
    assert got == [["c1", "c2"], None]
    # a sleeping tab whose cells are still not known is opened again
    # first; still not known, the two tabs are neither linked nor called
    # two notebooks
    link = lift_fn(app, "nbLink")
    assert "if(o.asleep&&!po.anchors.length){" in link
    assert "if(!woke) return Promise.resolve(napWake(of,true))" in link
    assert "docToast(copySays(what,st,of,null,null),null,null,9000);" in link
    got = _calls(app, ["nbWhySays", "copySays"], "copySays",
                 [["sea_ice.ipynb", "sea_ice-2", "sea_ice", None, None]])
    assert got == ["sea_ice.ipynb is open in the new tab sea_ice-2. The tab "
                   "sea_ice is unloaded and could not be opened again just "
                   "now, so Junoview could not tell whether the tabs sea_ice "
                   "and sea_ice-2 hold the same notebook: Home › Update "
                   "compares the slides with the tab sea_ice only"]
    # ...and a closed tab keeps the cells it was put back with (nbGone)
    assert "nbGone[stem]=nbPrintOf(sh);" in lift_fn(app, "closeNotebook")


def test_a_sleeping_tabs_figures_are_not_counted_as_compared():
    """updSeen must not send a figure whose tab is unloaded to cmp++, or
    Update says "Every figure on the presentation already matches its
    source" with nothing on the page to compare. In the web build a link's
    tab is not read again (reloadTab declines 'notapp') and so stays
    asleep."""
    deck = assets.deck_js()
    got = _run(deck, ["splitRef", "nsKey", "updFileOf", "nbTabOf",
                      "updSeen"], """(()=>{
      globalThis.updFrom={};
      globalThis.normRef=function(r){return r;};
      globalThis.provRefs=function(a){return a.ref?[a.ref]:[];};
      globalThis.ITEMS={'a::c1':{},'a::c2':{}};
      globalThis.pres={slides:[{annots:[{ref:'a::c1'},{ref:'a::c2'},
        {ref:'b::c1'},{ref:'b::c2'},{ref:'b::c3'}]}]};
      globalThis.APP={mode:'web',shells:{a:{},b:{asleep:true}},
        nbFileName:function(s){return s+'.ipynb';}};
      return updSeen(-1,['a','b'],{},[]);})()""")
    assert got == {"closed": [], "compared": 2, "cmp": 2, "gone": [],
                   "sleeping": [{"stem": "b", "n": 3}]}
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 2, "cmp": 2,
                 "sleeping": [{"stem": "b", "n": 3}]})
    assert got == ("The 2 figures on the presentation that were compared "
                   "already match their sources. The tab b is unloaded, so "
                   "3 figures were not compared: open the tab b, then "
                   "Update")
    got = _says({"n": 0, "tried": 0, "bad": [], "compared": 1, "cmp": 0,
                 "sleeping": [{"stem": "sea_ice", "n": 1}]})
    assert got == ("No figure on the presentation was compared with its "
                   "notebook. The tab sea_ice is unloaded, so one figure "
                   "was not compared: open the tab sea_ice, then Update")
    assert "Every" not in got
    assert "o.cmp=seen.cmp;o.sleeping=seen.sleeping;" in lift_fn(
        deck, "resyncAllFigures")


def test_the_review_says_what_its_right_column_is_from_one_map():
    """The line under the review's title must not say "the source now is on
    the right" above a column captioned "As Junoview last read
    sea_ice.ipynb"."""
    deck = assets.deck_js()
    got = _calls(deck, ["figReviewNote"], "figReviewNote",
                 [[["sea_ice"], {}],
                  [["sea_ice", "sea_ice"], {"sea_ice": "sea_ice.ipynb"}],
                  [["a", "b"], {"b": "b.ipynb"}],
                  [["a", "b"], {"a": "a.ipynb", "b": "b.ipynb"}]])
    assert got[0] == ("Saved in the deck is on the left; the source now is "
                      "on the right. Position, size and crop stay unchanged.")
    assert got[1] == ("Saved in the deck is on the left; on the right, the "
                      "notebook as Junoview last read sea_ice.ipynb. "
                      "Position, size and crop stay unchanged.")
    assert got[2] == ("Saved in the deck is on the left; on the right, the "
                      "source now, or for b.ipynb, the notebook as Junoview "
                      "last read the file. Position, size and crop stay "
                      "unchanged.")
    assert got[3].startswith("Saved in the deck is on the left; on the "
                             "right, the notebook as Junoview last read "
                             "a.ipynb and b.ipynb.")
    review = lift_fn(deck, "reviewFigureUpdates")
    # built from the same map as the captions, after it is filled
    assert review.index("if(t&&unread[t]) stale[t]=unread[t];") \
        < review.index("intro.textContent=figReviewNote(")
    assert "the source now '\n        +'is on the right" not in review


def test_both_doors_say_an_update_from_an_unread_source_one_way():
    """Home › Update and the Check pane's Source freshness say an update
    from an unread source in one way: not "1 figure (from the copy last
    read) updated on the presentation" in one and "2 figures updated from
    the copy last read ... unchanged" with a "Put them back" button in the
    other. In the desktop app the toast names the file, as the review above
    it does, not the tab's key."""
    web = {"n": 1, "tried": 1, "bad": ["sea_ice"], "compared": 1, "cmp": 0,
           "old": 1, "badAt": [{"stem": "sea_ice", "file": "sea_ice.ipynb",
                                "local": True}]}
    assert _says(web) == (
        "Could not read 1 source: sea_ice.ipynb. 1 figure updated on the "
        "presentation from sea_ice.ipynb as Junoview last read the file. "
        "Press Info › Reload in the tab sea_ice to read sea_ice.ipynb "
        "again, then Update")
    # some of the figures from it, and pictures beside them
    got = _says({**web, "n": 3, "old": 1, "cmp": 2})
    assert got.startswith("Could not read 1 source: sea_ice.ipynb. 3 figures "
                          "updated on the presentation, 1 of the 3 figures "
                          "from sea_ice.ipynb as Junoview last read the "
                          "file.")
    got = _says(web, {"ok": 2, "lost": []})
    assert got.startswith("Could not read 1 source: sea_ice.ipynb. 1 figure "
                          "and 2 pictures updated on the presentation, the "
                          "figure from sea_ice.ipynb as Junoview last read "
                          "the file.")
    for s in (_says(web), got):
        assert "copy last read" not in s and "(from" not in s
    # the desktop app: its failed source by the file the review names, and
    # no Reload sentence (its tabs read from their paths)
    app_f = {"n": 0, "tried": 1, "bad": ["sea_ice"], "compared": 1,
             "cmp": 0, "cancelled": True,
             "badAt": [{"stem": "sea_ice", "file": "sea_ice.ipynb",
                        "local": False}]}
    assert _says(app_f) == ("Could not read 1 source: sea_ice.ipynb. Kept "
                            "the current figure copies")
    deck = assets.deck_js()
    resync = lift_fn(deck, "resyncAllFigures")
    # the Check pane's door: the same builder whenever a source was not
    # read (or there is more to say), on accepting and on Keep current
    assert ("var said1=(bad.length||tail)?updSays(r1,null,'the "
            "presentation')\n        :resyncMsg(reread,badNames,n,"
            "list.length);") in resync
    assert "toastUndo(said1,\n            'Put the old figures back'," \
        in resync
    assert "toast(bad.length?updSays(rc,null,'the presentation')" in resync
    assert "var badNames=badAt.map(function(x){return x.file||x.stem;});" \
        in resync
    assert "Put them back'" not in deck
    assert "'the copy last read'" not in deck
    assert "' (from the copy last read)'" not in deck


def test_source_freshness_says_not_read_after_a_failed_read():
    """The Check pane's Source freshness must not count only the figures
    found out of date, or it reads "clear" right after Update says "Could
    not read 1 source: sea_ice.ipynb. No figure ... was compared"."""
    deck = assets.deck_js()
    got = _run(deck, ["splitRef", "nbTabOf", "updUnreadNames"], """(()=>{
      globalThis.updFrom={};
      globalThis.updUnread={sea_ice:'sea_ice.ipynb',gone:'gone.ipynb'};
      globalThis.refSourceStems=function(){return ['sea_ice','b'];};
      globalThis.APP={shells:{}};
      return updUnreadNames();})()""")
    assert got == ["sea_ice.ipynb"]
    resync = lift_fn(deck, "resyncAllFigures")
    assert ("res.forEach(function(r){if(r&&r.ok) delete updUnread[r.stem];});"
            in resync)
    assert ("badAt.forEach(function(x){updUnread[x.stem]=x.file||x.stem;});"
            in resync)
    # the pane, when open, is drawn again after either door's run
    assert "updFromClear();\n      updPaneAgain();\n      return r;" in resync
    pane = lift_fn(deck, "renderReviewPane")
    assert ("unread.length?'not read':asleep.length?'not compared':'');"
            in pane)
    assert "ct.textContent=count?String(count):(none||'clear');" in pane
    assert "total+=count||(none?1:0);" in pane
    # a tab read again (Info › Reload, a re-run put in it) clears it
    assert ("if(typeof updUnread!=='undefined') delete "
            "updUnread[e.detail.stem];") in deck


# ---- Figure titles and held choices ----

def test_a_refreshed_figure_keeps_the_title_of_the_notebook_it_came_from():
    """noteSource must take a figure's title (and file and path) from the
    tab the figure is read from, not the tab with the figure's key.
    Yesterday's "sea_ice-2" figure is answered by the tab sea_ice today
    (the colleague's notebook is in the tab sea_ice-2, notOf). Accepting
    its update, taken from the tab sea_ice, must not write the colleague's
    title onto the figure, or nbSlidesPrint would send the key back to the
    colleague's tab."""
    names = RULE + ["nbAlike", "nbFitOf", "nbPrintOf", "nbTabsOf",
                    "nbNewestOf", "nbHintOf", "nbSeenOf", "splitRef",
                    "nbFileHint", "nbSlidesPrint", "nbTabOf", "noteSource"]
    got = _run(_both(), names, """(()=>{
      var mine={local:{name:'sea_ice.ipynb'},data:{title:'Sea ice extent',
        items:[{anchor:'cell:intro'},{anchor:'cell:extent'}]}};
      var theirs={local:{name:'sea_ice.ipynb'},notOf:'sea_ice',
        data:{title:'Glacier mass balance',
          items:[{anchor:'cell:g1'},{anchor:'cell:g2'}]}};
      globalThis.updFrom={};globalThis.filmGen=1;globalThis.nbFileMemo=null;
      globalThis.normRef=function(r){return r;};
      globalThis.provRef=function(a){return a.ref;};
      globalThis.flipFrames=function(a){return a.frames||[];};
      globalThis.nbPathFor=function(){return null;};
      globalThis.APP={mode:'web',shells:{sea_ice:mine,'sea_ice-2':theirs},
        order:['sea_ice','sea_ice-2']};
      APP.nbFileHint=nbFileHint;APP.nbSlidesPrint=nbSlidesPrint;
      APP.nbNewest=function(st,disk){
        return nbNewestOf(st,APP.shells,APP.order,{},{},disk,nbHintOf(st),
          nbSeenOf(st));};
      function edited(){filmGen++;}
      var out=[];
      // yesterday's figure, its update accepted (resyncFigure: force)
      var ys={k:'cell',ref:'sea_ice-2::cell:extent',nbfile:'sea_ice.ipynb',
        nbtitle:'Sea ice extent'};
      globalThis.pres={slides:[{annots:[ys]}]};
      out.push(nbTabOf('sea_ice-2'));
      noteSource(ys,1);edited();
      out.push(ys.nbtitle,nbTabOf('sea_ice-2'));
      // a figure placed by an older version (no title kept), noted again
      // (embedIfAbsent): the title of the tab that answers for it
      var old={k:'cell',ref:'sea_ice-2::cell:extent',nbfile:'sea_ice.ipynb'};
      pres={slides:[{annots:[old]}]};edited();
      noteSource(old);edited();
      out.push(old.nbtitle,nbTabOf('sea_ice-2'));
      // the colleague's own figure under the key: the colleague's title
      var th={k:'cell',ref:'sea_ice-2::cell:g1'};
      pres={slides:[{annots:[th]}]};edited();
      noteSource(th);edited();
      out.push(th.nbtitle,th.nbfile,nbTabOf('sea_ice-2'));
      noteSource(th,1);edited();
      out.push(th.nbtitle,nbTabOf('sea_ice-2'));
      // the desktop app: nothing is taken from a tab (paths answer)
      APP.mode='app';
      var app={k:'cell',ref:'sea_ice::cell:extent'};
      noteSource(app,1);
      out.push(app.nbtitle||null);
      return out;})()""")
    assert got == ["sea_ice", "Sea ice extent", "sea_ice",
                   "Sea ice extent", "sea_ice",
                   "Glacier mass balance", "sea_ice.ipynb", "sea_ice-2",
                   "Glacier mass balance", "sea_ice-2", None]
    put = lift_fn(assets.deck_js(), "noteSource")
    assert "var from=(force||(own&&own.notOf))?tab:key;" in put
    assert "var sh=from&&APP.mode==='web'&&APP.shells&&APP.shells[from];" \
        in put


def test_a_choice_update_could_not_read_is_kept_by_every_door():
    """Update ranks the slides' own tab sea_ice first by the disk's times
    but cannot read it. Once the run ends, the badge, Source freshness's
    count and a figure's own Refresh must not rank without those times and
    compare the figures with sea_ice-2, the tab Update had ranked older.
    The choice is held until the tab is read."""
    got = _run(_both(), UPD, """(()=>{
      var shells={sea_ice:{local:{name:'sea_ice.ipynb',mod:100},openedAt:1},
        'sea_ice-2':{local:{name:'sea_ice.ipynb',mod:200},openedAt:2,
          copyOf:'sea_ice'}};
      globalThis.updFrom={};globalThis.updUsed=[];globalThis.updHeld={};
      globalThis.updUnread={};
      globalThis.cardElMemo={clear:function(){}};
      globalThis.APP={mode:'web',shells:shells,order:['sea_ice','sea_ice-2'],
        nbNewest:function(st,disk){
          return nbNewestOf(st,shells,this.order,{},{},disk,'');},
        nbFileName:function(){return 'sea_ice.ipynb';}};
      var out=[];
      // Update: the disk's times rank sea_ice first, and its read fails
      var used=updFromSet(['sea_ice'],{},{sea_ice:300},true);
      updUnread.sea_ice='sea_ice.ipynb';
      updHold(['sea_ice'],['sea_ice'],used);
      updFromClear();
      // the badge and Source freshness (nbTabOf), after the run
      out.push(nbTabOf('sea_ice'));
      // a figure's own Refresh: the same tab, and what Update said of it
      var one=updFromSet(['sea_ice']);
      out.push(updFrom.sea_ice,one.map(function(u){return u.to+' '+u.why;}));
      updFromClear();
      // the next Update ranks the tabs again
      updFromSet(['sea_ice'],{},{},true);
      out.push(updFrom.sea_ice);
      updFromClear();
      // the tab read again (Info › Reload): the tabs ranked again
      delete updUnread.sea_ice;
      out.push(nbTabOf('sea_ice'));
      // a run whose read succeeded holds nothing
      updUnread.sea_ice='sea_ice.ipynb';
      used=updFromSet(['sea_ice'],{},{sea_ice:300},true);
      updHold(['sea_ice'],[],used);updFromClear();
      out.push(nbTabOf('sea_ice'),Object.keys(updHeld));
      return out;})()""")
    assert got == ["sea_ice", "sea_ice", ["sea_ice saved"], "sea_ice-2",
                   "sea_ice-2", "sea_ice-2", []]
    deck = assets.deck_js()
    resync = lift_fn(deck, "resyncAllFigures")
    assert "used=updFromSet(stems,sourcePaths,dt,true);" in resync
    assert "updHold(stems,bad,used);" in resync
    tab = lift_fn(deck, "nbTabOf")
    assert ("if(h&&APP.shells[h.to]&&typeof updUnread!=='undefined'"
            "&&updUnread[h.to])") in tab
    assert "if(updHeld[s]&&updHeld[s].to===e.detail.stem) delete " \
        "updHeld[s];" in deck


def _one(*rs):
    deck = assets.deck_js()
    return _run(deck, ["updWhy", "updWhyShort", "updAsReadAll", "updNote",
                       "updFileOf", "figAsleepSays", "figOneSays"],
                "(()=>{globalThis.APP={mode:'web',shells:{sea_ice:{}},"
                "nbFileName:function(s){return s==='gone'?'gone.ipynb':'';}};"
                f"return {json.dumps(list(rs))}.map(figOneSays);}})()")


def test_a_figures_own_doors_say_an_update_as_update_says_it():
    """A figure's Refresh in the Images panel and Take in the provenance pane
    use one message builder, with the same wording as Home > Update."""
    x = {"stem": "sea_ice", "file": "sea_ice.ipynb", "local": True}
    used = [{"from": "sea_ice", "to": "sea_ice-2", "of": 2, "why": "saved",
             "file": "sea_ice.ipynb"}]
    got = _one({"n": 1, "unread": x, "tab": "sea_ice"},
               {"n": 1, "tab": "sea_ice"},
               {"n": 0, "same": True, "unread": x, "tab": "sea_ice"},
               {"n": 0, "asleep": "sea_ice", "tab": "sea_ice"},
               {"n": 0, "missing": True, "tab": "sea_ice"},
               {"n": 0, "missing": True, "tab": "gone"},
               {"n": 1, "tab": "sea_ice-2", "used": used},
               {"n": 1, "chart": True, "tab": "sea_ice"},
               {"n": 0, "cancelled": True},
               {"n": 1, "unread": {**x, "local": False}, "tab": "sea_ice"},
               {"n": 0, "same": True, "unread": x, "tab": "sea_ice",
                "used": [{**used[0], "to": "sea_ice"}]})
    assert got[0] == ("Updated from sea_ice.ipynb as Junoview last read the "
                      "file — position, size and crop unchanged. Press Info "
                      "› Reload in the tab sea_ice to read sea_ice.ipynb "
                      "again, then Update")
    assert got[1] == ("Updated from the notebook — position, size and crop "
                      "unchanged")
    assert got[2] == ("This figure matches sea_ice.ipynb as Junoview last "
                      "read the file. Press Info › Reload in the tab sea_ice "
                      "to read sea_ice.ipynb again, then Update")
    # an unloaded tab is not "not open"
    assert got[3] == ("The tab sea_ice is unloaded, so the figure was not "
                      "compared: open the tab sea_ice, then Update")
    assert got[4] == ("One figure names a cell the tab sea_ice no longer "
                      "has, so that figure keeps its saved copy")
    assert got[5] == ("The notebook gone.ipynb is not open: open gone.ipynb, "
                      "then Update")
    assert got[6] == ("Updated from the notebook — position, size and crop "
                      "unchanged. Compared with the tab sea_ice-2, the newest "
                      "of the 2 tabs of sea_ice.ipynb")
    assert got[7] == "Re-read the chart data from the notebook"
    assert got[8] == "Kept the current figure"
    # the desktop app: the file named, no Reload sentence
    assert got[9] == ("Updated from sea_ice.ipynb as Junoview last read the "
                      "file — position, size and crop unchanged")
    # the tab Update chose and could not read: never "the newest" of it
    assert got[10] == got[2]
    for s in got:
        assert "Re-read from" not in s and "Source now" not in s
    deck = assets.deck_js()
    one = lift_fn(deck, "reviewOneFigure")
    # the review is told the source was not read: its caption and its line
    assert "return reviewFigureUpdates([p],unread).then(function(ok){" in one
    assert "var x=tab&&updUnread[tab]?{stem:tab,file:updUnread[tab]," in one
    assert "if(pv&&pv.asleep) return Promise.resolve(fin({n:0,asleep:" \
        "pv.asleep}));" in one
    # both paths go through one builder, with the way back named
    assert "      figOneDone(got,a2,r.ref,imgPaneRefresh);" in deck
    assert "          figOneDone(r,a,null,renderProvPane);" in deck
    done = lift_fn(deck, "figOneDone")
    assert "toastUndo(msg,'Put the old figure back',function(){" in done
    assert "toastUndo('Re-read from the notebook" not in deck
    assert "'Put it back'" not in assets.load("js/deck/45-images.js")
    assert "Notebook not open \\u2014 showing the saved copy" not in deck


def test_an_unloaded_tab_is_said_unloaded_at_every_door():
    """Update, the Check pane's Source freshness, the provenance pane and the
    Images panel's Refresh all say the same thing about an unloaded tab."""
    deck = assets.deck_js()
    got = _run(deck, ["splitRef", "nsKey", "nbTabOf", "provOf", "provState",
                      "updFileOf", "updSeen", "updAsleep"], """(()=>{
      globalThis.updFrom={};
      globalThis.ITEMS={'b::c1':{},'a::c1':{}};
      globalThis.embFor=function(){return {html:'<i>x</i>'};};
      globalThis.resolveRef=function(){return null;};
      globalThis.provRef=function(a){return a.ref;};
      globalThis.provRefs=function(a){return a.ref?[a.ref]:[];};
      globalThis.normRef=function(r){return r;};
      globalThis.liveCardHtml=function(){return '';};
      globalThis.APP={mode:'web',order:['a','b'],shells:{a:{},b:{asleep:true}},
        nbFileName:function(s){return s+'.ipynb';}};
      globalThis.pres={slides:[{annots:[{ref:'b::c1'},{ref:'b::c2'},
        {ref:'a::c1'}]}]};
      return [provState(provOf({k:'cell',ref:'b::c1'})),
        provState(provOf({k:'cell',ref:'a::c1'})),updAsleep()];})()""")
    assert got == ["asleep", "nolive", [{"stem": "b", "n": 2}]]
    pane = lift_fn(deck, "renderReviewPane")
    assert "var asleep=(typeof updAsleep==='function')?updAsleep():[];" in pane
    assert ("unread.length?'not read':asleep.length?'not compared':'');"
            in pane)
    assert "+(asleep.length===1?' is':' are')+' unloaded';" in pane
    prov = lift_fn(deck, "renderProvPane")
    assert "figAsleepSays(p.asleep)+'. This is the copy saved with the " \
        "deck.']," in prov


def test_putting_figures_back_draws_the_check_pane_again():
    """After "Put the old figures back", the open Check pane redraws and
    shows the count beside Source freshness for the figure that is stale
    again."""
    deck = assets.deck_js()
    back = lift_fn(deck, "figsPutBack")
    assert back.index("var back=embRestore(touched);") \
        < back.index("updPaneAgain();")
    assert "function(){figsPutBack(touched);}," in lift_fn(
        deck, "resyncAllFigures")
    done = lift_fn(deck, "figOneDone")
    assert "updPaneAgain();" in done[done.index("function again(){"):]


def test_a_frame_another_tab_answers_is_not_called_a_saved_copy():
    """A frame whose key no tab has, but which the notebook's tab answers
    through nbTabOf, is not called a saved copy. The chip and the warning
    before printing ask cardEl (through nbTabOf), not the kept copy's
    item."""
    deck = assets.deck_js()
    # said in Object info, never a chip on the frame
    chip = "if(it.emb&&editing&&!cardEl(a.ref)) c.classList.add('an-embedded');"
    assert chip in deck
    assert "else if(itc.emb&&!cardEl(a.ref))" in deck


def test_the_wording_left_two_ways_is_one():
    """Checks three wordings: the toast for another notebook with the same
    file name names what told them apart and does not claim anything about
    slides made from the new tab; Home > Update offers a way back after Use
    new version, as the Check pane does; and "as Junoview last read" is the
    only phrase used."""
    app = _app()
    got = _calls(app, ["nbWhySays", "copySays"], "copySays",
                 [["sea_ice.ipynb", "sea_ice-2", "sea_ice", False, None,
                   "other cells"],
                  ["sea_ice.ipynb", "sea_ice-2", "sea_ice", False, None,
                   "another title"]])
    assert got[0] == ("sea_ice.ipynb is open in the new tab sea_ice-2. The "
                      "notebook in the tab sea_ice-2 is not the notebook in "
                      "the tab sea_ice (other cells), so Home › Update never "
                      "compares figures made from the tab sea_ice with the "
                      "tab sea_ice-2")
    assert "(another title)" in got[1]
    assert "so Home › Update keeps '" not in app
    got = _calls(app, ["nbUnlikeSays"], "nbUnlikeSays",
                 [[{"title": "Sea ice extent", "anchors": ["a"]},
                   {"title": "sea ice extent ", "anchors": ["b"]}],
                  [{"title": "Sea ice extent"}, {"title": "Glaciers"}]])
    assert got == ["other cells", "another title"]
    link = lift_fn(app, "nbLink")
    assert "same?'':nbUnlikeSays(po,pp)),null,null,9000);" in link
    deck = assets.deck_js()
    upd = lift_fn(deck, "updateFromSources")
    assert "toastUndo(msg,'Put the old figures back',function(){" in upd
    assert "figsPutBack(f.touched);},ms?12000:9000);" in upd
    assert "o.touched" not in upd and "touched:touched" in lift_fn(
        deck, "resyncAllFigures")
    assert "this browser last read" not in deck
