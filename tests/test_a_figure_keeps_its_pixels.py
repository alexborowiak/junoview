"""A placed figure belongs to the deck rather than linking elsewhere.

Images from notebooks or paths are embedded in the deck, with an option to
refresh them from the source. Three things make that hold:

* EMBED is written on every save and import, not only a deliberate save
  (`embedAssets`), so an autosaved deck keeps its pixels.
* `embStore` writes memory and `embSaveSoon` reaches IndexedDB, so
  `resyncFigure` must call it or a refresh is lost on reload.
* `cloneBody` prefers the deck's kept copy over the open card, so
  re-running a notebook does not rewrite finished slides. A live link is
  opt-in.

The `cloneBody` part runs the code: which copy a frame renders is a
decision, and a substring check cannot see `refIsLive` answering wrongly.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets

# `refIsLive`/`setRefLive` reach two collaborators that need a DOM or the
# item registry. Both are stubbed to the SHAPE that matters here: normRef
# namespaces a bare ref, dropFrameCache is a side effect with no answer.
_STUBS = """
var pres={};
var nsSeen=[];
function normRef(r){
  if(!r) return null;
  r=String(r);
  return r.indexOf('::')>=0?r:('nb::'+r);
}
function dropFrameCache(k){nsSeen.push(k);}
"""
_FNS = ("refIsLive", "setRefLive")


def _prelude() -> str:
    from helpers_js import lift_fn
    src = assets.deck_js()
    return _STUBS + "\n".join(lift_fn(src, f) for f in _FNS) + "\n"


def _run(script: str):
    from helpers_js import js_engine
    eng = js_engine()
    if eng is None:
        return None
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(_prelude() + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        line = [ln for ln in r.stdout.splitlines()
                if ln.startswith("{") or ln.startswith("[")][-1]
        return json.loads(line)


def _get(script):
    got = _run(script)
    if got is None:
        pytest.skip("no node or VS Code Electron on this machine")
    return got


# ---- A figure is kept unless a live link is asked for ----


def test_a_figure_is_kept_unless_you_ask_for_a_live_link():
    """The default is the whole feature. Every deck ever written carries
    no `live` key at all, and every one of them must render its own
    snapshots rather than reach for a notebook that may not be there."""
    got = _get("""
      console.log(JSON.stringify({
        noKey:refIsLive('clim'),
        emptyKey:(pres.live={},refIsLive('clim')),
        nullRef:refIsLive(null)
      }));
    """)
    assert got == {"noKey": False, "emptyKey": False, "nullRef": False}


def test_a_live_link_answers_to_both_spellings_of_its_ref():
    """A ref reaches `refIsLive` bare from an annotation written before
    the notebook was registered, and namespaced from everywhere else.
    One of those two spellings answering "kept" while the other answered
    "live" would render one frame from the notebook and its twin from
    the snapshot, on the same slide, with nothing to see."""
    got = _get("""
      pres={};
      setRefLive('clim',1);
      console.log(JSON.stringify({
        stored:Object.keys(pres.live),
        bare:refIsLive('clim'),
        namespaced:refIsLive('nb::clim')
      }));
    """)
    assert got["stored"] == ["nb::clim"], "stored under the namespaced key"
    assert got["bare"] is True and got["namespaced"] is True


def test_turning_a_live_link_off_leaves_nothing_behind():
    """`setRefLive(ref,0)` deletes both spellings. A deck saved when only
    the bare key was cleared would come back live -- silently, and in the
    one direction the author explicitly opted out of."""
    got = _get("""
      pres={live:{'clim':1,'nb::clim':1}};
      setRefLive('clim',0);
      console.log(JSON.stringify({
        left:Object.keys(pres.live),
        live:refIsLive('clim'),
        dropped:nsSeen
      }));
    """)
    assert got["left"] == []
    assert got["live"] is False
    # the frame cache is keyed by ref and holds a node built from the
    # source that just changed; both spellings have to go
    assert "nb::clim" in got["dropped"] and "clim" in got["dropped"]


def test_the_kept_copy_is_read_before_the_open_card(out):
    """cloneBody's order is the feature. The live card is still the
    fallback when the deck holds no snapshot -- an old deck, or a
    capture that failed -- because a stale figure beats a blank one."""
    assert ("    if(!fromLive&&!refIsLive(ref)){\n"
            "      var kept=embBody(ref);\n"
            "      if(kept) return stripIds(kept.cloneNode(true));\n"
            "    }\n"
            "    var c=cardEl(ref);") in out


def test_the_facets_come_from_the_body_that_will_be_rendered(out):
    """cellFacets picking the part from the LIVE card while cloneBody
    rendered the kept one is how you get an empty frame: a re-run
    notebook that gained a plot makes the frame choose part 'figure'
    from a snapshot with no figure in it."""
    assert "    var kept=refIsLive(ref)?null:embBody(ref);" in out
    assert "    var card=kept?null:cardEl(ref);" in out
    assert "      body=kept||embBody(ref);" in out


def test_liveness_survives_the_python_rebuild():
    """The deck round-trips through presentations.py on every project
    save. A key normPres keeps but the rebuild drops dies quietly --
    which is the bug class tests/test_deck_schema_parity.py exists for,
    and this is its tenth instance."""
    src = (Path(__file__).resolve().parent.parent / "src" / "junoview"
           / "notebook" / "presentations.py").read_text(encoding="utf-8")
    lists = re.findall(r'for key in \(([^)]*)\):', src)
    assert lists, "the deck-key carry loop moved; this test is now blind"
    assert any('"live"' in g for g in lists), lists


# ---- Placing a figure keeps its pixels ----


def test_placing_a_figure_keeps_its_pixels_there_and_then(out):
    """The click that puts a card on a slide is the only moment the deck
    can be sure the notebook is open, so the pixels are captured then."""
    assert "  function embedIfAbsent(a){" in out
    assert "      if(!ref||embFor(ref)) return;" in out
    assert ("    target.ref=ref;") in out
    assert "    if(typeof embedIfAbsent==='function') embedIfAbsent(target);" \
        in out


def test_placing_the_same_figure_twice_does_not_re_read_it(out):
    """`embFor(ref)` short-circuits. Dropping a figure onto a second
    slide must not silently re-read the notebook underneath the first
    one -- that is a refresh, and a refresh asks."""
    assert "      if(!ref||embFor(ref)) return;" in out


def test_the_capture_reaches_the_disk(out):
    """embStore writes memory only. One capture point, and it persists
    -- so there is one answer to "is this kept" rather than one per
    caller."""
    body = out[out.index("function embedCapture(ref,live){"):]
    body = body[:body.index("function embedIfAbsent")]
    assert "embStore(normRef(ref)||ref,e);" in body
    assert "embSaveSoon();" in body


# ---- Source options in the Images tab ----


def test_the_source_options_are_in_the_images_tab(out):
    """The row shows the path, and the number, the commit, the refresh and
    the live-link switch sit beside it rather than on the ribbon."""
    assert "  function imgActs(r){" in out
    assert "    if(acts.firstChild) mid.appendChild(acts);" in out
    # a pasted picture has nothing to read again, so no Refresh
    assert "    if(ref||r.pic==='path'||r.pic==='file')" in out
    # words, not more glyphs: the lock chip beside them is already
    # icon-only, and three more would be four mysteries in a 260px pane
    assert "      b.textContent=label;b.title=title;" in out


def test_refresh_is_one_figure_and_says_so(out):
    """Refresh applies to one figure, and the per-row tooltip names that
    scope."""
    assert "  function imgRefreshRow(r){" in out
    assert "      refreshImagesReport([{si:r.si,ai:r.ai,a:a2}]);" in out
    # refreshes the source the row names, so a flip book's other pages are
    # not refreshed through whichever page is showing
    assert "    reviewOneFigure(a2,r.ref).then(function(got){" in out
    # through the tab nbTabOf gives (fin says which), under the figure's own
    # ref and never re-pointed to a second tab's key
    assert "      return fin({n:resyncFigure(a,p.ref)});" in out
    assert "act('Refresh',ref?'Read this figure again'" in out
    # only a picture with no source is refused, and the message says the
    # deck holds the only copy, so there is nothing to re-read or lose
    assert "      if(picState(a2)==='kept'){" in out
    assert ("        toast('This picture was pasted, so it has no file to "
            "refresh from');") in out


def test_a_figure_update_is_reviewed_before_it_writes(out):
    """The old and new renderings are shown together, and neither the
    single-figure nor the whole-deck route reaches resyncFigure until the
    user presses the worded acceptance button. Escape keeps the copy.
    """
    assert "  function reviewFigureUpdates(list,unread){" in out
    # figReviewNote supplies the line, and it says what the right column is
    # from the same map as the captions
    assert "return 'Left: saved in this file. Right: the '" in out
    assert "intro.textContent=figReviewNote(" in out
    assert "keep.innerHTML=bic('none')+' Keep current'" in out
    assert "?'new version':('all '+rows.length+' new versions')" in out
    assert "dlg.addEventListener('cancel',function(e){" in out
    assert "keep.focus();" in out
    assert ".fig-review-pair{display:grid;grid-template-columns:" in out

    bulk = out[out.index("function resyncAllFigures(only,quiet){"):]
    bulk = bulk[:bulk.index("window.SemDeckStaleFigures")]
    assert bulk.index("reviewFigureUpdates(list,unread).then") < \
        bulk.index("resyncFigure(p.a,p.ref)")

    one = out[out.index("function reviewOneFigure(a,ref){"):]
    one = one[:one.index("function renderProvPane")]
    assert one.index("reviewFigureUpdates([p],unread).then") < \
        one.index("resyncFigure(a,p.ref)")


def test_the_live_switch_says_what_it_will_do_on_hover(out):
    """Both states of the live switch explain themselves on hover: either
    one can be the surprising one."""
    assert ("        live?'Keep a copy in this file instead'") in out
    assert ("          :'Read the figure from the notebook each time instead',") in out
    assert "      act(live?'Live link':'Kept'," in out


def test_a_notebook_figure_shows_its_number_and_its_commit(out):
    """A notebook figure shows the notebook URL, the figure number and the
    git commit.

    The number counts figures, not cards, and is empty when the notebook is
    shut, because an ordinal nobody can check is worse than none."""
    assert "  function figNumber(ref){" in out
    assert "    return i<0?'':('figure '+(i+1)+' of '+ord.length);" in out
    assert "      try{if(cellFacets(k).figure) out.push(k);}catch(e){}" in out
    # the commit, and the one verb that moves it
    assert "        var lv=r.a.lockver&&r.a.lockver.commit;" in out
    assert "        act(lv?String(lv):'Pin to commit'," in out
    assert ("          lv?'Use the latest commit instead'") in out
    # a pin needs a repository to point into
    assert "      if(APP.mode==='app'){" in out


# ---- Every placement route captures ----


def test_all_four_placement_doors_capture(out):
    """The mapping pass found four gestures that give a frame a ref, not
    one: the strip's click-to-place, the picker's cell branch, the
    picker's flip branch, and pickAdd filling a flip book. Capturing in
    one of them would have been the same bug with a smaller blast
    radius."""
    assert out.count("embedIfAbsent(a);") + out.count(
        "embedIfAbsent(target);") >= 4
    # the flip book reads the SELECTED frame, so a.at is set first
    assert ("    a.at=a.frames.length-1;") in out
    assert ("        a.at=a.frames.length-1;\n"
            "        if(typeof embedIfAbsent==='function') "
            "embedIfAbsent(a);") in out


def test_the_lean_autosave_no_longer_wipes_the_files_figures():
    """save_presentations replaces the whole array, and the editor
    autosaves the lean form 1.2s after every keystroke -- so
    junoview_project.json lost every `emb` block and sat refs-only for
    most of an editing session, regaining them only on a deliberate Save
    or 20 idle seconds. Omission is not deletion."""
    from junoview.server.state import _keep_embedded

    old = [{"name": "talk", "slides": [], "emb": {"nb::a": {"html": "<i>"}}}]
    # the lean write: same deck, no emb key at all
    lean = [{"name": "talk", "slides": [1]}]
    got = _keep_embedded(old, lean)
    assert got[0]["emb"] == {"nb::a": {"html": "<i>"}}
    assert got[0]["slides"] == [1], "the incoming content still wins"


def test_an_explicit_empty_emb_still_clears_it():
    """A deck with no placed figure sends `emb: {}` on a deliberate Save.
    Carrying the old block forward would keep a removed figure in the file
    for ever."""
    from junoview.server.state import _keep_embedded

    old = [{"name": "talk", "emb": {"nb::a": {"html": "<i>"}}}]
    got = _keep_embedded(old, [{"name": "talk", "emb": {}}])
    assert got[0]["emb"] == {}


def test_the_carry_forward_does_not_leak_between_decks():
    """Keyed by name. A project holds several decks and the array is
    replaced wholesale, so a mismatch here would graft one deck's
    figures onto another's refs."""
    from junoview.server.state import _keep_embedded

    old = [{"name": "talk", "emb": {"nb::a": {"html": "<i>"}}},
           {"name": "poster"}]
    got = _keep_embedded(old, [{"name": "poster"}, {"name": "talk"}])
    assert "emb" not in got[0]
    assert got[1]["emb"] == {"nb::a": {"html": "<i>"}}


