"""Matching: one slide's layout given to many, and one object's look pointed
at another.

Match slide pairs items by kind in reading order, which is a good heuristic
and is unchanged. It can also go the other way (one model, many
destinations) and be overruled when the guess is wrong, and an object's look
can be matched to another object, with a list of properties (size, position,
shape, colour) to select and unselect.
"""

from __future__ import annotations

from helpers_js import lift_fn

# ------------------------------------------------- the existing heuristic

def test_matching_pairs_items_by_role_then_reading_order(out):
    """This is the answer to "can it identify which ones are supposed to
    match" when a slide has two paragraphs.

    Items are bucketed by role, then sorted down the page and across, and
    paired off in that order -- so the upper paragraph takes the upper
    paragraph's place and the lower one the lower.

    A box wearing a named style keeps it, so a Heading 2 never pairs with
    a caption. A box wearing nothing is ranked (see inferRoles below),
    which is what stopped a heading landing in a caption's slot on the
    many decks that have never used a style.
    """
    body = out.split("function matchSlide(fromIdx,toIdx){")[1].split("\n  }")[0]
    assert "var m={},keyOf=slideRoleKey(sl);" in body
    assert "var k=keyOf(p2.a,p2.i);" in body
    # reading order: down the page, then across, with a 4% tolerance band
    # so two things on the same line are ordered left to right
    # (by where they are on the page: one pinned to a corner is stored as its
    # distance from it)
    assert "return {a:a,i:i,at:a&&anchorPos(a,a.w,a.h)};})" in body
    assert "return Math.abs(dy)>4?dy:(p2.at.x-q2.at.x);})" in body
    # more destinations than models: the last model is reused rather than
    # the extras being left alone
    assert "var m=from[Math.min(n,from.length-1)].a;" in body


def test_what_a_match_deliberately_does_not_carry(out):
    """Content never travels, and neither does what a thing is -- only how
    it is laid out. `shape`, `crop` and `pts` are absent from MATCH_PROPS on
    purpose, so matching a slide cannot turn your ellipses into rectangles.
    """
    props = out.split("var MATCH_PROPS=[")[1].split("];")[0]
    for never in ("'shape'", "'crop'", "'pts'", "'text'", "'html'",
                  "'ref'", "'rows'"):
        assert never not in props


# ------------------------------------------- one slide's layout, to many

def test_one_slide_can_be_given_to_several(out):
    """The menu only ever pulled, so making six slides agree meant doing it
    six times, standing on a different slide each time.

    The model is the slide you are on -- the one you have just got looking
    right -- and the picker borrows the Apply dialog's shell and its
    section-grouped slide list rather than growing a second one.
    """
    assert 'id="ms-dlg"' in out and 'id="ms-scope"' in out
    assert "window.SemDeckMatchMany=open;" in out
    # it is the first row of the Match menu, above taking one from a slide
    assert "    [['to','Copy this layout to other slides'," in out
    assert "     ['from','Take the layout of another slide'," in out
    assert "menuHead(m,'or copy the layout of');" in out


def test_the_model_slide_cannot_also_be_a_destination(out):
    """Matching a slide to itself is a no-op that would still report a
    number, so it is not offered: the slide has no row. Nor has one of a
    linked presentation that is read only here, which is not changed."""
    assert ("function can(s){return !!s&&s!==pres.slides[cur]"
            "&&!slideReadOnly(s);}") in out
    assert "function has(s){return can(s)&&msOn.has(s);}" in out
    assert "var sl=pres.slides[i2]; if(!can(sl)) return;" in out
    # chosen by slide object, not index -- the same reason the Apply
    # dialog's scope is: every reorder splices pres.slides -- and none
    # chosen when it opens
    assert "var msOn=new WeakMap();" in out
    assert "      msOn=new WeakMap();\n      build();sync();dlg.hidden=false;" \
        in out


def test_matching_many_slides_is_one_undo_step(out):
    """matchSlide only mutates; the sweep commits once at the end."""
    body = out.split("$('#ms-ok').addEventListener('click',function(){")[1]
    body = body.split("$('#ms-cancel')")[0]
    assert body.count("markDirty();") == 1
    assert "list.forEach(function(i){" in body


# ------------------------------------------------------- object matching

