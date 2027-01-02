"""The colour menu and paste seams, in the page every run builds. The
behaviour is driven in test_colour_menu_in_a_browser.py and
test_paste_words_and_links_in_a_browser.py, which are opt-in; this keeps
the seams from being undone unnoticed."""

from __future__ import annotations

from junoview import assets


def test_the_picker_draws_itself_and_never_opens_a_window_of_its_own(out):
    html = assets.deck_html()
    pop = html[html.index('id="color-pop"'):]
    pop = pop[:pop.index('id="cp-apply"')]
    assert 'type="color"' not in pop
    for cid in ("cp-pad", "cp-hue", "cp-drop"):
        assert f'id="{cid}"' in pop
    # a press takes no focus: the focus leaving a box closes it
    assert "el.addEventListener('mousedown',function(e){e.preventDefault();});" \
        in out


def test_the_eye_dropper_is_words_and_an_icon(out):
    html = assets.deck_html()
    assert '<i data-ic="dropper"></i> Eye dropper</button>' in html
    assert "new window.EyeDropper()" in out
    # where the browser has no EyeDropper, the page samples itself
    assert "if(window.EyeDropper) cpEyeDrop(); else cpSlideDrop();" in out
    assert "The eye dropper needs Chrome or Edge" not in out
    # and search finds it under the name people use
    assert "'fmt-txcol-btn':'eye dropper eyedropper" in out


def test_the_highlighted_words_are_kept_as_offsets_not_a_live_range(out):
    """A live range points into a box that closed when the focus left it."""
    assert "cpSavedRange" not in out
    assert "cpKeep=fontRunKeep(true);" in out
    assert "o:runOffsets(el,r)}" in out
    assert "if(cpRunBack()) try{did=colorSelection(str);}" in out
    # every door onto the words puts them back first
    applied = out[out.index("  function applyTextColor(c){"):]
    assert applied.index("cpRunBack();") < applied.index("colorSelection(c)")
    # Escape from a menu does not take the focus out of the box
    assert "if(cpRunBack()||activeTextEditable()) return;" in out


def test_a_preview_in_an_open_box_draws_nothing(out):
    body = out[out.index("  function pvColour(target,c){"):]
    body = body[:body.index("\n  }\n")]
    # the redraw is the last resort: it shuts a box being typed in
    assert body.index("pvLiveOn(") < body.index("pvShow(")
    assert "::highlight(jv-pv-c){color:var(--pv);}" in assets.deck_css()


def test_a_deck_colour_is_resolved_before_the_browser_sees_it(out):
    assert "execCommand('foreColor',false,tokVal(col)||col)" in out


def test_every_swatch_previews_through_one_door(out):
    assert "pvColour(h.target,ref);" in out                  # the ribbon's row
    assert "pvColour('text',ref);" in out                    # the mini toolbar
    assert "if(b) pvMark(b.dataset.hl);" in out              # the markers


def test_the_mini_toolbar_text_colour_is_a_door(out):
    assert "colourRow('Text colour','text','mini-txcol'," in out
    assert "door.type='button';door.className='dbtn mini-door';door.id=id;" \
        in out
    assert "cpDoorFromBar(door,target,function(menu){" in out
    # the menu lives in a tab that may be hidden, so it is lent, and goes home
    assert "deckEl.appendChild(d.menu);" in out
    assert "host._cpHome.appendChild(host)" in out


def test_a_paste_drops_links_and_a_row_keeps_them(out):
    assert "function pasteBuf(how,at,linked){" in out
    assert "delete cp.lnk;delete cp.lid;" in out
    assert "row('Paste with links',''," in out
    assert "function(){pasteBuf('auto',null,true);}," in out
    assert "function lnkPasteJoin(copies,srcs){" in out


def test_the_newest_copy_wins_and_words_keep_their_look(out):
    assert "if(clipBuf.length&&!(clipMarked&&mk)){" in out
    assert "if(sl) wordsCopied();" in out
    assert "box.appendChild(runClone(r,el));" in out
    assert ("      textPageSet(na,0,parasText(qs),"
            "parasPlain(qs,na)?'':parasHtml(qs));}") in out
