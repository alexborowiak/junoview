"""Run a frontend JS file and get its output back in Python.

The suite pins the frontend by reading it as text. That is the right
default -- it needs no toolchain, and this project deliberately has none
-- but it cannot settle a question about what the code *does*, and for
``pptx.js`` the question is binary-format correctness. A valid-looking
string in an invalid ZIP still opens with PowerPoint's repair prompt, and
no substring can tell the difference.

The engine is the one ``tests/test_js_contract.py`` already finds for its
syntax checks: node if it is on path, otherwise VS Code's Electron with
``ELECTRON_RUN_AS_NODE=1``. Nothing new is required of a dev machine, and
everything here skips cleanly when neither is present.

Only ``pptx.js`` is reachable this way, and deliberately so: it is the
one asset written to a documented seam ("This file knows nothing about
Junoview's deck model... That seam is why this can be tested on its
own"). The deck IIFE needs a DOM and is not a candidate.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "src" / "junoview" \
    / "assets"


def lift_fn(src: str, name: str) -> str:
    """Cut one function declaration out of a larger file, by brace depth.

    The deck IIFE as a whole needs a DOM, but a PURE function inside it
    does not, and a substring assertion cannot tell a correct clamp from
    a wrong one. Lifting the declaration lets a test run the arithmetic
    that actually ships instead of describing it.
    """
    head = f"function {name}("
    i = src.index(head)
    j = src.index("{", i)
    depth = 0
    for k in range(j, len(src)):
        if src[k] == "{":
            depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0:
                return src[i:k + 1]
    raise AssertionError(f"unbalanced braces lifting {name}")


def lift_var(src: str, name: str) -> str:
    """Cut one top-level ``var NAME=...;`` out of a larger file, by bracket
    depth: the tables the lifted functions read."""
    head = f"var {name}="
    i = src.index(head)
    depth, quote, k = 0, "", i + len(head)
    while k < len(src):
        c = src[k]
        if quote:
            if c == "\\":
                k += 1
            elif c == quote:
                quote = ""
        elif c in "'\"":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == ";" and depth == 0:
            return src[i:k + 1]
        k += 1
    raise AssertionError(f"unterminated var {name}")


def shapes_js() -> str:
    """The shape table and what a shape with words in it is, whole. Both
    only declare, so a harness that lifts a function which asks
    ``isShapeText`` can have all of it in front."""
    from junoview import assets
    return (assets.load("js/deck/13-shapes.js")
            + assets.load("js/deck/13b-shape-words.js"))


def effects_js() -> str:
    """The ways in and out, whole: the list of effects and what is kept of
    one on an object. It only declares, so a harness that lifts a function
    which names an effect, or takes an exit off, can have it in front."""
    from junoview import assets
    src = assets.load("js/deck/15-annotations.js")
    pick = assets.load("js/deck/48a3-effects-pick.js")
    return (assets.load("js/deck/48a-effects.js")
            + "\n".join([lift_fn(src, "animOut"), lift_fn(src, "animOutPut"),
                         lift_fn(pick, "animStays")]) + "\n")


def looks_js() -> str:
    """An object's corners, outline, glow, soft edges and reflection, whole.
    It only declares, so a harness that lifts a function which asks what an
    object wears can have it in front."""
    from junoview import assets
    src = assets.deck_js()
    dash = src.index("var LINE_DASH={},LINE_PPT={};")
    return (lift_var(src, "LINE_STYLES") + "\n"
            + src[dash:src.index("});", dash) + 3] + "\n"
            + lift_var(src, "SHAPE_OPEN") + "\n"
            + assets.load("js/deck/45f-object-looks.js"))


def warps_js() -> str:
    """Words in a shape (20c) and the shapes PowerPoint has for them (60i),
    whole, with the pen both measure words with. They only declare, so a
    harness that lifts a function which asks after a box's shape can have
    them in front. A box has a list if it says so itself."""
    from junoview import assets
    src = assets.deck_js()
    return ("\n".join([lift_var(src, "textPen")] + [lift_fn(src, f) for f in (
                "textCan", "textEm", "tfxNum")])
            + "\nfunction boxHasList(a){return !!a.list"
            + "||/data-l(ist|vl)=/.test(a.html||'');}\n"
            + assets.load("js/deck/20c-text-shapes.js")
            + assets.load("js/deck/60i-office-text-shapes.js"))


def refs_js() -> str:
    """The names of a notebook's cells (its versions, the live links) and
    the refs a presentation shows, for a harness that lifts a function which
    reads refs or hands slides to another file. It only declares."""
    from junoview import assets
    src = assets.deck_js()
    return "\n".join(lift_fn(src, f) for f in (
        "nsKey", "splitRef", "refCell", "refVer", "refsAs", "liveNames",
        "liveLeft", "embRefsOf", "colRefsOf", "isColPres", "lecSlides",
        "flipFrames", "withDeck")) + "\n"


def along_js() -> str:
    """What goes along with a slide into another file (55b), whole, with the
    names of values and scripts it leans on and the way it leaves its set of
    clones and its collection, for a harness that lifts a function which puts
    a slide into a file. It only declares."""
    from junoview import assets
    vals = assets.load("js/deck/41c-values.js")
    cols = assets.load("js/deck/64b-collection-slides.js")
    return (assets.load("js/deck/55b-what-goes-along.js") + "\n".join(
        [lift_var(vals, "VAL_OPEN"), lift_var(vals, "VAL_MOST"),
         lift_fn(vals, "valTok"),
         lift_fn(assets.load("js/deck/53e-scripts.js"), "scrUnique"),
         lift_fn(assets.load("js/deck/40-captions-and-components.js"),
                 "cmpUnmark"),
         *(lift_fn(cols, f) for f in (
             "cpsItemOf", "cpsColOf", "cpsCome", "cpsUnlinkSlide",
             "cpsUnlinkBox"))])
        + "\n")


def parts_js() -> str:
    """What changed in a linked presentation, here and in its own file, and
    the two put together (57a), whole, with the following and the taking in
    that ask it, for a harness that lifts a function which looks at a part.
    It only declares; the marks are of the slides as they stand unless the
    harness has a normPres."""
    from junoview import assets
    src = assets.deck_js()
    return (assets.load("js/deck/57a-part-changes.js") + "\n".join(
        [lift_var(src, "partWrote")]
        + [lift_fn(src, f) for f in ("mgLcs", "partSlides", "partFollow",
                                     "partSent", "partTakeIn")]) + "\n")


def history_js() -> str:
    """What two versions of a file have different and how it is said (46),
    with the merge's reading of a box (46c), for a harness that compares two.
    It only declares. How the slides are paired (deckDiff) and what the
    file's own things are called is the test's; nothing is on a click unless
    it has a timelineOf of its own."""
    from junoview import assets
    src = assets.deck_js()
    return "\n".join(
        [lift_var(src, v) for v in (
            "CH_SLIDE", "CH_SLIDE_OFF", "CH_FILE", "CH_FIELDS", "CH_NOTE",
            "CH_PART", "CH_IN", "CH_DONE", "CMP_FINE_FIELDS", "MG_PLACE",
            "MG_ANIM",
            "MG_LINK", "MG_SET", "MG_WORDS", "MG_LOOKS", "MG_OWN", "MARKS")]
        + [lift_fn(src, f) for f in (
            "chSig", "chOther", "chSameOrder", "chParts", "chShut", "cbShut",
            "layFolder", "chRest",
            "annotChanges", "chPair", "chTied", "chPaper", "chNotes",
            "deckChanges", "chSlideSig", "chSentence", "chSummary",
            "cmpFineGroupOf", "mgGroupOf", "mgHas", "mgNames", "mgTied",
            "mgBare", "histBare", "mkDef", "mkOf", "mkBare", "focusBare",
            "deep")]
        + ["var pres=null;", "function timelineOf(){return [];}",
           "function stepOrders(){return [];}"]) + "\n"


#: the store of figures' kept copies: what it keeps, and its functions
_STORE_VARS = ("EMBED", "embItems", "embSums", "frameNodeCache",
               "cardElMemo", "viewGens", "embWeak", "embHeld", "embLooked",
               "EMBPREV")
_STORE_FNS = (
    "deckViewChanged", "dropFrameCache", "embKey", "embKeyRaw", "embKeyNow",
    "embLiveKey", "embFor", "embItem", "embIs", "embSum", "embSame",
    "embNameFor", "embKept", "embCode", "embStore", "embWas", "embPut", "embSet",
    "embPutBack", "embRestore", "embPlain", "nbItem", "resolveRef",
    "normRef", "embAt", "refNamed", "refsLike", "refsNow", "refIsLive",
    "setRefLive", "refUnlink", "refKeep", "embTaken", "embTakeOver",
    "embMoved", "embAbsorb", "embApply", "embReadBack", "embLacks",
    "embDiffers", "embNeedsSend", "embNoteHeld", "embWasDone",
    "sameCardHtml", "mjxNeutral", "keptText")


def store_js(skip: tuple[str, ...] = ()) -> str:
    """The store of figures' kept copies (EMBED, 10-decks.js), whole, as the
    page has it once everything kept is in. Around it are stubs: `notebook`
    opens one, whose cards are {title, kind, html, code}; `saves` counts the
    writes to this browser it asked for, `told` has the refs whose new copy
    went to the other windows. `skip`: what the test has of its own."""
    from junoview import assets
    src = assets.deck_js()
    pptx = assets.load("js/pptx.js")
    table = pptx[pptx.index("  var CRC_TABLE = "):]
    table = table[:table.index("})();") + 5]
    return """
