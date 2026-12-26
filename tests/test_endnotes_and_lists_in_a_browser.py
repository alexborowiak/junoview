# ruff: noqa: F811
"""Endnotes, lists of figures and tables, and Insert caption on the
References tab of a logbook, in a browser.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``). Set
``JUNOVIEW_SHOTS`` to a folder to keep a screenshot of each step.
"""

from __future__ import annotations

import base64
import io
import os
import time
import zipfile

from test_logbook_word_features_in_a_browser import (  # noqa: F401
    PICTURE,
    _caret_at,
    _deck,
    _new_logbook,
    page,
    site,
)

# a link's click, caught: the file it saves, as base64
SAVED = """()=>{const k=HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click=function(){
    if(!this.download) return k.call(this);
    fetch(this.href).then(r=>r.arrayBuffer()).then(b=>{
      let s='';const u=new Uint8Array(b);
      for(let i=0;i<u.length;i++) s+=String.fromCharCode(u[i]);
      window.__saved={name:this.download,b64:btoa(s)};});};}"""

MARKS = """[...document.querySelectorAll('.lb-body.lb-live .lb-tx sup[data-en]')]
  .map(s=>[s.getAttribute('data-enn'),!!s.closest('p[data-st="en"]'),
    s.closest('p').textContent.replace(/\u200b/g,'').trim()])"""


CARET_P = """(()=>{const n=getSelection().anchorNode;
  return (n.nodeType===1?n:n.parentElement).closest('p').textContent;})()"""


def shot(pg, name):
    where = os.environ.get("JUNOVIEW_SHOTS")
    if where:
        pg.screenshot(path=os.path.join(where, f"{name}.png"))


def refs_tab(pg):
    pg.evaluate("document.getElementById('rbn-tab-lbrefs').click()")
    time.sleep(0.4)


def test_endnotes_number_themselves_and_gather_at_the_end(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Sea ice thinned in the north.", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("Salinity rose in the south.", delay=0)
    refs_tab(pg)
    # the second paragraph's end: an endnote, and the caret in its note
    pg.evaluate("document.getElementById('lb-en').click()")
    time.sleep(0.8)
    pg.keyboard.type("Measured at station B.", delay=0)
    time.sleep(0.4)
    # ...then one earlier in the words: it is i, the first becomes ii
    _caret_at(pg, 0, 7)
    pg.evaluate("document.getElementById('lb-en').click()")
    time.sleep(0.8)
    pg.keyboard.type("Thickness from the buoys.", delay=0)
    time.sleep(1.2)
    marks = pg.evaluate(MARKS)
    assert [m[:2] for m in marks] == [
        ["i", False], ["ii", False], ["i", True], ["ii", True]], marks
    assert marks[2][2] == "i\xa0Thickness from the buoys." or \
        marks[2][2].endswith("Thickness from the buoys."), marks
    assert marks[3][2].endswith("Measured at station B."), marks
    heads = pg.evaluate("[...document.querySelectorAll('.lb-body.lb-live "
                        ".lb-tx p[data-st=enh]')].map(p=>p.textContent)")
    assert heads == ["Notes"], heads
    shot(pg, "e1-endnotes")
    # kept in the words, nothing kept apart
    html = _deck(pg, "p.flow.html||''")
    assert html.count('data-en="') == 4 and 'data-st="en"' in html
    assert "data-enn" not in html and "Notes</p>" in html
    # a double-click on a mark goes to its note
    pg.evaluate("""()=>{const s=[...document.querySelectorAll(
      '.lb-body.lb-live .lb-tx sup[data-en]')].find(x=>!x.closest(
      'p[data-st="en"]')&&x.getAttribute('data-enn')==='ii');
      s.dispatchEvent(new MouseEvent('dblclick',{bubbles:true}));}""")
    time.sleep(0.8)
    assert pg.evaluate(CARET_P).endswith("Measured at station B.")
    # ...and on a note's number back to its mark
    pg.evaluate("""()=>{const s=[...document.querySelectorAll(
      '.lb-body.lb-live .lb-tx p[data-st="en"] sup[data-en]')][1];
      s.dispatchEvent(new MouseEvent('dblclick',{bubbles:true}));}""")
    time.sleep(0.8)
    assert pg.evaluate(CARET_P).startswith("Salinity rose")
    # to Word: the numbers as Word shows them, the notes as endnote text
    pg.evaluate(SAVED)
    pg.evaluate("document.getElementById('mi-docx').click()")
    pg.wait_for_function("!!window.__saved", timeout=20000)
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(
        pg.evaluate("window.__saved.b64"))))
    doc = z.read("word/document.xml").decode()
    assert ('<w:vertAlign w:val="superscript"/></w:rPr>'
            '<w:t xml:space="preserve">ii</w:t>') in doc
    assert '<w:pStyle w:val="EndnoteText"/>' in doc
    assert "Thickness from the buoys." in doc
    assert 'w:styleId="EndnoteText"' in z.read("word/styles.xml").decode()


