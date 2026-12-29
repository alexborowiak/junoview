"""New presentation offers starting decks as well as blank.

The one question a new presentation asks has what it starts as under its
name: Blank is marked (and Enter keeps it), and four decks (a conference
talk, a lab meeting, a thesis defence and an A0 poster) are drawn from the
decks they make. A starting deck is data: each slide names a layout from
the catalogue and what goes in its text slots, with real words for a
section's own name and placeholder prompts for what you will write.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets


def _cut(js: str, head: str) -> str:
    at = js.index(head)
    end = js.index("\n  ];\n", at) + 4
    return js[at:end]


def _data() -> dict | None:
    """The template list and the layout catalogue, as the JS has them."""
    eng = js_engine()
    if eng is None:
        return None
    cmd, env = eng
    js = assets.deck_js()
    src = (_cut(js, "  var LAYOUTS=[") + "\n"
           + _cut(js, "  var DECK_TEMPLATES=[") + "\n"
           + "console.log(JSON.stringify({layouts: LAYOUTS.map(l => ({id: "
           "l.id, texts: l.items.filter(i => i.k === 'text').length})), "
           "templates: DECK_TEMPLATES}));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.js"
        p.write_text(src, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_four_starting_decks():
    data = _data()
    if data is None:
        pytest.skip("no JS engine")
    ids = [t["id"] for t in data["templates"]]
    assert ids == ["talk", "lab", "defence", "poster"]
    poster = data["templates"][3]
    assert poster["page"] == "a0p"
    assert poster["slides"] == [["poster-3col", []]]


def test_every_slide_names_a_real_layout_and_fits_its_slots():
    data = _data()
    if data is None:
        pytest.skip("no JS engine")
    slots = {lay["id"]: lay["texts"] for lay in data["layouts"]}
    for t in data["templates"]:
        for lay, words in t["slides"]:
            assert lay in slots, (t["id"], lay)
            # never more words than the layout has boxes for them
            assert len(words) <= slots[lay], (t["id"], lay, words)
            for w in words:
                assert isinstance(w, str) or set(w) == {"ph"}, w


def test_sections_start_in_order_and_on_a_slide():
    data = _data()
    if data is None:
        pytest.skip("no JS engine")
    for t in data["templates"]:
        starts = [s[1] for s in t.get("secs", [])]
        assert starts == sorted(starts), t["id"]
        assert all(0 <= i < len(t["slides"]) for i in starts), t["id"]
        if starts:
            assert starts[0] == 0, t["id"]   # no slide left outside


def test_new_presentation_asks_one_question_and_starts_blank(out):
    html = assets.deck_html()
    # no picker before the question: the question holds what it starts as
    assert 'id="nt-dlg"' not in html and 'id="nt-blank"' not in html
    js = assets.deck_js()
    assert "#nt-dlg" not in js
    assert "  function newPresentation(){newBlankPresentation();}" in js
    assert "  function newBlankPresentation(){" in js
    ask = js[js.index("  function askNewFileName(tpl){"):]
    ask = ask[:ask.index("\n  }\n") + 4]
    # its name, what it starts as and, until answered once, where it is kept
    assert "askText({title:NEW_SAYS[kind]||'New file',label:'Name'," in ask
    assert "if(strip) strip(h);" in ask and "if(asks) where=nfWhere(h);" in ask
    assert "if(where&&v!=null) saveWhereTake(where());" in ask
    assert "deck:'New presentation',poster:'New poster'," in js


def test_a_template_is_made_by_the_layouts_new_slide_uses():
    js = assets.deck_js()
    fn = js[js.index("  function tplSlide(spec){"):]
    fn = fn[:fn.index("\n  }\n") + 4]
    assert "applyLayout(s,layoutById(spec[0]));" in fn
    # words are content; prompts are placeholders, faint while editing
    # and never shown in the show or a print
    assert "if(typeof w==='string'){a.text=w;delete a.ph;}" in fn
    assert "else if(w.ph){a.text=w.ph;a.ph=2;}" in fn
    build = js[js.index("  function tplBuild(t){"):]
    build = build[:build.index("\n  }\n") + 4]
    # built against the new deck, and the deck in hand put back after
    assert "    pres=d;\n    try{" in build
    assert "} finally {pres=keep;}" in build


def test_the_kinds_of_talk_are_told_apart():
    data = _data()
    if data is None:
        pytest.skip("no JS engine")
    themes = {t["id"]: t.get("theme") for t in data["templates"]}
    # a conference talk on the page a blank presentation has; a lab meeting
    # and a thesis defence each in a colour theme of their own
    assert themes == {"talk": None, "lab": "paper", "defence": "business",
                      "poster": None}
    js = assets.deck_js()
    for th in ("paper", "business"):
        assert f"{{id:'{th}',label:" in js       # a theme the editor has
    build = js[js.index("  function tplBuild(t){"):]
    build = build[:build.index("\n  }\n") + 4]
    # worn before the first slide is made, so every box is made in it
    assert (build.index("if(t.theme) tplWear(t.theme);")
            < build.index("d.slides.push(tplSlide(spec));"))
    # on a card a prompt's words are the sample of its slide
    sheet = js[js.index("  function ntSheet(d){"):]
    sheet = sheet[:sheet.index("\n  }\n") + 4]
    assert ("(show.annots||[]).forEach(function(a){if(a&&a.ph) delete a.ph;});"
            in sheet)
    assert "try{m=miniDiagram(show);}" in sheet


def test_a_template_wears_its_theme_as_data():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    js = assets.deck_js()
    src = (
        "var pres={slides:[]};"
        "function deep(o){return JSON.parse(JSON.stringify(o));}"
        "var STYLE_DEFAULTS={h1:{label:'Heading 1'},body:{label:'Body'}};"
        "function deckStyles(){if(!pres.styles) pres.styles={};"
        "return pres.styles;}"
        "var TH={id:'paper',tokens:{c:{page:'#fbfaf6',ink:'#2b2b2b'}},"
        "styles:{h1:{color:'@heading',bg:'none',bdc:'none'},"
        "body:{color:'@ink',bg:'@surface'}}};"
        "function colourThemeById(id){return id==='paper'?TH:null;}\n"
        + lift_fn(js, "tplWear") + "\n"
        "tplWear('no such theme');var a=JSON.stringify(pres);"
        "pres.styles={body:{label:'Mine',size:4}};"
        "tplWear('paper');TH.tokens.c.page='changed since';"
        "console.log(JSON.stringify({a:a,p:pres}));\n")
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "t.js"
        f.write_text(src, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(f)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    got = json.loads(r.stdout.strip().splitlines()[-1])
    assert got["a"] == '{"slides":[]}'              # no theme: nothing
    p = got["p"]
    # the theme's palette, a copy of it
    assert p["tokens"] == {"c": {"page": "#fbfaf6", "ink": "#2b2b2b"}}
    # its colours on the styles, by reference, over what a style had
    assert p["styles"]["h1"] == {"label": "Heading 1", "color": "@heading",
                                 "bg": "none", "bdc": "none"}
    assert p["styles"]["body"] == {"label": "Mine", "size": 4,
                                   "color": "@ink", "bg": "@surface"}


def test_the_poster_prompt_fits_its_box():
    js = assets.deck_js()
    assert "text:'Your finding, in one line',size:3.1,b:1," in js
    assert "Poster title — the finding in one line" not in js


def test_the_cards_are_one_row_of_the_question():
    css = assets.deck_css()
    # Blank, the three talks and the poster side by side at a laptop's width
    assert (".ask-dlg.ask-wide.ask-cards .aa-box.ask-box{"
            "width:min(940px,94vw);}") in css
    # the strip that draws the cards says so; the question forgets it
    js = assets.deck_js()
    assert "if(askDlg) askDlg.classList.add('ask-cards');" in js
    assert "dlg.classList.remove('ask-cards','ask-fit');" in js
    assert (".tpl-grid{grid-template-columns:repeat(auto-fill,"
            "minmax(150px,1fr));}") in css
