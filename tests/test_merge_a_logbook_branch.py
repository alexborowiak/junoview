"""Merging a logbook from a git branch: the sums, and what git is asked.

The page merges a paragraph at a time, three ways (``lbMerge3`` over the
slide merge's ``mgDiff3``), and the logbook's other keys key by key
(``lbMergeKeys``): those run here with node. The server reads the project
file where the two branches parted and on the branch
(``vcs._git_logbook_sides``): that runs against a small repository made in
a temporary folder.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var, run_json
from junoview import assets
from junoview.notebook.deck_schema import DECK_KEYS
from junoview.server import vcs

NAMES = ("mgHas", "mgLcs", "mgDiff3", "mgSame", "lbMerge3", "lbMergeKeys",
         "lbMergeNamed", "mfStrings", "mfSet",
         "lbMergeList", "lbMergeLine", "lbMergeLists", "lbMergeCut")


def run(body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text("\n".join(lift_fn(src, n) for n in NAMES)
                     + "\nconsole.log(JSON.stringify((function(){" + body
                     + "})()));\n", encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads([ln for ln in r.stdout.splitlines()
                       if ln[:1] in "[{\""][-1])


def test_paragraphs_merge_three_ways():
    got = run(r"""
      /* the merged lines, a conflict's two versions marked - and + */
      function say(o,a,b){
        var r=lbMerge3(o,a,b);
        return [r.out.map(function(e){
          var v=(e.s==='a'?a:b)[e.i];
          return e.c==='a'?'-'+v:e.c==='b'?'+'+v:v;}),r.n];
      }
      var o=['one','two','three','four'];
      return [
        /* changed on one side: that side */
        say(o,['ONE','two','three','four'],['one','two','three','FOUR']),
        /* changed alike on both: once */
        say(o,['one','TWO','three','four'],['one','TWO','three','four']),
        /* changed differently: both, this side's first */
        say(o,['one','TWO','three','four'],['one','2','three','four']),
        /* added on the branch, deleted here */
        say(o,['one','three','four'],['one','two','three','four','five']),
        /* nothing in common: what differs is a conflict */
        say(null,['one','two'],['one','deux']),
        /* nothing changed on the branch */
        say(o,['one','two','3','four'],o),
        /* one paragraph changed here and the next one there: both stay */
        say(o,['one','TWO','three','four'],['one','two','3','four'])];
    """)
    assert got[0] == [["ONE", "two", "three", "FOUR"], 0]
    assert got[1] == [["one", "TWO", "three", "four"], 0]
    assert got[2] == [["one", "-TWO", "+2", "three", "four"], 1]
    assert got[3] == [["one", "three", "four", "five"], 0]
    assert got[4] == [["one", "-two", "+deux"], 1]
    assert got[5] == [["one", "two", "3", "four"], 0]
    assert got[6] == [["one", "TWO", "3", "four"], 0]


def test_sections_divided_differently_merge_as_one_list():
    """a section's start is an entry of the list: words beside one do not
    clash with it, and it stays where it was among them"""
    got = run(r"""
      globalThis.mgParaLine=function(p){return p.h;};
      globalThis.secId=function(){return 'new';};
      function run(o,a,b){
        function list(p,q,r){
          var k=p.map(function(s){return s[0];});
          return lbMergeList(k,function(id){
            return [q,r].some(function(x){return x.some(function(s){
              return s[0]===id;});});},
            function(id){return p.filter(function(s){return s[0]===id;})[0][1]
              .map(function(h){return {h:h};});});
        }
        var r=lbMergeLists(list(o,a,b),list(a,o,b),list(b,o,a));
        return [lbMergeCut(r.out.map(function(e){
          return e.p.sec!=null?e.p:{h:(e.c==='a'?'-':e.c==='b'?'+':'')+e.p.h};
        }),a[0][0]).map(function(s){
          return [s.id].concat(s.ps.map(function(p){return p.h;}));}),r.n];
      }
      var one=[['',['1','2','3','4']]],cut=[['x',['1','2']],['y',['3','4']]],
        abc=[['a',['A','a']],['b',['B']],['c',['C']]];
      return [
        /* divided there, changed here */
        run(one,[['',['1','2','3!','4']]],cut),
        /* divided here, changed there on both sides of the break */
        run(one,cut,[['',['1','2!','3!','4']]]),
        /* both, at one place */
        run(one,cut,[['p',['1','2']],['q',['3','4']]]),
        /* the first section gone there; a middle one gone here */
        run(abc,abc,abc.slice(1)),
        run(abc,[abc[0],abc[2]],[['a',['A!','a']],abc[1],abc[2]]),
        /* changed on both beside a break of one side's */
        run(one,[['',['1','2','3!','4']]],[['x',['1','2']],['y',['3?','4']]])];
    """)
    assert got[0] == [[["", "1", "2"], ["y", "3!", "4"]], 0]
    assert got[1] == [[["x", "1", "2!"], ["y", "3!", "4"]], 0]
    assert got[2] == [[["x", "1", "2"], ["y", "3", "4"]], 0]
    assert got[3] == [[["b", "B"], ["c", "C"]], 0]
    assert got[4] == [[["a", "A!", "a"], ["c", "C"]], 0]
    assert got[5] == [[["", "1", "2"], ["y", "-3!", "+3?", "4"]], 1]


def test_other_keys_merge_key_by_key():
    got = run(r"""
      var o={a:1,b:{x:1,y:2},gone:1,both:1};
      var here={a:1,b:{x:1,y:3},gone:1,both:2,mine:1};
      var there={a:5,b:{x:9,y:2,z:1},both:3,theirs:1};
      return [lbMergeKeys(o,here,there),
        /* nothing in common: what only one side has comes in */
        lbMergeKeys(null,{a:1,c:{p:1}},{a:2,b:1,c:{q:1}}),
        /* a list is one value, not merged inside */
        lbMergeKeys({l:[1]},{l:[1,2]},{l:[1,3]})];
    """)
    assert got[0] == {"a": 5, "b": {"x": 9, "y": 3, "z": 1}, "both": 2,
                      "mine": 1, "theirs": 1}
    assert got[1] == {"a": 1, "c": {"p": 1, "q": 1}, "b": 1}
    assert got[2] == {"l": [1, 2]}


def test_lists_merge_by_the_names_in_them():
    """named values, styles and scripts are lists of things with a name:
    what each side did to one of them stays, as with a map"""
    got = run(r"""
      var N={n:'N',v:'12'},S={n:'site',v:'Hobart'};
      function vals(o,a,b){
        return lbMergeKeys(o&&{v:o},{v:a},{v:b}).v;}
      return [
        /* one changed on each side, and one new on each */
        vals([N,S],[{n:'N',v:'13'},S,{n:'mine',v:'1'}],
          [N,{n:'site',v:'Perth'},{n:'theirs',v:'2'}]),
        /* taken away there, and here */
        vals([N,S],[N,S,{n:'x',v:'1'}],[S]),
        vals([N,S],[S],[N,S,{n:'x',v:'1'}]),
        /* the same one changed on both: this side's */
        vals([N],[{n:'N',v:'13'}],[{n:'N',v:'14'}]),
        /* by id, with nothing in common to go by */
        vals(null,[{id:'s1',t:'a'}],[{id:'s2',t:'b'}]),
        /* words: what either added, less what either took away */
        vals(['a','b'],['a','b','c'],['b','d']),
        /* a brand kit is one thing */
        lbMergeKeys({kit:{a:1,b:1}},{kit:{a:2,b:1}},{kit:{a:1,b:2}}).kit];
    """)
    def say(rows):
        return " ".join(f"{r['n']}={r['v']}" for r in rows)

    assert say(got[0]) == "N=13 site=Perth mine=1 theirs=2"
    assert say(got[1]) == "site=Hobart x=1" == say(got[2])
    assert say(got[3]) == "N=13"
    assert [r["id"] for r in got[4]] == ["s1", "s2"]
    assert got[5] == ["b", "c", "d"]
    assert got[6] == {"a": 2, "b": 1}


#: The keys of a file that a merge does not take key by key, and why not.
OTHERWISE = {
    "flow": "its words, a paragraph at a time", "flows": "its words",
    "slides": "what is on its pages, by its own ids",
    "emb": "the figures come in as the branch's file is read",
    "media": "the clips come in as the branch's file is read",
    "pageBg": "read as the theme's page colour",
    "name": "this file's own", "kind": "this file's own",
    "folder": "where this one is filed", "group": "what this one opens beside",
    "cbDir": "the folder on this computer that its code reads",
    **dict.fromkeys(
        ("cards", "labels", "nboard", "nviews", "ntbl", "ntypes"),
        "a notes page's"),
    **dict.fromkeys(("sbl", "sbv"), "a starboard's"),
    **dict.fromkeys(("items", "layout", "play"), "a collection's"),
    **dict.fromkeys(("nb", "filters", "style", "view"), "a saved view's"),
    **dict.fromkeys(
        ("animRule", "auto", "cropMarks", "cuts", "hideTrace", "layouts",
         "lecs", "showNums", "slot", "talkMins", "tapzoom", "col", "ownName",
         "pzMark", "xfer"), "a presentation's"),
}


def test_every_setting_of_a_logbook_merges_or_has_a_reason():
    """a setting the format gains comes in from a branch too, or says here
    why it stays"""
    merged = run_json(lift_var(assets.deck_js(), "LB_MERGE_KEYS")
                      + "console.log(JSON.stringify(LB_MERGE_KEYS));")
    assert len(merged) == len(set(merged))
    assert not set(merged) & set(OTHERWISE)
    assert set(merged) | set(OTHERWISE) == set(DECK_KEYS)


def test_the_door_and_the_part():
    parts = assets.DECK_PARTS
    assert parts[parts.index("57q4-logbook-focus") + 1] == "57q5-logbook-merge"
    html = assets.deck_html()
    assert 'id="lb-merge"' in html
    assert "lbMergeBoot();" in assets.load("js/deck/99-boot.js")
    js = assets.load("js/deck/57q5-logbook-merge.js")
    # the web build has no git: the door says so
    assert "needs the Junoview app" in js
    # a conflict is settled by Accept and Reject: tracked-change marks
    assert "lbTrkStamp(kind)" in js and "lbMark(tag)" in js
    assert "changed on both: pick one with Accept or Reject" in js


def _git_ok() -> bool:
    if not shutil.which("git"):
        return False
    try:
        r = subprocess.run(["git", "--version"], capture_output=True,
                           timeout=15)
    except subprocess.TimeoutExpired:
        return False
    return r.returncode == 0


needs_git = pytest.mark.skipif(not _git_ok(),
                               reason="git is unavailable or too slow")


def _git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                       text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _project(paras: list[str]) -> str:
    return json.dumps({"presentations": [
        {"name": "lb", "kind": "logbook", "page": "a4p", "slides": [],
         "flow": {"k": "text", "text": "\n".join(paras),
                  "html": "".join(f"<p>{p}</p>" for p in paras)}},
        {"name": "talk", "slides": []}], "open": [], "recent": []},
        indent=1)


@needs_git
def test_the_branch_and_where_it_parted_are_read(tmp_path):
    root = tmp_path
    _git(root, "init", "-q")
    _git(root, "config", "user.name", "Merge Test")
    _git(root, "config", "user.email", "merge@test.invalid")
    f = root / "junoview_project.json"
    f.write_text(_project(["One.", "Two.", "Three."]), encoding="utf-8")
    _git(root, "add", f.name)
    _git(root, "commit", "-q", "-m", "base")
    here = _git(root, "symbolic-ref", "--short", "HEAD")
    _git(root, "checkout", "-q", "-b", "draft")
    f.write_text(_project(["One.", "Two, changed there.", "Three."]),
                 encoding="utf-8")
    _git(root, "commit", "-q", "-am", "there")
    _git(root, "checkout", "-q", here)
    f.write_text(_project(["One, changed here.", "Two.", "Three."]),
                 encoding="utf-8")
    _git(root, "commit", "-q", "-am", "here")
    vcs._REPOS.clear()

    br = vcs._git_branches(f)
    assert br["repo"] is True and br["branch"] == here
    assert br["branches"] == ["draft"]          # never the one checked out

    got = vcs._git_logbook_sides(f, "lb", "draft")
    assert got["branch"] == "draft"
    assert got["base"]["flow"]["text"] == "One.\nTwo.\nThree."
    assert got["theirs"]["flow"]["text"] == "One.\nTwo, changed there.\nThree."
    # a name the branch does not hold, and a branch that is not there
    assert vcs._git_logbook_sides(f, "nope", "draft")["theirs"] is None
    with pytest.raises(ValueError):
        vcs._git_logbook_sides(f, "lb", "--output=x")
    with pytest.raises(ValueError):
        vcs._git_logbook_sides(f, "lb", here)
    # nothing was written: the work tree is as it was committed
    assert _git(root, "status", "--porcelain") == ""


@needs_git
def test_outside_a_repository_there_is_nothing_to_merge(tmp_path):
    vcs._REPOS.clear()
    f = tmp_path / "junoview_project.json"
    f.write_text(_project(["One."]), encoding="utf-8")
    assert vcs._git_branches(f) == {"repo": False}
