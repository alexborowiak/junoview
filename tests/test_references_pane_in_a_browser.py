# ruff: noqa: F811
"""The References tab as Word has it, in a browser: each group's verb a
full-height button, Sources beside Citations, New .bib file. All
references is a pane down the side: found by name, Used here / Not used /
All, each source read as its citation, its title or its key, Cite from the
row, Maximise over the page and Open as a tab.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``). Set
``JUNOVIEW_SHOTS`` to a folder to keep a screenshot of each step.
"""

from __future__ import annotations

import os

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)
from test_references_tab_in_a_browser import project, select_box  # noqa: F401

DECK = [{"layout": "blank", "sid": "s0", "annots": [
    {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE},
    {"k": "text", "x": 10, "y": 10, "w": 50, "h": 12, "size": 3,
     "text": "Ice is thinning [@smith2020]"}]},
    {"layout": "blank", "sid": "s1", "annots": []}]

BIB = """()=>{const p=SemApp.deckPres();p.bib={
  smith2020:{type:'article',author:'Smith, Jane',year:'2020',
    title:'Sea ice',journal:'Nature',doi:'10.1/si'},
  lee2019:{type:'book',author:'Lee, Ann and Park, Bo',year:'2019',
    title:'Salinity',publisher:'CUP'},
  ng2021:{type:'phdthesis',author:'Ng, Tui',year:'2021',
    title:'Melt ponds',school:'Otago'}};SemApp.deckGo(1);SemApp.deckGo(0);}"""

PRES = ("window.SemDeckParse(window.SemDeckFileHtml())"
        ".presentations[0]")

LABELS = ("[...document.querySelectorAll('#refp-list .refp-row')]"
          ".map(r=>r.querySelector('.ct-ref').textContent)")
# a link's click, caught: the name and words of the file it saves
SAVED = """()=>{const k=HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click=function(){
    if(!this.download) return k.call(this);
    fetch(this.href).then(r=>r.text()).then(t=>{
      window.__saved={name:this.download,text:t};});};}"""
COUNTS = ("[...document.querySelectorAll('#citepane .refp-view')]"
          ".map(b=>[b.dataset.view,b.querySelector('.refp-n').textContent,"
          "b.getAttribute('aria-pressed')])")


def shot(pg, name):
    where = os.environ.get("JUNOVIEW_SHOTS")
    if where:
        pg.screenshot(path=os.path.join(where, f"{name}.png"))


def refs_tab(pg):
    pg.evaluate("document.getElementById('rbn-tab-lbrefs').click()")
    pg.wait_for_timeout(400)


def test_the_references_tab_is_words_and_full_buttons(open_deck):
    pg = open_deck(DECK)
    refs_tab(pg)
    groups = pg.evaluate("[...document.querySelectorAll('#edit-tools "
                         ".rbn-grp[data-tab=lbrefs]')].filter(g=>g.offsetWidth>0)"
                         ".map(g=>g.querySelector('.rbn-lab').textContent)")
    # Sources beside Citations
    assert groups[:3] == ["Sources", "Citations", "Captions"], groups
    # each group's verb is the ribbon's full height; the rest two high
    hs = pg.evaluate("""(ids)=>ids.map(i=>Math.round(document
      .getElementById(i).getBoundingClientRect().height))""",
                     ["ref-add", "lb-cite", "lb-ref", "ref-import", "lb-bib"])
    assert hs[0] == hs[1] == hs[2] and hs[0] > 2 * hs[3] - 8, hs
    assert hs[3] == hs[4], hs
    words = pg.evaluate("(ids)=>ids.map(i=>document.getElementById(i)"
                        ".textContent.trim())",
                        ["ref-add", "ref-import", "ref-file", "lb-refs-tab",
                         "ref-export", "lb-cite", "lb-bib", "ref-cap",
                         "lb-ref"])
    assert words == ["Add reference", "Import .bib", "New .bib file",
                     "All references", "Export .bib", "Insert citation",
                     "Bibliography", "Insert caption", "Cross-reference"], words
    # a logbook's lists of figures and tables are a logbook's
    assert pg.evaluate("[document.getElementById('lb-lof').offsetWidth,"
                       "document.getElementById('lb-lot').offsetWidth]") == [0, 0]
    # no project: a .bib has nowhere to be kept, so there is no New .bib file
    assert pg.evaluate("document.getElementById('ref-file').hidden")
    # one row, nothing folded, at a laptop's window and narrower
    for w in (1320, 1200, 1100):
        pg.set_viewport_size({"width": w, "height": 800})
        pg.wait_for_timeout(500)
        st = pg.evaluate("""(()=>{const gs=[...document.querySelectorAll(
          '#edit-tools .rbn-grp[data-tab=lbrefs]')].filter(g=>g.offsetWidth>0);
          return {tops:[...new Set(gs.map(g=>Math.round(
            g.getBoundingClientRect().top)))].length,
            folded:gs.filter(g=>g.classList.contains('rbn-folded')).length};
          })()""")
        assert st["tops"] == 1, (w, st)
        if w >= 1200:
            assert st["folded"] == 0, (w, st)
    pg.set_viewport_size({"width": 1320, "height": 800})
    pg.wait_for_timeout(400)
    shot(pg, "r1-references-tab")


