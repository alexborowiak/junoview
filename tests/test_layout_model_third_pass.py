"""The layout model: findings pinned as substring checks.

These are substring pins only. A substring test cannot see a tile lit for
the wrong layout or "Confidential resul" printed on another deck's slide,
so the runtime half is guarded by driving the app live.
"""

from __future__ import annotations


def test_a_saved_layout_keeps_no_words_and_arrives_as_placeholders(out):
    # [31] the slot's word, never the slide's; old stores read the same way
    assert "  function arrWord(a){" in out
    assert "      if(a.k==='text') o.text=arrWord(o);" in out
    assert "          if(a&&a.k==='text') a.text=arrWord(a);" in out
    assert "annotLabel(a).replace(" not in out
    # New slide places the shapes as placeholders, cells empty
    assert "      ns.annots=deep(arr.annots).map(function(a){" in out
    assert "        if(a&&a.k==='text') a.ph=1;" in out
    assert "        if(a&&a.k==='cell') a.ref=null;" in out


def test_the_pickers_stamp_which_layouts_not_how_many(out):
    # [32] two decks with one custom layout each must not share tiles
    assert "      var stamp=variant+':'+((pres&&pres.layouts)||[]).map(" in out
    assert "((pres&&pres.layouts)?pres.layouts.length:0);" not in out


def test_new_slide_lands_after_the_whole_version_group(out):
    # the same rule dupSlide follows
    assert ("    var ar=(typeof altRun==='function')?altRun(cur):null;\n"
            "    var at=ar?(ar.at+ar.n):(pres.slides.length?cur+1:0);") in out


def test_a_saved_tile_is_known_by_its_id_and_relit(out):
    # [34] id, not index; a store entry without one gets a steady one
    assert "      b.dataset.arrId=arr.id;" in out
    assert "        lsSet(newLayKey(),'arr:'+b.dataset.arrId);" in out
    assert "      var hit=arrById(key.slice(4));" in out
    assert "        if(!arr.id) arr.id='arr'+i;" in out
    assert "arrList()[+key.slice(4)]" not in out
    # the rebuilt tiles re-light, so Forget leaves the readout honest
    assert ("    if(typeof syncNewSlideMarks==='function') syncNewSlideMarks();\n"
            "  }\n"
            "  function arrById(id){") in out


def test_a_placeholder_is_never_carried_by_change_layout(out):
    # only typed boxes enter the reuse pool (cells: only with a ref), nor a
    # footer or slide number the old layout put down, nor a shape with
    # words in it, which stays where it is
    assert ("    var texts=free.filter(function(a){"
            "return a.k==='text'&&!a.ph&&!a.role\n"
            "      &&!isShapeText(a)&&!rides.some(function(r)"
            "{return r.c===a;});});") in out
    assert ("    for(;ci<cells.length;ci++) if(cells[ci].ref) "
            "next.push(cells[ci]);") in out


def test_a_placeholder_leaves_the_editor_nowhere(out):
    # placeholders are not sent to PowerPoint, names, canvas words or
    # thumbnail words (a shape waiting for its words goes there as the shape,
    # and nothing is written in it)
    assert "      if(a.k==='text'&&a.ph&&!isShapeText(a)) return;" in out
    assert "var _pg=a.ph?{t:'',h:''}:textPage(a,_pn<0?0:_pn);" in out
    assert "      return a.k==='text'&&a.text&&!a.ph;});" in out
    assert ("    var tx=txs.filter(function(a){return !isShapeText(a);})[0]"
            "||txs[0];") in out
    assert "      if(a.ph) return;   /* a hint is not a heading */" in out
    assert "miniText(d,a,a.ph===2?String(a.text||''):a.ph?'':a.maths?texPlain(" in out
    assert "          a.ph?'is-ph':'');return;}" in out
    assert ".mini-tx.is-ph{opacity:.38;outline:1px solid currentColor;" in out


def test_a_choice_that_no_longer_exists_is_the_default(out):
    # [37] the builder's Delete, the strip's re-light, and newVersion agree
    assert ("          if(lsGet(newLayKey())===l.id) "
            "lsSet(newLayKey(),newLayDefault());") in out
    assert "    if(!chosen&&key!==dflt&&tiles.length){" in out
    assert "      lsSet(newLayKey(),dflt);" in out
    assert ("      lay=lay||layoutById(/^arr:/.test(key)?newLayDefault():key)\n"
            "        ||layoutById(newLayDefault());") in out


def test_on_a_poster_the_tile_is_new_slide_too(out):
    # a poster has slides, and New version is a slide's
    assert "'New version':'New slide'" not in out
    assert "Copy this poster to a new version" not in out
