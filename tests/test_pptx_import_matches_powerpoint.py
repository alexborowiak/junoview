"""A templated lecture deck comes across as PowerPoint draws it.

Imported through the convert path and compared with PowerPoint's own
export slide by slide, these must be kept:

- the layout's furniture (the band across the top and the logo): a
  master's and a layout's own shapes are read, and a filled rectangle with
  no words is not dropped as empty;
- the white of a title on that band (bg1 is not "the page's ink");
- a run's own black inside a red-headed box (runs with no colour do not
  inherit the box's first run's colour);
- no frame and pale fill, which the editor puts on a new text box, on
  imported ones over the pictures under them;
- a picture's crop (PowerPoint's box is the part you see, a window onto
  the picture);
- a table's style (Medium Style 2: the accent header, white bold words,
  banded rows, white rules);
- PowerPoint's insets, single line spacing (1.2 of the type), tab stops,
  its master's space before each paragraph, AutoFit's saved line
  reduction, per-level margins, per-run sizes and blank lines;
- arrowheads at PowerPoint's own multiple of the line's width.

Each is pinned here on a small deck built like the fixture, through the
reader and the deck's own specToPres.
"""

from __future__ import annotations

import io
import zipfile
from xml.etree import ElementTree as ET

import pytest

import pptx_fixture as fx
from junoview import assets
from junoview.notebook.pptx_read import _mod_color, read_pptx
from test_pptx_import import _to_pres

THEME = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
    ' name="Office"><a:themeElements><a:clrScheme name="Office">'
    '<a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>'
    '<a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>'
    '<a:dk2><a:srgbClr val="1F497D"/></a:dk2>'
    '<a:lt2><a:srgbClr val="EEECE1"/></a:lt2>'
    '<a:accent1><a:srgbClr val="4F81BD"/></a:accent1>'
    '<a:accent2><a:srgbClr val="C0504D"/></a:accent2>'
    '<a:accent3><a:srgbClr val="9BBB59"/></a:accent3>'
    '<a:accent4><a:srgbClr val="8064A2"/></a:accent4>'
    '<a:accent5><a:srgbClr val="4BACC6"/></a:accent5>'
    '<a:accent6><a:srgbClr val="F79646"/></a:accent6>'
    '<a:hlink><a:srgbClr val="0000FF"/></a:hlink>'
    '<a:folHlink><a:srgbClr val="800080"/></a:folHlink></a:clrScheme>'
    '<a:fontScheme name="Office"><a:majorFont><a:latin typeface="Calibri"/>'
    '</a:majorFont><a:minorFont><a:latin typeface="Calibri"/></a:minorFont>'
    '</a:fontScheme><a:fmtScheme name="Office"><a:fillStyleLst/>'
    '<a:lnStyleLst><a:ln w="9525"/><a:ln w="25400"/><a:ln w="38100"/>'
    '</a:lnStyleLst></a:fmtScheme></a:themeElements></a:theme>')

