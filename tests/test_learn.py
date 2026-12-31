"""The site's ready presentations: the files, their pages and the ways in.

``examples/learn/`` holds them, ``web_learn.py`` writes a page for each
beside the web build, and ``deck/68-learn.js`` opens one by its address. The
opening itself is driven in test_learn_in_a_browser.py. Here:

- every file is one Junoview reads, whole before anyone presses Run (each
  box keeps its answer), with a picture of each slide and one for a link;
- a page names its own presentation to a chat or a forum, sends a reader on
  to the slide the link says, and counts the visit once;
- a rebuild takes away what learn.json no longer lists and nothing else;
- the code that starts by itself is the site's own, letter for letter.
"""

from __future__ import annotations

import json
import re
import struct
import subprocess

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets, web_learn
from junoview.notebook import deck_pack
from junoview.notebook.deck_schema import validate_deck
from junoview.render.page import home_trail

SRC = web_learn.find_learn()
assert SRC is not None
TOLD = json.loads((SRC / "learn.json").read_text(encoding="utf-8"))
IDS = list(TOLD["presentations"])


def _deck(i: str) -> dict:
    assert SRC is not None
    return web_learn.read_deck(SRC / i / "deck.junoview")


def _annots(deck: dict):
    for n, s in enumerate(deck["slides"], 1):
        for a in s["annots"]:
            yield n, a


def _run_js(tmp_path, code):
    engine = js_engine()
    if engine is None:
        pytest.skip("JavaScript engine unavailable")
    cmd, env = engine
    script = tmp_path / "check.js"
    script.write_text(code, encoding="utf-8")
    result = subprocess.run(cmd + [str(script)], env=env,
                            capture_output=True, text=True,
                            encoding="utf-8", timeout=60)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip().splitlines()[-1])


# ---- the files ---------------------------------------------------------

@pytest.mark.parametrize("i", IDS)
def test_a_presentation_is_whole(i):
    assert SRC is not None
    deck = _deck(i)
    assert [p for p in validate_deck(deck) if p.level == "error"] == []
    pictures = {p.name for p in (SRC / i).glob("*.webp")}
    assert pictures == {f"{n}.webp" for n in
                        range(1, max(1, len(deck["slides"])) + 1)}
    for n, a in _annots(deck):
        where = f"{i}, slide {n}"
        if a["k"] == "code" and a.get("run"):
            # an error on show is one the slide is about
            assert a["out"].get("ok") or "Error" in a["out"]["t"], where
            assert a["out"].get("t") or a["out"].get("img"), where
            for im in a["out"].get("img") or []:
                assert im["k"] in deck["media"], where
        if a["k"] == "image":
            assert a.get("alt"), where


@pytest.mark.parametrize("i", [*IDS, *TOLD["projects"]])
def test_the_picture_a_link_shows_has_the_size_the_page_says(i):
    assert SRC is not None
    b = (SRC / i / "card.jpg").read_bytes()
    at = 2
    while True:
        mark, size = struct.unpack(">HH", b[at:at + 4])
        if 0xFFC0 <= mark <= 0xFFC2:
            break
        at += 2 + size
    assert struct.unpack(">HH", b[at + 5:at + 9]) == (630, 1200)


def test_the_list_names_what_there_is():
    assert SRC is not None
    files = {p.parent.name for p in SRC.glob("*/deck.junoview")}
    assert files == set(IDS)
    for p in TOLD["projects"].values():
        assert set(p["files"]) <= set(IDS)
    # a presentation outside a project is listed under a name of its own
    inside = {f for p in TOLD["projects"].values() for f in p["files"]}
    assert all(TOLD["presentations"][i].get("under")
               for i in set(IDS) - inside)
    # a last slide's way on leads to one of them
    for i in IDS:
        for to in re.findall(r'https://junoview\.com/learn/([^/"#]*)',
                             json.dumps(_deck(i))):
            assert to in IDS, f"{i} links to {to!r}"


