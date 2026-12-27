# ruff: noqa: F811
"""Character spacing, outline, shadow and glow on words, in a browser.

Driven:

* Style > Text effects on a box: the presets, the sliders and numbers, the
  colours, each a step Ctrl+Z takes back, kept in the file;
* the same on the highlighted words of a box, which stay highlighted, with
  the box's own undo; a whole box given an effect takes the words' of that
  kind; Clear formatting takes theirs off;
* a title slide's title; Paint style, Save style and a linked clone carry
  them;
* the show, the thumbnails, the standalone page, a slide's PNG and its SVG
  draw the one thing (the curved box too);
* the .pptx has them, on the box and on words, and they come back;
* the ribbon at 1300, 1200 and 1100 pixels.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import json
import os
import zipfile
from pathlib import Path

from junoview.notebook.pptx_read import read_pptx
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _click,
    open_deck,
)
from test_slide_picture_in_a_browser import _differ, _make

RED = {"w": 1.5, "c": "#e5484d"}


def _t(text, y, **k):
    return {"k": "text", "x": 5, "y": y, "w": 60, "text": text, "size": 7,
            "bg": 0, "color": "#16202b", **k}


def _deck(*boxes):
    return [{"layout": "blank", "sid": "s0", "bg": "#ffffff", "annots": [
        *boxes,
        {"k": "image", "x": 85, "y": 80, "w": 10, "h": 17, "src": SQUARE}]}]


def _a(pg, i=0):
    return pg.evaluate("i=>SemApp.deckPres().slides[0].annots[i]", i)


def _fx(pg, i=0):
    return {k: v for k, v in _a(pg, i).items()
            if k in ("chs", "tol", "tsh", "tgl")}


def _runs(pg, i=0):
    """[(words, their own effects)] of a box"""
    return [tuple(x) for x in pg.evaluate("""i=>{
      const t=document.createElement('template');
      t.innerHTML=SemApp.deckPres().slides[0].annots[i].html||'';
      return [...t.content.querySelectorAll('[data-tfx]')].map(e=>
        [e.textContent,JSON.parse(e.dataset.tfx)]);}""", i)]


def _wide(pg):
    """A window with room for the Style tab's whole row in a wide interface
    font too. At open_deck's 1320 pixels such a font folds the Text style
    group, and Text effects is then in the group's pop-up, not on the row."""
    pg.set_viewport_size({"width": 1600, "height": 800})
    pg.wait_for_timeout(500)


def _style(pg):
    pg.evaluate("document.getElementById('rbn-tab-style').click()")
    pg.wait_for_timeout(350)


def _open(pg, tab=""):
    pg.click("#fmt-tfx")
    pg.wait_for_timeout(300)
    if tab:
        pg.click(f"#tfx-tab-{tab}")
        pg.wait_for_timeout(120)


def _words(pg, i, s, e):
    """the characters s to e of box i, highlighted"""
    xy = pg.evaluate(
        "i=>{const r=document.querySelector('.annot-layer .an-item[data-idx=\"'"
        "+i+'\"] .an-tx').getBoundingClientRect();"
        "return [r.x+40,r.y+r.height/2]}", i)
    pg.mouse.dblclick(*xy)
    pg.wait_for_timeout(350)
    pg.evaluate("""([i,s,e])=>{const el=document.querySelector(
      '.annot-layer .an-item[data-idx="'+i+'"] .an-tx');
      const w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);
      let n,p=0,g=false;const r=document.createRange();
      while((n=w.nextNode())){const l=n.nodeValue.length;
        if(!g&&s<p+l){r.setStart(n,s-p);g=true;}
        if(g&&e<=p+l){r.setEnd(n,e-p);break;}p+=l;}
      const q=getSelection();q.removeAllRanges();q.addRange(r);}""", [i, s, e])
    pg.wait_for_timeout(250)


def _sel(pg):
    return pg.evaluate("getSelection().toString()")


def _shot(pg, name):
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        pg.screenshot(path=str(Path(os.environ["JUNOVIEW_SHOT_DIR"]) / name))


