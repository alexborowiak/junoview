"""A move goes to PowerPoint as it plays, and PowerPoint's own come in.

PowerPoint's motion paths go at an even pace and only ever go somewhere, so a
move (a path of kind ``code``) is written as what it does to its object from
moment to moment: tracks of its place, turn and size, and a fade. The same
reader takes PowerPoint's Grow/Shrink, Spin, Pulse, Teeter, Blink and
Transparency for moves. The editor's half runs in Node, the file is a real
one and is read by the importer.
"""

from __future__ import annotations

import io
import json
import re
import zipfile

import pytest

from helpers_js import build_pptx, js_engine
from junoview.notebook.pptx_read import read_pptx
from test_code_motion import ALONE, _run, _say

pytestmark = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

REST = {"x": 0, "y": 0, "turn": 0, "sx": 1, "sy": 1, "op": 1}


def _spec(*items):
    return {"title": "t", "widthMm": 254, "heightMm": 142.875, "slides": [
        {"bg": "#ffffff", "items": [
            {"t": "rect", "shape": "rect", "x": 10 + 20 * i, "y": 40, "w": 14,
             "h": 18, "fill": "#4477aa", **it} for i, it in enumerate(items)]}]}


def _xml(data):
    return zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")


def _paths(objects):
    """objects with paths, written to a .pptx and read back from it:
    (its XML, the paths of each as they came back, what was said lost)"""
    clicks = 1 + max(p["at"] for a in objects for p in a["paths"])
    mops = _say(f"{json.dumps(objects)}.map(function(a){{return mopPptxList("
                f"a,{list(range(clicks))},null);}})")
    data, _ = build_pptx(_spec(*({"mops": m} for m in mops)))
    got = read_pptx(data)
    items = got["spec"]["slides"][0]["items"]
    assert len(items) == len(objects)
    back = _say(f"{json.dumps([i.get('paths') for i in items])}"
                ".map(mopFromList)")
    return _xml(data), back, got["lost"]


def _at(p, share):
    """where a move has its object at a share of its time"""
    def of(v):
        k = share * (len(v) - 1)
        i = min(len(v) - 2, int(k))
        return v[i] + (v[i + 1] - v[i]) * (k - i)
    tr = p.get("tr") or {}
    return {"x": of([q[0] for q in p["pts"]]), "y": of([q[1] for q in p["pts"]]),
            **{k: of(tr[k]) if k in tr else REST[k]
               for k in ("turn", "sx", "sy", "op")}}


def _same(a, b, name, loose=1.0):
    near = {"x": 0.06, "y": 0.06, "turn": 0.25, "sx": 0.004, "sy": 0.004,
            "op": 0.012}
    for i in range(101):
        p, q = _at(a, i / 100), _at(b, i / 100)
        for k, off in near.items():
            assert p[k] == pytest.approx(q[k], abs=off * loose), (name, i, k)


@pytest.fixture(scope="module")
def gallery():
    """every move for one object, as the editor keeps it: 30 moments a
    second for two seconds"""
    got = _run(
        "var J={count:61,dur:2,aspect:16/9,on:[{i:0,n:1,x:30,y:40,w:14,h:18}"
        "]},log=console.log,out={};"
        + json.dumps(ALONE) + ".forEach(function(id){var g=cdmEg(id),lines=[];"
        "console.log=function(t){lines.push(t);};"
        "new Function(cdmProgram('javascript',cdmEgSrc(g),J))();"
        "console.log=log;"
        "var r=cdmRead(lines.join('\\n'),1,61,99).rows[0];"
        "var p={at:0,k:'code',lang:'javascript',src:cdmEgSrc(g),eg:id,"
        "ease:'linear',dur:2,"
        "pts:r.map(function(m){return [m[0],m[1]];}),tr:{}};"
        "[['turn',2,0],['sx',3,1],['sy',4,1],['op',5,1]].forEach(function(q){"
        "if(r.some(function(m){return m[q[1]]!==q[2];}))"
        "p.tr[q[0]]=r.map(function(m){return m[q[1]];});});"
        "out[id]=p;});log(JSON.stringify(out));")
    assert list(got) == ALONE
    return got


