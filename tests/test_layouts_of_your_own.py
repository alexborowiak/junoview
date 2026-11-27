"""Layouts of your own.

The built-in catalogue is a fixed table in the source, and "Save this
slide's layout" records an arrangement of a slide that already exists.
Neither lets you design the shape you want and then fill it, so the
layout builder does.

Three slots placed and named "Panel over notes" and saved appear in the
New slide gallery, and New slide builds a slide with a title, a figure
panel and body text where they were put.
"""

from __future__ import annotations

from junoview import assets


def test_the_fragment_is_listed_or_it_is_dead_code():
    assert "52-layout-builder" in assets.DECK_PARTS
    assert assets.DECK_PARTS == tuple(sorted(assets.DECK_PARTS))
    assert assets.DECK_PARTS[-1] == "99-boot"


def test_the_catalogue_is_the_built_ins_plus_yours(out):
    """One list, so a layout of your own is a layout in every sense
    rather than a second kind of thing."""
    assert "  function allLayouts(){" in out
    assert ("    var mine=(pres&&Array.isArray(pres.layouts))?pres.layouts:[];\n"
            "    return LAYOUTS.concat(mine.filter(function(l){\n"
            "      return l&&l.id&&Array.isArray(l.items);}));") in out
    assert ("    allLayouts().forEach(function(l){if(!hit&&l.id===id) hit=l;});"
            in out)
    assert ("      var list=allLayouts().filter(function(l){\n"
            "        return !!l.poster===isPoster&&l.id!=='blank';});") in out
    # the pickers cache what they drew, so the stamp names yours. It is a
    # signature, not a count: two decks with one custom layout each must
    # not share tiles
    assert ("      var stamp=variant+':'+((pres&&pres.layouts)||[])"
            ".map(function(l){\n"
            "        return (l&&l.id)+'/'+(l&&l.label)+'/'"
            "+((l&&l.items)||[]).length;\n"
            "      }).join(',');") in out
    assert "      row.dataset.built=stamp;row.innerHTML='';" in out


def test_the_builder_is_a_board_some_slots_and_a_name(out):
    html = assets.deck_html()
    assert 'class="img-ov" id="lay-make"' in html
    for cid in ("lay-make-body", "lay-make-close", "lay-make-new"):
        assert f'id="{cid}"' in html, cid
    assert 'id="hm-lay-new"' in html
    assert 'id="hm-lay-makewrap"' in html
    assert 'id="hm-lay-arrsave"' in html
    assert 'id="hm-lay-arrs"' in html
    assert "wireMenuToggle('hm-lay-makewrap','hm-lay-make-caret'," in out
    assert "New layout</button>" in html
    assert "  function layoutBuilderBoot(){" in out
    assert "  layoutBuilderBoot();" in out
    # four kinds of slot, and what each becomes
    assert "  var LB_SLOTS=[" in out
    # each slot carries the role it names, or the palette offers "Title"
    # and "Heading" and builds boxes that are neither; each has its icon,
    # among twelve kinds
    assert ("    ['title','Title',{k:'text',w:88,h:12,text:'Title',"
            "size:5,b:1,\n      style:'h1'},'text'],") in out
    assert "style:'h2'},'text']," in out and "style:'body'},'text']," in out
    # ...and it survives the trip onto the board
    assert "          if(base.style) it.style=base.style;" in out
    assert "    ['cell','Figure panel',{k:'cell',w:44,h:50},'cellcard']," in out
    # drag to move, grip to resize, both in page percent
    assert "addEventListener('pointerdown',function(e){drag(e,'move');});" in out
    assert "addEventListener('pointerdown',function(e){drag(e,'size');});" in out
    assert "            it.x=Math.max(0,Math.min(100-ow," in out
    # ...and the numbers, for the same reason the design screen has them
    assert "      [['x','X'],['y','Y'],['w','Width'],['h','Height']]" in out


def test_saving_one_puts_it_in_the_gallery(out):
    # one save path (lbSaveLayout) for the button and the tests
    assert "var nl={id:mintLayoutId(),label:label,items:items};" in out
    assert "    lbInvalidate();\n    renderLayoutPicker();" in out
    assert "  function lbInvalidate(){" in out
    # an existing one can be edited -- its slides follow it -- or deleted
    assert "      hit.label=label;hit.items=items;" in out
    assert "      flowed=layoutFlow(hit,oldItems,oldMast);" in out
    assert "          lbEdit=l.id;lbName=l.label;lbItems=deep(l.items||[]);" in out
    assert "rm.title='Slides already laid out this way keep their boxes';" in out


def test_a_layout_of_your_own_survives_a_save(out):
    """A layout of your own survives a save.

    A deck key the browser keeps and the Python rebuild sheds works until
    the deck is saved to the project and reopened, which is what the
    parity test exists to catch."""
    assert "      layouts:pres.layouts||[]," in out          # the undo snapshot
    assert "    if(Array.isArray(p.layouts)&&p.layouts.length){" in out
    assert "        if(LAYOUTBYID&&LAYOUTBYID[l.id]) return;" in out
    # ...and the Python side carries it
    from pathlib import Path
    py = (Path(assets.__file__).parent.parent / "notebook"
          / "presentations.py").read_text(encoding="utf-8")
    assert 'if isinstance(p.get("layouts"), list) and p["layouts"]:' in py
    assert 'entry["layouts"] = lays' in py