def test_a_deck_that_is_gone_does_not_come_back():
    """The carry-forward adds keys to decks the write mentions. It must
    never re-add a DECK the write dropped -- deleting one is exactly
    what the whole-array replace is for."""
    from junoview.server.state import _keep_embedded

    old = [{"name": "talk", "emb": {"nb::a": {"html": "<i>"}}},
           {"name": "poster", "emb": {"nb::b": {"html": "<i>"}}}]
    got = _keep_embedded(old, [{"name": "talk"}])
    assert [p["name"] for p in got] == ["talk"]


def test_the_commit_date_is_not_mangled_on_the_way_out():
    """Git on Windows reads its command line through the ANSI codepage, so a
    non-ASCII separator in the --date format comes back as a replacement
    character and ends up in the deck's saved `lockver.date`. The format is
    ASCII on the wire and the separator is added afterwards."""
    src = (Path(__file__).resolve().parent.parent / "src" / "junoview"
           / "server" / "vcs.py").read_text(encoding="utf-8")
    assert '"--date=format:%d %b %Y @ %H:%M"' in src
    assert '.replace(" @ ", ", ")' in src
    assert "%d %b %Y \u00b7 %H:%M" not in src, "the separator is back on the wire"


# ---- Store stubs ----

_STORE_STUBS = """
var EMBED={},embItems={},pres={slides:[],live:{}},cur=0,saved=0,dirty=0;
var stage={querySelector:function(){return null;}};
function dropFrameCache(){}
function embSaveSoon(){saved++;}
function markDirty(){dirty++;}
function renderAnnots(){}
function normRef(r){return r?String(r):null;}
"""


