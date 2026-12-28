"""Figures are drawn at the quality you choose.

- View > Images (beside the figures' Size) has one worded button,
  Quality: Medium by default, with a menu of Low / Medium / High. High is
  warned about in the menu, on the button and in a toast.
- Each figure's bar has Quality, a menu of as-Filters-says, Low, Medium
  and Always high quality, kept per figure.
- A figure's size is read from its first bytes (run here on a real PNG
  and JPEG header), and only one wider than the limit is made smaller,
  off the page, in a worker.
- The original stays with the figure, and everything that carries a
  figure away (a slide, a kept copy, the clipboard, full screen) takes
  the original.
"""

from __future__ import annotations

import base64
import struct

import pytest

from helpers_js import lift_fn, run_fn
from junoview import assets


def _app() -> str:
    return assets.app_js()


def test_view_has_images_with_one_worded_button():
    page = assets.page_template()
    grp = page.split('id="ab-images"', 1)[1].split("</span></span>", 1)[0]
    assert 'id="ab-images" data-abtab="view"' in page
    assert ('<i data-ic="image"></i><span class="btxt">Quality: Medium'
            '</span>') in grp
    assert 'aria-haspopup="menu"' in grp
    assert '<span class="abgrp-lab">Images</span>' in page
    # it sits in View, after the figures' Size
    assert page.index('id="ab-size"') < page.index('id="ab-images"')


def test_medium_is_the_default_and_the_limits_are_widths():
    src = _app()
    assert "var JVQ_CAP={low:820,medium:1800,high:Infinity};" in src
    lvl = lift_fn(src, "jvqLevel")
    assert "return (JVQ_CAP[v]||v==='off')?v:'medium';" in lvl
    # Low is as wide as the reader's widest figure frame (820 px in a 920
    # column), so drawing it smaller never changes the page's layout
    css = assets.load("css/core.css")
    assert ".figframe img{max-width:100%;height:auto;" in css


def test_high_is_warned_about_three_ways():
    src = _app()
    menu = lift_fn(src, "jvqLevelMenu")
    assert "warn:true" in menu
    assert "Full saved size: slower, and uses more memory" in menu
    assert "docToast('Images at full resolution" in lift_fn(src,
                                                           "jvqSetLevel")
    assert "b.classList.toggle('jvq-high',v==='high');" in lift_fn(
        src, "jvqPaintBtn")
    css = assets.app_css()
    assert "#img-quality.jvq-high{color:var(--amber);" in css
    assert ".jvq-sub.jvq-warn{color:var(--amber);}" in css


def test_each_figure_has_its_own_quality_on_its_bar():
    src = _app()
    cards = lift_fn(src, "wireCardButtons")
    assert "bq.className='fz-btn fz-q';" in cards
    assert "bq.innerHTML=bic('image')+' Quality';" in cards
    # only where there is a picture it can make smaller
    assert "if($('.fz-q',z)||!jvqImgOf(z.parentNode)) return;" in cards
    assert "['.cb-fig .figzoom .fz-q',function(e,b){" in src
    fig = lift_fn(src, "jvqFigMenu")
    for need in ("'As set for all figures ('", "label:'Low'",
                 "label:'Medium'",
                 "label:'Always high quality'"):
        assert need in fig, need
    # kept per figure: its notebook and its output
    key = lift_fn(src, "jvqFigKey")
    assert "fr.dataset.jvout" in key and "sh.path" in key
    want = lift_fn(src, "jvqWant")
    assert "if(JVQ_CAP[own]) return own;" in want
    # a large notebook's figures are Low, unless one says otherwise
    assert "return jvqInLarge(img)?'low':lv;" in want


def _png(w: int, h: int) -> str:
    raw = (b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR"
           + struct.pack(">II", w, h) + b"\x08\x06\x00\x00\x00" + b"\0" * 40)
    return "data:image/png;base64," + base64.b64encode(raw).decode()


