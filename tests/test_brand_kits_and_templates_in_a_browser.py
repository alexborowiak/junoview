# ruff: noqa: F811
"""Save as template, and brand kits, in a browser.

Driven:

* a kit made from a presentation and from nothing: its colours by name, its
  fonts with what stands in for each, its text styles, its pictures; given to
  a presentation as one step of Ctrl+Z;
* changed once, and, asked, in every open presentation using it, where what a
  presentation changed for itself stays;
* a picture of the kit on a slide, and replaced in the kit;
* the file carries the kit: opened where the kit has never been, it is the
  same; kept, exported and imported there;
* a project's kit, which its new presentations start with, and a project's
  template, each a file of the project;
* a presentation, a poster and a board kept as templates with the slides
  picked, offered where a new one is made, renamed and taken off.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from decks_browser_helpers import click, in_a_project
from test_linked_pictures_and_the_link_pop_up_in_a_browser import SQUARE
from test_slide_merge_in_a_browser import _slide, _text

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PIC = {"k": "image", "oid": "pic", "x": 62, "y": 48, "w": 18, "h": 32,
       "src": SQUARE}
#: another picture: a square of another colour
OTHER = ("data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvM"
         "jAwMC9zdmciIHdpZHRoPSI0MCIgaGVpZ2h0PSI0MCI+PHJlY3Qgd2lkdGg9IjQwIiBo"
         "ZWlnaHQ9IjQwIiBmaWxsPSIjMDA4ODAwIi8+PC9zdmc+")

KIT = {"id": "bkuni", "name": "University", "v": 1, "rad": 2,
       "colours": [{"k": "page", "name": "Paper", "c": "#fdfbf7"},
                   {"k": "ink", "name": "Ink", "c": "#1b2733"},
                   {"k": "heading", "name": "Oxford blue", "c": "#002147"},
                   {"k": "accent", "name": "Signal red", "c": "#aa0000"},
                   {"k": "kit-gold", "name": "Gold", "c": "#b8860b"}],
       "fonts": [{"r": "title", "name": "Kitface Display",
                  "fb": ["Georgia", "Times"]},
                 {"r": "body", "name": "Verdana"}],
       "styles": {"title": {"size": 8, "b": 1, "font": "*title"},
                  "h1": {"size": 5, "font": "*title", "color": "@kit-gold"},
                  "body": {"size": 3.5, "font": "*body"}},
       "pics": [{"id": "kp1", "name": "Crest", "src": SQUARE, "w": 100,
                 "h": 100, "logo": 1}]}


def _shot(pg, name):
    out = os.environ.get("JUNOVIEW_SHOT_DIR")
    if out:
        pg.screenshot(path=str(Path(out) / f"kitt-{name}.png"))


def _deck(name="talk", **k):
    """boxes as their styles bake them, one with a colour of its own and one
    with no style"""
    def box(oid, y, text, style, **o):
        return {"k": "text", "oid": oid, "x": 8, "y": y, "w": 40,
                "text": text, "style": style, "bg": 0, **o}
    return {"name": name, "slides": [
        _slide("s1", box("a", 8, "Ice loss", "title", size=7.2, b=1),
               box("b", 30, "Some words", "body", size=3.9, color="#e5484d"),
               dict(PIC)),
        _slide("s2", box("d", 8, "Methods", "h1", size=5, b=1),
               _text("e", 8, 30, "Plain words"))], **k}


def _import(pg, *decks):
    for d in decks:
        pg.evaluate("t=>{window.SemDeckImport(t,false,'replace')}",
                    json.dumps({"junoview": 1, "presentations": [d]}))
        pg.wait_for_function("n=>SemApp.deckState().name===n", arg=d["name"])
        time.sleep(0.9)


def _p(pg, js="p"):
    return pg.evaluate("()=>{const p=SemApp.deckPres();return (" + js + ");}")


def _by(pg, si):
    return {a["oid"]: a for a in _p(pg, f"p.slides[{si}].annots")}


def _btn(pg, text, within="#deck-kit"):
    assert pg.evaluate("""([t,w])=>{const b=[...document.querySelectorAll(
      w+' button')].find(x=>x.textContent.trim()===t&&!x.disabled);
      if(!b) return 0;b.click();return 1;}""", [text, within]), text
    time.sleep(0.5)


def _ask(pg, title=None):
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden",
                         timeout=8000)
    t = pg.evaluate("document.getElementById('ask-t').textContent")
    if title:
        assert title in t, t
    return t


def _kit(pg, kit=None, **to):
    assert pg.evaluate("([k,to])=>window.SemDeckKit.store(k,to)",
                       [kit or KIT, to or {"mine": True}])


def _open_kit(pg):
    click(pg, "#rbn-tab-design")
    time.sleep(0.5)
    click(pg, "#dsg-kit")
    pg.wait_for_selector("#deck-kit #kit-rail")
    time.sleep(0.5)


def _give(pg):
    _open_kit(pg)
    pg.evaluate("document.querySelector('#kit-give').click()")
    time.sleep(0.9)
    pg.keyboard.press("Escape")
    time.sleep(0.4)


def test_a_kit_is_given_to_a_presentation_and_taken_off(page):
    pg, _, _ = page
    _import(pg, _deck())
    before = _p(pg)
    _kit(pg)
    _open_kit(pg)
    _shot(pg, "sheet")
    # the page drawn in it: the kit's own colours and heading face
    look = pg.evaluate("""()=>{const p=document.querySelector('.kit-page'),
      h=p.children[0];return [getComputedStyle(p).backgroundColor,
      getComputedStyle(h).color,getComputedStyle(h).fontFamily];}""")
    assert look[0] == "rgb(253, 251, 247)" and look[1] == "rgb(0, 33, 71)"
    assert "Kitface Display" in look[2] and "Georgia" in look[2]
    pg.evaluate("document.querySelector('#kit-give').click()")
    time.sleep(0.9)
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    assert not pg.evaluate("!!document.querySelector('#deck-kit')")
    a, b = _by(pg, 0), _by(pg, 1)
    assert _p(pg, "p.kit.id") == "bkuni"
    t = _p(pg, "p.tokens.c")
    assert t["heading"] == "#002147" and t["kit-gold"] == "#b8860b"
    assert a["a"]["font"] == "Kitface Display" and a["a"]["b"] == 1
    assert a["a"]["size"] == 8
    assert b["d"]["color"] == "@kit-gold"
    # what a box said for itself stays, and a box with no style has one now
    assert a["b"]["color"] == "#e5484d" and a["b"]["font"] == "verdana"
    assert b["e"].get("style")
    # on the slide: the family with what stands in for it
    ff = pg.evaluate("""()=>getComputedStyle(document.querySelector(
      '.annot-layer .an-item[data-idx="0"] .an-text,'
      +'.annot-layer .an-item[data-idx="0"]')).fontFamily""")
    assert "Kitface Display" in ff and "Georgia" in ff, ff
    # its colour by name in every colour menu, and its families in the list
    names = pg.evaluate("""()=>[...document.querySelectorAll('.sw-tok')]
      .map(b=>b.getAttribute('aria-label')||'')""")
    assert any(n.startswith("Gold") for n in names), names[:20]
    fonts = pg.evaluate("""()=>{const g=document.querySelector(
      '#fmt-font optgroup');return [g.label,[...g.children].map(
      o=>o.value)]}""")
    assert fonts == ["Brand kit", ["Kitface Display", "verdana"]]
    # one step of Ctrl+Z, and back
    pg.keyboard.press("Control+z")
    time.sleep(0.8)
    assert "kit" not in _p(pg) and _p(pg, "p.slides") == before["slides"]
    assert "Brand kit" not in pg.evaluate(
        "document.querySelector('#fmt-font').innerHTML")
    pg.keyboard.press("Control+y")
    time.sleep(0.8)
    assert _p(pg, "p.kit.name") == "University"


def test_changed_once_it_reaches_every_open_presentation_using_it(page):
    pg, _, _ = page
    _import(pg, _deck("one"), _deck("two"), _deck("three"))
    _kit(pg)
    for n in ("one", "two"):
        pg.evaluate(f"SemApp.deckChoose('{n}')")
        time.sleep(0.9)
        _give(pg)
    # two's own since: the accent, and Heading 1's size
    pg.evaluate("""()=>{const p=SemApp.deckPres();
      p.tokens.c.accent='#123456';p.styles.h1.size=6;}""")
    pg.evaluate("window.SemDeckKit.from&&0")
    _open_kit(pg)
    # the kit: red changed, gold changed, the heading size and face changed
    pg.evaluate("""()=>{const rows=[...document.querySelectorAll('.kit-crow')];
      for(const r of rows){const n=r.querySelector('.kit-in').value,
        c=r.querySelector('input[type=color]');
        if(n==='Signal red'){c.value='#cc1111';
          c.dispatchEvent(new Event('change',{bubbles:true}));}
        if(n==='Gold'){c.value='#daa520';
          c.dispatchEvent(new Event('change',{bubbles:true}));}}
      const s=document.querySelector('.kit-srow[data-st="h1"] .kit-num');
      s.value='40';s.dispatchEvent(new Event('input',{bubbles:true}));
      const f=document.querySelector('.kit-frow .kit-in');
      f.value='Cambria';f.dispatchEvent(new Event('input',{bubbles:true}));}""")
    time.sleep(0.3)
    _shot(pg, "changed")
    pg.evaluate("document.querySelector('#kit-save').click()")
    _ask(pg, "Update the open presentations using “University”?")
    said = pg.evaluate("document.getElementById('ask-what').textContent")
    assert "“one”" in said and "“two”" in said and "three" not in said
    assert "Changed in the kit: Signal red, Gold, the headings font, Heading 1." \
        in said
    _shot(pg, "ask")
    _btn(pg, "Update 2 presentations", "#ask-dlg")
    time.sleep(1.2)
    two = _p(pg)
    assert two["kit"]["v"] == 2 and two["tokens"]["c"]["kit-gold"] == "#daa520"
    assert two["tokens"]["c"]["accent"] == "#123456"     # its own since
    assert two["styles"]["h1"]["size"] == 6              # its own since
    assert two["slides"][1]["annots"][0]["font"] == "cambria"
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    pg.evaluate("SemApp.deckChoose('one')")
    time.sleep(1.2)
    one = _p(pg)
    assert one["kit"]["v"] == 2 and one["tokens"]["c"]["accent"] == "#cc1111"
    h = one["slides"][1]["annots"][0]
    assert abs(h["size"] - 40 / 540 * 100) < 0.01 and h["font"] == "cambria"
    assert one["slides"][0]["annots"][1]["color"] == "#e5484d"
    pg.evaluate("SemApp.deckChoose('three')")
    time.sleep(1)
    assert "kit" not in _p(pg)
    # closed while a kit changes: said when it is opened again, and updated
    pg.evaluate("SemApp.deckChoose('one')")
    time.sleep(1)
    pg.evaluate("""k=>window.SemDeckKit.store(k,{mine:true})""",
                {**one["kit"], "v": 9, "name": "University 2"})
    time.sleep(0.4)
    _open_kit(pg)
    assert pg.evaluate("document.querySelector('#kit-give').textContent"
                       ".trim()") == "Update this presentation"
    pg.evaluate("document.querySelector('#kit-give').click()")
    time.sleep(0.8)
    assert _p(pg, "p.kit.v") == 9


def test_its_pictures_and_the_file_it_travels_in(page):
    pg, ctx, errors = page
    _import(pg, _deck())
    _kit(pg)
    _give(pg)
    # Insert > Image > From the brand kit
    pg.evaluate("""()=>{document.querySelector('#rbn-tab-objects')&&
      document.querySelector('#rbn-tab-objects').click();}""")
    n = len(_p(pg, "p.slides[0].annots"))
    assert pg.evaluate("""()=>{const b=document.querySelector('#et-image')
      ||document.querySelector('[id$="img-btn"]');if(!b) return 0;
      b.click();return 1;}""")
    pg.wait_for_selector('#pic-src [data-src="kit"]')
    time.sleep(0.3)
    _shot(pg, "insert")
    pg.evaluate("""document.querySelector('#pic-src [data-src="kit"]').click()""")
    pg.wait_for_selector("#kit-pics .kit-pic")
    time.sleep(0.4)
    _shot(pg, "insert-kit")
    pg.evaluate("document.querySelector('#kit-pics .kit-pic').click()")
    time.sleep(1)
    an = _p(pg, "p.slides[0].annots")
    assert len(an) == n + 1 and an[-1]["kp"] == "kp1" and an[-1]["src"] == SQUARE
    # replaced in the kit, it is replaced on the slide, where it is its own
    k = _p(pg, "p.kit")
    k["pics"][0]["src"] = OTHER
    k["v"] = 2
    _kit(pg, k)
    _open_kit(pg)
    pg.evaluate("document.querySelector('#kit-give').click()")
    time.sleep(0.8)
    pg.keyboard.press("Escape")
    assert _p(pg, "p.slides[0].annots")[-1]["src"] == OTHER
    txt = pg.evaluate("window.SemDeckFileHtml()")
    # a browser where the kit has never been
    other = ctx.browser.new_context(viewport={"width": 1320, "height": 860})
    try:
        from decks_browser_helpers import INIT
        other.add_init_script(INIT)
        p2 = other.new_page()
        p2.goto(pg.url.split("#")[0])
        p2.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
        p2.evaluate("SemApp.deckLoad()")
        p2.wait_for_function("typeof SemApp.deckState==='function'",
                             timeout=60000)
        time.sleep(1)
        p2.evaluate("t=>{window.SemDeckImport(t,false)}", txt)
        p2.wait_for_function("SemApp.deckPres().kit")
        time.sleep(1)
        assert p2.evaluate("SemApp.deckPres().kit.pics[0].src") == OTHER
        ff = p2.evaluate("""()=>{const e=document.querySelector(
          '.annot-layer .an-item[data-idx="0"]');
          return getComputedStyle(e.querySelector('.an-tx,.an-text,p')||e)
            .fontFamily}""")
        assert "Kitface Display" in ff and "Georgia" in ff
        assert p2.evaluate("window.SemDeckKit.load()") == []
        # offered as the presentation's, and kept in this browser
        click(p2, "#rbn-tab-design")
        time.sleep(0.4)
        click(p2, "#dsg-kit")
        p2.wait_for_selector("#deck-kit .kit-card.on")
        time.sleep(0.3)
        assert p2.evaluate("document.querySelector('.kit-card.on .kit-where')"
                           ".textContent") == "This presentation"
        p2.evaluate("""()=>{const c=document.querySelector(
          '.kit-tick input[data-to=mine]');c.click();
          document.querySelector('#kit-save').click();}""")
        time.sleep(0.8)
        kept = p2.evaluate("window.SemDeckKit.load()")
        assert [x["name"] for x in kept] == ["University"]
        assert kept[0]["colours"][4]["name"] == "Gold"
    finally:
        other.close()
    # out as a file, and in again; another file is refused, plainly
    txt = pg.evaluate("k=>window.SemDeckKit.text(k)", _p(pg, "p.kit"))
    assert json.loads(txt)["kind"] == "junoview-brand-kit"
    t2 = txt.replace("University", "Institute").replace("bkuni", "bkins")
    got = pg.evaluate("t=>window.SemDeckKit.take(t)", t2)
    assert got["name"] == "Institute"
    assert pg.evaluate("window.SemDeckKit.take('{\"kind\":\"other\"}')") is None
    assert {x["name"] for x in pg.evaluate("window.SemDeckKit.load()")} == {
        "University", "Institute"}


def test_a_colour_of_the_kits_own_goes_where_what_wears_it_goes(page):
    """pasted, and a slide pasted, into a presentation without the kit"""
    pg, _, _ = page
    _import(pg, _deck("from"), _deck("to"))
    _kit(pg)
    pg.evaluate("SemApp.deckChoose('from')")
    time.sleep(0.9)
    _give(pg)
    click(pg, '#film-list .film-row[data-idx="1"]')
    time.sleep(0.8)
    pg.evaluate("SemApp.deckPres().slides[1].annots[1].color='@kit-gold~l40'")
    xy = pg.evaluate("""()=>{const r=document.querySelector(
      '.annot-layer .an-item[data-idx="1"]').getBoundingClientRect();
      return [r.x+20,r.y+r.height/2]}""")
    pg.mouse.click(*xy)
    time.sleep(0.4)
    pg.keyboard.press("Control+c")
    time.sleep(0.4)
    pg.evaluate("SemApp.deckChoose('to')")
    time.sleep(1.2)
    assert "kit-gold" not in (_p(pg, "(p.tokens||{}).c") or {})
    xy = pg.evaluate("""()=>{const r=document.querySelector('.annot-layer')
      .getBoundingClientRect();return [r.x+r.width*.5,r.y+r.height*.93]}""")
    pg.mouse.click(*xy)
    pg.keyboard.press("Control+v")
    time.sleep(1.2)
    _shot(pg, "pasted")
    d = _p(pg)
    got = [a for a in d["slides"][0]["annots"]
           if a.get("text") == "Plain words"]
    assert got and got[0]["color"] == "@kit-gold~l40"
    assert d["tokens"]["c"]["kit-gold"] == "#b8860b"
    names = pg.evaluate("""()=>[...document.querySelectorAll('.sw-tok')]
      .map(b=>b.getAttribute('aria-label')||'')""")
    assert any(n.startswith("Gold") for n in names)
    assert "kit" not in d


def test_a_kit_made_by_hand(page):
    pg, _, _ = page
    _import(pg, _deck())
    _open_kit(pg)
    _btn(pg, "New brand kit")
    pg.evaluate("""()=>{const n=document.querySelector('#kit-name');
      n.value='Group';n.dispatchEvent(new Event('input',{bubbles:true}));}""")
    _btn(pg, "Add a colour")
    pg.keyboard.type("Moss")
    time.sleep(0.2)
    # a colour's use moves to another one, and a style in it goes with it
    pg.evaluate("""()=>{const rows=[...document.querySelectorAll('.kit-crow')];
      const acc=rows.find(r=>r.querySelector('.kit-in').value==='Accent');
      const s=acc.querySelector('select');s.value='';
      s.dispatchEvent(new Event('change',{bubbles:true}));}""")
    time.sleep(0.3)
    pg.evaluate("""()=>{const rows=[...document.querySelectorAll('.kit-crow')];
      const m=rows[rows.length-1],s=m.querySelector('select');
      s.value='accent';s.dispatchEvent(new Event('change',{bubbles:true}));}""")
    time.sleep(0.3)
    # a picture from the slides
    _btn(pg, "From this presentation", "#kit-body")
    pg.wait_for_selector("#ask-more .kit-pic")
    pg.evaluate("document.querySelector('#ask-more .kit-pic').click()")
    _btn(pg, "Add to the kit", "#ask-dlg")
    time.sleep(0.6)
    _shot(pg, "made")
    # leaving with changes asks
    pg.evaluate("document.querySelector('#kit-close').click()")
    _ask(pg, "Save the changes to “Group”?")
    _btn(pg, "Save", "#ask-dlg")
    time.sleep(0.8)
    kits = pg.evaluate("window.SemDeckKit.load()")
    assert len(kits) == 1
    k = kits[0]
    cols = {c["name"]: c["k"] for c in k["colours"]}
    assert cols["Moss"] == "accent" and cols["Accent"].startswith("kit-")
    assert len(k["pics"]) == 1 and k["name"] == "Group"
    # deleted: a presentation using it would keep its own copy
    _open_kit(pg)
    _btn(pg, "Delete")
    _ask(pg, "Delete “Group”?")
    _btn(pg, "Delete the kit", "#ask-dlg")
    time.sleep(0.6)
    assert pg.evaluate("window.SemDeckKit.load()") == []


def _save_template(pg, name, keep=None, where=None):
    pg.evaluate("document.getElementById('mi-lbtpl').click()")
    _ask(pg, "Save as template")
    if keep is not None:
        pg.evaluate("""k=>document.querySelectorAll('.tpl-pick').forEach(b=>{
          const on=b.getAttribute('aria-pressed')==='true',
            want=k.includes(+b.dataset.i);if(on!==want) b.click();})""", keep)
    if where:
        pg.evaluate("""w=>document.querySelector('.tpl-where input[value="'+w
          +'"]').click()""", where)
    _shot(pg, "save-" + name)
    pg.evaluate("n=>{document.getElementById('ask-in').value=n;"
                "document.getElementById('ask-ok').click();}", name)
    time.sleep(0.9)


def _made(pg):
    """the file just made in the project: its row is picked in File
    control; its record"""
    pg.wait_for_function("""()=>document.getElementById('ask-dlg').hidden
      &&!!document.querySelector('#deck-folder .is-sel')""", timeout=8000)
    time.sleep(0.4)
    return pg.evaluate("""()=>{const k=document.querySelector(
      '#deck-folder .is-sel').dataset.key.slice(2);
      return JSON.parse(SemApp.deckRecord(k));}""")


def _open_made(pg):
    """opened from its row in File control, as a person does"""
    pg.evaluate("""()=>document.querySelector(
      '#deck-folder .fdp-row.is-sel .ct-go').click()""")
    pg.wait_for_function("!document.getElementById('deck-folder')",
                         timeout=8000)
    time.sleep(0.8)


def _cards(pg, sel):
    return pg.evaluate("""s=>[...document.querySelectorAll(s)].map(b=>
      b.querySelector('.nt-name').childNodes[0].textContent)""", sel)


def test_a_presentation_kept_as_a_template(page):
    pg, _, _ = page
    _import(pg, _deck(tokens={"c": {"page": "#fff4e0", "accent": "#aa0000"}},
                      masters={"m1": {"name": "Band", "bg": "#fff4e0"}},
                      layouts=[{"id": "my1", "label": "Mine", "items": []}],
                      styles={"h1": {"size": 6}}, page="4x3",
                      foot={"text": "Group"}))
    pg.evaluate("""()=>{SemApp.deckPres().slides[1].mast='m1';
      SemApp.deckPres().slides[0].comments=[{id:'c1',text:'x',t:1}];}""")
    _save_template(pg, "House talk", keep=[1])
    # offered in the question a new presentation asks, its picture its
    # first slide; pressed, the file behind the question becomes it
    pg.evaluate("SemApp.deckNew()")
    _ask(pg, "New presentation")
    pg.wait_for_selector("#ask-dlg .lb-tplown")
    time.sleep(0.5)
    _shot(pg, "new")
    assert _cards(pg, "#ask-dlg .tpl-card")[-1] == "House talk"
    pg.evaluate("[...document.querySelectorAll('#ask-dlg .tpl-card')].pop()"
                ".click()")
    time.sleep(0.8)
    _shot(pg, "name")
    d = _p(pg)
    assert len(d["slides"]) == 1 and d["slides"][0]["mast"] == "m1"
    assert d["slides"][0]["annots"][0]["text"] == "Methods"
    assert d["page"] == "4x3" and d["tokens"]["c"]["accent"] == "#aa0000"
    assert d["layouts"][0]["id"] == "my1" and d["styles"]["h1"]["size"] == 6
    assert d["foot"]["text"] == "Group" and "comments" not in d["slides"][0]
    # the question that names it has what it starts as, this one pressed
    on = _cards(pg, ".tpl-card[aria-pressed=true]")
    assert on == ["House talk"]
    # another, and back: the file behind becomes it, the name typed stays
    pg.fill("#ask-in", "June talk")
    pg.evaluate("""()=>document.querySelector('.tpl-card[data-tpl=blank]')
      .click()""")
    time.sleep(0.8)
    assert "masters" not in _p(pg) and _p(pg, "p.page||''") == ""
    pg.evaluate("""()=>document.querySelector('.tpl-card[data-tpl=lab]')
      .click()""")
    time.sleep(0.8)
    assert len(_p(pg, "p.slides")) == 6
    pg.evaluate("[...document.querySelectorAll('.tpl-card')].pop().click()")
    time.sleep(0.8)
    assert _p(pg, "p.page") == "4x3"
    assert pg.evaluate("document.getElementById('ask-in').value") == "June talk"
    # renamed and taken off, under its card; Escape calls off the name being
    # typed, and the question stays
    rename = """()=>[...document.querySelectorAll('#ask-dlg .tpl-tools button')]
      .find(b=>/Rename/.test(b.textContent)).click()"""
    pg.evaluate(rename)
    time.sleep(0.2)
    pg.keyboard.type("Not this")
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    assert not pg.evaluate("document.getElementById('ask-dlg').hidden")
    assert _cards(pg, "#ask-dlg .tpl-card")[-1] == "House talk"
    pg.evaluate(rename)
    time.sleep(0.2)
    pg.keyboard.type("Group talk")
    pg.keyboard.press("Enter")
    time.sleep(0.6)
    assert _cards(pg, "#ask-dlg .tpl-card")[-1] == "Group talk"
    assert [t["label"] for t in pg.evaluate("window.SemDeckTemplates.load()")] \
        == ["Group talk"]
    pg.evaluate("document.getElementById('ask-ok').click()")
    time.sleep(1.2)
    assert _p(pg, "p.name") == "June talk"
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    # its own file: the template is as it was, and a page loaded again has it
    pg.reload()
    pg.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    pg.evaluate("SemApp.deckLoad()")
    pg.wait_for_function("typeof SemApp.deckState==='function'", timeout=60000)
    time.sleep(1)
    pg.evaluate("SemApp.deckNew()")
    pg.wait_for_selector("#ask-dlg .lb-tplown")
    time.sleep(0.4)
    # Enter on a name typed here is not the question's own button, nor
    # Escape its Cancel
    rename = """()=>[...document.querySelectorAll('#ask-dlg .tpl-tools button')]
      .find(b=>/Rename/.test(b.textContent)).click()"""
    pg.evaluate(rename)
    time.sleep(0.2)
    pg.keyboard.type("Not this")
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    assert not pg.evaluate("document.getElementById('ask-dlg').hidden")
    assert _cards(pg, "#ask-dlg .tpl-card")[-1] == "Group talk"
    pg.evaluate(rename)
    time.sleep(0.2)
    pg.keyboard.type("Our talk")
    pg.keyboard.press("Enter")
    time.sleep(0.6)
    assert not pg.evaluate("document.getElementById('ask-dlg').hidden")
    assert _cards(pg, "#ask-dlg .tpl-card")[-1] == "Our talk"
    for _ in range(2):
        pg.evaluate("""()=>[...document.querySelectorAll('#ask-dlg .tpl-tools '
          +'button')].find(b=>/Remove/.test(b.textContent)).click()""")
        time.sleep(0.4)
    assert pg.evaluate("document.querySelectorAll('#ask-dlg .lb-tplown').length"
                       ) == 0
    assert pg.evaluate("window.SemDeckTemplates.load()") == []


def test_a_notebooks_figure_on_an_example_slide_travels(page):
    pg, _, _ = page
    ref = "example_climate_analysis::clim_map"
    _import(pg, {"name": "fig", "slides": [_slide(
        "s1", {"k": "cell", "x": 10, "y": 10, "w": 60, "h": 60, "ref": ref})],
        "emb": {ref: {"html": f'<div class="item"><img src="{SQUARE}"></div>',
                      "title": "Map"}}})
    time.sleep(1)
    t = pg.evaluate("()=>window.SemDeckTemplates.of(null,[0])")
    assert ref in t.get("emb", {}), (ref, list(t.get("emb", {})))


def test_a_board_and_a_poster_with_no_example(page):
    pg, _, _ = page
    _import(pg, {"name": "board", "kind": "starboard", "sbl": {"grid": "dots"},
                 "slides": [_slide("s1", _text("a", 20, 20, "Start"))]})
    _save_template(pg, "Map")
    pg.evaluate("document.getElementById('pr-newstar').click()")
    _ask(pg, "New starboard")
    pg.wait_for_selector(".tpl-card")
    time.sleep(0.5)
    assert _cards(pg, "#ask-dlg .tpl-card") == ["Blank", "Map"]
    pg.evaluate("[...document.querySelectorAll('.tpl-card')].pop().click()")
    time.sleep(0.9)
    _shot(pg, "board")
    assert _p(pg, "p.sbl.grid") == "dots" and _p(
        pg, "p.slides[0].annots[0].text") == "Start"
    assert pg.evaluate("document.getElementById('ask-in').value") == "Map"
    pg.keyboard.press("Enter")
    time.sleep(1)
    pg.keyboard.press("Escape")
    _import(pg, {"name": "wall", "page": "a1p", "tokens": {"c": {
        "page": "#eef4ff"}}, "slides": [_slide("s1", _text("a", 9, 9, "Big"))]})
    _save_template(pg, "Wall", keep=[])
    pg.evaluate("SemApp.deckNewPoster()")
    _ask(pg, "New poster")
    pg.wait_for_selector(".tpl-card")
    time.sleep(0.5)
    names = _cards(pg, "#ask-dlg .tpl-card")
    assert names[0] == "Blank" and names[-1] == "Wall" and "Poster" in names
    pg.evaluate("[...document.querySelectorAll('.tpl-card')].pop().click()")
    time.sleep(0.9)
    assert _p(pg, "p.page") == "a1p" and _p(pg, "p.tokens.c.page") == "#eef4ff"


def test_a_projects_own(page):
    pg, _, _ = page
    _import(pg, _deck())
    in_a_project(pg, "talk project")
    click(pg, "#sht-add")
    time.sleep(0.5)
    click(pg, "#sht-new-star")
    # its name is asked first; Cancel makes no starboard
    _ask(pg, "New starboard")
    pg.keyboard.press("Escape")
    time.sleep(1)
    bn = pg.evaluate("SemApp.projOn()")
    assert bn
    # a kit kept in the project, and its new presentations start with it
    _kit(pg)
    pg.evaluate("window.SemDeckKit.open({id:'bkuni'})")
    pg.wait_for_selector("#kit-start")
    pg.evaluate("""()=>{document.querySelector('.kit-tick input[data-to=proj]')
      .click();document.querySelector('#kit-save').click();}""")
    time.sleep(1)
    pg.evaluate("document.querySelector('#kit-start').click()")
    time.sleep(0.5)
    _shot(pg, "project")
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    rec = pg.evaluate("n=>JSON.parse(JSON.stringify(SemApp.projRec?"
                      "SemApp.projRec(n):null))", bn)
    if rec:
        assert rec["kit"] == "bkuni"
        assert any(f["path"] == "brand kits/University.junoview-kit"
                   for f in rec["files"])
    # a new presentation starts in the kit: chosen in the question that
    # names it, and made on Create, not opened (File control picks its row)
    click(pg, "#sht-add")
    time.sleep(0.5)
    click(pg, "#sht-new-pres")
    _ask(pg, "New presentation")
    pg.wait_for_selector(".tpl-card")
    time.sleep(0.8)
    _shot(pg, "project-new")
    assert pg.evaluate("document.querySelector('#tpl-kit').value") == "bkuni"
    # started as another, it is still in the kit
    pg.evaluate("document.querySelector('.tpl-card[data-tpl=lab]').click()")
    time.sleep(0.5)
    pg.keyboard.press("Enter")
    made = _made(pg)
    assert len(made["slides"]) == 6 and made["kit"]["id"] == "bkuni"
    assert made["tokens"]["c"]["heading"] == "#002147"
    # a template of the project's: a file of it, offered there
    _open_made(pg)
    _save_template(pg, "Group meeting", keep=[0, 1], where="proj")
    click(pg, "#sht-add")
    time.sleep(0.5)
    click(pg, "#sht-new-pres")
    _ask(pg, "New presentation")
    pg.wait_for_selector(".tpl-card")
    time.sleep(0.8)
    assert _cards(pg, "#ask-dlg .tpl-card")[-1] == "Group meeting"
    pg.evaluate("[...document.querySelectorAll('.tpl-card')].pop().click()")
    time.sleep(0.5)
    pg.keyboard.press("Enter")
    assert len(_made(pg)["slides"]) == 2
    assert pg.evaluate("window.SemDeckTemplates.load()") == []

    # either file opened is what it is
    def row(words):
        assert pg.evaluate("""w=>{const r=[...document.querySelectorAll(
          '.pjt-row')].find(x=>x.textContent.includes(w));if(!r) return 0;
          r.dispatchEvent(new MouseEvent('dblclick',{bubbles:true}));
          return 1;}""", words), words
        time.sleep(0.8)

    row("University.junoview-kit")
    assert pg.evaluate("document.querySelector('#kit-name').value") \
        == "University"
    pg.keyboard.press("Escape")
    time.sleep(0.4)
    # a template's file asks the new presentation's name, nothing more
    row("Group meeting.junoview-template")
    assert _ask(pg).startswith("New presentation")
    assert pg.evaluate("document.getElementById('ask-in').value").startswith(
        "Group meeting")
    pg.keyboard.press("Enter")
    assert len(_made(pg)["slides"]) == 2
