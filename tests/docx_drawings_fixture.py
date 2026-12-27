"""A Word file with what Word draws, written in the XML Word writes.

A US Letter page; a picture floating in the middle of the column with
Square wrapping on both sides, placed from the margin and its paragraph;
a text box (Top and bottom) and an ellipse (In front of text), each the
way Word 2010+ writes them -- mc:AlternateContent holding the
wordprocessingShape, with a VML fallback; a straight line; a column chart
with two series and its cached numbers; and two equations, one in a
sentence and one on its own line. Built here, not saved from Word, so the
test needs no Word; the parts follow the Office Open XML that Word 2010
and later write for these objects.
"""
from __future__ import annotations

import base64
import io
import zipfile

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = (' xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
      ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
      ' xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"'
      ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
      ' xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'
      ' xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"'
      ' xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'
      ' xmlns:v="urn:schemas-microsoft-com:vml"'
      ' xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"'
      ' xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
      ' mc:Ignorable="wps"')

# a 4x4 teal PNG
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAIAAAAmkwkpAAAAEklEQVR4nGPQqp+GhhgGrRAA"
    "WdZBYb1sTTEAAAAASUVORK5CYII=")

EMU = 12700   # a point


def _para(text: str) -> str:
    return f'<w:p><w:r><w:t xml:space="preserve">{text}</w:t></w:r></w:p>'


def _anchor(inner: str, x_pt: float, y_pt: float, w_pt: float, h_pt: float,
            wrap: str, rel_h: str = "margin", rel_v: str = "paragraph",
            behind: str = "0", uid: int = 1) -> str:
    return (
        f'<wp:anchor distT="0" distB="0" distL="114300" distR="114300" '
        f'simplePos="0" relativeHeight="{251658240 + uid}" behindDoc="{behind}" '
        f'locked="0" layoutInCell="1" allowOverlap="1">'
        f'<wp:simplePos x="0" y="0"/>'
        f'<wp:positionH relativeFrom="{rel_h}"><wp:posOffset>'
        f'{int(x_pt * EMU)}</wp:posOffset></wp:positionH>'
        f'<wp:positionV relativeFrom="{rel_v}"><wp:posOffset>'
        f'{int(y_pt * EMU)}</wp:posOffset></wp:positionV>'
        f'<wp:extent cx="{int(w_pt * EMU)}" cy="{int(h_pt * EMU)}"/>'
        f'<wp:effectExtent l="0" t="0" r="0" b="0"/>{wrap}'
        f'<wp:docPr id="{uid}" name="Shape {uid}"/><wp:cNvGraphicFramePr/>'
        f'{inner}</wp:anchor>')


def _pic(rid: str, w_pt: float, h_pt: float) -> str:
    return (
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/'
        'drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="0" '
        'name="pic.png"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill>'
        f'<a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch>'
        '</pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/>'
        f'<a:ext cx="{int(w_pt * EMU)}" cy="{int(h_pt * EMU)}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
        '</a:graphicData></a:graphic>')


def _wsp(prst: str, fill: str, text: str = "") -> str:
    body = (f'<wps:txbx><w:txbxContent>{_para(text)}</w:txbxContent></wps:txbx>'
            if text else '')
    return (
        '<a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/'
        'word/2010/wordprocessingShape"><wps:wsp><wps:cNvSpPr'
        f'{" txBox=" + chr(34) + "1" + chr(34) if text else ""}/><wps:spPr>'
        f'<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>'
        f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>'
        '<a:ln w="12700"><a:solidFill><a:srgbClr val="1F3864"/></a:solidFill>'
        f'</a:ln></wps:spPr>{body}<wps:bodyPr/></wps:wsp></a:graphicData>'
        '</a:graphic>')


def _alt(drawing: str) -> str:
    """As Word writes a shape: the drawing, and an old VML one."""
    return ('<w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing>'
            f'{drawing}</w:drawing></mc:Choice><mc:Fallback><w:pict>'
            '<v:rect style="width:100pt;height:50pt"/></w:pict></mc:Fallback>'
            '</mc:AlternateContent></w:r>')


def _line() -> str:
    return (
        '<a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/'
        'word/2010/wordprocessingShape"><wps:wsp><wps:cNvCnPr/><wps:spPr>'
        '<a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln w="19050">'
        '<a:solidFill><a:srgbClr val="C00000"/></a:solidFill>'
        '<a:tailEnd type="triangle"/></a:ln></wps:spPr><wps:bodyPr/></wps:wsp>'
        '</a:graphicData></a:graphic>')


def _chart_inline() -> str:
    return (
        '<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{int(360 * EMU)}" cy="{int(200 * EMU)}"/>'
        '<wp:effectExtent l="0" t="0" r="0" b="0"/><wp:docPr id="9" '
        'name="Chart 9"/><wp:cNvGraphicFramePr/><a:graphic><a:graphicData '
        'uri="http://schemas.openxmlformats.org/drawingml/2006/chart">'
        '<c:chart r:id="rIdChart"/></a:graphicData></a:graphic></wp:inline>'
        '</w:drawing></w:r>')


