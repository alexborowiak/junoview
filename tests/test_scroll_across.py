"""The slides across, and the thumbnails along the bottom.

View > Across lays Scroll view on its side, and the scrolling page runs the
same way; a row of thumbnails along the bottom waits below the view
(54c-thumb-rail.js); the keys between presentations are a choice of three
(tests/test_part_keys.py has those). Driven in a real browser by
tests/test_scroll_across_in_a_browser.py.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

RAIL = assets.load("js/deck/54c-thumb-rail.js")
VIEW = assets.load("js/deck/54b-scroll-view.js")
SHOW = assets.load("js/deck/54-scroll-show.js")


def _run(fns, src, body):
    from test_collections import _node
    return _node("\n".join(lift_fn(src, f) for f in fns) + "\n" + body)


def test_it_is_a_listed_part_booted_after_the_scroll_view(out):
    parts = assets.DECK_PARTS
    assert parts.index("54b-scroll-view") + 1 == parts.index("54c-thumb-rail")
    assert out.index("  scrollViewBoot();") < out.index("  railBoot();")
    assert "})();" not in RAIL


def test_off_by_default_and_this_browsers():
    assert "  var SCROLL_DIR_KEY='junoview:deck:scrolldir';" in SHOW
    get = lift_fn(SHOW, "scrollAcross")
    assert "scrollDirNow=lsGet(SCROLL_DIR_KEY)==='across';" in get
    assert "lsSet(SCROLL_DIR_KEY,on?'across':'',true);" in lift_fn(
        SHOW, "scrollAcrossSet")
    # the thumbnails are on unless turned off, and kept up unless their pin
    # was turned off
    assert "return lsGet(SCROLL_RAIL_KEY)!=='off';" in SHOW
    assert "return lsGet(SCROLL_RAIL_KEEP_KEY)!=='0';" in SHOW
    assert "lsSet(SCROLL_RAIL_KEEP_KEY,scrollRailKeep()?'0':'1',true);" in RAIL
    t678 = SHOW.split("---- Across, and the thumbnails along the bottom")[1]
    t678 = t678.split("  function scrollSepShow(v){")[0]
    assert "pres." not in t678 and "markDirty" not in t678


@needs_js
def test_a_wheel_goes_along_the_row_only_when_it_should():
    got = _run(("scrollWheelAlong",), SHOW, """
console.log(JSON.stringify([
  scrollWheelAlong(0,100,0,false,0,1000),     /* the ordinary wheel */
  scrollWheelAlong(0,-3,1,false,0,1000),      /* by lines */
  scrollWheelAlong(0,1,2,false,0,1000),       /* by pages */
  scrollWheelAlong(120,10,0,false,0,1000),    /* a sideways swipe */
  scrollWheelAlong(0,100,0,true,0,1000),      /* Shift, Ctrl: the browser's */
  scrollWheelAlong(0,100,0,false,40,1000)])); /* a page taller than the view */
