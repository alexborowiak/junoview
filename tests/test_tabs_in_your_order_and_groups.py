"""The open tabs in the user's order, and in groups.

Groups work as in a browser: named, coloured, folded to their label with a
click, and in the side list a heading with its files under it. The order
and the groups are kept per project, across reloads and new browser tabs,
and a reopened file goes back into its group.

The layout's pure pieces run under the JS engine: what a strip shows
(tabsSeq), a drop (tabsPlace, tabsPlaceGroup), a step from the keyboard
(tabsStep, tabsStepGroup), a group made, named, folded, left and undone, and
what a close, a reopen and a rename do to the record. The wiring is pinned:
the one pass after both renderers, the side list that holds every open
thing, the button on the row, the keys and the store.
"""
from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets, branding

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

_PURE = ("tgColours", "tabsNorm", "tabsSeq", "tabsRows", "tabsFrom",
         "tabsSeen", "tabsForget", "tabsOffProject", "tabsRekey",
         "tabsPlace",
         "tabsPlaceGroup", "tabsStep", "tabsStepGroup", "tabsNewGroup",
         "tabsUngroup", "tabsSetGroup", "tabsLeave")


def _app() -> str:
    return assets.load("js/app.js")


def _run(body: str):
    from test_collections import _node
    src = _app()
    return _node("\n".join(lift_fn(src, n) for n in _PURE) + "\n" + body)


def _out(expr: str):
    return _run("console.log(JSON.stringify(" + expr + "));\n")


def _lay(order, groups=(), of=None):
    return json.dumps({"order": list(order), "groups": list(groups),
                       "of": of or {}})


def _g(gid, name="G", colour="blue", folded=False):
    return {"id": gid, "name": name, "colour": colour, "folded": folded}


def _shown(seq):
    """A strip as a string: [g] for a group's label, a key, (key) hidden."""
    out = []
    for e in seq:
        if e.get("head"):
            out.append("[" + e["g"] + "]")
        elif e.get("hide"):
            out.append("(" + e["k"] + ")")
        else:
            out.append(e["k"] + ("@" + e["g"] if e["g"] else ""))
    return " ".join(out)


def _strip(lay_js: str, keys, cur=()):
    return _shown(_out("tabsSeq(" + lay_js + "," + json.dumps(list(keys))
                       + "," + json.dumps(list(cur)) + ")"))


def _after(op: str, keys, cur=()):
    """The strip after an operation on the layout."""
    return _strip(op, keys, cur)


# ---- What a strip shows --------------------------------------------------

@needs_js
def test_a_project_keeps_its_place_as_you_go_in_and_out():
    """A project beside a loose file: its own tab while the file is on
    screen, the group of its open files while the project is. Either way it
    stays on the same side of the loose file."""
    gid = "project:Post%20doc"
    out = _lay(["pres:Post doc", "pres:coding notes"], [_g(gid, "Post doc")])
    assert _strip(out, ["pres:Post doc", "pres:coding notes"]) == \
        "pres:Post doc pres:coding notes"
    # its files, opened after the loose file, stand at the project's place
    inn = _lay(["pres:Post doc", "pres:coding notes", "pres:Post doc - A"],
               [_g(gid, "Post doc")], {"pres:Post doc - A": gid})
    assert _strip(inn, ["pres:coding notes", "pres:Post doc - A"]) == \
        f"[{gid}] pres:Post doc - A@{gid} pres:coding notes"
    # and back out: the project's tab where its files were
    assert _strip(inn, ["pres:Post doc", "pres:coding notes"]) == \
        "pres:Post doc pres:coding notes"


