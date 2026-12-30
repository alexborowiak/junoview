"""Full-screen present mode and its floating control bar. The bar carries the
app bar's real controls (moved, not duplicated) in a collapsible tray with
only Exit outside it, reproduces the ribbon's labelled groups rather than
flattening them, shares the app bar's theming and sizing in both themes,
docks to an edge and insets the document instead of floating over it, slides
off-screen on either axis, and folds toward its docked edge with a restore
arrow.
"""

from __future__ import annotations


def test_present_bar_slides_in_and_docks(out):
    """The present bar hides off-screen on either axis and measures its own
    size so it can dock; leaving is always one labelled button away."""
    assert "translateY(-101%)" in out and "translateX(101%)" in out
    assert "function measurePb" in out and "function applyPbDock" in out
    # "End show", the editor's name for the same act
    assert 'id="pb-exit"' in out and "End show</button>" in out
    assert "Exit presentation</button>" not in out


def test_present_mode_moves_the_real_controls_into_a_tray(out):
    """Present mode carries the REAL filter/code controls in a collapsible
    tray (moved, not duplicated) -- only Exit stays outside it -- and the
    section sidebar can slide back in.

    The presenting controls are the app bar's (same .toggle class, not a
    bespoke look-alike), the dock choice is remembered, and the
    fixed-position filter menus ride into the fullscreen layer with them.
    """
    assert 'id="pb-tools"' in out and 'class="pb-own"' in out
    assert "function pbTakeTools" in out and "function pbReturnTools" in out
    assert 'id="pb-rail"' in out and "body.doc-presenting.present-rail" in out
    assert 'id="pb-move"' in out and "'junoview:presentbar:dock'" in out
    assert '<button class="toggle" id="pb-rail" aria-pressed="false"' in out
    assert '<button class="toggle pb-exit" id="pb-exit"' in out
    assert '<button class="toggle" id="pb-auto"' in out
    # …and the fixed-position filter menus ride into the fullscreen layer
    assert "var PB_MENUS=" in out


def test_present_bar_reproduces_the_appbar_ribbon_groups(out):
    """Present mode takes the real grouped controls from the compact
    filter panel instead of creating a second set of widgets.
    """
    assert ("var PB_TOOLS=['#ab-filters','#ab-scope','#ab-size','#ab-view'];"
            in out)
    assert "pbMoved.push({el:el,parent:el.parentNode,next:el.nextSibling});" in out
    assert "m.hidden=true;docsEl.appendChild(m);" in out


def test_present_bar_has_one_fold_button_and_autohide(out):
    """Present mode: button, floating control bar + its restore edge-arrow."""
    assert 'id="doc-present"' in out and 'id="present-bar"' in out
    # One fold/unfold button, pinned in one place, plus taskbar auto-hide
    assert 'id="present-bar-show"' in out and 'class="pb-toggle"' in out
    assert 'id="pb-collapse"' not in out
    assert 'id="pb-auto"' in out and "body.pb-auto.pb-peek" in out
    # presenting: hiding itself is the DEFAULT, "Pin" keeps it in place
    assert "'junoview:presentbar:pinned'" in out
    assert "var pbAuto=!pbPinned" in out and "Auto-hide</span></button>" in out


def test_present_bar_docks_and_insets_the_document(out):
    """The bar docks (top = the app bar verbatim, right = groups as rows),
    insets the document instead of floating over it, and folds toward the
    edge it is docked on."""
    assert ("function enterDocPresent" in out
            and "function exitDocPresent" in out)
    assert "body.doc-presenting" in out and "pb-folded" in out
    assert "body.pbpos-top .present-bar" in out
    assert "body.pbpos-right .present-bar" in out
    assert "body.doc-presenting.pbpos-top .docs{top:var(--pbh" in out
    assert "body.doc-presenting.pbpos-right .docs{right:var(--pbw" in out


def test_present_bar_shares_appbar_toggle_theming_and_sizing(out):
    """The present bar shares the app bar's button theming.

    It must not fall back to the light styling in dark mode. Sub filter
    buttons are comfortably tall; expanded tree nodes widen.
    """
    assert (".appbar .toggle,.appbar .appbar-link,.nb-filebar .toggle,"
            in out)
    assert ".nb-filebar .appbar-link,.present-bar .toggle{" in out
    assert "body.light .appbar .toggle,body.light .present-bar .toggle{" in out
    assert (".appbar .toggle.sub,.present-bar .toggle.sub"
            "{height:var(--ab-btn-h);") in out
    assert ".tree-node.expanded{width:min(380px" in out


