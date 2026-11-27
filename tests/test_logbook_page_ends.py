"""Where a page of a logbook ends: the rules, run.

A column is paragraphs of so many lines; a page starts at a line and has room
up to another, and lbBrkDecide says which line it ends before.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets

FNS = ("lbBrkDecide", "lbBrkFill", "lbBrkSpace", "lbBrkSig", "lbFloatHtml")
VARS = ("LB_BRK_EPS",)

# a column of paragraphs {n, kn, kl, w, pb, top, bot, gap}, lines 20 px tall
LIB = """
function col(ps){
  var P=[],U=[];
  ps.forEach(function(p,i){
    P.push({i:i,u:U.length,n:p.n,kn:!!p.kn,kl:!!p.kl,w:p.w!==0,pb:!!p.pb,
      top:p.top||0,bot:p.bot||0,gap:p.gap||0});
    for(var k=0;k<p.n;k++) U.push({i:i,k:k,t:U.length*20,b:U.length*20+20,pg:0});
  });
  return {P:P,U:U};
}
function ends(ps,s,e0){return lbBrkDecide(col(ps),s,e0);}
"""


def _run(expr: str):
    from helpers_js import js_engine, lift_fn, lift_var
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    script = ("\n".join(lift_var(src, v) for v in VARS) + "\n"
              + "\n".join(lift_fn(src, f) for f in FNS) + LIB
              + "\nconsole.log('@'+JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def _ends(paras, s, e0):
    ps = [{"n": p} if isinstance(p, int) else p for p in paras]
    return _run(f"ends({json.dumps(ps)},{s},{e0})")


def test_never_one_line_alone():
    # five lines, then six: room for one, two ... of the six
    assert _ends([5, 6], 0, 6) == 5         # one at the foot: it goes along
    assert _ends([5, 6], 0, 7) == 7         # two stay, four go
    assert _ends([5, 6], 0, 9) == 9         # four stay, two go
    assert _ends([5, 6], 0, 10) == 9        # one at the head: another goes
    # three lines are never cut, nor two
    assert _ends([5, 3], 0, 6) == 5 and _ends([5, 3], 0, 7) == 5
    assert _ends([5, 2], 0, 6) == 5
    # four are cut two and two, or not at all
    assert [_ends([5, 4], 0, e) for e in (6, 7, 8)] == [5, 7, 7]
    # a paragraph with the control off is cut where it falls
    assert _ends([5, {"n": 6, "w": 0}], 0, 6) == 6
    assert _ends([5, {"n": 6, "w": 0}], 0, 10) == 10


def test_a_paragraph_that_fills_the_page_is_cut_anyway():
    # it starts the page: nowhere to go; a widow still takes a line along
    assert _ends([9], 0, 8) == 7
    assert _ends([{"n": 9, "kl": 1}], 0, 6) == 6
    # it goes on from the page before
    assert _ends([4, 20], 6, 23) == 22


def test_lines_kept_together_go_whole():
    assert _ends([5, {"n": 6, "kl": 1}], 0, 8) == 5
    # ...and at the top of a page, one too long for it is cut
    assert _ends([{"n": 6, "kl": 1}, 2], 0, 4) == 4


def test_kept_with_the_next():
    # a heading whose text starts the next page goes with it
    h = {"n": 1, "kn": 1, "kl": 1}
    assert _ends([5, h, 6], 0, 6) == 5
    # two headings in a row, together
    assert _ends([5, h, h, 6], 0, 7) == 5
    # an orphan moves its paragraph, and the heading before it goes too
    assert _ends([5, h, 6], 0, 7) == 5
    # a long paragraph kept with the next gives its last two lines
    assert _ends([5, {"n": 6, "kn": 1}, 4], 0, 11) == 9
    # three lines are not cut: it goes whole; with the control off, one line
    assert _ends([5, {"n": 3, "kn": 1}, 4], 0, 8) == 5
    assert _ends([5, {"n": 6, "kn": 1, "w": 0}, 4], 0, 11) == 10
    # a heading at the end of the document is kept with nothing
    assert _ends([5, h], 0, 6) == 6


def test_a_run_that_fills_the_page_is_let_go():
    h = {"n": 1, "kn": 1, "kl": 1}
    assert _ends([h, h, h, 4], 0, 3) == 3
    # not the top of the page: the run goes
    assert _ends([1, h, h, h, 4], 0, 4) == 1


def test_a_page_break_is_first():
    assert _ends([5, {"n": 2, "pb": 1}, 4], 0, 9) == 5
    # whatever is kept with it
    assert _ends([4, {"n": 1, "kn": 1, "kl": 1}, {"n": 2, "pb": 1}], 0, 7) == 5
    # one that starts the page is where it is
    assert _ends([{"n": 2, "pb": 1}, 4], 0, 4) == 4


def test_a_page_filled_from_its_lines_heights():
    ps = json.dumps([{"n": 3}, {"n": 4, "gap": 10, "top": 2}, {"n": 5}])
    # 3 lines (60), 12 of room, then 20 each: 5 lines in 132 px
    got = _run(f"[131,132,133,112].map(function(f){{var r=lbBrkFill(col({ps}),0,0,f,0);"
               "return [r.e,r.sure];})")
    # 72 + 60 = 132: at the foot itself the browser says
    assert got == [[5, True], [6, False], [6, True], [5, False]]
    # from lines already on the page
    got = _run(f"lbBrkFill(col({ps}),0,3,112.5,0).e")
    assert got == 5
    # a line taller than the page is on it
    assert _run(f"lbBrkFill(col({ps}),0,0,10,0).e") == 1


def test_a_page_is_the_same_until_something_in_it_changes():
    a = json.dumps([{"n": 3}, {"n": 4, "gap": 10}, {"n": 5}])
    b = json.dumps([{"n": 3}, {"n": 4, "gap": 10}, {"n": 6}])
    c = json.dumps([{"n": 3}, {"n": 4, "gap": 10, "kn": 1}, {"n": 5}])
    sig = [_run(f"lbBrkSig(col({x}),0,6,7,930,'')") for x in (a, a, b, c)]
    assert sig[0] == sig[1] and len({sig[0], sig[2], sig[3]}) == 3
    assert _run(f"lbBrkSig(col({a}),0,6,7,900,'')") != sig[0]
    assert _run(f"lbBrkSig(col({a}),0,6,7,930,'12,8')") != sig[0]


def test_the_floats_of_a_pages_foot_are_never_wider_than_the_column():
    # two halves each rounded up dropped the right one under the left, and
    # at some margins no page had a foot
    got = _run("(function(){var bad=[];for(var i=0;i<4000;i++){"
               "var bw=400+i*0.0437,w=+bw.toFixed(2),m,sum=0,"
               "h=lbFloatHtml([{h:214,L:bw/2,R:bw/2}],bw),re=/width:([0-9.]+)px/g;"
               "while((m=re.exec(h))) sum+=+m[1];"
               "if(sum>w+1e-9||sum<w-0.0101) bad.push([bw,sum]);}return bad;})()")
    assert got == [], got[:5]
    # a picture on the left and one on the right: as wide as they are
    assert _run("lbFloatHtml([{h:10,L:100.126,R:50}],600)").count("100.13px") == 1
