"""A Word file made by hand, whole enough for Word itself to open.

``docx(body)`` puts paragraphs between the styles, the lists and the pictures
below. The styles say what a thesis or a template says there: lists, numbered
headings, alignment, a new page, bold and colour.
"""

from __future__ import annotations

import base64
import io
import itertools
import struct
import zipfile
import zlib

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/'
      'relationships" xmlns:wp="http://schemas.openxmlformats.org/drawingml/'
      '2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/'
      'drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/'
      'drawingml/2006/picture"')
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
TYPES = "application/vnd.openxmlformats-officedocument.wordprocessingml."
WPS = "http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
WPG = "http://schemas.microsoft.com/office/word/2010/wordprocessingGroup"


def _style(sid, name, ppr="", rpr="", on="Normal", kind="paragraph"):
    return (f'<w:style w:type="{kind}" w:styleId="{sid}"><w:name w:val="{name}"/>'
            + (f'<w:basedOn w:val="{on}"/>' if on else "")
            + (f"<w:pPr>{ppr}</w:pPr>" if ppr else "")
            + (f"<w:rPr>{rpr}</w:rPr>" if rpr else "") + "</w:style>")


def _num(n, lvl=0):
    lv = f'<w:ilvl w:val="{lvl}"/>' if lvl else ""
    return f'<w:numPr>{lv}<w:numId w:val="{n}"/></w:numPr>'


STYLES = f"""{HEAD}<w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr>
<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="24"/>
</w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="160"/></w:pPr>
</w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name
 w:val="Normal"/><w:pPr><w:jc w:val="both"/></w:pPr></w:style>""" + "".join([
    _style("Heading1", "heading 1", "<w:pageBreakBefore/>" + _num(5)
           + '<w:jc w:val="center"/><w:outlineLvl w:val="0"/>', '<w:sz w:val="36"/>'),
    _style("Heading2", "heading 2", _num(5, 1) + '<w:jc w:val="left"/>',
           '<w:sz w:val="28"/>'),
    _style("Unnumbered", "Front heading",
           '<w:numPr><w:numId w:val="0"/></w:numPr>', on="Heading1"),
    _style("ListBullet", "List Bullet", _num(1) + "<w:contextualSpacing/>"),
    _style("ListBullet2", "List Bullet 2", _num(2) + "<w:contextualSpacing/>"),
    _style("ListNumber", "List Number", _num(3) + "<w:contextualSpacing/>"),
    _style("Extract", "Extract", '<w:ind w:left="720"/>', "<w:i/>"),
    _style("Key", "Key point", "", '<w:b/><w:color w:val="C06F2F"/><w:sz w:val="28"/>'),
    _style("Shout", "Shout", "", "<w:caps/>"),
    _style("Caption", "caption", '<w:jc w:val="center"/>',
           '<w:i/><w:color w:val="0E2841"/><w:sz w:val="18"/>'),
    _style("Header", "header", '<w:tabs><w:tab w:val="center" w:pos="4513"/>'
           '<w:tab w:val="right" w:pos="9026"/></w:tabs><w:jc w:val="left"/>'),
    _style("Middle", "Middle", '<w:jc w:val="center"/>'),
    _style("Strong", "Strong", "", "<w:b/>", "", "character"),
    _style("Emphasis", "Emphasis", "", "<w:i/>", "", "character"),
    _style("Hyperlink", "Hyperlink", "",
           '<w:color w:val="467886"/><w:u w:val="single"/>', "", "character"),
]) + "</w:styles>"


def _abs(n, levels):
    return (f'<w:abstractNum w:abstractNumId="{n}"><w:multiLevelType '
            f'w:val="multilevel"/>' + "".join(
                f'<w:lvl w:ilvl="{i}"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/>'
                + (f'<w:pStyle w:val="{st}"/>' if st else "")
                + f'<w:lvlText w:val="{text}"/><w:lvlJc w:val="left"/><w:pPr>'
                f'<w:ind w:left="{left}" w:hanging="360"/></w:pPr></w:lvl>'
                for i, (fmt, text, left, st) in enumerate(levels)) + "</w:abstractNum>")


NUMBERING = f"{HEAD}<w:numbering {NS}>" + "".join([
    _abs(1, [("bullet", "•", 360, "ListBullet")]),
    _abs(2, [("bullet", "•", 643, "ListBullet2")]),
    _abs(3, [("decimal", "%1.", 360, "ListNumber")]),
    _abs(5, [("decimal", "%1", 432, "Heading1"),
             ("decimal", "%1.%2", 576, "Heading2")]),
]) + "".join(f'<w:num w:numId="{n}"><w:abstractNumId w:val="{n}"/></w:num>'
             for n in (1, 2, 3, 5)) + "</w:numbering>"


