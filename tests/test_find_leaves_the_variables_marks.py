"""Document Find does not erase the Variables match.

The Variables filter paints its matched letters with the same
mark.jv-hit look. The document's marks also carry jv-doc, and that is all
Find clears, so running or closing Find leaves the highlight of a
still-active Variables query.
"""

from __future__ import annotations

from junoview import assets


def test_document_marks_carry_their_own_class():
    app = assets.load("js/app.js")
    mark = app.split("  function findMark(root,term){")[1].split("\n  function ")[0]
    assert "        mk.className='jv-hit jv-doc';" in mark
    # the Variables filter's mark is plain jv-hit: the look, not the class
    # Find clears
    assert "              mk.className='jv-hit';" in app


def test_find_clears_only_its_own_marks():
    app = assets.load("js/app.js")
    clear = app.split("  function findClear(){")[1].split("\n  function ")[0]
    # the marks it made, then any copy of one, found by jv-doc
    assert ("findHits.forEach(function(m){marks.push.apply(marks,"
            "findPieces(m));});") in clear
    assert "    marks.forEach(unwrap);" in clear
    assert "    if(marked) findSweep(unwrap,marks);" in clear
    sweep = app.split("  function findSweep(unwrap,marks){")[1].split(
        "\n  function ")[0]
    assert "      'mark.jv-doc,.jv-hitcard,.jv-hitopen'),function(n){" in sweep
    assert "      if(n.tagName==='MARK'&&n.classList.contains('jv-doc')){" in sweep
    assert "$$('.jv-hit')" not in clear
    go = app.split("  function findGo(d){")[1].split("\n  function ")[0]
    assert "    $$('.jv-doc.on').forEach(function(m){m.classList.remove('on');});" in go
