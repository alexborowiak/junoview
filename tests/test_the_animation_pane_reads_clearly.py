"""The Animation pane opens on Order and names what it lists.

Every row names its object (itemLabel has a case for a code box), the
slide's amber badges number every click an object has, not only entrances
(a code box that is there from the start and runs on click 2 wears one),
and the pane opens on Order, not on whichever tab was used last.
"""

from __future__ import annotations

from junoview import assets


def test_the_pane_opens_on_order(out):
    # Order is first in the strip and the one marked selected at load
    i_ord = out.index('id="animpane-tab-ord"')
    i_cfg = out.index('id="animpane-tab-cfg"')
    assert i_ord < i_cfg
    assert ('role="tab" aria-selected="true" aria-controls="animpane-body"'
            in out)
    # ...and every open lands there, not on the last tab used
    assert "  var animTab='ord';" in out
    assert "        if(typeof animTabSet==='function') animTabSet('ord');" in out
    assert "ANIMTAB_KEY" not in out
    # Highlight's door still means Configure
    assert "        if(typeof animTabSet==='function') animTabSet('cfg');" in out


def test_a_code_box_is_named_by_its_first_line(out):
    assert "    if(a.k==='code')\n      return 'Code \\u2014 '" in out
    assert "    return annotLabel(a)||'Object';" in out
    # no kind falls through to the bare word any more
    body = out[out.index("  function itemLabel(s,idx){"):]
    body = body[:body.index("\n  }\n")]
    assert "return 'item';\n" not in body.split("if(!a) return 'item';", 1)[1]


def test_a_row_names_the_object_and_the_tag_says_what_happens(out):
    assert "' runs'" not in out
    assert "' in focus'" not in out
    assert "' disappears'" not in out
    # every row's last button is Remove
    assert "'\\u2715 Stays'" not in out
    assert "'\\u2715 None'" not in out
    assert out.count("acts.push(['\\u2715 Remove',") == 4   # a path's
    # one line says how to read the list
    assert "key.className='anim-key';" in out
    # pointing at a row lights its object
    assert "        if(names[0]) rowLights(r,names[0][1]);" in out
    assert "el.classList.toggle('an-rowhot',on);" in out


def test_the_slide_numbers_every_click_an_object_has(out):
    assert "        if(editing) clickBadge(el,ba,steps,plan);" in out
    assert "  function annotClicks(a,steps,plan){" in out
    # arrives, runs (or a focus), leaves -- each with its own mark
    assert "      if(f.fx==='run') put(f.at,'\\u25b8','the code runs');" in out
    assert "      else put(f.at,'\\u25ce',focusName(f).toLowerCase()" in out
    assert ("    if(o!=null) put(o,'\\u2715','leaves ('+"
            "fxName(fxNow(a,true).t,true)+')');") in out


def test_configure_says_which_clicks_the_object_is_on(out):
    assert "    var cs=annotClicks(a,slideBuildSteps(s),flipPlan(s));" in out
    assert "wc.className='cfg-clicks';" in out
    assert "    cfgHead(host,'on a later click');" in out
    # Run the code only on a code box that runs; each has its own icon
    assert ("      if(p[0]==='run'&&!(typeof cbExe==='function'&&cbExe(a)))"
            " return;") in out
    assert "      cfgChip(row,focusIcon(p[0]),p[1],now===p[0],p[2]," in out
    # the whole-slide presets sit under a rule of their own
    assert ("    cfgHead(host,'the whole slide')"
            ".classList.add('cfg-slide');") in out


def test_the_css():
    css = assets.deck_css()
    assert ".an-item.an-rowhot,.an-arrow-line.an-rowhot{" in css
    # the numbers are up only while the panel is, and clear of the handle
    # a selected object has at that corner
    assert (".deck-stagewrap:has(>#animpane:not([hidden])) .an-buildno"
            "{display:flex;}") in css
    assert ".an-item:is(.sel,.grpsel)>.an-buildno{top:-32px;}" in css
    assert ".anim-key{" in css
    assert ".cfg-clicks{" in css
    assert ".anim-cfg .anim-h.cfg-slide{" in css


def test_configure_reads_the_ribbon_after_it_is_synced(out):
    """The start and leave chips copy the ribbon's buttons, so a selection
    must sync the ribbon before the pane."""
    start = out.index("    animPaneSync=function(){")
    body = out[start:out.index("    };", start)]
    assert body.index("      timingSync();animOutSync();") < body.index(
        "      if(typeof animCfgSync==='function') animCfgSync();")
    assert "The first click has nothing before it" in out