def test_an_object_match_can_be_armed_in_both_directions(out):
    """Which end you have selected depends on which one you noticed first,
    so both directions exist:

    'to' -- the selection is the MODEL and stays armed, so one look can be
    pushed to a dozen objects. 'from' -- the selection is what CHANGES and
    the first click finishes it, because there is only one model to find.
    """
    assert "function armMatch(dir,opts){" in out
    # the button always goes one way, as a format painter does; the other
    # way round is in its menu, for one match, and never remembered
    assert ("row('Copy this look to the next object',\n"
            "      'Then click the object to change'") in out
    assert ("row('Copy the next object’s look to this',\n"
            "      'Then click the object ") in out
    assert "    if(matchArm) cancelMatch();\n    armMatch('to');\n" in out
    assert "matchLastSet('dir'" not in out
    # one click, one match -- unless Multi-select keeps it waiting
    assert "if(!matchArm.multi) cancelMatch();" in out
    # 'to' takes the primary selection only: three models and one target is
    # a question with no answer
    assert "    if(dir==='to'&&idxs.length>1){\n      idxs=[(typeof selAnnot===" \
        "'number')?selAnnot:idxs[0]];\n" in out


def test_the_armed_canvas_is_a_picker_not_an_editor(out):
    """The next thing you press is the object you meant, so selecting or
    dragging it instead would be the wrong answer to a gesture you have
    already committed to.

    Handled at the top of the one handler that owns canvas mousedown, so
    there is no second code path deciding what a click means.
    """
    body = out.split("layer.addEventListener('mousedown',function(ev){")[1]
    # this guards that both modes are decided at the top of the one handler,
    # before any select/drag ladder runs. The window grew as earlier checks
    # were added ahead of matching: sequencing mode, the focus hand-over
    # (which closes a box left for another object) and the Shift+click guard.
    head = body[:3800]
    assert "if(typeof seqOn==='function'&&seqOn()){" in head
    assert "if(matchArm){" in head
    assert head.index("if(matchArm){") < head.index("if(tool==='select')")
    assert "matchHit(+mt.getAttribute('data-idx'));" in head
    assert ".deck.matching .annot-layer{cursor:copy;}" in out


def test_layout_match_refuses_a_different_slide_without_disarming(out):
    """The captured indexes belong to the slide that was armed, while
    rendered rectangles only exist for the slide on stage. A click elsewhere
    must mutate neither collection and must leave the mode ready to finish
    after the user goes back.
    """
    branch = out.split("if(matchArm.dir==='layout'){")[1]
    branch = branch.split("if(matchArm.dir==='to'){")[0]
    guard = "if(matchArm.slide!==cur){"
    assert guard in branch
    assert ("back to slide '\n"
            "          +slideNo(matchArm.slide)") in branch
    # Refuse before reading current-slide geometry or applying captured
    # indexes, and do not cancel from the guard.
    assert branch.index(guard) < branch.index("var layer2=")
    guarded = branch[branch.index(guard):branch.index("var layer2=")]
    assert "return;" in guarded
    assert "cancelMatch" not in guarded


def test_the_bar_says_which_object_on_which_slide(out):
    """The bar names an object and a slide, which the ribbon cannot do (it
    never grows a row or hides a word). A bar is the idiom the editor already
    uses for a mode you are standing in (.pickbar, for choosing a notebook
    card).

    It is shown only for laying out and for slides. For Match next object and
    Match current object the pressed Match button says a match is waiting.
    """
    assert 'id="matchbar"' in out and 'id="match-what"' in out
    assert 'id="match-cancel"' in out
    assert ("bar.hidden=!(matchArm&&matchArm.dir==='layout')&&!slideArm;"
            in out)
    assert "'like <b>slide '+slideNo(slideArm.slide)+'</b>'" in out
    # a sibling of .deck, which is fixed at z-index 100
    assert ".matchbar{position:fixed;top:0;left:0;right:0;z-index:150;}" in out


def test_escape_cancels_an_armed_match_before_anything_else(out):
    """It is the outermost mode you can be standing in -- you cannot be
    trimming or inside a group while the canvas is a picker -- so it
    swallows the key first."""
    esc = out.split("if(e.key==='Escape'){\n      var vf=$('#vfull');")[1][:400]
    assert "if(matchArm){e.preventDefault();cancelMatch();return;}" in esc


def test_a_match_arm_never_crosses_into_another_presentation(out):
    """Slide and object indexes are local to one deck. Installing another
    presentation clears both arms, its picker styling and its open chooser
    before a thumbnail in the new deck can be consumed as the old target."""
    reset = out.split("  function histReset(){")[1].split("\n  }")[0]
    assert "if(typeof matchDeckLeave==='function') matchDeckLeave();" in reset
    leave = out.split("  function matchDeckLeave(){")[1].split("\n  }")[0]
    assert "matchArm=null;slideArm=null;" in leave
    assert "classList.remove('matching','slide-matching')" in leave
    assert "var dlg=$('#ms-dlg');if(dlg) dlg.hidden=true;" in leave


