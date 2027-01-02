"""The editor's objects: every control is reachable, says what it does, and
does what it says.

The geometry runs in test_turned_boxes_and_lines.py; this file pins the
wiring and the wording, and carries the .pptx round trips (Justify, the line
spacing and the space after a paragraph).
"""

from __future__ import annotations

import io
import re
import zipfile

import pytest

from helpers_js import build_pptx, js_engine, lift_fn
from junoview import assets


def _menu_rows(js: str, wrap: str, attr: str) -> list[str]:
    body = js.split(f"wireFloatDropdown('{wrap}',")[1].split(f"],'{attr}',")[0]
    return re.findall(r"\['([^']+)','", body)


# ---- Size & position: the angle on the row, the pane gone ---------------

def test_the_angle_and_a_lines_length_are_on_the_object_tab():
    html = assets.deck_html()
    row = html.split('id="fmt-geom-ang"')[1].split('<span class="rbn-lab">')[0]
    assert 'id="rb-rot"' in row and 'id="rb-len"' in row
    assert "<span>Angle</span>" in row and "<span>Length</span>" in row
    assert '<span class="rbn-lab">Size &amp; position</span>' in html
    # the units, said where the numbers are
    for tip in ('title="Distance from the left, in mm"',
                'title="Distance from the top, in mm"',
                'title="Width, in mm"',
                'title="Height, in mm"'):
        assert tip in html, tip
    # the pane nothing could open, and its door, are gone with their wiring
    out = assets.deck_js()
    for gone in ('id="sizepane"', "fmt-sizepos", "sz-lockar", "'#sz-'",
                 "showSizePane", "sizepane-close"):
        assert gone not in html and gone not in out, gone
    sel = assets.load("js/deck/25-selecting.js")
    assert "show('#fmt-geom-ang',isNum);" in sel
    assert "show('#fmt-geo-len',isNum&&kind==='arrow');" in sel
    arr = assets.load("js/deck/35-arranging.js")
    # typed: it turns as you type, a line by its points, and a blur keeps
    # what was typed -- once
    rot = arr.split("var rot=$('#rb-rot');")[1].split("var len=$('#rb-len');")[0]
    assert "if(pinned(a)||bothHeld(s,a)) return;" in rot
    assert "setLineAngle(a,v,lineHold(s,a));any=true;" in rot
    assert "if(any){geoWrote=true;markDirty(true);}" in rot
    assert "geoKeys(rot);" in rot
    # every line selected is made that long, but one that is held
    size = arr.split("var len=$('#rb-len');")[1].split("['w','h'")[0]
    assert "any=false; if(!(v>0)) return;" in size
    assert "if(a.k!=='arrow'||pinned(a)||bothHeld(s,a)) return;" in size
    assert "if(!setLineLength(a,v,(lineHold(s,a)||{}).n)) return;" in size
    assert "if(any){geoWrote=true;markDirty(true);}" in size


def test_lock_position_is_one_name_with_the_lock_icon():
    html = assets.deck_html()
    lock = html.split('id="fmt-lock"')[1].split("</button>")[0]
    assert '<i data-ic="lock"></i> Lock position' in lock
    assert "Lock in place" not in html
    menu = assets.load("js/deck/25b-right-click.js")
    assert ("['all','Lock fully','Clicks go through the object. Unlock it in "
            "Layers','lock']]") in menu


def test_lock_aspect_ratio_is_for_a_box_with_a_shape():
    sel = assets.load("js/deck/25-selecting.js")
    assert "var arOn=hasBox&&!(kind==='text'&&!a.fh);" in sel
    # pressed carries the state; the padlock is not swapped for an open one
    assert "bic('unlock'):bic('lock'))\n      +' Lock aspect ratio'" not in sel


# ---- Arrange, Same size, Match, Rotate ----------------------------------