def _store_run(script):
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    src = assets.deck_js()
    # sameCardHtml/mjxNeutral: "the same figure" ignores what MathJax
    # recorded about when it typeset it (test_maths_typeset_as_read)
    body = "\n".join(lift_fn(src, f) for f in
                     ("embStore", "embPut", "embRestore", "refIsLive",
                      "setRefLive", "sameCardHtml", "mjxNeutral"))
    # EMBPREV and embWeak are declared beside embStore, not inside it
    pre = _STORE_STUBS + "var EMBPREV={},embWeak={};\n" + body + "\n"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(pre + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("{")][-1]
        return json.loads(line)


def test_a_refresh_keeps_the_copy_it_replaced():
    """embStore assigns straight over the one slot this store has per
    ref. Nothing else in the deck can put a figure back: histState does
    not carry EMBED, and a resync changes nothing inside `pres`, so
    histPush's early return means no undo entry is pushed at all and
    Ctrl+Z rewinds the previous slide edit instead."""
    got = _store_run("""
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>OLD</i>'});
      var afterFirst=EMBPREV['nb::a']||null;
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>NEW</i>'});
      console.log(JSON.stringify({
        firstWriteKeptNothing:afterFirst,
        now:EMBED['nb::a'].html,
        prev:EMBPREV['nb::a'].html
      }));
    """)
    # the first write has nothing to displace, so it remembers nothing
    assert got["firstWriteKeptNothing"] is None
    assert got["now"] == "<i>NEW</i>"
    assert got["prev"] == "<i>OLD</i>"


def test_putting_it_back_restores_and_persists():
    """The restore has to reach the disk too: embStore writes memory,
    and the 20-second autosave was already writing the bad copy over
    the good one."""
    got = _store_run("""
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>OLD</i>'});
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>NEW</i>'});
      var n=embRestore(['nb::a']);
      console.log(JSON.stringify({
        n:n.n, html:EMBED['nb::a'].html,
        prevGone:!EMBPREV['nb::a'], persisted:saved, dirtied:dirty
      }));
    """)
    assert got == {"n": 1, "html": "<i>OLD</i>", "prevGone": True,
                   "persisted": 1, "dirtied": 1}


def test_putting_back_twice_does_nothing_the_second_time():
    """One step deep, not a history. The second press must say nothing
    rather than claim a restore it did not make -- and must not put the
    figure back to something older still."""
    got = _store_run("""
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>OLD</i>'});
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>NEW</i>'});
      embRestore(['nb::a']);
      var second=embRestore(['nb::a']);
      console.log(JSON.stringify({second:second.n,html:EMBED['nb::a'].html}));
    """)
    assert got == {"second": 0, "html": "<i>OLD</i>"}


