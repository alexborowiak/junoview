"""Configure and Order are two tabs in the Animation pane, not one scroll.

The pane's order list is not mixed with per-object settings such as the six
numbers of a wobble, which would otherwise sit between the user and the
order.
"""

from __future__ import annotations


def test_the_pane_has_a_tab_strip(out):
    assert 'id="animpane-tab-cfg"' in out
    assert 'id="animpane-tab-ord"' in out
    assert 'role="tablist" aria-label="Animation pane"' in out
    assert 'aria-controls="animpane-cfg"' in out
    assert 'aria-controls="animpane-body"' in out
    assert "> Configure</button>" in out
    assert "> Order</button>" in out
    assert ".anim-tabs{display:flex;gap:2px;flex:none;padding:0 8px;" in out
    # the theme's ink, not white, which would be white-on-white in Light
    assert '.anim-tab[aria-selected="true"]{color:var(--chrome-ink);' in out


def test_one_half_shows_and_the_other_hides(out):
    """A class flip, never a rebuild: both halves are built either way,
    so switching cannot lose a drag or a half-typed number."""
    assert "  function animTabApply(){" in out
    assert "    cfg.hidden=(on!=='cfg');" in out
    assert "    ord.hidden=(on!=='ord');" in out
    assert "    if(tc) tc.setAttribute('aria-selected',(on==='cfg').toString());" in out
    # opening the pane lands on Order, every time
    assert "  var animTab='ord';" in out
    assert "    animTab=(which==='cfg')?'cfg':'ord';" in out
    assert "        if(typeof animTabSet==='function') animTabSet('ord');" in out


def test_quick_animate_moved_to_the_order_tab(out):
    """Clicking things in turn is setting the order, so its count and
    its three verbs belong above the list it is writing -- and arming
    it switches the pane there."""
    assert "    if(on&&typeof animTabSet==='function') animTabSet('ord');" in out
    assert ("      if(typeof seqOn==='function'&&seqOn()\n"
            "         &&typeof cfgSeq==='function'){") in out
    assert "        qa.className='anim-cfg anim-quick';" in out
    assert "        cfgSeq(qa);" in out
    assert ".anim-quick{margin:0 0 10px;padding-bottom:9px;" in out
    # the Configure tab says where it went rather than going blank
    assert "    if(typeof seqOn==='function'&&seqOn()){" in out
    assert ("      cfgNote(host,'Quick animate is running. Its controls are "
            "on the Order tab.');") in out
    # ...and the pane itself has no door to start it: that is the
    # Animation tab's Quick animate tile
    assert "sq.innerHTML=bic('stagger')+' Quick animate';" not in out