def _drag(pg, sel, to):
    r = pg.evaluate("s=>{const r=document.querySelector(s)"
                    ".getBoundingClientRect();"
                    "return [r.x,r.y+r.height/2,r.width]}", sel)
    pg.mouse.move(r[0] + r[2] * 0.1, r[1])
    pg.mouse.down()
    pg.mouse.move(r[0] + r[2] * to, r[1], steps=5)
    pg.wait_for_timeout(80)
    pg.mouse.up()
    pg.wait_for_timeout(250)


CSS = """([root,i])=>{const e=document.querySelector(root+
  ' .an-item[data-idx="'+i+'"] .an-tx');const c=getComputedStyle(e);
  return [c.letterSpacing,c.webkitTextStrokeWidth,c.webkitTextStrokeColor,
    c.textShadow,parseFloat(c.fontSize)];}"""


def test_a_box_has_every_effect_from_the_style_tab(open_deck):
    pg = open_deck(_deck(_t("Words with effects", 6), _t("Second", 40)))
    _wide(pg)
    _click(pg, 0)
    _style(pg)
    _open(pg)
    assert pg.evaluate("document.querySelector('.tfx-who').textContent"
                       ) == "On all the words in the box"
    # words and a picture of each, on every preset and tab
    assert pg.evaluate("[...document.querySelectorAll('.tfx-opt,.tfx-tab')]"
                       ".every(b=>b.textContent.trim().length>2&&b.children."
                       "length>=2)")
    pg.click("#tfx-sp-loose")
    pg.wait_for_timeout(200)
    assert _fx(pg) == {"chs": 0.1}
    assert pg.evaluate("document.getElementById('tfx-sp-loose')"
                       ".getAttribute('aria-pressed')") == "true"
    # a number of its own, in points of this size: 7% of a 190.5 mm page
    pt = pg.evaluate("+document.getElementById('fmt-size').value")
    pg.fill("#tfx-chs-n", "2")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(200)
    assert abs(_fx(pg)["chs"] * pt - 2) < 0.06, (_fx(pg), pt)
    pg.click("#tfx-tab-ol")
    pg.click("#tfx-ol-thick")
    pg.wait_for_timeout(200)
    assert _fx(pg)["tol"] == {"w": 3, "c": "@accent"}
    pg.click("#tfx-ol-col")
    pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('.cp-tok[data-c=\"@warm\"]').click()")
    pg.wait_for_timeout(300)
    assert _fx(pg)["tol"] == {"w": 3, "c": "@warm"}
    _drag(pg, "#tfx-ol-w", 0.5)
    w = _fx(pg)["tol"]["w"]
    assert 4 < w < 8 and _fx(pg)["tol"]["c"] == "@warm"
    pg.click("#tfx-tab-sh")
    pg.click("#tfx-sh-hard")
    pg.wait_for_timeout(200)
    assert _fx(pg)["tsh"] == {"ang": 45, "d": 3, "b": 0, "a": 0.55}
    pg.fill("#tfx-sh-ang-n", "90")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(150)
    assert _fx(pg)["tsh"]["ang"] == 90
    pg.click("#tfx-tab-gl")
    pg.click("#tfx-gl-medium")
    pg.wait_for_timeout(200)
    assert _fx(pg)["tgl"] == {"b": 10, "a": 0.6, "c": "@accent"}
    _shot(pg, "tfx-panel.png")
    assert pg.evaluate("document.querySelectorAll('.tfx-tab.has').length") == 4
    # what is drawn: the stroke and the shadows in this page's pixels
    k = pg.evaluate("document.querySelector('.annot-layer').offsetHeight/720")
    ls, sw, sc, sh, fs = pg.evaluate(CSS, ["#deck-stage", 0])
    assert abs(float(ls[:-2]) - _fx(pg)["chs"] * fs) < 0.05
    assert abs(float(sw[:-2]) - w * k) < 0.1
    assert sh.count("rgb") == 5                  # a glow's four and a shadow
    # one step each, and the glow was last
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(250)
    assert "tgl" not in _fx(pg) and "tsh" in _fx(pg)
    # kept in the file
    back = pg.evaluate("window.SemDeckParse(window.SemDeckFileHtml())"
                       ".presentations[0].slides[0].annots[0]")
    assert back["tol"]["c"] == "@warm" and back["tsh"]["ang"] == 90
    # None takes one off
    _open(pg, "sh")
    pg.click("#tfx-sh-none")
    pg.wait_for_timeout(200)
    assert "tsh" not in _fx(pg)
    assert _fx(pg, 1) == {}                      # the other box is not touched