var APP={order:[],mode:'app',project:null},ITEMS={},SHELLITEMS={},CARDS={};
var window={},pres={slides:[]},cur=0,nbPres=[],projectPres=[],deckViewGen=0;
var embLoaded=true,embBootDone=true,embIdbIn=true,embMissed=false;
var embDirtyAt={},embSentAt={},saves=0,dirty=0,told=[];
var stage={querySelector:function(){return null;}};
function embSaveSoon(){saves++;}
function embEnsure(){return embLoaded;}
function embSettle(){}
function markDirty(){dirty++;}
function renderAnnots(){}
function mediaStore(){return {};}
function winCopyOut(key){told.push(key);}
function deep(o){return JSON.parse(JSON.stringify(o));}
function notebook(stem,cards){
  if(APP.order.indexOf(stem)<0) APP.order.push(stem);
  SHELLITEMS[stem]=[];
  Object.keys(cards).forEach(function(a){
    var k=stem+'::'+a,c=cards[a];
    CARDS[k]=c;SHELLITEMS[stem].push(k);
    ITEMS[k]={title:c.title||'',kind:c.kind||'figure',hasCode:!!c.code,
      nb:stem,anchor:a,ns:k};});
  dropFrameCache(stem);
}
function cloneBody(ref,fromLive){
  var e=fromLive||refIsLive(ref)?null:embFor(ref),
    c=CARDS[refCell(normRef(ref)||ref)]||embFor(ref);
  var h=(e||c||{}).html;
  return h?{outerHTML:h}:null;}
