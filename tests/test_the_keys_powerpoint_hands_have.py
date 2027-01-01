"""The shortcuts PowerPoint users type.

Driven with real key events in headless Edge on the example deck:

- F2 (and Enter) on a selected text box starts typing; Tab / Shift+Tab
  walk the slide's objects.
- Ctrl+B / I / U format a selected box, not only selected words.
- Ctrl+L / E / R align and Ctrl+Shift+> / < size text, with the caret in a
  box too: F2, End, Ctrl+E, then typing carries on at the caret (the
  alignment redraws the box; keepTyping puts the caret back).
- Ctrl+M adds a slide after this one ("Slide 2 of 15").
- Ctrl+] / Ctrl+[ bring forward / send backward, as the Arrange buttons'
  tooltips say. Shift goes to the front / the back.
- Ctrl+S with the caret in a box must reach the deck's save, not the
  browser's "Save page as": the box and the table cell let Ctrl+S through
  instead of stopping every key from bubbling.
- A canvas click does not move keyboard focus by itself (every gesture
  preventDefaults its mousedown), so a click on the page hands the keys to
  the page. Otherwise Enter would press the last ribbon button again and
  Tab would walk the ribbon.

Ctrl+K stays the rail's Find from anywhere.
"""

from __future__ import annotations


def test_the_edit_keys(out):
    fn = out.split("  function pptEditKey(e){")[1].split("\n  }\n")[0]
    assert "(e.key==='F2'||e.key==='Enter')&&onCanvas&&layer" in fn
    assert "focusText(layer,selAnnot);return true;" in fn
    assert "e.key==='Tab'&&onCanvas&&layer" in fn
    assert "(e.key==='m'||e.key==='M')) return pptClick('#hm-newslide');" in fn
    assert "return pptClick(e.shiftKey?'#fmt-front':'#fmt-forward');" in fn
    assert "return pptClick(e.shiftKey?'#fmt-back':'#fmt-backward');" in fn
    assert "return pptClick('#fmt-bold');" in fn
    assert "      else if(pptEditKey(e)){e.preventDefault();}" in out


def test_the_text_keys_work_with_a_caret_in_a_box(out):
    fn = out.split("  function pptTextKey(e){")[1].split("\n  }\n")[0]
    for sel in ("#fmt-al-left", "#fmt-al-center", "#fmt-al-right",
                "#fmt-bigger", "#fmt-smaller"):
        assert sel in fn, sel
    assert out.count("if(pptTextKey(e)){e.preventDefault();"
                     "e.stopPropagation();return;}") == 2   # box and cell
    assert "keepTyping(function(){paraApply('a:'+p[0]);});" in out


def test_save_is_not_swallowed_by_the_box(out):
    # words and a table's cell (test_the_files_own_keys)
    assert out.count("if(fileKey(e)||findKey(e)) return;") == 2


def test_a_canvas_click_takes_the_keyboard(out):
    # from anything off the slide, and from a box being typed in when the
    # press is on another object, or on the box's own edge: driven in
    # test_a_press_closes_the_box_you_left_in_a_browser.py
    assert ("        if(!layer.contains(fa)\n"
            "           ||(faItem&&(!(t&&t.closest&&"
            "t.closest('.an-item')===faItem)\n"
            "             ||(ev.button===0&&boxEdgeAt(faItem,ev)))))\n"
            "          fa.blur();") in out


def test_the_help_lists_them():
    from junoview import assets
    h = assets.load("html/help.html")
    for k in ("<kbd>F2</kbd>", "<kbd>Ctrl</kbd>+<kbd>M</kbd>",
              "<kbd>Ctrl</kbd>+<kbd>]</kbd>", "<kbd>Tab</kbd>"):
        assert k in h, k
