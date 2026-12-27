"""A picture is embedded by default; link-only is a choice.

A web address typed at the address field, pasted as HTML, or pasted onto a
flip book is read into the deck (fetchDataUrl), with the address kept
beside the bytes (psrc). Only a site that refuses the read leaves it as a
link, and the toast says so. "Link only" is a switch on the Images pane
row and on the Object tab, worded as the size saving it is. Refresh
re-reads from a file, a path or an address, and turns a link back into
bytes.

Driven live against a small CORS-enabled server: the typed address landed
as data: with psrc set; Link only swapped the bytes for the address and
back; an unreachable address stayed a link with the toast.
"""

from __future__ import annotations


def test_every_door_reads_the_picture_in(out):
    assert "  function fetchDataUrl(url){" in out
    fn = out.split("  function placeFromAddress(addr){")[1].split("\n  }")[0]
    assert "      fetchDataUrl(addr).then(function(full){" in fn
    # the address goes on with the picture, in its one undo step
    assert ("            placeSaid(ask,placeImage(small,picShape(im),"
            "{psrc:addr},") in fn
    assert ("          placeSaid(ask,placeImage(addr,picShape(im),"
            "null,null,ask),\n"
            "            'The picture','Placed as a link to '") in fn
    # the paste doors go through the same door
    assert "    placeFromAddress(pic.src);\n    return true;" in out
    assert "        .then(function(b){flipAddFiles(bk,[b],said);})" in out


def test_link_only_is_a_switch_you_see(out):
    assert "  function picSetLink(a,on){" in out
    assert "      act(r.pic==='link'?'Link only':'Embedded'," in out
    assert 'id="fmt-imglink" hidden' in out
    assert "'fmt-imgrefresh','fmt-imglink'," in out
    assert "      picSetLink(a,picState(a)!=='link').then(function(){showFmt();});" \
        in out
    # refresh re-reads from any address, and a link becomes bytes
    assert "        if(/^https?:\\/\\//i.test(addr)) return fetchDataUrl(addr);" \
        in out
    assert "          if(wasLink&&addr0) e.a.psrc=addr0;" in out
    assert "        ?' Refresh from file':' Refresh from path');" in out