def test_a_ref_with_nothing_behind_it_is_not_counted():
    """embRestore's count is what the toast reports. Counting a ref that
    had nothing to go back to would promise a recovery that did not
    happen."""
    got = _store_run("""
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>ONLY</i>'});
      console.log(JSON.stringify({
        n:embRestore(['nb::a','nb::never']).n,
        untouched:EMBED['nb::a'].html, persisted:saved}));
    """)
    assert got["n"] == 0
    assert got["untouched"] == "<i>ONLY</i>"
    assert got["persisted"] == 0, "nothing changed, so nothing is written"


def test_the_deck_wide_update_ends_in_a_way_out(out):
    """The deck-wide update announces itself with a way back (an undo)."""
    assert "  function toastUndo(msg,label,fn,ms){" in out
    # updSays supplies the sentence when a source was not read or there is
    # more to say, resyncMsg otherwise (said1), and the button names what it
    # puts back
    assert "          toastUndo(said1," in out
    assert "            'Put the old figures back'," in out
    # the put-back is one function, which Home > Update offers too
    assert "            function(){figsPutBack(touched);}," in out
    assert "    var back=embRestore(touched);" in out
    # the per-row refresh, the safe one, still offers the put-back, and
    # names the tab it was compared with when that is not its own, in the
    # wording the provenance pane's Take uses (figOneDone)
    assert "      figOneDone(got,a2,r.ref,imgPaneRefresh);" in out
    assert "      toastUndo(msg,'Put the old figure back',function(){" in out
    assert "toastUndo('Re-read from the notebook" not in out
    # a run that changed nothing says so with a plain toast
    assert "        else toast(said1,(bad.length||tail)?7000:0);" in out


def test_the_refresh_reports_only_what_it_actually_changed(out):
    """`touched` is built from the resyncs that returned 1, not from the
    stale list -- a figure whose notebook went away mid-run has nothing
    to put back and must not be offered."""
    # refreshes the source the entry named. staleFigures emits one entry per
    # source, so a flip book's other pages are not skipped, and `touched`
    # dedupes because two pages can share a ref. Each is read under its own
    # ref from the tab nbTabOf gives
    assert ("        list.forEach(function(p){\n"
            "          if(!resyncFigure(p.a,p.ref)) return;\n"
            "          n++;\n"
            "          if(p.a&&p.a.k==='chart') return;\n"
            "          var k=normRef(p.ref||provRef(p.a));\n"
            "          if(k&&touched.indexOf(k)<0) touched.push(k);\n") in out
    assert "        if(touched.length)" in out


def test_putting_back_a_live_link_actually_changes_what_you_see():
    """Found by driving, not by reading. "Put it back" is a promise
    about what you see, and a live link renders from the notebook -- so
    restoring the snapshot under one changed the store and nothing on
    the screen, while the toast reported success.

    A 74,606-character figure was replaced by a 122-character one, the
    undo said it had worked, and the wrong figure stayed on the slide.
    Undo and "always show me the notebook's current version" are in
    direct conflict; the click just made is the more explicit of the
    two, so the restore unlinks -- and reports that it did, because a
    silent mode change is its own surprise."""
    got = _store_run("""
      pres={slides:[],live:{}};
      setRefLive('nb::a',1);
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>OLD</i>'});
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>NEW</i>'});
      var r=embRestore(['nb::a']);
      console.log(JSON.stringify({
        n:r.n, unlinked:r.unlinked,
        stillLive:refIsLive('nb::a'), html:EMBED['nb::a'].html}));
    """)
    assert got == {"n": 1, "unlinked": 1, "stillLive": False,
                   "html": "<i>OLD</i>"}


def test_a_kept_figure_restored_reports_no_unlinking():
    """The common case must not claim a mode change that did not
    happen."""
    got = _store_run("""
      pres={slides:[],live:{}};
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>OLD</i>'});
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>NEW</i>'});
      var r=embRestore(['nb::a']);
      console.log(JSON.stringify({n:r.n,unlinked:r.unlinked}));
    """)
    assert got == {"n": 1, "unlinked": 0}


def test_both_undo_messages_say_what_was_put_back(out):
    """embRestore returns {n, unlinked}; a caller treating it as a number
    would report a restore of nothing, because {} is truthy."""
    # one put-back (figsPutBack) serves the deck-wide routes and one
    # (figOneDone) serves a figure's own two routes
    assert "    var back=embRestore(touched);" in out
    assert "        var back=embRestore([k]);" in out
    assert out.count("toast(putBackSays(back));") == 2


def test_a_put_back_figure_that_was_a_live_link_says_so():
    from helpers_js import run_fn

    says = run_fn(assets.deck_js(), "putBackSays", [
        [{"n": 0, "unlinked": 0}], [{"n": 1, "unlinked": 0}],
        [{"n": 3, "unlinked": 0}], [{"n": 1, "unlinked": 1}],
        [{"n": 3, "unlinked": 1}], [{"n": 3, "unlinked": 2}],
        [{"n": 3, "unlinked": 3}]])
    if says is None:
        pytest.skip("no JS engine")
    assert says == [
        "Nothing left to put back", "Figure put back", "3 figures put back",
        "Figure put back. The figure is no longer a live link",
        "3 figures put back. 1 figure is no longer a live link",
        "3 figures put back. 2 figures are no longer live links",
        "3 figures put back. The figures are no longer live links"]


# ---- Asking the notebook is a separate question ----


