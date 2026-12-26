# ruff: noqa: F811
"""The end of a show, and what a file made from a presentation holds.

* past the last slide the presenter window says so, and it closes with the
  show;
* the show's map leaves out what only you may see, and 0 is the text size
  back to 100%;
* a handout's pages have their own slide's number and notes;
* with nothing to show, an export says so and makes no file;
* a large picture keeps its full-size original through Undo and Redo;
* a .pptx holds a linked picture, or says that it could not be read;
* what is tied to a chart's series, and what leaves on a click, does so in
  PowerPoint too, under its own name.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import re
import struct
import xml.etree.ElementTree as ET
import zipfile

import pytest

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)
from test_presenter_clicks_and_tools_in_a_browser import (
    open_presenter,
    start_show,
    text,
)

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"


def _t(words, y, **more):
    return {"k": "text", "x": 5, "y": y, "w": 60, "text": words, **more}


def _deck(**second):
    return [
        {"layout": "blank", "sid": "s0", "notes": "First notes", "annots": [
            {"k": "image", "x": 76, "y": 6, "w": 10, "h": 17.78, "src": SQUARE},
            _t("Opening", 10), _t("For my eyes", 30, priv=1),
            _t("On a click", 50, anim={"type": "appear", "order": 1})]},
        {"layout": "blank", "sid": "s1", "notes": "Second notes",
         "annots": [_t("Second", 10)], **second},
        {"layout": "blank", "sid": "s2", "notes": "Third notes",
         "annots": [_t("Third", 10)]}]


#: the file the page hands to the local app, kept instead of written
CAUGHT = """()=>{const f=window.fetch;window.__exp=[];
  window.fetch=function(u,o){if(!String(u).includes('/api/export'))
      return f.apply(this,arguments);
    window.__exp.push(JSON.parse(o.body).b64);
    return Promise.resolve(new Response('{"ok":true,"name":"x","path":"x"}',
      {headers:{'Content-Type':'application/json'}}));};
  document.getElementById('mi-pptx').click();}"""


def _pptx(pg):
    """File > PowerPoint, its question answered: the file, and what the
    question said."""
    pg.evaluate(CAUGHT)
    said = ""
    for _ in range(150):
        if pg.evaluate("window.__exp.length"):
            break
        said = pg.evaluate("""()=>{const b=document.getElementById('ask-ok');
          if(!b||!b.offsetParent) return '';
          const t=document.getElementById('ask-dlg').innerText;
          b.click();return t;}""") or said
        pg.wait_for_timeout(200)
    data = base64.b64decode(pg.evaluate("window.__exp[0]"))
    return zipfile.ZipFile(io.BytesIO(data)), said


def test_the_presenter_window_says_the_end_and_goes_with_the_show(open_deck):
    pg = open_deck(_deck(hide=1))
    w = open_presenter(pg)
    start_show(pg)
    for _ in range(3):              # the click, slide 3, the end screen
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(500)
    w.wait_for_timeout(500)
    assert "End of the show" in text(w, "#jvp-now")
    assert text(w, "#jvp-nextlab") == "next leaves the show"
    pg.keyboard.press("ArrowLeft")
    w.wait_for_timeout(700)
    assert "Third" in text(w, "#jvp-now")
    for _ in range(2):
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(500)
    pg.wait_for_function("!document.body.classList.contains('presenting')",
                         timeout=5000)
    pg.wait_for_timeout(700)
    with pytest.raises(Exception):  # noqa: B017 -- the window is gone
        w.evaluate("1")


def test_the_map_of_the_show_keeps_what_only_you_may_see(open_deck):
    """...and 0 on its own is the text size back to 100%, not a slide's
    number."""
    pg = open_deck(_deck())
    said = "document.getElementById('deck-overview').textContent"
    start_show(pg)
    pg.keyboard.press("/")
    pg.wait_for_selector("#deck-overview")
    pg.wait_for_timeout(500)
    assert "Opening" in pg.evaluate(said)
    assert "For my eyes" not in pg.evaluate(said)
    pg.keyboard.press("Escape")
    pg.evaluate("SemDeckTalk.open();SemDeckTalk.zoom(1.5)")
    off = "document.getElementById('talk-reset').disabled"
    assert pg.evaluate(off) is False
    pg.keyboard.press("0")
    pg.wait_for_timeout(300)
    assert pg.evaluate(off) is True


def test_a_handout_s_pages_have_their_own_slides_number_and_notes(open_deck):
    pg = open_deck(_deck(hide=1))
    pg.evaluate("""()=>{window.print=()=>{window.__rows=[
      ...document.querySelectorAll('.ho-row')].map(w=>[
        w.querySelector('.ho-num').textContent.trim(),
        w.querySelector('.print-page').textContent.includes('Third'),
        (w.querySelector('.ho-notes')||{textContent:''}).textContent.trim()]);};
      document.getElementById('mi-pdf').click();}""")
    pg.wait_for_timeout(500)
    pg.evaluate("""()=>{const at=t=>{const l=[...document.querySelectorAll(
        '#ask-rows label')].find(x=>x.textContent.startsWith(t));
        return document.getElementById(l.htmlFor)
          ||l.querySelector('input,select');};
      const s=at('Each sheet');s.value='notes';
      s.dispatchEvent(new Event('change',{bubbles:true}));
      const c=at('A page for each click');if(!c.checked) c.click();
      document.getElementById('ask-ok').click();}""")
    pg.wait_for_function("window.__rows", timeout=15000)
    got = pg.evaluate("window.__rows")
    # slide 1 before and after its click; slide 2 is hidden
    assert [g[:2] for g in got] == [["Slide 1", False], ["Slide 1", False],
                                    ["Slide 3", True]], got
    assert "First notes" in got[0][2] and "Third notes" in got[2][2], got


def test_an_export_of_hidden_slides_alone_says_so(open_deck):
    deck = _deck()
    for s in deck:
        s["hide"] = 1
    pg = open_deck(deck)
    for row in ("mi-html", "mi-pdffile"):
        pg.evaluate("document.querySelectorAll('.jv-toast,.toast')"
                    ".forEach(t=>t.remove())")
        pg.evaluate(f"document.getElementById('{row}').click()")
        pg.wait_for_timeout(500)
        pg.evaluate("(()=>{const b=document.getElementById('ask-ok');"
                    "if(b&&b.offsetParent) b.click();})()")
        pg.wait_for_timeout(600)
        assert "Those slides are hidden" in pg.evaluate(
            "document.body.innerText"), row


def test_undo_and_redo_keep_a_large_picture_s_original(open_deck):
    pg = open_deck(_deck())
    pg.evaluate("""async()=>{const c=document.createElement('canvas');
      c.width=2000;c.height=1500;const x=c.getContext('2d');
      x.fillStyle='#205080';x.fillRect(0,0,2000,1500);
      x.fillStyle='#ffd040';x.fillRect(200,200,900,700);
      const b=await new Promise(r=>c.toBlob(r,'image/png'));
      const dt=new DataTransfer();
      dt.items.add(new File([b],'big.png',{type:'image/png'}));
      const r=document.querySelector('.annot-layer').getBoundingClientRect();
      const at={bubbles:true,cancelable:true,dataTransfer:dt,
        clientX:r.x+r.width*.5,clientY:r.y+r.height*.8};
      const t=document.elementFromPoint(at.clientX,at.clientY);
      for(const k of ['dragenter','dragover','drop'])
        t.dispatchEvent(new DragEvent(k,at));}""")
    n = "SemApp.deckPres().slides[0].annots.length"
    pg.wait_for_function(n + "===5", timeout=15000)
    pg.wait_for_timeout(600)
    pg.keyboard.press("Control+z")
    pg.wait_for_function(n + "===4", timeout=5000)
    pg.keyboard.press("Control+y")
    pg.wait_for_function(n + "===5", timeout=5000)
    z, _ = _pptx(pg)
    sizes = [struct.unpack(">II", z.read(m)[16:24]) for m in z.namelist()
             if re.search(r"media/.*\.png$", m)]
    assert (2000, 1500) in sizes, sizes


def test_a_pptx_holds_a_linked_picture_or_says_it_could_not(open_deck):
    pg = open_deck(_deck())
    png = base64.b64decode(SQUARE.split(",", 1)[1])
    pg.route("https://pictures.example/**", lambda r: r.fulfill(
        status=200, content_type="image/png", body=png)
        if "here" in r.request.url else r.fulfill(status=404, body=""))
    pg.evaluate("""()=>{const a=SemApp.deckPres().slides[1].annots;
      ['here','gone'].forEach((n,i)=>a.push({k:'image',x:10+30*i,y:40,w:20,
        h:30,src:'https://pictures.example/'+n+'.png',name:'Picture '+n}));}""")
    z, said = _pptx(pg)
    assert "1 linked picture that could not be read (left out)" in said
    xml = z.read("ppt/slides/slide2.xml").decode("utf-8")
    assert 'name="Picture here"' in xml and "Picture gone" not in xml
    pg.wait_for_function("document.body.innerText.includes("
                         "'1 linked picture left out')", timeout=5000)


def _clicks(z, part):
    """Each click of a slide's timing: what comes (entr) and goes (exit)."""
    root = ET.fromstring(z.read(part))
    names = {e.get("id"): e.get("name") for e in root.iter(P + "cNvPr")}
    seq = root.find(f".//{P}seq/{P}cTn/{P}childTnLst")
    return [[(c.get("presetClass"), names[c.find(f".//{P}spTgt").get("spid")])
             for c in click.iter(P + "cTn") if c.get("presetClass")]
            for click in seq]


