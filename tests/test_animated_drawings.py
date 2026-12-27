"""Animated drawings: what draws them, keeps them and plays them.

A drawing is a picture whose code ran once, in the editor. What it drew is
kept as numbers, and the numbers are all that is ever played. Here the parts
that need no page are run: the JavaScript in Node, the Python in this Python.
The gallery, the pane, the show and the exports are driven in
test_animated_drawings_in_a_browser.py.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

PARTS = "".join(
    [lift_fn(assets.load("js/deck/48e-motion-path.js"), "mopNum"),
     lift_fn(assets.load("js/deck/48g-code-motion.js"), "cdmSaid")]
    + [assets.load(f"js/deck/{n}.js") for n in (
        "48h-film-kit", "48i-film-code", "48j-film-gallery", "48k-knobs",
        "48l-film-play", "48m-film-make", "48p-film-gif")])

#: what a program prints when it is run as the runner runs it: two parts,
#: one after the other, in a realm of their own
RUN = r"""
const vm=require('vm');
function runs(lang,src,job){
  const out=[],c=vm.createContext({atob:atob,
    console:{log:(...a)=>out.push(a.join(' '))}});
  const p=flmProgram(lang,src,job||{aspect:16/9,count:31,dur:2});
  try{for(const t of p) vm.runInContext(t,c);}catch(e){out.push(String(e));}
  return out.join('\n');
}
function drew(src,job){
  const got=cdmSaid(runs('javascript',src,job),FLM_MARK,1e9);
  return {raw:got.ans,said:got.said};
}
function say(v){console.log('@@'+JSON.stringify(v));}
"""


def run(code, timeout=60):
    """run some JavaScript with the drawings' own files before it; what it
    says with say(...)"""
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(PARTS + RUN + code, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=timeout)
    assert r.returncode == 0, r.stderr[-2000:]
    said = [ln for ln in r.stdout.splitlines() if ln.startswith("@@")]
    return json.loads(said[-1][2:])


def python(program):
    """the two parts of a Python program run in one namespace, as the runner
    has it: what it printed"""
    buf, ns = io.StringIO(), {}
    with contextlib.redirect_stdout(buf):
        try:
            for part in program:
                exec(compile(part, "<code box>", "exec"), ns)
        except Exception as e:  # noqa: BLE001
            print(f"{type(e).__name__}: {e}")
    return buf.getvalue()


def answer(out):
    """what was drawn, from what was printed"""
    mark = "@@junoview-film:"
    line = [ln for ln in out.splitlines() if ln.startswith(mark)]
    assert line, out[-1500:]
    return json.loads(line[0][len(mark):])


@pytest.fixture(scope="module")
def gallery():
    """every drawing there is to pick, run in JavaScript at 61 moments, with
    the Python program that should draw the same"""
    return run(r"""
      const all={};
      FLM_EG.concat([FLM_OWN]).forEach(e=>{
        const job={aspect:e[5][0]*16/(e[5][1]*9),count:61,dur:e[3]};
        all[e[0]]={entry:e,js:drew(e[8].join('\n'),job),
          py:flmProgram('python',e[9].join('\n'),job)};
      });
      say(all);""", timeout=120)


IDS = re.findall(r"^    \['([a-z]+)','", assets.load(
    "js/deck/48j-film-gallery.js"), re.M) + ["own"]

#: where the last digits of the two languages' sums part, and a small
#: difference grows: only the moments before that are held to be the same
CHAOTIC = {"gas": 20, "flock": 45, "pendulum": 50}


# --------------------------------------------------------------------------
# the gallery


def test_the_gallery_is_whole(gallery):
    assert list(gallery) == IDS and len(set(IDS)) == len(IDS) > 30
    names, says = set(), set()
    for i, g in gallery.items():
        e = g["entry"]
        if i == "own":
            continue
        names.add(e[1])
        says.add(e[7])
        assert e[2] in ("Maths", "Physics", "Chance and data", "Computing",
                        "Nature", "For show"), i
        assert 1 <= e[3] <= 30 and e[4] >= 0, i
        assert 10 <= e[5][0] <= 100 and 10 <= e[5][1] <= 100, i
        assert 0 <= e[6] <= 1, i
        assert len(e[7]) < 70 and not e[7].endswith("."), i
    assert len(names) == len(says) == len(IDS) - 1


@pytest.mark.parametrize("i", IDS)
def test_each_drawing_draws(gallery, i):
    g = gallery[i]
    raw, said = g["js"]["raw"], g["js"]["said"]
    assert raw, said
    assert said == "", i
    assert len(raw["f"]) == 61
    # something to see at nearly every moment, and at the one that stands
    # for it
    assert sum(1 for f in raw["f"] if f) > 45, i
    assert raw["f"][round(g["entry"][6] * 60)], i


def _in_order(c):
    """a call of dots, its dots from left to right"""
    dots = sorted(zip(c[7::2], c[8::2], strict=True))
    return [*c[:7], *(v for xy in dots for v in xy)]


@pytest.mark.parametrize("i", IDS)
def test_python_draws_the_same_as_javascript(gallery, i):
    """to the nearest ten-thousandth of its width"""
    g = gallery[i]
    js, py = g["js"]["raw"], answer(python(g["py"]))
    assert py["h"] == js["h"]
    assert py["c"] == js["c"], "where it waits"
    upto = CHAOTIC.get(i, 61)
    if i not in CHAOTIC:
        assert py["s"] == js["s"], "its words and colours"
    for k in range(upto):
        a, b = js["f"][k], py["f"][k]
        assert len(a) == len(b), (i, k)
        for p, q in zip(a, b, strict=True):
            assert len(p) == len(q) and p[0] == q[0], (i, k)
            if p[0] == 6:           # dots, whichever comes first
                p, q = (_in_order(c) for c in (p, q))
            assert all(abs(x - y) <= 1 for x, y in zip(p, q, strict=True)), \
                (i, k, p, q)


def test_each_can_be_changed_with_a_slider():
    """every drawing offers something to change, the same in both languages,
    and says what it is in words that make sense alone"""
    got = run(r"""
      say(FLM_EG.concat([FLM_OWN]).map(e=>[e[0],
        knobsOf(e[8].join('\n'),'javascript'),
        knobsOf(e[9].join('\n'),'python')].map((k,i)=>i?k.map(x=>
          [x.name,x.kind,x.value,x.lo,x.hi,x.step,x.label,x.opts]):k)));""")
    for i, js, py in got:
        assert js, f"{i} has nothing to change"
        assert js == py, i
        for name, *_x, label, _opts in js:
            assert label != name and len(label) > 5, (i, label)
            assert label not in ("How many", "How fast", "Under it"), i


# --------------------------------------------------------------------------
# a slider: a value in the code


def test_a_value_is_read_from_its_line_and_written_back():
    got = run(r"""
      const src=['const turns = 2;       // 1 to 4, waves in view',
        "let shape = 'heart';   // heart | star | clover, what it draws",
        'const trail = true;    // on or off, leave a trail',
        'const color = "accent"; // colour, the ring',
        'const label = "It\'s"; // words, under it',
        'const plain = 7;',
        'const k = 3;           // how many there are',
        '  const inside = 3;    // 1 to 4, not at the start of a line',
      ].join('\n');
      say({all:knobsOf(src,'javascript').map(k=>
            [k.name,k.kind,k.value,k.label]),
        set:[['turns',3.7],['turns',99],['shape','star'],['trail',false],
             ['color','#ff0000'],['label','a "b" \\ c'],['plain',9]]
          .map(([n,v])=>knobSet(src,'javascript',n,v).split('\n')
            .filter((l,i)=>l!==src.split('\n')[i]))});""")
    assert got["all"] == [
        ["turns", "number", 2, "Waves in view"],
        ["shape", "choice", "heart", "What it draws"],
        ["trail", "tick", True, "Leave a trail"],
        ["color", "color", "accent", "The ring"],
        ["label", "words", "It's", "Under it"]]
    assert got["set"] == [
        ["const turns = 3.7;     // 1 to 4, waves in view"],
        ["const turns = 4;       // 1 to 4, waves in view"],   # held to it
        ["let shape = 'star';    // heart | star | clover, what it draws"],
        ["const trail = false;   // on or off, leave a trail"],
        ['const color = "#ff0000"; // colour, the ring'],
        ['const label = "a \\"b\\" \\\\ c"; // words, under it'],
        []]


def test_code_moved_only_by_its_sliders_is_still_the_same_drawing():
    got = run(r"""
      const e=FLM_EG.filter(x=>x[0]==='gas')[0];
      say(['javascript','python'].map((l,i)=>{
        const src=e[8+i].join('\n'),k=knobsOf(src,l)[0];
        const moved=knobSet(src,l,k.name,k.hi);
        return [moved!==src,knobsLike(moved,src,l),
          knobsLike(moved+'\nx',src,l)];}));""")
    assert got == [[True, True, False]] * 2


# --------------------------------------------------------------------------
# what it can draw with


def test_every_word_the_pane_lists_works_in_both_languages():
    words = run("say(FLM_WORDS);")
    given = {"x": 1, "y": 1, "z": 0, "r": 1, "w": 2, "h": 1, "x1": 0, "y1": 0,
             "x2": 2, "y2": 1, "turn": 0.3, "tilt": 0.2}
    setup_js = "".join(f"const {k}={v};" for k, v in given.items()) + (
        "const points=[[0,0],[1,1],[2,0]],xs=[0,1,2],ys=[0,1,0],"
        "rows=[[0,.5],[1,.2]],from=0,to=2;")
    setup_py = "\n".join(f"{k}={v}" for k, v in given.items()) + (
        "\npoints=[(0,0),(1,1),(2,0)];xs=[0,1,2];ys=[0,1,0]"
        "\nrows=[[0,.5],[1,.2]];start=0;end=2\n")
    progs = run(f"const js={json.dumps(setup_js)},"
                f"py={json.dumps(setup_py)},words=FLM_WORDS;" + r"""
      say(words.map(w=>[drew(js+'function draw(t){'+w[0]+';circle(0,0,1);}'),
        flmProgram('python',py+'def draw(t):\n    '+w[1]
          +'\n    circle(0,0,1)',{aspect:16/9,count:31,dur:2})]));""")
    assert len(words) == len(progs) > 12
    for w, (js, py) in zip(words, progs, strict=True):
        if w[0].startswith(("function draw", "wait")):
            # what asks, and what is said once, as the code begins
            continue
        assert js["raw"], (w[0], js["said"])
        assert answer(python(py))["f"], w[1]
    for *_code, what in words:
        assert what and "deck" not in what and not what.endswith("."), what


@pytest.mark.parametrize("js,py,said", [
    ("function draw(t){circle(0,0,1,{fil:'red'});}",
     "def draw(t):\n    circle(0,0,1,fil='red')",
     'At t = 0, circle does not know "fil". It can have fill, line,'),
    ("function draw(t){circle(0,0,1,{fill:'blu'});}",
     "def draw(t):\n    circle(0,0,1,fill='blu')",
     "At t = 0, circle does not know the colour"),
    ("function draw(t){if(t>0.5) line(0,0,undefined,1);}",
     "def draw(t):\n    if t > 0.5: line(0,0,None,1)",
     "is not a number"),
])
def test_what_is_wrong_is_said_in_words(js, py, said):
    got = run(f"say([drew({json.dumps(js)}),flmProgram('python',"
              f"{json.dumps(py)},{{aspect:1.5,count:31,dur:2}})]);")
    assert got[0]["raw"] is None
    assert said in got[0]["said"]
    assert said in python(got[1])


def test_code_with_nothing_to_draw_says_so():
    got = run("say([drew('const a = 1;'),"
              "flmProgram('python','a = 1',{aspect:1.5,count:9,dur:2})]);")
    assert "draw" in got[0]["said"] and got[0]["raw"] is None
    assert "draw" in python(got[1])


def test_what_a_run_hands_back_is_held_to_numbers():
    """nothing else in an answer gets as far as the presentation"""
    good = {"h": 5000, "s": ["red"], "f": [[[2, 1, 0, 30, 100, 0, 5, 5, 9]]],
            "c": [0.5, 3, "x"]}
    bad = [
        None, {}, {**good, "f": []}, {**good, "h": 0}, {**good, "s": None},
        {**good, "f": [[[2, 1, 0, 30, 100, 0, 5, 5, "9"]]]},
        {**good, "f": [[[2, 1, 0, 30, 100, 0, 5, 5]]]},
        {**good, "f": [[[9, 1, 0, 30, 100, 0, 5, 5, 9]]]},
        {**good, "f": [[[2, 1, 0, 30, 100, 0, 5, 5.5, 9]]]},
        {**good, "f": [[[2, 1, 0, 30, 100, 0, 5, 1e9, 9]]]},
        {**good, "f": [["circle"]]}]
    got = run(f"say([{json.dumps(good)}].concat({json.dumps(bad)})"
              ".map(flmSound));")
    assert got[0] == {"h": 5000, "s": ["red"], "f": good["f"], "c": [0.5]}
    assert got[1:] == [None] * len(bad)


# --------------------------------------------------------------------------
# kept, and read again


def test_what_is_kept_is_read_back_as_it_was():
    """every kind of call, and every way one becomes the next: moved, turned
    into another, gone, come back; a trail that grows, slides along, loses
    its beginning and is an area"""
    assert run(r"""
      const K=filmKit(),FIX=[0,0,3,6,5,7,1,6];let seed=7,bad=0;
      const rnd=n=>{seed=(seed*1103515245+12345)%2147483648;
        return Math.floor(seed/2147483648*n);};
      const num=()=>rnd(4)?rnd(10000):rnd(400000)-200000;
      const look=k=>[k,rnd(4),rnd(4),rnd(80),rnd(101),rnd(64)];
      function call(){const k=1+rnd(7),c=look(k);
        for(let i=0;i<FIX[k];i++) c.push(num());
        if(k===1||k===6) for(let i=rnd(12)*2+4;i>0;i--) c.push(num());
        if(k===7) for(let i=rnd(30);i>0;i--) c.push(rnd(256));
        return c;}
      function next(c){
        const o=c.slice();
        switch(rnd(7)){
          case 0: return call();
          case 1: return o;
          case 2: if(o[0]===1||o[0]===6){for(let i=0;i<1+rnd(4);i++)
              o.push(num(),num());} return o;
          case 3: if((o[0]===1||o[0]===6)&&o.length>14)
              o.splice(6+FIX[o[0]],4),o.push(num(),num()); return o;
          case 4: if(o[0]===1&&o.length>12)
              o.splice(o.length-4,0,num(),num()); return o;
          default: for(let i=6;i<o.length;i++) if(!rnd(3))
              o[i]+=o[0]===7&&i>11?0:rnd(40)-20;
            return o;}
      }
      for(let n=0;n<400;n++){
        const f=[];let m=[call(),call()].slice(rnd(2));
        for(let i=0;i<14;i++){
          f.push(m);
          m=m.map(next);
          if(!rnd(5)) m.push(call());
          if(!rnd(6)) m.shift();
          if(!rnd(9)) m=[];}
        const back=K.read(K.pack({f:f}),f.length);
        if(JSON.stringify(back)!==JSON.stringify(f)) bad++;
      }
      say(bad);""") == 0


def test_the_gallery_is_kept_small_and_read_back(gallery):
    raws = {i: g["js"]["raw"] for i, g in gallery.items()}
    got = run(f"const all={json.dumps(raws)};" + r"""
      const K=filmKit(),o={};
      Object.keys(all).forEach(i=>{
        const d=K.pack(all[i]),f=K.read(d,all[i].f.length);
        o[i]=[JSON.stringify(f)===JSON.stringify(all[i].f),d.length,
          JSON.stringify(all[i].f).length,/^[\x20-\x7e]*$/.test(d)];});
      say(o);""")
    for i, (same, size, plain, ascii_) in got.items():
        assert same and ascii_, i
        assert size < plain / 2.5 + 60, (i, size, plain)


def test_a_damaged_one_is_its_still_and_not_an_error():
    got = run(r"""
      const K=filmKit(),f=[[[2,1,0,30,100,0,5,5,9]],[[2,1,0,30,100,0,9,5,9]]];
      const d=K.pack({f:f}),film=x=>({d:x,n:2,s:['red'],h:5000});
      say([d.slice(0,2),'','!!!!','~~~~~~~~',d+d].map(x=>{
        const e=flmKept(film(x));return Array.isArray(e.F);}));""")
    assert got == [True] * 5


# --------------------------------------------------------------------------
# between two moments


def test_it_goes_evenly_from_moment_to_moment():
    got = run(r"""
      const K=filmKit(),c=(x,r)=>[2,1,0,30,100,0,x,500,r];
      const F=[[c(100,50)],[c(200,70)],[c(9000,70)]];
      say([0,0.25,0.5,0.6,0.9,1].map(k=>K.at(F,k,0.1)[0].slice(6)));""")
    # halfway to the second; and what is suddenly far off is where it was,
    # then where it is, and never in between
    assert got == [[100, 500, 50], [150, 500, 60], [200, 500, 70],
                   [200, 500, 70], [9000, 500, 70], [9000, 500, 70]]


def test_a_growing_line_grows_from_its_end():
    got = run(r"""
      const K=filmKit(),p=[1,0,1,30,100,0];
      for(let i=0;i<30;i++) p.push(i*100,Math.round(500*Math.sin(i)));
      const q=p.concat([3000,40]),r=q.concat([3100,80]);
      const F=K.read(K.pack({f:[[p],[q],[r]]}),3);
      say([0.25,0.5,0.75].map(k=>[K.at(F,k,1)[0].length-p.length,
        K.at(F,k,1)[0].slice(-4)]));""")
    assert got[0][0] == 2 and got[0][1][2] == 2950
    assert got[1] == [2, [2900, -332, 3000, 40]]
    assert got[2] == [4, [3000, 40, 3050, 60]]


# --------------------------------------------------------------------------
# colours, and the still


def test_a_colour_follows_the_slide_where_it_has_a_name():
    got = run(r"""
      const K=filmKit(),pal={ink:'#112233',page:'#ffffff',accent:'#ff0000',
        series:['#010203','#040506']};
      say(['ink','accent','c1','c2','c3','#abc','mix(page,accent,0.5)',
        'mix(mix(page,accent,0.5),ink,0)','nothing like it','hue(0)',
        'constructor'].map(c=>K.hex(K.rgb(c,pal))));""")
    assert got[:8] == ["#112233", "#ff0000", "#010203", "#040506", "#010203",
                       "#aabbcc", "#ff8080", "#ff8080"]
    assert got[8] == got[10] == "#112233"
    assert re.fullmatch("#[0-9a-f]{6}", got[9])


@pytest.mark.parametrize("i", IDS)
def test_the_still_is_a_picture_by_itself(gallery, i):
    """well formed, with nothing in it that runs or is fetched"""
    raw = gallery[i]["js"]["raw"]
    at = round(gallery[i]["entry"][6] * 60)
    svg = run(f"const raw={json.dumps(raw)},at={at};" + r"""
      const K=filmKit(),pal={ink:'#111111',page:'#ffffff',accent:'#ff0000',
        font:'A "quoted" & <odd> face'};
      global.btoa=t=>Buffer.from(t,'latin1').toString('base64');
      say(K.svg(raw.f[at],raw.h,raw.s,K.inks(raw.s,pal),'A & <b>'));""")
    root = ElementTree.fromstring(svg)
    tags = {e.tag.split("}")[1] for e in root.iter()}
    assert tags <= {"svg", "g", "path", "circle", "ellipse", "rect", "text",
                    "image", "title", "clipPath", "defs", "tspan"}, tags
    for e in root.iter():
        for k, v in e.attrib.items():
            assert not k.lower().startswith("on"), k
            if k.endswith("href"):
                assert v.startswith("data:image/"), v[:60]


# --------------------------------------------------------------------------
# played


def test_the_parts_between_clicks():
    got = run(r"""
      const S=filmShow(filmKit()),m={dur:10,rep:2,back:0,stops:[0.2,0.6],
        still:0.7};
      const at=(run,s)=>S.where(m,run,s*1000);
      say({first:[0,1,2,5].map(s=>at({part:0,t0:0},s)),
        last:[0,4,5,9].map(s=>at({part:2,t0:0},s)),
        rest:[0,1,2].map(p=>at({part:p,rest:1},0)),
        whole:at({part:-1,t0:0},5),
        lasts:[0,1,2].map(p=>S.lasts(m,p)),
        ever:S.lasts({...m,rep:0},2),
        held:S.where(m,{part:0,t0:0,at:0.33},9)});""")
    assert [round(x["k"], 3) for x in got["first"]] == [0, 0.1, 0.2, 0.2]
    assert [x["over"] for x in got["first"]] == [False, False, True, True]
    # the last part goes on for as many times as the drawing plays
    assert [round(x["k"], 3) for x in got["last"]] == [0.6, 0.6, 0.7, 1]
    assert got["last"][-1]["over"]
    # a step back stands where that part ended
    assert [round(x["k"], 3) for x in got["rest"]] == [0.2, 0.6, 1]
    assert round(got["whole"]["k"], 3) == 0.5
    assert [round(x, 3) for x in got["lasts"]] == [2, 4, 8]
    assert got["ever"] == 0
    assert got["held"] == {"k": 0.33, "over": True}


def test_a_click_goes_on_and_a_step_back_stands():
    got = run(r"""
      const S=filmShow(filmKit()),one=(id,part)=>[{id:id,part:part}];
      const a=S.runs({},one('x',0),100),b=S.runs(a,one('x',0),200),
        c=S.runs(b,one('x',1),300),d=S.runs(c,one('x',0),400),
        e=S.runs(d,one('y',0),500,true);
      say([a.x.t0,b.x===a.x,c.x.t0,c.x.rest,d.x.rest,d.y===undefined,
        e.y.rest,e.x===undefined]);""")
    assert got == [100, True, 300, False, True, True, True, True]


def test_there_and_back_and_how_many_times():
    got = run(r"""
      const K=filmKit(),k=(m,s)=>K.when(m,s);
      say([k({dur:2,rep:1},3),k({dur:2,rep:0},3),k({dur:2,rep:1,back:1},3),
        k({dur:2,rep:1,back:1},9),k({dur:2,rep:2},3)]);""")
    assert got == [{"k": 1, "over": True}, {"k": 0.5, "over": False},
                   {"k": 0.5, "over": False}, {"k": 0, "over": True},
                   {"k": 0.5, "over": False}]


def test_settings_from_a_file_are_held_to_what_they_may_be():
    got = run(r"""
      say([flmOpt({}),flmOpt({dur:1e9,rep:-3,still:7,back:'x',hold:1,
        h:'nonsense',stops:[0.5,'0.2',0.5,NaN,9,-1]})]);""")
    assert got[0] == {"dur": 6, "still": 0.5, "rep": 0, "back": 0, "h": 5625,
                      "stops": []}
    assert got[1] == {"dur": 120, "still": 1, "rep": 0, "back": 1, "h": 5625,
                      "stops": [0, 0.2, 0.5]}


def test_only_a_drawing_that_is_one_is_one():
    got = run(r"""
      const f={d:'x',s:[],n:2,of:3};
      say([{k:'image',src:'abc',film:f},
        {k:'image',src:'another picture put in its place',film:f},
        {k:'image',src:'abc'},{k:'text',film:f},
        {k:'image',src:'abc',film:{...f,d:7}},
        {k:'image',src:'abc',film:'x'},null].map(isFilm));""")
    assert got == [True, False, False, False, False, False, False]


def test_what_is_said_of_a_click():
    got = run(r"""
      const a=(stops,hold)=>({k:'image',src:'',film:{d:'x',s:[],n:2,
        stops:stops,hold:hold}});
      say([[0.5],[0.2,0.6]].map(s=>[flmSay(a(s),1),flmClicks(a(s))])
        .concat([[flmSay(a([0.5],1),1),flmSay(a([0.5],1),2),
          flmClicks(a([0.5],1))]]));""")
    assert got == [["part 2 of 2", 1], ["part 2 of 3", 2],
                   ["starts", "part 2 of 2", 2]]


@pytest.mark.parametrize("name", ["filmKit", "filmShow", "filmFrame"])
def test_what_an_exported_page_carries_stands_alone(name):
    """these are written into the page as text: they may use nothing of the
    editor's, and must not end the script they are in"""
    src = lift_fn(PARTS, name)
    assert "</" not in src and "<!--" not in src
    alone = run("say(1);" if name == "filmFrame" else r"""
      const c=vm.createContext({atob:atob,btoa:btoa});
      vm.runInContext(String(filmKit)+String(filmShow)
        +';var K=filmKit(),S=filmShow(K);'
        +'var F=K.read(K.pack({f:[[[2,1,0,3,100,0,1,1,1]]]}),1);',c);
      say(vm.runInContext('F[0][0].length+Object.keys(S).length',c)>9?1:0);
      """)
    assert alone == 1
    names = set(re.findall(r"\b(flm\w+|mop\w+|cdm\w+|knob\w+|toast|pres|"
                           r"stage|revealCount|motionOK)\b", src))
    assert not names, names