def test_asking_the_notebook_is_a_different_question(out):
    """cloneBody prefers the kept copy, but three callers need what the
    notebook says: the staleness comparison, the capture it feeds, and a
    chart re-reading its table. They must bypass the kept copy, or provState
    compares the kept copy with itself, nothing is ever stale and refresh
    has nothing new to store."""
    assert "  function cloneBody(ref,fromLive){" in out
    assert "    if(!fromLive&&!refIsLive(ref)){" in out
    assert "      var b=cloneBody(ref,1);" in out
    assert "      var b=cloneBody(ref,1); if(!b) return null;" in out


def test_the_render_and_the_save_still_show_what_the_deck_shows(out):
    """framePart and embedAssets deliberately do not pass the live flag:
    one draws the frame and the other writes the self-contained file, and
    both must agree with what is on the slide. A save that re-read the
    notebook could silently replace the kept figures."""
    assert "      b=cloneBody(ref);\n" in out
    assert "            var b=cloneBody(ref);\n            if(!b) return;" in out
    # the code facet goes through frameCode, which also prefers the kept
    # copy. cloneCode stays live-first because two of its five callers
    # (openVFull and the review step box) show a notebook cell's code, not a
    # deck frame
    assert "    if(part==='code') b=frameCode(ref)||cloneBody(ref);" in out
    assert "      b=b?applyPartFilter(b,part):frameCode(ref);" in out
    assert "            var cc=it.hasCode?frameCode(ref):null;" in out


def test_a_write_that_changes_nothing_is_not_a_step_to_undo():
    """embedAssets re-stores what it just read on every deliberate save.
    Each of those would otherwise overwrite the one slot holding the
    copy a real refresh replaced -- so saving twice after a bad refresh
    would quietly throw away the way back."""
    got = _store_run("""
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>OLD</i>'});
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>NEW</i>'});
      embStore('nb::a',{title:'t',kind:'figure',html:'<i>NEW</i>'});
      console.log(JSON.stringify({prev:EMBPREV['nb::a'].html}));
    """)
    assert got == {"prev": "<i>OLD</i>"}, "the identical re-save kept the way back"


# ---- Every surface shows the kept copy ----
#
# The kept copy is what you see everywhere, not only in cloneBody. Each test
# below covers a surface that could still read the notebook, or a place the
# deck key could fall through.


def test_the_thumbnails_match_the_slide(out):
    """paneImgSrc reads the kept copy first, and is miniDiagram's cell
    branch. The film strip, slide overview, outline sheet, history rows,
    layout-card previews, saved-arrangement thumbnails and trace overview
    all use it, so each matches the slide rather than the notebook's current
    figure."""
    assert ("  function paneImgSrc(ref){\n"
            "    var kept=(!ref||refIsLive(ref))?null:embBody(ref);\n"
            "    var card=ref?(kept||cardEl(ref)||embBody(ref)):null;") in out


def test_the_code_facet_is_kept_too(out):
    """A placed CODE frame was still a sym link: re-run the notebook and
    the code on a finished slide rewrote itself. splitFrame exists to put
    a code frame beside a figure frame, so kept and live sat on one
    slide -- and closing the notebook changed a finished slide, because
    the kept code was only ever the fallback."""
    assert "  function frameCode(ref){" in out
    assert "    if(!refIsLive(ref)){\n      var e=embFor(ref);\n" in out
    assert "      if(e&&e.code){" in out


def test_the_notebook_review_surfaces_stay_live(out):
    """cloneCode has five callers and two of them -- openVFull and the
    review step box -- show a notebook cell's code, not a deck frame.
    Putting the preference inside cloneCode would have switched those to
    the deck's snapshot while the notebook was open, which is why it
    lives in frameCode instead."""
    body = out[out.index("  function cloneCode(ref){"):]
    body = body[:body.index("  /* a cell can contribute")]
    assert "refIsLive" not in body, "cloneCode must stay live-first"
    assert "    var c=cardEl(ref);" in body


def test_the_staleness_probe_leaves_no_trail(out):
    """frameSnaps feeds "Previous figure". The line sits in cloneBody's
    live branch, which a kept ref now returns before reaching -- right in
    itself. But liveCardHtml passes fromLive=1 to answer the staleness
    question, and that re-armed it: pressing Previous figure on a kept
    frame then put a picture on the slide the slide had never shown."""
    assert "    if(it&&!fromLive) frameSnaps[it.ns]=b.outerHTML;" in out


def test_the_figure_lint_reads_the_figure_it_judged(out):
    """figLint decided which frames are figures from the kept copy
    (through cellFacets) and then reported their typefaces from the
    notebook -- so "2 figures use different type sizes from the rest"
    could be a sentence about a figure nobody can see."""
    assert "      var keptB=refIsLive(a.ref)?null:embBody(a.ref);" in out
    assert "      body=keptB||(el?el.querySelector('.cardbody')" in out


def test_flipping_a_figure_to_live_is_undoable(out):
    """setRefLive mutates pres.live, so histState must serialise it. If it
    does not, the snapshot is identical and histPush's `st===histSnap` early
    return fires: no undo entry is made, and Ctrl+Z rewinds the edit before
    it while the switch stays flipped."""
    assert ("      live:(pres.live&&Object.keys(pres.live).length)"
            "?pres.live:null,") in out
    assert "'cropMarks','live',\n     'scale']\n      .forEach(function(k){" in out


def test_the_liveness_map_is_stripped_with_the_refs_it_names(out):
    """plainIfSingle strips the single-notebook stem from every ref on
    the way into a .junoview.html, and embedAssets then keys `emb` by the
    bare ref. Leaving `live` namespaced made the two halves of the file
    disagree about the same figure, and refIsLive answered "kept" for one
    the author had explicitly made live."""
    assert "      if(c.live&&typeof c.live==='object'){" in out
    assert "          if(c.live[k]) lv[strip(k)]=1;});" in out
    # the same omission normPres had to fix: a flip book's frames are
    # refs too, and they were being stripped nowhere
    assert ("          if(a.k==='flip'&&Array.isArray(a.frames))\n"
            "            a.frames.forEach(function(f){\n"
            "              if(f&&f.ref) f.ref=strip(f.ref);});") in out


