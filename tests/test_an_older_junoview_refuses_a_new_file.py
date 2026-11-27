"""A Junoview from before form 2 refuses a file written in form 2.

Form 2 (``"junoview": 2``) writes each picture once. An older build knows
nothing of it, and would open such a file without a word, put the names the
file writes in place of the pictures on the slides, and its autosave would
write the file back with the names in it, losing every picture from the file
and from the versions the file carries. That build is what junoview.com
serves until the site is rebuilt, and what a browser's service worker goes on
serving after.

So form 2 is written so that the older build finds nothing in the file it can
read, on every route in:

* the page's data block has an id of its own (``junoview-data-2``), and the
  older reader matches the old tag to the letter: File > Open, a dropped
  file, the file remembered at boot and a project folder's files stop at "no
  Junoview data in that HTML file";
* the presentations are under ``decks``, a key the older importer does not
  know: the text alone (a bare ``.junoview``, what a saved file's Open in
  Junoview hands over) "does not look like a saved deck".

With *Write each picture once* off the file is form 1 under the old id,
which every Junoview reads.

The older build is run here, not just described. Its reader and its
importer's test are kept below to the letter (commit ``e341b01d``), so the
refusal is proved wherever the suite runs. Where this repository's history is
at hand the copies are held to that commit, and the commit's own functions
and its own Python package are run against what this build writes. The same
commit is driven in a browser, and the disk looked at, by the test file of
this name that ends ``_in_a_browser``.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook import deck_pack

#: the last build before form 2
OLD_BUILD = "e341b01d"
ROOT = Path(__file__).resolve().parent.parent

#: that build's reader, to the letter (deck/60-saving-and-export.js)
OLD_READER = r"""function parseDeckText(txt){
    var t=String(txt||'').trim();
    if(t.charAt(0)==='<'){
      var m2=t.match(
        /<script type="application\/json" id="junoview-data">([\s\S]*?)<\/script>/);
      if(!m2) throw new Error('no Junoview data in that HTML file');
      t=m2[1];
    }
    return JSON.parse(t);
  }"""
#: ...what its importer, its boot, its hand-off and its project folders
#: take from what the reader hands back (importDeckText's own lines)
OLD_LIST = """    var list=(obj&&Array.isArray(obj.presentations))
      ?obj.presentations
      :Array.isArray(obj)?obj
      :(obj&&Array.isArray(obj.slides))?[obj]:null;"""
#: ...and its Python reader's (notebook/presentations.py, deck_api.py)
OLD_PY_BLOCK = (r'<script type="application/json" id="junoview-data">'
                r'(.*?)</script>')

N = "\x00"
PIC = "data:image/png;base64,iVBOR" + "A" * 3000
#: a presentation with one picture on two slides, and its versions
FILE = {"junoview": 1, "presentations": [
    {"name": "talk", "slides": [
        {"sid": "s0", "layout": "blank", "annots": [
            {"k": "image", "x": 60, "y": 20, "w": 20, "h": 35, "src": PIC},
            {"k": "text", "x": 8, "y": 8, "w": 50, "text": "Title"}]},
        {"sid": "s1", "layout": "blank", "annots": [
            {"k": "image", "x": 10, "y": 20, "w": 20, "h": 35,
             "src": PIC}]}]}],
    "history": {"talk": {"v": 1, "head": "va", "br": "", "versions": [
        {"e": {"id": "va", "at": 1, "n": 2}, "d": 0, "s": [1, 2]}],
        "pool": [{"name": "talk", "slides": 0},
                 {"sid": "s0", "annots": [{"k": "image",
                                           "src": N + "jvf1"}]},
                 {"sid": "s1", "annots": [{"k": "image",
                                           "src": N + "jvf1"}]}],
        "big": {"jvf1": PIC}}}}
#: a project's download: its files and then its record, in one file
BUNDLE = {"junoview": 1, "presentations": [
    dict(FILE["presentations"][0], name="Proj - talk"),
    {"name": "Proj", "kind": "binder", "slides": [], "members": [
        {"deck": "Proj - talk", "own": 1, "file": "talk.junoview.html"}]}]}

NEW_FNS = ("fszLong", "fszPacker", "deckPackText", "deckObjText",
           "deckScriptSafe", "deckBlockTag", "deckBlock")
EMIT = r"""
function emit(o){
  console.log(JSON.stringify(o).replace(/[^\x20-\x7e]/g,function(c){
    return '\\u'+('000'+c.charCodeAt(0).toString(16)).slice(-4);}));
}
"""


def _node(src: str):
    if js_engine() is None:
        pytest.skip("no JS engine")
    from test_collections import _node as run
    return run(src)


def _texts() -> dict:
    """What this build writes, by the shipped functions: for one file and
    for a project's download, each as a page and as the text alone, each
    picture once and (the switch off) in the older form."""
    return _node("\n".join(lift_fn(assets.deck_js(), n) for n in NEW_FNS)
                 + EMIT + "var O=" + json.dumps({"file": FILE,
                                                  "bundle": BUNDLE}) + r""";
