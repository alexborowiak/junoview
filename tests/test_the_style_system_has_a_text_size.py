"""The Style system has a text size you can type.

The table's bar has a Text size box in points, given to the ticked rows or
to every row when none is ticked. A Size cell reads and writes points and
shows the size a box actually gets when it says nothing itself. A named
type's readout is a box you can type in. This covers the plain-text-boxes
bucket ("Text boxes, all of them") as well as named types.
"""

from __future__ import annotations


def test_the_table_bar_has_a_size_for_all_of_them(out):
    assert ("    var isTx=!dgIsObj()||dgObjKind()==='text';\n"
            "    if(isTx&&rows.length){") in out
    assert "      szl.textContent='Text size';szw.appendChild(szl);" in out
    assert "      szi.type='number';szi.className='dgt-n dgt-szin';" in out
    assert "        var to=marked.length?marked:shown;" in out
    # in the page's own points (ptSize), not x5.4
    assert ("          r.a.size=sizeClamp(Math.round(ptSize(pt)*100)/100);});"
            ) in out
    # the button says how many boxes it will change
    assert ("      szb.textContent=marked.length?('Set '+marked.length+' ticked')"
            ) in out
    assert "        if(e.key==='Enter'){e.preventDefault();setSize();}" in out


def test_the_size_cell_speaks_points_and_shows_the_effective_size(out):
    assert "  function dgNum(r,key,step,pt){" in out
    assert "      inp.value=(v0!=null)?Math.round(sizePt(v0)):'';" in out
    # the effective size is what the slide draws an unsized box at
    # (fontPx's 2.6), not its type's size
    assert "      var eff=r.a.k==='table'?2.2:2.6;" in out
    assert "      inp.placeholder=String(Math.round(sizePt(eff)));" in out
    assert ("      else r.a[key]=pt?Math.round(ptSize(v)*100)/100"
            ":Math.round(v*10)/10;") in out
    assert ("        cell(dgNum(r,'size','1',true),'dgt-num');"
            "   /* in pt */") in out
    # the other number cells are untouched
    assert "      cell(dgNum(r,'x'),'dgt-num');" in out


def test_a_named_type_s_size_is_typed_not_read(out):
    assert "    szIn.type='number';szIn.className='dgt-n dg-sizein';" in out
    assert "    szIn.value=String(Math.round(sizePt(typePct)));" in out
    # between 0.2 pt and 240 pt (or 44% of the page) on any page, since 0.6%
    # of the page's height was 14 pt on A1
    assert ("      rec.size=sizeClamp(Math.round(ptSize(pt)*100)/100);") in out
    assert "sz.textContent='Text size '+Math.round(typePct*5.4)+' pt';" not in out
