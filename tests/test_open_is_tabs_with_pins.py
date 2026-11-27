"""Open is one layer: a tab per kind, each with its ways to open and its
Pinned and Recent lists.

The markup and the wiring are read as text here. The same things used by
clicking are in test_open_is_tabs_with_pins_in_a_browser.py.
"""

from __future__ import annotations

from helpers_js import lift_fn
from junoview import assets, branding


def _pop() -> str:
    page = assets.page_template()
    return page.split('<div class="open-pop" id="open-pop"', 1)[1].split(
        "<!-- A single presentation library", 1)[0]


def _app() -> str:
    return assets.app_js()


def test_one_layer_a_tab_per_kind():
    pop = _pop()
    # no row of buttons over columns any more
    assert "op-cols" not in pop and "op-cols" not in assets.app_css()
    tabs = pop.split('role="tablist"', 1)[1].split("</div>", 1)[0]
    for kind, words, ic in (("nb", "Notebooks", "nb"),
                            ("pres", "Presentations", "present"),
                            ("repo", "Repositories", "repo")):
        b = tabs.split(f'id="op-tab-{kind}"', 1)[1].split("</button>", 1)[0]
        assert 'role="tab"' in tabs and f'aria-controls="op-p-{kind}"' in b
        assert f'<i data-ic="{ic}"></i> {words}' in b
        assert ic in branding._ICON_PATHS
        assert f'<section class="op-panel" id="op-p-{kind}" role="tabpanel"' \
            in pop
    # one panel shown at a time: the first is not hidden, the others are
    assert pop.index('id="op-p-nb" role="tabpanel"\n    aria-labelledby='
                     '"op-tab-nb">') > 0
    for kind in ("pres", "repo"):
        sec = pop.split(f'id="op-p-{kind}"', 1)[1].split(">", 1)[0]
        assert "hidden" in sec, kind


def test_each_tab_has_its_ways_in_then_pinned_then_recent():
    pop = _pop()
    nb = pop.split('id="op-p-nb"', 1)[1].split("</section>", 1)[0]
    assert '<form class="op-link" id="op-nb-form">' in nb
    assert 'id="op-nb-in"' in nb and "From this computer" in nb
    pr = pop.split('id="op-p-pres"', 1)[1].split("</section>", 1)[0]
    for door, words in (("pr-new", "New presentation"),
                        ("presentation-hub-file", "From this computer"),
                        ("presentation-hub-pptx", "Import .pptx"),
                        ("ot-open", "All presentations")):
        b = pr.split(f'data-for="{door}"', 1)[1].split("</button>", 1)[0]
        assert words in b and "<i data-ic=" in b, door
    rp = pop.split('id="op-p-repo"', 1)[1].split("</section>", 1)[0]
    assert '<form class="op-link" id="op-repo-form">' in rp
    assert 'placeholder="owner/name, or a GitHub link"' in rp
    assert 'id="op-repo-err"' in rp and 'id="op-repo-here"' in rp
    for sec, kind in ((nb, "nb"), (pr, "pres"), (rp, "repo")):
        assert sec.index('<h3 class="op-h">Pinned</h3>') < sec.index(
            f'id="op-{kind}-pins"') < sec.index(
            '<h3 class="op-h">Recent</h3>') < sec.index(f'id="op-{kind}"')


def test_the_lists_are_pinned_and_recent_each_row_with_its_pin():
    fill = lift_fn(_app(), "opFill")
    # notebooks and repositories: Home's pins (nbPinToggle)
    assert "pinButton(p,on,'recent-pin op-pin')" in fill
    assert "pinButton(k,on,'recent-pin op-pin')" in fill
    # presentations: the editor's (deckPinToggle), redrawn here
    pin = lift_fn(_app(), "opDeckPin")
    assert "APP.deckPinToggle(name);" in pin and "opFill();" in pin
    assert "opDeckPin(p.name,!!p.pinned)" in fill
    # pinned rows go in Pinned, the rest in Recent, as many as the Open
    # dialog lists
    assert "nbPins.forEach(function(p){nbRow(nbp,p,true);});" in fill
    assert "pins.indexOf(p)<0;}).slice(0,12);" in fill
    # an empty list names what it would hold
    for none in ("No pinned notebooks", "No recent notebooks",
                 "No pinned repositories", "No recent repositories"):
        assert "'" + none + "'" in fill, none
    assert "opNone(prp,'No pinned '+noun)" in fill
    assert "opNone(pr,'No recent '+noun)" in fill
    assert "OP_PINS_NONE" not in _app() and "'None yet'" not in fill
    # a notebook's row is its name, the path on hover, as Home's; one
    # already open says so, and its tooltip what a click does
    assert "open?'Open':''," in fill
    assert "open?'Switch to this notebook':'Open '+sp.path," in fill
    # a Recent row can be taken off the list (Remove from Recent); a
    # pinned one is unpinned instead
    assert "on?null:recentX(p,'recent-x op-x'));" in fill
    assert "on?null:recentX(k,'recent-x op-x'));" in fill
    # a pin made anywhere redraws the pop-up while it is up
    assert "if(opShown()) opFill();" in lift_fn(_app(), "nbPinToggle")
    # the row and its pin are side by side, not a button in a button
    row = lift_fn(_app(), "opRow")
    assert "w.className='op-item';" in row and "if(pin) w.appendChild(pin);" \
        in row


def test_the_link_boxes_are_the_dialogs_own():
    src = _app()
    # the notebook dialog and the Notebooks tab: one openTyped
    typed = lift_fn(src, "openTyped")
    assert "if(repoParse(v)){hideDlg();openRepo(v);return null;}" in typed
    assert "if(isUrl(v)) return webOpenUrl(v,false);" in typed
    assert "if(!dlg||dlg.hidden){dlgDir=v;showDlg();}" in typed
    assert "openTyped(inp.value);" in src
    # the repository dialog and the Repositories tab: one repoTyped, and
    # one repoHere for the repositories near what is on screen
    assert "var err=repoTyped(inp.value,rpdHide);" in lift_fn(src, "rpdGo")
    assert "repoHere(here,rpdHide);" in lift_fn(src, "rpdRender")
    boot = lift_fn(src, "opBoot")
    assert "Promise.resolve(openTyped(v))" in boot
    assert "var err=repoTyped(i?i.value:'',function(){opShut(false);});" in boot
    assert "repoHere(here,function(){opShut(false);});" in lift_fn(src, "opFill")
    # this computer: the browser's picker (which gives file handles where
    # there is one), otherwise the app's folder list
    assert ("if(APP.mode==='web') webPickFiles();"
            "\n      else showDlg();") in boot


def test_the_tab_is_remembered_and_keyed():
    src = _app()
    assert "OP_TAB_KEY='junoview:open-tab'" in src
    tab = lift_fn(src, "opTab")
    # the last chosen, else the kind on screen
    assert ("['nb','pres','repo','project','logbook','starboard','notes']"
            in tab)
    assert "return 'pres';" in tab and "(act&&act.repo)?'repo':'nb'" in tab
    boot = lift_fn(src, "opBoot")
    assert "e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0" in boot
    sett = lift_fn(src, "opTabSet")
    assert "b.tabIndex=on?0:-1;" in sett
    assert "p.hidden=p.id!=='op-p-'+panel;" in sett
    css = assets.app_css()
    assert '.op-tab[aria-selected="true"]{' in css
    assert ".op-tabs{position:sticky;top:0;" in css
