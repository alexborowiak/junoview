"""The View tab in labelled groups, with group names at full size, the
overlay's options, and the slides across described in words.

The groups' markup and order are pinned in tests/test_final_ribbon_cleanup.py;
the fit, the names and the overlay are driven in
tests/test_view_in_groups_in_a_browser.py.
"""

from __future__ import annotations

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

PAGE = assets.load("js/deck/00-page.js")


def _run(fns, body):
    from test_collections import _node
    return _node("\n".join(lift_fn(PAGE, f) for f in fns) + "\n" + body)


@needs_js
def test_which_slides_the_overlay_draws():
    got = _run(("ovlPick",), """
var sec=['','','a','a','a','b','b',''];
function secOf(i){return sec[i];}
console.log(JSON.stringify([
  ovlPick(8,3,{mode:'all',from:1,to:8},secOf),
  ovlPick(8,3,{mode:'near',from:1,to:8},secOf),
  ovlPick(8,0,{mode:'near',from:1,to:8},secOf),
  ovlPick(8,3,{mode:'range',from:2,to:5},secOf),
  ovlPick(8,3,{mode:'range',from:6,to:2},secOf),   /* either way round */
  ovlPick(8,3,{mode:'sec',from:1,to:8,sec:'a'},secOf),
  ovlPick(8,3,{mode:'sec',from:1,to:8,sec:'b'},secOf),
  ovlPick(1,0,{mode:'all',from:1,to:1},secOf)]));
""")
    assert got == [[0, 1, 2, 4, 5, 6, 7], [2, 4], [1], [1, 2, 4], [1, 2, 4, 5],
                   [2, 4], [5, 6], []]


@needs_js
def test_the_overlay_counts_as_the_strip_does_and_says_its_slides_once():
    """Ghost slides carry no "Slide N" label in a corner of the slide, which
    would stack and count every version of a slide. A range uses the strip's
    numbers, and Overlay options says the slides drawn, once; nothing is
    drawn on the slide."""
    got = _run(("ovlPick", "ovlNums"), """
function secOf(i){return '';}
/* slides 0..5, the strip's numbers: index 2 is a version of slide 2 */
var no=[1,2,2,3,4,5];function noOf(i){return no[i];}
console.log(JSON.stringify([
  ovlPick(6,0,{mode:'range',from:3,to:4},secOf,noOf),
  ovlPick(6,0,{mode:'range',from:3,to:4},secOf),
  ovlNums([2]),ovlNums([2,4]),ovlNums([1,2,3,5]),ovlNums([2,3,5,6,7,9])]));
""")
    assert got == [[3, 4], [2, 3], "2", "2 and 4", "1 to 3 and 5",
                   "2, 3, 5 to 7 and 9"]
    css = assets.deck_css()
    assert ".deck-ghost-slide::before" not in css
    assert "Drawn over '+here+': '" in lift_fn(PAGE, "ovlNowSay")


@needs_js
def test_what_kind_of_thing_each_object_is():
    got = _run(("ovlKindOf",), """
function isHeadingStyle(s){return s==='h1'||s==='title';}
console.log(JSON.stringify([
  {k:'text',style:'title'},{k:'text',style:'body'},{k:'text'},
  {k:'cell'},{k:'image'},{k:'chart'},{k:'flip'},{k:'video'},{k:'web'},
  {k:'table'},{k:'rect'},{k:'arrow'},{k:'draw'},null].map(ovlKindOf)));
""")
    assert got == ["head", "text", "text", "fig", "fig", "fig", "fig", "fig",
                   "fig", "table", "shape", "shape", "shape", "fig"]


def test_the_overlay_hides_what_is_not_asked_for_rather_than_dropping_it():
    """An arrow tied to a box finds it by its place in the list (tiedRect),
    so taking the box out would tie the arrow to whatever moved up."""
    fn = lift_fn(PAGE, "syncOtherSlideGhosts")
    assert "if(!pf.kinds[ovlKindOf(a)]) a.hide=true;" in fn
    assert ".filter(" not in fn
    assert "ovlPick(slides.length,cur,ovlWhich,ovlSecOf," in fn
    assert "gl.className='deck-ghost-slide'+(pf.as==='copies'?' is-content':'');" \
        in fn
    # a slide with nothing left to show draws nothing at all
    assert "if(!shows) return;" in fn


