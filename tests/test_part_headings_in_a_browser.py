"""A talk's parts in the thumbnail strip, in a real Chromium.

A talk of three parts made with the sheet bar's Add, each part with its own
heading. The rule opens the part you reach and closes the rest as you cross
into one with the keys. A click on a heading goes to its part, and the
heading clicked stays where it was on screen while the part above it
closes. The rule can be set to leave the parts alone. The Parts view's
buttons have room in them. Also checked in Light.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import (
    ROOT,
    click,
    import_library,
    launch,
    library_file,
    make_talk,
    open_link_picker,
    open_page,
    ribbon_click,
    serve,
    stage_click,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    lib = library_file(tmp_path_factory.mktemp("lib") / "library.junoview")
    yield url, lib
    stop()


def _open(site, **kw):
    sync = pytest.importorskip("playwright.sync_api")
    url, lib = site
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx, pg, errors = open_page(browser, url, **kw)
    import_library(pg, lib)
    make_talk(pg)
    return pw, browser, pg, errors


@pytest.fixture
def page(site):
    pw, browser, pg, errors = _open(site)
    yield pg
    assert not errors, errors
    browser.close()
    pw.stop()


def _slide(page):
    return page.evaluate("SemApp.deckState().slide")


def _heads(page):
    """Each heading in the strip: its name, folded or not, its top in
    the strip's own box."""
    return page.evaluate("""() => {const l=document.getElementById(
      'film-list'),lr=l.getBoundingClientRect();
      return [...l.querySelectorAll('.film-sec')].map(h=>[
        h.querySelector('.film-sec-t').textContent,
        h.classList.contains('folded'),
        Math.round(h.getBoundingClientRect().top-lr.top)]);}""")


def _head_y(page, name):
    return {h[0]: h[2] for h in _heads(page)}[name]


def _folded(page):
    return {h[0]: h[1] for h in _heads(page)}


def test_each_part_is_a_heading_and_only_the_one_you_are_in_is_open(page):
    assert page.evaluate("""() => [...document.querySelectorAll(
      '#sht-tabs .sht-tab')].map(t=>t.textContent.trim())""") == [
        "Thesis defence", "Methods", "Results", "Discussion"]
    heads = page.evaluate("""() => [...document.querySelectorAll(
      '#film-list .film-sec')].map(h=>({linked:h.classList.contains('linked'),
        from:h.querySelector('.film-part-kind').textContent,
        door:!!h.querySelector('.film-sec-part'),
        n:h.querySelector('.film-sec-n').textContent}))""")
    # the talk's own slides head themselves too, first and with no
    # live-copy button; then the three parts
    assert len(heads) == 4 and all(h["linked"] for h in heads)
    assert [h["door"] for h in heads] == [False, True, True, True]
    # what each is in a few words; where a part lives is on hover
    assert heads[0]["from"] == "in this file"
    assert heads[1]["from"] == "linked"
    # the last part added is where you stand: it alone is open
    assert _slide(page) == 15
    assert _folded(page) == {"Thesis defence": True, "Methods": True,
                             "Results": True, "Discussion": False}
    # "N collapsed"
    assert heads[0]["n"] == "8 collapsed" \
        and heads[1]["n"] == "3 collapsed" and heads[3]["n"] == "5"


def test_crossing_into_a_part_opens_it_and_closes_the_rest(page):
    # the talk's own slides, closed while you stand in a part, open from
    # their heading
    click(page, "#film-list .film-talk .film-sec-t")
    click(page, '#film-list .film-row[data-idx="7"] .film-label')
    stage_click(page)
    assert _slide(page) == 7
    # in the talk's own: its own open, every part closed
    assert _folded(page) == {"Thesis defence": False, "Methods": True,
                             "Results": True, "Discussion": True}
    page.keyboard.press("PageDown")
    time.sleep(0.7)
    assert _slide(page) == 8
    assert _folded(page) == {"Thesis defence": True, "Methods": False,
                             "Results": True, "Discussion": True}
    # the slide you are on is on screen
    assert page.evaluate("""() => {const l=document.getElementById(
      'film-list').getBoundingClientRect(),r=document.querySelector(
      '#film-list .film-row.current').getBoundingClientRect();
      return r.top>=l.top-1&&r.bottom<=l.bottom+1;}""")