def test_a_few_of_the_numbers_say_all_of_them():
    v = [i * i / 1000 for i in range(101)]
    got = _say(f"mopFew({json.dumps(v)},0.05)")
    assert got[0] == [0, 0] and got[-1] == [1, 10] and 5 < len(got) < 20
    for i, want in enumerate(v):
        t = i / 100
        j = next(j for j in range(1, len(got)) if got[j][0] >= t)
        (a, p), (b, q) = got[j - 1], got[j]
        assert p + (q - p) * (t - a) / (b - a) == pytest.approx(want, abs=0.05)
    # what goes straight needs only its ends
    assert _say("mopFew([0,1,2,3,4],0.001)") == [[0, 0], [1, 4]]


def test_every_move_goes_there_and_back_as_it_plays(gallery):
    xml, back, lost = _paths([{"k": "rect", "paths": [p]}
                              for p in gallery.values()])
    assert not lost
    # nothing is flattened to a path at an even pace
    assert "<p:animMotion" not in xml and xml.count('presetClass="emph"') \
        == len(gallery)
    for (name, p), got in zip(gallery.items(), back, strict=True):
        assert len(got) == 1, name
        assert (got[0]["k"], got[0]["at"], got[0]["ease"]) == (
            "code", 0, "linear"), name
        assert "dur" not in got[0], name        # two seconds is what is usual
        _same(p, got[0], name)
        # and the code it comes with is a move's code
        assert "function frame(t, o)" in got[0]["src"], name


def test_the_code_that_comes_back_does_what_it_says(gallery):
    """its numbers are kept, but the first press of Run works them out again
    from the code, and that has to give the same"""
    _xml_, back, _lost = _paths([{"k": "rect", "paths": [p]}
                                 for p in gallery.values()])
    srcs = [b[0]["src"] for b in back]
    rows = _run(
        "var J={count:61,dur:2,aspect:16/9,on:[{i:0,n:1,x:30,y:40,w:14,h:18}"
        "]},log=console.log;var out=" + json.dumps(srcs) + ".map(function(s){"
        "var lines=[];console.log=function(t){lines.push(t);};"
        "new Function(cdmProgram('javascript',s,J))();console.log=log;"
        "var r=cdmRead(lines.join('\\n'),1,61,99);return r.rows?r.rows[0]"
        ":r.said;});log(JSON.stringify(out));")
    for (name, p), got in zip(gallery.items(), rows, strict=True):
        assert isinstance(got, list), (name, got)
        ran = {"pts": [m[:2] for m in got], "tr": {
            k: [m[i] for m in got] for i, k in enumerate(
                ("turn", "sx", "sy", "op"), 2)}}
        _same(p, ran, name, 2)


def test_the_ones_powerpoint_has_a_name_for_keep_it(gallery):
    names = {"grow": 6, "spin": 8, "dim": 9, "pulse": 26, "wobble": 32,
             "blink": 35}
    xml, back, _ = _paths([{"k": "rect", "paths": [gallery[n]]}
                           for n in [*names, "shake"]])
    assert re.findall(r'presetID="(\d+)" presetClass="emph"', xml) == [
        *map(str, names.values()), "0"]
    # and come back as themselves, with the gallery's sliders where they were
    for n, (got,) in zip(names, back, strict=False):
        assert got["eg"] == n
        assert got["src"] == gallery[n]["src"], n
    assert "eg" not in back[-1][0]


def test_a_move_goes_on_from_where_the_last_one_left_it(gallery):
    grow = gallery["grow"]
    a = {"k": "rect", "paths": [
        {"at": 0, "k": "line", "pts": [[0, 0], [20, 10]]}, {**grow, "at": 1},
        {**grow, "at": 2, "back": 1, "rep": 3, "dl": 0.5}]}
    keys = _say(f"mopPptxList({json.dumps(a)},[0,1,2],null)")
    assert [k["k"] for k in keys] == ["line", "code", "code"]
    assert "keys" not in keys[0] and "d" in keys[0]
    # it only grows, so its place is not written; 1.4 times and 1.4 again
    assert set(keys[1]["keys"]) == {"w", "h"}
    assert keys[1]["keys"]["w"][-1] == [1, 1.4]
    assert keys[2]["keys"]["w"][0] == [0, 1.4]
    assert keys[2]["keys"]["w"][-1] == [1, pytest.approx(1.96)]
    xml, ((_line, one, two),), _ = _paths([a])
    assert ('repeatCount="3000" autoRev="1" fill="hold" nodeType="clickEffect"'
            '><p:stCondLst><p:cond delay="500"/>') in xml
    assert one["tr"]["sx"][-1] == two["tr"]["sx"][-1] == 1.4
    assert (two["back"], two["rep"], two["dl"]) == (1, 3, 0.5)
    _same(grow, two, "grow again")