def test_the_property_picker_is_the_same_vocabulary_as_apply(out):
    """"size, position, shape, colour" is exactly what APPLY_PROPS already
    groups, so the bar reads that list rather than a second one that could
    disagree with it.

    Its own tick state, though: what you want carried between two objects
    you are pointing at is not the same question as what you want pushed
    across a whole deck.
    """
    # Link's rows are in the Match caret and its bar, with only the look
    # ticked to start with: position and size would move the caption you
    # clicked onto the one you copied from
    assert "var matchPick=" not in out
    assert 'id="match-props-menu"' not in out
    assert ("var v={dir:'to',multi:false,what:['text','fill'],"
            "keys:['text','fill']};") in out
    assert "lnkTypeGrid(m,matchKeysNow,function(k,on){" in out
    # applied as a link applies them; Paint style keeps the clone's words,
    # narrowed to what the receiving kind takes
    assert "if(keys) lnkApply({si:msi,i:mi,a:M},{si:tsi,i:ti,a:T},keys);" \
        in out
    assert "else matchCopy(M,T,matchFieldsFor(T.k));" in out
    assert "place:['anch','x','y','x1','y1','x2','y2','mid','curve','bend']," \
        in out
    # and the Apply dialog starts with the look alone too
    assert "var applyPick=applyPickLook();" in out


def test_the_object_copy_follows_the_same_rule_as_every_other(out):
    """undefined on the model means DELETE on the target, and object-valued
    properties are deep-copied -- the rule MATCH_PROPS has always had."""
    body = out.split("function matchCopy(from,to,want){")[1].split("\n  }")[0]
    assert "if(want[p]) matchProp(from,to,p);" in body
    assert "if(!from||!to||from===to) return false;" in body
    # the rule lives in one helper that all three loops call
    rule = out.split("function matchProp(from,to,p){")[1].split("\n  }")[0]
    assert "if(p!=='style') delete to[p];" in rule
    assert "deep(from[p])" in rule


def test_object_matching_costs_the_ribbon_nothing(out):
    """Both verbs are rows in an existing menu: Match's, the Reuse group's
    button on the Object tab. Arrange has none of the "make these match"
    verbs."""
    assert "['x:to','Copy look to']," not in out
    assert "function matchMenuAt(btn){" in out
    assert "    if(several)\n      row('Arrange these like a group you click'" \
        in out


# ---------------------------------------------------------------------------
# The three entry points for matching
# ---------------------------------------------------------------------------


def test_match_objects_is_on_the_menu_that_knows_what_you_clicked(out):
    """The right-click menu has the match verbs. They are the same three as
    matchMenuAt, armed directly: armMatch validates the selection itself and
    says what it needs."""
    more = lift_fn(out, "cmMoreRows")
    assert "c.sec('match');" in more
    assert "function(){armMatch('to');}" in more
    assert "armMatch('from');}" in more
    # layout needs two, so its row appears exactly then
    assert "if(c.n>1) c.row('Arrange these like a group you click'" in more
    assert "armMatch('layout');}" in more


def test_the_apply_dialog_opens_for_things_that_are_not_text(out):
    """Its own code has handled shapes, frames, arrows and tables since
    it was written -- but its only door was the TEXT Styles menu, so a
    selected rectangle could not reach a dialog built for it. Text keeps
    its existing door; the menu row appears for the rest."""
    assert "if(c.one&&c.one.k!=='text')" in lift_fn(out, "cmMoreRows")
    # one name for the one dialog everywhere: the type it changes, "Make
    # every shape match this"
    assert "c.row('Make every '+typeLabel(typeKeyOf(c.one),false,c.one)" \
        in out


def test_placing_a_component_needs_no_selection(out):
    """The page's own menu, which opens with nothing selected, adds one more
    of any clone where the press was."""
    page = lift_fn(out, "openPageMenu")
    assert "cmpList().forEach(function(c){" in page
    assert "row('A clone of \\u201c'+c.name+'\\u201d',String(c.n)" in page
    assert "var k=cmpPlace(c.id,at);" in page
    assert "if(!selIdxs().length) return openPageMenu(layer,s,ev,dry);" in \
        lift_fn(out, "openCanvasMenu")