def test_the_deck_nobody_placed_keeps_its_pixels_too(out):
    """autoSlides builds one slide per figure straight out of SHELLITEMS,
    so the deck a first-time user is handed went through none of the four
    placement doors: N refs, no copies. Close the notebook and every
    slide is blank -- the reported complaint verbatim, for the deck
    nobody placed."""
    assert "    var p={name:'presentation',slides:autoSlides(false)};" in out
    assert ("      (s.annots||[]).forEach(function(a){\n"
            "        if(typeof embedIfAbsent==='function') embedIfAbsent(a);"
            "});") in out


def test_an_import_does_not_overwrite_a_copy_you_already_hold(out):
    """EMBED is session-global and keyed by ref, not per deck. normPres's
    absorb had no existence check, unlike its sibling the IndexedDB
    rehydrate -- and it runs before every one of importDeckText's
    bail-outs, so even a deck that was not imported could replace your
    kept pixels, with no toast and no way back."""
    assert ("        var key=ns(k)||k;\n"
            "        if(EMBED[key]&&EMBED[key].html) return;") in out


def test_the_images_pane_agrees_with_the_toast(out):
    """embRestore unlinks what it restores. Without a repaint, a switch
    still reading "Live link" after the toast said the opposite turns the
    live link on when pressed."""
    assert ("    if(typeof imgPaneRefresh==='function') "
            "imgPaneRefresh();") in out


# cloneBody is called from many places, and a substring suite cannot see a
# ReferenceError in it, so this runs the function.

_BODY_STUBS = """
var pres={live:{}}, frameSnaps={}, CALLS=[];
function normRef(r){return r?String(r):null;}
function resolveRef(r){return {ns:normRef(r)};}
function node(tag){
  return {tag:tag, outerHTML:'<'+tag+'>',
          cloneNode:function(){return this;},
          classList:{remove:function(){}}, style:{}};
}
var KEPT=null, LIVE=null;
function embBody(r){return KEPT;}
function cardEl(r){return LIVE?{card:1}:null;}
function stripIds(n){return n;}
function $(sel,root){CALLS.push(sel); return LIVE;}
function $$(sel,root){return [];}
// no page typesetter here (app.js jvMath sets a live card's maths first)
var window={};
"""


def _body_run(script):
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    src = assets.deck_js()
    body = "\n".join(lift_fn(src, f) for f in ("refIsLive", "cloneBody"))
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(_BODY_STUBS + body + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("{")][-1]
        return json.loads(line)


def test_clone_body_runs_and_picks_the_kept_copy():
    """The decision, executed. Kept wins when a snapshot exists; the live
    card is still the fallback when none does; and fromLive reaches the
    notebook past a snapshot that exists."""
    got = _body_run("""
      var out={};
      KEPT=node('kept'); LIVE=node('live');
      out.keptWins=cloneBody('nb::a').tag;
      out.fromLiveBypasses=cloneBody('nb::a',1).tag;
      pres.live['nb::a']=1;
      out.liveRefReadsTheCard=cloneBody('nb::a').tag;
      delete pres.live['nb::a'];
      KEPT=null;
      out.noSnapshotFallsBack=cloneBody('nb::a').tag;
      LIVE=null;
      out.neitherIsNull=cloneBody('nb::a');
      console.log(JSON.stringify(out));
    """)
    assert got["keptWins"] == "kept"
    assert got["fromLiveBypasses"] == "live"
    assert got["liveRefReadsTheCard"] == "live"
    # a stale figure beats a blank one
    assert got["noSnapshotFallsBack"] == "live"
    assert got["neitherIsNull"] is None


def test_the_staleness_probe_records_no_previous_figure():
    """frameSnaps feeds "Previous figure". A render fills it; the
    staleness probe -- which passes fromLive=1 and is not a render --
    must not, or pressing Previous figure puts a picture on the slide
    that the slide never showed."""
    got = _body_run("""
      KEPT=null; LIVE=node('live');
      cloneBody('nb::a',1);
      var afterProbe=Object.keys(frameSnaps).length;
      cloneBody('nb::a');
      console.log(JSON.stringify({afterProbe:afterProbe,
        afterRender:Object.keys(frameSnaps).length}));
    """)
    assert got == {"afterProbe": 0, "afterRender": 1}


# ---- Figure numbers and sources ----


def test_the_figure_number_comes_back_when_the_notebook_does(out):
    """An empty array is truthy. With the notebook shut SHELLITEMS[stem] is
    gone and figOrder computes [], which must not be memoised: opening the
    notebook has to restore the number, and closing it must stop the row
    asserting an ordinal from a card list that no longer exists."""
    assert "    if(!SHELLITEMS[stem]) return [];" in out
    # a reload can add or remove figures, so the memo goes with the frames
    assert out.count("delete figOrderMemo[e.detail.stem];") == 2


def test_a_flip_book_is_as_many_sources_as_it_has_pages(out):
    """provRef answers for whichever page `a.at` is on, so "Update
    figures" on a seven-page book compared and refreshed one page and
    left six stale with nothing said -- and embedIfAbsent kept the pixels
    of that page only, so closing the notebook emptied the rest. The two
    picker doors hid it by setting `a.at` to the frame just pushed."""
    assert "  function provRefs(a){" in out
    assert ("      flipFrames(a).forEach(function(f){\n"
            "        if(f&&f.ref&&out.indexOf(f.ref)<0) out.push(f.ref);});") in out
    # capture and staleness both go through it
    assert "    provRefs(a).forEach(function(ref){" in out
    assert "        provRefs(a).forEach(function(ref){" in out


