"""Daily notes and the calendar.

Today makes or opens the note for today (its title the date); a calendar
beside the board shows the days with notes and with notes due, a press on a
day opening its note; Previous day and Next day work in a daily note.

The pure pieces run under the JS engine: a daily note's day, checked on the
way in (and the same in Python), the days either side of one across months,
years and a change of the clocks, the title a daily note starts with, the 42
days of a month's page and what each day holds. The wiring is pinned as text;
tests/test_notes_days_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook.notes_page import note_cards

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

PURE = ("jnColors", "jnColor", "jnIdOk", "jnId", "jnDueOk", "jnLabelOf",
        "jnNorm", "jnItemH",
        "jnAliasesOf", "jnLinkAttrs",
        "jnNormCards", "jnNumber", "jnBoardNorm",
        "jnViewsNorm", "jnViewKinds", "jnWords", "jnName", "jnHasLink", "jnMatch",
        "jnTblLayNorm", "jnTblNorm", "jnThWords",
        "jnPick", "jnSorted", "jnPad", "jnDueStr", "jnDayMs", "jnDayShift",
        "jnMonthName", "jnDayTitle", "jnCalDays", "jnCalFacts",
        "jnPropsNorm", "jnPropDefsNorm", "jnTypeNorm", "jnTypesNorm", "jnTypeIcons",
        "jnPropKinds")


def _run(body: str):
    from test_collections import _node
    js = assets.deck_js()
    src = "\n".join(lift_fn(js, f) for f in PURE)
    return _node("function deep(o){return JSON.parse(JSON.stringify(o));}\n"
                 + src + "\n" + body)


RAW = [{"id": "a", "title": "Thursday 26 November 2026", "text": "x",
        "day": "2026-11-26", "made": 5, "at": 5},
       {"id": "b", "title": "B", "text": "y", "day": "2026-11-26T09:00",
        "made": 5, "at": 5},
       {"id": "c", "title": "C", "text": "z", "day": 20261126, "made": 5,
        "at": 5}]


@needs_js
def test_a_daily_notes_day_is_kept_as_python_keeps_it():
    out = _run("var o={};jnNormCards({cards:" + json.dumps(RAW)
               + "},o);console.log(JSON.stringify(o));")
    a, b, c = out["cards"]
    assert a["day"] == "2026-11-26"
    # a day is a day: not a time, not a number
    assert "day" not in b and "day" not in c
    cards, _ = note_cards({"cards": RAW})
    assert cards == out["cards"]


@needs_js
def test_the_days_either_side_and_the_words_for_a_day():
    out = _run("""
console.log(JSON.stringify({
 next:[jnDayShift('2026-11-30',1),jnDayShift('2026-12-31',1),
   jnDayShift('2028-02-28',1),jnDayShift('2026-03-01',-1)],
 /* the clocks change on 29 March and 25 October in Britain: a day is
    still a day */
 clocks:[jnDayShift('2026-03-28',1),jnDayShift('2026-03-29',1),
   jnDayShift('2026-10-25',-1)],
 week:jnDayShift('2026-11-26',-7),bad:jnDayShift('soon',1),
 title:[jnDayTitle('2026-11-26'),jnDayTitle('2027-01-01',true),
   jnDayTitle('2026-02-30')],
 ms:[jnDayMs('2026-11-26')===new Date(2026,10,26).getTime(),
   jnDayMs('2026-13-01'),jnDayMs('x')]}));
""")
    assert out["next"] == ["2026-12-01", "2027-01-01", "2028-02-29",
                           "2026-02-28"]
    assert out["clocks"] == ["2026-03-29", "2026-03-30", "2026-10-24"]
    assert out["week"] == "2026-11-19" and out["bad"] == ""
    assert out["title"] == ["Thursday 26 November 2026", "Friday 1 January",
                            ""]
    assert out["ms"] == [True, 0, 0]


@needs_js
def test_a_months_page_starts_on_a_monday_and_says_what_each_day_holds():
    out = _run("""
var nov=jnCalDays(2026,10),feb=jnCalDays(2027,1);
var L=[{page:'P',note:{id:'d1',title:'Day',day:'2026-11-26',made:50}},
 {page:'P',note:{id:'d0',title:'Earlier one',day:'2026-11-26',made:10}},
 {page:'P',note:{id:'r1',title:'Hand in',due:'2026-11-26T17:00',made:20}},
 {page:'P',note:{id:'r2',title:'Book',due:'2026-11-26T09:00',made:20}},
 {page:'P',note:{id:'r3',title:'Binned',due:'2026-11-26',bin:9,made:20}},
 {page:'Q',note:{id:'m1',title:'Made',made:new Date(2026,10,3,15).getTime()}}];