function frameCode(ref){
  var e=refIsLive(ref)?null:embFor(ref),
    c=CARDS[refCell(normRef(ref)||ref)];
  var h=(e&&e.code)||(c&&c.code);
  return h?{outerHTML:h}:null;}
""" + "var JunoPptx=(function(){" + table + lift_fn(pptx, "crc32") + """
  return {_crc32:crc32};})();
""" + "\n".join(
        [lift_var(src, v) for v in _STORE_VARS if v not in skip]
        + [lift_fn(src, f) for f in _STORE_FNS if f not in skip]) \
        + "\n" + refs_js()


def read_js() -> str:
    """normPres as far as figures go, for a harness with ``store_js``: a
    presentation read in, its kept copies into the store and its figures by
    the names they have there."""
    return """
function normPres(p,stem,how){
  var c=deep(p),names=embAbsorb(c,function(r){return r;},stem,how);
  delete c.emb;
  return names?refsAs(c,function(r){return names[r];}):c;}
"""


def run_json(code: str) -> object:
    """What a script prints, read as JSON. The test is skipped where there
    is no JS engine."""
    import pytest
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(code, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def run_fn(src: str, name: str, calls: list[list[object]]) -> list[object]:
    """Run one lifted function over a list of argument lists.

    Returns None if no JS engine is present, so callers skip rather than
    fail on a machine without node or VS Code.
    """
    import json as _json
    import subprocess as _sp
    import tempfile as _tf

    eng = js_engine()
    if eng is None:
        return None
    cmd, env = eng
    body = lift_fn(src, name)
    with _tf.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(
            body + "\nconst calls=" + _json.dumps(calls) + ";\n"
            + "console.log(JSON.stringify(calls.map("
            + f"a => {name}.apply(null, a))));\n",
            encoding="utf-8")
        r = _sp.run(cmd + [str(p)], capture_output=True, text=True,
                    encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("[")][-1]
        return _json.loads(line)


def js_engine() -> tuple[list[str], dict[str, str]] | None:
    """node, else VS Code's Electron run as node, else None."""
    node = shutil.which("node")
    if node:
        return [node], dict(os.environ)
    for base in (os.environ.get("LOCALAPPDATA", ""),
                 os.environ.get("ProgramFiles", "")):
        if not base:
            continue
        exe = Path(base) / "Programs" / "Microsoft VS Code" / "Code.exe"
        if not exe.exists():
            exe = Path(base) / "Microsoft VS Code" / "Code.exe"
        if exe.exists():
            return [str(exe)], {**os.environ, "ELECTRON_RUN_AS_NODE": "1"}
    return None