def test_arrange_lines_up_spaces_out_and_stacks_under_headings():
    js = assets.load("js/deck/40-captions-and-components.js")
    rows = _menu_rows(js, "fmt-alignwrap", "al")
    assert rows == ["left", "top", "hcenter", "vmiddle", "right", "bottom",
                    "p:hcenter", "p:vmiddle", "p:both", "d:h", "d:v", "g:h",
                    "g:v", "o:row", "o:grid", "o:front", "o:forward",
                    "o:backward", "o:back"]
    for word in ("'Equal gaps left to right'", "'Bring forward'", "'Send backward'"):
        assert word in js, word
    assert "(3+ items)" not in js and "forward one'" not in js
    heads = lift_fn(assets.deck_js(), "arrangeHeadsBoot")
    assert ("[['left','Align','ar-h-align'],['d:h','Space','ar-h-space'],\n"
            "     ['o:front','Order','ar-h-order']]") in heads
    assert "arrangeHeadsBoot();" in assets.load("js/deck/99-boot.js")
    # a heading stands down with its rows, and says what one object lines
    # up with
    sync = lift_fn(assets.deck_js(), "arrangeMenuSync")
    assert "var say=n===1?'Align to the '+alignTo():'Align';" in sync
    to = lift_fn(assets.deck_js(), "alignTo")
    assert "?'margins':'page';" in to and "return 'screen';" in to
    assert "if(h.hidden!==!any) h.hidden=!any;" in sync
    assert "if(one&&n<1) hide=true;" in sync


def test_every_size_match_is_in_same_size():
    js = assets.load("js/deck/40-captions-and-components.js")
    assert _menu_rows(js, "fmt-samewrap", "same") == [
        "w", "h", "both", "last", "first", "largest", "smallest"]
    for word in ("'Match width and height to the biggest'",
                 "'Same size as the last selected'",
                 "'Same size as the first selected'"):
        assert word in js, word
    assert "Match LAST" not in js and "Match both to" not in js


def test_match_holds_every_make_these_match_verb():
    fn = lift_fn(assets.deck_js(), "matchMenuAt")
    # the wording for the two directions, then the rest
    for row in ("row('Copy this look to the next object',",
                "row('Copy the next object’s look to this',",
                "row('Multi-select',",
                "menuHead(m,'what is matched');",
                "row('Make every '+kind+' match this',",
                "row('Arrange these like a group you click',",
                "row('Select objects like this on this slide',"):
        assert row in fn, row
    # laying several out like a group needs several
    assert "    if(several)\n      row('Arrange these" in fn
    out = assets.deck_js()
    assert "Copy look to" not in out and "Take look from" not in out
    assert "'Lay out like'" not in out
    # the one Apply dialog has one name
    assert "Apply this look to other objects" not in out
    assert out.count("match this'") >= 3
    assert "' Apply this look to';" not in out


def test_rotate_says_flip_as_the_toasts_do_and_turns_a_line():
    js = assets.load("js/deck/40-captions-and-components.js")
    rot = js.split("wireFloatDropdown('fmt-rotwrap',")[1].split("],'rot',")[0]
    assert "['f:h','Flip left to right']" in rot
    assert "['f:v','Flip top to bottom']" in rot
    html = assets.deck_html()
    assert 'title="Flip or straighten the object"' \
        in html
    # what cannot be mirrored has no flip rows, and what is not turned has
    # nothing to straighten
    sync = lift_fn(assets.deck_js(), "rotMenuSync")
    assert "$$('[data-rot^=\"f:\"]',m)" in sync
    assert "hidden=!can" in sync and "hidden=!turned" in sync
    assert "if(typeof rotMenuSync==='function') rotMenuSync();" in \
        assets.load("js/deck/25-selecting.js")


# ---- words, sized and aligned --------------------------------------------

def test_justify_is_a_button_a_key_and_survives_a_pptx():
    html = assets.deck_html()
    # left, centre and right on the row; Justify in the Paragraph panel
    run = html.split('id="tx-run-align"')[1].split("</span>")[0]
    assert run.index('id="fmt-al-left"') < run.index('id="fmt-al-right"')
    assert 'id="fmt-al-justify"' not in run
    para = html.split('id="fmt-para-al"')[1].split("</div>")[0]
    assert '<i data-ic="alignjustify"></i> Justify' in para
    fmt = assets.load("js/deck/30-format-bar.js")
    assert "['justify','Justify']];" in fmt
    keys = assets.load("js/deck/55-sections-and-strip.js")
    assert ("if(!e.shiftKey&&(k==='j'||k==='J')) "
            "return pptClick('#fmt-al-justify');") in keys
    imp = assets.load("js/deck/62-pptx-import.js")
    assert ("if(it.align==='center'||it.align==='right'||it.align==='justify')"
            ) in imp
    from junoview.branding import _ICON_PATHS
    assert "alignjustify" in _ICON_PATHS