def test_a_heading_click_goes_to_its_part(page):
    y = _head_y(page, "Methods")
    click(page, "#film-list .film-sec .film-sec-t", 0, "Methods")
    time.sleep(0.6)
    assert _slide(page) == 8 and _folded(page) == {
        "Thesis defence": True, "Methods": False, "Results": True,
        "Discussion": True}
    assert _head_y(page, "Methods") == y
    click(page, "#film-list .film-sec .film-sec-t", 0, "Results")
    time.sleep(0.6)
    assert _slide(page) == 11 and _folded(page)["Results"] is False
    # its buttons keep their own clicks: the fold button folds, no more
    click(page, "#film-list .film-sec.linked:not(.film-talk) .film-sec-fold",
          1)
    assert _slide(page) == 11 and _folded(page)["Results"] is True


def test_the_heading_you_click_moves_only_to_show_its_first_slide(page):
    # the talk's own slides close to a heading of their own while you stand
    # in a part, and then the whole strip fits: with nothing above a part to
    # scroll back over, a heading must rise when the part above it closes. A
    # section of the talk's own is a presentation the rule closes like any
    # other, so only a short window gives the strip too little room.
    page.set_viewport_size({"width": 1366, "height": 480})
    time.sleep(0.8)
    click(page, "#film-list .film-talk .film-sec-t")
    click(page, "#film-sec")
    page.wait_for_function("!document.getElementById('ask-dlg').hidden",
                           timeout=10000)
    page.keyboard.press("Control+a")
    page.keyboard.type("Introduction")
    page.keyboard.press("Enter")
    time.sleep(0.6)
    assert not page.query_selector("#film-list .film-talk")
    click(page, "#film-list .film-sec .film-sec-t", 0, "Methods")
    time.sleep(0.6)
    assert _slide(page) == 8
    # Results' heading, in view under Methods' three rows
    page.evaluate("""() => [...document.querySelectorAll(
      '#film-list .film-sec')].find(x=>x.querySelector('.film-sec-t')
      .textContent==='Results').scrollIntoView({block:'nearest'})""")
    time.sleep(0.3)
    y0 = _head_y(page, "Results")
    rows = y0 - _head_y(page, "Methods")   # Methods' heading and its rows
    click(page, "#film-list .film-sec .film-sec-t", 0, "Results")
    time.sleep(0.6)
    assert _slide(page) == 11
    assert _folded(page) == {"Introduction": True, "Methods": True,
                             "Results": False, "Discussion": True}
    # Methods closed above it and took its rows away: unheld, the heading
    # slid up by all of them. It stays where it was -- or moves up only
    # as far as showing the slide under it takes, and no further
    y1 = _head_y(page, "Results")
    st = page.evaluate("""() => {const l=document.getElementById(
      'film-list'),lr=l.getBoundingClientRect(),c=l.querySelector(
      '.film-row.current').getBoundingClientRect();
      return [Math.round(c.bottom-lr.top),Math.round(lr.height)];}""")
    assert abs(y1 - y0) <= 2 or abs(st[0] - st[1]) <= 2, (y0, y1, st)
    assert y0 - y1 < rows - 100, (y0, y1, rows)


def test_the_rule_can_leave_the_parts_as_you_fold_them(page):
    # the rule stays in Combine's Settings; the lower slot is Zoom
    click(page, "#rbn-tab-home")
    # Sections is the one door on Home at 1366 (rbn-foldfirst)
    ribbon_click(page, "#pz-settings")
    click(page, "#pz-fold-never")
    click(page, "#pz-done")
    time.sleep(0.3)
    folds = _folded(page)
    click(page, "#film-list .film-sec .film-sec-t", 0, "Methods")
    time.sleep(0.6)
    # gone to, and nothing else opened or closed by a rule
    assert _slide(page) == 8
    after = _folded(page)
    assert after["Results"] == folds["Results"]
    assert after["Discussion"] == folds["Discussion"]