@needs_js
def test_a_stored_layout_is_read_whatever_came_back():
    got = _out("[tabsNorm(null),tabsNorm('junk'),tabsNorm({order:['a','a',"
               "3,'',null,'b'],groups:[{id:'g1',name:'x',colour:'mauve'},"
               "{id:'g1',name:'dup'},{id:'g2'},null],of:{a:'g1',b:'gone',"
               "c:5}})]")
    assert got[0] == got[1] == {"order": [], "groups": [], "of": {}}
    # duplicates and non-strings go; a colour not on the list is the
    # first one; a group nothing is in goes; a membership of a group
    # that does not exist goes
    assert got[2] == {"order": ["a", "b"],
                      "groups": [{"id": "g1", "name": "x",
                                  "colour": "blue", "folded": False}],
                      "of": {"a": "g1"}}


@needs_js
def test_the_order_is_yours_and_a_new_tab_goes_at_the_end():
    lay = _lay(["c", "a", "b"])
    # a key never seen sorts after every known one, in the order given
    assert _strip(lay, ["a", "b", "new2", "c", "new1"]) == \
        "c a b new2 new1"


@needs_js
def test_a_group_stands_together_where_its_first_tab_is():
    lay = _lay(["a", "x", "b", "y", "c"], [_g("g1")],
               {"a": "g1", "b": "g1", "c": "g1"})
    assert _strip(lay, ["a", "x", "b", "y", "c"]) == \
        "[g1] a@g1 b@g1 c@g1 x y"


@needs_js
def test_folding_hides_its_tabs_but_never_the_one_on_screen():
    lay = _lay(["a", "b", "c", "d"], [_g("g1", folded=True)],
               {"b": "g1", "c": "g1"})
    assert _strip(lay, ["a", "b", "c", "d"]) == "a [g1] (b) (c) d"
    assert _strip(lay, ["a", "b", "c", "d"], ["c"]) == "a [g1] (b) c@g1 d"


# ---- A DROP, run -----------------------------------------------------------

_KEYS = ["a", "b", "c", "d", "e"]
# a [g1] b c [g2] d e   -- the entries' indexes: 0 1 2 3 4 5 6
_LAY = _lay(_KEYS, [_g("g1"), _g("g2", "H", "green")],
            {"b": "g1", "c": "g1", "d": "g2", "e": "g2"})


def _drop(key, at, into="", lay=_LAY):
    return _after("tabsPlace(" + lay + "," + json.dumps(_KEYS) + ","
                  + json.dumps(key) + "," + str(at) + "," + json.dumps(into)
                  + ",[])", _KEYS)


@needs_js
def test_the_strip_the_drops_start_from():
    assert _strip(_LAY, _KEYS) == "a [g1] b@g1 c@g1 [g2] d@g2 e@g2"


@needs_js
def test_a_drop_just_after_a_label_or_between_its_tabs_joins_the_group():
    assert _drop("a", 2) == "[g1] a@g1 b@g1 c@g1 [g2] d@g2 e@g2"
    assert _drop("a", 3) == "[g1] b@g1 a@g1 c@g1 [g2] d@g2 e@g2"
    # out of one group into another
    assert _drop("e", 3) == "a [g1] b@g1 e@g1 c@g1 [g2] d@g2"


@needs_js
def test_a_drop_after_a_groups_last_tab_is_outside_it():
    # before g2's label, just after g1's last tab
    assert _drop("a", 4) == "[g1] b@g1 c@g1 a [g2] d@g2 e@g2"
    # ...even for a tab that was in g1: so a tab can always be dragged
    # out of a group, the last group on the row too
    assert _drop("b", 4) == "a [g1] c@g1 b [g2] d@g2 e@g2"
    # at the very end, after g2: out of g2
    assert _drop("d", 7) == "a [g1] b@g1 c@g1 [g2] e@g2 d"
    # before a group's label is never inside it
    assert _drop("c", 1) == "a c [g1] b@g1 [g2] d@g2 e@g2"


@needs_js
def test_a_tab_dropped_on_a_label_joins_that_group_at_its_end():
    assert _drop("a", 0, "g2") == "[g1] b@g1 c@g1 [g2] d@g2 e@g2 a@g2"
    # folded or not
    lay = _lay(_KEYS, [_g("g1"), _g("g2", folded=True)],
               {"b": "g1", "c": "g1", "d": "g2", "e": "g2"})
    assert _drop("b", 0, "g2", lay) == "a [g1] c@g1 [g2] (d) (e) (b)"