# ---- the pages ---------------------------------------------------------

def test_a_page_is_about_its_own_presentation(tmp_path):
    names = web_learn.write_learn(tmp_path)
    assert names["numpy"] == "NumPy for environmental science"
    assert names["xarray"] == "xarray"
    assert set(names) == {*IDS, *TOLD["projects"]}
    for i, told in {**TOLD["presentations"], **TOLD["projects"]}.items():
        page = (tmp_path / "learn" / i / "index.html").read_text("utf-8")
        assert f"<title>{told['title']}</title>" in page
        for tag in (f'<meta property="og:title" content="{told["title"]}">',
                    '<meta property="og:image" '
                    f'content="https://junoview.com/learn/{i}/card.jpg">',
                    f'<link rel="canonical" '
                    f'href="https://junoview.com/learn/{i}/">'):
            assert tag in page, i
        assert "__" not in re.sub(r"<script.*?</script>", "", page,
                                  flags=re.S)
        # everything the page points at beside itself is there
        for to in re.findall(r'(?:src|href)="((?:\.\./)*[a-z0-9-]*/?'
                             r'[0-9a-z]+\.(?:webp|jpg))"', page):
            assert (tmp_path / "learn" / i / to).is_file(), (i, to)
    # without scripts: every slide's picture, each with its heading
    page = (tmp_path / "learn" / "numpy" / "index.html").read_text("utf-8")
    alts = re.findall(r'<img src="\d+\.webp"[^>]*alt="([^"]*)"', page)
    assert len(alts) == len(_deck("numpy")["slides"]) and all(alts)
    # the project holds its files' addresses and the line about it, and the
    # list has them all
    held = json.loads((tmp_path / "learn/xarray/deck.json").read_text("utf-8"))
    assert held == {"name": "xarray",
                    "about": TOLD["projects"]["xarray"]["about"],
                    "learn": TOLD["projects"]["xarray"]["files"]}
    top = (tmp_path / "learn" / "index.html").read_text("utf-8")
    assert all(f'<a href="{i}/">' in top for i in names)


def test_the_visit_is_counted_once_for_each_page(tmp_path):
    """The page of a presentation, or of a project, goes on to Junoview, so
    Junoview opens it out of sight to count: the tag itself would count the
    reader twice. The list stays where it is."""
    web_learn.write_learn(tmp_path)
    tag, script = web_learn._counter()
    assert tag in assets.web_loader()
    for i in (*IDS, *TOLD["projects"]):
        page = (tmp_path / "learn" / i / "index.html").read_text("utf-8")
        assert tag not in page and page.count(script) == 1
    page = (tmp_path / "learn" / "index.html").read_text("utf-8")
    assert page.count(tag) == 1 and script not in page


def test_a_link_goes_on_to_the_slide_it_names(tmp_path):
    script = re.search(r"<script>(.*)</script>", web_learn._go_on("numpy"),
                       re.S)
    assert script
    got = _run_js(tmp_path, r"""
function visit(hash,framed,held){
  var out={to:null,look:'',added:[],from:null},kept=held||{};
  var root={className:'',style:{}},doc={documentElement:root,
    referrer:framed?'https://junoview.com/':'https://forum.example/t/1',
    createElement:function(){return {setAttribute:function(){}};},
    head:{appendChild:function(s){out.added.push(s.src);}}};
  var win={};win.top=framed?{}:win;
  var loc={hash:hash,replace:function(u){out.to=u;}};
  var ses={getItem:function(k){return k in kept?kept[k]:null;},
    setItem:function(k,v){kept[k]=String(v);},
    removeItem:function(k){delete kept[k];}};
  new Function('window','location','document','sessionStorage',PAGE)(
    win,loc,doc,ses);
  out.look=root.style.background||'';out.from=doc.referrer;out.kept=kept;
  return out;
}
var there=visit('#7'),bare=visit(''),odd=visit('#javascript:1');
var seen=visit('',true,there.kept);
console.log(JSON.stringify({there:there,bare:bare,odd:odd,seen:seen}));
""".replace("PAGE", json.dumps(script.group(1))))
    assert got["there"]["to"] == "../../?l=numpy#/learn/numpy/s7"
    assert "url(7.webp)" in got["there"]["look"]
    assert got["there"]["added"] == []
    for k in ("bare", "odd"):
        assert got[k]["to"] == "../../?l=numpy#/learn/numpy"
        assert "url(1.webp)" in got[k]["look"]
    # out of sight: it counts, goes nowhere, and says where the reader
    # came from, once
    assert got["seen"]["to"] is None and len(got["seen"]["added"]) == 1
    assert got["seen"]["from"] == "https://forum.example/t/1"
    assert got["seen"]["kept"] == {}