var F=jnCalFacts(L);
console.log(JSON.stringify({nov:[nov.length,nov[0],nov[6],nov[41]],
 feb:[feb[0],feb[27],feb[28]],
 day:F['2026-11-26'].note.note.id,
 due:F['2026-11-26'].due.map(function(x){return x.note.id;}),
 made:(F['2026-11-03']||{made:[]}).made.map(function(x){return x.note.id;}),
 /* a daily note is not "made on" its day as well */
 dmade:(F['1970-01-01']||{made:[]}).made.map(function(x){return x.note.id;})}));
""")
    # November 2026 begins on a Sunday: its page begins on Monday the 26th
    # of October and runs six weeks
    assert out["nov"] == [42, "2026-10-26", "2026-11-01", "2026-12-06"]
    # February 2027 begins on a Monday: nothing of January shows
    assert out["feb"] == ["2027-02-01", "2027-02-28", "2027-03-01"]
    # two windows each began the day's note: the first made is the one
    assert out["day"] == "d0"
    # soonest first, and nothing from the bin
    assert out["due"] == ["r2", "r1"]
    assert out["made"] == ["m1"] and out["dmade"] == ["r1", "r2"]


@needs_js
def test_the_daily_notes_view_is_the_newest_day_first():
    out = _run("""
var L=[{id:'1',title:'a',text:'',day:'2026-11-20',made:1,at:1},
 {id:'2',title:'b',text:'',made:1,at:1},
 {id:'3',title:'c',text:'',day:'2026-11-25',made:1,at:1,arch:1},
 {id:'4',title:'d',text:'',day:'2026-11-22',made:1,at:1,bin:5}];
function ids(st){return jnPick(L,st).map(function(n){return n.id;});}
console.log(JSON.stringify({days:jnSorted(jnPick(L,{view:'days'}),'day')
  .map(function(n){return n.id;}),chip:ids({view:'notes',type:'day'}),
  notes:ids({view:'notes'})}));
