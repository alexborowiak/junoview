"""A saved file writes each long string (each picture) once.

Pictures used to be written many times: once for each slide using one and
once more in the versions the file carries. A file now holds one table of
its long strings (``"junoview": 2``, ``"strings"``), names each where it was
used, and is written compact.

These run the shipped functions (deckPackText, deckUnpack, deckScriptSafe
and parseDeckText, lifted out of the assembled editor and run under the
suite's JS engine) and their Python twins in ``junoview.notebook.deck_pack``,
and feed each side's text to the other. What a browser does with the
controls (Save, File size, the two switches) is in
``tests/test_file_size_in_a_browser.py``.

The second half covers older readers and limits: a Junoview from before
form 2 must refuse such a file rather than open it with names for pictures
and save the names back (its own reader and importer are run against what
this build writes), a reader's size limit, a save that fails leaves the
file as it was, and the smaller agreements between the page and Python.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets
from junoview.notebook import deck_pack
from junoview.notebook.deck_api import Deck
from junoview.notebook.deck_schema import validate_deck
from junoview.notebook.presentations import (
    as_presentations,
    deck_json,
    folder_bundle,
)
from junoview.render.page import app_data_json
from junoview.server import live, routes

FNS = ("fszLong", "fszPacker", "deckPackText", "deckUnpack", "deckObjText",
       "deckScriptSafe", "deckBlockTag", "deckBlock", "parseDeckText")
#: the id of a page's data block in each form (deckBlockTag, block_tag)
ID1, ID2 = 'id="junoview-data">', 'id="junoview-data-2">'
N = "\x00"
LONG = deck_pack.LONG
PIC = "data:image/png;base64,iVBOR" + "A" * 3000
PIC2 = "data:image/svg+xml;charset=utf-8;base64,PHN2" + "B" * 2000
SMALL = "data:image/gif;base64,R0lGOD" + "A" * 100
SMILE = chr(0x1F600)
HTML = ('<div class="out"><img src="' + PIC + '"><p>words</p><img src="'
        + PIC + '"><img src="' + SMALL + '"><img src="' + PIC2 + '"></div>')
ENDERS = ("</script><!-- a comment --><script>alert(1)</SCRIPT ><ScRiPt x>"
          "<!doctype html><p>a < b</p><span>s</span>")


#: what a script hands back, as one line of plain ASCII: a line separator
#: (U+2028) written as itself would cut the line in two on its way here
EMIT = r"""
function emit(o){
  console.log(JSON.stringify(o).replace(/[^\x20-\x7e]/g,function(c){
    return '\\u'+('000'+c.charCodeAt(0).toString(16)).slice(-4);}));
}
"""


def _run(body: str):
    if js_engine() is None:
        pytest.skip("no JS engine")
    from test_collections import _node
    src = assets.deck_js()
    return _node("\n".join(lift_fn(src, n) for n in FNS) + EMIT + body)


def _file(annots, history=None, **deck):
    out = {"junoview": 1, "presentations": [dict(
        {"name": "talk", "slides": [{"sid": "s0", "annots": annots}]},
        **deck)]}
    if history is not None:
        out["history"] = history
    return out


def _hist(pic):
    """A file's versions as packed: the pool names a long string by NUL +
    "jvf<n>", and `big` holds it."""
    return {"talk": {"v": 1, "head": "va", "br": "", "versions": [
        {"e": {"id": "va", "at": 1, "n": 1}, "d": 0, "s": [1]}],
        "pool": [{"name": "talk", "slides": 0},
                 {"sid": "s0", "annots": [{"k": "image",
                                           "src": N + "jvf1"}]}],
        "big": {"jvf1": pic}}}


#: every kind of content the brief names, and what each must make of the
#: table: how many entries, or None where the count is not the point
CASES: dict[str, tuple[dict, int | None]] = {
    "text that holds the marker": (_file([
        {"k": "text", "text": N + "0;"}, {"k": "text", "text": N + N},
        {"k": "text", "text": "a" + N + "12;b" + N},
        {"k": "text", "text": N + ";" + N + "x" + N + "7"},
        {"k": "text", "text": ("m" + N + "3;") * 600}]), 1),
    "NUL and control characters": (_file([
        {"k": "text", "text": "".join(chr(i) for i in range(32))
         + chr(0x7f) + chr(0x2028) + chr(0x2029)}]), 0),
    "lone surrogates": (_file([
        {"k": "text", "text": "\ud800"}, {"k": "text", "text": "\udc00"},
        {"k": "text", "text": "\udc00\ud800 end \ud83d"},
        {"k": "text", "text": ("\ud800x") * 700}]), 1),
    "non-Latin text": (_file([
        {"k": "text", "text": "中文字 – “quotes” café Ελληνικά "
         "العربية " + SMILE, "html": "<p>日本語</p>" * 300}]), 1),
    "a string exactly at the threshold": (_file([
        {"k": "text", "text": "x" * LONG},
        {"k": "text", "text": SMILE * (LONG // 2)}]), 0),
    "a string one over the threshold": (_file([
        {"k": "text", "text": "y" * (LONG + 1)},
        {"k": "text", "text": SMILE * (LONG // 2) + "a"}]), 2),
    "the same string in the deck and in history": (_file([
        {"k": "image", "src": PIC}], _hist(PIC)), 1),
    "one data: URI twice in one html string and once on a slide": (_file([
        {"k": "image", "src": PIC}, {"k": "text", "text": "t", "html": HTML}],
        emb={"fig": {"title": "T", "kind": "figure", "html": HTML}}), 2),
    "no long strings at all": (_file([
        {"k": "text", "text": "short", "x": 1.5, "n": None, "on": True,
         "list": [], "more": {}, "nums": [0, -3, 0.1, 1e21, 2 ** 40]}]), 0),
    "an empty history": (_file([{"k": "image", "src": PIC}], {}), 1),
    "what could end the script block": (_file([
        {"k": "text", "text": ENDERS, "html": ENDERS * 40}]), 1),
    "keys are left as they are": (_file([
        {N + "0;": "v", "strings": "a key called strings", "k" * 2000: 1}],
        media={"med:" + N: {"src": PIC, "mime": "video/mp4"}}), 1),
}


def test_any_content_comes_back_exactly_through_the_shipped_js():
    got = _run("var CASES=" + json.dumps(CASES) + r""",out={};
Object.keys(CASES).forEach(function(name){
  var o=CASES[name][0],was=JSON.stringify(o),r={same:[],tab:-1};
  [[0,false],[2,false],[0,true],[2,true]].forEach(function(c){
    var text=deckPackText(o,c[0],c[1]);
    var p=JSON.parse(text);
    r.tab=p.strings.length;r.ver=p.junoview;
    /* the presentations are under `decks` in the file, and nowhere else */
    r.keys=Object.keys(p).join();
    var back=deckUnpack(p);
    r.same.push(JSON.stringify(back)===was&&back.junoview===1
      &&!('strings' in back)&&!('decks' in back));
    /* ...and through the page, as a reader meets it: the block under
       the id of form 2 */
    var page='<!doctype html><html><body>'+deckBlock(deckPackText(o,c[0],true))
      +'</body></html>\n';
    r.id2=page.split('id="junoview-data-2">').length===2
      &&page.indexOf('id="junoview-data">')<0;
    r.same.push(JSON.stringify(parseDeckText(page))===was);
  });
  r.kept=JSON.stringify(o)===was;      /* packing changes nothing in hand */
  out[name]=r;
});
console.log(JSON.stringify(out));
""")
    assert set(got) == set(CASES)
    for name, (obj, entries) in CASES.items():
        r = got[name]
        assert r["same"] == [True] * 8, name
        assert r["ver"] == 2 and r["kept"] is True, name
        assert r["id2"] is True, name
        assert r["keys"] == ",".join(
            ["junoview", "decks"] + (["history"] if "history" in obj else [])
            + ["strings"]), name
        if entries is not None:
            assert r["tab"] == entries, name


def test_js_and_python_write_the_same_text_and_read_each_other():
    """The two packers are one format: the same cut points, the same table
    order, the same bytes. A file written by one opens with the other."""
    modes = [(once, indent) for once in (True, False)
             for indent in (False, True)]
    py = {name: {f"{int(o)}{int(i)}": deck_pack.dumps(obj, once=o, indent=i)
                 for o, i in modes} for name, (obj, _n) in CASES.items()}
    got = _run("var CASES=" + json.dumps(CASES) + ",PY=" + json.dumps(py)
               + r""",out={};
Object.keys(CASES).forEach(function(name){
  var o=CASES[name][0],was=JSON.stringify(o),r={text:{},safe:{},reads:{}};
  ['10','11','00','01'].forEach(function(m){
    var opts={once:m[0]==='1',indent:m[1]==='1'};
    r.text[m]=deckObjText(o,opts);
    opts.safe=1;
    r.safe[m]=deckObjText(o,opts);
    /* the page reads what Python wrote */
    r.reads[m]=JSON.stringify(deckUnpack(JSON.parse(PY[name][m])))===was;
  });
  out[name]=r;
});
emit(out);
""")
    for name, (obj, _n) in CASES.items():
        for o, i in modes:
            m = f"{int(o)}{int(i)}"
            js = got[name]["text"][m]
            assert js == py[name][m], (name, m)
            assert got[name]["safe"][m] == deck_pack.script_safe(js), \
                (name, m)
            # Python reads what the page wrote, plain and script-safe
            assert deck_pack.loads(js) == obj, (name, m)
            assert deck_pack.loads(got[name]["safe"][m]) == obj, (name, m)
            assert got[name]["reads"][m] is True, (name, m)
        # packing leaves the caller's object alone, and unpacking the
        # packed one gives it back
        was = json.dumps(obj)
        packed = deck_pack.pack(obj)
        assert json.dumps(obj) == was
        assert deck_pack.unpack(packed) == obj


def test_a_version_from_a_file_is_the_very_text_it_was_stored_as():
    """snapTake's dedupe and History's "you are here" compare whole
    texts: a version that went through a file must be the same text."""
    # the versions are kept as a save keeps them, each text cut at its
    # pictures, and what the file carries is made from the pieces when the
    # file is written (hfFor)
    from versions_store_js import run
    src = assets.deck_js()
    got = run("\n".join(lift_fn(src, n) for n in FNS) + r"""
var PIC='data:image/png;base64,'+'A'.repeat(20000);
function deckOf(titles){
  return JSON.stringify({name:'talk',theme:'dark',slides:titles.map(
    function(t,i){return {sid:'s'+i,layout:'blank',annots:[
      {k:'text',text:t},{k:'image',src:PIC}]};}),pad:''});
}
var v=[{e:{id:'va',at:1,why:'opened',n:3},txt:deckOf(['A','B','C'])},
       {e:{id:'vb',at:2,why:'saved',n:3,p:'va'},txt:deckOf(['A','B2','C'])},
       {e:{id:'vc',at:3,why:'saved',n:4,p:'vb'},
        txt:deckOf(['A','B2','C','D '+HF_NUL+'jvf1 '+HF_NUL])}];