def test_what_is_tied_to_a_series_is_so_in_powerpoint(open_deck):
    chart = {"k": "chart", "x": 5, "y": 5, "w": 60, "h": 50, "ct": "bar",
             "oid": "ch1", "name": "Rain", "cats": ["Jan", "Feb"],
             "series": [{"name": "North", "ys": [3, 5]},
                        {"name": "South", "ys": [2, 4]}],
             "anim": {"type": "fade", "order": 1, "by": "series"}}
    tie = {"to": "series", "id": "ch1", "at": "North"}
    deck = _deck()
    deck[1]["annots"] = [chart] + [
        _t(m, 60 + 8 * i, name=m, tie=dict(tie, m=m))
        for i, m in enumerate(("from", "only", "until"))] + [
        _t("After the chart", 90, name="own", anim={"type": "fade", "order": 2},
           out=3)]
    pg = open_deck(deck)
    z, _ = _pptx(pg)
    got = [c for c in _clicks(z, "ppt/slides/slide2.xml") if c]
    # the clicks the show has: North and what waits for it; South, when what
    # was North's alone goes; then the slide's other build, in and out
    north = next(i for i, c in enumerate(got) if ("entr", "from") in c)
    assert ("entr", "only") in got[north]
    assert sorted(x for x in got[north + 1] if x[1] in ("only", "until")) == [
        ("exit", "only"), ("exit", "until")]
    assert ("entr", "own") in got[north + 2]
    assert ("exit", "own") in got[north + 3]
    assert not any(("exit", "from") in c for c in got)