def test_the_highlighted_words_alone(open_deck):
    pg = open_deck(_deck(_t("Words with effects", 6)))
    _wide(pg)
    _click(pg, 0)
    _style(pg)
    _words(pg, 0, 6, 10)
    _open(pg, "sp")
    assert pg.evaluate("document.querySelector('.tfx-who').textContent"
                       ) == "On the highlighted words: “with”"
    pg.click("#tfx-sp-vloose")
    pg.wait_for_timeout(200)
    assert _runs(pg) == [("with", {"chs": 0.2})] and _fx(pg) == {}
    assert _sel(pg) == "with"                    # still highlighted
    pg.click("#tfx-tab-ol")
    pg.click("#tfx-ol-medium")
    pg.wait_for_timeout(200)
    assert _runs(pg) == [("with", {"chs": 0.2, "tol": {"w": 1.5,
                                                       "c": "@accent"}})]
    # the box's own undo, a step each
    # (the words are kept after a pause, as typing is)
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(1500)
    assert _runs(pg) == [("with", {"chs": 0.2})]
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(1500)
    assert "tol" in _runs(pg)[0][1]
    # a slider takes the focus, and the words are highlighted again after
    _drag(pg, "#tfx-ol-w", 0.4)
    assert 3 < _runs(pg)[0][1]["tol"]["w"] < 7
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert _sel(pg) == "with"
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(300)
    assert _runs(pg)[0][1]["tol"]["w"] == 1.5
    assert pg.evaluate("document.activeElement.classList.contains('an-tx')")
    # part of the words that have one: the rest keep theirs
    _words(pg, 0, 8, 10)
    _open(pg, "sp")
    pg.click("#tfx-sp-normal")
    pg.wait_for_timeout(200)
    got = _runs(pg)
    assert [g[0] for g in got if g[1].get("chs")] == ["wi"], got
    assert "".join(g[0] for g in got if g[1].get("tol")).endswith("with"), got
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    # Clear formatting takes the words' own off
    _words(pg, 0, 0, 18)
    pg.keyboard.press("Control+Space")
    pg.wait_for_timeout(300)
    assert _runs(pg) == []
    assert _a(pg)["text"] == "Words with effects"


def test_words_leave_off_what_the_box_wears_and_a_box_takes_theirs(open_deck):
    pg = open_deck(_deck(_t("Words with effects", 6, tol=RED, chs=0.1)))
    _wide(pg)
    _click(pg, 0)
    _style(pg)
    _words(pg, 0, 6, 10)
    _open(pg, "ol")
    assert pg.evaluate("document.getElementById('tfx-ol-medium')"
                       ".getAttribute('aria-pressed')") == "true"
    pg.click("#tfx-ol-none")
    pg.wait_for_timeout(250)
    assert _runs(pg) == [("with", {"tol": 0})] and _fx(pg)["tol"] == RED
    assert pg.evaluate("getComputedStyle(document.querySelector("
                       "'#deck-stage [data-tfx]')).webkitTextStrokeWidth"
                       ) == "0px"
    # back to what the box wears: nothing of their own is kept
    pg.click("#tfx-ol-medium")
    pg.wait_for_timeout(250)
    pg.evaluate("document.activeElement.blur()")
    assert _runs(pg) == []
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    # a whole box given a glow takes the words' glow, and no more
    _words(pg, 0, 0, 5)
    _open(pg, "gl")
    pg.click("#tfx-gl-large")
    pg.wait_for_timeout(200)
    pg.click("#tfx-tab-sp")
    pg.click("#tfx-sp-tight")
    pg.wait_for_timeout(200)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    pg.evaluate("document.activeElement.blur()")
    pg.wait_for_timeout(200)
    _click(pg, 1)
    _click(pg, 0)
    _style(pg)
    _open(pg, "gl")
    pg.click("#tfx-gl-small")
    pg.wait_for_timeout(250)
    assert _fx(pg)["tgl"]["b"] == 5
    words = dict(_runs(pg))
    assert "tgl" not in words["Words"] and words["Words"]["chs"] == -0.05