def test_the_parts_view_buttons_have_room_in_them(page):
    # the sheet bar's Add makes files in a folder; linking a presentation
    # in as a part is the Combine tab's Link one in
    open_link_picker(page)
    page.wait_for_function("!!document.getElementById('deck-parts')",
                           timeout=5000)
    click(page, "#prt-back")
    got = page.evaluate("""() => [...document.querySelectorAll(
      '#deck-parts .prt-b')].filter(b=>b.getClientRects().length).map(b=>{
        const cs=getComputedStyle(b);
        return [b.textContent.trim(),parseFloat(cs.paddingLeft),
          parseFloat(cs.columnGap)||0];})""")
    # three buttons are left on the rows
    assert [g[0] for g in got] == ["Back to the slide", "New presentation",
                                   "Link a presentation in"], got
    for label, pad, gap in got:
        # the ribbon's tokens came to nothing here: 0 and 0
        assert pad >= 8 and gap >= 4, (label, pad, gap)
    page.keyboard.press("Escape")


def test_contents_opens_at_its_top_whatever_the_picker_was_scrolled_to(page):
    """The picker and the list share one scroller. Linking a presentation
    from far down a long picker must not leave the list above the top of
    the page, with "Link a presentation in" under the sticky head and dead
    to a click."""
    top = """() => {const o=document.getElementById('deck-parts'),
      h=o.querySelector('.prt-head').getBoundingClientRect(),
      l=o.querySelector('.ct-list').getBoundingClientRect();
      return [o.scrollTop,Math.round(l.top-h.bottom)>=0];}"""

    def bottom_of_the_picker():
        page.evaluate("""() => {const o=document.getElementById('deck-parts');
          o.scrollTop=o.scrollHeight;}""")
        time.sleep(0.2)
        assert page.evaluate(
            "document.getElementById('deck-parts').scrollTop") > 200

    # the sheet bar's Add makes files in a folder; linking a presentation
    # in as a part is the Combine tab's Link one in
    open_link_picker(page)
    page.wait_for_function("!!document.getElementById('deck-parts')",
                           timeout=5000)
    bottom_of_the_picker()
    click(page, "#deck-parts .prt-row", 0, "Workshop intro")
    page.wait_for_function("!document.getElementById('ask-dlg').hidden",
                           timeout=10000)
    click(page, "#ask-ok")
    assert page.evaluate(top) == [0, True]
    # the same by Back, without linking anything
    click(page, "#prt-add")
    bottom_of_the_picker()
    click(page, "#prt-back")
    assert page.evaluate(top) == [0, True]
    # a row brought into view stops short of the sticky head, not under it
    page.evaluate("""() => {const o=document.getElementById('deck-parts');
      o.scrollTop=o.scrollHeight;
      o.querySelector('.ct-list .ct-go').focus({preventScroll:true});
      o.querySelector('.ct-list .ct-go').scrollIntoView({block:'nearest'});}""")
    time.sleep(0.2)
    assert page.evaluate("""() => {const o=document.getElementById('deck-parts'),
      h=o.querySelector('.prt-head').getBoundingClientRect(),
      r=o.querySelector('.ct-list .ct-go').getBoundingClientRect();
      return r.top>=h.bottom;}""")
    page.keyboard.press("Escape")


def test_light(site):
    pw, browser, page, errors = _open(site, light=True)
    try:
        assert page.evaluate("document.body.classList.contains('light')")
        # the heading's words and its from-line read against its band
        c = page.evaluate("""() => {const h=document.querySelector(
          '#film-list .film-sec.linked');
          return [getComputedStyle(h.querySelector('.film-sec-t')).color,
            getComputedStyle(h.querySelector('.film-part-kind')).color];}""")
        for col in c:
            r, g, b = [int(x) for x in col[col.index("(") + 1:
                                           col.index(")")].split(",")[:3]]
            assert r + g + b < 3 * 140, c     # dark words on the light band
        click(page, "#film-list .film-sec .film-sec-t", 0, "Results")
        time.sleep(0.6)
        assert _slide(page) == 11
        assert not errors, errors
    finally:
        browser.close()
        pw.stop()