for(var i=0;i<3;i++)
  await vsAdd(vsKey('talk'),[{e:v[i].e,pk:await vsPack(v[i].txt)}],{});
await vsEdit(vsKey('talk'),function(cur){cur.ptr={h:'vc',br:''};return true;});
var live=JSON.parse(v[2].txt);
pres=live;
await hfLoad('talk');await histOps;await tick();await histOps;
var pk=hfFor('talk',live,'lean',null);
var out={junoview:1,presentations:[live],history:{talk:pk}};
var text=deckPackText(out,0,true);
var back=parseDeckText('<x>'+deckBlock(text));
var come=hfUnpack(back.history.talk);
done({
  same:come.map(function(x,i){return x.txt===v[i].txt;}),
  ids:come.map(function(x){return x.e.id;}),
  pics:text.split(PIC.slice(0,40)).length-1,
  live:back.presentations[0].slides[0].annots[1].src===PIC,
  big:back.history.talk.big[Object.keys(pk.big)[0]]===PIC,
  kept:pk.big[Object.keys(pk.big)[0]]===live.slides[0].annots[1].src,
  len:text.length,inline:JSON.stringify(out,null,2).length});
""")
    assert got["same"] == [True, True, True]
    assert got["ids"] == ["va", "vb", "vc"]
    # the picture is on four slides of the deck and in the versions' own
    # table: the file holds it once
    assert got["pics"] == 1
    assert got["live"] is True and got["big"] is True
    # the versions' picture is the presentation's own string, so the same
    # picture is not held a second time for the file
    assert got["kept"] is True
    assert got["len"] < got["inline"] / 4


def test_one_picture_several_versions_and_a_duplicated_slide_is_one_picture():
    """The measured case: one picture, saved, saved again, its slide
    duplicated. The file is the picture once and a little more."""
    pic = "data:image/png;base64," + "Q" * 400_000
    slide = {"sid": "s0", "annots": [{"k": "image", "src": pic},
                                     {"k": "text", "text": "Title"}]}
    dup = dict(slide, sid="s1")
    first = {"junoview": 1, "presentations": [
        {"name": "talk", "slides": [slide]}]}
    hist = _hist(pic)
    hist["talk"]["versions"] += [
        {"e": {"id": "vb", "at": 2, "n": 1, "p": "va"}, "d": 0, "s": [1]},
        {"e": {"id": "vc", "at": 3, "n": 2, "p": "vb"}, "d": 0, "s": [1, 1]}]
    later = {"junoview": 1, "presentations": [
        {"name": "talk", "slides": [slide, dup]}], "history": hist}
    n = len(pic)
    # as it was written before: once a use, and again in the versions
    assert len(json.dumps(first, indent=2)) > n
    assert len(json.dumps(later, indent=2)) > 3 * n
    for obj in (first, later):
        text = deck_pack.dumps(obj)
        assert text.count("data:image/png;base64,QQQQ") == 1
        assert n < len(text) < n + 1000
        assert deck_pack.loads(text) == obj
    got = _run("var O=" + json.dumps({"a": first, "b": later}) + r""";
console.log(JSON.stringify({a:deckPackText(O.a,0,true).length,
  b:deckPackText(O.b,0,true).length}));""")
    assert got == {"a": len(deck_pack.dumps(first)),
                   "b": len(deck_pack.dumps(later))}


OLD = {"junoview": 1, "presentations": [
    {"name": "old", "slides": [{"sid": "s0", "annots": [
        {"k": "image", "src": PIC}, {"k": "text", "text": N + "3;" + N + N,
                                     "html": HTML}]},
        {"sid": "s1", "annots": [{"k": "image", "src": PIC}]}]}],
    "history": _hist(PIC)}


def _old_page(obj) -> str:
    # as an older Junoview wrote it: inline, indented, every "<" as six
    # bytes
    return ('<!doctype html><html><body><main><h1>old</h1></main>'
            '<script type="application/json" id="junoview-data">\n'
            + json.dumps(obj, indent=2, ensure_ascii=False)
            .replace("<", "\\u003c") + '\n</script></body></html>\n')


def test_an_old_file_opens_exactly_as_before():
    page, bare = _old_page(OLD), json.dumps(OLD, indent=2)
    assert deck_json(page) == OLD and deck_json(bare) == OLD
    assert deck_pack.unpack(json.loads(bare)) == OLD
    got = _run("var T=" + json.dumps([page, bare]) + ",WAS="
               + json.dumps(json.dumps(OLD, separators=(",", ":")))
               + r""";
console.log(JSON.stringify(T.map(function(t){
  var o=parseDeckText(t);
  return JSON.stringify(o)===WAS&&o.junoview===1;})));""")
    assert got == [True, True]
    # a list of decks and a bare deck have no table and are left alone
    for odd in ([OLD["presentations"][0]], OLD["presentations"][0], 7, None,
                {"junoview": "2", "presentations": [{"t": N + "0;"}]},
                {"junoview": 3, "presentations": [{"t": N + "0;"}]}):
        assert deck_pack.unpack(json.loads(json.dumps(odd))) == odd
    for bare in ([OLD["presentations"][0]], OLD["presentations"][0]):
        assert deck_pack.pack(bare) is bare
        assert deck_pack.dumps(bare) == json.dumps(
            bare, ensure_ascii=False, separators=(",", ":"))


@pytest.mark.parametrize("key", ["decks", "presentations"])
def test_a_damaged_table_never_throws_and_never_leaves_the_name(key):
    """(``presentations``: the first files of form 2 kept the decks under
    that key, and are still read.)"""
    def damaged(strings):
        d = {"junoview": 2, key: [{"name": "t", "slides": [
            {"annots": [{"k": "image", "src": N + "0;"},
                        {"k": "image", "src": N + "5;"},
                        {"k": "image", "src": N + "9" * 40 + ";"},
                        {"k": "text", "text": "a" + N + "1;b" + N + N + "c",
                         "html": '<img src="' + N + '2;">'},
                        {"k": "text", "text": N + "x and " + N}]}]}],
            "history": {"t": {"big": {"jvf1": N + "3;"}}}}
        if strings is not None:
            d["strings"] = strings
        return d

    tables = [None, "not a list", {"0": "x"}, [],
              [7, None, {"a": 1}, ["x"]], ["PIC", "one"]]
    py = [deck_pack.unpack(json.loads(json.dumps(damaged(t))))
          for t in tables]
    got = _run("var D=" + json.dumps([damaged(t) for t in tables]) + r""";
console.log(JSON.stringify(D.map(function(d){return deckUnpack(d);})));""")
    assert got == py
    for d in py[:5]:
        a = d["presentations"][0]["slides"][0]["annots"]
        # a picture whose entry is gone has no src -- not a NUL and a
        # number where a data: URI belongs
        assert [x.get("src") for x in a[:3]] == ["", "", ""]
        assert a[3]["text"] == "ab" + N + "c"
        assert a[3]["html"] == '<img src="">'
        # a NUL that names nothing is text, and stays
        assert a[4]["text"] == N + "x and " + N
        assert d["history"]["t"]["big"]["jvf1"] == ""
        assert d["junoview"] == 1 and "strings" not in d
        assert list(d) == ["junoview", "presentations", "history"]
    a = py[5]["presentations"][0]["slides"][0]["annots"]
    assert a[0]["src"] == "PIC" and a[1]["src"] == ""
    assert a[3]["text"] == "aoneb" + N + "c"


def test_the_two_readers_agree_on_a_crafted_file():
    """Nothing either side writes, but both must read the same thing:
    a number of more than twelve digits names nothing (thirteen zeros
    were entry 0 to the page and nothing to Python); `decks` beside
    `presentations`; `decks` that is no list; a key called __proto__."""
    table = ["E0" + "x" * 2000, "E1"]
    crafted = [
        {"junoview": 2, "decks": [{"a": N + "0" * 13 + ";",
                                   "b": N + "0" * 12 + ";",
                                   "c": N + "000000000001;",
                                   "d": N + "1" + "0" * 12 + ";"}],
         "strings": table},
        {"junoview": 2, "presentations": [{"a": N + "1;"}],
         "decks": [{"a": N + "0;"}], "extra": N + "1;", "strings": table},
        {"junoview": 2, "decks": {"a": N + "1;"}, "strings": table},
        {"junoview": 2, "decks": N + "1;", "strings": table},
        {"junoview": 2, "decks": None, "history": [N + "1;"],
         "strings": table},
    ]
    py = [deck_pack.unpack(json.loads(json.dumps(c))) for c in crafted]
    got = _run("var C=" + json.dumps(crafted) + r""";
var proto=JSON.parse('{"junoview":2,"__proto__":{"x":1},'
  +'"decks":[{"__proto__":"\\u00001;"}],"strings":["a","b"]}');
var back=deckUnpack(proto);
emit({all:C.map(function(c){return deckUnpack(c);}),
  keys:C.map(function(c){return Object.keys(c).join();}),
  proto:[Object.keys(back).join(),
    Object.prototype.hasOwnProperty.call(back,'__proto__'),
    Object.getPrototypeOf(back)===Object.prototype,
    Object.prototype.hasOwnProperty.call(back.presentations[0],'__proto__'),
    ({}).x===undefined]});""")
    assert got["all"] == py
    assert got["keys"] == [",".join(p) for p in py]
    a = py[0]["presentations"][0]
    assert a == {"a": "", "b": table[0], "c": table[1], "d": ""}
    # `decks` is the presentations; a `presentations` beside it is not
    # this form's, and what is outside the decks and the versions is
    # never read for names
    assert py[1] == {"junoview": 1, "presentations": [{"a": table[0]}],
                     "extra": N + "1;"}
    assert py[2]["presentations"] == {"a": "E1"}
    assert py[3]["presentations"] == N + "1;"
    assert py[4] == {"junoview": 1, "presentations": None,
                     "history": ["E1"]}
    assert got["proto"] == ["junoview,__proto__,presentations", True, True,
                            True, True]


def test_only_what_could_end_the_script_block_is_escaped():
    text = json.dumps({"t": ENDERS}, ensure_ascii=False)
    got = _run("var T=" + json.dumps(text) + r""";