MASTER = (
    f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    f'<p:sldMaster {fx.NS}><p:cSld><p:spTree>'
    '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/>'
    '</p:nvGrpSpPr><p:grpSpPr/>'
    '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title Placeholder 1"/><p:cNvSpPr/>'
    '<p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr><p:spPr><a:xfrm>'
    '<a:off x="609600" y="44624"/><a:ext cx="8366760" cy="864096"/></a:xfrm>'
    '</p:spPr><p:txBody><a:bodyPr anchor="ctr"/><a:lstStyle/><a:p/></p:txBody>'
    '</p:sp>'
    '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Text Placeholder 2"/><p:cNvSpPr/>'
    '<p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr><a:xfrm>'
    '<a:off x="609600" y="1268760"/><a:ext cx="10972800" cy="4857403"/>'
    '</a:xfrm></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody>'
    '</p:sp></p:spTree></p:cSld>'
    '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" '
    'accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" '
    'accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
    '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/>'
    '</p:sldLayoutIdLst><p:txStyles>'
    '<p:titleStyle><a:lvl1pPr algn="l"><a:buNone/><a:defRPr sz="2800" b="1">'
    '<a:solidFill><a:schemeClr val="bg1"/></a:solidFill>'
    '<a:latin typeface="Arial"/></a:defRPr></a:lvl1pPr></p:titleStyle>'
    '<p:bodyStyle><a:lvl1pPr marL="342900" indent="-342900">'
    '<a:spcBef><a:spcPct val="20000"/></a:spcBef><a:buChar char="&#8226;"/>'
    '<a:defRPr sz="2800"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill>'
    '<a:latin typeface="Arial"/></a:defRPr></a:lvl1pPr>'
    '<a:lvl2pPr marL="742950" indent="-285750">'
    '<a:spcBef><a:spcPct val="20000"/></a:spcBef><a:buChar char="&#8211;"/>'
    '<a:defRPr sz="2400"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill>'
    '<a:latin typeface="Arial"/></a:defRPr></a:lvl2pPr></p:bodyStyle>'
    '<p:otherStyle><a:lvl1pPr><a:defRPr sz="1800"><a:solidFill>'
    '<a:schemeClr val="tx1"/></a:solidFill><a:latin typeface="+mn-lt"/>'
    '</a:defRPr></a:lvl1pPr></p:otherStyle></p:txStyles></p:sldMaster>')

BAND = ('<p:sp><p:nvSpPr><p:cNvPr id="7" name="Rectangle 6"/><p:cNvSpPr/>'
        '<p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="0" y="0"/>'
        '<a:ext cx="12192000" cy="908720"/></a:xfrm><a:prstGeom prst="rect">'
        '<a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="0096D7"/>'
        '</a:solidFill><a:ln><a:noFill/></a:ln></p:spPr><p:txBody>'
        '<a:bodyPr anchor="ctr"/><a:lstStyle/><a:p><a:endParaRPr sz="1800"/>'
        '</a:p></p:txBody></p:sp>')
LOGO = ('<p:pic><p:nvPicPr><p:cNvPr id="4" name="Picture 3" descr="Logo"/>'
        '<p:cNvPicPr/><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId2"/>'
        '<a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm>'
        '<a:off x="9753600" y="152400"/><a:ext cx="2275000" cy="647700"/>'
        '</a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
        '</p:pic>')
LAYOUT = (
    f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    f'<p:sldLayout {fx.NS} type="obj"><p:cSld name="Title and Content">'
    '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/>'
    '<p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>' + BAND + LOGO
    + '</p:spTree></p:cSld></p:sldLayout>')


def _ph(sid, name, typ, x, y, w, h, body, bodypr="<a:bodyPr/>"):
    ph = f'<p:ph type="{typ}"/>' if typ == "title" else '<p:ph idx="1"/>'
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvSpPr/>'
            f'<p:nvPr>{ph}</p:nvPr></p:nvSpPr><p:spPr><a:xfrm>'
            f'<a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
            f'</p:spPr><p:txBody>{bodypr}<a:lstStyle/>{body}</p:txBody></p:sp>')


def _r(t, extra="", fill=""):
    f = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else ""
    return f'<a:r><a:rPr lang="en-GB"{extra}>{f}</a:rPr><a:t>{t}</a:t></a:r>'


TABLE = (
    '<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="9" name="Table 3"/>'
    '<p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr><p:xfrm>'
    '<a:off x="2132421" y="2311124"/><a:ext cx="5639095" cy="1600200"/>'
    '</p:xfrm><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org'
    '/drawingml/2006/table"><a:tbl><a:tblPr firstRow="1" bandRow="1">'
    '<a:tableStyleId>{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}</a:tableStyleId>'
    '</a:tblPr><a:tblGrid><a:gridCol w="3830844"/><a:gridCol w="1808251"/>'
    '</a:tblGrid>'
    + "".join('<a:tr h="370840">' + "".join(
        '<a:tc><a:txBody><a:bodyPr/><a:lstStyle/><a:p>'
        + _r(c, ' sz="2400"')
        + '</a:p></a:txBody><a:tcPr/></a:tc>' for c in row) + '</a:tr>'
        for row in (("Meaning", "Symbol"), ("a equal to b", "a == b"),
                    ("a less than b", "a &lt; b")))
    + '</a:tbl></a:graphicData></a:graphic></p:graphicFrame>')