def test_presenting_outline_rail_reaches_the_floor(out):
    """The outline rail is full height while presenting.

    Docked, the rail is sized `100vh - --chrome-h` so it clears the app
    ribbon. Presenting hides that ribbon and pins the rail top:0/bottom:0 --
    but an explicit height beats `bottom`, so without resetting it the rail
    stopped exactly one ribbon-height short of the floor.
    """
    assert "body.doc-presenting.present-rail .nbshell .rail{display:block;" in out
    assert "position:fixed;left:0;top:0;bottom:0;width:290px;z-index:84;" in out
    assert "height:auto;" in out


def test_presenter_view_is_a_second_window(out):
    """The presenter view is a second window, for a second screen: one
    showing the slides and the other the notes and the next slide.

    It is a popup you drag to the other display, not an automatic
    placement. The Window Management API that can put a window on a named
    screen is Chromium-only and needs a permission prompt; a popup works in
    every browser and on every setup, including a second screen that is a
    projector the OS is mirroring.

    The slides in it are real renders, not pictures: buildSlideNode runs
    the same renderAnnots every other output uses and the nodes are
    imported into the popup, so the presenter view cannot drift from what
    is on the screen behind it.
    """
    assert "function openPresenter(){" in out
    # `priv` is opt-in, so the default render is the safe one
    assert "function buildSlideNode(i,priv,rv){" in out
    assert "buildSlideNode(pr[1],true,pr[2])" in out
    assert "function presenterPush(){" in out
    assert "function presenterCommand(msg){" in out
    assert 'id="pl-presenter"' in out
    # every stylesheet rides along, or the imported nodes are unstyled --
    # <style> text and linked sheets (the app serves its CSS as files)
    assert "var css=pageCssTextNow(document);" in out
    assert "$$('style,link[rel=\"stylesheet\"]',root).forEach(" in out
    # presenter view does not start playback: you want to move the window
    # to the other screen before anything goes full screen
    assert "mi('#pl-presenter',openPresenter);" in out
    # navigation in the main window tells the presenter
    assert "function presenterSync(){" in out


def test_running_late_is_reachable_during_the_talk(out):
    """The running-late control is reachable during the talk. It must not
    live inside ``#play-menu``, which belongs to ``#deck-qat``, because
    present mode hides the whole QAT.

    The presenter bar is the chrome that remains on screen. Its control
    keeps both its words and icon, says when it is on, and ``L`` clicks
    that same button so the mouse and keyboard routes cannot drift.
    """
    assert 'id="deck-topright"' in out
    assert 'id="deck-late"' in out
    assert "function syncLateButton(){" in out
    assert "b.hidden=(mode!=='view');" in out
    assert "b.setAttribute('aria-pressed',on?'true':'false');" in out
    assert "b.innerHTML=bic('flag')+(on?' Running late: on'" in out
    assert "var late=$('#deck-late');" in out
    assert "if(late){e.preventDefault();late.click();}" in out
    assert "['#deck-late','L']" in out
    assert "the <i>Talk</i> panel (or press <kbd>L</kbd>)" in out
    # There is no second, unreachable copy left in Present's edit menu.
    assert "lb.textContent=(lateFrom>=0)?'Running late: on'" not in out


def test_presenting_closes_the_notes_pane_before_render(out):
    """An editing pane must not survive the transition after its ribbon
    button disappears. The synchronous dock update matters: the observer
    runs on a later turn, after present mode has already fitted the slide.
    """
    start = out.index("function setUIMode(m){")
    body = out[start:out.index("  function refresh(){", start)]
    assert "var np=$('#notespane'); if(np) np.hidden=true;" in body
    assert "var nb=$('#notes-btn');" in body
    assert "if(nb) nb.setAttribute('aria-pressed','false');" in body
    assert "syncPaneDock();" in body
    leaving = body[body.index("np.hidden=true"):]
    assert "syncPaneDock();" in leaving
    assert leaving.index("syncPaneDock();") < leaving.index("renderSlide();")


def test_presenter_preview_and_numbering_follow_the_playback_filter(out):
    """Named cuts and Running late can leave gaps in raw slide indexes.
    The presenter must preview the slide ``advance`` will actually reach,
    and both halves of its counter must describe that same shown set.
    """
    start = out.index("function presenterPush(){")
    body = out[start:out.index("  function presenterHtml(){", start)]
    assert "var shown=shownSlides(),shownAt=shown.indexOf(cur);" in body
    assert "var next=nextShown(cur,1);" in body
    # the next click while the slide has one left, else the next slide
    assert "['jvp-next',nextClick?cur:next," in body
    assert "pr[1]>=0&&pr[1]<n" in body
    assert "(shownAt>=0?shownAt+1:0)+' / '+shown.length" in body
    assert "count:shown.length" in body
    assert "['jvp-next',cur+1]" not in body
    assert "(cur+1)+' / '+n" not in body


