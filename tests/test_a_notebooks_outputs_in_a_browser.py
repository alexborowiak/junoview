"""A notebook's outputs look as they did in Jupyter, and keep to themselves:
on the notebook's page, on a slide with the notebook open or shut, and in
PowerPoint.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import re

import pytest

from app_browser_helpers import app, chromium, pptx_of, slide_xml
from junoview.notebook.parser import parse_notebook
from junoview.notebook.sources import doc_from_text
from junoview.render.page import render_html

LIGHT = "localStorage.setItem('plotline-theme','light');"


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _cell(n, out, source="draw()"):
    return {"cell_type": "code", "id": f"c{n}", "metadata": {},
            "source": source, "execution_count": n, "outputs": [
                {"output_type": "display_data", "metadata": {}, "data": out}
                if "output_type" not in out else out]}


def _nb(*cells):
    return {"cells": [{"cell_type": "markdown", "id": "m", "metadata": {},
                       "source": "# Outputs"}, *cells],
            "metadata": {}, "nbformat": 4, "nbformat_minor": 5}


def _html(markup):
    return {"text/html": markup, "text/plain": "<HTML>"}


def _drawing(colour, font="DejaVu Sans"):
    """An SVG figure: its point is a part used by name, its line is cut off
    at the axes by another, and its words are text."""
    return {"image/svg+xml": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200">'
        f'<defs><path id="glyph0-1" d="M0 0H60V60H0z" fill="{colour}"/>'
        '<clipPath id="box"><path d="M20 20H280V180H20z"/></clipPath></defs>'
        '<use href="#glyph0-1" x="40" y="60"/>'
        '<path clip-path="url(#box)" d="M0 0L300 400" stroke="#000"/>'
        f'<text x="40" y="190" style="font-family:\'{font}\';'
        'font-size:10px">0.5</text></svg>'), "text/plain": "<Figure>"}


#: the drawing a figure shows, and the names it uses and does not have
DRAWN = r"""(q)=>[...document.querySelectorAll(q)].map(f=>{
  const im=f.querySelector('img');
  const s=im&&/^data:image\/svg\+xml;base64,(.*)$/.exec(im.src);
  const d=s?new DOMParser().parseFromString(atob(s[1]),'image/svg+xml')
    .documentElement:f.querySelector('svg');
  if(!d) return null;
  const used=[...d.outerHTML.matchAll(/(?:href="|url\("?)#([\w-]+)/g)];
  return {n:used.length,gone:used.map(m=>m[1]).filter(
    x=>!d.querySelector('[id="'+x+'"]'))};})"""


def _page(browser, tmp_path, doc, name="t", **ctx):
    (tmp_path / f"{name}.html").write_text(render_html(doc),
                                           encoding="utf-8")
    c = browser.new_context(**{"viewport": {"width": 1280, "height": 720},
                               **ctx})
    c.route(re.compile("^https?:"), lambda rt: rt.abort())
    pg = c.new_page()
    pg.goto((tmp_path / f"{name}.html").as_uri(), wait_until="load")
    pg.wait_for_timeout(500)
    return c, pg


def _pixel(pg, sel, at=(0.3, 0.45)):
    """The colour a picture on the page has at a place in it."""
    import io

    from PIL import Image
    im = Image.open(io.BytesIO(pg.locator(sel).first.screenshot()))
    return im.convert("RGB").getpixel(
        (int(im.width * at[0]), int(im.height * at[1])))


def test_outputs_keep_to_themselves(browser, tmp_path):
    (tmp_path / "course.css").write_text("h3{font-size:70px}body{margin:99px}",
                                         encoding="utf-8")
    look = """()=>{const g=(q,p)=>getComputedStyle(
      document.querySelector(q))[p];
      return [g('body','margin'),g('.content h2','fontSize'),
        g('.card .cardtitle','color'),g('.card .badge','display')]}"""
    got = []
    for name, markup in (("plain", "<p class='mine'>words</p>"), ("styled", (
            "<link rel='stylesheet' href='course.css'><style>body{margin:50px}"
            "h2,h3,span{color:#f0f;display:inline-block;font-size:60px}"
            ".mine{color:rgb(1, 2, 3)}</style><p class='mine'>words</p>"))):
        c, pg = _page(browser, tmp_path, parse_notebook(
            _nb(_cell(1, _html(markup)))), name)
        got.append(pg.evaluate(look))
        mine = pg.evaluate("getComputedStyle(document.querySelector('.mine'))"
                           ".color")
        c.close()
    assert got[0] == got[1]
    assert mine == "rgb(1, 2, 3)"       # ...and what it is for has its look


def test_two_figures_with_the_same_names_are_drawn_apart(browser, tmp_path):
    pytest.importorskip("PIL")
    c, pg = _page(browser, tmp_path, parse_notebook(
        _nb(_cell(1, _drawing("#ff0000")), _cell(2, _drawing("#0000ff")))))
    fig = ".content .card:nth-of-type({}) .figframe img"
    pg.locator(fig.format(2)).scroll_into_view_if_needed()
    pg.wait_for_timeout(300)
    seen = [_pixel(pg, fig.format(n)) for n in (1, 2)]
    assert seen[0][0] > 200 and seen[0][2] < 60
    assert seen[1][2] > 200 and seen[1][0] < 60
    c.close()


def test_a_wide_file_of_numbers_scrolls_in_its_card(browser, tmp_path):
    rows = [",".join(f"column_{i}" for i in range(40))] + [
        ",".join(f"{r * i}.5" for i in range(40)) for r in range(60)]
    for size in ((1280, 720), (390, 844)):
        c, pg = _page(browser, tmp_path, doc_from_text(
            "wide.csv", "\n".join(rows)),
            viewport={"width": size[0], "height": size[1]})
        m = pg.evaluate("""()=>{const t=document.querySelector('.jv-tbl'),
          b=t.getBoundingClientRect(),
          k=t.closest('.card').getBoundingClientRect(),
          th=t.querySelector('th');
          t.scrollLeft=500;t.scrollTop=400;
          return {page:document.scrollingElement.scrollWidth-innerWidth,
            over:b.right-k.right,left:t.scrollLeft,top:t.scrollTop,
            head:Math.abs(th.getBoundingClientRect().top-b.top)}}""")
        assert m["page"] <= 0 and m["over"] < 0, (size, m)
        assert m["left"] == 500 and m["top"] == 400, (size, m)
        assert m["head"] < 3, (size, m)          # the headings stay in view
        c.close()


def _deck(*anchors, **more):
    return {"name": "talk", "slides": [
        {"layout": "blank", "sid": f"s{i}", "annots": [
            {"k": "cell", "x": 10, "y": 15, "w": 80, "h": 70,
             "ref": f"nb::cell:{a}", "part": "output"}]}
        for i, a in enumerate(anchors)], **more}


def _saved(pg, root):
    """The presentations as the app keeps them, after a save."""
    f = root / "junoview_project.json"
    was = f.read_text(encoding="utf-8")
    pg.keyboard.press("Control+s")
    for _ in range(60):
        pg.wait_for_timeout(200)
        now = f.read_text(encoding="utf-8")
        if now != was and '"emb"' in now:
            return json.loads(now)["presentations"]
    raise AssertionError("nothing was saved")


def test_a_figure_is_whole_when_its_notebook_is_shut(browser, tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    nb = _nb(_cell(1, _drawing("#ff0000")))
    with app(browser, a, [_deck("c1")], notebook=nb) as pg:
        assert pg.evaluate(DRAWN, "#deck-stage .figframe") == [
            {"n": 2, "gone": []}]
        kept = _saved(pg, a)
        # PowerPoint is given a picture, and the drawing beside it
        z = pptx_of(pg)
        media = sorted(n.rsplit(".", 1)[1] for n in z.namelist()
                       if n.startswith("ppt/media/"))
        assert media == ["png", "svg"]
        assert "<p:pic>" in slide_xml(z)[0]
    with app(browser, b, kept) as pg:
        for where in ("#deck-stage .figframe", "#film-list .mini-diagram"):
            assert pg.evaluate(DRAWN, where) == [{"n": 2, "gone": []}], where


def test_a_copy_kept_without_its_names_is_mended(browser, tmp_path):
    """A presentation saved with the drawing in the page, its parts'
    names gone, shows the notebook's figure when that is open, is not told
    that it changed, and keeps the whole one."""
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    out = _drawing("#ff0000")
    nb = _nb(_cell(1, out))
    with app(browser, a, [_deck("c1")], notebook=nb) as pg:
        kept = _saved(pg, a)
    bare = re.sub(r' id="[^"]*"', "", out["image/svg+xml"])
    emb = kept[0]["emb"]["nb::cell:c1"]
    emb["html"], n = re.subn(r"<img [^>]*>", lambda _: bare, emb["html"])
    assert n == 1
    with app(browser, b, kept, notebook=nb) as pg:
        for where in ("#deck-stage .figframe", "#film-list .mini-diagram"):
            assert pg.evaluate(DRAWN, where) == [{"n": 2, "gone": []}], where
        assert pg.evaluate("SemDeckStaleFigures()") == []
        again = _saved(pg, b)
    assert "<svg xmlns" not in again[0]["emb"]["nb::cell:c1"]["html"]
    assert "data:image/svg+xml" in again[0]["emb"]["nb::cell:c1"]["html"]


PLOTLY = {"application/vnd.plotly.v1+json": {
    "data": [{"type": "scatter", "y": [1, 20, 3]}], "layout": {}},
    "text/plain": "Figure"}
#: what Plotly leaves in its box: other names each time it draws
PLOTLY_DRAWS = """(n)=>document.querySelectorAll(
  '.nbshell .plotly-embed').forEach(e=>{e.innerHTML='<svg class="main-svg" '
  +'width="300" height="200"><defs><clipPath id="clip'+n+'"><rect width="99" '
  +'height="99"></rect></clipPath></defs><path clip-path="url(#clip'+n
  +')" d="M0 0L300 400"></path></svg>';})"""


def test_a_plotly_figure_keeps_its_edges_and_is_not_called_changed(
        browser, tmp_path):
    a, b, c = (tmp_path / n for n in "abc")
    for d in (a, b, c):
        d.mkdir()
    nb = _nb(_cell(1, PLOTLY))
    with app(browser, a, [dict(_deck("c1"), live={"nb::cell:c1": 1})],
             notebook=nb) as pg:
        pg.evaluate(PLOTLY_DRAWS, "1a")
        kept = _saved(pg, a)
    html = kept[0]["emb"]["nb::cell:c1"]["html"]
    assert 'id="clip1a"' in html and "url(#clip1a)" in html
    kept[0].pop("live")
    with app(browser, b, kept) as pg:
        assert pg.evaluate(DRAWN, "#deck-stage .figframe") == [
            {"n": 1, "gone": []}]
    with app(browser, c, kept, notebook=nb) as pg:
        pg.evaluate(PLOTLY_DRAWS, "2b")
        assert pg.evaluate("SemDeckStaleFigures()") == []
        # ...and one with other numbers is
        pg.evaluate("""document.querySelector('.nbshell .plotly-embed')
          .setAttribute('data-plotly','{"data":[{"y":[9]}]}')""")
        assert len(pg.evaluate("SemDeckStaleFigures()")) == 1


XR = ("<div><svg style='position: absolute; width: 0; height: 0'></svg>"
      "<style>.xr-wrap{display:block !important}.xr-obj-type{color:"
      "var(--xr-font-color2,#777)}</style><pre class='xr-text-repr-fallback'>"
      "&lt;xarray.Dataset&gt;</pre><div class='xr-wrap' style='display:none'>"
      "<div class='xr-header'><div class='xr-obj-type'>xarray.Dataset</div>"
      "</div></div></div>")


def test_an_output_on_a_slide_is_the_slides(browser, tmp_path):
    """The app's own theme stops at the edge of a slide, and a thumbnail is
    its slide."""
    err = {"output_type": "error", "ename": "E", "evalue": "no",
           "traceback": ["E: no"]}
    warn = {"output_type": "stream", "name": "stderr", "text": "careful\n"}
    nb = _nb(_cell(1, err), _cell(2, warn), _cell(3, _html(XR)),
             _cell(4, _html("<b>bold</b>")),
             {"cell_type": "markdown", "id": "c5", "metadata": {},
              "source": "> [!WARNING]\n> Hot.\n\n!!! danger\n    Hotter."})
    look = """(q)=>[...document.querySelectorAll(q)].map(e=>{
      const c=getComputedStyle(e);
      return [e.className.split(' ')[0],c.color,c.backgroundColor,
        c.borderTopColor]})"""
    parts = ":is(pre.error,pre.stream,.jv-xr,.jv-xr .xr-obj-type,.rich,.alert)"
    for bg in ({}, {"pageBg": "#ffffff"}):
        seen = []
        for k, init in enumerate(("", LIGHT)):
            d = tmp_path / f"{k}{len(bg)}"
            d.mkdir()
            with app(browser, d, [_deck("c1", "c2", "c3", "c4", "c5", **bg)],
                     notebook=nb, init=init) as pg:
                thumbs = pg.evaluate(look, "#film-list .mini-it " + parts)
                stage = []
                for _ in range(5):
                    stage += pg.evaluate(look, "#deck-stage .an-cell " + parts)
                    pg.keyboard.press("PageDown")
                    pg.wait_for_timeout(350)
                seen += [thumbs, stage]
        assert len(seen[0]) == 7
        assert seen[0] == seen[1] == seen[2] == seen[3], bg


def test_figures_in_two_typefaces_are_found(browser, tmp_path):
    """Check consistency reads the words of an SVG figure, not the icons of
    the buttons over it."""
    nb = _nb(_cell(1, _drawing("#f00", "Georgia")),
             _cell(2, _drawing("#00f", "Courier New")),
             _cell(3, _drawing("#0f0", "Georgia")))
    with app(browser, tmp_path, [_deck("c1", "c2", "c3")],
             notebook=nb) as pg:
        pg.get_by_role("button", name="Style system").first.click()
        pg.get_by_text("Check consistency", exact=True).last.click()
        pg.wait_for_timeout(600)
        found = pg.evaluate("[...document.querySelectorAll('.std-find')]"
                            ".map(e=>e.innerText).join('\\n')")
    assert "set in 2 different typefaces" in found
    assert "Georgia (2), Courier New (1)" in found
    assert "different type sizes" not in found


def test_numbers_stand_under_their_headings(browser, tmp_path):
    """pandas lines its numbers up on the right with a stylesheet of
    Jupyter's own."""
    table = ('<table border="1" class="dataframe"><thead>'
             '<tr style="text-align: right;"><th></th><th>a_long_name</th>'
             "</tr></thead><tbody><tr><th>0</th><td>1.5</td></tr></tbody>"
             "</table>")
    c, pg = _page(browser, tmp_path, parse_notebook(
        _nb(_cell(1, _html(table)))))
    assert pg.evaluate("""()=>['thead th:last-child','td'].map(q=>
      getComputedStyle(document.querySelector('.rich '+q)).textAlign)""") \
        == ["right", "right"]
    c.close()