var s=deckScriptSafe(T);
console.log(JSON.stringify({s:s,back:JSON.parse(s).t,
  plain:deckScriptSafe('{"a":"no less-than sign"}')}));""")
    safe = got["s"]
    assert safe == deck_pack.script_safe(text)
    low = safe.lower()
    # nothing that opens an end tag, enters the escaped states, or opens
    # a script inside them
    assert "</" not in safe and "<!" not in safe and "<script" not in low
    # and a "<" that does none of those is still one byte
    assert "<p>a < b" in safe and "<span>s" in safe
    # four escapes of six bytes -- the comment, <script, <ScRiPt and the
    # doctype -- and four end tags at one byte more each; the three other
    # "<" cost nothing (it was six bytes for every one of the eleven)
    assert safe.count("\\u003c") == 4 and safe.count("<\\/") == 4
    assert got["back"] == ENDERS == json.loads(safe)["t"]
    assert got["plain"] == '{"a":"no less-than sign"}'


def test_every_python_reader_unpacks_and_a_rewrite_stays_packed(tmp_path):
    obj = {"junoview": 1, "presentations": [
        {"name": "talk", "slides": [
            {"sid": "s0", "annots": [{"k": "image", "x": 1, "y": 2,
                                      "src": PIC}]},
            {"sid": "s1", "annots": [{"k": "image", "x": 1, "y": 2,
                                      "src": PIC}]}]}],
        "history": _hist(PIC)}
    page = ('<!doctype html><html><body><h1>Keep me</h1>'
            + deck_pack.block_tag(True) + '\n'
            + deck_pack.script_safe(deck_pack.dumps(obj))
            + '\n</script></body></html>\n')
    assert ID2 in page and ID1 not in page
    p = tmp_path / "talk.junoview.html"
    p.write_text(page, encoding="utf-8", newline="\n")
    assert page.count("A" * 3000) == 1
    # the loader, the CLI's --deck and --embed-deck, and a folder's files
    assert deck_json(page) == obj
    # ...and the first files of form 2, whose block had the older id
    assert deck_json(page.replace(ID2, ID1)) == obj
    # the Python API: the view is over plain strings...
    d = Deck.open(p)
    assert d.slide(1).items[0].raw["src"] == PIC
    assert d.document["junoview"] == 1 and "strings" not in d.document
    assert list(d.document) == ["junoview", "presentations", "history"]
    d.slide(2).items[0].place(x=40)
    d.save()
    again = p.read_text(encoding="utf-8")
    # ...and the file goes back as it came: packed, not doubled, under
    # the id of its form
    assert "<h1>Keep me</h1>" in again
    assert again.count("A" * 3000) == 1
    assert abs(len(again) - len(page)) < 200
    assert again.count(ID2) == 1 and ID1 not in again
    assert '{"junoview":2,"decks":[' in again
    now = deck_json(again)
    assert now["presentations"][0]["slides"][1]["annots"][0]["x"] == 40.0
    assert now["history"] == obj["history"]
    # asked for the older form, a file is written the older way -- which
    # is the form and the id every Junoview reads
    d.save(tmp_path / "plain.junoview.html", pack=False)
    plain = (tmp_path / "plain.junoview.html").read_text(encoding="utf-8")
    assert '{"junoview":1,"presentations":[' in plain
    assert plain.count("A" * 3000) == 3
    assert plain.count(ID1) == 1 and ID2 not in plain
    assert deck_json(plain) == now
    # a JSON target of a packed file is packed too; an older file, and
    # data that never was a file, stay as they were
    d.save(tmp_path / "copy.junoview")
    copy = (tmp_path / "copy.junoview").read_text(encoding="utf-8")
    assert copy.count("A" * 3000) == 1 and deck_json(copy) == now
    assert copy.startswith('{"junoview":2,"decks":[')
    old = tmp_path / "old.junoview.html"
    old.write_text(_old_page(OLD), encoding="utf-8", newline="\n")
    od = Deck.open(old)
    od.save()
    kept = old.read_text(encoding="utf-8")
    assert '"junoview":1' in kept and deck_json(kept) == OLD
    assert ID1 in kept and ID2 not in kept
    od.save(tmp_path / "packed.junoview.html", pack=True)
    packed = (tmp_path / "packed.junoview.html").read_text(encoding="utf-8")
    assert packed.count("A" * 3000) == 1
    assert packed.count(ID2) == 1 and ID1 not in packed
    assert deck_json(packed) == OLD
    # Deck.from_json takes a file's own JSON in either form
    fj = Deck.from_json(json.loads(deck_pack.dumps(obj)))
    assert fj.slide(1).items[0].raw["src"] == PIC
    # a folder read whole: its files unpacked, and sent to the page as a
    # file is written
    folder = tmp_path / "P.junoview"
    folder.mkdir()
    (folder / "talk.junoview.html").write_text(page, encoding="utf-8")
    rec = {"name": "P", "kind": "binder", "slides": [], "members": [
        {"deck": "P - talk", "own": 1, "file": "talk.junoview.html"}]}
    (folder / "group.junoview.html").write_text(
        deck_pack.block_tag(True)
        + deck_pack.dumps({"junoview": 1, "presentations": [rec]})
        + "</script>", encoding="utf-8")
    b = folder_bundle(folder)
    assert b["presentations"][0]["slides"][0]["annots"][0]["src"] == PIC
    sent = deck_pack.dumps(b)
    assert sent.count("A" * 3000) == 1 and deck_pack.loads(sent) == b
    src = Path(routes.__file__).read_text(encoding="utf-8")
    assert ('return {"name": f.name, "text": deck_dumps(\n'
            '                    folder_bundle(f, limit=DECK_UNPACKED_CAP))}'
            ) in src


def test_the_python_twin_needs_nothing_but_the_standard_library():
    tree = ast.parse(Path(deck_pack.__file__).read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, "nothing from the rest of the package"
            names.add(node.module)
    assert names == {"__future__", "json", "re", "typing"}


ROWS = r"""
var KEYS={};
function lsGet(k){return Object.prototype.hasOwnProperty.call(KEYS,k)?KEYS[k]:null;}
function lsSet(k,v){KEYS[k]=v;return true;}
var PFX='sempres:proj:C:/a project:',pres={name:'talk'};
function presKind(){return '';}
function kindWord(){return '';}
function partFmtBytes(n){return n+' B';}
/* where the presentation on screen is kept (fszHome reads these) */
var saveTarget='file',fileName='',IN='',DISK='';
function binderOn(){return IN;}
function binderRec(n){return {name:n,members:[{deck:n+' - talk',own:1}]};}
function folderFileNames(b){var o={};
  o[b.members[0].deck]='sub/talk.junoview.html';return o;}
function folderIsOne(){return false;}
function folderDiskName(){return DISK;}
var DUE=false;
function folderFormDue(){return DUE;}
function projBase(p){return String(p).split('/').pop();}
function deckFileName(n){return n+'.junoview.html';}
var vsMove={err:'',manual:false,moved:0};
var out={dflt:fszOpts({hist:1})};
var rows=fszRows();
function heads(){return fszRows().filter(function(r){return r.head;})
  .map(function(r){return [r.head,r.why||''];});}
out.heads=heads();
out.figs=rows.filter(function(r){return r.figs;})[0].figs
  .map(function(f){return f[1];});
var say=rows.filter(function(r){return r.say;})[0];
out.say=[{once:true,saves:500,shared:2},{once:true,saves:500,shared:1},
  {once:true,saves:0,shared:0},{once:false,saves:500,shared:2},
  {once:false,saves:0,shared:0}].map(function(m){return say.text(m);});
var checks=rows.filter(function(r){return r.check;});
out.labels=checks.map(function(r){return r.label;});
out.why=checks.map(function(r){return r.why({indentAdds:40});});
checks[0].set(false);checks[1].set(true);
out.off=fszOpts({});
out.keys=JSON.parse(JSON.stringify(KEYS));
checks[0].set(true);checks[1].set(false);
out.on=fszOpts({});
/* What a file carries of the versions, one of three */
var radio=rows.filter(function(r){return r.radio;})[0];
out.radio={id:radio.radio,legend:radio.legend,why:radio.why,
  dflt:radio.get(),vs:radio.options.map(function(o){return o.v;}),
  labels:radio.options.map(function(o){return o.label;}),
  says:radio.options.map(function(o){
    return o.why({hist:'lean',histBytes:{all:900,lean:500,none:300}});}),
  bare:radio.options.map(function(o){return o.why(null);})};
radio.set('none');out.radio.none=[radio.get(),KEYS['junoview:file-size']];
radio.set('all');out.radio.all=[radio.get(),KEYS['junoview:file-size']];
radio.set('lean');out.radio.back=[radio.get(),KEYS['junoview:file-size']];
KEYS['junoview:file-size']='{"hist":"everything"}';
out.radio.odd=radio.get();
delete KEYS['junoview:file-size'];
/* ...and what this browser keeps of the versions */
out.kept=rows.filter(function(r){return r.kept;}).length;
pres={name:'talk'};
function lines(c){return fszKeptLines(c).map(function(l){return l[1];});}
out.lines={
  counting:lines(null),
  none:lines({mine:{n:0,bytes:0},all:{n:0,bytes:0,decks:0},
    old:{n:0,chars:0,decks:0}}),
  some:lines({mine:{n:1,bytes:900},all:{n:21,bytes:5000,decks:2},
    old:{n:0,chars:0,decks:0}}),
  old:lines({mine:{n:20,bytes:900},all:{n:20,bytes:900,decks:1},
    old:{n:40,chars:2600000000,decks:1}})};
var C={mine:{n:1,bytes:9},all:{n:1,bytes:9,decks:1},
  old:{n:7,chars:70,decks:1}};