def test_every_real_rehearsal_exit_records_and_repaints(out):
    """Stopping via the UI, SPA routing, and closing the physical page
    are all ends to a run. Merely changing windows is not. A kept run also
    redraws the already-selected Rehearsals tab instead of leaving its
    empty-state message behind.
    """
    start = out.index("function rehStop(){")
    stop = out[start:out.index("  function rehStats(){", start)]
    assert "rehSave(runs,f.nm);" in stop
    assert "renderReh();" in stop
    assert stop.index("rehSave(runs,f.nm);") < stop.index("renderReh();")

    start = out.index("function lastChance(e){")
    leave = out[start:out.index("  function editableText(", start)]
    assert "if(e&&e.type==='pagehide'){" in leave
    assert "try{rehStop();}catch(err){}" in leave
    assert "window.addEventListener('pagehide',lastChance);" in leave
    hidden = leave[leave.index("visibilitychange"):]
    assert "if(document.visibilityState==='hidden') lastChance();" in hidden
    assert "lastChance(document" not in hidden

    start = out.index("function closeDeck(){")
    close = out[start:out.index("  /* ---- URL routing hooks", start)]
    # the same test, held so the show's tools and ink are ended on this
    # door too
    assert "var wasTalk=(mode==='view');" in close
    assert ("if(wasTalk){\n      rehStop();presTimerStop();talkToolsReset();"
            "sldOver();presenterClose();}") in close


def test_speaker_notes_and_time_goals(out):
    """Notes are per slide and never drawn on the page; they exist for the
    presenter view and for you. The per-slide goal is in minutes and the
    pane adds them up, so a talk that cannot fit its slot says so before
    you give it rather than during.
    """
    assert 'id="notespane"' in out
    assert "function renderNotesPane(){" in out
    assert "function slideGoal(sl){" in out
    assert "function goalTotal(){" in out
    # they survive a save, which is where per-slide fields usually die
    assert "if(typeof s.notes==='string'&&s.notes) o.notes=s.notes;" in out
    assert "if(typeof s.goal==='number'&&len(s.goal)) o.goal=s.goal;" in out
    assert "if(typeof p.talkMins==='number'&&len(p.talkMins))" in out
    # ...and are in the undo snapshot
    assert "talkMins:pres.talkMins||0," in out
    # over your slot is the one thing worth alarming about
    assert "tot.classList.toggle('over'," in out


def test_a_slide_gets_a_durable_name_before_it_can_be_timed(out):
    """Every annot has an `oid`, and a slide has a durable `sid`. An index
    is worthless for comparing runs made days apart, across which slides
    will have been inserted, deleted and reordered.

    `sid` is minted lazily on first rehearsal, the way oids are minted on
    first sight rather than at creation, so a deck that is never rehearsed
    never grows the field.
    """
    assert "function ensureSids(look){" in out
    # (a stored file that is only looked at has them made from its slides)
    assert ("sl.sid=look?sidLooked(sl,i)"
            ":'s'+Math.random().toString(36).slice(2,8);" in out)
    assert "ensureSids();" in out
    # minting is a change to the deck: a name that is not written down is
    # minted again next session, orphaning every run against it. It is
    # marked quietly and taken into the undo baseline, because it is not an
    # edit (behaviour is run in tests/test_naming_slides_is_no_undo_step.py)
    assert "if(minted.length) histAdoptSids(minted);" in out
    assert "sidsOwed=null;markDirty(true);}" in out
    assert "if(typeof s.sid==='string'&&s.sid) o.sid=s.sid;" in out


def test_sids_and_oids_de_duplicate_at_opposite_scopes(out):
    """The same mechanism, deliberately opposite. `ensureOids`
    de-duplicates within a slide but not across them, so a duplicated slide
    keeps its oids and the objects can be matched. `ensureSids`
    de-duplicates across the whole deck, so a duplicated slide gets a fresh
    sid, since a copy is a different slide you will spend a different
    amount of time on.
    """
    js = out
    a = js.index("function ensureOids(s){")
    b = js.index("function ensureSids(look){")
    # oid: the seen-set is per slide, built inside the function that
    # takes one slide
    assert "function ensureOids(s){" in js
    assert "s.annots.forEach(function(a){" in js[a:a + 400]
    # sid: the seen-set spans pres.slides
    assert "(pres.slides||[]).forEach(function(sl,i){" in js[b:b + 400]


