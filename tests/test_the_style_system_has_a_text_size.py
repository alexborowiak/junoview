"""The Style system has a text size you can type.

The table's bar has a Text size box in points, given to the ticked rows or
to every row when none is ticked. A Size cell reads and writes points and
shows the size a box actually gets when it says nothing itself. A named
type's readout is a box you can type in. This covers the plain-text-boxes
bucket ("Text boxes, all of them") as well as named types.
"""

from __future__ import annotations


def test_the_table_bar_has_a_size_for_all_of_them(out):
    assert ("    var isTx=!dgIsObj()||/^(text|loose)$/.test(dgObjKind());\n"
            "    if(isTx&&rows.length){") in out
    assert "      szl.textContent='Text size';szw.appendChild(szl);" in out
    assert "      szi.type='number';szi.className='dgt-n dgt-szin';" in out
    assert "      var all=marked.length?marked:shown," in out
    # (a locked box stays as it is, and the message says how many)
    assert "        open=all.filter(function(r){return !dgShut(r);});" in out
    assert "        open.forEach(function(r){dgSizeTo(r.a,pt);});" in out
    # in the page's own points (ptSize), not x5.4
    assert "    a.size=sizeClamp(Math.round(ptSize(pt)*100)/100);" in out
    # the button says how many boxes it will change
    assert ("      szb.textContent=marked.length?('Set '+marked.length+' ticked')"
            ) in out
    assert "        if(e.key==='Enter'){e.preventDefault();setSize();}" in out


def test_the_size_cell_speaks_points_and_shows_the_effective_size(out):
    assert "  function dgNum(r,key){" in out
    assert "      return v==null?'':pt?String(Math.round(sizePt(v)))" in out
    # the effective size is what the slide draws an unsized box at
    # (fontPx's 2.6), not its type's size
    assert ("    if(pt) inp.placeholder="
            "String(Math.round(sizePt(a.k==='table'?2.2:2.6)));") in out
    assert "        if(v>0) dgSizeTo(a,v); else delete a.size;" in out
    assert "        cell(dgNum(r,'size'),'dgt-num');" in out
    # the unit is in the heading
    assert "    if(isTx) heads=heads.concat(['Size (pt)','Font']);" in out


def test_a_named_type_s_size_is_typed_not_read(out):
    assert "    szIn.type='number';szIn.className='dgt-n dg-sizein';" in out
    # (its default, so Escape and Ctrl+Z in the field know what it was)
    assert "    szIn.defaultValue=String(Math.round(sizePt(typePct)));" in out
    # between 0.2 pt and 240 pt (or 44% of the page) on any page, since 0.6%
    # of the page's height was 14 pt on A1
    assert ("      rec.size=sizeClamp(Math.round(ptSize(pt)*100)/100);") in out
    assert "sz.textContent='Text size '+Math.round(typePct*5.4)+' pt';" not in out