@needs_js
def test_into_its_own_group_is_to_its_end():
    # the drop on a group's label, or on the far half of its last tab
    assert _drop("b", 0, "g1") == "a [g1] c@g1 b@g1 [g2] d@g2 e@g2"
    assert _drop("c", 0, "g1") == _strip(_LAY, _KEYS)


@needs_js
def test_a_drop_where_it_was_changes_nothing():
    assert _drop("a", 0) == _strip(_LAY, _KEYS)
    assert _drop("a", 1) == _strip(_LAY, _KEYS)
    assert _drop("c", 3) == _strip(_LAY, _KEYS)


@needs_js
def test_a_group_dragged_by_its_label_moves_whole():
    def grp(gid, at):
        return _after("tabsPlaceGroup(" + _LAY + "," + json.dumps(_KEYS)
                      + "," + json.dumps(gid) + "," + str(at) + ",[])",
                      _KEYS)
    assert grp("g2", 0) == "[g2] d@g2 e@g2 a [g1] b@g1 c@g1"
    assert grp("g1", 7) == "a [g2] d@g2 e@g2 [g1] b@g1 c@g1"
    # dropped inside another group: after it, never splitting it
    assert grp("g1", 6) == "a [g2] d@g2 e@g2 [g1] b@g1 c@g1"
    assert grp("g2", 3) == "a [g1] b@g1 c@g1 [g2] d@g2 e@g2"


# ---- The keyboard --------------------------------------------------------

def _step(key, d, lay=_LAY, fn="tabsStep"):
    return _after(fn + "(" + lay + "," + json.dumps(_KEYS) + ","
                  + json.dumps(key) + "," + str(d) + ",[])", _KEYS)


@needs_js
def test_a_step_trades_places_and_crosses_a_groups_edge_in_two():
    lay = _lay(["a", "x", "b", "c"], [_g("g1")], {"b": "g1", "c": "g1"})
    keys = ["a", "x", "b", "c"]

    def st(key, d):
        return _after("tabsStep(" + lay + "," + json.dumps(keys) + ","
                      + json.dumps(key) + "," + str(d) + ",[])", keys)
    assert _strip(lay, keys) == "a x [g1] b@g1 c@g1"
    assert st("a", 1) == "x a [g1] b@g1 c@g1"
    # beside an open group: into it, where it is
    assert st("x", 1) == "a [g1] x@g1 b@g1 c@g1"
    # inside: trades places with its neighbour
    assert st("b", 1) == "a x [g1] c@g1 b@g1"
    # at the group's edge: out of it, where it is
    assert st("b", -1) == "a x b [g1] c@g1"
    assert st("c", 1) == "a x [g1] b@g1 c"
    # at the end of the strip: nothing
    assert st("a", -1) == _strip(lay, keys)


@needs_js
def test_a_step_goes_over_a_folded_group_whole():
    lay = _lay(_KEYS, [_g("g1", folded=True), _g("g2")],
               {"b": "g1", "c": "g1", "d": "g2", "e": "g2"})
    assert _step("a", 1, lay) == "[g1] (b) (c) a [g2] d@g2 e@g2"


@needs_js
def test_a_group_steps_past_a_tab_or_a_whole_group():
    assert _step("g1", -1, fn="tabsStepGroup") == \
        "[g1] b@g1 c@g1 a [g2] d@g2 e@g2"
    assert _step("g1", 1, fn="tabsStepGroup") == \
        "a [g2] d@g2 e@g2 [g1] b@g1 c@g1"
    assert _step("g2", 1, fn="tabsStepGroup") == _strip(_LAY, _KEYS)


# ---- A group made, named, folded, left and undone ------------------------