def test_the_rehearsal_history_is_not_in_the_deck_file(out):
    """Three reasons, in order: sending someone your deck must not send
    them the fact that you spent 4:12 stuck on slide 3; the history
    grows every run while a deck in localStorage has a quota that has
    bitten this project before; and it is the argument showCut and
    matchPick already made -- what you are doing with the deck today is
    not a property of the document.
    """
    assert "    return 'jvreh:'+SCOPE+':'+((nm===undefined?pres.name:nm)" in out
    assert "var REH_KEEP=12, REH_MIN_SEC=30;" in out
    # and the cap is said out loud rather than silently truncating
    assert "' (the last '+REH_KEEP+' are kept)'" in out


def test_not_every_run_counts_as_a_rehearsal(out):
    """A run is kept as a rehearsal only once it reached a second slide and
    lasted half a minute; anything shorter is dropped. Otherwise opening
    present mode to check a colour and pressing Escape would be averaged in
    and skew every number on the page.

    The kept run says so in a few words. One that is dropped says nothing:
    nobody who looked at two slides asked to be timed.
    """
    assert "      if(ids.length<2||total<REH_MIN_SEC) return;" in out
    assert "Too short to count" not in out
    assert "toast('Rehearsal: '+fmtMins(secs/60)+', '" in out


def test_the_clock_starts_and_stops_where_present_mode_does(out):
    """A rehearsal is exactly "present mode, from when it starts to when
    it ends", so it begins and ends where the mode does -- and the time
    so far belongs to the slide you are leaving, which is why the mark
    is taken in go() before the render rather than after it.
    """
    assert "var startingTalk=(m==='view'&&mode!=='view');" in out
    start = out.index("    if(startingTalk){\n      /* the room is not shown")
    assert "      rehStart();" in out[start:start + 160]
    # and the presenter's clock, a different number: it starts when Play is
    # pressed, not when the presenter window opens, because the behind/ahead
    # badge reads off it
    assert "      if(typeof presTimerStart==='function') presTimerStart();" in out
    assert "  function presTimerStart(){" in out
    assert ("    if(!presStart&&typeof rehOn!=='undefined'&&rehOn) "
            "presStart=Date.now();") in out
    # both clocks: the presenter's reads 0:00 again for the next talk
    assert ("else if(endingTalk){\n      rehStop();presTimerStop();"
            "lateFrom=-1;") in out
    assert "presStart=0;presPaused=0;presPauseAt=0;" in out
    assert "rehSlideChanged();" in out
    assert out.index("rehSlideChanged();") < out.index("    refreshNav();\n"
                                                      "    playFlip();")
    # pausing the presenter clock pauses the rehearsal with it
    assert "presPauseAt=Date.now();rehPause();" in out


def test_the_stats_are_shown_where_you_would_act_on_them(out):
    """Three places, and no fourth: beside the per-slide target (the two
    numbers are only useful next to each other), in the presenter view
    ("usually 3:42" is the number that changes what you do next), and at
    the foot of the Timing tab, grouped by SECTION -- because a section
    is the unit you actually cut.

    The list reads sectionRuns(), the same clusters the strip and the
    overview map draw, so it cannot disagree with them.
    """
    assert "function renderReh(){" in out
    assert "rh.textContent='You average '+fmtMins(st.mean/60)+' here over '" \
        in out
    assert "if(st) bits.push('usually '+fmtMins(st.mean/60));" in out
    assert "sectionRuns().forEach(function(run){" in out
    timing = out[out.index('id="notespane-time"'):]
    assert 'id="np-rehlist"' in timing[:timing.index('id="notespane-deck"')]


def test_one_matcher_answers_the_same_question_in_both_windows(out):
    """"Where is the slide about the residuals?" is the same question in
    the presenter view and when driving from a single screen, so slideHits
    is written once and both call it. A second matcher would give a second
    answer.
    """
    assert "function slideWords(sl){" in out
    assert "function slideHits(q){" in out
    # the map's filter and the presenter window's list, same function
    assert "slideHits(q).forEach(function(h){hits[h.i]=h;n++;});" in out
    assert "var found=slideHits(q);" in out


def test_a_slides_words_are_everything_written_on_it(out):
    """Its name, every piece of text (text boxes, table cells, captions,
    a title slide's title and subtitle) and its speaker notes.

    slideTitle usually returns one of the pieces already collected -- a
    slide whose only text is its heading is NAMED by that heading -- so
    the parts are de-duplicated or the snippet reads "the word · the
    word", which is what the browser check showed before this went in.
    """
    # (the words at every step of one that turns into others, stpTexts)
    assert ("if(a.k==='text'||a.k==='rect') stpTexts(a).forEach("
            "function(t){\n        if(t[1]) on.push(t[1]);});") in out
    assert "if(a.k==='table'&&Array.isArray(a.rows))" in out
    assert "if(a.cap&&typeof a.cap==='string') on.push(a.cap);" in out
    assert "var seen={},uniq=[];" in out
    assert "uniq.join(" in out and "notes:(sl.notes||'')};" in out


