"""Thumbnail selection and ordinary slide-sorter shortcuts."""

from __future__ import annotations


def test_clicking_the_current_thumbnail_selects_the_slide(out):
    """A stale object selection must not steal the next Copy or Delete."""
    # the row's index is read off the row: a kept row can stand somewhere
    # else after an add, a delete or a drag
    assert ("        if(at===cur){\n"
            "          var layer=stage.querySelector('.annot-layer');\n"
            "          if(layer) selectAnnot(layer,null);") in out


def test_slide_copy_is_a_snapshot_and_the_latest_internal_copy(out):
    body = out.split("  function slideCopy(i){")[1].split("\n  }")[0]
    assert "    slideClip=deep(s);" in body
    assert "    clipBuf=[];clipGrpMeta={};" in body
    assert "sysClipWrite([],words||" in body


def test_slide_shortcuts_defer_to_an_object_selection(out):
    assert ("        if(selIdxs().length) duplicateSel();\n"
            "        /* several thumbnails picked: all of them, as the bar's"
            " Duplicate\n"
            "           and PowerPoint do */\n"
            "        else if(filmPickIdx().length) dupSlides(filmPickIdx());\n"
            "        else if(dupSlide(cur)) toast('Slide duplicated');") in out
    assert ("        else if(slideCopy(cur)){\n"
            "          e.preventDefault();slideClipSaid('copied');}") in out
    # slideCut owns its toast because a poster asks first; the key still
    # prevents the browser's native cut as soon as the action is taken.
    assert ("        else if(slideCut(cur)){\n"
            "          e.preventDefault();}") in out
    # Delete takes the slide only when a thumbnail was chosen last (a guide
    # box pressed last goes before anything: 00 gbDeletePicked; a block of
    # cells picked in a table loses its words, not the table: 21
    # tblBlockClear)
    assert ("        if(typeof gbDeletePicked==='function'&&gbDeletePicked()){}\n"
            "        else if(tblBlockClear()){}\n"
            "        else if(selIdxs().length) deleteSel();\n"
            "        else if((selAnnot==='t'||selAnnot==='s')&&dS){") in out
    assert ("        else if(slidePicked){\n"
            "          var dPk=filmPickIdx();\n"
            "          if(dPk.length) delSlides(dPk); else delSlide(cur);") in out


def test_slide_paste_uses_both_clipboard_paths(out):
    """The real event wins; the timer covers browsers that fire none."""
    assert ("    if(slideClip&&(ours||mk.indexOf('junoview/slide')===0)){\n"
            "      e.preventDefault();"
            "if(slidePaste(cur)) slideClipSaid('pasted');\n"
            "      return;\n    }") in out
    assert "          else if(slidePaste(cur)) slideClipSaid('pasted');" in out


def test_every_picked_thumbnail_goes_on_the_clipboard(out):
    """Copy, Cut and the ribbon's Duplicate and Delete are for all of the
    thumbnails picked, not only the one on screen."""
    copy = out.split("  function slideCopy(i){")[1].split("\n  }")[0]
    assert "slidesMeant(i)" in copy and "slideClipFrom.all=" in copy
    cut = out.split("  function slideCut(i){")[1].split("\n  }")[0]
    assert "if(many.length>1) delSlides(many);" in cut
    assert "if(pk.length) dupSlides(pk); else dupSlide(cur);" in out
    assert "if(pk.length) delSlides(pk); else delSlide(cur);" in out


def test_pasted_slides_share_the_safe_duplicate_path(out):
    paste = out.split("  function slidePaste(i){")[1].split("\n  }")[0]
    # a slide from another deck is moved in first, then the same path
    assert "    return putSlideCopy(src,i);" in paste