def test_a_chart_is_refreshed_as_a_chart(out):
    """provRef hands back a chart's source TABLE card, so resyncFigure
    stored a snapshot of the table and reported "Updated from the
    notebook" while the chart had not moved -- and if that card was also
    placed as a cell frame on another slide, the capture refreshed that
    figure instead. The numbers live in a.cats/a.series."""
    assert "  function chartResyncOne(a){" in out
    assert "    if(a&&a.k==='chart'){" in out
    assert ("      var cn=(typeof chartResyncOne==='function')"
            "?chartResyncOne(a):0;") in out
    assert "      if(cn){markDirty();refresh();}" in out
    # ...and the deck-wide loop is now the one-shot in a loop, not a copy
    assert ("      (sl.annots||[]).forEach(function(a){nn+=chartResyncOne(a);});"
            ) in out


def test_a_chart_with_no_notebook_does_not_call_the_snapshot_a_source(out):
    """cloneBody's no-card branch ignores fromLive and returns the deck's own
    snapshot. A chart refresh with the notebook shut would therefore read
    the kept table and revert hand-edited numbers, with no notebook
    involved. liveCardHtml guards this, and chartRowsOfCard must too."""
    body = out[out.index("  function chartRowsOfCard(ref){"):]
    body = body[:body.index("  function chartResyncOne(a){")]
    assert "      if(!cardEl(ref)) return null;" in body


# ---- Three picture states ----


def test_a_picture_has_three_states_not_two(out):
    """A picture is one of several states, not two. Notebook figures and
    pictures given by path are different sources. The path picture is the
    only truly linked one: a.src is the address and the browser re-reads it
    on every render.

    The discriminator is the src. Everything the app embeds is a data: URI,
    and the path route leaves the address there instead. A fourth state is
    a picture that is embedded and still holds the address it was read
    from."""
    assert "  function picState(a){" in out
    assert ("    var s=String(a.src||'');\n"
            "    if(s&&s.indexOf('data:')!==0) return 'link';") in out
    assert "    if(a.psrc) return 'path';" in out
    assert "    return a.fkey?'file':'kept';" in out
    # and the row says which one it is
    assert "        var st=picState(a);" in out
    assert "          from:st==='link'?String(a.src)" in out


def test_the_inventory_covers_all_four_kinds(out):
    """imgSurvey feeds both image surfaces, and the Images tab is where
    every durability decision is made, so flip books and charts must be
    covered too. Otherwise a deck of flip books reads "No pictures or
    figures on this slide"."""
    assert "      else if(a.k==='flip'){" in out
    assert "          if(f&&f.ref) rows.push(imgFigRow(si,ai,a,f.ref,fi));" in out
    assert "      else if(a.k==='chart'&&a.ref) rows.push(imgFigRow(si,ai,a,a.ref));" \
        in out
    # a page names itself, and acts on its ref rather than on whichever
    # page the book is showing
    assert "    if(a.k==='flip'){r.fi=fi;r.kind='Page '+((fi|0)+1);}" in out
    assert "    else if(a.k==='chart') r.kind='Chart';" in out


def test_the_row_acts_on_its_own_source(out):
    """imgActs read `r.a.ref`, which is undefined on a flip book and the
    source TABLE's ref on a chart -- so the number, the live switch and
    the commit chip showed nothing for a book and the wrong thing for a
    chart."""
    assert "    var ref=r.ref||((r.kind==='Figure')&&r.a.ref);" in out


_SURVEY_STUBS = """
var pres={slides:[]};
function resolveRef(r){return {nb:String(r).split('::')[0]};}
function flipFrames(a){return a.frames||[];}
function partOf(a){return a.part||'figure';}
"""


def _survey_run(script):
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    src = assets.deck_js()
    body = "\n".join(lift_fn(src, f)
                     for f in ("imgSurvey", "imgFigRow", "picState"))
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(_SURVEY_STUBS + body + "\n" + script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:2000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("{")][-1]
        return json.loads(line)


def test_the_inventory_really_lists_all_four_kinds():
    """Run it. The review proved the old one broken the same way: a slide
    holding an image, a cell, a three-page flip book and a chart produced
    two rows, so the tab that exists to say what can go missing said
    nothing about two of the four things that can."""
    got = _survey_run("""
      pres.slides=[{annots:[
        {k:'image',src:'data:image/png;base64,AA'},
        {k:'image',src:'https://example.com/a.png'},
        {k:'image',src:'data:image/png;base64,BB',fkey:'imgfile:1',
         fname:'chart.png'},
        {k:'cell',ref:'nb::c1'},
        {k:'cell',ref:'nb::markdown',part:'output'},
        {k:'flip',at:0,frames:[{ref:'nb::f1'},{ref:'nb::f2'},{ref:'nb::f3'}]},
        {k:'chart',ref:'nb::t1'}
      ]}];
      var rows=imgSurvey(0);
      console.log(JSON.stringify({
        n:rows.length,
        kinds:rows.map(function(r){return r.kind;}),
        pics:rows.filter(function(r){return r.pic;})
                 .map(function(r){return r.pic;}),
        refs:rows.map(function(r){return r.ref||null;})
      }));
    """)
    # three pictures, one figure cell, three flip pages, one chart. The
    # notebook markdown frame is prose and therefore not an image row.
    assert got["n"] == 8
    assert got["kinds"] == ["Picture", "Picture", "Picture", "Figure",
                            "Page 1", "Page 2", "Page 3", "Chart"]
    # and each picture is named by what it actually is
    assert got["pics"] == ["kept", "link", "file"]
    # every page carries its own ref, not the book's showing one
    assert got["refs"][4:7] == ["nb::f1", "nb::f2", "nb::f3"]


def test_a_linked_picture_is_described_as_a_link():
    """The address is the picture, with no copy in the deck, so the pane
    describes it as a link rather than "pasted or dropped, no file to
    reload"."""
    got = _survey_run("""
      pres.slides=[{annots:[
        {k:'image',src:'https://example.com/plot.png'},
        {k:'image',src:'data:image/png;base64,BB'}
      ]}];
      var rows=imgSurvey(0);
      console.log(JSON.stringify({from:rows.map(function(r){return r.from;})}));
    """)
    assert got["from"][0] == "https://example.com/plot.png"
    assert got["from"][1] == "pasted or dropped in"