def test_a_hit_that_is_only_in_the_notes_says_so(out):
    """Notes are searched because "where did I say that" is exactly the
    question being asked at the lectern. But jumping to a slide expecting
    to see a word on the screen and not finding it is worse than not
    finding the slide, so the hit carries where it came from.
    """
    assert "where:inOn?'':'in the notes'," in out
    assert "var src=inOn?w.on:w.notes;" in out


def test_the_map_is_the_search_results(out):
    """A filter on the overview (every slide, in its sections, click to go)
    gives type-to-search and jump, so it is a search box in the map rather
    than a second piece of navigation.

    Typing hides the tiles that do not match rather than rebuilding the
    map, so the slides do not jump about under the pointer. A section left
    with nothing in it stops taking up a heading.
    """
    assert "find.className='ovw-find'" in out
    assert "function applyFind(){" in out
    assert "t.classList.toggle('hit',!!h);" in out
    assert "g.hidden=!$$('.ovw-tile',g).some(function(t){return !t.hidden;});" \
        in out


def test_finding_a_slide_mid_talk_is_one_key(out):
    """"/" opens the map, which has the search box.

    The jump goes through go(), so the transition plays, the rehearsal clock
    attributes the time and the presenter view follows. Setting cur by hand
    would skip all three.
    """
    assert "if(e.key==='/'||((e.ctrlKey||e.metaKey)&&(e.key==='f'" in out
    assert "var fi=$('#ovw-find'); if(fi) fi.focus();" in out
    assert "if(mode==='view'){goFresh(i);return;}" in out


def test_the_presenter_window_searches_from_this_side(out):
    """The popup has no script of its own: everything it does is wired
    from the opener, which is what keeps the two windows from drifting.
    Enter takes the first hit; Escape clears; and the box stops the
    arrow keys, which drive the TALK.
    """
    assert "id=\"jvp-find\"" in out and "id=\"jvp-hits\"" in out
    assert "function drawHits(){" in out
    assert "send({jv:'cmd',do:'goto',n:h.i});" in out
    assert "e.stopPropagation();      /* the arrow keys below drive the TALK */" \
        in out


def test_the_words_on_a_notebook_card_are_words_on_the_slide(out):
    """slideWords covers text boxes, table cells and captions, and the words
    of a notebook card's html, so a paragraph of prose placed from a
    notebook is found by the presenter's search. embBody has already parsed
    that html for cellFacets.
    """
    words = out[out.index("function slideWords(sl){"):
                out.index("function slideHits(q){")]
    assert "if(a.k==='cell'&&a.ref){" in words
    assert "var it=resolveRef(a.ref);" in words
    assert "var bn=(typeof embBody==='function')?embBody(a.ref):null;" in words
    # a live page keeps the card in the notebook's own DOM rather than in
    # the embedded map, and a deck can be opened either way
    assert ("var live=(!bn&&typeof cardEl==='function')"
            "?cardEl(a.ref):null;") in words
    # the CODE counts too: a frame showing a code card draws the code, so
    # a name defined in it is as visibly on the slide as a paragraph
    assert "var ef=(typeof embFor==='function')?embFor(a.ref):null;" in words
    # generous, because this string is what the search matches and the
    # snippet is cut from around the hit rather than from the front of it
    assert "if(w) on.push(w.length>4000?w.slice(0,4000):w);" in words


# ---------------------------------------------------------------------------
# The deck isolates the page behind it
# ---------------------------------------------------------------------------
#
# These are source pins. A source pin cannot prove the isolation works, so
# that was checked in a browser and recorded in each docstring. What these
# hold is that the mechanism is still wired the way that check found it
# working.


def test_the_document_behind_the_deck_goes_inert_except_the_live_rail(out):
    """The editor shares its real navigation rail and isolates the rest.

    In audience mode every background surface is inert. In edit mode the
    rail and its reveal handle stay live, while the document and other
    background surfaces remain inaccessible.

    Before this, `inert` appeared nowhere in the deck's own chrome. CSS
    had isolated scroll, pointer and paint; it cannot isolate the tab
    order or the accessibility tree, because `inert` is not a CSS
    property. So Tab walked off the editor into a ~12,670px document
    nobody could see, and a screen reader met two applications at once.
    """
    assert "function deckIsolate(on,appNavLive){" in out
    assert "el.setAttribute('inert','');" in out
    assert "el.setAttribute('aria-hidden','true');" in out
    assert "el.removeAttribute('inert');" in out
    assert "if(appNavLive&&(sel==='#apptop'||sel==='#presrail'" in out