out.move=[fszMoveSays(C)];
vsMove.manual=true;vsMove.moved=3;out.move.push(fszMoveSays(C));
vsMove.manual=false;vsMove.err='failed';out.move.push(fszMoveSays(C));
vsMove.err='full';out.move.push(fszMoveSays(C));
vsMove.err='';
out.fmt=[fszFmt(500),fszFmt(2600000000),fszFmt(26000000000)];
/* the other places a presentation is kept */
fileName='picked name.junoview.html';out.picked=heads();fileName='';
saveTarget='project';out.projfile=heads();
saveTarget='browser';out.browser=heads();
pres={name:'Proj - talk'};IN='Proj';DISK='Proj.junoview';saveTarget='file';
out.folder=heads();
DUE=true;out.folderdue=heads();DUE=false;
DISK='';out.projbrowser=heads();
console.log(JSON.stringify(out));
"""


def test_the_settings_are_this_browsers_and_the_rows_name_the_thing():
    if js_engine() is None:
        pytest.skip("no JS engine")
    from test_collections import _node
    src = assets.deck_js()
    got = _node("\n".join(lift_fn(src, n) for n in (
        "fszKept", "fszKeep", "fszOnce", "fszIndent", "fszProjPics",
        "fszProjOnce", "fszSmallNew",
        "fszOpts", "fszHome",
        "fszRows", "fszHist", "fszHistSays", "fszFmt", "fszKeptLines",
        "fszMoveSays")) + ROWS)
    # each picture once and no indentation, until someone says otherwise
    assert got["dflt"] == {"hist": 1, "once": True, "indent": False}
    assert got["off"] == {"once": False, "indent": True}
    # One key for the browser: no project and no page in its name, and
    # not among the names the presentations kept in this browser have
    # (the review: under PFX each project had its own switches, and a
    # reload took each for a presentation and deleted the key)
    assert got["keys"] == {
        "junoview:file-size": '{"once":false,"indent":true}'}
    assert got["on"] == {"once": True, "indent": False}
    # the file is named as Save's own menu names it; a third setting, so
    # "these settings"; and a section for what this browser keeps of the
    # versions
    assert got["heads"] == [
        ["talk.junoview.html, as Junoview would write the file now", ""],
        ["How Junoview writes files",
         "Kept in this browser, for every file Junoview writes from this "
         "browser. The next save writes talk.junoview.html with these "
         "settings."], KEPT, PROJ, SMALL]
    assert got["picked"][0][0] == (
        "picked name.junoview.html, as Junoview would write the file now")
    # where Save writes no file of the presentation, the dialog says so,
    # and says which file the figures are of
    assert got["projfile"] == [
        ["talk.junoview.html, as File › Download a copy would write the "
         "file now",
         "This presentation is kept in the project file, "
         "junoview_project.json. Save writes the project file, which is "
         "not measured here and is not written by the settings below. "
         "The figures are of the file that File › Download a copy writes."],
        ["How Junoview writes files",
         "Kept in this browser, for every file Junoview writes from this "
         "browser."], KEPT, PROJ, SMALL]
    assert got["browser"][0][1] == (
        "This presentation is kept in this browser only. Save does not "
        "write a file of this presentation. The figures are of the file "
        "that File › Download a copy writes.")
    # in a project the file is the project's own file of the
    # presentation. A save writes the file on screen, and another file
    # of the project when that file has changed -- so "the next save
    # writes each file in the project's folder" was not so (the second
    # review). The words say what is so: each file when that file is
    # saved, and every file at the next save once a setting has changed
    assert got["folder"] == [
        ["talk.junoview.html, as Junoview would write the file now", ""],
        ["How Junoview writes files",
         "Kept in this browser, for every file Junoview writes from this "
         "browser. Each file in the folder of the project “Proj” is "
         "written with these settings when that file is saved. After a "
         "change to any of these settings, the next save of the project "
         "writes every file in the folder again."], KEPT, PROJ, SMALL]
    assert got["folderdue"][1][1] == (
        "Kept in this browser, for every file Junoview writes from this "
        "browser. A setting has changed since the folder of the project "
        "“Proj” was last written: the next save of the project writes "
        "every file in the folder again, with these settings.")
    assert got["projbrowser"][0][1].startswith(
        "This presentation is kept in this browser only, in the project "
        "“Proj”. Save does not write a file of this presentation.")
    assert got["figs"] == ["The whole file", "Pictures, video and sound",
                           "Versions kept in the file", "Everything else"]
    assert got["labels"] == ["Write each picture once",
                             "Indent the file’s text",
                             "Keep a pasted or dropped picture as a picture "
                             "of the project",
                             "Keep each picture of a project once, in the "
                             "project’s folder",
                             "Make each new picture smaller as the picture "
                             "is added"]
    assert got["say"][0] == (
        "Each picture is written once. That makes this file 500 B smaller: "
        "2 pictures are used more than once, on the slides or in the "
        "versions.")
    assert "1 picture is used more than once" in got["say"][1]
    assert "does not make this file smaller yet" in got["say"][2]
    assert got["say"][3].endswith(
        "Writing each picture once would make this file 500 B smaller.")
    assert "would not make this file smaller" in got["say"][4]
    # a switch says what it costs or saves -- and the first names itself,
    # and the older Junoview by what that Junoview lacks (a date is
    # nothing a Junoview can be checked against), and says what that
    # Junoview does with such a file now: does not open it
    assert got["why"][0] == (
        "A picture used on several slides, inside a kept notebook figure "
        "or in the versions is written one time. Turn Write each picture "
        "once off only for a file that has to open in an older Junoview, "
        "which has no File size in Save’s menu: an older Junoview does "
        "not open a file whose pictures are written once.")
    assert got["why"][1].endswith("Indenting adds about 40 B to this file.")
    # what a file carries of the versions: one of three choices, each named
    # in plain words and saying what the choice makes this file weigh
    r = got["radio"]
    assert r["id"] == "fsz-hist"
    assert r["legend"] == "The versions a file carries"
    assert r["why"] == ("History in this browser keeps every version with "
                        "every picture, whichever of the three is chosen.")
    assert r["dflt"] == "lean" and r["vs"] == ["all", "lean", "none"]
    assert r["labels"] == [
        "Every version, with every picture",
        "Every version, without the pictures that are no longer in the "
        "presentation",
        "No versions"]
    assert r["says"] == [
        "A picture deleted from the presentation, or replaced, stays in "
        "the file for as long as a version shows the picture. This file "
        "would weigh 900 B.",
        "Where a version shows a picture that is no longer in the "
        "presentation, the file holds a small placeholder picture. The "
        "place, size, crop and words of each box are kept. This file "
        "weighs 500 B.",
        "The file holds the presentation as the presentation is now. "
        "Opened in another browser, History starts empty. This file would "
        "weigh 300 B."]
    assert all(not b.endswith("B.") for b in r["bare"])
    # kept with the other settings, under the one key; what a browser
    # starts with is not written down, and a value nobody wrote is that
    assert r["none"] == ["none", '{"once":true,"indent":false,'
                                 '"hist":"none"}']
    assert r["all"] == ["all", '{"once":true,"indent":false,"hist":"all"}']
    assert r["back"] == ["lean", '{"once":true,"indent":false}']
    assert r["odd"] == "lean"
    # what this browser keeps: each line names what it counts
    assert got["kept"] == 1
    ln = got["lines"]
    assert ln["counting"] == ["Counting the versions kept in this browser"]
    assert ln["none"] == [
        "“talk”: no version is kept in this browser yet",
        "Every presentation: no version is kept in this browser yet"]
    assert ln["some"] == [
        "“talk”: 1 version, 900 B",
        "Every presentation: 21 versions of 2 presentations, 5000 B"]
    assert ln["old"][2] == (
        "Still kept the way an older Junoview kept versions, each version "
        "a whole copy with every picture: 40 versions of 1 presentation, "
        "at least 2.42 GB. Junoview moves these versions over one at a "
        "time while this page is open and nobody is working, and checks "
        "each moved version against the older copy before the older copy "
        "is deleted.")
    assert got["move"] == [
        "",
        "Moving the older versions: 3 moved, 7 to go.",
        "One presentation’s older versions could not be moved and are "
        "still kept the older way. Nothing was deleted.",
        "The browser refused to store more: the storage this browser "
        "gives this site is full. Nothing was deleted, and the versions "
        "that were not moved are still kept the older way."]
    assert got["fmt"] == ["500 B", "2.42 GB", "24.2 GB"]
    # no row leans on a pronoun for the thing it is about, or on a phrase
    # that names nothing
    words = " ".join(
        [w for k in ("heads", "picked", "projfile", "browser", "folder",
                     "folderdue", "projbrowser")
         for pair in got[k] for w in pair]
        + got["figs"] + got["labels"] + got["say"] + got["why"]
        + [r["legend"], r["why"]] + r["labels"] + r["says"]
        + [w for k in ln for w in ln[k]] + got["move"])
    for vague in (" it ", " its ", " them ", " they ", " the one ",
                  "turn this off", "the chosen way", "15 november",
                  "broken picture", "this presentation’s file"):
        assert vague not in words.lower(), vague


#: the section every File size dialog ends with
KEPT = ["Versions kept in this browser",
        "Each picture is kept once for all the versions of a presentation. "
        "The sizes below are counted from what is stored: the text of each "
        "version, and each picture once. The browser’s own figure for "
        "this site can stay higher for a while after versions are "
        "deleted."]
#: the switch for a picture pasted or dropped in a project
PROJ = ["Pictures in a project", "Kept in this browser, for every project."]
#: Make pictures smaller, and its switch for new pictures
SMALL = ["Making pictures smaller",
         "Each picture is changed only where the result is smaller, and the "
         "picture’s original stays in this browser for exports and for "
         "Undo."]

FORMS = r"""
var KEYS={};
function lsGet(k){return Object.prototype.hasOwnProperty.call(KEYS,k)?KEYS[k]:null;}
function lsSet(k,v){KEYS[k]=v;return true;}
var ONCE=true,INDENT=false,VERS='lean';
function fszOnce(){return ONCE;}
function fszIndent(){return INDENT;}
function fszHist(){return VERS;}
function folderDeck(n){return {name:n,slides:[]};}
/* two projects kept as folders on this computer, one kept in this
   browser only, and the files each holds (a project in a project opened) */
var DISK={Proj:'Proj.junoview',Other:'Other.junoview'};
function folderDiskAll(){return DISK;}
function folderDiskName(n){return DISK[n]||'';}
var FLAT={Proj:[{deck:'Proj - Alpha'},{deck:'Proj - Beta'}],
  Other:[{deck:'elsewhere'}],Loose:[{deck:'kept here'}]};
function folderFlat(n){return FLAT[n]||[];}
var folderWriting={},LOG=[],ALLOWED=true;
function folderDirOf(n){return Promise.resolve({name:DISK[n]});}
function permOK(h){LOG.push('allowed? '+h.name);return Promise.resolve(ALLOWED);}
function permAsk(h){LOG.push('asked '+h.name);return Promise.resolve(true);}
function folderWriteAll(n,h){
  LOG.push('every file of '+n+' as '+folderFormNow());
  folderFormSet(n,folderFormNow());
  return Promise.resolve(3);
}
/* the presentation on screen, whose versions are in memory; the versions
   of any other are loaded, one presentation at a time (the load is the
   history's own queue: one that will not answer is passed over) */
