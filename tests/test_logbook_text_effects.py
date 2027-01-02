"""Text effects in a logbook: the parts that need no browser.

Word's own markup for each (its units, its order, its alpha the other way
about), the button in the Font group, and the column's text kept while the
panel is up. The panel, the surfaces and Word's files are driven in
test_logbook_text_effects_in_a_browser.py.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn, lift_var
from junoview import assets

DECK = assets.deck_js()
HTML = assets.deck_html()


def _run(script):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    lifted = "\n".join([lift_var(DECK, "DX_UL"), lift_var(DECK, "DXI_UL")]
                       + [lift_fn(DECK, f) for f in (
                           "dxFxUnit", "dxFxCol", "dxFxSpacing", "dxFxRun",
                           "dxFxCaps", "dxFxLine", "dxFxInk", "dxiUl",
                           "dxHex")])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text("""
          var SW_REF_H=720;
          function pageOf(){return {};}
          function pagePt(){return 720;}      /* a point to each of its 720ths */
          function tokVal(c){return c==='@accent'?'#39a9c0':c;}
          """ + lifted + script + "\nconsole.log(JSON.stringify(out));\n",
                     encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_words_own_markup():
    out = _run("""
      var out=[dxFxRun({tol:{w:1,c:'@accent'},tsh:{ang:45,d:3,b:4,a:0.5},
        tgl:{b:5,a:0.6,c:'#f0a848'}}),
        dxFxRun({tol:0,tsh:0,tgl:0}),dxFxRun(null),
        dxFxSpacing({chs:0.1},11),dxFxSpacing({chs:-0.05},22),
        dxFxSpacing({chs:0},11),dxFxSpacing(null,11)];""")
    full = out[0]
    # in Word's order: glow, shadow, outline
    assert re.findall(r"<w14:(glow|shadow|textOutline) ", full) == [
        "glow", "shadow", "textOutline"]
    assert '<w14:glow w14:rad="63500">' in full          # 5 pt in EMU
    assert 'w14:blurRad="50800" w14:dist="38100" w14:dir="2700000"' in full
    assert '<w14:textOutline w14:w="12700"' in full
    assert '<w14:srgbClr w14:val="39A9C0">' in full      # the deck's, resolved
    # how much shows through, not how solid: 0.6 solid is 40% through
    assert '<w14:srgbClr w14:val="F0A848"><w14:alpha w14:val="40000"/>' in full
    assert full.count("<w14:alpha") == 2                 # a solid line has none
    assert out[1:3] == ["", ""]
    assert out[3:] == ['<w:spacing w:val="22"/>', '<w:spacing w:val="-22"/>',
                       "", ""]


def test_words_with_a_gradient_in_word():
    grad, ink, none = _run("""
      var f={tgr:{a:45,s:[[0,'#d62828'],[50,'@accent'],[100,'#264653']]}};
      var out=[dxFxRun(f),dxFxInk(f),dxFxInk({tol:{w:1,c:'#000000'}})];""")
    assert re.findall(r'<w14:gs w14:pos="(\d+)"><w14:srgbClr w14:val="(\w+)"',
                      grad) == [("0", "D62828"), ("50000", "39A9C0"),
                                ("100000", "264653")]
    assert '<w14:lin w14:ang="2700000" w14:scaled="0"/>' in grad
    # a program with no gradients has the first colour
    assert ink == "D62828" and none == ""


def test_kinds_of_underline_and_capitals_are_words_own():
    out = _run("""
      var kinds=Object.keys(DX_UL);
      var out=[kinds.map(function(k){return dxFxLine({tul:{k:k}},0);}),
        dxFxLine({tul:{k:'wavy',c:'#d62828'}},1),
        dxFxLine(null,1),dxFxLine(null,0),
        dxFxCaps({tcs:'small'}),dxFxCaps({tcs:'all'}),dxFxCaps(null),
        kinds.map(function(k){return dxiUl(DX_UL[k])===k;}),
        ['words','dottedHeavy','dashLong','dashDotHeavy','dotDash','wavyDouble',
         'none',''].map(dxiUl)];""")
    assert re.findall(r'w:val="(\w+)"', "".join(out[0])) == [
        "single", "double", "thick", "dotted", "dash", "wave"]
    # a kind of its own takes the plain line's place, and its own colour
    assert out[1] == '<w:u w:val="wave" w:color="D62828"/>'
    assert out[2:4] == ['<w:u w:val="single"/>', ""]
    assert out[4:7] == ["<w:smallCaps/>", "<w:caps/>", ""]
    # each comes back as itself, and Word's other kinds as the nearest
    assert all(out[7])
    assert out[8] == ["single", "dotted", "dashed", "dashed", "dashed", "wavy",
                      "", ""]


def test_where_word_has_them_in_a_run():
    rpr = lift_fn(DECK, "dxRuns")
    # the spacing before the size, the effects last of all
    assert rpr.index("dxFxSpacing(f.tfx") < rpr.index("<w:sz w:val=")
    assert rpr.index("<w:vertAlign") < rpr.index("x+=dxFxRun(f.tfx);")
    # a heading's words are a heading's size, and one with a size of its own
    # is so many times that: every style is as big in Word as on the page
    assert "cx.szk=dxStSize(p.st);" in DECK
    assert "Math.round(base*(cx.szk||1)*f.em*2)" in rpr
    said = dict(re.findall(r"(\w+):([\d.]+)", lift_var(DECK, "DX_ST_SZ")))
    drawn = {}
    for names, rule in re.findall(
            r"^((?:\.an-p\[data-st=\w+\],?)+)\{([^}]*)\}", assets.deck_css(),
            re.M):
        size = re.search(r"font-size:([\d.]+)em", rule)
        for name in re.findall(r"=(\w+)", names) if size else []:
            drawn[name] = float(size.group(1))
    assert len(drawn) > 10
    assert {k: float(v) for k, v in said.items()} == drawn
    # a reader without them is told it may read past them, and Word is given
    # a file of the kind that has its Text Effects
    assert 'mc:Ignorable="w14"' in DECK
    assert "bodyXml.indexOf('<w14:')>=0?'<w:compat>" in DECK


def test_the_door_is_in_the_font_group():
    at = HTML.index('id="lb-tfx"')
    btn = HTML[at:HTML.index("</button>", at)]
    assert "Effects" in btn and 'data-ic="textfx"' in btn
    grp = HTML[:at].rindex('<span class="rbn-grp')
    assert "rbn-fontgrp" in HTML[grp:grp + 80]
    wrap = HTML[HTML.rindex("<span", 0, at):at]
    assert 'data-kinds="logbook"' in wrap
    # the box's own door still stands down there, and a layout of your own
    # has the new one beside it
    assert "'#fmt-tfxwrap'" in DECK
    layouts = assets.load("js/deck/07-ribbon-layouts.js")
    assert layouts.count("'fmt-tfxwrap','lb-tfxwrap'") == 8
    # a narrow row gives up the recent highlight colours for it, and no group
    css = assets.deck_css()
    assert ".deck.kind-logbook.ercw1 #edit-tools #fmt-hlquick{display:none;}" \
        in css


def test_the_column_stays_open_while_the_panel_is_up():
    # (the column's own: other fields write when they are left too)
    column = assets.load("js/deck/20-notes-and-tables.js")
    assert any("if(el.__tfxHold) return;" in blur[:1200] for blur in
               column.split("el.addEventListener('blur',function(){")[1:])
    assert "el.__tfxHold=1;" in lift_fn(DECK, "tfxOpen")
    done = lift_fn(DECK, "tfxLbDone")
    assert "el.__tfxHold=0;" in done
    # a citation is one piece of its line, and is in the span whole
    wrap = lift_fn(DECK, "tfxWrap")
    assert "hohUnits(root).forEach" in wrap
    assert "if(q.one){put(q.t,true);return;}" in wrap
    # the paper's own lengths
    assert "tx._tfxK=d2._lb.H/SW_REF_H;" in DECK


def test_a_thumbnail_draws_them():
    mini = lift_fn(DECK, "miniText")
    assert "parasLinesFx(w,share||parasFrom(" in mini
    assert ("miniText(b,Object.assign({},a,{x:0,y:0,w:100}),lbShareText(s),\n"
            "      'is-flow',false,lbShareParas(s));") in DECK


def test_a_contents_lines_page_number_stands_off_from_its_words():
    # small, a page is words alone: the dots between a heading and its page
    # number are not drawn
    script = (
        "function plainOf(h){return h.replace(/<[^>]+>/g,'');}\n"
        "var ps=[{st:'toch',h:'Contents'},"
        "{st:'toc1',h:'<a data-sid=\"a\">Results</a>12'},"
        "{st:'lof',h:'<a data-sid=\"b\">Figure 2: Tides</a>iv'},"
        "{st:'body',h:'<a href=\"https://x.y\">A link</a> in a line'},"
        "{h:'<a href=\"https://x.y\">A link</a>s'}];\n"
        "function lbShareParas(){return ps;}\n"
        + "\n".join(lift_fn(DECK, n) for n in ("paraPlain", "lbShareText"))
        + "\nvar out=lbShareText({}).split('\\n');"
    )
    assert _run(script) == [
        "Contents", "Results\u200312", "Figure 2: Tides\u2003iv",
        "A link in a line", "A links"]