def test_it_isolates_named_surfaces_rather_than_sweeping_the_body(out):
    """A sweep over every child of <body> would take the page-level
    overlays the deck reaches out to -- Help, the open dialog, the
    figure lightbox -- and break them. These eight are the document
    application behind the deck and nothing else.
    """
    assert ("var DECK_BEHIND = ['#apptop', '#presrail', '#presrail-show', "
            "'#docs',") in out
    assert ("'#welcome', '#present-bar', '#present-bar-show', "
            "'#stylepanel'];") in out
    # and it never un-inerts something that was inert for its own reason
    assert "if(el.hasAttribute('inert')||deckInerted.indexOf(el)>=0) return;" in out


def test_isolation_and_the_deck_open_class_are_one_expression(out):
    """Create mode is a side panel: the notebook beside it is a live drag
    source, by design, and isolating it would break a shipped gesture.
    `deck-open` already means exactly "full screen, not creating", so the
    isolation reads the same variable rather than recomputing the
    condition -- the two cannot drift apart.
    """
    assert "var full=!creating&&!deckEl.hidden;" in out
    assert "document.body.classList.toggle('deck-open',full);" in out
    assert "deckIsolate(full,editing);" in out
    # ...and the focus hand-over is decided by the same variable (it is
    # made at the end of the switch, once the editor is laid out)
    assert "var takeFocus=full&&deckFocusNote();" in out


def test_presenting_has_a_deck_owned_drawer_of_what_is_open_now(out):
    """The audience view keeps a compact drawer while the global rail is
    inert. It is a deck child. It lists the presentation on screen and the
    open notebooks (read live, not a session list), slides out at the left
    edge while presenting, closes when the pointer leaves it, and has a
    Recents button beside the route to the library.

    It has a head showing where it sits, and an X. The X un-docks a bar the
    layout has made room for, and the head says which bar you are looking
    at.
    """
    assert 'id="deck-pres-open"' in out
    assert 'id="deck-pres-drawer"' in out
    assert 'id="deck-pres-browse"' in out
    assert 'id="deck-pres-recent"' in out
    assert 'id="deck-pres-dock"' in out
    # the X closes: a docked bar goes back to a pop-up and shuts
    assert "      if(barDocked()) barSet('dock','pop');" in out
    assert "function notePresentationOpen(name){" in out
    assert "var sessionPresentationNames" not in out
    assert "function sessionPresentationRows" not in out
    assert "function openNotebookRows(){" in out
    assert "function renderDeckPresentationDrawer(){" in out
    assert "function openDeckPresentationDrawer(){" in out
    # The edge peek belongs only to the audience. The editor uses the shared
    # rail instead of another drawer with another renderer.
    assert "  function initDrawerPeek(){" in out
    assert "      if(deckEl.hidden||mode!=='view') return;" in out
    assert "        if(e.clientX<=14) openDeckPresentationDrawer();" in out
    assert "      if(e.clientX>r.right+40||e.clientY>r.bottom+40)" in out
    # a notebook row stops the talk and shows that notebook
    assert "          if(A.activate) A.activate(n.stem);" in out
    # Opening the full library while presenting is a real modal too: its
    # keyboard focus cannot leak into the deck sitting beneath it.
    assert "function presentationHubDeckInert(on){" in out
    assert "presentationHubDeckInert(true);" in out
    assert "presentationHubDeckInert(false);" in out
    # Names survive the lifetime of the drawer but cannot become dangling
    # when the presentation is renamed or deleted.
    assert "function renameRememberedPresentation(oldName,newName){" in out
    assert "function forgetRememberedPresentation(name){" in out
    assert "renameRememberedPresentation(old,nm);" in out
    assert "forgetRememberedPresentation(nm);" in out
    # The backdrop remains inaccessible instead of being visually revived.
    assert "'#apptop', '#presrail', '#presrail-show'" in out
    assert "if(m!=='view'&&typeof closeDeckPresentationDrawer==='function')" in out


def test_focus_goes_in_and_comes_back(out):
    """Focus has to GO somewhere when the background stops accepting it,
    or it sits on a control that is now inert and the next Tab restarts
    at the top of the document. And it has to come back, or closing the
    editor leaves the page focused on nothing.
    """
    assert "function deckTakeFocus(){" in out
    assert "function deckReturnFocus(){" in out
    # the first visible control: focusing inside a display:none subtree
    # silently does nothing, which looks exactly like the code not
    # running (it did, on the first browser pass -- #dc-file is the
    # first visible one, and the markup's first is not)
    assert "if(el.hidden||el.offsetParent===null) continue;" in out
    assert "if(document.activeElement===el) return;" in out
    # and never restores focus to something that is now inert or gone
    assert ("if(!back||!back.isConnected||back.hasAttribute('inert')) "
            "return;") in out


