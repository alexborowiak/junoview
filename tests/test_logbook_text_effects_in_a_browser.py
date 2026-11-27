# ruff: noqa: F811
"""Text effects in a logbook, in a browser.

Character spacing, outline, shadow and glow, as on a slide's text. Driven:

* Home > Effects on a logbook's highlighted text, which stays highlighted
  while the panel is used; presets, a slider dragged (one step), a number, a
  colour; the text's own undo; the word the caret is in; a citation, and
  table cells; Clear formatting; a text box on the page;
* drawn in the column, on the printed page, in the Pages pane's pictures and
  in a slide's thumbnail, at the size of each;
* Word's own effects both ways: ours written and read, a file's read with its
  theme's colours and its character style's;
* the ribbon at 1300, 1200 and 1100 pixels: nothing folds for the new button.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import io
import json
import os
import time
import xml.dom.minidom
import zipfile
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)
from test_logbook_word_features_in_a_browser import _new_logbook
from test_text_effects_in_a_browser import _t
from test_word_fonts_links_and_styles_in_a_browser import _import

site = _word.site
page = _word.page

RED = {"w": 1.5, "c": "#e5484d"}
THIN = {"w": 0.45, "c": "#e5484d"}
W14 = "http://schemas.microsoft.com/office/word/2010/wordml"
FLOW = "SemApp.deckPres().flow.html"


def _hl(pg, p, s, e):
    """the characters s to e of paragraph p, highlighted"""
    pg.evaluate("""([p,s,e])=>{const el=document.querySelectorAll(
      '.lb-body.lb-live .lb-tx>p')[p];const w=document.createTreeWalker(el,4);
      let n,at=0,g=false;const r=document.createRange();
      while((n=w.nextNode())){const l=n.nodeValue.length;
        if(!g&&s<at+l){r.setStart(n,s-at);g=true;}
        if(g&&e<=at+l){r.setEnd(n,e-at);break;}at+=l;}
      const q=getSelection();q.removeAllRanges();q.addRange(r);}""", [p, s, e])
    time.sleep(0.2)


def _sel(pg):
    return pg.evaluate("getSelection().toString()")


def _open(pg, tab=""):
    pg.evaluate("document.getElementById('rbn-tab-home').click()")
    time.sleep(0.2)
    pg.click("#lb-tfx")
    time.sleep(0.3)
    assert pg.evaluate("!document.getElementById('fmt-tfx-menu').hidden")
    if tab:
        pg.click(f"#tfx-tab-{tab}")
        time.sleep(0.15)


def _shut(pg):
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    assert pg.evaluate("document.getElementById('fmt-tfx-menu').hidden")


def _runs(pg):
    return [tuple(x) for x in pg.evaluate("""()=>{
      const t=document.createElement('template');
      t.innerHTML=SemApp.deckPres().flow.html||'';
      return [...t.content.querySelectorAll('[data-tfx]')].map(e=>
        [e.textContent,JSON.parse(e.dataset.tfx)]);}""")]


def _shot(pg, name):
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        pg.screenshot(path=str(Path(os.environ["JUNOVIEW_SHOT_DIR"]) / name))


def _flushed(pg, words):
    pg.wait_for_function("w=>(SemApp.deckPres().flow.html||'').includes(w)",
                         arg=words, timeout=8000)


def test_the_highlighted_words_and_their_undo(page):
    pg, _, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Water leaves the sea by evaporation and comes back.")
    time.sleep(0.5)
    _hl(pg, 0, 24, 35)
    _open(pg, "ol")
    assert "evaporation" in pg.evaluate(
        "document.querySelector('.tfx-who').textContent")
    pg.click("#tfx-ol-medium")
    time.sleep(0.3)
    assert _sel(pg) == "evaporation"
    # (a page's words are 11 points: the presets are smaller than a slide's)
    assert _runs(pg) == [("evaporation", {"tol": {"w": 0.45, "c": "@accent"}})]
    assert pg.evaluate("document.getElementById('tfx-ol-medium')"
                       ".getAttribute('aria-pressed')") == "true"
    # a colour of its own, from the panel's colour
    pg.click("#tfx-ol-col")
    time.sleep(0.3)
    pg.fill("#cp-hex", "#e5484d")
    pg.evaluate("document.getElementById('cp-apply').click()")
    time.sleep(0.4)
    assert _runs(pg) == [("evaporation", {"tol": THIN})], _runs(pg)
    # a slider dragged: the words change as it moves, and it is one step
    pg.click("#tfx-tab-sp")
    time.sleep(0.2)
    r = pg.evaluate("(()=>{const r=document.getElementById('tfx-chs')"
                    ".getBoundingClientRect();return [r.x,r.y+r.height/2,"
                    "r.width]})()")
    steps = "document.querySelector('.lb-live .lb-tx').__jvJ.st.length"
    had = pg.evaluate(steps)
    pg.mouse.move(r[0] + r[2] * 0.25, r[1])
    pg.mouse.down()
    pg.mouse.move(r[0] + r[2] * 0.6, r[1], steps=6)
    time.sleep(0.1)
    mid = pg.evaluate("getComputedStyle(document.querySelector('.lb-live "
                      ".lb-tx [data-tfx]')).letterSpacing")
    pg.mouse.up()
    time.sleep(0.3)
    assert mid != "normal" and float(mid[:-2]) > 0.5, mid
    assert pg.evaluate(steps) == had + 1
    got = dict(_runs(pg))["evaporation"]
    assert got["tol"] == THIN and got["chs"] > 0.1, got
    _shot(pg, "lbfx-panel.png")
    # ...and the words are still the ones (the slider had the focus)
    _shut(pg)
    assert _sel(pg) == "evaporation"
    assert pg.evaluate("document.activeElement.classList.contains('lb-tx')")
    # typed on: the caret is in the words as ever
    pg.keyboard.press("Control+z")
    time.sleep(0.2)
    assert pg.evaluate("[...document.querySelectorAll('.lb-live .lb-tx "
                       "[data-tfx]')].map(e=>e.dataset.tfx)") == [
        json.dumps({"tol": THIN}, separators=(",", ":"))]
    pg.keyboard.press("Control+z")
    pg.keyboard.press("Control+z")
    time.sleep(0.3)
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-tx "
                       "[data-tfx]').length") == 0
    pg.keyboard.press("Control+y")
    time.sleep(0.2)
    assert pg.evaluate("document.querySelectorAll('.lb-live .lb-tx "
                       "[data-tfx]').length") == 1
    assert not errors, errors


def test_the_carets_word_a_number_and_clear(page):
    pg, _, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Water leaves the sea.")
    time.sleep(0.5)
    _hl(pg, 0, 8, 8)
    pg.evaluate("getSelection().collapseToStart()")
    _open(pg, "gl")
    assert _sel(pg) == "leaves"                  # the word the caret is in
    pg.click("#tfx-gl-medium")
    time.sleep(0.3)
    assert _runs(pg)[0][0] == "leaves" and _runs(pg)[0][1]["tgl"]["b"] > 1
    # a number typed (in points, at the size of the words: 11 pt)
    pg.click("#tfx-tab-sp")
    time.sleep(0.2)
    pg.evaluate("""()=>{const i=document.getElementById('tfx-chs-n')
      ||document.querySelector('#tfx-sec-sp input[type=number]');
      i.focus();i.select();}""")
    pg.keyboard.type("1.1")
    pg.keyboard.press("Enter")
    time.sleep(0.4)
    got = _runs(pg)[0][1]
    assert abs(got["chs"] - 0.1) < 0.005, got
    _shut(pg)
    assert _sel(pg) == "leaves"
    # off the words: a click elsewhere in the text leaves the column right
    pg.evaluate("document.getElementById('fmt-clear').click()")
    time.sleep(0.4)
    assert _runs(pg) == [], _runs(pg)
    # no word under the caret: said, and nothing opens
    pg.keyboard.press("End")
    pg.keyboard.type(" ")
    time.sleep(0.2)
    pg.click("#lb-tfx")
    time.sleep(0.3)
    assert "Highlight words" in pg.evaluate(
        "document.getElementById('deck-toast').textContent")
    assert pg.evaluate("document.getElementById('fmt-tfx-menu').hidden")
    assert not errors, errors


def test_a_press_elsewhere_leaves_the_text_as_it_should(page):
    pg, _, errors = page
    _new_logbook(pg)
    pg.keyboard.type("One two three")
    time.sleep(0.5)
    _hl(pg, 0, 4, 7)
    _open(pg, "sh")
    pg.click("#tfx-sh-soft")
    time.sleep(0.2)
    # a slider has the focus, and the title's box is pressed
    pg.evaluate("document.getElementById('tfx-sh-b').focus()")
    pg.mouse.click(660, 780)
    time.sleep(0.5)
    assert pg.evaluate("document.getElementById('fmt-tfx-menu').hidden")
    assert _runs(pg) == [("two", {"tsh": {"ang": 90, "d": 1, "b": 2,
                                          "a": 0.5}})]
    live = pg.evaluate("(()=>{const t=document.querySelector('.lb-live .lb-tx')"
                       ";return [!!t.__tfxHold,t.isConnected];})()")
    assert live == [False, True]
    assert not errors, errors


def test_a_citation_a_table_and_a_text_box(page):
    pg, _, errors = page
    _new_logbook(pg)
    pg.evaluate("""()=>{const p=SemApp.deckPres();
      p.bib={doe2019:{type:'article',author:'Doe, A.',year:'2019',
        title:'Ice'}};}""")
    pg.keyboard.type("As shown [@doe2019] before.")
    time.sleep(0.6)
    # all of it highlighted: the citation is in the span, whole
    pg.keyboard.press("Control+a")
    time.sleep(0.2)
    _open(pg, "ol")
    pg.click("#tfx-ol-thin")
    time.sleep(0.4)
    _shut(pg)
    html = pg.evaluate(FLOW)
    assert "[@doe2019]" in html and html.count("data-tfx") >= 1, html
    assert pg.evaluate("""()=>{const t=document.createElement('template');
      t.innerHTML=SemApp.deckPres().flow.html;
      return [...t.content.querySelectorAll('[data-tfx]')].map(e=>
        e.textContent).join('');}""") == "As shown [@doe2019] before."
    # some cells of a table: each of theirs, and no other cell
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.evaluate("document.getElementById('rbn-tab-images').click()")
    pg.evaluate("document.getElementById('lb-tbl').click()")
    time.sleep(0.2)
    pg.evaluate("document.querySelector('.lb-tblg-c[data-r=\"2\"]"
                "[data-c=\"3\"]').click()")
    time.sleep(0.5)
    for w in ("a1", "b1", "c1", "a2", "b2", "c2"):
        pg.keyboard.type(w)
        pg.keyboard.press("Tab") if w != "c2" else None
    time.sleep(0.4)
    pg.evaluate("""()=>{const c=[...document.querySelectorAll(
      '.lb-live .lb-tx span[data-td]')];const r=document.createRange();
      r.setStart(c[1],0);r.setEnd(c[5],c[5].childNodes.length);
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""")
    time.sleep(0.3)
    _open(pg, "gl")
    pg.click("#tfx-gl-small")
    time.sleep(0.4)
    _shut(pg)
    cells = pg.evaluate("[...document.querySelectorAll('.lb-live .lb-tx "
                        "span[data-td]')].filter(c=>c.querySelector("
                        "'[data-tfx*=tgl]')).map(c=>c.textContent)")
    assert cells == ["b1", "c1", "b2", "c2"], cells
    assert not errors, errors


def test_it_is_drawn_on_every_surface(page):
    pg, _, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Plain words then outlined words here.")
    time.sleep(0.5)
    _hl(pg, 0, 17, 31)
    _open(pg, "ol")
    pg.click("#tfx-ol-thick")
    time.sleep(0.3)
    _shut(pg)
    _flushed(pg, "data-tfx")
    # 0.9 px of a page 720 tall, on this paper (A4's 1123 px at its own size)
    px = "getComputedStyle({}).webkitTextStrokeWidth"
    live = pg.evaluate(px.format(
        "document.querySelector('.lb-live .lb-tx [data-tfx]')"))
    assert abs(float(live[:-2]) - 0.9 * 1123 / 720) < 0.1, live
    pg.evaluate("SemDeckPrintRoot()")
    out = pg.evaluate(px.format(
        "document.querySelector('#print-root [data-tfx]')"))
    assert abs(float(out[:-2]) - float(live[:-2])) < 0.05, out
    pg.evaluate("document.getElementById('print-root').remove()")
    # the Pages pane's picture of the page
    pg.keyboard.press("End")
    time.sleep(1.5)
    mini = pg.evaluate("[...document.querySelectorAll('.mini-tx [data-tfx]')]"
                       ".map(e=>[e.textContent,getComputedStyle(e)"
                       ".webkitTextStrokeWidth])")
    assert mini and mini[0][0] == "outlined words", mini
    assert 0 < float(mini[0][1][:-2]) < 2, mini
    _shot(pg, "lbfx-drawn.png")
    assert not errors, errors


def test_a_slides_thumbnail_draws_some_words_effects(open_deck):
    tfx = json.dumps({"tol": RED}).replace('"', "&quot;")
    gl = json.dumps({"tgl": {"b": 10, "a": 0.6, "c": "#f0a848"}}).replace(
        '"', "&quot;")
    pg = open_deck([{"layout": "blank", "sid": "s0", "bg": "#ffffff", "annots": [
        _t("Some outlined words", 6,
           html=f'<p>Some <span data-tfx="{tfx}">outlined</span> words</p>'),
        _t("One\nTwo", 30, html='<p data-list="bullet">One</p><p data-list='
           f'"bullet">Two <span data-tfx="{gl}">glows</span></p>'),
        _t("Plain", 60),
        {"k": "image", "x": 85, "y": 80, "w": 10, "h": 17, "src": SQUARE}]}])
    got = pg.evaluate("""()=>[...document.querySelectorAll('#film-list .mini-tx')]
      .map(t=>[t.textContent,[...t.querySelectorAll('span')].map(s=>[
        s.textContent,getComputedStyle(s).webkitTextStrokeWidth!=='0px',
        getComputedStyle(s).textShadow!=='none'])])""")
    assert got[0] == ["Some outlined words", [["outlined", True, False]]], got
    assert got[1][0] == "• One\n• Two glows", got
    assert got[1][1] == [["glows", False, True]], got
    assert got[2] == ["Plain", []], got
    _shot(pg, "lbfx-thumbs.png")


WNS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
       f'xmlns:w14="{W14}" xmlns:mc="http://schemas.openxmlformats.org/markup-'
       'compatibility/2006" mc:Ignorable="w14"')
THEME = ('<?xml version="1.0"?><a:theme xmlns:a="http://schemas.openxmlformats.'
         'org/drawingml/2006/main" name="x"><a:themeElements><a:clrScheme '
         'name="x"><a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>'
         '<a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1><a:accent1>'
         '<a:srgbClr val="4472C4"/></a:accent1></a:clrScheme></a:themeElements>'
         "</a:theme>")


def _run(words, pr):
    return (f"<w:r><w:rPr>{pr}</w:rPr><w:t xml:space=\"preserve\">{words}"
            "</w:t></w:r>")


BODY = "<w:p>" + "".join([
    _run("Plain ", ""),
    _run("outlined ", '<w14:textOutline w14:w="11684"><w14:solidFill>'
         '<w14:srgbClr w14:val="E5484D"/></w14:solidFill></w14:textOutline>'),
    _run("glowing ", '<w14:glow w14:rad="63500"><w14:schemeClr '
         'w14:val="accent1"><w14:alpha w14:val="60000"/></w14:schemeClr>'
         "</w14:glow>"),
    _run("shadowed ", '<w14:shadow w14:blurRad="38100" w14:dist="38100" '
         'w14:dir="2700000" w14:sx="100000" w14:sy="100000" w14:kx="0" '
         'w14:ky="0" w14:algn="tl"><w14:srgbClr w14:val="000000"><w14:alpha '
         'w14:val="57000"/></w14:srgbClr></w14:shadow>'),
    _run("spaced ", '<w:spacing w:val="22"/><w:sz w:val="22"/>'),
    _run("filled ", '<w14:textFill><w14:solidFill><w14:schemeClr '
         'w14:val="accent1"/></w14:solidFill></w14:textFill>'),
    _run("styled", '<w:rStyle w:val="Fancy"/>')]) + "</w:p>"
STYLES = (f'<?xml version="1.0"?><w:styles {WNS}><w:docDefaults><w:rPrDefault>'
          '<w:rPr><w:sz w:val="22"/></w:rPr></w:rPrDefault></w:docDefaults>'
          '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name '
          'w:val="Normal"/></w:style><w:style w:type="character" w:styleId='
          '"Fancy"><w:name w:val="Fancy"/><w:rPr><w14:glow w14:rad="25400">'
          '<w14:srgbClr w14:val="00FF00"/></w14:glow></w:rPr></w:style>'
          "</w:styles>")


def _docx():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("word/document.xml", f'<?xml version="1.0"?><w:document {WNS}>'
                   f'<w:body>{BODY}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
                   "</w:sectPr></w:body></w:document>")
        z.writestr("word/styles.xml", STYLES)
        z.writestr("word/theme/theme1.xml", THEME)
    return b.getvalue()


def test_words_own_effects_come_in_and_go_out(page, tmp_path):
    pg, _, errors = page
    _import(pg, _docx())
    u = 841.9 / 720                     # points to one of the page's 720ths
    runs = dict((w.strip(), fx) for w, fx in _runs(pg))
    assert runs["outlined"] == {"tol": {"w": round(0.92 / u, 2),
                                        "c": "#e5484d"}}, runs
    assert runs["glowing"]["tgl"]["c"] == "#4472c4"      # the theme's accent
    assert abs(runs["glowing"]["tgl"]["b"] - 5 / u) < 0.02
    assert runs["glowing"]["tgl"]["a"] == 0.4            # 60% shows through
    sh = runs["shadowed"]["tsh"]
    assert sh["ang"] == 45 and sh["a"] == 0.43 and "c" not in sh
    assert abs(sh["d"] - 3 / u) < 0.02 and abs(sh["b"] - 3 / u) < 0.02
    assert runs["spaced"] == {"chs": 0.1}                # 1.1 pt at 11 pt
    assert runs["styled"]["tgl"]["c"] == "#00ff00"       # its character style
    assert "filled" not in runs
    assert 'color:#4472c4' in pg.evaluate(FLOW).replace(" ", "") or \
        "rgb(68, 114, 196)" in pg.evaluate(FLOW)
    # out as Word's own, in Word's order, a reader without them told so
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-docx').click()")
    data = Path(dl.value.path()).read_bytes()
    if os.environ.get("JUNOVIEW_SHOT_DIR"):
        (Path(os.environ["JUNOVIEW_SHOT_DIR"]) / "lbfx.docx").write_bytes(data)
    z = zipfile.ZipFile(io.BytesIO(data))
    doc = z.read("word/document.xml").decode("utf-8")
    xml.dom.minidom.parseString(doc.encode("utf-8"))
    assert f'xmlns:w14="{W14}"' in doc and 'mc:Ignorable="w14"' in doc
    at = doc.index("<w:t xml:space=\"preserve\">glowing")
    pr = doc[doc[:at].rindex("<w:r>"):at]
    assert '<w14:alpha w14:val="60000"/>' in pr and 'w14:val="4472C4"' in pr
    at = doc.index("<w:t xml:space=\"preserve\">spaced")
    pr = doc[doc[:at].rindex("<w:r>"):at]
    assert '<w:spacing w:val="22"/>' in pr, pr
    # ...and again here the same
    was = _runs(pg)
    _import(pg, data)
    again = _runs(pg)
    assert [w for w, _ in again] == [w for w, _ in was]
    for (_, a), (_, b) in zip(again, was, strict=True):
        assert a.keys() == b.keys()
        for k in a:
            if isinstance(a[k], dict):
                for q in a[k]:
                    if isinstance(a[k][q], (int, float)):
                        assert abs(a[k][q] - b[k][q]) < 0.03, (k, q, a, b)
                    else:
                        assert a[k][q] == b[k][q]
            else:
                assert abs(a[k] - b[k]) < 0.005
    assert not errors, errors


def test_the_ribbon_folds_nothing_for_the_door(page):
    pg, _, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Words to dress.")
    time.sleep(0.5)
    # what folded before the door came: Clipboard, and at 1100 Styles
    for w, folded in ((1300, {"Clipboard"}), (1200, {"Clipboard"}),
                      (1100, {"Clipboard", "Styles"})):
        pg.set_viewport_size({"width": w, "height": 800})
        time.sleep(0.8)
        pg.evaluate("document.getElementById('rbn-tab-home').click()")
        time.sleep(0.6)
        got = pg.evaluate("""(()=>{const b=document.getElementById('edit-tools');
          return [b.scrollWidth<=b.clientWidth+1,b.offsetHeight,
            [...b.querySelectorAll('.rbn-grp.rbn-folded')].filter(g=>
              g.offsetParent).map(g=>g.querySelector('.rbn-lab').textContent),
            !!document.getElementById('lb-tfx').offsetParent];})()""")
        assert got[0] and got[1] < 100 and got[3], (w, got)
        assert set(got[2]) == folded, (w, got)
        _shot(pg, f"lbfx-ribbon-{w}.png")
    assert not errors, errors


if __name__ == "__main__":
    pytest.main([__file__, "-q"])