var pres={name:'Proj - Alpha'},LOADING=0,BROKEN='';
function hfLoad(n,d){
  LOG.push('versions of '+n+(LOADING?' WHILE ANOTHER LOADS':'')
    +((d&&d.name===n)?'':' WITH NO PRESENTATION'));
  LOADING++;
  return new Promise(function(res,rej){setTimeout(function(){
    LOADING--;
    if(n===BROKEN) rej(new Error('no store')); else res(null);
  },2);});
}
function toast(t){LOG.push('toast '+t);}
function settle(){return new Promise(function(r){setTimeout(r,20);});}
function log(){var l=LOG;LOG=[];return l;}
var out={};
(async function(){
  /* nothing remembered is each picture once, not indented: no file of a
     project whose settings nobody changed is written again, and no key */
  out.dflt=[folderFormOf('Proj'),folderFormNow(),folderFormDue('Proj')];
  folderFormFollow('Proj - Alpha',true);await settle();
  out.quiet=[log(),JSON.stringify(KEYS)];
  /* Write each picture once, off: the project on this computer is owed;
     one kept in this browser has no folder to owe */
  ONCE=false;
  out.due=[folderFormNow(),folderFormDue('Proj'),folderFormDue('Other'),
    folderFormDue('Loose'),folderFormDue('')];
  /* a file of the project saved by an autosave: the folder follows,
     without asking -- and only the project that holds the file */
  folderFormFollow('Proj - Alpha',true);await settle();
  out.followed=[log(),KEYS['jv-foldform:'+SCOPE],folderFormDue('Proj'),
    folderFormDue('Other')];
  folderFormFollow('Proj - Alpha',true);await settle();
  out.once=log();
  /* the browser will not let the folder be written: owed still, and a
     save somebody pressed asks */
  ONCE=true;INDENT=true;ALLOWED=false;
  folderFormFollow('Proj - Beta',true);await settle();
  out.refused=[log(),folderFormDue('Proj')];
  folderFormFollow('Proj - Beta',false);await settle();
  out.asked=[log(),folderFormOf('Proj'),folderFormDue('Proj')];
  /* two files written at once: one write of the folder */
  INDENT=false;ALLOWED=true;
  folderFormFollow('Proj - Alpha',true);folderFormFollow('Proj - Beta',true);
  folderFormFollow('Proj',true);     /* (the group file, by the project's name) */
  await settle();
  out.together=[log(),KEYS['jv-foldform:'+SCOPE],Object.keys(folderWriting)];
  /* a file no project on this computer holds */
  ONCE=false;
  folderFormFollow('kept here',false);await settle();
  out.none=log();
  /* THE VERSIONS EACH FILE CARRIES are loaded before every file is
     written: those of each presentation that is not on screen, one at a
     time, a store that will not answer passed over -- with another
     presentation on screen, and with none */
  pres={name:'Proj - Beta'};BROKEN='Proj - Alpha';
  out.wrote=[await folderFormWrite('Proj',{name:'Proj.junoview'}),log()];
  pres=null;BROKEN='';FLAT.Proj.push({deck:'Proj - Gamma'});
  await folderFormWrite('Proj',{name:'Proj.junoview'});
  out.nobody=log();
  /* What a file carries of the versions is a setting like the
     other two -- a change takes the whole folder with it; what a browser
     starts with adds nothing to what is remembered */
  ONCE=true;INDENT=false;folderFormSet('Proj','10');
  out.vers=[folderFormNow(),folderFormDue('Proj')];
  VERS='none';out.vers.push(folderFormNow(),folderFormDue('Proj'));
  VERS='all';out.vers.push(folderFormNow(),folderFormDue('Proj'));
  console.log(JSON.stringify(out));
})();
"""


def test_a_project_follows_a_change_of_the_settings_whole():
    """A project's files are written one at a time, each when it is
    saved, and File size's switches are read then: with Write each
    picture once turned off, one file of three changed its form and the
    older Junoview still refused the folder. A
    project remembers the settings its folder was last written whole
    with; a file of it written under other settings takes the rest of
    the folder with it. The shipped functions, run."""
    if js_engine() is None:
        pytest.skip("no JS engine")
    from test_collections import _node
    src = assets.deck_js()
    got = _node("var SCOPE='proj:C:/p';\n"
                + lift_var(src, "FOLDER_FORM_KEY") + "\n"
                + "\n".join(lift_fn(src, n) for n in (
                    "folderFormAll", "folderFormNow", "folderFormOf",
                    "folderFormSet", "folderFormDue", "folderFormWrite",
                    "folderFormFollow"))
                + FORMS)
    assert got["dflt"] == ["10", "10", False]
    assert got["quiet"] == [[], "{}"]
    assert got["due"] == ["00", True, True, False, False]
    # (the file on screen is Alpha: the versions of the other are loaded
    # before the folder is written)
    beta = "versions of Proj - Beta"
    assert got["followed"] == [
        ["allowed? Proj.junoview", beta, "every file of Proj as 00"],
        '{"Proj":"00"}', False, True]
    assert got["once"] == []
    assert got["refused"] == [["allowed? Proj.junoview"], True]
    # (a save somebody pressed says what the save did besides)
    assert got["asked"] == [
        ["asked Proj.junoview", beta, "every file of Proj as 11",
         "toast Every file in the folder of the project “Proj” is written "
         "again, with the settings of File size"], "11", False]
    # (back as nothing remembered is taken to be: the entry goes)
    assert got["together"] == [
        ["allowed? Proj.junoview", beta, "every file of Proj as 10"],
        "{}", []]
    assert got["none"] == []
    # the versions: one presentation at a time, never the one on screen;
    # a store that will not answer does not stop the write
    assert got["wrote"] == [3, ["versions of Proj - Alpha",
                                "every file of Proj as 00"]]
    assert got["nobody"] == [
        "versions of Proj - Alpha", "versions of Proj - Beta",
        "versions of Proj - Gamma", "every file of Proj as 00"]
    # each is loaded with the presentation its file is written for, and the
    # choice of versions is a third setting the folder follows
    assert got["vers"] == ["10", False, "10n", True, "10a", True]
    # the three writers of a project's files ask: the save of the file on
    # screen, a file written while another is on screen, and the group
    # file's own write. A write of every file remembers the settings
    assert "folderFormFollow(savedName,silent);" in src
    assert "folderFormFollow(nm,true);" in src
    assert "if(folderFormDue(n)) return folderFormWrite(n,h);" in src
    assert "return ok?folderFormWrite(bn,h):null;});" in src
    whole = lift_fn(src, "folderWriteAll")
    assert "var form=folderFormNow();" in whole
    assert "if(!onlyGroup) folderFormSet(nm,form);" in whole
    # The versions are loaded before folderWriteAll, never inside it. A
    # first Save into a project's folder waits for folderWriteAll
    # (folderHomeFile), and the version that Save keeps is in the history's
    # queue waiting for the Save (snapTake, gated on the write). A load
    # queued from inside folderWriteAll is behind that version, so the Save
    # would wait for a load that waits for the Save.
    assert "hfLoad" not in whole and "histRun" not in whole
    home = lift_fn(src, "folderHomeFile")
    assert "return folderWriteAll(bn,dh).then(function(){" in home
    assert "folderFormWrite" not in home
    take = lift_fn(src, "snapTake")
    assert "return histRun(function(){" in take
    assert "return gate.then(function(ok){" in take
    assert "if(savedHist) snapTake('saved',savedHist,op);" in src
    # the key is the page's own, beside the folders' names, and no name
    # a presentation kept in this browser could have
    assert lift_var(src, "FOLDER_FORM_KEY") == (
        "var FOLDER_FORM_KEY='jv-foldform:'+SCOPE;")


def test_the_door_the_dialog_and_every_writer():
    js = assets.deck_js()
    html = (Path(assets.__file__).parent / "html" / "deck.html").read_text(
        encoding="utf-8")
    # the row: an icon and words, in the Save control's own menu
    menu = html.split('id="target-menu"')[1].split(
        '<span class="dc-savegrp qat-playgrp">')[0]
    assert ('<button class="dc-mi" id="sv-size"' in menu
            and '><i data-ic="doc"></i> File size</button>' in menu)
    # the dialog: built hidden, inside the editor, before the question
    assert '<div class="aa-dlg" id="fsz-dlg" hidden role="dialog"' in html
    assert html.index('id="fsz-dlg"') < html.index('id="ask-dlg"')
    assert html.index('id="fsz-dlg"') > html.index('id="pz-dlg"')
    assert '<i data-ic="reload"></i> Refresh</button>' in html
    # Escape and Enter are the shared dialog keys
    assert "+'#fsz-dlg,'   /* File size */" in js
    # wired from the boot sequence, and found by the command search
    boot = (Path(assets.__file__).parent / "js" / "deck"
            / "99-boot.js").read_text(encoding="utf-8")
    assert "  fszBoot();" in boot
    assert "add($('#sv-size'),'Save ▾',null,null);" in js
    assert "'sv-size':'file size how big megabytes mb" in js
    # weighed when it opens, on Refresh and on a switch -- nowhere else
    # (its declaration, fszOpen, and a switch's change)
    assert js.count("fszWeigh()") == 3
    assert "rf.addEventListener('click',fszWeigh)" in js
    assert js.count("fszMeasure()") == 2    # its declaration, and fszWeigh
    # every writer of a file asks the switches; live share does not
    # (a file, the deck inside a standalone page, and File size's weighing)
    assert js.count("fszOpts({") == 3
    assert ":deckFileText(fszOpts({hist:1,safe:1,swap:swap}),d);" in js
    assert "deckFileText(fszOpts({noComments:1,safe:1}))" in js
    assert "deckFileText(null,pres)" in js
    # ...and every reader goes through the one unpacker
    assert "return deckUnpack(JSON.parse(t));" in lift_fn(
        js, "parseDeckText")
    # the command search: by the words people ask with, and by none that
    # is another command's ("indent" put File size above Indent)
    words = js.split("'sv-size':'")[1].split(",\n    'mi-live'")[0]
    for other in ("indent", "history", "compact", "duplicate", "version"):
        assert other not in words, other
    # focus goes back to Save's arrow, which opened the menu the row is in
    assert "fszOpen($('#dc-target'));" in js
    assert ("if(was&&from&&dlgShown(from))\n"
            "      try{from.focus({preventScroll:true});}catch(e){}"
            ) in lift_fn(js, "fszClose")


# ---- Reader and importer limits ----

def test_the_page_and_a_saved_files_own_script_find_the_block_by_either_id():
    js = assets.deck_js()
    # one function says which id a block has, from the text that goes in
    # the block, and both writers of a block ask it
    assert js.count("deckBlock(") == 3      # its declaration and the two
    assert "+'</'+'script>'+deckBlock(json)" in lift_fn(
        js, "junoviewFileHtml")
    assert ("        +deckBlock(deckFileText(fszOpts({noComments:1,safe:1})))"
            "\n        +'</body></html>';") in js
    assert 'id="junoview-data(?:-2)?">' in lift_fn(js, "parseDeckText")
    got = _run(r"""
var p='{"junoview":2,"decks":[]}',q='{\n  "junoview": 2,\n  "decks": []\n}';
emit([deckBlockTag(p),deckBlockTag(q),deckBlockTag('{"junoview":1}'),
  deckBlockTag('{"junoview":22}'),deckBlockTag('[{"junoview":2}]'),
  deckBlockTag('{"x":{"junoview":2}}'),deckBlock(p)]);""")
    two = '<script type="application/json" id="junoview-data-2">'
    one = '<script type="application/json" id="junoview-data">'
    assert got == [two, two, one, one, one, one,
                   two + "\n" + '{"junoview":2,"decks":[]}' + "\n</script>"]
    assert deck_pack.block_tag(True) == two
    assert deck_pack.block_tag(False) == one
    for tag in (one, two):
        m = deck_pack.BLOCK_RE.search("<html>" + tag + "\n{}\n</script>")
        assert m is not None and m.group(1) == tag and m.group(2) == "\n{}\n"
    # the script a saved file carries looks for form 2's block first
    assert ("var data=$('junoview-data-2')||$('junoview-data');"
            in assets.saved_file_js())
    import test_a_saved_file_opens_its_presentation as saved
    stub = saved._STUB
    saved._STUB = stub.replace("el('junoview-data',", "el('junoview-data-2',")
    assert saved._STUB != stub
    try:
        got = saved._run(saved.WEB, """
          DOM['jv-open'].ls.click();
          /* a Junoview from before form 2 says it is ready, and no more */
          handlers.message({source:win,data:{junoview:'ready'}});
          var older={sent:sent.length,msg:DOM['jv-open-msg'].textContent,
            cls:DOM['jv-open-msg'].className};
          /* asked again, of a Junoview that reads the form */
          DOM['jv-open'].ls.click();
          handlers.message({source:win,data:{junoview:'ready',reads:2}});
          console.log(JSON.stringify({older:older,sent:sent}));""")
    finally:
        saved._STUB = stub
    # the file is not handed to a Junoview that cannot read it -- which
    # would refuse it in its own tab -- and the file's page says why
    assert got["older"] == {
        "sent": 0, "cls": "jv-msg jv-warn",
        "msg": "The Junoview at junoview.com is an older Junoview, which "
               "does not open this file. Reload the Junoview at "
               "junoview.com, then press Open in Junoview again."}
    assert len(got["sent"]) == 1
    assert json.loads(got["sent"][0][0]["text"])[
        "presentations"][0]["name"] == "T"
    # this Junoview says what it reads when it says it is ready
    assert "src.postMessage({junoview:'ready',reads:2},'*');" in lift_fn(
        js, "handoffReady")


MAP_SHIM = r"""
/* the packer's Map, watched: what it is keyed by */
var KEYS=[],RealMap=Map;
Map=function(){
  var m=new RealMap();
  return {get:function(k){KEYS.push(k);return m.get(k);},
    set:function(k,v){m.set(k,v);return this;}};
};
var A='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
function pic(seed,len){
  var x=seed*2654435761%2147483647,a=[],k;
  for(k=0;k<len;k++){x=(x*1103515245+12345)&0x7fffffff;a.push(A[(x>>8)%64]);}
  return 'data:image/png;base64,'+a.join('');
}
"""


def test_the_packer_does_not_key_its_table_by_the_pictures():
    """Thousands of long strings of one length -- frames of one size --
    made the packer quadratic: the engine hashes a string over 16,383
    characters by its length alone, so a Map keyed by the pictures put
    them all in one bucket (10,000 took 4.6 s where the old writer took
    0.4). The table is found by a short key now; here the Map is watched
    for what it is asked."""
    got = _run(MAP_SHIM + r"""