def test_all_references_is_a_pane_down_the_side(open_deck):
    pg = open_deck(DECK)
    pg.evaluate(BIB)
    pg.wait_for_timeout(300)
    refs_tab(pg)
    slide_w = pg.evaluate("document.querySelector('#deck-stage .slide')"
                          ".getBoundingClientRect().width")
    pg.evaluate("document.getElementById('lb-refs-tab').click()")
    pg.wait_for_selector("#citepane:not([hidden])")
    pg.wait_for_selector("#refp-list .refp-row")
    # down the side: the page gives up the width, still in sight
    side = pg.evaluate("""(()=>{const p=document.getElementById('citepane')
      .getBoundingClientRect(),s=document.querySelector('#deck-stage .slide')
      .getBoundingClientRect();return {pl:p.left,sr:s.right,sw:s.width}})()""")
    assert side["sr"] <= side["pl"] + 1 and side["sw"] < slide_w, side
    assert pg.evaluate("document.querySelector('#citepane .selpane-h span')"
                       ".textContent") == "References"
    # used here first: what this file cites
    assert pg.evaluate(COUNTS) == [["used", "1", "true"],
                                   ["unused", "2", "false"],
                                   ["all", "3", "false"]]
    assert pg.evaluate(LABELS) == ["Smith 2020"]
    assert pg.evaluate("document.querySelector('#refp-list .ct-num')"
                       ".textContent") == "[1]"
    shot(pg, "r2-pane-used")
    pg.click("#citepane .refp-view[data-view=unused]")
    assert pg.evaluate(LABELS) == ["Lee & Park 2019", "Ng 2021"]
    pg.click("#citepane .refp-view[data-view=all]")
    assert pg.evaluate(LABELS) == ["Lee & Park 2019", "Ng 2021", "Smith 2020"]
    # found by name
    pg.fill("#refp-q", "salin")
    pg.wait_for_timeout(200)
    assert pg.evaluate(LABELS) == ["Lee & Park 2019"]
    assert pg.evaluate(COUNTS)[2][1] == "1"
    pg.fill("#refp-q", "otago")
    pg.wait_for_timeout(200)
    assert pg.evaluate(LABELS) == ["Ng 2021"]
    pg.fill("#refp-q", "")
    pg.wait_for_timeout(200)
    # by title, by key
    pg.click("#citepane .refp-show[data-show=title]")
    assert pg.evaluate(LABELS) == ["Melt ponds", "Salinity", "Sea ice"]
    pg.click("#citepane .refp-show[data-show=key]")
    assert pg.evaluate(LABELS) == ["lee2019", "ng2021", "smith2020"]
    pg.click("#citepane .refp-show[data-show=cite]")
    # a row pressed opens to its full reference and its verbs
    pg.click("#refp-list .refp-row[data-key=smith2020] .refp-main")
    assert pg.evaluate("document.querySelector('#refp-list .refp-row"
                       "[data-key=smith2020]').classList.contains('open')")
    more = pg.inner_text("#refp-list .refp-row[data-key=smith2020] .refp-more")
    assert "Sea ice" in more and "[@smith2020]" in more, more
    shot(pg, "r3-pane-all-open")
    # Cite from the row: at the end of the selected text box
    select_box(pg, 1)
    assert not pg.evaluate("document.getElementById('citepane').hidden")
    pg.click("#refp-list .refp-row[data-key=lee2019] .refp-cite")
    pg.wait_for_timeout(500)
    p = pg.evaluate(PRES)
    assert p["slides"][0]["annots"][1]["text"] \
        == "Ice is thinning [@smith2020] [@lee2019]", p["slides"][0]["annots"][1]
    assert pg.evaluate(COUNTS)[0][1] == "2"
    # Maximise: over the whole page, each row with its full reference
    pg.click("#citepane-max")
    pg.wait_for_timeout(300)
    mx = pg.evaluate("""(()=>{const p=document.getElementById('citepane')
      .getBoundingClientRect(),w=document.getElementById('deck-stage')
      .getBoundingClientRect();return {pw:p.width,ww:w.width,
      t:document.getElementById('citepane-max').textContent.trim(),
      full:[...document.querySelectorAll('#refp-list .refp-full')]
        .filter(f=>f.offsetHeight>0).length}})()""")
    assert mx["pw"] >= mx["ww"] - 2 and mx["t"] == "Restore", mx
    assert mx["full"] == 3, mx
    shot(pg, "r4-pane-maximised")
    pg.click("#citepane-max")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.getElementById('citepane').getBoundingClientRect()"
                       ".width") < 500
    # its edge tab, once opened
    assert pg.evaluate("(()=>{const t=document.querySelector("
                       "'.pane-tab[data-pane=citepane]');return !!t&&!t.hidden})()")
    # Export .bib: what is listed -- the file caught as it is saved
    pg.click("#citepane .refp-view[data-view=unused]")
    pg.evaluate(SAVED)
    pg.click("#refp-export")
    pg.wait_for_function("!!window.__saved")
    saved = pg.evaluate("window.__saved")
    assert saved["name"] == "talk.bib", saved
    assert "@phdthesis{ng2021," in saved["text"], saved
    assert "smith2020" not in saved["text"], saved
    # Open as a tab: the References page
    pg.click("#citepane-tab")
    pg.wait_for_function("(()=>{const p=document.getElementById('refs-page');"
                         "return !!p&&p.offsetWidth>0})()")
    pg.wait_for_timeout(500)
    shot(pg, "r7-references-page")