CHART = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"'
    ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
    '<c:chart><c:title><c:tx><c:rich><a:p><a:r><a:t>Rainfall</a:t></a:r></a:p>'
    '</c:rich></c:tx></c:title><c:plotArea><c:barChart><c:barDir val="col"/>'
    '<c:grouping val="clustered"/>'
    + "".join(
        f'<c:ser><c:idx val="{i}"/><c:order val="{i}"/><c:tx><c:strRef>'
        f'<c:f>Sheet1!$B$1</c:f><c:strCache><c:ptCount val="1"/><c:pt idx="0">'
        f'<c:v>{name}</c:v></c:pt></c:strCache></c:strRef></c:tx>'
        f'<c:spPr><a:solidFill><a:srgbClr val="{col}"/></a:solidFill></c:spPr>'
        '<c:cat><c:strRef><c:f>Sheet1!$A$2:$A$4</c:f><c:strCache>'
        '<c:ptCount val="3"/><c:pt idx="0"><c:v>Jan</c:v></c:pt><c:pt idx="1">'
        '<c:v>Feb</c:v></c:pt><c:pt idx="2"><c:v>Mar</c:v></c:pt></c:strCache>'
        '</c:strRef></c:cat><c:val><c:numRef><c:f>Sheet1!$B$2:$B$4</c:f>'
        '<c:numCache><c:formatCode>General</c:formatCode><c:ptCount val="3"/>'
        + "".join(f'<c:pt idx="{k}"><c:v>{v}</c:v></c:pt>'
                  for k, v in enumerate(vals))
        + '</c:numCache></c:numRef></c:val></c:ser>'
        for i, (name, col, vals) in enumerate(
            [("Leeds", "4472C4", (82, 61, 64)), ("York", "ED7D31", (55, 41, 47))]))
    + '<c:axId val="1"/><c:axId val="2"/></c:barChart></c:plotArea>'
    '<c:legend><c:legendPos val="r"/></c:legend></c:chart></c:chartSpace>')

# x = (-b ± sqrt(b^2 - 4ac)) / 2a, as Word's Office Math
QUADRATIC = (
    '<m:oMathPara><m:oMath><m:r><m:t>x=</m:t></m:r><m:f><m:num><m:r><m:t>-b±'
    '</m:t></m:r><m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/>'
    '<m:e><m:sSup><m:e><m:r><m:t>b</m:t></m:r></m:e><m:sup><m:r><m:t>2</m:t>'
    '</m:r></m:sup></m:sSup><m:r><m:t>-4ac</m:t></m:r></m:e></m:rad></m:num>'
    '<m:den><m:r><m:t>2a</m:t></m:r></m:den></m:f></m:oMath></m:oMathPara>')
INLINE_EQ = ('<m:oMath><m:nary><m:naryPr><m:chr m:val="∑"/></m:naryPr><m:sub>'
             '<m:r><m:t>i=1</m:t></m:r></m:sub><m:sup><m:r><m:t>n</m:t></m:r>'
             '</m:sup><m:e><m:sSub><m:e><m:r><m:t>α</m:t></m:r></m:e><m:sub>'
             '<m:r><m:t>i</m:t></m:r></m:sub></m:sSub></m:e></m:nary></m:oMath>')


def build() -> bytes:
    words = ("words " * 60).strip()
    body = [
        '<w:p><w:pPr><w:pStyle w:val="Title"/></w:pPr><w:r><w:t>Drawings from '
        'Word</w:t></w:r></w:p>',
        _para("Paragraph 0 " + words),
        # the floating picture, anchored to this paragraph
        '<w:p><w:r><w:drawing>'
        + _anchor(_pic("rIdPic", 120, 120), 170, 10, 120, 120,
                  '<wp:wrapSquare wrapText="bothSides"/>', uid=2)
        + '</w:drawing></w:r><w:r><w:t xml:space="preserve">Paragraph 1 '
        + words + '</w:t></w:r></w:p>',
        _para("Paragraph 2 " + words),
        # a sentence with an equation in it
        '<w:p><w:r><w:t xml:space="preserve">The sum </w:t></w:r>' + INLINE_EQ
        + '<w:r><w:t xml:space="preserve"> runs over every station.</w:t></w:r>'
        '</w:p>',
        '<w:p>' + QUADRATIC + '</w:p>',
        # a text box (top and bottom) and an ellipse (in front)
        '<w:p>'
        + _alt(_anchor(_wsp("rect", "CCFFFF", "A text box from Word"), 0, 40,
                       200, 60, '<wp:wrapTopAndBottom/>', uid=3))
        + _alt(_anchor(_wsp("ellipse", "3366FF"), 330, 40, 80, 50,
                       '<wp:wrapNone/>', uid=4))
        + '<w:r><w:t xml:space="preserve">Paragraph 3 ' + words + '</w:t></w:r>'
        '</w:p>',
        '<w:p>'
        + _alt(_anchor(_line(), 10, 20, 220, 20, '<wp:wrapNone/>', uid=5))
        + '<w:r><w:t xml:space="preserve">Paragraph 4 ' + words + '</w:t></w:r>'
        '</w:p>',
        '<w:p>' + _chart_inline() + '</w:p>',
        _para("The end paragraph."),
        '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" '
        'w:right="1440" w:bottom="1440" w:left="1440" w:header="720" '
        'w:footer="720" w:gutter="0"/></w:sectPr>',
    ]
    doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           f'<w:document{NS}><w:body>' + "".join(body) + '</w:body></w:document>')
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
        'relationships">'
        '<Relationship Id="rIdPic" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/image" Target="media/image1.png"/>'
        '<Relationship Id="rIdChart" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/chart" Target="charts/chart1.xml"/>'
        '</Relationships>')
    types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
        'content-types"><Default Extension="rels" ContentType="application/'
        'vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" '
        'ContentType="application/xml"/><Default Extension="png" ContentType='
        '"image/png"/><Override PartName="/word/document.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.wordprocessingml.'
        'document.main+xml"/><Override PartName="/word/charts/chart1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.'
        'drawingml.chart+xml"/></Types>')
    top = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
        'relationships"><Relationship Id="rId1" Type="http://schemas.'
        'openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/></Relationships>')
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", top)
        z.writestr("word/document.xml", doc)
        z.writestr("word/_rels/document.xml.rels", rels)
        z.writestr("word/media/image1.png", PNG)
        z.writestr("word/charts/chart1.xml", CHART)
    return out.getvalue()