def test_lists_of_figures_and_tables_and_insert_caption(page):
    pg, ctx, _ = page
    _new_logbook(pg)
    pg.keyboard.type("Contents of the cruise.", delay=0)
    pg.keyboard.press("Enter")
    for k in range(2):
        pg.keyboard.type(f"Para {k} alpha bravo charlie delta echo. " * 4,
                         delay=0)
        pg.keyboard.press("Enter")
    time.sleep(0.8)
    pg.evaluate(PICTURE)
    time.sleep(3)
    refs_tab(pg)
    # Insert caption with nothing selected says what to select
    pg.evaluate("window.__toasts=[]")
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    # the picture selected: Insert caption numbers it
    pg.evaluate("""() => {const p=SemApp.deckPres();let k=-1;
      p.slides.forEach((s,i)=>s.annots.forEach(o=>{if(o.k==='image') k=i;}));
      SemApp.deckGo&&SemApp.deckGo(k);}""")
    time.sleep(0.8)
    xy = pg.evaluate("""() => {const el=document.querySelector(
      '#deck-stage>.slide .an-item.an-image');
      el.scrollIntoView({block:'center'});const r=el.getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(xy[0], xy[1])
    time.sleep(0.6)
    refs_tab(pg)
    pg.evaluate("document.getElementById('ref-cap').click()")
    time.sleep(1)
    caps = _deck(pg, "p.slides.flatMap(s=>s.annots).filter(a=>a.capOf)"
                     ".map(a=>a.text||'')")
    assert len(caps) == 1, caps
    shot(pg, "e2-caption")
    # List of figures where the caret is: the numbered picture, its page
    pg.keyboard.press("Escape")
    time.sleep(0.3)
    _caret_at(pg, 0, 23)
    pg.evaluate("document.getElementById('lb-lof').click()")
    time.sleep(1.5)
    lines = pg.evaluate("[...document.querySelectorAll('.lb-body.lb-live .lb-tx "
                        "p[data-st^=lo]')].map(p=>[p.getAttribute('data-st'),"
                        "p.textContent])")
    assert lines[0] == ["lofh", "Figures"], lines
    # its caption is its number alone: "Figure 1", never the file's name
    assert lines[1] == ["lof", "Figure 11"], lines
    # List of tables, with none: nothing goes into the text, and a message
    # says how to get one
    pg.evaluate("document.getElementById('lb-lot').click()")
    time.sleep(1.5)
    assert pg.evaluate("document.querySelectorAll('.lb-body.lb-live .lb-tx "
                       "p[data-st^=lot]').length") == 0
    assert "nothing to list" in pg.evaluate(
        "document.getElementById('deck-toast').textContent")
    # pressed again: brought up to date in place, not a second list
    pg.evaluate("document.getElementById('lb-lof').click()")
    time.sleep(1.5)
    assert pg.evaluate("document.querySelectorAll('.lb-body.lb-live .lb-tx "
                       "p[data-st=lofh]').length") == 1
    shot(pg, "e3-lists")
    # the References tab of a logbook fits on one row in the app's
    # full-size ribbon (Compact off)
    if pg.evaluate("document.getElementById('deck').classList"
                   ".contains('rbn-dense')"):
        pg.evaluate("document.getElementById('vw-compact').click()")
        time.sleep(0.8)
    shot(pg, "e4-logbook-tab-full-size")
    tops = pg.evaluate("[...new Set([...document.querySelectorAll("
                       "'#edit-tools .rbn-grp[data-tab=lbrefs]')]"
                       ".filter(g=>g.offsetWidth>0).map(g=>Math.round("
                       "g.getBoundingClientRect().top)))]")
    assert len(tops) == 1, tops
    assert pg.evaluate("[...document.querySelectorAll('#edit-tools "
                       ".rbn-grp[data-tab=lbrefs]')].filter(g=>g.offsetWidth>0"
                       "&&g.classList.contains('rbn-folded')).length") == 0