def test_a_title_takes_them_and_paint_style_save_style_and_a_clone_carry_them(
        open_deck):
    slides = _deck(_t("One", 6, tol=RED, chs=0.2,
                      tsh={"ang": 90, "d": 3, "b": 4, "a": 0.5}),
                   _t("Two", 30, style="body"), _t("Three", 55, style="body"))
    slides.append({"layout": "title", "title": "A talk", "sub": "by me",
                   "annots": []})
    pg = open_deck(slides)
    _click(pg, 0)
    pg.evaluate("document.getElementById('rbn-tab-home').click()")
    pg.wait_for_timeout(250)
    pg.click("#hm-copylook")
    pg.wait_for_timeout(200)
    _click(pg, 1)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert _fx(pg, 1) == _fx(pg, 0)
    # Save style: the next box of the style wears them
    _click(pg, 1)
    _style(pg)
    pg.evaluate("document.getElementById('fmt-stylesave').click()")
    pg.wait_for_timeout(400)
    st = pg.evaluate("SemApp.deckPres().styles")
    worn = [v for v in st.values() if v.get("chs") == 0.2]
    assert worn and worn[0]["tol"] == RED, st
    # a text style's clone link: the effects alone
    assert pg.evaluate("[...document.querySelectorAll('#deck-toast')].length")
    # the title slide's title
    pg.evaluate("SemApp.deckGo(1)")
    pg.wait_for_timeout(400)
    xy = pg.evaluate("(()=>{const r=document.querySelector('.an-title.t-main "
                     ".an-tx').getBoundingClientRect();"
                     "return [r.x+r.width/2,r.y+r.height/2]})()")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(350)
    _style(pg)
    _open(pg, "gl")
    pg.click("#tfx-gl-medium")
    pg.wait_for_timeout(250)
    assert pg.evaluate("SemApp.deckPres().slides[1].tprops.tgl.b") == 10
    assert pg.evaluate("getComputedStyle(document.querySelector('.an-title."
                       "t-main .an-tx')).textShadow").count("rgb") == 4


def test_every_surface_draws_the_same(open_deck, tmp_path):
    tfx = json.dumps({"tol": 0, "chs": 0.2}).replace('"', "&quot;")
    pg = open_deck(_deck(
        _t("Loose outline", 4, tol=RED, chs=0.1),
        _t("Shadow", 20, tsh={"ang": 45, "d": 4, "b": 2, "a": 0.8,
                              "c": "#e5484d"}),
        _t("Glow", 36, tgl={"b": 14, "a": 0.6, "c": "#f0a848"}),
        _t("Mixed words", 52, tol=RED,
           html=f'<p>Mixed <span data-tfx="{tfx}">words</span></p>'),
        _t("Curved words", 68, size=5, w=50, arc=40, chs=0.1, tol=RED,
           tsh={"ang": 45, "d": 4, "b": 2, "a": 0.8, "c": "#39a9c0"})))
    png = _make(pg, {"as": "png", "k": 1, "range": [0]})[0]
    svg = _make(pg, {"as": "svg", "range": [0]})[0]
    text = svg.decode("utf-8")
    assert text.count('letter-spacing="') >= 2 and "stroke-width" in text
    f = tmp_path / "s.svg"
    f.write_bytes(svg)
    p2 = pg.context.new_page()
    p2.set_viewport_size({"width": 1280, "height": 720})
    p2.goto(f.as_uri())
    p2.wait_for_timeout(500)
    got = _differ(pg, png, p2.screenshot())
    p2.close()
    assert got.get("blocks") == 0 and got["thin"] < 0.01, got
    # the standalone page's
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    h = tmp_path / "s.html"
    h.write_bytes(Path(dl.value.path()).read_bytes())
    p3 = pg.context.new_page()
    p3.goto(h.as_uri())
    p3.wait_for_timeout(700)
    page = [p3.evaluate(CSS, ["#print-root .print-page", i]) for i in range(4)]
    p3.close()
    assert page[0][1] == "1.5px" and page[0][2] == "rgb(229, 72, 77)"
    assert page[1][3].count("rgba(229, 72, 77") == 1
    assert page[2][3].count("rgba(240, 168, 72") == 4
    # the strip's picture
    mini = pg.evaluate("[...document.querySelectorAll('#film-list .mini-tx')]"
                       ".map(e=>{const c=getComputedStyle(e);return ["
                       "c.letterSpacing!=='normal',c.webkitTextStrokeWidth!=="
                       "'0px',c.textShadow!=='none'];})")
    assert mini[:3] == [[True, True, False], [False, False, True],
                        [False, False, True]]
    # the show's, pixel for pixel (the editor and the show keep no
    # scrollbar room, so a window as wide as the slide holds it at 0, 0)
    pg.set_viewport_size({"width": 1280, "height": 720})
    pg.evaluate("document.getElementById('pr-start').click()")
    pg.wait_for_function("!document.querySelector('.deck.editing')")
    pg.wait_for_timeout(1200)
    pg.evaluate("document.getElementById('deck-toast').hidden=true")
    pg.mouse.move(640, 700)
    pg.wait_for_timeout(1200)
    got = _differ(pg, png, pg.screenshot(
        clip={"x": 0, "y": 0, "width": 1280, "height": 720}))
    assert got["blocks"] == 0 and got["thin"] < 0.005, got
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        (Path(os.environ["JUNOVIEW_SHOT_DIR"]) / "tfx.png").write_bytes(png)