# ---- Where the notebook was ----


def test_a_figure_remembers_where_its_notebook_was(out):
    """A figure shows its notebook URL. A notebook's location lives in
    APP.shells[stem].path only while its tab is open and is not in the deck
    payload, and a ref's stem half is a display name that stem_for
    disambiguates by tab-open order. So the deck stores the location itself
    rather than guessing from the Recent list after the tab closes."""
    assert "  function noteSource(a,force){" in out
    assert "      if(!o||!ref||(o.nbpath&&!force)) return;" in out
    # every placement door gets it, because they all go through this one
    assert "  function embedIfAbsent(a){\n    noteSource(a);" in out
    # in the web build, a notebook from this computer has a file name but no
    # path
    assert "        o.nbfile=String(sh.local.name);" in out
    # ...and a refresh is the moment to learn the notebook has moved
    assert "    noteSource(a,1);" in out


def test_each_page_of_a_book_remembers_its_own_notebook(out):
    """A flip book's pages can come from different notebooks, so the
    record goes on the frame, not on the book."""
    assert ("    if(a.k==='flip'){\n"
            "      flipFrames(a).forEach(function(f){put(f,f&&f.ref);});") in out
    assert "    var holder=(a.k==='flip')?(flipFrames(a)[fi|0]||{}):a;" in out


def test_a_long_path_keeps_its_filename():
    """CSS ellipsis cuts the END off, which is the half of a path that
    identifies the notebook. The row elides the middle instead."""
    from helpers_js import js_engine, lift_fn
    eng = js_engine()
    if eng is None:
        pytest.skip("no node or VS Code Electron on this machine")
    cmd, env = eng
    body = lift_fn(assets.deck_js(), "midElide")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(body + """
          var long='C:/a/very/long/and/deeply/nested/project/folder/tree'
            +'/that/keeps/going/example_climate_analysis.ipynb';
          console.log(JSON.stringify({
            short:midElide('short.ipynb',52),
            long:midElide(long,52),
            len:midElide(long,52).length
          }));
        """, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:1200]
        got = json.loads([ln for ln in r.stdout.splitlines()
                          if ln.startswith("{")][-1])
    assert got["short"] == "short.ipynb", "a short path is left alone"
    assert got["long"].endswith("example_climate_analysis.ipynb")
    assert got["long"].startswith("C:/a/very/lon")
    assert chr(0x2026) in got["long"], "the middle is elided, not the end"
    assert got["len"] <= 53


# ---- A path picture is read and kept ----


def test_a_path_picture_is_read_and_kept(out):
    """Every spelling of a computer path resolves to a file: URL, and an
    http document may not load one as a subresource -- so the Insert
    menu's "a file path or a URL" produced a broken picture, in the app
    where it was typed, for the whole path half of itself."""
    assert "  function placeFromAddress(addr){" in out
    assert r'    var isUrl=/^https?:\/\//i.test(addr);' in out
    assert "    APP.api('/api/readimage',{path:addr}).then(function(r){" in out
    # the bytes go through the same funnel the file picker uses, or the
    # draft this lands in outgrows localStorage
    assert ("      return Promise.all([shrinkDataUrl(r.src),"
            "picSmallLoad(r.src)])") in out
    assert "          r.src!==got[0]?r.src:null,ask2),'The picture'," in out
    # ...and the address rides on the annotation so Refresh can go back
    assert "          {psrc:addr,ppath:r.path||'',name:r.name||''}," in out


def test_a_web_address_is_read_in_too(out):
    """A web address is read and kept like a path, with the address stored
    beside the bytes. Only a site that refuses the read leaves it as a
    link, and the toast says so."""
    fn = out.split("  function placeFromAddress(addr){")[1].split("\n  }")[0]
    assert "    if(isUrl){" in fn
    assert "      fetchDataUrl(addr).then(function(full){" in fn
    assert ("            'The picture','Placed as a link to '"
            "+midElide(addr,40),9000);") in fn
    # an address that is no picture places nothing, and says so
    assert ("            toast('No picture could be read from '"
            "+midElide(addr,40),8000);\n            return;}") in fn
    # a local path still needs the app to read it
    assert "    if(!picCanEmbed()){" in fn


def test_the_door_promises_only_what_this_mode_can_do(out):
    """The same door ships in app mode, the web build and both static
    exports, and only app mode can read a file. A control that is offered
    but cannot work is the capability-without-a-door failure in
    reverse."""
    assert "  function picCanEmbed(){return APP.mode==='app';}" in out
    # the editor's own question, not the browser's prompt()
    assert ("          label:picCanEmbed()?"
            "'Path on this computer, or web address'") in out
    assert "            :'Web address',value:'',ok:'Place picture'," in out


def test_every_linked_picture_can_actually_be_read(out):
    """linkedImages includes address-backed pictures, so
    refreshLinkedImages must fetch them by address. They have no fkey, so
    idbGet(a.fkey) would reject and every one would be reported "could not
    be read" without being tried."""
    assert "    function picBytes(a){" in out
    assert "      var addr=picAddr(a);\n      if(addr&&!a.fkey){" in out
    assert "        return APP.api('/api/readimage',{path:addr})" in out
    # the landing half stays one shared body
    assert "        return picBytes(e.a)" in out


def test_a_refreshed_picture_is_not_heavier_than_the_one_it_replaces(out):
    """shrinkDataUrl's own comment promises "exactly as the insert path
    does", but it passed no edge -- so it fell back to IMG_MAX_EDGE
    (2400) while both insert doors and paste pass IMG_VIEW_EDGE (1600)."""
    assert ("      probe.onload=function(){res(shrinkImage(probe,src,"
            "IMG_VIEW_EDGE));};") in out