@pytest.mark.skipif(js_engine() is None, reason="no JS engine")
def test_spacing_and_justify_travel_through_a_pptx_both_ways():
    from junoview.notebook.pptx_read import read_pptx
    spec = {"title": "t", "widthMm": 254, "heightMm": 190.5, "slides": [
        {"items": [{"t": "text", "x": 10, "y": 10, "w": 80, "h": 30,
                    "text": "one\ntwo", "sizePct": 4, "align": "justify",
                    "lh": 1.5, "aftEm": 0.5,
                    "paras": [{"runs": [{"t": "one"}], "spcEm": 0},
                              {"runs": [{"t": "two"}], "spcEm": 0.75}]}]}]}
    data, _ = build_pptx(spec)
    xml = zipfile.ZipFile(io.BytesIO(data)).read(
        "ppt/slides/slide1.xml").decode("utf-8")
    assert 'algn="just"' in xml
    # 1.5 lines of CSS is 125% of PowerPoint's single (1.2 lines)
    assert '<a:lnSpc><a:spcPct val="125000"/></a:lnSpc>' in xml
    # 4% of 540 pt is 21.6 pt: half of it after, three quarters before
    assert '<a:spcAft><a:spcPts val="1080"/></a:spcAft>' in xml
    assert '<a:spcBef><a:spcPts val="1620"/></a:spcBef>' in xml
    # in a:pPr's order: lnSpc, spcBef, spcAft, then the bullet
    p2 = xml.split("<a:pPr")[2]
    assert p2.index("lnSpc") < p2.index("spcBef") < p2.index("spcAft") \
        < p2.index("buNone")
    item = read_pptx(data, "spc.pptx")["spec"]["slides"][0]["items"][0]
    assert item["align"] == "justify"
    assert item["lnPct"] == 125
    assert item["aftEm"] == pytest.approx(0.5, abs=0.01)
    assert item["befEm"] == pytest.approx(0.75, abs=0.01)
    imp = assets.load("js/deck/62-pptx-import.js")
    # the gap is said even when it is none (a.pspace 0), and single spacing is
    # PowerPoint's 1.2 of the type, said on every box
    assert "a.pspace=(+it.befEm>0)?Math.round(+it.befEm*100)/100:0;" in imp
    assert "if(+it.aftEm>0) a.paft=Math.round(+it.aftEm*100)/100;" in imp
    assert ("Math.round((+it.lnPct>0?+it.lnPct:100)/100*lhb*100)/100));"
            in imp)
    assert "var PPT_LH=1.2;" in imp


def test_spacing_is_typed_as_well_as_picked():
    fn = lift_fn(assets.deck_js(), "buildSpacingRows")
    assert "optNum(mr,'Multiple','',a&&a.lh?a.lh:'',0.5,3,0.05," in fn
    assert "optNum(br,'Before','pt',a.pspace?ptOf(a.pspace):0,0,400,1," in fn
    assert "optNum(br,'After','pt',a.paft?ptOf(a.paft):0,0,400,1," in fn
    # the presets are named in points at this box's size
    assert "optChip(prow,pt?(pt+' pt'):'None'," in fn
    # and a field is never rebuilt under the caret
    assert "if(fo&&fo.tagName==='INPUT'&&menu.contains(fo)) return;" in fn
    # the space after is drawn, and added to the next one's before
    draw = assets.load("js/deck/20-notes-and-tables.js")
    assert "if(a.paft) d2.style.setProperty('--an-paft',a.paft+'em');" in draw
    css = assets.load("css/deck.css")
    assert ".an-p{padding-bottom:var(--an-paft,0px);}" in css
    from junoview.notebook.deck_schema import ANNOT_COMMON
    for key in ("lh", "pspace", "paft"):
        assert key in ANNOT_COMMON, key


def test_the_size_box_speaks_this_pages_points_both_ways():
    sel = assets.load("js/deck/25-selecting.js")
    # to a tenth, because A- and A+ reach 2.5 and 1.8
    assert "szIn.value=ptShow(sizePt(a.size||(isTbl?2.2:2.6)));" in sel
    fmt = assets.load("js/deck/30-format-bar.js")
    # (only what has words of its own to size takes it)
    assert "if(wordsTake(a,'size')) a.size=sizeClamp(ptSize(pt));" in fmt
    # a floor in points on any page, not 1.2% of its height (29 pt on A1); the
    # smallest step, not 6 pt
    assert "function sizeMin(pg){return ptSize(0.2,pg);}" in fmt
    assert "b.title=d.label+': '+Math.round(sizePt(d.size))+' pt, '" in fmt
    strip = assets.load("js/deck/55-sections-and-strip.js")
    assert "Math.round(sizePt(r[2].size))+' pt)'" in strip