def test_a_rebuild_keeps_to_what_is_listed(tmp_path):
    old = tmp_path / "learn" / "gone"
    old.mkdir(parents=True)
    for name in ("index.html", "deck.json", "12.webp", "card.jpg"):
        (old / name).write_bytes(b"old")
    kept = tmp_path / "learn" / "mine"
    kept.mkdir()
    (kept / "card.jpg").write_bytes(b"old")
    (kept / "notes.txt").write_text("not ours")
    (tmp_path / "learn" / "numpy").mkdir()
    (tmp_path / "learn" / "numpy" / "99.webp").write_bytes(b"old")
    web_learn.write_learn(tmp_path)
    assert not old.exists()
    assert [p.name for p in kept.iterdir()] == ["notes.txt"]
    assert not (tmp_path / "learn" / "numpy" / "99.webp").exists()

    def all_of():
        return {p.relative_to(tmp_path).as_posix(): p.read_bytes()
                for p in tmp_path.rglob("*") if p.is_file()}
    first = all_of()
    web_learn.write_learn(tmp_path)
    assert all_of() == first


def test_a_file_saved_in_place_is_still_the_presentation(tmp_path):
    """Changed in Junoview and saved over deck.junoview: the versions and
    the packing a saved file has stay out of what the site serves."""
    deck = _deck("xarray-notes") | {"note": "x" * 3000}
    bare, saved = tmp_path / "bare.junoview", tmp_path / "saved.junoview"
    bare.write_text(json.dumps(deck), encoding="utf-8")
    saved.write_text(deck_pack.dumps(
        {"junoview": 1, "presentations": [deck],
         "history": {deck["name"]: [{"note": "x" * 3000}]}}),
        encoding="utf-8")
    assert '"junoview":2' in saved.read_text("utf-8")
    assert web_learn.read_deck(bare) == web_learn.read_deck(saved) == deck


def test_an_address_is_plain_and_a_wheel_has_none(tmp_path, monkeypatch):
    src = tmp_path / "learn"
    src.mkdir()
    (src / "learn.json").write_text(json.dumps(
        {"title": "t", "about": "a", "projects": {},
         "presentations": {"../up": {"title": "t", "about": "a"}}}))
    monkeypatch.setattr(web_learn, "find_learn", lambda: src)
    with pytest.raises(ValueError, match="not an address"):
        web_learn.write_learn(tmp_path / "site")
    monkeypatch.setattr(web_learn, "find_learn", lambda: None)
    assert web_learn.write_learn(tmp_path / "none") == {}
    assert not (tmp_path / "none").exists()


# ---- the ways in -------------------------------------------------------

def test_home_offers_them_only_where_the_build_has_them():
    assert ('<a class="lp-learn" href="learn/" hidden>'
            "Learn xarray and NumPy</a>") in home_trail()
    assert ("if(learn) learn.hidden=!(APP.web&&APP.web.learn);"
            in assets.app_js())