_RUNNER = r"""
// pptx.js assigns window.JunoPptx; outside a browser, window IS the
// global object. That one line is the whole shim -- the file touches no
// other browser API, which is what its header promises.
globalThis.window = globalThis;
const fs = require('fs');
require(process.argv[2]);
const spec = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
(async () => {
  const out = window.JunoPptx.build(spec);
  const buf = Buffer.from(await out.blob.arrayBuffer());
  fs.writeFileSync(process.argv[4], buf);
  process.stdout.write(JSON.stringify(
    {skipped: out.skipped, slides: out.slides, bytes: buf.length}));
})().catch(e => { process.stderr.write(String(e && e.stack || e));
                  process.exit(1); });
"""


def build_pptx(spec: dict) -> tuple[bytes, dict]:
    """Run ``JunoPptx.build(spec)`` and return the .pptx it wrote.

    Bytes rather than a path on purpose: a caller wants
    ``zipfile.ZipFile(io.BytesIO(...))``, and an open ZipFile inside a
    TemporaryDirectory cannot be cleaned up on Windows.

    Also returns the ``{skipped, slides, bytes}`` the writer reported,
    which is the only channel it has for saying what it could not carry.
    """
    engine = js_engine()
    assert engine is not None, "no JS engine (caller should have skipped)"
    cmd, env = engine
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "run.js").write_text(_RUNNER, encoding="utf-8", newline="\n")
        (d / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
        out = d / "out.pptx"
        proc = subprocess.run(
            cmd + [str(d / "run.js"), str(ASSETS / "js" / "pptx.js"),
                   str(d / "spec.json"), str(out)],
            capture_output=True, text=True, encoding="utf-8", env=env,
            timeout=180,
        )
        assert proc.returncode == 0, (
            f"JunoPptx.build failed:\n{proc.stderr}")
        return out.read_bytes(), json.loads(proc.stdout or "{}")