def test_opacity_and_a_weight_of_your_own_are_typed():
    html = assets.deck_html()
    assert ('<input class="fmt-opval" id="fmt-opval" type="number"\n'
            '                  min="0" max="100" step="1"') in html
    fmt = assets.load("js/deck/30-format-bar.js")
    assert "var opNumEl=$('#fmt-opval');" in fmt
    boot = lift_fn(assets.deck_js(), "weightBoot")
    # - and + are buttons, half a point a step; the browser's own stepper
    # started from the box's minimum, 0.1, so 4 went to 4.1, then 4.35
    assert "optNum(row,'Custom weight','pt','',0.25,72,'any','',set," in boot
    # (what has a line whose weight can be set, and nothing else)
    assert ("function set(pt){fmtApplyTo('#fmt-swwrap',function(a){\n"
            "      shpLineSet(a,'sw',ptToSw(pt));});}") in boot
    assert "var n=swStep(parseFloat(inp.value)||1,p[1]);" in boot
    assert "Math.floor(pt*2+1e-6)/2+0.5" in lift_fn(
        assets.deck_js(), "swStep")
    assert "weightBoot();" in assets.load("js/deck/99-boot.js")


def test_the_mini_toolbar_formats_words_and_wears_words():
    mini = assets.load("js/deck/32-mini-toolbar.js")
    bt = mini.split("var MINI_BTNS=[")[1].split("];")[0]
    # A- and A+ sized the whole box under a bar that formats the words
    assert "#fmt-smaller" not in bt and "#fmt-bigger" not in bt
    hl = assets.load("js/deck/20-notes-and-tables.js")
    assert "no.innerHTML=bic('none')+(compact?' None':' No highlight');" in hl


# ---- the words the review asked for ---------------------------------------

def test_the_review_wording():
    out = assets.deck_js()
    html = assets.deck_html()
    sel = (assets.load("js/deck/25-selecting.js")
           + assets.load("js/deck/25b-right-click.js"))
    for say in ("'Icon colour ▾'", "'Change the colour of the icon'",
                "row('Unlink',",
                # Unlink takes the clone's links too
                "'Make this an ordinary object again'",
                "'Saved. There are no other clones yet'",
                "' other clone'+(k===1?'':'s')+' updated'",
                "row(c.one.link?'Change the web link':'Add a web link',",
                "row('Use this look for new boxes',",
                "row('Slide master',",
                "row('Copy this look to the next object',",
                "row('Copy the next object\\u2019s look to this',",
                "row('Arrange these like a group you click',"):
        assert say in sel, say
    for gone in ("'component'", "Detach this one", "' instance'",
                 "'where it goes'", "make default / style for"):
        assert gone not in sel, gone
    # an icon's colour is its lines' -- asked before a shape's border
    assert sel.index(":isIcon?'Icon colour ▾'") \
        < sel.index(":kind==='rect'?'Border colour ▾'")
    # no trailing ellipsis on a label in these menus
    for gone in ("Other…", "Make clones of '\n          +(cSel.length===1?'this'"
                 ":('these '+cSel.length))+'\\u2026'"):
        assert gone not in out, gone
    assert '<option value="__custom">Other font</option>' in out
    fmt = assets.load("js/deck/30-format-bar.js")
    assert "optChip(ind,'Decrease',false," in fmt
    assert "'Move every line out'" in fmt
    assert "lvl.textContent=steps?(steps+' step'+(steps===1?'':'s')):'None';" \
        in fmt
    assert '<div class="hd-lab">Vertical alignment</div>' in html
    assert '<div class="hd-lab">where the words sit</div>' not in html
    assert "label:'Handwritten'" in assets.load("js/deck/15-annotations.js")
    for tip in ('title="Previous row" aria-label="Previous row"',
                'title="Show every shape"', 'title="Show every icon"'):
        assert tip in html, tip
    # no task number in anything a person reads in these parts
    for part in ("25-selecting.js", "30-format-bar.js", "35-arranging.js",
                 "32-mini-toolbar.js"):
        src = assets.load("js/deck/" + part)
        code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
        for lit in re.findall(r"'(?:[^'\\\n]|\\.)*'", code):
            assert not re.search(r"\bT\d{3}\b", lit), (part, lit)


def test_the_editor_speaks_in_the_sans():
    css = assets.load("css/deck.css")
    toast = css.split(".deck-toast{")[1].split("}")[0]
    assert "font-family:var(--sans);" in toast and "--mono" not in toast
    shelf = css.split(".rbn-shelf-name{")[1].split("}")[0]
    assert "var(--sans)" in shelf and "uppercase" not in shelf