def test_an_address_says_the_presentation_and_the_slide(tmp_path):
    app, part = assets.app_js(), assets.load("js/deck/68-learn.js")
    got = _run_js(tmp_path, r"""
var APP={mode:'web',web:{learn:{numpy:'NumPy',xarray:'xarray'},
  sets:['xarray']}},visitSt=null;
var location={hash:''};
""" + "\n".join([lift_fn(app, "routeSlide"), lift_fn(app, "learnNamed"),
                 lift_fn(part, "learnIds"), lift_fn(part, "learnIsSet"),
                 lift_fn(part, "learnFollow")])
                  + r"""
function go(u){location.hash='';return [learnFollow(u),location.hash];}
function within(from,u){
  visitSt={from:from,has:{learn:['numpy']}};
  var r=go(u);visitSt=null;return r;}
console.log(JSON.stringify({
  sets:['xarray','numpy','x'].map(learnIsSet),
  /* a link on a slide of a project that is looked at, to a file of the
     project, stays in it; any other goes where it says */
  in:[within({id:'xarray'},'https://junoview.com/learn/numpy/#4'),
    within({id:'xarray'},'https://junoview.com/learn/xarray/'),
    within({id:'other'},'https://junoview.com/learn/xarray/'),
    within({u:'https://x.org/p.html'},'https://junoview.com/learn/xarray/')],
  slides:['s7','s1','S12','s0','files','',undefined].map(routeSlide),
  names:['NumPy','xarray','toString','mine'].map(learnNamed),
  go:['https://junoview.com/learn/numpy/','https://junoview.com/learn/numpy',
    'https://junoview.com/learn/numpy/#4','https://junoview.com/learn/numpy/#s4',
    'https://junoview.com/learn/other/','https://junoview.com/learn/constructor/',
    'https://example.org/learn/numpy/','https://junoview.com/',''].map(go)}));
""")
    assert got["slides"] == [6, 0, 11, 0, 0, 0, 0]
    assert got["names"] == ["numpy", "xarray", "", ""]
    assert got["sets"] == [True, False, False]
    assert got["in"] == [
        [True, "#/learn/xarray/numpy/s4"], [True, "#/learn/xarray"],
        [True, "#/learn/xarray"], [True, "#/learn/xarray"]]
    assert got["go"] == [
        [True, "#/learn/numpy"], [True, "#/learn/numpy"],
        [True, "#/learn/numpy/s4"], [True, "#/learn/numpy/s4"],
        [False, ""], [False, ""], [False, ""], [False, ""], [False, ""]]


def test_the_router_opens_the_show():
    from test_the_showcase_has_a_door import _run
    got = _run(r"""
var shown=[];
APP.web.learn={numpy:'NumPy'};
APP.learnOpen=function(id,slide){shown.push([id,slide]);};
APP.deckOpen=function(){return false;};
jvDeck.then=function(f){f();};
applyHash('#/learn/numpy');
applyHash('#/learn/numpy/s7');
applyHash('#/learn/..%2Fnumpy');
/* the address of somebody's own copy of it, sent on */
applyHash('#/pres/NumPy/s3');
applyHash('#/pres/Mine/s3');
console.log(JSON.stringify({shown:shown,stamped:stamped}));
""")
    assert got["shown"] == [["numpy", 0], ["numpy", 6], ["numpy", 2]]
    assert got["stamped"] == 1               # a name nobody has: the view


def test_the_address_of_a_project_says_which_of_its_files():
    from test_the_showcase_has_a_door import _run
    got = _run(r"""
var shown=[];
APP.web.learn={xarray:'xarray'};
APP.learnOpen=function(){shown.push([].slice.call(arguments));};
jvDeck.then=function(f){f();};
['#/learn/xarray','#/learn/xarray/xarray-beginner',
  '#/learn/xarray/xarray-beginner/s3','#/learn/xarray/~g%3Aimages',
  '#/learn/xarray/s4'].forEach(applyHash);
console.log(JSON.stringify({shown:shown}));
""")
    assert got["shown"] == [
        ["xarray", 0, ""], ["xarray", 0, "xarray-beginner"],
        ["xarray", 2, "xarray-beginner"], ["xarray", 0, "~g:images"],
        ["xarray", 3, ""]]