@needs_js
def test_a_new_group_takes_the_first_free_name_and_colour():
    got = _out("(function(){var l=tabsNorm(" + _lay(["a", "b", "c"]) + ");"
               "l=tabsNewGroup(l,'b','x1');var m=tabsNewGroup(l,'c','x2');"
               "return [l,m.groups[1],m.of];})()")
    lay, second, of = got
    assert lay["groups"] == [{"id": "x1", "name": "Group 1",
                              "colour": "blue", "folded": False}]
    assert lay["order"] == ["a", "b", "c"]   # where it was, it stays
    assert second == {"id": "x2", "name": "Group 2", "colour": "green",
                      "folded": False}
    assert of == {"b": "x1", "c": "x2"}


@needs_js
def test_a_group_is_renamed_recoloured_folded_and_ungrouped():
    got = _out("(function(){var l=tabsNorm(" + _LAY + ");"
               "var a=tabsSetGroup(l,'g1',{name:'Thesis',colour:'red',"
               "folded:true});var b=tabsUngroup(a,'g1');"
               "return [a.groups[0],b];})()")
    assert got[0] == {"id": "g1", "name": "Thesis", "colour": "red",
                      "folded": True}
    # its tabs stay where they were
    assert got[1]["order"] == _KEYS
    assert got[1]["of"] == {"d": "g2", "e": "g2"}
    assert [g["id"] for g in got[1]["groups"]] == ["g2"]


@needs_js
def test_a_tab_taken_out_of_its_group_lands_just_after_it():
    assert _after("tabsLeave(" + _LAY + "," + json.dumps(_KEYS)
                  + ",'b',[])", _KEYS) == "a [g1] c@g1 b [g2] d@g2 e@g2"
    # the only one in its group: where it is
    lay = _lay(["a", "b", "c"], [_g("g1")], {"b": "g1"})
    assert _after("tabsLeave(" + lay + ",['a','b','c'],'b',[])",
                  ["a", "b", "c"]) == "a b c"


# ---- Closed, reopened, renamed -------------------------------------------

@needs_js
def test_a_file_closed_and_reopened_goes_back_into_its_group_at_its_end():
    lay = _lay(["a", "b", "c", "d"], [_g("g1")], {"a": "g1", "b": "g1"})
    keys = ["a", "b", "c", "d"]
    closed = "tabsForget(" + lay + ",'a')"
    # closed: out of the order, still in its group on the record
    got = _out(closed)
    assert got["order"] == ["b", "c", "d"] and got["of"]["a"] == "g1"
    # reopened: at the end of its group, not where it was
    assert _strip("tabsSeen(" + closed + "," + json.dumps(keys) + ")",
                  keys) == "[g1] b@g1 a@g1 c d"


@needs_js
def test_a_group_whose_tabs_are_all_closed_comes_back_with_them():
    lay = _lay(["a", "b"], [_g("g1", "Paper")], {"b": "g1"})
    gone = "tabsForget(" + lay + ",'b')"
    assert _strip(gone, ["a"]) == "a"
    assert _out(gone)["groups"][0]["name"] == "Paper"
    assert _strip(gone, ["a", "b"]) == "a [g1] b@g1"


@needs_js
def test_seen_writes_nothing_when_nothing_is_new():
    got = _out("(function(){var l=tabsNorm(" + _lay(["a", "b"]) + ");"
               "return [tabsSeen(l,['b','a'])===l,"
               "tabsSeen(l,['a','z','b','y']).order];})()")
    assert got == [True, ["a", "b", "z", "y"]]


@needs_js
def test_a_renamed_deck_keeps_its_place_and_its_group():
    lay = _lay(["nb:x", "pres:old", "pres:y"], [_g("g1")],
               {"pres:old": "g1"})
    got = _out("tabsRekey(" + lay + ",'pres:old','pres:new')")
    assert got["order"] == ["nb:x", "pres:new", "pres:y"]
    assert got["of"] == {"pres:new": "g1"}


