"""Notebook-handling behaviours that a later change could quietly undo.

- a cell's figure pager sits above its figures, worded;
- the outline (the rail of headings) has a drag edge, its width kept;
- a refresh brings back the tabs that were open in this browser tab;
- a tab you are not looking at can be unloaded and comes back as you left
  it: its filters through its saved layout, the card you were reading
  through napBack;
- a large notebook's figures are drawn at Low;
- a repository's group chip is the repository, and its tab is not drawn;
- favourites and several files can be ticked and opened at once.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets


def _app() -> str:
    return assets.app_js()


def test_the_outline_has_a_drag_edge_and_keeps_its_width():
    src = _app()
    assert "railEdge.id='rail-edge'" in src
    assert "localStorage.setItem('junoview:rail-w',String(w))" in src
    # core.css declares --rail-w on `*`: a value on <html> reaches nothing
    assert "--rail-w:300px;" in assets.core_css()
    rw = lift_fn(src, "railW")
    assert "'*{--rail-w:'+w+'px}'" in rw
    assert "documentElement" not in rw
    css = assets.app_css()
    assert ".rail-edge{position:fixed;" in css
    assert "body:not(.tocshow) .rail-edge" in css


def test_a_refresh_brings_the_tabs_back_and_a_new_visit_does_not():
    src = _app()
    # sessionStorage: a refresh finds them, a new browser tab starts empty
    keep = lift_fn(src, "napKeep")
    assert "sessionStorage.setItem(NAP_SS" in keep
    assert "localStorage" not in keep
    assert "window.addEventListener('pagehide',function(){napKeep(true);});" in src
    boot = src[src.index("  rpRestore();"):]
    assert boot.index("activate(APP.order[0]);") < boot.index("napRestore();")
    rest = lift_fn(src, "napRestore")
    assert "napRegister(t)" in rest
    # with Off, or a small one under Large, the rest are read behind
    assert "p.mode==='off'||((p.mode==='large'||p.mode==='total')" in rest


def test_a_sleeping_tab_comes_back_as_it_was_left():
    src = _app()
    nap = lift_fn(src, "napShell")
    assert "saveLayout(stem)" in nap and "shellTeardown(old)" in nap
    can = lift_fn(src, "napCan")
    for need in ("sh.trace", "sh.repo", "sh.collection", "sh.version",
                 "stem===APP.active", "!sh.path"):
        assert need in can, need
    mount = lift_fn(src, "mountShellHTML")
    # a placeholder is not a view to keep: the saved layout comes back
    assert "var keep=(old&&old.el&&!napped)?captureViewState(old.el):null;" in mount
    assert "APP.shells[stem].napBack=old.napAt" in mount
    act = lift_fn(src, "activate")
    # read while on screen, timed once it is not the tab in front
    assert act.index("napNote(napWas)") < act.index("APP.active=stem;")
    assert act.index("APP.active=stem;") < act.index("napLater(napWas)")
    assert "napShown(stem);" in act
    shown = lift_fn(src, "napShown")
    assert "if(!behindNow) napWake(stem,false)" in shown
    assert "readingBack(sh.el,at,0)" in shown
    # the reader may name a file otherwise than the guess: it replaces it
    wake = lift_fn(src, "napWake")
    assert "stemNow!==stem&&APP.shells[stemNow]" in wake
    assert "tab-asleep" in lift_fn(src, "makeTab")
    assert "'tab-asleep'" in lift_fn(src, "renderTabs")
    # its own menu, and View's button
    assert "row('pause','Unload notebook to save memory'" in lift_fn(
        src, "tmOpen")
    page = assets.page_template()
    assert 'id="tab-unload"' in page and "Unload tabs: Large" in page


def test_a_large_notebook_draws_its_figures_at_low():
    src = _app()
    want = lift_fn(src, "jvqWant")
    assert want.index("if(JVQ_CAP[own]) return own;") < want.index("jvqInLarge")
    big = lift_fn(src, "jvqInLarge")
    assert "napPrefs().lowbig" in big and "napIsLarge(sh)" in big
    prefs = lift_fn(src, "napPrefs")
    assert "lowbig:o.lowbig!==false" in prefs
    assert ("var NAP_DEF={mode:'large',mb:15,figs:40,after:60,total:150};"
            in src)


def test_a_repositorys_group_is_the_repository():
    src = _app()
    place = lift_fn(src, "tabsPlaceIn")
    assert "u.el[e.k].classList.toggle('tg-lead',lead)" in place
    assert "if(tabRepoLead(u.el[seq[j].k],gs[e.g])" in place
    assert "classList.contains('project-empty-lead')) continue;" in place
    assert ".tg-lead{display:none!important;}" in assets.app_css()
    assert "if(tgRepoStem(parts[1])) tgRepoGo(parts[1]);" in lift_fn(
        src, "applyHash")
    # what its group's page did, on its page; and its Close
    shell = lift_fn(src, "rpShell")
    assert "closeNotebook(rtvKey(rt.key));" in shell
    assert "tgfSetSolo(g,grpSolo.checked)" in shell
    assert "rtvEach(rpGroupLine);" in lift_fn(src, "tabsArrange")


def test_favourites_and_several_opened_at_once():
    src = _app()
    click = lift_fn(src, "rpClick")
    assert click.index("'.rp-fav'") < click.index("rpOpenFile(")
    assert "rpTick(rt,b.dataset.p,e.shiftKey)" in click
    assert "if(!rt.q) rpFavSection(rt,body);" in lift_fn(src, "rpRender")
    many = lift_fn(src, "rpOpenMany")
    assert "napRegister({path:target" in many
    assert "f.sz>=p.mb*1048576" in many
    assert "rpOpenFile(rt,path,true)" in many
    # the sizes the listing gave are kept with it
    assert "st.sizes=st.files?sizes:null;" in lift_fn(src, "rpTake")
    assert "sz:(st.sizes&&st.sizes[p])||0" in lift_fn(src, "rpList")


def test_no_new_top_level_name_is_used_twice():
    import re
    from collections import Counter
    names = re.findall(r"^  function (\w+)\(", _app(), re.M)
    assert [n for n, c in Counter(names).items() if c > 1] == []
