"""A notebook figure reaches PowerPoint whole.

The .pptx writer's post-pass hands a build step, a click link, flips, a
picture's corrections and a shadow to whatever a branch pushed for an
object. The notebook figure's branch and the scraped table's must not
`return` before the post-pass runs, or the figure arrives without any of
them. The branch is its own function (pptxCellItems), whose returns leave
only itself.
"""

from __future__ import annotations

import io
import re
import zipfile

import pytest

from helpers_js import build_pptx, js_engine
from junoview import assets


def _items(js: str) -> str:
    return js[js.index("function pptxItems(s,note,look,layer){"):
              js.index("function exportDeckPptx(){")]


def test_the_figure_branch_is_a_function_of_its_own():
    js = assets.load("js/deck/60-saving-and-export.js")
    body = js[js.index("function pptxItems(s,note,look,layer){"):
              js.index("function pptxPicItem(a,it,note){")]
    assert "else if(a.k==='cell') pptxCellItems(a,box,items,note,ink,s);" in body
    # nothing between the branch and the post-pass leaves the object early
    seg = body[body.index("else if(a.k==='cell')"):
               body.index("for(var pq=pushedAt")]
    assert "return;" not in seg
    # what rides on every item is handed the item
    post = body[body.index("for(var pq=pushedAt"):]
    assert "pptxPicItem(a,items[pq],note);" in post
    assert "pptxShadowItem(a,items[pq]);" in post
    assert "SHADOWS[a.shadow]" not in post


def test_the_three_functions_sit_where_the_slice_reads_them():
    js = assets.load("js/deck/60-saving-and-export.js")
    i = js.index("function pptxItems(s,note,look,layer){")
    a = js.index("function pptxPicItem(a,it,note){")
    b = js.index("function pptxCellItems(a,box,items,note,ink,s){")
    c = js.index("function pptxShadowItem(a,it){")
    assert i < a < b < c < js.index("var SCRAPE_ROWS")
    # the scraped table and the words still resolve one box; the counts also
    # include a web page's kept picture and a chart's, which is given its
    # box outside this function's text, and a camera's stand-in words; a
    # placed picture keeps its own shape inside its box (pBox), and so does
    # a figure, unless it is cropped in the whole of it
    assert _items(js).count("x:box.x,y:box.y,w:box.w,h:box.h") == 7
    assert "items.push({t:'image',x:pBox.x,y:pBox.y,w:pBox.w,h:pBox.h," in js
    cell = js[b:c]
    assert "b=c?box:figBox(s,box,z[0],z[1]),png=pptxSrc(note,src);" in cell
    assert "items.push({t:'image',x:b.x,y:b.y,w:b.w,h:b.h,rot:a.rot," in cell
    assert "items.push({t:'table',x:box.x,y:box.y,w:box.w,h:box.h," in cell
    assert "color:tokVal(a.txcol)||ink" in cell


@pytest.mark.parametrize("link,action", [
    ({"to": "url", "href": "https://example.com/t"}, None),
    ({"to": "slide", "slide": 2}, "ppaction://hlinksldjump")])
def test_a_table_s_click_link_reaches_powerpoint(link, action):
    """The post-pass hands a table its click link (a
    scraped table now too), and the slide made its relationship -- but the
    table's cNvPr was self-closed, so the link was dropped and the
    relationship pointed from nothing. A chart's frame already carried
    it; a table's does the same."""
    if js_engine() is None:
        pytest.skip("no JS engine")
    spec = {"title": "t", "widthMm": 254.0, "heightMm": 190.5, "slides": [
        {"bg": "#ffffff", "items": [
            {"t": "table", "x": 5, "y": 5, "w": 60, "h": 20, "grid": 1,
             "rows": [["a", "b"], ["1", "2"]], "link": link},
            {"t": "table", "x": 5, "y": 50, "w": 60, "h": 20, "grid": 1,
             "rows": [["c", "d"]]}]},
        {"bg": "#ffffff", "items": []}]}
    data, _ = build_pptx(spec)
    z = zipfile.ZipFile(io.BytesIO(data))
    xml = z.read("ppt/slides/slide1.xml").decode("utf-8")
    frames = re.findall(r"<p:graphicFrame>.*?</p:graphicFrame>", xml, re.S)
    assert len(frames) == 2
    hl = re.search(r'<p:cNvPr id="\d+" name="Table \d+"><a:hlinkClick '
                   r'r:id="(rIdH\d+)"( action="([^"]+)")?/></p:cNvPr>',
                   frames[0])
    assert hl, frames[0][:400]
    assert hl.group(3) == action
    # the table with no link is written as it always was
    assert re.search(r'<p:cNvPr id="\d+" name="Table \d+"/>', frames[1])
    rels = z.read("ppt/slides/_rels/slide1.xml.rels").decode("utf-8")
    assert f'Id="{hl.group(1)}"' in rels


def test_a_shadow_leaves_through_the_model():
    js = assets.load("js/deck/60-saving-and-export.js")
    sh = js[js.index("function pptxShadowItem(a,it){"):]
    sh = sh[:sh.index("\n  }\n")]
    assert "shp=SHADOWABLE[a.k]&&shadowOf(a);" in sh
    pic = js[js.index("function pptxPicItem(a,it,note){"):]
    pic = pic[:pic.index("\n  }\n")]
    assert "if(it.t!=='image'||!a.pfx) return;" in pic
