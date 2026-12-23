"""Clipboard group on Home.

Cut, Copy and Paste (split: in place, as plain text, a copied look), with
Cut over Copy and Format painter. They act on highlighted words while
typing and on the selected objects otherwise, falling through to the slide
like the keys. Paste prefers Junoview's own copy, then asks the browser for
the system clipboard.
"""

from __future__ import annotations


def test_the_group_leads_home(out):
    grp = out.split('<span class="rbn-grp rbn-clip" data-tab="home"')[1] \
        .split('<span class="rbn-lab">Clipboard</span>')[0]
    # Find is in the Search box, not on Home
    assert '<span class="rbn-lab">Clipboard</span>' in out
    assert 'id="hm-find"' not in out
    for bid in ("hm-paste", "hm-paste-caret", "hm-cut", "hm-copy",
                "hm-copylook", "hm-paste-place", "hm-paste-plain",
                "hm-paste-look"):
        assert f'id="{bid}"' in grp, bid
    assert out.index('class="rbn-grp rbn-clip"') \
        < out.index('class="rbn-grp rbn-slides"')


def test_the_buttons_do_what_the_keys_do(out):
    fn = out.split("  function clipBtn(which){")[1].split("\n  function clipBoot")[0]
    assert "try{document.execCommand(which);}catch(e){}" in fn
    assert "var nc=copySel();" in fn and "var nx=cutSel();" in fn
    assert "else if(slideCopy(cur)) slideClipSaid('copied');" in fn
    assert "if(which==='paste'&&clipBuf.length){pasteBuf('auto');return;}" in fn
    assert "cb.read().then(function(items){" in fn
    assert "pasteBuf('place');" in fn
    assert "var nl=pasteLook();" in fn
    assert "    clipBoot();" in out
    assert "if(typeof clipSync==='function') clipSync();" in out