def test_a_move_with_a_pace_of_its_own_has_it_in_the_numbers(gallery):
    """a move that is eased (none of the gallery's is) keeps that too"""
    p = {**gallery["spin"], "ease": "ease-in",
         "tr": {"turn": [i * 6 for i in range(61)]}}
    (out,) = _say(f"mopPptxList({json.dumps({'k': 'rect', 'paths': [p]})},"
                  "[0],null)")
    assert out["ease"] == "linear"
    half = next(v for s, v in out["keys"]["turn"] if s >= 0.5)
    assert 80 < half < 150         # slow to start: not yet half of its 360


def test_one_that_does_nothing_is_not_written():
    a = {"k": "rect", "paths": [
        {"at": 0, "k": "code", "pts": [[0, 0]] * 3, "ease": "linear"},
        {"at": 1, "k": "code", "pts": [[0, 0]] * 3, "ease": "linear",
         "tr": {"turn": [0, 90, 180]}}]}
    out = _say(f"mopPptxList({json.dumps(a)},[0,1],null)")
    assert [(o["step"], o["keys"]) for o in out] == [
        (1, {"turn": [[0, 0], [1, 180]]})]


# --------------------------------------------------------------------------
# PowerPoint's own emphasis effects

TGT = '<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'


def _bhv(ctn, attr=""):
    return ("<p:cBhvr>" + ctn + TGT + (
        f"<p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst>"
        if attr else "") + "</p:cBhvr>")


def _rot(by, dur, at):
    return (f'<p:animRot by="{by}">' + _bhv(
        f'<p:cTn id="9" dur="{dur}" fill="hold"><p:stCondLst><p:cond '
        f'delay="{at}"/></p:stCondLst></p:cTn>', "r") + "</p:animRot>")


#: as PowerPoint writes each, from its Animations tab with nothing changed
OWN = {
    "grow": (6, '<p:animScale>' + _bhv('<p:cTn id="6" dur="2000" fill="hold"'
             '/>') + '<p:by x="150000" y="150000"/></p:animScale>'),
    "spin": (8, '<p:animRot by="21600000">' + _bhv(
        '<p:cTn id="6" dur="2000" fill="hold"/>', "r") + "</p:animRot>"),
    "dim": (9, "<p:set>" + _bhv('<p:cTn id="6" dur="indefinite"/>',
                                "style.opacity")
            + '<p:to><p:strVal val="0.5"/></p:to></p:set>'
            '<p:animEffect filter="image" prLst="opacity: 0.5">'
            + _bhv('<p:cTn id="7" dur="indefinite"/>') + "</p:animEffect>"),
    "pulse": (26, '<p:animEffect transition="out" filter="fade">' + _bhv(
        '<p:cTn id="6" dur="500" tmFilter="0, 0; .2, .5; .8, .5; 1, 0"/>')
        + "</p:animEffect><p:animScale>" + _bhv(
            '<p:cTn id="7" dur="250" autoRev="1" fill="hold"/>')
        + '<p:by x="105000" y="105000"/></p:animScale>'),
    "wobble": (32, _rot(120000, 100, 0) + _rot(-240000, 200, 200)
               + _rot(240000, 200, 400) + _rot(-240000, 200, 600)
               + _rot(120000, 200, 800)),
    "blink": (35, '<p:anim calcmode="discrete" valueType="str">' + _bhv(
        '<p:cTn id="6" dur="1000" fill="hold"/>', "style.visibility")
        + '<p:tavLst><p:tav tm="0"><p:val><p:strVal val="hidden"/></p:val>'
        '</p:tav><p:tav tm="50000"><p:val><p:strVal val="visible"/></p:val>'
        "</p:tav></p:tavLst></p:anim>"),
}