def test_an_address_that_could_not_be_read_is_there_to_reload(tmp_path):
    """Over Home the address stays, since what is said is to reload. Over a
    file of the reader's it is that file's again."""
    part = assets.load("js/deck/68-learn.js")
    got = _run_js(tmp_path, r"""
var learnOpening=false,learnTurn=0,said=[],wrote=0,why,
  APP={web:{sets:['xarray']}},deckEl={hidden:true},pres=null,mode='edit',
  window={SemApp:{updateHash:function(){wrote++;}}};
function visitAt(){return false;}
function learnHad(){return null;}
function learnCover(){}
function filesReady(){return Promise.resolve();}
function learnTake(){return Promise.reject(why);}
function toast(t){said.push([t,wrote]);}
function presKind(){return '';}
""" + lift_fn(part, "learnIsSet") + "\n" + lift_fn(part, "learnOpen") + r"""
function open(id,e,over){
  why=e;wrote=0;deckEl.hidden=!over;learnOpen(id,0,'');
  return new Promise(function(r){setTimeout(r,5);});}
(async function(){
  var gone=new Error('404');gone.gone=true;
  await open('xarray',new TypeError('Failed to fetch'));
  await open('numpy',new TypeError('Failed to fetch'));
  await open('numpy',new TypeError('Failed to fetch'),true);
  await open('nothing',gone);
  console.log(JSON.stringify(said.concat(learnOpening)));
})();
""")
    assert got == [
        ["That project could not be opened. Check the connection and reload",
         0],
        ["That presentation could not be opened. Check the connection and "
         "reload", 0],
        ["That presentation could not be opened. Check the connection and "
         "try again", 1],
        ["There is no presentation at that address", 1], False]


def test_only_the_sites_own_code_starts_by_itself(tmp_path):
    part = assets.load("js/deck/68-learn.js")
    got = _run_js(tmp_path, r"""
var ran=[],mode='view',deckEl={hidden:false},printAll=false,cur=0;
var net={},navigator={get connection(){return net;}};
var learnStart={},pres=null;
function cbRunnable(a){return a.k==='code'&&!!a.run;}
function learnIdOf(name){return name==='NumPy'?'numpy':'';}
function scrInitFor(lang,skip,quiet){ran.push([lang,quiet]);}
""" + lift_fn(part, "learnScripts") + "\n" + lift_fn(part, "learnReady") + r"""
function deck(name,text){return {name:name,
  slides:[{annots:[{k:'code',run:1}]},{annots:[{k:'text'}]}],
  scripts:[{name:'data.py',text:text,init:1},{name:'other.py',text:'2'}]};}
function tries(p,set){
  ran=[];mode='view';cur=0;net={};pres=p;if(set) set();learnReady();
  return ran.length;}
learnStart.numpy=learnScripts(deck('NumPy','x = 1'));
console.log(JSON.stringify({text:learnStart.numpy,
  site:tries(deck('NumPy','x = 1')),
  changed:tries(deck('NumPy','x = 2')),
  named:tries(deck('Mine','x = 1')),
  editing:tries(deck('NumPy','x = 1'),function(){mode='edit';}),
  noCode:tries(deck('NumPy','x = 1'),function(){cur=1;}),
  saving:tries(deck('NumPy','x = 1'),function(){net={saveData:true};}),
  offline:tries(deck('NumPy','x = 1'),function(){learnStart={};})}));
""")
    assert got == {"text": "data.py\nx = 1", "site": 1, "changed": 0,
                   "named": 0, "editing": 0, "noCode": 0, "saving": 0,
                   "offline": 0}