def test_closing_undoes_all_of_it(out):
    """Leaving the page inert after the deck closes would be a worse bug
    than the one this fixes: the whole application would stop responding
    to the keyboard with nothing on screen to explain it."""
    close = out[out.index("function closeDeck(){"):]
    close = close[:close.index("window.SemApp.deckState")]
    assert "deckIsolate(false);" in close
    assert "deckReturnFocus();" in close


# ---------------------------------------------------------------------------
# An object that is a link
# ---------------------------------------------------------------------------
#
# Checked in a browser over an imported two-slide deck carrying four links:
# an https one, an internal jump, a jump to a slide that is not there, and
# `javascript:alert(1)`. Three were marked; the fourth was refused by the
# allowlist. In view mode all three had role="link", tabindex="0" and a
# pointer cursor; in edit mode none did. Clicking the internal jump moved
# slide 0 -> 1. Clicking the slide itself, away from any link, advanced
# 0 -> 1. Clicking the broken one stayed on 0 rather than falling through
# and advancing.


def test_an_action_is_an_allow_listed_field_not_a_script(out):
    """A deck travels, and a deck that can run code is a deck nobody
    should open. Two kinds and no third without a decision: an external
    URL held to the same allowlist the markdown links use, and an
    internal jump. Browser-verified: javascript:alert(1) was refused."""
    assert "function linkOf(a){" in out
    assert "if(l.to==='url'){" in out
    assert "var h=mdHref(l.href);" in out
    # mdHref also passes "#7", which is a NOTE's form, not this one
    assert "return (h&&h.charAt(0)!=='#')?{to:'url',href:h}:null;" in out


def test_an_internal_jump_follows_the_slide_not_its_number(out):
    """A slide NUMBER is repointed by any reorder, silently. `sid` is the
    slide's durable name and already exists for rehearsal timings, so the
    number is resolved once -- while it still means what the author meant
    -- and never stored."""
    assert "if(l.to==='slide'&&typeof l.sid==='string'&&l.sid) {" in out
    assert "function linkSlideIdx(sid){" in out
    # one reading of a typed link, for an object and for words
    assert "return {to:'slide',sid:pres.slides[idx].sid};" in out
    assert "    a.link=t;" in out
    assert "ensureSids();" in out


def test_a_link_beats_advancing_and_nothing_else_does(out):
    """The standing rule is that a plain click advances -- that is the
    gesture a talk runs on and it cannot be overloaded. So a link claims
    the object itself and nothing else, exactly as tapzoom does.
    Browser-verified both ways: the link jumped, and a click on the slide
    away from it still advanced.
    """
    assert "var lk=e.target.closest&&e.target.closest('.an-linked');" in out
    assert "if(lk&&followLink(lk)){e.stopPropagation();return;}" in out


def test_a_url_opens_without_handing_over_the_window(out):
    """A presentation is a window you do not want a linked page able to
    navigate."""
    assert "window.open(h,'_blank','noopener,noreferrer');" in out


def test_a_broken_jump_says_so_rather_than_advancing(out):
    """Returning false would let the click fall through to advance, so
    the audience would see the deck move on as if nothing were wrong.
    Browser-verified: it stayed on the slide."""
    assert "toast('That link points at a slide that is no longer here');" in out
    assert "return true;      /* handled: it must not fall through" in out


def test_the_keyboard_promise_is_kept(out):
    """role="link" and tabindex="0" promise Enter works. Without a
    handler they would be a promise the page does not keep -- and they
    are set only while presenting, because in the editor a click selects
    the object and announcing it as a link would be a lie."""
    assert "function linkKey(e){" in out
    assert "if(e.key!=='Enter'&&e.key!==' ') return;" in out
    assert "slideEl.addEventListener('keydown',linkKey);" in out
    assert "if(mode!=='edit'){" in out


def test_a_link_that_goes_nowhere_is_reported(out):
    """`sid` stops a reorder repointing a link; deleting the target
    still can, and silently. The one lint here that reports a broken
    thing rather than a debatable one, so it is the only err."""
    assert "head:'This link is broken'," in out
    assert "if(linkSlideIdx(l.sid)>=0) return;" in out