def _own(*effects):
    """a file whose one object has these effects, each on a click"""
    data, _ = build_pptx(_spec({"animStep": 0, "animType": "fade"}))
    x = _xml(data)
    spid = re.search(r'<p:spTgt spid="(\d+)"', x)[1]
    clicks = "".join(
        '<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="'
        'indefinite"/></p:stCondLst><p:childTnLst><p:par><p:cTn id="4" fill="'
        'hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
        f'<p:par><p:cTn id="5" presetID="{pid}" presetClass="emph" '
        f'presetSubtype="0" {more} fill="hold" nodeType="clickEffect">'
        '<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
        + inside.replace("{spid}", spid) + "</p:childTnLst></p:cTn></p:par>"
        "</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>"
        for pid, inside, more in effects)
    a = x.index('nodeType="mainSeq"')
    a = x.index("<p:childTnLst>", a) + len("<p:childTnLst>")
    b = x.index("</p:childTnLst></p:cTn><p:prevCondLst>", a)
    x = x[:a] + clicks + x[b:]
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as zin, \
            zipfile.ZipFile(out, "w") as z:
        for n in zin.namelist():
            z.writestr(n, x if n == "ppt/slides/slide1.xml" else zin.read(n))
    return read_pptx(out.getvalue())


def test_powerpoints_own_come_in_as_the_moves_they_are():
    res = _own(*((pid, xml, "") for pid, xml in OWN.values()))
    assert not res["lost"]
    paths = res["spec"]["slides"][0]["items"][0]["paths"]
    got = _say(f"mopFromList({json.dumps(paths)})")
    assert [p["eg"] for p in got] == list(OWN)
    assert [p["at"] for p in got] == list(range(6))
    assert [p.get("dur", 2) for p in got] == [2, 2, 0.3, 0.5, 1, 1]
    grow, spin, dim, pulse, wobble, blink = got
    assert "size = 1.5;" in grow["src"] and "spring = 0;" in grow["src"]
    assert grow["tr"]["sx"][-1] == grow["tr"]["sy"][-1] == 1.5
    assert "far = 360;" in spin["src"] and "clockwise = true;" in spin["src"]
    assert spin["tr"]["turn"][-1] == 360
    assert "left = 0.5;" in dim["src"] and set(dim["tr"]["op"]) == {0.5}
    # it fades by half as it grows by a twentieth, and is back
    assert max(pulse["tr"]["sx"]) == pytest.approx(1.05)
    assert min(pulse["tr"]["op"]) == pytest.approx(0.5)
    assert pulse["tr"]["sx"][-1] == pulse["tr"]["op"][-1] == 1
    # two degrees each way, and still at the end
    assert max(wobble["tr"]["turn"]) == pytest.approx(2, abs=0.1)
    assert min(wobble["tr"]["turn"]) == pytest.approx(-2, abs=0.1)
    assert wobble["tr"]["turn"][-1] == pytest.approx(0)
    assert blink["tr"]["op"][0] == 0 and blink["tr"]["op"][-1] == 1


def test_they_go_on_from_one_another():
    """each `by` is by so much more, whatever was done to it before"""
    grow, spin = OWN["grow"], OWN["spin"]
    res = _own((*grow, 'repeatCount="2000"'), (*spin, 'autoRev="1"'),
               (*grow, ""), (*spin, 'accel="50000" decel="50000"'))
    paths = res["spec"]["slides"][0]["items"][0]["paths"]
    got = _say(f"mopFromList({json.dumps(paths)})")
    assert [p["tr"].get("sx", [0])[-1] for p in got] == [1.5, 0, 1.5, 0]
    assert got[0]["rep"] == 2 and got[1]["back"] == 1
    assert got[3]["tr"]["turn"][-1] == 360
    # slow at both ends: an eighth of the way in a quarter of the time
    q = got[3]["tr"]["turn"][len(got[3]["pts"]) // 4]
    assert q == pytest.approx(45, abs=2)


def test_what_is_no_move_is_still_said_to_be_left_out():
    colour = ('<p:animClr clrSpc="rgb" dir="cw">' + _bhv(
        '<p:cTn id="6" dur="2000" fill="hold"/>', "fillcolor")
        + '<p:to><a:srgbClr val="FF0000"/></p:to></p:animClr>')
    res = _own((1, colour, ""), (*OWN["spin"], ""))
    assert res["lost"] == ["1 emphasis effect (left out)"]
    (p,) = res["spec"]["slides"][0]["items"][0]["paths"]
    assert p["keys"] == {"turn": [[0, 0], [1, 360]]}