var pk=fszPacker(),n=120,len=17000,i,names=[],again=[];
for(i=0;i<n;i++) names.push(pk.enc(pic(i+1,len)));
/* the same pictures as other string objects: the same entries */
for(i=0;i<n;i++) again.push(pk.enc(pic(i+1,len)));
var keys={};KEYS.forEach(function(k){keys[k]=1;});
/* strings that differ only where the key does not look are still told
   apart: compared whole within the key */
var a=pic(7,len),b=a.slice(0,40)+(a[40]==='A'?'B':'A')+a.slice(41);
var pk2=fszPacker();
emit({entries:pk.tab.length,same:JSON.stringify(names)===JSON.stringify(again),
  distinct:Object.keys(keys).length,
  longest:Math.max.apply(null,KEYS.map(function(k){return String(k).length;})),
  typ:typeof KEYS[0],apart:[pk2.enc(a),pk2.enc(b),pk2.enc(a)],
  uses:pk.use[0].every(function(u){return u===2;})});""")
    assert got["entries"] == 120 and got["same"] is True
    assert got["uses"] is True
    # every picture has a key of its own, and no key is a picture
    assert got["distinct"] == 120
    assert got["typ"] == "string" and got["longest"] < 200
    assert got["apart"] == [N + "0;", N + "1;", N + "0;"]


def test_the_live_server_refuses_a_saved_files_text_at_its_door(tmp_path):
    """A live presentation is sent with every string where it is used.
    The door unpacked a saved file's text for a caller the editor never
    is -- before the sign-in check, and with nothing bounding what came
    out: a 1 MB request with no sign-in cost the server 1.4 GB."""
    import tracemalloc
    one = {"junoview": 1, "presentations": [
        {"name": "talk", "slides": [{"sid": "s0", "annots": [
            {"k": "image", "x": 1, "y": 2, "src": PIC}]}]}]}
    plain = json.dumps(one)
    assert live._deck_ok(plain) is None          # the editor's own text
    entry = "data:image/png;base64," + "A" * 1_000_000
    names = json.dumps((N + "0;") * 400)
    for key in ("decks", "presentations"):
        bomb = ('{"junoview":2,"' + key + '":[{"name":"t","slides":[{"sid":'
                '"s","annots":[{"k":"text","html":' + names + '}]}]}],'
                '"strings":[' + json.dumps(entry) + ']}')
        for text in (bomb, deck_pack.dumps(one)):
            with pytest.raises(live.LiveError) as e:
                live._deck_ok(text)
            assert e.value.status == 400
            assert "a saved file" in str(e.value)
        # ...at the door itself, for a caller with no room and no
        # sign-in: turned away for the form, having built nothing
        store = live.LiveStore(tmp_path / key)
        tracemalloc.start()
        try:
            with pytest.raises(live.LiveError) as e:
                store.put_deck("no-such-room", "not-a-sign-in",
                               {"deck": bomb, "base": 0})
            _now, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        assert e.value.status == 400
        assert peak < 20 * len(bomb), peak      # it was 1,400 times
        with pytest.raises(live.LiveError) as e:
            store.create(store.host_key, "t", bomb, {"mode": "link"})
        assert e.value.status == 400
    src = Path(live.__file__).read_text(encoding="utf-8")
    assert "deck_pack.unpack" not in src and "deck_pack.dumps" not in src


def _named(n: int, entry: str, key: str = "decks") -> dict:
    """A form 2 file whose one entry is named `2 * n` times: `n` pictures
    and `n` times inside one string."""
    return {"junoview": 2, key: [{"name": "t", "slides": [{"annots": (
        [{"k": "image", "src": N + "0;"} for _ in range(n)]
        + [{"k": "text", "html": "<p>" + (N + "0;") * n + N + N + "</p>",
            "text": N + "9;" + N + "x"}])}]}], "strings": [entry]}


def test_a_reader_with_a_limit_refuses_a_table_named_too_often(tmp_path):
    """What a form 2 file unpacks to is its entries times their names,
    which the file's own size does not bound. A reader of a file it has
    no reason to trust passes the most it will take."""
    entry = "x" * 5000
    b = _named(100, entry)
    text = json.dumps(b)
    assert len(text) < 2 * 5000 + 100 * 60
    # at the limit, read; one character past it, refused -- before
    # anything is changed. A NUL written twice and a name of nothing
    # bring nothing back
    at = 200 * 5000
    ok = deck_pack.unpack(json.loads(text), limit=at)
    assert ok["junoview"] == 1
    a = ok["presentations"][0]["slides"][0]["annots"]
    assert a[0]["src"] is entry or a[0]["src"] == entry
    assert a[-1]["html"] == "<p>" + entry * 100 + N + "</p>"
    assert a[-1]["text"] == N + "x"
    for key in ("decks", "presentations"):
        x = json.loads(json.dumps(_named(100, entry, key)))
        with pytest.raises(deck_pack.TooLarge, match="too large to open"):
            deck_pack.unpack(x, limit=at - 1)
        assert x == _named(100, entry, key)
    assert issubclass(deck_pack.TooLarge, ValueError)
    # no limit unless one is asked for: a script reading its own file
    assert deck_pack.unpack(json.loads(text))["junoview"] == 1
    assert deck_pack.loads(text, at)["junoview"] == 1
    with pytest.raises(deck_pack.TooLarge):
        deck_pack.loads(text, at - 1)
    page = deck_pack.block_tag(True) + text.replace("</", "<\\/") \
        + "</script>"
    assert deck_json(page, at)["junoview"] == 1
    with pytest.raises(deck_pack.TooLarge):
        deck_json(page, at - 1)
    # a project folder read by the desktop app: a file past the limit
    # stops the read and is named -- not left out of the project
    folder = tmp_path / "P.junoview"
    folder.mkdir()
    (folder / "big.junoview.html").write_text(page, encoding="utf-8")
    assert len(folder_bundle(folder)["presentations"]) == 2
    assert len(folder_bundle(folder, limit=at)["presentations"]) == 2
    with pytest.raises(deck_pack.TooLarge, match=r"^big\.junoview\.html: "):
        folder_bundle(folder, limit=at - 1)
    # the app passes its own: sixteen times the largest file it opens,
    # which a real file's pictures, each back on every slide, come
    # nowhere near and a megabyte named a million times does not pass
    assert routes.DECK_FILE_CAP == 64 * 1024 * 1024
    assert routes.DECK_UNPACKED_CAP == 16 * routes.DECK_FILE_CAP
    # ...and the number is the package's, where the loader and the
    # command line read it too
    assert routes.DECK_UNPACKED_CAP is deck_pack.UNPACKED_CAP
    src = Path(routes.__file__).read_text(encoding="utf-8")
    assert "if f.stat().st_size > DECK_FILE_CAP:" in src


def _calls(tree: ast.AST, names: set[str]):
    """Every call of one of `names` in a module: (name, line, has a
    second argument or a ``limit=``)."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        name = f.id if isinstance(f, ast.Name) else \
            f.attr if isinstance(f, ast.Attribute) else ""
        if name in names:
            yield name, node.lineno, (
                len(node.args) >= 2
                or any(k.arg == "limit" for k in node.keywords))


def test_every_reader_in_the_package_passes_a_limit():
    """Every reader passes ``unpack`` a limit: a deck file beside a
    notebook, the command line's --deck, and ``as_presentations`` itself.
    Read from the source, so a reader added later is asked the same
    question: the only calls with no limit are the two a script makes on
    a file of its own, ``Deck`` and ``validate_deck``."""
    pkg = Path(deck_pack.__file__).resolve().parent.parent
    names = {"unpack", "deck_json", "folder_bundle"}
    bare = []
    for f in sorted(pkg.rglob("*.py")):
        if f.name == "deck_pack.py":
            continue
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for name, _line, limited in _calls(tree, names):
            if not limited:
                bare.append((f.relative_to(pkg).as_posix(), name))
    assert sorted(bare) == [("notebook/deck_api.py", "unpack"),
                            ("notebook/deck_schema.py", "unpack")], bare
    # (the scan sees a call: it found the ones this file knows are there)
    seen = {(f.relative_to(pkg).as_posix(), name)
            for f in pkg.rglob("*.py") if f.name != "deck_pack.py"
            for name, _l, _ok in _calls(
                ast.parse(f.read_text(encoding="utf-8")), names)}
    assert {("notebook/loader.py", "deck_json"), ("cli.py", "deck_json"),
            ("server/routes.py", "folder_bundle"),
            ("notebook/presentations.py", "unpack")} <= seen
    # as_presentations unpacks under the package's limit unless told
    import inspect
    assert inspect.signature(as_presentations).parameters[
        "limit"].default is deck_pack.UNPACKED_CAP
    entry = "x" * 5000
    at = 200 * 5000
    crafted = json.loads(json.dumps(_named(100, entry)))
    assert len(as_presentations(crafted, at)) == 1
    with pytest.raises(deck_pack.TooLarge):
        as_presentations(crafted, at - 1)
    assert crafted == _named(100, entry)         # handed in, kept
    assert len(as_presentations(crafted, None)) == 1


def _bomb(names: int = 300, size: int = 200_000) -> dict:
    """A form 2 object of a few hundred kilobytes that unpacks to
    `names` times `size`: one entry, named inside one text box's html."""
    return {"junoview": 2, "decks": [{"name": "t", "slides": [
        {"layout": "blank", "annots": [
            {"k": "text", "x": 1, "y": 1, "w": 5,
             "html": "x" + (N + "0;") * names}]}]}],
        "strings": ["data:image/png;base64," + "A" * size]}