TABLE_STYLES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<a:tblStyleLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/'
    'main" def="{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}"><a:tblStyle styleId='
    '"{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}" styleName="Medium Style 2 - '
    'Accent 1"><a:wholeTbl><a:tcTxStyle><a:fontRef idx="minor">'
    '<a:prstClr val="black"/></a:fontRef><a:schemeClr val="dk1"/>'
    '</a:tcTxStyle><a:tcStyle><a:tcBdr><a:insideH><a:ln w="12700">'
    '<a:solidFill><a:schemeClr val="lt1"/></a:solidFill></a:ln></a:insideH>'
    '</a:tcBdr><a:fill><a:solidFill><a:schemeClr val="accent1"><a:tint '
    'val="20000"/></a:schemeClr></a:solidFill></a:fill></a:tcStyle>'
    '</a:wholeTbl><a:band1H><a:tcStyle><a:tcBdr/><a:fill><a:solidFill>'
    '<a:schemeClr val="accent1"><a:tint val="40000"/></a:schemeClr>'
    '</a:solidFill></a:fill></a:tcStyle></a:band1H><a:firstRow><a:tcTxStyle '
    'b="on"><a:fontRef idx="minor"><a:prstClr val="black"/></a:fontRef>'
    '<a:schemeClr val="lt1"/></a:tcTxStyle><a:tcStyle><a:tcBdr/><a:fill>'
    '<a:solidFill><a:schemeClr val="accent1"/></a:solidFill></a:fill>'
    '</a:tcStyle></a:firstRow></a:tblStyle></a:tblStyleLst>')

SLIDE = (
    f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    f'<p:sld {fx.NS}><p:cSld><p:spTree>'
    '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/>'
    '</p:nvGrpSpPr><p:grpSpPr/>'
    + _ph(2, "Title 1", "title", 609600, 44624, 8366760, 864096,
          f'<a:p>{_r("Error messages")}</a:p>')
    + _ph(3, "Content 2", "body", 808074, 1271336, 10575851, 4393456,
          '<a:p>' + _r("SyntaxError", ' b="1"', "FF0000") + '</a:p>'
          f'<a:p><a:pPr lvl="1"/>{_r("A wayward bracket.")}</a:p>'
          '<a:p><a:endParaRPr sz="2800"/></a:p>'
          f'<a:p><a:pPr><a:spcAft><a:spcPts val="1200"/></a:spcAft></a:pPr>'
          f'{_r("Last one")}<a:br/></a:p>',
          '<a:bodyPr><a:normAutofit fontScale="77500" lnSpcReduction='
          '"20000"/></a:bodyPr>')
    + '<p:sp><p:nvSpPr><p:cNvPr id="5" name="TextBox 4"/><p:cNvSpPr '
      'txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="8255000" '
      'y="6488000"/><a:ext cx="3937000" cy="369332"/></a:xfrm><a:prstGeom '
      'prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr '
      'wrap="none" lIns="45720"/><a:lstStyle/><a:p>'
    + _r("Condition 1 ", ' sz="1800"') + _r("AND", ' sz="2400" b="1"')
    + '</a:p></p:txBody></p:sp>'
    + '<p:pic><p:nvPicPr><p:cNvPr id="6" name="Picture 5"/><p:cNvPicPr/>'
      '<p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId2"/>'
      '<a:srcRect r="27368"/><a:stretch><a:fillRect/></a:stretch>'
      '</p:blipFill><p:spPr><a:xfrm><a:off x="690473" y="1313548"/>'
      '<a:ext cx="3849629" cy="1766727"/></a:xfrm><a:prstGeom prst="rect">'
      '<a:avLst/></a:prstGeom></p:spPr></p:pic>'
    + '<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="8" name="Arrow 7"/><p:cNvCxnSpPr/>'
      '<p:nvPr/></p:nvCxnSpPr><p:spPr><a:xfrm><a:off x="4818580" '
      'y="2858512"/><a:ext cx="0" cy="1343618"/></a:xfrm><a:prstGeom '
      'prst="straightConnector1"><a:avLst/></a:prstGeom><a:ln w="31750">'
      '<a:solidFill><a:srgbClr val="000000"/></a:solidFill><a:tailEnd '
      'type="triangle"/></a:ln></p:spPr></p:cxnSp>'
    + TABLE
    + '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
    '</p:sld>')


