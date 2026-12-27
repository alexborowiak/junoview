"""A logbook table's rows, the parts that need no browser: what a row's
height and a tracked change may say, the lines of a row taller than a page on
each page, and every place the new attributes are read and written.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets

FNS = ("paraRh", "paraTc", "lbRspLines")


def _run(expr: str):
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = assets.deck_js()
    script = ("\n".join(lift_fn(src, f) for f in FNS)
              + "\nconsole.log('@'+JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
    line = [x for x in r.stdout.splitlines() if x.startswith("@")]
    assert line, r.stderr
    return json.loads(line[-1][1:])


def test_a_rows_height_is_at_least_or_exactly_in_points():
    assert _run("['a28.5','x12','a0','b12','x1585','a12.345','','x1584']"
                ".map(paraRh)") == ["a28.5", "x12", "", "", "", "", "", "x1584"]


def test_a_tracked_change_says_what_when_and_who():
    assert _run("['i1764000000000:Ann Lee','d12','i12:<b>','x12:Ann','i:Ann','d5:']"
                ".map(paraTc)") == ["i1764000000000:Ann Lee", "d12", "", "", "", ""]


def test_a_row_taller_than_a_page_is_a_line_on_each_page_it_is_on():
    # pages 100 apart, 80 of words on each: a row from 30 to 250
    got = _run("lbRspLines(30,250,{pitch:100,bh:80})")
    assert got == [{"t": 30, "b": 80}, {"t": 100, "b": 180}, {"t": 200, "b": 250}]
    # one on a page is one line
    assert _run("lbRspLines(10,40,{pitch:100,bh:80})") == [{"t": 10, "b": 40}]


def test_the_part_is_concatenated():
    assert "57n6-logbook-table-rows" in assets.DECK_PARTS
    assert assets.DECK_PARTS.index("57n6-logbook-table-rows") \
        == assets.DECK_PARTS.index("57n5-logbook-table-widths") + 1


def test_the_attributes_go_everywhere_a_row_does():
    src = assets.load("js/deck/20-notes-and-tables.js")
    for bit in ("if(paraRh(at.rh)) p.rh=paraRh(at.rh);",
                "put('data-rh',tb?paraRh(p.rh):'');",
                # (a plain paragraph made or joined is marked too)
                "put('data-rc',paraTc(p.rc));",
                "s+=' data-rh=\"'+paraRh(p.rh)+'\"'",
                "p.eqn?1:0,p.rh||'',p.rc||'',p.pf||'',",
                "if((v=paraTc(e.getAttribute('data-cc')))) o['data-cc']=v;",
                "function tpLook(e){",
                "data-rh|data-rc|data-rsp|data-eqn|spellcheck)$/;",
                "h=h.replace(/<\\/span>(?=<span data-tp)/g,'</span>\\n');"):
        assert bit in src, bit
    # exactly so tall keeps the row so tall
    assert "'height:'+rh.slice(1)+'pt;grid-template-rows:minmax(0,1fr);'" in src
    ann = assets.load("js/deck/15-annotations.js")
    assert "if(tpAt) for(k in tpAt) n.setAttribute(k,tpAt[k]);" in ann
    assert "span[data-tfx],span[data-hh],span[data-tp]" in ann


def test_the_doors():
    html = assets.deck_html()
    b = html.split('id="lb-tbl-height"')[1].split("</button>")[0]
    assert 'data-ic="rowheight"' in b and "Row height &#9662;" in b
    assert "drag the line under it" in b
    look = assets.load("js/deck/57n2-logbook-table-look.js")
    assert "btn(c,'rowheight','Row height','',pop(lbRowHeightMenu));" in look
    rows = assets.load("js/deck/57n6-logbook-table-rows.js")
    assert "var b=$('#lb-tbl-height');" in rows
    assert "lbRowBoot();" in assets.load(
        "js/deck/57n-logbook-tables.js")
    assert "lbRowWire(d2);" in assets.load("js/deck/57h-logbook.js")
    from junoview import branding
    assert "rowheight" in branding._ICON_PATHS


def test_a_tall_row_is_laid_out_before_the_pages_are_counted():
    lb = assets.load("js/deck/57h-logbook.js")
    core = lb.split("  function lbSettleCore(d2){")[1].split("\n  }\n")[0]
    assert core.index("lbRsp(tx,c);") < core.index("M=lbBreaks(")
    assert "lbRsp(tx,d2._lb);" in lb
    assert "if(txr&&txr.querySelector('p[data-rsp]')) lbRspLay(txr,c);" in lb
    brk = assets.load("js/deck/57h2-logbook-breaks.js")
    assert "if(rsp) lines=lbRspLines(bt,bb,c);" in brk
    assert "if(rsp){p.w=false;p.kl=false;}" in brk


def test_a_cells_paragraphs_and_the_list_buttons():
    tbl = assets.load("js/deck/57n-logbook-tables.js")
    assert "if(k!=='Tab'&&lbTpKey(e,tx,at)) return true;" in tbl
    assert "'data-tbl','data-cw','data-ts','data-tb','data-rh'" in tbl
    fmt = assets.load("js/deck/30-format-bar.js")
    assert "if(typeof lbTpCmd==='function'&&lbTpCmd(fn,pre)) return 'ed';" in fmt
    assert "paraCmdL(null,function(list){return paraListToggle(list,style);});" in fmt


def test_table_steps_are_changes():
    tbl = assets.load("js/deck/57n-logbook-tables.js")
    assert ("lbTrkDelRows(rows,op==='del'?0:K.r0,"
            "op==='del'?rows.length-1:K.r1);") in tbl
    assert ("if(snap) lbTrkNew(rows.filter(function(p){"
            "return p.parentNode;})[0],snap);") in tbl
    q = assets.load("js/deck/57q-logbook-review.js")
    assert ("var LB_CHANGES='ins,del,p[data-rc],span[data-cc],span[data-fc],"
            "p[data-pf]';") in q
    assert ("if(ch.tagName!=='INS'&&ch.tagName!=='DEL')"
            "{lbTrkSettle(ch,accept);return;}") in q


def test_word_has_them_both_ways():
    dx = assets.load("js/deck/57n4-logbook-table-docx.js")
    for bit in ("<w:trHeight w:val=\"'", "'exact':'atLeast'",
                "'cellIns':'cellDel'", "rIns?stamp(rIns,true)",
                "dxiA(trh,'hRule')==='exact'?'x':'a'", "cell.h=cellHtml(qs,cell);",
                "x+='<w:p><w:pPr>'+kn0+np+pp0+ind+"):
        assert bit in dx, bit
    out = assets.load("js/deck/57j-logbook-out.js")
    # a numbered list in a cell starts a list of its own, in its own numerals
    assert "return listIsOrdered(kind)?cx.newNum(kind,L,1):markId(kind);" in out


def test_the_format_says_so():
    doc = (Path(__file__).resolve().parents[1] / "DECK-FORMAT.md").read_text(
        encoding="utf-8")
    for bit in ("`data-rh`", "`data-rc`", "`data-cc`", "`<span data-tp=\"1\">`"):
        assert bit in doc, bit