def run(words, rpr=""):
    return (f"<w:r>{f'<w:rPr>{rpr}</w:rPr>' if rpr else ''}"
            f'<w:t xml:space="preserve">{words}</w:t></w:r>')


def p(inner="", style="", ppr=""):
    if inner and not inner.startswith("<"):
        inner = run(inner)
    pr = (f'<w:pStyle w:val="{style}"/>' if style else "") + ppr
    return f"<w:p>{f'<w:pPr>{pr}</w:pPr>' if pr else ''}{inner}</w:p>"


def table(rows, widths=(4500, 4500)):
    """Rows of cells, a cell its paragraphs or (paragraphs, its tcPr)."""
    x = ('<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblLayout '
         'w:type="fixed"/></w:tblPr><w:tblGrid>'
         + "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) + "</w:tblGrid>")
    for row in rows:
        x += "<w:tr>"
        for i, c in enumerate(row):
            inner, more = c if isinstance(c, tuple) else (c, "")
            x += (f'<w:tc><w:tcPr><w:tcW w:w="{widths[i]}" w:type="dxa"/>{more}'
                  f"</w:tcPr>{inner}</w:tc>")
        x += "</w:tr>"
    return x + "</w:tbl>"


# ---- pictures ---------------------------------------------------------------
# a photo 32 by 16: red, green, blue and yellow corners, from the top left
PHOTO = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAA0JCgsKCA0LCgsODg0PEyAVExISEyccHhcgLikx"
    "MC4pLSwzOko+MzZGNywtQFdBRkxOUlNSMj5aYVpQYEpRUk//2wBDAQ4ODhMREyYVFSZPNS01"
    "T09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT0//wAAR"
    "CAAQACADASIAAhEBAxEB/8QAFwABAAMAAAAAAAAAAAAAAAAABwAFBv/EABQQAQAAAAAAAAAA"
    "AAAAAAAAAAD/xAAVAQEBAAAAAAAAAAAAAAAAAAAEBf/EACURAAEBBQgDAAAAAAAAAAAAABEA"
    "AwQFFCIBAhITITFhgUFRwf/aAAwDAQACEQMRAD8Api2GTMQ3cJQVE8DbtKeYhOCkDk79WelB"
    "eUGfRIi2ysOhJ+IV90mfIC//2Q==")


def photo(way=1):
    """The photo with a phone's note of which way up it is (1 to 8)."""
    if way == 1:
        return PHOTO
    tiff = (b"II*\0" + struct.pack("<I", 8) + struct.pack("<H", 1)
            + struct.pack("<HHIHH", 0x0112, 3, 1, way, 0) + struct.pack("<I", 0))
    seg = b"Exif\0\0" + tiff
    return (PHOTO[:2] + b"\xff\xe1" + struct.pack(">H", len(seg) + 2) + seg
            + PHOTO[2:])