def _deck() -> bytes:
    parts = {
        "[Content_Types].xml": fx.CONTENT_TYPES,
        "_rels/.rels": fx._rels([("rId1", "officeDocument",
                                  "ppt/presentation.xml")]),
        "ppt/presentation.xml": fx.PRESENTATION.replace(
            '<p:sldId id="257" r:id="rId3"/>', ''),
        "ppt/_rels/presentation.xml.rels": fx._rels([
            ("rId1", "slideMaster", "slideMasters/slideMaster1.xml"),
            ("rId2", "slide", "slides/slide1.xml")]),
        "ppt/tableStyles.xml": TABLE_STYLES,
        "ppt/theme/theme1.xml": THEME,
        "ppt/slideMasters/slideMaster1.xml": MASTER,
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": fx._rels([
            ("rId1", "slideLayout", "../slideLayouts/slideLayout1.xml"),
            ("rId2", "theme", "../theme/theme1.xml")]),
        "ppt/slideLayouts/slideLayout1.xml": LAYOUT,
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels": fx._rels([
            ("rId1", "slideMaster", "../slideMasters/slideMaster1.xml"),
            ("rId2", "image", "../media/image1.png")]),
        "ppt/slides/slide1.xml": SLIDE,
        "ppt/slides/_rels/slide1.xml.rels": fx._rels([
            ("rId1", "slideLayout", "../slideLayouts/slideLayout1.xml"),
            ("rId2", "image", "../media/image1.png")]),
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, xml in parts.items():
            z.writestr(name, xml.encode("utf-8"))
        z.writestr("ppt/media/image1.png", fx.png())
    return buf.getvalue()


@pytest.fixture(scope="module")
def got() -> dict:
    return read_pptx(_deck(), "week7.pptx")


@pytest.fixture(scope="module")
def pr(got) -> dict:
    return _to_pres(got["spec"], "week7.pptx")["pr"]


def _item(got, name):
    return next(i for i in got["spec"]["slides"][0]["items"]
                if i.get("name") == name)


def _annot(pr, name):
    return next(a for a in pr["slides"][0]["annots"] if a.get("name") == name)


def test_nothing_is_reported_lost(got):
    assert got["lost"] == []


def test_the_layout_s_band_and_logo_are_its_master(got, pr):
    m = got["spec"]["masters"]
    assert [i.get("name") for i in m[0]["items"]] == ["Rectangle 6",
                                                       "Picture 3"]
    band = m[0]["items"][0]
    assert band["t"] == "rect" and band["fill"] == "#0096d7"
    assert (band["x"], band["y"], band["w"]) == (0.0, 0.0, 100.0)
    assert got["spec"]["slides"][0]["master"] == 0
    # the deck: a master wearing a component at its full-page place
    assert pr["slides"][0]["mast"] == "m1"
    mast = pr["masters"]["m1"]
    assert mast == {"name": "Title and Content", "cmp": "pm1", "pos": "c"}
    cmp = pr["components"]["pm1"]
    assert (cmp["w"], cmp["h"]) == (100, 100)
    assert [it["k"] for it in cmp["items"]] == ["rect", "image"]
    assert cmp["items"][0]["rel"] == {"x": 0, "y": 0, "w": 1,
                                      "h": pytest.approx(0.1325, abs=1e-3)}
    assert cmp["items"][1]["props"]["src"].startswith("data:image/png")


def test_hide_background_graphics_hides_the_master():
    data = _deck()
    src = zipfile.ZipFile(io.BytesIO(data))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n in src.namelist():
            b = src.read(n)
            if n == "ppt/slides/slide1.xml":
                b = b.replace(b"<p:sld ", b'<p:sld showMasterSp="0" ', 1)
            z.writestr(n, b)
    got = read_pptx(buf.getvalue(), "x.pptx")
    assert "master" not in got["spec"]["slides"][0]