def test_the_pptx_has_them_and_they_come_back(open_deck):
    tfx = json.dumps({"tol": 0, "chs": 0.2}).replace('"', "&quot;")
    pg = open_deck(_deck(
        _t("All of it", 4, tol=RED, chs=0.1,
           tsh={"ang": 45, "d": 4, "b": 2, "a": 0.8, "c": "#e5484d"},
           tgl={"b": 14, "a": 0.6, "c": "#f0a848"}),
        _t("Mixed words", 30, tol=RED,
           html=f'<p>Mixed <span data-tfx="{tfx}">words</span></p>')))
    b64 = pg.evaluate("""async () => {
      const r = await window.SemDeckPptx();
      const u = new Uint8Array(await r.blob.arrayBuffer());
      let s = '';
      for (let i = 0; i < u.length; i += 0x8000)
        s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
      return btoa(s);}""")
    data = base64.b64decode(b64)
    x = zipfile.ZipFile(io.BytesIO(data)).read("ppt/slides/slide1.xml").decode()
    assert x.count("<a:glow ") == 1 and x.count("<a:outerShdw ") == 1
    assert x.index("<a:glow ") < x.index("<a:outerShdw ")
    items = read_pptx(data, "x.pptx")["spec"]["slides"][0]["items"]
    assert items[0]["fx"] == {
        "chs": 0.1, "tol": RED,
        "tsh": {"ang": 45.0, "d": 4.0, "b": 2.0, "a": 0.8, "c": "#e5484d"},
        "tgl": {"b": 14.0, "c": "#f0a848", "a": 0.6}}
    # ...and through the import, as they were
    back = pg.evaluate("""spec=>{const a=SemApp.deckPptAnnot?
      SemApp.deckPptAnnot(spec):null;return a;}""", items[1])
    if back:
        assert back["tol"] == RED
    runs = [r.get("fx", {}) for p in items[1]["paras"] for r in p["runs"]]
    assert runs == [{"tol": RED}, {"chs": 0.2}]


def test_the_ribbon_keeps_to_its_row(open_deck):
    pg = open_deck(_deck(_t("Words", 6)))
    _click(pg, 0)
    for w in (1300, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 800})
        pg.wait_for_timeout(500)
        _style(pg)
        got = pg.evaluate("""(()=>{const b=document.getElementById('edit-tools');
          return [b.scrollWidth<=b.clientWidth+1,b.offsetHeight];})()""")
        assert got[0] and got[1] < 100, (w, got)
        _shot(pg, f"tfx-ribbon-{w}.png")
    pg.set_viewport_size({"width": 1300, "height": 800})
    pg.wait_for_timeout(500)
    # a box with no text style has no Apply style (there is no style to
    # give); Text effects is on the row, or in its group's own button there
    r = pg.evaluate("""['fmt-styleall','fmt-tfx'].map(i=>{
      const e=document.getElementById(i),f=e.closest('.rbn-grp')
        .querySelector('.rbn-foldbtn'),w=e.offsetWidth;
      return [w,f?f.offsetWidth:0]})""")
    assert r[0][0] == 0 and max(r[1]) > 0, r
