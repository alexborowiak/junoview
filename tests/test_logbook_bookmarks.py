"""A logbook's bookmarks (57o2), the parts that are worked out: a name,
where a link goes, and the places the text's attributes are read and kept.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets

FNS = ("lbBmOk", "lbBmName", "lbToOk", "lbBmDxHead", "lbBmDxAnchor", "lbBmDxCount",
       "lbBmDxStart", "lbBmDxEnd", "lbBmDxRest", "lbBmDxHeads", "dxEsc")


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
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def test_a_name_is_words_own():
    given = ["sampling", "the sampling!", "  Site A.2 ", "9 lives", "Méthode",
             "_hidden", "", "!!!", "x" * 60, "漢字", "a<b>", None]
    assert _run("[" + ",".join(json.dumps(g) for g in given) + "].map(lbBmName)") == [
        "sampling", "the_sampling", "Site_A_2", "lives", "Méthode", "hidden", "", "",
        "x" * 40, "漢字", "ab", ""]
    # what is kept is only ever one of those
    assert _run("['ok','9no','a b','_x','a\"b','',null].map(lbBmOk)") == [
        "ok", "", "", "", "", "", ""]


def test_where_a_link_goes():
    given = ["b:Name", "h:sec:intro-2", "b:9no", "h:a b", "x:y", "",
             "javascript:1", None]
    assert _run("[" + ",".join(json.dumps(g) for g in given) + "].map(lbToOk)") == [
        "b:Name", "h:sec:intro-2", "", "", "", "", "", ""]
    assert _run("[lbBmDxAnchor('b:Name'),lbBmDxAnchor('h:sec:a-b')]") == [
        "Name", "_Jv_sec_a_b"]


def test_a_bookmark_in_a_word_file_begins_once_and_ends_once():
    ps = [{"h": '<span data-bm="a">one</span> two'},
          {"h": 'x <span data-bm="a">three</span>, <span data-bm="b"></span>'},
          {"h": '<a data-to="h:sec:q">link</a>'}]
    got = _run("(function(){var cx={bm:lbBmDxCount(" + json.dumps(ps) + """)},o=[];
      o.push(lbBmDxStart(cx,'a'));o.push(lbBmDxEnd(cx,'a'));
      o.push(lbBmDxStart(cx,'a'));o.push(lbBmDxEnd(cx,'a'));
      o.push(lbBmDxStart(cx,'b'));o.push(lbBmDxRest(cx));o.push(lbBmDxEnd(cx,'b'));
      o.push(lbBmDxRest(cx));return o;})()""")
    assert got == ['<w:bookmarkStart w:id="2000" w:name="a"/>', "", "",
                   '<w:bookmarkEnd w:id="2000"/>',
                   '<w:bookmarkStart w:id="2001" w:name="b"/>',
                   '<w:bookmarkEnd w:id="2001"/>', '<w:bookmarkEnd w:id="2001"/>', ""]
    assert _run(f"lbBmDxHeads({json.dumps(ps)})") == {"sec:q": 1}


def test_read_kept_and_followed_everywhere():
    ann = assets.load("js/deck/15-annotations.js")
    assert "aTo=lbToOk(n.getAttribute('data-to'));" in ann
    assert "if(bmN) n.setAttribute('data-bm',bmN);" in ann
    notes = assets.load("js/deck/20-notes-and-tables.js")
    # a place has no words, and is kept all the same
    assert ("if(tg==='SPAN'&&c.getAttribute('data-bm')&&!c.firstChild&&cx.soft){"
            in notes)
    assert "p.h=lbBmStrip(p.h,el.classList.contains('lb-tx'));});" in notes
    assert "if(isLogbook()) lbLinksOut(page,s);" in \
        assets.load("js/deck/60-saving-and-export.js")


def test_a_box_opened_again_commits_again():
    """Leaving a box takes its commit hooks off; opened again without them, a
    page break or a bookmark put in by a command was not in the file until the
    next key."""
    src = assets.load("js/deck/20-notes-and-tables.js")
    open_ = src[src.index("    function beginEdit(){"):]
    open_ = open_[:open_.index("    function endEdit(){")]
    assert "if(!el.__jvFlush) el.__jvFlush=function(){commitNow(true);};" in open_
    assert "if(!el.__jvSoon) el.__jvSoon=function(){" in open_


def test_find_and_replace_shows_one_mode_at_a_time():
    css = assets.deck_css()
    assert ".find-pop [data-fmode][hidden]{display:none;}" in css