var out={};
Object.keys(O).forEach(function(k){
  [true,false].forEach(function(once){
    [false,true].forEach(function(indent){
      var safe=deckObjText(O[k],{once:once,indent:indent,safe:1});
      var name=k+(once?' once':' older form')+(indent?' indented':'');
      out[name+', page']='<!doctype html>\n<html><body><main><h1>x</h1>'
        +'</main>'+deckBlock(safe)+'<script>/* saved-file.js */</'+'script>'
        +'</body></html>\n';
      /* what a saved file's Open in Junoview posts: the block's text */
      out[name+', block text']='\n'+safe+'\n';
      out[name+', bare']=deckObjText(O[k],{once:once,indent:indent});
    });
  });
});
emit(out);""")


def _python_texts() -> dict:
    """...and what the Python API writes (deck_pack, as Deck.save does)."""
    out = {}
    for k, obj in (("file", FILE), ("bundle", BUNDLE)):
        for once in (True, False):
            name = f"python {k}" + (" once" if once else " older form")
            data = deck_pack.pack(obj) if once else obj
            body = deck_pack.script_safe(deck_pack.dumps(data, once=False))
            out[name + ", page"] = (
                "<!doctype html><html><body>"
                + deck_pack.block_tag(deck_pack.is_packed(data)) + "\n"
                + body + "\n</script></body></html>\n")
            out[name + ", bare"] = deck_pack.dumps(obj, once=once) + "\n"
    return out


def _all_texts() -> dict:
    texts = _texts()
    texts.update(_python_texts())
    assert len(texts) == 2 * 2 * 2 * 3 + 2 * 2 * 2
    return texts


def _want(name: str) -> str:
    """What the older build must make of a text: read it whole (the older
    form), stop at the page (form 2 in a page), or find no presentation
    in it (form 2's text alone)."""
    if "older form" in name:
        return "reads"
    return "no data" if name.endswith(", page") else "no deck"


RUN_OLD = r"""
var out={};
Object.keys(T).forEach(function(name){
  var r={};
  try{
    var obj=parseDeckText(T[name]);
    r.list=listOf(obj);
    r.same=JSON.stringify(obj)===JSON.stringify(
      /bundle/.test(name)?WAS.bundle:WAS.file);
  }catch(e){r.threw=e.message;}
  out[name]=r;
});
emit(out);"""


def _judge(got: dict, texts: dict) -> None:
    assert set(got) == set(texts)
    for name, r in got.items():
        want = _want(name)
        if want == "reads":
            # the older form is the very object, to the older build
            assert r == {"list": 2 if "bundle" in name else 1,
                         "same": True}, name
        elif want == "no data":
            assert r == {"threw": "no Junoview data in that HTML file"}, name
        else:
            # parsed, and nothing in it that build takes for a deck: its
            # importer says "does not look like a saved deck" and stops
            assert r == {"list": -1, "same": False}, name


def test_the_older_reader_refuses_form_2_and_reads_the_older_form():
    texts = _all_texts()
    # no form 2 page holds the older block's tag anywhere -- in its data,
    # or in the script the page carries
    old_tag = '<script type="application/json" id="junoview-data">'
    for name, t in texts.items():
        if name.endswith(", page"):
            assert (old_tag in t) == ("older form" in name), name
        if "older form" not in name:
            assert '"presentations"' not in t, name
            assert re.match(r'\s*(?:<|\{\s*"junoview":\s*2,\s*"decks":)',
                            t), name
    got = _node(EMIT + "var OLD=(function(){\n  " + OLD_READER + r"""
  function listOf(obj){
""" + OLD_LIST + r"""
    return list?list.length:-1;
  }
  return {parseDeckText:parseDeckText,listOf:listOf};
})();
var parseDeckText=OLD.parseDeckText,listOf=OLD.listOf;
var T=""" + json.dumps(texts) + ",WAS=" + json.dumps(
        {"file": FILE, "bundle": BUNDLE}) + ";" + RUN_OLD)
    _judge(got, texts)


def test_the_older_python_reader_refuses_form_2_too():
    """Its regular expression for the page's block, and what it takes for
    presentations in what it parsed: never names as content."""
    old_block = re.compile(OLD_PY_BLOCK, re.S)
    for name, t in _all_texts().items():
        want = _want(name)
        page = t.lstrip().startswith("<")
        m = old_block.search(t) if page else None
        if want == "no data":
            assert page and m is None, name
            continue
        obj = json.loads(m.group(1) if page else t)
        has = isinstance(obj, dict) and (
            isinstance(obj.get("presentations"), list)
            or isinstance(obj.get("slides"), list))
        assert has == (want == "reads"), name
        if want == "reads":
            assert obj == (BUNDLE if "bundle" in name else FILE), name


# ---- the build itself, out of this repository's history -------------------

@pytest.fixture(scope="module")
def old_src(tmp_path_factory) -> Path:
    """``src`` of the last build before form 2, in a folder of its own.
    Skips where the commit is not in this checkout's history (a shallow
    clone) or there is no git."""
    git = shutil.which("git")
    if git is None:
        pytest.skip("no git")
    base = tmp_path_factory.mktemp("older")
    z = base / "src.zip"
    r = subprocess.run([git, "archive", "--format=zip", "-o", str(z),
                        OLD_BUILD, "src/junoview"], cwd=ROOT,
                       capture_output=True)
    if r.returncode != 0 or not z.is_file():
        pytest.skip(f"commit {OLD_BUILD} is not in this checkout's history")
    with zipfile.ZipFile(z) as f:
        f.extractall(base)
    return base / "src"


def _squash(s: str) -> str:
    """Without its line breaks and indentation (none of either is inside
    a string or an expression here)."""
    return re.sub(r"\s+", "", s)


def test_the_copies_above_are_the_older_builds_own_lines(old_src):
    js = (old_src / "junoview" / "assets" / "js" / "deck"
          / "60-saving-and-export.js").read_text(encoding="utf-8")
    assert _squash(lift_fn(js, "parseDeckText")) == _squash(OLD_READER)
    for fn in ("importDeckText", "importDeckTextAsk"):
        assert _squash(OLD_LIST) in _squash(lift_fn(js, fn)), fn
    # the other doors take the same two shapes from the same reader
    for fn in ("fileDeckCount", "handoffDeck", "fileRestore"):
        body = lift_fn(js, fn)
        assert "parseDeckText(" in body, fn
        assert "obj&&Array.isArray(obj.presentations)" in body, fn
    folders = (old_src / "junoview" / "assets" / "js" / "deck"
               / "57v-folders.js").read_text(encoding="utf-8")
    for fn in ("folderNamedIn", "folderFirstDeck", "folderTextIs"):
        body = lift_fn(folders, fn)
        assert "parseDeckText(" in body, fn
        assert "Array.isArray(o.presentations)" in body, fn
    py = (old_src / "junoview" / "notebook" / "presentations.py").read_text(
        encoding="utf-8")
    assert "r'" + OLD_PY_BLOCK + "'" in py
    api = (old_src / "junoview" / "notebook" / "deck_api.py").read_text(
        encoding="utf-8")
    assert 'id="junoview-data">)(.*?)(</script>)' in api
    # and that build has no reader of form 2 at all
    assert "deckUnpack" not in js and "junoview-data-2" not in js


def test_the_older_builds_own_doors_refuse_a_file_this_build_writes(old_src):
    """File > Open's importer, the count the open doors take, and the
    hand-off's reader, lifted from that commit and run."""
    texts = _all_texts()
    js = (old_src / "junoview" / "assets" / "js" / "deck"
          / "60-saving-and-export.js").read_text(encoding="utf-8")
    fns = "\n".join(lift_fn(js, n) for n in (
        "parseDeckText", "fileDeckCount", "handoffDeck", "importDeckText"))
    got = _node(EMIT + fns + r"""
var said=[];
function toast(m){said.push(m);}
/* what the importer reaches for once it HAS a deck: reaching any of
   these is the failure */
function normPres(){throw new Error('the older importer took a deck');}
var T=""" + json.dumps(texts) + r""",out={};
Object.keys(T).forEach(function(name){
  var r={count:fileDeckCount(T[name]),handoff:!!handoffDeck(T[name])};
  said=[];
  try{r.imported=importDeckText(T[name],false);}
  catch(e){r.threw=e.message;}
  r.said=said.slice();
  out[name]=r;
});
emit(out);""")
    assert set(got) == set(texts)
    for name, r in got.items():
        want = _want(name)
        if want == "reads":
            # the older form: counted, handed over, and taken as a deck
            # (a project's record counts: its `slides` is a list, empty)
            assert r["count"] == (2 if "bundle" in name else 1), name
            assert r["handoff"] is True, name
            assert r.get("threw") == "the older importer took a deck", name
            continue
        assert r["count"] == 0 and r["handoff"] is False, name
        if want == "no data":
            assert r == {"count": 0, "handoff": False, "said": [],
                         "threw": "no Junoview data in that HTML file"}, name
        else:
            assert r == {"count": 0, "handoff": False, "imported": 0,
                         "said": ["That file does not look like a saved "
                                  "deck"]}, name


OLD_PYTHON = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
from junoview.notebook.presentations import as_presentations, deck_json
from junoview.notebook.deck_api import Deck
import junoview
assert junoview.__file__.startswith(sys.argv[1]), junoview.__file__
texts = json.load(open(sys.argv[2], encoding="utf-8"))
def has_nul(v):
    if isinstance(v, str):
        return chr(0) in v
    if isinstance(v, dict):
        return any(has_nul(k) or has_nul(x) for k, x in v.items())
    if isinstance(v, list):
        return any(has_nul(x) for x in v)
    return False
out = {}
for name, t in texts.items():
    r = {}
    try:
        obj = deck_json(t)
        decks = as_presentations(obj)
        r["decks"] = len(decks)
        r["names"] = has_nul(decks)
        r["srcs"] = [a.get("src", "")[:12] for d in decks
                     for s in d.get("slides", [])
                     for a in s.get("annots", []) if a.get("k") == "image"]
    except ValueError as e:
        r["error"] = str(e)
    try:
        d = Deck.from_json(json.loads(t)) if not t.lstrip().startswith("<") \
            else None
        r["api_slides"] = None if d is None else len(d.slides)
    except Exception as e:
        r["api_error"] = type(e).__name__
    out[name] = r
print(json.dumps(out))
"""


def test_the_older_python_package_itself_never_hands_back_names(
        old_src, tmp_path):
    """That commit's ``deck_json`` and ``as_presentations``, imported from
    its own tree in a process of its own."""
    texts = _all_texts()
    (tmp_path / "texts.json").write_text(json.dumps(texts), encoding="utf-8")
    (tmp_path / "run.py").write_text(OLD_PYTHON, encoding="utf-8")
    r = subprocess.run([sys.executable, str(tmp_path / "run.py"),
                        str(old_src), str(tmp_path / "texts.json")],
                       capture_output=True, text=True, encoding="utf-8",
                       timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]
    got = json.loads(r.stdout.strip().splitlines()[-1])
    assert set(got) == set(texts)
    for name, g in got.items():
        want = _want(name)
        if want == "no data":
            assert g.get("error") == \
                "no Junoview data block in that HTML file", name
        elif want == "no deck":
            # parsed, and no presentation found in it: nothing handed on,
            # so no name can be taken for a picture
            assert g["decks"] == 0 and g["names"] is False, name
            assert g["srcs"] == [], name
            assert g.get("api_slides") == 0, name
        else:
            assert g["decks"] == (2 if "bundle" in name else 1), name
            assert g["names"] is False, name
            assert g["srcs"] == [PIC[:12]] * 2, name


OLD_FOLDER = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
import junoview
from junoview.notebook.presentations import folder_bundle
assert junoview.__file__.startswith(sys.argv[1]), junoview.__file__
def has_nul(v):
    if isinstance(v, str):
        return chr(0) in v
    if isinstance(v, dict):
        return any(has_nul(k) or has_nul(x) for k, x in v.items())
    if isinstance(v, list):
        return any(has_nul(x) for x in v)
    return False
out = {}
for name in sys.argv[2:]:
    try:
        b = folder_bundle(Path(name))
        out[Path(name).name] = {
            "names": [p.get("name") for p in b["presentations"]],
            "nul": has_nul(b)}
    except ValueError as e:
        out[Path(name).name] = {"error": str(e)}
print(json.dumps(out))
"""


def test_what_the_older_desktop_app_does_with_a_project_folder(
        old_src, tmp_path):
    """The desktop app reads a project's folder on the server
    (``folder_bundle``). The older one, handed a folder this build wrote,
    stops at the folder's own file -- it does not hand its page a project
    with names for pictures, for that page to save back into the folder.
    Handed a folder of both forms, whose own file it can read, it opens
    the project without the presentations it cannot read."""
    deck = dict(FILE["presentations"][0], name="Proj - talk")
    rec = BUNDLE["presentations"][1]

    def write(folder: Path, once: bool, group_once: bool | None = None):
        folder.mkdir()
        for fname, obj, packed in (
                ("talk.junoview.html",
                 {"junoview": 1, "presentations": [deck],
                  "history": {"Proj - talk": FILE["history"]["talk"]}},
                 once),
                ("group.junoview.html",
                 {"junoview": 1, "presentations": [rec]},
                 once if group_once is None else group_once)):
            data = deck_pack.pack(obj) if packed else obj
            (folder / fname).write_text(
                "<!doctype html><html><body>"
                + deck_pack.block_tag(deck_pack.is_packed(data)) + "\n"
                + deck_pack.script_safe(deck_pack.dumps(data, once=False))
                + "\n</script></body></html>\n", encoding="utf-8",
                newline="\n")

    new, older = tmp_path / "Proj.junoview", tmp_path / "Older.junoview"
    both = tmp_path / "Both.junoview"
    write(new, True)
    write(older, False)
    # a folder of both forms: one from before form 2 in which the
    # presentation has been saved since, and the record has not changed
    write(both, True, group_once=False)
    folders = (new, older, both)
    was = {d.name: {f.name: f.read_bytes() for f in d.iterdir()}
           for d in folders}
    (tmp_path / "run.py").write_text(OLD_FOLDER, encoding="utf-8")
    r = subprocess.run([sys.executable, str(tmp_path / "run.py"),
                        str(old_src)] + [str(d) for d in folders],
                       capture_output=True, text=True, encoding="utf-8",
                       timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]
    got = json.loads(r.stdout.strip().splitlines()[-1])
    assert got["Proj.junoview"] == {
        "error": "no Junoview data block in that HTML file"}
    # the older form of the same folder, that app reads whole (a version's
    # own names for its pictures, NUL and "jvf1", are in the history, which
    # a folder's bundle does not carry)
    assert got["Older.junoview"] == {"names": ["Proj - talk", "Proj"],
                                     "nul": False}
    # What that app does with a folder of both forms: it reads the record,
    # leaves out the file it cannot read as it leaves out any such file, and
    # opens the project without that presentation, with no name for a
    # picture, and writing nothing. It is not refused. This build handles it
    # on its own side: once a setting of File size has changed, the next
    # save of the project writes every file of the folder again, the
    # record's file with them, so a project made to open in an older
    # Junoview is one form throughout
    # (test_a_project_follows_a_change_of_the_settings_whole)
    assert got["Both.junoview"] == {"names": ["Proj"], "nul": False}
    assert {d.name: {f.name: f.read_bytes() for f in d.iterdir()}
            for d in folders} == was
    md = (Path(__file__).resolve().parent.parent
          / "DECK-FORMAT.md").read_text(encoding="utf-8")
    assert "**A folder can hold both forms.**" in " ".join(md.split())
    assert "opens the project without those presentations" in " ".join(
        md.split())
    # ...and this build reads all three
    from junoview.notebook.presentations import folder_bundle
    for folder in folders:
        b = folder_bundle(folder)
        assert [p["name"] for p in b["presentations"]] == [
            "Proj - talk", "Proj"]
        assert b["presentations"][0]["slides"][0]["annots"][0]["src"] == PIC


def test_an_older_page_written_as_form_2_by_python_still_hands_itself_over(
        old_src, tmp_path):
    """``Deck.save(pack=True)`` of a file the older build wrote, the way a
    script makes files smaller. The page keeps the script that build put in
    it, which finds its data by the older id alone, so under form 2's id the
    page's own Open in Junoview would do nothing. The script's one lookup is
    taught both ids, and what it hands over is form 2's text, which this
    Junoview opens and the older one refuses (above)."""
    import test_a_saved_file_opens_its_presentation as saved
    from junoview.notebook.deck_api import Deck
    from junoview.notebook.presentations import deck_json
    old_js = (old_src / "junoview" / "assets" / "js"
              / "saved-file.js").read_text(encoding="utf-8")
    look = "$('junoview-data')"
    assert old_js.count(look) == 1 and "junoview-data-2" not in old_js
    # (words on a slide that are the script's own lookup: a slide's text
    # is never taken for the script)
    doc = json.loads(json.dumps(FILE))
    doc["presentations"][0]["slides"][0]["annots"][1]["text"] = look
    tail = "<script>" + old_js + "</script></body></html>\n"
    page = ('<!doctype html>\n<html><body><main><h1>talk</h1></main>'
            '<script type="application/json" id="junoview-open">{}</script>'
            '<script type="application/json" id="junoview-data">\n'
            + json.dumps(doc, indent=2).replace("<", "\\u003c")
            + "\n</script>" + tail)
    p = tmp_path / "talk.junoview.html"
    p.write_text(page, encoding="utf-8", newline="\n")
    # the way it came: the older form, and the page's script to the letter
    d = Deck.open(p)
    d.save()
    kept = p.read_text(encoding="utf-8")
    assert kept.endswith(tail) and kept.count(old_tag := (
        '<script type="application/json" id="junoview-data">')) == 1
    # each picture once: form 2's id, and the script finds the block
    d.save(pack=True)
    now = p.read_text(encoding="utf-8")
    assert old_tag not in now
    assert now.count('<script type="application/json" '
                     'id="junoview-data-2">') == 1
    script = now.rsplit("<script>", 1)[1].rsplit("</script>", 1)[0]
    both = "($('junoview-data-2')||$('junoview-data'))"
    assert script == old_js.replace(look, both)
    assert deck_json(now) == doc
    # ...and back to the older form, the script as it now is still finds it
    Deck.open(p).save(pack=False)
    back = p.read_text(encoding="utf-8")
    assert back.count(old_tag) == 1 and deck_json(back) == doc
    assert back.rsplit("<script>", 1)[1].rsplit("</script>", 1)[0] == script
    # The page's script, run: as that build left it, it is deaf to a block
    # under form 2's id; as the save leaves it, it hands the block over
    block = now.split('id="junoview-data-2">', 1)[1].split("</script>", 1)[0]
    stub = (saved._STUB.replace("__CFG__", json.dumps(saved.WEB))
            .replace("__BLOCK__", "false"))
    one = "el('junoview-data','"
    assert stub.count(one) == 1
    line = stub[stub.index(one):].split("\n", 1)[0]
    stub = stub.replace(line, "el('junoview-data-2'," + json.dumps(block)
                        + ");")
    run = r"""
var deaf=!DOM['jv-open'].ls.click;
if(!deaf){
  DOM['jv-open'].ls.click();
  handlers.message({source:win,data:{junoview:'ready'}});
}
emit({deaf:deaf,sent:sent.map(function(s){return s[0].text;})});"""
    assert _node(EMIT + stub + old_js + run) == {"deaf": True, "sent": []}
    got = _node(EMIT + stub + script + run)
    assert got["deaf"] is False and got["sent"] == [block]
    assert deck_pack.loads(got["sent"][0]) == doc
    # that text is form 2's: the older Junoview finds no presentation in it
    assert json.loads(block)["junoview"] == 2
    assert "presentations" not in json.loads(block)