def _peak(fn):
    """What `fn` returns, and the most memory it held at once."""
    import tracemalloc
    tracemalloc.start()
    try:
        got = fn()
        return got, tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def test_what_is_never_written_packed_is_never_unpacked(tmp_path):
    """A notebook's own metadata and the desktop app's project file keep
    their presentations as a plain list, since no Junoview writes form 2
    there. ``as_presentations`` must not unpack a form 2 object wherever it
    meets one, with no limit: a 1 MB notebook dropped on the desktop app,
    its metadata one megabyte named three hundred times, would cost the
    app's server 2.1 GB. Found there, form 2 is not read: no
    presentations."""
    import threading
    import urllib.error
    import urllib.request
    from http.server import ThreadingHTTPServer

    from junoview.notebook.parser import parse_notebook
    from junoview.notebook.presentations import plain_presentations
    from junoview.server.state import _PROJECT_FILE, _AppState
    from junoview.web import _example_decks

    bomb = _bomb()
    size = len(json.dumps(bomb))
    unpacked = 300 * 200_000
    assert size < 250_000 and unpacked == 60_000_000
    nb = {"cells": [{"cell_type": "markdown", "metadata": {},
                     "source": ["# T"]}],
          "metadata": {"semantic": {"presentations": bomb}},
          "nbformat": 4, "nbformat_minor": 5}
    # a notebook's metadata: the notebook opens, with no presentations,
    # having built nothing the size of what the names ask for
    doc, peak = _peak(lambda: parse_notebook(json.loads(json.dumps(nb))))
    assert doc.presentations == [] and len(doc.sections) == 1
    assert peak < unpacked // 10, peak
    assert _example_decks(json.dumps(nb)) == []
    got, peak = _peak(lambda: plain_presentations(bomb))
    assert got == [] and peak < 100_000, peak
    # ...in either shape of the form, and a plain list is read as it was
    older = dict(bomb, presentations=bomb["decks"])
    del older["decks"]
    assert plain_presentations(older) == []
    plain = [{"name": "talk", "slides": [{"layout": "blank"}]}]
    assert plain_presentations(plain) == as_presentations(plain)
    assert plain_presentations({"presentations": plain}) \
        == as_presentations(plain)
    assert [p["name"] for p in plain_presentations(plain)] == ["talk"]

    # the project file: the app starts, with no presentations from it
    root = tmp_path / "proj"
    root.mkdir()
    (root / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": bomb, "open": [], "recent": []}), encoding="utf-8")
    st, peak = _peak(lambda: _AppState(root))
    assert st.presentations == [] and peak < unpacked // 10, peak

    # The app's own server, over HTTP: a notebook the page read (a
    # dropped file, a link), and a save
    (root / _PROJECT_FILE).write_text(json.dumps(
        {"presentations": plain, "open": [], "recent": []}),
        encoding="utf-8")
    st = _AppState(root)
    assert [p["name"] for p in st.presentations] == ["talk"]
    srv = ThreadingHTTPServer(("127.0.0.1", 0), routes._make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def post(path, body):
        req = urllib.request.Request(
            f"http://127.0.0.1:{srv.server_address[1]}{path}?t={st.token}",
            data=json.dumps(body).encode(), method="POST",
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    try:
        (code, answer), peak = _peak(lambda: post(
            "/api/parse", {"name": "x.ipynb", "text": json.dumps(nb)}))
        assert code == 200 and len(answer) < size, (code, len(answer))
        assert peak < unpacked // 10, peak
        # a save whose presentations are a saved file's data is refused,
        # and the project keeps what it had (taken for no presentations,
        # the save would have emptied the project file)
        for body in (bomb, older):
            (code, answer), peak = _peak(lambda b=body: post(
                "/api/save", {"presentations": b}))
            assert code == 400, (code, answer[:200])
            assert "not as a saved file's data" in json.loads(answer)["error"]
            assert peak < unpacked // 10, peak
        assert [p["name"] for p in st.presentations] == ["talk"]
        assert json.loads((root / _PROJECT_FILE).read_text(
            encoding="utf-8"))["presentations"][0]["name"] == "talk"
        # ...and a save as the page sends one is taken as it always was
        code, answer = post("/api/save", {"presentations": plain + [
            {"name": "second", "slides": []}]})
        assert code == 200 and json.loads(answer)["ok"] is True
        assert [p["name"] for p in st.presentations] == ["talk", "second"]
    finally:
        srv.shutdown()
        srv.server_close()


def test_a_deck_file_beside_a_notebook_is_read_with_the_limit(
        tmp_path, monkeypatch, capsys):
    """The app and the command line open a notebook's deck files with the
    notebook (``<name>.junoview.html`` beside it, ``--deck``, ``--embed``).
    Each is a file somebody handed over: read with the limit the folder
    reader was given, where it was read with none."""
    from junoview import cli
    from junoview.notebook import loader, presentations

    entry = "x" * 5000
    at = 200 * 5000
    page = deck_pack.block_tag(True) + json.dumps(_named(100, entry)) \
        .replace("</", "<\\/") + "</script>"
    nb = {"cells": [{"cell_type": "markdown", "metadata": {},
                     "source": ["# T"]}], "metadata": {},
          "nbformat": 4, "nbformat_minor": 5}
    (tmp_path / "nb.ipynb").write_text(json.dumps(nb), encoding="utf-8")
    side = tmp_path / "nb.junoview.html"
    side.write_text(page, encoding="utf-8")
    other = tmp_path / "other.ipynb"
    other.write_text(json.dumps(nb), encoding="utf-8")

    # (a download is named after the presentation, not the notebook: a
    # file beside a notebook that no notebook there is named like)
    lab = tmp_path / "lab"
    lab.mkdir()
    (lab / "analysis.ipynb").write_text(json.dumps(nb), encoding="utf-8")
    (lab / "Lab meeting.junoview.html").write_text(page, encoding="utf-8")

    for mod in (loader, cli, presentations):
        monkeypatch.setattr(mod, "UNPACKED_CAP", at)
    # at the limit the file is the notebook's presentation
    doc = loader.load_doc(tmp_path / "nb.ipynb")
    assert [p["name"] for p in doc.presentations] == ["t"]
    assert loader.load_doc(other, deck_path=side).presentations
    assert loader.load_doc(lab / "analysis.ipynb").presentations

    for mod in (loader, cli, presentations):
        monkeypatch.setattr(mod, "UNPACKED_CAP", at - 1)
    # one character past it, the reader says why -- for the file named
    # after the notebook and for one asked for by name, as for a file
    # of either kind that cannot be read...
    with pytest.raises(deck_pack.TooLarge, match="too large to open"):
        loader.load_doc(tmp_path / "nb.ipynb")
    with pytest.raises(deck_pack.TooLarge, match="too large to open"):
        loader.load_doc(other, deck_path=side)
    # ...and a download that only sits beside the notebook is left out,
    # as one that cannot be read is, and the notebook opens
    doc = loader.load_doc(lab / "analysis.ipynb")
    assert doc.presentations == [] and len(doc.sections) == 1
    # the command line: one notebook (the loader's read), several (its
    # own), and --embed-deck, which leaves the notebook as it was
    out = tmp_path / "out.html"
    assert cli.main([str(other), "--deck", str(side), "-o", str(out)]) == 1
    assert "too large to open" in capsys.readouterr().err
    assert cli.main([str(other), str(lab / "analysis.ipynb"), "--deck",
                     str(side), "-o", str(out)]) == 1
    assert "too large to open" in capsys.readouterr().err
    assert not out.exists()
    was = other.read_bytes()
    with pytest.raises(deck_pack.TooLarge):
        presentations.embed_deck(other, side)
    assert other.read_bytes() == was


def test_the_public_readers_take_a_form_2_object_as_the_decks_it_holds():
    """``validate_deck(json.loads(text))`` was DECK-FORMAT.md's own
    recipe, and on a file written each picture once it checked the names
    (and, the presentations being under ``decks`` now, would check
    nothing). Handed the file's own JSON, the two public functions read
    the decks it holds -- from a copy."""
    obj = {"junoview": 1, "presentations": [
        {"name": "talk", "slides": [
            {"layout": "blank", "sid": "s0", "annots": [
                {"k": "image", "x": 60, "y": 20, "w": 20, "h": 35,
                 "src": PIC},
                {"k": "text", "x": 8, "y": 8, "w": 50, "text": "t" * 3000}]},
            {"layout": "blank", "sid": "s1", "annots": [
                {"k": "image", "x": "left", "y": 20, "w": 20, "h": 35,
                 "src": PIC}]}],
         "emb": {"fig": {"title": "T", "kind": "figure", "html": HTML}},
         "media": {"m1": {"src": PIC2, "mime": "video/mp4"}}}]}
    packed = json.loads(deck_pack.dumps(obj))
    assert "decks" in packed and "presentations" not in packed
    was = json.dumps(packed)
    decks = as_presentations(packed)
    assert json.dumps(packed) == was             # what was handed in, kept
    assert decks == as_presentations(obj) and len(decks) == 1
    assert decks[0]["slides"][0]["annots"][0]["src"] == PIC
    assert decks[0]["slides"][0]["annots"][1]["text"] == "t" * 3000
    assert decks[0]["emb"]["fig"]["html"] == HTML
    assert decks[0]["media"]["m1"]["src"] == PIC2
    found = validate_deck(packed)
    assert json.dumps(packed) == was
    assert found == validate_deck(obj)
    # (the wrong `x` is reported where it is: on a slide of a deck)
    assert any(p.path.startswith("presentations[0].slides[1]")
               for p in found), found
    # a damaged table is said, never raised
    broken = json.loads(was)
    broken["strings"] = "not a table"
    assert validate_deck(broken) == validate_deck(
        deck_pack.unpack(json.loads(json.dumps(broken))))
    # the format's own page gives a recipe that reads a file's text
    md = (Path(__file__).resolve().parent.parent
          / "DECK-FORMAT.md").read_text(encoding="utf-8")
    assert "validate_deck(deck_json(text))" in md
    assert "validate_deck(json.loads(text))" not in md


def test_a_python_save_writes_half_an_emoji_on_every_path(tmp_path):
    """A lone surrogate -- half an emoji, which a slice of text can leave
    -- is written as its escape, as the page writes one. The page and the
    packed text did; a bare ``.junoview`` in the older form, and a
    notebook, raised from the write, which had emptied the file first."""
    lone = "half \ud83d of an emoji"
    doc = {"junoview": 1, "presentations": [{"name": "talk", "slides": [
        {"sid": "s0", "annots": [
            {"k": "text", "x": 1, "y": 2, "w": 30, "text": lone},
            {"k": "image", "x": 1, "y": 2, "w": 9, "h": 9, "src": PIC}]},
        {"sid": "s1", "annots": [
            {"k": "image", "x": 1, "y": 2, "w": 9, "h": 9, "src": PIC}]}]}]}

    def page(once: bool) -> str:
        return ("<html>" + deck_pack.block_tag(once) + "\n"
                + deck_pack.script_safe(deck_pack.dumps(doc, once=once))
                + "\n</script></html>\n")

    nb = {"cells": [], "metadata": {"semantic": {
        "presentations": doc["presentations"]}}, "nbformat": 4,
        "nbformat_minor": 5}
    files = {
        "bare.junoview": json.dumps(doc),
        "bare-packed.junoview": deck_pack.dumps(doc),
        "page.junoview.html": page(False),
        "page-packed.junoview.html": page(True),
        "list.deck.json": json.dumps(doc["presentations"]),
        "one.deck.json": json.dumps(doc["presentations"][0]),
        "talk.ipynb": json.dumps(nb),
    }
    for name, text in files.items():
        for pack in (None, False, True):
            p = tmp_path / f"{pack}-{name}"
            p.write_text(text, encoding="utf-8", newline="\n")
            d = Deck.open(p)
            assert d.slide(1).items[0].text == lone
            d.slide(1).items[0].place(x=40)
            d.save(pack=pack)
            back = Deck.open(p)
            assert back.slide(1).items[0].text == lone, (name, pack)
            assert back.slide(1).items[0].raw["x"] == 40.0, (name, pack)
            assert back.slide(2).items[0].raw["src"] == PIC, (name, pack)
            # nothing but the file is left where the file is
            assert [f.name for f in tmp_path.iterdir()
                    if f.name.startswith(f"{pack}-{name}")] == [p.name]
        assert "\\ud83d" in d.to_json()


def test_a_save_that_fails_leaves_the_file_as_it_was(tmp_path, monkeypatch):
    """The text goes to a new file beside the target, which is moved over
    the target only once it is whole."""
    from junoview import _write
    doc = {"junoview": 1, "presentations": [{"name": "talk", "slides": [
        {"sid": "s0", "annots": [
            {"k": "text", "x": 1, "y": 2, "w": 30, "text": "words"}]}]}]}
    p = tmp_path / "talk.junoview"
    p.write_text(json.dumps(doc), encoding="utf-8")
    was = p.read_bytes()
    # text that UTF-8 cannot hold: the write itself fails
    with pytest.raises(UnicodeEncodeError):
        _write.replace_text(p, "half \ud83d")
    assert p.read_bytes() == was
    assert [f.name for f in tmp_path.iterdir()] == ["talk.junoview"]
    # the move fails (the two are on different disks, say): the file is
    # as it was, and the new file is gone
    d = Deck.open(p)
    d.slide(1).items[0].text = "changed"

    def held(*_a, **_k):
        raise PermissionError("the file is in use")

    def apart(*_a, **_k):
        import errno
        raise OSError(errno.EXDEV, "cross-device link")

    with monkeypatch.context() as m:
        m.setattr(_write.os, "replace", apart)
        with pytest.raises(OSError, match="cross-device"):
            d.save()
    assert p.read_bytes() == was
    assert [f.name for f in tmp_path.iterdir()] == ["talk.junoview"]
    # ...and so is a file that was not there and may not be moved into
    # place: there is no file to write into instead
    with monkeypatch.context() as m:
        m.setattr(_write.os, "replace", held)
        with pytest.raises(PermissionError):
            _write.replace_text(tmp_path / "never.junoview", "text")
    assert [f.name for f in tmp_path.iterdir()] == ["talk.junoview"]
    # ...and when nothing fails, the file is the new text, LF-ended, and
    # a file that was not there is made
    d.save()
    assert Deck.open(p).slide(1).items[0].text == "changed"
    assert b"\r" not in p.read_bytes()
    d.save(tmp_path / "new.junoview")
    assert Deck.open(tmp_path / "new.junoview").slide(1).items[0].text \
        == "changed"
    assert sorted(f.name for f in tmp_path.iterdir()) == [
        "new.junoview", "talk.junoview"]
    src = Path(Deck.open.__code__.co_filename).read_text(encoding="utf-8")
    assert "replace_text(target, text)" in src
    assert ".write_text(" not in src
    # a file marked read-only is refused as opening it for writing
    # refused it -- not replaced by the move, and with nothing left
    # beside it (on Windows the move failed and left the new file there,
    # read-only too)
    import os
    import stat
    ro = tmp_path / "kept.junoview"
    ro.write_text(json.dumps(doc), encoding="utf-8")
    kept = ro.read_bytes()
    os.chmod(ro, stat.S_IREAD)
    try:
        if not os.access(ro, os.W_OK):       # (root may write anything)
            with pytest.raises(PermissionError):
                Deck.open(ro).save()
            assert ro.read_bytes() == kept
            assert sorted(f.name for f in tmp_path.iterdir()) == [
                "kept.junoview", "new.junoview", "talk.junoview"]
    finally:
        os.chmod(ro, stat.S_IREAD | stat.S_IWRITE)
    # ...and a new file that could not be moved into place is removed
    # though it already has the permissions of a read-only target (which
    # is not written where it is either: it may not be written)
    with monkeypatch.context() as m:
        m.setattr(_write.os, "access", lambda *_a, **_k: True)
        os.chmod(ro, stat.S_IREAD)
        m.setattr(_write.os, "replace", held)
        try:
            if not os.access(ro, os.W_OK):   # (root may write anything)
                with pytest.raises(PermissionError):
                    _write.replace_text(ro, "new text")
                assert ro.read_bytes() == kept
        finally:
            os.chmod(ro, stat.S_IREAD | stat.S_IWRITE)
    assert sorted(f.name for f in tmp_path.iterdir()) == [
        "kept.junoview", "new.junoview", "talk.junoview"]


def test_a_file_something_else_has_open_is_still_saved(tmp_path, monkeypatch):
    """Writing beside the file and moving the new file over it cannot be
    done on Windows while anything has the file open (a script, a viewer, an
    indexer), and ``Deck.save()`` would raise ``PermissionError``. Where the
    move is refused, the text, already written out whole, goes into the file
    where it is."""
    from junoview import _write
    doc = {"junoview": 1, "presentations": [{"name": "talk", "slides": [
        {"sid": "s0", "annots": [
            {"k": "text", "x": 1, "y": 2, "w": 30, "text": "one"}]}]}]}
    page = ("<html>" + deck_pack.block_tag(False) + "\n" + json.dumps(doc)
            + "\n</script></html>\n")

    def says(p: Path) -> str:
        return Deck.open(p).slide(1).items[0].text

    # the file held open by this very process, as a script holds one it is
    # still reading. (Where a move over an open file is allowed, the save
    # lands by the move.)
    for name, text in (("held.junoview", json.dumps(doc)),
                       ("held.junoview.html", page)):
        p = tmp_path / name
        p.write_text(text, encoding="utf-8", newline="\n")
        d = Deck.open(p)
        d.slide(1).items[0].text = "two"
        with open(p, encoding="utf-8") as reading:
            d.save()
            assert reading.read(1) in ("{", "<")
        assert says(p) == "two", name
        assert b"\r" not in p.read_bytes()
        assert sorted(f.name for f in tmp_path.iterdir()
                      if f.name.startswith(name)) == [name]

    # the same on any system, with the refusal stood in for: the move is
    # refused, the text is in the file, and nothing is left beside it
    p = tmp_path / "talk.junoview"
    p.write_text(json.dumps(doc), encoding="utf-8")
    listed = sorted(f.name for f in tmp_path.iterdir())

    def held(*_a, **_k):
        raise PermissionError(13, "the file is in use")

    with monkeypatch.context() as m:
        m.setattr(_write.os, "replace", held)
        d = Deck.open(p)
        d.slide(1).items[0].text = "three"
        d.save()
        assert says(p) == "three"
        assert sorted(f.name for f in tmp_path.iterdir()) == listed
        # text UTF-8 cannot hold still fails before the file is touched
        was = p.read_bytes()
        with pytest.raises(UnicodeEncodeError):
            _write.replace_text(p, "half \ud83d")
        assert p.read_bytes() == was
        assert sorted(f.name for f in tmp_path.iterdir()) == listed
    # a folder that takes no new file, around a file that may be written:
    # the same, with no new file to make
    with monkeypatch.context() as m:
        m.setattr(_write.tempfile, "mkstemp", held)
        d = Deck.open(p)
        d.slide(1).items[0].text = "four"
        d.save()
        assert says(p) == "four"
        was = p.read_bytes()
        with pytest.raises(UnicodeEncodeError):
            _write.replace_text(p, "half \ud83d")
        assert p.read_bytes() == was
        # ...and a file that is not there is not made by other means
        with pytest.raises(PermissionError):
            _write.replace_text(tmp_path / "never.junoview", "text")
    assert sorted(f.name for f in tmp_path.iterdir()) == listed
    src = Path(_write.__file__).read_text(encoding="utf-8")
    assert "except PermissionError:" in src


def test_the_apps_own_page_data_cannot_derail_its_script_block():
    """The app's page carries its presentations in a script block, and
    escaped the end tag only: a text box holding a comment's opening and
    then "script" put the parser where the block's own end tag is not
    one, and the page came up with no presentations. The same narrow
    escape as a saved file's data now."""
    words = "</script><!-- <script> a < b <SCRIPT x> <!doctype>"
    cfg = {"token": "t", "root": "C:/p", "presentations": [
        {"name": "talk", "slides": [{"annots": [
            {"k": "text", "text": words}]}]}]}
    body = app_data_json("app", cfg)
    assert "</" not in body and "<!" not in body
    assert "<script" not in body.lower()
    assert " a < b " in body                     # one byte, as it was
    assert json.loads(body)["project"]["presentations"][0]["slides"][0][
        "annots"][0]["text"] == words
    assert body == deck_pack.script_safe(body)
    # a page with nothing of the kind in it is byte for byte what it was
    plain = app_data_json("web", {"presentations": [{"name": "a < b"}]})
    assert plain == json.dumps(json.loads(plain), ensure_ascii=False)


def test_a_notebooks_own_page_data_cannot_derail_its_script_block(tmp_path):
    """The same fault in the same page's other block: a notebook's cards
    and its saved decks ride in a script block of each notebook's shell
    (render/items.py deck_payload), which escaped the end tag only."""
    from junoview.notebook.loader import load_doc
    from junoview.render.items import deck_payload
    from junoview.render.page import render_page
    words = "</script><!-- <script> a < b <SCRIPT x> <!doctype>"
    nb = {"cells": [
        {"cell_type": "markdown", "metadata": {},
         "source": "# A title with <!-- and <script> in it"},
        {"cell_type": "code", "metadata": {}, "execution_count": 1,
         "source": "x = '<!-- <script>'", "outputs": []}],
        "metadata": {"semantic": {"presentations": [
            {"name": "talk", "slides": [{"layout": "blank", "annots": [
                {"k": "text", "x": 5, "y": 5, "w": 50, "text": words}]}]}]}},
        "nbformat": 4, "nbformat_minor": 5}
    p = tmp_path / "nb.ipynb"
    p.write_text(json.dumps(nb), encoding="utf-8")
    doc = load_doc(p)
    body = deck_payload(doc)
    assert "</" not in body and "<!" not in body
    assert "<script" not in body.lower()
    data = json.loads(body)
    assert data["presentations"][0]["slides"][0]["annots"][0][
        "text"] == words
    # in the page: the block ends where its own end tag is
    page = render_page([doc])
    block = page.split('<script type="application/json" class="nb-data">',
                       1)[1].split("</script>", 1)[0]
    assert json.loads(block) == data