def test_the_title_keeps_the_white_of_the_band(got):
    assert _item(got, "Title 1")["color"] == "#ffffff"


def test_words_in_the_theme_s_text_colour_follow_the_deck(got, pr):
    body = _item(got, "Content 2")
    # the red heading's runs are red; the black sub-point is the theme's
    # text colour, left unset (the deck's ink), and so is the box
    p0, p1 = body["paras"][0], body["paras"][1]
    assert p0["runs"][0]["color"] == "#ff0000"
    assert p1["runs"][0]["color"] == ""
    assert body["color"] == ""
    # ...and the deck's ink is that colour
    assert pr["tokens"]["c"]["ink"] == "#000000"
    assert pr["tokens"]["c"]["accent"] == "#4f81bd"
    assert pr["styles"] == {"body": {"font": "calibri"},
                            "title": {"font": "calibri"}}


def test_a_text_box_has_no_ground_and_powerpoint_s_insets(got, pr):
    tb = _item(got, "TextBox 4")
    assert tb["ins"] == pytest.approx([0.667, 0.667, 1.333, 0.667], abs=1e-3)
    assert tb["nowrap"] == 1
    a = _annot(pr, "TextBox 4")
    assert a["bg"] == 0 and a["nowrap"] == 1 and a["font"] == "calibri"
    assert a["ins"] == pytest.approx([0.667, 0.667, 1.333, 0.667], abs=1e-3)
    assert a["lh"] == 1.2          # PowerPoint's single line, any face


def test_a_bigger_run_rides_as_sized_words(pr):
    a = _annot(pr, "TextBox 4")
    assert a["html"] == ('<p>Condition 1 <span style="font-size:1.3333em">'
                         '<b>AND</b></span></p>')


def test_autofit_spacing_margins_and_blank_lines(got, pr):
    body = _item(got, "Content 2")
    # AutoFit's saved scale and line reduction both applied
    assert body["sizePct"] == pytest.approx(28 * 0.775 / 5.4, abs=0.01)
    assert body["lnPct"] == 80.0
    # the master's 20% before each paragraph, in lines (1.2 em each),
    # less AutoFit's 20% -- a gap in lines shrinks with the lines
    assert body["befEm"] == pytest.approx(0.192, abs=1e-3)
    # one paragraph's space after does not space them all
    assert "aftEm" not in body
    assert body["mar"] == {"0": pytest.approx(5.0, abs=0.01),
                           "1": pytest.approx(10.833, abs=0.01)}
    a = _annot(pr, "Content 2")
    assert a["lh"] == pytest.approx(0.96, abs=1e-3)
    assert a["pspace"] == pytest.approx(0.19, abs=1e-3)
    assert a["mar"] == body["mar"]
    # the empty paragraph is a blank line with no bullet, and the break
    # at the end of the last one is written with its placeholder
    # (the second level is the master's dash at its own 24pt, a line as
    # tall as its words: 0.96 / 1.2 x 24/28)
    assert ('<p data-lvl="1" data-list="dash" data-lh="0.69"><span style='
            '"font-size:0.8571em">A wayward bracket.</span></p><p></p>'
            in a["html"]) or ('<p data-lvl="1" data-list="dash" '
                              'data-lh="0.69"><span style="font-size:0.8569em"'
                              '>A wayward bracket.</span></p><p></p>'
                              in a["html"])
    assert a["html"].endswith('Last one<br><br></p>')


def test_a_cropped_picture_is_a_window_onto_it(got, pr):
    it = _item(got, "Picture 5")
    assert it["crop"]["r"] == pytest.approx(27.37, abs=0.01)
    a = _annot(pr, "Picture 5")
    # the box is PowerPoint's, and shows the part its crop leaves
    assert [a[f] for f in "xywh"] == [it[f] for f in "xywh"]
    assert a["win"]["w"] == pytest.approx(100 - 27.37, abs=0.01)
    assert a["win"]["x"] == 0 and "crop" not in a