def png(w=32, h=16):
    """The photo's corners as a PNG of ``w`` by ``h``."""
    q = [(220, 30, 30), (30, 160, 30), (30, 60, 220), (230, 190, 20)]
    rows = b""
    for y in range(h):
        rows += b"\0"
        for x in range(w):
            side = 0 if x < w / 4 else 1 if x >= w * 3 / 4 else 2
            rows += bytes((235, 235, 235) if side == 2
                          else q[side + (2 if y >= h / 2 else 0)])

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(
        ">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b""))


_ids = itertools.count(101)


def drawing(uri, inner, w, h, at=None, wrap="<wp:wrapNone/>"):
    """A run with a drawing of ``w`` by ``h`` points; ``at`` its place on the
    page in points, or (left, down from its paragraph, "paragraph"), for one
    that floats."""
    n = next(_ids)
    size = f'<wp:extent cx="{round(w * 12700)}" cy="{round(h * 12700)}"/>'
    rest = (f'<wp:docPr id="{n}" name="Drawing {n}"/><wp:cNvGraphicFramePr/>'
            f'<a:graphic><a:graphicData uri="{uri}">{inner}</a:graphicData>'
            "</a:graphic>")
    if at is None:
        body = f"<wp:inline>{size}{rest}</wp:inline>"
    else:
        x, y = (round(v * 12700) for v in at[:2])
        body = ('<wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" '
                f'relativeHeight="{n}" behindDoc="0" locked="0" layoutInCell="1" '
                'allowOverlap="1"><wp:simplePos x="0" y="0"/><wp:positionH '
                f'relativeFrom="page"><wp:posOffset>{x}</wp:posOffset></wp:positionH>'
                f'<wp:positionV relativeFrom="{(*at, "page")[2]}"><wp:posOffset>{y}'
                f"</wp:posOffset></wp:positionV>{size}{wrap}{rest}</wp:anchor>")
    return f"<w:r><w:drawing>{body}</w:drawing></w:r>"


def _xfrm(x, y, w, h, more="", inside=""):
    return (f'<a:xfrm{more}><a:off x="{round(x * 12700)}" y="{round(y * 12700)}"/>'
            f'<a:ext cx="{round(w * 12700)}" cy="{round(h * 12700)}"/>{inside}'
            "</a:xfrm>")


_BOX = '<a:prstGeom prst="{}"><a:avLst/></a:prstGeom>'


def _pic(name, box, crop="", says=""):
    n = next(_ids)
    return (f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{n}" name="{name}"{says}/>'
            f'<pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{name}"/>'
            f"{crop}<a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr>"
            f'{box}{_BOX.format("rect")}</pic:spPr></pic:pic>')


def picture(name, w, h, xfrm="", crop="", at=None, wrap="<wp:wrapNone/>"):
    """A run with a picture of ``w`` by ``h`` points, ``at`` as for any
    drawing."""
    return drawing("http://schemas.openxmlformats.org/drawingml/2006/picture",
                   _pic(name, _xfrm(0, 0, w, h, xfrm), crop), w, h, at, wrap)


# the theme's colours and three lines, for a shape that wears them (the rest
# is what Word asks of any theme)
_PH = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
THEME = (
    f'{HEAD}<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/'
    'main" name="T"><a:themeElements><a:clrScheme name="T">'
    '<a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>'
    '<a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>'
    + "".join(f'<a:{k}><a:srgbClr val="{c}"/></a:{k}>' for k, c in (
        ("dk2", "0E2841"), ("lt2", "E8E8E8"), ("accent1", "156082"),
        ("accent2", "E97132"), ("accent3", "196B24"), ("accent4", "0F9ED5"),
        ("accent5", "A02B93"), ("accent6", "4EA72E"), ("hlink", "467886"),
        ("folHlink", "96607D")))
    + '</a:clrScheme><a:fontScheme name="T">'
    + "".join(f'<a:{k}><a:latin typeface="Calibri"/><a:ea typeface=""/>'
              f'<a:cs typeface=""/></a:{k}>' for k in ("majorFont", "minorFont"))
    + '</a:fontScheme><a:fmtScheme name="T"><a:fillStyleLst>' + _PH * 3
    + "</a:fillStyleLst><a:lnStyleLst>"
    + "".join(f'<a:ln w="{w}">{_PH}</a:ln>' for w in (12700, 19050, 25400))
    + "</a:lnStyleLst><a:effectStyleLst>"
    + "<a:effectStyle><a:effectLst/></a:effectStyle>" * 3
    + "</a:effectStyleLst><a:bgFillStyleLst>" + _PH * 3
    + "</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>")
# how Word draws a new shape: the theme's accent, its words white
WORN = ('<wps:style><a:lnRef idx="2"><a:schemeClr val="accent1"><a:shade '
        'val="15000"/></a:schemeClr></a:lnRef><a:fillRef idx="1"><a:schemeClr '
        'val="accent1"/></a:fillRef><a:effectRef idx="0"><a:schemeClr '
        'val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
        'val="lt1"/></a:fontRef></wps:style>')


def _wsp(box, words="", prst="rect", sp="", style="", text=False,
         body="<wps:bodyPr/>"):
    n = next(_ids)
    return (f'<wps:wsp xmlns:wps="{WPS}"><wps:cNvPr id="{n}" name="Shape {n}"/>'
            + ('<wps:cNvSpPr txBox="1"/>' if text else "<wps:cNvSpPr/>")
            + f"<wps:spPr>{box}{_BOX.format(prst)}{sp}</wps:spPr>{style}"
            + (f"<wps:txbx><w:txbxContent>{words}</w:txbxContent></wps:txbx>"
               if words else "") + f"{body}</wps:wsp>")


def shape(at, words="", prst="rect", sp="", style=WORN, box=False,
          body='<wps:bodyPr anchor="ctr"/>', w=130, h=50, wrap="<wp:wrapNone/>"):
    """A run with a shape of ``w`` by ``h`` points: ``words`` its paragraphs,
    ``sp`` its own fill and line, ``box`` a text box."""
    return drawing(WPS, _wsp(_xfrm(0, 0, w, h), words, prst, sp, style, box, body),
                   w, h, at, wrap)


def in_group(x, y, w, h, more="", name="", **shape):
    """One thing of a group, its box in the group's own units: the picture
    ``name``, or a shape (``words``, ``prst``, ``sp``, ``text``)."""
    box = _xfrm(x, y, w, h, more)
    return _pic(name, box, says=f' descr="A {name} picture"') if name else _wsp(
        box, **shape)


def group(things, w, h, at=None, units=None, more="", wrap="<wp:wrapNone/>"):
    """A run with a group; ``units`` the corner and size its things are
    measured in (its own size without)."""
    x, y, cw, ch = (round(v * 12700) for v in units or (0, 0, w, h))
    box = _xfrm(0, 0, w, h, more, f'<a:chOff x="{x}" y="{y}"/><a:chExt cx="{cw}" '
                                  f'cy="{ch}"/>')
    return drawing(WPG, f'<wpg:wgp xmlns:wpg="{WPG}"><wpg:cNvGrpSpPr/><wpg:grpSpPr>'
                   f'{box}</wpg:grpSpPr>{"".join(things)}</wpg:wgp>', w, h, at, wrap)


MEDIA = {"wide": ("png", png()), "photo": ("jpeg", photo()),
         "phone": ("jpeg", photo(6))}


def docx(body, media=None, header="", footer="", styles=STYLES, theme=""):
    """The file; ``media`` is {name: (kind, bytes)}, a picture's name its
    relationship."""
    media = MEDIA if media is None else media
    rels = [("rIdS", "styles", "styles.xml"), ("rIdN", "numbering", "numbering.xml")]
    rels += [(k, "image", f"media/{k}.{v[0]}") for k, v in media.items()]
    refs = ""
    parts = {}
    if theme:
        rels.append(("rIdT", "theme", "theme/theme1.xml"))
        parts["word/theme/theme1.xml"] = theme
    for kind, words in (("header", header), ("footer", footer)):
        if words:
            tag = "hdr" if kind == "header" else "ftr"
            rels.append((f"rId{tag}", kind, f"{kind}1.xml"))
            refs += f'<w:{kind}Reference w:type="default" r:id="rId{tag}"/>'
            parts[f"word/{kind}1.xml"] = f"{HEAD}<w:{tag} {NS}>{words}</w:{tag}>"
    parts["word/document.xml"] = (
        f"{HEAD}<w:document {NS}><w:body>{body}<w:sectPr>{refs}<w:pgSz w:w=\"11906\" "
        'w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" '
        'w:left="1440" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>'
        "</w:body></w:document>")
    parts["word/styles.xml"] = styles
    parts["word/numbering.xml"] = NUMBERING
    parts["word/_rels/document.xml.rels"] = (
        f'{HEAD}<Relationships xmlns="http://schemas.openxmlformats.org/package/'
        '2006/relationships">' + "".join(
            f'<Relationship Id="{i}" Type="{OFFICE}{t}" Target="{f}"/>'
            for i, t, f in rels) + "</Relationships>")
    parts["_rels/.rels"] = (
        f'{HEAD}<Relationships xmlns="http://schemas.openxmlformats.org/package/'
        f'2006/relationships"><Relationship Id="rId1" Type="{OFFICE}officeDocument" '
        'Target="word/document.xml"/></Relationships>')
    parts["[Content_Types].xml"] = (
        f'{HEAD}<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
        'content-types"><Default Extension="rels" ContentType="application/vnd.'
        'openxmlformats-package.relationships+xml"/><Default Extension="xml" '
        'ContentType="application/xml"/><Default Extension="png" ContentType='
        '"image/png"/><Default Extension="jpeg" ContentType="image/jpeg"/>'
        + "".join(f'<Override PartName="/word/{f}.xml" ContentType="{TYPES}{t}+xml"/>'
                  for f, t in [("document", "document.main"), ("styles", "styles"),
                               ("numbering", "numbering")]
                  + ([("header1", "header")] if header else [])
                  + ([("footer1", "footer")] if footer else []))
        + ('<Override PartName="/word/theme/theme1.xml" ContentType="application/'
           'vnd.openxmlformats-officedocument.theme+xml"/>' if theme else "")
        + "</Types>")
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(parts, key=lambda f: f != "[Content_Types].xml"):
            z.writestr(name, parts[name])
        for k, (kind, data) in media.items():
            z.writestr(f"word/media/{k}.{kind}", data)
    return b.getvalue()
