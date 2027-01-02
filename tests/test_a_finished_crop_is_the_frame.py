"""A finished crop becomes the frame.

A trim used to be a mask (a.crop's insets, a clip-path) over a frame that
never changed size, so the outline, handles, snapping and anything attached
treated the picture as uncropped.

A picture's trim is now edited on the whole picture. When the trim ends
(Esc, the Crop button again, selecting something else or arming a tool) the
frame becomes the part kept and the picture wears that part as its window
(a.win), as PowerPoint's frame does and as the .pptx export writes srcRect.
Trimming again puts the whole picture back round the frame, with the old trim
as insets. Leaving without a change restores exactly what was there.
"""

from __future__ import annotations

from junoview import assets


def test_the_trim_ends_in_a_window(out):
    # the bake keeps the part seen as the picture was fitted (fit)
    assert "  function cropBake(a,nat,ar,fit){" in out
    assert "  function cropUnbake(a){" in out
    fin = out.split("  function cropFinish(){")[1].split("\n  }\n")[0]
    bake = fin.split("if(cropBake(a,c.nat,c.ar,c.fit)){")[1].split(
        "\n    }\n")[0]
    assert "markDirty();" in bake
    # its caption goes along with the frame
    assert "capFollowResize(c.cap.a,c.cap.o,c.cap.fig,a);" in bake
    # nothing trimmed: exactly what was there, no rounding, no undo entry
    assert "if(JSON.stringify(a.crop||null)===c.trim){" in fin


def test_every_way_out_of_trim_mode_finishes_it(out):
    # Esc and the Crop button go through setCropMode
    assert "    if(ended) cropFinish();" in out
    # selecting something else, and arming a tool
    assert "      cropModeOff();\n" in out
    assert "cropModeOff();                     /* the frame takes the trim */" \
        in out
    # the old silent drops are gone
    assert "if(cropMode&&idx!==selAnnot) cropMode=false;" not in out
    assert "if(t!=='select') cropMode=false;" not in out


def test_the_crop_menu_is_the_same_trim(out):
    assert ("      if(!cropMode&&typeof selAnnot==='number'&&!cropDrawn())\n"
            "        setCropMode(true);") in out
    # Reset clears the window too
    assert "        if(a.k==='image') cropUnbake(a);" in out


def test_a_window_clips_inside_the_frame_not_the_frame(out):
    assert "var iw=document.createElement('div');iw.className='an-imgwin';" in out
    css = assets.deck_css()
    assert ".an-imgwin{position:absolute;inset:0;overflow:hidden;" in css
    # the item itself does not clip, or it would cut off its own handles
    assert ".an-image.an-win{overflow:hidden;}" not in css
    # the whole picture, faint, while trimming
    assert ".an-crop-ghost{" in css


def test_the_thumbnail_and_a_callout_follow_the_window(out):
    assert "bx.classList.add('is-win');" in out
    assert "    if(sw0) cwin={x:(sw0.x||0)+cwin.x*sw0.w/100," in out