def test_the_table_wears_its_style(got, pr):
    t = _item(got, "Table 3")
    assert t["fills"] == [["#4f81bd", "#4f81bd"], ["#d0d8e8", "#d0d8e8"],
                          ["#e9edf4", "#e9edf4"]]
    assert t["inks"][0] == ["#ffffff", "#ffffff"]
    assert t["bolds"][0] == [1, 1] and t["bolds"][1] == [0, 0]
    assert t["line"] == "#ffffff"
    a = _annot(pr, "Table 3")
    assert a["inks"][0] == ["#ffffff", "#ffffff"] and a["line"] == "#ffffff"
    assert a["ins"] == pytest.approx([1.333, 0.667, 1.333, 0.667], abs=1e-3)


def test_an_arrowhead_keeps_powerpoint_s_size(pr):
    a = next(x for x in pr["slides"][0]["annots"] if x["k"] == "arrow")
    assert a["head"] == "triangle" and a["hmul"] == 3


def test_a_line_something_covers_keeps_its_place(pr):
    """The deck draws every arrow on top, but PowerPoint draws a line under
    what comes after it (a flowchart label over its connector). A table
    drawn after the arrow and over it keeps it under."""
    a = next(x for x in pr["slides"][0]["annots"] if x["k"] == "arrow")
    assert a["zk"] == 1
    # a groundless text box covers nothing, so it does not count
    spec = {"widthMm": 339, "heightMm": 191, "slides": [{"items": [
        {"t": "line", "x1": 10, "y1": 10, "x2": 10, "y2": 50,
         "color": "#000000", "swPct": 0.2},
        {"t": "text", "x": 0, "y": 20, "w": 40, "h": 10, "text": "t",
         "sizePct": 2}]}]}
    line = _to_pres(spec)["pr"]["slides"][0]["annots"][0]
    assert "zk" not in line


@pytest.mark.parametrize("colour, changes, drawn", [
    # the outline of a new shape, the two bands of a new table and the
    # picker's "lighter 60%", as PowerPoint draws them
    ("#5b9bd5", {"shade": 50000}, "#41719c"),
    ("#4472c4", {"tint": 40000}, "#cfd5ea"),
    ("#4472c4", {"tint": 20000}, "#e9ebf5"),
    ("#e97132", {"lumMod": 40000, "lumOff": 60000}, "#f6c6ad"),
])
def test_a_shade_of_a_theme_colour_is_powerpoints(colour, changes, drawn):
    ch = ET.Element("schemeClr")
    for name, much in changes.items():
        ET.SubElement(ch, name, val=str(much))
    assert _mod_color(colour, ch) == drawn


def test_the_renderer_draws_each_new_field():
    src = assets.deck_js()
    # insets, wrap, tab stops, levels, a said gap, numbers in the line
    for needle in ("if(Array.isArray(a.ins)&&a.ins.length===4){",
                   "if(a.nowrap) d2.classList.add('an-nowrap');",
                   "if(a.tab>0) d2.style.tabSize=",
                   "[['mar','--an-m'],['tmar','--an-t']]",
                   "d2.classList.add('an-pgap');",
                   "d2.style.setProperty('--an-lsp','inside');",
                   # a table's own words, weight and margins
                   "var cink=tableInkAt(a,ri,ci);",
                   "host.style.setProperty('--tbl-pad',",
                   # an imported head's multiple, cleared by the menu
                   "if(+a.hmul>0) mw=",
                   "a.hsz=z.id;delete a.hmul;",
                   # a break at a paragraph's end keeps its line
                   "function paraDrawH(h){",
                   # a covered line's ink at its place in the stack
                   "arrowInkHost(layer,a,i,svgTop).appendChild(ln);"):
        assert needle in src, needle
    css = assets.load("css/deck.css")
    assert ".an-text.an-nowrap .an-tx{white-space:pre;}" in css
    assert "padding:var(--tbl-pad,.28em .45em)" in css
    assert ".an-text.an-pgap .an-p[data-list]{margin-top:0;" in css
    assert ".annot-layer>svg.an-svgz{pointer-events:none!important;" in css
