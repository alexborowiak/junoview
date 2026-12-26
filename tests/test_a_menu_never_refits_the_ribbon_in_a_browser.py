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
the pop-up holds the menu, and a pick in it (the first as much as any later
one) finds the fit already made and leaves both open.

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


def _fold(pg, ctl):
    """Narrow the window until the group a control is in folds. The width
    that takes depends on the interface font."""
    for w in range(1300, 780, -20):
        pg.set_viewport_size({"width": w, "height": 800})
        _settle(pg)
        if pg.evaluate("s=>!!document.querySelector(s)"
                       ".closest('.rbn-folded')", ctl):
            return
    raise AssertionError(f"the group of {ctl} never folds")


_OPEN = """(()=>{const m=document.getElementById('fmt-tfx-menu');
  const p=m.closest('.rbn-foldmenu');
  return {popup:!!p&&!p.hidden,menu:!m.hidden,
    chs:SemApp.deckPres().slides[0].annots[0].chs};
})()"""


def test_a_pick_in_a_folded_group_leaves_its_menu_open(pg):
    pg.evaluate("t=>window.SemDeckImport(t,false)", json.dumps(
        {"name": "folded", "slides": [{"layout": "blank", "annots": [
            {"k": "text", "x": 5, "y": 20, "w": 60, "text": "Words"}]}]}))
    _settle(pg)
    pg.click("#deck-stage .annot-layer>.an-item.an-text")
    _settle(pg)
    pg.click("#rbn-tab-style")
    _fold(pg, "#fmt-tfx")
    pg.click(".rbn-grp:has(#fmt-tfx) .rbn-foldbtn")
    _settle(pg)
    pg.click("#fmt-tfx")
    _settle(pg)
    # the first pick, then a later one
    for pick, chs in (("loose", 0.1), ("tight", -0.05)):
        pg.click(f"#tfx-sp-{pick}")
        _settle(pg)
        assert pg.evaluate(_OPEN) == {
            "popup": True, "menu": True, "chs": chs}, pick
