"""History over changes other than the words of a slide, in Chromium against
the real app.

A setting changed since a checkpoint is named, a Notes page is read note by
note and goes back whole, a file whose panels were only opened has no
difference and no version of its own, going back leaves the file in its
folder, and one slide put back is under the heading there now, in the style
that was deleted since.

What has a word, and what does not, is in the plain test
``test_history_has_a_word_for_it``. Opt-in like every Chromium check
(``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium


def _slide(sid, words, **more):
    return {"sid": sid, "layout": "blank", "panes": [], "annots": [
        {"k": "text", "oid": "o" + sid, "x": 10, "y": 20, "w": 60, "size": 4,
         "text": words, **more.pop("box", {})}], **more}


TALK = {"name": "talk", "folder": "Work",
        "slides": [_slide("a1", "Alpha"),
                   _slide("a2", "Beta", sec="sa", box={"style": "t1"}),
                   _slide("a3", "Gamma", sec="sa")],
        "sections": {"sa": {"name": "Methods"}},
        "vals": [{"n": "N", "v": "12"}],
        "types": [{"id": "t1", "label": "Big quote", "size": 6}]}
NOTES = {"name": "Notes", "kind": "notes",
         "cards": [{"id": f"k{i}", "title": t, "text": x, "made": 5 + i,
                    "at": 5 + i} for i, (t, x) in enumerate(
             [("First", "Some words"), ("Second", "More"), ("Third", "x")])],
         "slides": [{"layout": "blank", "panes": []}]}


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _checkpoint(pg):
    pg.evaluate("document.getElementById('hm-check').click()")
    pg.click("#ask-dlg:not([hidden]) #ask-ok")
    pg.wait_for_timeout(700)


def _history(pg):
    """what History lists between the newest version and now"""
    pg.evaluate("document.getElementById('hm-history').click()")
    pg.wait_for_selector("#deck-history .dh-h2t")
    pg.wait_for_timeout(300)
    return pg.evaluate("""()=>[...document.querySelectorAll(
        '#deck-history .dh-chlist .dh-ch')]
      .map(r=>[...r.children].map(c=>c.textContent.trim()).join(': '))""")


def _versions(pg, name):
    return pg.evaluate("""async n=>{const V=SemDeckVersions;
      return ((await V.index(V.key(n)))||{ix:[]}).ix.length;}""", name)


def _pres(pg, what):
    return pg.evaluate("w=>(0,eval)('('+w+')')(JSON.parse(JSON.stringify("
                       "SemApp.deckPres())))", what)


def test_a_setting_changed_is_named(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        pg.wait_for_timeout(800)
        _checkpoint(pg)
        # through the app's own controls
        pg.evaluate("document.getElementById('lb-vals').click()")
        pg.wait_for_timeout(300)
        pg.fill(".val-say", "13")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(500)
        assert _history(pg) == ["Every slide: named values changed"]
        pg.keyboard.press("Escape")
        # and one of each other kind, as the file has them
        for js, said in [
                ("p.showNums=1", "slide numbers changed"),
                ("p.cuts={k1:{name:'Short'}}", "custom shows changed"),
                ("p.animRule={k:{title:{fx:'fade',st:'click'}}}",
                 "animation rule changed"),
                ("p.xfer={card:1}", "transition between sections changed")]:
            pg.evaluate("j=>{const p=SemApp.deckPres();(0,eval)("
                        "'(p=>{'+j+'})')(p);}", js)
            got = _history(pg)
            assert any(said in row for row in got), (said, got)
            pg.keyboard.press("Escape")


def test_what_about_an_object_changed_is_said(browser, tmp_path):
    """and only the objects that did: one deleted from under the others
    takes its click with it, and they are on the next number down"""
    box = {"k": "text", "x": 10, "w": 40, "size": 4}
    deck = {"name": "talk", "slides": [
        {"sid": "a1", "layout": "blank", "panes": [], "annots": [
            {**box, "oid": f"t{n}", "y": 5 + 15 * n, "text": w,
             "anim": {"order": n, "type": "fade"}}
            for n, w in enumerate(["One", "Two", "Three"])] + [
            {"k": "table", "oid": "tb", "x": 55, "y": 5, "w": 35,
             "rows": [["a", "b"], ["1", "2"]]},
            {"k": "arrow", "oid": "ar", "x1": 30, "y1": 27, "x2": 30,
             "y2": 35, "c1": {"i": 1, "end": "b"},
             "c2": {"i": 2, "end": "t"}}]}]}
    with app(browser, tmp_path, [deck]) as pg:
        pg.wait_for_timeout(800)
        _checkpoint(pg)
        # the first box goes, with the app's own key
        pg.click(".annot-layer .an-item[data-idx='0']")
        pg.keyboard.press("Delete")
        pg.wait_for_timeout(500)
        assert [a["oid"] for a in _pres(pg, "p=>p.slides[0].annots")] == \
            ["t1", "t2", "tb", "ar"]
        assert _history(pg) == ["Slide 1, Two: text box removed"]
        pg.keyboard.press("Escape")
        pg.evaluate("""()=>{
          const [one,two,tb]=SemApp.deckPres().slides[0].annots;
          one.bw=2;one.bdc='#ff0000';two.anim.type='wipe';
          tb.rows[1][1]='3';}""")
        assert _history(pg) == [
            "Slide 1, Two: text box border changed, "
            "text box animation changed, table cells changed, "
            "text box removed"]


def test_a_notes_page_goes_back(browser, tmp_path):
    with app(browser, tmp_path, [NOTES], "Notes", wait=".jn-card") as pg:
        pg.wait_for_timeout(800)
        _checkpoint(pg)
        pg.evaluate("""()=>{const p=SemApp.deckPres();
          p.cards.splice(2,1);p.cards[0].text='Other words';p.cards[1].pin=1;
          p.cards.push({id:'n9',title:'Brand new',text:'x',made:9,at:9});}""")
        assert sorted(_history(pg)) == [
            "Brand new: note added", "First: note reworded",
            "Second: note pin changed", "Third: note removed"]
        # there is one way to read it, and one way back
        assert pg.evaluate("()=>document.querySelectorAll("
                           "'#deck-history .dh-tab').length") == 0
        pg.click("#deck-history .dh-all")
        assert "The notes page goes back" in pg.text_content("#ask-dlg")
        pg.click("#ask-dlg:not([hidden]) #ask-ok")
        pg.wait_for_timeout(900)
        assert _pres(pg, "p=>p.cards.map(c=>c.title+' '+c.text)") == [
            "First Some words", "Second More", "Third x"]


def test_a_file_only_looked_at_is_the_file_it_was(browser, tmp_path):
    """opening its panels makes places to put things in, and there is
    nothing in them"""
    with app(browser, tmp_path, [TALK, NOTES]) as pg:
        pg.wait_for_timeout(800)
        _checkpoint(pg)
        n = _versions(pg, "talk")
        kept = pg.evaluate("()=>SemApp.deckRecord('talk')")
        for b in ("tx-ref", "lb-vals", "sht-contents"):
            pg.evaluate("i=>document.getElementById(i).click()", b)
            pg.wait_for_timeout(500)
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(200)
        pg.evaluate("()=>{const p=SemApp.deckPres();['bib','cite','styles',"
                    "'cuts','masters','components','guides','tstyles',"
                    "'animRule'].forEach(k=>{p[k]=p[k]||{};});}")
        assert _history(pg) == []
        assert "no difference" in pg.text_content("#deck-history .dh-h2t")
        pg.keyboard.press("Escape")
        # another file, and back
        for name in ("Notes", "talk"):
            pg.evaluate("n=>SemApp.deckChoose(n)", name)
            pg.wait_for_timeout(1200)
        assert _versions(pg, "talk") == n
        assert pg.evaluate("()=>SemApp.deckRecord('talk')") == kept


def test_going_back_and_one_slide_back(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        pg.wait_for_timeout(800)
        _checkpoint(pg)
        # filed elsewhere, the style deleted, the slide under another heading
        pg.evaluate("""()=>{const p=SemApp.deckPres();p.folder='Done';
          p.types=[];p.sections={sb:{name:'Results'}};
          p.slides[1].annots[0].text='Reworded';
          delete p.slides[1].annots[0].style;
          p.slides[1].sec=p.slides[2].sec='sb';}""")
        _history(pg)
        pg.evaluate("()=>[...document.querySelectorAll('.dh-tab')]"
                    ".find(b=>b.textContent==='Pictures').click()")
        pg.wait_for_selector("#deck-history .dh-one")
        pg.click("#deck-history .dh-one")
        pg.wait_for_timeout(900)
        pg.keyboard.press("Escape")
        assert _pres(pg, """p=>[p.slides[1].annots[0].text,
          p.sections[p.slides[1].sec].name,
          (p.types.find(t=>t.id===p.slides[1].annots[0].style)||{}).label,
          p.slides.map(s=>s.sec||'').join()]""") == [
            "Beta", "Results", "Big quote", ",sb,sb"]
        pg.evaluate("document.getElementById('hm-history').click()")
        pg.wait_for_selector("#deck-history #dh-list .dh-snap")
        # the checkpoint: the newest but the one just taken
        pg.evaluate("()=>[...document.querySelectorAll('#dh-list .dh-snap')]"
                    ".pop().click()")
        pg.wait_for_timeout(700)
        pg.click("#deck-history .dh-all")
        pg.click("#ask-dlg:not([hidden]) #ask-ok")
        pg.wait_for_timeout(900)
        assert _pres(pg, "p=>[p.folder,p.sections.sa.name,p.types.length]") \
            == ["Done", "Methods", 1]