""")
    assert got == [100, -120, 1000, 0, 0, 0]


def test_view_has_two_tiles_words_and_icons(out):
    html = assets.deck_html()
    view = out.split('class="rbn-grp rbn-fixed rbn-view"')[1] \
        .split('<span class="rbn-lab">Views</span>')[0]
    assert view.index('id="vw-scroll-lines"') < view.index('id="vw-scroll-dir"') \
        < view.index('id="vw-scroll-rail"')
    assert 'id="vw-rulers"' not in view
    # words that say what they are
    assert '<i data-ic="scrollacross"></i> Slides across</button>' in html
    assert '<i data-ic="thumbrail"></i> Thumbnail row</button>' in html
    from junoview.branding import icons_map
    assert "scrollacross" in icons_map() and "thumbrail" in icons_map()
    # what each says, from the settings
    sync = lift_fn(VIEW, "svSyncBtns")
    assert "d.setAttribute('aria-pressed',scrollAcross()?'true':'false');" \
        in sync
    # Thumbnail row is there only where the slides run across
    assert ("if(r.hidden===scrollAcross()){r.hidden=!scrollAcross();"
            "rbnRegroupFor(r);}") in sync
    # help and search find them
    assert ("<li><b>Slides across.</b> <i>View &rsaquo; Slides across</i>"
            in assets.help_html())
    assert "    'vw-scroll-dir':'horizontal scroll across sideways" in out
    assert "    'vw-scroll-rail':'thumbnails along the bottom" in out


def test_across_turns_scroll_view_on_and_says_where_the_parts_went():
    fn = lift_fn(VIEW, "svToggleDir")
    assert "if(ac&&!svOn){svOn=true;lsSet(SV_KEY,'1',true);" in fn
    assert "partKeysArrows()" in fn and "Shift+← and Shift+→" in fn


def test_the_row_is_the_column_turned():
    after = lift_fn(VIEW, "svAfterRender")
    # which way, and a turn or the thumbnails' room is a new fit
    assert "if(ac) stage.setAttribute('data-dir','across');" in after
    assert "stage.toggleAttribute('data-bar',ac&&!svRailOn());" in after
    assert "if(typeof svRailSync==='function'&&svRailSync()) turned=true;" \
        in after
    assert "    if(!was||turned) applyZoom();" in after
    # every measure along the other axis
    assert "ac?(b.right<r.left-reach||b.left>r.right+reach)" in lift_fn(
        VIEW, "svPaintPass")
    assert "stage.scrollLeft=Math.max(0,tx);" in lift_fn(VIEW, "svReveal")
    assert "if(ac) mid=r.left+r.width/2;" in lift_fn(VIEW, "svSettle")
    assert "if(ac) stage.scrollLeft+=live.getBoundingClientRect().left-keep;" \
        in lift_fn(VIEW, "svNextSep")
    assert "e.style.height=ac?svH+'px':'';" in lift_fn(VIEW, "svSepFit")
    # the wheel leaves a thing on a page that scrolls itself alone
    wheel = lift_fn(VIEW, "svWheel")
    assert "/(auto|scroll)/.test(getComputedStyle(n).overflowY)) return;" \
        in wheel
    assert "stage.addEventListener('wheel',svWheel,{passive:false});" in VIEW


@needs_js
def test_left_and_right_step_the_slides_only_across():
    got = _run(("svArrowStep",), VIEW, """
var ACROSS=true;function svAcross(){return ACROSS;}
function k(key,o){o=o||{};o.key=key;return svArrowStep(o);}
var out=[k('ArrowRight'),k('ArrowLeft'),k('ArrowRight',{shiftKey:true}),
  k('ArrowRight',{ctrlKey:true}),k('ArrowDown')];
ACROSS=false;out.push(k('ArrowRight'));
console.log(JSON.stringify(out));
""")
    # Shift is the parts' (partKeyStep), Ctrl the browser's
    assert got == [1, -1, 0, 0, 0, 0]


def test_the_row_css():
    css = assets.deck_css()
    assert ('.deck.editing .deck-stage.sv[data-dir="across"]{flex-direction:'
            'row;\n  justify-content:safe center;overflow:auto;'
            'scrollbar-gutter:auto;}') in css
    # under the thumbnails no scrollbar; without them one always there
    assert ('.deck.editing .deck-stage.sv[data-dir="across"]:not([data-bar]){\n'
            '  scrollbar-width:none;}') in css
    assert ('.deck.editing .deck-stage.sv[data-dir="across"][data-bar]'
            '{overflow-x:scroll;}') in css
    # the live page's inline margin:auto would push its neighbours away
    assert ('.deck.editing .deck-stage.sv[data-dir="across"]>.slide'
            '{margin:auto 0!important;}') in css
    assert ('.deck-stage.sv[data-dir="across"][data-sep="faint"]>.sv-sep::after'
            '{\n  left:0;width:1px;height:auto;}') in css


def test_the_thumbnails_wait_below_and_share_the_bottom_edge():
    css = assets.deck_css()
    # the variables the row reads are where both of its frames see them
    # (the scrolling page is outside .deck)
    assert ".deck,.deck-scroll{--svr-h:76px;" in css
    assert ".sv-rail.kept{position:relative;flex:none;}" in css
    assert ".sv-rail.auto{position:absolute;left:0;bottom:0;z-index:66;" in css
    assert ".sv-rail.auto.peek{opacity:1;visibility:visible;" in css
    # above the tabs in the layout; one edge when both hide
    assert (".deck.editing.sheets-auto.sheets-on .deck-stagewrap>.sv-rail-hot{\n"
            "  display:none;}") in css
    assert (".deck.editing.svr-on.svr-kept .selpane{bottom:calc(var(--svr-h)"
            " + 8px);}") in css
    peek = lift_fn(assets.deck_js(), "shtPeek")
    assert "railPeekSet(svRail,on);" in peek and "railHeld(svRail)" in peek
    assert "shtPeek(on,true);" in lift_fn(RAIL, "railPeek")


@needs_js
def test_each_thumbnail_knows_its_run():
    got = _run(("svRailItems",), RAIL, """
