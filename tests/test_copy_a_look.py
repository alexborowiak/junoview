"""Format painter, the PowerPoint way.

Copy-a-look mode ("Copy this look to objects I click") stays on until Esc,
which is PowerPoint's double-click-to-keep. The keyboard pair: Ctrl+Shift+C
copies the selected object's look and Ctrl+Shift+V puts it on the
selection. Ctrl+Shift+V remains Paste in place: it pastes a look only when
a look was copied more recently than an object. Copy look / Paste look are
rows on the right-click menu too.
"""

from __future__ import annotations

from junoview import assets


def test_the_look_buffer(out):
    assert "  var lookBuf=null,lookStamp=0,objStamp=0,clipSeq=0;" in out
    fn = out.split("  function pasteLook(){")[1].split("\n  }\n")[0]
    # what Match is set to match: the look, not the place
    assert ("if(to&&matchCopy(lookBuf,to,matchFieldsFor(to.k,LOOK_WHAT))) n++;"
            in fn)
    assert "return !!lookBuf&&lookStamp>objStamp&&selectedIdxs().length>0;" \
        in out
    # every object copy moves the stamp on
    assert "    objStamp=++clipSeq;" in out


def test_the_keys_and_the_rows(out):
    keys = out.split("  document.addEventListener('keydown',function(e){\n"
                     "    if(picking>=0){")[1]
    assert keys.index("if(copyLook()) toast(") \
        < keys.index("var nc=copySel();")          # before plain Ctrl+C
    assert keys.index("if(pasteLookWanted()){") \
        < keys.index("if(!clipBuf.length){")       # before paste in place
    assert "row('Copy look','Ctrl+Shift+C',function(){" in out
    assert ("row('Paste look',lookStamp>objStamp?'Ctrl+Shift+V':'',"
            "function(){") in out


def test_home_has_a_real_format_painter(out):
    html = assets.deck_html()
    assert '<i data-ic="brush"></i> Paint style' in html
    assert 'aria-pressed="false"' in html.split('id="hm-copylook"')[1][:300]
    fn = out.split("  function formatPainter(){")[1].split("\n  }")[0]
    # its choices ride on the waiting match; Match's remembered ticks
    # (Size, Position, Multi-select) are never overwritten
    assert "matchLastSet(" not in fn
    assert "armMatch('to',{what:LOOK_WHAT,multi:false});paintBtnSync();" in fn
    assert "  var LOOK_WHAT=['text','fill'];" in out
    # Paste look copies a look, whatever Match was last left on
    assert "matchCopy(lookBuf,to,matchFieldsFor(to.k,LOOK_WHAT))" in out
    assert "what=what||(matchArm&&matchArm.what)||matchLast().what;" in out
    assert "      what:opts.what||null,keys:opts.what?null:matchLast().keys};" \
        in out
    # pressed for its own match only, not for Match's
    assert "var on=!!(matchArm&&matchArm.what);" in out
    assert "if(typeof paintBtnSync==='function') paintBtnSync();" in out