""")
    # the archived among them (put away, still kept); never the bin --
    # and the chip, as every chip does, reads the archived too
    assert out["days"] == ["3", "1"]
    assert out["chip"] == ["1", "3"] and out["notes"] == ["1", "2"]


# ---- the wiring ------------------------------------------------------------

def test_today_and_the_calendar_are_on_the_notes_ribbon():
    html = assets.deck_html()
    # the ribbon is in tabs: Today on Organise beside Go to note, Calendar on
    # View beside Backlinks, off until it is pressed
    at = html.index('class="rbn-grp rbn-jnfind"')
    grp = html[at:html.index('<span class="rbn-lab">', at)]
    assert 'data-tab="jnorg"' in grp and 'data-kinds="notes"' in grp
    today = grp[grp.index('id="jn-today"'):]
    assert '<i data-ic="today"></i><span>Today</span></button>' in today
    at = html.index('class="rbn-grp rbn-jnpanes"')
    grp = html[at:html.index('<span class="rbn-lab">', at)]
    assert 'data-tab="view"' in grp
    b = grp[grp.index('id="jn-cal"'):]
    assert 'aria-pressed="false"' in b.split(">")[0]
    assert '<i data-ic="calendar"></i> Calendar</button>' in b
    assert "59g-notes-days" in assets.DECK_PARTS
    deck = assets.deck_js()
    assert "jnDaysBoot();" in lift_fn(deck, "jnBoot")
    # T on the page, and Today in the take-a-note row of every board
    assert "else if(low==='t') jnPageB.takeOpen('day');" in lift_fn(
        deck, "jnPageKey")
    board = lift_fn(deck, "jnBoard")
    assert "['day',bic('today'),'Today'," in board
    assert "B.cal=jnCalMount(B);" in board and "if(B.cal) B.cal.draw();" in board
    assert "'Daily notes',count({view:'days'})" in board


def test_the_calendar_gives_the_board_its_room():
    """Beside a project's files the board was 526 px and its bar went to
    two lines: under 1150 px the calendar shows only when Calendar is
    pressed for it."""
    deck = assets.deck_js()
    cal = lift_fn(deck, "jnCalOn")
    assert "return p==='force'||(p!=='off'&&room);" in cal
    # off until Calendar is pressed
    assert "var p=jnPref('cal','off');" in cal
    assert "var JN_CAL_ROOM=1150;" in deck
    # read from the first drawing, the place's width while the page is not
    # on screen yet
    assert "B.host.parentNode.clientWidth" in lift_fn(deck, "jnCalRoom")
    boot = lift_fn(deck, "jnDaysBoot")
    assert "jnPrefSet('cal',was?'off':room?'on':'force');" in boot


def test_the_calendar_steps_aside_where_the_notes_would_be_narrow():
    """Under 450 px of notes beside the calendar (or where the window's own
    rules hide the column), the calendar asked for is Calendar ▾ in Home's
    View on the ribbon, opening the month under itself."""
    deck = assets.deck_js()
    fits = lift_fn(deck, "jnCalFits")
    # two columns of cards beside it, 504 px with the margins
    assert "var JN_CAL_BOARD=2*224+12+2*22,JN_KB_COL=248;" in deck
    # measured as if the column were there, so it does not come and go
    assert "if(w) w-=el.offsetWidth?0:268;" in fits
    assert "w=h-178-268;" in fits
    assert "var hc=B.host.classList,need=JN_CAL_BOARD;" in fits
    assert "if(w<need) return false;" in fits
    # (design passes 27 and 33: a Board's columns and a Table's, and Dates)
    assert "if(hc.contains('is-dates')) return false;" in fits
    assert "need=Math.max(need,kn*JN_KB_COL+(kn-1)*12+2*22);" in fits
    assert "if(hc.contains('is-table')&&B.tblW)" in fits
    assert "matchMedia('(max-width:900px)')" in fits
    assert "matchMedia('(max-width:1250px)')" in fits
    draw = lift_fn(deck, "jnCalDraw")
    assert "C.aside=want&&!on;" in draw
    assert "if(B.calAside) B.calAside(C.aside);" in draw
    # the ribbon's Calendar is pressed while the calendar is asked for
    assert "if(tb) tb.setAttribute('aria-pressed',String(want));" in draw
    mount = lift_fn(deck, "jnCalMount")
    assert "var aside=jnCalOn(C.room)&&!jnCalFits(B,el);" in mount
    assert "if(C.room!==was||aside!==C.aside){C.draw();B.laySoon();}" in mount
    board = lift_fn(deck, "jnBoard")
    assert "B.main=main;" in board
    # a notes page's is Calendar ▾ in Home's View, hidden until it steps
    # aside; the ribbon is fitted again as it comes and goes
    assert ("var calB=onPage?document.getElementById('jn-calpop'):null,"
            "tblB=null;") in board
    assert "calB.hidden=o.kind==='page';" in board
    assert ("if(!on&&B.calPop&&B.calPop.el.isConnected) "
            "overlayHide(B.calPop.menu);") in board
    assert "if(onPage) scheduleRibbonFit(); else barFit(true);" in board
    html = assets.deck_html()
    at = html.index('id="jn-calpop"')
    assert html.index('id="jn-views"') < at
    assert 'aria-haspopup="true" aria-expanded="false" hidden' in html[at:at + 120]
    assert "'jn-calpop':function(b){if(jnPageB) jnCalPop(jnPageB,b);}," in \
        lift_fn(deck, "jnHomeBoot")
    # pressed for where it steps aside: the month at once, under Home's
    # Calendar ▾, or under View's Calendar where Home is not the tab shown
    boot = lift_fn(deck, "jnDaysBoot")
    assert "if(B&&B.cal&&B.cal.aside&&B.calB&&!B.calB.hidden" in boot
    assert "jnCalPop(B,B.calB.getClientRects().length?B.calB:c);" in boot


def test_a_day_only_looked_at_is_not_kept():
    deck = assets.deck_js()
    ed = lift_fn(deck, "jnEditor")
    assert "if(jnEmpty(note)||(o.unsaid&&sigOf()===sig)) return;" in ed
    assert "unsaid:!!o.unsaid,makePage:o.makePage" in lift_fn(deck, "jnOpen")
    opened = lift_fn(deck, "jnDayOpen")
    assert "fresh:true,unsaid:true" in opened
    # Previous day and Next day: the editor is closed (and what was
    # written kept) before the other day opens
    row = lift_fn(deck, "jnDayRow")
    assert "x.close();\n      jnDayOpen(" in row
    for words in ("'Previous day'", "'Next day'", "'Today'"):
        assert words in row