def test_the_options_are_this_browsers_and_the_range_this_sessions():
    prefs = lift_fn(PAGE, "ovlPrefs")
    assert "JSON.parse(lsGet(OVL_KEY)||'null')" in prefs
    assert "  var OVL_KEY='junoview:deck:overlay';" in PAGE
    # read when drawn, never at load (a store read at eval time is
    # undefined: memory "deck stores are read at eval time")
    assert "  var ovlWhich={mode:'all',from:1,to:0,sec:''};" in PAGE
    build = lift_fn(PAGE, "ovlPanelBuild")
    # the four ways to choose slides, the section only when there is one
    for words in ("'All the other slides'", "'The slides either side'",
                  "'Slides'", "'The section'"):
        assert words in build, words
    assert "if(secs.length){" in build
    for words in ("'Which slides'", "'What on them'", "'Show as'",
                  "'Outlines'", "'Faint copies'"):
        assert words in build, words
    # changes come by change and input, never keydown (an overlay's capture
    # listener has the keys first)
    assert "keydown" not in build
    assert "addEventListener('input'" in build
    # choosing what to see turns it on
    assert "if(!otherSlidesOn) otherSlidesOn=true;" in lift_fn(PAGE, "ovlApply")


def test_the_views_group_folds_last_on_the_view_tab(out):
    climb = lift_fn(assets.deck_js(), "ribbonFitClimb")
    first = climb.index("if(!viewLast&&over(st)) st.tight=1;")
    groups = climb.index("/* still over: fold the rightmost group")
    last = climb.index("if(viewLast&&!ctx.stale&&over(st)) st.tight=1;")
    giveback = climb.index("/* Give back what the last fold over-bought")
    assert first < groups < last < giveback


def test_names_under_the_groups_at_full_size():
    css = assets.deck_css()
    # the hover box is Compact's alone
    assert ".deck:not(.rbn-side) .edit-tools .rbn-grp>.rbn-lab{" not in css
    assert ".deck.rbn-dense:not(.rbn-side) .edit-tools .rbn-grp>.rbn-lab{" \
        "position:absolute;" in css
    # a fold's door says its name itself, so the name under it is not shown
    assert (".deck:not(.rbn-dense):not(.rbn-side) .edit-tools .rbn-grp"
            ".rbn-folded>.rbn-lab{\n  visibility:hidden;}") in css


def test_the_thumbnail_row_is_up_when_it_is_on():
    show = assets.load("js/deck/54-scroll-show.js")
    rail = assets.load("js/deck/54c-thumb-rail.js")
    assert "function scrollRailKeep(){return lsGet(SCROLL_RAIL_KEEP_KEY)!=='0';}" \
        in show
    assert "lsSet(SCROLL_RAIL_KEEP_KEY,scrollRailKeep()?'0':'1',true);" in rail


def test_pressed_shows_in_light_too():
    """body.light .edit-tools .dbtn outranked the pressed fill, so in Light a
    pressed toggle -- Guides, Code trail, Overlay slides -- was drawn exactly
    as an unpressed one; only the tools (.et, .etm) were restored."""
    css = assets.load("css/app.css")
    rule = css[css.index('body.light .edit-tools .dbtn[aria-pressed="true"],'):]
    rule = rule[:rule.index("}")]
    assert "background:var(--accent-deep,var(--cyan-deep));" in rule
    assert "color:var(--on-accent-deep,#fff);" in rule


def test_strip_section_names_as_typed():
    css = assets.deck_css()
    rule = css[css.index(".film-sec-t{"):]
    rule = rule[:rule.index("}")]
    assert "font-family:var(--sans)" in rule
    assert "uppercase" not in rule and "letter-spacing:0" in rule


def test_help_and_search_name_them():
    hlp = assets.help_html()
    assert "<li><b>Overlay slides.</b> <i>View &rsaquo; Overlay slides</i>" in hlp
    assert "<i>View &rsaquo; Overlay\noptions</i>" in hlp
    assert "<i>View &rsaquo; Thumbnail row</i> turns it off." in hlp
    js = assets.deck_js()
    assert "    'vw-other-opts':'overlay options ghost fills faint copies" in js
    assert "    'vw-other-slides':'other slides ghost onion skin" in js


def test_escape_from_open_gives_the_keyboard_back_from_a_hidden_row():
    """Escape pressed before the hub's own focus (set by a timer) has run
    finds the keyboard still on File's Open row, hidden with its menu. The
    hub must still give the keyboard back to the page."""
    fn = lift_fn(assets.load("js/deck/50-review-and-overview.js"),
                 "closePresentationHub")
    assert "||(ae.getClientRects&&!ae.getClientRects().length)));" in fn
    assert "if(!deckEl.hidden&&mode!=='create'){deckFocusTake();return;}" in fn