@needs_js
def test_a_projects_file_open_by_itself_is_not_under_the_projects_label():
    """A project's files are in a group of their own along the top. One
    opened by itself, outside its project, is no tab of that group; the
    stored layout is left as it is, for when the project opens."""
    lay = _lay(["pres:a", "pres:b", "doc:n"], [_g("g1")],
               {"pres:a": "project:P", "pres:b": "g1"})
    js = _run("const L=" + lay + ";"
              "const off=tabsOffProject(L,['pres:a','pres:b','doc:n'],'');"
              "console.log(JSON.stringify([off.of,L.of['pres:a'],"
              "tabsOffProject(L,['pres:a'],'project:P')===L,"
              "tabsOffProject(L,['pres:b','doc:n'],'')===L]));")
    assert js == [{"pres:b": "g1"}, "project:P", True, True]


def test_a_layout_survives_the_store():
    got = _out("(function(){var l=tabsNewGroup(tabsNorm(" + _LAY
               + "),'a','g3');l=tabsSetGroup(l,'g3',{folded:true});"
               "var back=tabsNorm(JSON.parse(JSON.stringify(l)));"
               "return [JSON.stringify(back)===JSON.stringify(l)];})()")
    assert got == [True]


# ---- The wiring ----------------------------------------------------------

def test_one_pass_after_both_renderers_puts_them_in_order():
    src = _app()
    row = lift_fn(src, "refreshOpenTabsRow")
    assert row.index("tabsArrange();") < row.index("var n=topTabstrip")
    arr = lift_fn(src, "tabsArrange")
    assert "tabsPlaceIn(topTabstrip,u,lay);" in arr
    assert "tabsPlaceIn(tabstrip,us,lay);" in arr
    # what the strip shows is moved into place, and only when it is not
    # there already -- the keyboard handed back if a move took it
    place = lift_fn(src, "tabsPlaceIn")
    assert "if(same) return;" in place
    assert "want.forEach(function(el){strip.appendChild(el);});" in place
    assert "hold.focus({preventScroll:true});" in place


def test_the_renderers_keep_each_others_rows():
    src = _app()
    rt = lift_fn(src, "renderTabs")
    assert "tabstrip.innerHTML=''" not in rt
    assert "topTabstrip.innerHTML=''" not in rt
    assert ("ownTabs(tabstrip).forEach(function(t){tabstrip.removeChild(t);"
            "});") in rt
    # "in place" is every built tab still in its strip, in any order
    tip = lift_fn(src, "tabsInPlace")
    assert "return p[0].every(function(t){return t.parentNode===p[1];})" \
        in tip
    deck = assets.deck_js()
    rp = lift_fn(deck, "renderPresTabs")
    assert "side.appendChild(presItem(nm,savedNames,editing,false));" in rp
    assert "$$('.ptab',side).forEach(function(t){t.remove();});" in rp
    assert "presstrip.appendChild(presItem" not in rp
    # both of the deck's "as I left it" checks ask the same question
    assert deck.count("!presTabsSideHere()") == 2
    assert "presTabsKeyIs(presTabsSide,[].slice.call(presstrip" not in deck


def test_a_tab_is_known_by_what_it_is():
    src = _app()
    k = lift_fn(src, "tabKeyOfStem")
    assert "return 'nb:'+(sh.path||stem)+(sh.version?'@'+sh.version:'');" \
        in k
    # a Plot trace rides after its notebook; a repository's tree is its own
    assert "(sh.repo||APP.order.indexOf(sh.source)<0)?stem:''" in k
    assert "'pres:'+el.dataset.pres" in lift_fn(src, "tabKeyOf")


def test_closing_and_renaming_tell_the_layout():
    src = _app()
    assert "if(tkey) tabsKeep(tabsForget(tabsLay(),tkey));" in \
        lift_fn(src, "closeNotebook")
    deck = assets.deck_js()
    assert "APP.tabsForget('pres:'+name);" in \
        lift_fn(deck, "closeOpenPresentation")
    assert "APP.tabsRekey('pres:'+oldName,'pres:'+newName);" \
        in lift_fn(deck, "renameOpenPresentation")