def test_it_looks_like_a_link_only_while_presenting(out):
    """In the editor a click selects it, and a pointer cursor would
    promise otherwise. The outline is on hover and focus rather than
    always, because a permanent rule under a picture reads as a border.
    """
    assert ".deck:not(.editing) .an-linked{cursor:pointer;}" in out
    assert ".deck:not(.editing) .an-linked:focus-visible{" in out


# ---------------------------------------------------------------------------
# The Talk panel
# ---------------------------------------------------------------------------
#
# Checked live: headings +2 grew only the heading box (125%), captions -1
# shrank only the caption (89%), the global step composed on top of both
# (112%), and one reset restored all four to 100%. The transition half is
# pinned rather than driven, because the browser pane reports
# prefers-reduced-motion and transitions are suppressed there.


def test_text_can_be_sized_per_kind_not_just_globally(out):
    """Text can be sized per kind ('headings', 'paragraphs', 'captions') as
    well as globally. Each kind multiplies on top of the global size, and
    the bucket comes from the box's named style, the only notion of
    "heading" the deck has."""
    assert "var talkType={head:1,body:1,cap:1};" in out
    assert "function talkVarFor(a){" in out
    assert "if(a.capOf||a.style==='caption') return '--talk-cap';" in out
    assert "if(a.style&&isHeadingStyle(a.style)) return '--talk-head';" in out
    # a title slide's title is a heading for this control's purposes
    assert "* var(--talk-text,1) * var(--talk-head,1))';" in out
    # the vars are forced to 1 outside a talk, like --talk-text always was
    assert "(mode==='view'?talkType.head:1).toFixed(3));" in out
    # six worded controls, not a hidden gesture
    for i in ("talk-h-minus", "talk-h-plus", "talk-b-minus",
              "talk-b-plus", "talk-c-minus", "talk-c-plus"):
        assert f'id="{i}"' in out


def test_the_global_reset_puts_the_types_back_too(out):
    """"The size the deck was made at" is one state, not four."""
    assert "if(mult===0) talkType={head:1,body:1,cap:1};" in out


def test_the_reset_button_is_the_readout(out):
    """The current percentage is visible in the reset button, not in a
    hidden span while the label says 100%."""
    assert "r.textContent=Math.round(talkText*100)+'%';" in out
    assert 'id="talk-size"' not in out


def test_the_talk_panel_has_a_row_in_the_present_menu(out):
    """The user's words were "tick on or off in present menu"; the only
    other door is a corner button at opacity .35 that exists once you
    are already presenting -- the wrong side of the decision."""
    assert 'id="pl-talk"' in out
    assert "mi('#pl-talk',function(){" in out
    # it opens the settings over the editor, not the show: the talk's own
    # tools (.tk-live) wait for the show
    assert "      tp.classList.add('tk-early');" in out
    assert ".talkpane.tk-early .tk-live{" in out
    assert "$('#dc-play').click();\n      setTimeout(function(){\n" \
        "        if(window.SemDeckTalk)" not in out


def test_skip_animations_means_transitions_too(out):
    """"Turn off animations so the presentation goes without animations"
    -- a fade between slides is an animation. Builds were gated; the
    transition player was not, so half the ask was quietly missing.
    Flip books still step, because their frames are content."""
    assert "if(!from||mode!=='view'||!motionOK()||talkNoBuilds) return;" in out
    assert "Animations" in out and 'class="tk-state">Playing' in out


def test_the_talk_switches_are_named_by_what_they_show(out):
    """A screen reader hears the row's word and the state on the button
    ("Animations Playing", "Narration Off"), the words on screen. A fixed
    aria-label ("Narration") would hide the state, and the visible words
    must be in the accessible name (WCAG 2.5.3, label in name). Checked in
    Chromium's accessibility tree."""
    assert '<span class="tk-lab" id="tk-lab-builds">Animations</span>' in out
    assert '<span class="tk-lab" id="tk-lab-narr">Narration</span>' in out
    for bid, lab in (("talk-builds", "tk-lab-builds"),
                     ("talk-narr", "tk-lab-narr")):
        i = out.index(f'id="{bid}"')
        tag = out[out.rindex("<button", 0, i):out.index(">", i)]
        assert f'aria-labelledby="{lab} {bid}"' in tag, tag
        assert "aria-label=" not in tag, tag


def test_the_presenter_toast_gives_the_present_step_only_before_the_show(out):
    """Opened from the editor, the presenter view still needs the show
    started. Opened during the show (N, or Presenter in the talk pane) the
    toast lands on the audience's screen, so "then press Present" is
    omitted."""
    body = out.split("  function openPresenter(){")[1].split("\n  }\n")[0]
    assert ("    toast('Presenter view is open. Drag it to your other "
            "screen'\n"
            "      +(mode==='view'?'':', then press Present'));") in body