def test_a_file_open_by_itself_puts_a_new_bib_in_its_project(project):
    pg = project
    pg.evaluate("SemApp.deckChoose('Trip - notes')")
    pg.wait_for_function("(SemApp.deckState()||{}).name==='Trip - notes'")
    pg.wait_for_timeout(800)
    assert pg.evaluate("SemApp.projOn()") == ""
    refs_tab(pg)
    assert not pg.evaluate("document.getElementById('ref-file').hidden")
    pg.evaluate("document.getElementById('ref-file').click()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    pg.fill("#ask-in", "sea ice")
    pg.click("#ask-ok")
    pg.wait_for_selector("#citepane:not([hidden])")
    # the pane shows it, and the file is still open by itself
    assert "sea ice.bib" in pg.inner_text("#refp-bibbar")
    assert pg.evaluate("SemApp.projOn()") == ""
    pg.click("#qat-proj")
    pg.wait_for_function("SemApp.projOn()==='Trip'", timeout=20000)
    assert pg.evaluate("SemApp.projFiles().map(f=>f.path)") \
        == ["sea ice.bib"]


def test_new_bib_file_is_named_and_shown_in_the_pane(project):
    pg = project
    pg.evaluate("SemApp.deckFolderOpen('Trip','Trip - notes')")
    pg.wait_for_function("SemApp.projOn&&SemApp.projOn()==='Trip'",
                         timeout=20000)
    pg.wait_for_timeout(800)
    refs_tab(pg)
    assert not pg.evaluate("document.getElementById('ref-file').hidden")
    pg.evaluate("document.getElementById('ref-file').click()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    assert pg.evaluate("document.getElementById('ask-in').value") \
        == "references.bib"
    pg.fill("#ask-in", "sea ice")
    pg.click("#ask-ok")
    pg.wait_for_selector("#citepane:not([hidden])")
    files = pg.evaluate("SemApp.projFiles().map(f=>[f.id,f.path])")
    assert [f[1] for f in files] == ["sea ice.bib"], files
    # shown in the pane, not opened as a tab of its own
    assert pg.evaluate("SemApp.projPage()") in ("", None)
    assert pg.evaluate("document.getElementById('refp-in').value") \
        == "p:" + files[0][0]
    assert "sea ice.bib" in pg.inner_text("#refp-bibbar")
    shot(pg, "r5-new-bib")
    # Add reference from the pane keeps it in that file
    pg.click("#refp-add")
    pg.wait_for_function("!document.getElementById('src-dlg').hidden")
    # the form puts the caret in its DOI box a tick after it opens
    pg.wait_for_function("document.activeElement.id==='src-find'")
    from test_references_by_hand_in_a_browser import src_fill
    src_fill(pg, kind="Thesis", author="Ng, Tui", title="Melt ponds",
             school="Otago", year="2021")
    text = pg.evaluate("SemApp.projFiles()[0].text")
    assert "@phdthesis{ng2021," in text, text
    assert pg.evaluate(LABELS) == ["Ng 2021"]
    shot(pg, "r6-new-bib-with-a-source")
    # a second .bib is a second name, offered free
    pg.evaluate("document.getElementById('ref-file').click()")
    pg.wait_for_function("!document.getElementById('ask-dlg').hidden")
    assert pg.evaluate("document.getElementById('ask-in').value") \
        == "references.bib"
    pg.keyboard.press("Escape")
    # Open as a tab: that file's own tab
    pg.click("#refp-bibtab")
    pg.wait_for_function(f"SemApp.projPage()==='f:{files[0][0]}'")
    pg.wait_for_timeout(500)
    acts = pg.evaluate("[...document.querySelectorAll('#deck-pfile .pfp-acts "
                       ".dbtn')].map(b=>b.textContent.trim())")
    assert acts[:3] == ["Add reference", "Add by DOI", "Import .bib"], acts
    assert "All references" in acts, acts
    shot(pg, "r8-bib-tab")
