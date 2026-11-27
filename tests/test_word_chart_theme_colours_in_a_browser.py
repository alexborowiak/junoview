# ruff: noqa: F811
"""A Word chart has its theme's colours, driven.

A series coloured by the theme's name for a colour (accent2, made darker) has
that colour, and a series that says none has the theme's accents in turn, as
Word draws it. Both must not fall back to the editor's own palette.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import io
import zipfile

import pytest

from app_browser_helpers import app, chromium

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
NS = (W + ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/'
      'relationships" xmlns:wp="http://schemas.openxmlformats.org/drawingml/'
      '2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/'
      'drawingml/2006/main" xmlns:c="http://schemas.openxmlformats.org/'
      'drawingml/2006/chart"')
DOC = (f'<?xml version="1.0"?><w:document {NS}><w:body>'
       '<w:p><w:r><w:t>A chart</w:t></w:r></w:p><w:p><w:r><w:drawing>'
       '<wp:inline><wp:extent cx="4000000" cy="2500000"/><wp:docPr id="1" '
       'name="Chart 1"/><a:graphic><a:graphicData uri="http://schemas.'
       'openxmlformats.org/drawingml/2006/chart"><c:chart r:id="rId9"/>'
       '</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'
       '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr>'
       '</w:body></w:document>')
RELS = ('<?xml version="1.0"?><Relationships xmlns="http://schemas.'
        'openxmlformats.org/package/2006/relationships"><Relationship '
        'Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/'
        '2006/relationships/chart" Target="charts/chart1.xml"/>'
        '</Relationships>')


def _ser(i, name, fill=""):
    return (f'<c:ser><c:idx val="{i}"/><c:order val="{i}"/><c:tx><c:v>{name}'
            f'</c:v></c:tx>{fill}<c:cat><c:strLit><c:ptCount val="2"/>'
            '<c:pt idx="0"><c:v>a</c:v></c:pt><c:pt idx="1"><c:v>b</c:v>'
            '</c:pt></c:strLit></c:cat><c:val><c:numLit><c:ptCount val="2"/>'
            f'<c:pt idx="0"><c:v>{i + 1}</c:v></c:pt><c:pt idx="1"><c:v>'
            f'{i + 2}</c:v></c:pt></c:numLit></c:val></c:ser>')


CHART = ('<?xml version="1.0"?><c:chartSpace xmlns:c="http://schemas.'
         'openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.'
         'openxmlformats.org/drawingml/2006/main"><c:chart><c:plotArea>'
         '<c:barChart><c:barDir val="col"/><c:grouping val="clustered"/>'
         + _ser(0, "Named", '<c:spPr><a:solidFill><a:schemeClr val="accent2">'
                '<a:lumMod val="50000"/></a:schemeClr></a:solidFill></c:spPr>')
         + _ser(1, "None") + _ser(2, "Own", '<c:spPr><a:solidFill><a:srgbClr '
                                    'val="123456"/></a:solidFill></c:spPr>')
         + '<c:axId val="1"/><c:axId val="2"/></c:barChart><c:catAx><c:axId '
         'val="1"/><c:axPos val="b"/></c:catAx><c:valAx><c:axId val="2"/>'
         '<c:axPos val="l"/></c:valAx></c:plotArea></c:chart></c:chartSpace>')
THEME = ('<?xml version="1.0"?><a:theme xmlns:a="http://schemas.openxmlformats.'
         'org/drawingml/2006/main" name="T"><a:themeElements><a:clrScheme '
         'name="T"><a:dk1><a:srgbClr val="000000"/></a:dk1><a:lt1><a:srgbClr '
         'val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="1F2937"/></a:dk2><a:lt2>'
         '<a:srgbClr val="EEEEEE"/></a:lt2><a:accent1><a:srgbClr val="AA0000"/>'
         '</a:accent1><a:accent2><a:srgbClr val="00AA00"/></a:accent2>'
         '<a:accent3><a:srgbClr val="0000AA"/></a:accent3><a:accent4>'
         '<a:srgbClr val="AAAA00"/></a:accent4><a:accent5><a:srgbClr '
         'val="00AAAA"/></a:accent5><a:accent6><a:srgbClr val="AA00AA"/>'
         '</a:accent6><a:hlink><a:srgbClr val="0000FF"/></a:hlink><a:folHlink>'
         '<a:srgbClr val="800080"/></a:folHlink></a:clrScheme></a:themeElements>'
         '</a:theme>')
TALK = {"name": "talk", "slides": [{"layout": "blank", "sid": "s0",
                                    "annots": [{"k": "text", "x": 5, "y": 5,
                                                "w": 30, "text": "Hi"}]}]}


def _docx():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("word/document.xml", DOC)
        z.writestr("word/_rels/document.xml.rels", RELS)
        z.writestr("word/charts/chart1.xml", CHART)
        z.writestr("word/theme/theme1.xml", THEME)
    return base64.b64encode(b.getvalue()).decode()


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def test_a_word_charts_theme_colours(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        pg.evaluate("""b=>{const s=atob(b),u=new Uint8Array(s.length);
          for(let i=0;i<s.length;i++) u[i]=s.charCodeAt(i);
          SemApp.deckImportDocx(new File([u],'chart.docx'));}""", _docx())
        pg.wait_for_function("SemApp.deckPres().kind==='logbook'",
                             timeout=20000)
        pg.wait_for_timeout(1200)
        got = pg.evaluate("""()=>{const out=[];SemApp.deckPres().slides
          .forEach(s=>(s.annots||[]).forEach(a=>{if(a.k==='chart')
          out.push(a.series.map(x=>[x.name,x.color||'']));}));
          const fl=JSON.stringify(SemApp.deckPres());
          return [out,fl.indexOf('"k":"chart"')];}""")
        charts, _ = got
        assert charts, got
        assert charts[0] == [["Named", "#005500"], ["None", "#00aa00"],
                             ["Own", "#123456"]], charts