def test_it_is_kept_per_project():
    st = lift_fn(_app(), "tabsStore")
    assert "'junoview:tabs:'" in st
    assert "APP.mode==='app'?'proj:'+(APP.root||'')" in st
    assert "APP.mode==='web'?'web:'+location.pathname" in st
    # ...and another window of the same project is followed
    assert "if(e.key!==tabsStore()) return;" in _app()


def test_a_group_is_made_from_a_tabs_own_menu():
    """A tab's right-click makes a group of it, puts it in an existing one,
    or takes it out of its own; a group label's right-click opens the
    group's panel. There is no Group button on the row."""
    page = assets.page_template()
    assert 'id="ot-group"' not in page and 'id="pr-group"' not in page
    src = _app()
    boot = lift_fn(src, "tabsBoot")
    assert "strip.addEventListener('contextmenu',function(e){" in boot
    assert "tgPanelOpen(el.dataset.tgHead,el,false);" in boot
    assert "tmOpen(strip,el,e.clientX||r.left,e.clientY||r.bottom);" in boot
    # no double-click door any more: a click on a label is its page's
    assert "dblclick" not in boot
    menu = lift_fn(src, "tmOpen")
    for need in ("row('group','Add to new group',function(){"
                 "tgNewWith(strip,k);});",
                 "tabsChange(tabsPlace(now.lay,now.u.keys,k,0,g.id,now.lit));",
                 "tabsChange(tabsLeave(now.lay,now.u.keys,k,now.lit));",
                 "tmEl.setAttribute('role','menu');",
                 "b.setAttribute('role','menuitem');"):
        assert need in menu, need
    # the new group's panel opens on its new label, its name selected
    nw = lift_fn(src, "tgNewWith")
    assert "tabsChange(tabsNewGroup(now.lay,key,id));" in nw
    assert "tgPanelOpen(id,(tabsStrip().__tgHeads||{})[id]||null,true);" in nw
    # Escape gives the keyboard back to the tab; the arrows walk the rows
    key = lift_fn(src, "tmKey")
    assert "tmShut(true);return;" in key
    assert "e.key!=='ArrowDown'&&e.key!=='ArrowUp'" in key
    assert "group" in branding._ICON_PATHS and "ungroup" in branding._ICON_PATHS


def test_the_panel_names_colours_lists_folds_and_ungroups():
    page = assets.page_template()
    p = page.split('id="tg-panel"', 1)[1].split("<input type=\"file\"", 1)[0]
    # Collapse and Expand, and Close tabs (every tab of the group at once)
    for need in ('id="tg-name"', 'id="tg-cols"', 'role="radiogroup"',
                 'id="tg-tabs"', 'id="tg-fold"', 'id="tg-ungroup"',
                 '<i data-ic="ungroup"></i><span>Ungroup</span>',
                 '<span class="tg-fold-t">Collapse</span>',
                 'id="tg-close"', '<span>Close tabs</span>'):
        assert need in p, need
    # (its ids keep their old name; what is read says Collapse)
    shown = "".join(part.split("-->")[-1] for part in p.split("<!--"))
    assert "Fold" not in shown and "unfold" not in shown
    src = _app()
    fill = lift_fn(src, "tgPanelFill")
    assert "tabsPlace(now.lay,now.u.keys,e.k,0,tgPanelId,now.lit)" in fill
    assert "tabsLeave(now.lay,now.u.keys,e.k,now.lit)" in fill


def test_drag_and_keys_are_wired_on_both_strips():
    boot = lift_fn(_app(), "tabsBoot")
    assert "[topTabstrip,tabstrip].forEach(function(strip){" in boot
    assert "strip.addEventListener('pointerdown',tgDown);" in boot
    # before the editor's own keys
    assert "window.addEventListener('keydown',tgKey,true);" in boot
    key = lift_fn(_app(), "tgKey")
    assert "if(!e.shiftKey||!(e.ctrlKey||e.altKey)||e.metaKey) return;" in key
    assert "{ArrowLeft:-1,ArrowUp:-1,ArrowRight:1,ArrowDown:1}" in key
    # a drag never ends in the click on the tab it started on
    up = lift_fn(_app(), "tgUp")
    assert up.index("if(!on) return;") < up.index("tgSwallowClick();")
    # a notebook's tab takes the keyboard, as a deck's tab's button does
    mt = lift_fn(_app(), "makeTab")
    assert "t.tabIndex=0;" in mt
    assert "tabsBoot();" in _app()


