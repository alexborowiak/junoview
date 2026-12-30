"""A dropdown laid flat in the row is part of the row, in a real Chromium
(opt-in).

Content of a dropdown (.sh-menu) is kept out of the ribbon fit's key because
it floats over the page. Source's menu (#fmt-src-menu, inside #fmt-srcwrap,
an .opt-drop[data-flat]) is laid flat in the row by deck.css
(display:contents), and showFmt renames and shows its buttons per selection:
Lock figure / Unlock figure, Previous figure, Locate in notebook. These
changes must be in the key, or the row can run past the bar's right edge on
the Object tab (1300 px, a locked figure selected after an unlocked one).

A dropdown that floats leaves the fit alone, open or shut. In a folded group
a pick in a menu (the first as much as any later one) finds the fit already
made, and leaves the menu and the group's pop-up open. That holds for a menu
inside the pop-up (Text effects) and for one a button there opened that hangs
outside it (the colour menu, lent to the deck).

The text-level checks are in test_a_menu_never_refits_the_ribbon.py.

Set ``JUNOVIEW_BROWSER_TESTS=1`` to run it.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

PROBE = Path(__file__).with_name("ribbon_fit_probe.js")


def _deck(pg) -> dict:
    ref = pg.evaluate(
        "(()=>{const c=[...document.querySelectorAll('.nbshell .card"
        "[data-anchor]')].find(c=>c.dataset.kind==='figure');"
        "const s=(window.SemApp&&window.SemApp.active)||'';"
        "return c?(s+'::'+c.dataset.anchor):null})()")
    assert ref, "the demo page has no figure card"
    fig = {"k": "cell", "y": 25, "w": 40, "h": 50, "ref": ref}
    return {"name": "flat-menu", "slides": [{"layout": "blank", "annots": [
        dict(fig, x=4),
        dict(fig, x=54, lockver={"commit": "abc1234"})]}]}


@pytest.fixture
def pg(out, tmp_path):
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the real-browser checks")
    sync_api = pytest.importorskip("playwright.sync_api")
    path = tmp_path / "page.html"
    path.write_text(out, encoding="utf-8")
    with sync_api.sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as e:   # no browser installed for playwright
            pytest.skip(f"Chromium unavailable: {e}")
        ctx = browser.new_context(viewport={"width": 1300, "height": 800})
        ctx.add_init_script(
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(path.as_uri())
        page.wait_for_selector(".nbshell .card")
        page.add_script_tag(content=PROBE.read_text(encoding="utf-8"))
        page.evaluate("t=>window.SemDeckImport(t,false)",
                      json.dumps(_deck(page)))
        page.wait_for_function(
            "document.body.classList.contains('slide-editing')")
        page.wait_for_timeout(300)
        try:
            yield page
            assert not errors, errors
        finally:
            ctx.close()
            browser.close()


def _settle(pg):
    pg.evaluate("window.__rbnSettle()")


def _figure(pg, n):
    xy = pg.evaluate(
        "n=>{const e=[...document.querySelectorAll('#deck-stage "
        ".annot-layer>.an-item.an-cell')][n].getBoundingClientRect();"
        "return [e.x+e.width/2,e.y+e.height/2]}", n)
    pg.mouse.click(*xy)
    _settle(pg)


_ROW = """(()=>{const bar=document.getElementById('edit-tools');
  const lv=document.getElementById('fmt-lockver');
  return {over:bar.scrollWidth-bar.clientWidth,
    lock:lv?lv.textContent.trim():'',
    fits:window.SemDeckRibbonFit?window.SemDeckRibbonFit.stats().fits:-1};
})()"""


def test_a_flat_menu_s_buttons_refit_the_row(pg):
    pg.evaluate("document.querySelector('.rbn-tab[data-tab=object]')"
                ".click()")
    _settle(pg)
    _figure(pg, 0)
    # the only dropdown laid out in the row is the one marked flat: the
    # fit's key leaves out every other .sh-menu as floating
    flat = pg.evaluate(
        "[...document.querySelectorAll('#edit-tools .sh-menu')]"
        ".filter(m=>{const s=getComputedStyle(m);"
        "return (s.display==='contents'||s.position==='static'"
        "||s.position==='relative')"
        "&&!(m.parentElement&&m.parentElement.closest('.sh-menu'))})"
        ".map(m=>[m.id,!!m.closest('.opt-drop[data-flat]')])")
    assert flat == [["fmt-src-menu", True]], flat
    pg.evaluate("window.__rbnWords()")
    seen = []
    for _ in range(3):
        for n in (0, 1):
            before = pg.evaluate(_ROW)["fits"]
            _figure(pg, n)
            r = pg.evaluate(_ROW)
            probe = pg.evaluate("t=>window.__rbnProbe(t)", f"figure {n}")
            seen.append((n, r["lock"], r["over"], r["fits"] - before,
                         probe["bad"]))
    # the button's words did change with the figure
    assert {s[1] for s in seen} == {"Lock figure", "Unlock figure"}, seen
    # every switch fitted the row again, and the row never ran past the
    # bar's edge
    assert all(s[3] >= 1 for s in seen[1:]), seen
    assert all(s[2] <= 0 and not s[4] for s in seen), seen
    # fitted to the narrower Lock figure, then Unlock figure: before the
    # fix the row stood 2 to 11 px past the bar's edge at these widths on
    # this laptop (no fit ran for the new words)
    over = []
    for w in (1188, 1192, 1308, 1312, 1368, 1372):
        _figure(pg, 0)
        pg.set_viewport_size({"width": w, "height": 800})
        _settle(pg)
        _figure(pg, 1)
        r = pg.evaluate(_ROW)
        probe = pg.evaluate("t=>window.__rbnProbe(t)", f"{w} unlock")
        over.append((w, r["lock"], r["over"], probe["bad"]))
    assert all(o[1] == "Unlock figure" and o[2] <= 0 and not o[3]
               for o in over), over


_TEXT = {"k": "text", "x": 5, "y": 20, "w": 60, "text": "Words"}
_CODE = {"k": "code", "x": 5, "y": 20, "w": 50, "lang": "javascript",
         "text": "1+1"}
_TABLE = {"k": "table", "x": 5, "y": 20, "w": 40,
          "rows": [["a", "b"], ["1", "2"]]}


def _open_folded(pg, obj, tab, ctl):
    """Open the menu of a control on a tab of the one object there is, with
    the control's group folded. The window is narrowed until the group
    folds, as the width that takes depends on the interface font."""
    pg.evaluate("t=>window.SemDeckImport(t,false)", json.dumps(
        {"name": "folded", "slides": [{"layout": "blank", "annots": [obj]}]}))
    _settle(pg)
    pg.click("#deck-stage .annot-layer>.an-item")
    _settle(pg)
    pg.click(f"#rbn-tab-{tab}")
    for w in range(1300, 780, -20):
        pg.set_viewport_size({"width": w, "height": 800})
        _settle(pg)
        if pg.evaluate("s=>!!document.querySelector(s)"
                       ".closest('.rbn-folded')", ctl):
            break
    else:
        raise AssertionError(f"the group of {ctl} never folds")
    pg.click(f".rbn-grp:has({ctl}) .rbn-foldbtn")
    _settle(pg)
    pg.click(ctl)
    _settle(pg)


def _shows(pg, sel):
    return pg.evaluate("s=>{const e=document.querySelector(s);"
                       "return !!e&&e.getClientRects().length>0}", sel)


def _annots(pg):
    return pg.evaluate("SemApp.deckPres().slides[0].annots||[]")


def _drawn(pg):
    return pg.evaluate("document.querySelector("
                       "'#deck-stage .annot-layer>.an-item').outerHTML")


@pytest.mark.parametrize("obj,tab,ctl,picks", [
    (_TEXT, "style", "#fmt-tfx", ["#tfx-sp-loose", "#tfx-sp-tight"]),
    (_CODE, "code", "#cb-bgbtn", ["#cp-alpha", "#cp-alpha"]),
    (_CODE, "code", "#cb-bdbtn", ["#cp-alpha", "#cp-alpha"]),
    # Pattern, then another pattern
    (_TABLE, "object", "#fmt-tbl-fill",
     [".tbl-fill-menu .fp-btn:nth-child(2)",
      ".tbl-fill-menu .fp-pat[aria-pressed=false]"]),
], ids=["text effects", "code background", "code border", "table fill"])
def test_a_pick_in_a_folded_group_leaves_its_menu_open(
        pg, obj, tab, ctl, picks):
    _open_folded(pg, obj, tab, ctl)
    # the first pick, then a later one, further back along a slider
    for pick, along in zip(picks, (0.6, 0.3), strict=True):
        was, drew = _annots(pg), _drawn(pg)
        x, y, w, h = pg.evaluate(
            "s=>{const e=document.querySelector(s);"
            "e.scrollIntoView({block:'nearest'});"
            "const r=e.getBoundingClientRect();"
            "return [r.x,r.y,r.width,r.height]}", pick)
        pg.mouse.click(x + w * along, y + h / 2)
        _settle(pg)
        assert _drawn(pg) != drew, (pick, along, "changed nothing")
        # a colour of the picker is only shown until Apply is pressed
        assert (_annots(pg) == was) == (pick == "#cp-alpha"), (pick, along)
        # the control is in the pop-up and what was picked is in the menu
        assert (_shows(pg, ctl), _shows(pg, pick)) == (True, True), (
            pick, along)


def test_a_menu_goes_when_its_folded_group_leaves_the_row(pg):
    """The table is deleted with its Fill menu open. The Table group goes
    from the row, and the menu hung outside its pop-up is not left over the
    page."""
    _open_folded(pg, _TABLE, "object", "#fmt-tbl-fill")
    assert _shows(pg, ".tbl-fill-menu")
    pg.keyboard.press("Delete")
    _settle(pg)
    assert _annots(pg) == []
    assert not _shows(pg, ".tbl-fill-menu")


def _rows(pg):
    return len(_annots(pg)[0]["rows"])


def test_buttons_of_a_folded_group_can_be_pressed_one_after_another(pg):
    """The rows of a table are added one after another from the pop-up: no
    press closes it. A press off it does, and so does Escape."""
    _open_folded(pg, _TABLE, "object", "#fmt-tbl-rowplus")    # and presses it
    for rows in (3, 4):
        assert _rows(pg) == rows
        assert _shows(pg, "#fmt-tbl-rowplus")
        pg.click("#fmt-tbl-rowplus")
        _settle(pg)
    pg.click("#fmt-tbl-head")                 # its words change on the door
    _settle(pg)
    assert (_rows(pg), _shows(pg, "#fmt-tbl-head")) == (5, True)
    pg.keyboard.press("Escape")
    _settle(pg)
    assert not _shows(pg, "#fmt-tbl-rowplus")
    pg.click(".rbn-grp:has(#fmt-tbl-rowplus) .rbn-foldbtn")
    _settle(pg)
    pg.click("#fmt-tbl-rowminus")
    _settle(pg)
    assert (_rows(pg), _shows(pg, "#fmt-tbl-rowminus")) == (4, True)
    x, y, w, h = pg.evaluate(
        "(()=>{const r=document.querySelector('#deck-stage')"
        ".getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()")
    pg.mouse.click(x + w * 0.9, y + h * 0.9)
    _settle(pg)
    assert not _shows(pg, "#fmt-tbl-rowminus")


def test_a_folded_group_s_pop_up_goes_when_a_tool_is_picked_up(pg):
    """The pop-up is over the slide the box is about to be drawn on."""
    _open_folded(pg, _TEXT, "text", '[data-tool="text"]')
    assert _shows(pg, "#deck-stage .annot-layer.tool-text")
    assert not pg.evaluate(
        "[...document.querySelectorAll('.rbn-foldmenu')].some("
        "m=>!m.hidden&&m.getClientRects().length)")


def test_a_menu_goes_with_its_button_on_a_row_that_is_not_folded(pg):
    """The table is deleted with its Fill menu open, in a window wide enough
    for the whole Table group."""
    pg.evaluate("t=>window.SemDeckImport(t,false)", json.dumps(
        {"name": "wide", "slides": [{"layout": "blank",
                                     "annots": [_TABLE]}]}))
    pg.set_viewport_size({"width": 2600, "height": 800})
    _settle(pg)
    pg.click("#deck-stage .annot-layer>.an-item")
    _settle(pg)
    pg.click("#rbn-tab-object")
    _settle(pg)
    assert not pg.evaluate("!!document.querySelector('#fmt-tbl-fill')"
                           ".closest('.rbn-folded')")
    pg.click("#fmt-tbl-fill")
    _settle(pg)
    assert _shows(pg, ".tbl-fill-menu")
    pg.keyboard.press("Delete")
    _settle(pg)
    assert _annots(pg) == []
    assert not _shows(pg, ".tbl-fill-menu")