# --------------------------------------------------------------------------
# as a GIF


def _gif(data):
    """a GIF's frames, each the whole picture as places in its colours (None
    where what is behind shows), and what it says of itself"""
    assert data[:6] == b"GIF89a"
    w, h = data[6] | data[7] << 8, data[8] | data[9] << 8
    pal = [tuple(data[13 + 3 * i:16 + 3 * i]) for i in range(256)]
    at, frames, loop, shot, ctl = 13 + 768, [], 1, [None] * (w * h), None

    def blocks(at):
        out = bytearray()
        while data[at]:
            out += data[at + 1:at + 1 + data[at]]
            at += data[at] + 1
        return bytes(out), at + 1

    while data[at] != 0x3b:
        if data[at] == 0x21:
            kind = data[at + 1]
            body, at = blocks(at + 2)
            if kind == 0xff and body.startswith(b"NETSCAPE2.0"):
                loop = body[12] | body[13] << 8
            elif kind == 0xf9:
                ctl = (body[0] >> 2 & 7, body[1] | body[2] << 8, body[3])
            continue
        assert data[at] == 0x2c
        x, y, fw, fh = (data[at + 1 + 2 * k] | data[at + 2 + 2 * k] << 8
                        for k in range(4))
        size0, at = data[at + 10], at + 11
        code, at = blocks(at)
        # the codes: 9 bits, then more as the table fills
        out, table, size, bits, held, prev = [], [], size0 + 1, 0, 0, None
        for b in code:
            held |= b << bits
            bits += 8
            while bits >= size:
                c = held & (1 << size) - 1
                held >>= size
                bits -= size
                if c == 256:
                    table = [(i,) for i in range(256)] + [(), ()]
                    size, prev = size0 + 1, None
                    continue
                if c == 257:
                    bits = -99
                    break
                e = table[c] if c < len(table) else prev + prev[:1]
                out += e
                if prev is not None and len(table) < 4096:
                    table.append(prev + e[:1])
                if len(table) == 1 << size and size < 12:
                    size += 1
                prev = e
        assert len(out) == fw * fh
        whole = ctl[0] == 2                    # cleared before the next
        if whole or not frames:
            shot = [None] * (w * h)
        for i, c in enumerate(out):
            if c != ctl[2]:
                shot[(y + i // fw) * w + x + i % fw] = pal[c]
        frames.append((list(shot), ctl[1]))
    return w, h, loop, frames


@pytest.mark.parametrize("clear", [False, True])
def test_a_gif_is_what_was_drawn(clear):
    """written by hand, so read here by hand: each frame, how long it stays,
    how often it plays, and what shows through"""
    got = run(r"""
      const w=40,h=23,shots=[];
      for(let f=0;f<12;f++){
        const px=new Uint8Array(w*h*4);
        for(let y=0;y<h;y++) for(let x=0;x<w;x++){
          const j=(y*w+x)*4,on=(x-f*3)**2+(y-11)**2<30,
            c=on?[255,(f*20)&255,0]:[16,24,32];
          px[j]=c[0];px[j+1]=c[1];px[j+2]=c[2];
          px[j+3]=on||!%s?255:0;}
        shots.push(px);}
      const pal=gifColours(shots,64,[16,24,32]),
        G=gifWriter(w,h,pal,3,%s);
      shots.forEach(p=>G.frame(p,7));
      say([Buffer.from(G.end()).toString('hex'),pal.length,pal[0],
        shots.map(p=>Buffer.from(p).toString('hex'))]);"""
              % (("true",) * 2 if clear else ("false",) * 2))
    w, h, loop, frames = _gif(bytes.fromhex(got[0]))
    assert (w, h, loop, len(frames)) == (40, 23, 2, 12)
    assert got[1] <= 64 and got[2] == [16, 24, 32]
    for (shot, cs), px in zip(frames, got[3], strict=True):
        px = bytes.fromhex(px)
        assert cs == 7
        for k, c in enumerate(shot):
            want = px[4 * k:4 * k + 4]
            if not want[3]:
                assert c is None
            else:
                assert c is not None
                assert all(abs(p - q) <= 12
                           for p, q in zip(c, want[:3], strict=True)), k


def test_a_long_gif_fills_its_table_and_starts_another():
    """noise, so that the 4096 codes run out many times"""
    got = run(r"""
      const w=160,h=120,pal=[[0,0,0]];
      for(let i=1;i<200;i++) pal.push([i,255-i,i*7%256]);
      const G=gifWriter(w,h,pal,1,false),px=new Uint8Array(w*h*4);let s=5;
      const want=[];
      for(let k=0;k<w*h;k++){s=(s*1103515245+12345)%2147483648;
        const c=pal[s%200];want.push(s%200);
        px[k*4]=c[0];px[k*4+1]=c[1];px[k*4+2]=c[2];px[k*4+3]=255;}
      G.frame(px,5);
      say([Buffer.from(G.end()).toString('hex'),want.map(i=>pal[i])]);""")
    _w, _h, loop, frames = _gif(bytes.fromhex(got[0]))
    assert loop == 1 and len(frames) == 1
    off = [max(abs(p - q) for p, q in zip(a, b, strict=True))
           for a, b in zip(frames[0][0], got[1], strict=True)]
    assert max(off) <= 6          # colours are looked up four levels at a time


def test_a_gif_has_a_moment_for_each_part_it_waits_at():
    got = run(r"""
      const m=(o)=>gifMoments({F:new Array(61),dur:6,rep:0,back:0,stops:[],
        still:0.5,...o},100);
      say([m({}),m({back:1}),m({stops:[0.5]})]);""")
    ks = got[0]["ks"]
    assert ks[0] == 0 and ks == sorted(ks) and len(ks) <= 100
    assert got[1]["ks"][-1] < 0.2 and max(got[1]["ks"]) > 0.9