var pres={name:'Talk',slides:[{},{},{sec:'a'},{sec:'a'},{},{sec:'b'}]};
function partOwnBase(){return 'Talk';}
function sectionRuns(){return [{id:'',at:0,n:2},{id:'a',name:'Methods',at:2,n:2},
  {id:'',at:4,n:1},{id:'b',name:'Results',at:5,n:1}];}
function sectionColorFor(s){return s.sec==='a'?'#f00':'';}
function slideSkipped(k){return k===4;}
function svShown(){return [0,1,2,4,5];}   /* slide 3 is a version of 2 */
console.log(JSON.stringify(svRailItems().map(function(it){
  return [it.k,it.num,it.run.key,it.run.name,it.run.color,it.hid];})));
""")
    assert got == [[0, 1, ":1", "Talk", "", False],
                   [1, 2, ":1", "Talk", "", False],
                   [2, 3, "a", "Methods", "#f00", False],
                   [4, 4, ":2", "Talk (2)", "", True],
                   [5, 5, "b", "Results", "", False]]


def test_the_row_is_one_tab_stop_and_its_keys_are_its_own():
    key = lift_fn(RAIL, "railKey")
    assert "if(k==='ArrowLeft'||k==='ArrowUp') to=Math.max(0,i-1);" in key
    assert "e.preventDefault();e.stopPropagation();" in key
    mark = lift_fn(RAIL, "railMark")
    assert "it.b.classList.add('on');it.b.tabIndex=0;" in mark
    assert "it.b.setAttribute('aria-current','true');" in mark
    # drawn near its view only, the strip's own way, and again only when
    # the slide changed
    paint = lift_fn(RAIL, "railPaint")
    assert "var sig=svSig(it.k,deck)+'|'+W;" in paint
    assert "miniHNow=RAIL_H;" in paint
    assert "finally{paintSlide=keep.paint;miniHNow=keep.h;}" in paint


def test_the_scrolling_page_runs_the_same_way():
    opn = lift_fn(SHOW, "openScrollShow")
    assert "[['down','scrollview','Down'],['across','scrollacross','Across']]" \
        in opn
    assert "scrollShowRail=railMake(ov,null);" in opn
    assert opn.index("    scrollShowDirShow();") < opn.index("    scrollShowFit();")
    fit = lift_fn(SHOW, "scrollShowFit")
    assert "if(ac) z=Math.max(0.1,Math.min(z,availH/h));" in fit
    css = assets.deck_css()
    assert ('.deck-scroll[data-dir="across"] .scroll-root{display:flex;'
            'align-items:center;\n  width:max-content;margin:auto;}') in css
    step = lift_fn(SHOW, "scrollShowStep")
    assert "{behavior:'smooth',inline:'center',block:'nearest'}" in step


def test_the_rail_numbers_are_the_strips():
    # versions are one page in the column, so its position is the number
    # the strip shows (slideNo counts mains only)
    items = lift_fn(RAIL, "svRailItems")
    assert "return {k:k,s:pres.slides[k],num:i+1," in items
    assert json.dumps("54c-thumb-rail") in json.dumps(list(assets.DECK_PARTS))