def test_the_decks_rows_in_the_side_list_are_doors():
    # the editor's listeners on its rows, now in #tabstrip, are held
    # until it has booted, as the top tabs' are
    assert "+'.top-pres-tab,#tabstrip .ptab';" in _app()


def test_the_rail_filter_keeps_a_group_whose_files_match():
    rf = lift_fn(_app(), "railFilter")
    assert "if(row.classList.contains('tg-head')){heads.push(row);return;}" \
        in rf
    assert "!!q&&name.indexOf(q)<0&&!hitIn[h.dataset.tgHead]" in rf
    css = assets.app_css()
    assert ".pr-filtering>.tg-hide:not(.pr-filtered){display:flex!important;}"\
        in css


def test_the_colours_are_one_token_in_both_themes():
    css = assets.app_css()
    cols = _app().split("function tgColours(){", 1)[1].split("}", 1)[0]
    for c in ("blue", "green", "orange", "purple", "pink", "cyan", "red",
              "yellow", "grey"):
        assert "'" + c + "'" in cols
        assert ".tg-c-" + c + "{--tg:#" in css
        assert "body.light .tg-c-" + c + "{--tg:#" in css


def test_it_can_be_found_by_name():
    js = assets.deck_js()
    assert "'ot-group'" not in js
    assert "'ot-plus':'open new tab recent notebook presentation" in js
    # one row for Open, whichever of the two buttons is up
    assert "add(op&&cmdLive(op)?op:$('#pr-plus'),'Open files',null,null);" in js


def test_along_the_top_a_group_is_drawn_the_way_chrome_draws_one():
    """The group name sits on a chip of the group's colour, and one line of
    that colour runs from under the chip along every tab in the group, with
    no dot. The fold arrow is inside the chip at its end, so it reads as
    the chip's and not as a drop-down after it."""
    css = assets.app_css()
    assert ".top-tabstrip .tg-head .tg-dot{display:none;}" in css
    chev = css.split(".top-tabstrip .tg-head .tg-chev{", 1)[1].split("}", 1)[0]
    assert "display:inline-flex;" in chev
    pill = css.split(".top-tabstrip .tg-head .tg-pill{", 1)[1].split("}", 1)[0]
    assert "background:var(--tg);" in pill and "color:#0b141d;" in pill
    assert "body.light .top-tabstrip .tg-head .tg-pill{color:#fff;}" in css
    # the chip's line reaches over the strip's gap to the first tab's
    assert (".top-tabstrip .tg-head::after,\n"
            ".top-tabstrip .tab.tg-in::after{content:\"\";position:absolute;"
            ) in css
    assert ".top-tabstrip .tg-head::after{left:0;right:-2px;}" in css
    # the head stands the strip's full height, so its line is the tabs'
    head = css.split(".top-tabstrip .tg-head{position:relative;", 1)[1]
    assert "align-self:stretch;" in head.split("}", 1)[0]
    # down the side the heading is as it was: the wrapper is no box there
    assert ".presrail .tg-head .tg-pill{display:contents;}" in css
    th = lift_fn(_app(), "tgHead")
    assert "'<span class=\"tg-pill\"><span class=\"tg-dot\"'" in th


def test_a_repositorys_tab_in_its_own_group_says_repository():
    src = _app()
    nm = lift_fn(src, "tabRepoName")
    assert "want=(g&&g.name===nm)?'Repository':nm;" in nm
    assert "tabRepoName(u.el[e.k],g);" in lift_fn(src, "tabsPlaceIn")
    # and it is a tab of its own, not a sub-tab stepped in after one
    mk = lift_fn(src, "makeTab")
    assert "+(sh.repo?' tab-repo':sh.trace?' tab-trace tab-sub':'')" in mk