def _jpeg(w: int, h: int) -> str:
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\0" + b"\0" * 9
    sof = (b"\xff\xc0" + struct.pack(">H", 17) + b"\x08"
           + struct.pack(">HH", h, w) + b"\x03" + b"\0" * 9)
    raw = b"\xff\xd8" + app0 + sof + b"\0" * 32
    return "data:image/jpeg;base64," + base64.b64encode(raw).decode()


def test_a_figures_size_is_read_from_its_first_bytes():
    got = run_fn(_app(), "jvqDims", [[_png(3000, 1800)], [_png(640, 480)],
                                     [_jpeg(2400, 1600)],
                                     ["data:image/png;base64,AAAA"]])
    if got is None:
        pytest.skip("JavaScript engine unavailable")
    assert got == [[3000, 1800], [640, 480], [2400, 1600], None]


def test_only_a_figure_wider_than_the_limit_is_made_smaller():
    ap = lift_fn(_app(), "jvqApply")
    assert "if(!(dim[0]>cap)){jvqRestore(img);return;}" in ap
    assert "var w=cap,h=Math.max(1,Math.round(dim[1]*cap/dim[0]));" in ap
    # the original is kept with the figure before its picture changes
    assert ("if(!img.hasAttribute('data-jvsrc')) "
            "img.setAttribute('data-jvsrc',orig);") in ap
    # a choice made again meanwhile wins
    assert "if(img.__jvqWant!==want) return;" in ap


def test_the_smaller_copy_is_made_off_the_page():
    src = _app()
    assert "createImageBitmap(b,{resizeWidth:d.w," in src
    assert "new OffscreenCanvas(d.w,d.h)" in src
    assert "new FileReaderSync().readAsDataURL(b)" in src
    rs = lift_fn(src, "jvqResize")
    assert "new Worker(URL.createObjectURL(" in rs
    # where the browser cannot, the original simply stays
    assert "typeof OffscreenCanvas==='undefined'" in rs
    assert "jvqBroken=true" in rs
    # figures are made smaller as they come near the screen, not all at once
    assert "{rootMargin:'2000px 0px'}" in src
    assert "jvqWatch(cards||[shell]);" in lift_fn(src, "wireCardButtons")


def test_what_carries_a_figure_away_takes_the_original():
    src = _app()
    orig = lift_fn(src, "jvqOriginals")
    assert "img.setAttribute('src',img.getAttribute('data-jvsrc'));" in orig
    assert "APP.jvqOriginals=jvqOriginals;" in src
    # full screen
    assert "var cl=jvqOriginals(src.cloneNode(true));" in lift_fn(
        src, "openFigMax")
    # the clipboard
    assert "img.getAttribute('data-jvsrc')\n        ||img.getAttribute('src')" \
        in lift_fn(src, "cellCopyPayload")
    # slides and kept copies: every clone the editor makes goes through
    # stripIds (cloneBody, the collections' capture)
    deck = assets.deck_js()
    strip = lift_fn(deck, "stripIds")
    assert "if(APP.jvqOriginals) APP.jvqOriginals(node);" in strip
    body = lift_fn(deck, "cloneBody")
    assert body.count("stripIds(") >= 3 and "cloneNode(true))" in body


def test_the_menu_is_a_keyboard_menu():
    src = _app()
    menu = lift_fn(src, "jvqMenu")
    assert "m.setAttribute('role','menu');" in menu
    # a choice is a radio; a row that opens a window is not one
    assert "b.setAttribute('role',r.door?'menuitem':'menuitemradio');" in menu
    assert "b.setAttribute('aria-checked',r.on?'true':'false');" in menu
    assert "btn.setAttribute('aria-expanded','true');" in menu
    assert "if(e.key==='Escape'){" in src
    assert "if(e.key!=='ArrowDown'&&e.key!=='ArrowUp') return;" in src
